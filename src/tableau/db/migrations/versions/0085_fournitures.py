"""Articles du projet sans appareil (écart E-13-080 de la grille EPLAN) : table `fourniture` (le « Projektartikel »
d'EPLAN : un article du profil et sa quantité, attachés au projet et à aucun appareil), comptés dans la nomenclature
et gérés dans le navigateur de nomenclature (E-13-077).

Révision : 0085
Précédente : 0084
Créée le : 2026-12-10 22:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0085'
down_revision = '0084'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'fourniture',
        sa.Column('projet_id', sa.Uuid(), nullable=False),
        sa.Column('article_id', sa.Uuid(), nullable=False),
        sa.Column('quantite', sa.Float(), nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(['projet_id'], ['projet.id'], name='fk_fourniture_projet', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['article_id'], ['article.id'], name='fk_fourniture_article'),
        sa.PrimaryKeyConstraint('id', name='pk_fourniture'),
        sa.UniqueConstraint('projet_id', 'article_id', name='uq_fourniture_article'),
    )
    with op.batch_alter_table('fourniture', schema=None) as batch_op:
        batch_op.create_index('ix_fourniture_projet_id', ['projet_id'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('fourniture', schema=None) as batch_op:
        batch_op.drop_index('ix_fourniture_projet_id')
    op.drop_table('fourniture')
