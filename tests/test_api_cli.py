"""API HTTP de lecture et ligne de commande (projets, structure, appareils, bornes, pages, révisions, exports)."""

from __future__ import annotations

import re

import openpyxl
import pytest

from tableau.cli import main

from .conftest import PROFIL_DEMO
from .test_projets import charger_demo


@pytest.fixture
def base(url_base):
    url = url_base  # SQLite et PostgreSQL (revue du 21/11 b, n° 32) ; « db migrer » sur une base à jour : rien à faire
    assert main(["--db", url, "db", "migrer"]) == 0
    return url


def test_cli_de_bout_en_bout(base, tmp_path, capsys):
    db = ["--db", base, "--acteur", "DR"]
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un", "--propriete", "client=Exemple"]) == 0
    assert "projet P1 créé (standard 1, langue fr)" in capsys.readouterr().out
    assert main([*db, "structure", "ajouter", "demo", "P1", "=A1+S01&EFS", "--description", "Commande"]) == 0
    assert capsys.readouterr().out.split() == ["structure", "=A1", "structure", "+S01", "structure", "&EFS"]
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", "=A1+S01", "--article", "volta:RL-24-1W"]) == 0
    assert "appareil =A1+S01-K1 : bobine[A1 A2], contact[11 12 14]" in capsys.readouterr().out
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", "=A1+S01", "--identifiant=-G1", "--article", "volta:PS-24-5",
                 "--libelle", "Alimentation"]) == 0
    assert "=A1+S01-G1" in capsys.readouterr().out
    assert main([*db, "bornier", "bornes", "demo", "P1", "--structure", "=A1+S01", "--", "-X1", "acme:TB-2.5-GR", "4"]) == 0
    assert "=A1+S01-X1 : bornes 1 à 4 ajoutées" in capsys.readouterr().out
    assert main([*db, "bornier", "bornes", "demo", "P1", "--", "=A1+S01-X1", "acme:TB-2.5-PE", "2"]) == 0
    assert "bornes 5 à 6" in capsys.readouterr().out
    assert main([*db, "appareil", "article", "demo", "P1", "--quantite", "2", "--", "=A1+S01-K1", "volta:VR-30"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "21", "--structure", "=A1+S01&EFS", "--nom", "Alimentation"]) == 0
    assert "page =A1+S01&EFS/21 créée (multipolaire, cartouche a3-paysage)" in capsys.readouterr().out
    assert main([*db, "page", "lister", "demo", "P1"]) == 0
    assert "=A1+S01&EFS/21" in capsys.readouterr().out
    assert main([*db, "projet", "montrer", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "=A1+S01-X1:6" in sortie and "acme:TB-2.5-PE×1" in sortie and "page =A1+S01&EFS/21" in sortie

    assert main([*db, "nomenclature", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert re.search(r"=A1\+S01-X1:1\s+accessoire\s+1\s+acme:MK-5", sortie)
    assert main([*db, "nomenclature", "demo", "P1", "--regrouper", "--structure", "+S01"]) == 0
    assert re.search(r"article\s+4\s+acme:TB-2.5-GR", capsys.readouterr().out)

    assert main([*db, "revision", "creer", "demo", "P1", "Premier jet"]) == 0
    assert main([*db, "revision", "figer", "demo", "P1"]) == 0
    assert "révision 0.1 figée : première révision figée" in capsys.readouterr().out
    assert main([*db, "revision", "viser", "demo", "P1", "etabli"]) == 0
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", "=A1+S01", "--article", "volta:RL-24-1W"]) == 0
    assert main([*db, "revision", "creer", "demo", "P1", "Deuxième relais"]) == 0
    assert main([*db, "revision", "figer", "demo", "P1"]) == 0
    assert "1 ajout(s)" in capsys.readouterr().out
    assert main([*db, "revision", "montrer", "demo", "P1", "--indice", "0.2"]) == 0
    assert "ajoute =A1+S01-K2" in capsys.readouterr().out

    assert main([*db, "exporter", "demo", "P1", "nomenclature", "--structure", "+S01", "--sortie", str(tmp_path)]) == 0
    sortie = capsys.readouterr().out
    assert "Nomenclature_P1+S01_0.2.xlsx" in sortie and ".csv" in sortie
    wb = openpyxl.load_workbook(tmp_path / "Nomenclature_P1+S01_0.2.xlsx")
    assert wb["Couverture"]["D7"].value == "DR"
    assert main([*db, "exporter", "demo", "P1", "liste-fils", "--format", "csv", "--sortie", str(tmp_path)]) == 0
    assert (tmp_path / "Fils_P1.csv").exists()
    assert main([*db, "projet", "lister", "demo"]) == 0
    assert "[4 appareil(s), révision 0.2]" in capsys.readouterr().out
    assert main([*db, "appareil", "supprimer", "demo", "P1", "--", "=A1+S01-K2"]) == 0
    assert "appareil =A1+S01-K2 supprimé" in capsys.readouterr().out

    # Refus lisibles, sans écriture.
    assert main([*db, "projet", "creer", "inconnu", "P2", "x"]) == 1
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--identifiant=21K5", "--article", "volta:RL-24-1W"]) == 1
    assert main([*db, "structure", "ajouter", "demo", "P1", "A1"]) == 1
    assert main([*db, "page", "ajouter", "demo", "P1", "21", "--structure", "=A1+S01&EFS"]) == 1
    assert main([*db, "exporter", "demo", "P1", "inconnu"]) == 1
    assert "déjà présente" in capsys.readouterr().err
    assert main([*db, "projet", "controler", "demo", "P1"]) == 0

    # Repère complet d'un bornier absent : découpé en structure et identifiant.
    assert main([*db, "bornier", "bornes", "demo", "P1", "--", "=A2+S03-X5", "acme:TB-2.5-GR", "2"]) == 0
    assert "=A2+S03-X5 : bornes 1 à 2 ajoutées" in capsys.readouterr().out
    assert main([*db, "bornier", "bornes", "demo", "P1", "--structure", "=A2", "--", "=A2+S03-X5", "acme:TB-2.5-GR", "1"]) == 1
    assert "deux fois" in capsys.readouterr().err
    assert main([*db, "bornier", "bornes", "demo", "P1", "--", "-K1", "acme:TB-2.5-GR", "1"]) == 1  # un relais n'est pas un bornier
    assert "pas un bornier" in capsys.readouterr().err


def test_api_lecture(base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
    from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_projet

    with ouvrir_session(fabrique_sessions(creer_moteur(base)), "test") as s:
        charger_demo(s)
        projet = creer_projet(s, "demo", "P1", "Projet un")
        ajouter_appareil(s, projet, structure="=A1+S01", article="volta:RL-24-1W")
        ajouter_appareil(s, projet, structure="=A1+S02", article="volta:PS-24-5")
        ajouter_bornes(s, ajouter_appareil(s, projet, identifiant="-X1", structure="=A1+S01"), "acme:TB-2.5-GR", 10)
        s.commit()
    c = TestClient(creer_app(base))
    assert c.get("/sante").json()["statut"] == "ok"
    assert c.get("/profils").json()[0]["version_active"] == "1"
    assert c.get("/profils/demo").json()["langues"] == ["fr", "de", "en"]
    assert "exports" in c.get("/profils/demo/standard").json()["contenu"]["standard"]
    assert c.get("/profils/demo/standard", params={"version": "9"}).status_code == 404
    assert any(a["cle"] == "acme:TB-2.5-GR" for a in c.get("/profils/demo/articles", params={"categorie": "borne"}).json())
    assert c.get("/profils/demo/articles", params={"q": "rl-24"}).json()[0]["cle"] == "volta:RL-24-1W"
    article = c.get("/profils/demo/articles/volta:RL-24-1W").json()
    assert article["fonctions"][0] == {"nom": "bobine", "definition": "bobine", "principale": True, "points": ["A1", "A2"]}
    assert c.get("/profils/demo/articles/volta:inconnu").status_code == 404
    assert c.get("/profils/inconnu").status_code == 404
    projets = c.get("/profils/demo/projets").json()
    # Résumé pour l'écran d'accueil (pages, aperçu, dernière modification, révision) : test_ui_contextuels_accueil.
    assert [{k: v for k, v in x.items() if k not in ("nb_pages", "premiere_page", "modifie_le", "modifie_par", "revision",
                                                          "lecture_partielle")}
            for x in projets] == [{"id": projets[0]["id"], "code": "P1", "titre": "Projet un", "nb_appareils": 3, "indice": None}]
    assert projets[0]["nb_pages"] == 0 and projets[0]["revision"] is None
    p = c.get("/profils/demo/projets/P1").json()
    assert {(r["aspect"], r["code"]) for r in p["structures"]} == {("=", "A1"), ("+", "S01"), ("+", "S02")}
    k1 = next(a for a in p["appareils"] if a["repere"] == "=A1+S01-K1")
    assert (k1["structure"], k1["identifiant"]) == ("=A1+S01", "-K1")
    assert k1["fonctions"][0]["articles"] == [{"article": "volta:RL-24-1W", "quantite": 1}]
    x1 = next(a for a in p["appareils"] if a["repere"] == "=A1+S01-X1")
    assert [f["designation"] for f in x1["fonctions"]] == [None, *map(str, range(1, 11))]
    n = c.get("/profils/demo/projets/P1/nomenclature", params={"structure": "+S01"}).json()
    assert n["totaux"]["acme:TB-2.5-GR"] == 10 and n["totaux"]["acme:MK-5"] == 10 and "volta:PS-24-5" not in n["totaux"]
    r = c.get("/profils/demo/projets/P1/nomenclature", params={"regrouper": True}).json()
    assert next(l for l in r["lignes"] if l["article"] == "acme:TB-2.5-GR")["quantite"] == 10
    controles = c.get("/profils/demo/projets/P1/controles")
    assert controles.status_code == 200 and not [x for x in controles.json() if x["gravite"] == "erreur"]
    r = c.get("/profils/demo/projets/P1/exports/nomenclature", params={"format": "csv"})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv") and "Repère" in r.content.decode("utf-8-sig")
    assert "Nomenclature_P1" in r.headers["content-disposition"]
    r = c.get("/profils/demo/projets/P1/exports/nomenclature", params={"format": "xlsx", "structure": "+S01"})
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/vnd.openxmlformats")
    assert c.get("/profils/demo/projets/P1/exports/nomenclature", params={"format": "pdf"}).status_code == 400
    assert c.get("/profils/demo/projets/P1/exports/inconnu").status_code == 404
    assert c.get("/profils/demo/projets/P9").status_code == 404
