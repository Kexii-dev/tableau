"""Garder un fil (E-08-048) : une liaison dessinée entre deux bornes d'un même bornier, que la règle d'EPLAN change
d'office en pont ou en liaison directe, reste une liaison à câbler quand son point de définition de liaison porte
`garder_fil` (pose, retrait, effet sur la conversion, XML aller-retour, macro, instantané, refus, API, CLI)."""

from __future__ import annotations

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_borniers import borne_par_repere, modifier_bornes
from tableau.db.depot_liaisons import garder_fil
from tableau.db.depot_projets import ajouter_bornes, creer_bornier, creer_projet
from tableau.db.depot_schemas import calculer_schema, creer_page, dessiner_liaison, placer

from .test_projets import charger_demo

S01 = "=A1+S01"
B1, B2, B3, B5, B6 = (f"{S01}-X1:{i}" for i in (1, 2, 3, 5, 6))


def _preparer(session):
    """Bornier -X1 de 6 bornes côte à côte (points haut (x, 70), bas (x, 80), x = 35 … 85) ; liaisons 1-2 (voisines),
    1-3 (éloignées) et 5-6 (PE/PE)."""
    charger_demo(session)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    b = creer_bornier(session, projet, "-X1", S01)
    ajouter_bornes(session, b, "acme:TB-2.5-GR", 6)
    page = creer_page(session, projet, "21", "Bornier", S01 + "&EFS")
    for i in range(1, 7):
        placer(session, page, borne_par_repere(projet, f"{S01}-X1:{i}"), 22.5 + 10 * i, 70)
    dessiner_liaison(session, page, 35, 80, 45, 80)
    dessiner_liaison(session, page, 35, 70, 55, 70, [[35, 60], [55, 60]])
    modifier_bornes(session, [borne_par_repere(projet, B5), borne_par_repere(projet, B6)], {"categorie": "terre"})
    dessiner_liaison(session, page, 75, 80, 85, 80)
    return projet, page


@pytest.fixture
def projet_page(session):
    return _preparer(session)


def _genres(session, projet):
    return sorted((c.a.designation.rsplit(":", 1)[1], c.b.designation.rsplit(":", 1)[1], c.type, c.d_office, c.garder_fil)
                  for c in calculer_schema(session, projet).resultat.connexions)


def test_poser_et_retirer(session, projet_page):
    projet, page = projet_page
    c = garder_fil(session, projet, B1, B2)
    assert (c.type, c.d_office, c.garder_fil) == ("liaison", False, True)
    assert [d.garder_fil for d in page.definitions_liaison] == [True]
    garder_fil(session, projet, B5, B6)
    assert _genres(session, projet) == [("1", "2", "liaison", False, True), ("1", "3", "pont", True, False),
                                        ("5", "6", "liaison", False, True)]
    # Poser à nouveau : rien ne change (pas de second point).
    garder_fil(session, projet, B1, B2)
    assert len(page.definitions_liaison) == 2
    # Liste de liaisons : la liaison gardée y figure comme fil.
    from tableau.exports.contexte import contexte_schema

    assert sorted(x["type"] for x in contexte_schema(session, projet)["connexions"]) == ["liaison", "liaison", "pont"]
    # Retrait : le point qui ne porte plus rien disparaît, la règle d'EPLAN revient.
    c = garder_fil(session, projet, B1, B2, garder=False)
    assert (c.type, c.pont, c.d_office, c.garder_fil) == ("pont", "a_vis", True, False)
    garder_fil(session, projet, B6, B5, garder=False)
    assert page.definitions_liaison == []
    assert _genres(session, projet) == [("1", "2", "pont", True, False), ("1", "3", "pont", True, False),
                                        ("5", "6", "directe", True, False)]


def test_point_existant_garde_ses_valeurs(session, projet_page):
    from tableau.db.depot_liaisons import modifier_connexion

    projet, page = projet_page
    garder_fil(session, projet, B1, B3)
    modifier_connexion(session, projet, B1, B3, numero="W7")
    assert [(d.numero, d.garder_fil) for d in page.definitions_liaison] == [("W7", True)]
    garder_fil(session, projet, B1, B3, garder=False)
    assert [(d.numero, d.garder_fil) for d in page.definitions_liaison] == [("W7", False)]


def test_refus(session, projet_page):
    projet, page = projet_page
    x2 = creer_bornier(session, projet, "-X2", S01)
    ajouter_bornes(session, x2, "acme:TB-2.5-GR", 1)
    placer(session, page, borne_par_repere(projet, f"{S01}-X2:1"), 22.5, 100)
    dessiner_liaison(session, page, 45, 70, 25, 100, [[45, 65], [25, 65]])
    with pytest.raises(ErreurDepot, match="même bornier"):
        garder_fil(session, projet, B2, f"{S01}-X2:1")
    with pytest.raises(ErreurDepot, match="aucune connexion"):
        garder_fil(session, projet, B2, B6)


def test_xml_macro_instantane(session, projet_page):
    from tableau.db.depot_presse_papiers import extraire
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import instantane
    from tableau.exports.xml_projet import exporter_xml

    projet, page = projet_page
    garder_fil(session, projet, B1, B3)
    xml = exporter_xml(session, projet)
    assert b'garder-fil="true"' in xml
    importer_xml(session, xml, "COPIE")
    copie = projet_par_code(session, projet.profil, "COPIE")
    assert _genres(session, copie) == _genres(session, projet)
    assert ("1", "3", "liaison", False, True) in _genres(session, copie)
    pages = instantane(session, projet)["pages"]
    assert any(x.endswith("/garder_fil") for p in pages.values() for x in p.get("definitions_liaison", []))
    extrait = extraire(session, page, [d.id for d in page.definitions_liaison])
    assert extrait["macro"]["variantes"][0]["definitions_liaison"][0]["garder_fil"] is True


def test_api(fabrique):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        projet, _ = _preparer(s)
        s.commit()
        ident = str(projet.id)
    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})
    r = c.post(f"/projets/{ident}/connexions/garder-fil", json={"connexions": [[B1, B2]]})
    assert r.status_code == 200, r.text
    assert r.json() == {"connexions": [{"de": B1, "vers": B2, "type": "liaison", "garder_fil": True}]}
    nav = {(x["de"], x["vers"]): (x["type"], x["garder_fil"]) for x in c.get(f"/projets/{ident}/connexions").json()}
    assert nav[(B1, B2)] == ("liaison", True)
    assert c.post(f"/projets/{ident}/annuler").status_code == 200
    nav = {(x["de"], x["vers"]): (x["type"], x["garder_fil"]) for x in c.get(f"/projets/{ident}/connexions").json()}
    assert nav[(B1, B2)] == ("pont", False)
    r = c.post(f"/projets/{ident}/connexions/garder-fil", json={"connexions": [[B1, B2]], "garder": False})
    assert r.status_code == 200 and r.json()["connexions"][0]["type"] == "pont"
    assert c.post(f"/projets/{ident}/connexions/garder-fil", json={}).status_code == 422


def test_cli(tmp_path, capsys):
    from tableau.cli import main
    from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session

    url = f"sqlite:///{tmp_path / 'cli.db'}"
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:
        _preparer(s)
        s.commit()
    capsys.readouterr()
    assert main([*db, "liaisons", "garder-fil", "demo", "P1", "--", B1, B3]) == 0
    assert f"connexion {B1} → {B3} : liaison" in capsys.readouterr().out
    assert main([*db, "liaisons", "garder-fil", "demo", "P1", "--retirer", "--", B1, B3]) == 0
    assert f"connexion {B1} → {B3} : pont" in capsys.readouterr().out


def test_rendu_editeur(session, projet_page):
    """Le tracé dit à l'éditeur quelles connexions sont entre deux bornes d'un même bornier (entrée « Garder un fil »)."""
    from tableau.schemas.rendu import rendre_page

    projet, page = projet_page
    garder_fil(session, projet, B1, B3)
    sc = calculer_schema(session, projet)
    svg = rendre_page(page, sc, editeur=True)
    assert f"[[&quot;{B1}&quot;, &quot;{B2}&quot;, false]]" in svg
    assert f"[[&quot;{B1}&quot;, &quot;{B3}&quot;, true]]" in svg
    assert "data-ponts-bornier" not in rendre_page(page, sc)
