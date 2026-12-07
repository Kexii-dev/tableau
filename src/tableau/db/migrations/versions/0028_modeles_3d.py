"""Pro Panel, étape 4 : modèles 3D d'article (macros 3D d'EPLAN Pro Panel) — colonne `article.modele_3d` et fichiers
glTF binaire ou STL de la bibliothèque (`modele_3d`, un par empreinte)

Révision : 0028
Précédente : 0027
Créée le : 2026-11-17 14:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0028'
down_revision = '0027'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')


def upgrade() -> None:
    with op.batch_alter_table('article', schema=None) as batch_op:
        batch_op.add_column(sa.Column('modele_3d', JSON, nullable=True))
    op.create_table(
        'modele_3d',
        sa.Column('profil_id', sa.Uuid(), nullable=False),
        sa.Column('empreinte', sa.String(length=64), nullable=False),
        sa.Column('format', sa.String(length=4), nullable=False),
        sa.Column('taille', sa.Integer(), nullable=False),
        sa.Column('contenu', sa.LargeBinary(), nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(['profil_id'], ['profil.id'], name='fk_modele_3d_profil_id_profil'),
        sa.PrimaryKeyConstraint('id', name='pk_modele_3d'),
        sa.UniqueConstraint('profil_id', 'empreinte', name='uq_modele_3d_profil_id'),
    )


def downgrade() -> None:
    op.drop_table('modele_3d')
    with op.batch_alter_table('article', schema=None) as batch_op:
        batch_op.drop_column('modele_3d')
