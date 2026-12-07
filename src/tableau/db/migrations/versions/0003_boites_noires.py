"""Boîtes noires et points de connexion d'appareil (Black Box, Geräteanschlusspunkte d'EPLAN)

Révision : 0003
Précédente : 0002
Créée le : 2026-11-12 22:00:05.396099
"""
import sqlalchemy as sa
from alembic import op

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('boite_noire',
    sa.Column('page_id', sa.Uuid(), nullable=False),
    sa.Column('fonction_id', sa.Uuid(), nullable=False),
    sa.Column('x', sa.Float(), nullable=False),
    sa.Column('y', sa.Float(), nullable=False),
    sa.Column('largeur', sa.Float(), nullable=False),
    sa.Column('hauteur', sa.Float(), nullable=False),
    sa.Column('principal', sa.Boolean(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('cree_par', sa.String(length=120), nullable=False),
    sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('modifie_par', sa.String(length=120), nullable=False),
    sa.CheckConstraint('largeur > 0 AND hauteur > 0', name='ck_boite_noire_taille'),
    sa.ForeignKeyConstraint(['fonction_id'], ['fonction.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['page_id'], ['page.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('point_appareil',
    sa.Column('boite_id', sa.Uuid(), nullable=False),
    sa.Column('point_id', sa.Uuid(), nullable=False),
    sa.Column('cote', sa.String(length=10), nullable=False),
    sa.Column('position', sa.Float(), nullable=False),
    sa.Column('ordre', sa.Integer(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('cree_par', sa.String(length=120), nullable=False),
    sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('modifie_par', sa.String(length=120), nullable=False),
    sa.CheckConstraint("cote IN ('haut', 'droite', 'bas', 'gauche')", name='ck_point_appareil_cote'),
    sa.ForeignKeyConstraint(['boite_id'], ['boite_noire.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['point_id'], ['point_connexion.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('point_appareil')
    op.drop_table('boite_noire')
