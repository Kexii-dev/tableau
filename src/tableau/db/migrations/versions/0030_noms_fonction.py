"""Nom multilingue d'une fonction du modèle de fonctions d'un article (`gabarit_fonction.noms`) : l'interface
l'affiche dans sa langue ; `nom` reste l'identifiant (le premier texte)

Révision : 0030
Précédente : 0029
Créée le : 2026-11-17 09:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0030'
down_revision = '0029'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')


def upgrade() -> None:
    with op.batch_alter_table('gabarit_fonction', schema=None) as batch_op:
        batch_op.add_column(sa.Column('noms', JSON, nullable=False, server_default='{}'))


def downgrade() -> None:
    with op.batch_alter_table('gabarit_fonction', schema=None) as batch_op:
        batch_op.drop_column('noms')
