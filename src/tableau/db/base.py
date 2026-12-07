"""Base SQLAlchemy, types portables (PostgreSQL en service, SQLite pour les tests) et sessions."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, String, Uuid, create_engine, event
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

URL_PAR_DEFAUT = "sqlite:///tableau.db"

TypeJSON = JSON().with_variant(JSONB(), "postgresql")


def maintenant() -> datetime:
    return datetime.now(UTC)


def horodatage(t: datetime | None) -> str | None:
    """Horodatage ISO 8601 **avec fuseau** : SQLite rend les dates sans fuseau (écrites en UTC), PostgreSQL
    avec ; l'API les renvoie toujours avec leur décalage, l'éditeur les affiche en heure locale."""
    if t is None:
        return None
    return (t if t.tzinfo else t.replace(tzinfo=UTC)).isoformat()


class Base(DeclarativeBase):
    type_annotation_map = {dict: TypeJSON, list: TypeJSON, datetime: DateTime(timezone=True)}


class Trace:
    """Colonnes implicites de toute entité (modèle §0) : UUID et traçabilité."""

    __journal_exclus__: frozenset[str] = frozenset()

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    cree_le: Mapped[datetime] = mapped_column(default=maintenant)
    cree_par: Mapped[str] = mapped_column(String(120))
    modifie_le: Mapped[datetime] = mapped_column(default=maintenant)
    modifie_par: Mapped[str] = mapped_column(String(120))


def url_base() -> str:
    return os.environ.get("TABLEAU_DB_URL", URL_PAR_DEFAUT)


def creer_moteur(url: str | None = None, **options) -> Engine:
    """Sous SQLite, les clés étrangères sont activées à chaque connexion (`PRAGMA foreign_keys=ON`) : sans
    cela SQLite ignore les contraintes et les `ondelete`, que PostgreSQL applique. Les migrations Alembic
    ouvrent leur propre moteur (`migrations/env.py`), sans cet écouteur : les recréations de table en lot
    y exigent des clés étrangères désactivées.

    Sous SQLite toujours, un point de sauvegarde (`begin_nested`) ouvre d'abord la transaction quand le pilote
    `sqlite3` ne l'a pas encore fait : en mode « hérité », le pilote n'émet `BEGIN` qu'avant la première écriture,
    si bien qu'un point de sauvegarde ouvert après de simples lectures devenait la transaction elle-même — son
    `RELEASE` validait, et le `rollback` final ne défaisait plus rien (documentation SQLAlchemy, « Transactions
    with SQLite and the sqlite3 driver »). La documentation propose d'émettre `BEGIN` au début de **chaque**
    transaction ; on ne le fait qu'au premier point de sauvegarde : une transaction de lecture garderait sinon son
    verrou partagé jusqu'à sa fin, et toute écriture d'une autre session attendrait puis échouerait (« database is
    locked » : une lecture de l'API pendant un commit, une session de lecture restée ouverte)."""
    moteur = create_engine(url or url_base(), **options)
    if moteur.dialect.name == "sqlite":
        event.listen(moteur, "connect", _sqlite_cles_etrangeres)
        event.listen(moteur, "savepoint", _sqlite_savepoint)
    return moteur


def _sqlite_cles_etrangeres(connexion_dbapi, _enregistrement) -> None:
    curseur = connexion_dbapi.cursor()
    curseur.execute("PRAGMA foreign_keys=ON")
    curseur.close()


def _sqlite_savepoint(connexion, _nom) -> None:
    """Avant `SAVEPOINT` : `BEGIN` si le pilote n'a pas encore ouvert la transaction (seules des lectures avant)."""
    if not connexion.connection.dbapi_connection.in_transaction and not connexion._is_autocommit_isolation():
        connexion.exec_driver_sql("BEGIN")


class SessionTableau(Session):
    """`delete` sans autoflush : la cascade charge les collections de l'objet, et un autoflush à ce moment
    supprimerait déjà l'objet s'il vient d'être retiré de sa collection (`liste.remove(x)` puis `delete(x)` :
    le journal supprime les orphelins avant chaque flush, `tableau.db.journal._orphelins`), avant que
    `delete` ne le note à son tour — l'ORM le supprimerait alors deux fois.

    Des objets **nouveaux** en attente sont d'abord écrits (flush) : un enfant tout juste créé d'un parent qu'on
    supprime est alors vu par la cascade et emporté avec lui, au lieu d'être inséré après la suppression du parent
    (IntegrityError). Si ce flush a déjà supprimé l'objet (orphelin), il n'y a plus rien à faire."""

    def delete(self, instance: object) -> None:
        if self.new and self.autoflush and not self._flushing:  # pas depuis un écouteur de flush
            from sqlalchemy import inspect

            self.flush()
            etat = inspect(instance)
            if etat.deleted or etat.was_deleted:
                return
        with self.no_autoflush:
            super().delete(instance)


def fabrique_sessions(moteur: Engine) -> sessionmaker[Session]:
    return sessionmaker(moteur, class_=SessionTableau, expire_on_commit=False)


def ouvrir_session(fabrique: sessionmaker[Session], acteur: str) -> Session:
    """Toute écriture est attribuée à `acteur` (journal, cree_par, modifie_par).

    Quand la gestion des droits est active (au moins un administrateur déclaré), `acteur` doit
    être l'identifiant d'un utilisateur actif : ses droits, calculés à la première écriture, valent
    pour toute la session (`tableau.db.acces`)."""
    if not acteur:
        raise ValueError("un acteur est requis pour écrire")
    session = fabrique()
    session.info["acteur"] = acteur
    return session
