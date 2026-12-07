"""Câbles, comme EPLAN : rôle des conducteurs (type de potentiel), blindages dessinés avec leur point de
blindage, câbles confectionnés (fiches de l'article, brochage des conducteurs, fiches rattachées au câble)

Révision : 0020
Précédente : 0019
Créée le : 2026-11-15 20:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0020'
down_revision = '0019'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')


def upgrade() -> None:
    op.create_table(
        'blindage',
        sa.Column('page_id', sa.Uuid(), nullable=False),
        sa.Column('fonction_id', sa.Uuid(), nullable=False),
        sa.Column('x1', sa.Float(), nullable=False),
        sa.Column('y1', sa.Float(), nullable=False),
        sa.Column('x2', sa.Float(), nullable=False),
        sa.Column('y2', sa.Float(), nullable=False),
        sa.Column('raccord', sa.String(length=10), nullable=True),
        sa.Column('direction', sa.String(length=10), nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.CheckConstraint('x1 <> x2 OR y1 <> y2', name='ck_blindage_longueur'),
        sa.ForeignKeyConstraint(['fonction_id'], ['fonction.id'], name='fk_blindage_fonction', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['page_id'], ['page.id'], name='fk_blindage_page'),
        sa.PrimaryKeyConstraint('id', name='pk_blindage'),
    )
    with op.batch_alter_table('gabarit_fonction', schema=None) as batch_op:
        batch_op.add_column(sa.Column('role', sa.String(length=40), nullable=True))
        batch_op.add_column(sa.Column('debut', sa.String(length=80), nullable=True))
        batch_op.add_column(sa.Column('fin', sa.String(length=80), nullable=True))
    with op.batch_alter_table('article', schema=None) as batch_op:
        batch_op.add_column(sa.Column('fiches', JSON, nullable=False, server_default='[]'))
    with op.batch_alter_table('appareil', schema=None) as batch_op:
        batch_op.add_column(sa.Column('cable_id', sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column('fiche_cable', sa.String(length=40), nullable=True))
        batch_op.create_foreign_key('fk_appareil_cable', 'appareil', ['cable_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    with op.batch_alter_table('appareil', schema=None) as batch_op:
        batch_op.drop_constraint('fk_appareil_cable', type_='foreignkey')
        batch_op.drop_column('fiche_cable')
        batch_op.drop_column('cable_id')
    with op.batch_alter_table('article', schema=None) as batch_op:
        batch_op.drop_column('fiches')
    with op.batch_alter_table('gabarit_fonction', schema=None) as batch_op:
        batch_op.drop_column('fin')
        batch_op.drop_column('debut')
        batch_op.drop_column('role')
    op.drop_table('blindage')
