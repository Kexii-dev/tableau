"""Refonte de l'interface, étape 7 (docs/ui/refonte-interface.md § 8 et § 9 ; docs/ui/guide-visuel.md) : variables de
couleur des thèmes clair et sombre et leurs contrastes (WCAG AA), aucune couleur codée en dur hors des variables, échelle
typographique, mouvement discret, thème choisi dans Affichage › Thème, icône du site, ARIA."""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app

from .test_ui_barres_panneaux import EDITEUR, _css, _fonction, _html, _js, registre  # noqa: F401  (fixture)

COULEUR = re.compile(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(")


def _sans_commentaires(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def _variables(bloc: str) -> dict[str, str]:
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"(--[\w-]+):\s*([^;]+);", bloc)}


def _bloc(css: str, debut: str) -> str:
    i = css.index(debut)
    return css[i:css.index("}", i)]


def _themes() -> dict[str, dict[str, str]]:
    css = _sans_commentaires(_css())
    clair = _variables(_bloc(css, ":root {"))
    sombre = _variables(_bloc(css, ":root[data-theme=sombre] {"))
    media = _variables(_bloc(css, ":root:not([data-theme=clair]) {"))
    assert media == sombre, "le thème sombre du système et le choix « sombre » doivent être identiques"
    return {"clair": clair, "sombre": {**clair, **sombre}}


def _luminance(hexa: str) -> float:
    h = hexa.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    canaux = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in canaux]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contraste(a: str, b: str) -> float:
    la, lb = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# (premier plan, fond, minimum) : 4,5:1 pour le texte, 3:1 pour les icônes, bords de champ, anneau de focus et
# indicateurs (onglet actif, outil actif).
PAIRES = [
    *[("--texte", f, 4.5) for f in ("--surface", "--surface-2", "--surface-3", "--fond", "--survol", "--barre")],
    *[("--texte-2", f, 4.5) for f in ("--surface", "--surface-2", "--surface-3", "--fond", "--survol", "--barre")],
    ("--lien", "--surface", 4.5), ("--lien", "--surface-2", 4.5), ("--lien", "--fond", 4.5),
    ("--sur-accent", "--accent", 4.5), ("--sur-accent", "--accent-survol", 4.5),
    ("--accent-texte", "--accent-fond", 4.5),
    ("--sur-accent", "--danger", 4.5), ("--sur-accent", "--danger-survol", 4.5),
    ("--erreur", "--surface", 4.5), ("--erreur", "--erreur-fond", 4.5),
    ("--avert", "--surface", 4.5), ("--avert", "--avert-fond", 4.5),
    ("--ok", "--surface", 4.5), ("--ok", "--ok-fond", 4.5),
    ("--bulle-texte", "--bulle-fond", 4.5), ("--bulle-texte-2", "--bulle-fond", 4.5),
    ("--icone", "--surface", 3), ("--icone", "--barre", 3), ("--icone", "--survol", 3),
    ("--bord-champ", "--surface", 3), ("--bord-champ", "--surface-3", 3),
    ("--focus", "--surface", 3), ("--focus", "--barre", 3), ("--focus", "--fond", 3),
    ("--accent", "--surface", 3), ("--accent-texte", "--surface", 4.5),
    # la page reste du papier blanc, la sélection (bleue, famille de l'accent) y reste lisible
    ("--selection", "--papier", 3),
    # contour d'une pastille de couleur tirée des données (teinte d'un fil) : visible quelle que soit la teinte
    ("--teinte-bord", "--surface", 3), ("--teinte-bord", "--surface-2", 3), ("--teinte-bord", "--fond-3d", 3),
]


@pytest.mark.parametrize("theme", ["clair", "sombre"])
def test_contrastes_wcag_aa_des_variables(theme):
    v = _themes()[theme]
    manques = []
    for avant, fond, minimum in PAIRES:
        c = contraste(v[avant], v[fond])
        if c < minimum:
            manques.append(f"{avant} sur {fond} : {c:.2f} < {minimum}")
    assert not manques, manques


def test_valeurs_de_la_specification():
    """§ 8 : les valeurs proposées pour le thème clair ; la page reste blanche dans les deux thèmes."""
    t = _themes()
    attendu = {"--fond": "#eef0f3", "--surface": "#ffffff", "--bord": "#d9dce1", "--texte": "#1b1f24", "--texte-2": "#59616b",
               "--accent": "#1f5fbf", "--accent-fond": "#e3ecfa", "--erreur": "#b42318", "--avert": "#8a4b0b",
               "--avert-fond": "#fff4e5", "--ok": "#1d6b3a", "--ok-fond": "#eaf6ee", "--selection": "#0a84ff"}
    assert {k: t["clair"][k].lower() for k in attendu} == attendu
    assert t["sombre"]["--papier"] == t["clair"]["--papier"] == "#ffffff"
    assert t["sombre"]["--selection"] == "#0a84ff"
    for nom in ("clair", "sombre"):  # les deux thèmes définissent les mêmes variables
        assert set(t[nom]) == set(t["clair"])


def test_aucune_couleur_codee_en_dur_hors_des_variables():
    """Une couleur (#…, rgb(), hsl()) n'apparaît que dans la définition d'une variable ; ailleurs, var(--…)."""
    css = _sans_commentaires(_css())
    fautives = []
    for regle in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        for decl in regle.group(2).split(";"):
            if ":" not in decl:
                continue
            prop, valeur = decl.split(":", 1)
            if not prop.strip().startswith("--") and COULEUR.search(valeur):
                fautives.append(f"{regle.group(1).strip()} {{ {decl.strip()} }}")
    assert not fautives, fautives
    # Le dessin des pages (SVG/PDF) ne dépend pas de la feuille : rendu.py n'a pas bougé pour le thème.
    assert "var(--papier)" in css and re.search(r"#page \{[^}]*background: var\(--papier\)", css)


def test_echelle_typographique_espacement_et_formes():
    css = _sans_commentaires(_css())
    v = _themes()["clair"]
    assert [v[f"--t-{x}"] for x in ("xs", "s", "m", "l", "xl")] == ["12px", "13px", "14px", "16px", "20px"]
    assert [v[f"--e{x}"] for x in (1, 2, 3, 4, 6)] == ["4px", "8px", "12px", "16px", "24px"]
    assert [v[f"--r-{x}"] for x in ("s", "m", "l")] == ["4px", "6px", "8px"]
    # Texte de l'interface en 13 px (§ 8, critique de design du 21/11) : --t-s ; la barre d'état aussi (≥ 12 px).
    assert re.search(r"body \{[^}]*font: 400 var\(--t-s\)/1\.4 var\(--police\)", css)
    assert re.search(r"#barre-etat \{[^}]*font-size: var\(--t-s\)", css)
    assert "system-ui" in v["--police"] and "ui-monospace" in v["--mono"]
    # Tailles hors échelle (12,5 px, 11,5 px…) : plus aucune ; 9 et 10 px seulement pour les marques minuscules.
    tailles = set(re.findall(r"font-size:\s*([\d.]+px)", css))
    assert tailles <= {"9px", "10px"}, tailles
    assert "linear-gradient" not in css and "radial-gradient" not in css  # aucun dégradé
    # Chiffres tabulaires pour les valeurs, chasse fixe pour repères et coordonnées.
    assert re.search(r"\.mono \{[^}]*font-family: var\(--mono\); font-variant-numeric: tabular-nums", css)
    assert re.search(r"#etat-curseur \{[^}]*tabular-nums", css)


def test_mouvement_discret_et_reduit():
    """Transitions et animations ≤ 150 ms (sauf le sablier d'enregistrement), coupées par prefers-reduced-motion."""
    css = _sans_commentaires(_css())
    assert _themes()["clair"]["--duree"] == "120ms"
    for decl in re.findall(r"(?:transition|animation):\s*([^;}]+)", css):
        if "tourne" in decl:
            continue
        for d in re.findall(r"(?<![\w-])(\d*\.?\d+)(ms|s)\b", decl):
            ms = float(d[0]) * (1 if d[1] == "ms" else 1000)
            assert ms <= 150, decl
    reduit = css[css.index("@media (prefers-reduced-motion: reduce)"):]
    assert "transition-duration: 0s" in reduit and "animation-duration: 0s" in reduit


def test_cibles_et_focus_visible():
    css = _sans_commentaires(_css())
    assert re.search(r"\.bouton-icone \{ width: 32px; height: 32px", css)
    assert re.search(r"#barre-menus > button \{[^}]*min-height: 32px", css)
    assert re.search(r"\.menu-entree \{[^}]*min-height: 30px", css)
    assert re.search(r"(?m)^:focus-visible \{ outline: 2px solid var\(--focus\)", css)
    assert re.search(r"#recherche-liste li \{[^}]*min-height: 32px", css)
    # Petites cibles relevées par la critique de design : flèche d'une famille d'outils ≥ 20 px, croix d'onglet 24 px,
    # libellé d'une case ≥ 24 px de haut, champ de recherche à la hauteur de sa boîte (32 px).
    assert re.search(r"\.bouton-fleche \{ width: 20px; height: 32px", css)
    assert re.search(r"\.onglet-fermer \{[^}]*width: 24px; height: 24px", css)
    assert re.search(r":where\(label:has\(> input\[type=checkbox\], > input\[type=radio\]\)\) \{[^}]*min-height: 24px", css)
    assert re.search(r"#recherche \{[^}]*align-self: stretch", css)
    assert re.search(r"#recherche-boite \{[^}]*height: 32px", css)


def test_theme_affichage_clair_sombre_systeme(registre):  # noqa: F811
    """Affichage › Thème : clair, sombre, système (bouton radio), retenu par navigateur web (lecture protégée), posé
    avant le premier rendu par theme.js ; la vue 3D reprend le fond du thème."""
    js, html = _js(), _html()
    menus = js[js.index("const MENUS = ["):js.index("];", js.index("const MENUS = ["))]
    assert '{ cle: "a_theme", sous: ["theme_clair", "theme_sombre", "|", "theme_systeme"] }' in menus
    for id_ in ("theme_clair", "theme_sombre", "theme_systeme"):
        assert registre["actions"][id_]["faire"]
        for langue in ("fr", "de", "en"):
            assert registre["T"][langue][id_]
    assert (registre["T"]["fr"]["a_theme"], registre["T"]["de"]["a_theme"], registre["T"]["en"]["a_theme"]) == ("Thème", "Farbschema", "Theme")
    changer = _fonction(js, "changerTheme")
    assert 'ecrireMemo("tableau.theme", theme)' in changer and "document.documentElement.dataset.theme" in changer
    assert "teinterVue3d()" in changer and 'lireMemo("tableau.theme")' in _fonction(js, "themeChoisi")
    theme = (EDITEUR / "theme.js").read_text(encoding="utf-8")
    assert "try {" in theme and "catch" in theme and 'localStorage.getItem("tableau.theme")' in theme
    tete = html[:html.index("</head>")]
    assert '<script src="theme.js"></script>' in tete and '<meta name="color-scheme" content="light dark">' in tete
    v3d = (EDITEUR / "visionneuse3d.js").read_text(encoding="utf-8")
    assert '"--fond-3d"' in v3d and "teinter()" in v3d
    css = _css()
    assert "@media (prefers-color-scheme: dark)" in css and ":root:not([data-theme=clair])" in css
    assert ":root[data-theme=sombre]" in css and "color-scheme: dark" in css


def test_icone_du_site(url_base):
    """/favicon.ico (là où les navigateurs la cherchent, sans connexion) et favicon.svg de l'éditeur."""
    url = url_base  # SQLite et PostgreSQL (revue du 21/11 b, n° 32)
    for app in (creer_app(url), creer_app(url, authentification="mot_de_passe")):
        c = TestClient(app)
        r = c.get("/favicon.ico")
        assert r.status_code == 200 and r.headers["content-type"] == "image/x-icon" and r.content[:4] == b"\x00\x00\x01\x00"
    c = TestClient(creer_app(url))
    r = c.get("/editeur/favicon.svg")
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/svg+xml")
    html = _html()
    assert '<link rel="icon" href="favicon.svg" type="image/svg+xml">' in html and '<link rel="icon" href="/favicon.ico"' in html


def test_racine_ouvre_l_editeur(url_base):
    """L'adresse du serveur seule mène à l'éditeur au lieu d'un 404."""
    url = url_base  # SQLite et PostgreSQL (revue du 21/11 b, n° 32)
    c = TestClient(creer_app(url))
    r = c.get("/", follow_redirects=False)
    assert r.status_code == 307 and r.headers["location"] == "/editeur/"


def test_racine_ouvre_l_editeur_avec_connexion(url_base):
    """Avec la connexion par mot de passe, la racine mène aussi à l'éditeur (qui affiche la connexion), pas à un 401."""
    url = url_base  # SQLite et PostgreSQL (revue du 21/11 b, n° 32)
    c = TestClient(creer_app(url, None, True, "mot_de_passe"))
    for chemin in ("/", "/editeur"):
        r = c.get(chemin, follow_redirects=False)
        assert r.status_code == 307 and r.headers["location"] == "/editeur/"
    assert c.get("/profils").status_code == 401


def test_aria_boutons_a_icone_et_annonces():
    """Chaque bouton sans texte porte un nom (data-t-label, aria-label, ou l'action du registre qui le pose) ; la
    barre d'état annonce l'enregistrement, le mode et la sélection."""
    html, js = _html(), _js()
    for m in re.finditer(r"<button\b([^>]*)>(.*?)</button>", html, re.S):
        attrs, texte = m.group(1), re.sub(r"<[^>]+>", "", m.group(2)).strip()
        if texte or "data-t=" in attrs or "data-t=" in m.group(2):
            continue
        assert re.search(r"data-t-label=|aria-label=|data-action=|id=\"(etat-|nom-projet|accueil-retour|connexion-oidc)", attrs), attrs
    # Boutons à icône du registre et des panneaux : aria-label posé avec le nom de l'action.
    assert 'if (nom) el.setAttribute("aria-label", nomAction(a));' in js
    for ident in ("etat-enregistrement", "mode", "etat-selection"):
        assert re.search(rf'id="{ident}"[^>]*aria-live="polite"', html), ident
    assert 'id="message" role="status"' in html
    # États vides : une icône, un titre, un mot d'aide, en trois langues.
    vide = _fonction(js, "etatVide")
    assert "etat-vide-icone" in vide and "textContent = titre" in vide
    assert 'etatVide("ok", t("vide_constats_titre")' in js and "vide_page" in _fonction(js, "afficherPage")


@pytest.mark.skipif(__import__("shutil").which("node") is None, reason="node absent")
def test_couleurs_tirees_des_donnees_lisibles_dans_les_deux_themes():
    """Recette UI étape 7, reste : une couleur venue des données (teinte d'un fil, d'un câble routé) est ajustée sur le
    fond de la vue 3D du thème (`couleurs.js`, `couleurLisible`) jusqu'à 3:1, en gardant sa teinte quand elle suffit ; la
    visionneuse l'emploie pour chaque fil et la refait au changement de thème."""
    import json
    import subprocess

    from tableau.db.depot_routage import COULEUR_CABLE, COULEUR_FIL_DEFAUT, COULEURS_FIL

    couleurs = sorted({*COULEURS_FIL.values(), COULEUR_FIL_DEFAUT, COULEUR_CABLE})
    t = _themes()
    fonds = {nom: t[nom]["--fond-3d"] for nom in ("clair", "sombre")}
    script = (f"import {{ couleurLisible }} from {json.dumps((EDITEUR / 'couleurs.js').as_uri())};\n"
              f"const c = {json.dumps(couleurs)}, f = {json.dumps(fonds)};\n"
              "console.log(JSON.stringify(Object.fromEntries(Object.entries(f).map(([n, x]) => "
              "[n, c.map((k) => couleurLisible(k, x, 3))]))));\n")
    sortie = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True,
                                       check=True).stdout)
    for nom, fond in fonds.items():
        for avant, apres in zip(couleurs, sortie[nom], strict=True):
            assert contraste(apres, fond) >= 3, (nom, avant, apres)
            if contraste(avant, fond) >= 3:
                assert apres == avant, (nom, avant)                 # déjà lisible : la teinte des données reste
    # le noir (BK) devient clair sur le fond sombre, le blanc (WH) sombre sur le fond clair
    assert sortie["sombre"][couleurs.index(COULEURS_FIL["BK"])] != COULEURS_FIL["BK"]
    assert sortie["clair"][couleurs.index(COULEURS_FIL["WH"])] != COULEURS_FIL["WH"]
    v3d = (EDITEUR / "visionneuse3d.js").read_text(encoding="utf-8")
    assert 'import { couleurLisible } from "./couleurs.js";' in v3d and "couleurLisible(f.couleur_affichage, fondTheme(), 3)" in v3d
    assert "teinter() { scene3.background = new THREE.Color(fondTheme()); couleursFils();" in v3d
    # la pastille de la liste des fils garde la teinte exacte, avec un contour lisible (--teinte-bord, paires ci-dessus)
    assert re.search(r"#v3d-fils \.teinte \{[^}]*border: 1px solid var\(--teinte-bord\)", _css())
