"""Implantation 2D (EPLAN) : objets d'implantation (armoire, plaque de montage, rail, goulotte), appareils
placés aux dimensions de leur article, échelle et cotes des pages d'implantation

Révision : 0008
Précédente : 0007
Créée le : 2026-11-13 09:33:47.248598
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0008'
down_revision = '0007'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('objet_implantation',
    sa.Column('page_id', sa.Uuid(), nullable=False),
    sa.Column('type', sa.String(length=20), nullable=False),
    sa.Column('designation', sa.String(length=20), nullable=False),
    sa.Column('x', sa.Float(), nullable=False),
    sa.Column('y', sa.Float(), nullable=False),
    sa.Column('largeur', sa.Float(), nullable=False),
    sa.Column('hauteur', sa.Float(), nullable=False),
    sa.Column('article_id', sa.Uuid(), nullable=True),
    sa.Column('proprietes', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('cree_par', sa.String(length=120), nullable=False),
    sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('modifie_par', sa.String(length=120), nullable=False),
    sa.CheckConstraint("type IN ('armoire', 'plaque', 'rail', 'goulotte')", name='ck_objet_implantation_type'),
    sa.CheckConstraint('largeur > 0 AND hauteur > 0', name='ck_objet_implantation_taille'),
    sa.ForeignKeyConstraint(['article_id'], ['article.id'], ),
    sa.ForeignKeyConstraint(['page_id'], ['page.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('placement_implantation',
    sa.Column('page_id', sa.Uuid(), nullable=False),
    sa.Column('fonction_id', sa.Uuid(), nullable=False),
    sa.Column('rail_id', sa.Uuid(), nullable=True),
    sa.Column('x', sa.Float(), nullable=False),
    sa.Column('y', sa.Float(), nullable=False),
    sa.Column('largeur', sa.Float(), nullable=False),
    sa.Column('hauteur', sa.Float(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('cree_par', sa.String(length=120), nullable=False),
    sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('modifie_par', sa.String(length=120), nullable=False),
    sa.CheckConstraint('largeur > 0 AND hauteur > 0', name='ck_placement_implantation_taille'),
    sa.ForeignKeyConstraint(['fonction_id'], ['fonction.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['page_id'], ['page.id'], ),
    sa.ForeignKeyConstraint(['rail_id'], ['objet_implantation.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('page', schema=None) as batch_op:
        batch_op.add_column(sa.Column('echelle', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('cotes', sa.Boolean(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('page', schema=None) as batch_op:
        batch_op.drop_column('cotes')
        batch_op.drop_column('echelle')

    op.drop_table('placement_implantation')
    op.drop_table('objet_implantation')
