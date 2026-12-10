"""Topologie entre armoires, comme le module Topology d'EPLAN (écarts E-09-058 à E-09-081).

**Page de topologie** (type de page `topologie`, « Topologie » d'EPLAN) : un plan à l'échelle (`page.echelle`, 100 pour
1:100) sur lequel on dessine un **réseau** de chemins de routage. Les objets sont en mm sur la page, comme le dessin
libre ; un plan DXF importé sur la page sert de fond (`tableau.db.depot_dxf`).

**Objets du réseau** (`ObjetTopologie`) :

- **point de routage** (« Routingpunkt ») : coude, jonction, percement, sortie ; il peut porter une longueur de routage
  (m), ajoutée à ce qui passe par lui. Avec une `structure` (`+S01`), c'est un **point de routage de structure**
  (« Topologie-Struktur-Routingpunkt ») : il tient lieu de bout de route à tous les appareils de cette structure, sans
  qu'on les place un à un — une armoire et tout ce qu'elle contient ;
- **chemin de routage** (« Routingstrecke ») : polyligne entre deux points de routage ou cibles ; seuls ses deux bouts
  relient, ses sommets intérieurs ne sont que du dessin. Longueur de routage : la longueur **saisie** (m), sinon la
  longueur **automatique** (longueur dessinée × échelle de la page), comme EPLAN. Un type (tube, goulotte, chemin de
  câbles : texte libre) et une section utile (mm², pour le taux de remplissage) ;
- **cible** (« Topologiefunktion », bout de route) : un appareil du projet (un capteur de terrain) placé sur le plan ; un
  appareil n'a qu'une cible dans le projet.

**Choix où l'aide d'EPLAN est muette ou plus riche que nécessaire** :

- un chemin terminé dans le vide reçoit un point de routage à ce bout (EPLAN : un chemin finit toujours à un point) ;
- un point de routage posé sur le milieu d'un chemin le **coupe en deux** (EPLAN demande un point à chaque croisement) ;
- désignations `PR1`, `PR2`… (points) et `CR1`, `CR2`… (chemins), uniques dans le projet ;
- une structure n'a qu'un point de routage de structure dans le projet, un appareil qu'une cible ;
- un réseau tient sur une page : deux pages de topologie ne sont pas reliées entre elles (pas de dénivelé, E-09-068).

**Router** (`router`, commande « Routen » d'EPLAN) : chaque connexion du schéma dont les deux bouts tombent à deux
endroits différents du réseau est routée par le **plus court chemin** (Dijkstra). Le bout d'une connexion est la cible de
son appareil, à défaut le point de routage de structure le plus précis qui contient l'appareil (`+S01.R1` avant
`+S01`). Une connexion dont les deux bouts tombent au même endroit, ou hors du réseau, n'est pas concernée ; un seul
bout dans le réseau : `sans_bout` (il manque une cible ou un point de structure) ; pas de route : `sans_chemin`.
Une cible reliée à aucun chemin reçoit, au routage, un **chemin généré** vers le point de routage le plus proche de sa
page (E-09-061) : il reste, n'est pas refait à chaque routage et ne compte que sa longueur saisie (0 à défaut).

**Longueurs** (E-09-078) : longueur dans le réseau = longueurs des chemins et des points traversés ; une connexion hors
câble y ajoute une fois la longueur supplémentaire du standard (`routage.longueur_supplementaire`), arrondie au mm.
**Câble** (E-09-079) : chacune de ses connexions est routée ; le **chemin commun** est le tracé que suivent le plus de
ses connexions, et sa longueur dans le réseau celle de ce tracé. La **longueur proposée** du câble (m) est composée
comme EPLAN additionne les tronçons : parties routées dans les armoires (`tableau.db.depot_routage`, du bout à
l'entrée de câble) + réseau, arrondie au décimètre supérieur ; la longueur extérieure **saisie** sur le câble
(`longueur_exterieure`) remplace celle du réseau (saisie > réseau, comme la longueur saisie d'un chemin d'EPLAN
l'emporte sur l'automatique). Elle est écrite dans `longueur` si le câble n'en a pas ou si elle venait d'un routage
(`longueur_routee`), jamais par-dessus une longueur saisie à la main.

**Remplissage** (E-09-081) : pour chaque chemin parcouru, section occupée (Σ π d² / 4 des câbles, à leur diamètre
extérieur, et des fils hors câble, au diamètre de leur section) et, s'il a une section utile, le taux en %. EPLAN ne
donne ni formule ni limite : le taux est affiché, pas contrôlé.

**Type de chemin** (E-09-069) : chaque connexion et câble routés portent les types des chemins traversés, dans l'ordre
du tracé, séparés par des points-virgules.

Le résultat est mémorisé (`RoutageTopologie`) avec une empreinte de ses entrées : il est **périmé** quand le réseau, les
bouts, les connexions ou les réglages changent (`topologie.routage_perime`).
"""

from __future__ import annotations

import hashlib
import heapq
import json
import math
import uuid
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.constats import Constat, avertissement, info, msg
from tableau.db.depot import ErreurDepot
from tableau.db.projets import Appareil, PointConnexion, Projet, RepereStructure, structure_de
from tableau.db.schemas import TYPES_OBJET_TOPOLOGIE, ObjetTopologie, Page, RoutageTopologie

INCHANGE: Any = object()
PREFIXES = {"point": "PR", "chemin": "CR"}
TOLERANCE = 1.5
"""Distance (mm sur la page) sous laquelle le bout d'un chemin s'accroche à un point de routage ou à une cible."""
ECHELLE_DEFAUT = 100.0
"""Échelle proposée d'une page de topologie neuve (1:100, une des échelles des symboles de topologie d'EPLAN)."""
STATUTS = ("route", "sans_bout", "sans_chemin")


# --- page et lecture -----------------------------------------------------------------------------------------------


def verifier_topologie(page: Page) -> None:
    from tableau.db.depot_schemas import nom_page, verifier_modifiable

    verifier_modifiable(page)
    if page.type != "topologie":
        raise ErreurDepot(msg("refus.topologie.page", nom_page=nom_page(page), type=page.type))


def echelle(page: Page) -> float:
    return float(page.echelle or 1)


def pages_topologie(session: Session, projet: Projet) -> list[Page]:
    from tableau.db.depot_schemas import pages

    return [p for p in pages(session, projet) if p.type == "topologie"]


def objets_du_projet(session: Session, projet: Projet) -> list[ObjetTopologie]:
    return [o for p in pages_topologie(session, projet) for o in sorted(p.objets_topologie, key=_ordre)]


def _ordre(o: ObjetTopologie) -> tuple:
    return (TYPES_OBJET_TOPOLOGIE.index(o.type), _cle_naturelle(nom(o)))


def _cle_naturelle(texte: str) -> tuple:
    import re

    return tuple(int(x) if x.isdigit() else x for x in re.split(r"(\d+)", texte))


def nom(o: ObjetTopologie) -> str:
    """Nom d'un objet du réseau : sa désignation ; une cible porte le repère de son appareil, un point de routage de
    structure sa désignation (`PR1`)."""
    if o.type == "cible":
        return o.appareil.repere if o.appareil is not None else "?"
    return o.designation


def _mm(v: Any, quoi: str = "x") -> float:
    try:
        return round(float(str(v).replace(",", ".")), 3)
    except (TypeError, ValueError):
        raise ErreurDepot(msg("refus.topologie.nombre", quoi=quoi, valeur=v)) from None


def lire_longueur(valeur: Any) -> float | None:
    """Longueur de routage saisie (m) : `12,5`, `"12.5 m"` ; vide : None (automatique)."""
    if valeur in (None, ""):
        return None
    from tableau.db.depot_cables import lire_longueur as lire

    v = lire(valeur)
    if v is None or v < 0:
        raise ErreurDepot(msg("refus.topologie.longueur", valeur=valeur))
    return v


def lire_section(valeur: Any) -> float | None:
    if valeur in (None, ""):
        return None
    try:
        v = float(str(valeur).replace(",", "."))
    except ValueError:
        v = -1
    if v <= 0:
        raise ErreurDepot(msg("refus.topologie.section", valeur=valeur))
    return v


def lire_points(points: Any) -> list[list[float]]:
    """Sommets d'un chemin : `[[x, y], …]` ou `"x,y; x,y"` ; deux au moins, sans doublon consécutif."""
    if isinstance(points, str):
        points = [m.split(",") for m in points.replace(" ", "").split(";") if m]
    try:
        sommets = [[_mm(p[0]), _mm(p[1])] for p in points or []]
    except (TypeError, IndexError, KeyError):
        raise ErreurDepot(msg("refus.topologie.points")) from None
    sortie: list[list[float]] = []
    for p in sommets:
        if not sortie or sortie[-1] != p:
            sortie.append(p)
    if len(sortie) < 2:
        raise ErreurDepot(msg("refus.topologie.points"))
    return sortie


def longueur_dessinee(o: ObjetTopologie) -> float:
    """Longueur dessinée d'un chemin, en mm sur la page."""
    pts = o.points or []
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:], strict=False))


def longueur_auto(o: ObjetTopologie) -> float:
    """Longueur automatique (m) : longueur dessinée × échelle de la page ; un chemin généré ou un point : 0."""
    if o.type != "chemin" or (o.proprietes or {}).get("genere"):
        return 0.0
    return round(longueur_dessinee(o) * echelle(o.page) / 1000, 3)


def longueur_routage(o: ObjetTopologie) -> float:
    """Longueur de routage (m) : la saisie, sinon l'automatique (comme EPLAN)."""
    return float(o.longueur) if o.longueur is not None else longueur_auto(o)


def decrire(o: ObjetTopologie) -> dict[str, Any]:
    pr = o.proprietes or {}
    d: dict[str, Any] = {"id": str(o.id), "page": str(o.page_id), "type": o.type, "designation": o.designation, "nom": nom(o),
                         "x": o.x, "y": o.y, "longueur": o.longueur, "longueur_routage": longueur_routage(o)}
    if o.type == "chemin":
        d.update(points=o.points or [], depart=str(o.depart_id) if o.depart_id else None,
                 arrivee=str(o.arrivee_id) if o.arrivee_id else None,
                 de=nom(o.depart) if o.depart is not None else None, vers=nom(o.arrivee) if o.arrivee is not None else None,
                 longueur_auto=longueur_auto(o), type_chemin=pr.get("type_chemin") or None, section=pr.get("section"),
                 genere=bool(pr.get("genere")))
    elif o.type == "point":
        d.update(structure=o.structure.texte if o.structure is not None else None)
    else:
        d.update(appareil=o.appareil.repere if o.appareil is not None else None,
                 appareil_id=str(o.appareil_id) if o.appareil_id else None)
    return d


# --- écriture ------------------------------------------------------------------------------------------------------


def _designation(session: Session, projet: Projet, type_: str, voulue: str | None, sauf: ObjetTopologie | None = None) -> str:
    pris = {o.designation for o in objets_du_projet(session, projet) if o is not sauf and o.designation}
    if voulue and str(voulue).strip():
        voulue = str(voulue).strip()
        if len(voulue) > 60 or voulue in pris:
            raise ErreurDepot(msg("refus.topologie.designation", voulue=voulue))
        return voulue
    n = 1
    while f"{PREFIXES[type_]}{n}" in pris:
        n += 1
    return f"{PREFIXES[type_]}{n}"


def objet_par_nom(session: Session, projet: Projet, texte: str) -> ObjetTopologie:
    """Objet du réseau par sa désignation (`PR1`, `CR2`), par le repère de l'appareil d'une cible ou par la structure
    d'un point de routage de structure (`+S01`)."""
    texte = str(texte or "").strip()
    objets = objets_du_projet(session, projet)
    for o in objets:
        if texte and (o.designation == texte or (o.type == "cible" and o.appareil is not None
                                                 and texte in (o.appareil.repere, o.appareil.identifiant))
                      or (o.structure is not None and o.structure.texte == texte)):
            return o
    raise ErreurDepot(msg("refus.topologie.inconnu", nom=texte))


def _structure(projet: Projet, texte: Any) -> RepereStructure:
    from tableau.db.depot_projets import lire_structure

    valeurs = lire_structure(str(texte).strip())
    if len(valeurs) != 1:
        raise ErreurDepot(msg("refus.topologie.structure", valeur=texte))
    (aspect, code), = valeurs.items()
    r = next((x for x in projet.structures if x.aspect == aspect and x.code == code), None)
    if r is None:
        raise ErreurDepot(msg("refus.topologie.structure_inconnue", valeur=f"{aspect}{code}"))
    return r


def _noeud_en(page: Page, x: float, y: float, sauf: ObjetTopologie | None = None) -> ObjetTopologie | None:
    proches = [(math.dist((o.x, o.y), (x, y)), o) for o in page.objets_topologie
               if o.type != "chemin" and o is not sauf and math.dist((o.x, o.y), (x, y)) <= TOLERANCE]
    return min(proches, key=lambda t: (t[0], nom(t[1])))[1] if proches else None


def ajouter_point(session: Session, page: Page, x: Any, y: Any, designation: str | None = None, structure: Any = None,
                  longueur: Any = None, couper: bool = True) -> ObjetTopologie:
    """Pose un point de routage ; `structure` (`+S01`) : point de routage de structure. Posé sur le milieu d'un chemin
    (`couper`), il le coupe en deux chemins qui s'y rejoignent."""
    verifier_topologie(page)
    x, y = _mm(x), _mm(y, "y")
    if _noeud_en(page, x, y) is not None:
        raise ErreurDepot(msg("refus.topologie.occupe"))
    rs = None
    if structure not in (None, ""):
        rs = _structure(page.projet, structure)
        _structure_libre(session, page.projet, rs)
    o = ObjetTopologie(page=page, type="point", designation=_designation(session, page.projet, "point", designation), x=x, y=y,
                       structure=rs, longueur=lire_longueur(longueur), proprietes={})
    session.add(o)
    session.flush()
    if couper:
        for c in [c for c in page.objets_topologie if c.type == "chemin"]:
            _couper(session, c, o)
    session.flush()
    return o


def _structure_libre(session: Session, projet: Projet, rs: RepereStructure, sauf: ObjetTopologie | None = None) -> None:
    if any(o.structure_id == rs.id and o is not sauf for o in objets_du_projet(session, projet)):
        raise ErreurDepot(msg("refus.topologie.structure_prise", structure=rs.texte))


def _couper(session: Session, c: ObjetTopologie, p: ObjetTopologie) -> bool:
    """Coupe le chemin `c` au point de routage `p` s'il est sur un de ses segments, hors de ses bouts."""
    pts = c.points or []
    for i, (a, b) in enumerate(zip(pts, pts[1:], strict=False)):
        long_ = math.dist(a, b)
        if long_ == 0:
            continue
        t = ((p.x - a[0]) * (b[0] - a[0]) + (p.y - a[1]) * (b[1] - a[1])) / long_ ** 2
        if not 0 <= t <= 1:
            continue
        pied = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
        if math.dist(pied, (p.x, p.y)) > TOLERANCE:
            continue
        if math.dist(pts[0], (p.x, p.y)) <= TOLERANCE or math.dist(pts[-1], (p.x, p.y)) <= TOLERANCE:
            return False
        ici = [p.x, p.y]
        debut = [*pts[:i + 1], ici]
        fin = [ici, *pts[i + 1:]]
        debut = [q for k, q in enumerate(debut) if k == 0 or q != debut[k - 1]]
        fin = [q for k, q in enumerate(fin) if k == 0 or q != fin[k - 1]]
        if len(debut) < 2 or len(fin) < 2:
            return False
        saisie = c.longueur
        total = longueur_dessinee(c) or 1.0
        arrivee = c.arrivee
        c.points, c.arrivee = debut, p
        part = longueur_dessinee(c) / total
        suite = ObjetTopologie(page=c.page, type="chemin", designation=_designation(session, c.page.projet, "chemin", None),
                               x=ici[0], y=ici[1], points=fin, depart=p, arrivee=arrivee,
                               proprietes={k: v for k, v in (c.proprietes or {}).items() if k != "genere"})
        if saisie is not None:  # longueur saisie : partagée au prorata du dessin
            c.longueur, suite.longueur = round(saisie * part, 3), round(saisie * (1 - part), 3)
        session.add(suite)
        session.flush()
        return True
    return False


def ajouter_cible(session: Session, page: Page, appareil: Appareil | str, x: Any, y: Any) -> ObjetTopologie:
    """Place un appareil comme cible (fonction de topologie) : un bout de route. Un câble n'est pas un bout de route."""
    from tableau.db.depot_cables import est_cable
    from tableau.db.depot_projets import appareil_par_repere

    verifier_topologie(page)
    ap = appareil if isinstance(appareil, Appareil) else appareil_par_repere(page.projet, str(appareil))
    if ap.projet_id != page.projet_id:
        raise ErreurDepot(msg("refus.topologie.inconnu", nom=ap.repere))
    if est_cable(ap):
        raise ErreurDepot(msg("refus.topologie.cible_cable", repere=ap.repere))
    if any(o.appareil_id == ap.id for o in objets_du_projet(session, page.projet)):
        raise ErreurDepot(msg("refus.topologie.cible_prise", repere=ap.repere))
    x, y = _mm(x), _mm(y, "y")
    if _noeud_en(page, x, y) is not None:
        raise ErreurDepot(msg("refus.topologie.occupe"))
    o = ObjetTopologie(page=page, type="cible", designation="", x=x, y=y, appareil=ap, proprietes={})
    session.add(o)
    session.flush()
    return o


def _bout(session: Session, page: Page, voulu: Any, sommet: list[float], creer: bool) -> ObjetTopologie | None:
    """Ce à quoi s'accroche un bout de chemin : l'objet désigné, sinon le point ou la cible sous le sommet, sinon un
    point de routage créé là (`creer`)."""
    if isinstance(voulu, ObjetTopologie):
        o = voulu
    elif voulu not in (None, ""):
        o = _objet(session, page, voulu)
    else:
        o = _noeud_en(page, sommet[0], sommet[1])
        if o is None and creer:
            o = ajouter_point(session, page, sommet[0], sommet[1], couper=True)
    if o is not None and (o.type == "chemin" or o.page_id != page.id):
        raise ErreurDepot(msg("refus.topologie.bout", nom=nom(o)))
    return o


def _objet(session: Session, page: Page, ref: Any) -> ObjetTopologie:
    try:
        o = session.get(ObjetTopologie, uuid.UUID(str(ref)))
    except ValueError:
        o = None
    return o if o is not None else objet_par_nom(session, page.projet, str(ref))


def ajouter_chemin(session: Session, page: Page, points: Any, depart: Any = None, arrivee: Any = None,
                   designation: str | None = None, longueur: Any = None, type_chemin: str | None = None, section: Any = None,
                   points_auto: bool = True, genere: bool = False) -> ObjetTopologie:
    """Dessine un chemin de routage par ses sommets. Chaque bout s'accroche au point de routage ou à la cible désigné
    (`depart`, `arrivee` : identifiant ou nom), sinon à celui qu'il touche ; un bout dans le vide reçoit un point de
    routage (`points_auto`)."""
    verifier_topologie(page)
    sommets = lire_points(points)
    d = _bout(session, page, depart, sommets[0], points_auto)
    a = _bout(session, page, arrivee, sommets[-1], points_auto)
    if d is not None and d is a:
        raise ErreurDepot(msg("refus.topologie.boucle"))
    if d is not None:
        sommets[0] = [d.x, d.y]
    if a is not None:
        sommets[-1] = [a.x, a.y]
    proprietes: dict[str, Any] = {}
    if type_chemin and str(type_chemin).strip():
        proprietes["type_chemin"] = str(type_chemin).strip()[:60]
    if (s := lire_section(section)) is not None:
        proprietes["section"] = s
    if genere:
        proprietes["genere"] = True
    o = ObjetTopologie(page=page, type="chemin", designation=_designation(session, page.projet, "chemin", designation),
                       x=sommets[0][0], y=sommets[0][1], points=sommets, depart=d, arrivee=a,
                       longueur=lire_longueur(longueur), proprietes=proprietes)
    session.add(o)
    session.flush()
    return o


def chemins_de(o: ObjetTopologie) -> list[ObjetTopologie]:
    """Chemins accrochés à un point de routage ou à une cible."""
    return sorted((c for c in o.page.objets_topologie if c.type == "chemin" and o.id in (c.depart_id, c.arrivee_id)),
                  key=lambda c: _cle_naturelle(c.designation))


def deplacer(session: Session, o: ObjetTopologie, x: Any, y: Any) -> None:
    """Déplace un objet du réseau. Un point ou une cible emmène les bouts des chemins qui y sont accrochés ; un chemin
    se translate en entier, puis ses bouts se raccrochent à ce qu'ils touchent (sinon ils restent libres)."""
    verifier_topologie(o.page)
    x, y = _mm(x), _mm(y, "y")
    if o.type == "chemin":
        dx, dy = x - o.x, y - o.y
        _poser_points(session, o, [[round(px + dx, 3), round(py + dy, 3)] for px, py in o.points or []])
        return
    autre = _noeud_en(o.page, x, y, sauf=o)
    if autre is not None:
        raise ErreurDepot(msg("refus.topologie.occupe"))
    for c in chemins_de(o):
        pts = [list(p) for p in c.points or []]
        if c.depart_id == o.id:
            pts[0] = [x, y]
        if c.arrivee_id == o.id:
            pts[-1] = [x, y]
        c.points = pts
        c.x, c.y = pts[0]
    o.x, o.y = x, y
    session.flush()


def _poser_points(session: Session, o: ObjetTopologie, sommets: list[list[float]]) -> None:
    d = _noeud_en(o.page, *sommets[0])
    a = _noeud_en(o.page, *sommets[-1])
    if d is not None and d is a:
        raise ErreurDepot(msg("refus.topologie.boucle"))
    if d is not None:
        sommets[0] = [d.x, d.y]
    if a is not None:
        sommets[-1] = [a.x, a.y]
    o.points, o.depart, o.arrivee = sommets, d, a
    o.x, o.y = sommets[0]
    session.flush()


def modifier(session: Session, o: ObjetTopologie, designation: Any = INCHANGE, longueur: Any = INCHANGE,
             type_chemin: Any = INCHANGE, section: Any = INCHANGE, structure: Any = INCHANGE, points: Any = INCHANGE,
             appareil: Any = INCHANGE) -> ObjetTopologie:
    """Propriétés d'un objet du réseau : désignation (point, chemin), longueur de routage saisie (m ; vide :
    automatique), type et section utile d'un chemin, sommets d'un chemin, structure d'un point (vide : point simple),
    appareil d'une cible."""
    verifier_topologie(o.page)
    projet = o.page.projet
    if designation is not INCHANGE:
        if o.type == "cible":
            raise ErreurDepot(msg("refus.topologie.designation_cible"))
        o.designation = _designation(session, projet, o.type, designation, sauf=o)
    if longueur is not INCHANGE:
        if o.type == "cible":
            raise ErreurDepot(msg("refus.topologie.longueur_cible"))
        o.longueur = lire_longueur(longueur)
    if type_chemin is not INCHANGE or section is not INCHANGE:
        if o.type != "chemin":
            raise ErreurDepot(msg("refus.topologie.chemin_seulement"))
        pr = dict(o.proprietes or {})
        if type_chemin is not INCHANGE:
            pr.pop("type_chemin", None)
            if type_chemin and str(type_chemin).strip():
                pr["type_chemin"] = str(type_chemin).strip()[:60]
        if section is not INCHANGE:
            pr.pop("section", None)
            if (s := lire_section(section)) is not None:
                pr["section"] = s
        o.proprietes = pr
    if points is not INCHANGE:
        if o.type != "chemin":
            raise ErreurDepot(msg("refus.topologie.chemin_seulement"))
        _poser_points(session, o, lire_points(points))
    if structure is not INCHANGE:
        if o.type != "point":
            raise ErreurDepot(msg("refus.topologie.point_seulement"))
        if structure in (None, ""):
            o.structure = None
        else:
            rs = _structure(projet, structure)
            _structure_libre(session, projet, rs, sauf=o)
            o.structure = rs
    if appareil is not INCHANGE:
        from tableau.db.depot_cables import est_cable
        from tableau.db.depot_projets import appareil_par_repere

        if o.type != "cible":
            raise ErreurDepot(msg("refus.topologie.cible_seulement"))
        ap = appareil if isinstance(appareil, Appareil) else appareil_par_repere(projet, str(appareil))
        if est_cable(ap):
            raise ErreurDepot(msg("refus.topologie.cible_cable", repere=ap.repere))
        if any(x.appareil_id == ap.id and x is not o for x in objets_du_projet(session, projet)):
            raise ErreurDepot(msg("refus.topologie.cible_prise", repere=ap.repere))
        o.appareil = ap
    session.flush()
    return o


def supprimer(session: Session, o: ObjetTopologie) -> None:
    """Supprime un objet du réseau ; les chemins accrochés à un point ou à une cible supprimés gardent un bout libre
    (signalé par le contrôle `topologie.chemin`)."""
    page = o.page
    verifier_topologie(page)
    if o.type != "chemin":
        for c in chemins_de(o):
            if c.depart_id == o.id:
                c.depart = None
            if c.arrivee_id == o.id:
                c.arrivee = None
        session.flush()
    session.delete(o)
    session.flush()
    session.expire(page, ["objets_topologie"])


# --- réseau et routage ---------------------------------------------------------------------------------------------


@dataclass
class Reseau:
    objets: list[ObjetTopologie]
    noeuds: dict[str, ObjetTopologie] = field(default_factory=dict)
    voisins: dict[str, list[tuple[str, ObjetTopologie, float]]] = field(default_factory=dict)
    """Identifiant d'un nœud → (nœud voisin, chemin, longueur de routage du chemin en mm)."""
    cibles: dict[uuid.UUID, ObjetTopologie] = field(default_factory=dict)
    structures: list[ObjetTopologie] = field(default_factory=list)

    def bout(self, ap: Appareil) -> ObjetTopologie | None:
        """Bout de route d'un appareil : sa cible, sinon le point de routage de structure le plus précis qui le
        contient."""
        if (c := self.cibles.get(ap.id)) is not None:
            return c
        s = structure_de(ap)
        for p in self.structures:
            r = s.get(p.structure.aspect)
            if r is not None and (r.code == p.structure.code or r.code.startswith(p.structure.code + ".")):
                return p
        return None

    def court(self, a: str, b: str) -> tuple[float, list[ObjetTopologie], list[ObjetTopologie]] | None:
        """Plus court chemin de `a` à `b` : (longueur en mm, chemins parcourus, nœuds traversés, bouts compris). Les
        points traversés ajoutent leur longueur de routage ; à longueur égale, le tracé aux désignations les plus
        petites (résultat stable)."""
        if a not in self.noeuds or b not in self.noeuds:
            return None
        cout = {a: (self._point(a), ())}
        tas: list[tuple[float, tuple, str]] = [(cout[a][0], (), a)]
        avant: dict[str, tuple[str, ObjetTopologie]] = {}
        while tas:
            d, trace, n = heapq.heappop(tas)
            if (d, trace) != cout.get(n):
                continue
            if n == b:
                break
            for v, chemin, longueur in self.voisins.get(n, []):
                nd = (round(d + longueur + self._point(v), 6), (*trace, _cle_naturelle(chemin.designation)))
                if v not in cout or nd < cout[v]:
                    cout[v] = nd
                    avant[v] = (n, chemin)
                    heapq.heappush(tas, (nd[0], nd[1], v))
        if b not in cout:
            return None
        chemins: list[ObjetTopologie] = []
        noeuds = [self.noeuds[b]]
        n = b
        while n != a:
            n, c = avant[n]
            chemins.append(c)
            noeuds.append(self.noeuds[n])
        return cout[b][0], chemins[::-1], noeuds[::-1]

    def _point(self, n: str) -> float:
        o = self.noeuds[n]
        return 1000 * float(o.longueur) if o.type == "point" and o.longueur else 0.0


def reseau(session: Session, projet: Projet) -> Reseau:
    r = Reseau(objets_du_projet(session, projet))
    for o in r.objets:
        if o.type == "chemin":
            continue
        r.noeuds[str(o.id)] = o
        if o.type == "cible" and o.appareil_id is not None:
            r.cibles[o.appareil_id] = o
        elif o.structure is not None:
            r.structures.append(o)
    r.structures.sort(key=lambda p: (-len(p.structure.code), p.structure.texte))
    for c in r.objets:
        if c.type == "chemin" and c.depart_id and c.arrivee_id and c.depart_id != c.arrivee_id:
            longueur = 1000 * longueur_routage(c)
            r.voisins.setdefault(str(c.depart_id), []).append((str(c.arrivee_id), c, longueur))
            r.voisins.setdefault(str(c.arrivee_id), []).append((str(c.depart_id), c, longueur))
    return r


@dataclass
class Liaison:
    """Connexion du schéma à router dans le réseau."""

    cle: str
    de: str
    vers: str
    numero: str | None
    couleur: str | None
    section: float | None
    cable: str | None
    bout_a: ObjetTopologie | None
    bout_b: ObjetTopologie | None
    appareil_a: str = ""
    appareil_b: str = ""


def liaisons(session: Session, projet: Projet, r: Reseau, sc=None) -> list[Liaison]:
    """Connexions du schéma qui concernent le réseau : un bout au moins y tombe, et pas les deux au même endroit."""
    from tableau.db.depot_schemas import calculer_schema

    sc = sc or calculer_schema(session, projet)
    sortie: list[Liaison] = []
    vus: dict[str, int] = {}
    for c in sc.resultat.connexions:
        if c.type != "liaison":
            continue
        base = f"{c.a.designation}|{c.b.designation}"
        vus[base] = vus.get(base, 0) + 1
        cle = base + (f"#{vus[base]}" if vus[base] > 1 else "")
        pa, pb = session.get(PointConnexion, c.a.id), session.get(PointConnexion, c.b.id)
        if pa is None or pb is None:
            continue
        a, b = r.bout(pa.fonction.appareil), r.bout(pb.fonction.appareil)
        if (a is None and b is None) or a is b:
            continue
        sortie.append(Liaison(cle, c.a.designation, c.b.designation, c.numero, c.couleur, c.section, c.cable, a, b,
                              c.a.appareil, c.b.appareil))
    return sortie


def _reglage(projet: Projet) -> dict[str, Any]:
    from tableau.db.depot_routage import reglages

    d = reglages(projet)
    return {"longueur_supplementaire": d["longueur_supplementaire"], "diametres": d["diametres"]}


def _empreinte(r: Reseau, ls: list[Liaison], reglage: dict[str, Any], cables: dict[str, Any]) -> str:
    d = {"reglage": reglage,
         "objets": [[str(o.id), o.type, o.designation, o.x, o.y, o.points, str(o.depart_id), str(o.arrivee_id),
                     str(o.structure_id), str(o.appareil_id), o.longueur, echelle(o.page) if o.type == "chemin" else None,
                     {k: v for k, v in (o.proprietes or {}).items() if k != "remplissage"}] for o in r.objets],
         "liaisons": [[x.cle, x.numero, x.section, x.cable, str(x.bout_a.id) if x.bout_a else None,
                       str(x.bout_b.id) if x.bout_b else None] for x in ls],
         "cables": cables}
    return hashlib.sha256(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()


def _diametres_cables(session: Session, projet: Projet, ls: list[Liaison], reglage: dict[str, Any], sc) -> dict[str, Any]:
    """Repère de câble → (identifiant de l'appareil, diamètre extérieur en mm, diamètre estimé ?, article)."""
    from tableau.db.depot_cables import _article_du_cable
    from tableau.db.depot_routage import diametre_cable

    voulus = {x.cable for x in ls if x.cable}
    sortie: dict[str, Any] = {}
    for cc in (getattr(sc, "cables", None) or {}).values():
        if cc.repere not in voulus:
            continue
        art = _article_du_cable(cc.appareil)
        sections = [f.proprietes.get("section") for f in cc.conducteurs if f.type == "conducteur"]
        d, estime = diametre_cable(art, sections, reglage)
        sortie[cc.repere] = [str(cc.appareil.id), d, estime, art.cle if art else None]
    return sortie


def generer_chemins(session: Session, projet: Projet) -> list[ObjetTopologie]:
    """Chemins générés (E-09-061) : chaque cible reliée à aucun chemin en reçoit un vers le point de routage le plus
    proche de sa page ; ils restent d'un routage à l'autre."""
    crees = []
    for page in pages_topologie(session, projet):
        points = [o for o in page.objets_topologie if o.type == "point"]
        for cible in sorted((o for o in page.objets_topologie if o.type == "cible"), key=nom):
            if not points or chemins_de(cible):
                continue
            p = min(points, key=lambda p: (math.dist((p.x, p.y), (cible.x, cible.y)), _cle_naturelle(p.designation)))
            crees.append(ajouter_chemin(session, page, [[cible.x, cible.y], [p.x, p.y]], depart=cible, arrivee=p,
                                        points_auto=False, genere=True))
            session.expire(page, ["objets_topologie"])
    return crees


def _types(chemins: list[ObjetTopologie]) -> str:
    types: list[str] = []
    for c in chemins:
        t = (c.proprietes or {}).get("type_chemin")
        if t and (not types or types[-1] != t):
            types.append(t)
    return ";".join(types)


def calculer(session: Session, projet: Projet, sc=None) -> dict[str, Any]:
    """Calcule le routage du réseau sans rien écrire : empreinte, connexions, câbles, remplissage."""
    from tableau.db.depot_routage import diametre
    from tableau.db.depot_schemas import calculer_schema

    sc = sc or calculer_schema(session, projet)
    r = reseau(session, projet)
    reglage = _reglage(projet)
    ls = liaisons(session, projet, r, sc)
    diam = _diametres_cables(session, projet, ls, reglage, sc)
    supplement = float(reglage["longueur_supplementaire"])
    lignes: list[dict[str, Any]] = []
    par_cable: dict[str, list[dict[str, Any]]] = {}
    traces: dict[str, list[ObjetTopologie]] = {}
    for x in ls:
        d: dict[str, Any] = {"cle": x.cle, "de": x.de, "vers": x.vers, "numero": x.numero, "couleur": x.couleur,
                             "section": x.section, "cable": x.cable, "appareil_de": x.appareil_a, "appareil_vers": x.appareil_b,
                             "bout_de": nom(x.bout_a) if x.bout_a else None, "bout_vers": nom(x.bout_b) if x.bout_b else None,
                             "statut": "route", "chemin": [], "noeuds": [], "longueur_reseau": None, "longueur": None,
                             "types_chemin": ""}
        if x.bout_a is None or x.bout_b is None:
            d.update(statut="sans_bout", manque=x.appareil_a if x.bout_a is None else x.appareil_b)
        else:
            t = r.court(str(x.bout_a.id), str(x.bout_b.id))
            if t is None:
                d["statut"] = "sans_chemin"
            else:
                longueur, chemins, noeuds = t
                traces[x.cle] = chemins
                d.update(chemin=[c.designation for c in chemins], noeuds=[nom(n) for n in noeuds],
                         longueur_reseau=round(longueur), types_chemin=_types(chemins),
                         longueur=round(longueur if x.cable else longueur + supplement))
        (par_cable.setdefault(x.cable, []) if x.cable else lignes).append(d)
    cables: list[dict[str, Any]] = []
    occupation: dict[str, dict[str, Any]] = {}

    def occuper(chemins: list[ObjetTopologie], diametre_: float, quoi: str) -> None:
        for c in chemins:
            o = occupation.setdefault(c.designation, {"connexions": 0, "cables": 0, "section": 0.0})
            o[quoi] += 1
            o["section"] += math.pi * diametre_ ** 2 / 4

    for repere in sorted(par_cable, key=_cle_naturelle):
        conducteurs = par_cable[repere]
        routes = [c for c in conducteurs if c["statut"] == "route"]
        appareil, d_ext, estime, article = diam.get(repere) or [None, 0.0, True, None]
        ligne: dict[str, Any] = {"cle": f"cable:{repere}", "repere": repere, "appareil": appareil, "article": article,
                                 "diametre": d_ext, "diametre_estime": estime, "conducteurs": len(conducteurs),
                                 "connexions": [c["cle"] for c in conducteurs], "statut": "route", "chemin": [], "noeuds": [],
                                 "bout_de": None, "bout_vers": None, "longueur_reseau": None, "longueur": None, "types_chemin": ""}
        if not routes:
            premier = conducteurs[0]
            ligne.update(statut=premier["statut"], bout_de=premier["bout_de"], bout_vers=premier["bout_vers"],
                         **({"manque": premier["manque"]} if premier.get("manque") else {}))
        else:
            # Chemin commun : le tracé que suivent le plus de connexions du câble (à égalité, le premier rencontré).
            compte: dict[tuple, int] = {}
            for c in routes:
                compte[tuple(c["chemin"])] = compte.get(tuple(c["chemin"]), 0) + 1
            commun = max(compte, key=lambda k: compte[k])
            modele = next(c for c in routes if tuple(c["chemin"]) == commun)
            ligne.update({k: modele[k] for k in ("chemin", "noeuds", "bout_de", "bout_vers", "longueur_reseau", "types_chemin")})
            ligne["longueur"] = modele["longueur_reseau"]
            ligne["partielles"] = len(conducteurs) - len(routes)
            occuper(traces[modele["cle"]], d_ext, "cables")
        cables.append(ligne)
    for d in lignes:
        if d["statut"] == "route":
            occuper(traces[d["cle"]], diametre(d["section"], reglage), "connexions")
    remplissage = []
    for c in r.objets:
        if c.type != "chemin":
            continue
        o = occupation.get(c.designation, {"connexions": 0, "cables": 0, "section": 0.0})
        utile = (c.proprietes or {}).get("section")
        remplissage.append({"id": str(c.id), "designation": c.designation, "connexions": o["connexions"], "cables": o["cables"],
                            "section_occupee": round(o["section"], 1), "section": utile,
                            "taux": round(100 * o["section"] / utile, 1) if utile else None})
    return {"empreinte": _empreinte(r, ls, reglage, diam), "parametres": reglage, "connexions": lignes, "cables": cables,
            "remplissage": remplissage}


def _memorise(session: Session, projet: Projet) -> RoutageTopologie | None:
    return session.scalars(select(RoutageTopologie).where(RoutageTopologie.projet_id == projet.id)).first()


def router(session: Session, projet: Projet) -> RoutageTopologie:
    """Commande « Router » : génère les chemins manquants des cibles, route les connexions et les câbles par le plus
    court chemin, mémorise le résultat et propose la longueur des câbles routés."""
    from tableau.db.base import maintenant

    if not objets_du_projet(session, projet):
        raise ErreurDepot(msg("refus.topologie.router"))
    generer_chemins(session, projet)
    resultat = calculer(session, projet)
    r = _memorise(session, projet)
    if r is None:
        r = RoutageTopologie(projet_id=projet.id)
        session.add(r)
    for c in resultat["cables"]:
        c["longueur_proposee"] = proposer_longueur(session, projet, c)
    r.empreinte, r.parametres = resultat["empreinte"], resultat["parametres"]
    r.connexions, r.cables, r.remplissage = resultat["connexions"], resultat["cables"], resultat["remplissage"]
    r.modifie_le = maintenant()
    session.flush()
    return r


def longueur_reseau_cable(session: Session, projet: Projet, appareil_id: Any) -> float | None:
    """Longueur (mm) du câble dans le réseau de topologie, d'après le routage mémorisé ; None : pas routé."""
    with session.no_autoflush:
        r = _memorise(session, projet)
    if r is None:
        return None
    x = next((c for c in r.cables or [] if c.get("appareil") == str(appareil_id) and c["statut"] == "route"), None)
    return float(x["longueur_reseau"]) if x is not None and x.get("longueur_reseau") is not None else None


def proposer_longueur(session: Session, projet: Projet, c: dict[str, Any]) -> str | None:
    """Propose la longueur d'un câble routé dans le réseau pour sa propriété `longueur` (m) : parties routées dans les
    armoires + réseau, au décimètre supérieur ; la longueur extérieure saisie remplace celle du réseau. Mêmes règles
    que le routage d'une armoire : `ecrite`, `inchangee`, `saisie` (longueur saisie gardée), `partiel` (une entrée de
    câble n'a pas encore sa partie routée), `verrouille`, None (câble non routé)."""
    from tableau.db.depot_cables import entrees_du_cable
    from tableau.db.depot_cables import lire_longueur as lire
    from tableau.db.depot_routage import entrees_utilisees, longueur_m
    from tableau.db.schemas import RoutageLieu
    from tableau.db.verrous import ErreurVerrou, verifier_libre

    if c["statut"] != "route" or not c.get("appareil"):
        return None
    ap = session.get(Appareil, uuid.UUID(c["appareil"]))
    if ap is None:
        return None
    with session.no_autoflush:
        routages = list(session.scalars(select(RoutageLieu).where(RoutageLieu.projet_id == projet.id)))
    parties = [x for r in routages for x in r.cables or []
               if x.get("appareil") == c["appareil"] and x["statut"] == "route" and x.get("longueur")]
    if sum(entrees_utilisees(x) for x in parties) < len(entrees_du_cable(ap)):
        return "partiel"
    interieure = sum(x["longueur"] for x in parties)
    exterieure = lire(ap.proprietes.get("longueur_exterieure"))
    if exterieure is not None:  # saisie > réseau
        proposee = round(longueur_m(interieure) + exterieure, 3)
    else:
        supplement = 0.0 if parties else float(_reglage(projet)["longueur_supplementaire"])
        proposee = longueur_m(interieure + c["longueur_reseau"] + supplement)
    actuelle = lire(ap.proprietes.get("longueur"))
    if actuelle is not None and not ap.proprietes.get("longueur_routee"):
        return "saisie"
    if actuelle is not None and abs(actuelle - proposee) < 1e-9:
        return "inchangee"
    try:
        verifier_libre(session, ap)
    except ErreurVerrou:
        return "verrouille"
    ap.proprietes = {**ap.proprietes, "longueur": proposee, "longueur_routee": True}
    return "ecrite"


def etat(session: Session, projet: Projet, sc=None) -> tuple[RoutageTopologie | None, bool]:
    """Routage mémorisé du réseau et s'il est périmé."""
    r = _memorise(session, projet)
    if r is None:
        return None, False
    try:
        perime = calculer(session, projet, sc)["empreinte"] != r.empreinte
    except ErreurDepot:
        perime = True
    return r, perime


def lire(session: Session, projet: Projet, sc=None) -> dict[str, Any]:
    """Réseau de topologie du projet et son routage : pages, objets, état (`absent`, `a_jour`, `perime`), connexions,
    câbles, remplissage ; et ce qui peut encore se placer (appareils hors câbles sans cible, structures sans point)."""
    from tableau.db.base import horodatage
    from tableau.db.depot_cables import est_cable
    from tableau.db.depot_schemas import nom_page

    r, perime = etat(session, projet, sc)
    objets = objets_du_projet(session, projet)
    taux = {x["id"]: x for x in (r.remplissage if r is not None else [])}
    pages = [{"id": str(p.id), "nom": nom_page(p), "echelle": echelle(p),
              "objets": [decrire(o) | ({"remplissage": taux[str(o.id)]} if str(o.id) in taux else {})
                         for o in sorted(p.objets_topologie, key=_ordre)]}
             for p in pages_topologie(session, projet)]
    connexions = list(r.connexions) if r is not None else []
    cables = list(r.cables) if r is not None else []
    routes = [x for x in [*connexions, *cables] if x["statut"] == "route"]
    places = {o.appareil_id for o in objets if o.appareil_id}
    structures = {o.structure_id for o in objets if o.structure_id}
    return {"etat": "absent" if r is None else "perime" if perime else "a_jour",
            "calcule_le": horodatage(r.modifie_le) if r is not None else None,
            "pages": pages, "connexions": connexions, "cables": cables,
            "remplissage": list(r.remplissage) if r is not None else [],
            "routes": len(routes), "non_routes": len(connexions) + len(cables) - len(routes),
            "longueur_totale": sum(x["longueur"] or 0 for x in routes),
            "appareils_libres": sorted((a.repere for a in projet.appareils if a.id not in places and not est_cable(a)),
                                       key=_cle_naturelle),
            "structures_libres": sorted(s.texte for s in projet.structures if s.id not in structures and s.aspect in ("+", "++"))}


# --- rapports ------------------------------------------------------------------------------------------------------


def lignes(session: Session, projet: Projet, garde=lambda repere: True, sc=None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Collections des rapports. `chemins_topologie` : un chemin de routage par ligne (longueur, type, remplissage du
    routage mémorisé) ; `routes_topologie` : une connexion ou un câble du routage mémorisé par ligne (bouts, chemins
    parcourus, longueur), ceux dont un appareil passe le filtre `garde`."""
    from tableau.db.depot_schemas import nom_page

    r, perime = etat(session, projet, sc)
    taux = {x["id"]: x for x in (r.remplissage if r is not None else [])}
    chemins = []
    for page in pages_topologie(session, projet):
        for o in sorted(page.objets_topologie, key=_ordre):
            if o.type != "chemin":
                continue
            d, t = decrire(o), taux.get(str(o.id), {})
            chemins.append({"rang": len(chemins) + 1, "page": nom_page(page), "designation": o.designation, "de": d["de"],
                            "vers": d["vers"], "longueur_m": d["longueur_routage"], "saisie": o.longueur is not None,
                            "genere": d["genere"], "type_chemin": d["type_chemin"], "section": d["section"],
                            "connexions": t.get("connexions", 0), "cables": t.get("cables", 0),
                            "section_occupee": t.get("section_occupee"), "taux": t.get("taux")})
    routes = []
    for x in ([*r.cables, *r.connexions] if r is not None else []):
        cable = "repere" in x
        if not cable and not (garde(x["appareil_de"]) or garde(x["appareil_vers"])):
            continue
        if cable and not garde(x["repere"]):
            continue
        routes.append({"rang": len(routes) + 1, "genre": "cable" if cable else "connexion", "cable": x["repere"] if cable else None,
                       "de": x.get("de"), "vers": x.get("vers"), "numero": x.get("numero"), "couleur": x.get("couleur"),
                       "section": x.get("section"), "conducteurs": x.get("conducteurs"), "diametre": x.get("diametre"),
                       "bout_de": x["bout_de"], "bout_vers": x["bout_vers"], "chemin": ";".join(x["chemin"]) or None,
                       "types_chemin": x["types_chemin"] or None, "longueur": x["longueur"],
                       "longueur_m": round(x["longueur"] / 1000, 3) if x["longueur"] is not None else None,
                       "route": x["statut"] == "route", "statut": x["statut"], "perime": perime})
    return chemins, routes


# --- contrôles -----------------------------------------------------------------------------------------------------


def controler_reseau(session: Session, projet: Projet) -> list[Constat]:
    """Contrôle du dessin du réseau (sans le schéma) : chemin dont un bout n'est relié à rien, point de routage relié
    à aucun chemin."""
    c: list[Constat] = []
    for page in pages_topologie(session, projet):
        relies = set()
        for o in page.objets_topologie:
            if o.type != "chemin":
                continue
            relies |= {o.depart_id, o.arrivee_id}
            if o.depart_id is None or o.arrivee_id is None:
                c.append(avertissement("topologie.chemin", msg("topologie.chemin", designation=o.designation), o.designation))
        for o in page.objets_topologie:
            if o.type == "point" and o.id not in relies:
                c.append(info("topologie.chemin", msg("topologie.chemin.point", designation=o.designation), o.designation))
    return c


def controler_routage(session: Session, projet: Projet, sc=None) -> list[Constat]:
    """Routage mémorisé : périmé, connexions et câbles non routés (hors ligne : il demande le schéma calculé)."""
    r, perime = etat(session, projet, sc)
    if r is None:
        return []
    if perime:
        return [info("topologie.routage_perime", msg("topologie.routage_perime"), None)]
    c: list[Constat] = []
    for x in [*r.cables, *r.connexions]:
        if x["statut"] == "route":
            continue
        quoi = x["repere"] if x.get("repere") else f"{x['de']} → {x['vers']}"
        objet = x.get("repere") or x.get("appareil_de") or None
        if x["statut"] == "sans_bout":
            c.append(avertissement("topologie.non_routable", msg("topologie.non_routable.sans_bout", quoi=quoi,
                                                                 manque=x.get("manque") or "?"), objet))
        else:
            c.append(avertissement("topologie.non_routable", msg("topologie.non_routable.sans_chemin", quoi=quoi,
                                                                 de=x.get("bout_de") or "?", vers=x.get("bout_vers") or "?"), objet))
    return c
