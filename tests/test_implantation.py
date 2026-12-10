"""Implantation 2D, comme dans EPLAN Electric P8 : page d'implantation à l'échelle, armoire, plaque de montage,
rails et goulottes, appareils placés aux dimensions de leur article (accrochage au rail, bornes à la suite,
rotation 0/90/180/270), accessoires de rail (butée d'extrémité, plaque d'extrémité, séparateur),
navigateur d'implantation, contrôles, nomenclature (rails et goulottes en mètres, accessoires à la pièce),
rapports, rendu SVG et PDF, API et ligne de commande (SQLite et PostgreSQL)."""

from __future__ import annotations

import html
import io
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_implantation import (
    ajouter_accessoire,
    ajouter_objet,
    changer_article,
    controler_implantation,
    deplacer,
    echelle,
    fonctions_placables,
    lire_echelle,
    lire_page,
    lire_rotation,
    occupation,
    orienter,
    placer_appareil,
    placer_fonction,
    redimensionner,
    regler_page,
    supprimer,
    texte_echelle,
    tourner,
)
from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_bornier, creer_projet, supprimer_appareil
from tableau.db.depot_rapports import ajouter_rapport, generer
from tableau.db.depot_schemas import calculer_schema, controler_schema, creer_page, placer
from tableau.db.nomenclature import calculer

from .test_projets import charger_demo

S01 = "=A1+S01"
JS_AIMANT = Path(__file__).resolve().parents[1] / "src" / "tableau" / "editeur" / "aimant_implantation.js"


def _regles(constats, prefixe="implantation."):
    return sorted((c.regle, c.objet, c.message) for c in constats if c.regle.startswith(prefixe))


def _scene(session):
    """Projet P1, coffret =A1+S01 : alimentation -G1 (40 × 125), disjoncteur -F1 (17,5 × 85), relais -K1 (6,2 × 90),
    bornier -X1 de trois bornes (5,2 × 60), fiche M12 -X2 (article sans dimensions) ; câble -W1 et capteur -B1
    hors du coffret. Page d'implantation 31 à 1:5 : plaque P1 (500 × 600 en (0, 0)), goulotte G1 de 400 mm en
    (20, 0), rail R1 de 300 mm en (20, 100)."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    g1 = ajouter_appareil(session, p, "-G1", S01, "volta:PS-24-5")
    f1 = ajouter_appareil(session, p, "-F1", S01, "volta:MCB-C10-1P")
    k1 = ajouter_appareil(session, p, "-K1", S01, "volta:RL-24-1W")
    x1 = creer_bornier(session, p, "-X1", S01)
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 3)
    x2 = ajouter_appareil(session, p, "-X2", S01, "acme:CON-M12-4M")
    b1 = ajouter_appareil(session, p, "-B1", "=A1+FELD", "acme:SNS-PNP-M18")
    page = creer_page(session, p, "31", "Implantation", S01, type_="implantation", echelle="1:5")
    plaque = ajouter_objet(session, page, "plaque", 0, 0, largeur=500, hauteur=600)
    g = ajouter_objet(session, page, "goulotte", 20, 0, longueur=400, article="acme:GT-40x60")
    r = ajouter_objet(session, page, "rail", 20, 100, longueur=300, article="acme:TS35-7.5")
    return {"projet": p, "page": page, "g1": g1, "f1": f1, "k1": k1, "x1": x1, "x2": x2, "b1": b1, "plaque": plaque,
            "goulotte": g, "rail": r}


@pytest.fixture
def scene(session):
    return _scene(session)


def _principale(ap):
    return fonctions_placables(ap)[0]


# --- page et objets d'implantation ----------------------------------------------------------------------


def test_page_d_implantation_et_echelle(scene, session):
    page, p = scene["page"], scene["projet"]
    assert page.type == "implantation" and page.echelle == 5 and texte_echelle(page) == "1:5" and echelle(page) == 5
    assert [lire_echelle(x) for x in ("1:10", "20", 2, "2:1", "1:2,5")] == [10, 20, 2, 0.5, 2.5]
    with pytest.raises(ErreurDepot, match="échelle illisible"):
        lire_echelle("cinq")
    regler_page(session, page, "1:10", cotes=True)
    assert page.echelle == 10 and page.cotes
    regler_page(session, page, "")  # 1:1, comme EPLAN par défaut
    assert page.echelle is None and texte_echelle(page) == "1:1"
    with pytest.raises(ErreurDepot, match="seule une page d'implantation ou de topologie a une échelle"):
        creer_page(session, p, "1", "Schéma", S01, echelle="1:5")
    schema = creer_page(session, p, "1", "Schéma", S01)
    with pytest.raises(ErreurDepot, match="pas une page d'implantation"):
        ajouter_objet(session, schema, "rail", 0, 0, longueur=100)
    with pytest.raises(ErreurDepot, match="pas une page d'implantation"):
        placer_fonction(session, schema, _principale(scene["k1"]), 0, 0)
    with pytest.raises(ErreurDepot, match="pas une page d'implantation"):
        regler_page(session, schema, "1:5")


def test_objets_d_implantation(scene, session):
    page, plaque, g, r = scene["page"], scene["plaque"], scene["goulotte"], scene["rail"]
    assert (plaque.designation, plaque.largeur, plaque.hauteur, plaque.article) == ("P1", 500, 600, None)
    # Un profilé se décrit couché : la hauteur de l'article est la largeur vue de face (40 mm, 35 mm).
    assert (g.designation, g.largeur, g.hauteur, g.horizontal, g.longueur, g.article.cle) == ("G1", 400, 40, True, 400, "acme:GT-40x60")
    assert (r.designation, r.largeur, r.hauteur, r.longueur) == ("R1", 300, 35, 300)
    v = ajouter_objet(session, page, "goulotte", 0, 60, longueur=500, vertical=True)
    assert (v.designation, v.largeur, v.hauteur, v.horizontal) == ("G2", 40, 500, False)  # 40 mm sans article
    assert ajouter_objet(session, page, "rail", 20, 300, longueur=200).hauteur == 35  # rail DIN 35 sans article
    a = ajouter_objet(session, page, "armoire", -35, -35, article="acme:CF-600x800")
    assert (a.designation, a.largeur, a.hauteur) == ("A1", 600, 800)
    mp = ajouter_objet(session, page, "plaque", 600, 0, article="acme:MP-600x800", designation="MP")
    assert (mp.designation, mp.largeur, mp.hauteur) == ("MP", 530, 730)
    with pytest.raises(ErreurDepot, match="déjà présent"):
        ajouter_objet(session, page, "plaque", 0, 0, largeur=10, hauteur=10, designation="MP")
    with pytest.raises(ErreurDepot, match="largeur et hauteur attendues"):
        ajouter_objet(session, page, "plaque", 0, 0)
    with pytest.raises(ErreurDepot, match="longueur positive attendue"):
        ajouter_objet(session, page, "rail", 0, 0)
    with pytest.raises(ErreurDepot, match="objet d'implantation : armoire"):
        ajouter_objet(session, page, "fenetre", 0, 0, largeur=10, hauteur=10)
    redimensionner(session, r, longueur=350)
    redimensionner(session, v, longueur=450)
    assert (r.largeur, v.hauteur) == (350, 450)
    with pytest.raises(ErreurDepot, match="seuls un rail, une goulotte ou un chemin"):
        redimensionner(session, plaque, longueur=10)


def test_changer_l_article_d_un_objet_pose(scene, session):
    """Propriétés de l'objet › article (Pro Panel) : l'article d'un objet posé se change ou se retire ; les dimensions
    suivent l'article comme à la pose (profil d'un rail ou d'une goulotte, même axe ; taille d'une plaque, même coin)."""
    page, plaque, r = scene["page"], scene["plaque"], scene["rail"]
    (g1,) = placer_appareil(session, page, scene["g1"], 60, None, rail=r)
    changer_article(session, r, None)  # retiré : dimensions gardées, l'appareil reste sur le rail
    assert (r.article, r.largeur, r.hauteur, g1.rail) == (None, 300, 35, r)
    changer_article(session, r, "TS35-7.5")  # référence seule, comme à la pose
    assert (r.article.cle, r.largeur, r.hauteur) == ("acme:TS35-7.5", 300, 35)
    # Goulotte posée à 60 mm de profil, sans article : l'article la ramène à 40 mm autour du même axe.
    g = ajouter_objet(session, page, "goulotte", 0, 200, longueur=300, largeur=60)
    changer_article(session, g, "acme:GT-40x60")
    assert (g.x, g.y, g.largeur, g.hauteur, g.article.cle) == (0, 210, 300, 40, "acme:GT-40x60")
    v = ajouter_objet(session, page, "goulotte", 400, 0, longueur=200, largeur=60, vertical=True)
    changer_article(session, v, "acme:GT-40x60")
    assert (v.x, v.y, v.largeur, v.hauteur) == (410, 0, 40, 200)
    changer_article(session, plaque, "acme:MP-600x800")  # plaque : taille de l'article, coin haut gauche gardé
    assert (plaque.x, plaque.y, plaque.largeur, plaque.hauteur) == (0, 0, 530, 730)
    changer_article(session, plaque, "")
    assert (plaque.article, plaque.largeur, plaque.hauteur) == (None, 530, 730)
    with pytest.raises(ErreurDepot):
        changer_article(session, plaque, "acme:NEXISTE-PAS")
    assert plaque.article is None
    z = ajouter_objet(session, page, "zone_interdite", 0, 500, largeur=20, hauteur=20)
    with pytest.raises(ErreurDepot, match="zone interdite au perçage : pas d'article"):
        changer_article(session, z, "acme:MP-600x800")
    changer_article(session, z, None)  # retirer ce qui n'y est pas : rien


# --- placement d'appareils ---------------------------------------------------------------------------------


def test_placement_sur_le_rail(scene, session):
    page, r = scene["page"], scene["rail"]
    # Sans position : au début du rail, centré sur lui (rail de 35 mm en y = 100 : axe en 117,5).
    (g1,) = placer_appareil(session, page, scene["g1"], rail=r)
    assert (g1.x, g1.y, g1.largeur, g1.hauteur, g1.rail) == (20, 55, 40, 125, r)
    # Puis après le dernier appareil du rail.
    (f1,) = placer_appareil(session, page, scene["f1"], rail=r)
    assert (f1.x, f1.y) == (60, 75)
    # Une position dont le centre tombe sur le rail s'y accroche : seule la position le long du rail compte.
    k1 = placer_fonction(session, page, _principale(scene["k1"]), 150, 70)
    assert (k1.x, k1.y, k1.rail) == (150, 72.5, r)
    # Un bornier place ses bornes l'une après l'autre (largeur de borne de l'article : 5,2 mm).
    bornes = placer_appareil(session, page, scene["x1"], rail=r)
    assert [(q.fonction.designation, q.x, q.y) for q in bornes] == [("1", 156.2, 87.5), ("2", 161.4, 87.5), ("3", 166.6, 87.5)]
    with pytest.raises(ErreurDepot, match="tout est déjà placé"):
        placer_appareil(session, page, scene["x1"], rail=r)
    # Hors d'un rail : position libre.
    libre = placer_fonction(session, page, _principale(scene["g1"]), 300, 400)
    assert (libre.x, libre.y, libre.rail) == (300, 400, None)
    # Déplacer : glisse le long du rail, se libère hors du rail, s'accroche à un autre rail.
    deplacer(session, k1, 200, 60)
    assert (k1.x, k1.y, k1.rail) == (200, 72.5, r)
    deplacer(session, k1, 400, 300)
    assert (k1.x, k1.y, k1.rail) == (400, 300, None)
    r2 = ajouter_objet(session, page, "rail", 450, 100, longueur=400, vertical=True)
    deplacer(session, k1, 460, 200)
    assert (k1.x, k1.y, k1.rail) == (464.4, 200, r2)  # rail vertical : centré en x, glisse en y
    # Déplacer un rail emmène ses appareils ; une plaque emmène ce qui est dessus.
    deplacer(session, r, 30, 110)
    assert (g1.x, g1.y, f1.x, bornes[0].x) == (30, 65, 70, 166.2)
    deplacer(session, scene["plaque"], 10, 10)
    assert (r.x, r.y, g1.x, g1.y, scene["goulotte"].x) == (40, 120, 40, 75, 30)
    # Un appareil dont l'article n'a pas de dimensions ne se place pas ; un câble non plus.
    with pytest.raises(ErreurDepot, match="n'a pas de dimensions"):
        placer_appareil(session, page, scene["x2"], 0, 0)
    w1 = ajouter_appareil(session, scene["projet"], "-W1", "=A1", "acme:CBL-5G1.5")
    with pytest.raises(ErreurDepot, match="aucune fonction principale portant un article"):
        placer_appareil(session, page, w1, 0, 0)
    with pytest.raises(ErreurDepot, match="position"):
        placer_fonction(session, page, _principale(scene["f1"]))
    with pytest.raises(ErreurDepot, match="n'est pas un rail"):
        placer_fonction(session, page, _principale(scene["f1"]), rail=scene["goulotte"])
    # L'implantation n'entre ni dans l'autoconnecting ni dans les potentiels.
    sc = calculer_schema(session, scene["projet"])
    assert sc.segments[page.id] == [] and not sc.resultat.connexions


def test_navigateur_d_implantation(scene, session):
    page = scene["page"]
    placer_appareil(session, page, scene["g1"], rail=scene["rail"])
    placer_fonction(session, page, _principale(scene["x1"]).appareil.fonctions[-1], rail=scene["rail"])  # -X1:3
    x = lire_page(session, page)
    assert (x["texte_echelle"], x["lieu"], x["origine"]) == ("1:5", "+S01", [10.0, 10.0])
    assert [(o["designation"], o["type"], o["longueur"]) for o in x["objets"]] == [("G1", "goulotte", 400), ("P1", "plaque", None),
                                                                                    ("R1", "rail", 300)]
    rail = next(o for o in x["objets"] if o["type"] == "rail")
    assert (rail["appareils"], rail["occupe"]) == (2, 45.2)
    # Appareils du lieu de montage +S01 seulement (pas -B1 en +FELD) ; le bornier, borne par borne.
    assert [(a["repere"], a["place"]) for a in x["appareils"]] == [("=A1+S01-F1", False), ("=A1+S01-G1", True), ("=A1+S01-K1", False),
                                                                    ("=A1+S01-X1", False), ("=A1+S01-X2", False)]
    bornier = next(a for a in x["appareils"] if a["repere"] == "=A1+S01-X1")
    assert bornier["bornier"] and [(f["designation"], bool(f["placements"])) for f in bornier["fonctions"]] == [
        ("1", False), ("2", False), ("3", True)]
    x2 = next(a for a in x["appareils"] if a["repere"] == "=A1+S01-X2")["fonctions"][0]
    assert (x2["article"], x2["largeur"]) == ("acme:CON-M12-4M", None)
    # Le bornier complète ses bornes non placées.
    assert [q.fonction.designation for q in placer_appareil(session, page, scene["x1"], rail=scene["rail"])] == ["1", "2"]


def test_controles(scene, session):
    p, page, r = scene["projet"], scene["page"], scene["rail"]
    nom = "=A1+S01/31"
    placer_appareil(session, page, scene["g1"], rail=r)
    redimensionner(session, r, longueur=50)                       # -G1 (40) et -F1 (17,5) sur 50 mm : rail plein
    placer_appareil(session, page, scene["f1"], rail=r)
    k1 = placer_fonction(session, page, _principale(scene["k1"]), 450, 550)   # dépasse de la plaque (500 × 600)
    placer_fonction(session, page, _principale(scene["k1"]), 455, 300)        # deuxième placement
    page2 = creer_page(session, p, "32", "Porte", S01, type_="implantation")
    placer_fonction(session, page2, _principale(scene["g1"]), 0, 0)
    bornes = placer_appareil(session, page, scene["x1"], 100, 0)              # libres, sur la goulotte G1
    assert [q.rail for q in bornes] == [None] * 3
    k1.largeur = 7  # l'article mesure 6,2 mm (sans gabarit de perçage posé à même la plaque : contrôle à part, lot V6-2)
    assert [x for x in _regles(controler_implantation(session, p)) if x[0] != "implantation.usinage_sans_gabarit"] == [
        ("implantation.chevauchement", nom, "-X1:1 chevauche la goulotte G1"),
        ("implantation.chevauchement", nom, "-X1:2 chevauche la goulotte G1"),
        ("implantation.chevauchement", nom, "-X1:3 chevauche la goulotte G1"),
        # -G1 (125 mm de haut sur le rail en y 100) : 25 mm de dégagement en haut, la goulotte est à 15 mm
        ("implantation.degagement", nom, "goulotte G1 dans le dégagement de montage de -G1 : 15 mm au-dessus, 25 mm requis"),
        ("implantation.dimensions", nom, "-K1 : placé en 7 × 90 mm, article en 6.2 × 90 mm (Mettre à jour les dimensions)"),
        ("implantation.doublon", "=A1+S01-G1", "placé 2 fois en implantation (=A1+S01/31, =A1+S01/32)"),
        ("implantation.doublon", "=A1+S01-K1", "placé 2 fois en implantation (=A1+S01/31, =A1+S01/31)"),
        ("implantation.hors_plaque", nom, "-K1 hors de la plaque de montage"),
        ("implantation.rail_plein", nom, "-F1 dépasse du rail R1"),
        ("implantation.rail_plein", nom, "rail R1 plein : 57.5 mm occupés pour 50 mm de rail"),
        ("implantation.sans_dimensions", "=A1+S01-X2", "article acme:CON-M12-4M sans dimensions : ne peut pas être placé"),
    ]
    # Deux appareils qui se chevauchent ; les appareils non placés du lieu de montage.
    deplacer(session, bornes[0], 300, 300)
    deplacer(session, bornes[1], 302, 310)
    regles = _regles(controler_schema(session, p))
    assert ("implantation.chevauchement", nom, "-X1:1 et -X1:2 se chevauchent") in regles
    supprimer(session, bornes[2])
    assert ("implantation.non_place", "=A1+S01-X1", "1 sur 3 non placée(s) en implantation : 3") in _regles(controler_schema(session, p))
    # Les constats du projet portent ceux de l'implantation.
    from tableau.db.controles import controler_projet

    assert any(c.regle == "implantation.rail_plein" for c in controler_projet(session, p))


def test_non_place_et_suppressions(scene, session):
    p, page, r = scene["projet"], scene["page"], scene["rail"]
    regles = _regles(controler_implantation(session, p))
    assert [(x[0], x[1]) for x in regles if x[0] == "implantation.non_place"] == [
        ("implantation.non_place", f"=A1+S01-{x}") for x in ("F1", "G1", "K1", "X1")]
    poses = placer_appareil(session, page, scene["x1"], rail=r)
    k1 = placer_fonction(session, page, _principale(scene["k1"]), rail=r)
    # Retirer le rail : ses appareils restent, libres.
    supprimer(session, r)
    assert all(q.rail is None for q in [*poses, k1]) and r not in page.objets_implantation
    # Supprimer l'appareil supprime son placement.
    supprimer_appareil(session, scene["k1"])
    session.expire(page)
    assert sorted(q.fonction.repere for q in page.placements_implantation) == ["=A1+S01-X1:1", "=A1+S01-X1:2", "=A1+S01-X1:3"]
    supprimer(session, poses[0])
    assert not _principale(scene["x1"]).implantations
    # Une page de rapport ne reçoit rien.
    rapport = generer(session, ajouter_rapport(session, p, "nomenclature", "100", structure="=A1&RAP"))[0]
    rapport.type = "implantation"  # même déguisée
    with pytest.raises(ErreurDepot, match="page de rapport"):
        ajouter_objet(session, rapport, "rail", 0, 0, longueur=100)


# --- nomenclature, rapports, rendu, instantané --------------------------------------------------------------


def test_nomenclature_rails_et_goulottes_en_metres(scene, session):
    p, page = scene["projet"], scene["page"]
    ajouter_objet(session, page, "rail", 20, 300, longueur=250, article="acme:TS35-7.5")
    ajouter_objet(session, page, "armoire", -35, -35, article="acme:CF-600x800")
    lignes = [(l.repere, l.article, l.quantite, l.unite, l.libelle) for l in calculer(session, p).lignes if l.article.startswith("acme:")
              and l.article.split(":")[1][:2] in ("TS", "GT", "CF")]
    assert lignes == [("=A1+S01 A1", "acme:CF-600x800", 1, None, "armoire A1"), ("=A1+S01 G1", "acme:GT-40x60", 0.4, "m", "goulotte G1"),
                      ("=A1+S01 R1", "acme:TS35-7.5", 0.3, "m", "rail R1"), ("=A1+S01 R2", "acme:TS35-7.5", 0.25, "m", "rail R2")]
    # La plaque sans article n'est pas comptée ; regroupé, le rail fait 0,55 m.
    n = calculer(session, p, regrouper=True)
    rail = next(l for l in n.lignes if l.article == "acme:TS35-7.5")
    assert (rail.quantite, rail.unite, rail.reperes) == (0.55, "m", ["=A1+S01 R1", "=A1+S01 R2"])
    assert not [l for l in calculer(session, p, structure="+S02").lignes if l.article == "acme:TS35-7.5"]
    assert [l.quantite for l in calculer(session, p, structure="+S01").lignes if l.article == "acme:TS35-7.5"] == [0.3, 0.25]


def test_rapports_d_implantation(scene, session):
    from tableau.exports.contexte import contexte_schema
    from tableau.schemas.rendu import rendre_page

    p, page = scene["projet"], scene["page"]
    placer_appareil(session, page, scene["g1"], rail=scene["rail"])
    ctx = contexte_schema(session, p)
    g1 = next(x for x in ctx["implantation"] if x["repere"] == "=A1+S01-G1")
    assert (g1["place"], g1["page"], g1["x"], g1["y"], g1["largeur"], g1["hauteur"], g1["rail"], g1["profondeur"]) == (
        True, "=A1+S01/31", 20, 55, 40, 125, "R1", 120)
    k1 = next(x for x in ctx["implantation"] if x["repere"] == "=A1+S01-K1")
    assert (k1["place"], k1["page"], k1["largeur"], k1["placable"]) == (False, None, 6.2, True)
    x2 = next(x for x in ctx["implantation"] if x["repere"] == "=A1+S01-X2")
    assert (x2["placable"], x2["largeur"]) == (False, None)
    assert [x["repere"] for x in ctx["implantation"] if x["appareil"] == "=A1+S01-X1"] == [f"=A1+S01-X1:{i}" for i in (1, 2, 3)]
    assert [(o["designation"], o["longueur"], o["longueur_m"], o["occupe"]) for o in ctx["objets_implantation"]] == [
        ("G1", 400, 0.4, None), ("P1", None, None, None), ("R1", 300, 0.3, 40)]
    assert contexte_schema(session, p, "+S02")["objets_implantation"] == []
    # Formulaires du profil : liste d'implantation et longueurs de rail et de goulotte.
    pages = generer(session, ajouter_rapport(session, p, "liste-implantation", "700", structure="=A1&RAP"))
    svg = html.unescape(rendre_page(pages[0], calculer_schema(session, p)))
    assert "Liste d'implantation" in svg and "=A1+S01-G1" in svg and "non placé" in svg and "PS-24-5" in svg
    pages = generer(session, ajouter_rapport(session, p, "rails-goulottes", "710", structure="=A1&RAP"))
    svg = rendre_page(pages[0], calculer_schema(session, p))
    assert "Rails et goulottes" in svg and "TS35-7.5" in svg and ">400<" in svg and "P1" not in svg.split("Rails et goulottes")[1].split("</g>")[0]
    # Accessoires de rail : un formulaire à part (ils n'ont pas de longueur).
    ajouter_accessoire(session, scene["rail"], "butee", 250, article="acme:STOP-35")
    pages = generer(session, ajouter_rapport(session, p, "accessoires-rail", "720", structure="=A1&RAP"))
    svg = rendre_page(pages[0], calculer_schema(session, p))
    assert "Accessoires de rail" in svg and "STOP-35" in svg and ">B1<" in svg and ">R1<" in svg
    # Export xlsx du profil : appareils et longueurs.
    from tableau.db.depot_projets import moteur_projet
    from tableau.exports.moteur import exporter

    gabarit = next(g for g in moteur_projet(p).standard.exports if g.code == "implantation")
    nom, contenu = exporter(gabarit, ctx, "xlsx")
    assert nom == "Implantation_P1.xlsx" and contenu[:2] == b"PK"


def test_rendu_a_l_echelle(scene, session):
    from tableau.schemas.rendu import rendre_page

    p, page = scene["projet"], scene["page"]
    placer_appareil(session, page, scene["g1"], rail=scene["rail"])
    placer_appareil(session, page, scene["k1"], rail=scene["rail"])
    sc = calculer_schema(session, p)
    svg = rendre_page(page, sc, editeur=True)
    assert 'class="impl" data-echelle="5" data-origine-x="10" data-origine-y="10" transform="translate(10 10) scale(0.2)"' in svg
    assert 'data-type="objet_implantation"' in svg and 'data-objet="rail"' in svg and 'data-designation="R1"' in svg
    assert 'data-type="implantation"' in svg and 'data-x="60" data-y="72.5"' in svg and f'data-rail="{scene["rail"].id}"' in svg
    assert ">-G1<" in svg and ">-K1<" in svg  # repère sans la structure de la page
    assert 'rotate(-90' in svg  # -K1 étroit (6,2 mm) : repère vertical
    assert '<g class="cart" data-champ="echelle">' in svg and ">1:5<" in svg  # cartouche : échelle
    assert "cote" not in svg.split('class="impl"')[1].split("class=")[0]
    regler_page(session, page, cotes=True)
    svg = rendre_page(page, sc)
    assert 'class="cote"' in svg and ">500<" in svg and ">600<" in svg and ">300<" in svg
    # Une page de schéma garde son cartouche sans échelle.
    autre = creer_page(session, p, "1", "Schéma", S01)
    placer(session, autre, scene["k1"].fonctions[0], 50, 50)
    svg = rendre_page(autre, calculer_schema(session, p))
    assert 'class="impl"' not in svg and ">1:5<" not in svg


def test_pdf_de_l_implantation(scene, session):
    pypdf = pytest.importorskip("pypdf")
    try:
        import cairosvg  # noqa: F401
    except (ImportError, OSError):
        pytest.skip("cairo absent")
    from tableau.exports.pdf import exporter_pdf

    placer_appareil(session, scene["page"], scene["g1"], rail=scene["rail"])
    lecteur = pypdf.PdfReader(io.BytesIO(exporter_pdf(session, scene["projet"], signets="plat")))
    assert len(lecteur.pages) == 1 and [o.title for o in lecteur.outline] == ["=A1+S01/31 Implantation"]
    texte = lecteur.pages[0].extract_text()
    assert "-G1" in texte and "R1" in texte and "1:5" in texte


def test_instantane_garde_l_implantation(scene, session):
    from tableau.db.instantane import comparer, instantane

    avant = instantane(session, scene["projet"])
    page = avant["pages"]["=A1+S01/31"]
    assert page["echelle"] == 5 and page["objets_implantation"] == [
        "G1/goulotte@20,0/400x40/acme:GT-40x60", "P1/plaque@0,0/500x600", "R1/rail@20,100/300x35/acme:TS35-7.5"]
    placer_appareil(session, scene["page"], scene["k1"], rail=scene["rail"])
    apres = instantane(session, scene["projet"])
    assert apres["pages"]["=A1+S01/31"]["implantation"] == ["=A1+S01-K1@20,72.5/6.2x90/R1"]
    assert [m["objet"] for m in comparer(avant, apres)["modifies"]] == ["page =A1+S01/31"]


# --- rotation et accessoires de rail -------------------------------------------------------------------


def test_rotation_d_un_appareil_place(scene, session):
    """Comme un symbole placé : 0, 90, 180, 270 ; à 90 et 270, les dimensions de l'article sont échangées."""
    page, r = scene["page"], scene["rail"]
    # Posé tourné : -G1 (40 × 125) devient 125 × 40, centré sur le rail (axe 117,5).
    (g1,) = placer_appareil(session, page, scene["g1"], rail=r, rotation=90)
    assert (g1.rotation, g1.largeur, g1.hauteur, g1.x, g1.y) == (90, 125, 40, 20, 97.5)
    assert occupation(r) == 125  # l'encombrement posé occupe le rail
    # Tourner un appareil déjà placé sur un rail : position le long du rail gardée, recentré en travers.
    tourner(session, g1, 180)
    assert (g1.rotation, g1.largeur, g1.hauteur, g1.x, g1.y) == (180, 40, 125, 20, 55)
    tourner(session, g1, 270)
    assert (g1.rotation, g1.largeur, g1.hauteur, g1.x, g1.y) == (270, 125, 40, 20, 97.5)
    tourner(session, g1, 0)
    assert (g1.rotation, g1.largeur, g1.hauteur, g1.rail) == (0, 40, 125, r)
    # Un appareil libre tourne sur place (centre gardé).
    k1 = placer_fonction(session, page, _principale(scene["k1"]), 300, 400)  # 6,2 × 90
    tourner(session, k1, 90)
    assert (k1.largeur, k1.hauteur, k1.x, k1.y, k1.rail) == (90, 6.2, 258.1, 441.9, None)
    assert [lire_rotation(x) for x in ("90", 180, -90, 360)] == [90, 180, 270, 0]
    for mauvaise in (45, "nord"):
        with pytest.raises(ErreurDepot, match="rotation"):
            tourner(session, k1, mauvaise)
    # Le contrôle des dimensions compare l'encombrement tourné de l'article.
    assert not [c for c in controler_implantation(session, scene["projet"]) if c.regle == "implantation.dimensions"]
    k1.largeur = 95
    assert [c.message for c in controler_implantation(session, scene["projet"]) if c.regle == "implantation.dimensions"] == [
        "-K1 : placé en 95 × 6.2 mm, article en 90 × 6.2 mm (Mettre à jour les dimensions)"]
    # Tourné à 90, un appareil peut dépasser du rail : le contrôle le voit.
    deplacer(session, k1, 250, 110)
    assert (k1.rail, k1.y) == (r, 114.4)
    regles = _regles(controler_implantation(session, scene["projet"]))
    assert ("implantation.rail_plein", "=A1+S01/31", "-K1 dépasse du rail R1") in regles


def test_orienter_un_rail_une_goulotte(scene, session):
    """R sur un rail, une goulotte, un chemin (comme « Drehen » de Pro Panel) : horizontal ↔ vertical autour du début ;
    un rail emmène ses appareils et ses accessoires (position le long gardée, quart de tour) ; l'aller-retour rend
    la pose d'origine ; une plaque ne se tourne pas."""
    page, r, g = scene["page"], scene["rail"], scene["goulotte"]
    (g1,) = placer_appareil(session, page, scene["g1"], 60, None, rail=r)  # 40 × 125, à 40 mm du début du rail
    b1 = ajouter_accessoire(session, r, "butee", 200, article="acme:STOP-35")
    avant = [(q.x, q.y, q.largeur, q.hauteur) for q in (g1, b1)]
    orienter(session, r, True)
    assert (r.x, r.y, r.largeur, r.hauteur, r.horizontal, r.longueur) == (20, 100, 35, 300, False, 300)
    # -G1 tourne d'un quart de tour, reste centré sur l'axe du rail (x = 37,5), toujours à 40 mm de son début.
    assert (g1.rotation, g1.largeur, g1.hauteur, g1.y, g1.x + g1.largeur / 2, g1.rail) == (90, 125, 40, 140, 37.5, r)
    assert (b1.y, b1.x + b1.largeur / 2, b1.rail) == (100 + 180, 37.5, r)
    assert occupation(r) == 40 + b1.hauteur
    orienter(session, r, True)  # déjà vertical : rien ne bouge
    assert (r.largeur, g1.rotation) == (35, 90)
    orienter(session, r, False)
    assert (r.largeur, r.hauteur, g1.rotation) == (300, 35, 0)
    assert [(q.x, q.y, q.largeur, q.hauteur) for q in (g1, b1)] == avant
    orienter(session, g, True)
    assert (g.x, g.y, g.largeur, g.hauteur) == (20, 0, 40, 400)
    with pytest.raises(ErreurDepot, match="P1 ne se tourne pas"):
        orienter(session, scene["plaque"], True)


def test_accessoires_de_rail(scene, session):
    """Butée d'extrémité, plaque d'extrémité et séparateur : posés sur un rail, ils l'occupent et se comptent."""
    p, page, r = scene["projet"], scene["page"], scene["rail"]
    b1 = ajouter_accessoire(session, r, "butee", 20, article="acme:STOP-35")
    assert (b1.designation, b1.type, b1.x, b1.y, b1.largeur, b1.hauteur, b1.rail) == ("B1", "butee", 20, 100, 10, 35, r)
    bornes = placer_appareil(session, page, scene["x1"], rail=r)        # à la suite de la butée
    assert [q.x for q in bornes] == [30, 35.2, 40.4]
    e1 = ajouter_accessoire(session, r, "plaque_extremite", article="acme:EP-2.5")  # après la dernière borne
    b2 = ajouter_accessoire(session, r, "butee", article="acme:STOP-35")
    assert (e1.designation, e1.x, e1.largeur, e1.hauteur) == ("E1", 45.6, 2.5, 60)
    assert (b2.designation, b2.x, b2.largeur) == ("B2", 48.1, 10)
    assert occupation(r) == 38.1  # 3 bornes (15,6) + 2 butées (20) + 1 plaque (2,5)
    # Sans article ni largeur : épaisseur par défaut, largeur de profil du rail en travers.
    s1 = ajouter_accessoire(session, r, "separateur", 200)
    assert (s1.designation, s1.largeur, s1.hauteur, s1.y) == ("S1", 2, 35, 100)
    assert ajouter_accessoire(session, r, "butee", 250, largeur=12).largeur == 12
    with pytest.raises(ErreurDepot, match="accessoire de rail"):
        ajouter_accessoire(session, r, "cache", 0)
    with pytest.raises(ErreurDepot, match="n'est pas un rail"):
        ajouter_accessoire(session, scene["goulotte"], "butee", 0)
    with pytest.raises(ErreurDepot, match="déjà présent"):
        ajouter_accessoire(session, r, "butee", 280, designation="B1")
    # Déplacer : l'accessoire glisse le long de son rail ; le rail emmène ses accessoires.
    deplacer(session, s1, 150, 400)
    assert (s1.x, s1.y) == (150, 100)
    deplacer(session, r, 30, 110)
    assert (b1.x, b1.y, s1.x, bornes[0].x) == (30, 110, 160, 40)
    # Un rail vertical centre ses accessoires en travers et les empile le long.
    v = ajouter_objet(session, page, "rail", 400, 100, longueur=200, vertical=True)
    bv = ajouter_accessoire(session, v, "butee", 120, article="acme:STOP-35")
    assert (bv.x, bv.y, bv.largeur, bv.hauteur) == (400, 120, 35, 10)
    assert occupation(v) == 10
    # Navigateur et collection de rapport.
    x = lire_page(session, page)
    rail = next(o for o in x["objets"] if o["designation"] == "R1")
    assert (rail["appareils"], rail["accessoires"], rail["occupe"]) == (3, 5, 52.1)
    assert [(a["designation"], a["nom"], a["rail"], a["epaisseur"]) for a in x["accessoires"]][:2] == [
        ("B1", "butée d'extrémité", "R1", 10), ("B2", "butée d'extrémité", "R1", 10)]
    from tableau.exports.contexte import contexte_schema

    objets = contexte_schema(session, p)["objets_implantation"]
    assert [o["designation"] for o in objets if o["rail"]] == ["B1", "B2", "B3", "B4", "E1", "S1"]
    assert [o["longueur"] for o in objets if o["rail"]] == [None] * 6  # hors de la liste « rails et goulottes »
    # Nomenclature : à la pièce, par leur article.
    lignes = {l.repere: (l.article, l.quantite, l.unite) for l in calculer(session, p).lignes}
    assert lignes["=A1+S01 B1"] == ("acme:STOP-35", 1, None) and lignes["=A1+S01 E1"] == ("acme:EP-2.5", 1, None)
    groupe = next(l for l in calculer(session, p, regrouper=True).lignes if l.article == "acme:STOP-35")
    assert (groupe.quantite, groupe.reperes) == (3, ["=A1+S01 B1", "=A1+S01 B2", "=A1+S01 B4"])


def test_controles_et_suppression_des_accessoires(scene, session):
    p, page, r = scene["projet"], scene["page"], scene["rail"]
    placer_appareil(session, page, scene["x1"], rail=r)                     # 3 bornes de 5,2 mm, de 20 à 35,6
    redimensionner(session, r, longueur=40)                                 # rail de 20 à 60
    ajouter_accessoire(session, r, "butee", 20, article="acme:STOP-35")       # 20 → 30 : sur les bornes
    b2 = ajouter_accessoire(session, r, "butee", 35, article="acme:STOP-35")
    ajouter_accessoire(session, r, "butee", 55, article="acme:STOP-35")       # 55 → 65 : dépasse du rail
    hors = ajouter_objet(session, page, "rail", 520, 300, longueur=100)     # hors de la plaque (500 × 600)
    ajouter_accessoire(session, hors, "butee", 520)
    regles = _regles(controler_implantation(session, p))
    assert ("implantation.rail_plein", "=A1+S01/31", "butée d'extrémité B3 dépasse du rail R1") in regles
    assert ("implantation.rail_plein", "=A1+S01/31", "rail R1 plein : 45.6 mm occupés pour 40 mm de rail") in regles
    assert ("implantation.chevauchement", "=A1+S01/31", "-X1:1 et butée d'extrémité B1 se chevauchent") in regles
    assert ("implantation.hors_plaque", "=A1+S01/31", "butée d'extrémité B4 hors de la plaque de montage") in regles
    # Retirer un accessoire ; retirer le rail emporte les siens (ils n'existent que sur un rail).
    supprimer(session, b2)
    assert [a.designation for a in r.accessoires] == ["B1", "B3"]
    supprimer(session, r)
    session.expire(page)
    assert [a.designation for a in page.accessoires_implantation] == ["B4"]


def test_instantane_rotation_et_accessoires(scene, session):
    from tableau.db.instantane import comparer, instantane

    page, r = scene["page"], scene["rail"]
    (g1,) = placer_appareil(session, page, scene["g1"], rail=r)
    avant = instantane(session, scene["projet"])
    assert avant["pages"]["=A1+S01/31"]["implantation"] == ["=A1+S01-G1@20,55/40x125/R1"]
    assert "accessoires_implantation" not in avant["pages"]["=A1+S01/31"]
    tourner(session, g1, 90)
    ajouter_accessoire(session, r, "butee", 250, article="acme:STOP-35")
    apres = instantane(session, scene["projet"])
    assert apres["pages"]["=A1+S01/31"]["implantation"] == ["=A1+S01-G1@20,97.5/125x40/90°/R1"]
    assert apres["pages"]["=A1+S01/31"]["accessoires_implantation"] == ["B1/butee@250,100/10x35/R1/acme:STOP-35"]
    assert [m["objet"] for m in comparer(avant, apres)["modifies"]] == ["page =A1+S01/31"]


def test_rendu_de_la_rotation_et_des_accessoires(scene, session):
    from tableau.schemas.rendu import rendre_page

    p, page, r = scene["projet"], scene["page"], scene["rail"]
    (g1,) = placer_appareil(session, page, scene["g1"], rail=r, rotation=90)
    b1 = ajouter_accessoire(session, r, "butee", 250, article="acme:STOP-35")
    svg = rendre_page(page, calculer_schema(session, p), editeur=True)
    assert 'data-type="implantation"' in svg and 'data-rotation="90"' in svg
    assert 'class="haut-appareil"' in svg  # côté qui était le haut de l'article
    assert f'data-type="accessoire_implantation" data-id="{b1.id}"' in svg
    assert 'data-objet="butee"' in svg and 'data-designation="B1"' in svg and f'data-rail="{r.id}"' in svg
    assert 'class="accessoire"' in svg and ">-G1<" in svg
    tourner(session, g1, 0)
    assert 'class="haut-appareil"' not in rendre_page(page, calculer_schema(session, p))


# --- API et ligne de commande -------------------------------------------------------------------------


def test_api_de_l_implantation(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        s.commit()
        projet, page, g1, k1, x1, rail = (str(sc[k].id) for k in ("projet", "page", "g1", "k1", "x1", "rail"))
    lecture = TestClient(creer_app(url))
    assert lecture.post(f"/pages/{page}/implantation", json={"appareil": g1}).status_code == 403
    assert lecture.get(f"/pages/{page}/implantation").json()["texte_echelle"] == "1:5"
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    assert c.patch(f"/pages/{page}/implantation", json={"echelle": "1:10", "cotes": True}).json() == {"id": page, "echelle": "1:10",
                                                                                                    "cotes": True, "vue": "face"}
    ids = c.post(f"/pages/{page}/implantation", json={"appareil": g1, "rail": "R1", "rotation": 90}).json()["ids"]
    assert len(ids) == 1
    # Rotation : dimensions échangées, puis remise à plat par PATCH.
    assert c.get(f"/pages/{page}/implantation").json()["appareils"][1]["fonctions"][0]["placements"][0]["rotation"] == 90
    assert c.patch(f"/placements_implantation/{ids[0]}", json={"rotation": 0}).status_code == 200
    place = c.get(f"/pages/{page}/implantation").json()["appareils"][1]["fonctions"][0]["placements"][0]
    assert (place["rotation"], place["largeur"], place["hauteur"]) == (0, 40, 125)
    assert len(c.post(f"/pages/{page}/implantation", json={"appareil": x1, "rail": rail}).json()["ids"]) == 3
    k = c.post(f"/pages/{page}/implantation", json={"appareil": k1, "x": 200, "y": 70}).json()["ids"][0]
    assert c.post(f"/pages/{page}/implantation", json={"x": 0, "y": 0}).status_code == 422
    # Déplacer, redimensionner, supprimer (routes communes des objets de page).
    assert c.patch(f"/placements_implantation/{k}", json={"x": 400, "y": 400}).status_code == 200
    r = c.post(f"/pages/{page}/objets_implantation", json={"type": "goulotte", "x": 0, "y": 200, "longueur": 300,
                                                          "vertical": True, "article": "acme:GT-40x60"}).json()
    assert r["designation"] == "G2"
    assert c.patch(f"/objets_implantation/{r['id']}", json={"longueur": 350}).status_code == 200
    # Changer l'article d'un objet posé (vide : aucun) ; un article inconnu est refusé.
    assert c.patch(f"/objets_implantation/{r['id']}", json={"article": ""}).status_code == 200
    g2 = next(o for o in c.get(f"/pages/{page}/implantation").json()["objets"] if o["designation"] == "G2")
    assert (g2["article"], g2["longueur"]) == (None, 350)
    assert c.patch(f"/objets_implantation/{r['id']}", json={"article": "acme:GT-40x60"}).status_code == 200
    g2 = next(o for o in c.get(f"/pages/{page}/implantation").json()["objets"] if o["designation"] == "G2")
    assert g2["article"] == "acme:GT-40x60"
    assert c.patch(f"/objets_implantation/{r['id']}", json={"article": "acme:RIEN"}).status_code == 422
    assert 'data-article="acme:GT-40x60"' in c.get(f"/pages/{page}.svg", params={"editeur": True}).text
    # R de l'éditeur : horizontal ↔ vertical (une plaque refuse, message dit).
    assert c.patch(f"/objets_implantation/{r['id']}", json={"vertical": False}).status_code == 200
    g2 = next(o for o in c.get(f"/pages/{page}/implantation").json()["objets"] if o["designation"] == "G2")
    assert (g2["largeur"], g2["hauteur"]) == (350, 40)
    assert c.patch(f"/objets_implantation/{r['id']}", json={"vertical": True}).status_code == 200
    p1 = next(o for o in c.get(f"/pages/{page}/implantation").json()["objets"] if o["designation"] == "P1")
    refus = c.patch(f"/objets_implantation/{p1['id']}", json={"vertical": True})
    assert refus.status_code == 422 and "ne se tourne pas" in refus.text
    assert c.post(f"/pages/{page}/objets_implantation", json={"type": "rail", "x": 0, "y": 0}).status_code == 422
    # Accessoires de rail : posés sur un rail, déplacés le long, supprimés.
    acc = c.post(f"/objets_implantation/{rail}/accessoires", json={"type": "butee", "position": 250,
                                                                   "article": "acme:STOP-35"}).json()
    assert acc["designation"] == "B1"
    assert c.post(f"/objets_implantation/{rail}/accessoires", json={"type": "cache"}).status_code == 422
    assert c.patch(f"/accessoires_implantation/{acc['id']}", json={"x": 280, "y": 0}).status_code == 200
    accessoires = c.get(f"/pages/{page}/implantation").json()["accessoires"]
    assert [(a["designation"], a["x"], a["rail"], a["epaisseur"]) for a in accessoires] == [("B1", 280, "R1", 10)]
    nav = c.get(f"/pages/{page}/implantation").json()
    assert next(o for o in nav["objets"] if o["designation"] == "G2")["longueur"] == 350
    assert next(f for a in nav["appareils"] if a["id"] == k1 for f in a["fonctions"])["placements"][0]["x"] == 400
    schema = c.get(f"/projets/{projet}/schema").json()
    assert next(p for p in schema["pages"] if p["id"] == page)["echelle"] == "1:10"
    g = next(a for a in schema["appareils"] if a["id"] == g1)
    assert [x["type"] for f in g["fonctions"] for x in f["placements"]] == ["implantation"]
    assert {"gravite": "info", "regle": "implantation.non_place", "message": "non placé en implantation",
            "objet": "=A1+S01-F1"} in [{k: c[k] for k in ("gravite", "regle", "message", "objet")} for c in schema["constats"]]
    svg = c.get(f"/pages/{page}.svg", params={"editeur": True}).text
    assert 'data-type="implantation"' in svg and 'scale(0.1)' in svg
    assert c.delete(f"/pages/{page}").status_code == 422  # page non vide
    assert c.delete(f"/placements_implantation/{k}").status_code == 200
    assert c.delete(f"/objets_implantation/{rail}").status_code == 200
    nav = c.get(f"/pages/{page}/implantation").json()
    assert [o["designation"] for o in nav["objets"]] == ["G1", "G2", "P1"] and nav["accessoires"] == []
    p2 = c.post(f"/projets/{projet}/pages", json={"numero": "40", "structure": S01, "type": "implantation", "echelle": "1:10"}).json()
    assert c.get(f"/pages/{p2['id']}/implantation").json()["echelle"] == 10


def test_cli_de_l_implantation(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", S01, "--identifiant=-K1", "--article", "volta:RL-24-1W"]) == 0
    assert main([*db, "bornier", "bornes", "demo", "P1", "--structure", S01, "--", "-X1", "acme:TB-2.5-GR", "2"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "31", "--structure", S01, "--type", "implantation", "--echelle", "1:5"]) == 0
    capsys.readouterr()
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "plaque", "0", "0", "--article", "acme:MP-600x800"]) == 0
    assert "plaque de montage P1 posé(e) en (0, 0) : 530 × 730 mm (acme:MP-600x800)" in capsys.readouterr().out
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "rail", "20", "100", "--longueur", "400"]) == 0
    assert "rail R1 posé(e) en (20, 100) : 400 × 35 mm" in capsys.readouterr().out
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "rail", "20", "100"]) == 1
    assert main([*db, "implantation", "placer", "demo", "P1", "31", "--rail", "R1", "--", "-K1"]) == 0
    assert "=A1+S01-K1 placé en (20, 72,5), 6,2 × 90 mm sur le rail R1" in capsys.readouterr().out
    assert main([*db, "implantation", "placer", "demo", "P1", "31", "--rail", "R1", "--", "-X1"]) == 0
    sortie = capsys.readouterr().out
    assert "=A1+S01-X1:1 placé en (26,2, 87,5)" in sortie and "=A1+S01-X1:2 placé en (31,4, 87,5)" in sortie
    assert main([*db, "implantation", "tourner", "demo", "P1", "31", "90", "--", "-K1"]) == 0
    assert "=A1+S01-K1 tourné de 90° : 90 × 6,2 mm en (20, 114,4)" in capsys.readouterr().out
    assert main([*db, "implantation", "tourner", "demo", "P1", "31", "0", "--", "-K1"]) == 0
    assert main([*db, "implantation", "tourner", "demo", "P1", "31", "45", "--", "-K1"]) == 1
    assert main([*db, "implantation", "accessoire", "demo", "P1", "R1", "butee", "--article", "acme:STOP-35"]) == 0
    assert "butée d'extrémité B1 posé(e) sur le rail R1 en (36,6, 100) : 10 mm (acme:STOP-35)" in capsys.readouterr().out
    assert main([*db, "implantation", "accessoire", "demo", "P1", "P1", "butee"]) == 1
    assert main([*db, "implantation", "deplacer", "demo", "P1", "31", "100", "60", "--", "-K1"]) == 0
    assert "-K1 en (100, 72,5) sur le rail R1" in capsys.readouterr().out
    assert main([*db, "implantation", "deplacer", "demo", "P1", "31", "50", "120", "--", "R1"]) == 0
    assert main([*db, "implantation", "regler", "demo", "P1", "31", "--echelle", "1:10", "--cotes"]) == 0
    assert "page 31 : échelle 1:10, cotes oui" in capsys.readouterr().out
    assert main([*db, "implantation", "montrer", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "page =A1+S01/31  échelle 1:10  lieu +S01" in sortie
    assert "R1   rail" in sortie and "400 mm horizontale" in sortie and "3 appareil(s) et 1 accessoire(s) sur 26,6 mm" in sortie
    assert "B1   butée d'extrémité 10 mm sur R1" in sortie
    assert "=A1+S01-K1" in sortie and "placé (130, 92,5) R1" in sortie
    assert main([*db, "implantation", "retirer", "demo", "P1", "31", "--", "-X1"]) == 0
    assert "-X1 retiré de la page 31 (2 objet(s))" in capsys.readouterr().out
    assert main([*db, "implantation", "montrer", "demo", "P1", "31"]) == 0
    sortie = capsys.readouterr().out
    assert "  =A1+S01-X1:1" in sortie and "non placé" in sortie and "2 sur 2 non placée(s) en implantation : 1, 2" in sortie
    assert main([*db, "nomenclature", "demo", "P1"]) == 0
    assert "acme:MP-600x800" in capsys.readouterr().out


# --- pose assistée (Pro Panel) : centrage dans l'armoire, longueur jusqu'au voisin, aligner et répartir ------------


def test_plaque_centree_dans_l_armoire(scene, session):
    """Une plaque cliquée dans une armoire s'y centre ; « Centrer dans l'armoire » recentre une plaque posée à l'œil,
    avec ce qui est dessus ; une armoire ne se centre pas, une plaque sans armoire autour non plus."""
    from tableau.db.depot_implantation import armoire_sous, centrer_dans_armoire

    page = scene["page"]
    a = ajouter_objet(session, page, "armoire", 1000, 0, largeur=600, hauteur=800)
    assert armoire_sous(page, 1300, 400) is a and armoire_sous(page, 900, 400) is None
    p = ajouter_objet(session, page, "plaque", 1100, 100, largeur=500, hauteur=700, centrer=True)
    assert (p.x, p.y) == (1050, 50)
    hors = ajouter_objet(session, page, "plaque", 2000, 0, largeur=100, hauteur=100, centrer=True)
    assert (hors.x, hors.y) == (2000, 0)  # hors d'une armoire : le point cliqué est le coin
    # posée à l'œil, recentrée : le rail posé dessus suit
    deplacer(session, p, 1052.5, 47)
    r = ajouter_objet(session, page, "rail", 1100, 200, longueur=300)
    assert centrer_dans_armoire(session, p) is a
    assert (p.x, p.y, r.x, r.y) == (1050, 50, 1097.5, 203)
    with pytest.raises(ErreurDepot, match="ne se centre pas"):
        centrer_dans_armoire(session, a)
    ajouter_objet(session, page, "armoire", 3000, 0, largeur=600, hauteur=800)
    with pytest.raises(ErreurDepot, match="aucune armoire"):
        centrer_dans_armoire(session, hors)


def test_longueur_jusqu_au_bord_ou_au_profile(scene, session):
    """Longueur proposée d'un profilé : jusqu'au bord opposé de la plaque, ou jusqu'au premier rail ou goulotte qu'il
    rencontre dans sa bande ; `longueur_auto` à la pose."""
    from tableau.db.depot_implantation import longueur_libre

    page, plaque, g, rail = scene["page"], scene["plaque"], scene["goulotte"], scene["rail"]
    # horizontal sous le rail R1 : rien devant, bord droit de la plaque (500)
    assert longueur_libre(page, 20, 200, profil=35) == (480, plaque)
    # vertical depuis le coin haut gauche (bande x 0…40) : G1 commence à sa hauteur (pas devant), R1 l'arrête
    assert longueur_libre(page, 0, 0, vertical=True, profil=40) == (100, rail)
    assert longueur_libre(page, 0, 0, vertical=True, profil=15) == (600, plaque)  # bande x 0…15 : rien
    # vertical depuis le dessous de la goulotte, à x = 200 : arrêté par le rail R1 (y = 100)
    assert longueur_libre(page, 200, g.y + g.hauteur, vertical=True, profil=40) == (100 - g.hauteur, rail)
    # horizontal à gauche d'une goulotte verticale : arrêté par elle
    v = ajouter_objet(session, page, "goulotte", 450, 200, longueur=300, vertical=True)
    assert longueur_libre(page, 0, 250, profil=40) == (450, v)
    assert longueur_libre(page, 0, 250, profil=40, sauf=v) == (500, plaque)
    assert longueur_libre(page, 900, 900, profil=40) is None  # hors de toute surface
    auto = ajouter_objet(session, page, "rail", 0, 300, vertical=False, longueur_auto=True)
    assert (auto.largeur, auto.hauteur) == (450, 35)
    with pytest.raises(ErreurDepot):
        ajouter_objet(session, page, "rail", 900, 900, longueur_auto=True)


def test_aligner_et_repartir(scene, session):
    """Trois profilés posés à l'œil (549,5 / 552,5 / 555,5) s'alignent à gauche ; centres, bords bas ; répartir laisse
    les extrêmes et égalise les écarts ; un rail emmène ses appareils."""
    from tableau.db.depot_implantation import aligner, repartir

    page = scene["page"]
    a = ajouter_objet(session, page, "rail", 549.5, 100, longueur=300)
    b = ajouter_objet(session, page, "rail", 552.5, 180, longueur=250)
    c = ajouter_objet(session, page, "goulotte", 555.5, 300, longueur=200)
    aligner(session, [a, b, c], "gauche")
    assert [o.x for o in (a, b, c)] == [549.5, 549.5, 549.5]
    aligner(session, [a, b, c], "droite")
    assert [o.x + o.largeur for o in (a, b, c)] == [849.5, 849.5, 849.5]
    aligner(session, [a, b, c], "centre")
    assert {o.x + o.largeur / 2 for o in (a, b, c)} == {699.5}
    k1 = placer_appareil(session, page, scene["k1"], 600, 180 + 17.5 - 45, b)[0]
    assert k1.rail is b
    x_k1 = k1.x
    repartir(session, [c, a, b], "vertical")  # dans l'ordre de la page : a (100), b, c (300) restent aux bouts
    assert (a.y, c.y) == (100, 300)
    assert b.y == round(100 + 35 + (300 + c.hauteur - 100 - 35 - 35 - c.hauteur) / 2, 1)
    assert k1.rail is b and k1.x == x_k1 and k1.y == round(b.y + 17.5 - 45, 1)
    aligner(session, [a, b], "haut")
    assert a.y == b.y == 100
    with pytest.raises(ErreurDepot, match="au moins 3"):
        repartir(session, [a, b], "horizontal")
    with pytest.raises(ErreurDepot, match="au moins 2"):
        aligner(session, [a], "gauche")
    with pytest.raises(ErreurDepot, match="alignement attendu"):
        aligner(session, [a, b], "travers")


def _rects(page):
    return [{"id": str(o.id), "type": o.type, "x": o.x, "y": o.y, "l": o.largeur, "h": o.hauteur, "designation": o.designation}
            for o in page.objets_implantation]


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
def test_meme_pose_assistee_dans_l_editeur(scene, session):
    """L'aperçu de l'éditeur (aimant_implantation.js) propose la même longueur et le même centrage que le serveur ;
    l'aimant accroche au bord voisin dans son rayon (repère pointillé), pas au-delà ; cotes d'écart."""
    from tableau.db.depot_implantation import longueur_libre, position_centree

    page = scene["page"]
    a = ajouter_objet(session, page, "armoire", -50, -50, largeur=600, hauteur=700)
    ajouter_objet(session, page, "goulotte", 450, 200, longueur=300, vertical=True)
    essais = [(20, 200, False, 35), (0, 0, True, 40), (0, 0, True, 15), (200, 60, True, 40), (0, 250, False, 40),
              (-40, 620, False, 40), (900, 900, False, 40)]
    script = (f"import * as m from {json.dumps(JS_AIMANT.as_uri())};\n"
              f"const r = {json.dumps(_rects(page))}, e = {json.dumps(essais)};\n"
              "const l = e.map(([x, y, v, p]) => { const z = m.longueurLibre(r, x, y, v, p); return z && [z.longueur, z.butee.designation]; });\n"
              "const a = r.find((o) => o.type === 'armoire');\n"
              "const s = m.aimanter({ x: 552.5, y: 300, l: 100, h: 35 }, r, 4);\n"
              "const loin = m.aimanter({ x: 556, y: 300, l: 100, h: 35 }, r, 4);\n"
              "const c = m.ecarts({ x: 20, y: 300, l: 100, h: 35 }, r);\n"
              "console.log(JSON.stringify({ l, centre: m.positionCentree(a, 500, 600), s, loin, c }));\n")
    sortie = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True,
                                       check=True).stdout)
    attendu = [[r[0], r[1].designation] if (r := longueur_libre(page, x, y, v, p)) else None for x, y, v, p in essais]
    assert sortie["l"] == attendu
    assert sortie["centre"] == list(position_centree(a, 500, 600)) == [0, 0]
    # bord droit de l'armoire (550) à 2,5 mm : accroché, repère vertical en x = 550 ; à 6 mm : libre
    assert sortie["s"]["x"] == 550 and sortie["s"]["accroche"]["x"] and sortie["s"]["guides"][0]["axe"] == "x"
    assert sortie["s"]["guides"][0]["v"] == 550
    assert not sortie["loin"]["accroche"]["x"] and sortie["loin"]["x"] == 556
    # cotes : 20 mm au bord gauche de la plaque, 165 mm sous le rail R1 (100 + 35)
    assert {(c["axe"], c["v"]) for c in sortie["c"]} == {("x", 20), ("y", 165)}


def test_api_pose_assistee(fabrique, url_base):
    """API : plaque centrée à la pose et après (`/centrer`), longueur proposée (`longueur_libre`, `longueur: "auto"`),
    aligner et répartir en une seule opération annulable."""
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        s.commit()
        projet, page = str(sc["projet"].id), str(sc["page"].id)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})
    assert c.post(f"/pages/{page}/objets_implantation", json={"type": "armoire", "x": 1000, "y": 0, "largeur": 600,
                                                              "hauteur": 800}).status_code == 200
    p = c.post(f"/pages/{page}/objets_implantation", json={"type": "plaque", "x": 1100, "y": 400, "largeur": 500, "hauteur": 700,
                                                           "centrer": True}).json()

    def objet_(designation):
        return next(o for o in c.get(f"/pages/{page}/implantation").json()["objets"] if o["designation"] == designation)

    assert (objet_(p["designation"])["x"], objet_(p["designation"])["y"]) == (1050, 50)
    assert c.patch(f"/objets_implantation/{p['id']}", json={"x": 1052.5, "y": 47}).status_code == 200
    r = c.post(f"/objets_implantation/{p['id']}/centrer")
    assert r.status_code == 200 and r.json() | {"id": None} == {"id": None, "x": 1050, "y": 50, "armoire": "A1"}
    assert c.post(f"/objets_implantation/{objet_('A1')['id']}/centrer").status_code == 422
    assert c.get(f"/pages/{page}/implantation/longueur_libre", params={"x": 20, "y": 200, "profil": 35}).json() == {
        "longueur": 480, "butee": "P1"}
    assert c.get(f"/pages/{page}/implantation/longueur_libre", params={"x": 5000, "y": 0}).json()["longueur"] is None
    g = c.post(f"/pages/{page}/objets_implantation", json={"type": "goulotte", "x": 1050, "y": 50, "longueur": "auto"}).json()
    assert objet_(g["designation"])["longueur"] == 500
    ids = [c.post(f"/pages/{page}/objets_implantation", json={"type": "rail", "x": x, "y": y, "longueur": 300}).json()["id"]
           for x, y in ((1149.5, 200), (1152.5, 260), (1155.5, 400))]
    objets = [{"type": "objet_implantation", "id": i} for i in ids]
    c.headers.update({"X-Tableau-Annulable": "aligner"})
    assert c.post(f"/pages/{page}/implantation/aligner", json={"objets": objets, "mode": "gauche"}).status_code == 200
    rails = c.get(f"/pages/{page}/implantation").json()["objets"]
    assert [o["x"] for o in rails if o["id"] in ids] == [1149.5] * 3
    assert c.get(f"/projets/{projet}/historique").json()["annuler"]["libelle"]["cle"] == "aligner"
    assert c.post(f"/projets/{projet}/annuler").status_code == 200  # une seule opération : les trois reviennent
    rails = c.get(f"/pages/{page}/implantation").json()["objets"]
    assert sorted(o["x"] for o in rails if o["id"] in ids) == [1149.5, 1152.5, 1155.5]
    assert c.post(f"/pages/{page}/implantation/aligner", json={"objets": objets, "repartir": "vertical"}).status_code == 200
    assert sorted(o["y"] for o in c.get(f"/pages/{page}/implantation").json()["objets"] if o["id"] in ids) == [200, 300, 400]
    assert c.post(f"/pages/{page}/implantation/aligner", json={"objets": objets[:1], "mode": "gauche"}).status_code == 422
    assert c.post(f"/pages/{page}/implantation/aligner",
                  json={"objets": [{"type": "page", "id": page}], "mode": "gauche"}).status_code == 422
