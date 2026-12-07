"""Gestion des messages : constats marqués traités, avec commentaire, comme EPLAN."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.cli import main
from tableau.constats import Gravite
from tableau.db.acces import ErreurDroit, creer_utilisateur
from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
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
from tableau.db.messages import (
    MessageTraite,
    cle,
    designer,
    marquages,
    messages,
    nettoyer,
    non_traites,
    rouvrir,
    sans_objet,
    traiter,
    un_seul,
)
from tableau.db.modeles import Journal
from tableau.db.verrous import ErreurVerrou, prendre

from .test_projets import charger_demo

S01 = "=A1+S01"


def _preparer(session):
    """Projet avec un repère en double : l'erreur `reperage.doublon` sur =A1+S01-K1."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet des messages")
    repere_structure(session, p, "=", "A1", {"fr": "Armoire"})
    repere_structure(session, p, "+", "S01", {"fr": "Commande"})
    ajouter_appareil(session, p, "-K1", S01)
    ajouter_appareil(session, p, "-K1", S01)
    session.flush()
    return p


def _projet(session):
    return projet_par_code(session, profil_par_code(session, "demo"), "P1")


def _doublon(session, p):
    return next(c for c in controler_projet(session, p) if c.regle == "reperage.doublon")


@pytest.fixture
def projet(session):
    return _preparer(session)


def test_marquage_persiste_et_reste_traite(fabrique):
    with ouvrir_session(fabrique, "dr") as s:
        p = _preparer(s)
        c = _doublon(s, p)
        assert c.gravite is Gravite.ERREUR and c.objet == "=A1+S01-K1"
        m = traiter(s, p, c, "  doublon voulu  ")
        assert m.commentaire == "doublon voulu" and m.modifie_par == "dr" and m.gravite == "erreur"
        s.commit()
    with ouvrir_session(fabrique, "autre") as s:
        p = _projet(s)
        constats = controler_projet(s, p)
        msg = next(x for x in messages(s, p, constats) if x.constat.regle == "reperage.doublon")
        assert msg.traite and not msg.bloquant and msg.marquage.commentaire == "doublon voulu"
        assert "traité par dr" in str(msg) and "doublon voulu" in str(msg)
        assert cle(msg.constat) not in {cle(x) for x in non_traites(s, p, constats)}
        assert sans_objet(s, p, constats) == []
        # traiter à nouveau : même marquage, commentaire mis à jour, pas de doublon
        traiter(s, p, msg.constat, "revu")
        assert [x.commentaire for x in marquages(s, p)] == ["revu"]
        s.commit()
        assert s.query(Journal).filter(Journal.entite == "message_traite").count() == 2  # création, modification


def test_constat_qui_change_n_est_plus_traite(session, projet):
    traiter(session, projet, _doublon(session, projet))
    ajouter_appareil(session, projet, "-K1", S01)  # trois fois : le message change
    session.flush()
    c = _doublon(session, projet)
    assert "3 fois" in c.message
    assert c in non_traites(session, projet, controler_projet(session, projet))
    perimes = sans_objet(session, projet, controler_projet(session, projet))
    assert [m.message for m in perimes] == ["repère présent 2 fois"]


def test_sans_objet_puis_nettoyer(session, projet):
    traiter(session, projet, _doublon(session, projet), "en attente")
    k1 = [a for a in projet.appareils if a.repere == "=A1+S01-K1"]
    k1[1].identifiant = "-K2"
    session.flush()
    constats = controler_projet(session, projet)
    assert not any(c.regle == "reperage.doublon" for c in constats)
    perimes = sans_objet(session, projet, constats)
    assert len(perimes) == 1 and perimes[0].commentaire == "en attente"
    assert [m.regle for m in nettoyer(session, projet, constats)] == ["reperage.doublon"]
    assert marquages(session, projet) == [] and nettoyer(session, projet, constats) == []


def test_un_message_traite_ne_bloque_plus_la_validation(session, projet):
    r = nouvelle_revision(session, projet, "validation", "validation")
    with pytest.raises(ErreurDepot, match="validation refusée"):
        figer_revision(session, r)
    m = traiter(session, projet, _doublon(session, projet), "accepté par le client")
    constats = figer_revision(session, r)
    assert any(c.regle == "reperage.doublon" for c in constats)  # toujours renvoyé, mais non bloquant
    assert r.statut.value == "figee"
    # rouvert : il bloque de nouveau
    rouvrir(session, m)
    r2 = nouvelle_revision(session, projet, "validation 2", "validation")
    with pytest.raises(ErreurDepot, match="validation refusée"):
        figer_revision(session, r2)


def test_designer_un_message(session, projet):
    constats = controler_projet(session, projet)
    assert un_seul(designer(constats, "reperage.doublon", "=A1+S01-K1"), "constat").message == "repère présent 2 fois"
    assert un_seul(designer(constats, "reperage.doublon", message="2 fois"), "constat").objet == "=A1+S01-K1"
    with pytest.raises(ErreurDepot, match="aucun constat"):
        un_seul(designer(constats, "reperage.doublon", "=A1+S01-K9"), "constat")
    plusieurs = designer(constats, "appareil.article")
    if len(plusieurs) > 1:
        with pytest.raises(ErreurDepot, match="préciser"):
            un_seul(plusieurs, "constat")


@pytest.fixture
def base(fabrique):
    with ouvrir_session(fabrique, "ancien") as s:
        _preparer(s)
        creer_utilisateur(s, "dr", "David R", "DR", roles=["administrateur"])
        creer_utilisateur(s, "pj", "Paul J", "PJ", roles=["projeteur"])
        creer_utilisateur(s, "lc", "Luc C", "LC", roles=["lecteur"])
        s.commit()
    return fabrique


def test_droits_et_verrous(base):
    with ouvrir_session(base, "lc") as s:
        p = _projet(s)
        with pytest.raises(ErreurDroit, match="projet.ecrire"):
            traiter(s, p, _doublon(s, p))
        s.rollback()
    with ouvrir_session(base, "dr") as s:
        prendre(s, _projet(s))
        s.commit()
    with ouvrir_session(base, "pj") as s:
        p = _projet(s)
        with pytest.raises(ErreurVerrou, match="verrouillé par dr"):
            traiter(s, p, _doublon(s, p))
        s.rollback()
    with ouvrir_session(base, "dr") as s:
        p = _projet(s)
        m = traiter(s, p, _doublon(s, p))
        s.commit()
        mid = m.id
    with ouvrir_session(base, "pj") as s:
        m = s.get(MessageTraite, mid)
        with pytest.raises(ErreurVerrou):
            rouvrir(s, m)
        s.rollback()
    with ouvrir_session(base, "lc") as s:
        with pytest.raises(ErreurDroit):
            rouvrir(s, s.get(MessageTraite, mid))
        s.rollback()


# --- ligne de commande -------------------------------------------------------------------


@pytest.fixture
def base_messages(fabrique, url_base):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    f = fabrique
    with ouvrir_session(f, "ancien") as s:
        p = _preparer(s)
        s.commit()
        ident = str(p.id)
    return url, ident


def test_cli(base_messages, capsys):
    url, _ = base_messages
    db = ["--db", url]
    assert main([*db, "projet", "controler", "demo", "P1"]) == 1
    capsys.readouterr()
    assert main([*db, "message", "lister", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "reperage.doublon [=A1+S01-K1]" in sortie and "1. " in sortie
    assert main([*db, "--acteur", "dr", "message", "traiter", "demo", "P1", "reperage.doublon", "=A1+S01-K9"]) == 1
    assert "aucun constat" in capsys.readouterr().err
    assert main([*db, "--acteur", "dr", "message", "traiter", "demo", "P1", "--commentaire", "voulu",
                 "--", "reperage.doublon", "=A1+S01-K1"]) == 0
    assert "traité" in capsys.readouterr().out
    assert main([*db, "projet", "controler", "demo", "P1"]) == 0  # l'erreur traitée ne compte plus
    sortie = capsys.readouterr().out
    assert "[traité par dr" in sortie and "voulu" in sortie and "dont 1 traité(s)" in sortie
    assert main([*db, "projet", "controler", "demo", "P1", "--masquer-traites"]) == 0
    assert "reperage.doublon" not in capsys.readouterr().out
    assert main([*db, "--acteur", "dr", "message", "rouvrir", "demo", "P1", "reperage.doublon"]) == 0
    capsys.readouterr()
    assert main([*db, "projet", "controler", "demo", "P1"]) == 1
    capsys.readouterr()
    # par numéro, puis le constat disparaît : sans objet, nettoyé
    assert main([*db, "message", "lister", "demo", "P1"]) == 0
    ligne = next(x for x in capsys.readouterr().out.splitlines() if "reperage.doublon" in x)
    numero = ligne.split(".")[0].strip()
    assert main([*db, "--acteur", "dr", "message", "traiter", "demo", "P1", "--numero", numero]) == 0
    capsys.readouterr()
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "dr") as s:
        p = _projet(s)
        [a for a in p.appareils if a.repere == "=A1+S01-K1"][1].identifiant = "-K2"
        s.commit()
    assert main([*db, "message", "lister", "demo", "P1", "--sans-objet"]) == 0
    sortie = capsys.readouterr().out
    assert "1 marquage(s) sans objet" in sortie and "reperage.doublon" in sortie
    assert main([*db, "--acteur", "dr", "message", "nettoyer", "demo", "P1"]) == 0
    assert "1 marquage(s) sans objet effacé(s)" in capsys.readouterr().out
    assert main([*db, "message", "lister", "demo", "P1", "--sans-objet"]) == 0
    assert "0 marquage(s)" in capsys.readouterr().out


# --- API -----------------------------------------------------------------------------------


def test_api(base_messages):
    url, projet = base_messages
    lecture = TestClient(creer_app(url))
    c = TestClient(creer_app(url, acteur="dr", ecriture=True))
    constats = lecture.get("/profils/demo/projets/P1/controles").json()
    d = next(x for x in constats if x["regle"] == "reperage.doublon")
    assert d["traite"] is False and d["numero"] >= 1
    assert lecture.post(f"/projets/{projet}/messages", json=d).status_code == 403  # lecture seule
    r = c.post(f"/projets/{projet}/messages", json={**d, "commentaire": "voulu"})
    assert r.status_code == 200 and r.json()["par"] == "dr"
    mid = r.json()["id"]
    assert c.post(f"/projets/{projet}/messages", json={**d, "message": "autre"}).status_code == 404
    d = next(x for x in lecture.get("/profils/demo/projets/P1/controles").json() if x["regle"] == "reperage.doublon")
    assert d["traite"] and d["commentaire"] == "voulu" and d["traite_par"] == "dr" and d["marquage"] == mid
    masques = lecture.get("/profils/demo/projets/P1/controles?masquer_traites=true").json()
    assert not any(x["regle"] == "reperage.doublon" for x in masques)
    schema = lecture.get(f"/projets/{projet}/schema").json()
    assert all("traite" in x for x in schema["constats"])
    assert [m["sans_objet"] for m in lecture.get(f"/projets/{projet}/messages").json()] == [False]
    assert lecture.get("/profils/demo/projets/P1/messages/sans-objet").json() == []
    assert c.delete(f"/messages/{mid}").json()["id"] == mid
    assert lecture.get(f"/projets/{projet}/messages").json() == []
    # sans objet, puis nettoyage
    c.post(f"/projets/{projet}/messages", json=d)
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "dr") as s:
        p = _projet(s)
        [a for a in p.appareils if a.repere == "=A1+S01-K1"][1].identifiant = "-K2"
        s.commit()
    assert [m["regle"] for m in lecture.get("/profils/demo/projets/P1/messages/sans-objet").json()] == ["reperage.doublon"]
    assert len(lecture.get(f"/projets/{projet}/messages?sans_objet=true").json()) == 1
    assert len(c.delete(f"/projets/{projet}/messages/sans-objet").json()["effaces"]) == 1
    assert lecture.get(f"/projets/{projet}/messages").json() == []
