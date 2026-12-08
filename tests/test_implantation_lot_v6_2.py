"""Lot V6-2 (grilles d'écarts 10, 16 et 26) : aligner sans écart sur un rail (E-16-107), mettre à jour les dimensions des
placements (E-16-024), contrôle de montage « appareil sur une pièce usinée sans gabarit de perçage » (E-26-007), noms de
module uniques par châssis dans l'AML (E-10-065) ; noyau, API, ligne de commande, SQLite et PostgreSQL."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_implantation import (
    adopter_dimensions,
    ajouter_accessoire,
    controler_implantation,
    placer_appareil,
    regler_degagements,
    serrer,
)
from tableau.db.depot_usinage import calculer, controles
from tableau.regles import CATALOGUE, VERIFIABLES_EN_LIGNE

from .test_implantation import _scene


@pytest.fixture
def scene(session):
    return _scene(session)


def _rangee(scene, session):
    """Rail R1 (300 mm en (20, 100)) : -F1 (17,5) en 50, -K1 (6,2) en 120, -G1 (40) en 200."""
    rail = scene["rail"]
    (f1,) = placer_appareil(session, scene["page"], scene["f1"], 50, None, rail=rail)
    (k1,) = placer_appareil(session, scene["page"], scene["k1"], 120, None, rail=rail)
    (g1,) = placer_appareil(session, scene["page"], scene["g1"], 200, None, rail=rail)
    return f1, k1, g1


# --- aligner sans écart (E-16-107) ------------------------------------------------------------------------------


def test_serrer_vers_le_debut_et_la_fin(scene, session):
    rail = scene["rail"]
    f1, k1, g1 = _rangee(scene, session)
    bouges = serrer(session, rail, "debut")
    assert set(bouges) == {f1, k1, g1}
    assert (f1.x, k1.x, g1.x) == (20, 37.5, 43.7)
    assert {q.rail for q in (f1, k1, g1)} == {rail}
    assert serrer(session, rail, "debut") == []  # déjà serré
    serrer(session, rail, "fin")  # bout du rail à 320
    assert (g1.x, k1.x, f1.x) == (280, 273.8, 256.3)


def test_serrer_garde_degagements_et_accessoires(scene, session):
    rail = scene["rail"]
    f1, k1, g1 = _rangee(scene, session)
    regler_degagements(session, k1, {"gauche": 10, "droite": 5})
    b = ajouter_accessoire(session, rail, "butee", 290)
    serrer(session, rail, "debut")
    # -F1 au début ; -K1 à 10 de -F1 (son dégagement gauche) ; -G1 à 5 de -K1 ; la butée suit -G1.
    assert (f1.x, k1.x, g1.x) == (20, 47.5, 58.7)
    assert b.x == 98.7
    assert not [c for c in controler_implantation(session, scene["projet"])
                if c.regle == "implantation.degagement" and "goulotte" not in c.message]  # -G1 contre G1 : déjà avant


def test_serrer_refus(scene, session):
    with pytest.raises(ErreurDepot, match="n'est pas un rail"):
        serrer(session, scene["goulotte"], "debut")
    with pytest.raises(ErreurDepot, match="sens attendu"):
        serrer(session, scene["rail"], "milieu")


# --- mettre à jour les dimensions (E-16-024) --------------------------------------------------------------------


def test_adopter_dimensions(scene, session):
    from tableau.db.depot_implantation import article_de

    f1, k1, g1 = _rangee(scene, session)
    (libre,) = placer_appareil(session, scene["page"], scene["x2"], 300, 400, largeur=20, hauteur=30)  # sans dimensions
    art = article_de(k1.fonction)
    art.dimensions = {**art.dimensions, "largeur": 12.4}
    session.flush()
    (c,) = [c for c in controler_implantation(session, scene["projet"]) if c.regle == "implantation.dimensions"]
    assert "Mettre à jour les dimensions" in c.message
    assert adopter_dimensions(session, [f1, k1, g1, libre]) == [k1]
    assert (k1.x, k1.largeur, k1.hauteur, k1.rail) == (120, 12.4, 90, scene["rail"])  # position le long du rail gardée
    assert (libre.largeur, libre.hauteur) == (20, 30)  # dimensions saisies : inchangées
    assert not [c for c in controler_implantation(session, scene["projet"]) if c.regle == "implantation.dimensions"]


def test_adopter_dimensions_appareil_libre_tourne(scene, session):
    from tableau.db.depot_implantation import article_de, tourner

    (g1,) = placer_appareil(session, scene["page"], scene["g1"], 300, 400)
    tourner(session, g1, 90)  # 125 × 40, centre (320, 462.5)
    cx, cy = g1.x + g1.largeur / 2, g1.y + g1.hauteur / 2
    art = article_de(g1.fonction)
    art.dimensions = {**art.dimensions, "largeur": 50}
    session.flush()
    assert adopter_dimensions(session, [g1]) == [g1]
    assert (g1.largeur, g1.hauteur, g1.rail) == (125, 50, None)
    assert (g1.x + g1.largeur / 2, g1.y + g1.hauteur / 2) == (cx, cy)


# --- contrôle de montage : sans gabarit de perçage (E-26-007) ----------------------------------------------------


def test_controle_sans_gabarit(scene, session):
    assert CATALOGUE["implantation.usinage_sans_gabarit"].gravite.value == "info"
    assert "implantation.usinage_sans_gabarit" in VERIFIABLES_EN_LIGNE
    page = scene["page"]
    placer_appareil(session, page, scene["f1"], rail=scene["rail"])  # sur rail : rien à percer
    (k1,) = placer_appareil(session, page, scene["k1"], 400, 450)  # à même la plaque, article sans gabarit
    sortie = [c for c in controles(calculer(session, page)) if c.regle == "implantation.usinage_sans_gabarit"]
    assert [c.message for c in sortie] == ["-K1 posé à même la plaque de montage P1 sans gabarit de perçage "
                                           "(ni fixation ni découpe usinée) : donner un gabarit à l'article ou le poser sur un rail"]


def test_controle_sans_gabarit_ignore_les_articles_perces(session):
    from .test_pro_panel_usinage import _implantation
    from .test_schemas import projet_demo

    projet = projet_demo(session)
    pages = _implantation(session, projet)
    r = calculer(session, pages["face"])
    # -G2 (taraudages) et -P1 (découpe de porte) ont un gabarit ; -G1 est sur un rail.
    assert r.sans_gabarit == []


# --- noms de module uniques par châssis (E-10-065) ---------------------------------------------------------------


def test_nom_module_unique():
    from tableau.exports.aml import nom_module

    parent = ET.Element("InternalElement")
    for nom in ("=A1-K1", "=A1-K1_1"):
        ET.SubElement(parent, "InternalElement", {"Name": nom})
    assert nom_module(parent, "=A1-K2") == "=A1-K2"
    assert nom_module(parent, "=A1-K1") == "=A1-K1_2"


# --- API et ligne de commande -------------------------------------------------------------------------------------


def test_api_serrer_et_dimensions(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    from tableau.db.depot_implantation import article_de

    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        f1, k1, g1 = _rangee(sc, s)
        art = article_de(k1.fonction)
        art.dimensions = {**art.dimensions, "largeur": 12.4}
        s.commit()
        rail, page, k1_id = str(sc["rail"].id), str(sc["page"].id), str(k1.id)
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    r = c.post(f"/objets_implantation/{rail}/serrer", json={"vers": "debut"})
    assert r.status_code == 200, r.text
    assert r.json()["rail"] == "R1" and len(r.json()["ids"]) == 3
    assert c.post(f"/objets_implantation/{rail}/serrer", json={"vers": "nulle_part"}).status_code == 422
    r = c.post(f"/pages/{page}/implantation/dimensions", json={"objets": [k1_id]})
    assert r.status_code == 200 and r.json()["ids"] == [k1_id]
    assert c.post(f"/pages/{page}/implantation/dimensions", json={}).json()["ids"] == []


def test_cli_serrer_et_dimensions(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO
    from .test_implantation import S01

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    for ident, art in (("-F1", "volta:MCB-C10-1P"), ("-K1", "volta:RL-24-1W")):
        assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", S01, f"--identifiant={ident}", "--article", art]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "31", "--structure", S01, "--type", "implantation"]) == 0
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "rail", "20", "100", "--longueur", "300"]) == 0
    assert main([*db, "implantation", "placer", "demo", "P1", "31", "--rail", "R1", "--x", "100", "--", "-F1"]) == 0
    assert main([*db, "implantation", "placer", "demo", "P1", "31", "--rail", "R1", "--x", "200", "--", "-K1"]) == 0
    capsys.readouterr()
    assert main([*db, "implantation", "serrer", "demo", "P1", "R1"]) == 0
    sortie = capsys.readouterr().out
    assert "rail R1 serré : 2 déplacé(s)" in sortie
    assert main([*db, "implantation", "dimensions", "demo", "P1", "31"]) == 0
    assert "dimensions mises à jour : 0 placement(s)" in capsys.readouterr().out
