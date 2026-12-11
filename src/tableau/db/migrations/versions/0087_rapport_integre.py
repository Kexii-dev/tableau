"""Rapports intégrés (E-14-032), comme la sortie « placement manuel » des rapports d'EPLAN (« eingebettete
Auswertung ») : un objet graphique de type `rapport` posé dans une page de schéma montre le tableau d'un formulaire du
standard. `objet_graphique.filtre` : filtre de structure des données (`+S01`) ; `objet_graphique.donnees` : contenu
calculé à la pose puis par « actualiser les rapports ». Le formulaire est dans `contenu`, le cadre dans `largeur` et
`hauteur` : rien d'autre ne change, les objets existants gardent les deux colonnes vides.

La descente supprime les rapports intégrés (un objet de type `rapport` n'a pas de sens sans ces colonnes).

Révision : 0087
Précédente : 0086
Créée le : 2026-12-11 14:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0087'
down_revision = '0086'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')


def upgrade() -> None:
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.add_column(sa.Column('filtre', sa.String(length=200), nullable=True))
        batch_op.add_column(sa.Column('donnees', JSON, nullable=True))


def downgrade() -> None:
    op.execute("DELETE FROM objet_graphique WHERE type = 'rapport'")
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.drop_column('donnees')
        batch_op.drop_column('filtre')
