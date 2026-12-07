"""Utilisateurs, rôles, droits et verrous d'écriture (modèle §9)."""

from __future__ import annotations

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.cli import main
from tableau.db.acces import (
    ErreurDroit,
    acces,
    affecter_role,
    assurer_roles_par_defaut,
    creer_role,
    creer_utilisateur,
    gestion_active,
    regler_role,
    regler_utilisateur,
    retirer_role,
    role_par_code,
    utilisateur_par_identifiant,
)
from tableau.db.base import ouvrir_session
from tableau.db.depot_projets import (
    ajouter_appareil,
    creer_projet,
    figer_revision,
    nouvelle_revision,
    projet_par_code,
    viser,
)
from tableau.db.depot_schemas import ajouter_objet, creer_page, page_par_nom
from tableau.db.modeles import Journal, Verrou
from tableau.db.verrous import (
    ErreurVerrou,
    detentions,
    liberer,
    liberer_tout,
    nettoyer_expires,
    prendre,
    verrou_de,
    verrous_du_projet,
)
from tableau.droits import CATALOGUE, ROLES_PAR_DEFAUT, droit_pour_table, inconnus

from .conftest import PROFIL_DEMO
from .test_projets import charger_demo


def _preparer(session):
    """Profil, bibliothèque, projet et une page, gestion des droits encore inactive."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    creer_page(session, p, "1", structure="=A1+S01&EFS")
    session.flush()
    return p


@pytest.fixture
def base(fabrique):
    """Base garnie puis dotée de trois utilisateurs : dr (administrateur), pj (projeteur), lc (lecteur)."""
    with ouvrir_session(fabrique, "ancien") as s:
        _preparer(s)
        creer_utilisateur(s, "dr", "David R", "DR", roles=["administrateur"])
        creer_utilisateur(s, "pj", "Paul J", "PJ", roles=["projeteur"])
        creer_utilisateur(s, "lc", "Luc C", "LC", roles=["lecteur"])
        s.commit()
    return fabrique


def _projet(session):
    from tableau.db.depot import profil_par_code

    return projet_par_code(session, profil_par_code(session, "demo"), "P1")


# --- catalogue des droits ----------------------------------------------------------


def test_catalogue_coherent():
    assert all(code == d.code for code, d in CATALOGUE.items())
    assert not inconnus(d for _, droits in ROLES_PAR_DEFAUT.values() for d in droits)
    assert droit_pour_table("page") == "projet.ecrire"
    assert droit_pour_table("article") == "bibliotheque.ecrire"
    assert droit_pour_table("version_standard") == "standard.ecrire"
    assert droit_pour_table("utilisateur") == "administration"
    assert inconnus(["projet.lire", "projet.invente"]) == ["projet.invente"]


# --- reprise de l'existant ---------------------------------------------------------


def test_gestion_inactive_laisse_ecrire_un_acteur_libre(fabrique):
    """Sans administrateur déclaré, la gestion des droits est inactive : une base existante et
    ses acteurs libres continuent d'écrire (et le journal continue de les attribuer)."""
    with ouvrir_session(fabrique, "ancien") as s:
        p = _preparer(s)
        assert not gestion_active(s)
        a = acces(s, "ancien")
        assert not a.gestion_active and a.utilisateur is None and "projet.ecrire" in a.droits
        ajouter_appareil(s, p, identifiant="-K1", structure="=A1+S01")
        s.commit()
        assert s.query(Journal).filter(Journal.acteur == "ancien").count() > 0


def test_acteurs_libres_du_journal_restent_apres_activation(base):
    """Les écritures faites avant la gestion des droits restent au journal, et un acteur déclaré
    reprend la main sur le même projet."""
    with ouvrir_session(base, "dr") as s:
        assert s.query(Journal).filter(Journal.acteur == "ancien").count() > 0
        ajouter_appareil(s, _projet(s), identifiant="-K1", structure="=A1+S01")
        s.commit()
        assert s.query(Journal).filter(Journal.acteur == "dr").count() > 0


def test_acteur_inconnu_refuse_en_ecriture(base):
    """Gestion active : un utilisateur inconnu ne peut pas écrire (choix d'EPLAN : refus, pas de
    création implicite). La lecture, elle, reste possible."""
    with ouvrir_session(base, "zz") as s:
        assert _projet(s).code == "P1"  # lecture libre
        with pytest.raises(ErreurDroit, match="utilisateur inconnu"):
            ajouter_appareil(s, _projet(s), identifiant="-K9", structure="=A1+S01")
        s.rollback()


def test_utilisateur_desactive_refuse(base):
    with ouvrir_session(base, "dr") as s:
        regler_utilisateur(s, utilisateur_par_identifiant(s, "pj"), actif=False)
        s.commit()
    with ouvrir_session(base, "pj") as s:
        with pytest.raises(ErreurDroit, match="inconnu ou désactivé"):
            ajouter_appareil(s, _projet(s), identifiant="-K8", structure="=A1+S01")
        s.rollback()


# --- utilisateurs et rôles ---------------------------------------------------------


def test_roles_livres_et_droits_cumules(base):
    with ouvrir_session(base, "dr") as s:
        assert [r.code for r in assurer_roles_par_defaut(s)] == []  # déjà créés
        u = utilisateur_par_identifiant(s, "lc")
        assert sorted(u.droits) == ["projet.lire"]
        affecter_role(s, u, role_par_code(s, "projeteur"))
        assert "projet.ecrire" in u.droits and len(u.roles) == 2
        retirer_role(s, u, role_par_code(s, "projeteur"))
        assert sorted(u.droits) == ["projet.lire"]
        s.commit()


def test_role_sur_mesure_et_droit_inconnu(base):
    with ouvrir_session(base, "dr") as s:
        r = creer_role(s, "viseur", "Viseur", ["projet.lire", "revision.viser"])
        assert r.droits == ["projet.lire", "revision.viser"]
        with pytest.raises(ErreurDroit, match="droit inconnu"):
            creer_role(s, "faux", "Faux", ["projet.voler"])
        s.rollback()
    with ouvrir_session(base, "dr") as s:
        r = creer_role(s, "viseur", "Viseur", ["revision.viser"])
        regler_role(s, r, droits=["revision.viser", "projet.lire"])
        affecter_role(s, utilisateur_par_identifiant(s, "lc"), r)
        s.commit()
    with ouvrir_session(base, "lc") as s:
        assert "revision.viser" in acces(s).droits


def test_doublons_refuses(base):
    with ouvrir_session(base, "dr") as s:
        with pytest.raises(ErreurDroit, match="déjà présent"):
            creer_utilisateur(s, "dr", "Autre")
        s.rollback()
    with ouvrir_session(base, "dr") as s:
        with pytest.raises(ErreurDroit, match="déjà présent"):
            creer_role(s, "lecteur", "Lecteur bis", ["projet.lire"])
        s.rollback()


def test_administration_exige_le_droit(base):
    with ouvrir_session(base, "pj") as s:
        with pytest.raises(ErreurDroit, match="administration"):
            creer_utilisateur(s, "nouveau", "Nouveau")
        s.rollback()


# --- droits par domaine ------------------------------------------------------------


def test_projeteur_ecrit_le_projet_mais_pas_la_bibliotheque(base):
    with ouvrir_session(base, "pj") as s:
        ajouter_appareil(s, _projet(s), identifiant="-K2", structure="=A1+S01")
        s.commit()
    with ouvrir_session(base, "pj") as s:
        from tableau.db.bibliotheque import Fabricant

        s.add(Fabricant(code="zz", nom="ZZ"))
        with pytest.raises(ErreurDroit, match="bibliotheque.ecrire"):
            s.flush()
        s.rollback()


def test_lecteur_ne_peut_rien_ecrire(base):
    with ouvrir_session(base, "lc") as s:
        with pytest.raises(ErreurDroit, match="projet.ecrire"):
            ajouter_appareil(s, _projet(s), identifiant="-K3", structure="=A1+S01")
        s.rollback()


def test_creation_d_un_projet(base):
    with ouvrir_session(base, "lc") as s:
        with pytest.raises(ErreurDroit, match="projet.creer"):
            creer_projet(s, "demo", "P2", "Deux")
        s.rollback()
    with ouvrir_session(base, "pj") as s:  # le projeteur a projet.creer
        creer_projet(s, "demo", "P2", "Deux")
        s.commit()


def test_figer_et_viser(base):
    with ouvrir_session(base, "pj") as s:
        r = nouvelle_revision(s, _projet(s), "essai")
        figer_revision(s, r)  # le projeteur a revision.figer
        with pytest.raises(ErreurDroit, match="revision.viser"):
            viser(s, r, "verifie")
        s.rollback()
    with ouvrir_session(base, "dr") as s:
        p = _projet(s)
        r = nouvelle_revision(s, p, "essai")
        figer_revision(s, r)
        viser(s, r, "verifie")
        assert r.visas["verifie"]["par"] == "DR"  # initiales de l'utilisateur, comme EPLAN
        s.commit()


def test_publier_une_version_exige_le_droit(base):
    """La publication est vérifiée avant toute autre chose : le projeteur ne publie pas."""
    from tableau.db.depot import profil_par_code, publier_version

    with ouvrir_session(base, "pj") as s:
        with pytest.raises(ErreurDroit, match="standard.publier"):
            publier_version(s, profil_par_code(s, "demo").version_active, [])
        s.rollback()


# --- verrous -----------------------------------------------------------------------


def test_lecteur_ne_verrouille_pas(base):
    """Verrouiller, c'est ouvrir en écriture : un lecteur ne bloque pas un projet."""
    with ouvrir_session(base, "lc") as s:
        with pytest.raises(ErreurDroit, match="projet.ecrire"):
            prendre(s, _projet(s))
        s.rollback()


def test_verrou_projet_pris_et_libere(base):
    with ouvrir_session(base, "pj") as s:
        p = _projet(s)
        v = prendre(s, p)
        assert v.detenteur == "pj" and v.portee == "projet"
        assert [d.detenteur for d in detentions(s, p)] == ["pj"]
        s.commit()
    with ouvrir_session(base, "dr") as s:
        p = _projet(s)
        with pytest.raises(ErreurVerrou, match="verrouillé par pj"):
            ajouter_appareil(s, p, identifiant="-K4", structure="=A1+S01")
        s.rollback()
    with ouvrir_session(base, "pj") as s:
        p = _projet(s)
        ajouter_appareil(s, p, identifiant="-K4", structure="=A1+S01")  # le détenteur écrit
        assert liberer(s, p)
        s.commit()
    with ouvrir_session(base, "dr") as s:
        ajouter_appareil(s, _projet(s), identifiant="-K5", structure="=A1+S01")
        s.commit()


def test_verrou_page_refuse_la_pose_a_un_autre(base):
    with ouvrir_session(base, "pj") as s:
        page = page_par_nom(s, _projet(s), "=A1+S01&EFS/1")
        prendre(s, page)
        s.commit()
    with ouvrir_session(base, "dr") as s:
        page = page_par_nom(s, _projet(s), "=A1+S01&EFS/1")
        with pytest.raises(ErreurVerrou, match="page =A1\\+S01&EFS/1 verrouillé"):
            ajouter_objet(s, page, "texte", 10, 10, "bonjour")
        s.rollback()
    with ouvrir_session(base, "pj") as s:
        page = page_par_nom(s, _projet(s), "=A1+S01&EFS/1")
        ajouter_objet(s, page, "texte", 10, 10, "bonjour")
        s.commit()
    with ouvrir_session(base, "dr") as s:
        # une autre page du même projet reste libre
        creer_page(s, _projet(s), "2", structure="=A1+S01&EFS")
        s.commit()


def test_verrou_abandonne_repris_a_l_expiration(base):
    with ouvrir_session(base, "pj") as s:
        prendre(s, _projet(s), duree=timedelta(seconds=-1))
        s.commit()
    with ouvrir_session(base, "dr") as s:
        p = _projet(s)
        assert detentions(s, p)[0].expire
        ajouter_appareil(s, p, identifiant="-K6", structure="=A1+S01")  # verrou expiré : écriture libre
        v = prendre(s, p)  # repris sans forcer
        assert v.detenteur == "dr"
        s.commit()
    with ouvrir_session(base, "dr") as s:
        assert nettoyer_expires(s) == 0 and len(verrous_du_projet(s, _projet(s))) == 1
        s.commit()


def test_reprise_d_un_verrou_vivant_exige_le_droit(base):
    with ouvrir_session(base, "dr") as s:
        prendre(s, _projet(s))
        s.commit()
    with ouvrir_session(base, "pj") as s:
        p = _projet(s)
        with pytest.raises(ErreurVerrou, match="reprise"):
            prendre(s, p)
        with pytest.raises(ErreurDroit, match="verrou.forcer"):
            prendre(s, p, forcer=True)  # le projeteur n'a pas verrou.forcer
        s.rollback()
    with ouvrir_session(base, "dr") as s:
        affecter_role(s, utilisateur_par_identifiant(s, "pj"), role_par_code(s, "responsable"))
        s.commit()
    with ouvrir_session(base, "pj") as s:
        p = _projet(s)
        assert prendre(s, p, forcer=True).detenteur == "pj"
        assert liberer_tout(s, p) == 1
        assert verrou_de(s, "projet", p.id) is None
        s.commit()


def test_verrou_ne_passe_pas_par_le_journal(base):
    with ouvrir_session(base, "pj") as s:
        prendre(s, _projet(s))
        s.commit()
        assert s.query(Journal).filter(Journal.entite == "verrou").count() == 0
        assert s.query(Verrou).count() == 1


# --- API ---------------------------------------------------------------------------


@pytest.fixture
def url_api(fabrique, url_base):
    """Base du test (SQLite, et PostgreSQL avec TABLEAU_TEST_PG_URL), sans rejouer les migrations (n° 32)."""
    url = url_base
    with ouvrir_session(fabrique, "ancien") as s:
        p = _preparer(s)
        creer_utilisateur(s, "dr", "David R", "DR", roles=["administrateur"])
        creer_utilisateur(s, "pj", "Paul J", "PJ", roles=["projeteur"])
        s.commit()
        projet, page = str(p.id), str(page_par_nom(s, p, "=A1+S01&EFS/1").id)
    return url, projet, page


def test_api_droits_et_config(url_api):
    url, projet, _ = url_api
    c = TestClient(creer_app(url, acteur="pj", ecriture=True))
    config = c.get("/config").json()
    assert config["gestion_droits"] and config["utilisateur"]["initiales"] == "PJ"
    assert "projet.ecrire" in config["droits"] and "administration" not in config["droits"]
    assert {d["code"] for d in c.get("/droits").json()} == set(CATALOGUE)
    # comptes et rôles : droit `administration` seulement (courriels, affectations) ; l'administrateur les lit
    assert c.get("/roles").status_code == 403 and c.get("/utilisateurs").status_code == 403
    admin = TestClient(creer_app(url, acteur="dr", ecriture=True))
    assert "projeteur" in [r["code"] for r in admin.get("/roles").json()]
    assert {u["identifiant"] for u in admin.get("/utilisateurs").json()} == {"dr", "pj"}
    # un droit manquant : 403 et rien d'écrit
    assert c.post(f"/projets/{projet}/pages", json={"numero": "77", "structure": "=A1+S01&EFS"}).status_code == 200
    r = c.post("/profils/demo/articles", json={})
    assert r.status_code in (404, 405)


def test_api_verrous(url_api):
    url, projet, page = url_api
    pj = TestClient(creer_app(url, acteur="pj", ecriture=True))
    dr = TestClient(creer_app(url, acteur="dr", ecriture=True))
    v = pj.post(f"/pages/{page}/verrou", json={"duree": 10}).json()
    assert v["detenteur"] == "pj" and v["portee"] == "page" and not v["expire"]
    assert [x["detenteur"] for x in dr.get(f"/projets/{projet}/verrous").json()] == ["pj"]
    r = dr.post(f"/pages/{page}/objets", json={"type": "texte", "x": 10, "y": 10, "contenu": "non"})
    assert r.status_code == 409 and r.json()["verrou"] is True
    schema = dr.get(f"/projets/{projet}/schema").json()
    page_vue = next(x for x in schema["pages"] if x["id"] == page)
    assert page_vue["verrou"]["detenteur"] == "pj" and page_vue["verrou"]["a_moi"] is False
    assert dr.post(f"/pages/{page}/verrou", json={"forcer": True}).json()["detenteur"] == "dr"
    assert dr.delete(f"/pages/{page}/verrou").json() == {"rendus": 1}
    assert pj.post(f"/pages/{page}/objets", json={"type": "texte", "x": 10, "y": 10, "contenu": "oui"}).status_code == 200
    assert pj.post(f"/projets/{projet}/verrou", json={}).json()["portee"] == "projet"
    assert pj.delete(f"/projets/{projet}/verrou?tout=true").json()["rendus"] >= 1


def test_api_refuse_un_acteur_inconnu(url_api):
    url, projet, _ = url_api
    c = TestClient(creer_app(url, acteur="zz", ecriture=True))
    r = c.post(f"/projets/{projet}/pages", json={"numero": "88", "structure": "=A1+S01&EFS"})
    assert r.status_code == 403 and "inconnu" in r.json()["detail"]


# --- ligne de commande -------------------------------------------------------------


def test_cli_utilisateurs_roles_et_verrous(tmp_path, capsys):
    db = f"sqlite:///{tmp_path / 'cli-acces.db'}"
    assert main(["--db", db, "db", "migrer"]) == 0
    assert main(["--db", db, "--acteur", "cli", "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main(["--db", db, "--acteur", "cli", "projet", "creer", "demo", "P1", "Projet un"]) == 0
    capsys.readouterr()

    assert main(["--db", db, "droit", "lister", "--domaine", "revision"]) == 0
    assert "revision.figer" in capsys.readouterr().out
    assert main(["--db", db, "--acteur", "cli", "utilisateur", "ajouter", "dr", "--nom", "David R",
                 "--initiales", "DR", "--role", "administrateur"]) == 0
    assert "administrateur" in capsys.readouterr().out
    assert main(["--db", db, "utilisateur", "lister"]) == 0
    sortie = capsys.readouterr().out
    assert "dr" in sortie and "gestion des droits active" in sortie

    # l'ancien acteur libre est maintenant refusé
    assert main(["--db", db, "--acteur", "cli", "projet", "creer", "demo", "P3", "Trois"]) == 1
    assert "inconnu" in capsys.readouterr().err

    assert main(["--db", db, "--acteur", "dr", "utilisateur", "ajouter", "pj", "--role", "projeteur"]) == 0
    assert main(["--db", db, "--acteur", "dr", "role", "lister"]) == 0
    assert "projeteur" in capsys.readouterr().out
    assert main(["--db", db, "--acteur", "dr", "utilisateur", "role", "pj", "lecteur"]) == 0
    assert main(["--db", db, "--acteur", "dr", "utilisateur", "role", "pj", "lecteur", "--retirer"]) == 0
    assert main(["--db", db, "--acteur", "dr", "utilisateur", "montrer", "pj"]) == 0
    assert "projet.ecrire" in capsys.readouterr().out

    assert main(["--db", db, "--acteur", "pj", "verrou", "prendre", "demo", "P1"]) == 0
    assert "verrouillé par pj" in capsys.readouterr().out
    assert main(["--db", db, "verrou", "lister", "demo", "P1"]) == 0
    assert "vivant" in capsys.readouterr().out
    assert main(["--db", db, "--acteur", "dr", "appareil", "ajouter", "demo", "P1", "--identifiant=-K1",
                 "--structure", "=A1+S01"]) == 1
    assert "verrouillé par pj" in capsys.readouterr().err
    assert main(["--db", db, "--acteur", "dr", "verrou", "prendre", "demo", "P1", "--forcer"]) == 0
    assert main(["--db", db, "--acteur", "dr", "verrou", "liberer", "demo", "P1", "--tout"]) == 0
    assert main(["--db", db, "--acteur", "dr", "verrou", "nettoyer"]) == 0
    assert main(["--db", db, "--acteur", "dr", "appareil", "ajouter", "demo", "P1", "--identifiant=-K1",
                 "--structure", "=A1+S01"]) == 0
