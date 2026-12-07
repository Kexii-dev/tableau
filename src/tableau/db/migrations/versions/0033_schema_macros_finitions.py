"""Schéma et macros, finitions comme EPLAN : lignes de liaison coudées (sommets intermédiaires), usage du bord de
macro (définissant ou référençant), macro tournée à l'insertion et insertion liée à une autre représentation de la
même macro (implantation d'une macro de schéma).

La double dérivation (symbole de liaison `double`) et les groupes de formats de la numérotation des liaisons
n'ont pas de colonne nouvelle (type libre du symbole de liaison, réglages du standard).

Révision : 0033
Précédente : 0032
Créée le : 2026-11-16 20:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0033'
down_revision = '0032'
branch_labels = None
depends_on = None

TYPE_JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')


def upgrade() -> None:
    with op.batch_alter_table('ligne_liaison', schema=None) as batch_op:
        batch_op.add_column(sa.Column('points', TYPE_JSON, nullable=True))
    with op.batch_alter_table('bord_macro', schema=None) as batch_op:
        batch_op.add_column(sa.Column('usage', sa.String(length=15), nullable=False, server_default='definissant'))
        batch_op.create_check_constraint('ck_bord_macro_usage', "usage IN ('definissant', 'referencant')")
    with op.batch_alter_table('insertion_macro', schema=None) as batch_op:
        batch_op.add_column(sa.Column('rotation', sa.Integer(), nullable=False, server_default='0'))
        batch_op.add_column(sa.Column('liee_a_id', sa.Uuid(), nullable=True))
        batch_op.create_foreign_key('fk_insertion_macro_liee_a', 'insertion_macro', ['liee_a_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    op.execute(sa.text("DELETE FROM symbole_liaison WHERE type = 'double'"))
    with op.batch_alter_table('insertion_macro', schema=None) as batch_op:
        batch_op.drop_constraint('fk_insertion_macro_liee_a', type_='foreignkey')
        batch_op.drop_column('liee_a_id')
        batch_op.drop_column('rotation')
    with op.batch_alter_table('bord_macro', schema=None) as batch_op:
        batch_op.drop_constraint('ck_bord_macro_usage', type_='check')
        batch_op.drop_column('usage')
    with op.batch_alter_table('ligne_liaison', schema=None) as batch_op:
        batch_op.drop_column('points')
