"""Vues d'ensemble et renvois de paires, comme EPLAN : type de représentation des symboles placés et des
boîtes noires (principale, renvoi de paire, vue d'ensemble) ; fiches appariées (fiche mâle et fiche femelle
de repères différents)

Révision : 0022
Précédente : 0021
Créée le : 2026-11-16 10:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0022'
down_revision = '0021'
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table in ('placement_symbole', 'boite_noire'):
        with op.batch_alter_table(table, schema=None) as batch_op:
            batch_op.add_column(sa.Column('type_representation', sa.String(length=20), nullable=False,
                                          server_default='principale'))
        # Ce qui était posé sur une page de vue d'ensemble y était déjà une vue d'ensemble (automate).
        op.execute(sa.text(f"UPDATE {table} SET type_representation = 'vue_ensemble' "
                           "WHERE page_id IN (SELECT id FROM page WHERE type = 'vue_ensemble')"))
    with op.batch_alter_table('appareil', schema=None) as batch_op:
        batch_op.add_column(sa.Column('fiche_appariee_id', sa.Uuid(), nullable=True))
        batch_op.create_foreign_key('fk_appareil_fiche_appariee', 'appareil', ['fiche_appariee_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    with op.batch_alter_table('appareil', schema=None) as batch_op:
        batch_op.drop_constraint('fk_appareil_fiche_appariee', type_='foreignkey')
        batch_op.drop_column('fiche_appariee_id')
    for table in ('boite_noire', 'placement_symbole'):
        with op.batch_alter_table(table, schema=None) as batch_op:
            batch_op.drop_column('type_representation')
