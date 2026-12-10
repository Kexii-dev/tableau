"""Schéma d'un profil et de son standard (modèle §1).

C'est le format des données qu'une organisation fournit. Le noyau ne contient
aucune de ces valeurs : il les lit, les contrôle et les applique.

Les noms de champs suivent `docs/architecture/modele-de-donnees.md`.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from tableau.constats import Gravite

# Texte multilingue : {"de": "...", "fr": "..."}
Textes = dict[str, str]

CODE = r"^[A-Za-z0-9][A-Za-z0-9_.\-]*$"
"""Motif d'un code. Pydantic (`Field(pattern=CODE)`, moteur Rust) lit `$` comme la fin du texte ; en Python, `$`
admet un saut de ligne final : toujours `re.fullmatch(CODE, …)`, jamais `re.match`."""


class Modele(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --- Organisation ---------------------------------------------------------


class Organisation(Modele):
    nom: str
    langues: list[str] = Field(min_length=1)
    langue_defaut: str
    equipes: list[str] = []

    @model_validator(mode="after")
    def _langue_defaut_connue(self) -> Organisation:
        if self.langue_defaut not in self.langues:
            raise ValueError(f"langue_defaut {self.langue_defaut!r} absente de langues {self.langues}")
        return self


# --- Repérage -------------------------------------------------------------


class Prefixes(Modele):
    fonction: str = "="
    emplacement: str = "+"
    produit: str = "-"
    borne: str = ":"


class SyntaxeAncienne(Modele):
    """Ancienne syntaxe de repère, pour convertir les schémas repris (par exemple `21K5`)."""

    code: str = Field(pattern=CODE)
    gabarit: str
    description: Textes = {}


class RegleReperage(Modele):
    syntaxe_produit: str = "-{lettre}{n}"
    prefixes: Prefixes = Prefixes()
    syntaxe_renvoi: str = "/{folio}.{colonne}"
    portee_unicite: Literal["structure", "projet"] = "structure"
    """Numérotation proposée par structure (`=`, `+`…) ou sur tout le projet."""
    politique_deplacement: Literal["conserve", "renumerote"] = "conserve"
    numerotation: Literal["premier_libre", "suivant_max"] = "premier_libre"
    syntaxes_anciennes: list[SyntaxeAncienne] = []
    sous_reperes: bool = True
    """Repères subordonnés admis (IEC 81346, plusieurs niveaux de l'aspect produit, comme le « DT subordonné »
    d'EPLAN) : `-W1-X1`, chaque niveau dans la syntaxe produit. Les fiches d'un câble confectionné se repèrent
    ainsi sous leur câble."""
    imbrication: list[Literal["appareils", "borniers", "fiches", "cables"]] = ["appareils", "borniers", "fiches", "cables"]
    """Appareils **imbriqués** dans une boîte noire (onglet « Vererbung », groupe « Schachteln » des propriétés de projet
    d'EPLAN : « Allgemeine Geräte », « Klemmenleisten », « Stecker », « Kabel ») : un appareil de ces catégories dont un
    symbole est posé dans la boîte noire d'un autre appareil en prend le repère (`-H1` dans `-U1` : `-U1-H1`). Vide :
    aucune imbrication. Il faut aussi `sous_reperes`."""
    exemples_valides: list[str] = []
    exemples_invalides: list[str] = []


class LettreClasse(Modele):
    lettre: str = Field(pattern=r"^[A-Z]{1,3}$")
    libelle: Textes
    edition_ref: str | None = None
    categories_articles: list[str] = []
    definitions: list[str] = []
    """Définitions de fonction (code ou type) de cette lettre, comme l'affectation des lettres d'identification aux
    définitions de fonction d'EPLAN : un symbole posé sans appareil (« pose d'abord ») prend cette lettre. À défaut,
    la lettre vient des articles du profil dont le modèle de fonctions utilise la définition (`depot_pose`)."""


OrdreNumerotationReperes = Literal["page", "structure", "lecture"]

JETONS_REPERE = {"lettre", "n", "blatt", "seite", "folio", "colonne"}
"""Jetons qu'une syntaxe de repère peut recevoir : la lettre de classe, le compteur, le numéro de page
(`blatt`, `seite` ou `folio`, selon le nom choisi dans la syntaxe) et la colonne du folio."""


class RegleNumerotationReperes(Modele):
    """Numérotation d'ensemble des repères d'appareil (« Betriebsmittel nummerieren » d'EPLAN).

    Le **format** du repère reste celui du repérage (`syntaxe_produit`) : la commande ne fait que
    choisir l'ordre de parcours et le compteur, comme la configuration de numérotation d'EPLAN."""

    ordre: OrdreNumerotationReperes = "structure"
    """Parcours et portée du compteur : `page` (compteur remis à zéro à chaque page, pour une syntaxe
    qui porte le numéro de folio), `structure` (par structure, comme `portee_unicite`) ou `lecture`
    (un seul compteur par lettre sur tout le projet). Dans chaque groupe, les appareils sont pris
    dans l'ordre de lecture : page, puis haut → bas, puis gauche → droite."""
    debut: int = Field(default=1, ge=0)
    pas: int = Field(default=1, ge=1)
    conserver_manuels: bool = True
    """Les repères posés à la main gardent leur numéro (« manuell vergebene BMK beibehalten »)."""
    exclure_lettres: list[str] = []
    """Lettres de classe laissées telles quelles (par exemple `W` pour garder les numéros de câble)."""
    a_la_pose: Literal["numero", "marque"] = "numero"
    """Numérotation en ligne (« Online-Nummerierung » d'EPLAN, réglage « à l'insertion d'un symbole ») : le repère
    proposé quand un symbole est posé sans appareil prend le numéro suivant (`numero`) ou le numéro suivant marqué « ? »
    (`marque`, `-?K3`, attribué ensuite par la numérotation des repères manquants). « Laisser vide » d'EPLAN n'existe
    pas : toute fonction appartient à un appareil repéré."""


# --- Conducteurs ----------------------------------------------------------


class Couleur(Modele):
    code: str = Field(pattern=r"^[A-Z]{2,6}$")
    libelle: Textes
    base_iec60757: str | None = None


class PalierSection(Modele):
    i_max: float = Field(gt=0)
    section: float = Field(gt=0)


class RegleSection(Modele):
    """Soit une table (I ≤ i_max → section), soit une formule en `I`."""

    table: list[PalierSection] | None = None
    formule: str | None = None
    sections_normalisees: list[float] | None = None

    @model_validator(mode="after")
    def _une_seule_forme(self) -> RegleSection:
        if (self.table is None) == (self.formule is None):
            raise ValueError("une règle de section a soit `table`, soit `formule`")
        return self


Nature = Literal["AC", "DC"]


class RegleConducteur(Modele):
    nature: Nature
    role: str = Field(pattern=CODE)
    couleur: str
    ordre: int
    libelle: Textes = {}


class Conducteurs(Modele):
    regles: list[RegleConducteur] = []
    sections: dict[Nature, RegleSection] = {}
    couleurs_supplementaires: list[Couleur] = []


class RegleNomPotentiel(Modele):
    gabarit: str = "{tension} {source}"


# --- Liaisons (numérotation, comme « Verbindungen nummerieren » d'EPLAN) ----

SchemaNumerotation = Literal["connexion", "reseau", "signal", "potentiel", "page_colonne", "depart_arrivee"]
"""Portée (« Bereich » d'EPLAN) et forme du numéro : un numéro par connexion, par réseau (« Netz »), par signal, par
potentiel ; ou un numéro tiré de la page et de la colonne, ou du départ et de l'arrivée."""

GABARITS_NUMEROTATION: dict[str, str] = {
    "connexion": "{n}",
    "reseau": "{n}",
    "signal": "{n}",
    "potentiel": "{n}",
    "page_colonne": "{page}{colonne}.{n}",
    "depart_arrivee": "{depart}/{arrivee}",
}
"""Gabarit par défaut de chaque schéma de numérotation."""

JETONS_NUMEROTATION = {"n", "page", "colonne", "ligne", "potentiel", "structure", "depart", "arrivee", "depart_appareil",
                       "arrivee_appareil", "depart_point", "arrivee_point", "arrivee_page", "arrivee_colonne"}


RemiseAZero = Literal["structure", "page", "colonne"]
REMISES_A_ZERO = ("structure", "page", "colonne")
"""Critères de remise à zéro du compteur de la numérotation des liaisons (`FormatLiaisons.remise_a_zero`)."""

PointsParConnexion = Literal["connexion", "segment", "page", "extremites"]
"""Nombre de points de définition posés par connexion (« Platzierung » d'EPLAN) : une fois par connexion (premier
tronçon), sur chaque tronçon, une fois par page (premier tronçon de chaque page), aux deux bouts (premier et dernier
tronçon)."""


class FormatLiaisons(Modele):
    """Format de numérotation : schéma, gabarit et premier numéro."""

    type: SchemaNumerotation = "connexion"
    gabarit: str | None = None
    """Jetons : `{n}` (compteur), `{page}`, `{colonne}`, `{ligne}` (de la source), `{potentiel}`, `{structure}` ;
    point de départ et d'arrivée : `{depart}`, `{arrivee}` (désignations `-K1:13`), `{depart_appareil}`,
    `{arrivee_appareil}` (repères `-K1`), `{depart_point}`, `{arrivee_point}` (marquages `13`), `{arrivee_page}`,
    `{arrivee_colonne}` ; `{colonne}` est le chemin du cadre (sa ligne en sens de report horizontal, NFPA). Défaut
    selon le schéma : `{n}`, `{page}{colonne}.{n}` pour `page_colonne`,
    `{depart}/{arrivee}` pour `depart_arrivee`."""
    debut: int = Field(default=1, ge=0)
    remise_a_zero: list[RemiseAZero] = []
    """Plage de remise à zéro du compteur (« Zählerrücksetzbereich » d'EPLAN) : le compteur `{n}` repart de `debut` à
    chaque changement de structure (`structure`, repère de structure de la page de la source), de page (`page`) ou de
    colonne (`colonne`, chemin du cadre) de la source. Vide : un compteur pour tout le projet ; le schéma
    `page_colonne` remet toujours à zéro par page et colonne. Le gabarit doit porter le critère (`{page}`…), sinon
    les numéros se répètent et le compteur saute les numéros pris."""

    @property
    def gabarit_effectif(self) -> str:
        return self.gabarit if self.gabarit is not None else GABARITS_NUMEROTATION[self.type]

    @property
    def remise_effective(self) -> tuple[str, ...]:
        """Critères de remise à zéro du compteur, dans l'ordre structure, page, colonne."""
        voulus = set(self.remise_a_zero) | ({"page", "colonne"} if self.type == "page_colonne" else set())
        return tuple(k for k in REMISES_A_ZERO if k in voulus)


PorteeGroupe = Literal["automate", "bornes", "fiches", "pe", "appareil", "generale"]
"""Portée d'un groupe de formats (les « Verbindungsgruppen » d'EPLAN) : liaisons raccordées à un point de connexion
automate, à une borne, à une broche de fiche, liaisons d'un potentiel de rôle PE, liaisons raccordées à un appareil
choisi (`appareils`, motifs `-K*`), toutes les autres (`generale`)."""


class GroupeFormat(FormatLiaisons):
    """Groupe de formats (Formatgruppe d'EPLAN) : un format pour les liaisons d'une portée. Les groupes sont traités
    dans l'ordre de la liste ; une liaison prend le premier groupe dont la portée la concerne, les autres le format
    général."""

    portee: PorteeGroupe
    appareils: list[str] = []
    """Portée `appareil` : identifiants ou repères des appareils (`-K*`, `=A1+S01-Q1` ; `*` et `?` admis)."""

    @model_validator(mode="after")
    def _appareils(self) -> GroupeFormat:
        if self.portee == "appareil" and not self.appareils:
            raise ValueError("groupe de formats de portée `appareil` : `appareils` (motifs des repères) requis")
        if self.portee != "appareil" and self.appareils:
            raise ValueError("`appareils` ne sert qu'à un groupe de formats de portée `appareil`")
        return self


class RegleNumerotationLiaisons(FormatLiaisons):
    """Numérotation des liaisons : un numéro par connexion (`connexion`), le même numéro pour toutes
    les connexions d'un réseau (`reseau`, « Netz » d'EPLAN : les connexions reliées par leurs points, arrêtées aux
    bornes, aux broches et aux points des fonctions, sauf extension de réseau), d'un signal (`signal`) ou d'un
    potentiel (`potentiel`), un numéro tiré de la page et de la colonne de la
    source de la connexion (`page_colonne`, compteur `{n}` par page et colonne), ou un numéro formé des
    désignations des deux bouts (`depart_arrivee`, comme les formats « Quelle / Ziel » d'EPLAN :
    `-K1:13/-X1:2`).

    `groupes` : groupes de formats par portée (Formatgruppen d'EPLAN), traités dans l'ordre ; le format de la règle
    elle-même vaut pour les liaisons qu'aucun groupe ne prend (les « liaisons générales », numérotées en dernier).
    `ecraser_bornes` : la désignation d'une borne prend le numéro de la première liaison qui y est raccordée
    (option « Klemmenbezeichnungen überschreiben » d'EPLAN) ; `ecraser_interruptions` : la clé des interruptions prend
    le numéro de la liaison qui y passe (toutes les interruptions de même clé ensemble).

    `extension_reseau` : fonctions au-delà desquelles un réseau continue (« Netzerweiterung » d'EPLAN, pour la portée
    `reseau`) : `bornes`, `fiches` (broches, et leur contrepartie appariée), ou un code de définition de fonction."""

    groupes: list[GroupeFormat] = []
    ecraser_bornes: bool = False
    ecraser_interruptions: bool = False
    extension_reseau: list[str] = []
    exclure_types: list[Literal["liaison", "pont", "barre"]] = ["pont"]
    """Types de connexion non numérotés (un pont câblé n'a pas de représentation où poser le numéro) ; une connexion
    portée par une barre de phase (`barre`) ne l'est jamais."""
    exclure_roles: list[str] = []
    """Rôles de potentiel non numérotés (par exemple `PE`)."""
    points: PointsParConnexion = "connexion"
    """Points de définition posés par connexion (« Platzierung » d'EPLAN) : `connexion` (un, sur le premier tronçon
    propre à la connexion), `segment` (un sur chaque tronçon propre à la connexion), `page` (un par page où elle passe),
    `extremites` (le premier et le dernier tronçon, près de la source et de la cible). Les tronçons partagés avec une
    autre connexion (dérivation) ne reçoivent un point qu'à défaut d'autre."""

    def formats(self) -> list[GroupeFormat]:
        """Groupes de formats dans l'ordre de traitement, le format général en dernier (s'il n'est pas déjà donné par
        un groupe `generale`)."""
        groupes = list(self.groupes)
        if not any(g.portee == "generale" for g in groupes):
            groupes.append(GroupeFormat(portee="generale", type=self.type, gabarit=self.gabarit, debut=self.debut,
                                        remise_a_zero=self.remise_a_zero))
        return groupes

    @property
    def par_potentiel(self) -> bool:
        """Un format au moins numérote par potentiel, signal ou réseau (des numéros en double y sont voulus ; un réseau
        et un signal sont des parties d'un potentiel)."""
        return any(t in PORTEES_PARTAGEES for t in (self.type, *(g.type for g in self.groupes)))


PORTEES_PARTAGEES = ("reseau", "signal", "potentiel")
"""Portées où plusieurs connexions partagent un numéro."""


RepresentationNoeud = Literal["point", "t"]


class RegleLiaisons(Modele):
    numerotation: RegleNumerotationLiaisons = RegleNumerotationLiaisons()
    noeuds: RepresentationNoeud = "point"
    """Représentation des dérivations en T : `point` (le point de connexion, « Als Punkt darstellen » d'EPLAN) ou
    `t` (la dérivation dessinée en T, « mit Zielfestlegung »). Une double dérivation garde toujours son point (un
    croisement sans point n'est pas relié, CEI 60617)."""


def champs_gabarit(texte: str) -> set[str]:
    """Champs `{nom}` d'un gabarit (`{{` et `}}` : accolades littérales)."""
    import re

    return {m.group(1) for m in re.finditer(r"\{\{|\}\}|\{([^{}]*)\}", texte) if m.group(1) is not None}


CHAMPS_FIL = frozenset({"rang", "numero", "de", "vers", "de_appareil", "vers_appareil", "de_point", "vers_point",
                        "potentiel", "couleur", "couleur_libelle", "section", "diametre", "embout", "longueur", "longueur_m",
                        "lieu", "chemin", "repere_de", "repere_vers", "repere_milieu", "projet", "machine"})
"""Champs d'une ligne de fil : colonnes d'une machine de confection des fils et champs des textes de repérage
(`repere_*` : pas dans les textes de repérage eux-mêmes)."""
COLONNES_FIL_DEFAUT = ("rang", "numero", "de", "vers", "couleur", "section", "longueur", "embout", "repere_de",
                       "repere_vers", "repere_milieu", "lieu", "chemin")


class ReperesFil(Modele):
    """Textes de repérage d'un fil pour l'impression des repères (« Beschriftung » de la confection des fils d'EPLAN :
    jusqu'à trois textes, au bout source, au bout cible et au milieu ; un texte vide n'est pas imprimé). Gabarits à
    champs `{numero}`, `{de}`, `{vers}`, `{de_appareil}`, `{vers_appareil}`, `{de_point}`, `{vers_point}`,
    `{potentiel}`, `{couleur}`, `{section}`, `{lieu}`. Défaut : repérage de destination (au bout source, le point où
    va le fil ; au bout cible, celui d'où il vient), l'usage d'un repère « Ziel » d'armoire."""

    de: str = "{vers}"
    vers: str = "{de}"
    milieu: str = ""

    @model_validator(mode="after")
    def _champs(self) -> ReperesFil:
        inconnus = set().union(*(champs_gabarit(t) for t in (self.de, self.vers, self.milieu))) - (
            CHAMPS_FIL - {"repere_de", "repere_vers", "repere_milieu"})
        if inconnus:
            raise ValueError(f"repères de fil : champ(s) inconnu(s) : {', '.join(sorted(inconnus))}")
        return self


class MachineFils(Modele):
    """Machine de confection des fils (« Drahtkonfektionierung » d'EPLAN : un schéma par machine) : le fichier qu'elle
    lit, une ligne par fil routé, ses **colonnes** (champs de `CHAMPS_FIL`), son séparateur et son encodage, ses
    **limites** (longueur et section : un fil plus court sort à la longueur minimale, un fil plus long ou d'une section
    hors limites n'est pas écrit, comme EPLAN) et ses **textes de repérage** (sinon ceux de `routage.reperes`).

    C'est la « liste de fils générale » configurable d'EPLAN ; l'import par modèle du Rittal Wire Terminal (modèle fait
    dans Wire Cockpit) lit un tel CSV. Les formats propres de Komax (Zeta), Schleuniger, CadCabel, Metzner et
    Steinhauer PWA ne sont pas documentés publiquement et ne sont pas écrits."""

    libelle: Textes = {}
    """Nom lisible de la machine, par langue ; à défaut, le nom de la clé."""
    colonnes: list[str] = Field(default=list(COLONNES_FIL_DEFAUT), min_length=1)
    entete: bool = True
    """Première ligne : les noms des colonnes."""
    separateur: Literal[";", ",", "\t", "|"] = ";"
    separateur_decimal: Literal[".", ","] = "."
    decimales: int = Field(default=0, ge=0, le=3)
    """Décimales des longueurs (mm)."""
    longueur_min: float = Field(default=1.0, ge=0)
    longueur_max: float = Field(default=150000.0, gt=0)
    section_min: float = Field(default=0.0, ge=0)
    section_max: float = Field(default=50.0, gt=0)
    """Limites de la machine (mm, mm²) ; défauts : ceux de la liste de fils générale d'EPLAN."""
    reperes: ReperesFil | None = None
    fichier: str = "{projet}-fils-{machine}"
    """Nom du fichier (sans extension) : champs `{projet}`, `{machine}`."""
    extension: str = Field(default="csv", pattern=r"^[A-Za-z0-9_]{1,10}$")
    fin_de_ligne: Literal["lf", "crlf"] = "crlf"
    encodage: Literal["utf-8", "utf-8-sig", "ascii", "cp1252"] = "utf-8"

    @model_validator(mode="after")
    def _coherence(self) -> MachineFils:
        inconnues = set(self.colonnes) - CHAMPS_FIL
        if inconnues:
            raise ValueError(f"machine de fils : colonne(s) inconnue(s) : {', '.join(sorted(inconnues))}")
        if champs_gabarit(self.fichier) - {"projet", "machine"}:
            raise ValueError("machine de fils : `fichier` n'admet que les champs {projet} et {machine}")
        if self.longueur_min > self.longueur_max or self.section_min > self.section_max:
            raise ValueError("machine de fils : limite minimale au-dessus de la maximale")
        return self


class RegleRoutage(Modele):
    """Routage des fils dans les goulottes et les chemins de routage (Pro Panel, comme les réglages « Verbindungen
    routen » d'EPLAN). Longueurs en mm, sections en mm²."""

    reserve: float = Field(default=100.0, ge=0)
    """Réserve de raccordement ajoutée à **chaque extrémité** d'un fil (la « Anschlusspunkt-Zusatzlänge » d'EPLAN) ;
    un article la remplace par sa `reserve_raccordement` ou celle d'un point (`raccordements`)."""
    longueur_supplementaire: float = Field(default=0.0, ge=0)
    """Longueur ajoutée une fois à chaque fil (le « globaler Längenzuschlag » d'EPLAN)."""
    distance_max: float = Field(default=150.0, gt=0)
    """Distance maximale (orthogonale, mm) d'un point de raccordement au bord de la goulotte ou au chemin de routage
    le plus proche ; au-delà, la connexion est non routable."""
    tolerance_goulottes: float = Field(default=5.0, ge=0)
    """Écart franchi entre deux goulottes voisines (« Abstandstoleranz für angrenzende Kabelkanäle », 5 mm par défaut
    dans EPLAN)."""
    remplissage_max: float = Field(default=80.0, gt=0, le=100)
    """Limite de remplissage d'une goulotte (% de la section utile ; « Füllgrenze », 80 % dans EPLAN)."""
    remplissage_alerte: float = Field(default=70.0, gt=0, le=100)
    """Seuil d'alerte de remplissage (« Warnung ab », 70 % dans EPLAN)."""
    diametres: dict[float, float] = {}
    """Section (mm²) → diamètre extérieur du fil (mm), en plus des valeurs typiques du noyau (fil souple H05V-K,
    H07V-K)."""
    embouts: dict[float, str] = {}
    """Section (mm²) → embout de câblage à sertir (Aderendhülse) : repris dans la liste des fils routés."""
    longueur_passage: float = Field(default=2.0, ge=0)
    """Longueur ajoutée à un fil chaque fois qu'il traverse un passage de câblage (« Zusatzlänge
    Verdrahtungsdurchbrüche » d'EPLAN, 2 mm par défaut) ; un passage la remplace par la sienne."""
    rayon_facteur: float = Field(default=4.0, ge=0)
    """Rayon de courbure minimal d'un fil ou d'un câble dont l'article n'en donne pas (`rayon_courbure`), en
    multiple de son diamètre extérieur (4 × d par défaut, l'usage pour un conducteur souple ; 0 : aucun)."""
    courbure_longueur: bool = False
    """Rayon de courbure minimal pris en compte dans la longueur (« Minimalen Biegeradius bei Längenberechnung
    berücksichtigen » d'EPLAN) : chaque coude est raccourci de 2·r·tan(θ/2) − r·θ (0,43 r pour un coude de 90°)."""
    diagonale_section: float = Field(default=0.0, ge=0)
    """Section (mm²) à partir de laquelle un fil rejoint son porteur **en diagonale**, en ligne droite, au lieu de
    partir orthogonalement du point de raccordement (« Diagonaler Verbindungsverlauf ab Verbindungsquerschnitt »
    d'EPLAN : une forte section se plie mal) ; un câble suit la plus forte section de ses conducteurs. 0 : jamais."""
    trace_plage: Literal["diagonal", "orthogonal"] = "diagonal"
    """Pose d'un fil dans une plage de routage, de son entrée à sa sortie (« Verlegeart im Verlegebereich » d'EPLAN) :
    `diagonal`, au plus court (défaut, comme EPLAN), ou `orthogonal`, le long des axes (plus long, plus ordonné)."""
    reperes: ReperesFil = ReperesFil()
    """Textes de repérage des fils (bout source, bout cible, milieu) : liste des fils routés et machines de fils."""
    machines_fils: dict[str, MachineFils] = {}
    """Machines de confection des fils (nom → machine), comme les schémas de « Drahtkonfektionierung » d'EPLAN."""

    @model_validator(mode="after")
    def _seuils(self) -> RegleRoutage:
        if self.remplissage_alerte > self.remplissage_max:
            raise ValueError("routage : le seuil d'alerte de remplissage dépasse la limite")
        return self


class UsinageRemplacement(Modele):
    """Usinage de remplacement d'une exception de perçage : type et cotes (celles du type)."""

    type: Literal["trou", "taraudage", "decoupe_ronde", "decoupe_rectangulaire"]
    diametre: float | None = Field(default=None, gt=0)
    largeur: float | None = Field(default=None, gt=0)
    hauteur: float | None = Field(default=None, gt=0)
    rayon: float | None = Field(default=None, ge=0)
    filetage: str | None = None

    @model_validator(mode="after")
    def _cotes(self) -> UsinageRemplacement:
        if self.type == "decoupe_rectangulaire" and not (self.largeur and self.hauteur):
            raise ValueError("remplacement : découpe rectangulaire sans `largeur` ni `hauteur`")
        if self.type in ("trou", "decoupe_ronde") and not self.diametre:
            raise ValueError(f"remplacement : {self.type} sans `diametre`")
        if self.type == "taraudage" and not self.filetage:
            raise ValueError("remplacement : taraudage sans `filetage`")
        return self


class ExceptionPercage(Modele):
    """Exception de perçage d'une machine (« Bohrausnahme » d'un format d'export NC d'EPLAN) : l'usinage d'origine
    (type et cotes données ; une cote absente : toutes) que la machine ne sait pas faire est remplacé par `par`, ou
    fait par le sous-programme `programme` de la machine (« NC-Programmersatz », par exemple le fraisage circulaire
    d'un taraudage M20)."""

    type: Literal["trou", "taraudage", "decoupe_ronde", "decoupe_rectangulaire", "decoupe_contour"]
    diametre: float | None = Field(default=None, gt=0)
    largeur: float | None = Field(default=None, gt=0)
    hauteur: float | None = Field(default=None, gt=0)
    rayon: float | None = Field(default=None, ge=0)
    filetage: str | None = None
    par: UsinageRemplacement | None = None
    programme: str | None = Field(default=None, min_length=1, max_length=60)

    @model_validator(mode="after")
    def _un_remplacement(self) -> ExceptionPercage:
        if (self.par is None) == (self.programme is None):
            raise ValueError("exception de perçage : `par` (usinage de remplacement) ou `programme`, l'un des deux")
        return self


TYPES_LIGNES_NC = ("trou", "taraudage", "decoupe_ronde", "decoupe_rectangulaire", "decoupe_contour", "sommet", "programme")
"""Usinages (et lignes de détail) qu'un gabarit de lignes de post-processeur sait écrire."""
CHAMPS_GABARIT_NC = frozenset({
    # fichier (en-tête, pied, nom de fichier)
    "projet", "lieu", "piece", "type_piece", "largeur_piece", "hauteur_piece", "epaisseur", "nombre", "machine", "unite",
    # usinage
    "numero", "type", "x", "y", "diametre", "largeur", "hauteur", "rayon", "filetage", "pas", "profondeur", "z",
    "programme", "outil", "source", "sommets",
    # sommet d'un contour libre
    "i", "sx", "sy"})
"""Champs `{nom}` admis dans un gabarit de lignes (et dans le nom de fichier) d'un post-processeur."""


class OutilMachine(Modele):
    """Outil d'une machine d'usinage (onglet « Werkzeuge » d'une machine NC d'EPLAN) : `foret` (trou, découpe ronde
    du même diamètre), `taraud` (taraudage de son `filetage`, pré-percé au foret `avant_trou` s'il est donné),
    `fraise` (découpes rectangulaires, rondes et contours libres, au plus grand diamètre qui passe)."""

    numero: int = Field(ge=0, le=9999)
    """Numéro de l'outil dans le magasin de la machine (`T`)."""
    type: Literal["foret", "taraud", "fraise"]
    diametre: float = Field(gt=0)
    filetage: str | None = None
    pas: float | None = Field(default=None, gt=0)
    """Pas du taraud (mm) ; défaut : pas gros métrique ISO du filetage."""
    avant_trou: float | None = Field(default=None, gt=0)
    vitesse: float | None = Field(default=None, gt=0)
    """Vitesse de broche (tr/min, `S`)."""
    avance: float | None = Field(default=None, gt=0)
    """Avance (mm/min, `F`)."""
    nom: str | None = None

    @model_validator(mode="after")
    def _taraud(self) -> OutilMachine:
        if self.type == "taraud" and not self.filetage:
            raise ValueError("outil : un taraud demande son `filetage`")
        return self


class GabaritNC(Modele):
    """Post-processeur générique : lignes du fichier d'une pièce, à adapter au format de la machine. Chaque ligne est
    un gabarit à champs `{x}`, `{y}`, `{diametre}`… (`CHAMPS_GABARIT_NC` ; `{{` et `}}` : accolades) ; `lignes`
    donne la ou les lignes de chaque type d'usinage (un type absent : l'usinage n'est pas écrit et c'est signalé),
    `sommet` celles de chaque sommet d'un contour libre (après la ligne de la découpe), `programme` celles d'un
    usinage confié à un sous-programme de la machine."""

    entete: list[str] = []
    lignes: dict[Literal["trou", "taraudage", "decoupe_ronde", "decoupe_rectangulaire", "decoupe_contour", "sommet",
                         "programme"], str | list[str]] = {}
    pied: list[str] = []

    @model_validator(mode="after")
    def _champs(self) -> GabaritNC:
        textes = [*self.entete, *self.pied, *(x for v in self.lignes.values() for x in ([v] if isinstance(v, str) else v))]
        inconnus = set().union(*(champs_gabarit(t) for t in textes)) - CHAMPS_GABARIT_NC if textes else set()
        if inconnus:
            raise ValueError(f"gabarit NC : champ(s) inconnu(s) {', '.join(sorted(inconnus))} "
                             f"(admis : {', '.join(sorted(CHAMPS_GABARIT_NC))})")
        return self


class DxfUsinage(Modele):
    """Trous et taraudages du DXF d'une machine au format `dxf` (onglets « Bohrungen » et « Gewinde » de l'export NC
    DXF d'EPLAN) : la machine lit la position au centre du cercle et, selon le cas, le diamètre dans un texte posé à
    ce centre. Repère au centre et texte sont sur le calque de l'usinage (TROUS, TARAUDAGES)."""

    centres: bool = False
    """Point (entité POINT) au centre de chaque trou et taraudage."""
    textes: bool = False
    """Texte du diamètre (`prefixe` + diamètre en mm) au centre de chaque trou et taraudage."""
    prefixe: str = Field(default="D", max_length=10)
    hauteur_texte: float = Field(default=2.5, gt=0)
    taraudage: Literal["nominal", "noyau"] = "nominal"
    """Diamètre d'un taraudage (cercle et texte) : nominal (M5 → 5) ou trou de noyau (DIN 13-1 : nominal − pas,
    pas gros ISO sauf pas fin écrit `M6x0,75` ; M5 → 4,2)."""


class MachineUsinage(Modele):
    """Machine d'usinage et son post-processeur (Pro Panel, suite : formats machine), comme une machine NC configurée
    d'EPLAN : le **format** du fichier qu'elle lit, l'**origine** et l'**orientation** de la pièce sur la machine,
    l'**unité**, les **outils**, les **exceptions de perçage** (Bohrausnahmen).

    Formats : `csv` (CSV générique), `dxf` (un DXF par pièce : calques TROUS, TARAUDAGES, DECOUPES, CONTOUR, comme
    l'export « NC DXF » d'EPLAN ; les cotes restent celles de la pièce), `gcode` (ISO 6983 / RS-274 : cycles de
    perçage G81 et de taraudage G84 ou G33.1, fraisage des découpes au centre de l'outil), `gabarit` (lignes à
    adapter, `gabarit`). Les formats propres de Rittal Perforex BC / LC et de Steinhauer (.CNC) ne sont pas
    documentés publiquement : `gabarit` les approche.

    Repère de la machine : la pièce (repère usuel : coin bas gauche, x à droite, y en haut) est d'abord retournée
    (`miroir` : x inversé, la porte usinée depuis l'intérieur), puis tournée de `rotation` degrés (sens
    trigonométrique, la pièce reposée dans le quadrant positif), puis son coin `origine` devient le zéro, décalé de
    `decalage` (position zéro de la machine, mm), enfin les cotes passent dans `unite`."""

    libelle: Textes = {}
    """Nom lisible de la machine, par langue (`{fr: Centre d'usinage, de: Bearbeitungszentrum, …}`), comme le nom d'un post-processeur
    d'EPLAN (« Rittal Perforex BC », « Steinhauer ») : c'est lui que l'éditeur affiche ; à défaut, le nom de la clé."""
    format: Literal["csv", "dxf", "gcode", "gabarit"] = "csv"
    origine: Literal["bas_gauche", "haut_gauche", "bas_droite", "haut_droite", "centre"] = "bas_gauche"
    decalage: tuple[float, float] = (0.0, 0.0)
    rotation: Literal[0, 90, 180, 270] = 0
    miroir: bool = False
    unite: Literal["mm", "in"] = "mm"
    decimales: int = Field(default=3, ge=0, le=6)
    separateur_decimal: Literal[".", ","] = "."
    """Séparateur décimal (le « CNC mit Dezimalpunkt / Dezimalkomma » du format Steinhauer d'EPLAN)."""
    epaisseur: float = Field(default=2.0, gt=0)
    """Épaisseur de la tôle (mm) : profondeur d'un usinage débouchant, plus `depassement`."""
    depassement: float = Field(default=0.5, ge=0)
    securite: float = Field(default=5.0, gt=0)
    """Hauteur de sécurité au-dessus de la pièce (mm) : déplacements rapides et plan de retrait des cycles."""
    taraudage: Literal["G84", "G33.1"] = "G84"
    """Cycle de taraudage du G-code : G84 (ISO 6983, Fanuc, Siemens en mode ISO) ou G33.1 (LinuxCNC)."""
    appel_programme: str = "M98 P{programme}"
    """Ligne G-code d'appel du sous-programme d'une exception de perçage (`o{programme} call` pour LinuxCNC)."""
    outils: list[OutilMachine] = []
    exceptions: list[ExceptionPercage] = []
    gabarit: GabaritNC | None = None
    dxf: DxfUsinage = DxfUsinage()
    """Format `dxf` : repère au centre et texte du diamètre des trous et taraudages, diamètre des taraudages."""
    fichier: str = "{projet}{lieu}-{piece}"
    """Nom du fichier d'une pièce (sans extension), comme « Dateinamen erzeugen » d'EPLAN : champs `{projet}`,
    `{lieu}`, `{piece}`, `{type_piece}`, `{machine}`, `{nombre}` (numéro d'ordre)."""
    extension: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_]{1,10}$")
    """Extension des fichiers ; défaut : celle du format (`csv`, `dxf`, `nc`, `txt`)."""
    fin_de_ligne: Literal["lf", "crlf"] = "lf"
    encodage: Literal["utf-8", "ascii", "cp1252"] = "utf-8"

    @model_validator(mode="before")
    @classmethod
    def _liste(cls, v):
        return {"exceptions": v} if isinstance(v, list) else v

    @model_validator(mode="after")
    def _coherence(self) -> MachineUsinage:
        if self.format == "gabarit" and self.gabarit is None:
            raise ValueError("machine : le format `gabarit` demande son `gabarit` de lignes")
        inconnus = (champs_gabarit(self.fichier) | champs_gabarit(self.appel_programme)) - CHAMPS_GABARIT_NC
        if inconnus:
            raise ValueError(f"machine : champ(s) inconnu(s) dans `fichier` ou `appel_programme` : {', '.join(sorted(inconnus))}")
        numeros = [o.numero for o in self.outils]
        if len(numeros) != len(set(numeros)):
            raise ValueError("machine : deux outils du même numéro")
        return self


class RegleUsinage(Modele):
    """Usinages des pièces (plaque de montage, porte, parois) tirés des gabarits de perçage des articles (Pro Panel,
    étape 3). Longueurs en mm."""

    distance_bord: float = Field(default=10.0, ge=0)
    """Distance minimale entre un usinage et le bord de sa pièce (pli de la porte, cadre de la plaque) : plus près,
    `implantation.usinage_bord`."""
    ecart_min: float = Field(default=0.0, ge=0)
    """Matière minimale entre deux usinages d'une même pièce : moins, `implantation.usinage_chevauchement` (0 : ils
    ne doivent pas se recouvrir)."""
    machines: dict[str, MachineUsinage] = {}
    """Machines d'usinage (nom → machine : format de sortie et post-processeur, exceptions de perçage), comme les
    machines NC configurées d'EPLAN (« COMPANY.NCLog.<type>.<machine> »). Une liste seule vaut `exceptions` (les
    « Bohrausnahmen ») d'une machine au format CSV."""


# --- Révision et cartouche ------------------------------------------------


class EtapeVisa(Modele):
    code: str = Field(pattern=CODE)
    libelle: Textes = {}


VISAS_DEFAUT = (
    EtapeVisa(code="etabli", libelle={"fr": "Établi", "de": "Erstellt", "en": "Drawn"}),
    EtapeVisa(code="verifie", libelle={"fr": "Vérifié", "de": "Geprüft", "en": "Checked"}),
    EtapeVisa(code="approuve", libelle={"fr": "Approuvé", "de": "Freigegeben", "en": "Approved"}),
)


class RegleRevision(Modele):
    """Indice `{majeur}.{mineur}` : 0.x en brouillon, 1.0 à la première validation, puis +0.1.

    **Compteur en lettres** (élément compteur « alphanumérique » d'EPLAN) : `lettres_majeur` (ou `lettres_mineur`)
    donne la liste des lettres du compteur ; il avance comme les colonnes d'un tableur (`A`, `B`… `Z`, `AA`, `AB`…,
    ou avec `AKS` : `A`, `K`, `S`, `AA`, `AK`…). La valeur 0 s'écrit `0`. Un format sans `{mineur}` (`{majeur}` seul,
    indices A, B, C des cartouches) n'a pas d'indice de brouillon : chaque validation passe à la lettre suivante,
    un brouillon n'a pas d'indice publié."""

    format: str = "{majeur}.{mineur}"
    majeur_brouillon: int = 0
    premier_majeur: int = 1
    brouillon_apres_validation: Literal["sans_indice", "mineur"] = "sans_indice"
    lettres_majeur: str = Field(default="", max_length=26)
    """Compteur du majeur en lettres : la liste de ses lettres (`ABCDEFGHJKLMNPRSTUVWXYZ`) ; vide : chiffres."""
    lettres_mineur: str = Field(default="", max_length=26)
    """Compteur du mineur en lettres ; vide : chiffres."""
    visas: list[EtapeVisa] = list(VISAS_DEFAUT)
    """Circuit de visas, dans l'ordre. Il est **proposé, pas imposé** : une révision non visée est signalée."""

    @model_validator(mode="after")
    def _compteurs(self) -> RegleRevision:
        for champ in ("lettres_majeur", "lettres_mineur"):
            lettres = getattr(self, champ)
            if lettres and (not lettres.isalpha() or not lettres.isascii() or len(set(lettres)) != len(lettres)):
                raise ValueError(f"`{champ}` : des lettres (A à Z), chacune une fois")
        return self


class RegleTraduction(Modele):
    """Réglages de la traduction du projet (« Einstellungen: Übersetzung » d'EPLAN)."""

    segment: Literal["entree", "phrase", "mot"] = "entree"
    """Segment, comme EPLAN : `entree` (le texte entier est une clé), `phrase` (phrase par phrase), `mot` (phrase,
    sinon mot par mot). Il règle aussi les segments exportés pour la traduction (liste des mots manquants)."""
    separateurs: str = Field(default="", max_length=10)
    """Séparateurs de mots supplémentaires (`-`, `/`), en segment `mot` seulement (« Zusätzliche Worttrenner »)."""
    casse: bool = False
    """Respecter la casse (« Gross-/Kleinschreibung beachten » d'EPLAN) : un segment n'est trouvé que si sa casse est
    celle du dictionnaire ; sans (défaut, comme EPLAN), la recherche ignore la casse."""
    casse_sortie: Literal["dictionnaire", "majuscules", "minuscules", "initiale"] = "dictionnaire"
    """Casse des traductions écrites : celle du dictionnaire (défaut), majuscules, minuscules, ou première lettre en
    majuscule, comme les réglages de sortie de la traduction d'EPLAN."""
    a_la_saisie: bool = False
    """Traduction à la saisie (« Bei Eingabe übersetzen » d'EPLAN, désactivée par défaut) : un texte multilingue saisi
    (description de structure, libellé d'appareil ou de fonction, nom de page, texte libre) reçoit aussitôt les autres
    langues du projet depuis le dictionnaire. Chaque projet peut la changer (`Projet.traduction_saisie`)."""

    @model_validator(mode="after")
    def _separateurs(self) -> RegleTraduction:
        if self.separateurs and (self.segment != "mot" or any(c.isalnum() or c.isspace() for c in self.separateurs)):
            raise ValueError("`separateurs` : des signes (`-`, `/`), en segment `mot` seulement")
        return self


class AffichageBornes(Modele):
    """Textes d'une borne sur le schéma, comme l'affichage des bornes d'EPLAN (« BMK (sichtbar) », agencement des
    propriétés) : sur une suite de bornes contiguës du même bornier, le repère complet n'est écrit qu'à la première."""

    repere: Literal["premiere", "toutes"] = "premiere"
    """`premiere` (défaut) : repère complet (`=A1+S01-X1:1`) à la première borne d'une suite contiguë du même bornier
    sur la page, désignation seule (`:2`, `:3`) aux suivantes ; `toutes` : le repère complet à chaque borne."""
    article: bool = False
    """Référence d'article écrite à côté de la borne (défaut : non ; chaque symbole placé peut la montrer)."""
    vertical: bool = False
    """Textes de la borne écrits verticalement, lus de bas en haut (défaut : non ; réglable par symbole placé)."""


PROPRIETES_AFFICHABLES = ("repere", "libelle", "technique", "adresse", "points", "article", "renvois")
"""Propriétés d'une fonction écrites près de son symbole (onglet « Anzeige » d'EPLAN), en plus des propriétés libres
`prop.<nom>` : repère (Betriebsmittelkennzeichen), texte de fonction (Funktionstext), caractéristiques techniques
(Technische Kenngrössen, propriété libre `technique`), adresse et mnémonique d'un point automate, désignations des
points de connexion (Anschlussbezeichnungen), référence d'article, renvois croisés."""
POSITIONS_BLOC = ("droite", "gauche", "haut", "bas")
"""Place du bloc de propriétés autour du symbole."""
ALIGNEMENTS_BLOC = ("gauche", "centre", "droite")
"""Alignement des lignes dans le bloc de propriétés."""


def propriete_affichable(cle: str) -> bool:
    """Clé d'une propriété affichable : une de `PROPRIETES_AFFICHABLES`, `prop.<nom>` (propriété libre) ou
    `bloc.<nom>` (propriété de bloc du standard)."""
    if cle in PROPRIETES_AFFICHABLES:
        return True
    nom = cle[5:] if cle.startswith(("prop.", "bloc.")) else ""
    return bool(nom) and len(nom) <= 60 and not any(c in nom for c in ";\n\r\t")


RACINES_BLOC = ("repere", "identifiant", "designation", "libelle", "technique", "article", "fabricant", "adresse",
                "mnemonique", "points", "prop", "appareil", "fonction", "page", "projet")
"""Noms lus par l'expression d'une propriété de bloc : textes de la fonction (repère complet, identifiant, désignation,
texte de fonction, caractéristiques techniques, référence et fabricant de l'article, adresse et mnémonique automate,
désignations des points), `prop` (propriétés libres de la fonction, à défaut de l'appareil : `prop.tension`),
`appareil` (`libelle`, `proprietes`, `structure`), `fonction` (`nom`, `proprietes`), `page` (`numero`, `proprietes`),
`projet` (`code`, `titre`, `proprietes`)."""


class BlocPropriete(Modele):
    """Propriété de bloc (« Blockeigenschaft » d'EPLAN) : plusieurs propriétés mises en forme ensemble par une
    expression (`joindre`, `defaut`, `remplacer`, conditions), écrite près du symbole par `bloc.<nom>` comme une autre
    propriété affichée (`affichage.proprietes`, ou le réglage d'un symbole placé)."""

    nom: str = Field(pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")
    libelle: Textes = {}
    """Nom montré dans la liste des propriétés affichées ; à défaut le nom."""
    valeur: str = Field(min_length=1)
    """Expression de valeur (comme les colonnes de rapport), sur `RACINES_BLOC`. Vide ou `None` : rien n'est écrit."""

    @field_validator("valeur")
    @classmethod
    def _expression(cls, v: str) -> str:
        from tableau.expressions import verifier_valeur

        problemes = verifier_valeur(v, set(RACINES_BLOC))
        if problemes:
            raise ValueError("; ".join(str(p) for p in problemes))
        return v


class RegleAffichage(Modele):
    """Affichage des textes de propriétés sur les pages de schéma."""

    bornes: AffichageBornes = AffichageBornes()
    proprietes: list[str] = ["repere", "adresse", "article", "renvois"]
    """Propriétés écrites par défaut près d'un symbole, dans l'ordre (« Eigenschaftsanordnung » par défaut d'EPLAN) :
    `PROPRIETES_AFFICHABLES` ou `prop.<nom>` ; chaque symbole placé peut la changer (`PlacementSymbole.textes`)."""
    position: Literal["droite", "gauche", "haut", "bas"] = "droite"
    """Place par défaut du bloc de propriétés : à droite du symbole (défaut), à gauche, au-dessus, au-dessous."""
    alignement: Literal["gauche", "centre", "droite"] | None = None
    """Alignement des lignes du bloc ; vide : selon la place (à gauche à droite du symbole, à droite à sa gauche,
    centré au-dessus et au-dessous)."""
    blocs: list[BlocPropriete] = []
    """Propriétés de bloc (« Blockeigenschaften » d'EPLAN), affichables par `bloc.<nom>`."""

    @model_validator(mode="after")
    def _blocs_connus(self) -> RegleAffichage:
        noms = [b.nom for b in self.blocs]
        if len(set(noms)) != len(noms):
            raise ValueError("propriété de bloc définie deux fois")
        inconnus = [c for c in self.proprietes if c.startswith("bloc.") and c[5:] not in noms]
        if inconnus:
            raise ValueError(f"propriétés de bloc inconnues : {', '.join(inconnus)}")
        return self

    @field_validator("proprietes")
    @classmethod
    def _proprietes(cls, v: list[str]) -> list[str]:
        faux = [c for c in v if not propriete_affichable(c)]
        if faux:
            raise ValueError(f"propriétés inconnues : {', '.join(faux)} (attendu : {', '.join(PROPRIETES_AFFICHABLES)}, prop.<nom>)")
        if len(set(v)) != len(v):
            raise ValueError("propriété écrite deux fois")
        return v


class GrilleFolio(Modele):
    colonnes: list[str] = Field(min_length=1)
    lignes: list[str] = Field(min_length=1)


class ChampCartouche(Modele):
    code: str = Field(pattern=CODE)
    source: str
    """Donnée liée, par exemple `projet.titre` ou `revision.indice` : jamais saisie à la main."""
    libelle: Textes = {}


class RepriseRepere(Modele):
    """Reprise du repère (« BMK-Übernahme ») réglée par le cadre, comme les propriétés du Plotrahmen d'EPLAN."""

    gost: bool = False
    """« BMK-Übernahme: Suchrichtung GOST-konform » : la recherche part de la droite (au-dessous en sens alternatif et
    sur une page de vue d'ensemble) au lieu de la gauche (au-dessus)."""
    boites_seulement: bool = False
    """« BMK-Übernahme: Nur aus Kästen » pour toute la page : un symbole sans repère ne reprend que celui de la boîte
    noire qui le contient ; hors d'une boîte, rien à reprendre."""


class GabaritCartouche(Modele):
    code: str = Field(pattern=CODE)
    format: Literal["A4", "A3", "A2", "A1", "A0"]
    orientation: Literal["paysage", "portrait"] = "paysage"
    grille: GrilleFolio
    champs: list[ChampCartouche] = []
    textes_fixes: dict[str, str] = {}
    reprise: RepriseRepere | None = Field(default=None, exclude_if=lambda v: v is None)
    """Reprise du repère sur les pages de ce cadre (absente : IEC, depuis la gauche, toutes les fonctions)."""
    sens_report: Literal["vertical", "horizontal"] = Field(default="vertical", exclude_if=lambda v: v == "vertical")
    """Sens de report (« Berichtsrichtung » du cadre d'EPLAN, `FRAME_EVALUATION_DIRECTION`) : `vertical` (IEC, GOST :
    un chemin par colonne) ou `horizontal` (d'ordinaire NFPA : un chemin par **ligne**) ; les renvois croisés, les
    jetons de repère `{colonne}` et les lieux des messages donnent le chemin."""


# --- Gabarits d'export (modèle §1, GabaritExport) ---------------------------

CELLULE = r"^[A-Z]{1,3}[1-9][0-9]*$"


class _Valeur(Modele):
    """Soit `valeur` (expression, voir `expressions.evaluer_valeur`), soit `texte` (constante)."""

    valeur: str | None = None
    texte: str | None = None

    @model_validator(mode="after")
    def _une_forme(self):
        if self.valeur is not None and self.texte is not None:
            raise ValueError("soit `valeur` (expression), soit `texte` (constante)")
        return self


class ColonneExport(_Valeur):
    entete: str
    largeur: float | None = Field(default=None, gt=0)
    format: str | None = None
    """Format de nombre ou de date du tableur (`0`, `0.00`, `dd.mm.yyyy`)."""


class CelluleExport(_Valeur):
    cellule: str = Field(pattern=CELLULE)
    fusion: str | None = Field(default=None, pattern=r"^[A-Z]{1,3}[1-9][0-9]*:[A-Z]{1,3}[1-9][0-9]*$")
    gras: bool = False
    taille: float | None = Field(default=None, gt=0)
    format: str | None = None


class TableauExport(Modele):
    source: str = Field(pattern=CODE)
    """Collection parcourue (`lignes`, `revisions`…) ; chaque élément est `ligne` dans les expressions."""
    origine: str = Field(default="A1", pattern=CELLULE)
    """Cellule de la ligne d'en-tête."""
    entete: bool = True
    entete_gras: bool = True
    filtre: str | None = None
    colonnes: list[ColonneExport] = Field(min_length=1)


class FeuilleExport(Modele):
    nom: str | None = None
    nom_valeur: str | None = None
    """Expression du nom de la feuille (31 caractères au plus en xlsx)."""
    cellules: list[CelluleExport] = []
    tableau: TableauExport | None = None
    paysage: bool = False


class GabaritExport(Modele):
    code: str = Field(pattern=CODE)
    type: str = Field(pattern=CODE)
    """Source des données : `nomenclature`, `registre_noms`… (voir `tableau.exports.sources`)."""
    libelle: Textes = {}
    formats: list[Literal["xlsx", "csv"]] = Field(default=["xlsx"], min_length=1)
    nom_fichier: str | None = None
    """Expression du nom de fichier, sans extension."""
    feuilles: list[FeuilleExport] = Field(min_length=1)
    delimiteur: str = Field(default=";", min_length=1, max_length=1)
    encodage: Literal["utf-8", "utf-8-sig", "cp1252"] = "utf-8-sig"
    options: dict[str, str | int | float | bool] = {}
    """Options de la source : `regrouper` (une position par repère sur plusieurs armoires), `optionnels`…"""


# --- Formulaires de rapport (pages de rapport, comme les formulaires d'EPLAN) ---------


class ColonneFormulaire(_Valeur):
    valeur: str | Textes | None = None
    """Expression de la cellule : une seule, ou une par langue (`{fr: …, de: …}`) prise dans la langue de sortie."""
    entete: str | Textes
    """En-tête de la colonne : un texte, ou un texte par langue (`{fr: Page, de: Seite}`) écrit dans la langue de
    sortie, comme les textes multilingues d'un formulaire d'EPLAN."""
    largeur: float = Field(default=1, gt=0)
    """Part de la largeur utile de la page (les largeurs sont relatives)."""
    alignement: Literal["gauche", "centre", "droite"] = "gauche"
    lien: Literal["page"] | None = None
    """`page` : la cellule porte un nom de page (`=A1+S01/21`) et renvoie à cette page (PDF navigable,
    saut de page dans l'éditeur)."""


class ChampFormulaire(_Valeur):
    """Champ de l'en-tête de page : un libellé et une valeur (`groupe` donne la valeur du groupe courant)."""

    libelle: str | Textes
    """Un texte, ou un texte par langue (`{fr: Projet, de: Projekt}`) écrit dans la langue de sortie."""
    valeur: str | Textes | None = None
    """Expression du champ : une seule, ou une par langue (`{fr: 'defaut(structure.filtre, "tout le projet")', de: …}`)
    prise dans la langue de sortie."""


UsageFormulaire = Literal["rapport", "garde"]


class Formulaire(Modele):
    """Mise en page d'un rapport ou d'une page de garde sur des pages du projet. Comme dans EPLAN, le
    formulaire dit **comment** les données s'écrivent (colonnes, en-tête, saut de page) ; le rapport du
    projet dit **quoi** (filtre de structure) et **où** (structure et numéro des pages générées).

    `usage: garde` est le formulaire de la **page de garde** (Deckblatt) : pas de tableau, un titre, les
    champs de l'en-tête (titre, client, dates, visas…) et un logo facultatif, relus du projet à chaque
    rendu (une page de garde n'est pas « générée » comme un rapport)."""

    code: str = Field(pattern=CODE)
    usage: UsageFormulaire = "rapport"
    type: str = Field(pattern=CODE)
    """Source des données, comme pour les gabarits d'export (`nomenclature`, `schema`, `projet`)."""
    source: str | None = Field(default=None, pattern=CODE)
    """Rapport : collection écrite, une ligne par élément (`ligne` dans les expressions)."""
    libelle: Textes = {}
    titre: str | Textes | None = None
    """Expression du nom des pages générées, ou une par langue (calculée dans la langue de sortie, et dans chaque
    langue du projet pour les noms de page) ; à défaut le libellé du formulaire."""
    cartouche: str | None = None
    """Gabarit de cartouche des pages ; à défaut le premier du standard."""
    filtre: str | None = None
    tri: list[str] = []
    """Expressions de tri, dans l'ordre ; à défaut l'ordre de la collection."""
    groupe: str | Textes | None = None
    """Expression : une nouvelle page à chaque changement de valeur (un plan par bornier, par câble) ; ou une par
    langue, quand le texte du groupe porte des mots (« emplacement », « Steckplatz »)."""
    entete: list[ChampFormulaire] = []
    """Champs écrits en tête de page ; pour une page de garde, les données du projet qu'elle porte."""
    colonnes: list[ColonneFormulaire] = []
    hauteur_ligne: float = Field(default=5, gt=2)
    taille_texte: float = Field(default=2.5, gt=0.5)
    logo: str | None = None
    """Page de garde : logo en SVG normalisé (même règle que la géométrie d'un symbole), placé en haut
    à droite de la zone de dessin."""
    dessin: Literal["plan_percage"] | None = Field(default=None, exclude_if=lambda v: v is None)
    """Rapport : une **page dessinée** par groupe, avant ses pages de tableau. `plan_percage` (source `usinages`,
    groupé par pièce) : le plan de perçage coté de la pièce, à l'échelle de la page, comme le Bohrplan d'EPLAN."""
    options: dict[str, str | int | float | bool] = {}

    @model_validator(mode="after")
    def _usage(self) -> Formulaire:
        if self.usage == "rapport":
            if not self.source:
                raise ValueError(f"formulaire {self.code} : `source` (collection écrite) attendue")
            if not self.colonnes:
                raise ValueError(f"formulaire {self.code} : au moins une colonne attendue")
            if self.dessin == "plan_percage" and self.source != "usinages":
                raise ValueError(f"formulaire {self.code} : `dessin: plan_percage` demande la source `usinages`")
        elif self.colonnes:
            raise ValueError(f"formulaire {self.code} : une page de garde n'a pas de colonnes (champs d'en-tête)")
        return self


# --- Automates ------------------------------------------------------------


class FormatAdresse(Modele):
    """Format d'adresse d'automate (réglages propres à l'automate d'EPLAN) : un gabarit par type de signal,
    avec les jetons `{octet}` et `{bit}` (`%I{octet}.{bit}`, `E{octet}.{bit}`, `%IW{octet}`)."""

    code: str = Field(pattern=CODE)
    libelle: Textes = {}
    entree_tor: str = "%I{octet}.{bit}"
    sortie_tor: str = "%Q{octet}.{bit}"
    entree_analogique: str = "%IW{octet}"
    sortie_analogique: str = "%QW{octet}"
    bits_par_octet: int = Field(default=8, ge=1, le=64)
    """Points TOR par octet d'adresse."""
    octets_analogique: int = Field(default=2, ge=1, le=8)
    """Octets occupés par une voie analogique (un mot)."""


class SystemeBus(Modele):
    """Système de bus de terrain (« Bussystem » des données de bus d'EPLAN : PROFIBUS, PROFINET, AS-i…) et la
    forme de l'adresse de station d'un port (« Bus-ID / Positionsnummer ») : un entier de `minimum` à
    `maximum` (suivi au besoin d'un des `suffixes`, `A` ou `B` des esclaves AS-i étendus), une adresse IP
    (`ip`) ou un texte libre (`texte`, sans contrôle)."""

    code: str = Field(pattern=CODE)
    libelle: Textes = {}
    adresse: Literal["entier", "ip", "texte"] = "entier"
    minimum: int = Field(default=0, ge=0)
    maximum: int = Field(default=65535, ge=0)
    suffixes: list[str] = []
    """Suffixes admis après le numéro (`A`, `B` : esclaves AS-i en mode d'adressage étendu)."""
    ethernet: bool = False
    """Bus fondé sur Ethernet (PROFINET, EtherCAT, Modbus TCP…) : comme EPLAN, ses ports demandent un nom
    d'interface de bus, et deux ports d'une carte ne se relient d'eux-mêmes que dans la même interface."""


class RegleAutomates(Modele):
    """Adressage des points de connexion automate (commande « adresser » d'EPLAN)."""

    format: str | None = None
    """Format d'adresse par défaut ; à défaut le premier de `formats` (CEI 61131-3 si la liste est vide)."""
    formats: list[FormatAdresse] = []
    systemes_bus: list[SystemeBus] = []
    """Systèmes de bus de terrain : ceux du noyau (`tableau.standard.moteur.SYSTEMES_BUS`), complétés ou
    remplacés (même code) par ceux-ci."""


# --- Schémas de contrôle (Prüflaufschemata d'EPLAN) -------------------------


ModeControle = Literal["hors_ligne", "en_ligne"]
"""Quand une règle est vérifiée, comme dans les schémas de vérification d'EPLAN : `hors_ligne` au
contrôle du projet, `en_ligne` à chaque saisie (l'« Online-Prüfung »)."""


class ReglageControle(Modele):
    """Réglage d'une règle de contrôle dans un schéma : activée ou non, sa gravité et son mode.

    `code` est celui d'une règle du catalogue du noyau (`tableau.regles`). Sans `gravite`,
    la règle garde celle qu'émet le noyau ; une règle absente du schéma reste active telle quelle.
    `mode` : `hors_ligne` (défaut), `en_ligne`, ou les deux (`[hors_ligne, en_ligne]`) ; seule une
    règle que le catalogue dit vérifiable en ligne peut l'être."""

    code: str = Field(pattern=r"^[a-z0-9_]+(\.[a-z0-9_]+)*$")
    actif: bool = True
    gravite: Gravite | None = None
    mode: list[ModeControle] = Field(default_factory=lambda: ["hors_ligne"], min_length=1)

    @field_validator("mode", mode="before")
    @classmethod
    def _un_mode(cls, v):
        return [v] if isinstance(v, str) else v

    @field_validator("mode")
    @classmethod
    def _sans_doublon(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(v))


class SchemaControle(Modele):
    """Schéma de vérification nommé (« Prüflaufschema ») : la liste des règles réglées.

    Comme dans EPLAN, le schéma est une donnée du standard ; le projet choisit celui qu'il suit
    (`Projet.schema_controle`), à défaut `Standard.controle_defaut`."""

    code: str = Field(pattern=CODE)
    libelle: Textes = {}
    description: Textes = {}
    regles: list[ReglageControle] = []


# --- Propriétés définies par l'utilisateur ----------------------------------


TypePropriete = Literal["texte", "nombre", "entier", "booleen", "date"]
ObjetPropriete = Literal["projet", "page", "appareil", "cable"]


class DefinitionPropriete(Modele):
    """Propriété définie par l'utilisateur (« Benutzerdefinierte Eigenschaft » d'EPLAN) : le nom (identifiant) d'une
    propriété libre, son nom affiché, son type, les objets qui la portent, sa catégorie et sa liste de choix.

    Une propriété libre (`proprietes` d'un objet) qui porte ce nom est contrôlée et convertie à l'écriture (projet,
    page, appareil). Une propriété libre sans définition reste du texte libre, comme avant."""

    nom: str = Field(pattern=r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)*$")
    """Identifiant (« Bezeichner ») : lettres, chiffres, `_`, des points pour grouper (`client.numero`)."""
    libelle: Textes = {}
    """Nom affiché (« Anzeigename ») dans les dialogues ; à défaut le nom."""
    description: Textes = {}
    type: TypePropriete = "texte"
    """`texte`, `nombre` (décimal, virgule admise), `entier`, `booleen` (oui/non) ou `date` (AAAA-MM-JJ, JJ.MM.AAAA admis)."""
    objets: list[ObjetPropriete] = []
    """Objets qui la portent (« Objekttypen ») : `projet`, `page`, `appareil` (câbles compris), `cable` ; vide : tous."""
    categorie: Textes = {}
    """Catégorie (« Kategorie ») : regroupe les propriétés dans les dialogues."""
    choix: list[str] = []
    """Liste de choix (« Auswahlliste ») : les valeurs proposées, dans l'ordre."""
    saisie_libre: bool = False
    """Avec une liste de choix : `false` = la valeur doit en être une (« Auswahlliste ») ; `true` = la liste est
    proposée, une autre valeur reste admise (« Freie Eingabe mit Auswahlliste »)."""

    @model_validator(mode="after")
    def _coherente(self) -> DefinitionPropriete:
        if self.type == "booleen" and self.choix:
            raise ValueError(f"propriété {self.nom!r} : pas de liste de choix pour un booléen")
        if len(set(self.choix)) != len(self.choix):
            raise ValueError(f"propriété {self.nom!r} : choix en double")
        from tableau.standard.proprietes import _au_type

        for c in self.choix:
            _au_type(self, c)  # un choix doit être du type de la propriété
        return self


# --- Standard et profil ---------------------------------------------------


class Standard(Modele):
    reperage: RegleReperage = RegleReperage()
    numerotation_reperes: RegleNumerotationReperes = RegleNumerotationReperes()
    lettres: list[LettreClasse] = []
    conducteurs: Conducteurs = Conducteurs()
    potentiel: RegleNomPotentiel = RegleNomPotentiel()
    liaisons: RegleLiaisons = RegleLiaisons()
    routage: RegleRoutage = RegleRoutage()
    """Routage des fils en 3D (Pro Panel)."""
    usinage: RegleUsinage = RegleUsinage()
    """Usinages des pièces : distance au bord, écart entre usinages (Pro Panel, étape 3)."""
    revision: RegleRevision = RegleRevision()
    automates: RegleAutomates = RegleAutomates()
    traduction: RegleTraduction = RegleTraduction()
    """Traduction du projet par le dictionnaire du profil : segment et séparateurs, comme EPLAN."""
    affichage: RegleAffichage = RegleAffichage()
    """Textes de propriétés des pages de schéma : repère et article des bornes, texte vertical."""
    cartouches: list[GabaritCartouche] = []
    exports: list[GabaritExport] = []
    formulaires: list[Formulaire] = []
    controles: list[SchemaControle] = []
    """Schémas de vérification nommés ; sans aucun, toutes les règles s'appliquent telles quelles."""
    controle_defaut: str | None = None
    """Schéma de contrôle suivi par un projet qui n'en choisit pas."""
    proprietes: list[DefinitionPropriete] = []
    """Propriétés définies par l'utilisateur (« Eigenschaften verwalten » d'EPLAN) : type, nom affiché, objets, liste de
    choix des propriétés libres de ce nom."""

    @field_validator("proprietes")
    @classmethod
    def _noms_uniques(cls, v: list[DefinitionPropriete]) -> list[DefinitionPropriete]:
        noms = [d.nom for d in v]
        doubles = sorted({n for n in noms if noms.count(n) > 1})
        if doubles:
            raise ValueError(f"propriété définie deux fois : {', '.join(doubles)}")
        return v


class Profil(Modele):
    code: str = Field(pattern=CODE)
    nom: str
    organisation: Organisation
    version: str = Field(pattern=r"^[0-9][0-9A-Za-z.\-]*$")
    """Numéro de la version du standard décrite par ces fichiers."""
    notes: str | None = None
    standard: Standard
