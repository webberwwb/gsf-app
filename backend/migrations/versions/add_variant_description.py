"""Add an optional description to product variations.

Revision ID: add_variant_description
Revises: seed_default_b_merchant
"""
from alembic import op
import sqlalchemy as sa


revision = 'add_variant_description'
down_revision = 'seed_default_b_merchant'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('product_variants') as batch_op:
        batch_op.add_column(sa.Column('description', sa.Text(), nullable=True))


def downgrade():
    with op.batch_alter_table('product_variants') as batch_op:
        batch_op.drop_column('description')
