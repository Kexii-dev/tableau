"""Pro Panel, étape 3 : gabarit de perçage des articles (Bohrbild d'EPLAN Pro Panel), colonne `article.percage` ;
les usinages des pièces se calculent à la demande depuis l'implantation (rien d'autre à mémoriser)

Révision : 0027
Précédente : 0026
Créée le : 2026-11-17 09:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0027'
down_revision = '0026'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')


def upgrade() -> None:
    with op.batch_alter_table('article', schema=None) as batch_op:
        batch_op.add_column(sa.Column('percage', JSON, nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('article', schema=None) as batch_op:
        batch_op.drop_column('percage')
