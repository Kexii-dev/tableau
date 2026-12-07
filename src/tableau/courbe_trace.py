"""Courbe d'un tracé dessiné (Pro Panel, suite : routage) : comme la courbe d'une connexion « frei verlegt » d'EPLAN Pro
Panel, qui passe par ses points de contrôle et dont on règle, à chaque point, la **courbure** ([Home] et [End]) et la
**pente** de la tangente ([Tab], [Maj] + [Tab]).

Le tracé va du raccordement de départ aux points de passage puis au raccordement d'arrivée. À chaque point de passage,
deux réglages : `tension` (0 : coin vif, le tracé reste une polyligne ; 1 : courbe lisse de type Catmull-Rom ; jusqu'à
2 : plus ronde) et `angle` (degrés : la tangente tournée autour de la normale du plan du coude, de ±90° au plus). Chaque
tronçon d'un point au suivant est une courbe de Bézier cubique : ses poignées partent des points dans la direction de
leur tangente, longues de `tension` × longueur du tronçon / 3 ; un tronçon entre deux coins vifs reste droit.

**Alignement tangentiel** (« Kurvenverlauf tangential ausrichten » d'EPLAN) : un point peut porter une direction
`aligne` (vecteur, l'arête ou l'axe d'un objet) ; la tangente de la courbe y est cette direction (l'angle n'y joue
plus), avec une tension de 1 par défaut.

**Départ tangent au raccordement** (comme EPLAN, qui aligne d'abord la courbe tangentiellement à la direction du point
de raccordement) : chaque raccordement peut donner sa direction de sortie (`sens` : vers le haut, le bas, un côté, ou
la face de l'appareil) ; le fil en part dans cette direction (tension `TENSION_RACCORDEMENT`) et arrive de même au
raccordement d'arrivée. Sans direction connue (entrée de câble), le fil part droit vers le premier point. Un **bout
aligné sur une arête** (EPLAN aligne aussi le bout de la courbe : le bout, puis l'arête) remplace la direction de son
raccordement (`sens_effectif`).

Le même calcul est fait dans l'éditeur (`editeur/courbe_trace.js`, pour l'aperçu pendant le dessin) : les deux doivent
rester identiques (`tests/test_pro_panel_routage_courbes.py` les compare)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

_V = tuple[float, float, float]

TENSION_MAX = 2.0
ANGLE_MAX = 90.0
PAS_LONGUEUR = 200
"""Subdivisions d'un tronçon courbe pour sa longueur (somme des cordes : écart < 0,01 mm sur un tronçon d'un mètre)."""
TENSION_RACCORDEMENT = 1.0
"""Tension de la courbe à un raccordement dont la direction de sortie est connue."""
PAS_COURBURE = 64
"""Échantillons d'un tronçon courbe où son rayon de courbure est mesuré."""


def _moins(a: _V, b: _V) -> _V:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _plus(a: _V, b: _V, k: float = 1.0) -> _V:
    return (a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2])


def _norme(a: _V) -> float:
    return math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)


def _vectoriel(a: _V, b: _V) -> _V:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unitaire(a: _V) -> _V | None:
    n = _norme(a)
    return None if n < 1e-9 else (a[0] / n, a[1] / n, a[2] / n)


def _tourner(v: _V, axe: _V, angle: float) -> _V:
    """Rotation de Rodrigues de `v` autour de l'axe unitaire `axe` (radians)."""
    c, s = math.cos(angle), math.sin(angle)
    x = _vectoriel(axe, v)
    k = (axe[0] * v[0] + axe[1] * v[1] + axe[2] * v[2]) * (1 - c)
    return (v[0] * c + x[0] * s + axe[0] * k, v[1] * c + x[1] * s + axe[1] * k, v[2] * c + x[2] * s + axe[2] * k)


def sens_effectif(sens, depart=None, arrivee=None) -> tuple[_V | None, _V | None] | None:
    """Directions de sortie des deux raccordements, après l'alignement des bouts sur une arête : `depart`, `arrivee`
    (directions orientées dans le sens du tracé, None : celle du raccordement) ; au départ, le fil sort dans la
    direction de l'arête ; à l'arrivée, il y entre (sa direction de sortie est l'opposée)."""
    a, b = tuple(sens)[:2] if sens else (None, None)
    if depart:
        a = tuple(float(c) for c in depart)
    if arrivee:
        b = tuple(-float(c) + 0.0 for c in arrivee)
    return (a, b) if (a or b) else None


def borner(tension: float | None, angle: float | None) -> tuple[float, float]:
    """Réglages d'un point ramenés à leurs bornes (tension 0…2, angle −90…90°)."""
    t = min(TENSION_MAX, max(0.0, float(tension or 0)))
    a = min(ANGLE_MAX, max(-ANGLE_MAX, float(angle or 0)))
    return round(t, 3), round(a, 1)


def tangente(prec: _V, p: _V, suiv: _V, angle: float = 0.0) -> _V:
    """Tangente unitaire de la courbe au point `p` : la direction du point d'avant au point d'après (Catmull-Rom),
    tournée de `angle` degrés autour de la normale du plan du coude (à défaut, de la normale à la plaque)."""
    t = _unitaire(_moins(suiv, prec)) or _unitaire(_moins(suiv, p)) or _unitaire(_moins(p, prec)) or (1.0, 0.0, 0.0)
    if not angle:
        return t
    axe = _unitaire(_vectoriel(_moins(p, prec), _moins(suiv, p))) or _unitaire(_vectoriel((0.0, 0.0, 1.0), t)) \
        or (0.0, 1.0, 0.0)
    return _tourner(t, axe, math.radians(angle))


@dataclass
class Courbe:
    """Courbe d'un tracé : ses tronçons (points de Bézier ; deux points pour un tronçon droit)."""

    noeuds: list[_V]
    troncons: list[list[_V]] = field(default_factory=list)

    @property
    def courbe(self) -> bool:
        """Au moins un tronçon courbe ?"""
        return any(len(x) == 4 for x in self.troncons)


def construire(noeuds: list[_V], reglages: list[tuple | None], sens: tuple[_V | None, _V | None] | None = None) -> Courbe:
    """Courbe par les `noeuds` (raccordement, points de passage, raccordement) ; `reglages` : (tension, angle) ou
    (tension, angle, aligne) de chaque point de passage (None : coin vif), dans l'ordre (un de moins que les nœuds, de
    chaque côté) ; `sens` : direction de sortie de chacun des deux raccordements (None : inconnue, départ droit)."""
    n = len(noeuds)
    tensions = [0.0] * n
    angles = [0.0] * n
    alignes: list[_V | None] = [None] * n
    for i, r in enumerate(reglages[: max(0, n - 2)], start=1):
        if r:
            tensions[i], angles[i] = borner(r[0], r[1])
            if len(r) > 2 and r[2] and (u := _unitaire(tuple(float(c) for c in r[2]))):  # type: ignore[arg-type]
                alignes[i] = u
                tensions[i] = tensions[i] or 1.0
    tangentes: list[_V | None] = [None] * n
    for i in range(1, n - 1):
        if alignes[i]:
            tangentes[i] = alignes[i]
        elif tensions[i] > 0:
            tangentes[i] = tangente(noeuds[i - 1], noeuds[i], noeuds[i + 1], angles[i])
    if sens and n >= 2:  # aux raccordements : le fil sort dans la direction du point (et y entre à l'arrivée)
        for i, v, signe in ((0, sens[0], 1.0), (n - 1, sens[1], -1.0)):
            if v and (u := _unitaire(tuple(float(c) for c in v))):  # type: ignore[arg-type]
                tangentes[i] = (signe * u[0], signe * u[1], signe * u[2])
                tensions[i] = TENSION_RACCORDEMENT
    c = Courbe(list(noeuds))
    for i in range(n - 1):
        a, b = noeuds[i], noeuds[i + 1]
        if tensions[i] == 0 and tensions[i + 1] == 0:
            c.troncons.append([a, b])
            continue
        long_ = _norme(_moins(b, a))
        b1 = _plus(a, tangentes[i], tensions[i] * long_ / 3) if tangentes[i] else a
        b2 = _plus(b, tangentes[i + 1], -tensions[i + 1] * long_ / 3) if tangentes[i + 1] else b
        c.troncons.append([a, b1, b2, b])
    return c


def _bezier(q: list[_V], t: float) -> _V:
    u = 1 - t
    k = (u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t)
    return tuple(sum(k[j] * q[j][i] for j in range(4)) for i in range(3))  # type: ignore[return-value]


def _derivees(q: list[_V], t: float) -> tuple[_V, _V]:
    u = 1 - t
    d1 = tuple(3 * u * u * (q[1][i] - q[0][i]) + 6 * u * t * (q[2][i] - q[1][i]) + 3 * t * t * (q[3][i] - q[2][i])
               for i in range(3))
    d2 = tuple(6 * u * (q[2][i] - 2 * q[1][i] + q[0][i]) + 6 * t * (q[3][i] - 2 * q[2][i] + q[1][i]) for i in range(3))
    return d1, d2  # type: ignore[return-value]


def pas_affichage(q: list[_V]) -> int:
    """Nombre de segments qui dessinent un tronçon courbe : un tous les 4 mm environ, 8 à 48."""
    return max(8, min(48, math.ceil(_norme(_moins(q[3], q[0])) / 4)))


def points(c: Courbe) -> list[_V]:
    """Polyligne qui dessine la courbe (visionneuse 3D, glTF, page d'implantation) : les tronçons droits tels quels, les
    tronçons courbes échantillonnés."""
    sortie: list[_V] = [c.noeuds[0]] if c.noeuds else []
    for q in c.troncons:
        if len(q) == 2:
            sortie.append(q[1])
            continue
        n = pas_affichage(q)
        sortie += [_bezier(q, k / n) for k in range(1, n + 1)]
    return sortie


def longueur_troncon(q: list[_V]) -> float:
    if len(q) == 2:
        return _norme(_moins(q[1], q[0]))
    pts = [_bezier(q, k / PAS_LONGUEUR) for k in range(PAS_LONGUEUR + 1)]
    return sum(_norme(_moins(b, a)) for a, b in zip(pts, pts[1:]))


def longueur(c: Courbe) -> float:
    """Longueur réelle de la courbe (mm)."""
    return sum(longueur_troncon(q) for q in c.troncons)


def rayon_minimal(q: list[_V]) -> float | None:
    """Plus petit rayon de courbure d'un tronçon courbe (mm ; None : tronçon droit)."""
    if len(q) == 2:
        return None
    meilleur = math.inf
    for k in range(PAS_COURBURE + 1):
        d1, d2 = _derivees(q, k / PAS_COURBURE)
        v = _norme(d1)
        if v < 1e-6:
            continue
        kappa = _norme(_vectoriel(d1, d2)) / v ** 3
        if kappa > 1e-12:
            meilleur = min(meilleur, 1 / kappa)
    return None if meilleur == math.inf else meilleur


def rayons_aux_points(c: Courbe) -> dict[int, float]:
    """Rayon de courbure minimal autour de chaque point courbe (rang dans les nœuds : 0 pour le raccordement de départ
    quand le fil en part tangent, 1 pour le premier point de passage, le dernier rang pour le raccordement
    d'arrivée) : le plus petit des tronçons qui le bordent."""
    sortie: dict[int, float] = {}
    for i in range(len(c.noeuds)):
        bords = [c.troncons[j] for j in (i - 1, i) if 0 <= j < len(c.troncons) and len(c.troncons[j]) == 4
                 and c.troncons[j][1 if j == i else 2] != c.noeuds[i]]
        rs = [r for q in bords if (r := rayon_minimal(q)) is not None]
        if rs:
            sortie[i] = min(rs)
    return sortie


MARGE_COLLISION = 1.0
"""Un segment qui frôle un objet (à moins de cette marge de sa surface, en mm) ne le traverse pas : un fil part de la
face d'un appareil et longe les objets."""


def traverse(u: _V, v: _V, mini: _V, maxi: _V, marge: float = MARGE_COLLISION) -> bool:
    """Le segment `u` → `v` entre-t-il dans le pavé (`mini`, `maxi`) réduit de `marge` de chaque côté ? (méthode des
    tranches : l'intervalle de paramètre du segment dans chaque tranche, intersecté)."""
    t0, t1 = 0.0, 1.0
    for k in range(3):
        a, b = mini[k] + marge, maxi[k] - marge
        if a >= b:
            return False
        d = v[k] - u[k]
        if abs(d) < 1e-12:
            if not a < u[k] < b:
                return False
            continue
        ta, tb = (a - u[k]) / d, (b - u[k]) / d
        if ta > tb:
            ta, tb = tb, ta
        t0, t1 = max(t0, ta), min(t1, tb)
        if t0 >= t1:
            return False
    return True


MARGE_RACCORDEMENT = 5.0
"""Marge de l'appareil (ou de la borne) qui porte un raccordement du fil : le fil part de sa face, et la courbe qui en
sort dans la direction du raccordement peut en écorner le bord (quelques dixièmes à quelques mm, selon la courbure) ;
ce n'est pas une traversée. Une courbe qui repasse au travers de son propre appareil va plus loin et reste signalée."""


def _porte(p: _V, mini: _V, maxi: _V, tolerance: float = 0.5) -> bool:
    return all(mini[k] - tolerance <= p[k] <= maxi[k] + tolerance for k in range(3))


def collisions(pts: list[_V], boites: list[tuple[_V, _V]], marge: float = MARGE_COLLISION) -> list[int]:
    """Rangs des pavés que traverse la polyligne `pts` (la courbe d'un tracé dessiné échantillonnée par `points`, du
    raccordement de départ à celui d'arrivée), dans l'ordre du tracé : la vérification de collision d'EPLAN Pro Panel,
    pour un fil qui passe au travers d'un appareil. Le pavé qui porte un bout du fil a la marge `MARGE_RACCORDEMENT`
    (au plus le quart de sa plus petite dimension)."""
    marges = []
    for mini, maxi in boites:
        bout = bool(pts) and (_porte(pts[0], mini, maxi) or _porte(pts[-1], mini, maxi))
        marges.append(max(marge, min(MARGE_RACCORDEMENT, min(maxi[k] - mini[k] for k in range(3)) / 4)) if bout else marge)
    sortie: list[int] = []
    for u, v in zip(pts, pts[1:]):
        for i, (mini, maxi) in enumerate(boites):
            if i not in sortie and traverse(u, v, mini, maxi, marges[i]):
                sortie.append(i)
    return sortie


__all__ = ["ANGLE_MAX", "MARGE_COLLISION", "MARGE_RACCORDEMENT", "TENSION_MAX", "TENSION_RACCORDEMENT", "Courbe", "borner", "collisions", "construire", "longueur",
           "points", "rayon_minimal", "rayons_aux_points", "tangente", "traverse"]
