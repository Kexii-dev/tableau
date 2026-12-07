"""Pro Panel, suite (machines et STEP) : fichier STEP du fabricant gardé avec le maillage d'un modèle 3D d'article
(`modele_3d.source`), pour l'export STEP de l'armoire avec les solides du fabricant (« 3D-Grafik importieren »
d'EPLAN). Les machines d'usinage et leurs post-processeurs sont portés par le standard : pas de colonne.

Révision : 0047
Précédente : 0046
Créée le : 2026-11-19 10:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0047'
down_revision = '0046'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('modele_3d', schema=None) as batch_op:
        batch_op.add_column(sa.Column('source', sa.LargeBinary(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('modele_3d', schema=None) as batch_op:
        batch_op.drop_column('source')
