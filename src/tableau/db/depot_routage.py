"""Pro Panel, étape 2 : routage des fils dans les goulottes, comme le routage des connexions d'EPLAN Pro Panel.

Comme EPLAN (eplan.help, *Prinzip des Routens*), on part des connexions du schéma et du modèle 3D du lieu de montage
(`tableau.db.depot_3d`) ; on construit le **réseau de routage**, on y route chaque connexion par le plus court chemin,
et l'on mémorise sa **longueur** et son **chemin** (Routingstrecke). Tout est calculé à la demande et mémorisé
(`RoutageLieu`), puis signalé **périmé** dès que l'implantation, le schéma ou un article change.

**Points de raccordement** (le modèle de points de connexion, *Anschlussbild*, d'EPLAN) : chaque bout d'une connexion
est un point de connexion d'une fonction ; il est posé sur le pavé de l'appareil placé qui la porte (la fonction
elle-même, une borne, ou la fonction principale de l'appareil) :

1. à la position exacte que donne l'article (`dimensions.raccordements[marquage]` : `x`, `y` sur la face avant vue de
   face sans rotation, `z` en retrait), s'il la donne ;
2. sinon sur la **face avant** (face arrière pour un appareil de porte), en **haut** ou en **bas** selon le côté d'où
   part la liaison du point sur le schéma (port dirigé vers le haut, le bas, la gauche ou la droite ; c'est le
   modèle de fonctions), à défaut selon son marquage (impair en haut, pair en bas : `1`, `13`, `A1` en haut ; `2`,
   `14`, `A2` en bas, comme le repérage des bornes de la CEI 60445) ; les points d'un même côté se répartissent
   également sur la largeur, à 5 mm du bord ; la rotation de l'appareil placé les fait tourner avec lui.

**Réseau de routage** (Routingpfadnetz) : l'axe de chaque **goulotte** (au milieu de sa largeur et de sa profondeur)
et chaque **chemin de routage** posé à la main (objet d'implantation `chemin`, sans article : segment horizontal ou
vertical de la vue de face, à `z` mm devant la surface de montage au début et `z2` à la fin). Deux goulottes dont les
rectangles se touchent à `tolerance_goulottes` près (5 mm, comme EPLAN) sont reliées ; un chemin est relié à une
goulotte qu'il atteint (bord compris) ou à un autre chemin qu'il touche, à la même tolérance. Un point de
raccordement se raccorde orthogonalement (d'abord le long de la face, puis en profondeur) au point le plus proche
de la goulotte ou du chemin le plus proche, à `distance_max` au plus du bord de la goulotte (150 mm par défaut).

**Routage** : plus court chemin (Dijkstra) dans le graphe du réseau ; longueur = raccordements + parcours dans le
réseau + **réserve de raccordement** à chaque bout (`routage.reserve` du standard, 100 mm, remplacée par la
`reserve_raccordement` de l'article ou la `reserve` d'un point, comme la *Zusatzlänge* d'EPLAN) + la longueur
supplémentaire (`longueur_supplementaire`, une fois, comme le *globaler Längenzuschlag*), arrondie au mm (eplan.help,
*Längenermittlung*). Sont routées les connexions dont les deux bouts appartiennent au lieu de montage ; les ponts ne
le sont pas, ni les conducteurs d'un câble : le câble se route en entier.

**Câbles** (finitions, comme le routage des câbles d'EPLAN Pro Panel) : un câble (`-W1`, `tableau.db.depot_cables`)
dont toutes les connexions coupées ont leurs deux bouts dans le lieu de montage est routé comme **un faisceau**, d'un
bout à l'autre : chaque bout est le barycentre des points de raccordement de ses conducteurs de ce côté (source,
cible), avec la plus grande de leurs réserves ; longueur = raccordements + parcours + réserves + longueur
supplémentaire, arrondie au mm, comme un fil. Son **diamètre** (attribut `diametre_exterieur` ou `diametre` de son
article, sinon estimé : 1,2 × √(Σ dᵢ²) + 2 mm de gaine, dᵢ le diamètre de chaque conducteur selon sa section) compte
dans le remplissage des goulottes où il passe. Ses conducteurs ne sont pas routés à part. La longueur routée,
arrondie au décimètre supérieur, est **proposée** pour la propriété `longueur` du câble (m) : écrite au routage si le
câble n'en a pas ou si elle venait déjà du routage (`longueur_routee`), jamais par-dessus une longueur saisie à la
main ; l'écart est alors signalé (`implantation.longueur_cable`).

**Câbles vers le terrain** (un bout hors du lieu de montage) : routés comme un faisceau du côté de l'armoire jusqu'à
leur **entrée dans l'armoire** (`entree_armoire` du câble : un objet d'implantation `entree_cable`, presse-étoupe ou
plaque d'entrée, ou une découpe, d'une vue de face ou d'une **vue de côté** du lieu — sur la paroi), sans réserve à
l'entrée ; la longueur proposée est la longueur intérieure routée (au décimètre supérieur) plus la **longueur
extérieure** saisie sur le câble (`longueur_exterieure`, m). Sans entrée dans le lieu, un câble vers le terrain n'est
pas routé ici.

**Câble par plusieurs lieux de montage** (d'une armoire à une autre, ou à travers un coffret de passage) : il porte
une entrée par lieu où il a un bout et deux par lieu qu'il traverse (`entree_armoire` : `EC1;EC5;EC6`). Chaque lieu
route sa partie : du bout à son entrée, ou d'une entrée à l'autre pour un lieu traversé. La longueur proposée est la
**somme des parties intérieures** routées (au décimètre supérieur) plus la longueur extérieure saisie (tous les
tronçons hors des armoires) : comme EPLAN additionne les tronçons du parcours, la longueur des tronçons sans géométrie
étant saisie. Elle n'est écrite qu'une fois chaque entrée utilisée par une partie routée (`partiel` avant).

**Forme de raccordement** (« Diagonaler Verbindungsverlauf ab Verbindungsquerschnitt » des réglages *Verlegen*
d'EPLAN) : un fil part de son point de raccordement **orthogonalement** (le long de la face, puis en profondeur jusqu'au
porteur) ; à partir de la section `routage.diagonale_section` du standard (mm² ; 0 : jamais, le défaut), il rejoint
son porteur **en diagonale**, en ligne droite : pas de coude au raccordement (une forte section se plie mal), longueur
du raccordement à vol d'oiseau. Un câble suit la plus forte section de ses conducteurs.

**Plages de routage** (« Verlegebereiche » d'EPLAN, objet d'implantation `plage`) : pavé du réseau de routage (de `z`
à `z2`, derrière la plaque par défaut), relié à ce dont l'emprise le touche (chemin qui finit à son bord, passage de
câblage, goulotte) à `tolerance_goulottes` près, mais **jamais à une plage voisine** (comme EPLAN : il faut un chemin
entre les deux). Un fil n'y suit pas de chemin : il va de son point d'entrée à son point de sortie **en diagonale**, au
plus court (défaut), ou **orthogonalement** (le long de x, puis y, puis z) si le standard le demande
(`routage.trace_plage` : « Verlegeart im Verlegebereich »). On ne s'y raccorde pas (un appareil ne doit pas être dans
une plage : `implantation.plage`, le contrôle P026036 d'EPLAN) ; elle se traverse et peut être imposée dans un tracé.

**Remplissage** (Füllgrad) : somme des sections extérieures des fils (diamètre selon la section, `DIAMETRES`, ou le
standard ; section inconnue : `SECTION_SUPPOSEE`) qui passent par une goulotte, rapportée à sa section utile
(`dimensions.section_utile` de l'article, sinon largeur du profil × profondeur) ; un chemin de routage n'est contrôlé
que s'il en donne une (`section_utile`). Limite `remplissage_max` (80 %) et alerte `remplissage_alerte` (70 %), comme
EPLAN.

**Contrôles** (catalogue `tableau.regles`) : `implantation.chemin` (chemin de routage relié à rien, vérifiable en
ligne) ; `implantation.non_routable`, `implantation.remplissage`, `implantation.routage_perime`,
`implantation.longueur_cable` (hors ligne : ils demandent le schéma calculé) ; `implantation.plage` (appareil dans une
plage de routage, en ligne).

**Tracé dessiné** (comme une connexion « frei verlegt » d'EPLAN Pro Panel, dont on place et déplace les points de
contrôle dans l'espace de montage : *Verlegeverbindung einfügen* et *Verbindungen frei verlegen*) : un tracé imposé
peut être une suite de **points de passage** 3D cliqués dans la visionneuse, chacun accroché à un porteur (goulotte,
chemin, passage de câblage, plage) ou libre. Le fil va de son point de raccordement au premier point, de point en point
en ligne droite, puis au second raccordement ; un point accroché doit être sur son porteur (`TOLERANCE_DESSIN`), un
point libre hors des objets pleins (appareil, borne, rail, accessoire), et un segment qui traverse une plaque de
montage doit le faire dans un passage de câblage (compté comme traversé). Longueur = segments dessinés + réserves +
longueur supplémentaire + passages − raccourci des coudes, comme le reste du routage ; porteurs accrochés comptés dans
le remplissage. Sinon : `trace_impossible` (`hors_porteur`, `plaque`, `objet`, `inconnu`).

**Courbes** (comme la courbe d'une connexion « frei verlegt », dont EPLAN règle la courbure à chaque point de contrôle par
[Home] et [End] et la pente de la tangente par [Tab]) : chaque point de passage peut porter une `tension` (0 : coin vif,
1 : courbe lisse, 2 au plus) et un `angle` de tangente (±90°) ; le tracé devient alors une courbe de Bézier par ses
points (`tableau.courbe_trace`) : longueur = longueur réelle de la courbe, plaque traversée contrôlée le long de la
courbe, **rayon de courbure** de la courbe contrôlé (`implantation.rayon_courbure`, point `P2` ou son porteur) au lieu
du coude d'angle vif (pas de raccourci compté : la courbe a déjà sa longueur). **Alignement tangentiel** (« Kurvenverlauf
tangential ausrichten ») : un point peut porter une direction `aligne` (l'arête ou l'axe d'un objet), la tangente de la
courbe y suit cette direction. **Départ tangent** : le fil sort de son raccordement dans la direction du point (haut,
bas, côté, ou face de l'appareil : `sens_raccordement`) et entre de même dans le raccordement d'arrivée, comme EPLAN
aligne une connexion « frei verlegt » sur la direction de ses points de raccordement ; le rayon y est contrôlé aussi.

**Point accroché qui suit son porteur** : un point accroché garde le porteur tel qu'il était au dessin (`ancrage` : ses
deux bouts) ; si le porteur a été **déplacé** sans changer de taille ni d'orientation, le point le suit (même
déplacement) ; allongé, le point reste où il est ; raccourci au-delà du point, tourné ou supprimé : tracé impossible.

**Routage périmé** : l'empreinte du routage porte ses entrées (réseau, points, fils, tracés) et ses réglages ; un
réglage du standard qui change rend le routage périmé, sauf ceux que le routage a surchargés (`surcharges`).

Sources : eplan.help, *Prinzip des Routens* (routinggui_k_prinzip), réglages *Verlegen* (connectionsettingsgui_r_
einstellungenverlegung : tolérance entre goulottes, limite et alerte de remplissage), *Längenermittlung von
Verlegeverbindungen* (cablinggui_k_laengenermittlung), *Zusatzlänge* (Glossary_o_zusatzlaenge), *Verlegebereiche
einfügen* (routinggui_h_verlegebereicheinfuegen).
"""

from __future__ import annotations

import hashlib
import heapq
import json
import math
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau import courbe_trace
from tableau.constats import Constat, Nombre, avertissement, info, msg
from tableau.db.depot import ErreurDepot
from tableau.db.depot_3d import Element, Modele3D, construire
from tableau.db.depot_cables import entrees_du_cable
from tableau.db.depot_implantation import article_de, est_placable, fonctions_placables, pages_implantation, vue
from tableau.db.projets import PointConnexion, Projet, dans_structure
from tableau.db.schemas import Page, RoutageLieu
from tableau.schemas.geometrie import DIRECTIONS

DIAMETRES = {0.25: 1.9, 0.34: 2.1, 0.5: 2.4, 0.75: 2.7, 1.0: 2.9, 1.5: 3.3, 2.5: 4.0, 4.0: 4.6, 6.0: 5.3, 10.0: 6.8,
             16.0: 8.0, 25.0: 9.8, 35.0: 11.0, 50.0: 13.0, 70.0: 15.0, 95.0: 17.5, 120.0: 19.5}
"""Section (mm²) → diamètre extérieur typique d'un fil souple (H05V-K, H07V-K), mm."""
SECTION_SUPPOSEE = 1.5
"""Section d'un fil dont le schéma ne donne pas la section (remplissage)."""
RETRAIT = 5.0
"""Distance (mm) d'un point de raccordement posé par défaut au bord haut ou bas de l'appareil."""
COULEURS_FIL = {"BK": "#1d1d1f", "BN": "#7b4a26", "RD": "#d0302a", "OG": "#ee8a1c", "YE": "#f0cf1f", "GN": "#2e9c3e",
                "BU": "#2f6fd0", "VT": "#8a4fc4", "GY": "#8d9399", "WH": "#f2f2f2", "PK": "#ef8fbb", "GD": "#c9a227",
                "TQ": "#26b3ad", "SR": "#c3c7cb", "GNYE": "#8cc63f", "DBU": "#1f3f8f", "LBU": "#78b8ec"}
"""Couleur d'un fil (code CEI 60757) → couleur d'affichage (sRGB) ; inconnue : `COULEUR_FIL_DEFAUT`."""
COULEUR_FIL_DEFAUT = "#5a5f66"
COULEUR_CABLE = "#3d4247"
"""Couleur d'affichage d'un câble routé (faisceau, vue 3D)."""
STATUTS = ("route", "non_place", "trop_loin", "sans_chemin", "trace_impossible")
"""Statut d'un fil : routé ; un bout sur un appareil non placé ; un point trop loin du réseau ; pas de chemin ; tracé
imposé impossible (un porteur imposé inconnu ou hors d'atteinte, un tracé figé dont un bout a bougé)."""
GABARITS_NON_ROUTABLE = {"non_place": "implantation.non_routable.non_place", "trop_loin": "implantation.non_routable.trop_loin",
                         "sans_chemin": "implantation.non_routable.sans_chemin"}
GABARITS_NON_ROUTABLE_CABLE = {"non_place": "implantation.non_routable.cable_non_place",
                               "trop_loin": "implantation.non_routable.cable_trop_loin",
                               "sans_chemin": "implantation.non_routable.cable_sans_chemin"}
REGLAGES = ("reserve", "longueur_supplementaire", "distance_max", "tolerance_goulottes", "remplissage_max",
            "remplissage_alerte", "longueur_passage", "rayon_facteur", "diagonale_section")
TRACES_PLAGE = ("diagonal", "orthogonal")
"""Pose d'un fil dans une plage de routage, de son entrée à sa sortie (« Verlegeart im Verlegebereich » d'EPLAN)."""
LONGUEUR_PASSAGE = 2.0
"""Longueur ajoutée à un fil par passage de câblage traversé quand les réglages mémorisés n'en donnent pas (routage
d'avant les passages)."""
TOLERANCE_FIGE = 0.5
"""Écart admis (mm) entre un bout d'un tracé figé et le point de raccordement actuel."""
TOLERANCE_DESSIN = 1.0
"""Écart admis (mm) entre un point d'un tracé dessiné et le porteur auquel il est accroché."""
GABARITS_DESSIN = {"hors_porteur": "implantation.trace_impose.hors_porteur", "plaque": "implantation.trace_impose.plaque",
                   "objet": "implantation.trace_impose.objet"}
"""Tracé dessiné impossible : raison → texte du contrôle `implantation.trace_impose`."""
POINTS_DESSIN_MAX = 200
"""Nombre de points de passage d'un tracé dessiné au plus."""
OBJETS_PLEINS = ("appareil", "borne", "appareil_porte", "accessoire", "rail", "barre", "support_barres")
"""Pavés où un point libre d'un tracé dessiné ne peut pas être (un fil passe autour, pas au travers)."""
_V = tuple[float, float, float]


# --- réglages, fils ---------------------------------------------------------------------------------------


def reglages(projet: Projet, **surcharges: Any) -> dict[str, Any]:
    """Réglages du routage : ceux du standard (`routage`), remplacés par les surcharges données (non vides)."""
    from tableau.db.depot_projets import moteur_projet

    r = moteur_projet(projet).standard.routage
    d: dict[str, Any] = {k: float(getattr(r, k)) for k in REGLAGES}
    prises: list[str] = []
    for k, v in surcharges.items():
        if v is None or v == "":
            continue
        prises.append(k)
        if k in ("courbure_longueur", "trace_plage"):
            continue
        if k not in REGLAGES:
            raise ErreurDepot(msg("refus.routage.reglages", k=k, liste=', '.join(REGLAGES)))
        try:
            v = float(str(v).replace(",", "."))
        except ValueError:
            raise ErreurDepot(msg("refus.routage.reglages.3", k=k)) from None
        if v < 0 or (k == "distance_max" and v == 0):
            raise ErreurDepot(msg("refus.routage.reglages.2", k=k))
        d[k] = v
    d["courbure_longueur"] = bool(surcharges.get("courbure_longueur")) if surcharges.get("courbure_longueur") not in (None, "") \
        else bool(r.courbure_longueur)
    trace = surcharges.get("trace_plage") or r.trace_plage
    if trace not in TRACES_PLAGE:
        raise ErreurDepot(msg("refus.routage.reglages.trace_plage", valeur=trace, liste=", ".join(TRACES_PLAGE)))
    d["trace_plage"] = trace
    d["surcharges"] = sorted(prises)
    d["diametres"] = {str(float(s)): float(x) for s, x in r.diametres.items()}
    d["embouts"] = {str(float(s)): e for s, e in r.embouts.items()}
    return d


def reglages_memorises(projet: Projet, parametres: dict[str, Any]) -> dict[str, Any]:
    """Réglages d'un routage mémorisé tels qu'ils seraient aujourd'hui : ceux du standard, avec les surcharges du
    routage (`surcharges`) ; un réglage du standard qui a changé rend ainsi le routage périmé. Un routage d'avant les
    surcharges mémorisées garde ses réglages (il n'est pas périmé pour autant)."""
    if "surcharges" not in (parametres or {}):
        return parametres
    try:
        return reglages(projet, **{k: parametres.get(k) for k in parametres["surcharges"]})
    except ErreurDepot:
        return parametres


def diagonal(section: float | None, reglage: dict[str, Any]) -> bool:
    """Le fil de cette section rejoint-il son porteur en diagonale (« Diagonaler Verbindungsverlauf ab
    Verbindungsquerschnitt » d'EPLAN) ? À partir de `diagonale_section` (mm² ; 0 ou absent : jamais)."""
    seuil = float(reglage.get("diagonale_section") or 0)
    return seuil > 0 and section is not None and float(section) >= seuil - 1e-9


def diametre(section: float | None, reglage: dict[str, Any] | None = None) -> float:
    """Diamètre extérieur (mm) d'un fil de cette section : le standard, sinon la table du noyau (la section
    au-dessus), sinon une estimation (1,6 √s + 1,2)."""
    s = float(section) if section else SECTION_SUPPOSEE
    propres = {float(k): v for k, v in ((reglage or {}).get("diametres") or {}).items()}
    if s in propres:
        return propres[s]
    table = {**DIAMETRES, **propres}
    plus = [k for k in table if k >= s - 1e-9]
    return table[min(plus)] if plus else round(1.6 * math.sqrt(s) + 1.2, 1)


def embout(section: float | None, reglage: dict[str, Any]) -> str | None:
    """Embout de câblage (Aderendhülse) que le standard donne pour cette section, s'il en donne un."""
    if not section:
        return None
    return (reglage.get("embouts") or {}).get(str(float(section)))


def couleur_fil(code: str | None) -> str:
    return COULEURS_FIL.get((code or "").upper(), COULEUR_FIL_DEFAUT)


# --- géométrie ----------------------------------------------------------------------------------------------


def _moins(a: _V, b: _V) -> _V:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _scal(a: _V, b: _V) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _sur(p0: _V, p1: _V, t: float) -> _V:
    return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, p0[2] + (p1[2] - p0[2]) * t)


def _dist(a: _V, b: _V) -> float:
    return math.dist(a, b)


def _projete(p: _V, p0: _V, p1: _V) -> float:
    d = _moins(p1, p0)
    n = _scal(d, d)
    return 0.0 if n < 1e-12 else min(1.0, max(0.0, _scal(_moins(p, p0), d) / n))


def _plus_proches(p0: _V, p1: _V, q0: _V, q1: _V) -> tuple[float, float, float]:
    """Paramètres (s, t) des points les plus proches de deux segments, et leur distance (Ericson, 5.1.9)."""
    d1, d2, r = _moins(p1, p0), _moins(q1, q0), _moins(p0, q0)
    a, e, f = _scal(d1, d1), _scal(d2, d2), _scal(d2, r)
    if a < 1e-12 and e < 1e-12:
        s = t = 0.0
    elif a < 1e-12:
        s, t = 0.0, min(1.0, max(0.0, f / e))
    else:
        c = _scal(d1, r)
        if e < 1e-12:
            t, s = 0.0, min(1.0, max(0.0, -c / a))
        else:
            b = _scal(d1, d2)
            den = a * e - b * b
            s = min(1.0, max(0.0, (b * f - c * e) / den)) if den > 1e-12 else 0.0
            t = (b * s + f) / e
            if t < 0:
                t, s = 0.0, min(1.0, max(0.0, -c / a))
            elif t > 1:
                t, s = 1.0, min(1.0, max(0.0, (b - c) / a))
    return s, t, _dist(_sur(p0, p1, s), _sur(q0, q1, t))


@dataclass
class Porteur:
    """Segment du réseau de routage : axe d'une goulotte ou chemin de routage."""

    id: str
    designation: str
    type: str
    p0: _V
    p1: _V
    demi_profil: float = 0.0
    """Demi-largeur vue de face (goulotte)."""
    demi_profondeur: float = 0.0
    section_utile: float | None = None
    element: Element | None = None
    page: Page | None = None
    objet: Any = None
    supplement: float | None = None
    """Passage de câblage : longueur ajoutée à chaque fil qui le traverse (None : celle des réglages)."""
    boite: tuple[float, float, float, float] | None = None
    """Passage de câblage : son ouverture vue de face (x0, y0, x1, y1, mm) ; plage de routage : son rectangle vu de face
    (`p0`, `p1` : ses coins opposés, profondeurs comprises)."""

    @property
    def longueur(self) -> float:
        return _dist(self.p0, self.p1)

    def ecart(self, p: _V, q: _V) -> float:
        """Distance orthogonale d'un point `p` au bord du porteur, depuis son point d'axe `q` le plus proche."""
        d = [abs(p[i] - q[i]) for i in range(3)]
        axe = [abs(self.p1[i] - self.p0[i]) for i in range(3)]
        long_ = max(range(3), key=lambda i: axe[i]) if self.longueur > 1e-9 else None
        # composante le long de l'axe (bout dépassé), largeur du profil (face), profondeur
        total = 0.0
        for i in range(3):
            if i == long_:
                total += d[i]
            elif i == 2:
                total += max(0.0, d[i] - self.demi_profondeur)
            else:
                total += max(0.0, d[i] - self.demi_profil)
        return total


def _goulotte(e: Element) -> Porteur:
    zc = e.z + e.profondeur / 2
    if e.largeur >= e.hauteur:
        yc = e.y + e.hauteur / 2
        p0, p1, profil = (e.x, yc, zc), (e.x1, yc, zc), e.hauteur
    else:
        xc = e.x + e.largeur / 2
        p0, p1, profil = (xc, e.y1, zc), (xc, e.y, zc), e.largeur
    art = getattr(e.objet, "article", None)
    utile = (art.dimensions or {}).get("section_utile") if art is not None else None
    return Porteur(e.id, e.nom, "goulotte", p0, p1, profil / 2, e.profondeur / 2,
                   float(utile) if utile else round(profil * e.profondeur, 1), e, e.page, e.objet)


def porteurs(m: Modele3D) -> list[Porteur]:
    """Réseau de routage du modèle : goulottes (axe), chemins de routage, puis passages de câblage (segment en
    profondeur au centre de l'ouverture, du côté avant au côté arrière)."""
    sortie = [_goulotte(e) for e in m.elements if e.type == "goulotte"]
    for c in m.chemins:
        sortie.append(Porteur(c.id, c.nom, "chemin", c.p0, c.p1, section_utile=c.section_utile, page=c.page, objet=c.objet))
    for x in getattr(m, "passages", []):
        sortie.append(Porteur(x.id, x.nom, "passage", (x.x, x.y, x.z), (x.x, x.y, x.z2), max(x.largeur, x.hauteur) / 2,
                              0.0, x.capacite, page=x.page, objet=x.objet, supplement=x.longueur_supplementaire,
                              boite=(x.x - x.largeur / 2, x.y - x.hauteur / 2, x.x + x.largeur / 2, x.y + x.hauteur / 2)))
    for x in getattr(m, "plages", []):  # plage de routage : un pavé, coins opposés p0 et p1
        sortie.append(Porteur(x.id, x.nom, "plage", (x.x0, x.y0, x.z0), (x.x1, x.y1, x.z1), page=x.page, objet=x.objet,
                              boite=(x.x0, x.y0, x.x1, x.y1)))
    return sortie


def _dans_plage(q: _V, p: Porteur) -> _V:
    """Point du pavé d'une plage de routage le plus proche de `q`."""
    return tuple(min(max(q[i], min(p.p0[i], p.p1[i])), max(p.p0[i], p.p1[i])) for i in range(3))  # type: ignore[return-value]


def _vers_plage(x: Porteur, pl: Porteur) -> tuple[float, float]:
    """Point de l'axe du porteur `x` le plus proche de la plage `pl` (paramètre, distance au pavé) ; à distance égale
    (axe qui entre dans la plage), le plus proche du centre de la plage. La distance d'un point d'un segment à un pavé
    est convexe le long du segment : recherche ternaire."""
    centre = _sur(pl.p0, pl.p1, 0.5)

    def cout(t: float) -> float:
        q = _sur(x.p0, x.p1, t)
        return _dist(q, _dans_plage(q, pl)) + 1e-6 * _dist(q, centre)

    a, b = 0.0, 1.0
    if x.longueur > 1e-9:
        for _ in range(80):
            m1, m2 = a + (b - a) / 3, b - (b - a) / 3
            if cout(m1) <= cout(m2):
                b = m2
            else:
                a = m1
    t = round((a + b) / 2, 6)
    q = _sur(x.p0, x.p1, t)
    return t, _dist(q, _dans_plage(q, pl))


def longueur_plage(a: _V, b: _V, trace: str) -> float:
    """Longueur d'un fil dans une plage de routage, de son entrée `a` à sa sortie `b` : à vol d'oiseau (diagonal), ou
    le long des axes (orthogonal)."""
    return sum(abs(a[i] - b[i]) for i in range(3)) if trace == "orthogonal" else _dist(a, b)


def _equerre(a: _V, b: _V) -> list[_V]:
    """Coins d'un tracé orthogonal dans une plage de routage, de `a` à `b` : le long de x, puis y, puis z."""
    return [(b[0], a[1], a[2]), (b[0], b[1], a[2])]


def _emprise(p: Porteur) -> tuple[float, float, float, float, float, float]:
    """Emprise d'un porteur (x0, y0, x1, y1 vue de face ; z0, z1), mm."""
    if p.element is not None:
        e = p.element
        return e.x, e.y, e.x1, e.y1, e.z, e.z1
    if p.boite is not None:
        return (*p.boite, min(p.p0[2], p.p1[2]), max(p.p0[2], p.p1[2]))
    demi = 3.0  # chemin de routage : son trait
    return (min(p.p0[0], p.p1[0]) - demi, min(p.p0[1], p.p1[1]) - demi, max(p.p0[0], p.p1[0]) + demi,
            max(p.p0[1], p.p1[1]) + demi, min(p.p0[2], p.p1[2]), max(p.p0[2], p.p1[2]))


def _relies(a: Porteur, b: Porteur, tolerance: float) -> tuple[float, float, float] | None:
    """Jonction de deux porteurs : (s, t, distance des points les plus proches), ou None. Un passage de câblage est
    relié à ce dont l'emprise touche son ouverture (vue de face et en profondeur, à la tolérance près). Une plage de
    routage aussi, mais jamais à une autre plage (comme EPLAN : deux plages voisines ne se relient pas) ; son
    paramètre est 0, celui de l'autre porteur est son point le plus proche de la plage."""
    if a.type == "plage" or b.type == "plage":
        if a.type == b.type:
            return None
        ea, eb = _emprise(a), _emprise(b)
        ecarts = (max(ea[0], eb[0]) - min(ea[2], eb[2]), max(ea[1], eb[1]) - min(ea[3], eb[3]),
                  max(ea[4], eb[4]) - min(ea[5], eb[5]))
        if not all(g <= tolerance + 1e-6 for g in ecarts):
            return None
        if a.type == "plage":
            t, d = _vers_plage(b, a)
            return 0.0, t, d
        s, d = _vers_plage(a, b)
        return s, 0.0, d
    s, t, d = _plus_proches(a.p0, a.p1, b.p0, b.p1)
    if a.type == "passage" or b.type == "passage":
        ea, eb = _emprise(a), _emprise(b)
        ecarts = (max(ea[0], eb[0]) - min(ea[2], eb[2]), max(ea[1], eb[1]) - min(ea[3], eb[3]),
                  max(ea[4], eb[4]) - min(ea[5], eb[5]))
        return (s, t, d) if all(g <= tolerance + 1e-6 for g in ecarts) else None
    if a.element is not None and b.element is not None:  # deux goulottes : leurs pavés se touchent à la tolérance près
        ea, eb = a.element, b.element
        ecarts = (max(ea.x, eb.x) - min(ea.x1, eb.x1), max(ea.y, eb.y) - min(ea.y1, eb.y1),
                  max(ea.z, eb.z) - min(ea.z1, eb.z1))
        return (s, t, d) if all(g <= tolerance + 1e-6 for g in ecarts) else None
    seuil = tolerance + max(a.demi_profil, a.demi_profondeur) + max(b.demi_profil, b.demi_profondeur)
    return (s, t, d) if d <= seuil + 1e-6 else None


def jonctions(ps: list[Porteur], tolerance: float) -> list[tuple[int, int, float, float, float]]:
    j = []
    for i, a in enumerate(ps):
        for k in range(i + 1, len(ps)):
            if (r := _relies(a, ps[k], tolerance)) is not None:
                j.append((i, k, *r))
    return j


TYPES_HORS_PLAGE = ("appareil", "borne", "appareil_porte", "accessoire", "rail", "barre", "support_barres")
"""Objets qui ne doivent pas être dans une plage de routage ni y dépasser : le routage les ignore (contrôle P026036
d'EPLAN). Une goulotte qui touche la plage s'y relie : elle n'est pas contrôlée."""
GABARITS_RESEAU = {"chemin": "implantation.chemin", "passage": "implantation.chemin.passage", "plage": "implantation.chemin.plage"}


def controler_reseau(m: Modele3D) -> list[tuple[Constat, list[str]]]:
    """Chemin de routage, passage de câblage ou plage de routage relié à rien ; objet dans une plage de routage
    (vérifiable en ligne)."""
    plages = getattr(m, "plages", [])
    if not m.chemins and not m.passages and not plages:
        return []
    from tableau.db.depot_3d import _nom_page

    ps = porteurs(m)
    tolerance = reglages(m.page.projet)["tolerance_goulottes"]
    relies = {x for i, k, *_ in jonctions(ps, tolerance) for x in (i, k)}
    sortie = [(avertissement("implantation.chemin", msg(GABARITS_RESEAU[p.type], designation=p.designation), _nom_page(p.page)), [p.id])
              for i, p in enumerate(ps) if p.type in GABARITS_RESEAU and i not in relies and len(ps) > 1]
    for pl in plages:
        for e in m.elements:
            if e.type not in TYPES_HORS_PLAGE:
                continue
            ecarts = (min(e.x1, pl.x1) - max(e.x, pl.x0), min(e.y1, pl.y1) - max(e.y, pl.y0), min(e.z1, pl.z1) - max(e.z, pl.z0))
            if all(g > 0.5 for g in ecarts):
                sortie.append((avertissement("implantation.plage", msg("implantation.plage", nom=e.nom, designation=pl.nom),
                                             _nom_page(pl.page)), [e.id, pl.id]))
    return sortie


# --- points de raccordement --------------------------------------------------------------------------------


_COTES = {"haut": "haut", "bas": "bas", "gauche": "gauche", "droite": "droite"}


def _cote_schema(session: Session, sc, pt: PointConnexion) -> str | None:
    """Côté d'où part la liaison du point sur le schéma (direction de son port), s'il est dessiné."""
    from tableau.db.schemas import PlacementSymbole, PointAppareil
    from tableau.schemas.geometrie import direction

    for ref in (sc.ports_du_point.get(pt.id, []) if sc is not None else []):
        if ref[0] == "port":
            p = session.get(PlacementSymbole, ref[1])
            port = next((x for x in p.symbole.ports if x.nom == ref[2]), None) if p is not None else None
            if port is not None:
                return direction(port.direction, p.rotation, p.miroir)
        elif ref[0] == "appareil" and (pa := session.get(PointAppareil, ref[1])) is not None:
            return pa.cote
    return None


def _cote_marquage(marquage: str | None) -> str:
    chiffres = "".join(ch for ch in (marquage or "") if ch.isdigit())
    return "bas" if chiffres and int(chiffres[-1]) % 2 == 0 else "haut"


@dataclass
class Raccordement:
    position: _V
    reserve: float
    exact: bool = False
    cote: str | None = None
    """Côté d'où part le fil (haut, bas, gauche, droite, après rotation) ; None : position exacte de l'article."""
    normale: _V | None = None
    """Direction de la face de l'appareil où est le point (vers l'avant ; vers l'arrière pour un appareil de porte) :
    la sortie d'un point posé à sa position exacte."""


@dataclass
class _Pose:
    """Points de connexion posés sur un pavé : position et réserve, par point."""

    points: dict[Any, Raccordement] = field(default_factory=dict)


def _tourner(u: float, v: float, w: float, h: float, rotation: int) -> tuple[float, float]:
    """Point (u, v) du repère de l'article sans rotation (w × h) → décalage depuis le centre, tourné (sens
    trigonométrique, vu de face)."""
    du, dv = u - w / 2, v - h / 2
    return {0: (du, dv), 90: (-dv, du), 180: (-du, -dv), 270: (dv, -du)}[rotation % 360]


def _poser(session: Session, sc, e: Element, points: list[PointConnexion], reglage: dict[str, Any]) -> _Pose:
    q = e.objet
    rotation = int(getattr(q, "rotation", 0) or 0)
    art = article_de(q.fonction, q.rang_article or 0) if q is not None and hasattr(q, "fonction") else None
    dims = (art.dimensions or {}) if art is not None else {}
    exacts = dims.get("raccordements") or {}
    reserve_article = dims.get("reserve_raccordement")
    w, h = (e.hauteur, e.largeur) if rotation in (90, 270) else (e.largeur, e.hauteur)
    cx, cy = e.x + e.largeur / 2, e.y + e.hauteur / 2
    face = e.z if e.porte else e.z1  # appareil de porte : raccordé par l'arrière
    sens = 1 if e.porte else -1
    pose = _Pose()

    def reserve(x: dict | None) -> float:
        if x and x.get("reserve") is not None:
            return float(x["reserve"])
        return float(reserve_article) if reserve_article is not None else reglage["reserve"]

    cotes: dict[str, list[PointConnexion]] = {}
    for pt in sorted(points, key=lambda p: (p.fonction.ordre, p.ordre, p.marquage or "")):
        x = exacts.get(pt.marquage or "")
        if x is not None:
            du, dv = _tourner(float(x.get("x", 0)), float(x.get("y", 0)), w, h, rotation)
            pose.points[pt.id] = Raccordement((round(cx + du, 2), round(cy + dv, 2), round(face + sens * float(x.get("z", 0)), 2)),
                                              reserve(x), True, normale=(0.0, 0.0, float(-sens)))
        else:
            cotes.setdefault(_cote_schema(session, sc, pt) or _cote_marquage(pt.marquage), []).append(pt)
    for cote, liste in cotes.items():
        n = len(liste)
        for i, pt in enumerate(liste):
            k = (i + 1) / (n + 1)
            if cote in ("haut", "bas"):
                r = min(RETRAIT, h / 4)
                u, v = w * k, (h - r if cote == "haut" else r)
            else:
                r = min(RETRAIT, w / 4)
                u, v = (r if cote == "gauche" else w - r), h * (1 - k)
            du, dv = _tourner(u, v, w, h, rotation)
            tourne = DIRECTIONS[(DIRECTIONS.index(cote) - rotation // 90) % 4]  # sens trigonométrique
            pose.points[pt.id] = Raccordement((round(cx + du, 2), round(cy + dv, 2), round(face, 2)), reserve(None), cote=tourne,
                                              normale=(0.0, 0.0, float(-sens)))
    return pose


# --- entrées du calcul -----------------------------------------------------------------------------------


@dataclass
class Fil:
    cle: str
    de: str
    vers: str
    numero: str | None
    potentiel: str | None
    couleur: str | None
    section: float | None
    a: Raccordement | None
    b: Raccordement | None
    appareil_de: str = ""
    appareil_vers: str = ""


@dataclass
class CableARouter:
    """Câble du lieu de montage routé en faisceau : un bout par côté (source, cible) du câble."""

    cle: str
    repere: str
    appareil_id: str
    article: str | None
    diametre: float
    diametre_estime: bool
    conducteurs: int
    source: list[str]
    cible: list[str]
    a: Raccordement | None
    b: Raccordement | None
    bout: str | None = None
    """Appareil d'un bout non placé (statut `non_place`)."""
    entree: str | None = None
    """Câble vers le terrain : désignation de son entrée dans l'armoire (le bout `b` y est posé) ; câble qui traverse le
    lieu : ses deux entrées `E1;E2` (les bouts `a` et `b` y sont posés)."""
    exterieure: float | None = None
    """Câble vers le terrain : longueur extérieure saisie (m), ajoutée à la longueur routée proposée."""
    rayon: float | None = None
    """Rayon de courbure minimal donné par l'article du câble (`rayon_courbure`, mm)."""
    section: float | None = None
    """Plus forte section de ses conducteurs (mm²) : forme de raccordement diagonale à partir d'une section."""


@dataclass
class Entrees:
    modele: Modele3D
    porteurs: list[Porteur]
    fils: list[Fil]
    reglage: dict[str, Any]
    cables: list[CableARouter] = field(default_factory=list)
    traces: dict[str, dict[str, Any]] = field(default_factory=dict)
    """Tracés imposés du lieu (`TraceRoutage`) : clé du fil (`de|vers`) ou du câble (`cable:-W1`) → passages, figé."""

    def empreinte(self) -> str:
        def r(x: Raccordement | None):
            return None if x is None else [*x.position, x.reserve]

        d = {"reglage": self.reglage,
             "porteurs": [[p.id, p.designation, *p.p0, *p.p1, p.demi_profil, p.demi_profondeur, p.section_utile] for p in self.porteurs],
             "fils": [[f.cle, f.numero, f.couleur, f.section, r(f.a), r(f.b)] for f in self.fils]}
        if self.cables:  # (sans câble : l'empreinte d'avant les câbles, un routage mémorisé reste à jour)
            d["cables"] = [[c.cle, c.diametre, c.conducteurs, r(c.a), r(c.b), *([c.entree, c.exterieure] if c.entree else []),
                            *([c.rayon] if c.rayon else []),
                            *([c.section] if c.section and self.reglage.get("diagonale_section") else [])]
                           for c in self.cables]
        if self.traces:  # (sans tracé imposé : l'empreinte d'avant, un routage mémorisé reste à jour)
            d["traces"] = self.traces
            if any(t.get("points") and not t.get("fige") for t in self.traces.values()):
                d["courbe_trace"] = 2  # tracés dessinés : départ tangent au raccordement (calcul changé, routage à refaire)
        return hashlib.sha256(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()


def _grandeur(article, *cles: str) -> float | None:
    for k in cles:
        g = (article.attributs or {}).get(k) if article is not None else None
        if g:
            v = g.get("valeur") if g.get("valeur") is not None else g.get("min")
            try:
                return float(v) if v is not None else None
            except (TypeError, ValueError):
                return None
    return None


def diametre_cable(article, sections: list[float | None], reglage: dict[str, Any]) -> tuple[float, bool]:
    """Diamètre extérieur d'un câble (mm) : celui de son article (`diametre_exterieur`, `diametre`), sinon estimé
    depuis ses conducteurs (1,2 × √(Σ dᵢ²) + 2 mm de gaine) ; et s'il est estimé."""
    d = _grandeur(article, "diametre_exterieur", "diametre")
    if d and d > 0:
        return d, False
    somme = sum(diametre(s, reglage) ** 2 for s in sections) if sections else diametre(None, reglage) ** 2
    return round(1.2 * math.sqrt(somme) + 2, 1), True


def _bout_cable(raccordements: list[Raccordement]) -> Raccordement:
    """Bout d'un câble : barycentre des points de raccordement de ses conducteurs d'un côté, la plus grande réserve,
    le côté de sortie le plus fréquent."""
    n = len(raccordements)
    pos = tuple(round(sum(r.position[i] for r in raccordements) / n, 2) for i in range(3))
    cotes = [r.cote for r in raccordements if r.cote]
    cote = max(dict.fromkeys(cotes), key=cotes.count) if cotes else None
    normale = next((r.normale for r in raccordements if r.normale), None)
    return Raccordement(pos, max(r.reserve for r in raccordements), cote=cote, normale=normale)  # type: ignore[arg-type]


def _dans_le_lieu(page: Page):
    filtre = {"+": page.lieu.code} if page.lieu is not None else None

    def garde(ap) -> bool:
        return dans_structure(ap, filtre) if filtre is not None else ap.lieu_id is None
    return garde


def _element_de(par_cle: dict[str, Element], pt: PointConnexion) -> Element | None:
    """Pavé qui porte le point : sa fonction placée (l'appareil, une borne) ; une fonction qui ne se place pas (contact
    d'un relais) est sur le pavé de la première fonction placée de son appareil. Une fonction placable non placée :
    None (non placé)."""
    f = pt.fonction
    if est_placable(f):
        return par_cle.get(f"{f.id}:0")
    return _premier(par_cle, f.appareil)


def _premier(par_cle: dict[str, Element], ap) -> Element | None:
    return next((par_cle[k] for g in fonctions_placables(ap) if (k := f"{g.id}:0") in par_cle), None)


def entrees(session: Session, page: Page, reglage: dict[str, Any] | None = None, sc=None) -> Entrees:
    """Ce dont part le routage du lieu de montage de la page : réseau, fils et leurs points de raccordement."""
    from tableau.db.depot_schemas import calculer_schema

    m = construire(session, page)
    reglage = reglage or reglages(page.projet)
    sc = sc or calculer_schema(session, page.projet)
    garde = _dans_le_lieu(page)
    par_cle: dict[str, Element] = {}
    for e in m.elements:
        if e.cle and e.cle not in par_cle and e.type in ("appareil", "borne", "appareil_porte"):
            par_cle[e.cle] = e
    poses: dict[str, _Pose] = {}

    def raccordement(pt: PointConnexion) -> Raccordement | None:
        e = _element_de(par_cle, pt)
        if e is None:
            return None
        if e.id not in poses:
            # Points posés sur ce pavé : ceux de la fonction placée, et ceux des fonctions de l'appareil qui ne se placent
            # pas (contacts d'un relais) si c'est sa première fonction placée.
            g0 = e.objet.fonction
            pts = list(g0.points)
            if _premier(par_cle, g0.appareil) is e:
                pts += [p for g in g0.appareil.fonctions if g is not g0 and not est_placable(g) for p in g.points]
            poses[e.id] = _poser(session, sc, e, pts, reglage)
        return poses[e.id].points.get(pt.id)

    cables: list[CableARouter] = []
    from tableau.db.depot_cables import _article_du_cable

    for cc in sorted((getattr(sc, "cables", None) or {}).values(), key=lambda cc: cc.appareil.repere):
        cotes: dict[str, list[PointConnexion]] = {"a": [], "b": []}
        for c in cc.coupees:
            de, vers = cc.bouts(c)
            for k, x in (("a", de), ("b", vers)):
                if (pt := session.get(PointConnexion, x.id)) is not None:
                    cotes[k].append(pt)
        if not cotes["a"] or not cotes["b"]:
            continue  # sans connexion coupée : pas routé
        dedans = {k: all(garde(pt.fonction.appareil) for pt in cotes[k]) for k in "ab"}
        entree = None
        traversee = False
        if not (dedans["a"] and dedans["b"]):
            # Câble vers le terrain : routé du côté de l'armoire jusqu'à son entrée (presse-étoupe), si elle est dans ce
            # lieu ; un câble qui ne fait que traverser le lieu y entre et en sort par deux de ses entrées.
            ici = [e for e in entrees_du_cable(cc.appareil) if e in m.entrees]
            if dedans["a"] or dedans["b"]:
                if not ici:
                    continue
                entree = ici[0]
                if not dedans["a"]:  # le bout intérieur d'abord
                    cotes = {"a": cotes["b"], "b": cotes["a"]}
            elif len(ici) >= 2:
                entree, traversee = f"{ici[0]};{ici[1]}", True
            else:
                continue
        bouts: dict[str, Raccordement | None] = {}
        manquant = None
        for k in "ab":
            if traversee:  # d'une entrée à l'autre, sans réserve
                bouts[k] = Raccordement(m.entrees[entree.split(";")["ab".index(k)]], 0.0)
                continue
            if k == "b" and entree is not None:
                bouts[k] = Raccordement(m.entrees[entree], 0.0)
                continue
            rs = [raccordement(pt) for pt in cotes[k]]
            if any(r is None for r in rs):
                bouts[k] = None
                manquant = manquant or next(pt.fonction.appareil.repere for pt, r in zip(cotes[k], rs, strict=True) if r is None)
            else:
                bouts[k] = _bout_cable(rs)  # type: ignore[arg-type]
        art = _article_du_cable(cc.appareil)
        conducteurs = [f for f in cc.conducteurs if f.type == "conducteur"]
        sections = [f.proprietes.get("section") for f in conducteurs]
        d, estime = diametre_cable(art, sections, reglage)
        from tableau.db.depot_cables import lire_longueur

        source, cible = cc.appareils("source"), cc.appareils("cible")
        if traversee:  # d'une entrée à l'autre
            source, cible = entree.split(";")
            source, cible = [source], [cible]
        elif entree is not None:  # du côté de l'armoire jusqu'à l'entrée
            source, cible = list(dict.fromkeys(pt.fonction.appareil.repere for pt in cotes["a"])), [entree]
        cables.append(CableARouter(cc.appareil.repere, cc.appareil.repere, str(cc.appareil.id), art.cle if art else None, d,
                                   estime, len(conducteurs), source, cible, bouts["a"], bouts["b"], manquant, entree,
                                   lire_longueur(cc.appareil.proprietes.get("longueur_exterieure")) if entree else None,
                                   _grandeur(art, "rayon_courbure"),
                                   max((float(x) for x in sections if x), default=None)))
    fils: list[Fil] = []
    vus: dict[str, int] = {}
    for c in sc.resultat.connexions:
        if c.type != "liaison" or c.cable:
            continue
        pa, pb = session.get(PointConnexion, c.a.id), session.get(PointConnexion, c.b.id)
        if pa is None or pb is None or not (garde(pa.fonction.appareil) and garde(pb.fonction.appareil)):
            continue
        base = f"{c.a.designation}|{c.b.designation}"
        vus[base] = vus.get(base, 0) + 1
        fils.append(Fil(base + (f"#{vus[base]}" if vus[base] > 1 else ""), c.a.designation, c.b.designation, c.numero,
                        c.potentiel.libelle, c.couleur, c.section, raccordement(pa), raccordement(pb), c.a.appareil, c.b.appareil))
    return Entrees(m, porteurs(m), fils, reglage, cables, traces_du_lieu(session, page))


def _traces(session: Session, page: Page) -> list:
    from tableau.db.schemas import TraceRoutage

    q = select(TraceRoutage).where(TraceRoutage.projet_id == page.projet_id)
    q = q.where(TraceRoutage.lieu_id.is_(None) if page.lieu_id is None else TraceRoutage.lieu_id == page.lieu_id)
    return sorted(session.scalars(q), key=lambda t: t.cle)


def traces_du_lieu(session: Session, page: Page) -> dict[str, dict[str, Any]]:
    """Tracés imposés du lieu de montage de la page : clé → `passages`, `fige` (et le tracé figé)."""
    sortie = {}
    for t in _traces(session, page):
        d: dict[str, Any] = {"passages": list(t.passages or [])}
        if t.fige:
            d.update(fige=True, points=t.points or [], porteurs=t.porteurs or [])
        elif t.points:  # tracé dessiné : points de passage et porteur de chacun
            d.update(points=t.points, porteurs=t.porteurs or [None] * len(t.points))
        sortie[t.cle] = d
    return sortie


# --- calcul ------------------------------------------------------------------------------------------------


_SENS = {"haut": (1, 1), "bas": (1, -1), "droite": (0, 1), "gauche": (0, -1)}
"""Côté d'un point de raccordement → (axe, signe) de la direction de sortie du fil, vue de face (y vers le haut)."""


def sens_raccordement(r: Raccordement) -> _V | None:
    """Direction de sortie du fil à un point de raccordement (vecteur unitaire) : vers son côté (haut, bas, gauche,
    droite) pour un point posé par défaut, comme le modèle de points de connexion ; la face de l'appareil pour un point
    posé à sa position exacte ; None pour une entrée de câble (direction inconnue)."""
    if r.cote in _SENS:
        axe, signe = _SENS[r.cote]
        v = [0.0, 0.0, 0.0]
        v[axe] = float(signe)
        return tuple(v)  # type: ignore[return-value]
    return r.normale


def _accrocher(r: Raccordement, ps: list[Porteur], distance_max: float, diagonale: bool = False) -> tuple[int, float, float] | None:
    """Porteur le plus proche du point (rang, paramètre, longueur du raccordement), à `distance_max` de son bord ; de
    préférence un porteur qui n'est pas derrière le côté d'où part le fil (un point du haut va vers le haut ou de
    côté, comme la direction de routage du modèle de points de connexion d'EPLAN). Raccordement orthogonal (longueur
    le long des axes), ou en diagonale (`diagonale` : à vol d'oiseau)."""
    p = r.position
    meilleur = None
    for i, x in enumerate(ps):
        if x.type in ("passage", "plage"):  # un passage de câblage, une plage de routage se traversent : on ne s'y raccorde pas
            continue
        t = _projete(p, x.p0, x.p1)
        q = _sur(x.p0, x.p1, t)
        ecart = x.ecart(p, q)
        longueur = _dist(p, q) if diagonale else sum(abs(p[k] - q[k]) for k in range(3))
        contre = False
        if r.cote in _SENS:
            axe, signe = _SENS[r.cote]
            bord = q[axe] + signe * (x.demi_profil if x.element is not None else 0)
            contre = signe * (bord - p[axe]) < -1e-6
        cle = (contre, ecart, longueur)
        if ecart <= distance_max + 1e-6 and (meilleur is None or cle < meilleur[0]):
            meilleur = (cle, i, t, longueur)
    return None if meilleur is None else meilleur[1:]


def _coude(p: _V, q: _V) -> list[_V]:
    """Raccordement orthogonal d'un point à son porteur : le long de la face (x, y), puis en profondeur."""
    coin = (q[0], q[1], p[2])
    return [p, coin] if _dist(p, coin) > 0.05 and _dist(coin, q) > 0.05 else [p]


def calculer(e: Entrees) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Fils routés (un par connexion) et remplissage des porteurs (câbles compris)."""
    fils, _cables, remplissage = calculer_tout(e)
    return fils, remplissage


def _rayon(d: dict[str, Any], reglage: dict[str, Any], propre: float | None = None) -> float | None:
    """Rayon de courbure minimal d'un fil ou d'un câble (mm) : celui de l'article (`rayon_courbure`), sinon le
    multiple de son diamètre que donne le standard (`routage.rayon_facteur`, 0 : aucun)."""
    if propre:
        return float(propre)
    k = float(reglage.get("rayon_facteur") or 0)
    return round(k * d["diametre"], 1) if k > 0 and d.get("diametre") else None


def _angle(a: _V, b: _V, c: _V) -> float:
    """Angle de changement de direction (radians) au point `b` d'une polyligne a → b → c."""
    u, v = _moins(b, a), _moins(c, b)
    nu, nv = math.sqrt(_scal(u, u)), math.sqrt(_scal(v, v))
    if nu < 1e-9 or nv < 1e-9:
        return 0.0
    return math.acos(max(-1.0, min(1.0, _scal(u, v) / (nu * nv))))


def courbures(points: list[_V], rayon: float | None, ps: list[Porteur] | None = None,
              arrondis: set[int] | frozenset[int] = frozenset()) -> dict[str, Any]:
    """Coudes d'un tracé (polyligne 3D) pour un rayon de courbure minimal `rayon` : leur nombre, le raccourci de
    longueur qu'ils donnent (un coude d'angle θ remplace 2·r·tan(θ/2) de tracé à angle droit par un arc r·θ, comme EPLAN
    réduit la longueur à chaque coude de 90° quand le rayon est pris en compte) et les **passages trop serrés** : un
    segment trop court pour les deux arcs qui le bordent (r·tan(θ/2) de chaque côté), ou un coude dans une goulotte
    dont le profil est plus étroit que le rayon. Le premier et le dernier segment (du point de raccordement au premier
    coude) ne sont pas contrôlés : leur tracé le long de la face est une simplification. `arrondis` : rangs des points
    où le tracé est déjà une courbe (tracé dessiné courbé) : ni coude, ni raccourci, son rayon est contrôlé à part."""
    sortie: dict[str, Any] = {"coudes": 0, "raccourci": 0.0, "serres": []}
    if not rayon or len(points) < 3:
        return sortie
    angles = [0.0] + [0.0 if i in arrondis else _angle(points[i - 1], points[i], points[i + 1])
                      for i in range(1, len(points) - 1)] + [0.0]
    coudes = [i for i, a in enumerate(angles) if a > math.radians(5)]
    sortie["coudes"] = len(coudes)
    tangentes = [rayon * math.tan(min(a, math.radians(170)) / 2) for a in angles]
    sortie["raccourci"] = round(sum(2 * tangentes[i] - rayon * min(angles[i], math.radians(170)) for i in coudes), 1)
    vus: list[str] = []

    def serre(ou: str) -> None:
        if ou not in vus:
            vus.append(ou)

    for j in range(1, len(points) - 2):  # (le premier et le dernier segment partent du point de raccordement : libres)
        besoin = tangentes[j] + tangentes[j + 1]
        if besoin > 0 and _dist(points[j], points[j + 1]) < besoin - 0.5:
            serre(_ou(points[j], points[j + 1], ps))
    for i in coudes:
        p = points[i]
        largeurs = [2 * x.demi_profil for x in ps or [] if x.element is not None and _dans(p, x.element)]
        if largeurs and rayon > max(largeurs) + 0.5:
            serre(next(x.designation for x in ps or [] if x.element is not None and _dans(p, x.element)))
    sortie["serres"] = vus
    return sortie


def _dans(p: _V, e: Element) -> bool:
    return e.x - 0.5 <= p[0] <= e.x1 + 0.5 and e.y - 0.5 <= p[1] <= e.y1 + 0.5 and e.z - 0.5 <= p[2] <= e.z1 + 0.5


def _ou(a: _V, b: _V, ps: list[Porteur] | None) -> str:
    """Désignation du porteur où se trouve un segment (son milieu), sinon `raccordement` (le fil vers l'appareil)."""
    m = _sur(a, b, 0.5)
    for x in ps or []:
        q = _sur(x.p0, x.p1, _projete(m, x.p0, x.p1))
        if _dist(m, q) < 0.5:
            return x.designation
    return "raccordement"


def sur_porteur(p: _V, x: Porteur, tolerance: float = TOLERANCE_DESSIN) -> bool:
    """Le point d'un tracé dessiné est-il sur ce porteur : dans le profil d'une goulotte, sur le trait d'un chemin de
    routage, dans l'ouverture d'un passage de câblage (sur sa profondeur), dans le pavé d'une plage ?"""
    if x.type == "plage":
        return _dist(p, _dans_plage(p, x)) <= tolerance
    if x.type == "passage" and x.boite is not None:
        z0, z1 = min(x.p0[2], x.p1[2]), max(x.p0[2], x.p1[2])
        b = x.boite
        return (b[0] - tolerance <= p[0] <= b[2] + tolerance and b[1] - tolerance <= p[1] <= b[3] + tolerance
                and z0 - tolerance <= p[2] <= z1 + tolerance)
    return x.ecart(p, _sur(x.p0, x.p1, _projete(p, x.p0, x.p1))) <= tolerance


def _dans_strict(p: _V, e: Element, marge: float = 0.5) -> bool:
    return e.x + marge < p[0] < e.x1 - marge and e.y + marge < p[1] < e.y1 - marge and e.z + marge < p[2] < e.z1 - marge


def _traversees(u: _V, v: _V, m: Modele3D, ps: list[Porteur]) -> tuple[list[int], str | None]:
    """Plaques de montage que traverse le segment `u` → `v` d'un tracé dessiné (au milieu de leur épaisseur) : le
    passage de câblage où il la traverse (rangs des porteurs), ou la plaque traversée hors de tout passage."""
    passages_: list[int] = []
    for e in m.elements:
        if e.type != "plaque":
            continue
        zm = (e.z + e.z1) / 2
        if (u[2] - zm) * (v[2] - zm) >= 0:
            continue
        t = (zm - u[2]) / (v[2] - u[2])
        q = _sur(u, v, t)
        if not (e.x <= q[0] <= e.x1 and e.y <= q[1] <= e.y1):
            continue
        k = next((i for i, x in enumerate(ps) if x.type == "passage" and sur_porteur(q, x)), None)
        if k is None:
            return passages_, e.nom
        passages_.append(k)
    return passages_, None


def lire_dessin(points: Any) -> tuple[list[list[float]], list[str | None], list[tuple | None]]:
    """Points de passage d'un tracé dessiné : liste de `[x, y, z]`, `[x, y, z, porteur]`, `[x, y, z, porteur, tension,
    angle, aligne]`, `{"point": [x, y, z], "porteur": "G1", "tension": 1, "angle": 15, "aligne": [0, 1, 0]}` (ou
    `"courbe": {"tension": …, "angle": …, "aligne": …}`) ou `{"x":…, "y":…, "z":…, …}`, ou texte
    `x,y,z@G1~tension,angle^dx,dy,dz;x,y,z` (mm ; porteur facultatif : le point y est accroché ; courbe facultative :
    tension 0 à 2, angle de la tangente ±90°, direction d'alignement tangentiel sur l'arête d'un objet, avec une
    tension de 1 si aucune n'est donnée). Rend les points, le porteur de chacun (None : libre) et sa courbe
    (`(tension, angle)` ou `(tension, angle, aligne)`, None : coin vif)."""
    if isinstance(points, str):
        morceaux = [x.strip() for x in points.split(";") if x.strip()]
        points = []
        for x in morceaux:
            x_, _, aligne = x.partition("^")
            gauche, _, courbe = x_.partition("~")
            xyz, _, porteur = gauche.partition("@")
            k = [c for c in courbe.split(",") if c.strip()] if courbe.strip() else []
            if len(k) > 2:
                raise ErreurDepot(msg("refus.routage.trace.points", valeur=x))
            k += [None] * (2 - len(k))
            points.append([*xyz.split(","), porteur.strip() or None, *k, aligne.split(",") if aligne.strip() else None])
    sortie: list[list[float]] = []
    noms: list[str | None] = []
    courbes: list[tuple[float, float] | None] = []
    for x in points or []:
        try:
            if isinstance(x, dict):
                xyz = x.get("point") if x.get("point") is not None else [x.get("x"), x.get("y"), x.get("z")]
                porteur = x.get("porteur")
                c = x.get("courbe") if isinstance(x.get("courbe"), dict) else x
                tension, angle, aligne = c.get("tension"), c.get("angle"), c.get("aligne")
            else:
                y = list(x)
                xyz, porteur = y[:3], (y[3] if len(y) > 3 else None)
                tension, angle = (y[4] if len(y) > 4 else None), (y[5] if len(y) > 5 else None)
                aligne = y[6] if len(y) > 6 else None
            p = [round(float(str(c).strip()), 2) for c in xyz]
            if len(p) != 3 or not all(math.isfinite(c) for c in p):
                raise ValueError
            t = float(str(tension).strip()) if tension not in (None, "") else 0.0
            a = float(str(angle).strip()) if angle not in (None, "") else 0.0
            if not (math.isfinite(t) and math.isfinite(a)):
                raise ValueError
            v = None
            if aligne not in (None, "", []):
                v = [float(str(c).strip()) for c in aligne]
                n = math.sqrt(sum(c * c for c in v))
                if len(v) != 3 or not all(math.isfinite(c) for c in v) or n < 1e-9:
                    raise ValueError
                v = [round(c / n, 4) + 0.0 for c in v]
                t = t or 1.0
        except (TypeError, ValueError):
            raise ErreurDepot(msg("refus.routage.trace.points", valeur=str(x))) from None
        if not (0 <= t <= courbe_trace.TENSION_MAX and abs(a) <= courbe_trace.ANGLE_MAX):
            raise ErreurDepot(msg("refus.routage.trace.courbe", valeur=str(x), t=Nombre(courbe_trace.TENSION_MAX),
                                  a=Nombre(courbe_trace.ANGLE_MAX)))
        sortie.append(p)
        noms.append(str(porteur).strip() if porteur not in (None, "") else None)
        courbes.append(None if t <= 0 else (*courbe_trace.borner(t, a), v) if v else courbe_trace.borner(t, a))
    if len(sortie) > POINTS_DESSIN_MAX:
        raise ErreurDepot(msg("refus.routage.trace.trop", n=POINTS_DESSIN_MAX))
    return sortie, noms, courbes


def lire_points(points: Any) -> tuple[list[list[float]], list[str | None]]:
    """Points de passage d'un tracé dessiné et porteur de chacun (voir `lire_dessin`, sans les courbes)."""
    sortie, noms, _courbes = lire_dessin(points)
    return sortie, noms


def xyz(p: list[Any]) -> _V:
    """Position d'un point mémorisé d'un tracé dessiné (`[x, y, z]`, ou `[x, y, z, {options}]`)."""
    return (float(p[0]), float(p[1]), float(p[2]))


def options_point(p: list[Any]) -> dict[str, Any]:
    """Options d'un point mémorisé d'un tracé dessiné : `tension`, `angle` (courbe), `aligne` (direction de
    l'alignement tangentiel), `ancrage` (bouts de son porteur au dessin)."""
    return p[3] if len(p) > 3 and isinstance(p[3], dict) else {}


def courbe_point(p: list[Any]) -> tuple | None:
    """Courbe d'un point mémorisé : (tension, angle), ou (tension, angle, aligne) s'il est aligné sur une arête ;
    None pour un coin vif."""
    o = options_point(p)
    t, a = courbe_trace.borner(o.get("tension"), o.get("angle"))
    if o.get("aligne"):
        return (t or 1.0, a, list(o["aligne"]))
    return (t, a) if t > 0 else None


def bouts_alignes(pts: list[list[Any]] | None) -> tuple[list[float] | None, list[float] | None]:
    """Alignement des **bouts raccordés** d'un tracé dessiné sur une arête (« Kurvenverlauf tangential ausrichten »
    d'EPLAN, au bout de la courbe) : directions du départ et de l'arrivée, orientées dans le sens du tracé, mémorisées
    dans les options du premier et du dernier point de passage (`aligne_depart`, `aligne_arrivee`) ; None : le bout
    suit la direction de son raccordement."""
    if not pts:
        return None, None
    return options_point(pts[0]).get("aligne_depart"), options_point(pts[-1]).get("aligne_arrivee")


def lire_direction(v: Any) -> list[float] | None:
    """Direction saisie (`[dx, dy, dz]` ou `dx,dy,dz`), ramenée à un vecteur unitaire ; vide : None ; refus sinon."""
    if v in (None, "", []):
        return None
    try:
        c = [float(str(x).strip()) for x in (v.split(",") if isinstance(v, str) else v)]
        n = math.sqrt(sum(x * x for x in c))
        if len(c) != 3 or not all(math.isfinite(x) for x in c) or n < 1e-9:
            raise ValueError
    except (TypeError, ValueError):
        raise ErreurDepot(msg("refus.routage.trace.direction", valeur=str(v))) from None
    return [round(x / n, 4) + 0.0 for x in c]


def _courbes_affichees(pts: list[list[Any]]) -> list[dict[str, Any] | None] | None:
    """Courbes des points d'un tracé (API, scène) : `{"tension", "angle"}` (et `aligne`) par point, None sans courbe ;
    None si aucune."""
    cs = [courbe_point(p) for p in pts]
    return [None if c is None else {"tension": c[0], "angle": c[1], **({"aligne": c[2]} if len(c) > 2 else {})}
            for c in cs] if any(cs) else None


def suivre_porteur(p: list[Any], x: Porteur) -> _V:
    """Position d'un point accroché à `x` : déplacé du même déplacement que son porteur si celui-ci a gardé sa taille
    et son orientation depuis le dessin (`ancrage`) ; sinon sa position mémorisée."""
    q = xyz(p)
    anc = options_point(p).get("ancrage")
    if not anc or len(anc) != 2:
        return q
    a0, a1 = xyz(anc[0]), xyz(anc[1])
    if any(abs((a1[i] - a0[i]) - (x.p1[i] - x.p0[i])) > 0.05 for i in range(3)):
        return q
    return tuple(round(q[i] + x.p0[i] - a0[i], 2) for i in range(3))  # type: ignore[return-value]


def _longueur_points(points: list[list[float]]) -> float:
    return sum(_dist(tuple(a), tuple(b)) for a, b in zip(points, points[1:]))  # type: ignore[arg-type]


def calculer_tout(e: Entrees) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Fils routés (un par connexion), câbles routés en faisceau (un par câble du lieu) et remplissage des porteurs."""
    reglage, ps = e.reglage, e.porteurs
    trace_plage = reglage.get("trace_plage") or "diagonal"
    accroches: dict[tuple[str, str], tuple[int, float, float] | None] = {}
    diagonaux: set[str] = set()
    """Fils et câbles raccordés en diagonale (forte section)."""
    for f in [*e.fils, *e.cables]:
        cle = f.cle if isinstance(f, Fil) else f"cable:{f.cle}"
        if diagonal(f.section, reglage):
            diagonaux.add(cle)
        for bout, r in (("a", f.a), ("b", f.b)):
            if r is not None:
                accroches[(cle, bout)] = _accrocher(r, ps, reglage["distance_max"], cle in diagonaux)
    # Graphe : chaque porteur coupé à ses bouts, à ses jonctions et aux points accrochés ; une plage de routage a un
    # nœud par jonction (son point d'entrée, sur le pavé), tous reliés deux à deux.
    params: list[set[float]] = [{0.0, 1.0} for _ in ps]
    js, entrees_plage = [], []
    places: dict[tuple, _V] = {}
    """Nœud d'une plage de routage → son point d'entrée."""
    par_plage: dict[int, list[tuple]] = {}
    for i, k, s, t, d in jonctions(ps, reglage["tolerance_goulottes"]):
        if ps[i].type == "plage" or ps[k].type == "plage":
            pl, x, tx = (i, k, t) if ps[i].type == "plage" else (k, i, s)
            q = _sur(ps[x].p0, ps[x].p1, tx)
            n = (pl, 2.0 + len(par_plage.get(pl, [])))  # (paramètre hors [0, 1] : un nœud de plage, pas un point d'axe)
            places[n] = _dans_plage(q, ps[pl])
            par_plage.setdefault(pl, []).append(n)
            params[x].add(round(tx, 6))
            entrees_plage.append(((x, round(tx, 6)), n, d))
            continue
        js.append((i, k, s, t, d))
        params[i].add(round(s, 6))
        params[k].add(round(t, 6))
    for x in accroches.values():
        if x is not None:
            params[x[0]].add(round(x[1], 6))
    voisins: dict[tuple, list[tuple[tuple, float, int | None]]] = {}

    def lier(a: tuple, b: tuple, d: float, porteur: int | None) -> None:
        voisins.setdefault(a, []).append((b, d, porteur))
        voisins.setdefault(b, []).append((a, d, porteur))

    for i, ts in enumerate(params):
        if ps[i].type == "plage":
            continue
        tri = sorted(ts)
        for t0, t1 in zip(tri, tri[1:]):
            lier((i, t0), (i, t1), _dist(_sur(ps[i].p0, ps[i].p1, t0), _sur(ps[i].p0, ps[i].p1, t1)), i)
    for i, k, s, t, d in js:
        lier((i, round(s, 6)), (k, round(t, 6)), d, None)
    for a, n, d in entrees_plage:
        lier(a, n, d, None)
    for pl, ns in par_plage.items():  # dans une plage : de chaque entrée à chaque autre, au plus court
        for j, a in enumerate(ns):
            for b in ns[j + 1:]:
                lier(a, b, longueur_plage(places[a], places[b], trace_plage), pl)

    def position(n: tuple) -> _V:
        return places[n] if n in places else _sur(ps[n[0]].p0, ps[n[0]].p1, n[1])

    def parcours(noeuds: list[tuple]) -> list[_V]:
        """Points du parcours dans le réseau ; dans une plage, en équerre si elle est orthogonale."""
        sortie: list[_V] = []
        for j, n in enumerate(noeuds):
            if j and trace_plage == "orthogonal" and n in places and noeuds[j - 1] in places and n[0] == noeuds[j - 1][0]:
                sortie += _equerre(position(noeuds[j - 1]), position(n))
            sortie.append(position(n))
        return sortie

    def plus_court(a: tuple, b: tuple, imposes: list[int] = ()) -> tuple[float, list[tuple], list[int]] | None:  # type: ignore[assignment]
        """Plus court chemin de `a` à `b` qui traverse les porteurs `imposes` dans l'ordre (tracé imposé) : Dijkstra
        sur les états (nœud, nombre de porteurs imposés déjà traversés, nœud d'où l'on vient). Avec un tracé imposé, le
        fil ne revient jamais sur ses pas (demi-tour interdit) : un porteur imposé en cul-de-sac (un passage de câblage
        qui ne mène nulle part) ne se « traverse » pas par un aller-retour, le tracé est impossible, comme dans EPLAN."""
        n_imp = len(imposes)
        sans_demi_tour = n_imp > 0

        def avancer(k: int, porteur: int) -> int:
            while k < n_imp and imposes[k] == porteur:
                k += 1
            return k

        depart = (a, avancer(0, a[0]), None)
        dist, prec = {depart: 0.0}, {}
        tas = [(0.0, 0, depart)]
        compteur = 1  # départage des égalités du tas (les états contiennent None)
        but = None
        while tas:
            d, _c, x = heapq.heappop(tas)
            if d > dist.get(x, math.inf):
                continue
            n, k, venu = x
            if n == b and k == n_imp:
                but = x
                break
            for v, l, p in voisins.get(n, []):
                if sans_demi_tour and v == venu:
                    continue
                y = (v, avancer(k, v[0]), n if sans_demi_tour else None)
                if d + l < dist.get(y, math.inf) - 1e-9:
                    dist[y], prec[y] = d + l, (x, p)
                    heapq.heappush(tas, (d + l, compteur, y))
                    compteur += 1
        if but is None:
            return None
        etats, porteurs_ = [but], []
        while etats[-1] != depart:
            x, p = prec[etats[-1]]
            etats.append(x)
            if p is not None:
                porteurs_.append(p)
        return dist[but], [x[0] for x in etats[::-1]], porteurs_[::-1]

    fils: list[dict[str, Any]] = []
    cables: list[dict[str, Any]] = []
    passages: list[list[float]] = [[] for _ in ps]
    """Par porteur : diamètre de chaque fil ou câble qui y passe."""
    par_designation = {p.designation: i for i, p in enumerate(ps)}

    def terminer(d: dict[str, Any], total: float, a: Raccordement, b: Raccordement, utilises: list[int], chemin: list[str],
                 points: list[_V], rayon: float | None, diagonale: bool = False,
                 coudes: tuple[list[_V], set[int]] | None = None) -> None:
        """Longueur, chemin, passages et courbures d'un fil routé ; `coudes` : la polyligne où compter les coudes et les
        rangs de ses points déjà courbés (tracé dessiné courbé ; sinon les coudes de `points`)."""
        propres: list[tuple] = []
        for p in points:
            p = tuple(round(c, 1) for c in p)
            if not propres or propres[-1] != p:
                propres.append(p)
        traverses = [ps[i] for i in utilises if ps[i].type == "passage"]
        supplement = sum(x.supplement if x.supplement is not None else reglage.get("longueur_passage", LONGUEUR_PASSAGE)
                         for x in traverses)
        k = courbures(propres, rayon, ps) if coudes is None else courbures(  # type: ignore[arg-type]
            [tuple(round(c, 1) for c in p) for p in coudes[0]], rayon, ps, coudes[1])  # type: ignore[misc]
        raccourci = k["raccourci"] if reglage.get("courbure_longueur") else 0.0
        d.update(longueur=int(round(total + a.reserve + b.reserve + reglage["longueur_supplementaire"] + supplement - raccourci)),
                 longueur_reseau=round(total, 1), reserve_de=a.reserve, reserve_vers=b.reserve,
                 chemin=";".join(chemin), porteurs=[ps[i].id for i in utilises], points=[list(p) for p in propres])
        if traverses:
            d.update(passages=[x.designation for x in traverses], longueur_passages=round(supplement, 1))
        if plages := [ps[i].designation for i in utilises if ps[i].type == "plage"]:
            d["plages"] = plages
        if diagonale:
            d["raccordement"] = "diagonal"
        if rayon:
            d.update(rayon_courbure=rayon, coudes=k["coudes"], courbure_serree=k["serres"])
            if raccourci:
                d["raccourci_courbure"] = raccourci
        for i in utilises:
            passages[i].append(d["diametre"])

    def dessine(d: dict[str, Any], trace: dict[str, Any], a: Raccordement, b: Raccordement, rayon: float | None) -> None:
        """Tracé dessiné : de point de passage en point de passage, en ligne droite ou en courbe (points courbés) ; un
        point accroché suit son porteur déplacé."""
        brut = list(trace["points"])
        noms = list(trace.get("porteurs") or [None] * len(brut))

        def impossible(raison: str, manque: str | None) -> None:
            d["statut"], d["raison"], d["manque"] = "trace_impossible", raison, manque

        pts: list[_V] = []
        for p, n in zip(brut, noms, strict=False):
            q = xyz(p)
            if n is not None:
                if n not in par_designation:
                    return impossible("inconnu", n)
                x = ps[par_designation[n]]
                q = suivre_porteur(p, x)
                if not sur_porteur(q, x):
                    return impossible("hors_porteur", n)
            elif o := next((x for x in e.modele.elements if x.type in OBJETS_PLEINS and _dans_strict(q, x)), None):
                return impossible("objet", o.nom)
            pts.append(q)
        reglages = [courbe_point(p) for p in brut]
        tout: list[_V] = [a.position, *pts, b.position]  # type: ignore[list-item]
        # bouts alignés sur une arête : leur direction remplace celle du raccordement
        sens = courbe_trace.sens_effectif((sens_raccordement(a), sens_raccordement(b)), *bouts_alignes(brut))
        c = courbe_trace.construire(tout, reglages, sens)
        suite: list[int] = []
        for j, q in enumerate(c.troncons):
            morceau = q if len(q) == 2 else courbe_trace.points(courbe_trace.Courbe([q[0], q[3]], [q]))
            for u, v in zip(morceau, morceau[1:]):
                traverses, plaque = _traversees(u, v, e.modele, ps)
                if plaque is not None:
                    return impossible("plaque", plaque)
                suite += [k for k in traverses if not suite or suite[-1] != k]
            if j < len(noms) and noms[j] is not None:
                suite.append(par_designation[noms[j]])  # type: ignore[index]
        chemin = [ps[i].designation for j, i in enumerate(suite) if j == 0 or suite[j - 1] != i]
        # Vérification de collision (EPLAN Pro Panel) : un segment, droit ou le long d'une courbe, qui passe au travers
        # d'un appareil, d'une borne, d'un rail ou d'un accessoire est signalé (le fil reste routé, comme dans EPLAN).
        pleins = [x for x in e.modele.elements if x.type in OBJETS_PLEINS]
        if heurtes := courbe_trace.collisions(courbe_trace.points(c), [((x.x, x.y, x.z), (x.x1, x.y1, x.z1)) for x in pleins]):
            d["collisions"] = list(dict.fromkeys(pleins[i].nom for i in heurtes))
        d["trace"]["points"] = [list(q) for q in pts]
        if courbes := _courbes_affichees(brut):
            d["trace"]["courbes"] = courbes
        if not c.courbe:
            terminer(d, _longueur_points(tout), a, b, list(dict.fromkeys(suite)), chemin, tout, rayon)  # type: ignore[arg-type]
            return
        arrondis = {i + 1 for i, r in enumerate(reglages) if r is not None} | {0, len(tout) - 1}
        terminer(d, courbe_trace.longueur(c), a, b, list(dict.fromkeys(suite)), chemin, courbe_trace.points(c), rayon,
                 coudes=(tout, arrondis))
        rayons = courbe_trace.rayons_aux_points(c)
        d["courbes"] = [{"point": i, "rayon": round(r, 1)} for i, r in sorted(rayons.items())]
        if rayon:
            serres = [d["de"] if i == 0 else d["vers"] if i == len(tout) - 1 else noms[i - 1] or f"P{i}"
                      for i, r in sorted(rayons.items()) if r < rayon - 0.5]
            d["courbure_serree"] = list(dict.fromkeys([*d.get("courbure_serree", []), *serres]))

    def router_un(d: dict[str, Any], cle: str, a: Raccordement | None, b: Raccordement | None, rayon: float | None) -> None:
        if a is None or b is None:
            d["statut"], d["bout"] = "non_place", "de" if a is None else "vers"
            return
        d["bouts"] = [list(a.position), list(b.position)]
        sa, sb = sens_raccordement(a), sens_raccordement(b)
        if sa or sb:  # direction de sortie des raccordements (départ tangent d'un tracé dessiné)
            d["sens"] = [list(sa) if sa else None, list(sb) if sb else None]
        trace = e.traces.get(cle)
        if trace is not None:
            d["trace"] = {"passages": trace.get("passages") or [], "fige": bool(trace.get("fige"))}
            if trace.get("points") and not trace.get("fige"):
                d["trace"].update(dessine=True, points=[list(xyz(p)) for p in trace["points"]], porteurs=trace.get("porteurs"))
                if courbes := _courbes_affichees(trace["points"]):
                    d["trace"]["courbes"] = courbes
                depart, arrivee = bouts_alignes(trace["points"])
                d["trace"].update({k: v for k, v in (("aligne_depart", depart), ("aligne_arrivee", arrivee)) if v})
                dessine(d, trace, a, b, rayon)
                return
        if trace is not None and trace.get("fige"):  # tracé figé : gardé tel quel si ses bouts et porteurs sont là
            pts = trace.get("points") or []
            inconnus = [x for x in trace.get("porteurs") or [] if x not in par_designation]
            if len(pts) < 2 or _dist(tuple(pts[0]), a.position) > TOLERANCE_FIGE \
                    or _dist(tuple(pts[-1]), b.position) > TOLERANCE_FIGE or inconnus:
                d["statut"], d["raison"] = "trace_impossible", ("inconnu" if inconnus else "fige")
                d["manque"] = inconnus[0] if inconnus else None
                return
            noms = list(trace.get("porteurs") or [])
            utilises = list(dict.fromkeys(par_designation[x] for x in noms))
            terminer(d, _longueur_points(pts), a, b, utilises, noms, [tuple(p) for p in pts], rayon)
            return
        imposes: list[int] = []
        for x in (trace or {}).get("passages") or []:
            if x not in par_designation:
                d["statut"], d["raison"], d["manque"] = "trace_impossible", "inconnu", x
                return
            imposes.append(par_designation[x])
        ka, kb = accroches.get((cle, "a")), accroches.get((cle, "b"))
        if ka is None or kb is None:
            d["statut"], d["bout"] = "trop_loin", "de" if ka is None else "vers"
            return
        na, nb = (ka[0], round(ka[1], 6)), (kb[0], round(kb[1], 6))
        r = plus_court(na, nb, imposes)
        if r is None:
            if imposes and plus_court(na, nb) is not None:  # sans le tracé imposé, le fil passerait
                d["statut"], d["raison"] = "trace_impossible", "sans_chemin"
            else:
                d["statut"] = "sans_chemin"
            return
        longueur_reseau, noeuds, par = r
        suite = [ka[0], *par, kb[0]]
        utilises = list(dict.fromkeys(suite))
        chemin = [ps[i].designation for j, i in enumerate(suite) if j == 0 or suite[j - 1] != i]
        total = ka[2] + longueur_reseau + kb[2]
        diagonale = cle in diagonaux  # forte section : droit au porteur, sans coude au raccordement
        debut = [a.position] if diagonale else _coude(a.position, position(na))
        fin = [b.position] if diagonale else _coude(b.position, position(nb))[::-1]
        points = [*debut, *parcours(noeuds), *fin]
        terminer(d, total, a, b, utilises, chemin, points, rayon, diagonale)

    for f in e.fils:
        d = {"cle": f.cle, "de": f.de, "vers": f.vers, "de_appareil": f.appareil_de, "vers_appareil": f.appareil_vers, "numero": f.numero, "potentiel": f.potentiel, "couleur": f.couleur,
             "section": f.section, "diametre": diametre(f.section, reglage), "embout": embout(f.section, reglage),
             "statut": "route", "longueur": None, "longueur_reseau": None, "reserve_de": None, "reserve_vers": None,
             "chemin": None, "porteurs": [], "points": [], "bout": None}
        fils.append(d)
        router_un(d, f.cle, f.a, f.b, _rayon(d, reglage))
    nb_fils = [len(x) for x in passages]
    for c in e.cables:
        d = {"cle": c.cle, "repere": c.repere, "appareil": c.appareil_id, "article": c.article, "diametre": c.diametre,
             "diametre_estime": c.diametre_estime, "conducteurs": c.conducteurs, "de": ", ".join(c.source),
             "vers": ", ".join(c.cible), "statut": "route", "longueur": None, "longueur_reseau": None, "reserve_de": None,
             "reserve_vers": None, "chemin": None, "porteurs": [], "points": [], "bout": None, "bout_appareil": c.bout}
        if c.entree is not None:  # câble vers le terrain : routé jusqu'à son entrée, longueur extérieure saisie
            d.update(entree=c.entree, longueur_exterieure=c.exterieure)
        cables.append(d)
        router_un(d, f"cable:{c.cle}", c.a, c.b, _rayon(d, reglage, c.rayon))
    remplissage = []
    for i, p in enumerate(ps):
        occupee = sum(math.pi * x ** 2 / 4 for x in passages[i])
        taux = round(100 * occupee / p.section_utile, 1) if p.section_utile else None
        remplissage.append({"id": p.id, "designation": p.designation, "type": p.type, "fils": nb_fils[i],
                            "cables": len(passages[i]) - nb_fils[i],
                            "section_fils": round(occupee, 1), "section_utile": p.section_utile, "taux": taux,
                            "page": str(p.page.id) if p.page is not None else None})
    return fils, cables, remplissage


# --- mémorisation, état ------------------------------------------------------------------------------------


def _routage(session: Session, page: Page) -> RoutageLieu | None:
    q = select(RoutageLieu).where(RoutageLieu.projet_id == page.projet_id)
    q = q.where(RoutageLieu.lieu_id.is_(None) if page.lieu_id is None else RoutageLieu.lieu_id == page.lieu_id)
    return session.scalars(q).first()


def _page_implantation(page: Page) -> None:
    if page.type != "implantation":
        from tableau.db.depot_schemas import nom_page

        raise ErreurDepot(msg("refus.routage.page_implantation", nom_page=nom_page(page), type=page.type))


def router(session: Session, page: Page, **surcharges: Any) -> RoutageLieu:
    """Route les fils du lieu de montage de la page et mémorise le résultat (remplace le précédent). Surcharges :
    `reserve`, `distance_max`, `longueur_supplementaire`… (voir `REGLAGES`)."""
    _page_implantation(page)
    e = entrees(session, page, reglages(page.projet, **surcharges))
    if not e.modele.elements:
        from tableau.db.depot_schemas import nom_page

        raise ErreurDepot(msg("refus.routage.router", nom_page=nom_page(page)))
    fils, cables, remplissage = calculer_tout(e)
    r = _routage(session, page)
    if r is None:
        r = RoutageLieu(projet_id=page.projet_id, lieu_id=page.lieu_id)  # clés posées : le verrou du projet s'applique
        session.add(r)
    for c in cables:
        c["longueur_proposee"] = proposer_longueur(session, c, page.lieu_id)
    r.empreinte, r.parametres, r.fils, r.remplissage, r.cables = e.empreinte(), e.reglage, fils, remplissage, cables
    from tableau.db.base import maintenant

    r.modifie_le = maintenant()
    session.flush()
    return r


def router_de_nouveau(session: Session, page: Page) -> RoutageLieu | None:
    """Route de nouveau le lieu de montage de la page avec les réglages surchargés de son dernier routage (après un tracé
    dessiné, par exemple) ; sans routage mémorisé : rien."""
    r = _routage(session, page)
    if r is None:
        return None
    p = r.parametres or {}
    return router(session, page, **{k: p.get(k) for k in p.get("surcharges", [])})


def longueur_m(mm: float) -> float:
    """Longueur routée (mm) → longueur de câble proposée (m), arrondie au décimètre supérieur."""
    return math.ceil(round(mm / 100, 6)) / 10


def longueur_proposee(c: dict[str, Any], parties: list[dict[str, Any]] | None = None, reseau: float | None = None) -> float:
    """Longueur proposée d'un câble routé (m) : sa longueur routée ; pour un câble vers le terrain, la longueur
    intérieure routée jusqu'à l'entrée dans l'armoire plus la longueur extérieure saisie ; pour un câble qui passe
    par plusieurs lieux de montage, la somme de ses `parties` intérieures routées (une par lieu) plus la longueur
    extérieure, comme la longueur d'EPLAN est la somme des tronçons du parcours. `reseau` : longueur (mm) du câble
    dans le réseau de topologie entre les armoires (`tableau.db.depot_topologie`), qui tient lieu de longueur
    extérieure tant qu'aucune n'est saisie (saisie > réseau) ; le tout est alors arrondi au décimètre supérieur."""
    interieure = sum(x["longueur"] for x in parties) if parties else c["longueur"]
    if reseau and not c.get("longueur_exterieure"):
        return longueur_m(interieure + reseau)
    return round(longueur_m(interieure) + (c.get("longueur_exterieure") or 0), 3)


def longueur_reseau(session: Session, projet: Projet, c: dict[str, Any]) -> float | None:
    """Longueur (mm) d'un câble vers le terrain dans le réseau de topologie (routage mémorisé), None sans réseau. Un
    câble tout entier dans le lieu de montage (sans entrée) ne sort pas de l'armoire : None."""
    if not c.get("entree"):
        return None
    from tableau.db.depot_topologie import longueur_reseau_cable

    return longueur_reseau_cable(session, projet, c["appareil"])


def entrees_utilisees(c: dict[str, Any]) -> int:
    """Entrées dans un lieu de montage qu'utilise une partie routée d'un câble : une (bout dans le lieu), deux
    (traversée), aucune (câble tout entier dans le lieu)."""
    return len(c["entree"].split(";")) if c.get("entree") else 0


def parties_du_cable(session: Session, projet: Projet, c: dict[str, Any], lieu_id=None) -> tuple[list[dict[str, Any]], bool]:
    """Parties intérieures routées d'un câble vers le terrain dans tous les lieux de montage (la partie `c` du lieu
    `lieu_id` comprise, telle qu'elle vient d'être routée), et si elles sont toutes là : chaque entrée du câble
    (`entree_armoire`) est utilisée par une partie routée."""
    import uuid

    from tableau.db.projets import Appareil

    parties = [c]
    with session.no_autoflush:  # le routage du lieu, en cours d'écriture, n'est pas encore complet
        routages = list(session.scalars(select(RoutageLieu).where(RoutageLieu.projet_id == projet.id)))
    for r in routages:
        if r.lieu_id == lieu_id:
            continue
        parties += [x for x in r.cables or [] if x["appareil"] == c["appareil"] and x["statut"] == "route" and x.get("longueur")]
    ap = session.get(Appareil, uuid.UUID(c["appareil"]))
    attendues = len(entrees_du_cable(ap)) if ap is not None else 1
    return parties, sum(entrees_utilisees(x) for x in parties) >= attendues


def proposer_longueur(session: Session, c: dict[str, Any], lieu_id=None) -> str | None:
    """Propose la longueur routée d'un câble pour sa propriété `longueur` (m) : écrite si le câble n'en a pas ou si
    elle venait du routage (`longueur_routee`) ; une longueur saisie à la main reste (l'écart est un contrôle). Un
    câble par plusieurs lieux de montage (`lieu_id` : celui de la partie `c`) n'a de longueur qu'une fois toutes ses
    parties routées (`partiel` avant).
    Rend ce qui a été fait : `ecrite`, `inchangee` (déjà la même), `saisie` (longueur saisie gardée), `verrouille`
    (câble verrouillé par un autre : rien d'écrit), None (câble non routé)."""
    import uuid

    from tableau.db.depot_cables import lire_longueur
    from tableau.db.projets import Appareil
    from tableau.db.verrous import ErreurVerrou, verifier_libre

    if c["statut"] != "route" or not c["longueur"]:
        return None
    ap = session.get(Appareil, uuid.UUID(c["appareil"]))
    if ap is None:
        return None
    parties = None
    if len(entrees_du_cable(ap)) > 1:  # câble par plusieurs lieux : toutes ses parties intérieures
        parties, complet = parties_du_cable(session, ap.projet, c, lieu_id)
        if not complet:
            return "partiel"
    proposee = longueur_proposee(c, parties, longueur_reseau(session, ap.projet, c))
    actuelle = lire_longueur(ap.proprietes.get("longueur"))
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


def etat(session: Session, page: Page, sc=None) -> tuple[RoutageLieu | None, bool]:
    """Routage mémorisé du lieu de montage de la page et s'il est périmé (l'implantation, le schéma ou un article ont
    changé depuis : son empreinte ne correspond plus)."""
    r = _routage(session, page)
    if r is None:
        return None, False
    try:
        perime = entrees(session, page, reglages_memorises(page.projet, r.parametres), sc).empreinte() != r.empreinte
    except ErreurDepot:
        perime = True
    return r, perime


def _resume(r: RoutageLieu | None, perime: bool) -> dict[str, Any]:
    from tableau.db.base import horodatage

    if r is None:
        return {"etat": "absent", "calcule_le": None, "fils": 0, "routes": 0, "non_routables": 0, "parametres": None,
                "cables": 0, "cables_routes": 0}
    routes = sum(1 for f in r.fils if f["statut"] == "route")
    cables = r.cables or []
    return {"etat": "perime" if perime else "a_jour", "calcule_le": horodatage(r.modifie_le), "fils": len(r.fils),
            "routes": routes, "non_routables": len(r.fils) - routes, "parametres": r.parametres,
            "longueur_totale": sum(f["longueur"] or 0 for f in r.fils), "cables": len(cables),
            "cables_routes": sum(1 for c in cables if c["statut"] == "route")}


def lire(session: Session, page: Page, sc=None) -> dict[str, Any]:
    """Routage du lieu de montage de la page : état (absent, à jour, périmé), fils et remplissage."""
    _page_implantation(page)
    r, perime = etat(session, page, sc)
    return {**_resume(r, perime), "lieu": page.lieu.texte if page.lieu else None,
            "liste": [] if r is None else [f | {"couleur_affichage": couleur_fil(f["couleur"])} for f in r.fils],
            "liste_cables": [] if r is None else [c | {"couleur_affichage": COULEUR_CABLE} for c in (r.cables or [])],
            "remplissage": [] if r is None else r.remplissage, "traces": lire_traces(session, page),
            "standard": reglages_standard(page.projet)}


def reglages_standard(projet: Projet) -> dict[str, Any]:
    """Réglages du routage du standard (ceux que le dialogue « Router les fils » de l'éditeur propose de remplacer)."""
    d = reglages(projet)
    return {k: d[k] for k in (*REGLAGES, "courbure_longueur", "trace_plage")}


def pour_scene(session: Session, page: Page) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """État du routage et fils routés à dessiner (visionneuse, glTF)."""
    try:
        r, perime = etat(session, page)
    except ErreurDepot:
        r, perime = None, False
    fils = [] if r is None else [
        {"cle": f["cle"], "de": f["de"], "vers": f["vers"], "numero": f["numero"], "couleur": f["couleur"],
         "couleur_affichage": couleur_fil(f["couleur"]), "section": f["section"], "longueur": f["longueur"],
         "chemin": f["chemin"], "points": f["points"], **({"trace": f["trace"]} if f.get("trace") else {}),
         **({"bouts": f["bouts"]} if f.get("bouts") else {}), **({"sens": f["sens"]} if f.get("sens") else {})}
        for f in r.fils if f["statut"] == "route"]
    if r is not None:  # câbles routés : un faisceau gris, dessiné à son diamètre
        fils += [{"cle": c["cle"], "de": c["de"], "vers": c["vers"], "numero": c["repere"], "couleur": None,
                  "couleur_affichage": COULEUR_CABLE, "section": None, "longueur": c["longueur"], "chemin": c["chemin"],
                  "points": c["points"], "cable": True, "diametre": c["diametre"], **({"trace": c["trace"]} if c.get("trace") else {}),
                  **({"bouts": c["bouts"]} if c.get("bouts") else {}), **({"sens": c["sens"]} if c.get("sens") else {})}
                 for c in (r.cables or []) if c["statut"] == "route"]
        # Passages de câblage traversés et rayon de courbure, pour la liste des fils de la visionneuse.
        routes = [*(f for f in r.fils if f["statut"] == "route"), *(c for c in (r.cables or []) if c["statut"] == "route")]
        for d, f in zip(fils, routes, strict=True):
            d.update({k: f[k] for k in ("passages", "longueur_passages", "rayon_courbure", "courbure_serree", "plages", "raccordement",
                                        "courbes", "collisions")
                      if f.get(k)})
    resume = _resume(r, perime)
    # Fils et câbles non routés (statut et raison) : la liste de la visionneuse les montre aussi, pour qu'un tracé
    # imposé impossible se voie et se corrige (double-clic) ; sans points, rien n'en est dessiné.
    resume["non_routes"] = [] if r is None else [
        {"cle": f["cle"], "de": f["de"], "vers": f["vers"], "numero": f.get("numero"), "statut": f["statut"],
         **{k: f[k] for k in ("raison", "manque", "bout", "trace", "bouts", "sens") if f.get(k)}}
        for f in r.fils if f["statut"] != "route"] + [
        {"cle": c["cle"], "de": c["de"], "vers": c["vers"], "numero": c["repere"], "statut": c["statut"], "cable": True,
         **{k: c[k] for k in ("raison", "manque", "bout", "trace", "bouts", "sens") if c.get(k)}}
        for c in (r.cables or []) if c["statut"] != "route"]
    return resume, fils


def routages_du_projet(session: Session, projet: Projet, sc=None) -> list[tuple[RoutageLieu, Page, bool]]:
    """Routages mémorisés du projet, chacun avec une page de son lieu de montage et son état (périmé ou non)."""
    if sc is not None and (deja := getattr(sc, "routages_lus", None)) is not None:
        return deja  # déjà lus pour ce schéma calculé (liste de liaisons et liste des fils d'un même rapport)
    lignes = list(session.scalars(select(RoutageLieu).where(RoutageLieu.projet_id == projet.id)))
    if not lignes:
        return []
    pages = pages_implantation(session, projet)
    sortie = []
    for r in lignes:
        page = next((p for p in sorted(pages, key=lambda p: vue(p) != "face") if p.lieu_id == r.lieu_id), None)
        if page is None:
            continue
        try:
            perime = entrees(session, page, reglages_memorises(projet, r.parametres), sc).empreinte() != r.empreinte
        except ErreurDepot:
            perime = True
        sortie.append((r, page, perime))
    if sc is not None:
        sc.routages_lus = sortie
    return sortie


def fils_par_connexion(session: Session, projet: Projet, sc=None) -> dict[str, dict[str, Any]]:
    """Clé de connexion (`de|vers`, `#2`… pour une seconde) → fil routé mémorisé, avec `perime`."""
    return {f["cle"]: f | {"perime": perime} for r, _p, perime in routages_du_projet(session, projet, sc) for f in r.fils}


def cle_connexion(c, vus: dict[str, int]) -> str:
    base = f"{c.a.designation}|{c.b.designation}"
    vus[base] = vus.get(base, 0) + 1
    return base + (f"#{vus[base]}" if vus[base] > 1 else "")


def controler_routage(session: Session, projet: Projet, sc=None) -> list[Constat]:
    """Routages mémorisés : périmé, fils non routables, goulottes trop remplies (hors ligne)."""
    from tableau.db.depot_schemas import nom_page

    c: list[Constat] = []
    vus: set[str] = set()  # câble par plusieurs lieux : un écart de longueur une fois
    for r, page, perime in routages_du_projet(session, projet, sc):
        ou = page.lieu.texte if page.lieu else nom_page(page)
        if perime:
            c.append(info("implantation.routage_perime", msg("implantation.routage_perime"), ou))
            continue
        for f in r.fils:
            if f["statut"] == "trace_impossible":
                c.append(_trace_impossible(f, f"{f['de']} → {f['vers']}", ou))
            elif f["statut"] != "route":
                bout = f["vers"] if f.get("bout") == "vers" else f["de"]
                c.append(avertissement("implantation.non_routable", msg(GABARITS_NON_ROUTABLE[f["statut"]],
                                                                        de=f["de"], vers=f["vers"], bout=bout,
                                                                        mm=Nombre(r.parametres["distance_max"])), ou))
            elif f.get("courbure_serree"):
                c.append(avertissement("implantation.rayon_courbure", msg(
                    "implantation.rayon_courbure", quoi=f"{f['de']} → {f['vers']}", mm=Nombre(f["rayon_courbure"]),
                    ou=", ".join(f["courbure_serree"])), ou))
            if f["statut"] == "route" and f.get("collisions"):
                c.append(_collision(f"{f['de']} → {f['vers']}", f["collisions"], ou))
        for x in r.cables or []:
            if x["statut"] == "trace_impossible":
                c.append(_trace_impossible(x, x["repere"], x["repere"]))
                continue
            if x["statut"] == "route" and x.get("collisions"):
                c.append(_collision(x["repere"], x["collisions"], x["repere"]))
            if x.get("courbure_serree"):
                c.append(avertissement("implantation.rayon_courbure", msg(
                    "implantation.rayon_courbure.cable", cable=x["repere"], mm=Nombre(x["rayon_courbure"]),
                    ou=", ".join(x["courbure_serree"])), x["repere"]))
            if x["statut"] != "route":
                bout = x.get("bout_appareil") or (x["vers"] if x.get("bout") == "vers" else x["de"])
                c.append(avertissement("implantation.non_routable", msg(GABARITS_NON_ROUTABLE_CABLE[x["statut"]],
                                                                        cable=x["repere"], bout=bout,
                                                                        mm=Nombre(r.parametres["distance_max"])), x["repere"]))
                continue
            if x["appareil"] not in vus:
                vus.add(x["appareil"])
                c += _ecart_longueur(session, projet, x, r.lieu_id)
        for x in r.remplissage:
            if x["taux"] is None:
                continue
            if x["taux"] > r.parametres["remplissage_max"] + 1e-9:
                c.append(avertissement("implantation.remplissage", msg("implantation.remplissage", designation=x["designation"],
                                                                       taux=Nombre(x["taux"]), limite=Nombre(r.parametres["remplissage_max"])), ou))
            elif x["taux"] > r.parametres["remplissage_alerte"] + 1e-9:
                c.append(info("implantation.remplissage", msg("implantation.remplissage.alerte", designation=x["designation"],
                                                              taux=Nombre(x["taux"]), limite=Nombre(r.parametres["remplissage_alerte"])), ou))
    return c


def _collision(quoi: str, objets: list[str], ou: str | None) -> Constat:
    """Tracé dessiné qui passe au travers d'objets pleins (vérification de collision d'EPLAN Pro Panel)."""
    return avertissement("implantation.trace_collision", msg("implantation.trace_collision", quoi=quoi, objets=", ".join(objets)), ou)


def _trace_impossible(f: dict[str, Any], quoi: str, ou: str | None) -> Constat:
    """Tracé imposé qui ne peut pas être tenu : porteur imposé inconnu, aucun chemin par les porteurs imposés, tracé
    figé dont un bout a bougé (le fil n'est pas routé ; comme EPLAN, le tracé imposé l'emporte sur le plus court)."""
    raison = f.get("raison")
    if raison == "inconnu":
        texte = msg("implantation.trace_impose.inconnu", quoi=quoi, porteur=f.get("manque") or "?")
    elif raison == "fige":
        texte = msg("implantation.trace_impose.fige", quoi=quoi)
    elif raison in GABARITS_DESSIN:  # tracé dessiné
        texte = msg(GABARITS_DESSIN[raison], quoi=quoi, porteur=f.get("manque") or "?")
    else:
        texte = msg("implantation.trace_impose", quoi=quoi, passages=";".join((f.get("trace") or {}).get("passages") or []))
    return avertissement("implantation.trace_impose", texte, ou)


# --- tracés imposés ----------------------------------------------------------------------------------------


def _cles_du_lieu(e: Entrees) -> set[str]:
    return {f.cle for f in e.fils} | {f"cable:{c.cle}" for c in e.cables}


def imposer_trace(session: Session, page: Page, cle: str, passages: Any = None, fige: bool = False, points: Any = None,
                  aligne_depart: Any = None, aligne_arrivee: Any = None):
    """Impose le tracé d'une connexion (`de|vers`) ou d'un câble (`cable:-W1`, ou son repère `-W1`) du lieu de montage
    de la page (la « Verlegestreckenvorgabe » d'EPLAN) : `passages`, les goulottes, chemins de routage et passages de
    câblage à traverser dans l'ordre (liste, ou texte `G1;C2`) ; `fige` : garder tel quel le tracé routé actuel (le
    routage doit être à jour et la connexion routée) ; `points` : **tracé dessiné**, les points de passage 3D (voir
    `lire_dessin` ; chacun accroché à un porteur, sur lequel il doit être, ou libre, et courbé ou non), seul ; un point
    accroché garde les bouts de son porteur (`ancrage`), pour le suivre s'il est déplacé. `aligne_depart`,
    `aligne_arrivee` (`[dx, dy, dz]`, tracé dessiné seulement) : le bout raccordé s'aligne tangentiellement sur l'arête
    de cette direction, orientée dans le sens du tracé, au lieu de suivre la direction de son raccordement (EPLAN aligne
    aussi le bout de la courbe) ; mémorisés dans le premier et le dernier point (`bouts_alignes`). Remplace le tracé
    imposé précédent ; rend la ligne écrite. Le routage du lieu devient périmé : à relancer."""
    from tableau.db.base import maintenant
    from tableau.db.schemas import TraceRoutage

    _page_implantation(page)
    e = entrees(session, page)
    cle = cle.strip()
    cles = _cles_du_lieu(e)
    if cle not in cles and f"cable:{cle}" in cles:
        cle = f"cable:{cle}"
    if cle not in cles:
        raise ErreurDepot(msg("refus.routage.trace.cle", cle=cle))
    if isinstance(passages, str):
        passages = [x.strip() for x in passages.replace(",", ";").split(";") if x.strip()]
    passages = list(passages or [])
    noms = {p.designation for p in e.porteurs}
    if inconnus := [x for x in passages if x not in noms]:
        raise ErreurDepot(msg("refus.routage.trace.porteur", porteur=inconnus[0], liste=", ".join(sorted(noms)) or "—"))
    points_, noms_, courbes_ = lire_dessin(points) if points not in (None, "", []) else ([], [], [])
    if points_ and (passages or fige):
        raise ErreurDepot(msg("refus.routage.trace.dessin", cle=cle))
    depart, arrivee = lire_direction(aligne_depart), lire_direction(aligne_arrivee)
    if (depart or arrivee) and not points_:
        raise ErreurDepot(msg("refus.routage.trace.bout_sans_dessin", cle=cle))
    par_nom = {p.designation: p for p in e.porteurs}
    for p, n in zip(points_, noms_, strict=True):
        if n is not None and n not in par_nom:
            raise ErreurDepot(msg("refus.routage.trace.porteur", porteur=n, liste=", ".join(sorted(noms)) or "—"))
        if n is not None and not sur_porteur(tuple(p), par_nom[n]):  # type: ignore[arg-type]
            raise ErreurDepot(msg("refus.routage.trace.hors_porteur", porteur=n, x=Nombre(p[0]), y=Nombre(p[1]), z=Nombre(p[2])))
    points = porteurs_ = None
    if points_:  # mémorisés `[x, y, z]`, ou `[x, y, z, {tension, angle, aligne, ancrage}]`
        points, porteurs_ = [], noms_
        for p, n, c in zip(points_, noms_, courbes_, strict=True):
            o: dict[str, Any] = {}
            if c is not None:
                o.update(tension=c[0], angle=c[1])
                if len(c) > 2:
                    o["aligne"] = c[2]
            if n is not None:
                o["ancrage"] = [list(par_nom[n].p0), list(par_nom[n].p1)]
            points.append([*p, o] if o else list(p))
        for rang, nom, v in ((0, "aligne_depart", depart), (-1, "aligne_arrivee", arrivee)):
            if v:  # bout raccordé aligné sur une arête : dans les options du premier (dernier) point
                p = points[rang]
                points[rang] = [*p[:3], {**(p[3] if len(p) > 3 else {}), nom: v}]
    if fige:
        r, perime = etat(session, page)
        liste = [*(r.fils if r else []), *({**c, "cle": f"cable:{c['cle']}"} for c in ((r.cables or []) if r else []))]
        f = next((x for x in liste if x["cle"] == cle), None)
        if r is None or perime or f is None or f["statut"] != "route":
            raise ErreurDepot(msg("refus.routage.trace.fige", cle=cle))
        points, porteurs_ = f["points"], [x for x in (f["chemin"] or "").split(";") if x]
    t = next((x for x in _traces(session, page) if x.cle == cle), None)
    if not passages and not fige and not points_:
        if t is not None:
            session.delete(t)
            session.flush()
        return None
    if t is None:
        t = TraceRoutage(projet_id=page.projet_id, lieu_id=page.lieu_id, cle=cle)
        session.add(t)
    t.passages, t.fige, t.points, t.porteurs = passages, bool(fige), points, porteurs_
    t.modifie_le = maintenant()
    session.flush()
    return t


def effacer_trace(session: Session, page: Page, cle: str) -> bool:
    """Retire le tracé imposé d'une connexion ou d'un câble du lieu ; rend s'il y en avait un."""
    _page_implantation(page)
    cle = cle.strip()
    t = next((x for x in _traces(session, page) if x.cle in (cle, f"cable:{cle}")), None)
    if t is None:
        return False
    session.delete(t)
    session.flush()
    return True


def lire_traces(session: Session, page: Page) -> list[dict[str, Any]]:
    """Tracés imposés du lieu de montage de la page (API, éditeur, ligne de commande)."""
    _page_implantation(page)
    return [{"cle": t.cle, "passages": list(t.passages or []), "fige": bool(t.fige), "porteurs": t.porteurs,
             "cable": t.cle.startswith("cable:"), "dessine": not t.fige and bool(t.points),
             **({"points": [list(xyz(p)) for p in t.points]} if not t.fige and t.points else {}),
             **({"courbes": c} if not t.fige and t.points and (c := _courbes_affichees(t.points)) else {}),
             **({k: v for k, v in zip(("aligne_depart", "aligne_arrivee"), bouts_alignes(t.points)) if v}
                if not t.fige else {})}
            for t in _traces(session, page)]


def _ecart_longueur(session: Session, projet: Projet, x: dict[str, Any], lieu_id=None) -> list[Constat]:
    """Longueur saisie à la main d'un câble routé, différente de sa longueur routée (au décimètre) : trop court
    (avertissement) ou différente (info). Câble par plusieurs lieux : toutes ses parties routées, sinon rien."""
    from tableau.db.depot_cables import lire_longueur

    ap = next((a for a in projet.appareils if str(a.id) == x["appareil"]), None)
    if ap is None or ap.proprietes.get("longueur_routee"):
        return []
    saisie = lire_longueur(ap.proprietes.get("longueur"))
    if saisie is None:
        return []
    parties = None
    if len(entrees_du_cable(ap)) > 1:
        parties, complet = parties_du_cable(session, projet, x, lieu_id)
        if not complet:
            return []
    routee = longueur_proposee(x, parties, longueur_reseau(session, projet, x))
    if abs(saisie - routee) < 0.1 - 1e-9:
        return []
    if saisie < routee:
        return [avertissement("implantation.longueur_cable", msg("implantation.longueur_cable.court", cable=x["repere"],
                                                                  saisie=Nombre(saisie), routee=Nombre(routee)), ap.repere)]
    return [info("implantation.longueur_cable", msg("implantation.longueur_cable", cable=x["repere"], saisie=Nombre(saisie),
                                                    routee=Nombre(routee)), ap.repere)]


def valeur_liste(gabarit: str, langue: str | None) -> str:
    """Valeur d'une colonne de la liste des fils routés (`routage.liste.trace.dessine`…) dans la langue du projet,
    comme les autres textes d'un rapport (« gezeichnet », « drawn » ; pas le français codé en dur)."""
    return msg(gabarit).texte(langue)


def _genre_trace(t: dict[str, Any] | None, langue: str | None = None) -> str | None:
    """Tracé imposé d'un fil, pour la liste des fils routés : dessiné, figé, imposé par ses porteurs, ou aucun."""
    if not t:
        return None
    return valeur_liste("routage.liste.trace.dessine" if t.get("dessine") else "routage.liste.trace.fige" if t.get("fige")
                        else "routage.liste.trace.impose", langue)


def _raccordement(f: dict[str, Any], langue: str | None) -> str | None:
    """Forme de raccordement d'un fil routé, pour la liste des fils routés : en diagonale ou orthogonal."""
    if not f.get("raccordement") and f["statut"] != "route":
        return None
    return valeur_liste("routage.liste.raccordement.diagonal" if f.get("raccordement") == "diagonal"
                        else "routage.liste.raccordement.orthogonal", langue)


def etat_fil(perime: bool, statut: str, langue: str | None) -> str:
    """État d'un fil dans un rapport (routage périmé, routé, non routable), dans la langue du projet."""
    return valeur_liste("routage.liste.etat.perime" if perime else "routage.liste.etat.route" if statut == "route"
                        else "routage.liste.etat.non_routable", langue)


def _point(designation: str | None, appareil: str | None) -> str | None:
    """Point de raccordement d'un bout (`13` de `-K1:13`)."""
    if not designation:
        return None
    if appareil and designation.startswith(appareil):
        return designation[len(appareil):].lstrip(":") or None
    return designation.rpartition(":")[2] or None


def remplir(gabarit: str, champs: dict[str, Any]) -> str:
    """Gabarit à champs `{nom}` (`{{`, `}}` : accolades) ; un champ absent ou vide s'écrit vide."""
    import re

    def un(mo: re.Match) -> str:
        if mo.group(1) is None:
            return mo.group(0)[0]
        v = champs.get(mo.group(1))
        return "" if v is None else f"{v:g}" if isinstance(v, float) else str(v)

    return re.sub(r"\{\{|\}\}|\{([^{}]*)\}", un, gabarit).strip()


def reperes_fil(ligne: dict[str, Any], reperes) -> dict[str, str | None]:
    """Textes de repérage d'un fil (`repere_de`, `repere_vers`, `repere_milieu`) selon `reperes` (`ReperesFil` du
    standard ou d'une machine de fils) ; un texte vide vaut `None`."""
    return {f"repere_{k}": remplir(getattr(reperes, k), ligne) or None for k in ("de", "vers", "milieu")}


def lignes_fils(session: Session, projet: Projet, garde, langue: str, defaut: str | None, couleur, sc=None) -> list[dict[str, Any]]:
    """Collection `fils_routes` (liste des fils routés, pour la confection des fils) : un fil par connexion des lieux
    de montage routés, dans le filtre de structure (un bout au moins), avec ses textes de repérage
    (`routage.reperes` du standard)."""
    from tableau.db.depot_projets import moteur_projet

    reperes = moteur_projet(projet).standard.routage.reperes
    sortie = []
    for r, page, perime in routages_du_projet(session, projet, sc):
        lieu = page.lieu.texte if page.lieu else None
        for f in r.fils:
            if not (garde(f.get("de_appareil")) or garde(f.get("vers_appareil"))):
                continue
            sortie.append({**{k: f.get(k) for k in ("numero", "de", "vers", "potentiel", "couleur", "section", "diametre",
                                                     "longueur", "longueur_reseau", "reserve_de", "reserve_vers", "chemin",
                                                     "embout", "statut")},
                           "rang": len(sortie) + 1, "lieu": lieu, "couleur_libelle": couleur(f["couleur"]),
                           "longueur_m": round(f["longueur"] / 1000, 3) if f["longueur"] else None,
                           "raccordement": _raccordement(f, langue),
                           "plages": ";".join(f.get("plages") or []) or None,
                           "trace": _genre_trace(f.get("trace"), langue),
                           "route": f["statut"] == "route", "perime": perime,
                           "etat": etat_fil(perime, f["statut"], langue),
                           "de_appareil": f.get("de_appareil"), "vers_appareil": f.get("vers_appareil"),
                           "de_point": _point(f.get("de"), f.get("de_appareil")),
                           "vers_point": _point(f.get("vers"), f.get("vers_appareil"))})
            sortie[-1].update(reperes_fil(sortie[-1], reperes))
    return sortie


__all__ = ["COULEURS_FIL", "DIAMETRES", "Porteur", "calculer", "calculer_tout", "diametre_cable", "longueur_m", "longueur_proposee",
           "proposer_longueur", "cle_connexion", "controler_reseau", "controler_routage", "courbures", "effacer_trace",
           "imposer_trace", "lire_dessin", "lire_points", "lire_traces", "options_point", "suivre_porteur", "sur_porteur",
           "traces_du_lieu", "xyz",
           "couleur_fil", "diagonal", "diametre", "etat_fil", "valeur_liste", "entrees", "longueur_plage", "reglages_memorises", "etat", "fils_par_connexion", "jonctions", "lignes_fils", "lire", "porteurs", "remplir", "reperes_fil",
           "pour_scene", "reglages", "router", "router_de_nouveau", "routages_du_projet"]
