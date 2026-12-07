"""Pro Panel, étape 2 (comme le routage des connexions d'EPLAN Pro Panel) : points de raccordement 3D des appareils,
réseau de routage (goulottes et chemins de routage posés à la main), plus court chemin de chaque connexion, longueur
avec réserve de raccordement, remplissage des goulottes, connexions non routables, routage mémorisé et périmé, fils
dans la scène 3D et l'export glTF, liste de liaisons et liste des fils routés, API, ligne de commande, échange XML,
instantané et macros (SQLite et PostgreSQL)."""

from __future__ import annotations

import json
import math
import struct

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_3d import construire, scene
from tableau.db.depot_implantation import ajouter_objet, deplacer, placer_appareil, regler_chemin
from tableau.db.depot_routage import (
    DIAMETRES,
    calculer,
    controler_routage,
    diametre,
    entrees,
    etat,
    jonctions,
    porteurs,
    reglages,
    router,
)
from tableau.db.depot_schemas import calculer_schema, creer_page
from tableau.exports.gltf import exporter_glb
from tableau.regles import CATALOGUE, VERIFIABLES_EN_LIGNE

from .test_schemas import _schema, projet_demo

S01 = "=A1+S01"
G1P, G1M, A1, A2, X11 = (f"=A1+S01-{x}" for x in ("G1:+", "G1:-", "K1:A1", "K1:A2", "X1:1"))


def _appareil(projet, identifiant):
    return next(a for a in projet.appareils if a.identifiant == identifiant)


def _implantation(session, projet):
    """Face 31 du coffret +S01 (A1 600 × 800 en (0, 0), plaque P1 en (35, 35)) : goulottes G1 en haut (y 50) et G2 au
    milieu (y 300), de 500 mm, reliées à gauche par la goulotte verticale G3 ; rail R1 (axe y 195) portant -G1, -K1
    et les bornes -X1:1 à -X1:4, à partir de x 150."""
    face = creer_page(session, projet, "31", "Implantation", S01, type_="implantation", echelle="1:5")
    ajouter_objet(session, face, "armoire", 0, 0, article="acme:CF-600x800")
    ajouter_objet(session, face, "plaque", 35, 35, article="acme:MP-600x800")
    g1 = ajouter_objet(session, face, "goulotte", 50, 50, longueur=500, article="acme:GT-40x60")
    g2 = ajouter_objet(session, face, "goulotte", 50, 300, longueur=500, article="acme:GT-40x60")
    g3 = ajouter_objet(session, face, "goulotte", 50, 90, longueur=210, vertical=True, article="acme:GT-40x60")
    rail = ajouter_objet(session, face, "rail", 150, 177.5, longueur=350, article="acme:TS35-7.5")
    for ident in ("-G1", "-K1", "-X1"):
        placer_appareil(session, face, _appareil(projet, ident), rail=rail)
    session.flush()
    return {"face": face, "g1": g1, "g2": g2, "g3": g3, "rail": rail}


@pytest.fixture
def pr(session):
    projet = projet_demo(session)
    s = _schema(session, projet)
    return {"projet": projet, **s, **_implantation(session, projet)}


def _fil(r, de, vers):
    return next(f for f in r.fils if (f["de"], f["vers"]) == (de, vers))


# --- réseau de routage ---------------------------------------------------------------------------------------


def test_reseau_goulottes_et_jonctions(pr, session):
    m = construire(session, pr["face"])
    ps = porteurs(m)
    assert [p.designation for p in ps] == ["G1", "G2", "G3"]
    g1, g2, g3 = ps
    # Axe d'une goulotte : au milieu de sa largeur et de sa profondeur (plaque 3 mm sur paroi 1,5 : z 4,5 + 30).
    assert g1.p0 == (50, 730, 34.5) and g1.p1 == (550, 730, 34.5)
    assert g3.p0 == (70, 710, 34.5) and g3.p1 == (70, 500, 34.5)  # verticale : du haut vers le bas
    assert g1.section_utile == 40 * 60  # sans section utile d'article : profil × profondeur
    # G3 touche G1 et G2 ; G1 et G2 (250 mm d'écart) ne se touchent pas.
    assert {(ps[i].designation, ps[k].designation) for i, k, *_ in jonctions(ps, 5)} == {("G1", "G3"), ("G2", "G3")}


def test_points_de_raccordement(pr, session):
    e = entrees(session, pr["face"])
    k1 = next(x for x in e.modele.elements if x.nom == "-K1")
    a1 = next(f for f in e.fils if f.vers == A1).b
    a2 = next(f for f in e.fils if f.vers == A2).b
    # A1 part vers le haut sur le schéma, A2 vers le bas : en haut et en bas de la face avant, à 5 mm du bord.
    assert k1.x < a1.position[0] < k1.x1 and a1.position[1:] == (k1.y1 - 5, k1.z1) and a1.cote == "haut"
    assert k1.x < a2.position[0] < k1.x1 and a2.position[1:] == (k1.y + 5, k1.z1) and a2.cote == "bas"
    # Les points d'un même côté se répartissent sur la largeur (A1 et le contact 11, qui part vers le haut aussi).
    k11 = next(f for f in e.fils if f.vers.endswith("K1:11")).b
    assert k11 is None or k11.position[0] != a1.position[0]
    assert a1.reserve == reglages(pr["projet"])["reserve"] == 100
    # Position exacte donnée par l'article (modèle de points de connexion), et sa réserve propre.
    art = _appareil(pr["projet"], "-K1").principales[0].articles[0].article
    art.dimensions = {**art.dimensions, "raccordements": {"A1": {"x": 3, "y": 80, "z": 10, "reserve": 150}},
                      "reserve_raccordement": 120}
    e = entrees(session, pr["face"])
    a1 = next(f for f in e.fils if f.vers == A1).b
    a2 = next(f for f in e.fils if f.vers == A2).b
    assert a1.position == (round(k1.x + 3, 2), k1.y + 80, k1.z1 - 10) and a1.reserve == 150
    assert a2.reserve == 120


def test_plus_court_chemin_longueur_et_reserve(pr, session):
    r = router(session, pr["face"])
    f = _fil(r, A1, X11)  # deux points du haut : par la goulotte du haut
    assert f["statut"] == "route" and f["chemin"] == "G1"
    # Longueur = raccordements + parcours dans la goulotte + 2 réserves de 100 mm, au mm.
    assert f["longueur"] == round(f["longueur_reseau"] + 200)
    assert (f["reserve_de"], f["reserve_vers"]) == (100, 100)
    # Points : du point de raccordement (face avant) le long de la face, en profondeur jusqu'à l'axe de la goulotte…
    assert f["points"][0][2] == 82 and f["points"][1][1:] == [730, 82] and f["points"][2][1:] == [730, 34.5]
    assert f["points"][-1][1:] == [630, 47]  # … jusqu'à la borne
    assert _fil(r, G1M, A2)["chemin"] == "G2"  # deux points du bas : par la goulotte du milieu
    # -G1:+ part vers le bas (schéma) et -K1:A1 vers le haut : par G2, la verticale G3 et G1.
    assert _fil(r, G1P, A1)["chemin"] == "G2;G3;G1"
    # Réserve et longueur supplémentaire réglables à l'appel.
    r2 = router(session, pr["face"], reserve=50, longueur_supplementaire=20)
    f2 = _fil(r2, A1, X11)
    assert f2["longueur"] == round(f2["longueur_reseau"] + 120) and r2.parametres["reserve"] == 50
    assert r2 is r  # un routage par lieu de montage, remplacé


def test_chemin_de_routage_raccourci(pr, session):
    """Un chemin de routage posé à la main entre G1 et G2, près des appareils, raccourcit le fil -G1:+ → -K1:A1."""
    r = router(session, pr["face"])
    avant = _fil(r, G1P, A1)["longueur_reseau"]
    c1 = ajouter_objet(session, pr["face"], "chemin", 227, 90, longueur=210, vertical=True)
    assert c1.designation == "C1" and c1.type == "chemin" and (c1.largeur, c1.hauteur) == (6, 210)
    m = construire(session, pr["face"])
    assert [c.nom for c in m.chemins] == ["C1"] and m.chemins[0].p0 == (230, 710, 34.5) and m.chemins[0].p1 == (230, 500, 34.5)
    ps = porteurs(m)
    assert {("G1", "C1"), ("G2", "C1")} <= {(ps[i].designation, ps[k].designation) for i, k, *_ in jonctions(ps, 5)}
    r = router(session, pr["face"])
    f = _fil(r, G1P, A1)
    assert f["chemin"] == "G2;C1;G1" and f["longueur_reseau"] < avant - 100
    c1_remplissage = next(x for x in r.remplissage if x["designation"] == "C1")
    assert c1_remplissage["fils"] >= 1 and c1_remplissage["taux"] is None  # chemin sans section utile : pas de taux


def test_non_routable(pr, session):
    p, face = pr["projet"], pr["face"]
    q = next(q for q in face.placements_implantation if q.fonction.appareil.identifiant == "-K1")
    deplacer(session, q, 300, 700)  # loin de toute goulotte (bas de la plaque)
    r = router(session, face, distance_max=50)
    f = _fil(r, A1, X11)
    assert (f["statut"], f["bout"], f["longueur"]) == ("trop_loin", "de", None)
    c = controler_routage(session, p)
    assert any(x.regle == "implantation.non_routable" and "à plus de 50 mm" in x.message for x in c)
    # -K1 retiré de l'implantation : non placé ; le contact -K1:11 (sur le pavé du relais) aussi.
    from tableau.db.depot_implantation import supprimer

    supprimer(session, q)
    r = router(session, face)
    assert _fil(r, A1, X11)["statut"] == "non_place"
    assert _fil(r, X11.replace(":1", ":1"), "=A1+S01-K1:11")["statut"] == "non_place"
    assert any("n'est pas placé" in x.message for x in controler_routage(session, p))
    # La verticale G3 retirée : plus de chemin entre G2 et G1.
    placer_appareil(session, face, _appareil(p, "-K1"), rail=pr["rail"])
    supprimer(session, pr["g3"])
    r = router(session, face)
    assert _fil(r, G1P, A1)["statut"] == "sans_chemin" and _fil(r, A1, X11)["statut"] == "route"


def test_remplissage(pr, session):
    p = pr["projet"]
    r = router(session, pr["face"])
    g1 = next(x for x in r.remplissage if x["designation"] == "G1")
    n = g1["fils"]
    assert n >= 2 and g1["section_fils"] == round(n * math.pi * DIAMETRES[1.5] ** 2 / 4, 1)  # section supposée 1,5
    assert diametre(1.5) == 3.3 and diametre(2) == 4.0 and diametre(300) == round(1.6 * math.sqrt(300) + 1.2, 1)
    assert not [c for c in controler_routage(session, p) if c.regle == "implantation.remplissage"]
    # Une goulotte minuscule (section utile de l'article) déborde : avertissement au-delà de 80 %.
    art = pr["g1"].article
    art.dimensions = {**art.dimensions, "section_utile": 10}
    router(session, pr["face"])
    c = [x for x in controler_routage(session, p) if x.regle == "implantation.remplissage"]
    assert c and c[0].gravite.value == "avertissement" and "G1 remplie à" in c[0].message and "(limite 80 %)" in c[0].message


def test_perime_quand_l_implantation_ou_le_schema_change(pr, session):
    p = pr["projet"]
    assert etat(session, pr["face"]) == (None, False)
    router(session, pr["face"])
    r, perime = etat(session, pr["face"])
    assert r is not None and not perime
    assert not [c for c in controler_routage(session, p) if c.regle == "implantation.routage_perime"]
    deplacer(session, pr["g1"], 50, 45)  # l'implantation change
    assert etat(session, pr["face"])[1]
    assert [c.regle for c in controler_routage(session, p)] == ["implantation.routage_perime"]
    router(session, pr["face"])
    assert not etat(session, pr["face"])[1]
    from tableau.db.depot_schemas import definir_liaison

    definir_liaison(session, pr["p21"], 67.5, 65, couleur="BU", section=2.5)  # le schéma change
    assert etat(session, pr["face"])[1]


def test_scene_et_gltf_avec_fils(pr, session):
    router(session, pr["face"])
    s = scene(session, pr["face"])
    assert s["routage"]["etat"] == "a_jour" and s["routage"]["routes"] == len(s["fils"]) > 0
    f = next(x for x in s["fils"] if (x["de"], x["vers"]) == (G1P, A1))
    assert f["couleur_affichage"].startswith("#") and len(f["points"]) >= 3
    glb = exporter_glb(s)
    lg = struct.unpack("<I", glb[12:16])[0]
    gltf = json.loads(glb[20:20 + lg])
    lignes = [m for m in gltf["meshes"] if m["primitives"][0].get("mode") == 3]
    assert len(lignes) == len(s["fils"])
    noeud = next(n for n in gltf["nodes"] if n.get("name") == f"{G1P} → {A1}")
    assert noeud["extras"]["longueur"] == f["longueur"]


def test_regles_au_catalogue():
    for code in ("implantation.chemin", "implantation.non_routable", "implantation.remplissage", "implantation.routage_perime"):
        assert code in CATALOGUE
    assert "implantation.chemin" in VERIFIABLES_EN_LIGNE and "implantation.non_routable" not in VERIFIABLES_EN_LIGNE


def test_chemin_de_routage_saisie(pr, session):
    face = pr["face"]
    with pytest.raises(ErreurDepot, match="pas d'article"):
        ajouter_objet(session, face, "chemin", 100, 400, longueur=100, article="acme:GT-40x60")
    porte = creer_page(session, pr["projet"], "32", "Porte", S01, type_="implantation", vue="porte")
    with pytest.raises(ErreurDepot, match="vue de face"):
        ajouter_objet(session, porte, "chemin", 100, 400, longueur=100)
    c = ajouter_objet(session, face, "chemin", 100, 400, longueur=100)
    assert (c.largeur, c.hauteur) == (100, 6)
    regler_chemin(session, c, z="20", z2=80, section_utile=500)
    assert c.proprietes == {"z": 20, "z2": 80, "section_utile": 500}
    m = construire(session, face)
    assert m.chemins[0].p0[2] == 24.5 and m.chemins[0].p1[2] == 84.5
    with pytest.raises(ErreurDepot, match="positif"):
        regler_chemin(session, c, section_utile=-1)
    regler_chemin(session, c, z=-20)  # derrière la surface de montage (atteint par un passage de câblage)
    assert construire(session, face).chemins[0].p0[2] == -15.5
    regler_chemin(session, c, z=20)
    # Isolé : relié à aucune goulotte (contrôle en ligne).
    from tableau.db.depot_3d import controler_lieu

    assert [x.regle for x in controler_lieu(session, face) if x.regle == "implantation.chemin"] == ["implantation.chemin"]
    regler_chemin(session, c, z=None, z2=None, section_utile=None)
    assert c.proprietes == {}
    # Le réseau d'un modèle sans goulotte ni chemin : rien à router, rien à remplir.
    vide = creer_page(session, pr["projet"], "41", "Vide", "=A1+S02", type_="implantation")
    ajouter_objet(session, vide, "rail", 10, 20, longueur=100)
    e = entrees(session, vide, sc=calculer_schema(session, pr["projet"]))
    assert e.porteurs == [] and e.fils == [] and calculer(e) == ([], [])
    with pytest.raises(ErreurDepot, match="pas une page d'implantation"):
        router(session, pr["p21"])


# --- résultats : liste de liaisons, liste des fils routés, rapport -----------------------------------------------


def test_liste_de_liaisons_et_fils_routes(pr, session):
    from tableau.db.depot_rapports import actualiser, ajouter_rapport
    from tableau.exports.contexte import contexte_schema

    p = pr["projet"]
    ctx = contexte_schema(session, p)
    assert all(c["longueur"] is None and c["routage"] is None for c in ctx["connexions"]) and ctx["fils_routes"] == []
    r = router(session, pr["face"])
    ctx = contexte_schema(session, p)
    c = next(x for x in ctx["connexions"] if (x["de"], x["vers"]) == (A1, X11))
    f = _fil(r, A1, X11)
    assert (c["longueur"], c["chemin"], c["routage"]) == (f["longueur"], "G1", "routé")
    lignes = {(x["de"], x["vers"]): x for x in ctx["fils_routes"]}
    x = lignes[(A1, X11)]
    assert (x["longueur"], x["chemin"], x["etat"], x["lieu"], x["route"]) == (f["longueur"], "G1", "routé", "+S01", True)
    assert x["longueur_m"] == round(f["longueur"] / 1000, 3)
    assert lignes[(X11, "=A1+S01-K1:11")]["etat"] == "routé" or lignes[(X11, "=A1+S01-K1:11")]["route"] is False
    # Embout de la section, si le standard en donne un (profil de démo : DIN 46228-4).
    from tableau.db.depot_schemas import definir_liaison

    definir_liaison(session, pr["p21"], 67.5, 65, section=1.5)
    router(session, pr["face"])
    x = {(y["de"], y["vers"]): y for y in contexte_schema(session, p)["fils_routes"]}[(A1, X11)]
    assert (x["section"], x["embout"]) == (1.5, "embout 1,5 mm² noir")
    # Périmé : signalé dans les deux listes.
    deplacer(session, pr["g1"], 50, 45)
    ctx = contexte_schema(session, p)
    assert {c["routage"] for c in ctx["connexions"] if c["routage"]} == {"périmé"}
    assert {x["etat"] for x in ctx["fils_routes"]} == {"périmé"}
    # Rapport en pages du profil de démo : « Liste des fils routés » (de, vers, couleur, section, longueur, embout, chemin,
    # forme de raccordement, tracé imposé).
    r = router(session, pr["face"])
    ajouter_rapport(session, p, "fils-routes", "730", structure="=A1&RAP")
    assert actualiser(session, p) == {"1:fils-routes": 1}
    from tableau.db.depot_schemas import pages

    rapport = next(pg for pg in pages(session, p) if pg.type == "rapport")
    f = _fil(r, A1, X11)
    assert ["", A1, X11, "", "1,5", str(f["longueur"]), "embout 1,5 mm² noir", "G1", "orthogonal", ""] in rapport.contenu["lignes"]
    non_place = next(x for x in rapport.contenu["lignes"] if x[2] == "=A1+S01-K1:11")
    assert non_place[5] in ("non routable", str(_fil(r, X11, "=A1+S01-K1:11")["longueur"]))


# --- API, ligne de commande ----------------------------------------------------------------------------------------


def _base_fichier(fabrique, url_base):
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        projet = projet_demo(s)
        _schema(s, projet)
        x = _implantation(s, projet)
        s.commit()
        return url, str(x["face"].id), str(projet.id)


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    url, face, projet = _base_fichier(fabrique, url_base)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    assert c.get(f"/pages/{face}/routage").json()["etat"] == "absent"
    r = c.post(f"/pages/{face}/routage", json={"reserve": 80})
    assert r.status_code == 200
    d = r.json()
    assert d["etat"] == "a_jour" and d["parametres"]["reserve"] == 80 and d["routes"] >= 3
    f = next(x for x in d["liste"] if (x["de"], x["vers"]) == (A1, X11))
    assert f["chemin"] == "G1" and f["longueur"] == round(f["longueur_reseau"] + 160) and f["couleur_affichage"].startswith("#")
    assert any(x["designation"] == "G1" and x["taux"] is not None for x in d["remplissage"])
    liaison = next(x for x in c.get(f"/projets/{projet}/connexions").json() if (x["de"], x["vers"]) == (A1, X11))
    assert (liaison["longueur"], liaison["chemin"], liaison["routage"]) == (f["longueur"], "G1", "route")
    s = c.get(f"/pages/{face}/3d").json()
    assert s["routage"]["etat"] == "a_jour" and len(s["fils"]) == d["routes"]
    # Chemin de routage par l'API : pose, réglage, refus d'une valeur négative.
    r = c.post(f"/pages/{face}/objets_implantation", json={"type": "chemin", "x": 227, "y": 90, "longueur": 210, "vertical": True,
                                                         "z": 25})
    assert r.status_code == 200 and r.json()["designation"] == "C1"
    chemin = r.json()["id"]
    assert c.patch(f"/objets_implantation/{chemin}", json={"z2": 60, "section_utile": 400}).status_code == 200
    o = next(x for x in c.get(f"/pages/{face}/implantation").json()["objets"] if x["id"] == chemin)
    assert (o["z"], o["z2"], o["section_utile"], o["longueur"]) == (25, 60, 400, 210)
    assert c.patch(f"/objets_implantation/{chemin}", json={"section_utile": -3}).status_code == 422
    assert c.get(f"/pages/{face}/routage").json()["etat"] == "perime"  # le réseau a changé
    assert c.post(f"/pages/{face}/routage", json={"distance_max": 0}).status_code == 422
    # Écriture : refusée par une API en lecture seule, ou si le projet est verrouillé par un autre.
    lecture = TestClient(creer_app(url, acteur="DR", ecriture=False))
    assert lecture.post(f"/pages/{face}/routage", json={}).status_code in (403, 405)
    assert lecture.get(f"/pages/{face}/routage").status_code == 200
    assert c.post(f"/projets/{projet}/verrou").status_code == 200
    autre = TestClient(creer_app(url, acteur="XY", ecriture=True))
    r = autre.post(f"/pages/{face}/routage", json={})
    assert r.status_code == 409 and r.json()["detenteur"] == "DR"


def test_cli(fabrique, url_base, tmp_path, capsys):
    from tableau.cli import main

    url, _face, _g1 = _base_fichier(fabrique, url_base)
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "implantation", "router", "demo", "P1", "31", "--reserve", "120"]) == 0
    sortie = capsys.readouterr().out
    assert "routage +S01 : à jour" in sortie and f"{A1} → {X11}" in sortie and "G1" in sortie
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "chemin", "227", "90", "--longueur", "210", "--vertical",
                 "--z", "25"]) == 0
    assert main([*db, "implantation", "chemin", "demo", "P1", "31", "C1", "--z2", "40"]) == 0
    assert "chemin de routage C1 : z 25 mm, z2 40 mm" in capsys.readouterr().out
    assert main([*db, "implantation", "router", "demo", "P1", "31", "--etat"]) == 0
    assert "périmé" in capsys.readouterr().out
    sortie_glb = tmp_path / "coffret.glb"
    assert main([*db, "implantation", "router", "demo", "P1", "31"]) == 0
    assert main([*db, "implantation", "exporter-3d", "demo", "P1", "31", "--sortie", str(sortie_glb)]) == 0
    contenu = sortie_glb.read_bytes()
    lg = struct.unpack("<I", contenu[12:16])[0]
    assert any(m["primitives"][0].get("mode") == 3 for m in json.loads(contenu[20:20 + lg])["meshes"])


# --- échange XML, instantané, macros, vérification en ligne ----------------------------------------------------------


def test_echange_xml_et_instantane(pr, session):
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import comparer, instantane
    from tableau.exports.xml_projet import exporter_xml

    p = pr["projet"]
    c = ajouter_objet(session, pr["face"], "chemin", 227, 90, longueur=210, vertical=True)
    regler_chemin(session, c, z=25, z2=60)
    session.flush()
    xml = exporter_xml(session, p)
    texte = xml.decode()
    assert 'type="chemin"' in texte and 'designation="C1"' in texte
    r = importer_xml(session, xml, "COPIE")
    assert r["ecrit"] and r["constats"] == []
    session.flush()
    from tableau.db.depot_projets import projet_par_code

    q = projet_par_code(session, p.profil, "COPIE")
    from tableau.db.depot_implantation import objet_par_designation

    copie = objet_par_designation(session, q, "C1")
    assert copie.type == "chemin" and copie.proprietes == {"z": 25, "z2": 60}
    i1, i2 = instantane(session, p), instantane(session, q)
    i2["projet"]["code"] = i1["projet"]["code"]
    assert comparer(i1, i2) == {"ajoutes": [], "modifies": [], "supprimes": []}
    assert any("C1/chemin" in o and "z=25,z2=60" in o for x in i1["pages"].values() for o in x.get("objets_implantation", []))
    regler_chemin(session, copie, z=30)
    i2 = instantane(session, q)
    i2["projet"]["code"] = i1["projet"]["code"]
    assert comparer(i1, i2)["modifies"]  # une profondeur changée : un écart


def test_macro_avec_chemin_de_routage(session, copie_demo):
    from tableau.db.depot_macros import creer_macro, ecrire_macro, inserer_macro
    from tableau.db.depot_projets import creer_projet

    from .test_macros import _recharger
    from .test_projets import charger_demo

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "31", "Implantation", S01, type_="implantation", echelle="1:5")
    ajouter_objet(session, page, "goulotte", 20, 50, longueur=300, article="acme:GT-40x60")
    c = ajouter_objet(session, page, "chemin", 20, 120, longueur=300)
    regler_chemin(session, c, z=15, z2=45)
    m = creer_macro(session, page, "goulotte-chemin", (10, 40, 350, 150))
    objets = m["variantes"][0]["objets_implantation"]
    assert {"type": "chemin", "designation": "C1", "x": 10, "y": 80, "longueur": 300, "largeur": 6, "z": 15, "z2": 45} in objets
    fichier = copie_demo / "bibliotheque" / "macros" / "copies.yaml"
    ecrire_macro(fichier, m)
    _recharger(session, profil, copie_demo)
    p2 = creer_page(session, projet, "32", "Implantation 2", S01, type_="implantation")
    r = inserer_macro(session, p2, "goulotte-chemin", 0, 200)
    assert ("C1", "C2") in r.renumerotations
    c2 = next(o for o in p2.objets_implantation if o.type == "chemin")
    assert (c2.designation, c2.proprietes, c2.y) == ("C2", {"z": 15, "z2": 45}, 280)


def test_verification_en_ligne_du_chemin(pr, session):
    from tableau.db.en_ligne import constats_locaux

    c = ajouter_objet(session, pr["face"], "chemin", 300, 600, longueur=100)  # loin de toute goulotte
    locaux = constats_locaux(session, pr["projet"], [], [pr["face"]])
    assert [x.message for x in locaux if x.regle == "implantation.chemin"] == [
        "chemin de routage C1 relié à aucune goulotte ni à aucun autre chemin"]
    deplacer(session, c, 300, 335)  # contre la goulotte du milieu (y 300 à 340)
    assert not [x for x in constats_locaux(session, pr["projet"], [], [pr["face"]]) if x.regle == "implantation.chemin"]
    # Traduit, comme tous les messages du contrôle.
    from tableau.constats import msg

    assert msg("implantation.chemin", designation="C1").texte("de") == "Routingpfad C1 mit keinem Kabelkanal und keinem anderen Pfad verbunden"


def test_droits_et_verrous(pr, session):
    """Router écrit le routage du projet : refusé si le projet est verrouillé par un autre (verrou du journal)."""
    from tableau.db.verrous import ErreurVerrou, prendre

    session.commit()
    prendre(session, pr["projet"], "autre")
    session.commit()
    with pytest.raises(ErreurVerrou):
        router(session, pr["face"])
        session.flush()
    session.rollback()
