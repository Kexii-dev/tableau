"""Pro Panel, suite (routage, tracé dessiné, fin) : alignement tangentiel d'un point de la courbe sur l'arête d'un objet
(« Kurvenverlauf tangential ausrichten » d'EPLAN) et départ tangent à la direction du point de raccordement (EPLAN
aligne une connexion « frei verlegt » sur la direction de ses points de raccordement) : calcul partagé serveur et
éditeur (comparé par node), lecture des points, mémoire, routage, rayon contrôlé aux raccordements, scène, ligne de
commande (SQLite et PostgreSQL)."""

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
from tableau.db.depot_routage import (
    Raccordement,
    controler_routage,
    etat,
    imposer_trace,
    lire_dessin,
    lire_traces,
    router,
    sens_raccordement,
)
from tableau.db.schemas import TraceRoutage

from .test_pro_panel_routage import A1, G1P, _fil
from .test_pro_panel_routage_dessine import CLE, _base_fichier
from .test_pro_panel_routage_dessine import pr as pr  # noqa: F401 (fixture)

JS = Path(__file__).resolve().parents[1] / "src" / "tableau" / "editeur" / "courbe_trace.js"
POINTS = [{"point": [70, 600, 34.5], "porteur": "G3"}, {"point": [300, 730, 34.5], "porteur": "G1"}]


def _unitaire(v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


# --- la courbe -------------------------------------------------------------------------------------------------


def test_alignement_tangentiel():
    """Un point aligné a pour tangente la direction donnée (l'arête), quel que soit le tracé autour ; sans tension, il
    en prend une de 1 ; l'angle n'y joue plus."""
    noeuds = [(0, 0, 0), (100, 0, 0), (100, 100, 0)]
    c = courbe_trace.construire(noeuds, [(0, 0, (0, 3, 0))])
    assert c.courbe
    q0, q1 = c.troncons
    assert _unitaire([q0[3][i] - q0[2][i] for i in range(3)]) == pytest.approx((0, 1, 0))  # arrivée au point : verticale
    assert _unitaire([q1[1][i] - q1[0][i] for i in range(3)]) == pytest.approx((0, 1, 0))  # départ du point : verticale
    assert math.dist(q1[1], q1[0]) == pytest.approx(math.dist(noeuds[1], noeuds[2]) / 3)  # tension 1
    assert courbe_trace.points(c) == courbe_trace.points(courbe_trace.construire(noeuds, [(1, 45, (0, 1, 0))]))
    # Sens inverse (Maj d'EPLAN) : autre courbe.
    assert courbe_trace.points(courbe_trace.construire(noeuds, [(1, 0, (0, -1, 0))])) != courbe_trace.points(c)


def test_depart_tangent():
    """Le fil sort de son raccordement dans sa direction et entre de même dans le raccordement d'arrivée ; sans
    direction connue, il part droit ; le rayon est mesuré aux raccordements."""
    noeuds = [(0, 0, 0), (100, 50, 0), (200, 0, 0)]
    droit = courbe_trace.construire(noeuds, [None])
    assert not droit.courbe and courbe_trace.construire(noeuds, [None], (None, None)).troncons == droit.troncons
    c = courbe_trace.construire(noeuds, [None], ((0, 2, 0), (0, 1, 0)))
    q0, q1 = c.troncons
    assert len(q0) == 4 and len(q1) == 4
    assert _unitaire([q0[1][i] - q0[0][i] for i in range(3)]) == pytest.approx((0, 1, 0))  # sort vers le haut
    assert _unitaire([q1[3][i] - q1[2][i] for i in range(3)]) == pytest.approx((0, -1, 0))  # entre par le haut
    assert q0[2] == noeuds[1] and q1[1] == noeuds[1]  # le point de passage reste un coin vif
    assert courbe_trace.longueur(c) > courbe_trace.longueur(droit)
    assert sorted(courbe_trace.rayons_aux_points(c)) == [0, 2]
    # Un seul côté connu (entrée de câble à l'arrivée) : l'arrivée reste droite.
    d = courbe_trace.construire(noeuds, [None], ((0, 1, 0), None))
    assert len(d.troncons[0]) == 4 and len(d.troncons[1]) == 2 and sorted(courbe_trace.rayons_aux_points(d)) == [0]


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
def test_meme_courbe_dans_l_editeur():
    """L'aperçu de l'éditeur (courbe_trace.js) calcule la même courbe que le serveur, alignement et départ tangent
    compris."""
    noeuds = [[0, 0, 4.5], [70, 600, 34.5], [300, 730, 34.5], [500, 500, -20], [550, 300, 34.5]]
    reglages = [[1, 0, None], [0, 30, [1, 0, 0]], [0.5, 0, [0, -1, 1]]]
    sens = [[0, 1, 0], [0, 0, 1]]
    script = (f"import * as c from {json.dumps(JS.as_uri())};\n"
              f"const n = {json.dumps(noeuds)}, r = {json.dumps(reglages)}.map((x) => x && {{ tension: x[0], angle: x[1], aligne: x[2] }});\n"
              f"const k = c.construire(n, r, {json.dumps(sens)}), e = c.echantillonner(n, r, {json.dumps(sens)});\n"
              "console.log(JSON.stringify({ points: c.points(k), longueur: c.longueur(k), rayons: c.rayonsAuxPoints(k), e }));\n")
    js = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True).stdout)
    c = courbe_trace.construire([tuple(p) for p in noeuds], [tuple(x) for x in reglages], tuple(sens))
    py = courbe_trace.points(c)
    assert len(js["points"]) == len(py)
    assert max(math.dist(a, b) for a, b in zip(js["points"], py)) < 1e-6
    assert abs(js["longueur"] - courbe_trace.longueur(c)) < 1e-6 and abs(js["e"]["longueur"] - courbe_trace.longueur(c)) < 1e-6
    rayons = courbe_trace.rayons_aux_points(c)
    assert {int(k): v for k, v in js["rayons"].items()} == pytest.approx(rayons) and 0 in rayons and 4 in rayons


def test_lire_dessin_aligne():
    assert lire_dessin("70,600,34.5@G3~1,15^0,2,0;1,2,3^1,0,0;4,5,6")[2] == [(1, 15, [0, 1, 0]), (1, 0, [1, 0, 0]), None]
    assert lire_dessin([{"point": [1, 2, 3], "aligne": [3, 4, 0]}])[2] == [(1, 0, [0.6, 0.8, 0])]
    assert lire_dessin([[1, 2, 3, None, 0.5, 0, [0, 0, -1]]])[2] == [(0.5, 0, [0, 0, -1])]
    for x in ("1,2,3^0,0,0", "1,2,3^1,2", "1,2,3^a,b,c"):
        with pytest.raises(ErreurDepot, match="point illisible"):
            lire_dessin(x)


def test_sens_raccordement():
    assert sens_raccordement(Raccordement((0, 0, 0), 0, cote="haut")) == (0, 1, 0)
    assert sens_raccordement(Raccordement((0, 0, 0), 0, cote="gauche", normale=(0, 0, 1))) == (-1, 0, 0)
    assert sens_raccordement(Raccordement((0, 0, 0), 0, True, normale=(0, 0, -1))) == (0, 0, -1)  # appareil de porte
    assert sens_raccordement(Raccordement((0, 0, 0), 0)) is None  # entrée de câble


# --- routage --------------------------------------------------------------------------------------------------


def test_trace_aligne_et_depart_tangent(pr, session):  # noqa: F811
    face, p = pr["face"], pr["projet"]
    imposer_trace(session, face, CLE, points=POINTS)
    f = _fil(router(session, face), G1P, A1)
    a, b = f["bouts"]
    assert f["sens"] == [[0, -1, 0], [0, 1, 0]]
    # Les premiers points routés partent dans la direction du raccordement (vers le bas), les derniers y entrent.
    assert f["points"][1][1] < a[1] and abs(f["points"][1][0] - a[0]) < 1
    assert f["points"][-2][1] > b[1] and abs(f["points"][-2][0] - b[0]) < 1
    # Aligné sur l'arête verticale de G3 au premier point : mémorisé, rendu, routé autrement.
    imposer_trace(session, face, CLE, points=[{**POINTS[0], "aligne": [0, -5, 0]}, POINTS[1]])
    assert etat(session, face)[1]
    t = session.query(TraceRoutage).one()
    assert t.points[0][3]["aligne"] == [0, -1, 0] and t.points[0][3]["tension"] == 1
    (lu,) = lire_traces(session, face)
    assert lu["courbes"] == [{"tension": 1, "angle": 0, "aligne": [0, -1, 0]}, None]
    g = _fil(router(session, face), G1P, A1)
    assert g["statut"] == "route" and g["trace"]["courbes"][0]["aligne"] == [0, -1, 0]
    c = courbe_trace.construire([tuple(a), (70, 600, 34.5), (300, 730, 34.5), tuple(b)], [(1, 0, [0, -1, 0]), None], g["sens"])
    assert g["longueur_reseau"] == round(courbe_trace.longueur(c), 1) != f["longueur_reseau"]
    k = g["points"].index([70, 600, 34.5])  # au point, la courbe est verticale
    assert abs(g["points"][k + 1][0] - 70) < 0.5 and g["points"][k + 1][1] < 600
    # Scène : la direction des raccordements et l'alignement, pour l'éditeur.
    s = scene(session, face)
    x = next(x for x in s["fils"] if x["cle"] == CLE)
    assert x["sens"] == [[0, -1, 0], [0, 1, 0]] and x["trace"]["courbes"][0]["aligne"] == [0, -1, 0]
    assert all(y.get("sens") for y in s["fils"])  # les fils non dessinés aussi (pour l'outil)
    # Rayon trop serré au raccordement : il est nommé.
    h = _fil(router(session, face, rayon_facteur=1000), G1P, A1)
    assert h["de"] in h["courbure_serree"] and h["vers"] in h["courbure_serree"]
    assert any(c.regle == "implantation.rayon_courbure" and G1P in c.message for c in controler_routage(session, p))


def test_routage_perime_par_le_nouveau_calcul(pr, session):  # noqa: F811
    """Un routage mémorisé avec un tracé dessiné, calculé avant le départ tangent, est périmé (à refaire)."""
    from tableau.db.depot_routage import entrees

    face = pr["face"]
    imposer_trace(session, face, CLE, points=POINTS)
    e = entrees(session, face)
    avec = e.empreinte()
    e.traces = {k: {**v, "fige": True} for k, v in e.traces.items()}
    assert e.empreinte() != avec  # (le marqueur ne vaut que pour les tracés dessinés)


def test_cli(fabrique, url_base, capsys):
    from tableau.cli import main

    url, _face = _base_fichier(fabrique, url_base)
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "implantation", "trace", "demo", "P1", "31", CLE, "--points", "70,600,34.5@G3^0,-1,0;300,730,34.5@G1"]) == 0
    assert f"{CLE} : dessiné, 70,600,34.5@G3~1^0,-1,0;300,730,34.5@G1" in capsys.readouterr().out
    assert main([*db, "implantation", "router", "demo", "P1", "31"]) == 0
    sortie = capsys.readouterr().out
    assert "courbe départ r " in sortie and ", arrivée r " in sortie
