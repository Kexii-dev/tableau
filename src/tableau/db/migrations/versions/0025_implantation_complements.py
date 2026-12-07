"""Implantation, comme EPLAN : un placement par article d'un appareil (rang de l'article), vues d'une page
d'implantation (face, porte, côtés gauche et droit), porte et découpes, accessoires de rail posés depuis la
liste d'accessoires d'un article (rail ou fonction d'origine)

Révision : 0025
Précédente : 0024
Créée le : 2026-11-16 20:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0025'
down_revision = '0024'
branch_labels = None
depends_on = None

TYPES_AVANT = "type IN ('armoire', 'plaque', 'rail', 'goulotte')"
TYPES_APRES = "type IN ('armoire', 'plaque', 'rail', 'goulotte', 'porte', 'decoupe')"


def upgrade() -> None:
    with op.batch_alter_table('page', schema=None) as batch_op:
        batch_op.add_column(sa.Column('vue', sa.String(length=10), nullable=True))
    with op.batch_alter_table('placement_implantation', schema=None) as batch_op:
        batch_op.add_column(sa.Column('rang_article', sa.Integer(), nullable=False, server_default='0'))
    with op.batch_alter_table('objet_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_implantation_type', type_='check')
        batch_op.create_check_constraint('ck_objet_implantation_type', TYPES_APRES)
    with op.batch_alter_table('accessoire_implantation', schema=None) as batch_op:
        batch_op.add_column(sa.Column('source_objet_id', sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column('source_fonction_id', sa.Uuid(), nullable=True))
        batch_op.create_foreign_key('fk_accessoire_implantation_source_objet', 'objet_implantation', ['source_objet_id'], ['id'],
                                    ondelete='SET NULL')
        batch_op.create_foreign_key('fk_accessoire_implantation_source_fonction', 'fonction', ['source_fonction_id'], ['id'],
                                    ondelete='SET NULL')


def downgrade() -> None:
    with op.batch_alter_table('accessoire_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('fk_accessoire_implantation_source_fonction', type_='foreignkey')
        batch_op.drop_constraint('fk_accessoire_implantation_source_objet', type_='foreignkey')
        batch_op.drop_column('source_fonction_id')
        batch_op.drop_column('source_objet_id')
    op.execute(sa.text("DELETE FROM objet_implantation WHERE type IN ('porte', 'decoupe')"))
    with op.batch_alter_table('objet_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_implantation_type', type_='check')
        batch_op.create_check_constraint('ck_objet_implantation_type', TYPES_AVANT)
    op.execute(sa.text("DELETE FROM placement_implantation WHERE rang_article > 0"))
    with op.batch_alter_table('placement_implantation', schema=None) as batch_op:
        batch_op.drop_column('rang_article')
    with op.batch_alter_table('page', schema=None) as batch_op:
        batch_op.drop_column('vue')
