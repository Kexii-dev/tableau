"""Variantes de symbole A à H nommées, comme EPLAN : dessin propre à une variante

La variante d'un symbole placé n'est pas stockée : elle se lit de (rotation, miroir), déjà en base.

Révision : 0018
Précédente : 0017
Créée le : 2026-11-15 14:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0018'
down_revision = '0017'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('symbole', schema=None) as batch_op:
        batch_op.add_column(sa.Column('dessins', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'),
                                      nullable=True))
    op.execute(sa.text("UPDATE symbole SET dessins = '{}' WHERE dessins IS NULL"))
    with op.batch_alter_table('symbole', schema=None) as batch_op:
        batch_op.alter_column('dessins', existing_type=sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'),
                              nullable=False)


def downgrade() -> None:
    with op.batch_alter_table('symbole', schema=None) as batch_op:
        batch_op.drop_column('dessins')
