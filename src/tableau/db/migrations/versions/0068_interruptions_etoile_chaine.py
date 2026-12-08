"""Renvois d'interruption en étoile et en chaîne, comme EPLAN (lot B9) : source d'étoile
(`interruption.source_etoile`, « Sternquelle ») et affichage de tous les renvois (`interruption.tous_renvois`,
« Alle Querverweise anzeigen »).

Révision : 0068
Précédente : 0062
Créée le : 2026-12-08 23:30:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0068'
down_revision = '0062'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('interruption', schema=None) as batch_op:
        batch_op.add_column(sa.Column('source_etoile', sa.Boolean(), nullable=True))
        batch_op.add_column(sa.Column('tous_renvois', sa.Boolean(), nullable=True))
    op.execute(sa.text("UPDATE interruption SET source_etoile = false, tous_renvois = false"))
    # Les projets existants gardent leurs renvois « tous vers tous » là où la chaîne les changerait (plus de deux
    # interruptions de même clé dans un projet) : rien ne bouge sur les folios déjà imprimés.
    op.execute(sa.text(
        "UPDATE interruption SET tous_renvois = true WHERE id IN ("
        " SELECT i.id FROM interruption i JOIN page p ON p.id = i.page_id"
        " JOIN (SELECT p2.projet_id AS projet_id, i2.cle AS cle FROM interruption i2 JOIN page p2 ON p2.id = i2.page_id"
        "       GROUP BY p2.projet_id, i2.cle HAVING count(*) > 2) g ON g.projet_id = p.projet_id AND g.cle = i.cle)"))
    with op.batch_alter_table('interruption', schema=None) as batch_op:
        batch_op.alter_column('source_etoile', existing_type=sa.Boolean(), nullable=False)
        batch_op.alter_column('tous_renvois', existing_type=sa.Boolean(), nullable=False)


def downgrade() -> None:
    with op.batch_alter_table('interruption', schema=None) as batch_op:
        batch_op.drop_column('tous_renvois')
        batch_op.drop_column('source_etoile')
