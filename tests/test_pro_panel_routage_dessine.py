"""Pro Panel, suite (routage) : tracé d'une connexion dessiné point par point (comme une connexion « frei verlegt »
d'EPLAN Pro Panel, dont on place les points de contrôle dans l'espace de montage) : points de passage accrochés aux
porteurs ou libres, validés (sur leur porteur, hors des objets pleins, plaque traversée dans un passage de câblage),
longueur et remplissage, statut et contrôle `implantation.trace_impose`, routage périmé ; API, ligne de commande,
scène 3D, échange XML, liste des fils routés (SQLite et PostgreSQL)."""

from __future__ import annotations

import math

import pytest

from tableau import courbe_trace
from tableau.db.depot import ErreurDepot
from tableau.db.depot_3d import construire, scene
from tableau.db.depot_implantation import ajouter_objet, deplacer, redimensionner
from tableau.db.depot_routage import (
    controler_routage,
    effacer_trace,
    etat,
    imposer_trace,
    lire_points,
    lire_traces,
    router,
)

from .test_pro_panel_routage import A1, G1P, X11, _fil
from .test_pro_panel_routage import _implantation as _implantation_routage
from .test_schemas import _schema, projet_demo

CLE = f"{G1P}|{A1}"
POINTS = [{"point": [70, 600, 34.5], "porteur": "G3"}, {"point": [300, 730, 34.5], "porteur": "G1"}]
"""Par G3 (au milieu de sa hauteur), puis G1 : un tracé que le plus court chemin (G2;G3;G1) ne prend pas."""


@pytest.fixture
def pr(session):
    projet = projet_demo(session)
    s = _schema(session, projet)
    return {"projet": projet, **s, **_implantation_routage(session, projet)}


def _longueur(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def test_lire_points():
    assert lire_points("70,600,34.5@G3; 300,730,34.5") == ([[70, 600, 34.5], [300, 730, 34.5]], ["G3", None])
    assert lire_points([[1, 2, 3, "C1"], {"x": 4, "y": 5, "z": 6}]) == ([[1, 2, 3], [4, 5, 6]], ["C1", None])
    with pytest.raises(ErreurDepot, match="point illisible"):
        lire_points("1,2@G1")
    with pytest.raises(ErreurDepot, match="point illisible"):
        lire_points([["a", 2, 3]])
    with pytest.raises(ErreurDepot, match="200 points de passage au plus"):
        lire_points([[i, 0, 0] for i in range(201)])


def test_trace_dessine(pr, session):
    face = pr["face"]
    avant = _fil(router(session, face), G1P, A1)
    assert avant["chemin"] == "G2;G3;G1" and len(avant["bouts"]) == 2
    imposer_trace(session, face, CLE, points=POINTS)
    assert etat(session, face)[1]  # périmé jusqu'au prochain routage
    (t,) = lire_traces(session, face)
    assert t["dessine"] and not t["fige"] and t["points"] == [[70, 600, 34.5], [300, 730, 34.5]] and t["porteurs"] == ["G3", "G1"]
    r = router(session, face)
    f = _fil(r, G1P, A1)
    a, b = avant["bouts"]
    assert f["statut"] == "route" and f["chemin"] == "G3;G1"
    # Le fil part tangent à la direction de son raccordement (vers le haut ou le bas de l'appareil), passe par ses
    # points (coins vifs) et entre de même dans le raccordement d'arrivée.
    assert f["sens"] == [[0, -1, 0], [0, 1, 0]], f["sens"]
    assert f["points"][0] == [round(c, 1) for c in a] and f["points"][-1] == [round(c, 1) for c in b]
    assert [70, 600, 34.5] in f["points"] and [300, 730, 34.5] in f["points"] and len(f["points"]) > 4
    assert f["trace"] == {"passages": [], "fige": False, "dessine": True, "points": t["points"], "porteurs": ["G3", "G1"]}
    # Longueur : celle de la courbe + réserves + longueur supplémentaire, comme le reste du routage ; plus longue que
    # les segments droits.
    c = courbe_trace.construire([tuple(a), (70, 600, 34.5), (300, 730, 34.5), tuple(b)], [None, None], f["sens"])
    assert f["longueur_reseau"] == round(courbe_trace.longueur(c), 1) > round(_longueur([a, *t["points"], b]), 1)
    assert f["longueur"] == round(f["longueur_reseau"] + f["reserve_de"] + f["reserve_vers"] + r.parametres["longueur_supplementaire"])
    # Remplissage : le fil compte dans les porteurs où il est accroché (plus dans G2).
    par = {x["designation"]: x for x in r.remplissage}
    assert f["porteurs"] == [par["G3"]["id"], par["G1"]["id"]] and par["G3"]["fils"] >= 1
    assert not etat(session, face)[1]
    # Point déplacé (nouveau tracé) : périmé de nouveau.
    imposer_trace(session, face, CLE, points=[POINTS[1]])
    assert etat(session, face)[1]
    assert _fil(router(session, face), G1P, A1)["chemin"] == "G1"
    # Retiré : le plus court chemin reprend.
    assert effacer_trace(session, face, CLE)
    assert _fil(router(session, face), G1P, A1)["chemin"] == "G2;G3;G1"


def test_refus(pr, session):
    face = pr["face"]
    with pytest.raises(ErreurDepot, match="G9 absent du réseau"):
        imposer_trace(session, face, CLE, points=[[70, 600, 34.5, "G9"]])
    with pytest.raises(ErreurDepot, match=r"le point \(300; 600; 34.5\) n'est pas sur G1"):
        imposer_trace(session, face, CLE, points=[[300, 600, 34.5, "G1"]])
    with pytest.raises(ErreurDepot, match="des points de passage seuls"):
        imposer_trace(session, face, CLE, "G3", points=POINTS)
    with pytest.raises(ErreurDepot, match="point illisible"):
        imposer_trace(session, face, CLE, points="x,y,z")
    assert lire_traces(session, face) == []


def test_porteur_deplace_et_objet(pr, session):
    face, p = pr["face"], pr["projet"]
    imposer_trace(session, face, CLE, points=POINTS)
    deplacer(session, pr["g3"], pr["g3"].x + 30, pr["g3"].y)  # G3 déplacée : le point accroché la suit
    f = _fil(router(session, face), G1P, A1)
    assert f["statut"] == "route" and f["chemin"] == "G3;G1"
    assert f["trace"]["points"] == [[100, 600, 34.5], [300, 730, 34.5]] and [100, 600, 34.5] in f["points"]
    assert lire_traces(session, face)[0]["points"][0] == [70, 600, 34.5]  # (le point mémorisé ne change pas)
    redimensionner(session, pr["g3"], longueur=80)  # G3 raccourcie au-delà du point : il ne peut plus la suivre
    f = _fil(router(session, face), G1P, A1)
    assert (f["statut"], f["raison"], f["manque"]) == ("trace_impossible", "hors_porteur", "G3")
    c = [x for x in controler_routage(session, p) if x.regle == "implantation.trace_impose"]
    assert c and "tracé dessiné accroché à G3, mais le point n'y est plus" in c[0].message
    assert "gezeichnete Verlegestrecke an G3 gefangen" in c[0].texte("de")
    assert "drawn routing track snapped to G3" in c[0].texte("en")
    # Point libre dans un appareil : un fil passe autour, pas au travers.
    k1 = next(x for x in construire(session, face).elements if x.nom == "-K1")
    centre = [(k1.x + k1.x1) / 2, (k1.y + k1.y1) / 2, (k1.z + k1.z1) / 2]
    imposer_trace(session, face, CLE, points=[centre])
    f = _fil(router(session, face), G1P, A1)
    assert (f["statut"], f["raison"], f["manque"]) == ("trace_impossible", "objet", "-K1")
    assert any("un point du tracé dessiné est dans -K1" in x.message for x in controler_routage(session, p))


def test_plaque_traversee_dans_un_passage(pr, session):
    """Derrière la plaque : la traverser hors d'un passage de câblage est impossible ; par deux passages, PC1 (dans G2) et
    PC2 (dans G1), le fil passe, et chaque passage ajoute sa longueur supplémentaire."""
    face, p = pr["face"], pr["projet"]
    dessin = [[330, 480, 10], [330, 480, -20], [330, 730, -20], [330, 730, 10]]
    imposer_trace(session, face, CLE, points=dessin)
    f = _fil(router(session, face), G1P, A1)
    assert (f["statut"], f["raison"], f["manque"]) == ("trace_impossible", "plaque", "P1")
    assert any("le tracé dessiné traverse P1 hors d'un passage de câblage" in x.message for x in controler_routage(session, p))
    ajouter_objet(session, face, "passage", 300, 310, largeur=60, hauteur=20)  # PC1, centre (330, 480)
    ajouter_objet(session, face, "passage", 300, 60, largeur=60, hauteur=20)  # PC2, centre (330, 730)
    session.flush()
    imposer_trace(session, face, CLE, points=[[*dessin[0], "PC1"], [*dessin[1], "PC1"], [*dessin[2], "PC2"], [*dessin[3], "PC2"]])
    r = router(session, face)
    f = _fil(r, G1P, A1)
    assert f["statut"] == "route" and f["chemin"] == "PC1;PC2" and f["passages"] == ["PC1", "PC2"]
    assert f["longueur_passages"] == 4
    assert f["longueur"] == round(f["longueur_reseau"] + f["reserve_de"] + f["reserve_vers"] + r.parametres["longueur_supplementaire"] + 4)
    # Points libres derrière la plaque, mais traversée dans les passages : compté de même (passages traversés).
    imposer_trace(session, face, CLE, points=dessin)
    f = _fil(router(session, face), G1P, A1)
    assert f["statut"] == "route" and f["passages"] == ["PC1", "PC2"]


def test_rayon_de_courbure(pr, session):
    face = pr["face"]
    imposer_trace(session, face, CLE, points=POINTS)
    f = _fil(router(session, face, rayon_facteur=4, courbure_longueur=True), G1P, A1)
    assert f["rayon_courbure"] and f["coudes"] >= 1 and f["raccourci_courbure"] > 0


def test_liste_des_fils_et_scene(pr, session):
    from tableau.exports.contexte import contexte_schema

    face, p = pr["face"], pr["projet"]
    imposer_trace(session, face, CLE, points=POINTS)
    imposer_trace(session, face, f"{A1}|{X11}", "G1")
    router(session, face)
    lignes = {(x["de"], x["vers"]): x for x in contexte_schema(session, p)["fils_routes"]}
    assert lignes[(G1P, A1)]["trace"] == "dessiné" and lignes[(A1, X11)]["trace"] == "imposé"
    s = scene(session, face)
    assert {x["nom"] for x in s["porteurs"]} >= {"G1", "G2", "G3"}
    g1 = next(x for x in s["porteurs"] if x["nom"] == "G1")
    assert (g1["type"], g1["de"], g1["a"]) == ("goulotte", [50, 730, 34.5], [550, 730, 34.5])
    f = next(x for x in s["fils"] if x["cle"] == CLE)
    assert f["trace"]["dessine"] and len(f["bouts"]) == 2
    # Non routé (tracé impossible) : ses bouts restent dans la scène, pour redessiner le tracé.
    imposer_trace(session, face, CLE, points=[[330, 480, -20]])
    router(session, face)
    x = next(x for x in scene(session, face)["routage"]["non_routes"] if x["cle"] == CLE)
    assert x["raison"] == "plaque" and len(x["bouts"]) == 2


def test_echange_xml(pr, session):
    from tableau.db.depot_implantation import pages_implantation
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    face, p = pr["face"], pr["projet"]
    imposer_trace(session, face, CLE, points=POINTS)
    session.flush()
    xml = exporter_xml(session, p)
    assert b'dessine="true"' in xml
    r = importer_xml(session, xml, "COPIE")
    assert r["ecrit"] and r["constats"] == []
    session.flush()
    copie = next(pg for pg in pages_implantation(session, projet_par_code(session, p.profil, "COPIE")) if pg.numero == "31")
    (t,) = lire_traces(session, copie)
    assert t["dessine"] and t["porteurs"] == ["G3", "G1"]
    assert _fil(router(session, copie), G1P, A1)["chemin"] == "G3;G1"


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
    assert c.post(f"/pages/{face}/routage", json={"reserve": 50}).status_code == 200
    r = c.put(f"/pages/{face}/routage/traces", json={"cle": CLE, "points": POINTS, "router": True})
    assert r.status_code == 200
    d = r.json()
    assert d["etat"] == "a_jour" and d["parametres"]["reserve"] == 50  # routé de nouveau, réglages gardés
    f = next(x for x in d["liste"] if x["cle"] == CLE)
    assert f["chemin"] == "G3;G1" and f["trace"]["dessine"]
    assert d["traces"][0]["dessine"] and d["traces"][0]["points"][0] == [70, 600, 34.5]
    s = c.get(f"/pages/{face}/3d").json()
    assert any(x["nom"] == "G3" for x in s["porteurs"]) and next(x for x in s["fils"] if x["cle"] == CLE)["trace"]["dessine"]
    r = c.put(f"/pages/{face}/routage/traces", json={"cle": CLE, "points": [[300, 600, 34.5, "G1"]]})
    assert r.status_code == 422 and "n'est pas sur G1" in r.text
    r = c.delete(f"/pages/{face}/routage/traces", params={"cle": CLE, "router": True})
    assert r.status_code == 200 and r.json()["etat"] == "a_jour" and r.json()["traces"] == []


def test_cli(fabrique, url_base, capsys):
    from tableau.cli import main

    url, _face = _base_fichier(fabrique, url_base)
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "implantation", "trace", "demo", "P1", "31", CLE, "--points", "70,600,34.5@G3;300,730,34.5@G1"]) == 0
    assert f"{CLE} : dessiné, 70,600,34.5@G3;300,730,34.5@G1" in capsys.readouterr().out
    assert main([*db, "implantation", "router", "demo", "P1", "31"]) == 0
    assert "tracé dessiné (2 point(s))" in capsys.readouterr().out
    assert main([*db, "implantation", "trace", "demo", "P1", "31", CLE, "--points", "300,600,34.5@G1"]) != 0
