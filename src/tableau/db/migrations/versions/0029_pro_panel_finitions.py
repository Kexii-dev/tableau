"""Pro Panel, finitions : zones interdites au perçage (objet d'implantation `zone_interdite`, Sperrfläche d'EPLAN) et
câbles routés en entier, mémorisés avec le routage du lieu de montage (`routage_lieu.cables`)

Révision : 0029
Précédente : 0028
Créée le : 2026-11-18 09:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0029'
down_revision = '0028'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')
TYPES_AVANT = "type IN ('armoire', 'plaque', 'rail', 'goulotte', 'porte', 'decoupe', 'chemin')"
TYPES_APRES = "type IN ('armoire', 'plaque', 'rail', 'goulotte', 'porte', 'decoupe', 'chemin', 'zone_interdite')"


def upgrade() -> None:
    with op.batch_alter_table('objet_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_implantation_type', type_='check')
        batch_op.create_check_constraint('ck_objet_implantation_type', TYPES_APRES)
    with op.batch_alter_table('routage_lieu', schema=None) as batch_op:
        batch_op.add_column(sa.Column('cables', JSON, nullable=False, server_default='[]'))


def downgrade() -> None:
    with op.batch_alter_table('routage_lieu', schema=None) as batch_op:
        batch_op.drop_column('cables')
    op.execute(sa.text("DELETE FROM objet_implantation WHERE type = 'zone_interdite'"))
    # Contour libre d'une découpe (Pro Panel, finitions) : la découpe redevient rectangulaire (sa boîte).
    op.execute(sa.text("UPDATE objet_implantation SET proprietes = '{}' WHERE type = 'decoupe' AND proprietes LIKE '%contour%'")
               if op.get_bind().dialect.name != 'postgresql' else
               sa.text("UPDATE objet_implantation SET proprietes = proprietes - 'forme' - 'points' "
                       "WHERE type = 'decoupe' AND proprietes->>'forme' = 'contour'"))
    with op.batch_alter_table('objet_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_implantation_type', type_='check')
        batch_op.create_check_constraint('ck_objet_implantation_type', TYPES_AVANT)
