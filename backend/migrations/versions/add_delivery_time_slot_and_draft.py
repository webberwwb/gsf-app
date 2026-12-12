"""Add delivery_time_slot column; draft is a status string (no schema enum).

Revision ID: add_delivery_time_slot
Revises: allow_blank_delivery_qty
Create Date: 2026-12-12
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision = 'add_delivery_time_slot'
down_revision = 'allow_blank_delivery_qty'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    order_cols = {col['name'] for col in inspector.get_columns('orders')}
    if 'delivery_time_slot' not in order_cols:
        op.add_column(
            'orders',
            sa.Column('delivery_time_slot', sa.String(32), nullable=True),
        )


def downgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    order_cols = {col['name'] for col in inspector.get_columns('orders')}
    if 'delivery_time_slot' in order_cols:
        op.drop_column('orders', 'delivery_time_slot')
