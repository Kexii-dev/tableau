"""Fournitures (articles du projet sans appareil, E-13-080) : rattachement facultatif à une structure (`structure`,
texte `+S01` ou `=A1+S01` ; vide : le projet entier), remarque libre (`remarque`), et un article une seule fois **par
structure** (unicité sur projet, article et structure, la structure vide comptant comme une valeur). Les fournitures
existantes gardent une structure et une remarque vides.

La descente ne garde, pour un même article du projet, que la fourniture du projet entier (structure vide), à défaut
la première par structure : l'unicité d'avant (projet, article) n'admet qu'une ligne.

Révision : 0086
Précédente : 0085
Créée le : 2026-12-11 10:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0086'
down_revision = '0085'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('fourniture', schema=None) as batch_op:
        batch_op.add_column(sa.Column('structure', sa.String(length=200), nullable=False, server_default=''))
        batch_op.add_column(sa.Column('remarque', sa.Text(), nullable=False, server_default=''))
        batch_op.drop_constraint('uq_fourniture_article', type_='unique')
        batch_op.create_unique_constraint('uq_fourniture_article_structure', ['projet_id', 'article_id', 'structure'])


def downgrade() -> None:
    cx = op.get_bind()
    fourniture = sa.table('fourniture', sa.column('id', sa.Uuid()), sa.column('projet_id', sa.Uuid()),
                          sa.column('article_id', sa.Uuid()), sa.column('structure', sa.String()))
    gardes: set[tuple] = set()
    lignes = cx.execute(sa.select(fourniture.c.id, fourniture.c.projet_id, fourniture.c.article_id)
                        .order_by(fourniture.c.projet_id, fourniture.c.article_id, fourniture.c.structure)).all()
    for ident, projet, article in lignes:  # structure vide d'abord (tri), puis les autres : la première reste
        if (projet, article) in gardes:
            cx.execute(sa.delete(fourniture).where(fourniture.c.id == ident))
        gardes.add((projet, article))
    with op.batch_alter_table('fourniture', schema=None) as batch_op:
        batch_op.drop_constraint('uq_fourniture_article_structure', type_='unique')
        batch_op.create_unique_constraint('uq_fourniture_article', ['projet_id', 'article_id'])
        batch_op.drop_column('remarque')
        batch_op.drop_column('structure')
