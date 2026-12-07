"""Câbles et appareils, comme EPLAN : article affecté en masse à des appareils autres que des câbles, type de
représentation « externe » d'une fonction et d'une connexion, changement d'article d'un câble confectionné, réaffectation
choisie des conducteurs (flèches de « Kabel bearbeiten ») et échange des connexions de deux conducteurs."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.db.base import ouvrir_session
from tableau.db.controles import controler_appareil
from tableau.db.depot import ErreurDepot
from tableau.db.depot_cables import (
    affecter_conducteur,
    affecter_conducteurs,
    changer_article_cable,
    conducteur_par_designation,
    conducteurs_de,
    creer_cable,
    echanger_conducteurs,
    lire_cable,
    poser_cable,
    verifier_article_cable,
)
from tableau.db.depot_navigateurs import modifier_appareils
from tableau.db.depot_projets import ajouter_appareil, fonction_externe, moteur_projet, regler_externe
from tableau.db.depot_schemas import calculer_schema, definir_liaison

from .test_cables import B, S01, X, _fonction, _regles, _scene
from .test_cables_complements import _confectionne


@pytest.fixture
def scene(session):
    return _scene(session)


def _cle(ap):
    return next(af.article.cle for f in ap.principales for af in f.articles)


# --- 1. article affecté en masse à des appareils autres que des câbles -----------------------------------------


def test_article_en_masse_d_appareils_simples(scene, session):
    """Comme l'onglet « Artikel » d'EPLAN pour plusieurs objets : la première ligne d'article de la fonction principale
    change, les fonctions restent ; un article d'une autre sorte refuse tout."""
    p = scene["projet"]
    k1 = ajouter_appareil(session, p, "-K1", S01, "volta:RL-24-1W")
    k2 = ajouter_appareil(session, p, "-K2", S01, "volta:RL-24-1W")
    fonctions = [(f.nom, f.designation) for f in k1.fonctions]
    rapports: list = []
    modifier_appareils(session, p, ["-K1", "-K2"], {"article": "volta:RL-48-1W"}, rapports)
    assert _cle(k1) == _cle(k2) == "volta:RL-48-1W"
    assert [(f.nom, f.designation) for f in k1.fonctions] == fonctions
    assert rapports == [{"appareil": "=A1+S01-K1", "avant": "volta:RL-24-1W", "apres": "volta:RL-48-1W"},
                        {"appareil": "=A1+S01-K2", "avant": "volta:RL-24-1W", "apres": "volta:RL-48-1W"}]
    # Câble et relais ensemble : un article de câble ne va pas au relais, rien n'est écrit.
    w1 = creer_cable(session, p, "acme:CBL-5G1.5", "-W1", "=A1")
    with pytest.raises(ErreurDepot, match="est un câble, l'appareil un appareil simple"):
        modifier_appareils(session, p, ["-W1", "-K1"], {"article": "acme:CBL-5G2.5"})
    assert _cle(w1) == "acme:CBL-5G1.5" and _cle(k1) == "volta:RL-48-1W"
    # Un appareil sans article reçoit sa première ligne d'article.
    a9 = ajouter_appareil(session, p, "-A9", S01, lettre="A")
    modifier_appareils(session, p, ["-A9"], {"article": "volta:RL-24-1W"})
    assert _cle(a9) == "volta:RL-24-1W"
    # Bornier : l'article de ses bornes se change dans la fenêtre de bornier.
    with pytest.raises(ErreurDepot, match="fenêtre de bornier"):
        modifier_appareils(session, p, ["-X1"], {"article": "acme:TB-2.5-GR"})


def test_article_en_masse_des_fiches_d_un_cable_confectionne(scene, session):
    w4, fiches, _ = _confectionne(scene, session)
    with pytest.raises(ErreurDepot, match="son article suit celui du câble"):
        modifier_appareils(session, scene["projet"], [str(fiches["X2"].id)], {"article": "acme:CON-M12-4M"})


# --- 2. type de représentation « externe » des fonctions et des connexions ---------------------------------------


def test_fonction_externe(scene, session):
    """Fonction de représentation externe (EPLAN) : ses connexions sortent de la liste de liaisons et du navigateur,
    son article de la nomenclature ; l'appareil n'est plus contrôlé ; le bornier les garde."""
    from tableau.db.nomenclature import calculer
    from tableau.exports.contexte import contexte_schema

    p, b1 = scene["projet"], scene["b1"]
    capteur = _fonction(b1, "capteur")
    sc = calculer_schema(session, p)
    assert not sc.connexions_externes and len(sc.connexions_listees()) == 5
    regler_externe(session, capteur, True)
    assert capteur.proprietes["externe"] is True and fonction_externe(capteur)
    sc = calculer_schema(session, p)
    assert len(sc.connexions_externes) == 5 and sc.connexions_listees() == []
    assert contexte_schema(session, p)["connexions"] == []
    assert "acme:SNS-PNP-M18" not in {x.article for x in calculer(session, p).lignes}
    assert controler_appareil(moteur_projet(p), b1) == []
    from tableau.db.depot_borniers import lire_bornier

    bornier = lire_bornier(session, scene["x1"])
    assert any(B[0] in str(x) for x in bornier["bornes"])  # le bornier montre toujours la cible
    regler_externe(session, capteur, False)
    assert "externe" not in capteur.proprietes and not calculer_schema(session, p).connexions_externes


def test_connexion_externe_au_point_de_definition(scene, session):
    """Type de représentation « externe » posé sur la connexion (point de définition de liaison) : hors de la liste
    de liaisons et des contrôles de câble ; l'échange XML, l'instantané et les macros le gardent."""
    from tableau.db.instantane import instantane

    p, page = scene["projet"], scene["page"]
    w1 = creer_cable(session, p, "acme:CBL-5G1.5", "-W1", "=A1")
    poser_cable(session, page, w1, 50, 115, 110, 105)
    with pytest.raises(ErreurDepot, match="au moins"):
        definir_liaison(session, page, 60, 130)
    d = definir_liaison(session, page, 60, 130, externe=True)
    sc = calculer_schema(session, p)
    (c,) = sc.connexions_externes
    assert c.a.designation == X[0] and c not in sc.connexions_listees()
    # Pas de constat « sans conducteur » pour la connexion externe coupée par le câble.
    non_affectees = [x for x in sc.constats if x.regle in ("cable.non_affecte", "cable.conducteur_manquant")]
    assert len(non_affectees) == 4 and all(X[0] not in x.objet for x in non_affectees)
    i = instantane(session, p)
    assert any(x.endswith("/externe") for x in i["pages"][f"{S01}/1"]["definitions_liaison"])
    from tableau.exports.xml_projet import exporter_xml

    assert b'externe="true"' in exporter_xml(session, p)
    d.externe = False
    session.flush()
    assert not calculer_schema(session, p).connexions_externes


# --- 3. câble confectionné : changement d'article --------------------------------------------------------------


def test_changement_d_article_d_un_cable_confectionne(scene, session):
    """Les fiches suivent l'article : X1 gardée (même article), X2 que le nouvel article n'a pas retirée si elle n'est
    pas dessinée, détachée sinon ; le brochage et la longueur sont ceux du nouvel article."""
    p = scene["projet"]
    w4, fiches, _ = _confectionne(scene, session)
    affecter_conducteurs(session, w4)
    r = verifier_article_cable(w4, __import__("tableau.db.depot_projets", fromlist=["_article"])._article(
        session, p.profil, "acme:CBL-M12-4-5M-OE"))
    assert r["repris"] == ["BN", "WH", "BU", "BK"] and r["fiches_reprises"] == ["=A1-W4-X1"]
    assert r["fiches_detachees"] == ["=A1-W4-X2"] and r["longueur"] == 5.0 and not r["conflits"]
    r = changer_article_cable(session, w4, "acme:CBL-M12-4-5M-OE")
    assert r["ecrit"] and _cle(w4) == "acme:CBL-M12-4-5M-OE" and w4.proprietes["longueur"] == 5.0
    assert [x.repere for x in w4.fiches_cable] == ["=A1-W4-X1"]
    assert fiches["X2"].cable is None and fiches["X2"] in p.appareils  # dessinée : gardée, détachée du câble
    bn = conducteur_par_designation(w4, "BN")
    assert bn.proprietes["debut"] == "X1:1" and "fin" not in bn.proprietes and bn.affectation is not None
    assert lire_cable(session, w4)["confectionne"]
    # Retour à l'article de départ : X2 manque, elle est créée (son repère subordonné est pris : le suivant libre).
    r = changer_article_cable(session, w4, "acme:CBL-M12-4-2M")
    assert r["fiches_reprises"] == ["=A1-W4-X1"] and len(r["fiches_creees"]) == 1 and w4.proprietes["longueur"] == 2.0
    assert sorted(x.fiche_cable for x in w4.fiches_cable) == ["X1", "X2"]
    # Vers un câble ordinaire : les fiches non dessinées sont retirées, les dessinées détachées.
    nouvelle = next(x for x in w4.fiches_cable if x.fiche_cable == "X2")
    r = changer_article_cable(session, w4, "acme:CBL-4X0.5-CY", correspondances={"BU": "GN", "BK": "YE"})
    assert r["fiches_retirees"] == [nouvelle.repere] and r["fiches_detachees"] == ["=A1-W4-X1"]
    assert r["renommes"] == ["BU → GN", "BK → YE"] and r["crees"] == ["SH"]
    assert nouvelle not in p.appareils and not w4.fiches_cable
    assert [f.designation for f in conducteurs_de(w4)] == ["BN", "WH", "GN", "YE", "SH"]
    assert conducteur_par_designation(w4, "YE").affectation is not None


def test_cable_ordinaire_vers_confectionne(scene, session):
    p = scene["projet"]
    w = creer_cable(session, p, "acme:CBL-4X0.5-CY", "-W7", "=A1")
    r = changer_article_cable(session, w, "acme:CBL-M12-4-2M")
    assert [x.fiche_cable for x in sorted(w.fiches_cable, key=lambda x: x.fiche_cable)] == ["X1", "X2"]
    assert r["fiches_creees"] == ["=A1-W7-X1", "=A1-W7-X2"] and w.proprietes["longueur"] == 2.0


# --- 4. réaffectation choisie et échange des conducteurs ---------------------------------------------------------


def test_reaffectation_choisie_au_changement_d_article(scene, session):
    """Les flèches de « Kabel bearbeiten » d'EPLAN : un conducteur et sa connexion vont sur une autre position du
    nouvel article ; le rôle PE ne se perd pas ; une position ne reçoit qu'un conducteur."""
    p, page = scene["projet"], scene["page"]
    w = creer_cable(session, p, "acme:CBL-7G0.75-NR", "-W2", "=A1")
    poser_cable(session, page, w, 50, 115, 110, 105)
    affecter_conducteurs(session, w)  # 1, 2, 3, 4 et GNYE affectés
    texte = conducteur_par_designation(w, "3").affectation.texte
    r = changer_article_cable(session, w, "acme:CBL-5G1.5", correspondances={"1": "BK", "2": "BN", "3": "GY", "4": "BU"})
    assert r["renommes"] == ["1 → BK", "2 → BN", "3 → GY", "4 → BU"] and r["hors_article"] == [] and r["crees"] == []
    assert r["retires"] == ["5", "6"]
    gy = conducteur_par_designation(w, "GY")
    assert gy.affectation.texte == texte and gy.proprietes["section"] == 1.5
    assert [f.designation for f in conducteurs_de(w)] == ["BK", "BN", "GY", "BU", "GNYE"]
    assert not [x for x in _regles(calculer_schema(session, p).constats) if x[0] == "cable.hors_article"]
    with pytest.raises(ErreurDepot, match="rôle PE"):  # GNYE affecté au PE vers une position sans rôle
        changer_article_cable(session, w, "acme:CBL-5G2.5", correspondances={"GNYE": "BK", "BK": "GNYE"})
    with pytest.raises(ErreurDepot, match="plusieurs conducteurs vers BK"):
        changer_article_cable(session, w, "acme:CBL-5G2.5", correspondances={"BN": "BK", "GY": "BK"})
    with pytest.raises(ErreurDepot, match="absent"):
        changer_article_cable(session, w, "acme:CBL-5G2.5", correspondances={"ZZ": "BK"})
    with pytest.raises(ErreurDepot, match="va à un autre conducteur"):  # BK affecté resterait sous la désignation BK
        changer_article_cable(session, w, "acme:CBL-5G2.5", correspondances={"BN": "BK"})
    assert _cle(w) == "acme:CBL-5G1.5"


def test_echanger_conducteurs(scene, session):
    p, page = scene["projet"], scene["page"]
    w = creer_cable(session, p, "acme:CBL-7G0.75-NR", "-W2", "=A1")
    poser_cable(session, page, w, 50, 115, 110, 105)
    affecter_conducteurs(session, w)
    un, deux, cinq = (conducteur_par_designation(w, d) for d in ("1", "2", "5"))
    t1, t2 = un.affectation.texte, deux.affectation.texte
    echanger_conducteurs(session, un, deux)
    session.expire_all()
    assert (un.affectation.texte, deux.affectation.texte) == (t2, t1) and not un.affectation.automatique
    echanger_conducteurs(session, un, cinq)  # vers un conducteur libre : il prend la connexion, 1 devient libre
    session.expire_all()
    assert cinq.affectation.texte == t2 and un.affectation is None
    gnye = conducteur_par_designation(w, "GNYE")
    with pytest.raises(ErreurDepot, match="ne convient pas"):
        echanger_conducteurs(session, gnye, cinq)
    with pytest.raises(ErreurDepot, match="rien à échanger"):
        echanger_conducteurs(session, un, conducteur_par_designation(w, "6"))
    w1 = creer_cable(session, p, "acme:CBL-5G1.5", "-W1", "=A1")
    with pytest.raises(ErreurDepot, match="pas du même câble"):
        echanger_conducteurs(session, cinq, conducteur_par_designation(w1, "BK"))
    assert not [x for x in _regles(calculer_schema(session, p).constats) if x[0] in ("cable.orpheline", "cable.double")]
    affecter_conducteur(session, un, X[0], B[0])  # l'affectation à la main reste possible


# --- API, ligne de commande -------------------------------------------------------------------------------------


@pytest.fixture
def base(fabrique, url_base):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        p, page = sc["projet"], sc["page"]
        w = creer_cable(s, p, "acme:CBL-7G0.75-NR", "-W2", "=A1")
        poser_cable(s, page, w, 50, 115, 110, 105)
        affecter_conducteurs(s, w)
        ajouter_appareil(s, p, "-K1", S01, "volta:RL-24-1W")
        s.commit()
        return url, str(p.id), str(page.id)


def test_api(base):
    from tableau.api import creer_app

    url, projet, page = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    schema = c.get(f"/projets/{projet}/schema").json()
    ap = {a["repere"]: a for a in schema["appareils"]}
    k1, w2, b1 = ap["=A1+S01-K1"], ap["=A1-W2"], ap["=A1+FELD-B1"]
    r = c.patch(f"/projets/{projet}/appareils", json={"appareils": [k1["id"]], "valeurs": {"article": "volta:RL-48-1W"}})
    assert r.status_code == 200, r.text
    assert r.json()["articles"] == [{"appareil": "=A1+S01-K1", "avant": "volta:RL-24-1W", "apres": "volta:RL-48-1W"}]
    # Changement d'article du câble avec réaffectation choisie : simulation, puis écriture.
    corps = {"article": "acme:CBL-5G1.5", "correspondances": {"1": "BK", "2": "BN", "3": "GY", "4": "BU"}}
    r = c.post(f"/appareils/{w2['id']}/changer_article", json={**corps, "simuler": True}).json()
    assert r["ecrit"] is False and r["renommes"][0] == "1 → BK"
    assert c.post(f"/appareils/{w2['id']}/changer_article", json=corps).json()["ecrit"] is True
    x = c.get(f"/appareils/{w2['id']}/cable").json()
    cond = {k["designation"]: k for k in x["conducteurs"]}
    assert cond["BK"]["affecte"] and cond["BN"]["affecte"]
    # Échange des connexions de deux conducteurs.
    avant = (cond["BK"]["connexion"]["vers"], cond["BN"]["connexion"]["vers"])
    assert c.post(f"/conducteurs/{cond['BK']['id']}/echanger", json={"avec": cond["BN"]["id"]}).status_code == 200
    cond = {k["designation"]: k for k in c.get(f"/appareils/{w2['id']}/cable").json()["conducteurs"]}
    assert (cond["BN"]["connexion"]["vers"], cond["BK"]["connexion"]["vers"]) == avant
    assert c.post(f"/conducteurs/{cond['BK']['id']}/echanger", json={}).status_code == 422
    # Fonction externe, connexion externe.
    capteur = next(f for f in b1["fonctions"] if f["nom"] == "capteur")
    r = c.patch(f"/fonctions/{capteur['id']}/externe", json={"externe": True})
    assert r.status_code == 200 and r.json()["externe"] is True
    capteur = next(f for a in c.get(f"/projets/{projet}/schema").json()["appareils"] if a["repere"] == "=A1+FELD-B1"
                   for f in a["fonctions"] if f["nom"] == "capteur")
    assert capteur["externe"] is True
    assert c.get(f"/projets/{projet}/connexions").json() == []  # toutes vers le capteur externe
    c.patch(f"/fonctions/{capteur['id']}/externe", json={"externe": False})
    d = c.post(f"/pages/{page}/definitions_liaison", json={"x": 60, "y": 130, "externe": True})
    assert d.status_code == 200, d.text
    assert c.patch(f"/definitions_liaison/{d.json()['id']}", json={"externe": False}).status_code == 200


def test_cli(base, capsys):
    from tableau.cli import main

    url, _, _ = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "cable", "changer-article", "demo", "P1", "--reaffecter", "1=BK", "--reaffecter", "2=BN",
                 "--reaffecter", "3=GY", "--reaffecter", "4=BU", "--simuler", "--", "-W2", "acme:CBL-5G1.5"]) == 0
    sortie = capsys.readouterr().out
    assert "réaffectés : 1 → BK, 2 → BN, 3 → GY, 4 → BU" in sortie and "rien d'écrit" in sortie
    assert main([*db, "cable", "echanger", "demo", "P1", "--", "-W2", "1", "2"]) == 0
    assert "1 " in capsys.readouterr().out
    assert main([*db, "appareil", "externe", "demo", "P1", "--fonction", "capteur", "--", "=A1+FELD-B1", "oui"]) == 0
    assert "capteur externe" in capsys.readouterr().out
    assert main([*db, "liaisons", "definir", "demo", "P1", "1", "70", "130", "--externe"]) == 0
    assert "externe" in capsys.readouterr().out
    assert main([*db, "appareil", "modifier", "demo", "P1", "--article", "volta:RL-48-1W", "--", "-K1"]) == 0
    assert "=A1+S01-K1 : volta:RL-24-1W → volta:RL-48-1W" in capsys.readouterr().out
