"""Un bloc de pages par repère de structure (E-14-010), comme le tri des pages de rapport par repère d'EPLAN :
`rapport.decoupage` (vide : aucun, le comportement d'avant ; `installation`, `lieu`, `installation_lieu`). Un rapport
découpé génère, pour chaque repère principal du projet, ses pages sous ce repère. Les rapports existants gardent la
colonne vide : rien ne change pour eux.

Révision : 0088
Précédente : 0087
Créée le : 2026-12-11 16:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0088'
down_revision = '0087'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('rapport', schema=None) as batch_op:
        batch_op.add_column(sa.Column('decoupage', sa.String(length=20), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('rapport', schema=None) as batch_op:
        batch_op.drop_column('decoupage')
