"""Admin agent threads, messages, and reversible actions

Revision ID: add_admin_agent
Revises: add_variant_description
Create Date: 2026-12-03

"""
from alembic import op
import sqlalchemy as sa


revision = 'add_admin_agent'
down_revision = 'add_variant_description'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'agent_threads',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=80), nullable=False),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_agent_threads_user_id', 'agent_threads', ['user_id'])
    op.create_index('ix_agent_threads_deleted_at', 'agent_threads', ['deleted_at'])

    op.create_table(
        'agent_messages',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('thread_id', sa.Integer(), nullable=False),
        sa.Column('role', sa.String(length=20), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('tool_trace', sa.JSON(), nullable=True),
        sa.Column('action_ids', sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(['thread_id'], ['agent_threads.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_agent_messages_thread_id', 'agent_messages', ['thread_id'])

    op.create_table(
        'agent_actions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('thread_id', sa.Integer(), nullable=False),
        sa.Column('message_id', sa.Integer(), nullable=True),
        sa.Column('actor_user_id', sa.Integer(), nullable=False),
        sa.Column('action_type', sa.String(length=40), nullable=False),
        sa.Column('target_type', sa.String(length=40), nullable=False),
        sa.Column('target_id', sa.Integer(), nullable=True),
        sa.Column('before_snapshot', sa.JSON(), nullable=False),
        sa.Column('after_snapshot', sa.JSON(), nullable=False),
        sa.Column('user_text', sa.Text(), nullable=True),
        sa.Column('undone_at', sa.DateTime(), nullable=True),
        sa.Column('undo_of_action_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['actor_user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['message_id'], ['agent_messages.id']),
        sa.ForeignKeyConstraint(['thread_id'], ['agent_threads.id']),
        sa.ForeignKeyConstraint(['undo_of_action_id'], ['agent_actions.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_agent_actions_thread_id', 'agent_actions', ['thread_id'])
    op.create_index('ix_agent_actions_message_id', 'agent_actions', ['message_id'])
    op.create_index('ix_agent_actions_actor_user_id', 'agent_actions', ['actor_user_id'])


def downgrade():
    op.drop_table('agent_actions')
    op.drop_table('agent_messages')
    op.drop_table('agent_threads')
