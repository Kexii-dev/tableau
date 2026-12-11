"""Atelier d'articles : dessiner le modèle 3D d'un article sans fichier du fabricant.

Pour un article dont on n'a ni EDZ (EPLAN Data Portal) ni STEP ni STL, l'électricien le **dessine** : un gabarit
paramétrique de métier (borne sur rail, appareil modulaire DIN, boîtier vissé, alimentation, bouton ou voyant Ø 22 de
porte, presse-étoupe, rail, goulotte) ou un **profil de côté dessiné** en 2D, extrudé sur la largeur — la forme en
« marches » d'un appareil modulaire, avec l'encoche du rail. Comme la macro 3D d'un article d'EPLAN Pro Panel, le
résultat est un glTF binaire (`.glb`) écrit sous `bibliotheque/modeles_3d/` et désigné par `modele_3d` de l'article.

Module pur (aucune base, aucun fichier) : la géométrie se calcule ici, le serveur en tire l'aperçu de l'éditeur et le
fichier enregistré (une seule source : ce que l'on voit est ce qui est écrit).

Repère de l'article, en mm, celui de la scène 3D de l'armoire : x de 0 à la largeur (gauche → droite), y de 0 à la
hauteur (bas → haut), z de −profondeur (dos, contre la plaque ou le rail) à 0 (face avant). Le glb est en mètres (unité
de glTF), posé par le coin bas gauche avant de sa boîte englobante : le défaut de `origine` (`modele_3d`). La boîte du
modèle est exactement celle des `dimensions` (le contrôle `bibliotheque.modele_3d` reste muet).

Chaque gabarit propose aussi ce qu'il sait : dimensions, fixation, catégorie, **points de raccordement** (position par
marquage : `dimensions.raccordements`, `x` depuis la gauche, `y` depuis le bas, `z` en retrait de la face avant),
gabarit de perçage (`percage`), modèle de fonctions (par type de définition, rapproché des définitions du profil par
l'appelant) et attributs. L'utilisateur garde la main sur tout, dans le formulaire de l'article.
"""

from __future__ import annotations

import json
import math
import struct
from dataclasses import dataclass, field
from typing import Any

from tableau.constats import msg

Point2 = tuple[float, float]
Point3 = tuple[float, float, float]

M = 0.001
"""mm → m (glTF)."""
SOMMETS_MAX = 120_000
"""Bien sous la limite de la bibliothèque (200 000) : un gabarit trop fin est refusé avant d'écrire."""
POINTS_PROFIL_MAX = 200
COTE_MAX = 3000.0
"""Plus grande cote admise (mm) : une goulotte ou un rail de 3 m au plus."""


class ErreurAtelier(ValueError):
    """Paramètre de gabarit ou profil dessiné refusé (message du catalogue des textes)."""


# --- Couleurs ------------------------------------------------------------------------------------------------

COULEURS = {
    "gris": "#b9bec5", "gris_fonce": "#5b6169", "anthracite": "#2f343a", "noir": "#1d2024", "blanc": "#eceeef",
    "beige": "#e4ddc8", "bleu": "#2f6fc4", "vert_jaune": "#8fbf2f", "jaune": "#f2c230", "orange": "#f28c28",
    "rouge": "#d0342c", "vert": "#2e9e4f", "metal": "#c3c8ce", "zinc": "#a9b0b8", "cuivre": "#c98a4b",
}
"""Teintes des pièces (sRGB). Le noyau garde un nom neutre ; l'éditeur les montre traduites."""
COULEURS_CORPS = ("gris", "gris_fonce", "anthracite", "noir", "blanc", "beige", "bleu", "vert_jaune", "jaune", "orange",
                  "rouge", "vert")
JAUNE_VERT_RAYURE = "#e2c22a"


def lineaire(hexa: str) -> list[float]:
    """Couleur sRGB `#rrggbb` → facteur linéaire de glTF (`baseColorFactor`, sans alpha)."""
    def c(v: int) -> float:
        s = v / 255
        return round(s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4, 5)
    h = hexa.lstrip("#")
    return [c(int(h[i:i + 2], 16)) for i in (0, 2, 4)]


def _teinte(nom: str) -> str:
    return COULEURS.get(nom, nom if isinstance(nom, str) and nom.startswith("#") and len(nom) == 7 else COULEURS["gris"])


# --- Maillage ------------------------------------------------------------------------------------------------


@dataclass
class Piece:
    """Une pièce du modèle : un maillage de triangles d'une couleur (un nœud et un matériau du glb)."""

    nom: str
    couleur: str
    metal: bool = False
    positions: list[Point3] = field(default_factory=list)
    normales: list[Point3] = field(default_factory=list)
    indices: list[int] = field(default_factory=list)

    def triangle(self, a: Point3, b: Point3, c: Point3, n: Point3) -> None:
        """Triangle plat de normale voulue `n` : retourné s'il tourne dans l'autre sens."""
        if _point(_croix(_moins(b, a), _moins(c, a)), n) < 0:
            b, c = c, b
        k = len(self.positions)
        self.positions += [a, b, c]
        self.normales += [n, n, n]
        self.indices += [k, k + 1, k + 2]

    def quad(self, a: Point3, b: Point3, c: Point3, d: Point3, n: Point3) -> None:
        self.triangle(a, b, c, n)
        self.triangle(a, c, d, n)


@dataclass
class Corps:
    """Pièces d'un modèle d'article."""

    pieces: list[Piece] = field(default_factory=list)

    def piece(self, nom: str, couleur: str, metal: bool = False) -> Piece:
        p = Piece(nom, _teinte(couleur), metal)
        self.pieces.append(p)
        return p

    @property
    def sommets(self) -> int:
        return sum(len(p.positions) for p in self.pieces)

    def boite(self) -> tuple[Point3, Point3]:
        tous = [q for p in self.pieces for q in p.positions]
        if not tous:
            return (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
        return (tuple(min(q[i] for q in tous) for i in range(3)), tuple(max(q[i] for q in tous) for i in range(3)))  # type: ignore[return-value]


def _moins(a: Point3, b: Point3) -> Point3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _croix(a: Point3, b: Point3) -> Point3:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _point(a: Point3, b: Point3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def pave(p: Piece, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> None:
    """Pavé aligné sur les axes, de (x0, y0, z0) à (x1, y1, z1)."""
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
    c = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    # indices : x*4 + y*2 + z
    p.quad(c[4], c[6], c[7], c[5], (1, 0, 0))
    p.quad(c[0], c[1], c[3], c[2], (-1, 0, 0))
    p.quad(c[2], c[3], c[7], c[6], (0, 1, 0))
    p.quad(c[0], c[4], c[5], c[1], (0, -1, 0))
    p.quad(c[1], c[5], c[7], c[3], (0, 0, 1))
    p.quad(c[0], c[2], c[6], c[4], (0, 0, -1))


# Plans des extrusions : point 2D (u, v) et abscisse a de l'axe d'extrusion → point 3D.
_PLANS = {
    "x": lambda u, v, a: (a, v, u),   # profil de côté : u = z (profondeur), v = y (hauteur), extrudé sur la largeur
    "z": lambda u, v, a: (u, v, a),   # contour de face : u = x, v = y, extrudé sur la profondeur
    "y": lambda u, v, a: (u, a, v),   # contour de dessus : u = x, v = z, extrudé sur la hauteur
}
_AXES = {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}


def aire(contour: list[Point2]) -> float:
    """Aire signée (positive : sens trigonométrique)."""
    return sum(contour[i - 1][0] * q[1] - q[0] * contour[i - 1][1] for i, q in enumerate(contour)) / 2


def _dans_triangle(p: Point2, a: Point2, b: Point2, c: Point2) -> bool:
    def s(p1, p2, p3):
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
    d1, d2, d3 = s(p, a, b), s(p, b, c), s(p, c, a)
    neg = d1 < -1e-12 or d2 < -1e-12 or d3 < -1e-12
    pos = d1 > 1e-12 or d2 > 1e-12 or d3 > 1e-12
    return not (neg and pos)


def trianguler(contour: list[Point2]) -> list[tuple[int, int, int]]:
    """Triangulation par oreilles d'un polygone simple (sens trigonométrique ou non) : triplets d'indices."""
    n = len(contour)
    if n < 3:
        return []
    restants = list(range(n)) if aire(contour) > 0 else list(range(n - 1, -1, -1))
    triangles: list[tuple[int, int, int]] = []
    garde = 0
    while len(restants) > 3 and garde < 10 * n * n:
        garde += 1
        m = len(restants)
        coupe = False
        for k in range(m):
            i, j, l = restants[k - 1], restants[k], restants[(k + 1) % m]
            a, b, c = contour[i], contour[j], contour[l]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 1e-12:
                continue  # sommet rentrant (ou plat) : pas une oreille
            if any(_dans_triangle(contour[o], a, b, c) for o in restants if o not in (i, j, l)):
                continue
            triangles.append((i, j, l))
            restants.pop(k)
            coupe = True
            break
        if not coupe:  # polygone dégénéré : on retire un sommet plat
            restants.pop(0)
    if len(restants) == 3:
        triangles.append(tuple(restants))  # type: ignore[arg-type]
    return triangles


def extrusion(p: Piece, contour: list[Point2], axe: str, a0: float, a1: float, lisse: bool = False) -> None:
    """Contour 2D (polygone simple) extrudé de `a0` à `a1` le long de `axe` ; `lisse` : normales des flancs moyennées
    (cylindre)."""
    plan = _PLANS[axe]
    if aire(contour) < 0:
        contour = list(reversed(contour))
    a0, a1 = sorted((a0, a1))
    n_axe = _AXES[axe]
    for i, j, l in trianguler(contour):
        for a, signe in ((a0, -1.0), (a1, 1.0)):
            n = tuple(signe * c for c in n_axe)
            p.triangle(plan(*contour[i], a), plan(*contour[j], a), plan(*contour[l], a), n)  # type: ignore[arg-type]
    m = len(contour)

    def normale_bord(i: int) -> Point3:
        (u0, v0), (u1, v1) = contour[i], contour[(i + 1) % m]
        du, dv = u1 - u0, v1 - v0
        lg = math.hypot(du, dv) or 1.0
        o = plan(dv / lg, -du / lg, 0.0)  # extérieur d'un contour trigonométrique
        return o

    for i in range(m):
        q0, q1 = contour[i], contour[(i + 1) % m]
        if math.hypot(q1[0] - q0[0], q1[1] - q0[1]) < 1e-9:
            continue
        n = normale_bord(i)
        a, b, c, d = plan(*q0, a0), plan(*q1, a0), plan(*q1, a1), plan(*q0, a1)
        if not lisse:
            p.quad(a, b, c, d, n)
            continue
        n0 = _unitaire(_plus(normale_bord(i - 1), n))
        n1 = _unitaire(_plus(n, normale_bord((i + 1) % m)))
        k = len(p.positions)
        p.positions += [a, b, c, d]
        p.normales += [n0, n1, n1, n0]
        if _point(_croix(_moins(b, a), _moins(c, a)), n) >= 0:
            p.indices += [k, k + 1, k + 2, k, k + 2, k + 3]
        else:
            p.indices += [k, k + 2, k + 1, k, k + 3, k + 2]


def _plus(a: Point3, b: Point3) -> Point3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _unitaire(a: Point3) -> Point3:
    lg = math.sqrt(_point(a, a)) or 1.0
    return (a[0] / lg, a[1] / lg, a[2] / lg)


def cercle(cu: float, cv: float, r: float, segments: int = 32) -> list[Point2]:
    return [(cu + r * math.cos(2 * math.pi * k / segments), cv + r * math.sin(2 * math.pi * k / segments))
            for k in range(segments)]


def cylindre(p: Piece, axe: str, cu: float, cv: float, r: float, a0: float, a1: float, segments: int = 32) -> None:
    """Cylindre d'axe `axe` (centre (cu, cv) dans le plan de l'axe, voir `_PLANS`)."""
    extrusion(p, cercle(cu, cv, r, segments), axe, a0, a1, lisse=True)


def hexagone(cu: float, cv: float, sur_angles: float) -> list[Point2]:
    r = sur_angles / 2
    return [(cu + r * math.cos(math.pi / 6 + k * math.pi / 3), cv + r * math.sin(math.pi / 6 + k * math.pi / 3)) for k in range(6)]


# --- glb -----------------------------------------------------------------------------------------------------


def glb(corps: Corps, nom: str = "article") -> bytes:
    """Pièces → glTF binaire 2.0, en mètres : un nœud et un maillage par pièce, un matériau par couleur ; aucune URI,
    aucune extension (le lecteur sûr de la bibliothèque, `modeles_3d.lire`, l'accepte)."""
    tampon = bytearray()
    gltf: dict[str, Any] = {
        "asset": {"version": "2.0", "generator": "tableau (atelier d'articles)"},
        "buffers": [], "bufferViews": [], "accessors": [], "materials": [], "meshes": [], "nodes": [],
        "scenes": [{"name": nom, "nodes": [0]}], "scene": 0,
    }
    racine: dict[str, Any] = {"name": nom, "children": []}
    gltf["nodes"].append(racine)
    materiaux: dict[tuple[str, bool], int] = {}

    def vue(donnees: bytes, cible: int) -> int:
        while len(tampon) % 4:
            tampon.append(0)
        gltf["bufferViews"].append({"buffer": 0, "byteOffset": len(tampon), "byteLength": len(donnees), "target": cible})
        tampon.extend(donnees)
        return len(gltf["bufferViews"]) - 1

    for piece in corps.pieces:
        if not piece.indices:
            continue
        cle = (piece.couleur, piece.metal)
        if cle not in materiaux:
            gltf["materials"].append({"name": piece.couleur, "pbrMetallicRoughness": {
                "baseColorFactor": [*lineaire(piece.couleur), 1.0], "metallicFactor": 0.55 if piece.metal else 0.0,
                "roughnessFactor": 0.38 if piece.metal else 0.62}})
            materiaux[cle] = len(gltf["materials"]) - 1
        pos = [tuple(round(c * M, 7) for c in q) for q in piece.positions]
        bp = b"".join(struct.pack("<3f", *q) for q in pos)
        bn = b"".join(struct.pack("<3f", *q) for q in piece.normales)
        grand = len(pos) > 65535
        bi = struct.pack(f"<{len(piece.indices)}{'I' if grand else 'H'}", *piece.indices)
        acc = len(gltf["accessors"])
        gltf["accessors"] += [
            {"bufferView": vue(bp, 34962), "componentType": 5126, "count": len(pos), "type": "VEC3",
             "min": [min(q[i] for q in pos) for i in range(3)], "max": [max(q[i] for q in pos) for i in range(3)]},
            {"bufferView": vue(bn, 34962), "componentType": 5126, "count": len(pos), "type": "VEC3"},
            {"bufferView": vue(bi, 34963), "componentType": 5125 if grand else 5123, "count": len(piece.indices),
             "type": "SCALAR"},
        ]
        gltf["meshes"].append({"name": piece.nom, "primitives": [{"attributes": {"POSITION": acc, "NORMAL": acc + 1},
                                                                  "indices": acc + 2, "material": materiaux[cle]}]})
        gltf["nodes"].append({"name": piece.nom, "mesh": len(gltf["meshes"]) - 1})
        racine["children"].append(len(gltf["nodes"]) - 1)
    if not racine["children"]:
        racine.pop("children")
    while len(tampon) % 4:
        tampon.append(0)
    gltf["buffers"].append({"byteLength": len(tampon)})
    texte = json.dumps(gltf, ensure_ascii=False, separators=(",", ":")).encode()
    texte += b" " * (-len(texte) % 4)
    total = 12 + 8 + len(texte) + 8 + len(tampon)
    return (struct.pack("<III", 0x46546C67, 2, total) + struct.pack("<II", len(texte), 0x4E4F534A) + texte
            + struct.pack("<II", len(tampon), 0x004E4942) + bytes(tampon))


# --- Paramètres des gabarits ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class Parametre:
    nom: str
    defaut: Any
    min: float | None = None
    max: float | None = None
    choix: tuple[Any, ...] | None = None
    type: str = "nombre"
    """`nombre`, `entier`, `choix`, `booleen`, `texte`."""

    def en_donnees(self) -> dict[str, Any]:
        d: dict[str, Any] = {"nom": self.nom, "type": self.type, "defaut": self.defaut}
        if self.min is not None:
            d["min"] = self.min
        if self.max is not None:
            d["max"] = self.max
        if self.choix is not None:
            d["choix"] = list(self.choix)
        return d

    def lire(self, valeurs: dict[str, Any]) -> Any:
        v = valeurs.get(self.nom, self.defaut)
        if v is None or v == "":
            v = self.defaut
        if self.type == "booleen":
            return v if isinstance(v, bool) else str(v).lower() in ("1", "true", "oui", "vrai", "on")
        if self.type == "choix":
            if v not in self.choix:  # type: ignore[operator]
                try:
                    v = next(c for c in self.choix if str(c) == str(v) or _meme_nombre(c, v))  # type: ignore[union-attr]
                except StopIteration:
                    raise ErreurAtelier(msg("refus.atelier.choix", nom=self.nom, valeur=str(v),
                                            liste=", ".join(map(str, self.choix or ())))) from None
            return v
        if self.type == "texte":
            return str(v)[:60]
        try:
            x = float(str(v).replace(",", "."))
        except ValueError:
            raise ErreurAtelier(msg("refus.atelier.nombre", nom=self.nom, valeur=str(v))) from None
        if not math.isfinite(x) or (self.min is not None and x < self.min) or (self.max is not None and x > self.max):
            raise ErreurAtelier(msg("refus.atelier.borne", nom=self.nom, valeur=f"{x:g}", min=f"{self.min:g}",
                                    max=f"{self.max:g}"))
        return int(round(x)) if self.type == "entier" else x


def _meme_nombre(a: Any, b: Any) -> bool:
    """Choix numérique saisi en texte : `"18"` vaut `18.0`."""
    try:
        return float(str(a).replace(",", ".")) == float(str(b).replace(",", "."))
    except ValueError:
        return False


def _c(nom: str, defaut: str = "gris") -> Parametre:
    return Parametre(nom, defaut, choix=COULEURS_CORPS, type="choix")


@dataclass
class Resultat:
    """Ce qu'un gabarit dessine et propose."""

    corps: Corps
    largeur: float
    hauteur: float
    profondeur: float
    raccordements: dict[str, dict[str, float]] = field(default_factory=dict)
    fixation: str | None = None
    categorie: str = ""
    percage: dict[str, Any] | None = None
    fonctions: list[dict[str, Any]] = field(default_factory=list)
    """Modèle de fonctions proposé, par **type** de définition : `type`, `nom`, `principale`, `niveau`, `points`
    (`marquage`, `rang` du point logique de la définition) ; l'appelant le rapproche des définitions du profil."""
    attributs: dict[str, str] = field(default_factory=dict)
    plan_montage: float | None = None
    """z (mm) du plan de montage (face de la plaque, ou de la porte pour un appareil de porte) : où l'éditeur dessine
    le gabarit de perçage et le rail fantôme."""
    rail: float | None = None
    """y (mm) de l'axe du rail DIN 35 fantôme, pour un appareil sur rail."""
    profil_couche: bool = False
    """Profilé décrit couché (rail, goulotte) : `largeur` = longueur de la barre."""
    profil: list[Point2] | None = None
    """Profil de côté employé (profondeur depuis le dos, hauteur), pour le reprendre dans le dessin libre."""

    def dimensions(self) -> dict[str, Any]:
        d: dict[str, Any] = {"largeur": _r(self.largeur), "hauteur": _r(self.hauteur), "profondeur": _r(self.profondeur)}
        if self.raccordements:
            d["raccordements"] = self.raccordements
        return d

    def en_donnees(self) -> dict[str, Any]:
        bmin, bmax = self.corps.boite()
        return {"dimensions": self.dimensions(), "fixation": self.fixation, "categorie": self.categorie,
                "percage": self.percage, "fonctions": self.fonctions, "attributs": self.attributs,
                "plan_montage": self.plan_montage, "rail": self.rail, "profil_couche": self.profil_couche,
                "profil": [list(p) for p in self.profil] if self.profil else None,
                "sommets": self.corps.sommets, "boite": [list(bmin), list(bmax)]}


def _r(v: float) -> float:
    return round(v, 2)


def _rac(x: float, y: float, z_retrait: float) -> dict[str, float]:
    return {"x": _r(max(x, 0)), "y": _r(max(y, 0)), "z": _r(max(z_retrait, 0))}


# --- Profil de côté d'un appareil modulaire (DIN 43880) ----------------------------------------------------------


def profil_modulaire(hauteur: float = 85, profondeur: float = 69, nez: float = 45, encoche: bool = True) -> list[Point2]:
    """Profil de côté typique d'un appareil modulaire (DIN 43880), en (profondeur depuis le dos, hauteur) : dos sur le
    rail avec son encoche, marches des bornes en haut et en bas, nez de 45 mm sur la face avant."""
    H, P = hauteur, profondeur
    yc = H / 2
    dn = max(P - min(24.0, P * 0.36), P * 0.5)       # début du nez
    dm = dn * 0.62                                     # début des marches de bornes
    ht = min(10.0, H * 0.12)                           # hauteur de la marche
    pts: list[Point2] = [(0, 0), (dm, 0), (dm, ht), (dn, ht), (dn, yc - nez / 2), (P, yc - nez / 2),
                         (P, yc + nez / 2), (dn, yc + nez / 2), (dn, H - ht), (dm, H - ht), (dm, H), (0, H)]
    if encoche:  # encoche du rail DIN 35 au dos, et le verrou du bas
        pts += [(0, yc + 17.5), (1.5, yc + 17.5), (1.5, yc - 17.5), (0, yc - 17.5)]
    return [(_r(u), _r(v)) for u, v in pts]


def controler_profil(points: list[Any]) -> list[Point2]:
    """Profil dessiné : liste de points (profondeur, hauteur) en mm, polygone simple de 3 à 200 sommets, d'aire non
    nulle, ramené à (0, 0)."""
    if not isinstance(points, list) or not 3 <= len(points) <= POINTS_PROFIL_MAX:
        raise ErreurAtelier(msg("refus.atelier.profil_points", max=POINTS_PROFIL_MAX))
    pts: list[Point2] = []
    for p in points:
        try:
            u, v = float(p[0]), float(p[1])
        except (TypeError, ValueError, IndexError, KeyError):
            raise ErreurAtelier(msg("refus.atelier.profil_point", point=str(p)[:40])) from None
        if not (math.isfinite(u) and math.isfinite(v)) or abs(u) > COTE_MAX or abs(v) > COTE_MAX:
            raise ErreurAtelier(msg("refus.atelier.profil_point", point=str(p)[:40]))
        if not pts or (abs(pts[-1][0] - u) > 1e-6 or abs(pts[-1][1] - v) > 1e-6):
            pts.append((u, v))
    if len(pts) > 3 and abs(pts[0][0] - pts[-1][0]) < 1e-6 and abs(pts[0][1] - pts[-1][1]) < 1e-6:
        pts.pop()
    if len(pts) < 3 or abs(aire(pts)) < 1.0:
        raise ErreurAtelier(msg("refus.atelier.profil_plat"))
    n = len(pts)
    for i in range(n):
        for j in range(i + 1, n):
            if j == i + 1 or (i == 0 and j == n - 1):
                continue
            if _croisent(pts[i], pts[(i + 1) % n], pts[j], pts[(j + 1) % n]):
                raise ErreurAtelier(msg("refus.atelier.profil_croise", a=i + 1, b=j + 1))
    u0, v0 = min(p[0] for p in pts), min(p[1] for p in pts)
    return [(_r(u - u0), _r(v - v0)) for u, v in pts]


def _croisent(a: Point2, b: Point2, c: Point2, d: Point2) -> bool:
    def o(p, q, r):
        v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return 0 if abs(v) < 1e-9 else (1 if v > 0 else -1)
    o1, o2, o3, o4 = o(a, b, c), o(a, b, d), o(c, d, a), o(c, d, b)
    if o1 != o2 and o3 != o4 and 0 not in (o1, o2, o3, o4):
        return True

    def sur(p, q, r):
        return min(p[0], r[0]) - 1e-9 <= q[0] <= max(p[0], r[0]) + 1e-9 and min(p[1], r[1]) - 1e-9 <= q[1] <= max(p[1], r[1]) + 1e-9
    # segments colinéaires qui se recouvrent
    return (o1 == 0 and sur(a, c, b) and c not in (a, b)) or (o2 == 0 and sur(a, d, b) and d not in (a, b)) \
        or (o3 == 0 and sur(c, a, d) and a not in (c, d)) or (o4 == 0 and sur(c, b, d) and b not in (c, d))


def _profil_en_z(profil: list[Point2], profondeur: float) -> list[Point2]:
    """(profondeur depuis le dos, hauteur) → (z, y) du repère de l'article (dos en −profondeur, face avant en 0)."""
    return [(d - profondeur, y) for d, y in profil]


# --- Gabarits ----------------------------------------------------------------------------------------------------


def _borne(v: dict[str, Any]) -> Resultat:
    L, H, P = v["largeur"], v["hauteur"], v["profondeur"]
    nh, nb = v["points_haut"], v["points_bas"]
    yc = H / 2
    c = Corps()
    profil = [(0, yc - 18), (0, yc + 18), (3, yc + 18), (3, H - 6), (5, H), (0.45 * P, H), (0.62 * P, 0.84 * H),
              (0.8 * P, 0.8 * H), (P, yc + 0.12 * H), (P, yc - 0.12 * H), (0.8 * P, 0.2 * H), (0.62 * P, 0.16 * H),
              (0.45 * P, 0), (5, 0), (3, 6), (3, yc - 18)]
    corps = c.piece("corps", v["couleur"])
    extrusion(corps, _profil_en_z(profil, P), "x", 0, L)
    if v["couleur"] == "vert_jaune":  # rayure jaune d'une borne de protection
        rayure = c.piece("rayure", JAUNE_VERT_RAYURE)
        pave(rayure, 0.0, yc - 0.06 * H, -0.2 * P, L, yc + 0.06 * H, 0.0)
    # Repère (bande de marquage) au centre de la face avant
    reperage = c.piece("reperage", "blanc")
    pave(reperage, 0.12 * L, yc - 0.09 * H, -0.6, 0.88 * L, yc + 0.09 * H, 0.0)
    entrees = c.piece("entrees", "anthracite")
    poussoirs = c.piece("poussoirs", v["couleur_poussoir"])
    rac: dict[str, dict[str, float]] = {}
    marquages_h, marquages_b = [], []
    numero = 1
    cotes = [("haut", nh), ("bas", nb)]
    # numérotation EPLAN/WAGO : 1 en haut, 2 en bas, puis les conducteurs supplémentaires à la suite
    ordre: list[tuple[str, int]] = [("haut", 0), ("bas", 0)] + [("haut", k) for k in range(1, nh)] + [("bas", k) for k in range(1, nb)]
    noms: dict[tuple[str, int], str] = {}
    for cle in ordre:
        noms[cle] = str(numero)
        numero += 1
    for cote, n in cotes:
        for k in range(n):
            # entrées de fil sur la face d'extrémité, réparties dans la profondeur ; poussoirs sur l'épaulement
            d = 8 + (0.45 * P - 12) * (k + 0.5) / n
            y = H if cote == "haut" else 0.0
            dy = -0.5 if cote == "haut" else 0.5
            pave(entrees, 0.2 * L, y, d - P - 1.6, 0.8 * L, y + dy, d - P + 1.6)
            t0, t1 = 0.47 * P + (0.31 * P) * k / n, 0.47 * P + (0.31 * P) * (k + 1) / n - 0.8
            ys = min(_epaule(H, P, (t0 + t1) / 2) + 1.0, H - 0.5)
            if cote == "haut":
                pave(poussoirs, 0.22 * L, ys - 6.0, t0 - P, 0.78 * L, ys, t1 - P)
            else:
                pave(poussoirs, 0.22 * L, H - ys, t0 - P, 0.78 * L, H - ys + 6.0, t1 - P)
            m = noms[(cote, k)]
            rac[m] = _rac(L / 2, y, P - d)
            (marquages_h if cote == "haut" else marquages_b).append(m)
    fonctions = [{"type": "borne", "nom": "principale", "principale": True, "niveau": 1,
                  "points": [{"marquage": marquages_h[0], "rang": 0}, {"marquage": marquages_b[0], "rang": 1}]}]
    extras = [(m, 0) for m in marquages_h[1:]] + [(m, 1) for m in marquages_b[1:]]
    for i, (m, rang) in enumerate(sorted(extras, key=lambda x: int(x[0]))):
        fonctions.append({"type": "borne", "nom": "auxiliaire" if len(extras) == 1 else f"auxiliaire-{i + 1}", "niveau": 1,
                          "points": [{"marquage": m, "rang": rang}]})
    attributs = {"nb_conducteurs": str(nh + nb)}
    if v["couleur"] in ("gris", "bleu", "vert_jaune", "orange", "rouge", "noir", "blanc", "jaune"):
        attributs["couleur"] = {"gris": "GY", "bleu": "BU", "vert_jaune": "GNYE", "orange": "OG", "rouge": "RD",
                                "noir": "BK", "blanc": "WH", "jaune": "YE"}[v["couleur"]]
    categorie = "borne/terre" if v["couleur"] == "vert_jaune" else "borne/passage"
    return Resultat(c, L, H, P, rac, "rail_din_35", categorie, None, fonctions, attributs, -P, yc,
                    profil=[(_r(a), _r(b)) for a, b in profil])


def _epaule(H: float, P: float, t: float) -> float:
    """Hauteur de l'épaulement haut d'une borne à la profondeur `t` (depuis le dos)."""
    if t <= 0.62 * P:
        return H - (t - 0.45 * P) / (0.17 * P) * 0.16 * H
    return 0.84 * H - (t - 0.62 * P) / (0.18 * P) * 0.04 * H


def _modulaire(v: dict[str, Any]) -> Resultat:
    n, pas, H, P = v["modules"], float(v["pas"]), float(v["hauteur"]), v["profondeur"]
    L = n * pas
    yc = H / 2
    c = Corps()
    profil = profil_modulaire(H, P)
    extrusion(c.piece("boitier", v["couleur"]), _profil_en_z(profil, P), "x", 0, L)
    dn = max(P - min(24.0, P * 0.36), P * 0.5)
    dm = dn * 0.62
    ht = min(10.0, H * 0.12)
    # séparations des modules sur le nez (rainures fines)
    sombre = c.piece("details", "anthracite")
    for k in range(1, n):
        pave(sombre, k * pas - 0.3, yc - 22.5, -0.4, k * pas + 0.3, yc + 22.5, 0.0)
    # fenêtre d'étiquette et manette
    etiquette = c.piece("etiquette", "blanc" if v["couleur"] != "blanc" else "beige")
    pave(etiquette, 1.5, yc + 12, -0.5, L - 1.5, yc + 20, 0.0)
    if v["type"] in ("disjoncteur", "interrupteur", "differentiel"):
        manette = c.piece("manette", "bleu" if v["type"] == "interrupteur" else ("gris_fonce" if v["type"] == "disjoncteur" else "jaune"))
        pave(manette, 2.0, yc - 9, -6.0, L - 2.0, yc + 3, 0.0)
        logement = c.piece("logement", "anthracite")
        pave(logement, 1.2, yc - 11, -6.5, L - 1.2, yc + 5, -5.9)
        if v["type"] == "differentiel":
            test = c.piece("bouton_test", "jaune")
            cylindre(test, "z", L - 5.0, yc - 16, 2.2, -2.0, 0.0, 20)
    elif v["type"] == "contacteur":
        temoin = c.piece("temoin", "gris_fonce")
        pave(temoin, L * 0.3, yc - 8, -1.5, L * 0.7, yc + 4, 0.0)
    # bornes à vis : têtes sur les marches, ouvertures des cages sur les faces d'extrémité
    vis = c.piece("vis", "metal", metal=True)
    cages = c.piece("cages", "noir")
    rac: dict[str, dict[str, float]] = {}
    fonctions = []
    marques = 1
    for k in range(n):
        x = (k + 0.5) * pas
        haut, bas = str(marques), str(marques + 1)
        marques += 2
        dvis = (dm + dn) / 2
        if v["bornes_haut"]:
            cylindre(vis, "y", x, dvis - P, min(2.8, pas * 0.17), H - ht - 0.2, H - ht + 0.9, 24)
            pave(sombre, x - 0.4, H - ht + 0.6, dvis - P - 2.2, x + 0.4, H - ht + 0.95, dvis - P + 2.2)
            pave(cages, x - min(3.5, pas * 0.22), H - 0.4, dm - P - 9, x + min(3.5, pas * 0.22), H, dm - P - 2)
            rac[haut] = _rac(x, H, P - (dm - 5.5))
        if v["bornes_bas"]:
            cylindre(vis, "y", x, dvis - P, min(2.8, pas * 0.17), ht - 0.9, ht + 0.2, 24)
            pave(sombre, x - 0.4, ht - 0.95, dvis - P - 2.2, x + 0.4, ht - 0.6, dvis - P + 2.2)
            pave(cages, x - min(3.5, pas * 0.22), 0, dm - P - 9, x + min(3.5, pas * 0.22), 0.4, dm - P - 2)
            rac[bas] = _rac(x, 0, P - (dm - 5.5))
        if v["bornes_haut"] and v["bornes_bas"]:
            fonctions.append({"type": "contact_no" if v["type"] == "bloc" else "pole_puissance", "nom": f"pole-{k + 1}",
                              "principale": k == 0, "points": [{"marquage": haut, "rang": 0}, {"marquage": bas, "rang": 1}]})
    # verrou du rail (languette sous l'appareil)
    verrou = c.piece("verrou", "gris_fonce")
    pave(verrou, L * 0.25, 0.0, -P, L * 0.75, 1.2, -P + 6)
    categorie = {"disjoncteur": "disjoncteur_modulaire", "differentiel": "disjoncteur_modulaire",
                 "interrupteur": "interrupteur_principal", "contacteur": "contacteur", "bloc": "contacteur"}[v["type"]]
    return Resultat(c, L, H, P, rac, "rail_din_35", categorie, None, fonctions, {"nb_poles": str(n)}, -P, yc,
                    profil=profil)


def _boitier(v: dict[str, Any]) -> Resultat:
    L, H, P = v["largeur"], v["hauteur"], v["profondeur"]
    c = Corps()
    ep = min(4.0, P * 0.15)
    base = c.piece("boitier", v["couleur"])
    r = min(6.0, L * 0.1, H * 0.1)
    contour = _rectangle_arrondi(0, 0, L, H, r)
    extrusion(base, contour, "z", -P, -ep)
    couvercle = c.piece("couvercle", v["couleur_couvercle"])
    extrusion(couvercle, _rectangle_arrondi(0.8, 0.8, L - 0.8, H - 0.8, max(r - 0.8, 0.5)), "z", -ep, 0)
    marge, d = v["marge"], v["trou"]
    trous = [(marge, marge), (L - marge, marge), (L - marge, H - marge), (marge, H - marge)]
    vis = c.piece("vis", "metal", metal=True)
    for x, y in trous:
        cylindre(vis, "z", x, y, min(d * 0.9, marge * 0.9), -ep - 0.5, 0.0, 24)
    rac: dict[str, dict[str, float]] = {}
    n = v["bornes"]
    if n:
        bornier = c.piece("bornier", "gris_fonce")
        larg = min(max(L - 2 * marge - 4, L * 0.5), n * 7.5)
        x0 = (L - larg) / 2
        pave(bornier, x0, 0.0, -ep - 0.01, x0 + larg, min(14.0, H * 0.25), 0.01)
        for k in range(n):
            x = x0 + (k + 0.5) * larg / n
            cylindre(vis, "z", x, min(14.0, H * 0.25) * 0.55, min(2.3, larg / n * 0.32), 0.0, 0.01, 20)
            rac[str(k + 1)] = _rac(x, 0, ep + 3)
    percage = {"usinages": [{"type": "trou", "diametre": d, "x": _r(x), "y": _r(y)} for x, y in trous]}
    return Resultat(c, L, H, P, rac, "vis", "appareil", percage, [], {}, -P, None)


def _rectangle_arrondi(x0: float, y0: float, x1: float, y1: float, r: float, segments: int = 6) -> list[Point2]:
    if r <= 0.01:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    pts: list[Point2] = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for k in range(segments + 1):
            a = math.radians(a0 + 90 * k / segments)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _alimentation(v: dict[str, Any]) -> Resultat:
    """Alimentation sur rail : boîtier métallique, plastron, ouïes, voyant et potentiomètre, borniers à vis (entrée L, N,
    PE en haut, sortie +, − en bas)."""
    L, H, P = v["largeur"], v["hauteur"], v["profondeur"]
    yc = H / 2
    c = Corps()
    pave(c.piece("boitier", "metal", metal=True), 0, 0, -P, L, H, -4)
    pave(c.piece("plastron", v["couleur"]), 0.4, 0.4, -4, L - 0.4, H - 0.4, -1.2)
    sombre = c.piece("ouies", "anthracite")
    nb = max(2, int((P - 24) // 7))
    for k in range(nb):  # ouïes d'aération dessus et dessous
        z = -P + 10 + k * 7
        pave(sombre, L * 0.15, H - 0.3, z, L * 0.85, H, z + 3)
        pave(sombre, L * 0.15, 0, z, L * 0.85, 0.3, z + 3)
    pave(c.piece("etiquette", "blanc"), L * 0.12, yc - H * 0.12, -1.2, L * 0.88, yc + H * 0.12, -1.0)
    cylindre(c.piece("led", "vert"), "z", L * 0.25, yc + H * 0.18, 1.4, -1.2, -0.4, 16)
    cylindre(c.piece("potentiometre", "orange"), "z", L * 0.7, yc + H * 0.18, 2.2, -1.2, -0.2, 20)
    bornes = c.piece("bornes", "gris_fonce")
    vis = c.piece("vis", "metal", metal=True)
    rac: dict[str, dict[str, float]] = {}
    hb = min(16.0, H * 0.14)
    for marques, y0 in ((["L", "N", "PE"], H - hb), (["+", "-"], 0.0)):
        pave(bornes, 1.0, y0, -12, L - 1.0, y0 + hb, -0.6)
        for k, m in enumerate(marques):
            x = (k + 0.5) * L / len(marques)
            cylindre(vis, "z", x, y0 + hb / 2, min(2.6, L / len(marques) * 0.3), -0.6, 0.0, 20)
            rac[m] = _rac(x, y0 + hb / 2, 0)
    pave(c.piece("verrou", "noir"), L * 0.3, 0.0, -P, L * 0.7, 1.2, -P + 6)
    # Points décrits (`description`) : l'appelant prend la définition d'alimentation du profil qui en reçoit le plus
    # (entrée L, N, PE et sortie plus, moins : `alimentation_ac_dc` du profil de démonstration) ; un point qu'elle n'a
    # pas est laissé de côté (alimentation `+` / `-` seule).
    fonctions = [{"type": "alimentation", "nom": "alimentation", "principale": True,
                  "points": [{"marquage": m, "rang": k, "description": m} for k, m in enumerate(("L", "N", "PE", "+", "-"))]}]
    attributs = {"Us": f"{v['tension']:g} V DC", "Is": f"{v['courant']:g} A"}
    return Resultat(c, L, H, P, rac, "rail_din_35", "alimentation", None, fonctions, attributs, -P, yc)


def _bouton(v: dict[str, Any]) -> Resultat:
    """Bouton-poussoir ou voyant Ø 22 de porte : collerette devant la porte, corps et blocs de contacts derrière."""
    d_col = v["collerette"]
    blocs = v["blocs"]
    voyant = v["type"] == "voyant"
    L = H = d_col
    r = d_col / 2
    e_col = 4.5                                     # collerette devant la porte (z de −e_col à 0)
    prof_corps = 18.0
    prof_bloc = 21.0 if blocs else 0
    P = e_col + prof_corps + prof_bloc + (10 if voyant else 0)
    c = Corps()
    collerette = c.piece("collerette", "metal" if v["collerette_metal"] else "noir", metal=v["collerette_metal"])
    cylindre(collerette, "z", r, r, r, -e_col, -1.2, 48)
    tete = c.piece("tete", v["couleur"])
    if voyant:
        cylindre(tete, "z", r, r, r * 0.72, -1.2, 0, 48)
    elif v["type"] == "arret_urgence":
        cylindre(tete, "z", r, r, r * 0.98, -1.2, 0, 48)
    else:
        cylindre(tete, "z", r, r, r * 0.68, -1.2, 0, 48)
    corps = c.piece("corps", "noir")
    cylindre(corps, "z", r, r, min(13.5, r * 0.95), -e_col - prof_corps, -e_col, 40)
    contacts = c.piece("blocs", "gris")
    vis = c.piece("vis", "metal", metal=True)
    rac: dict[str, dict[str, float]] = {}
    fonctions: list[dict[str, Any]] = []
    z0 = -e_col - prof_corps
    if voyant:
        pave(contacts, r - 10, r - 12, z0 - 10, r + 10, r + 12, z0)
        for k, m in enumerate(("X1", "X2")):
            x = r - 5 + 10 * k
            cylindre(vis, "z", x, r + 8, 2.0, z0 - 10, z0 - 9.99, 16)
            rac[m] = _rac(x, r + 8, e_col + prof_corps + 10)
        fonctions.append({"type": "signalisation", "nom": "voyant", "principale": True,
                          "points": [{"marquage": "X1", "rang": 0}, {"marquage": "X2", "rang": 1}]})
        z0 -= 10
    larg = min(d_col - 1, 10.5 * max(blocs, 1))
    for k in range(blocs):
        x0 = r - larg / 2 + k * larg / blocs
        pave(contacts, x0 + 0.3, r - 13, z0 - prof_bloc, x0 + larg / blocs - 0.3, r + 13, z0)
        rang = k + 1
        haut, bas = f"{rang}3", f"{rang}4"
        for m, y in ((haut, r + 9), (bas, r - 9)):
            cylindre(vis, "z", x0 + larg / blocs / 2, y, 1.9, z0 - prof_bloc - 0.01, z0 - prof_bloc, 16)
            rac[m] = _rac(x0 + larg / blocs / 2, y, P)
        fonctions.append({"type": "contact_no", "nom": f"contact-{rang}", "principale": not voyant and k == 0,
                          "points": [{"marquage": haut, "rang": 0}, {"marquage": bas, "rang": 1}]})
    percage = {"usinages": [{"type": "decoupe_ronde", "diametre": 22.3, "x": _r(r), "y": _r(r)}]}
    categorie = "voyant" if voyant else "bouton"
    return Resultat(c, L, H, P, rac, "porte", categorie, percage, fonctions, {}, -e_col, None)


def _presse_etoupe(v: dict[str, Any]) -> Resultat:
    """Presse-étoupe : filetage derrière la paroi (contre-écrou), embase et écrou à six pans, chapeau en dôme devant."""
    filetage = float(v["filetage"])
    plats = {12: 15.0, 16: 19.0, 20: 24.0, 25: 29.0, 32: 36.0, 40: 46.0, 50: 57.0, 63: 68.0}.get(int(filetage), filetage * 1.2)
    angles = plats / math.cos(math.pi / 6)
    L, H = plats, angles               # six pans, deux sommets en haut et en bas
    cx, cy = L / 2, H / 2
    e_ecrou = max(4.0, filetage * 0.25)
    h_chapeau = filetage * 0.55 + 6
    filet = v["longueur_filetage"]
    P = filet + 3 + e_ecrou + h_chapeau
    c = Corps()
    couleur = v["couleur"]
    metal = couleur == "metal"
    zp = -P + filet                    # plan de la paroi (appui de l'embase)
    cylindre(c.piece("filetage", couleur, metal=metal), "z", cx, cy, filetage / 2 * 0.98, -P, zp, 32)
    extrusion(c.piece("contre_ecrou", couleur, metal=metal), hexagone(cx, cy, angles * 0.98), "z", -P + 0.5,
              -P + 0.5 + max(2.5, filetage * 0.12))
    corps = c.piece("corps", couleur, metal=metal)
    extrusion(corps, hexagone(cx, cy, angles), "z", zp, zp + 3)
    extrusion(corps, hexagone(cx, cy, angles * 0.97), "z", zp + 3, zp + 3 + e_ecrou)
    chapeau = c.piece("chapeau", couleur, metal=metal)
    zc = zp + 3 + e_ecrou
    etages = 5
    for k in range(etages):  # dôme en gradins
        r0 = plats / 2 * (1 - 0.38 * k / etages)
        cylindre(chapeau, "z", cx, cy, r0, zc + h_chapeau * k / etages, zc + h_chapeau * (k + 1) / etages, 32)
    cylindre(c.piece("joint", "noir"), "z", cx, cy, filetage * 0.3, -0.6, 0.0, 24)
    percage = {"usinages": [{"type": "decoupe_ronde", "diametre": _r(filetage + 0.5), "x": _r(cx), "y": _r(cy)}]}
    serrage = {12: "3..6.5 mm", 16: "4.5..10 mm", 20: "6..12 mm", 25: "9..17 mm", 32: "11..21 mm", 40: "19..28 mm",
               50: "27..35 mm", 63: "34..45 mm"}.get(int(filetage))
    attributs = {"serrage": serrage} if serrage else {}
    return Resultat(c, L, H, P, {}, "autre", "mecanique/presse_etoupe", percage, [], attributs, zp, None)


RAILS = {"35x7.5": (35.0, 7.5), "35x15": (35.0, 15.0), "15x5.5": (15.0, 5.5)}


def _rail(v: dict[str, Any]) -> Resultat:
    L = v["longueur"]
    largeur, P = RAILS[v["profil"]]
    e = 1.0 if largeur < 20 else (1.5 if P > 10 else 1.0)
    aile = 5.0 if largeur > 20 else 2.5
    c = Corps()
    # profil chapeau (en z, y) : l'âme contre la plaque, les ailes devant
    w = largeur
    ame = w - 2 * aile             # largeur de l'âme (25 pour un rail 35)
    y0 = (w - ame) / 2
    pts = [(-P, y0), (-P, y0 + ame), (-e, y0 + ame), (-e, w), (0, w), (0, y0 + ame - e), (-P + e, y0 + ame - e),
           (-P + e, y0 + e), (0, y0 + e), (0, 0), (-e, 0), (-e, y0)]
    rail = c.piece("rail", "zinc", metal=True)
    extrusion(rail, pts, "x", 0, L)
    # trous oblongs de fixation (sombres, sur l'âme) tous les 25 mm comme un rail perforé
    if v["perfore"]:
        sombre = c.piece("trous", "anthracite")
        k = 12.5
        while k + 7.5 < L:
            pave(sombre, k - 7.5, w / 2 - 2.6, -P - 0.01, k + 7.5, w / 2 + 2.6, -P + e + 0.01)
            k += 25
    percage = {"usinages": [{"type": "taraudage", "filetage": "M5", "x": 25.0, "y": _r(w / 2), "pas": 250.0, "bout": 25.0}]}
    return Resultat(c, L, w, P, {}, None, "mecanique/rail", percage, [], {}, -P, None, profil_couche=True)


def _goulotte(v: dict[str, Any]) -> Resultat:
    L, w, P = v["longueur"], v["largeur"], v["profondeur"]
    e = 1.8
    c = Corps()
    teinte = v["couleur"]
    fond = c.piece("fond", teinte)
    pave(fond, 0, 0, -P, L, w, -P + e)
    doigts = c.piece("doigts", teinte)
    pas_doigt = v["pas_doigts"]
    fente = min(5.0, pas_doigt * 0.45)
    hauteur_doigts = P - e - 3
    for y0, y1 in ((0, e), (w - e, w)):
        pave(doigts, 0, y0, -P + e, L, y1, -P + e + 4)    # pied plein des parois
        x = 0.0
        while x < L - 0.01:
            x1 = min(x + pas_doigt - fente, L)
            pave(doigts, x, y0, -P + e + 4, x1, y1, -P + e + hauteur_doigts)
            x += pas_doigt
    couvercle = c.piece("couvercle", teinte)
    pave(couvercle, 0, -0.0, -3, L, w, 0)
    pave(c.piece("rainure", "gris_fonce"), 0, w / 2 - 1.2, -0.3, L, w / 2 + 1.2, 0.0)
    percage = {"usinages": [{"type": "taraudage", "filetage": "M4", "x": 50.0, "y": _r(w / 2), "pas": 500.0, "bout": 50.0}]}
    attributs = {}
    section = (w - 2 * e) * (P - e - 3)
    dims_extra = {"section_utile": _r(section)}
    r = Resultat(c, L, w, P, {}, None, "mecanique/goulotte", percage, [], attributs, -P, None, profil_couche=True)
    r.attributs = {}
    r._extra = dims_extra  # type: ignore[attr-defined]
    return r


def _profil(v: dict[str, Any]) -> Resultat:
    """Profil de côté dessiné, extrudé sur la largeur."""
    profil = controler_profil(v["points"])
    L = v["largeur"]
    H = max(p[1] for p in profil)
    P = max(p[0] for p in profil)
    if L > COTE_MAX or H > COTE_MAX or P > COTE_MAX:
        raise ErreurAtelier(msg("refus.atelier.profil_point", point=f"{P:g} × {H:g}"))
    c = Corps()
    extrusion(c.piece("corps", v["couleur"]), _profil_en_z(profil, P), "x", 0, L)
    yc = H / 2
    if v["face_avant"] != "aucune":
        # face la plus avancée du profil mise en couleur (nez d'un appareil modulaire, plastron)
        devant = [p for p in profil if abs(p[0] - P) < 1e-6]
        if len(devant) >= 2:
            y0, y1 = min(p[1] for p in devant), max(p[1] for p in devant)
            pave(c.piece("face", v["face_avant"]), 0.6, y0 + 0.6, -0.3, L - 0.6, y1 - 0.6, 0.0)
    if v["manette"] and P > 8 and H > 24 and L > 3:
        pave(c.piece("manette", "gris_fonce"), min(2.0, L * 0.15), yc - 8, -5, L - min(2.0, L * 0.15), yc + 3, 0.0)
        pave(c.piece("logement", "anthracite"), min(1.2, L * 0.1), yc - 10, -5.5, L - min(1.2, L * 0.1), yc + 5, -4.9)
    rail = yc if v["fixation"] == "rail_din_35" else None
    categorie = v.get("categorie_proposee") or ""
    return Resultat(c, L, H, P, {}, v["fixation"], categorie, None, [], {}, -P, rail, profil=profil)


@dataclass(frozen=True)
class Gabarit:
    code: str
    parametres: tuple[Parametre, ...]
    dessiner: Any

    def en_donnees(self) -> dict[str, Any]:
        return {"code": self.code, "parametres": [p.en_donnees() for p in self.parametres]}


FIXATIONS_PROFIL = ("rail_din_35", "rail_din_15", "vis", "porte", "aucune", "autre")

GABARITS: dict[str, Gabarit] = {g.code: g for g in (
    Gabarit("borne", (Parametre("largeur", 5.2, 2, 40), Parametre("hauteur", 59.2, 20, 160),
                      Parametre("profondeur", 39.5, 15, 120), Parametre("points_haut", 1, 1, 4, type="entier"),
                      Parametre("points_bas", 2, 1, 4, type="entier"), _c("couleur", "gris"),
                      _c("couleur_poussoir", "orange")), _borne),
    Gabarit("modulaire", (Parametre("modules", 1, 1, 24, type="entier"), Parametre("pas", 17.5, choix=(17.5, 18.0), type="choix"),
                          Parametre("hauteur", 85.0, 40, 160), Parametre("profondeur", 69.0, 40, 140),
                          Parametre("type", "disjoncteur", choix=("disjoncteur", "differentiel", "interrupteur", "contacteur", "bloc"), type="choix"),
                          Parametre("bornes_haut", True, type="booleen"), Parametre("bornes_bas", True, type="booleen"),
                          _c("couleur", "blanc")), _modulaire),
    Gabarit("boitier", (Parametre("largeur", 120.0, 10, 1200), Parametre("hauteur", 80.0, 10, 1200),
                        Parametre("profondeur", 60.0, 5, 600), Parametre("trou", 4.5, 2, 12), Parametre("marge", 6.0, 2, 60),
                        Parametre("bornes", 4, 0, 24, type="entier"), _c("couleur", "gris"), _c("couleur_couvercle", "anthracite")), _boitier),
    Gabarit("alimentation", (Parametre("largeur", 40.0, 18, 300), Parametre("hauteur", 125.0, 60, 250),
                             Parametre("profondeur", 120.0, 50, 200), Parametre("tension", 24.0, 5, 60),
                             Parametre("courant", 5.0, 0.1, 80), _c("couleur", "anthracite")), _alimentation),
    Gabarit("bouton", (Parametre("type", "poussoir", choix=("poussoir", "voyant", "arret_urgence"), type="choix"),
                       Parametre("collerette", 29.7, 26, 60), Parametre("blocs", 1, 0, 3, type="entier"), _c("couleur", "vert"),
                       Parametre("collerette_metal", True, type="booleen")), _bouton),
    Gabarit("presse_etoupe", (Parametre("filetage", 20, choix=(12, 16, 20, 25, 32, 40, 50, 63), type="choix"),
                              Parametre("longueur_filetage", 9.0, 4, 30), _c("couleur", "gris")), _presse_etoupe),
    Gabarit("rail", (Parametre("longueur", 2000.0, 50, COTE_MAX), Parametre("profil", "35x7.5", choix=tuple(RAILS), type="choix"),
                     Parametre("perfore", True, type="booleen")), _rail),
    Gabarit("goulotte", (Parametre("longueur", 2000.0, 50, COTE_MAX), Parametre("largeur", 40.0, 15, 200),
                         Parametre("profondeur", 60.0, 15, 200), Parametre("pas_doigts", 12.0, 6, 40), _c("couleur", "gris")), _goulotte),
    Gabarit("profil", (Parametre("largeur", 17.5, 1, COTE_MAX), Parametre("points", None, type="profil"), _c("couleur", "blanc"),
                       Parametre("face_avant", "aucune", choix=("aucune", *COULEURS_CORPS), type="choix"),
                       Parametre("manette", False, type="booleen"),
                       Parametre("fixation", "rail_din_35", choix=FIXATIONS_PROFIL, type="choix")), _profil),
)}


def dessiner(code: str, valeurs: dict[str, Any] | None = None) -> Resultat:
    """Gabarit `code` aux paramètres `valeurs` (les absents prennent leur défaut) → résultat contrôlé."""
    g = GABARITS.get(code)
    if g is None:
        raise ErreurAtelier(msg("refus.atelier.gabarit", code=str(code), liste=", ".join(GABARITS)))
    valeurs = valeurs or {}
    lus: dict[str, Any] = {}
    for p in g.parametres:
        if p.type == "profil":
            lus[p.nom] = valeurs.get(p.nom) or profil_modulaire()
        else:
            lus[p.nom] = p.lire(valeurs)
    r = g.dessiner(lus)
    if r.corps.sommets > SOMMETS_MAX:
        raise ErreurAtelier(msg("refus.atelier.trop_fin", n=r.corps.sommets, max=SOMMETS_MAX))
    bmin, bmax = r.corps.boite()
    # Le modèle tient exactement dans le pavé de l'article (contrôle bibliotheque.modele_3d muet)
    for i, cote in enumerate((r.largeur, r.hauteur, r.profondeur)):
        assert abs((bmax[i] - bmin[i]) - cote) < 0.05, (code, i, bmax[i] - bmin[i], cote)
    return r


def parametres_lus(code: str, valeurs: dict[str, Any] | None) -> dict[str, Any]:
    """Paramètres retenus (défauts compris), tels qu'ils se gardent à côté de l'article pour le redessiner."""
    g = GABARITS[code]
    return {p.nom: (controler_profil(valeurs.get(p.nom) or profil_modulaire()) if p.type == "profil" else p.lire(valeurs or {}))
            for p in g.parametres}


def dimensions(r: Resultat) -> dict[str, Any]:
    d = r.dimensions()
    d.update(getattr(r, "_extra", {}))
    return d


__all__ = ["COULEURS", "ErreurAtelier", "GABARITS", "Corps", "Piece", "Resultat", "controler_profil", "dessiner",
           "dimensions", "glb", "parametres_lus", "profil_modulaire", "trianguler"]
