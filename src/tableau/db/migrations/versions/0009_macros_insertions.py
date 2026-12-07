"""Mise à jour des macros insérées (EPLAN) : table `insertion_macro`, lien d'une zone insérée vers sa macro

Révision : 0009
Précédente : 0008
Créée le : 2026-11-13 13:08:35.189685
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0009'
down_revision = '0008'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('insertion_macro',
    sa.Column('projet_id', sa.Uuid(), nullable=False),
    sa.Column('page_id', sa.Uuid(), nullable=True),
    sa.Column('code', sa.String(length=60), nullable=False),
    sa.Column('type', sa.String(length=10), nullable=False),
    sa.Column('variante', sa.String(length=10), nullable=False),
    sa.Column('jeu', sa.String(length=60), nullable=True),
    sa.Column('valeurs', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('structure', sa.String(length=200), nullable=True),
    sa.Column('adresses', sa.String(length=10), nullable=False),
    sa.Column('x', sa.Float(), nullable=False),
    sa.Column('y', sa.Float(), nullable=False),
    sa.Column('numero', sa.String(length=20), nullable=True),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('empreinte', sa.String(length=64), nullable=False),
    sa.Column('inseree_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('appareils', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('objets', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('pages', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('cree_par', sa.String(length=120), nullable=False),
    sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('modifie_par', sa.String(length=120), nullable=False),
    sa.CheckConstraint("type IN ('fenetre', 'page')", name='ck_insertion_macro_type'),
    sa.CheckConstraint("adresses IN ('reprendre', 'vider')", name='ck_insertion_macro_adresses'),
    sa.ForeignKeyConstraint(['page_id'], ['page.id'], name='fk_insertion_macro_page', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['projet_id'], ['projet.id'], name='fk_insertion_macro_projet', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name='pk_insertion_macro')
    )
    with op.batch_alter_table('insertion_macro', schema=None) as batch_op:
        batch_op.create_index('ix_insertion_macro_projet', ['projet_id'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('insertion_macro', schema=None) as batch_op:
        batch_op.drop_index('ix_insertion_macro_projet')

    op.drop_table('insertion_macro')
