"""Traduction et symboles, comme EPLAN : mot à ne pas traduire du dictionnaire, point de transformation propre à
une variante de symbole et variante « image des contacts ».

Révision : 0042
Précédente : 0041
Créée le : 2026-11-18 09:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0042'
down_revision = '0041'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')


def upgrade() -> None:
    with op.batch_alter_table('entree_dictionnaire', schema=None) as batch_op:
        batch_op.add_column(sa.Column('ne_pas_traduire', sa.Boolean(), nullable=False, server_default=sa.false()))
    with op.batch_alter_table('symbole', schema=None) as batch_op:
        batch_op.add_column(sa.Column('transformations', JSON, nullable=True))
        batch_op.add_column(sa.Column('image_contacts', sa.Text(), nullable=True))
    op.execute(sa.text("UPDATE symbole SET transformations = '{}' WHERE transformations IS NULL"))
    with op.batch_alter_table('symbole', schema=None) as batch_op:
        batch_op.alter_column('transformations', existing_type=JSON, nullable=False)


def downgrade() -> None:
    with op.batch_alter_table('symbole', schema=None) as batch_op:
        batch_op.drop_column('image_contacts')
        batch_op.drop_column('transformations')
    with op.batch_alter_table('entree_dictionnaire', schema=None) as batch_op:
        batch_op.drop_column('ne_pas_traduire')
