"""Utilisateurs, rôles, droits et verrous d'écriture, comme la gestion des droits d'EPLAN

Révision : 0016
Précédente : 0015
Créée le : 2026-11-13 23:30:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0016'
down_revision = '0015'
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
        'utilisateur',
        sa.Column('identifiant', sa.String(length=120), nullable=False),
        sa.Column('nom', sa.String(length=200), nullable=False),
        sa.Column('initiales', sa.String(length=10), nullable=True),
        sa.Column('courriel', sa.String(length=200), nullable=True),
        sa.Column('actif', sa.Boolean(), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        *_trace(),
        sa.PrimaryKeyConstraint('id', name='pk_utilisateur'),
        sa.UniqueConstraint('identifiant', name='uq_utilisateur_identifiant'),
    )
    op.create_table(
        'role',
        sa.Column('code', sa.String(length=60), nullable=False),
        sa.Column('nom', sa.String(length=200), nullable=False),
        sa.Column('droits', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        *_trace(),
        sa.PrimaryKeyConstraint('id', name='pk_role'),
        sa.UniqueConstraint('code', name='uq_role_code'),
    )
    op.create_table(
        'affectation_role',
        sa.Column('utilisateur_id', sa.Uuid(), nullable=False),
        sa.Column('role_id', sa.Uuid(), nullable=False),
        *_trace(),
        sa.ForeignKeyConstraint(['utilisateur_id'], ['utilisateur.id'], name='fk_affectation_role_utilisateur', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['role_id'], ['role.id'], name='fk_affectation_role_role', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='pk_affectation_role'),
        sa.UniqueConstraint('utilisateur_id', 'role_id', name='uq_affectation_role'),
    )
    op.create_table(
        'verrou',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('portee', sa.String(length=20), nullable=False),
        sa.Column('cible_id', sa.Uuid(), nullable=False),
        sa.Column('projet_id', sa.Uuid(), nullable=False),
        sa.Column('detenteur', sa.String(length=120), nullable=False),
        sa.Column('pris_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expire_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('note', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['projet_id'], ['projet.id'], name='fk_verrou_projet', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='pk_verrou'),
        sa.UniqueConstraint('portee', 'cible_id', name='uq_verrou_cible'),
    )


def downgrade() -> None:
    op.drop_table('verrou')
    op.drop_table('affectation_role')
    op.drop_table('role')
    op.drop_table('utilisateur')
