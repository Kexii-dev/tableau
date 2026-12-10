"""Topologie entre armoires, comme le module Topology d'EPLAN (E-09-058, 060 à 066, 069, 071, 072, 078, 079, 081) :
page de topologie, points et chemins de routage, points de routage de structure, cibles, commande « Router » (plus
court chemin), longueur de connexion et de câble tirée du réseau, composée avec le routage des armoires, type de chemin
et taux de remplissage ; contrôles, API, ligne de commande, échange XML, instantané, annulation, copie de page, rendu
(SQLite et PostgreSQL)."""

from __future__ import annotations

import math

import pytest

from tableau.db import depot_topologie as dt
from tableau.db.depot import ErreurDepot
from tableau.db.depot_cables import creer_cable, modifier_cable, poser_cable, regler_longueur
from tableau.db.depot_projets import ajouter_appareil, repere_structure
from tableau.db.depot_schemas import controler_schema, creer_page, supprimer

from .test_cables import _scene


@pytest.fixture
def scene(session):
    """La scène des câbles (bornier -X1 en +S01, capteur -B1 en +FELD, cinq liaisons) et une page de topologie 1:100 :
    armoire +S01 (point de structure PR1) — CR1 (30 m) — PR2 — CR2 (20 m) — capteur -B1 (cible)."""
    s = _scene(session)
    p = s["projet"]
    topo = creer_page(session, p, "90", "Plan de situation", "=A1", type_="topologie")
    pr1 = dt.ajouter_point(session, topo, 50, 50, structure="+S01")
    pr2 = dt.ajouter_point(session, topo, 350, 50)
    b1 = dt.ajouter_cible(session, topo, s["b1"], 350, 250)
    cr1 = dt.ajouter_chemin(session, topo, [[50, 50], [350, 50]])
    cr2 = dt.ajouter_chemin(session, topo, [[350, 50], [350, 250]])
    return {**s, "topo": topo, "pr1": pr1, "pr2": pr2, "cible": b1, "cr1": cr1, "cr2": cr2}


def _regles(constats, prefixe="topologie."):
    return sorted((c.regle, c.objet) for c in constats if c.regle.startswith(prefixe))


# --- réseau ---------------------------------------------------------------------------------------------------------


def test_page_points_chemins_cibles(scene, session):
    topo, pr1, pr2, cr1, cr2 = (scene[k] for k in ("topo", "pr1", "pr2", "cr1", "cr2"))
    assert topo.type == "topologie" and topo.echelle == 100  # 1:100 par défaut
    assert (pr1.designation, pr1.structure.texte, pr2.designation) == ("PR1", "+S01", "PR2")
    assert (cr1.designation, cr1.depart, cr1.arrivee) == ("CR1", pr1, pr2)
    assert (cr2.depart, cr2.arrivee) == (pr2, scene["cible"]) and dt.nom(scene["cible"]) == "=A1+FELD-B1"
    # Longueur automatique : longueur dessinée × échelle ; la longueur saisie l'emporte.
    assert (dt.longueur_auto(cr1), dt.longueur_routage(cr1)) == (30.0, 30.0)
    dt.modifier(session, cr1, longueur="42,5", type_chemin="chemin de câbles", section=5000)
    assert (dt.longueur_auto(cr1), dt.longueur_routage(cr1)) == (30.0, 42.5)
    assert cr1.proprietes == {"type_chemin": "chemin de câbles", "section": 5000.0}
    dt.modifier(session, cr1, longueur="")
    assert dt.longueur_routage(cr1) == 30.0
    # Refus : hors d'une page de topologie, doublons, câble comme cible, chemin en boucle.
    with pytest.raises(ErreurDepot, match="pas une page de topologie"):
        dt.ajouter_point(session, scene["page"], 10, 10)
    with pytest.raises(ErreurDepot, match="déjà un point de routage de structure"):
        dt.ajouter_point(session, topo, 100, 200, structure="+S01")
    with pytest.raises(ErreurDepot, match="inconnue du projet"):
        dt.ajouter_point(session, topo, 100, 200, structure="+S99")
    with pytest.raises(ErreurDepot, match="déjà une cible"):
        dt.ajouter_cible(session, topo, "-B1", 100, 200)
    with pytest.raises(ErreurDepot, match="déjà un point de routage ou une cible"):
        dt.ajouter_point(session, topo, 350, 50.5)
    w = creer_cable(session, scene["projet"], "acme:CBL-5G1.5", "-W1", "=A1")
    with pytest.raises(ErreurDepot, match="est un câble"):
        dt.ajouter_cible(session, topo, w, 100, 200)
    with pytest.raises(ErreurDepot, match="même endroit"):
        dt.ajouter_chemin(session, topo, [[50, 50], [100, 100], [50, 50]])
    with pytest.raises(ErreurDepot, match="déjà prise"):
        dt.modifier(session, pr2, designation="PR1")
    with pytest.raises(ErreurDepot, match="deux sommets"):
        dt.ajouter_chemin(session, topo, [[1, 1]])


def test_bout_libre_point_cree_et_chemin_coupe(scene, session):
    topo = scene["topo"]
    # Un chemin terminé dans le vide reçoit un point de routage à ce bout.
    c = dt.ajouter_chemin(session, topo, "350,50; 500,50; 500,150")
    assert c.depart is scene["pr2"] and (c.arrivee.type, c.arrivee.designation, c.arrivee.x, c.arrivee.y) == ("point", "PR3", 500, 150)
    # Un point posé sur le milieu d'un chemin le coupe en deux ; une longueur saisie se partage au prorata.
    dt.modifier(session, scene["cr1"], longueur=60)
    p = dt.ajouter_point(session, topo, 150, 50)
    suite = next(o for o in topo.objets_topologie if o.type == "chemin" and o.depart is p)
    assert scene["cr1"].arrivee is p and scene["cr1"].points == [[50, 50], [150, 50]] and suite.arrivee is scene["pr2"]
    assert (scene["cr1"].longueur, suite.longueur, suite.points) == (20, 40, [[150, 50], [350, 50]])
    # Déplacer un point emmène les bouts des chemins accrochés ; supprimer un point laisse un bout libre, signalé.
    dt.deplacer(session, p, 150, 80)
    assert scene["cr1"].points[-1] == [150, 80] and suite.points[0] == [150, 80]
    supprimer(session, c.arrivee)
    session.refresh(c)
    assert c.arrivee is None
    assert ("topologie.chemin", c.designation) in _regles(dt.controler_reseau(session, scene["projet"]))
    isole = dt.ajouter_point(session, topo, 20, 250)
    assert ("topologie.chemin", isole.designation) in _regles(dt.controler_reseau(session, scene["projet"]))
    # Déplacer un chemin : translaté, ses bouts se raccrochent à ce qu'ils touchent.
    dt.deplacer(session, c, 20, 250)
    assert c.depart is isole and c.points[0] == [20, 250] and c.arrivee is None


# --- router ---------------------------------------------------------------------------------------------------------


def test_router_connexions_par_le_plus_court_chemin(scene, session):
    p = scene["projet"]
    with pytest.raises(ErreurDepot, match="aucun réseau"):
        dt.router(session, creer_projet_vide(session))
    r = dt.router(session, p)
    assert len(r.connexions) == 5 and r.cables == []  # cinq liaisons de -X1 (+S01) à -B1 (+FELD), sans câble
    x = r.connexions[0]
    assert (x["statut"], x["bout_de"], x["bout_vers"]) == ("route", "PR1", "=A1+FELD-B1")
    assert x["chemin"] == ["CR1", "CR2"] and x["noeuds"] == ["PR1", "PR2", "=A1+FELD-B1"]
    # 30 m + 20 m dans le réseau, plus la longueur supplémentaire du standard (une fois), au mm.
    supplement = r.parametres["longueur_supplementaire"]
    assert x["longueur_reseau"] == 50000 and x["longueur"] == round(50000 + supplement)
    assert dt.etat(session, p) == (r, False)
    # Un raccourci plus court est pris ; la longueur d'un point traversé s'ajoute.
    dt.ajouter_chemin(session, scene["topo"], [[50, 50], [350, 250]], longueur=40)
    assert dt.etat(session, p)[1] is True  # réseau changé : routage périmé
    assert ("topologie.routage_perime", None) in _regles(controler_schema(session, p))
    r = dt.router(session, p)
    assert r.connexions[0]["chemin"] == ["CR3"] and r.connexions[0]["longueur_reseau"] == 40000
    dt.modifier(session, scene["pr1"], longueur="15")
    r = dt.router(session, p)
    assert r.connexions[0]["chemin"] == ["CR3"] and r.connexions[0]["longueur_reseau"] == 55000
    assert _regles(controler_schema(session, p)) == []


def creer_projet_vide(session):
    from tableau.db.depot_projets import creer_projet

    return creer_projet(session, "demo", "P2", "Projet deux")


def test_sans_bout_sans_chemin_et_chemin_genere(scene, session):
    p, topo = scene["projet"], scene["topo"]
    # Chemin CR2 supprimé : la cible n'est plus reliée ; au routage, un chemin généré la relie au point le plus proche.
    supprimer(session, scene["cr2"])
    r = dt.router(session, p)
    genere = next(o for o in topo.objets_topologie if o.type == "chemin" and o.proprietes.get("genere"))
    assert (genere.depart, genere.arrivee) == (scene["cible"], scene["pr2"])
    assert dt.longueur_auto(genere) == 0 and r.connexions[0]["longueur_reseau"] == 30000  # sa longueur n'est pas calculée
    dt.modifier(session, genere, longueur=3)
    assert dt.router(session, p).connexions[0]["longueur_reseau"] == 33000
    assert len([o for o in topo.objets_topologie if o.type == "chemin"]) == 2  # il reste, pas refait à chaque routage
    # Plus de route : sans chemin.
    supprimer(session, scene["cr1"])
    r = dt.router(session, p)
    assert {x["statut"] for x in r.connexions} == {"sans_chemin"}
    assert ("topologie.non_routable", "=A1+S01-X1") in _regles(controler_schema(session, p))
    # Plus de cible ni de point de structure pour -B1 : sans bout.
    supprimer(session, scene["cible"])
    r = dt.router(session, p)
    assert {(x["statut"], x["manque"]) for x in r.connexions} == {("sans_bout", "=A1+FELD-B1")}
    textes = [c.message for c in controler_schema(session, p) if c.regle == "topologie.non_routable"]
    assert any("=A1+FELD-B1 n'a ni cible ni point de routage de structure" in t for t in textes)
    # Un point de routage de structure +FELD tient lieu de bout à tous les appareils du terrain.
    dt.ajouter_point(session, topo, 350, 250, structure="+FELD")
    dt.ajouter_chemin(session, topo, [[50, 50], [350, 250]])
    r = dt.router(session, p)
    assert {(x["statut"], x["bout_vers"]) for x in r.connexions} == {("route", "PR3")}


def test_cable_chemin_commun_longueur_et_remplissage(scene, session):
    p, page = scene["projet"], scene["page"]
    w1 = creer_cable(session, p, "acme:CBL-5G1.5", "-W1", "=A1")
    poser_cable(session, page, w1, 50, 105, 110, 105)  # coupe les cinq liaisons
    dt.modifier(session, scene["cr1"], type_chemin="chemin de câbles", section=2000)
    dt.modifier(session, scene["cr2"], type_chemin="tube")
    r = dt.router(session, p)
    assert r.connexions == []
    (c,) = r.cables
    assert (c["repere"], c["statut"], c["conducteurs"], c["chemin"]) == ("=A1-W1", "route", 5, ["CR1", "CR2"])
    assert c["longueur_reseau"] == 50000 and c["types_chemin"] == "chemin de câbles;tube"
    # Sans partie routée dans une armoire : réseau + longueur supplémentaire, au décimètre supérieur.
    supplement = r.parametres["longueur_supplementaire"]
    assert c["longueur_proposee"] == "ecrite"
    assert w1.proprietes["longueur"] == math.ceil((50000 + supplement) / 100) / 10 and w1.proprietes["longueur_routee"] is True
    # Remplissage : la section du câble (Ø 9,8 mm) rapportée à la section utile du chemin.
    cr1 = next(x for x in r.remplissage if x["designation"] == "CR1")
    assert (cr1["cables"], cr1["connexions"], cr1["section_occupee"]) == (1, 0, round(math.pi * 9.8 ** 2 / 4, 1))
    assert cr1["taux"] == round(100 * math.pi * 9.8 ** 2 / 4 / 2000, 1)
    assert next(x for x in r.remplissage if x["designation"] == "CR2")["taux"] is None  # sans section utile : pas de taux
    # Longueur extérieure saisie : elle remplace celle du réseau (saisie > réseau).
    modifier_cable(session, w1, longueur_exterieure="12,5")
    assert dt.router(session, p).cables[0]["longueur_proposee"] == "ecrite" and w1.proprietes["longueur"] == 12.5
    modifier_cable(session, w1, longueur_exterieure="")
    # Longueur du câble saisie à la main : gardée.
    regler_longueur(session, w1, 80)
    assert dt.router(session, p).cables[0]["longueur_proposee"] == "saisie" and w1.proprietes["longueur"] == 80
    d = dt.lire(session, p)
    assert d["etat"] == "a_jour" and d["routes"] == 1 and d["non_routes"] == 0 and len(d["pages"][0]["objets"]) == 5
    assert "=A1+S01-X1" in d["appareils_libres"] and d["structures_libres"] == ["+FELD"]


def test_point_de_structure_le_plus_precis_et_cible_d_abord(scene, session):
    p, topo = scene["projet"], scene["topo"]
    repere_structure(session, p, "+", "S01.R1", "Rangée 1")
    k9 = ajouter_appareil(session, p, "-K9", "=A1+S01.R1", "acme:SNS-PNP-M18")
    r = dt.reseau(session, p)
    assert r.bout(k9) is scene["pr1"] and r.bout(scene["b1"]) is scene["cible"]  # +S01.R1 est dans +S01
    fin = dt.ajouter_point(session, topo, 50, 150, structure="+S01.R1")
    assert dt.reseau(session, p).bout(k9) is fin and dt.reseau(session, p).bout(scene["x1"]) is scene["pr1"]
    assert dt.objet_par_nom(session, p, "+S01.R1") is fin and dt.objet_par_nom(session, p, "-B1") is scene["cible"]


# --- composition avec le routage des armoires --------------------------------------------------------------------------


from .test_pro_panel_finitions import pr  # noqa: E402, F401  (fixture : schéma et implantation routable de la démonstration)


def test_longueur_composee_armoire_et_reseau(pr, session):  # noqa: F811
    """-W1 sort de +S01 par EC1 et va au terrain : longueur = partie routée dans l'armoire + réseau de topologie."""
    from tableau.db.depot_implantation import ajouter_objet
    from tableau.db.depot_projets import modifier_appareil
    from tableau.db.depot_routage import controler_routage, longueur_m, router

    from .test_pro_panel_finitions import _cable

    p = pr["projet"]
    w1 = _cable(session, pr)
    k1 = next(a for a in p.appareils if a.identifiant == "-K1")
    modifier_appareil(session, k1, structure="=A1+FELD")
    e1 = ajouter_objet(session, pr["face"], "entree_cable", 90, 340)
    modifier_cable(session, w1, entree=e1.designation)
    topo = creer_page(session, p, "90", "Plan", "=A1", type_="topologie", echelle="1:50")
    dt.ajouter_point(session, topo, 50, 50, structure="+S01")
    dt.ajouter_cible(session, topo, k1, 250, 50)
    dt.ajouter_chemin(session, topo, [[50, 50], [250, 50]])  # 200 mm à 1:50 = 10 m
    # Topologie d'abord : la partie dans l'armoire manque encore.
    rt = dt.router(session, p)
    (c,) = rt.cables
    assert c["longueur_reseau"] == 10000 and c["longueur_proposee"] == "partiel" and "longueur" not in w1.proprietes
    # Puis l'armoire : sa partie routée + le réseau, au décimètre supérieur.
    r = router(session, pr["face"])
    (x,) = r.cables
    assert x["longueur_proposee"] == "ecrite" and w1.proprietes["longueur"] == longueur_m(x["longueur"] + 10000)
    assert not [k for k in controler_routage(session, p) if k.regle == "implantation.longueur_cable"]
    # Et dans l'autre ordre : le routage de la topologie reprend la partie de l'armoire.
    dt.modifier(session, dt.objet_par_nom(session, p, "CR1"), longueur=25)
    assert dt.router(session, p).cables[0]["longueur_proposee"] == "ecrite"
    assert w1.proprietes["longueur"] == longueur_m(x["longueur"] + 25000)
    # Longueur extérieure saisie : elle remplace le réseau, des deux côtés.
    modifier_cable(session, w1, longueur_exterieure=7)
    dt.router(session, p)
    assert w1.proprietes["longueur"] == round(longueur_m(x["longueur"]) + 7, 3)
    router(session, pr["face"])
    assert w1.proprietes["longueur"] == round(longueur_m(x["longueur"]) + 7, 3)
