"""SVG de bibliothèque sans danger : liste blanche des balises et attributs, re-sérialisation depuis l'arbre.

La géométrie d'un symbole, son image des contacts, ses dessins de variante et le logo d'un formulaire sont du SVG
écrit par l'auteur d'une bibliothèque ou importé (QElectroTech) ; l'éditeur insère la page rendue par `innerHTML`,
donc en analyse HTML, où une instruction de traitement `<?x ><img onerror=…>?>` ou un commentaire ne se lisent pas
comme en XML. Le rendu ne recopie donc jamais le texte source : il relit l'arbre et ne réécrit que ce que la liste
blanche admet, textes et valeurs échappés. Un symbole déjà en base, entré avant les contrôles, ne peut rien injecter.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from html import escape

SVG_NS = "{http://www.w3.org/2000/svg}"
_XLINK_NS = "{http://www.w3.org/1999/xlink}"
_XML_NS = "{http://www.w3.org/XML/1998/namespace}"

BALISES = frozenset({
    "svg", "g", "path", "line", "polyline", "polygon", "rect", "circle", "ellipse", "text", "tspan",
    "title", "desc", "defs", "use", "symbol",
})
"""Balises admises (les autres sont refusées au contrôle et omises au rendu, avec leur contenu)."""

ATTRIBUTS = frozenset({
    "id", "class", "style", "viewBox", "preserveAspectRatio", "transform",
    "x", "y", "x1", "y1", "x2", "y2", "cx", "cy", "r", "rx", "ry", "width", "height", "d", "points", "pathLength",
    "fill", "fill-opacity", "fill-rule", "stroke", "stroke-width", "stroke-dasharray", "stroke-dashoffset",
    "stroke-linecap", "stroke-linejoin", "stroke-miterlimit", "stroke-opacity", "opacity", "color",
    "clip-rule", "vector-effect", "shape-rendering", "visibility", "display",
    "font-family", "font-size", "font-weight", "font-style", "font-variant", "text-anchor", "dominant-baseline",
    "alignment-baseline", "baseline-shift", "letter-spacing", "word-spacing", "text-decoration", "writing-mode",
    "dx", "dy", "rotate", "textLength", "lengthAdjust", "href", "xml:space",
})
"""Attributs admis au rendu ; les autres sont omis."""

PROFONDEUR_MAX = 64
"""Imbrication au-delà de laquelle le reste d'un dessin est omis (le rendu ne descend pas sans fin)."""

_BLANCS = re.compile(r"[\s\x00-\x1f]+")
_URL = re.compile(r"url\(")
_URL_LOCALE = re.compile(r"url\(['\"]?#")
_REFERENCE_LOCALE = re.compile(r"#[A-Za-z_][\w.:-]*")
DTD = re.compile(r"<!\s*(doctype|entity)", re.IGNORECASE)
INSTRUCTION = re.compile(r"<\?(?!xml[\s?])", re.IGNORECASE)
"""Instruction de traitement `<?…?>` (la déclaration `<?xml …?>` exceptée)."""


def nom_attribut(attr: str) -> str | None:
    """Nom d'un attribut tel qu'écrit au rendu (`xlink:href` → `href`, `xml:space`), ou `None` (autre espace)."""
    if not attr.startswith("{"):
        return attr
    if attr.startswith(_XLINK_NS):
        return attr.removeprefix(_XLINK_NS)
    if attr.startswith(_XML_NS):
        return "xml:" + attr.removeprefix(_XML_NS)
    return None


def probleme_valeur(nom: str, valeur: str) -> str | None:
    """Danger d'une valeur d'attribut, quelle qu'en soit la casse ou les blancs : `"evenement"`, `"reference"`
    (lien qui ne vise pas un élément du dessin), `"ressource"` (`url(` externe, `javascript:`, `expression(`,
    `@import`, échappement CSS), ou `None`."""
    if nom.lower().startswith("on"):
        return "evenement"
    v = _BLANCS.sub("", valeur).lower()
    if nom.lower().rsplit(":", 1)[-1] == "href":
        return None if _REFERENCE_LOCALE.fullmatch(valeur.strip()) else "reference"
    if "\\" in v or "javascript:" in v or "expression(" in v or "@import" in v:
        return "ressource"
    if len(_URL.findall(v)) != len(_URL_LOCALE.findall(v)):
        return "ressource"
    return None


def _ecrire(el: ET.Element, out: list[str], profondeur: int) -> None:
    balise = el.tag.removeprefix(SVG_NS) if isinstance(el.tag, str) else None
    if balise in BALISES and profondeur <= PROFONDEUR_MAX:
        attrs = []
        for attr, valeur in el.attrib.items():
            nom = nom_attribut(attr)
            if nom in ATTRIBUTS and probleme_valeur(nom, valeur) is None:
                attrs.append(f' {nom}="{escape(valeur)}"')
        out.append(f"<{balise}{''.join(attrs)}")
        if el.text or len(el):
            out.append(">")
            if el.text:
                out.append(escape(el.text, quote=False))
            for enfant in el:
                _ecrire(enfant, out, profondeur + 1)
            out.append(f"</{balise}>")
        else:
            out.append("/>")
    if el.tail:
        out.append(escape(el.tail, quote=False))


@lru_cache(maxsize=4096)
def contenu_sur(source: str) -> str:
    """Contenu (enfants de la racine `<svg>`) d'un SVG de bibliothèque, réécrit depuis l'arbre analysé en ne gardant
    que les balises et attributs admis ; `""` si le SVG est mal formé, n'a pas `<svg>` pour racine ou porte une DTD.
    Instructions de traitement, commentaires et sections CDATA ne passent jamais tels quels (les deux premiers sont
    omis, le texte d'une CDATA est échappé)."""
    if not source or DTD.search(source):
        return ""
    try:
        racine = ET.fromstring(source)
    except ET.ParseError:
        return ""
    if not isinstance(racine.tag, str) or racine.tag.removeprefix(SVG_NS) != "svg":
        return ""
    out: list[str] = []
    if racine.text:
        out.append(escape(racine.text, quote=False))
    for enfant in racine:
        _ecrire(enfant, out, 1)
    return "".join(out)
