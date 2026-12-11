"""Autoconnecting (comme EPLAN) : une liaison naît entre deux points de connexion alignés
et face à face, sans autre point entre eux.

Un point a une position et une direction (le côté d'où part sa liaison). Sur une même
horizontale, un point « droite » se relie au premier point rencontré à sa droite si celui-ci
regarde vers la « gauche » ; de même à la verticale (« bas » puis « haut », y vers le bas).
Un point tourné vers une autre direction ne bloque pas une ligne qui le croise. Les repères d'alignement de
l'éditeur (`editeur/aimant_schema.js`, `partenaire`) annoncent la même règle pendant la pose, comparés par les tests.

Une **ligne de liaison dessinée** (« Verbindung zeichnen » d'EPLAN) relie en plus deux points qui ne sont pas
forcément alignés (`relier_lignes`) : chaque bout doit être posé sur un point de connexion ; le segment qu'elle
donne peut être oblique, ou **coudé** (sommets intermédiaires : le segment de la liaison garde ses coudes pour le
rendu et pour poser un point de définition sur n'importe quel tronçon).

Un **point de coupure** (« Verbindung unterbrechen » d'EPLAN, `coupures` de `relier`) posé entre deux points que
l'autoconnecting relierait supprime cette liaison : les deux points restent ouverts. Il ne touche pas aux lignes de
liaison dessinées (tracées à la main, elles relient toujours leurs deux bouts).
"""

from __future__ import annotations

import math
from collections.abc import Hashable, Iterable
from dataclasses import dataclass

TOLERANCE = 0.01


@dataclass(frozen=True, slots=True)
class PointGraphique:
    id: Hashable
    x: float
    y: float
    direction: str
    """`haut`, `bas`, `gauche` ou `droite`."""


@dataclass(frozen=True, slots=True)
class Segment:
    a: Hashable
    b: Hashable
    x1: float
    y1: float
    x2: float
    y2: float
    ligne: Hashable | None = None
    """Ligne de liaison dessinée dont vient le segment (sinon : autoconnecting)."""
    coudes: tuple[tuple[float, float], ...] = ()
    """Ligne de liaison coudée : sommets entre (x1, y1) et (x2, y2)."""

    @property
    def sommets(self) -> list[tuple[float, float]]:
        return [(self.x1, self.y1), *self.coudes, (self.x2, self.y2)]

    @property
    def milieu(self) -> tuple[float, float]:
        """Milieu du tronçon le plus long (là où la numérotation pose le numéro)."""
        s = self.sommets
        a, b = max(zip(s, s[1:]), key=lambda ab: math.hypot(ab[1][0] - ab[0][0], ab[1][1] - ab[0][1]))
        return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2

    def contient(self, x: float, y: float, tolerance: float = 0.5) -> bool:
        """Le point (x, y) est-il sur le segment (sur l'un de ses tronçons, à `tolerance` mm près) ?"""
        s = self.sommets
        return any(_sur_troncon(a, b, x, y, tolerance) for a, b in zip(s, s[1:]))


def _sur_troncon(a: tuple[float, float], b: tuple[float, float], x: float, y: float, tolerance: float) -> bool:
    (x1, y1), (x2, y2) = a, b
    if abs(y1 - y2) < TOLERANCE and abs(x1 - x2) >= TOLERANCE:  # horizontal
        return abs(y - y1) <= tolerance and min(x1, x2) - tolerance <= x <= max(x1, x2) + tolerance
    if abs(x1 - x2) < TOLERANCE:  # vertical (ou réduit à un point)
        return abs(x - x1) <= tolerance and min(y1, y2) - tolerance <= y <= max(y1, y2) + tolerance
    # oblique (ligne dessinée) : distance au segment
    dx, dy = x2 - x1, y2 - y1
    k = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - (x1 + k * dx), y - (y1 + k * dy)) <= tolerance


def _cle(v: float) -> float:
    return round(v, 2)


def coupe(segment: Segment, coupures: Iterable[tuple[float, float]], tolerance: float = 0.5) -> bool:
    """Un point de coupure est-il posé sur le segment, entre ses deux bouts (pas sur un bout) ?"""
    for x, y in coupures:
        if not segment.contient(x, y, tolerance):
            continue
        if math.hypot(x - segment.x1, y - segment.y1) > TOLERANCE and math.hypot(x - segment.x2, y - segment.y2) > TOLERANCE:
            return True
    return False


def relier(points: Iterable[PointGraphique], coupures: Iterable[tuple[float, float]] = ()) -> list[Segment]:
    """Liaisons de l'autoconnecting ; celles où est posé un point de coupure (`coupures` : positions) n'en sont pas."""
    points = list(points)
    coupures = list(coupures)
    segments: list[Segment] = []
    lignes: dict[float, list[PointGraphique]] = {}
    colonnes: dict[float, list[PointGraphique]] = {}
    for p in points:
        if p.direction in ("gauche", "droite"):
            lignes.setdefault(_cle(p.y), []).append(p)
        else:
            colonnes.setdefault(_cle(p.x), []).append(p)
    for groupe in lignes.values():
        groupe.sort(key=lambda p: (p.x, p.direction == "droite"))  # points confondus : celui qui regarde à gauche d'abord
        for p, q in zip(groupe, groupe[1:]):
            if p.direction == "droite" and q.direction == "gauche" and q.x - p.x > TOLERANCE:
                segments.append(Segment(p.id, q.id, p.x, p.y, q.x, q.y))
    for groupe in colonnes.values():
        groupe.sort(key=lambda p: (p.y, p.direction == "bas"))  # points confondus : celui qui regarde en haut d'abord
        for p, q in zip(groupe, groupe[1:]):
            if p.direction == "bas" and q.direction == "haut" and q.y - p.y > TOLERANCE:
                segments.append(Segment(p.id, q.id, p.x, p.y, q.x, q.y))
    if coupures:
        segments = [s for s in segments if not coupe(s, coupures)]
    return segments


def point_sous(points: Iterable[PointGraphique], x: float, y: float, vers: tuple[float, float] | None = None,
               tolerance: float = 0.01) -> PointGraphique | None:
    """Point de connexion posé en (x, y). Plusieurs points confondus (les bras d'un symbole de liaison) :
    celui dont la direction regarde le mieux vers `vers` (l'autre bout de la ligne)."""
    ici = [p for p in points if abs(p.x - x) <= tolerance and abs(p.y - y) <= tolerance]
    if not ici:
        return None
    if vers is None or len(ici) == 1:
        return ici[0]
    vecteurs = {"droite": (1, 0), "gauche": (-1, 0), "bas": (0, 1), "haut": (0, -1)}
    dx, dy = vers[0] - x, vers[1] - y
    return max(ici, key=lambda p: vecteurs.get(p.direction, (0, 0))[0] * dx + vecteurs.get(p.direction, (0, 0))[1] * dy)


def relier_lignes(points: Iterable[PointGraphique], lignes: Iterable[tuple],
                  deja: Iterable[Segment] = ()) -> tuple[list[Segment], list[tuple[Hashable, list[int]]]]:
    """Segments des lignes de liaison dessinées `(id, x1, y1, x2, y2[, coudes])` dont les deux bouts sont sur un point de
    connexion, et lignes dont un bout (1 ou 2) n'est sur aucun point. Une ligne qui double une liaison de
    l'autoconnecting (`deja`, mêmes deux points) n'en crée pas une seconde."""
    points = list(points)
    paires = {frozenset((s.a, s.b)) for s in deja}
    segments: list[Segment] = []
    libres: list[tuple[Hashable, list[int]]] = []
    for lid, x1, y1, x2, y2, *reste in lignes:
        coudes = tuple((float(cx), float(cy)) for cx, cy in (reste[0] if reste else None) or ())
        vers1, vers2 = (coudes[0], coudes[-1]) if coudes else ((x2, y2), (x1, y1))
        a, b = point_sous(points, x1, y1, vers1), point_sous(points, x2, y2, vers2)
        manque = [n for n, q in ((1, a), (2, b)) if q is None]
        if manque:
            libres.append((lid, manque))
            continue
        if a.id == b.id or frozenset((a.id, b.id)) in paires:
            continue
        paires.add(frozenset((a.id, b.id)))
        segments.append(Segment(a.id, b.id, a.x, a.y, b.x, b.y, lid, coudes))
    return segments, libres


def points_traverses_polyligne(points: Iterable[PointGraphique], sommets: list[tuple[float, float]],
                               tolerance: float = 0.05) -> list[PointGraphique]:
    """Points traversés par une ligne coudée, tronçon par tronçon (un coude posé sur un point compte aussi)."""
    points = list(points)
    sur: list[PointGraphique] = []
    for (ax, ay), (bx, by) in zip(sommets, sommets[1:]):
        sur += [p for p in points_traverses(points, ax, ay, bx, by, tolerance) if p not in sur]
    for cx, cy in sommets[1:-1]:
        sur += [p for p in points if math.hypot(p.x - cx, p.y - cy) <= tolerance and p not in sur]
    return sur


def points_traverses(points: Iterable[PointGraphique], x1: float, y1: float, x2: float, y2: float,
                     tolerance: float = 0.05) -> list[PointGraphique]:
    """Points de connexion sur lesquels passe la ligne (x1, y1) → (x2, y2) entre ses deux bouts, sans y aboutir :
    la ligne ne les raccorde pas (seuls ses bouts relient), ce que le dessinateur ne voit pas (recette n° 2)."""
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 == 0:
        return []
    sur = []
    for p in points:
        if math.hypot(p.x - x1, p.y - y1) <= tolerance or math.hypot(p.x - x2, p.y - y2) <= tolerance:
            continue
        k = ((p.x - x1) * dx + (p.y - y1) * dy) / l2
        if 0 < k < 1 and math.hypot(p.x - (x1 + k * dx), p.y - (y1 + k * dy)) <= tolerance:
            sur.append(p)
    return sorted(sur, key=lambda p: (p.x - x1) * dx + (p.y - y1) * dy)


def segment_sous(segments: Iterable[Segment], x: float, y: float) -> Segment | None:
    """Segment qui passe par (x, y) : là où se pose un point de définition."""
    return next((s for s in segments if s.contient(x, y)), None)
