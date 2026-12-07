"""Guide d'utilisation (`docs/guide/*.md`) servi en HTML par l'API : Aide › Guide d'utilisation de l'éditeur (F1).

Le guide est écrit en Markdown, un fichier par chapitre (`index.md`, puis `01-demarrer.md`, `02-ecran.md`… dans
l'ordre des noms). Le rendu est fait ici, sans dépendance : le sous-ensemble de Markdown dont le guide a besoin
(titres, paragraphes, listes imbriquées, tableaux, blocs de code, citations, liens, images, gras, code, `<kbd>`).
Tout autre HTML est échappé. Les liens `chapitre.md#ancre` deviennent des liens entre pages du guide ; l'ancre d'un
titre est son texte sans accents, en minuscules, les mots joints par `-` (« Usinages et plan de perçage » →
`usinages-et-plan-de-percage`).

Routes : `GET /guide/` (sommaire), `GET /guide/{chapitre}`, `GET /guide/recherche?q=…` (recherche simple, tous les
mots, sans tenir compte des accents ni de la casse), `GET /guide/images/{fichier}`. Les textes autour du guide
(sommaire, recherche, précédent, suivant) viennent du catalogue (`guide.*`) dans la langue de la requête
(`?langue=`, sinon `Accept-Language`).

Le guide existe par langue : le français dans `docs/guide/`, les traductions dans `docs/guide/de/` et `docs/guide/en/`
(mêmes noms de fichiers ; les images de `docs/guide/images/` sont partagées). Le sommaire et l'ordre des chapitres
sont ceux du français ; chaque chapitre est servi dans la langue de la requête s'il y est traduit, sinon en français,
avec en tête une ligne discrète (`guide.pas_traduit`). Un titre traduit garde l'ancre du titre français, écrite à la
fin de la ligne : `## Ein Projekt importieren {#importer-un-projet}` ; les liens `chapitre.md#ancre` et les boutons
« ? » de l'éditeur valent ainsi dans toutes les langues. Les couleurs sont celles de l'éditeur (`editeur.css`, `guide.css` : variables seulement), le thème
choisi dans l'éditeur (`theme.js`) vaut aussi pour le guide.
"""

from __future__ import annotations

import html
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response

from tableau.constats import LANGUE, msg


def dossier_guide() -> Path:
    """Le guide installé avec le paquet (roue : `tableau/guide_md`), sinon celui du dépôt (`docs/guide`)."""
    paquet = Path(__file__).parent / "guide_md"
    return paquet if paquet.is_dir() else Path(__file__).resolve().parents[2] / "docs" / "guide"


# --- Markdown ---------------------------------------------------------------------------------------------------


LANGUES_TRADUITES = ("de", "en")
_ANCRE_EXPLICITE = re.compile(r"\s*\{#([a-z0-9-]+)\}\s*$")


def titre_et_ancre(texte: str) -> tuple[str, str]:
    """Le texte d'un titre et son ancre : l'ancre explicite `{#…}` en fin de ligne, sinon celle du texte."""
    m = _ANCRE_EXPLICITE.search(texte)
    if m:
        return texte[:m.start()].strip(), m.group(1)
    return texte.strip(), ancre(texte)


def ancre(texte: str) -> str:
    """Ancre d'un titre : sans accents ni balises, minuscules, mots joints par `-`."""
    texte = re.sub(r"<[^>]+>|[`*]", "", texte)
    texte = "".join(c for c in unicodedata.normalize("NFKD", texte) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", texte.lower()).strip("-")


def cible_lien(href: str, suffixe: str = "") -> str:
    """`03-projets-et-pages.md#importer` → `03-projets-et-pages#importer` ; `index.md` → `./` ; le reste tel quel."""
    m = re.fullmatch(r"([\w-]+)\.md(#[\w-]*)?", href)
    if not m:
        return href
    return ("./" if m.group(1) == "index" else m.group(1)) + suffixe + (m.group(2) or "")


def _en_ligne(texte: str, suffixe: str = "") -> str:
    """Éléments en ligne : code, `<kbd>`, images, liens, adresses `<http…>`, gras. Tout autre HTML est échappé."""
    morceaux = re.split(r"(`[^`]*`)", texte)
    sortie = []
    for i, m in enumerate(morceaux):
        if i % 2:
            sortie.append(f"<code>{html.escape(m[1:-1], quote=False)}</code>")
            continue
        s = html.escape(m, quote=False)
        s = re.sub(r"&lt;kbd&gt;(.+?)&lt;/kbd&gt;", r"<kbd>\1</kbd>", s)
        s = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)",
                   lambda x: f'<img src="{html.escape(x.group(2))}" alt="{x.group(1)}" loading="lazy">', s)
        s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)",
                   lambda x: f'<a href="{html.escape(cible_lien(x.group(2), suffixe))}">{x.group(1)}</a>', s)
        s = re.sub(r"&lt;(https?://[^\s&]+)&gt;", r'<a href="\1">\1</a>', s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        sortie.append(s)
    return "".join(sortie)


_LISTE = re.compile(r"^( *)([-*]|\d+\.) +(.*)$")
_SEPARATEUR = re.compile(r"^\|?(\s*:?-+:?\s*\|)+\s*:?-*:?\s*\|?$")


def _indentation(ligne: str) -> int:
    return len(ligne) - len(ligne.lstrip(" "))


def _debut_de_bloc(lignes: list[str], i: int) -> bool:
    l = lignes[i]
    return (l.startswith(("```", "#", "> ")) or bool(_LISTE.match(l))
            or (l.startswith("|") and i + 1 < len(lignes) and bool(_SEPARATEUR.match(lignes[i + 1].strip()))))


def _cellules(ligne: str) -> list[str]:
    return [c.strip() for c in ligne.strip().strip("|").split("|")]


@dataclass
class Rendu:
    html: str
    titres: list[tuple[int, str, str]] = field(default_factory=list)
    """(niveau, texte, ancre) des titres, dans l'ordre."""


def rendre_markdown(texte: str, suffixe: str = "") -> Rendu:
    """Le Markdown du guide en HTML (voir le module) ; `suffixe` s'ajoute aux liens entre chapitres (`?langue=de`)."""
    titres: list[tuple[int, str, str]] = []
    corps = _blocs(texte.replace("\t", "    ").split("\n"), titres, suffixe)
    return Rendu(corps, titres)


def _blocs(lignes: list[str], titres: list, suffixe: str) -> str:
    sortie: list[str] = []
    i, n = 0, len(lignes)
    while i < n:
        l = lignes[i]
        if not l.strip():
            i += 1
        elif l.lstrip().startswith("```"):
            j = i + 1
            while j < n and not lignes[j].lstrip().startswith("```"):
                j += 1
            retrait = _indentation(l)
            code = "\n".join(x[retrait:] if x[:retrait].strip() == "" else x for x in lignes[i + 1:j])
            sortie.append(f"<pre><code>{html.escape(code, quote=False)}</code></pre>")
            i = j + 1
        elif m := re.match(r"^(#{1,4}) +(.*)$", l):
            niveau = len(m.group(1))
            contenu, a = titre_et_ancre(m.group(2))
            titres.append((niveau, re.sub(r"[`*]", "", contenu), a))
            sortie.append(f'<h{niveau} id="{a}">{_en_ligne(contenu, suffixe)}</h{niveau}>')
            i += 1
        elif l.startswith("|") and i + 1 < n and _SEPARATEUR.match(lignes[i + 1].strip()):
            entete = "".join(f"<th>{_en_ligne(c, suffixe)}</th>" for c in _cellules(l))
            j, rangs = i + 2, []
            while j < n and lignes[j].startswith("|"):
                rangs.append("<tr>" + "".join(f"<td>{_en_ligne(c, suffixe)}</td>" for c in _cellules(lignes[j])) + "</tr>")
                j += 1
            sortie.append(f'<div class="tableau"><table><thead><tr>{entete}</tr></thead><tbody>{"".join(rangs)}</tbody></table></div>')
            i = j
        elif l.startswith(">"):
            j = i
            while j < n and lignes[j].startswith(">"):
                j += 1
            interieur = [x[2:] if x.startswith("> ") else x[1:] for x in lignes[i:j]]
            sortie.append(f'<aside class="note">{_blocs(interieur, titres, suffixe)}</aside>')
            i = j
        elif _LISTE.match(l):
            html_liste, i = _liste(lignes, i, titres, suffixe)
            sortie.append(html_liste)
        else:
            j = i + 1
            while j < n and lignes[j].strip() and not _debut_de_bloc(lignes, j):
                j += 1
            contenu = " ".join(x.strip() for x in lignes[i:j])
            if re.fullmatch(r"!\[[^\]]*\]\([^)\s]+\)", contenu):
                legende = re.match(r"!\[([^\]]*)\]", contenu).group(1)
                sortie.append(f"<figure>{_en_ligne(contenu, suffixe)}<figcaption>{_en_ligne(legende, suffixe)}</figcaption></figure>")
            else:
                sortie.append(f"<p>{_en_ligne(contenu, suffixe)}</p>")
            i = j
    return "\n".join(sortie)


def _liste(lignes: list[str], i: int, titres: list, suffixe: str) -> tuple[str, int]:
    """Une liste (et ses sous-listes) depuis la ligne `i` ; rend le HTML et la ligne qui suit la liste."""
    premier = _LISTE.match(lignes[i])
    retrait, ordonnee = len(premier.group(1)), premier.group(2)[0].isdigit()
    elements: list[str] = []
    n = len(lignes)
    while i < n:
        m = _LISTE.match(lignes[i])
        if not m or len(m.group(1)) != retrait or m.group(2)[0].isdigit() != ordonnee:
            break
        decalage = retrait + len(m.group(2)) + 1
        contenu, j = [m.group(3)], i + 1
        while j < n:
            x = lignes[j]
            if not x.strip():
                suite = next((k for k in range(j, n) if lignes[k].strip()), None)
                if suite is None or _indentation(lignes[suite]) <= retrait:
                    break
                contenu.append("")
            elif _indentation(x) <= retrait:
                break
            else:
                contenu.append(x[min(decalage, _indentation(x)):])
            j += 1
        rendu = _blocs(contenu, titres, suffixe)
        if rendu.startswith("<p>") and rendu.count("<p>") == 1:  # élément simple : sans paragraphe
            rendu = rendu[3:].replace("</p>", "", 1)
        elements.append(f"<li>{rendu}</li>")
        i = j
        while i < n and not lignes[i].strip():  # lignes vides entre deux éléments
            k = i
            while k < n and not lignes[k].strip():
                k += 1
            if k < n and (m2 := _LISTE.match(lignes[k])) and len(m2.group(1)) == retrait:
                i = k
            break
    balise = "ol" if ordonnee else "ul"
    debut = premier.group(2)[:-1] if ordonnee and premier.group(2) != "1." else None
    attribut = f' start="{debut}"' if debut else ""
    return f"<{balise}{attribut}>{''.join(elements)}</{balise}>", i


# --- chapitres ---------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Chapitre:
    slug: str
    titre: str
    chemin: Path
    langue: str = "fr"
    """Langue du texte servi (`fr` quand le chapitre n'est pas traduit dans la langue demandée)."""

    def texte(self) -> str:
        return self.chemin.read_text(encoding="utf-8")


def chapitres(dossier: Path | None = None, langue: str = "fr") -> list[Chapitre]:
    """Le sommaire (`index`) puis les chapitres dans l'ordre de leur nom (ceux du français) ; chacun dans `langue`
    s'il y est traduit (`dossier/langue/`), sinon en français. Titre : le premier `# ` du fichier."""
    dossier = dossier or dossier_guide()
    fichiers = sorted(dossier.glob("*.md"), key=lambda p: (p.stem != "index", p.stem))
    liste = []
    for f in fichiers:
        traduit = dossier / langue / f.name if langue in LANGUES_TRADUITES else None
        if traduit is not None and traduit.is_file():
            f, langue_texte = traduit, langue
        else:
            langue_texte = "fr"
        texte = f.read_text(encoding="utf-8")
        m = re.search(r"^# +(.+)$", texte, re.M)
        liste.append(Chapitre(f.stem, titre_et_ancre(m.group(1))[0] if m else f.stem, f, langue_texte))
    return liste


def _texte_brut(markdown: str) -> str:
    s = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", markdown)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"^\s*\|?[\s:|-]*-[\s:|-]*$", " ", s, flags=re.M)  # séparateur d'en-tête d'un tableau
    s = re.sub(r"</?kbd>|[*`|>#]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _sans_accents(texte: str) -> str:
    """Minuscules sans accents, caractère pour caractère (mêmes positions que le texte d'origine)."""
    sortie = []
    for c in texte:
        d = "".join(x for x in unicodedata.normalize("NFKD", c) if not unicodedata.combining(x)).lower()
        sortie.append(d if len(d) == 1 else c.lower() if len(c.lower()) == 1 else c)
    return "".join(sortie)


@dataclass(frozen=True)
class Resultat:
    chapitre: Chapitre
    section: str
    ancre: str
    extrait: str
    """HTML : le passage, mots trouvés en `<mark>`."""


def chercher(q: str, liste: list[Chapitre] | None = None) -> list[Resultat]:
    """Sections (titre `##` ou `###` et son texte) qui contiennent tous les mots de `q`, accents et casse ignorés."""
    mots = [m for m in _sans_accents(q).split() if len(m) > 1]
    if not mots:
        return []
    resultats = []
    for ch in liste if liste is not None else chapitres():
        sections, titre, a, courant = [], ch.titre, "", []
        for ligne in ch.texte().split("\n"):
            if m := re.match(r"^(#{1,3}) +(.*)$", ligne):
                sections.append((titre, a, courant))
                texte_titre, a = titre_et_ancre(m.group(2))
                titre, a, courant = re.sub(r"[`*]", "", texte_titre), a if len(m.group(1)) > 1 else "", []
            else:
                courant.append(ligne)
        sections.append((titre, a, courant))
        for titre, a, corps in sections:
            brut = _texte_brut("\n".join(corps))
            norme = _sans_accents(titre + " " + brut)
            if not all(m in norme for m in mots):
                continue
            plat = _sans_accents(brut)
            pos = min((p for p in (plat.find(m) for m in mots) if p >= 0), default=0)
            debut = max(0, pos - 60)
            debut = brut.rfind(" ", 0, debut) + 1 if debut else 0
            fin = min(len(brut), pos + 180)
            extrait = brut[debut:fin]
            sortie, k, ext_plat = [], 0, plat[debut:fin]
            motif = re.compile("|".join(re.escape(m) for m in sorted(mots, key=len, reverse=True)))
            for x in motif.finditer(ext_plat):
                sortie.append(html.escape(extrait[k:x.start()]) + f"<mark>{html.escape(extrait[x.start():x.end()])}</mark>")
                k = x.end()
            sortie.append(html.escape(extrait[k:]))
            resultats.append(Resultat(ch, titre, a, ("… " if debut else "") + "".join(sortie) + (" …" if fin < len(brut) else "")))
    return resultats


# --- pages HTML ----------------------------------------------------------------------------------------------------


def _t(cle: str, **parametres) -> str:
    return html.escape(msg(cle, **parametres).texte(), quote=False)


def _page(titre: str, contenu: str, liste: list[Chapitre], courant: str | None, titres: list, suffixe: str,
          q: str = "", langue_texte: str | None = None) -> str:
    langue = LANGUE.get()
    sommaire = []
    for ch in liste:
        actuel = ch.slug == courant
        lien = ("./" if ch.slug == "index" else ch.slug) + suffixe
        courante = ' aria-current="page"' if actuel else ""
        sommaire.append(f'<li><a href="{html.escape(lien)}"{courante}>'
                        f'{html.escape(_t("guide.sommaire") if ch.slug == "index" else ch.titre)}</a>')
        if actuel and [x for x in titres if x[0] == 2]:
            sous = "".join(f'<li><a href="#{a}">{html.escape(t)}</a></li>' for n, t, a in titres if n == 2)
            sommaire.append(f'<ul aria-label="{_t("guide.sur_cette_page")}">{sous}</ul>')
        sommaire.append("</li>")
    langue_texte = langue_texte or langue
    bandeau = (f'<p class="guide-langue" lang="{langue}">{_t("guide.pas_traduit")}</p>'
               if langue_texte != langue else "")
    champ_langue = f'<input type="hidden" name="langue" value="{html.escape(langue)}">' if suffixe else ""
    return f"""<!doctype html>
<html lang="{langue}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titre, quote=False)} — {_t("guide.titre")}</title>
<meta name="color-scheme" content="light dark">
<link rel="icon" href="/editeur/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/editeur/editeur.css">
<link rel="stylesheet" href="/editeur/guide.css">
<script src="/editeur/theme.js"></script>
</head>
<body class="guide">
<header class="guide-tete">
  <a class="logo" href="/editeur/" title="{_t("guide.editeur")}" aria-label="{_t("guide.editeur")}">tb</a>
  <a class="guide-nom" href="./{suffixe}">{_t("guide.titre")}</a>
  <form class="guide-recherche" action="recherche" role="search">
    <input type="search" name="q" value="{html.escape(q)}" placeholder="{_t("guide.rechercher")}" aria-label="{_t("guide.rechercher")}">{champ_langue}
  </form>
</header>
<div class="guide-corps">
  <nav class="guide-sommaire" aria-label="{_t("guide.sommaire")}"><ol>{"".join(sommaire)}</ol></nav>
  <main class="guide-texte" lang="{langue_texte}">
{bandeau}{contenu}
  </main>
</div>
</body>
</html>
"""


def _precedent_suivant(liste: list[Chapitre], i: int, suffixe: str) -> str:
    liens = []
    if i > 0:
        p = liste[i - 1]
        liens.append(f'<a class="precedent" href="{"./" if p.slug == "index" else p.slug}{suffixe}" rel="prev">'
                     f'<span>{_t("guide.precedent")}</span>{html.escape(p.titre)}</a>')
    if i + 1 < len(liste):
        s = liste[i + 1]
        liens.append(f'<a class="suivant" href="{s.slug}{suffixe}" rel="next"><span>{_t("guide.suivant")}</span>{html.escape(s.titre)}</a>')
    return f'<nav class="guide-suite" aria-label="{_t("guide.sommaire")}">{"".join(liens)}</nav>' if liens else ""


def page_chapitre(slug: str, suffixe: str = "") -> str | None:
    liste = chapitres(langue=LANGUE.get())
    i = next((k for k, c in enumerate(liste) if c.slug == slug), None)
    if i is None:
        return None
    rendu = rendre_markdown(liste[i].texte(), suffixe)
    return _page(liste[i].titre, rendu.html + _precedent_suivant(liste, i, suffixe), liste, slug, rendu.titres, suffixe,
                 langue_texte=liste[i].langue)


def page_recherche(q: str, suffixe: str = "") -> str:
    liste = chapitres(langue=LANGUE.get())
    resultats = chercher(q, liste)
    if not q.strip():
        entete = f"<h1>{_t('guide.recherche_titre')}</h1>"
    elif resultats:
        entete = f"<h1>{_t('guide.resultats', n=len(resultats), q=q)}</h1>"
    else:
        entete = f"<h1>{_t('guide.aucun_resultat', q=q)}</h1>"
    lignes = "".join(
        f'<li><a href="{r.chapitre.slug if r.chapitre.slug != "index" else "./"}{suffixe}{"#" + r.ancre if r.ancre else ""}">'
        f'{html.escape(r.chapitre.titre)}{" › " + html.escape(r.section) if r.section != r.chapitre.titre else ""}</a>'
        f"<p>{r.extrait}</p></li>" for r in resultats)
    return _page(_t("guide.recherche_titre"), f'{entete}<ol class="guide-resultats">{lignes}</ol>', liste, None, [],
                 suffixe, q)


def installer(app: FastAPI) -> None:
    """Routes du guide (sous la garde de l'API, comme le reste : session requise en mode mot de passe)."""

    def suffixe(request: Request) -> str:
        langue = request.query_params.get("langue")
        return f"?langue={langue}" if langue in ("fr", "de", "en") else ""

    @app.get("/guide", include_in_schema=False)
    def guide_racine(request: Request) -> RedirectResponse:
        return RedirectResponse("/guide/" + suffixe(request))

    @app.get("/guide/", include_in_schema=False)
    def guide_sommaire(request: Request) -> HTMLResponse:
        return HTMLResponse(page_chapitre("index", suffixe(request)))

    @app.get("/guide/recherche", include_in_schema=False)
    def guide_recherche(request: Request, q: str = "") -> HTMLResponse:
        return HTMLResponse(page_recherche(q[:200], suffixe(request)))

    @app.get("/guide/images/{fichier}", include_in_schema=False)
    def guide_image(fichier: str) -> Response:
        chemin = dossier_guide() / "images" / fichier
        if not re.fullmatch(r"[\w.-]+\.(jpg|png|svg)", fichier) or not chemin.is_file():
            return HTMLResponse(_t("guide.introuvable", chapitre=fichier), status_code=404)
        return FileResponse(chemin, headers={"Cache-Control": "public, max-age=3600"})

    @app.get("/guide/{chapitre}", include_in_schema=False)
    def guide_chapitre(chapitre: str, request: Request) -> HTMLResponse:
        page = page_chapitre(chapitre, suffixe(request)) if re.fullmatch(r"[\w-]+", chapitre) else None
        if page is None:
            liste = chapitres(langue=LANGUE.get())
            contenu = f"<h1>{_t('guide.introuvable', chapitre=chapitre)}</h1>"
            return HTMLResponse(_page(chapitre, contenu, liste, None, [], suffixe(request)), status_code=404)
        return HTMLResponse(page)
