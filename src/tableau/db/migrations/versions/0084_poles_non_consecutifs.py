"""Pôles d'un jeu de barres pris par un appareil, consécutifs ou non (L1+N, L1+L3+N ; écart E-16-174 de la grille
EPLAN) : `placement_implantation.pole_debut` et `pole_nombre` (une plage consécutive) deviennent `poles_masque`, un bit
par pôle (bit 0 : L1… bit 4 : PE). Les plages déjà choisies sont reprises telles quelles (L2-L3 → 0b00110 = 6).
Descente : un ensemble non consécutif redevient la plage qui le couvre, du premier au dernier pôle (L1+N → L1-N), là où
l'appareil était déjà centré.

Révision : 0084
Précédente : 0083
Créée le : 2026-12-10 20:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = '0084'
down_revision = '0083'
branch_labels = None
depends_on = None

_table = sa.table('placement_implantation', sa.column('id', sa.Uuid()), sa.column('pole_debut', sa.Integer()),
                  sa.column('pole_nombre', sa.Integer()), sa.column('poles_masque', sa.Integer()))


def upgrade() -> None:
    with op.batch_alter_table('placement_implantation', schema=None) as batch_op:
        batch_op.add_column(sa.Column('poles_masque', sa.Integer(), nullable=True))
    cx = op.get_bind()
    lignes = cx.execute(sa.select(_table.c.id, _table.c.pole_debut, _table.c.pole_nombre)
                        .where(_table.c.pole_debut.is_not(None), _table.c.pole_nombre.is_not(None))).all()
    for ident, debut, nombre in lignes:
        masque = sum(1 << (k - 1) for k in range(int(debut), int(debut) + int(nombre)))
        cx.execute(sa.update(_table).where(_table.c.id == ident).values(poles_masque=masque))
    with op.batch_alter_table('placement_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_placement_implantation_poles', type_='check')
        batch_op.drop_column('pole_nombre')
        batch_op.drop_column('pole_debut')
        batch_op.create_check_constraint(
            'ck_placement_implantation_poles', "poles_masque IS NULL OR (poles_masque >= 1 AND poles_masque <= 31)")


def downgrade() -> None:
    with op.batch_alter_table('placement_implantation', schema=None) as batch_op:
        batch_op.drop_constraint('ck_placement_implantation_poles', type_='check')
        batch_op.add_column(sa.Column('pole_debut', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('pole_nombre', sa.Integer(), nullable=True))
    cx = op.get_bind()
    for ident, masque in cx.execute(sa.select(_table.c.id, _table.c.poles_masque).where(_table.c.poles_masque.is_not(None))).all():
        numeros = [k for k in range(1, 6) if int(masque) >> (k - 1) & 1]
        if numeros:
            cx.execute(sa.update(_table).where(_table.c.id == ident)
                       .values(pole_debut=numeros[0], pole_nombre=numeros[-1] - numeros[0] + 1))
    with op.batch_alter_table('placement_implantation', schema=None) as batch_op:
        batch_op.drop_column('poles_masque')
        batch_op.create_check_constraint(
            'ck_placement_implantation_poles',
            "(pole_debut IS NULL AND pole_nombre IS NULL) OR (pole_debut >= 1 AND pole_nombre >= 1 "
            "AND pole_debut + pole_nombre <= 6)")
