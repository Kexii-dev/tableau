"""Macros, comme EPLAN : bords de macro (Makrokasten) avec nom, variante et point d'insertion ; textes et
graphiques libres d'une boîte noire ; macros de symbole (type `symbole` des insertions)

Révision : 0021
Précédente : 0020
Créée le : 2026-11-15 23:50:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0021'
down_revision = '0020'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')


def upgrade() -> None:
    op.create_table(
        'bord_macro',
        sa.Column('page_id', sa.Uuid(), nullable=False),
        sa.Column('nom', sa.String(length=60), nullable=False),
        sa.Column('variante', sa.String(length=1), nullable=False),
        sa.Column('type', sa.String(length=10), nullable=False),
        sa.Column('description', JSON, nullable=False),
        sa.Column('x', sa.Float(), nullable=False),
        sa.Column('y', sa.Float(), nullable=False),
        sa.Column('largeur', sa.Float(), nullable=False),
        sa.Column('hauteur', sa.Float(), nullable=False),
        sa.Column('insertion_x', sa.Float(), nullable=False),
        sa.Column('insertion_y', sa.Float(), nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.CheckConstraint('largeur > 0 AND hauteur > 0', name='ck_bord_macro_taille'),
        sa.CheckConstraint("type IN ('fenetre', 'symbole')", name='ck_bord_macro_type'),
        sa.ForeignKeyConstraint(['page_id'], ['page.id'], name='fk_bord_macro_page'),
        sa.PrimaryKeyConstraint('id', name='pk_bord_macro'),
    )
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.add_column(sa.Column('boite_id', sa.Uuid(), nullable=True))
        batch_op.create_foreign_key('fk_objet_graphique_boite', 'boite_noire', ['boite_id'], ['id'], ondelete='CASCADE')
    with op.batch_alter_table('insertion_macro', schema=None) as batch_op:
        batch_op.drop_constraint('ck_insertion_macro_type', type_='check')
        batch_op.create_check_constraint('ck_insertion_macro_type', "type IN ('fenetre', 'symbole', 'page')")


def downgrade() -> None:
    op.execute(sa.text("DELETE FROM insertion_macro WHERE type = 'symbole'"))
    with op.batch_alter_table('insertion_macro', schema=None) as batch_op:
        batch_op.drop_constraint('ck_insertion_macro_type', type_='check')
        batch_op.create_check_constraint('ck_insertion_macro_type', "type IN ('fenetre', 'page')")
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.drop_constraint('fk_objet_graphique_boite', type_='foreignkey')
        batch_op.drop_column('boite_id')
    op.drop_table('bord_macro')
