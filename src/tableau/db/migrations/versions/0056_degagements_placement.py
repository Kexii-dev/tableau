"""Dégagements de montage propres à un appareil placé en implantation (`placement_implantation.degagements`) : ils
remplacent ceux de l'article, comme la propriété « Einbauabstand » d'un placement d'EPLAN (reprise de l'article).

Révision : 0056
Précédente : 0052
Créée le : 2026-12-08 12:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0056'
down_revision = '0057'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('placement_implantation', schema=None) as batch_op:
        batch_op.add_column(sa.Column('degagements', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'),
                                      nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('placement_implantation', schema=None) as batch_op:
        batch_op.drop_column('degagements')
