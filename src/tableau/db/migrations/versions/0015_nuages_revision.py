"""Affichage des nuages de révision du projet (Revisionswolken d'EPLAN)

Révision : 0015
Précédente : 0014
Créée le : 2026-11-13 22:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0015'
down_revision = '0014'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('projet', schema=None) as batch_op:
        batch_op.add_column(sa.Column('nuages_revision', sa.Boolean(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('projet', schema=None) as batch_op:
        batch_op.drop_column('nuages_revision')
