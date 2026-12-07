"""Migrations Alembic de bout en bout, sur une base à part (les autres tests partagent une base migrée une fois,
`conftest.py`) : montée depuis une base vide jusqu'à la dernière révision, structure conforme aux modèles,
descente jusqu'à la base vide, puis remontée (SQLite et PostgreSQL)."""

from __future__ import annotations

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text

from tableau.db import bibliotheque, messages, modeles, projets, schemas  # noqa: F401  (toutes les tables)
from tableau.db.base import Base, creer_moteur
from tableau.db.migrer import config_alembic, migrer

from .conftest import _urls, url_pg_worker


@pytest.fixture(params=_urls())
def url_vierge(request, tmp_path):
    if request.param == "sqlite":
        return f"sqlite:///{tmp_path / 'migrations.db'}"
    url = url_pg_worker("migrations")
    moteur = creer_moteur(url)
    with moteur.begin() as cx:
        cx.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    moteur.dispose()
    return url


def _tables(url) -> set[str]:
    moteur = creer_moteur(url)
    try:
        return set(inspect(moteur).get_table_names()) - {"alembic_version"}
    finally:
        moteur.dispose()


def _revision(url) -> str | None:
    moteur = creer_moteur(url)
    try:
        with moteur.connect() as cx:
            return MigrationContext.configure(cx).get_current_revision()
    finally:
        moteur.dispose()


def test_montee_descente_remontee(url_vierge):
    cfg = config_alembic(url_vierge)
    tete = ScriptDirectory.from_config(cfg).get_current_head()
    assert _tables(url_vierge) == set()

    migrer(url_vierge)
    assert _revision(url_vierge) == tete
    assert _tables(url_vierge) == set(Base.metadata.tables)

    command.downgrade(cfg, "base")
    assert _revision(url_vierge) is None
    assert _tables(url_vierge) == set(), "la descente complète ne laisse aucune table"

    migrer(url_vierge)
    assert _revision(url_vierge) == tete
    assert _tables(url_vierge) == set(Base.metadata.tables)


def test_structure_conforme_aux_modeles(url_vierge):
    """Après la montée, les colonnes de chaque table sont celles des modèles."""
    migrer(url_vierge)
    moteur = creer_moteur(url_vierge)
    try:
        insp = inspect(moteur)
        for nom, table in Base.metadata.tables.items():
            assert {c["name"] for c in insp.get_columns(nom)} == set(table.columns.keys()), nom
        with moteur.connect() as cx:
            ecarts = [e for e in compare_metadata(MigrationContext.configure(cx), Base.metadata)
                      if e[0] in ("add_table", "remove_table", "add_column", "remove_column")]
        assert ecarts == []
    finally:
        moteur.dispose()
