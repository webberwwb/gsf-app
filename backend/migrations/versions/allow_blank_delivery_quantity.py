"""Allow a delivery line quantity to stay blank until it is filled in.

Revision ID: allow_blank_delivery_qty
Revises: add_driver_fee_carry
"""
from alembic import op
import sqlalchemy as sa


revision = 'allow_blank_delivery_qty'
down_revision = 'add_driver_fee_carry'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('b_delivery_lines') as batch_op:
        batch_op.alter_column(
            'quantity',
            existing_type=sa.Numeric(10, 2),
            nullable=True,
        )


def downgrade():
    op.execute('UPDATE b_delivery_lines SET quantity = 0 WHERE quantity IS NULL')
    with op.batch_alter_table('b_delivery_lines') as batch_op:
        batch_op.alter_column(
            'quantity',
            existing_type=sa.Numeric(10, 2),
            nullable=False,
        )
