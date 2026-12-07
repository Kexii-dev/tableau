"""Campagne de torture, phase 3 : sécurité de l'API (docs/torture/prompt-campagne.md).

Deux sortes de tests :

* les protections en place, vérifiées de bout en bout (ils doivent réussir) ;
* les défauts trouvés par la campagne (S1 à S6), d'abord marqués `xfail(strict=True)`, maintenant corrigés :
  ils vérifient le comportement attendu.

Lancement : `TABLEAU_TORTURE=1 uv run pytest tests/torture/test_securite_api.py -p no:xdist -q`.
"""

from __future__ import annotations

import json
import re
import threading
import time
import uuid

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy import select

from tableau.api import creer_app
from tableau.api_connexion import LIBRES
from tableau.db.acces import creer_utilisateur, regler_utilisateur, utilisateur_par_identifiant
from tableau.db.base import ouvrir_session
from tableau.db.connexions import definir_mot_de_passe
from tableau.db.modeles import Profil, Utilisateur

from ..test_droits_verrous import _preparer

MDP = {"dr": "essai-dr-0001", "pj": "essai-pj-0001", "lc": "essai-lc-0001", "nx": "essai-nx-0001"}
CSRF = {"X-Tableau": "1"}
COURRIEL_DR = "dr.secret@exemple.test"
METHODES_ECRITURE = {"POST", "PUT", "PATCH", "DELETE"}


def _url(fabrique) -> str:
    return fabrique.kw["bind"].url.render_as_string(hide_password=False)


@pytest.fixture
def base(fabrique):
    """Projet P1 ; dr administrateur (gestion des droits active), pj projeteur, lc lecteur, nx sans rôle."""
    with ouvrir_session(fabrique, "ancien") as s:
        _preparer(s)
        comptes = [creer_utilisateur(s, "dr", "David R", "DR", courriel=COURRIEL_DR, roles=["administrateur"]),
                   creer_utilisateur(s, "pj", "Paul J", "PJ", roles=["projeteur"]),
                   creer_utilisateur(s, "lc", "Léa C", "LC", roles=["lecteur"]),
                   creer_utilisateur(s, "nx", "Nina X", "NX", roles=[])]
        s.commit()
    with ouvrir_session(fabrique, "dr") as s:
        for u in comptes:
            definir_mot_de_passe(s, s.get(Utilisateur, u.id), MDP[u.identifiant])
        s.commit()
    return fabrique


def _connecte(app, qui: str) -> TestClient:
    c = TestClient(app)
    assert c.post("/connexion", json={"identifiant": qui, "mot_de_passe": MDP[qui]}).status_code == 200
    return c


def _chemin(route: APIRoute) -> str:
    """Chemin concret d'une route : `code` → le profil de démonstration, le reste → un identifiant quelconque."""
    def valeur(m: re.Match) -> str:
        nom = m.group(1).split(":")[0]
        return "demo" if nom == "code" else str(uuid.uuid4())

    return re.sub(r"\{([^}]+)\}", valeur, route.path)


def _routes_ecriture(app) -> list[tuple[str, str, APIRoute]]:
    return [(m, _chemin(r), r) for r in app.routes if isinstance(r, APIRoute)
            for m in sorted(r.methods & METHODES_ECRITURE)]


def _dependances(dependant, acc=None) -> set[str]:
    acc = set() if acc is None else acc
    for d in dependant.dependencies:
        acc.add(getattr(d.call, "__name__", ""))
        _dependances(d, acc)
    return acc


# --- protections en place ---------------------------------------------------------------------------------


def test_toute_ecriture_exige_une_session_en_mode_mot_de_passe(base):
    """Chaque route POST/PUT/PATCH/DELETE (atelier, imports de fichiers, verrous, administration compris), appelée
    avec l'en-tête CSRF mais sans cookie ni jeton, répond 401 ; seules `/connexion` (et les routes libres) passent."""
    app = creer_app(_url(base), ecriture=True, authentification="mot_de_passe")
    anonyme = TestClient(app)
    routes = _routes_ecriture(app)
    assert len(routes) > 100
    fautives = []
    for methode, chemin, route in routes:
        if route.path in LIBRES:
            continue
        r = anonyme.request(methode, chemin, content=b"{}", headers=CSRF | {"Content-Type": "application/json"})
        if r.status_code != 401:
            fautives.append((methode, route.path, r.status_code))
    assert fautives == []
    # un jeton inventé ne vaut pas mieux
    faux = {"Authorization": "Bearer " + "A" * 43}
    for methode, chemin, route in routes[:20]:
        if route.path not in LIBRES:
            assert anonyme.request(methode, chemin, json={}, headers=faux).status_code == 401, route.path


def test_serveur_en_lecture_seule_refuse_toute_ecriture(base):
    """Sans `--ecriture`, toute route qui prend la session d'écriture répond 403, même pour un administrateur."""
    app = creer_app(_url(base), ecriture=False, authentification="mot_de_passe")
    dr = _connecte(app, "dr")
    fautives = []
    for methode, chemin, route in _routes_ecriture(app):
        if "ecrire" not in _dependances(route.dependant) and route.endpoint.__name__ != "points_pose":
            continue
        r = dr.request(methode, chemin, content=b"{}", headers={"Content-Type": "application/json"})
        if r.status_code != 403:
            fautives.append((methode, route.path, r.status_code))
    assert fautives == []


def test_routes_post_sans_session_d_ecriture_sont_sans_effet():
    """Inventaire : les seules routes d'écriture HTTP qui ne prennent pas la session d'écriture sont des calculs sans
    effet (aperçus de l'atelier, extrait du presse-papiers, points de pose). Une nouvelle route POST oubliée en
    lecture ferait échouer ce test."""
    app = creer_app("sqlite://", acteur="x", ecriture=True)
    hors = {r.endpoint.__name__ for m, _, r in _routes_ecriture(app) if "ecrire" not in _dependances(r.dependant)}
    assert hors == {"points_pose", "extrait_page", "apercu", "valider", "importer", "modele"}


def test_csrf_et_dns_rebinding_en_mode_aucune(base):
    """Revue du 21/11, n° 7 : en mode `aucune`, un POST `text/plain` d'un autre site (sans `X-Tableau`) est refusé,
    et un nom d'hôte étranger qui pointerait vers 127.0.0.1 (DNS rebinding) ne lit rien."""
    app = creer_app(_url(base), acteur="pj", ecriture=True)
    c = TestClient(app)
    c.headers.pop("X-Tableau")
    simple = {"Content-Type": "text/plain"}
    assert c.post("/profils/demo/projets.xml", content=b"<projet/>", headers=simple).status_code == 403
    assert c.post("/profils/demo/projets.xml", content=b"<projet/>",
                  headers=simple | {"Origin": "http://localhost.pirate.test"}).status_code == 403
    for hote in ("pirate.test", "localhost.pirate.test", "127.0.0.1.nip.io", "localhost:8000@pirate.test"):
        r = TestClient(app, base_url=f"http://{hote}").get("/profils/demo/projets")
        assert r.status_code == 400, hote
    r = TestClient(app, base_url="http://x").get("/profils/demo/projets", headers={"Host": ""})
    assert r.status_code == 400


def test_pas_de_traversee_de_chemin(base, copie_demo):
    """Fichiers servis ou écrits d'après un nom venu de la requête : guide, éditeur statique, projets de base,
    fiche d'article de l'atelier. Aucun ne sort de son dossier. Le profil pointe sur une copie : une écriture admise
    ne touche jamais `exemples/profil-demo` du dépôt."""
    with ouvrir_session(base, "dr") as s:
        s.scalar(select(Profil).where(Profil.code == "demo")).dossier = str(copie_demo)
        s.commit()
    app = creer_app(_url(base), acteur="dr", ecriture=True)
    c = TestClient(app)
    marqueur = "[project]"  # contenu de pyproject.toml
    for chemin in ("/guide/images/..%2F..%2F..%2Fpyproject.toml", "/guide/..%2F..%2Fpyproject.toml",
                   "/editeur/..%2F..%2F..%2Fpyproject.toml", "/editeur/%2e%2e/%2e%2e/%2e%2e/pyproject.toml",
                   "/profils/demo/atelier/articles/..%2F..%2F..%2Fpyproject.toml"):
        r = c.get(chemin)
        assert r.status_code in (400, 404), (chemin, r.status_code)
        assert marqueur not in r.text
    r = c.post("/profils/demo/projets_base/..%2F..%2Fpyproject", json={"code": "PX"})
    assert r.status_code in (404, 422) and marqueur not in r.text
    with ouvrir_session(base, "lecture") as s:
        from ..test_droits_verrous import _projet

        projet = str(_projet(s).id)
    for nom in ("../evade", "a/b", "/tmp/x", "x\\y", "../../x"):
        r = c.post(f"/projets/{projet}/projet_base", json={"nom": nom})
        assert r.status_code == 422, (nom, r.status_code, r.text)
    # « . », « .. » et un saut de ligne final sont refusés (`NOM`, projets_base.py) : plus de fichier « ...xml »
    for nom in (".", "..", "x\n"):
        r = c.post(f"/projets/{projet}/projet_base", json={"nom": nom})
        assert r.status_code == 422, (nom, r.status_code, r.text)
    assert not (copie_demo / "projets_base" / "...xml").exists()
    assert not (copie_demo / "evade.xml").exists() and not (copie_demo.parent / "evade.xml").exists()


def test_erreur_interne_sans_trace_ni_chemin(base):
    """Une erreur non prévue (500) ne renvoie ni trace Python ni chemin du serveur."""
    app = creer_app(_url(base), acteur="dr", ecriture=True)

    @app.get("/__torture_panne")
    def panne():
        raise RuntimeError("panne /home/secret/chemin.py")

    r = TestClient(app, raise_server_exceptions=False).get("/__torture_panne")
    assert r.status_code == 500
    assert "Traceback" not in r.text and "/home/" not in r.text and "RuntimeError" not in r.text


# --- défauts corrigés (S1 à S6 de docs/torture/securite.md, ex-xfail strict) ------------------------------


def test_liste_des_utilisateurs_reservee_a_l_administration(base):
    app = creer_app(_url(base), ecriture=True, authentification="mot_de_passe")
    nx = _connecte(app, "nx")  # compte sans aucun rôle
    r = nx.get("/utilisateurs")
    assert r.status_code == 403 or COURRIEL_DR not in r.text


def test_flux_sse_coupe_pour_un_compte_desactive(base):
    from tableau.db import evenements

    app = creer_app(_url(base), ecriture=True, authentification="mot_de_passe")
    pj, lc = _connecte(app, "pj"), _connecte(app, "lc")
    projet = pj.get("/profils/demo/projets").json()[0]["id"]
    page = pj.get(f"/projets/{projet}/schema").json()["pages"][0]["id"]
    avant = evenements.DIFFUSEUR.abonnes(projet)
    recus: list[str] = []

    def ecouter():
        with lc.stream("GET", f"/projets/{projet}/evenements", params={"limite": 2}) as r:
            recus.extend(l[7:] for l in r.iter_lines() if l.startswith("event: "))

    fil = threading.Thread(target=ecouter, daemon=True)
    fil.start()
    fin = time.monotonic() + 10
    while evenements.DIFFUSEUR.abonnes(projet) <= avant:
        assert time.monotonic() < fin
        time.sleep(0.02)
    with ouvrir_session(base, "dr") as s:  # lc désactivée : ses sessions sont fermées
        regler_utilisateur(s, utilisateur_par_identifiant(s, "lc"), actif=False)
        s.commit()
    assert lc.get("/moi").status_code == 401  # le reste de l'API la refuse déjà
    for i in range(2):
        r = pj.post(f"/pages/{page}/objets", json={"type": "texte", "x": 5 + i, "y": 5, "contenu": f"secret {i}"},
                    headers=CSRF)
        assert r.status_code == 200
    fil.join(20)
    assert "modification" not in recus, recus


def test_acteur_inconnu_ne_lit_pas_plus_qu_un_compte_sans_role(base):
    sans_role = TestClient(creer_app(_url(base), acteur="nx")).get("/profils/demo/projets").json()
    inconnu = TestClient(creer_app(_url(base), acteur="personne")).get("/profils/demo/projets").json()
    assert sans_role == []
    assert inconnu == sans_role


def test_demandes_oidc_bornees_en_memoire():
    from tableau.oidc import ConfigOIDC, FournisseurOIDC

    emetteur = "https://idp.exemple.test/realms/atelier"

    class Transport:
        def obtenir(self, url):
            return {"issuer": emetteur, "authorization_endpoint": emetteur + "/auth",
                    "token_endpoint": emetteur + "/token", "jwks_uri": emetteur + "/certs"}

    f = FournisseurOIDC(ConfigOIDC(emetteur=emetteur, client="tableau"), Transport())
    for _ in range(3000):  # 3000 visites anonymes de /connexion/oidc en moins de 10 minutes
        f.demarrer("https://tableau.test/connexion/oidc/retour")
    assert len(f._demandes) < 3000  # noqa: SLF001


def test_atelier_ne_revele_pas_le_chemin_du_profil(base):
    secret = "/srv/interne/profils-secrets/demo"
    with ouvrir_session(base, "dr") as s:
        s.scalar(select(Profil).where(Profil.code == "demo")).dossier = secret
        s.commit()
    app = creer_app(_url(base), ecriture=True, authentification="mot_de_passe")
    r = _connecte(app, "nx").get("/profils/demo/atelier")
    assert r.status_code == 200
    assert "/srv/interne" not in r.text, r.json()["raison"]


def test_textes_csv_code_de_projet_unicode(base):
    from tableau.db.depot_projets import creer_projet

    with ouvrir_session(base, "dr") as s:
        creer_projet(s, "demo", "P€1", "Projet euro")
        s.commit()
    c = TestClient(creer_app(_url(base), acteur="dr"), raise_server_exceptions=False)
    r = c.get("/profils/demo/projets/P€1/textes.csv")
    assert r.status_code == 200


def test_entete_x_tableau_constats_reste_du_json(base):
    """Contrôle : l'en-tête des constats en ligne est du JSON (sa taille n'est pas bornée, revue du 21/11 basses ;
    non démontré ici faute de projet produisant des milliers de constats)."""
    app = creer_app(_url(base), ecriture=True, authentification="mot_de_passe")
    pj = _connecte(app, "pj")
    projet = pj.get("/profils/demo/projets").json()[0]["id"]
    page = pj.get(f"/projets/{projet}/schema").json()["pages"][0]["id"]
    r = pj.post(f"/pages/{page}/objets", json={"type": "texte", "x": 1, "y": 1, "contenu": "x"}, headers=CSRF)
    assert r.status_code == 200 and isinstance(json.loads(r.headers["x-tableau-constats"]), list)
