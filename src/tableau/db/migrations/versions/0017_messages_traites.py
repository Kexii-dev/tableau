"""Gestion des messages : constats marqués traités, avec commentaire, comme EPLAN

Révision : 0017
Précédente : 0016
Créée le : 2026-11-15 10:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0017'
down_revision = '0016'
branch_labels = None
depends_on = None


def _trace() -> tuple:
    """Colonnes implicites de toute entité tracée (modèle §0)."""
    return (
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
    )


def upgrade() -> None:
    op.create_table(
        'message_traite',
        sa.Column('projet_id', sa.Uuid(), nullable=False),
        sa.Column('regle', sa.String(length=120), nullable=False),
        sa.Column('objet', sa.String(length=300), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('gravite', sa.String(length=20), nullable=False),
        sa.Column('commentaire', sa.Text(), nullable=True),
        *_trace(),
        sa.ForeignKeyConstraint(['projet_id'], ['projet.id'], name='fk_message_traite_projet', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='pk_message_traite'),
        sa.UniqueConstraint('projet_id', 'regle', 'objet', 'message', name='uq_message_traite'),
    )


def downgrade() -> None:
    op.drop_table('message_traite')
