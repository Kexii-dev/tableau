"""Pro Panel, suite (routage), comme EPLAN Pro Panel : forme de raccordement diagonale à partir d'une section
(« Diagonaler Verbindungsverlauf ab Verbindungsquerschnitt ») et plages de routage (« Verlegebereiche » : pavés du
réseau où les fils vont au plus court de leur entrée à leur sortie, « Verlegeart im Verlegebereich » diagonale ou
orthogonale) ; routage périmé quand un réglage du standard change ; API, ligne de commande, scène 3D, macros, échange
XML (SQLite et PostgreSQL)."""

from __future__ import annotations

import math

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_3d import construire, controler_lieu, scene
from tableau.db.depot_implantation import ajouter_objet, regler_chemin, regler_plage, supprimer
from tableau.db.depot_routage import (
    controler_routage,
    etat,
    imposer_trace,
    jonctions,
    longueur_plage,
    porteurs,
    reglages,
    router,
)

from .test_pro_panel_routage import A1, G1P, X11, _fil
from .test_pro_panel_routage import _implantation as _implantation_routage
from .test_schemas import _schema, projet_demo


@pytest.fixture
def pr(session):
    projet = projet_demo(session)
    s = _schema(session, projet)
    return {"projet": projet, **s, **_implantation_routage(session, projet)}


def _standard(monkeypatch, projet, **valeurs):
    """Change des réglages de routage du standard du projet (comme un profil modifié), le temps du test : le standard
    chargé est partagé par les tests d'un même processus."""
    from tableau.db.depot_projets import moteur_projet

    r = moteur_projet(projet).standard.routage
    for k, v in valeurs.items():
        monkeypatch.setitem(r.__dict__, k, v)


def _derriere(session, pr):
    """G3 retirée : G1 et G2 ne se touchent plus. Passages PC1 (dans G2, centré en x 330) et PC2 (dans G1, centré en
    x 370) ; derrière la plaque, la plage de routage PR1 (de x 290 à 370, de y 60 à 330 sur la page) que les deux
    passages atteignent : le seul chemin."""
    face = pr["face"]
    supprimer(session, pr["g3"])
    pc1 = ajouter_objet(session, face, "passage", 300, 310, largeur=60, hauteur=20)
    pc2 = ajouter_objet(session, face, "passage", 340, 60, largeur=60, hauteur=20)
    pr1 = ajouter_objet(session, face, "plage", 290, 60, largeur=80, hauteur=270)
    session.flush()
    return pc1, pc2, pr1


# --- forme de raccordement diagonale ---------------------------------------------------------------------------------


def _forte_section(session, pr):
    """La liaison -K1:A1 → -X1:1 en 16 mm²."""
    from tableau.db.depot_schemas import definir_liaison

    definir_liaison(session, pr["p21"], 67.5, 65, section=16)
    session.flush()


def test_raccordement_diagonal_a_partir_d_une_section(pr, session):
    face = pr["face"]
    _forte_section(session, pr)
    f0 = _fil(router(session, face, diagonale_section=0), A1, X11)  # 0 : jamais
    assert f0["statut"] == "route" and "raccordement" not in f0 and f0["section"] == 16
    section = 10
    # À partir de la section donnée, le fil rejoint son porteur en ligne droite : plus de coin au raccordement.
    r = router(session, face, diagonale_section=section)
    f = _fil(r, A1, X11)
    assert "raccordement" not in _fil(r, G1P, A1)  # section inconnue : orthogonal
    assert f["raccordement"] == "diagonal" and f["chemin"] == f0["chemin"]
    assert len(f["points"]) == len(f0["points"]) - 2
    a, q = f["points"][0], f["points"][1]
    assert a == f0["points"][0] and q == f0["points"][2]  # du point de raccordement droit au point d'axe du porteur
    # Longueur : le raccordement à vol d'oiseau au lieu de le long des axes.
    ortho = sum(abs(u - v) for u, v in zip(f0["points"][0], f0["points"][2], strict=True)) \
        + sum(abs(u - v) for u, v in zip(f0["points"][-3], f0["points"][-1], strict=True))
    diag = math.dist(f["points"][0], f["points"][1]) + math.dist(f["points"][-2], f["points"][-1])
    assert diag < ortho and f["longueur_reseau"] == pytest.approx(f0["longueur_reseau"] - ortho + diag, abs=0.2)
    # Une section plus forte que celle du fil : orthogonal.
    f2 = _fil(router(session, face, diagonale_section=25), A1, X11)
    assert "raccordement" not in f2 and f2["longueur"] == f0["longueur"]
    with pytest.raises(ErreurDepot, match="positif"):
        router(session, face, diagonale_section=-1)


def test_reglage_du_standard_rend_le_routage_perime(pr, session, monkeypatch):
    face, projet = pr["face"], pr["projet"]
    _forte_section(session, pr)
    r = router(session, face)
    # Profil de démo : en diagonale à partir de 16 mm², pose diagonale dans les plages.
    assert r.parametres["diagonale_section"] == 16 and r.parametres["trace_plage"] == "diagonal"
    assert r.parametres["surcharges"] == [] and not etat(session, face)[1]
    assert _fil(r, A1, X11)["raccordement"] == "diagonal"
    _standard(monkeypatch, projet, diagonale_section=25)
    assert etat(session, face)[1]  # réglage du standard changé : routage périmé
    r = router(session, face)
    assert not etat(session, face)[1] and "raccordement" not in _fil(r, A1, X11)
    # Un réglage surchargé au routage tient, quoi que dise le standard.
    router(session, face, reserve=50)
    _standard(monkeypatch, projet, reserve=80)
    assert not etat(session, face)[1]
    _standard(monkeypatch, projet, trace_plage="orthogonal")
    assert etat(session, face)[1]
    assert reglages(projet)["trace_plage"] == "orthogonal"
    with pytest.raises(ErreurDepot, match="inconnue"):
        router(session, face, trace_plage="courbe")


def test_routage_d_avant_les_surcharges_reste_a_jour(pr, session):
    """Un routage mémorisé avant ces réglages (sans `surcharges`, `diagonale_section`, `trace_plage`) reste à jour."""
    face = pr["face"]
    r = router(session, face)
    from tableau.db.depot_routage import entrees

    anciens = {k: v for k, v in r.parametres.items() if k not in ("surcharges", "diagonale_section", "trace_plage")}
    r.parametres, r.empreinte = anciens, entrees(session, face, anciens).empreinte()
    session.flush()
    assert not etat(session, face)[1]


# --- plages de routage -----------------------------------------------------------------------------------------------


def test_plage_de_routage_dans_le_reseau(pr, session):
    face = pr["face"]
    pc1, pc2, pr1 = _derriere(session, pr)
    assert (pr1.designation, pr1.type) == ("PR1", "plage")
    m = construire(session, face)
    (x,) = m.plages
    # Derrière la plaque par défaut : de 10 à 50 mm derrière la surface de montage (z 4,5).
    assert (x.nom, x.x0, x.x1, x.y0, x.y1, x.z0, x.z1) == ("PR1", 290, 370, 470, 740, -45.5, -5.5)
    ps = porteurs(m)
    liens = {(ps[i].designation, ps[k].designation) for i, k, *_ in jonctions(ps, 5)}
    assert {("PC1", "PR1"), ("PC2", "PR1")} <= liens
    assert not {("G1", "PR1"), ("G2", "PR1")} & liens  # devant la plaque, les goulottes ne la touchent pas
    r = router(session, face)
    f = _fil(r, G1P, A1)
    assert f["statut"] == "route" and f["chemin"] == "G2;PC1;PR1;PC2;G1" and f["plages"] == ["PR1"]
    # Dans la plage : de l'entrée (PC1) à la sortie (PC2) en ligne droite.
    i = f["chemin"].split(";").index("PR1")
    assert i and f["points"]
    pts = [tuple(p) for p in f["points"]]
    entree, sortie = (330, 480, -25.5), (370, 730, -25.5)  # le fond de chaque passage, dans la plage
    assert pts.index(sortie) == pts.index(entree) + 1  # aucun coin entre l'entrée et la sortie : diagonale
    assert longueur_plage(entree, sortie, "diagonal") == pytest.approx(math.hypot(40, 250))
    assert longueur_plage(entree, sortie, "orthogonal") == 290
    x = next(x for x in r.remplissage if x["designation"] == "PR1")
    assert x["type"] == "plage" and x["fils"] >= 1 and x["taux"] is None
    # Pose orthogonale (« Verlegeart im Verlegebereich ») : en équerre, plus longue.
    r2 = router(session, face, trace_plage="orthogonal")
    f2 = _fil(r2, G1P, A1)
    assert f2["chemin"] == f["chemin"] and len(f2["points"]) > len(f["points"])
    assert f2["longueur"] - f["longueur"] == pytest.approx(290 - math.hypot(40, 250), abs=1)
    p2 = [tuple(p) for p in f2["points"]]
    assert p2[p2.index(entree) + 1] == (370, 480, -25.5) and p2[p2.index(entree) + 2] == sortie  # en équerre
    # Tracé imposé par la plage ; plage retirée : tracé impossible.
    imposer_trace(session, face, f"{G1P}|{A1}", "PR1")
    assert _fil(router(session, face), G1P, A1)["statut"] == "route"
    supprimer(session, pr1)
    session.flush()
    assert _fil(router(session, face), G1P, A1)["statut"] == "trace_impossible"


def test_plages_voisines_non_reliees(pr, session):
    """Deux plages qui se touchent ne se relient pas (EPLAN : un chemin de routage entre les deux)."""
    face = pr["face"]
    _pc1, _pc2, pr1 = _derriere(session, pr)
    pr1.hauteur = 130  # PR1 de y 60 à 190 ; PR2 de y 190 à 330
    pr2 = ajouter_objet(session, face, "plage", 290, 190, largeur=80, hauteur=140)
    session.flush()
    ps = porteurs(construire(session, face))
    liens = {(ps[i].designation, ps[k].designation) for i, k, *_ in jonctions(ps, 5)}
    assert ("PR1", "PR2") not in liens
    assert _fil(router(session, face), G1P, A1)["statut"] == "sans_chemin"
    # Un chemin de routage derrière la plaque qui finit au bord de chacune les relie.
    c = ajouter_objet(session, face, "chemin", 327, 150, longueur=80, vertical=True)
    regler_chemin(session, c, z=-15)
    session.flush()
    f = _fil(router(session, face), G1P, A1)
    assert f["statut"] == "route" and f["chemin"] == f"G2;PC1;{pr2.designation};C1;PR1;PC2;G1"


def test_plage_controles_et_reglages(pr, session):
    face = pr["face"]
    pr1 = ajouter_objet(session, face, "plage", 200, 400, largeur=100, hauteur=100)
    assert [c.message for c in controler_lieu(session, face) if c.regle == "implantation.chemin"] == [
        "plage de routage PR1 reliée à aucune goulotte, aucun chemin ni aucun passage de câblage"]
    # Un appareil dans une plage de routage : le routage l'ignore (contrôle P026036 d'EPLAN).
    regler_plage(session, pr1, z=60, z2=0)
    pr1.x, pr1.y = 150, 150
    session.flush()
    assert any(c.regle == "implantation.plage" and "PR1" in c.message for c in controler_lieu(session, face))
    with pytest.raises(ErreurDepot, match="sans profondeur"):
        regler_plage(session, pr1, z=5, z2=5)
    with pytest.raises(ErreurDepot, match="inconnu"):
        regler_plage(session, pr1, capacite=5)
    with pytest.raises(ErreurDepot, match="sans article"):
        ajouter_objet(session, face, "plage", 10, 10, largeur=10, hauteur=10, article="acme:GT-40x60")
    from tableau.db.depot_schemas import creer_page

    porte = creer_page(session, pr["projet"], "32", "Porte", "=A1+S01", type_="implantation", vue="porte")
    with pytest.raises(ErreurDepot, match="vue de face"):
        ajouter_objet(session, porte, "plage", 10, 10, largeur=10, hauteur=10)
    s = scene(session, face)
    assert [x["nom"] for x in s["plages"]] == ["PR1"] and s["plages"][0]["de"][2] == 4.5 + 0
    assert s["plages"][0]["a"][2] == 64.5


def test_plage_controle_hors_ligne(pr, session):
    pc1, pc2, _pr1 = _derriere(session, pr)
    router(session, pr["face"], trace_plage="orthogonal")
    assert not [c for c in controler_routage(session, pr["projet"]) if c.regle == "implantation.non_routable"
                and G1P in c.message and A1 in c.message]


# --- liste des fils routés, API, ligne de commande, échange XML, macros ----------------------------------------------


def test_liste_des_fils_routes(pr, session):
    from tableau.exports.contexte import contexte_schema

    _forte_section(session, pr)
    _derriere(session, pr)
    router(session, pr["face"])
    lignes = {(x["de"], x["vers"]): x for x in contexte_schema(session, pr["projet"])["fils_routes"]}
    assert lignes[(A1, X11)]["raccordement"] == "diagonal"
    assert lignes[(G1P, A1)]["raccordement"] == "orthogonal" and lignes[(G1P, A1)]["plages"] == "PR1"


def _base_fichier(fabrique, url_base):
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        projet = projet_demo(s)
        _schema(s, projet)
        x = _implantation_routage(s, projet)
        s.commit()
        return url, str(x["face"].id)


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    url, face = _base_fichier(fabrique, url_base)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    r = c.post(f"/pages/{face}/objets_implantation", json={"type": "plage", "x": 290, "y": 60, "largeur": 80, "hauteur": 270,
                                                         "z": -5})
    assert r.status_code == 200 and r.json()["designation"] == "PR1"
    pl = r.json()["id"]
    o = next(x for x in c.get(f"/pages/{face}/implantation").json()["objets"] if x["id"] == pl)
    assert (o["type"], o["nom"], o["z"], o["z2"]) == ("plage", "plage de routage", -5, -50)
    assert c.patch(f"/objets_implantation/{pl}", json={"z2": -60}).status_code == 200
    assert c.patch(f"/objets_implantation/{pl}", json={"z": -60}).status_code == 422  # sans profondeur
    d = c.post(f"/pages/{face}/routage", json={"diagonale_section": 1, "trace_plage": "orthogonal"}).json()
    assert d["parametres"]["diagonale_section"] == 1 and d["parametres"]["trace_plage"] == "orthogonal"
    assert d["parametres"]["surcharges"] == ["diagonale_section", "trace_plage"]
    assert c.post(f"/pages/{face}/routage", json={"trace_plage": "x"}).status_code == 422
    s = c.get(f"/pages/{face}/3d").json()
    assert s["plages"][0]["nom"] == "PR1" and s["plages"][0]["de"][2] == -55.5


def test_cli(fabrique, url_base, capsys):
    from tableau.cli import main

    url, _face = _base_fichier(fabrique, url_base)
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "plage", "290", "60", "--largeur", "80", "--hauteur", "270",
                 "--z2", "-40"]) == 0
    assert "plage de routage PR1 posé(e)" in capsys.readouterr().out
    assert main([*db, "implantation", "plage", "demo", "P1", "31", "PR1", "--z", "-15"]) == 0
    assert "plage de routage PR1 : 80 × 270 mm, z -15 → -40 mm" in capsys.readouterr().out
    assert main([*db, "implantation", "router", "demo", "P1", "31", "--diagonale-section", "0.5", "--trace-plage", "orthogonal"]) == 0
    assert "routage +S01 : à jour" in capsys.readouterr().out


def test_echange_xml_et_macro(pr, session):
    from tableau.db.depot_implantation import pages_implantation
    from tableau.db.depot_macros import creer_macro
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import instantane
    from tableau.exports.xml_projet import exporter_xml

    face, p = pr["face"], pr["projet"]
    pl = ajouter_objet(session, face, "plage", 290, 60, largeur=80, hauteur=270)
    regler_plage(session, pl, z=-12, z2=-48)
    session.flush()
    xml = exporter_xml(session, p)
    assert b'type="plage"' in xml
    r = importer_xml(session, xml, "COPIE")
    assert r["ecrit"] and r["constats"] == []
    session.flush()
    copie = next(pg for pg in pages_implantation(session, projet_par_code(session, p.profil, "COPIE")) if pg.numero == "31")
    assert next(o for o in copie.objets_implantation if o.type == "plage").proprietes == {"z": -12, "z2": -48}
    m = creer_macro(session, face, "plage", (280, 50, 380, 340))
    objets = m["variantes"][0]["objets_implantation"]
    assert any(o["type"] == "plage" and o.get("z") == -12 and o.get("z2") == -48 for o in objets)
    i = instantane(session, p)
    assert any("PR1/plage" in o and "z=-12" in o for x in i["pages"].values() for o in x.get("objets_implantation", []))


def test_regles_et_textes():
    from tableau.constats import msg
    from tableau.regles import CATALOGUE

    assert "implantation.plage" in CATALOGUE
    t = msg("implantation.plage", nom="-K1", designation="PR1")
    assert t.texte("de") == "-K1 liegt im Verlegebereich PR1: wird beim Routen ignoriert"
    assert t.texte("en") == "-K1 is inside routing range PR1: ignored by routing"
