"""Projet, repères de structure, appareils, fonctions, révisions (modèle v0.2, calqué sur EPLAN).

- Un **repère de structure** a un aspect IEC 81346 : `==` groupe fonctionnel, `=` installation,
  `++` lieu d'implantation, `+` lieu de montage (une armoire est un lieu de montage), `&` type de
  document, `#` libre.
- Un **appareil** est un repère d'appareil (`-K1`) sous une structure (`=A1+S01`). Ses **fonctions**
  portent les articles (comme les fonctions principales d'EPLAN) et les points de connexion.
- Une borne est une fonction principale de son bornier : `-X1:1` est la fonction de désignation
  `1` de l'appareil `-X1`, avec son propre article. Le bornier a une **définition de bornier**
  (fonction de type `definition_bornier`, sans désignation) qui porte ses accessoires, et des
  **ponts** entre bornes (`Pont`), comme dans EPLAN.
- Un **câble** est un appareil (`-W1`) dont la fonction principale est la **définition de câble**
  (type `definition_cable`, elle porte l'article du câble) ; ses **conducteurs** (types `conducteur`
  et `blindage`) sont des fonctions désignées par leur couleur ou leur numéro (`-W1:BK`), avec leur
  section (`proprietes["section"]`). Un conducteur est affecté à une connexion (`AffectationConducteur`).
- Une **fiche** (connecteur) est un appareil (`-X2`) dont la fonction principale est la **définition de
  fiche** (type `definition_fiche`, elle porte l'article) ; ses **broches** sont des fonctions désignées
  par leur numéro (`-X2:1`), de type `broche_male`, `broche_femelle` ou `broche_paire` (deux points
  traversants, comme une borne). Une broche mâle et une broche femelle de même désignation forment une
  paire : le potentiel passe de l'une à l'autre.
- Une **carte d'automate** est un appareil (`-A1`) dont la fonction principale est la **boîte d'automate**
  (type `boite_automate`, SPS-Kasten d'EPLAN, elle porte l'article et les réglages de la carte : **station**
  (CPU), **châssis** et **emplacement**, adresse de départ, format d'adresse) ; ses **points de connexion
  automate** sont des fonctions désignées (`-A1:I0`), d'un type de signal (`entree_binaire` DI,
  `sortie_binaire` DO, `entree_analogique` AI, `sortie_analogique` AO, `alimentation_automate`,
  `bus_automate`), avec leur **adresse** (`%I0.0`), leur **mnémonique** et leur texte de fonction
  (`libelle`) ; un point de bus porte le nom du **bus** et son **adresse de station**. Une **liaison de bus**
  (`LiaisonBus`) relie deux points de bus, portée au besoin par un câble de bus (topologie de bus d'EPLAN).

Les repères sont des attributs contrôlés, jamais des clés : un doublon est un **constat**.
"""

from __future__ import annotations

import uuid
from contextvars import ContextVar
from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from tableau.db.base import Base, Trace
from tableau.db.bibliotheque import (
    Article,
    DefinitionFonction,
    GabaritFonction,
    GabaritPoint,
)
from tableau.db.modeles import Profil, VersionStandard, _enum


class StatutRevision(StrEnum):
    BROUILLON = "brouillon"
    FIGEE = "figee"


ASPECTS = ("==", "=", "++", "+", "&", "#")
"""Aspects des repères de structure, dans l'ordre d'écriture d'un repère complet."""

ASPECTS_APPAREIL = ("==", "=", "++", "+", "#")
"""Le type de document (`&`) ne qualifie que les pages."""


LANGUE_SORTIE: ContextVar[str | None] = ContextVar("langue_sortie", default=None)
"""Langue de sortie d'un export (« PDF-Ausgabesprache » d'EPLAN) : les textes multilingues du projet se dessinent dans
cette langue au lieu de `Projet.langue` (`Projet.langue_sortie`, `tableau.exports.pdf.exporter_pdf`)."""


class Projet(Trace, Base):
    __tablename__ = "projet"
    __table_args__ = (UniqueConstraint("profil_id", "code"),)

    profil_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profil.id"))
    code: Mapped[str] = mapped_column(String(60))
    """Identifiant court, unique dans le profil (commandes, noms de fichiers)."""
    titre: Mapped[str] = mapped_column(String(300))
    langue: Mapped[str] = mapped_column(String(10))
    version_standard_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("version_standard.id"))
    proprietes: Mapped[dict] = mapped_column(default=dict)
    """Propriétés libres du projet (client, numéro de commande…), lues par le cartouche et les rapports."""

    @property
    def langue_sortie(self) -> str:
        """Langue des textes dessinés : `LANGUE_SORTIE` pendant une sortie dans une autre langue (PDF), sinon
        `langue`."""
        return LANGUE_SORTIE.get() or self.langue
    schema_controle: Mapped[str | None] = mapped_column(String(60))
    """Schéma de vérification suivi par le projet (code d'un schéma du standard) ; vide : celui du
    standard (`controle_defaut`), comme le schéma de contrôle choisi dans les réglages d'un projet EPLAN."""
    nuages_revision: Mapped[bool | None] = mapped_column(Boolean, default=True)
    """Affichage des nuages de révision et des marques de modification (vide ou vrai : affichés),
    comme le réglage d'affichage des Revisionswolken d'EPLAN."""
    traduction_saisie: Mapped[bool | None] = mapped_column(Boolean)
    """Traduction à la saisie (« Bei Eingabe übersetzen », réglage de projet d'EPLAN) : vrai ou faux ; vide : le réglage
    `traduction.a_la_saisie` du standard (`tableau.db.traduction.traduire_a_la_saisie`)."""
    notes: Mapped[str | None] = mapped_column(Text)
    positions: Mapped[dict | None] = mapped_column()
    """Numéros de position enregistrés (« Positionsnummerierung » d'EPLAN, `tableau.db.nomenclature.numeroter_positions`) :
    réglage de la dernière numérotation et numéros attribués ; vide : numéros calculés (1, 2… dans l'ordre)."""

    profil: Mapped[Profil] = relationship()
    version_standard: Mapped[VersionStandard] = relationship()
    structures: Mapped[list[RepereStructure]] = relationship(
        back_populates="projet", cascade="all, delete-orphan", order_by=lambda: [RepereStructure.aspect, RepereStructure.ordre, RepereStructure.code]
    )
    appareils: Mapped[list[Appareil]] = relationship(back_populates="projet", cascade="all, delete-orphan")
    liaisons_bus: Mapped[list[LiaisonBus]] = relationship(back_populates="projet", cascade="all, delete-orphan",
                                                          overlaps="liaisons_bus_a,liaisons_bus_b")
    """Liaisons de bus entre ports de bus (topologie de bus)."""
    revisions: Mapped[list[Revision]] = relationship(back_populates="projet", order_by="Revision.numero")


class RepereStructure(Trace, Base):
    """Identifiant de structure d'un aspect : `=A1`, `+S01`, `&EFS`…"""

    __tablename__ = "repere_structure"
    __table_args__ = (UniqueConstraint("projet_id", "aspect", "code"),)

    projet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projet.id"))
    aspect: Mapped[str] = mapped_column(String(2))
    code: Mapped[str] = mapped_column(String(60))
    """Sans le préfixe d'aspect ; un point sépare les niveaux (`A1.B2`)."""
    description: Mapped[dict] = mapped_column(default=dict)
    ordre: Mapped[int] = mapped_column(Integer, default=0)

    projet: Mapped[Projet] = relationship(back_populates="structures")

    @property
    def texte(self) -> str:
        return f"{self.aspect}{self.code}"


class _Structure:
    """Colonnes de structure communes aux appareils et aux pages."""

    groupe_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("repere_structure.id"))
    """`==` groupe fonctionnel."""
    installation_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("repere_structure.id"))
    """`=` installation."""
    implantation_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("repere_structure.id"))
    """`++` lieu d'implantation."""
    lieu_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("repere_structure.id"))
    """`+` lieu de montage (l'armoire)."""
    libre_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("repere_structure.id"))
    """`#` libre."""


COLONNES_ASPECT = {"==": "groupe", "=": "installation", "++": "implantation", "+": "lieu", "#": "libre", "&": "document"}


def structure_de(objet) -> dict[str, RepereStructure]:
    """Aspect → repère de structure renseigné, dans l'ordre d'écriture."""
    return {a: r for a in ASPECTS if (r := getattr(objet, COLONNES_ASPECT[a], None)) is not None}


def texte_structure(objet) -> str:
    return "".join(r.texte for r in structure_de(objet).values())


def dans_structure(objet, filtre: dict[str, str]) -> bool:
    """Vrai si, pour chaque aspect du filtre (`lire_structure`), le repère de l'objet a le même code
    ou un niveau inférieur (`+S01` garde `+S01` et `+S01.R1`, pas `+S010`)."""
    return codes_dans_structure({a: r.code for a, r in structure_de(objet).items()}, filtre)


def codes_dans_structure(codes: dict[str, str], filtre: dict[str, str]) -> bool:
    """La règle de `dans_structure` pour une structure donnée par ses codes (aspect → code, `lire_structure`) : celle
    d'un objet qui désigne sa structure par son texte (fourniture)."""
    return all((c := codes.get(a)) is not None and (c == code or c.startswith(code + "."))
               for a, code in filtre.items())


class Appareil(_Structure, Trace, Base):
    """Repère d'appareil sous une structure. Ses fonctions portent articles et points de connexion."""

    __tablename__ = "appareil"

    projet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projet.id"))
    identifiant: Mapped[str] = mapped_column(String(60))
    """Repère d'appareil sans la structure : `-K1`, `-X1`."""
    repere_manuel: Mapped[bool] = mapped_column(Boolean, default=False)
    """Repère posé à la main (saisi, pas proposé) : la numérotation d'ensemble le conserve si le
    standard le demande (« manuell vergebene BMK beibehalten » d'EPLAN)."""
    libelle: Mapped[dict] = mapped_column(default=dict)
    proprietes: Mapped[dict] = mapped_column(default=dict)
    """Propriétés libres de l'appareil (nom d'hôte, état neuf ou existant, acheteur…)."""
    notes: Mapped[str | None] = mapped_column(Text)
    cable_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("appareil.id", ondelete="SET NULL"))
    """Fiche d'un **câble confectionné** (vorkonfektioniertes Kabel d'EPLAN) : le câble dont l'article la
    comprend. Elle est comptée avec lui dans la nomenclature (EPLAN : « In Stückliste unterdrücken »)."""
    fiche_cable: Mapped[str | None] = mapped_column(String(40))
    """Nom de la fiche dans l'article du câble confectionné (`X1`) : le brochage des conducteurs le cite."""
    fiche_appariee_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("appareil.id", ondelete="SET NULL"))
    """Fiche **mâle** appariée à une fiche femelle d'un autre repère (EPLAN : fiches de plusieurs appareils,
    `-X2` mâle enfiché dans `-X3` femelle) : porté par la fiche mâle, il vise la fiche femelle. Les broches de
    même désignation sont au même potentiel et le plan de fiche montre les deux fiches ensemble."""
    imbrique_dans_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("appareil.id", ondelete="SET NULL"))
    """Appareil **imbriqué** dans la boîte noire d'un autre appareil (EPLAN : « Schachteln », l'appareil `-H1` posé
    dans la boîte `-U1` devient `-U1-H1`) : l'appareil de la boîte. Son repère est alors le repère subordonné
    (`identifiant` = celui de la boîte suivi du sien) ; sorti de la boîte, il reprend son dernier niveau (`-H1`)."""

    projet: Mapped[Projet] = relationship(back_populates="appareils")
    cable: Mapped[Appareil | None] = relationship(remote_side="Appareil.id", foreign_keys="Appareil.cable_id",
                                                   back_populates="fiches_cable")
    fiches_cable: Mapped[list[Appareil]] = relationship(back_populates="cable", foreign_keys="Appareil.cable_id")
    """Fiches d'un câble confectionné, posées avec lui."""
    fiche_appariee: Mapped[Appareil | None] = relationship(remote_side="Appareil.id", foreign_keys="Appareil.fiche_appariee_id",
                                                            back_populates="fiches_males")
    """Fiche femelle appariée (portée par la fiche mâle)."""
    fiches_males: Mapped[list[Appareil]] = relationship(back_populates="fiche_appariee", foreign_keys="Appareil.fiche_appariee_id")
    """Fiche femelle : la fiche mâle qui lui est appariée (une au plus)."""
    imbrique_dans: Mapped[Appareil | None] = relationship(remote_side="Appareil.id", foreign_keys="Appareil.imbrique_dans_id",
                                                          back_populates="imbriques")
    """Appareil de la boîte noire dans laquelle celui-ci est imbriqué (`-U1` pour `-U1-H1`)."""
    imbriques: Mapped[list[Appareil]] = relationship(back_populates="imbrique_dans", foreign_keys="Appareil.imbrique_dans_id")
    """Appareils imbriqués dans celui-ci : détachés par l'ORM (journalisé) quand il est supprimé."""
    groupe: Mapped[RepereStructure | None] = relationship(foreign_keys="Appareil.groupe_id")
    installation: Mapped[RepereStructure | None] = relationship(foreign_keys="Appareil.installation_id")
    implantation: Mapped[RepereStructure | None] = relationship(foreign_keys="Appareil.implantation_id")
    lieu: Mapped[RepereStructure | None] = relationship(foreign_keys="Appareil.lieu_id")
    libre: Mapped[RepereStructure | None] = relationship(foreign_keys="Appareil.libre_id")
    fonctions: Mapped[list[Fonction]] = relationship(
        back_populates="appareil", cascade="all, delete-orphan", order_by=lambda: [Fonction.ordre]
    )
    ponts: Mapped[list[Pont]] = relationship(back_populates="bornier", cascade="all, delete-orphan")
    """Ponts entre les bornes d'un bornier."""
    liaisons_bus_cable: Mapped[list[LiaisonBus]] = relationship(back_populates="cable", foreign_keys="LiaisonBus.cable_id")
    """Câble de bus : les liaisons de bus qu'il porte (détachées si le câble disparaît)."""

    @property
    def repere(self) -> str:
        """Repère complet : `=A1+S01-K1`."""
        return texte_structure(self) + self.identifiant

    @property
    def principales(self) -> list[Fonction]:
        return [f for f in self.fonctions if f.est_principale]


class Fonction(Trace, Base):
    """Fonction d'un appareil. Une fonction principale porte les articles (comme dans EPLAN).

    `designation` distingue les fonctions principales d'un même repère : la borne `1` du bornier `-X1`."""

    __tablename__ = "fonction"

    appareil_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("appareil.id"))
    definition_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("definition_fonction.id"))
    gabarit_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("gabarit_fonction.id"))
    """Fonction tirée du modèle de fonctions d'un article."""
    nom: Mapped[str] = mapped_column(String(60))
    designation: Mapped[str | None] = mapped_column(String(40))
    est_principale: Mapped[bool] = mapped_column(Boolean, default=False)
    libelle: Mapped[dict] = mapped_column(default=dict)
    proprietes: Mapped[dict] = mapped_column(default=dict)
    ordre: Mapped[int] = mapped_column(Integer, default=0)
    adresse: Mapped[str | None] = mapped_column(String(40))
    """Adresse d'un point de connexion automate (`%I0.0`, `E0.0`, `%IW2`)."""
    mnemonique: Mapped[str | None] = mapped_column(String(80))
    """Mnémonique (adresse symbolique) d'un point de connexion automate (`Marche_pompe`)."""
    station: Mapped[str | None] = mapped_column(String(60))
    """Boîte d'automate : station (CPU) dont la carte fait partie. Les adresses sont uniques par station."""
    chassis: Mapped[str | None] = mapped_column(String(40))
    """Boîte d'automate : châssis (rack) de la carte dans la station."""
    emplacement: Mapped[str | None] = mapped_column(String(40))
    """Boîte d'automate : emplacement (slot) de la carte dans son châssis."""
    bus: Mapped[str | None] = mapped_column(String(60))
    """Point de connexion automate de type bus : nom du bus de terrain (`PN1`, `PB1`)."""
    adresse_station: Mapped[str | None] = mapped_column(String(40))
    """Point de connexion automate de type bus : adresse de station sur ce bus (`3`, `192.168.0.10`)."""

    appareil: Mapped[Appareil] = relationship(back_populates="fonctions")
    definition: Mapped[DefinitionFonction | None] = relationship()
    gabarit: Mapped[GabaritFonction | None] = relationship()
    articles: Mapped[list[ArticleFonction]] = relationship(
        back_populates="fonction", cascade="all, delete-orphan", order_by="ArticleFonction.ordre"
    )
    points: Mapped[list[PointConnexion]] = relationship(
        back_populates="fonction", cascade="all, delete-orphan", order_by="PointConnexion.ordre"
    )
    placements: Mapped[list[PlacementSymbole]] = relationship(  # noqa: F821 (tableau.db.schemas)
        back_populates="fonction", cascade="all, delete-orphan"
    )
    boites_noires: Mapped[list[BoiteNoire]] = relationship(  # noqa: F821 (tableau.db.schemas)
        back_populates="fonction", cascade="all, delete-orphan"
    )
    """Représentations de la fonction en boîte noire."""
    definitions_cable: Mapped[list[DefinitionCable]] = relationship(  # noqa: F821 (tableau.db.schemas)
        back_populates="fonction", cascade="all, delete-orphan"
    )
    """Traits de définition de câble (fonction `definition_cable` d'un câble) posés sur les pages."""
    blindages: Mapped[list[Blindage]] = relationship(  # noqa: F821 (tableau.db.schemas)
        back_populates="fonction", cascade="all, delete-orphan"
    )
    """Symboles de blindage (fonction `blindage` d'un câble) dessinés sur les pages."""
    implantations: Mapped[list[PlacementImplantation]] = relationship(  # noqa: F821 (tableau.db.schemas)
        back_populates="fonction", cascade="all, delete-orphan"
    )
    """Placements sur les pages d'implantation (vue de face aux dimensions de l'article)."""
    accessoires_implantation: Mapped[list[AccessoireImplantation]] = relationship(  # noqa: F821 (tableau.db.schemas)
        back_populates="source_fonction", foreign_keys="AccessoireImplantation.source_fonction_id"
    )
    """Accessoires de rail posés depuis la liste d'accessoires de l'article (détachés si la fonction disparaît)."""
    affectation: Mapped[AffectationConducteur | None] = relationship(
        back_populates="conducteur", cascade="all, delete-orphan", uselist=False
    )
    """Connexion portée par un conducteur de câble."""
    liaisons_bus_a: Mapped[list[LiaisonBus]] = relationship(
        back_populates="port_a", cascade="all, delete-orphan", foreign_keys="LiaisonBus.port_a_id"
    )
    liaisons_bus_b: Mapped[list[LiaisonBus]] = relationship(
        back_populates="port_b", cascade="all, delete-orphan", foreign_keys="LiaisonBus.port_b_id"
    )
    """Liaisons de bus d'un port de bus (point de connexion automate de type bus) : supprimées avec lui."""

    @property
    def liaisons_bus(self) -> list[LiaisonBus]:
        return [*self.liaisons_bus_a, *self.liaisons_bus_b]

    @property
    def representations(self) -> list:
        """Symboles placés et boîtes noires."""
        return [*self.placements, *self.boites_noires]

    @property
    def type(self) -> str | None:
        """Type de la définition (`borne`, `definition_bornier`, `bobine`…)."""
        return self.definition.type if self.definition is not None else None

    @property
    def repere(self) -> str:
        """`-K1`, ou `-X1:1` pour une fonction désignée (borne)."""
        return self.appareil.repere + (f":{self.designation}" if self.designation else "")


class ArticleFonction(Trace, Base):
    """Article d'une fonction principale, avec sa quantité (liste ordonnée, comme dans EPLAN)."""

    __tablename__ = "article_fonction"

    fonction_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fonction.id"))
    article_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("article.id"))
    quantite: Mapped[float] = mapped_column(Float, default=1)
    ordre: Mapped[int] = mapped_column(Integer, default=0)

    fonction: Mapped[Fonction] = relationship(back_populates="articles")
    article: Mapped[Article] = relationship()


class PointConnexion(Trace, Base):
    __tablename__ = "point_connexion"

    fonction_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fonction.id"))
    gabarit_point_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("gabarit_point.id"))
    marquage: Mapped[str] = mapped_column(String(40))
    """Désignation du point de connexion (`A1`, `13`, `L`)."""
    point_logique: Mapped[str | None] = mapped_column(String(40))
    nature: Mapped[str] = mapped_column(String(20))
    ordre: Mapped[int] = mapped_column(Integer, default=0)

    fonction: Mapped[Fonction] = relationship(back_populates="points")
    gabarit_point: Mapped[GabaritPoint | None] = relationship()
    points_appareil: Mapped[list[object]] = relationship("PointAppareil", back_populates="point", cascade="all, delete")
    """Points de connexion d'appareil (boîtes noires) qui représentent ce point : supprimés avec lui **par l'ORM**,
    donc journalisés, contrôlés (droits, verrous) et annulables, pas par le seul `ondelete` de la base."""


TYPES_BROCHE = ("broche_male", "broche_femelle", "broche_paire")
"""Types des broches d'une fiche : mâle (Stift), femelle (Buchse), paire mâle/femelle (Stift-Buchse-Paar)."""

TYPES_POINT_AUTOMATE = {
    "entree_binaire": "DI", "sortie_binaire": "DO", "entree_analogique": "AI", "sortie_analogique": "AO",
    "alimentation_automate": "alimentation", "bus_automate": "bus",
}
"""Types des points de connexion automate (SPS-Anschlüsse d'EPLAN) → type de signal."""

TYPES_POINT_AUTOMATE_SANS_ADRESSE = ("alimentation_automate", "bus_automate")
"""Points de connexion automate qui n'ont pas d'adresse d'entrée-sortie (alimentation de carte, bus)."""

TYPES_TRAVERSANTS = ("borne", "broche_paire")
"""Fonctions dont tous les points sont au même potentiel (borne de passage, paire de broches)."""


TYPES_PONT = ("enfichable", "a_vis", "fil", "general", "commutable")
"""Les cinq types de ponts d'EPLAN : enfichable (peigne), à vis (à étrier, « Sattelbrücke »), câblé (fil), général,
commutable (« Schaltbrücke », ouvert ou fermé : `proprietes["ouvert"]`)."""


class Pont(Trace, Base):
    """Pont entre deux bornes (étages) d'un même bornier : elles sont au même potentiel.

    Un pont `fil` est câblé : il donne aussi une connexion (type `pont`) dans la liste des connexions.
    Il peut porter un article (peigne, pont enfichable), compté dans la nomenclature."""

    __tablename__ = "pont"
    __table_args__ = (CheckConstraint("type IN ('enfichable', 'a_vis', 'fil', 'general', 'commutable')", name="ck_pont_type"),)

    bornier_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("appareil.id"))
    borne_a_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fonction.id"))
    borne_b_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fonction.id"))
    type: Mapped[str] = mapped_column(String(20), default="enfichable")
    article_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("article.id"))
    quantite: Mapped[float] = mapped_column(Float, default=1)
    proprietes: Mapped[dict] = mapped_column(default=dict)

    bornier: Mapped[Appareil] = relationship(back_populates="ponts")
    borne_a: Mapped[Fonction] = relationship(foreign_keys="Pont.borne_a_id")
    borne_b: Mapped[Fonction] = relationship(foreign_keys="Pont.borne_b_id")
    article: Mapped[Article | None] = relationship()


class LiaisonBus(Trace, Base):
    """Liaison de bus entre deux ports de bus (points de connexion automate de type `bus_automate`), comme les
    connexions entre ports de bus de la topologie de bus d'EPLAN : elle peut nommer le **câble de bus** qui la
    porte (un appareil câble du projet). L'ordre des stations d'un bus se déduit de ces liaisons, depuis le
    port maître (EPLAN : l'ordre des ports se déduit des connexions entre les ports de bus)."""

    __tablename__ = "liaison_bus"

    projet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projet.id"))
    port_a_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fonction.id", ondelete="CASCADE"))
    port_b_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fonction.id", ondelete="CASCADE"))
    cable_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("appareil.id", ondelete="SET NULL"))
    """Câble de bus (appareil câble) qui porte la liaison, s'il est saisi."""
    proprietes: Mapped[dict] = mapped_column(default=dict)

    projet: Mapped[Projet] = relationship(back_populates="liaisons_bus")
    port_a: Mapped[Fonction] = relationship(back_populates="liaisons_bus_a", foreign_keys="LiaisonBus.port_a_id")
    port_b: Mapped[Fonction] = relationship(back_populates="liaisons_bus_b", foreign_keys="LiaisonBus.port_b_id")
    cable: Mapped[Appareil | None] = relationship(back_populates="liaisons_bus_cable", foreign_keys="LiaisonBus.cable_id")


class AffectationConducteur(Trace, Base):
    """Affectation d'un conducteur de câble à une connexion (« Adern zuordnen » d'EPLAN).

    La connexion est identifiée par les **points de connexion** de ses deux bouts (UUID, sans ordre) :
    l'affectation survit au renommage ou au déplacement d'un appareil, pas à la suppression d'un de ces
    points ni à un changement du câblage qui change les bouts de la connexion (un appareil inséré
    entre eux). Pas de clé étrangère vers les points : une affectation dont la connexion n'existe plus
    reste en base et donne le constat `cable.orpheline`. `texte` garde « de → vers » au moment de
    l'affectation, pour ce constat."""

    __tablename__ = "affectation_conducteur"

    conducteur_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fonction.id", ondelete="CASCADE"), unique=True)
    point_a_id: Mapped[uuid.UUID] = mapped_column()
    point_b_id: Mapped[uuid.UUID] = mapped_column()
    texte: Mapped[str] = mapped_column(String(200))
    automatique: Mapped[bool] = mapped_column(Boolean, default=False)
    """Posée par l'affectation automatique (et non à la main)."""

    conducteur: Mapped[Fonction] = relationship(back_populates="affectation")

    @property
    def points(self) -> frozenset[uuid.UUID]:
        return frozenset((self.point_a_id, self.point_b_id))


# --- révisions --------------------------------------------------------------------------------


class Revision(Trace, Base):
    """Révision d'un projet. Figée, elle garde l'instantané du projet et le diff avec la précédente.

    Les visas s'ajoutent après le figeage (ils signent l'instantané) ; le circuit vient du standard."""

    __tablename__ = "revision"
    __table_args__ = (UniqueConstraint("projet_id", "numero"), UniqueConstraint("projet_id", "indice"))
    __journal_exclus__ = frozenset({"instantane", "diff"})
    __figeage__ = ("statut", {"brouillon"}, {"indice", "base_indice", "evenement", "instantane", "diff", "description", "date_revision", "statut", "numero"})

    projet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projet.id"))
    numero: Mapped[int] = mapped_column(Integer)
    """Rang chronologique, y compris pour les brouillons sans indice publié."""
    indice: Mapped[str | None] = mapped_column(String(20))
    base_indice: Mapped[str | None] = mapped_column(String(20))
    evenement: Mapped[str] = mapped_column(String(20))
    """`brouillon` ou `validation` (règle d'indice du standard)."""
    date_revision: Mapped[date] = mapped_column()
    description: Mapped[str] = mapped_column(Text)
    statut: Mapped[StatutRevision] = mapped_column(_enum(StatutRevision, "statut_revision"), default=StatutRevision.BROUILLON)
    visas: Mapped[dict] = mapped_column(default=dict)
    """{code d'étape : {"par": initiales, "le": date ISO}} selon `standard.revision.visas`."""
    instantane: Mapped[dict | None] = mapped_column()
    diff: Mapped[dict | None] = mapped_column()
    figee_le: Mapped[datetime | None] = mapped_column()
    verifie_par: Mapped[str | None] = mapped_column(String(120))
    """Vérifié par (« Geprüft von » d'EPLAN) : initiales de l'utilisateur, après le figeage, distinct des visas."""
    verifie_le: Mapped[date | None] = mapped_column()
    valide_par: Mapped[str | None] = mapped_column(String(120))
    """Validé par (« Freigegeben von » d'EPLAN) : après la vérification."""
    valide_le: Mapped[date | None] = mapped_column()

    projet: Mapped[Projet] = relationship(back_populates="revisions")
    pages: Mapped[list[RevisionPage]] = relationship(back_populates="revision", cascade="all, delete-orphan",
                                                     order_by="RevisionPage.nom")
    """Révisions de page : une par page modifiée depuis la révision figée précédente (toutes à la première)."""


class RevisionPage(Trace, Base):
    """Révision d'une page (révision de page d'EPLAN), écrite au figeage d'une révision du projet pour chaque
    page modifiée depuis la révision figée précédente : la page reçoit **son** indice suivant, indépendant de
    celui du projet (une page inchangée garde le sien). Elle porte aussi sa vérification et sa validation
    (« vérifié par / le », « validé par / le »), comme les propriétés de page d'EPLAN.

    `page_id` désigne la page ; une page supprimée (page de rapport régénérée) laisse l'entrée, retrouvée par
    `nom`, le nom complet de la page au figeage (`=A1+S01/2`)."""

    __tablename__ = "revision_page"
    __table_args__ = (UniqueConstraint("revision_id", "page_id"),)
    __figeage__ = (None, set(), {"revision_id", "nom", "indice", "base_indice", "champs"})

    revision_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("revision.id", ondelete="CASCADE"))
    page_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("page.id", ondelete="SET NULL"))
    nom: Mapped[str] = mapped_column(String(300))
    indice: Mapped[str | None] = mapped_column(String(20))
    """Indice de la page à cette révision ; vide pour un brouillon sans indice publié (règle du standard)."""
    base_indice: Mapped[str | None] = mapped_column(String(20))
    """Sans indice publié : l'indice précédent de la page."""
    champs: Mapped[list] = mapped_column(default=list)
    """Ce qui a changé sur la page (`objets`, `placements`…) ; `page` pour une page nouvelle ; vide quand seule
    une représentation d'un appareil modifié ailleurs a changé."""
    verifie_par: Mapped[str | None] = mapped_column(String(120))
    verifie_le: Mapped[date | None] = mapped_column()
    valide_par: Mapped[str | None] = mapped_column(String(120))
    valide_le: Mapped[date | None] = mapped_column()
    description: Mapped[str | None] = mapped_column(Text)
    """Description de la modification de cette page (« Beschreibung der Seitenänderung » d'EPLAN) ; vide : celle de
    la révision du projet. Saisie au figeage ou après (données de révision modifiables, comme EPLAN)."""
    motif: Mapped[str | None] = mapped_column(Text)
    """Motif de la modification de cette page (« Änderungsgrund » d'EPLAN)."""

    revision: Mapped[Revision] = relationship(back_populates="pages")
    page_revisee: Mapped[object | None] = relationship("Page")
    """La page (ordre d'écriture : la page avant sa révision). Pas nommée `page` : la vérification en ligne ne
    revérifie pas la page quand on la vérifie ou la valide ; sa suppression laisse l'entrée (`page_id` vidé)."""

    @property
    def affichage(self) -> str:
        return self.indice or (f"({self.base_indice})" if self.base_indice else "(-)")

    @property
    def description_affichee(self) -> str:
        """Description de la modification de la page, à défaut celle de la révision du projet."""
        return self.description or self.revision.description
