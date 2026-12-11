"""Schéma de la bibliothèque d'un profil (modèle §2).

C'est le format des fichiers `bibliotheque/*.yaml` d'un profil. Le noyau ne
contient aucun article : il lit, contrôle et charge ceux des organisations.

Les articles sont désignés ailleurs par leur clé `fabricant:reference`
(par exemple `acme:TB-2.5`).
"""

from __future__ import annotations

import re
from datetime import date
from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_serializer,
    model_validator,
)

from tableau.schemas.geometrie import VARIANTES, VARIANTES_SANS_MIROIR, lire_variante, variante, variantes_admises
from tableau.standard.schema import CODE, Nature, Textes


class Modele(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --- Grandeurs typées ---------------------------------------------------------

# Unités admises pour les attributs électriques et physiques (SI et usages courants).
UNITES: frozenset[str] = frozenset(
    ["V", "mV", "kV", "µV", "A", "mA", "kA", "µA", "W", "mW", "kW", "MW", "VA", "kVA", "MVA", "var", "kvar", "Hz", "kHz", "MHz", "GHz", "Ω", "mΩ", "kΩ", "MΩ", "F", "µF", "nF", "pF", "H", "mH", "µH", "C", "Ah", "mAh", "Wh", "kWh", "J", "mm", "cm", "m", "km", "mm²", "m²", "kg", "g", "N", "Nm", "s", "ms", "µs", "ns", "min", "h", "d", "°C", "K", "%", "dB", "dBm", "dBi", "bit/s", "kbit/s", "Mbit/s", "Gbit/s", "U", "TE"]
)
_ALIAS_UNITES = {"mm2": "mm²", "ohm": "Ω", "Ohm": "Ω", "kOhm": "kΩ", "MOhm": "MΩ", "uF": "µF", "us": "µs", "uA": "µA", "degC": "°C"}
_NOMBRE = r"[-+]?\d+(?:[.,]\d+)?"
_MOTIF_GRANDEUR = re.compile(
    rf"^\s*(?P<min>{_NOMBRE})(?:\s*(?:\.\.|…|-)\s*(?P<max>{_NOMBRE}))?\s*(?P<unite>[^\d\s]\S*?)?\s*(?P<nature>AC|DC|UC)?\s*$"
)


def _nombre(texte: str) -> int | float:
    v = float(texte.replace(",", "."))
    return int(v) if v.is_integer() and "." not in texte and "," not in texte else v


class Grandeur(Modele):
    """Valeur typée avec unité : `24 V DC`, `4 A`, `24..60 VDC`, `C` (courbe), `2` (pôles)."""

    valeur: int | float | str | bool | None = None
    min: int | float | None = None
    max: int | float | None = None
    unite: str | None = None
    nature: Literal["AC", "DC", "UC"] | None = None

    @model_validator(mode="before")
    @classmethod
    def _depuis_scalaire(cls, v: Any) -> Any:
        if isinstance(v, dict) or v is None:
            return v
        if isinstance(v, (bool, int, float)):
            return {"valeur": v}
        texte = str(v)
        m = _MOTIF_GRANDEUR.match(texte)
        if not m:
            return {"valeur": texte}
        unite, nature = m["unite"], m["nature"]
        if unite and unite[-2:] in ("AC", "DC", "UC") and len(unite) > 2 and nature is None:
            unite, nature = unite[:-2], unite[-2:]
        if unite is not None:
            unite = _ALIAS_UNITES.get(unite, unite)
            if unite not in UNITES:
                return {"valeur": texte}
        if m["max"] is not None:
            if _nombre(m["max"]) < _nombre(m["min"]):
                return {"valeur": texte}
            return {"min": _nombre(m["min"]), "max": _nombre(m["max"]), "unite": unite, "nature": nature}
        return {"valeur": _nombre(m["min"]), "unite": unite, "nature": nature}

    @model_validator(mode="after")
    def _coherence(self) -> Grandeur:
        if self.unite is not None and self.unite not in UNITES:
            raise ValueError(f"unité inconnue {self.unite!r}")
        if (self.min is None) != (self.max is None):
            raise ValueError("une plage a `min` et `max`")
        if self.valeur is None and self.min is None:
            raise ValueError("une grandeur a une `valeur` ou une plage `min`/`max`")
        if self.min is not None and self.min > self.max:
            raise ValueError(f"plage inversée {self.min}..{self.max}")
        return self

    def __str__(self) -> str:
        v = f"{self.min}..{self.max}" if self.min is not None else str(self.valeur)
        return " ".join(x for x in (v, self.unite, self.nature) if x)


# --- Fabricants, fournisseurs, identifiants -----------------------------------


class Fabricant(Modele):
    code: str = Field(pattern=CODE)
    nom: str
    code_court: str | None = Field(default=None, max_length=40)
    """Nom court affiché dans les nomenclatures, à défaut le nom."""
    site_web: str | None = None


class Fournisseur(Fabricant):
    pass


class SchemaIdentifiant(Modele):
    """Schéma d'identifiant (numéro national, numéro interne…). `gtin` est intégré au noyau."""

    code: str = Field(pattern=CODE)
    libelle: Textes = {}
    motif: str | None = None
    """Expression régulière de la valeur normalisée."""
    ignorer: str = " "
    """Caractères retirés à la normalisation (par défaut les espaces : `123 456 789` → `123456789`)."""

    @field_validator("motif")
    @classmethod
    def _motif_compile(cls, v: str | None) -> str | None:
        if v is not None:
            re.compile(v)
        return v


class TypeFonction(StrEnum):
    BOBINE = "bobine"
    CONTACT_NO = "contact_no"
    CONTACT_NF = "contact_nf"
    CONTACT_INVERSEUR = "contact_inverseur"
    POLE_PUISSANCE = "pole_puissance"
    PROTECTION = "protection"
    BORNE = "borne"
    DEFINITION_BORNIER = "definition_bornier"
    """Définition de bornier (Klemmenleistendefinition d'EPLAN) : porte les accessoires du bornier."""
    ALIMENTATION = "alimentation"
    PORT_RESEAU = "port_reseau"
    ENTREE_BINAIRE = "entree_binaire"
    """Point de connexion automate, entrée TOR (SPS-Anschluss digitaler Eingang d'EPLAN) : signal DI."""
    SORTIE_BINAIRE = "sortie_binaire"
    """Point de connexion automate, sortie TOR (digitaler Ausgang) : signal DO."""
    ENTREE_ANALOGIQUE = "entree_analogique"
    """Point de connexion automate, entrée analogique (analoger Eingang) : signal AI."""
    SORTIE_ANALOGIQUE = "sortie_analogique"
    """Point de connexion automate, sortie analogique (analoger Ausgang) : signal AO."""
    ALIMENTATION_AUTOMATE = "alimentation_automate"
    """Point de connexion automate, alimentation de carte (SPS-Kartenstromversorgung) : L+, M."""
    BUS_AUTOMATE = "bus_automate"
    """Point de connexion automate de bus (SPS-Busanschluss d'EPLAN) : port d'un bus de terrain
    (Profinet, Profibus, IO-Link, AS-i…), avec le nom du bus et l'adresse de station."""
    BOITE_AUTOMATE = "boite_automate"
    """Boîte d'automate (SPS-Kasten d'EPLAN) : fonction principale d'une carte d'automate, porte son article ;
    les points de connexion automate sont ses autres fonctions."""
    SIGNALISATION = "signalisation"
    PRISE = "prise"
    BOITE_NOIRE = "boite_noire"
    DEFINITION_CABLE = "definition_cable"
    """Définition de câble (Kabeldefinition d'EPLAN) : fonction principale d'un câble, porte son article."""
    CONDUCTEUR = "conducteur"
    """Conducteur de câble (Ader) : désignation = couleur ou numéro, section."""
    BLINDAGE = "blindage"
    """Blindage d'un câble (Schirm) : un conducteur particulier, relié à un potentiel (PE)."""
    DEFINITION_FICHE = "definition_fiche"
    """Définition de fiche (Steckerdefinition d'EPLAN) : fonction principale d'un connecteur, porte son article."""
    BROCHE_MALE = "broche_male"
    """Broche mâle d'une fiche (Stift) : désignation = numéro de broche."""
    BROCHE_FEMELLE = "broche_femelle"
    """Broche femelle d'une fiche (Buchse)."""
    BROCHE_PAIRE = "broche_paire"
    """Paire broche mâle/femelle (Stift-Buchse-Paar) : deux points traversants, comme une borne."""
    AUTRE = "autre"


NaturePoint = Literal["puissance", "commande", "signal", "reseau", "pe"]


class PointLogique(Modele):
    nom: str = Field(min_length=1, max_length=40)
    nature: NaturePoint = "signal"
    conducteur: str | None = None
    """Rôle de conducteur du standard (L1, N, PE, plus…) quand le point en porte un."""


class DefinitionFonction(Modele):
    code: str = Field(pattern=CODE)
    type: TypeFonction
    role: Literal["principale", "auxiliaire"] = "principale"
    libelle: Textes = {}
    nature_conducteurs: Nature | None = None
    """AC ou DC : nature des rôles de conducteur portés par les points."""
    points_logiques: list[PointLogique] = []


class GabaritPoint(Modele):
    marquage: str = Field(min_length=1, max_length=40)
    """Marquage du fabricant : A1, 13, X4:I1, E1…"""
    point: str
    """Point logique de la définition."""
    nature: NaturePoint | None = None
    groupe: str | None = None


class GabaritFonction(Modele):
    """Fonction du modèle de fonctions d'un article. `nom` : texte simple, ou multilingue comme les autres textes du
    profil (`{fr: bobine, de: Spule, en: coil}`) ; le premier texte est alors l'identifiant de la fonction (une
    macro s'y réfère : `fonction: bobine`) et `noms` garde les traductions, affichées dans la langue de l'interface."""

    definition: str
    nom: str = Field(min_length=1, max_length=60)
    noms: Textes | None = Field(default=None, exclude_if=lambda v: v is None)
    principale: bool = False
    niveau: int | None = Field(default=None, ge=1)
    """Étage d'une borne."""
    designation: str | None = Field(default=None, min_length=1, max_length=40, exclude_if=lambda v: v is None)
    """Désignation de la fonction : couleur ou numéro d'un conducteur de câble (`BK`, `1`, `GNYE`, `SH`),
    numéro d'une broche de fiche (`1`, `PE`), désignation d'un point de connexion automate (`I0`, `Q0`, `L+`)."""
    section: float | None = Field(default=None, gt=0, exclude_if=lambda v: v is None)
    """Section d'un conducteur de câble (mm²)."""
    voie: str | None = Field(default=None, min_length=1, max_length=40, exclude_if=lambda v: v is None)
    """Voie d'un point de connexion automate (Kanal) : `0`, `1`…"""
    role: str | None = Field(default=None, min_length=1, max_length=40, exclude_if=lambda v: v is None)
    """Rôle d'un conducteur de câble, le type de potentiel d'EPLAN (`N`, `PE`, `L1`…) : le conducteur ne va
    qu'aux connexions de ce rôle, et une connexion de ce rôle le prend d'abord. Sans rôle, un conducteur
    vert-jaune (couleur du PE dans le standard) a le rôle PE."""
    debut: str | None = Field(default=None, pattern=r"^[^:\s]+:[^:\s]+$", exclude_if=lambda v: v is None)
    """Câble confectionné : broche au début du conducteur (Aderanfang d'EPLAN), `X1:1` (fiche de l'article, broche)."""
    fin: str | None = Field(default=None, pattern=r"^[^:\s]+:[^:\s]+$", exclude_if=lambda v: v is None)
    """Câble confectionné : broche à la fin du conducteur (Aderende d'EPLAN), `X2:1`."""
    paire: str | None = Field(default=None, pattern=r"^[A-Za-z0-9]+(\.[A-Za-z0-9]+)?$", exclude_if=lambda v: v is None)
    """Indice de paire d'un conducteur (Paarindex d'EPLAN) : `1`, ou `1.1` et `1.2` ; les conducteurs de même indice (partie
    avant le point) forment une paire torsadée, que l'affectation garde ensemble."""
    blinde_par: str | None = Field(default=None, min_length=1, max_length=40, exclude_if=lambda v: v is None)
    """Blindage de paire qui entoure le conducteur (« abgeschirmt von » d'EPLAN) : désignation d'un blindage de l'article
    (`SH1`). Un blindage qu'aucun conducteur ne cite est le blindage extérieur (global) du câble."""
    points: list[GabaritPoint] = []

    @model_validator(mode="before")
    @classmethod
    def _nom_multilingue(cls, v: Any) -> Any:
        if isinstance(v, dict) and isinstance(v.get("nom"), dict):
            noms = {k: str(x).strip() for k, x in v["nom"].items() if str(x).strip()}
            if not noms:
                raise ValueError("nom de fonction multilingue vide")
            v = {**v, "nom": next(iter(noms.values())), "noms": noms}
        return v


# --- Article ------------------------------------------------------------------

Fixation = Literal["rail_din_35", "rail_din_15", "vis", "rack_19", "porte", "aucune", "autre"]


class Dimensions(Modele):
    largeur: float = Field(gt=0)
    hauteur: float = Field(gt=0)
    profondeur: float = Field(gt=0)
    profondeur_montage: float | None = Field(default=None, ge=0, exclude_if=lambda v: v is None)
    """Profondeur de montage (Einbautiefe d'EPLAN, `ARTICLE_INSTALLATION_DEPTH`) : ce dont l'appareil s'enfonce, depuis
    la surface de montage, dans ce qui le porte (rail, plaque ; 0 par défaut) ; appareil de porte : ce qu'il entre dans
    l'armoire depuis la face avant de la porte (toute sa profondeur par défaut). Modèle 3D seulement (Pro Panel)."""
    profondeur_utile: float | None = Field(default=None, gt=0, exclude_if=lambda v: v is None)
    """Plaque de montage : profondeur de montage maximale devant la plaque (`ARTICLE_PANELDEPTH` d'EPLAN), contrôlée
    en 3D (`implantation.profondeur`)."""
    section_utile: float | None = Field(default=None, gt=0, exclude_if=lambda v: v is None)
    """Goulotte : section utile pour les fils (mm²) ; à défaut largeur du profil × profondeur (routage des fils)."""
    reserve_raccordement: float | None = Field(default=None, ge=0, exclude_if=lambda v: v is None)
    """Réserve de raccordement (mm) de chaque point de l'article (la « Standard-Zusatzlänge » du modèle de points de
    connexion d'EPLAN) ; remplace celle du standard (`routage.reserve`)."""
    raccordements: dict[str, PointRaccordement] | None = Field(default=None, exclude_if=lambda v: v is None)
    """Position exacte des points de connexion de l'article, par marquage (`A1`, `13`) : le modèle de points de
    connexion d'EPLAN (Anschlussbild). Sans elle, le routage pose les points sur la face avant, en haut ou en bas."""


class PointRaccordement(Modele):
    """Point de connexion d'un article en 3D (mm) : `x` depuis le bord gauche et `y` depuis le bord bas de sa face
    avant, vue de face sans rotation ; `z` en retrait derrière la face avant (0 : sur la face) ; `reserve` : sa
    réserve de raccordement (la « Zusatzlänge » d'un point du modèle de points de connexion d'EPLAN)."""

    x: float = Field(ge=0)
    y: float = Field(ge=0)
    z: float = Field(default=0, ge=0)
    reserve: float | None = Field(default=None, ge=0)


TYPES_USINAGE = ("trou", "taraudage", "decoupe_ronde", "decoupe_rectangulaire", "decoupe_contour")
"""Usinages d'un gabarit de perçage (les « Bohrtypen » d'un Bohrbild d'EPLAN Pro Panel : Bohrung, Gewinde, Rund- et
Rechteckausbruch, et le contour libre, « Freier Ausbruch »)."""
_FILETAGE = re.compile(r"^M(\d+(?:[.,]\d+)?)(?:x\d+(?:[.,]\d+)?)?$")


def diametre_filetage(filetage: str) -> float:
    """Diamètre nominal d'un filetage métrique : `M4` → 4, `M6x0,75` → 6."""
    m = _FILETAGE.match(filetage.strip())
    if m is None:
        raise ValueError(f"filetage métrique attendu (M4, M5, M6x0,75) : {filetage!r}")
    return float(m.group(1).replace(",", "."))


class UsinageGabarit(Modele):
    """Un usinage du gabarit de perçage d'un article (onglet « Durchbrüche » d'un Bohrbild d'EPLAN) : `x`, `y` du
    **centre** depuis le coin bas gauche de l'article vu de face, sans rotation (comme les points de raccordement) ;
    un profilé (rail, goulotte) se décrit couché : `x` le long de la barre depuis son début, `y` en travers depuis le bas.

    - `trou` : `diametre` ; `taraudage` : `filetage` (`M4`), `diametre` nominal tiré du filetage à défaut ;
      `decoupe_ronde` : `diametre` ; `decoupe_rectangulaire` : `largeur` × `hauteur`, `rayon` des coins facultatif ;
      `decoupe_contour` (contour libre, Pro Panel finitions) : `points`, sommets `[x, y]` d'un polygone fermé simple
      (3 à 500 sommets, côtés qui ne se croisent pas), **depuis le point (`x`, `y`)** de l'usinage (le centre n'est
      alors que celui de sa boîte englobante) ;
    - `profondeur` : trou borgne ou longueur filetée (mm) ; absente : débouchant ;
    - profilé seulement : `pas` répète l'usinage le long de la barre (`x` est alors ignoré) : le premier à `bout` du
      début, le dernier à `bout` de la fin (« Endabstand »), les autres **répartis régulièrement** entre eux, `pas`
      étant l'écart maximal (`repartition` `reparti`, défaut : 400 mm, `pas` 300, `bout` 30 → 30, 200, 370) ;
      `repartition` `fixe` : tous les `pas` depuis le premier (« Wiederholabstand » d'EPLAN), puis le dernier à `bout`
      de la fin (→ 30, 330, 370) ; un profilé trop court pour deux : un seul, au milieu."""

    type: Literal["trou", "taraudage", "decoupe_ronde", "decoupe_rectangulaire", "decoupe_contour"]
    x: float = 0
    y: float = 0
    diametre: float | None = Field(default=None, gt=0)
    largeur: float | None = Field(default=None, gt=0)
    hauteur: float | None = Field(default=None, gt=0)
    rayon: float | None = Field(default=None, ge=0)
    filetage: str | None = None
    profondeur: float | None = Field(default=None, gt=0)
    pas: float | None = Field(default=None, gt=0)
    bout: float = Field(default=0, ge=0)
    repartition: Literal["reparti", "fixe"] = Field(default="reparti", exclude_if=lambda v: v == "reparti")
    points: list[tuple[float, float]] | None = Field(default=None, exclude_if=lambda v: v is None)
    passage: bool = Field(default=False, exclude_if=lambda v: not v)
    """Découpe qui est aussi un **passage de câblage** (Verdrahtungsdurchbruch d'EPLAN, par exemple l'ouverture d'un
    peigne de câblage ou d'une plaque de passage) : un nœud du réseau de routage des fils, de capacité son aire."""

    @field_validator("points", mode="before")
    @classmethod
    def _sommets(cls, v: Any) -> Any:
        from tableau.schemas.geometrie import lire_contour

        return None if v is None else lire_contour(v)

    @model_validator(mode="after")
    def _cotes(self) -> UsinageGabarit:
        if self.type == "decoupe_contour":
            if not self.points:
                raise ValueError("découpe en contour libre : `points` attendus ([[x, y], …], trois sommets au moins)")
            if self.diametre or self.largeur or self.hauteur or self.rayon is not None or self.filetage:
                raise ValueError("découpe en contour libre : `points` seulement (ni `diametre`, `largeur`, `hauteur`, `rayon`)")
            return self
        if self.points is not None:
            raise ValueError("`points` : découpe en contour libre (`decoupe_contour`) seulement")
        if self.passage and not self.type.startswith("decoupe"):
            raise ValueError("`passage` : une découpe seulement (ronde, rectangulaire ou contour)")
        if self.type == "taraudage":
            if not self.filetage:
                raise ValueError("taraudage : `filetage` attendu (M4, M5…)")
            diametre_filetage(self.filetage)
        elif self.filetage:
            raise ValueError("`filetage` : taraudage seulement")
        if self.type == "decoupe_rectangulaire":
            if not (self.largeur and self.hauteur):
                raise ValueError("découpe rectangulaire : `largeur` et `hauteur` attendues")
            if self.rayon and 2 * self.rayon > min(self.largeur, self.hauteur):
                raise ValueError("découpe rectangulaire : `rayon` plus grand que la moitié du petit côté")
        elif self.largeur or self.hauteur or self.rayon is not None:
            raise ValueError(f"{self.type} : `diametre`, pas de `largeur`, `hauteur` ni `rayon`")
        elif self.type in ("trou", "decoupe_ronde") and not self.diametre:
            raise ValueError(f"{self.type} : `diametre` attendu")
        return self

    @property
    def diametre_effectif(self) -> float | None:
        if self.type == "taraudage":
            return self.diametre or diametre_filetage(self.filetage or "")
        return self.diametre


class ZoneInterditeGabarit(Modele):
    """Zone interdite au perçage d'un gabarit (Sperrfläche d'EPLAN Pro Panel) : rectangle `largeur` × `hauteur` dont
    le **coin bas gauche** est (`x`, `y`) depuis le coin bas gauche de l'article vu de face, sans rotation ; aucun
    usinage d'un autre objet ne doit y tomber (contrôle `implantation.usinage_zone_interdite`), par exemple derrière
    un appareil ventilé ou sous un bornier."""

    x: float = 0
    y: float = 0
    largeur: float = Field(gt=0)
    hauteur: float = Field(gt=0)
    nom: str | None = Field(default=None, max_length=60, exclude_if=lambda v: v is None)


class Percage(Modele):
    """Gabarit de perçage d'un article (Bohrbild d'EPLAN Pro Panel) : les usinages que l'article demande à la pièce
    qui le porte — plaque de montage, porte, paroi.

    `toujours` (« Immer erzeugen » d'EPLAN) : un appareil posé sur un rail ne perce pas la plaque (le rail n'est pas
    une surface usinée) sauf avec `toujours: true` ; ses usinages vont alors à la plaque sous le rail."""

    usinages: list[UsinageGabarit] = []
    toujours: bool = False
    zones: list[ZoneInterditeGabarit] = Field(default=[], exclude_if=lambda v: not v)
    """Zones interdites au perçage (Sperrflächen d'EPLAN) que l'article pose sur la pièce qui le porte."""
    ersatz: bool = Field(default=True, exclude_if=lambda v: v)
    """Profilé (rail, goulotte) : un usinage répété qui tombe dans une zone interdite au perçage est remplacé par une
    **découpe de remplacement** déplacée le long de la barre, hors de la zone (« Ersatzdurchbruch » d'EPLAN) ;
    `false` : jamais (l'usinage reste, le contrôle le signale)."""

    @model_validator(mode="after")
    def _non_vide(self) -> Percage:
        if not self.usinages and not self.zones:
            raise ValueError("gabarit de perçage : un usinage ou une zone interdite au moins")
        return self


class Modele3DArticle(Modele):
    """Modèle 3D d'un article (Pro Panel, étape 4), comme la macro 3D d'un article dans EPLAN Pro Panel : un fichier
    glTF binaire (`.glb`), STL (`.stl`) ou STEP de fabricant (`.stp`, `.step` : maillé par OpenCASCADE, extra
    facultatif `step`, `tableau.bibliotheque.step`) de la bibliothèque (`bibliotheque/modeles_3d/…`), lu, contrôlé et
    chargé avec elle (`tableau.bibliotheque.modeles_3d`).

    Placement, comme la poignée (« Griff ») d'une macro 3D d'EPLAN : le modèle est mis en mm (`unite`), tourné de
    `rotation` (degrés autour de x, puis y, puis z ; repère de la scène : x à droite, y en haut, z vers l'avant), puis
    son point `origine` (mm, dans ce repère tourné) est posé sur le **coin bas gauche avant** du pavé de l'article vu
    de face sans rotation ; défaut : le coin (x min, y min, z max) de sa boîte englobante. Les champs `format`,
    `empreinte`, `taille`, `boite` et `source` sont **calculés** à la lecture (ne pas les écrire). Un fichier STEP
    porte son unité : `unite` ne s'y donne pas ; il est stocké maillé (`format` `glb`, `source` `step`) ; sans
    OpenCASCADE, seuls `empreinte` et `taille` sont calculés et l'article garde sa boîte."""

    fichier: str = Field(pattern=r"^modeles_3d/[A-Za-z0-9_.\-]+(/[A-Za-z0-9_.\-]+)*\.(glb|stl|stp|step|GLB|STL|STP|STEP)$")
    """Chemin depuis le dossier `bibliotheque/` du profil, sous `modeles_3d/`."""
    unite: Literal["mm", "cm", "m", "in"] | None = Field(default=None, exclude_if=lambda v: v is None)
    """Unité des coordonnées du fichier ; défaut : `m` pour glTF (sa norme), `mm` pour STL."""
    rotation: tuple[float, float, float] = (0, 0, 0)
    origine: tuple[float, float, float] | None = Field(default=None, exclude_if=lambda v: v is None)
    format: Literal["glb", "stl"] | None = Field(default=None, exclude_if=lambda v: v is None)
    empreinte: str | None = Field(default=None, exclude_if=lambda v: v is None)
    """SHA-256 du fichier : il entre dans l'empreinte de l'article et de la bibliothèque (un fichier changé change la
    version de l'article)."""
    taille: int | None = Field(default=None, exclude_if=lambda v: v is None)
    boite: tuple[tuple[float, float, float], tuple[float, float, float]] | None = Field(default=None, exclude_if=lambda v: v is None)
    """Boîte englobante (mm) après unité et rotation : (min, max)."""
    source: Literal["step"] | None = Field(default=None, exclude_if=lambda v: v is None)
    """`step` : maillage tiré d'un fichier STEP de fabricant (gardé pour l'export STEP de l'armoire)."""

    @model_validator(mode="after")
    def _unite_step(self) -> Modele3DArticle:
        if self.unite is not None and self.fichier.lower().endswith((".stp", ".step")):
            raise ValueError("modèle 3D STEP : pas d'`unite` (le fichier STEP porte la sienne)")
        return self


CHAMPS_CALCULES_3D = frozenset({"format", "empreinte", "taille", "boite", "source"})
"""Champs de `Modele3DArticle` calculés à la lecture du fichier (jamais écrits dans le YAML)."""


class Degagements(Modele):
    haut: float = Field(default=0, ge=0)
    bas: float = Field(default=0, ge=0)
    gauche: float = Field(default=0, ge=0)
    droite: float = Field(default=0, ge=0)


class Composant(Modele):
    article: str
    quantite: float = Field(default=1, gt=0)


class Accessoire(Composant):
    """Accessoire de la liste fixe d'un article. `implantation` : accessoire de rail (butée d'extrémité, plaque
    d'extrémité, séparateur) **proposé** à la pose du rail ou de l'appareil en implantation, comme les
    accessoires que propose EPLAN à la pose d'un article (« Zubehörplatzierung »)."""

    implantation: Literal["butee", "plaque_extremite", "separateur"] | None = None


class FicheCable(Modele):
    """Fiche comprise dans un câble confectionné (vorkonfektioniertes Kabel d'EPLAN) : son nom dans l'article
    (l'« untergeordnetes BMK » d'EPLAN, cité par le brochage des conducteurs) et l'article de la fiche."""

    nom: str = Field(pattern=r"^[A-Za-z0-9_.\-]{1,40}$")
    article: str


class Offre(Modele):
    fournisseur: str
    reference: str = Field(min_length=1)
    prix: float | None = Field(default=None, ge=0)
    devise: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    quantite_min: float = Field(default=1, gt=0)
    valide_du: date | None = None
    valide_au: date | None = None

    @model_validator(mode="after")
    def _prix_devise(self) -> Offre:
        if self.prix is not None and self.devise is None:
            raise ValueError("un prix exige une `devise`")
        if self.valide_du and self.valide_au and self.valide_au < self.valide_du:
            raise ValueError("valide_au antérieur à valide_du")
        return self


class Article(Modele):
    fabricant: str
    reference: str = Field(min_length=1, max_length=120)
    """Référence du fabricant (le « Typ »)."""
    designation: Textes
    categorie: str = Field(pattern=r"^$|^[a-z0-9_\-]+(/[a-z0-9_\-]+)*$")
    """Chemin dans l'arbre interne : `borne/passage/2-conducteurs`. Vide pour un article importé d'un catalogue
    sans correspondance de catégorie (`tableau biblio importer`) : à compléter, la vérification le signale."""
    classe_etim: str | None = None
    classe_eclass: str | None = None
    attributs: dict[str, Grandeur] = {}
    dimensions: Dimensions | None = None
    degagements: Degagements | None = None
    fixation: Fixation | None = None
    hauteur_u: int | None = Field(default=None, ge=1)
    gabarit_percage: str | None = None
    """Référence d'un gabarit du fabricant (dessin, fichier) ; le gabarit calculé est `percage`."""
    percage: Percage | None = Field(default=None, exclude_if=lambda v: v is None)
    """Gabarit de perçage (Bohrbild d'EPLAN Pro Panel) : usinages de la pièce qui porte l'article (Pro Panel, étape 3)."""
    modele_3d: Modele3DArticle | None = Field(default=None, exclude_if=lambda v: v is None)
    """Modèle 3D (Pro Panel, étape 4) : affiché et exporté en glTF à la place du pavé ; les collisions restent sur les
    dimensions de l'article."""
    image: str | None = None
    fiche_technique: str | None = None
    est_ensemble: bool = False
    composition: list[Composant] = []
    identifiants: dict[str, str | list[str]] = {}
    offres: list[Offre] = []
    fonctions: list[GabaritFonction] = []
    accessoires: list[Accessoire] = []
    """Liste fixe d'accessoires (comme EPLAN) : ajoutés à la nomenclature avec l'article ; un accessoire de rail
    (`implantation`) est proposé à la pose en implantation."""
    fiches: list[FicheCable] = Field(default=[], exclude_if=lambda v: not v)
    """Câble confectionné (comme EPLAN) : les fiches montées aux bouts du câble. Posées avec le câble, elles ne
    comptent pas à part dans la nomenclature ; le câble confectionné compte à la pièce (longueur fixe)."""
    pe_multiples: bool = Field(default=False, exclude_if=lambda v: not v)
    """Câble : plusieurs conducteurs PE admis (« Mehrere PE-Adern zulässig » d'EPLAN) ; sinon, plus d'une connexion PE
    coupée par le câble est signalée (`cable.pe_multiples`, message 003013 d'EPLAN)."""
    abandonne: bool = Field(default=False, exclude_if=lambda v: not v)
    """Article abandonné (« Auslaufartikel », propriété 22258 d'EPLAN) : plus livré ; il reste employable, mais le
    contrôle du projet signale les appareils qui le portent (`appareil.article_abandonne`, comme 007024 d'EPLAN)."""
    remplacant: str | None = Field(default=None, exclude_if=lambda v: v is None)
    """Article de remplacement (`fabricant:référence`, « Ersatzartikel » d'EPLAN) : proposé d'office par « Changer
    d'article » quand l'article est abandonné ; contrôlé par la vérification de la bibliothèque (`bibliotheque.remplacant`)."""
    notes: str | None = None

    @property
    def cle(self) -> str:
        return f"{self.fabricant}:{self.reference}"

    @model_validator(mode="after")
    def _forme(self) -> Article:
        if ":" in self.fabricant:
            raise ValueError("le code fabricant ne contient pas « : »")
        if self.composition and not self.est_ensemble:
            raise ValueError("`composition` exige `est_ensemble: true`")
        if self.hauteur_u is not None and self.fixation != "rack_19":
            raise ValueError("`hauteur_u` exige `fixation: rack_19`")
        if self.percage is not None and self.dimensions is None:
            raise ValueError("`percage` exige `dimensions` (les usinages se posent depuis le coin de l'article)")
        if self.modele_3d is not None and self.dimensions is None:
            raise ValueError("`modele_3d` exige `dimensions` (le modèle se pose sur le pavé de l'article)")
        if self.remplacant is not None and (":" not in self.remplacant or self.remplacant == self.cle):
            raise ValueError("`remplacant` : clé `fabricant:référence` d'un autre article")
        return self

    def valeurs_identifiants(self) -> list[tuple[str, str]]:
        return [
            (schema, v)
            for schema, valeurs in self.identifiants.items()
            for v in ([valeurs] if isinstance(valeurs, str) else valeurs)
        ]


# --- Symboles -------------------------------------------------------------------

Direction = Literal["haut", "bas", "gauche", "droite"]
LettreVariante = Literal["A", "B", "C", "D", "E", "F", "G", "H"]
"""Variante de symbole, comme EPLAN : A à D tournées de 0, 90, 180, 270°, E à H les mêmes en miroir
(table dans `tableau.schemas.geometrie.VARIANTES`)."""


class PortSymbole(Modele):
    nom: str = Field(min_length=1, max_length=40)
    x: float
    y: float
    direction: Direction
    point: str
    """Point logique de la définition représentée."""


class Symbole(Modele):
    code: str = Field(pattern=CODE)
    definition: str
    nom: Textes = {}
    geometrie: str
    """SVG normalisé (élément `<svg>` avec `viewBox`), sans script ni ressource externe."""
    grille: float = Field(default=2.5, gt=0)
    representation: Literal["multipolaire", "unifilaire", "vue_ensemble"] = "multipolaire"
    """Comme les bibliothèques de symboles d'EPLAN : un symbole unifilaire représente tous les pôles
    d'une fonction par un seul trait et ne se pose que sur une page de type `unifilaire` ; un symbole de vue
    d'ensemble (`vue_ensemble`) ne se pose que sur une page de vue d'ensemble, où il passe avant les symboles
    multipolaires (qui en tiennent lieu à défaut)."""
    variantes: list[LettreVariante | Literal["rotation_90", "rotation_180", "rotation_270", "miroir"]] = []
    """Variantes admises, comme EPLAN : lettres A à H (`[A, C]` pour un symbole qui ne se pose que droit
    ou renversé ; A toujours admise). Ancienne forme, toujours lue : vide = A à D, `[miroir]` = A à H."""
    dessins: dict[LettreVariante, str] = {}
    """Dessin propre à une variante (EPLAN : un graphique par variante), SVG déjà orienté, dans le repère
    de la page autour du point d'insertion ; les ports restent ceux du symbole, orientés par la variante.
    Sans dessin propre, la variante est le dessin `geometrie` tourné et retourné."""
    transformations: dict[LettreVariante, tuple[float, float]] = {}
    """Point de transformation propre à une variante (« Transformationspunkt » d'EPLAN), en mm depuis le point
    d'insertion de la variante, dans le repère de la page (y vers le bas) : le point de base de la rotation et du
    miroir, qui reste en place quand un symbole posé change de variante. Sans point, le point d'insertion."""
    image_contacts: str | None = None
    """Variante « image des contacts » d'EPLAN : petit dessin SVG du contact (`viewBox`, hauteur d'une ligne de
    l'image des contacts, environ 2.5 mm), montré devant ses désignations dans l'image des contacts de la bobine."""
    ports: list[PortSymbole] = []
    ref_iec60617: str | None = None
    """Numéro de référence de l'IEC 60617 (le dessin normatif n'est pas reproduit)."""
    origine: Literal["maison", "qelectrotech", "autre"] = "maison"
    attribution: str | None = None

    @model_validator(mode="after")
    def _attribution(self) -> Symbole:
        if self.origine != "maison" and not self.attribution:
            raise ValueError("un symbole importé exige `attribution` (auteur et licence)")
        lettres = [v for v in self.variantes if v in VARIANTES]
        if lettres and len(lettres) != len(self.variantes):
            raise ValueError("`variantes` : lettres A à H ou ancienne forme (rotation_90…, miroir), pas les deux")
        if hors := sorted(set(self.transformations) - set(self.admises)):
            raise ValueError(f"`transformations` : variante(s) non admise(s) {', '.join(hors)}")
        return self

    @model_serializer(mode="wrap")
    def _sans_dessins_vides(self, suite):
        # Sans dessin propre, le champ ne figure pas : l'empreinte des symboles existants ne change pas.
        donnees = suite(self)
        if isinstance(donnees, dict):
            for champ in ("dessins", "transformations", "image_contacts"):
                if not donnees.get(champ):
                    donnees.pop(champ, None)
        return donnees

    @property
    def admises(self) -> tuple[str, ...]:
        return variantes_admises(self.variantes)


# --- Macros (EPLAN : macros de fenêtre et de page) ---------------------------------
#
# Une macro est un extrait de projet copié à l'insertion. Coordonnées en mm, relatives au point
# d'insertion (macro de fenêtre ou de symbole) ou à l'origine de la page (macro de page). Les textes et les
# valeurs numériques (nombre de bornes, adresse de départ, section, longueur…) peuvent utiliser les variables de
# la macro (objets de remplacement d'EPLAN) : `{nom}`.

NOM_VARIABLE = r"^[a-z_][a-z0-9_]*$"
TexteMacro = str | dict[str, str]
"""Texte simple (langue du projet) ou multilingue."""
Rotation = Literal[0, 90, 180, 270]

VARIABLE_DANS_NOMBRE = r"^.*\{[a-z_][a-z0-9_]*\}.*$"
VariableNombre = Annotated[str, StringConstraints(pattern=VARIABLE_DANS_NOMBRE)]
"""Valeur numérique donnée par une variable (`{longueur}`, `{n}0`) : convertie et contrôlée à l'insertion,
une fois les variables remplacées (objets de remplacement d'EPLAN dans les valeurs numériques)."""


def _virgule(v: Any) -> Any:
    """`"2,5"` → `"2.5"` : la virgule décimale est admise dans une valeur numérique saisie en texte."""
    if isinstance(v, str) and re.fullmatch(r"\s*[-+]?\d+,\d+\s*", v):
        return v.strip().replace(",", ".")
    return v


EntierPositif = Annotated[int, Field(ge=1)] | VariableNombre
EntierNaturel = Annotated[int, Field(ge=0)] | VariableNombre
ReelPositif = Annotated[float, BeforeValidator(_virgule), Field(gt=0)] | VariableNombre
Coordonnee = Annotated[float, BeforeValidator(_virgule)] | VariableNombre
"""Coordonnée d'un objet de la macro (mm), donnée par un nombre ou par une variable (`{x_bornier}`), comme les objets
de remplacement d'EPLAN qui portent aussi les positions : convertie et contrôlée à l'insertion."""


class VariableMacro(Modele):
    """Objet de remplacement (Platzhalterobjekt) : une variable `{nom}`, utilisable dans les textes et dans les
    valeurs numériques (convertie et contrôlée à l'insertion)."""

    nom: str = Field(pattern=NOM_VARIABLE)
    description: Textes = {}
    defaut: str | None = None


class JeuValeurs(Modele):
    """Jeu de valeurs (Wertesatz) : des valeurs nommées pour les variables de la macro."""

    nom: str = Field(min_length=1, max_length=60)
    description: Textes = {}
    valeurs: dict[str, str] = {}


class FonctionMacro(Modele):
    """Fonction ajoutée à l'appareil, sans article (comme `ajouter_fonction`)."""

    definition: str
    nom: str | None = None
    designation: str | None = None
    principale: bool = False
    marquages: dict[str, str] = {}
    """Point logique → désignation du point de connexion."""


class BornesMacro(Modele):
    """Bornes ajoutées au bornier : `nombre` bornes de l'article, numérotées à partir de `debut`."""

    article: str
    nombre: EntierPositif = 1
    debut: EntierNaturel | None = None


class ArticleMacro(Modele):
    article: str
    quantite: ReelPositif = 1.0


class BrochesMacro(Modele):
    """Broches ajoutées à la fiche (comme `ajouter_broches`) : `nombre` broches du type, numérotées à partir de `debut`."""

    type: Literal["male", "femelle", "paire"]
    nombre: EntierPositif = 1
    debut: EntierNaturel | None = None
    definition: str | None = None
    """Définition de fonction des broches ; à défaut, la première du type dans le profil."""


class AutomateMacro(Modele):
    """Réglages de la carte d'automate (portés par sa boîte d'automate) : structure de l'automate
    (station ou CPU, châssis, emplacement), adresse de départ et format d'adresse."""

    station: str | None = None
    chassis: str | None = None
    emplacement: str | None = None
    adresse_depart: EntierNaturel | None = None
    format: str | None = None
    cpu: bool | None = None
    """La carte est la CPU de sa station (réglages de la station, hérités par ses cartes)."""
    cpus: list[str] | None = None
    """Noms de CPU (« CPU: Name » d'EPLAN) : celui de la CPU, ou ceux des CPU qui traitent la carte."""


class PointAutomateMacro(Modele):
    """Point de connexion automate de la carte : un point du modèle de l'article (désigné), ou un point ajouté
    (`type` de signal donné). Adresse, mnémonique et texte de fonction peuvent utiliser les variables."""

    designation: str = Field(min_length=1, max_length=40)
    type: Literal["DI", "DO", "AI", "AO", "alimentation", "bus"] | None = None
    """Type de signal d'un point ajouté ; absent : le point de même désignation de la carte."""
    adresse: str | None = None
    mnemonique: str | None = None
    texte: TexteMacro | None = None
    voie: str | None = None
    bus: str | None = None
    """Point de bus : nom du bus de terrain (Profinet, Profibus, IO-Link, AS-i…)."""
    adresse_station: str | None = None
    """Point de bus : adresse de station sur ce bus."""
    poles: list[str] | None = None
    """Point multipolaire : désignations de ses pôles (`{d}` : la désignation du point)."""
    systeme: str | None = None
    """Port de bus : système de bus (`profinet`, `profibus`, `asi`…)."""
    sens: Literal["entree", "sortie"] | None = None
    """Port de bus : sens du port."""
    maitre: bool | None = None
    """Port de bus : maître du bus."""
    reseau_physique: str | None = None
    """Port de bus : nom du réseau physique (« Physisches Netz: Name »)."""
    interface: str | None = None
    """Port de bus : nom de l'interface de bus (« Busschnittstelle: Name »)."""
    principal: bool | None = None
    """Port de bus : port principal de son interface de bus."""


class LiaisonBusMacro(Modele):
    """Liaison de bus de la macro, depuis un port de la carte : vers un port d'une autre carte de la macro
    (`-A2:X1`, identifiant dans la macro), portée au besoin par un câble de la macro (identifiant)."""

    port: str = Field(min_length=1, max_length=40)
    vers: str = Field(pattern=r"^[^:]+:[^:]+$")
    cable: str | None = None


class AppareilMacro(Modele):
    identifiant: str = Field(min_length=1, max_length=60)
    """Repère d'appareil (`-K{n}`) ; il sert aussi de référence dans les représentations de la macro."""
    structure: str | None = None
    """Structure relative : ses aspects remplacent ceux de la structure d'insertion (`+S02`)."""
    article: str | None = None
    """Article de la fonction principale (clé `fabricant:reference`) : ses fonctions viennent de son modèle."""
    articles: list[ArticleMacro] = []
    """Articles supplémentaires de la fonction principale."""
    definition: str | None = None
    """Définition de la fonction principale d'un appareil sans article."""
    libelle: TexteMacro | None = None
    proprietes: dict[str, str | int | float | bool] = {}
    fonctions: list[FonctionMacro] = []
    bornes: list[BornesMacro] = []
    broches: list[BrochesMacro] = []
    """Fiche : broches ajoutées (une fiche depuis un article a déjà les broches de son modèle)."""
    automate: AutomateMacro | None = None
    """Carte d'automate : station, châssis, emplacement, adresse de départ, format d'adresse."""
    points_automate: list[PointAutomateMacro] = []
    """Carte d'automate : adresses, mnémoniques, textes de fonction (et points ajoutés)."""
    liaisons_bus: list[LiaisonBusMacro] = []
    """Carte d'automate : liaisons de bus de ses ports vers les ports d'autres cartes de la macro."""
    cable: str | None = None
    """Fiche d'un câble confectionné : identifiant du câble dans la macro (une fiche de l'article du câble que la
    macro ne décrit pas est créée à l'insertion, comme à la création du câble)."""
    fiche_cable: str | None = None
    """Fiche d'un câble confectionné : nom de la fiche dans l'article du câble (`X1`)."""
    fiche_appariee: str | None = None
    """Fiche mâle : identifiant dans la macro de la fiche femelle qui lui est appariée (fiches de plusieurs appareils)."""

    @model_validator(mode="after")
    def _forme(self) -> AppareilMacro:
        if self.article and self.definition:
            raise ValueError("`article` ou `definition`, pas les deux")
        if self.articles and not self.article:
            raise ValueError("`articles` complète `article`")
        if (self.cable is None) != (self.fiche_cable is None):
            raise ValueError("`cable` et `fiche_cable` vont ensemble (fiche d'un câble confectionné)")
        return self


class PlacementMacro(Modele):
    appareil: str
    """Identifiant d'un appareil de la macro."""
    fonction: str | None = None
    """Nom de la fonction ; à défaut, la fonction principale."""
    designation: str | None = None
    """Désignation de la fonction (borne `1` du bornier)."""
    definition: str | None = None
    """Définition de la fonction, quand nom et désignation ne suffisent pas (broche mâle 1 et broche femelle 1)."""
    symbole: str | None = None
    x: Coordonnee
    y: Coordonnee
    rotation: Rotation = 0
    miroir: bool = False
    conducteurs: EntierPositif | None = None
    """Représentation unifilaire : nombre de conducteurs écrit sur la barre oblique."""
    paire: bool = False
    """Renvoi de paire (Paarverweis) : seconde représentation de la fonction, sans connexion."""
    renvois: Literal["jamais", "toujours"] | None = None
    """Affichage des renvois croisés (« Querverweisanzeige » d'EPLAN) ; vide : automatique."""

    @model_validator(mode="before")
    @classmethod
    def _variante(cls, donnees: Any) -> Any:
        return _lire_variante_macro(donnees, miroir=True)

    @property
    def variante(self) -> str:
        return variante(self.rotation, self.miroir)


def _lire_variante_macro(donnees: Any, miroir: bool) -> Any:
    """`variante: B` d'une macro, saisie à la place de `rotation` et `miroir` (comme EPLAN) : traduite
    en (rotation, miroir), seuls stockés — l'empreinte de la macro n'en dépend pas."""
    if not isinstance(donnees, dict) or donnees.get("variante") is None:
        if isinstance(donnees, dict):
            donnees = {k: v for k, v in donnees.items() if k != "variante"}
        return donnees
    donnees = dict(donnees)
    lettre = lire_variante(donnees.pop("variante"))
    if not miroir and lettre not in VARIANTES_SANS_MIROIR:
        raise ValueError(f"variante {lettre} : un symbole de liaison ne se retourne pas en miroir ({', '.join(VARIANTES_SANS_MIROIR)})")
    rotation, mir = VARIANTES[lettre]
    if donnees.get("rotation", rotation) != rotation or (miroir and bool(donnees.get("miroir", mir)) != mir):
        raise ValueError(f"variante {lettre} contraire à la rotation ou au miroir donnés")
    donnees["rotation"] = rotation
    if miroir:
        donnees["miroir"] = mir
    return donnees


class PointBoiteMacro(Modele):
    designation: str = Field(min_length=1, max_length=40)
    """Désignation du point ; deux points de même désignation sont deux points distincts (comme EPLAN)."""
    cote: Direction = "haut"
    position: Coordonnee
    fonction: str | None = Field(default=None, min_length=1, max_length=60, exclude_if=lambda v: v is None)
    """Boîte noire de plusieurs fonctions : nom de la fonction de l'appareil dont le point est représenté ; absent :
    la fonction de la boîte."""


class BoiteNoireMacro(Modele):
    appareil: str
    fonction: str | None = None
    designation: str | None = None
    definition: str | None = None
    x: Coordonnee
    y: Coordonnee
    largeur: ReelPositif | None = None
    hauteur: ReelPositif | None = None
    cote: Direction = "haut"
    """Bord des points générés quand `points` est absent."""
    points: list[PointBoiteMacro] | None = None
    """Points de connexion d'appareil ; absent : un par point de la fonction."""
    objets: list[ObjetMacro] = []
    """Textes et graphiques libres de la boîte noire (coordonnées relatives à son coin haut gauche) : ils la
    suivent quand elle bouge et disparaissent avec elle."""
    paire: bool = False
    """Renvoi de paire (Paarverweis) : seconde représentation de la fonction, sans connexion."""
    renvois: Literal["jamais", "toujours"] | None = None
    """Affichage des renvois croisés (« Querverweisanzeige » d'EPLAN) ; vide : automatique."""


class LiaisonMacro(Modele):
    type: Literal["angle", "t", "double"]
    x: Coordonnee
    y: Coordonnee
    rotation: Rotation = 0
    cibles: str | None = None
    """Ordre de câblage choisi au nœud : bras des cibles (`droite,bas`), dans les directions du symbole sans
    rotation ; vide : ordre de lecture."""
    representation: Literal["point", "t"] | None = None
    """Représentation propre d'une dérivation en T (« Als Punkt darstellen » d'EPLAN) ; vide : réglage du projet."""

    @model_validator(mode="before")
    @classmethod
    def _variante(cls, donnees: Any) -> Any:
        return _lire_variante_macro(donnees, miroir=False)

    @model_validator(mode="after")
    def _cibles(self) -> LiaisonMacro:
        if self.cibles:
            bras = {"angle": ("droite", "bas"), "t": ("gauche", "droite", "bas"), "double": ("gauche", "droite", "bas", "haut")}[self.type]
            liste = [c.strip() for c in self.cibles.split(",") if c.strip()]
            if len(liste) != len(bras) - 1 or len(set(liste)) != len(liste) or any(c not in bras for c in liste):
                raise ValueError(f"cibles d'un symbole de liaison {self.type} : {len(bras) - 1} bras distincts parmi {', '.join(bras)}")
        if self.representation is not None and self.type != "t":
            raise ValueError(f"représentation en point ou en T : dérivation en T seulement (symbole {self.type})")
        return self


class LigneLiaisonMacro(Modele):
    """Ligne de liaison dessinée à la main entre deux points de connexion de la macro."""

    x1: Coordonnee
    y1: Coordonnee
    x2: Coordonnee
    y2: Coordonnee
    points: list[tuple[Coordonnee, Coordonnee]] | None = Field(default=None, exclude_if=lambda v: v is None)
    """Coudes de la ligne (mm, relatifs au point d'insertion), du premier bout vers le second ; chaque coordonnée peut
    venir d'une variable (`["{x_coude}", 20]`), comme les autres positions de la macro."""


class InterruptionMacro(Modele):
    cle: str = Field(min_length=1)
    x: Coordonnee
    y: Coordonnee
    direction: Direction = "gauche"
    source_etoile: bool = False
    tous_renvois: bool = False


class PotentielMacro(Modele):
    x: Coordonnee
    y: Coordonnee
    nom: str | None = None
    nature: Literal["AC", "DC"] | None = None
    role: str | None = None
    tension: str | None = None
    couleur: str | None = None
    section: ReelPositif | None = None


class CoupureMacro(Modele):
    """Point de coupure (« Verbindung unterbrechen » d'EPLAN) : posé sur une liaison de l'autoconnecting de la macro."""

    x: Coordonnee
    y: Coordonnee


class DefinitionLiaisonMacro(Modele):
    x: Coordonnee
    y: Coordonnee
    numero: str | None = None
    couleur: str | None = None
    section: ReelPositif | None = None
    type_conducteur: str | None = None
    paire: str | None = Field(default=None, exclude_if=lambda v: v is None)
    """Indice de paire de la connexion (Paarindex d'EPLAN)."""
    externe: bool = Field(default=False, exclude_if=lambda v: not v)
    """Type de représentation « externe » de la connexion."""
    section_alternative: str | None = Field(default=None, exclude_if=lambda v: v is None)
    """Section ou diamètre alternatif de la connexion (`14 AWG`)."""
    inverse: bool = Field(default=False, exclude_if=lambda v: not v)
    """Source et cible de la connexion échangées (« Quelle und Ziel vertauschen » d'EPLAN)."""
    garder_fil: bool = Field(default=False, exclude_if=lambda v: not v)
    """Garder un fil entre deux bornes d'un même bornier : pas de pont créé d'office (E-08-048)."""


class ObjetMacro(Modele):
    """Dessin libre de la macro (texte, note, cadre, ligne, rectangle, cercle, ellipse, polyligne, texte spécial)."""

    type: Literal["texte", "note", "cadre", "ligne", "rectangle", "cercle", "ellipse", "polyligne", "structure", "special",
                  "rapport"] = "texte"
    x: Coordonnee
    y: Coordonnee
    largeur: float | None = None
    hauteur: float | None = None
    contenu: str | None = None
    textes: dict[str, str] | None = None
    """Texte multilingue (`{"fr": …, "de": …}`) d'un texte, d'une note ou d'un cadre."""
    x2: Coordonnee | None = None
    y2: Coordonnee | None = None
    points: list[tuple[Coordonnee, Coordonnee]] | None = None
    """Sommets d'une polyligne (mm) ; chaque coordonnée peut venir d'une variable."""
    epaisseur: float | None = Field(default=None, gt=0)
    style: Literal["continu", "tirets", "mixte", "pointille"] | None = None
    ferme: bool = False
    lien: str | None = Field(default=None, max_length=500)
    """Hyperlien d'un texte, d'une note ou d'un cadre : site, courriel ou document (comme EPLAN)."""
    taille_texte: float | None = Field(default=None, gt=0)
    """Hauteur d'un texte ou d'une note (mm) ; vide : la taille par défaut."""
    angle: float | None = None
    """Angle d'un texte ou d'une note (degrés, sens trigonométrique)."""
    rempli: bool = False
    """Surface remplie d'une forme fermée (« Fläche füllen » d'EPLAN)."""
    alignement: Literal["centre", "droite"] | None = None
    """Alignement d'un texte ou d'une note sur son point (vide : à gauche), comme EPLAN ; le miroir l'inverse."""
    ilots: list[list[tuple[Coordonnee, Coordonnee]]] | None = Field(default=None, exclude_if=lambda v: v is None)
    """Îlots d'une polyligne fermée (contours intérieurs, surface trouée remplie en pair-impair)."""
    fleches: Literal["debut", "fin", "deux"] | None = Field(default=None, exclude_if=lambda v: v is None)
    """Flèches d'une ligne ou d'une polyligne ouverte (début, fin, les deux)."""
    filtre: str | None = Field(default=None, max_length=200, exclude_if=lambda v: v is None)
    """Rapport intégré (type `rapport`, `contenu` : le code de son formulaire) : filtre de structure des données ;
    son contenu se recalcule à l'insertion, comme un rapport intégré copié d'EPLAN s'actualise au collage."""

    @field_validator("alignement", mode="before")
    @classmethod
    def _gauche(cls, v: Any) -> Any:
        return None if v in ("gauche", "") else v


class TraitCableMacro(Modele):
    """Définition de câble tracée en travers des liaisons (trait de x1, y1 à x2, y2)."""

    appareil: str
    """Identifiant du câble dans la macro."""
    x1: Coordonnee
    y1: Coordonnee
    x2: Coordonnee
    y2: Coordonnee


class BlindageMacro(Modele):
    """Symbole de blindage du câble `appareil` de la macro, de (x1, y1) à (x2, y2), en travers des liaisons, avec
    son point de blindage au bout `raccord` tourné vers `direction`."""

    appareil: str
    """Identifiant du câble dans la macro."""
    conducteur: str | None = None
    """Désignation du blindage (`SH`) quand le câble en a plusieurs ; à défaut, son premier blindage."""
    x1: Coordonnee
    y1: Coordonnee
    x2: Coordonnee
    y2: Coordonnee
    raccord: Literal["debut", "fin"] | None = "fin"
    direction: Direction = "bas"


class AffectationMacro(Modele):
    """Conducteur du câble affecté à une connexion, donnée par ses deux bouts dans la macro : `-X1:3` (borne ou
    broche 3 de -X1) ou `-K1:A1` (point A1 de -K1)."""

    cable: str
    conducteur: str
    de: str = Field(pattern=r".:.")
    vers: str = Field(pattern=r".:.")
    automatique: bool = False


class AccessoireRailMacro(Modele):
    """Accessoire posé sur le rail de la macro : butée d'extrémité, plaque d'extrémité, séparateur."""

    type: Literal["butee", "plaque_extremite", "separateur"]
    designation: str | None = None
    """Désignation dans la macro (`B1`) ; à l'insertion, une désignation prise dans le projet est renumérotée."""
    position: Coordonnee | None = None
    """Position le long du rail (mm réels, depuis l'origine de la macro) ; vide : après le dernier posé."""
    largeur: float | None = Field(default=None, gt=0)
    """Épaisseur le long du rail (mm) ; vide : celle de l'article, sinon le défaut du type."""
    article: str | None = None
    de: str | None = None
    """Accessoire posé depuis la liste d'accessoires d'un article (compté avec lui) : `rail` (l'article du rail
    qui le porte) ou l'appareil de la macro (`-K1`, `-X1:3`)."""


class ObjetImplantationMacro(Modele):
    """Objet d'implantation (page d'implantation, mm réels) : armoire, plaque, rail, goulotte, porte, découpe, chemin,
    zone interdite au perçage."""

    type: Literal["armoire", "plaque", "rail", "goulotte", "porte", "decoupe", "chemin", "zone_interdite", "entree_cable",
                  "passage", "plage", "jeu_barres"]
    designation: str | None = None
    """Désignation dans la macro (`R1`) ; à l'insertion, une désignation prise dans le projet est renumérotée."""
    x: Coordonnee
    y: Coordonnee
    longueur: ReelPositif | None = None
    largeur: ReelPositif | None = None
    hauteur: ReelPositif | None = None
    article: str | None = None
    vertical: bool = False
    accessoires: list[AccessoireRailMacro] = []
    """Rail : ses accessoires (butées d'extrémité, plaques d'extrémité, séparateurs)."""
    z: float | None = None
    z2: float | None = None
    """Chemin de routage : distance (mm) devant la surface de montage au début et à la fin du segment ; passage de
    câblage, plage de routage : côté avant et côté arrière."""
    capacite: float | None = Field(default=None, gt=0, exclude_if=lambda v: v is None)
    longueur_supplementaire: float | None = Field(default=None, ge=0, exclude_if=lambda v: v is None)
    """Passage de câblage : capacité (mm²) et longueur ajoutée à chaque fil qui le traverse."""
    forme: Literal["rectangulaire", "ronde", "contour"] | None = None
    """Découpe : `ronde` (diamètre `largeur`), `contour` (contour libre : `points`) ; absente : rectangulaire."""
    points: list[tuple[Coordonnee, Coordonnee]] | None = Field(default=None, exclude_if=lambda v: v is None)
    """Découpe en contour libre : sommets depuis (`x`, `y`), mm, y vers le bas (comme la page) ; chaque coordonnée peut
    venir d'une variable."""
    portee: Literal["percage", "placement", "tout"] | None = Field(default=None, exclude_if=lambda v: v is None)
    """Zone interdite : portée (`placement` : zone verrouillée, aucun appareil ne s'y place ; `tout` : les deux) ;
    absente : perçage."""
    legende: Literal["fenetre", "page"] | None = Field(default=None, exclude_if=lambda v: v is None)
    """Plaque, porte : légende d'armoire (numéros de position ; `fenetre` : légende dessinée sur la page)."""
    thermique: dict[str, Any] | None = Field(default=None, exclude_if=lambda v: v is None)
    """Armoire : réglages de conception thermique propres (`installation`, `t_ext`, `t_int_max`, `simultaneite`)."""
    barres: dict[str, Any] | None = Field(default=None, exclude_if=lambda v: v is None)
    """Jeu de barres : ses réglages (`poles`, `entraxe`, `barre_hauteur`, `barre_epaisseur`, `supports`,
    `article_support`, `courant`) ; absents : les défauts."""


class ObjetTopologieMacro(Modele):
    """Objet d'un réseau de topologie (page de topologie, mm sur la page) : point de routage, chemin de routage, cible."""

    type: Literal["point", "chemin", "cible"]
    designation: str | None = None
    """Désignation dans la macro (`PR1`, `CR1`) ; à l'insertion, une désignation prise dans le projet est renumérotée."""
    x: float
    y: float
    points: list[tuple[float, float]] | None = Field(default=None, exclude_if=lambda v: v is None)
    """Chemin : ses sommets, du départ à l'arrivée."""
    depart: int | None = Field(default=None, ge=0, exclude_if=lambda v: v is None)
    arrivee: int | None = Field(default=None, ge=0, exclude_if=lambda v: v is None)
    """Chemin : rang (depuis 0) dans `objets_topologie` du point ou de la cible où il commence et où il finit."""
    structure: str | None = Field(default=None, exclude_if=lambda v: v is None)
    """Point de routage de structure : la structure représentée (`+S01`), si le projet d'arrivée l'a et qu'elle n'y a
    pas déjà son point ; sinon un point de routage simple."""
    appareil: str | None = Field(default=None, exclude_if=lambda v: v is None)
    """Cible : repère complet de l'appareil représenté ; absent du projet d'arrivée, ou déjà représenté par une cible :
    la cible devient un point de routage."""
    longueur: float | None = Field(default=None, ge=0, exclude_if=lambda v: v is None)
    """Longueur de routage saisie (m)."""
    type_chemin: str | None = Field(default=None, exclude_if=lambda v: v is None)
    section: float | None = Field(default=None, gt=0, exclude_if=lambda v: v is None)
    """Chemin : type (tube, goulotte, chemin de câbles) et section utile (mm²)."""


class AppareilImplantationMacro(Modele):
    """Appareil placé en implantation (coin haut gauche, mm réels), accroché au rail `rail` de la macro."""

    appareil: str
    designation: str | None = None
    """Désignation de la fonction placée (borne `3` d'un bornier) ; à défaut, la fonction placable de l'appareil."""
    x: Coordonnee
    y: Coordonnee
    rotation: Literal[0, 90, 180, 270] = 0
    """À 90 et 270, les dimensions de l'article sont échangées."""
    rail: str | None = None
    article: int = Field(default=0, ge=0)
    """Rang de l'article placé (0 : l'article principal ; 1, 2… : articles supplémentaires de la fonction)."""
    degagements: Degagements | None = Field(default=None, exclude_if=lambda v: v is None)
    """Dégagements de montage propres au placement (vus de face avant rotation) ; absent : ceux de l'article."""
    adaptateur: str | None = Field(default=None, exclude_if=lambda v: v is None)
    """Article de l'adaptateur qui pose l'appareil sur un jeu de barres (`rail` est alors un jeu de barres)."""
    poles: str | None = Field(default=None, exclude_if=lambda v: v is None)
    """Pôles du jeu de barres pris par l'appareil (`L1`, `L2-L3`, `L1+N`) ; absent : par défaut (ceux de l'appareil depuis L1)."""


class ContenuMacro(Modele):
    """Représentations d'une page (ou d'un extrait de page)."""

    placements: list[PlacementMacro] = []
    boites_noires: list[BoiteNoireMacro] = []
    liaisons: list[LiaisonMacro] = []
    lignes_liaison: list[LigneLiaisonMacro] = []
    """Lignes de liaison dessinées à la main (en plus de l'autoconnecting)."""
    interruptions: list[InterruptionMacro] = []
    potentiels: list[PotentielMacro] = []
    definitions_liaison: list[DefinitionLiaisonMacro] = []
    coupures: list[CoupureMacro] = Field(default=[], exclude_if=lambda v: not v)
    """Points de coupure : liaisons de l'autoconnecting interrompues (rien n'est imprimé)."""
    objets: list[ObjetMacro] = []
    traits_cable: list[TraitCableMacro] = []
    blindages: list[BlindageMacro] = []
    """Symboles de blindage des câbles de la macro."""
    objets_implantation: list[ObjetImplantationMacro] = []
    """Page d'implantation : armoire, plaque, rails et goulottes (coordonnées en mm réels)."""
    appareils_implantation: list[AppareilImplantationMacro] = []
    """Page d'implantation : appareils placés (coordonnées en mm réels)."""
    objets_topologie: list[ObjetTopologieMacro] = Field(default=[], exclude_if=lambda v: not v)
    """Page de topologie : points de routage, chemins de routage et cibles du réseau."""


class PageMacro(ContenuMacro):
    numero: int = Field(default=1, ge=1)
    """Numéro relatif : 1 = première page insérée."""
    type: str = "multipolaire"
    nom: TexteMacro = ""
    structure: str | None = None
    """Structure relative de la page (aspects remplacés, `&` compris)."""
    cartouche: str | None = None
    echelle: float | None = Field(default=None, gt=0)
    """Page d'implantation : échelle (5 pour 1:5)."""
    vue: Literal["porte", "gauche", "droite"] | None = None
    """Page d'implantation : vue (vide : face)."""
    formulaire: str | None = None
    """Page de garde : formulaire du standard qui la met en page."""


class CadreMacro(Modele):
    """Bord de macro (Makrokasten d'EPLAN) gardé dans la macro : le rectangle de la zone d'où elle a été créée,
    relatif au point d'insertion (EPLAN : « le bord de macro est enregistré dans la macro selon la découpe »)."""

    x: float
    y: float
    largeur: float = Field(gt=0)
    hauteur: float = Field(gt=0)


class VarianteMacro(ContenuMacro):
    """Variante de représentation (A à P, comme EPLAN) : le même contenu, dessiné autrement."""

    code: str = Field(default="A", pattern=r"^[A-P]$")
    nom: Textes = {}
    representation: Literal["multipolaire", "unifilaire", "vue_ensemble", "graphique", "implantation", "topologie"] | None = Field(
        default=None, exclude_if=lambda v: v is None)
    """Type de page de la représentation (EPLAN : une macro porte des variantes par type de représentation, par exemple
    la représentation multipolaire et l'implantation du même ensemble) ; vide : toute page de schéma. Insérer une
    représentation propose les autres, posées sur les appareils de la première (`liee`)."""
    cadre: CadreMacro | None = None
    """Macro de fenêtre ou de symbole créée depuis une zone ou un bord de macro : son bord, relatif au point
    d'insertion (l'origine des coordonnées de la variante)."""
    pages: list[PageMacro] = []
    """Macro de page : les pages ; macro de fenêtre : vide (le contenu est celui de la variante)."""
    affectations: list[AffectationMacro] = []
    """Conducteurs des câbles de la macro affectés aux connexions, une fois tout posé."""

    def contenus(self) -> list[ContenuMacro]:
        return [*self.pages] if self.pages else [self]


TYPES_MACRO = ("fenetre", "symbole", "page")
FENETRES = ("fenetre", "symbole")
"""Macros insérées en un point d'une page (fenêtre et symbole)."""


class Macro(Modele):
    code: str = Field(pattern=CODE)
    type: Literal["fenetre", "symbole", "page"] = "fenetre"
    """`fenetre` : un extrait de page inséré en un point ; `symbole` (Symbolmakro d'EPLAN, `.ems`) : une seule
    représentation (un symbole, ou une boîte noire avec ses points, textes et graphiques — macro de boîte noire)
    insérée en un point comme un symbole ; `page` : une ou plusieurs pages entières."""
    nom: Textes = {}
    description: Textes = {}
    variables: list[VariableMacro] = []
    jeux: list[JeuValeurs] = []
    appareils: list[AppareilMacro] = []
    """Appareils communs aux variantes."""
    variantes: list[VarianteMacro] = Field(min_length=1)
    notes: str | None = None

    def variante(self, code: str | None = None) -> VarianteMacro:
        if code is None:
            return self.variantes[0]
        v = next((x for x in self.variantes if x.code == code), None)
        if v is None:
            raise ValueError(f"variante {code!r} absente de la macro {self.code} ({[x.code for x in self.variantes]})")
        return v

    def jeu(self, nom: str) -> JeuValeurs:
        j = next((x for x in self.jeux if x.nom == nom), None)
        if j is None:
            raise ValueError(f"jeu de valeurs {nom!r} absent de la macro {self.code} ({[x.nom for x in self.jeux]})")
        return j


# --- Dictionnaire de traduction (Übersetzung d'EPLAN) ------------------------------


class EntreeDictionnaire(Modele):
    """Entrée du dictionnaire : un texte source dans une langue, ses traductions dans les autres.

    La clé est le texte source **normalisé** (`tableau.traduction.normaliser`) : la casse et les
    espaces multiples ne distinguent pas deux entrées."""

    langue: str = Field(min_length=2, max_length=10)
    """Langue du texte source."""
    source: str = Field(min_length=1)
    textes: Textes = {}
    """Langue cible → texte traduit."""
    ne_pas_traduire: bool = Field(default=False, exclude_if=lambda v: not v)
    """Mot à ne pas traduire (« Nicht zu übersetzende Wörter » d'EPLAN) : repris tel quel dans toutes les langues,
    jamais signalé manquant ni exporté. Sans `textes`."""


# --- Surcharges et masquage (gestion des articles de l'atelier) ------------------------------------------


class SurchargeArticle(Modele):
    """Article d'un autre fichier du profil modifié dans l'atelier (gestion des articles d'EPLAN) : **copie complète**
    écrite dans `articles/atelier.yaml`, qui remplace la définition d'origine au chargement. Le fichier d'origine (saisi
    à la main, importé d'un catalogue) n'est jamais réécrit. `empreinte_origine` : celle de l'original au moment de la
    surcharge ; l'original changé depuis (catalogue réimporté) est signalé, la surcharge l'emporte toujours."""

    article: Article
    origine: str | None = Field(default=None, max_length=300)
    """Fichier d'origine, relatif à `bibliotheque/` (indicatif : l'original est retrouvé par sa clé)."""
    empreinte_origine: str | None = Field(default=None, max_length=64)


# --- Bibliothèque ---------------------------------------------------------------


class Bibliotheque(Modele):
    fabricants: list[Fabricant] = []
    fournisseurs: list[Fournisseur] = []
    schemas_identifiants: list[SchemaIdentifiant] = []
    definitions: list[DefinitionFonction] = []
    symboles: list[Symbole] = []
    articles: list[Article] = []
    macros: list[Macro] = []
    traductions: list[EntreeDictionnaire] = []
    """Dictionnaire de traduction du profil."""

    def article(self, cle: str) -> Article | None:
        return next((a for a in self.articles if a.cle == cle), None)
