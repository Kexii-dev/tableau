"""Implantation 2D (vue de face d'une armoire ou d'un coffret), comme dans EPLAN Electric P8.

- Une **page d'implantation** (type `implantation`) a une **échelle** (`Page.echelle` : 5 pour 1:5 ; 1:1 par
  défaut, comme EPLAN) et l'option **cotes**. On y dessine la vue de face d'un lieu de montage (`+S01`) en
  **millimètres réels**, depuis le coin haut gauche de la zone de dessin ; le rendu met à l'échelle.
- **Objets d'implantation** (`ObjetImplantation`) : armoire (ou coffret), plaque de montage, rail (Tragschiene)
  et goulotte (Kabelkanal), avec un article facultatif et une désignation dans le projet (`A1`, `P1`, `R1`,
  `G1`). Un rail ou une goulotte a une **longueur** (coupée à la demande) et une largeur de profil vue de
  face : celle donnée, sinon la hauteur de l'article (un profilé se décrit couché : `largeur` = longueur de
  la barre, `hauteur` = largeur vue de face), sinon 35 mm (rail DIN) ou 40 mm (goulotte).
- **Placement d'appareils** (« Gerät platzieren » du navigateur d'implantation d'EPLAN) : une fonction
  principale portant un article (l'appareil, ou chaque borne d'un bornier) est placée comme un rectangle aux
  dimensions de son article (`dimensions.largeur` × `dimensions.hauteur`) ; c'est une représentation de plus,
  hors autoconnecting et potentiels. Un article sans dimensions ne peut pas être placé.
- **Rotation** d'un appareil placé (0, 90, 180, 270, comme un symbole placé sur un schéma) : à 90 et 270,
  `largeur` et `hauteur` de l'article sont échangées (le placement garde l'**encombrement posé**). Sur un rail,
  l'appareil garde sa position le long du rail et se recentre dessus ; libre, il tourne autour de son centre.
- **Accrochage au rail** : un appareil que traverse l'axe d'un rail, son centre au droit du rail (ou placé sur un rail donné), est
  centré sur le rail et glisse le long ; sans position le long du rail, il se met après le dernier appareil
  du rail. Les bornes d'un bornier se placent l'une après l'autre (largeur de borne de l'article).
  Déplacer un rail déplace ses appareils et ses accessoires ; déplacer une plaque ou une armoire déplace ce qui est dessus.
  **Aligner sans écart** (`serrer`, « Lückenlos aufreihen » d'EPLAN) : ce qui occupe un rail se serre vers son début ou
  sa fin, dégagements de montage gardés.
- **Mettre à jour les dimensions** (`adopter_dimensions`, « Artikelabmessungen aktualisieren » d'EPLAN) : les placements
  reprennent les cotes actuelles de leur article (après un changement d'article ou de ses dimensions), ce que le
  contrôle `implantation.dimensions` signale.
- **Accessoires de rail** (« Zubehör » d'EPLAN) : butée d'extrémité (Endhalter), plaque d'extrémité
  (Abschlussplatte) et séparateur de bornier (Trennwand), posés sur un rail à une position, avec leur article
  et leur épaisseur le long du rail. Ils **occupent le rail** comme un appareil et comptent à la pièce dans
  la nomenclature.
- **Contrôles** : appareil placé plusieurs fois, chevauchement (appareils entre eux, appareil et goulotte,
  appareil et accessoire), appareil hors de la plaque, article sans dimensions, rail plein ou appareil (ou
  accessoire) qui dépasse du rail, appareils non placés du lieu de montage, dimensions de l'article changées
  depuis le placement (rotation comprise), appareil, accessoire ou goulotte dans les **dégagements de montage** d'un
  appareil (`implantation.degagement`).
- **Dégagements de montage** (« Einbauabstände » d'EPLAN) : ceux de l'article (`degagements` : haut, bas, gauche,
  droite), ou ceux du placement qui les remplacent (`regler_degagements`) ; ils tournent avec l'appareil, écartent la
  pose après le dernier occupant d'un rail (le plus grand des deux dégagements en regard) et se dessinent (hachure).
- **Nomenclature** : l'article d'un rail ou d'une goulotte est compté à la longueur, en mètres (comme un
  câble) ; celui d'une plaque, d'une armoire ou d'un accessoire de rail, à la pièce.
- **Un placement par article** (comme le navigateur d'implantation d'EPLAN, qui coche chaque article d'un
  appareil, puis l'appareil quand tous sont placés) : une fonction à plusieurs articles (article principal et
  articles supplémentaires) se place article par article (`PlacementImplantation.rang_article`) ; chacun a ses
  dimensions, ses contrôles (doublon, non placé, dimensions changées) et sa ligne dans la liste d'implantation.
  Un article supplémentaire sans dimensions ne se place pas et n'est pas attendu (étiquette, logiciel).
- **Vues** (`Page.vue`, comme les vues d'une armoire dans EPLAN) : face (plaque de montage, défaut), porte (vue de
  face de la porte : appareils montés en porte, objet `porte` et découpes), côtés gauche et droit. Une armoire,
  une plaque ou une porte prend les dimensions de son article dans la vue : largeur × hauteur de face et en porte,
  **profondeur** × hauteur sur un côté ; un appareil placé sur un côté aussi (vue de côté : sa profondeur). Une
  vue de côté est une représentation de plus : elle ne compte ni pour le doublon ni pour le non placé.
  Contrôles : appareil monté en porte (`fixation: porte`) placé hors de la vue de porte, ou appareil sur rail
  placé sur la porte (`implantation.vue`) ; appareil ou découpe qui dépasse de la porte, appareil qui dépasse de
  l'armoire sur un côté (`implantation.depassement`).
- **Accessoires proposés** (« Zubehörplatzierung » d'EPLAN) : un accessoire de la liste fixe d'un article qui se
  pose sur un rail (`accessoires: [{article, quantite, implantation: butee}]`) est **proposé** à la pose du rail
  (article du rail) ou d'un appareil sur un rail (articles de la fonction) ; accepté, il est posé, rattaché à sa
  source (`source_objet`, `source_fonction`) et compté avec elle dans la nomenclature (pas deux fois). Les
  butées d'un rail se posent à ses deux bouts ; les autres accessoires après l'appareil ou le dernier posé.
- **Découpes et zones interdites** (Pro Panel) : une découpe posée à la main est rectangulaire, ronde ou en **contour
  libre** (polygone fermé simple, `proprietes.points` depuis son coin haut gauche, y vers le bas) ; une **zone
  interdite au perçage** (`zone_interdite`, Sperrfläche d'EPLAN) est un rectangle sans article posé sur une pièce
  (plaque, porte, paroi) où aucun usinage ne doit tomber (`tableau.db.depot_usinage`). Ni l'une ni l'autre ne se
  fournit (nomenclature, liste des objets). Sa **portée** (`proprietes.portee`) : `percage` (défaut), `placement` (zone
  verrouillée d'EPLAN, « gesperrter Bereich » : aucun appareil ne s'y place, la pose et le déplacement sont refusés et le
  contrôle `implantation.zone_verrouillee` signale ce qui y entre autrement) ou `tout` (les deux).
- **Dimensions saisies à la pose** (dialogue « Abmessungen » d'EPLAN) : l'article sans dimensions dans la vue se place aux
  `largeur` × `hauteur` données (avant rotation) ; le placement les garde, et le contrôle des dimensions changées ne le
  vise pas (l'article n'en a toujours pas).
- **Légende d'armoire** (« Schaltschranklegende » d'EPLAN) : une plaque (ou une porte) dont la légende est réglée
  (`proprietes.legende` : `fenetre` ou `page`) numérote ses appareils placés (position 1, 2… de haut en bas puis de gauche
  à droite) ; le numéro remplace le repère sur la page. `fenetre` dessine en plus la légende de fenêtre sur la page
  (tableau position, repère, article, désignation ; position `legende_x`, `legende_y` en mm réels, à droite de la plaque
  par défaut) ; `page` la laisse au rapport (collection `legende` des rapports de schéma).
- **Passages de câblage** (Pro Panel, suite : le « Verdrahtungsdurchbruch » d'EPLAN) : rectangle d'une vue de face
  (ouverture de la plaque, d'un rail ou d'une goulotte), avec ou sans article (compté s'il en a un). C'est un nœud du
  réseau de routage (`tableau.db.depot_routage`) traversé de `z` devant la surface de montage à `z2` derrière, avec
  sa capacité et sa longueur supplémentaire (`regler_passage`), et une découpe rectangulaire de sa pièce
  (`tableau.db.depot_usinage`).
- **Plages de routage** (Pro Panel, suite : le « Verlegebereich » d'EPLAN) : rectangle sans article d'une vue de face,
  pavé de `z` à `z2` (de 10 à 50 mm derrière la surface de montage par défaut). C'est un élément du réseau de routage : relié à ce
  dont l'emprise le touche (chemin qui finit à son bord, passage de câblage, goulotte), mais pas à une plage voisine ;
  un fil y va au plus court de son entrée à sa sortie (`tableau.db.depot_routage`). Rien ne s'y fournit ni ne s'y
  usine.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import LANGUE, Constat, Nombre, avertissement, info, msg
from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.db.bibliotheque import Article
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import _article, appareil_par_repere, nom_affiche
from tableau.db.projets import Appareil, Fonction, Projet, dans_structure, structure_de, texte_structure
from tableau.db.schemas import (
    TYPES_ACCESSOIRE_IMPLANTATION,
    TYPES_OBJET_IMPLANTATION,
    VUES_IMPLANTATION,
    AccessoireImplantation,
    ObjetImplantation,
    Page,
    PlacementImplantation,
)

PREFIXES = {"armoire": "A", "plaque": "P", "rail": "R", "goulotte": "G", "porte": "T", "decoupe": "D", "chemin": "C",
            "zone_interdite": "Z", "entree_cable": "EC", "passage": "PC", "plage": "PR", "jeu_barres": "JB", "butee": "B", "plaque_extremite": "E", "separateur": "S"}
"""Préfixe de la désignation des objets d'implantation et des accessoires dans le projet (`R1`, `G2`, `B1`)."""
NOMS = {"armoire": "armoire", "plaque": "plaque de montage", "rail": "rail", "goulotte": "goulotte", "porte": "porte",
        "decoupe": "découpe", "chemin": "chemin de routage",
        "zone_interdite": "zone interdite au perçage", "entree_cable": "entrée de câble", "passage": "passage de câblage", "plage": "plage de routage", "jeu_barres": "jeu de barres", "butee": "butée d'extrémité", "plaque_extremite": "plaque d'extrémité",
        "separateur": "séparateur"}
NOMS_VUE = {"face": "face", "porte": "porte", "gauche": "côté gauche", "droite": "côté droit"}
VUES_COTE = ("gauche", "droite")
FIXATIONS_RAIL = ("rail_din_35", "rail_din_15", "rack_19")
"""Fixations d'un article qui ne se monte pas en porte (`implantation.vue`)."""
DIAMETRE_ENTREE = 20.0
"""Diamètre vu de face d'une entrée de câble sans article ni taille donnée (presse-étoupe M20)."""
PROFIL_DEFAUT = {"rail": 35.0, "goulotte": 40.0, "chemin": 6.0}
"""Largeur vue de face d'un rail (DIN 35), d'une goulotte sans article ni largeur donnée, ou du trait d'un chemin de
routage (mm)."""
LINEAIRES = ("rail", "goulotte", "chemin", "jeu_barres")
"""Objets qui ont une longueur (horizontaux ou verticaux)."""
PORTEURS = ("rail", "jeu_barres")
"""Objets qui portent des appareils placés (`PlacementImplantation.rail`) : rail, et jeu de barres (les appareils s'y
posent par un adaptateur, `tableau.db.depot_barres`)."""
JEU_BARRES_DEFAUT = {"poles": 3, "entraxe": 60.0, "barre_hauteur": 30.0, "barre_epaisseur": 10.0}
"""Jeu de barres sans réglage : système tripolaire à entraxe de 60 mm, barres plates de 30 × 10 mm."""
Z_CHEMIN = 30.0
"""Distance (mm) devant la surface de montage d'un chemin de routage sans `z` donné."""
Z_ARRIERE = 30.0
"""Passage de câblage sans `z2` donné : il traverse sa pièce jusqu'à `Z_ARRIERE` mm derrière la surface de montage."""
Z_PLAGE = (-10.0, -50.0)
"""Plage de routage sans profondeurs données : de 10 à 50 mm derrière la surface de montage (derrière la plaque, hors
de portée de ce qui est posé devant ; un passage de câblage y mène)."""
TAILLE_PASSAGE = (60.0, 40.0)
"""Passage de câblage sans article ni taille donnée : largeur × hauteur (mm)."""
EPAISSEUR_ACCESSOIRE = {"butee": 10.0, "plaque_extremite": 2.5, "separateur": 2.0}
"""Épaisseur le long du rail d'un accessoire sans article ni largeur donnée (mm)."""
ROTATIONS = (0, 90, 180, 270)
TYPES_NON_PLACABLES = ("definition_cable", "definition_bornier", "conducteur", "blindage")
"""Fonctions principales qui ne se placent pas en implantation (câble, définition de bornier)."""
TOLERANCE = 0.05


class _Inchange:
    def __repr__(self) -> str:
        return "INCHANGE"


INCHANGE: Any = _Inchange()


def _mm(v: float) -> float:
    return round(float(v), 1)


# --- page ----------------------------------------------------------------------------------------


def echelle(page: Page) -> float:
    """Dénominateur de l'échelle de la page (5 pour 1:5)."""
    return float(page.echelle or 1)


def texte_echelle(page: Page) -> str:
    e = echelle(page)
    return f"1:{e:g}" if e >= 1 else f"{1 / e:g}:1"


def lire_echelle(valeur: Any) -> float:
    """`1:5`, `5` ou 5 → 5 ; `2:1` → 0,5 (agrandissement)."""
    texte = str(valeur).strip().replace(",", ".")
    try:
        if ":" in texte:
            a, b = (float(x) for x in texte.split(":", 1))
            e = b / a
        else:
            e = float(texte)
    except (ValueError, ZeroDivisionError):
        raise ErreurDepot(msg("refus.implantation.lire_echelle.2", valeur=valeur)) from None
    if not 0.01 <= e <= 1000:
        raise ErreurDepot(msg("refus.implantation.lire_echelle", valeur=valeur))
    return e


def origine(page: Page) -> tuple[float, float]:
    """Point de la page (mm papier) où tombe l'origine des coordonnées réelles : coin haut gauche de la zone de dessin."""
    from tableau.db.depot_schemas import cadre

    c = cadre(page)
    return c.x0, c.y0


def verifier_implantation(page: Page) -> None:
    from tableau.db.depot_schemas import nom_page, verifier_schema

    verifier_schema(page)
    if page.type != "implantation":
        raise ErreurDepot(msg("refus.implantation.verifier_implantation", nom_page=nom_page(page), type=page.type))


def vue(page: Page | None) -> str:
    """Vue de la page d'implantation : face (défaut), porte, gauche, droite."""
    return (page.vue if page is not None else None) or "face"


def lire_vue(valeur: Any) -> str | None:
    """`face` (ou vide) → None, `porte`, `gauche`, `droite`."""
    v = str(valeur or "").strip().lower() or "face"
    if v not in VUES_IMPLANTATION:
        raise ErreurDepot(msg("refus.implantation.lire_vue", liste=', '.join(VUES_IMPLANTATION)))
    return None if v == "face" else v


def famille_vue(page: Page) -> str:
    """Vue qui compte pour le doublon et le non placé : `montage` (face et porte, où l'appareil est monté) ou le
    côté (une vue de côté n'est qu'une représentation de plus)."""
    v = vue(page)
    return v if v in VUES_COTE else "montage"


def regler_page(session: Session, page: Page, echelle_: Any = INCHANGE, cotes: bool | None = INCHANGE,
                vue_: Any = INCHANGE) -> None:
    """Échelle (`1:5`, `5` ; vide : 1:1), cotes et vue (face, porte, gauche, droite) d'une page d'implantation."""
    verifier_implantation(page)
    if vue_ is not INCHANGE:
        page.vue = lire_vue(vue_)
    if echelle_ is not INCHANGE:
        page.echelle = None if echelle_ in (None, "") else lire_echelle(echelle_)
        if page.echelle == 1:
            page.echelle = None
    if cotes is not INCHANGE:
        page.cotes = bool(cotes)
    session.flush()


def pages_implantation(session: Session, projet: Projet) -> list[Page]:
    from tableau.db.depot_schemas import pages

    return [p for p in pages(session, projet) if p.type == "implantation"]


# --- articles et fonctions placables -------------------------------------------------------------


def dimensions(article: Article | None, vue_: str = "face") -> tuple[float, float] | None:
    """Largeur et hauteur de l'article vues dans la vue (mm) : largeur × hauteur de face et en porte, profondeur ×
    hauteur sur un côté ; None s'il n'a pas ces dimensions."""
    d = article.dimensions if article is not None else None
    cle = "profondeur" if vue_ in VUES_COTE else "largeur"
    if not d or not d.get(cle) or not d.get("hauteur"):
        return None
    return float(d[cle]), float(d["hauteur"])


def articles_de(f: Fonction) -> list[Article]:
    """Articles de la fonction dans leur ordre : l'article principal, puis les articles supplémentaires."""
    return [af.article for af in f.articles]


def article_de(f: Fonction, rang: int = 0) -> Article | None:
    arts = articles_de(f)
    return arts[rang] if 0 <= rang < len(arts) else None


def placements_article(f: Fonction, rang: int = 0, famille: str | None = None) -> list[PlacementImplantation]:
    """Placements de l'article de rang `rang` de la fonction (dans une famille de vues : `montage` ou un côté)."""
    return [q for q in f.implantations if (q.rang_article or 0) == rang and (famille is None or famille_vue(q.page) == famille)]


def unites(f: Fonction, vue_: str = "face") -> list[tuple[int, Article]]:
    """Articles à placer de la fonction (rang, article) : l'article principal toujours (même sans dimensions : le
    contrôle le signale), un article supplémentaire s'il a des dimensions dans la vue."""
    return [(r, a) for r, a in enumerate(articles_de(f)) if r == 0 or dimensions(a, vue_) is not None]


def est_placable(f: Fonction) -> bool:
    """Fonction principale portant un article : l'appareil, une borne, une fiche, une carte d'automate."""
    return f.est_principale and bool(f.articles) and f.type not in TYPES_NON_PLACABLES


def fonctions_placables(ap: Appareil) -> list[Fonction]:
    return sorted((f for f in ap.fonctions if est_placable(f)), key=lambda f: f.ordre)


def est_bornier(ap: Appareil) -> bool:
    return any(f.type in ("borne", "definition_bornier") for f in ap.fonctions)


def appareils_du_lieu(projet: Projet, page: Page | None) -> list[Appareil]:
    """Appareils à placer sur la page : ceux de son lieu de montage (`+S01` et ses niveaux), tous si elle n'en a
    pas ; seulement ceux qui ont une fonction placable."""
    filtre = {"+": page.lieu.code} if page is not None and page.lieu is not None else {}
    return sorted((ap for ap in projet.appareils if fonctions_placables(ap) and dans_structure(ap, filtre)), key=lambda a: a.repere)


def fonction_par_repere(projet: Projet, repere: str) -> Fonction | Appareil:
    """`-K1` → l'appareil ; `-X1:3` → la borne (ou la fonction principale désignée)."""
    try:
        return appareil_par_repere(projet, repere)
    except ErreurDepot:
        if ":" not in repere:
            raise
    nom, designation = repere.rsplit(":", 1)
    ap = appareil_par_repere(projet, nom)
    f = next((f for f in fonctions_placables(ap) if f.designation == designation), None)
    if f is None:
        raise ErreurDepot(msg("refus.implantation.fonction_par_repere", repere=repere))
    return f


# --- objets d'implantation ----------------------------------------------------------------------


def _objets_du_projet(session: Session, projet: Projet) -> list[ObjetImplantation]:
    from tableau.db.depot_schemas import pages

    return [o for p in pages(session, projet) for o in p.objets_implantation]


def _accessoires_du_projet(session: Session, projet: Projet) -> list[AccessoireImplantation]:
    from tableau.db.depot_schemas import pages

    return [a for p in pages(session, projet) for a in p.accessoires_implantation]


def _designation(session: Session, projet: Projet, type_: str, voulue: str | None) -> str:
    pris = {o.designation for o in [*_objets_du_projet(session, projet), *_accessoires_du_projet(session, projet)]}
    if voulue:
        voulue = voulue.strip()
        if voulue in pris:
            raise ErreurDepot(msg("refus.implantation.designation", voulue=voulue))
        return voulue
    n = 1
    while f"{PREFIXES[type_]}{n}" in pris:
        n += 1
    return f"{PREFIXES[type_]}{n}"


def objet_par_designation(session: Session, projet: Projet, designation: str) -> ObjetImplantation | AccessoireImplantation:
    """Objet d'implantation (`R1`, `G1`) ou accessoire de rail (`B1`, `E1`, `S1`) du projet."""
    liste = [*_objets_du_projet(session, projet), *_accessoires_du_projet(session, projet)]
    o = next((o for o in liste if o.designation == designation), None)
    if o is None:
        raise ErreurDepot(msg("refus.implantation.objet_par_designation", designation=designation))
    return o


def rail_par_designation(session: Session, projet: Projet, designation: str) -> ObjetImplantation:
    """Porteur d'appareils du projet : rail (`R1`) ou jeu de barres (`JB1`)."""
    o = objet_par_designation(session, projet, designation)
    if not isinstance(o, ObjetImplantation) or o.type not in PORTEURS:
        raise ErreurDepot(msg("refus.implantation.rail_par_designation", designation=designation))
    return o


def ajouter_objet(session: Session, page: Page, type_: str, x: float, y: float, longueur: float | None = None,
                  largeur: float | None = None, hauteur: float | None = None, article: str | None = None,
                  vertical: bool = False, designation: str | None = None, forme: str | None = None,
                  points: Any = None, centrer: bool = False, longueur_auto: bool = False) -> ObjetImplantation:
    """Pose un objet d'implantation (coin haut gauche en mm réels). Armoire, plaque : `largeur` × `hauteur`,
    sinon les dimensions de l'article. Rail, goulotte : `longueur` (horizontal, ou `vertical`) et largeur de
    profil `largeur` (sinon la hauteur de l'article, sinon 35 ou 40 mm). Découpe : `forme` (`rectangulaire`, défaut,
    `ronde` : diamètre `largeur`, ou `contour` : polygone `points`, sommets depuis (`x`, `y`), y vers le bas comme la
    page). Zone interdite au perçage (Sperrfläche) : `largeur` × `hauteur`, sans article. Entrée de câble (presse-étoupe,
    plaque d'entrée : où un câble vers le terrain entre dans l'armoire) : `largeur` (diamètre, 20 mm par défaut) ou les
    dimensions de son article. Pose assistée (Pro Panel) : `centrer` (plaque…) cliquée dans une armoire s'y centre, (`x`,
    `y`) étant le point cliqué ; `longueur_auto` (rail, goulotte, chemin sans `longueur`) : jusqu'au bord opposé de la
    surface de montage ou au premier profilé rencontré (`longueur_libre`)."""
    if forme is not None and type_ != "decoupe":
        raise ErreurDepot(msg("refus.implantation.ajouter_objet"))
    if type_ == "zone_interdite" and article:
        raise ErreurDepot(msg("refus.implantation.ajouter_objet.2"))
    if forme == "contour" and type_ == "decoupe":
        contour = _contour(points)
        largeur = largeur or max(p[0] for p in contour) - min(p[0] for p in contour)
        hauteur = hauteur or max(p[1] for p in contour) - min(p[1] for p in contour)
    elif points is not None:
        raise ErreurDepot(msg("refus.implantation.ajouter_objet.4"))
    if forme == "ronde" and type_ == "decoupe" and largeur and not hauteur:
        hauteur = largeur
    if type_ == "entree_cable" and not article:
        largeur = largeur or DIAMETRE_ENTREE
        hauteur = hauteur or largeur
    if type_ == "passage" and not article:
        largeur, hauteur = largeur or TAILLE_PASSAGE[0], hauteur or TAILLE_PASSAGE[1]
    verifier_implantation(page)
    if type_ not in TYPES_OBJET_IMPLANTATION:
        raise ErreurDepot(msg("refus.implantation.ajouter_objet.3", liste=', '.join(TYPES_OBJET_IMPLANTATION)))
    art = _article(session, page.projet.profil, article) if article else None
    dims = dimensions(art, vue(page)) if type_ in ("armoire", "plaque", "porte", "decoupe") else dimensions(art)
    if type_ == "chemin":
        if art is not None:
            raise ErreurDepot(msg("refus.implantation.ajouter_objet.5"))
        if vue(page) != "face":
            raise ErreurDepot(msg("refus.implantation.ajouter_objet.6"))
    if type_ == "passage" and vue(page) != "face":
        raise ErreurDepot(msg("refus.implantation.passage.vue"))
    if type_ == "plage":  # plage de routage (Verlegebereich) : un pavé du réseau, sans article
        if art is not None:
            raise ErreurDepot(msg("refus.implantation.plage.article"))
        if vue(page) != "face":
            raise ErreurDepot(msg("refus.implantation.plage.vue"))
    if type_ == "jeu_barres" and vue(page) != "face":
        raise ErreurDepot(msg("refus.implantation.jeu_barres.vue"))
    if type_ in LINEAIRES:
        if type_ == "jeu_barres":  # enveloppe du système : (pôles − 1) × entraxe + hauteur d'une barre (celle de l'article)
            d = JEU_BARRES_DEFAUT
            profil = largeur if largeur else (d["poles"] - 1) * d["entraxe"] + (dims[1] if dims else d["barre_hauteur"])
        else:
            profil = largeur if largeur else (dims[1] if dims else PROFIL_DEFAUT[type_])
        if profil <= 0:
            raise ErreurDepot(msg("refus.implantation.ajouter_objet.8"))
        if longueur is None and longueur_auto:
            libre = longueur_libre(page, x, y, vertical, profil)
            longueur = libre[0] if libre else None
        if longueur is None or longueur <= 0:
            raise ErreurDepot(msg("refus.implantation.ajouter_objet.7", valeur=NOMS[type_]))
        l, h = (profil, longueur) if vertical else (longueur, profil)
    else:
        if dims is None and art is None and type_ in ("armoire", "porte"):
            # Porte, armoire vue de côté : dimensions de l'article de l'armoire du lieu de montage (sans le recompter).
            dims = dimensions(_armoire_du_lieu(session, page), vue(page))
        l = largeur or (dims[0] if dims else None)
        h = hauteur or (dims[1] if dims else None)
        if not l or not h or l <= 0 or h <= 0:
            cote = " (profondeur sur une vue de côté)" if vue(page) in VUES_COTE else ""
            raise ErreurDepot(msg("refus.implantation.ajouter_objet.9", valeur=NOMS[type_], cote=cote))
        armoire = armoire_sous(page, x, y) if centrer and type_ != "armoire" else None
        if armoire is not None:
            x, y = position_centree(armoire, l, h)
    o = ObjetImplantation(page=page, type=type_, designation=_designation(session, page.projet, type_, designation),
                          x=_mm(x), y=_mm(y), largeur=_mm(l), hauteur=_mm(h), article=art, proprietes={})
    session.add(o)
    session.flush()
    if forme is not None:
        regler_decoupe(session, o, forme, points if forme == "contour" else INCHANGE)
    return o


FORMES_DECOUPE = ("rectangulaire", "ronde", "contour")
"""Forme d'une découpe posée à la main (Pro Panel) : rectangulaire (défaut), ronde (diamètre = largeur) ou contour
libre (polygone fermé, finitions)."""


def _contour(points: Any) -> list[tuple[float, float]]:
    from tableau.schemas.geometrie import lire_contour

    if points in (None, "", []):
        raise ErreurDepot(msg("refus.implantation.contour"))
    try:
        return lire_contour(points)
    except ValueError as e:
        raise ErreurDepot(msg("refus.implantation.contour.2", e=e)) from None


def contour_decoupe(o: ObjetImplantation) -> list[tuple[float, float]] | None:
    """Sommets d'une découpe en contour libre, en mm réels de la page (y vers le bas) ; None pour les autres."""
    if o.type != "decoupe" or forme_decoupe(o) != "contour":
        return None
    return [(round(o.x + float(p[0]), 2), round(o.y + float(p[1]), 2)) for p in (o.proprietes or {}).get("points") or []]


def forme_decoupe(o: ObjetImplantation) -> str:
    return (o.proprietes or {}).get("forme") or "rectangulaire"


def regler_decoupe(session: Session, o: ObjetImplantation, forme: Any = INCHANGE, points: Any = INCHANGE) -> None:
    """Découpe posée à la main : `forme` `rectangulaire`, `ronde` ou `contour` (vide : rectangulaire). Une découpe
    ronde a pour diamètre sa largeur : elle devient carrée (hauteur = largeur), centrée au même endroit. Un contour
    libre (`points` : sommets depuis le coin haut gauche de la découpe, mm, y vers le bas comme la page) fait de la
    découpe la boîte englobante de ses sommets ; sans `points`, une découpe qui devient un contour prend son
    rectangle. Une découpe en contour qui change de forme perd ses sommets."""
    verifier_implantation(o.page)
    if o.type != "decoupe":
        raise ErreurDepot(msg("refus.implantation.regler_decoupe", designation=o.designation))
    if forme is INCHANGE:
        if points is INCHANGE:
            return
        forme = "contour"
    forme = str(forme or "rectangulaire").strip().lower()
    if forme not in FORMES_DECOUPE:
        raise ErreurDepot(msg("refus.implantation.regler_decoupe.2", forme=forme, liste=', '.join(FORMES_DECOUPE)))
    if points is not INCHANGE and forme != "contour":
        raise ErreurDepot(msg("refus.implantation.regler_decoupe.3"))
    props = dict(o.proprietes or {})
    props.pop("points", None)
    if forme == "ronde":
        props["forme"] = "ronde"
        if abs(o.largeur - o.hauteur) > TOLERANCE:
            o.y = _mm(o.y + (o.hauteur - o.largeur) / 2)
            o.hauteur = o.largeur
    elif forme == "contour":
        if points is INCHANGE or points in (None, "", []):
            ancien = (o.proprietes or {}).get("points")
            pts = [tuple(p) for p in ancien] if ancien and forme_decoupe(o) == "contour" else \
                [(0.0, 0.0), (o.largeur, 0.0), (o.largeur, o.hauteur), (0.0, o.hauteur)]
        else:
            pts = _contour(points)
        x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
        w, h = max(p[0] for p in pts) - x0, max(p[1] for p in pts) - y0
        if w <= TOLERANCE or h <= TOLERANCE:
            raise ErreurDepot(msg("refus.implantation.regler_decoupe.4"))
        o.x, o.y, o.largeur, o.hauteur = _mm(o.x + x0), _mm(o.y + y0), round(w, 2), round(h, 2)
        props["forme"] = "contour"
        props["points"] = [[round(p[0] - x0, 2) + 0.0, round(p[1] - y0, 2) + 0.0] for p in pts]
    else:
        props.pop("forme", None)
    o.proprietes = props
    session.flush()


def _armoire_du_lieu(session: Session, page: Page) -> Article | None:
    """Article de l'armoire du lieu de montage de la page, posée sur une autre page d'implantation (vue de face
    d'abord) : sa porte et ses vues de côté en reprennent la largeur, la hauteur et la profondeur."""
    pages = sorted((p for p in pages_implantation(session, page.projet) if p.lieu_id == page.lieu_id),
                   key=lambda p: vue(p) != "face")
    return next((o.article for p in pages for o in sorted(p.objets_implantation, key=lambda o: o.designation)
                 if o.type == "armoire" and o.article is not None), None)


def redimensionner(session: Session, o: ObjetImplantation, longueur: float | None = None, largeur: float | None = None,
                   hauteur: float | None = None) -> None:
    """Rail, goulotte : nouvelle `longueur` (le grand côté). Armoire, plaque : `largeur`, `hauteur`."""
    verifier_implantation(o.page)
    if longueur is not None:
        if o.type not in LINEAIRES:
            raise ErreurDepot(msg("refus.implantation.redimensionner"))
        if longueur <= 0:
            raise ErreurDepot(msg("refus.implantation.redimensionner.2"))
        if o.horizontal:
            o.largeur = _mm(longueur)
        else:
            o.hauteur = _mm(longueur)
    for nom, v in (("largeur", largeur), ("hauteur", hauteur)):
        if v is not None:
            if v <= 0:
                raise ErreurDepot(msg("refus.implantation.redimensionner.3", nom=nom))
            setattr(o, nom, _mm(v))
    if o.type == "decoupe" and forme_decoupe(o) == "ronde" and abs(o.largeur - o.hauteur) > TOLERANCE:
        o.largeur = o.hauteur = _mm(largeur if largeur is not None else hauteur)  # une découpe ronde reste ronde
    if o.type == "decoupe" and forme_decoupe(o) == "contour" and (anciens := (o.proprietes or {}).get("points")):
        # contour libre : ses sommets suivent la nouvelle boîte (mise à l'échelle depuis le coin haut gauche)
        w0 = max(p[0] for p in anciens) or 1.0
        h0 = max(p[1] for p in anciens) or 1.0
        o.proprietes = {**o.proprietes, "points": [[round(p[0] * o.largeur / w0, 2), round(p[1] * o.hauteur / h0, 2)]
                                                   for p in anciens]}
    session.flush()


SANS_ARTICLE = {"chemin": "refus.implantation.ajouter_objet.5", "plage": "refus.implantation.plage.article",
                "zone_interdite": "refus.implantation.ajouter_objet.2"}
"""Objets d'implantation qui ne portent jamais d'article (refus de la pose, repris au changement d'article)."""


def changer_article(session: Session, o: ObjetImplantation, article: str | None) -> None:
    """Change l'article d'un objet posé (propriétés de l'objet › article de Pro Panel) : un article de la bibliothèque
    du profil (même lecture qu'à la pose), ou aucun (`article` vide). Les dimensions suivent l'article comme à la
    pose : rail, goulotte, largeur de profil = hauteur de l'article, longueur gardée, même axe (ce qui est dessus
    reste centré) ; armoire, plaque, porte, découpe, entrée de câble, passage : dimensions de l'article dans la vue,
    coin haut gauche gardé (une découpe ronde reste ronde, un contour libre garde sa forme). Un article sans
    dimensions, ou retiré, laisse les dimensions telles quelles. Chemin, plage, zone interdite : sans article."""
    verifier_implantation(o.page)
    art = _article(session, o.page.projet.profil, str(article).strip()) if article and str(article).strip() else None
    if art is not None and o.type in SANS_ARTICLE:
        raise ErreurDepot(msg(SANS_ARTICLE[o.type]))
    if art is o.article:
        return
    o.article = art
    if o.type == "jeu_barres":  # la barre change : sa hauteur et son épaisseur suivent l'article, l'enveloppe aussi
        from tableau.db.depot_barres import recaler_jeu_barres

        recaler_jeu_barres(o, article_change=True)
    elif o.type in LINEAIRES:
        dims = dimensions(art)
        if dims and dims[1] > 0:
            profil = _mm(dims[1])
            if o.horizontal:
                o.y, o.hauteur = _mm(o.y + (o.hauteur - profil) / 2), profil
            else:
                o.x, o.largeur = _mm(o.x + (o.largeur - profil) / 2), profil
    elif not (o.type == "decoupe" and forme_decoupe(o) == "contour"):
        dims = dimensions(art, vue(o.page)) if o.type in ("armoire", "plaque", "porte", "decoupe") else dimensions(art)
        if dims and dims[0] > 0 and dims[1] > 0:
            o.largeur, o.hauteur = _mm(dims[0]), _mm(dims[1])
            if o.type == "decoupe" and forme_decoupe(o) == "ronde":
                o.hauteur = o.largeur
    session.flush()


def orienter(session: Session, o: ObjetImplantation, vertical: bool) -> None:
    """Rail, goulotte, chemin de routage horizontal ou vertical (R sur l'objet sélectionné, comme « Drehen » de
    Pro Panel) : il pivote autour de son début (coin haut gauche), longueur et profil gardés. Un rail emmène ce qui
    est dessus : chaque appareil et chaque accessoire garde sa position le long du rail, reste centré dessus et tourne
    d'un quart de tour avec lui."""
    verifier_implantation(o.page)
    if o.type not in LINEAIRES:
        raise ErreurDepot(msg("refus.implantation.orienter", designation=o.designation))
    if bool(vertical) != o.horizontal:
        return  # déjà dans ce sens
    le_long = [(q, (q.x - o.x) if o.horizontal else (q.y - o.y)) for q in occupants(o)] if o.type in PORTEURS else []
    o.largeur, o.hauteur = o.hauteur, o.largeur
    quart = 90 if vertical else 270  # aller-retour : l'appareil revient à sa rotation
    for q, d in le_long:
        position = (o.x if o.horizontal else o.y) + d
        if isinstance(q, PlacementImplantation):
            r = (q.rotation + quart) % 360
            dims = dimensions(article_de(q.fonction, q.rang_article or 0), vue(q.page))
            q.largeur, q.hauteur = encombrement(dims, r) if dims else (q.hauteur, q.largeur)  # un quart de tour
            q.rotation = r
            q.x, q.y, q.rail = _position(q, q.page, *((position, None) if o.horizontal else (None, position)), o)
        else:
            q.largeur, q.hauteur = q.hauteur, q.largeur
            q.x, q.y = _position_sur_rail(q, o, position)
    session.flush()


def regler_chemin(session: Session, o: ObjetImplantation, z: Any = INCHANGE, z2: Any = INCHANGE,
                  section_utile: Any = INCHANGE) -> None:
    """Chemin de routage : distance devant la surface de montage au début (`z`, mm ; vide : `Z_CHEMIN`) et à la fin
    (`z2` ; vide : comme le début) du segment, section utile pour le contrôle de remplissage (vide : aucun). Une
    distance négative met le chemin **derrière** la surface de montage : il n'est atteint que par un passage de câblage
    (Pro Panel, suite : le routage vers l'arrière de la plaque d'EPLAN)."""
    verifier_implantation(o.page)
    if o.type != "chemin":
        raise ErreurDepot(msg("refus.implantation.regler_chemin", designation=o.designation))
    props = dict(o.proprietes or {})
    for nom, v in (("z", z), ("z2", z2), ("section_utile", section_utile)):
        if v is INCHANGE:
            continue
        if v in (None, ""):
            props.pop(nom, None)
            continue
        try:
            v = float(str(v).replace(",", "."))
        except ValueError:
            raise ErreurDepot(msg("refus.implantation.regler_chemin.3", nom=nom)) from None
        if nom == "section_utile" and v <= 0:
            raise ErreurDepot(msg("refus.implantation.regler_chemin.2", nom=nom))
        props[nom] = _mm(v)
    o.proprietes = props
    session.flush()


REGLAGES_PASSAGE = ("z", "z2", "capacite", "longueur_supplementaire")


def regler_passage(session: Session, o: ObjetImplantation, **valeurs: Any) -> None:
    """Passage de câblage (Verdrahtungsdurchbruch d'EPLAN) : `z` (mm devant la surface de montage où il s'ouvre côté
    avant ; vide : `Z_CHEMIN`), `z2` (côté arrière, négatif derrière la surface ; vide : `-Z_ARRIERE`), `capacite`
    (section utile en mm² pour le remplissage ; vide : largeur × hauteur de l'ouverture), `longueur_supplementaire`
    (mm ajoutés à chaque fil qui le traverse, la « Zusatzlänge » du passage ; vide : celle du standard,
    `routage.longueur_passage`). Une valeur `INCHANGE` n'est pas touchée."""
    verifier_implantation(o.page)
    if o.type != "passage":
        raise ErreurDepot(msg("refus.implantation.regler_passage", designation=o.designation))
    props = dict(o.proprietes or {})
    for nom, v in valeurs.items():
        if nom not in REGLAGES_PASSAGE:
            raise ErreurDepot(msg("refus.implantation.regler_passage.2", nom=nom, liste=", ".join(REGLAGES_PASSAGE)))
        if v is INCHANGE:
            continue
        if v in (None, ""):
            props.pop(nom, None)
            continue
        try:
            v = float(str(v).replace(",", "."))
        except ValueError:
            raise ErreurDepot(msg("refus.implantation.regler_passage.5", nom=nom)) from None
        if (nom == "capacite" and v <= 0) or (nom == "longueur_supplementaire" and v < 0):
            raise ErreurDepot(msg("refus.implantation.regler_passage.4", nom=nom))
        props[nom] = _mm(v)
    if props.get("z") is not None and props.get("z2") is not None and abs(props["z"] - props["z2"]) < TOLERANCE:
        raise ErreurDepot(msg("refus.implantation.regler_passage.3", designation=o.designation))
    o.proprietes = props
    session.flush()


REGLAGES_PLAGE = ("z", "z2")


def regler_plage(session: Session, o: ObjetImplantation, **valeurs: Any) -> None:
    """Plage de routage (Verlegebereich d'EPLAN) : profondeur du pavé, de `z` à `z2` (mm devant la surface de montage,
    négatifs derrière ; vides : `Z_PLAGE`, derrière la plaque). Une valeur `INCHANGE` n'est pas touchée."""
    verifier_implantation(o.page)
    if o.type != "plage":
        raise ErreurDepot(msg("refus.implantation.regler_plage", designation=o.designation))
    props = dict(o.proprietes or {})
    for nom, v in valeurs.items():
        if nom not in REGLAGES_PLAGE:
            raise ErreurDepot(msg("refus.implantation.regler_plage.2", nom=nom, liste=", ".join(REGLAGES_PLAGE)))
        if v is INCHANGE:
            continue
        if v in (None, ""):
            props.pop(nom, None)
            continue
        try:
            v = float(str(v).replace(",", "."))
        except ValueError:
            raise ErreurDepot(msg("refus.implantation.regler_plage.4", nom=nom)) from None
        props[nom] = _mm(v)
    z, z2 = profondeurs_plage(props)
    if abs(z - z2) < TOLERANCE:
        raise ErreurDepot(msg("refus.implantation.regler_plage.3", designation=o.designation))
    o.proprietes = props
    session.flush()


def profondeurs_plage(props: dict[str, Any] | None) -> tuple[float, float]:
    """Profondeurs d'une plage de routage (`z`, `z2`, mm depuis la surface de montage), défauts compris."""
    props = props or {}
    z = props.get("z")
    z2 = props.get("z2")
    return (float(z) if z is not None else Z_PLAGE[0]), (float(z2) if z2 is not None else Z_PLAGE[1])


# --- dégagements de montage --------------------------------------------------------------------------
# Comme les « Einbauabstände » d'EPLAN (données de montage de l'article, propriété du placement) : l'espace à laisser
# libre autour d'un appareil (tenue thermique, accès). Ils viennent de l'article (`degagements`, importés des EDZ) ou du
# placement qui les remplace (`PlacementImplantation.degagements`), vus de face avant rotation, et tournent avec
# l'appareil. Ils s'appliquent à la pose après le dernier occupant d'un rail, se dessinent en implantation et en 3D, et
# sont contrôlés (`implantation.degagement`) : un appareil, un accessoire ou une goulotte ne doit pas y entrer ; deux
# dégagements peuvent se recouvrir (l'espace libre se partage). Vues de côté : sans dégagement (ils sont de face).

COTES = ("haut", "bas", "gauche", "droite")
_TOUR = ("haut", "droite", "bas", "gauche")
"""Côtés dans le sens des aiguilles d'une montre : à 90°, le haut de l'article passe à droite (rendu de la page)."""
_LIBELLE_COTE = {"haut": "implantation.cote.haut", "bas": "implantation.cote.bas", "gauche": "implantation.cote.gauche",
                 "droite": "implantation.cote.droite"}


def degagements_article(article: Article | None) -> dict[str, float]:
    """Dégagements de l'article (0 sur les côtés qu'il ne donne pas)."""
    d = (article.degagements or {}) if article is not None else {}
    return {k: float(d.get(k) or 0) for k in COTES}


def degagements_source(q: PlacementImplantation) -> dict[str, float]:
    """Dégagements du placement avant rotation : les siens, sinon ceux de son article."""
    if q.degagements is not None:
        return {k: float(q.degagements.get(k) or 0) for k in COTES}
    return degagements_article(article_de(q.fonction, q.rang_article or 0))


def tourner_degagements(d: dict[str, float], rotation: int) -> dict[str, float]:
    """Dégagements vus de face d'un appareil tourné de `rotation` (0, 90, 180, 270)."""
    k = (int(rotation or 0) // 90) % 4
    return {_TOUR[(i + k) % 4]: d[c] for i, c in enumerate(_TOUR)}


def degagements_effectifs(q: PlacementImplantation | AccessoireImplantation) -> dict[str, float]:
    """Dégagements vus sur la page (rotation comprise) d'un appareil placé ; 0 pour un accessoire ou en vue de côté."""
    if not isinstance(q, PlacementImplantation) or q.fonction is None or (q.page is not None and vue(q.page) in VUES_COTE):
        return dict.fromkeys(COTES, 0.0)
    return tourner_degagements(degagements_source(q), q.rotation or 0)


def degagements_unite(f: Fonction, rang: int, rotation: Any, vue_: str) -> dict[str, float]:
    """Dégagements vus sur la page d'un article de fonction à poser (rotation comprise)."""
    if vue_ in VUES_COTE:
        return dict.fromkeys(COTES, 0.0)
    return tourner_degagements(degagements_article(article_de(f, rang)), lire_rotation(rotation))


def zone_degagement(q: PlacementImplantation) -> tuple[float, float, float, float] | None:
    """Rectangle (x0, y0, x1, y1) de l'appareil et de ses dégagements ; None sans dégagement."""
    d = degagements_effectifs(q)
    if not any(d.values()):
        return None
    return q.x - d["gauche"], q.y - d["haut"], q.x + q.largeur + d["droite"], q.y + q.hauteur + d["bas"]


def lire_degagements(valeurs: Any) -> dict[str, float]:
    """`{haut, bas, gauche, droite}` (mm ≥ 0 ; « 12,5 » admis) ; un côté absent vaut 0."""
    if not isinstance(valeurs, dict) or set(valeurs) - set(COTES):
        raise ErreurDepot(msg("refus.implantation.degagements", liste=", ".join(COTES)))
    d: dict[str, float] = {}
    for k in COTES:
        v = valeurs.get(k)
        try:
            n = 0.0 if v in (None, "") else float(str(v).replace(",", "."))
        except ValueError:
            raise ErreurDepot(msg("refus.implantation.degagements.nombre", cote=k)) from None
        if not (0 <= n < 10000):
            raise ErreurDepot(msg("refus.implantation.degagements.nombre", cote=k))
        d[k] = _mm(n)
    return d


def regler_degagements(session: Session, q: PlacementImplantation, valeurs: dict[str, Any] | None) -> None:
    """Dégagements propres au placement (vus de face avant rotation, comme ceux de l'article) ; un côté non donné garde
    sa valeur actuelle. None : ceux de l'article de nouveau."""
    verifier_implantation(q.page)
    if valeurs is None:
        q.degagements = None
    else:
        lus = lire_degagements(valeurs)
        q.degagements = degagements_source(q) | {k: v for k, v in lus.items() if k in valeurs}
    session.flush()


# --- zones verrouillées (placement refusé) -------------------------------------------------------------
# Comme les zones verrouillées d'EPLAN (gesperrter Bereich d'une plaque en 2D, « Sperrfläche › Platzierung » d'une
# surface de montage Pro Panel) : une zone interdite de portée `placement` ou `tout` refuse la pose et le déplacement d'un
# appareil qui l'entamerait ; ce qui y entre autrement (rail ou plaque déplacés, zone posée après, import, macro
# alignée) est signalé par le contrôle `implantation.zone_verrouillee`.

PORTEES_ZONE = ("percage", "placement", "tout")
"""Portée d'une zone interdite : usinages (défaut, la Sperrfläche de perçage), placement d'appareils, ou les deux."""


def portee_zone(o: ObjetImplantation) -> str:
    return (o.proprietes or {}).get("portee") or "percage"


def interdit_placement(o: ObjetImplantation) -> bool:
    return o.type == "zone_interdite" and portee_zone(o) in ("placement", "tout")


def interdit_percage(o: ObjetImplantation) -> bool:
    return o.type == "zone_interdite" and portee_zone(o) in ("percage", "tout")


def lire_portee(valeur: Any) -> str:
    """`percage` (ou vide), `placement`, `tout`."""
    v = str(valeur or "").strip().lower() or "percage"
    if v not in PORTEES_ZONE:
        raise ErreurDepot(msg("refus.implantation.portee", valeur=valeur, liste=", ".join(PORTEES_ZONE)))
    return v


def regler_zone(session: Session, o: ObjetImplantation, portee: Any) -> None:
    """Portée d'une zone interdite : `percage` (vide), `placement` ou `tout`."""
    verifier_implantation(o.page)
    if o.type != "zone_interdite":
        raise ErreurDepot(msg("refus.implantation.regler_zone", designation=o.designation))
    v = lire_portee(portee)
    props = {k: w for k, w in (o.proprietes or {}).items() if k != "portee"}
    o.proprietes = props | ({"portee": v} if v != "percage" else {})
    session.flush()


class _Boite:
    __slots__ = ("x", "y", "largeur", "hauteur")

    def __init__(self, x: float, y: float, largeur: float, hauteur: float) -> None:
        self.x, self.y, self.largeur, self.hauteur = x, y, largeur, hauteur


def zone_verrouillee(page: Page, x: float, y: float, largeur: float, hauteur: float) -> ObjetImplantation | None:
    """Zone de la page qui interdit le placement et que le rectangle entame (au-delà de la tolérance)."""
    boite = _Boite(x, y, largeur, hauteur)
    return next((z for z in sorted(page.objets_implantation, key=lambda o: o.designation)
                 if interdit_placement(z) and _recouvrement(boite, z)), None)


def _refuser_zone(page: Page, x: float, y: float, largeur: float, hauteur: float, nom: str) -> None:
    z = zone_verrouillee(page, x, y, largeur, hauteur)
    if z is not None:
        raise ErreurDepot(msg("refus.implantation.zone_verrouillee", nom=nom, designation=z.designation))


# --- légende d'armoire ---------------------------------------------------------------------------------
# Comme la légende d'armoire d'EPLAN : sur un plan à l'échelle, le repère complet devient illisible ; chaque appareil placé
# d'une plaque reçoit un numéro de position court, et la légende (de fenêtre, sur la page ; de page, en rapport) fait le
# lien entre le numéro, le repère, l'article et la désignation. Les numéros sont calculés (de haut en bas, puis de gauche à
# droite) : ils suivent l'implantation, comme une renumérotation refaite à chaque fois.

MODES_LEGENDE = ("fenetre", "page")
"""`fenetre` : numéros et légende dessinée sur la page ; `page` : numéros, la légende vient du rapport."""
SURFACES_LEGENDE = ("plaque", "porte")


def mode_legende(o: ObjetImplantation) -> str | None:
    return (o.proprietes or {}).get("legende") if o.type in SURFACES_LEGENDE else None


def regler_legende(session: Session, o: ObjetImplantation, mode: Any = INCHANGE, x: Any = INCHANGE, y: Any = INCHANGE) -> None:
    """Légende d'armoire d'une plaque ou d'une porte : `mode` (`fenetre`, `page` ; vide : aucune, les repères sont
    écrits), position de la légende de fenêtre (`x`, `y` : coin haut gauche, mm réels ; vides : à droite de la plaque)."""
    verifier_implantation(o.page)
    if o.type not in SURFACES_LEGENDE:
        raise ErreurDepot(msg("refus.implantation.legende", designation=o.designation))
    props = dict(o.proprietes or {})
    if mode is not INCHANGE:
        m = str(mode or "").strip().lower()
        if m in ("", "aucune"):
            props.pop("legende", None)
        elif m in MODES_LEGENDE:
            props["legende"] = m
        else:
            raise ErreurDepot(msg("refus.implantation.legende.mode", valeur=mode, liste=", ".join(MODES_LEGENDE)))
    for cle, v in (("legende_x", x), ("legende_y", y)):
        if v is INCHANGE:
            continue
        if v in (None, ""):
            props.pop(cle, None)
            continue
        try:
            props[cle] = _mm(float(str(v).replace(",", ".")))
        except ValueError:
            raise ErreurDepot(msg("refus.implantation.legende.position")) from None
    o.proprietes = props
    session.flush()


def position_legende(o: ObjetImplantation) -> tuple[float, float]:
    """Coin haut gauche (mm réels) de la légende de fenêtre : celui réglé, sinon à droite de la plaque, en haut."""
    props = o.proprietes or {}
    x, y = props.get("legende_x"), props.get("legende_y")
    return (float(x) if x is not None else _mm(o.x + o.largeur + 10 * echelle(o.page))), (float(y) if y is not None else o.y)


def surface_legende(q: PlacementImplantation) -> ObjetImplantation | None:
    """Plaque (sinon porte) sous le centre de l'appareil placé : celle dont la légende le numérote."""
    cx, cy = q.x + q.largeur / 2, q.y + q.hauteur / 2
    for type_ in SURFACES_LEGENDE:
        o = _plus_petit(o for o in q.page.objets_implantation if o.type == type_ and _contient(o, cx, cy))
        if o is not None:
            return o
    return None


def positions_legende(surface: ObjetImplantation) -> list[tuple[int, PlacementImplantation]]:
    """Appareils placés de la plaque numérotés 1, 2… : de haut en bas, puis de gauche à droite (centres)."""
    qs = [q for q in surface.page.placements_implantation if surface_legende(q) is surface]
    qs.sort(key=lambda q: (_mm(q.y + q.hauteur / 2), _mm(q.x + q.largeur / 2), q.fonction.repere, q.rang_article or 0))
    return list(enumerate(qs, 1))


def numeros_legende(page: Page) -> dict[Any, int]:
    """Numéros de position des appareils placés de la page dont la plaque a une légende (id du placement → numéro)."""
    return {q.id: n for o in page.objets_implantation if mode_legende(o) for n, q in positions_legende(o)}


def lignes_legende(session: Session, projet: Projet, filtre: dict[str, str], langue: str,
                   defaut: str | None) -> list[dict[str, Any]]:
    """Collection `legende` (légende d'armoire des rapports, une ligne par appareil numéroté) : plaques et portes dont la
    légende est réglée, sur les pages d'implantation dans le filtre de structure."""
    from tableau.db.depot_schemas import nom_page
    from tableau.db.nomenclature import texte_langue

    sortie: list[dict[str, Any]] = []
    for page in pages_implantation(session, projet):
        if not dans_structure(page, filtre):
            continue
        for o in sorted(page.objets_implantation, key=lambda o: o.designation):
            mode = mode_legende(o)
            if not mode:
                continue
            titre = " ".join(x for x in (texte_structure(page), o.designation, o.article.reference if o.article else None) if x)
            for n, q in positions_legende(o):
                f, ap = q.fonction, q.fonction.appareil
                art = article_de(f, q.rang_article or 0)
                libelle = texte_langue(ap.libelle, langue, defaut)
                designation = texte_langue(art.designation, langue, defaut) if art else None
                sortie.append({"plaque": o.designation, "type_plaque": o.type, "mode": mode, "titre": titre,
                               "page": nom_page(page), "structure": texte_structure(page), "vue": vue(page), "position": n,
                               "repere": f.repere, "repere_place": repere_place(q), "appareil": ap.repere,
                               "rang_article": q.rang_article or 0, "article": art.cle if art else None,
                               "reference": art.reference if art else None, "designation": designation,
                               "libelle": libelle, "texte": libelle or designation,
                               "rail": q.rail.designation if q.rail else None, "x": q.x, "y": q.y})
    return sortie


# --- placement d'appareils ------------------------------------------------------------------------


def rail_sous(page: Page, x: float, y: float, largeur: float = 0, hauteur: float = 0) -> ObjetImplantation | None:
    """Rail sur lequel tombe un appareil de centre (x, y) et de taille `largeur` × `hauteur` : l'axe du rail
    traverse l'appareil et le centre est au droit du rail (le plus proche de l'axe s'il y en a plusieurs)."""
    def axe(r: ObjetImplantation) -> float:
        return r.y + r.hauteur / 2 if r.horizontal else r.x + r.largeur / 2

    def tombe(r: ObjetImplantation) -> bool:
        if r.horizontal:
            return (abs(y - axe(r)) <= max(hauteur, r.hauteur) / 2 + TOLERANCE
                    and r.x - TOLERANCE <= x <= r.x + r.largeur + TOLERANCE)
        return abs(x - axe(r)) <= max(largeur, r.largeur) / 2 + TOLERANCE and r.y - TOLERANCE <= y <= r.y + r.hauteur + TOLERANCE

    rails = [o for o in page.objets_implantation if o.type in PORTEURS and tombe(o)]
    return min(rails, key=lambda r: abs((y if r.horizontal else x) - axe(r)), default=None)


def sur_jeu_barres(q: PlacementImplantation) -> bool:
    """Appareil placé sur un jeu de barres (son adaptateur compte alors dans la nomenclature)."""
    return q.rail is not None and q.rail.type == "jeu_barres"


def occupants(rail: ObjetImplantation) -> list:
    """Ce qui occupe le rail : ses appareils placés et ses accessoires."""
    return [*rail.appareils, *rail.accessoires]


def _en_bout(rail: ObjetImplantation, q) -> bool:
    """Butée posée au bout du rail (comme la seconde butée proposée) : la suite se pose avant elle."""
    if not isinstance(q, AccessoireImplantation) or q.type != "butee":
        return False
    debut, fin = (q.x, q.x + q.largeur) if rail.horizontal else (q.y, q.y + q.hauteur)
    rd, rf = (rail.x, rail.x + rail.largeur) if rail.horizontal else (rail.y, rail.y + rail.hauteur)
    return fin >= rf - TOLERANCE and debut > rd + TOLERANCE


def _fin_du_rail(rail: ObjetImplantation, sauf: Any = None, avant: float = 0.0) -> float:
    """Position le long du rail après son dernier appareil ou accessoire (son début s'il est vide), sans compter
    une butée posée au bout du rail. Dégagements de montage (comme EPLAN, qui les applique à la pose) : l'écart au
    dernier est le plus grand de son dégagement de sortie (à droite, ou en bas sur un rail vertical) et de `avant`, le
    dégagement d'entrée de ce qu'on pose (deux dégagements peuvent se recouvrir, pas un dégagement et un appareil)."""
    autres = [q for q in occupants(rail) if q is not sauf and not _en_bout(rail, q)]
    cote = "droite" if rail.horizontal else "bas"
    if rail.horizontal:
        return max((q.x + q.largeur + max(degagements_effectifs(q)[cote], avant) for q in autres), default=rail.x)
    return max((q.y + q.hauteur + max(degagements_effectifs(q)[cote], avant) for q in autres), default=rail.y)


def _axe(rail: ObjetImplantation, p: PlacementImplantation, article: Any = None) -> float:
    """Position en travers du porteur du centre de l'appareil : l'axe d'un rail ; sur un jeu de barres, le milieu des
    pôles que l'appareil prend (`tableau.db.depot_barres.axe_travers`). `article` : celui d'un appareil qu'on pose."""
    if rail.type == "jeu_barres":
        from tableau.db.depot_barres import axe_travers

        return axe_travers(rail, p, article)
    return rail.y + rail.hauteur / 2 if rail.horizontal else rail.x + rail.largeur / 2


def _position(p: PlacementImplantation, page: Page, x: float | None, y: float | None,
              rail: ObjetImplantation | None, dg: dict[str, float] | None = None,
              article: Any = None) -> tuple[float, float, ObjetImplantation | None]:
    """Position de l'appareil (largeur et hauteur de `p`) : sur le rail donné, ou sur le rail sous son centre,
    sinon libre en (x, y). `dg` : dégagements effectifs de `p` (sinon les siens), pour la pose après le dernier ;
    `article` : celui de l'appareil qu'on pose (pôles pris sur un jeu de barres)."""
    if rail is None and x is not None and y is not None:
        rail = rail_sous(page, x + p.largeur / 2, y + p.hauteur / 2, p.largeur, p.hauteur)
    if rail is not None:
        if rail.page_id != page.id and rail.page is not page:
            raise ErreurDepot(msg("refus.implantation.position.2", designation=rail.designation))
        if rail.type not in PORTEURS:
            raise ErreurDepot(msg("refus.implantation.position.3", designation=rail.designation))
        fin = 0.0
        if (x is None) if rail.horizontal else (y is None):
            dg = dg if dg is not None else degagements_effectifs(p)
            fin = _fin_du_rail(rail, p, dg["gauche" if rail.horizontal else "haut"])
        axe = _axe(rail, p, article)
        if rail.horizontal:  # centré sur le rail (sur ses pôles pour un jeu de barres), glisse en x
            return _mm(x if x is not None else fin), _mm(axe - p.hauteur / 2), rail
        return _mm(axe - p.largeur / 2), _mm(y if y is not None else fin), rail
    if x is None or y is None:
        raise ErreurDepot(msg("refus.implantation.position"))
    return _mm(x), _mm(y), None


def lire_rotation(valeur: Any) -> int:
    """0, 90, 180 ou 270 (`-90` → 270), comme la rotation d'un symbole placé."""
    try:
        r = int(round(float(str(valeur).replace(",", ".")))) % 360
    except (TypeError, ValueError):
        raise ErreurDepot(msg("refus.implantation.lire_rotation.2", liste=', '.join(str(r) for r in ROTATIONS))) from None
    if r not in ROTATIONS:
        raise ErreurDepot(msg("refus.implantation.lire_rotation", liste=', '.join(str(r) for r in ROTATIONS)))
    return r


def encombrement(dims: tuple[float, float], rotation: int) -> tuple[float, float]:
    """Encombrement vu de face d'un article tourné : dimensions échangées à 90 et 270."""
    return (dims[1], dims[0]) if rotation in (90, 270) else (dims[0], dims[1])


def lire_dimensions_saisies(largeur: Any, hauteur: Any) -> tuple[float, float] | None:
    """Dimensions saisies à la pose (mm, toutes deux > 0) ; None si aucune n'est donnée."""
    if largeur in (None, "") and hauteur in (None, ""):
        return None
    try:
        l, h = float(str(largeur).replace(",", ".")), float(str(hauteur).replace(",", "."))
    except ValueError:
        raise ErreurDepot(msg("refus.implantation.dimensions_saisies")) from None
    if not (0 < l < 100000 and 0 < h < 100000):
        raise ErreurDepot(msg("refus.implantation.dimensions_saisies"))
    return _mm(l), _mm(h)


def dimensions_placement(q: PlacementImplantation) -> tuple[float, float]:
    """Dimensions avant rotation d'un appareil placé : celles de son article dans la vue, sinon celles saisies à la pose
    (l'encombrement posé, remis droit)."""
    d = dimensions(article_de(q.fonction, q.rang_article or 0), vue(q.page))
    return d if d is not None else encombrement((q.largeur, q.hauteur), q.rotation or 0)


def placer_fonction(session: Session, page: Page, f: Fonction, x: float | None = None, y: float | None = None,
                    rail: ObjetImplantation | None = None, rotation: Any = 0, rang: int = 0,
                    largeur: Any = None, hauteur: Any = None) -> PlacementImplantation:
    """Place l'article de rang `rang` (0 : principal) d'une fonction principale (coin haut gauche en mm réels) :
    rectangle aux dimensions de l'article dans la vue de la page (échangées à 90 et 270), accroché au rail donné
    ou au rail sous son centre. Un article sans dimensions dans la vue se place aux `largeur` × `hauteur` saisies (avant
    rotation, comme le dialogue des dimensions d'EPLAN) ; un article qui a les siennes les garde (saisie refusée). Une zone
    verrouillée (zone interdite au placement) refuse la pose."""
    verifier_implantation(page)
    if f.appareil.projet_id != page.projet_id:
        raise ErreurDepot(msg("refus.implantation.placer_fonction", repere=f.repere))
    if not est_placable(f):
        raise ErreurDepot(msg("refus.implantation.placer_fonction.2", repere=f.repere, nom=f.nom))
    rang = int(rang or 0)
    art = article_de(f, rang)
    if art is None:
        raise ErreurDepot(msg("refus.implantation.placer_fonction.3", repere=f.repere, rang=rang, n=len(f.articles)))
    dims = dimensions(art, vue(page))
    saisies = lire_dimensions_saisies(largeur, hauteur)
    if saisies is not None and dims is not None:
        raise ErreurDepot(msg("refus.implantation.placer_fonction.6", repere=f.repere, cle=art.cle))
    dims = dims or saisies
    if dims is None:
        if vue(page) in VUES_COTE:
            raise ErreurDepot(msg("refus.implantation.placer_fonction.5", repere=f.repere, cle=art.cle))
        raise ErreurDepot(msg("refus.implantation.placer_fonction.4", repere=f.repere, cle=art.cle))
    r = lire_rotation(rotation)
    l, h = encombrement(dims, r)
    p = PlacementImplantation(largeur=l, hauteur=h, rotation=r, rang_article=rang)
    p.x, p.y, rail = _position(p, page, x, y, rail, degagements_unite(f, rang, r, vue(page)), article=art)
    _refuser_zone(page, p.x, p.y, l, h, nom_unite(f, rang))
    session.add(p)
    p.page, p.fonction, p.rail = page, f, rail
    session.flush()
    return p


def tourner(session: Session, p: PlacementImplantation, rotation: Any) -> None:
    """Tourne un appareil placé (0, 90, 180, 270) : les dimensions s'échangent à 90 et 270. Sur un rail, il
    garde sa position le long du rail et reste centré dessus ; libre, il tourne autour de son centre."""
    verifier_implantation(p.page)
    r = lire_rotation(rotation)
    dims = dimensions_placement(p)
    cx, cy = p.x + p.largeur / 2, p.y + p.hauteur / 2
    rail = p.rail
    avant = (p.x, p.y, p.largeur, p.hauteur, p.rotation, p.rail)
    p.largeur, p.hauteur = encombrement(dims, r)
    p.rotation = r
    if rail is not None:  # la position le long du rail ne bouge pas, l'appareil se recentre en travers
        x, y = (p.x, None) if rail.horizontal else (None, p.y)
    else:
        x, y = cx - p.largeur / 2, cy - p.hauteur / 2
    p.x, p.y, p.rail = _position(p, p.page, x, y, rail)
    z = zone_verrouillee(p.page, p.x, p.y, p.largeur, p.hauteur)
    if z is not None:  # zone verrouillée : refusé, l'appareil reste tel qu'il était
        p.x, p.y, p.largeur, p.hauteur, p.rotation, p.rail = avant
        raise ErreurDepot(msg("refus.implantation.zone_verrouillee", nom=repere_place(p), designation=z.designation))
    session.flush()


def placer_appareil(session: Session, page: Page, cible: Appareil | Fonction, x: float | None = None, y: float | None = None,
                    rail: ObjetImplantation | None = None, rotation: Any = 0, rang: int | None = None,
                    largeur: Any = None, hauteur: Any = None) -> list[PlacementImplantation]:
    """Place un appareil ou une fonction, article par article (comme EPLAN). Une fonction : l'article de rang
    `rang` (0, le principal, par défaut). Un appareil qui n'a qu'un article à placer : celui-ci ; sinon ses
    articles non placés dans la vue (bornes d'un bornier, articles supplémentaires) l'un après l'autre, dans
    leur ordre, chacun aux dimensions de son article. Dimensions saisies (`largeur`, `hauteur`) : un seul article, le
    premier sans dimensions et non placé de l'appareil (ou celui de la fonction)."""
    if isinstance(cible, Fonction):
        return [placer_fonction(session, page, cible, x, y, rail, rotation, rang or 0, largeur, hauteur)]
    fs = fonctions_placables(cible)
    if not fs:
        raise ErreurDepot(msg("refus.implantation.placer_appareil", repere=cible.repere))
    v, famille = vue(page), famille_vue(page)
    if lire_dimensions_saisies(largeur, hauteur) is not None:
        sans = [(f, r) for f in fs for r, a in unites(f, v) if dimensions(a, v) is None and (rang is None or r == rang)
                and not placements_article(f, r, famille)]
        f, r = sans[0] if sans else (fs[0], rang or 0)
        return [placer_fonction(session, page, f, x, y, rail, rotation, r, largeur, hauteur)]
    liste = [(f, r) for f in fs for r, a in unites(f, v) if dimensions(a, v) is not None]
    if rang is not None:
        liste = [(f, r) for f, r in liste if r == rang]
    if not liste:  # aucun article placable : l'erreur de placement le dit
        return [placer_fonction(session, page, fs[0], x, y, rail, rotation, rang or 0)]
    if len(liste) > 1:
        liste = [(f, r) for f, r in liste if not placements_article(f, r, famille)]
        if not liste:
            raise ErreurDepot(msg("refus.implantation.placer_appareil.2", repere=cible.repere))
    poses: list[PlacementImplantation] = []
    for f, r in liste:
        if not poses:
            poses.append(placer_fonction(session, page, f, x, y, rail, rotation, r))
            continue
        q = poses[-1]
        # le suivant après le précédent, à l'écart de leurs dégagements (le plus grand des deux, comme EPLAN)
        suivant = degagements_unite(f, r, rotation, v)
        dq = degagements_effectifs(q)
        if q.rail is not None:
            ecart = max(dq["droite"], suivant["gauche"]) if q.rail.horizontal else max(dq["bas"], suivant["haut"])
            suite = (q.x + q.largeur + ecart, None) if q.rail.horizontal else (None, q.y + q.hauteur + ecart)
            poses.append(placer_fonction(session, page, f, *suite, rail=q.rail, rotation=rotation, rang=r))
        else:
            poses.append(placer_fonction(session, page, f, q.x + q.largeur + max(dq["droite"], suivant["gauche"]), q.y,
                                         rotation=rotation, rang=r))
    return poses


# --- accessoires de rail ---------------------------------------------------------------------------


def ajouter_accessoire(session: Session, rail: ObjetImplantation, type_: str, position: float | None = None,
                       article: str | None = None, largeur: float | None = None,
                       designation: str | None = None, source: ObjetImplantation | Fonction | None = None) -> AccessoireImplantation:
    """Pose un accessoire sur un rail (butée d'extrémité, plaque d'extrémité, séparateur), à `position` le long
    du rail (mm réels ; sans elle, après le dernier appareil ou accessoire). `largeur` est son épaisseur le long
    du rail : celle donnée, sinon la largeur de l'article, sinon 10 mm (butée), 2,5 mm (plaque) ou 2 mm (séparateur).
    En travers, il fait la hauteur de son article, sinon la largeur de profil du rail. `source` : rail ou fonction
    dont la liste d'accessoires l'a proposé (il est alors compté avec elle dans la nomenclature)."""
    page = rail.page
    verifier_implantation(page)
    if type_ not in TYPES_ACCESSOIRE_IMPLANTATION:
        raise ErreurDepot(msg("refus.implantation.ajouter_accessoire", liste=', '.join(TYPES_ACCESSOIRE_IMPLANTATION)))
    if rail.type != "rail":
        raise ErreurDepot(msg("refus.implantation.ajouter_accessoire.2", designation=rail.designation))
    art = _article(session, page.projet.profil, article) if article else None
    dims = dimensions(art)
    epaisseur = largeur if largeur else (dims[0] if dims else EPAISSEUR_ACCESSOIRE[type_])
    if epaisseur <= 0:
        raise ErreurDepot(msg("refus.implantation.ajouter_accessoire.3"))
    travers = dims[1] if dims else (rail.hauteur if rail.horizontal else rail.largeur)
    a = AccessoireImplantation(type=type_, designation=_designation(session, page.projet, type_, designation),
                               largeur=_mm(epaisseur if rail.horizontal else travers),
                               hauteur=_mm(travers if rail.horizontal else epaisseur), article=art, proprietes={})
    a.x, a.y = _position_sur_rail(a, rail, position)
    session.add(a)
    a.page, a.rail = page, rail
    if isinstance(source, ObjetImplantation):
        a.source_objet = source
    elif isinstance(source, Fonction):
        a.source_fonction = source
    session.flush()
    return a


def _position_sur_rail(a, rail: ObjetImplantation, position: float | None) -> tuple[float, float]:
    """Coin haut gauche d'un accessoire : centré en travers du rail, à `position` le long (sinon après le dernier)."""
    if rail.horizontal:
        return _mm(position if position is not None else _fin_du_rail(rail, a)), _mm(rail.y + rail.hauteur / 2 - a.hauteur / 2)
    return _mm(rail.x + rail.largeur / 2 - a.largeur / 2), _mm(position if position is not None else _fin_du_rail(rail, a))


# --- accessoires proposés (liste d'accessoires de l'article) -----------------------------------------------


def _source_de(cible: ObjetImplantation | PlacementImplantation) -> tuple[Any, list[tuple[Article, float]], ObjetImplantation | None]:
    """(source, [(article, quantité)], rail) : le rail et son article, ou la fonction d'un appareil placé et son
    article placé, avec le rail où poser les accessoires (None : appareil hors rail)."""
    if isinstance(cible, ObjetImplantation):
        if cible.type != "rail":
            raise ErreurDepot(msg("refus.implantation.source_de.2", designation=cible.designation))
        return cible, ([(cible.article, 1.0)] if cible.article else []), cible
    if not isinstance(cible, PlacementImplantation):
        raise ErreurDepot(msg("refus.implantation.source_de"))
    f, rang = cible.fonction, cible.rang_article or 0
    af = f.articles[rang] if rang < len(f.articles) else None
    return f, ([(af.article, float(af.quantite or 1))] if af else []), (cible.rail if cible.rail is not None and cible.rail.type == "rail" else None)


def _cle_source(source) -> str:
    return source.designation if isinstance(source, ObjetImplantation) else source.repere


def propositions(session: Session, cible: ObjetImplantation | PlacementImplantation) -> list[dict[str, Any]]:
    """Accessoires de rail proposés par la liste d'accessoires de l'article (« Zubehör » d'EPLAN) : ceux qui portent
    `implantation` (butee, plaque_extremite, separateur), moins ceux déjà posés depuis la même source. Un appareil
    placé hors rail n'en propose pas (un accessoire de rail se pose sur un rail)."""
    from tableau.db.depot_bibliotheque import article_par_cle
    from tableau.db.nomenclature import texte_langue

    source, articles, rail = _source_de(cible)
    if rail is None:
        return []
    poses = source.accessoires_proposes if isinstance(source, ObjetImplantation) else source.accessoires_implantation
    profil = rail.page.projet.profil
    langue = rail.page.projet.langue
    resultat: list[dict[str, Any]] = []
    for art, quantite in articles:
        for x in art.accessoires or []:
            type_ = x.get("implantation")
            if type_ not in TYPES_ACCESSOIRE_IMPLANTATION:
                continue
            acc = article_par_cle(session, profil, x["article"])
            if acc is None:
                continue
            voulu = int(round(float(x.get("quantite", 1)) * quantite))
            deja = sum(1 for a in poses if a.article_id == acc.id)
            if voulu > deja:
                resultat.append({"type": type_, "nom": NOMS[type_], "article": acc.cle, "reference": acc.reference,
                                 "designation": texte_langue(acc.designation, langue), "quantite": voulu - deja,
                                 "de": art.cle, "source": _cle_source(source),
                                 "source_type": "objet" if isinstance(source, ObjetImplantation) else "fonction",
                                 "rail": rail.designation, "rail_id": str(rail.id)})
    return resultat


def poser_propositions(session: Session, cible: ObjetImplantation | PlacementImplantation,
                       articles: Iterable[str] | None = None) -> list[AccessoireImplantation]:
    """Pose les accessoires proposés (tous, ou ceux des `articles` donnés) : les butées d'un rail à ses deux bouts
    (avant le premier occupant, puis au bout du rail), un accessoire d'appareil juste après l'appareil sur le rail
    (après la dernière borne d'un bornier), les autres après le dernier posé."""
    choisis = set(articles) if articles is not None else None
    source, _articles, rail = _source_de(cible)
    poses: list[AccessoireImplantation] = []
    for p in propositions(session, cible):
        if choisis is not None and p["article"] not in choisis:
            continue
        for _ in range(p["quantite"]):
            a = ajouter_accessoire(session, rail, p["type"], None, p["article"], source=source)
            position = _position_proposee(rail, a, source)
            if position is not None:
                a.x, a.y = _position_sur_rail(a, rail, position)
            poses.append(a)
    session.flush()
    return poses


def _position_proposee(rail: ObjetImplantation, a: AccessoireImplantation, source) -> float | None:
    """Position le long du rail d'un accessoire proposé, juste posé à la fin (None : l'y laisser)."""
    def debut_fin(q) -> tuple[float, float]:
        return (q.x, q.x + q.largeur) if rail.horizontal else (q.y, q.y + q.hauteur)

    epaisseur = a.largeur if rail.horizontal else a.hauteur
    rd, rf = debut_fin(rail)
    autres = [q for q in occupants(rail) if q is not a]
    if isinstance(source, ObjetImplantation) and a.type == "butee":
        butees = [q for q in autres if isinstance(q, AccessoireImplantation) and q.type == "butee" and q.source_objet is source]
        if not butees:  # première : avant le premier occupant (au début d'un rail vide)
            premier = min((debut_fin(q)[0] for q in autres), default=rd + epaisseur)
            return max(rd, premier - epaisseur)
        return rf - epaisseur  # suivante : au bout du rail
    if isinstance(source, Fonction):
        siens = [q for q in autres if isinstance(q, PlacementImplantation) and q.fonction.appareil_id == source.appareil_id]
        if siens:  # juste après l'appareil, hors de son dégagement
            return max(debut_fin(q)[1] + degagements_effectifs(q)["droite" if rail.horizontal else "bas"] for q in siens)
    return None


def _dedans(a, b) -> bool:
    """Rectangle `a` entièrement dans `b`."""
    return (a.x >= b.x - TOLERANCE and a.y >= b.y - TOLERANCE and a.x + a.largeur <= b.x + b.largeur + TOLERANCE
            and a.y + a.hauteur <= b.y + b.hauteur + TOLERANCE)


def deplacer(session: Session, objet: ObjetImplantation | PlacementImplantation | AccessoireImplantation, x: float, y: float) -> None:
    """Déplace un appareil placé (il s'accroche au rail sous son centre, ou se libère), un accessoire (il glisse
    le long de son rail), ou un objet d'implantation : un rail emmène ses appareils et ses accessoires, une plaque
    ou une armoire ce qui est dessus."""
    page = objet.page
    verifier_implantation(page)
    if isinstance(objet, PlacementImplantation):
        nx, ny, rail = _position(objet, page, x, y, None)
        _refuser_zone(page, nx, ny, objet.largeur, objet.hauteur, repere_place(objet))  # zone verrouillée : refusé
        objet.x, objet.y, objet.rail = nx, ny, rail
        session.flush()
        return
    if isinstance(objet, AccessoireImplantation):
        objet.x, objet.y = _position_sur_rail(objet, objet.rail, _mm(x if objet.rail.horizontal else y))
        session.flush()
        return
    dx, dy = _mm(x) - objet.x, _mm(y) - objet.y
    suivants: list = []
    if objet.type in PORTEURS:
        suivants = occupants(objet)
    elif objet.type in ("plaque", "armoire", "porte"):
        suivants = [o for o in [*page.objets_implantation, *page.placements_implantation, *page.accessoires_implantation]
                    if o is not objet and _dedans(o, objet)]
    for o in suivants:
        o.x, o.y = _mm(o.x + dx), _mm(o.y + dy)
    objet.x, objet.y = _mm(x), _mm(y)
    session.flush()


# --- pose assistée : surface de montage, centrage, longueur jusqu'au voisin, aligner et répartir -------------------
# Comme la pose sur une surface de montage d'EPLAN Pro Panel : une plaque se centre dans son armoire, un rail ou une
# goulotte prend la longueur qui va jusqu'au bord opposé de la plaque ou jusqu'au premier profilé rencontré
# (« Länge an Montagefläche anpassen »), et une sélection s'aligne ou se répartit (« Ausrichten »). L'éditeur fait le
# même calcul pour l'aperçu (`editeur/aimant_implantation.js`, comparé par les tests).

PROFILES = ("rail", "goulotte", "jeu_barres")
"""Profilés qui arrêtent la longueur proposée d'un rail, d'une goulotte ou d'un chemin."""
ALIGNEMENTS = ("gauche", "droite", "haut", "bas", "centre", "milieu")
"""Aligner : bords gauches, droits, hauts, bas ; `centre` : centres sur une même verticale ; `milieu` : sur une même
horizontale. Référence : le rectangle qui englobe la sélection (son bord, ou son centre)."""
REPARTITIONS = ("horizontal", "vertical")


def _contient(o, x: float, y: float) -> bool:
    return (o.x - TOLERANCE <= x <= o.x + o.largeur + TOLERANCE
            and o.y - TOLERANCE <= y <= o.y + o.hauteur + TOLERANCE)


def _plus_petit(objets: Iterable[ObjetImplantation]) -> ObjetImplantation | None:
    return min(objets, key=lambda o: (o.largeur * o.hauteur, o.designation), default=None)


def armoire_sous(page: Page, x: float, y: float) -> ObjetImplantation | None:
    """Armoire de la page qui contient le point (la plus petite, si elles s'emboîtent)."""
    return _plus_petit(o for o in page.objets_implantation if o.type == "armoire" and _contient(o, x, y))


def surface_sous(page: Page, x: float, y: float) -> ObjetImplantation | None:
    """Surface de montage sous le point : la plaque qui le contient, sinon l'armoire, sinon la porte."""
    for type_ in ("plaque", "armoire", "porte"):
        o = _plus_petit(o for o in page.objets_implantation if o.type == type_ and _contient(o, x, y))
        if o is not None:
            return o
    return None


def position_centree(contenant: ObjetImplantation, largeur: float, hauteur: float) -> tuple[float, float]:
    """Coin haut gauche d'un rectangle `largeur` × `hauteur` centré dans `contenant`."""
    return _mm(contenant.x + (contenant.largeur - largeur) / 2), _mm(contenant.y + (contenant.hauteur - hauteur) / 2)


def centrer_dans_armoire(session: Session, o: ObjetImplantation) -> ObjetImplantation:
    """Centre un objet (une plaque, d'abord) dans l'armoire qui contient son centre, sinon dans la seule armoire de la
    page ; ce qui est posé dessus suit (`deplacer`). Rend l'armoire."""
    page = o.page
    verifier_implantation(page)
    if o.type == "armoire":
        raise ErreurDepot(msg("refus.implantation.centrer", designation=o.designation))
    armoires = [a for a in page.objets_implantation if a.type == "armoire"]
    a = armoire_sous(page, o.x + o.largeur / 2, o.y + o.hauteur / 2) or (armoires[0] if len(armoires) == 1 else None)
    if a is None:
        raise ErreurDepot(msg("refus.implantation.centrer.armoire", designation=o.designation))
    deplacer(session, o, *position_centree(a, o.largeur, o.hauteur))
    return a


def longueur_libre(page: Page, x: float, y: float, vertical: bool = False, profil: float = 0,
                   sauf: ObjetImplantation | None = None) -> tuple[float, ObjetImplantation] | None:
    """Longueur proposée d'un profilé dont le début (coin haut gauche) est en (`x`, `y`) et la largeur de profil
    `profil` : jusqu'au premier rail ou goulotte dont il croise la bande, devant lui, sinon jusqu'au bord opposé de la
    surface de montage sous son début (`surface_sous`). Rend (longueur, objet qui l'arrête), ou None sans surface ni
    profilé devant."""
    debut, travers = (y, x) if vertical else (x, y)
    fins: list[tuple[float, ObjetImplantation]] = []
    for o in page.objets_implantation:
        if o is sauf or o.type not in PROFILES:
            continue
        o_debut, o_travers, o_large = (o.y, o.x, o.largeur) if vertical else (o.x, o.y, o.hauteur)
        croise = min(travers + max(profil, 0), o_travers + o_large) - max(travers, o_travers)
        if croise > TOLERANCE and o_debut > debut + TOLERANCE:
            fins.append((o_debut, o))
    s = surface_sous(page, x, y)
    if s is not None:
        bord = s.y + s.hauteur if vertical else s.x + s.largeur
        if bord > debut + TOLERANCE:
            fins.append((bord, s))
    if not fins:
        return None
    fin, o = min(fins, key=lambda f: (f[0], f[1].designation))
    return _mm(fin - debut), o


def _boite(o) -> tuple[float, float, float, float]:
    return o.x, o.y, o.largeur, o.hauteur


def _rang_deplacement(o) -> int:
    """Ordre des déplacements : contenants d'abord (une armoire, puis une plaque emmènent ce qui est dessus), pour
    que chaque objet de la sélection finisse à la place calculée pour lui."""
    return {"armoire": 0, "porte": 1, "plaque": 2, "rail": 3, "jeu_barres": 3}.get(getattr(o, "type", ""), 4)


def _appliquer(session: Session, cibles: list[tuple[Any, float, float]]) -> None:
    for o, x, y in sorted(cibles, key=lambda c: _rang_deplacement(c[0])):
        if abs(o.x - x) > TOLERANCE / 2 or abs(o.y - y) > TOLERANCE / 2:
            deplacer(session, o, x, y)


def _selection(objets: list) -> None:
    if any(not isinstance(o, (ObjetImplantation, PlacementImplantation)) for o in objets):
        raise ErreurDepot(msg("refus.implantation.aligner.type"))
    pages = {o.page for o in objets}
    if len(pages) != 1:
        raise ErreurDepot(msg("refus.implantation.aligner.page"))
    verifier_implantation(pages.pop())


def aligner(session: Session, objets: list, mode: str) -> None:
    """Aligne des objets d'implantation et des appareils placés (au moins deux) sur le bord ou le centre du rectangle
    qui les englobe (`ALIGNEMENTS`). Un appareil sur un rail reste accroché à son rail."""
    if mode not in ALIGNEMENTS:
        raise ErreurDepot(msg("refus.implantation.aligner.mode", liste=", ".join(ALIGNEMENTS)))
    if len(objets) < 2:
        raise ErreurDepot(msg("refus.implantation.aligner.nombre", n=2))
    _selection(objets)
    boites = [_boite(o) for o in objets]
    x1, y1 = min(b[0] for b in boites), min(b[1] for b in boites)
    x2, y2 = max(b[0] + b[2] for b in boites), max(b[1] + b[3] for b in boites)
    cibles = []
    for o, (x, y, w, h) in zip(objets, boites):
        if mode == "gauche":
            x = x1
        elif mode == "droite":
            x = x2 - w
        elif mode == "centre":
            x = (x1 + x2) / 2 - w / 2
        elif mode == "haut":
            y = y1
        elif mode == "bas":
            y = y2 - h
        else:
            y = (y1 + y2) / 2 - h / 2
        cibles.append((o, _mm(x), _mm(y)))
    _appliquer(session, cibles)


def repartir(session: Session, objets: list, sens: str) -> None:
    """Répartit des objets (au moins trois) à intervalles égaux, horizontalement ou verticalement : les deux extrêmes
    restent, les autres se placent entre eux avec le même écart entre bords voisins (comme « Répartir » des logiciels
    de dessin)."""
    if sens not in REPARTITIONS:
        raise ErreurDepot(msg("refus.implantation.aligner.mode", liste=", ".join(REPARTITIONS)))
    if len(objets) < 3:
        raise ErreurDepot(msg("refus.implantation.aligner.nombre", n=3))
    _selection(objets)
    k = 0 if sens == "horizontal" else 1
    ordre = sorted(objets, key=lambda o: (_boite(o)[k] + _boite(o)[k + 2] / 2, str(o.id)))
    boites = [_boite(o) for o in ordre]
    debut, fin = boites[0][k], boites[-1][k] + boites[-1][k + 2]
    ecart = (fin - debut - sum(b[k + 2] for b in boites)) / (len(boites) - 1)
    cibles, pos = [], debut
    for o, b in zip(ordre, boites):
        cibles.append((o, _mm(pos), b[1]) if k == 0 else (o, b[0], _mm(pos)))
        pos += b[k + 2] + ecart
    _appliquer(session, cibles)


SENS_SERRAGE = ("debut", "fin")
"""Aligner sans écart : vers le début du rail (gauche, ou haut d'un rail vertical) ou vers sa fin."""


def serrer(session: Session, rail: ObjetImplantation, vers: str = "debut") -> list:
    """« Aligner sans écart » (« Lückenlos aufreihen » d'EPLAN) : les appareils et les accessoires d'un rail se serrent
    vers son début (gauche, ou haut d'un rail vertical) ou vers sa fin, dans leur ordre, sans trou entre eux. Les
    dégagements de montage restent (entre deux voisins, le plus grand des deux dégagements en regard, comme la pose
    après le dernier) ; le premier va au bout du rail. Un accessoire (butée, séparateur) suit sa place dans la rangée.
    Rend ce qui a bougé. Une zone verrouillée refuse le tout."""
    if not isinstance(rail, ObjetImplantation) or rail.type not in PORTEURS:
        raise ErreurDepot(msg("refus.implantation.serrer.rail", designation=getattr(rail, "designation", "?")))
    if vers not in SENS_SERRAGE:
        raise ErreurDepot(msg("refus.implantation.serrer.sens", liste=", ".join(SENS_SERRAGE)))
    verifier_implantation(rail.page)
    h = rail.horizontal
    debut_rail, fin_rail = (rail.x, rail.x + rail.largeur) if h else (rail.y, rail.y + rail.hauteur)

    def debut(q) -> float:
        return q.x if h else q.y

    def longueur(q) -> float:
        return q.largeur if h else q.hauteur

    entree, sortie = ("gauche", "droite") if h else ("haut", "bas")
    if vers == "fin":
        entree, sortie = sortie, entree
    ordre = sorted(occupants(rail), key=lambda q: (debut(q), str(q.id)), reverse=vers == "fin")
    cibles: list[tuple[Any, float]] = []
    pos, precedent = (debut_rail if vers == "debut" else fin_rail), None
    for q in ordre:
        dg = degagements_effectifs(q)
        ecart = max(degagements_effectifs(precedent)[sortie], dg[entree]) if precedent is not None else 0.0
        if vers == "debut":
            d = pos + ecart
            pos = d + longueur(q)
        else:
            d = pos - ecart - longueur(q)
            pos = d
        cibles.append((q, _mm(d)))
        precedent = q
    bouges = []
    for q, d in cibles:
        if abs(debut(q) - d) <= TOLERANCE / 2:
            continue
        x, y = (d, q.y) if h else (q.x, d)
        if isinstance(q, PlacementImplantation):
            _refuser_zone(rail.page, x, y, q.largeur, q.hauteur, repere_place(q))
        q.x, q.y = x, y
        bouges.append(q)
    session.flush()
    return bouges


def adopter_dimensions(session: Session, placements: Iterable[PlacementImplantation]) -> list[PlacementImplantation]:
    """« Mettre à jour les dimensions de l'article » d'EPLAN : les placements reprennent les dimensions actuelles de leur
    article dans la vue (rotation comprise), après un changement d'article ou de ses cotes. Sur un rail, l'appareil garde
    sa position le long du rail et se recentre dessus ; libre, il garde son centre (comme une rotation). Un placement
    aux dimensions saisies à la pose (article sans dimensions) ne change pas. Rend les placements changés ; ce qui
    chevauche ensuite un voisin est laissé aux contrôles."""
    changes = []
    for q in placements:
        verifier_implantation(q.page)
        d = dimensions(article_de(q.fonction, q.rang_article or 0), vue(q.page))
        if d is None:
            continue
        l, hh = encombrement(d, q.rotation or 0)
        if abs(l - q.largeur) <= TOLERANCE and abs(hh - q.hauteur) <= TOLERANCE:
            continue
        cx, cy = q.x + q.largeur / 2, q.y + q.hauteur / 2
        q.largeur, q.hauteur = l, hh
        if q.rail is not None:
            x, y = (q.x, None) if q.rail.horizontal else (None, q.y)
            q.x, q.y, q.rail = _position(q, q.page, x, y, q.rail)
        else:  # libre, il le reste (pas d'accrochage à un rail voisin)
            q.x, q.y = _mm(cx - l / 2), _mm(cy - hh / 2)
        changes.append(q)
    session.flush()
    return changes


def supprimer(session: Session, objet: ObjetImplantation | PlacementImplantation | AccessoireImplantation) -> None:
    """Retire un appareil placé, un accessoire ou un objet d'implantation ; les appareils d'un rail retiré restent,
    libres, et ses accessoires s'en vont avec lui (comme dans EPLAN : ils n'existent que sur un rail)."""
    page = objet.page
    verifier_implantation(page)
    fonction = objet.fonction if isinstance(objet, PlacementImplantation) else None
    if isinstance(objet, ObjetImplantation):
        for q in list(objet.appareils):
            q.rail = None
    session.delete(objet)
    session.flush()
    session.expire(page)
    if fonction is not None:
        session.expire(fonction, ["implantations"])


# --- contrôles ----------------------------------------------------------------------------------


def _ordre(placements: Iterable[PlacementImplantation]) -> list[PlacementImplantation]:
    from tableau.db.depot_schemas import cle_page

    return sorted(placements, key=lambda q: (cle_page(q.page), q.y, q.x))


def _recouvrement(a, b) -> float:
    dx = min(a.x + a.largeur, b.x + b.largeur) - max(a.x, b.x)
    dy = min(a.y + a.hauteur, b.y + b.hauteur) - max(a.y, b.y)
    return dx * dy if dx > TOLERANCE and dy > TOLERANCE else 0.0


def occupation(rail: ObjetImplantation) -> float:
    """Longueur de rail occupée par ses appareils et ses accessoires (mm) : encombrement posé, rotation comprise."""
    return round(sum(q.largeur if rail.horizontal else q.hauteur for q in occupants(rail)), 1)


def nom_occupant(q, page: Page | None = None) -> str:
    """Nom d'un appareil placé (son repère) ou d'un accessoire, d'un rail, d'une goulotte (`butée d'extrémité B1`)."""
    return repere_place(q, page) if isinstance(q, PlacementImplantation) else nom_objet(q)


def nom_objet(o) -> str:
    """`butée d'extrémité B1` : le nom du type (`NOMS`) et la désignation, traduisible dans un message."""
    return msg("implantation.nom_objet", type=msg(f"implantation.type.{o.type}"), designation=o.designation)


def nom_vue(v: str) -> str:
    """Nom d'une vue (`NOMS_VUE`), traduisible dans un message."""
    return msg(f"implantation.nom_vue.{v}")


def repere_place(q: PlacementImplantation, page: Page | None = None) -> str:
    """Repère de la fonction placée, sans la structure quand c'est celle de la page (comme EPLAN) ; un article
    supplémentaire ajoute son rang (`-K1 (2)`)."""
    f = q.fonction
    ap = f.appareil
    page = page or q.page
    meme = structure_de(ap) == {a: r for a, r in structure_de(page).items() if a != "&"}
    rang = q.rang_article or 0
    return (ap.identifiant if meme else ap.repere) + (f":{f.designation}" if f.designation else "") + (f" ({rang + 1})" if rang else "")


def nom_unite(f: Fonction, rang: int) -> str:
    """Nom d'un article à placer d'une fonction : `-K1`, `-X1:3`, `-K1 acme:HK-1` (article supplémentaire)."""
    art = article_de(f, rang)
    return f.repere + (f" {art.cle}" if rang and art is not None else "")


def controler_page_implantation(page: Page) -> list[Constat]:
    """Contrôles propres à une page d'implantation (vérifiables en ligne) : chevauchements, objets hors
    de la plaque, rails pleins, dimensions qui ne sont plus celles de l'article."""
    from tableau.db.depot_schemas import nom_page

    c: list[Constat] = []
    ou = nom_page(page)
    qs = sorted(page.placements_implantation, key=lambda q: (q.y, q.x))
    objets = page.objets_implantation
    accessoires = sorted(page.accessoires_implantation, key=lambda a: (a.y, a.x))
    poses = [*qs, *accessoires]
    for i, a in enumerate(poses):
        for b in poses[i + 1:]:
            if _recouvrement(a, b):
                c.append(avertissement("implantation.chevauchement",
                                       msg("implantation.chevauchement.se_chevauchent",
                                           nom_occupant=nom_occupant(a), nom_occupant2=nom_occupant(b)), ou))
        for g in (o for o in objets if o.type == "goulotte"):
            if _recouvrement(a, g):
                c.append(avertissement("implantation.chevauchement", msg("implantation.chevauchement.chevauche_goulotte",
                                                                         nom_occupant=nom_occupant(a), designation=g.designation), ou))
    c += _controle_degagements(qs, accessoires, [o for o in objets if o.type == "goulotte"], ou)
    for z in sorted((o for o in objets if interdit_placement(o)), key=lambda o: o.designation):
        for a in poses:  # zone verrouillée (placement interdit) : ce qui y est entré sans passer par la pose
            if _recouvrement(a, z):
                c.append(avertissement("implantation.zone_verrouillee", msg("implantation.zone_verrouillee",
                                                                            nom_occupant=nom_occupant(a), designation=z.designation), ou))
    plaques = [o for o in objets if o.type == "plaque"]
    if plaques:
        for a in [*qs, *accessoires, *(o for o in objets if o.type in ("rail", "goulotte", "jeu_barres"))]:
            if not any(_dedans(a, p) for p in plaques):
                c.append(avertissement("implantation.hors_plaque", msg("implantation.hors_plaque", nom_occupant=nom_occupant(a)), ou))
    for r in (o for o in objets if o.type == "rail"):
        occupe = occupation(r)
        if occupe > r.longueur + TOLERANCE:
            c.append(avertissement("implantation.rail_plein", msg("implantation.rail_plein.rail_plein",
                                                                  designation=r.designation, occupe=occupe, longueur=r.longueur), ou))
        for a in occupants(r):
            debut, fin = (a.x, a.x + a.largeur) if r.horizontal else (a.y, a.y + a.hauteur)
            rd, rf = (r.x, r.x + r.largeur) if r.horizontal else (r.y, r.y + r.hauteur)
            if debut < rd - TOLERANCE or fin > rf + TOLERANCE:
                c.append(avertissement("implantation.rail_plein", msg("implantation.rail_plein.depasse_rail",
                                                                      nom_occupant=nom_occupant(a), designation=r.designation), ou))
    v = vue(page)
    for a in qs:
        art = article_de(a.fonction, a.rang_article or 0)
        fixation = art.fixation if art is not None else None
        if fixation == "porte" and v == "face":
            c.append(avertissement("implantation.vue", msg("implantation.vue.article_monte", repere_place=repere_place(a), cle=art.cle), ou))
        elif fixation in FIXATIONS_RAIL and v == "porte":
            c.append(avertissement("implantation.vue", msg("implantation.vue.article_monte_rail", repere_place=repere_place(a), cle=art.cle), ou))
    contenants = [o for o in objets if o.type == ("porte" if v == "porte" else "armoire")] if v != "face" else []
    if contenants:
        cle = "implantation.depassement.porte" if v == "porte" else "implantation.depassement.armoire"
        for a in [*qs, *accessoires, *(o for o in objets if o.type not in ("armoire", "porte"))]:
            if not any(_dedans(a, o) for o in contenants):
                c.append(avertissement("implantation.depassement", msg(cle, nom=nom_occupant(a),
                                                                       liste=", ".join(o.designation for o in contenants)), ou))
    for a in qs:
        d = dimensions(article_de(a.fonction, a.rang_article or 0), v)
        if d is not None:
            l, h = encombrement(d, a.rotation or 0)
            if abs(l - a.largeur) > TOLERANCE or abs(h - a.hauteur) > TOLERANCE:
                c.append(info("implantation.dimensions", msg("implantation.dimensions",
                                                             repere_place=repere_place(a), largeur=a.largeur, hauteur=a.hauteur, l=l, h=h), ou))
    from tableau.db.depot_barres import controler_page_barres

    c += controler_page_barres(page)  # jeux de barres : appareil qui dépasse, appareil sans adaptateur
    return c


def empietement(q: PlacementImplantation, b) -> tuple[str, float, float] | None:
    """`b` (appareil placé, accessoire, goulotte : son corps, pas ses dégagements) entre dans les dégagements de `q`
    sans chevaucher `q` lui-même (le chevauchement est un autre contrôle) : (côté, écart, dégagement requis) du côté le
    plus en défaut ; None sinon."""
    zone = zone_degagement(q)
    if zone is None or b is q:
        return None
    x0, y0, x1, y1 = zone
    dx = min(x1, b.x + b.largeur) - max(x0, b.x)
    dy = min(y1, b.y + b.hauteur) - max(y0, b.y)
    if dx <= TOLERANCE or dy <= TOLERANCE or _recouvrement(q, b):
        return None
    d = degagements_effectifs(q)
    ecarts = {"droite": b.x - (q.x + q.largeur), "gauche": q.x - (b.x + b.largeur),
              "bas": b.y - (q.y + q.hauteur), "haut": q.y - (b.y + b.hauteur)}
    defauts = [(cote, e) for cote, e in ecarts.items() if e > -TOLERANCE and d[cote] - e > TOLERANCE]
    if not defauts:
        return None
    cote, e = max(defauts, key=lambda x: (d[x[0]] - x[1]) / d[x[0]])
    return cote, _mm(max(e, 0.0)), d[cote]


def _controle_degagements(qs: list[PlacementImplantation], accessoires: list, goulottes: list, ou: str) -> list[Constat]:
    """`implantation.degagement` : un appareil placé, un accessoire de rail ou une goulotte dans les dégagements de
    montage d'un appareil (« Einbauabstand » d'EPLAN, compté par sa vérification de collision). Deux dégagements peuvent
    se recouvrir : seul le corps de l'autre compte."""
    c: list[Constat] = []
    for q in qs:
        if zone_degagement(q) is None:
            continue
        for b in [*qs, *accessoires, *goulottes]:
            e = empietement(q, b)
            if e is not None:
                cote, ecart, requis = e
                c.append(avertissement("implantation.degagement", msg(
                    "implantation.degagement", nom=nom_occupant(b), repere_place=repere_place(q),
                    cote=msg(_LIBELLE_COTE[cote]), ecart=Nombre(ecart), requis=Nombre(requis)), ou))
    return c


def controler_implantation(session: Session, projet: Projet) -> list[Constat]:
    from tableau.db.depot_schemas import nom_page

    liste = pages_implantation(session, projet)
    c: list[Constat] = []
    par_fonction: dict = {}
    for page in liste:
        for q in sorted(page.placements_implantation, key=lambda q: (q.y, q.x)):
            par_fonction.setdefault((q.fonction_id, q.rang_article or 0, famille_vue(page)), []).append(q)
    for (_f, rang, _famille), qs in par_fonction.items():
        if len(qs) > 1:
            art = article_de(qs[0].fonction, rang)
            pages = ", ".join(nom_page(q.page) for q in qs)
            texte = (msg("implantation.doublon.article", cle=art.cle, n=len(qs), pages=pages) if rang and art is not None
                     else msg("implantation.doublon", n=len(qs), pages=pages))
            c.append(avertissement("implantation.doublon", texte, qs[0].fonction.repere))
    for page in liste:
        c += controler_page_implantation(page)
    from tableau.db.depot_3d import controler_lieux

    c += controler_lieux(session, liste)  # Pro Panel : collisions et vues de côté, par lieu de montage
    from tableau.db.depot_thermique import controler_thermique

    c += controler_thermique(session, projet)  # conception thermique : température intérieure au-dessus de l'admise
    vus: set = set()
    # Appareil d'armoire (article d'armoire) : placé dès que son armoire est posée en vue de face du lieu.
    for page in liste:
        if vue(page) == "face":
            vus.update(ap.id for o in page.objets_implantation if (ap := appareil_de_l_armoire(projet, page, o)))
    for page in liste:
        for ap in appareils_du_lieu(projet, page):
            if ap.id in vus:
                continue
            vus.add(ap.id)
            fs = fonctions_placables(ap)
            sans = [f for f in fs if dimensions(article_de(f)) is None]
            # placé aux dimensions saisies à la pose : plus à signaler (il n'est pas non plus « non placé »)
            for art in dict.fromkeys(article_de(f) for f in sans if not placements_article(f, 0, "montage")):
                c.append(avertissement("implantation.sans_dimensions", msg("implantation.sans_dimensions", cle=art.cle),
                                       ap.repere))
            # Un placement par article (comme EPLAN) : l'appareil est placé quand tous ses articles le sont.
            tout = [(f, r) for f in fs for r, _a in unites(f) if not (r == 0 and f in sans)]
            libres = [(f, r) for f, r in tout if not placements_article(f, r, "montage")]
            if libres:
                plusieurs = any(len(unites(f)) > 1 for f in fs)

                def nom(f: Fonction, r: int) -> str:
                    base = f.designation or f.nom
                    art = article_de(f, r)
                    return f"{base} ({art.cle})" if plusieurs and art is not None else base

                liste = ", ".join(nom(f, r) for f, r in libres)
                if len(tout) == 1:
                    texte = msg("implantation.non_place")
                elif plusieurs:
                    texte = msg("implantation.non_place.articles", n=len(libres), total=len(tout), liste=liste)
                else:
                    texte = msg("implantation.non_place.fonctions", n=len(libres), total=len(fs), liste=liste)
                c.append(info("implantation.non_place", texte, ap.repere))
    return c


# --- navigateur d'implantation, rapports ---------------------------------------------------------------


def _objet(o: ObjetImplantation) -> dict[str, Any]:
    from tableau.db.depot_schemas import nom_page

    return {"id": str(o.id), "type": o.type, "nom": NOMS[o.type], "designation": o.designation, "page": str(o.page_id),
            "nom_page": nom_page(o.page), "x": o.x, "y": o.y, "largeur": o.largeur, "hauteur": o.hauteur,
            "longueur": o.longueur if o.type in LINEAIRES else None,
            "orientation": ("horizontale" if o.horizontal else "verticale") if o.type in LINEAIRES else None,
            "article": o.article.cle if o.article else None, "reference": o.article.reference if o.article else None,
            "appareils": len(o.appareils) if o.type in PORTEURS else None,
            "accessoires": len(o.accessoires) if o.type == "rail" else None,
            "rail": None, "occupe": occupation(o) if o.type in PORTEURS else None, "epaisseur": None, "source": None,
            "z": (o.proprietes or {}).get("z", Z_CHEMIN) if o.type == "chemin" else None,
            "z2": (o.proprietes or {}).get("z2") if o.type == "chemin" else None,
            "section_utile": (o.proprietes or {}).get("section_utile") if o.type == "chemin" else None,
            **({"z": (o.proprietes or {}).get("z", Z_CHEMIN), "z2": (o.proprietes or {}).get("z2", -Z_ARRIERE),
                "capacite": (o.proprietes or {}).get("capacite"),
                "longueur_supplementaire": (o.proprietes or {}).get("longueur_supplementaire")} if o.type == "passage" else {}),
            **(dict(zip(("z", "z2"), profondeurs_plage(o.proprietes), strict=True)) if o.type == "plage" else {}),
            **({"portee": portee_zone(o)} if o.type == "zone_interdite" else {}),
            **({"legende": mode_legende(o), "legende_x": (o.proprietes or {}).get("legende_x"),
                "legende_y": (o.proprietes or {}).get("legende_y")} if o.type in SURFACES_LEGENDE else {}),
            "forme": forme_decoupe(o) if o.type == "decoupe" else None,
            "points": (o.proprietes or {}).get("points") if o.type == "decoupe" and forme_decoupe(o) == "contour" else None,
            **(_jeu_barres(o) if o.type == "jeu_barres" else {})}


def _jeu_barres(o: ObjetImplantation) -> dict[str, Any]:
    from tableau.db.depot_barres import decrire_jeu_barres

    return decrire_jeu_barres(o)


def _accessoire(a: AccessoireImplantation) -> dict[str, Any]:
    """Accessoire de rail, décrit comme un objet d'implantation (même collection de rapport)."""
    from tableau.db.depot_schemas import nom_page

    return {"id": str(a.id), "type": a.type, "nom": NOMS[a.type], "designation": a.designation, "page": str(a.page_id),
            "nom_page": nom_page(a.page), "x": a.x, "y": a.y, "largeur": a.largeur, "hauteur": a.hauteur,
            "longueur": None, "orientation": None,
            "article": a.article.cle if a.article else None, "reference": a.article.reference if a.article else None,
            "appareils": None, "accessoires": None, "rail": a.rail.designation, "occupe": None,
            "epaisseur": a.largeur if a.rail.horizontal else a.hauteur,
            "source": _cle_source(a.source) if a.source is not None else None, "z": None, "z2": None, "section_utile": None,
            "forme": None, "points": None}


def _degagements_place(q: PlacementImplantation) -> dict[str, Any]:
    """Dégagements d'un appareil placé pour l'API : `degagements` (vus de face avant rotation), `degagements_propres`
    (ceux du placement, sinon de l'article), `degagements_article`, `degagements_effectifs` (sur la page)."""
    return {"degagements": degagements_source(q), "degagements_propres": q.degagements is not None,
            "degagements_article": degagements_article(article_de(q.fonction, q.rang_article or 0)),
            "degagements_effectifs": degagements_effectifs(q)}


def lire_page(session: Session, page: Page) -> dict[str, Any]:
    """Navigateur d'implantation d'une page : échelle, objets, et les appareils de son lieu de montage avec leurs
    fonctions placables, placées (ici ou ailleurs) ou non."""
    from tableau.db.depot_schemas import nom_page
    from tableau.db.nomenclature import texte_langue

    langue = page.projet.langue
    v, famille = vue(page), famille_vue(page)
    appareils = []
    for ap in appareils_du_lieu(page.projet, page):
        fonctions = []
        for f in fonctions_placables(ap):
            plusieurs = len(f.articles) > 1
            for rang, art in unites(f, v):
                d = dimensions(art, v)
                fonctions.append({
                    "id": str(f.id), "rang": rang, "cle": f"{f.id}:{rang}", "repere": f.repere, "nom": f.nom,
                    "nom_affiche": nom_affiche(f, LANGUE.get()), "designation": f.designation, "article": art.cle if art else None,
                    "reference": art.reference if art else None, "principal": rang == 0, "plusieurs": plusieurs,
                    "fixation": art.fixation if art else None, "largeur": d[0] if d else None, "hauteur": d[1] if d else None,
                    "degagements": degagements_article(art) if v not in VUES_COTE else dict.fromkeys(COTES, 0.0),
                    "placements": [{"id": str(q.id), "page": str(q.page_id), "nom_page": nom_page(q.page), "x": q.x, "y": q.y,
                                    "largeur": q.largeur, "hauteur": q.hauteur, "rotation": q.rotation or 0, "vue": vue(q.page),
                                    "rail": q.rail.designation if q.rail else None,
                                    "adaptateur": q.adaptateur.cle if q.adaptateur is not None else None,
                                    **_poles_place(q), **_degagements_place(q)}
                                   for q in _ordre(placements_article(f, rang, famille))],
                })
        appareils.append({"id": str(ap.id), "repere": ap.repere, "libelle": texte_langue(ap.libelle, langue) or "",
                          "bornier": est_bornier(ap), "fonctions": fonctions,
                          "place": all(x["placements"] for x in fonctions)})
    return {"id": str(page.id), "nom": nom_page(page), "echelle": echelle(page), "texte_echelle": texte_echelle(page),
            "vue": v, "nom_vue": NOMS_VUE[v],
            "cotes": bool(page.cotes), "lieu": page.lieu.texte if page.lieu else None, "origine": list(origine(page)),
            "objets": [_objet(o) for o in sorted(page.objets_implantation, key=lambda o: o.designation)],
            "accessoires": [_accessoire(a) for a in sorted(page.accessoires_implantation, key=lambda a: a.designation)],
            "appareils": appareils}


def _poles_place(q: PlacementImplantation) -> dict[str, Any]:
    """Pôles du jeu de barres pris par l'appareil placé (`poles_barres` : choisis ; `poles_pris` : effectifs)."""
    from tableau.db.depot_barres import decrire_poles

    return decrire_poles(q)


def lignes(session: Session, projet: Projet, garde: Callable[[str], bool], filtre: dict[str, str], langue: str,
           defaut: str | None) -> tuple[list[dict], list[dict]]:
    """Collections `implantation` (une ligne par appareil placé, ou à placer : fonction placable non placée) et
    `objets_implantation` (armoires, plaques, rails, goulottes, avec la longueur des rails et des goulottes)."""
    from tableau.db.depot_schemas import nom_page
    from tableau.db.nomenclature import texte_langue

    appareils: list[dict] = []
    for ap in sorted(projet.appareils, key=lambda a: a.repere):
        if not garde(ap.repere):
            continue
        for f, rang in ((f, r) for f in fonctions_placables(ap) for r, _a in unites(f)):
            art = article_de(f, rang)
            d = dimensions(art)
            base = {"appareil": ap.repere, "repere": f.repere, "rang_article": rang, "structure": texte_structure(ap),
                    "libelle": texte_langue(ap.libelle, langue, defaut), "article": art.cle if art else None,
                    "reference": art.reference if art else None,
                    "designation": texte_langue(art.designation, langue, defaut) if art else None,
                    "fixation": art.fixation if art else None,
                    "profondeur": (art.dimensions or {}).get("profondeur") if art else None, "placable": d is not None}
            places = placements_article(f, rang)
            if not placements_article(f, rang, "montage"):
                appareils.append({**base, "place": False, "page": None, "vue": None, "x": None, "y": None, "rotation": 0,
                                  "largeur": d[0] if d else None, "hauteur": d[1] if d else None, "rail": None,
                                  "adaptateur": None, "poles_barres": None})
            for q in _ordre(places):
                appareils.append({**base, "place": True, "page": nom_page(q.page), "vue": vue(q.page), "x": q.x, "y": q.y,
                                  "largeur": q.largeur, "hauteur": q.hauteur, "rotation": q.rotation or 0,
                                  "rail": q.rail.designation if q.rail else None,
                                  "adaptateur": q.adaptateur.cle if q.adaptateur is not None and sur_jeu_barres(q) else None,
                                  "poles_barres": _poles_place(q)["poles_pris"]})
    objets: list[dict] = []
    for page in pages_implantation(session, projet):
        if not dans_structure(page, filtre):
            continue
        for o in [*sorted((o for o in page.objets_implantation if o.type not in ("chemin", "zone_interdite", "plage")),
                          key=lambda o: o.designation),
                  *sorted(page.accessoires_implantation, key=lambda a: a.designation)]:
            accessoire = isinstance(o, AccessoireImplantation)  # chemin, plage de routage, zone interdite : rien à fournir
            x = _accessoire(o) if accessoire else _objet(o)
            art = o.article
            objets.append({**x, "structure": texte_structure(page), "page": x["nom_page"], "vue": vue(page),
                           "longueur_m": None if accessoire or o.type not in ("rail", "goulotte", "jeu_barres") else round(o.longueur / 1000, 4),
                           "libelle_article": texte_langue(art.designation, langue, defaut) if art else None})
    return appareils, objets


def appareil_de_l_armoire(projet: Projet, page: Page, o) -> Appareil | None:
    """Appareil du lieu de montage qui porte l'article de cette armoire (« + Appareil depuis un article » avec un
    article d'armoire) : l'armoire posée en est la représentation, comme un appareil placé ; il est compté une
    fois, avec son repère."""
    if getattr(o, "type", None) != "armoire" or o.article is None:
        return None
    return next((ap for ap in appareils_du_lieu(projet, page)
                 if any(af.article is o.article for f in fonctions_placables(ap) for af in f.articles)), None)


def positions_nomenclature(session: Session, projet: Projet, filtre: dict[str, str]) -> Iterable[tuple[Page, Any]]:
    """Objets d'implantation et accessoires de rail portant un article, pour la nomenclature (pages dans le
    filtre de structure) : rail et goulotte en mètres, le reste à la pièce. Ne sont pas repris : un accessoire
    posé depuis la liste d'accessoires d'un article (`source`, déjà compté avec cet article), une armoire posée
    ailleurs qu'en vue de face (porte, côté : une représentation de plus de l'armoire du lieu) et une armoire qui
    représente un appareil (`appareil_de_l_armoire` : comptée avec l'appareil)."""
    for page in pages_implantation(session, projet):
        if dans_structure(page, filtre):
            for o in [*sorted(page.objets_implantation, key=lambda o: o.designation),
                      *sorted(page.accessoires_implantation, key=lambda a: a.designation)]:
                if getattr(o, "type", None) == "jeu_barres":  # barres et supports : l'un ou l'autre article suffit
                    if o.article is not None or (o.proprietes or {}).get("article_support"):
                        yield page, o
                    continue
                if o.article is None or getattr(o, "source", None) is not None:
                    continue
                if getattr(o, "type", None) == "armoire" and (vue(page) != "face" or appareil_de_l_armoire(projet, page, o)):
                    continue
                yield page, o


__all__ = [
    "INCHANGE", "ajouter_accessoire", "ajouter_objet", "appareil_de_l_armoire", "appareils_du_lieu", "article_de", "articles_de", "changer_article", "controler_implantation",
    "deplacer", "dimensions", "echelle", "encombrement", "est_placable", "contour_decoupe", "forme_decoupe", "famille_vue", "fonction_par_repere", "fonctions_placables",
    "lignes", "lire_echelle", "lire_page", "lire_rotation", "lire_vue", "nom_occupant", "nom_unite", "objet_par_designation",
    "occupants", "occupation", "origine", "pages_implantation", "placements_article", "placer_appareil", "placer_fonction",
    "poser_propositions", "positions_nomenclature", "propositions", "rail_par_designation", "rail_sous", "redimensionner",
    "regler_chemin", "regler_decoupe", "sur_jeu_barres", "PORTEURS", "JEU_BARRES_DEFAUT", "regler_page", "supprimer", "texte_echelle", "tourner", "unites", "vue",
]
