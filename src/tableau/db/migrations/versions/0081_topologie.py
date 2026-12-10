"""Topologie entre armoires (module Topology d'EPLAN, écarts E-09-058, 071, 072, 078, 079) : objets du réseau de
topologie d'une page de type `topologie` (table `objet_topologie` : points de routage, chemins de routage, cibles) et
routage mémorisé du réseau (table `routage_topologie` : connexions et câbles routés, remplissage des chemins).

Révision : 0081
Précédente : 0080
Créée le : 2026-12-10 09:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0081'
down_revision = '0080'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')
TRACE = lambda: [  # noqa: E731
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('cree_par', sa.String(length=120), nullable=False),
    sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
    sa.Column('modifie_par', sa.String(length=120), nullable=False),
]


def upgrade() -> None:
    op.create_table(
        'objet_topologie',
        sa.Column('page_id', sa.Uuid(), nullable=False),
        sa.Column('type', sa.String(length=10), nullable=False),
        sa.Column('designation', sa.String(length=60), nullable=False),
        sa.Column('x', sa.Float(), nullable=False),
        sa.Column('y', sa.Float(), nullable=False),
        sa.Column('points', JSON, nullable=True),
        sa.Column('depart_id', sa.Uuid(), nullable=True),
        sa.Column('arrivee_id', sa.Uuid(), nullable=True),
        sa.Column('structure_id', sa.Uuid(), nullable=True),
        sa.Column('appareil_id', sa.Uuid(), nullable=True),
        sa.Column('longueur', sa.Float(), nullable=True),
        sa.Column('proprietes', JSON, nullable=False),
        *TRACE(),
        sa.CheckConstraint("type IN ('point', 'chemin', 'cible')", name='ck_objet_topologie_type'),
        sa.CheckConstraint('longueur IS NULL OR longueur >= 0', name='ck_objet_topologie_longueur'),
        sa.ForeignKeyConstraint(['page_id'], ['page.id'], name='fk_objet_topologie_page'),
        sa.ForeignKeyConstraint(['depart_id'], ['objet_topologie.id'], name='fk_objet_topologie_depart', ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['arrivee_id'], ['objet_topologie.id'], name='fk_objet_topologie_arrivee', ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['structure_id'], ['repere_structure.id'], name='fk_objet_topologie_structure',
                                ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['appareil_id'], ['appareil.id'], name='fk_objet_topologie_appareil', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='pk_objet_topologie'),
    )
    with op.batch_alter_table('objet_topologie', schema=None) as batch_op:
        batch_op.create_index('ix_objet_topologie_page_id', ['page_id'], unique=False)
    op.create_table(
        'routage_topologie',
        sa.Column('projet_id', sa.Uuid(), nullable=False),
        sa.Column('empreinte', sa.String(length=64), nullable=False),
        sa.Column('parametres', JSON, nullable=False),
        sa.Column('connexions', JSON, nullable=False),
        sa.Column('cables', JSON, nullable=False),
        sa.Column('remplissage', JSON, nullable=False),
        *TRACE(),
        sa.ForeignKeyConstraint(['projet_id'], ['projet.id'], name='fk_routage_topologie_projet', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='pk_routage_topologie'),
        sa.UniqueConstraint('projet_id', name='uq_routage_topologie_projet'),
    )


def downgrade() -> None:
    op.drop_table('routage_topologie')
    with op.batch_alter_table('objet_topologie', schema=None) as batch_op:
        batch_op.drop_index('ix_objet_topologie_page_id')
    op.drop_table('objet_topologie')
    op.execute(sa.text("UPDATE page SET type = 'graphique', echelle = NULL WHERE type = 'topologie'"))
