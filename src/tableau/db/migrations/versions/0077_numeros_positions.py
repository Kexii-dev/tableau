"""Numéros de position enregistrés (lot V5-4), comme le dialogue « Positionsnummerierung » d'EPLAN : réglage de la
dernière numérotation (départ, pas, même numéro pour un même article, reprise par structure) et numéros attribués,
dans `projet.positions` (JSON ; vide : numéros calculés comme avant).

Révision : 0077
Précédente : 0071
Créée le : 2026-12-08 23:59:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0077'
down_revision = '0071'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')


def upgrade() -> None:
    with op.batch_alter_table('projet', schema=None) as batch_op:
        batch_op.add_column(sa.Column('positions', JSON, nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('projet', schema=None) as batch_op:
        batch_op.drop_column('positions')
