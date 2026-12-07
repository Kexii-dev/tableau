"""Types de page : schéma unifilaire (représentation du symbole, nombre de conducteurs du placement),
page de garde (formulaire de la page) et dessin libre (ligne, rectangle, cercle, ellipse, polyligne,
épaisseur et style de trait)

Révision : 0012
Précédente : 0011
Créée le : 2026-11-13 16:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0012'
down_revision = '0011'
branch_labels = None
depends_on = None

TYPE_JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')


def upgrade() -> None:
    with op.batch_alter_table('symbole', schema=None) as batch_op:
        batch_op.add_column(sa.Column('representation', sa.String(length=20), nullable=True))
    op.execute(sa.text("UPDATE symbole SET representation = 'multipolaire' WHERE representation IS NULL"))
    with op.batch_alter_table('symbole', schema=None) as batch_op:
        batch_op.alter_column('representation', existing_type=sa.String(length=20), nullable=False)

    # `copy_from` : SQLite refait la table pour la nouvelle contrainte, sans perdre celle de rotation
    # (les contraintes CHECK ne se relisent pas dans SQLite).
    with op.batch_alter_table('placement_symbole', schema=None, copy_from=_placement_symbole()) as batch_op:
        batch_op.add_column(sa.Column('conducteurs', sa.Integer(), nullable=True))
        batch_op.create_check_constraint('ck_placement_conducteurs', 'conducteurs IS NULL OR conducteurs > 0')

    with op.batch_alter_table('page', schema=None) as batch_op:
        batch_op.add_column(sa.Column('formulaire', sa.String(length=60), nullable=True))

    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.add_column(sa.Column('x2', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('y2', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('points', TYPE_JSON, nullable=True))
        batch_op.add_column(sa.Column('epaisseur', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('style', sa.String(length=20), nullable=True))
        batch_op.add_column(sa.Column('ferme', sa.Boolean(), nullable=True))
    op.execute(sa.text("UPDATE objet_graphique SET ferme = false WHERE ferme IS NULL"))
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.alter_column('ferme', existing_type=sa.Boolean(), nullable=False)
        batch_op.create_check_constraint('ck_objet_graphique_epaisseur', 'epaisseur IS NULL OR epaisseur > 0')


def downgrade() -> None:
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_graphique_epaisseur', type_='check')
        batch_op.drop_column('ferme')
        batch_op.drop_column('style')
        batch_op.drop_column('epaisseur')
        batch_op.drop_column('points')
        batch_op.drop_column('y2')
        batch_op.drop_column('x2')

    with op.batch_alter_table('page', schema=None) as batch_op:
        batch_op.drop_column('formulaire')

    table = _placement_symbole()
    table.append_column(sa.Column('conducteurs', sa.Integer(), nullable=True))
    table.append_constraint(sa.CheckConstraint('conducteurs IS NULL OR conducteurs > 0', name='ck_placement_conducteurs'))
    with op.batch_alter_table('placement_symbole', schema=None, copy_from=table) as batch_op:
        batch_op.drop_constraint('ck_placement_conducteurs', type_='check')
        batch_op.drop_column('conducteurs')

    with op.batch_alter_table('symbole', schema=None) as batch_op:
        batch_op.drop_column('representation')


def _placement_symbole() -> sa.Table:
    """La table `placement_symbole` telle que la laisse la révision 0001."""
    return sa.Table(
        'placement_symbole', sa.MetaData(),
        sa.Column('page_id', sa.Uuid(), nullable=False),
        sa.Column('fonction_id', sa.Uuid(), nullable=False),
        sa.Column('symbole_id', sa.Uuid(), nullable=False),
        sa.Column('x', sa.Float(), nullable=False),
        sa.Column('y', sa.Float(), nullable=False),
        sa.Column('rotation', sa.Integer(), nullable=False),
        sa.Column('miroir', sa.Boolean(), nullable=False),
        sa.Column('principal', sa.Boolean(), nullable=False),
        sa.Column('textes', TYPE_JSON, nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.CheckConstraint('rotation IN (0, 90, 180, 270)', name='ck_placement_rotation'),
        sa.ForeignKeyConstraint(['fonction_id'], ['fonction.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['page_id'], ['page.id'], ),
        sa.ForeignKeyConstraint(['symbole_id'], ['symbole.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
