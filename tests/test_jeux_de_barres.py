"""Jeux de barres et liaisons par barre de phase, comme EPLAN Pro Panel (E-16-174, E-16-162, E-06-009, E-06-047,
E-13-050, E-16-189) : jeu de barres posé en implantation (pôles, entraxe, supports, articles), appareils posés sur les
barres par un adaptateur, nomenclature, pertes des barres dans le bilan thermique, barre de phase convertie depuis les
connexions du schéma (hors routage, hors numérotation, hors étiquettes), contrôles (SQLite et PostgreSQL)."""

from __future__ import annotations

import re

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
    # Posé sur le jeu de barres : un disjoncteur 1P (nb_poles 1) se centre sur L1, à la suite le long ; il glisse et
    # suit les barres.
    q1, = placer_appareil(session, face, _appareil(p, "-F1"), rail=jb)
    q2, = placer_appareil(session, face, _appareil(p, "-F2"), 300, 150)  # son centre tombe sur les barres : accroché
    assert (q1.rail, q1.x, q1.y + q1.hauteur / 2) == (jb, 50, 115) and (q2.rail, q2.y) == (jb, q1.y)
    deplacer(session, jb, 60, 200)
    assert (q1.x, q1.y + q1.hauteur / 2, q2.x) == (60, 215, 310)
    db.regler_jeu_barres(session, jb, poles=4)  # l'enveloppe change : les appareils restent sur leur pôle
    assert q1.y + q1.hauteur / 2 == jb.y + 15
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


def test_poles_pris_par_un_appareil(scene, session):
    """Comme l'adaptateur de Pro Panel posé sur les barres qu'il raccorde : l'appareil prend des pôles consécutifs du
    jeu (1P sur L1, 2P sur L2-L3, 3P sur L1-L3) et se centre en travers sur eux. Barres de JB1 : axes 115, 175, 235."""
    p, face, jb = scene["projet"], scene["face"], scene["jb"]
    ajouter_appareil(session, p, identifiant="-Q1", structure=S01, article="volta:MCB-C16-3P")
    milieu = lambda q: q.y + q.hauteur / 2  # noqa: E731
    # Lecture des pôles saisis.
    assert [db.lire_poles(v) for v in ("L1", "l2-l3", "2-3", "L1,L2,L3", "3", "N", "L3-PE", "", None, "auto")] == [
        (1,), (2, 3), (2, 3), (1, 2, 3), (3,), (4,), (3, 4, 5), None, None, None]
    assert [db.texte_poles(x) for x in ((1,), (2, 3), (1, 2, 3), (4, 5))] == ["L1", "L2-L3", "L1-L3", "N-PE"]
    for faux in ("L4", "L3-L1", "0", "6", "X"):
        with pytest.raises(ErreurDepot, match="illisible"):
            db.lire_poles(faux)
    # Par défaut : le nombre de pôles de l'appareil depuis L1 (1P sur L1), centré si inconnu (-K1) ou égal au jeu (3P).
    q1, = placer_appareil(session, face, _appareil(p, "-F1"), 60, None, rail=jb)
    k1, = placer_appareil(session, face, _appareil(p, "-K1"), 200, None, rail=jb)
    qq, = placer_appareil(session, face, _appareil(p, "-Q1"), 300, None, rail=jb)
    assert (milieu(q1), milieu(k1), milieu(qq)) == (115, 175, 175)
    assert db.decrire_poles(q1) == {"poles_barres": None, "poles_pris": "L1"}
    assert db.decrire_poles(k1) == {"poles_barres": None, "poles_pris": "L1-L3"}
    # Choisis : l'appareil se recentre sur eux ; il les garde quand il glisse, quand le jeu bouge ou change de pôles.
    db.regler_poles(session, q1, "L3")
    assert (milieu(q1), q1.poles_masque) == (235, 0b100)
    db.regler_poles(session, k1, "L2-L3")
    assert milieu(k1) == 205 and db.decrire_poles(k1)["poles_barres"] == "L2-L3"
    deplacer(session, q1, 120, q1.y)  # glisse le long : reste sur L3
    assert (q1.x, milieu(q1)) == (120, 235)
    deplacer(session, jb, 50, 200)
    assert (milieu(q1), milieu(k1), milieu(qq)) == (335, 305, 275)
    db.regler_jeu_barres(session, jb, poles=4)  # le jeu grandit vers le bas : L1 ne bouge pas, -Q1 (3P) passe sur L1-L3
    assert (jb.y, milieu(q1), milieu(qq)) == (170, 305, 245) and db.decrire_poles(qq)["poles_pris"] == "L1-L3"
    db.regler_jeu_barres(session, jb, poles=3)
    deplacer(session, jb, 50, 100)
    # Vertical : les pôles vont de gauche à droite.
    orienter(session, jb, True)
    assert q1.x + q1.largeur / 2 == jb.x + 135 and qq.x + qq.largeur / 2 == jb.x + 75
    orienter(session, jb, False)
    assert milieu(q1) == 235
    # Refus : au-delà des pôles du jeu, hors d'un jeu de barres.
    with pytest.raises(ErreurDepot, match="n'a que 3 pôles"):
        db.regler_poles(session, q1, "L3-N")
    libre, = placer_appareil(session, face, _appareil(p, "-F2"), 100, 600)
    with pytest.raises(ErreurDepot, match="pas de pôles à choisir"):
        db.regler_poles(session, libre, "L1")
    db.regler_poles(session, libre, "")  # rien à défaire : accepté
    # Retour au défaut.
    db.regler_poles(session, q1, "auto")
    assert (q1.poles_masque, milieu(q1)) == (None, 115)
    # Contrôles : pôles au-delà du jeu (le jeu a rétréci), appareil qui prend moins de pôles qu'il n'en a.
    def poles_controle():
        return sorted(str(c.message) for c in controler_schema(session, p) if c.regle == "implantation.jeu_barres_poles")

    assert poles_controle() == []
    db.regler_poles(session, q1, "L3")
    db.regler_poles(session, qq, "L2")
    db.regler_jeu_barres(session, jb, poles=2)
    assert poles_controle() == ["-F1 prend les pôles L3 : le jeu de barres JB1 n'a que 2 pôles",
                                "-K1 prend les pôles L2-L3 : le jeu de barres JB1 n'a que 2 pôles",
                                "-Q1 a 3 pôles mais ne prend que L2 du jeu de barres JB1"]
    for q in (q1, k1, qq):
        db.regler_poles(session, q, "")
    assert poles_controle() == ["-Q1 a 3 pôles mais ne prend que L1-L2 du jeu de barres JB1"]
    db.regler_jeu_barres(session, jb, poles=3)
    assert poles_controle() == []
    # Lecture de la page et rendu : les pôles pris et choisis.
    db.regler_poles(session, k1, "L2-L3")
    page = lire_page(session, face)
    k = next(f["placements"][0] for a in page["appareils"] if a["repere"] == "=A1+S01-K1" for f in a["fonctions"])
    assert (k["poles_barres"], k["poles_pris"]) == ("L2-L3", "L2-L3")
    from tableau.schemas.rendu import rendre_page

    svg = rendre_page(face, calculer_schema(session, p), editeur=True)
    assert 'data-poles-pris="L2-L3" data-poles-barres="L2-L3" data-poles-jeu="3"' in svg
    assert 'data-poles-pris="L1" data-poles-barres="" data-poles-jeu="3"' in svg


def test_poles_3d_xml_macro(scene, session):
    """Les pôles choisis suivent l'appareil en 3D (position recalculée), dans le XML d'échange (aller-retour), dans
    l'instantané et dans la copie de page (macro)."""
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_3d import construire
    from tableau.db.depot_pages import copier_pages
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import instantane
    from tableau.exports.xml_projet import exporter_xml

    p, face, jb = scene["projet"], scene["face"], scene["jb"]
    q1, q2 = _pose_complete(scene, session)
    m = construire(session, face)
    f1 = next(e for e in m.elements if e.type == "appareil" and e.nom.endswith("-F1"))
    y_avant = f1.y
    db.regler_poles(session, q1, "L3")
    f1 = next(e for e in construire(session, face).elements if e.type == "appareil" and e.nom.endswith("-F1"))
    assert y_avant - f1.y == 120  # y vers le haut en 3D : deux entraxes plus bas
    xml = exporter_xml(session, p)
    assert xml.count(b'poles="L3"') == 1 and b'poles="L1"' not in xml  # le défaut ne s'écrit pas
    assert any("/pl 3+1" in x for x in instantane(session, p)["pages"]["=A1+S01/31"]["implantation"])
    importer_xml(session, xml, "COPIE")
    copie = projet_par_code(session, profil_par_code(session, "demo"), "COPIE")
    assert exporter_xml(session, copie).replace(b'code="COPIE"', b'code="P1"', 1) == xml
    r = copier_pages(session, p, [face], numero="41")
    nouveau = r.pages[0][1]
    poses = sorted(nouveau.placements_implantation, key=lambda q: q.x)
    assert [(q.poles_masque, q.rail.designation) for q in poses] == [(0b100, "JB2"), (None, "JB2")]
    assert poses[0].y - poses[0].rail.y == q1.y - jb.y
    with pytest.raises(Exception):  # noqa: B017  (refusé à l'import : pôles illisibles)
        importer_xml(session, xml.replace(b'poles="L3"', b'poles="L9"'), "FAUX")


def test_poles_non_consecutifs(scene, session):
    """Décision du 10/12 : un appareil peut prendre des pôles non consécutifs (disjoncteur phase + neutre L1+N, L1+L3+N).
    Ils s'écrivent avec `+` (une plage consécutive garde `L2-L3`), se stockent en masque (un bit par pôle) ; l'appareil
    se centre sur leur étendue, du premier au dernier, comme l'adaptateur qui couvre ces barres. Jeu de 4 pôles : axes
    à 15 (L1), 75, 135 et 195 mm (N) du bord du jeu."""
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_implantation import lignes as lignes_implantation
    from tableau.db.depot_pages import copier_pages
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import instantane
    from tableau.exports.xml_projet import exporter_xml
    from tableau.schemas.rendu import rendre_page

    p, face, jb = scene["projet"], scene["face"], scene["jb"]
    ajouter_appareil(session, p, identifiant="-Q1", structure=S01, article="volta:MCB-C16-3P")
    milieu = lambda q: q.y + q.hauteur / 2 - jb.y  # noqa: E731  (depuis le bord du jeu)
    # Lecture et écriture : `+` pour les pôles non consécutifs, combinable avec une plage ; ordre de saisie libre.
    assert [db.lire_poles(v) for v in ("L1+N", "n+l1", "L1-L2+N", "1+3+4", "L1;N", "L1+L2")] == [
        (1, 4), (1, 4), (1, 2, 4), (1, 3, 4), (1, 4), (1, 2)]
    assert [db.texte_poles(x) for x in ((1, 4), (1, 3, 4), (1, 2, 4), (1, 2), (1, 2, 3, 4), (1, 5))] == [
        "L1+N", "L1+L3+N", "L1+L2+N", "L1-L2", "L1-N", "L1+PE"]
    assert (db.masque_poles((1, 4)), db.numeros_poles(9), db.numeros_poles(None)) == (9, (1, 4), None)
    for faux in ("L1+L1", "L1-L3+L2", "N+4"):  # pôle répété : refusé à la saisie
        with pytest.raises(ErreurDepot, match="deux fois le même pôle"):
            db.lire_poles(faux)
    with pytest.raises(ErreurDepot, match="illisible"):
        db.lire_poles("L1+")
    # Sur un jeu de 3 pôles, N n'existe pas : refusé.
    q1, = placer_appareil(session, face, _appareil(p, "-F1"), 60, None, rail=jb)
    with pytest.raises(ErreurDepot, match="n'a que 3 pôles"):
        db.regler_poles(session, q1, "L1+N")
    db.regler_jeu_barres(session, jb, poles=4)
    db.regler_poles(session, q1, "L1+N")
    assert (q1.poles_masque, milieu(q1)) == (0b1001, 105)  # étendue L1 à N : centré entre 15 et 195
    assert db.decrire_poles(q1) == {"poles_barres": "L1+N", "poles_pris": "L1+N"}
    qq, = placer_appareil(session, face, _appareil(p, "-Q1"), 300, None, rail=jb)
    db.regler_poles(session, qq, "L1+L3+N")
    assert (qq.poles_masque, milieu(qq)) == (0b1101, 105)
    deplacer(session, qq, 320, qq.y)  # glisse le long : garde ses pôles
    assert (qq.x, milieu(qq), db.decrire_poles(qq)["poles_pris"]) == (320, 105, "L1+L3+N")

    def poles_controle():
        return sorted(str(c.message) for c in controler_schema(session, p) if c.regle == "implantation.jeu_barres_poles")

    # Contrôle : un 3P sur L1+N prend moins de pôles qu'il n'en a ; le jeu rétréci laisse N hors du jeu.
    assert poles_controle() == []
    db.regler_poles(session, qq, "L1+N")
    assert poles_controle() == ["-Q1 a 3 pôles mais ne prend que L1+N du jeu de barres JB1"]
    db.regler_jeu_barres(session, jb, poles=3)
    assert poles_controle() == ["-F1 prend les pôles L1+N : le jeu de barres JB1 n'a que 3 pôles",
                                "-Q1 prend les pôles L1+N : le jeu de barres JB1 n'a que 3 pôles"]
    db.regler_jeu_barres(session, jb, poles=4)
    db.regler_poles(session, qq, "L1+L3+N")
    assert poles_controle() == []
    # Rendu (dialogue de l'éditeur) et rapport d'implantation.
    svg = rendre_page(face, calculer_schema(session, p), editeur=True)
    assert 'data-poles-pris="L1+N" data-poles-barres="L1+N" data-poles-jeu="4"' in svg
    appareils, _objets = lignes_implantation(session, p, lambda _r: True, {}, "fr", "fr")
    assert {a["appareil"]: a["poles_barres"] for a in appareils if a["rail"] == "JB1"} == {
        "=A1+S01-F1": "L1+N", "=A1+S01-Q1": "L1+L3+N"}
    # XML d'échange : aller-retour, et refus d'un pôle répété ; instantané ; copie de page.
    xml = exporter_xml(session, p)
    assert xml.count(b'poles="L1+N"') == 1 and xml.count(b'poles="L1+L3+N"') == 1
    importer_xml(session, xml, "COPIE")
    copie = projet_par_code(session, profil_par_code(session, "demo"), "COPIE")
    assert exporter_xml(session, copie).replace(b'code="COPIE"', b'code="P1"', 1) == xml
    with pytest.raises(Exception):  # noqa: B017
        importer_xml(session, xml.replace(b'poles="L1+N"', b'poles="L1+L1"'), "FAUX")
    lignes = instantane(session, p)["pages"]["=A1+S01/31"]["implantation"]
    assert any("/pl L1+N" in x for x in lignes) and any("/pl L1+L3+N" in x for x in lignes)
    nouveau = copier_pages(session, p, [face], numero="41").pages[0][1]
    poses = sorted(nouveau.placements_implantation, key=lambda q: q.x)
    assert [(q.poles_masque, q.y + q.hauteur / 2 - q.rail.y) for q in poses] == [(0b1001, 105), (0b1101, 105)]
    # Retour au défaut : le 1P revient sur L1.
    db.regler_poles(session, q1, "")
    assert (q1.poles_masque, milieu(q1)) == (None, 15)


def test_migration_des_poles_choisis(tmp_path):
    """Révision 0084 : les plages choisies (`pole_debut`, `pole_nombre`) deviennent le masque des pôles ; la descente
    rend la plage qui couvre un ensemble non consécutif (L1+N → L1-N)."""
    from alembic import command
    from sqlalchemy import text

    from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
    from tableau.db.migrer import config_alembic

    from .conftest import migrer_modele

    url = f"sqlite:///{tmp_path / 'migration.db'}"  # SQLite seul : descente et remontée sur une base à part
    migrer_modele(url)
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:
        sc = _scene(s)
        db.regler_jeu_barres(s, sc["jb"], poles=4)
        q1, = placer_appareil(s, sc["face"], _appareil(sc["projet"], "-F1"), 60, None, rail=sc["jb"])
        q2, = placer_appareil(s, sc["face"], _appareil(sc["projet"], "-F2"), 200, None, rail=sc["jb"])
        q3, = placer_appareil(s, sc["face"], _appareil(sc["projet"], "-F3"), 340, None, rail=sc["jb"])
        db.regler_poles(s, q1, "L2-L3")
        db.regler_poles(s, q2, "L1+N")
        ids = [str(q.id).replace("-", "") for q in (q1, q2, q3)]
        s.commit()

    def lire(colonnes):
        moteur = creer_moteur(url)
        with moteur.begin() as cx:
            lu = {str(r[0]).replace("-", ""): tuple(r[1:]) for r in cx.execute(
                text(f"SELECT id, {colonnes} FROM placement_implantation"))}
        moteur.dispose()
        return [lu[i] for i in ids]

    command.downgrade(config_alembic(url), "0083")
    assert lire("pole_debut, pole_nombre") == [(2, 2), (1, 4), (None, None)]
    command.upgrade(config_alembic(url), "0084")
    assert lire("poles_masque") == [(0b110,), (0b1111,), (None,)]  # L2-L3 repris ; L1+N était devenu L1-N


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


def test_barre_de_phase_dessinee_sur_le_schema(scene, session):
    """Les connexions portées par une barre de phase se dessinent en trait de barre (épais) avec la désignation de la
    barre, dans l'éditeur, le PDF (même rendu) et le DXF ; un segment partagé avec un fil reste un fil."""
    from tableau.exports.dxf import page_en_dxf
    from tableau.schemas.rendu import rendre_page

    p, page = scene["projet"], scene["page"]
    svg = rendre_page(page, calculer_schema(session, p))
    assert "barre-phase" not in svg.split("</style>")[1]
    db.creer_barre_phase(session, p, [_appareil(p, f"-F{n}") for n in (1, 2, 3)])
    sc = calculer_schema(session, p)
    for editeur in (False, True):
        svg = rendre_page(page, sc, editeur=editeur).split("</style>")[1]
        traits = re.findall(r'<line class="fil barre-phase" data-barre="BP1" x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)"', svg)
        # De -F1 à -F3 en haut (y 65) et les descentes vers -F2 et -F3 ; ni l'arrivée depuis -G1, ni la descente vers -F1
        # (elle porte aussi le fil -G1:+ → -F1:1).
        assert traits and all(float(y1) >= 65 and (float(x1), float(x2)) != (35, 35) for x1, y1, x2, _y2 in traits)
        assert {float(x) for t in traits for x in (t[0], t[2])} >= {35, 55, 75}
        assert '<line class="fil" x1="35" y1="65" x2="35" y2="80"' in svg or '<line class="fil" x1="35" y1="80" x2="35" y2="65"' in svg
        assert svg.count('class="nom-barre-phase"') == 1 and ">BP1</text>" in svg
    # DXF : traits épais sur le calque des liaisons, la désignation sur celui des textes.
    doc = page_en_dxf(page, sc)
    epais = [e for e in doc.modelspace().query("LINE") if e.dxf.layer == "LIAISONS" and e.dxf.lineweight >= 70]
    assert len(epais) == len(traits)
    assert [e.dxf.text for e in doc.modelspace().query("TEXT") if e.dxf.text == "BP1"] and all(
        e.dxf.layer == "TEXTES" for e in doc.modelspace().query("TEXT") if e.dxf.text == "BP1")
    # La barre supprimée : des fils ordinaires.
    db.supprimer_barre_phase(session, db.barres_du_projet(session, p)[0])
    assert "barre-phase" not in rendre_page(page, calculer_schema(session, p)).split("</style>")[1]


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
    # Pôles pris : par défaut L1 (disjoncteur 1P) ; choisis, l'appareil se recentre ; annulés, il revient.
    assert (placement()["poles_barres"], placement()["poles_pris"], placement()["y"] + placement()["hauteur"] / 2) == (None, "L1", 115)
    assert c.patch(f"/placements_implantation/{q1}", json={"poles": "L3"}).status_code == 200
    assert (placement()["poles_barres"], placement()["poles_pris"], placement()["y"] + placement()["hauteur"] / 2) == ("L3", "L3", 235)
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert (placement()["poles_barres"], placement()["y"] + placement()["hauteur"] / 2) == (None, 115)
    assert c.patch(f"/placements_implantation/{q1}", json={"poles": "L3-PE"}).status_code == 422
    assert c.patch(f"/placements_implantation/{q1}", json={"poles": "L7"}).status_code == 422
    # Pôles non consécutifs (jeu de 4 pôles) : L1+N centre le 1P entre L1 et N ; l'annulation le rend ; L1+L1 refusé.
    assert c.patch(f"/objets_implantation/{jb}", json={"poles": 4}).status_code == 200
    assert c.patch(f"/placements_implantation/{q1}", json={"poles": "L1+N"}).status_code == 200
    assert (placement()["poles_barres"], placement()["poles_pris"], placement()["y"] + placement()["hauteur"] / 2) == (
        "L1+N", "L1+N", 175)  # le jeu a grandi des deux côtés : L1 à 85, N à 265
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert (placement()["poles_barres"], placement()["y"] + placement()["hauteur"] / 2) == (None, 85)
    assert c.patch(f"/placements_implantation/{q1}", json={"poles": "L1+L1"}).status_code == 422
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert (objet("JB1")["poles"], placement()["y"] + placement()["hauteur"] / 2) == (3, 115)
    r = c.post(f"/pages/{face}/implantation", json={"appareil": f2, "rail": "JB1", "x": 300, "poles": "L2-L3"})
    q2, = r.json()["ids"]
    f2_place = next(f["placements"][0] for a in c.get(f"/pages/{face}/implantation").json()["appareils"]
                    if a["repere"] == "=A1+S01-F2" for f in a["fonctions"])
    assert (f2_place["poles_pris"], f2_place["y"] + f2_place["hauteur"] / 2) == ("L2-L3", 205)
    assert c.delete(f"/placements_implantation/{q2}").status_code == 200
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
    assert "sur le jeu de barres JB1, adaptateur acme:SV-AD-63, pôles L1 (défaut)" in capsys.readouterr().out
    assert main([*base, "implantation", "poles", "demo", "P1", "31", "--", "-F1", "L2-L3"]) == 0
    assert capsys.readouterr().out.strip() == "-F1, pôles L2-L3"
    assert main([*base, "implantation", "poles", "demo", "P1", "31", "--", "-F1", "L3-PE"]) == 1
    assert main([*base, "implantation", "poles", "demo", "P1", "31", "--", "-F1", "L1+N"]) == 0
    assert capsys.readouterr().out.strip() == "-F1, pôles L1+N"
    assert main([*base, "implantation", "poles", "demo", "P1", "31", "--", "-F1", "N+L1+L1"]) == 1
    assert "deux fois le même pôle" in capsys.readouterr().err
    assert main([*base, "implantation", "poles", "demo", "P1", "31", "--", "-F1"]) == 0
    assert capsys.readouterr().out.strip().endswith("-F1, pôles L1 (défaut)")
    assert main([*base, "implantation", "placer", "demo", "P1", "31", "--rail", "JB1", "--poles", "L2+N", "--", "-F2"]) == 0
    assert "pôles L2+N" in capsys.readouterr().out
    assert main([*base, "--langue", "de", "implantation", "poles", "demo", "P1", "31", "--", "-F2", "PE"]) == 1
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
