"""Migrations Alembic, appelables depuis le code et la ligne de commande."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from alembic.util.exc import CommandError
from sqlalchemy import inspect
from sqlalchemy.engine import Engine

DOSSIER = Path(__file__).parent / "migrations"


def config_alembic(url: str) -> Config:
    cfg = Config()
    cfg.set_main_option("script_location", str(DOSSIER))
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg


def migrer(url: str, cible: str = "head") -> None:
    command.upgrade(config_alembic(url), cible)


def generer(url: str, message: str) -> None:
    command.revision(config_alembic(url), message=message, autogenerate=True)


class BaseNonAJour(Exception):
    """La base a des tables mais n'est pas à la dernière révision des migrations (ou n'en porte aucune) :
    `plus_recente` quand sa révision est inconnue du programme (base migrée par une version plus récente)."""

    def __init__(self, actuelle: str | None, tete: str, plus_recente: bool = False):
        super().__init__(f"révision {actuelle or 'aucune'}, attendue {tete}")
        self.actuelle, self.tete, self.plus_recente = actuelle, tete, plus_recente


@lru_cache(maxsize=1)
def _scripts() -> ScriptDirectory:
    return ScriptDirectory.from_config(config_alembic("sqlite://"))


def revision_tete() -> str:
    return _scripts().get_current_head()


def verifier_revision(moteur: Engine) -> None:
    """Refuse (`BaseNonAJour`) une base qui n'est pas à la dernière révision, sans rien migrer : sans quoi chaque
    requête échoue plus loin sur une colonne absente (« no such column »). Une base sans aucune table (neuve)
    passe : son cas reste celui des tables absentes (`cli.base_non_migree`)."""
    with moteur.connect() as cx:
        tables = set(inspect(cx).get_table_names())
        if not tables - {"alembic_version"}:
            return
        actuelle = MigrationContext.configure(cx).get_current_revision()
    tete = revision_tete()
    if actuelle == tete:
        return
    try:
        connue = actuelle is None or _scripts().get_revision(actuelle) is not None
    except CommandError:
        connue = False
    raise BaseNonAJour(actuelle, tete, plus_recente=not connue)
