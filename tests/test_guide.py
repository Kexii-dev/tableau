"""Lot 8 des restes (docs/architecture/restes.md) : Aide › Guide d'utilisation. Le guide (docs/guide/*.md) ne cite que
ce qui existe : chapitres, ancres et images ; chemins de menus (« **Fichier › Exporter › PDF du projet** ») et entrées
de menus contextuels (« clic droit › « Renommer… » ») contre le registre de l'éditeur ; touches (`<kbd>`) contre les
touches du registre ; commandes `tableau` contre le parseur de la ligne de commande. Puis le rendu HTML servi par
l'API (/guide/), sa recherche, la touche F1 et les boutons « ? » des fenêtres de l'éditeur. Les traductions
(docs/guide/de/, docs/guide/en/) : mêmes fichiers, mêmes ancres, mêmes liens et images, libellés et touches du catalogue
de leur langue, repli sur le français pour un chapitre pas encore traduit."""

from __future__ import annotations

import argparse
import json
import re
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tableau import guide
from tableau.api import creer_app
from tableau.cli import construire_parseur
from tableau.constats import catalogue

from .conftest import PROFIL_DEMO

RACINE = PROFIL_DEMO.parents[1]
DOSSIER = RACINE / "docs" / "guide"
EDITEUR = RACINE / "src" / "tableau" / "editeur"
NODE = shutil.which("node")

CHAPITRES_ATTENDUS = [
    "index", "01-demarrer", "02-ecran", "03-projets-et-pages", "04-symboles-et-appareils", "05-liaisons-et-potentiels",
    "06-bornes-cables-fiches", "07-macros", "08-renvois-croises", "09-rapports-et-nomenclatures",
    "10-implantation-3d-fabrication", "11-controles", "12-traduction", "13-exports", "14-revisions-et-travail-a-plusieurs",
    "15-droits", "16-annuler", "17-ligne-de-commande", "18-termes-eplan", "19-atelier-articles",
]

# Touches traitées hors du registre (`raccourciClavier`, menus, outils), écrites comme l'éditeur les affiche.
TOUCHES_HORS_REGISTRE = {
    "fr": {"Alt", "F10", "Maj+F10", "Menu", "Entrée", "Maj+Tab", "Maj", "Ctrl"},
    "de": {"Alt", "F10", "Umschalt+F10", "Menütaste", "Eingabe", "Umschalt+Tab", "Umschalt", "Strg"},
    "en": {"Alt", "F10", "Shift+F10", "Menu key", "Enter", "Shift+Tab", "Shift", "Ctrl"},
}


def _textes() -> dict[str, str]:
    return {c.slug: c.texte() for c in guide.chapitres(DOSSIER)}


def _traduits(langue: str) -> dict[str, str]:
    """Les chapitres traduits dans `langue` (seulement eux, pas le repli français)."""
    return {c.slug: c.texte() for c in guide.chapitres(DOSSIER, langue) if c.langue == langue}


def _sans_code(texte: str) -> str:
    return re.sub(r"```.*?```", "", texte, flags=re.S)


@pytest.fixture(scope="module")
def ui():
    """Menus de l'éditeur (libellés français) et touches du registre, évalués par node."""
    if NODE is None:
        pytest.skip("node absent")
    js = (EDITEUR / "editeur.js").read_text(encoding="utf-8")
    textes = js[js.index("const T = {"):js.index("\n};\n", js.index("const T = {")) + 3]
    bloc = js[js.index("const projetOuvert = "):js.index("const NS = ")]
    script = textes + bloc + """
const sortie = {};
for (const langue of ["fr", "de", "en"]) {
const L = (c) => T[langue][c] || c;
const arbre = (e) => typeof e === "string" ? (e === "|" ? null : { l: L(ACTIONS[e].cle) })
  : { l: L(e.cle), sous: typeof e.sous === "function" ? "calcule" : e.sous.map(arbre).filter(Boolean) };
const libelles = new Set(Object.values(ACTIONS).map((a) => L(a.cle)));
for (const f of Object.values(MENUS_CONTEXTUELS)) {
  let r = [];
  try { r = f({}); } catch { r = []; }
  for (const e of r) if (typeof e === "object" && e.cle) libelles.add(L(e.cle));
}
const touches = Object.values(ACTIONS).flatMap((a) => [a.touche, ...(a.autres || [])]).filter(Boolean);
const N = T[langue];
sortie[langue] = { menus: MENUS.map((m) => ({ l: L(m.cle), sous: m.entrees.map(arbre).filter(Boolean) })),
  libelles: [...libelles], touches, noms: { Ctrl: N.touche_ctrl, Shift: N.touche_maj, Delete: N.touche_supprimer,
  PageUp: N.touche_page_prec, PageDown: N.touche_page_suiv, Enter: N.touche_entree, Escape: N.touche_echap,
  Tab: "Tab", Alt: "Alt", ArrowLeft: "←", ArrowRight: "→", ArrowUp: "↑", ArrowDown: "↓" } };
}
console.log(JSON.stringify(sortie));"""
    r = subprocess.run([NODE], input=script, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    par_langue = json.loads(r.stdout)
    return {**par_langue["fr"], "langues": par_langue}


# --- le guide et ses liens ------------------------------------------------------------------------------------------


def test_chapitres_dans_l_ordre_avec_un_titre():
    liste = guide.chapitres(DOSSIER)
    assert [c.slug for c in liste] == CHAPITRES_ATTENDUS
    assert all(c.titre and c.titre != c.slug for c in liste)
    sommaire = (DOSSIER / "index.md").read_text(encoding="utf-8")
    for slug in CHAPITRES_ATTENDUS[1:]:  # le sommaire mène à chaque chapitre
        assert f"]({slug}.md)" in sommaire, slug


def test_liens_internes_ancres_et_images_existent():
    textes = _textes()
    ancres = {slug: {a for _, _, a in guide.rendre_markdown(t).titres} for slug, t in textes.items()}
    images = {p.name for p in (DOSSIER / "images").iterdir()}
    utilisees = set()
    for slug, texte in textes.items():
        for cible in re.findall(r"(?<!!)\[[^\]]+\]\(([^)\s]+)\)", _sans_code(texte)):
            if cible.startswith(("http://", "https://")):
                continue
            m = re.fullmatch(r"([\w-]+)\.md(?:#([\w-]+))?|#([\w-]+)", cible)
            assert m, (slug, cible)
            cible_slug, ancre = (m.group(1), m.group(2)) if m.group(1) else (slug, m.group(3))
            assert cible_slug in textes, (slug, cible)
            assert ancre is None or ancre in ancres[cible_slug], (slug, cible)
        for image in re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", texte):
            assert image.startswith("images/") and image[7:] in images, (slug, image)
            utilisees.add(image[7:])
    assert images == utilisees, "image du guide sans usage"


def _verifier_menus(ui: dict, textes: dict[str, str]) -> int:
    """**Menu › Sous-menu › Entrée** : chaque étape existe dans la barre de menus (libellés de la langue du texte,
    « … » final facultatif). Clic droit › « Entrée » : un libellé d'action ou de sous-menu du registre."""
    def norme(x: str) -> str:
        return re.sub(r"\s+", " ", x).strip().rstrip("…").strip()

    menus = {norme(m["l"]): m for m in ui["menus"]}
    vus = 0
    for slug, texte in textes.items():
        for gras in re.findall(r"\*\*(.+?)\*\*", _sans_code(texte), flags=re.S):
            etapes = [norme(x) for x in gras.split("›")]
            if len(etapes) < 2 or etapes[0] not in menus:
                continue
            noeud = menus[etapes[0]]
            for etape in etapes[1:]:
                if noeud.get("sous") == "calcule":
                    break  # entrées calculées (projets récents, listes du profil)
                suivant = next((e for e in noeud.get("sous", []) if norme(e["l"]) == etape), None)
                assert suivant, f"{slug} : « {gras} » ({etape} absent de {noeud['l']})"
                noeud = suivant
            vus += 1
        libelles = {norme(x) for x in ui["libelles"]}
        for cite in re.findall(r"›\s*«\s*([^»]+?)\s*»", _sans_code(texte)):
            assert norme(cite) in libelles, f"{slug} : « {cite} »"
    return vus


def test_chemins_de_menus_cites_existent(ui):
    assert _verifier_menus(ui, _textes()) > 60


def _verifier_touches(ui: dict, textes: dict[str, str], langue: str) -> set[str]:
    noms = ui["noms"]

    def affiche(touche: str) -> str:  # comme `texteTouche` de l'éditeur
        return "+".join(noms.get(x, x.upper()) for x in touche.split("+"))

    connues = {affiche(t) for t in ui["touches"]} | TOUCHES_HORS_REGISTRE[langue]
    citees = set()
    for slug, texte in textes.items():
        for touche in re.findall(r"<kbd>(.+?)</kbd>", texte):
            assert touche in connues, f"{langue}/{slug} : <kbd>{touche}</kbd>"
            citees.add(touche)
    return citees


def test_touches_citees_existent(ui):
    assert {"F1", "Ctrl+Z", "Ctrl+K", "F2", "Suppr", "R", "Tab"} <= _verifier_touches(ui, _textes(), "fr")


def _commandes(parseur: argparse.ArgumentParser) -> dict[str, argparse.ArgumentParser]:
    for action in parseur._actions:
        if isinstance(action, argparse._SubParsersAction):
            return action.choices
    return {}


def _options(parseur: argparse.ArgumentParser) -> set[str]:
    return {o for a in parseur._actions for o in a.option_strings}


def _verifier_commande(ligne: str, parseur: argparse.ArgumentParser) -> None:
    mots = shlex.split(ligne)
    mots = mots[mots.index("tableau") + 1:]
    p = parseur
    while mots:
        mot = mots.pop(0)
        if mot == "--":
            break
        if mot.startswith("-"):
            option = mot.split("=")[0]
            assert option in _options(p), f"{ligne} : option {option} inconnue de « {p.prog} »"
            action = next(a for a in p._actions if option in a.option_strings)
            if action.nargs != 0 and "=" not in mot and mots and not mots[0].startswith("--"):
                mots.pop(0)
            continue
        sous = _commandes(p)
        if sous:
            assert mot in sous, f"{ligne} : commande « {mot} » inconnue de « {p.prog} »"
            p = sous[mot]


def test_commandes_citees_existent():
    """Chaque ligne `tableau …` (blocs de code et code en ligne) : commandes, sous-commandes et options connues du
    parseur ; et chaque commande du tableau de référence du chapitre 17."""
    parseur = construire_parseur()
    vues = 0
    textes = [*_textes().items()] + [(f"{l}/{k}", v) for l in guide.LANGUES_TRADUITES for k, v in _traduits(l).items()]
    for slug, texte in textes:
        lignes = [x for bloc in re.findall(r"```\n(.*?)```", texte, flags=re.S) for x in bloc.splitlines()]
        lignes += re.findall(r"`(tableau [^`]+)`", texte)
        for ligne in lignes:
            if re.match(r"\s*(uv run (--\S+ )*)?tableau\b", ligne) and "…" not in ligne:
                _verifier_commande(ligne.split("#")[0], parseur)
                vues += 1
    assert vues > 40
    # Tableau de référence du chapitre 17 : « `projet creer`, `lister` » abrège « projet lister » (les suivantes
    # gardent le préfixe de la première) ; chaque chemin existe, et toute commande du parseur y figure.
    reference = (DOSSIER / "17-ligne-de-commande.md").read_text(encoding="utf-8")
    racine = _commandes(parseur)
    citees = set()
    for cellule in re.findall(r"^\| (`[^|]+`) \|", reference, flags=re.M):
        commandes = re.findall(r"`([^`]+)`", cellule)
        if commandes[0].startswith("-"):
            continue  # tableau des options communes
        premiere = commandes[0].split()
        for commande in commandes:
            mots = commande.split()
            chemin = mots if mots[0] in racine and (len(premiere) == 1 or mots[0] == premiere[0]) else (
                premiere[:-1] + mots)
            sous = racine
            for mot in chemin:
                assert mot in sous, (commande, chemin)
                sous = _commandes(sous[mot])
            citees.add(" ".join(chemin))

    def feuilles(choix, prefixe):
        for nom, sous in choix.items():
            if _commandes(sous):
                yield from feuilles(_commandes(sous), prefixe + [nom])
            else:
                yield " ".join(prefixe + [nom])

    assert set(feuilles(racine, [])) <= citees, sorted(set(feuilles(racine, [])) - citees)


# --- rendu Markdown ---------------------------------------------------------------------------------------------------


def test_rendu_markdown_echappe_le_html_et_garde_kbd():
    r = guide.rendre_markdown(
        "# Titre `x`\n\nUn <script>alert(1)</script> et <kbd>Ctrl+Z</kbd>, **gras**, `<b>`, "
        "[lien](02-ecran.md#la-barre-d-etat), [sommaire](index.md).\n\n"
        "- un\n  - un bis\n- deux\n\n3. trois\n4. quatre\n\n| A | B |\n|---|---|\n| `c` | d |\n\n> note\n\n"
        "```\ntableau --help <x>\n```\n\n![Légende](images/a.jpg)\n", suffixe="?langue=de")
    h = r.html.replace("\n", "")
    assert "<script>" not in h and "&lt;script&gt;" in h
    assert "<kbd>Ctrl+Z</kbd>" in h and "<strong>gras</strong>" in h and "<code>&lt;b&gt;</code>" in h
    assert '<a href="02-ecran?langue=de#la-barre-d-etat">lien</a>' in h and '<a href="./?langue=de">sommaire</a>' in h
    assert "<ul><li>un<ul><li>un bis</li></ul></li><li>deux</li></ul>" in h
    assert '<ol start="3"><li>trois</li><li>quatre</li></ol>' in h
    assert "<th>A</th>" in h and "<td><code>c</code></td>" in h
    assert '<aside class="note"><p>note</p></aside>' in h
    assert "<pre><code>tableau --help &lt;x&gt;</code></pre>" in r.html
    assert '<figure><img src="images/a.jpg" alt="Légende" loading="lazy"><figcaption>Légende</figcaption></figure>' in h
    assert r.titres == [(1, "Titre x", "titre-x")]
    assert guide.ancre("Usinages et plan de perçage") == "usinages-et-plan-de-percage"
    assert guide.ancre("Poser l'armoire, la plaque, les rails") == "poser-l-armoire-la-plaque-les-rails"


def test_recherche_sans_accents_ni_casse():
    liste = guide.chapitres(DOSSIER)
    r = guide.chercher("BORNE reserve", liste)
    assert r and all("<mark>" in x.extrait for x in r)
    assert any(x.chapitre.slug == "06-bornes-cables-fiches" for x in r)
    assert guide.chercher("x", liste) == [] and guide.chercher("mot-introuvable-zzz", liste) == []


# --- API ----------------------------------------------------------------------------------------------------------------


@pytest.fixture
def client(url_base):
    return TestClient(creer_app(url_base))  # SQLite et PostgreSQL (revue du 21/11 b, n° 32)


def test_guide_servi_par_l_api(client):
    r = client.get("/guide", follow_redirects=False)
    assert r.status_code == 307 and r.headers["location"] == "/guide/"
    r = client.get("/guide/")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert "<title>Guide d'utilisation — Guide d'utilisation</title>" in r.text
    for c in guide.chapitres(DOSSIER)[1:]:
        assert f'href="{c.slug}"' in r.text  # sommaire latéral
    r = client.get("/guide/02-ecran")
    assert r.status_code == 200
    assert 'id="la-barre-d-etat"' in r.text and 'aria-current="page"' in r.text and 'rel="next"' in r.text
    assert '<link rel="stylesheet" href="/editeur/guide.css">' in r.text and '<script src="/editeur/theme.js">' in r.text
    assert "guide-langue" not in r.text  # en français : pas de bandeau
    assert client.get("/guide/inconnu").status_code == 404
    assert client.get("/guide/..%2Fapi").status_code == 404
    r = client.get("/guide/images/schema.jpg")
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"
    assert client.get("/guide/images/absent.jpg").status_code == 404
    assert client.get("/guide/images/..%2F..%2Fpyproject.toml").status_code == 404
    assert client.get("/editeur/guide.css").status_code == 200


def test_guide_dans_la_langue_de_l_interface(client, tmp_path, monkeypatch):
    # Repli : copie du guide où l'anglais du chapitre 13 et du sommaire manque (tous sont traduits dans le dépôt).
    copie = tmp_path / "guide"
    shutil.copytree(DOSSIER, copie)
    (copie / "en" / "13-exports.md").unlink()
    (copie / "en" / "index.md").unlink()
    monkeypatch.setattr(guide, "dossier_guide", lambda: copie)
    r = client.get("/guide/13-exports?langue=en")  # pas traduit : le français, avec une ligne discrète
    assert '<html lang="en">' in r.text and '<main class="guide-texte" lang="fr">' in r.text
    assert '<p class="guide-langue" lang="en">This chapter has not been translated yet.</p>' in r.text
    assert "User guide" in r.text
    assert 'href="10-implantation-3d-fabrication?langue=en#usinages-et-plan-de-percage"' in r.text  # la langue suit
    assert '<input type="hidden" name="langue" value="en">' in r.text
    r = client.get("/guide/", headers={"Accept-Language": "en"})
    assert "This chapter has not been translated yet." in r.text and "Contents" in r.text
    r = client.get("/guide/recherche", params={"q": "nuage révision", "langue": "en"})
    assert r.status_code == 200 and "result(s) for" in r.text and "<mark>" in r.text
    r = client.get("/guide/recherche", params={"q": "<script>zzz"})
    assert "<script>zzz" not in r.text and "Aucun résultat pour « &lt;script&gt;zzz »" in r.text


def test_textes_du_guide_au_catalogue():
    for langue in ("fr", "de", "en"):
        textes = {k: v for k, v in catalogue(langue).items() if k.startswith("guide.")}
        assert len(textes) == 12, langue
        assert not any("ß" in v for v in textes.values())
        if langue != "fr":
            assert not any(" :" in v for v in textes.values()), langue


def test_paquet_installe_le_guide():
    """La roue emporte docs/guide sous tableau/guide_md (lu par `dossier_guide` quand le dépôt n'est pas là)."""
    pyproject = (RACINE / "pyproject.toml").read_text(encoding="utf-8")
    assert '"docs/guide" = "tableau/guide_md"' in pyproject
    assert guide.dossier_guide() == DOSSIER or guide.dossier_guide() == Path(guide.__file__).parent / "guide_md"


# --- éditeur -------------------------------------------------------------------------------------------------------------


def test_aide_guide_et_f1_dans_l_editeur(ui):
    js = (EDITEUR / "editeur.js").read_text(encoding="utf-8")
    html = (EDITEUR / "index.html").read_text(encoding="utf-8")
    assert re.search(r'documentation: \{ cle: "a_documentation", touche: "F1", faire: \(\) => ouvrirGuide\(chapitreAide\(\)\) \}', js)
    assert "F1" in ui["touches"]
    aide = next(m for m in ui["menus"] if m["l"] == "Aide")
    assert [e["l"] for e in aide["sous"]] == ["Raccourcis clavier", "Guide d'utilisation", "À propos de tableau"]
    assert re.search(r'if \(ev\.key === "F1"[^\n]*\{\n\s*ev\.preventDefault\(\);[^\n]*\n\s*fermerMenus\(\);\n\s*executer\("documentation"\)', js)
    assert "window.open(`/guide/${page || \"\"}?langue=${etat.langue}" in js
    # Bouton « ? » des fenêtres : chaque fenêtre existe, chaque chapitre et chaque ancre aussi.
    bloc = js[js.index("const AIDE_FENETRES = {"):js.index("};", js.index("const AIDE_FENETRES = {"))]
    fenetres = dict(re.findall(r'"?([\w-]+)"?: "([\w-]+#[\w-]+)"', bloc))
    assert len(fenetres) >= 14
    textes = _textes()
    for fenetre, chapitre in fenetres.items():
        assert re.search(rf'<(dialog|section) id="{fenetre}"', html), fenetre
        slug, ancre = chapitre.split("#")
        assert ancre in {a for _, _, a in guide.rendre_markdown(textes[slug]).titres}, chapitre


def test_feuille_du_guide_sans_couleur_en_dur():
    css = re.sub(r"/\*.*?\*/", "", (EDITEUR / "guide.css").read_text(encoding="utf-8"), flags=re.S)
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(", css)
    assert not re.findall(r"font-size:\s*[\d.]+px", css)
    assert "gradient" not in css and "var(--accent)" in css


# --- guide traduit (docs/guide/de/, docs/guide/en/) ------------------------------------------------------------------


def _structure(texte: str) -> tuple[list, list, list]:
    """Titres (niveau, ancre), cibles des liens et images, dans l'ordre : ce qu'une traduction garde à l'identique."""
    titres = [(n, a) for n, _, a in guide.rendre_markdown(texte).titres]
    sans_code = _sans_code(texte)
    return (titres, re.findall(r"(?<!!)\[[^\]]+\]\(([^)\s]+)\)", sans_code),
            re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", sans_code))


@pytest.mark.parametrize("langue", guide.LANGUES_TRADUITES)
def test_traduction_garde_titres_ancres_liens_et_images(langue):
    """Un chapitre traduit a le nom d'un chapitre français, les mêmes titres (niveau et ancre `{#…}` du français),
    les mêmes cibles de liens et les mêmes images (partagées : `images/…`, pas de copie par langue)."""
    dossier = DOSSIER / langue
    assert not (dossier / "images").exists()
    francais = _textes()
    for f in sorted(dossier.glob("*.md")):
        assert f.stem in francais, f.name
        texte = f.read_text(encoding="utf-8")
        assert _structure(texte) == _structure(francais[f.stem]), f.name
        for ligne in re.findall(r"^#{1,4} .*$", _sans_code(texte), flags=re.M):
            assert re.search(r" \{#[a-z0-9-]+\}$", ligne), f"{f.name} : titre sans ancre française : {ligne}"


def test_guide_allemand_en_allemand_de_suisse():
    """Allemand de Suisse : « ss », jamais « ß » (comme les catalogues)."""
    for f in sorted((DOSSIER / "de").glob("*.md")):
        assert "ß" not in f.read_text(encoding="utf-8"), f.name
    assert list(_traduits("de")) == CHAPITRES_ATTENDUS  # tout le guide, sommaire compris


@pytest.mark.parametrize("langue", guide.LANGUES_TRADUITES)
def test_traduction_cite_les_menus_et_touches_de_son_catalogue(ui, langue):
    textes = _traduits(langue)
    if not textes:
        pytest.skip(f"aucun chapitre traduit en {langue}")
    _verifier_menus(ui["langues"][langue], textes)
    _verifier_touches(ui["langues"][langue], textes, langue)


def test_chapitres_par_langue_avec_repli_sur_le_francais(tmp_path):
    (tmp_path / "index.md").write_text("# Sommaire\n\n[Un](01-un.md)\n", encoding="utf-8")
    (tmp_path / "01-un.md").write_text("# Premier\n\n## Importer un projet\n", encoding="utf-8")
    (tmp_path / "02-deux.md").write_text("# Second\n", encoding="utf-8")
    (tmp_path / "de").mkdir()
    (tmp_path / "de" / "01-un.md").write_text("# Erstes {#premier}\n\n## Projekt importieren {#importer-un-projet}\n",
                                              encoding="utf-8")
    (tmp_path / "de" / "99-orphelin.md").write_text("# Ohne französisches Kapitel\n", encoding="utf-8")
    liste = guide.chapitres(tmp_path, "de")
    assert [(c.slug, c.titre, c.langue) for c in liste] == [
        ("index", "Sommaire", "fr"), ("01-un", "Erstes", "de"), ("02-deux", "Second", "fr")]
    assert [c.langue for c in guide.chapitres(tmp_path, "it")] == ["fr", "fr", "fr"]
    r = guide.rendre_markdown(liste[1].texte())
    assert r.titres == [(1, "Erstes", "premier"), (2, "Projekt importieren", "importer-un-projet")]
    assert '<h2 id="importer-un-projet">Projekt importieren</h2>' in r.html
    resultats = guide.chercher("projekt", liste)
    assert [(x.chapitre.slug, x.section, x.ancre) for x in resultats] == [
        ("01-un", "Projekt importieren", "importer-un-projet")]


def test_guide_servi_dans_la_langue_de_l_interface(client):
    r = client.get("/guide/01-demarrer?langue=de")
    assert '<html lang="de">' in r.text and '<main class="guide-texte" lang="de">' in r.text
    assert "guide-langue" not in r.text  # traduit : pas de ligne « pas encore traduit »
    assert '<h1 id="demarrer">Erste Schritte</h1>' in r.text and 'id="ce-qu-il-faut"' in r.text
    assert 'src="images/accueil.jpg"' in r.text  # images partagées, même adresse dans toutes les langues
    assert client.get("/guide/images/accueil.jpg").status_code == 200
    assert ">Exportieren</a>" in r.text  # sommaire : titres allemands des chapitres traduits
    r = client.get("/guide/", headers={"Accept-Language": "de"})
    assert '<main class="guide-texte" lang="de">' in r.text and "guide-langue" not in r.text
    r = client.get("/guide/01-demarrer?langue=en")  # traduit en anglais aussi
    assert '<main class="guide-texte" lang="en">' in r.text and "guide-langue" not in r.text
    assert '<h1 id="demarrer">Getting started</h1>' in r.text and ">Exporting</a>" in r.text
    r = client.get("/guide/recherche", params={"q": "Klemmleiste", "langue": "de"})
    assert r.status_code == 200 and "<mark>" in r.text and "?langue=de#" in r.text
    r = client.get("/guide/01-demarrer")
    assert '<main class="guide-texte" lang="fr">' in r.text and "Erste Schritte" not in r.text
