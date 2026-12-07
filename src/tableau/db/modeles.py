"""Tables du lot 1 : organisation, profil, versions du standard, registre des noms, journal,
utilisateurs, rôles et verrous.

Le contenu d'une version du standard est stocké tel quel (JSON validé par le
schéma) avec son empreinte : une version publiée est figée.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, Enum, ForeignKey, Index, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from tableau.db.base import Base, Trace, maintenant

if TYPE_CHECKING:
    from tableau.db.projets import Projet


def _enum(cls: type[StrEnum], nom: str) -> Enum:
    return Enum(cls, name=nom, native_enum=False, values_callable=lambda e: [m.value for m in e], length=20)


class StatutVersion(StrEnum):
    BROUILLON = "brouillon"
    PUBLIE = "publie"
    RETIRE = "retire"


class Organisation(Trace, Base):
    __tablename__ = "organisation"

    nom: Mapped[str] = mapped_column(String(200), unique=True)
    langues: Mapped[list] = mapped_column(default=list)
    langue_defaut: Mapped[str] = mapped_column(String(10))

    equipes: Mapped[list[Equipe]] = relationship(back_populates="organisation", cascade="all, delete-orphan")
    profils: Mapped[list[Profil]] = relationship(back_populates="organisation")


class Equipe(Trace, Base):
    __tablename__ = "equipe"
    __table_args__ = (UniqueConstraint("organisation_id", "nom"),)

    organisation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organisation.id"))
    nom: Mapped[str] = mapped_column(String(200))

    organisation: Mapped[Organisation] = relationship(back_populates="equipes")


class Profil(Trace, Base):
    __tablename__ = "profil"

    organisation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organisation.id"))
    code: Mapped[str] = mapped_column(String(60), unique=True)
    nom: Mapped[str] = mapped_column(String(200))
    version_active_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("version_standard.id", use_alter=True, name="fk_profil_version_active")
    )
    dossier: Mapped[str | None] = mapped_column(String(1000))
    """Dossier du profil sur disque, retenu au chargement (`tableau profil charger`) : là où l'éditeur écrit les
    macros créées et les articles de câble confectionné (comme EPLAN écrit dans la bibliothèque de macros et la base
    d'articles), avant de recharger la bibliothèque. Vide : profil en lecture seule pour l'éditeur."""

    organisation: Mapped[Organisation] = relationship(back_populates="profils")
    versions: Mapped[list[VersionStandard]] = relationship(
        back_populates="profil", foreign_keys="VersionStandard.profil_id"
    )
    version_active: Mapped[VersionStandard | None] = relationship(
        foreign_keys=[version_active_id], post_update=True
    )


class VersionStandard(Trace, Base):
    __tablename__ = "version_standard"
    __table_args__ = (UniqueConstraint("profil_id", "numero"),)
    __journal_exclus__ = frozenset({"contenu"})
    __figeage__ = ("statut", {"brouillon"}, {"contenu", "empreinte", "numero", "profil_id"})

    profil_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profil.id"))
    numero: Mapped[str] = mapped_column(String(40))
    statut: Mapped[StatutVersion] = mapped_column(_enum(StatutVersion, "statut_version"), default=StatutVersion.BROUILLON)
    contenu: Mapped[dict] = mapped_column()
    empreinte: Mapped[str] = mapped_column(String(64))
    publie_le: Mapped[datetime | None] = mapped_column()
    publie_par: Mapped[str | None] = mapped_column(String(120))
    notes: Mapped[str | None] = mapped_column(Text)

    profil: Mapped[Profil] = relationship(back_populates="versions", foreign_keys=[profil_id])


class Utilisateur(Trace, Base):
    """Utilisateur connu de la base : c'est lui qui devient l'acteur d'une session.

    `identifiant` est ce que la ligne de commande et l'API reçoivent en `--acteur` ; `initiales`
    sert aux visas de révision (EPLAN signe un visa des initiales de l'utilisateur).

    `mot_de_passe` est le **hachage** scrypt (sel et paramètres compris, `tableau.db.connexions`),
    jamais le mot de passe ; il est hors du journal (seul le fait qu'il change y est inscrit).

    `oidc_emetteur` et `oidc_sujet` : compte du fournisseur d'identité OpenID Connect lié à l'utilisateur
    (`iss` et `sub` du jeton d'identité, seul couple stable et unique selon OIDC Core § 5.7), posé à la première
    connexion OIDC (`tableau.oidc.utilisateur_pour`) ; les connexions suivantes le retrouvent par ce couple."""

    __tablename__ = "utilisateur"
    __journal_exclus__ = frozenset({"mot_de_passe"})
    __table_args__ = (UniqueConstraint("oidc_emetteur", "oidc_sujet", name="uq_utilisateur_oidc"),)

    identifiant: Mapped[str] = mapped_column(String(120), unique=True)
    nom: Mapped[str] = mapped_column(String(200))
    initiales: Mapped[str | None] = mapped_column(String(10))
    courriel: Mapped[str | None] = mapped_column(String(200))
    actif: Mapped[bool] = mapped_column(Boolean, default=True)
    notes: Mapped[str | None] = mapped_column(Text)
    mot_de_passe: Mapped[str | None] = mapped_column(String(255))
    """Hachage `scrypt$n$r$p$sel$empreinte` ; sans hachage, l'utilisateur ne peut pas se connecter."""
    oidc_emetteur: Mapped[str | None] = mapped_column(String(500))
    oidc_sujet: Mapped[str | None] = mapped_column(String(255))

    affectations: Mapped[list[AffectationRole]] = relationship(
        back_populates="utilisateur", cascade="all, delete-orphan"
    )

    @property
    def roles(self) -> list[Role]:
        return sorted((a.role for a in self.affectations), key=lambda r: r.code)

    @property
    def droits(self) -> frozenset[str]:
        """Droits **pour tout** : ceux des rôles affectés sans portée. Un rôle donné pour un projet ou
        une structure ne vaut que là (`tableau.db.acces`)."""
        return frozenset().union(*(frozenset(a.role.droits) for a in self.affectations if a.globale))


class Role(Trace, Base):
    """Ensemble de droits, comme un groupe d'utilisateurs d'EPLAN. `droits` : codes du catalogue
    `tableau.droits`."""

    __tablename__ = "role"

    code: Mapped[str] = mapped_column(String(60), unique=True)
    nom: Mapped[str] = mapped_column(String(200))
    droits: Mapped[list] = mapped_column(default=list)
    notes: Mapped[str | None] = mapped_column(Text)

    affectations: Mapped[list[AffectationRole]] = relationship(
        back_populates="role", cascade="all, delete-orphan"
    )


class AffectationRole(Trace, Base):
    """Appartenance d'un utilisateur à un rôle (entité tracée : le journal la garde), **pour tout**, pour
    un **projet** (`projet_id`) ou pour un **repère de structure** d'un projet (`structure`, `=A1`,
    `=A1+S01` : la structure et ses niveaux inférieurs). Une affectation sans projet vaut pour tout,
    comme toutes celles d'avant la migration 0034."""

    __tablename__ = "affectation_role"
    __table_args__ = (
        UniqueConstraint("utilisateur_id", "role_id", "projet_id", "structure", name="uq_affectation_role"),
        CheckConstraint("structure IS NULL OR projet_id IS NOT NULL", name="ck_affectation_role_structure"),
    )

    utilisateur_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("utilisateur.id", ondelete="CASCADE"))
    role_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("role.id", ondelete="CASCADE"))
    projet_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("projet.id", ondelete="CASCADE"))
    """Projet de la portée ; vide : le rôle vaut pour tout."""
    structure: Mapped[str | None] = mapped_column(String(200))
    """Repère de structure du projet (`=A1`, `=A1+S01`) ; vide : tout le projet."""

    utilisateur: Mapped[Utilisateur] = relationship(back_populates="affectations")
    role: Mapped[Role] = relationship(back_populates="affectations")
    projet: Mapped[Projet | None] = relationship()

    @property
    def globale(self) -> bool:
        return self.projet_id is None and self.projet is None


class Verrou(Base):
    """Verrou d'écriture sur un projet, une page ou un appareil (EPLAN verrouille ce qui est ouvert en écriture).

    Hors du journal et hors de `Trace` : prendre et rendre un verrou n'est pas une modification du
    projet, et un verrou se prend aussi depuis une session de lecture (l'éditeur, avant d'écrire).
    Un verrou **expiré** est repris sans rien forcer : c'est la reprise d'un verrou abandonné
    (poste éteint), équivalente à la suppression du fichier de verrouillage d'EPLAN.
    """

    __tablename__ = "verrou"
    __table_args__ = (UniqueConstraint("portee", "cible_id", name="uq_verrou_cible"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    portee: Mapped[str] = mapped_column(String(20))
    """`projet`, `page` ou `appareil` (bornier, câble, fiche compris)."""
    cible_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    projet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projet.id", ondelete="CASCADE"))
    """Projet concerné (le projet lui-même, ou celui de la page) : pour lister les verrous d'un projet."""
    detenteur: Mapped[str] = mapped_column(String(120))
    pris_le: Mapped[datetime] = mapped_column(default=maintenant)
    expire_le: Mapped[datetime] = mapped_column()
    note: Mapped[str | None] = mapped_column(Text)


class Evenement(Base):
    """Événement du travail à plusieurs en attente de relais, avec **SQLite** (`tableau.db.evenements`) : chaque commit
    y inscrit, dans sa transaction, ce qu'il signale (comme le `NOTIFY` de PostgreSQL), et le processus de l'API le
    relève pour ses abonnés. Une commande `tableau` lancée à côté de l'API est ainsi signalée elle aussi.

    Hors du journal et hors de `Trace` : c'est une file, purgée au fil des commits (`RETENTION`)."""

    __tablename__ = "evenement"
    __table_args__ = (Index("ix_evenement_horodatage", "horodatage"), {"sqlite_autoincrement": True})

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    """Croissant (AUTOINCREMENT) : le relevé reprend après le dernier lu, même après une purge."""
    horodatage: Mapped[datetime] = mapped_column(default=maintenant)
    origine: Mapped[str] = mapped_column(String(32))
    """Processus qui a écrit (`evenements.PROCESSUS`) : il ne se relaie pas lui-même."""
    charge: Mapped[str] = mapped_column(Text)
    """L'événement en JSON, comme la charge utile d'un `NOTIFY`."""


class SessionConnexion(Base):
    """Session ouverte par `POST /connexion` : le jeton reste chez le client, la base n'en garde que
    l'empreinte SHA-256 (un vol de la base ne donne aucun jeton utilisable).

    Hors du journal et hors de `Trace`, comme `Verrou` : se connecter n'est pas modifier la base."""

    __tablename__ = "session_connexion"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    utilisateur_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("utilisateur.id", ondelete="CASCADE"))
    empreinte: Mapped[str] = mapped_column(String(64), unique=True)
    cree_le: Mapped[datetime] = mapped_column(default=maintenant)
    expire_le: Mapped[datetime] = mapped_column()
    dernier_usage_le: Mapped[datetime] = mapped_column(default=maintenant)
    adresse: Mapped[str | None] = mapped_column(String(100))
    """Adresse du client à l'ouverture (information, pour `tableau session lister`)."""

    utilisateur: Mapped[Utilisateur] = relationship()


class OperationAnnulation(Base):
    """Une modification annulable de l'éditeur (Annuler / Rétablir d'EPLAN), par projet et par utilisateur
    (`tableau.db.annulation`) : ce qu'une requête d'écriture a changé, objet par objet, état avant et après (toutes
    les colonnes). Annuler remet l'état avant ; rétablir, l'état après ; un objet changé depuis par un autre est un
    conflit (rien n'est fait). La pile est bornée (`annulation.PROFONDEUR`).

    Hors du journal et hors de `Trace`, comme `Verrou` : c'est un état de l'éditeur, pas une donnée du projet ;
    l'annulation elle-même passe par le journal, les droits et les verrous comme toute écriture."""

    __tablename__ = "operation_annulation"
    __table_args__ = (Index("ix_operation_annulation_pile", "projet_id", "acteur", "sequence"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    projet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projet.id", ondelete="CASCADE"))
    acteur: Mapped[str] = mapped_column(String(120))
    sequence: Mapped[int] = mapped_column(Integer)
    """Rang dans la pile de l'acteur pour ce projet (croissant)."""
    etat: Mapped[str] = mapped_column(String(10), default="faite")
    """`faite` (à annuler) ou `annulee` (à rétablir)."""
    libelle: Mapped[dict] = mapped_column(default=dict)
    """`cle` (verbe : deplacer, ajouter, coller…), `objet` (repère), `type` (type d'objet), `n` (nombre d'objets)."""
    page_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    """Page touchée (l'éditeur y retourne pour montrer ce qui est annulé) ; sans clé étrangère : la page peut avoir été
    supprimée par l'opération même."""
    groupe: Mapped[str | None] = mapped_column(String(64))
    """Écritures successives d'un même geste (supprimer ou déplacer plusieurs objets, couper) : une seule opération."""
    client: Mapped[str | None] = mapped_column(String(64))
    changements: Mapped[list] = mapped_column(default=list)
    """`[{"entite", "id", "avant", "apres"}]` : colonnes de l'objet avant et après (`null` : absent)."""
    horodatage: Mapped[datetime] = mapped_column(default=maintenant)


class Journal(Base):
    """Audit transverse : qui, quoi, quand, avant et après."""

    __tablename__ = "journal"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    acteur: Mapped[str] = mapped_column(String(120))
    action: Mapped[str] = mapped_column(String(20))
    entite: Mapped[str] = mapped_column(String(60))
    entite_id: Mapped[str] = mapped_column(String(36))
    avant: Mapped[dict | None] = mapped_column()
    apres: Mapped[dict | None] = mapped_column()
    horodatage: Mapped[datetime] = mapped_column(default=maintenant)
    raison: Mapped[str | None] = mapped_column(Text)
