"""Flèches d'une ligne ou d'une polyligne ouverte du dessin libre (lot V6-3), comme les flèches de début et de fin de
la ligne d'EPLAN : `objet_graphique.fleches` (`debut`, `fin`, `deux` ; vide : aucune).

Révision : 0080
Précédente : 0077
Créée le : 2026-12-09 01:30:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0080'
down_revision = '0077'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.add_column(sa.Column('fleches', sa.String(length=10), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.drop_column('fleches')
