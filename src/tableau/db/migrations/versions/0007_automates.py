"""Automates (EPLAN) : adresse et mnémonique des points de connexion automate, voie dans le modèle de
fonctions des articles

Révision : 0007
Précédente : 0006
Créée le : 2026-11-13 09:09:27.103099
"""
import sqlalchemy as sa
from alembic import op

revision = '0007'
down_revision = '0006'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('fonction', schema=None) as batch_op:
        batch_op.add_column(sa.Column('adresse', sa.String(length=40), nullable=True))
        batch_op.add_column(sa.Column('mnemonique', sa.String(length=80), nullable=True))

    with op.batch_alter_table('gabarit_fonction', schema=None) as batch_op:
        batch_op.add_column(sa.Column('voie', sa.String(length=40), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('gabarit_fonction', schema=None) as batch_op:
        batch_op.drop_column('voie')

    with op.batch_alter_table('fonction', schema=None) as batch_op:
        batch_op.drop_column('mnemonique')
        batch_op.drop_column('adresse')
