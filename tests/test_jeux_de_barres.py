"""Jeux de barres et liaisons par barre de phase, comme EPLAN Pro Panel (E-16-174, E-16-162, E-06-009, E-06-047,
E-13-050, E-16-189) : jeu de barres posé en implantation (pôles, entraxe, supports, articles), appareils posés sur les
barres par un adaptateur, nomenclature, pertes des barres dans le bilan thermique, barre de phase convertie depuis les
connexions du schéma (hors routage, hors numérotation, hors étiquettes), contrôles (SQLite et PostgreSQL)."""

from __future__ import annotations

import pytest

from tableau.db import depot_barres as db
from tableau.db.depot import ErreurDepot
from tableau.db.depot_implantation import ajouter_objet, changer_article, deplacer, lire_page, orienter, placer_appareil, redimensionner
from tableau.db.depot_projets import ajouter_appareil
from tableau.db.depot_schemas import ajouter_liaison, calculer_schema, controler_schema, creer_page, placer
from tableau.db.nomenclature import calculer

from .test_schemas import _fonction, projet_demo

S01 = "=A1+S01"
DOC = "=A1+S01&EFS"
F11, F21, F31, G1P = (f"=A1+S01-{x}" for x in ("F1:1", "F2:1", "F3:1", "G1:+"))


def _appareil(projet, identifiant):
    return next(a for a in projet.appareils if a.identifiant == identifiant)


def _scene(session):
    """Projet de démonstration plus trois disjoncteurs -F1 à -F3 (1P) alimentés par le + de -G1 : un T, un T et un angle
    les réunissent en haut (connexions -G1:+ → -F1:1 → -F2:1 → -F3:1). Face 31 : plaque P1 et jeu de barres JB1 de 600 mm."""
    p = projet_demo(session)
    for n in (1, 2, 3):
        ajouter_appareil(session, p, identifiant=f"-F{n}", structure=S01, article="volta:MCB-C10-1P")
    page = creer_page(session, p, "21", "Alimentation", DOC)
    placer(session, page, _fonction(p, "-G1", "sortie"), 30, 40)            # + (35, 55) bas
    ajouter_liaison(session, page, "t", 35, 65, rotation=270)               # bas, haut, droite
    ajouter_liaison(session, page, "t", 55, 65, rotation=0)                 # gauche, droite, bas
    ajouter_liaison(session, page, "angle", 75, 65, rotation=90)            # bas, gauche
    for n, x in ((1, 35), (2, 55), (3, 75)):
        placer(session, page, _fonction(p, f"-F{n}", "pole-1"), x, 80)      # 1 (x, 80) haut, 2 (x, 100) bas
    face = creer_page(session, p, "31", "Implantation", S01, type_="implantation", echelle="1:5")
    plaque = ajouter_objet(session, face, "plaque", 0, 0, largeur=700, hauteur=800)
    jb = ajouter_objet(session, face, "jeu_barres", 50, 100, longueur=600)
    session.flush()
    return {"projet": p, "page": page, "face": face, "plaque": plaque, "jb": jb}


@pytest.fixture
def scene(session):
    return _scene(session)


def _regles(constats, *prefixes):
    return sorted((c.regle, c.objet) for c in constats if c.regle.startswith(prefixes))


def _connexions(session, projet):
    return {(c.a.designation, c.b.designation): (c.type, c.barre) for c in calculer_schema(session, projet).resultat.connexions}


# --- jeu de barres ---------------------------------------------------------------------------------------------------


def test_jeu_de_barres_pose_et_regle(scene, session):
    jb, face = scene["jb"], scene["face"]
    # Sans réglage : tripolaire, entraxe 60 mm, barres 30 × 10 → enveloppe 600 × 150 ; un support tous les 500 mm.
    assert (jb.designation, jb.type, jb.largeur, jb.hauteur, jb.horizontal, jb.longueur) == ("JB1", "jeu_barres", 600, 150, True, 600)
    d = db.decrire_jeu_barres(jb)
    assert (d["poles"], d["entraxe"], d["barre_hauteur"], d["barre_epaisseur"], d["supports"], d["supports_auto"]) == (3, 60, 30, 10, 3, True)
    assert d["section_barre"] == 300 and d["longueur_barres_m"] == 1.8 and d["pertes"] is None
    assert db.rectangles_barres(jb) == [(50, 100, 600, 30), (50, 160, 600, 30), (50, 220, 600, 30)]
    assert [r[0] for r in db.rectangles_supports(jb)] == [50, 340, 630] and db.supports_auto(1200) == 4
    # Quatre pôles à 40 mm : l'enveloppe suit, l'axe du jeu de barres ne bouge pas.
    axe = jb.y + jb.hauteur / 2
    db.regler_jeu_barres(session, jb, poles=4, entraxe="40", supports=5)
    assert (jb.hauteur, jb.y + jb.hauteur / 2, db.supports(jb)) == (150, axe, 5)
    db.regler_jeu_barres(session, jb, poles=3, entraxe="", supports="")
    assert (jb.hauteur, jb.proprietes, db.supports(jb)) == (150, {"poles": 3}, 3)
    # Longueur variable, comme un rail ; l'article de la barre donne sa hauteur et son épaisseur.
    redimensionner(session, jb, longueur=1000)
    assert (jb.largeur, db.supports(jb)) == (1000, 3)
    redimensionner(session, jb, longueur=600)
    changer_article(session, jb, "acme:CU-30x10")
    assert (jb.article.cle, jb.hauteur, jb.proprietes["barre_hauteur"], jb.proprietes["barre_epaisseur"]) == ("acme:CU-30x10", 150, 30, 10)
    db.regler_jeu_barres(session, jb, article_support="acme:SV-TR-60-3P", courant="400")
    assert db.article_support(session, jb).cle == "acme:SV-TR-60-3P"
    # Vertical : l'enveloppe pivote autour de son début.
    orienter(session, jb, True)
    assert (jb.largeur, jb.hauteur, jb.horizontal) == (150, 600, False)
    assert db.rectangles_barres(jb)[1] == (110, 100, 30, 600)
    orienter(session, jb, False)
    # Lecture de la page : les réglages suivent l'objet.
    o = next(x for x in lire_page(session, face)["objets"] if x["designation"] == "JB1")
    assert (o["type"], o["longueur"], o["poles"], o["supports"], o["article_support"], o["courant"]) == (
        "jeu_barres", 600, 3, 3, "acme:SV-TR-60-3P", 400)
    # Refus.
    with pytest.raises(ErreurDepot, match="poles de 1 à 5"):
        db.regler_jeu_barres(session, jb, poles=6)
    with pytest.raises(ErreurDepot, match="entraxe .* plus petit"):
        db.regler_jeu_barres(session, jb, entraxe=20)
    with pytest.raises(ErreurDepot, match="réglage couleur inconnu"):
        db.regler_jeu_barres(session, jb, couleur="rouge")
    with pytest.raises(ErreurDepot, match="n'est pas un jeu de barres"):
        db.regler_jeu_barres(session, scene["plaque"], poles=3)
    porte = creer_page(session, scene["projet"], "32", "Porte", S01, type_="implantation", vue="porte")
    with pytest.raises(ErreurDepot, match="vue de face"):
        ajouter_objet(session, porte, "jeu_barres", 0, 0, longueur=300)


def test_appareils_sur_les_barres_et_nomenclature(scene, session):
    p, face, jb = scene["projet"], scene["face"], scene["jb"]
    changer_article(session, jb, "acme:CU-30x10")
    db.regler_jeu_barres(session, jb, article_support="acme:SV-TR-60-3P")
    # Posé sur le jeu de barres : centré en travers des pôles, à la suite le long ; il glisse et suit les barres.
    q1, = placer_appareil(session, face, _appareil(p, "-F1"), rail=jb)
    q2, = placer_appareil(session, face, _appareil(p, "-F2"), 300, 150)  # son centre tombe sur les barres : accroché
    assert (q1.rail, q1.x, q1.y + q1.hauteur / 2) == (jb, 50, 175) and (q2.rail, q2.y) == (jb, q1.y)
    deplacer(session, jb, 60, 200)
    assert (q1.x, q1.y + q1.hauteur / 2, q2.x) == (60, 275, 310)
    db.regler_jeu_barres(session, jb, poles=4)  # l'enveloppe change : les appareils restent centrés
    assert q1.y + q1.hauteur / 2 == jb.y + jb.hauteur / 2
    db.regler_jeu_barres(session, jb, poles=3)
    # Adaptateur : sur un jeu de barres seulement ; sans lui, le contrôle le dit.
    assert _regles(controler_schema(session, p), "implantation.adaptateur", "implantation.jeu_barres") == [
        ("implantation.adaptateur", "=A1+S01/31"), ("implantation.adaptateur", "=A1+S01/31")]
    db.regler_adaptateur(session, q1, "acme:SV-AD-63")
    db.regler_adaptateur(session, q2, "acme:SV-AD-63")
    libre, = placer_appareil(session, face, _appareil(p, "-F3"), 100, 600)
    with pytest.raises(ErreurDepot, match="pas posé sur un jeu de barres"):
        db.regler_adaptateur(session, libre, "acme:SV-AD-63")
    deplacer(session, q2, 650, q2.y)  # dépasse du bout des barres (60 à 660), son centre encore dessus
    assert _regles(controler_schema(session, p), "implantation.adaptateur", "implantation.jeu_barres") == [
        ("implantation.jeu_barres", "=A1+S01/31")]
    deplacer(session, q2, 310, q2.y)
    page = lire_page(session, face)
    f1 = next(f for a in page["appareils"] if a["repere"] == "=A1+S01-F1" for f in a["fonctions"])
    assert (f1["placements"][0]["rail"], f1["placements"][0]["adaptateur"]) == ("JB1", "acme:SV-AD-63")
    assert next(x for x in page["objets"] if x["designation"] == "JB1")["appareils"] == 2
    # Nomenclature : la barre, pôles × longueur (3 × 0,6 m) ; trois supports ; un adaptateur par appareil posé.
    lignes = calculer(session, p).lignes
    barre = next(l for l in lignes if l.article == "acme:CU-30x10")
    assert (barre.quantite, barre.unite, barre.repere) == (1.8, "m", "=A1+S01 JB1")
    assert next(l for l in lignes if l.article == "acme:SV-TR-60-3P").quantite == 3
    adaptateurs = [l for l in lignes if l.article == "acme:SV-AD-63"]
    assert sorted(l.repere for l in adaptateurs) == ["=A1+S01-F1", "=A1+S01-F2"] and {l.quantite for l in adaptateurs} == {1}
    # L'appareil quitte les barres : son adaptateur n'est plus compté.
    deplacer(session, q2, 100, 650)
    assert q2.rail is None and [l.repere for l in calculer(session, p).lignes if l.article == "acme:SV-AD-63"] == ["=A1+S01-F1"]


def test_pertes_des_barres_et_bilan_thermique(scene, session):
    from tableau.db.depot_thermique import bilans

    p, jb = scene["projet"], scene["jb"]
    assert db.pertes_jeu_barres(jb) is None and bilans(session, p)[0]["sans_valeur"] == ["JB1"]
    # Sans article : R' = ρ(cuivre, 65 °C) / section (30 × 10) ; 400 A, trois phases, 0,6 m.
    db.regler_jeu_barres(session, jb, courant=400)
    pertes = db.pertes_jeu_barres(jb)
    assert (pertes["methode"], pertes["poles_charges"], pertes["longueur_m"]) == ("section", 3, 0.6)
    assert pertes["par_metre"] == round(0.0206 / 300 * 400 ** 2, 3) and pertes["puissance"] == round(0.0206 / 300 * 160000 * 0.6 * 3, 2)
    # Avec l'article : 27 W/m à 630 A, ramenés au carré du courant d'emploi ; le neutre ne compte pas.
    changer_article(session, jb, "acme:CU-30x10")
    db.regler_jeu_barres(session, jb, poles=4)
    pertes = db.pertes_jeu_barres(jb)
    attendu = round(27 * (400 / 630) ** 2 * 0.6 * 3, 2)
    assert (pertes["methode"], pertes["poles_charges"], pertes["puissance"]) == ("article", 3, attendu)
    b, = bilans(session, p)
    ligne, = [a for a in b["appareils"] if a["genre"] == "jeu_barres"]
    assert (ligne["repere"], ligne["article"], ligne["quantite"], ligne["puissance"]) == ("JB1", "acme:CU-30x10", 0.6, attendu)
    assert b["puissance"] == attendu and b["sans_valeur"] == []


# --- liaison par barre de phase -----------------------------------------------------------------------------------


def test_barre_de_phase_depuis_les_connexions(scene, session):
    p = scene["projet"]
    assert _connexions(session, p) == {(G1P, F11): ("liaison", None), (F11, F21): ("liaison", None), (F21, F31): ("liaison", None)}
    # Deux appareils au moins, reliés par le schéma.
    with pytest.raises(ErreurDepot, match="deux appareils au moins"):
        db.creer_barre_phase(session, p, [_appareil(p, "-F1")])
    with pytest.raises(ErreurDepot, match="aucune connexion du schéma"):
        db.creer_barre_phase(session, p, [_appareil(p, "-F1"), _appareil(p, "-K1")])
    b = db.creer_barre_phase(session, p, [_appareil(p, f"-F{n}") for n in (1, 2, 3)], article="volta:PK-3P-12")
    assert (b.designation, b.article.cle, len(b.points)) == ("BP1", "volta:PK-3P-12", 3)
    # Les connexions entre disjoncteurs sont portées par la barre ; l'arrivée depuis -G1 reste un fil.
    assert _connexions(session, p) == {(G1P, F11): ("liaison", None), (F11, F21): ("barre", "BP1"), (F21, F31): ("barre", "BP1")}
    x, = db.lire_barres(session, p)
    assert (x["designation"], x["appareils"], x["points"], x["poles"], x["structure"]) == (
        "BP1", ["=A1+S01-F1", "=A1+S01-F2", "=A1+S01-F3"], [F11, F21, F31], 1, "=A1+S01")
    assert [(c["de"], c["vers"]) for c in x["connexions"]] == [(F11, F21), (F21, F31)]
    # Un point ne tient qu'à une barre ; désignation unique.
    with pytest.raises(ErreurDepot, match="tient déjà à la barre de phase BP1"):
        db.creer_barre_phase(session, p, connexions=[f"{F11}|{F21}"])
    # Nomenclature : le peigne, une position ; contrôles : rien à dire.
    peigne = next(l for l in calculer(session, p).lignes if l.article == "volta:PK-3P-12")
    assert (peigne.repere, peigne.quantite) == ("=A1+S01 BP1", 1)
    assert _regles(controler_schema(session, p), "barre_phase.") == []
    # Retirer un appareil : sa connexion redevient un fil ; supprimer la barre : toutes.
    db.modifier_barre_phase(session, b, retirer=[_appareil(p, "-F3")], article="", designation="PS1")
    assert _connexions(session, p)[(F21, F31)] == ("liaison", None) and _connexions(session, p)[(F11, F21)] == ("barre", "PS1")
    assert _regles(controler_schema(session, p), "barre_phase.") == [("barre_phase.article", "PS1")]
    db.modifier_barre_phase(session, b, ajouter=[_appareil(p, "-F3")])
    assert _connexions(session, p)[(F21, F31)] == ("barre", "PS1")
    db.supprimer_barre_phase(session, b)
    assert {t for t, _ in _connexions(session, p).values()} == {"liaison"} and db.lire_barres(session, p) == []
    # Depuis des connexions choisies (navigateur des connexions).
    b = db.creer_barre_phase(session, p, connexions=[{"de": F21, "vers": F11}], designation="BP7")
    assert _connexions(session, p) == {(G1P, F11): ("liaison", None), (F11, F21): ("barre", "BP7"), (F21, F31): ("liaison", None)}
    with pytest.raises(ErreurDepot, match="introuvable parmi les fils"):
        db.creer_barre_phase(session, p, connexions=[f"{F11}|{F31}"])
    with pytest.raises(ErreurDepot, match="déjà prise"):
        db.creer_barre_phase(session, p, connexions=[f"{F21}|{F31}"], designation="BP7")


def test_barre_de_phase_hors_cablage(scene, session):
    """Une connexion portée par une barre de phase n'est ni routée, ni numérotée, ni étiquetée ; la liste des liaisons
    la garde, avec son genre."""
    from tableau.db.depot_liaisons import numeroter_liaisons
    from tableau.db.depot_routage import entrees
    from tableau.exports.contexte import contexte_schema

    p, face, jb = scene["projet"], scene["face"], scene["jb"]
    for n, x in ((1, 100), (2, 200), (3, 300)):
        placer_appareil(session, face, _appareil(p, f"-F{n}"), x, 500)
    placer_appareil(session, face, _appareil(p, "-G1"), 450, 500)
    assert sorted((f.de, f.vers) for f in entrees(session, face).fils) == [(F11, F21), (F21, F31), (G1P, F11)]
    db.creer_barre_phase(session, p, [_appareil(p, f"-F{n}") for n in (1, 2, 3)])
    assert [(f.de, f.vers) for f in entrees(session, face).fils] == [(G1P, F11)]
    numeroter_liaisons(session, p)
    numeros = {c.cle: c.numero for c in calculer_schema(session, p).resultat.connexions}
    assert numeros[(G1P, F11)] and numeros[(F11, F21)] is None and numeros[(F21, F31)] is None
    ctx = contexte_schema(session, p)
    assert [(c["de"], c["type"], c["barre"]) for c in ctx["connexions"]] == [
        (G1P, "liaison", None), (F11, "barre", "BP1"), (F21, "barre", "BP1")]
    assert sorted({e["ici"] for e in ctx["extremites"]}) == [F11, G1P]  # étiquettes de fil : le seul fil
    barre, = ctx["barres_phase"]
    assert (barre["designation"], barre["connexions"], barre["nombre_appareils"], barre["potentiels"]) == ("BP1", 2, 3, barre["potentiels"])
    jeu, = ctx["jeux_barres"]
    assert (jeu["designation"], jeu["poles"], jeu["longueur_m"], jeu["supports"]) == ("JB1", 3, 0.6, 3)
    # Les appareils disparus : la barre n'a plus de connexion, le contrôle le signale.
    from tableau.db.depot_projets import supprimer_appareil

    supprimer_appareil(session, _appareil(p, "-F2"))  # -F1:1 → -F3:1 : toujours entre deux points de la barre
    assert _connexions(session, p)[(F11, F31)] == ("barre", "BP1")
    supprimer_appareil(session, _appareil(p, "-F3"))
    assert ("barre_phase.vide", "BP1") in _regles(controler_schema(session, p), "barre_phase.")


# --- rendu, 3D, échange, macros ------------------------------------------------------------------------------------


def _pose_complete(scene, session):
    """JB1 avec ses articles, -F1 et -F2 posés dessus par un adaptateur, barre de phase BP1 sur -F1 à -F3."""
    p, face, jb = scene["projet"], scene["face"], scene["jb"]
    changer_article(session, jb, "acme:CU-30x10")
    db.regler_jeu_barres(session, jb, article_support="acme:SV-TR-60-3P", courant=400)
    q1, = placer_appareil(session, face, _appareil(p, "-F1"), rail=jb)
    q2, = placer_appareil(session, face, _appareil(p, "-F2"), rail=jb)
    db.regler_adaptateur(session, q1, "acme:SV-AD-63")
    db.regler_adaptateur(session, q2, "acme:SV-AD-63")
    db.creer_barre_phase(session, p, [_appareil(p, f"-F{n}") for n in (1, 2, 3)], article="volta:PK-3P-12")
    session.flush()
    return q1, q2


def test_rendu_2d_et_modele_3d(scene, session):
    from tableau.db.depot_3d import construire, controler_lieu
    from tableau.schemas.rendu import rendre_page

    p, face, jb = scene["projet"], scene["face"], scene["jb"]
    q1, _ = _pose_complete(scene, session)
    svg = rendre_page(face, calculer_schema(session, p), editeur=True)
    assert 'data-objet="jeu_barres"' in svg and 'data-designation="JB1"' in svg
    assert svg.count('class="barre"') == 3 and svg.count('class="support-barres"') == 3
    assert all(f">{nom}<" in svg for nom in ("L1", "L2", "L3", "JB1")) and f'data-rail="{jb.id}"' in svg
    # 3D : trois barres et trois supports ; l'appareil est posé devant les barres, rehaussé de son adaptateur.
    m = construire(session, face)
    barres = [e for e in m.elements if e.type == "barre"]
    supports = [e for e in m.elements if e.type == "support_barres"]
    assert len(barres) == 3 and len(supports) == 3 and {e.nom for e in barres} == {"JB1", "JB1 L2", "JB1 L3"}
    assert {(e.largeur, e.hauteur, e.profondeur) for e in barres} == {(600, 30, 10)}
    face_barres = barres[0].z + barres[0].profondeur
    f1 = next(e for e in m.elements if e.type == "appareil" and e.nom.endswith("-F1"))
    assert f1.z > face_barres and f1.rail == "JB1"
    assert [c for c in controler_lieu(session, face) if c.regle == "implantation.collision"] == []


def test_xml_instantane_et_copie(scene, session):
    from tableau.db.depot_pages import copier_pages
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import comparer, instantane
    from tableau.exports.xml_projet import exporter_xml

    p, face, jb = scene["projet"], scene["face"], scene["jb"]
    _pose_complete(scene, session)
    xml = exporter_xml(session, p)
    assert b'type="jeu_barres"' in xml and xml.count(b'adaptateur="acme:SV-AD-63"') == 2
    assert b'<barre-phase designation="BP1" article="volta:PK-3P-12"' in xml and exporter_xml(session, p) == xml
    importer_xml(session, xml, "COPIE")
    copie = projet_par_code(session, profil_par_code(session, "demo"), "COPIE")
    assert exporter_xml(session, copie).replace(b'code="COPIE"', b'code="P1"', 1) == xml
    avant = instantane(session, p)
    apres = instantane(session, copie)
    assert apres["pages"] == avant["pages"] and apres["appareils"] == avant["appareils"]
    assert _connexions(session, copie)[(F11, F21)] == ("barre", "BP1")
    f1 = next(a for a in avant["appareils"] if a["repere"] == "=A1+S01-F1")
    assert f1["barres_phase"] == ["BP1/1/volta:PK-3P-12"]
    assert any("JB1/jeu_barres@" in o and "poles=" not in o and "courant=400" in o for o in avant["pages"]["=A1+S01/31"]["objets_implantation"])
    # Un réglage et un adaptateur changés se voient dans la comparaison.
    db.regler_jeu_barres(session, jb, poles=4)
    ecart = comparer(avant, instantane(session, p))
    assert [m["objet"] for m in ecart["modifies"]] == ["page =A1+S01/31"]
    db.regler_jeu_barres(session, jb, poles="")
    # Copie de la page : le jeu de barres garde ses réglages et son article, renuméroté.
    r = copier_pages(session, p, [face], numero="41")
    jb2 = next(o for o in r.pages[0][1].objets_implantation if o.type == "jeu_barres")
    assert (jb2.designation, jb2.article.cle, jb2.largeur, jb2.hauteur) == ("JB2", "acme:CU-30x10", 600, 150)
    assert (jb2.proprietes["article_support"], jb2.proprietes["courant"]) == ("acme:SV-TR-60-3P", 400)


# --- API, annulation, ligne de commande ------------------------------------------------------------------------------


def test_api_et_annulation(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        s.commit()
        projet, face, jb = (str(sc[k].id) for k in ("projet", "face", "jb"))
        f1, f2, f3 = (str(_appareil(sc["projet"], f"-F{n}").id) for n in (1, 2, 3))
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})

    def objet(designation):
        return next(o for o in c.get(f"/pages/{face}/implantation").json()["objets"] if o["designation"] == designation)

    # Jeu de barres posé avec ses réglages, puis réglé.
    r = c.post(f"/pages/{face}/objets_implantation", json={"type": "jeu_barres", "x": 50, "y": 400, "longueur": 400, "poles": 4,
                                                            "entraxe": 40, "article": "acme:CU-30x10", "courant": 250})
    assert r.status_code == 200 and r.json()["designation"] == "JB2"
    assert (objet("JB2")["poles"], objet("JB2")["hauteur"], objet("JB2")["courant"], objet("JB2")["pertes"] > 0) == (4, 150, 250, True)
    assert c.patch(f"/objets_implantation/{jb}", json={"poles": 2, "article_support": "acme:SV-TR-60-3P", "supports": 4}).status_code == 200
    assert (objet("JB1")["poles"], objet("JB1")["supports"], objet("JB1")["hauteur"]) == (2, 4, 90)
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert (objet("JB1")["poles"], objet("JB1")["supports"]) == (3, 3)
    assert c.patch(f"/objets_implantation/{jb}", json={"poles": 9}).status_code == 422
    assert 'data-objet="jeu_barres"' in c.get(f"/pages/{face}.svg").text
    # Appareil posé sur les barres avec son adaptateur ; l'adaptateur se change et se retire.
    r = c.post(f"/pages/{face}/implantation", json={"appareil": f1, "rail": "JB1", "adaptateur": "acme:SV-AD-63"})
    assert r.status_code == 200
    q1, = r.json()["ids"]

    def placement():
        return next(f["placements"][0] for a in c.get(f"/pages/{face}/implantation").json()["appareils"]
                    if a["repere"] == "=A1+S01-F1" for f in a["fonctions"])

    assert (placement()["rail"], placement()["adaptateur"]) == ("JB1", "acme:SV-AD-63")
    assert c.patch(f"/placements_implantation/{q1}", json={"adaptateur": ""}).status_code == 200 and placement()["adaptateur"] is None
    assert c.patch(f"/placements_implantation/{q1}", json={"adaptateur": "acme:INCONNU"}).status_code == 422
    assert [e["type"] for e in c.get(f"/pages/{face}/3d").json()["elements"]].count("barre") == 7
    # Barre de phase : créée depuis les appareils, lue, modifiée, annulée, supprimée.
    r = c.post(f"/projets/{projet}/barres_phase", json={"appareils": [f1, "=A1+S01-F2", f3], "article": "volta:PK-3P-12"})
    assert r.status_code == 200 and (r.json()["designation"], len(r.json()["connexions"]), r.json()["poles"]) == ("BP1", 2, 1)
    barre = r.json()["id"]
    genres = {(x["de"], x["vers"]): (x["type"], x["barre"]) for x in c.get(f"/projets/{projet}/connexions").json()}
    assert genres == {(G1P, F11): ("liaison", None), (F11, F21): ("barre", "BP1"), (F21, F31): ("barre", "BP1")}
    assert c.post(f"/projets/{projet}/barres_phase", json={"appareils": [f1, f2]}).status_code == 422
    r = c.patch(f"/barres_phase/{barre}", json={"retirer": [f3], "quantite": 2, "designation": "PS1"})
    assert r.status_code == 200 and (r.json()["designation"], r.json()["quantite"], r.json()["appareils"]) == (
        "PS1", 2, ["=A1+S01-F1", "=A1+S01-F2"])
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert c.get(f"/projets/{projet}/barres_phase").json()[0]["designation"] == "BP1"
    assert c.delete(f"/barres_phase/{barre}").status_code == 200 and c.get(f"/projets/{projet}/barres_phase").json() == []
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert len(c.get(f"/projets/{projet}/barres_phase").json()[0]["connexions"]) == 2
    lecture = TestClient(creer_app(url_base))
    assert lecture.get(f"/projets/{projet}/barres_phase").status_code == 200
    assert lecture.delete(f"/barres_phase/{barre}").status_code == 403


def test_cli(fabrique, url_base, capsys):
    from tableau.cli import main
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        _scene(s)
        s.commit()
    base = ["--db", url_base, "--acteur", "DR"]
    capsys.readouterr()
    assert main([*base, "implantation", "objet", "demo", "P1", "31", "jeu_barres", "50", "400", "--longueur", "400"]) == 0
    assert "jeu de barres JB2" in capsys.readouterr().out
    assert main([*base, "implantation", "jeu-barres", "demo", "P1", "31", "JB1", "--poles", "4", "--entraxe", "40", "--courant", "400",
                 "--article-support", "acme:SV-TR-60-3P"]) == 0
    assert capsys.readouterr().out.strip() == (
        "jeu de barres JB1 : 4 pôles, entraxe 40 mm, barres 30 × 10 mm, 600 mm, 3 supports ; supports acme:SV-TR-60-3P"
        " ; 400 A : 19,78 W dissipés")
    assert main([*base, "implantation", "jeu-barres", "demo", "P1", "31", "JB1", "--poles", "7"]) == 1
    assert main([*base, "implantation", "jeu-barres", "demo", "P1", "31", "P1"]) == 1
    capsys.readouterr()
    assert main([*base, "implantation", "placer", "demo", "P1", "31", "--rail", "JB1", "--adaptateur", "acme:SV-AD-63", "--", "-F1"]) == 0
    assert "sur le jeu de barres JB1, adaptateur acme:SV-AD-63" in capsys.readouterr().out
    assert main([*base, "implantation", "adaptateur", "demo", "P1", "31", "--", "-F1"]) == 0
    assert "sans adaptateur" in capsys.readouterr().out
    assert main([*base, "implantation", "adaptateur", "demo", "P1", "31", "--", "-F1", "acme:SV-AD-63"]) == 0
    assert "adaptateur acme:SV-AD-63" in capsys.readouterr().out
    # Barres de phase.
    assert main([*base, "barre-phase", "lister", "demo", "P1"]) == 0
    assert "aucune barre de phase" in capsys.readouterr().out
    assert main([*base, "barre-phase", "creer", "demo", "P1", "--article", "volta:PK-3P-12", "--", "-F1", "-F2", "-F3"]) == 0
    assert capsys.readouterr().out.strip() == (
        "BP1 : 2 connexions portées ; =A1+S01-F1, =A1+S01-F2, =A1+S01-F3 ; article volta:PK-3P-12 × 1")
    assert main([*base, "barre-phase", "modifier", "demo", "P1", "BP1", "--retirer=-F3", "--quantite", "2"]) == 0
    assert "BP1 : 1 connexions portées ; =A1+S01-F1, =A1+S01-F2 ; article volta:PK-3P-12 × 2" in capsys.readouterr().out
    assert main([*base, "barre-phase", "creer", "demo", "P1", "--connexion", f"{F21}|{F31}", "--designation", "BP1"]) == 1
    assert main([*base, "barre-phase", "lister", "demo", "P1"]) == 0
    assert f"  {F11} — {F21}" in capsys.readouterr().out
    assert main([*base, "liaisons", "lister", "demo", "P1"]) == 0
    assert "(barre BP1)" in capsys.readouterr().out
    assert main([*base, "barre-phase", "supprimer", "demo", "P1", "BP1"]) == 0
    assert "redeviennent des fils" in capsys.readouterr().out
    assert main([*base, "--langue", "de", "barre-phase", "lister", "demo", "P1"]) == 0
    assert "keine Phasenschiene" in capsys.readouterr().out
