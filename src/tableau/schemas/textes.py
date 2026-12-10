"""Textes qui se chevauchent sur une page de schéma : contrôle et « Décaler les textes ».

Le contrôle (`schema.textes`, comme la vérification graphique d'EPLAN) lit la page telle qu'elle est dessinée
(`rendre_page`) : chaque texte de propriété (repère, article, renvois, désignations des points, textes des câbles,
potentiels, interruptions, dessin libre) occupe un rectangle (`boite_texte`, tourné s'il l'est) ; chaque trait
(liaisons, traits des symboles, câbles, dessin libre) est une suite de segments. Un texte qui en chevauche un autre,
ou qu'un trait traverse, donne un avertissement par paire, avec la page et la colonne, et l'objet à sélectionner
(`parametres.cible`). Le cadre, la grille, le cartouche, les rapports, la page de garde et l'implantation n'en sont
pas : une page de schéma seulement (`TYPES_PAGE`).

**Décaler les textes** replace les textes de fonction des symboles placés en conflit (`data-textes` : repère,
article, renvois), comme l'agencement des propriétés que l'on déplace à la main dans EPLAN : pour chaque bloc, des
places candidates autour du symbole (à droite, en glissant vers le bas ou le haut, à gauche, au-dessus, au-dessous ;
écrites verticalement pour une borne) ; la place retenue est celle qui laisse le moins de conflits, puis la plus
proche de la place par défaut. Elle est gardée dans `PlacementSymbole.textes` (`dx`, `dy`, `vertical`) : une seule
écriture, une seule opération annulable.
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Any

from tableau.constats import Constat, avertissement, msg

TYPES_PAGE = ("multipolaire", "unifilaire", "vue_ensemble")
"""Types de page vérifiés (les autres n'ont pas de schéma : rapport, garde, implantation)."""

_NS = "{http://www.w3.org/2000/svg}"
_IGNORES = {"cadre", "grille", "cart", "rapport", "garde", "impl", "implantation", "topo", "nuage", "trame", "bord-macro",
            "insertion-macro", "bord-macro-nom", "zone", "port", "poignee"}
"""Classes dont le contenu n'est ni texte ni trait du schéma."""
MARGE = 0.1
"""Tolérance (mm) : deux textes qui se touchent à moins de 0,1 mm ne sont pas signalés."""


@dataclass
class Texte:
    texte: str
    boite: tuple[float, float, float, float]
    type: str | None
    id: str | None
    appareil: str | None
    bloc: str | None
    """Symbole placé ou boîte noire dont c'est un texte de fonction (`data-textes`) ; sinon `None`."""


@dataclass
class Trait:
    segments: list[tuple[float, float, float, float]]
    boite: tuple[float, float, float, float]
    type: str | None
    id: str | None
    appareil: str | None


@dataclass
class Conflit:
    texte: Texte
    autre: Texte | None = None
    trait: Trait | None = None


@dataclass
class Elements:
    textes: list[Texte] = field(default_factory=list)
    traits: list[Trait] = field(default_factory=list)


# --- lecture du dessin -----------------------------------------------------------------------------------


def _mult(a, b):
    return (a[0] * b[0] + a[2] * b[1], a[1] * b[0] + a[3] * b[1], a[0] * b[2] + a[2] * b[3], a[1] * b[2] + a[3] * b[3],
            a[0] * b[4] + a[2] * b[5] + a[4], a[1] * b[4] + a[3] * b[5] + a[5])


IDENTITE = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
_TRANSFORMATION = re.compile(r"(translate|rotate|scale|matrix)\s*\(([^)]*)\)")


def transformation(texte: str | None, m=IDENTITE):
    """Matrice (a, b, c, d, e, f) de l'attribut `transform` composée à `m`."""
    for nom, args in _TRANSFORMATION.findall(texte or ""):
        v = [float(x) for x in re.split(r"[\s,]+", args.strip()) if x]
        if nom == "translate":
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif nom == "scale":
            t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif nom == "matrix":
            t = tuple(v[:6])
        else:
            a = math.radians(v[0])
            co, si = math.cos(a), math.sin(a)
            t = (co, si, -si, co, 0, 0)
            if len(v) == 3:
                t = _mult(_mult((1, 0, 0, 1, v[1], v[2]), t), (1, 0, 0, 1, -v[1], -v[2]))
        m = _mult(m, t)
    return m


def _point(m, x: float, y: float) -> tuple[float, float]:
    return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])


def _boite_points(pts) -> tuple[float, float, float, float]:
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))


def _f(el, nom: str, defaut: float = 0.0) -> float:
    try:
        return float(el.get(nom, defaut))
    except ValueError:
        return defaut


def _arc(x1, y1, rx, ry, phi, grand, sens, x2, y2, n=8) -> list[tuple[float, float]]:
    """Points d'un arc SVG (paramètres d'extrémités), pour le tracer en segments."""
    if rx == 0 or ry == 0:
        return [(x2, y2)]
    rx, ry = abs(rx), abs(ry)
    p = math.radians(phi)
    co, si = math.cos(p), math.sin(p)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    xp, yp = co * dx + si * dy, -si * dx + co * dy
    lam = (xp * xp) / (rx * rx) + (yp * yp) / (ry * ry)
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
    pts = []
    for i in range(1, n + 1):
        t = t1 + dt * i / n
        pts.append((cx + rx * math.cos(t) * co - ry * math.sin(t) * si, cy + rx * math.cos(t) * si + ry * math.sin(t) * co))
    return pts


_JETON = re.compile(r"[A-Za-z]|-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def traces_chemin(d: str) -> list[list[tuple[float, float]]]:
    """Polylignes d'un chemin SVG (M, L, H, V, C, S, Q, T, A, Z, absolus et relatifs ; courbes par leurs points)."""
    jetons = _JETON.findall(d or "")
    traces: list[list[tuple[float, float]]] = []
    courant: list[tuple[float, float]] = []
    x = y = 0.0
    depart = (0.0, 0.0)
    cmd = None
    i = 0

    def nombres(n):
        nonlocal i
        v = [float(t) for t in jetons[i:i + n]]
        i += n
        return v

    while i < len(jetons):
        if jetons[i].isalpha():
            cmd = jetons[i]
            i += 1
            if cmd in "Zz":
                if courant:
                    courant.append(depart)
                x, y = depart
                continue
        if cmd is None:
            break
        rel = cmd.islower()
        c = cmd.upper()
        taille = {"M": 2, "L": 2, "T": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "A": 7}.get(c)
        if taille is None or i + taille > len(jetons) or any(t.isalpha() for t in jetons[i:i + taille]):
            break
        v = nombres(taille)
        ox, oy = (x, y) if rel else (0.0, 0.0)
        if c == "M":
            if courant:
                traces.append(courant)
            x, y = v[0] + ox, v[1] + oy
            depart = (x, y)
            courant = [(x, y)]
            cmd = "l" if rel else "L"
        elif c in "LT":
            x, y = v[0] + ox, v[1] + oy
            courant.append((x, y))
        elif c == "H":
            x = v[0] + (x if rel else 0.0)
            courant.append((x, y))
        elif c == "V":
            y = v[0] + (y if rel else 0.0)
            courant.append((x, y))
        elif c in "CSQ":
            for k in range(0, taille, 2):
                courant.append((v[k] + ox, v[k + 1] + oy))
            x, y = courant[-1]
        else:
            x2, y2 = v[5] + ox, v[6] + oy
            courant += _arc(x, y, v[0], v[1], v[2], bool(v[3]), bool(v[4]), x2, y2)
            x, y = x2, y2
    if courant:
        traces.append(courant)
    return traces


def _segments_element(el, m) -> list[tuple[float, float, float, float]]:
    tag = el.tag.replace(_NS, "")
    polylignes: list[list[tuple[float, float]]] = []
    if tag == "line":
        polylignes = [[(_f(el, "x1"), _f(el, "y1")), (_f(el, "x2"), _f(el, "y2"))]]
    elif tag in ("polyline", "polygon"):
        v = [float(t) for t in re.split(r"[\s,]+", (el.get("points") or "").strip()) if t]
        pts = list(zip(v[::2], v[1::2]))
        polylignes = [pts + (pts[:1] if tag == "polygon" else [])]
    elif tag == "rect":
        x, y, w, h = _f(el, "x"), _f(el, "y"), _f(el, "width"), _f(el, "height")
        polylignes = [[(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]]
    elif tag in ("circle", "ellipse"):
        cx, cy = _f(el, "cx"), _f(el, "cy")
        rx = _f(el, "r") if tag == "circle" else _f(el, "rx")
        ry = _f(el, "r") if tag == "circle" else _f(el, "ry")
        polylignes = [[(cx + rx * math.cos(2 * math.pi * k / 12), cy + ry * math.sin(2 * math.pi * k / 12)) for k in range(13)]]
    elif tag == "path":
        polylignes = traces_chemin(el.get("d") or "")
    segs = []
    for pl in polylignes:
        pts = [_point(m, x, y) for x, y in pl]
        segs += [(a[0], a[1], b[0], b[1]) for a, b in zip(pts, pts[1:])]
        if len(pts) == 1:
            segs.append((pts[0][0], pts[0][1], pts[0][0], pts[0][1]))
    return segs


def _boite_du_texte(el, m) -> tuple[float, float, float, float] | None:
    from tableau.schemas.rendu import TAILLES_TEXTE, boite_texte

    contenu = "".join(el.itertext())
    if not contenu.strip():
        return None
    classe = (el.get("class") or "").split()
    taille = next((TAILLES_TEXTE[c] for c in classe if c in TAILLES_TEXTE), None)
    if taille is None:
        taille = _f(el, "font-size", 2.5) or 2.5
    b = boite_texte(_f(el, "x"), _f(el, "y"), contenu, taille, el.get("text-anchor") or "start")
    m = transformation(el.get("transform"), m)
    return _boite_points([_point(m, x, y) for x, y in ((b[0], b[1]), (b[2], b[1]), (b[0], b[3]), (b[2], b[3]))])


def lire_elements(svg: str) -> Elements:
    """Textes et traits du schéma d'une page dessinée (`rendre_page`)."""
    racine = ET.fromstring(svg)
    e = Elements()

    def parcourir(el, m, ctx: dict[str, Any], dans_symbole: bool) -> None:
        tag = el.tag.replace(_NS, "")
        if tag in ("style", "title", "defs"):
            return
        classes = set((el.get("class") or "").split())
        if classes & _IGNORES or el.get("fill") == "#fff" or el.get("stroke") == "transparent":
            return
        if el.get("fill") == "transparent" and tag != "g":
            return
        if el.get("data-type"):
            ctx = {**ctx, "type": el.get("data-type"), "id": el.get("data-id"), "appareil": el.get("data-appareil") or ctx.get("appareil")}
        if el.get("data-textes"):
            ctx = {**ctx, "bloc": el.get("data-textes")}
        m = transformation(el.get("transform"), m) if tag != "text" else m
        symbole = dans_symbole or "sym" in classes or "image-contacts" in classes
        if tag == "text":
            if not dans_symbole and (b := _boite_du_texte(el, m)) is not None:
                e.textes.append(Texte("".join(el.itertext()), b, ctx.get("type"), ctx.get("id"), ctx.get("appareil"), ctx.get("bloc")))
            return
        if tag == "g" or tag == "svg":
            for x in el:
                parcourir(x, m, ctx, symbole)
            return
        if "image-contacts" in classes or ctx.get("bloc") and dans_symbole:
            return
        segs = _segments_element(el, m)
        if segs:
            pts = [(s[0], s[1]) for s in segs] + [(s[2], s[3]) for s in segs]
            e.traits.append(Trait(segs, _boite_points(pts), "fil" if not ctx.get("type") else ctx["type"], ctx.get("id"), ctx.get("appareil")))

    for x in racine:
        parcourir(x, IDENTITE, {}, False)
    return e


# --- géométrie ---------------------------------------------------------------------------------------------


def _reduite(b, marge=MARGE):
    return (b[0] + marge, b[1] + marge, b[2] - marge, b[3] - marge)


def boites_se_chevauchent(a, b) -> bool:
    a, b = _reduite(a), _reduite(b)
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def segment_dans_boite(s, b) -> bool:
    """Le segment traverse ou touche le rectangle (algorithme de Liang-Barsky)."""
    x0, y0, x1, y1 = s
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x0 - b[0]), (dx, b[2] - x0), (-dy, y0 - b[1]), (dy, b[3] - y0)):
        if p == 0:
            if q < 0:
                return False
        else:
            r = q / p
            if p < 0:
                t0 = max(t0, r)
            else:
                t1 = min(t1, r)
            if t0 > t1:
                return False
    return True


def trait_dans_boite(t: Trait, b) -> bool:
    b = _reduite(b)
    if t.boite[2] < b[0] or t.boite[0] > b[2] or t.boite[3] < b[1] or t.boite[1] > b[3]:
        return False
    return any(segment_dans_boite(s, b) for s in t.segments)


def conflits(e: Elements) -> list[Conflit]:
    """Paires texte/texte qui se chevauchent et textes qu'un trait traverse (un trait par objet)."""
    resultat: list[Conflit] = []
    textes = sorted(e.textes, key=lambda t: (t.boite[0], t.boite[1]))
    for i, a in enumerate(textes):
        for b in textes[i + 1:]:
            if b.boite[0] >= a.boite[2] - MARGE:
                break
            if a.bloc is not None and a.bloc == b.bloc:
                continue
            if boites_se_chevauchent(a.boite, b.boite):
                resultat.append(Conflit(a, autre=b))
    for t in e.textes:
        vus = set()
        for tr in e.traits:
            cle = (tr.type, tr.appareil or tr.id)  # un message par objet touché (un appareil : tous ses symboles)
            if cle in vus:
                continue
            if t.bloc is None and t.type is not None and (tr.type, tr.id) == (t.type, t.id):
                continue  # désignation d'un point, conducteur d'un câble : écrits contre leur propre trait, comme EPLAN
            if trait_dans_boite(tr, t.boite):
                vus.add(cle)
                resultat.append(Conflit(t, trait=tr))
    return resultat


# --- contrôle --------------------------------------------------------------------------------------------


def _nom(t: Texte) -> str:
    contenu = t.texte.strip()
    if t.appareil and not t.appareil.endswith(contenu.split(":")[0] or "\0") and not contenu.startswith(t.appareil):
        return f"{t.appareil} \"{contenu}\""
    return f"\"{contenu}\""


def _cible(t: Texte) -> dict[str, str]:
    if t.type and t.id and t.type not in ("point_appareil",):
        return {"cible": t.id, "cible_type": t.type}
    return {}


def constats_textes(page, sc) -> list[Constat]:
    """Textes qui se chevauchent et textes touchés par un trait sur une page de schéma (`schema.textes`)."""
    if page.type not in TYPES_PAGE or page.contenu:
        return []
    from tableau.db.depot_schemas import cadre, nom_page
    from tableau.schemas.rendu import rendre_page

    k = cadre(page)
    c = []
    for x in conflits(lire_elements(rendre_page(page, sc))):
        t = x.texte
        ou = nom_page(page) + f".{k.chemin((t.boite[0] + t.boite[2]) / 2, (t.boite[1] + t.boite[3]) / 2)}"
        if x.autre is not None:
            m = msg("schema.textes.texte", texte=_nom(t), autre=_nom(x.autre), **_cible(t))
        elif x.trait.type in ("fil", "ligne_liaison"):
            m = msg("schema.textes.liaison", texte=_nom(t), **_cible(t))
        elif x.trait.appareil:
            m = msg("schema.textes.symbole", texte=_nom(t), repere=x.trait.appareil, **_cible(t))
        else:
            m = msg("schema.textes.dessin", texte=_nom(t), **_cible(t))
        c.append(avertissement("schema.textes", m, ou))
    return c


# --- décaler les textes --------------------------------------------------------------------------------------


def _translatee(b, dx, dy):
    return (b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy)


def _nb_conflits(boites, obstacles: Elements, interieur) -> int:
    n = 0
    for b in boites:
        if b[0] < interieur[0] or b[1] < interieur[1] or b[2] > interieur[2] or b[3] > interieur[3]:
            n += 1
        n += sum(1 for t in obstacles.textes if boites_se_chevauchent(b, t.boite))
        n += sum(1 for tr in obstacles.traits if trait_dans_boite(tr, b))
    return n


def _boites_bloc(p, sc, disposition) -> list[tuple[float, float, float, float]]:
    from tableau.schemas.rendu import textes_du_placement

    svg = f'<svg xmlns="http://www.w3.org/2000/svg">{textes_du_placement(p, sc, disposition)}</svg>'
    return [t.boite for t in lire_elements(svg).textes]


def _candidats(p, sc, base: dict[str, Any]) -> list[tuple[float, dict[str, Any], list]]:
    """Places candidates des textes du symbole : (coût du déplacement, disposition, boîtes des textes)."""
    from tableau.schemas.rendu import _est_borne, boite_symbole

    xmin, ymin, xmax, ymax = boite_symbole(p)
    voisins = [((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for b in map(boite_symbole, (q for q in p.page.placements if q is not p))]
    resultat = []
    orientations = [base["vertical"]]
    if _est_borne(p):
        orientations.append(not base["vertical"])
    for vertical in orientations:
        d0 = {**base, "vertical": vertical, "dx": 0.0, "dy": 0.0}
        boites = _boites_bloc(p, sc, d0)
        if not boites:
            continue
        bx0, by0, bx1, by1 = _boite_points([(b[0], b[1]) for b in boites] + [(b[2], b[3]) for b in boites])
        penalite = 0.0 if vertical == base["vertical"] else 4.0
        places = set()
        pas = [0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 8, -8, 10, -10, 12, -12, 15, -15]
        for dy in pas:  # à droite, en glissant vers le bas ou le haut, puis un peu plus loin
            for dx in (0, 1, 2, 3, 5):
                places.add((dx, dy))
        gauche = round(xmin - 1.5 - bx1, 2)
        for dy in pas:
            places.add((gauche, dy))
        for dx in (0, round(xmin - bx0, 2), round((xmin + xmax) / 2 - (bx0 + bx1) / 2, 2), gauche):
            for marge in (1, 2.5, 4):
                places.add((dx, round(ymin - marge - by1, 2)))  # au-dessus
                places.add((dx, round(ymax + marge - by0, 2)))  # au-dessous
        centre = ((xmin + xmax) / 2, (ymin + ymax) / 2)
        for dx, dy in places:
            cout = abs(dx) + abs(dy) + penalite
            if base["court"]:  # `:2` seul : plus près de son symbole que d'un autre, sinon on le lirait pour son voisin
                cx, cy = (bx0 + bx1) / 2 + dx, (by0 + by1) / 2 + dy
                propre = math.hypot(cx - centre[0], cy - centre[1])
                if any(math.hypot(cx - v[0], cy - v[1]) < propre for v in voisins):
                    cout += 20
            resultat.append((cout, {**d0, "dx": float(dx), "dy": float(dy)}, [_translatee(b, dx, dy) for b in boites]))
    resultat.sort(key=lambda r: r[0])
    return resultat


def decaler_textes(session, page, sc, ids: set | None = None) -> list:
    """Replace les textes de fonction en conflit des symboles placés de la page (ou de `ids` seulement). Rend les
    symboles dont les textes ont bougé ; ceux qu'aucune place ne libère restent où ils sont."""
    from tableau.db.depot_schemas import cadre
    from tableau.schemas.rendu import disposition_textes, rendre_page

    if page.type not in TYPES_PAGE:
        return []
    e = lire_elements(rendre_page(page, sc))
    par_id = {str(p.id): p for p in page.placements}
    en_conflit = set()
    for x in conflits(e):
        for t in (x.texte, x.autre):
            if t is not None and t.bloc in par_id:
                en_conflit.add(t.bloc)
    if ids is not None:
        en_conflit &= {str(i) for i in ids}
    if not en_conflit:
        return []
    k = cadre(page)
    interieur = (k.x0, k.y0, k.x1, k.y_cartouche)
    obstacles = Elements([t for t in e.textes if t.bloc not in en_conflit], list(e.traits))
    a_deplacer = sorted((par_id[i] for i in en_conflit), key=lambda p: (p.y, p.x))
    bouges = []
    for p in a_deplacer:
        actuelle = disposition_textes(p)
        textes = dict(p.textes or {})
        # place par défaut : sans décalage, orientation du standard (borne) ou horizontale
        defaut = {**disposition_textes(p, {c: v for c, v in textes.items() if c not in ("dx", "dy", "vertical")}), "dx": 0.0, "dy": 0.0}
        boites_actuelles = _boites_bloc(p, sc, actuelle)
        meilleur = (_nb_conflits(boites_actuelles, obstacles, interieur), 0.0, actuelle, boites_actuelles)
        if meilleur[0]:
            for cout, d, boites in _candidats(p, sc, defaut):
                n = _nb_conflits(boites, obstacles, interieur)
                if (n, cout) < meilleur[:2]:
                    meilleur = (n, cout, d, boites)
                    if n == 0:
                        break
        n, _, d, boites = meilleur
        if d is not actuelle:
            nouveaux = {c: v for c, v in textes.items() if c not in ("dx", "dy", "vertical")}
            if d["dx"]:
                nouveaux["dx"] = f"{round(d['dx'], 2):g}"
            if d["dy"]:
                nouveaux["dy"] = f"{round(d['dy'], 2):g}"
            if d["vertical"] != defaut["vertical"]:
                nouveaux["vertical"] = "oui" if d["vertical"] else "non"
            if nouveaux != textes:
                p.textes = nouveaux
                bouges.append(p)
        obstacles.textes += [Texte("", b, "placement", str(p.id), None, str(p.id)) for b in boites]
    session.flush()
    return bouges


REGLAGES = ("article", "vertical", "dx", "dy", "proprietes", "position", "alignement")
"""Réglages des textes d'un symbole placé (`PlacementSymbole.textes`)."""


def regler_textes(session, placement, reglages: dict[str, Any]) -> None:
    """Change la disposition des textes de la fonction d'un symbole placé : `article`, `vertical` (oui, non ou
    `None` : le réglage du standard), `dx`, `dy` (mm ; `None` ou 0 : place par défaut), et le bloc de propriétés
    (onglet « Anzeige » d'EPLAN) : `proprietes` (liste ordonnée ou texte `repere;libelle;prop.U` ; liste vide : aucune ;
    `None` : celles du standard), `position` (`droite`, `gauche`, `haut`, `bas`) et `alignement` (`gauche`, `centre`,
    `droite`), `None` : le standard. Les valeurs sont gardées en texte (export XML)."""
    from tableau.db.depot import ErreurDepot
    from tableau.schemas.rendu import SEPARATEUR_PROPRIETES
    from tableau.standard.schema import ALIGNEMENTS_BLOC, POSITIONS_BLOC, PROPRIETES_AFFICHABLES, propriete_affichable

    if not isinstance(reglages, dict) or any(k not in REGLAGES for k in reglages):
        raise ErreurDepot(msg("refus.textes.reglages", liste=", ".join(REGLAGES)))
    textes = dict(placement.textes or {})
    for k, v in reglages.items():
        if k == "proprietes" and v is not None:
            brute = v.split(SEPARATEUR_PROPRIETES) if isinstance(v, str) else v if isinstance(v, list) else [None]
            liste = [x.strip() if isinstance(x, str) else x for x in brute if not isinstance(x, str) or x.strip()]
            if any(not isinstance(x, str) or not propriete_affichable(x) for x in liste) or len(set(liste)) != len(liste):
                raise ErreurDepot(msg("refus.textes.proprietes", liste=", ".join(PROPRIETES_AFFICHABLES)))
            textes[k] = SEPARATEUR_PROPRIETES.join(liste) or "-"
        elif k in ("position", "alignement") and v not in (None, ""):
            admis = POSITIONS_BLOC if k == "position" else ALIGNEMENTS_BLOC
            if v not in admis:
                raise ErreurDepot(msg("refus.textes.valeur", nom=k, liste=", ".join(admis)))
            textes[k] = v
        elif v is None or v == "" or (k in ("dx", "dy") and v == 0):
            textes.pop(k, None)
        elif k in ("dx", "dy"):
            try:
                n = float(v)
            except (TypeError, ValueError):
                raise ErreurDepot(msg("refus.textes.nombre", nom=k)) from None
            if not math.isfinite(n) or abs(n) > 500:
                raise ErreurDepot(msg("refus.textes.nombre", nom=k))
            textes[k] = f"{round(n, 2):g}"
        else:
            textes[k] = "oui" if v is True or str(v).lower() in ("oui", "true", "1") else "non"
    if textes != (placement.textes or {}):
        placement.textes = textes
        session.flush()


__all__ = ["Conflit", "Elements", "REGLAGES", "TYPES_PAGE", "conflits", "constats_textes", "decaler_textes", "lire_elements",
           "regler_textes"]
