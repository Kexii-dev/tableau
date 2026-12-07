"""Processus séparé de l'import STEP (Pro Panel, suite) : lit un fichier STEP avec OpenCASCADE (liaisons OCP),
maille ses faces et écrit un glTF binaire (mètres, comme la norme glTF), ou écrit l'assemblage STEP de l'armoire avec
les solides des fabricants. Lancé par `tableau.bibliotheque.step` avec un délai et des limites de mémoire ; ne lit que
les fichiers donnés et n'ouvre aucune connexion.

Le maillage passe par le **lecteur XDE** d'OpenCASCADE (`STEPCAFControl_Reader`, couleurs et noms) : la **structure
d'assemblage** du fichier devient l'arbre des nœuds du glTF (un nœud nommé par assemblage, sous-assemblage et pièce,
chaque occurrence à sa place) et les **couleurs** (de face, d'occurrence, de pièce, héritées de l'assemblage) des
matériaux (`baseColorFactor`, une primitive par couleur). Un fichier qui déclare des **références externes**
(`DOCUMENT_FILE`, `EXTERNAL_SOURCE` : un assemblage réparti sur plusieurs fichiers) est lu par le lecteur simple, qui
ne les suit pas : une forme, sans couleur ; le mode `simple` l'impose aussi.

    python -I -m tableau.bibliotheque._step_ocp mailler ENTREE.stp SORTIE.glb SOMMETS_MAX [xde|simple]
    python -I -m tableau.bibliotheque._step_ocp assembler DESCRIPTION.json SORTIE.stp
"""

from __future__ import annotations

import json
import math
import struct
import sys


def _lire(chemin: str):
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.Interface import Interface_Static
    from OCP.STEPControl import STEPControl_Reader

    Interface_Static.SetCVal_s("xstep.cascade.unit", "MM")  # coordonnées en mm quelle que soit l'unité du fichier
    lecteur = STEPControl_Reader()
    if lecteur.ReadFile(chemin) != IFSelect_RetDone:
        raise SystemExit("STEP illisible")
    if lecteur.TransferRoots() == 0:
        raise SystemExit("aucune forme transférable dans le fichier STEP")
    forme = lecteur.OneShape()
    if forme.IsNull():
        raise SystemExit("forme vide")
    return forme


def _boite(forme) -> tuple[list[float], list[float]]:
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib

    b = Bnd_Box()
    BRepBndLib.Add_s(forme, b)
    if b.IsVoid():
        raise SystemExit("forme sans étendue")
    lo, hi = b.CornerMin(), b.CornerMax()
    return [lo.X(), lo.Y(), lo.Z()], [hi.X(), hi.Y(), hi.Z()]


def _triangles(forme, fleche: float, place=None, couleur_de=None):
    """Maillage des faces : (positions mm, normales, indices) ; avec `couleur_de` (face → couleur ou None), un dictionnaire
    couleur → (positions, normales, indices). `place` : transformation (`gp_Trsf`) appliquée aux sommets (occurrence d'une
    pièce dans son assemblage)."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS

    BRepMesh_IncrementalMesh(forme, fleche, False, 0.5, True)
    groupes: dict = {}
    ex = TopExp_Explorer(forme, TopAbs_FACE)
    while ex.More():
        face = TopoDS.Face_s(ex.Current()) if hasattr(TopoDS, "Face_s") else TopoDS.Face(ex.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        ex.Next()
        if tri is None:
            continue
        positions, normales, indices = groupes.setdefault(couleur_de(face) if couleur_de else None, ([], [], []))
        trsf = loc.Transformation() if place is None else place.Multiplied(loc.Transformation())
        base = len(positions)
        pts = []
        for i in range(1, tri.NbNodes() + 1):
            p = tri.Node(i).Transformed(trsf)
            pts.append((p.X(), p.Y(), p.Z()))
        inverse = face.Orientation() == TopAbs_REVERSED
        somme = [[0.0, 0.0, 0.0] for _ in pts]
        faces = []
        for i in range(1, tri.NbTriangles() + 1):
            a, b, c = tri.Triangle(i).Get()
            if inverse:
                b, c = c, b
            a, b, c = a - 1, b - 1, c - 1
            u = [pts[b][k] - pts[a][k] for k in range(3)]
            v = [pts[c][k] - pts[a][k] for k in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            for s in (a, b, c):
                for k in range(3):
                    somme[s][k] += n[k]
            faces.append((a, b, c))
        for p, n in zip(pts, somme, strict=True):
            lg = math.sqrt(sum(x * x for x in n)) or 1.0
            positions.append(p)
            normales.append((n[0] / lg, n[1] / lg, n[2] / lg))
        for a, b, c in faces:
            indices += [base + a, base + b, base + c]
    if couleur_de is not None:
        return groupes
    return groupes.get(None, ([], [], []))


def _glb(positions, normales, indices) -> bytes:
    """glTF 2.0 binaire : un maillage, une primitive (POSITION en mètres, NORMAL, indices 32 bits)."""
    pos = b"".join(struct.pack("<3f", *(c / 1000.0 for c in p)) for p in positions)
    nor = b"".join(struct.pack("<3f", *n) for n in normales)
    ind = struct.pack(f"<{len(indices)}I", *indices)
    mins = [min(p[k] for p in positions) / 1000.0 for k in range(3)]
    maxs = [max(p[k] for p in positions) / 1000.0 for k in range(3)]
    binaire = pos + nor + ind
    j = {"asset": {"version": "2.0", "generator": "tableau (import STEP, OpenCASCADE)"}, "scene": 0,
         "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
         "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1}, "indices": 2, "mode": 4}]}],
         "buffers": [{"byteLength": len(binaire)}],
         "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(pos), "target": 34962},
                         {"buffer": 0, "byteOffset": len(pos), "byteLength": len(nor), "target": 34962},
                         {"buffer": 0, "byteOffset": len(pos) + len(nor), "byteLength": len(ind), "target": 34963}],
         "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(positions), "type": "VEC3", "min": mins, "max": maxs},
                       {"bufferView": 1, "componentType": 5126, "count": len(normales), "type": "VEC3"},
                       {"bufferView": 2, "componentType": 5125, "count": len(indices), "type": "SCALAR"}]}
    texte = json.dumps(j, separators=(",", ":")).encode()
    texte += b" " * (-len(texte) % 4)
    binaire += b"\0" * (-len(binaire) % 4)
    total = 12 + 8 + len(texte) + 8 + len(binaire)
    return (struct.pack("<III", 0x46546C67, 2, total) + struct.pack("<II", len(texte), 0x4E4F534A) + texte
            + struct.pack("<II", len(binaire), 0x004E4942) + binaire)


# --- lecteur XDE : structure d'assemblage et couleurs ----------------------------------------------------------------

REFERENCES_EXTERNES = (b"DOCUMENT_FILE", b"EXTERNAL_SOURCE", b"APPLIED_EXTERNAL_IDENTIFICATION_ASSIGNMENT")
"""Entités d'un assemblage STEP réparti sur plusieurs fichiers : le lecteur XDE suivrait ces références ; le fichier
est alors lu par le lecteur simple."""


_DOCUMENTS: list = []
"""Documents XDE lus par ce processus (gardés vivants : les outils de couleur en dépendent)."""


def references_externes(chemin: str) -> bool:
    with open(chemin, "rb") as f:
        contenu = f.read().upper()
    return any(x in contenu for x in REFERENCES_EXTERNES)


def _texte(nom) -> str | None:
    try:
        return nom.Get().ToExtString()
    except Exception:  # pragma: no cover - selon la version d'OCP
        return None


def _arbre_xde(chemin: str) -> list[dict]:
    """Arbre de l'assemblage lu par le lecteur XDE : nœuds `{nom, couleur, forme, place, enfants}` (`forme` et `place` :
    la pièce et la transformation de son occurrence, pour une feuille) ; liste vide si le fichier n'a pas de forme."""
    from OCP.collections import Sequence_TDF_Label
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.Interface import Interface_Static
    from OCP.Quantity import Quantity_Color
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDF import TDF_Label
    from OCP.TDocStd import TDocStd_Document
    from OCP.XCAFDoc import (XCAFDoc_ColorGen, XCAFDoc_ColorSurf, XCAFDoc_ColorTool, XCAFDoc_DocumentTool,
                             XCAFDoc_ShapeTool)

    Interface_Static.SetCVal_s("xstep.cascade.unit", "MM")
    doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    _DOCUMENTS.append(doc)  # le document doit vivre tant que ses étiquettes servent (couleurs des faces)
    lecteur = STEPCAFControl_Reader()
    lecteur.SetColorMode(True)
    lecteur.SetNameMode(True)
    for reglage in ("SetLayerMode", "SetPropsMode", "SetGDTMode", "SetMatMode", "SetViewMode"):
        if hasattr(lecteur, reglage):
            getattr(lecteur, reglage)(False)
    if lecteur.ReadFile(chemin) != IFSelect_RetDone:
        raise SystemExit("STEP illisible")
    if not lecteur.Transfer(doc):
        raise SystemExit("aucune forme transférable dans le fichier STEP")
    outil = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    couleurs = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())

    def nom(etiquette) -> str | None:
        n = TDataStd_Name()
        return _texte(n) if etiquette.FindAttribute(TDataStd_Name.GetID_s(), n) else None

    def couleur(etiquette) -> tuple[float, float, float] | None:
        c = Quantity_Color()
        for genre in (XCAFDoc_ColorSurf, XCAFDoc_ColorGen):
            if XCAFDoc_ColorTool.GetColor_s(etiquette, genre, c):
                return (round(c.Red(), 4), round(c.Green(), 4), round(c.Blue(), 4))
        return None

    def couleur_face(face) -> tuple[float, float, float] | None:
        c = Quantity_Color()
        for genre in (XCAFDoc_ColorSurf, XCAFDoc_ColorGen):
            if couleurs.GetColor(face, genre, c):
                return (round(c.Red(), 4), round(c.Green(), 4), round(c.Blue(), 4))
        return None

    def visiter(etiquette, place, herite, profondeur: int) -> dict:
        if profondeur > 64:
            raise SystemExit("assemblage STEP trop imbriqué")
        cible = TDF_Label()
        if not (XCAFDoc_ShapeTool.IsReference_s(etiquette) and XCAFDoc_ShapeTool.GetReferredShape_s(etiquette, cible)):
            cible = etiquette
        ici = place.Multiplied(XCAFDoc_ShapeTool.GetLocation_s(etiquette).Transformation()) \
            if etiquette is not cible else place
        teinte = couleur(etiquette) or couleur(cible) or herite
        propre = nom(etiquette)  # nom de l'occurrence ; « =>[0:1:1:2] » : celui que le lecteur fabrique, sans valeur
        noeud = {"nom": propre if propre and not propre.startswith("=>") else nom(cible), "couleur": teinte, "enfants": []}
        if XCAFDoc_ShapeTool.IsAssembly_s(cible):
            composants = Sequence_TDF_Label()
            XCAFDoc_ShapeTool.GetComponents_s(cible, composants, False)
            for i in range(1, composants.Length() + 1):
                noeud["enfants"].append(visiter(composants.Value(i), ici, teinte, profondeur + 1))
        else:
            noeud.update(forme=XCAFDoc_ShapeTool.GetShape_s(cible), place=ici, couleur_face=couleur_face)
        return noeud

    from OCP.gp import gp_Trsf

    libres = Sequence_TDF_Label()
    outil.GetFreeShapes(libres)
    arbre = [visiter(libres.Value(i), gp_Trsf(), None, 0) for i in range(1, libres.Length() + 1)]
    return arbre


def _feuilles(arbre: list[dict]):
    for n in arbre:
        if "forme" in n:
            yield n
        yield from _feuilles(n["enfants"])


def _glb_arbre(arbre: list[dict], fleche: float, sommets_max: int) -> tuple[bytes, dict] | None:
    """glTF binaire de l'arbre XDE : un nœud nommé par élément de l'assemblage, sommets placés (mm → m), une primitive
    par couleur ; None si les sommets dépassent `sommets_max`."""
    noeuds: list[dict] = []
    maillages: list[dict] = []
    materiaux: dict[tuple, int] = {}
    tampons: list[tuple[bytes, int, str]] = []  # (octets, cible, genre)
    accesseurs: list[dict] = []
    total = 0

    def accesseur(octets: bytes, cible: int, **a) -> int:
        tampons.append((octets, cible, ""))
        accesseurs.append({"bufferView": len(tampons) - 1, **a})
        return len(accesseurs) - 1

    def ajouter(n: dict) -> int | None:
        nonlocal total
        rang = len(noeuds)
        noeud: dict = {"name": n["nom"]} if n.get("nom") else {}
        noeuds.append(noeud)
        if "forme" in n:
            groupes = _triangles(n["forme"], fleche, n["place"], lambda f, n=n: n["couleur_face"](f) or n["couleur"])
            primitives = []
            for teinte, (positions, normales, indices) in groupes.items():
                if not positions:
                    continue
                total += len(positions)
                if total > sommets_max:
                    raise _Trop
                pos = b"".join(struct.pack("<3f", *(c / 1000.0 for c in p)) for p in positions)
                nor = b"".join(struct.pack("<3f", *v) for v in normales)
                ind = struct.pack(f"<{len(indices)}I", *indices)
                mins = [min(p[k] for p in positions) / 1000.0 for k in range(3)]
                maxs = [max(p[k] for p in positions) / 1000.0 for k in range(3)]
                pr = {"attributes": {"POSITION": accesseur(pos, 34962, componentType=5126, count=len(positions), type="VEC3",
                                                           min=mins, max=maxs),
                                     "NORMAL": accesseur(nor, 34962, componentType=5126, count=len(normales), type="VEC3")},
                      "indices": accesseur(ind, 34963, componentType=5125, count=len(indices), type="SCALAR"), "mode": 4}
                if teinte is not None:
                    if teinte not in materiaux:
                        materiaux[teinte] = len(materiaux)
                    pr["material"] = materiaux[teinte]
                primitives.append(pr)
            if primitives:
                maillages.append({"primitives": primitives, **({"name": n["nom"]} if n.get("nom") else {})})
                noeud["mesh"] = len(maillages) - 1
        enfants = [r for r in (ajouter(e) for e in n["enfants"]) if r is not None]
        if enfants:
            noeud["children"] = enfants
        return rang

    try:
        racines = [ajouter(n) for n in arbre]
    except _Trop:
        return None
    if not total:
        raise SystemExit("aucune face maillée")
    binaire = b""
    vues = []
    for octets, cible, _ in tampons:
        vues.append({"buffer": 0, "byteOffset": len(binaire), "byteLength": len(octets), "target": cible})
        binaire += octets + b"\0" * (-len(octets) % 4)
    j = {"asset": {"version": "2.0", "generator": "tableau (import STEP, OpenCASCADE XDE)"}, "scene": 0,
         "scenes": [{"nodes": racines}], "nodes": noeuds, "meshes": maillages,
         "materials": [{"pbrMetallicRoughness": {"baseColorFactor": [*c, 1.0], "metallicFactor": 0.0,
                                                 "roughnessFactor": 0.6}} for c in materiaux],
         "buffers": [{"byteLength": len(binaire)}], "bufferViews": vues, "accessors": accesseurs}
    if not materiaux:
        del j["materials"]
    texte = json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode()
    texte += b" " * (-len(texte) % 4)
    longueur = 12 + 8 + len(texte) + 8 + len(binaire)
    glb = (struct.pack("<III", 0x46546C67, 2, longueur) + struct.pack("<II", len(texte), 0x4E4F534A) + texte
           + struct.pack("<II", len(binaire), 0x004E4942) + binaire)
    return glb, {"sommets": total, "pieces": sum(1 for _ in _feuilles(arbre)), "couleurs": len(materiaux),
                 "noeuds": len(noeuds)}


class _Trop(Exception):
    """Plus de sommets que permis à cette flèche."""


def mailler_xde(entree: str, sortie: str, sommets_max: int) -> bool:
    """Maillage par le lecteur XDE (structure et couleurs) ; faux si le fichier n'y donne aucune forme."""
    arbre = _arbre_xde(entree)
    feuilles = list(_feuilles(arbre))
    if not feuilles:
        return False
    from OCP.BRep import BRep_Builder
    from OCP.BRepTools import BRepTools
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS_Compound

    tout = TopoDS_Compound()
    b = BRep_Builder()
    b.MakeCompound(tout)
    for f in feuilles:
        b.Add(tout, f["forme"].Moved(TopLoc_Location(f["place"])))
    lo, hi = _boite(tout)
    diagonale = math.dist(lo, hi) or 1.0
    for facteur in (0.002, 0.01, 0.04, 0.15):
        for f in feuilles:  # maillage refait à chaque flèche (une pièce répétée n'est maillée qu'une fois par flèche)
            BRepTools.Clean_s(f["forme"])
        fait = _glb_arbre(arbre, diagonale * facteur, sommets_max)
        if fait is not None:
            break
    else:
        raise SystemExit(f"plus de {sommets_max} sommets même au maillage le plus grossier")
    glb, info = fait
    with open(sortie, "wb") as f:
        f.write(glb)
    print(json.dumps({"lecteur": "xde", "fleche": diagonale * facteur, **info}))
    return True


def mailler(entree: str, sortie: str, sommets_max: int, mode: str = "xde") -> None:
    if mode == "xde" and not references_externes(entree) and mailler_xde(entree, sortie, sommets_max):
        return
    forme = _lire(entree)
    lo, hi = _boite(forme)
    diagonale = math.dist(lo, hi) or 1.0
    for facteur in (0.002, 0.01, 0.04, 0.15):  # flèche relative à la diagonale : du plus fin au plus grossier
        positions, normales, indices = _triangles(forme, diagonale * facteur)
        if positions and len(positions) <= sommets_max:
            break
    else:
        raise SystemExit(f"plus de {sommets_max} sommets même au maillage le plus grossier" if positions else "aucune face maillée")
    with open(sortie, "wb") as f:
        f.write(_glb(positions, normales, indices))
    print(json.dumps({"lecteur": "simple", "sommets": len(positions), "triangles": len(indices) // 3,
                      "fleche": diagonale * facteur}))


def assembler(description: str, sortie: str) -> None:
    """Assemblage STEP AP214 de l'armoire : chaque élément est une boîte (`boite` : x, y, z, largeur, hauteur,
    profondeur, mm) ou le solide d'un fichier STEP de fabricant (`step` : chemin, `matrice` 4 × 4 en lignes, mm),
    nommé (`nom`), coloré (`couleur` : r, g, b de 0 à 1)."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.gp import gp_Pnt, gp_Trsf
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.Interface import Interface_Static
    from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
    from OCP.STEPCAFControl import STEPCAFControl_Writer
    from OCP.STEPControl import STEPControl_AsIs
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDocStd import TDocStd_Document
    from OCP.TDF import TDF_Label
    from OCP.XCAFDoc import XCAFDoc_ColorSurf, XCAFDoc_DocumentTool, XCAFDoc_ShapeTool

    with open(description, encoding="utf-8") as f:
        d = json.load(f)
    doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    formes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    couleurs = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    racine = formes.NewShape()
    # Noms en UTF-8 (`isMultiByte`) : sans lui, chaque octet devient un caractère (« butÃ©e »).
    TDataStd_Name.Set_s(racine, TCollection_ExtendedString(d.get("nom") or "armoire", True))
    lus: dict[str, object] = {}
    for e in d["elements"]:
        if e.get("step"):
            if e["step"] not in lus:
                lus[e["step"]] = _lire(e["step"])
            m = e["matrice"]
            t = gp_Trsf()
            t.SetValues(m[0][0], m[0][1], m[0][2], m[0][3], m[1][0], m[1][1], m[1][2], m[1][3],
                        m[2][0], m[2][1], m[2][2], m[2][3])
            forme = BRepBuilderAPI_Transform(lus[e["step"]], t, True).Shape()
        else:
            x, y, z, w, h, p = e["boite"]
            forme = BRepPrimAPI_MakeBox(gp_Pnt(x, y, z), max(w, 0.01), max(h, 0.01), max(p, 0.01)).Shape()
        etiquette = formes.AddComponent(racine, forme, False)
        nom = TCollection_ExtendedString(e.get("nom") or "?", True)
        TDataStd_Name.Set_s(etiquette, nom)
        # La pièce (PRODUCT du STEP) porte aussi le nom, pas seulement son occurrence dans l'assemblage : sinon les
        # logiciels de CAO montrent « SOLID » partout dans l'arbre (comme l'export écrit à la main, nommé par repère).
        piece = TDF_Label()
        if XCAFDoc_ShapeTool.GetReferredShape_s(etiquette, piece):
            TDataStd_Name.Set_s(piece, nom)
        if e.get("couleur"):
            r, g, b = e["couleur"][:3]
            couleurs.SetColor(etiquette, Quantity_Color(r, g, b, Quantity_TOC_RGB), XCAFDoc_ColorSurf)
    formes.UpdateAssemblies()
    Interface_Static.SetCVal_s("write.step.schema", "AP214IS")
    Interface_Static.SetCVal_s("write.step.unit", "MM")
    ecrivain = STEPCAFControl_Writer()
    ecrivain.SetNameMode(True)
    ecrivain.SetColorMode(True)
    if not ecrivain.Transfer(doc, STEPControl_AsIs) or ecrivain.Write(sortie) != IFSelect_RetDone:
        raise SystemExit("écriture STEP impossible")


def main(argv: list[str]) -> int:
    try:
        if argv[0] == "mailler":
            mailler(argv[1], argv[2], int(argv[3]), argv[4] if len(argv) > 4 else "xde")
        elif argv[0] == "assembler":
            assembler(argv[1], argv[2])
        else:
            raise SystemExit(f"action inconnue : {argv[0]}")
    except SystemExit as exc:
        if exc.code in (None, 0):
            return 0
        print(str(exc.code), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
