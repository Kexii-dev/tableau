"""Pro Panel, suite (routage) comme EPLAN : passages de câblage (objet d'implantation `passage`, le
« Verdrahtungsdurchbruch » d'EPLAN) et tracés imposés des connexions et des câbles (`trace_routage`, la
« Verlegestreckenvorgabe » d'EPLAN, propriété 31094 : chemins et goulottes par où passer, ou tracé figé)

Les rayons de courbure (article, standard) et les découpes de remplacement (gabarits, standard) n'ont pas de colonne :
ils sont portés par la bibliothèque et le standard.

Révision : 0046
Précédente : 0045
Créée le : 2026-11-18 23:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0046'
down_revision = '0045'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')
TYPES_AVANT = "type IN ('armoire', 'plaque', 'rail', 'goulotte', 'porte', 'decoupe', 'chemin', 'zone_interdite', 'entree_cable')"
TYPES_APRES = ("type IN ('armoire', 'plaque', 'rail', 'goulotte', 'porte', 'decoupe', 'chemin', 'zone_interdite', 'entree_cable', "
               "'passage')")


def upgrade() -> None:
    with op.batch_alter_table('objet_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_implantation_type', type_='check')
        batch_op.create_check_constraint('ck_objet_implantation_type', TYPES_APRES)
    op.create_table(
        'trace_routage',
        sa.Column('projet_id', sa.Uuid(), nullable=False),
        sa.Column('lieu_id', sa.Uuid(), nullable=True),
        sa.Column('cle', sa.String(length=300), nullable=False),
        sa.Column('passages', JSON, nullable=False),
        sa.Column('fige', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('points', JSON, nullable=True),
        sa.Column('porteurs', JSON, nullable=True),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(['projet_id'], ['projet.id'], name='fk_trace_routage_projet', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['lieu_id'], ['repere_structure.id'], name='fk_trace_routage_lieu', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='pk_trace_routage'),
    )


def downgrade() -> None:
    op.drop_table('trace_routage')
    op.execute(sa.text("DELETE FROM objet_implantation WHERE type = 'passage'"))
    with op.batch_alter_table('objet_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_implantation_type', type_='check')
        batch_op.create_check_constraint('ck_objet_implantation_type', TYPES_AVANT)
