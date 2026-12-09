"""Pro Panel, étape 3 : usinages des pièces de l'armoire tirés des gabarits de perçage, comme la fabrication d'EPLAN
Pro Panel (Bohrbilder, NC-Daten).

Comme EPLAN (eplan.help, *Durchbrüche* d'un Bohrbild, *NC-Daten exportieren*), un article peut porter un **gabarit de
perçage** (`percage` de la bibliothèque, `tableau.bibliotheque.schema.Percage`) : trous, taraudages, découpes rondes et
rectangulaires, posés depuis le coin bas gauche de l'article vu de face. Rien n'est saisi à part : les usinages se
**calculent à la demande** depuis les pages d'implantation du lieu de montage (`+S01`) et des articles posés.

**Pièces usinées** (Bearbeitungsflächen) :

- la **plaque de montage** (objet `plaque` d'une vue de face), désignée comme elle (`P1`) ;
- la **porte** (objet `porte` de la vue de porte, `T1` ; à défaut l'armoire de la vue, `A1-porte`) ;
- les **parois** gauche et droite (armoire d'une vue de côté : `A1-gauche`, `A1-droite`), pour les découpes posées
  à la main sur ces vues (presse-étoupes, ventilation).

**Usinages d'une pièce** :

- ceux du gabarit de chaque **appareil** posé sur la pièce (vue de face : plaque sous le centre de l'usinage ; vue de
  porte : la porte), tournés avec l'appareil (rotation 90, 180, 270 dans le sens trigonométrique, comme les points
  de raccordement) ; un appareil posé **sur un rail** ne perce pas la plaque (le rail n'est pas une surface usinée),
  sauf si son gabarit dit `toujours` (« Immer erzeugen » d'EPLAN) ;
- ceux du gabarit de chaque **rail** et **goulotte** (profilé décrit couché : `x` le long de la barre depuis son
  début — le bout gauche, le bout bas d'un profilé vertical —, `y` en travers depuis le bas — la droite d'un profilé
  vertical, tourné de 90° dans le sens trigonométrique), répétés le long de la barre : le premier et le dernier à
  `bout` des extrémités, les autres **répartis régulièrement** entre eux, `pas` étant l'écart maximal (goulotte de
  400 mm, `pas` 300, `bout` 30 : 30, 200, 370) ; `repartition: fixe` garde le pas d'EPLAN (« Wiederholabstand » :
  tous les `pas` depuis le premier, puis un dernier à `bout` de la fin) ;
- les **découpes posées à la main** (objet `decoupe`, rectangulaire, ronde ou en contour libre : `proprietes.forme`) ;
  une découpe manuelle identique à un usinage de gabarit (même type, même centre, mêmes cotes, mêmes sommets) n'est
  comptée qu'une fois.

**Contour libre** (`decoupe_contour`, finitions) : polygone fermé simple, d'un gabarit (`points` depuis le point `x`,
`y` de l'usinage, tournés avec l'appareil, répétés le long d'un profilé) ou d'une découpe posée à la main ; son centre
est celui de sa boîte englobante, et les contrôles de chevauchement, de bord et de zone interdite le comptent par
cette boîte (prudent).

**Zones interdites au perçage** (Sperrflächen d'EPLAN, finitions) : rectangle posé à la main sur une pièce (objet
`zone_interdite` d'une vue de face, de porte ou de côté) ou porté par le gabarit d'un article (`percage.zones`, coin
bas gauche depuis celui de l'article, tourné avec lui ; aussi pour un appareil sur rail) ; la zone va à la pièce
sous son centre. Contrôle `implantation.usinage_zone_interdite` : un usinage qui l'entame (un usinage rond par son
cercle, les autres par leur boîte), sauf les usinages du même article que la zone (ses propres fixations).

**Repère d'une pièce** : origine au **coin bas gauche** de la pièce vue de face (de l'extérieur pour la porte, depuis
la gauche ou la droite de l'armoire pour une paroi, comme sa vue de côté), `x` vers la droite, `y` vers le haut, mm ;
c'est l'origine d'un Bohrbild d'EPLAN et la position zéro usuelle d'une machine d'usinage. Un usinage est donné par
son **centre**.

**Contrôles** (catalogue `tableau.regles`, vérifiables en ligne : le lieu de montage d'une page touchée suffit) :
`implantation.usinage_hors_piece` (usinage qui dépasse de sa pièce, ou qui ne tombe sur aucune pièce),
`implantation.usinage_chevauchement` (deux usinages d'une pièce qui se recouvrent, ou à moins de `usinage.ecart_min`
du standard), `implantation.usinage_bord` (usinage à moins de `usinage.distance_bord` du bord de sa pièce),
`implantation.usinage_zone_interdite` (usinage dans une zone interdite au perçage), `implantation.usinage_sans_gabarit`
(contrôle de montage d'EPLAN : appareil posé à même une pièce usinée, hors rail, dont l'article n'a pas de gabarit de
perçage ; information).

Exports pour la fabrication (`tableau.exports.usinage`) : plan de perçage (SVG, cotes depuis l'origine), DXF par pièce
(calques `CONTOUR`, `TROUS`, `TARAUDAGES`, `DECOUPES`), CSV générique. Les formats des machines (Rittal Perforex,
Steinhauer, Kiesling…) ne sont pas écrits par le noyau : un post-processeur les tire du CSV ou du DXF.

Sources : eplan.help, *Registerkarte Durchbrüche* (articlesgui_r_durchbrueche : types, positions depuis l'origine bas
gauche, Wiederholabstand, Endabstand, « Immer erzeugen »), *NC-Daten* (ncgui_k_start), *Bohrbild grafisch definieren*
(propanelmasterdata_h_bohrbildgrafischdefinieren : origine en bas à gauche), *Sperrflächen* (zones où le montage
et l'usinage sont interdits, définies sur l'article ou posées sur une surface de montage).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from tableau.bibliotheque.schema import diametre_filetage
from tableau.constats import Constat, Nombre, Texte, avertissement, info, msg
from tableau.db.depot_implantation import VUES_COTE, article_de, contour_decoupe, forme_decoupe, interdit_percage, repere_place, vue
from tableau.db.schemas import ObjetImplantation, Page

TYPES = ("trou", "taraudage", "decoupe_ronde", "decoupe_rectangulaire", "decoupe_contour")
CALQUES = {"trou": "TROUS", "taraudage": "TARAUDAGES", "decoupe_ronde": "DECOUPES", "decoupe_rectangulaire": "DECOUPES",
           "decoupe_contour": "DECOUPES"}
"""Calque DXF de chaque type d'usinage ; le contour de la pièce est sur `CONTOUR`."""
TYPES_PIECE = ("plaque", "porte", "paroi_gauche", "paroi_droite")
NOMS_PIECE = {"plaque": "implantation.piece.plaque", "porte": "implantation.piece.porte",
              "paroi_gauche": "implantation.piece.paroi_gauche", "paroi_droite": "implantation.piece.paroi_droite"}
"""Gabarit du nom de chaque type de pièce (catalogue des textes du contrôle)."""
NOMS_USINAGE = {"trou": "implantation.usinage.trou", "taraudage": "implantation.usinage.taraudage",
                "decoupe_ronde": "implantation.usinage.decoupe_ronde",
                "decoupe_rectangulaire": "implantation.usinage.decoupe_rectangulaire",
                "decoupe_contour": "implantation.usinage.decoupe_contour"}
TOLERANCE = 0.05


def _r(v: float) -> float:
    return round(float(v) + 0.0, 2)


def _mm(v: float) -> Nombre:
    """Millimètres d'un message, au dixième (`Nombre` : au séparateur décimal de la langue à l'affichage)."""
    return Nombre(round(v, 1))


@dataclass
class Usinage:
    """Usinage d'une pièce, par son **centre** (`x`, `y`, mm depuis le coin bas gauche de la pièce)."""

    type: str
    x: float
    y: float
    diametre: float | None = None
    largeur: float | None = None
    hauteur: float | None = None
    rayon: float | None = None
    filetage: str | None = None
    profondeur: float | None = None
    source: str = ""
    """Ce qui le demande : repère de l'appareil (`-P1`), désignation du rail, de la goulotte ou de la découpe."""
    origine: str = "gabarit"
    """`gabarit` (gabarit de perçage d'un article) ou `manuel` (découpe posée à la main)."""
    objet: str | None = None
    """Identifiant de l'objet posé qui le porte (placement, objet d'implantation)."""
    page: Page | None = None
    numero: int = 0
    """Rang dans sa pièce (1, 2…), dans l'ordre de lecture du plan : de bas en haut, puis de gauche à droite."""
    points: list[tuple[float, float]] | None = None
    """Contour libre (`decoupe_contour`) : sommets du polygone (repère de la pièce une fois posé) ; `x`, `y` est alors
    le centre de sa boîte englobante."""
    sur_page: tuple[float, float, list[tuple[float, float]] | None] | None = None
    """Centre et sommets sur la page d'implantation (mm réels, y vers le bas) : le dessin 2D de l'usinage."""
    passage: bool = False
    """Découpe d'un passage de câblage (objet `passage`, ou découpe `passage: true` d'un gabarit) : aussi un nœud du
    réseau de routage des fils."""
    numero_gabarit: int = 0
    """Rang de l'usinage parmi ceux que le gabarit de son objet demande (répétitions comprises), 1, 2…"""
    le_long: tuple[ObjetImplantation, float] | None = None
    """Usinage d'un profilé (rail, goulotte) : le profilé et la position le long de la barre (mm depuis son début)."""
    remplace: dict[str, Any] | None = None
    """Usinage de remplacement : découpe de remplacement d'un profilé hors d'une zone interdite (`motif` `zone`, `zone`,
    position d'origine `x`, `y`), ou exception de perçage d'une machine (`motif` `machine`, `machine`, usinage
    d'origine `type`, `cote`)."""
    programme: str | None = None
    """Exception de perçage « NC-Programmersatz » d'EPLAN : sous-programme de la machine qui fait l'usinage."""

    @property
    def rond(self) -> bool:
        return self.type not in ("decoupe_rectangulaire", "decoupe_contour")

    @property
    def demi(self) -> tuple[float, float]:
        if self.points:
            xs, ys = [p[0] for p in self.points], [p[1] for p in self.points]
            return (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2
        if self.rond:
            r = (self.diametre or 0) / 2
            return r, r
        return (self.largeur or 0) / 2, (self.hauteur or 0) / 2

    @property
    def boite(self) -> tuple[float, float, float, float]:
        dx, dy = self.demi
        return self.x - dx, self.y - dy, self.x + dx, self.y + dy

    def placer(self, pc: Piece) -> None:
        """Usinage relevé sur la page (mm réels de la page) → repère de la pièce ; garde la position sur la page."""
        self.sur_page = (self.x, self.y, list(self.points) if self.points else None)
        self.x, self.y = pc.locale(self.x, self.y)
        if self.remplace and self.remplace.get("motif") == "zone":
            self.remplace = {**self.remplace, **dict(zip(("x", "y"), pc.locale(self.remplace["x"], self.remplace["y"]), strict=True))}
        if self.points:
            self.points = [pc.locale(*p) for p in self.points]

    def cote(self) -> str:
        """Cote courte : `Ø 22.5`, `M4`, `92 × 92`, `120 × 80` (boîte d'un contour libre)."""
        if self.type == "decoupe_contour":
            dx, dy = self.demi
            return f"{_r(2 * dx):g} × {_r(2 * dy):g}"
        if self.type == "taraudage":
            return self.filetage or f"Ø {self.diametre:g}"
        if self.rond:
            return f"Ø {self.diametre:g}"
        return f"{self.largeur:g} × {self.hauteur:g}" + (f" R{self.rayon:g}" if self.rayon else "")

    def cote_message(self) -> Texte | str:
        """La cote courte (`cote`) en paramètre de message : ses nombres au séparateur décimal de la langue à
        l'affichage (« Ø 5,5 » en français), le texte source (clé du message) inchangé (« Ø 5.5 »)."""
        if self.type == "decoupe_contour":
            dx, dy = self.demi
            return msg("usinage.cote.taille", l=Nombre(_r(2 * dx)), h=Nombre(_r(2 * dy)))
        if self.type == "taraudage" and self.filetage:
            return self.filetage
        if self.rond or self.type == "taraudage":
            return msg("usinage.cote.diametre", d=Nombre(self.diametre))
        if self.rayon:
            return msg("usinage.cote.taille_rayon", l=Nombre(self.largeur), h=Nombre(self.hauteur), r=Nombre(self.rayon))
        return msg("usinage.cote.taille", l=Nombre(self.largeur), h=Nombre(self.hauteur))

    def decrire(self) -> Texte:
        return msg(NOMS_USINAGE[self.type], cote=self.cote_message())

    def en_donnees(self) -> dict[str, Any]:
        return {"numero": self.numero, "type": self.type, "calque": CALQUES[self.type], "x": self.x, "y": self.y,
                "diametre": self.diametre, "largeur": self.largeur, "hauteur": self.hauteur, "rayon": self.rayon,
                "filetage": self.filetage, "profondeur": self.profondeur, "cote": self.cote(), "source": self.source,
                "origine": self.origine, "objet": self.objet,
                "points": [list(p) for p in self.points] if self.points else None,
                **({"passage": True} if self.passage else {}),
                **({"remplace": self.remplace} if self.remplace else {}),
                **({"programme": self.programme} if self.programme else {})}


@dataclass
class Zone:
    """Zone interdite au perçage (Sperrfläche d'EPLAN) : rectangle (`x0`, `y0`)–(`x1`, `y1`), mm, repère de la pièce
    une fois posée (sur la page avant)."""

    x0: float
    y0: float
    x1: float
    y1: float
    source: str = ""
    """Ce qui la pose : repère de l'appareil (gabarit) ou désignation de la zone posée à la main (`Z1`)."""
    origine: str = "manuel"
    objet: str | None = None
    page: Page | None = None
    nom: str | None = None
    sur_page: tuple[float, float, float, float] | None = None

    def placer(self, pc: Piece) -> None:
        self.sur_page = (self.x0, self.y0, self.x1, self.y1)
        (ax, ay), (bx, by) = pc.locale(self.x0, self.y0), pc.locale(self.x1, self.y1)
        self.x0, self.y0, self.x1, self.y1 = min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)

    @property
    def centre(self) -> tuple[float, float]:
        return (self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2

    def en_donnees(self) -> dict[str, Any]:
        return {"x": self.x0, "y": self.y0, "largeur": _r(self.x1 - self.x0), "hauteur": _r(self.y1 - self.y0),
                "source": self.source, "origine": self.origine, "objet": self.objet, "nom": self.nom}


@dataclass
class Piece:
    """Pièce usinée : plaque de montage, porte ou paroi, rectangle `largeur` × `hauteur` dont le coin haut gauche est
    (`x`, `y`) sur sa page (mm réels)."""

    code: str
    type: str
    designation: str
    page: Page
    x: float
    y: float
    largeur: float
    hauteur: float
    objet: ObjetImplantation | None = None
    usinages: list[Usinage] = field(default_factory=list)
    zones: list[Zone] = field(default_factory=list)
    """Zones interdites au perçage posées sur la pièce (à la main, ou par le gabarit d'un article)."""
    zero: tuple[float, float] = (0.0, 0.0)
    """Position du zéro dans le repère de la pièce (exports pour une machine : origine et décalage de la machine,
    `tableau.exports.machines`) : le contour va de `-zero` à `(largeur, hauteur) - zero`."""

    def nom(self) -> Texte:
        return msg(NOMS_PIECE[self.type], designation=self.designation)

    def contient(self, cx: float, cy: float) -> bool:
        return (self.x - TOLERANCE <= cx <= self.x + self.largeur + TOLERANCE
                and self.y - TOLERANCE <= cy <= self.y + self.hauteur + TOLERANCE)

    def locale(self, cx: float, cy: float) -> tuple[float, float]:
        """Point de la page (mm réels, y vers le bas) → repère de la pièce (coin bas gauche, y vers le haut)."""
        return _r(cx - self.x), _r(self.y + self.hauteur - cy)


@dataclass
class Usinages:
    """Usinages d'un lieu de montage : pièces et leurs usinages, usinages qui ne tombent sur aucune pièce."""

    page: Page
    pages: list[Page]
    pieces: list[Piece] = field(default_factory=list)
    orphelins: list[Usinage] = field(default_factory=list)
    """Usinages (page, mm réels de la page : `x`, `y`) qui ne tombent sur aucune pièce."""
    reglage: dict[str, float] = field(default_factory=dict)
    sans_gabarit: list[tuple[Any, Piece]] = field(default_factory=list)
    """Appareils placés à même une pièce usinée (pas sur un rail) dont l'article n'a pas de gabarit de perçage
    (contrôle de montage d'EPLAN, `implantation.usinage_sans_gabarit`)."""

    def piece(self, code: str) -> Piece:
        from tableau.db.depot import ErreurDepot

        p = next((p for p in self.pieces if p.code == code), None)
        if p is None:
            raise ErreurDepot(msg("refus.usinage.piece", code=code, valeur=', '.join(x.code for x in self.pieces) or msg("refus.commun.aucune_piece")))
        return p


def reglages(projet) -> dict[str, float]:
    """Réglages du standard (`usinage`) : distance minimale au bord, écart minimal entre usinages."""
    from tableau.db.depot_projets import moteur_projet

    u = moteur_projet(projet).standard.usinage
    return {"distance_bord": float(u.distance_bord), "ecart_min": float(u.ecart_min)}


def machines(projet) -> dict[str, list[dict[str, Any]]]:
    """Exceptions de perçage du standard par machine (`usinage.machines`, les « Bohrausnahmen » d'un format d'export
    d'EPLAN)."""
    from tableau.db.depot_projets import moteur_projet

    return {nom: [e.model_dump(exclude_none=True) for e in liste]
            for nom, m in moteur_projet(projet).standard.usinage.machines.items() for liste in [m.exceptions]}


def _correspond(u: Usinage, e: dict[str, Any]) -> bool:
    """L'usinage est celui que l'exception remplace : même type et mêmes cotes (celles que l'exception donne)."""
    if u.type != e["type"]:
        return False
    for k in ("diametre", "largeur", "hauteur", "rayon"):
        if e.get(k) is not None and abs((getattr(u, k) or 0) - float(e[k])) > TOLERANCE:
            return False
    return not (e.get("filetage") and (u.filetage or "").replace(" ", "").upper() != e["filetage"].replace(" ", "").upper())


def pour_machine(r: Usinages, machine: str | None, exceptions: list[dict[str, Any]] | None = None) -> Usinages:
    """Usinages du lieu tels que la machine les fait : chaque usinage qu'une **exception de perçage** de la machine
    vise (`usinage.machines` du standard : type et cotes d'origine) est remplacé par l'usinage de remplacement
    (`par` : type et cotes) ou confié à un **sous-programme** de la machine (`programme`, le « NC-Programmersatz »
    d'EPLAN : la géométrie reste, le fichier nomme le programme). Le remplacement est noté (`remplace`). Rend une
    copie ; `machine` vide : tel quel. Machine inconnue : refusé. `exceptions` : celles-ci plutôt que celles du
    standard."""
    import copy

    from tableau.db.depot import ErreurDepot

    if not machine:
        return r
    if exceptions is None:
        toutes = machines(r.page.projet)
        if machine not in toutes:
            raise ErreurDepot(msg("refus.usinage.machine", machine=machine, liste=", ".join(sorted(toutes)) or "—"))
        exceptions = toutes[machine]
    sortie = copy.copy(r)
    sortie.pieces = []
    for pc in r.pieces:
        npc = copy.copy(pc)
        npc.usinages = []
        for u in pc.usinages:
            e = next((e for e in exceptions if _correspond(u, e)), None)
            if e is None:
                npc.usinages.append(u)
                continue
            avant = {"motif": "machine", "machine": machine, "type": u.type, "cote": u.cote()}
            if u.remplace:  # découpe de remplacement d'un profilé, elle-même remplacée par la machine : gardée dite
                avant["avant"] = u.remplace
            par = e.get("par") or {}
            if e.get("programme"):
                v = Usinage(**{**u.__dict__, "remplace": avant, "programme": str(e["programme"])})
            else:
                t = par.get("type", u.type)
                d = {"diametre": None, "largeur": None, "hauteur": None, "rayon": None, "filetage": None, "points": None}
                d.update({k: par[k] for k in ("diametre", "largeur", "hauteur", "rayon", "filetage") if par.get(k) is not None})
                if t == "taraudage" and not d["diametre"] and d["filetage"]:
                    d["diametre"] = diametre_filetage(d["filetage"])
                v = Usinage(**{**u.__dict__, **d, "type": t, "remplace": avant})
            npc.usinages.append(v)
        sortie.pieces.append(npc)
    return sortie


# --- gabarits -------------------------------------------------------------------------------------------


def _tourner(du: float, dv: float, rotation: int) -> tuple[float, float]:
    """Décalage (du, dv) depuis le centre, vu de face (y vers le haut), tourné dans le sens trigonométrique."""
    return {0: (du, dv), 90: (-dv, du), 180: (-du, -dv), 270: (dv, -du)}[rotation % 360]


def _le_long(longueur: float, pas: float, bout: float, repartition: str = "reparti") -> list[float]:
    """Positions le long d'un profilé : la première à `bout` du début, la dernière à `bout` de la fin.

    `reparti` (défaut) : les autres entre elles à intervalles égaux, `pas` étant l'écart maximal — 400 mm, `pas` 300,
    `bout` 30 : 30, 200, 370. `fixe` : tous les `pas` depuis la première (« Wiederholabstand » d'EPLAN), et la dernière
    à `bout` de la fin quand le pas n'y tombe pas — 30, 330, 370. Un profilé trop court pour deux : une au milieu."""
    etendue = longueur - 2 * bout
    if etendue <= TOLERANCE:
        return [longueur / 2]
    if repartition == "fixe":
        xs, u = [], bout
        while u <= longueur - bout + TOLERANCE:
            xs.append(u)
            u += pas
        if longueur - bout - xs[-1] > TOLERANCE:
            xs.append(longueur - bout)
        return xs
    n = max(1, math.ceil(etendue / pas - TOLERANCE / pas))
    return [_r(bout + i * etendue / n) for i in range(n + 1)]


def _usinage(g: dict[str, Any], cx: float, cy: float, tourne: bool, source: str, objet: str, page: Page,
             points: list[tuple[float, float]] | None = None) -> Usinage:
    """Usinage d'un gabarit (dict de la bibliothèque), centré en (cx, cy) sur la page ; `tourne` échange largeur et
    hauteur (rotation de 90 ou 270). Contour libre : `points`, ses sommets sur la page (le centre est celui de leur
    boîte)."""
    type_ = g["type"]
    if type_ == "decoupe_contour":
        pts = [(_r(x), _r(y)) for x, y in points or []]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return Usinage(type_, _r((min(xs) + max(xs)) / 2), _r((min(ys) + max(ys)) / 2), profondeur=g.get("profondeur"),
                       source=source, objet=objet, page=page, points=pts, passage=bool(g.get("passage")))
    largeur, hauteur = g.get("largeur"), g.get("hauteur")
    if tourne:
        largeur, hauteur = hauteur, largeur
    diametre = g.get("diametre")
    if type_ == "taraudage" and not diametre:
        diametre = diametre_filetage(g["filetage"])
    return Usinage(type_, cx, cy, diametre=diametre, largeur=largeur, hauteur=hauteur, rayon=g.get("rayon"),
                   filetage=g.get("filetage"), profondeur=g.get("profondeur"), source=source, objet=objet, page=page,
                   passage=bool(g.get("passage")))


def _gabarit(article) -> dict[str, Any] | None:
    return (article.percage or None) if article is not None else None


def usinages_placement(q) -> list[Usinage]:
    """Usinages du gabarit de l'article d'un appareil placé (page, mm réels), tournés avec lui."""
    art = article_de(q.fonction, q.rang_article or 0)
    g = _gabarit(art)
    if not g:
        return []
    dims = art.dimensions or {}
    w0, h0 = float(dims.get("largeur") or q.largeur), float(dims.get("hauteur") or q.hauteur)
    rotation = int(q.rotation or 0)
    cx, cy = q.x + q.largeur / 2, q.y + q.hauteur / 2
    sortie = []

    def page(u: float, v: float) -> tuple[float, float]:
        du, dv = _tourner(u - w0 / 2, v - h0 / 2, rotation)
        return cx + du, cy - dv

    for u in g.get("usinages") or []:
        ux, uy = float(u.get("x", 0)), float(u.get("y", 0))
        points = [page(ux + px, uy + py) for px, py in u["points"]] if u.get("points") else None
        sortie.append(_usinage(u, *page(ux, uy), rotation in (90, 270), repere_place(q), str(q.id), q.page, points))
        sortie[-1].numero_gabarit = len(sortie)
    return sortie


def zones_placement(q) -> list[Zone]:
    """Zones interdites du gabarit de l'article d'un appareil placé (page, mm réels), tournées avec lui."""
    art = article_de(q.fonction, q.rang_article or 0)
    g = _gabarit(art)
    if not g or not g.get("zones"):
        return []
    dims = art.dimensions or {}
    w0, h0 = float(dims.get("largeur") or q.largeur), float(dims.get("hauteur") or q.hauteur)
    rotation = int(q.rotation or 0)
    cx, cy = q.x + q.largeur / 2, q.y + q.hauteur / 2
    sortie = []
    for z in g["zones"]:
        coins = []
        for u, v in ((z["x"], z["y"]), (z["x"] + z["largeur"], z["y"] + z["hauteur"])):
            du, dv = _tourner(float(u) - w0 / 2, float(v) - h0 / 2, rotation)
            coins.append((cx + du, cy - dv))
        (ax, ay), (bx, by) = coins
        sortie.append(Zone(_r(min(ax, bx)), _r(min(ay, by)), _r(max(ax, bx)), _r(max(ay, by)), repere_place(q), "gabarit",
                           str(q.id), q.page, z.get("nom")))
    return sortie


def zone_objet(o: ObjetImplantation) -> Zone:
    """Zone interdite posée à la main (page, mm réels)."""
    return Zone(o.x, o.y, _r(o.x + o.largeur), _r(o.y + o.hauteur), o.designation, "manuel", str(o.id), o.page)


def usinages_profile(o: ObjetImplantation) -> list[Usinage]:
    """Usinages du gabarit de l'article d'un rail ou d'une goulotte (page, mm réels), répétés le long de la barre."""
    g = _gabarit(o.article)
    if not g:
        return []
    longueur = o.longueur
    sortie = []
    for u in g.get("usinages") or []:
        positions = (_le_long(longueur, float(u["pas"]), float(u.get("bout", 0)), u.get("repartition", "reparti"))
                     if u.get("pas") else [float(u.get("x", 0))])
        v = float(u.get("y", 0))
        for a in positions:
            def page(along: float, travers: float) -> tuple[float, float]:
                if o.horizontal:  # début à gauche, y depuis le bas
                    return o.x + along, o.y + o.hauteur - travers
                return o.x + o.largeur - travers, o.y + o.hauteur - along  # tourné de 90° : début en bas, le bas à droite

            points = [page(a + px, v + py) for px, py in u["points"]] if u.get("points") else None
            sortie.append(_usinage(u, *page(a, v), not o.horizontal, o.designation, str(o.id), o.page, points))
            sortie[-1].numero_gabarit = len(sortie)
            sortie[-1].le_long = (o, a)
    return sortie


def _entame(u: Usinage, z: tuple[float, float, float, float]) -> bool:
    """L'usinage (page, mm réels) entame le rectangle `z` (x0, y0, x1, y1 sur la page)."""
    return _dans_zone(u, Zone(*z))


def _ersatz(u: Usinage, zones: list[Zone], autres: list[Usinage]) -> Usinage:
    """Découpe de remplacement d'un usinage de profilé (le « Ersatzdurchbruch » d'EPLAN Pro Panel) : un usinage répété
    le long d'un rail ou d'une goulotte qui tombe, en tout ou en partie, dans une zone interdite au perçage de sa pièce
    est **déplacé le long de la barre**, à la position libre la plus proche juste hors de la zone (dans la barre, hors
    de toute zone, sans doubler un autre usinage du même gabarit). Sans position libre, il reste (le contrôle de zone
    le signale). Le gabarit peut l'interdire (`ersatz: false`). Positions sur la page (avant `placer`)."""
    o, a = u.le_long  # type: ignore[misc]
    rects = [z.sur_page or (z.x0, z.y0, z.x1, z.y1) for z in zones]
    en_cause = [r for r in rects if _entame(u, r)]
    if not en_cause:
        return u
    dx, dy = u.demi
    demi = dx if o.horizontal else dy

    def le_long_de(r: tuple[float, float, float, float]) -> tuple[float, float]:
        if o.horizontal:
            return r[0] - o.x, r[2] - o.x
        return o.y + o.hauteur - r[3], o.y + o.hauteur - r[1]

    candidats = sorted({round(c, 2) for r in en_cause for c in (le_long_de(r)[0] - demi - TOLERANCE * 2,
                                                                 le_long_de(r)[1] + demi + TOLERANCE * 2)},
                       key=lambda c: abs(c - a))
    for c in candidats:
        if c < demi - TOLERANCE or c > o.longueur - demi + TOLERANCE:
            continue
        decale = c - a
        ddx, ddy = (decale, 0.0) if o.horizontal else (0.0, -decale)
        v = Usinage(**{**u.__dict__, "x": _r(u.x + ddx), "y": _r(u.y + ddy),
                       "points": [(_r(px + ddx), _r(py + ddy)) for px, py in u.points] if u.points else None,
                       "le_long": (o, c)})
        if any(_entame(v, r) for r in rects):
            continue
        if any(w is not u and w.objet == u.objet and w.type == u.type and abs(w.x - v.x) <= TOLERANCE and abs(w.y - v.y) <= TOLERANCE
               for w in autres):
            continue
        zone = next(z for z, r in zip(zones, rects, strict=True) if r in en_cause)
        v.remplace = {"motif": "zone", "zone": zone.nom or zone.source, "x": u.x, "y": u.y}
        return v
    return u


def usinage_decoupe(o: ObjetImplantation) -> Usinage:
    """Découpe posée à la main (page, mm réels) ; un passage de câblage est une découpe rectangulaire de sa pièce."""
    cx, cy = o.x + o.largeur / 2, o.y + o.hauteur / 2
    if o.type == "passage":
        return Usinage("decoupe_rectangulaire", cx, cy, largeur=o.largeur, hauteur=o.hauteur, source=o.designation,
                       origine="manuel", objet=str(o.id), page=o.page, passage=True)
    if (contour := contour_decoupe(o)) is not None:
        return Usinage("decoupe_contour", _r(cx), _r(cy), source=o.designation, origine="manuel", objet=str(o.id),
                       page=o.page, points=contour)
    if forme_decoupe(o) == "ronde":
        return Usinage("decoupe_ronde", cx, cy, diametre=o.largeur, source=o.designation, origine="manuel",
                       objet=str(o.id), page=o.page)
    return Usinage("decoupe_rectangulaire", cx, cy, largeur=o.largeur, hauteur=o.hauteur, source=o.designation,
                   origine="manuel", objet=str(o.id), page=o.page)


# --- pièces et usinages d'un lieu ---------------------------------------------------------------------------


def _par_designation(page: Page, type_: str) -> ObjetImplantation | None:
    return next((o for o in sorted(page.objets_implantation, key=lambda o: o.designation) if o.type == type_), None)


def _pieces_page(page: Page, armoire_lieu: str | None) -> list[Piece]:
    v = vue(page)

    def piece(o: ObjetImplantation, code: str, type_: str, designation: str) -> Piece:
        return Piece(code, type_, designation, page, o.x, o.y, o.largeur, o.hauteur, objet=o)

    if v == "face":
        return [piece(o, o.designation, "plaque", o.designation)
                for o in sorted(page.objets_implantation, key=lambda o: o.designation) if o.type == "plaque"]
    if v == "porte":
        if (o := _par_designation(page, "porte")) is not None:
            return [piece(o, o.designation, "porte", o.designation)]
        if (a := _par_designation(page, "armoire")) is not None:
            nom = armoire_lieu or a.designation
            return [piece(a, f"{nom}-porte", "porte", nom)]
        return []
    if v in VUES_COTE and (a := _par_designation(page, "armoire")) is not None:
        nom = armoire_lieu or a.designation
        return [piece(a, f"{nom}-{v}", f"paroi_{v}", nom)]
    return []


def _identiques(a: Usinage, b: Usinage) -> bool:
    if a.points or b.points:
        if not (a.points and b.points and len(a.points) == len(b.points) and a.type == b.type):
            return False
        return any(all(math.dist(p, b.points[(i + k) % len(b.points)]) <= TOLERANCE for i, p in enumerate(a.points))
                   for k in range(len(b.points)))
    return (a.type == b.type and abs(a.x - b.x) <= TOLERANCE and abs(a.y - b.y) <= TOLERANCE
            and all(abs((getattr(a, k) or 0) - (getattr(b, k) or 0)) <= TOLERANCE for k in ("diametre", "largeur", "hauteur")))


def calculer(session: Session, page: Page) -> Usinages:
    """Pièces usinées du lieu de montage de la page d'implantation et leurs usinages (toute vue du lieu donne le même
    résultat). Une lecture : ni verrou ni révision figée n'empêchent de la faire."""
    from tableau.db.depot_3d import pages_du_lieu

    pages = pages_du_lieu(session, page)
    r = Usinages(page=page, pages=pages, reglage=reglages(page.projet))
    faces = [p for p in pages if vue(p) == "face"]
    armoire = next((a for p in faces if (a := _par_designation(p, "armoire")) is not None), None)
    armoire_lieu = armoire.designation if armoire is not None else None
    for p in sorted(pages, key=lambda p: ("face", "porte", "gauche", "droite").index(vue(p))):
        pieces = _pieces_page(p, armoire_lieu)
        r.pieces += pieces
        v = vue(p)
        demandes: list[Usinage] = []
        zones = [zone_objet(o) for o in sorted(p.objets_implantation, key=lambda o: o.designation) if interdit_percage(o)]
        if v in ("face", "porte"):  # un appareil sur rail pose aussi sa zone (la plaque derrière lui)
            for q in sorted(p.placements_implantation, key=lambda q: (q.y, q.x)):
                zones += zones_placement(q)
        for z in zones:
            pc = next((x for x in pieces if x.contient(*z.centre)), None)
            if pc is not None:
                z.placer(pc)
                pc.zones.append(z)
        if v == "face":
            for o in sorted(p.objets_implantation, key=lambda o: o.designation):
                if o.type in ("rail", "goulotte"):
                    lots = usinages_profile(o)
                    placees = [z for z in zones if z.sur_page is not None]
                    if placees and (_gabarit(o.article) or {}).get("ersatz", True):
                        lots = [_ersatz(u, placees, lots) for u in lots]
                    demandes += lots
        if v in ("face", "porte"):
            for q in sorted(p.placements_implantation, key=lambda q: (q.y, q.x)):
                art = article_de(q.fonction, q.rang_article or 0)
                g = _gabarit(art)
                if not g and q.rail_id is None and (pc := next((x for x in pieces if x.contient(q.x + q.largeur / 2,
                                                                                               q.y + q.hauteur / 2)), None)):
                    r.sans_gabarit.append((q, pc))  # posé à même la pièce, rien pour le fixer ni le découper
                if not g or (v == "face" and q.rail_id is not None and not g.get("toujours")):
                    continue  # le rail n'est pas une surface usinée (« Immer erzeugen » d'EPLAN : `toujours`)
                demandes += usinages_placement(q)
        manuelles = [usinage_decoupe(o) for o in sorted(p.objets_implantation, key=lambda o: o.designation)
                     if o.type == "decoupe" or (o.type == "passage" and v == "face")]
        for u in [*demandes, *manuelles]:
            pc = next((x for x in pieces if x.contient(u.x, u.y)), None)
            if pc is None:
                r.orphelins.append(u)
                continue
            u.placer(pc)
            if u.origine == "manuel" and (double := next((x for x in pc.usinages if x.origine == "gabarit" and _identiques(x, u)), None)):
                double.source = f"{double.source}, {u.source}"  # la découpe posée à la main est celle du gabarit
                continue
            pc.usinages.append(u)
    for pc in r.pieces:
        pc.usinages.sort(key=lambda u: (u.y, u.x, TYPES.index(u.type)))
        for i, u in enumerate(pc.usinages, 1):
            u.numero = i
    return r


# --- contrôles ----------------------------------------------------------------------------------------------


def _ecart(a: Usinage, b: Usinage) -> float:
    """Matière entre deux usinages (mm ; négatif : ils se recouvrent). Coins arrondis négligés (prudent)."""
    if a.rond and b.rond:
        return math.hypot(a.x - b.x, a.y - b.y) - a.demi[0] - b.demi[0]
    if not a.rond and not b.rond:
        ax0, ay0, ax1, ay1 = a.boite
        bx0, by0, bx1, by1 = b.boite
        dx, dy = max(ax0 - bx1, bx0 - ax1), max(ay0 - by1, by0 - ay1)
        return max(dx, dy) if dx < 0 and dy < 0 else math.hypot(max(dx, 0), max(dy, 0))
    rond, rect = (a, b) if a.rond else (b, a)
    x0, y0, x1, y1 = rect.boite
    qx, qy = max(x0 - rond.x, 0, rond.x - x1), max(y0 - rond.y, 0, rond.y - y1)
    if qx == qy == 0:  # centre dans le rectangle
        return -min(rond.x - x0, x1 - rond.x, rond.y - y0, y1 - rond.y) - rond.demi[0]
    return math.hypot(qx, qy) - rond.demi[0]


def _dans_zone(u: Usinage, z: Zone) -> bool:
    """L'usinage entame la zone interdite (au-delà de la tolérance) ; un contour libre compte par sa boîte (prudent)."""
    if u.rond:
        qx = max(z.x0 - u.x, 0, u.x - z.x1)
        qy = max(z.y0 - u.y, 0, u.y - z.y1)
        return math.hypot(qx, qy) < u.demi[0] - TOLERANCE
    x0, y0, x1, y1 = u.boite
    return min(x1, z.x1) - max(x0, z.x0) > TOLERANCE and min(y1, z.y1) - max(y0, z.y0) > TOLERANCE


def controles(r: Usinages) -> list[Constat]:
    from tableau.db.depot_3d import _nom_page

    sortie: list[Constat] = []
    bord, ecart_min = r.reglage.get("distance_bord", 0.0), r.reglage.get("ecart_min", 0.0)
    for u in r.orphelins:
        sortie.append(avertissement("implantation.usinage_hors_piece", msg("implantation.usinage_hors_piece.aucune",
                                                                           usinage=u.decrire(), source=u.source), _nom_page(u.page)))
    for q, pc in r.sans_gabarit:
        sortie.append(info("implantation.usinage_sans_gabarit", msg("implantation.usinage_sans_gabarit",
                                                                    repere_place=repere_place(q), piece=pc.nom()), _nom_page(q.page)))
    for pc in r.pieces:
        for u in pc.usinages:
            x0, y0, x1, y1 = u.boite
            marge = min(x0, y0, pc.largeur - x1, pc.hauteur - y1)
            if marge < -TOLERANCE:
                sortie.append(avertissement("implantation.usinage_hors_piece", msg(
                    "implantation.usinage_hors_piece", usinage=u.decrire(), source=u.source, piece=pc.nom()), _nom_page(u.page)))
            elif marge < bord - TOLERANCE:
                sortie.append(avertissement("implantation.usinage_bord", msg(
                    "implantation.usinage_bord", usinage=u.decrire(), source=u.source, piece=pc.nom(), mm=_mm(max(marge, 0)),
                    mm2=_mm(bord)), _nom_page(u.page)))
        for z in pc.zones:
            for u in pc.usinages:
                if z.origine == "gabarit" and u.objet == z.objet:
                    continue  # la zone d'un article n'interdit pas ses propres usinages (ses fixations)
                if _dans_zone(u, z):
                    sortie.append(avertissement("implantation.usinage_zone_interdite", msg(
                        "implantation.usinage_zone_interdite", usinage=u.decrire(), source=u.source, zone=z.source,
                        piece=pc.nom()), _nom_page(u.page)))
        tries = sorted(pc.usinages, key=lambda u: u.boite[0])
        for i, a in enumerate(tries):
            for b in tries[i + 1:]:
                if b.boite[0] > a.boite[2] + ecart_min + TOLERANCE:
                    break
                if a.objet == b.objet and a.origine == b.origine == "gabarit":
                    continue  # les usinages d'un même gabarit vont ensemble (découpe et ses trous de fixation)
                e = _ecart(a, b)
                if e < -TOLERANCE or (ecart_min > 0 and e < ecart_min - TOLERANCE):
                    sortie.append(avertissement("implantation.usinage_chevauchement", msg(
                        "implantation.usinage_chevauchement", usinage=a.decrire(), source=a.source, usinage2=b.decrire(),
                        source2=b.source, piece=pc.nom()), _nom_page(a.page)))
    return sortie


def controler_lieu(session: Session, page: Page) -> list[Constat]:
    """Contrôles des usinages du lieu de montage de la page (vérifiables en ligne)."""
    return controles(calculer(session, page))


# --- lecture (API, éditeur, rapports) --------------------------------------------------------------------------


def _piece(pc: Piece, langue: str | None = None) -> dict[str, Any]:
    from tableau.db.depot_3d import _nom_page

    compte: dict[str, int] = {}
    for u in pc.usinages:
        compte[u.type] = compte.get(u.type, 0) + 1
    return {"code": pc.code, "type": pc.type, "nom": pc.nom().texte(langue), "designation": pc.designation,
            "objet": str(pc.objet.id) if pc.objet is not None else None, "page": str(pc.page.id), "nom_page": _nom_page(pc.page),
            "vue": vue(pc.page), "largeur": pc.largeur, "hauteur": pc.hauteur,
            "article": pc.objet.article.cle if pc.objet is not None and pc.objet.article else None,
            "usinages": [u.en_donnees() for u in pc.usinages], "zones": [z.en_donnees() for z in pc.zones], "compte": compte}


def lire(session: Session, page: Page, langue: str | None = None) -> dict[str, Any]:
    """Usinages du lieu de montage de la page (JSON) : pièces avec leurs usinages, orphelins, contrôles."""
    from tableau.db.depot_3d import _nom_page

    r = calculer(session, page)
    return {"page": str(page.id), "nom_page": _nom_page(page), "lieu": page.lieu.texte if page.lieu else None, "unite": "mm",
            "repere": "origine : coin bas gauche de la pièce vue de face ; x vers la droite, y vers le haut ; centre de l'usinage",
            "reglage": r.reglage, "pieces": [_piece(pc, langue) for pc in r.pieces],
            "orphelins": [u.en_donnees() | {"nom_page": _nom_page(u.page)} for u in r.orphelins],
            "constats": [c.en_donnees() for c in controles(r)]}


def pour_scene(session: Session, page: Page, m) -> list[dict[str, Any]]:
    """Usinages posés sur le modèle 3D (visionneuse) : centre 3D sur la face extérieure de la pièce, normale."""
    r = calculer(session, page)
    sortie = []
    par_id = {e.id: e for e in m.elements}
    for pc in r.pieces:
        for u in pc.usinages:
            dx, dy = u.demi
            base = {"piece": pc.code, "type": u.type, "rond": u.rond, "diametre": u.diametre,
                    "largeur": u.largeur if u.largeur else (_r(2 * dx) if u.points else None),
                    "hauteur": u.hauteur if u.hauteur else (_r(2 * dy) if u.points else None), "numero": u.numero,
                    "source": u.source, "porte": False}
            if u.points:  # contour libre : sommets depuis le centre de sa boîte (repère de la pièce)
                base["contour"] = [[_r(px - u.x), _r(py - u.y)] for px, py in u.points]
            if pc.type == "plaque" and (e := par_id.get(str(pc.objet.id))) is not None:
                sortie.append(base | {"position": [_r(e.x + u.x), _r(e.y + u.y), _r(e.z1 + 0.3)], "normale": "z"})
            elif pc.type == "porte" and m.porte is not None:
                sortie.append(base | {"position": [_r(m.porte.x + u.x), _r(m.porte.y + u.y), _r(m.porte.z1 + 0.3)],
                                      "normale": "z", "porte": True})
            elif pc.type.startswith("paroi") and m.armoire is not None:
                a = m.armoire
                if pc.type == "paroi_gauche":  # vue de gauche : l'avant (la porte) à droite du dessin
                    sortie.append(base | {"position": [-0.3, _r(u.y), _r(u.x)], "normale": "x"})
                else:  # vue de droite : l'avant à gauche
                    sortie.append(base | {"position": [_r(a.largeur + 0.3), _r(u.y), _r(a.profondeur - u.x)], "normale": "x"})
    return sortie


def lignes(session: Session, projet, filtre: dict[str, str], langue: str | None = None) -> list[dict[str, Any]]:
    """Collection `usinages` des rapports (plan de perçage) : une ligne par usinage des pièces des lieux de montage
    dont une page d'implantation passe le filtre de structure."""
    from tableau.db.depot_3d import _nom_page
    from tableau.db.depot_implantation import pages_implantation
    from tableau.db.projets import dans_structure
    from tableau.db.traduction import langues_du_projet

    vus: set = set()
    sortie: list[dict[str, Any]] = []
    for page in pages_implantation(session, projet):
        if page.lieu_id in vus or not dans_structure(page, filtre):
            continue
        vus.add(page.lieu_id)
        r = calculer(session, page)
        lieu = page.lieu.texte if page.lieu else None
        for pc in r.pieces:
            # titre dans chaque langue du projet : le nom des pages du plan de perçage (arbre, signets, sommaire) suit
            # la langue d'affichage ou de sortie du PDF (`groupe` par langue du formulaire)
            titres = {l: f"{lieu or ''} {pc.nom().texte(l)} ({pc.largeur:g} × {pc.hauteur:g} mm)".strip()
                      for l in dict.fromkeys([*(langues_du_projet(projet) if projet is not None else []), langue or "fr"])}
            nom = pc.nom().texte(langue)
            titre = titres[langue or "fr"]
            for u in pc.usinages:
                sortie.append({**u.en_donnees(), "lieu": lieu, "piece": pc.code, "nom_piece": nom, "titre_piece": titre,
                               "titres_piece": titres,
                               "page_lieu": str(page.id),
                               "type_piece": pc.type, "largeur_piece": pc.largeur, "hauteur_piece": pc.hauteur,
                               "page": _nom_page(pc.page), "libelle": u.decrire().texte(langue),
                               "profondeur_texte": f"{u.profondeur:g}" if u.profondeur else None})
    return sortie


def pour_page(session: Session, page: Page) -> tuple[list[Usinage], list[Zone]]:
    """Usinages et zones interdites des pièces de cette page d'implantation (vue de face : plaques ; porte ; côté),
    avec leur position sur la page (`sur_page`) : le dessin 2D des usinages, comme les Bohrbilder qu'EPLAN montre en
    vue de face. Usinages qui ne tombent sur aucune pièce : dessinés aussi (le contrôle les signale)."""
    r = calculer(session, page)
    usinages = [u for pc in r.pieces if pc.page is page for u in pc.usinages]
    usinages += [u for u in r.orphelins if u.page is page]
    for u in r.orphelins:
        if u.sur_page is None:
            u.sur_page = (u.x, u.y, list(u.points) if u.points else None)
    return usinages, [z for pc in r.pieces if pc.page is page for z in pc.zones]


__all__ = ["CALQUES", "TYPES", "Piece", "Usinage", "Usinages", "Zone", "calculer", "controler_lieu", "controles", "lignes",
           "lire", "machines", "pour_machine", "pour_page", "pour_scene", "reglages", "usinage_decoupe", "usinages_placement", "usinages_profile",
           "zone_objet", "zones_placement"]
