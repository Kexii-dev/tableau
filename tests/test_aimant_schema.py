"""Repères d'alignement et aimant du schéma (pose et déplacement d'un symbole) : le calcul de l'éditeur
(`editeur/aimant_schema.js`) annonce les mêmes liaisons que l'autoconnexion du serveur ; points de ce qu'on va poser
(`POST /pages/{id}/points_pose`), sans rien écrire."""

from __future__ import annotations

import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.schemas.autoconnexion import PointGraphique, relier

from .test_api_schemas import base  # noqa: F401  (fixture)

JS = Path(__file__).resolve().parents[1] / "src" / "tableau" / "editeur" / "aimant_schema.js"
node = pytest.mark.skipif(shutil.which("node") is None, reason="node absent")


def _node(corps: str):
    script = f"import * as m from {json.dumps(JS.as_uri())};\n{corps}"
    return json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True,
                                     check=True).stdout)


@node
def test_liaisons_annoncees_comme_l_autoconnexion():
    """Sur des pages tirées au hasard (points sur la grille, confondus, face à face ou non, points qui bloquent),
    `partenaire` relie exactement les paires que `relier` relie."""
    hasard = random.Random(17)
    directions = ["haut", "bas", "gauche", "droite"]
    pages = []
    for _ in range(40):
        n = hasard.randint(2, 14)
        tires = {(hasard.randint(0, 5) * 2.5, hasard.randint(0, 3) * 2.5, hasard.choice(directions)) for _ in range(n)}
        pages.append([list(p) for p in sorted(tires)])  # deux points identiques (même sens) : cas dégénéré, écarté
    sortie = _node(
        f"const pages = {json.dumps(pages)};\n"
        "console.log(JSON.stringify(pages.map((pts) => { const tous = pts.map(([x, y, direction]) => ({ x, y, direction }));\n"
        "  return tous.map((p) => { const q = m.partenaire(p, tous); return q ? tous.indexOf(q) : null; }); })));\n")
    for pts, partenaires in zip(pages, sortie):
        points = [PointGraphique(i, x, y, d) for i, (x, y, d) in enumerate(pts)]
        paires = {frozenset((s.a, s.b)) for s in relier(points)}
        vus = {frozenset((i, j)) for i, j in enumerate(partenaires) if j is not None}
        assert vus == paires, pts
        assert all(partenaires[j] == i for i, j in enumerate(partenaires) if j is not None)  # réciproque


@node
def test_reperes_et_aimant():
    sortie = _node(
        "const fixes = [{ x: 50, y: 7.5, direction: 'gauche' }, { x: 20, y: 30, direction: 'haut' },\n"
        "  { x: 20, y: 60, direction: 'haut' }, { x: 80, y: 0, direction: null }, { x: -40, y: 12.5, direction: 'gauche' }];\n"
        "const port = [{ x: 0, y: 0, direction: 'droite' }];\n"
        "const r = (b, g, s) => m.aimanter(port, fixes, b, g, s);\n"
        "const bas = [{ x: 0, y: 0, direction: 'bas' }];\n"
        "const passe = [...fixes, { x: 20, y: 45, direction: 'gauche' }];\n"
        "const bloque = [...passe, { x: 20, y: 50, direction: 'bas' }];\n"
        "console.log(JSON.stringify({\n"
        "  accroche: r([10, 8.3], [10, 10], 2), loin: r([10, 9.9], [10, 10], 2), derriere: r([-30, 12], [-30, 10], 4),\n"
        "  horsGrille: m.aimanter(port, [{ x: 50, y: 8, direction: 'gauche' }], [10, 8.3], [10, 10], 2),\n"
        "  liaison: m.reperes(m.placer(port, 10, 7.5), fixes),\n"
        "  alignement: m.reperes(m.placer(port, 10, 0), fixes),\n"
        "  colonne: m.reperes(m.placer(bas, 20, 10), fixes),\n"
        "  passe: m.reperes(m.placer(bas, 20, 40), passe),\n"
        "  obstacle: m.reperes(m.placer(bas, 20, 40), bloque),\n"
        "}));\n")
    # à 0,8 mm de l'alignement face à un point « gauche » : accroché (y = 7,5), x reste sur la grille
    assert sortie["accroche"] == {"x": 10, "y": 7.5, "accroche": {"x": False, "y": True}}
    # au-delà du seuil, derrière le point, ou hors de la grille du serveur : la grille
    assert sortie["loin"]["y"] == 10 and not sortie["loin"]["accroche"]["y"]
    assert sortie["derriere"]["y"] == 10 and sortie["horsGrille"]["y"] == 10
    # face à face sur la même ligne : repère vert (liaison) ; aligné sur un point sans sens : simple alignement
    assert [(r["a"], r["liaison"]) for r in sortie["liaison"]] == [([50, 7.5], True)]
    assert [(r["a"], r["liaison"]) for r in sortie["alignement"]] == [([80, 0], False)]
    # colonne : le premier point « haut » sous le port, pas le suivant
    assert [(r["a"], r["liaison"]) for r in sortie["colonne"]] == [([20, 30], True)]
    # un point horizontal entre les deux ne bloque pas ; un point vertical bloque : simple alignement au plus proche
    assert [(r["a"], r["liaison"]) for r in sortie["passe"]] == [([20, 60], True)]
    assert [(r["a"], r["liaison"]) for r in sortie["obstacle"]] == [([20, 45], False)]


def test_points_pose_sans_rien_ecrire(base):  # noqa: F811
    url, projet = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    page = c.post(f"/projets/{projet}/pages", json={"numero": "21", "structure": "=A1+S01&EFS"}).json()["id"]
    fn = {(a["repere"], f["nom"], f["designation"]): f for a in c.get(f"/projets/{projet}/schema").json()["appareils"]
          for f in a["fonctions"]}
    g1 = fn[("=A1+S01-G1", "sortie", None)]["id"]
    k1 = fn[("=A1+S01-K1", "bobine", None)]["id"]
    avant = c.get(f"/pages/{page}.svg?editeur=true").text
    r = c.post(f"/pages/{page}/points_pose", json={"fonction": g1})
    assert r.status_code == 200
    # + (35, 55) et - (45, 55) d'une alimentation posée en (30, 40) : relatifs au point d'insertion
    assert sorted((p["x"], p["y"], p["direction"]) for p in r.json()["points"]) == [(5, 15, "bas"), (15, 15, "bas")]
    tournee = c.post(f"/pages/{page}/points_pose", json={"fonction": k1, "variante": "B"}).json()["points"]
    assert len(tournee) == 2 and {p["direction"] for p in tournee} == {"gauche", "droite"}
    # rien n'est écrit : ni placement, ni appareil de macro
    macro = c.post(f"/pages/{page}/points_pose", json={"code": "depart-relais"}).json()["points"]
    assert (0, 0, "haut") in {(p["x"], p["y"], p["direction"]) for p in macro} and len(macro) >= 8
    assert c.get(f"/pages/{page}.svg?editeur=true").text == avant
    assert [a["repere"] for a in c.get(f"/projets/{projet}/schema").json()["appareils"]] == [
        "=A1+S01-G1", "=A1+S01-K1", "=A1+S01-X1"]
    # pose refusée (variante non admise, fonction inconnue) : aucun repère
    assert c.post(f"/pages/{page}/points_pose", json={"fonction": g1, "variante": "Z"}).json() == {"points": []}
    assert c.post(f"/pages/{page}/points_pose", json={"code": "inconnue"}).json() == {"points": []}
    # le rendu de l'éditeur donne la direction de sortie de chaque port (repères pendant le déplacement)
    c.post(f"/pages/{page}/placements", json={"fonction": g1, "x": 30, "y": 40})
    svg = c.get(f"/pages/{page}.svg?editeur=true").text
    assert 'data-direction="bas" cx="35" cy="55"' in svg


@node
def test_coupures_comme_l_autoconnexion():
    """Avec des points de coupure (sur une liaison, sur un bout, à côté, hors tolérance), `partenaire` relie exactement
    les paires que `relier(points, coupures)` relie (E-06-003)."""
    hasard = random.Random(23)
    directions = ["haut", "bas", "gauche", "droite"]
    pages = []
    for _ in range(100):
        n = hasard.randint(2, 12)
        tires = {(hasard.randint(0, 5) * 2.5, hasard.randint(0, 3) * 2.5, hasard.choice(directions)) for _ in range(n)}
        coupures = [[hasard.randint(0, 25) * 0.5 + hasard.choice([0, 0, 0.3, 0.7]), hasard.randint(0, 15) * 0.5]
                    for _ in range(hasard.randint(2, 8))]
        pages.append([[list(p) for p in sorted(tires)], coupures])
    sortie = _node(
        f"const pages = {json.dumps(pages)};\n"
        "console.log(JSON.stringify(pages.map(([pts, coupures]) => { const tous = pts.map(([x, y, direction]) => ({ x, y, direction }));\n"
        "  return tous.map((p) => { const q = m.partenaire(p, tous, coupures); return q ? tous.indexOf(q) : null; }); })));\n")
    coupees = 0
    for (pts, coupures), partenaires in zip(pages, sortie):
        points = [PointGraphique(i, x, y, d) for i, (x, y, d) in enumerate(pts)]
        paires = {frozenset((s.a, s.b)) for s in relier(points, [tuple(c) for c in coupures])}
        coupees += len(relier(points)) - len(paires)
        vus = {frozenset((i, j)) for i, j in enumerate(partenaires) if j is not None}
        assert vus == paires, (pts, coupures)
    assert coupees > 5  # le tirage coupe bien des liaisons


@node
def test_repere_pas_vert_sur_une_liaison_coupee():
    sortie = _node(
        "const fixes = [{ x: 50, y: 7.5, direction: 'gauche' }];\n"
        "const port = m.placer([{ x: 0, y: 0, direction: 'droite' }], 10, 7.5);\n"
        "console.log(JSON.stringify({\n"
        "  libre: m.reperes(port, fixes), coupee: m.reperes(port, fixes, [[30, 7.5]]),\n"
        "  objet: m.reperes(port, fixes, [{ x: 30.4, y: 7.9 }]), aside: m.reperes(port, fixes, [[30, 10]]),\n"
        "  bout: m.reperes(port, fixes, [[50, 7.5]]),\n"
        "}));\n")
    vu = lambda cle: [(r["a"], r["liaison"]) for r in sortie[cle]]  # noqa: E731
    assert vu("libre") == [([50, 7.5], True)]
    # coupée : le point reste aligné (repère gris), mais ne se reliera pas
    assert vu("coupee") == [([50, 7.5], False)] and vu("objet") == [([50, 7.5], False)]
    # à côté de la liaison ou sur un bout : pas de coupure (règle de `autoconnexion.coupe`)
    assert vu("aside") == [([50, 7.5], True)] and vu("bout") == [([50, 7.5], True)]
