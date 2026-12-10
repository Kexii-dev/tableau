"""Jeux de barres (écarts E-16-174, E-16-162 de la grille EPLAN) : objet d'implantation `jeu_barres` (le
« Sammelschienensystem » d'EPLAN : barres parallèles sur supports, de longueur variable), adaptateur de jeu de barres
d'un appareil placé (`placement_implantation.adaptateur_article_id`, le « Sammelschienenadapter ») et liaisons par
barre de phase (table `barre_phase` : peigne de phase entre disjoncteurs, la « Phasenschienenverbindung » de Pro Panel).

Révision : 0082
Précédente : 0081
Créée le : 2026-12-10 14:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0082'
down_revision = '0081'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')
TYPES_AVANT = ("type IN ('armoire', 'plaque', 'rail', 'goulotte', 'porte', 'decoupe', 'chemin', 'zone_interdite', 'entree_cable', "
               "'passage', 'plage')")
TYPES_APRES = ("type IN ('armoire', 'plaque', 'rail', 'goulotte', 'porte', 'decoupe', 'chemin', 'zone_interdite', 'entree_cable', "
               "'passage', 'plage', 'jeu_barres')")


def upgrade() -> None:
    with op.batch_alter_table('objet_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_implantation_type', type_='check')
        batch_op.create_check_constraint('ck_objet_implantation_type', TYPES_APRES)
    with op.batch_alter_table('placement_implantation', schema=None) as batch_op:
        batch_op.add_column(sa.Column('adaptateur_article_id', sa.Uuid(), nullable=True))
        batch_op.create_foreign_key('fk_placement_implantation_adaptateur_article', 'article', ['adaptateur_article_id'], ['id'])
    op.create_table(
        'barre_phase',
        sa.Column('projet_id', sa.Uuid(), nullable=False),
        sa.Column('designation', sa.String(length=60), nullable=False),
        sa.Column('article_id', sa.Uuid(), nullable=True),
        sa.Column('quantite', sa.Float(), nullable=False),
        sa.Column('points', JSON, nullable=False),
        sa.Column('proprietes', JSON, nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(['projet_id'], ['projet.id'], name='fk_barre_phase_projet', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['article_id'], ['article.id'], name='fk_barre_phase_article'),
        sa.PrimaryKeyConstraint('id', name='pk_barre_phase'),
        sa.UniqueConstraint('projet_id', 'designation', name='uq_barre_phase_designation'),
    )
    with op.batch_alter_table('barre_phase', schema=None) as batch_op:
        batch_op.create_index('ix_barre_phase_projet_id', ['projet_id'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('barre_phase', schema=None) as batch_op:
        batch_op.drop_index('ix_barre_phase_projet_id')
    op.drop_table('barre_phase')
    op.execute(sa.text("UPDATE placement_implantation SET rail_id = NULL WHERE rail_id IN "
                       "(SELECT id FROM objet_implantation WHERE type = 'jeu_barres')"))
    with op.batch_alter_table('placement_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('fk_placement_implantation_adaptateur_article', type_='foreignkey')
        batch_op.drop_column('adaptateur_article_id')
    op.execute(sa.text("DELETE FROM objet_implantation WHERE type = 'jeu_barres'"))
    with op.batch_alter_table('objet_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_objet_implantation_type', type_='check')
        batch_op.create_check_constraint('ck_objet_implantation_type', TYPES_AVANT)
