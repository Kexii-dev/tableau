"""Pôles d'un jeu de barres pris par un appareil posé dessus (écart E-16-174 de la grille EPLAN) : comme l'adaptateur de
jeu de barres de Pro Panel, posé sur les barres qu'il raccorde (un disjoncteur 1P sur L1, un 2P sur L2-L3),
`placement_implantation.pole_debut` (1 : L1… 5 : PE) et `pole_nombre` (pôles consécutifs) ; vides : par défaut.

Révision : 0083
Précédente : 0082
Créée le : 2026-12-10 18:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0083'
down_revision = '0082'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('placement_implantation', schema=None) as batch_op:
        batch_op.add_column(sa.Column('pole_debut', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('pole_nombre', sa.Integer(), nullable=True))
        batch_op.create_check_constraint(
            'ck_placement_implantation_poles',
            "(pole_debut IS NULL AND pole_nombre IS NULL) OR (pole_debut >= 1 AND pole_nombre >= 1 "
            "AND pole_debut + pole_nombre <= 6)")


def downgrade() -> None:
    with op.batch_alter_table('placement_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_placement_implantation_poles', type_='check')
        batch_op.drop_column('pole_nombre')
        batch_op.drop_column('pole_debut')
