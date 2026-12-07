"""Symboles de liaison, comme EPLAN : représentation propre à chaque nœud (« Als Punkt darstellen », propriété du
symbole de liaison) ; `symbole_liaison.representation` vaut `point` ou `t`, vide : le réglage du projet
(`liaisons.noeuds` du standard).

Révision : 0037
Précédente : 0036
Créée le : 2026-11-17 18:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0037'
down_revision = '0036'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('symbole_liaison', schema=None) as batch_op:
        batch_op.add_column(sa.Column('representation', sa.String(length=5), nullable=True))
        batch_op.create_check_constraint('ck_liaison_representation', "representation IN ('point', 't')")


def downgrade() -> None:
    with op.batch_alter_table('symbole_liaison', schema=None) as batch_op:
        batch_op.drop_constraint('ck_liaison_representation', type_='check')
        batch_op.drop_column('representation')
