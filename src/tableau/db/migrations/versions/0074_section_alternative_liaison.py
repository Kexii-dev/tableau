"""Section ou diamètre alternatif au point de définition de liaison (lot V5-1), comme EPLAN (« Alternativer
Querschnitt / Durchmesser » de la connexion, propriétés 31025 et 31065) : texte normalisé `14 AWG`.

Révision : 0074
Précédente : 0071
Créée le : 2026-12-08 23:50:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0074'
down_revision = '0071'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('definition_liaison', schema=None) as batch_op:
        batch_op.add_column(sa.Column('section_alternative', sa.String(length=40), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('definition_liaison', schema=None) as batch_op:
        batch_op.drop_column('section_alternative')
