"""Import DXF sur une page, comme l'insertion d'un fichier DXF/DWG d'EPLAN (« Einfügen > Grafik > DXF/DWG ») :
un plan de CAO (vue de façade, plan de perçage, plan d'architecte, schéma d'un fournisseur) devient des **éléments
graphiques** de la page (dessin libre, `ObjetGraphique`), modifiables ensuite comme tout dessin, sans logique.

- **Pages admises** : toute page du projet qui porte un dessin (`TYPES_PAGE_SCHEMA` : multipolaire, unifilaire, vue
  d'ensemble, graphique, implantation), comme EPLAN insère un DXF/DWG sur une page ouverte dans l'éditeur graphique.
  Une page de rapport ou de garde, générée, ne reçoit rien ; les droits et les verrous sont ceux de toute écriture
  (journal, `verifier_modifiable`).
- **Entités reprises** : LINE → ligne ; LWPOLYLINE et POLYLINE (renflements aplatis), ARC, SPLINE, ELLIPSE
  inclinée ou partielle → polyligne (fermée si l'entité l'est) ; CIRCLE → cercle ; ELLIPSE entière d'axe
  horizontal ou vertical → ellipse ; TEXT, ATTRIB, MTEXT (une ligne par objet) → texte, à sa **hauteur** et à son
  **angle** (« Schrifthöhe », « Winkel » d'EPLAN) et leur **alignement** (gauche, centre, droite). Un bloc inséré
  (INSERT) est éclaté, ses attributs compris. Épaisseur (poids de ligne) et type de ligne (tirets, mixte,
  pointillé) sont repris, ceux du calque à défaut.
- **Hachures** (HATCH) : une hachure pleine devient un polygone fermé **rempli** (« Fläche füllen » d'EPLAN) par
  surface, **troué de ses îlots** (contours intérieurs, remplissage pair-impair : `surfaces_trouees`, `ilots` du
  dessin libre ; EPLAN n'a pas de surface trouée, tableau la garde) ; une hachure à motif
  devient les **lignes du motif** (comme un bloc éclaté). SOLID et TRACE → polygone rempli.
- **Cotes** (DIMENSION, LEADER, MLEADER) : éclatées en leurs éléments (lignes d'attache et de cote, flèches
  pleines, texte de la cote), comme un bloc : le dessin libre n'a pas de cote associative.
- **Entités non gérées** (point, image, 3D, maillage…) : ignorées et **comptées par type** dans le rapport, comme le
  compte rendu d'import d'EPLAN.
- **Unités, échelle, point d'insertion** : les unités du fichier (`$INSUNITS` : mm, cm, m, pouce, pied ;
  sans unité : mm) sont ramenées en mm, puis multipliées par `echelle`. L'origine du DXF va au point
  d'insertion (`x`, `y`) ; l'axe y du DXF (vers le haut) est retourné (y vers le bas sur la page). Sur une
  page d'implantation, le plan est en **mm réels** (comme les objets d'implantation) : le point d'insertion
  aussi, depuis le coin haut gauche de la zone de dessin, et l'échelle de la page le ramène sur le papier
  (hauteur des textes comprise).
- **Calques** : `calques` limite l'import aux calques nommés du DXF ; le rapport donne les calques du fichier
  (`calques`, nombre d'entités par calque), que la fenêtre d'import de l'éditeur propose de choisir, comme le
  dialogue d'import d'EPLAN. Les calques `CADRE` et `CARTOUCHE` d'un DXF exporté par tableau (`CALQUES_PAGE`) doublent
  le cadre et le cartouche de la page : l'éditeur les décoche d'office, le rapport le signale.
- `ecrire=False` : simulation, le rapport seul.

La hauteur d'un texte DXF est celle des capitales ; la taille du texte posé est cette hauteur divisée par
`HAUTEUR_CAPITALES` (0,7), la même relation qu'à l'export DXF : un aller-retour garde la hauteur.

Un DWG (format fermé) est refusé : le convertir d'abord en DXF (ODA File Converter, par exemple).
Lecture : `ezdxf` (extra `dxf`), en mode de récupération (fichiers ASCII ou binaires, erreurs réparées).
"""

from __future__ import annotations

import io
import math
from collections import Counter
from collections.abc import Iterable
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.depot import ErreurDepot
from tableau.db.schemas import TYPES_PAGE_SCHEMA, Page

TAILLE_MAX = 50 * 1024 * 1024
OBJETS_MAX = 20000
"""Au-delà, l'import est refusé : le dessin libre n'est pas fait pour des plans de cette taille."""
PROFONDEUR_MAX = 8
"""Imbrication des blocs éclatés."""
ENTITES_MAX = 200000
"""Entités visitées au plus (ignorées comprises, chaque instance d'un bloc éclatée, MINSERT : lignes × colonnes) : au-delà,
l'import est refusé avant d'éclater les blocs. `OBJETS_MAX` ne compte que les objets créés ; quelques blocs imbriqués
(10 insertions par niveau sur 8 niveaux) feraient visiter des centaines de millions d'entités pour un fichier de 20 Ko."""
PAGES_ADMISES = TYPES_PAGE_SCHEMA
"""Pages qui reçoivent un DXF : toutes celles qui portent un dessin (pas un rapport ni une page de garde, générés)."""
HAUTEUR_CAPITALES = 0.7
"""Hauteur des capitales d'un texte, en part de sa taille (celle de l'export DXF, `tableau.exports.dxf`)."""
LARGEUR_CARACTERE = 0.55
"""Largeur moyenne d'un caractère, en part de la taille (celle du rendu) : décalage d'un texte centré ou à droite."""
COTES = ("DIMENSION", "ARC_DIMENSION", "LARGE_RADIAL_DIMENSION", "LEADER", "MULTILEADER", "MLEADER")
"""Cotes et lignes de renvoi : éclatées en leurs éléments."""
TOLERANCE = 0.05
"""Écart maximal (mm sur la page) entre une courbe et la polyligne qui la remplace."""

UNITES_MM = {0: 1.0, 1: 25.4, 2: 304.8, 4: 1.0, 5: 10.0, 6: 1000.0, 8: 0.0000254, 9: 0.0254, 10: 914.4,
             13: 0.001, 14: 100.0}
"""`$INSUNITS` → mm (0 : sans unité, pris en mm)."""
NOMS_UNITES = {0: "sans unité (mm)", 1: "pouce", 2: "pied", 4: "mm", 5: "cm", 6: "m", 8: "micropouce", 9: "mil",
               10: "yard", 13: "µm", 14: "dm"}

_COURBES = ("LWPOLYLINE", "POLYLINE", "ARC", "SPLINE", "ELLIPSE")

CALQUES_PAGE = ("CADRE", "CARTOUCHE")
"""Calques du cadre et du cartouche d'un DXF exporté par tableau (`tableau.exports.dxf.CALQUES`) : la page qui le
reçoit a déjà les siens."""


def _style_trait(nom: str | None) -> str | None:
    n = (nom or "").upper()
    if not n or n in ("CONTINUOUS", "BYLAYER", "BYBLOCK"):
        return None
    if "DASHDOT" in n or "CENTER" in n or "PHANTOM" in n or "MIXTE" in n or "DIVIDE" in n:
        return "mixte"
    if "DOT" in n or "POINTILLE" in n:
        return "pointille"
    if "DASH" in n or "HIDDEN" in n or "TIRET" in n:
        return "tirets"
    return None


def _dedans(p: tuple[float, float], contour: list[tuple[float, float]]) -> bool:
    """Point dans le polygone (règle pair-impair, rayon horizontal)."""
    x, y = p
    dedans = False
    for (x1, y1), (x2, y2) in zip(contour, contour[1:] + contour[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            dedans = not dedans
    return dedans


def _aire(contour: list[tuple[float, float]]) -> float:
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(contour, contour[1:] + contour[:1]))) / 2


def surfaces_trouees(contours: list[list[tuple[float, float]]]
                     ) -> list[tuple[list[tuple[float, float]], list[list[tuple[float, float]]]]]:
    """Contours d'une hachure pleine rangés en surfaces trouées, comme le remplissage pair-impair (style normal de la
    hachure) : un contour contenu dans un nombre pair d'autres est une surface, un contour contenu dans un nombre
    impair est un îlot (trou) de la plus petite surface qui le contient ; un îlot dans un îlot est de nouveau une
    surface."""
    contours = [c for c in contours if len(c) >= 3]
    profondeur = [sum(1 for j, d in enumerate(contours) if j != i and _dedans(c[0], d)) for i, c in enumerate(contours)]
    surfaces = {i: [] for i, p in enumerate(profondeur) if p % 2 == 0}
    for i, p in enumerate(profondeur):
        if p % 2 == 0:
            continue
        parents = [j for j in surfaces if profondeur[j] == p - 1 and _dedans(contours[i][0], contours[j])]
        if parents:
            surfaces[min(parents, key=lambda j: _aire(contours[j]))].append(contours[i])
        else:  # contour qui chevauche : rempli pour lui-même
            surfaces[i] = []
    return [(contours[i], ilots) for i, ilots in sorted(surfaces.items())]


class _NonFini(ValueError):
    """Coordonnée ou longueur infinie ou indéfinie (`nan`, `inf`) dans le DXF."""


def _fini(v: Any) -> bool:
    """Vrai si aucun nombre de `v` (nombre, liste, dictionnaire d'objet) n'est infini ni indéfini."""
    if isinstance(v, float):
        return math.isfinite(v)
    if isinstance(v, (list, tuple)):
        return all(_fini(x) for x in v)
    if isinstance(v, dict):
        return all(_fini(x) for x in v.values())
    return True


def _instances(e) -> int:
    """Instances d'une insertion de bloc : lignes × colonnes d'un MINSERT, 1 pour un INSERT."""
    try:
        return max(1, int(e.dxf.get("row_count", 1) or 1)) * max(1, int(e.dxf.get("column_count", 1) or 1))
    except (TypeError, ValueError):
        return 1


class _Lecture:
    """Conversion des entités DXF en objets de dessin libre (dictionnaires), avec le compte rendu."""

    def __init__(self, doc, origine: tuple[float, float], facteur: float, vers_page, calques: set[str] | None,
                 echelle_page: float = 1.0):
        self.doc = doc
        self.ox, self.oy = origine
        self.k = facteur  # unités DXF → mm (réels sur une page d'implantation)
        self.vers_page = vers_page  # (x, y) en mm réels depuis l'origine → mm sur la page
        self.kp = facteur / echelle_page  # longueur DXF → mm sur la page (hauteur des textes)
        self.calques = calques
        self.objets: list[dict[str, Any]] = []
        self.non_gerees: Counter[str] = Counter()
        self.ignorees: Counter[str] = Counter()
        self.textes = 0
        self.hachures = 0
        self.ilots = 0
        self.cotes = 0
        self.visites = 0
        self._tailles: dict[tuple[str, int], int] = {}

    def point(self, p) -> tuple[float, float]:
        x, y = self.vers_page(self.ox + p[0] * self.k, self.oy - p[1] * self.k)
        if not (math.isfinite(x) and math.isfinite(y)):
            raise _NonFini
        return round(x, 4), round(y, 4)

    def visiter(self, n: int = 1) -> None:
        self.visites += n
        if self.visites > ENTITES_MAX:
            raise ErreurDepot(msg("refus.dxf.lire.visites", valeur=ENTITES_MAX))

    def taille_bloc(self, nom: str | None, profondeur: int) -> int:
        """Entités visitées pour éclater une instance du bloc `nom` à `profondeur` (blocs imbriqués compris, jusqu'à
        `PROFONDEUR_MAX`), sans rien éclater : une définition de bloc se lit une fois par profondeur. Plafonnée juste
        au-delà de `ENTITES_MAX` ; un bloc qui s'insère lui-même ne compte pas sa propre insertion."""
        if not nom or profondeur > PROFONDEUR_MAX or nom not in self.doc.blocks:
            return 0
        cle = (nom, profondeur)
        if cle in self._tailles:
            return self._tailles[cle]
        self._tailles[cle] = 0  # garde contre un bloc qui s'insère lui-même
        n = 0
        for e in self.doc.blocks.get(nom):
            n += 1
            t = e.dxftype()
            if profondeur < PROFONDEUR_MAX:
                if t == "INSERT":
                    n += _instances(e) * (self.taille_bloc(e.dxf.get("name"), profondeur + 1) + len(e.attribs))
                elif t in COTES:
                    n += self.taille_bloc(e.dxf.get("geometry"), profondeur + 1)
            if n > ENTITES_MAX:
                break
        n = min(n, ENTITES_MAX + 1)
        self._tailles[cle] = n
        return n

    def trait(self, e) -> dict[str, Any]:
        calque = self.doc.layers.get(e.dxf.layer) if e.dxf.hasattr("layer") and e.dxf.layer in self.doc.layers else None
        poids = e.dxf.get("lineweight", -1)
        if poids is not None and poids < 0 and calque is not None:
            poids = calque.dxf.get("lineweight", -3)
        type_ligne = e.dxf.get("linetype", "BYLAYER")
        if (type_ligne or "").upper() in ("BYLAYER", "BYBLOCK") and calque is not None:
            type_ligne = calque.dxf.get("linetype", "Continuous")
        d: dict[str, Any] = {}
        if poids is not None and poids > 0:
            d["epaisseur"] = round(poids / 100, 2)
        style = _style_trait(type_ligne)
        if style:
            d["style"] = style
        return d

    def lire(self, entites: Iterable, profondeur: int = 0) -> None:
        for e in entites:
            self.visiter()
            t = e.dxftype()
            if profondeur == 0 and self.calques is not None and e.dxf.get("layer", "0") not in self.calques:
                continue
            if str(e.dxf.get("layer", "0")).upper() == "DEFPOINTS":  # points de définition des cotes : jamais imprimés
                self.ignorees["calque DEFPOINTS"] += 1
                continue
            avant = len(self.objets)
            try:
                if t == "INSERT":
                    if profondeur >= PROFONDEUR_MAX:
                        self.ignorees["bloc trop imbriqué"] += 1
                        continue
                    instances = _instances(e)
                    if self.visites + instances * (self.taille_bloc(e.dxf.get("name"), profondeur + 1)
                                                   + len(e.attribs)) > ENTITES_MAX:
                        raise ErreurDepot(msg("refus.dxf.lire.visites", valeur=ENTITES_MAX))
                    for i in (e.multi_insert() if instances > 1 else [e]):
                        self.lire(i.virtual_entities(), profondeur + 1)
                        self.lire(i.attribs, profondeur + 1)
                elif t in COTES:  # cote, ligne de renvoi : éclatée comme un bloc
                    if profondeur >= PROFONDEUR_MAX:
                        self.ignorees["bloc trop imbriqué"] += 1
                        continue
                    if self.visites + self.taille_bloc(e.dxf.get("geometry"), profondeur + 1) > ENTITES_MAX:
                        raise ErreurDepot(msg("refus.dxf.lire.visites", valeur=ENTITES_MAX))
                    self.cotes += 1
                    self.lire(e.virtual_entities(), profondeur + 1)
                elif t == "HATCH":
                    self.hachure(e)
                elif t in ("SOLID", "TRACE"):
                    self.solide(e)
                elif t == "LINE":
                    self.ligne(e)
                elif t == "CIRCLE":
                    self.cercle(e)
                elif t == "ELLIPSE" and self.ellipse(e):
                    pass
                elif t in _COURBES:
                    self.courbe(e)
                elif t in ("TEXT", "ATTRIB"):
                    self.texte(e)
                elif t == "MTEXT":
                    self.mtexte(e)
                else:
                    self.non_gerees[t] += 1
                if t not in ("INSERT", *COTES) and not _fini(self.objets[avant:]):
                    raise _NonFini
            except _NonFini:
                del self.objets[avant:]
                self.ignorees["coordonnée non finie"] += 1
            except (ValueError, TypeError, ZeroDivisionError, AttributeError) as exc:
                self.ignorees[f"{t} illisible ({exc.__class__.__name__})"] += 1
            if len(self.objets) > OBJETS_MAX:
                raise ErreurDepot(msg("refus.dxf.lire", valeur=OBJETS_MAX))

    def ligne(self, e) -> None:
        p1, p2 = self.point(e.dxf.start), self.point(e.dxf.end)
        if p1 == p2:
            self.ignorees["longueur nulle"] += 1
            return
        self.objets.append({"type": "ligne", "x": p1[0], "y": p1[1], "x2": p2[0], "y2": p2[1], **self.trait(e)})

    def cercle(self, e) -> None:
        centre = e.ocs().to_wcs(e.dxf.center)
        r = e.dxf.radius * self.k
        cx, cy = self.point(centre)
        if r <= 0:
            self.ignorees["rayon nul"] += 1
            return
        r = round(r, 4)
        self.objets.append({"type": "cercle", "x": round(cx - r, 4), "y": round(cy - r, 4), "largeur": round(2 * r, 4),
                            "hauteur": round(2 * r, 4), **self.trait(e)})

    def ellipse(self, e) -> bool:
        """Ellipse entière, d'axe horizontal ou vertical, dans le plan XY : objet ellipse. Sinon polyligne."""
        entiere = abs((e.dxf.end_param - e.dxf.start_param) % (2 * math.pi)) < 1e-9 and e.dxf.end_param != e.dxf.start_param
        axe = e.dxf.major_axis
        if not entiere or abs(e.dxf.extrusion[2] - 1) > 1e-9 or not (abs(axe[0]) < 1e-9 or abs(axe[1]) < 1e-9):
            return False
        a = math.hypot(axe[0], axe[1]) * self.k
        b = a * e.dxf.ratio
        w, h = (2 * a, 2 * b) if abs(axe[1]) < 1e-9 else (2 * b, 2 * a)
        cx, cy = self.point(e.dxf.center)
        if w <= 0 or h <= 0:
            self.ignorees["rayon nul"] += 1
            return True
        self.objets.append({"type": "ellipse", "x": round(cx - w / 2, 4), "y": round(cy - h / 2, 4), "largeur": round(w, 4),
                            "hauteur": round(h, 4), **self.trait(e)})
        return True

    def courbe(self, e) -> None:
        from ezdxf import path

        if e.dxftype() == "POLYLINE" and not e.is_2d_polyline:
            if e.is_poly_face_mesh or e.is_polygon_mesh:
                self.non_gerees["POLYLINE (maillage)"] += 1
                return
        chemin = path.make_path(e)
        distance = TOLERANCE / self.k if self.k else TOLERANCE
        for sous in chemin.sub_paths() if chemin.has_sub_paths else [chemin]:
            points = [self.point(v) for v in sous.flattening(distance)]
            dedoublonnes = [p for k, p in enumerate(points) if k == 0 or p != points[k - 1]]
            ferme = bool(getattr(e, "closed", False) or getattr(e, "is_closed", False)) or (
                len(dedoublonnes) > 2 and dedoublonnes[0] == dedoublonnes[-1])
            if ferme and len(dedoublonnes) > 2 and dedoublonnes[0] == dedoublonnes[-1]:
                dedoublonnes.pop()
            if len(dedoublonnes) < 2:
                self.ignorees["longueur nulle"] += 1
                continue
            (x, y), *suite = dedoublonnes
            self.objets.append({"type": "polyligne", "x": x, "y": y, "points": [[px, py] for px, py in suite],
                                "ferme": ferme and len(dedoublonnes) > 2, **self.trait(e)})

    @staticmethod
    def _sommets(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
        sommets = [p for k, p in enumerate(points) if k == 0 or p != points[k - 1]]
        if len(sommets) > 1 and sommets[0] == sommets[-1]:
            sommets.pop()
        return sommets

    def polygone_rempli(self, points: list[tuple[float, float]], e,
                        ilots: list[list[tuple[float, float]]] | None = None) -> bool:
        """Polygone fermé rempli (« Fläche füllen » d'EPLAN), troué de ses `ilots` ; faux s'il est dégénéré."""
        sommets = self._sommets(points)
        if len(sommets) < 3:
            self.ignorees["surface nulle"] += 1
            return False
        (x, y), *suite = sommets
        trous = [[[px, py] for px, py in c] for c in (self._sommets(i) for i in ilots or []) if len(c) >= 3]
        self.objets.append({"type": "polyligne", "x": x, "y": y, "points": [[px, py] for px, py in suite], "ferme": True,
                            "rempli": True, **({"ilots": trous} if trous else {}), **self.trait(e)})
        self.ilots += len(trous)
        return True

    def hachure(self, e) -> None:
        """Hachure pleine : un polygone rempli par contour ; à motif : les lignes du motif."""
        from ezdxf import path
        from ezdxf.render import hatching

        self.hachures += 1
        if e.dxf.get("solid_fill", 0):
            distance = TOLERANCE / self.kp if self.kp else TOLERANCE
            contours = [self._sommets([self.point(v) for v in c.flattening(distance)]) for c in path.from_hatch(e)]
            for exterieur, ilots in surfaces_trouees(contours):
                self.polygone_rempli(exterieur, e, ilots)
            return
        trait = self.trait(e)
        n = 0
        for a, b in hatching.hatch_entity(e):
            p1, p2 = self.point(a), self.point(b)
            if p1 == p2:
                continue
            n += 1
            self.objets.append({"type": "ligne", "x": p1[0], "y": p1[1], "x2": p2[0], "y2": p2[1], **trait})
            if len(self.objets) > OBJETS_MAX:
                raise ErreurDepot(msg("refus.dxf.lire", valeur=OBJETS_MAX))
        if not n:
            self.ignorees["hachure sans motif lisible"] += 1

    def solide(self, e) -> None:
        """SOLID, TRACE : quadrilatère (ou triangle) plein ; sommets dans l'ordre 1, 2, 4, 3 du DXF."""
        ocs = e.ocs()
        v = [ocs.to_wcs(e.dxf.get(f"vtx{i}")) for i in range(4) if e.dxf.hasattr(f"vtx{i}")]
        if len(v) == 4:
            v = [v[0], v[1], v[3], v[2]]
        self.polygone_rempli([self.point(p) for p in v], e)

    def _poser_texte(self, contenu: str, p, rotation: float, hauteur: float, decalage: float = 0.0) -> None:
        """Texte à sa hauteur (capitales, unités DXF), son angle et son **alignement** ; `decalage` : part de sa largeur
        dont le début de la ligne de base est avant le point (0,5 centré, 1 à droite), gardée en alignement du texte
        (`centre`, `droite`) comme l'alignement des textes d'EPLAN : le texte reste calé sur son point quelle que soit
        la police."""
        contenu = contenu.strip()
        if not contenu:
            self.ignorees["texte vide"] += 1
            return
        taille = round(hauteur * self.kp / HAUTEUR_CAPITALES, 3) if hauteur and hauteur > 0 else None
        angle = round(rotation % 360, 4)
        x, y = self.point(p)
        self.textes += 1
        o: dict[str, Any] = {"type": "texte", "x": x, "y": y, "contenu": contenu}
        alignement = {0.5: "centre", 1.0: "droite"}.get(decalage)
        if alignement:
            o["alignement"] = alignement
        if taille:
            o["taille_texte"] = taille
        if angle and abs(angle - 360) > 1e-6:
            o["angle"] = angle
        self.objets.append(o)

    def texte(self, e) -> None:
        p = e.dxf.insert
        halign, valign = e.dxf.get("halign", 0), e.dxf.get("valign", 0)
        if halign or valign:
            p = e.dxf.get("align_point", p) or p
        h = e.dxf.get("height", 2.5)
        decalage = {1: 0.5, 2: 1.0, 4: 0.5}.get(halign, 0.0)  # centre, droite, milieu
        if valign in (2, 3) or halign == 4:  # milieu, haut : la ligne de base est sous le point
            r = math.radians(e.dxf.get("rotation", 0))
            d = h / 2 if valign == 2 or halign == 4 else h
            p = (p[0] + d * math.sin(r), p[1] - d * math.cos(r), 0)
        self._poser_texte(e.plain_text(), e.ocs().to_wcs(p), e.dxf.get("rotation", 0), h, decalage)

    def mtexte(self, e) -> None:
        lignes = [x for x in e.plain_text(split=True)]
        h = e.dxf.get("char_height", 2.5)
        pas = h * 1.667 * e.dxf.get("line_spacing_factor", 1.0)
        rot = math.radians(e.get_rotation())
        ux, uy = math.sin(rot), -math.cos(rot)  # vers le bas du texte
        attache = e.dxf.get("attachment_point", 1)
        n = len(lignes)
        decalage = {1: h, 2: h, 3: h, 4: h - (n - 1) * pas / 2 - h / 2, 5: h - (n - 1) * pas / 2 - h / 2,
                    6: h - (n - 1) * pas / 2 - h / 2}.get(attache, -(n - 1) * pas)  # 7 à 9 : la dernière ligne au point
        horizontal = {2: 0.5, 5: 0.5, 8: 0.5, 3: 1.0, 6: 1.0, 9: 1.0}.get(attache, 0.0)
        x0, y0 = e.dxf.insert[0], e.dxf.insert[1]
        for k, ligne in enumerate(lignes):
            d = decalage + k * pas
            self._poser_texte(ligne, (x0 + ux * d, y0 + uy * d), e.get_rotation(), h, horizontal)


def lire_dxf(contenu: bytes):
    """Document ezdxf d'un fichier DXF (ASCII ou binaire) ; un DWG est refusé avec la marche à suivre."""
    if len(contenu) > TAILLE_MAX:
        raise ErreurDepot(msg("refus.dxf.lire_dxf", n=len(contenu), valeur=TAILLE_MAX))
    if contenu[:4] == b"AC10" and b"SECTION" not in contenu[:4096]:
        raise ErreurDepot(msg("refus.dxf.lire_dxf.2"))
    try:
        from ezdxf import recover
    except ImportError as exc:  # pragma: no cover - dépend de l'installation
        raise ErreurDepot(msg("refus.dxf.lire_dxf.3")) from exc
    from ezdxf.lldxf.const import DXFError

    try:
        doc, _audit = recover.read(io.BytesIO(contenu))
    except (DXFError, UnicodeDecodeError, ValueError, IndexError, EOFError) as exc:
        raise ErreurDepot(msg("refus.dxf.lire_dxf.4", exc=exc)) from None
    return doc


def importer_dxf(session: Session, page: Page, contenu: bytes, x: float = 0.0, y: float = 0.0, echelle: float = 1.0,
                 calques: Iterable[str] | None = None, ecrire: bool = True) -> dict[str, Any]:
    """Pose le contenu d'un DXF en dessin libre de la page ; rapport : objets créés par type, entités non gérées
    et ignorées par type, unités lues, remarques. `ecrire=False` : simulation."""
    from tableau.db.depot_implantation import echelle as echelle_page
    from tableau.db.depot_schemas import cadre, nom_page, verifier_modifiable
    from tableau.db.schemas import ObjetGraphique

    verifier_modifiable(page)
    if page.type not in PAGES_ADMISES:
        raise ErreurDepot(msg("refus.dxf.importer_dxf", nom_page=nom_page(page), type=page.type, liste=' ou '.join(PAGES_ADMISES)))
    try:
        echelle = float(echelle)
    except (TypeError, ValueError):
        raise ErreurDepot(msg("refus.dxf.importer_dxf.4", echelle=echelle)) from None
    if not (echelle > 0 and math.isfinite(echelle)):
        raise ErreurDepot(msg("refus.dxf.importer_dxf.2"))
    try:
        x, y = float(x), float(y)
    except (TypeError, ValueError):
        raise ErreurDepot(msg("refus.dxf.importer_dxf.5")) from None
    if not (math.isfinite(x) and math.isfinite(y)):
        raise ErreurDepot(msg("refus.dxf.importer_dxf.5"))
    doc = lire_dxf(contenu)
    code_unite = int(doc.header.get("$INSUNITS", 0) or 0)
    if code_unite not in UNITES_MM:
        raise ErreurDepot(msg("refus.dxf.importer_dxf.3", code_unite=code_unite))
    facteur = UNITES_MM[code_unite] * echelle  # unités du DXF → mm (réels sur une page d'implantation)
    if page.type == "implantation":
        c, e = cadre(page), echelle_page(page)

        def vers_page(rx: float, ry: float) -> tuple[float, float]:
            return c.x0 + rx / e, c.y0 + ry / e
    else:
        def vers_page(rx: float, ry: float) -> tuple[float, float]:
            return rx, ry
    lecture = _Lecture(doc, (x, y), facteur, vers_page, set(calques) if calques else None,
                       echelle_page(page) if page.type == "implantation" else 1.0)
    espace = doc.modelspace()
    calques_fichier = Counter(str(e.dxf.get("layer", "0")) for e in espace)
    lecture.lire(espace)
    remarques = []
    doubles = [n for n in CALQUES_PAGE if n in calques_fichier and (lecture.calques is None or n in lecture.calques)]
    if doubles:
        remarques.append(msg("cli.page.importer_dxf.calques_doubles", liste=", ".join(doubles)))
    if lecture.cotes:
        remarques.append(msg("cli.page.importer_dxf.cotes", n=lecture.cotes))
    if lecture.hachures:
        remarques.append(msg("cli.page.importer_dxf.hachures", n=lecture.hachures))
    if lecture.ilots:
        remarques.append(msg("cli.page.importer_dxf.ilots", n=lecture.ilots))
    c = cadre(page)
    hors = sum(1 for o in lecture.objets if not (0 <= o["x"] <= c.largeur and 0 <= o["y"] <= c.hauteur))
    if hors:
        remarques.append(msg("cli.page.importer_dxf.hors_feuille", n=hors))
    if ecrire:
        verifier_modifiable(page)
        for o in lecture.objets:
            session.add(ObjetGraphique(page=page, **o))
        session.flush()
    return {
        "page": nom_page(page),
        "textes": lecture.textes, "hachures": lecture.hachures, "cotes": lecture.cotes,
        "unites": NOMS_UNITES.get(code_unite, str(code_unite)),
        "facteur": facteur,
        "objets": len(lecture.objets),
        "par_type": dict(sorted(Counter(o["type"] for o in lecture.objets).items())),
        "non_gerees": dict(sorted(lecture.non_gerees.items())),
        "ignorees": dict(sorted(lecture.ignorees.items())),
        "remarques": remarques,
        "hors_feuille": hors,
        "ilots": lecture.ilots,
        "calques": dict(sorted(calques_fichier.items())),
        "calques_page": doubles,
        "ecrit": bool(ecrire),
    }
