"""Ponts de bornes : types `general` et `commutable` (pont général et pont commutable « Schaltbrücke » d'EPLAN), à
côté des ponts enfichable, à vis (à étrier) et câblé (`pont.type`).

Révision : 0060
Précédente : 0058
Créée le : 2026-12-08 22:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0060'
down_revision = '0058'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('pont', schema=None) as batch_op:
        batch_op.drop_constraint('ck_pont_type', type_='check')
        batch_op.create_check_constraint('ck_pont_type', "type IN ('enfichable', 'a_vis', 'fil', 'general', 'commutable')")


def downgrade() -> None:
    op.execute(sa.text("UPDATE pont SET type = 'fil' WHERE type = 'general'"))
    op.execute(sa.text("UPDATE pont SET type = 'enfichable' WHERE type = 'commutable'"))
    with op.batch_alter_table('pont', schema=None) as batch_op:
        batch_op.drop_constraint('ck_pont_type', type_='check')
        batch_op.create_check_constraint('ck_pont_type', "type IN ('enfichable', 'a_vis', 'fil')")
