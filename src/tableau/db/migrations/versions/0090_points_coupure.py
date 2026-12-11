"""Points de coupure (E-06-003), comme le « Verbindung unterbrechen » d'EPLAN : table `point_coupure` (page, position).
Posé sur une liaison de l'autoconnecting, il la supprime et empêche l'autoconnecting de relier à nouveau ces deux
points ; il ne s'imprime pas. Les projets existants n'en ont pas : rien ne change pour eux.

Révision : 0090
Précédente : 0089
Créée le : 2026-12-11 09:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0090'
down_revision = '0089'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'point_coupure',
        sa.Column('page_id', sa.Uuid(), nullable=False),
        sa.Column('x', sa.Float(), nullable=False),
        sa.Column('y', sa.Float(), nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(['page_id'], ['page.id'], name='fk_point_coupure_page'),
        sa.PrimaryKeyConstraint('id', name='pk_point_coupure'),
    )


def downgrade() -> None:
    op.drop_table('point_coupure')
