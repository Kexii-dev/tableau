"""Îlots d'une polyligne fermée du dessin libre : contours intérieurs (surface trouée), remplis en pair-impair
(une hachure pleine à îlots d'un DXF importé ; export SVG, PDF et HATCH du DXF à frontières intérieures).

Révision : 0051
Précédente : 0050
Créée le : 2026-11-20 18:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0051'
down_revision = '0050'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.add_column(sa.Column('ilots', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'),
                                      nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.drop_column('ilots')
