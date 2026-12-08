"""Lot B5 « appareils-symboles » (écarts EPLAN 04-devices) : échanger les repères de deux appareils (E-04-046),
fonction non placée d'une définition quelconque (E-04-084), sélection d'appareils (E-04-113), représentation
graphique (E-04-032). Noyau, API (annulation comprise) et ligne de commande, SQLite et PostgreSQL."""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import (ajouter_appareil, appareil_par_repere, creer_projet, fonction_externe,
                                      nouvelle_fonction, regler_representation, representation_fonction,
                                      supprimer_fonction)
from tableau.db.depot_reperes import echanger_reperes
from tableau.db.depot_selection import selection_appareils
from tableau.db.projets import Projet

from .test_edition_annuler_copier import _client, _hist, base  # noqa: F401  (fixture)
from .test_projets import charger_demo
from .test_ui_contextuels_accueil import EDITEUR, _fonction, _js, registre  # noqa: F401  (fixture)


@pytest.fixture
def projet(session):
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    ajouter_appareil(session, p, identifiant="-K1", structure="=A1+S01", article="volta:RL-24-1W")
    ajouter_appareil(session, p, identifiant="-K2", structure="=A1+S02", article="volta:RL-48-1W")
    ajouter_appareil(session, p, identifiant="-F1", structure="=A1+S01", article="volta:MCB-C10-1P")
    return p


# --- E-04-046 : échanger les repères ---------------------------------------------------------------------------


def test_echanger_les_reperes_complets(session, projet):
    k1, k2 = appareil_par_repere(projet, "=A1+S01-K1"), appareil_par_repere(projet, "=A1+S02-K2")
    article_k1 = k1.principales[0].articles[0].article.cle
    assert echanger_reperes(session, k1, k2) == ("=A1+S02-K2", "=A1+S01-K1")
    # chaque appareil garde ses fonctions et son article, sous le repère de l'autre
    assert appareil_par_repere(projet, "=A1+S02-K2") is k1 and k1.principales[0].articles[0].article.cle == article_k1
    assert k1.repere_manuel and k2.repere_manuel
    assert all(f.repere.startswith("=A1+S02-K2") for f in k1.fonctions)  # repère de fonction : celui de l'appareil


def test_echanger_les_reperes_refus(session, projet):
    k1 = appareil_par_repere(projet, "=A1+S01-K1")
    with pytest.raises(ErreurDepot, match="deux appareils différents"):
        echanger_reperes(session, k1, k1)
    autre = creer_projet(session, "demo", "P2", "Projet deux")
    k9 = ajouter_appareil(session, autre, identifiant="-K9", structure="=A1+S01")
    with pytest.raises(ErreurDepot, match="même projet"):
        echanger_reperes(session, k1, k9)
    # repère subordonné : -K1-X1 sous -K1
    sous = ajouter_appareil(session, projet, identifiant="-K1-X1", structure="=A1+S01")
    with pytest.raises(ErreurDepot, match="subordonné"):
        echanger_reperes(session, k1, sous)


def test_echanger_les_reperes_subordonnes_suivent(session, projet):
    k1, k2 = appareil_par_repere(projet, "=A1+S01-K1"), appareil_par_repere(projet, "=A1+S02-K2")
    sous = ajouter_appareil(session, projet, identifiant="-K1-X1", structure="=A1+S01")
    echanger_reperes(session, k1, k2)
    assert sous.repere == "=A1+S02-K2-X1"


# --- E-04-084 : fonction non placée quelconque -------------------------------------------------------------------


def test_nouvelle_fonction_non_placee(session, projet):
    k1 = appareil_par_repere(projet, "=A1+S01-K1")
    n = len(k1.fonctions)
    f = nouvelle_fonction(session, k1, "contact_no", designation="2")
    assert len(k1.fonctions) == n + 1 and f.definition.code == "contact_no" and not f.est_principale
    assert f.designation == "2" and f.points and not f.representations
    vide = ajouter_appareil(session, projet, identifiant="-K5", structure="=A1+S01")
    supprimer_fonction(session, vide.fonctions[0])  # la fonction principale vide d'un appareil sans article
    assert not vide.fonctions
    assert nouvelle_fonction(session, vide, "bobine", nom="bobine").est_principale  # première principale
    assert not nouvelle_fonction(session, vide, "bobine").est_principale  # la deuxième non
    with pytest.raises(ErreurDepot, match="bornier bornes"):
        nouvelle_fonction(session, vide, "borne")
    with pytest.raises(ErreurDepot):
        nouvelle_fonction(session, vide, "inconnue")


# --- E-04-032 : représentation graphique -------------------------------------------------------------------------


def test_representation_graphique(session, projet):
    f = appareil_par_repere(projet, "=A1+S01-F1").fonctions[0]
    assert representation_fonction(f) == "normale" and not fonction_externe(f)
    regler_representation(session, f, "graphique")
    assert representation_fonction(f) == "graphique" and fonction_externe(f)  # évaluée comme une externe
    regler_representation(session, f, "externe")
    assert f.proprietes == {"externe": True}
    regler_representation(session, f, "normale")
    assert representation_fonction(f) == "normale" and not f.proprietes
    with pytest.raises(ErreurDepot):
        regler_representation(session, f, "autre")


def test_graphique_hors_nomenclature(session, projet):
    from tableau.db.nomenclature import calculer

    f1 = appareil_par_repere(projet, "=A1+S01-F1")
    assert "volta:MCB-C10-1P" in calculer(session, projet).totaux()
    for f in f1.fonctions:
        regler_representation(session, f, "graphique")
    assert "volta:MCB-C10-1P" not in calculer(session, projet).totaux()


# --- E-04-113 : sélection d'appareils ----------------------------------------------------------------------------


def test_selection_appareils(session, projet):
    k1 = appareil_par_repere(projet, "=A1+S01-K1")
    r = selection_appareils(session, k1, "fr")
    assert r["actuel"] == "volta:RL-24-1W" and r["besoins"] == {"bobine": 1, "contact_inverseur": 1}
    exactes = [x["article"] for x in r["articles"] if x["correspondance"] == "exacte"]
    assert {"volta:RL-24-1W", "volta:RL-48-1W"} <= set(exactes)
    assert r["articles"][0]["correspondance"] == "exacte"
    # une seule bobine : les relais la couvrent (contact libre en plus)
    vide = ajouter_appareil(session, projet, identifiant="-K5", structure="=A1+S01")
    nouvelle_fonction(session, vide, "bobine")
    r = selection_appareils(session, vide, "fr")
    relais = {x["article"]: x for x in r["articles"]}
    assert relais["volta:RL-24-1W"]["correspondance"] == "couvre" and relais["volta:RL-24-1W"]["en_trop"] == 1
    # pôle : disjoncteur 1P exact avant le 3P qui le couvre
    f1 = appareil_par_repere(projet, "=A1+S01-F1")
    liste = [x["article"] for x in selection_appareils(session, f1)["articles"]]
    assert liste.index("volta:MCB-C10-1P") < liste.index("volta:MCB-C16-3P")
    # sans fonction : rien à comparer
    assert selection_appareils(session, ajouter_appareil(session, projet, identifiant="-K6", structure="=A1+S01"))["articles"] == []


# --- API et annulation, ligne de commande (SQLite et PostgreSQL) -------------------------------------------------


def _appareils(c, projet):
    return {a["repere"]: a for a in c.get(f"/projets/{projet}/schema").json()["appareils"]}


def test_api_echanger_fonction_selection_representation(base):  # noqa: F811
    url, projet = base
    c = _client(url)
    ap = _appareils(c, projet)
    g1, k1 = ap["=A1+S01-G1"], ap["=A1+S01-K1"]
    r = c.post(f"/appareils/{k1['id']}/echanger", json={"avec": g1["id"]}, headers={"X-Tableau-Annulable": "echanger"})
    assert r.status_code == 200 and r.json()["repere"] == "=A1+S01-G1" and r.json()["repere_avec"] == "=A1+S01-K1"
    assert _hist(c, projet)["annuler"]["libelle"]["cle"] == "echanger"
    ap = _appareils(c, projet)
    assert ap["=A1+S01-G1"]["id"] == k1["id"] and ap["=A1+S01-K1"]["id"] == g1["id"]
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert _appareils(c, projet)["=A1+S01-K1"]["id"] == k1["id"]
    assert c.post(f"/appareils/{k1['id']}/echanger", json={}).status_code == 422
    assert c.post(f"/appareils/{k1['id']}/echanger", json={"avec": k1["id"]}).status_code == 422
    # fonction non placée
    r = c.post(f"/appareils/{k1['id']}/fonctions", json={"definition": "contact_no", "designation": "2"})
    assert r.status_code == 200 and r.json()["principale"] is False and r.json()["designation"] == "2"
    f = next(x for x in _appareils(c, projet)["=A1+S01-K1"]["fonctions"] if x["id"] == r.json()["id"])
    assert f["placements"] == [] and f["definition"] == "contact_no"
    assert c.post(f"/appareils/{k1['id']}/fonctions", json={"definition": "borne"}).status_code == 422
    assert c.post(f"/appareils/{k1['id']}/fonctions", json={}).status_code == 422
    # représentation graphique
    r = c.patch(f"/fonctions/{f['id']}/representation", json={"representation": "graphique"})
    assert r.status_code == 200 and r.json()["representation"] == "graphique"
    f = next(x for x in _appareils(c, projet)["=A1+S01-K1"]["fonctions"] if x["id"] == f["id"])
    assert f["graphique"] is True and f["externe"] is False
    assert c.patch(f"/fonctions/{f['id']}/representation", json={"representation": "x"}).status_code == 422
    assert c.patch(f"/fonctions/{f['id']}/representation", json={}).status_code == 422
    # sélection d'appareils (lecture)
    r = c.get(f"/appareils/{g1['id']}/selection").json()
    assert r["actuel"] == "volta:PS-24-5" and r["articles"][0]["correspondance"] == "exacte"
    assert "volta:PS-24-5" in {x["article"] for x in r["articles"]}
    # définitions de fonction du profil
    d = c.get("/profils/demo/definitions").json()
    assert {"code": "contact_no", "type": "contact_no"}.items() <= next(x for x in d if x["code"] == "contact_no").items()
    assert not any(x["code"] == "borne" and x["creable"] for x in d)


def test_cli(base, capsys):  # noqa: F811
    from tableau.cli import main

    url, projet = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "appareil", "echanger", "demo", "P1", "--", "-K1", "-G1"]) == 0
    assert "-K1 ↔ =A1+S01-G1" in capsys.readouterr().out
    assert main([*db, "appareil", "fonction", "demo", "P1", "--designation", "3", "--", "=A1+S01-G1", "contact_no"]) == 0
    assert "fonction contact_no:3 (auxiliaire, non placée)" in capsys.readouterr().out
    assert main([*db, "appareil", "representation", "demo", "P1", "--fonction", "3", "--", "=A1+S01-G1", "graphique"]) == 0
    assert "graphique" in capsys.readouterr().out
    assert main([*db, "appareil", "selection", "demo", "P1", "--", "=A1+S01-K1"]) == 0
    sortie = capsys.readouterr().out
    assert "alimentation_dc×1" in sortie and "volta:PS-24-5" in sortie and "(actuel)" in sortie
    with ouvrir_session_url(url) as s:
        p = s.get(Projet, __import__("uuid").UUID(projet))
        assert appareil_par_repere(p, "=A1+S01-G1").principales[0].articles[0].article.cle == "volta:RL-24-1W"


def ouvrir_session_url(url):
    from tableau.db.base import creer_moteur, fabrique_sessions

    return ouvrir_session(fabrique_sessions(creer_moteur(url)), "test")


# --- éditeur ------------------------------------------------------------------------------------------------------


def test_editeur_actions_du_lot(registre):  # noqa: F811
    a, T = registre["actions"], registre["T"]
    ctx = {k: [e for e in v if isinstance(e, str)] for k, v in registre["contextuels"].items()}
    for id_ in ("echanger_reperes", "nouvelle_fonction", "selection_appareils", "representation_graphique"):
        assert a[id_]["faire"] and a[id_]["ecriture"] is True, id_
    assert a["echanger_reperes"]["raison"] == "r_deux_appareils" and a["representation_graphique"]["coche"]
    assert "echanger_reperes" in ctx["appareils"] and "echanger_reperes" in ctx["selection_multiple"]
    assert {"nouvelle_fonction", "selection_appareils"} <= set(ctx["appareil"])
    assert "selection_appareils" in ctx["placement"] and "representation_graphique" in ctx["fonction"]
    for langue in ("fr", "de", "en"):
        for cle in ("a_echanger_reperes", "reperes_echanges", "r_deux_appareils", "op_echanger", "op_nouvelle_fonction",
                    "a_nouvelle_fonction", "nf_definition", "nf_nom", "nf_designation", "fonction_ajoutee", "graphique_court",
                    "a_selection_appareils", "sa_article", "sa_exacte", "sa_couvre", "sa_groupe", "sa_besoins", "sa_aucun",
                    "sa_actuel", "a_representation_graphique", "prop_graphique", "ci_tout", "ci_aide_recherche"):
            assert T[langue].get(cle) and "ß" not in T[langue][cle], (langue, cle)
    assert T["de"]["a_echanger_reperes"] == "BMK tauschen"


def test_editeur_centre_insertion_glisser_et_recherche():
    js = _js()
    liste = _fonction(js, "afficherCentreInsertion")
    assert "compilerRecherche(" in liste and "li.draggable = true" in liste and 'genre: "insertion"' in liste
    assert 'genre === "tout"' in liste
    depot = _fonction(js, "deposerSurPage")
    assert 'charge.genre === "insertion"' in depot and "poserNouveau(x, y)" in depot
    assert 'value="tout"' in (EDITEUR / "index.html").read_text(encoding="utf-8")


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
def test_recherche_avec_operateurs():
    module = EDITEUR / "recherche_insertion.js"
    cas = [("relais 24", "Relais 24 V (volta:RL-24)", True), ("relais -48", "Relais 48 V", False),
           ("bobine | voyant", "Voyant vert", True), ("bobine voyant", "Voyant vert", False),
           ("RL-*-1W", "volta:RL-24-1W", True), ("RL-2?-1W", "volta:RL-48-1W", False), ('"contact"', "contact NO", True),
           ('"contact"', "contacteur", False), ("bobiné", "Bobine", True), ("", "x", True), ("-", "x", True),
           ('"relais 24" | x', "Relais 24 V", True), ("-relais", "Voyant", True), ("KM*", "-KM1 contacteur", True)]
    script = (f"import {{ compilerRecherche }} from {json.dumps(module.as_uri())};\n"
              f"const cas = {json.dumps([[q, t] for q, t, _ in cas])};\n"
              "console.log(JSON.stringify(cas.map(([q, t]) => compilerRecherche(q)(t))));\n")
    r = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True, timeout=30)
    assert json.loads(r.stdout) == [attendu for _, _, attendu in cas]
