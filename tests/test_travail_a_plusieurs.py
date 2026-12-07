"""Travail à plusieurs, comme EPLAN : verrou d'un appareil isolé, modifications signalées en direct."""

from __future__ import annotations

import asyncio
import json
import os
import threading
import time
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.db import evenements
from tableau.db.acces import ErreurDroit, creer_utilisateur
from tableau.db.base import ouvrir_session
from tableau.db.connexions import definir_mot_de_passe
from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, repere_structure
from tableau.db.depot_schemas import page_par_nom, placer
from tableau.db.modeles import Utilisateur
from tableau.db.projets import Appareil
from tableau.db.verrous import ErreurVerrou, liberer, nom_cible, prendre

from .test_droits_verrous import _preparer, _projet

MDP = {"dr": "essai-dr-0001", "pj": "essai-pj-0001", "lc": "essai-lc-0001", "nx": "essai-nx-0001"}
CSRF = {"X-Tableau": "1"}
PAGE = "=A1+S01&EFS/1"


@pytest.fixture
def base(fabrique):
    """Projet, une page, -K1 (relais), -X1 (bornier) ; dr administrateur, pj et lc projeteurs, nx sans rôle."""
    with ouvrir_session(fabrique, "ancien") as s:
        p = _preparer(s)
        ajouter_appareil(s, p, identifiant="-K1", structure="=A1+S01", article="volta:RL-24-1W")
        ajouter_bornes(s, ajouter_appareil(s, p, identifiant="-X1", structure="=A1+S01"), "acme:TB-2.5-GR", 2)
        utilisateurs = [creer_utilisateur(s, "dr", "David R", "DR", roles=["administrateur"]),
                        creer_utilisateur(s, "pj", "Paul J", "PJ", roles=["projeteur"]),
                        creer_utilisateur(s, "lc", "Léa C", "LC", roles=["projeteur"]),
                        creer_utilisateur(s, "nx", "Nina X", "NX", roles=[])]
        s.commit()
    with ouvrir_session(fabrique, "dr") as s:
        for u in utilisateurs:
            definir_mot_de_passe(s, s.get(Utilisateur, u.id), MDP[u.identifiant])
        s.commit()
    return fabrique


def _appareil(s, identifiant: str) -> Appareil:
    return next(a for a in _projet(s).appareils if a.identifiant == identifiant)


# --- verrou d'un appareil ---------------------------------------------------------------


def test_verrou_d_appareil_couvre_ses_fonctions_et_ses_representations(base):
    with ouvrir_session(base, "pj") as s:
        k1 = _appareil(s, "-K1")
        v = prendre(s, k1)
        assert (v.portee, v.cible_id, v.projet_id) == ("appareil", k1.id, k1.projet_id)
        assert nom_cible(s, "appareil", _appareil(s, "-X1").id) == "bornier =A1+S01-X1"
        assert nom_cible(s, "appareil", k1.id) == "appareil =A1+S01-K1"
        s.commit()
    with ouvrir_session(base, "lc") as s:
        k1 = _appareil(s, "-K1")
        k1.libelle = {"fr": "pas à moi"}
        with pytest.raises(ErreurVerrou, match="appareil =A1\\+S01-K1 verrouillé par pj") as exc:
            s.flush()
        assert exc.value.detenteur == "pj"
        s.rollback()
        f = _appareil(s, "-K1").fonctions[0]  # une fonction de l'appareil
        f.proprietes = {"x": 1}
        with pytest.raises(ErreurVerrou):
            s.flush()
        s.rollback()
        # par une page : poser un symbole de -K1 est refusé, un autre appareil reste libre
        page = page_par_nom(s, _projet(s), PAGE)
        with pytest.raises(ErreurVerrou):
            placer(s, page, next(f for f in _appareil(s, "-K1").fonctions if f.nom == "bobine"), 30, 40)
            s.flush()
        s.rollback()
        _appareil(s, "-X1").libelle = {"fr": "libre"}
        s.commit()
        with pytest.raises(ErreurVerrou, match="reprise"):
            prendre(s, _appareil(s, "-K1"))
    with ouvrir_session(base, "pj") as s:  # le détenteur écrit, y compris sur la page
        page = page_par_nom(s, _projet(s), PAGE)
        placer(s, page, next(f for f in _appareil(s, "-K1").fonctions if f.nom == "bobine"), 30, 40)
        _appareil(s, "-K1").libelle = {"fr": "à moi"}
        s.commit()
    with ouvrir_session(base, "lc") as s:  # déplacer le symbole posé : refusé aussi
        pl = page_par_nom(s, _projet(s), PAGE).placements[0]
        pl.x = 50
        with pytest.raises(ErreurVerrou):
            s.flush()


def test_expiration_reprise_et_reprise_forcee(base):
    with ouvrir_session(base, "pj") as s:
        prendre(s, _appareil(s, "-X1"), duree=timedelta(seconds=-1))  # déjà expiré : abandonné
        s.commit()
    with ouvrir_session(base, "lc") as s:
        v = prendre(s, _appareil(s, "-X1"))  # reprise sans rien forcer
        assert v.detenteur == "lc"
        s.commit()
    with ouvrir_session(base, "pj") as s:
        with pytest.raises(ErreurDroit, match="verrou.forcer"):
            prendre(s, _appareil(s, "-X1"), forcer=True)
        with pytest.raises(ErreurVerrou):
            liberer(s, _appareil(s, "-X1"))
    with ouvrir_session(base, "dr") as s:
        assert prendre(s, _appareil(s, "-X1"), forcer=True).detenteur == "dr"
        assert liberer(s, _appareil(s, "-X1"))
        s.commit()


# --- API --------------------------------------------------------------------------------


def _url(fabrique) -> str:
    return fabrique.kw["bind"].url.render_as_string(hide_password=False)


def _client(app, qui: str) -> TestClient:
    c = TestClient(app)
    assert c.post("/connexion", json={"identifiant": qui, "mot_de_passe": MDP[qui]}).status_code == 200
    return c


def _ids(c: TestClient) -> tuple[str, dict[str, str], str]:
    projet = c.get("/profils/demo/projets").json()[0]["id"]
    schema = c.get(f"/projets/{projet}/schema").json()
    return projet, {a["repere"]: a["id"] for a in schema["appareils"]}, schema["pages"][0]["id"]


def test_api_reservation_d_appareil_et_refus_409(base):
    app = creer_app(_url(base), ecriture=True, authentification="mot_de_passe")
    pj, lc = _client(app, "pj"), _client(app, "lc")
    projet, ap, _ = _ids(pj)
    x1 = ap["=A1+S01-X1"]
    assert pj.post(f"/appareils/{x1}/verrou", json={}, headers=CSRF).json()["detenteur"] == "pj"
    r = lc.post(f"/appareils/{x1}/verrou", json={}, headers=CSRF)
    assert r.status_code == 409 and r.json()["detenteur"] == "pj" and "bornier" in r.json()["detail"]
    vue = next(a for a in lc.get(f"/projets/{projet}/schema").json()["appareils"] if a["id"] == x1)
    assert vue["verrou"] == {"detenteur": "pj", "pris_le": vue["verrou"]["pris_le"], "a_moi": False}
    # éditeur de bornier : numéroter les bornes d'un bornier réservé par un autre est refusé
    r = lc.post(f"/appareils/{x1}/numeroter", json={"debut": 5}, headers=CSRF)
    assert r.status_code == 409 and r.json()["verrou"] is True
    assert pj.post(f"/appareils/{x1}/numeroter", json={"debut": 5}, headers=CSRF).status_code == 200
    assert lc.delete(f"/appareils/{x1}/verrou", headers=CSRF).status_code == 409
    assert pj.delete(f"/appareils/{x1}/verrou", headers=CSRF).json() == {"rendus": 1}
    assert lc.post(f"/appareils/{x1}/numeroter", json={"debut": 1}, headers=CSRF).status_code == 200


# --- événements -------------------------------------------------------------------------


def _recevoir(projet: str):
    """Abonnement sur une boucle à part ; `vider()` rend les événements reçus."""
    boucle = asyncio.new_event_loop()
    ab = evenements.DIFFUSEUR.abonner(projet, boucle)

    def vider() -> list[dict]:
        boucle.run_until_complete(asyncio.sleep(0.01))
        sortie = []
        while not ab.file.empty():
            sortie.append(ab.file.get_nowait())
        return sortie

    return ab, boucle, vider


def test_evenements_au_commit_seulement(base):
    with ouvrir_session(base, "lecture") as s:
        projet, k1 = str(_projet(s).id), _appareil(s, "-K1")
        page = page_par_nom(s, _projet(s), PAGE)
        k1_id, page_id = str(k1.id), str(page.id)
    ab, boucle, vider = _recevoir(projet)
    try:
        with ouvrir_session(base, "pj") as s:
            _appareil(s, "-K1").libelle = {"fr": "annulé"}
            s.flush()
            s.rollback()  # annulé : rien n'est signalé
            assert vider() == []
            s.info["client"] = "onglet-1"
            placer(s, page_par_nom(s, _projet(s), PAGE),
                   next(f for f in _appareil(s, "-K1").fonctions if f.nom == "bobine"), 30, 40)
            s.commit()
        (ev,) = vider()
        assert ev["type"] == "modification" and ev["auteur"] == "pj" and ev["client"] == "onglet-1"
        assert ev["projet"] == projet and ev["pages"] == [page_id] and k1_id in ev["appareils"]
        assert ev["objets"][0]["entite"] == "placement_symbole" and ev["nombre"] >= 1 and not ev["tronque"]
        with ouvrir_session(base, "lc") as s:  # verrou pris puis rendu
            prendre(s, _appareil(s, "-K1"))
            s.commit()
            liberer(s, _appareil(s, "-K1"))
            s.commit()
        pris, rendu = vider()
        assert (pris["type"], pris["portee"], pris["cible"], pris["detenteur"], pris["action"]) == \
            ("verrou", "appareil", k1_id, "lc", "pris")
        assert (rendu["action"], rendu["detenteur"], rendu["auteur"]) == ("rendu", None, "lc")
        evenements.DIFFUSEUR.publier({"type": "modification", "projet": "autre"})  # autre projet : filtré
        assert vider() == []
    finally:
        ab.fermer()
        boucle.close()
    assert evenements.DIFFUSEUR.abonnes(projet) == 0


def test_evenement_d_un_objet_de_projet_hors_page(base):
    """Repère de structure créé (ligne de commande, autre onglet) : signalé, comme les appareils."""
    with ouvrir_session(base, "lecture") as s:
        projet = str(_projet(s).id)
    ab, boucle, vider = _recevoir(projet)
    try:
        with ouvrir_session(base, "pj") as s:
            repere_structure(s, _projet(s), "=", "A9", "Essai")
            s.commit()
        (ev,) = vider()
        assert ev["type"] == "modification" and ev["projet"] == projet and ev["pages"] == []
    finally:
        ab.fermer()
        boucle.close()


def _attendre(condition, delai: float = 10.0) -> None:
    fin = time.monotonic() + delai
    while not condition():
        if time.monotonic() > fin:
            raise AssertionError("délai dépassé")
        time.sleep(0.02)


def test_flux_sse_recu_par_un_second_client(base):
    app = creer_app(_url(base), ecriture=True, authentification="mot_de_passe")
    pj, lc = _client(app, "pj"), _client(app, "lc")
    projet, ap, page = _ids(pj)
    assert TestClient(app).get(f"/projets/{projet}/evenements").status_code == 401  # même session que le reste
    assert _client(app, "nx").get(f"/projets/{projet}/evenements").status_code == 404  # sans projet.lire : projet inconnu pour lui
    assert lc.get("/projets/inconnu/evenements").status_code == 404
    avant = evenements.DIFFUSEUR.abonnes(projet)
    recus: list[tuple[str, dict]] = []
    entetes: dict = {}

    def ecouter():
        with lc.stream("GET", f"/projets/{projet}/evenements", params={"limite": 2}) as r:
            entetes.update(r.headers)
            nom = None
            for ligne in r.iter_lines():
                if ligne.startswith("event: "):
                    nom = ligne[7:]
                elif ligne.startswith("data: "):
                    recus.append((nom, json.loads(ligne[6:])))

    fil = threading.Thread(target=ecouter)
    fil.start()
    _attendre(lambda: evenements.DIFFUSEUR.abonnes(projet) > avant)
    r = pj.post(f"/pages/{page}/objets", json={"type": "texte", "x": 5, "y": 5, "contenu": "bonjour"},
                headers=CSRF | {"X-Tableau-Client": "onglet-pj"})
    assert r.status_code == 200
    assert pj.post(f"/appareils/{ap['=A1+S01-K1']}/verrou", json={}, headers=CSRF).status_code == 200
    fil.join(10)
    assert not fil.is_alive()
    assert entetes["content-type"].startswith("text/event-stream") and entetes["x-accel-buffering"] == "no"
    assert [n for n, _ in recus] == ["pret", "modification", "verrou"]
    modif, verrou = recus[1][1], recus[2][1]
    assert modif["auteur"] == "pj" and modif["client"] == "onglet-pj" and modif["pages"] == [page]
    assert any(o["entite"] == "objet_graphique" and o["id"] == r.json()["id"] for o in modif["objets"])
    assert (verrou["detenteur"], verrou["portee"], verrou["cible"]) == ("pj", "appareil", ap["=A1+S01-K1"])
    _attendre(lambda: evenements.DIFFUSEUR.abonnes(projet) == avant)  # abonnement rendu à la fin du flux


@pytest.mark.parametrize("retrait", ["desactiver", "retirer_role"])
def test_flux_sse_recontrole_sous_trafic_continu(base, retrait):
    """Revue du 21/11, n° 11 : le flux ne revérifiait la session qu'après quatre pouls d'inactivité, et jamais les
    droits. Chaque envoi est maintenant précédé d'un recontrôle : compte désactivé (sessions fermées) ou rôle retiré
    (projet devenu illisible), le flux envoie `fin` et se ferme, sans transmettre les modifications qui suivent."""
    from tableau.db.acces import regler_utilisateur, retirer_role, role_par_code, utilisateur_par_identifiant

    app = creer_app(_url(base), ecriture=True, authentification="mot_de_passe")
    pj, lc = _client(app, "pj"), _client(app, "lc")
    projet, _, page = _ids(pj)
    avant = evenements.DIFFUSEUR.abonnes(projet)
    recus: list[str] = []

    def ecouter():
        with lc.stream("GET", f"/projets/{projet}/evenements", params={"limite": 3}) as r:
            recus.extend(ligne[7:] for ligne in r.iter_lines() if ligne.startswith("event: "))

    fil = threading.Thread(target=ecouter)
    fil.start()
    _attendre(lambda: evenements.DIFFUSEUR.abonnes(projet) > avant)
    with ouvrir_session(base, "dr") as s:
        u = utilisateur_par_identifiant(s, "lc")
        if retrait == "desactiver":
            regler_utilisateur(s, u, actif=False)
        else:
            retirer_role(s, u, role_par_code(s, "projeteur"))
        s.commit()
    for i in range(3):  # trafic continu : jamais un pouls d'inactivité
        r = pj.post(f"/pages/{page}/objets", json={"type": "texte", "x": 5 + i, "y": 5, "contenu": f"secret {i}"},
                    headers=CSRF)
        assert r.status_code == 200
    fil.join(10)
    assert not fil.is_alive()
    assert recus == ["pret", "fin"]
    _attendre(lambda: evenements.DIFFUSEUR.abonnes(projet) == avant)


def test_arret_du_serveur_ferme_les_flux_en_direct(base):
    """Ctrl+C (`Diffuseur.arreter`, appelé par le serveur de `tableau api`) termine les flux ouverts : sans cela,
    Python 3.12+ attendait la fin des connexions et le serveur ne s'arrêtait pas tant qu'un éditeur était ouvert."""
    app = creer_app(_url(base), ecriture=True, authentification="mot_de_passe")
    lc = _client(app, "lc")
    projet, _, _ = _ids(lc)
    avant = evenements.DIFFUSEUR.abonnes(projet)
    recus: list[str] = []

    def ecouter():
        with lc.stream("GET", f"/projets/{projet}/evenements") as r:  # sans limite : ne finirait jamais seul
            recus.extend(ligne[7:] for ligne in r.iter_lines() if ligne.startswith("event: "))

    fil = threading.Thread(target=ecouter)
    fil.start()
    _attendre(lambda: evenements.DIFFUSEUR.abonnes(projet) > avant)
    evenements.DIFFUSEUR.arreter()
    fil.join(10)
    assert not fil.is_alive()
    assert recus == ["pret"]  # l'événement interne d'arrêt n'est pas envoyé : l'éditeur se reconnecte simplement
    _attendre(lambda: evenements.DIFFUSEUR.abonnes(projet) == avant)


# --- PostgreSQL : NOTIFY entre processus --------------------------------------------------


@pytest.mark.skipif(not os.environ.get("TABLEAU_TEST_PG_URL"), reason="PostgreSQL seulement")
def test_notify_postgresql_et_relais(base):
    import psycopg

    moteur = base.kw["bind"]
    if moteur.dialect.name != "postgresql":
        pytest.skip("base SQLite")
    conninfo = moteur.url.set(drivername="postgresql").render_as_string(hide_password=False)
    with psycopg.connect(conninfo, autocommit=True) as cx:
        cx.execute(f"LISTEN {evenements.CANAL}")
        with ouvrir_session(base, "pj") as s:
            projet = str(_projet(s).id)
            _appareil(s, "-K1").libelle = {"fr": "notifié"}
            s.flush()
            s.rollback()  # annulée : NOTIFY jamais envoyé
            _appareil(s, "-K1").libelle = {"fr": "notifié"}
            s.commit()
        recus = [json.loads(n.payload) for n in cx.notifies(timeout=2.0, stop_after=1)]
    assert len(recus) == 1 and recus[0]["projet"] == projet and recus[0]["auteur"] == "pj"
    assert recus[0]["origine"] == evenements.PROCESSUS
    # l'écouteur relaie ce qui vient d'un autre processus, pas ce qui vient de lui-même
    ab, boucle, vider = _recevoir(projet)
    try:
        assert not evenements.relayer(json.dumps(recus[0]))
        assert evenements.relayer(json.dumps(recus[0] | {"origine": "autre", "auteur": "cli"}))
        (ev,) = vider()
        assert ev["auteur"] == "cli" and "origine" not in ev
        e = evenements.ecouter(moteur)
        assert e is not None and e.pret.wait(5)
        with psycopg.connect(conninfo, autocommit=True) as cx:  # un « autre processus » envoie
            cx.execute("SELECT pg_notify(%s, %s)", (evenements.CANAL, json.dumps(
                {"type": "modification", "projet": projet, "auteur": "cli", "origine": "autre"})))
        _attendre(lambda: (boucle.run_until_complete(asyncio.sleep(0.01)), not ab.file.empty())[1], 5)
        assert vider()[0]["auteur"] == "cli"
    finally:
        ab.fermer()
        boucle.close()


# --- conflit de saisie : dialogue de l'éditeur --------------------------------------------------


def test_conflit_409_nomme_le_detenteur_et_permet_la_reprise(base):
    """Le refus 409 donne de quoi remplir le dialogue de conflit (comme le « Mehrbenutzer-Konflikt » d'EPLAN :
    identifiant, nom, courriel du détenteur) et de quoi reprendre le verrou, puis rejouer la saisie."""
    app = creer_app(_url(base), ecriture=True, authentification="mot_de_passe")
    pj, dr = _client(app, "pj"), _client(app, "dr")
    projet, ap, page = _ids(pj)
    with ouvrir_session(base, "dr") as s:
        next(u for u in s.query(Utilisateur) if u.identifiant == "pj").courriel = "pj@exemple.ch"
        s.commit()
    assert pj.post(f"/pages/{page}/verrou", json={}, headers=CSRF).status_code == 200
    saisie = {"type": "texte", "x": 5, "y": 5, "contenu": "repris"}
    r = dr.post(f"/pages/{page}/objets", json=saisie, headers=CSRF)
    assert r.status_code == 409
    corps = r.json()
    assert (corps["portee"], corps["cible_id"], corps["detenteur"]) == ("page", page, "pj")
    assert corps["utilisateur"] == {"identifiant": "pj", "nom": "Paul J", "courriel": "pj@exemple.ch"}
    # lc n'a pas le droit de forcer ; dr (administrateur) reprend le verrou et rejoue sa saisie
    lc = _client(app, "lc")
    assert lc.post(f"/pages/{page}/verrou", json={"forcer": True}, headers=CSRF).status_code == 403
    assert dr.post(f"/{corps['portee']}s/{corps['cible_id']}/verrou", json={"forcer": True},
                   headers=CSRF).status_code == 200
    assert dr.post(f"/pages/{page}/objets", json=saisie, headers=CSRF).status_code == 200
    assert pj.post(f"/pages/{page}/objets", json=saisie, headers=CSRF).json()["utilisateur"]["nom"] == "David R"


# --- SQLite : file des événements entre processus ------------------------------------------


def test_sqlite_file_des_evenements(base):
    from sqlalchemy import func, select

    from tableau.db.modeles import Evenement

    moteur = base.kw["bind"]
    if moteur.dialect.name != "sqlite":
        pytest.skip("PostgreSQL : NOTIFY")
    with ouvrir_session(base, "pj") as s:
        projet = str(_projet(s).id)
        n0 = s.scalar(select(func.count()).select_from(Evenement))
        _appareil(s, "-K1").libelle = {"fr": "annulé"}
        s.flush()
        s.rollback()  # annulée : rien dans la file
        assert s.scalar(select(func.count()).select_from(Evenement)) == n0
        _appareil(s, "-K1").libelle = {"fr": "inscrit"}
        s.commit()
        dernier = s.scalars(select(Evenement).order_by(Evenement.id.desc())).first()
        assert dernier.origine == evenements.PROCESSUS
        assert json.loads(dernier.charge)["projet"] == projet and json.loads(dernier.charge)["auteur"] == "pj"
        # purge : un événement plus vieux que la rétention disparaît au commit suivant
        dernier.horodatage = dernier.horodatage - evenements.RETENTION - timedelta(minutes=1)
        ident = dernier.id
        s.commit()
        _appareil(s, "-K1").libelle = {"fr": "encore"}
        s.commit()
        assert s.scalar(select(Evenement.id).where(Evenement.id == ident)) is None
    # le relevé relaie ce qui vient d'un autre processus, pas ce qui vient de lui-même
    ab, boucle, vider = _recevoir(projet)
    try:
        r = evenements.Releveur(moteur)
        assert r.relever() == 0  # point de départ
        with ouvrir_session(base, "pj") as s:
            _appareil(s, "-K1").libelle = {"fr": "moi"}
            s.commit()
        vider()  # publié en mémoire par ce processus au commit
        assert r.relever() == 1 and vider() == []  # pas relayé une seconde fois
        with moteur.begin() as cx:
            cx.execute(Evenement.__table__.insert(), {"horodatage": evenements.maintenant(), "origine": "autre",
                                                      "charge": json.dumps({"type": "modification", "projet": projet,
                                                                            "auteur": "cli", "origine": "autre"})})
        assert r.relever() == 1
        (ev,) = vider()
        assert ev["auteur"] == "cli" and "origine" not in ev
    finally:
        ab.fermer()
        boucle.close()


def test_sqlite_commande_lancee_a_cote_signalee(base, tmp_path):
    """Une commande `tableau` lancée dans un autre processus, pendant que l'API écoute : signalée."""
    import subprocess
    import sys

    moteur = base.kw["bind"]
    if moteur.dialect.name != "sqlite":
        pytest.skip("PostgreSQL : NOTIFY")
    with ouvrir_session(base, "lecture") as s:
        projet = str(_projet(s).id)
    ab, boucle, vider = _recevoir(projet)
    try:
        e = evenements.ecouter(moteur)
        assert isinstance(e, evenements.Releveur) and e.pret.wait(5)
        commande = ["--db", _url(base), "--acteur", "pj", "appareil", "ajouter", "demo", "P1",
                    "--structure", "=A1+S01", "--identifiant=-K7"]
        programme = "import sys; from tableau.cli import main; sys.exit(main(sys.argv[1:]))"
        sortie = subprocess.run([sys.executable, "-c", programme, *commande], capture_output=True, text=True,
                                timeout=120, cwd=tmp_path)
        assert sortie.returncode == 0, sortie.stderr
        recus: list[dict] = []

        def arrive() -> bool:
            recus.extend(vider())
            return bool(recus)

        _attendre(arrive, 10)
        assert recus[0]["type"] == "modification" and recus[0]["auteur"] == "pj" and recus[0]["projet"] == projet
    finally:
        ab.fermer()
        boucle.close()
