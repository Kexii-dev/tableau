"""Liaisons, comme EPLAN : lignes de liaison dessinées à la main entre deux points de connexion, ordre de
câblage choisi au nœud (cibles d'un symbole de liaison)

Révision : 0023
Précédente : 0022
Créée le : 2026-11-16 14:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0023'
down_revision = '0022'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'ligne_liaison',
        sa.Column('page_id', sa.Uuid(), nullable=False),
        sa.Column('x1', sa.Float(), nullable=False),
        sa.Column('y1', sa.Float(), nullable=False),
        sa.Column('x2', sa.Float(), nullable=False),
        sa.Column('y2', sa.Float(), nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.CheckConstraint('x1 <> x2 OR y1 <> y2', name='ck_ligne_liaison_longueur'),
        sa.ForeignKeyConstraint(['page_id'], ['page.id'], name='fk_ligne_liaison_page'),
        sa.PrimaryKeyConstraint('id', name='pk_ligne_liaison'),
    )
    with op.batch_alter_table('symbole_liaison', schema=None) as batch_op:
        batch_op.add_column(sa.Column('cibles', sa.String(length=30), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('symbole_liaison', schema=None) as batch_op:
        batch_op.drop_column('cibles')
    op.drop_table('ligne_liaison')
