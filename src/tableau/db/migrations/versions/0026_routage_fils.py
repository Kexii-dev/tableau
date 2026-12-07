"""Pro Panel, étape 2 : routage des fils comme EPLAN — chemins de routage (objet d'implantation `chemin`) et
résultat mémorisé du routage de chaque lieu de montage (`routage_lieu`)

Révision : 0026
Précédente : 0025
Créée le : 2026-11-16 22:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0026'
down_revision = '0025'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')
TYPES_AVANT = "type IN ('armoire', 'plaque', 'rail', 'goulotte', 'porte', 'decoupe')"
TYPES_APRES = "type IN ('armoire', 'plaque', 'rail', 'goulotte', 'porte', 'decoupe', 'chemin')"


def upgrade() -> None:
    with op.batch_alter_table('objet_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_implantation_type', type_='check')
        batch_op.create_check_constraint('ck_objet_implantation_type', TYPES_APRES)
    op.create_table(
        'routage_lieu',
        sa.Column('projet_id', sa.Uuid(), nullable=False),
        sa.Column('lieu_id', sa.Uuid(), nullable=True),
        sa.Column('empreinte', sa.String(length=64), nullable=False),
        sa.Column('parametres', JSON, nullable=False),
        sa.Column('fils', JSON, nullable=False),
        sa.Column('remplissage', JSON, nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(['projet_id'], ['projet.id'], name='fk_routage_lieu_projet', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['lieu_id'], ['repere_structure.id'], name='fk_routage_lieu_lieu', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='pk_routage_lieu'),
    )


def downgrade() -> None:
    op.drop_table('routage_lieu')
    op.execute(sa.text("DELETE FROM objet_implantation WHERE type = 'chemin'"))
    with op.batch_alter_table('objet_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_implantation_type', type_='check')
        batch_op.create_check_constraint('ck_objet_implantation_type', TYPES_AVANT)
