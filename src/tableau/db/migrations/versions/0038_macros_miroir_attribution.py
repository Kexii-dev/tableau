"""Macros, comme EPLAN : macro retournée (miroir) à l'insertion, gardée pour la mise à jour
(`insertion_macro.miroir`) ; affectation manuelle d'objets à un bord de macro (« Manuelle Objektzuordnung » du
Makrokasten : `bord_macro.attribution_manuelle` et la liste `bord_macro.objets`, table et identifiant de chaque
objet affecté).

Révision : 0038
Précédente : 0037
Créée le : 2026-11-17 22:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0038'
down_revision = '0037'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')


def upgrade() -> None:
    with op.batch_alter_table('insertion_macro', schema=None) as batch_op:
        batch_op.add_column(sa.Column('miroir', sa.Boolean(), nullable=False, server_default=sa.false()))
    with op.batch_alter_table('bord_macro', schema=None) as batch_op:
        batch_op.add_column(sa.Column('attribution_manuelle', sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column('objets', JSON, nullable=False, server_default='[]'))


def downgrade() -> None:
    with op.batch_alter_table('bord_macro', schema=None) as batch_op:
        batch_op.drop_column('objets')
        batch_op.drop_column('attribution_manuelle')
    with op.batch_alter_table('insertion_macro', schema=None) as batch_op:
        batch_op.drop_column('miroir')
