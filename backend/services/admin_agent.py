"""One turn of the admin order agent. History comes from the thread in the database."""
import json

import requests
from flask import current_app

from models import db
from models.agent import AgentAction, AgentMessage, AgentThread
from services.admin_agent_tools import TOOL_LABELS, TOOL_SCHEMAS, dispatch_tool, load_skills

MAX_TOOL_ROUNDS = 12
MAX_HISTORY_MESSAGES = 16


class AgentUnavailable(Exception):
    pass


def transcribe_speech(audio_bytes, filename='speech.wav'):
    """Send a 16-bit PCM WAV to DeepSeek speech-to-text. Returns the transcript."""
    key = (current_app.config.get('DEEPSEEK_API_KEY') or '').strip()
    if not key:
        raise AgentUnavailable('还没有配置 DeepSeek API key')
    if len(audio_bytes) < 44 or audio_bytes[:4] != b'RIFF' or audio_bytes[8:12] != b'WAVE':
        raise ValueError('音频格式不对')
    if len(audio_bytes) > 8 * 1024 * 1024:
        raise ValueError('录音太长')
    base = (current_app.config.get('DEEPSEEK_BASE_URL') or 'https://api.deepseek.com').rstrip('/')
    response = requests.post(
        f'{base}/v1/tools/asr',
        headers={'Authorization': f'Bearer {key}'},
        files={'file': (filename, audio_bytes, 'audio/wav')},
        timeout=60,
    )
    if response.status_code >= 400:
        current_app.logger.error('DeepSeek ASR failed: %s %s', response.status_code, response.text[:300])
        raise AgentUnavailable('语音转写失败')
    return (response.json().get('text') or '').strip()


def complete_chat(messages, tools):
    """Call DeepSeek with thinking disabled. Tests replace this."""
    key = (current_app.config.get('DEEPSEEK_API_KEY') or '').strip()
    base = (current_app.config.get('DEEPSEEK_BASE_URL') or 'https://api.deepseek.com').rstrip('/')
    body = {
        'model': current_app.config.get('DEEPSEEK_MODEL') or 'deepseek-flash',
        'messages': messages,
        'thinking': {'type': 'disabled'},
    }
    if tools:
        body['tools'] = tools
    response = requests.post(
        f'{base}/chat/completions',
        headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'},
        json=body,
        timeout=60,
    )
    if response.status_code >= 400:
        current_app.logger.error('DeepSeek chat failed: %s %s', response.status_code, response.text[:300])
        raise AgentUnavailable('助手这次没有完成')
    message = response.json()['choices'][0]['message']
    tool_calls = []
    for call in message.get('tool_calls') or []:
        function = call.get('function') or {}
        tool_calls.append({
            'id': call.get('id'),
            'name': function.get('name'),
            'arguments': function.get('arguments') or '{}',
        })
    return {'content': message.get('content') or '', 'tool_calls': tool_calls}


def _load_facts(thread):
    row = (
        AgentMessage.query.filter_by(thread_id=thread.id, role='assistant')
        .order_by(AgentMessage.id.desc())
        .first()
    )
    if not row or not isinstance(row.tool_trace, list):
        return {}
    for step in reversed(row.tool_trace):
        if isinstance(step, dict) and step.get('name') == '_facts' and isinstance(step.get('facts'), dict):
            return dict(step['facts'])
    return {}


def _history_messages(thread):
    rows = (
        AgentMessage.query.filter_by(thread_id=thread.id)
        .order_by(AgentMessage.id.desc())
        .limit(MAX_HISTORY_MESSAGES)
        .all()
    )
    rows.reverse()
    messages = [{'role': 'system', 'content': load_skills()}]
    for row in rows:
        if row.role in ('user', 'assistant') and row.content:
            messages.append({'role': row.role, 'content': row.content})
    return messages


def run_turn(thread, user_text, actor_user_id, complete=None):
    """Append the user message, run tools, store the reply. Commits."""
    if not (current_app.config.get('DEEPSEEK_API_KEY') or '').strip() and complete is None:
        raise AgentUnavailable('还没有配置 DeepSeek API key')

    text = (user_text or '').strip()
    if not text:
        raise ValueError('空消息')

    user_message = AgentMessage(thread_id=thread.id, role='user', content=text)
    db.session.add(user_message)
    if not thread.title or thread.title == '新对话':
        thread.title = text[:40]
    db.session.flush()

    ctx = {
        'thread_id': thread.id,
        'actor_user_id': actor_user_id,
        'user_text': text,
        'action_ids': [],
        'facts': _load_facts(thread),
    }
    messages = _history_messages(thread)
    if ctx['facts']:
        messages[0]['content'] += (
            '\n\n这轮开始前已经确认的，可以直接接着用：\n'
            + json.dumps(ctx['facts'], ensure_ascii=False)
        )
    complete = complete or complete_chat
    traces = []
    reply = ''

    for _ in range(MAX_TOOL_ROUNDS):
        result = complete(messages, TOOL_SCHEMAS)
        tool_calls = result.get('tool_calls') or []
        if not tool_calls:
            reply = (result.get('content') or '').strip() or '没有得到回答。'
            break
        messages.append({
            'role': 'assistant',
            'content': result.get('content') or None,
            'tool_calls': [{
                'id': call['id'],
                'type': 'function',
                'function': {
                    'name': call['name'],
                    'arguments': call['arguments'] if isinstance(call['arguments'], str) else json.dumps(call['arguments'], ensure_ascii=False),
                },
            } for call in tool_calls],
        })
        for call in tool_calls:
            payload, raw = dispatch_tool(call['name'], call.get('arguments'), ctx)
            traces.append({
                'name': call['name'],
                'label': TOOL_LABELS.get(call['name'], call['name']),
                'summary': payload.get('summary') if isinstance(payload, dict) else '',
            })
            messages.append({
                'role': 'tool',
                'tool_call_id': call['id'],
                'content': raw,
            })
    else:
        reply = '查询步骤太多，请把问题拆短一点。'

    if ctx.get('facts'):
        traces.append({'name': '_facts', 'facts': ctx['facts']})

    assistant = AgentMessage(
        thread_id=thread.id,
        role='assistant',
        content=reply,
        tool_trace=traces,
        action_ids=list(ctx['action_ids']),
    )
    db.session.add(assistant)
    db.session.flush()
    if ctx['action_ids']:
        AgentAction.query.filter(AgentAction.id.in_(ctx['action_ids'])).update(
            {'message_id': assistant.id},
            synchronize_session=False,
        )
    db.session.commit()
    return assistant
