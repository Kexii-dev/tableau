"""Automates, compléments comme EPLAN : liaisons de bus entre ports de bus (topologie de bus, câble de bus)

Les autres compléments (maître, système de bus et sens d'un port, pôles d'un point multipolaire, carte CPU et
réglages hérités par la station) sont portés par les colonnes existantes (`fonction.proprietes`, points de
connexion) : pas de colonne nouvelle.

Révision : 0031
Précédente : 0030
Créée le : 2026-11-18 12:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0031'
down_revision = '0030'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')


def upgrade() -> None:
    op.create_table(
        'liaison_bus',
        sa.Column('projet_id', sa.Uuid(), nullable=False),
        sa.Column('port_a_id', sa.Uuid(), nullable=False),
        sa.Column('port_b_id', sa.Uuid(), nullable=False),
        sa.Column('cable_id', sa.Uuid(), nullable=True),
        sa.Column('proprietes', JSON, nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(['projet_id'], ['projet.id'], name='fk_liaison_bus_projet'),
        sa.ForeignKeyConstraint(['port_a_id'], ['fonction.id'], name='fk_liaison_bus_port_a', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['port_b_id'], ['fonction.id'], name='fk_liaison_bus_port_b', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['cable_id'], ['appareil.id'], name='fk_liaison_bus_cable', ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name='pk_liaison_bus'),
    )


def downgrade() -> None:
    op.drop_table('liaison_bus')
