"""Révisions de page, vérifié et validé, message traité pour un seul schéma de vérification, comme EPLAN :
indice propre à chaque page (incrémenté au figeage pour les seules pages modifiées), nuages et cartouche
cohérents, vérification et validation sous droit et verrou, liste des révisions par page, échange XML,
ligne de commande et API."""

from __future__ import annotations

from datetime import date

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.cli import main
from tableau.db.acces import ErreurDroit, creer_utilisateur
from tableau.db.base import ouvrir_session
from tableau.db.controles import controler_projet
from tableau.db.depot import ErreurDepot, profil_par_code
from tableau.db.depot_projets import (
    ajouter_appareil,
    creer_projet,
    figer_revision,
    nouvelle_revision,
    projet_par_code,
    repere_structure,
)
from tableau.db.depot_schemas import ajouter_objet, calculer_schema, creer_page, nom_page
from tableau.db.messages import marquages, messages, non_traites, sans_objet, traiter
from tableau.db.nuages import nuages_du_projet
from tableau.db.revisions_pages import historique, indice_page, valider_revision, verifier_revision
from tableau.db.verrous import ErreurVerrou, prendre
from tableau.exports.contexte import contexte_projet
from tableau.schemas.rendu import rendre_page, valeurs_cartouche

from .conftest import PROFIL_DEMO
from .test_projets import charger_demo

S01 = "=A1+S01"


def _preparer(session, doublon: bool = False):
    """Projet à deux pages (un texte sur chacune) ; `doublon` : un repère en double (erreur `reperage.doublon`)."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet des révisions de page")
    repere_structure(session, p, "=", "A1", {"fr": "Armoire"})
    repere_structure(session, p, "+", "S01", {"fr": "Commande"})
    ajouter_appareil(session, p, "-K1", S01)
    if doublon:
        ajouter_appareil(session, p, "-K1", S01)
    p1 = creer_page(session, p, "1", "Alimentation", S01)
    p2 = creer_page(session, p, "2", "Commande", S01)
    ajouter_objet(session, p1, "texte", 50, 40, "alimentation")
    ajouter_objet(session, p2, "texte", 50, 40, "commande")
    session.flush()
    return p, p1, p2


@pytest.fixture
def scene(session):
    return _preparer(session)


@pytest.fixture
def scene_doublon(session):
    return _preparer(session, doublon=True)


def _figer(session, p, description="édition", evenement="brouillon"):
    r = nouvelle_revision(session, p, description, evenement)
    figer_revision(session, r)
    return r


def _indices(session, p):
    from tableau.db.depot_schemas import pages

    liste = pages(session, p)
    hist = historique(p, liste)
    return {nom_page(x): indice_page(hist[x.id]) for x in liste}


# --- indice de page -------------------------------------------------------------------------------


def test_premiere_revision_donne_un_indice_a_chaque_page(scene, session):
    p, p1, p2 = scene
    r = _figer(session, p, "première", "validation")
    assert sorted((e.nom, e.indice, e.champs) for e in r.pages) == [
        (nom_page(p1), "1.0", ["page"]), (nom_page(p2), "1.0", ["page"])]
    assert _indices(session, p) == {nom_page(p1): "1.0", nom_page(p2): "1.0"}


def test_seules_les_pages_modifiees_changent_d_indice(scene, session):
    p, p1, p2 = scene
    _figer(session, p)                                   # projet 0.1, pages 0.1
    ajouter_objet(session, p1, "texte", 100, 60, "ajout")
    session.flush()
    r2 = _figer(session, p)                              # projet 0.2 : seule la page 1 a changé
    assert [(e.nom, e.indice, e.champs) for e in r2.pages] == [(nom_page(p1), "0.2", ["objets"])]
    _figer(session, p)                                   # projet 0.3 : rien n'a changé
    assert _indices(session, p) == {nom_page(p1): "0.2", nom_page(p2): "0.1"}
    ajouter_objet(session, p2, "texte", 100, 60, "ajout")
    session.flush()
    r4 = _figer(session, p, "suite", "validation")       # projet 1.0 ; la page 2 passe à son 1.0
    assert r4.indice == "1.0" and [(e.nom, e.indice) for e in r4.pages] == [(nom_page(p2), "1.0")]
    assert _indices(session, p) == {nom_page(p1): "0.2", nom_page(p2): "1.0"}


def test_page_ajoutee_apres_coup_commence_son_propre_indice(scene, session):
    p, _p1, _p2 = scene
    _figer(session, p, "première", "validation")
    _figer(session, p, "deuxième", "validation")          # projet 1.1
    p3 = creer_page(session, p, "3", "Mesure", S01)
    session.flush()
    r = _figer(session, p, "troisième", "refonte")        # projet 2.0 ; refonte d'une page jamais validée
    assert r.indice == "2.0" and [(e.nom, e.indice) for e in r.pages] == [(nom_page(p3), "1.0")]


def test_brouillon_sans_indice_publie(scene, session):
    """Un brouillon après une validation n'a pas d'indice publié (règle du standard) : la page modifiée garde
    son indice, sa révision de page porte la base."""
    p, p1, _p2 = scene
    _figer(session, p, "première", "validation")
    ajouter_objet(session, p1, "texte", 100, 60, "ajout")
    session.flush()
    r = _figer(session, p, "en cours")
    e, = r.pages
    assert (e.indice, e.base_indice, e.affichage) == (None, "1.0", "(1.0)")
    assert _indices(session, p)[nom_page(p1)] == "1.0"


# --- nuages et cartouche --------------------------------------------------------------------------------


def test_nuage_porte_l_indice_de_la_page(scene, session):
    """Le nuage montre l'indice que la page recevra, pas celui du projet."""
    p, p1, p2 = scene
    _figer(session, p)                                    # 0.1 partout
    ajouter_objet(session, p1, "texte", 100, 60, "ajout")
    session.flush()
    _figer(session, p)                                    # page 1 : 0.2 ; page 2 : 0.1
    _figer(session, p)                                    # projet 0.3
    nouvelle_revision(session, p, "suite")                # projet 0.4 ouverte
    ajouter_objet(session, p2, "texte", 100, 60, "ajout")
    session.flush()
    n = nuages_du_projet(session, p)
    assert list(n) == [p2.id] and n[p2.id]["indice"] == "0.2"
    sc = calculer_schema(session, p)
    assert valeurs_cartouche(p2, sc)["page.modification"] == "0.2"
    assert 'data-indice="0.2"' in rendre_page(p2, sc)


def test_cartouche_indice_et_signatures_de_la_page(scene, session):
    p, p1, p2 = scene
    r = _figer(session, p, "première", "validation")
    verifier_revision(session, r, p1, "AB", date(2026, 11, 2))
    valider_revision(session, r, p1, "CD", date(2026, 11, 3))
    verifier_revision(session, r, None, "EF", date(2026, 11, 4))
    sc = calculer_schema(session, p)
    v1, v2 = valeurs_cartouche(p1, sc), valeurs_cartouche(p2, sc)
    assert v1["page.revision.indice"] == "1.0" and v1["page.revision.description"] == "première"
    assert v1["page.revision.verifie"] == "AB 2026-11-02" and v1["page.revision.valide"] == "CD 2026-11-03"
    assert v2["page.revision.verifie"] == "" and v2["page.revision.indice"] == "1.0"
    assert v1["revision.verifie"] == "EF 2026-11-04" and v1["revision.valide"] == ""
    svg = rendre_page(p1, sc)
    assert 'data-champ="indice_page"' in svg and "AB 2026-11-02" in svg and "CD 2026-11-03" in svg


# --- vérifié et validé ----------------------------------------------------------------------------------


def test_verifier_puis_valider(scene, session):
    p, p1, _p2 = scene
    brouillon = nouvelle_revision(session, p, "première", "validation")
    with pytest.raises(ErreurDepot, match="figée"):
        verifier_revision(session, brouillon)
    figer_revision(session, brouillon)
    with pytest.raises(ErreurDepot, match="la vérifier avant"):
        valider_revision(session, brouillon)
    verifier_revision(session, brouillon)
    assert brouillon.verifie_par == "test" and brouillon.verifie_le is not None
    with pytest.raises(ErreurDepot, match="déjà vérifiée par test"):
        verifier_revision(session, brouillon)
    valider_revision(session, brouillon, par="XY")
    assert brouillon.valide_par == "XY"
    assert brouillon.visas == {}   # distinct des visas du circuit du standard


def test_page_inchangee_n_a_rien_a_verifier(scene, session):
    p, p1, p2 = scene
    _figer(session, p)
    ajouter_objet(session, p1, "texte", 100, 60, "ajout")
    session.flush()
    r = _figer(session, p)
    verifier_revision(session, r, p1)
    with pytest.raises(ErreurDepot, match="n'a pas changé"):
        verifier_revision(session, r, p2)


def test_revision_de_page_figee(scene, session):
    """L'indice d'une révision de page ne se réécrit pas (figeage) ; sa vérification si."""
    from tableau.db.journal import ErreurEcriture

    p, _p1, _p2 = scene
    r = _figer(session, p)
    e = r.pages[0]
    e.indice = "9.9"
    with pytest.raises(ErreurEcriture, match="figée"):
        session.flush()
    session.rollback()


@pytest.fixture
def base(fabrique):
    """Trois utilisateurs : dr (administrateur), rs (responsable), pj (projeteur)."""
    with ouvrir_session(fabrique, "ancien") as s:
        p, _p1, _p2 = _preparer(s)
        _figer(s, p)
        creer_utilisateur(s, "dr", "David R", "DR", roles=["administrateur"])
        creer_utilisateur(s, "rs", "Rémi S", "RS", roles=["responsable"])
        creer_utilisateur(s, "pj", "Paul J", "PJ", roles=["projeteur"])
        s.commit()
    return fabrique


def _projet(s):
    return projet_par_code(s, profil_par_code(s, "demo"), "P1")


def test_droits_et_verrous(base):
    from tableau.db.depot_schemas import page_par_nom

    with ouvrir_session(base, "pj") as s:
        r = _projet(s).revisions[-1]
        with pytest.raises(ErreurDroit, match="revision.verifier"):
            verifier_revision(s, r)
        s.rollback()
    with ouvrir_session(base, "dr") as s:
        prendre(s, page_par_nom(s, _projet(s), "=A1+S01/2"))
        s.commit()
    with ouvrir_session(base, "rs") as s:
        p = _projet(s)
        r = p.revisions[-1]
        with pytest.raises(ErreurVerrou, match="verrouillée par dr"):
            verifier_revision(s, r, page_par_nom(s, p, "=A1+S01/2"))
        s.rollback()
    with ouvrir_session(base, "rs") as s:
        p = _projet(s)
        r = p.revisions[-1]
        verifier_revision(s, r, page_par_nom(s, p, "=A1+S01/1"))
        verifier_revision(s, r)
        valider_revision(s, r)
        s.commit()
        assert (r.verifie_par, r.valide_par) == ("RS", "RS")   # initiales de l'utilisateur


# --- liste des révisions par page (rapport) et échange XML ------------------------------------------------


def test_source_projet_revisions_pages(scene, session):
    p, p1, p2 = scene
    r = _figer(session, p, "première", "validation")
    verifier_revision(session, r, p1, "AB", date(2026, 11, 2))
    ajouter_objet(session, p2, "texte", 100, 60, "ajout")
    session.flush()
    _figer(session, p, "deuxième", "validation")
    ctx = contexte_projet(session, p)
    lignes = [(l["page"], l["affichage"], l["revision"], l["verifie"]) for l in ctx["revisions_pages"]]
    assert lignes == [(nom_page(p1), "1.0", "1.0", "AB 2026-11-02"), (nom_page(p2), "1.0", "1.0", ""),
                      (nom_page(p2), "1.1", "1.1", "")]
    assert [x["indice"] for x in ctx["pages"]] == ["1.0", "1.1"]
    assert ctx["revisions"][0]["nb_pages"] == 2 and ctx["revisions"][1]["pages"] == nom_page(p2)


def test_rapport_revisions_pages(scene, session):
    from tableau.db.depot_rapports import ajouter_rapport, generer

    p, _p1, _p2 = scene
    _figer(session, p, "première", "validation")
    page, = generer(session, ajouter_rapport(session, p, "revisions-pages", "900", structure="=A1&RAP"))
    assert [l[:3] for l in page.contenu["lignes"]] == [["=A1+S01/1", "1.0", "1.0"], ["=A1+S01/2", "1.0", "1.0"]]


def test_echange_xml_des_revisions_de_page(scene_doublon, session):
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    p, p1, _p2 = scene_doublon
    traiter(session, p, next(c for c in controler_projet(session, p) if c.regle == "reperage.doublon"), portee="schema")
    r = _figer(session, p, "première", "validation")
    verifier_revision(session, r, p1, "AB", date(2026, 11, 2))
    verifier_revision(session, r, None, "CD", date(2026, 11, 3))
    xml = exporter_xml(session, p, revisions=True)
    assert b'verifie-par="CD"' in xml and b"<revision-page" in xml and b'schema="complet"' in xml
    importer_xml(session, xml, "P2")
    q = projet_par_code(session, profil_par_code(session, "demo"), "P2")
    rq = q.revisions[0]
    assert (rq.verifie_par, rq.verifie_le) == ("CD", date(2026, 11, 3))
    assert sorted((e.nom, e.indice, e.verifie_par) for e in rq.pages) == [("=A1+S01/1", "1.0", "AB"), ("=A1+S01/2", "1.0", None)]
    assert all(e.page_id is not None for e in rq.pages)
    assert [m.schema for m in marquages(session, q)] == ["complet"]
    assert exporter_xml(session, q, revisions=True) == xml.replace(b'code="P1"', b'code="P2"')


# --- message traité pour un seul schéma de vérification -----------------------------------------------------


def _doublon(session, p):
    return next(c for c in controler_projet(session, p) if c.regle == "reperage.doublon")


def test_message_traite_pour_ce_schema_seulement(scene_doublon, session):
    p, _p1, _p2 = scene_doublon
    m = traiter(session, p, _doublon(session, p), "accepté à l'étude", portee="schema")
    assert (m.schema, m.portee) == ("complet", "schema")
    assert not [c for c in non_traites(session, p, controler_projet(session, p)) if c.regle == "reperage.doublon"]
    p.schema_controle = "etude"
    session.flush()
    constats = controler_projet(session, p)
    assert [c for c in non_traites(session, p, constats) if c.regle == "reperage.doublon"]  # compte de nouveau
    assert sans_objet(session, p, constats) == []          # n'est pas sans objet pour autant
    assert [x.traite for x in messages(session, p, constats, "complet") if x.constat.regle == "reperage.doublon"] == [True]
    traiter(session, p, _doublon(session, p))               # pour tous les schémas : vaut partout
    assert not [c for c in non_traites(session, p, controler_projet(session, p)) if c.regle == "reperage.doublon"]
    assert sorted(x.schema for x in marquages(session, p)) == ["", "complet"]


def test_portee_schema_sans_schema_refusee(scene_doublon, session, monkeypatch):
    from tableau.standard.moteur import Controles

    p, _p1, _p2 = scene_doublon
    monkeypatch.setattr("tableau.db.controles.controles_du_projet", lambda projet, schema=None: (Controles(), []))
    with pytest.raises(ErreurDepot, match="aucun schéma"):
        traiter(session, p, _doublon(session, p), portee="schema")
    with pytest.raises(ErreurDepot, match="portée"):
        traiter(session, p, _doublon(session, p), portee="autre")


# --- ligne de commande et API --------------------------------------------------------------------------------


@pytest.fixture
def base_cli(tmp_path):
    url = f"sqlite:///{tmp_path / 'revpages.db'}"
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "structure", "ajouter", "demo", "P1", "=A1+S01"]) == 0
    for n in ("1", "2"):
        assert main([*db, "page", "ajouter", "demo", "P1", n, "--structure", "=A1+S01"]) == 0
    return url, db


def test_cli(base_cli, capsys):
    _url, db = base_cli
    assert main([*db, "revision", "creer", "demo", "P1", "Première", "--evenement", "validation"]) == 0
    assert main([*db, "revision", "figer", "demo", "P1"]) == 0
    assert "2 page(s) révisée(s) : =A1+S01/1 1.0, =A1+S01/2 1.0" in capsys.readouterr().out
    assert main([*db, "page", "dessin", "demo", "P1", "=A1+S01/2", "texte", "50", "40", "--texte", "ajout"]) == 0
    assert main([*db, "revision", "creer", "demo", "P1", "Deuxième", "--evenement", "validation"]) == 0
    capsys.readouterr()
    assert main([*db, "revision", "pages", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "=A1+S01/1  indice 1.0\n" in sortie and "=A1+S01/2  indice 1.0  (modifiée : 1.1)" in sortie
    assert main([*db, "revision", "figer", "demo", "P1"]) == 0
    assert "1 page(s) révisée(s) : =A1+S01/2 1.1" in capsys.readouterr().out
    assert main([*db, "revision", "valider", "demo", "P1"]) == 1
    assert "la vérifier avant" in capsys.readouterr().err
    assert main([*db, "revision", "verifier", "demo", "P1", "--page", "=A1+S01/2", "--initiales", "AB"]) == 0
    assert "page =A1+S01/2 (1.1) vérifiée : AB" in capsys.readouterr().out
    assert main([*db, "revision", "verifier", "demo", "P1", "--page", "=A1+S01/1"]) == 1
    assert "n'a pas changé" in capsys.readouterr().err
    assert main([*db, "revision", "verifier", "demo", "P1"]) == 0
    assert main([*db, "revision", "valider", "demo", "P1", "--indice", "1.1"]) == 0
    capsys.readouterr()
    assert main([*db, "revision", "montrer", "demo", "P1", "--indice", "1.1"]) == 0
    sortie = capsys.readouterr().out
    assert "vérifiée DR" in sortie and "validée DR" in sortie and "page =A1+S01/2 1.1 : objets" in sortie


def test_cli_message_portee(base_cli, capsys):
    _url, db = base_cli
    for _ in range(2):
        assert main([*db, "appareil", "ajouter", "demo", "P1", "--identifiant=-K1", "--structure", "=A1+S01"]) == 0
    capsys.readouterr()
    assert main([*db, "message", "traiter", "demo", "P1", "--portee", "schema", "--", "reperage.doublon", "=A1+S01-K1"]) == 0
    assert "schéma complet seulement" in capsys.readouterr().out
    assert main([*db, "projet", "controler", "demo", "P1", "--schema", "etude"]) == 1   # l'erreur compte sous « etude »


def test_api(fabrique, url_base):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        p, p1, p2 = _preparer(s, doublon=True)
        traiter(s, p, next(c for c in controler_projet(s, p) if c.regle == "reperage.doublon"), portee="schema")
        _figer(s, p, "première", "validation")
        nouvelle_revision(s, p, "deuxième", "validation")
        ajouter_objet(s, p2, "texte", 100, 60, "ajout")
        s.commit()
        projet, page1, page2 = str(p.id), str(p1.id), str(p2.id)

    c = TestClient(creer_app(url, acteur="api", ecriture=True))
    n = c.get(f"/projets/{projet}/schema").json()["nuages"]
    assert n["pages"][0]["page"] == page2 and n["pages"][0]["indice"] == "1.1"
    assert n["indices_pages"][page1]["indice"] == "1.0"
    assert c.get(f"/pages/{page2}/revisions").json()["en_cours"] == "1.1"
    revs = c.get(f"/projets/{projet}/revisions").json()
    r1 = revs[0]
    assert [x["page"] for x in r1["pages"]] == ["=A1+S01/1", "=A1+S01/2"] and r1["verifie_par"] is None
    assert c.post(f"/revisions/{r1['id']}/valider", json={}).status_code == 422
    # Au nom d'un autre ou antidaté : refusé (revue 21/11 b) ; on signe en son nom, du jour.
    assert c.post(f"/revisions/{r1['id']}/verifier", json={"page": page1, "par": "AB"}).status_code == 422
    assert c.post(f"/revisions/{r1['id']}/verifier", json={"page": page1, "le": "2026-11-02"}).status_code == 422
    v = c.post(f"/revisions/{r1['id']}/verifier", json={"page": page1, "par": "api"}).json()
    assert next(x for x in v["pages"] if x["page"] == "=A1+S01/1")["verifie_par"] == "api"
    from tableau.db.base import maintenant

    jour = maintenant().date().isoformat()
    v = c.post(f"/revisions/{r1['id']}/verifier", json={}).json()
    assert v["verifie_par"] == "api"
    assert c.post(f"/revisions/{r1['id']}/valider", json={}).json()["valide_par"] == "api"
    assert c.post(f"/revisions/{revs[1]['id']}/verifier", json={}).status_code == 422   # brouillon
    h = c.get(f"/pages/{page1}/revisions").json()
    assert h["indice"] == "1.0" and h["historique"][0]["verifie_le"] == jour
    assert f"api {jour}" in c.get(f"/pages/{page1}.svg").text

    d = next(x for x in c.get("/profils/demo/projets/P1/controles").json() if x["regle"] == "reperage.doublon")
    m = c.post(f"/projets/{projet}/messages", json={"regle": d["regle"], "objet": d["objet"], "message": d["message"],
                                                    "portee": "schema"}).json()
    assert (m["portee"], m["schema"]) == ("schema", "complet")
    assert c.post(f"/projets/{projet}/schema-controle", json={"schema": "etude"}).status_code == 200
    d = next(x for x in c.get("/profils/demo/projets/P1/controles").json() if x["regle"] == "reperage.doublon")
    assert d["traite"] is False
    m, = c.get(f"/projets/{projet}/messages").json()
    assert m["vaut"] is False and m["sans_objet"] is False
