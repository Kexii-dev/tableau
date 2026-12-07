"""Pro Panel, suite (routage, tracé dessiné) : courbes du tracé dessiné (courbure et pente de la tangente réglées à chaque
point, comme les touches [Home], [End] et [Tab] d'une connexion « frei verlegt » d'EPLAN), longueur réelle de la
courbe, rayon de courbure contrôlé ; point accroché qui suit son porteur déplacé ; même calcul de la courbe dans
l'éditeur (`editeur/courbe_trace.js`, comparé par node) ; API, ligne de commande, scène 3D, échange XML."""

from __future__ import annotations

import json
import math
import shutil
import subprocess
from pathlib import Path

import pytest

from tableau import courbe_trace
from tableau.db.depot import ErreurDepot
from tableau.db.depot_3d import scene
from tableau.db.depot_implantation import ajouter_objet, deplacer, redimensionner, regler_plage, supprimer
from tableau.db.depot_routage import controler_routage, imposer_trace, lire_dessin, lire_traces, router

from .test_pro_panel_routage import A1, G1P, _fil
from .test_pro_panel_routage_dessine import CLE, _base_fichier
from .test_pro_panel_routage_dessine import pr as pr  # noqa: F401 (fixture)

JS = Path(__file__).resolve().parents[1] / "src" / "tableau" / "editeur" / "courbe_trace.js"
COURBES = [{"point": [70, 600, 34.5], "porteur": "G3", "tension": 1}, {"point": [300, 730, 34.5], "porteur": "G1"}]
"""Le tracé dessiné de base (G3 puis G1), son premier point courbé."""


def _longueur(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


# --- la courbe -------------------------------------------------------------------------------------------------


def test_courbe_et_coin_vif():
    noeuds = [(0, 0, 0), (100, 0, 0), (100, 100, 0)]
    vif = courbe_trace.construire(noeuds, [None])
    assert not vif.courbe and courbe_trace.points(vif) == noeuds and courbe_trace.longueur(vif) == 200
    c = courbe_trace.construire(noeuds, [(1, 0)])
    assert c.courbe
    pts = courbe_trace.points(c)
    assert pts[0] == noeuds[0] and pts[-1] == noeuds[-1] and len(pts) > 10
    assert any(math.dist(p, noeuds[1]) < 1e-9 for p in pts)  # la courbe passe par son point de contrôle
    # Longueur réelle : la courbe passe par le point en arrondissant le coin, plus longue que la polyligne ; c'est celle
    # des points qui la dessinent, à l'échantillonnage près.
    assert 200 < courbe_trace.longueur(c) < 230
    assert abs(courbe_trace.longueur(c) - _longueur(pts)) < 0.5
    (r,) = courbe_trace.rayons_aux_points(c).values()
    # Autre tension : autre courbure ; tangente tournée : la courbe change.
    (r2,) = courbe_trace.rayons_aux_points(courbe_trace.construire(noeuds, [(2, 0)])).values()
    assert r > 0 and r2 > 0 and abs(r - r2) > 1
    assert courbe_trace.points(courbe_trace.construire(noeuds, [(1, 30)])) != pts
    assert courbe_trace.borner(5, -200) == (2, -90)


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
def test_meme_courbe_dans_l_editeur():
    """L'aperçu de l'éditeur (courbe_trace.js) et le serveur calculent la même courbe."""
    noeuds = [[0, 0, 4.5], [70, 600, 34.5], [300, 730, 34.5], [500, 500, -20], [550, 300, 34.5]]
    reglages = [[1, 0], [0.5, 30], None]
    script = (f"import * as c from {json.dumps(JS.as_uri())};\n"
              f"const n = {json.dumps(noeuds)}, r = {json.dumps(reglages)}.map((x) => x && {{ tension: x[0], angle: x[1] }});\n"
              "const k = c.construire(n, r);\n"
              "console.log(JSON.stringify({ points: c.points(k), longueur: c.longueur(k), rayons: c.rayonsAuxPoints(k) }));\n")
    sortie = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True).stdout
    js = json.loads(sortie)
    c = courbe_trace.construire([tuple(p) for p in noeuds], [tuple(x) if x else None for x in reglages])
    py = courbe_trace.points(c)
    assert len(js["points"]) == len(py)
    assert max(math.dist(a, b) for a, b in zip(js["points"], py)) < 1e-6
    assert abs(js["longueur"] - courbe_trace.longueur(c)) < 1e-6
    assert {int(k): v for k, v in js["rayons"].items()} == pytest.approx(courbe_trace.rayons_aux_points(c))


def test_lire_dessin():
    assert lire_dessin("70,600,34.5@G3~1,15;300,730,34.5~0.5;1,2,3") == (
        [[70, 600, 34.5], [300, 730, 34.5], [1, 2, 3]], ["G3", None, None], [(1, 15), (0.5, 0), None])
    assert lire_dessin([[1, 2, 3, "C1", 2, -90], {"point": [4, 5, 6], "courbe": {"tension": 0.25}}])[2] == [(2, -90), (0.25, 0)]
    with pytest.raises(ErreurDepot, match="courbe hors bornes"):
        lire_dessin([{"point": [1, 2, 3], "tension": 3}])
    with pytest.raises(ErreurDepot, match="courbe hors bornes"):
        lire_dessin("1,2,3~1,120")
    with pytest.raises(ErreurDepot, match="point illisible"):
        lire_dessin("1,2,3~1,2,3")


# --- tracé courbé ---------------------------------------------------------------------------------------------


def test_trace_courbe(pr, session):  # noqa: F811
    face = pr["face"]
    droit = _fil(router(session, face), G1P, A1)
    imposer_trace(session, face, CLE, points=[{**COURBES[0], "tension": 0}, COURBES[1]])
    vif = _fil(router(session, face), G1P, A1)
    imposer_trace(session, face, CLE, points=COURBES)
    (t,) = lire_traces(session, face)
    assert t["points"][0] == [70, 600, 34.5] and t["courbes"] == [{"tension": 1, "angle": 0}, None]
    r = router(session, face)
    f = _fil(r, G1P, A1)
    assert f["statut"] == "route" and f["chemin"] == "G3;G1" and droit["bouts"] == f["bouts"]
    # Les points routés dessinent la courbe ; longueur : celle de la courbe, plus courte que la polyligne au coin vif.
    assert len(f["points"]) > len(vif["points"]) + 10 and [70, 600, 34.5] in f["points"]
    c = courbe_trace.construire([tuple(f["bouts"][0]), (70, 600, 34.5), (300, 730, 34.5), tuple(f["bouts"][1])], [(1, 0), None],
                                f["sens"])
    assert f["longueur_reseau"] == round(courbe_trace.longueur(c), 1) != vif["longueur_reseau"]
    assert abs(f["longueur_reseau"] - _longueur(f["points"])) < 1
    assert f["longueur"] == round(f["longueur_reseau"] + f["reserve_de"] + f["reserve_vers"] + r.parametres["longueur_supplementaire"])
    assert f["trace"]["courbes"] == [{"tension": 1, "angle": 0}, None]
    # Rayon de la courbe au point courbé, et aux deux raccordements (départ et arrivée tangents).
    assert [k["point"] for k in f["courbes"]] == [0, 1, 3] and all(k["rayon"] > 0 for k in f["courbes"])
    # Tangente tournée : autre courbe, autre longueur.
    imposer_trace(session, face, CLE, points=[{**COURBES[0], "angle": 45}, COURBES[1]])
    g = _fil(router(session, face), G1P, A1)
    assert g["longueur_reseau"] != f["longueur_reseau"] and g["trace"]["courbes"][0] == {"tension": 1, "angle": 45}
    # Scène 3D : la courbe et ses réglages, pour rouvrir le tracé dans l'éditeur.
    s = scene(session, face)
    x = next(x for x in s["fils"] if x["cle"] == CLE)
    assert x["trace"]["courbes"][0]["angle"] == 45 and [k["point"] for k in x["courbes"]] == [0, 1, 3]
    assert next(p for p in s["pages"] if p["id"] == str(face.id))["origine"] == [0, 800]  # repère de la page de face


def test_rayon_de_la_courbe(pr, session):  # noqa: F811
    """Rayon de courbure : celui de la courbe au point courbé est contrôlé (sans raccourci : la courbe a sa longueur) ;
    trop serré, c'est le porteur du point (ou `P1`) qui est nommé."""
    face, p = pr["face"], pr["projet"]
    imposer_trace(session, face, CLE, points=COURBES)
    f = _fil(router(session, face, rayon_facteur=1, courbure_longueur=True), G1P, A1)
    r_courbe = f["courbes"][0]["rayon"]
    assert f["rayon_courbure"] < r_courbe and "G3" not in f["courbure_serree"]
    facteur = math.ceil(r_courbe / f["diametre"]) + 1  # un rayon minimal plus grand que celui de la courbe
    f = _fil(router(session, face, rayon_facteur=facteur, courbure_longueur=True), G1P, A1)
    assert f["rayon_courbure"] > r_courbe and "G3" in f["courbure_serree"]
    assert any(x.regle == "implantation.rayon_courbure" and "G3" in x.message for x in controler_routage(session, p))
    # Point libre courbé : nommé P1.
    imposer_trace(session, face, CLE, points=[{"point": [150, 600, 34.5], "tension": 1}, COURBES[1]])
    f = _fil(router(session, face, rayon_facteur=1000), G1P, A1)
    assert "P1" in f["courbure_serree"]
    # Coin vif : compté comme avant (raccourci), mais pas le point courbé.
    imposer_trace(session, face, CLE, points=[{**COURBES[0], "tension": 0}, COURBES[1]])
    vif = _fil(router(session, face, rayon_facteur=4, courbure_longueur=True), G1P, A1)
    imposer_trace(session, face, CLE, points=COURBES)
    courbe = _fil(router(session, face, rayon_facteur=4, courbure_longueur=True), G1P, A1)
    assert courbe["coudes"] == vif["coudes"] - 1


# --- point accroché qui suit son porteur ------------------------------------------------------------------------


def test_point_suit_son_porteur(pr, session):  # noqa: F811
    face = pr["face"]
    pl = ajouter_objet(session, face, "plage", 250, 400, largeur=100, hauteur=100)  # plage de x 250 à 350, y 300 à 400 (3D)
    regler_plage(session, pl, z=10, z2=60)  # devant la plaque
    (plage,) = [x for x in scene(session, face)["porteurs"] if x["type"] == "plage"]
    z = (plage["de"][2] + plage["a"][2]) / 2
    imposer_trace(session, face, CLE, points=[{"point": [300, 350, z], "porteur": pl.designation}, COURBES[1]])
    assert _fil(router(session, face), G1P, A1)["statut"] == "route"
    deplacer(session, pl, pl.x + 40, pl.y - 20)  # plage déplacée : le point suit (+40 en x, +20 en y vu de face)
    f = _fil(router(session, face), G1P, A1)
    assert f["statut"] == "route" and f["trace"]["points"][0] == [340, 370, z]
    redimensionner(session, pl, largeur=200)  # agrandie : le point reste où il est (toujours dans la plage)
    f = _fil(router(session, face), G1P, A1)
    assert f["statut"] == "route" and f["trace"]["points"][0] == [300, 350, z]
    deplacer(session, pl, pl.x + 300, pl.y)  # agrandie puis déplacée loin : il ne peut plus la suivre
    f = _fil(router(session, face), G1P, A1)
    assert (f["statut"], f["raison"]) == ("trace_impossible", "hors_porteur")
    nom = pl.designation
    supprimer(session, pl)  # supprimée : porteur absent
    session.flush()
    f = _fil(router(session, face), G1P, A1)
    assert (f["statut"], f["raison"], f["manque"]) == ("trace_impossible", "inconnu", nom)


def test_ancrage_memorise(pr, session):  # noqa: F811
    from tableau.db.schemas import TraceRoutage

    face = pr["face"]
    imposer_trace(session, face, CLE, points=[COURBES[0], [150, 600, 34.5]])
    t = session.query(TraceRoutage).one()
    assert t.points[0] == [70, 600, 34.5, {"tension": 1, "angle": 0, "ancrage": [[70, 710, 34.5], [70, 500, 34.5]]}]
    assert t.points[1] == [150, 600, 34.5]  # point libre, coin vif : comme avant


# --- API, ligne de commande, XML ------------------------------------------------------------------------------


def test_api_et_xml(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    url, face = _base_fichier(fabrique, url_base)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    assert c.post(f"/pages/{face}/routage", json={}).status_code == 200
    r = c.put(f"/pages/{face}/routage/traces", json={"cle": CLE, "points": COURBES, "router": True})
    assert r.status_code == 200
    d = r.json()
    f = next(x for x in d["liste"] if x["cle"] == CLE)
    assert f["trace"]["courbes"][0] == {"tension": 1, "angle": 0} and d["traces"][0]["courbes"][0]["tension"] == 1
    r = c.put(f"/pages/{face}/routage/traces", json={"cle": CLE, "points": [{"point": [70, 600, 34.5], "tension": 9}]})
    assert r.status_code == 422 and "courbe hors bornes" in r.text
    s = c.get(f"/pages/{face}/3d").json()
    assert next(x for x in s["fils"] if x["cle"] == CLE)["trace"]["courbes"][0]["tension"] == 1


def test_echange_xml(pr, session):  # noqa: F811
    from tableau.db.depot_implantation import pages_implantation
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    face, p = pr["face"], pr["projet"]
    imposer_trace(session, face, CLE, points=[{**COURBES[0], "angle": 15}, COURBES[1]])
    session.flush()
    r = importer_xml(session, exporter_xml(session, p), "COPIE")
    assert r["ecrit"] and r["constats"] == []
    session.flush()
    copie = next(pg for pg in pages_implantation(session, projet_par_code(session, p.profil, "COPIE")) if pg.numero == "31")
    (t,) = lire_traces(session, copie)
    assert t["courbes"] == [{"tension": 1, "angle": 15}, None]
    deplacer(session, next(o for o in copie.objets_implantation if o.designation == "G3"), 80, 90)  # l'ancrage aussi
    f = _fil(router(session, copie), G1P, A1)
    assert f["statut"] == "route" and f["trace"]["points"][0] == [100, 600, 34.5]


def test_cli(fabrique, url_base, capsys):
    from tableau.cli import main

    url, _face = _base_fichier(fabrique, url_base)
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "implantation", "trace", "demo", "P1", "31", CLE, "--points", "70,600,34.5@G3~1,15;300,730,34.5@G1"]) == 0
    assert f"{CLE} : dessiné, 70,600,34.5@G3~1,15;300,730,34.5@G1" in capsys.readouterr().out
    assert main([*db, "implantation", "router", "demo", "P1", "31"]) == 0
    sortie = capsys.readouterr().out
    assert "tracé dessiné (2 point(s), courbé)" in sortie and "courbe départ r " in sortie and ", P1 r " in sortie
    assert main([*db, "implantation", "trace", "demo", "P1", "31", CLE, "--points", "70,600,34.5@G3~4"]) != 0
