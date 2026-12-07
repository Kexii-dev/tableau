"""Modèles 3D d'article (Pro Panel, étape 4), comme les macros 3D d'article d'EPLAN Pro Panel : lecture **sûre** des
fichiers glTF binaire (`.glb`) et STL, maillage, placement sur le pavé de l'article.

Un article de la bibliothèque peut citer un fichier de `bibliotheque/modeles_3d/` (`modele_3d.fichier`). Le fichier
est lu et contrôlé à la lecture de la bibliothèque (`tableau.bibliotheque.lecture`), chargé en base avec elle (table
`modele_3d`, par empreinte SHA-256) et entre dans son empreinte. La visionneuse l'affiche à la place du pavé, l'export
glTF de l'armoire en copie les primitives ; les collisions, la nomenclature et l'export STEP gardent le pavé (les
dimensions de l'article).

**Contrôles** (tout écart refuse le fichier, la bibliothèque n'est pas chargée) :

- taille au plus `TAILLE_MAX` octets, au plus `SOMMETS_MAX` sommets ;
- glb : en-tête (« glTF », version 2, longueur totale exacte), morceaux JSON puis binaire dans le fichier, JSON
  glTF 2.0 ; **aucune URI** (ni externe ni `data:`) : seul le morceau binaire embarqué est admis ; aucune extension
  requise (`extensionsRequired` : Draco, meshopt… demanderaient un décodeur) ; chaque vue de tampon dans le tampon,
  chaque accesseur dans sa vue (pas d'accesseur creux), indices et références dans les bornes ; triangles seulement
  (les points et les lignes sont ignorés) ; coordonnées finies ;
- STL : binaire (longueur exacte 84 + 50 × triangles) ou texte (`solid … endsolid`, sommets par trois).

**Repère** : celui de la scène 3D (`tableau.db.depot_3d`, mm, x à droite, y en haut, z vers l'avant), qui est aussi
celui de glTF ; un STL est souvent « z en haut » : `rotation: [-90, 0, 0]` le redresse.
"""

from __future__ import annotations

import json
import math
import re
import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

TAILLE_MAX = 4 * 1024 * 1024
"""Taille maximale d'un fichier de modèle 3D (octets) : un modèle d'article reste simple (boîte englobante,
quelques détails), comme les macros 3D allégées d'EPLAN."""
SOMMETS_MAX = 200_000
PROFONDEUR_NOEUDS = 32
UNITES = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "in": 25.4}
UNITE_DEFAUT = {"glb": "m", "stl": "mm"}
DOSSIER = "modeles_3d"

MAGIE = 0x46546C67
JSON_CHUNK = 0x4E4F534A
BIN_CHUNK = 0x004E4942
COMPOSANTS = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NOMBRES = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}

Point = tuple[float, float, float]
Matrice = list[list[float]]
"""Matrice 4 × 4 en lignes (`m[ligne][colonne]`), vecteurs en colonne."""


class ErreurModele3D(ValueError):
    """Fichier de modèle 3D refusé."""


@dataclass
class Primitive:
    """Triangles d'un maillage, dans les coordonnées et l'unité du fichier (transformations des nœuds appliquées)."""

    positions: list[Point]
    indices: list[int]
    normales: list[Point] | None = None
    couleur: tuple[float, float, float, float] | None = None
    """Couleur de base (linéaire, glTF `baseColorFactor`) ; None : celle du type d'objet."""


@dataclass
class Maillage:
    format: str
    primitives: list[Primitive] = field(default_factory=list)

    @property
    def sommets(self) -> int:
        return sum(len(p.positions) for p in self.primitives)

    @property
    def triangles(self) -> int:
        return sum(len(p.indices) // 3 for p in self.primitives)


# --- matrices -------------------------------------------------------------------------------------------------


def identite() -> Matrice:
    return [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]


def produit(a: Matrice, b: Matrice) -> Matrice:
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def translation(x: float, y: float, z: float) -> Matrice:
    m = identite()
    m[0][3], m[1][3], m[2][3] = x, y, z
    return m


def echelle(s: float) -> Matrice:
    m = identite()
    m[0][0] = m[1][1] = m[2][2] = s
    return m


def rotation_axe(axe: str, degres: float) -> Matrice:
    a = math.radians(degres)
    # Valeurs exactes pour les quarts de tour (les plus courants) : pas de 6e-17 dans les fichiers.
    c, s = (round(math.cos(a)), round(math.sin(a))) if degres % 90 == 0 else (math.cos(a), math.sin(a))
    m = identite()
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axe]
    m[i][i], m[i][j], m[j][i], m[j][j] = c, -s, s, c
    return m


def rotation_xyz(r: tuple[float, float, float]) -> Matrice:
    """Rotation de `r[0]` degrés autour de x, puis `r[1]` autour de y, puis `r[2]` autour de z."""
    return produit(rotation_axe("z", r[2]), produit(rotation_axe("y", r[1]), rotation_axe("x", r[0])))


def appliquer(m: Matrice, p: Point) -> Point:
    return tuple(m[i][0] * p[0] + m[i][1] * p[1] + m[i][2] * p[2] + m[i][3] for i in range(3))  # type: ignore[return-value]


def colonnes(m: Matrice, chiffres: int = 9) -> list[float]:
    """Matrice en 16 nombres par colonnes (glTF `matrix`, three.js `Matrix4.fromArray`)."""
    return [round(m[i][j], chiffres) + 0.0 for j in range(4) for i in range(4)]


def depuis_colonnes(v: list[float]) -> Matrice:
    return [[float(v[j * 4 + i]) for j in range(4)] for i in range(4)]


def _trs(n: dict[str, Any]) -> Matrice:
    if "matrix" in n:
        v = n["matrix"]
        if not (isinstance(v, list) and len(v) == 16 and all(_nombre(x) for x in v)):
            raise ErreurModele3D("nœud : `matrix` de 16 nombres attendu")
        return depuis_colonnes(v)
    t = n.get("translation", [0, 0, 0])
    q = n.get("rotation", [0, 0, 0, 1])
    s = n.get("scale", [1, 1, 1])
    for v, k in ((t, 3), (q, 4), (s, 3)):
        if not (isinstance(v, list) and len(v) == k and all(_nombre(x) for x in v)):
            raise ErreurModele3D("nœud : translation, rotation ou échelle invalide")
    x, y, z, w = q
    r = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    m = identite()
    for i in range(3):
        for j in range(3):
            m[i][j] = r[i][j] * s[j]
        m[i][3] = t[i]
    return m


def _normale(m: Matrice) -> list[list[float]]:
    """Matrice des normales : inverse transposée de la partie 3 × 3."""
    a = [row[:3] for row in m[:3]]
    det = (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
           + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))
    if abs(det) < 1e-12:
        raise ErreurModele3D("nœud : transformation dégénérée")
    cof = [[(a[(i + 1) % 3][(j + 1) % 3] * a[(i + 2) % 3][(j + 2) % 3] - a[(i + 1) % 3][(j + 2) % 3] * a[(i + 2) % 3][(j + 1) % 3]) / det
            for j in range(3)] for i in range(3)]
    return cof  # cofacteurs / det = inverse transposée


# --- lecture --------------------------------------------------------------------------------------------------


def _nombre(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _entier(x: Any, borne: int, quoi: str) -> int:
    if not isinstance(x, int) or isinstance(x, bool) or not 0 <= x < borne:
        raise ErreurModele3D(f"{quoi} : référence {x!r} hors bornes")
    return x


def format_de(fichier: str) -> str:
    suffixe = Path(fichier).suffix.lower()
    if suffixe not in (".glb", ".stl"):
        raise ErreurModele3D(f"{fichier} : format non pris en charge ({suffixe or 'sans extension'}) ; .glb ou .stl attendus")
    return suffixe[1:]


def lire(contenu: bytes, format: str) -> Maillage:
    """Fichier glb ou STL → maillage contrôlé (ErreurModele3D sinon)."""
    if len(contenu) > TAILLE_MAX:
        raise ErreurModele3D(f"fichier de {len(contenu)} octets : au plus {TAILLE_MAX} admis")
    m = _lire_glb(contenu) if format == "glb" else _lire_stl(contenu)
    if not m.triangles:
        raise ErreurModele3D("aucun triangle")
    if m.sommets > SOMMETS_MAX:
        raise ErreurModele3D(f"{m.sommets} sommets : au plus {SOMMETS_MAX} admis")
    for p in m.primitives:
        if not all(math.isfinite(c) for v in p.positions for c in v):
            raise ErreurModele3D("coordonnée non finie")
    return m


def _uris(x: Any) -> bool:
    if isinstance(x, dict):
        return "uri" in x or any(_uris(v) for v in x.values())
    if isinstance(x, list):
        return any(_uris(v) for v in x)
    return False


def _liste(g: dict[str, Any], cle: str) -> list[dict[str, Any]]:
    v = g.get(cle, [])
    if not isinstance(v, list) or not all(isinstance(x, dict) for x in v):
        raise ErreurModele3D(f"glTF : `{cle}` doit être une liste d'objets")
    return v


def entetes_glb(contenu: bytes) -> tuple[dict[str, Any], bytes]:
    """En-tête et morceaux d'un .glb contrôlés → (JSON glTF, morceau binaire, vide s'il n'y en a pas)."""
    if len(contenu) < 20:
        raise ErreurModele3D("glb : fichier trop court")
    magie, version, total = struct.unpack_from("<III", contenu, 0)
    if magie != MAGIE:
        raise ErreurModele3D("glb : en-tête « glTF » absent (pas un glTF binaire)")
    if version != 2:
        raise ErreurModele3D(f"glb : version {version}, 2 attendue")
    if total != len(contenu):
        raise ErreurModele3D(f"glb : longueur annoncée {total}, fichier de {len(contenu)} octets")
    n, type_ = struct.unpack_from("<II", contenu, 12)
    if type_ != JSON_CHUNK or 20 + n > total:
        raise ErreurModele3D("glb : morceau JSON absent ou hors du fichier")
    try:
        g = json.loads(contenu[20:20 + n].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ErreurModele3D(f"glb : JSON illisible ({exc})") from None
    if not isinstance(g, dict):
        raise ErreurModele3D("glb : le JSON doit être un objet")
    binaire = b""
    pos = 20 + n + (-n % 4)
    if pos + 8 <= total:
        n2, type2 = struct.unpack_from("<II", contenu, pos)
        if type2 != BIN_CHUNK or pos + 8 + n2 > total:
            raise ErreurModele3D("glb : morceau binaire invalide ou hors du fichier")
        binaire = contenu[pos + 8:pos + 8 + n2]
    elif pos < total and contenu[pos:].strip(b"\0 "):
        raise ErreurModele3D("glb : octets après le morceau JSON")
    asset = g.get("asset")
    if not isinstance(asset, dict) or not str(asset.get("version", "")).startswith("2"):
        raise ErreurModele3D("glTF : `asset.version` 2.0 attendue")
    if _uris(g):
        raise ErreurModele3D("glTF : URI interdite (fichier externe ou data:) ; seul le binaire embarqué est admis")
    requises = g.get("extensionsRequired") or []
    if requises:
        raise ErreurModele3D(f"glTF : extension requise non prise en charge ({', '.join(map(str, requises))})")
    return g, binaire


def _lire_glb(contenu: bytes) -> Maillage:
    g, binaire = entetes_glb(contenu)
    buffers, vues, accesseurs = _liste(g, "buffers"), _liste(g, "bufferViews"), _liste(g, "accessors")
    if len(buffers) > 1:
        raise ErreurModele3D("glTF : un seul tampon (le binaire embarqué) admis")
    if buffers:
        bl = buffers[0].get("byteLength")
        if not isinstance(bl, int) or bl < 0 or bl > len(binaire):
            raise ErreurModele3D("glTF : tampon plus long que le morceau binaire")
    for i, v in enumerate(vues):
        _entier(v.get("buffer"), len(buffers), f"vue de tampon {i}")
        debut, longueur = v.get("byteOffset", 0), v.get("byteLength")
        if not (isinstance(debut, int) and isinstance(longueur, int) and debut >= 0 and longueur >= 0
                and debut + longueur <= buffers[0]["byteLength"]):
            raise ErreurModele3D(f"glTF : vue de tampon {i} hors du tampon")
        pas = v.get("byteStride")
        if pas is not None and (not isinstance(pas, int) or not 4 <= pas <= 252 or pas % 4):
            raise ErreurModele3D(f"glTF : vue de tampon {i} : byteStride invalide")
    for i, a in enumerate(accesseurs):
        _controler_accesseur(i, a, vues)
    for i, im in enumerate(_liste(g, "images")):
        _entier(im.get("bufferView"), len(vues), f"image {i}")

    def lire_acc(i: Any) -> list[tuple]:
        a = accesseurs[_entier(i, len(accesseurs), "accesseur")]
        v = vues[a["bufferView"]]
        fmt, taille = COMPOSANTS[a["componentType"]]
        n = NOMBRES[a["type"]]
        elem = taille * n
        pas = v.get("byteStride") or elem
        debut = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return [struct.unpack_from(f"<{n}{fmt}", binaire, debut + k * pas) for k in range(a["count"])]

    materiaux = _liste(g, "materials")
    maillages = _liste(g, "meshes")
    noeuds = _liste(g, "nodes")
    scenes = _liste(g, "scenes")
    # Un nœud n'a qu'un parent (glTF 2.0, § 3.5.3) : un enfant cité deux fois ferait parcourir son sous-arbre
    # autant de fois, et une chaîne de tels nœuds doublerait le parcours à chaque niveau.
    parents: dict[int, int] = {}
    for k, n in enumerate(noeuds):
        enfants_k = n.get("children", [])
        if not isinstance(enfants_k, list):
            raise ErreurModele3D(f"glTF : nœud {k} : `children` doit être une liste")
        for c in enfants_k:
            c = _entier(c, len(noeuds), "nœud")
            if c in parents:
                raise ErreurModele3D(f"glTF : nœud {c} cité plusieurs fois comme enfant (un seul parent admis)")
            parents[c] = k
    if scenes:
        racines = scenes[_entier(g.get("scene", 0), len(scenes), "scène")].get("nodes", [])
    else:
        racines = [i for i in range(len(noeuds)) if i not in parents]
    m = Maillage("glb")
    sommets = 0
    vus: set[int] = set()

    def visiter(i: Any, parent: Matrice, chemin: tuple[int, ...]) -> None:
        nonlocal sommets
        i = _entier(i, len(noeuds), "nœud")
        if i in chemin or len(chemin) > PROFONDEUR_NOEUDS:
            raise ErreurModele3D("glTF : nœuds en boucle ou trop imbriqués")
        if i in vus:  # chaque nœud au plus une fois : le parcours reste borné par le nombre de nœuds
            raise ErreurModele3D(f"glTF : nœud {i} atteint plusieurs fois")
        vus.add(i)
        n = noeuds[i]
        monde = produit(parent, _trs(n))
        if "mesh" in n:
            for pr in _liste(maillages[_entier(n["mesh"], len(maillages), "maillage")], "primitives"):
                mode = pr.get("mode", 4)
                if mode not in (4, 5, 6):
                    continue  # points, lignes : pas de surface
                attributs = pr.get("attributes") or {}
                if "POSITION" not in attributs:
                    raise ErreurModele3D("glTF : primitive sans POSITION")
                ip = _entier(attributs["POSITION"], len(accesseurs), "accesseur")
                if accesseurs[ip]["componentType"] != 5126 or accesseurs[ip]["type"] != "VEC3":
                    raise ErreurModele3D("glTF : POSITION doit être en VEC3 flottants")
                sommets += accesseurs[ip]["count"]
                if sommets > SOMMETS_MAX:
                    raise ErreurModele3D(f"plus de {SOMMETS_MAX} sommets")
                positions = [appliquer(monde, p) for p in lire_acc(ip)]
                normales = None
                if "NORMAL" in attributs:
                    iN = _entier(attributs["NORMAL"], len(accesseurs), "accesseur")
                    if accesseurs[iN]["componentType"] == 5126 and accesseurs[iN]["type"] == "VEC3" \
                            and accesseurs[iN]["count"] == len(positions):
                        mn = _normale(monde)
                        normales = []
                        for nx, ny, nz in lire_acc(iN):
                            v = [mn[k][0] * nx + mn[k][1] * ny + mn[k][2] * nz for k in range(3)]
                            lg = math.sqrt(sum(c * c for c in v)) or 1.0
                            normales.append(tuple(c / lg for c in v))
                if "indices" in pr:
                    ii = _entier(pr["indices"], len(accesseurs), "accesseur")
                    if accesseurs[ii]["type"] != "SCALAR" or accesseurs[ii]["componentType"] not in (5121, 5123, 5125):
                        raise ErreurModele3D("glTF : indices entiers non signés attendus")
                    indices = [x[0] for x in lire_acc(ii)]
                    if any(x >= len(positions) for x in indices):
                        raise ErreurModele3D("glTF : indice hors des sommets")
                else:
                    indices = list(range(len(positions)))
                indices = _triangles(indices, mode)
                couleur = None
                if "material" in pr:
                    mat = materiaux[_entier(pr["material"], len(materiaux), "matériau")]
                    f = (mat.get("pbrMetallicRoughness") or {}).get("baseColorFactor")
                    if isinstance(f, list) and len(f) == 4 and all(_nombre(x) for x in f):
                        couleur = tuple(float(x) for x in f)
                if indices:
                    m.primitives.append(Primitive(positions, indices, normales, couleur))  # type: ignore[arg-type]
        for c in n.get("children", []):
            visiter(c, monde, (*chemin, i))

    if not isinstance(racines, list):
        raise ErreurModele3D("glTF : scène invalide")
    for r in racines:
        visiter(r, identite(), ())
    return m


def _controler_accesseur(i: int, a: dict[str, Any], vues: list[dict[str, Any]]) -> None:
    if "sparse" in a:
        raise ErreurModele3D(f"glTF : accesseur {i} creux (sparse) non pris en charge")
    if "bufferView" not in a:
        raise ErreurModele3D(f"glTF : accesseur {i} sans vue de tampon")
    v = vues[_entier(a["bufferView"], len(vues), f"accesseur {i}")]
    if a.get("componentType") not in COMPOSANTS or a.get("type") not in NOMBRES:
        raise ErreurModele3D(f"glTF : accesseur {i} : type de composant inconnu")
    count, decalage = a.get("count"), a.get("byteOffset", 0)
    if not isinstance(count, int) or count < 1 or not isinstance(decalage, int) or decalage < 0:
        raise ErreurModele3D(f"glTF : accesseur {i} : nombre ou décalage invalide")
    elem = COMPOSANTS[a["componentType"]][1] * NOMBRES[a["type"]]
    pas = v.get("byteStride") or elem
    if pas < elem or decalage + pas * (count - 1) + elem > v["byteLength"]:
        raise ErreurModele3D(f"glTF : accesseur {i} hors de sa vue de tampon")


def _triangles(indices: list[int], mode: int) -> list[int]:
    if mode == 4:
        return indices[: len(indices) - len(indices) % 3]
    sortie: list[int] = []
    for k in range(len(indices) - 2):
        if mode == 5:
            a, b, c = (indices[k], indices[k + 1], indices[k + 2]) if k % 2 == 0 else (indices[k + 1], indices[k], indices[k + 2])
        else:
            a, b, c = indices[0], indices[k + 1], indices[k + 2]
        sortie += [a, b, c]
    return sortie


_SOMMET = re.compile(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)")


def _lire_stl(contenu: bytes) -> Maillage:
    if len(contenu) >= 84:
        (n,) = struct.unpack_from("<I", contenu, 80)
        if 84 + 50 * n == len(contenu):
            positions: list[Point] = []
            normales: list[Point] = []
            for k in range(n):
                v = struct.unpack_from("<12f", contenu, 84 + 50 * k)
                positions += [v[3:6], v[6:9], v[9:12]]
                normales += [_normale_face(v[3:6], v[6:9], v[9:12])] * 3
            return Maillage("stl", [Primitive(positions, list(range(len(positions))), normales)])
    debut = contenu.lstrip()[:5].lower()
    if debut != b"solid":
        raise ErreurModele3D("STL : ni binaire (longueur 84 + 50 × triangles) ni texte (« solid »)")
    try:
        positions = [(float(x), float(y), float(z)) for x, y, z in _SOMMET.findall(contenu)]
    except ValueError:
        raise ErreurModele3D("STL : coordonnée illisible") from None
    if len(positions) % 3:
        raise ErreurModele3D("STL : sommets qui ne vont pas par trois")
    if len(positions) > SOMMETS_MAX:
        raise ErreurModele3D(f"plus de {SOMMETS_MAX} sommets")
    normales = []
    for k in range(0, len(positions), 3):
        normales += [_normale_face(*positions[k:k + 3])] * 3
    return Maillage("stl", [Primitive(positions, list(range(len(positions))), normales)])


def _normale_face(a: Point, b: Point, c: Point) -> Point:
    u = [b[i] - a[i] for i in range(3)]
    v = [c[i] - a[i] for i in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    lg = math.sqrt(sum(x * x for x in n))
    return (n[0] / lg, n[1] / lg, n[2] / lg) if lg > 0 else (0.0, 0.0, 1.0)


# --- placement --------------------------------------------------------------------------------------------------


def matrice_modele(unite: str | None, format: str, rotation: tuple[float, float, float]) -> Matrice:
    """Coordonnées du fichier → mm, tournées (repère de la scène, avant la pose)."""
    return produit(rotation_xyz(tuple(rotation)), echelle(UNITES[unite or UNITE_DEFAUT[format]]))


def boite(maillage: Maillage, m: Matrice) -> tuple[Point, Point]:
    pts = [appliquer(m, p) for pr in maillage.primitives for p in pr.positions]
    return (tuple(round(min(p[i] for p in pts), 4) for i in range(3)),  # type: ignore[return-value]
            tuple(round(max(p[i] for p in pts), 4) for i in range(3)))


# --- appui sur le rail ----------------------------------------------------------------------------------------

PROFIL_RAIL = {"rail_din_35": 7.5, "rail_din_15": 5.5}
"""Profondeur du profil chapeau (mm) où plonge le crochet d'un appareil clipsé : rail 35 × 7,5 et 15 × 5,5."""
PROFIL_RAIL_MAX = {"rail_din_35": 15.0, "rail_din_15": 5.5}
"""Profondeur la plus grande du profil pour une fixation (le rail 35 × 15 est le plus profond des rails de 35)."""
MARGE_APPUI = 3.0
"""Marge (mm) ajoutée à la profondeur du profil pour chercher le plan d'appui en avant du fond du modèle."""
ECART_APPUI = 0.5
"""Le plan d'appui est au moins à cet écart (mm) en avant du fond : un fond plat n'est pas un crochet."""
EPAISSEUR_APPUI = 0.5
"""Faces presque coplanaires (maillage, dépouilles) regroupées en un seul plan sur cette épaisseur (mm)."""
PART_APPUI = 0.25
"""Le plan d'appui couvre au moins cette part de la face arrière de la boîte (largeur × hauteur)."""


def appui_rail(maillage: Maillage, m: Matrice, fixation: str) -> dict[str, float] | None:
    """Plan d'appui d'un appareil clipsé sur un rail DIN, sur le maillage tourné (`m` : fichier → mm, repère de
    la scène) : la plus grande surface plane tournée vers l'arrière (normale vers −z), dans les derniers
    `PROFIL_RAIL` + `MARGE_APPUI` mm de la boîte et en avant du fond (le crochet plonge dans le profil derrière
    elle). Rend `hauteur` (mm, face avant de la boîte → plan d'appui : la profondeur de l'article au-dessus du
    rail, `dimensions.profondeur`) et `axe` (mm, axe du rail depuis le bas de la boîte : milieu de ce qui dépasse
    derrière le plan), ou None si aucune face n'est assez grande (le modèle ne touche pas le rail, ou n'a pas de
    crochet : la boîte fait foi)."""
    if fixation not in PROFIL_RAIL:
        return None
    faces: list[tuple[float, float]] = []  # (z, aire projetée)
    pts: list[list[Point]] = [[appliquer(m, p) for p in pr.positions] for pr in maillage.primitives]
    tous = [p for ps in pts for p in ps]
    if not tous:
        return None
    zmin, zmax = min(p[2] for p in tous), max(p[2] for p in tous)
    ymin, ymax = min(p[1] for p in tous), max(p[1] for p in tous)
    xmin, xmax = min(p[0] for p in tous), max(p[0] for p in tous)
    fenetre = PROFIL_RAIL[fixation] + MARGE_APPUI
    for pr, ps in zip(maillage.primitives, pts, strict=True):
        for i in range(0, len(pr.indices) - 2, 3):
            a, b, c = ps[pr.indices[i]], ps[pr.indices[i + 1]], ps[pr.indices[i + 2]]
            u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
            nz = u[0] * v[1] - u[1] * v[0]  # 2 × aire projetée sur le plan xy, signée (normale vers −z : < 0)
            n = math.sqrt((u[1] * v[2] - u[2] * v[1]) ** 2 + (u[2] * v[0] - u[0] * v[2]) ** 2 + nz * nz)
            if n <= 0 or nz > -0.95 * n:
                continue
            z = (a[2] + b[2] + c[2]) / 3
            if zmin + ECART_APPUI <= z <= zmin + fenetre:
                faces.append((z, -nz / 2))
    if not faces:
        return None
    faces.sort()
    # Tranche de EPAISSEUR_APPUI la plus fournie ; le plan d'appui en est la face la plus en arrière qui compte
    # (≥ 10 % de la tranche) : c'est elle qui repose sur le rail.
    meilleur, debut, j, somme = (0.0, 0, 0), 0, 0, 0.0
    for debut in range(len(faces)):
        while j < len(faces) and faces[j][0] <= faces[debut][0] + EPAISSEUR_APPUI:
            somme += faces[j][1]
            j += 1
        if somme > meilleur[0]:
            meilleur = (somme, debut, j)
        somme -= faces[debut][1]
    total, i0, i1 = meilleur
    if total < PART_APPUI * (xmax - xmin) * (ymax - ymin):
        return None
    tranches: dict[float, float] = {}
    for z, aire in faces[i0:i1]:
        tranches[round(z, 1)] = tranches.get(round(z, 1), 0.0) + aire
    plan = min(z for z, aire in tranches.items() if aire >= 0.1 * total)
    # axe du rail : milieu de ce qui dépasse derrière le plan d'appui (le crochet)
    derriere = [p[1] for p in tous if p[2] < plan - 0.2]
    axe = (min(derriere) + max(derriere)) / 2 - ymin if derriere else (ymax - ymin) / 2
    return {"hauteur": round(zmax - plan, 1), "axe": round(axe, 1)}


def matrice_placement(modele: dict[str, Any], pave: tuple[float, float, float, float, float, float], rotation: int = 0) -> Matrice:
    """Coordonnées du fichier → scène (mm) pour un pavé (x, y, z, largeur, hauteur, profondeur ; porte fermée) posé
    avec la `rotation` de l'implantation (0, 90, 180, 270, sens trigonométrique vu de face) : le point `origine`
    du modèle sur le coin bas gauche avant de l'article non tourné, puis l'article tourné autour de son centre."""
    x, y, z, w, h, p = pave
    lng, ht = (h, w) if rotation in (90, 270) else (w, h)
    (x0, y0, _), (_, _, z1) = modele["boite"]
    origine = modele.get("origine") or (x0, y0, z1)
    m = matrice_modele(modele.get("unite"), modele["format"], tuple(modele.get("rotation") or (0, 0, 0)))
    m = produit(translation(-origine[0] - lng / 2, -origine[1] - ht / 2, -origine[2]), m)
    m = produit(rotation_axe("z", rotation), m)
    return produit(translation(x + w / 2, y + h / 2, z + p), m)


def lire_fichier(dossier_bibliotheque: Path, modele: Any) -> tuple[dict[str, Any], bytes]:
    """Lit le fichier d'un `modele_3d` d'article (chemin sous `bibliotheque/modeles_3d/`) → (champs calculés :
    format, empreinte, taille, boite, source — et `step`, le fichier STEP d'origine ; contenu stocké : le fichier,
    ou le maillage glTF d'un STEP). ErreurModele3D si le fichier manque ou est refusé. Un STEP sans OpenCASCADE :
    `format` None, contenu vide (rien à stocker, l'article garde sa boîte)."""
    import hashlib

    base = (dossier_bibliotheque / DOSSIER).resolve()
    chemin = (dossier_bibliotheque / modele.fichier).resolve()
    if not chemin.is_relative_to(base):
        raise ErreurModele3D(f"{modele.fichier} : hors du dossier {DOSSIER}/")
    if not chemin.is_file():
        raise ErreurModele3D(f"{modele.fichier} : fichier introuvable")
    taille = chemin.stat().st_size
    if taille > TAILLE_MAX:
        raise ErreurModele3D(f"{modele.fichier} : {taille} octets, au plus {TAILLE_MAX} admis")
    contenu = chemin.read_bytes()
    empreinte = hashlib.sha256(contenu).hexdigest()
    from tableau.bibliotheque import step

    if step.est_step(modele.fichier):
        # STEP de fabricant : maillé par OpenCASCADE (processus séparé) ; sans lui, l'article garde sa boîte (seuls
        # l'empreinte et la taille du fichier sont notées : la version suit le fichier).
        if not step.disponible():
            return {"format": None, "empreinte": empreinte, "taille": len(contenu), "boite": None, "source": None}, b""
        try:
            glb = step.convertir(contenu)
        except ErreurModele3D as exc:
            raise ErreurModele3D(f"{modele.fichier} : {exc}") from None
        b = boite(lire(glb, "glb"), matrice_modele(None, "glb", modele.rotation))
        return {"format": "glb", "empreinte": empreinte, "taille": len(contenu), "boite": b, "source": "step",
                "step": contenu}, glb
    format = format_de(modele.fichier)
    try:
        maillage = lire(contenu, format)
    except ErreurModele3D as exc:
        raise ErreurModele3D(f"{modele.fichier} : {exc}") from None
    b = boite(maillage, matrice_modele(modele.unite, format, modele.rotation))
    return {"format": format, "empreinte": empreinte, "taille": len(contenu), "boite": b, "source": None}, contenu


__all__ = ["DOSSIER", "PROFIL_RAIL", "PROFIL_RAIL_MAX", "SOMMETS_MAX", "TAILLE_MAX", "ErreurModele3D", "Maillage", "Primitive", "boite", "colonnes", "depuis_colonnes",
           "appui_rail", "entetes_glb", "format_de", "lire", "lire_fichier", "matrice_modele", "matrice_placement", "produit",
           "translation"]
