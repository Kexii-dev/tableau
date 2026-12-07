"""Vérification en ligne pendant la saisie, comme l'« Online-Prüfung » d'EPLAN : mode des règles dans
les schémas de vérification, refus d'une saisie fautive (sauf message traité), avertissements signalés,
portée locale (pas de recalcul du projet), ligne de commande et API (SQLite et PostgreSQL)."""

from __future__ import annotations

import json
import time
from collections import Counter

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from tableau.api import creer_app
from tableau.cli import main
from tableau.constats import Gravite, avertissement, erreur, info
from tableau.db import controles as module_controles
from tableau.db import depot_schemas
from tableau.db.base import ouvrir_session
from tableau.db.controles import controler_projet
from tableau.db.depot import profil_par_code
from tableau.db.depot_implantation import placer_appareil
from tableau.db.depot_projets import ajouter_appareil, creer_projet, projet_par_code, repere_structure
from tableau.db.en_ligne import ErreurEnLigne, constats_signales
from tableau.db.messages import traiter
from tableau.regles import CATALOGUE, EN_LIGNE_GLOBALES, VERIFIABLES_EN_LIGNE
from tableau.standard.moteur import Controles, verifier_profil
from tableau.standard.schema import ReglageControle, SchemaControle

from .test_implantation import _scene
from .test_projets import charger_demo

S01 = "=A1+S01"

SAISIE = """
  - code: saisie
    libelle: {fr: Saisie, de: Eingabe}
    regles:
      - {code: reperage.doublon, gravite: avertissement, mode: en_ligne}
      - {code: appareil.designation, mode: [hors_ligne, en_ligne]}
"""
"""Schéma ajouté à une copie du profil de démonstration : le repère en double, abaissé en
avertissement, n'est vérifié qu'en ligne."""


def _preparer(session, schema: str | None = "etude", dossier=None):
    if dossier is None:
        charger_demo(session)
    else:
        charger_demo(session, dossier)
    p = creer_projet(session, "demo", "P1", "Vérification en ligne")
    repere_structure(session, p, "=", "A1", {"fr": "Armoire"})
    repere_structure(session, p, "+", "S01", {"fr": "Commande"})
    p.schema_controle = schema
    session.commit()
    return p


def _projet(session):
    return projet_par_code(session, profil_par_code(session, "demo"), "P1")


@pytest.fixture
def profil_saisie(copie_demo):
    f = copie_demo / "standard" / "controles.yaml"
    f.write_text(f.read_text(encoding="utf-8") + SAISIE, encoding="utf-8")
    return copie_demo


# --- catalogue et profil ------------------------------------------------------------------------


def test_le_catalogue_dit_ce_qui_peut_etre_verifie_en_ligne():
    assert VERIFIABLES_EN_LIGNE <= CATALOGUE.keys()
    assert CATALOGUE["reperage.doublon"].en_ligne and CATALOGUE["implantation.chevauchement"].en_ligne
    # règles globales vérifiables sur le périmètre de l'écriture
    for code in ("potentiel.contradiction", "liaison.contradiction", "automate.adresse_doublon", "cable.pe"):
        assert CATALOGUE[code].en_ligne and code in EN_LIGNE_GLOBALES
    # règles qui demandent le projet entier
    for code in ("schema.non_raccorde", "schema.interruption", "potentiel.cles", "automate.bus_maitres", "projet.vide"):
        assert not CATALOGUE[code].en_ligne


def test_mode_d_une_regle():
    assert ReglageControle(code="reperage.doublon").mode == ["hors_ligne"]  # défaut : comme avant
    assert ReglageControle(code="reperage.doublon", mode="en_ligne").mode == ["en_ligne"]
    assert ReglageControle(code="reperage.doublon", mode=["en_ligne", "en_ligne"]).mode == ["en_ligne"]
    with pytest.raises(ValidationError):
        ReglageControle(code="reperage.doublon", mode=["partout"])
    with pytest.raises(ValidationError):
        ReglageControle(code="reperage.doublon", mode=[])


def test_regle_globale_declaree_en_ligne_refusee(profil_demo):
    p = profil_demo.profil
    faux = p.standard.model_copy(update={"controle_defaut": None, "controles": [SchemaControle(code="x", regles=[
        ReglageControle(code="schema.non_raccorde", mode=["hors_ligne", "en_ligne"]),
        ReglageControle(code="reperage.doublon", mode="en_ligne"),
    ])]})
    constats = verifier_profil(p.model_copy(update={"standard": faux}))
    refus = [c for c in constats if c.regle == "controles.regle"]
    assert len(refus) == 1 and refus[0].gravite is Gravite.ERREUR
    assert "schema.non_raccorde" in refus[0].message and "non vérifiable en ligne" in refus[0].message
    # le profil de démonstration déclare des règles en ligne valides
    assert not [c for c in verifier_profil(p) if c.gravite is Gravite.ERREUR]
    etude = Controles(next(s for s in p.standard.controles if s.code == "etude"))
    assert {"reperage.doublon", "implantation.chevauchement"} <= etude.regles_en_ligne


def test_hors_ligne_et_en_ligne():
    c = Controles(SchemaControle(code="s", regles=[
        ReglageControle(code="reperage.doublon", mode="en_ligne"),
        ReglageControle(code="appareil.article", mode=["hors_ligne", "en_ligne"]),
        ReglageControle(code="appareil.designation", actif=False, mode="en_ligne"),
        ReglageControle(code="schema.non_raccorde"),
    ]))
    assert c.regles_en_ligne == {"reperage.doublon", "appareil.article"}
    constats = [erreur("reperage.doublon", "x"), info("appareil.article", "y"), erreur("appareil.designation", "z"),
                avertissement("schema.non_raccorde", "w"), info("projet.vide", "v")]
    assert [x.regle for x in c.appliquer(constats)] == ["appareil.article", "schema.non_raccorde", "projet.vide"]
    assert [x.regle for x in c.appliquer(constats, mode="en_ligne")] == ["reperage.doublon", "appareil.article"]
    assert len(c.appliquer(constats, mode=None)) == 4  # la saisie d'un repère reste telle quelle
    assert Controles().regles_en_ligne == frozenset()


# --- à la saisie ----------------------------------------------------------------------------------


def test_une_erreur_en_ligne_refuse_la_saisie(fabrique):
    with ouvrir_session(fabrique, "dr") as s:
        p = _preparer(s)
        ajouter_appareil(s, p, "-K1", S01)
        s.commit()
        assert constats_signales(s) == []
        ajouter_appareil(s, p, "-K1", S01)
        with pytest.raises(ErreurEnLigne, match="=A1\\+S01-K1 : repère présent 2 fois") as refus:
            s.commit()
        assert [(c.regle, c.gravite, c.objet) for c in refus.value.constats] == [
            ("reperage.doublon", Gravite.ERREUR, "=A1+S01-K1")]
        s.rollback()
        assert [a.repere for a in _projet(s).appareils] == ["=A1+S01-K1"]
        # une saisie correcte passe
        ajouter_appareil(s, p, "-K2", S01)
        s.commit()
    with ouvrir_session(fabrique, "dr") as s:
        assert sorted(a.repere for a in _projet(s).appareils) == ["=A1+S01-K1", "=A1+S01-K2"]


def test_sans_regle_en_ligne_rien_ne_change(fabrique):
    with ouvrir_session(fabrique, "dr") as s:
        p = _preparer(s, schema=None)  # « complet » : tout hors ligne
        ajouter_appareil(s, p, "-K1", S01)
        ajouter_appareil(s, p, "-K1", S01)
        s.commit()
        assert constats_signales(s) == []
        assert any(c.regle == "reperage.doublon" for c in controler_projet(s, p))


def test_un_message_traite_ne_refuse_plus(fabrique):
    with ouvrir_session(fabrique, "dr") as s:
        p = _preparer(s, schema=None)
        k1 = ajouter_appareil(s, p, "-K1", S01)
        ajouter_appareil(s, p, "-K1", S01)
        s.commit()
        doublon = next(c for c in controler_projet(s, p) if c.regle == "reperage.doublon")
        traiter(s, p, doublon, "voulu")
        p.schema_controle = "etude"
        s.commit()
        k1.libelle = {"fr": "Relais"}  # touche l'appareil en double : le message traité ne bloque plus
        s.commit()
        assert constats_signales(s) == []
        ajouter_appareil(s, p, "-K1", S01)  # « présent 3 fois » : un nouveau message, refusé
        with pytest.raises(ErreurEnLigne, match="présent 3 fois"):
            s.commit()
        s.rollback()


def test_un_avertissement_en_ligne_est_accepte_et_signale(fabrique, profil_saisie):
    with ouvrir_session(fabrique, "dr") as s:
        p = _preparer(s, "saisie", profil_saisie)
        ajouter_appareil(s, p, "-K1", S01)
        ajouter_appareil(s, p, "-K1", S01)
        s.commit()
        assert [(c.gravite, c.regle, c.objet, c.message) for c in constats_signales(s)] == [
            (Gravite.AVERTISSEMENT, "reperage.doublon", "=A1+S01-K1", "repère présent 2 fois")]
        # règle en ligne seulement : le contrôle du projet ne l'émet pas
        assert not any(c.regle == "reperage.doublon" for c in controler_projet(s, p))
        # portée locale : une saisie sur un autre appareil ne signale pas -K1
        ajouter_appareil(s, p, "-K2", S01)
        s.commit()
        assert constats_signales(s) == []


def test_page_d_implantation_touchee(fabrique):
    with ouvrir_session(fabrique, "dr") as s:
        sc = _scene(s)
        sc["projet"].schema_controle = "etude"
        s.commit()
        placer_appareil(s, sc["page"], sc["x1"], 100, 0)  # bornes libres posées sur la goulotte G1
        s.commit()
        assert [(c.regle, c.message) for c in constats_signales(s)] == [
            ("implantation.chevauchement", f"-X1:{i} chevauche la goulotte G1") for i in (1, 2, 3)]


def test_une_saisie_ne_recalcule_pas_le_projet(fabrique, monkeypatch):
    """Sur un projet de 300 appareils, une écriture ne vérifie que l'appareil touché."""
    with ouvrir_session(fabrique, "dr") as s:
        p = _preparer(s)
        aps = [ajouter_appareil(s, p, f"-K{i}", S01) for i in range(1, 301)]
        s.commit()
        appels: Counter[str] = Counter()

        def compter(module, nom):
            origine = getattr(module, nom)

            def espion(*a, **k):
                appels[nom] += 1
                return origine(*a, **k)

            monkeypatch.setattr(module, nom, espion)

        compter(depot_schemas, "calculer_schema")
        compter(module_controles, "controler_projet")
        compter(module_controles, "controler_appareil")
        aps[150].libelle = {"fr": "Relais 151"}
        debut = time.perf_counter()
        s.commit()
        duree = time.perf_counter() - debut
        assert appels == Counter({"controler_appareil": 1})
        assert duree < 1.0
        aps[10].identifiant = "-K12"  # le doublon se cherche parmi les appareils de même identifiant
        with pytest.raises(ErreurEnLigne, match="-K12 : repère présent 2 fois"):
            s.commit()
        s.rollback()
        assert appels["calculer_schema"] == 0 and appels["controler_projet"] == 0


# --- ligne de commande et API ----------------------------------------------------------------------


def _base(fabrique, url_base, schema="etude", dossier=None):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "ancien") as s:
        p = _preparer(s, schema, dossier)
        return url, str(p.id)


def test_cli(fabrique, url_base, capsys):
    url, _ = _base(fabrique, url_base)
    ajouter = ["--db", url, "--acteur", "dr", "appareil", "ajouter", "demo", "P1", "--structure", S01, "--identifiant=-K1"]
    assert main(ajouter) == 0
    assert "vérification en ligne" not in capsys.readouterr().out
    assert main(ajouter) == 1
    sortie = capsys.readouterr()
    assert "refusé : saisie refusée par la vérification en ligne : =A1+S01-K1 : repère présent 2 fois" in sortie.err
    assert "reperage.doublon" in sortie.out


def test_cli_avertissement(fabrique, url_base, capsys, profil_saisie):
    url, _ = _base(fabrique, url_base, "saisie", profil_saisie)
    ajouter = ["--db", url, "--acteur", "dr", "appareil", "ajouter", "demo", "P1", "--structure", S01, "--identifiant=-K1"]
    assert main(ajouter) == 0
    capsys.readouterr()
    assert main(ajouter) == 0
    sortie = capsys.readouterr().out
    assert "vérification en ligne :" in sortie and "reperage.doublon [=A1+S01-K1] : repère présent 2 fois" in sortie


def test_api(fabrique, url_base):
    url, projet = _base(fabrique, url_base)
    c = TestClient(creer_app(url, acteur="dr", ecriture=True))
    corps = {"identifiant": "-K1", "structure": S01}
    r = c.post(f"/projets/{projet}/appareils", json=corps)
    assert r.status_code == 200 and json.loads(r.headers["X-Tableau-Constats"]) == []
    r = c.post(f"/projets/{projet}/appareils", json=corps)
    assert r.status_code == 422 and "vérification en ligne" in r.json()["detail"]
    attendu = [{"gravite": "erreur", "regle": "reperage.doublon", "message": "repère présent 2 fois", "objet": "=A1+S01-K1"}]
    # Un constat porte aussi son gabarit, ses paramètres et son texte traduit (tests/test_messages_traduits.py).
    source = lambda cs: [{k: x[k] for k in ("gravite", "regle", "message", "objet")} for x in cs]  # noqa: E731
    assert source(r.json()["constats"]) == attendu and source(json.loads(r.headers["X-Tableau-Constats"])) == attendu
    schema = c.get(f"/projets/{projet}/schema").json()
    assert [a["repere"] for a in schema["appareils"]] == ["=A1+S01-K1"]  # rien d'écrit
    assert "X-Tableau-Constats" not in c.get(f"/projets/{projet}/schema").headers  # lecture : pas d'en-tête


def test_api_avertissement(fabrique, url_base, profil_saisie):
    url, projet = _base(fabrique, url_base, "saisie", profil_saisie)
    c = TestClient(creer_app(url, acteur="dr", ecriture=True))
    corps = {"identifiant": "-K1", "structure": S01}
    c.post(f"/projets/{projet}/appareils", json=corps)
    r = c.post(f"/projets/{projet}/appareils", json=corps)
    assert r.status_code == 200
    assert [x["regle"] for x in json.loads(r.headers["X-Tableau-Constats"])] == ["reperage.doublon"]
    assert len(c.get(f"/projets/{projet}/schema").json()["appareils"]) == 2
