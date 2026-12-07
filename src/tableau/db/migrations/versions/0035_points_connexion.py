"""Points de connexion comme EPLAN : désignations de point en double admises dans le modèle de fonctions d'un
article (deux « + » d'une alimentation). La contrainte d'unicité (modèle de fonction, désignation) de
`gabarit_point` est retirée ; les points se distinguent par leur rang (`ordre`).

Révision : 0035
Précédente : 0034
Créée le : 2026-11-17 10:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0035'
down_revision = '0034'
branch_labels = None
depends_on = None

NOM_PG = 'gabarit_point_gabarit_id_marquage_key'
"""Nom donné par PostgreSQL à la contrainte sans nom de la révision 0001."""


def _gabarit_point(unique: bool) -> sa.Table:
    """La table `gabarit_point` telle que la laisse la révision 0001, avec ou sans la contrainte d'unicité."""
    t = sa.Table(
        'gabarit_point', sa.MetaData(),
        sa.Column('gabarit_id', sa.Uuid(), nullable=False),
        sa.Column('marquage', sa.String(length=40), nullable=False),
        sa.Column('point_logique', sa.String(length=40), nullable=False),
        sa.Column('nature', sa.String(length=20), nullable=False),
        sa.Column('groupe', sa.String(length=60), nullable=True),
        sa.Column('ordre', sa.Integer(), nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(['gabarit_id'], ['gabarit_fonction.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    if unique:
        t.append_constraint(sa.UniqueConstraint('gabarit_id', 'marquage', name=NOM_PG))
    return t


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == 'sqlite':  # contrainte sans nom : la table est refaite sans elle
        with op.batch_alter_table('gabarit_point', recreate='always', copy_from=_gabarit_point(False)):
            pass
        return
    for u in sa.inspect(bind).get_unique_constraints('gabarit_point'):
        if sorted(u['column_names']) == ['gabarit_id', 'marquage']:
            op.drop_constraint(u['name'], 'gabarit_point', type_='unique')


def downgrade() -> None:
    # Avant 0035, une désignation est unique dans un modèle de fonction : les doublons prennent un suffixe (`+~2`).
    bind = op.get_bind()
    t = sa.table('gabarit_point', sa.column('id', sa.Uuid()), sa.column('gabarit_id', sa.Uuid()),
                 sa.column('marquage', sa.String()), sa.column('ordre', sa.Integer()))
    vus: dict[tuple, int] = {}
    for ident, gabarit, marquage, _ in bind.execute(sa.select(t.c.id, t.c.gabarit_id, t.c.marquage, t.c.ordre)
                                                    .order_by(t.c.gabarit_id, t.c.ordre)).all():
        k = vus[(gabarit, marquage)] = vus.get((gabarit, marquage), 0) + 1
        if k > 1:
            bind.execute(t.update().where(t.c.id == ident).values(marquage=f"{marquage}~{k}"[:40]))
    if bind.dialect.name == 'sqlite':
        with op.batch_alter_table('gabarit_point', recreate='always', copy_from=_gabarit_point(True)):
            pass
        return
    op.create_unique_constraint(NOM_PG, 'gabarit_point', ['gabarit_id', 'marquage'])
