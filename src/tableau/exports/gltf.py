"""Export glTF 2.0 binaire (.glb) du modèle 3D d'une armoire (Pro Panel, étape 1), écrit à la main.

glTF (Khronos, spécification ouverte) s'ouvre dans les visionneuses et les logiciels de CAO courants (Blender,
three.js, Windows 3D Viewer…). Le fichier est tiré de la **scène** (`tableau.db.depot_3d.scene`), comme la
visionneuse de l'éditeur : mêmes pavés, mêmes couleurs.

- Unité : le mètre (glTF) ; y vers le haut, z vers l'avant : le repère de la scène, à l'échelle 1/1000.
- Un seul maillage de cube unité (24 sommets avec normales, 36 indices), partagé : un maillage par couleur (le
  matériau diffère), chaque pavé est un nœud mis à l'échelle de ses dimensions et posé en son centre.
- L'armoire est dessinée par ses cinq parois (fond, côtés, dessus, dessous), translucides ; la porte est un nœud
  pivotant autour de sa charnière, avec ses appareils pour enfants (`porte_ouverte` : tournée de son angle
  d'ouverture).
- Chaque nœud porte en `extras` l'identifiant, le type et l'article de l'objet du projet.
- Pro Panel, étape 2 : chaque **fil routé** (routage mémorisé, `tableau.db.depot_routage`) est une ligne brisée
  (primitive `LINE_STRIP`) de la couleur du fil, nommée `de → vers`, avec en `extras` sa longueur, son chemin, sa
  couleur et sa section.

- Pro Panel, étape 4 : un élément dont l'article a un **modèle 3D** (`tableau.bibliotheque.modeles_3d`) est dessiné
  par ce modèle : ses primitives (triangles, normales, couleur de base) sont copiées dans le binaire, un maillage par
  fichier partagé par les nœuds, chaque nœud posé par la matrice de la scène (`modele.matrice`, convertie en mètres) ;
  ses extras disent `modele` (l'empreinte du fichier). Sans maillage lisible, le pavé reste. Les textures du fichier
  ne sont pas copiées (couleur de base seulement).

**STEP** (ISO 10303-21, AP214) : `tableau.exports.step`, en boîtes.
"""

from __future__ import annotations

import json
import math
import struct
from typing import Any

MAGIE = 0x46546C67  # « glTF »
JSON_CHUNK = 0x4E4F534A
BIN_CHUNK = 0x004E4942
M = 0.001
"""mm → m."""


def _lineaire(hexa: str) -> list[float]:
    """Couleur sRGB `#rrggbb` → facteur linéaire de glTF (`baseColorFactor`)."""
    def c(v: int) -> float:
        s = v / 255
        return round(s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4, 5)
    h = hexa.lstrip("#")
    return [c(int(h[i:i + 2], 16)) for i in (0, 2, 4)]


def _cube() -> tuple[bytes, bytes]:
    """Cube unité centré : positions + normales (24 sommets, float32) et indices (36, uint16)."""
    faces = [((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, 1, 0), (0, 0, -1)),
             ((0, 1, 0), (0, 0, -1), (1, 0, 0)), ((0, -1, 0), (0, 0, 1), (1, 0, 0)),
             ((0, 0, 1), (0, 1, 0), (-1, 0, 0)), ((0, 0, -1), (0, 1, 0), (1, 0, 0))]
    sommets, indices = [], []
    for n, u, v in faces:
        # coins dans l'ordre trigonométrique vu de l'extérieur (n = u × v… orienté par le produit vectoriel)
        w = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        if w != n:
            v = tuple(-x for x in v)
        base = len(sommets)
        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p = tuple(0.5 * (n[i] + su * u[i] + sv * v[i]) for i in range(3))
            sommets.append((*p, *n))
        indices += [base, base + 1, base + 2, base, base + 2, base + 3]
    return (b"".join(struct.pack("<6f", *s) for s in sommets), struct.pack(f"<{len(indices)}H", *indices))


def _quaternion_y(degres: float) -> list[float]:
    a = math.radians(degres) / 2
    return [0.0, round(math.sin(a), 6), 0.0, round(math.cos(a), 6)]


def exporter_glb(scene: dict[str, Any], porte_ouverte: bool = False, maillages: dict[str, Any] | None = None) -> bytes:
    """Scène 3D (JSON de `tableau.db.depot_3d.scene`) → fichier .glb ; `maillages` : modèles 3D d'article par
    empreinte (`tableau.db.depot_3d.maillages`), copiés à la place des pavés."""
    articles = maillages or {}
    sommets, indices = _cube()
    binaire = sommets + indices
    gltf: dict[str, Any] = {
        "asset": {"version": "2.0", "generator": "tableau (Pro Panel)"},
        "buffers": [{"byteLength": len(binaire)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": len(sommets), "byteStride": 24, "target": 34962},
            {"buffer": 0, "byteOffset": len(sommets), "byteLength": len(indices), "target": 34963},
        ],
        "accessors": [
            {"bufferView": 0, "byteOffset": 0, "componentType": 5126, "count": 24, "type": "VEC3",
             "min": [-0.5, -0.5, -0.5], "max": [0.5, 0.5, 0.5]},
            {"bufferView": 0, "byteOffset": 12, "componentType": 5126, "count": 24, "type": "VEC3"},
            {"bufferView": 1, "byteOffset": 0, "componentType": 5123, "count": 36, "type": "SCALAR"},
        ],
        "materials": [], "meshes": [], "nodes": [], "scenes": [{"name": scene.get("lieu") or scene.get("nom_page"), "nodes": [0]}],
        "scene": 0,
    }
    maillages: dict[str, int] = {}

    def maillage(type_: str) -> int:
        if type_ not in maillages:
            transparent = type_ == "armoire"
            mat: dict[str, Any] = {"name": type_, "pbrMetallicRoughness": {
                "baseColorFactor": [*_lineaire(scene["couleurs"][type_]), 0.25 if transparent else 1.0],
                "metallicFactor": 0.1 if type_ in ("rail", "plaque", "armoire", "porte") else 0.0, "roughnessFactor": 0.7}}
            if transparent:
                mat |= {"alphaMode": "BLEND", "doubleSided": True}
            gltf["materials"].append(mat)
            gltf["meshes"].append({"name": type_, "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1}, "indices": 2,
                                                                   "material": len(gltf["materials"]) - 1}]})
            maillages[type_] = len(gltf["meshes"]) - 1
        return maillages[type_]

    def noeud(nom: str, type_: str, centre: tuple[float, float, float], taille: tuple[float, float, float],
              extras: dict[str, Any] | None = None) -> int:
        n: dict[str, Any] = {"name": nom, "mesh": maillage(type_), "translation": [round(c * M, 6) for c in centre],
                             "scale": [round(max(t, 0.01) * M, 6) for t in taille]}
        if extras:
            n["extras"] = extras
        gltf["nodes"].append(n)
        return len(gltf["nodes"]) - 1

    copies: dict[str, int] = {}
    tampon = bytearray(binaire)

    def maillage_article(empreinte: str, type_: str) -> int:
        """Maillage glTF d'un modèle 3D d'article : ses primitives copiées dans le binaire (une fois par fichier)."""
        if empreinte in copies:
            return copies[empreinte]
        prims = []
        for pr in articles[empreinte].primitives:
            attributs = {"POSITION": _accesseur(gltf, tampon, pr.positions, 34962, avec_bornes=True)}
            if pr.normales:
                attributs["NORMAL"] = _accesseur(gltf, tampon, pr.normales, 34962)
            prim: dict[str, Any] = {"attributes": attributs, "indices": _indices(gltf, tampon, pr.indices, len(pr.positions))}
            if pr.couleur is not None:
                gltf["materials"].append({"name": f"{type_} {empreinte[:8]}", "pbrMetallicRoughness": {
                    "baseColorFactor": [round(c, 5) for c in pr.couleur], "metallicFactor": 0.0, "roughnessFactor": 0.6},
                    **({"alphaMode": "BLEND"} if pr.couleur[3] < 1 else {})})
                prim["material"] = len(gltf["materials"]) - 1
            else:
                prim["material"] = gltf["meshes"][maillage(type_)]["primitives"][0]["material"]
            prims.append(prim)
        gltf["meshes"].append({"name": f"modèle 3D {empreinte[:12]}", "primitives": prims})
        copies[empreinte] = len(gltf["meshes"]) - 1
        return copies[empreinte]

    def noeud_modele(x: dict[str, Any], decalage: tuple[float, float], extras: dict[str, Any]) -> int:
        from tableau.bibliotheque.modeles_3d import depuis_colonnes, colonnes, echelle, produit, translation

        m = produit(echelle(M), produit(translation(-decalage[0], 0, -decalage[1]), depuis_colonnes(x["modele"]["matrice"])))
        gltf["nodes"].append({"name": x["nom"], "mesh": maillage_article(x["modele"]["empreinte"], x["type"]),
                              "matrix": colonnes(m, 9), "extras": extras | {"modele": x["modele"]["empreinte"]}})
        return len(gltf["nodes"]) - 1

    racine: dict[str, Any] = {"name": scene.get("lieu") or scene.get("nom_page") or "armoire", "children": []}
    gltf["nodes"].append(racine)
    a = scene.get("armoire")
    if a:
        w, h, d, e = a["largeur"], a["hauteur"], a["profondeur"], a["paroi"]
        ext = {"id": a["id"], "type": "armoire", "article": a["article"]}
        for nom, c, t in ((f"{a['designation']} fond", (w / 2, h / 2, e / 2), (w, h, e)),
                          (f"{a['designation']} gauche", (e / 2, h / 2, d / 2), (e, h, d)),
                          (f"{a['designation']} droite", (w - e / 2, h / 2, d / 2), (e, h, d)),
                          (f"{a['designation']} dessus", (w / 2, h - e / 2, d / 2), (w, e, d)),
                          (f"{a['designation']} dessous", (w / 2, e / 2, d / 2), (w, e, d))):
            racine["children"].append(noeud(nom, "armoire", c, t, ext))
    porte = scene.get("porte")
    groupe: dict[str, Any] | None = None
    if porte:
        ax, az = porte["axe"]
        groupe = {"name": "porte", "translation": [round(ax * M, 6), 0.0, round(az * M, 6)], "children": []}
        if porte_ouverte:  # charnière à gauche : la porte s'ouvre vers la gauche (rotation négative autour de y)
            groupe["rotation"] = _quaternion_y(-porte["ouverture"] if porte["charniere"] == "gauche" else porte["ouverture"])
        gltf["nodes"].append(groupe)
        racine["children"].append(len(gltf["nodes"]) - 1)
    for x in scene["elements"]:
        if x["type"] == "armoire":
            continue
        centre = (x["x"] + x["largeur"] / 2, x["y"] + x["hauteur"] / 2, x["z"] + x["profondeur"] / 2)
        ext = {k: x[k] for k in ("id", "type", "article", "cle") if x.get(k) is not None}
        if x.get("modele") and x["modele"]["empreinte"] in articles:
            sur_porte = x["porte"] and groupe is not None
            i = noeud_modele(x, tuple(porte["axe"]) if sur_porte else (0.0, 0.0), ext)
            (groupe if sur_porte else racine)["children"].append(i)
            continue
        if x["porte"] and groupe is not None:
            ax, az = porte["axe"]
            i = noeud(x["nom"], x["type"], (centre[0] - ax, centre[1], centre[2] - az), (x["largeur"], x["hauteur"], x["profondeur"]), ext)
            groupe["children"].append(i)
        else:
            racine["children"].append(noeud(x["nom"], x["type"], centre, (x["largeur"], x["hauteur"], x["profondeur"]), ext))
    if groupe is not None and not groupe["children"]:
        groupe.pop("children")
    binaire = _fils(gltf, racine, scene.get("fils") or [], bytes(tampon))
    texte = json.dumps(gltf, ensure_ascii=False, separators=(",", ":")).encode()
    texte += b" " * (-len(texte) % 4)
    binaire += b"\0" * (-len(binaire) % 4)
    total = 12 + 8 + len(texte) + 8 + len(binaire)
    return (struct.pack("<III", MAGIE, 2, total) + struct.pack("<II", len(texte), JSON_CHUNK) + texte
            + struct.pack("<II", len(binaire), BIN_CHUNK) + binaire)


def _fils(gltf: dict[str, Any], racine: dict[str, Any], fils: list[dict[str, Any]], binaire: bytes) -> bytes:
    """Fils routés : une ligne brisée (`LINE_STRIP`) par fil, matériau à la couleur du fil (un par couleur)."""
    materiaux: dict[str, int] = {}
    for f in fils:
        points = f.get("points") or []
        if len(points) < 2:
            continue
        binaire += b"\0" * (-len(binaire) % 4)
        donnees = b"".join(struct.pack("<3f", *(c * M for c in p)) for p in points)
        gltf["bufferViews"].append({"buffer": 0, "byteOffset": len(binaire), "byteLength": len(donnees), "target": 34962})
        binaire += donnees
        mins = [_f32(min(p[i] * M for p in points)) for i in range(3)]  # les valeurs écrites, en float32
        maxs = [_f32(max(p[i] * M for p in points)) for i in range(3)]
        gltf["accessors"].append({"bufferView": len(gltf["bufferViews"]) - 1, "byteOffset": 0, "componentType": 5126,
                                  "count": len(points), "type": "VEC3", "min": mins, "max": maxs})
        couleur = f.get("couleur_affichage") or "#5a5f66"
        if couleur not in materiaux:
            gltf["materials"].append({"name": f"fil {f.get('couleur') or ''}".strip(), "pbrMetallicRoughness": {
                "baseColorFactor": [*_lineaire(couleur), 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.6}})
            materiaux[couleur] = len(gltf["materials"]) - 1
        gltf["meshes"].append({"name": f"fil {f['de']} → {f['vers']}", "primitives": [
            {"attributes": {"POSITION": len(gltf["accessors"]) - 1}, "mode": 3, "material": materiaux[couleur]}]})
        gltf["nodes"].append({"name": f"{f['de']} → {f['vers']}", "mesh": len(gltf["meshes"]) - 1,
                              "extras": {k: f.get(k) for k in ("cle", "longueur", "chemin", "couleur", "section", "numero")
                                         if f.get(k) is not None}})
        racine["children"].append(len(gltf["nodes"]) - 1)
    gltf["buffers"][0]["byteLength"] = len(binaire) + (-len(binaire) % 4)
    return binaire


def _f32(v: float) -> float:
    """La valeur telle que le binaire l'écrit (float32) : `min`/`max` d'un accesseur doivent lui être égaux."""
    return struct.unpack("<f", struct.pack("<f", v))[0]


def _accesseur(gltf: dict[str, Any], tampon: bytearray, points: list, cible: int, avec_bornes: bool = False) -> int:
    """VEC3 flottants (coordonnées du fichier) ajoutés au binaire → indice de l'accesseur."""
    tampon += b"\0" * (-len(tampon) % 4)
    donnees = struct.pack(f"<{3 * len(points)}f", *(c for p in points for c in p))
    gltf["bufferViews"].append({"buffer": 0, "byteOffset": len(tampon), "byteLength": len(donnees), "target": cible})
    tampon += donnees
    acc: dict[str, Any] = {"bufferView": len(gltf["bufferViews"]) - 1, "byteOffset": 0, "componentType": 5126,
                           "count": len(points), "type": "VEC3"}
    if avec_bornes:  # exigé par glTF pour POSITION ; arrondi vers l'extérieur (float32)
        acc["min"] = [_f32(min(p[i] for p in points)) for i in range(3)]
        acc["max"] = [_f32(max(p[i] for p in points)) for i in range(3)]
    gltf["accessors"].append(acc)
    return len(gltf["accessors"]) - 1


def _indices(gltf: dict[str, Any], tampon: bytearray, indices: list[int], sommets: int) -> int:
    tampon += b"\0" * (-len(tampon) % 4)
    court = sommets <= 0xFFFF
    donnees = struct.pack(f"<{len(indices)}{'H' if court else 'I'}", *indices)
    gltf["bufferViews"].append({"buffer": 0, "byteOffset": len(tampon), "byteLength": len(donnees), "target": 34963})
    tampon += donnees
    gltf["accessors"].append({"bufferView": len(gltf["bufferViews"]) - 1, "byteOffset": 0,
                              "componentType": 5123 if court else 5125, "count": len(indices), "type": "SCALAR"})
    return len(gltf["accessors"]) - 1


def nom_fichier_glb(page) -> str:
    from tableau.exports.dxf import nom_fichier_dxf

    return nom_fichier_dxf(page).removesuffix(".dxf") + ".glb"


__all__ = ["exporter_glb", "nom_fichier_glb"]
