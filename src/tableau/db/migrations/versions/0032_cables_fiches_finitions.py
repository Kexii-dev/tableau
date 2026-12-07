"""Câbles et fiches, finitions comme EPLAN : indice de paire et blindage d'un conducteur (Paarindex, « abgeschirmt
von »), plusieurs conducteurs PE admis par l'article (« Mehrere PE-Adern zulässig »), indice de paire d'une connexion
porté par le point de définition de liaison, entrée de câble dans l'armoire (objet d'implantation `entree_cable`)

Les autres finitions (ordre `broches`, réglages du câble, fiches en chaîne, repère subordonné de la fiche d'un câble
confectionné) sont portées par les colonnes existantes : pas de colonne nouvelle.

Révision : 0032
Précédente : 0031
Créée le : 2026-11-16 18:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0032'
down_revision = '0031'
branch_labels = None
depends_on = None

TYPES_AVANT = "type IN ('armoire', 'plaque', 'rail', 'goulotte', 'porte', 'decoupe', 'chemin', 'zone_interdite')"
TYPES_APRES = "type IN ('armoire', 'plaque', 'rail', 'goulotte', 'porte', 'decoupe', 'chemin', 'zone_interdite', 'entree_cable')"


def upgrade() -> None:
    with op.batch_alter_table('gabarit_fonction', schema=None) as batch_op:
        batch_op.add_column(sa.Column('paire', sa.String(length=20), nullable=True))
        batch_op.add_column(sa.Column('blinde_par', sa.String(length=40), nullable=True))
    with op.batch_alter_table('article', schema=None) as batch_op:
        batch_op.add_column(sa.Column('pe_multiples', sa.Boolean(), nullable=False, server_default=sa.false()))
    with op.batch_alter_table('definition_liaison', schema=None) as batch_op:
        batch_op.add_column(sa.Column('paire', sa.String(length=20), nullable=True))
    with op.batch_alter_table('objet_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_implantation_type', type_='check')
        batch_op.create_check_constraint('ck_objet_implantation_type', TYPES_APRES)


def downgrade() -> None:
    op.execute(sa.text("DELETE FROM objet_implantation WHERE type = 'entree_cable'"))
    with op.batch_alter_table('objet_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_implantation_type', type_='check')
        batch_op.create_check_constraint('ck_objet_implantation_type', TYPES_AVANT)
    with op.batch_alter_table('definition_liaison', schema=None) as batch_op:
        batch_op.drop_column('paire')
    with op.batch_alter_table('article', schema=None) as batch_op:
        batch_op.drop_column('pe_multiples')
    with op.batch_alter_table('gabarit_fonction', schema=None) as batch_op:
        batch_op.drop_column('blinde_par')
        batch_op.drop_column('paire')
