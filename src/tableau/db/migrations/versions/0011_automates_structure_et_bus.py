"""Automates : structure de la carte (station ou CPU, châssis, emplacement) et bus de terrain (nom du bus,
adresse de station sur un point de connexion automate de type bus)

La station reprend le réglage `automate` gardé jusqu'ici dans les propriétés de la boîte d'automate.

Révision : 0011
Précédente : 0010
Créée le : 2026-11-13 14:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0011'
down_revision = '0010'
branch_labels = None
depends_on = None

TYPE_JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')


def _fonction() -> sa.Table:
    """Les colonnes de `fonction` que la reprise des données lit et écrit."""
    return sa.Table(
        'fonction', sa.MetaData(),
        sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('proprietes', TYPE_JSON),
        sa.Column('station', sa.String(length=60)),
    )


def upgrade() -> None:
    with op.batch_alter_table('fonction', schema=None) as batch_op:
        batch_op.add_column(sa.Column('station', sa.String(length=60), nullable=True))
        batch_op.add_column(sa.Column('chassis', sa.String(length=40), nullable=True))
        batch_op.add_column(sa.Column('emplacement', sa.String(length=40), nullable=True))
        batch_op.add_column(sa.Column('bus', sa.String(length=60), nullable=True))
        batch_op.add_column(sa.Column('adresse_station', sa.String(length=40), nullable=True))

    # Reprise : le réglage `automate` des boîtes d'automate devient la station de la carte.
    f = _fonction()
    lien = op.get_bind()
    for ident, proprietes in lien.execute(sa.select(f.c.id, f.c.proprietes)).all():
        if not isinstance(proprietes, dict) or not proprietes.get("automate"):
            continue
        reste = {k: v for k, v in proprietes.items() if k != "automate"}
        lien.execute(f.update().where(f.c.id == ident).values(station=str(proprietes["automate"]), proprietes=reste))


def downgrade() -> None:
    f = _fonction()
    lien = op.get_bind()
    for ident, proprietes, station in lien.execute(sa.select(f.c.id, f.c.proprietes, f.c.station)).all():
        if not station:
            continue
        reste = {**(proprietes if isinstance(proprietes, dict) else {}), "automate": station}
        lien.execute(f.update().where(f.c.id == ident).values(proprietes=reste))

    with op.batch_alter_table('fonction', schema=None) as batch_op:
        batch_op.drop_column('adresse_station')
        batch_op.drop_column('bus')
        batch_op.drop_column('emplacement')
        batch_op.drop_column('chassis')
        batch_op.drop_column('station')
