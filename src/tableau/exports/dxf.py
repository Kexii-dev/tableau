"""Export DXF des pages, comme l'export DXF/DWG d'EPLAN : une page → un fichier DXF, en millimètres à
l'échelle de la page (papier 1:1), ou toutes les pages dans une archive zip.

**D'où vient la géométrie.** Le fichier est tiré du **rendu SVG de la page** (`tableau.schemas.rendu`), pas
reconstruit depuis le modèle. Ce choix est voulu :

- ce qui fait un schéma lisible n'existe qu'au rendu : les liaisons naissent de l'autoconnecting
  (`SchemaCalcule.segments`), les repères, renvois, images des contacts, noms de potentiel, désignations
  de conducteur et champs du cartouche sont **calculés**, le contenu des pages de rapport et de garde est
  mis en page par le formulaire ; le refaire ici doublerait `rendu.py` et divergerait avec lui ;
- la géométrie des symboles, du logo et des formulaires est elle-même du SVG dans le profil ;
- le rendu est produit par le noyau, dans un vocabulaire fermé (`line`, `rect`, `circle`, `ellipse`,
  `polyline`, `polygon`, `path` M/L/H/V/A/C/Q/Z, `text`, groupes et transformations) : sa conversion est
  exacte, et l'export DXF montre toujours ce que montrent l'éditeur et le PDF.

Le modèle reste lu là où il apporte de la structure : chaque objet du rendu porte son `data-type`, qui
choisit le **calque**, et un symbole placé (`g.sym` d'un `data-type="placement"`) devient un **bloc**
(BLOCK) nommé par le code du symbole, inséré (INSERT) avec sa rotation et son miroir, comme les macros de
symbole d'EPLAN dans un DXF exporté.

Calques : `CADRE` (cadre et grille), `CARTOUCHE`, `SYMBOLES` (symboles, boîtes noires, points d'appareil),
`LIAISONS` (liaisons, symboles de liaison, ponts de bornes, interruptions, points de définition), `CABLES` (traits de
définition de câble, symboles et points de blindage), `TEXTES` (textes calculés des symboles, liaisons et câbles), `DESSIN` (dessin libre),
`IMPLANTATION` (vue de face), `RAPPORT`, `GARDE`, `REVISION` (nuages de révision). Les textes sont des
entités TEXT (hauteur des capitales : 0,7 × la taille SVG ; alignement gauche, centre ou droite sur la
ligne de base ; rotation reprise). L'épaisseur du trait devient le poids de ligne DXF le plus proche,
les traits interrompus les types de ligne `TIRETS`, `MIXTE` et `POINTILLE` (motifs en mm). Une forme
pleine et foncée (nœud de dérivation, bobine) reçoit une hachure pleine.

Une page d'implantation peut aussi s'exporter **en mm réels** (`reel=True`) : tout le dessin est multiplié
par l'échelle de la page, l'origine au coin haut gauche de la zone de dessin (celle des coordonnées
d'implantation), y vers le haut.

**DWG** : c'est un format fermé, sans spécification publique ni bibliothèque libre d'écriture ; tableau
n'en écrit pas. Un DXF R2000 s'ouvre dans tous les logiciels de CAO ; pour un DWG, convertir le DXF avec
un outil externe, par exemple ODA File Converter (gratuit, non libre, non fourni :
`ODAFileConverter entree sortie ACAD2018 DWG 0 1 "*.dxf"`).

Bibliothèque : `ezdxf` (MIT, extra `dxf`).
"""

from __future__ import annotations

import io
import math
import re
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Iterable
from typing import Any

from sqlalchemy.orm import Session

from tableau.db.depot import ErreurDepot
from tableau.db.projets import Projet, dans_structure
from tableau.db.schemas import Page

VERSION_DXF = "R2000"

CALQUES = {
    "CADRE": 7, "CARTOUCHE": 7, "SYMBOLES": 7, "LIAISONS": 7, "CABLES": 7, "TEXTES": 7, "DESSIN": 7,
    "IMPLANTATION": 7, "TOPOLOGIE": 7, "RAPPORT": 7, "GARDE": 7, "REVISION": 1,
}
"""Calques du fichier et leur couleur (index AutoCAD : 7 noir sur fond clair, blanc sur fond sombre ; 1 rouge)."""

TYPES_LIGNE = {
    "TIRETS": ("Tirets __ __ __", [6.0, 4.0, -2.0]),
    "MIXTE": ("Mixte __ . __ .", [10.0, 6.0, -1.5, 1.0, -1.5]),
    "POINTILLE": ("Pointillé . . .", [2.0, 0.8, -1.2]),
}
"""Types de ligne en mm, ceux du dessin libre (`tableau.db.schemas.TIRETS`)."""

HAUTEUR_CAPITALES = 0.7
"""Hauteur d'un texte DXF (hauteur des capitales) en part de la taille SVG (corps du texte)."""

_CALQUE_TYPE = {
    "placement": "SYMBOLES", "boite_noire": "SYMBOLES", "point_appareil": "SYMBOLES",
    "liaison": "LIAISONS", "ligne_liaison": "LIAISONS", "pont": "LIAISONS", "definition": "LIAISONS", "definition_liaison": "LIAISONS", "interruption": "LIAISONS",
    "definition_cable": "CABLES", "blindage": "CABLES", "objet": "DESSIN", "nuage": "REVISION", "rapport": "RAPPORT", "garde": "GARDE",
    "objet_implantation": "IMPLANTATION", "accessoire_implantation": "IMPLANTATION", "implantation": "IMPLANTATION",
    "objet_topologie": "TOPOLOGIE",
}
_CALQUE_CLASSE = {"impl": "IMPLANTATION", "topo": "TOPOLOGIE", "rapport": "RAPPORT", "garde": "GARDE", "nuage": "REVISION",
                  "cart": "CARTOUCHE", "fil": "LIAISONS", "noeud": "LIAISONS", "cible-noeud": "LIAISONS",
                  "nom-barre-phase": "LIAISONS"}
_CALQUES_TEXTES = ("SYMBOLES", "LIAISONS", "CABLES")
"""Calques dont les textes (calculés) vont sur `TEXTES`."""

_INVISIBLES = ("none", "transparent")
_HERITES = ("fill", "stroke", "stroke-width", "stroke-dasharray", "font-size", "text-anchor")
_NOMBRE = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def _outil():
    try:
        import ezdxf
    except ImportError as exc:  # pragma: no cover - dépend de l'installation
        raise ErreurDepot("export DXF : installer l'extra `dxf` (ezdxf)") from exc
    return ezdxf


# --- feuille de style du rendu ------------------------------------------------------------------


def _regles_css(css: str) -> list[tuple[list[str], dict[str, str]]]:
    regles = []
    for selecteur, corps in re.findall(r"([^{}]+)\{([^}]*)\}", css):
        decl: dict[str, str] = {}
        for morceau in corps.split(";"):
            if ":" not in morceau:
                continue
            k, v = (x.strip() for x in morceau.split(":", 1))
            if k == "font":  # `font:3px sans-serif` : seule la taille compte
                m = re.search(r"([\d.]+)px", v)
                if m:
                    decl["font-size"] = m.group(1)
            else:
                decl[k] = v
        for s in selecteur.split(","):
            regles.append((s.split(), decl))
    return regles


def _correspond(jeton: str, tag: str, classes: set[str]) -> bool:
    nom, *cls = jeton.split(".")
    return (not nom or nom == tag) and all(c in classes for c in cls)


# --- matrices affines (convention SVG : a b c d e f) --------------------------------------------

Matrice = tuple[float, float, float, float, float, float]
IDENTITE: Matrice = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def _mult(m: Matrice, n: Matrice) -> Matrice:
    a, b, c, d, e, f = m
    a2, b2, c2, d2, e2, f2 = n
    return (a * a2 + c * b2, b * a2 + d * b2, a * c2 + c * d2, b * c2 + d * d2, a * e2 + c * f2 + e, b * e2 + d * f2 + f)


def _appliquer(m: Matrice, x: float, y: float) -> tuple[float, float]:
    a, b, c, d, e, f = m
    return (round(a * x + c * y + e, 6), round(b * x + d * y + f, 6))


def _echelle(m: Matrice) -> float:
    return math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) or 1.0


def _similitude(m: Matrice) -> bool:
    """Rotation, miroir et échelle uniforme : un cercle reste un cercle."""
    a, b, c, d = m[:4]
    return abs(math.hypot(a, b) - math.hypot(c, d)) < 1e-9 and abs(a * c + b * d) < 1e-9


def _transformation(texte: str | None) -> Matrice:
    m = IDENTITE
    for nom, args in re.findall(r"(\w+)\s*\(([^)]*)\)", texte or ""):
        v = [float(x) for x in _NOMBRE.findall(args)]
        if nom == "translate":
            n = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif nom == "scale":
            n = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif nom == "rotate":
            r = math.radians(v[0])
            co, si = math.cos(r), math.sin(r)
            n = (co, si, -si, co, 0, 0)
            if len(v) == 3:
                n = _mult(_mult((1, 0, 0, 1, v[1], v[2]), n), (1, 0, 0, 1, -v[1], -v[2]))
        elif nom == "matrix" and len(v) == 6:
            n = tuple(v)  # type: ignore[assignment]
        else:
            continue
        m = _mult(m, n)  # type: ignore[arg-type]
    return m


# --- chemins SVG --------------------------------------------------------------------------------


def _arc_svg(x1, y1, rx, ry, phi, grand, sens, x2, y2):
    """Arc elliptique SVG (paramètres d'extrémités) → (cx, cy, rx, ry, θ1, Δθ), selon l'annexe F.6 de SVG."""
    if rx == 0 or ry == 0 or (x1, y1) == (x2, y2):
        return None
    rx, ry = abs(rx), abs(ry)
    co, si = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    xp, yp = co * dx + si * dy, -si * dx + co * dy
    lam = (xp / rx) ** 2 + (yp / ry) ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * yp * yp - ry * ry * xp * xp
    den = rx * rx * yp * yp + ry * ry * xp * xp
    k = math.sqrt(max(0.0, num / den)) if den else 0.0
    if grand == sens:
        k = -k
    cxp, cyp = k * rx * yp / ry, -k * ry * xp / rx
    cx, cy = co * cxp - si * cyp + (x1 + x2) / 2, si * cxp + co * cyp + (y1 + y2) / 2

    def angle(ux, uy, vx, vy):
        return math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)

    t1 = angle(1, 0, (xp - cxp) / rx, (yp - cyp) / ry)
    dt = angle((xp - cxp) / rx, (yp - cyp) / ry, (-xp - cxp) / rx, (-yp - cyp) / ry)
    if not sens and dt > 0:
        dt -= 2 * math.pi
    elif sens and dt < 0:
        dt += 2 * math.pi
    return cx, cy, rx, ry, phi, t1, dt


def _chemin(d: str) -> list[list[tuple]]:
    """Sous-chemins d'un attribut `d` : listes de sommets `(x, y, arc)` où `arc` décrit l'arc qui mène au
    sommet (`None` pour un segment droit), plus un drapeau final `("Z",)` si le sous-chemin est fermé."""
    jetons = re.findall(r"[MmLlHhVvAaCcSsQqTtZz]|" + _NOMBRE.pattern, d)
    chemins: list[list[tuple]] = []
    courant: list[tuple] = []
    x = y = x0 = y0 = 0.0
    i = 0
    cmd = ""
    derniere_ctrl = None

    def nombres(n: int) -> list[float]:
        nonlocal i
        v = [float(t) for t in jetons[i:i + n]]
        i += n
        return v

    def courbe(points):
        """Bézier aplatie en 8 segments."""
        nonlocal x, y
        n = len(points)
        for k in range(1, 9):
            t = k / 8
            if n == 3:  # quadratique
                (ax, ay), (bx, by), (cx, cy) = points
                px = (1 - t) ** 2 * ax + 2 * (1 - t) * t * bx + t * t * cx
                py = (1 - t) ** 2 * ay + 2 * (1 - t) * t * by + t * t * cy
            else:
                (ax, ay), (bx, by), (cx, cy), (ex, ey) = points
                px = (1 - t) ** 3 * ax + 3 * (1 - t) ** 2 * t * bx + 3 * (1 - t) * t * t * cx + t ** 3 * ex
                py = (1 - t) ** 3 * ay + 3 * (1 - t) ** 2 * t * by + 3 * (1 - t) * t * t * cy + t ** 3 * ey
            courant.append((px, py, None))
        x, y = points[-1]

    while i < len(jetons):
        t = jetons[i]
        if t.isalpha():
            cmd = t
            i += 1
            if cmd in "Zz":
                if courant:
                    courant.append(("Z",))
                    chemins.append(courant)
                courant = []
                x, y = x0, y0
                continue
        elif not cmd:
            i += 1
            continue
        rel = cmd.islower()
        c = cmd.upper()
        bx, by = (x, y) if rel else (0.0, 0.0)
        if c == "M":
            px, py = nombres(2)
            if courant:
                chemins.append(courant)
            x, y = bx + px, by + py
            x0, y0 = x, y
            courant = [(x, y, None)]
            cmd = "l" if rel else "L"  # coordonnées suivantes : lignes
        elif c == "L":
            px, py = nombres(2)
            x, y = bx + px, by + py
            courant.append((x, y, None))
        elif c == "H":
            (px,) = nombres(1)
            x = (x if rel else 0) + px
            courant.append((x, y, None))
        elif c == "V":
            (py,) = nombres(1)
            y = (y if rel else 0) + py
            courant.append((x, y, None))
        elif c == "A":
            rx, ry, phi, grand, sens, px, py = nombres(7)
            nx, ny = bx + px, by + py
            arc = _arc_svg(x, y, rx, ry, phi, bool(grand), bool(sens), nx, ny)
            x, y = nx, ny
            courant.append((x, y, arc))
        elif c in ("C", "S"):
            if c == "C":
                c1x, c1y, c2x, c2y, px, py = nombres(6)
                c1 = (bx + c1x, by + c1y)
            else:
                c2x, c2y, px, py = nombres(4)
                c1 = (2 * x - derniere_ctrl[0], 2 * y - derniere_ctrl[1]) if derniere_ctrl else (x, y)
            c2 = (bx + c2x, by + c2y)
            courbe([(x, y), c1, c2, (bx + px, by + py)])
            derniere_ctrl = c2
            continue
        elif c in ("Q", "T"):
            if c == "Q":
                c1x, c1y, px, py = nombres(4)
                c1 = (bx + c1x, by + c1y)
            else:
                px, py = nombres(2)
                c1 = (2 * x - derniere_ctrl[0], 2 * y - derniere_ctrl[1]) if derniere_ctrl else (x, y)
            courbe([(x, y), c1, (bx + px, by + py)])
            derniere_ctrl = c1
            continue
        else:
            i += 1
        derniere_ctrl = None
    if courant:
        chemins.append(courant)
    return chemins


# --- conversion SVG → DXF -----------------------------------------------------------------------


class _Convertisseur:
    def __init__(self, doc, css: str, blocs: dict[str, str], y_cartouche: float, racine: Matrice):
        self.doc = doc
        self.regles = _regles_css(css)
        self.blocs = blocs  # id du symbole placé → nom de bloc souhaité
        self.y_cartouche = y_cartouche
        self.racine = racine
        self.contenus: dict[str, str] = {}  # contenu SVG d'un bloc → nom du bloc créé
        self.inserts = 0

    # style --------------------------------------------------------------------------------------

    def _style(self, el: ET.Element, herite: dict[str, str], ancetres: list[tuple[str, set[str]]]) -> dict[str, str]:
        tag = el.tag.rsplit("}", 1)[-1]
        classes = set((el.get("class") or "").split())
        style = {k: v for k, v in herite.items() if k in _HERITES}
        for k in _HERITES:
            if el.get(k) is not None:
                style[k] = el.get(k)
        for jetons, decl in self.regles:
            if not _correspond(jetons[-1], tag, classes):
                continue
            reste, k = jetons[:-1], len(ancetres) - 1
            for j in reversed(reste):
                while k >= 0 and not _correspond(j, *ancetres[k]):
                    k -= 1
                if k < 0:
                    break
                k -= 1
            else:
                style.update(decl)
        for morceau in (el.get("style") or "").split(";"):
            if ":" in morceau:
                k, v = (x.strip() for x in morceau.split(":", 1))
                style[k] = v
        return style

    @staticmethod
    def _visible(couleur: str | None) -> bool:
        return couleur is not None and couleur.strip().lower() not in _INVISIBLES

    @staticmethod
    def _fonce(couleur: str | None) -> bool:
        """Remplissage à hachurer : une couleur sombre (pas le fond blanc ni les gris clairs de l'implantation)."""
        c = (couleur or "#000").strip().lower()
        if c in _INVISIBLES:
            return False
        if c in ("black",):
            return True
        m = re.fullmatch(r"#([0-9a-f]{3}|[0-9a-f]{6})", c)
        if not m:
            return False
        h = m.group(1)
        if len(h) == 3:
            h = "".join(x * 2 for x in h)
        r, g, b = (int(h[k:k + 2], 16) for k in (0, 2, 4))
        return (0.299 * r + 0.587 * g + 0.114 * b) / 255 < 0.5

    def _attributs(self, style: dict[str, str], calque: str, m: Matrice) -> dict[str, Any]:
        from ezdxf.lldxf.const import VALID_DXF_LINEWEIGHTS

        attrs: dict[str, Any] = {"layer": calque}
        try:
            w = float(_NOMBRE.findall(style.get("stroke-width", "0.35"))[0]) * _echelle(m)
        except (IndexError, ValueError):
            w = 0.35
        centiemes = w * 100
        attrs["lineweight"] = min((v for v in VALID_DXF_LINEWEIGHTS if v > 0), key=lambda v: abs(v - centiemes))
        tirets = [float(v) for v in _NOMBRE.findall(style.get("stroke-dasharray", "") or "")]
        if tirets and style.get("stroke-dasharray") != "none":
            attrs["linetype"] = "MIXTE" if len(tirets) >= 4 else ("POINTILLE" if tirets[0] * _echelle(m) < 1.5 else "TIRETS")
        return attrs

    # parcours -----------------------------------------------------------------------------------

    def calque(self, el: ET.Element, parent: str, racine: bool) -> str | None:
        classes = set((el.get("class") or "").split())
        if "trame" in classes or "poignee" in classes or "zone" in classes or "port" in classes:
            return None
        t = el.get("data-type")
        if t in _CALQUE_TYPE:
            return _CALQUE_TYPE[t]
        for c in classes:
            if c in _CALQUE_CLASSE:
                return _CALQUE_CLASSE[c]
        return parent

    def parcourir(self, espace, el: ET.Element, m: Matrice, herite: dict[str, str], calque: str,
                  ancetres: list[tuple[str, set[str]]], racine: bool = False, bloc: bool = False) -> None:
        for enfant in el:
            tag = enfant.tag.rsplit("}", 1)[-1]
            if tag in ("style", "title", "desc", "defs", "metadata"):
                continue
            c = self.calque(enfant, calque, racine)
            if c is None:
                continue
            if racine and c == "CADRE" and tag in ("rect", "line") and self._dans_cartouche(enfant):
                c = "CARTOUCHE"
            style = self._style(enfant, herite, ancetres)
            mm = _mult(m, _transformation(enfant.get("transform")))
            classes = set((enfant.get("class") or "").split())
            if tag in ("g", "svg", "a"):
                if not bloc and tag == "g" and "sym" in classes and el.get("data-type") == "placement":
                    self.inserer(espace, enfant, mm, style, c, [*ancetres, (tag, classes)], el.get("data-id"))
                    continue
                self.parcourir(espace, enfant, mm, style, c, [*ancetres, (tag, classes)], bloc=bloc)
                continue
            if bloc:
                c = "0"  # dans un bloc : le calque de l'insertion
            elif tag == "text" and c in _CALQUES_TEXTES:
                c = "TEXTES"
            self.forme(espace, enfant, tag, mm, style, c)

    def _dans_cartouche(self, el: ET.Element) -> bool:
        ys = [float(el.get(k)) for k in ("y", "y1", "y2") if el.get(k) is not None]
        return bool(ys) and min(ys) >= self.y_cartouche - 1e-6

    def inserer(self, espace, g: ET.Element, m: Matrice, style: dict[str, str], calque: str,
                ancetres: list[tuple[str, set[str]]], ident: str | None) -> None:
        """Symbole placé → BLOCK (dessiné y vers le haut autour de son origine) et INSERT."""
        contenu = "".join(ET.tostring(e, encoding="unicode") for e in g)
        nom = self.contenus.get(contenu)
        if nom is None:
            base = _nom_bloc(self.blocs.get(ident or "", "SYMBOLE"))
            nom, k = base, 1
            while nom in self.doc.blocks:
                k += 1
                nom = f"{base}_{k}"
            bloc = self.doc.blocks.new(name=nom)
            self.parcourir(bloc, g, (1.0, 0.0, 0.0, -1.0, 0.0, 0.0), style, "0", ancetres, bloc=True)
            self.contenus[contenu] = nom
        a, b, c, d, e, f = _mult(m, (1.0, 0.0, 0.0, -1.0, 0.0, 0.0))
        sx = math.hypot(a, b)
        sy = (a * d - b * c) / sx if sx else 1.0
        espace.add_blockref(nom, (round(e, 6), round(f, 6)), dxfattribs={
            "layer": calque, "xscale": round(sx, 9), "yscale": round(sy, 9),
            "rotation": round(math.degrees(math.atan2(b, a)), 6) % 360})
        self.inserts += 1

    def forme(self, espace, el: ET.Element, tag: str, m: Matrice, style: dict[str, str], calque: str) -> None:
        def nb(k: str, defaut: float = 0.0) -> float:
            v = el.get(k)
            try:
                return float(v) if v is not None else defaut
            except ValueError:
                return defaut

        trait = self._visible(style.get("stroke"))
        plein = self._fonce(style.get("fill", "#000"))
        if tag == "text":
            if self._visible(style.get("fill", "#000")):
                self.texte(espace, el, m, style, calque)
            return
        if not trait and not plein:
            return
        attrs = self._attributs(style, calque, m)
        if tag == "line":
            p1, p2 = _appliquer(m, nb("x1"), nb("y1")), _appliquer(m, nb("x2"), nb("y2"))
            if p1 != p2:
                espace.add_line(p1, p2, dxfattribs=attrs)
        elif tag == "rect":
            x, y, w, h = nb("x"), nb("y"), nb("width"), nb("height")
            if w <= 0 or h <= 0:
                return
            pts = [_appliquer(m, px, py) for px, py in ((x, y), (x + w, y), (x + w, y + h), (x, y + h))]
            espace.add_lwpolyline(pts, close=True, dxfattribs=attrs)
            if plein:
                self._hachure(espace, calque).paths.add_polyline_path(pts, is_closed=True)
        elif tag in ("circle", "ellipse"):
            cx, cy = nb("cx"), nb("cy")
            rx = nb("r") if tag == "circle" else nb("rx")
            ry = nb("r") if tag == "circle" else nb("ry")
            if rx <= 0 or ry <= 0:
                return
            centre = _appliquer(m, cx, cy)
            if abs(rx - ry) < 1e-9 and _similitude(m):
                r = round(rx * _echelle(m), 6)
                espace.add_circle(centre, r, dxfattribs=attrs)
                if plein:
                    self._hachure(espace, calque).paths.add_edge_path().add_arc(centre, r, 0, 360)
            else:
                pts = [_appliquer(m, cx + rx * math.cos(t * math.pi / 32), cy + ry * math.sin(t * math.pi / 32)) for t in range(64)]
                espace.add_lwpolyline(pts, close=True, dxfattribs=attrs)
        elif tag in ("polyline", "polygon"):
            v = [float(x) for x in _NOMBRE.findall(el.get("points") or "")]
            pts = [_appliquer(m, v[k], v[k + 1]) for k in range(0, len(v) - 1, 2)]
            if len(pts) >= 2:
                espace.add_lwpolyline(pts, close=tag == "polygon", dxfattribs=attrs)
                if plein and tag == "polygon":
                    self._hachure(espace, calque).paths.add_polyline_path(pts, is_closed=True)
        elif tag == "path":
            sous_chemins = _chemin(el.get("d") or "")
            for sous in sous_chemins:
                self._polyligne(espace, sous, m, attrs)
            if plein and "evenodd" in (style.get("fill-rule"), el.get("fill-rule")):
                self._hachure_ilots(espace, calque, sous_chemins, m)

    def _hachure_ilots(self, espace, calque: str, sous_chemins: list[list[tuple]], m: Matrice) -> None:
        """Surface trouée (chemin composé rempli en pair-impair, polygone à îlots du dessin libre) : **une** hachure
        pleine dont le premier contour fermé est la frontière extérieure et les suivants ses frontières intérieures
        (îlots), en style normal (pair-impair) comme AutoCAD."""
        from ezdxf.lldxf.const import BOUNDARY_PATH_DEFAULT, BOUNDARY_PATH_EXTERNAL

        fermes = [[_appliquer(m, x, y) for x, y, _arc in (s for s in sous if s != ("Z",))]
                  for sous in sous_chemins if sous and sous[-1] == ("Z",)]
        fermes = [c for c in fermes if len(c) >= 3]
        if not fermes:
            return
        h = self._hachure(espace, calque)
        h.dxf.hatch_style = 0  # normal : pair-impair, les îlots sont des trous, un îlot dans un îlot est rempli
        for k, c in enumerate(fermes):
            h.paths.add_polyline_path(c, is_closed=True, flags=BOUNDARY_PATH_EXTERNAL if k == 0 else BOUNDARY_PATH_DEFAULT)

    def _hachure(self, espace, calque: str):
        return espace.add_hatch(dxfattribs={"layer": calque, "color": 256})

    def _polyligne(self, espace, sommets: list[tuple], m: Matrice, attrs: dict[str, Any]) -> None:
        """Sous-chemin → LWPOLYLINE : un arc circulaire devient un renflement (bulge) du segment qui y mène,
        un arc elliptique (ou déformé par la transformation) est aplati."""
        ferme = bool(sommets) and sommets[-1] == ("Z",)
        sommets = [s for s in sommets if s != ("Z",)]
        if len(sommets) < 2:
            return
        signe = 1 if (m[0] * m[3] - m[1] * m[2]) > 0 else -1
        points: list[list[float]] = []  # x, y, bulge vers le point suivant
        for k, (x, y, arc) in enumerate(sommets):
            if arc is not None and points:
                cx, cy, rx, ry, phi, t1, dt = arc
                if abs(rx - ry) < 1e-9 and _similitude(m):
                    points[-1][2] = signe * math.tan(dt / 4)
                else:  # aplati
                    co, si = math.cos(math.radians(phi)), math.sin(math.radians(phi))
                    n = max(4, int(abs(dt) / (math.pi / 16)))
                    for j in range(1, n):
                        t = t1 + dt * j / n
                        ex, ey = rx * math.cos(t), ry * math.sin(t)
                        points.append([*_appliquer(m, cx + co * ex - si * ey, cy + si * ex + co * ey), 0.0])
            points.append([*_appliquer(m, x, y), 0.0])
        if ferme and len(points) > 2 and points[-1][:2] == points[0][:2]:
            points.pop()  # le dernier sommet rejoint le premier : la fermeture le remplace
        espace.add_lwpolyline([(x, y, 0, 0, round(b, 9)) for x, y, b in points], format="xyseb", close=ferme, dxfattribs=attrs)

    def texte(self, espace, el: ET.Element, m: Matrice, style: dict[str, str], calque: str) -> None:
        from ezdxf.enums import TextEntityAlignment

        contenu = "".join(t for t in el.itertext()).strip()
        if not contenu:
            return
        try:
            taille = float(_NOMBRE.findall(style.get("font-size", "2.5"))[0])
        except (IndexError, ValueError):
            taille = 2.5
        x, y = float(el.get("x") or 0), float(el.get("y") or 0)
        a, b = m[0], m[1]
        hauteur = round(taille * HAUTEUR_CAPITALES * math.hypot(a, b), 6)
        if hauteur <= 0:
            return
        alignement = {"middle": TextEntityAlignment.CENTER, "end": TextEntityAlignment.RIGHT}.get(
            style.get("text-anchor", "start"), TextEntityAlignment.LEFT)
        t = espace.add_text(contenu, height=hauteur, rotation=round(math.degrees(math.atan2(b, a)), 6) % 360,
                            dxfattribs={"layer": calque, "style": "TABLEAU"})
        t.set_placement(_appliquer(m, x, y), align=alignement)


def _nom_bloc(texte: str) -> str:
    """Nom de bloc DXF : lettres, chiffres, `_` et `-` (les autres caractères sont remplacés)."""
    return re.sub(r"[^A-Za-z0-9_\-]", "_", texte or "SYMBOLE")[:200] or "SYMBOLE"


def _cadrer(doc, x0: float, y0: float, x1: float, y1: float) -> None:
    """Étendue et limites du dessin : la feuille (ezdxf les recopie dans l'en-tête à l'écriture)."""
    msp = doc.modelspace()
    msp.dxf.extmin, msp.dxf.extmax = (x0, y0, 0), (x1, y1, 0)
    msp.dxf.limmin, msp.dxf.limmax = (x0, y0), (x1, y1)
    doc.header["$EXTMIN"], doc.header["$EXTMAX"] = (x0, y0, 0), (x1, y1, 0)  # ezdxf ne recopie pas une étendue nulle


def _nouveau_document(page: Page, largeur: float, hauteur: float, titre: str):
    ezdxf = _outil()
    from ezdxf import units

    doc = ezdxf.new(VERSION_DXF, setup=False)
    doc.units = units.MM
    doc.header["$MEASUREMENT"] = 1
    doc.header["$LTSCALE"] = 1.0
    _cadrer(doc, 0, 0, largeur, hauteur)
    if "TABLEAU" not in doc.styles:
        doc.styles.add("TABLEAU", font="arial.ttf")
    for nom, (description, motif) in TYPES_LIGNE.items():
        if nom not in doc.linetypes:
            doc.linetypes.add(nom, pattern=motif, description=description)
    for nom, couleur in CALQUES.items():
        doc.layers.add(nom, color=couleur)
    doc.header["$PROJECTNAME"] = titre[:200]
    return doc


def page_en_dxf(page: Page, sc, reel: bool = False):
    """Document DXF (ezdxf) d'une page, à partir de son rendu."""
    from tableau.db.depot_implantation import echelle
    from tableau.db.depot_schemas import cadre, nom_page
    from tableau.schemas.geometrie import variante
    from tableau.schemas.rendu import STYLE, rendre_page

    svg = rendre_page(page, sc)
    racine_svg = ET.fromstring(svg)
    c = cadre(page)
    if reel:
        e = echelle(page)
        racine: Matrice = (e, 0.0, 0.0, -e, -c.x0 * e, c.y0 * e)
        largeur, hauteur = c.largeur * e, c.hauteur * e
    else:
        racine = (1.0, 0.0, 0.0, -1.0, 0.0, c.hauteur)
        largeur, hauteur = c.largeur, c.hauteur
    blocs = {}
    for p in page.placements:
        v = variante(p.rotation, p.miroir)
        blocs[str(p.id)] = p.symbole.code + (f"_{v}" if p.symbole.dessin(v) is not None else "")
    doc = _nouveau_document(page, largeur, hauteur, f"{page.projet.code} {nom_page(page)}")
    conv = _Convertisseur(doc, STYLE, blocs, c.y_cartouche, racine)
    conv.parcourir(doc.modelspace(), racine_svg, racine, {}, "CADRE", [("svg", set())], racine=True)
    if reel:
        _cadrer(doc, -c.x0 * e, (c.y0 - c.hauteur) * e, (c.largeur - c.x0) * e, c.y0 * e)
    return doc


def _octets(doc) -> bytes:
    tampon = io.StringIO()
    doc.write(tampon)
    return doc.encode(tampon.getvalue())  # encodage du fichier, caractères hors page de code en \\U+XXXX


def exporter_dxf_page(session: Session, page: Page, reel: bool = False, sc=None) -> bytes:
    """DXF d'une page (texte ASCII, DXF R2000)."""
    from tableau.db.depot_schemas import calculer_schema

    if reel and page.type != "implantation":
        raise ErreurDepot("export DXF en mm réels : page d'implantation seulement")
    sc = sc or calculer_schema(session, page.projet)
    return _octets(page_en_dxf(page, sc, reel))


def nom_fichier_dxf(page: Page) -> str:
    from tableau.db.depot_schemas import nom_page

    base = re.sub(r'[<>:"/\\|?*\x00-\x1f=+&#]+', "_", f"{page.projet.code}{nom_page(page)}").strip(" ._") or "page"
    return f"{base}.dxf"


def nom_fichier_zip(projet: Projet, structure: str | None = None) -> str:
    base = re.sub(r'[<>:"/\\|?*\x00-\x1f=+&#]+', "_", f"{projet.code}{structure or ''}").strip(" ._") or "projet"
    return f"{base}-dxf.zip"


def exporter_dxf_projet(session: Session, projet: Projet, structure: str | None = None,
                        noms: Iterable[str] | None = None) -> bytes:
    """Archive zip : un DXF par page (filtre de structure ou noms de page, comme le PDF)."""
    from tableau.db.depot_projets import lire_structure
    from tableau.db.depot_schemas import calculer_schema, nom_page

    sc = calculer_schema(session, projet)
    filtre = lire_structure(structure)
    choisies = [p for p in sc.pages if dans_structure(p, filtre)]
    if noms is not None:
        voulus = set(noms)
        choisies = [p for p in choisies if nom_page(p) in voulus or p.numero in voulus]
    if not choisies:
        raise ErreurDepot("export DXF : aucune page")
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as z:
        for page in choisies:
            z.writestr(nom_fichier_dxf(page), _octets(page_en_dxf(page, sc)))
    return tampon.getvalue()
