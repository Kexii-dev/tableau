"""DXF et câbles de terrain, comme EPLAN : hauteur et angle d'un texte libre (texte importé d'un DXF, ou saisi),
surface remplie d'une forme fermée (« Fläche füllen » d'EPLAN : hachure pleine ou solide d'un DXF).

Révision : 0043
Précédente : 0042
Créée le : 2026-11-18 12:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0043'
down_revision = '0042'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.add_column(sa.Column('taille_texte', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('angle', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('rempli', sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.create_check_constraint('ck_objet_graphique_taille_texte', 'taille_texte IS NULL OR taille_texte > 0')


def downgrade() -> None:
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_graphique_taille_texte', type_='check')
        batch_op.drop_column('rempli')
        batch_op.drop_column('angle')
        batch_op.drop_column('taille_texte')
