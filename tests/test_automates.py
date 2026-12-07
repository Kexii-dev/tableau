"""Automates (API, PLC), comme dans EPLAN : carte et boîte d'automate depuis l'article, points de connexion
automate (type de signal, adresse, mnémonique, texte de fonction, voie), adressage, boîte d'automate et
symboles isolés, contrôles, liste des entrées-sorties et liste d'affectation, API et ligne de commande
(SQLite et PostgreSQL)."""

from __future__ import annotations

import pytest

from tableau.bibliotheque.controle import verifier_bibliotheque
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.constats import Gravite
from tableau.db.depot import ErreurDepot
from tableau.db.depot_automates import (
    adresser,
    ajouter_points_automate,
    boite_automate_de,
    cartes,
    creer_carte,
    est_carte,
    lire_carte,
    modifier_point_automate,
    point_automate_par_repere,
    points_automate_de,
    regler_carte,
    reglages,
)
from tableau.db.depot_boites_noires import ajouter_point_appareil, poser_boite_noire, renommer_point_appareil
from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_bornier, creer_projet
from tableau.db.depot_rapports import ajouter_rapport, generer
from tableau.db.depot_schemas import calculer_schema, controler_schema, creer_page, placer
from tableau.db.nomenclature import calculer

from .test_bibliotheque import _modifier
from .test_projets import charger_demo
from .conftest import migrer_modele

S01 = "=A1+S01"


def _adresses(carte):
    return [(f.designation, f.adresse) for f in points_automate_de(carte)]


def _regles(constats, prefixe="automate."):
    return sorted((c.regle, c.objet, c.message) for c in constats if c.regle.startswith(prefixe))


def _borne(x1, designation):
    return next(f for f in x1.fonctions if f.type == "borne" and f.designation == designation)


def _scene(session):
    """Automate compact -A1 (automate API1) : boîte d'automate de I0 et I1 sur la page 1, I0 en (60, 100) et
    I1 en (65, 100), sous les bornes -X1:1 (bas en (60, 70)) et -X1:2 (bas en (65, 70), placée en 62.5) ;
    entrée I2 dessinée seule (raccordement en (80, 100)) sous -X1:3 (bas en (80, 70)). Module analogique
    -A2 du même automate, sans représentation."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    x1 = creer_bornier(session, p, "-X1", S01)
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 3)
    a1 = creer_carte(session, p, "acme:CPU-4E2S", "-A1", S01, station="API1", chassis="0", emplacement="1")
    a2 = creer_carte(session, p, "acme:AIO-2E2S", "-A2", S01, station="API1", chassis="0", emplacement="2")
    page = creer_page(session, p, "1", "Automate", S01)
    placer(session, page, _borne(x1, "1"), 57.5, 60)
    placer(session, page, _borne(x1, "2"), 62.5, 60)
    placer(session, page, _borne(x1, "3"), 77.5, 60)
    boite = poser_boite_noire(session, page, boite_automate_de(a1), 55, 100, designations=["I0", "I1"])
    isole = placer(session, page, point_automate_par_repere(p, "-A1:I2"), 75, 100)
    return {"projet": p, "page": page, "x1": x1, "a1": a1, "a2": a2, "boite": boite, "isole": isole}


@pytest.fixture
def scene(session):
    return _scene(session)


# --- carte et points ----------------------------------------------------------------------------------


def test_carte_depuis_l_article(session):
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    a1 = creer_carte(session, p, "acme:CPU-4E2S", structure=S01)
    assert a1.repere == "=A1+S01-A1" and est_carte(a1)  # repère proposé par la lettre de l'article (A)
    b = boite_automate_de(a1)
    assert b.est_principale and b.type == "boite_automate" and [x.article.cle for x in b.articles] == ["acme:CPU-4E2S"]
    pts = points_automate_de(a1)
    assert [(f.designation, f.type, f.est_principale, [pt.marquage for pt in f.points]) for f in pts][:4] == [
        ("L+", "alimentation_automate", False, ["L+"]), ("M", "alimentation_automate", False, ["M"]),
        ("I0", "entree_binaire", False, ["I0"]), ("I1", "entree_binaire", False, ["I1"])]
    assert pts[3].proprietes == {"voie": "1"} and pts[3].repere == "=A1+S01-A1:I1"
    # Automate compact : l'article donne l'adresse de départ, la carte est adressée à la création.
    assert reglages(a1) == {"station": None, "chassis": None, "emplacement": None, "adresse_depart": 0, "format": None}
    assert _adresses(a1) == [("L+", None), ("M", None), ("I0", "%I0.0"), ("I1", "%I0.1"), ("I2", "%I0.2"), ("I3", "%I0.3"),
                             ("Q0", "%Q0.0"), ("Q1", "%Q0.1")]
    # Module d'extension : pas d'adresse de départ dans l'article, pas d'adresse.
    a2 = creer_carte(session, p, "acme:AIO-2E2S", structure=S01)
    assert a2.identifiant == "-A2" and all(f.adresse is None for f in points_automate_de(a2))
    with pytest.raises(ErreurDepot, match="n'est pas une carte d'automate"):
        creer_carte(session, p, "volta:RL-24-1W")
    # La nomenclature compte la boîte d'automate (une fois par carte) ; les points ne portent pas d'article.
    lignes = [(l.repere, l.article) for l in calculer(session, p).lignes if l.article and l.article.startswith("acme:")]
    assert lignes == [("=A1+S01-A1", "acme:CPU-4E2S"), ("=A1+S01-A2", "acme:AIO-2E2S")]


def test_carte_sans_article_et_points_ajoutes(session):
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    a = creer_carte(session, p, structure=S01, station="API2")
    assert a.identifiant == "-A1" and [(f.type, f.est_principale) for f in a.fonctions] == [("boite_automate", True)]
    assert reglages(a)["station"] == "API2"
    assert [f.designation for f in ajouter_points_automate(session, a, "DI", 10)] == [f"I{i}" for i in range(10)]
    assert [f.designation for f in ajouter_points_automate(session, a, "DO", 2)] == ["Q0", "Q1"]
    assert [f.designation for f in ajouter_points_automate(session, a, "entree_analogique", 1, debut=4)] == ["AI4"]
    assert [f.designation for f in ajouter_points_automate(session, a, "alimentation", designations=["L+", "M"])] == ["L+", "M"]
    with pytest.raises(ErreurDepot, match="désignations attendues"):
        ajouter_points_automate(session, a, "alimentation", 1)
    with pytest.raises(ErreurDepot, match="déjà présent"):
        ajouter_points_automate(session, a, "DI", 1, debut=3)
    with pytest.raises(ErreurDepot, match="type de signal inconnu"):
        ajouter_points_automate(session, a, "XX", 1)
    with pytest.raises(ErreurDepot, match="point de connexion automate inconnu"):
        point_automate_par_repere(p, "-A1:I99")
    # Un appareil vide devient une carte : sa fonction « appareil » devient la boîte d'automate.
    y = ajouter_appareil(session, p, "-A5", S01)
    ajouter_points_automate(session, y, "DO", 2)
    assert [(f.nom, f.type) for f in y.fonctions][0] == ("boite_automate", "boite_automate")
    k1 = ajouter_appareil(session, p, structure=S01, article="volta:RL-24-1W")
    with pytest.raises(ErreurDepot, match="n'est pas une carte d'automate"):
        ajouter_points_automate(session, k1, "DI", 1)
    with pytest.raises(ErreurDepot, match="format d'adresse inconnu"):
        regler_carte(session, a, format="rien")
    with pytest.raises(ErreurDepot, match="entier"):
        regler_carte(session, a, adresse_depart="x")


def test_saisie_d_un_point(scene, session):
    p = scene["projet"]
    i0 = point_automate_par_repere(p, "-A1:I0")
    modifier_point_automate(session, i0, mnemonique="Marche", texte="Bouton marche", voie="9", adresse=" %I9.0 ")
    assert (i0.adresse, i0.mnemonique, i0.libelle, i0.proprietes) == ("%I9.0", "Marche", {"fr": "Bouton marche"}, {"voie": "9"})
    modifier_point_automate(session, i0, adresse="", texte=None)
    assert i0.adresse is None and i0.libelle == {} and i0.mnemonique == "Marche"
    with pytest.raises(ErreurDepot, match="80 caractères"):
        modifier_point_automate(session, i0, mnemonique="x" * 81)
    with pytest.raises(ErreurDepot, match="n'est pas un point de connexion automate"):
        modifier_point_automate(session, boite_automate_de(scene["a1"]), adresse="%I0.0")
    with pytest.raises(ErreurDepot, match="déjà présent"):
        modifier_point_automate(session, i0, designation="I1")


# --- adressage ----------------------------------------------------------------------------------------


def test_adressage(scene, session):
    p, a1, a2 = scene["projet"], scene["a1"], scene["a2"]
    # Les cartes d'un automate se suivent : -A2 (sans adresse de départ) après -A1 (un octet), analogiques sur un mot.
    changements = adresser(session, cartes(p, "API1"))
    assert [(f.designation, avant, apres) for f, avant, apres in changements] == [
        ("AI0", None, "%IW2"), ("AI1", None, "%IW4"), ("AO0", None, "%QW2"), ("AO1", None, "%QW4")]
    assert reglages(a2)["adresse_depart"] == 1
    assert adresser(session, cartes(p, "API1")) == []  # rien à changer
    # Adresse de départ donnée : la première carte en part, les suivantes se suivent ; format E/A gardé.
    adresser(session, [a1, a2], debut=10, format="ea")
    assert _adresses(a1)[2:] == [("I0", "E10.0"), ("I1", "E10.1"), ("I2", "E10.2"), ("I3", "E10.3"), ("Q0", "A10.0"), ("Q1", "A10.1")]
    assert _adresses(a2)[2:] == [("AI0", "EW12"), ("AI1", "EW14"), ("AO0", "AW12"), ("AO1", "AW14")]
    assert reglages(a2) == {"station": "API1", "chassis": "0", "emplacement": "2", "adresse_depart": 11, "format": "ea"}
    # Seulement les points sans adresse.
    modifier_point_automate(session, point_automate_par_repere(p, "-A1:I0"), adresse="")
    modifier_point_automate(session, point_automate_par_repere(p, "-A1:I1"), adresse="E99.0")
    regler_carte(session, a1, adresse_depart=0, format=None)
    adresser(session, [a1], manquants=True)
    assert _adresses(a1)[2:4] == [("I0", "%I0.0"), ("I1", "E99.0")]
    # Plus de huit entrées TOR : l'octet suivant ; une carte d'un autre automate part de l'octet 0.
    a3 = creer_carte(session, p, identifiant="-A3", structure=S01, station="API2")
    ajouter_points_automate(session, a3, "DI", 10)
    ajouter_points_automate(session, a3, "AI", 1)
    adresser(session, cartes(p, "API2"))
    assert [a for _, a in _adresses(a3)][7:] == ["%I0.7", "%I1.0", "%I1.1", "%IW2"]
    with pytest.raises(ErreurDepot, match="n'est pas une carte"):
        adresser(session, [scene["x1"]])


# --- représentation -----------------------------------------------------------------------------------


def test_boite_d_automate_et_symbole_isole(scene, session):
    from tableau.schemas.rendu import rendre_page

    p, page, a1, boite = scene["projet"], scene["page"], scene["a1"], scene["boite"]
    assert [(pa.designation, pa.x, pa.y, pa.point.fonction.designation) for pa in boite.points] == [
        ("I0", 60, 100, "I0"), ("I1", 65, 100, "I1")]
    sc = calculer_schema(session, p)
    cles = {c.cle for c in sc.resultat.connexions}
    assert {("=A1+S01-X1:1", "=A1+S01-A1:I0"), ("=A1+S01-X1:2", "=A1+S01-A1:I1"), ("=A1+S01-X1:3", "=A1+S01-A1:I2")} <= cles
    # Les points dessinés dans la boîte et le point isolé sont représentés ; pas d'image des contacts.
    i0 = point_automate_par_repere(p, "-A1:I0")
    assert sc.representations[i0.id] == [boite] and not sc.miroirs and not sc.renvois_placement
    x = lire_carte(session, a1, sc)
    assert [(pt["point"], pt["type"], pt["adresse"], pt["cibles"], pt["representations"]) for pt in x["points"]][2:5] == [
        ("I0", "DI", "%I0.0", ["=A1+S01-X1:1"], 1), ("I1", "DI", "%I0.1", ["=A1+S01-X1:2"], 1), ("I2", "DI", "%I0.2", ["=A1+S01-X1:3"], 1)]
    assert x["points"][2]["pages"] == ["=A1+S01/1"] and x["points"][2]["type_donnees"] == "BOOL"
    # Rendu : adresse et mnémonique dans la boîte d'automate et sous le point isolé.
    modifier_point_automate(session, i0, mnemonique="Marche")
    modifier_point_automate(session, point_automate_par_repere(p, "-A1:I2"), mnemonique="Defaut")
    svg = rendre_page(page, calculer_schema(session, p), editeur=True)
    assert f'data-automate="{i0.id}" data-adresse="%I0.0" data-mnemonique="Marche"' in svg and ">I0 %I0.0 Marche<" in svg
    assert ">-A1:I2<" in svg and ">%I0.2<" in svg and ">Defaut<" in svg
    # Points ajoutés par désignation ; une désignation inconnue est refusée (pas de point libre).
    ajouter_point_appareil(session, boite, "Q0", "bas")
    assert boite.points[-1].point.fonction.designation == "Q0"
    with pytest.raises(ErreurDepot, match="point de connexion automate inconnu"):
        ajouter_point_appareil(session, boite, "X9")
    with pytest.raises(ErreurDepot, match="point de connexion automate inconnu"):
        poser_boite_noire(session, page, boite_automate_de(a1), 150, 100, designations=["I0", "Z"])
    # Sans désignations, la boîte prend tous les points de la carte.
    toute = poser_boite_noire(session, page, boite_automate_de(scene["a2"]), 150, 150)
    assert [pa.designation for pa in toute.points] == ["L+", "M", "AI0", "AI1", "AO0", "AO1"]
    # Renommer un point dans la boîte : la désignation du point de connexion automate suit.
    renommer_point_appareil(session, boite.points[1], "I1b")
    assert point_automate_par_repere(p, "-A1:I1b").points[0].marquage == "I1b"


def test_page_de_rapport_non_modifiable(scene, session):
    r = ajouter_rapport(session, scene["projet"], "liste-es", "600", structure="=A1&RAP")
    pages = generer(session, r)
    with pytest.raises(ErreurDepot, match="page de rapport"):
        poser_boite_noire(session, pages[0], boite_automate_de(scene["a2"]), 50, 50)
    with pytest.raises(ErreurDepot, match="page de rapport"):
        placer(session, pages[0], point_automate_par_repere(scene["projet"], "-A1:I3"), 50, 50)


# --- vue d'ensemble automate --------------------------------------------------------------------------


def _vue(session, scene, **kw):
    from tableau.db.depot_automates import poser_vue_ensemble

    page = creer_page(session, scene["projet"], "10", "Vue d'ensemble -A1", S01, type_="vue_ensemble")
    return page, poser_vue_ensemble(session, scene["a1"], page, **kw)


def test_vue_ensemble_renvois_croises(scene, session):
    """Vue d'ensemble automate (SPS-Übersicht) : la carte entière sur une page de vue d'ensemble, chaque point
    renvoyant à sa représentation multipolaire, et chaque représentation multipolaire à la vue d'ensemble."""
    from tableau.db.depot_automates import est_vue_ensemble, representations_point
    from tableau.schemas.rendu import rendre_page

    p, page = scene["projet"], scene["page"]
    modifier_point_automate(session, point_automate_par_repere(p, "-A1:I0"), mnemonique="Marche", texte="Bouton marche")
    vue, b = _vue(session, scene)
    assert est_vue_ensemble(b) and not est_vue_ensemble(scene["boite"])
    assert [pa.point.fonction.designation for pa in b.points] == ["L+", "M", "I0", "I1", "I2", "I3", "Q0", "Q1"]
    assert b.hauteur > 35  # la boîte tient compte de la longueur des textes des points

    sc = calculer_schema(session, p)
    i0 = point_automate_par_repere(p, "-A1:I0")
    vues, multi = representations_point(sc, i0)
    assert [x[1].id for x in vues] == [vue.id] and [x[1].id for x in multi] == [page.id]
    # Renvois croisés : la vue d'ensemble vers la page du schéma, et le point de la boîte vers la vue.
    pa_vue = next(pa for pa in b.points if pa.point.fonction_id == i0.id)
    pa_multi = next(pa for pa in scene["boite"].points if pa.point.fonction_id == i0.id)
    assert [(r.texte, r.page) for r in sc.renvois_point_automate[pa_vue.id]] == [("/1.2", "=A1+S01/1")]
    assert [(r.texte, r.page) for r in sc.renvois_point_automate[pa_multi.id]] == [("/10.2", "=A1+S01/10")]
    # Point dessiné seul (symbole) : le renvoi est écrit sous ses textes.
    assert [r.page for r in sc.renvois_point_automate[scene["isole"].id]] == ["=A1+S01/10"]

    svg = rendre_page(vue, sc)
    assert 'data-vue-ensemble="true"' in svg and ">I0 %I0.0 Marche Bouton marche<" in svg  # le texte de fonction s'écrit
    assert 'data-lien-page="=A1+S01/1"' in svg and 'data-lien-boite=' in svg
    assert 'data-lien-page="=A1+S01/10"' in rendre_page(page, sc)
    assert ">I0 %I0.0 Marche<" in rendre_page(page, sc)  # multipolaire : sans le texte de fonction


def test_vue_ensemble_constats_et_refus(scene, session):
    from tableau.db.depot_automates import poser_vue_ensemble

    p = scene["projet"]
    assert not [r for r in _regles(controler_schema(session, p)) if "vue" in r[0] or "multipolaire" in r[0]]
    vue, b = _vue(session, scene)
    regles = dict(((r, o), m) for r, o, m in _regles(controler_schema(session, p)))
    # Points seulement en vue d'ensemble, et points du schéma sans vue d'ensemble (carte -A2).
    assert regles[("automate.sans_multipolaire", "=A1+S01-A1")] == "5 point(s) seulement en vue d'ensemble : L+, M, I3, Q0, Q1"
    assert ("automate.sans_vue_ensemble", "=A1+S01-A1") not in regles
    poser_vue_ensemble(session, scene["a1"], vue, x=200, designations=["I0"])
    assert ("automate.vue_ensemble_doublon", "=A1+S01-A1:I0") in [(r, o) for r, o, _ in _regles(controler_schema(session, p))]
    # La vue d'ensemble ne se pose que sur une page de vue d'ensemble, et seulement pour une carte.
    with pytest.raises(ErreurDepot, match="page de type vue_ensemble"):
        poser_vue_ensemble(session, scene["a1"], scene["page"])
    with pytest.raises(ErreurDepot, match="n'est pas une carte"):
        poser_vue_ensemble(session, scene["x1"], vue)


def test_vue_ensemble_dans_la_liste_des_entrees_sorties(scene, session):
    """La liste des entrées-sorties dit où chaque point est en vue d'ensemble."""
    _vue(session, scene)
    p = scene["projet"]
    x = lire_carte(session, scene["a1"])
    i0 = next(pt for pt in x["points"] if pt["point"] == "I0")
    assert i0["vue_ensemble"] == ["=A1+S01/10"] and i0["pages"] == ["=A1+S01/1", "=A1+S01/10"]
    from tableau.exports.contexte import contexte_schema

    ligne = next(l for l in contexte_schema(session, p)["points_automate"] if l["repere"] == "=A1+S01-A1:I0")
    assert ligne["vue_ensemble"] == "=A1+S01/10"


# --- structure de l'automate : station (CPU), châssis, emplacement -------------------------------------


def test_structure_station_chassis_emplacement(scene, session):
    """La carte connaît sa station, son châssis et son emplacement ; l'adressage suit les emplacements."""
    p, a1, a2 = scene["projet"], scene["a1"], scene["a2"]
    assert reglages(a1) == {"station": "API1", "chassis": "0", "emplacement": "1", "adresse_depart": 0, "format": None}
    # Les cartes d'une station sont rendues dans l'ordre châssis puis emplacement (2 avant 10, comme EPLAN adresse).
    a3 = creer_carte(session, p, "acme:AIO-2E2S", "-A3", S01, station="API1", chassis="0", emplacement="10")
    regler_carte(session, a2, emplacement="2")
    assert [c.repere for c in cartes(p, "API1")] == ["=A1+S01-A1", "=A1+S01-A2", "=A1+S01-A3"]
    regler_carte(session, a2, chassis="1")
    assert [c.repere for c in cartes(p, "API1")] == ["=A1+S01-A1", "=A1+S01-A3", "=A1+S01-A2"]
    regler_carte(session, a2, chassis="0")
    # Les adresses se suivent dans l'ordre des emplacements, pas dans celui des repères.
    adresser(session, cartes(p, "API1"))
    assert [f.adresse for f in points_automate_de(a3) if f.adresse] == ["%IW6", "%IW8", "%QW6", "%QW8"]
    assert reglages(a3)["adresse_depart"] == 6
    # Une valeur vide efface ; une station efface ne laisse pas l'ancienne valeur dans les propriétés.
    regler_carte(session, a3, station=None, chassis=None, emplacement=None)
    assert reglages(a3) == {"station": None, "chassis": None, "emplacement": None, "adresse_depart": 6, "format": None}
    assert boite_automate_de(a3).proprietes == {"adresse_depart": 6}
    with pytest.raises(ErreurDepot, match="60 caractères"):
        regler_carte(session, a3, station="x" * 61)


def test_constats_de_structure(scene, session):
    """Emplacement occupé deux fois dans une station, carte sans emplacement."""
    p, a2 = scene["projet"], scene["a2"]
    regler_carte(session, a2, emplacement="1")  # même châssis 0, même emplacement 1 que -A1
    regles = _regles(controler_schema(session, p))
    assert ("automate.emplacement_doublon", "=A1+S01-A1",
            "châssis 0 emplacement 1 occupé(e) par 2 cartes (station API1) : =A1+S01-A1, =A1+S01-A2") in regles
    regler_carte(session, a2, emplacement=None)
    regles = _regles(controler_schema(session, p))
    assert ("automate.sans_emplacement", "=A1+S01-A2", "carte sans emplacement dans sa station") in regles
    assert not [r for r in regles if r[0] == "automate.emplacement_doublon"]
    # Deux stations : le même emplacement n'est pas un doublon.
    regler_carte(session, a2, station="API2", emplacement="1")
    assert not [r for r in _regles(controler_schema(session, p)) if r[0] == "automate.emplacement_doublon"]


def test_migration_reprend_l_automate_en_station(tmp_path):
    """Reprise de l'existant : la révision 0011 fait du réglage `automate` la station de la carte, et la
    révision précédente le remet dans les propriétés de la boîte d'automate."""
    from alembic import command
    from sqlalchemy import text

    from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
    from tableau.db.depot_projets import appareil_par_repere
    from tableau.db.migrer import config_alembic, migrer
    from tableau.db.projets import Projet

    url = f"sqlite:///{tmp_path / 'migration.db'}"  # SQLite seul : descente et remontée de migration sur une base à part
    migrer_modele(url)
    fabrique = fabrique_sessions(creer_moteur(url))
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        projet = creer_projet(s, "demo", "P1", "Projet un")
        creer_carte(s, projet, "acme:CPU-4E2S", "-A1", S01, station="API1", chassis="0", emplacement="1")
        s.commit()
    # Révision précédente : la station redevient le réglage `automate` des propriétés, la colonne disparaît.
    command.downgrade(config_alembic(url), "0010")
    moteur = creer_moteur(url)
    with moteur.begin() as cx:
        colonnes = [r[1] for r in cx.execute(text("PRAGMA table_info(fonction)"))]
        assert "station" not in colonnes and "bus" not in colonnes
        (proprietes,) = cx.execute(text("SELECT proprietes FROM fonction WHERE proprietes LIKE '%automate%'")).one()
        assert '"automate": "API1"' in proprietes
    moteur.dispose()
    # Et la 0011 la reprend : le réglage `automate` devient la station, et quitte les propriétés.
    migrer_modele(url)
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:
        carte = appareil_par_repere(s.get(Projet, projet.id), "-A1")
        assert reglages(carte) == {"station": "API1", "chassis": None, "emplacement": None, "adresse_depart": 0,
                                   "format": None}
        assert boite_automate_de(carte).proprietes == {"adresse_depart": 0}


# --- bus de terrain -----------------------------------------------------------------------------------


def _coupleur(session, projet, identifiant="-A9"):
    return creer_carte(session, projet, "acme:BK-PN-8E", identifiant, S01, station="API1", chassis="1", emplacement="1")


def test_points_de_bus(scene, session):
    """Point de connexion automate de type bus (Profinet) : nom du bus et adresse de station."""
    from tableau.db.depot_automates import signal

    p = scene["projet"]
    bk = _coupleur(session, p)
    ports = [f for f in points_automate_de(bk) if signal(f) == "bus"]
    assert [f.designation for f in ports] == ["X1", "X2"]
    for f in ports:
        modifier_point_automate(session, f, bus="PN1", adresse_station="3", texte="Bus de terrain")
    assert (ports[0].bus, ports[0].adresse_station) == ("PN1", "3")
    # Un point de bus n'a pas d'adresse d'entrée-sortie : l'adressage ne lui en donne pas, et il n'est pas
    # compté parmi les points sans adresse.
    adresser(session, [bk], debut=20)
    assert [(f.designation, f.adresse) for f in points_automate_de(bk)][:5] == [
        ("L+", None), ("M", None), ("X1", None), ("X2", None), ("I0", "%I20.0")]
    assert not [c for c in controler_schema(session, p) if c.regle == "automate.sans_adresse" and c.objet == bk.repere]
    # Un point ajouté à la main se désigne X0, X1… (ici à la suite de X1 et X2) ; `bus` est un type de signal.
    ajoutes = ajouter_points_automate(session, bk, "bus", 1)
    assert [f.designation for f in ajoutes] == ["X3"] and signal(ajoutes[0]) == "bus"
    # Liste des entrées-sorties et collections d'export.
    x = lire_carte(session, bk)
    pt = next(pt for pt in x["points"] if pt["point"] == "X1")
    assert (pt["type"], pt["bus"], pt["adresse_station"], pt["type_donnees"]) == ("bus", "PN1", "3", None)
    from tableau.exports.contexte import contexte_schema

    ctx = contexte_schema(session, p)
    carte = next(c for c in ctx["automates"] if c["carte"] == bk.repere)
    assert (carte["bus"], carte["adresse_station"], carte["chassis"], carte["emplacement"]) == ("PN1", "3", "1", "1")
    ligne = next(l for l in ctx["points_automate"] if l["repere"] == f"{bk.repere}:X1")
    assert (ligne["bus"], ligne["adresse_station"], ligne["type"]) == ("PN1", "3", "bus")


def test_constats_de_bus(scene, session):
    p = scene["projet"]
    bk = _coupleur(session, p)
    bk2 = _coupleur(session, p, "-B9")
    regler_carte(session, bk2, emplacement="2")
    for carte in (bk, bk2):
        for f in points_automate_de(carte):
            if f.type == "bus_automate":
                modifier_point_automate(session, f, bus="PN1", adresse_station="3")
    regles = _regles(controler_schema(session, p))
    # Deux stations de bus à la même adresse ; deux ports d'une même carte ne sont pas un doublon.
    doublons = [r for r in regles if r[0] == "automate.station_doublon"]
    assert len(doublons) == 1 and "adresse de station 3 en double sur le bus PN1" in doublons[0][2]
    modifier_point_automate(session, point_automate_par_repere(p, "-B9:X1"), adresse_station="4")
    modifier_point_automate(session, point_automate_par_repere(p, "-B9:X2"), bus="", adresse_station="4")
    regles = _regles(controler_schema(session, p))
    assert ("automate.bus_sans_nom", "=A1+S01-B9", "point de bus X2 sans nom de bus") in regles
    # Bus sur un point qui n'est pas un point de bus ; adresse d'entrée-sortie sur un point de bus.
    modifier_point_automate(session, point_automate_par_repere(p, "-A1:I0"), bus="PN1")
    modifier_point_automate(session, point_automate_par_repere(p, "-A9:X1"), adresse="%I9.0")
    regles = _regles(controler_schema(session, p))
    assert ("automate.bus", "=A1+S01-A1:I0", "bus sur un point DI (type de signal bus attendu)") in regles
    assert ("automate.type_signal", "=A1+S01-A9:X1", "adresse %I9.0 sur un point de bus") in regles


# --- échange avec les logiciels d'automate : AML et table de mnémoniques -------------------------------


def test_export_aml(scene, session):
    """Configuration automate en AutomationML : hiérarchie station → châssis → emplacement → carte, et un
    point de connexion automate par interface externe."""
    import xml.etree.ElementTree as ET

    from tableau.exports.aml import CAEX, exporter_aml, nom_fichier_aml

    p = scene["projet"]
    adresser(session, cartes(p))
    modifier_point_automate(session, point_automate_par_repere(p, "-A1:I0"), mnemonique="Marche", texte="Bouton marche")
    bk = _coupleur(session, p)
    modifier_point_automate(session, point_automate_par_repere(p, "-A9:X1"), bus="PN1", adresse_station="3")
    contenu = exporter_aml(session, p, date=None)
    assert contenu.startswith(b"<?xml version='1.0' encoding='utf-8'?>")
    assert "Bouton marche".encode() in contenu  # utf-8, textes accentués compris
    racine = ET.fromstring(contenu.decode("utf-8"))
    assert racine.tag == f"{{{CAEX}}}CAEXFile" and racine.get("SchemaVersion") == "3.0"
    hierarchie = racine.find(f"{{{CAEX}}}InstanceHierarchy")
    assert hierarchie.get("Name") == "P1" and hierarchie.find(f"{{{CAEX}}}Description").text == "Projet un"

    def enfants(e):
        return e.findall(f"{{{CAEX}}}InternalElement")

    def valeur(e, nom):
        a = next((a for a in e.findall(f"{{{CAEX}}}Attribute") if a.get("Name") == nom), None)
        return None if a is None else a.find(f"{{{CAEX}}}Value").text

    (station,) = enfants(hierarchie)
    assert station.get("Name") == "API1" and valeur(station, "Type") == "Station"
    chassis = enfants(station)
    assert [c.get("Name") for c in chassis] == ["0", "1"]
    emplacements = enfants(chassis[0])
    assert [e.get("Name") for e in emplacements] == ["1", "2"]
    (a1,) = enfants(emplacements[0])
    assert a1.get("Name") == "=A1+S01-A1" and a1.get("ID") == "{" + str(scene["a1"].id) + "}"
    assert (valeur(a1, "Reference"), valeur(a1, "Emplacement"), valeur(a1, "AdresseDepart")) == ("CPU-4E2S", "1", "0")
    assert valeur(a1, "Fabricant") and a1.find(f"{{{CAEX}}}SupportedRoleClass") is not None
    points = a1.findall(f"{{{CAEX}}}ExternalInterface")
    assert [x.get("Name") for x in points] == ["L+", "M", "I0", "I1", "I2", "I3", "Q0", "Q1"]
    i0 = points[2]
    assert (valeur(i0, "Adresse"), valeur(i0, "Mnemonique"), valeur(i0, "TexteFonction"), valeur(i0, "TypeDonnees"),
            valeur(i0, "TypeSignal"), valeur(i0, "Voie")) == ("%I0.0", "Marche", "Bouton marche", "BOOL", "DI", "0")
    assert valeur(points[0], "Adresse") is None  # l'alimentation n'a pas d'adresse : attribut non écrit
    # Le coupleur du second châssis porte son bus et son adresse de station.
    (x1,) = [x for x in enfants(enfants(chassis[1])[0])[0].findall(f"{{{CAEX}}}ExternalInterface") if x.get("Name") == "X1"]
    assert (valeur(x1, "Bus"), valeur(x1, "AdresseStation"), valeur(x1, "TypeSignal")) == ("PN1", "3", "bus")
    assert nom_fichier_aml(p) == "Automates_P1.aml"
    # Filtre de structure et de station.
    assert enfants(ET.fromstring(exporter_aml(session, p, station="API2").decode()).find(f"{{{CAEX}}}InstanceHierarchy")) == []
    assert bk.repere not in exporter_aml(session, p, structure="+S02").decode()


def _table(lignes, entete="Mnémonique;Adresse;Commentaire"):
    return "\ufeff" + entete + "\r\n" + "".join(l + "\r\n" for l in lignes)


def test_import_de_mnemoniques(scene, session):
    """Table de mnémoniques du logiciel d'automate : adresse → mnémonique et texte de fonction."""
    from tableau.db.depot_automates import importer_mnemoniques

    p = scene["projet"]
    adresser(session, cartes(p))
    table = _table(["Marche_pompe;%I0.0;Bouton marche", "Arret;%I0.1;Arrêt", "Defaut;%I9.9;Hors carte", "Niveau;%IW2;Niveau de cuve"])
    rapport = importer_mnemoniques(session, p, table)
    assert rapport["ecrit"] and rapport["lignes"] == 4
    assert [(x["ligne"], x["point"], x["mnemonique"]) for x in rapport["appliques"]] == [
        (1, "=A1+S01-A1:I0", "Marche_pompe"), (2, "=A1+S01-A1:I1", "Arret"), (4, "=A1+S01-A2:AI0", "Niveau")]
    assert [(x["ligne"], x["motif"]) for x in rapport["ignores"]] == [(3, "adresse inconnue")]
    i0 = point_automate_par_repere(p, "-A1:I0")
    assert (i0.mnemonique, i0.libelle) == ("Marche_pompe", {"fr": "Bouton marche"})
    assert point_automate_par_repere(p, "-A2:AI0").mnemonique == "Niveau"
    # Rejouer la même table ne change rien.
    rapport = importer_mnemoniques(session, p, table)
    assert not rapport["ecrit"] and len(rapport["ignores"]) == 4


def test_import_de_mnemoniques_conflits(scene, session):
    """Conflits : rien n'est écrit sans `forcer`, et `simuler` ne touche à rien."""
    from tableau.db.depot_automates import importer_mnemoniques

    p = scene["projet"]
    adresser(session, cartes(p))
    modifier_point_automate(session, point_automate_par_repere(p, "-A1:I1"), mnemonique="Arret_urgence")
    table = _table(["Marche;%I0.0;Bouton marche", "Marche_2;%I0.1;Arrêt", "Autre;%I0.2;",
                    "Autre;%I0.3;", "Sans_adresse;;Rien"])
    rapport = importer_mnemoniques(session, p, table)
    assert not rapport["ecrit"] and len(rapport["appliques"]) == 2
    assert [(x["ligne"], x["motif"]) for x in rapport["conflits"]] == [
        (2, "mnémonique déjà saisi (Arret_urgence)"), (4, "mnémonique déjà donné ligne 3"), (5, "adresse vide")]
    assert point_automate_par_repere(p, "-A1:I0").mnemonique is None  # refus : rien n'est écrit
    # `remplacer` lève le conflit du mnémonique déjà saisi ; les autres restent, `forcer` écrit le reste.
    rapport = importer_mnemoniques(session, p, table, remplacer=True, forcer=True)
    assert rapport["ecrit"] and point_automate_par_repere(p, "-A1:I1").mnemonique == "Marche_2"
    # Un mnémonique déjà porté par un autre point est un conflit ; en simulation, rien n'est écrit.
    table2 = _table(["Marche;%I0.3;Déjà pris"])
    rapport = importer_mnemoniques(session, p, table2)
    assert rapport["conflits"][0]["motif"] == "mnémonique déjà porté par =A1+S01-A1:I0"
    rapport = importer_mnemoniques(session, p, _table(["Pompe;%Q0.0;Pompe"]), appliquer=False)
    assert not rapport["ecrit"] and len(rapport["appliques"]) == 1
    assert point_automate_par_repere(p, "-A1:Q0").mnemonique is None


def test_import_de_mnemoniques_formats(scene, session):
    """En-têtes reconnus (français, allemand, anglais), séparateur deviné, table sans en-tête, station."""
    from tableau.db.depot_automates import importer_mnemoniques

    p = scene["projet"]
    adresser(session, cartes(p))
    rapport = importer_mnemoniques(session, p, "Symbol,Address,Comment\nMarche,%I0.0,Bouton\n".encode())
    assert rapport["ecrit"] and point_automate_par_repere(p, "-A1:I0").mnemonique == "Marche"
    rapport = importer_mnemoniques(session, p, "%I0.1\tArret\tArrêt urgence\n")
    assert rapport["ecrit"] and point_automate_par_repere(p, "-A1:I1").mnemonique == "Arret"
    # Station donnée : les cartes des autres stations ne sont pas rapprochées.
    regler_carte(session, scene["a2"], station="API2")
    rapport = importer_mnemoniques(session, p, _table(["Niveau;%IW2;"]), station="API1")
    assert [x["motif"] for x in rapport["ignores"]] == ["adresse inconnue"]
    rapport = importer_mnemoniques(session, p, _table(["Niveau;%IW2;"]), station="API2")
    assert rapport["ecrit"] and point_automate_par_repere(p, "-A2:AI0").mnemonique == "Niveau"


# --- contrôles ----------------------------------------------------------------------------------------


def test_constats(scene, session):
    p, a1, a2 = scene["projet"], scene["a1"], scene["a2"]
    regles = _regles(controler_schema(session, p))
    assert [(r, o) for r, o, _ in regles] == [("automate.non_place", "=A1+S01-A1"), ("automate.sans_adresse", "=A1+S01-A2")]
    assert "5 point(s) non placé(s) : L+ (alimentation), M (alimentation), I3 (DI), Q0 (DO), Q1 (DO)" in regles[0][2]
    assert regles[1][2] == "4 point(s) sans adresse : AI0, AI1, AO0, AO1"
    # Adresse en double dans un même automate, d'un autre type de signal, hors format ; mnémonique en double.
    modifier_point_automate(session, point_automate_par_repere(p, "-A2:AI0"), adresse="%i0.0 ", mnemonique="Niveau")
    modifier_point_automate(session, point_automate_par_repere(p, "-A2:AI1"), adresse="%Q5.0", mnemonique="niveau")
    modifier_point_automate(session, point_automate_par_repere(p, "-A2:AO0"), adresse="%I0.9")
    modifier_point_automate(session, point_automate_par_repere(p, "-A2:L+"), adresse="%I7.0")
    regles = _regles(controler_schema(session, p))
    assert ("automate.adresse_doublon", "=A1+S01-A1:I0", "adresse %I0.0 en double (station API1) : =A1+S01-A1:I0, =A1+S01-A2:AI0") in regles
    assert ("automate.type_signal", "=A1+S01-A2:AI0", "adresse %i0.0 de type DI sur un point AI") in regles
    assert ("automate.type_signal", "=A1+S01-A2:AI1", "adresse %Q5.0 de type DO sur un point AI") in regles
    assert ("automate.hors_format", "=A1+S01-A2:AO0", "adresse %I0.9 hors du format cei") in regles
    assert ("automate.type_signal", "=A1+S01-A2:L+", "adresse %I7.0 sur une alimentation de carte") in regles
    assert ("automate.mnemonique_doublon", "=A1+S01-A2:AI0",
            "mnémonique Niveau en double (station API1) : =A1+S01-A2:AI0, =A1+S01-A2:AI1") in regles
    erreurs = [c for c in controler_schema(session, p) if c.regle.startswith("automate.") and c.gravite is Gravite.ERREUR]
    assert len(erreurs) == 3
    # Deux stations différentes : la même adresse n'est pas un doublon.
    regler_carte(session, a2, station="API2")
    assert not [r for r in _regles(controler_schema(session, p)) if r[0] == "automate.adresse_doublon"]
    # Points sans boîte d'automate.
    k1 = ajouter_appareil(session, p, "-K1", S01, "volta:RL-24-1W")
    from tableau.db.depot_projets import ajouter_fonction

    ajouter_fonction(session, k1, "entree_tor", designation="I0")
    assert ("automate.sans_boite", "=A1+S01-K1", "points de connexion automate sans boîte d'automate") in _regles(controler_schema(session, p))
    assert est_carte(a1) and lire_carte(session, a1)["station"] == "API1"


def test_controle_des_articles_d_automate(copie_demo, moteur):
    def casser(d):
        cpu = next(a for a in d["articles"] if a["reference"] == "CPU-4E2S")
        cpu["fonctions"][0]["principale"] = False
        cpu["fonctions"][1]["principale"] = True
        cpu["fonctions"][3].pop("designation")
        cpu["fonctions"][5]["designation"] = "I1"
        cpu["attributs"]["adresse_depart"] = -1
        aio = next(a for a in d["articles"] if a["reference"] == "AIO-2E2S")
        aio["fonctions"] = aio["fonctions"][1:]  # plus de boîte d'automate

    _modifier(copie_demo, "articles/automates.yaml", casser)
    erreurs = [c.message for c in verifier_bibliotheque(lire_bibliotheque(copie_demo).bibliotheque, moteur) if c.gravite is Gravite.ERREUR]
    assert "la boîte d'automate est la fonction principale de la carte" in erreurs
    assert "point de connexion automate I0 sans désignation" in erreurs
    assert "article acme:CPU-4E2S : points de connexion automate : en double" in erreurs
    assert "adresse_depart : entier positif ou nul attendu (-1)" in erreurs
    assert "point de connexion automate hors d'une carte (aucune boîte d'automate)" in erreurs


def test_controle_des_formats_du_standard(profil_demo):
    from tableau.standard.moteur import MoteurStandard, verifier_profil

    s = profil_demo.profil.standard
    assert MoteurStandard.depuis_profil(profil_demo.profil).format_adresse().code == "cei"
    automates = s.automates.model_copy(update={"format": "rien", "formats": [
        s.automates.formats[0].model_copy(update={"entree_tor": "%I{octet}", "sortie_analogique": "%IW{octet}"}),
        s.automates.formats[1], s.automates.formats[1]]})
    profil = profil_demo.profil.model_copy(update={"standard": s.model_copy(update={"automates": automates})})
    messages = [(c.regle, c.message) for c in verifier_profil(profil) if c.regle.startswith(("automates.", "standard.doublon"))]
    assert ("automates.format", "format d'adresse par défaut 'rien' absent de `formats`") in messages
    assert ("automates.gabarit", "entree_tor : {bit} et {octet} attendu(s)") in messages
    assert ("automates.gabarit", "entree_analogique et sortie_analogique : même gabarit '%IW{octet}' (types de signal indiscernables)") in messages
    assert ("standard.doublon", "formats d'adresse : code en double") in messages


# --- rapports -----------------------------------------------------------------------------------------


def test_liste_des_entrees_sorties_et_liste_d_affectation(scene, session, tmp_path):
    import csv
    import io

    from tableau.db.depot_projets import moteur_projet
    from tableau.exports.contexte import contexte_schema
    from tableau.exports.moteur import exporter
    from tableau.schemas.rendu import rendre_page

    p = scene["projet"]
    adresser(session, cartes(p))
    modifier_point_automate(session, point_automate_par_repere(p, "-A1:I0"), mnemonique="Marche", texte="Bouton marche")
    ctx = contexte_schema(session, p)
    assert [(c["carte"], c["reference"], c["station"], c["adresse_depart"], c["nb_points"], c["entrees"], c["sorties"],
             c["points_adresses"], c["points_places"]) for c in ctx["automates"]] == [
        ("=A1+S01-A1", "CPU-4E2S", "API1", 0, 8, 4, 2, 6, 3), ("=A1+S01-A2", "AIO-2E2S", "API1", 1, 6, 2, 2, 4, 0)]
    assert ctx["automates"][0]["designation"] == "Automate compact 24 V DC, 4 entrées, 2 sorties"
    pt = next(x for x in ctx["points_automate"] if x["repere"] == "=A1+S01-A1:I0")
    assert (pt["carte"], pt["point"], pt["type"], pt["adresse"], pt["mnemonique"], pt["texte"], pt["type_donnees"], pt["cibles"],
            pt["represente"], pt["pages"]) == ("=A1+S01-A1", "I0", "DI", "%I0.0", "Marche", "Bouton marche", "BOOL", "=A1+S01-X1:1",
                                                True, "=A1+S01/1")
    assert contexte_schema(session, p, "+S02")["points_automate"] == []
    # Formulaire « liste des entrées-sorties » : une page par carte.
    r = ajouter_rapport(session, p, "liste-es", "600", structure="=A1&RAP")
    pages = generer(session, r)
    assert len(pages) == 2
    svg = rendre_page(pages[0], calculer_schema(session, p))
    assert "Liste des entrées-sorties" in svg and "=A1+S01-A1 CPU-4E2S" in svg and "%I0.0" in svg and "Marche" in svg
    # Liste d'affectation (csv) : un point adressé par ligne, mnémonique à défaut le repère.
    gabarit = next(g for g in moteur_projet(p).standard.exports if g.code == "liste-affectation")
    nom, contenu = exporter(gabarit, ctx, "csv")
    lignes = list(csv.reader(io.StringIO(contenu.decode("utf-8-sig")), delimiter=";"))
    assert nom == "Affectation_P1.csv"
    assert lignes[0] == ["Mnémonique", "Adresse", "Type", "Commentaire", "Station", "Châssis", "Emplacement", "Repère"]
    assert lignes[1] == ["Marche", "%I0.0", "BOOL", "Bouton marche", "API1", "0", "1", "=A1+S01-A1:I0"]
    assert lignes[7] == ["=A1+S01-A2:AI0", "%IW2", "INT", "", "API1", "0", "2", "=A1+S01-A2:AI0"]
    assert len(lignes) == 11  # en-tête et dix points adressés (pas les alimentations)
    nom, contenu = exporter(gabarit, ctx, "xlsx")
    assert nom == "Affectation_P1.xlsx" and contenu[:2] == b"PK"


def test_instantane_garde_les_adresses(scene, session):
    from tableau.db.instantane import comparer, instantane

    avant = instantane(session, scene["projet"])
    a1 = next(a for a in avant["appareils"] if a["repere"] == "=A1+S01-A1")
    assert [(f["designation"], f.get("adresse")) for f in a1["fonctions"]][:4] == [(None, None), ("L+", None), ("M", None), ("I0", "%I0.0")]
    modifier_point_automate(session, point_automate_par_repere(scene["projet"], "-A1:I0"), mnemonique="Marche")
    diff = comparer(avant, instantane(session, scene["projet"]))
    assert [m["objet"] for m in diff["modifies"]] == ["=A1+S01-A1"]


# --- API et ligne de commande -------------------------------------------------------------------------


def test_api_des_automates(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        s.commit()
        projet, a1, a2, x1, page = (str(sc[k].id) for k in ("projet", "a1", "a2", "x1", "page"))
    lecture = TestClient(creer_app(url))
    assert lecture.post(f"/projets/{projet}/automates", json={}).status_code == 403
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    assert c.post(f"/projets/{projet}/automates", json={"article": "acme:TB-2.5-GR"}).status_code == 422
    a3 = c.post(f"/projets/{projet}/automates", json={"structure": S01, "station": "API2", "adresse_depart": 4}).json()["id"]
    assert len(c.post(f"/appareils/{a3}/points_automate", json={"type": "DO", "nombre": 3}).json()["ids"]) == 3
    assert len(c.post(f"/appareils/{a3}/points_automate", json={"type": "alimentation", "designations": "L+, M"}).json()["ids"]) == 2
    assert c.post(f"/appareils/{a3}/points_automate", json={"type": "DO", "debut": 1}).status_code == 422
    # Lecture : schéma (drapeau, adresse, représentation par la boîte d'automate) et liste des entrées-sorties.
    schema = c.get(f"/projets/{projet}/schema").json()
    ap = next(a for a in schema["appareils"] if a["id"] == a1)
    i0 = next(f for f in ap["fonctions"] if f["designation"] == "I0")
    assert ap["automate"] and (i0["adresse"], [s["code"] for s in i0["symboles"]], i0["placements"][0]["type"]) == ("%I0.0", ["entree-automate"], "boite_noire")
    assert not next(a for a in schema["appareils"] if a["id"] == x1)["automate"]
    x = c.get(f"/appareils/{a1}/automate").json()
    assert (x["repere"], x["station"], x["chassis"], x["emplacement"], x["format"],
            [p["type"] for p in x["points"]][:3]) == ("=A1+S01-A1", "API1", "0", "1", "cei", ["alimentation"] * 2 + ["DI"])
    assert c.get(f"/appareils/{x1}/automate").status_code == 422
    assert [x["repere"] for x in c.get(f"/projets/{projet}/automates").json()] == ["=A1+S01-A1", "=A1+S01-A2", "=A1+S01-A3"]
    # Saisie d'un point, réglages, adressage.
    r = c.patch(f"/points_automate/{x['points'][2]['id']}", json={"mnemonique": "Marche", "texte": "Bouton marche"}).json()
    assert (r["repere"], r["adresse"], r["mnemonique"]) == ("=A1+S01-A1:I0", "%I0.0", "Marche")
    assert c.patch(f"/points_automate/{x['points'][2]['id']}", json={"adresse": ""}).json()["adresse"] is None
    assert c.patch(f"/points_automate/{x['boite']['id']}", json={"adresse": "%I0.0"}).status_code == 422  # la boîte d'automate
    assert c.patch(f"/points_automate/{a1}", json={"adresse": "%I0.0"}).status_code == 404
    assert c.patch(f"/appareils/{a2}/automate", json={"adresse_depart": "8", "format": "ea"}).status_code == 200
    assert c.patch(f"/appareils/{a2}/automate", json={"format": "rien"}).status_code == 422
    r = c.post(f"/projets/{projet}/adresser", json={"station": "API1"}).json()
    assert r["cartes"] == 2 and {"point": "=A1+S01-A2:AI0", "avant": None, "apres": "EW8"} in r["changements"]
    assert {"point": "=A1+S01-A1:I0", "avant": None, "apres": "%I0.0"} in r["changements"]
    r = c.post(f"/projets/{projet}/adresser", json={"cartes": [a3], "debut": 2}).json()
    assert [x["apres"] for x in r["changements"]] == ["%Q2.0", "%Q2.1", "%Q2.2"]
    svg = c.get(f"/pages/{page}.svg", params={"editeur": True}).text
    assert 'data-mnemonique="Marche"' in svg
    # Vue d'ensemble automate : page de vue d'ensemble, renvois croisés dans les deux SVG.
    vue = c.post(f"/projets/{projet}/pages", json={"numero": "10", "nom": "Vue", "structure": S01, "type": "vue_ensemble"}).json()["id"]
    assert c.post(f"/pages/{vue}/vue_ensemble", json={"carte": a1}).status_code == 200
    assert c.post(f"/pages/{page}/vue_ensemble", json={"carte": a1}).status_code == 422
    assert 'data-lien-page="=A1+S01/1"' in c.get(f"/pages/{vue}.svg").text
    assert 'data-lien-page="=A1+S01/10"' in c.get(f"/pages/{page}.svg").text
    # Structure de l'automate et point de bus.
    assert c.patch(f"/appareils/{a1}/automate", json={"chassis": "0", "emplacement": "1"}).status_code == 200
    bk = c.post(f"/projets/{projet}/automates", json={"article": "acme:BK-PN-8E", "structure": S01, "station": "API1",
                                                      "chassis": "1", "emplacement": "1"}).json()["id"]
    x = c.get(f"/appareils/{bk}/automate").json()
    assert (x["station"], x["chassis"], x["emplacement"]) == ("API1", "1", "1")
    x1 = next(pt for pt in x["points"] if pt["point"] == "X1")
    r = c.patch(f"/points_automate/{x1['id']}", json={"bus": "PN1", "adresse_station": "3"}).json()
    assert (r["bus"], r["adresse_station"]) == ("PN1", "3") and x1["type"] == "bus"
    # Configuration en AutomationML et import d'une table de mnémoniques.
    aml = c.get(f"/projets/{projet}/automates.aml")
    assert aml.status_code == 200 and aml.headers["content-type"].startswith("application/xml")
    assert "Automates_P1.aml" in aml.headers["content-disposition"] and b"CAEXFile" in aml.content
    r = c.post(f"/projets/{projet}/mnemoniques", json={"contenu": "Adresse;Mnémonique\r\n%I0.2;Depart\r\n"}).json()
    assert r["ecrit"] and r["appliques"][0]["point"] == "=A1+S01-A1:I2"
    r = c.post(f"/projets/{projet}/mnemoniques", json={"contenu": "Adresse;Mnémonique\r\n%I0.3;Depart\r\n", "simuler": True}).json()
    assert not r["ecrit"] and r["conflits"][0]["motif"] == "mnémonique déjà porté par =A1+S01-A1:I2"


def test_cli_des_automates(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    capsys.readouterr()
    assert main([*db, "automate", "ajouter", "demo", "P1", "acme:CPU-4E2S", "--structure", S01, "--station", "API1",
                 "--chassis", "0", "--emplacement", "1"]) == 0
    assert "carte =A1+S01-A1 (acme:CPU-4E2S), station API1 : points L+ M I0=%I0.0 I1=%I0.1" in capsys.readouterr().out
    assert main([*db, "automate", "ajouter", "demo", "P1", "acme:TB-2.5-GR"]) == 1
    # `--automate` reste accepté comme synonyme de `--station`.
    assert main([*db, "automate", "ajouter", "demo", "P1", "--structure", S01, "--identifiant=-A2", "--automate", "API1",
                 "--emplacement", "2"]) == 0
    assert main([*db, "automate", "points", "demo", "P1", "--type", "DO", "--", "-A2", "3"]) == 0
    assert "=A1+S01-A2 : points Q0 Q1 Q2 ajoutés" in capsys.readouterr().out
    assert main([*db, "automate", "points", "demo", "P1", "--type", "alimentation", "--designation", "L+", "--designation", "M", "--",
                 "-A2"]) == 0
    assert main([*db, "automate", "points", "demo", "P1", "--type", "DO", "--debut", "0", "--", "-A2"]) == 1
    capsys.readouterr()
    assert main([*db, "automate", "adresser", "demo", "P1", "--station", "API1"]) == 0
    sortie = capsys.readouterr().out
    assert "=A1+S01-A2:Q0 : - → %Q1.0" in sortie and "2 carte(s), 3 adresse(s) changée(s)" in sortie
    assert main([*db, "automate", "regler", "demo", "P1", "--adresse-depart", "5", "--format", "ea", "--", "-A2"]) == 0
    assert "=A1+S01-A2 : station API1, châssis -, emplacement 2, adresse de départ 5, format ea" in capsys.readouterr().out
    assert main([*db, "automate", "adresser", "demo", "P1", "--", "-A2"]) == 0
    assert "=A1+S01-A2:Q0 : %Q1.0 → A5.0" in capsys.readouterr().out
    assert main([*db, "automate", "point", "demo", "P1", "--mnemonique", "Pompe", "--texte", "Commande pompe", "--", "-A2:Q0"]) == 0
    assert "=A1+S01-A2:Q0 (DO) : adresse A5.0, mnémonique Pompe" in capsys.readouterr().out
    assert main([*db, "automate", "point", "demo", "P1", "--adresse", "", "--", "-A2:Q0"]) == 0
    assert "adresse -, mnémonique Pompe" in capsys.readouterr().out
    assert main([*db, "automate", "montrer", "demo", "P1", "--", "-A2"]) == 0
    sortie = capsys.readouterr().out
    assert "carte =A1+S01-A2  -  station API1  châssis -  emplacement 2  départ 5  format ea" in sortie
    assert "Pompe" in sortie and "[non placé]" in sortie
    assert "1 point(s) sans adresse : Q0" in sortie
    assert main([*db, "automate", "montrer", "demo", "P1"]) == 0
    assert "carte =A1+S01-A1" in capsys.readouterr().out
    # Vue d'ensemble automate sur une page de vue d'ensemble.
    assert main([*db, "page", "ajouter", "demo", "P1", "10", "--nom", "Vue d'ensemble", "--structure", S01,
                 "--type", "vue_ensemble"]) == 0
    capsys.readouterr()
    assert main([*db, "automate", "vue-ensemble", "demo", "P1", "=A1+S01/10", "--", "-A1"]) == 0
    assert "vue d'ensemble de =A1+S01-A1 sur =A1+S01/10 : 8 point(s)" in capsys.readouterr().out
    # Point de bus : nom du bus et adresse de station.
    assert main([*db, "automate", "ajouter", "demo", "P1", "acme:BK-PN-8E", "--structure", S01, "--identifiant=-A3",
                 "--station", "API1", "--chassis", "1", "--emplacement", "1"]) == 0
    capsys.readouterr()
    assert main([*db, "automate", "point", "demo", "P1", "--bus", "PN1", "--adresse-station", "3", "--", "-A3:X1"]) == 0
    assert "=A1+S01-A3:X1 (bus) : adresse -, mnémonique -, bus PN1 station 3" in capsys.readouterr().out
    # Configuration automate en AutomationML.
    assert main([*db, "automate", "aml", "demo", "P1", "--sortie", str(tmp_path)]) == 0
    assert "configuration automate exportée" in capsys.readouterr().out
    aml = (tmp_path / "Automates_P1.aml").read_text(encoding="utf-8")
    assert "<InstanceHierarchy Name=\"P1\">" in aml and 'Name="X1"' in aml and ">PN1<" in aml
    # Import d'une table de mnémoniques : conflit (rien d'écrit), puis application.
    table = tmp_path / "mnemoniques.csv"
    table.write_text("Adresse;Mnémonique;Commentaire\r\n%I0.0;Marche;Bouton marche\r\n%Z9.9;Perdu;\r\n", encoding="utf-8-sig")
    assert main([*db, "automate", "mnemoniques", "demo", "P1", str(table), "--simuler"]) == 0
    sortie = capsys.readouterr().out
    assert "ignoré    ligne 2" in sortie and "rien d'écrit" in sortie
    assert main([*db, "automate", "mnemoniques", "demo", "P1", str(table)]) == 0
    assert "appliqué  ligne 1" in capsys.readouterr().out
    capsys.readouterr()
    assert main([*db, "automate", "montrer", "demo", "P1", "--", "-A1"]) == 0
    assert "Marche" in capsys.readouterr().out
    assert main([*db, "exporter", "demo", "P1", "liste-affectation", "--format", "csv", "--sortie", str(tmp_path)]) == 0
    assert "Pompe" not in (tmp_path / "Affectation_P1.csv").read_text(encoding="utf-8-sig")  # sans adresse : pas dans la liste
    assert "%I0.0" in (tmp_path / "Affectation_P1.csv").read_text(encoding="utf-8-sig")
