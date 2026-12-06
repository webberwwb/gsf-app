<template>
  <div class="agent-layer" @click.self="$emit('close')">
    <section class="agent-panel" role="dialog" aria-label="鸡仔助手">
      <header class="agent-head">
        <img class="chick" src="/logos/gsf-icon.png" alt="" />
        <h2>鸡仔助手</h2>
        <button type="button" class="icon-btn" aria-label="新对话" @click="startThread">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M11 5h2v6h6v2h-6v6h-2v-6H5v-2h6V5z" /></svg>
        </button>
        <button type="button" class="icon-btn" aria-label="删除对话" :disabled="!activeId" @click="removeThread(activeId)">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M9 3h6l1 2h4v2H4V5h4l1-2zm1 6h2v9h-2V9zm4 0h2v9h-2V9zM7 9h2v9H7V9z" /></svg>
        </button>
        <button type="button" class="icon-btn" aria-label="关闭" @click="$emit('close')">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M18.3 5.7 12 12l6.3 6.3-1.4 1.4L10.6 13.4 4.3 19.7 2.9 18.3 9.2 12 2.9 5.7 4.3 4.3l6.3 6.3 6.3-6.3z" /></svg>
        </button>
      </header>
      <div class="agent-body">
        <aside v-if="threads.length > 1" class="thread-list">
          <button
            v-for="thread in threads"
            :key="thread.id"
            type="button"
            class="thread-item"
            :class="{ active: thread.id === activeId }"
            @click="selectThread(thread.id)"
          >
            <span>{{ thread.title }}</span>
          </button>
        </aside>
        <div class="conversation">
          <div ref="scroll" class="messages">
            <p v-if="!messages.length && !sending && !error" class="empty">发团购，改库存，查订单</p>
            <article
              v-for="message in messages"
              :key="message.id || message.pending"
              class="bubble"
              :class="message.role"
            >
              <div v-if="message.role === 'assistant'" class="md" v-html="renderMarkdown(message.content)"></div>
              <p v-else>{{ message.content }}</p>
              <details v-if="traceLabel(message)">
                <summary>{{ traceLabel(message) }}</summary>
                <ul>
                  <template v-for="(step, index) in message.tool_trace" :key="index">
                    <li v-if="step.label">{{ step.label }}：{{ step.summary }}</li>
                  </template>
                </ul>
              </details>
              <div v-for="action in message.actions || []" :key="action.id" class="action-row">
                <span>{{ action.summary }}</span>
                <button
                  v-if="action.action_type !== 'undo' && !action.undone_at"
                  type="button"
                  :disabled="undoingId === action.id"
                  @click="undo(action.id)"
                >撤销</button>
                <span v-else-if="action.undone_at">已撤销</span>
              </div>
            </article>
            <p v-if="sending" class="hint">鸡仔思考中</p>
            <p v-if="error" class="error">{{ error }}</p>
          </div>
          <form class="composer" @submit.prevent="send">
            <textarea
              v-model="draft"
              rows="1"
              :placeholder="listening ? '正在听…' : transcribing ? '正在转成文字…' : '发团购，改库存，查订单'"
              @keydown="onComposerKeydown"
            />
            <div class="composer-actions">
              <button
                type="button"
                class="mic"
                :class="{ listening }"
                :aria-pressed="listening"
                :aria-label="listening ? '停止语音' : '语音输入'"
                :disabled="sending || transcribing"
                @click="toggleMic"
              >
                <svg v-if="!listening" viewBox="0 0 24 24" aria-hidden="true">
                  <path fill="currentColor" d="M12 14a3 3 0 0 0 3-3V6a3 3 0 1 0-6 0v5a3 3 0 0 0 3 3zm5-3a5 5 0 0 1-10 0H5a7 7 0 0 0 6 6.92V21h2v-3.08A7 7 0 0 0 19 11h-2z" />
                </svg>
                <svg v-else viewBox="0 0 24 24" aria-hidden="true">
                  <rect x="7" y="7" width="10" height="10" rx="2" fill="currentColor" />
                </svg>
              </button>
              <button type="submit" :disabled="sending || !draft.trim()">发送</button>
            </div>
          </form>
        </div>
      </div>
    </section>
  </div>
</template>

<script>
import apiClient from '../api/client'
import { Marked } from 'marked'

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

const chatMarked = new Marked({ gfm: true, breaks: true })
chatMarked.use({
  renderer: {
    html({ text }) {
      return escapeHtml(text || '')
    },
    link({ href, title, tokens }) {
      const label = this.parser.parseInline(tokens)
      if (!/^(https?:|mailto:)/i.test(href || '')) return label
      const titleAttr = title ? ` title="${escapeHtml(title)}"` : ''
      return `<a href="${escapeHtml(href)}"${titleAttr} target="_blank" rel="noopener noreferrer">${label}</a>`
    }
  }
})

const RECORD_RATE = 16000
const MAX_RECORD_MS = 60000

function mergeFloat32(chunks) {
  const length = chunks.reduce((sum, chunk) => sum + chunk.length, 0)
  const merged = new Float32Array(length)
  let offset = 0
  chunks.forEach((chunk) => {
    merged.set(chunk, offset)
    offset += chunk.length
  })
  return merged
}

function downsample(samples, fromRate, toRate) {
  if (fromRate === toRate) return samples
  const ratio = fromRate / toRate
  const length = Math.round(samples.length / ratio)
  const result = new Float32Array(length)
  let offset = 0
  for (let i = 0; i < length; i += 1) {
    const next = Math.min(samples.length, Math.round((i + 1) * ratio))
    let sum = 0
    let count = 0
    for (let j = offset; j < next; j += 1) {
      sum += samples[j]
      count += 1
    }
    result[i] = count ? sum / count : 0
    offset = next
  }
  return result
}

function encodeWav(samples, sampleRate) {
  const buffer = new ArrayBuffer(44 + samples.length * 2)
  const view = new DataView(buffer)
  const write = (offset, text) => {
    for (let i = 0; i < text.length; i += 1) view.setUint8(offset + i, text.charCodeAt(i))
  }
  write(0, 'RIFF')
  view.setUint32(4, 36 + samples.length * 2, true)
  write(8, 'WAVE')
  write(12, 'fmt ')
  view.setUint32(16, 16, true)
  view.setUint16(20, 1, true)
  view.setUint16(22, 1, true)
  view.setUint32(24, sampleRate, true)
  view.setUint32(28, sampleRate * 2, true)
  view.setUint16(32, 2, true)
  view.setUint16(34, 16, true)
  write(36, 'data')
  view.setUint32(40, samples.length * 2, true)
  let offset = 44
  for (let i = 0; i < samples.length; i += 1) {
    const sample = Math.max(-1, Math.min(1, samples[i]))
    view.setInt16(offset, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true)
    offset += 2
  }
  return new Blob([buffer], { type: 'audio/wav' })
}

export default {
  name: 'AdminAgentPanel',
  emits: ['close'],
  data() {
    return {
      threads: [],
      activeId: null,
      messages: [],
      draft: '',
      sending: false,
      undoingId: null,
      error: '',
      listening: false,
      transcribing: false
    }
  },
  beforeUnmount() {
    this.stopListening()
  },
  async mounted() {
    await this.loadThreads()
    if (this.threads.length) {
      await this.selectThread(this.threads[0].id)
    } else {
      await this.startThread()
    }
  },
  methods: {
    traceLabel(message) {
      const labels = [...new Set((message.tool_trace || []).map(step => step.label).filter(Boolean))]
      return labels.length ? `查了${labels.join('、')}` : ''
    },
    renderMarkdown(content) {
      return chatMarked.parse(content || '', { async: false })
    },
    async loadThreads() {
      const { data } = await apiClient.get('/admin/agent/threads')
      this.threads = data.threads || []
    },
    async selectThread(id, force = false) {
      const pending = this.messages.some(message => message.pending)
      if (!force && id === this.activeId && this.messages.length && !pending) return
      this.activeId = id
      this.error = ''
      const { data } = await apiClient.get(`/admin/agent/threads/${id}`)
      this.messages = data.messages || []
      this.$nextTick(() => {
        const el = this.$refs.scroll
        if (el) el.scrollTop = el.scrollHeight
      })
    },
    async startThread() {
      const { data } = await apiClient.post('/admin/agent/threads')
      this.threads.unshift(data)
      await this.selectThread(data.id)
    },
    async removeThread(id) {
      await apiClient.delete(`/admin/agent/threads/${id}`)
      this.threads = this.threads.filter(thread => thread.id !== id)
      if (this.activeId === id) {
        this.messages = []
        this.activeId = null
        if (this.threads.length) await this.selectThread(this.threads[0].id)
        else await this.startThread()
      }
    },
    onComposerKeydown(event) {
      if (event.key !== 'Enter' || event.shiftKey || event.isComposing) return
      if (window.matchMedia('(max-width: 640px)').matches) return
      event.preventDefault()
      this.send()
    },
    toggleMic() {
      if (this.sending || this.transcribing) return
      if (this.listening) {
        if (this._recording) this.finishRecording()
        else this.stopListening()
        return
      }
      this.startListening()
    },
    startListening() {
      const Ctor = window.SpeechRecognition || window.webkitSpeechRecognition
      if (this.sending) return
      if (!Ctor) {
        this.startRecording()
        return
      }
      this.stopListening()
      const recognition = new Ctor()
      recognition.lang = 'zh-CN'
      recognition.interimResults = true
      recognition.continuous = true
      const base = this.draft && !/\s$/.test(this.draft) ? `${this.draft} ` : this.draft
      recognition.onresult = (event) => {
        let finalText = ''
        let interim = ''
        for (let i = 0; i < event.results.length; i += 1) {
          const chunk = event.results[i][0].transcript
          if (event.results[i].isFinal) finalText += chunk
          else interim += chunk
        }
        this.draft = `${base}${finalText}${interim}`
      }
      recognition.onerror = (event) => {
        if (event.error === 'aborted' || event.error === 'no-speech') return
        this.error = event.error === 'not-allowed' ? '需要允许麦克风' : '语音输入失败'
        this.listening = false
      }
      recognition.onend = () => {
        if (this._recognition !== recognition) return
        this._recognition = null
        this.listening = false
      }
      this._recognition = recognition
      this.listening = true
      this.error = ''
      try {
        recognition.start()
      } catch (err) {
        this._recognition = null
        this.listening = false
        this.error = '语音输入失败'
      }
    },
    async startRecording() {
      if (!window.isSecureContext || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        this.error = '手机需要用 https 打开才能使用麦克风'
        return
      }
      this.stopListening()
      this.listening = true
      this.error = ''
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
        const context = new (window.AudioContext || window.webkitAudioContext)()
        await context.resume()
        const source = context.createMediaStreamSource(stream)
        const processor = context.createScriptProcessor(4096, 1, 1)
        const gain = context.createGain()
        gain.gain.value = 0
        const chunks = []
        processor.onaudioprocess = (event) => {
          if (!this._recording) return
          chunks.push(new Float32Array(event.inputBuffer.getChannelData(0)))
        }
        source.connect(processor)
        processor.connect(gain)
        gain.connect(context.destination)
        this._recording = { stream, context, source, processor, gain, chunks, sampleRate: context.sampleRate }
        this._recordTimer = window.setTimeout(() => this.finishRecording(), MAX_RECORD_MS)
      } catch (err) {
        this.listening = false
        this.discardRecording()
        this.error = err && err.name === 'NotAllowedError' ? '需要允许麦克风' : '语音输入失败'
      }
    },
    discardRecording() {
      const recording = this._recording
      this._recording = null
      if (this._recordTimer) {
        window.clearTimeout(this._recordTimer)
        this._recordTimer = null
      }
      if (!recording) return null
      recording.processor.onaudioprocess = null
      try { recording.source.disconnect() } catch (err) { /* already stopped */ }
      try { recording.processor.disconnect() } catch (err) { /* already stopped */ }
      try { recording.gain.disconnect() } catch (err) { /* already stopped */ }
      recording.stream.getTracks().forEach(track => track.stop())
      recording.context.close().catch(() => {})
      return recording
    },
    async finishRecording() {
      const recording = this.discardRecording()
      this.listening = false
      if (!recording) return
      const samples = downsample(mergeFloat32(recording.chunks), recording.sampleRate, RECORD_RATE)
      if (samples.length < RECORD_RATE / 4) {
        this.error = '没听清，请再说一次'
        return
      }
      this.transcribing = true
      this.error = ''
      try {
        const form = new FormData()
        form.append('file', encodeWav(samples, RECORD_RATE), 'speech.wav')
        const { data } = await apiClient.post('/admin/agent/transcribe', form, {
          timeout: 60000,
          headers: { 'Content-Type': undefined }
        })
        const text = (data.text || '').trim()
        if (!text) {
          this.error = '没听清，请再说一次'
          return
        }
        this.draft = this.draft && !/\s$/.test(this.draft) ? `${this.draft} ${text}` : `${this.draft}${text}`
      } catch (err) {
        this.error = err.response?.data?.error || '语音转写失败'
      } finally {
        this.transcribing = false
      }
    },
    stopListening() {
      const recognition = this._recognition
      this._recognition = null
      this.listening = false
      this.discardRecording()
      if (!recognition) return
      recognition.onresult = null
      recognition.onerror = null
      recognition.onend = null
      try {
        recognition.stop()
      } catch (err) {
        /* already stopped */
      }
    },
    async send() {
      this.stopListening()
      const content = this.draft.trim()
      if (!content || this.sending || !this.activeId) return
      this.draft = ''
      this.error = ''
      this.messages.push({ role: 'user', content, pending: true })
      this.sending = true
      try {
        await apiClient.post(`/admin/agent/threads/${this.activeId}/messages`, { content })
        await this.loadThreads()
        await this.selectThread(this.activeId, true)
      } catch (err) {
        this.error = err.response?.data?.error || '发送失败'
        this.draft = content
        this.messages = this.messages.filter(message => !message.pending)
      } finally {
        this.sending = false
      }
    },
    async undo(actionId) {
      this.undoingId = actionId
      this.error = ''
      try {
        await apiClient.post(`/admin/agent/actions/${actionId}/undo`)
        await this.selectThread(this.activeId, true)
      } catch (err) {
        this.error = err.response?.data?.error || '撤销失败'
      } finally {
        this.undoingId = null
      }
    }
  }
}
</script>

<style scoped>
.agent-layer {
  position: fixed;
  inset: 0;
  z-index: 80;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: flex-end;
  padding: max(16px, env(safe-area-inset-top)) 16px max(16px, env(safe-area-inset-bottom));
  overflow: hidden;
  overscroll-behavior: none;
}
.agent-panel {
  width: min(720px, 100%);
  height: 100%;
  min-height: 0;
  background: var(--surface-card);
  color: var(--text-primary);
  display: flex;
  flex-direction: column;
  border: 1px solid var(--border-default);
  border-radius: 24px;
  overflow: hidden;
  box-shadow: 0px 11px 15px -7px rgba(0, 0, 0, 0.2), 0px 24px 38px 3px rgba(0, 0, 0, 0.14), 0px 9px 46px 8px rgba(0, 0, 0, 0.12);
}
.agent-head, .agent-body, .conversation {
  display: flex;
}
.agent-head {
  align-items: center;
  gap: 8px;
  height: 56px;
  min-height: 56px;
  flex: 0 0 56px;
  padding: 0 8px 0 16px;
  background: var(--surface-card);
  border-bottom: 1px solid var(--border-default);
  box-sizing: border-box;
}
.chick {
  width: 32px;
  height: 32px;
  object-fit: contain;
  flex: 0 0 32px;
}
.agent-head h2 {
  margin: 0;
  font-size: 1rem;
  font-weight: 600;
  flex: 1;
  min-width: 0;
}
.icon-btn, .action-row button {
  border: 0;
  background: transparent;
  color: var(--text-secondary);
  cursor: pointer;
  font: inherit;
  font-size: 14px;
  font-weight: 500;
  border-radius: 8px;
  transition: background 0.15s ease, color 0.15s ease;
}
.icon-btn {
  width: 40px;
  height: 40px;
  padding: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 40px;
}
.icon-btn svg {
  width: 22px;
  height: 22px;
  display: block;
}
.action-row button {
  height: 40px;
  padding: 0 10px;
}
.icon-btn:hover, .action-row button:hover {
  background: var(--surface-subtle);
  color: var(--text-primary);
}
.icon-btn:disabled {
  opacity: 0.35;
  cursor: default;
}
.agent-body {
  flex: 1;
  min-height: 0;
  min-width: 0;
  overflow: hidden;
}
.thread-list {
  width: 168px;
  padding: 8px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  border-right: 1px solid var(--border-default);
  background: var(--surface-page);
  overflow: auto;
  -webkit-overflow-scrolling: touch;
}
.thread-item {
  width: 100%;
  height: 36px;
  text-align: left;
  border: 0;
  border-radius: 10px;
  background: transparent;
  color: var(--text-secondary);
  padding: 0 10px;
  display: flex;
  align-items: center;
  cursor: pointer;
  font: inherit;
  font-size: 13px;
  box-sizing: border-box;
}
.thread-item.active {
  background: var(--brand-tint);
  color: var(--brand-ink);
  font-weight: 600;
}
.thread-item span:first-child {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.conversation {
  flex: 1;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
  flex-direction: column;
  background: var(--surface-page);
}
.messages {
  flex: 1;
  min-height: 0;
  overflow-x: hidden;
  overflow-y: auto;
  overscroll-behavior: contain;
  -webkit-overflow-scrolling: touch;
  padding: 16px;
  display: flex;
  flex-direction: column;
  color: var(--text-primary);
  font-size: 15px;
  line-height: 1.55;
}
.empty {
  margin: auto;
  color: var(--text-secondary);
  font-size: 15px;
  line-height: 1.5;
  text-align: center;
}
.bubble {
  align-self: flex-start;
  min-width: 0;
  max-width: min(90%, 520px);
  margin-bottom: 12px;
  padding: 10px 14px;
  border-radius: var(--md-radius-md);
  background: var(--surface-card);
  border: 1px solid var(--md-surface-variant);
  box-shadow: var(--md-elevation-1);
  color: var(--text-primary);
  font-size: 15px;
  line-height: 1.55;
  overflow-wrap: anywhere;
}
.bubble.user {
  align-self: flex-end;
  background: var(--brand-tint);
  border-color: var(--brand-tint-strong);
  color: var(--brand-ink);
}
.bubble > p {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
}
.bubble .md {
  min-width: 0;
}
.bubble .md :is(p, ul, ol) {
  margin: 0 0 0.55em;
}
.bubble .md :is(p, ul, ol):last-child {
  margin-bottom: 0;
}
.bubble .md ul,
.bubble .md ol {
  margin-left: 0;
  padding-left: 1.15em;
  list-style-position: inside;
}
.bubble .md li {
  margin: 0.15em 0;
}
.bubble .md :is(h1, h2, h3) {
  margin: 0.2em 0 0.4em;
  font-size: 15px;
  line-height: 1.4;
}
.bubble .md code {
  font-size: 13px;
  background: var(--surface-subtle);
  border-radius: 4px;
  padding: 0 4px;
}
.bubble .md pre {
  margin: 0 0 0.55em;
  padding: 8px;
  overflow: auto;
  background: var(--surface-subtle);
  border-radius: 8px;
  font-size: 13px;
}
.bubble .md a {
  color: var(--brand-ink);
}
.bubble details,
.bubble details li {
  color: var(--text-secondary);
  font-size: 13px;
  line-height: 1.45;
}
.action-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-top: 8px;
  font-size: 13px;
}
.composer {
  display: flex;
  flex: 0 0 auto;
  gap: 8px;
  align-items: stretch;
  padding: 12px 16px;
  background: var(--surface-subtle);
  border-top: 1px solid var(--border-default);
}
.composer-actions {
  display: flex;
  flex: 0 0 auto;
  gap: 8px;
  align-items: stretch;
}
.mic {
  flex: 0 0 44px;
  width: 44px;
  height: auto;
  align-self: stretch;
  border: 1px solid var(--border-default);
  border-radius: 24px;
  background: var(--surface-card);
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  padding: 0;
}
.mic svg {
  width: 20px;
  height: 20px;
  display: block;
}
.mic.listening {
  background: var(--brand-tint);
  border-color: var(--md-primary);
  color: var(--brand-ink);
  box-shadow: 0 0 0 3px var(--brand-focus);
}
.mic:disabled {
  opacity: 0.45;
  cursor: default;
}
.composer textarea {
  flex: 1;
  min-width: 0;
  height: 44px;
  resize: none;
  border: 1px solid var(--border-default);
  border-radius: 8px;
  background: var(--surface-card);
  color: var(--text-primary);
  padding: 10px 12px;
  font: inherit;
  font-size: 16px;
  line-height: 22px;
  box-sizing: border-box;
}
.composer textarea:focus {
  outline: none;
  border-color: var(--md-primary);
  box-shadow: 0 0 0 3px var(--brand-focus);
}
.composer textarea::placeholder {
  color: var(--text-secondary);
  font-size: 14px;
}
.composer button[type="submit"] {
  border: 0;
  background: var(--md-primary);
  color: var(--text-on-brand);
  border-radius: 24px;
  height: auto;
  align-self: stretch;
  min-width: 72px;
  padding: 0 16px;
  font: inherit;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.2s ease;
}
.composer button[type="submit"]:hover:not(:disabled) {
  background: var(--brand-hover);
}
.composer button[type="submit"]:disabled {
  opacity: 0.45;
  cursor: default;
}
.hint, .error {
  color: var(--text-secondary);
  font-size: 13px;
  line-height: 1.4;
  padding: 0 4px 8px;
}
.error {
  color: var(--warning-text);
}
@media (max-width: 640px) {
  .agent-layer {
    padding: 0;
    height: 100dvh;
    max-height: 100dvh;
  }
  .agent-panel {
    width: 100%;
    height: 100%;
    max-height: 100%;
    border: 0;
    border-radius: 0;
    box-shadow: none;
    padding-top: var(--app-safe-top, env(safe-area-inset-top, 0px));
    padding-right: env(safe-area-inset-right, 0px);
    padding-bottom: env(safe-area-inset-bottom, 0px);
    padding-left: env(safe-area-inset-left, 0px);
  }
  .composer button[type="submit"] {
    min-width: 64px;
    padding: 0 14px;
  }
  .agent-body {
    flex-direction: column;
  }
  .thread-list {
    flex-direction: row;
    align-items: center;
    width: 100%;
    height: 52px;
    flex: 0 0 52px;
    max-height: 52px;
    padding: 8px 12px;
    gap: 8px;
    border-right: 0;
    border-bottom: 1px solid var(--border-default);
    background: var(--surface-card);
    overflow-x: auto;
    overflow-y: hidden;
    touch-action: pan-x;
    overscroll-behavior-x: contain;
    scrollbar-width: none;
  }
  .thread-list::-webkit-scrollbar {
    display: none;
  }
  .thread-item {
    width: auto;
    flex: 0 0 auto;
    height: 32px;
    max-width: 168px;
    border: 1px solid var(--border-default);
    border-radius: 16px;
    background: var(--surface-subtle);
    padding: 0 12px;
  }
  .thread-item.active {
    border-color: var(--brand-tint-strong);
    background: var(--brand-tint);
  }
  .messages {
    padding: 12px;
  }
  .bubble {
    max-width: 100%;
  }
}
</style>
