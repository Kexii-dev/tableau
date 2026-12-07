"""Ponts de bornes (Brücken d'EPLAN)

Révision : 0002
Précédente : 0001
Créée le : 2026-11-12 21:17:29.349137
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('pont',
    sa.Column('bornier_id', sa.Uuid(), nullable=False),
    sa.Column('borne_a_id', sa.Uuid(), nullable=False),
    sa.Column('borne_b_id', sa.Uuid(), nullable=False),
    sa.Column('type', sa.String(length=20), nullable=False),
    sa.Column('article_id', sa.Uuid(), nullable=True),
    sa.Column('quantite', sa.Float(), nullable=False),
    sa.Column('proprietes', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('cree_par', sa.String(length=120), nullable=False),
    sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('modifie_par', sa.String(length=120), nullable=False),
    sa.CheckConstraint("type IN ('enfichable', 'a_vis', 'fil')", name='ck_pont_type'),
    sa.ForeignKeyConstraint(['article_id'], ['article.id'], ),
    sa.ForeignKeyConstraint(['borne_a_id'], ['fonction.id'], ),
    sa.ForeignKeyConstraint(['borne_b_id'], ['fonction.id'], ),
    sa.ForeignKeyConstraint(['bornier_id'], ['appareil.id'], ),
    sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('pont')
