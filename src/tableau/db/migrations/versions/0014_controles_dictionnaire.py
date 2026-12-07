"""Schémas de vérification réglables (schéma de contrôle du projet) et dictionnaire de traduction
du profil, comme les Prüflaufschemata et l'Übersetzung d'EPLAN

Révision : 0014
Précédente : 0013
Créée le : 2026-11-13 20:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0014'
down_revision = '0013'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('projet', schema=None) as batch_op:
        batch_op.add_column(sa.Column('schema_controle', sa.String(length=60), nullable=True))

    op.create_table(
        'entree_dictionnaire',
        sa.Column('profil_id', sa.Uuid(), nullable=False),
        sa.Column('langue', sa.String(length=10), nullable=False),
        sa.Column('cle', sa.String(length=500), nullable=False),
        sa.Column('source', sa.Text(), nullable=False),
        sa.Column('textes', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(['profil_id'], ['profil.id'], name='fk_entree_dictionnaire_profil'),
        sa.PrimaryKeyConstraint('id', name='pk_entree_dictionnaire'),
        sa.UniqueConstraint('profil_id', 'langue', 'cle', name='uq_entree_dictionnaire_cle'),
    )


def downgrade() -> None:
    op.drop_table('entree_dictionnaire')
    with op.batch_alter_table('projet', schema=None) as batch_op:
        batch_op.drop_column('schema_controle')
