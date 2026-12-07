"""Révisions de page, vérifié et validé, message traité pour un seul schéma, textes libres multilingues,
comme EPLAN

Révision : 0024
Précédente : 0023
Créée le : 2026-11-16 18:00:00.000000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0024'
down_revision = '0023'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')
NOUVEAUX_DROITS = ("revision.verifier", "revision.valider")
ROLES = ("responsable", "administrateur")
"""Rôles livrés qui reçoivent les nouveaux droits (comme `tableau.droits.ROLES_PAR_DEFAUT`)."""


def _droits_des_roles(ajouter: bool) -> None:
    role = sa.table('role', sa.column('id', sa.Uuid()), sa.column('code', sa.String()), sa.column('droits', JSON))
    cx = op.get_bind()
    for id_, code, droits in cx.execute(sa.select(role.c.id, role.c.code, role.c.droits)).all():
        if code not in ROLES:
            continue
        actuels = list(droits or [])
        voulus = sorted(set(actuels) | set(NOUVEAUX_DROITS)) if ajouter else [d for d in actuels if d not in NOUVEAUX_DROITS]
        if voulus != actuels:
            cx.execute(role.update().where(role.c.id == id_).values(droits=voulus))


def upgrade() -> None:
    with op.batch_alter_table('revision', schema=None) as batch_op:
        batch_op.add_column(sa.Column('verifie_par', sa.String(length=120), nullable=True))
        batch_op.add_column(sa.Column('verifie_le', sa.Date(), nullable=True))
        batch_op.add_column(sa.Column('valide_par', sa.String(length=120), nullable=True))
        batch_op.add_column(sa.Column('valide_le', sa.Date(), nullable=True))
    op.create_table(
        'revision_page',
        sa.Column('revision_id', sa.Uuid(), nullable=False),
        sa.Column('page_id', sa.Uuid(), nullable=True),
        sa.Column('nom', sa.String(length=300), nullable=False),
        sa.Column('indice', sa.String(length=20), nullable=True),
        sa.Column('base_indice', sa.String(length=20), nullable=True),
        sa.Column('champs', JSON, nullable=False),
        sa.Column('verifie_par', sa.String(length=120), nullable=True),
        sa.Column('verifie_le', sa.Date(), nullable=True),
        sa.Column('valide_par', sa.String(length=120), nullable=True),
        sa.Column('valide_le', sa.Date(), nullable=True),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('cree_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cree_par', sa.String(length=120), nullable=False),
        sa.Column('modifie_le', sa.DateTime(timezone=True), nullable=False),
        sa.Column('modifie_par', sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(['revision_id'], ['revision.id'], name='fk_revision_page_revision', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['page_id'], ['page.id'], name='fk_revision_page_page', ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name='pk_revision_page'),
        sa.UniqueConstraint('revision_id', 'page_id', name='uq_revision_page'),
    )
    with op.batch_alter_table('message_traite', schema=None) as batch_op:
        batch_op.add_column(sa.Column('schema', sa.String(length=60), nullable=False, server_default=''))
        batch_op.drop_constraint('uq_message_traite', type_='unique')
        batch_op.create_unique_constraint('uq_message_traite', ['projet_id', 'regle', 'objet', 'message', 'schema'])
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.add_column(sa.Column('textes', JSON, nullable=True))
    _droits_des_roles(ajouter=True)


def downgrade() -> None:
    _droits_des_roles(ajouter=False)
    with op.batch_alter_table('objet_graphique', schema=None) as batch_op:
        batch_op.drop_column('textes')
    op.execute("DELETE FROM message_traite WHERE schema <> ''")
    with op.batch_alter_table('message_traite', schema=None) as batch_op:
        batch_op.drop_constraint('uq_message_traite', type_='unique')
        batch_op.create_unique_constraint('uq_message_traite', ['projet_id', 'regle', 'objet', 'message'])
        batch_op.drop_column('schema')
    op.drop_table('revision_page')
    with op.batch_alter_table('revision', schema=None) as batch_op:
        batch_op.drop_column('valide_le')
        batch_op.drop_column('valide_par')
        batch_op.drop_column('verifie_le')
        batch_op.drop_column('verifie_par')
