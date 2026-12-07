"""Restes de l'inventaire, lot 6 (docs/architecture/restes.md) : PDF/A, hachure pleine à îlots, cadre NFPA à
chemins par ligne, alignement sur une arête au bout raccordé, STEP par le lecteur XDE. Les tests de l'API tournent sur
SQLite et, avec `TABLEAU_TEST_PG_URL`, sur PostgreSQL (fixture `fabrique` de conftest.py)."""

from __future__ import annotations

import importlib.util
import io
import os
import shlex
import shutil
import subprocess
import xml.etree.ElementTree as ET

import pytest

from tableau.cli import main
from tableau.db.depot import ErreurDepot
from tableau.db.depot_schemas import ajouter_objet

from .test_edition_annuler_copier import _client, base  # noqa: F401  (fixture)
from .test_pro_panel_routage_dessine import pr  # noqa: F401  (fixture)
from .test_xml_projet import demo  # noqa: F401  (fixture)

S01 = "=A1+S01"


def _outils_pdf():
    pypdf = pytest.importorskip("pypdf")
    try:
        import cairosvg  # noqa: F401
    except (ImportError, OSError):
        pytest.skip("cairo absent")
    return pypdf


# --- PDF/A ----------------------------------------------------------------------------------------------------------

_NS = {"rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#", "pdfaid": "http://www.aiim.org/pdfa/ns/id/",
       "dc": "http://purl.org/dc/elements/1.1/", "xmp": "http://ns.adobe.com/xap/1.0/",
       "pdf": "http://ns.adobe.com/pdf/1.3/"}


def test_profil_icc_srgb():
    from tableau.exports.pdfa import profil_srgb

    icc = profil_srgb()
    assert len(icc) == int.from_bytes(icc[:4], "big") and len(icc) % 4 == 0
    assert icc[8] == 2 and icc[12:24] == b"mntrRGB XYZ " and icc[36:40] == b"acsp"
    assert profil_srgb() == icc                                       # toujours le même
    ImageCms = pytest.importorskip("PIL.ImageCms")
    from PIL import Image

    p = ImageCms.ImageCmsProfile(io.BytesIO(icc))
    assert ImageCms.getProfileDescription(p).strip() == "sRGB IEC61966-2.1"
    # mêmes couleurs que le sRGB de littleCMS
    t = ImageCms.buildTransform(p, ImageCms.createProfile("sRGB"), "RGB", "RGB")
    im = Image.new("RGB", (4, 1))
    couleurs = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (128, 64, 32)]
    im.putdata(couleurs)
    rendu = ImageCms.applyTransform(im, t)
    assert all(max(abs(a - b) for a, b in zip(rendu.getpixel((i, 0)), c)) <= 1 for i, c in enumerate(couleurs))


def _pdf_demo(session):
    from .test_cables import _scene

    scene = _scene(session)
    page = scene["page"]
    ajouter_objet(session, page, "texte", 40, 70, "Site", lien="https://exemple.ch")
    ajouter_objet(session, page, "texte", 40, 90, "Notice", lien="notices/relais a.pdf")
    ajouter_objet(session, page, "texte", 40, 100, "Plan", lien="/srv/plans/plan.pdf")
    return scene


def _verifier_pdfa(pypdf, contenu: bytes) -> dict:
    """Contrôle de structure PDF/A-2b (ce que veraPDF vérifierait d'abord) ; rend les annotations."""
    assert contenu.startswith(b"%PDF-1.") and b"%\xe2\xe3\xcf\xd3" in contenu[:20]   # en-tête et commentaire binaire
    lecteur = pypdf.PdfReader(io.BytesIO(contenu))
    assert not lecteur.is_encrypted
    ident = lecteur.trailer["/ID"]
    assert len(ident) == 2 and len(ident[0].original_bytes) == 16   # octets bruts : pypdf décode parfois en texte
    racine = lecteur.trailer["/Root"]
    (intention,) = racine["/OutputIntents"]
    intention = intention.get_object()
    assert intention["/S"] == "/GTS_PDFA1" and intention["/OutputConditionIdentifier"] == "sRGB IEC61966-2.1"
    icc = intention["/DestOutputProfile"].get_object()
    assert icc["/N"] == 3 and icc.get_data()[12:20] == b"mntrRGB "
    meta = racine["/Metadata"].get_object()
    assert "/Filter" not in meta and meta["/Subtype"] == "/XML"
    xmp = ET.fromstring(meta.get_data().split(b"?>", 1)[1].rsplit(b"<?xpacket", 1)[0])
    assert xmp.find(".//pdfaid:part", _NS).text == "2" and xmp.find(".//pdfaid:conformance", _NS).text == "B"
    info = lecteur.trailer["/Info"].get_object()
    assert xmp.find(".//dc:title/rdf:Alt/rdf:li", _NS).text == info["/Title"]
    assert xmp.find(".//xmp:CreatorTool", _NS).text == info["/Creator"]
    assert xmp.find(".//pdf:Producer", _NS).text == info["/Producer"]
    # dates : la même date dans /Info (D:AAAAMMJJHHMMSS+HH'MM') et dans le XMP (ISO 8601)
    d = str(info["/CreationDate"])
    iso = xmp.find(".//xmp:CreateDate", _NS).text
    assert d[2:6] == iso[:4] and d[6:8] == iso[5:7] and d[10:12] == iso[11:13] and d[12:14] == iso[14:16]
    assert info["/ModDate"] == info["/CreationDate"]
    annotations = []
    for page in lecteur.pages:
        res = page["/Resources"]
        for police in (res.get("/Font") or {}).values():
            police = police.get_object()
            if police["/Subtype"] == "/Type0":
                police = police["/DescendantFonts"][0].get_object()
            if police["/Subtype"] == "/Type3":
                continue
            fd = police["/FontDescriptor"].get_object()
            assert any(k in fd for k in ("/FontFile", "/FontFile2", "/FontFile3")), police["/BaseFont"]  # incorporée
        for a in page.get("/Annots") or []:
            a = a.get_object()
            assert a["/F"] == 4                                        # imprimable
            if "/A" in a:
                assert a["/A"]["/S"] in ("/URI", "/GoTo")               # pas de /Launch ni de JavaScript
            annotations.append(a)
    assert b"/JavaScript" not in contenu and b"/Launch" not in contenu and b"/Interpolate true" not in contenu
    return {"annotations": annotations, "lecteur": lecteur}


def test_pdfa_structure(session):
    from tableau.exports.pdf import exporter_pdf

    pypdf = _outils_pdf()
    scene = _pdf_demo(session)
    normal = exporter_pdf(session, scene["projet"])
    assert b"/OutputIntents" not in normal and b"pdfaid" not in normal     # désactivé par défaut
    contenu = exporter_pdf(session, scene["projet"], pdfa=True, zoom=120, appareils=True)
    r = _verifier_pdfa(pypdf, contenu)
    uris = {str(a["/A"]["/URI"]) for a in r["annotations"] if "/A" in a}
    # les documents (/Launch, interdit en PDF/A) deviennent des liens URI : relatif encodé, absolu en file:
    assert {"https://exemple.ch", "notices/relais%20a.pdf", "file:///srv/plans/plan.pdf"} <= uris
    assert r["lecteur"].outline                                           # signets gardés


def test_pdfa_refuse_les_documents_lies(session, tmp_path):
    from tableau.exports.pdf import exporter_pdf_documents

    _outils_pdf()
    scene = _pdf_demo(session)
    with pytest.raises(ErreurDepot) as e:
        exporter_pdf_documents(session, scene["projet"], dossier=tmp_path, pdfa=True)
    assert "PDF/A" in str(e.value)


def test_pdfa_api_et_cli(base, tmp_path, capsys):  # noqa: F811
    pypdf = _outils_pdf()
    url, projet = base
    c = _client(url)
    page = c.post(f"/projets/{projet}/pages", json={"numero": "9", "nom": "Archive", "structure": S01}).json()["id"]
    assert c.post(f"/pages/{page}/objets", json={"type": "texte", "x": 40, "y": 40, "contenu": "Notice",
                                                 "lien": "notice.pdf"}).status_code == 200
    r = c.get(f"/projets/{projet}/pdf", params={"pdfa": "true"})
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    _verifier_pdfa(pypdf, r.content)
    r = c.get(f"/projets/{projet}/pdf", params={"pdfa": "true", "documents": "true"}, headers={"Accept-Language": "de"})
    assert r.status_code == 422 and "Verknüpfte Dokumente" in r.json()["detail"]
    sortie = tmp_path / "a.pdf"
    assert main(["--db", url, "pdf", "demo", "P1", "--pdfa", "--sortie", str(sortie)]) == 0
    _verifier_pdfa(pypdf, sortie.read_bytes())
    capsys.readouterr()


def _verapdf() -> list[str] | None:
    """Commande de veraPDF : `TABLEAU_VERAPDF` (par exemple `flatpak run --command=verapdf org.verapdf.veraPDF`), sinon
    `verapdf` du PATH ; `None` : absent (le test est sauté)."""
    if os.environ.get("TABLEAU_VERAPDF"):
        return shlex.split(os.environ["TABLEAU_VERAPDF"])
    return [shutil.which("verapdf")] if shutil.which("verapdf") else None


def test_pdfa_valide_par_verapdf(session, tmp_path):
    from tableau.exports.pdf import exporter_pdf

    commande = _verapdf()
    if commande is None:
        pytest.skip("veraPDF absent (TABLEAU_VERAPDF ou verapdf dans le PATH)")
    _outils_pdf()
    scene = _pdf_demo(session)
    fichier = tmp_path / "pdfa.pdf"
    fichier.write_bytes(exporter_pdf(session, scene["projet"], pdfa=True, zoom=120, appareils=True))
    r = subprocess.run([*commande, "--flavour", "2b", "--format", "text", str(fichier)], capture_output=True, text=True,
                       timeout=300)
    assert "PASS" in r.stdout, r.stdout + r.stderr


# --- hachure pleine à îlots (surface trouée du dessin libre) --------------------------------------------------------

CARRE = [(40, 40), (120, 40), (120, 120), (40, 120)]
TROU = [(60, 60), (100, 60), (100, 100), (60, 100)]
ILE = [(75, 75), (85, 75), (85, 85), (75, 85)]


@pytest.fixture
def graphique(session):
    from tableau.db.depot_projets import creer_projet
    from tableau.db.depot_schemas import creer_page

    from .test_projets import charger_demo

    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Plan")
    return creer_page(session, p, "1", "Plan", type_="graphique")


def _trouee(session, page, **k):
    (x, y), *suite = CARRE
    return ajouter_objet(session, page, "polyligne", x, y, points=suite, ferme=True, rempli=True,
                         ilots=[TROU, [*ILE, ILE[0]]], **k)


def test_ilots_saisis_controles_et_deplaces(session, graphique):
    from tableau.db.depot_schemas import deplacer

    o = _trouee(session, graphique)
    assert o.ilots == [[list(p) for p in TROU], [list(p) for p in ILE]]          # dernier sommet = premier : retiré
    with pytest.raises(ErreurDepot, match="polyligne fermée"):
        ajouter_objet(session, graphique, "polyligne", 0, 0, points=[(10, 0), (10, 10)], ilots=[TROU])
    with pytest.raises(ErreurDepot, match="rectangle"):
        ajouter_objet(session, graphique, "rectangle", 0, 0, largeur=10, hauteur=10, ilots=[TROU])
    with pytest.raises(ErreurDepot, match="trois au moins"):
        ajouter_objet(session, graphique, "polyligne", 0, 0, points=[(10, 0), (10, 10)], ferme=True,
                      ilots=[[(1, 1), (2, 2), (1, 1)]])
    deplacer(session, o, 50, 40)                                                 # les îlots suivent
    assert o.ilots[0][0] == [70, 60] and o.ilots[1][2] == [95, 85]


def test_ilots_svg_pdf_et_dxf(session, graphique):
    import ezdxf

    from tableau.db.depot_schemas import calculer_schema
    from tableau.exports.dxf import exporter_dxf_page
    from tableau.schemas.rendu import rendre_page

    o = _trouee(session, graphique)
    svg = rendre_page(graphique, calculer_schema(session, graphique.projet))
    morceau = svg[svg.index(f'data-id="{o.id}"'):]
    morceau = morceau[:morceau.index("</g>")]
    assert 'fill-rule="evenodd"' in morceau and "fill:#000;fill-rule:evenodd" in morceau
    assert "M40,40 L120,40 L120,120 L40,120 Z M60,60" in morceau and morceau.count("Z") == 3
    assert 'data-ilots="60,60 100,60 100,100 60,100|75,75 85,75 85,85 75,85"' in morceau
    # DXF : une hachure pleine, frontière extérieure et deux frontières intérieures (style normal : pair-impair)
    doc = ezdxf.read(io.StringIO(exporter_dxf_page(session, graphique).decode("cp1252")))
    hachures = [h for h in doc.modelspace().query("HATCH") if len(h.paths) == 3]
    assert len(hachures) == 1
    h = hachures[0]
    assert h.dxf.solid_fill == 1 and h.dxf.hatch_style == 0
    assert [p.path_type_flags & 1 for p in h.paths] == [1, 0, 0]                 # extérieure, puis les îlots
    # PDF (rendu par cairo) : la surface trouée, le trou blanc, l'île noire en son centre
    try:
        import cairosvg
    except (ImportError, OSError):
        pytest.skip("cairo absent")
    from PIL import Image

    largeur = float(svg.split('viewBox="')[1].split()[2])
    im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=840))).convert("L")
    k = im.width / largeur

    def gris(x, y):
        return im.getpixel((round(x * k), round(y * k)))

    assert gris(50, 80) < 80 and gris(68, 80) > 180 and gris(80, 80) < 80     # plein, trou, île


def test_ilots_import_dxf_et_xml(session, graphique):
    import ezdxf

    from tableau.db.depot_dxf import importer_dxf, surfaces_trouees
    from tableau.exports.xml_projet import exporter_xml

    # rangement pair-impair des contours : deux surfaces (le carré troué, l'île) et un triangle à part
    triangle = [(200, 0), (210, 0), (210, 10)]
    assert surfaces_trouees([TROU, CARRE, ILE, triangle]) == [(CARRE, [TROU]), (ILE, []), (triangle, [])]
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4
    h = doc.modelspace().add_hatch()
    for c in (CARRE, TROU, ILE):
        h.paths.add_polyline_path(c, is_closed=True)
    tampon = io.StringIO()
    doc.write(tampon)
    r = importer_dxf(session, graphique, tampon.getvalue().encode(), x=0, y=200)
    assert r["ilots"] == 1 and any("surface trouée" in m for m in r["remarques"])
    remplis = sorted((o for o in graphique.objets if o.rempli), key=lambda o: len(o.ilots or []))
    assert len(remplis) == 2 and remplis[0].ilots is None and len(remplis[1].ilots) == 1
    assert remplis[1].ilots[0][0] == [60, 140]                                   # y retourné depuis le point d'insertion
    xml = exporter_xml(session, graphique.projet)
    assert xml.count(b"<ilot>") == 1


def test_ilots_cli_et_api(base, capsys):  # noqa: F811
    url, projet = base
    c = _client(url)
    page = c.post(f"/projets/{projet}/pages", json={"numero": "8", "nom": "Plan", "type": "graphique",
                                                    "structure": S01}).json()["id"]
    r = c.post(f"/pages/{page}/objets", json={"type": "polyligne", "x": 40, "y": 40, "points": CARRE[1:], "ferme": True,
                                              "rempli": True, "ilots": [TROU]})
    assert r.status_code == 200, r.text
    r = c.post(f"/pages/{page}/objets", json={"type": "rectangle", "x": 40, "y": 40, "ilots": [TROU]},
               headers={"Accept-Language": "en"})
    assert r.status_code == 422 and "closed polyline" in r.json()["detail"]
    assert 'fill-rule="evenodd"' in c.get(f"/pages/{page}.svg").text
    assert main(["--db", url, "--acteur", "DR", "page", "dessin", "demo", "P1", f"{S01}/8", "polyligne", "0", "0", "--point", "50,0",
                 "--point", "50,50", "--point", "0,50", "--ferme", "--rempli", "--ilot", "10,10;20,10;20,20"]) == 0
    capsys.readouterr()
    assert c.get(f"/pages/{page}.svg").text.count('fill-rule="evenodd"') == 2


def test_ilots_dans_une_macro_tournee_et_retournee(session, graphique):
    from tableau.bibliotheque.macros import _objet
    from tableau.db.depot_macros import _objet_macro, _poser_objet

    o = _trouee(session, graphique)
    m = _objet_macro(o, 40, 40)                                               # relatif au point d'insertion
    assert m.ilots[0][0] == (20, 20)
    d = m.model_dump(mode="json")
    _objet(d, 90, True)                                                       # retourné puis tourné d'un quart de tour
    assert d["ilots"][0][0] == [-20, -20] and d["ilots"][1][2] == [-45, -45]
    pose = _poser_objet(session, graphique, type(m).model_validate(d), 200, 200)
    assert pose.ilots[0][0] == [180, 180] and pose.rempli and pose.ferme


# --- sens de report horizontal du cadre (NFPA) ----------------------------------------------------------------------


def _profil_nfpa(copie_demo):
    """Profil de démonstration dont le cadre A3 a le sens de report horizontal (NFPA : chemins par ligne)."""
    f = copie_demo / "standard" / "cartouche.yaml"
    texte = f.read_text(encoding="utf-8")
    ancien = 'lignes: [A, B, C, D, E, F]}'
    assert ancien in texte
    f.write_text(texte.replace(ancien, 'lignes: ["1", "2", "3", "4", "5", "6"]}\n    sens_report: horizontal', 1),
                 encoding="utf-8")
    return copie_demo


def test_cadre_chemin_par_colonne_ou_par_ligne():
    from tableau.schemas.geometrie import Cadre

    iec = Cadre.depuis_gabarit("A3", "paysage", [str(i) for i in range(1, 9)], list("ABCDEF"))
    nfpa = Cadre.depuis_gabarit("A3", "paysage", [str(i) for i in range(1, 9)], [str(i) for i in range(1, 7)], True)
    assert iec.chemin(100, 40) == "2" and iec.chemin(100, 200) == "2"           # vertical : la colonne
    assert nfpa.chemin(100, 40) == "1" and nfpa.chemin(100, 200) == "5"         # horizontal : la ligne
    assert nfpa.chemin(380, 40) == "1" and nfpa.colonne(380) == "8"


def test_nfpa_renvois_croises_et_numerotation_par_ligne(session, copie_demo):
    from tableau.db.depot_liaisons import _valeurs
    from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_projet
    from tableau.db.depot_reperes import _valeurs_page
    from tableau.db.depot_schemas import calculer_schema
    from tableau.standard.schema import GabaritCartouche

    from .test_projets import charger_demo
    from .test_schemas import _schema

    # le standard n'écrit pas le sens vertical (défaut) : l'empreinte des profils existants ne change pas
    g = GabaritCartouche(code="x", format="A3", grille={"colonnes": ["1"], "lignes": ["A"]})
    assert "sens_report" not in g.model_dump()
    charger_demo(session, _profil_nfpa(copie_demo))
    p = creer_projet(session, "demo", "P1", "Projet NFPA")
    ajouter_appareil(session, p, identifiant="-G1", structure=S01, article="volta:PS-24-5")
    ajouter_appareil(session, p, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    ajouter_bornes(session, ajouter_appareil(session, p, identifiant="-X1", structure=S01), "acme:TB-2.5-GR", 4)
    s = _schema(session, p)
    sc = calculer_schema(session, p)
    # même schéma que l'essai IEC de test_schemas (/22.2, /21.2, /22.2, /21.1) : ici la ligne de chaque objet
    assert [r.texte for r in sc.renvois_interruption[s["i21"].id]] == ["/22.2"]   # i22 en y = 70 : ligne 2
    assert [r.texte for r in sc.renvois_interruption[s["i22"].id]] == ["/21.3"]   # i21 en y = 100 : ligne 3
    assert [e.renvoi.texte for e in sc.miroirs[s["k1"].id]] == ["/22.1"]          # contact en y = 40
    assert [r.texte for r in sc.renvois_placement[s["contact"].id]] == ["/21.2"]  # bobine en y = 80
    # jeton {colonne} du repère et de la numérotation des liaisons : le chemin (la ligne)
    assert _valeurs_page(s["p21"], 30, 80)["colonne"] == "2"
    connexion = next(c for c in sc.resultat.connexions if c.cle == ("=A1+S01-G1:-", "=A1+S01-K1:A2"))
    v = _valeurs(session, sc, connexion)
    assert v["colonne"] == v["ligne"]


# --- alignement sur une arête au bout raccordé (tracé dessiné 3D) ---------------------------------------------------


def test_sens_effectif_meme_calcul_dans_l_editeur():
    import json
    import subprocess
    from pathlib import Path

    from tableau import courbe_trace

    if not shutil.which("node"):
        pytest.skip("node absent")
    assert courbe_trace.sens_effectif(((0, -1, 0), (0, 1, 0)), [1, 0, 0], None) == ((1.0, 0.0, 0.0), (0, 1, 0))
    assert courbe_trace.sens_effectif(((0, -1, 0), None), None, [0, 0, 1]) == ((0, -1, 0), (-0.0, -0.0, -1.0))
    assert courbe_trace.sens_effectif(None, None, None) is None
    js = Path(__file__).resolve().parents[1] / "src" / "tableau" / "editeur" / "courbe_trace.js"
    script = (f"import * as c from {json.dumps(js.as_uri())};\n"
              "console.log(JSON.stringify([c.sensEffectif([[0, -1, 0], [0, 1, 0]], [1, 0, 0], null),"
              " c.sensEffectif([[0, -1, 0], null], null, [0, 0, 1]), c.sensEffectif(null, null, null)]));\n")
    sortie = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True,
                                       check=True).stdout)
    assert sortie == [[[1, 0, 0], [0, 1, 0]], [[0, -1, 0], [0, 0, -1]], None]


def test_bouts_alignes_routes_memorises_et_relus(pr, session):  # noqa: F811
    from tableau import courbe_trace
    from tableau.db.depot_routage import imposer_trace, lire_traces, router
    from tableau.db.schemas import TraceRoutage

    from .test_pro_panel_routage import A1, G1P, _fil
    from .test_pro_panel_routage_dessine import CLE

    face = pr["face"]
    points = [{"point": [70, 600, 34.5], "porteur": "G3"}, {"point": [300, 730, 34.5], "porteur": "G1"}]
    imposer_trace(session, face, CLE, points=points)
    f = _fil(router(session, face), G1P, A1)
    assert f["sens"] == [[0, -1, 0], [0, 1, 0]]
    # départ aligné sur une arête horizontale (vers la droite), arrivée sur une arête verticale (en montant)
    imposer_trace(session, face, CLE, points=points, aligne_depart=[5, 0, 0], aligne_arrivee="0,-1,0")
    t = session.query(TraceRoutage).one()
    assert t.points[0][3]["aligne_depart"] == [1, 0, 0] and t.points[-1][3]["aligne_arrivee"] == [0, -1, 0]
    assert t.points[0][3]["ancrage"]                                      # les autres options gardées
    (lu,) = lire_traces(session, face)
    assert lu["aligne_depart"] == [1, 0, 0] and lu["aligne_arrivee"] == [0, -1, 0]
    g = _fil(router(session, face), G1P, A1)
    assert g["statut"] == "route" and g["trace"]["aligne_depart"] == [1, 0, 0]
    assert g["sens"] == [[0, -1, 0], [0, 1, 0]]                             # les raccordements eux-mêmes : inchangés
    a, b = g["bouts"]
    c = courbe_trace.construire([tuple(a), (70, 600, 34.5), (300, 730, 34.5), tuple(b)], [None, None],
                                ((1, 0, 0), (0, 1, 0)))
    assert g["longueur_reseau"] == round(courbe_trace.longueur(c), 1) != f["longueur_reseau"]
    assert g["points"][1][0] > a[0] and abs(g["points"][1][1] - a[1]) < 1   # le fil part vers la droite
    # refus : direction nulle ou illisible ; alignement d'un bout sans tracé dessiné
    with pytest.raises(ErreurDepot, match="direction illisible"):
        imposer_trace(session, face, CLE, points=points, aligne_depart=[0, 0, 0])
    with pytest.raises(ErreurDepot, match="tracé dessiné"):
        imposer_trace(session, face, CLE, passages="G1", aligne_depart=[1, 0, 0])


def test_bouts_alignes_api_cli_et_editeur(fabrique, url_base, capsys):
    from tableau.cli import main

    from .test_pro_panel_routage_dessine import CLE, _base_fichier

    url, _face = _base_fichier(fabrique, url_base)
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "implantation", "trace", "demo", "P1", "31", CLE, "--points", "70,600,34.5@G3;300,730,34.5@G1",
                 "--aligne-depart", "1,0,0", "--aligne-arrivee", "0,-2,0"]) == 0
    sortie = capsys.readouterr().out
    assert "départ aligné sur l'arête 1,0,0" in sortie and "arrivée alignée sur l'arête 0,-1,0" in sortie
    from pathlib import Path

    dossier = Path(__file__).resolve().parents[1] / "src" / "tableau" / "editeur"
    js = (dossier / "editeur.js").read_text(encoding="utf-8")
    v3d = (dossier / "visionneuse3d.js").read_text(encoding="utf-8")
    assert "...boutsDessin(e)" in js and js.count("...boutsDessin(e)") == 2   # 3D et vue de face
    assert "retirerAlignementBout2d()" in js and "v.retirerAlignementBout()" in js
    assert "sensEffectif(dessin.sens, dessin.bouts.depart, dessin.bouts.arrivee)" in v3d
    for cle in ("dessin_aligner_bout", "dessin_bout_aligne_fait", "dessin_bout_libre", "dessin_depart", "dessin_arrivee"):
        assert js.count(f"{cle}:") == 3


# --- STEP : couleurs et structure d'assemblage (lecteur XDE d'OpenCASCADE) ------------------------------------------

OCP_ABSENT = importlib.util.find_spec("OCP") is None
sans_ocp = pytest.mark.skipif(OCP_ABSENT, reason="OpenCASCADE (OCP) absent : extra `step` (uv sync --extra step)")


def _step_assemblage(chemin, externe: bool = False) -> bytes:
    """Assemblage « bornier » : la pièce « borne » (pavé 6 × 40 × 30, rouge) posée deux fois (x = 0 et x = 10) par
    occurrence, une face de la borne en jaune ; un sous-assemblage « butée » (pavé bleu) à x = 30."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.gp import gp_Pnt, gp_Trsf, gp_Vec
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.Interface import Interface_Static
    from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
    from OCP.STEPCAFControl import STEPCAFControl_Writer
    from OCP.STEPControl import STEPControl_AsIs
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDocStd import TDocStd_Document
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.XCAFDoc import XCAFDoc_ColorSurf, XCAFDoc_DocumentTool

    def place(x):
        t = gp_Trsf()
        t.SetTranslation(gp_Vec(x, 0, 0))
        return TopLoc_Location(t)

    doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    formes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    couleurs = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    borne = BRepPrimAPI_MakeBox(gp_Pnt(0, 0, 0), 6, 40, 30).Shape()
    piece = formes.AddShape(borne, False)
    TDataStd_Name.Set_s(piece, TCollection_ExtendedString("borne", True))
    couleurs.SetColor(piece, Quantity_Color(0.8, 0.1, 0.1, Quantity_TOC_RGB), XCAFDoc_ColorSurf)
    face = TopExp_Explorer(borne, TopAbs_FACE).Current()
    couleurs.SetColor(formes.AddSubShape(piece, face), Quantity_Color(1, 0.9, 0, Quantity_TOC_RGB), XCAFDoc_ColorSurf)
    butee = formes.AddShape(BRepPrimAPI_MakeBox(gp_Pnt(0, 0, 0), 8, 40, 30).Shape(), False)
    TDataStd_Name.Set_s(butee, TCollection_ExtendedString("butée", True))
    sous = formes.NewShape()
    TDataStd_Name.Set_s(sous, TCollection_ExtendedString("fin", True))
    c = formes.AddComponent(sous, butee, place(0))
    couleurs.SetColor(c, Quantity_Color(0.1, 0.2, 0.9, Quantity_TOC_RGB), XCAFDoc_ColorSurf)
    racine = formes.NewShape()
    TDataStd_Name.Set_s(racine, TCollection_ExtendedString("bornier", True))
    for x in (0, 10):
        formes.AddComponent(racine, piece, place(x))
    formes.AddComponent(racine, sous, place(30))
    formes.UpdateAssemblies()
    Interface_Static.SetCVal_s("write.step.schema", "AP214IS")
    ecrivain = STEPCAFControl_Writer()
    ecrivain.SetNameMode(True)
    ecrivain.SetColorMode(True)
    assert ecrivain.Transfer(doc, STEPControl_AsIs) and ecrivain.Write(str(chemin)) == IFSelect_RetDone
    contenu = chemin.read_bytes()
    if externe:  # une référence externe déclarée : le lecteur simple, qui ne la suit pas
        contenu = contenu.replace(b"ENDSEC;\nEND-ISO", b"#99999=DOCUMENT_FILE('x','',$,#1,'','');\nENDSEC;\nEND-ISO", 1)
    return contenu


def _noeuds(glb):
    from tableau.bibliotheque.modeles_3d import entetes_glb

    return entetes_glb(glb)[0]


@sans_ocp
def test_step_xde_couleurs_et_structure(tmp_path):
    from tableau.bibliotheque import modeles_3d as m3d
    from tableau.bibliotheque import step

    step._CACHE.clear()
    contenu = _step_assemblage(tmp_path / "bornier.stp")
    glb = step.convertir(contenu)
    g = _noeuds(glb)
    noms = [n.get("name") for n in g["nodes"]]
    assert noms[0] == "bornier" and noms.count("borne") == 2 and "fin" in noms and "butée" in noms  # l'arbre, nommé
    racine = g["nodes"][0]
    assert len(racine["children"]) == 3
    m = m3d.lire(glb, "glb")
    couleurs = {tuple(round(c, 2) for c in p.couleur[:3]) for p in m.primitives if p.couleur}
    assert {(0.8, 0.1, 0.1), (1.0, 0.9, 0.0), (0.1, 0.2, 0.9)} <= couleurs                  # pièce, face, occurrence
    # chaque occurrence à sa place : bornes à x = 0 et 10, butée à x = 30 (mètres dans le glTF)
    debuts = sorted({round(min(p[0] for p in pr.positions) * 1000) for pr in m.primitives})
    assert debuts == [0, 10, 30]
    assert m3d.boite(m, m3d.matrice_modele(None, "glb", (0, 0, 0))) == ((0, 0, 0), (38, 40, 30))
    # référence externe déclarée : lecteur simple, une forme sans couleur (rien n'est suivi)
    step._CACHE.clear()
    simple = m3d.lire(step.convertir(_step_assemblage(tmp_path / "b2.stp", externe=True)), "glb")
    assert all(p.couleur is None for p in simple.primitives) and len(_noeuds(step.convertir(
        _step_assemblage(tmp_path / "b3.stp", externe=True)))["nodes"]) == 1


# --- constats de l'import et de la fusion XML au catalogue ----------------------------------------------------------


def test_constats_de_la_fusion_xml_traduits(demo):  # noqa: F811
    from tableau.constats import LANGUE
    from tableau.db.depot_xml import fusionner_xml
    from tableau.exports.xml_projet import exporter_xml

    from .test_dxf_terrain import _dessin_seul
    from .test_xml_projet import _projet

    p = _projet(demo)
    xml = _dessin_seul(exporter_xml(demo, p))
    jeton = LANGUE.set("de")
    try:
        r = fusionner_xml(demo, p, xml, "ajouter", ecrire=False)
    finally:
        LANGUE.reset(jeton)
    c = next(x for x in r["constats"] if x["regle"] == "import.page_renumerotee")
    assert "déjà dans le projet : insérée en" in c["message"]                 # texte source : français
    assert "bereits im Projekt: als" in c["texte"] and c["gabarit"] == "import.page_renumerotee"
    assert set(c["parametres"]) == {"avant", "nom"}
    en = fusionner_xml(demo, p, xml, "ajouter", ecrire=False)                  # langue d'affichage par défaut
    assert next(x for x in en["constats"] if x["regle"] == "import.page_renumerotee")["texte"] == c["message"]


# --- aide de la ligne de commande en FR/DE/EN -----------------------------------------------------------------------


def test_aide_au_catalogue_dans_les_trois_langues():
    import re

    from tableau.cli import construire_parseur
    from tableau.cli_aide import ARGPARSE, aides
    from tableau.constats import catalogue

    textes = {k: getattr(o, a) for k, o, a in aides(construire_parseur())}
    assert len(textes) > 550
    fr = catalogue("fr")
    cles = {k for k in fr if k.startswith("aide.") and not k.startswith("aide.argparse.")}
    assert cles == set(textes), "clés d'aide du catalogue et du parseur différentes (aide changée dans le code ?)"
    for k, t in textes.items():
        assert fr[k] == t, f"catalogue français différent du code pour {k}"
    for langue in ("de", "en"):
        cat = catalogue(langue)
        for k in [*textes, *ARGPARSE]:
            assert cat[k].strip(), f"{langue} : {k} vide"
            assert "ß" not in cat[k], f"{langue} : « ß » dans {k}"
            assert not re.search(r"\s:(?!:)", cat[k]), f"{langue} : espace avant « : » dans {k}"
        assert sum(cat[k] != fr[k] for k in textes) > 500                       # traduits, pas recopiés
        for k, anglais in ARGPARSE.items():                                    # mêmes paramètres qu'argparse
            assert re.findall(r"%\(\w+\)[sr]|%s", cat[k]) == re.findall(r"%\(\w+\)[sr]|%s", anglais)


def test_aide_et_erreurs_de_saisie_dans_la_langue(capsys, monkeypatch):
    for langue, attendu, erreur in (("de", "Aufruf: tableau pdf", "Fehler: folgende Argumente sind erforderlich"),
                                    ("en", "usage: tableau pdf", "error: the following arguments are required"),
                                    ("fr", "utilisation : tableau pdf", "erreur : arguments requis")):
        with pytest.raises(SystemExit):
            main(["--langue", langue, "pdf", "--help"])
        sortie = capsys.readouterr().out
        assert attendu in sortie
        assert {"de": "PDF/A-2b für die Archivierung", "en": "PDF/A-2b for archiving",
                "fr": "PDF/A-2b pour l'archivage"}[langue] in sortie
        with pytest.raises(SystemExit):
            main([f"--langue={langue}", "pdf"])
        assert erreur in capsys.readouterr().err
    monkeypatch.setenv("LANG", "de_CH.UTF-8")                                  # sans --langue : LANG
    with pytest.raises(SystemExit):
        main(["page", "--help"])
    assert "Seiten des Projekts" in capsys.readouterr().out


