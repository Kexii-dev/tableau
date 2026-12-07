"""Câbles (EPLAN) : traits de définition de câble sur les pages, affectation des conducteurs aux
connexions, désignation et section des conducteurs dans le modèle de fonctions des articles

Révision : 0005
Précédente : 0004
Créée le : 2026-11-12 22:54:51.582495
"""
import sqlalchemy as sa
from alembic import op

revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('affectation_conducteur',
    sa.Column('conducteur_id', sa.Uuid(), nullable=False),
    sa.Column('point_a_id', sa.Uuid(), nullable=False),
    sa.Column('point_b_id', sa.Uuid(), nullable=False),
    sa.Column('texte', sa.String(length=200), nullable=False),
    sa.Column('automatique', sa.Boolean(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('cree_par', sa.String(length=120), nullable=False),
    sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('modifie_par', sa.String(length=120), nullable=False),
    sa.ForeignKeyConstraint(['conducteur_id'], ['fonction.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('conducteur_id')
    )
    op.create_table('definition_cable',
    sa.Column('page_id', sa.Uuid(), nullable=False),
    sa.Column('fonction_id', sa.Uuid(), nullable=False),
    sa.Column('x1', sa.Float(), nullable=False),
    sa.Column('y1', sa.Float(), nullable=False),
    sa.Column('x2', sa.Float(), nullable=False),
    sa.Column('y2', sa.Float(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('cree_par', sa.String(length=120), nullable=False),
    sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('modifie_par', sa.String(length=120), nullable=False),
    sa.CheckConstraint('x1 <> x2 OR y1 <> y2', name='ck_definition_cable_longueur'),
    sa.ForeignKeyConstraint(['fonction_id'], ['fonction.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['page_id'], ['page.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('gabarit_fonction', schema=None) as batch_op:
        batch_op.add_column(sa.Column('designation', sa.String(length=40), nullable=True))
        batch_op.add_column(sa.Column('section', sa.Float(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('gabarit_fonction', schema=None) as batch_op:
        batch_op.drop_column('section')
        batch_op.drop_column('designation')

    op.drop_table('definition_cable')
    op.drop_table('affectation_conducteur')
