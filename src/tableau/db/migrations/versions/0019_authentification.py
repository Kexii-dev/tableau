"""Authentification réseau, comme la connexion d'EPLAN : hachage du mot de passe et sessions

Révision : 0019
Précédente : 0018
Créée le : 2026-11-15 18:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0019'
down_revision = '0018'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('utilisateur', schema=None) as batch_op:
        batch_op.add_column(sa.Column('mot_de_passe', sa.String(length=255), nullable=True))
    op.create_table(
        'session_connexion',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('utilisateur_id', sa.Uuid(), nullable=False),
        sa.Column('empreinte', sa.String(length=64), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expire_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('dernier_usage_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('adresse', sa.String(length=100), nullable=True),
        sa.ForeignKeyConstraint(['utilisateur_id'], ['utilisateur.id'], name='fk_session_connexion_utilisateur',
                                ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='pk_session_connexion'),
        sa.UniqueConstraint('empreinte', name='uq_session_connexion_empreinte'),
    )


def downgrade() -> None:
    op.drop_table('session_connexion')
    with op.batch_alter_table('utilisateur', schema=None) as batch_op:
        batch_op.drop_column('mot_de_passe')
