"""Carry an already-invoiced driver fee onto a later group deal.

Revision ID: add_driver_fee_carry
Revises: add_admin_agent
Create Date: 2026-12-03
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision = 'add_driver_fee_carry'
down_revision = 'add_admin_agent'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    columns = {col['name'] for col in inspect(bind).get_columns('orders')}
    if 'driver_fee_carry_deal_id' not in columns:
        op.add_column('orders', sa.Column('driver_fee_carry_deal_id', sa.Integer(), nullable=True))
        op.create_index('ix_orders_driver_fee_carry_deal_id', 'orders', ['driver_fee_carry_deal_id'])
    if 'driver_fee_carry_amount' not in columns:
        op.add_column('orders', sa.Column('driver_fee_carry_amount', sa.Numeric(10, 2), nullable=True))
    if 'driver_fee_carry_note' not in columns:
        op.add_column('orders', sa.Column('driver_fee_carry_note', sa.String(255), nullable=True))


def downgrade():
    bind = op.get_bind()
    columns = {col['name'] for col in inspect(bind).get_columns('orders')}
    if 'driver_fee_carry_note' in columns:
        op.drop_column('orders', 'driver_fee_carry_note')
    if 'driver_fee_carry_amount' in columns:
        op.drop_column('orders', 'driver_fee_carry_amount')
    if 'driver_fee_carry_deal_id' in columns:
        op.drop_index('ix_orders_driver_fee_carry_deal_id', table_name='orders')
        op.drop_column('orders', 'driver_fee_carry_deal_id')
