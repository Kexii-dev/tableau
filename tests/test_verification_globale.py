"""Vérification en ligne des règles globales, comme l'« Online-Prüfung » d'EPLAN : potentiels, liaisons et
câbles calculés sur le seul périmètre de l'écriture (pages touchées, voisines par un renvoi d'interruption,
pages des câbles), doublons d'adresse entre cartes d'automate (station et bus de la carte touchée),
renommage de structure (repères de ses appareils revérifiés), sans recalcul du projet (SQLite et PostgreSQL)."""

from __future__ import annotations

import time
from functools import partial

import pytest

from tableau.constats import Gravite
from tableau.db import depot_schemas
from tableau.db.base import ouvrir_session
from tableau.db.controles import controler_projet
from tableau.db.depot_automates import modifier_point_automate, point_automate_par_repere, regler_carte
from tableau.db.depot_projets import ajouter_appareil, creer_projet, modifier_repere_structure, repere_structure
from tableau.db.depot_schemas import ajouter_liaison, creer_page, definir_potentiel, placer
from tableau.db.en_ligne import ErreurEnLigne, constats_signales
from tableau.db.messages import traiter
from tableau.db.schemas import Page

from . import test_automates, test_schemas
from .test_projets import charger_demo

GLOBALE = """
  - code: globale
    libelle: {fr: Vérification globale en ligne, de: Globale Online-Prüfung, en: Global online check}
    regles:
      - {code: potentiel.contradiction, mode: [hors_ligne, en_ligne]}
      - {code: liaison.contradiction, mode: [hors_ligne, en_ligne]}
      - {code: schema.tension_bobine, mode: [hors_ligne, en_ligne]}
      - {code: automate.adresse_doublon, mode: [hors_ligne, en_ligne]}
      - {code: automate.mnemonique_doublon, mode: [hors_ligne, en_ligne]}
      - {code: automate.emplacement_doublon, mode: [hors_ligne, en_ligne]}
      - {code: reperage.doublon, mode: [hors_ligne, en_ligne]}
"""


@pytest.fixture
def profil_global(copie_demo):
    f = copie_demo / "standard" / "controles.yaml"
    f.write_text(f.read_text(encoding="utf-8") + GLOBALE, encoding="utf-8")
    return copie_demo


@pytest.fixture
def espion(monkeypatch):
    """Appels de `calculer_schema` : `None` pour un calcul du projet entier, sinon le nombre de pages calculées."""
    appels: list[int | None] = []
    origine = depot_schemas.calculer_schema

    def calculer(session, projet, nuages=None, perimetre=None):
        appels.append(None if perimetre is None else len(list(perimetre[0])))
        return origine(session, projet, nuages, perimetre)

    monkeypatch.setattr(depot_schemas, "calculer_schema", calculer)
    return appels


def _schema(session, profil):
    """Les deux pages de `test_schemas._schema` (le +24 V passe de la page 21 à la page 22 par une interruption)."""
    monkeypatch_demo = test_schemas.charger_demo
    try:
        test_schemas.charger_demo = partial(charger_demo, dossier=profil)
        p = test_schemas.projet_demo(session)
    finally:
        test_schemas.charger_demo = monkeypatch_demo
    s = test_schemas._schema(session, p)
    p.schema_controle = "globale"
    session.commit()
    return p, s


# --- potentiels et liaisons --------------------------------------------------------------------------


def test_potentiels_contradictoires_refuses_a_la_saisie(fabrique, profil_global, espion):
    with ouvrir_session(fabrique, "dr") as s:
        p, sc = _schema(s, profil_global)
        definir_potentiel(s, sc["p21"], 35, 59, tension="+24VDC")
        s.commit()
        assert constats_signales(s) == []
        # Périmètre : la page 21 et sa voisine 22 (interruption +24VDC), pas le projet.
        assert espion and all(n is not None and n <= 2 for n in espion)
        definir_potentiel(s, sc["p21"], 60, 65, tension="+48VDC")
        with pytest.raises(ErreurEnLigne, match="potentiels contradictoires|tension") as refus:
            s.commit()
        assert [c.regle for c in refus.value.constats if c.gravite is Gravite.ERREUR] == ["potentiel.contradiction"]
        s.rollback()
        # Le contrôle du projet trouve la même chose : traité, le message ne refuse plus la saisie.
        definir_potentiel(s, sc["p21"], 60, 65, tension="+48VDC")
        p.schema_controle = None
        s.commit()
        c = next(x for x in controler_projet(s, p) if x.regle == "potentiel.contradiction")
        traiter(s, p, c, "voulu")
        p.schema_controle = "globale"
        s.commit()
        ajouter_liaison(s, sc["p21"], "angle", 200, 200)
        s.commit()
        assert not [x for x in constats_signales(s) if x.regle == "potentiel.contradiction"]


def test_ecriture_hors_schema_ne_calcule_rien(fabrique, profil_global, espion):
    with ouvrir_session(fabrique, "dr") as s:
        p, _ = _schema(s, profil_global)
        espion.clear()
        k9 = ajouter_appareil(s, p, identifiant="-K9", structure=test_schemas.S01)  # non placé
        s.commit()
        k9.libelle = {"fr": "Relais"}
        s.commit()
        assert espion == []


def test_page_sans_lien_calculee_seule(fabrique, profil_global, espion):
    with ouvrir_session(fabrique, "dr") as s:
        p, _ = _schema(s, profil_global)
        p30 = creer_page(s, p, "30", "Autre", test_schemas.DOC)
        s.commit()
        espion.clear()
        ajouter_liaison(s, p30, "angle", 100, 100)
        s.commit()
        assert espion == [1]


# --- doublons entre cartes d'automate ----------------------------------------------------------------


def test_adresse_en_double_entre_cartes(fabrique, profil_global, monkeypatch, espion):
    monkeypatch.setattr(test_automates, "charger_demo", partial(charger_demo, dossier=profil_global))
    with ouvrir_session(fabrique, "dr") as s:
        sc = test_automates._scene(s)
        p = sc["projet"]
        p.schema_controle = "globale"
        s.commit()
        ai0 = point_automate_par_repere(p, "-A2:AI0")
        modifier_point_automate(s, ai0, adresse="%I0.0")  # celle de -A1:I0, dans la même station API1
        with pytest.raises(ErreurEnLigne, match="adresse %I0.0 en double") as refus:
            s.commit()
        assert {c.regle for c in refus.value.constats if c.gravite is Gravite.ERREUR} == {"automate.adresse_doublon"}
        s.rollback()
        # Mnémonique en double : un avertissement, accepté et signalé.
        ai0 = point_automate_par_repere(p, "-A2:AI0")
        modifier_point_automate(s, ai0, mnemonique="Niveau")
        modifier_point_automate(s, point_automate_par_repere(p, "-A1:I0"), mnemonique="niveau")
        s.commit()
        assert [c.regle for c in constats_signales(s)] == ["automate.mnemonique_doublon"]
        # Une autre station : plus de doublon.
        regler_carte(s, sc["a2"], station="API2")
        s.commit()
        modifier_point_automate(s, point_automate_par_repere(p, "-A2:AI0"), adresse="%I0.0")
        s.commit()
        assert not [c for c in constats_signales(s) if c.regle.endswith("_doublon")]
        assert None not in espion  # jamais le schéma du projet entier


# --- renommage de structure --------------------------------------------------------------------------


def test_renommage_de_structure_verifie_en_ligne(fabrique, profil_global):
    with ouvrir_session(fabrique, "dr") as s:
        charger_demo(s, profil_global)
        p = creer_projet(s, "demo", "P1", "Renommage")
        repere_structure(s, p, "=", "A1")
        repere_structure(s, p, "+", "S01")
        for i in range(1, 51):
            ajouter_appareil(s, p, f"-K{i}", "=A1+S01")
        ajouter_appareil(s, p, "-K1", "=A1+S01")  # en double, accepté hors ligne
        s.commit()
        doublon = next(c for c in controler_projet(s, p) if c.regle == "reperage.doublon")
        traiter(s, p, doublon, "à reprendre")
        p.schema_controle = "globale"
        s.commit()
        # Le renommage change le repère des 51 appareils : le doublon traité devient un nouveau message, refusé.
        modifier_repere_structure(s, p, "+", "S01", "S02")
        debut = time.perf_counter()
        with pytest.raises(ErreurEnLigne, match=r"=A1\+S02-K1 : repère présent 2 fois"):
            s.commit()
        assert time.perf_counter() - debut < 1.0
        s.rollback()
        # Une description changée ne renomme rien : rien à revérifier.
        modifier_repere_structure(s, p, "+", "S01", description="Commande")
        s.commit()
        assert constats_signales(s) == []


def test_gros_projet_une_saisie_reste_rapide(fabrique, profil_global, espion):
    """40 pages de 5 relais câblés (200 appareils, 400 symboles) : une liaison posée sur une page ne calcule que
    cette page, en moins d'une seconde."""
    with ouvrir_session(fabrique, "dr") as s:
        charger_demo(s, profil_global)
        p = creer_projet(s, "demo", "P1", "Gros projet")
        pages = []
        for n in range(1, 41):
            page = creer_page(s, p, str(n), f"Page {n}", test_schemas.DOC)
            pages.append(page)
            for i in range(5):
                k = ajouter_appareil(s, p, identifiant=f"-K{n * 10 + i}", structure=test_schemas.S01,
                                     article="volta:RL-24-1W")
                bobine = next(f for f in k.fonctions if f.nom == "bobine")
                contact = next(f for f in k.fonctions if f.nom == "contact")
                placer(s, page, bobine, 30 + 40 * i, 80)
                placer(s, page, contact, 30 + 40 * i, 160, symbole="inverseur")
        p.schema_controle = "globale"
        s.commit()
        page_id = pages[19].id
    with ouvrir_session(fabrique, "dr") as s:  # session neuve, comme une requête de l'API
        espion.clear()
        debut = time.perf_counter()
        ajouter_liaison(s, s.get(Page, page_id), "angle", 300, 250)
        s.commit()
        duree = time.perf_counter() - debut
        assert duree < 1.0
        assert espion == [1]
