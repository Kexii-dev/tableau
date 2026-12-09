"""Recette n° 6, remarques laissées (docs/recette-2026-11-20-n6.md) : nombres des rapports et des exports au séparateur
décimal de la langue du projet ; raison d'un tracé impossible redite dans la barre de l'outil ; barre de dessin 3D à
800 px ; Échap qui quitte l'outil ; segment d'un tracé dessiné qui traverse un appareil ; raccordement diagonal et
tracé dans les plages réglés dans le dialogue « Router les fils »."""

from __future__ import annotations

import csv
import io
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tableau.db.depot_rapports import ajouter_rapport, generer, texte_cellule
from tableau.exports.moteur import exporter
from tableau.expressions import evaluer_valeur
from tableau.standard.schema import GabaritExport

from .test_pro_panel_routage_dessine import pr  # noqa: F401 (fixture)

EDITEUR = Path(__file__).resolve().parents[1] / "src" / "tableau" / "editeur"
JS = EDITEUR / "courbe_trace.js"

# --- remarque 3 : nombres au séparateur décimal de la langue -----------------------------------------------------------


def _gabarit(delimiteur: str = ";") -> GabaritExport:
    return GabaritExport.model_validate({
        "code": "fils", "type": "schema", "formats": ["csv", "xlsx"], "delimiteur": delimiteur,
        "feuilles": [{"nom": "Fils", "cellules": [{"cellule": "A1", "valeur": '"Section " + texte(connexions[0].section)'}],
                      "tableau": {"source": "connexions", "origine": "A3", "colonnes": [
                          {"entete": "Section", "valeur": "ligne.section"},
                          {"entete": "Texte", "valeur": 'joindre(" ", ligne.section, "mm²")'},
                          {"entete": "Somme", "valeur": '"L = " + ligne.longueur'},
                          {"entete": "Rang", "valeur": "ligne.rang"}]}}]})


def _contexte(langue: str) -> dict:
    return {"projet": {"code": "P1", "langue": langue},
            "connexions": [{"section": 1.5, "longueur": 763.6, "rang": 1}, {"section": 10.0, "longueur": 2.0, "rang": 2}]}


@pytest.mark.parametrize(("langue", "attendu"), [("fr", "1,5"), ("de", "1,5"), ("en", "1.5")])
def test_csv_au_separateur_de_la_langue(langue, attendu):
    _, contenu = exporter(_gabarit(), _contexte(langue), "csv")
    lignes = list(csv.reader(io.StringIO(contenu.decode("utf-8-sig")), delimiter=";"))
    assert lignes[0] == ["Section", "Texte", "Somme", "Rang"]
    sep = attendu[1]
    assert lignes[1] == [attendu, f"{attendu} mm²", f"L = 763{sep}6", "1"]
    assert lignes[2] == ["10", f"10{sep}0 mm²", f"L = 2{sep}0", "2"]


def test_csv_en_virgules_garde_le_point():
    """Séparateur de champ « , » : les nombres gardent le point (la virgule ne sépare que les champs)."""
    _, contenu = exporter(_gabarit(","), _contexte("fr"), "csv")
    lignes = list(csv.reader(io.StringIO(contenu.decode("utf-8-sig")), delimiter=","))
    assert lignes[1][0] == "1.5"


def test_xlsx_garde_des_nombres():
    import openpyxl

    _, contenu = exporter(_gabarit(), _contexte("de"), "xlsx")
    ws = openpyxl.load_workbook(io.BytesIO(contenu))["Fils"]
    assert ws["A4"].value == 1.5 and isinstance(ws["A4"].value, float)  # nombre du tableur, pas un texte
    assert ws["B4"].value == "1,5 mm²" and ws["A1"].value == "Section 1,5"  # textes composés : la langue


def test_expression_au_separateur_demande():
    ctx = {"x": 1.5, "n": 3}
    assert evaluer_valeur('texte(x) + " / " + n', ctx) == "1.5 / 3"
    assert evaluer_valeur('texte(x) + " / " + n', ctx, decimal=",") == "1,5 / 3"
    assert evaluer_valeur('joindre("-", x, n)', ctx, decimal=",") == "1,5-3"
    assert evaluer_valeur("x", ctx, decimal=",") == 1.5  # la valeur reste un nombre


def test_texte_cellule():
    assert texte_cellule(1.5) == "1.5" and texte_cellule(1.5, ",") == "1,5" and texte_cellule([0.75, 2.5], ",") == "0,75, 2,5"
    assert texte_cellule(16.0, ",") == "16" and texte_cellule(3, ",") == "3"


@pytest.mark.parametrize(("langue", "attendu"), [("fr", "2,5"), ("de", "2,5"), ("en", "2.5")])
def test_liste_de_liaisons_dans_la_langue(session, langue, attendu):
    from .test_cables import _scene

    from tableau.db.depot_schemas import definir_liaison

    sc = _scene(session)
    projet = sc["projet"]
    definir_liaison(session, sc["page"], 60, 110, section=2.5)  # liaison -X1:1 → -B1 en 2,5 mm²
    projet.langue = langue
    session.flush()
    r = ajouter_rapport(session, projet, "liste-liaisons", "R1", structure="=A1&RAP")
    pages = generer(session, r)
    k = [c["entete"] for c in pages[0].contenu["colonnes"]].index(
        {"fr": "Section", "de": "Querschnitt", "en": "Cross-section"}[langue])  # en-tête dans la langue (recette n° 7)
    sections = {ligne[k] for p in pages for ligne in p.contenu["lignes"]} - {""}
    assert attendu in sections and not {s for s in sections if ("." if attendu == "2,5" else ",") in s}


# --- remarque 7 : segment d'un tracé dessiné au travers d'un appareil (vérification de collision) -------------------


def test_collision_segment_et_pave():
    from tableau import courbe_trace

    boite = ((0, 0, 0), (10, 10, 10))
    assert courbe_trace.traverse((-5, 5, 5), (15, 5, 5), *boite)  # au travers
    assert not courbe_trace.traverse((-5, 5, 10), (15, 5, 10), *boite)  # le long de la face : frôle
    assert not courbe_trace.traverse((-5, 5, 5), (-1, 5, 5), *boite)  # s'arrête avant
    assert not courbe_trace.traverse((5, 5, 10), (5, 5, 30), *boite)  # part de la face vers l'extérieur
    assert courbe_trace.traverse((5, 5, 10), (5, 5, -30), *boite)  # part de la face vers l'intérieur
    assert courbe_trace.collisions([(-5, 5, 5), (5, 30, 5), (25, 5, 5)], [boite, ((20, 0, 0), (30, 10, 10))]) == [1]


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
def test_meme_collision_dans_l_editeur():
    """L'outil de dessin de l'éditeur (courbe_trace.js) signale les mêmes objets traversés que le serveur."""
    from tableau import courbe_trace

    pts = [[-5, 5, 5], [5, 30, 5], [25, 5, 5], [25, 5, 30], [5, 5, 10.5], [5, 5, 40]]
    boites = [[[0, 0, 0], [10, 10, 10]], [[20, 0, 0], [30, 10, 10]], [[0, 0, 20], [10, 10, 30]]]
    script = (f"import * as c from {json.dumps(JS.as_uri())};\n"
              f"console.log(JSON.stringify(c.collisions({json.dumps(pts)}, {json.dumps(boites)})));\n")
    js = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True).stdout)
    assert js == courbe_trace.collisions([tuple(p) for p in pts], [(tuple(a), tuple(b)) for a, b in boites]) == [1, 2]


def _courbe_depuis_la_face(y0: float) -> list:
    """Fil qui part vers le bas d'un raccordement posé sur la face avant (z 120) d'un appareil 40 × 100 × 120, à `y0` mm
    de son bas, vers un point loin derrière (arrivée par l'avant)."""
    from tableau import courbe_trace

    return courbe_trace.points(courbe_trace.construire([(20, y0, 120), (20, -5, -200)], [], ((0, -1, 0), (0, 0, 1))))


APPAREIL = ((0, 0, 0), (40, 100, 120))


@pytest.mark.parametrize(("y0", "attendu"), [(20, []), (50, [0])])
def test_depart_dans_la_face_de_son_appareil(y0, attendu):
    """Le pavé qui porte le raccordement : la courbe qui sort de sa face et en écorne le bord (2 mm à 20 mm du bas) n'est
    pas une traversée ; celle qui y rentre franchement (12 mm à 50 mm du bas) en est une."""
    from tableau import courbe_trace

    pts = _courbe_depuis_la_face(y0)
    assert courbe_trace.collisions(pts, [APPAREIL]) == attendu
    assert any(courbe_trace.traverse(u, v, *APPAREIL, courbe_trace.MARGE_COLLISION) for u, v in zip(pts, pts[1:]))


def test_fil_direct_au_travers_de_son_propre_appareil():
    """-G1:+ (bas de la face avant de l'alimentation) → -F1:1 (haut du disjoncteur voisin, à droite et plus haut) en
    courbe directe, géométrie de l'implantation de démo : la courbe repasse au travers du corps de -G1, jusqu'à 15 mm
    de profondeur : une vraie traversée, signalée (le fil doit contourner l'appareil)."""
    from tableau import courbe_trace

    g1, f1 = ((110, 542.5, 12), (150, 667.5, 132)), ((150, 562.5, 12), (167.5, 647.5, 81))
    c = courbe_trace.construire([(123.33, 547.5, 132.0), (158.75, 642.5, 81.0)], [], ((0, -1, 0), (0, 1, 0)))
    assert courbe_trace.collisions(courbe_trace.points(c), [g1, f1]) == [0]


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
def test_meme_marge_de_raccordement_dans_l_editeur():
    from tableau import courbe_trace

    cas = [[list(p) for p in _courbe_depuis_la_face(y0)] for y0 in (20, 50)]
    script = (f"import * as c from {json.dumps(JS.as_uri())};\n"
              f"console.log(JSON.stringify({json.dumps(cas)}.map((p) => c.collisions(p, [{json.dumps(APPAREIL)}]))));\n")
    js = json.loads(subprocess.run(["node", "--input-type=module"], input=script, capture_output=True, text=True, check=True).stdout)
    assert js == [courbe_trace.collisions([tuple(p) for p in x], [APPAREIL]) for x in cas] == [[], [0]]


def test_trace_dessine_au_travers_d_un_appareil(pr, session):  # noqa: F811
    """Le tracé dessiné de base (de G3 droit vers G1, à la profondeur des goulottes) passe au travers de l'alimentation
    -G1 : il est routé, mais signalé (contrôle `implantation.trace_collision`, objets dans la scène) ; le même tracé qui
    longe les goulottes (G3 puis G1 par leur coin) ne l'est pas."""
    from tableau.db.depot_3d import scene
    from tableau.db.depot_routage import controler_routage, imposer_trace, router

    from .test_pro_panel_routage import A1, G1P, _fil
    from .test_pro_panel_routage_dessine import CLE, POINTS

    face, p = pr["face"], pr["projet"]
    imposer_trace(session, face, CLE, points=[POINTS[0], {"point": [70, 730, 34.5], "porteur": "G1"}, POINTS[1]])
    f = _fil(router(session, face), G1P, A1)
    assert f["statut"] == "route" and "collisions" not in f
    assert not [c for c in controler_routage(session, p) if c.regle == "implantation.trace_collision"]
    imposer_trace(session, face, CLE, points=POINTS)
    f = _fil(router(session, face), G1P, A1)
    assert f["statut"] == "route" and "-G1" in f["collisions"]
    (c,) = [c for c in controler_routage(session, p) if c.regle == "implantation.trace_collision"]
    assert c.message.startswith(f"{G1P} → {A1} : le tracé dessiné passe au travers de -G1")
    assert "führt durch -G1" in c.texte("de") and "passes through -G1" in c.texte("en")
    fil = next(x for x in scene(session, face)["fils"] if x["cle"] == f["cle"])
    assert "-G1" in fil["collisions"]


# --- remarques 4 et 7 (éditeur) : raison d'un tracé impossible et objets traversés dans la barre du dessin ------------


def _editeur() -> str:
    return (EDITEUR / "editeur.js").read_text(encoding="utf-8")


def _fonction(js: str, nom: str) -> str:
    debut = re.search(rf"^(?:async )?function {nom}\(", js, re.M)
    assert debut, nom
    return js[debut.start():js.index("\n}\n", debut.start()) + 3]


def _node(script: str, module: bool = True) -> list:
    options = ["--input-type=module"] if module else []
    sortie = subprocess.run(["node", *options], input=script, capture_output=True, text=True, timeout=30, check=True)
    return [json.loads(x) for x in sortie.stdout.splitlines() if x]


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
def test_barre_du_dessin_redit_la_raison_et_les_collisions():
    js = _editeur()
    pleins = re.search(r"^const OBJETS_PLEINS = .*;$", js, re.M).group(0)
    script = (f"import {{ collisions as collisionsCourbe }} from {json.dumps(JS.as_uri())};\n"
              "const t = (k, p) => (p ? `${k}${JSON.stringify(p)}` : k);\n"
              f"{pleins}\n{_fonction(js, 'objetsTraverses')}\n{_fonction(js, 'problemesDessin')}\n"
              "const f = { statut: 'trace_impossible', raison: 'plaque', manque: 'P1' }, pts = [[0, 0, 0], [1, 2, 3]];\n"
              "const scene = { elements: [{ type: 'appareil', nom: '-F1', x: 10, y: -5, z: -5, largeur: 10, hauteur: 10, profondeur: 10 },\n"
              "  { type: 'goulotte', nom: 'G1', x: 30, y: -5, z: -5, largeur: 10, hauteur: 10, profondeur: 10 }] };\n"
              "const e = { points: pts, trace: [[0, 0, 0], [50, 0, 0]] };\n"
              "console.log(JSON.stringify(problemesDessin(f, e, JSON.stringify(pts), scene)));\n"
              "console.log(JSON.stringify(problemesDessin(f, { ...e, points: [[0, 0, 0]] }, JSON.stringify(pts), { elements: [] })));\n"
              "console.log(JSON.stringify(problemesDessin({ statut: 'route' }, e, JSON.stringify(pts), scene)));\n")
    rouvert, modifie, route = _node(script)
    # Rouvert tel quel : la barre redit pourquoi le tracé est impossible ; -F1 traversé (la goulotte, un porteur, non).
    assert rouvert == ['statut_trace_impossible · raison_plaque{"m":"P1"}', 'dessin_collision{"o":"-F1"}']
    assert modifie == [] and route == ['dessin_collision{"o":"-F1"}']  # points changés : la raison n'est plus dite
    for nom, barre in (("afficherDessin", "#v3d-dessin-etat"), ("afficherTrace2d", "#trace2d-etat")):
        corps = _fonction(js, nom)
        assert "problemesDessin(" in corps and f'ecrireEtatDessin($("{barre}")' in corps
    assert "v.dessin.depart = JSON.stringify(" in _fonction(js, "commencerDessin")
    assert "etat.trace2d.depart = JSON.stringify(" in _fonction(js, "commencerTrace2d")
    assert "trace: fait.points" in _fonction(js, "etatTrace2d")
    assert "trace: fait.points" in (EDITEUR / "visionneuse3d.js").read_text(encoding="utf-8")
    liste = _fonction(js, "listeFils")
    assert 'li.classList.add("collision")' in liste and 'f.collisions?.length ? t("dessin_collision"' in liste


# --- remarque 5 : barre du dessin 3D hors du corps de la vue (elle ne couvre plus la liste des fils) ------------------


def test_barre_du_dessin_3d_sous_la_vue():
    html = (EDITEUR / "index.html").read_text(encoding="utf-8")
    corps = html[html.index('<div id="v3d-corps">'):]
    corps = corps[:corps.index("\n      </div>")]
    assert 'id="v3d-fils"' in corps and 'id="v3d-dessin"' not in corps
    assert html.index('<div id="v3d-corps">') < html.index('id="v3d-dessin"') < html.index('id="v3d-aide"')
    css = (EDITEUR / "editeur.css").read_text(encoding="utf-8")
    regle = re.search(r"^#v3d-dessin \{[^}]*\}", css, re.M).group(0)
    assert "position: absolute" not in regle and "flex-wrap: wrap" in regle


# --- remarque 6 : Échap quitte l'outil, Retour arrière retire le dernier point ---------------------------------------


def test_echap_quitte_l_outil_de_dessin():
    corps = _fonction(_editeur(), "clavier")
    assert 'else if (ev.key === "Escape") finirDessin3d();' in corps
    assert 'else if (ev.key === "Escape") choisirOutil("selection");' in corps
    assert "retirerPoint()) finirDessin3d" not in corps and "!retirerPoint2d(false)" not in corps
    assert 'ev.key === "Escape" && v.annulerAlignement()' in corps  # l'étape en cours (alignement) d'abord
    assert 'else if (ev.key === "Backspace" || ev.key === "Delete") v.retirerPoint();' in corps


# --- remarque 8 : réglages du routage dans le dialogue « Router les fils » -------------------------------------------


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
def test_dialogue_router_les_fils():
    js = _editeur()
    reglages = re.search(r"^const REGLAGES_ROUTAGE = \[[^\]]*\];$", js, re.M | re.S).group(0)
    script = ("const t = (k, p) => (p ? `${k}${JSON.stringify(p)}` : k);\n"
              "const nombre = (v) => +String(v).replace(',', '.');\n"
              "const nombreSaisi = (v) => (v === '' || v === null || v === undefined ? '' : String(v).replace('.', ','));\n"
              f"{reglages}\n{_fonction(js, 'champsRoutage')}\n{_fonction(js, 'corpsRoutage')}\n"
              "const lu = { standard: { reserve: 100, diagonale_section: 16, trace_plage: 'diagonal', courbure_longueur: false },\n"
              "             parametres: { surcharges: ['diagonale_section'], diagonale_section: 10, reserve: 100 } };\n"
              "const c = champsRoutage(lu);\n"
              "console.log(JSON.stringify(c.map((x) => [x.nom, x.type, x.valeur ?? null, x.indication ?? null])));\n"
              "console.log(JSON.stringify(c.find((x) => x.nom === 'trace_plage').options));\n"
              "console.log(JSON.stringify(corpsRoutage({ reserve: '', longueur_supplementaire: '', distance_max: '', tolerance_goulottes: '',\n"
              "  remplissage_max: '', remplissage_alerte: '', longueur_passage: '', rayon_facteur: '', diagonale_section: '2,5',\n"
              "  courbure_longueur: '', trace_plage: 'orthogonal' })));\n")
    champs, options, corps = _node(script, module=False)
    par_nom = {n: (ty, v, ind) for n, ty, v, ind in champs}
    assert par_nom["diagonale_section"] == ("nombre", "10", 'rg_standard{"v":"16"}')  # remplacé au dernier routage
    assert par_nom["reserve"] == ("nombre", "", 'rg_standard{"v":"100"}')  # vide : le standard
    assert par_nom["trace_plage"][:2] == ("liste", "") and par_nom["courbure_longueur"][:2] == ("liste", "")
    assert [o["valeur"] for o in options] == ["", "diagonal", "orthogonal"]
    assert options[0]["libelle"] == 'rg_standard{"v":"rg_diagonal"}'
    assert corps == {"diagonale_section": 2.5, "trace_plage": "orthogonal"}  # seuls les réglages saisis
    corps_router = _fonction(js, "routerFils")
    assert "saisir(" in corps_router and "corpsRoutage(v)" in corps_router


def test_routage_lu_donne_les_reglages_du_standard(session):
    from tableau.db.depot_routage import lire, router

    from .test_pro_panel_routage import _implantation
    from .test_schemas import _schema, projet_demo

    projet = projet_demo(session)
    _schema(session, projet)
    face = _implantation(session, projet)["face"]
    std = lire(session, face)["standard"]
    assert (std["diagonale_section"], std["trace_plage"], std["courbure_longueur"]) == (16, "diagonal", False)
    router(session, face, diagonale_section=10, trace_plage="orthogonal")  # ce que le dialogue envoie
    lu = lire(session, face)
    assert lu["parametres"]["surcharges"] == ["diagonale_section", "trace_plage"]
    assert (lu["parametres"]["diagonale_section"], lu["parametres"]["trace_plage"]) == (10, "orthogonal")
    assert lu["standard"]["diagonale_section"] == 16


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
def test_textes_de_l_editeur():
    js = _editeur()
    bloc = js[js.index("const T = {"):js.index("\n};\n", js.index("const T = {")) + 3]
    (textes,) = _node(bloc + "\nconsole.log(JSON.stringify(T));", module=False)
    cles = [k for k in textes["fr"] if k.startswith("rg_")] + ["dessin_collision", "dessin_aide", "aide_trace", "router"]
    for langue in ("de", "en"):
        for k in cles:
            assert textes[langue].get(k), (langue, k)
            assert "ß" not in textes[langue][k] and " :" not in textes[langue][k], (langue, k)
    assert "Échap : quitter" in textes["fr"]["dessin_aide"] and "Esc: beenden" in textes["de"]["aide_trace"]
    assert "Esc: quit" in textes["en"]["dessin_aide"] and "Retour arrière : annuler le dernier point" in textes["fr"]["aide_trace"]
