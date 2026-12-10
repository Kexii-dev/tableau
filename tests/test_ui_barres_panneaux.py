"""Refonte de l'interface, étapes 3 et 4 (docs/ui/refonte-interface.md, § 3, § 9, § 10) : barre d'outils à icônes lue
depuis le registre selon le type de page, barre d'état, panneaux à onglets redimensionnables et repliables, dialogues
accessibles (structures, révisions, rapports, nouvel appareil), textes en fr, de, en."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

import pytest

from .conftest import PROFIL_DEMO

EDITEUR = PROFIL_DEMO.parents[1] / "src" / "tableau" / "editeur"
NODE = shutil.which("node")


def _js() -> str:
    return (EDITEUR / "editeur.js").read_text(encoding="utf-8")


def _html() -> str:
    return (EDITEUR / "index.html").read_text(encoding="utf-8")


def _css() -> str:
    return (EDITEUR / "editeur.css").read_text(encoding="utf-8")


def _fonction(js: str, nom: str) -> str:
    m = re.search(rf"^(?:async )?function {nom}\(", js, re.M)
    assert m, nom
    return js[m.start():js.index("\n}\n", m.start()) + 3]


def _node(script: str):
    r = subprocess.run([NODE], input=script, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _textes_et_registre(js: str) -> str:
    textes = js[js.index("const T = {"):js.index("\n};\n", js.index("const T = {")) + 3]
    return textes + js[js.index("const projetOuvert = "):js.index("const NS = ")]


@pytest.fixture(scope="module")
def registre():
    if NODE is None:
        pytest.skip("node absent")
    script = _textes_et_registre(_js()) + """
console.log(JSON.stringify({
  T, ICONES, BARRES_OUTILS,
  actions: Object.fromEntries(Object.entries(ACTIONS).map(([id, a]) => [id, {
    cle: a.cle, court: a.court || null, icone: a.icone || null, outil: a.outil || null, touche: a.touche || null,
    ecriture: a.ecriture ?? null, faire: typeof a.faire === "function" }])),
}));"""
    return _node(script)


def _ids_barre(barre: dict) -> list[str]:
    return [i for g in barre["groupes"] for i in g["ids"]] + barre.get("secondaires", []) + [barre["principale"]]


# --- étape 3 : barre d'outils ---------------------------------------------------------------------------------------


def test_barre_d_outils_par_type_de_page(registre):
    """Schéma, implantation, topologie, garde, rapport : chaque bouton est une action du registre ; les outils
    d'implantation ne viennent que sur l'implantation, ceux de topologie que sur la topologie, ceux du schéma pas sur le
    rapport ; une action principale à droite."""
    a, barres = registre["actions"], registre["BARRES_OUTILS"]
    assert set(barres) == {"schema", "implantation", "topologie", "garde", "rapport"}
    topologie = {i for i, x in a.items() if x["outil"] in ("topo_point", "topo_structure", "topo_chemin", "topo_cible")}
    assert len(topologie) == 4
    implantation = {i for i, x in a.items() if x["outil"] in (
        "armoire", "plaque", "rail", "goulotte", "jeu_barres", "chemin", "porte", "decoupe", "zone_interdite", "entree_cable", "passage", "plage",
        "trace")}
    assert len(implantation) == 13
    for type_, barre in barres.items():
        ids = _ids_barre(barre)
        assert len(ids) == len(set(ids)), type_
        for i in ids:
            assert i in a, (type_, i)
        assert {"outil_selection", "zoom_avant", "zoom_arriere", "zoom_ajuster"} <= set(ids), type_
        assert (implantation <= set(ids)) == (type_ == "implantation"), type_
        if type_ != "implantation":
            assert not implantation & set(ids), type_
        assert (topologie <= set(ids)) == (type_ == "topologie"), type_
        if type_ != "topologie":
            assert not topologie & set(ids), type_
    assert "router_topologie" in _ids_barre(barres["topologie"]) and barres["topologie"]["principale"] == "exporter_pdf"
    assert barres["schema"]["principale"] == barres["rapport"]["principale"] == "exporter_pdf"
    assert barres["implantation"]["principale"] == "vue_3d"
    schema = set(_ids_barre(barres["schema"]))
    for i, x in a.items():  # tous les outils du schéma (Insertion) sont dans sa barre
        if x["outil"] and i not in implantation and i not in topologie:
            assert i in schema, i
    assert not {"outil_angle", "outil_texte", "outil_supprimer"} & set(_ids_barre(barres["rapport"]))


def test_chaque_bouton_a_son_icone_et_son_nom(registre):
    """Chaque bouton de barre a une icône maison et un libellé (`aria-label`, info-bulle) dans les trois langues ; un
    bouton à texte a son libellé court."""
    a, T, icones = registre["actions"], registre["T"], registre["ICONES"]
    ids = {i for b in registre["BARRES_OUTILS"].values() for i in _ids_barre(b)}
    ids |= {i for i, x in a.items() if x["outil"]}  # tous les outils, même absents d'une barre
    for i in ids:
        assert a[i]["icone"] in icones, i
        for langue in ("fr", "de", "en"):
            assert T[langue].get(a[i]["cle"]), (langue, i)
            if a[i]["court"]:
                assert T[langue].get(a[i]["court"]), (langue, i)
    for b in registre["BARRES_OUTILS"].values():
        for g in b["groupes"]:
            assert all(T[x].get(g["groupe"]) for x in ("fr", "de", "en")), g["groupe"]
    js = _js()
    pose = _fonction(js, "poserBulle")
    assert 'el.setAttribute("aria-label", nomAction(a))' in pose and "el.dataset.bulleTouche = texteTouche(a.touche)" in pose
    assert 'setAttribute("aria-keyshortcuts", a.touche)' in pose and "e.raison" in pose and 'removeAttribute("title")' in pose
    barre = _fonction(js, "actualiserBarreOutils")
    assert '"aria-disabled", String(!e.actif)' in barre and '"aria-pressed"' in barre and 'setAttribute("role", "group")' in barre


def test_icones_svg_au_trait_bien_formees(registre):
    """Icônes : SVG valide (grille 24), décoratives (aria-hidden), trait de la couleur du texte, 20 px."""
    js = _js()
    assert 'viewBox="0 0 24 24" width="${taille}" height="${taille}" aria-hidden="true" focusable="false"' in _fonction(js, "icone")
    assert re.search(r"function icone\(nom, taille = 20\)", js)
    for nom, corps in registre["ICONES"].items():
        racine = ET.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{corps}</svg>')
        assert len(racine), nom
        for el in racine.iter():
            for k in ("x", "y", "cx", "cy", "width", "height"):
                if k in el.attrib:
                    assert -0.01 <= float(el.attrib[k]) <= 24, (nom, k)
    # Chaque icône nommée dans le code (barres, panneaux, arbre, barre d'état) est dessinée.
    noms = set(re.findall(r'icone\("(\w+)"', js)) | set(re.findall(r'data-icone="(\w+)"', _html()))
    noms |= set(re.findall(r'\["\w+", "(\w+)"\]', js[js.index("const VUES_PROJET"):js.index("function afficherVuesProjet")]))
    assert noms and not sorted(noms - set(registre["ICONES"]))
    css = _css()
    assert re.search(r"\.icone \{[^}]*stroke: currentColor; stroke-width: 1\.75; stroke-linecap: round", css)
    assert re.search(r"\.bouton-icone \{ width: 32px; height: 32px", css)  # cible ≥ 32 px
    assert re.search(r"\.bouton-icone\[aria-pressed=true\] \{ background: var\(--accent-fond\)", css)


def test_barre_d_outils_au_clavier():
    """Un seul arrêt de tabulation (role="toolbar"), flèches, Origine, Fin ; info-bulle au focus clavier."""
    js, html = _js(), _html()
    assert '<div id="barre-outils" role="toolbar" aria-orientation="horizontal"></div>' in html
    touche = _fonction(js, "toucheBarreOutils")
    for k in ('"ArrowRight"', '"ArrowLeft"', '"Home"', '"End"'):
        assert k in touche, k
    assert 'el.matches(":focus-visible")' in _fonction(js, "brancherBulles")
    assert '<div id="bulle" role="tooltip" hidden></div>' in html
    assert 'el.setAttribute("aria-describedby", "bulle")' in _fonction(js, "montrerBulle")


def test_familles_d_outils_et_action_principale_sobre(registre):
    """Variantes d'un même outil derrière un bouton à liste déroulante (dernière variante utilisée, ▾ = liste) ; les
    variantes restent dans leur groupe, chacune avec sa touche ; l'action principale est à contour et garde son texte."""
    a, T, barres = registre["actions"], registre["T"], registre["BARRES_OUTILS"]
    familles = [f for b in barres.values() for g in b["groupes"] for f in g.get("familles", [])]
    assert {tuple(f["ids"]) for f in familles} == {("outil_angle", "outil_t", "outil_double"),
                                                  ("outil_potentiel", "outil_definition_liaison")}
    for b in barres.values():
        for g in b["groupes"]:
            for f in g.get("familles", []):
                assert all(i in g["ids"] for i in f["ids"]) and len(f["ids"]) > 1, f
                assert all(a[i]["touche"] and a[i]["outil"] for i in f["ids"]), f
                assert all(T[x].get(f["cle"]) for x in ("fr", "de", "en")), f["cle"]
    assert all(T[x].get("autres_outils") and T[x].get("creer_implantation") for x in ("fr", "de", "en"))
    js, css = _js(), _css()
    barre = _fonction(js, "actualiserBarreOutils")
    assert "boutonFamille(f, membres)" in barre and "montrerVarianteFamille(fam)" in barre
    assert 'classe: "secondaire action-page"' in barre and '"principal"' not in barre
    famille = _fonction(js, "boutonFamille")
    assert 'setAttribute("aria-haspopup", "menu")' in famille and "menuEtat(fleche, membres, ev)" in famille
    assert "barreOutils.dernier[cle] = actif" in _fonction(js, "montrerVarianteFamille")
    assert '"ArrowDown"' in _fonction(js, "toucheBarreOutils")
    assert "#barre-outils .principal" not in css and "background: var(--accent);" not in css[css.index("#barre-outils {"):css.index("/* --- Info-bulle")]


def test_vues_du_projet_sans_double_chemin():
    """Les navigateurs ont leur onglet ; l'implantation de l'armoire se crée depuis les vues du projet si elle manque."""
    js = _js()
    vues = js[js.index("const VUES_PROJET"):js.index("function afficherVuesProjet")]
    assert "nav_" not in vues
    assert 'nouvellePage({ type: "implantation" })' in js
    afficher = _fonction(js, "afficherVuesProjet")
    assert 't("creer_implantation")' in afficher and '"lecteur-ecran"' in afficher


@pytest.mark.skipif(NODE is None, reason="node absent")
def test_type_de_barre_selon_la_page():
    js = _js()
    code = _fonction(js, "typeBarre").replace("p = pageCourante()", "p") + """
console.log(JSON.stringify([undefined, { type: "multipolaire" }, { type: "unifilaire" }, { type: "implantation" },
  { type: "garde" }, { type: "multipolaire", rapport: "r1" }, { type: "rapport" }, { type: "vue_ensemble" }].map((p) => typeBarre(p))));"""
    assert _node(code) == ["schema", "schema", "schema", "implantation", "garde", "rapport", "rapport", "schema"]


# --- étape 3 : barre d'état -----------------------------------------------------------------------------------------


def test_barre_d_etat():
    """Mode (#mode), page, curseur en mm, accrochage, zoom, outil et aide, sélection, contrôles cliquables,
    enregistrement, langue ; l'aide de l'outil (#aide) y passe."""
    html, js = _html(), _js()
    pied = html[html.index('<footer id="barre-etat">'):html.index("</footer>", html.index('<footer id="barre-etat">'))]
    ordre = ["mode", "etat-page", "etat-curseur", "etat-accrochage", "etat-zoom", "etat-outil", "aide", "etat-selection",
             "etat-controles", "etat-enregistrement", "etat-langue"]
    positions = [pied.index(f'id="{i}"') for i in ordre]
    assert positions == sorted(positions)
    assert 'id="etat-enregistrement" class="etat-texte" aria-live="polite"' in pied
    assert 'id="aide"' not in html[html.index('<section id="zone"'):html.index('<footer id="barre-etat">')]
    assert 'id="mode"' not in html[:html.index('<footer id="barre-etat">')]
    for f in ("afficherEtatPage", "suivreCurseur", "afficherCurseur", "afficherZoom", "afficherOutilEtat", "afficherSelectionEtat",
              "afficherCompteControles", "afficherEnregistrement", "afficherLangueEtat", "rafraichirBarres", "menuEtat"):
        assert re.search(rf"^function {f}\(", js, re.M), f
    assert "afficherOutilEtat();" in _fonction(js, "aide")
    assert "afficherZoom();" in _fonction(js, "appliquerVue")
    assert "afficherCompteControles();" in _fonction(js, "afficherControles")
    assert 'menuEtat($("#etat-langue"), ["langue_fr", "langue_de", "langue_en"], ev)' in js
    assert '$("#etat-controles").onclick = () => montrerControles();' in js
    # Enregistrement suivi par l'API : écriture en cours, enregistrée, refusée (pas les verrous ni la connexion).
    api = _fonction(js, "api")
    assert "enregistrement.enCours++" in api and "enregistrement.erreur = e.message" in api and "finally" in api
    assert "verrou$" in api and "return appelApi(chemin, options)" in api
    # Constats atteignables au clavier depuis la barre d'état.
    assert "li.tabIndex = 0;" in _fonction(js, "afficherControles")


@pytest.mark.skipif(NODE is None, reason="node absent")
def test_ajuster_vue_jamais_negatif():
    """Défaut ancien : une fenêtre très étroite donnait un zoom négatif (`ajusterVue` sans minimum)."""
    js = _js()
    code = (js[js.index("const ZOOM_MIN = "):js.index("\n", js.index("const ZOOM_MIN = "))] + "\n"
            + _fonction(js, "ajusterVue") + _fonction(js, "zoomer") + """
const etat = { zoom: 1, decalage: [0, 0] };
let largeur = 10;
const $ = () => ({ getBoundingClientRect: () => ({ width: largeur, height: 600 }) });
const svg = () => ({ viewBox: { baseVal: { width: 420, height: 297 } } });
const appliquerVue = () => {};
const r = [];
for (const l of [0, 10, 39, 41, 1200]) { largeur = l; ajusterVue(); r.push(etat.zoom); }
for (let i = 0; i < 80; i++) zoomer(0.5);
r.push(etat.zoom);
for (let i = 0; i < 80; i++) zoomer(2);
r.push(etat.zoom);
console.log(JSON.stringify(r));""")
    r = _node(code)
    assert all(z > 0 for z in r)
    assert r[0] == r[1] == r[2] == 0.05 and r[4] > 1
    assert r[5] == pytest.approx(0.05) and r[6] == pytest.approx(40)


# --- étape 4 : panneaux ---------------------------------------------------------------------------------------------


def test_panneau_gauche_a_onglets():
    """Projet (arborescence des pages, nouvelle page, vues du projet), Navigateurs, Macros : onglets ARIA."""
    html, js = _html(), _js()
    for o in ("projet", "navigateurs", "macros"):
        assert f'role="tab" id="onglet-{o}" data-onglet="{o}" aria-controls="volet-{o}"' in html, o
        assert f'id="volet-{o}" class="volet" role="tabpanel" aria-labelledby="onglet-{o}"' in html, o
    assert '<div class="onglets" role="tablist" id="onglets-gauche">' in html
    projet = html[html.index('id="volet-projet"'):html.index('id="volet-navigateurs"')]
    assert 'id="arbre-pages" role="tree"' in projet and 'data-action="nouvelle_page"' in projet and 'id="vues-projet"' in projet
    navigateurs = html[html.index('id="volet-navigateurs"'):html.index('id="volet-macros"')]
    for n in ("implantation", "nav-appareils", "nav-cables", "nav-fiches", "nav-bus", "nav-potentiels", "appareils", "filtre"):
        assert f'id="{n}"' in navigateurs, n
    macros = html[html.index('id="volet-macros"'):html.index("</aside>", html.index('id="volet-macros"'))]
    for n in ("ma-macro", "ma-variante", "ma-jeu", "ma-rotation", "ma-miroir", "ma-bord", "ma-adresses", "ma-inserer", "ma-insertions",
              "ma-actualiser"):
        assert f'id="{n}"' in macros, n
    touche = _fonction(js, "toucheOnglets")
    assert all(k in touche for k in ("ArrowRight", "ArrowLeft", "Home", "End"))
    arbre = _fonction(js, "toucheArbre")
    assert all(f'"{k}"' in arbre for k in ("ArrowDown", "ArrowUp", "ArrowRight", "ArrowLeft", "Home", "End", "Enter"))
    assert 'setAttribute("aria-selected", String(p.id === etat.page))' in _fonction(js, "afficherArbrePages")
    assert 'macro: { cle: "a_macro", ecriture: true, icone: "macro", ...SANS_PROJET, faire: () => montrerOnglet("macros", "#ma-macro") }' in js


def test_panneau_droit_proprietes_et_controles():
    html, js = _html(), _js()
    droite = html[html.index('<aside id="droite"'):html.index("</aside>", html.index('<aside id="droite"'))]
    assert droite.index('id="bloc-proprietes"') < droite.index('id="bloc-controles"')
    for x in ('id="proprietes"', 'id="cable"', 'id="choix-controle"', 'id="constats"', 'aria-controls="proprietes-corps"',
              'aria-controls="controles-corps"', 'aria-expanded="true"'):
        assert x in droite, x
    prop = _fonction(js, "afficherProprietes")
    for x in ('"general", "renvois", "article"', '"prop_voir_schema"', '"prop_voir_implantation"', 'setAttribute("role", "tablist")',
              'setAttribute("role", "tab")', "allerRepresentation(autre)"):
        assert x in prop, x
    assert "afficherProprietes();" in _fonction(js, "marquerSelection")
    # Saut vers une autre page : la sélection est posée après le changement de page (qui la vide).
    aller = _fonction(js, "allerRepresentation")
    assert aller.index("await choisirPage(pl.page)") < aller.index("etat.selection = ")


def test_controles_replies_par_defaut_ouverts_par_la_barre_etat():
    """Critique de design : Contrôles replié par défaut (la sélection garde le panneau droit), état retenu, ouvert par
    la barre d'état (déplié, en vue, focus) ; infobulle sans code interne ; case « traité » nommée et de 24 px."""
    html, js, css = _html(), _js(), _css()
    bloc = html[html.index('<section id="bloc-controles"'):html.index("</section>", html.index('<section id="bloc-controles"'))]
    assert 'class="bloc replie"' in bloc and 'aria-expanded="false" aria-controls="controles-corps"' in bloc
    assert 'id="controles-corps" class="bloc-corps" hidden' in bloc and 'id="controles-compte"' in bloc
    dispo = _fonction(js, "appliquerDisposition")
    assert 'typeof retenu === "boolean" ? !retenu : b.dataset.defaut === "replie"' in dispo
    assert "ecrireDisposition({ blocs:" in _fonction(js, "replierBloc")
    montrer = _fonction(js, "montrerControles")
    assert "replierBloc(b, false)" in montrer and "scrollIntoView" in montrer and ".focus(" in montrer
    controles = _fonction(js, "afficherControles")
    assert "li.dataset.regle = c.regle" in controles and "${c.regle}" not in controles
    assert 'setAttribute("aria-label", t(c.traite ? "rouvrir_constat_l" : "marquer_traite", { m: libelle }))' in controles
    assert re.search(r"#constats li \.case-zone \{[^}]*width: 24px; height: 24px", css)


def test_aide_barre_etat_courte():
    """Barre d'état : deux indications du mode, « Échap annule » s'il y est, puis « F1 : aide » ; l'aide entière dans
    la bulle de l'outil. Placeholder de recherche court dans les trois langues."""
    if NODE is None:
        pytest.skip("node absent")
    js = _js()
    textes = js[js.index("const T = {"):js.index("\n};\n", js.index("const T = {")) + 3]
    script = (textes + "\nconst etat = { langue: 'fr' };\n" + js[js.index("const t = "):].split("\n", 1)[0] + "\n"
              + _fonction(js, "texteTouche") + _fonction(js, "aideCourte") + """
const r = [];
for (const l of ["fr", "de", "en"]) {
  etat.langue = l;
  r.push([aideCourte(t("aide_selection") + t("aide_selection_noeud")), aideCourte(t("aide_placer", { f: "-K1", v: "A", va: "A B" })),
          aideCourte(t("aide_texte")), t("recherche_indication")]);
}
console.log(JSON.stringify(r));
""")
    r = subprocess.run([NODE], input=script, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    (fr_sel, fr_placer, fr_texte, fr_rech), (de_sel, de_placer, _, de_rech), (en_sel, _, _, en_rech) = json.loads(r.stdout)
    assert fr_sel == "Clic : sélectionner · glisser : déplacer · F1 : aide"
    assert fr_placer.endswith(" · Échap annule · F1 : aide") and fr_placer.count(" · ") == 3
    assert fr_texte == "Cliquer pour poser un texte"  # court : inchangé, sans « F1 »
    assert de_sel.endswith("F1: Hilfe") and de_placer.endswith("Esc bricht ab · F1: Hilfe") and en_sel.endswith("F1: help")
    assert (fr_rech, de_rech, en_rech) == ("Rechercher…", "Suchen…", "Search…")
    aide = _fonction(js, "aide")
    assert '$("#aide").textContent = aideCourte(complet)' in aide and '$("#aide").dataset.complet = complet' in aide
    assert '$("#aide").dataset.complet' in _fonction(js, "afficherOutilEtat")


def test_panneaux_redimensionnables_repliables_et_retenus():
    """Poignées (separator ARIA : glisser, flèches, Origine, Fin, double-clic), repli (Fenêtre, bouton, bouton de
    réouverture), disposition retenue par navigateur web (protégée : stockage indisponible ou illisible)."""
    html, js, css = _html(), _js(), _css()
    for cote in ("gauche", "droite"):
        assert f'id="poignee-{cote}" class="poignee" role="separator" aria-orientation="vertical" aria-controls="{cote}" tabindex="0"' in html
        assert f'id="rouvrir-{cote}" class="rouvrir"' in html
    poignee = _fonction(js, "brancherPoignee")
    for x in ("setPointerCapture", '"dblclick"', "ArrowLeft", "ArrowRight", "Home", "End"):
        assert x in poignee, x
    assert '"aria-valuenow"' in _fonction(js, "largeurPanneau")
    montrer = _fonction(js, "montrerPanneau")
    assert "#poignee-${cote}" in montrer and "#rouvrir-${cote}" in montrer and "tableau.panneau_${cote}" in montrer
    assert "try {" in _fonction(js, "lireDisposition") and "catch" in _fonction(js, "lireDisposition")
    assert 'ecrireMemo("tableau.disposition"' in js and "function lireMemo(cle) { try {" in js
    assert re.search(r"\.poignee \{[^}]*cursor: col-resize", css)
    assert "appliquerDisposition();" in js


@pytest.mark.skipif(NODE is None, reason="node absent")
def test_disposition_illisible_ou_absente():
    js = _js()
    code = (js[js.index("const DISPOSITION = "):js.index("\n", js.index("const LARGEURS = "))] + "\n"
            + _fonction(js, "lireDisposition") + _fonction(js, "bornerLargeur") + """
let memo = null;
const lireMemo = () => memo;
const innerWidth = 1400;
const r = [];
for (const m of [null, "{pas du json", "[1,2]", '{"gauche": 333, "onglet": "macros"}', "null"]) { memo = m; r.push(lireDisposition()); }
r.push([bornerLargeur("gauche", 10), bornerLargeur("gauche", 5000), bornerLargeur("droite", "x")]);
console.log(JSON.stringify(r));""")
    r = _node(code)
    assert r[0] == r[1] == r[2] == r[4] == {"gauche": 260, "droite": 300, "onglet": "projet", "blocs": {}}
    assert r[3]["gauche"] == 333 and r[3]["onglet"] == "macros" and r[3]["droite"] == 300
    assert r[5] == [200, 480, 300]


# --- étape 4 : dialogues --------------------------------------------------------------------------------------------


def test_details_devenus_dialogues():
    """Structures, révisions, rapports, nouvel appareil : dialogues (titre lié, ✕, Fermer), ouverts par le registre."""
    html, js = _html(), _js()
    for d in ("structures", "revisions", "rapports", "nouvel-appareil"):
        assert f'<details id="{d}"' not in html, d
        m = re.search(rf'<dialog id="{d}" class="dialogue[^"]*" aria-labelledby="{d}-titre">', html)
        assert m, d
        corps = html[m.start():html.index("</dialog>", m.start())]
        assert f'id="{d}-titre"' in corps and 'class="dialogue-fermer" data-fermer' in corps and "data-fermer data-t=\"fermer\"" in corps
    assert "<details" not in html.replace('<details id="nav-', "")  # seuls les navigateurs restent repliables
    for action, sel in (("structures", "#structures"), ("revisions", "#revisions"), ("rapports", "#rapports"),
                        ("nouvel_appareil", "#nouvel-appareil")):
        ligne = js[js.index(f"  {action}: {{"):js.index("\n", js.index(f"  {action}: {{")) + 120]
        assert f'ouvrirDialogue("{sel}"' in ligne, action
    # Rien ne disparaît : les champs et boutons d'avant sont dans les dialogues.
    for i in ("structures-liste", "st-ajouter", "rev-etat", "rev-liste", "rev-creer", "rev-figer", "rev-viser", "rev-verifier",
              "rev-valider", "rev-page", "rev-page-liste", "rev-verifier-page", "rev-valider-page", "rev-verification-page",
              "rev-proprietes-page", "rev-nuages", "rev-de", "rev-a", "rev-comparer", "rapports-liste", "ra-actualiser", "ra-formulaire",
              "ra-numero", "ra-structure", "ra-filtre", "ra-ajouter", "na-article", "na-articles", "na-structure", "na-identifiant",
              "na-libelle", "na-creer"):
        assert f'id="{i}"' in html, i
    assert "function ouvrirPanneau(" not in js


def test_dialogues_accessibles():
    """role="dialog", aria-modal, focus au premier champ, piégé (Tab / Maj+Tab bouclent), Échap (fenêtre modale), clic
    sur le voile, focus rendu à l'élément d'origine."""
    js = _js()
    b = _fonction(js, "brancherDialogues")
    for x in ('setAttribute("role", "dialog")', 'setAttribute("aria-modal", "true")', 'ev.key !== "Tab"', "ev.shiftKey && i <= 0",
              "f.at(-1).focus()", "f[0].focus()", '"close"', "r.focus(", "dehors && ev.target === d"):
        assert x in b, x
    o = _fonction(js, "ouvrirDialogue")
    assert "d.showModal()" in o and "d.retour = document.activeElement" in o and "cible?.focus()" in o
    assert "brancherDialogues();" in js
    # Clavier de la page coupé pendant un dialogue (Échap ne quitte pas l'outil, les lettres ne choisissent rien).
    assert 'document.querySelector("dialog[open]")' in _fonction(js, "clavier")
    # Nouvel appareil : Entrée crée (bouton par défaut du formulaire), une seule fois.
    assert '$("#na-formulaire").onsubmit = (ev) => ev.preventDefault();' in js
    assert '<button type="submit" id="na-creer"' in _html()


# --- traductions ----------------------------------------------------------------------------------------------------


def test_textes_des_barres_et_panneaux_traduits(registre):
    """Clés composées (types de sélection, de barre, de page, groupes, onglets des propriétés, `data-t-label`) en fr,
    de, en ; suisse allemand (« ss ») ; pas d'espace avant « : » en allemand et en anglais ; pas d'accent en anglais."""
    T, js, html = registre["T"], _js(), _html()
    cles = set(re.findall(r'data-t-label="(\w+)"', html))
    cles |= {f"sel_{x}" for x in ("placement", "liaison", "ligne_liaison", "interruption", "definition", "definition_liaison",
                                   "objet", "boite_noire", "point_appareil", "definition_cable", "blindage", "implantation",
                                   "objet_implantation", "accessoire_implantation", "bord_macro")}
    cles |= {f"barre_{x}" for x in registre["BARRES_OUTILS"]} | {f"prop_{x}" for x in ("general", "renvois", "article")}
    cles |= {f"type_page_{x}" for x in ("multipolaire", "unifilaire", "vue_ensemble", "graphique", "implantation", "garde", "rapport")}
    cles |= {f"nom_outil_{x}" for x in ("placer", "implanter", "macro", "blindage")} | {f"poignee_{x}" for x in ("gauche", "droite")}
    cles |= {f"langue_{x}" for x in ("fr", "de", "en")}
    nouvelles = [c for c in T["fr"] if re.match(r"(etat|prop|sel|g|barre|onglet|poignee|nom_outil)_", c)]
    assert len(nouvelles) > 80
    for langue in ("fr", "de", "en"):
        assert not sorted(c for c in cles | set(nouvelles) if not T[langue].get(c)), langue
    for c in nouvelles + sorted(cles):
        assert "ß" not in T["de"][c], c
        for langue in ("de", "en"):
            assert " :" not in T[langue][c], (langue, c)
        assert not re.search(r"[éèàçùâêîôû]", T["en"][c]), c
    assert [T[x]["onglet_navigateurs"] for x in ("fr", "de", "en")] == ["Navigateurs", "Navigatoren", "Navigators"]
    assert [T[x]["etat_enregistre"] for x in ("fr", "de", "en")] == ["Enregistré", "Gespeichert", "Saved"]
    assert T["de"]["prop_echelle"] == "Massstab"
    assert 'el.setAttribute("aria-label", t(el.dataset.tLabel))' in _fonction(js, "traduire")
