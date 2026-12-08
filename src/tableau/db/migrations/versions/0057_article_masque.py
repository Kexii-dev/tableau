"""Gestion des articles, comme EPLAN : article masqué (`masques` de `articles/atelier.yaml`, ou retiré des fichiers
mais encore employé par un projet), gardé pour les projets mais plus proposé à la sélection.

Révision : 0057
Précédente : 0052
Créée le : 2026-12-08 09:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0057'
down_revision = '0052'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('article', schema=None) as batch_op:
        batch_op.add_column(sa.Column('masque', sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    with op.batch_alter_table('article', schema=None) as batch_op:
        batch_op.drop_column('masque')
