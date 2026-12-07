"""Schéma et macros, finitions comme EPLAN : lignes de liaison qui suivent un symbole déplacé, lignes coudées,
dérivations dessinées en T et double dérivation, groupes de formats de la numérotation des liaisons et écrasement
des désignations de borne, macros (macro de symbole dans la sélection de symboles, macro tournée, coordonnées par
variable, usage du bord, représentation d'implantation liée) ; XML, instantané, rendu, en ligne, API et CLI."""

from __future__ import annotations

import copy

import pytest
from sqlalchemy.orm.attributes import set_committed_value

from tableau.db.depot import ErreurDepot
from tableau.db.depot_boites_noires import poser_boite_noire, redimensionner
from tableau.db.depot_liaisons import numeroter_liaisons
from tableau.db.depot_schemas import (
    ajouter_liaison,
    calculer_schema,
    cibles_liaison,
    constats_lignes_liaison,
    definir_liaison,
    deplacer,
    dessiner_liaison,
    placer,
    regler_cibles,
    tourner,
)
from tableau.schemas.rendu import rendre_page

from .test_liaisons import G1P, X1, _connexion, _regle
from .test_schemas import _fonction, _schema, projet_demo

X3, X4 = "=A1+S01-X1:3", "=A1+S01-X1:4"
S01 = "=A1+S01"


@pytest.fixture
def projet(session):
    return projet_demo(session)


def _cles(sc) -> set[tuple[str, str]]:
    return {c.cle for c in sc.resultat.connexions}


def _bornes_3_4(session, projet, page):
    """-X1:3 : (150, 80) haut / (150, 90) bas ; -X1:4 : (180, 120) haut / (180, 130) bas."""
    a = placer(session, page, _fonction(projet, "-X1", designation="3"), 147.5, 80)
    b = placer(session, page, _fonction(projet, "-X1", designation="4"), 177.5, 120)
    return a, b


def _standard(projet, **liaisons):
    vs = projet.version_standard
    contenu = copy.deepcopy(vs.contenu)
    contenu["standard"]["liaisons"].update(liaisons)
    set_committed_value(vs, "contenu", contenu)


# --- lignes de liaison qui suivent, lignes coudées ---------------------------------------------------


def test_ligne_suit_le_symbole_deplace_et_tourne(session, projet):
    s = _schema(session, projet)
    p21 = s["p21"]
    _, x4 = _bornes_3_4(session, projet, p21)
    li = dessiner_liaison(session, p21, 150, 90, 180, 120)
    deplacer(session, x4, 187.5, 130)  # le port haut de -X1:4 passe en (190, 130)
    assert (li.x1, li.y1, li.x2, li.y2) == (150, 90, 190, 130)
    sc = calculer_schema(session, projet)
    assert (X3, X4) in _cles(sc) and not [c for c in sc.constats if c.regle == "schema.ligne_liaison"]
    # Tourné (variante C : 180°), le port « haut » est désormais en bas du symbole : le bout suit.
    from tableau.db.depot_schemas import position_port

    port = next(pt.nom for pt in x4.symbole.ports if pt.direction == "haut")
    tourner(session, x4, variante="C")
    assert (li.x2, li.y2) == position_port(x4, port) != (190, 130)
    assert (X3, X4) in _cles(calculer_schema(session, projet))
    # Un bout qui n'était sur aucun point ne bouge pas.
    libre = dessiner_liaison(session, p21, 150, 90, 250, 50)
    deplacer(session, x4, 177.5, 120)
    assert (libre.x2, libre.y2) == (250, 50)


def test_ligne_coudee(session, projet):
    s = _schema(session, projet)
    p21 = s["p21"]
    _, x4 = _bornes_3_4(session, projet, p21)
    li = dessiner_liaison(session, p21, 150, 90, 180, 120, points=[[150, 105], [180, 105]])
    assert li.points == [[150, 105], [180, 105]] and li.sommets == [(150, 90), (150, 105), (180, 105), (180, 120)]
    sc = calculer_schema(session, projet)
    assert (X3, X4) in _cles(sc)
    (seg,) = [sg for sg in sc.segments[p21.id] if sg.ligne == li.id]
    assert seg.coudes == ((150, 105), (180, 105)) and seg.contient(165, 105) and not seg.contient(165, 90)
    definir_liaison(session, p21, 165, 105, numero="W7")  # sur le tronçon du milieu
    assert _connexion(calculer_schema(session, projet), X3, X4).numero == "W7"
    svg = rendre_page(p21, calculer_schema(session, projet), editeur=True)
    assert '<polyline class="fil" points="150,90 150,105 180,105 180,120">' in svg and 'data-points="150,105 180,105"' in svg
    # Le symbole déplacé : le bout suit et le coude voisin garde l'équerre (tronçon vertical).
    deplacer(session, x4, 187.5, 120)
    assert li.sommets == [(150, 90), (150, 105), (190, 105), (190, 120)]
    # La ligne déplacée entière emmène ses coudes ; une ligne réduite à un point est refusée.
    deplacer(session, li, 160, 90)
    assert li.points == [[160, 105], [200, 105]]
    with pytest.raises(ErreurDepot, match="longueur nulle"):
        dessiner_liaison(session, p21, 150, 90, 150, 90, points=[[150, 90]])
    # Un coude posé sur un point de connexion est signalé (il ne le raccorde pas).
    dessiner_liaison(session, p21, 150, 90, 180, 120, points=[[35, 80], [180, 80]])
    assert "schema.ligne_sur_point" in [c.regle for c in constats_lignes_liaison(p21)]


def test_point_d_appareil_et_taille_de_boite(session, projet):
    s = _schema(session, projet)
    p21 = s["p21"]
    b = poser_boite_noire(session, p21, _fonction(projet, "-X1", designation="3"), 200, 150, "haut", largeur=20, hauteur=10)
    pa = b.points[-1]
    li = dessiner_liaison(session, p21, pa.x, pa.y, 250, 100)
    deplacer(session, b, 210, 150)
    assert (li.x1, li.y1) == (pa.x, pa.y)
    deplacer(session, pa, pa.x + 5, pa.y)
    assert (li.x1, li.y1) == (pa.x, pa.y)
    redimensionner(session, b, largeur=30)
    assert (li.x1, li.y1) == (pa.x, pa.y)


# --- dérivations ---------------------------------------------------------------------------------------


def test_t_dessine_en_t_selon_le_reglage(session, projet):
    s = _schema(session, projet)
    sc = calculer_schema(session, projet)
    svg = rendre_page(s["p21"], sc)
    assert 'class="noeud" cx="35" cy="65"' in svg and "noeud-t" not in svg.split("</style>")[-1]
    _standard(projet, noeuds="t")
    svg = rendre_page(s["p21"], calculer_schema(session, projet))
    assert 'class="noeud" cx="35" cy="65"' not in svg
    # T tourné de 270° : bras bas, haut, droite ; la barre est verticale, la jambe part à droite.
    assert '<path class="noeud-t" d="M35 66.4L35 63.6M35 65L36.4 65"/>' in svg
    # Le PDF et le DXF partent du même SVG.
    from tableau.exports.dxf import page_en_dxf

    doc = page_en_dxf(s["p21"], calculer_schema(session, projet))
    assert len(doc.modelspace().query("LINE[layer=='LIAISONS']")) > 0


def test_double_derivation(session, projet):
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import instantane
    from tableau.exports.xml_projet import exporter_xml

    s = _schema(session, projet)
    p21 = s["p21"]
    # -X1:3 au-dessus (port bas en 200, 90), -X1:4 dessous (port haut en 200, 120), interruptions à gauche et à droite.
    placer(session, p21, _fonction(projet, "-X1", designation="3"), 197.5, 80)
    placer(session, p21, _fonction(projet, "-X1", designation="4"), 197.5, 120)
    from tableau.db.depot_schemas import ajouter_interruption

    ajouter_interruption(session, p21, "DD", 180, 105, "droite")
    ajouter_interruption(session, p21, "DD2", 220, 105, "gauche")
    d = ajouter_liaison(session, p21, "double", 200, 105)
    from tableau.db.depot_schemas import points_graphiques

    assert {p.direction for p in points_graphiques(p21) if p.id[0] == "liaison" and p.id[1] == d.id} == {
        "haut", "bas", "gauche", "droite"}
    sc = calculer_schema(session, projet)
    assert sc.potentiel_point(next(pt.id for pt in _fonction(projet, "-X1", designation="3").points if pt.marquage == "2")) is \
        sc.potentiel_point(next(pt.id for pt in _fonction(projet, "-X1", designation="4").points if pt.marquage == "1"))
    with pytest.raises(ErreurDepot, match="3 bras distincts"):
        regler_cibles(session, d, "bas,droite")
    regler_cibles(session, d, "bas,droite,gauche")
    assert cibles_liaison(d) == ["bas", "droite", "gauche"]
    _standard(projet, noeuds="t")
    svg = rendre_page(p21, calculer_schema(session, projet))
    assert 'class="noeud" cx="200" cy="105"' in svg  # une double dérivation garde son point
    assert "double@200,105/0>bas,droite,gauche" in instantane(session, projet)["pages"]["=A1+S01&EFS/21"]["liaisons"]
    xml = exporter_xml(session, projet)
    assert b'type="double"' in xml
    importer_xml(session, xml, code="P2")
    copie = projet_par_code(session, projet.profil, "P2")
    from tableau.db.depot_schemas import pages

    assert [x.cibles for pg in pages(session, copie) for x in pg.liaisons if x.type == "double"] == ["bas,droite,gauche"]
    with pytest.raises(ErreurDepot, match="inconnu"):
        importer_xml(session, xml.replace(b'type="double"', b'type="triple"'), code="P3")


def test_xml_et_instantane_des_lignes_coudees(session, projet):
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import instantane
    from tableau.exports.xml_projet import exporter_xml

    s = _schema(session, projet)
    _bornes_3_4(session, projet, s["p21"])
    dessiner_liaison(session, s["p21"], 150, 90, 180, 120, points=[[150, 105], [180, 105]])
    page = instantane(session, projet)["pages"]["=A1+S01&EFS/21"]
    assert page["lignes_liaison"] == ["150,90/180,120/150,105;180,105"]
    xml = exporter_xml(session, projet)
    assert b'<sommet x="150.0" y="105.0"' in xml or b'<sommet x="150" y="105"' in xml
    importer_xml(session, xml, code="P2")
    copie = projet_par_code(session, projet.profil, "P2")
    assert instantane(session, copie)["pages"]["=A1+S01&EFS/21"]["lignes_liaison"] == page["lignes_liaison"]
    assert (X3, X4) in _cles(calculer_schema(session, copie))


# --- numérotation : groupes de formats, écrasement des bornes ------------------------------------------


def test_groupes_de_formats(session, projet):
    _schema(session, projet)
    _regle(projet, groupes=[{"portee": "bornes", "gabarit": "B{n}", "debut": 1},
                            {"portee": "appareil", "appareils": ["-G*"], "gabarit": "G{n}", "debut": 10}])
    numeroter_liaisons(session, projet)
    numeros = {c.cle: c.numero for c in calculer_schema(session, projet).resultat.connexions}
    # Vers la borne -X1:1 : groupe des bornes ; depuis -G1 : groupe de l'appareil ; le reste : format général.
    assert numeros[(G1P, "=A1+S01-K1:A1")] == "G10"
    assert numeros[("=A1+S01-K1:A1", X1)].startswith("B")
    assert numeros[("=A1+S01-G1:-", "=A1+S01-K1:A2")] == "G11"
    assert numeros[(X1, "=A1+S01-K1:11")].startswith("B")
    # Sans groupe qui la prenne, une liaison reçoit le format général (après les groupes).
    _regle(projet, groupes=[{"portee": "pe", "gabarit": "PE{n}"}])
    numeroter_liaisons(session, projet, "tout")
    assert all(c.numero.isdigit() for c in calculer_schema(session, projet).resultat.connexions if c.numero)


def test_groupe_pe_et_controle_des_formats():
    from tableau.standard.moteur import MoteurStandard
    from tableau.standard.schema import GroupeFormat, RegleNumerotationLiaisons

    with pytest.raises(ValueError, match="appareils"):
        GroupeFormat(portee="appareil")
    r = RegleNumerotationLiaisons(groupes=[GroupeFormat(portee="pe", gabarit="PE{n}")])
    assert [g.portee for g in r.formats()] == ["pe", "generale"]
    assert not RegleNumerotationLiaisons(type="potentiel").groupes and r.par_potentiel is False
    m = MoteurStandard.__new__(MoteurStandard)
    m.numerotation_liaisons = RegleNumerotationLiaisons(groupes=[GroupeFormat(portee="bornes", gabarit="{inconnu}")])
    from tableau.standard.moteur import _verifier_liaisons

    assert [c.regle for c in _verifier_liaisons(m)] == ["liaisons.gabarit"]


def test_ecraser_les_designations_de_borne(session, projet):
    _schema(session, projet)
    _regle(projet, ecraser_bornes=True, gabarit="W{n}")
    poses = numeroter_liaisons(session, projet)
    assert poses.bornes and poses.bornes[0][0] == X1
    nouvelle = poses.bornes[0][1]
    assert nouvelle.startswith("=A1+S01-X1:W")
    sc = calculer_schema(session, projet)
    assert any(c.numero == nouvelle.split(":")[1] for c in sc.resultat.connexions if nouvelle in c.cle)


# --- macros ------------------------------------------------------------------------------------------


MACROS = """
macros:
  - code: relais-tourne
    type: fenetre
    variables:
      - {nom: y_bobine, defaut: "20"}
    appareils:
      - {identifiant: "-K5", article: "volta:RL-24-1W"}
    variantes:
      - code: A
        placements:
          - {appareil: "-K5", fonction: bobine, x: 0, y: "{y_bobine}"}
        interruptions:
          - {cle: "TOURNE", x: 5, y: 10, direction: haut}
        liaisons:
          - {type: t, x: 5, y: 5}
        lignes_liaison:
          - {x1: 5, y1: 40, x2: 20, y2: 50, points: [[5, 50]]}
        cadre: {x: -5, y: 0, largeur: 30, hauteur: 60}
  - code: bobine-boite
    type: symbole
    appareils:
      - {identifiant: "-K9", definition: bobine}
    variantes:
      - code: A
        boites_noires:
          - appareil: "-K9"
            x: 0
            y: 0
            largeur: 20
            hauteur: 10
            points:
              - {designation: A1, cote: haut, position: 5}
              - {designation: A2, cote: bas, position: 15}
  - code: bobine-seule
    type: symbole
    appareils:
      - {identifiant: "-K9", article: "volta:RL-24-1W"}
    variantes:
      - code: A
        placements:
          - {appareil: "-K9", fonction: bobine, symbole: bobine, x: 0, y: 0, variante: B}
  - code: relais-et-implantation
    type: fenetre
    appareils:
      - {identifiant: "-K7", article: "volta:RL-24-1W"}
    variantes:
      - code: A
        placements:
          - {appareil: "-K7", fonction: bobine, x: 0, y: 0}
      - code: B
        representation: implantation
        appareils_implantation:
          - {appareil: "-K7", x: 10, y: 10}
"""


@pytest.fixture
def avec_macros(session, copie_demo):
    from tableau.db.depot_projets import creer_projet

    from .test_macros import _recharger
    from .test_projets import charger_demo

    profil = charger_demo(session, copie_demo)
    (copie_demo / "bibliotheque" / "macros" / "finitions.yaml").write_text(MACROS, encoding="utf-8")
    _recharger(session, profil, copie_demo)
    return creer_projet(session, "demo", "P1", "Projet un")


def test_macro_tournee_et_coordonnees_par_variable(session, avec_macros):
    from tableau.db.depot_macros import actualiser_insertion, inserer_macro
    from tableau.db.depot_schemas import creer_page

    p = avec_macros
    page = creer_page(session, p, "1", "Schéma", S01)
    r = inserer_macro(session, page, "relais-tourne", 100, 100, valeurs={"y_bobine": "30"})
    (k,) = page.placements
    assert (k.x, k.y, k.rotation) == (100, 130, 0)  # y donné par la variable
    page2 = creer_page(session, p, "2", "Tournée", S01)
    r = inserer_macro(session, page2, "relais-tourne", 100, 100, rotation=90)
    assert r.rotation == 90 and r.insertion.rotation == 90
    (k,) = page2.placements
    assert (k.x, k.y, k.rotation) == (80, 100, 90)  # (0, 20) tourné de 90° : (-20, 0)
    (i,) = page2.interruptions
    assert (i.x, i.y, i.direction) == (90, 105, "droite")
    (t,) = page2.liaisons
    assert (t.x, t.y, t.rotation) == (95, 105, 90)
    (li,) = page2.lignes_liaison
    assert li.sommets == [(60, 105), (50, 105), (50, 120)]
    with pytest.raises(ErreurDepot, match="rotation"):
        inserer_macro(session, page2, "relais-tourne", 0, 0, rotation=45)
    with pytest.raises(ErreurDepot, match="nombre attendu|valeur refusée"):
        inserer_macro(session, page2, "relais-tourne", 0, 0, valeurs={"y_bobine": "haut"})
    # La mise à jour repose le contenu tourné, au même endroit.
    rapport = actualiser_insertion(session, r.insertion, forcer=True)
    assert rapport.etat == "actualisee"
    (k,) = page2.placements
    assert (k.x, k.y, k.rotation) == (80, 100, 90)


def test_macro_de_symbole_dans_la_selection(session, avec_macros):
    from tableau.db.depot_macros import index_macros_symbole, macros_symbole_pour, poser_macro_symbole
    from tableau.db.depot_projets import ajouter_appareil
    from tableau.db.depot_schemas import creer_page

    p = avec_macros
    k1 = ajouter_appareil(session, p, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    bobine = next(f for f in k1.fonctions if f.nom == "bobine")
    index = index_macros_symbole(session, p)
    assert {m["code"] for m in index} == {"bobine-boite", "bobine-seule"}
    assert {m["code"] for m in macros_symbole_pour(session, bobine, index)} == {"bobine-boite", "bobine-seule"}
    page = creer_page(session, p, "1", "Schéma", S01)
    pl = poser_macro_symbole(session, page, bobine, "bobine-seule", 50, 50)
    assert (pl.symbole.code, pl.rotation, pl.fonction is bobine) == ("bobine", 270, True)
    assert len(p.appareils) == 1  # aucun appareil créé
    page2 = creer_page(session, p, "2", "Boîte", S01)
    b = poser_macro_symbole(session, page2, bobine, "bobine-boite", 50, 50, rotation=90)
    assert (b.x, b.y, b.largeur, b.hauteur) == (40, 50, 10, 20)
    assert sorted((pa.designation, pa.cote, pa.position) for pa in b.points) == [("A1", "droite", 5), ("A2", "gauche", 15)]
    with pytest.raises(ErreurDepot, match="pas une macro de symbole"):
        poser_macro_symbole(session, page2, bobine, "relais-tourne", 0, 0)


def test_macro_d_implantation_liee(session, avec_macros):
    from tableau.db.depot_implantation import ajouter_objet
    from tableau.db.depot_macros import actualiser_insertion, inserer_macro
    from tableau.db.depot_schemas import creer_page
    from tableau.db.instantane import instantane

    p = avec_macros
    schema = creer_page(session, p, "1", "Schéma", S01)
    r = inserer_macro(session, schema, "relais-et-implantation", 50, 50)
    assert r.variante == "A" and r.autres == [{"variante": "B", "representation": "implantation"}]
    assert r.en_dict()["autres_representations"] == r.autres
    (k7,) = r.appareils
    impl = creer_page(session, p, "2", "Implantation", S01, type_="implantation", echelle="1:5")
    ajouter_objet(session, impl, "plaque", 0, 0, largeur=400, hauteur=300)
    # Sans lien : la variante d'implantation est choisie par le type de page, et un autre appareil est créé.
    with pytest.raises(ErreurDepot, match="déjà posée"):
        inserer_macro(session, impl, "relais-et-implantation", 0, 0, variante="A", liee=r.insertion)
    rl = inserer_macro(session, impl, "relais-et-implantation", 100, 100, liee=r.insertion)
    assert rl.variante == "B" and rl.insertion.liee_a is r.insertion and rl.autres == []
    (q,) = impl.placements_implantation
    assert q.fonction.appareil is k7 and (q.x, q.y) == (110, 110)
    assert len(p.appareils) == 1
    assert "/liee" in instantane(session, p)["pages"]["=A1+S01/2"]["insertions"][0]
    # Une variante d'implantation ne va pas sur une page de schéma.
    with pytest.raises(ErreurDepot, match="pas une page d'implantation"):
        inserer_macro(session, schema, "relais-et-implantation", 0, 0, variante="B")
    # La mise à jour de l'insertion liée repose son objet sur le même appareil.
    actualiser_insertion(session, rl.insertion, forcer=True)
    (q,) = impl.placements_implantation
    assert q.fonction.appareil is k7 and len(p.appareils) == 1
    # Échange XML : le lien suit.
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.db.schemas import InsertionMacro
    from tableau.exports.xml_projet import exporter_xml

    xml = exporter_xml(session, p)
    assert b'liee="M1"' in xml
    importer_xml(session, xml, code="P2")
    copie = projet_par_code(session, p.profil, "P2")
    liees = [i for i in session.query(InsertionMacro).filter_by(projet_id=copie.id) if i.liee_a_id]
    assert len(liees) == 1 and liees[0].liee_a.variante == "A"


def test_usage_du_bord_de_macro(session, avec_macros):
    from tableau.db.depot_macros import controler_bords_macro, creer_macro_depuis_bords, modifier_bord_macro, poser_bord_macro
    from tableau.db.depot_projets import ajouter_appareil
    from tableau.db.depot_schemas import creer_page
    from tableau.regles import VERIFIABLES_EN_LIGNE

    p = avec_macros
    page = creer_page(session, p, "1", "Schéma", S01)
    k1 = ajouter_appareil(session, p, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    placer(session, page, next(f for f in k1.fonctions if f.nom == "bobine"), 50, 50)
    poser_bord_macro(session, page, 40, 40, 30, 40, "essai")
    ref = poser_bord_macro(session, page, 140, 40, 30, 40, "essai", usage="referencant")
    inconnu = poser_bord_macro(session, page, 240, 40, 30, 40, "absente", usage="referencant")
    m = creer_macro_depuis_bords(session, p, "essai")  # le bord référençant (même variante A) est ignoré
    assert [v["code"] for v in m["variantes"]] == ["A"]
    regles = [c.regle for c in controler_bords_macro(page)]
    assert regles.count("macro.bord_reference") == 1 and "macro.bord_double" not in regles
    assert "macro.bord_reference" in VERIFIABLES_EN_LIGNE
    poser_bord_macro(session, page, 300, 40, 20, 20, "relais-tourne", usage="referencant")  # macro du profil : connue
    assert [c.regle for c in controler_bords_macro(page)].count("macro.bord_reference") == 1
    modifier_bord_macro(session, ref, usage="definissant")
    assert "macro.bord_double" in [c.regle for c in controler_bords_macro(page)]
    with pytest.raises(ErreurDepot, match="usage"):
        modifier_bord_macro(session, inconnu, usage="autre")
    svg = rendre_page(page, calculer_schema(session, p), editeur=True)
    assert 'data-usage="referencant"' in svg and "bord-macro-ref" in svg


# --- API et ligne de commande ---------------------------------------------------------------------------


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        projet = projet_demo(s)
        sc = _schema(s, projet)
        _, x4 = _bornes_3_4(s, projet, sc["p21"])
        s.commit()
        ids = {"projet": str(projet.id), "p21": str(sc["p21"].id), "x4": str(x4.id)}
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    r = c.post(f"/pages/{ids['p21']}/lignes_liaison", json={"x1": 150, "y1": 90, "x2": 180, "y2": 120, "points": [[150, 105], [180, 105]]})
    assert r.status_code == 200, r.text
    ligne = r.json()["id"]
    assert c.patch(f"/placements/{ids['x4']}", json={"x": 187.5, "y": 120}).status_code == 200
    svg = c.get(f"/pages/{ids['p21']}.svg", params={"editeur": True}).text
    assert "150,90 150,105 190,105 190,120" in svg
    assert c.patch(f"/lignes_liaison/{ligne}", json={"points": []}).status_code == 200
    assert 'data-points=' not in c.get(f"/pages/{ids['p21']}.svg", params={"editeur": True}).text.split(ligne)[1].split("</g>")[0]
    assert c.post(f"/pages/{ids['p21']}/liaisons", json={"type": "double", "x": 300, "y": 150}).status_code == 200
    r = c.post(f"/projets/{ids['projet']}/numeroter-liaisons", json={"mode": "manquants"})
    assert r.status_code == 200 and r.json()["bornes"] == []
    schema = c.get(f"/projets/{ids['projet']}/schema").json()
    assert all("macros" in f for a in schema["appareils"] for f in a["fonctions"])
    r = c.post(f"/pages/{ids['p21']}/bords_macro", json={"x": 10, "y": 10, "largeur": 20, "hauteur": 20, "nom": "x",
                                                          "usage": "referencant"})
    assert r.status_code == 200
    assert c.get(f"/projets/{ids['projet']}/bords_macro").json()[0]["usage"] == "referencant"
    assert c.post(f"/pages/{ids['p21']}/macros", json={"code": "depart-relais", "x": 0, "y": 0, "rotation": "x"}).status_code == 422


def test_api_macros(fabrique, url_base, copie_demo):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    from tableau.db.depot_projets import creer_projet
    from tableau.db.depot_schemas import creer_page
    
    from .test_macros import _recharger
    from .test_projets import charger_demo

    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        profil = charger_demo(s, copie_demo)
        (copie_demo / "bibliotheque" / "macros" / "finitions.yaml").write_text(MACROS, encoding="utf-8")
        _recharger(s, profil, copie_demo)
        p = creer_projet(s, "demo", "P1", "Projet un")
        schema = creer_page(s, p, "1", "Schéma", S01)
        impl = creer_page(s, p, "2", "Implantation", S01, type_="implantation", echelle="1:5")
        s.commit()
        ids = {"schema": str(schema.id), "impl": str(impl.id), "projet": str(p.id)}
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    r = c.post(f"/pages/{ids['schema']}/macros", json={"code": "relais-et-implantation", "x": 50, "y": 50})
    assert r.status_code == 200 and r.json()["autres_representations"] == [{"variante": "B", "representation": "implantation"}]
    r2 = c.post(f"/pages/{ids['impl']}/macros", json={"code": "relais-et-implantation", "x": 10, "y": 10, "liee": r.json()["insertion"]})
    assert r2.status_code == 200 and r2.json()["liee"] == r.json()["insertion"]
    r3 = c.post(f"/pages/{ids['schema']}/macros", json={"code": "relais-tourne", "x": 100, "y": 100, "rotation": 180})
    assert r3.status_code == 200 and r3.json()["rotation"] == 180
    macros = c.get("/profils/demo/macros").json()
    assert next(m for m in macros if m["code"] == "relais-et-implantation")["variantes"][1]["representation"] == "implantation"
    sch = c.get(f"/projets/{ids['projet']}/schema").json()
    bobine = next(f for a in sch["appareils"] if a["identifiant"] == "-K7" for f in a["fonctions"] if f["nom"] == "bobine")
    assert {m["code"] for m in bobine["macros"]} == {"bobine-boite", "bobine-seule"}
    r4 = c.post(f"/pages/{ids['schema']}/placements", json={"fonction": bobine["id"], "x": 200, "y": 50, "macro": "bobine-seule"})
    assert r4.status_code == 200
    assert next(i for i in c.get(f"/projets/{ids['projet']}/insertions").json() if i["liee"])["liee"] == r.json()["insertion"]


def test_cli(tmp_path, capsys):
    from tableau.cli import main
    from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session

    url = f"sqlite:///{tmp_path / 'cli.db'}"
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:
        projet = projet_demo(s)
        sc = _schema(s, projet)
        _bornes_3_4(s, projet, sc["p21"])
        s.commit()
    capsys.readouterr()
    assert main([*db, "liaisons", "dessiner", "demo", "P1", "21", "150", "90", "180", "120", "--coude", "150,105",
                 "--coude", "180,105"]) == 0
    assert "(150, 90) → (150, 105) → (180, 105) → (180, 120)" in capsys.readouterr().out
    assert main([*db, "liaisons", "noeud", "demo", "P1", "21", "300", "150", "--type", "double",
                 "--cibles", "bas,droite,gauche"]) == 0
    assert "symbole de liaison double" in capsys.readouterr().out
    assert main([*db, "macro", "bord", "demo", "P1", "21", "10", "10", "20", "20", "absente", "--referencant"]) == 0
    assert "référençant" in capsys.readouterr().out
    assert main([*db, "macro", "inserer", "demo", "P1", "21", "200", "100", "depart-relais", "--rotation", "90"]) == 0
    assert "tournée de 90°" in capsys.readouterr().out


def test_point_de_definition_pose_sur_une_ligne_coudee(session, projet):
    """Revue 21/11 b (basse) : sans point de définition, `modifier_potentiel` en pose un sur la liaison même quand
    elle est coudée (milieu de son plus long tronçon), pas au milieu de ses deux bouts (hors du tracé)."""
    from tableau.db.depot_schemas import modifier_potentiel

    s = _schema(session, projet)
    p21 = s["p21"]
    _bornes_3_4(session, projet, p21)
    dessiner_liaison(session, p21, 150, 90, 180, 120, points=[[150, 100], [180, 100]])
    (d,) = modifier_potentiel(session, projet, X3, nom="P-coude")
    assert d.page is p21 and (d.x, d.y) == (165, 100)  # avant : (165, 105), milieu des bouts, hors de la ligne
    sc = calculer_schema(session, projet)
    (seg,) = [sg for sg in sc.segments[p21.id] if sg.contient(d.x, d.y)]
    assert sc.potentiel_segment[(p21.id, sc.segments[p21.id].index(seg))].nom == "P-coude"


def test_groupe_pe_reconnu_par_la_couleur_du_potentiel(session, projet):
    """Revue 21/11 b (basse) : le groupe de formats PE prend une liaison de terre, comme le type de potentiel PE
    d'EPLAN, même sans rôle saisi : potentiel vert-jaune (couleur PE du standard)."""
    from tableau.db.depot_schemas import modifier_potentiel

    _schema(session, projet)
    modifier_potentiel(session, projet, "-K1:A2", couleur="GNYE")
    _regle(projet, groupes=[{"portee": "pe", "gabarit": "PE{n}"}])
    numeroter_liaisons(session, projet, "tout")
    sc = calculer_schema(session, projet)
    numeros = {c.cle: c.numero for c in sc.resultat.connexions if c.numero}
    terre = {c.cle for c in sc.resultat.connexions if c.potentiel.couleur == "GNYE"}
    assert terre and all(numeros[k].startswith("PE") for k in terre)
    assert all(n.isdigit() for k, n in numeros.items() if k not in terre)
