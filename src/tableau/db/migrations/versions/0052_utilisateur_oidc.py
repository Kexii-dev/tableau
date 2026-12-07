"""Compte OpenID Connect lié à l'utilisateur : `iss` et `sub` du jeton d'identité (OIDC Core § 5.7 : seul ce couple
est stable et unique ; `preferred_username` ou `email` ne servent qu'à la première connexion).

Révision : 0052
Précédente : 0051
Créée le : 2026-11-21 12:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0052'
down_revision = '0051'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('utilisateur', schema=None) as batch_op:
        batch_op.add_column(sa.Column('oidc_emetteur', sa.String(length=500), nullable=True))
        batch_op.add_column(sa.Column('oidc_sujet', sa.String(length=255), nullable=True))
        batch_op.create_unique_constraint('uq_utilisateur_oidc', ['oidc_emetteur', 'oidc_sujet'])


def downgrade() -> None:
    with op.batch_alter_table('utilisateur', schema=None) as batch_op:
        batch_op.drop_constraint('uq_utilisateur_oidc', type_='unique')
        batch_op.drop_column('oidc_sujet')
        batch_op.drop_column('oidc_emetteur')
