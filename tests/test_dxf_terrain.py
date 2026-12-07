"""DXF et câbles de terrain, comme EPLAN : hauteur et angle des textes (saisis ou importés d'un DXF), surface remplie
d'une forme fermée, hachures (pleines et à motif), solides et cotes importés, import DXF sur une page de schéma,
fusion d'un projet XML dans un projet existant ; entrée d'un câble sur une vue de côté (paroi), câble qui passe par
plusieurs lieux de montage (longueur : parties intérieures routées + longueur extérieure). SQLite et PostgreSQL."""

from __future__ import annotations

import io

import ezdxf
import pytest

from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_dxf import importer_dxf
from tableau.db.depot_schemas import ajouter_objet, calculer_schema, creer_page, page_par_nom, regler_format
from tableau.db.depot_xml import fusionner_xml, importer_xml
from tableau.exports.dxf import exporter_dxf_page
from tableau.exports.xml_projet import exporter_xml
from tableau.schemas.rendu import rendre_page

from .test_xml_projet import _projet, demo  # noqa: F401  (fixture de la base de démonstration)


def _dxf(remplir) -> bytes:
    doc = ezdxf.new("R2010", setup=True)
    doc.header["$INSUNITS"] = 4  # mm
    remplir(doc, doc.modelspace())
    tampon = io.StringIO()
    doc.write(tampon)
    return tampon.getvalue().encode("utf-8")


@pytest.fixture
def plan(session):
    from tableau.db.depot_projets import creer_projet

    from .test_projets import charger_demo

    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Plan")
    return creer_page(session, p, "1", "Plan", type_="graphique")


# --- hauteur, angle, remplissage du dessin libre ----------------------------------------------------------


def test_texte_hauteur_angle_et_forme_remplie(plan, session):
    t = ajouter_objet(session, plan, "texte", 50, 60, "Repère", taille_texte=5, angle=90)
    r = ajouter_objet(session, plan, "rectangle", 10, 10, largeur=20, hauteur=10, rempli=True)
    assert (t.taille_texte, t.angle, r.rempli) == (5, 90, True)
    svg = rendre_page(plan, calculer_schema(session, plan.projet))
    assert 'style="font-size:5px"' in svg and 'transform="rotate(-90 50 60)"' in svg
    assert 'data-taille="5"' in svg and 'data-angle="90"' in svg and 'style="fill:#000"' in svg
    # Refus : hauteur d'une forme, remplissage d'une ligne ou d'une polyligne ouverte, hauteur nulle.
    with pytest.raises(ErreurDepot, match="texte ou une note"):
        ajouter_objet(session, plan, "rectangle", 0, 0, taille_texte=3)
    with pytest.raises(ErreurDepot, match="forme fermée"):
        ajouter_objet(session, plan, "ligne", 0, 0, x2=10, y2=0, rempli=True)
    with pytest.raises(ErreurDepot, match="forme fermée"):
        ajouter_objet(session, plan, "polyligne", 0, 0, points=[[10, 0], [10, 10]], rempli=True)
    with pytest.raises(ErreurDepot, match="hauteur"):
        ajouter_objet(session, plan, "texte", 0, 0, "x", taille_texte=0)
    # Réglage après coup ; l'angle est ramené dans [0, 360[, 0 : horizontal.
    regler_format(session, t, taille_texte=..., angle=450, rempli=..., inchange=...)
    assert (t.taille_texte, t.angle) == (5, 90)
    regler_format(session, t, taille_texte=None, angle=0, rempli=..., inchange=...)
    assert (t.taille_texte, t.angle) == (None, None)


def test_aller_retour_dxf_garde_hauteur_et_angle(plan, session):
    """Export DXF puis import : même hauteur, même angle (la hauteur des capitales vaut 0,7 × la taille)."""
    ajouter_objet(session, plan, "texte", 50, 60, "Tourné", taille_texte=5, angle=30)
    ajouter_objet(session, plan, "rectangle", 10, 10, largeur=20, hauteur=10, rempli=True)
    contenu = exporter_dxf_page(session, plan)
    cible = creer_page(session, plan.projet, "2", "Reprise", type_="graphique")
    r = importer_dxf(session, cible, contenu, 0, 297)
    t = next(o for o in cible.objets if o.contenu == "Tourné")
    assert t.taille_texte == pytest.approx(5, abs=1e-3) and t.angle == pytest.approx(30, abs=1e-3)
    assert (t.x, t.y) == pytest.approx((50, 60), abs=1e-3)
    assert r["hachures"] >= 1 and any(o.rempli and o.type == "polyligne" for o in cible.objets)


def test_import_hachures_solides_cotes_textes_alignes(plan, session):
    def remplir(doc, msp):
        h = msp.add_hatch()  # hachure à motif : ses lignes
        h.set_pattern_fill("ANSI31", scale=1)
        h.paths.add_polyline_path([(0, 0), (20, 0), (20, 20), (0, 20)], is_closed=True)
        msp.add_solid([(30, 0), (40, 0), (30, 10), (40, 10)])  # quadrilatère plein
        d = msp.add_linear_dim(base=(0, 30), p1=(0, 25), p2=(50, 25))
        d.render()
        msp.add_text("Centre", dxfattribs={"height": 7, "halign": 1, "align_point": (100, 0), "insert": (100, 0)})
        msp.add_mtext("Haut", dxfattribs={"insert": (100, 50), "char_height": 3.5, "attachment_point": 1, "rotation": 90})

    r = importer_dxf(session, plan, _dxf(remplir), 0, 200)
    assert r["non_gerees"] == {} and r["hachures"] == 1 and r["cotes"] == 1
    lignes = [o for o in plan.objets if o.type == "ligne"]
    assert len(lignes) > 10  # motif ANSI31 et lignes de la cote
    solide = next(o for o in plan.objets if o.rempli and len(o.points) == 3)
    assert sorted([[solide.x, solide.y], *solide.points]) == [[30, 190], [30, 200], [40, 190], [40, 200]]
    assert any(o.type == "texte" and o.contenu.isdigit() for o in plan.objets)  # texte de la cote
    centre = next(o for o in plan.objets if o.contenu == "Centre")
    # Alignement gardé (EPLAN) : le texte reste calé sur son point, centré.
    assert centre.taille_texte == pytest.approx(10) and centre.x == pytest.approx(100) and centre.alignement == "centre"
    haut = next(o for o in plan.objets if o.contenu == "Haut")
    assert haut.angle == 90 and haut.taille_texte == pytest.approx(5)


def test_import_sur_implantation_hauteur_a_l_echelle(session):
    from tableau.db.depot_projets import creer_projet

    from .test_projets import charger_demo

    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Plan")
    page = creer_page(session, p, "1", "Implantation", type_="implantation", echelle="1:10")
    importer_dxf(session, page, _dxf(lambda doc, msp: msp.add_text("Façade", dxfattribs={"height": 70})))
    t = next(o for o in page.objets if o.type == "texte")
    assert t.taille_texte == pytest.approx(10)  # 70 mm réels → 7 mm sur le papier au 1:10, / 0,7


def test_xml_et_macro_gardent_le_format(demo):  # noqa: F811
    p = _projet(demo)
    page = page_par_nom(demo, p, "=A1+S01/1")
    ajouter_objet(demo, page, "texte", 30, 40, "Grand", taille_texte=6, angle=45)
    ajouter_objet(demo, page, "cercle", 30, 40, largeur=4, rempli=True)
    xml = exporter_xml(demo, p)
    assert b'taille-texte="6"' in xml and b'angle="45"' in xml and b'rempli="true"' in xml
    importer_xml(demo, xml, "COPIE")
    q = _projet(demo, "COPIE")
    copie = page_par_nom(demo, q, "=A1+S01/1")
    assert any(o.contenu == "Grand" and (o.taille_texte, o.angle) == (6, 45) for o in copie.objets)
    assert any(o.type == "cercle" and o.rempli for o in copie.objets)


def test_api_objet(demo, fabrique):  # noqa: F811
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    page = str(page_par_nom(demo, _projet(demo), "=A1+S01/1").id)
    demo.commit()
    c = TestClient(creer_app(url, acteur="demo", ecriture=True))
    r = c.post(f"/pages/{page}/objets", json={"type": "texte", "x": 20, "y": 20, "contenu": "API", "taille_texte": 4,
                                              "angle": 15})
    assert r.status_code == 200, r.text
    ident = r.json()["id"]
    assert c.patch(f"/objets/{ident}", json={"angle": 30}).status_code == 200
    rep = c.patch(f"/objets/{ident}", json={"rempli": True})
    assert rep.status_code == 422 and "forme fermée" in rep.json()["detail"]
    with ouvrir_session(fabrique, "demo") as s:
        from tableau.db.schemas import ObjetGraphique

        o = s.get(ObjetGraphique, __import__("uuid").UUID(ident))
        assert (o.taille_texte, o.angle) == (4, 30)


# --- fusion d'un projet XML ------------------------------------------------------------------------------------


def test_fusion_dans_un_projet_vide(demo):  # noqa: F811
    """Fusionné dans un projet vide, le fichier donne le même projet que l'import (sans rapports ni révisions)."""
    from tableau.db.depot_projets import creer_projet

    p = _projet(demo)
    xml = exporter_xml(demo, p)
    cible = creer_projet(demo, "demo", "VIDE", "Vide")
    r = fusionner_xml(demo, cible, xml)
    assert r["ecrit"] and r["comptes"]["appareil"] == len(p.appareils) and not r["repris"].get("appareil")
    demo.commit()
    assert len(cible.appareils) == len(p.appareils)


def _dessin_seul(xml: bytes) -> bytes:
    """Le fichier du projet, ses pages réduites à leur dessin libre et sans macros insérées : fusionné dans le projet
    d'origine, il ne représente pas une fonction une seconde fois (la vérification en ligne le refuserait)."""
    import xml.etree.ElementTree as ET

    racine = ET.fromstring(xml)
    for page in racine.findall("pages/page"):
        for x in list(page):
            if x.tag not in ("nom", "proprietes", "contenu", "objet"):
                page.remove(x)
    for x in racine.findall("insertions"):
        racine.remove(x)
    return ET.tostring(racine, encoding="utf-8", xml_declaration=True)


def test_fusion_reprend_les_appareils_et_renumerote(demo):  # noqa: F811
    from sqlalchemy import func, select

    from tableau.db.schemas import Page

    p = _projet(demo)
    xml = _dessin_seul(exporter_xml(demo, p))
    n_pages = demo.scalar(select(func.count()).select_from(Page).where(Page.projet_id == p.id))
    n_appareils = len(p.appareils)
    with pytest.raises(ErreurDepot, match="déjà dans le projet"):  # défaut : une page de même nom refuse
        fusionner_xml(demo, p, xml)
    r = fusionner_xml(demo, p, xml, "ajouter", ecrire=False)
    assert not r["ecrit"] and r["repris"]["appareil"] == n_appareils
    r = fusionner_xml(demo, p, xml, "ajouter")
    demo.commit()
    assert len(p.appareils) == n_appareils, "même repère : même appareil"
    assert r["comptes"].get("appareil", 0) == 0 and r["comptes"].get("fonction", 0) == 0
    assert any(c["regle"] == "import.page_renumerotee" for c in r["constats"])
    apres = demo.scalar(select(func.count()).select_from(Page).where(Page.projet_id == p.id))
    assert apres == n_pages + r["comptes"]["page"] and r["repris"].get("page de rapport non reprise", 0) > 0
    with pytest.raises(ErreurDepot, match="refuser, ajouter, ecraser"):
        fusionner_xml(demo, p, xml, "remplacer")


def test_fusion_qui_ecrase_les_pages(demo):  # noqa: F811
    """`ecraser` : la page du projet de même nom est supprimée avec son contenu, celle du fichier prend sa place (même
    rang) ; le projet refusionné sur lui-même garde ses pages et ses appareils, chaque fonction représentée une fois."""
    from sqlalchemy import func, select

    from tableau.db.depot_schemas import nom_page, pages
    from tableau.db.schemas import Page, PlacementSymbole

    from tableau.db.verrous import verrous_du_projet

    p = _projet(demo)
    xml = exporter_xml(demo, p)
    for v in verrous_du_projet(demo, p):  # la page 3 verrouillée par paul : la fusion qui l'écrase serait refusée
        demo.delete(v)
    demo.flush()
    avant = [nom_page(x) for x in pages(demo, p)]
    n_symboles = demo.scalar(select(func.count()).select_from(PlacementSymbole).join(Page).where(Page.projet_id == p.id))
    n_appareils = len(p.appareils)
    r = fusionner_xml(demo, p, xml, "ecraser")
    demo.commit()
    ecrasees = [c["objet"] for c in r["constats"] if c["regle"] == "import.page_ecrasee"]
    assert ecrasees and len(ecrasees) == r["comptes"]["page"]
    assert [nom_page(x) for x in pages(demo, p)] == avant and len(p.appareils) == n_appareils
    assert demo.scalar(select(func.count()).select_from(PlacementSymbole).join(Page).where(Page.projet_id == p.id)) == n_symboles


def test_fusion_cli_api(demo, fabrique, tmp_path, capsys):  # noqa: F811
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.cli import main
    from tableau.db.depot_projets import creer_projet

    p = _projet(demo)
    xml = _dessin_seul(exporter_xml(demo, p))
    creer_projet(demo, "demo", "CIBLE", "Cible")
    cible = str(_projet(demo, "CIBLE").id)
    demo.commit()
    fichier = tmp_path / "demo.xml"
    fichier.write_bytes(xml)
    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    db = ["--db", url, "--acteur", "demo"]
    assert main([*db, "projet", "fusionner-xml", "demo", "CIBLE", str(fichier), "--simuler"]) == 0
    assert "simulation" in capsys.readouterr().out
    assert main([*db, "projet", "fusionner-xml", "demo", "CIBLE", str(fichier)]) == 0
    assert "fusionné" in capsys.readouterr().out
    assert main([*db, "projet", "fusionner-xml", "demo", "CIBLE", str(fichier)]) == 1
    assert "déjà dans le projet" in capsys.readouterr().err
    c = TestClient(creer_app(url, acteur="demo", ecriture=True))
    entete = {"content-type": "application/xml"}
    r = c.post(f"/projets/{cible}/projet.xml", params={"pages_existantes": "ajouter", "simuler": True}, content=xml,
               headers=entete)
    assert r.status_code == 200 and r.json()["ecrit"] is False and r.json()["repris"]["appareil"] == len(p.appareils)
    assert c.post(f"/projets/{cible}/projet.xml", content=xml, headers=entete).status_code == 422


# --- câbles vers le terrain : paroi, plusieurs lieux de montage ------------------------------------------------


from .test_pro_panel_finitions import pr  # noqa: E402, F401  (fixture : coffret +S01 implanté et routable)


def _vers_le_terrain(session, pr):
    from tableau.db.depot_projets import modifier_appareil

    from .test_pro_panel_finitions import _cable

    w1 = _cable(session, pr)
    k1 = next(a for a in pr["projet"].appareils if a.identifiant == "-K1")
    modifier_appareil(session, k1, structure="=A1+FELD")  # -K1 sur le terrain : -W1 sort de l'armoire
    return w1


def test_entree_sur_une_vue_de_cote(pr, session):  # noqa: F811
    """Entrée de câble posée sur la vue de côté gauche : sur la paroi, à la profondeur et la hauteur lues sur la vue."""
    from tableau.db.depot_3d import PAROI, construire
    from tableau.db.depot_cables import modifier_cable
    from tableau.db.depot_implantation import ajouter_objet as poser
    from tableau.db.depot_routage import entrees, longueur_m, router

    w1 = _vers_le_terrain(session, pr)
    cote = creer_page(session, pr["projet"], "32", "Côté gauche", "=A1+S01", type_="implantation", echelle="1:5",
                      vue="gauche")
    a = poser(session, cote, "armoire", 0, 0, largeur=250, hauteur=800)
    e = poser(session, cote, "entree_cable", 90, 190)  # centre (100, 200) : 100 mm du fond, 600 mm du bas
    modifier_cable(session, w1, entree=e.designation, longueur_exterieure=5)
    m = construire(session, pr["face"])
    assert m.entrees[e.designation] == (PAROI, a.hauteur - 200, 100)
    (c,) = entrees(session, pr["face"]).cables
    assert c.entree == e.designation and c.b.position == (PAROI, 600, 100)
    r = router(session, pr["face"])
    (x,) = r.cables
    assert x["statut"] == "route", x
    assert w1.proprietes["longueur"] == round(longueur_m(x["longueur"]) + 5, 3)
    # Côté droit : la paroi de droite, l'avant à gauche du dessin.
    droite = creer_page(session, pr["projet"], "33", "Côté droit", "=A1+S01", type_="implantation", echelle="1:5",
                        vue="droite")
    poser(session, droite, "armoire", 0, 0, largeur=250, hauteur=800)
    e2 = poser(session, droite, "entree_cable", 40, 690)  # centre (50, 700) : 200 mm du fond
    assert construire(session, pr["face"]).entrees[e2.designation] == (m.armoire.largeur - PAROI, 100, 200)


def test_cable_par_plusieurs_lieux_de_montage(pr, session):  # noqa: F811
    """-W1 sort de +S01 par EC1, traverse le coffret de passage +S02 (EC2 → EC3) et va au terrain : la longueur est la
    somme des parties intérieures routées plus la longueur extérieure, écrite une fois toutes les parties routées."""
    from tableau.db.depot_cables import modifier_cable
    from tableau.db.depot_implantation import ajouter_objet as poser
    from tableau.db.depot_routage import controler_routage, longueur_m, router

    w1 = _vers_le_terrain(session, pr)
    e1 = poser(session, pr["face"], "entree_cable", 90, 340)
    passage = creer_page(session, pr["projet"], "41", "Passage", "=A1+S02", type_="implantation", echelle="1:5")
    poser(session, passage, "armoire", 0, 0, largeur=600, hauteur=800)
    poser(session, passage, "goulotte", 50, 300, longueur=500)
    e2 = poser(session, passage, "entree_cable", 40, 310)
    e3 = poser(session, passage, "entree_cable", 540, 310)
    with pytest.raises(ErreurDepot, match="deux fois"):
        modifier_cable(session, w1, entree=f"{e1.designation};{e1.designation}")
    modifier_cable(session, w1, entree=f"{e1.designation}; {e2.designation} ;{e3.designation}", longueur_exterieure=30)
    assert w1.proprietes["entree_armoire"] == f"{e1.designation};{e2.designation};{e3.designation}"
    r1 = router(session, pr["face"])
    (x1,) = r1.cables
    assert x1["statut"] == "route" and x1["entree"] == e1.designation
    assert x1["longueur_proposee"] == "partiel" and "longueur" not in w1.proprietes  # +S02 pas encore routé
    r2 = router(session, passage)
    (x2,) = r2.cables
    assert x2["statut"] == "route" and x2["entree"] == f"{e2.designation};{e3.designation}"
    assert (x2["de"], x2["vers"]) == (e2.designation, e3.designation) and x2["reserve_de"] == x2["reserve_vers"] == 0
    assert x2["longueur"] == 560  # 500 mm le long de la goulotte, 2 × 30 mm de la paroi du fond à son axe
    assert x2["longueur_proposee"] == "ecrite"
    assert w1.proprietes["longueur"] == round(longueur_m(x1["longueur"] + x2["longueur"]) + 30, 3)
    # Longueur saisie à la main trop courte : signalée une fois.
    from tableau.db.depot_cables import regler_longueur

    regler_longueur(session, w1, 1)
    ecarts = [k for k in controler_routage(session, pr["projet"]) if k.regle == "implantation.longueur_cable"]
    assert len(ecarts) == 1
