"""Numérotation automatique des repères d'appareil : marque des repères posés à la main
(« manuell vergebene BMK beibehalten » d'EPLAN), conservés par la numérotation d'ensemble

Révision : 0013
Précédente : 0012
Créée le : 2026-11-13 18:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0013'
down_revision = '0012'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('appareil', schema=None) as batch_op:
        batch_op.add_column(sa.Column('repere_manuel', sa.Boolean(), nullable=True))
    # Les repères déjà en base ont été saisis ou proposés sans que la distinction existe : on les
    # tient pour posés à la main, pour qu'une première numérotation d'ensemble ne les change pas.
    op.execute(sa.text("UPDATE appareil SET repere_manuel = true WHERE repere_manuel IS NULL"))
    with op.batch_alter_table('appareil', schema=None) as batch_op:
        batch_op.alter_column('repere_manuel', existing_type=sa.Boolean(), nullable=False)


def downgrade() -> None:
    with op.batch_alter_table('appareil', schema=None) as batch_op:
        batch_op.drop_column('repere_manuel')
