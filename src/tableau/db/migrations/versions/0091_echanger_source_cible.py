"""Échanger source et cible d'une connexion (E-06-008), comme la propriété « Quelle und Ziel vertauschen »
(CONNECTION_SWAP_SRC_DEST) d'EPLAN posée sur le point de définition de liaison : `definition_liaison.inverse`. Faux
pour tous les points existants : le sens des connexions ne change pas.

Révision : 0091
Précédente : 0090
Créée le : 2026-12-11 09:05:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0091'
down_revision = '0090'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('definition_liaison', schema=None) as batch_op:
        batch_op.add_column(sa.Column('inverse', sa.Boolean(), nullable=True))
    op.execute(sa.text("UPDATE definition_liaison SET inverse = false WHERE inverse IS NULL"))
    with op.batch_alter_table('definition_liaison', schema=None) as batch_op:
        batch_op.alter_column('inverse', existing_type=sa.Boolean(), nullable=False)


def downgrade() -> None:
    with op.batch_alter_table('definition_liaison', schema=None) as batch_op:
        batch_op.drop_column('inverse')
