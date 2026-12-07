"""Droits par projet et par structure, et connexion OpenID Connect (fournisseur d'identité).

Un rôle se donne pour tout, pour un projet, ou pour un repère de structure d'un projet ; le journal vérifie
chaque écriture selon la portée de l'objet écrit, la lecture de l'API est filtrée. La connexion OIDC est
testée contre un faux fournisseur local : clé RSA générée ici, découverte, JWKS et jeton servis par des
réponses simulées (aucun accès réseau)."""

from __future__ import annotations

import base64
import hashlib
import time
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from tableau.api import creer_app
from tableau.cli import main
from tableau.db.acces import (
    ErreurDroit,
    acces,
    affecter_role,
    creer_role,
    creer_utilisateur,
    gestion_active,
    portee_de,
    retirer_role,
    role_par_code,
    utilisateur_par_identifiant,
)
from tableau.db.base import ouvrir_session
from tableau.db.connexions import definir_mot_de_passe
from tableau.db.depot_projets import (
    ajouter_appareil,
    creer_projet,
    figer_revision,
    modifier_appareil,
    nouvelle_revision,
)
from tableau.db.depot_schemas import ajouter_objet, creer_page, page_par_nom
from tableau.db.modeles import AffectationRole
from tableau.db.depot import ErreurDepot
from tableau.db.projets import Appareil, Projet
from tableau.db.schemas import Page
from tableau.db.verrous import prendre

from .test_projets import charger_demo

MDP = "essai-mdp-0001"
CSRF = {"X-Tableau": "1"}


def _url(fabrique) -> str:
    return fabrique.kw["bind"].url.render_as_string(hide_password=False)


@pytest.fixture
def base(fabrique):
    """Deux projets (P1 avec =A1 et =A2, P2) ; dr administrateur ; pa projeteur limité à =A1 de P1 et
    lecteur de P2 ; pb sans rôle pour tout, projeteur de tout P1."""
    with ouvrir_session(fabrique, "ancien") as s:
        charger_demo(s)
        p1 = creer_projet(s, "demo", "P1", "Projet un")
        creer_page(s, p1, "1", structure="=A1+S01&EFS")
        creer_page(s, p1, "1", structure="=A2+S01&EFS")
        ajouter_appareil(s, p1, identifiant="-K1", structure="=A1+S01")
        ajouter_appareil(s, p1, identifiant="-K2", structure="=A2+S01")
        ajouter_appareil(s, p1, identifiant="-K3", structure="=A1.2+S01")
        p2 = creer_projet(s, "demo", "P2", "Projet deux")
        creer_page(s, p2, "1", structure="=A1+S01&EFS")
        creer_utilisateur(s, "dr", "David R", "DR", roles=["administrateur"])
        pa = creer_utilisateur(s, "pa", "Pia A", "PA")
        pb = creer_utilisateur(s, "pb", "Paul B", "PB")
        s.flush()
        affecter_role(s, pa, role_par_code(s, "projeteur"), p1, "=A1")
        affecter_role(s, pa, role_par_code(s, "lecteur"), p2)
        affecter_role(s, pb, role_par_code(s, "projeteur"), p1)
        s.commit()
    with ouvrir_session(fabrique, "dr") as s:
        for ident in ("dr", "pa", "pb"):
            definir_mot_de_passe(s, utilisateur_par_identifiant(s, ident), MDP)
        s.commit()
    return fabrique


def _p(s, code="P1") -> Projet:
    return s.scalar(select(Projet).where(Projet.code == code))


def _ap(s, ident) -> Appareil:
    return s.scalar(select(Appareil).where(Appareil.identifiant == ident))


# --- portée des affectations ------------------------------------------------------------------


def test_affectations_existantes_valent_pour_tout(base):
    with ouvrir_session(base, "dr") as s:
        dr = utilisateur_par_identifiant(s, "dr")
        assert all(a.projet_id is None and a.structure is None for a in dr.affectations)
        assert "administration" in dr.droits and gestion_active(s)
        pa = utilisateur_par_identifiant(s, "pa")
        assert pa.droits == frozenset()  # rien pour tout
        assert sorted((a.role.code, a.projet.code, a.structure) for a in pa.affectations) == [
            ("lecteur", "P2", None), ("projeteur", "P1", "=A1")]
    with ouvrir_session(base, "pa") as s:
        a = acces(s)
        assert not a.a("projet.ecrire") and a.a_quelque_part("projet.ecrire")
        assert a.projets_lisibles() == {_p(s, "P1").id, _p(s, "P2").id}
        assert "projet.ecrire" in a.droits_projet(_p(s).id) and "projet.ecrire" not in a.droits_projet(_p(s, "P2").id)


def test_structure_normalisee_et_controlee(base):
    with ouvrir_session(base, "dr") as s:
        pb = utilisateur_par_identifiant(s, "pb")
        lecteur = role_par_code(s, "lecteur")
        a = affecter_role(s, pb, lecteur, _p(s), "+S01=A1")
        assert a.structure == "=A1+S01"
        assert affecter_role(s, pb, lecteur, _p(s), "=A1+S01") is a  # même portée : pas de doublon
        with pytest.raises(ErreurDroit, match="absent du projet P1"):
            affecter_role(s, pb, lecteur, _p(s), "=Z9")
        with pytest.raises(ErreurDroit, match="se donne dans un projet"):
            affecter_role(s, pb, lecteur, None, "=A1")
        retirer_role(s, pb, lecteur, _p(s), "=A1+S01")
        with pytest.raises(ErreurDroit, match="ne porte pas le rôle lecteur pour projet P1"):
            retirer_role(s, pb, lecteur, _p(s))
        s.rollback()


def test_portee_d_un_objet(base):
    with ouvrir_session(base, "dr") as s:
        p = _p(s)
        page = page_par_nom(s, p, "=A1+S01&EFS/1")
        assert portee_de(s, p) == (p.id, [])
        assert portee_de(s, page) == (p.id, [{"=": "A1", "+": "S01", "&": "EFS"}])
        assert portee_de(s, _ap(s, "-K2")) == (p.id, [{"=": "A2", "+": "S01"}])
        o = ajouter_objet(s, page, "texte", 10, 10, "note")
        assert portee_de(s, o) == (p.id, [{"=": "A1", "+": "S01", "&": "EFS"}])
        f = _ap(s, "-K1").fonctions[0] if _ap(s, "-K1").fonctions else None
        if f is not None:
            assert portee_de(s, f) == (p.id, [{"=": "A1", "+": "S01"}])
        s.rollback()


# --- écriture --------------------------------------------------------------------------------


def test_limite_a_une_structure_ecrit_seulement_la(base):
    with ouvrir_session(base, "pa") as s:
        p = _p(s)
        ajouter_objet(s, page_par_nom(s, p, "=A1+S01&EFS/1"), "texte", 10, 10, "dans =A1")
        modifier_appareil(s, _ap(s, "-K1"), libelle="dans =A1")
        modifier_appareil(s, _ap(s, "-K3"), libelle="niveau inférieur =A1.2")
        ajouter_appareil(s, p, identifiant="-K10", structure="=A1+S01")
        s.commit()
    with ouvrir_session(base, "lecture") as s:
        a2 = page_par_nom(s, _p(s), "=A2+S01&EFS/1").id
    with ouvrir_session(base, "pa") as s:
        p = _p(s)
        with pytest.raises(ErreurDepot, match="page inconnue"):  # hors de ses structures : pas même désignable
            page_par_nom(s, p, "=A2+S01&EFS/1")
        with pytest.raises(ErreurDroit) as e:
            ajouter_objet(s, s.get(Page, a2), "texte", 10, 10, "dans =A2")
            s.commit()
        # le refus ne nomme pas la page cachée
        assert "hors de ses structures" in str(e.value) and "accordé seulement pour P1 =A1" in str(e.value)
        assert "=A2" not in str(e.value)
        s.rollback()
    with ouvrir_session(base, "pa") as s:
        with pytest.raises(ErreurDroit, match="hors de ses structures"):
            modifier_appareil(s, _ap(s, "-K2"), libelle="hors portée")
            s.commit()
        s.rollback()


def test_deplacement_hors_de_la_structure_refuse(base):
    """Sortir un appareil de =A1, ou en faire entrer un de =A2 : les deux structures comptent."""
    with ouvrir_session(base, "pa") as s:
        with pytest.raises(ErreurDroit, match="projet.ecrire"):
            modifier_appareil(s, _ap(s, "-K1"), structure="=A2+S01")
            s.commit()
        s.rollback()
    with ouvrir_session(base, "pa") as s:
        with pytest.raises(ErreurDroit, match="projet.ecrire"):
            modifier_appareil(s, _ap(s, "-K2"), structure="=A1+S01")
            s.commit()
        s.rollback()


def test_objet_du_projet_sans_structure_demande_le_projet_entier(base):
    with ouvrir_session(base, "pa") as s:
        p = _p(s)
        with pytest.raises(ErreurDroit, match="projet.ecrire"):
            p.titre = "renommé"
            s.commit()
        s.rollback()
    with ouvrir_session(base, "pb") as s:  # projeteur de tout P1
        _p(s).titre = "renommé"
        modifier_appareil(s, _ap(s, "-K2"), libelle="partout dans P1")
        s.commit()
    with ouvrir_session(base, "pb") as s:  # mais rien dans P2
        with pytest.raises(ErreurDroit, match="projet.ecrire"):
            ajouter_objet(s, page_par_nom(s, _p(s, "P2"), "=A1+S01&EFS/1"), "texte", 1, 1, "x")
            s.commit()
        s.rollback()


def test_droits_sensibles_suivent_la_portee(base):
    with ouvrir_session(base, "dr") as s:
        r = creer_role(s, "figeur", "Figeur", ["projet.lire", "projet.ecrire", "revision.figer"])
        affecter_role(s, utilisateur_par_identifiant(s, "pb"), r, _p(s, "P2"))
        s.commit()
    with ouvrir_session(base, "pb") as s:
        figer_revision(s, nouvelle_revision(s, _p(s, "P2"), "essai"))
        s.commit()
    with ouvrir_session(base, "pa") as s:  # figer est donné à pa pour =A1 seulement : une révision est du projet
        with pytest.raises(ErreurDroit, match="revision.figer refusé à pa pour P1"):
            figer_revision(s, nouvelle_revision(s, _p(s), "essai"))
        s.rollback()


def test_droits_hors_projet_seulement_pour_tout(base):
    """Un rôle d'administrateur donné pour un projet n'ouvre ni l'administration ni la bibliothèque."""
    with ouvrir_session(base, "dr") as s:
        affecter_role(s, utilisateur_par_identifiant(s, "pb"), role_par_code(s, "administrateur"), _p(s))
        s.commit()
    with ouvrir_session(base, "pb") as s:
        assert gestion_active(s)  # dr reste l'administrateur pour tout
        with pytest.raises(ErreurDroit, match="administration"):
            creer_utilisateur(s, "intrus", "Intrus")
        s.rollback()
    with ouvrir_session(base, "pb") as s:
        with pytest.raises(ErreurDroit, match="administration"):
            affecter_role(s, utilisateur_par_identifiant(s, "pb"), role_par_code(s, "lecteur"), _p(s))
        s.rollback()


def test_verrou_suit_la_portee(base):
    with ouvrir_session(base, "pa") as s:
        p = _p(s)
        prendre(s, page_par_nom(s, p, "=A1+S01&EFS/1"), "pa")
        a1 = page_par_nom(s, p, "=A1+S01&EFS/1")
        with pytest.raises(ErreurDroit, match="hors de ses structures"):
            prendre(s, s.scalar(select(Page).where(Page.projet_id == p.id, Page.id != a1.id)), "pa")
        with pytest.raises(ErreurDroit):
            prendre(s, p, "pa")  # le projet entier : hors de sa portée


def test_migration_affectation_portee_conforme(base):
    with ouvrir_session(base, "dr") as s:
        a = s.scalar(select(AffectationRole).where(AffectationRole.structure == "=A1"))
        assert a.projet.code == "P1" and not a.globale


# --- ligne de commande -----------------------------------------------------------------------


def test_cli_affecter(base, capsys):
    url = _url(base)
    assert main(["--db", url, "--acteur", "dr", "utilisateur", "affecter", "pb", "lecteur", "--projet", "P2",
                 "--structure", "=A1"]) == 0
    assert "lecteur (P2 =A1)" in capsys.readouterr().out
    assert main(["--db", url, "utilisateur", "montrer", "pa"]) == 0
    sortie = capsys.readouterr().out
    assert "projeteur" in sortie and "P1 =A1" in sortie and "projet P2" in sortie
    assert main(["--db", url, "--acteur", "dr", "utilisateur", "affecter", "pb", "lecteur", "--projet", "P2",
                 "--structure", "=A1", "--retirer"]) == 0
    assert "(P2 =A1)" not in capsys.readouterr().out
    assert main(["--db", url, "--acteur", "dr", "utilisateur", "affecter", "pb", "lecteur", "--projet", "P9"]) == 1
    assert "inconnu" in capsys.readouterr().err
    assert main(["--db", url, "--acteur", "pa", "utilisateur", "affecter", "pb", "lecteur", "--projet", "P2"]) == 1
    assert "administration" in capsys.readouterr().err


# --- API --------------------------------------------------------------------------------------


def _client(base) -> TestClient:
    return TestClient(creer_app(_url(base), ecriture=True, authentification="mot_de_passe"))


def _connecter(c: TestClient, ident: str) -> None:
    assert c.post("/connexion", json={"identifiant": ident, "mot_de_passe": MDP}).status_code == 200


def test_api_lecture_filtree(base):
    c = _client(base)
    _connecter(c, "pb")  # projeteur de P1 seulement
    assert [x["code"] for x in c.get("/profils/demo/projets").json()] == ["P1"]
    assert c.get("/profils/demo/projets/P1").status_code == 200
    r = c.get("/profils/demo/projets/P2")  # illisible : comme un projet absent, rien ne révèle P2
    assert r.status_code == 404
    assert r.json()["detail"] == c.get("/profils/demo/projets/P9").json()["detail"].replace("P9", "P2")
    with ouvrir_session(base, "lecture") as s:
        p2, page2 = _p(s, "P2"), page_par_nom(s, _p(s, "P2"), "=A1+S01&EFS/1")
    assert c.get(f"/projets/{p2.id}/schema").status_code == 404
    assert c.get(f"/pages/{page2.id}.svg").status_code == 404
    assert c.get(f"/projets/{p2.id}/evenements", params={"limite": 1}).status_code == 404
    c2 = _client(base)
    _connecter(c2, "pa")  # lecteur de P2, projeteur de =A1 de P1 : les deux projets se lisent
    assert [x["code"] for x in c2.get("/profils/demo/projets").json()] == ["P1", "P2"]
    c3 = _client(base)
    _connecter(c3, "dr")
    assert [x["code"] for x in c3.get("/profils/demo/projets").json()] == ["P1", "P2"]


def test_api_ecriture_refus_lisible(base):
    c = _client(base)
    _connecter(c, "pa")
    with ouvrir_session(base, "lecture") as s:
        p = _p(s)
        a1, a2 = page_par_nom(s, p, "=A1+S01&EFS/1"), page_par_nom(s, p, "=A2+S01&EFS/1")
        pid = str(p.id)
    r = c.post(f"/pages/{a1.id}/objets", json={"type": "texte", "x": 10, "y": 10, "contenu": "ok"}, headers=CSRF)
    assert r.status_code == 200, r.text
    # La page =A2 est hors de ses structures : ni lisible, ni écrivable, désignée comme une page inconnue (404).
    r = c.post(f"/pages/{a2.id}/objets", json={"type": "texte", "x": 10, "y": 10, "contenu": "non"}, headers=CSRF)
    assert r.status_code == 404
    assert c.post(f"/pages/{a2.id}/verrou", json={}, headers=CSRF).status_code == 404
    # Un appareil lisible déplacé hors de ses structures : refus de portée, qui ne nomme pas le lieu caché.
    with ouvrir_session(base, "lecture") as s:
        k1 = str(_ap(s, "-K1").id)
    r = c.patch(f"/projets/{pid}/appareils", json={"appareils": [k1], "valeurs": {"structure": "=A2+S01"}},
                headers=CSRF)
    assert r.status_code == 403 and r.json()["droit"], r.text
    assert r.json()["detail"].startswith("droit projet.ecrire refusé à pa (") and "=A2" not in r.json()["detail"]
    r = c.patch(f"/projets/{pid}/appareils", json={"appareils": [k1], "valeurs": {"structure": "=A2+S01"}},
                headers=CSRF | {"Accept-Language": "de"})
    assert "ausserhalb seiner Strukturen" in r.json()["detail"]
    cfg = c.get("/config", params={"projet": pid}).json()
    assert "projet.ecrire" in cfg["droits"] and cfg["portees"][0]["structure"] in ("=A1", None)
    assert c.get("/config").json()["droits"] == []


def test_api_administration_des_affectations(base):
    c = _client(base)
    _connecter(c, "dr")
    with ouvrir_session(base, "lecture") as s:
        p2 = str(_p(s, "P2").id)
    r = c.post("/utilisateurs/pb/affectations", json={"role": "lecteur", "projet": p2, "structure": "=A1"},
               headers=CSRF)
    assert r.status_code == 200, r.text
    ident = r.json()["id"]
    assert r.json() | {"id": None} == {"id": None, "role": "lecteur", "projet": p2, "code_projet": "P2",
                                        "profil": "demo", "structure": "=A1"}
    pb = next(u for u in c.get("/utilisateurs").json() if u["identifiant"] == "pb")
    assert {(a["role"], a["code_projet"], a["structure"]) for a in pb["affectations"]} == {
        ("projeteur", "P1", None), ("lecteur", "P2", "=A1")}
    assert c.post("/utilisateurs/pb/affectations", json={"role": "lecteur", "projet": p2, "structure": "=Z1"},
                  headers=CSRF).status_code == 403
    assert c.delete(f"/affectations/{ident}", headers=CSRF).json() == {"retire": True}
    # Un non-administrateur ne gère pas les affectations.
    c2 = _client(base)
    _connecter(c2, "pb")
    r = c2.post("/utilisateurs/pb/affectations", json={"role": "administrateur"}, headers=CSRF)
    assert r.status_code == 403 and "administration" in r.json()["detail"]


def test_api_comptes_et_roles_reserves_a_l_administration(base):
    """Revue du 21/11, n° 10 : la liste des comptes (courriels, affectations, y compris sur des projets illisibles)
    et celle des rôles ne se lisent qu'avec le droit `administration`."""
    with ouvrir_session(base, "dr") as s:
        utilisateur_par_identifiant(s, "dr").courriel = "dr.secret@exemple.test"
        s.commit()
    for qui in ("pa", "pb"):  # pb ne lit pas P2, où pa a un rôle
        c = _client(base)
        _connecter(c, qui)
        for chemin in ("/utilisateurs", "/roles"):
            r = c.get(chemin)
            assert r.status_code == 403 and r.json()["droit"], (qui, chemin)
            assert "dr.secret" not in r.text and "P2" not in r.text
    c = _client(base)
    _connecter(c, "dr")
    assert "dr.secret@exemple.test" in {u["courriel"] for u in c.get("/utilisateurs").json()}
    assert c.get("/roles").status_code == 200


def test_acteur_inconnu_ne_lit_rien(base):
    """Revue du 21/11, n° 12 : en mode `aucune`, un `--acteur` inconnu de la base (ou désactivé), gestion des droits
    active, ne lit pas plus qu'un compte sans rôle : aucun projet. Sans acteur, le poste local lit tout."""
    with ouvrir_session(base, "dr") as s:
        creer_utilisateur(s, "nx", "Nina X", "NX")
        inactif = creer_utilisateur(s, "ix", "Ivo X", "IX", roles=["lecteur"])
        inactif.actif = False
        s.commit()
    projets = {}
    for acteur in ("nx", "personne", "ix", None):
        c = TestClient(creer_app(_url(base), acteur=acteur))
        projets[acteur] = [x["code"] for x in c.get("/profils/demo/projets").json()]
    assert projets == {"nx": [], "personne": [], "ix": [], None: ["P1", "P2"]}
    with ouvrir_session(base, "lecture") as s:
        p1 = str(_p(s).id)
    c = TestClient(creer_app(_url(base), acteur="personne"))
    assert c.get(f"/projets/{p1}/schema").status_code == 404
    assert c.get("/profils/demo/projets/P1").status_code == 404


def test_oidc_demandes_en_attente_bornees(idp):
    """Revue du 21/11, n° 13 : `GET /connexion/oidc` est ouvert sans authentification ; les demandes en attente sont
    plafonnées (les plus anciennes oubliées) et les périmées purgées."""
    from tableau.oidc import DUREE_DEMANDE, MAX_DEMANDES

    _, fournisseur = idp
    f = fournisseur()
    t = [1000.0]
    f.horloge = lambda: t[0]
    premieres = [f.demarrer("https://tableau.test/connexion/oidc/retour")[1].state for _ in range(MAX_DEMANDES)]
    assert len(f._demandes) == MAX_DEMANDES  # noqa: SLF001
    derniere = f.demarrer("https://tableau.test/connexion/oidc/retour")[1].state
    assert len(f._demandes) == MAX_DEMANDES  # noqa: SLF001
    assert premieres[0] not in f._demandes and premieres[1] in f._demandes and derniere in f._demandes  # noqa: SLF001
    t[0] += DUREE_DEMANDE + 1  # toutes périmées : la demande suivante est seule
    f.demarrer("https://tableau.test/connexion/oidc/retour")
    assert len(f._demandes) == 1  # noqa: SLF001


# --- dernier administrateur -------------------------------------------------------------------


def _affectation_admin(s, ident="dr") -> AffectationRole:
    u = utilisateur_par_identifiant(s, ident)
    return next(a for a in u.affectations if a.globale and a.role.code == "administrateur")


def test_api_dernier_administrateur_ne_se_retire_pas(base):
    """Retirer le dernier rôle d'administration éteignait la gestion des droits : chaque compte recevait tous les
    droits (pa, limitée à =A1, écrivait sur =A2 puis se faisait administratrice)."""
    c = _client(base)
    _connecter(c, "dr")
    with ouvrir_session(base, "lecture") as s:
        ident = str(_affectation_admin(s).id)
    r = c.delete(f"/affectations/{ident}", headers=CSRF)
    assert r.status_code == 409 and r.json()["dernier_administrateur"], r.text
    assert "administrateur actif" in r.json()["detail"]
    r = c.delete(f"/affectations/{ident}", headers=CSRF | {"Accept-Language": "de"})
    assert "aktiven Administrator" in r.json()["detail"]
    with ouvrir_session(base, "lecture") as s:
        assert gestion_active(s)
    c2 = _client(base)
    _connecter(c2, "pa")
    with ouvrir_session(base, "lecture") as s:
        a2 = page_par_nom(s, _p(s), "=A2+S01&EFS/1")
    assert c2.post(f"/pages/{a2.id}/objets", json={"type": "texte", "x": 1, "y": 1, "contenu": "non"},
                   headers=CSRF).status_code == 404
    assert c2.post("/utilisateurs/pa/affectations", json={"role": "administrateur"}, headers=CSRF).status_code == 403
    # Avec un second administrateur, le retrait passe.
    assert c.post("/utilisateurs/pb/affectations", json={"role": "administrateur"}, headers=CSRF).status_code == 200
    assert c.delete(f"/affectations/{ident}", headers=CSRF).json() == {"retire": True}
    with ouvrir_session(base, "lecture") as s:
        assert gestion_active(s)


def test_dernier_administrateur_par_tous_les_chemins(base):
    from tableau.db.acces import ErreurDernierAdministrateur, regler_role, regler_utilisateur, retirer_affectation

    cas = [
        lambda s: retirer_affectation(s, _affectation_admin(s)),
        lambda s: retirer_role(s, utilisateur_par_identifiant(s, "dr"), role_par_code(s, "administrateur")),
        lambda s: regler_role(s, role_par_code(s, "administrateur"), droits=["projet.lire"]),
        lambda s: setattr(_affectation_admin(s), "role", role_par_code(s, "lecteur")) or s.flush(),
        lambda s: (s.delete(utilisateur_par_identifiant(s, "dr")), s.flush()),
    ]
    for operation in cas:
        with ouvrir_session(base, "dr") as s:
            with pytest.raises(ErreurDernierAdministrateur):
                operation(s)
            s.rollback()
    # Désactivation du dernier administrateur par un autre acteur (ici un script sans acteur déclaré : refusé
    # d'abord faute de droit) ; par lui-même, le refus existant reste.
    with ouvrir_session(base, "dr") as s:
        with pytest.raises(ErreurDroit):
            regler_utilisateur(s, utilisateur_par_identifiant(s, "dr"), actif=False)
        s.rollback()
    with ouvrir_session(base, "dr") as s:
        affecter_role(s, utilisateur_par_identifiant(s, "pb"), role_par_code(s, "administrateur"))
        s.commit()
    with ouvrir_session(base, "pb") as s:
        regler_utilisateur(s, utilisateur_par_identifiant(s, "dr"), actif=False)
        s.commit()
    with ouvrir_session(base, "dr") as s:  # dr désactivé ne peut plus écrire ; pb, seul actif, ne se retire pas
        assert gestion_active(s)
    with ouvrir_session(base, "pb") as s:
        with pytest.raises(ErreurDernierAdministrateur):
            retirer_affectation(s, _affectation_admin(s, "pb"))
        s.rollback()


def test_simulations_exigent_la_lecture_du_projet_entier(base):
    """Une simulation (rien d'écrit, donc rien vérifié par le journal) rendait, dans la session d'écriture non
    filtrée, les textes et repères des structures illisibles : pa, limitée à =A1, lisait « SECRET A2 » et -K2."""
    with ouvrir_session(base, "dr") as s:
        p = _p(s)
        ajouter_objet(s, page_par_nom(s, p, "=A2+S01&EFS/1"), "texte", x=10, y=10, contenu="SECRET A2")
        s.commit()
        pid = str(p.id)
    c = _client(base)
    _connecter(c, "pa")
    routes = [
        ("traduire", {"simuler": True, "langues": ["de"]}),
        ("numeroter-reperes", {"simuler": True}),
        ("numeroter-reperes", {"simuler": True, "structure": "=A1"}),
        ("mnemoniques", {"simuler": True, "contenu": "adresse;mnemonique;texte\n"}),
        ("insertions/actualiser", {"simulation": True}),
    ]
    for chemin, corps in routes:
        r = c.post(f"/projets/{pid}/{chemin}", json=corps, headers=CSRF)
        assert r.status_code == 403 and r.json()["droit"], (chemin, r.text)
        assert "SECRET" not in r.text and "K2" not in r.text and "tout le projet P1" in r.json()["detail"]
    r = c.post(f"/projets/{pid}/traduire", json={"simuler": True}, headers=CSRF | {"Accept-Language": "de"})
    assert "das ganze Projekt P1" in r.json()["detail"]
    for chemin, params in (("projet.xml", {"simuler": "true"}), ("automates.aml", {"simuler": "true"})):
        r = c.post(f"/projets/{pid}/{chemin}", params=params, content=b"<x/>",
                   headers=CSRF | {"Content-Type": "application/xml"})
        assert r.status_code == 403, (chemin, r.text)
    assert c.post(f"/projets/{pid}/projet_base", json={"nom": "fuite"}, headers=CSRF).status_code == 403
    # Qui lit le projet entier simule comme avant (pb, projeteur de tout P1).
    c2 = _client(base)
    _connecter(c2, "pb")
    r = c2.post(f"/projets/{pid}/traduire", json={"simuler": True, "langues": ["de"]}, headers=CSRF)
    assert r.status_code == 200 and "SECRET A2" in r.text, r.text
    r = c2.post(f"/projets/{pid}/numeroter-reperes", json={"simuler": True}, headers=CSRF)
    assert r.status_code == 200, r.text
    assert "K2" in r.text


def test_cli_dernier_administrateur(base, capsys):
    db = ["--db", _url(base), "--acteur", "dr"]
    assert main([*db, "utilisateur", "role", "dr", "administrateur", "--retirer"]) != 0
    assert "administrateur actif" in capsys.readouterr().err
    assert main([*db, "role", "modifier", "administrateur", "--retirer", "administration"]) != 0
    with ouvrir_session(base, "lecture") as s:
        assert gestion_active(s)


# --- OpenID Connect : faux fournisseur local ------------------------------------------------------

EMETTEUR = "https://idp.exemple.test/realms/atelier"
CLIENT = "tableau"
SECRET = "secret-de-test-oidc"


def _cle_rsa():
    from cryptography.hazmat.primitives.asymmetric import rsa

    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


class FauxFournisseur:
    """Découverte, JWKS et point de jeton simulés ; chaque jeton est signé ici par une clé RSA générée pour le
    test. `modifier` change les revendications (ou la clé) du prochain jeton : c'est par là qu'on fabrique les
    jetons faux."""

    def __init__(self):
        import jwt

        self.cle = _cle_rsa()
        jwk = jwt.algorithms.RSAAlgorithm.to_jwk(self.cle.public_key(), as_dict=True)
        self.jwks = {"keys": [jwk | {"kid": "k1", "use": "sig", "alg": "RS256"}]}
        self.demandes: dict[str, dict] = {}  # code → paramètres de la demande d'autorisation
        self.modifier = lambda revendications: revendications
        self.cle_signature = self.cle
        self.sujet = {"sub": "id-pa", "preferred_username": "pa", "email": "pia@exemple.test", "email_verified": True,
                      "name": "Pia A"}
        self.echanges: list[dict] = []

    def obtenir(self, url: str) -> dict:
        if url == EMETTEUR + "/.well-known/openid-configuration":
            return {"issuer": EMETTEUR, "authorization_endpoint": EMETTEUR + "/auth",
                    "token_endpoint": EMETTEUR + "/token", "jwks_uri": EMETTEUR + "/certs",
                    "id_token_signing_alg_values_supported": ["RS256", "HS256", "none"]}
        if url == EMETTEUR + "/certs":
            return self.jwks
        raise OSError(url)

    def autoriser(self, url_autorisation: str) -> tuple[str, str]:
        """Ce que ferait l'IdP après la saisie de l'utilisateur : rend (state, code)."""
        q = {k: v[0] for k, v in parse_qs(urlparse(url_autorisation).query).items()}
        assert q["response_type"] == "code" and q["client_id"] == CLIENT and q["code_challenge_method"] == "S256"
        assert "openid" in q["scope"].split()
        code = f"code-{len(self.demandes)}"
        self.demandes[code] = q
        return q["state"], code

    def poster(self, url: str, donnees: dict, auth=None) -> dict:
        import jwt

        assert url == EMETTEUR + "/token"
        self.echanges.append({"donnees": dict(donnees), "auth": auth})
        q = self.demandes.get(donnees.get("code"))
        if q is None:
            return {"error": "invalid_grant"}
        defi = base64.urlsafe_b64encode(hashlib.sha256(donnees["code_verifier"].encode()).digest()).rstrip(b"=").decode()
        if defi != q["code_challenge"] or donnees["redirect_uri"] != q["redirect_uri"] or auth != (CLIENT, SECRET):
            return {"error": "invalid_grant"}
        t = int(time.time())
        revendications = self.modifier({"iss": EMETTEUR, "aud": CLIENT, "iat": t, "exp": t + 300,
                                        "nonce": q["nonce"]} | self.sujet)
        jeton = jwt.encode(revendications, self.cle_signature, algorithm="RS256", headers={"kid": "k1"})
        return {"access_token": "a", "token_type": "Bearer", "id_token": jeton}


@pytest.fixture
def idp(monkeypatch):
    from tableau.oidc import ConfigOIDC, FournisseurOIDC

    monkeypatch.setenv("TABLEAU_OIDC_SECRET", SECRET)
    faux = FauxFournisseur()

    def fournisseur(**options):
        return FournisseurOIDC(ConfigOIDC.depuis_environnement(EMETTEUR, CLIENT, nom="Keycloak", **options), faux)

    return faux, fournisseur


def _client_oidc(base, fournisseur) -> TestClient:
    return TestClient(creer_app(_url(base), ecriture=True, authentification="mot_de_passe", oidc=fournisseur),
                      follow_redirects=False)


def _partir(c: TestClient, faux: FauxFournisseur, retour: str = "/editeur/") -> tuple[str, str]:
    r = c.get("/connexion/oidc", params={"retour": retour})
    assert r.status_code == 302 and r.headers["location"].startswith(EMETTEUR + "/auth?")
    assert "tableau_oidc" in r.headers["set-cookie"] and "samesite=lax" in r.headers["set-cookie"].lower()
    return faux.autoriser(r.headers["location"])


def test_oidc_connexion_ouvre_une_session(base, idp):
    faux, fournisseur = idp
    c = _client_oidc(base, fournisseur())
    assert c.get("/connexion/methodes").json() == {"mot_de_passe": True, "oidc": {"nom": "Keycloak"}}
    assert c.get("/config").status_code == 401
    state, code = _partir(c, faux, "/editeur/#projet=x")
    r = c.get("/connexion/oidc/retour", params={"state": state, "code": code})
    assert r.status_code == 200, r.text
    assert 'http-equiv="refresh"' in r.text and "/editeur/#projet=x" in r.text  # renvoi par la page : cookie Strict
    assert "tableau_session" in r.headers["set-cookie"]
    assert c.get("/moi").json()["acteur"] == "pa"
    # Le jeton a été échangé avec le vérificateur PKCE et le secret du client (HTTP Basic), jamais dans l'URL.
    assert faux.echanges[0]["auth"] == (CLIENT, SECRET) and "client_secret" not in faux.echanges[0]["donnees"]
    assert SECRET not in faux.demandes[code].values()
    # Droits : ceux de pa (projeteur limités à =A1) ; la session vaut celle d'un mot de passe.
    with ouvrir_session(base, "lecture") as s:
        a2 = page_par_nom(s, _p(s), "=A2+S01&EFS/1")
    assert c.post(f"/pages/{a2.id}/objets", json={"type": "texte", "x": 1, "y": 1, "contenu": "x"},
                  headers=CSRF).status_code == 404  # page hors de ses structures : inconnue


def test_oidc_refus(base, idp):
    """Signature fausse, public ou émetteur faux, jeton expiré, nonce rejoué, state absent ou d'un autre
    navigateur : refusés, sans session."""
    faux, fournisseur = idp

    def essai(modifier=None, cle=None, state_force=None, sans_cookie=False) -> str:
        c = _client_oidc(base, f)
        faux.modifier = modifier or (lambda r: r)
        faux.cle_signature = cle or faux.cle
        state, code = _partir(c, faux)
        if sans_cookie:
            c.cookies.clear()
        params = {"code": code} | ({} if state_force == "" else {"state": state_force or state})
        r = c.get("/connexion/oidc/retour", params=params)
        assert r.status_code == 401 and "tableau_session" not in r.headers.get("set-cookie", ""), r.text
        assert c.get("/moi").status_code == 401
        return r.text

    f = fournisseur()
    assert "signature du jeton d&#x27;identité fausse" in essai(cle=_cle_rsa())
    assert "autre client (aud)" in essai(lambda r: r | {"aud": "autre-client"})
    assert "autre client (aud)" in essai(lambda r: r | {"aud": [CLIENT, "autre"], "azp": "autre"})
    assert "autre émetteur (iss)" in essai(lambda r: r | {"iss": "https://pirate.test"})
    assert "expiré" in essai(lambda r: r | {"exp": int(time.time()) - 3600, "iat": int(time.time()) - 7200})
    assert "nonce" in essai(lambda r: r | {"nonce": "un-autre-nonce"})
    assert "nonce" in essai(lambda r: {k: v for k, v in r.items() if k != "nonce"})
    assert "sans paramètre state" in essai(state_force="")
    assert "inconnue, périmée ou déjà utilisée" in essai(state_force="state-invente")
    assert "autre navigateur" in essai(sans_cookie=True)

    # Rejeu : le même retour (state, code) une seconde fois est refusé ; un jeton portant le nonce d'une
    # connexion déjà faite aussi.
    faux.modifier, faux.cle_signature = (lambda r: r), faux.cle
    c = _client_oidc(base, f)
    state, code = _partir(c, faux)
    assert c.get("/connexion/oidc/retour", params={"state": state, "code": code}).status_code == 200
    r = c.get("/connexion/oidc/retour", params={"state": state, "code": code})
    assert r.status_code == 401 and "déjà utilisée" in r.text
    ancien = faux.demandes[code]["nonce"]
    assert "nonce" in essai(lambda r: r | {"nonce": ancien})


def test_oidc_jetons_sans_signature_ou_symetriques_refuses(idp):
    import jwt

    faux, fournisseur = idp
    f = fournisseur()
    t = int(time.time())
    revendications = {"iss": EMETTEUR, "aud": CLIENT, "iat": t, "exp": t + 60, "sub": "x", "nonce": "n"}
    sans = jwt.encode(revendications, None, algorithm="none")
    sym = jwt.encode(revendications, "cle-partagee-assez-longue-pour-hs256-0123456789", algorithm="HS256")
    from tableau.oidc import ErreurOIDC

    for jeton in (sans, sym):
        with pytest.raises(ErreurOIDC, match="algorithme de signature refusé"):
            f.valider_jeton(jeton, "n")
    bon = jwt.encode(revendications, faux.cle, algorithm="RS256", headers={"kid": "k1"})
    assert f.valider_jeton(bon, "n")["sub"] == "x"
    with pytest.raises(ErreurOIDC, match="rejoué"):
        f.valider_jeton(bon, "n")  # même jeton deux fois


def test_oidc_correspondance_et_creation(base, idp):
    faux, fournisseur = idp
    # Inconnu : refusé par défaut.
    faux.sujet = {"sub": "id-zz", "preferred_username": "zz", "email": "zz@exemple.test", "email_verified": True,
                  "name": "Zoé Z"}
    c = _client_oidc(base, fournisseur())
    state, code = _partir(c, faux)
    r = c.get("/connexion/oidc/retour", params={"state": state, "code": code})
    assert r.status_code == 401 and "zz inconnu de tableau" in r.text
    # Création activée : l'utilisateur naît sans rôle (aucun droit), au journal sous l'acteur « oidc ».
    c = _client_oidc(base, fournisseur(creer=True))
    state, code = _partir(c, faux)
    assert c.get("/connexion/oidc/retour", params={"state": state, "code": code}).status_code == 200
    with ouvrir_session(base, "lecture") as s:
        zz = utilisateur_par_identifiant(s, "zz")
        assert zz.nom == "Zoé Z" and zz.courriel == "zz@exemple.test" and zz.affectations == [] and zz.cree_par == "oidc"
    assert c.get("/profils/demo/projets").json() == []  # aucun projet lisible
    # Par courriel vérifié : pb a ce courriel ; un courriel non vérifié ne suffit pas.
    with ouvrir_session(base, "dr") as s:
        utilisateur_par_identifiant(s, "pb").courriel = "Paul@Exemple.test"
        s.commit()
    faux.sujet = {"sub": "id-pb", "preferred_username": "paul.b", "email": "paul@exemple.test", "email_verified": True}
    c = _client_oidc(base, fournisseur(correspondance="courriel"))
    state, code = _partir(c, faux)
    assert c.get("/connexion/oidc/retour", params={"state": state, "code": code}).status_code == 200
    assert c.get("/moi").json()["acteur"] == "pb"
    faux.sujet = faux.sujet | {"email_verified": False}
    c = _client_oidc(base, fournisseur(correspondance="courriel"))
    state, code = _partir(c, faux)
    r = c.get("/connexion/oidc/retour", params={"state": state, "code": code})
    assert r.status_code == 401 and "non vérifié" in r.text
    # Désactivé : refusé.
    with ouvrir_session(base, "dr") as s:
        utilisateur_par_identifiant(s, "pa").actif = False
        s.commit()
    faux.sujet = {"sub": "id-pa", "preferred_username": "pa"}
    c = _client_oidc(base, fournisseur())
    state, code = _partir(c, faux)
    r = c.get("/connexion/oidc/retour", params={"state": state, "code": code})
    assert r.status_code == 401 and "pa désactivé" in r.text


def test_oidc_lie_l_utilisateur_a_iss_et_sub(base, idp, capsys):
    """OIDC Core § 5.7 : la première connexion lie l'utilisateur à (iss, sub) ; ensuite il est retrouvé par ce
    couple, même si son `preferred_username` change ; un autre compte du fournisseur portant le même
    identifiant (ou le même courriel) est refusé."""
    faux, fournisseur = idp

    def connexion(f) -> tuple[int, str, str | None]:
        c = _client_oidc(base, f)
        state, code = _partir(c, faux)
        r = c.get("/connexion/oidc/retour", params={"state": state, "code": code})
        return r.status_code, r.text, c.get("/moi").json().get("acteur") if r.status_code == 200 else None

    f = fournisseur()
    faux.sujet = {"sub": "id-pa", "preferred_username": "pa"}
    assert connexion(f)[::2] == (200, "pa")
    with ouvrir_session(base, "lecture") as s:
        pa = utilisateur_par_identifiant(s, "pa")
        assert (pa.oidc_emetteur, pa.oidc_sujet) == (EMETTEUR, "id-pa")
    # Identifiant changé chez le fournisseur : même sub, même utilisateur.
    faux.sujet = {"sub": "id-pa", "preferred_username": "pia.autre"}
    assert connexion(f)[::2] == (200, "pa")
    # Autre compte du fournisseur qui prend l'identifiant pa : refusé.
    faux.sujet = {"sub": "id-usurpateur", "preferred_username": "pa"}
    statut, texte, _ = connexion(f)
    assert statut == 401 and "pa déjà lié à un autre compte" in texte and "delier-oidc pa" in texte
    # L'administrateur défait le lien (realm changé, compte recréé) : la connexion suivante relie pa au nouveau sub.
    from tableau.cli import main

    capsys.readouterr()
    assert main(["--db", _url(base), "--acteur", "dr", "utilisateur", "delier-oidc", "pa"]) == 0
    assert "lien OIDC de pa défait (émetteur" in capsys.readouterr().out
    assert main(["--db", _url(base), "--acteur", "dr", "utilisateur", "delier-oidc", "pa"]) == 0
    assert "pa n'est lié à aucun compte" in capsys.readouterr().out
    with ouvrir_session(base, "lecture") as s:
        pa = utilisateur_par_identifiant(s, "pa")
        assert (pa.oidc_emetteur, pa.oidc_sujet) == (None, None)
    assert connexion(f)[::2] == (200, "pa")
    with ouvrir_session(base, "lecture") as s:
        assert utilisateur_par_identifiant(s, "pa").oidc_sujet == "id-usurpateur"
    # Défaire est réservé à l'administration (pb n'a que des rôles de projet).
    assert main(["--db", _url(base), "--acteur", "pb", "utilisateur", "delier-oidc", "pa"]) != 0
    with ouvrir_session(base, "lecture") as s:
        assert utilisateur_par_identifiant(s, "pa").oidc_sujet == "id-usurpateur"
    # Par courriel : même règle ; un compte lié reste soumis au courriel vérifié.
    with ouvrir_session(base, "dr") as s:
        utilisateur_par_identifiant(s, "pb").courriel = "paul@exemple.test"
        s.commit()
    fc = fournisseur(correspondance="courriel")
    faux.sujet = {"sub": "id-pb", "email": "paul@exemple.test", "email_verified": True}
    assert connexion(fc)[::2] == (200, "pb")
    faux.sujet = {"sub": "id-autre", "email": "paul@exemple.test", "email_verified": True}
    statut, texte, _ = connexion(fc)
    assert statut == 401 and "pb déjà lié" in texte
    faux.sujet = {"sub": "id-pb", "email": "paul@exemple.test", "email_verified": False}
    statut, texte, _ = connexion(fc)
    assert statut == 401 and "non vérifié" in texte
    # Création activée : le compte créé naît lié.
    faux.sujet = {"sub": "id-nv", "preferred_username": "nv"}
    assert connexion(fournisseur(creer=True))[::2] == (200, "nv")
    with ouvrir_session(base, "lecture") as s:
        assert utilisateur_par_identifiant(s, "nv").oidc_sujet == "id-nv"


def test_oidc_configuration(monkeypatch, idp):
    from tableau.oidc import ConfigOIDC, ErreurOIDC, FournisseurOIDC, retour_sur

    faux, _ = idp
    monkeypatch.setenv("SECRET_ATELIER", "s3cret-x")
    config = ConfigOIDC.depuis_environnement(EMETTEUR + "/", CLIENT, "SECRET_ATELIER")
    assert config.emetteur == EMETTEUR and config.secret == "s3cret-x" and "s3cret-x" not in repr(config)
    monkeypatch.delenv("TABLEAU_OIDC_SECRET")
    assert ConfigOIDC.depuis_environnement(EMETTEUR, CLIENT).secret is None  # client public : PKCE seul
    with pytest.raises(ValueError, match="HTTPS"):
        ConfigOIDC(emetteur="http://idp.exemple.test", client=CLIENT)
    ConfigOIDC(emetteur="http://localhost:8080/realms/essai", client=CLIENT)  # hôte local : permis
    with pytest.raises(ValueError, match="openid"):
        ConfigOIDC(emetteur=EMETTEUR, client=CLIENT, portees="profile")
    # Découverte d'un autre émetteur : refusée.
    faux.obtenir = lambda url: {"issuer": "https://pirate.test", "authorization_endpoint": "https://pirate.test/a",
                                "token_endpoint": "https://pirate.test/t", "jwks_uri": "https://pirate.test/k"}
    with pytest.raises(ErreurOIDC, match="différent de l'émetteur configuré"):
        FournisseurOIDC(config, faux).demarrer("https://tableau.test/connexion/oidc/retour")
    # Retour après connexion : chemin local seulement (pas de renvoi ouvert vers un autre site).
    assert retour_sur("/editeur/#p=1") == "/editeur/#p=1"
    for mauvais in ("https://pirate.test/", "//pirate.test/x", "/\\pirate.test", None, "editeur"):
        assert retour_sur(mauvais) == "/editeur/"


def test_oidc_cli_exige_le_mot_de_passe(capsys, tmp_path, monkeypatch):
    """Erreur d'arguments dite avant d'ouvrir la base (revue du 21/11 b, n° 30) : ni `./tableau.db` créé, ni
    `TABLEAU_DB_URL` lu ; avec `--db`, la base désignée n'est pas créée non plus."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TABLEAU_DB_URL", f"sqlite:///{tmp_path / 'env.db'}")
    assert main(["api", "--oidc-emetteur", EMETTEUR, "--oidc-client", CLIENT]) == 2
    assert "mot_de_passe" in capsys.readouterr().err
    assert main(["--db", f"sqlite:///{tmp_path / 'b.db'}", "api", "--oidc-emetteur", EMETTEUR, "--oidc-client", CLIENT]) == 2
    assert sorted(p.name for p in tmp_path.iterdir()) == []
