"""Refonte de l'interface, étapes 5 et 6 (docs/ui/refonte-interface.md, § 3, § 5, § 6) : menus contextuels par type
d'objet tirés du registre, onglets des pages ouvertes, écran d'accueil, et l'API qu'ils emploient (résumé des projets,
renommer une page, supprimer un appareil, potentiel des traits de liaison)."""

from __future__ import annotations

import json
import re
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app

from .conftest import PROFIL_DEMO
from .test_api_schemas import base  # noqa: F401  (fixture)

EDITEUR = PROFIL_DEMO.parents[1] / "src" / "tableau" / "editeur"
NODE = shutil.which("node")

# § 5 : chaque type d'objet visé a son menu (page, navigateurs, arborescence, onglets, accueil).
TYPES = {
    # objets de la page (chaque `data-type` sélectionnable du rendu)
    "placement", "boite_noire", "bord_macro", "point_appareil", "liaison", "ligne_liaison", "definition",
    "definition_liaison", "interruption", "definition_cable", "blindage", "objet", "implantation", "objet_implantation",
    "accessoire_implantation",
    # page : trait de liaison (potentiel), zone vide, plusieurs objets
    "fil", "page_vide", "selection_multiple",
    # arborescence des pages, onglets des pages ouvertes
    "page", "onglet",
    # navigateurs : appareils (arbre et liste), fonctions, implantation, câbles, fiches, bus, potentiels, bornier, macros
    "appareil", "appareils", "fonction", "implantation_nav", "cable", "cables", "fiche", "port_bus", "potentiel", "borne",
    "insertion",
    # écran d'accueil
    "projet",
}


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


@pytest.fixture(scope="module")
def registre():
    """T, ACTIONS, MENUS, MENUS_CONTEXTUELS évalués par node ; chaque menu contextuel rendu pour un objet vide (les
    sous-menus calculés, fonctions de l'objet, ne sont pas appelés)."""
    if NODE is None:
        pytest.skip("node absent")
    js = _js()
    textes = js[js.index("const T = {"):js.index("\n};\n", js.index("const T = {")) + 3]
    bloc = js[js.index("const CHEMINS = "):js.index("const NS = ")]
    script = textes + "\nconst etat = { langue: 'fr', projets: [], selNav: {} };\n" + bloc + """
const sous = (e) => typeof e === "string" ? e : { cle: e.cle, sous: typeof e.sous === "function" ? "calcule" : e.sous.map(sous) };
console.log(JSON.stringify({
  T, CHEMINS,
  actions: Object.fromEntries(Object.entries(ACTIONS).map(([id, a]) => [id, {
    cle: a.cle, touche: a.touche || null, autres: a.autres || [], ecriture: a.ecriture ?? null, danger: !!a.danger,
    contexte: !!a.contexte, raison: a.raison || null, faire: typeof a.faire === "function", coche: !!a.coche }])),
  menus: MENUS.map((m) => ({ cle: m.cle, entrees: m.entrees.map(sous) })),
  contextuels: Object.fromEntries(Object.entries(MENUS_CONTEXTUELS).map(([k, f]) => [k, f({}).map(sous)])),
}));"""
    return _node(script)


def _ids(entrees) -> list[str]:
    ids = []
    for e in entrees:
        if isinstance(e, str):
            if e != "|":
                ids.append(e)
        elif isinstance(e["sous"], list):
            ids += _ids(e["sous"])
    return ids


def _cles_sous(entrees) -> list[str]:
    return [e["cle"] for e in entrees if isinstance(e, dict)]


# --- étape 5 : menus contextuels ---------------------------------------------------------------------------------


def test_chaque_type_d_objet_a_son_menu(registre):
    """Un menu par type d'objet visé, et chaque objet sélectionnable de la page (`CHEMINS`) en a un."""
    ctx = registre["contextuels"]
    assert TYPES <= set(ctx), sorted(TYPES - set(ctx))
    assert set(registre["CHEMINS"]) <= set(ctx), sorted(set(registre["CHEMINS"]) - set(ctx))
    for type_, entrees in ctx.items():
        assert _ids(entrees) or _cles_sous(entrees), type_


def test_entrees_des_menus_contextuels_dans_le_registre(registre):
    """Les menus contextuels ne listent que des actions du registre (pas de logique à part) ; chaque action a de quoi
    s'exécuter (ou une raison de rester grisée) ; les sous-menus portent une clé traduite."""
    a = registre["actions"]
    for type_, entrees in registre["contextuels"].items():
        for i in _ids(entrees):
            assert i in a, (type_, i)
            assert a[i]["faire"] or a[i]["raison"] == "r_indisponible", (type_, i)
        for cle in _cles_sous(entrees):
            assert all(registre["T"][x].get(cle) for x in ("fr", "de", "en")), (type_, cle)
    # Les entrées propres aux menus contextuels (un objet visé) restent hors de la recherche (Ctrl+K).
    for i in ("proprietes", "renommer_page", "supprimer_appareil", "surligner_potentiel", "ouvrir_page_onglet"):
        assert a[i]["contexte"], i


def test_regles_du_paragraphe_5(registre):
    """Supprimer en dernier et en rouge ; l'action principale en premier (pas une case, pas un sous-menu) ; groupes
    séparés ; la représentation externe est une case du menu de la fonction (l'ancien clic droit)."""
    a = registre["actions"]
    for type_, entrees in registre["contextuels"].items():
        actions = [e for e in entrees if isinstance(e, str) and e != "|"]
        dangers = [i for i in actions if a[i]["danger"]]
        if dangers:
            assert actions[-1] in dangers and len(dangers) == 1, type_
            assert entrees[-2] == "|", type_  # « Supprimer » seul dans son groupe
        assert isinstance(entrees[0], str) and entrees[0] != "|", type_
    for i in ("supprimer_selection", "supprimer_segment", "supprimer_appareil", "supprimer_page_objet", "detacher_insertion",
              "supprimer_borne"):
        assert a[i]["danger"], i
    ctx = registre["contextuels"]
    # Supprimer une borne (ou une broche) : navigateur d'appareils (fonction) et éditeur de bornier (borne), en dernier.
    assert ctx["fonction"][-1] == ctx["borne"][-1] == "supprimer_borne" and a["supprimer_borne"]["ecriture"]
    assert [registre["T"][x]["a_supprimer_borne"] for x in ("fr", "de", "en")] == [
        "Supprimer la borne…", "Klemme löschen…", "Delete terminal…"]
    assert all(registre["T"][x].get("a_supprimer_broche") for x in ("fr", "de", "en"))
    assert "representation_externe" in _ids(ctx["fonction"]) and a["representation_externe"]["coche"]
    assert ctx["placement"][:4] == ["proprietes", "modifier_appareil", "renommer_repere", "changer_article"]
    assert {"a_aller_a", "a_variante"} <= set(_cles_sous(ctx["placement"]))
    assert {"pivoter", "miroir", "renvois_croises", "renvoi_paire"} <= set(_ids(ctx["placement"]))
    assert {"potentiel_proprietes", "surligner_potentiel", "potentiel_navigateur", "numeroter_liaisons",
            "supprimer_segment"} <= set(_ids(ctx["ligne_liaison"]))
    assert {"coller", "zoom_ajuster", "proprietes_page"} <= set(_ids(ctx["page_vide"])) and "a_inserer" in _cles_sous(ctx["page_vide"])
    assert {"ouvrir_page", "ouvrir_page_onglet", "renommer_page", "proprietes_page", "nouvelle_page_avant",
            "nouvelle_page_apres", "supprimer_page_objet"} <= set(_ids(ctx["page"]))
    assert {"modifier_appareil", "placer_page", "placer_implantation", "supprimer_appareil"} <= set(_ids(ctx["appareil"]))
    assert {"edition_masse_objets", "supprimer_appareil"} <= set(_ids(ctx["appareils"]))
    assert {"voir_schema", "accessoires_proposes", "vue_3d"} <= set(_ids(ctx["implantation"]))
    assert {"modifier_bord", "affecter_bord", "creer_macro"} <= set(_ids(ctx["bord_macro"]))
    # Les touches existantes de la sélection deviennent des entrées (même touche, rejouée).
    assert [a[i]["touche"] for i in ("creer_macro", "modifier_bord", "affecter_bord", "renvois_croises", "renvoi_paire")] == [
        "Enter", "e", "o", "q", "v"]


def test_menus_contextuels_traduits(registre):
    """Libellés et raisons des menus contextuels, des onglets et de l'accueil en fr, de, en ; suisse allemand (« ss »),
    pas d'espace avant « : » en allemand et en anglais, pas d'accent en anglais."""
    T, a = registre["T"], registre["actions"]
    cles = {a[i]["cle"] for e in registre["contextuels"].values() for i in _ids(e)}
    cles |= {a[i]["raison"] for e in registre["contextuels"].values() for i in _ids(e) if a[i]["raison"]}
    cles |= {c for e in registre["contextuels"].values() for c in _cles_sous(e)}
    cles |= {c for c in T["fr"] if re.match(r"(accueil|onglet|onglets|r|a)_", c)}
    for langue in ("fr", "de", "en"):
        assert not sorted(c for c in cles if not T[langue].get(c)), langue
    for c in cles:
        assert "ß" not in T["de"][c], c
        for langue in ("de", "en"):
            assert " :" not in T[langue][c], (langue, c)
        assert not re.search(r"[éèàçùâêîôû]", T["en"][c]), c
    assert [T[x]["a_aller_a"] for x in ("fr", "de", "en")] == ["Aller à", "Gehe zu", "Go to"]
    assert [T[x]["a_fermer_onglet"] for x in ("fr", "de", "en")] == ["Fermer l'onglet", "Tab schliessen", "Close tab"]


def test_menu_contextuel_souris_clavier_toucher():
    """Clic droit, touche Menu et Maj+F10, appui long ; le menu reste dans la fenêtre ; en tête l'objet visé ; plus de
    `oncontextmenu` propre ; un menu ouvert dans une fenêtre modale (bornier) y est rattaché."""
    js, css = _js(), _css()
    assert 'document.addEventListener("contextmenu", surMenuContextuel);' in js
    rac = _fonction(js, "raccourciClavier")
    assert 'ev.key === "ContextMenu"' in rac and 'ev.key === "F10" && ev.shiftKey' in rac and "menuContextuelClavier()" in rac
    assert "oncontextmenu" not in js and "appuiLong" in js
    ouvrir = _fonction(js, "ouvrirMenu")
    assert "menu-entete" in ouvrir and "principale" in ouvrir and '"danger"' not in ouvrir and "e.danger" in ouvrir
    assert 'dialog[open]' in ouvrir  # hôte des menus dans la fenêtre modale ouverte
    placer = _fonction(js, "placerMenu")
    assert "ancre.x - r.width" in placer and "ancre.y - r.height" in placer  # retourné près d'un bord
    surmenu = _fonction(js, "surMenuContextuel")
    assert "input, textarea, select" in surmenu  # le menu du navigateur reste dans les champs (copier, coller)
    for regle in (".menu-entete", ".menu-entree.principale", ".menu-entree.danger"):
        assert regle in css, regle
    # Le clic droit sélectionne l'objet ; sur une sélection multiple, le menu porte sur toute la sélection.
    de = _fonction(js, "contexteDe")
    assert "contexteSelectionMultiple()" in de and "etat.selection = { type: el.dataset.type, id: el.dataset.id }" in de
    assert "basculerDansSelection(c)" in _fonction(js, "appui")
    # Double-clic : l'action principale du menu de l'objet.
    assert "executerPrincipale(o.type, o)" in _fonction(js, "doubleClicPage")


def test_selection_multiple_et_vue_liste():
    """Maj+clic ajoute à la sélection de la page ; Suppr et Pivoter portent sur toute la sélection ; les lignes des
    navigateurs en liste ont leur menu (lignes choisies) et se parcourent au clavier."""
    js = _js()
    assert "selectionCourante()" in _fonction(js, "supprimerSelection")
    assert "selectionCourante()" in _fonction(js, "tournerSelection")
    liste = _fonction(js, "vueListe")
    assert "tr._contexte" in liste and "cfg.menu(" in liste and 'k === "ArrowDown"' in liste
    for nav in ("listeAppareils", "afficherCables", "afficherFiches", "afficherBus", "afficherPotentiels", "listeImplantation",
                "afficherBornier"):
        assert "menu: (" in _fonction(js, nav), nav


# --- onglets des pages ouvertes ----------------------------------------------------------------------------------


@pytest.mark.skipif(NODE is None, reason="node absent")
def test_onglets_ouvrir_remplacer_fermer_deplacer_retenir():
    """Une page s'ouvre dans l'onglet actif (ou un nouveau) ; fermer, déplacer ; retenus par projet en stockage local,
    lecture protégée (stockage absent ou illisible : aucun onglet)."""
    js = _js()
    fonctions = "".join(_fonction(js, n) for n in ("cleOnglets", "lireOnglets", "ecrireOnglets", "chargerOnglets",
                                                     "noterOnglet", "deplacerOnglet", "rangOnglet"))
    script = """
const memo = {};
let casse = false;
function lireMemo(c) { if (casse) throw new Error("stockage"); return memo[c] ?? null; }
function ecrireMemo(c, v) { memo[c] = v; }
const etat = { projet: "p", page: null, schema: { pages: ["a", "b", "c", "d"].map((id) => ({ id })) } };
etat.onglets = { projet: null, pages: [], actif: null, nouveau: false };
let affiche = 0;
function afficherOnglets() { affiche++; }
const $ = () => null;
""" + fonctions + """
const r = {};
chargerOnglets();
noterOnglet("a"); r.un = [...etat.onglets.pages];
noterOnglet("b"); r.remplace = [...etat.onglets.pages];
etat.onglets.nouveau = true; noterOnglet("c"); r.nouveau = [...etat.onglets.pages];
etat.onglets.nouveau = true; noterOnglet("b"); r.deja = [...etat.onglets.pages];
deplacerOnglet("c", -1); r.deplace = [...etat.onglets.pages];
r.memo = JSON.parse(memo["tableau.onglets.p"]);
etat.onglets = { projet: null, pages: [], actif: null };
r.relu = chargerOnglets(); r.relus = [...etat.onglets.pages];
memo["tableau.onglets.p"] = "{pas du json";
r.illisible = lireOnglets("p");
casse = true;
r.absent = lireOnglets("p");
console.log(JSON.stringify(r));"""
    r = _node(script)
    assert r["un"] == ["a"] and r["remplace"] == ["b"]  # ouvrir : dans l'onglet actif
    assert r["nouveau"] == ["b", "c"] and r["deja"] == ["b", "c"]  # nouvel onglet ; page déjà ouverte : son onglet
    assert r["deplace"] == ["c", "b"]
    assert r["memo"] == {"pages": ["c", "b"], "actif": "b"}
    assert r["relu"] == "b" and r["relus"] == ["c", "b"]
    assert r["illisible"] == r["absent"] == {"pages": [], "actif": None}


def test_onglets_raccourcis_et_interface(registre):
    """Ctrl+Tab, Ctrl+Maj+Tab, Ctrl+W (application de bureau) et leurs équivalents qu'un navigateur web laisse passer
    (Alt+Page suiv., Alt+Page préc., Alt+W) ; onglets accessibles (tablist, tab), fermables, réordonnables."""
    a, html, js = registre["actions"], _html(), _js()
    assert (a["onglet_suivant"]["touche"], a["onglet_suivant"]["autres"]) == ("Ctrl+Tab", ["Alt+PageDown"])
    assert (a["onglet_precedent"]["touche"], a["onglet_precedent"]["autres"]) == ("Ctrl+Shift+Tab", ["Alt+PageUp"])
    assert (a["fermer_onglet"]["touche"], a["fermer_onglet"]["autres"]) == ("Ctrl+W", ["Alt+W"])
    fenetre = next(m for m in registre["menus"] if m["cle"] == "menu_fenetre")
    assert {"onglet_suivant", "onglet_precedent", "fermer_onglet", "fermer_autres_onglets"} <= set(_ids(fenetre["entrees"]))
    assert '<div id="onglets-pages" role="tablist"' in html
    rendu = _fonction(js, "afficherOnglets")
    for attendu in ('setAttribute("role", "tab")', '"aria-selected"', "ondragstart", "ondrop", "onauxclick", "fermerOnglet(id)"):
        assert attendu in rendu, attendu
    assert "ACTIONS[k].autres?.includes(combo)" in _fonction(js, "raccourciClavier")
    assert "ouvrirPageOnglet(p.id, ev.ctrlKey || ev.metaKey)" in _fonction(js, "afficherArbrePages")


# --- étape 6 : écran d'accueil -----------------------------------------------------------------------------------


def test_accueil_structure_et_comportement(registre):
    """Démarrer (nouveau projet, depuis un modèle, ouvrir, importer un projet XML), profils, projets récents en
    vignettes, liste triable et filtrable ; affiché sans projet voulu et par Fichier › Accueil (plus « pas encore
    disponible ») ; menus de l'accueil comme la maquette ; lecture seule : création grisée par le registre."""
    html, js, a = _html(), _js(), registre["actions"]
    for id_ in ("accueil", "accueil-actions", "accueil-profils", "accueil-cartes", "accueil-liste", "accueil-filtre", "accueil-retour",
                "fichier-projet-xml", "titre-accueil", "nom-projet", "etat-accueil"):
        assert f'id="{id_}"' in html, id_
    assert a["accueil"]["faire"] and a["accueil"]["raison"] != "r_indisponible"
    # écriture hors projet (revue du 21/11 b, n° 25) : droit de créer, pas les droits du projet ouvert
    assert a["nouveau_depuis_modele"]["ecriture"] == "global" and a["importer_projet_xml"]["ecriture"] == "global"
    fichier = next(m for m in registre["menus"] if m["cle"] == "menu_fichier")
    assert {"accueil", "nouveau_depuis_modele", "importer_projet_xml"} <= set(_ids(fichier["entrees"]))
    assert 'const MENUS_ACCUEIL = ["menu_fichier", "menu_edition", "menu_affichage", "menu_outils", "menu_aide"];' in js
    charger = _fonction(js, "chargerProjets")
    assert "montrerAccueil(true)" in charger and "etat.profils" in charger
    assert "etatAction(a)" in _fonction(js, "boutonAccueil")  # grisé (lecture seule) avec sa raison
    assert "/pages/${id}.svg" in _fonction(js, "apercuPage") and "vector-effect:non-scaling-stroke" in _fonction(js, "apercuPage")
    assert "/projet.xml" in _fonction(js, "nouveauDepuisModele") and "projets.xml?" in _fonction(js, "nouveauDepuisModele")
    assert "ouvrirDepuisAccueil(p.id)" in _fonction(js, "resultatsRecherche")  # la recherche trouve les projets
    assert 'ev.key === "Escape" && etat.projet' in _fonction(js, "clavier")


# --- API ----------------------------------------------------------------------------------------------------------


def test_api_resume_des_projets_pour_l_accueil(base):  # noqa: F811
    """Liste des projets : nombre de pages, première page de schéma (aperçu), dernière modification et son auteur,
    révision en cours."""
    url, projet = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    vide = next(p for p in c.get("/profils/demo/projets").json() if p["id"] == projet)
    assert vide["nb_pages"] == 0 and vide["premiere_page"] is None and vide["revision"] is None
    assert vide["modifie_le"].endswith("+00:00") and vide["modifie_par"] == "test"
    c.post(f"/projets/{projet}/pages", json={"numero": "1", "type": "garde", "structure": "=A1+S01"})
    schema = c.post(f"/projets/{projet}/pages", json={"numero": "2", "structure": "=A1+S01"}).json()["id"]
    p = next(x for x in c.get("/profils/demo/projets").json() if x["id"] == projet)
    assert p["nb_pages"] == 2 and p["premiere_page"] == schema  # pas la page de garde
    assert p["modifie_par"] == "DR" and p["modifie_le"] >= vide["modifie_le"]
    assert c.post(f"/projets/{projet}/revisions", json={}).status_code == 200
    assert next(x for x in c.get("/profils/demo/projets").json() if x["id"] == projet)["revision"]["statut"] == "brouillon"


def test_api_renommer_une_page(base):  # noqa: F811
    url, projet = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    page = c.post(f"/projets/{projet}/pages", json={"numero": "5", "nom": "Ancien", "structure": "=A1+S01"}).json()["id"]
    assert c.patch(f"/pages/{page}", json={"nom": "Alimentation 24 V"}).status_code == 200
    p = next(x for x in c.get(f"/projets/{projet}/schema").json()["pages"] if x["id"] == page)
    assert p["nom"] == "Alimentation 24 V" and p["nom_complet"] == "=A1+S01/5"  # numéro et structure inchangés
    assert c.patch(f"/pages/{page}", json={"x": 1}).status_code == 422
    assert c.patch(f"/pages/{page}", json={"nom": ""}).status_code == 200
    assert not next(x for x in c.get(f"/projets/{projet}/schema").json()["pages"] if x["id"] == page)["nom"]
    lecture = TestClient(creer_app(url))
    assert lecture.patch(f"/pages/{page}", json={"nom": "X"}).status_code == 403


def test_api_supprimer_un_appareil(base):  # noqa: F811
    url, projet = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    schema = c.get(f"/projets/{projet}/schema").json()
    k1 = next(a for a in schema["appareils"] if a["repere"] == "=A1+S01-K1")
    page = c.post(f"/projets/{projet}/pages", json={"numero": "1", "structure": "=A1+S01"}).json()["id"]
    bobine = next(f for f in k1["fonctions"] if f["nom"] == "bobine")
    assert c.post(f"/pages/{page}/placements", json={"fonction": bobine["id"], "x": 30, "y": 80}).status_code == 200
    assert c.delete(f"/appareils/{k1['id']}").status_code == 200
    schema = c.get(f"/projets/{projet}/schema").json()
    assert "=A1+S01-K1" not in {a["repere"] for a in schema["appareils"]}
    assert 'data-type="placement"' not in c.get(f"/pages/{page}.svg", params={"editeur": True}).text
    assert c.delete(f"/appareils/{k1['id']}").status_code == 404
    assert TestClient(creer_app(url)).delete(f"/appareils/{schema['appareils'][0]['id']}").status_code == 403


def test_rendu_potentiel_des_traits_dans_l_editeur(base):  # noqa: F811
    """Éditeur : chaque trait de liaison porte le numéro de son potentiel (menu « Liaison / potentiel ») ; pas dans le
    rendu ordinaire (PDF, aperçu)."""
    url, projet = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    page = c.post(f"/projets/{projet}/pages", json={"numero": "1", "structure": "=A1+S01"}).json()["id"]
    fn = {(a["repere"], f["nom"]): f for a in c.get(f"/projets/{projet}/schema").json()["appareils"] for f in a["fonctions"]}
    c.post(f"/pages/{page}/placements", json={"fonction": fn[("=A1+S01-G1", "sortie")]["id"], "x": 30, "y": 40})
    c.post(f"/pages/{page}/placements", json={"fonction": fn[("=A1+S01-K1", "bobine")]["id"], "x": 30, "y": 80})
    editeur = c.get(f"/pages/{page}.svg", params={"editeur": True}).text
    assert re.search(r'<line class="fil" [^>]*data-potentiel="\d+">', editeur)
    assert "data-potentiel" not in c.get(f"/pages/{page}.svg").text
