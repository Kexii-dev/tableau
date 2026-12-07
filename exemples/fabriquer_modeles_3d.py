"""Fabrique les modèles 3D d'article du profil de démonstration (Pro Panel, étape 4), faits pour tableau et versés au
domaine public (CC0 1.0, voir `profil-demo/bibliotheque/modeles_3d/LICENCE.txt`) :

- `relais-6.2.glb` (glTF binaire, mètres) : relais d'interface 6,2 × 90 × 70 mm de `volta:RL-24-1W` — corps, tête
  avant, voyant jaune, étiquette bleue (une couleur par primitive) ;
- `voyant-22.stl` (STL binaire, mm) : voyant 22 mm de `volta:LED-22-GN` — collerette Ø 30 × 5 mm, corps Ø 22 × 40 mm.

    uv run python exemples/fabriquer_modeles_3d.py        (réécrit les deux fichiers)
"""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent / "profil-demo" / "bibliotheque" / "modeles_3d"


def _boite(x0, y0, z0, x1, y1, z1):
    """Boîte : 24 sommets (positions, normales) et 36 indices, faces vers l'extérieur."""
    faces = [((1, 0, 0), [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]),
             ((-1, 0, 0), [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)]),
             ((0, 1, 0), [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)]),
             ((0, -1, 0), [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]),
             ((0, 0, 1), [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]),
             ((0, 0, -1), [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)])]
    pos, nor, ind = [], [], []
    for n, coins in faces:
        b = len(pos)
        pos += coins
        nor += [n] * 4
        ind += [b, b + 1, b + 2, b, b + 2, b + 3]
    return pos, nor, ind


def _glb(parties: list[tuple[str, tuple, tuple[float, float, float, float]]], echelle: float) -> bytes:
    """Un maillage, une primitive par partie (nom, boîte en mm, couleur linéaire) ; coordonnées × `echelle`."""
    binaire = bytearray()
    g = {"asset": {"version": "2.0", "generator": "tableau (exemples/fabriquer_modeles_3d.py)", "copyright": "CC0 1.0"},
         "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": "relais", "mesh": 0}],
         "meshes": [{"name": "relais", "primitives": []}], "materials": [], "accessors": [], "bufferViews": [],
         "buffers": []}
    for nom, b, couleur in parties:
        pos, nor, ind = _boite(*(c * echelle for c in b))
        for donnees, cible, comp, type_, n in ((pos, 34962, "f", "VEC3", 3), (nor, 34962, "f", "VEC3", 3), (ind, 34963, "H", "SCALAR", 1)):
            plat = [c for v in donnees for c in v] if n > 1 else donnees
            octets = struct.pack(f"<{len(plat)}{comp}", *plat)
            g["bufferViews"].append({"buffer": 0, "byteOffset": len(binaire), "byteLength": len(octets), "target": cible})
            binaire += octets + b"\0" * (-len(octets) % 4)
            acc = {"bufferView": len(g["bufferViews"]) - 1, "componentType": 5126 if comp == "f" else 5123,
                   "count": len(donnees), "type": type_}
            if donnees is pos:
                acc |= {"min": [min(v[i] for v in pos) for i in range(3)], "max": [max(v[i] for v in pos) for i in range(3)]}
            g["accessors"].append(acc)
        k = len(g["accessors"])
        g["materials"].append({"name": nom, "pbrMetallicRoughness": {"baseColorFactor": list(couleur), "metallicFactor": 0.0,
                                                                     "roughnessFactor": 0.6}})
        g["meshes"][0]["primitives"].append({"attributes": {"POSITION": k - 3, "NORMAL": k - 2}, "indices": k - 1,
                                             "material": len(g["materials"]) - 1})
    g["buffers"].append({"byteLength": len(binaire)})
    texte = json.dumps(g, separators=(",", ":")).encode()
    texte += b" " * (-len(texte) % 4)
    total = 12 + 8 + len(texte) + 8 + len(binaire)
    return (struct.pack("<III", 0x46546C67, 2, total) + struct.pack("<II", len(texte), 0x4E4F534A) + texte
            + struct.pack("<II", len(binaire), 0x004E4942) + bytes(binaire))


def _cylindre(cx, cy, r, z0, z1, n=24):
    """Prisme à `n` côtés d'axe z (triangles, faces vers l'extérieur)."""
    pts = [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    tri = []
    for k in range(n):
        (ax, ay), (bx, by) = pts[k], pts[(k + 1) % n]
        tri += [((ax, ay, z0), (bx, by, z0), (bx, by, z1)), ((ax, ay, z0), (bx, by, z1), (ax, ay, z1))]
        tri += [((cx, cy, z1), (ax, ay, z1), (bx, by, z1)), ((cx, cy, z0), (bx, by, z0), (ax, ay, z0))]
    return tri


def _stl(triangles) -> bytes:
    corps = bytearray(b"tableau : voyant 22 mm (CC0 1.0)".ljust(80, b" ") + struct.pack("<I", len(triangles)))
    for a, b, c in triangles:
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        lg = math.sqrt(sum(x * x for x in n)) or 1
        corps += struct.pack("<12fH", *(x / lg for x in n), *a, *b, *c, 0)
    return bytes(corps)


def main() -> None:
    DOSSIER.mkdir(parents=True, exist_ok=True)
    gris, clair, jaune, bleu = (0.12, 0.13, 0.15, 1.0), (0.45, 0.47, 0.5, 1.0), (0.95, 0.65, 0.05, 1.0), (0.05, 0.2, 0.6, 1.0)
    relais = _glb([("corps", (0, 0, 0, 6.2, 90, 55), gris),
                   ("tête", (0, 18, 55, 6.2, 72, 69.5), clair),
                   ("voyant", (1.6, 60, 69.5, 4.6, 64, 70), jaune),
                   ("étiquette", (0.6, 28, 69.5, 5.6, 52, 70), bleu)], 0.001)
    (DOSSIER / "relais-6.2.glb").write_bytes(relais)
    voyant = _stl(_cylindre(15, 15, 15, 40, 45) + _cylindre(15, 15, 11, 0, 40))
    (DOSSIER / "voyant-22.stl").write_bytes(voyant)
    print(f"relais-6.2.glb : {len(relais)} octets ; voyant-22.stl : {len(voyant)} octets")


if __name__ == "__main__":
    main()
