"""Tables de la bibliothèque (modèle §2), lot 2.

Contrairement au standard (un document JSON figé), la bibliothèque est en tables :
les appareils du lot 3 référenceront articles, gabarits de fonction et symboles.
Tout est rattaché à un profil.

Chaque élément gouverné porte `version` et `empreinte` : la version augmente
quand le contenu change ; le journal garde l'avant et l'après.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    false,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from tableau.db.base import Base, Trace


class StatutOffre:
    ACTIVE = "active"
    CLOSE = "close"


class Versionne:
    """Élément de bibliothèque versionné : la version augmente quand le contenu change."""

    version: Mapped[int] = mapped_column(Integer, default=1)
    empreinte: Mapped[str] = mapped_column(String(64))
    notes: Mapped[str | None] = mapped_column(Text)


class BibliothequeProfil(Trace, Base):
    """Métadonnées de la bibliothèque d'un profil : dernier chargement, schémas d'identifiant."""

    __tablename__ = "bibliotheque"

    profil_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profil.id"), unique=True)
    empreinte: Mapped[str] = mapped_column(String(64))
    schemas_identifiants: Mapped[list] = mapped_column(default=list)
    charge_le: Mapped[datetime] = mapped_column()


class Fabricant(Trace, Base):
    __tablename__ = "fabricant"
    __table_args__ = (UniqueConstraint("profil_id", "code"),)

    profil_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profil.id"))
    code: Mapped[str] = mapped_column(String(60))
    nom: Mapped[str] = mapped_column(String(200))
    code_court: Mapped[str | None] = mapped_column(String(40))
    site_web: Mapped[str | None] = mapped_column(String(300))


class Fournisseur(Trace, Base):
    __tablename__ = "fournisseur"
    __table_args__ = (UniqueConstraint("profil_id", "code"),)

    profil_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profil.id"))
    code: Mapped[str] = mapped_column(String(60))
    nom: Mapped[str] = mapped_column(String(200))
    code_court: Mapped[str | None] = mapped_column(String(40))
    site_web: Mapped[str | None] = mapped_column(String(300))


class Article(Versionne, Trace, Base):
    __tablename__ = "article"
    __table_args__ = (UniqueConstraint("profil_id", "fabricant_id", "reference"), Index("ix_article_categorie", "profil_id", "categorie"))

    profil_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profil.id"))
    fabricant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fabricant.id"))
    reference: Mapped[str] = mapped_column(String(120))
    designation: Mapped[dict] = mapped_column(default=dict)
    categorie: Mapped[str] = mapped_column(String(200))
    classe_etim: Mapped[str | None] = mapped_column(String(40))
    classe_eclass: Mapped[str | None] = mapped_column(String(40))
    attributs: Mapped[dict] = mapped_column(default=dict)
    """Grandeurs typées : {"In": {"valeur": 4, "unite": "A"}, …}."""
    dimensions: Mapped[dict | None] = mapped_column()
    degagements: Mapped[dict | None] = mapped_column()
    fixation: Mapped[str | None] = mapped_column(String(20))
    hauteur_u: Mapped[int | None] = mapped_column(Integer)
    gabarit_percage: Mapped[str | None] = mapped_column(String(300))
    percage: Mapped[dict | None] = mapped_column()
    """Gabarit de perçage (Bohrbild d'EPLAN Pro Panel) : {"usinages": [{"type": "trou", "x", "y", "diametre"}…],
    "toujours": false} ; voir `tableau.bibliotheque.schema.Percage`."""
    modele_3d: Mapped[dict | None] = mapped_column()
    """Modèle 3D (Pro Panel, étape 4) : {"fichier", "format", "empreinte", "taille", "unite", "rotation", "origine",
    "boite"} ; le fichier est dans `FichierModele3D` (par empreinte)."""
    image: Mapped[str | None] = mapped_column(String(300))
    fiche_technique: Mapped[str | None] = mapped_column(String(300))
    est_ensemble: Mapped[bool] = mapped_column(Boolean, default=False)
    composition: Mapped[list] = mapped_column(default=list)
    """[{"article": "fab:ref", "quantite": 1}] pour un ensemble."""
    accessoires: Mapped[list] = mapped_column(default=list)
    """Liste fixe d'accessoires : [{"article": "fab:ref", "quantite": 1}]."""
    fiches: Mapped[list] = mapped_column(default=list)
    """Câble confectionné : fiches comprises, [{"nom": "X1", "article": "fab:ref"}]."""
    pe_multiples: Mapped[bool] = mapped_column(Boolean, default=False)
    """Câble : plusieurs conducteurs PE admis (« Mehrere PE-Adern zulässig » d'EPLAN), repris par le câble posé."""
    abandonne: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    """Article abandonné (« Auslaufartikel » d'EPLAN), migration 0071 : signalé par le contrôle du projet."""
    remplacant: Mapped[str | None] = mapped_column(String(250))
    """Clé `fabricant:référence` de l'article de remplacement (« Ersatzartikel » d'EPLAN), proposé par « Changer
    d'article »."""
    masque: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    """Masqué (gestion des articles de l'atelier, `masques` de `articles/atelier.yaml`) ou retiré des fichiers mais
    encore employé par un projet : gardé pour les projets, plus proposé à la sélection (recherche, liste)."""

    fabricant: Mapped[Fabricant] = relationship()
    identifiants: Mapped[list[IdentifiantArticle]] = relationship(back_populates="article", cascade="all, delete-orphan")
    offres: Mapped[list[OffreFournisseur]] = relationship(back_populates="article", cascade="all, delete-orphan")
    fonctions: Mapped[list[GabaritFonction]] = relationship(
        back_populates="article", cascade="all, delete-orphan", order_by="GabaritFonction.ordre"
    )

    @property
    def cle(self) -> str:
        return f"{self.fabricant.code}:{self.reference}"


class FichierModele3D(Trace, Base):
    """Fichier de modèle 3D d'article (Pro Panel, étape 4) : glTF binaire ou STL tel que lu dans la bibliothèque du
    profil et contrôlé (`tableau.bibliotheque.modeles_3d`), un par empreinte SHA-256 ; chargé avec la bibliothèque,
    retiré quand plus aucun article ne le cite."""

    __tablename__ = "modele_3d"
    __table_args__ = (UniqueConstraint("profil_id", "empreinte"),)
    __journal_exclus__ = frozenset({"contenu", "source"})

    profil_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profil.id"))
    empreinte: Mapped[str] = mapped_column(String(64))
    format: Mapped[str] = mapped_column(String(4))
    taille: Mapped[int] = mapped_column(Integer)
    contenu: Mapped[bytes] = mapped_column(LargeBinary)
    source: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    """Fichier STEP du fabricant dont `contenu` est le maillage (Pro Panel, suite, migration 0047) : repris tel quel
    (ses solides) par l'export STEP de l'armoire."""


class IdentifiantArticle(Trace, Base):
    __tablename__ = "identifiant_article"
    __table_args__ = (UniqueConstraint("profil_id", "schema", "valeur_normalisee"),)

    profil_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profil.id"))
    article_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("article.id"))
    schema: Mapped[str] = mapped_column(String(60))
    valeur: Mapped[str] = mapped_column(String(120))
    valeur_normalisee: Mapped[str] = mapped_column(String(120))

    article: Mapped[Article] = relationship(back_populates="identifiants")


class OffreFournisseur(Trace, Base):
    """Une nouvelle offre clôt l'offre active du même couple (article, fournisseur)."""

    __tablename__ = "offre_fournisseur"
    __table_args__ = (
        Index(
            "uq_offre_active", "article_id", "fournisseur_id", unique=True,
            postgresql_where=text("statut = 'active'"), sqlite_where=text("statut = 'active'"),
        ),
    )

    article_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("article.id"))
    fournisseur_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fournisseur.id"))
    reference_fournisseur: Mapped[str] = mapped_column(String(120))
    prix: Mapped[float | None] = mapped_column(Numeric(14, 4, asdecimal=False))
    devise: Mapped[str | None] = mapped_column(String(3))
    quantite_min: Mapped[float] = mapped_column(Float, default=1)
    valide_du: Mapped[date] = mapped_column()
    valide_au: Mapped[date | None] = mapped_column()
    statut: Mapped[str] = mapped_column(String(10), default=StatutOffre.ACTIVE)

    article: Mapped[Article] = relationship(back_populates="offres")
    fournisseur: Mapped[Fournisseur] = relationship()


class DefinitionFonction(Versionne, Trace, Base):
    __tablename__ = "definition_fonction"
    __table_args__ = (UniqueConstraint("profil_id", "code"),)

    profil_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profil.id"))
    code: Mapped[str] = mapped_column(String(60))
    type: Mapped[str] = mapped_column(String(30))
    role: Mapped[str] = mapped_column(String(20))
    libelle: Mapped[dict] = mapped_column(default=dict)
    nature_conducteurs: Mapped[str | None] = mapped_column(String(2))
    points_logiques: Mapped[list] = mapped_column(default=list)


class GabaritFonction(Trace, Base):
    """Le « function template » d'un article : ce qui en fait une boîte noire à ports nommés."""

    __tablename__ = "gabarit_fonction"
    __table_args__ = (UniqueConstraint("article_id", "nom"),)

    article_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("article.id"))
    definition_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("definition_fonction.id"))
    nom: Mapped[str] = mapped_column(String(60))
    """Identifiant de la fonction dans l'article (une macro s'y réfère) : le premier texte d'un nom multilingue."""
    noms: Mapped[dict] = mapped_column(default=dict)
    """Nom multilingue donné par le profil (`{"fr": "bobine", "de": "Spule"}`), affiché dans la langue de
    l'interface ; vide pour un nom simple, affiché tel quel."""
    est_principale: Mapped[bool] = mapped_column(Boolean, default=False)
    niveau: Mapped[int | None] = mapped_column(Integer)
    designation: Mapped[str | None] = mapped_column(String(40))
    """Couleur ou numéro d'un conducteur de câble (`BK`, `1`, `GNYE`)."""
    section: Mapped[float | None] = mapped_column(Float)
    """Section d'un conducteur de câble (mm²)."""
    voie: Mapped[str | None] = mapped_column(String(40))
    """Voie d'un point de connexion automate (`0`, `1`…)."""
    role: Mapped[str | None] = mapped_column(String(40))
    """Rôle d'un conducteur de câble (type de potentiel d'EPLAN : `N`, `PE`…) : il lui réserve les connexions de ce rôle."""
    debut: Mapped[str | None] = mapped_column(String(80))
    """Câble confectionné : broche au début du conducteur (Aderanfang d'EPLAN), `X1:1`."""
    fin: Mapped[str | None] = mapped_column(String(80))
    """Câble confectionné : broche à la fin du conducteur (Aderende d'EPLAN), `X2:1`."""
    paire: Mapped[str | None] = mapped_column(String(20))
    """Indice de paire d'un conducteur (Paarindex d'EPLAN) : `1`, `1.1`, `1.2` ; seule la partie avant le point compte."""
    blinde_par: Mapped[str | None] = mapped_column(String(40))
    """Blindage de paire qui entoure le conducteur (« abgeschirmt von » d'EPLAN) : désignation d'un blindage de l'article."""
    ordre: Mapped[int] = mapped_column(Integer, default=0)

    article: Mapped[Article] = relationship(back_populates="fonctions")
    definition: Mapped[DefinitionFonction] = relationship()
    points: Mapped[list[GabaritPoint]] = relationship(
        back_populates="gabarit", cascade="all, delete-orphan", order_by="GabaritPoint.ordre"
    )


class GabaritPoint(Trace, Base):
    """Point du modèle de fonctions d'un article. Deux points d'un article peuvent porter la même désignation (deux
    « + » d'une alimentation), comme EPLAN : ils se distinguent par leur rang (`ordre`)."""

    __tablename__ = "gabarit_point"

    gabarit_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("gabarit_fonction.id"))
    marquage: Mapped[str] = mapped_column(String(40))
    point_logique: Mapped[str] = mapped_column(String(40))
    nature: Mapped[str] = mapped_column(String(20))
    groupe: Mapped[str | None] = mapped_column(String(60))
    ordre: Mapped[int] = mapped_column(Integer, default=0)

    gabarit: Mapped[GabaritFonction] = relationship(back_populates="points")


class Symbole(Versionne, Trace, Base):
    __tablename__ = "symbole"
    __table_args__ = (UniqueConstraint("profil_id", "code"),)

    profil_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profil.id"))
    code: Mapped[str] = mapped_column(String(60))
    definition_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("definition_fonction.id"))
    nom: Mapped[dict] = mapped_column(default=dict)
    geometrie: Mapped[str] = mapped_column(Text)
    grille: Mapped[float] = mapped_column(Float, default=2.5)
    representation: Mapped[str] = mapped_column(String(20), default="multipolaire")
    """`multipolaire` (un trait par pôle) ou `unifilaire` (un seul trait), comme les deux bibliothèques
    de symboles d'EPLAN : une page de type `unifilaire` ne reçoit que des symboles unifilaires."""
    variantes: Mapped[list] = mapped_column(default=list)
    """Variantes admises telles que déclarées (lettres A à H, ou l'ancienne forme) ; `admises` les lit."""
    dessins: Mapped[dict] = mapped_column(default=dict)
    """Dessin propre à une variante (lettre → SVG déjà orienté), comme le graphique par variante d'EPLAN."""
    transformations: Mapped[dict] = mapped_column(default=dict)
    """Point de transformation propre à une variante (lettre → [x, y] en mm depuis son point d'insertion), comme
    la propriété « Transformationspunkt » d'EPLAN : le point qui reste en place quand on tourne ou retourne."""
    image_contacts: Mapped[str | None] = mapped_column(Text)
    """Variante « image des contacts » d'EPLAN : petit dessin SVG du contact, montré dans l'image des contacts."""
    ref_iec60617: Mapped[str | None] = mapped_column(String(20))
    origine: Mapped[str] = mapped_column(String(20), default="maison")
    attribution: Mapped[str | None] = mapped_column(Text)

    definition: Mapped[DefinitionFonction] = relationship()
    ports: Mapped[list[PortSymbole]] = relationship(
        back_populates="symbole", cascade="all, delete-orphan", order_by="PortSymbole.ordre"
    )

    @property
    def admises(self) -> tuple[str, ...]:
        """Variantes A à H que le symbole admet (`tableau.schemas.geometrie.variantes_admises`)."""
        from tableau.schemas.geometrie import variantes_admises

        return variantes_admises(self.variantes)

    def dessin(self, lettre: str) -> str | None:
        """Dessin propre à la variante, s'il y en a un."""
        return (self.dessins or {}).get(lettre)

    def transformation(self, lettre: str) -> tuple[float, float]:
        """Point de transformation de la variante, depuis son point d'insertion ; (0, 0) sans point déclaré."""
        p = (self.transformations or {}).get(lettre)
        return (float(p[0]), float(p[1])) if p else (0.0, 0.0)


class PortSymbole(Trace, Base):
    __tablename__ = "port_symbole"
    __table_args__ = (UniqueConstraint("symbole_id", "nom"),)

    symbole_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("symbole.id"))
    nom: Mapped[str] = mapped_column(String(40))
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)
    direction: Mapped[str] = mapped_column(String(10))
    point_logique: Mapped[str] = mapped_column(String(40))
    ordre: Mapped[int] = mapped_column(Integer, default=0)

    symbole: Mapped[Symbole] = relationship(back_populates="ports")


class Macro(Versionne, Trace, Base):
    """Macro de fenêtre, de symbole ou de page (EPLAN) : un extrait de projet du profil, copié à l'insertion.

    `contenu` est la macro telle que lue dans le profil (schéma `bibliotheque.schema.Macro`) :
    variables, jeux de valeurs, appareils et variantes de représentation. Une macro insérée est
    copiée : rien dans un projet ne la référence."""

    __tablename__ = "macro"
    __table_args__ = (UniqueConstraint("profil_id", "code"),)

    profil_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profil.id"))
    code: Mapped[str] = mapped_column(String(60))
    type: Mapped[str] = mapped_column(String(10))
    """`fenetre`, `symbole` ou `page`."""
    nom: Mapped[dict] = mapped_column(default=dict)
    description: Mapped[dict] = mapped_column(default=dict)
    contenu: Mapped[dict] = mapped_column(default=dict)

    def lire(self):
        """La macro, validée par le schéma de la bibliothèque."""
        from tableau.bibliotheque.schema import Macro as MacroLue

        return MacroLue.model_validate(self.contenu)


class EntreeDictionnaire(Trace, Base):
    """Entrée du dictionnaire de traduction du profil (Übersetzung d'EPLAN).

    `cle` est le texte source normalisé (`tableau.traduction.normaliser`) : c'est lui qui
    identifie l'entrée, pour que la casse et les espaces ne créent pas de doublon."""

    __tablename__ = "entree_dictionnaire"
    __table_args__ = (UniqueConstraint("profil_id", "langue", "cle", name="uq_entree_dictionnaire_cle"),)

    profil_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profil.id"))
    langue: Mapped[str] = mapped_column(String(10))
    """Langue du texte source."""
    cle: Mapped[str] = mapped_column(String(500))
    source: Mapped[str] = mapped_column(Text)
    textes: Mapped[dict] = mapped_column(default=dict)
    """Langue cible → texte traduit."""
    ne_pas_traduire: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    """Mot à ne pas traduire (« Nicht zu übersetzende Wörter » d'EPLAN)."""

    def entree(self):
        from tableau.traduction import Entree

        return Entree(self.langue, self.source, dict(self.textes), bool(self.ne_pas_traduire))
