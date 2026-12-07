"""Implantation : rotation d'un appareil placé (0, 90, 180, 270) et accessoires de rail (butée d'extrémité,
plaque d'extrémité, séparateur de bornier)

Révision : 0010
Précédente : 0009
Créée le : 2026-11-13 12:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0010'
down_revision = '0009'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('accessoire_implantation',
    sa.Column('page_id', sa.Uuid(), nullable=False),
    sa.Column('rail_id', sa.Uuid(), nullable=False),
    sa.Column('type', sa.String(length=20), nullable=False),
    sa.Column('designation', sa.String(length=20), nullable=False),
    sa.Column('x', sa.Float(), nullable=False),
    sa.Column('y', sa.Float(), nullable=False),
    sa.Column('largeur', sa.Float(), nullable=False),
    sa.Column('hauteur', sa.Float(), nullable=False),
    sa.Column('article_id', sa.Uuid(), nullable=True),
    sa.Column('proprietes', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('cree_par', sa.String(length=120), nullable=False),
    sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('modifie_par', sa.String(length=120), nullable=False),
    sa.CheckConstraint("type IN ('butee', 'plaque_extremite', 'separateur')", name='ck_accessoire_implantation_type'),
    sa.CheckConstraint('largeur > 0 AND hauteur > 0', name='ck_accessoire_implantation_taille'),
    sa.ForeignKeyConstraint(['article_id'], ['article.id'], ),
    sa.ForeignKeyConstraint(['page_id'], ['page.id'], ),
    sa.ForeignKeyConstraint(['rail_id'], ['objet_implantation.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    # `copy_from` : SQLite refait la table pour la contrainte de rotation, sans perdre celle de taille
    # (les contraintes CHECK ne se relisent pas dans SQLite).
    with op.batch_alter_table('placement_implantation', schema=None, copy_from=_placement()) as batch_op:
        batch_op.add_column(sa.Column('rotation', sa.Integer(), nullable=False, server_default='0'))
        batch_op.create_check_constraint('ck_placement_implantation_rotation', 'rotation IN (0, 90, 180, 270)')


def downgrade() -> None:
    table = _placement()
    table.append_column(sa.Column('rotation', sa.Integer(), nullable=False, server_default='0'))
    table.append_constraint(sa.CheckConstraint('rotation IN (0, 90, 180, 270)', name='ck_placement_implantation_rotation'))
    with op.batch_alter_table('placement_implantation', schema=None, copy_from=table) as batch_op:
        batch_op.drop_constraint('ck_placement_implantation_rotation', type_='check')
        batch_op.drop_column('rotation')

    op.drop_table('accessoire_implantation')


def _placement() -> sa.Table:
    """La table `placement_implantation` telle que la laisse la révision 0008."""
    return sa.Table(
        'placement_implantation', sa.MetaData(),
        sa.Column('page_id', sa.Uuid(), nullable=False),
        sa.Column('fonction_id', sa.Uuid(), nullable=False),
        sa.Column('rail_id', sa.Uuid(), nullable=True),
        sa.Column('x', sa.Float(), nullable=False),
        sa.Column('y', sa.Float(), nullable=False),
        sa.Column('largeur', sa.Float(), nullable=False),
        sa.Column('hauteur', sa.Float(), nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.CheckConstraint('largeur > 0 AND hauteur > 0', name='ck_placement_implantation_taille'),
        sa.ForeignKeyConstraint(['fonction_id'], ['fonction.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['page_id'], ['page.id'], ),
        sa.ForeignKeyConstraint(['rail_id'], ['objet_implantation.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )

    op.drop_table('accessoire_implantation')
