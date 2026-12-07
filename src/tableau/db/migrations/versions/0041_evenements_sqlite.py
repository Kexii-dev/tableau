"""Travail à plusieurs, comme EPLAN : file `evenement` des modifications à signaler entre processus avec SQLite
(chaque commit y inscrit ce qu'il signale, le processus de l'API le relève pour ses abonnés, comme le NOTIFY de
PostgreSQL).

Révision : 0041
Précédente : 0040
Créée le : 2026-11-17 23:59:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0041'
down_revision = '0040'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'evenement',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('horodatage', sa.DateTime(timezone=True), nullable=False),
        sa.Column('origine', sa.String(length=32), nullable=False),
        sa.Column('charge', sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint('id', name='pk_evenement'),
        sqlite_autoincrement=True,
    )
    with op.batch_alter_table('evenement', schema=None) as batch_op:
        batch_op.create_index('ix_evenement_horodatage', ['horodatage'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('evenement', schema=None) as batch_op:
        batch_op.drop_index('ix_evenement_horodatage')
    op.drop_table('evenement')
