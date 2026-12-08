"""Refonte de l'interface, étapes 1 et 2 (docs/ui/refonte-interface.md, § 4 et § 7) : registre d'actions unique
(`ACTIONS`), barre de menus construite depuis lui, touches inchangées, recherche d'action, textes en fr, de, en."""

from __future__ import annotations

import json
import re
import shutil
import subprocess

import pytest

from .conftest import PROFIL_DEMO

EDITEUR = PROFIL_DEMO.parents[1] / "src" / "tableau" / "editeur"
NODE = shutil.which("node")

# Tableau de correspondance du § 4 : chaque fonction (identifiant HTML d'avant la refonte, ou fonction nommée par la
# spécification) → son action du registre. Toutes doivent être dans un menu.
CORRESPONDANCE = {
    # Fichier
    "#nouveau-projet": "nouveau_projet", "#choix-projet": "ouvrir_projet", "accueil": "accueil",
    "#nouvelle-page": "nouvelle_page", "#supprimer-page": "supprimer_page", "#importer-dxf": "importer_dxf",
    "#fusionner-xml": "fusionner_xml", "#pdf": "exporter_pdf", "#dxf": "exporter_dxf", "#v3d-glb": "exporter_glb",
    "#v3d-step": "exporter_step", "usinages": "usinages", "#deconnexion": "deconnexion",
    # Édition
    "annuler": "annuler", "retablir": "retablir", "couper": "couper", "copier": "copier", "coller": "coller",
    "dupliquer": "dupliquer", "supprimer": "supprimer_selection", "tout_selectionner": "tout_selectionner",
    "#edition-masse": "edition_masse", "rechercher": "rechercher",
    '[data-outil="selection"]': "outil_selection", '[data-outil="supprimer"]': "outil_supprimer",
    # Affichage
    "#zoom-plus": "zoom_avant", "#zoom-moins": "zoom_arriere", "#zoom-ajuster": "zoom_ajuster", "grille": "grille",
    "#nuages": "nuages", "#traces-page": "traces_page", "#im-3d": "vue_3d", "#im-usinages": "usinages",
    "#page-precedente": "page_precedente", "#page-suivante": "page_suivante",
    "#langue fr": "langue_fr", "#langue de": "langue_de", "#langue en": "langue_en",
    # Insertion
    **{f'[data-outil="{o}"]': f"outil_{o}" for o in (
        "angle", "t", "double", "ligne_liaison", "boite_noire", "reprise", "cable", "interruption", "potentiel",
        "definition_liaison", "texte", "ligne", "rectangle", "cercle", "polyligne", "bord_macro", "armoire", "plaque",
        "rail", "goulotte", "chemin", "porte", "decoupe", "zone_interdite", "entree_cable", "passage", "plage", "trace")},
    "#nouvel-appareil": "nouvel_appareil", "#macros": "macro",
    # Projet
    "#structures": "structures", "#revisions": "revisions", "#rapports": "rapports",
    "#numeroter-reperes": "numeroter_reperes", "#numeroter-liaisons": "numeroter_liaisons", "#im-router": "router_fils",
    "proprietes_projet": "proprietes_projet",
    # Outils
    "#choix-controle": "controles", "#traduire": "traduire", "#comparaison": "comparer_revisions",
    "#administration": "administration",
    # Fenêtre
    "panneau_gauche": "panneau_gauche", "panneau_droit": "panneau_droit", "#appareils": "nav_appareils",
    "#implantation": "nav_implantation", "#nav-cables": "nav_cables", "#nav-fiches": "nav_fiches", "#nav-bus": "nav_bus",
    "#nav-potentiels": "nav_potentiels", "reinitialiser_disposition": "reinitialiser_disposition",
    # Aide
    "raccourcis": "raccourcis", "documentation": "documentation", "a_propos": "a_propos",
}

# Touches des outils avant la refonte (`TOUCHES` écrit à la main) : le registre doit rendre les mêmes.
TOUCHES_AVANT = {"s": "selection", "a": "angle", "j": "t", "i": "interruption", "p": "potentiel", "l": "definition_liaison",
                 "t": "texte", "b": "boite_noire", "w": "cable", "g": "ligne", "u": "rectangle", "c": "cercle",
                 "y": "polyligne", "k": "bord_macro", "f": "ligne_liaison", "x": "double", "h": "reprise"}


def _js() -> str:
    return (EDITEUR / "editeur.js").read_text(encoding="utf-8")


def _html() -> str:
    return (EDITEUR / "index.html").read_text(encoding="utf-8")


def _node(script: str):
    r = subprocess.run([NODE], input=script, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture(scope="module")
def registre():
    """ACTIONS, TOUCHES, MENUS et T évalués par node (les fonctions des actions ne sont pas appelées)."""
    if NODE is None:
        pytest.skip("node absent")
    js = _js()
    textes = js[js.index("const T = {"):js.index("\n};\n", js.index("const T = {")) + 3]
    bloc = js[js.index("const projetOuvert = "):js.index("const NS = ")]
    script = textes + bloc + """
const sous = (e) => typeof e === "string" ? e : { cle: e.cle, sous: typeof e.sous === "function" ? "calcule" : e.sous.map(sous) };
console.log(JSON.stringify({
  T, TOUCHES,
  actions: Object.fromEntries(Object.entries(ACTIONS).map(([id, a]) => [id, {
    cle: a.cle, titre: a.titre || null, touche: a.touche || null, ecriture: a.ecriture ?? null, outil: a.outil || null,
    groupe: a.groupe || null, coche: !!a.coche, visible: !!a.visible, actif: !!a.actif, raison: a.raison || null,
    faire: typeof a.faire === "function", bouton: a.bouton || null }])),
  menus: MENUS.map((m) => ({ cle: m.cle, entrees: m.entrees.map(sous) })),
  contextuels: Object.keys(MENUS_CONTEXTUELS),
}));"""
    return _node(script)


def _ids_des_menus(menus) -> list[str]:
    ids = []

    def parcourir(entrees):
        for e in entrees:
            if isinstance(e, str):
                if e != "|":
                    ids.append(e)
            elif isinstance(e["sous"], list):
                parcourir(e["sous"])

    for m in menus:
        parcourir(m["entrees"])
    return ids


def test_barre_de_menus_du_paragraphe_4(registre):
    """Fichier, Édition, Affichage, Insertion, Projet, Outils, Fenêtre, Aide, dans cet ordre."""
    assert [m["cle"] for m in registre["menus"]] == ["menu_fichier", "menu_edition", "menu_affichage", "menu_insertion",
                                                     "menu_projet", "menu_outils", "menu_fenetre", "menu_aide"]


def test_chaque_fonction_du_paragraphe_4_a_son_action_et_son_menu(registre):
    """Rien ne disparaît : chaque fonction du tableau de correspondance a son action, et l'action est dans un menu."""
    actions, dans_menus = registre["actions"], set(_ids_des_menus(registre["menus"]))
    for fonction, action in CORRESPONDANCE.items():
        assert action in actions, (fonction, action)
        # une fonction pas encore dans tableau (annuler, presse-papiers, grille…) : grisée, avec sa raison
        assert actions[action]["faire"] or actions[action]["raison"] == "r_indisponible", action
        assert action in dans_menus, (fonction, action)
    for id_ in dans_menus:  # pas d'entrée de menu sans action
        assert id_ in actions, id_


def test_menus_et_actions_traduits(registre):
    """Libellés des menus, des sous-menus, des actions et des raisons en fr, de, en ; suisse allemand (« ss »), pas
    d'espace avant « : » en allemand et en anglais."""
    T = registre["T"]
    cles = {a["cle"] for a in registre["actions"].values()} | {a["titre"] for a in registre["actions"].values() if a["titre"]}
    cles |= {a["raison"] for a in registre["actions"].values() if a["raison"]}

    def parcourir(entrees):
        for e in entrees:
            if isinstance(e, dict):
                cles.add(e["cle"])
                if isinstance(e["sous"], list):
                    parcourir(e["sous"])

    for m in registre["menus"]:
        cles.add(m["cle"])
        parcourir(m["entrees"])
    for langue in ("fr", "de", "en"):
        manquantes = sorted(c for c in cles if not T[langue].get(c))
        assert not manquantes, (langue, manquantes)
    nouvelles = [c for c in T["fr"] if re.match(r"(menu|a|r|touche|recherche|raccourcis?|langue)_", c)]
    assert len(nouvelles) > 100
    for c in nouvelles:
        assert "ß" not in T["de"][c], c
        for langue in ("de", "en"):
            assert " :" not in T[langue][c], (langue, c)
    assert [T[x]["menu_fichier"] for x in ("fr", "de", "en")] == ["Fichier", "Datei", "File"]
    assert [T[x]["menu_outils"] for x in ("fr", "de", "en")] == ["Outils", "Extras", "Tools"]


def test_touches_inchangees(registre):
    """Les lettres des outils viennent du registre et n'ont pas changé ; les nouveaux raccourcis prennent Ctrl."""
    assert registre["TOUCHES"] == TOUCHES_AVANT
    a = registre["actions"]
    assert {i: a[i]["touche"] for i in ("nouveau_projet", "ouvrir_projet", "rechercher", "page_precedente", "page_suivante",
                                        "supprimer_selection", "pivoter", "miroir")} == {
        "nouveau_projet": "Ctrl+N", "ouvrir_projet": "Ctrl+O", "rechercher": "Ctrl+K", "page_precedente": "PageUp",
        "page_suivante": "PageDown", "supprimer_selection": "Delete", "pivoter": "r", "miroir": "m"}
    touches = [x["touche"] for x in a.values() if x["touche"] and x["touche"].startswith("Ctrl+")]
    assert len(touches) == len(set(touches))  # pas deux actions sur la même touche
    js = _js()
    assert "if (TOUCHES[k] && !symboleDansBoite) { choisirOutil(TOUCHES[k]); return; }" in js
    assert 'window.addEventListener("keydown", raccourciClavier);\nwindow.addEventListener("keydown", clavier);' in js


def test_ecriture_des_actions(registre):
    """Outils de la page : page en écriture ; projet : projet en écriture ; lecture : rien (grisées, pas cachées)."""
    a = registre["actions"]
    for i, x in a.items():
        if x["outil"] and i != "outil_selection":
            assert x["ecriture"] == "page", i
    for i in ("nouvelle_page", "fusionner_xml", "numeroter_reperes", "numeroter_liaisons", "traduire", "router_fils", "nuages"):
        assert a[i]["ecriture"] is True, i
    for i in ("supprimer_page", "importer_dxf", "supprimer_selection"):
        assert a[i]["ecriture"] == "page", i
    for i in ("exporter_pdf", "exporter_dxf", "zoom_avant", "raccourcis", "langue_de", "outil_selection"):
        assert a[i]["ecriture"] is None, i
    js = _js()
    corps = js[js.index("function etatAction("):js.index("\n}\n", js.index("function etatAction("))]
    assert 't("r_lecture")' in corps and 'r_page_verrouillee' in corps


ALIGNEMENTS = ["aligner_gauche", "aligner_centre", "aligner_droite", "aligner_haut", "aligner_milieu", "aligner_bas",
               "repartir_horizontal", "repartir_vertical", "serrer_debut", "serrer_fin", "centrer_armoire"]


def test_aligner_repartir_centrer_dans_le_registre(registre):
    """Implantation (Pro Panel, « Ausrichten ») : aligner, répartir, centrer dans l'armoire sont des actions du registre
    (page en écriture, grisées hors d'une implantation avec leur raison), dans Édition › Aligner et répartir."""
    a = registre["actions"]
    for i in ALIGNEMENTS:
        assert a[i]["ecriture"] == "page" and a[i]["actif"] and a[i]["raison"] and a[i]["faire"], i
    edition = next(m for m in registre["menus"] if m["cle"] == "menu_edition")
    sous = next(e for e in edition["entrees"] if isinstance(e, dict) and e["cle"] == "a_aligner")
    assert [e for e in sous["sous"] if e != "|"] == ALIGNEMENTS
    for langue in ("fr", "de", "en"):
        assert all(registre["T"][langue][a[i]["cle"]] for i in ALIGNEMENTS)


def test_boutons_du_bandeau_branches_sur_le_registre(registre):
    """Chaque bouton des barres appelle une action du registre (`data-action`), sans `onclick` propre ; le bandeau ne
    garde que logo, projet et page, menus et recherche."""
    html, js = _html(), _js()
    actions = registre["actions"]
    for nom in re.findall(r'data-action="(\w+)"', html):
        assert nom in actions, nom
    entete = html[html.index('<header id="barre-titre">'):html.index("</header>")]
    # Étape 6 : le sélecteur de projet devient un bouton discret (projet ouvert, son menu) ; le choix est à l'accueil.
    assert re.findall(r'<button id="([\w-]+)"', entete) == ["nom-projet", "page-precedente", "page-suivante"]
    assert all('data-action="' in b for b in re.findall(r"<button[^>]*>", entete))
    assert 'id="barre-menus" role="menubar"' in entete and 'id="recherche"' in entete and 'role="combobox"' in entete
    barre = html[html.index('<div id="barre-outils"'):html.index("</div>", html.index('<div id="barre-outils"'))]
    assert all('data-action="' in b for b in re.findall(r"<button[^>]*>", barre))
    assert 'for (const b of document.querySelectorAll("[data-action]")) b.onclick = () => executer(b.dataset.action);' in js
    for ancien in ("#pdf", "#dxf", "#nuages", "#langue", "#nouvelle-page", "#zoom-plus", "#numeroter-reperes", "#deconnexion"):
        assert f'$("{ancien}").onclick' not in js and f'$("{ancien}").onchange' not in js, ancien
    for a in actions.values():  # boutons des panneaux (étape 4) : branchés de même
        if a["bouton"]:
            assert f'id="{a["bouton"][1:]}"' in html, a["bouton"]
    assert set(registre["contextuels"]) >= {"placement", "liaison", "bord_macro", "boite_noire", "fonction"}
    # L'ancien clic droit du panneau des appareils (représentation externe) : une case du menu contextuel de la fonction
    # (étape 5), plus de `oncontextmenu` propre.
    assert '"representation_externe"' in js[js.index("const MENUS_CONTEXTUELS = {"):js.index("// --- barre d'outils (étape 3)")]
    assert "oncontextmenu" not in js


def test_composant_menu_accessible():
    """Rôles ARIA, cases et radios, entrées grisées (aria-disabled + raison), Alt / F10, flèches, Échap."""
    js = _js()
    for attendu in ('setAttribute("role", "menuitem")', '"menuitemradio" : "menuitemcheckbox"', 'setAttribute("role", "menu")',
                    'setAttribute("aria-haspopup", "menu")', 'setAttribute("aria-expanded", "true")', '"aria-checked"',
                    'setAttribute("aria-disabled", "true")', 'it.title = e.raison', 'aria-keyshortcuts',
                    'ev.key === "F10"', 'ev.key === "Alt"', 'k === "ArrowRight"', 'k === "ArrowLeft"', 'k === "Escape"',
                    'k === "Home"', 'k === "End"', 'aria-activedescendant'):
        assert attendu in js, attendu
    for fonction in ("ouvrirMenu", "fermerMenus", "toucheMenu", "toucheBarre", "construireBarreMenus", "resultatsRecherche",
                     "raccourciClavier", "executer", "etatAction", "changerLangue", "montrerRaccourcis"):
        assert re.search(rf"^(?:async )?function {fonction}\(", js, re.M), fonction


def test_recherche_trouve_les_actions_par_leur_libelle_traduit():
    """La recherche (Ctrl+K) parcourt le registre par le libellé traduit (et le chemin du menu), sans accents ni casse."""
    if NODE is None:
        pytest.skip("node absent")
    js = _js()
    textes = js[js.index("const T = {"):js.index("\n};\n", js.index("const T = {")) + 3]
    bloc = js[js.index("const projetOuvert = "):js.index("const NS = ")]
    fonctions = "".join(js[m.start():js.index("\n}\n", m.start()) + 3] for m in re.finditer(
        r"^function (etatAction|tenuParAutre|texteTouche|idsDesMenus|cheminsDesMenus|resultatsRecherche|selectionNavigateurs)\(", js, re.M))
    simul = """
const etat = { langue: "fr", ecriture: true, projet: "p", page: "g", projets: [{ id: "p" }], schema: { pages: [
  { id: "g", nom_complet: "=A1+S01/1", nom: "Alimentation", type: "multipolaire" },
  { id: "h", nom_complet: "=A1+S01/2", nom: "Commande", type: "multipolaire" }], appareils: [
  { repere: "=A1+S01-K10", identifiant: "-K10", libelle: "", fonctions: [] },
  { repere: "=A1+S01-K1", identifiant: "-K1", libelle: "Relais", fonctions: [
    { principale: false, placements: [{ id: "c", page: "h" }] }, { principale: true, placements: [{ id: "b", page: "g" }] }] }] },
  outil: "selection", selNav: {} };
const t = (cle, v = {}) => (T[etat.langue][cle] ?? T.fr[cle] ?? cle).replace(/\\{(\\w+)\\}/g, (_, k) => v[k] ?? "");
const surAccueil = () => false, pageCourante = () => etat.schema.pages[0], ecriturePage = () => true, verrouAutre = () => null, $ = () => null, indicePage = () => 0, tournable = () => false;
const sansAccents = (s) => s.normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").toLowerCase();
const r = {};
for (const [l, q] of [["fr", "numerot"], ["de", "nummer"], ["en", "number"], ["fr", "exporter pdf"], ["de", "vergross"],
                      ["en", "zoom"], ["fr", "alimentation"], ["fr", "-K1"], ["fr", "grille"]]) {
  etat.langue = l;
  r[l + ":" + q] = resultatsRecherche(q).map((x) => q === "-K1" ? [x.libelle, x.actif, x.detail] : [x.libelle, x.actif]);
}
console.log(JSON.stringify(r));"""
    r = _node(textes + bloc + fonctions + simul)
    assert ["Numéroter les repères…", True] in r["fr:numerot"] and ["Numéroter les liaisons…", True] in r["fr:numerot"]
    assert ["Betriebsmittel nummerieren…", True] in r["de:nummer"]
    assert ["Number device tags…", True] in r["en:number"]
    assert r["fr:exporter pdf"][0] == ["PDF du projet", True]  # par le chemin Fichier › Exporter
    assert ["Vergrössern", True] in r["de:vergross"]
    assert {"Zoom in", "Zoom out"} <= {x for x, _ in r["en:zoom"]}
    assert ["=A1+S01/1 — Alimentation", True] in r["fr:alimentation"]
    # Un repère : l'appareil exact en tête, mené à sa fonction principale (page =A1+S01/1), puis -K10 (non placé,
    # grisé), puis le filtre du navigateur.
    assert r["fr:-K1"] == [["=A1+S01-K1 — Relais", True, "Appareil · =A1+S01/1"],
                           ["=A1+S01-K10", False, "Appareil · non placé"],
                           ["Filtrer les appareils : -K1", True, "Appareils"]]
    assert r["fr:grille"] == [["Grille", True]]  # Affichage › Grille (case à cocher)


def test_accueil_grise_les_actions_de_la_page():
    """Écran d'accueil (revue du 21/11, n° 23) : la page est cachée ; Édition (annuler, couper, coller, dupliquer,
    supprimer, tout sélectionner…), F2 et le zoom y sont grisés avec la raison, Ctrl+K et Nouveau projet restent actifs."""
    if NODE is None:
        pytest.skip("node absent")
    js = _js()
    textes = js[js.index("const T = {"):js.index("\n};\n", js.index("const T = {")) + 3]
    bloc = js[js.index("const projetOuvert = "):js.index("const NS = ")]
    fonctions = "".join(js[m.start():js.index("\n}\n", m.start()) + 3] for m in re.finditer(
        r"^function (etatAction|tenuParAutre|selectionNavigateurs)\(", js, re.M))
    simul = """
const etat = { langue: "fr", ecriture: true, config: { ecriture: true }, projet: "p", page: "g", projets: [{ id: "p" }], selection: { type: "placement", id: "x" },
  pressePapiers: { objets: [] }, outil: "selection", selNav: {}, selectionPlus: [],
  schema: { pages: [{ id: "g", type: "multipolaire" }], historique: { annuler: { libelle: {} }, retablir: { libelle: {} } } } };
const t = (cle, v = {}) => (T[etat.langue][cle] ?? T.fr[cle] ?? cle).replace(/\\{(\\w+)\\}/g, (_, k) => v[k] ?? "");
let accueil = false;
const surAccueil = () => accueil, pageCourante = () => etat.schema.pages[0], ecriturePage = () => true, verrouAutre = () => null;
const $ = () => null;
const ids = ["annuler", "retablir", "couper", "copier", "coller", "dupliquer", "supprimer_selection", "tout_selectionner",
             "outil_selection", "outil_supprimer", "zoom_avant", "rechercher", "nouveau_projet"];
const r = {};
for (const a of [false, true]) {
  accueil = a;
  r[a] = Object.fromEntries(ids.map((i) => [i, etatAction(ACTIONS[i])]));
  r[a].renommer_repere = etatAction(ACTIONS.renommer_repere, { ap: "k" });
}
console.log(JSON.stringify(r));"""
    r = _node(textes + bloc + fonctions + simul)
    page = ("annuler", "retablir", "couper", "copier", "coller", "dupliquer", "supprimer_selection", "tout_selectionner",
            "outil_selection", "outil_supprimer", "zoom_avant", "renommer_repere")
    for i in page:
        assert r["false"][i]["actif"], i  # projet ouvert : actives
        assert not r["true"][i]["actif"] and r["true"][i]["raison"].startswith("Écran d'accueil"), i
    assert r["true"]["rechercher"]["actif"] and r["true"]["nouveau_projet"]["actif"]


def test_touches_de_la_page_seulement_sur_la_page():
    """Revue du 21/11, n° 9 : Suppr, Retour arrière, Tab, Entrée, lettres d'outils ne s'appliquent que si le focus est sur
    la page (zone de dessin) ou nulle part ; une ligne de navigateur, l'arborescence, un bouton, un élément éditable les
    gardent. Le clic sur la page la focalise ; F2 suit la même règle."""
    if NODE is None:
        pytest.skip("node absent")
    js = _js()
    debut = js.index("const INTERACTIFS = ")
    code = js[debut:js.index("\n}\n", js.index("function focusSurPage(")) + 3]
    simul = """
const ZONE = "#zone";
class Element {
  constructor(o) { Object.assign(this, { tag: "div", role: null, zone: false, editable: false, parent: null }, o); }
  get isContentEditable() { return this.editable; }
  closest(sel) {
    for (let e = this; e; e = e.parent) {
      if (sel === ZONE ? e.id === "zone" : sel.split(", ").some((s) => s === e.tag || s === `[role="${e.role}"]`
          || (s === "a[href]" && e.tag === "a"))) return e;
    }
    return null;
  }
}
const document = { body: new Element({ tag: "body" }), documentElement: new Element({ tag: "html" }) };
const zone = new Element({ id: "zone", tag: "section" });
const cas = {
  body: document.body, window: {}, zone, trait: new Element({ tag: "path", parent: new Element({ tag: "svg", parent: zone }) }),
  bouton_zone: new Element({ tag: "button", parent: zone }),
  ligne_navigateur: new Element({ tag: "tr" }), arbre: new Element({ role: "treeitem" }), bouton: new Element({ tag: "button" }),
  lien: new Element({ tag: "a" }), editable: new Element({ editable: true }), option: new Element({ role: "option" }),
  menu: new Element({ role: "menuitem" }), tabindex: new Element({ tag: "span" }), cellule: new Element({ role: "gridcell" }),
};
console.log(JSON.stringify(Object.fromEntries(Object.entries(cas).map(([k, e]) => [k, focusSurPage(e)]))));"""
    r = _node(code + simul)
    assert {k for k, v in r.items() if v} == {"body", "window", "zone", "trait"}, r
    corps = js[js.index("async function clavier("):js.index("\n}\n", js.index("async function clavier("))]
    assert 'if (ev.key !== "Escape" && !focusSurPage(ev.target)) return;' in corps
    assert corps.index("focusSurPage") < min(corps.index("supprimerSelection"), corps.index('k === "tab"'), corps.index("etat.vue3d"))
    assert 'ev.key === "F2"' in js and "&& focusSurPage(ev.target)) {" in js
    assert 'id="zone" tabindex="0"' in _html()  # focalisable : au clic (pointerdown) et au clavier (Tab)
    assert 'if (!ev.target.closest?.(INTERACTIFS) && !ev.target.isContentEditable) focaliserPage();' in js
