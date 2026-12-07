"""Droits par projet et par structure : une affectation de rôle porte, au besoin, un projet et un repère
de structure de ce projet. Les affectations existantes n'en ont pas : elles valent pour tout.

Révision : 0034
Précédente : 0033
Créée le : 2026-11-16 22:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0034'
down_revision = '0033'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('affectation_role', schema=None) as batch_op:
        batch_op.drop_constraint('uq_affectation_role', type_='unique')
        batch_op.add_column(sa.Column('projet_id', sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column('structure', sa.String(length=200), nullable=True))
        batch_op.create_foreign_key('fk_affectation_role_projet', 'projet', ['projet_id'], ['id'], ondelete='CASCADE')
        batch_op.create_unique_constraint('uq_affectation_role', ['utilisateur_id', 'role_id', 'projet_id', 'structure'])
        batch_op.create_check_constraint('ck_affectation_role_structure', 'structure IS NULL OR projet_id IS NOT NULL')


def downgrade() -> None:
    # Une affectation limitée à un projet ou à une structure n'a pas d'équivalent avant 0034 : elle est retirée
    # (la remonter « pour tout » élargirait les droits).
    op.execute(sa.text("DELETE FROM affectation_role WHERE projet_id IS NOT NULL"))
    with op.batch_alter_table('affectation_role', schema=None) as batch_op:
        batch_op.drop_constraint('ck_affectation_role_structure', type_='check')
        batch_op.drop_constraint('uq_affectation_role', type_='unique')
        batch_op.drop_constraint('fk_affectation_role_projet', type_='foreignkey')
        batch_op.drop_column('structure')
        batch_op.drop_column('projet_id')
        batch_op.create_unique_constraint('uq_affectation_role', ['utilisateur_id', 'role_id'])
