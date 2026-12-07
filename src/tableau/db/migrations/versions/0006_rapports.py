"""Rapports (EPLAN) : rapports du projet (formulaire, filtre, structure et numéro des pages générées),
pages de rapport et leur contenu calculé

Révision : 0006
Précédente : 0005
Créée le : 2026-11-13 06:15:54.551007
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('rapport',
    sa.Column('projet_id', sa.Uuid(), nullable=False),
    sa.Column('formulaire', sa.String(length=60), nullable=False),
    sa.Column('filtre', sa.String(length=200), nullable=True),
    sa.Column('structure', sa.String(length=200), nullable=True),
    sa.Column('numero', sa.String(length=20), nullable=False),
    sa.Column('ordre', sa.Integer(), nullable=False),
    sa.Column('genere_le', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('cree_par', sa.String(length=120), nullable=False),
    sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('modifie_par', sa.String(length=120), nullable=False),
    sa.ForeignKeyConstraint(['projet_id'], ['projet.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('page', schema=None) as batch_op:
        batch_op.add_column(sa.Column('rapport_id', sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column('contenu', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=True))
        batch_op.create_foreign_key('fk_page_rapport_id_rapport', 'rapport', ['rapport_id'], ['id'], ondelete='CASCADE')



def downgrade() -> None:
    with op.batch_alter_table('page', schema=None) as batch_op:
        batch_op.drop_constraint('fk_page_rapport_id_rapport', type_='foreignkey')
        batch_op.drop_column('contenu')
        batch_op.drop_column('rapport_id')

    op.drop_table('rapport')
