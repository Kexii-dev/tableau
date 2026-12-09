"""Mode de couleur d'une sortie (« Ausgabe : Farbig, Schwarz-Weiss, Graustufen » de l'export PDF d'EPLAN).

- `couleur` (défaut) : les couleurs du dessin, telles quelles ;
- `noir_blanc` : tous les éléments en noir sur blanc ; une couleur presque blanche (fond, fond de tableau) devient
  blanche, toute autre noire ; une couleur translucide (surlignage, zone) disparaît ;
- `gris` : chaque couleur devient le gris de même luminance (Rec. 709), transparence gardée.

Comme EPLAN, les **images** (`<image>`, photos et logos en pixels) gardent leurs couleurs. La conversion porte sur le SVG
rendu (`tableau.schemas.rendu`), avant sa conversion en PDF : attributs `fill`, `stroke`, `stop-color`, `flood-color`,
`color` et les mêmes propriétés dans les styles. `none`, `transparent`, `currentColor` et les motifs (`url(#…)`) ne
changent pas.
"""

from __future__ import annotations

import re

from tableau.constats import msg
from tableau.db.depot import ErreurDepot

MODES_COULEUR = ("couleur", "noir_blanc", "gris")
"""Modes de couleur de la sortie, dans l'ordre d'EPLAN (Farbig, Schwarz-Weiss, Graustufen)."""

SEUIL_BLANC = 0.9
"""Luminance (0 à 1) à partir de laquelle une couleur compte comme blanche en noir et blanc."""

_NOMMEES = {"black": (0, 0, 0), "white": (255, 255, 255), "red": (255, 0, 0), "green": (0, 128, 0),
            "blue": (0, 0, 255), "yellow": (255, 255, 0), "gray": (128, 128, 128), "grey": (128, 128, 128),
            "orange": (255, 165, 0), "purple": (128, 0, 128), "brown": (165, 42, 42), "silver": (192, 192, 192),
            "navy": (0, 0, 128), "maroon": (128, 0, 0), "olive": (128, 128, 0), "teal": (0, 128, 128),
            "lime": (0, 255, 0), "aqua": (0, 255, 255), "cyan": (0, 255, 255), "fuchsia": (255, 0, 255),
            "magenta": (255, 0, 255), "pink": (255, 192, 203), "violet": (238, 130, 238)}
_COULEUR = re.compile(
    r"""(?P<avant>(?<![\w-])(?:fill|stroke|stop-color|flood-color|color)\s*(?:=\s*["']\s*|:\s*))"""
    r"""(?P<valeur>\#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|[a-zA-Z]+\b(?!\s*\())""")


def verifier_mode(mode: str | None) -> str:
    """Mode de couleur valide (défaut `couleur`) ; sinon `ErreurDepot`."""
    mode = mode or "couleur"
    if mode not in MODES_COULEUR:
        raise ErreurDepot(msg("refus.sortie.couleur", mode=mode, liste=", ".join(MODES_COULEUR)))
    return mode


def _lire(valeur: str) -> tuple[int, int, int, float] | None:
    v = valeur.strip()
    if v.startswith("#"):
        h = v[1:]
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        if len(h) not in (6, 8):
            return None
        a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a
    m = re.fullmatch(r"rgba?\(([^)]*)\)", v, re.IGNORECASE)
    if m:
        parts = [p.strip() for p in re.split(r"[,\s/]+", m.group(1).strip()) if p.strip()]
        if len(parts) < 3:
            return None
        try:
            rgb = [round(float(p[:-1]) * 2.55) if p.endswith("%") else round(float(p)) for p in parts[:3]]
            a = float(parts[3][:-1]) / 100 if len(parts) > 3 and parts[3].endswith("%") else float(parts[3]) if len(parts) > 3 else 1.0
        except ValueError:
            return None
        return rgb[0], rgb[1], rgb[2], a
    rgb = _NOMMEES.get(v.lower())
    return (*rgb, 1.0) if rgb else None


def _luminance(r: int, g: int, b: int) -> float:
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255


def convertir_couleur(valeur: str, mode: str) -> str:
    """Une couleur SVG dans le mode demandé ; une valeur non reconnue (`none`, `currentColor`…) ne change pas."""
    if mode == "couleur":
        return valeur
    lue = _lire(valeur)
    if lue is None:
        return valeur
    r, g, b, a = lue
    lum = _luminance(r, g, b)
    if mode == "noir_blanc":
        if a < 0.5:
            return "none"
        return "#fff" if lum >= SEUIL_BLANC else "#000"
    gris = max(0, min(255, round(lum * 255)))
    return f"rgba({gris},{gris},{gris},{a:g})" if a < 1 else f"#{gris:02x}{gris:02x}{gris:02x}"


_BALISE = re.compile(r"<style\b[^>]*>.*?</style>|<[^>]+>", re.IGNORECASE | re.DOTALL)


def convertir_svg(svg: str, mode: str | None) -> str:
    """SVG rendu dans le mode de couleur demandé (`MODES_COULEUR`) : seules les balises et les feuilles de style
    changent, jamais le texte dessiné ; les images en pixels (`<image>`) gardent leurs couleurs."""
    mode = verifier_mode(mode)
    if mode == "couleur":
        return svg

    def remplacer(m: re.Match) -> str:
        return m.group("avant") + convertir_couleur(m.group("valeur"), mode)

    def balise(m: re.Match) -> str:
        b = m.group(0)
        return b if b[:6].lower() == "<image" else _COULEUR.sub(remplacer, b)

    return _BALISE.sub(balise, svg)
