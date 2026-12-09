"""Pro Panel, finitions (comme EPLAN Pro Panel) : export STEP relu par un vrai noyau (OpenCASCADE, si installé), câbles
routés en entier (faisceau, diamètre dans le remplissage, longueur proposée), zones interdites au perçage (Sperrflächen),
contours libres de découpe (gabarits et découpes posées à la main ; DXF, CSV), usinages sur les pages d'implantation 2D
et plan de perçage dessiné dans le rapport (PDF) ; API, ligne de commande, échange XML, instantané, macros, vérification
en ligne, droits et verrous (SQLite et PostgreSQL)."""

from __future__ import annotations

import csv
import importlib.util
import io
import math

import pytest

from tableau.bibliotheque.schema import Percage, UsinageGabarit
from tableau.db.depot import ErreurDepot
from tableau.db.depot_implantation import ajouter_objet, redimensionner, regler_decoupe, tourner
from tableau.db.depot_usinage import calculer, controles, lire, pour_page
from tableau.exports.usinage import exporter_csv, exporter_dxf, plan_svg
from tableau.regles import CATALOGUE, VERIFIABLES_EN_LIGNE
from tableau.schemas.geometrie import lire_contour

from .test_pro_panel_usinage import _implantation as implantation_usinage
from .test_pro_panel_usinage import _piece, _regles
from .test_schemas import projet_demo
from .test_xml_projet import demo  # noqa: F401  (fixture : la base de démonstration complète)


def rendre_page(session, page) -> str:
    """Page rendue en SVG (rendu d'impression), comme l'export PDF."""
    from tableau.db.depot_schemas import calculer_schema
    from tableau.schemas.rendu import rendre_page as rendre

    return rendre(page, calculer_schema(session, page.projet))

S01 = "=A1+S01"
OCP_ABSENT = importlib.util.find_spec("OCP") is None


@pytest.fixture
def pu(session):
    projet = projet_demo(session)
    return {"projet": projet, **implantation_usinage(session, projet)}


# --- export STEP relu par OpenCASCADE ---------------------------------------------------------------------------------


def _boites_attendues(s: dict) -> list[tuple[tuple[float, ...], float]]:
    """Boîtes (x0, y0, z0, x1, y1, z1) et volumes attendus de chaque solide de l'export : cinq parois de l'armoire,
    puis un pavé par élément de la scène (cotes ramenées à 0,01 mm au moins, comme l'écriture STEP)."""
    sortie = []
    a = s["armoire"]
    if a:
        w, h, d, e = a["largeur"], a["hauteur"], a["profondeur"], a["paroi"]
        for coin, taille in (((0, 0, 0), (w, h, e)), ((0, 0, 0), (e, h, d)), ((w - e, 0, 0), (e, h, d)),
                             ((0, h - e, 0), (w, e, d)), ((0, 0, 0), (w, e, d))):
            sortie.append((coin, taille))
    for x in s["elements"]:
        if x["type"] != "armoire":
            sortie.append(((x["x"], x["y"], x["z"]), (x["largeur"], x["hauteur"], x["profondeur"])))
    boites = []
    for coin, taille in sortie:
        t = [max(float(c), 0.01) for c in taille]
        boites.append((tuple(round(v, 2) for v in (*coin, *(coin[i] + t[i] for i in range(3)))), t[0] * t[1] * t[2]))
    return boites


def lire_step_occ(chemin: str) -> list[tuple[bool, float, tuple[float, ...]]]:
    """STEP lu par OpenCASCADE (STEPControl_Reader) : pour chaque solide, sa validité (BRepCheck_Analyzer), son
    volume et sa boîte englobante (mm)."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    lecteur = STEPControl_Reader()
    assert lecteur.ReadFile(chemin) == IFSelect_RetDone
    assert lecteur.TransferRoots() >= 1
    forme = lecteur.OneShape()
    sortie = []
    ex = TopExp_Explorer(forme, TopAbs_SOLID)
    while ex.More():
        solide = TopoDS.Solid(ex.Current())
        props = GProp_GProps()
        BRepGProp.VolumeProperties_s(solide, props)
        boite = Bnd_Box()
        BRepBndLib.Add_s(solide, boite)
        boite.SetGap(0)
        mn, mx = boite.CornerMin(), boite.CornerMax()
        sortie.append((BRepCheck_Analyzer(solide).IsValid(), props.Mass(),
                       tuple(round(v, 2) for v in (mn.X(), mn.Y(), mn.Z(), mx.X(), mx.Y(), mx.Z()))))
        ex.Next()
    return sortie


@pytest.mark.skipif(OCP_ABSENT, reason="OpenCASCADE (OCP) absent : uv sync (groupe dev) ou extra `step`")
def test_step_occ_demo(demo, tmp_path):  # noqa: F811
    """Le STEP de l'armoire de la démonstration (page 7), relu par OpenCASCADE : chaque solide est valide, et volumes et
    boîtes englobantes sont ceux des pavés de la scène (porte fermée, armoire en cinq parois)."""
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_3d import scene
    from tableau.db.depot_implantation import pages_implantation
    from tableau.db.depot_projets import projet_par_code
    from tableau.exports.step import exporter_step

    projet = projet_par_code(demo, profil_par_code(demo, "demo"), "DEMO")
    face = next(p for p in pages_implantation(demo, projet) if p.numero == "7")
    sc = scene(demo, face)
    chemin = tmp_path / "armoire.step"
    chemin.write_bytes(exporter_step(sc, chemin.name))
    lus = lire_step_occ(str(chemin))
    attendus = _boites_attendues(sc)
    assert len(lus) == len(attendus) > 30
    assert all(valide for valide, _v, _b in lus), "solide invalide (BRepCheck_Analyzer)"
    assert sorted(b for _ok, _v, b in lus) == sorted(b for b, _v in attendus)
    for (_ok, volume, boite) in lus:
        attendu = next(v for b, v in attendus if b == boite)
        assert math.isclose(volume, attendu, rel_tol=1e-6), boite


# --- contours libres ------------------------------------------------------------------------------------------------


def test_contour_libre_lecture():
    assert lire_contour("0,0; 100,0; 50,80") == [(0, 0), (100, 0), (50, 80)]
    assert lire_contour("0 0; 12,5 0; 5 8") == [(0, 0), (12.5, 0), (5, 8)]
    assert lire_contour([[0, 0], [10, 0], [10, 10], [0, 0]]) == [(0, 0), (10, 0), (10, 10)]  # fermé : non répété
    for mauvais, motif in (("0,0; 1,1", "trois sommets"), ("0,0; 1,0; 2,0", "aire nulle"),
                           ("0,0; 1,0; 1,0; 0,1", "confondus"), ("0,0; 20,0; 0,10; 10,20", "se croisent"),
                           ("0,0; a,1; 1,1", "numériques"), ("0;0;1", "illisible")):
        with pytest.raises(ValueError, match=motif):
            lire_contour(mauvais)


def test_contour_libre_dans_un_gabarit(pu, session):
    g = UsinageGabarit(type="decoupe_contour", x=10, y=5, points=[[0, 0], [30, 0], [15, 20]])
    assert g.points == [(0, 0), (30, 0), (15, 20)]
    with pytest.raises(ValueError, match="points"):
        UsinageGabarit(type="decoupe_contour")
    with pytest.raises(ValueError, match="points"):
        UsinageGabarit(type="trou", diametre=4, points=[[0, 0], [1, 0], [0, 1]])
    with pytest.raises(ValueError, match="se croisent"):
        UsinageGabarit(type="decoupe_contour", points=[[0, 0], [20, 0], [0, 10], [10, 20]])
    # Alimentation -G2 (65 × 125 en (300, 500) sur la face) : un triangle de plus, depuis le point (10, 5).
    art = pu["g2"].fonction.articles[0].article
    art.percage = Percage.model_validate({"usinages": [*art.percage["usinages"], g.model_dump()]}).model_dump()
    session.flush()
    (u,) = [x for x in _piece(calculer(session, pu["face"]), "P1").usinages if x.type == "decoupe_contour"]
    # Repère de la plaque (coin bas gauche en (35, 765) de la page) : coin bas gauche de -G2 en (265, 140).
    assert u.points == [(275, 145), (305, 145), (290, 165)] and (u.x, u.y) == (290, 155) and u.cote() == "30 × 20"
    # Tourné de 90° (sens trigonométrique) avec l'appareil.
    tourner(session, pu["g2"], 90)
    (u,) = [x for x in _piece(calculer(session, pu["face"]), "P1").usinages if x.type == "decoupe_contour"]
    xs, ys = [p[0] for p in u.points], [p[1] for p in u.points]
    assert (max(xs) - min(xs), max(ys) - min(ys)) == (20, 30)


def test_decoupe_en_contour_posee_a_la_main(pu, session):
    porte = pu["porte"]
    d = ajouter_objet(session, porte, "decoupe", 200, 300, forme="contour", points="10,5; 150,5; 150,65; 110,95; 10,95")
    # La découpe est la boîte de ses sommets ; les sommets sont gardés depuis son coin haut gauche.
    assert (d.x, d.y, d.largeur, d.hauteur) == (210, 305, 140, 90)
    assert d.proprietes == {"forme": "contour", "points": [[0, 0], [140, 0], [140, 60], [100, 90], [0, 90]]}
    with pytest.raises(ErreurDepot, match="se croisent"):
        ajouter_objet(session, porte, "decoupe", 0, 0, forme="contour", points="0,0; 20,0; 0,10; 10,20")
    with pytest.raises(ErreurDepot, match="points"):
        ajouter_objet(session, porte, "decoupe", 0, 0, largeur=10, hauteur=10, points="0,0; 1,0; 0,1")
    t1 = _piece(calculer(session, porte), "T1")
    (u,) = [x for x in t1.usinages if x.type == "decoupe_contour"]
    # Repère de la porte : origine en bas à gauche, y vers le haut (porte 800 de haut).
    assert u.points == [(210, 495), (350, 495), (350, 435), (310, 405), (210, 405)] and u.origine == "manuel"
    assert controles(calculer(session, porte)) == []
    # Exports : DXF (LWPOLYLINE fermée sur DECOUPES), CSV (sommets), plan de perçage (tracé du contour).
    import ezdxf

    doc = ezdxf.read(io.StringIO(exporter_dxf(calculer(session, porte), "T1").decode()))
    (pl,) = [e for e in doc.modelspace().query("LWPOLYLINE") if e.dxf.layer == "DECOUPES"]
    assert pl.closed and [tuple(p) for p in pl.get_points("xy")] == u.points
    lignes = list(csv.DictReader(io.StringIO(exporter_csv(calculer(session, porte), "T1").decode()), delimiter=";"))
    x = next(r for r in lignes if r["type"] == "decoupe_contour")
    assert (x["largeur"], x["hauteur"], x["sommets"]) == ("140", "90", "210 495|350 495|350 435|310 405|210 405")
    assert next(r for r in lignes if r["type"] == "decoupe_ronde")["sommets"] == ""
    svg = plan_svg(calculer(session, porte), "T1")
    assert 'data-type="decoupe_contour"' in svg and ">405<" in svg  # coté par ses sommets
    # Sur la page 2D : le polygone de la découpe.
    page_svg = rendre_page(session, porte)
    assert 'data-forme="contour"' in page_svg and "M210 305L350 305L350 365L310 395L210 395Z" in page_svg
    # Redimensionnée : ses sommets suivent la boîte ; revenue rectangulaire, elle les perd.
    redimensionner(session, d, largeur=70, hauteur=45)
    assert d.proprietes["points"] == [[0, 0], [70, 0], [70, 30], [50, 45], [0, 45]]
    regler_decoupe(session, d, points="0,0; 20,0; 0,20")
    assert (d.largeur, d.hauteur, d.proprietes["points"]) == (20, 20, [[0, 0], [20, 0], [0, 20]])
    regler_decoupe(session, d, "rectangulaire")
    assert d.proprietes == {} and [x.type for x in _piece(calculer(session, porte), "T1").usinages].count("decoupe_contour") == 0
    regler_decoupe(session, d, "contour")  # sans sommets : son rectangle
    assert d.proprietes["points"] == [[0, 0], [20, 0], [20, 20], [0, 20]]


# --- zones interdites au perçage --------------------------------------------------------------------------------------


def test_zone_interdite_posee_a_la_main(pu, session):
    porte, face = pu["porte"], pu["face"]
    # Zone sur la porte, sous le voyant -P1 (découpe Ø 22,5 centrée en (115, 115) de la page).
    z = ajouter_objet(session, porte, "zone_interdite", 90, 90, largeur=200, hauteur=60)
    assert (z.designation, z.article) == ("Z1", None)
    with pytest.raises(ErreurDepot, match="pas d'article"):
        ajouter_objet(session, porte, "zone_interdite", 0, 0, largeur=10, hauteur=10, article="acme:GT-40x60")
    with pytest.raises(ErreurDepot, match="largeur et hauteur"):
        ajouter_objet(session, porte, "zone_interdite", 0, 0)
    r = calculer(session, porte)
    (zone,) = _piece(r, "T1").zones
    assert (zone.x0, zone.y0, zone.x1, zone.y1, zone.source, zone.origine) == (90, 650, 290, 710, "Z1", "manuel")
    assert _regles(controles(r), "implantation.usinage_zone_interdite") == [
        "découpe ronde Ø 22.5 de -P1 dans la zone interdite au perçage Z1 de la porte T1"]
    (c,) = [x for x in controles(r) if x.regle == "implantation.usinage_zone_interdite"]
    assert c.texte("de") == "Rundausbruch Ø 22,5 von -P1 in der Sperrfläche Z1: Tür T1"  # virgule décimale
    assert c.texte("en") == "round cut-out Ø 22.5 of -P1 in the restricted area Z1 of the door T1"
    # Juste à côté (le cercle ne l'entame pas) : rien.
    z.y = 127
    session.flush()
    assert not _regles(controles(calculer(session, porte)), "implantation.usinage_zone_interdite")
    z.y = 90
    # Sur une plaque : les taraudages de -G2 (M4 en (272,5, 147,5) du repère de la plaque…).
    ajouter_objet(session, face, "zone_interdite", 300, 600, largeur=20, hauteur=20)
    assert len(_regles(controles(calculer(session, face)), "implantation.usinage_zone_interdite")) == 2
    # Lue (API, éditeur), sur le plan de perçage (hachurée, nommée) et la page 2D ; pas dans la liste des objets.
    assert lire(session, porte)["pieces"][1]["zones"] == [
        {"x": 90, "y": 650, "largeur": 200, "hauteur": 60, "source": "Z1", "origine": "manuel", "objet": str(z.id), "nom": None}]
    svg = plan_svg(calculer(session, porte), "T1")
    assert 'class="zone-interdite"' in svg and 'data-source="Z1"' in svg and "hachure-zone" in svg
    from tableau.db.depot_implantation import lignes as lignes_implantation
    page_svg = rendre_page(session, porte)
    assert 'class="zone_interdite"' in page_svg and "hachure-zone-interdite" in page_svg
    _appareils, objets = lignes_implantation(session, pu["projet"], lambda _r: True, {}, "fr", "fr")
    assert all(o["type"] != "zone_interdite" for o in objets)
    # Dans le contrôle de l'implantation et la vérification en ligne.
    from tableau.db.depot_implantation import controler_implantation
    from tableau.db.en_ligne import constats_locaux

    assert _regles(controler_implantation(session, pu["projet"]), "implantation.usinage_zone_interdite")
    assert _regles(constats_locaux(session, pu["projet"], [], [porte]), "implantation.usinage_zone_interdite")


def test_zone_interdite_d_un_gabarit(pu, session):
    """Zone portée par le gabarit d'un article : elle tourne avec l'appareil ; ses propres usinages y sont admis."""
    with pytest.raises(ValueError, match="un usinage ou une zone"):
        Percage.model_validate({"usinages": []})
    assert Percage.model_validate({"zones": [{"largeur": 10, "hauteur": 5}]}).zones[0].x == 0
    # -G2 (65 × 125) : zone de ventilation sous l'appareil, de son coin bas gauche, qui couvre ses taraudages.
    art = pu["g2"].fonction.articles[0].article
    art.percage = Percage.model_validate({**art.percage, "zones": [{"x": 0, "y": 0, "largeur": 65, "hauteur": 125,
                                                                     "nom": "ventilation"}]}).model_dump()
    session.flush()
    r = calculer(session, pu["face"])
    (z,) = _piece(r, "P1").zones
    assert (z.x0, z.y0, z.x1, z.y1, z.source, z.origine, z.nom) == (265, 140, 330, 265, "-G2", "gabarit", "ventilation")
    assert not _regles(controles(r), "implantation.usinage_zone_interdite")  # ses propres taraudages
    # Une goulotte posée dessous : ses trous tombent dans la zone ; sans découpe de remplacement (`ersatz: false`), le
    # contrôle les signale (avec, ils sont déplacés hors de la zone : Pro Panel, suite).
    g = ajouter_objet(session, pu["face"], "goulotte", 280, 550, longueur=60, article="acme:GT-40x60")
    g.article.percage = {**g.article.percage, "ersatz": False}
    session.flush()
    assert _regles(controles(calculer(session, pu["face"])), "implantation.usinage_zone_interdite")
    tourner(session, pu["g2"], 90)
    (z,) = _piece(calculer(session, pu["face"]), "P1").zones
    assert (z.x1 - z.x0, z.y1 - z.y0) == (125, 65)
    # En 2D : la zone du gabarit hachurée et ses usinages par-dessus l'appareil.
    page_svg = rendre_page(session, pu["face"])
    assert 'class="zone-gabarit" data-source="-G2"' in page_svg
    plan = plan_svg(calculer(session, pu["face"]), "P1")
    assert ">ventilation<" in plan


# --- usinages sur la page 2D, plan de perçage dessiné --------------------------------------------------------------------


def test_usinages_sur_la_page_2d(pu, session):
    usinages, zones = pour_page(session, pu["face"])
    assert sorted(u.source for u in usinages) == ["-G2"] * 4 + ["G1"] * 3 + ["R1"] * 3 and zones == []
    g2 = sorted(u.sur_page[:2] for u in usinages if u.source == "-G2")  # position sur la page (y vers le bas)
    q = pu["g2"]
    assert g2 == sorted((q.x + dx, q.y + dy) for dx in (7.5, 57.5) for dy in (7.5, 117.5))
    svg = rendre_page(session, pu["face"])
    assert '<g class="usinages" data-usinages="10">' in svg
    assert svg.count('class="usinage taraudage"') == 7 and svg.count('class="usinage trou"') == 3
    porte = rendre_page(session, pu["porte"])
    assert 'class="usinage decoupe_ronde" data-type="decoupe_ronde" data-source="-P1"' in porte
    # Une découpe posée à la main reste l'objet : pas dessinée deux fois.
    ajouter_objet(session, pu["porte"], "decoupe", 250, 600, largeur=92, hauteur=92)
    assert rendre_page(session, pu["porte"]).count('data-type="decoupe_rectangulaire"') == 0


def test_plan_de_percage_dessine_dans_le_rapport(pu, session):
    from tableau.db.depot_rapports import ajouter_rapport, generer
    ajouter_objet(session, pu["porte"], "zone_interdite", 300, 300, largeur=100, hauteur=40)
    r = ajouter_rapport(session, pu["projet"], "plan-percage", "900", structure="=A1&RAP")
    pages = generer(session, r)
    dessin = pages[0]
    assert dessin.contenu["lignes"] == [] and dessin.contenu["dessin"].startswith("<svg")
    svg = rendre_page(session, dessin)
    assert '<svg class="dessin-rapport"' in svg and 'data-numero="10"' in svg  # les dix usinages de la plaque P1
    porte = next(p for p in pages if p.contenu.get("dessin") and 'data-piece="T1"' in p.contenu["dessin"])
    assert 'class="zone-interdite"' in porte.contenu["dessin"]
    # Au PDF : la page dessinée y est (CairoSVG, si l'extra `pdf` est installé).
    pytest.importorskip("cairosvg")
    from tableau.exports.pdf import exporter_pdf

    from tableau.db.depot_schemas import nom_page

    pdf = exporter_pdf(session, pu["projet"], noms=[nom_page(dessin)])
    assert pdf.startswith(b"%PDF")


def test_formulaire_dessin_demande_les_usinages():
    from tableau.standard.schema import Formulaire

    with pytest.raises(ValueError, match="source `usinages`"):
        Formulaire.model_validate({"code": "x", "type": "schema", "source": "fils_routes", "dessin": "plan_percage",
                                   "colonnes": [{"entete": "N", "valeur": "ligne.numero"}]})


# --- câbles routés en entier ---------------------------------------------------------------------------------------


@pytest.fixture
def pr(session):
    from .test_pro_panel_routage import _implantation as implantation_routage
    from .test_schemas import _schema

    projet = projet_demo(session)
    s = _schema(session, projet)
    return {"projet": projet, **s, **implantation_routage(session, projet)}


def _cable(session, pr, longueur=None):
    """Câble -W1 (5G1,5, Ø 9,8 mm) dont le trait coupe la liaison 0 V de -G1:- à -K1:A2 (page 21)."""
    from tableau.db.depot_cables import creer_cable, poser_cable

    w1 = creer_cable(session, pr["projet"], "acme:CBL-5G1.5", "-W1", S01, longueur=longueur)
    poser_cable(session, pr["p21"], w1, 40, 85, 50, 85)
    session.flush()
    return w1


def test_cable_route_en_faisceau(pr, session):
    from tableau.db.depot_routage import entrees, lire, router

    sans = {f.cle for f in entrees(session, pr["face"]).fils}
    w1 = _cable(session, pr)
    e = entrees(session, pr["face"])
    # Le conducteur n'est plus routé comme un fil : le câble l'est, d'un bout à l'autre.
    assert {f.cle for f in e.fils} == sans - {"=A1+S01-G1:-|=A1+S01-K1:A2"}
    (c,) = e.cables
    assert (c.repere, c.diametre, c.diametre_estime, c.source, c.cible) == ("=A1+S01-W1", 9.8, False, ["=A1+S01-G1"], ["=A1+S01-K1"])
    r = router(session, pr["face"])
    (x,) = r.cables
    assert x["statut"] == "route" and x["longueur"] > 200 and x["chemin"]
    assert x["longueur"] == round(x["longueur_reseau"] + x["reserve_de"] + x["reserve_vers"])
    # Le câble compte dans le remplissage des goulottes où il passe.
    passe = [g for g in r.remplissage if g["id"] in x["porteurs"]]
    assert passe and all(g["cables"] == 1 for g in passe)
    sans_cable = [g for g in r.remplissage if g["id"] not in x["porteurs"]]
    assert all(g["cables"] == 0 for g in sans_cable)
    g = passe[0]
    fils = sum(math.pi * f["diametre"] ** 2 / 4 for f in r.fils if g["id"] in f["porteurs"])
    assert g["section_fils"] == round(fils + math.pi * 9.8 ** 2 / 4, 1)
    # Longueur proposée pour le câble (m, au décimètre supérieur), marquée comme venue du routage.
    assert x["longueur_proposee"] == "ecrite"
    assert w1.proprietes["longueur"] == math.ceil(x["longueur"] / 100) / 10 and w1.proprietes["longueur_routee"] is True
    d = lire(session, pr["face"])
    assert d["cables"] == d["cables_routes"] == 1 and d["liste_cables"][0]["repere"] == "=A1+S01-W1"
    from tableau.db.depot_3d import scene

    assert any(f.get("cable") and f["numero"] == "=A1+S01-W1" for f in scene(session, pr["face"])["fils"])
    # Routé de nouveau : la longueur venue du routage suit ; aucun écart signalé.
    from tableau.db.depot_routage import controler_routage

    assert router(session, pr["face"]).cables[0]["longueur_proposee"] == "inchangee"
    assert not [c for c in controler_routage(session, pr["projet"]) if c.regle == "implantation.longueur_cable"]


def test_longueur_de_cable_saisie_gardee(pr, session):
    from tableau.db.depot_cables import regler_longueur
    from tableau.db.depot_routage import controler_routage, router

    w1 = _cable(session, pr, longueur="0,2")
    r = router(session, pr["face"])
    assert r.cables[0]["longueur_proposee"] == "saisie" and w1.proprietes["longueur"] == 0.2
    routee = math.ceil(r.cables[0]["longueur"] / 100) / 10
    (c,) = [c for c in controler_routage(session, pr["projet"]) if c.regle == "implantation.longueur_cable"]
    assert c.gravite == "avertissement" and c.message == f"câble =A1+S01-W1 trop court : longueur saisie 0.2 m, longueur routée {routee:g} m"
    regler_longueur(session, w1, "25")
    (c,) = [c for c in controler_routage(session, pr["projet"]) if c.regle == "implantation.longueur_cable"]
    assert c.gravite == "info" and c.texte("de") == f"Kabel =A1+S01-W1: eingegebene Länge 25 m, geroutete Länge {routee:g} m".replace(".", ",")
    regler_longueur(session, w1, "")  # effacée : le routage propose de nouveau la sienne
    assert router(session, pr["face"]).cables[0]["longueur_proposee"] == "ecrite" and w1.proprietes["longueur"] == routee
    regler_longueur(session, w1, routee)  # saisie à la main, égale : rien à signaler
    assert "longueur_routee" not in w1.proprietes
    assert not [c for c in controler_routage(session, pr["projet"]) if c.regle == "implantation.longueur_cable"]


def test_cable_non_routable_et_diametre_estime(pr, session):
    from tableau.db.depot_implantation import supprimer
    from tableau.db.depot_routage import controler_routage, diametre_cable, reglages, router

    reglage = reglages(pr["projet"])
    assert diametre_cable(None, [1.5] * 5, reglage) == (round(1.2 * math.sqrt(5 * 3.3 ** 2) + 2, 1), True)
    w1 = _cable(session, pr)
    k1 = next(q for q in pr["face"].placements_implantation if q.fonction.appareil.identifiant == "-K1")
    supprimer(session, k1)
    r = router(session, pr["face"])
    assert (r.cables[0]["statut"], r.cables[0]["bout_appareil"]) == ("non_place", "=A1+S01-K1")
    assert "longueur" not in w1.proprietes
    (c,) = [c for c in controler_routage(session, pr["projet"]) if c.regle == "implantation.non_routable" and "câble" in c.message]
    assert c.message == "câble =A1+S01-W1 non routable : =A1+S01-K1 n'est pas placé en implantation"


def test_cable_hors_du_lieu_et_routage_perime(pr, session):
    """Un câble vers le terrain (un bout hors du lieu) n'est pas routé ; un câble ajouté rend le routage périmé."""
    from tableau.db.depot_routage import etat, router

    router(session, pr["face"])
    assert etat(session, pr["face"])[1] is False
    _cable(session, pr)
    assert etat(session, pr["face"])[1] is True  # le câble change les entrées : routage périmé


def test_regles_au_catalogue():
    assert "implantation.usinage_zone_interdite" in CATALOGUE and "implantation.usinage_zone_interdite" in VERIFIABLES_EN_LIGNE
    assert "implantation.longueur_cable" in CATALOGUE and "implantation.longueur_cable" not in VERIFIABLES_EN_LIGNE


# --- API, ligne de commande ------------------------------------------------------------------------------------------


def _base_fichier(fabrique, url_base):
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        projet = projet_demo(s)
        x = implantation_usinage(s, projet)
        s.commit()
        return url, str(x["porte"].id), str(projet.id)


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    url, porte, projet = _base_fichier(fabrique, url_base)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    r = c.post(f"/pages/{porte}/objets_implantation", json={"type": "zone_interdite", "x": 90, "y": 90, "largeur": 200, "hauteur": 60})
    assert r.status_code == 200 and r.json()["designation"] == "Z1"
    d = c.get(f"/pages/{porte}/usinages").json()
    assert d["pieces"][1]["zones"][0]["source"] == "Z1"
    assert [x["regle"] for x in d["constats"]] == ["implantation.usinage_zone_interdite"]
    r = c.post(f"/pages/{porte}/objets_implantation", json={"type": "decoupe", "x": 300, "y": 400, "forme": "contour",
                                                            "points": [[0, 0], [60, 0], [30, 40]]})
    assert r.status_code == 200
    decoupe = r.json()["id"]
    o = next(x for x in c.get(f"/pages/{porte}/implantation").json()["objets"] if x["id"] == decoupe)
    assert (o["forme"], o["largeur"], o["hauteur"], o["points"]) == ("contour", 60, 40, [[0, 0], [60, 0], [30, 40]])
    assert c.patch(f"/objets_implantation/{decoupe}", json={"forme": "contour", "points": "0,0; 80,0; 80,20; 0,20"}).status_code == 200
    assert c.patch(f"/objets_implantation/{decoupe}", json={"points": "0,0; 20,0; 0,10; 10,20"}).status_code == 422
    u = next(x for x in c.get(f"/pages/{porte}/usinages").json()["pieces"][1]["usinages"] if x["type"] == "decoupe_contour")
    assert u["points"] == [[300, 400], [380, 400], [380, 380], [300, 380]] and u["cote"] == "80 × 20"
    assert "sommets" in c.get(f"/pages/{porte}/usinages.csv").text.splitlines()[0]
    assert 'class="zone_interdite"' in c.get(f"/pages/{porte}.svg").text
    # Lecture seule, verrou d'un autre : rien ne s'écrit.
    lecture = TestClient(creer_app(url, acteur="DR", ecriture=False))
    assert lecture.post(f"/pages/{porte}/objets_implantation", json={"type": "zone_interdite", "x": 0, "y": 0, "largeur": 9,
                                                                     "hauteur": 9}).status_code in (403, 405)
    assert c.post(f"/projets/{projet}/verrou").status_code == 200
    autre = TestClient(creer_app(url, acteur="XY", ecriture=True))
    assert autre.patch(f"/objets_implantation/{decoupe}", json={"points": "0,0; 9,0; 0,9"}).status_code == 409


def test_cli(fabrique, url_base, capsys):
    from tableau.cli import main

    url, _porte, _projet = _base_fichier(fabrique, url_base)
    ecr = ["--db", url, "--acteur", "DR"]
    assert main([*ecr, "implantation", "objet", "demo", "P1", "32", "zone_interdite", "90", "90", "--largeur", "200",
                 "--hauteur", "60"]) == 0
    assert "zone interdite au perçage Z1 posé(e) en (90, 90) : 200 × 60 mm" in capsys.readouterr().out
    assert main([*ecr, "implantation", "objet", "demo", "P1", "32", "decoupe", "300", "400", "--forme", "contour",
                 "--points", "0,0; 60,0; 30,40"]) == 0
    assert main([*ecr, "implantation", "decoupe", "demo", "P1", "32", "D1", "--points", "0,0; 80,0; 80,20; 0,20"]) == 0
    assert "découpe D1 : contour, 80 × 20 mm, 4 sommets" in capsys.readouterr().out
    assert main(["--db", url, "implantation", "usinages", "demo", "P1", "32"]) == 0
    sortie = capsys.readouterr().out
    assert "decoupe_contour" in sortie and "zone interdite Z1 : (90, 650) – (290, 710)" in sortie
    assert "dans la zone interdite au perçage Z1" in sortie
    assert main([*ecr, "implantation", "decoupe", "demo", "P1", "32", "D1"]) == 1  # ni --forme ni --points
    assert "--forme ou --points" in capsys.readouterr().err


def test_cli_router_cables(fabrique, url_base, capsys):
    from tableau.cli import main
    from tableau.db.base import ouvrir_session
    from tableau.db.depot_cables import creer_cable, poser_cable
    
    from .test_pro_panel_routage import _implantation as implantation_routage
    from .test_schemas import _schema

    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        projet = projet_demo(s)
        pages = _schema(s, projet)
        implantation_routage(s, projet)
        w1 = creer_cable(s, projet, "acme:CBL-5G1.5", "-W1", S01)
        poser_cable(s, pages["p21"], w1, 40, 85, 50, 85)
        s.commit()
    assert main(["--db", url, "--acteur", "DR", "implantation", "router", "demo", "P1", "31"]) == 0
    sortie = capsys.readouterr().out
    assert "câble =A1+S01-W1 (=A1+S01-G1 → =A1+S01-K1)  Ø 9,8 mm" in sortie and "[longueur du câble écrite]" in sortie and "1 câble(s)" in sortie


# --- échange XML, instantané, macros, droits ----------------------------------------------------------------------------


def test_echange_xml_et_instantane(pu, session):
    from tableau.db.depot_implantation import objet_par_designation
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import comparer, instantane
    from tableau.exports.xml_projet import exporter_xml

    p = pu["projet"]
    ajouter_objet(session, pu["porte"], "zone_interdite", 90, 90, largeur=200, hauteur=60)
    d = ajouter_objet(session, pu["porte"], "decoupe", 300, 400, forme="contour", points="0,0; 60,0; 30,40")
    session.flush()
    r = importer_xml(session, exporter_xml(session, p), "COPIE")
    assert r["ecrit"] and r["constats"] == []
    session.flush()
    q = projet_par_code(session, p.profil, "COPIE")
    assert objet_par_designation(session, q, "Z1").type == "zone_interdite"
    assert objet_par_designation(session, q, "D1").proprietes == d.proprietes
    i1, i2 = instantane(session, p), instantane(session, q)
    i2["projet"]["code"] = i1["projet"]["code"]
    assert comparer(i1, i2) == {"ajoutes": [], "modifies": [], "supprimes": []}
    objets = [o for x in i1["pages"].values() for o in x.get("objets_implantation", [])]
    assert any(o.startswith("Z1/zone_interdite@90,90/200x60") for o in objets)
    assert any("D1/decoupe" in o and "points=0,0;60,0;30,40" in o for o in objets)
    regler_decoupe(session, d, points="0,0; 70,0; 30,40")
    i1 = instantane(session, p)
    i1["projet"]["code"] = i2["projet"]["code"]
    assert comparer(i2, i1)["modifies"]  # les sommets changés : un écart


def test_macro_avec_zone_et_contour(session, copie_demo):
    from tableau.db.depot_macros import creer_macro, ecrire_macro, inserer_macro
    from tableau.db.depot_projets import creer_projet
    from tableau.db.depot_schemas import creer_page

    from .test_macros import _recharger
    from .test_projets import charger_demo

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "31", "Porte", S01, type_="implantation", echelle="1:5", vue="porte")
    ajouter_objet(session, page, "decoupe", 20, 50, forme="contour", points="0,0; 60,0; 30,40")
    ajouter_objet(session, page, "zone_interdite", 20, 70, largeur=60, hauteur=20)
    m = creer_macro(session, page, "fenetre", (10, 40, 100, 100))
    objets = m["variantes"][0]["objets_implantation"]
    assert objets == [{"type": "decoupe", "designation": "D1", "x": 10, "y": 10, "largeur": 60, "hauteur": 40, "forme": "contour",
                       "points": [[0, 0], [60, 0], [30, 40]]},
                      {"type": "zone_interdite", "designation": "Z1", "x": 10, "y": 30, "largeur": 60, "hauteur": 20}]
    ecrire_macro(copie_demo / "bibliotheque" / "macros" / "copies.yaml", m)
    _recharger(session, profil, copie_demo)
    p2 = creer_page(session, projet, "32", "Porte 2", S01, type_="implantation", vue="porte")
    inserer_macro(session, p2, "fenetre", 0, 200)
    d, z = sorted(p2.objets_implantation, key=lambda o: o.designation)
    assert (d.designation, d.proprietes, d.x, d.y) == ("D2", {"forme": "contour", "points": [[0, 0], [60, 0], [30, 40]]}, 10, 210)
    assert (z.designation, z.type, z.largeur) == ("Z2", "zone_interdite", 60)


def test_droits_et_verrous(pu, session):
    """Poser une zone ou régler un contour écrit la page : refusé si le projet est verrouillé par un autre."""
    from tableau.db.verrous import ErreurVerrou, prendre

    d = ajouter_objet(session, pu["porte"], "decoupe", 250, 600, largeur=40, hauteur=40)
    session.commit()
    prendre(session, pu["projet"], "autre")
    session.commit()
    assert lire(session, pu["porte"])["pieces"]
    with pytest.raises(ErreurVerrou):
        regler_decoupe(session, d, "contour", "0,0; 10,0; 0,10")
        session.flush()
    session.rollback()
    with pytest.raises(ErreurVerrou):
        ajouter_objet(session, pu["porte"], "zone_interdite", 0, 0, largeur=10, hauteur=10)
        session.flush()
    session.rollback()


def test_proposition_de_longueur_cable_verrouille(pr, session):
    """Câble verrouillé par un autre : le routage se fait, la longueur n'est pas écrite (signalé)."""
    from tableau.db.depot_routage import router
    from tableau.db.verrous import prendre

    w1 = _cable(session, pr)
    session.commit()
    prendre(session, w1, "autre")
    session.commit()
    r = router(session, pr["face"])
    assert r.cables[0]["longueur_proposee"] == "verrouille" and "longueur" not in w1.proprietes


def test_pages_du_plan_de_percage_nommees_dans_chaque_langue(pu, session):
    """Essais des suites de la recette n° 7 : le nom des pages du plan de perçage (arbre, signets, sommaire d'un PDF
    sorti dans une autre langue) suit la langue, comme leur contenu (« Tür T1 », pas « porte T1 »)."""
    from tableau.db.depot_rapports import ajouter_rapport, generer
    from tableau.db.traduction import langues_du_projet

    r = ajouter_rapport(session, pu["projet"], "plan-percage", "900", structure="=A1&RAP")
    porte = next(p for p in generer(session, r) if "T1" in p.nom["fr"])
    assert "porte T1" in porte.nom["fr"]
    if "de" in langues_du_projet(pu["projet"]):
        assert "Tür T1" in porte.nom["de"] and "porte" not in porte.nom["de"]
    if "en" in langues_du_projet(pu["projet"]):
        assert "door T1" in porte.nom["en"]
