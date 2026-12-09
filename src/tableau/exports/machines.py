"""Pro Panel, suite (formats machine) : **post-processeurs** des usinages pour les machines d'usinage, comme les
exports NC d'EPLAN Pro Panel (« Fertigungsdaten > Bearbeitung » : Rittal Perforex BC / LC, Steinhauer, NC DXF).

Une machine est déclarée au standard (`usinage.machines`, `tableau.standard.schema.MachineUsinage`) : format du
fichier, origine et orientation de la pièce sur la machine, unité, outils, exceptions de perçage. L'export pour une
machine :

1. applique ses **exceptions de perçage** (`tableau.db.depot_usinage.pour_machine`) ;
2. passe chaque pièce dans le **repère de la machine** (`vers_machine` : miroir, rotation, origine, décalage) ;
3. choisit l'**outil** de chaque usinage (`outils` : foret du diamètre exact, taraud du filetage, sinon la plus
   grande fraise qui passe) ; un usinage sans outil est signalé (`implantation.usinage_outil`) et omis ;
4. écrit **un fichier par pièce** (comme EPLAN : un fichier par surface de montage), une archive zip pour plusieurs.

Formats :

- `csv` : le CSV générique (`tableau.exports.usinage`), cotes dans le repère de la machine (mm) ;
- `dxf` : un DXF par pièce, calques TROUS, TARAUDAGES, DECOUPES, CONTOUR (l'export « NC DXF » d'EPLAN), dans le
  repère de la machine (mm) ;
- `gcode` : programme ISO 6983 / RS-274 (sous-ensemble commun à Fanuc, Siemens en mode ISO et LinuxCNC, d'après la
  documentation publique de LinuxCNC, *G-code reference*) : `G21`/`G20`, `G90`, `G17` ; changement d'outil
  `T… M6`, broche `S… M3` ; trous et découpes rondes au foret par le cycle `G81` (plan de retrait `R`, `G98`) ;
  taraudages par `G84` (ISO) ou `G33.1` (LinuxCNC), au pas du taraud (pas gros ISO à défaut) ; découpes
  rectangulaires (coins arrondis compris), rondes et contours libres **fraisés au centre de l'outil** (trajectoire
  décalée du rayon de la fraise, à l'intérieur, sens trigonométrique : fraisage en avalant avec `M3`) ; sous-programmes
  des exceptions par `appel_programme` (`M98 P…`) ; usinage débouchant à `epaisseur + depassement` ;
- `gabarit` : **post-processeur générique** — en-tête, une ou plusieurs lignes par type d'usinage, lignes par sommet
  d'un contour libre, pied, toutes à champs (`{x}`, `{y}`, `{diametre}`, `{outil}`…), séparateur décimal, décimales,
  fin de ligne et encodage réglables : de quoi approcher un format de machine que le noyau n'écrit pas.

Les formats propres de Rittal Perforex BC / LC (« DOS », « Windows bis 1.9x », « Windows ab 1.9x » dans EPLAN) et
de Steinhauer (`.CNC` « mit Dezimalpunkt / Dezimalkomma ») ne sont pas documentés publiquement : ils ne sont pas
écrits (rien n'est inventé) ; le DXF (que leurs logiciels relisent) ou un `gabarit` les remplacent.
"""

from __future__ import annotations

import copy
import io
import math
import re
import unicodedata
import zipfile
from dataclasses import dataclass, field
from typing import Any

from tableau.constats import Constat, avertissement, erreur, msg
from tableau.db.depot_usinage import Piece, Usinage, Usinages, pour_machine

PAS_ISO = {1.0: 0.25, 1.2: 0.25, 1.6: 0.35, 2.0: 0.4, 2.5: 0.45, 3.0: 0.5, 3.5: 0.6, 4.0: 0.7, 5.0: 0.8, 6.0: 1.0,
           8.0: 1.25, 10.0: 1.5, 12.0: 1.75, 14.0: 2.0, 16.0: 2.0, 18.0: 2.5, 20.0: 2.5, 22.0: 2.5, 24.0: 3.0}
"""Pas gros métrique ISO (ISO 261) par diamètre nominal (mm)."""
EXTENSIONS = {"csv": "csv", "dxf": "dxf", "gcode": "nc", "gabarit": "txt"}
MEDIAS = {"csv": "text/csv; charset=utf-8", "dxf": "application/dxf", "gcode": "text/plain; charset=utf-8",
          "gabarit": "text/plain; charset=utf-8"}
AVANCES = {"foret": 150.0, "taraud": None, "fraise": 300.0}
"""Avances par défaut (mm/min) d'un outil qui n'en donne pas ; le taraud avance de son pas par tour."""
VITESSE_TARAUD = 300.0
TOLERANCE = 0.05


def machine_de(projet, nom: str):
    """Machine `nom` du standard du projet (`MachineUsinage`) ; inconnue : refusée."""
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_projets import moteur_projet

    toutes = moteur_projet(projet).standard.usinage.machines
    if nom not in toutes:
        raise ErreurDepot(msg("refus.usinage.machine", machine=nom, liste=", ".join(sorted(toutes)) or "—"))
    return toutes[nom]


# --- repère de la machine ----------------------------------------------------------------------------------------


def _transformation(m, w: float, h: float):
    """Point de la pièce (coin bas gauche, mm) → repère de la machine (mm) ; et dimensions, zéro."""
    r = m.rotation
    lw, lh = (h, w) if r in (90, 270) else (w, h)
    ox, oy = {"bas_gauche": (0.0, 0.0), "haut_gauche": (0.0, lh), "bas_droite": (lw, 0.0), "haut_droite": (lw, lh),
              "centre": (lw / 2, lh / 2)}[m.origine]
    zx, zy = ox - m.decalage[0], oy - m.decalage[1]

    def t(x: float, y: float) -> tuple[float, float]:
        if m.miroir:
            x = w - x
        if r == 90:
            x, y = h - y, x
        elif r == 180:
            x, y = w - x, h - y
        elif r == 270:
            x, y = y, w - x
        return round(x - zx, 4) + 0.0, round(y - zy, 4) + 0.0

    return t, lw, lh, (zx, zy)


def vers_machine(u: Usinages, m) -> Usinages:
    """Copie des usinages dans le repère de la machine `m` : miroir, rotation, origine et décalage ; largeur et hauteur
    des découpes rectangulaires (et de la pièce) échangées par un quart de tour. Le zéro est noté (`Piece.zero`)."""
    sortie = copy.copy(u)
    sortie.pieces = []
    for pc in u.pieces:
        t, lw, lh, zero = _transformation(m, pc.largeur, pc.hauteur)
        npc = copy.copy(pc)
        npc.largeur, npc.hauteur, npc.zero = lw, lh, zero
        npc.usinages = []
        for x in pc.usinages:
            v = copy.copy(x)
            v.x, v.y = t(x.x, x.y)
            if m.rotation in (90, 270) and x.type == "decoupe_rectangulaire":
                v.largeur, v.hauteur = x.hauteur, x.largeur
            if x.points:
                v.points = [t(*p) for p in x.points]
            if x.remplace and x.remplace.get("motif") == "zone":
                v.remplace = {**x.remplace, **dict(zip(("x", "y"), t(x.remplace["x"], x.remplace["y"]), strict=True))}
            npc.usinages.append(v)
        npc.zones = []
        sortie.pieces.append(npc)
    return sortie


# --- outils ------------------------------------------------------------------------------------------------------


def _filetage(f: str | None) -> str:
    return (f or "").replace(" ", "").upper()


def pas_taraud(outil) -> float | None:
    return outil.pas or pas_filetage(outil.filetage)


def pas_filetage(filetage: str | None) -> float | None:
    """Pas d'un filetage métrique : le pas fin écrit (`M6x0,75`), sinon le pas gros ISO ; None s'il est inconnu."""
    from tableau.bibliotheque.schema import diametre_filetage

    m = re.match(r"^M\d+(?:[.,]\d+)?[X×]([\d.,]+)$", _filetage(filetage))
    if m:
        return float(m.group(1).replace(",", "."))
    try:
        return PAS_ISO.get(diametre_filetage(filetage or ""))
    except ValueError:
        return None


def diametre_noyau(filetage: str) -> float | None:
    """Trou de noyau d'un filetage métrique (DIN 13-1 : nominal − pas) : `M5` → 4,2, `M6x0,75` → 5,25 ; None si le
    filetage ou son pas est inconnu."""
    from tableau.bibliotheque.schema import diametre_filetage

    pas = pas_filetage(filetage)
    try:
        return round(diametre_filetage(filetage) - pas, 3) if pas is not None else None
    except ValueError:
        return None


@dataclass
class Operation:
    """Un usinage tel que la machine le fait : `etape` `percage` (foret, cycle de perçage), `avant_trou` (pré-perçage
    d'un taraudage), `taraudage`, `fraisage` (fraise, trajectoire au centre de l'outil), `programme` (sous-programme
    de la machine) ; `chemin` : trajectoire du centre de la fraise (mm, repère de la machine), arcs compris."""

    usinage: Usinage
    etape: str
    outil: Any = None
    diametre: float | None = None
    chemin: list[tuple] = field(default_factory=list)


def _fraise(outils, cote_max: float):
    """La plus grande fraise de diamètre strictement inférieur à `cote_max`."""
    ok = [o for o in outils if o.type == "fraise" and o.diametre < cote_max - TOLERANCE]
    return max(ok, key=lambda o: o.diametre) if ok else None


def _aire(points) -> float:
    return sum(points[i - 1][0] * points[i][1] - points[i][0] * points[i - 1][1] for i in range(len(points))) / 2


def _se_coupent(a, b, c, d) -> bool:
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    return o(a, b, c) * o(a, b, d) < -1e-9 and o(c, d, a) * o(c, d, b) < -1e-9


def decaler_contour(points: list[tuple[float, float]], d: float) -> list[tuple[float, float]] | None:
    """Trajectoire du centre d'une fraise de rayon `d` à l'intérieur d'un contour fermé simple : chaque côté décalé
    vers l'intérieur, sommets à l'intersection des côtés voisins (sens trigonométrique). None si le contour est trop
    étroit pour la fraise (un côté s'inverse, ou la trajectoire se recoupe)."""
    pts = [p for i, p in enumerate(points) if math.dist(p, points[i - 1]) > 1e-9]
    if len(pts) < 3:
        return None
    if _aire(pts) < 0:
        pts.reverse()
    n = len(pts)
    lignes = []
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        lg = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / lg, (y1 - y0) / lg
        lignes.append(((x0 - uy * d, y0 + ux * d), (ux, uy)))
    sortie = []
    for i in range(n):
        (p, u), (q, v) = lignes[i - 1], lignes[i]
        det = u[0] * v[1] - u[1] * v[0]
        if abs(det) < 1e-9:  # côtés alignés : le point décalé du sommet
            sortie.append(q)
            continue
        s = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / det
        sortie.append((p[0] + u[0] * s, p[1] + u[1] * s))
    for i in range(n):  # chaque côté garde son sens
        a, b = sortie[i], sortie[(i + 1) % n]
        if (b[0] - a[0]) * lignes[i][1][0] + (b[1] - a[1]) * lignes[i][1][1] <= TOLERANCE:
            return None
    if _aire(sortie) <= 0:
        return None
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if _se_coupent(sortie[i], sortie[(i + 1) % n], sortie[j], sortie[(j + 1) % n]):
                return None
    return [(round(x, 4) + 0.0, round(y, 4) + 0.0) for x, y in sortie]


def _chemin_rectangle(x: Usinage, rt: float) -> list[tuple]:
    """Trajectoire (sens trigonométrique) du centre d'une fraise de rayon `rt` dans une découpe rectangulaire :
    segments `("L", x, y)` et arcs `("A", x, y, i, j)` (centre relatif au point de départ de l'arc)."""
    a, b = (x.largeur or 0) / 2 - rt, (x.hauteur or 0) / 2 - rt
    rc = max((x.rayon or 0) - rt, 0.0)
    cx, cy = x.x, x.y
    if not rc:
        coins = [(cx - a, cy - b), (cx + a, cy - b), (cx + a, cy + b), (cx - a, cy + b), (cx - a, cy - b)]
        return [("L", *coins[0]), *(("L", *p) for p in coins[1:])]
    c = [("L", cx - a + rc, cy - b), ("L", cx + a - rc, cy - b), ("A", cx + a, cy - b + rc, 0.0, rc),
         ("L", cx + a, cy + b - rc), ("A", cx + a - rc, cy + b, -rc, 0.0), ("L", cx - a + rc, cy + b),
         ("A", cx - a, cy + b - rc, 0.0, -rc), ("L", cx - a, cy - b + rc), ("A", cx - a + rc, cy - b, rc, 0.0)]
    return c


def _chemin_cercle(cx: float, cy: float, r: float) -> list[tuple]:
    return [("L", cx + r, cy), ("A", cx + r, cy, -r, 0.0)]


def operations(pc: Piece, m) -> tuple[list[Operation], list[Usinage]]:
    """Opérations d'une pièce (repère de la machine) et usinages sans outil. Machine sans outils (formats `csv`,
    `dxf`, `gabarit`) : une opération par usinage, sans outil, dans l'ordre des numéros. Avec outils : les perçages
    (pré-perçages des taraudages compris), puis les fraisages, puis les taraudages, chaque fois par outil (numéro)
    puis par numéro d'usinage ; les sous-programmes à la fin."""
    ops: list[Operation] = []
    sans: list[Usinage] = []
    outils = list(m.outils)
    for x in pc.usinages:
        if x.programme:
            ops.append(Operation(x, "programme"))
            continue
        if not outils:
            ops.append(Operation(x, "fraisage" if x.type.startswith("decoupe") else
                                 ("taraudage" if x.type == "taraudage" else "percage")))
            continue
        if x.type == "taraudage":
            t = next((o for o in outils if o.type == "taraud" and _filetage(o.filetage) == _filetage(x.filetage)), None)
            if t is None:
                sans.append(x)
                continue
            if t.avant_trou:
                f = next((o for o in outils if o.type == "foret" and abs(o.diametre - t.avant_trou) <= TOLERANCE), None)
                if f is None:
                    sans.append(x)
                    continue
                ops.append(Operation(x, "avant_trou", f, f.diametre))
            ops.append(Operation(x, "taraudage", t, t.diametre))
            continue
        if x.type in ("trou", "decoupe_ronde"):
            f = next((o for o in outils if o.type == "foret" and abs(o.diametre - (x.diametre or 0)) <= TOLERANCE), None)
            if f is not None:
                ops.append(Operation(x, "percage", f, f.diametre))
                continue
            fr = _fraise(outils, x.diametre or 0)
            if fr is None:
                sans.append(x)
                continue
            ops.append(Operation(x, "fraisage", fr, fr.diametre, _chemin_cercle(x.x, x.y, (x.diametre - fr.diametre) / 2)))
            continue
        if x.type == "decoupe_rectangulaire":
            fr = _fraise(outils, min(x.largeur or 0, x.hauteur or 0))
            if fr is None:
                sans.append(x)
                continue
            ops.append(Operation(x, "fraisage", fr, fr.diametre, _chemin_rectangle(x, fr.diametre / 2)))
            continue
        # contour libre : la plus grande fraise dont la trajectoire tient dans le contour
        chemin = None
        for fr in sorted((o for o in outils if o.type == "fraise"), key=lambda o: -o.diametre):
            chemin = decaler_contour(x.points or [], fr.diametre / 2)
            if chemin:
                ops.append(Operation(x, "fraisage", fr, fr.diametre, [("L", *p) for p in [*chemin, chemin[0]]]))
                break
        if not chemin:
            sans.append(x)
    if outils:  # perçages (pré-perçages compris), puis fraisages, puis taraudages ; par outil, puis par numéro
        phase = {"avant_trou": 0, "percage": 0, "fraisage": 1, "taraudage": 2, "programme": 3}
        ops.sort(key=lambda o: (phase[o.etape], o.outil.numero if o.outil is not None else -1, o.usinage.numero))
    return ops, sans


# --- écriture ----------------------------------------------------------------------------------------------------


class Format:
    """Écriture des nombres et des lignes pour une machine : unité, décimales, séparateur décimal."""

    def __init__(self, m) -> None:
        self.m = m
        self.k = 25.4 if m.unite == "in" else 1.0

    def n(self, v: float | None, convertir: bool = True) -> str:
        if v is None:
            return ""
        v = v / self.k if convertir else v
        texte = f"{v:.{self.m.decimales}f}"
        if re.fullmatch(r"-0\.?0*", texte):
            texte = texte[1:]
        return texte.replace(".", self.m.separateur_decimal)


def _remplir(gabarit: str, champs: dict[str, str]) -> str:
    def un(mo: re.Match) -> str:
        return mo.group(0)[0] if mo.group(1) is None else champs.get(mo.group(1), "")

    return re.sub(r"\{\{|\}\}|\{([^{}]*)\}", un, gabarit)


def _champs_fichier(u: Usinages, pc: Piece, m, nom: str, rang: int, f: Format) -> dict[str, str]:
    return {"projet": u.page.projet.code, "lieu": u.page.lieu.texte if u.page.lieu else "", "piece": pc.code,
            "type_piece": pc.type, "largeur_piece": f.n(pc.largeur), "hauteur_piece": f.n(pc.hauteur),
            "epaisseur": f.n(m.epaisseur), "nombre": str(rang), "machine": nom, "unite": m.unite}


def _profondeur(x: Usinage, m) -> float:
    return -(x.profondeur if x.profondeur else m.epaisseur + m.depassement)


def _champs_usinage(op: Operation, m, f: Format) -> dict[str, str]:
    x = op.usinage
    pas = pas_taraud(op.outil) if op.outil is not None and op.outil.type == "taraud" else None
    return {"numero": str(x.numero), "type": x.type, "x": f.n(x.x), "y": f.n(x.y), "diametre": f.n(x.diametre),
            "largeur": f.n(x.largeur), "hauteur": f.n(x.hauteur), "rayon": f.n(x.rayon or (0.0 if x.type == "decoupe_rectangulaire" else None)), "filetage": x.filetage or "",
            "pas": f.n(pas), "profondeur": f.n(x.profondeur), "z": f.n(_profondeur(x, m)), "programme": x.programme or "",
            "outil": str(op.outil.numero) if op.outil is not None else "", "source": x.source,
            "sommets": "|".join(f"{f.n(px)} {f.n(py)}" for px, py in x.points) if x.points else ""}


def _gabarit(u: Usinages, pc: Piece, m, nom: str, rang: int, ops: list[Operation]) -> tuple[list[str], list[Usinage]]:
    f = Format(m)
    base = _champs_fichier(u, pc, m, nom, rang, f)
    g = m.gabarit
    lignes = [_remplir(t, base) for t in g.entete]
    omis: list[Usinage] = []
    for op in ops:
        cle = "programme" if op.etape == "programme" else op.usinage.type
        if op.etape == "avant_trou":
            cle = "trou"
        modele = g.lignes.get(cle)
        if modele is None:
            omis.append(op.usinage)
            continue
        champs = base | _champs_usinage(op, m, f)
        if op.etape == "avant_trou":
            champs |= {"type": "trou", "diametre": f.n(op.diametre), "filetage": "", "pas": ""}
        lignes += [_remplir(t, champs) for t in ([modele] if isinstance(modele, str) else modele)]
        if op.usinage.points and "sommet" in g.lignes:
            s = g.lignes["sommet"]
            for i, (px, py) in enumerate(op.usinage.points, start=1):
                lignes += [_remplir(t, champs | {"i": str(i), "sx": f.n(px), "sy": f.n(py)}) for t in ([s] if isinstance(s, str) else s)]
    lignes += [_remplir(t, base) for t in g.pied]
    return lignes, omis


TRANSLITTERATION = {"Ø": "D", "ø": "D", "⌀": "D", "×": "x", "·": ".", "°": "deg", "²": "2", "³": "3", "µ": "u",
                    "±": "+/-", "–": "-", "—": "-", "→": "->", "←": "<-", "…": "...", "«": '"', "»": '"', "’": "'",
                    "\u00df": "ss", "Æ": "AE", "æ": "ae", "Œ": "OE", "œ": "oe", "Ł": "L", "ł": "l", "Đ": "D", "đ": "d"}
"""Caractères d'un commentaire G-code sans équivalent ASCII par décomposition (NFKD) : leur transcription ASCII.
`Ø 5.5` devient `D5.5`, comme le diamètre d'un outil (`T3 foret D5.5`)."""


def ascii_gcode(texte: str) -> str:
    """Texte d'un commentaire G-code en **ASCII imprimable** seul : ISO 6983 ne définit que les caractères ISO 646
    (ASCII) et bien des commandes (Fanuc, Heidenhain en ISO, anciens Siemens) refusent un octet hors ASCII, même dans un
    commentaire. Diamètre `Ø` → `D` (collé à la cote), `×` → `x`, accents ôtés (« découpe » → « decoupe »), le reste
    sans équivalent remplacé par `?` (jamais perdu en silence)."""
    t = re.sub(r"[Øø⌀]\s*(?=\d)", "D", texte)
    t = "".join(TRANSLITTERATION.get(c, c) for c in t)
    t = "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))
    return "".join(c if " " <= c <= "~" else " " if c in "\t\r\n" else "?" for c in t)


def _commentaire(texte: str) -> str:
    """Commentaire G-code : ASCII imprimable (`ascii_gcode`), sans parenthèse."""
    return "(" + re.sub(r"[()]", " ", ascii_gcode(texte)).strip() + ")"


def _gcode(u: Usinages, pc: Piece, m, nom: str, ops: list[Operation]) -> list[str]:
    f = Format(m)
    lieu = u.page.lieu.texte if u.page.lieu else ""
    L = ["%", _commentaire(f"{u.page.projet.code}{lieu} {pc.code} {pc.largeur:g} x {pc.hauteur:g} mm - {nom}"),
         _commentaire(f"tableau gcode : origine {m.origine}, rotation {m.rotation}, miroir {'oui' if m.miroir else 'non'}"),
         ("G20" if m.unite == "in" else "G21") + " G90 G17 G40 G49 G80 G94"]
    s = f.n(m.securite)
    courant = None
    for op in ops:
        x = op.usinage
        if op.etape == "programme":
            if courant is not None:
                L += ["M5", f"G0 Z{s}"]
                courant = None
            L += [_commentaire(f"{x.numero} {x.type} {x.cote()} : programme {x.programme}"), f"G0 Z{s}",
                  f"G0 X{f.n(x.x)} Y{f.n(x.y)}", _remplir(m.appel_programme, {"programme": x.programme or "", "x": f.n(x.x), "y": f.n(x.y)})]
            continue
        o = op.outil
        if o is None:
            continue
        if courant is not o:
            if courant is not None:
                L += ["G80" if courant.type != "fraise" else "", "M5"]
            vitesse = o.vitesse or (VITESSE_TARAUD if o.type == "taraud" else None)
            L += [_commentaire(f"T{o.numero} {o.type} D{o.diametre:g}" + (f" {o.filetage}" if o.filetage else "")),
                  f"T{o.numero} M6", (f"S{vitesse:g} " if vitesse else "") + "M3", f"G0 Z{s}"]
            courant = o
        z = f.n(_profondeur(x, m) if op.etape != "avant_trou" else -(m.epaisseur + m.depassement))
        if op.etape in ("percage", "avant_trou"):
            L.append(f"G0 X{f.n(x.x)} Y{f.n(x.y)}")
            L.append(f"G98 G81 X{f.n(x.x)} Y{f.n(x.y)} Z{z} R{s} F{f.n(o.avance or AVANCES['foret'])}")
        elif op.etape == "taraudage":
            pas = pas_taraud(o) or 1.0
            L.append(f"G0 X{f.n(x.x)} Y{f.n(x.y)}")
            if m.taraudage == "G33.1":
                L += [f"G0 Z{s}", f"G33.1 Z{z} K{f.n(pas)}", f"G0 Z{s}"]
            else:
                vitesse = o.vitesse or VITESSE_TARAUD
                L.append(f"G98 G84 X{f.n(x.x)} Y{f.n(x.y)} Z{z} R{s} F{f.n(vitesse * pas)}")
        else:  # fraisage au centre de l'outil
            avance = f.n(o.avance or AVANCES["fraise"])
            L.append("G80")
            debut = op.chemin[0]
            L += [_commentaire(f"{x.numero} {x.type} {x.cote()}"), f"G0 X{f.n(debut[1])} Y{f.n(debut[2])}",
                  f"G1 Z{z} F{avance}"]
            for p in op.chemin[1:]:
                if p[0] == "L":
                    L.append(f"G1 X{f.n(p[1])} Y{f.n(p[2])} F{avance}")
                else:
                    L.append(f"G3 X{f.n(p[1])} Y{f.n(p[2])} I{f.n(p[3])} J{f.n(p[4])} F{avance}")
            L.append(f"G0 Z{s}")
    if courant is not None:
        L += ["G80" if courant.type != "fraise" else "", "M5"]
    L += [f"G0 Z{s}", "M30", "%"]
    return [x for x in L if x]


@dataclass
class Sortie:
    """Fichier(s) pour la machine : `nom`, `contenu`, `media` ; `fichiers` : nom → contenu de chaque pièce ;
    `constats` : usinages sans outil, ou que le format n'écrit pas."""

    nom: str
    contenu: bytes
    media: str
    fichiers: dict[str, bytes]
    constats: list[Constat]


def _nom_fichier(u: Usinages, pc: Piece, m, nom: str, rang: int) -> str:
    from tableau.exports.usinage import _nom

    base = _remplir(m.fichier, _champs_fichier(u, pc, m, nom, rang, Format(m)))
    return f"{_nom(base)}.{m.extension or EXTENSIONS[m.format]}"


def preparer(u: Usinages, nom: str) -> tuple[Any, Usinages]:
    """Machine du standard et usinages tels qu'elle les fait, dans son repère."""
    m = machine_de(u.page.projet, nom)
    exceptions = [e.model_dump(exclude_none=True) for e in m.exceptions]
    return m, vers_machine(pour_machine(u, nom, exceptions), m)


def exporter(u: Usinages, nom: str, piece: str | None = None) -> Sortie:
    """Fichier(s) des usinages du lieu (ou d'une pièce) pour la machine `nom` du standard : un fichier par pièce ;
    plusieurs : une archive zip."""
    from tableau.db.depot_3d import _nom_page
    from tableau.exports.usinage import exporter_csv, exporter_dxf, nom_fichier

    m, r = preparer(u, nom)
    pieces = [r.piece(piece)] if piece else r.pieces
    fichiers: dict[str, bytes] = {}
    constats: list[Constat] = []
    fin = "\r\n" if m.fin_de_ligne == "crlf" else "\n"
    for rang, pc in enumerate(pieces, start=1):
        cible = _nom_fichier(u, pc, m, nom, rang)
        if m.format == "csv":
            fichiers[cible] = exporter_csv(r, pc.code)
            continue
        if m.format == "dxf":
            fichiers[cible] = exporter_dxf(r, pc.code, m.dxf)
            continue
        ops, sans = operations(pc, m)
        for x in sans:
            constats.append(erreur("implantation.usinage_outil", msg("implantation.usinage_outil", usinage=x.decrire(),
                                   source=x.source, piece=pc.nom(), machine=nom), _nom_page(x.page)))
        if m.format == "gcode":
            lignes = _gcode(u, pc, m, nom, ops)
        else:
            lignes, omis = _gabarit(u, pc, m, nom, rang, ops)
            for x in omis:
                constats.append(avertissement("implantation.usinage_format", msg(
                    "implantation.usinage_format", usinage=x.decrire(), source=x.source, piece=pc.nom(), machine=nom),
                    _nom_page(x.page)))
        texte = fin.join(lignes) + fin
        encodage = "ascii" if m.format == "gcode" else m.encodage
        fichiers[cible] = texte.encode(encodage, errors="replace")
    if len(fichiers) == 1:
        (n, c), = fichiers.items()
        return Sortie(n, c, MEDIAS[m.format], fichiers, constats)
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as z:
        for n, c in fichiers.items():
            z.writestr(n, c)
    from tableau.exports.usinage import _nom

    return Sortie(_nom(f"{nom_fichier(u, None, 'zip')[:-4]}-{nom}") + ".zip", tampon.getvalue(), "application/zip", fichiers, constats)


def libelle(projet, nom: str, m, langue: str | None = None) -> str:
    """Nom lisible de la machine `nom` (son `libelle`) dans la langue (défaut : celle de l'interface), sinon dans
    celle du projet, sinon le premier ; sans libellé : `nom`."""
    from tableau.constats import LANGUE, dans_les_langues

    t = m.libelle
    return dans_les_langues(t, langue or LANGUE.get(), projet.langue, defaut=None) or nom


def resume(projet) -> list[dict[str, Any]]:
    """Machines du standard : nom, libellé (dans la langue de l'interface), format, extension, unité, origine, nombre
    d'outils et d'exceptions."""
    from tableau.db.depot_projets import moteur_projet

    return [{"nom": n, "libelle": libelle(projet, n, m), "format": m.format, "extension": m.extension or EXTENSIONS[m.format], "unite": m.unite,
             "origine": m.origine, "rotation": m.rotation, "miroir": m.miroir, "outils": len(m.outils),
             "exceptions": len(m.exceptions)}
            for n, m in sorted(moteur_projet(projet).standard.usinage.machines.items())]


__all__ = ["EXTENSIONS", "TRANSLITTERATION", "Operation", "Sortie", "ascii_gcode", "decaler_contour", "exporter", "libelle",
           "machine_de", "operations", "pas_taraud", "preparer", "resume", "vers_machine"]
