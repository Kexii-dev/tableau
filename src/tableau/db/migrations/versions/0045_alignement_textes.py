"""Alignement des textes du dessin libre, comme l'alignement des textes d'EPLAN (gauche, centre, droite) : un texte ou
une note s'aligne sur son point d'ancrage ; le miroir d'une macro l'inverse (gauche ↔ droite).

Révision : 0045
Précédente : 0044
Créée le : 2026-11-18 21:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0045'
down_revision = '0044'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.add_column(sa.Column('alignement', sa.String(length=10), nullable=True))
        batch_op.create_check_constraint('ck_objet_graphique_alignement',
                                         "alignement IS NULL OR alignement IN ('centre', 'droite')")


def downgrade() -> None:
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_graphique_alignement', type_='check')
        batch_op.drop_column('alignement')
