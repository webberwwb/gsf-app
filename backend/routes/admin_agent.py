"""Admin-only order agent chat. Threads belong to the admin who created them."""
from flask import Blueprint, current_app, jsonify, request

from models import db
from models.agent import AgentAction, AgentMessage, AgentThread
from models.base import utc_now
from models.user import User
from routes.admin import require_admin_auth
from services.admin_agent import AgentUnavailable, run_turn, transcribe_speech
from services.admin_agent_tools import apply_undo
from services.order_merge import MergeError

AGENT_ADMIN_EMAIL = 'info@digitelf.com'

admin_agent_bp = Blueprint('admin_agent', __name__)


def require_agent_admin():
    user_id, error_response, status_code = require_admin_auth()
    if error_response:
        return None, error_response, status_code
    user = User.query.get(user_id)
    email = (user.email or '').strip().lower() if user else ''
    if email != AGENT_ADMIN_EMAIL:
        return None, jsonify({'error': '没有权限'}), 403
    return user_id, None, None


def _thread_for(user_id, thread_id):
    return AgentThread.query.filter(
        AgentThread.id == thread_id,
        AgentThread.user_id == user_id,
        AgentThread.deleted_at.is_(None),
    ).first()


def _message_dict(message):
    data = message.to_dict()
    ids = data.get('action_ids') or []
    actions = AgentAction.query.filter(AgentAction.id.in_(ids)).all() if ids else []
    by_id = {action.id: action.to_dict() for action in actions}
    data['actions'] = [by_id[action_id] for action_id in ids if action_id in by_id]
    return data


@admin_agent_bp.route('/agent/threads', methods=['GET'])
def list_threads():
    user_id, error_response, status_code = require_agent_admin()
    if error_response:
        return error_response, status_code
    threads = (
        AgentThread.query.filter(
            AgentThread.user_id == user_id,
            AgentThread.deleted_at.is_(None),
        )
        .order_by(AgentThread.updated_at.desc(), AgentThread.id.desc())
        .limit(30)
        .all()
    )
    return jsonify({'threads': [thread.to_dict() for thread in threads]}), 200


@admin_agent_bp.route('/agent/threads', methods=['POST'])
def create_thread():
    user_id, error_response, status_code = require_agent_admin()
    if error_response:
        return error_response, status_code
    thread = AgentThread(user_id=user_id, title='新对话')
    db.session.add(thread)
    db.session.commit()
    return jsonify(thread.to_dict()), 201


@admin_agent_bp.route('/agent/threads/<int:thread_id>', methods=['GET'])
def get_thread(thread_id):
    user_id, error_response, status_code = require_agent_admin()
    if error_response:
        return error_response, status_code
    thread = _thread_for(user_id, thread_id)
    if not thread:
        return jsonify({'error': '对话不存在'}), 404
    messages = AgentMessage.query.filter_by(thread_id=thread.id).order_by(AgentMessage.id.asc()).all()
    payload = thread.to_dict()
    payload['messages'] = [_message_dict(message) for message in messages]
    return jsonify(payload), 200


@admin_agent_bp.route('/agent/threads/<int:thread_id>', methods=['DELETE'])
def delete_thread(thread_id):
    user_id, error_response, status_code = require_agent_admin()
    if error_response:
        return error_response, status_code
    thread = _thread_for(user_id, thread_id)
    if not thread:
        return jsonify({'error': '对话不存在'}), 404
    thread.deleted_at = utc_now()
    db.session.commit()
    return jsonify({'deleted_at': thread.deleted_at.isoformat(), 'id': thread.id}), 200


@admin_agent_bp.route('/agent/threads/<int:thread_id>/messages', methods=['POST'])
def post_message(thread_id):
    user_id, error_response, status_code = require_agent_admin()
    if error_response:
        return error_response, status_code
    thread = _thread_for(user_id, thread_id)
    if not thread:
        return jsonify({'error': '对话不存在'}), 404
    body = request.get_json(silent=True) or {}
    try:
        assistant = run_turn(thread, body.get('content') or '', user_id)
    except AgentUnavailable as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 503
    except ValueError as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Admin agent turn failed: {e}', exc_info=True)
        return jsonify({'error': '助手这次没有完成', 'message': str(e)}), 500
    return jsonify(_message_dict(assistant)), 200


@admin_agent_bp.route('/agent/transcribe', methods=['POST'])
def transcribe():
    _user_id, error_response, status_code = require_agent_admin()
    if error_response:
        return error_response, status_code
    upload = request.files.get('file')
    if not upload:
        return jsonify({'error': '没有录音'}), 400
    audio = upload.read(8 * 1024 * 1024 + 1)
    try:
        text = transcribe_speech(audio, upload.filename or 'speech.wav')
    except AgentUnavailable as e:
        return jsonify({'error': str(e)}), 503
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f'Admin agent transcribe failed: {e}', exc_info=True)
        return jsonify({'error': '语音转写失败'}), 500
    return jsonify({'text': text}), 200


@admin_agent_bp.route('/agent/actions/<int:action_id>/undo', methods=['POST'])
def undo_agent_action(action_id):
    user_id, error_response, status_code = require_agent_admin()
    if error_response:
        return error_response, status_code
    action = AgentAction.query.get(action_id)
    if not action:
        return jsonify({'error': '找不到这笔操作'}), 404
    thread = _thread_for(user_id, action.thread_id)
    if not thread:
        return jsonify({'error': '对话不存在'}), 404
    try:
        undo = apply_undo(action, user_id)
        db.session.commit()
    except MergeError as e:
        db.session.rollback()
        return jsonify({'error': e.message}), e.status_code
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Admin agent undo failed: {e}', exc_info=True)
        return jsonify({'error': '撤销失败', 'message': str(e)}), 500
    return jsonify(undo.to_dict()), 200
