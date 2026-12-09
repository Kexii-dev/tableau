"""Lot V6-1 : trier les bornes et les broches (numérique, alphanumérique, selon la page), décaler les désignations de
bornes d'un écart, déplacer une broche, trouver un nouveau repère, ports superposés d'un symbole (SQLite et
PostgreSQL)."""

from __future__ import annotations

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_borniers import bornes_du_bornier, decaler_bornes, ordre_trie, trier_bornes
from tableau.db.depot_fiches import ajouter_broches, broches_de, creer_fiche, deplacer_broche, trier_broches
from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_bornier, creer_projet
from tableau.db.depot_reperes import nouveau_repere
from tableau.db.depot_schemas import creer_page, placer

from .test_projets import charger_demo

S01 = "=A1+S01"


@pytest.fixture
def projet(session):
    charger_demo(session)
    return creer_projet(session, "demo", "P1", "Projet un")


def _designations(bornier):
    return [g[0].designation for g in bornes_du_bornier(bornier)]


def _bornier(session, projet, designations):
    b = creer_bornier(session, projet, "-X1", S01)
    ajouter_bornes(session, b, "acme:TB-2.5-GR", len(designations))
    for g, d in zip(bornes_du_bornier(b), designations):
        for f in g:
            f.designation = d
    session.flush()
    return b


def test_ordre_trie_exemple_eplan():
    # Exemple de l'aide d'EPLAN : 4, 12, A2, PE, 1.
    d = ["4", "12", "A2", "PE", "1"]
    assert ordre_trie(d, str, "numerique") == ["1", "4", "A2", "PE", "12"]
    assert ordre_trie(d, str, "alphanumerique") == ["1", "4", "12", "A2", "PE"]
    with pytest.raises(ErreurDepot, match="critère"):
        ordre_trie(d, str, "couleur")


def test_trier_bornes(session, projet):
    x1 = _bornier(session, projet, ["4", "12", "A2", "PE", "1"])
    trier_bornes(session, x1, "numerique")
    assert _designations(x1) == ["1", "4", "A2", "PE", "12"]
    trier_bornes(session, x1, "alphanumerique")
    assert _designations(x1) == ["1", "4", "12", "A2", "PE"]
    # Seulement des bornes choisies : entre leurs places, les autres restent.
    x1b = bornes_du_bornier(x1)
    trier_bornes(session, x1, "alphanumerique", [x1b[4], x1b[0]])  # PE et 1 : déjà dans l'ordre
    assert _designations(x1) == ["1", "4", "12", "A2", "PE"]


def test_trier_bornes_selon_la_page(session, projet):
    x1 = _bornier(session, projet, ["1", "2", "3"])
    page = creer_page(session, projet, "21", "Schéma", S01 + "&EFS")
    b = bornes_du_bornier(x1)
    placer(session, page, b[0][0], 80, 70)
    placer(session, page, b[2][0], 40, 70)
    trier_bornes(session, x1, "page")
    # Non placée d'abord, puis de gauche à droite.
    assert _designations(x1) == ["2", "3", "1"]


def test_trier_garde_une_borne_a_etages(session, projet):
    b = creer_bornier(session, projet, "-X1", S01)
    ajouter_bornes(session, b, "acme:DTB-2.5", 2)
    groupes = bornes_du_bornier(b)
    assert [len(g) for g in groupes] == [2, 2]
    for f in groupes[0]:
        f.designation = "9"
    session.flush()
    trier_bornes(session, b, "numerique")
    assert _designations(b) == ["2", "9"]
    assert [[f.proprietes.get("niveau") for f in g] for g in bornes_du_bornier(b)] == [[1, 2], [1, 2]]
    assert decaler_bornes(session, b, 1) == [("2", "3"), ("9", "10")]
    assert {f.designation for f in bornes_du_bornier(b)[1]} == {"10"}


def test_decaler_bornes(session, projet):
    x1 = _bornier(session, projet, ["1", "2", "3", "PE", "X04"])
    g = bornes_du_bornier(x1)
    assert decaler_bornes(session, x1, 2, [g[1]]) == [("2", "4"), ("3", "5"), ("X04", "X06")]
    assert _designations(x1) == ["1", "4", "5", "PE", "X06"]
    # Refermer le trou ; aller plus loin rejoindrait la borne 1.
    assert decaler_bornes(session, x1, -2, [bornes_du_bornier(x1)[1]]) == [("4", "2"), ("5", "3"), ("X06", "X04")]
    with pytest.raises(ErreurDepot, match="déjà portée"):
        decaler_bornes(session, x1, -1, [bornes_du_bornier(x1)[1]])
    with pytest.raises(ErreurDepot, match="négative"):
        decaler_bornes(session, x1, -5)
    with pytest.raises(ErreurDepot, match="non nul"):
        decaler_bornes(session, x1, 0)
    assert _designations(x1) == ["1", "2", "3", "PE", "X04"]



def test_decaler_apres_tri_selon_la_page(session, projet):
    """Recette n° 7 : après un tri « selon la page », la borne 18 non placée est en tête ; décaler de 1 depuis la
    borne 2 atteignait 18 (17 → 18) et était refusé. La borne 18, rattrapée, est poussée elle aussi."""
    x1 = _bornier(session, projet, ["1", "2", "3", "17", "18"])
    page = creer_page(session, projet, "21", "Schéma", S01 + "&EFS")
    b = bornes_du_bornier(x1)
    for x, g in zip((40, 50, 60, 70), (b[0], b[1], b[3], b[2])):
        placer(session, page, g[0], x, 70)
    trier_bornes(session, x1, "page")
    assert _designations(x1) == ["18", "1", "2", "17", "3"]  # ordre affiché du bornier
    assert decaler_bornes(session, x1, 1, [bornes_du_bornier(x1)[2]]) == [
        ("18", "19"), ("2", "3"), ("17", "18"), ("3", "4")]
    assert _designations(x1) == ["19", "1", "3", "18", "4"]
    # En reculant, une borne placée avant n'est pas déplacée : le trou à fermer doit être libre.
    with pytest.raises(ErreurDepot, match="déjà portée"):
        decaler_bornes(session, x1, -2, [bornes_du_bornier(x1)[2]])
    assert _designations(x1) == ["19", "1", "3", "18", "4"]


def test_broches_trier_et_deplacer(session, projet):
    x2 = creer_fiche(session, projet, identifiant="-X2", structure=S01)
    ajouter_broches(session, x2, "male", 3)
    ajouter_broches(session, x2, "male", 1, debut=10)
    deplacer_broche(session, broches_de(x2)[3], 1)
    assert [b.designation for b in broches_de(x2)] == ["10", "1", "2", "3"]
    trier_broches(session, x2, "numerique")
    assert [b.designation for b in broches_de(x2)] == ["1", "2", "3", "10"]
    with pytest.raises(ErreurDepot, match="position"):
        deplacer_broche(session, broches_de(x2)[0], 9)


def test_nouveau_repere(session, projet):
    k1 = ajouter_appareil(session, projet, identifiant="-K1", structure=S01, lettre="K")
    ajouter_appareil(session, projet, identifiant="-K2", structure=S01, lettre="K")
    assert nouveau_repere(session, k1) == "-K3"
    assert k1.identifiant == "-K1"  # rien n'est écrit


def test_ports_superposes():
    from tableau.bibliotheque.controle import _verifier_symbole
    from tableau.bibliotheque.schema import PortSymbole, Symbole

    s = Symbole(code="S", definition="inconnue", geometrie="<g/>",
                ports=[PortSymbole(nom="1", point="1", x=0, y=0, direction="haut"),
                       PortSymbole(nom="2", point="2", x=0, y=0, direction="bas")])
    assert any("même endroit" in c.message for c in _verifier_symbole(s, {}, None))


# --- API et ligne de commande -------------------------------------------------------------------------


def test_api_tri_decalage_broches_repere(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        x1 = _bornier(s, p, ["3", "1", "2"])
        x2 = creer_fiche(s, p, identifiant="-X2", structure=S01)
        ajouter_broches(s, x2, "male", 2)
        k1 = ajouter_appareil(s, p, identifiant="-K1", structure=S01, lettre="K")
        s.commit()
        x1_id, x2_id, k1_id = str(x1.id), str(x2.id), str(k1.id)
        broche2 = str(broches_de(x2)[1].id)
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    r = c.post(f"/appareils/{x1_id}/bornes/trier", json={"critere": "numerique"})
    assert r.status_code == 200 and r.json()["designations"] == ["1", "2", "3"]
    assert c.post(f"/appareils/{x1_id}/bornes/trier", json={"critere": "?"}).status_code == 422
    r = c.post(f"/appareils/{x1_id}/bornes/decaler", json={"ecart": 10, "selection": "2"}).json()
    assert [(x["avant"], x["apres"]) for x in r["changements"]] == [("2", "12"), ("3", "13")]
    assert c.post(f"/broches/{broche2}/deplacer", json={"position": 1}).status_code == 200
    assert c.post(f"/appareils/{x2_id}/broches/trier", json={"critere": "alphanumerique"}).json()["designations"] == ["1", "2"]
    assert c.get(f"/appareils/{k1_id}/nouveau_repere").json() == {"identifiant": "-K2", "repere": S01 + "-K2"}


def test_cli_tri_decalage_broches_repere(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "bornier", "bornes", "demo", "P1", "--motif", "4;12;A2;PE;1", "--", "=A1+S01-X1", "acme:TB-2.5-GR", "0"]) == 0
    capsys.readouterr()
    assert main([*db, "bornier", "trier", "demo", "P1", "--", "=A1+S01-X1", "numerique"]) == 0
    assert "1, 4, A2, PE, 12" in capsys.readouterr().out
    assert main([*db, "bornier", "decaler", "demo", "P1", "--bornes", "4", "--", "=A1+S01-X1", "1"]) == 0
    assert "4→5" in capsys.readouterr().out
    assert main([*db, "fiche", "ajouter", "demo", "P1", "--identifiant=-X2", "--structure", "=A1+S01"]) == 0
    assert main([*db, "fiche", "broches", "demo", "P1", "--", "=A1+S01-X2", "3"]) == 0
    assert main([*db, "fiche", "deplacer", "demo", "P1", "--", "=A1+S01-X2:3", "1"]) == 0
    capsys.readouterr()
    assert main([*db, "fiche", "trier", "demo", "P1", "--", "=A1+S01-X2", "numerique"]) == 0
    assert "1, 2, 3" in capsys.readouterr().out
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", "=A1+S01", "--identifiant=-K1", "--lettre", "K"]) == 0
    capsys.readouterr()
    assert main([*db, "appareil", "nouveau-repere", "demo", "P1", "--renommer", "--", "=A1+S01-K1"]) == 0
    assert "=A1+S01-K2" in capsys.readouterr().out
