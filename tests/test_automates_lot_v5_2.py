"""Automates, lot V5-2 (grille d'écarts 10, E-10-094) : cartes et points « marqués pour suppression » (« Zum Löschen
markiert » d'EPLAN) par l'import AML, montrés par la liste d'affectation et le navigateur, contrôle
`automate.a_supprimer`, démarqués par une saisie ou par un nouvel import qui les contient ; noyau, API, ligne de
commande, SQLite et PostgreSQL."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_aml import importer_aml
from tableau.db.depot_automates import a_supprimer, lire_carte, marquer_a_supprimer, point_automate_par_repere
from tableau.db.depot_automates_liste import lignes_liste
from tableau.db.depot_projets import appareil_par_repere
from tableau.exports.aml import exporter_aml

from .test_automates import _scene
from .test_import_aml import _carte, _ecrire, _point


@pytest.fixture
def scene(session):
    return _scene(session)


def _controles(session, p):
    from tableau.db.depot_automates import controler_carte
    from tableau.db.depot_projets import moteur_projet

    m = moteur_projet(p)
    return [c for ap in sorted(p.appareils, key=lambda a: a.repere) for c in controler_carte(m, ap) if c.regle == "automate.a_supprimer"]


def test_import_aml_marque_puis_demarque(scene, session):
    from tableau.db.depot_automates import adresser, cartes

    p = scene["projet"]
    adresser(session, cartes(p))
    complet = exporter_aml(session, p)
    racine = ET.fromstring(complet)
    a1 = _carte(racine, "=A1+S01-A1")
    a1.remove(_point(a1, "Q1"))
    a2 = _carte(racine, "=A1+S01-A2")
    for parent in racine.iter():
        if a2 in list(parent):
            parent.remove(a2)
    r = importer_aml(session, p, _ecrire(racine))
    assert r["ecrit"]
    q1, carte2 = point_automate_par_repere(p, "-A1:Q1"), appareil_par_repere(p, "-A2")
    assert a_supprimer(q1) and a_supprimer(carte2) and not a_supprimer(point_automate_par_repere(p, "-A1:I0"))
    # Liste d'affectation, carte de l'éditeur, contrôle (comme le 004029 d'EPLAN).
    marques = {l["point"] for l in lignes_liste(p) if l["a_supprimer"]}
    assert "=A1+S01-A1:Q1" in marques and all(x.startswith("=A1+S01-A2") for x in marques - {"=A1+S01-A1:Q1"})
    carte1 = lire_carte(session, appareil_par_repere(p, "-A1"))
    assert not carte1["a_supprimer"] and [x["point"] for x in carte1["points"] if x["a_supprimer"]] == ["Q1"]
    assert lire_carte(session, carte2)["a_supprimer"]
    constats = _controles(session, p)
    assert [(c.objet, c.message) for c in constats] == [
        ("=A1+S01-A1", "1 point(s) marqué(s) pour suppression (absents du dernier import AML) : Q1"),
        ("=A1+S01-A2", "carte marquée pour suppression (absente du dernier import AML) : la supprimer ou la démarquer")]
    # Un import qui les contient de nouveau : la marque tombe ; un second import identique n'écrit plus rien.
    r = importer_aml(session, p, complet)
    assert r["ecrit"] and not a_supprimer(q1) and not a_supprimer(carte2) and not _controles(session, p)
    assert not importer_aml(session, p, complet)["ecrit"]


def test_marquer_a_la_main_et_refus(scene, session):
    p = scene["projet"]
    q1 = point_automate_par_repere(p, "-A1:Q1")
    assert marquer_a_supprimer(session, q1) and not marquer_a_supprimer(session, q1, True)
    assert q1.proprietes["a_supprimer"] is True
    assert marquer_a_supprimer(session, q1, False) and "a_supprimer" not in q1.proprietes
    with pytest.raises(ErreurDepot, match="seule une carte ou un point automate se marque pour suppression"):
        marquer_a_supprimer(session, scene["x1"])


def test_api_et_annulation(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        marquer_a_supprimer(s, sc["a2"])
        s.commit()
        projet, q1, a2 = str(sc["projet"].id), str(point_automate_par_repere(sc["projet"], "-A1:Q1").id), str(sc["a2"].id)
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})

    def marques():
        cartes_ = c.get(f"/projets/{projet}/automates").json()
        return ({x["repere"] for x in cartes_ if x["a_supprimer"]}, {p["repere"] for x in cartes_ for p in x["points"] if p["a_supprimer"]})

    assert marques() == ({"=A1+S01-A2"}, set())
    r = c.patch(f"/points_automate/{q1}", json={"a_supprimer": True})
    assert r.status_code == 200 and r.json()["a_supprimer"] is True
    assert marques()[1] == {"=A1+S01-A1:Q1"}
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert marques()[1] == set()
    assert c.patch(f"/appareils/{a2}/automate", json={"a_supprimer": False}).status_code == 200
    assert marques() == (set(), set())
    assert TestClient(creer_app(url_base)).patch(f"/points_automate/{q1}", json={"a_supprimer": True}).status_code == 403


def test_cli(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "automate", "ajouter", "demo", "P1", "acme:CPU-4E2S", "--identifiant=-A1",
                 "--structure", "=A1+S01", "--station", "API1"]) == 0
    capsys.readouterr()
    assert main([*db, "automate", "point", "demo", "P1", "--a-supprimer", "oui", "--", "-A1:Q1"]) == 0
    assert "marqué pour suppression" in capsys.readouterr().out
    assert main([*db, "automate", "point", "demo", "P1", "--a-supprimer", "non", "--", "-A1:Q1"]) == 0
    assert "marqué pour suppression" not in capsys.readouterr().out
    assert main([*db, "automate", "regler", "demo", "P1", "--a-supprimer", "oui", "--", "-A1"]) == 0
