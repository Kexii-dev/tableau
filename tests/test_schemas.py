"""Pages, autoconnecting, potentiels, renvois, image des contacts, contrôles et rendu du schéma
(modèle v0.2, calqué sur EPLAN)."""

from __future__ import annotations

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_projet
from tableau.db.depot_schemas import (
    ajouter_interruption,
    ajouter_liaison,
    calculer_schema,
    controler_schema,
    creer_page,
    definir_liaison,
    definir_potentiel,
    deplacer,
    nom_page,
    page_par_nom,
    pages,
    placer,
    position_port,
    segments_page,
    supprimer,
    tourner,
)
from tableau.schemas import graphe
from tableau.schemas.autoconnexion import PointGraphique, relier, segment_sous
from tableau.schemas.geometrie import Cadre

from .test_projets import charger_demo

S01 = "=A1+S01"
DOC = "=A1+S01&EFS"


# --- calculs purs ----------------------------------------------------------------------------


def _paires(points):
    return sorted((s.a, s.b) for s in relier(points))


def test_autoconnexion_face_a_face():
    P = PointGraphique
    # Horizontal : droite → gauche ; vertical : bas → haut (y vers le bas).
    assert _paires([P("a", 0, 10, "droite"), P("b", 20, 10, "gauche")]) == [("a", "b")]
    assert _paires([P("a", 5, 0, "bas"), P("b", 5, 30, "haut")]) == [("a", "b")]
    # Pas face à face, ou pas alignés : rien.
    assert _paires([P("a", 0, 10, "gauche"), P("b", 20, 10, "droite")]) == []
    assert _paires([P("a", 0, 10, "droite"), P("b", 20, 12.5, "gauche")]) == []
    assert _paires([P("a", 5, 0, "bas"), P("b", 5, 30, "gauche")]) == []
    # Le plus proche gagne : a se relie à b, pas à c.
    assert _paires([P("a", 0, 10, "droite"), P("c", 40, 10, "gauche"), P("b", 20, 10, "gauche")]) == [("a", "b")]
    assert _paires([P("a", 0, 10, "droite"), P("b", 20, 10, "droite"), P("c", 40, 10, "gauche")]) == [("b", "c")]
    # Un point tourné vers une autre direction ne bloque pas la ligne qui le croise.
    assert _paires([P("a", 0, 10, "droite"), P("v", 20, 10, "bas"), P("w", 20, 10, "haut"), P("b", 40, 10, "gauche")]) == [("a", "b")]
    assert _paires([P("a", 5, 0, "bas"), P("h", 5, 10, "droite"), P("b", 5, 30, "haut")]) == [("a", "b")]


def test_autoconnexion_points_confondus():
    """Les bras d'un symbole de liaison sont au même endroit : l'ordre de saisie ne compte pas."""
    P = PointGraphique
    for ordre in ([P("t.d", 20, 10, "droite"), P("t.g", 20, 10, "gauche")], [P("t.g", 20, 10, "gauche"), P("t.d", 20, 10, "droite")]):
        assert _paires([P("a", 0, 10, "droite"), *ordre, P("b", 40, 10, "gauche")]) == [("a", "t.g"), ("t.d", "b")]
    for ordre in ([P("t.b", 5, 20, "bas"), P("t.h", 5, 20, "haut")], [P("t.h", 5, 20, "haut"), P("t.b", 5, 20, "bas")]):
        assert _paires([P("a", 5, 0, "bas"), *ordre, P("b", 5, 40, "haut")]) == [("a", "t.h"), ("t.b", "b")]


def test_segment_sous():
    s = relier([PointGraphique("a", 0, 10, "droite"), PointGraphique("b", 20, 10, "gauche")])
    assert segment_sous(s, 10, 10) is s[0] and segment_sous(s, 10, 12) is None and segment_sous(s, 25, 10) is None


def test_graphe_potentiels_et_chaines():
    b = {n: graphe.Borne(n, n, n.split(":")[0], (0, i, 0), source=n == "-G1:+") for i, n in enumerate(["-G1:+", "-K1:A1", "-X1:1", "-X1:2"])}
    r = graphe.calculer(
        b.values(),
        [("-G1:+", "n1"), ("n1", "-K1:A1"), ("n1", "-X1:1"), ("-X1:2", "i1"), ("i2", "n9")],
        [("-G1:+", graphe.DefPotentiel(tension="+24VDC", nature="DC", role="plus"))],
        {"i1": "+24VDC -G1", "i2": "+24VDC -G1"},
        lambda t, s: f"{t} {s}",
    )
    p = r.potentiel_de["-G1:+"]
    assert p.nom == "+24VDC -G1" and p.valeur_tension == (24.0, "DC")
    assert [(c.a.designation, c.b.designation) for c in r.connexions if c.potentiel is p] == [("-G1:+", "-K1:A1"), ("-K1:A1", "-X1:1")]
    assert r.potentiel_de["-X1:2"].nom == "+24VDC -G1" and r.potentiel_de["-X1:2"] is not p
    contradiction = graphe.calculer(b.values(), [("-G1:+", "-K1:A1")],
                                    [("-G1:+", graphe.DefPotentiel(tension="24V")), ("-K1:A1", graphe.DefPotentiel(tension="48V"))])
    assert contradiction.constats[0].regle == "potentiel.contradiction"


def test_cadre_colonnes():
    c = Cadre.depuis_gabarit("A4", "paysage", ["1", "2", "3", "4", "5", "6"], ["A", "B", "C", "D"])
    assert (c.colonne(11), c.colonne(150), c.colonne(286)) == ("1", "4", "6")


# --- projet de démonstration -------------------------------------------------------------------


@pytest.fixture
def projet(session):
    return projet_demo(session)


def projet_demo(session):
    """Projet P1 : alimentation -G1, relais -K1, bornier -X1 à quatre bornes."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    ajouter_appareil(session, p, identifiant="-G1", structure=S01, article="volta:PS-24-5")
    ajouter_appareil(session, p, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    x1 = ajouter_appareil(session, p, identifiant="-X1", structure=S01)
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 4)
    return p


def _fonction(projet, identifiant, nom=None, designation=None):
    ap = next(x for x in projet.appareils if x.identifiant == identifiant)
    return next(f for f in ap.fonctions if (nom is None or f.nom == nom) and f.designation == designation)


def _point(fonction, marquage):
    return next(pt for pt in fonction.points if pt.marquage == marquage)


def test_pages_ordre_et_nom(session, projet):
    p21 = creer_page(session, projet, "21", "Alimentation", DOC)
    creer_page(session, projet, "22", "Relais", DOC)
    creer_page(session, projet, "1", "Garde", DOC, type_="garde")
    creer_page(session, projet, "1", "Autre installation", "=A2&EFS")
    creer_page(session, projet, "1.2", "Sous-page", DOC)
    assert nom_page(p21) == "=A1+S01&EFS/21" and p21.cartouche == "a3-paysage" and p21.nom == {"fr": "Alimentation"}
    assert [nom_page(p) for p in pages(session, projet)] == [
        "=A1+S01&EFS/1", "=A1+S01&EFS/1.2", "=A1+S01&EFS/21", "=A1+S01&EFS/22", "=A2&EFS/1"]
    with pytest.raises(ErreurDepot, match="déjà présente"):
        creer_page(session, projet, "21", "doublon", DOC)
    with pytest.raises(ErreurDepot, match="type de page"):
        creer_page(session, projet, "30", "x", DOC, type_="inconnu")
    with pytest.raises(ErreurDepot, match="cartouche"):
        creer_page(session, projet, "30", "x", DOC, cartouche="a0")
    with pytest.raises(ErreurDepot, match="vide"):
        creer_page(session, projet, " ", "x", DOC)
    assert page_par_nom(session, projet, "=A1+S01&EFS/21") is p21 and page_par_nom(session, projet, "21") is p21
    with pytest.raises(ErreurDepot, match="ambiguë"):
        page_par_nom(session, projet, "1")
    assert len(pages(session, projet)) == 5
    sc = calculer_schema(session, projet)
    assert sc.rang_page[p21.id] == (3, 5)


def test_placer(session, projet):
    page = creer_page(session, projet, "21", "Alimentation", DOC)
    k1 = placer(session, page, _fonction(projet, "-K1", "bobine"), 101, 80)  # aligné sur la grille de 2,5 mm
    assert (k1.x, k1.y, k1.principal, k1.symbole.code) == (100, 80, True, "bobine")
    assert position_port(k1, "A1") == (105, 80) and position_port(k1, "A2") == (105, 100)
    assert not placer(session, page, _fonction(projet, "-K1", "bobine"), 200, 80).principal
    contact = _fonction(projet, "-K1", "contact")
    with pytest.raises(ErreurDepot, match="incompatible"):
        placer(session, page, contact, 120, 60, symbole="bobine")
    with pytest.raises(ErreurDepot, match="rotation"):
        placer(session, page, contact, 120, 60, rotation=45)
    # La bobine ne déclare pas ses variantes miroir : elles sont dérivées de A à D, comme EPLAN.
    from sqlalchemy import select

    from tableau.db.bibliotheque import Symbole

    bobine = session.scalars(select(Symbole).where(Symbole.code == "bobine", Symbole.profil_id == projet.profil_id)).one()
    assert bobine.variantes == [] and "E" in bobine.admises
    c = placer(session, page, contact, 120, 60, miroir=True)
    assert position_port(c, "14") == (115, 60)
    with pytest.raises(ErreurDepot, match="port"):
        position_port(c, "99")
    tourner(session, c, 90, miroir=False)
    assert (c.rotation, c.miroir) == (90, False) and position_port(c, "14") == (120, 65)
    # La définition de bornier se place (symbole sans point de connexion).
    assert placer(session, page, _fonction(projet, "-X1"), 10, 10).symbole.code == "definition-bornier"
    vide = ajouter_appareil(session, projet, identifiant="-A9", structure=S01)  # ni article ni définition
    with pytest.raises(ErreurDepot, match="aucun symbole"):
        placer(session, page, vide.fonctions[0], 10, 10)


def _schema(session, projet):
    """Deux pages : +24 V de -G1 vers -K1:A1 et -X1:1 par un T et un angle, 0 V de -G1 vers -K1:A2 par
    deux angles ; -X1:2 part sur une interruption vers le contact de -K1 sur la page 22."""
    p21 = creer_page(session, projet, "21", "Alimentation", DOC)
    p22 = creer_page(session, projet, "22", "Relais", DOC)
    g1 = placer(session, p21, _fonction(projet, "-G1", "sortie"), 30, 40)       # + (35, 55) bas, - (45, 55) bas
    k1 = placer(session, p21, _fonction(projet, "-K1", "bobine"), 30, 80)       # A1 (35, 80) haut, A2 (35, 100) bas
    x1 = placer(session, p21, _fonction(projet, "-X1", designation="1"), 97.5, 80)  # 1 (100, 80) haut, 2 (100, 90) bas
    t = ajouter_liaison(session, p21, "t", 35, 65, rotation=270)               # bas, haut, droite
    a1 = ajouter_liaison(session, p21, "angle", 100, 65, rotation=90)          # bas, gauche
    ajouter_liaison(session, p21, "angle", 45, 105, rotation=180)              # gauche, haut
    ajouter_liaison(session, p21, "angle", 35, 105, rotation=270)              # haut, droite
    i21 = ajouter_interruption(session, p21, "+24VDC", 100, 100, "haut")
    i22 = ajouter_interruption(session, p22, "+24VDC", 100, 70, "haut")
    contact = placer(session, p22, _fonction(projet, "-K1", "contact"), 100, 40, symbole="inverseur")  # 11 (100, 60) bas
    return dict(p21=p21, p22=p22, g1=g1, k1=k1, x1=x1, t=t, a1=a1, i21=i21, i22=i22, contact=contact)


def test_autoconnecting_sur_les_pages(session, projet):
    s = _schema(session, projet)
    segments = segments_page(session, s["p21"])
    extremites = {(sg.x1, sg.y1, sg.x2, sg.y2) for sg in segments}
    assert extremites == {
        (35, 55, 35, 65), (35, 65, 35, 80), (35, 65, 100, 65), (100, 65, 100, 80),  # T et angle du +24 V
        (45, 55, 45, 105), (35, 105, 45, 105), (35, 100, 35, 105),                 # deux angles du 0 V
        (100, 90, 100, 100),                                                        # borne vers interruption
    }
    assert len(segments_page(session, s["p22"])) == 1

    sc = calculer_schema(session, projet)
    plus = sc.potentiel_point(_point(_fonction(projet, "-K1", "bobine"), "A1").id)
    # Le +24 V traverse la borne -X1:1 et l'interruption : il atteint le contact 11 de -K1 sur la page 22.
    assert plus.designations == ["=A1+S01-G1:+", "=A1+S01-K1:A1", "=A1+S01-X1:1", "=A1+S01-K1:11"]
    assert plus.cles == ["+24VDC"] and plus.nom == "+24VDC"
    moins = sc.potentiel_point(_point(_fonction(projet, "-K1", "bobine"), "A2").id)
    assert moins is not plus and moins.designations == ["=A1+S01-G1:-", "=A1+S01-K1:A2"]
    cles = {c.cle for c in sc.resultat.connexions}
    assert {("=A1+S01-G1:+", "=A1+S01-K1:A1"), ("=A1+S01-K1:A1", "=A1+S01-X1:1"), ("=A1+S01-G1:-", "=A1+S01-K1:A2")} <= cles
    assert ("=A1+S01-X1:1", "=A1+S01-K1:11") in cles  # par les interruptions de même clé

    # Renvois des interruptions (A3 paysage : 8 colonnes de 50 mm).
    assert [r.texte for r in sc.renvois_interruption[s["i21"].id]] == ["/22.2"]
    assert [r.texte for r in sc.renvois_interruption[s["i22"].id]] == ["/21.2"]
    # Image des contacts sous la bobine, renvoi du contact vers sa bobine.
    miroir = sc.miroirs[s["k1"].id]
    assert [(e.fonction, e.definition, e.marquages, e.renvoi.texte) for e in miroir] == [
        ("contact", "contact_inverseur", ["11", "12", "14"], "/22.2")]
    assert [r.texte for r in sc.renvois_placement[s["contact"].id]] == ["/21.1"]
    regles = {c.regle for c in controler_schema(session, projet)}
    assert "schema.non_raccorde" in regles and "schema.tension_bobine" not in regles  # contacts 12 et 14 libres


def test_definition_de_potentiel_et_nom_automatique(session, projet):
    s = _schema(session, projet)
    with pytest.raises(ErreurDepot, match="sur une liaison"):
        definir_potentiel(session, s["p21"], 200, 200, tension="+24VDC")
    with pytest.raises(ErreurDepot, match="au moins"):
        definir_potentiel(session, s["p21"], 35, 60)
    with pytest.raises(ErreurDepot, match="rôle"):
        definir_potentiel(session, s["p21"], 35, 60, nature="DC", role="L1")
    with pytest.raises(ErreurDepot, match="nature"):
        definir_potentiel(session, s["p21"], 35, 60, nature="XX")
    d = definir_potentiel(session, s["p21"], 35, 59, tension="+24VDC", nature="DC", role="plus")  # aligné : (35, 60)
    assert (d.x, d.y) == (35, 60)
    definir_potentiel(session, s["p21"], 45, 80, tension="0VDC", nature="DC", role="moins")
    sc = calculer_schema(session, projet)
    plus = sc.potentiel_point(_point(_fonction(projet, "-K1", "bobine"), "A1").id)
    # Nom automatique « {tension} {source} » : la source est l'alimentation -G1.
    assert (plus.nom, plus.tension, plus.couleur, plus.sources) == ("+24VDC =A1+S01-G1", "+24VDC", "RD", ["=A1+S01-G1"])
    moins = sc.potentiel_point(_point(_fonction(projet, "-K1", "bobine"), "A2").id)
    assert (moins.nom, moins.couleur) == ("0VDC =A1+S01-G1", "BU")
    # Le nom vaut pour la liaison qui porte l'interruption de l'autre page.
    assert sc.potentiel_segment[(s["p22"].id, 0)] is plus
    # Une définition contradictoire sur le même potentiel.
    definir_potentiel(session, s["p21"], 60, 65, tension="+48VDC")
    assert any(c.regle == "potentiel.contradiction" for c in calculer_schema(session, projet).constats)

    dl = definir_liaison(session, s["p21"], 35, 72.5, numero="101", couleur="RD", section=0.75)
    assert dl.numero == "101"
    with pytest.raises(ErreurDepot, match="sur une liaison"):
        definir_liaison(session, s["p21"], 300, 72.5, numero="102")
    with pytest.raises(ErreurDepot, match="couleur"):
        definir_liaison(session, s["p21"], 35, 72.5, couleur="ZZ")


def test_tension_de_bobine(session, projet):
    s = _schema(session, projet)
    definir_potentiel(session, s["p21"], 35, 60, tension="+24VDC", nature="DC", role="plus")
    assert not any(c.regle == "schema.tension_bobine" for c in calculer_schema(session, projet).constats)
    k2 = ajouter_appareil(session, projet, identifiant="-K2", structure=S01, article="volta:RL-24-1W")
    article = k2.principales[0].articles[0].article
    article.attributs = {**article.attributs, "U_bobine": {"valeur": 48, "unite": "V", "nature": "DC"}}
    placer(session, s["p22"], _fonction(projet, "-K2", "bobine"), 150, 50)  # A1 (155, 50) haut
    ajouter_interruption(session, s["p22"], "+24VDC", 155, 40, "bas")
    constats = [c for c in calculer_schema(session, projet).constats if c.regle == "schema.tension_bobine"]
    assert constats and constats[0].gravite.value == "erreur" and "48" in constats[0].message


def test_deplacer_et_supprimer(session, projet):
    s = _schema(session, projet)
    sc = calculer_schema(session, projet)
    assert sc.potentiel_point(_point(_fonction(projet, "-X1", designation="1"), "1").id) is not None
    deplacer(session, s["x1"], 122.5, 80)  # la borne quitte l'aplomb de l'angle : plus de liaison
    sc = calculer_schema(session, projet)
    assert sc.potentiel_point(_point(_fonction(projet, "-X1", designation="1"), "1").id) is None
    deplacer(session, s["x1"], 97.5, 80)
    supprimer(session, s["contact"])
    sc = calculer_schema(session, projet)
    assert sc.miroirs[s["k1"].id][0].renvoi is None and s["contact"] not in s["p22"].placements
    supprimer(session, s["t"])
    assert (35, 55, 35, 80) in {(sg.x1, sg.y1, sg.x2, sg.y2) for sg in segments_page(session, s["p21"])}  # face à face sans le T
    assert len(segments_page(session, s["p21"])) == 6


def test_rendu_svg(session, projet):
    import xml.etree.ElementTree as ET

    from tableau.schemas.rendu import rendre_page

    s = _schema(session, projet)
    definir_potentiel(session, s["p21"], 35, 60, tension="+24VDC", nature="DC", role="plus")
    sc = calculer_schema(session, projet)
    svg = rendre_page(s["p21"], sc, editeur=True)
    racine = ET.fromstring(svg)
    assert racine.tag.endswith("svg") and 'data-type="placement"' in svg and 'data-port="A1"' in svg
    assert 'data-type="liaison"' in svg and 'data-type="interruption"' in svg and 'data-type="definition"' in svg
    assert svg.count('class="fil"') >= 8 and "+24VDC =A1+S01-G1" in svg
    assert ">-K1<" in svg and ">/22.2<" in svg and ">11-12-14 /22.2<" in svg  # repère court, renvoi, image des contacts
    assert "Projet un" in svg and "1/2" in svg and "=A1+S01&amp;EFS" in svg
    from tableau.schemas.rendu import valeurs_cartouche

    assert valeurs_cartouche(s["p21"], sc)["organisation.nom"] == "Exemple SA"
    imprime = rendre_page(s["p22"], sc)
    ET.fromstring(imprime)
    assert "data-port" not in imprime and ">/21.1<" in imprime and "2/2" in imprime


CHARGE_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 20"><?x ><img src=x onerror=alert(1)>?>'
              '<!-- <img src=x onerror=alert(2)> --><line x1="5" y1="0" x2="5" y2="20" onclick="alert(3)"/>'
              '<rect width="1" height="1" fill="URL(http://x/y)" style="fill:url( javascript:alert(4))"/>'
              '<text x="1" y="2"><![CDATA[<img src=x onerror=alert(5)>]]></text>'
              '<use href=" JavaScript:alert(6)"/><foreignObject><img src="x" onerror="alert(7)"/></foreignObject></svg>')


def test_rendu_symbole_piege_neutralise(session, projet):
    """Un symbole déjà en base (entré avant les contrôles, ou importé) qui porte du HTML actif : le rendu réécrit
    son dessin depuis l'arbre, par liste blanche, au lieu d'en recopier le texte (l'éditeur l'insère par innerHTML)."""
    import xml.etree.ElementTree as ET

    from tableau.bibliotheque.controle import verifier_svg
    from tableau.schemas.rendu import rendre_page

    assert verifier_svg(CHARGE_SVG)
    s = _schema(session, projet)
    s["k1"].symbole.geometrie = CHARGE_SVG
    s["contact"].symbole.image_contacts = CHARGE_SVG
    session.flush()
    sc = calculer_schema(session, projet)
    for page in (s["p21"], s["p22"]):
        svg = rendre_page(page, sc, editeur=True)
        racine = ET.fromstring(svg)
        assert not any(a.lower().startswith("on") for el in racine.iter() for a in el.attrib)
        bas = svg.lower()
        for interdit in ("<img", "<?x", "<!--", "cdata", "javascript", "url(http", "foreignobject",
                         *(f"alert({k})" for k in (1, 2, 3, 4, 6, 7))):
            assert interdit not in bas, interdit
    assert '<line x1="5" y1="0" x2="5" y2="20"/>' in rendre_page(s["p21"], sc, editeur=True)
    assert "&lt;img src=x onerror=alert(5)&gt;" in rendre_page(s["p21"], sc, editeur=True)  # texte échappé, inerte


@pytest.mark.parametrize("direction", ["droite", "bas", "gauche", "haut"])
def test_textes_interruption_sans_chevauchement(session, projet, direction):
    """Clé et renvois d'une interruption, dans les 4 sens (0/90/180/270°) : chacun se lit à côté de la flèche,
    sans recouvrir l'autre, la flèche ni la liaison qui en part (défaut : flèche verticale, `+24VDC` et `/1.7`
    empilés l'un sur l'autre contre la liaison)."""
    import re
    import xml.etree.ElementTree as ET

    from tableau.schemas.rendu import LARGEUR_CARACTERE_MAX, boite_texte, rendre_page

    p1 = creer_page(session, projet, "1", "Alimentation", DOC)
    p2 = creer_page(session, projet, "2", "Commande pompe", DOC)
    ajouter_interruption(session, p1, "+24VDC", 357.5, 160, "gauche")
    ajouter_interruption(session, p1, "+24VDC", 360, 120, "droite")  # deux renvois : `/1.7 /1.8` sur la page 2
    i = ajouter_interruption(session, p2, "+24VDC", 172.5, 75, direction, tous_renvois=True)
    sc = calculer_schema(session, projet)
    assert len(sc.renvois_interruption[i.id]) == 2
    g = next(e for e in ET.fromstring(rendre_page(p2, sc, editeur=True)).iter()
             if e.get("data-type") == "interruption")
    tx, ty = (float(v) for v in re.findall(r"[-\d.]+", g.get("transform")))

    def boite(t, largeur):  # boîte sur la page, largeur par caractère en part de la taille
        b = boite_texte(float(t.get("x")), float(t.get("y")), t.text, 2.5 * largeur / 0.55, t.get("text-anchor"), tx, ty)
        return (b[0], ty + float(t.get("y")) - 2.5 * 0.85, b[2], ty + float(t.get("y")) + 2.5 * 0.25)

    textes = [e for e in g if e.tag.endswith("text")]
    cle = next(t for t in textes if t.get("class") == "pot")
    assert cle.text == "+24VDC"
    renvois = [t for t in textes if t.get("class") == "renvoi"]
    assert [t.text for t in renvois] == ["/1.7", "/1.8"]
    pts = [tuple(map(float, p.split(","))) for p in g.find("{*}polyline").get("points").split()]
    fleche = (tx + min(x for x, _ in pts), ty + min(y for _, y in pts), tx + max(x for x, _ in pts), ty + max(y for _, y in pts))
    bras = {"droite": (-10, 0), "gauche": (10, 0), "bas": (0, -10), "haut": (0, 10)}[direction]  # liaison qui arrive
    liaison = (min(tx, tx + bras[0]) - .2, min(ty, ty + bras[1]) - .2, max(tx, tx + bras[0]) + .2, max(ty, ty + bras[1]) + .2)
    boites = {"clé": boite(cle, LARGEUR_CARACTERE_MAX), "flèche": fleche, "liaison": liaison,
              **{f"renvoi {k}": boite(t, 0.55) for k, t in enumerate(renvois)}}

    def chevauchent(a, b):
        return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

    noms = list(boites)
    for k, a in enumerate(noms):
        for b in noms[k + 1:]:
            if {a, b} != {"flèche", "liaison"}:
                assert not chevauchent(boites[a], boites[b]), (direction, a, boites[a], b, boites[b])
    def ecart(a, b):  # distance entre deux boîtes
        return max(a[0] - b[2], b[0] - a[2], 0) + max(a[1] - b[3], b[1] - a[3], 0)

    # À côté du symbole : la clé contre la flèche, les renvois contre la clé ou la flèche.
    assert ecart(boites["clé"], fleche) < 3
    assert min(ecart(boites["renvoi 0"], fleche), ecart(boites["renvoi 0"], boites["clé"])) < 3
    if direction in ("bas", "haut"):  # flèche verticale : clé puis renvois sur une ligne, à la hauteur de la flèche
        assert {t.get("y") for t in textes} == {cle.get("y")}
        assert fleche[1] <= (boites["clé"][1] + boites["clé"][3]) / 2 <= fleche[3]
    else:  # flèche horizontale : la clé au-dessus de l'axe de la liaison, les renvois dessous
        assert boites["clé"][3] < ty < boites["renvoi 0"][1]


def test_exports_du_schema(session, projet):
    from tableau.db.depot_projets import moteur_projet
    from tableau.exports.contexte import contexte_schema
    from tableau.exports.moteur import exporter

    s = _schema(session, projet)
    definir_potentiel(session, s["p21"], 35, 60, tension="+24VDC", nature="DC", role="plus", section=1)
    ctx = contexte_schema(session, projet)
    plus = [(c["de"], c["vers"], c["couleur"]) for c in ctx["connexions"] if c["potentiel"] == "+24VDC =A1+S01-G1"]
    assert plus[:2] == [("=A1+S01-G1:+", "=A1+S01-K1:A1", "RD"), ("=A1+S01-K1:A1", "=A1+S01-X1:1", "RD")]
    premiere = ctx["connexions"][0]
    assert (premiere["page_de"], premiere["couleur_libelle"], premiere["section"]) == ("=A1+S01&EFS/21", "rouge", 1)
    assert ctx["extremites"][0] == {**ctx["extremites"][0], "ici": "=A1+S01-G1:+", "texte": "=A1+S01-K1:A1"}
    b1 = next(b for b in ctx["bornes"] if b["borne"] == "1")
    assert (b1["largeur_mm"], b1["designation"], b1["represente"]) == (5.2, "=A1+S01-X1:1", True)
    assert b1["destinations"] == "=A1+S01-G1:+, =A1+S01-K1:11, =A1+S01-K1:A1" and len(ctx["bornes"]) == 4
    gabarits = {g.code: g for g in moteur_projet(projet).standard.exports}
    nom, contenu = exporter(gabarits["liste-fils"], ctx, "csv")
    lignes = contenu.decode("utf-8-sig").splitlines()
    assert nom == "Fils_P1.csv" and lignes[1].startswith("1;;=A1+S01-G1:+;=A1+S01-K1:A1;+24VDC =A1+S01-G1;rouge;1")
    assert exporter(gabarits["etiquettes-bornes"], ctx)[1].decode("utf-8-sig").splitlines()[1] == "=A1+S01-X1;1;1;5,2"  # projet en français : virgule décimale
    nom_xlsx, _ = exporter(gabarits["liste-fils"], contexte_schema(session, projet, "+S01"), "xlsx")
    assert nom_xlsx == "Fils_P1+S01.xlsx"
    assert contexte_schema(session, projet, "+S02")["connexions"] == []
    # Filtre par aspect, pas par sous-chaîne : +S0 ne trouve pas +S01 ; +S01 garde ses niveaux inférieurs.
    vide = contexte_schema(session, projet, "+S0")
    assert vide["connexions"] == vide["bornes"] == vide["appareils"] == [] and vide["structure"]["reperes"] == []
    ajouter_appareil(session, projet, identifiant="-K9", structure="=A1+S01.R2", article="volta:RL-24-1W")
    ctx = contexte_schema(session, projet, "+S01=A1")
    assert "=A1+S01.R2-K9" in {a["repere"] for a in ctx["appareils"]} and len(ctx["appareils"]) == 4
    assert [r["texte"] for r in ctx["structure"]["reperes"]] == ["=A1", "+S01"]
    assert [a["repere"] for a in contexte_schema(session, projet, "+S01.R2")["appareils"]] == ["=A1+S01.R2-K9"]


def test_supprimer_un_appareil_represente(session, projet):
    from tableau.db.depot_projets import supprimer_appareil, supprimer_fonction

    s = _schema(session, projet)
    supprimer_fonction(session, _fonction(projet, "-X1", designation="1"))
    assert s["x1"] not in s["p21"].placements and [f.designation for f in _fonction(projet, "-X1").appareil.fonctions] == [None, "2", "3", "4"]
    k1 = s["k1"].fonction.appareil
    supprimer_appareil(session, k1)
    assert s["p21"].placements == [s["g1"]] and s["p22"].placements == []
    sc = calculer_schema(session, projet)
    assert sc.miroirs == {} and all("-K1" not in b.designation for b in sc.bornes.values())
