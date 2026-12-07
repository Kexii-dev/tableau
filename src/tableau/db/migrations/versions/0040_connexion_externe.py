"""Câbles et appareils, comme EPLAN : type de représentation « externe » d'une connexion, posé sur son point de
définition de liaison (`definition_liaison.externe` : la connexion sort de la liste de liaisons, du navigateur des
connexions et des contrôles, et reste dans le bornier).

Révision : 0040
Précédente : 0039
Créée le : 2026-11-17 23:30:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0040'
down_revision = '0039'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('definition_liaison', schema=None) as batch_op:
        batch_op.add_column(sa.Column('externe', sa.Boolean(), nullable=True))
    op.execute(sa.text("UPDATE definition_liaison SET externe = false WHERE externe IS NULL"))
    with op.batch_alter_table('definition_liaison', schema=None) as batch_op:
        batch_op.alter_column('externe', existing_type=sa.Boolean(), nullable=False)


def downgrade() -> None:
    with op.batch_alter_table('definition_liaison', schema=None) as batch_op:
        batch_op.drop_column('externe')
