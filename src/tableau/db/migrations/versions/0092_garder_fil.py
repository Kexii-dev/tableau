"""Garder un fil (E-08-048) : une liaison dessinée entre deux bornes d'un même bornier reste une liaison à câbler au lieu
de devenir d'office un pont ou une liaison directe, par la propriété `definition_liaison.garder_fil` du point de
définition de liaison (comme `inverse`). Faux pour tous les points existants : rien ne change.

Révision : 0092
Précédente : 0091
Créée le : 2026-12-11 10:55:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0092'
down_revision = '0091'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('definition_liaison', schema=None) as batch_op:
        batch_op.add_column(sa.Column('garder_fil', sa.Boolean(), nullable=True))
    op.execute(sa.text("UPDATE definition_liaison SET garder_fil = false WHERE garder_fil IS NULL"))
    with op.batch_alter_table('definition_liaison', schema=None) as batch_op:
        batch_op.alter_column('garder_fil', existing_type=sa.Boolean(), nullable=False)


def downgrade() -> None:
    with op.batch_alter_table('definition_liaison', schema=None) as batch_op:
        batch_op.drop_column('garder_fil')
