"""Géométrie des folios : format, cadre, grille (colonnes et lignes), transformation des symboles
et variantes de symbole A à H (comme EPLAN).

Unités : millimètres ; origine en haut à gauche, y vers le bas. La zone de dessin est
le cadre moins la bande du cartouche ; la grille la découpe en colonnes et en lignes
égales, dont les libellés viennent du gabarit de cartouche du standard.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

FORMATS = {"A4": (297.0, 210.0), "A3": (420.0, 297.0), "A2": (594.0, 420.0), "A1": (841.0, 594.0), "A0": (1189.0, 841.0)}
MARGE = 10.0
HAUTEUR_CARTOUCHE = 30.0
PAS_GRILLE = 2.5


@dataclass(frozen=True, slots=True)
class Cadre:
    largeur: float
    hauteur: float
    colonnes: tuple[str, ...]
    lignes: tuple[str, ...]
    horizontal: bool = False
    """Sens de report horizontal (« Berichtsrichtung » du cadre d'EPLAN, d'ordinaire celui d'un cadre NFPA) : les
    **chemins** (« Pfade ») sont les lignes du cadre, au lieu de ses colonnes (vertical : IEC, GOST)."""

    @classmethod
    def depuis_gabarit(cls, format_: str, orientation: str, colonnes, lignes, horizontal: bool = False) -> Cadre:
        w, h = FORMATS[format_]
        if orientation == "portrait":
            w, h = h, w
        return cls(w, h, tuple(colonnes), tuple(lignes), horizontal)

    @property
    def x0(self) -> float:
        return MARGE

    @property
    def x1(self) -> float:
        return self.largeur - MARGE

    @property
    def y0(self) -> float:
        return MARGE

    @property
    def y_cartouche(self) -> float:
        return self.hauteur - MARGE - HAUTEUR_CARTOUCHE

    @property
    def y1(self) -> float:
        return self.hauteur - MARGE

    def largeur_colonne(self) -> float:
        return (self.x1 - self.x0) / len(self.colonnes)

    def hauteur_ligne(self) -> float:
        return (self.y_cartouche - self.y0) / len(self.lignes)

    def colonne(self, x: float) -> str:
        i = int((x - self.x0) // self.largeur_colonne())
        return self.colonnes[min(max(i, 0), len(self.colonnes) - 1)]

    def ligne(self, y: float) -> str:
        i = int((y - self.y0) // self.hauteur_ligne())
        return self.lignes[min(max(i, 0), len(self.lignes) - 1)]

    def chemin(self, x: float, y: float | None = None) -> str:
        """Chemin du point (« Pfad » d'EPLAN), ce que donnent les renvois croisés (`page.chemin`), les jetons de
        repère et les lieux des messages : sa colonne en sens de report vertical (IEC, GOST), sa **ligne** en sens
        horizontal (NFPA). Sans `y` en sens horizontal : la première ligne."""
        if self.horizontal:
            return self.ligne(self.y0 if y is None else y)
        return self.colonne(x)

    def hors_cadre(self, x: float, y: float | None = None) -> bool:
        """Point hors du cadre (« ausserhalb des Plotrahmens » d'EPLAN) : son renvoi n'a pas de colonne."""
        return not (self.x0 - 1e-6 <= x <= self.x1 + 1e-6) or (y is not None and not (self.y0 - 1e-6 <= y <= self.y1 + 1e-6))

    def dans_zone(self, x: float, y: float) -> bool:
        return self.x0 <= x <= self.x1 and self.y0 <= y <= self.y_cartouche


def aligner(v: float, pas: float = PAS_GRILLE) -> float:
    return round(round(v / pas) * pas, 4)


def transformer(px: float, py: float, x: float, y: float, rotation: int = 0, miroir: bool = False) -> tuple[float, float]:
    """Position absolue d'un point du symbole (px, py) placé en (x, y), tourné puis miroir."""
    if miroir:
        px = -px
    match rotation % 360:
        case 90:
            px, py = -py, px
        case 180:
            px, py = -px, -py
        case 270:
            px, py = py, -px
    return round(x + px, 4), round(y + py, 4)


DIRECTIONS = ("haut", "droite", "bas", "gauche")


def direction(d: str, rotation: int = 0, miroir: bool = False) -> str:
    if miroir and d in ("gauche", "droite"):
        d = "droite" if d == "gauche" else "gauche"
    return DIRECTIONS[(DIRECTIONS.index(d) + (rotation % 360) // 90) % 4]


def transform_svg(x: float, y: float, rotation: int = 0, miroir: bool = False) -> str:
    t = f"translate({x:g} {y:g})"
    if rotation:
        t += f" rotate({rotation})"
    if miroir:
        t += " scale(-1 1)"
    return t


# --- variantes de symbole A à H (comme EPLAN) ----------------------------------------------------
#
# EPLAN nomme les huit orientations d'un symbole : A à D tournées de 0, 90, 180 et 270°, E à H les mêmes
# retournées en miroir. Le miroir se fait autour de l'axe Y du symbole (la gauche devient la droite), puis
# la rotation s'applique, comme `transformer`. EPLAN compte ses angles dans le sens trigonométrique
# (y vers le haut) : la variante B est le symbole A tourné d'un quart de tour vers la gauche, son haut
# passant à gauche. La rotation stockée ici est celle du SVG (y vers le bas, sens horaire à l'écran) :
# la variante B est donc `rotation=270`, la variante D `rotation=90`.
#
# La variante n'est pas stockée : elle se lit de (rotation, miroir), dont elle est une bijection. C'est
# l'unique table de correspondance du noyau.

VARIANTES: dict[str, tuple[int, bool]] = {
    "A": (0, False), "B": (270, False), "C": (180, False), "D": (90, False),
    "E": (0, True), "F": (270, True), "G": (180, True), "H": (90, True),
}
"""Variante → (rotation stockée, miroir)."""
LETTRES_VARIANTES = tuple(VARIANTES)
VARIANTES_SANS_MIROIR = LETTRES_VARIANTES[:4]
ANCIENNES_VARIANTES = ("rotation_90", "rotation_180", "rotation_270", "miroir")
"""Ancienne déclaration des variantes d'un symbole : la rotation était toujours admise, `miroir` admettait
le miroir (E à H). Toujours lue, pour les bibliothèques existantes."""
_PAR_ORIENTATION = {v: k for k, v in VARIANTES.items()}


def variante(rotation: int = 0, miroir: bool = False) -> str:
    """Lettre de la variante d'un symbole tourné de `rotation` (0, 90, 180, 270) et retourné ou non."""
    cle = (int(rotation) % 360, bool(miroir))
    if cle not in _PAR_ORIENTATION:
        raise ValueError(f"rotation {rotation} : 0, 90, 180 ou 270 attendus")
    return _PAR_ORIENTATION[cle]


def lire_variante(texte: str) -> str:
    """Lettre de variante saisie (`b` → `B`) ; `ValueError` hors de A à H."""
    v = str(texte or "").strip().upper()
    if v not in VARIANTES:
        raise ValueError(f"variante {texte!r} : {', '.join(LETTRES_VARIANTES)} attendues")
    return v


def orientation(lettre: str) -> tuple[int, bool]:
    """(rotation stockée, miroir) de la variante `lettre`."""
    return VARIANTES[lire_variante(lettre)]


def variantes_admises(declarees: Iterable[str] | None) -> tuple[str, ...]:
    """Variantes qu'un symbole admet, selon sa déclaration dans la bibliothèque.

    Comme les bibliothèques d'EPLAN, tout symbole a ses huit variantes : celles en miroir (E à H) que la
    bibliothèque ne déclare pas sont dérivées de A à D, retournées autour de l'axe vertical (`MIROIR_DE`).

    Lettres (`[A, B]`) : celles-là, A toujours comprise (c'est le dessin de base) ; sans aucune lettre E à H,
    les miroirs des lettres déclarées s'y ajoutent ; avec au moins une, la déclaration l'emporte, telle quelle.
    Aucune lettre (vide, ou l'ancienne forme `rotation_90`…, `miroir`) : A à H."""
    declarees = list(declarees or [])
    lettres = {str(d).upper() for d in declarees if str(d).upper() in VARIANTES} | {"A"}
    if not lettres & set(LETTRES_VARIANTES[4:]):
        lettres |= {MIROIR_DE[v] for v in lettres}
    if not any(str(d).upper() in VARIANTES for d in declarees):
        return LETTRES_VARIANTES
    return tuple(v for v in LETTRES_VARIANTES if v in lettres)


MIROIR_DE: dict[str, str] = {"A": "E", "B": "F", "C": "G", "D": "H", "E": "A", "F": "B", "G": "C", "H": "D"}
"""Variante retournée en miroir de chaque variante (A ↔ E…)."""


def variante_derivee(lettre: str, declarees: Iterable[str] | None) -> bool:
    """La variante `lettre` est-elle dérivée (miroir non déclaré, comme EPLAN) plutôt que déclarée ?"""
    declarees = [str(d).upper() for d in (declarees or [])]
    return lettre in LETTRES_VARIANTES[4:] and lettre not in declarees and "MIROIR" not in declarees


def variante_suivante(courante: str, admises: Iterable[str], pas: int = 1) -> str:
    """Variante suivante (ou précédente, `pas=-1`) parmi les admises, dans l'ordre A à H : la touche
    Tab d'EPLAN pendant le placement."""
    admises = [v for v in LETTRES_VARIANTES if v in set(admises)] or ["A"]
    if courante not in admises:
        return admises[0]
    return admises[(admises.index(courante) + pas) % len(admises)]


# --- contours (polygones fermés : découpes libres des usinages, Pro Panel) -----------------------------


SOMMETS_MAX = 500
"""Sommets d'un contour libre de découpe, au plus."""


def aire_contour(points: list[tuple[float, float]]) -> float:
    """Aire signée d'un polygone (formule du lacet ; positive dans le sens trigonométrique, y vers le haut)."""
    n = len(points)
    return sum(points[i][0] * points[(i + 1) % n][1] - points[(i + 1) % n][0] * points[i][1] for i in range(n)) / 2


def _secants(a, b, c, d) -> bool:
    """Deux segments [ab] et [cd] se coupent (contact compris), à 1e-9 près."""
    def o(p, q, r) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    def sur(p, q, r) -> bool:
        return min(p[0], q[0]) - 1e-9 <= r[0] <= max(p[0], q[0]) + 1e-9 and min(p[1], q[1]) - 1e-9 <= r[1] <= max(p[1], q[1]) + 1e-9

    d1, d2, d3, d4 = o(c, d, a), o(c, d, b), o(a, b, c), o(a, b, d)
    if ((d1 > 1e-9 and d2 < -1e-9) or (d1 < -1e-9 and d2 > 1e-9)) and ((d3 > 1e-9 and d4 < -1e-9) or (d3 < -1e-9 and d4 > 1e-9)):
        return True
    return ((abs(d1) <= 1e-9 and sur(c, d, a)) or (abs(d2) <= 1e-9 and sur(c, d, b))
            or (abs(d3) <= 1e-9 and sur(a, b, c)) or (abs(d4) <= 1e-9 and sur(a, b, d)))


def lire_contour(valeur) -> list[tuple[float, float]]:
    """Contour libre : liste de sommets `[[x, y], …]` ou texte `x,y; x,y; …` (ou `x y; x y; …`, virgule décimale
    admise) → sommets (mm, arrondis au centième). Refus (`ValueError`) : moins de 3 sommets, plus de
    `SOMMETS_MAX`, sommets répétés de suite, aire nulle, côtés qui se croisent (le contour doit être simple). Le
    dernier sommet n'est pas répété : le contour se ferme seul."""
    if isinstance(valeur, str):
        morceaux = [m.strip() for m in valeur.replace("\n", ";").split(";") if m.strip()]
        brut = []
        for m in morceaux:
            parties = m.split() if len(m.split()) > 1 else m.split(",")  # `x y` (virgule décimale) ou `x,y`
            if len(parties) != 2:
                raise ValueError(f"contour : sommet {m!r} illisible (x,y attendu)")
            brut.append([p.strip().replace(",", ".") for p in parties])
        valeur = brut
    try:
        pts = [(round(float(str(p[0]).replace(",", ".")), 2) + 0.0, round(float(str(p[1]).replace(",", ".")), 2) + 0.0)
               for p in valeur]
    except (TypeError, ValueError, IndexError):
        raise ValueError("contour : sommets [x, y] numériques attendus") from None
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts.pop()
    if len(pts) < 3:
        raise ValueError("contour : trois sommets au moins")
    if len(pts) > SOMMETS_MAX:
        raise ValueError(f"contour : {SOMMETS_MAX} sommets au plus")
    n = len(pts)
    if any(pts[i] == pts[(i + 1) % n] for i in range(n)):
        raise ValueError("contour : deux sommets qui se suivent sont confondus")
    if abs(aire_contour(pts)) < 1e-6:
        raise ValueError("contour : aire nulle")
    for i in range(n):
        for k in range(i + 1, n):
            if k == i + 1 or (i == 0 and k == n - 1):
                continue  # côtés voisins : ils se touchent au sommet commun
            if _secants(pts[i], pts[(i + 1) % n], pts[k], pts[(k + 1) % n]):
                raise ValueError("contour : des côtés se croisent (contour simple attendu)")
    return pts
