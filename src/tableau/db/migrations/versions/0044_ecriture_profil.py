"""Écriture dans le profil depuis l'éditeur, comme EPLAN (macro créée écrite dans la bibliothèque de macros, article de
câble confectionné dans la base d'articles) : dossier du profil sur disque, retenu au chargement.

Révision : 0044
Précédente : 0043
Créée le : 2026-11-18 18:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0044'
down_revision = '0043'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('profil', schema=None) as batch_op:
        batch_op.add_column(sa.Column('dossier', sa.String(length=1000), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('profil', schema=None) as batch_op:
        batch_op.drop_column('dossier')
