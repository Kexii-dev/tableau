from alembic import context
from sqlalchemy import engine_from_config, pool

from tableau.db import bibliotheque, messages, modeles, projets, schemas  # noqa: F401
from tableau.db.base import Base, url_base

config = context.config
url = config.get_main_option("sqlalchemy.url") or url_base()


def run_migrations_offline() -> None:
    context.configure(url=url, target_metadata=Base.metadata, literal_binds=True, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = config.attributes.get("connection")
    if connectable is None:
        moteur = engine_from_config({"sqlalchemy.url": url}, prefix="sqlalchemy.", poolclass=pool.NullPool)
        with moteur.connect() as connexion:
            _executer(connexion)
    else:
        _executer(connectable)


def _executer(connexion) -> None:
    if connexion.dialect.name == "sqlite":
        # Les recréations de table en lot (render_as_batch) supposent des clés étrangères désactivées ;
        # le PRAGMA est sans effet dans une transaction, d'où sa place avant `begin_transaction`.
        connexion.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connexion.commit()
    context.configure(connection=connexion, target_metadata=Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
