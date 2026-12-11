"""Pages et représentation graphique (modèle v0.2, calqué sur EPLAN).

Ce qui est **saisi** : symboles placés, boîtes noires et leurs points de connexion d'appareil, symboles de liaison (angle, dérivation en T,
avec l'ordre de câblage choisi au nœud), lignes de liaison dessinées à la main, renvois de page (interruptions), points de définition de potentiel et de liaison,
définitions de câble (traits en travers des liaisons), objets graphiques ; sur une page d'implantation,
objets d'implantation (armoire, plaque de montage, rail, goulotte) et appareils placés. Les **liaisons** ne sont pas stockées : elles naissent de deux points
de connexion alignés et face à face (autoconnecting), comme dans EPLAN, ou d'une ligne de liaison dessinée
entre deux points de connexion (`LigneLiaison`). Potentiels,
connexions, renvois et « page x/N » se calculent (`tableau.schemas`).

Unités : millimètres, origine en haut à gauche de la page, y vers le bas. Une page d'implantation
a une **échelle** (1:5 → `echelle = 5`) : ses objets d'implantation et ses appareils placés sont en
millimètres réels, depuis le coin haut gauche de la zone de dessin (`tableau.db.depot_implantation`).
"""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    false,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from tableau.db.base import Base, Trace
from tableau.db.bibliotheque import Article, Symbole
from tableau.db.projets import Appareil, Fonction, PointConnexion, Projet, RepereStructure, _Structure

TYPES_PAGE = ("multipolaire", "unifilaire", "vue_ensemble", "graphique", "implantation", "topologie", "garde", "rapport")

TYPES_PAGE_SCHEMA = ("multipolaire", "unifilaire", "vue_ensemble", "graphique", "implantation", "topologie")
"""Types de page qui portent un schéma (symboles, liaisons, objets d'implantation, réseau de topologie) : une page
de garde porte son formulaire, une page de rapport son contenu généré."""

TYPES_REPRESENTATION = ("principale", "paire", "vue_ensemble")

AFFICHAGES_RENVOIS = ("automatique", "jamais", "toujours")
"""Affichage des renvois croisés d'une représentation (« Querverweisanzeige », propriété 20021 d'EPLAN) :
`automatique` (défaut : affichés quand le repère affiché n'est pas vide, ce qui est toujours le cas ici),
`jamais` (masqués), `toujours`."""
"""Type de représentation d'une fonction (Darstellungsart d'EPLAN) :

- `principale` : la représentation câblée (multipolaire ou unifilaire), qui porte connexions et potentiels ;
- `paire` : **renvoi de paire** (Paarverweis) — la fonction dessinée une seconde fois sur une page
  multipolaire ; elle renvoie à sa représentation câblée, qui lui renvoie en retour, sans renvoi vers la
  fonction principale de l'appareil ; ni connexion, ni nomenclature, ni image des contacts ;
- `vue_ensemble` : **vue d'ensemble** (Übersichtsdarstellung) sur une page de type `vue_ensemble`, avec
  renvois croisés vers la représentation multipolaire ; ses liaisons ne sont pas évaluées.

Sur une page `vue_ensemble`, le type est toujours `vue_ensemble` ; ailleurs, `principale` ou `paire`."""


class Page(_Structure, Trace, Base):
    """Page du projet, identifiée par sa structure (`=A1+S01&EFS`) et son numéro."""

    __tablename__ = "page"
    __journal_exclus__ = frozenset({"contenu"})

    projet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projet.id"))
    document_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("repere_structure.id"))
    """`&` type de document."""
    numero: Mapped[str] = mapped_column(String(20))
    """Saisi, trous autorisés : 1, 11, 21, 22…"""
    nom: Mapped[dict] = mapped_column(default=dict)
    type: Mapped[str] = mapped_column(String(20), default="multipolaire")
    cartouche: Mapped[str] = mapped_column(String(60))
    """Code du gabarit de cartouche du standard."""
    proprietes: Mapped[dict] = mapped_column(default=dict)
    ordre: Mapped[int] = mapped_column(Integer, default=0)
    rapport_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("rapport.id", ondelete="CASCADE"))
    """Page générée par un rapport (type `rapport`) : jamais éditée, régénérée par « actualiser »."""
    formulaire: Mapped[str | None] = mapped_column(String(60))
    """Page de garde (type `garde`) : code du formulaire du standard qui la met en page (EPLAN : le
    formulaire de la page de garde). Son contenu n'est pas figé : il se relit du projet à chaque rendu."""
    contenu: Mapped[dict | None] = mapped_column()
    """Page de rapport : en-tête et lignes calculées à la génération (figées jusqu'à la prochaine)."""
    echelle: Mapped[float | None] = mapped_column(Float)
    """Page d'implantation : dénominateur de l'échelle (5 pour 1:5) ; vide : 1:1. Page de topologie : échelle du plan
    (100 pour 1:100), dont se tire la longueur automatique des chemins de routage ; vide : 1:1."""
    cotes: Mapped[bool | None] = mapped_column(Boolean, default=False)
    """Page d'implantation : cotes des plaques, rails et goulottes dessinées."""
    vue: Mapped[str | None] = mapped_column(String(10))
    """Page d'implantation : vue dessinée (`VUES_IMPLANTATION`) ; vide : face (plaque de montage)."""
    verifie_par: Mapped[str | None] = mapped_column(String(120))
    """Propriétés de page « Geprüft von / am » d'EPLAN : saisies à tout moment, sans révision figée
    (`tableau.db.revisions_pages.regler_verification_page`), recopiées dans la révision de page au figeage."""
    verifie_le: Mapped[date | None] = mapped_column()
    valide_par: Mapped[str | None] = mapped_column(String(120))
    """« Freigegeben von / am » de la page."""
    valide_le: Mapped[date | None] = mapped_column()

    projet: Mapped[Projet] = relationship()
    rapport: Mapped[Rapport | None] = relationship(back_populates="pages")
    groupe: Mapped[RepereStructure | None] = relationship(foreign_keys="Page.groupe_id")
    installation: Mapped[RepereStructure | None] = relationship(foreign_keys="Page.installation_id")
    implantation: Mapped[RepereStructure | None] = relationship(foreign_keys="Page.implantation_id")
    lieu: Mapped[RepereStructure | None] = relationship(foreign_keys="Page.lieu_id")
    libre: Mapped[RepereStructure | None] = relationship(foreign_keys="Page.libre_id")
    document: Mapped[RepereStructure | None] = relationship(foreign_keys="Page.document_id")
    placements: Mapped[list[PlacementSymbole]] = relationship(back_populates="page", cascade="all, delete-orphan")
    liaisons: Mapped[list[SymboleLiaison]] = relationship(back_populates="page", cascade="all, delete-orphan")
    lignes_liaison: Mapped[list[LigneLiaison]] = relationship(back_populates="page", cascade="all, delete-orphan")
    """Lignes de liaison dessinées à la main entre deux points de connexion (en plus de l'autoconnecting)."""
    interruptions: Mapped[list[Interruption]] = relationship(back_populates="page", cascade="all, delete-orphan")
    definitions: Mapped[list[DefinitionPotentiel]] = relationship(back_populates="page", cascade="all, delete-orphan")
    coupures: Mapped[list[PointCoupure]] = relationship(back_populates="page", cascade="all, delete-orphan")
    """Points de coupure (« Verbindung unterbrechen » d'EPLAN) : ils empêchent l'autoconnecting de relier deux points."""
    definitions_liaison: Mapped[list[DefinitionLiaison]] = relationship(back_populates="page", cascade="all, delete-orphan")
    objets: Mapped[list[ObjetGraphique]] = relationship(back_populates="page", cascade="all, delete-orphan")
    commentaires: Mapped[list[Commentaire]] = relationship(back_populates="page", cascade="all, delete-orphan",
                                                         order_by="Commentaire.cree_le")
    """Commentaires de relecture posés sur la page (`tableau.db.commentaires`)."""
    boites_noires: Mapped[list[BoiteNoire]] = relationship(back_populates="page", cascade="all, delete-orphan")
    definitions_cable: Mapped[list[DefinitionCable]] = relationship(back_populates="page", cascade="all, delete-orphan")
    blindages: Mapped[list[Blindage]] = relationship(back_populates="page", cascade="all, delete-orphan")
    """Symboles de blindage (Schirm d'EPLAN) dessinés en travers des liaisons d'un câble."""
    objets_implantation: Mapped[list[ObjetImplantation]] = relationship(back_populates="page", cascade="all, delete-orphan")
    placements_implantation: Mapped[list[PlacementImplantation]] = relationship(back_populates="page", cascade="all, delete-orphan")
    accessoires_implantation: Mapped[list[AccessoireImplantation]] = relationship(back_populates="page", cascade="all, delete-orphan")
    """Accessoires de rail posés sur la page (butées, plaques d'extrémité, séparateurs)."""
    insertions: Mapped[list[InsertionMacro]] = relationship(back_populates="page", cascade="all, delete-orphan")
    """Macros insérées rattachées à la page (lien vers la macro du profil)."""
    bords_macro: Mapped[list[BordMacro]] = relationship(back_populates="page", cascade="all, delete-orphan")
    """Bords de macro (Makrokasten d'EPLAN) : zones d'où se créent les macros, avec leur point d'insertion."""
    objets_topologie: Mapped[list[ObjetTopologie]] = relationship(back_populates="page", cascade="all, delete-orphan")
    """Réseau de topologie (module Topology d'EPLAN) : points de routage, chemins de routage et cibles."""


class ModeleRapport(Trace, Base):
    """Modèle de rapport du projet (« Auswertungsvorlage » d'EPLAN, E-14-025, migration 0089) : un jeu de réglages
    nommé — formulaire, filtre des données, structure et premier numéro des pages, découpage par repère — rangé dans
    le projet. « Générer depuis les modèles » crée le rapport de chaque modèle, ou remet le sien à ses réglages, puis
    génère ses pages. Les modèles suivent le projet dans son fichier d'échange (donc dans un projet de base) et
    s'exportent seuls dans un fichier (`depot_rapports.exporter_modeles`). Le tri est celui du formulaire."""

    __tablename__ = "modele_rapport"
    __table_args__ = (UniqueConstraint("projet_id", "nom", name="uq_modele_rapport_nom"),
                      Index("ix_modele_rapport_projet_id", "projet_id"))

    projet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projet.id", ondelete="CASCADE"))
    nom: Mapped[str] = mapped_column(String(60))
    """Nom du modèle, unique dans le projet (EPLAN les numérote `0001`, `0002`… : le défaut ici aussi)."""
    formulaire: Mapped[str] = mapped_column(String(60))
    filtre: Mapped[str | None] = mapped_column(String(200))
    structure: Mapped[str | None] = mapped_column(String(200))
    numero: Mapped[str] = mapped_column(String(20))
    decoupage: Mapped[str | None] = mapped_column(String(20))
    ordre: Mapped[int] = mapped_column(Integer, default=0)

    projet: Mapped[Projet] = relationship()


class Rapport(Trace, Base):
    """Rapport du projet (bloc de rapport d'EPLAN) : un formulaire du standard, un filtre de structure sur les
    données, la structure et le premier numéro des pages générées. Les pages se régénèrent à la demande
    (« actualiser »), comme dans EPLAN : entre deux générations, elles restent telles quelles."""

    __tablename__ = "rapport"

    projet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projet.id"))
    formulaire: Mapped[str] = mapped_column(String(60))
    filtre: Mapped[str | None] = mapped_column(String(200))
    """Filtre de structure des données (`+S01`)."""
    structure: Mapped[str | None] = mapped_column(String(200))
    """Structure des pages générées (`=A1&ELI`)."""
    numero: Mapped[str] = mapped_column(String(20))
    """Numéro de la première page générée ; les suivantes en découlent (1, 2… ou 10, 11…)."""
    decoupage: Mapped[str | None] = mapped_column(String(20))
    """Un bloc de pages par repère de structure (E-14-010, migration 0088) : vide (aucun : toutes les pages sous
    `structure`), `installation`, `lieu` ou `installation_lieu`. Chaque bloc ne garde que les données de son repère
    principal (`+S01`, avec `+S01.R1`) et range ses pages sous `structure` complétée de ce repère, numérotées depuis
    `numero`."""
    modele_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("modele_rapport.id", ondelete="SET NULL"))
    """Modèle dont le rapport est tiré (`ModeleRapport`) : « générer depuis les modèles » le remet à ses réglages."""
    ordre: Mapped[int] = mapped_column(Integer, default=0)
    genere_le: Mapped[datetime | None] = mapped_column()
    fige: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    """Rapport figé (« Auswertung einfrieren » d'EPLAN, migration 0071) : ses pages gardent leur contenu, ne suivent
    plus le projet ; « actualiser » le passe, le générer est refusé tant qu'il n'est pas dégelé."""

    projet: Mapped[Projet] = relationship()
    modele: Mapped[ModeleRapport | None] = relationship()
    pages: Mapped[list[Page]] = relationship(back_populates="rapport", cascade="all, delete-orphan", passive_deletes=True)


class PlacementSymbole(Trace, Base):
    """Représentation d'une fonction sur une page. Une fonction peut en avoir 0, 1 ou N : une seule
    représentation câblée (`type_representation` `principale`) par bibliothèque, plus des renvois de paire
    et des vues d'ensemble (`TYPES_REPRESENTATION`). `principal` marque celle qui porte l'article et l'image
    des contacts : la première représentation `principale`.

    Le symbole dit si la représentation est **multipolaire** ou **unifilaire** (`Symbole.representation`,
    comme les deux bibliothèques de symboles d'EPLAN) : une représentation unifilaire tient en un trait
    et porte, sur une barre oblique, le nombre de conducteurs (`conducteurs` ; à défaut le nombre de
    fonctions de même définition de l'appareil, c'est-à-dire ses pôles)."""

    __tablename__ = "placement_symbole"
    __table_args__ = (
        CheckConstraint("rotation IN (0, 90, 180, 270)", name="ck_placement_rotation"),
        CheckConstraint("conducteurs IS NULL OR conducteurs > 0", name="ck_placement_conducteurs"),
    )

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id"))
    fonction_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fonction.id", ondelete="CASCADE"))
    symbole_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("symbole.id"))
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)
    rotation: Mapped[int] = mapped_column(Integer, default=0)
    miroir: Mapped[bool] = mapped_column(Boolean, default=False)
    principal: Mapped[bool] = mapped_column(Boolean, default=True)
    conducteurs: Mapped[int | None] = mapped_column(Integer)
    """Représentation unifilaire : nombre de conducteurs écrit sur la barre oblique (vide : calculé)."""
    type_representation: Mapped[str] = mapped_column(String(20), default="principale", server_default="principale")
    """`principale`, `paire` (renvoi de paire) ou `vue_ensemble` (`TYPES_REPRESENTATION`)."""
    affichage_renvois: Mapped[str | None] = mapped_column(String(12))
    """Affichage des renvois croisés écrits à côté de la représentation (`AFFICHAGES_RENVOIS`) ; vide : automatique."""
    textes: Mapped[dict] = mapped_column(default=dict)

    page: Mapped[Page] = relationship(back_populates="placements")
    fonction: Mapped[Fonction] = relationship(back_populates="placements")
    symbole: Mapped[Symbole] = relationship()


COTES = ("haut", "droite", "bas", "gauche")
"""Bords d'une boîte noire ; la liaison d'un point de connexion d'appareil part vers l'extérieur du bord."""


class BoiteNoire(Trace, Base):
    """Boîte noire (Black Box d'EPLAN) : un rectangle qui représente une fonction d'un appareil sans
    symbole de bibliothèque. Ses **points de connexion d'appareil** (`PointAppareil`) se relient par
    autoconnecting comme les ports d'un symbole. Comme un symbole placé, elle participe aux renvois
    et à l'image des contacts ; la première représentation d'une fonction est la principale."""

    __tablename__ = "boite_noire"
    __table_args__ = (CheckConstraint("largeur > 0 AND hauteur > 0", name="ck_boite_noire_taille"),)

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id"))
    fonction_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fonction.id", ondelete="CASCADE"))
    x: Mapped[float] = mapped_column(Float)
    """Coin haut gauche."""
    y: Mapped[float] = mapped_column(Float)
    largeur: Mapped[float] = mapped_column(Float)
    hauteur: Mapped[float] = mapped_column(Float)
    principal: Mapped[bool] = mapped_column(Boolean, default=True)
    type_representation: Mapped[str] = mapped_column(String(20), default="principale", server_default="principale")
    """`principale`, `paire` ou `vue_ensemble` (`TYPES_REPRESENTATION`). Sur une page `vue_ensemble`, la boîte
    est la **vue d'ensemble de l'appareil** : ses points de connexion d'appareil représentent les points de
    toutes ses fonctions (bobine et contacts, broches d'une fiche), comme la vue d'ensemble d'EPLAN."""
    affichage_renvois: Mapped[str | None] = mapped_column(String(12))
    """Affichage des renvois croisés écrits à côté de la boîte (`AFFICHAGES_RENVOIS`) ; vide : automatique."""

    page: Mapped[Page] = relationship(back_populates="boites_noires")
    fonction: Mapped[Fonction] = relationship(back_populates="boites_noires")
    points: Mapped[list[PointAppareil]] = relationship(
        back_populates="boite", cascade="all, delete-orphan", order_by="PointAppareil.ordre"
    )
    objets: Mapped[list[ObjetGraphique]] = relationship(back_populates="boite", cascade="all, delete-orphan")
    """Textes et graphiques libres de la boîte noire (comme EPLAN) : ils la suivent quand elle bouge et
    disparaissent avec elle ; une macro de boîte noire les emporte."""


class PointAppareil(Trace, Base):
    """Point de connexion d'appareil (Geräteanschlusspunkt d'EPLAN) posé sur un bord d'une boîte noire.

    Il représente un point de connexion de la fonction : sa désignation est le marquage de ce point.
    `position` se mesure le long du bord depuis le coin haut gauche (en x pour `haut` et `bas`, en y
    pour `gauche` et `droite`) : le point suit son bord quand la boîte change de taille."""

    __tablename__ = "point_appareil"
    __table_args__ = (CheckConstraint("cote IN ('haut', 'droite', 'bas', 'gauche')", name="ck_point_appareil_cote"),)

    boite_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("boite_noire.id", ondelete="CASCADE"))
    point_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("point_connexion.id", ondelete="CASCADE"))
    cote: Mapped[str] = mapped_column(String(10))
    position: Mapped[float] = mapped_column(Float)
    ordre: Mapped[int] = mapped_column(Integer, default=0)

    boite: Mapped[BoiteNoire] = relationship(back_populates="points")
    point: Mapped[PointConnexion] = relationship(back_populates="points_appareil")

    @property
    def page(self) -> Page:
        return self.boite.page

    @property
    def designation(self) -> str:
        return self.point.marquage

    @property
    def x(self) -> float:
        b = self.boite
        return round(b.x + {"haut": self.position, "bas": self.position, "gauche": 0, "droite": b.largeur}[self.cote], 4)

    @property
    def y(self) -> float:
        b = self.boite
        return round(b.y + {"haut": 0, "bas": b.hauteur, "gauche": self.position, "droite": self.position}[self.cote], 4)


TYPES_LIAISON = {
    # directions des points du symbole sans rotation
    "angle": ("droite", "bas"),
    "t": ("gauche", "droite", "bas"),
    "double": ("gauche", "droite", "bas", "haut"),
}
"""Symboles de liaison d'EPLAN : angle, dérivation en T et double dérivation (Doppelabzweig, quatre bras)."""


class SymboleLiaison(Trace, Base):
    """Symbole de liaison : angle (2 points), dérivation en T (3 points) ou double dérivation (Doppelabzweig
    d'EPLAN, 4 points), tourné par pas de 90°. Une double dérivation a trois cibles quand l'ordre est choisi.

    Ses points sont reliés entre eux (un même conducteur). Sans `cibles`, l'ordre de câblage suit l'ordre
    de lecture du schéma ; avec `cibles`, il est fixé au nœud, comme les variantes « avec indication des
    cibles » du T d'EPLAN : la liaison vient du bras restant (l'origine, le point sans numéro d'EPLAN), va
    à la 1re cible, puis de la 1re cible à la 2e (chaîne origine → 1re cible → 2e cible). Sur un angle, la
    seule cible donne le sens de la liaison (de l'origine vers la cible)."""

    __tablename__ = "symbole_liaison"
    __table_args__ = (CheckConstraint("rotation IN (0, 90, 180, 270)", name="ck_liaison_rotation"),
                      CheckConstraint("representation IN ('point', 't')", name="ck_liaison_representation"))

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id"))
    type: Mapped[str] = mapped_column(String(10))
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)
    rotation: Mapped[int] = mapped_column(Integer, default=0)
    cibles: Mapped[str | None] = mapped_column(String(30))
    """Ordre de câblage au nœud : bras des cibles dans l'ordre (`droite,bas` ; 2 pour un T, 3 pour une double
    dérivation, 1 pour un angle),
    dans les directions du symbole **sans rotation** (elles tournent avec lui) ; vide : ordre de lecture."""
    representation: Mapped[str | None] = mapped_column(String(5))
    """Représentation propre au nœud, comme la propriété « Als Punkt darstellen » du symbole de liaison d'EPLAN : `point`
    (point de connexion) ou `t` (dérivation dessinée en T) ; vide : le réglage du projet (`liaisons.noeuds` du
    standard). Une double dérivation garde toujours son point."""

    page: Mapped[Page] = relationship(back_populates="liaisons")


class LigneLiaison(Trace, Base):
    """Ligne de liaison dessinée à la main (comme « Verbindung zeichnen » d'EPLAN, en plus de l'autoconnecting) :
    un trait de (x1, y1) à (x2, y2) entre deux points de connexion qui ne sont pas forcément alignés, droit ou
    **coudé** : `points` porte les sommets intermédiaires (polyligne, comme une liaison dessinée en plusieurs
    segments dans EPLAN). Chaque bout
    posé sur un point de connexion (port de symbole, point de connexion d'appareil, symbole de liaison,
    interruption, point de blindage) y crée la liaison ; un bout posé sur aucun point est signalé
    (`schema.ligne_liaison`) et la ligne ne relie rien. Un bout posé sur un point **suit** ce point quand son
    symbole bouge ou tourne (le coude voisin garde l'équerre)."""

    __tablename__ = "ligne_liaison"
    __table_args__ = (CheckConstraint("x1 <> x2 OR y1 <> y2", name="ck_ligne_liaison_longueur"),)

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id"))
    x1: Mapped[float] = mapped_column(Float)
    y1: Mapped[float] = mapped_column(Float)
    x2: Mapped[float] = mapped_column(Float)
    y2: Mapped[float] = mapped_column(Float)
    points: Mapped[list | None] = mapped_column()
    """Coudes de la ligne, du premier bout vers le second (`[[x, y], …]`) ; vide : ligne droite."""

    page: Mapped[Page] = relationship(back_populates="lignes_liaison")

    @property
    def sommets(self) -> list[tuple[float, float]]:
        """Tous les sommets de la ligne : premier bout, coudes, second bout."""
        return [(self.x1, self.y1), *((float(x), float(y)) for x, y in (self.points or [])), (self.x2, self.y2)]

    @property
    def x(self) -> float:
        """Point d'ancrage (premier bout), pour le déplacement et les zones de macro."""
        return self.x1

    @property
    def y(self) -> float:
        return self.y1


class Interruption(Trace, Base):
    """Renvoi de page : les interruptions de même clé sont reliées (même potentiel)."""

    __tablename__ = "interruption"

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id"))
    cle: Mapped[str] = mapped_column(String(120))
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)
    direction: Mapped[str] = mapped_column(String(10), default="gauche")
    """Côté d'où part la liaison."""
    source_etoile: Mapped[bool] = mapped_column(Boolean, default=False)
    """Source d'étoile (« Sternquelle » d'EPLAN) : les autres interruptions de même clé renvoient à elle seule, elle
    les liste toutes. Sans source parmi elles, les interruptions forment une chaîne (1↔2, 3↔4…, dans l'ordre des pages)."""
    tous_renvois: Mapped[bool] = mapped_column(Boolean, default=False)
    """« Alle Querverweise anzeigen » d'EPLAN : l'interruption liste toutes les autres de même clé, pas seulement son
    partenaire de chaîne (ou la source d'étoile)."""

    page: Mapped[Page] = relationship(back_populates="interruptions")


class DefinitionPotentiel(Trace, Base):
    """Point de définition de potentiel, posé sur une liaison : nom, rôle, tension, couleur, section."""

    __tablename__ = "definition_potentiel"

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id"))
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)
    nom: Mapped[str | None] = mapped_column(String(120))
    nature: Mapped[str | None] = mapped_column(String(2))
    """AC ou DC."""
    role: Mapped[str | None] = mapped_column(String(40))
    tension: Mapped[str | None] = mapped_column(String(40))
    couleur: Mapped[str | None] = mapped_column(String(10))
    section: Mapped[float | None] = mapped_column(Float)

    page: Mapped[Page] = relationship(back_populates="definitions")


class PointCoupure(Trace, Base):
    """Point de coupure (« Verbindung unterbrechen » d'EPLAN, « break point » de sa référence anglaise) : posé sur une liaison de
    l'autoconnecting, il la supprime et empêche l'autoconnecting de relier à nouveau ces deux points. Il n'a pas de point
    de connexion et ne s'imprime pas (l'éditeur le montre en pointillé, comme les objets non imprimés)."""

    __tablename__ = "point_coupure"

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id"))
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)

    page: Mapped[Page] = relationship(back_populates="coupures")


class DefinitionLiaison(Trace, Base):
    """Point de définition de liaison, posé sur une liaison : numéro, couleur, section, type de conducteur."""

    __tablename__ = "definition_liaison"

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id"))
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)
    numero: Mapped[str | None] = mapped_column(String(60))
    couleur: Mapped[str | None] = mapped_column(String(10))
    section: Mapped[float | None] = mapped_column(Float)
    type_conducteur: Mapped[str | None] = mapped_column(String(60))
    section_alternative: Mapped[str | None] = mapped_column(String(40))
    """Section ou diamètre alternatif de la connexion (« Alternativer Querschnitt / Durchmesser » d'EPLAN), texte
    normalisé avec son unité (`14 AWG`, `250 kcmil`) ; saisi à la main, hors gestion des articles."""
    paire: Mapped[str | None] = mapped_column(String(20))
    """Indice de paire de la connexion (Paarindex d'EPLAN, au point de définition de liaison) : les connexions de même
    indice (partie avant le point) d'un câble prennent les conducteurs d'une même paire."""
    automatique: Mapped[bool] = mapped_column(Boolean, default=False)
    """Posé par la numérotation des liaisons (et non à la main)."""
    externe: Mapped[bool] = mapped_column(Boolean, default=False)
    """Type de représentation « externe » de la connexion (Darstellungsart d'EPLAN, posé sur le point de définition de
    liaison) : la connexion sort de la liste de liaisons, du navigateur des connexions et des contrôles de câble ; elle
    reste dans le bornier et le plan de bornes."""
    inverse: Mapped[bool] = mapped_column(Boolean, default=False)
    """Source et cible échangées (« Quelle und Ziel vertauschen » d'EPLAN, CONNECTION_SWAP_SRC_DEST) : la connexion
    qui passe par ce point va de son second bout au premier, après les autres règles de sens (`echanger_source_cible`)."""
    garder_fil: Mapped[bool] = mapped_column(Boolean, default=False)
    """Garder un fil (E-08-048) : la connexion qui passe par ce point, entre deux bornes d'un même bornier, reste une
    liaison à câbler au lieu de devenir d'office un pont ou une liaison directe (`garder_fil`)."""

    page: Mapped[Page] = relationship(back_populates="definitions_liaison")


class DefinitionCable(Trace, Base):
    """Définition de câble sur une page (Kabeldefinition d'EPLAN) : un trait, souvent oblique, tracé en
    travers des liaisons. Il représente la fonction `definition_cable` d'un câble (`-W1`) ; les liaisons
    qu'il coupe appartiennent au câble et reçoivent ses conducteurs. Un câble peut avoir un trait par
    page (une connexion coupée deux fois, de part et d'autre d'un renvoi, reste une seule connexion)."""

    __tablename__ = "definition_cable"
    __table_args__ = (CheckConstraint("x1 <> x2 OR y1 <> y2", name="ck_definition_cable_longueur"),)

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id"))
    fonction_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fonction.id", ondelete="CASCADE"))
    x1: Mapped[float] = mapped_column(Float)
    y1: Mapped[float] = mapped_column(Float)
    x2: Mapped[float] = mapped_column(Float)
    y2: Mapped[float] = mapped_column(Float)

    page: Mapped[Page] = relationship(back_populates="definitions_cable")
    fonction: Mapped[Fonction] = relationship(back_populates="definitions_cable")

    @property
    def x(self) -> float:
        """Point d'ancrage (début du trait), pour le déplacement et les zones de macro."""
        return self.x1

    @property
    def y(self) -> float:
        return self.y1


DIRECTIONS = ("haut", "bas", "gauche", "droite")


class Blindage(Trace, Base):
    """Symbole de blindage sur une page (Schirm d'EPLAN) : un trait en travers des liaisons d'un câble, dessiné
    comme un ovale allongé autour des conducteurs. Il représente la fonction `blindage` du câble (`-W3:SH`) ;
    les liaisons qu'il coupe appartiennent au câble, comme sous un trait de définition de câble.

    Le **point de blindage** (Schirmanschluss) est un point de connexion au bout `raccord` du trait (`debut` :
    (x1, y1), `fin` : (x2, y2)), tourné vers `direction` : la liaison qui en part, vers une borne ou un point
    au potentiel PE, est la connexion du blindage (son conducteur est le blindage, sans affectation à la main).
    Sans raccord, le blindage n'est pas relié (blindage « en l'air »)."""

    __tablename__ = "blindage"
    __table_args__ = (CheckConstraint("x1 <> x2 OR y1 <> y2", name="ck_blindage_longueur"),)

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id"))
    fonction_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fonction.id", ondelete="CASCADE"))
    x1: Mapped[float] = mapped_column(Float)
    y1: Mapped[float] = mapped_column(Float)
    x2: Mapped[float] = mapped_column(Float)
    y2: Mapped[float] = mapped_column(Float)
    raccord: Mapped[str | None] = mapped_column(String(10), default="fin")
    """Bout qui porte le point de blindage : `debut`, `fin`, ou vide (pas de point de blindage)."""
    direction: Mapped[str] = mapped_column(String(10), default="bas")
    """Côté d'où part la liaison du point de blindage : `haut`, `bas`, `gauche`, `droite`."""

    page: Mapped[Page] = relationship(back_populates="blindages")
    fonction: Mapped[Fonction] = relationship(back_populates="blindages")

    @property
    def x(self) -> float:
        return self.x1

    @property
    def y(self) -> float:
        return self.y1

    @property
    def point(self) -> tuple[float, float] | None:
        """Position du point de blindage, ou None."""
        if self.raccord == "debut":
            return self.x1, self.y1
        if self.raccord == "fin":
            return self.x2, self.y2
        return None


TYPES_OBJET_GRAPHIQUE = ("texte", "note", "cadre", "ligne", "rectangle", "cercle", "ellipse", "polyligne", "structure", "special",
                         "rapport")
"""Dessin libre, comme le graphique d'EPLAN : il se pose sur **toute** page (une page de type `graphique`
n'est qu'une page qui n'a que du dessin). `texte` et `note` portent un texte ; `cadre` est le rectangle en
trait mixte d'un emplacement ; `structure` est le **cadre de structure** (« Strukturkasten » d'EPLAN) : un
rectangle en trait mixte qui porte une structure (`contenu` : `=A2+S02`), donnée aux appareils créés dedans à la
place de celle de la page, aspect par aspect (`depot_pose.structure_page`) ; `special` est le **texte spécial**
(« Sondertext » d'EPLAN) : `contenu` est la source d'une propriété du projet, de la page, de la structure ou de la
révision (`page.page_x_sur_n`, `projet.titre`… : les sources des champs du cartouche), écrite à jour au rendu, hors
cartouche ; `rapport` est le **rapport intégré** (« eingebettete Auswertung » d'EPLAN, sortie « placement manuel ») :
un cadre posé dans la page qui montre le tableau d'un formulaire du standard (`contenu` : son code ; `filtre` : filtre
de structure des données), calculé à la pose puis par « actualiser les rapports » (`donnees`) ; les autres sont des
formes."""

STYLES_TRAIT = ("continu", "tirets", "mixte", "pointille")
"""Styles de trait d'un objet graphique (EPLAN : type de ligne)."""

FLECHES = ("debut", "fin", "deux")
"""Flèches d'une ligne ou d'une polyligne ouverte (« Pfeil » au début, à la fin de la ligne d'EPLAN) : au premier point,
au dernier, aux deux."""

TIRETS = {"continu": None, "tirets": "4 2", "mixte": "6 1.5 1 1.5", "pointille": "0.8 1.2"}

EPAISSEUR_TRAIT = 0.35
"""Épaisseur par défaut d'un trait de dessin libre (mm), celle des symboles."""


class ObjetGraphique(Trace, Base):
    """Dessin libre d'une page : texte, note, cadre (trait mixte), ligne, rectangle, cercle, ellipse,
    polyligne (`TYPES_OBJET_GRAPHIQUE`), avec épaisseur et style de trait.

    `x`, `y` : point d'ancrage (coin haut gauche d'une forme à boîte, premier point d'une ligne ou d'une
    polyligne) ; `largeur` et `hauteur` : boîte d'un cadre, d'un rectangle, d'un cercle (`largeur` =
    diamètre) ou d'une ellipse ; `x2`, `y2` : second point d'une ligne ; `points` : sommets suivants d'une
    polyligne (`[[x, y], …]`). Toutes les coordonnées sont absolues sur la page, en mm : un déplacement
    les translate ensemble."""

    __tablename__ = "objet_graphique"
    __journal_exclus__ = frozenset({"donnees"})
    __table_args__ = (CheckConstraint("epaisseur IS NULL OR epaisseur > 0", name="ck_objet_graphique_epaisseur"),
                      CheckConstraint("taille_texte IS NULL OR taille_texte > 0", name="ck_objet_graphique_taille_texte"),
                      CheckConstraint("alignement IS NULL OR alignement IN ('centre', 'droite')",
                                      name="ck_objet_graphique_alignement"))

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id"))
    type: Mapped[str] = mapped_column(String(20))
    """`texte`, `note`, `cadre`, `ligne`, `rectangle`, `cercle`, `ellipse`, `polyligne`."""
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)
    largeur: Mapped[float | None] = mapped_column(Float)
    hauteur: Mapped[float | None] = mapped_column(Float)
    contenu: Mapped[str | None] = mapped_column(Text)
    """Texte saisi (texte, note, nom d'un cadre), dans la langue du projet."""
    textes: Mapped[dict | None] = mapped_column()
    """Texte multilingue (`{"fr": …, "de": …}`), rempli par la traduction du projet ou saisi langue par langue,
    comme les textes multilingues d'EPLAN ; le rendu montre la langue du projet, à défaut `contenu`."""
    x2: Mapped[float | None] = mapped_column(Float)
    """Ligne : second point."""
    y2: Mapped[float | None] = mapped_column(Float)
    points: Mapped[list | None] = mapped_column()
    """Polyligne : sommets après le premier, `[[x, y], …]` en mm sur la page."""
    ilots: Mapped[list | None] = mapped_column()
    """Polyligne fermée : **îlots** (contours intérieurs, `[[[x, y], …], …]` en mm sur la page, trois sommets au moins
    chacun) ; la surface remplie l'est en pair-impair (`evenodd`) : un îlot est un trou, un îlot dans un îlot est
    rempli, comme une hachure pleine à îlots d'AutoCAD (HATCH à frontières intérieures)."""
    epaisseur: Mapped[float | None] = mapped_column(Float)
    """Épaisseur du trait (mm) ; vide : 0,35 mm."""
    style: Mapped[str | None] = mapped_column(String(20))
    """`continu` (défaut), `tirets`, `mixte`, `pointille`."""
    ferme: Mapped[bool] = mapped_column(Boolean, default=False)
    """Polyligne refermée sur son premier point (polygone)."""
    taille_texte: Mapped[float | None] = mapped_column(Float)
    """Texte ou note : hauteur du texte (mm, « Schrifthöhe » d'EPLAN) ; vide : la taille par défaut (3,5 mm pour un
    texte, 2,2 mm pour une note)."""
    angle: Mapped[float | None] = mapped_column(Float)
    """Texte ou note : angle (degrés, sens trigonométrique comme EPLAN : 90 se lit de bas en haut) autour du point
    d'ancrage ; vide : horizontal."""
    alignement: Mapped[str | None] = mapped_column(String(10))
    """Texte ou note : alignement sur le point d'ancrage (`centre`, `droite`), comme l'alignement des textes d'EPLAN ;
    vide : à gauche (le texte commence au point). Le miroir d'une macro l'inverse (gauche ↔ droite)."""
    rempli: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    """Forme fermée (rectangle, cercle, ellipse, polyligne fermée) à la surface remplie de la couleur du trait
    (« Fläche füllen » / « Gefüllt » d'EPLAN) ; une hachure pleine ou un solide d'un DXF importé le devient."""
    fleches: Mapped[str | None] = mapped_column(String(10))
    """Ligne ou polyligne ouverte : flèche au premier point (`debut`), au dernier (`fin`) ou aux deux (`deux`), comme
    les flèches de début et de fin de la ligne d'EPLAN ; vide : aucune."""
    boite_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("boite_noire.id", ondelete="CASCADE"))
    """Texte ou graphique d'une boîte noire : il la suit et disparaît avec elle."""
    lien: Mapped[str | None] = mapped_column(String(500))
    """Hyperlien d'un texte, d'une note ou d'un cadre (« Hyperlink » d'EPLAN) : site (`https://…`), courriel
    (`mailto:…`) ou document (chemin d'un fichier) ; Ctrl+clic dans l'éditeur, lien du PDF."""
    filtre: Mapped[str | None] = mapped_column(String(200))
    """Rapport intégré (type `rapport`, migration 0087) : filtre de structure des données (`+S01`) ; vide : tout le
    projet. Le formulaire du standard est dans `contenu` (son code), le cadre dans `largeur` et `hauteur`."""
    donnees: Mapped[dict | None] = mapped_column()
    """Rapport intégré : titre, en-tête, colonnes et **toutes** les lignes calculés à la pose puis à chaque
    « actualiser les rapports » (`depot_rapports.actualiser_integre`), gardés tels quels entre deux, comme le contenu
    d'une page de rapport. Le rendu n'en montre que ce qui tient dans le cadre (le reste est signalé)."""

    page: Mapped[Page] = relationship(back_populates="objets")
    boite: Mapped[BoiteNoire | None] = relationship(back_populates="objets")

    def texte(self, langue: str | None = None) -> str | None:
        """Texte montré dans la langue `langue` : sa traduction si elle existe, sinon le texte saisi."""
        return (self.textes or {}).get(langue or "") or self.contenu

    @property
    def sommets(self) -> list[tuple[float, float]]:
        """Points d'une ligne ou d'une polyligne, dans l'ordre."""
        if self.type == "ligne":
            return [(self.x, self.y), (self.x2 or self.x, self.y2 or self.y)]
        return [(self.x, self.y), *((float(p[0]), float(p[1])) for p in (self.points or []))]


FORMES_COMMENTAIRE = ("texte", "rectangle", "polygone")
"""Formes d'un commentaire, comme EPLAN : texte (une bulle à un point), rectangle, polygone."""

STATUTS_COMMENTAIRE = ("aucun", "en_cours", "accepte", "rejete", "annule", "termine")
"""États de relecture d'un commentaire, les six d'EPLAN (« ReviewStateType » : None, InProgress, Accepted,
Rejected, Cancelled, Completed)."""


class Commentaire(Trace, Base):
    """Commentaire de relecture posé sur une page (« Kommentar » d'EPLAN) : texte, rectangle ou polygone, avec son
    auteur, son état de relecture et ses réponses. Il ne fait pas partie du schéma : ni nuage de révision, ni
    instantané, ni macro, ni rapport ; une page supprimée l'emporte. Création et modification : `cree_le`,
    `modifie_le` de `Trace` (« Erstellungsdatum », « Änderungsdatum »).

    `x`, `y` : point du commentaire (coin haut gauche d'un rectangle, premier sommet d'un polygone) en mm sur la page ;
    `largeur`, `hauteur` : boîte d'un rectangle ; `points` : sommets suivants d'un polygone (`[[x, y], …]`)."""

    __tablename__ = "commentaire"
    __table_args__ = (CheckConstraint("forme IN ('texte', 'rectangle', 'polygone')", name="ck_commentaire_forme"),
                      CheckConstraint("statut IN ('aucun', 'en_cours', 'accepte', 'rejete', 'annule', 'termine')",
                                      name="ck_commentaire_statut"))

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id", ondelete="CASCADE"), index=True)
    forme: Mapped[str] = mapped_column(String(20), default="texte")
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)
    largeur: Mapped[float | None] = mapped_column(Float)
    hauteur: Mapped[float | None] = mapped_column(Float)
    points: Mapped[list | None] = mapped_column()
    texte: Mapped[str] = mapped_column(Text, default="")
    auteur: Mapped[str] = mapped_column(String(120))
    """Auteur (« Autor » d'EPLAN) : initiales de l'utilisateur qui l'a posé, ou auteur de l'annotation PDF importée."""
    statut: Mapped[str] = mapped_column(String(20), default="aucun")
    reponses: Mapped[list] = mapped_column(default=list)
    """Réponses, dans l'ordre : `[{"auteur", "le" (date et heure ISO), "texte"}]`."""
    origine: Mapped[str | None] = mapped_column(String(20))
    """`pdf` : importé des annotations d'un PDF relu ; vide : posé dans tableau."""
    cle_import: Mapped[str | None] = mapped_column(String(200))
    """Identité de l'annotation PDF importée (son nom `/NM`, à défaut son contenu) : un second import la saute."""

    page: Mapped[Page] = relationship(back_populates="commentaires")


TYPES_OBJET_IMPLANTATION = ("armoire", "plaque", "rail", "goulotte", "porte", "decoupe", "chemin", "zone_interdite", "entree_cable",
                            "passage", "plage", "jeu_barres")
"""Objets d'implantation (vue de face d'EPLAN) : armoire ou coffret, plaque de montage, rail (Tragschiene),
goulotte (Kabelkanal), porte (plaque de porte, vue de la porte), découpe (Ausbruch : perçage d'un appareil
monté en porte ou en paroi) et chemin de routage (Routingpfad de Pro Panel : segment libre du réseau de routage des
fils, sans article ; `proprietes` : `z`, `z2`, `section_utile`, voir `tableau.db.depot_routage`) et entrée de câble
(presse-étoupe, plaque d'entrée : point où un câble vers le terrain entre dans l'armoire ; `proprietes` : `z`) et
passage de câblage (Verdrahtungsdurchbruch de Pro Panel : ouverture de la plaque, d'un rail ou d'une goulotte par où
passent les fils, nœud du réseau de routage et découpe de sa pièce ; `proprietes` : `z`, `z2`, `capacite`,
`longueur_supplementaire`) et plage de routage (Verlegebereich de Pro Panel : pavé du réseau de routage où les fils
vont au plus court de leur entrée à leur sortie, par exemple derrière la plaque ; `proprietes` : `z`, `z2`) et jeu de
barres (Sammelschienensystem d'EPLAN : barres parallèles portées par des supports, de longueur variable ; `proprietes` :
`poles`, `entraxe`, `barre_hauteur`, `barre_epaisseur`, `supports`, `article_support`, `courant`, voir
`tableau.db.depot_barres`)."""

VUES_IMPLANTATION = ("face", "porte", "gauche", "droite")
"""Vues d'une page d'implantation (comme les vues d'une armoire dans EPLAN) : face (plaque de montage), porte
(vue de face de la porte : appareils montés en porte), côtés gauche et droit (largeur vue = profondeur)."""


class ObjetImplantation(Trace, Base):
    """Objet d'une page d'implantation : armoire, plaque de montage, rail ou goulotte, en mm réels (coin haut
    gauche `x`, `y`, `largeur` × `hauteur` vus de face). Un rail ou une goulotte est horizontal quand sa
    largeur l'emporte : sa longueur est alors sa largeur. L'article éventuel est compté dans la nomenclature
    (à la longueur, en mètres, pour un rail ou une goulotte). `designation` le nomme dans le projet (`R1`, `G1`)."""

    __tablename__ = "objet_implantation"
    __table_args__ = (
        CheckConstraint("type IN ('armoire', 'plaque', 'rail', 'goulotte', 'porte', 'decoupe', 'chemin', 'zone_interdite', "
                        "'entree_cable', 'passage', 'plage', 'jeu_barres')",
                        name="ck_objet_implantation_type"),
        CheckConstraint("largeur > 0 AND hauteur > 0", name="ck_objet_implantation_taille"),
    )

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id"))
    type: Mapped[str] = mapped_column(String(20))
    designation: Mapped[str] = mapped_column(String(20))
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)
    largeur: Mapped[float] = mapped_column(Float)
    hauteur: Mapped[float] = mapped_column(Float)
    article_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("article.id"))
    proprietes: Mapped[dict] = mapped_column(default=dict)

    page: Mapped[Page] = relationship(back_populates="objets_implantation")
    article: Mapped[Article | None] = relationship()
    appareils: Mapped[list[PlacementImplantation]] = relationship(back_populates="rail")
    """Appareils accrochés à un rail, ou posés sur un jeu de barres (par un adaptateur)."""
    accessoires: Mapped[list[AccessoireImplantation]] = relationship(back_populates="rail", cascade="all, delete-orphan",
                                                                     foreign_keys="AccessoireImplantation.rail_id")
    """Accessoires posés sur un rail : butées d'extrémité, plaques d'extrémité, séparateurs."""
    accessoires_proposes: Mapped[list[AccessoireImplantation]] = relationship(
        back_populates="source_objet", foreign_keys="AccessoireImplantation.source_objet_id")
    """Accessoires posés depuis la liste d'accessoires de l'article de ce rail (détachés s'il disparaît)."""

    @property
    def horizontal(self) -> bool:
        return self.largeur >= self.hauteur

    @property
    def longueur(self) -> float:
        """Longueur d'un rail ou d'une goulotte (son grand côté)."""
        return max(self.largeur, self.hauteur)


class PlacementImplantation(Trace, Base):
    """Appareil placé sur une page d'implantation (« Gerät platzieren » d'EPLAN) : un rectangle aux dimensions
    de l'article de la fonction (vue de face), en mm réels. C'est une représentation de plus de la fonction,
    hors autoconnecting et potentiels. Sur un rail, il est centré sur le rail et glisse le long.

    `rotation` (0, 90, 180, 270, comme un symbole placé) tourne l'appareil : `largeur` et `hauteur` sont
    toujours l'**encombrement posé** (déjà échangé à 90 et 270), ce qui garde la géométrie — chevauchement,
    occupation du rail, rendu — telle quelle."""

    __tablename__ = "placement_implantation"
    __table_args__ = (
        CheckConstraint("largeur > 0 AND hauteur > 0", name="ck_placement_implantation_taille"),
        CheckConstraint("rotation IN (0, 90, 180, 270)", name="ck_placement_implantation_rotation"),
        CheckConstraint("poles_masque IS NULL OR (poles_masque >= 1 AND poles_masque <= 31)",
                        name="ck_placement_implantation_poles"),
    )

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id"))
    fonction_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fonction.id", ondelete="CASCADE"))
    rail_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("objet_implantation.id", ondelete="SET NULL"))
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)
    largeur: Mapped[float] = mapped_column(Float)
    hauteur: Mapped[float] = mapped_column(Float)
    rotation: Mapped[int] = mapped_column(Integer, default=0)
    """0, 90, 180, 270 : à 90 et 270, `largeur` et `hauteur` sont celles de l'article échangées."""
    rang_article: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    """Article placé (EPLAN place chaque article d'un appareil séparément) : rang dans la liste ordonnée des
    articles de la fonction, 0 pour l'article principal, 1, 2… pour les articles supplémentaires."""
    degagements: Mapped[dict | None] = mapped_column()
    """Dégagements de montage propres au placement (`{haut, bas, gauche, droite}` en mm, vus de face **avant
    rotation**, comme ceux de l'article) : ils remplacent ceux de l'article (EPLAN : le dégagement est une propriété du
    placement, reprise de l'article). None : ceux de l'article (`tableau.db.depot_implantation.degagements_effectifs`)."""

    adaptateur_article_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("article.id"))
    """Adaptateur de jeu de barres (Sammelschienenadapter d'EPLAN) par lequel l'appareil est posé sur les barres
    (`rail` est alors un jeu de barres) : compté avec l'appareil dans la nomenclature."""
    poles_masque: Mapped[int | None] = mapped_column(Integer)
    """Pôles du jeu de barres pris par l'appareil posé dessus, consécutifs ou non : un bit par pôle (bit 0 : L1, 1 : L2,
    2 : L3, 3 : N, 4 : PE ; L2-L3 → 6, L1+N → 9). L'appareil se centre en travers des barres sur leur étendue, du premier
    au dernier. None : par défaut (le nombre de pôles de l'appareil depuis L1, sinon centré sur le jeu ;
    `tableau.db.depot_barres.poles_effectifs`)."""

    page: Mapped[Page] = relationship(back_populates="placements_implantation")
    fonction: Mapped[Fonction] = relationship(back_populates="implantations")
    rail: Mapped[ObjetImplantation | None] = relationship(back_populates="appareils")
    """Porteur de l'appareil : rail, ou jeu de barres."""
    adaptateur: Mapped[Article | None] = relationship()


TYPES_ACCESSOIRE_IMPLANTATION = ("butee", "plaque_extremite", "separateur")
"""Accessoires de rail d'EPLAN : butée d'extrémité (Endhalter), plaque d'extrémité (Abschlussplatte) et
séparateur de bornier (Trennwand)."""


class AccessoireImplantation(Trace, Base):
    """Accessoire posé sur un rail d'une page d'implantation : butée d'extrémité, plaque d'extrémité ou
    séparateur de bornier. Comme dans EPLAN, il **occupe de la place sur le rail** (son épaisseur le long du
    rail) et **compte dans la nomenclature** (à la pièce, par son article). `x`, `y`, `largeur` et `hauteur`
    sont son encombrement en mm réels, comme un appareil placé ; `designation` le nomme dans le projet
    (`B1`, `E1`, `S1`)."""

    __tablename__ = "accessoire_implantation"
    __table_args__ = (
        CheckConstraint("type IN ('butee', 'plaque_extremite', 'separateur')", name="ck_accessoire_implantation_type"),
        CheckConstraint("largeur > 0 AND hauteur > 0", name="ck_accessoire_implantation_taille"),
    )

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id"))
    rail_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("objet_implantation.id", ondelete="CASCADE"))
    type: Mapped[str] = mapped_column(String(20))
    designation: Mapped[str] = mapped_column(String(20))
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)
    largeur: Mapped[float] = mapped_column(Float)
    hauteur: Mapped[float] = mapped_column(Float)
    article_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("article.id"))
    proprietes: Mapped[dict] = mapped_column(default=dict)
    source_objet_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("objet_implantation.id", ondelete="SET NULL"))
    """Accessoire proposé par la liste d'accessoires de l'article d'un rail (et accepté) : ce rail. Il est alors
    compté dans la nomenclature avec le rail, pas à part."""
    source_fonction_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("fonction.id", ondelete="SET NULL"))
    """Accessoire proposé par la liste d'accessoires de l'article d'un appareil placé : sa fonction (comptée
    avec elle dans la nomenclature)."""

    page: Mapped[Page] = relationship(back_populates="accessoires_implantation")
    rail: Mapped[ObjetImplantation] = relationship(back_populates="accessoires", foreign_keys=[rail_id])
    article: Mapped[Article | None] = relationship()
    source_objet: Mapped[ObjetImplantation | None] = relationship(back_populates="accessoires_proposes",
                                                                  foreign_keys=[source_objet_id])
    source_fonction: Mapped[Fonction | None] = relationship(back_populates="accessoires_implantation",
                                                            foreign_keys=[source_fonction_id])

    @property
    def source(self) -> ObjetImplantation | Fonction | None:
        """Rail ou fonction dont la liste d'accessoires a proposé cet accessoire (il est compté avec eux)."""
        return self.source_objet or self.source_fonction


class RoutageLieu(Trace, Base):
    """Routage des fils d'un lieu de montage (Pro Panel, étape 2, comme le « Verbindungen routen » d'EPLAN) :
    **résultat mémorisé** du dernier calcul (`tableau.db.depot_routage`). Les connexions ne sont pas stockées
    (elles se calculent du schéma) : chaque fil est désigné par ses deux bouts (`de`, `vers`). `empreinte` résume ce
    dont le calcul est parti (réseau de routage, points de raccordement, connexions, réglages) : quand l'implantation
    ou le schéma change, elle ne correspond plus et le routage est **périmé** (signalé, à relancer)."""

    __tablename__ = "routage_lieu"
    __journal_exclus__ = frozenset({"fils", "remplissage", "cables"})

    projet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projet.id", ondelete="CASCADE"))
    lieu_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("repere_structure.id", ondelete="CASCADE"))
    """Lieu de montage (`+S01`) ; vide : les pages d'implantation sans lieu."""
    empreinte: Mapped[str] = mapped_column(String(64))
    parametres: Mapped[dict] = mapped_column(default=dict)
    """Réglages du calcul : réserve par extrémité, distance maximale au réseau, longueur supplémentaire, seuils."""
    fils: Mapped[list] = mapped_column(default=list)
    """Un fil par connexion du lieu : bouts, couleur, section, statut, longueur, chemin, points 3D."""
    remplissage: Mapped[list] = mapped_column(default=list)
    """Remplissage de chaque goulotte et chemin de routage : section des fils et des câbles, section utile, taux."""
    cables: Mapped[list] = mapped_column(default=list)
    """Un câble par câble du lieu (Pro Panel, finitions) : routé en faisceau d'un bout à l'autre (repère, diamètre,
    statut, longueur, chemin, points 3D) ; ses conducteurs ne sont pas dans `fils`."""

    projet: Mapped[Projet] = relationship()
    lieu: Mapped[RepereStructure | None] = relationship()


class TraceRoutage(Trace, Base):
    """Tracé imposé d'une connexion ou d'un câble (la « Verlegestreckenvorgabe » d'EPLAN Pro Panel, propriété 31094 :
    les chemins de routage et goulottes par où la connexion routée doit passer, prioritaire sur tout autre réglage).
    Saisi par l'utilisateur, il n'est pas recalculé : le routage automatique le respecte (`tableau.db.depot_routage`).

    `cle` désigne la connexion comme le routage la désigne (`de|vers`, `#2` pour une seconde) ou un câble
    (`cable:-W1`). `passages` : désignations des porteurs du réseau (goulotte `G1`, chemin `C2`, passage de câblage
    `PC1`) à traverser **dans cet ordre**. `fige` : le tracé est **figé** (le dernier tracé routé, `points` et
    `porteurs`, est gardé tel quel tant que ses bouts n'ont pas bougé et que ses porteurs existent). Ni figé ni
    passages mais des `points` : **tracé dessiné** point par point dans l'éditeur (comme les points de contrôle d'une
    connexion « frei verlegt » d'EPLAN) : `points`, les points de passage 3D, et `porteurs`, le porteur auquel chacun
    est accroché (None : point libre), dans le même ordre."""

    __tablename__ = "trace_routage"

    projet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projet.id", ondelete="CASCADE"))
    lieu_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("repere_structure.id", ondelete="CASCADE"))
    """Lieu de montage (`+S01`) ; vide : les pages d'implantation sans lieu."""
    cle: Mapped[str] = mapped_column(String(300))
    passages: Mapped[list] = mapped_column(default=list)
    fige: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    points: Mapped[list | None] = mapped_column(default=None)
    """Tracé figé : points 3D (mm) du fil, d'un bout à l'autre ; tracé dessiné : ses points de passage."""
    porteurs: Mapped[list | None] = mapped_column(default=None)
    """Tracé figé : désignations des porteurs traversés, dans l'ordre ; tracé dessiné : le porteur de chaque point."""

    projet: Mapped[Projet] = relationship()
    lieu: Mapped[RepereStructure | None] = relationship()


class BarrePhase(Trace, Base):
    """Liaison par barre de phase (« Phasenschienenverbindung » d'EPLAN Pro Panel : peigne de phase entre disjoncteurs).

    Elle réunit des **points de connexion** d'appareils (`points` : identifiants de `PointConnexion`) : toute connexion
    du schéma dont les deux bouts sont des points de la même barre est une connexion de genre `barre` — elle n'est ni
    routée ni comptée comme un fil (`tableau.db.depot_barres`). La barre porte son article (le peigne), compté dans la
    nomenclature, et une désignation unique dans le projet (`BP1`)."""

    __tablename__ = "barre_phase"
    __table_args__ = (UniqueConstraint("projet_id", "designation", name="uq_barre_phase_designation"),
                      Index("ix_barre_phase_projet_id", "projet_id"))

    projet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projet.id", ondelete="CASCADE"))
    designation: Mapped[str] = mapped_column(String(60))
    article_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("article.id"))
    quantite: Mapped[float] = mapped_column(Float, default=1)
    points: Mapped[list] = mapped_column(default=list)
    """Identifiants (texte) des points de connexion réunis par la barre."""
    proprietes: Mapped[dict] = mapped_column(default=dict)

    projet: Mapped[Projet] = relationship()
    article: Mapped[Article | None] = relationship()


class Fourniture(Trace, Base):
    """Article du projet sans appareil (« Projektartikel » d'EPLAN : pièces à fournir avec la livraison, petit matériel
    d'installation — vis, étiquettes, câble acheté au mètre).

    Il tient au projet, à aucun appareil : pas de repère (comme dans EPLAN, où sa colonne « Betriebsmittelkennzeichen »
    reste vide). Il peut être rattaché à une structure (`structure`) ; sans elle, il tient au projet entier. Un même
    article n'est fourniture qu'une fois par structure (la structure vide compte comme une valeur) : on en change la
    quantité. Il sort dans la nomenclature du projet entier et dans celle de sa structure (`tableau.db.nomenclature`)
    et se gère dans le navigateur de nomenclature (`tableau.db.depot_fournitures`)."""

    __tablename__ = "fourniture"
    __table_args__ = (UniqueConstraint("projet_id", "article_id", "structure", name="uq_fourniture_article_structure"),
                      Index("ix_fourniture_projet_id", "projet_id"))

    projet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projet.id", ondelete="CASCADE"))
    article_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("article.id"))
    quantite: Mapped[float] = mapped_column(Float, default=1)
    """Pièces ; mètres pour un article de câble (non confectionné), de rail, de goulotte ou de barre
    (`depot_fournitures.unite_fourniture`)."""
    structure: Mapped[str] = mapped_column(String(200), default="", server_default="")
    """Structure de rattachement, par son texte dans l'ordre des aspects (`+S01`, `=A1+S01`) ; vide : le projet entier.
    Un texte et non des clés vers les repères : la structure vide est une valeur de l'unicité."""
    remarque: Mapped[str] = mapped_column(Text, default="", server_default="")
    """Remarque libre (« à livrer en vrac ») ; vide : aucune."""

    projet: Mapped[Projet] = relationship()
    article: Mapped[Article] = relationship()


TYPES_OBJET_TOPOLOGIE = ("point", "chemin", "cible")
"""Objets d'un réseau de topologie (module Topology d'EPLAN) : point de routage (Routingpunkt : coude, jonction,
ouverture ; avec une structure, **point de routage de structure** qui représente un lieu de montage et tous ses
appareils), chemin de routage (Routingstrecke : polyligne entre deux points ou cibles) et cible (Topologiefunktion :
l'appareil de terrain au bout d'une route)."""


class ObjetTopologie(Trace, Base):
    """Objet du réseau de topologie d'une page (`tableau.db.depot_topologie`), en mm sur la page (comme le dessin libre).

    - `point` : point de routage en (`x`, `y`) ; `structure` renseignée : point de routage de structure
      (« Topologie-Struktur-Routingpunkt » d'EPLAN) qui tient lieu de bout de route à tous les appareils de cette
      structure (une armoire `+S01`) ; `longueur` : longueur de routage du point (m), ajoutée quand on y passe.
    - `chemin` : polyligne `points` (deux sommets au moins) de `depart` à `arrivee` (point ou cible ; un bout libre
      n'est relié à rien) ; `longueur` : longueur de routage saisie (m), sinon la longueur dessinée à l'échelle de la
      page ; `proprietes` : `type_chemin` (tube, goulotte, chemin de câbles…), `section` (mm², pour le taux de
      remplissage), `genere` (chemin créé par le routage vers le point le plus proche).
    - `cible` : fonction de topologie d'un `appareil` (une seule par appareil dans le projet), en (`x`, `y`)."""

    __tablename__ = "objet_topologie"
    __table_args__ = (
        CheckConstraint("type IN ('point', 'chemin', 'cible')", name="ck_objet_topologie_type"),
        CheckConstraint("longueur IS NULL OR longueur >= 0", name="ck_objet_topologie_longueur"),
        Index("ix_objet_topologie_page_id", "page_id"),
    )

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id"))
    type: Mapped[str] = mapped_column(String(10))
    designation: Mapped[str] = mapped_column(String(60))
    """`PR1` (point), `CR1` (chemin), unique dans le projet ; cible : vide (elle porte le repère de son appareil)."""
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)
    points: Mapped[list | None] = mapped_column(default=None)
    """Chemin : sommets `[[x, y], …]` de la polyligne, du départ à l'arrivée."""
    depart_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("objet_topologie.id", ondelete="SET NULL"))
    arrivee_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("objet_topologie.id", ondelete="SET NULL"))
    structure_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("repere_structure.id", ondelete="SET NULL"))
    """Point de routage de structure : le repère de structure représenté (`+S01`)."""
    appareil_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("appareil.id", ondelete="CASCADE"))
    """Cible : l'appareil représenté."""
    longueur: Mapped[float | None] = mapped_column(Float)
    """Longueur de routage saisie (m) ; vide : automatique (chemin : longueur dessinée × échelle ; point : 0)."""
    proprietes: Mapped[dict] = mapped_column(default=dict)

    page: Mapped[Page] = relationship(back_populates="objets_topologie")
    depart: Mapped[ObjetTopologie | None] = relationship(remote_side="ObjetTopologie.id", foreign_keys=[depart_id])
    arrivee: Mapped[ObjetTopologie | None] = relationship(remote_side="ObjetTopologie.id", foreign_keys=[arrivee_id])
    structure: Mapped[RepereStructure | None] = relationship()
    appareil: Mapped[Appareil | None] = relationship()

    @property
    def sommets(self) -> list[tuple[float, float]]:
        """Sommets d'un chemin (ses points, du départ à l'arrivée) ; point ou cible : sa position."""
        return [(float(px), float(py)) for px, py in self.points or []] or [(self.x, self.y)]


class RoutageTopologie(Trace, Base):
    """Routage du réseau de topologie du projet (commande « Router » du module Topology d'EPLAN) : **résultat
    mémorisé** du dernier calcul (`tableau.db.depot_topologie`), comme `RoutageLieu` pour une armoire. `empreinte`
    résume ce dont le calcul est parti (réseau, bouts, connexions, réglages) : le routage est **périmé** quand elle ne
    correspond plus."""

    __tablename__ = "routage_topologie"
    __table_args__ = (UniqueConstraint("projet_id", name="uq_routage_topologie_projet"),)
    __journal_exclus__ = frozenset({"connexions", "cables", "remplissage"})

    projet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projet.id", ondelete="CASCADE"))
    empreinte: Mapped[str] = mapped_column(String(64))
    parametres: Mapped[dict] = mapped_column(default=dict)
    connexions: Mapped[list] = mapped_column(default=list)
    """Une ligne par connexion (hors câble) dont les bouts sont à deux endroits du réseau : statut, tracé, longueur."""
    cables: Mapped[list] = mapped_column(default=list)
    """Une ligne par câble : chemin commun de ses connexions, longueur dans le réseau."""
    remplissage: Mapped[list] = mapped_column(default=list)
    """Une ligne par chemin de routage parcouru : connexions, câbles, section occupée, taux de remplissage."""

    projet: Mapped[Projet] = relationship()


class InsertionMacro(Trace, Base):
    """Macro insérée dans le projet, avec son **lien vers la macro du profil** (EPLAN : « Makros aktualisieren »).

    Une insertion garde ce qu'il faut pour la refaire — code de la macro, variante, jeu de valeurs,
    valeurs des variables, structure, option d'adresses automate, page et point d'insertion (macro de
    fenêtre) — et la `version` et l'`empreinte` de la macro au moment de l'insertion : l'insertion est
    **périmée** quand l'empreinte de la macro du profil a changé depuis.

    Elle garde aussi ce qu'elle a créé, pour pouvoir le remplacer : `appareils` (identifiant dans la
    macro, repère attribué dans le projet et les valeurs posées par la macro, pour reconnaître plus tard
    une modification faite dans le projet), `objets` (table et identifiant des représentations et objets
    posés) et `pages` (macro de page). Les insertions faites avant cette table n'ont pas de lien :
    elles ne sont tout simplement pas listées."""

    __tablename__ = "insertion_macro"
    __table_args__ = (
        CheckConstraint("type IN ('fenetre', 'symbole', 'page')", name="ck_insertion_macro_type"),
        CheckConstraint("adresses IN ('reprendre', 'vider')", name="ck_insertion_macro_adresses"),
        Index("ix_insertion_macro_projet", "projet_id"),
    )

    projet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projet.id", ondelete="CASCADE"))
    page_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("page.id", ondelete="CASCADE"))
    """Page d'insertion (macro de fenêtre) ou première page créée (macro de page)."""
    code: Mapped[str] = mapped_column(String(60))
    type: Mapped[str] = mapped_column(String(10))
    """`fenetre`, `symbole` ou `page`."""
    variante: Mapped[str] = mapped_column(String(10))
    jeu: Mapped[str | None] = mapped_column(String(60))
    valeurs: Mapped[dict] = mapped_column(default=dict)
    """Valeurs des variables saisies à l'insertion (hors jeu et défauts)."""
    structure: Mapped[str | None] = mapped_column(String(200))
    adresses: Mapped[str] = mapped_column(String(10), default="reprendre")
    x: Mapped[float] = mapped_column(Float, default=0)
    y: Mapped[float] = mapped_column(Float, default=0)
    numero: Mapped[str | None] = mapped_column(String(20))
    """Macro de page : numéro de la première page créée."""
    version: Mapped[int] = mapped_column(Integer, default=1)
    empreinte: Mapped[str] = mapped_column(String(64))
    inseree_le: Mapped[datetime] = mapped_column()
    appareils: Mapped[list] = mapped_column(default=list)
    objets: Mapped[list] = mapped_column(default=list)
    pages: Mapped[list] = mapped_column(default=list)
    rotation: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    """Macro de fenêtre ou de symbole tournée entière à l'insertion (0, 90, 180, 270 ; sens du SVG)."""
    miroir: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    """Macro de fenêtre ou de symbole retournée entière à l'insertion (miroir autour de l'axe vertical passant par le
    point d'insertion, avant la rotation)."""
    liee_a_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("insertion_macro.id", ondelete="SET NULL"))
    """Autre représentation de la même macro (variante d'un autre type de page, par exemple l'implantation d'une
    macro de schéma) : l'insertion pose ses objets sur les appareils de l'insertion liée, sans en créer."""

    projet: Mapped[Projet] = relationship()
    page: Mapped[Page | None] = relationship(back_populates="insertions")
    liee_a: Mapped[InsertionMacro | None] = relationship(remote_side="InsertionMacro.id", foreign_keys="InsertionMacro.liee_a_id",
                                                         back_populates="liees")
    liees: Mapped[list[InsertionMacro]] = relationship(back_populates="liee_a", foreign_keys="InsertionMacro.liee_a_id")
    """Insertions liées à celle-ci : détachées par l'ORM (journalisé) quand elle est supprimée."""


TYPES_BORD_MACRO = ("fenetre", "symbole")

USAGES_BORD_MACRO = ("definissant", "referencant")
"""Usage d'un bord de macro, comme EPLAN : `definissant` (il définit une variante de la macro, que la génération
reprend) ou `referencant` (il montre une macro utilisée là, définie ailleurs : la génération l'ignore)."""


class BordMacro(Trace, Base):
    """Bord de macro (Makrokasten d'EPLAN) : un rectangle dessiné sur la page qui délimite le contenu d'une
    macro de fenêtre ou de symbole, avec son nom (le code de la macro), sa variante de représentation et son
    **point d'insertion** (la poignée d'EPLAN, « Define handle »).

    « Créer la macro » prend ce que le bord contient ; les coordonnées de la macro sont relatives au point
    d'insertion, et l'insertion pose le contenu par rapport à ce point. Plusieurs bords de même nom et de
    variantes différentes font les variantes d'une même macro, comme dans EPLAN. Le bord est un objet
    d'édition : il n'est ni imprimé ni exporté en DXF ; une macro insérée le recrée sur demande (« insérer aussi le bord de
    macro » d'EPLAN), en usage `referencant`.

    `x`, `y` : coin haut gauche ; `insertion_x`, `insertion_y` : point d'insertion, en mm sur la page."""

    __tablename__ = "bord_macro"
    __table_args__ = (
        CheckConstraint("largeur > 0 AND hauteur > 0", name="ck_bord_macro_taille"),
        CheckConstraint("type IN ('fenetre', 'symbole')", name="ck_bord_macro_type"),
        CheckConstraint("usage IN ('definissant', 'referencant')", name="ck_bord_macro_usage"),
    )

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("page.id"))
    nom: Mapped[str] = mapped_column(String(60))
    """Code de la macro créée depuis le bord."""
    variante: Mapped[str] = mapped_column(String(1), default="A")
    """Variante de représentation (A à P)."""
    type: Mapped[str] = mapped_column(String(10), default="fenetre")
    """`fenetre` (macro de fenêtre) ou `symbole` (macro de symbole)."""
    description: Mapped[dict] = mapped_column(default=dict)
    """Nom de la macro, par langue."""
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)
    largeur: Mapped[float] = mapped_column(Float)
    hauteur: Mapped[float] = mapped_column(Float)
    insertion_x: Mapped[float] = mapped_column(Float)
    insertion_y: Mapped[float] = mapped_column(Float)
    usage: Mapped[str] = mapped_column(String(15), default="definissant", server_default="definissant")
    """`definissant` ou `referencant` (`USAGES_BORD_MACRO`)."""
    attribution_manuelle: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    """Affectation manuelle des objets (« Manuelle Objektzuordnung » d'EPLAN) : le bord ne contient plus ce qui est
    dedans, mais seulement les objets qui lui ont été affectés (`objets`), dedans ou dehors."""
    objets: Mapped[list] = mapped_column(default=list)
    """Objets affectés à la main : `[table, identifiant]`, sur la page du bord."""

    page: Mapped[Page] = relationship(back_populates="bords_macro")
