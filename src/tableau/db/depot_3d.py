"""Pro Panel, étape 1 : modèle 3D de l'armoire tiré de l'implantation 2D, comme le montage 3D d'EPLAN Pro Panel.

Il n'y a pas de saisie 3D séparée : le modèle se **calcule** à la demande depuis les pages d'implantation d'un lieu
de montage (`+S01`), comme EPLAN montre en 3D ce qui est posé sur la plaque, les rails et la porte.

**Repère** (mm réels) : `x` vers la droite, `y` vers le haut, `z` vers l'avant (la porte) ; origine au coin arrière
bas gauche de l'armoire, vue de face. C'est aussi le repère de glTF (y vers le haut, z vers l'observateur).

- **Vue de face** (`vue` face) : l'armoire (première de la page, sinon l'encombrement de ce qui est posé) donne
  l'origine ; sa largeur et sa hauteur sont celles de la page, sa **profondeur** celle de son article (sinon la
  largeur de l'armoire d'une vue de côté du lieu, sinon `PROFONDEUR_ARMOIRE`, signalée `profondeur_supposee`).
  Parois de `PAROI` mm. La plaque de montage est contre le fond (`z` = `PAROI`), épaisse de la profondeur de son
  article (`EPAISSEUR_PLAQUE` sans article) ; sa face avant est la **surface de montage**.
- Rails et goulottes sont posés sur la plaque sous leur centre (sinon contre le fond), profonds de la profondeur
  de leur article (7,5 mm pour un rail, 60 mm pour une goulotte sans article) ; un accessoire de rail est posé sur
  son rail.
- Un **appareil** est un pavé aux dimensions de son article : encombrement posé de face (rotation comprise) ×
  profondeur de l'article. Il est posé sur son rail (au-dessus du profil), sinon sur la plaque sous son centre ;
  la **profondeur de montage** de l'article (`dimensions.profondeur_montage`, l'Einbautiefe d'EPLAN,
  `ARTICLE_INSTALLATION_DEPTH`) l'enfonce d'autant dans ce qui le porte (0 par défaut, comme EPLAN).
- **Vue de porte** : la porte (objet `porte`, sinon l'armoire de la page, sinon l'encombrement) recouvre la face de
  l'armoire ; ses appareils entrent dans l'armoire depuis la face avant de la porte de leur profondeur de montage,
  de toute leur profondeur s'ils n'en ont pas (un appareil de porte est d'abord derrière la porte). La porte tourne
  autour de sa charnière (`proprietes.charniere` de l'objet porte : `gauche`, défaut, ou `droite`).
- **Vues de côté** : elles ne construisent rien ; elles sont contrôlées contre le modèle (`implantation.vue_cote`),
  sauf les **entrées de câble** (objet `entree_cable` ou découpe) qui y sont posées : sur la paroi, à la profondeur et
  à la hauteur lues sur la vue (un câble vers le terrain peut entrer par une paroi).
  Côté gauche : l'observateur est à gauche de l'armoire, l'avant (la porte) est à droite du dessin ; côté droit :
  l'avant est à gauche. Les positions se lisent depuis l'armoire de la vue de côté.

**Contrôles** (catalogue `tableau.regles`, vérifiables en ligne : le lieu de montage d'une page touchée suffit) :

- `implantation.collision` : deux objets (appareils, rails, goulottes, accessoires) qui s'interpénètrent en 3D,
  hors des cas que le contrôle 2D signale déjà sur la même page (`implantation.chevauchement`), d'un appareil sur son
  propre rail et de deux goulottes qui se raccordent ;
- `implantation.profondeur` : objet de la plaque plus profond que l'armoire porte fermée (face intérieure de la
  porte), ou que la profondeur de montage maximale de la plaque (`dimensions.profondeur_utile` de son article,
  `ARTICLE_PANELDEPTH` d'EPLAN) ;
- `implantation.porte` : appareil de porte qui heurte, porte fermée, un objet de la plaque ou la plaque ;
- `implantation.vue_cote` : appareil placé sur une vue de côté à une position (profondeur, hauteur) qui n'est pas
  celle que donne la face.

**Chemins de routage** (Pro Panel, étape 2) : un objet `chemin` de la vue de face est un segment 3D du réseau de
routage des fils, à `z` mm (`proprietes.z`, `Z_CHEMIN` par défaut) devant la surface de montage sous son centre au
début et `z2` à la fin ; il ne construit aucun pavé (ni collision ni nomenclature). Le routage des fils est dans
`tableau.db.depot_routage` ; la scène porte les fils routés mémorisés. Une **plage de routage** (objet `plage`, le
« Verlegebereich » d'EPLAN) est un pavé du réseau, de `z` à `z2` (derrière la surface de montage par défaut) : sans
pavé solide non plus (ni collision ni nomenclature).

**Usinages** (Pro Panel, étape 3, `tableau.db.depot_usinage`) : la scène porte les usinages des pièces (trous, découpes)
posés sur la face extérieure de la plaque, de la porte et des parois, pour la visionneuse.

**Dégagements de montage** : un appareil porte dans la scène ses dégagements (`degagements` : haut, bas, gauche,
droite, mm, rotation comprise), que la visionneuse montre à la demande en volume transparent autour de son pavé, comme
le bouton « Einbauabstände » de la vue 3D d'EPLAN Pro Panel.

**Modèles 3D d'article** (Pro Panel, étape 4, comme les macros 3D d'article d'EPLAN) : un appareil, une borne, un
appareil de porte ou un accessoire dont l'article a un `modele_3d` (`tableau.bibliotheque.modeles_3d`) porte dans la
scène la matrice qui pose le fichier sur son pavé (`modele`) ; la visionneuse et l'export glTF montrent le modèle, mais
le **pavé reste l'objet** du modèle 3D : collisions, profondeurs, porte et sélection se calculent sur la boîte de
l'article (ses dimensions), pas sur le maillage : le crochet du modèle d'un appareil clipsé, qui dépasse derrière son
pavé dans le profil de son rail (`modeles_3d.appui_rail`), n'est pas une collision. Rails, goulottes, plaques et
armoire restent des pavés (ils sont coupés
à longueur). Exports : glTF `tableau.exports.gltf`, STEP `tableau.exports.step` (boîtes).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import Constat, Nombre, avertissement, msg
from tableau.db.bibliotheque import Article
from tableau.db.depot import ErreurDepot
from tableau.db.depot_implantation import (
    JEU_BARRES_DEFAUT,
    VUES_COTE,
    Z_ARRIERE,
    Z_CHEMIN,
    _dedans,
    profondeurs_plage,
    article_de,
    degagements_effectifs,
    nom_objet,
    nom_vue,
    pages_implantation,
    repere_place,
    vue,
)
from tableau.db.schemas import AccessoireImplantation, ObjetImplantation, Page, PlacementImplantation

PAROI = 1.5
"""Épaisseur des parois de l'armoire (tôle, mm)."""
EPAISSEUR_PORTE = 2.0
EPAISSEUR_PLAQUE = 3.0
"""Plaque de montage sans article (ou dont l'article n'a pas de profondeur plausible pour une plaque)."""
PROFONDEUR_ARMOIRE = 400.0
"""Armoire dont ni l'article ni une vue de côté ne donnent la profondeur."""
PROFONDEUR_DEFAUT = {"rail": 7.5, "goulotte": 60.0, "accessoire": 30.0, "appareil": 50.0, "support_barres": 50.0}
"""Profondeur (mm) d'un objet sans article ou dont l'article n'a pas de profondeur."""
OUVERTURE_PORTE = 110.0
"""Angle d'ouverture de la porte (degrés), pour la visionneuse et l'export porte ouverte."""
TOLERANCE_3D = 0.05
TOLERANCE_COTE = 1.0
"""Écart admis (mm) entre la position d'un appareil sur une vue de côté et celle que donne la face."""

COULEURS = {
    "armoire": "#c9cdc8", "porte": "#c9cdc8", "plaque": "#d9d3be", "rail": "#a5aaae", "goulotte": "#878d93",
    "accessoire": "#4b5057", "appareil": "#3c7cc8", "borne": "#e2a23a", "appareil_porte": "#2e9c5e", "chemin": "#7d3cc8",
    "passage": "#d07a1c", "plage": "#2f8f9d", "barre": "#c8752d", "support_barres": "#e3e1da",
}
"""Couleur par type d'objet (sRGB), partagée par la visionneuse et l'export glTF ; l'armoire est translucide."""
CONTENANTS = ("armoire", "porte", "plaque")


@dataclass
class Element:
    """Pavé du modèle 3D : coin (`x`, `y`, `z`) le plus près de l'origine, `largeur` (x) × `hauteur` (y) ×
    `profondeur` (z), porte fermée."""

    id: str
    type: str
    nom: str
    page: Page | None
    x: float
    y: float
    z: float
    largeur: float
    hauteur: float
    profondeur: float
    porte: bool = False
    """Monté sur la porte : tourne avec elle."""
    objet: Any = None
    fonction: str | None = None
    rang: int | None = None
    article: str | None = None
    rail: str | None = None
    supposee: bool = False
    """Profondeur supposée (l'article n'en donne pas)."""
    modele: dict[str, Any] | None = None
    """Modèle 3D de l'article (`Article.modele_3d`), affiché à la place du pavé (Pro Panel, étape 4)."""
    rotation: int = 0
    """Rotation de l'implantation (0, 90, 180, 270, sens trigonométrique vu de face), pour poser le modèle 3D."""
    degagements: dict[str, float] | None = None
    """Dégagements de montage d'un appareil (`haut` : vers y croissant, `bas`, `gauche`, `droite`, mm), rotation
    comprise : la visionneuse les montre en volume transparent autour du pavé (sur sa profondeur). Affichage seulement :
    le contrôle `implantation.degagement` se fait sur la page."""

    @property
    def x1(self) -> float:
        return self.x + self.largeur

    @property
    def y1(self) -> float:
        return self.y + self.hauteur

    @property
    def z1(self) -> float:
        return self.z + self.profondeur

    @property
    def cle(self) -> str | None:
        return f"{self.fonction}:{self.rang}" if self.fonction else None


@dataclass
class Chemin3D:
    """Chemin de routage (segment 3D du réseau de routage des fils), du début `p0` à la fin `p1` (mm)."""

    id: str
    nom: str
    page: Page
    objet: ObjetImplantation
    p0: tuple[float, float, float]
    p1: tuple[float, float, float]
    section_utile: float | None = None


@dataclass
class Passage3D:
    """Passage de câblage (Verdrahtungsdurchbruch d'EPLAN) : ouverture `largeur` × `hauteur` (vue de face) centrée en
    (`x`, `y`), traversée de `z` (côté avant) à `z2` (côté arrière), mm. Posé à la main (objet `passage`) ou porté par
    le gabarit de perçage d'un article (découpe `passage: true`)."""

    id: str
    nom: str
    page: Page
    x: float
    y: float
    largeur: float
    hauteur: float
    z: float
    z2: float
    capacite: float
    longueur_supplementaire: float | None = None
    """Longueur ajoutée à chaque fil qui le traverse ; None : celle du standard (`routage.longueur_passage`)."""
    objet: Any = None
    source: str | None = None
    """Passage d'un gabarit : repère de l'appareil ou désignation du profilé qui le porte."""


@dataclass
class Plage3D:
    """Plage de routage (Verlegebereich d'EPLAN) : pavé du réseau de routage, `x0`…`x1`, `y0`…`y1` (vue de face) et
    `z0`…`z1` en profondeur (mm, repère du modèle)."""

    id: str
    nom: str
    page: Page
    x0: float
    y0: float
    x1: float
    y1: float
    z0: float
    z1: float
    objet: Any = None


@dataclass
class Modele3D:
    page: Page
    pages: list[Page]
    elements: list[Element] = field(default_factory=list)
    armoire: Element | None = None
    porte: Element | None = None
    charniere: str = "gauche"
    surfaces: dict[str, float] = field(default_factory=dict)
    """Face avant de chaque plaque (id → z)."""
    chemins: list[Chemin3D] = field(default_factory=list)
    """Chemins de routage des vues de face."""
    passages: list[Passage3D] = field(default_factory=list)
    """Passages de câblage des vues de face (posés, ou portés par un gabarit de perçage)."""
    plages: list[Plage3D] = field(default_factory=list)
    """Plages de routage des vues de face."""
    entrees: dict[str, tuple[float, float, float]] = field(default_factory=dict)
    """Entrées de câble (objets `entree_cable` et découpes) : désignation → centre (mm) ; d'une vue de face, à la surface
    de montage (+ `z` de l'objet) ; d'une vue de côté, sur la face intérieure de la paroi gauche ou droite. Un câble
    vers le terrain y entre dans l'armoire (`tableau.db.depot_routage`)."""


def _r(v: float) -> float:
    return round(float(v), 2)


def _degagements(q: PlacementImplantation) -> dict[str, float] | None:
    """Dégagements de montage d'un appareil placé vus de face (rotation comprise) ; None sans dégagement."""
    d = degagements_effectifs(q)
    return d if any(d.values()) else None


def _passages_gabarits(page: Page) -> list:
    """Usinages des gabarits de perçage marqués `passage` sur une vue de face (page, mm réels) : appareils placés
    (aussi sur un rail : le passage est dans l'article lui-même), rails et goulottes (répétés le long de la barre)."""
    from tableau.db.depot_usinage import usinages_placement, usinages_profile

    sortie = []
    for o in sorted(page.objets_implantation, key=lambda o: o.designation):
        if o.type in ("rail", "goulotte") and o.article is not None and (o.article.percage or {}).get("usinages"):
            sortie += [u for u in usinages_profile(o) if u.passage]
    for q in sorted(page.placements_implantation, key=lambda q: (q.y, q.x)):
        art = article_de(q.fonction, q.rang_article or 0)
        if art is not None and (art.percage or {}).get("usinages"):
            sortie += [u for u in usinages_placement(q) if u.passage]
    return sortie


def _dims(article: Article | None) -> dict[str, Any]:
    return (article.dimensions or {}) if article is not None else {}


def _modele(article: Article | None) -> dict[str, Any] | None:
    m = article.modele_3d if article is not None else None
    return m if m and m.get("empreinte") and m.get("boite") else None


def _profondeur(article: Article | None, type_: str) -> tuple[float, bool]:
    p = _dims(article).get("profondeur")
    return (float(p), False) if p else (PROFONDEUR_DEFAUT[type_], True)


def pages_du_lieu(session: Session, page: Page) -> list[Page]:
    """Pages d'implantation du lieu de montage de la page (toutes celles sans lieu si elle n'en a pas). Une lecture :
    ni verrou ni révision figée n'empêchent de voir le modèle."""
    if page.type != "implantation":
        raise ErreurDepot(msg("refus.3d.pages_du_lieu", nom_page=_nom_page(page), type=page.type))
    return [p for p in pages_implantation(session, page.projet) if p.lieu_id == page.lieu_id]


def _par_designation(page: Page, types: tuple[str, ...]) -> ObjetImplantation | None:
    return next((o for o in sorted(page.objets_implantation, key=lambda o: o.designation) if o.type in types), None)


def _cadre(page: Page, types: tuple[str, ...]) -> tuple[float, float] | None:
    """Origine du repère 3D sur la page : coin bas gauche du premier objet des types donnés (l'armoire de face, la
    porte), sinon de l'encombrement de tout ce qui y est posé ; None si la page est vide."""
    ref = _par_designation(page, types)
    if ref is not None:
        return ref.x, ref.y + ref.hauteur
    boites = [*page.objets_implantation, *page.placements_implantation, *page.accessoires_implantation]
    if not boites:
        return None
    return min(b.x for b in boites), max(b.y + b.hauteur for b in boites)


def _profondeur_armoire(pages: list[Page], armoire: ObjetImplantation) -> tuple[float, bool]:
    p = _dims(armoire.article).get("profondeur")
    if p:
        return float(p), False
    for pg in pages:
        if vue(pg) in VUES_COTE and (a := _par_designation(pg, ("armoire",))) is not None:
            return a.largeur, False
    return PROFONDEUR_ARMOIRE, True


def construire(session: Session, page: Page) -> Modele3D:
    """Modèle 3D du lieu de montage de la page d'implantation (toute vue de ce lieu donne le même modèle)."""
    pages = pages_du_lieu(session, page)
    m = Modele3D(page=page, pages=pages)
    faces = [p for p in pages if vue(p) == "face"]
    armoire = next((a for p in faces if (a := _par_designation(p, ("armoire",))) is not None), None)
    profondeur, supposee = _profondeur_armoire(pages, armoire) if armoire is not None else (PROFONDEUR_ARMOIRE, True)
    fond = PAROI if armoire is not None else 0.0
    if armoire is not None:
        m.armoire = Element(str(armoire.id), "armoire", armoire.designation, armoire.page, 0, 0, 0, armoire.largeur,
                            armoire.hauteur, profondeur, objet=armoire,
                            article=armoire.article.cle if armoire.article else None, supposee=supposee)
        m.elements.append(m.armoire)
    for p in faces:
        cadre = _cadre(p, ("armoire",))
        if cadre is None:
            continue
        cx, cy = cadre

        def pave(o, type_: str, z: float, prof: float, **kw) -> Element:
            return Element(str(o.id), type_, kw.pop("nom", None) or o.designation, p, _r(o.x - cx), _r(cy - o.y - o.hauteur),
                           _r(z), o.largeur, o.hauteur, _r(prof), objet=o, **kw)

        plaques = [o for o in sorted(p.objets_implantation, key=lambda o: o.designation) if o.type == "plaque"]
        for o in plaques:
            ep = _dims(o.article).get("profondeur")
            ep = float(ep) if ep and float(ep) <= 20 else EPAISSEUR_PLAQUE
            e = pave(o, "plaque", fond, ep, article=o.article.cle if o.article else None)
            m.elements.append(e)
            m.surfaces[e.id] = e.z1

        def surface(o) -> float:
            centre = (o.x + o.largeur / 2, o.y + o.hauteur / 2)
            for pl in plaques:
                if pl.x <= centre[0] <= pl.x + pl.largeur and pl.y <= centre[1] <= pl.y + pl.hauteur:
                    return m.surfaces[str(pl.id)]
            return fond

        rails: dict[str, Element] = {}
        for o in sorted(p.objets_implantation, key=lambda o: o.designation):
            if o.type in ("rail", "goulotte"):
                prof, sup = _profondeur(o.article, o.type)
                e = pave(o, o.type, surface(o), prof, article=o.article.cle if o.article else None, supposee=sup)
                m.elements.append(e)
                rails[e.id] = e
            elif o.type == "jeu_barres":
                # Jeu de barres : ses supports sur la surface de montage, une barre par pôle affleurant leur face avant ;
                # les appareils se posent sur les barres (plus la profondeur de leur adaptateur).
                from tableau.db.depot_barres import article_support, rectangles_barres, rectangles_supports
                from tableau.schemas.rendu import POLES_BARRES

                base = surface(o)
                support = article_support(session, o)
                prof_s = float(_dims(support).get("profondeur") or PROFONDEUR_DEFAUT["support_barres"])
                ep = float((o.proprietes or {}).get("barre_epaisseur") or JEU_BARRES_DEFAUT["barre_epaisseur"])
                cle = o.article.cle if o.article else None
                for k, (bx, by, bw, bh) in enumerate(rectangles_barres(o)):
                    e = Element(str(o.id) if k == 0 else f"{o.id}:p{k + 1}", "barre", o.designation if k == 0 else f"{o.designation} {POLES_BARRES[k]}",
                                p, _r(bx - cx), _r(cy - by - bh), _r(base + max(prof_s - ep, 0.0)), bw, bh, _r(ep), objet=o, article=cle)
                    m.elements.append(e)
                    rails.setdefault(str(o.id), e)
                for k, (sx, sy, sw, sh) in enumerate(rectangles_supports(o)):
                    m.elements.append(Element(f"{o.id}:s{k + 1}", "support_barres", f"{o.designation} S{k + 1}", p, _r(sx - cx),
                                              _r(cy - sy - sh), _r(base), sw, sh, _r(prof_s), objet=o,
                                              article=support.cle if support is not None else None, supposee=support is None))
        for o in sorted(p.objets_implantation, key=lambda o: o.designation):
            if o.type == "chemin":
                props = o.proprietes or {}
                base = surface(o)
                z0 = base + float(props.get("z", Z_CHEMIN))
                z1 = base + float(props["z2"]) if props.get("z2") is not None else z0
                x, y = o.x - cx, cy - o.y - o.hauteur
                if o.horizontal:  # du bout gauche au bout droit, sur l'axe
                    a, b = (x, y + o.hauteur / 2), (x + o.largeur, y + o.hauteur / 2)
                else:  # du bout haut (début vu de face) au bout bas
                    a, b = (x + o.largeur / 2, y + o.hauteur), (x + o.largeur / 2, y)
                m.chemins.append(Chemin3D(str(o.id), o.designation, p, o, (_r(a[0]), _r(a[1]), _r(z0)), (_r(b[0]), _r(b[1]), _r(z1)),
                                          float(props["section_utile"]) if props.get("section_utile") else None))
        for o in sorted(p.objets_implantation, key=lambda o: o.designation):
            if o.type == "passage":
                props = o.proprietes or {}
                base = surface(o)
                m.passages.append(Passage3D(
                    str(o.id), o.designation, p, _r(o.x + o.largeur / 2 - cx), _r(cy - o.y - o.hauteur / 2), o.largeur,
                    o.hauteur, _r(base + float(props.get("z", Z_CHEMIN))), _r(base + float(props.get("z2", -Z_ARRIERE))),
                    float(props.get("capacite") or round(o.largeur * o.hauteur, 1)),
                    float(props["longueur_supplementaire"]) if props.get("longueur_supplementaire") is not None else None, o))
        for o in sorted(p.objets_implantation, key=lambda o: o.designation):
            if o.type == "plage":  # plage de routage (Verlegebereich) : pavé du réseau, de `z` à `z2`
                base = surface(o)
                za, zb = profondeurs_plage(o.proprietes)
                m.plages.append(Plage3D(str(o.id), o.designation, p, _r(o.x - cx), _r(cy - o.y - o.hauteur), _r(o.x + o.largeur - cx),
                                        _r(cy - o.y), _r(base + min(za, zb)), _r(base + max(za, zb)), o))
        for u in _passages_gabarits(p):  # découpes `passage: true` des gabarits de perçage (peigne de câblage…)
            dx, dy = u.demi
            ux, uy = u.x, u.y
            base = next((m.surfaces[str(pl.id)] for pl in plaques
                         if pl.x <= ux <= pl.x + pl.largeur and pl.y <= uy <= pl.y + pl.hauteur), fond)
            m.passages.append(Passage3D(f"{u.objet}:{u.numero_gabarit}", f"{u.source}/{u.numero_gabarit}", p, _r(ux - cx),
                                        _r(cy - uy), _r(2 * dx), _r(2 * dy), _r(base + Z_CHEMIN), _r(base - Z_ARRIERE),
                                        round(4 * dx * dy if not u.rond else math.pi * dx * dx, 1), None, None, u.source))
        for o in sorted(p.objets_implantation, key=lambda o: o.designation):
            if o.type in ("entree_cable", "decoupe"):
                z = surface(o) + float((o.proprietes or {}).get("z") or 0)
                m.entrees[o.designation] = (_r(o.x + o.largeur / 2 - cx), _r(cy - o.y - o.hauteur / 2), _r(z))
        for a in sorted(p.accessoires_implantation, key=lambda a: a.designation):
            r = rails.get(str(a.rail_id))
            prof, sup = _profondeur(a.article, "accessoire")
            m.elements.append(pave(a, "accessoire", r.z1 if r else surface(a), prof, nom=nom_objet(a),
                                   article=a.article.cle if a.article else None, rail=r.nom if r else None, supposee=sup,
                                   modele=_modele(a.article)))
        for q in sorted(p.placements_implantation, key=lambda q: (q.y, q.x)):
            art = article_de(q.fonction, q.rang_article or 0)
            prof, sup = _profondeur(art, "appareil")
            enfonce = float(_dims(art).get("profondeur_montage") or 0)
            r = rails.get(str(q.rail_id)) if q.rail_id else None
            base = r.z1 if r is not None else surface(q)
            if r is not None and r.type == "barre" and q.adaptateur is not None:  # sur son adaptateur de jeu de barres
                base += float(_dims(q.adaptateur).get("profondeur") or 0)
            m.elements.append(pave(q, "borne" if q.fonction.type == "borne" else "appareil", base - enfonce, prof,
                                   nom=repere_place(q), fonction=str(q.fonction_id), rang=q.rang_article or 0,
                                   article=art.cle if art else None, rail=r.nom if r else None, supposee=sup,
                                   modele=_modele(art), rotation=int(q.rotation or 0), degagements=_degagements(q)))
    # Entrées de câble d'une vue de côté : sur la paroi gauche ou droite (face intérieure), à la profondeur et à la hauteur
    # lues depuis l'armoire de la vue de côté, comme une entrée de câble posée sur une paroi dans EPLAN Pro Panel.
    if armoire is not None:
        for p in (p for p in pages if vue(p) in VUES_COTE):
            a = _par_designation(p, ("armoire",))
            if a is None:
                continue
            for o in sorted(p.objets_implantation, key=lambda o: o.designation):
                if o.type in ("entree_cable", "decoupe") and o.designation not in m.entrees:
                    u = o.x + o.largeur / 2 - a.x
                    z = u if vue(p) == "gauche" else a.largeur - u
                    x = PAROI if vue(p) == "gauche" else armoire.largeur - PAROI
                    m.entrees[o.designation] = (_r(x), _r(a.y + a.hauteur - o.y - o.hauteur / 2), _r(z))
    # Porte : la face de l'armoire ; ses appareils entrent dans l'armoire depuis sa face avant.
    largeur = armoire.largeur if armoire is not None else None
    hauteur = armoire.hauteur if armoire is not None else None
    for p in (p for p in pages if vue(p) == "porte"):
        objet_porte = _par_designation(p, ("porte",))
        if objet_porte is not None and m.porte is None:
            m.charniere = "droite" if (objet_porte.proprietes or {}).get("charniere") == "droite" else "gauche"
            largeur, hauteur = largeur or objet_porte.largeur, hauteur or objet_porte.hauteur
            m.porte = Element(str(objet_porte.id), "porte", objet_porte.designation, p, 0, 0,
                              _r(profondeur - EPAISSEUR_PORTE), largeur, hauteur, EPAISSEUR_PORTE, porte=True, objet=objet_porte)
        cadre = _cadre(p, ("porte", "armoire"))
        if cadre is None:
            continue
        cx, cy = cadre
        for q in sorted(p.placements_implantation, key=lambda q: (q.y, q.x)):
            art = article_de(q.fonction, q.rang_article or 0)
            prof, sup = _profondeur(art, "appareil")
            dedans = _dims(art).get("profondeur_montage")
            dedans = float(dedans) if dedans is not None else prof
            m.elements.append(Element(str(q.id), "appareil_porte", repere_place(q), p, _r(q.x - cx), _r(cy - q.y - q.hauteur),
                                      _r(profondeur - dedans), q.largeur, q.hauteur, _r(prof), porte=True, objet=q,
                                      fonction=str(q.fonction_id), rang=q.rang_article or 0,
                                      article=art.cle if art else None, supposee=sup, modele=_modele(art),
                                      rotation=int(q.rotation or 0), degagements=_degagements(q)))
    if m.porte is None and armoire is not None:
        m.porte = Element(f"porte:{armoire.id}", "porte", f"{armoire.designation}", armoire.page, 0, 0,
                          _r(profondeur - EPAISSEUR_PORTE), armoire.largeur, armoire.hauteur, EPAISSEUR_PORTE, porte=True)
    if m.porte is not None:
        m.elements.insert(1 if m.armoire is not None else 0, m.porte)
    return m


# --- contrôles ------------------------------------------------------------------------------------------


def _penetration(a: Element, b: Element) -> tuple[float, float, float] | None:
    """Recouvrement (x, y, z) de deux pavés, None s'ils ne font que se toucher."""
    dx = min(a.x1, b.x1) - max(a.x, b.x)
    dy = min(a.y1, b.y1) - max(a.y, b.y)
    dz = min(a.z1, b.z1) - max(a.z, b.z)
    return (dx, dy, dz) if dx > TOLERANCE_3D and dy > TOLERANCE_3D and dz > TOLERANCE_3D else None


_POSES_2D = (PlacementImplantation, AccessoireImplantation)


def _vu_en_2d(a: Element, b: Element) -> bool:
    """Paire que le contrôle 2D de la page signale déjà (`implantation.chevauchement`), appareil sur son rail, ou deux
    goulottes (raccord d'angle ou en T : elles se croisent sur le dessin, comme dans EPLAN)."""
    if a.type == b.type == "goulotte":
        return True
    if a.objet is not None and a.objet is b.objet:  # barres et supports d'un même jeu de barres
        return True
    if a.page is b.page and a.page is not None:
        poses = isinstance(a.objet, _POSES_2D), isinstance(b.objet, _POSES_2D)
        if all(poses):
            return True
        goulotte = any(e.type == "goulotte" for e in (a, b))
        if goulotte and any(poses):
            return True
    for e, r in ((a, b), (b, a)):
        if r.type in ("rail", "barre") and e.rail == r.nom and e.page is r.page:
            return True
    return False


def _nom_page(page: Page | None) -> str | None:
    from tableau.db.depot_schemas import nom_page

    return nom_page(page) if page is not None else None


def _mm(v: float) -> Nombre:
    """Millimètres d'un message, au dixième (`Nombre` : au séparateur décimal de la langue à l'affichage)."""
    return Nombre(round(v, 1))


def controles(m: Modele3D) -> list[tuple[Constat, list[str]]]:
    """Contrôles 3D du modèle, chacun avec les éléments en cause (pour la visionneuse)."""
    sortie: list[tuple[Constat, list[str]]] = []
    plaque_cote = [e for e in m.elements if not e.porte and e.type not in CONTENANTS]
    porte_cote = [e for e in m.elements if e.type == "appareil_porte"]
    # Deux objets qui s'interpénètrent (balayage le long de x).
    tries = sorted([*plaque_cote, *porte_cote], key=lambda e: e.x)
    for i, a in enumerate(tries):
        for b in tries[i + 1:]:
            if b.x >= a.x1 - TOLERANCE_3D:
                break
            if a.porte != b.porte or _vu_en_2d(a, b):
                continue
            if (p := _penetration(a, b)) is not None:
                sortie.append((avertissement("implantation.collision", msg("implantation.collision",
                                                                           nom=a.nom, nom2=b.nom, mm=_mm(p[2])), _nom_page(a.page)), [a.id, b.id]))
    # Plus profond que l'armoire porte fermée, ou que la profondeur de montage maximale de la plaque.
    if m.armoire is not None:
        limite = m.armoire.profondeur - EPAISSEUR_PORTE
        for e in plaque_cote:
            if e.z1 > limite + TOLERANCE_3D:
                sortie.append((avertissement("implantation.profondeur", msg("implantation.profondeur.mm_profondeur",
                                                                            nom=e.nom, mm=_mm(e.z1), nom2=m.armoire.nom, mm2=_mm(limite)),
                                             _nom_page(e.page)), [e.id]))
    for pl in (e for e in m.elements if e.type == "plaque"):
        utile = _dims(pl.objet.article).get("profondeur_utile") if pl.objet is not None else None
        if not utile:
            continue
        for e in plaque_cote:
            if e.page is pl.page and _dedans(e.objet, pl.objet) and e.z1 - pl.z1 > float(utile) + TOLERANCE_3D:
                sortie.append((avertissement("implantation.profondeur", msg("implantation.profondeur.mm_devant",
                                                                            nom=e.nom, mm=_mm(e.z1 - pl.z1), nom2=pl.nom, mm2=_mm(float(utile))),
                                             _nom_page(e.page)), [e.id, pl.id]))
    # Appareil de porte qui heurte la plaque ou ce qui y est posé, porte fermée.
    cibles = [*plaque_cote, *(e for e in m.elements if e.type == "plaque")]
    for d in porte_cote:
        for e in cibles:
            if (p := _penetration(d, e)) is not None:
                cle = "implantation.porte.plaque" if e.type == "plaque" else "implantation.porte"
                sortie.append((avertissement("implantation.porte", msg(cle, nom=d.nom, quoi=e.nom, mm=_mm(p[2])), _nom_page(d.page)), [d.id, e.id]))
    sortie += _controle_cotes(m)
    from tableau.db.depot_routage import controler_reseau

    sortie += controler_reseau(m)  # chemin de routage relié à rien
    return sortie


def _controle_cotes(m: Modele3D) -> list[tuple[Constat, list[str]]]:
    """Appareil placé sur une vue de côté à une position que la face ne donne pas (profondeur, hauteur)."""
    sortie: list[tuple[Constat, list[str]]] = []
    montes = {e.cle: e for e in m.elements if e.cle}
    if m.armoire is None:
        return sortie
    for p in (p for p in m.pages if vue(p) in VUES_COTE):
        a = _par_designation(p, ("armoire",))
        if a is None:
            continue
        for q in sorted(p.placements_implantation, key=lambda q: (q.y, q.x)):
            e = montes.get(f"{q.fonction_id}:{q.rang_article or 0}")
            if e is None:
                continue
            z = q.x - a.x if vue(p) == "gauche" else a.x + a.largeur - q.x - q.largeur
            y = a.y + a.hauteur - q.y - q.hauteur
            if abs(z - e.z) > TOLERANCE_COTE or abs(y - e.y) > TOLERANCE_COTE:
                sortie.append((avertissement("implantation.vue_cote", msg("implantation.vue_cote",
                                                                          repere_place=repere_place(q), vue=nom_vue(vue(p)), mm=_mm(z), mm2=_mm(y), mm3=_mm(e.z), mm4=_mm(e.y)), _nom_page(p)), [e.id]))
    return sortie


def controler_lieu(session: Session, page: Page) -> list[Constat]:
    """Contrôles 3D du lieu de montage de la page et de ses usinages (Pro Panel, étape 3), vérifiables en ligne."""
    from tableau.db.depot_usinage import controler_lieu as controler_usinages

    return [c for c, _ids in controles(construire(session, page))] + controler_usinages(session, page)


def controler_lieux(session: Session, pages: list[Page]) -> list[Constat]:
    """Contrôles 3D des lieux de montage de ces pages d'implantation, chaque lieu une fois."""
    vus: set = set()
    c: list[Constat] = []
    for p in pages:
        cle = (p.projet_id, p.lieu_id)
        if p.type == "implantation" and cle not in vus:
            vus.add(cle)
            c += controler_lieu(session, p)
    return c


# --- scène (visionneuse, API, export) --------------------------------------------------------------------


def _modele_scene(e: Element, profil: str | None) -> dict[str, Any] | None:
    """Modèle 3D d'un élément pour la scène : fichier (URL de l'API, par empreinte), format et matrice (16 nombres
    par colonnes, mm) qui le pose sur le pavé, porte fermée."""
    if e.modele is None:
        return None
    from tableau.bibliotheque.modeles_3d import colonnes, matrice_placement

    m = matrice_placement(e.modele, (e.x, e.y, e.z, e.largeur, e.hauteur, e.profondeur), e.rotation)
    return {"empreinte": e.modele["empreinte"], "format": e.modele["format"], "fichier": e.modele.get("fichier"),
            "url": f"/profils/{profil}/modeles-3d/{e.modele['empreinte']}" if profil else None, "matrice": colonnes(m)}


def _element(e: Element, profil: str | None = None) -> dict[str, Any]:
    return {"id": e.id, "type": e.type, "nom": e.nom, "page": str(e.page.id) if e.page is not None else None,
            "nom_page": _nom_page(e.page), "x": e.x, "y": e.y, "z": e.z, "largeur": e.largeur, "hauteur": e.hauteur,
            "profondeur": e.profondeur, "porte": e.porte, "couleur": COULEURS[e.type], "fonction": e.fonction,
            "rang": e.rang, "cle": e.cle, "article": e.article, "rail": e.rail, "profondeur_supposee": e.supposee,
            "modele": _modele_scene(e, profil), "degagements": e.degagements}


def scene(session: Session, page: Page) -> dict[str, Any]:
    """Scène 3D du lieu de montage de la page (JSON) : armoire, porte, éléments, contrôles 3D."""
    from tableau.db.depot_routage import porteurs, pour_scene
    from tableau.db.depot_usinage import pour_scene as pour_scene_usinages

    m = construire(session, page)
    if not m.elements:
        raise ErreurDepot(msg("refus.3d.scene", nom_page=_nom_page(page)))
    routage, fils = pour_scene(session, page)
    a = m.armoire
    porte = None
    if m.porte is not None:
        axe_x = 0.0 if m.charniere == "gauche" else m.porte.largeur
        porte = {"id": m.porte.id, "charniere": m.charniere, "axe": [axe_x, m.porte.z + m.porte.profondeur],
                 "ouverture": OUVERTURE_PORTE}
    return {
        "page": str(page.id), "nom_page": _nom_page(page), "lieu": page.lieu.texte if page.lieu else None, "unite": "mm",
        "repere": "x vers la droite, y vers le haut, z vers l'avant (la porte) ; origine : coin arrière bas gauche de l'armoire",
        # Vue de face : `origine`, le point de la page (mm réels) où est l'origine du repère 3D (x 3D = x − ox,
        # y 3D = oy − y) : l'outil « Dessiner le tracé » de la page d'implantation y passe de la page au repère 3D.
        "pages": [{"id": str(p.id), "nom": _nom_page(p), "vue": vue(p),
                   **({"origine": list(o)} if vue(p) == "face" and (o := _cadre(p, ("armoire",))) is not None else {})}
                  for p in m.pages],
        "armoire": None if a is None else {"id": a.id, "designation": a.nom, "largeur": a.largeur, "hauteur": a.hauteur,
                                           "profondeur": a.profondeur, "paroi": PAROI, "article": a.article,
                                           "profondeur_supposee": a.supposee},
        "porte": porte, "couleurs": COULEURS,
        "elements": [_element(e, page.projet.profil.code) for e in m.elements],
        "chemins": [{"id": c.id, "nom": c.nom, "page": str(c.page.id), "de": list(c.p0), "a": list(c.p1),
                     "couleur": COULEURS["chemin"]} for c in m.chemins],
        "passages": [{"id": x.id, "nom": x.nom, "page": str(x.page.id), "centre": [x.x, x.y], "largeur": x.largeur,
                      "hauteur": x.hauteur, "z": x.z, "z2": x.z2, "capacite": x.capacite, "couleur": COULEURS["passage"]}
                     for x in m.passages],
        "plages": [{"id": x.id, "nom": x.nom, "page": str(x.page.id), "de": [x.x0, x.y0, x.z0], "a": [x.x1, x.y1, x.z1],
                    "couleur": COULEURS["plage"]} for x in m.plages],
        "routage": routage, "fils": fils,
        # Réseau de routage (axes des goulottes, chemins, passages, plages) : l'outil « Dessiner le tracé » s'y accroche.
        "porteurs": [{"nom": x.designation, "type": x.type, "de": list(x.p0), "a": list(x.p1), "demi_profil": x.demi_profil,
                      "demi_profondeur": x.demi_profondeur, **({"boite": list(x.boite)} if x.boite else {})}
                     for x in porteurs(m)],
        "usinages": pour_scene_usinages(session, page, m),
        "constats": [c.en_donnees() | {"elements": ids} for c, ids in controles(m)],
    }


def maillages(session: Session, sc: dict[str, Any]) -> dict[str, Any]:
    """Maillages des modèles 3D d'article de la scène (empreinte → `Maillage`), pour l'export glTF ; un fichier
    absent ou devenu illisible est omis (l'export garde le pavé)."""
    from sqlalchemy import select

    from tableau.bibliotheque.modeles_3d import ErreurModele3D, lire
    from tableau.db.bibliotheque import FichierModele3D

    voulus = {x["modele"]["empreinte"] for x in sc["elements"] if x.get("modele")}
    if not voulus:
        return {}
    sortie = {}
    for f in session.scalars(select(FichierModele3D).where(FichierModele3D.empreinte.in_(voulus))):
        try:
            sortie.setdefault(f.empreinte, lire(f.contenu, f.format))
        except ErreurModele3D:
            continue
    return sortie


__all__ = ["COULEURS", "Chemin3D", "Passage3D", "Plage3D", "Element", "Modele3D", "construire", "controler_lieu", "controler_lieux", "controles", "maillages",
           "pages_du_lieu", "scene"]
