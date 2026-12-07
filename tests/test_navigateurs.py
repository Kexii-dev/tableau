"""Navigateurs de l'éditeur, comme EPLAN : édition en masse des propriétés de plusieurs appareils ou câbles
(tout ou rien, droits, verrous) et numérotation des repères d'une sélection de pages ou d'appareils."""

from __future__ import annotations

import pytest

from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_cables import conducteurs_de, creer_cable
from tableau.db.depot_navigateurs import modifier_appareils, resoudre_appareils
from tableau.db.depot_projets import ajouter_appareil
from tableau.db.depot_reperes import numeroter_reperes
from tableau.db.depot_schemas import page_par_nom, placer

from .test_schemas import S01, _fonction, _schema, projet_demo


def _scene(session):
    """Projet P1 et son schéma (-G1, -K1, -X1 sur les pages 21 et 22), repères automatiques ; -K5 posé en haut de
    la page 21, -K6 en haut de la page 22 ; deux câbles 5G1,5 et un câble blindé."""
    p = projet_demo(session)
    s = _schema(session, p)
    k5 = ajouter_appareil(session, p, identifiant="-K5", structure=S01, article="volta:RL-24-1W", manuel=False)
    k6 = ajouter_appareil(session, p, identifiant="-K6", structure=S01, article="volta:RL-24-1W", manuel=False)
    placer(session, s["p21"], _fonction(p, "-K5", "bobine"), 60, 20)
    placer(session, s["p22"], _fonction(p, "-K6", "bobine"), 40, 20)
    for ap in p.appareils:
        ap.repere_manuel = False
    creer_cable(session, p, "acme:CBL-5G1.5", "-W1", S01, 8)
    creer_cable(session, p, "acme:CBL-5G1.5", "-W2", S01)
    creer_cable(session, p, "acme:CBL-4X0.5-CY", "-W3", S01, 3)
    session.flush()
    return p, k5, k6


def _ap(projet, identifiant):
    return next(a for a in projet.appareils if a.identifiant == identifiant)


# --- édition en masse ---------------------------------------------------------------------------------


def test_edition_en_masse_libelle_et_proprietes(session):
    p, _, _ = _scene(session)
    g1, k1 = _ap(p, "-G1"), _ap(p, "-K1")
    k1.proprietes = {"acheteur": "AB", "lot": "1"}
    faits = modifier_appareils(session, p, [str(g1.id), "=A1+S01-K1"],
                               {"libelle": "Commande", "proprietes": {"lot": "2", "acheteur": ""}})
    assert faits == [g1, k1]
    assert g1.libelle == {"fr": "Commande"} and k1.libelle == {"fr": "Commande"}
    assert g1.proprietes == {"lot": "2"} and k1.proprietes == {"lot": "2"}  # valeur vide : retirée
    modifier_appareils(session, p, ["-G1"], {"libelle": ""})
    assert g1.libelle == {}
    modifier_appareils(session, p, ["-G1", "-K1"], {"structure": "=A1+S02"})
    assert (g1.repere, k1.repere) == ("=A1+S02-G1", "=A1+S02-K1")


def test_edition_en_masse_des_cables(session):
    p, _, _ = _scene(session)
    w1, w2 = _ap(p, "-W1"), _ap(p, "-W2")
    modifier_appareils(session, p, ["-W1", "-W2"], {"longueur": "12,5 m", "article": "acme:CBL-5G2.5"})
    for w in (w1, w2):
        assert w.proprietes["longueur"] == 12.5
        assert [af.article.cle for f in w.principales for af in f.articles] == ["acme:CBL-5G2.5"]
        assert {f.designation: f.proprietes.get("section") for f in conducteurs_de(w)} == dict.fromkeys(
            ["BK", "BN", "GY", "BU", "GNYE"], 2.5)
        assert next(f for f in conducteurs_de(w) if f.designation == "BU").proprietes["role"] == "N"
    modifier_appareils(session, p, ["-W1"], {"longueur": ""})
    assert "longueur" not in w1.proprietes


@pytest.mark.parametrize("references, valeurs, motif", [
    (["-W1", "-K1"], {"libelle": "x", "longueur": 5}, "câbles seulement"),
    (["-W1", "-W2"], {"libelle": "x", "longueur": "-3"}, "longueur de câble invalide"),
    (["-W1", "-W2"], {"libelle": "x", "article": "acme:TB-2.5-GR"}, "est une borne, l'appareil un câble"),
    (["-K5", "-W1"], {"libelle": "x", "article": "volta:RL-24-1W"}, "est un appareil simple, l'appareil un câble"),
    (["-K5", "-X1"], {"libelle": "x", "article": "volta:RL-24-1W"}, "bornier : l'article de ses bornes"),
    (["-W1", "-K99"], {"libelle": "x"}, "appareil inconnu"),
    (["-W1"], {"libelle": "x", "couleur": "RD"}, "non modifiable en masse"),
    (["-W1"], {"libelle": "x", "proprietes": {"longueur": 4}}, "tenue par le programme"),
    ([], {"libelle": "x"}, "aucun appareil"),
    (["-W1"], {}, "aucune valeur"),
])
def test_edition_en_masse_tout_ou_rien(session, references, valeurs, motif):
    """Tout est vérifié avant la première écriture : un refus sur un appareil n'écrit rien sur les autres."""
    p, _, _ = _scene(session)
    avant = {ap.id: (dict(ap.libelle or {}), dict(ap.proprietes)) for ap in p.appareils}
    with pytest.raises(ErreurDepot, match=motif):
        modifier_appareils(session, p, references, valeurs)
    assert {ap.id: (dict(ap.libelle or {}), dict(ap.proprietes)) for ap in p.appareils} == avant


def test_resoudre_appareils(session):
    p, k5, _ = _scene(session)
    assert resoudre_appareils(p, [str(k5.id), "-K5", "=A1+S01-K5"]) == [k5]
    with pytest.raises(ErreurDepot, match="appareil inconnu"):
        resoudre_appareils(p, ["00000000-0000-0000-0000-000000000000"])


# --- numérotation d'une sélection ----------------------------------------------------------------------


def test_numerotation_de_tout_le_projet(session):
    p, k5, k6 = _scene(session)
    r = numeroter_reperes(session, p, mode="tout", simuler=True)
    assert {c.avant: c.apres for c in r.changements if "-K" in c.avant} == {
        "=A1+S01-K5": "=A1+S01-K1", "=A1+S01-K1": "=A1+S01-K2", "=A1+S01-K6": "=A1+S01-K3"}
    assert r.pages is None and r.appareils is None


def test_numerotation_d_une_selection_de_pages(session):
    p, k5, k6 = _scene(session)
    r = numeroter_reperes(session, p, mode="tout", pages=[page_par_nom(session, p, "22")])
    # Sur la page 22 : -K1 (son contact) et -K6. -K5, hors sélection, garde sa place : le compteur la saute.
    assert {c.avant: c.apres for c in r.changements} == {"=A1+S01-K6": "=A1+S01-K2"}
    assert (k5.identifiant, k6.identifiant, _ap(p, "-K1").repere) == ("-K5", "-K2", "=A1+S01-K1")
    assert r.pages == ["=A1+S01&EFS/22"] and r.en_dict()["pages"] == ["=A1+S01&EFS/22"]


def test_numerotation_d_appareils_choisis(session):
    p, k5, k6 = _scene(session)
    r = numeroter_reperes(session, p, mode="tout", appareils=[k5])
    assert {c.avant: c.apres for c in r.changements} == {"=A1+S01-K5": "=A1+S01-K2"}
    assert k6.identifiant == "-K6" and r.appareils == ["=A1+S01-K5"]  # repères choisis, avant numérotation
    # Filtres cumulés : -K6 n'est pas sur la page 21, rien à numéroter.
    r = numeroter_reperes(session, p, mode="tout", pages=[page_par_nom(session, p, "21")], appareils=[k6])
    assert r.changements == [] and k6.identifiant == "-K6"


# --- API et ligne de commande --------------------------------------------------------------------------


@pytest.fixture
def base(fabrique, url_base):
    from tableau.db.acces import creer_utilisateur
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        p, _, _ = _scene(s)
        creer_utilisateur(s, "dr", "David R", "DR", roles=["administrateur"])
        creer_utilisateur(s, "lc", "Luc C", "LC", roles=["lecteur"])
        s.commit()
        ids = {ap.identifiant: str(ap.id) for ap in p.appareils}
        return url, str(p.id), ids


def test_api_edition_en_masse(base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    url, projet, ids = base
    c = TestClient(creer_app(url, acteur="dr", ecriture=True))
    r = c.patch(f"/projets/{projet}/appareils", json={"appareils": [ids["-W1"], ids["-W2"]],
                                                      "valeurs": {"longueur": 20, "libelle": "Moteur"}})
    assert r.status_code == 200 and [x["repere"] for x in r.json()["modifies"]] == ["=A1+S01-W1", "=A1+S01-W2"]
    assert "X-Tableau-Constats" in r.headers
    schema = c.get(f"/projets/{projet}/schema").json()
    w = {a["identifiant"]: a for a in schema["appareils"]}
    assert w["-W1"]["libelle"] == "Moteur" and w["-W2"]["proprietes"]["longueur"] == 20
    assert w["-W1"]["structure"] == "=A1+S01" and w["-W1"]["article"] == "acme:CBL-5G1.5"
    assert c.get(f"/projets/{projet}/cables").json()[0]["longueur"] == 20

    # Refus tout ou rien : un article de câble ne va pas à un relais, ni -W1 ni -K1 ne changent.
    r = c.patch(f"/projets/{projet}/appareils", json={"appareils": [ids["-W1"], ids["-K1"]],
                                                      "valeurs": {"article": "acme:CBL-5G2.5", "libelle": "x"}})
    assert r.status_code == 422 and "est un câble, l'appareil un appareil simple" in r.json()["detail"]
    w = {a["identifiant"]: a for a in c.get(f"/projets/{projet}/schema").json()["appareils"]}
    assert w["-W1"]["libelle"] == "Moteur" and w["-W1"]["article"] == "acme:CBL-5G1.5"
    assert c.patch(f"/projets/{projet}/appareils", json={"appareils": [ids["-W1"]]}).status_code == 422
    assert c.patch(f"/projets/{projet}/appareils", json={"appareils": 3, "valeurs": {"libelle": "x"}}).status_code == 422

    # Droits : un lecteur n'écrit pas ; lecture seule : 403.
    lc = TestClient(creer_app(url, acteur="lc", ecriture=True))
    r = lc.patch(f"/projets/{projet}/appareils", json={"appareils": [ids["-K1"]], "valeurs": {"libelle": "x"}})
    assert r.status_code == 403 and r.json()["droit"]
    assert TestClient(creer_app(url)).patch(f"/projets/{projet}/appareils", json={}).status_code == 403

    # Verrou : le projet verrouillé par un autre refuse tout (409), rien n'est écrit.
    autre = TestClient(creer_app(url, acteur="dr", ecriture=True))
    from tableau.db.acces import creer_utilisateur

    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "dr") as s:
        creer_utilisateur(s, "pj", "Paul J", "PJ", roles=["projeteur"])
        s.commit()
    pj = TestClient(creer_app(url, acteur="pj", ecriture=True))
    assert pj.post(f"/projets/{projet}/verrou", json={}).status_code == 200
    r = autre.patch(f"/projets/{projet}/appareils", json={"appareils": [ids["-K1"], ids["-G1"]], "valeurs": {"libelle": "x"}})
    assert r.status_code == 409 and r.json()["verrou"]
    w = {a["identifiant"]: a for a in c.get(f"/projets/{projet}/schema").json()["appareils"]}
    assert w["-K1"]["libelle"] != "x" and w["-G1"]["libelle"] != "x"


def test_api_numeroter_une_selection(base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    url, projet, ids = base
    c = TestClient(creer_app(url, acteur="dr", ecriture=True))
    r = c.post(f"/projets/{projet}/numeroter-reperes", json={"mode": "tout", "simuler": True, "pages": ["22"]}).json()
    assert [(x["avant"], x["apres"]) for x in r["changements"]] == [("=A1+S01-K6", "=A1+S01-K2")]
    assert r["pages"] == ["=A1+S01&EFS/22"]
    r = c.post(f"/projets/{projet}/numeroter-reperes", json={"mode": "tout", "appareils": [ids["-K5"]]}).json()
    assert [(x["avant"], x["apres"]) for x in r["changements"]] == [("=A1+S01-K5", "=A1+S01-K2")]
    assert c.post(f"/projets/{projet}/numeroter-reperes", json={"pages": ["99"]}).status_code == 422
    assert c.post(f"/projets/{projet}/numeroter-reperes", json={"appareils": ["-K99"]}).status_code == 422
    assert c.post(f"/projets/{projet}/numeroter-reperes", json={"pages": 4}).status_code == 422


def test_cli(base, capsys):
    from tableau.cli import main

    url, _, _ = base
    db = ["--db", url, "--acteur", "dr"]
    assert main([*db, "appareil", "modifier", "demo", "P1", "--libelle", "Pompe", "--propriete", "lot=3",
                 "--", "-K1", "-G1"]) == 0
    assert "2 appareil(s) modifié(s) : =A1+S01-K1, =A1+S01-G1" in capsys.readouterr().out
    assert main([*db, "appareil", "modifier", "demo", "P1", "--longueur", "4", "--", "-W1", "-K1"]) == 1
    assert "câbles seulement" in capsys.readouterr().err
    assert main([*db, "appareil", "modifier", "demo", "P1", "--article", "acme:CBL-5G2.5", "--", "-W1", "-W2"]) == 0
    capsys.readouterr()
    assert main([*db, "appareil", "numeroter", "demo", "P1", "--pages", "22", "--simuler"]) == 0
    sortie = capsys.readouterr().out
    assert "pages =A1+S01&EFS/22" in sortie and "=A1+S01-K6" in sortie and "-K5 " not in sortie
    assert main([*db, "appareil", "numeroter", "demo", "P1", "--appareils=-K5"]) == 0
    assert "1 repère(s) renuméroté(s)" in capsys.readouterr().out
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:
        from tableau.db.depot import profil_par_code
        from tableau.db.depot_projets import projet_par_code

        p = projet_par_code(s, profil_par_code(s, "demo"), "P1")
        assert _ap(p, "-K1").proprietes == {"lot": "3"} and _ap(p, "-G1").libelle == {"fr": "Pompe"}
        assert [af.article.cle for f in _ap(p, "-W2").principales for af in f.articles] == ["acme:CBL-5G2.5"]
