"""Lot V5-1 (appareils, bornes, câbles) : section ou diamètre alternatif au point de définition de liaison (E-09-011) et
type de potentiel par étage de borne (E-08-007), comme EPLAN ; noyau, API, ligne de commande (SQLite et PostgreSQL)."""

from __future__ import annotations

import pytest
from sqlalchemy import select

from tableau.db.depot import ErreurDepot
from tableau.db.depot_borniers import (
    ajouter_pont,
    lire_bornier,
    lire_type_potentiel,
    modifier_bornes,
    regler_type_potentiel,
    role_admis,
    type_potentiel_borne,
    type_potentiel_de,
)
from tableau.db.depot_liaisons import modifier_connexion
from tableau.db.depot_projets import ajouter_bornes, creer_bornier, creer_projet
from tableau.db.depot_schemas import calculer_schema, definir_liaison, definir_potentiel, placer
from tableau.db.schemas import DefinitionLiaison

from .test_borniers_rangee import S01, _alimentation, _b
from .test_liaisons import A2, G1M, K11, X1, _connexion
from .test_projets import charger_demo
from .test_schemas import _schema, projet_demo

# --- E-09-011 : section alternative de la connexion ----------------------------------------------------------------


def test_section_alternative_au_point_de_definition(session):
    projet = projet_demo(session)
    s = _schema(session, projet)
    d = definir_liaison(session, s["p21"], 100, 95, section_alternative="AWG 14")
    assert d.section_alternative == "14 AWG"  # normalisée, comme au câble
    sc = calculer_schema(session, projet)
    assert _connexion(sc, X1, K11).section_alternative == "14 AWG"
    with pytest.raises(ErreurDepot):
        definir_liaison(session, s["p21"], 100, 95, section_alternative="quatorze")
    # Navigateur des connexions : écrite sur les points de définition, un point posé au besoin ; effacée, le point vide part.
    ecrits = modifier_connexion(session, projet, G1M, A2, section_alternative="250 kcmil")
    assert [x.section_alternative for x in ecrits] == ["250 kcmil"]
    assert _connexion(calculer_schema(session, projet), G1M, A2).section_alternative == "250 kcmil"
    assert modifier_connexion(session, projet, G1M, A2, section_alternative="") == []
    assert _connexion(calculer_schema(session, projet), G1M, A2).section_alternative is None


def test_section_alternative_export_xml_et_rapport(session):
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.contexte import contexte_schema
    from tableau.exports.xml_projet import exporter_xml

    projet = projet_demo(session)
    s = _schema(session, projet)
    definir_liaison(session, s["p21"], 100, 95, numero="W1", section_alternative="18")
    ligne = next(x for x in contexte_schema(session, projet)["connexions"] if x["numero"] == "W1")
    assert ligne["section_alternative"] == "18 AWG"
    xml = exporter_xml(session, projet)
    assert b'section-alternative="18 AWG"' in xml
    importer_xml(session, xml, code="P2")
    assert len(session.scalars(select(DefinitionLiaison).where(DefinitionLiaison.section_alternative == "18 AWG")).all()) == 2


# --- E-08-007 : type de potentiel des étages ----------------------------------------------------------------------


@pytest.fixture
def projet(session):
    charger_demo(session)
    return creer_projet(session, "demo", "P1", "Projet un")


@pytest.fixture
def x1(session, projet):
    b = creer_bornier(session, projet, "-X1", S01)
    ajouter_bornes(session, b, "acme:TB-2.5-GR", 4)
    return b


def test_lire_type_potentiel():
    assert [lire_type_potentiel(x) for x in ("pe", "+", "-", "PEN", "l", "", None, "indefini")] == [
        "PE", "plus", "moins", "PEN", "L", None, None, None]
    with pytest.raises(ErreurDepot, match="type de potentiel inconnu"):
        lire_type_potentiel("X")
    assert role_admis("L", "L1") and not role_admis("L", "N") and role_admis("PEN", "PE") and not role_admis("PE", "L2")
    assert role_admis("N", "signal") and role_admis("SH", "L1") and role_admis("PE", None)


def test_type_par_etage_et_par_categorie(session, projet, x1):
    assert type_potentiel_de(_b(projet, "1")) is None
    pe = creer_bornier(session, projet, "-X2", S01)
    ajouter_bornes(session, pe, "acme:TB-2.5-PE", 1)
    borne_pe = next(f for f in pe.fonctions if f.type == "borne")
    assert type_potentiel_de(borne_pe) == "PE"  # catégorie terre (de l'article)
    regler_type_potentiel(session, [_b(projet, "2")], "N")
    assert type_potentiel_de(_b(projet, "2")) == "N" and _b(projet, "2").proprietes["type_potentiel"] == "N"
    lignes = {x["borne"]: x for x in lire_bornier(session, x1)["bornes"]}
    assert (lignes["2"]["type_potentiel"], lignes["2"]["type_potentiel_saisi"], lignes["1"]["type_potentiel_borne"]) == (
        "N", True, "indefini")
    # Édition en masse : tous les étages ; vide : celui de la catégorie.
    modifier_bornes(session, [_b(projet, "3"), _b(projet, "4")], {"type_potentiel": "L"})
    assert type_potentiel_borne([_b(projet, "3")]) == "L"
    modifier_bornes(session, [_b(projet, "3")], {"type_potentiel": ""})
    assert "type_potentiel" not in _b(projet, "3").proprietes
    with pytest.raises(ErreurDepot, match="tenue par le programme"):
        modifier_bornes(session, [_b(projet, "1")], {"proprietes": {"type_potentiel": "PE"}})
    with pytest.raises(ErreurDepot):
        regler_type_potentiel(session, [], "PE")


def test_type_donne_le_role_et_controle(session, projet, x1):
    page = _alimentation(session, projet)
    placer(session, page, _b(projet, "2"), 52.5, 70)
    ajouter_pont(session, _b(projet, "1"), _b(projet, "2"), "enfichable")
    pt = _b(projet, "1").points[0].id
    assert calculer_schema(session, projet).potentiel_point(pt).role is None
    regler_type_potentiel(session, [_b(projet, "1")], "plus")
    sc = calculer_schema(session, projet)
    assert sc.potentiel_point(pt).role == "plus"
    assert not [c for c in sc.constats if c.regle == "borne.type_potentiel"]
    # Deux étages d'un même potentiel aux types incompatibles : pas de rôle, avertissement.
    regler_type_potentiel(session, [_b(projet, "2")], "PE")
    sc = calculer_schema(session, projet)
    assert sc.potentiel_point(pt).role is None
    assert len([c for c in sc.constats if c.regle == "borne.type_potentiel"]) == 1
    # Étage contraire au rôle posé par une définition de potentiel.
    regler_type_potentiel(session, [_b(projet, "2")], "")
    definir_potentiel(session, page, 35, 62.5, role="moins", nature="DC")
    sc = calculer_schema(session, projet)
    assert sc.potentiel_point(pt).role == "moins"
    assert any(c.regle == "borne.type_potentiel" and "-X1:1" in c.objet for c in sc.constats)


# --- API et ligne de commande -------------------------------------------------------------------------------------


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        projet = projet_demo(s)
        sc = _schema(s, projet)
        b = creer_bornier(s, projet, "-X9", S01)
        ajouter_bornes(s, b, "acme:TB-2.5-GR", 2)
        s.commit()
        ids = {"projet": str(projet.id), "p21": str(sc["p21"].id), "x9": str(b.id),
               "b1": str(next(f.id for f in b.fonctions if f.designation == "1"))}
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    r = c.post(f"/pages/{ids['p21']}/definitions_liaison", json={"x": 100, "y": 95, "section_alternative": "14 AWG"})
    assert r.status_code == 200, r.text
    nav = {(x["de"], x["vers"]): x for x in c.get(f"/projets/{ids['projet']}/connexions").json()}
    assert nav[(X1, K11)]["section_alternative"] == "14 AWG"
    r = c.patch(f"/projets/{ids['projet']}/connexions", json={"connexions": [[G1M, A2]], "section_alternative": "12"})
    assert r.status_code == 200, r.text
    nav = {(x["de"], x["vers"]): x for x in c.get(f"/projets/{ids['projet']}/connexions").json()}
    assert nav[(G1M, A2)]["section_alternative"] == "12 AWG"
    r = c.post(f"/appareils/{ids['x9']}/bornes/type-potentiel", json={"etages": [ids["b1"]], "type_potentiel": "PE"})
    assert r.status_code == 200, r.text
    lignes = c.get(f"/appareils/{ids['x9']}/bornier").json()["bornes"]
    assert [(x["borne"], x["type_potentiel"]) for x in lignes] == [("1", "PE"), ("2", None)]
    r = c.post(f"/appareils/{ids['x9']}/bornes/type-potentiel", json={"etages": [ids["b1"]], "type_potentiel": "Z"})
    assert r.status_code == 422
    assert c.post(f"/appareils/{ids['x9']}/bornes/type-potentiel", json={"type_potentiel": "PE"}).status_code == 422
    r = c.patch(f"/appareils/{ids['x9']}/bornes", json={"selection": "2", "valeurs": {"type_potentiel": "-"}})
    assert r.status_code == 200, r.text
    assert c.get(f"/appareils/{ids['x9']}/bornier").json()["bornes"][1]["type_potentiel"] == "moins"


def test_cli(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "bornier", "bornes", "demo", "P1", "--motif", "1-2", "--", "=A1+S01-X1", "acme:TB-2.5-GR", "0"]) == 0
    capsys.readouterr()
    assert main([*db, "bornier", "type-potentiel", "demo", "P1", "--", "-X1:1", "pe"]) == 0
    assert "type de potentiel PE" in capsys.readouterr().out
    assert main([*db, "bornier", "modifier", "demo", "P1", "--bornes", "2", "--type-potentiel", "N", "--", "=A1+S01-X1"]) == 0
    assert main([*db, "bornier", "type-potentiel", "demo", "P1", "--", "-X1:1", "Q"]) == 1
    capsys.readouterr()
    assert main([*db, "bornier", "type-potentiel", "demo", "P1", "--", "-X1:2", "indefini"]) == 0
    assert "indéfini" in capsys.readouterr().out
