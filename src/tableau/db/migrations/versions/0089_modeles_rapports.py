"""Modèles de rapports du projet (E-14-025), comme les « Auswertungsvorlagen » d'EPLAN : table `modele_rapport` (jeu
de réglages nommé : formulaire, filtre, structure, numéro de la première page, découpage) et `rapport.modele_id`
(le rapport créé depuis un modèle le suit à chaque « générer depuis les modèles » ; modèle supprimé : le rapport
reste, sans lien). Les rapports existants n'ont pas de modèle : rien ne change pour eux.

Révision : 0089
Précédente : 0088
Créée le : 2026-12-11 18:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0089'
down_revision = '0088'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'modele_rapport',
        sa.Column('projet_id', sa.Uuid(), nullable=False),
        sa.Column('nom', sa.String(length=60), nullable=False),
        sa.Column('formulaire', sa.String(length=60), nullable=False),
        sa.Column('filtre', sa.String(length=200), nullable=True),
        sa.Column('structure', sa.String(length=200), nullable=True),
        sa.Column('numero', sa.String(length=20), nullable=False),
        sa.Column('decoupage', sa.String(length=20), nullable=True),
        sa.Column('ordre', sa.Integer(), nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(['projet_id'], ['projet.id'], name='fk_modele_rapport_projet', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='pk_modele_rapport'),
        sa.UniqueConstraint('projet_id', 'nom', name='uq_modele_rapport_nom'),
    )
    with op.batch_alter_table('modele_rapport', schema=None) as batch_op:
        batch_op.create_index('ix_modele_rapport_projet_id', ['projet_id'], unique=False)
    with op.batch_alter_table('rapport', schema=None) as batch_op:
        batch_op.add_column(sa.Column('modele_id', sa.Uuid(), nullable=True))
        batch_op.create_foreign_key('fk_rapport_modele', 'modele_rapport', ['modele_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    with op.batch_alter_table('rapport', schema=None) as batch_op:
        batch_op.drop_constraint('fk_rapport_modele', type_='foreignkey')
        batch_op.drop_column('modele_id')
    with op.batch_alter_table('modele_rapport', schema=None) as batch_op:
        batch_op.drop_index('ix_modele_rapport_projet_id')
    op.drop_table('modele_rapport')
