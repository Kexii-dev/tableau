"""Renvois, PDF et révisions, comme EPLAN : affichage des renvois croisés d'une représentation
(`placement_symbole.affichage_renvois`, `boite_noire.affichage_renvois` : « Querverweisanzeige ») ; hyperlien
d'un texte du dessin libre (`objet_graphique.lien`) ; vérifié / validé saisis dans les propriétés de la page
(`page.verifie_par`, `verifie_le`, `valide_par`, `valide_le`).

Révision : 0039
Précédente : 0038
Créée le : 2026-11-17 23:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0039'
down_revision = '0038'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('placement_symbole', schema=None) as batch_op:
        batch_op.add_column(sa.Column('affichage_renvois', sa.String(length=12), nullable=True))
    with op.batch_alter_table('boite_noire', schema=None) as batch_op:
        batch_op.add_column(sa.Column('affichage_renvois', sa.String(length=12), nullable=True))
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.add_column(sa.Column('lien', sa.String(length=500), nullable=True))
    with op.batch_alter_table('page', schema=None) as batch_op:
        batch_op.add_column(sa.Column('verifie_par', sa.String(length=120), nullable=True))
        batch_op.add_column(sa.Column('verifie_le', sa.Date(), nullable=True))
        batch_op.add_column(sa.Column('valide_par', sa.String(length=120), nullable=True))
        batch_op.add_column(sa.Column('valide_le', sa.Date(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('page', schema=None) as batch_op:
        batch_op.drop_column('valide_le')
        batch_op.drop_column('valide_par')
        batch_op.drop_column('verifie_le')
        batch_op.drop_column('verifie_par')
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.drop_column('lien')
    with op.batch_alter_table('boite_noire', schema=None) as batch_op:
        batch_op.drop_column('affichage_renvois')
    with op.batch_alter_table('placement_symbole', schema=None) as batch_op:
        batch_op.drop_column('affichage_renvois')
