"""Traduction à la saisie, réglage de projet (« Bei Eingabe übersetzen » d'EPLAN) : vide, le réglage du standard.

Révision : 0050
Précédente : 0049
Créée le : 2026-11-20 14:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0050'
down_revision = '0049'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('projet', schema=None) as batch_op:
        batch_op.add_column(sa.Column('traduction_saisie', sa.Boolean(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('projet', schema=None) as batch_op:
        batch_op.drop_column('traduction_saisie')
