"""Dessin d'un symbole pour l'éditeur de symboles (éditeur › Outils › Éditeur de symboles), comme l'éditeur de
symboles d'EPLAN : la géométrie SVG d'un symbole (`Symbole.geometrie`) lue en **formes** simples que l'on dessine,
sélectionne et déplace, puis réécrite en SVG au format de la bibliothèque.

Module pur (aucune base, aucun fichier). Une seule source : le serveur lit et écrit le SVG, l'éditeur ne manipule que
les formes ; ce qui s'enregistre est ce que ce module écrit.

Formes (coordonnées en mm, repère du symbole : origine au point d'insertion, y vers le bas) :

- `ligne` : `x1`, `y1`, `x2`, `y2` → `<line>` ;
- `rectangle` : `x`, `y`, `l`, `h` → `<rect>` ;
- `cercle` : `cx`, `cy`, `r` → `<circle>` ;
- `ellipse` : `cx`, `cy`, `rx`, `ry` (axes horizontal et vertical) → `<ellipse>` ;
- `arc` : `cx`, `cy`, `r`, `a1`, `a2` (degrés, de `a1` à `a2` dans le sens des aiguilles d'une montre à l'écran) →
  `<path d="M… A…">` ;
- `polyligne` : `points` (`[[x, y], …]`), `ferme` → `<polyline>` ou `<polygon>` ;
- `courbe` : courbe libre de Bézier — `depart` (`[x, y]`), `segments` (chacun une liste de points dont le dernier est
  le bout du segment : `[[x, y]]` droit, `[[x1, y1], [x, y]]` quadratique, `[[x1, y1], [x2, y2], [x, y]]` cubique),
  `ferme` → `<path d="M… L… Q… C… Z">`. Un tracé écrit en relatif (`m`, `l`, `c`…) ou en raccourci (`H`, `V`, `S`,
  `T`) se lit de même, ramené à ces trois commandes en coordonnées absolues ;
- `texte` : `x`, `y`, `texte`, `taille` (hauteur, facultative) → `<text>` ;
- `brut` : `svg` — tout élément que l'éditeur ne sait pas redessiner (groupe, transformation, tracé à plusieurs
  morceaux ou mêlant arcs et courbes, rectangle à coins ronds…), gardé tel quel (réécrit par la liste blanche de `tableau.bibliotheque.svg`) : on peut le supprimer, pas le modifier.

Chaque forme porte `attrs` : ses attributs de présentation (`fill`, `stroke-width`, `stroke-dasharray`…), repris tels
quels. Un élément qui porte un autre attribut (`transform`, `id`, `style`…) reste `brut` : rien ne se perd à
l'aller-retour.

Le cadre du symbole (`boite` : `viewBox` du SVG, `[x, y, largeur, hauteur]`) est donné par l'éditeur ; à défaut, c'est
la boîte englobante des formes et des ports.
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from typing import Any

from tableau.bibliotheque.svg import BALISES, DTD, INSTRUCTION, SVG_NS, _ecrire, probleme_valeur
from tableau.constats import msg

FORMES_MAX = 2000
POINTS_MAX = 500
COTE_MAX = 10_000.0
TEXTE_MAX = 200
BRUT_MAX = 20_000
TYPES = ("ligne", "rectangle", "cercle", "ellipse", "arc", "polyligne", "courbe", "texte", "brut")

STYLE = (
    "fill", "fill-opacity", "fill-rule", "stroke", "stroke-width", "stroke-dasharray", "stroke-dashoffset",
    "stroke-linecap", "stroke-linejoin", "stroke-opacity", "opacity",
    "font-family", "font-weight", "font-style", "text-anchor", "dominant-baseline",
)
"""Attributs de présentation repris tels quels dans `attrs` (sous-ensemble de `svg.ATTRIBUTS`)."""

_GEOMETRIE = {
    "line": ("x1", "y1", "x2", "y2"), "rect": ("x", "y", "width", "height"), "circle": ("cx", "cy", "r"),
    "ellipse": ("cx", "cy", "rx", "ry"),     "polyline": ("points",), "polygon": ("points",), "path": ("d",), "text": ("x", "y", "font-size"),
}
_NOMBRE = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
_RE_NOMBRE = re.compile(_NOMBRE)
_RE_CHEMIN = re.compile(rf"[A-Za-z]|{_NOMBRE}")
_RE_VIEWBOX = re.compile(rf"^\s*({_NOMBRE})[\s,]+({_NOMBRE})[\s,]+({_NOMBRE})[\s,]+({_NOMBRE})\s*$")


class ErreurDessin(ValueError):
    """Dessin refusé (message du catalogue des textes)."""


# --- nombres --------------------------------------------------------------------------------------------------


def _lire_nombre(v: str | None, defaut: float | None = 0.0) -> float:
    if v is None:
        if defaut is None:
            raise ValueError
        return defaut
    if not _RE_NOMBRE.fullmatch(v.strip()):
        raise ValueError(v)
    x = float(v)
    if not math.isfinite(x):
        raise ValueError(v)
    return _arrondi(x)


def _arrondi(x: float) -> float:
    x = round(float(x), 3)
    return 0.0 if x == 0 else x


def _f(x: float) -> str:
    """Nombre écrit dans le SVG : au millième de mm, sans zéros inutiles (`2.5`, `10`, `-0.25`)."""
    s = f"{_arrondi(x):.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _cote(v: Any, quoi: str, positif: bool = False) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise ErreurDessin(msg("refus.symboles.nombre", quoi=quoi, valeur=str(v))) from None
    if isinstance(v, bool) or not math.isfinite(x) or abs(x) > COTE_MAX or (positif and x <= 0):
        raise ErreurDessin(msg("refus.symboles.nombre", quoi=quoi, valeur=str(v)))
    return _arrondi(x)


# --- lecture : SVG → formes ---------------------------------------------------------------------------------------


def _attrs(el: ET.Element, balise: str) -> dict[str, str] | None:
    """Attributs de présentation de l'élément, ou None s'il en porte un que l'éditeur ne reprend pas."""
    geometrie = _GEOMETRIE[balise]
    sortie = {}
    for nom, valeur in el.attrib.items():
        if nom in geometrie:
            continue
        if nom not in STYLE or probleme_valeur(nom, valeur) is not None:
            return None
        sortie[nom] = valeur
    return sortie


def _points(texte: str) -> list[list[float]] | None:
    if _RE_NOMBRE.sub("", texte).replace(",", "").strip():
        return None
    n = [float(x) for x in _RE_NOMBRE.findall(texte)]
    if len(n) < 4 or len(n) % 2 or len(n) > 2 * POINTS_MAX:
        return None
    return [[_arrondi(n[i]), _arrondi(n[i + 1])] for i in range(0, len(n), 2)]


def centre_arc(x1: float, y1: float, x2: float, y2: float, r: float, grand: bool, sens: bool) -> tuple[float, float, float] | None:
    """Centre et rayon de l'arc de cercle SVG `M x1 y1 A r r 0 grand sens x2 y2` (un rayon trop court est agrandi au
    demi-écart des bouts, comme le fait SVG) ; None pour deux bouts confondus."""
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    d2 = dx * dx + dy * dy
    if d2 == 0 or r <= 0:
        return None
    r = max(r, math.sqrt(d2))
    k = math.sqrt(max(0.0, r * r - d2) / d2)
    if grand == sens:
        k = -k
    return k * dy + (x1 + x2) / 2, -k * dx + (y1 + y2) / 2, r


def _angle(cx: float, cy: float, x: float, y: float) -> float:
    return _arrondi(math.degrees(math.atan2(y - cy, x - cx)) % 360)


_ARGUMENTS = {"M": 2, "L": 2, "H": 1, "V": 1, "Q": 4, "T": 2, "C": 6, "S": 4, "Z": 0}
"""Nombre d'arguments des commandes de tracé lues (les arcs `A` mêlés à d'autres commandes ne le sont pas)."""


def _arc(x1: float, y1: float, n: list[float]) -> dict[str, Any] | None:
    rx, ry, rot, grand, sens, x2, y2 = n
    if rx != ry or rot != 0 or grand not in (0, 1) or sens not in (0, 1):
        return None
    c = centre_arc(x1, y1, x2, y2, rx, bool(grand), bool(sens))
    if c is None:
        return None
    cx, cy, r = c
    a1, a2 = _angle(cx, cy, x1, y1), _angle(cx, cy, x2, y2)
    if not sens:  # sens trigonométrique à l'écran : le même arc, parcouru de l'autre bout
        a1, a2 = a2, a1
    return {"type": "arc", "cx": _arrondi(cx), "cy": _arrondi(cy), "r": _arrondi(r), "a1": a1, "a2": a2}


def _chemin(d: str) -> dict[str, Any] | None:
    """Tracé d'un seul morceau → `arc` (un seul arc de cercle), `polyligne` (que des segments droits) ou `courbe`
    (au moins un segment de Bézier) ; sinon None. Commandes M, L, H, V, Q, T, C, S, Z, absolues ou relatives."""
    if _RE_CHEMIN.sub("", d).replace(",", "").strip():
        return None
    jetons = _RE_CHEMIN.findall(d)
    if not jetons or jetons[0] not in ("M", "m"):
        return None
    commandes: list[tuple[str, list[float]]] = []
    for j in jetons:
        if j.isalpha():
            commandes.append((j, []))
        else:
            commandes[-1][1].append(float(j))
    if [c for c, _ in commandes] == ["M", "A"] and len(commandes[0][1]) == 2 and len(commandes[1][1]) == 7:
        return _arc(*commandes[0][1], commandes[1][1])
    x = y = 0.0
    depart: list[float] | None = None
    segments: list[list[list[float]]] = []
    controle: tuple[str, float, float] | None = None  # dernier point de contrôle (commande Q ou C), pour T et S
    ferme = False
    for c, n in commandes:
        nom = c.upper()
        if ferme or nom not in _ARGUMENTS or (nom == "M") != (depart is None):
            return None
        k = _ARGUMENTS[nom]
        if nom == "Z":
            if n:
                return None
            ferme = True
            continue
        if not n or len(n) % k:
            return None
        relatif = c.islower()
        for i in range(0, len(n), k):
            a = n[i:i + k]
            suivant = None
            if nom in ("M", "L"):
                px, py = (x + a[0], y + a[1]) if relatif else (a[0], a[1])
                if depart is None:
                    depart = [px, py]
                else:
                    segments.append([[px, py]])
            elif nom == "H":
                px, py = (x + a[0] if relatif else a[0]), y
                segments.append([[px, py]])
            elif nom == "V":
                px, py = x, (y + a[0] if relatif else a[0])
                segments.append([[px, py]])
            else:
                if relatif:
                    a = [v + (x if q % 2 == 0 else y) for q, v in enumerate(a)]
                if nom in ("T", "S"):  # premier point de contrôle : le symétrique du précédent, sinon le point courant
                    genre = "Q" if nom == "T" else "C"
                    reflet = [2 * x - controle[1], 2 * y - controle[2]] if controle and controle[0] == genre else [x, y]
                    a = reflet + a
                px, py = a[-2], a[-1]
                segments.append([[a[q], a[q + 1]] for q in range(0, len(a), 2)])
                suivant = ("Q" if nom in ("Q", "T") else "C", a[-4], a[-3])
            x, y, controle = px, py, suivant
    if depart is None or not segments or len(segments) >= POINTS_MAX:
        return None
    r = lambda p: [_arrondi(p[0]), _arrondi(p[1])]  # noqa: E731
    if all(len(sg) == 1 for sg in segments):
        return {"type": "polyligne", "points": [r(depart)] + [r(sg[0]) for sg in segments], "ferme": ferme}
    return {"type": "courbe", "depart": r(depart), "segments": [[r(p) for p in sg] for sg in segments], "ferme": ferme}


def _forme(el: ET.Element) -> dict[str, Any] | None:
    balise = el.tag.removeprefix(SVG_NS) if isinstance(el.tag, str) else None
    if balise not in _GEOMETRIE or (len(el) and balise != "text"):
        return None
    attrs = _attrs(el, balise)
    if attrs is None:
        return None
    a = el.attrib
    try:
        if balise == "line":
            f: dict[str, Any] = {"type": "ligne", **{k: _lire_nombre(a.get(k)) for k in ("x1", "y1", "x2", "y2")}}
        elif balise == "rect":
            f = {"type": "rectangle", "x": _lire_nombre(a.get("x")), "y": _lire_nombre(a.get("y")),
                 "l": _lire_nombre(a.get("width"), None), "h": _lire_nombre(a.get("height"), None)}
            if f["l"] <= 0 or f["h"] <= 0:
                return None
        elif balise == "circle":
            f = {"type": "cercle", "cx": _lire_nombre(a.get("cx")), "cy": _lire_nombre(a.get("cy")),
                 "r": _lire_nombre(a.get("r"), None)}
            if f["r"] <= 0:
                return None
        elif balise == "ellipse":
            f = {"type": "ellipse", "cx": _lire_nombre(a.get("cx")), "cy": _lire_nombre(a.get("cy")),
                 "rx": _lire_nombre(a.get("rx"), None), "ry": _lire_nombre(a.get("ry"), None)}
            if f["rx"] <= 0 or f["ry"] <= 0:
                return None
        elif balise in ("polyline", "polygon"):
            points = _points(a.get("points") or "")
            if points is None:
                return None
            f = {"type": "polyligne", "points": points, "ferme": balise == "polygon"}
        elif balise == "path":
            lu = _chemin(a.get("d") or "")
            if lu is None:
                return None
            f = lu
        else:  # text
            if len(el) or not (el.text or "").strip() or len(el.text or "") > TEXTE_MAX:
                return None
            f = {"type": "texte", "x": _lire_nombre(a.get("x")), "y": _lire_nombre(a.get("y")), "texte": el.text or ""}
            if "font-size" in a:
                f["taille"] = _lire_nombre(a.get("font-size"), None)
                if f["taille"] <= 0:
                    return None
    except ValueError:
        return None
    f["attrs"] = attrs
    return f


def _brut(el: ET.Element) -> str:
    """L'élément réécrit par la liste blanche du rendu (`svg._ecrire`), sans ce qui le suit."""
    suite, el.tail = el.tail, None
    out: list[str] = []
    try:
        _ecrire(el, out, 1)
    finally:
        el.tail = suite
    return "".join(out)


def lire_boite(source: str) -> list[float] | None:
    """`viewBox` de la racine `<svg>` (`[x, y, largeur, hauteur]`), ou None."""
    try:
        racine = ET.fromstring(source)
    except ET.ParseError:
        return None
    m = _RE_VIEWBOX.match(racine.attrib.get("viewBox") or "")
    return [_arrondi(float(x)) for x in m.groups()] if m else None


def lire_dessin(source: str | None) -> dict[str, Any]:
    """Géométrie SVG d'un symbole → `{"formes": […], "boite": [x, y, l, h] | None}`. Un SVG mal formé, sans `<svg>`
    pour racine ou porteur d'une DTD se lit comme un dessin vide (comme le rendu, qui n'en montre rien)."""
    vide: dict[str, Any] = {"formes": [], "boite": None}
    if not source or DTD.search(source):
        return vide
    try:
        racine = ET.fromstring(source)
    except ET.ParseError:
        return vide
    if not isinstance(racine.tag, str) or racine.tag.removeprefix(SVG_NS) != "svg":
        return vide
    formes = []
    for el in racine:
        f = _forme(el)
        if f is None:
            texte = _brut(el)
            if not texte:
                continue
            f = {"type": "brut", "svg": texte}
        formes.append(f)
    return {"formes": formes, "boite": lire_boite(source)}


# --- boîte englobante ---------------------------------------------------------------------------------------------


def _points_arc(f: dict[str, Any]) -> list[tuple[float, float]]:
    """Bouts de l'arc et ses points aux quatre directions qu'il traverse."""
    cx, cy, r, a1 = f["cx"], f["cy"], f["r"], f["a1"] % 360
    etendue = (f["a2"] - f["a1"]) % 360 or 360
    angles = [a1, a1 + etendue] + [q for q in (0, 90, 180, 270, 360, 450, 540, 630) if a1 < q < a1 + etendue]
    return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in angles]


def _extremes(p0: float, p1: float, p2: float, p3: float) -> list[float]:
    """Paramètres t de ]0 ; 1[ où une coordonnée de la cubique de Bézier (p0, p1, p2, p3) est extrême."""
    a, b, c = -p0 + 3 * p1 - 3 * p2 + p3, 2 * (p0 - 2 * p1 + p2), p1 - p0  # dérivée / 3 : a·t² + b·t + c
    if abs(a) < 1e-12:
        racines = [-c / b] if abs(b) > 1e-12 else []
    else:
        delta = b * b - 4 * a * c
        racines = [(-b + s * math.sqrt(delta)) / (2 * a) for s in (1, -1)] if delta >= 0 else []
    return [t for t in racines if 0 < t < 1]


def points_courbe(f: dict[str, Any]) -> list[tuple[float, float]]:
    """Points qui bornent une courbe : ses bouts de segment et les extrêmes de chaque segment de Bézier."""
    x, y = f["depart"]
    pts = [(x, y)]
    for sg in f["segments"]:
        if len(sg) == 2:  # quadratique : la même courbe en cubique
            (qx, qy), (ex, ey) = sg
            c = [(x, y), (x + 2 * (qx - x) / 3, y + 2 * (qy - y) / 3), (ex + 2 * (qx - ex) / 3, ey + 2 * (qy - ey) / 3), (ex, ey)]
        elif len(sg) == 3:
            c = [(x, y), *[(p[0], p[1]) for p in sg]]
        else:
            c = None
        if c is not None:
            for t in _extremes(*[p[0] for p in c]) + _extremes(*[p[1] for p in c]):
                u = 1 - t
                k = (u ** 3, 3 * u * u * t, 3 * u * t * t, t ** 3)
                pts.append((sum(k[i] * c[i][0] for i in range(4)), sum(k[i] * c[i][1] for i in range(4))))
        x, y = sg[-1]
        pts.append((x, y))
    return pts


def _etendue(f: dict[str, Any]) -> list[tuple[float, float]]:
    match f["type"]:
        case "ligne":
            return [(f["x1"], f["y1"]), (f["x2"], f["y2"])]
        case "rectangle":
            return [(f["x"], f["y"]), (f["x"] + f["l"], f["y"] + f["h"])]
        case "cercle":
            return [(f["cx"] - f["r"], f["cy"] - f["r"]), (f["cx"] + f["r"], f["cy"] + f["r"])]
        case "ellipse":
            return [(f["cx"] - f["rx"], f["cy"] - f["ry"]), (f["cx"] + f["rx"], f["cy"] + f["ry"])]
        case "arc":
            return _points_arc(f)
        case "courbe":
            return points_courbe(f)
        case "polyligne":
            return [(p[0], p[1]) for p in f["points"]]
        case "texte":
            t = f.get("taille") or 3.0
            l = 0.55 * t * len(f["texte"])
            ancre = (f.get("attrs") or {}).get("text-anchor")
            x0 = f["x"] - (l if ancre == "end" else l / 2 if ancre == "middle" else 0)
            return [(x0, f["y"] - t), (x0 + l, f["y"])]
    return []


def boite_englobante(formes: list[dict[str, Any]], ports: list[dict[str, Any]] | None = None) -> list[float] | None:
    """Boîte `[x, y, largeur, hauteur]` des formes (sans les éléments `brut`, de taille inconnue ici) et des ports ;
    None s'il n'y a rien. Une boîte plate (un seul trait) garde 1 mm d'épaisseur."""
    pts = [p for f in formes for p in _etendue(f)]
    pts += [(float(p["x"]), float(p["y"])) for p in ports or []]
    if not pts:
        return None
    x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
    x1, y1 = max(p[0] for p in pts), max(p[1] for p in pts)
    l, h = x1 - x0, y1 - y0
    if l <= 0:
        x0, l = x0 - 0.5, 1.0
    if h <= 0:
        y0, h = y0 - 0.5, 1.0
    return [_arrondi(x0), _arrondi(y0), _arrondi(l), _arrondi(h)]


# --- écriture : formes → SVG -------------------------------------------------------------------------------------


def _echappe(v: str) -> str:
    return v.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _style(f: dict[str, Any], rang: int) -> str:
    attrs = f.get("attrs") or {}
    if not isinstance(attrs, dict):
        raise ErreurDessin(msg("refus.symboles.forme", rang=rang, raison="attrs"))
    sortie = []
    for nom, valeur in attrs.items():
        if nom not in STYLE or not isinstance(valeur, str) or len(valeur) > TEXTE_MAX or probleme_valeur(nom, valeur) is not None:
            raise ErreurDessin(msg("refus.symboles.attribut", rang=rang, nom=str(nom)))
        sortie.append(f' {nom}="{_echappe(valeur)}"')
    return "".join(sortie)


def _brut_sur(texte: Any, rang: int) -> str:
    if not isinstance(texte, str) or len(texte) > BRUT_MAX or DTD.search(texte) or INSTRUCTION.search(texte):
        raise ErreurDessin(msg("refus.symboles.forme", rang=rang, raison="svg"))
    try:
        racine = ET.fromstring(f'<svg xmlns="{SVG_NS[1:-1]}">{texte}</svg>')
    except ET.ParseError:
        raise ErreurDessin(msg("refus.symboles.forme", rang=rang, raison="svg")) from None
    return "".join(_brut(el) for el in racine if isinstance(el.tag, str) and el.tag.removeprefix(SVG_NS) in BALISES)


def normaliser_forme(f: Any, rang: int = 1) -> dict[str, Any]:
    """Forme reçue de l'éditeur, contrôlée et ramenée à ses seuls champs (nombres au millième)."""
    if not isinstance(f, dict) or f.get("type") not in TYPES:
        raise ErreurDessin(msg("refus.symboles.forme", rang=rang, raison="type"))
    t = f["type"]
    c = lambda k, positif=False: _cote(f.get(k), f"{t}.{k}", positif)  # noqa: E731
    if t == "brut":
        return {"type": "brut", "svg": _brut_sur(f.get("svg"), rang)}
    _style(f, rang)
    attrs = dict(f.get("attrs") or {})
    if t == "ligne":
        n: dict[str, Any] = {"type": t, "x1": c("x1"), "y1": c("y1"), "x2": c("x2"), "y2": c("y2")}
        if (n["x1"], n["y1"]) == (n["x2"], n["y2"]):
            raise ErreurDessin(msg("refus.symboles.forme", rang=rang, raison="longueur nulle"))
    elif t == "rectangle":
        n = {"type": t, "x": c("x"), "y": c("y"), "l": c("l", True), "h": c("h", True)}
    elif t == "cercle":
        n = {"type": t, "cx": c("cx"), "cy": c("cy"), "r": c("r", True)}
    elif t == "ellipse":
        n = {"type": t, "cx": c("cx"), "cy": c("cy"), "rx": c("rx", True), "ry": c("ry", True)}
    elif t == "courbe":
        point = lambda p: isinstance(p, (list, tuple)) and len(p) == 2  # noqa: E731
        sgs = f.get("segments")
        if (not point(f.get("depart")) or not isinstance(sgs, list) or not 1 <= len(sgs) < POINTS_MAX
                or not all(isinstance(sg, (list, tuple)) and 1 <= len(sg) <= 3 and all(point(p) for p in sg) for sg in sgs)):
            raise ErreurDessin(msg("refus.symboles.forme", rang=rang, raison="segments"))
        xy = lambda p: [_cote(p[0], "courbe.x"), _cote(p[1], "courbe.y")]  # noqa: E731
        n = {"type": t, "depart": xy(f["depart"]), "segments": [[xy(p) for p in sg] for sg in sgs], "ferme": bool(f.get("ferme"))}
        if all(p == n["depart"] for sg in n["segments"] for p in sg):
            raise ErreurDessin(msg("refus.symboles.forme", rang=rang, raison="longueur nulle"))
    elif t == "arc":
        n = {"type": t, "cx": c("cx"), "cy": c("cy"), "r": c("r", True), "a1": c("a1") % 360, "a2": c("a2") % 360}
        if n["a1"] == n["a2"]:
            raise ErreurDessin(msg("refus.symboles.forme", rang=rang, raison="a1 = a2"))
    elif t == "polyligne":
        pts = f.get("points")
        if not isinstance(pts, list) or not 2 <= len(pts) <= POINTS_MAX or not all(isinstance(p, (list, tuple)) and len(p) == 2 for p in pts):
            raise ErreurDessin(msg("refus.symboles.forme", rang=rang, raison="points"))
        n = {"type": t, "points": [[_cote(p[0], "polyligne.x"), _cote(p[1], "polyligne.y")] for p in pts],
             "ferme": bool(f.get("ferme"))}
    else:  # texte
        texte = f.get("texte")
        if not isinstance(texte, str) or not texte.strip() or len(texte) > TEXTE_MAX or any(ord(x) < 32 for x in texte):
            raise ErreurDessin(msg("refus.symboles.forme", rang=rang, raison="texte"))
        n = {"type": t, "x": c("x"), "y": c("y"), "texte": texte}
        if f.get("taille") is not None:
            n["taille"] = c("taille", True)
    n["attrs"] = attrs
    return n


def _element(f: dict[str, Any], rang: int) -> str:
    t = f["type"]
    if t == "brut":
        return f["svg"]
    style = _style(f, rang)
    if t == "ligne":
        return f'<line x1="{_f(f["x1"])}" y1="{_f(f["y1"])}" x2="{_f(f["x2"])}" y2="{_f(f["y2"])}"{style}/>'
    if t == "rectangle":
        return f'<rect x="{_f(f["x"])}" y="{_f(f["y"])}" width="{_f(f["l"])}" height="{_f(f["h"])}"{style}/>'
    if t == "cercle":
        return f'<circle cx="{_f(f["cx"])}" cy="{_f(f["cy"])}" r="{_f(f["r"])}"{style}/>'
    if t == "ellipse":
        return f'<ellipse cx="{_f(f["cx"])}" cy="{_f(f["cy"])}" rx="{_f(f["rx"])}" ry="{_f(f["ry"])}"{style}/>'
    if t == "courbe":
        d = f'M{_f(f["depart"][0])} {_f(f["depart"][1])}'
        for sg in f["segments"]:
            d += f' {"LQC"[len(sg) - 1]}' + " ".join(f"{_f(p[0])} {_f(p[1])}" for p in sg)
        return f'<path d="{d}{" Z" if f["ferme"] else ""}"{style}/>'
    if t == "arc":
        r = f["r"]
        x1, y1 = f["cx"] + r * math.cos(math.radians(f["a1"])), f["cy"] + r * math.sin(math.radians(f["a1"]))
        x2, y2 = f["cx"] + r * math.cos(math.radians(f["a2"])), f["cy"] + r * math.sin(math.radians(f["a2"]))
        grand = 1 if (f["a2"] - f["a1"]) % 360 > 180 else 0
        return f'<path d="M{_f(x1)} {_f(y1)} A{_f(r)} {_f(r)} 0 {grand} 1 {_f(x2)} {_f(y2)}"{style}/>'
    if t == "polyligne":
        points = " ".join(f"{_f(p[0])},{_f(p[1])}" for p in f["points"])
        return f'<{"polygon" if f["ferme"] else "polyline"} points="{points}"{style}/>'
    taille = f' font-size="{_f(f["taille"])}"' if f.get("taille") is not None else ""
    texte = f["texte"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<text x="{_f(f["x"])}" y="{_f(f["y"])}"{taille}{style}>{texte}</text>'


def ecrire_dessin(dessin: Any, ports: list[dict[str, Any]] | None = None) -> str:
    """`{"formes": […], "boite": [x, y, l, h]}` → géométrie SVG au format de la bibliothèque (`<svg>` à `viewBox`,
    éléments dans l'ordre des formes). Sans `boite` : la boîte englobante des formes et des `ports`."""
    if not isinstance(dessin, dict) or not isinstance(dessin.get("formes"), list):
        raise ErreurDessin(msg("refus.symboles.dessin"))
    if len(dessin["formes"]) > FORMES_MAX:
        raise ErreurDessin(msg("refus.symboles.trop_de_formes", n=len(dessin["formes"]), max=FORMES_MAX))
    formes = [normaliser_forme(f, i) for i, f in enumerate(dessin["formes"], 1)]
    boite = dessin.get("boite")
    if boite is None:
        boite = boite_englobante(formes, ports) or [0.0, 0.0, 10.0, 10.0]
    elif not isinstance(boite, (list, tuple)) or len(boite) != 4:
        raise ErreurDessin(msg("refus.symboles.boite"))
    x, y = _cote(boite[0], "boite.x"), _cote(boite[1], "boite.y")
    try:
        l, h = _cote(boite[2], "boite.largeur", True), _cote(boite[3], "boite.hauteur", True)
    except ErreurDessin:
        raise ErreurDessin(msg("refus.symboles.boite")) from None
    corps = "".join(_element(f, i) for i, f in enumerate(formes, 1))
    return f'<svg xmlns="{SVG_NS[1:-1]}" viewBox="{_f(x)} {_f(y)} {_f(l)} {_f(h)}">{corps}</svg>'


# --- forme YAML d'un symbole --------------------------------------------------------------------------------------

ORDRE_YAML = ("code", "definition", "nom", "ref_iec60617", "representation", "variantes", "grille", "geometrie", "dessins",
              "transformations", "image_contacts", "ports", "origine", "attribution")
"""Ordre des champs d'un symbole écrit, celui des fichiers écrits à la main."""


def symbole_yaml(symbole) -> dict[str, Any]:
    """Symbole (`schema.Symbole`) tel qu'il s'écrit dans un fichier de bibliothèque : champs à leur valeur par défaut
    omis, dans l'ordre des fichiers écrits à la main."""
    d = symbole.model_dump(mode="json", exclude_defaults=True)
    d["code"], d["definition"], d["geometrie"] = symbole.code, symbole.definition, symbole.geometrie
    if "transformations" in d:
        d["transformations"] = {k: list(v) for k, v in d["transformations"].items()}
    return {k: d[k] for k in ORDRE_YAML if k in d}
