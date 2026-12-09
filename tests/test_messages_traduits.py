"""Messages du contrôle dans la langue de l'interface, comme EPLAN : gabarits et paramètres des constats,
catalogue des textes par langue (`src/tableau/textes_controles`), API (`?langue=`, `Accept-Language`,
en-tête `X-Tableau-Constats`, refus 422) et ligne de commande (`--langue`, `LANG`).

Le texte français (`Constat.message`) ne change pas : il reste la clé des messages traités."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.cli import langue_messages, main
from tableau.constats import (
    JOINDRE,
    LANGUE,
    LANGUES,
    Constat,
    Gravite,
    Texte,
    catalogue,
    champs,
    erreur,
    et,
    joindre,
    langue_de,
    msg,
)
from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
from tableau.db.controles import controler_projet
from tableau.db.depot_fiches import NOMS_TYPES
from tableau.db.depot_implantation import NOMS, NOMS_VUE
from tableau.db.messages import cle, messages, traiter
from tableau.droits import CATALOGUE

from .test_messages import _doublon, _preparer, _projet
from .test_verification_en_ligne import _base as base_en_ligne
from .test_xml_projet import _projet as projet_demo
from .test_xml_projet import demo  # noqa: F401 (fixture)

SOURCES = Path(__file__).resolve().parent.parent / "src" / "tableau"


def _gabarits_utilises() -> set[str]:
    """Gabarits cités par le code : premier argument littéral de `msg(…)`, ou texte littéral qui est une clé
    du catalogue (clé choisie par une condition, `cle = "…" if … else "…"`)."""
    fr = catalogue("fr")
    utilises: set[str] = set()
    for fichier in SOURCES.rglob("*.py"):
        for n in ast.walk(ast.parse(fichier.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "msg" \
                    and n.args and isinstance(n.args[0], ast.Constant):
                utilises.add(n.args[0].value)
            elif isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value in fr:
                utilises.add(n.value)
    return utilises


FAMILLES = {"fiche.type.": NOMS_TYPES, "implantation.type.": NOMS, "implantation.nom_vue.": NOMS_VUE,
            "droit.": {code: d.libelle["fr"] for code, d in CATALOGUE.items()}}
"""Gabarits composés (`msg(f"fiche.type.{type}")`) : un par entrée du dictionnaire des noms français."""


# --- catalogue -------------------------------------------------------------------------------------


def test_chaque_gabarit_a_un_texte_dans_chaque_langue_avec_les_memes_parametres():
    fr = catalogue("fr")
    utilises = _gabarits_utilises()
    assert len(utilises) > 250
    assert not utilises - set(fr), "gabarits sans texte français"
    for prefixe, noms in FAMILLES.items():
        for code, nom in noms.items():
            assert fr[prefixe + code] == nom  # même texte que le nom français du noyau
    # `aide.*` : textes d'aide de la ligne de commande, clés tirées de l'arbre des commandes (tableau.cli_aide),
    # contrôlés contre le parseur par tests/test_restes_lot6.py
    # `annulation.verbe.*`, `annulation.type.*` : libellés composés des opérations à annuler (tests/test_restes_lot7.py)
    # `recherche.champ.*` : noms des champs de résultat du CSV, comme l'éditeur (tests/test_resultats_tri_export.py)
    familles = {k for k in fr if k.startswith((*FAMILLES, "nomenclature.article.", "aide.", "annulation.verbe.",
                                               "annulation.type.", "recherche.champ."))}
    assert set(fr) - utilises - familles == set(), "textes sans usage"
    for langue in LANGUES:
        textes = catalogue(langue)
        assert set(textes) == set(fr), f"{langue} : gabarits manquants ou en trop"
        for k, texte in textes.items():
            assert champs(texte) == champs(fr[k]), f"{langue} : paramètres de {k}"
            assert texte.strip() or texte == fr[k]


def test_le_francais_garde_le_texte_source():
    assert msg("reperage.doublon.repere_present", n=2) == "repère présent 2 fois"
    t = msg("cable.section", designation="BN", section_conducteur=0.75, demandee=1.5)
    assert t == "conducteur BN de 0.75 mm² pour une section demandée de 1.5 mm²"
    assert msg("bibliotheque.identifiant.cle_gtin", valeur="123") == "GTIN '123' : clé de contrôle fausse"
    assert msg("bibliotheque.macro.variable_non", nom="x") == "variable {x} non déclarée"
    assert isinstance(t, str) and t.gabarit == "cable.section" and t.parametres["demandee"] == 1.5


def test_traduction_parametres_et_imbrication():
    t = msg("reperage.doublon.repere_present", n=3)
    assert t.texte("de") == "BMK 3-mal vorhanden" and t.texte("en") == "DT present 3 times" and t.texte("fr") == t
    # Un paramètre qui est lui-même un message se lit dans la même langue ; un libellé du projet, tel quel.
    quoi = msg("bibliotheque.quoi.article_fonctions", cle="volta:RL")
    d = msg("bibliotheque.doublon", quoi=quoi)
    assert d == "article volta:RL : fonctions : en double"
    assert d.texte("de") == "Artikel volta:RL: Funktionen: doppelt"
    assert msg("cable.blindage.blindage_relie", designation="SH", libelle="L+ Steuerung").texte("de").endswith(
        "Potenzial L+ Steuerung verbunden (erwartet: PE)")
    # Listes jointes : éléments et séparateur traduits.
    liste = joindre(msg(f"fiche.type.{t}") for t in ("broche_male", "broche_femelle"))
    assert liste == "mâle, femelle" and liste.texte("de") == "Stift, Buchse"
    assert et(["{octet}", "{bit}"]) == "{octet} et {bit}" and et(["{octet}", "{bit}"]).texte("en") == "{octet} and {bit}"
    assert liste.gabarit == JOINDRE


def test_langue_courante_et_repli():
    t = msg("projet.vide")
    jeton = LANGUE.set("de")
    try:
        assert t.texte() == "Projekt ohne Betriebsmittel"
        c = Constat(Gravite.INFO, "projet.vide", t, "P1")
        assert c.ligne() == "info: projet.vide [P1]: Projekt ohne Betriebsmittel"
        assert str(c) == "info: projet.vide [P1] : projet sans appareil"  # str : toujours le texte source
        # Message sans gabarit (texte d'une exception) : tel quel dans toutes les langues.
        assert Constat(Gravite.ERREUR, "standard.chargement", "boum").texte() == "boum"
    finally:
        LANGUE.reset(jeton)
    assert t.texte("xx") == "projet sans appareil"  # langue absente du catalogue : le français


def test_langue_de():
    assert langue_de("de") == "de" and langue_de("de-CH") == "de" and langue_de("de_CH.UTF-8") == "de"
    assert langue_de("fr-CH,fr;q=0.9,de;q=0.8") == "fr"
    assert langue_de("it-CH,de;q=0.5,fr;q=0.7") == "fr"  # par préférence, l'italien n'est pas au catalogue
    assert langue_de("it") is None and langue_de("") is None and langue_de(None) is None and langue_de("C.UTF-8") is None


def test_constat_egalite_et_donnees():
    a = erreur("reperage.doublon", msg("reperage.doublon.repere_present", n=2), "-K1")
    b = Constat(Gravite.ERREUR, "reperage.doublon", "repère présent 2 fois", "-K1")
    assert a == b and hash(a) == hash(b) and cle(a) == cle(b)  # la clé des messages traités ne change pas
    assert a.gabarit == "reperage.doublon.repere_present" and a.parametres == {"n": 2} and b.gabarit is None
    d = a.en_donnees("de")
    assert d == {"gravite": "erreur", "regle": "reperage.doublon", "message": "repère présent 2 fois", "objet": "-K1",
                 "gabarit": "reperage.doublon.repere_present", "parametres": {"n": 2}, "texte": "BMK 2-mal vorhanden"}
    imbrique = erreur("bibliotheque.doublon", msg("bibliotheque.doublon", quoi=msg("bibliotheque.quoi.articles")), "x")
    assert json.loads(json.dumps(imbrique.en_donnees()))["parametres"] == {
        "quoi": {"gabarit": "bibliotheque.quoi.articles", "parametres": {}}}
    # Le gabarit suit le constat quand un schéma de vérification change sa gravité.
    assert Constat(Gravite.AVERTISSEMENT, a.regle, a.message, a.objet).texte("de") == "BMK 2-mal vorhanden"


def test_un_message_traite_le_reste_dans_toutes_les_langues(fabrique):
    with ouvrir_session(fabrique, "dr") as s:
        p = _preparer(s)
        jeton = LANGUE.set("de")
        try:
            traiter(s, p, _doublon(s, p), "voulu")
            s.commit()
            m = next(m for m in messages(s, p, controler_projet(s, p)) if m.constat.regle == "reperage.doublon")
            assert m.traite and m.marquage.message == "repère présent 2 fois"  # clé : le texte source
            assert "BMK 2-mal vorhanden" in str(m)
        finally:
            LANGUE.reset(jeton)


def test_tous_les_constats_de_la_demonstration_se_traduisent(demo):  # noqa: F811
    constats = controler_projet(demo, projet_demo(demo))
    avec = [c for c in constats if c.gabarit]
    assert avec and len(avec) == len(constats)
    for c in avec:
        json.dumps(c.en_donnees())
        for langue in LANGUES:
            assert c.texte(langue)
        assert c.texte("fr") == c.message
    assert any(c.texte("de") != c.message for c in avec)


# --- API -------------------------------------------------------------------------------------------


@pytest.fixture
def base_messages(fabrique, url_base):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "ancien") as s:
        p = _preparer(s)
        s.commit()
        return url, str(p.id)


def _doublons(liste):
    return [c for c in liste if c["regle"] == "reperage.doublon"]


def test_api_controles_dans_la_langue_demandee(base_messages):
    url, _ = base_messages
    c = TestClient(creer_app(url))
    chemin = "/profils/demo/projets/P1/controles"
    [fr] = _doublons(c.get(chemin).json())
    assert fr["message"] == fr["texte"] == "repère présent 2 fois"
    assert fr["gabarit"] == "reperage.doublon.repere_present" and fr["parametres"] == {"n": 2}
    [de] = _doublons(c.get(chemin, params={"langue": "de"}).json())
    assert de["texte"] == "BMK 2-mal vorhanden" and de["message"] == "repère présent 2 fois"
    [de] = _doublons(c.get(chemin, headers={"Accept-Language": "de-CH,de;q=0.9"}).json())
    assert de["texte"] == "BMK 2-mal vorhanden"
    [en] = _doublons(c.get(chemin, params={"langue": "en"}, headers={"Accept-Language": "de"}).json())
    assert en["texte"] == "DT present 2 times"  # le paramètre l'emporte sur l'en-tête


def test_api_en_ligne_et_refus_dans_la_langue_de_l_interface(fabrique, url_base):
    url, projet = base_en_ligne(fabrique, url_base)  # schéma de vérification « etude » : repère en double refusé en ligne
    c = TestClient(creer_app(url, acteur="dr", ecriture=True))
    corps = {"identifiant": "-K5", "structure": "=A1+S01"}
    assert c.post(f"/projets/{projet}/appareils", json=corps).status_code == 200
    r = c.post(f"/projets/{projet}/appareils", json=corps, headers={"Accept-Language": "de"})
    assert r.status_code == 422
    assert r.json()["detail"] == "Eingabe von der Online-Prüfung abgelehnt: =A1+S01-K5: BMK 2-mal vorhanden"
    [x] = _doublons(r.json()["constats"])
    assert x["texte"] == "BMK 2-mal vorhanden" and x["message"] == "repère présent 2 fois"
    [y] = _doublons(json.loads(r.headers["X-Tableau-Constats"]))
    assert y["texte"] == "BMK 2-mal vorhanden"
    r = c.post(f"/projets/{projet}/appareils", json=corps)
    assert r.json()["detail"] == "saisie refusée par la vérification en ligne : =A1+S01-K5 : repère présent 2 fois"



def test_editeur_envoie_sa_langue():
    js = (SOURCES / "editeur" / "editeur.js").read_text(encoding="utf-8")
    assert '"Accept-Language": etat.langue' in js and "c.texte ?? c.message" in js


# --- ligne de commande -----------------------------------------------------------------------------


def test_cli_langue(base_messages, capsys, monkeypatch):
    url, _ = base_messages
    controler = ["--db", url, "projet", "controler", "demo", "P1"]
    assert main(controler) == 1
    assert "reperage.doublon [=A1+S01-K1] : repère présent 2 fois" in capsys.readouterr().out
    assert main(["--langue", "de", *controler]) == 1
    assert "reperage.doublon [=A1+S01-K1]: BMK 2-mal vorhanden" in capsys.readouterr().out
    assert main(["--langue", "en", *controler]) == 1
    assert "DT present 2 times" in capsys.readouterr().out
    monkeypatch.setenv("LANG", "de_CH.UTF-8")
    assert main(controler) == 1
    assert "BMK 2-mal vorhanden" in capsys.readouterr().out
    assert LANGUE.get() == "fr"  # rendu après la commande
    monkeypatch.setenv("LANG", "en_US.UTF-8")  # seulement fr ou de depuis LANG
    assert langue_messages() == "fr" and langue_messages("en") == "en"
    monkeypatch.setenv("LANG", "de_DE.UTF-8")
    assert main(["--db", url, "message", "lister", "demo", "P1"]) == 0
    assert "BMK 2-mal vorhanden" in capsys.readouterr().out
    # Désigner un constat par un extrait du message dans la langue d'affichage.
    assert main(["--db", url, "--acteur", "dr", "message", "traiter", "demo", "P1", "--message", "2-mal",
                 "--", "reperage.doublon", "=A1+S01-K1"]) == 0
    assert "erledigt: erreur: reperage.doublon [=A1+S01-K1]: BMK 2-mal vorhanden" in capsys.readouterr().out
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:
        p = _projet(s)
        assert all(m.traite for m in messages(s, p, controler_projet(s, p)) if m.constat.regle == "reperage.doublon")


def test_messages_de_l_api_et_sorties_communes_de_la_cli_traduits(base_messages, capsys):
    """404 et 422 de l'API (catalogue `api.*`) et sorties communes de la ligne de commande (`cli.*`) dans la langue
    demandée."""
    url, _ = base_messages
    c = TestClient(creer_app(url))
    assert c.get("/profils/demo/projets/ABSENT").json()["detail"] == "projet inconnu : 'ABSENT'"
    assert c.get("/profils/demo/projets/ABSENT", headers={"Accept-Language": "de"}).json()["detail"] == "unbekanntes Projekt: 'ABSENT'"
    r = c.get("/pages/00000000-0000-0000-0000-000000000000.svg", headers={"Accept-Language": "en"})
    assert r.status_code == 404 and r.json()["detail"].startswith("unknown page")
    r = c.post("/profils/demo/projets.xml", content=b"<x/>", headers={"Accept-Language": "en"})
    assert r.status_code == 403 and r.json()["detail"].startswith("read-only API")
    assert main(["--db", url, "--langue", "de", "projet", "controler", "demo", "ABSENT"]) == 1
    assert capsys.readouterr().err.startswith("abgelehnt: ")
    assert main(["--db", url, "--langue", "en", "projet", "modifier", "demo", "P1", "--titre", "x"]) == 2
    assert capsys.readouterr().err.strip() == "--acteur is required to write"
    for cle in ("api.projet_inconnu", "api.objet_inconnu", "cli.refuse", "cli.bilan", "cli.base_non_migree"):
        for langue in ("de", "en"):
            texte = msg(cle, code="x", type="t", ident="i", texte="t", e=1, a=2, i=3).texte(langue)
            assert "ß" not in texte and " :" not in texte


def test_texte_est_un_str():
    t = msg("projet.vide")
    assert isinstance(t, Texte) and t + "!" == "projet sans appareil!" and t.upper() == "PROJET SANS APPAREIL"
    import pickle

    assert pickle.loads(pickle.dumps(t)).texte("de") == "Projekt ohne Betriebsmittel"
