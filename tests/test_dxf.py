"""Export et import DXF des pages, comme EPLAN : une page en DXF (mm, calques, symboles en blocs, textes),
toutes les pages en zip, implantation en mm réels ; import d'un DXF en dessin libre sur une page graphique ou
d'implantation (unités, échelle, point d'insertion, blocs éclatés, entités non gérées comptées), refus, simulation,
verrous, ligne de commande et API (SQLite et PostgreSQL)."""

from __future__ import annotations

import io
import math
import zipfile

import ezdxf
import pytest
from ezdxf import units

from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_dxf import importer_dxf
from tableau.db.depot_schemas import creer_page, page_par_nom
from tableau.db.verrous import ErreurVerrou, prendre
from tableau.exports.dxf import CALQUES, exporter_dxf_page, exporter_dxf_projet

from .test_xml_projet import _projet, demo  # noqa: F401  (fixture de la base de démonstration)


def _lire(contenu: bytes):
    return ezdxf.read(io.StringIO(contenu.decode("cp1252")))


def _textes(doc) -> list[str]:
    return [e.dxf.text for e in doc.modelspace().query("TEXT")]


def test_export_page_schema(demo):  # noqa: F811
    p = _projet(demo)
    page = page_par_nom(demo, p, "=A1+S01/1")
    doc = _lire(exporter_dxf_page(demo, page))
    assert doc.dxfversion == "AC1015" and doc.units == units.MM
    assert set(CALQUES) <= {c.dxf.name for c in doc.layers}
    msp = doc.modelspace()
    calques = {e.dxf.layer for e in msp}
    assert {"CADRE", "CARTOUCHE", "SYMBOLES", "LIAISONS", "TEXTES", "DESSIN"} <= calques
    # Symboles placés : un bloc par symbole, inséré à la position du symbole (y vers le haut).
    inserts = {e.dxf.name: e for e in msp.query("INSERT")}
    assert len(inserts) >= 2 and all(n in doc.blocks for n in inserts)
    k1 = next(pl for pl in page.placements if pl.fonction.appareil.identifiant == "-K1")
    bloc = next(e for e in msp.query("INSERT") if e.dxf.name.startswith(k1.symbole.code))
    assert bloc.dxf.layer == "SYMBOLES"
    assert math.isclose(bloc.dxf.insert.x, k1.x) and math.isclose(bloc.dxf.insert.y, 297 - k1.y)
    # Textes calculés (repères, renvois, cartouche), dessin libre, liaisons tracées.
    textes = _textes(doc)
    assert "-K1" in textes and "Coffret de démonstration" in textes
    assert "Démonstration : liaisons par autoconnecting" in [e.dxf.text for e in msp.query("TEXT[layer=='DESSIN']")]
    assert len(msp.query("LINE[layer=='LIAISONS']")) >= 5
    cartouche = msp.query("TEXT[layer=='CARTOUCHE']")
    assert cartouche and all(t.dxf.insert.y < 297 - 10 - 230 for t in cartouche)
    assert doc.header["$EXTMAX"][:2] == (420, 297)


def test_export_formes_et_nuages(demo):  # noqa: F811
    """Unifilaire (dessin libre : rectangle, cercle, polyligne), implantation, rapports, nuages de révision."""
    p = _projet(demo)
    doc = _lire(exporter_dxf_page(demo, page_par_nom(demo, p, "=A1+S01/9")))
    dessin = doc.modelspace().query("*[layer=='DESSIN']")
    assert {e.dxftype() for e in dessin} >= {"LWPOLYLINE", "LINE", "TEXT"}
    doc = _lire(exporter_dxf_page(demo, page_par_nom(demo, p, "=A1+S01/2")))
    nuages = doc.modelspace().query("LWPOLYLINE[layer=='REVISION']")
    assert nuages and any(any(b != 0 for b in e.get_points("b")) for e in nuages), "festons en arcs (renflements)"
    doc = _lire(exporter_dxf_page(demo, page_par_nom(demo, p, "=A1+S01/7")))
    impl = doc.modelspace().query("*[layer=='IMPLANTATION']")
    assert len(impl.query("LWPOLYLINE")) > 20 and "-X3" in [e.dxf.text for e in impl.query("TEXT")]


def test_export_implantation_reel(demo):  # noqa: F811
    p = _projet(demo)
    page = page_par_nom(demo, p, "=A1+S01/7")
    armoire = next(o for o in page.objets_implantation if o.type == "armoire")
    doc = _lire(exporter_dxf_page(demo, page, reel=True))
    pts = [tuple(round(v, 3) for v in pt[:2]) for e in doc.modelspace().query("LWPOLYLINE[layer=='IMPLANTATION']")
           for pt in e.get_points("xy")]
    # En mm réels, l'origine au coin de la zone de dessin, y vers le haut : l'armoire est à sa vraie taille.
    assert (armoire.x, -armoire.y) in pts and (armoire.x + armoire.largeur, -(armoire.y + armoire.hauteur)) in pts
    with pytest.raises(ErreurDepot, match="implantation"):
        exporter_dxf_page(demo, page_par_nom(demo, p, "=A1+S01/1"), reel=True)


def test_export_zip(demo):  # noqa: F811
    p = _projet(demo)
    z = zipfile.ZipFile(io.BytesIO(exporter_dxf_projet(demo, p, "+S01")))
    noms = z.namelist()
    assert "DEMO_A1_S01_1.dxf" in noms and len(noms) == len([n for n in noms if n.endswith(".dxf")])
    assert all("S01" in n for n in noms)
    assert _lire(z.read("DEMO_A1_S01_1.dxf")).units == units.MM
    assert len(zipfile.ZipFile(io.BytesIO(exporter_dxf_projet(demo, p, noms=["=A1+S01/1", "7"]))).namelist()) == 2
    with pytest.raises(ErreurDepot, match="aucune page"):
        exporter_dxf_projet(demo, p, "+RIEN")


def _plan(insunits: int = 5) -> bytes:
    """Petit plan de CAO en cm : ligne, polyligne à renflement, cercle, arc, ellipse, textes, bloc inséré,
    plus une hachure et un point (non gérés) et une ligne sur un calque à part."""
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = insunits
    doc.linetypes.add("DASHED", pattern=[1.0, 0.5, -0.5])
    doc.layers.add("COTES", linetype="DASHED", lineweight=50)
    msp = doc.modelspace()
    msp.add_line((0, 0), (10, 0))
    msp.add_lwpolyline([(0, 0, 0, 0, 0), (2, 0, 0, 0, 1), (2, 2, 0, 0, 0), (0, 2)], format="xyseb", close=True)
    msp.add_circle((5, 5), 1)
    msp.add_arc((0, 0), 3, 0, 90)
    msp.add_ellipse((20, 0), major_axis=(4, 0), ratio=0.5)
    msp.add_text("Façade", dxfattribs={"insert": (1, 8), "height": 0.5})
    msp.add_text("Tourné", dxfattribs={"insert": (1, 9), "height": 0.5, "rotation": 90})
    msp.add_mtext("Ligne 1\\PLigne 2", dxfattribs={"insert": (1, 12), "char_height": 0.5})
    bloc = doc.blocks.new("VIS")
    bloc.add_circle((0, 0), 0.25)
    bloc.add_line((-0.25, 0), (0.25, 0))
    msp.add_blockref("VIS", (8, 8))
    msp.add_blockref("VIS", (9, 8))
    msp.add_hatch().paths.add_polyline_path([(0, 0), (1, 0), (1, 1)])
    msp.add_point((3, 3))
    msp.add_line((0, -5), (10, -5), dxfattribs={"layer": "COTES"})
    tampon = io.StringIO()
    doc.write(tampon)
    return tampon.getvalue().encode("utf-8")


@pytest.fixture
def graphique(session):
    from tableau.db.depot_projets import creer_projet

    from .test_projets import charger_demo

    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Plan")
    return creer_page(session, p, "1", "Plan de façade", type_="graphique")


def test_import_graphique(graphique, session):
    r = importer_dxf(session, graphique, _plan(), x=100, y=150, echelle=2)
    assert r["unites"] == "cm" and r["facteur"] == 20  # cm → mm, × 2
    assert r["par_type"] == {"cercle": 3, "ellipse": 1, "ligne": 4, "polyligne": 3, "texte": 4}
    assert r["non_gerees"] == {"POINT": 1} and r["hachures"] == 1  # hachure pleine : surface remplie
    assert any("hachure" in m for m in r["remarques"])
    objets = {(o.type, o.x, o.y): o for o in graphique.objets}
    # Ligne de (0,0) à (10 cm, 0) : 200 mm sur la page depuis le point d'insertion, y retourné.
    ligne = objets[("ligne", 100, 150)]
    assert (ligne.x2, ligne.y2) == (300, 150) and ligne.epaisseur is None
    cercle = objets[("cercle", 180, 30)]  # centre (5, 5) cm → (200, 50), rayon 20 mm
    assert cercle.largeur == cercle.hauteur == 40
    ellipse = next(o for o in graphique.objets if o.type == "ellipse")
    assert (ellipse.x, ellipse.y, ellipse.largeur, ellipse.hauteur) == (420, 110, 160, 80)
    # Polyligne fermée avec un renflement (demi-cercle aplati) ; arc → polyligne ouverte.
    poly = [o for o in graphique.objets if o.type == "polyligne"]
    fermee = next(o for o in poly if o.ferme)
    assert len(fermee.points) > 4 and max(px for px, _ in fermee.points) == 160  # demi-cercle jusqu'à x = 3 cm
    arc = next(o for o in poly if not o.ferme)
    assert (arc.x, arc.y) == (160, 150) and arc.points[-1] == [100, 90]
    textes = sorted(o.contenu for o in graphique.objets if o.type == "texte")
    assert textes == ["Façade", "Ligne 1", "Ligne 2", "Tourné"]
    # Hauteur et angle repris (EPLAN) : capitales de 0,5 cm × 20 = 10 mm, taille = 10 / 0,7.
    facade = next(o for o in graphique.objets if o.contenu == "Façade")
    tourne = next(o for o in graphique.objets if o.contenu == "Tourné")
    assert facade.taille_texte == pytest.approx(10 / 0.7, abs=1e-3) and facade.angle is None
    assert tourne.angle == 90 and tourne.taille_texte == facade.taille_texte
    rempli = next(o for o in graphique.objets if o.rempli)
    assert rempli.type == "polyligne" and rempli.ferme and len(rempli.points) == 2  # triangle de la hachure
    cotes = objets[("ligne", 100, 250)]
    assert cotes.style == "tirets" and cotes.epaisseur == 0.5  # repris du calque


def test_import_calques_simulation_refus(graphique, session):
    r = importer_dxf(session, graphique, _plan(), calques=["COTES"], ecrire=False)
    assert r["objets"] == 1 and not r["ecrit"] and graphique.objets == []
    r = importer_dxf(session, graphique, _plan(insunits=4))
    assert r["unites"] == "mm" and r["facteur"] == 1 and r["objets"] == 15
    assert any("hors de la feuille" in m for m in r["remarques"])  # y négatifs : au-dessus de la feuille
    p = graphique.projet
    schema = creer_page(session, p, "2", "Schéma")  # page de schéma : admise, comme EPLAN (éléments graphiques)
    assert importer_dxf(session, schema, _plan(), ecrire=False)["objets"] == 15
    garde = creer_page(session, p, "3", "Garde", type_="garde")
    with pytest.raises(ErreurDepot, match="multipolaire"):
        importer_dxf(session, garde, _plan())
    with pytest.raises(ErreurDepot, match="DWG"):
        importer_dxf(session, graphique, b"AC1032\x00\x00\x00binaire")
    with pytest.raises(ErreurDepot, match="DXF illisible"):
        importer_dxf(session, graphique, b"ceci n'est pas un plan")
    with pytest.raises(ErreurDepot, match="échelle"):
        importer_dxf(session, graphique, _plan(), echelle=0)


def test_import_implantation(session):
    """Sur une page d'implantation, le plan est en mm réels : l'échelle de la page le ramène sur le papier."""
    from tableau.db.depot_projets import creer_projet
    from tableau.db.depot_schemas import cadre

    from .test_projets import charger_demo

    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Plan")
    page = creer_page(session, p, "1", "Implantation", type_="implantation", echelle="1:10")
    r = importer_dxf(session, page, _plan(insunits=6), x=100, y=1000)  # en m
    assert r["unites"] == "m" and r["facteur"] == 1000
    c = cadre(page)
    ligne = next(o for o in page.objets if o.type == "ligne" and o.y2 == o.y and o.style is None)
    # (0, 0) m → 100 mm, 1000 mm réels → page : coin de la zone + réel / 10
    assert (ligne.x, ligne.y) == (c.x0 + 10, c.y0 + 100) and ligne.x2 == c.x0 + 10 + 1000


def test_import_verrou(graphique, session, fabrique):
    session.commit()
    prendre(session, graphique, "paul")
    session.commit()
    with ouvrir_session(fabrique, "autre") as s:
        page = s.get(type(graphique), graphique.id)
        with pytest.raises(ErreurVerrou):
            importer_dxf(s, page, _plan())


def test_aller_retour_page(demo):  # noqa: F811
    """La page exportée se réimporte en dessin libre sur une page graphique : même dessin, éclaté."""
    p = _projet(demo)
    page = page_par_nom(demo, p, "=A1+S01/1")
    contenu = exporter_dxf_page(demo, page)
    cible = creer_page(demo, p, "90", "Reprise", "=A1+S01", "graphique")
    r = importer_dxf(demo, cible, contenu, 0, 297)
    assert r["non_gerees"] == {} and r["hachures"] == 7  # nœuds et points d'appareil pleins : surfaces remplies
    assert sum(1 for o in cible.objets if o.rempli) == 7
    textes = {o.contenu for o in cible.objets if o.type == "texte"}
    assert {"-K1", "-G1", "Coffret de démonstration"} <= textes
    ligne = next(o for o in page.objets if o.type == "texte")
    assert any(o.type == "texte" and o.contenu == ligne.contenu and (o.x, o.y) == (ligne.x, ligne.y) for o in cible.objets)
    demo.commit()


def test_cli_et_api(demo, fabrique, tmp_path, capsys):  # noqa: F811
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.cli import main

    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    db = ["--db", url, "--acteur", "demo"]
    assert main([*db, "page", "dxf", "demo", "DEMO", "=A1+S01/1", "--sortie", str(tmp_path)]) == 0
    fichier = tmp_path / "DEMO_A1_S01_1.dxf"
    assert fichier.exists() and "écrit" in capsys.readouterr().out
    assert main([*db, "page", "dxf", "demo", "DEMO", "--structure", "+S01", "--sortie", str(tmp_path)]) == 0
    assert (tmp_path / "DEMO_S01-dxf.zip").exists()
    assert main([*db, "page", "dxf", "demo", "DEMO", "7", "--reel", "--sortie", str(tmp_path / "reel.dxf")]) == 0
    assert main([*db, "page", "ajouter", "demo", "DEMO", "91", "--structure", "=A1+S01", "--type", "graphique"]) == 0
    capsys.readouterr()
    assert main([*db, "page", "importer-dxf", "demo", "DEMO", "=A1+S01/91", str(fichier), "--y", "297", "--simuler"]) == 0
    assert "simulation" in capsys.readouterr().out
    assert main([*db, "page", "importer-dxf", "demo", "DEMO", "=A1+S01/91", str(fichier), "--y", "297"]) == 0
    sortie = capsys.readouterr().out
    assert "objet(s) de dessin" in sortie and "7 hachure(s)" in sortie
    assert main([*db, "page", "importer-dxf", "demo", "DEMO", "=A1+S01/1", str(fichier), "--simuler"]) == 0  # schéma
    assert "simulation" in capsys.readouterr().out

    with ouvrir_session(fabrique, "demo") as s:
        p = _projet(s)
        page, cible = page_par_nom(s, p, "=A1+S01/1"), page_par_nom(s, p, "=A1+S01/91")
        ident, ident_cible, projet = str(page.id), str(cible.id), str(p.id)
    lecture = TestClient(creer_app(url))
    rep = lecture.get(f"/pages/{ident}.dxf")
    assert rep.status_code == 200 and rep.headers["content-type"] == "application/dxf"
    assert "DEMO_A1_S01_1.dxf" in rep.headers["content-disposition"]
    assert _lire(rep.content).units == units.MM
    rep = lecture.get(f"/projets/{projet}/dxf", params={"page": ["=A1+S01/1", "7"]})
    assert rep.status_code == 200 and len(zipfile.ZipFile(io.BytesIO(rep.content)).namelist()) == 2
    entete = {"content-type": "application/dxf"}
    assert lecture.post(f"/pages/{ident_cible}/dxf", content=_plan(), headers=entete).status_code == 403
    c = TestClient(creer_app(url, acteur="demo", ecriture=True))
    r = c.post(f"/pages/{ident_cible}/dxf", params={"x": 50, "y": 100, "echelle": 0.5, "calque": ["0"], "simuler": True},
               content=_plan(), headers=entete).json()
    assert r["ecrit"] is False and r["facteur"] == 5 and r["objets"] == 14
    r = c.post(f"/pages/{ident_cible}/dxf", params={"x": 50, "y": 100}, content=_plan(), headers=entete).json()
    assert r["ecrit"] and r["objets"] == 15
    rep = c.post(f"/pages/{ident}/dxf", params={"simuler": True}, content=_plan(), headers=entete)
    assert rep.status_code == 200 and rep.json()["objets"] == 15  # page de schéma : admise, comme EPLAN
    rep = c.post(f"/pages/{ident}/dxf", content=b"AC1032\x00binaire", headers=entete)
    assert rep.status_code == 422 and "DWG" in rep.json()["detail"]


def _blocs_imbriques(niveaux: int, par_niveau: int = 10, minsert: bool = False) -> bytes:
    """Fichier minuscule qui explose : chaque bloc insère `par_niveau` fois le bloc du niveau suivant (« bombe » de
    blocs) ; `minsert` : une seule insertion par niveau, en MINSERT de `par_niveau` colonnes."""
    doc = ezdxf.new("R2010")
    doc.blocks.new("B0").add_line((0, 0), (1, 0))
    for n in range(1, niveaux + 1):
        bloc = doc.blocks.new(f"B{n}")
        if minsert:
            bloc.add_blockref(f"B{n - 1}", (0, 0)).grid(size=(1, par_niveau), spacing=(1, 1))
        else:
            for k in range(par_niveau):
                bloc.add_blockref(f"B{n - 1}", (k, 0))
    doc.modelspace().add_blockref(f"B{niveaux}", (0, 0))
    tampon = io.StringIO()
    doc.write(tampon)
    return tampon.getvalue().encode("utf-8")


@pytest.mark.parametrize("minsert", [False, True])
def test_import_blocs_imbriques_refus_rapide(graphique, session, minsert):
    """Blocs imbriqués (10 insertions par niveau sur 8 niveaux, 10⁸ lignes) : refus immédiat, avant d'éclater."""
    import time

    contenu = _blocs_imbriques(8, minsert=minsert)
    assert len(contenu) < 60_000
    debut = time.monotonic()
    with pytest.raises(ErreurDepot, match="entités à lire"):
        importer_dxf(session, graphique, contenu, ecrire=False)
    assert time.monotonic() - debut < 1


def test_import_blocs_imbriques_admis(graphique, session):
    """Imbrication raisonnable (10 × 10 × 10) : éclatée normalement ; un MINSERT donne toutes ses instances."""
    r = importer_dxf(session, graphique, _blocs_imbriques(3), ecrire=False)
    assert r["par_type"] == {"ligne": 1000}
    r = importer_dxf(session, graphique, _blocs_imbriques(2, par_niveau=4, minsert=True), ecrire=False)
    assert r["par_type"] == {"ligne": 16}


def test_import_coordonnees_non_finies(graphique, session):
    """`nan` ou `inf` dans le DXF : l'entité est ignorée avec un constat ; point d'insertion ou échelle infinis refusés."""
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    msp.add_line((0, 0), (10, 0))
    msp.add_line((0, 0), (7777, 0))
    msp.add_circle((5, 5), 8888)
    tampon = io.StringIO()
    doc.write(tampon)
    texte = tampon.getvalue().replace("7777.0", "nan").replace("8888.0", "inf")
    assert "nan" in texte and "inf" in texte
    r = importer_dxf(session, graphique, texte.encode("utf-8"), ecrire=False)
    assert r["par_type"] == {"ligne": 1} and r["ignorees"] == {"coordonnée non finie": 2}
    with pytest.raises(ErreurDepot, match="nombres finis"):
        importer_dxf(session, graphique, _plan(), x=math.inf, ecrire=False)
    with pytest.raises(ErreurDepot, match="échelle"):
        importer_dxf(session, graphique, _plan(), echelle=math.inf, ecrire=False)
