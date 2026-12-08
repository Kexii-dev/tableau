"""Articles et rapports (lot B12), comme EPLAN : article abandonné (« Auslaufartikel », propriété 22258) et son
article de remplacement (« Ersatzartikel ») ; rapport figé (« Auswertung einfrieren ») : ses pages gardent leur
contenu et ne sont plus régénérées.

Révision : 0071
Précédente : 0068
Créée le : 2026-12-08 23:30:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0071'
down_revision = '0068'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('article', schema=None) as batch_op:
        batch_op.add_column(sa.Column('abandonne', sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column('remplacant', sa.String(length=250), nullable=True))
    with op.batch_alter_table('rapport', schema=None) as batch_op:
        batch_op.add_column(sa.Column('fige', sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    with op.batch_alter_table('rapport', schema=None) as batch_op:
        batch_op.drop_column('fige')
    with op.batch_alter_table('article', schema=None) as batch_op:
        batch_op.drop_column('remplacant')
        batch_op.drop_column('abandonne')
