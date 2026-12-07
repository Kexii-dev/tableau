"""Annuler / Rétablir dans l'éditeur, comme EPLAN : pile des modifications annulables, par projet et par utilisateur
(table `operation_annulation`, `tableau.db.annulation`).

Révision : 0049
Précédente : 0048
Créée le : 2026-11-20 10:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0049'
down_revision = '0048'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')


def upgrade() -> None:
    op.create_table(
        'operation_annulation',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('projet_id', sa.Uuid(), nullable=False),
        sa.Column('acteur', sa.String(length=120), nullable=False),
        sa.Column('sequence', sa.Integer(), nullable=False),
        sa.Column('etat', sa.String(length=10), nullable=False),
        sa.Column('libelle', JSON, nullable=False),
        sa.Column('page_id', sa.Uuid(), nullable=True),
        sa.Column('groupe', sa.String(length=64), nullable=True),
        sa.Column('client', sa.String(length=64), nullable=True),
        sa.Column('changements', JSON, nullable=False),
        sa.Column('horodatage', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['projet_id'], ['projet.id'], name='fk_operation_annulation_projet', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='pk_operation_annulation'),
    )
    with op.batch_alter_table('operation_annulation', schema=None) as batch_op:
        batch_op.create_index('ix_operation_annulation_pile', ['projet_id', 'acteur', 'sequence'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('operation_annulation', schema=None) as batch_op:
        batch_op.drop_index('ix_operation_annulation_pile')
    op.drop_table('operation_annulation')
