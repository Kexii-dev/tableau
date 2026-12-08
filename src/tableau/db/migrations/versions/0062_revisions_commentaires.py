"""Révisions et commentaires (lot B3) : description et motif de la modification de chaque page révisée
(`revision_page.description`, `revision_page.motif`, « Beschreibung der Seitenänderung » et « Änderungsgrund »
d'EPLAN) et commentaires de relecture posés sur les pages (table `commentaire`, `tableau.db.commentaires`).

Révision : 0062
Précédente : 0058
Créée le : 2026-12-08 22:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0062'
down_revision = '0060'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')


def upgrade() -> None:
    with op.batch_alter_table('revision_page', schema=None) as batch_op:
        batch_op.add_column(sa.Column('description', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('motif', sa.Text(), nullable=True))
    op.create_table(
        'commentaire',
        sa.Column('page_id', sa.Uuid(), nullable=False),
        sa.Column('forme', sa.String(length=20), nullable=False),
        sa.Column('x', sa.Float(), nullable=False),
        sa.Column('y', sa.Float(), nullable=False),
        sa.Column('largeur', sa.Float(), nullable=True),
        sa.Column('hauteur', sa.Float(), nullable=True),
        sa.Column('points', JSON, nullable=True),
        sa.Column('texte', sa.Text(), nullable=False),
        sa.Column('auteur', sa.String(length=120), nullable=False),
        sa.Column('statut', sa.String(length=20), nullable=False),
        sa.Column('reponses', JSON, nullable=False),
        sa.Column('origine', sa.String(length=20), nullable=True),
        sa.Column('cle_import', sa.String(length=200), nullable=True),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.CheckConstraint("forme IN ('texte', 'rectangle', 'polygone')", name='ck_commentaire_forme'),
        sa.CheckConstraint("statut IN ('aucun', 'en_cours', 'accepte', 'rejete', 'annule', 'termine')",
                           name='ck_commentaire_statut'),
        sa.ForeignKeyConstraint(['page_id'], ['page.id'], name='fk_commentaire_page', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='pk_commentaire'),
    )
    with op.batch_alter_table('commentaire', schema=None) as batch_op:
        batch_op.create_index('ix_commentaire_page_id', ['page_id'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('commentaire', schema=None) as batch_op:
        batch_op.drop_index('ix_commentaire_page_id')
    op.drop_table('commentaire')
    with op.batch_alter_table('revision_page', schema=None) as batch_op:
        batch_op.drop_column('motif')
        batch_op.drop_column('description')
