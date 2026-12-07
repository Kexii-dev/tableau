"""Authentification réseau : chaque requête porte son utilisateur, comme la connexion d'EPLAN."""

from __future__ import annotations

import io
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from tableau.api import creer_app
from tableau.api_connexion import COOKIE, Garde
from tableau.cli import main
from tableau.db.acces import creer_utilisateur, regler_utilisateur, utilisateur_par_identifiant
from tableau.db.base import maintenant, ouvrir_session
from tableau.db.connexions import (
    LimiteurEssais,
    MESSAGE_ECHEC,
    ErreurConnexion,
    authentifier,
    definir_mot_de_passe,
    hacher,
    ouvrir,
    resoudre,
    revoquer,
    sessions,
    verifier_hachage,
)
from tableau.db.depot_schemas import page_par_nom
from tableau.db.modeles import Journal, SessionConnexion, Utilisateur, Verrou

from .test_droits_verrous import _preparer

MDP_DR, MDP_PJ = "essai-dr-0001", "essai-pj-0001"
CSRF = {"X-Tableau": "1"}


def test_hachage_scrypt_sale_et_parametre():
    h1, h2 = hacher("un mot de passe"), hacher("un mot de passe")
    assert h1 != h2 and h1.startswith("scrypt$16384$8$1$") and "un mot de passe" not in h1
    assert verifier_hachage("un mot de passe", h1) and verifier_hachage("un mot de passe", h2)
    assert not verifier_hachage("un autre", h1)
    assert not verifier_hachage("x", None) and not verifier_hachage("x", "md5$abc") and not verifier_hachage("x", "n'importe")


def test_limiteur_essais():
    lim = LimiteurEssais(maximum=3, fenetre=60)
    for _ in range(3):
        assert not lim.bloque("DR")
        lim.echec("dr")
    assert lim.bloque("dr") and lim.bloque("DR")
    lim.reussite("dr")
    assert not lim.bloque("dr")


def test_limiteur_par_adresse_sans_blocage_a_distance():
    lim = LimiteurEssais(maximum=3, fenetre=60, maximum_adresse=5)
    for _ in range(3):
        lim.echec("dr", "203.0.113.9")
    assert lim.bloque("dr", "203.0.113.9")
    assert not lim.bloque("dr", "192.0.2.1")  # l'administrateur, depuis son poste, n'est pas bloqué
    lim.echec("pa", "203.0.113.9")
    lim.echec("pb", "203.0.113.9")
    assert lim.bloque("pc", "203.0.113.9")  # l'adresse a trop essayé, tous identifiants confondus
    lim.reussite("dr", "203.0.113.9")
    assert lim.bloque("dr", "203.0.113.9")  # une réussite n'efface pas le compteur de l'adresse


def test_limiteur_borne():
    lim = LimiteurEssais(maximum=3, fenetre=60, maximum_adresse=1000, capacite=50)
    for i in range(500):
        lim.echec(f"u{i}" + "x" * 1000, f"198.51.100.{i % 7}")
    assert len(lim._couples) <= 50 and len(lim._adresses) <= 50
    assert all(len(v) <= 3 for v in lim._couples.values()) and all(len(v) <= 1000 for v in lim._adresses.values())
    assert all(len(k[0]) <= 200 for k in lim._couples)


def _url(fabrique) -> str:
    return fabrique.kw["bind"].url.render_as_string(hide_password=False)


@pytest.fixture
def base(fabrique):
    """Projet de démonstration, un administrateur (dr) et un projeteur (pj) avec mot de passe."""
    with ouvrir_session(fabrique, "ancien") as s:
        p = _preparer(s)
        dr = creer_utilisateur(s, "dr", "David R", "DR", roles=["administrateur"])
        pj = creer_utilisateur(s, "pj", "Paul J", "PJ", roles=["projeteur"])
        s.commit()
    with ouvrir_session(fabrique, "dr") as s:
        definir_mot_de_passe(s, s.get(Utilisateur, dr.id), MDP_DR)
        definir_mot_de_passe(s, s.get(Utilisateur, pj.id), MDP_PJ)
        s.commit()
        p = s.merge(p)
        return fabrique, str(p.id), str(page_par_nom(s, p, "=A1+S01&EFS/1").id)


def test_mot_de_passe_jamais_au_journal(base):
    fabrique, _, _ = base
    with ouvrir_session(fabrique, "lecture") as s:
        u = utilisateur_par_identifiant(s, "pj")
        assert u.mot_de_passe.startswith("scrypt$")
        entrees = s.scalars(select(Journal).where(Journal.entite == "utilisateur", Journal.entite_id == str(u.id))).all()
        assert any(e.action == "modification" and e.acteur == "dr" for e in entrees)  # le changement est tracé…
        for e in entrees:  # … mais ni le mot de passe ni son hachage
            texte = repr(e.avant) + repr(e.apres)
            assert "mot_de_passe" not in texte and MDP_PJ not in texte and "scrypt" not in texte
        with pytest.raises(ErreurConnexion, match="trop court"):
            definir_mot_de_passe(s, u, "court")


def test_definir_mot_de_passe_exige_l_administration(base):
    fabrique, _, _ = base
    from tableau.db.acces import ErreurDroit

    with ouvrir_session(fabrique, "pj") as s, pytest.raises(ErreurDroit):
        definir_mot_de_passe(s, utilisateur_par_identifiant(s, "pj"), "nouveau-mdp-01")


def test_sessions_en_base(base):
    fabrique, _, _ = base
    with ouvrir_session(fabrique, "connexion") as s:
        assert authentifier(s, "pj", "mauvais") is None and authentifier(s, "inconnu", MDP_PJ) is None
        u = authentifier(s, "pj", MDP_PJ)
        jeton, sc = ouvrir(s, u, adresse="127.0.0.1")
        assert sc.empreinte != jeton and len(sc.empreinte) == 64  # seule l'empreinte est gardée
        assert resoudre(s, jeton).utilisateur.identifiant == "pj" and resoudre(s, "faux") is None
        jeton_court, court = ouvrir(s, u, duree=timedelta(seconds=-1))
        assert resoudre(s, jeton_court) is None and s.get(SessionConnexion, court.id) is None  # expirée : effacée
        s.commit()
    with ouvrir_session(fabrique, "pj") as s, pytest.raises(Exception, match="administration"):
        revoquer(s, identifiant="pj")
    with ouvrir_session(fabrique, "dr") as s:
        assert [o.identifiant for o in sessions(s)] == ["pj"]
        assert revoquer(s, sessions(s)[0].id[:8]) == 1 and resoudre(s, jeton) is None


# --- API ---------------------------------------------------------------------------


def _client(fabrique, **options) -> TestClient:
    return TestClient(creer_app(_url(fabrique), ecriture=True, authentification="mot_de_passe", **options))


def _connecter(c: TestClient, identifiant: str, mdp: str):
    return c.post("/connexion", json={"identifiant": identifiant, "mot_de_passe": mdp})


def test_connexion_cookie_et_moi(base):
    fabrique, projet, _ = base
    c = _client(fabrique)
    assert c.get("/sante").status_code == 200  # ouverte
    assert c.get("/editeur/").status_code == 200  # l'éditeur s'affiche, et demande la connexion
    r = c.get("/profils")
    assert r.status_code == 401 and r.headers["www-authenticate"] == "Bearer"
    r = _connecter(c, "pj", MDP_PJ)
    assert r.status_code == 200 and r.json()["identifiant"] == "pj" and "jeton" not in r.json()
    cookie = r.headers["set-cookie"]
    assert cookie.startswith(f"{COOKIE}=") and "HttpOnly" in cookie and "samesite=strict" in cookie.lower()
    assert "secure" not in cookie.lower()  # requête en HTTP
    assert c.get("/moi").json()["acteur"] == "pj"
    config = c.get("/config").json()
    assert config["acteur"] == "pj" and "projet.ecrire" in config["droits"]
    assert c.get("/moi").json()["authentification"] == "mot_de_passe"
    assert c.get(f"/projets/{projet}/schema").status_code == 200
    assert c.post("/deconnexion", headers=CSRF).json() == {"ferme": True}
    assert c.get("/moi").status_code == 401


def test_cookie_secure_en_https_ou_sur_option(base):
    fabrique, _, _ = base
    https = TestClient(creer_app(_url(fabrique), authentification="mot_de_passe", hotes=["tableau.test"]),
                       base_url="https://tableau.test")
    assert "secure" in _connecter(https, "pj", MDP_PJ).headers["set-cookie"].lower()
    force = _client(fabrique, cookie_securise=True)
    assert "secure" in _connecter(force, "pj", MDP_PJ).headers["set-cookie"].lower()


def test_refus_identique_et_limitation(base):
    fabrique, _, _ = base
    c = _client(fabrique)
    inconnu, mauvais = _connecter(c, "personne", MDP_PJ), _connecter(c, "pj", "mauvais-mdp")
    assert inconnu.status_code == mauvais.status_code == 401
    assert inconnu.json() == mauvais.json() == {"detail": MESSAGE_ECHEC}
    for _ in range(4):
        _connecter(c, "pj", "mauvais-mdp")
    r = _connecter(c, "pj", MDP_PJ)  # bloqué, même avec le bon mot de passe
    assert r.status_code == 429
    assert _connecter(c, "dr", MDP_DR).status_code == 200  # par identifiant : dr n'est pas touché
    assert _connecter(c, "personne", "x").status_code == 401
    assert c.post("/connexion", json={"identifiant": "pj"}).status_code == 422


def test_pas_de_blocage_a_distance(base):
    """Cinq essais anonymes faux sur « dr » bloquaient l'administrateur à vie (blocage par identifiant seul)."""
    fabrique, _, _ = base
    app = creer_app(_url(fabrique), ecriture=True, authentification="mot_de_passe")
    attaquant = TestClient(app, client=("203.0.113.9", 4000))
    poste = TestClient(app, client=("192.0.2.1", 4000))
    for _ in range(5):
        assert _connecter(attaquant, "dr", "mauvais-mdp").status_code == 401
    assert _connecter(attaquant, "dr", MDP_DR).status_code == 429  # l'attaquant reste bloqué sur dr
    assert _connecter(poste, "dr", MDP_DR).status_code == 200
    for i in range(15):  # l'adresse est freinée aussi, tous identifiants confondus
        _connecter(attaquant, f"inconnu{i}", "x")
    assert _connecter(attaquant, "pj", MDP_PJ).status_code == 429
    assert _connecter(poste, "pj", MDP_PJ).status_code == 200


def test_jeton_bearer_pour_les_scripts(base):
    fabrique, projet, _ = base
    c = _client(fabrique)
    r = c.post("/connexion", json={"identifiant": "pj", "mot_de_passe": MDP_PJ, "cookie": False})
    assert "set-cookie" not in r.headers
    jeton = r.json()["jeton"]
    script = _client(fabrique)
    entete = {"Authorization": f"Bearer {jeton}"}
    assert script.get("/moi", headers=entete).json()["acteur"] == "pj"
    # pas d'en-tête CSRF exigé par jeton Bearer
    r = script.post(f"/projets/{projet}/pages", json={"numero": "41", "structure": "=A1+S01&EFS"}, headers=entete)
    assert r.status_code == 200
    assert script.get("/moi", headers={"Authorization": "Bearer faux"}).status_code == 401


def test_csrf_sur_les_ecritures_par_cookie(base):
    fabrique, projet, _ = base
    c = _client(fabrique)
    _connecter(c, "pj", MDP_PJ)
    c.headers.pop("X-Tableau")  # le client de test l'envoie comme l'éditeur : ici, on l'ôte
    corps = {"numero": "42", "structure": "=A1+S01&EFS"}
    r = c.post(f"/projets/{projet}/pages", json=corps)
    assert r.status_code == 403 and "X-Tableau" in r.json()["detail"]
    assert c.post(f"/projets/{projet}/pages", json=corps, headers=CSRF).status_code == 200
    assert c.get("/config").status_code == 200  # la lecture n'en a pas besoin
    # Connexion forcée par un autre site (login CSRF) : refusée aussi.
    assert c.post("/connexion", json={"identifiant": "pj", "mot_de_passe": MDP_PJ},
                  headers={"Origin": "https://pirate.test"}).status_code == 403


def test_csrf_en_mode_aucune(base):
    """Sans authentification, l'acteur déclaré au lancement écrit : une page d'un autre site visitée par
    l'utilisateur ne doit pas pouvoir écrire en son nom (formulaire, ou `fetch` « no-cors » en text/plain qui
    n'ajoute aucun en-tête). Il faut `X-Tableau`, une origine du même hôte, ou un jeton Bearer."""
    fabrique, projet, _ = base
    c = TestClient(creer_app(_url(fabrique), acteur="pj", ecriture=True))
    c.headers.pop("X-Tableau")
    corps = {"numero": "45", "structure": "=A1+S01&EFS"}
    simple = {"Content-Type": "text/plain"}
    r = c.post("/profils/demo/projets.xml", content=b"<projet/>", headers=simple)
    assert r.status_code == 403 and "X-Tableau" in r.json()["detail"]
    r = c.post(f"/projets/{projet}/pages", json=corps, headers={"Origin": "https://pirate.test"})
    assert r.status_code == 403
    assert c.delete(f"/projets/{projet}", headers={"Origin": "null"}).status_code == 403
    assert c.get("/profils").status_code == 200  # la lecture reste libre
    # Même hôte (formulaire de l'éditeur lui-même), en-tête X-Tableau ou jeton Bearer : acceptés.
    assert c.post(f"/projets/{projet}/pages", json=corps, headers={"Origin": "http://localhost"}).status_code == 200
    corps["numero"] = "46"
    assert c.post(f"/projets/{projet}/pages", json=corps, headers=CSRF).status_code == 200
    corps["numero"] = "47"
    assert c.post(f"/projets/{projet}/pages", json=corps, headers={"Authorization": "Bearer x"}).status_code == 200


def test_entete_host_controle(base):
    """DNS rebinding : un nom quelconque qui pointerait vers 127.0.0.1 est refusé ; seuls les hôtes locaux,
    l'hôte d'écoute et ceux ajoutés (`--hote-autorise`) sont servis."""
    from tableau.api_connexion import hotes_autorises, nom_hote

    fabrique, _, _ = base
    app = creer_app(_url(fabrique), acteur="pj")
    for hote in ("localhost:8000", "127.0.0.1:8000", "[::1]:8000", "LOCALHOST"):
        assert TestClient(app, base_url=f"http://{hote}").get("/profils").status_code == 200, hote
    for hote in ("pirate.test", "testserver", "127.0.0.1.pirate.test:8000"):
        r = TestClient(app, base_url=f"http://{hote}").get("/profils")
        assert r.status_code == 400 and "non autorisé" in r.json()["detail"], hote
    publique = creer_app(_url(fabrique), acteur="pj", hotes=["tableau.exemple.ch", "192.168.1.20"])
    assert TestClient(publique, base_url="https://tableau.exemple.ch").get("/profils").status_code == 200
    assert TestClient(publique, base_url="http://192.168.1.20:8000").get("/profils").status_code == 200
    assert TestClient(publique, base_url="http://localhost").get("/profils").status_code == 200
    assert TestClient(publique, base_url="https://pirate.test").get("/profils").status_code == 400
    assert TestClient(creer_app(_url(fabrique), hotes=["*"]), base_url="http://nimporte.test").get("/profils").status_code == 200
    assert nom_hote("[::1]:8000") == "[::1]" and nom_hote("::1") == "[::1]" and nom_hote("Exemple.CH.:443") == "exemple.ch"
    assert hotes_autorises(["0.0.0.0", " "]) >= {"localhost", "127.0.0.1", "[::1]"}


def test_expiration_inactif_et_revocation(base):
    fabrique, _, _ = base
    c = _client(fabrique)
    _connecter(c, "pj", MDP_PJ)
    assert c.get("/moi").status_code == 200
    with ouvrir_session(fabrique, "test") as s:  # expiration
        for sc in s.scalars(select(SessionConnexion)):
            sc.expire_le = maintenant() - timedelta(minutes=1)
        s.commit()
    r = c.get("/moi")
    assert r.status_code == 401 and "expirée" in r.json()["detail"]

    _connecter(c, "pj", MDP_PJ)
    with ouvrir_session(fabrique, "dr") as s:  # utilisateur désactivé
        regler_utilisateur(s, utilisateur_par_identifiant(s, "pj"), actif=False)
        s.commit()
    assert c.get("/moi").status_code == 401
    assert _connecter(c, "pj", MDP_PJ).json() == {"detail": MESSAGE_ECHEC}  # même message
    with ouvrir_session(fabrique, "dr") as s:
        regler_utilisateur(s, utilisateur_par_identifiant(s, "pj"), actif=True)
        s.commit()

    _connecter(c, "pj", MDP_PJ)
    assert c.get("/moi").status_code == 200
    with ouvrir_session(fabrique, "dr") as s:  # révocation
        assert revoquer(s, identifiant="pj") == 1
        s.commit()
    assert c.get("/moi").status_code == 401


def test_acteur_de_la_requete_au_journal_et_aux_verrous(base):
    fabrique, projet, page = base
    pj, dr = _client(fabrique), _client(fabrique)
    _connecter(pj, "pj", MDP_PJ)
    _connecter(dr, "dr", MDP_DR)
    # même application, deux utilisateurs : chacun agit sous son nom
    app = creer_app(_url(fabrique), ecriture=True, authentification="mot_de_passe")
    a, b = TestClient(app), TestClient(app)
    _connecter(a, "pj", MDP_PJ)
    _connecter(b, "dr", MDP_DR)
    v = a.post(f"/pages/{page}/verrou", json={"duree": 10}, headers=CSRF).json()
    assert v["detenteur"] == "pj"
    r = b.post(f"/pages/{page}/objets", json={"type": "texte", "x": 5, "y": 5, "contenu": "non"}, headers=CSRF)
    assert r.status_code == 409
    vue = next(x for x in b.get(f"/projets/{projet}/schema").json()["pages"] if x["id"] == page)
    assert vue["verrou"]["detenteur"] == "pj" and vue["verrou"]["a_moi"] is False
    ok = a.post(f"/pages/{page}/objets", json={"type": "texte", "x": 5, "y": 5, "contenu": "oui"}, headers=CSRF)
    assert ok.status_code == 200
    with ouvrir_session(fabrique, "lecture") as s:
        entree = s.scalar(select(Journal).where(Journal.entite_id == ok.json()["id"]))
        assert entree.acteur == "pj"
        assert s.scalar(select(Verrou)).detenteur == "pj"
    assert a.delete(f"/pages/{page}/verrou", headers=CSRF).json() == {"rendus": 1}


def test_droits_de_l_utilisateur_connecte(base):
    fabrique, projet, _ = base
    with ouvrir_session(fabrique, "dr") as s:
        creer_utilisateur(s, "lc", "Lea C", roles=["lecteur"])
        definir_mot_de_passe(s, utilisateur_par_identifiant(s, "lc"), "essai-lc-0001")
        s.commit()
    c = _client(fabrique)
    _connecter(c, "lc", "essai-lc-0001")
    r = c.post(f"/projets/{projet}/pages", json={"numero": "43", "structure": "=A1+S01&EFS"}, headers=CSRF)
    assert r.status_code == 403 and r.json()["droit"] is True


def test_mode_aucune_inchange(base):
    fabrique, projet, _ = base
    c = TestClient(creer_app(_url(fabrique), acteur="pj", ecriture=True))
    assert c.get("/profils").status_code == 200
    assert c.get("/moi").json() == {"authentification": "aucune", "acteur": "pj",
                                    "utilisateur": {"identifiant": "pj", "nom": "Paul J", "initiales": "PJ"}}
    assert c.get("/config").json()["acteur"] == "pj"
    assert c.post(f"/projets/{projet}/pages", json={"numero": "44", "structure": "=A1+S01&EFS"}).status_code == 200
    assert c.post("/connexion", json={"identifiant": "pj", "mot_de_passe": MDP_PJ}).status_code in (404, 405)
    with pytest.raises(ValueError):
        Garde(fabrique, "mot_de_passe", acteur="pj")
    with pytest.raises(ValueError):
        Garde(fabrique, "ldap")


# --- ligne de commande -------------------------------------------------------------


def test_cli_mot_de_passe_et_sessions(url_base, capsys, monkeypatch):
    db = url_base  # SQLite et PostgreSQL (revue du 21/11 b, n° 32)
    assert main(["--db", db, "db", "migrer"]) == 0
    assert main(["--db", db, "--acteur", "cli", "utilisateur", "ajouter", "dr", "--role", "administrateur"]) == 0
    monkeypatch.setattr("sys.stdin", io.StringIO("essai-cli-0001\n"))
    assert main(["--db", db, "--acteur", "dr", "utilisateur", "mot-de-passe", "dr", "--stdin"]) == 0
    saisies = iter(["essai-cli-0002", "essai-cli-0002"])
    monkeypatch.setattr("getpass.getpass", lambda _invite="": next(saisies))
    assert main(["--db", db, "--acteur", "dr", "utilisateur", "mot-de-passe", "dr"]) == 0
    saisies = iter(["essai-cli-0003", "autre-chose-04"])
    assert main(["--db", db, "--acteur", "dr", "utilisateur", "mot-de-passe", "dr"]) == 1
    sortie = capsys.readouterr()
    assert "enregistré" in sortie.out and "essai-cli" not in sortie.out + sortie.err

    c = TestClient(creer_app(db, authentification="mot_de_passe"))
    assert _connecter(c, "dr", "essai-cli-0002").status_code == 200
    assert main(["--db", db, "session", "lister"]) == 0
    sortie = capsys.readouterr().out
    assert "dr" in sortie and "1 session(s)" in sortie
    assert main(["--db", db, "--acteur", "dr", "session", "revoquer", "--utilisateur", "dr"]) == 0
    assert "1 session(s) fermée(s)" in capsys.readouterr().out
    assert c.get("/moi").status_code == 401


def test_cli_api_refuse_les_options_incoherentes(tmp_path, capsys):
    pytest.importorskip("uvicorn")
    db = f"sqlite:///{tmp_path / 'cli-api.db'}"
    assert main(["--db", db, "--acteur", "dr", "api", "--authentification", "mot_de_passe"]) == 2
    assert main(["--db", db, "api", "--ecriture"]) == 2
    assert "--acteur" in capsys.readouterr().err
