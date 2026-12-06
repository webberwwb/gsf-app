"""Admin chat threads, messages, and reversible agent writes."""
from sqlalchemy import JSON

from models import db
from models.base import BaseModel


class AgentThread(BaseModel):
    __tablename__ = 'agent_threads'

    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    title = db.Column(db.String(80), nullable=False, default='新对话')
    deleted_at = db.Column(db.DateTime, nullable=True, index=True)

    messages = db.relationship(
        'AgentMessage',
        backref='thread',
        lazy=True,
        order_by='AgentMessage.id',
    )

    def to_dict(self):
        data = super().to_dict()
        data.update({
            'user_id': self.user_id,
            'title': self.title,
            'deleted_at': self.deleted_at.isoformat() if self.deleted_at else None,
        })
        return data


class AgentMessage(BaseModel):
    __tablename__ = 'agent_messages'

    thread_id = db.Column(db.Integer, db.ForeignKey('agent_threads.id'), nullable=False, index=True)
    role = db.Column(db.String(20), nullable=False)
    content = db.Column(db.Text, nullable=False, default='')
    tool_trace = db.Column(JSON, nullable=True)
    action_ids = db.Column(JSON, nullable=True)

    def to_dict(self):
        data = super().to_dict()
        data.update({
            'thread_id': self.thread_id,
            'role': self.role,
            'content': self.content,
            'tool_trace': self.tool_trace if isinstance(self.tool_trace, list) else [],
            'action_ids': self.action_ids if isinstance(self.action_ids, list) else [],
        })
        return data


class AgentAction(BaseModel):
    __tablename__ = 'agent_actions'

    thread_id = db.Column(db.Integer, db.ForeignKey('agent_threads.id'), nullable=False, index=True)
    message_id = db.Column(db.Integer, db.ForeignKey('agent_messages.id'), nullable=True, index=True)
    actor_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    action_type = db.Column(db.String(40), nullable=False)
    target_type = db.Column(db.String(40), nullable=False)
    target_id = db.Column(db.Integer, nullable=True)
    before_snapshot = db.Column(JSON, nullable=False)
    after_snapshot = db.Column(JSON, nullable=False)
    user_text = db.Column(db.Text, nullable=True)
    undone_at = db.Column(db.DateTime, nullable=True)
    undo_of_action_id = db.Column(db.Integer, db.ForeignKey('agent_actions.id'), nullable=True)

    def to_dict(self):
        data = super().to_dict()
        after = self.after_snapshot if isinstance(self.after_snapshot, dict) else {}
        data.update({
            'thread_id': self.thread_id,
            'message_id': self.message_id,
            'actor_user_id': self.actor_user_id,
            'action_type': self.action_type,
            'target_type': self.target_type,
            'target_id': self.target_id,
            'summary': after.get('summary') or self.action_type,
            'undone_at': self.undone_at.isoformat() if self.undone_at else None,
            'undo_of_action_id': self.undo_of_action_id,
        })
        return data
