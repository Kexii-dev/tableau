"""Pro Panel, suite (routage) comme EPLAN : plages de routage (objet d'implantation `plage`, le « Verlegebereich »
d'EPLAN : pavé du réseau de routage où les fils vont au plus court de leur entrée à leur sortie).

La forme de raccordement diagonale à partir d'une section (« Diagonaler Verbindungsverlauf ab Verbindungsquerschnitt »)
et la façon de poser les fils dans une plage (« Verlegeart im Verlegebereich ») sont des réglages du standard : pas de
colonne.

Révision : 0048
Précédente : 0047
Créée le : 2026-11-19 18:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0048'
down_revision = '0047'
branch_labels = None
depends_on = None

TYPES_AVANT = ("type IN ('armoire', 'plaque', 'rail', 'goulotte', 'porte', 'decoupe', 'chemin', 'zone_interdite', 'entree_cable', "
               "'passage')")
TYPES_APRES = ("type IN ('armoire', 'plaque', 'rail', 'goulotte', 'porte', 'decoupe', 'chemin', 'zone_interdite', 'entree_cable', "
               "'passage', 'plage')")


def upgrade() -> None:
    with op.batch_alter_table('objet_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_implantation_type', type_='check')
        batch_op.create_check_constraint('ck_objet_implantation_type', TYPES_APRES)


def downgrade() -> None:
    op.execute(sa.text("DELETE FROM objet_implantation WHERE type = 'plage'"))
    with op.batch_alter_table('objet_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_implantation_type', type_='check')
        batch_op.create_check_constraint('ck_objet_implantation_type', TYPES_AVANT)
