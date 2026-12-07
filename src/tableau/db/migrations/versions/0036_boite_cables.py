"""Boîte noire, comme EPLAN : appareil imbriqué dans la boîte noire d'un autre appareil (« Schachteln » : `-H1` posé
dans la boîte `-U1` devient `-U1-H1`) ; `appareil.imbrique_dans_id` vise l'appareil de la boîte.

Révision : 0036
Précédente : 0035
Créée le : 2026-11-17 14:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0036'
down_revision = '0035'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('appareil', schema=None) as batch_op:
        batch_op.add_column(sa.Column('imbrique_dans_id', sa.Uuid(), nullable=True))
        batch_op.create_foreign_key('fk_appareil_imbrique_dans', 'appareil', ['imbrique_dans_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    with op.batch_alter_table('appareil', schema=None) as batch_op:
        batch_op.drop_constraint('fk_appareil_imbrique_dans', type_='foreignkey')
        batch_op.drop_column('imbrique_dans_id')
