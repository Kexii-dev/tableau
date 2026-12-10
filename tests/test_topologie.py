"""Topologie entre armoires, comme le module Topology d'EPLAN (E-09-058, 060 à 066, 069, 071, 072, 078, 079, 081) :
page de topologie, points et chemins de routage, points de routage de structure, cibles, commande « Router » (plus
court chemin), longueur de connexion et de câble tirée du réseau, composée avec le routage des armoires, type de chemin
et taux de remplissage ; contrôles, API, ligne de commande, échange XML, instantané, annulation, copie de page, rendu
(SQLite et PostgreSQL)."""

from __future__ import annotations

import math
import re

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




# --- échange XML, instantané, copie, rendu ----------------------------------------------------------------------------


def _reseau(session, projet):
    return sorted((o.type, dt.nom(o), o.structure.texte if o.structure else None, o.longueur,
                   dt.nom(o.depart) if o.depart else None, dt.nom(o.arrivee) if o.arrivee else None,
                   [list(pt) for pt in o.points or []], dict(o.proprietes or {}))
                  for o in dt.objets_du_projet(session, projet))


def test_xml_instantane_et_copie_de_page(scene, session):
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_pages import copier_pages
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_schemas import pages
    from tableau.db.depot_xml import fusionner_xml, importer_xml
    from tableau.db.instantane import comparer, instantane
    from tableau.exports.xml_projet import exporter_xml

    p, topo = scene["projet"], scene["topo"]
    dt.modifier(session, scene["cr1"], longueur=30, type_chemin="goulotte", section=2000)
    xml = exporter_xml(session, p)
    assert xml.count(b"<objet-topologie ") == 5 and b'structure="+S01"' in xml and exporter_xml(session, p) == xml
    r = importer_xml(session, xml, "COPIE")
    assert r["ecrit"] and r["comptes"]["objet-topologie"] == 5
    copie = projet_par_code(session, profil_par_code(session, "demo"), "COPIE")
    assert _reseau(session, copie) == _reseau(session, p)
    assert next(pg for pg in pages(session, copie) if pg.type == "topologie").echelle == 100
    assert exporter_xml(session, copie).replace(b'code="COPIE"', b'code="P1"', 1) == xml
    # Instantané de révision : le réseau y est ; un point déplacé est un écart de la page.
    avant = instantane(session, p)
    assert avant["pages"]["=A1/90"]["objets_topologie"][0] == "chemin/CR1@50,50 350,50/30 m/section 2000.0/type_chemin goulotte"
    assert instantane(session, copie)["pages"] == avant["pages"]
    dt.deplacer(session, scene["pr2"], 360, 50)
    ecart = comparer(avant, instantane(session, p))
    assert "=A1/90" in str(ecart) and "=A1+S01/1" not in str(ecart.get("pages", ""))
    # Fusion dans le projet d'origine (pages ajoutées) : désignations renumérotées, structure et cible déjà prises.
    r = fusionner_xml(session, p, xml, pages_existantes="ajouter")
    assert r["ecrit"]
    noms = sorted(dt.nom(o) for o in dt.objets_du_projet(session, p))
    assert noms == ["=A1+FELD-B1", "CR1", "CR2", "CR3", "CR4", "PR1", "PR2", "PR3", "PR4"]
    assert sum(1 for o in dt.objets_du_projet(session, p) if o.structure is not None) == 1
    # Copie de page : le réseau suit, la cible (un seul bout par appareil) devient un point de routage.
    copier_pages(session, p, [topo], numero="95")
    nouvelle = next(pg for pg in pages(session, p) if pg.numero == "95")
    assert sorted(o.type for o in nouvelle.objets_topologie) == ["chemin", "chemin", "point", "point", "point"]
    assert all(c.depart is not None and c.arrivee is not None for c in nouvelle.objets_topologie if c.type == "chemin")
    assert nouvelle.echelle == 100


def test_xml_refus(scene, session):
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    xml = exporter_xml(session, scene["projet"]).decode()
    with pytest.raises(ErreurDepot, match="en double"):
        importer_xml(session, xml.replace('designation="CR2"', 'designation="CR1"'), "C2")
    sans, n = re.subn(r'<sommet x="350(\.0)?" y="250(\.0)?" ?/>', "", xml, count=1)
    assert n == 1
    with pytest.raises(ErreurDepot, match="deux sommets"):
        importer_xml(session, sans, "C3")


def test_rendu(scene, session):
    from tableau.db.depot_schemas import calculer_schema
    from tableau.schemas.rendu import rendre_page

    p, topo = scene["projet"], scene["topo"]
    dt.modifier(session, scene["cr1"], longueur=30, type_chemin="goulotte")
    sc = calculer_schema(session, p)
    svg = rendre_page(topo, sc, editeur=True)
    assert svg.count('data-type="objet_topologie"') == 5
    assert (f'data-id="{scene["cr1"].id}" data-objet="chemin" data-x="50" data-y="50" data-designation="CR1" '
            'data-points="50,50 350,50"') in svg
    assert ">CR1 30 m goulotte<" in svg and ">CR2 20 m<" in svg and ">+S01<" in svg and ">=A1+FELD-B1<" in svg
    assert "topo-prise" in svg and 'class="topo-prise"' not in rendre_page(topo, sc)
    assert ">1:100<" in svg  # échelle au cartouche


# --- API -------------------------------------------------------------------------------------------------------------


def test_api_topologie(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        s.commit()
        projet, b1 = str(sc["projet"].id), str(sc["b1"].id)
    assert TestClient(creer_app(url_base)).post(f"/projets/{projet}/topologie/router").status_code == 403
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1", "X-Tableau-Client": "onglet-1"})
    page = c.post(f"/projets/{projet}/pages", json={"numero": "90", "structure": "=A1", "type": "topologie",
                                                    "echelle": "1:50"}).json()["id"]
    pg = next(x for x in c.get(f"/projets/{projet}/schema").json()["pages"] if x["id"] == page)
    assert (pg["type"], pg["echelle"]) == ("topologie", "1:50")
    assert c.post(f"/projets/{projet}/topologie/router").status_code == 422  # aucun réseau
    url = f"/pages/{page}/objets_topologie"
    pr1 = c.post(url, json={"type": "point", "x": 50, "y": 50, "structure": "+S01"}).json()
    assert (pr1["designation"], pr1["structure"]) == ("PR1", "+S01")
    cible = c.post(url, json={"type": "cible", "appareil": b1, "x": 250, "y": 50}).json()
    assert cible["appareil"] == "=A1+FELD-B1"
    assert c.post(url, json={"type": "cible", "appareil": "=A1+FELD-B1", "x": 10, "y": 10}).status_code == 422  # déjà placé
    assert c.post(url, json={"type": "tube", "x": 1, "y": 1}).status_code == 422
    cr1 = c.post(url, json={"type": "chemin", "points": [[50, 50], [250, 50]]}).json()
    assert (cr1["designation"], cr1["de"], cr1["vers"], cr1["longueur_routage"]) == ("CR1", "PR1", "=A1+FELD-B1", 10)
    r = c.post(f"/projets/{projet}/topologie/router").json()
    assert r["etat"] == "a_jour" and r["routes"] == 5 and r["non_routes"] == 0
    assert len(r["pages"][0]["objets"]) == 3 and r["pages"][0]["echelle"] == 50

    def chemin():
        return next(o for o in c.get(f"/projets/{projet}/topologie").json()["pages"][0]["objets"] if o["id"] == cr1["id"])

    # Longueur saisie : le routage est périmé ; Ctrl+Z défait la saisie.
    r = c.patch(f"/objets_topologie/{cr1['id']}", json={"longueur": 42, "type_chemin": "tube", "section": 500})
    assert r.status_code == 200 and r.json()["longueur_routage"] == 42 and chemin()["type_chemin"] == "tube"
    assert c.get(f"/projets/{projet}/topologie").json()["etat"] == "perime"
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert chemin()["longueur"] is None and chemin()["type_chemin"] is None
    # Déplacer un point : les chemins suivent ; le rendu de l'éditeur porte les objets.
    assert c.patch(f"/objets_topologie/{pr1['id']}", json={"x": 60, "y": 50}).status_code == 200
    svg = c.get(f"/pages/{page}.svg", params={"editeur": True}).text
    assert 'data-points="60,50 250,50"' in svg and svg.count('data-type="objet_topologie"') == 3
    assert c.get(f"/projets/{projet}/pdf").status_code == 200
    # Supprimer : une page non vide est refusée ; les chemins d'un point supprimé gardent un bout libre.
    assert c.delete(f"/pages/{page}").status_code == 422
    assert c.delete(f"/objets_topologie/{pr1['id']}").status_code == 200
    assert chemin()["de"] is None
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert chemin()["de"] == "PR1" and len(c.get(f"/projets/{projet}/topologie").json()["pages"][0]["objets"]) == 3



# --- ligne de commande -------------------------------------------------------------------------------------------------


def test_cli_topologie(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", "=A1+FELD", "--article", "acme:SNS-PNP-M18"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "90", "--structure", "=A1", "--type", "topologie", "--echelle", "1:200"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "1", "--structure", "=A1+S01"]) == 0
    capsys.readouterr()
    assert main([*db, "topologie", "point", "demo", "P1", "1", "50", "50"]) == 1  # pas une page de topologie
    assert "pas une page de topologie" in capsys.readouterr().err
    assert main([*db, "topologie", "point", "demo", "P1", "90", "50", "50", "--structure", "+S01"]) == 0
    assert "point de routage PR1 posé en (50, 50) — représente +S01" in capsys.readouterr().out
    assert main([*db, "topologie", "cible", "demo", "P1", "90", "=A1+FELD-B1", "250", "150"]) == 0
    assert "cible =A1+FELD-B1 posée en (250, 150)" in capsys.readouterr().out
    assert main([*db, "topologie", "chemin", "demo", "P1", "90", "50,50; 250,50; 250,150", "--type", "tube", "--section", "300"]) == 0
    assert "chemin de routage CR1 : PR1 → =A1+FELD-B1, 60 m [tube], section utile 300 mm²" in capsys.readouterr().out
    assert main([*db, "topologie", "modifier", "demo", "P1", "CR1", "--longueur", "75"]) == 0
    assert "CR1 : PR1 → =A1+FELD-B1, 75 m (saisie) [tube]" in capsys.readouterr().out
    assert main([*db, "topologie", "modifier", "demo", "P1", "PR1", "--x", "40", "--designation", "ARM"]) == 0
    assert "ARM : en (40, 50) — représente +S01" in capsys.readouterr().out
    assert main([*db, "topologie", "router", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "topologie : à jour — 0 routé(s), 0 non routable(s), 0.00 m" in sortie or "topologie : à jour" in sortie
    assert "page =A1/90 (1:200)" in sortie and "CR1 : ARM → =A1+FELD-B1  75 m  [tube]" in sortie
    # Lecture seule : sans acteur, en allemand.
    assert main(["--db", db[1], "--langue", "de", "topologie", "router", "demo", "P1", "--etat"]) == 0
    assert "Topologie: aktuell" in capsys.readouterr().out
    assert main([*db, "topologie", "supprimer", "demo", "P1", "ARM"]) == 0
    assert "ARM supprimé du réseau de topologie" in capsys.readouterr().out
    assert main([*db, "topologie", "router", "demo", "P1", "--etat"]) == 0
    sortie = capsys.readouterr()
    assert "périmé (réseau ou schéma changés)" in sortie.out and "CR1" in sortie.out + sortie.err
    assert main([*db, "topologie", "supprimer", "demo", "P1", "XX"]) == 1



# --- rapports ---------------------------------------------------------------------------------------------------------


def test_collections_des_rapports(scene, session):
    from tableau.exports.contexte import contexte_schema

    p = scene["projet"]
    dt.modifier(session, scene["cr1"], type_chemin="goulotte", section=2000)
    ctx = contexte_schema(session, p)
    assert [(x["designation"], x["de"], x["vers"], x["longueur_m"], x["type_chemin"], x["connexions"]) for x in ctx["chemins_topologie"]] == [
        ("CR1", "PR1", "PR2", 30, "goulotte", 0), ("CR2", "PR2", "=A1+FELD-B1", 20, None, 0)]
    assert ctx["routes_topologie"] == []  # pas encore routé
    dt.router(session, p)
    ctx = contexte_schema(session, p)
    assert [x["connexions"] for x in ctx["chemins_topologie"]] == [5, 5] and ctx["chemins_topologie"][0]["taux"] is not None
    routes = ctx["routes_topologie"]
    assert len(routes) == 5 and {(x["genre"], x["chemin"], x["bout_de"], x["bout_vers"], x["route"], x["perime"]) for x in routes} == {
        ("connexion", "CR1;CR2", "PR1", "=A1+FELD-B1", True, False)}
    assert routes[0]["longueur_m"] == routes[0]["longueur"] / 1000 and routes[0]["types_chemin"] == "goulotte"
    assert contexte_schema(session, p, "=A9")["routes_topologie"] == []



# --- éditeur ----------------------------------------------------------------------------------------------------------


def test_editeur_topologie():
    """Outils de topologie, commande Router, navigateur : au registre d'actions, dans les menus, traduits (fr, de, en)."""
    from pathlib import Path

    d = Path(__file__).parent.parent / "src" / "tableau" / "editeur"
    js, html = (d / "editeur.js").read_text(encoding="utf-8"), (d / "index.html").read_text(encoding="utf-8")
    assert 'const OUTILS_TOPOLOGIE = ["topo_point", "topo_structure", "topo_chemin", "topo_cible"];' in js
    for action in ("outil_topo_point", "outil_topo_structure", "outil_topo_chemin", "outil_topo_cible", "router_topologie",
                   "nav_topologie", "proprietes_topologie"):
        assert f"  {action}: " in js, action
    assert '{ cle: "a_topologie", sous: ["outil_topo_point", "outil_topo_structure", "outil_topo_chemin", "outil_topo_cible"]' in js
    assert '"router_fils", "router_topologie"' in js and '"nav_cables", "nav_topologie"' in js
    assert 'objet_topologie: "objets_topologie"' in js and "/topologie/router" in js
    assert 'id="nav-topologie"' in html and 'data-action="router_topologie"' in html
    for cle in ("topo_chemin", "aide_topo_chemin", "a_router_topologie", "navigateur_topologie", "topo_etat_perime", "type_page_topologie"):
        assert js.count(f" {cle}: ") + js.count(f"    {cle}: ") >= 3, cle  # fr, de, en
    de = js[js.index("\n  de: {"):js.index("\n  en: {")]
    assert "ß" not in de[de.index("topo_point:"):de.index("navigateur_implantation:", de.index("topo_point:"))]
