"""Câbles et fiches, finitions comme EPLAN : ordre des broches de la fiche cible (« Kabelverbindungen immer nach
Steckerreihenfolge sortieren »), plusieurs conducteurs PE admis (message 003013), paires (Paarindex) et contrôle de paire
séparée, blindage réparti sur plusieurs pages (nom de blindage) et blindage extérieur ou de paire, « Artikel erzeugen »
(article de câble confectionné tiré du schéma), fiche repérée sous son câble (`-W1-X1`, DT subordonné), fiches en
chaîne et connecteur de câble enfiché, câble vers le terrain routé jusqu'à son entrée dans l'armoire ; API, ligne de
commande, échange XML, instantané, macros, droits et verrous (SQLite et PostgreSQL)."""

from __future__ import annotations

import math

import pytest
import yaml

from tableau.bibliotheque.catalogues import ErreurCatalogue, ecrire_article
from tableau.bibliotheque.controle import verifier_bibliotheque
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.db.depot import ErreurDepot
from tableau.db.depot_cables import (
    affecter_conducteur,
    affecter_conducteurs,
    article_depuis_cable,
    blindage_exterieur,
    blindage_par_nom,
    conducteur_par_designation,
    conducteurs_de,
    creer_cable,
    lire_cable,
    modifier_cable,
    pe_multiples,
    poser_blindage,
    poser_cable,
)
from tableau.db.depot_fiches import (
    ajouter_broches,
    apparier_fiches,
    chaine_appariement,
    creer_fiche,
    enficher,
    lire_fiche,
    racine_appariement,
    role_appariement,
)
from tableau.db.depot_projets import ajouter_bornes, creer_bornier, modifier_appareil
from tableau.db.depot_schemas import calculer_schema, creer_page, definir_liaison, definir_potentiel, placer
from tableau.regles import CATALOGUE, VERIFIABLES_EN_LIGNE

from .test_cables import B, S01, X, _fonction, _regles, _scene
from .test_pro_panel_finitions import pr  # noqa: F401  (fixture : schéma et implantation routable de la démonstration)
from .test_vues_ensemble import _potentiel, fiches  # noqa: F401  (fixture : fiche mâle -X2, fiche femelle -X3)


@pytest.fixture
def scene(session):
    return _scene(session)


def _par_conducteur(poses) -> list[tuple[str, str]]:
    return [(a.conducteur.designation, a.texte.split(" → ")[0]) for a in poses]


# --- 1. ordre des broches de la fiche cible -----------------------------------------------------------------


def _fiches_croisees(scene, session, article="acme:CBL-4X0.5-CY"):
    """Page 2 : fiche -X6 (femelle, broches 1 à 4 de gauche à droite) en haut, fiche -X7 (mâle) en bas posée à l'envers
    (4 à 1) ; quatre liaisons verticales coupées par le trait du câble -W6."""
    p = scene["projet"]
    x6 = creer_fiche(session, p, "acme:CON-M12-4F-C", "-X6", "=A1")
    x7 = creer_fiche(session, p, "acme:CON-M12-4M", "-X7", "=A1")
    page = creer_page(session, p, "2", "Fiches", S01)
    for i in range(4):
        placer(session, page, _fonction(x6, str(i + 1)), 57.5 + 10 * i, 60)
        placer(session, page, _fonction(x7, str(4 - i)), 57.5 + 10 * i, 140)
    w6 = creer_cable(session, p, article, "-W6", "=A1")
    poser_cable(session, page, w6, 50, 105, 100, 100)
    return w6, x6, x7, page


def test_ordre_des_broches_de_la_fiche_cible(scene, session):
    w6, _, _, _ = _fiches_croisees(scene, session)
    # `source` (défaut, comme EPLAN) : l'ordre des broches de la fiche source -X6.
    assert _par_conducteur(affecter_conducteurs(session, w6)) == [
        ("BN", "=A1-X6:1"), ("WH", "=A1-X6:2"), ("GN", "=A1-X6:3"), ("YE", "=A1-X6:4")]
    # `broches` : l'ordre des broches de la fiche cible -X7 (Steckerreihenfolge) ; la broche 1 de -X7 est en face de 4.
    poses = affecter_conducteurs(session, w6, "tout", ordre="broches")
    assert [(a.conducteur.designation, a.texte.split(" → ")[1]) for a in poses] == [
        ("BN", "=A1-X7:1"), ("WH", "=A1-X7:2"), ("GN", "=A1-X7:3"), ("YE", "=A1-X7:4")]
    modifier_cable(session, w6, "broches")
    x = lire_cable(session, w6)
    assert x["ordre_affectation"] == "broches"
    assert [k["vers"] for k in x["coupees"]] == [f"=A1-X7:{i}" for i in range(1, 5)]  # liste dans l'ordre des broches


# --- 2. plusieurs conducteurs PE, paires ---------------------------------------------------------------------


def test_plusieurs_conducteurs_pe(scene, session):
    """Deux connexions PE coupées par un câble qui n'admet qu'un conducteur PE : signalé (EPLAN 003013) ; un câble
    qui en admet plusieurs (réglage du câble ou de l'article) les porte sans constat."""
    p, page = scene["projet"], scene["page"]
    definir_potentiel(session, page, 80, 110, nom="PE2", nature="AC", role="PE")  # la 3e liaison devient une liaison PE
    w1 = creer_cable(session, p, "acme:CBL-5G1.5", "-W1", "=A1")
    poser_cable(session, page, w1, 50, 115, 110, 105)
    assert not pe_multiples(w1)
    affecter_conducteurs(session, w1)
    assert ("cable.pe_multiples", "=A1-W1") in _regles(calculer_schema(session, p).constats)
    modifier_cable(session, w1, pe_multiples=True)
    assert w1.proprietes["pe_multiples"] is True and pe_multiples(w1)
    assert ("cable.pe_multiples", "=A1-W1") not in _regles(calculer_schema(session, p).constats)
    # Article à deux conducteurs PE (`pe_multiples: true`) : les deux connexions PE ont leur vert-jaune.
    w2 = creer_cable(session, p, "acme:CBL-4G1.5-2PE", "-W2", "=A1")
    assert pe_multiples(w2) and w2.fonctions[0].articles[0].article.pe_multiples
    d = w1.fonctions[0].definitions_cable[0]
    from tableau.db.depot_schemas import supprimer

    supprimer(session, d)
    from tableau.db.depot_projets import supprimer_appareil

    supprimer_appareil(session, w1)
    poser_cable(session, page, w2, 50, 115, 110, 105)
    poses = dict((t, c) for c, t in _par_conducteur(affecter_conducteurs(session, w2)))
    assert poses[X[2]] in ("GNYE", "GNYE2") and poses[X[4]] in ("GNYE", "GNYE2") and poses[X[2]] != poses[X[4]]
    regles = _regles(calculer_schema(session, p).constats)
    assert not [r for r in regles if r[0] in ("cable.pe_multiples", "cable.pe", "cable.conducteur_manquant")]
    modifier_cable(session, w2, pe_multiples=False)  # réglage du câble : il prime sur l'article
    assert ("cable.pe_multiples", "=A1-W2") in _regles(calculer_schema(session, p).constats)
    assert lire_cable(session, w2)["pe_multiples"] is False


def test_paires_gardees_ensemble(scene, session):
    """Indice de paire (Paarindex) des connexions, posé au point de définition de liaison : les connexions de même
    indice prennent les deux conducteurs d'une même paire ; une paire séparée à la main est signalée."""
    p, page = scene["projet"], scene["page"]
    w = creer_cable(session, p, "acme:CBL-2X2X0.5-PIMF", "-W5", "=A1")
    assert [(f.designation, f.proprietes.get("paire"), f.proprietes.get("blinde_par")) for f in conducteurs_de(w)][:4] == [
        ("WH1", "1.1", "SH1"), ("BN1", "1.2", "SH1"), ("WH2", "2.1", "SH2"), ("BN2", "2.2", "SH2")]
    for x, paire in ((60, "1"), (70, "2"), (80, "1"), (90, "2")):
        definir_liaison(session, page, x, 110, paire=paire)
    with pytest.raises(ErreurDepot, match="paire"):
        definir_liaison(session, page, 100, 110, paire="1/2")
    poser_cable(session, page, w, 50, 125, 95, 125)
    assert _par_conducteur(affecter_conducteurs(session, w)) == [("WH1", X[0]), ("WH2", X[1]), ("BN1", X[2]), ("BN2", X[3])]
    assert not [r for r in _regles(calculer_schema(session, p).constats) if r[0] == "cable.paire"]
    # BN2 sur une connexion de la paire 1 : la paire 1 est portée par deux paires, la paire 2 du câble est séparée.
    affecter_conducteur(session, conducteur_par_designation(w, "BN2"), X[2], B[2])
    affecter_conducteur(session, conducteur_par_designation(w, "BN1"), X[3], B[3])
    paires = [c for c in calculer_schema(session, p).constats if c.regle == "cable.paire"]
    assert len(paires) == 4 and any("paire 1" in c.message and "WH1, BN2" in c.message for c in paires)
    x = lire_cable(session, w)
    assert {k["vers"]: k["paire"] for k in x["coupees"]} == {B[0]: "1", B[1]: "2", B[2]: "1", B[3]: "2"}


# --- 3. blindages : extérieur et de paire, réparti sur plusieurs pages --------------------------------------


def test_blindage_exterieur_et_de_paire(scene, session):
    p, page = scene["projet"], scene["page"]
    w = creer_cable(session, p, "acme:CBL-2X2X0.5-PIMF", "-W5", "=A1")
    fs = {f.designation: f for f in conducteurs_de(w)}
    assert [d for d, f in fs.items() if f.type == "blindage" and blindage_exterieur(f, list(fs.values()))] == ["SH"]
    assert blindage_par_nom(w) is fs["SH"] and blindage_par_nom(w, "SH1") is fs["SH1"]
    with pytest.raises(ErreurDepot, match="blindage 'SH9' inconnu"):
        blindage_par_nom(w, "SH9")
    poser_cable(session, page, w, 50, 115, 95, 115)
    affecter_conducteurs(session, w)  # WH1, BN1, WH2, BN2 sur les quatre premières liaisons
    poser_blindage(session, page, w, 55, 125, 75, 125, None, nom="SH1")  # blindage de la paire 1 : liaisons 1 et 2 seulement
    assert not [c for c in calculer_schema(session, p).constats if c.regle == "cable.blindage_paire"]
    poser_blindage(session, page, w, 55, 130, 85, 130, None, nom="SH1")  # coupe aussi la liaison 3, portée par WH2
    (c,) = [c for c in calculer_schema(session, p).constats if c.regle == "cable.blindage_paire"]
    assert c.objet == f"{X[2]} → {B[2]}" and "WH2" in c.message and "SH1" in c.message
    poser_blindage(session, page, w, 55, 135, 95, 135, None)  # sans nom : le blindage extérieur, autour de tout
    x = lire_cable(session, w)
    assert {k["designation"]: k["exterieur"] for k in x["conducteurs"] if k["type"] == "blindage"} == {
        "SH1": False, "SH2": False, "SH": True}
    assert next(k for k in x["conducteurs"] if k["designation"] == "WH2")["blinde_par"] == "SH2"


def test_blindage_reparti_sur_deux_pages(scene, session):
    """Deux symboles du même blindage (même nom) sur deux pages, chacun avec son point de blindage : un seul blindage,
    relié aux deux bouts ; ses deux liaisons portent le conducteur SH."""
    p, page, x1 = scene["projet"], scene["page"], scene["x1"]
    ajouter_bornes(session, x1, "acme:TB-2.5-PE", 1)                      # -X1:6
    placer(session, page, _fonction(x1, "etage", "6"), 117.5, 60)       # bas en (120, 70)
    x9 = creer_bornier(session, p, "-X9", "=A1+S02")
    ajouter_bornes(session, x9, "acme:TB-2.5-PE", 1)
    page2 = creer_page(session, p, "2", "Suite", S01)
    placer(session, page2, _fonction(x9, "etage", "1"), 117.5, 60)
    w3 = creer_cable(session, p, "acme:CBL-4X0.5-CY", "-W3", "=A1")
    poser_blindage(session, page, w3, 55, 125, 120, 125, "fin", "haut", nom="SH")
    poser_blindage(session, page2, w3, 55, 125, 120, 125, "fin", "haut", nom="SH")
    sh = conducteur_par_designation(w3, "SH")
    assert len(sh.points) == 1 and len(sh.blindages) == 2
    sc = calculer_schema(session, p)
    cc = sc.cables[w3.id]
    bouts = cc.blindes[sh.id]
    assert len(bouts) == 2 and all((c.cable, c.conducteur) == ("=A1-W3", "SH") for c in bouts)
    assert {c.b.designation if c.a.designation == "=A1-W3:SH" else c.a.designation for c in bouts} == {
        "=A1+S01-X1:6", "=A1+S02-X9:1"}
    x = lire_cable(session, w3, sc)
    k = next(k for k in x["conducteurs"] if k["designation"] == "SH")
    assert k["dessine"] and len(k["connexions_blindage"]) == 1


# --- 4. « Artikel erzeugen » ------------------------------------------------------------------------------------


def test_article_cree_depuis_le_schema(scene, session, copie_demo):
    p = scene["projet"]
    w6, _, _, _ = _fiches_croisees(scene, session)
    affecter_conducteurs(session, w6)
    modifier_appareil(session, w6, libelle="Câble capteur, -X6 vers -X7")
    from tableau.db.depot_cables import regler_longueur

    regler_longueur(session, w6, "1,5")
    a = article_depuis_cable(session, w6, "CBL-M12-X6X7-1.5M")
    assert a.cle == "acme:CBL-M12-X6X7-1.5M" and a.categorie == "cable/confectionne"
    assert [(x.nom, x.article) for x in a.fiches] == [("X6", "acme:CON-M12-4F-C"), ("X7", "acme:CON-M12-4M")]
    assert [(f.designation, f.debut, f.fin) for f in a.fonctions if not f.principale and f.definition == "conducteur"] == [
        ("BN", "X6:1", "X7:4"), ("WH", "X6:2", "X7:3"), ("GN", "X6:3", "X7:2"), ("YE", "X6:4", "X7:1")]
    assert a.attributs["longueur"].valeur == 1.5 and a.designation == {"fr": "Câble capteur, -X6 vers -X7"}
    cible = ecrire_article(copie_demo, a)
    assert cible.name == "articles-crees.yaml" and "CBL-M12-X6X7-1.5M" in cible.read_text(encoding="utf-8")
    with pytest.raises(ErreurCatalogue, match="déjà dans"):
        ecrire_article(copie_demo, a)
    ecrire_article(copie_demo, a, remplacer=True)
    with pytest.raises(ErreurCatalogue, match="déjà défini"):
        ecrire_article(copie_demo, article_depuis_cable(session, w6, "CBL-5G1.5"))
    with pytest.raises(ErreurCatalogue, match="fabricant"):
        ecrire_article(copie_demo, article_depuis_cable(session, w6, "X", fabricant="inconnu"))
    # Relu et vérifié avec le profil : sans erreur ; chargé, il se pose comme un câble confectionné.
    biblio = lire_bibliotheque(copie_demo)
    from tableau.standard.moteur import MoteurStandard
    from tableau.profil import lire_profil

    lu = lire_profil(copie_demo)
    constats = verifier_bibliotheque(biblio.bibliotheque, MoteurStandard.depuis_profil(lu.profil))
    assert not [c for c in constats if c.gravite == "erreur" and "X6X7" in (c.objet or "")]
    from .test_projets import charger_demo

    charger_demo(session, copie_demo)
    w8 = creer_cable(session, p, "acme:CBL-M12-X6X7-1.5M", "-W8", "=A1")
    assert sorted(x.identifiant for x in w8.fiches_cable) == ["-W8-X6", "-W8-X7"] and w8.proprietes == {"longueur": 1.5}
    # Sans fiche au bout de ses connexions, un câble n'est pas confectionné.
    w9 = creer_cable(session, p, "acme:CBL-5G1.5", "-W9", "=A1")
    with pytest.raises(ErreurDepot, match="aucune fiche"):
        article_depuis_cable(session, w9, "R")


# --- 5. fiche repérée sous son câble ----------------------------------------------------------------------------


def test_fiches_reperees_sous_le_cable(scene, session, moteur):
    from tableau.db.depot_reperes import numeroter_reperes
    from tableau.standard.reperage import Reperage
    from tableau.standard.schema import RegleReperage

    r = moteur.reperage
    lu = r.lire("-W1-X1")
    assert (lu.lettre, lu.n, lu.parent) == ("X", 1, "-W1") and r.lire("-W1").parent is None
    assert r.lire("-W1-X") is None and r.lire("W1-X1") is None and r.verifier("-W1-X1") == []
    assert r.sous_repere("-W1", "X2") == "-W1-X2" and r.proposer("X", ["-W1-X1"]) == "-X1"
    sans = Reperage(RegleReperage(sous_reperes=False), moteur.reperage.lettres.values())
    assert sans.lire("-W1-X1") is None and sans.sous_repere("-W1", "X1") is None
    p = scene["projet"]
    w4 = creer_cable(session, p, "acme:CBL-M12-4-2M", "-W4", "=A1")
    assert sorted(x.repere for x in w4.fiches_cable) == ["=A1-W4-X1", "=A1-W4-X2"]
    modifier_appareil(session, w4, identifiant="-W7")  # le câble renommé : ses fiches le suivent
    assert sorted(x.identifiant for x in w4.fiches_cable) == ["-W7-X1", "-W7-X2"]
    rapport = numeroter_reperes(session, p, simuler=True)
    assert all(not c.apres.endswith("-X1") or "-W" in c.apres for c in rapport.changements)
    numeroter_reperes(session, p)
    assert sorted(x.identifiant for x in w4.fiches_cable) == [f"{w4.identifiant}-X1", f"{w4.identifiant}-X2"]


# --- 6. fiches en chaîne, connecteur de câble enfiché ------------------------------------------------------------


def test_fiches_en_chaine(fiches, session):  # noqa: F811
    p, x1, x2, x3 = fiches["projet"], fiches["x1"], fiches["x2"], fiches["x3"]
    xi = creer_fiche(session, p, identifiant="-X4", structure=S01)  # adaptateur : broches paires (mâle et femelle)
    ajouter_broches(session, xi, "paire", 4)
    apparier_fiches(session, x2, xi)
    assert _potentiel(calculer_schema(session, p), x1, "1") != _potentiel(calculer_schema(session, p), x1, "3")
    apparier_fiches(session, xi, x3)  # -X2 → -X4 → -X3 : une chaîne de trois fiches
    assert role_appariement(xi) == "intermediaire" and racine_appariement(x3) is x2
    assert [a.identifiant for a in chaine_appariement(xi)] == ["-X2", "-X4", "-X3"]
    sc = calculer_schema(session, p)
    assert _potentiel(sc, x1, "1") == _potentiel(sc, x1, "3")  # broches de même numéro de la chaîne : même potentiel
    assert not [c for c in sc.constats if c.regle == "fiche.appariement"]
    x = lire_fiche(session, x3, sc)
    assert x["chaine"] == ["=A1+S01-X2", "=A1+S01-X4", "=A1+S01-X3"] and x["broches"][0]["exterieur"] == ["=A1+S01-X1:1"]
    # Plan de fiche : la chaîne sous sa première fiche.
    from tableau.exports.contexte import _fiches

    lignes, broches = _fiches(session, p, sc, lambda r: True, "fr", "fr")
    assert {b["fiche"] for b in broches} == {"=A1+S01-X2"}
    assert next(f for f in lignes if f["fiche"] == "=A1+S01-X2")["chaine"] == "=A1+S01-X2 = =A1+S01-X4 = =A1+S01-X3"
    # Une chaîne ne boucle pas ; une fiche mâle seule ne reçoit pas de fiche.
    xj = creer_fiche(session, p, identifiant="-X5", structure=S01)
    ajouter_broches(session, xj, "paire", 4)
    xk = creer_fiche(session, p, identifiant="-X8", structure=S01)
    ajouter_broches(session, xk, "paire", 4)
    apparier_fiches(session, xj, xk)
    with pytest.raises(ErreurDepot, match="bouclerait"):
        apparier_fiches(session, xk, xj)
    with pytest.raises(ErreurDepot, match="n'est pas une fiche femelle"):
        apparier_fiches(session, xj, x2)


def test_connecteur_de_cable_enfiche(scene, session):
    from tableau.db.verrous import ErreurVerrou, prendre

    p = scene["projet"]
    w4 = creer_cable(session, p, "acme:CBL-M12-4-2M", "-W4", "=A1")
    f = {x.fiche_cable: x for x in w4.fiches_cable}  # X1 femelle (surmoulée), X2 mâle
    embase_f = creer_fiche(session, p, "acme:CON-M12-4F", "-X10", "=A1")
    embase_m = creer_fiche(session, p, "acme:CON-M12-4M", "-X11", "=A1")
    assert enficher(session, f["X2"], embase_f) == (f["X2"], embase_f)   # la fiche mâle du câble porte l'appariement
    assert enficher(session, f["X1"], embase_m) == (embase_m, f["X1"])   # l'embase mâle porte l'appariement
    x = lire_cable(session, w4)
    assert {k["nom"]: k["enfichee"] for k in x["fiches"]} == {"X1": ["=A1-X11"], "X2": ["=A1-X10"]}
    # L'embase verrouillée par un autre : refusé.
    embase = creer_fiche(session, p, "acme:CON-M12-4F", "-X12", "=A1")
    autre = creer_cable(session, p, "acme:CBL-M12-4-2M", "-W5", "=A1")
    session.commit()
    prendre(session, embase, "autre")
    session.commit()
    with pytest.raises(ErreurVerrou):
        enficher(session, next(x for x in autre.fiches_cable if x.fiche_cable == "X2"), embase)
    session.rollback()


# --- 7. câble vers le terrain routé jusqu'à son entrée dans l'armoire --------------------------------------------


def test_cable_vers_le_terrain_route_jusqu_a_l_entree(pr, session):  # noqa: F811
    from tableau.db.depot_implantation import ajouter_objet, supprimer
    from tableau.db.depot_routage import controler_routage, entrees, longueur_m, router

    from .test_pro_panel_finitions import _cable

    w1 = _cable(session, pr)
    k1 = next(a for a in pr["projet"].appareils if a.identifiant == "-K1")
    modifier_appareil(session, k1, structure="=A1+FELD")  # -K1 sur le terrain : -W1 sort de l'armoire
    assert entrees(session, pr["face"]).cables == []      # sans entrée, il n'est pas routé ici
    e1 = ajouter_objet(session, pr["face"], "entree_cable", 90, 340)
    assert (e1.designation, e1.largeur, e1.hauteur) == ("EC1", 20, 20)
    with pytest.raises(ErreurDepot, match="entrée de câble inconnue"):
        modifier_cable(session, w1, entree="EC9")
    modifier_cable(session, w1, entree="EC1", longueur_exterieure="12,5")
    assert w1.proprietes["entree_armoire"] == "EC1" and w1.proprietes["longueur_exterieure"] == 12.5
    (c,) = entrees(session, pr["face"]).cables
    assert (c.entree, c.exterieure, c.source, c.cible) == ("EC1", 12.5, ["=A1+S01-G1"], ["EC1"])
    assert c.b.position[:2] == (100, 800 - 350)
    r = router(session, pr["face"])
    (x,) = r.cables
    assert x["statut"] == "route" and x["entree"] == "EC1" and x["reserve_vers"] == 0
    assert x["longueur_proposee"] == "ecrite" and w1.proprietes["longueur"] == round(longueur_m(x["longueur"]) + 12.5, 3)
    assert not [k for k in controler_routage(session, pr["projet"]) if k.regle == "implantation.longueur_cable"]
    x = lire_cable(session, w1)
    assert (x["entree"], x["longueur_exterieure"]) == ("EC1", 12.5)
    # Longueur extérieure changée : le routage est périmé, la longueur proposée suit.
    modifier_cable(session, w1, longueur_exterieure=20)
    r = router(session, pr["face"])
    assert math.isclose(w1.proprietes["longueur"], longueur_m(r.cables[0]["longueur"]) + 20)
    # L'entrée supprimée : signalé (vérifiable en ligne).
    supprimer(session, e1)
    sc = calculer_schema(session, pr["projet"])
    assert ("cable.entree", "=A1+S01-W1") in _regles(sc.constats)
    from tableau.db.en_ligne import constats_locaux

    assert "cable.entree" in [k.regle for k in constats_locaux(session, pr["projet"], [w1], [])]


def test_regles_au_catalogue():
    for code in ("cable.pe_multiples", "cable.paire", "cable.blindage_paire", "cable.entree"):
        assert code in CATALOGUE
    assert "cable.entree" in VERIFIABLES_EN_LIGNE and "cable.paire" in VERIFIABLES_EN_LIGNE  # sur le périmètre de l'écriture


# --- échange XML, instantané, macros --------------------------------------------------------------------------


def test_xml_instantane_et_macro(scene, session, copie_demo):
    from tableau.db.depot_implantation import ajouter_objet
    from tableau.db.depot_macros import creer_macro, inserer_macro
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import instantane
    from tableau.exports.xml_projet import exporter_xml

    from .test_macros_complements import _ecrire, _recharger
    from .test_projets import charger_demo

    p, page = scene["projet"], scene["page"]
    profil = charger_demo(session, copie_demo)
    definir_liaison(session, page, 60, 110, paire="1.1")
    implantation = creer_page(session, p, "31", "Implantation", S01, type_="implantation", echelle="1:5")
    ajouter_objet(session, implantation, "entree_cable", 90, 340, article="acme:PG-M20")
    w = creer_cable(session, p, "acme:CBL-5G1.5", "-W1", "=A1")
    modifier_cable(session, w, pe_multiples=True, entree="EC1", longueur_exterieure=4)
    x2, x3 = creer_fiche(session, p, "acme:CON-M12-4M", "-X2", S01), creer_fiche(session, p, "acme:CON-M12-4F", "-X3", S01)
    apparier_fiches(session, x2, x3)
    i = instantane(session, p)
    assert any("/paire 1.1" in d for d in i["pages"][f"{S01}/1"]["definitions_liaison"])
    assert next(a for a in i["appareils"] if a["repere"] == "=A1-W1")["proprietes"]["entree_armoire"] == "EC1"
    xml = exporter_xml(session, p)
    texte = xml.decode() if isinstance(xml, bytes) else xml
    assert 'paire="1.1"' in texte and 'type="entree_cable"' in texte
    importer_xml(session, xml, code="P2")
    j = instantane(session, projet_par_code(session, p.profil, "P2"))
    assert j["pages"][f"{S01}/1"]["definitions_liaison"] == i["pages"][f"{S01}/1"]["definitions_liaison"]
    assert j["pages"][f"{S01}/31"]["objets_implantation"] == i["pages"][f"{S01}/31"]["objets_implantation"]
    assert next(a for a in j["appareils"] if a["repere"] == "=A1-W1")["proprietes"] == {
        "pe_multiples": True, "entree_armoire": "EC1", "longueur_exterieure": 4.0}
    # Macro : l'indice de paire du point de définition de liaison est repris à l'insertion.
    m = creer_macro(session, page, "paires", (40, 40, 140, 170))
    assert any(d.get("paire") == "1.1" for d in m["variantes"][0]["definitions_liaison"])
    _ecrire(copie_demo, m)
    _recharger(session, profil, copie_demo)
    p2 = creer_page(session, p, "9", "Copie", S01)
    inserer_macro(session, p2, "paires", 0, 0)
    assert [d.paire for d in p2.definitions_liaison] == ["1.1"]


# --- API et ligne de commande ---------------------------------------------------------------------------------


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        w6, x6, x7, page2 = _fiches_croisees(sc, s)
        affecter_conducteurs(s, w6)
        embase = creer_fiche(s, sc["projet"], "acme:CON-M12-4F", "-X10", "=A1")
        implantation = creer_page(s, sc["projet"], "31", "Implantation", S01, type_="implantation", echelle="1:5")
        s.commit()
        ids = {k: str(v.id) for k, v in (("w6", w6), ("x7", x7), ("embase", embase), ("page", sc["page"]),
                                          ("implantation", implantation), ("projet", sc["projet"]))}
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    assert c.patch(f"/appareils/{ids['w6']}/cable", json={"ordre": "broches", "pe_multiples": True}).status_code == 200
    r = c.post(f"/pages/{ids['implantation']}/objets_implantation", json={"type": "entree_cable", "x": 90, "y": 340})
    assert r.status_code == 200
    assert c.patch(f"/appareils/{ids['w6']}/cable", json={"entree": "EC1", "longueur_exterieure": "3,5"}).status_code == 200
    assert c.patch(f"/appareils/{ids['w6']}/cable", json={"entree": "EC7"}).status_code == 422
    x = c.get(f"/appareils/{ids['w6']}/cable").json()
    assert (x["ordre_affectation"], x["pe_multiples"], x["entree"], x["longueur_exterieure"]) == ("broches", True, "EC1", 3.5)
    assert c.patch(f"/appareils/{ids['w6']}/cable", json={"entree": "", "longueur_exterieure": None}).status_code == 200
    assert c.get(f"/appareils/{ids['w6']}/cable").json()["entree"] is None
    r = c.get(f"/appareils/{ids['w6']}/article_cable", params={"reference": "CBL-API"}).json()
    assert r["cle"] == "acme:CBL-API" and r["article"]["fiches"][0] == {"nom": "X6", "article": "acme:CON-M12-4F-C"}
    assert yaml.safe_load(r["yaml"])["articles"][0]["reference"] == "CBL-API"
    assert c.post(f"/appareils/{ids['x7']}/enficher", json={"embase": ids["embase"]}).status_code == 200
    assert c.get(f"/appareils/{ids['embase']}/fiche").json()["appariee"]["repere"] == "=A1-X7"
    assert c.post(f"/appareils/{ids['x7']}/enficher", json={}).status_code == 422
    r = c.post(f"/pages/{ids['page']}/definitions_liaison", json={"x": 60, "y": 110, "paire": "3"})
    assert r.status_code == 200
    assert "P3" in c.get(f"/pages/{ids['page']}.svg").text
    assert 'data-objet="entree_cable"' in c.get(f"/pages/{ids['implantation']}.svg").text


def test_cli(tmp_path, capsys, copie_demo):
    from tableau.cli import main

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(copie_demo), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "1", "--structure", "=A1+S01"]) == 0
    assert main([*db, "cable", "ajouter", "demo", "P1", "acme:CBL-M12-4-2M", "--structure", "=A1", "--ordre", "broches"]) == 0
    assert "fiche X1 : =A1-W1-X1" in capsys.readouterr().out
    assert main([*db, "cable", "regler", "demo", "P1", "--pe-multiples", "oui", "--longueur-exterieure", "7", "--", "-W1"]) == 0
    assert "plusieurs PE admis ; 7 m hors de l'armoire" in capsys.readouterr().out
    assert main([*db, "cable", "regler", "demo", "P1", "--entree", "EC1", "--", "-W1"]) == 1  # entrée inconnue
    assert "entrée de câble inconnue" in capsys.readouterr().err
    assert main([*db, "fiche", "ajouter", "demo", "P1", "acme:CON-M12-4F", "--structure", "=A1", "--identifiant=-X10"]) == 0
    assert main([*db, "fiche", "enficher", "demo", "P1", "--", "-W1-X2", "-X10"]) == 0
    assert "=A1-W1-X2 (mâle) enfichée dans =A1-X10 (femelle)" in capsys.readouterr().out
    assert main([*db, "cable", "montrer", "demo", "P1", "--", "-W1"]) == 0
    sortie = capsys.readouterr().out
    assert "plusieurs PE admis" in sortie and "fiche X2 : =A1-W1-X2 (acme:CON-M12-4M) enfichée : =A1-X10" in sortie
    assert main([*db, "cable", "article", "demo", "P1", "--dossier", str(copie_demo), "--reference", "CBL-CLI", "--simuler",
                 "--", "-W1"]) == 0
    assert "simulation : rien d'écrit" in capsys.readouterr().out
    assert not (copie_demo / "bibliotheque" / "catalogues" / "articles-crees.yaml").exists()
    assert main([*db, "cable", "article", "demo", "P1", "--dossier", str(copie_demo), "--reference", "CBL-CLI", "--", "-W1"]) == 0
    assert "écrit :" in capsys.readouterr().out
    assert main([*db, "cable", "article", "demo", "P1", "--dossier", str(copie_demo), "--reference", "CBL-CLI", "--", "-W1"]) == 1
    assert "déjà dans" in capsys.readouterr().err
    assert main([*db, "profil", "verifier", str(copie_demo)]) == 0
