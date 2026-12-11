<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'

const stateLabels = {
  connecting: '连接中',
  open: '已连接',
  closed: '已断开',
} as const

const output = ref('')
const input = ref('')
const state = ref<keyof typeof stateLabels>('connecting')
const outputEl = ref<HTMLElement | null>(null)
const inputEl = ref<HTMLInputElement | null>(null)

const MAX_OUTPUT = 200_000
let socket: WebSocket | null = null
let pending: string[] = []
let frame = 0

function clean(text: string) {
  return text
    .replace(/\x1b\][^\x07]*(\x07|\x1b\\)/g, '')
    .replace(/\x1b\[[0-?]*[ -/]*[@-~]/g, '')
    .replace(/\x1b[()][A-Za-z0-9]/g, '')
    .replace(/\r/g, '')
    .replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g, '')
}

function scrollToEnd() {
  if (frame) return
  frame = requestAnimationFrame(() => {
    frame = 0
    const element = outputEl.value
    if (element) element.scrollTop = element.scrollHeight
  })
}

function append(text: string) {
  output.value += clean(text)
  if (output.value.length > MAX_OUTPUT) {
    output.value = output.value.slice(-MAX_OUTPUT)
  }
  scrollToEnd()
}

function send(data: string) {
  if (socket?.readyState === WebSocket.OPEN) {
    socket.send(JSON.stringify({ type: 'input', data }))
  } else {
    pending.push(data)
  }
}

function connect() {
  disconnect()
  state.value = 'connecting'
  const protocol = location.protocol === 'https:' ? 'wss' : 'ws'
  const next = new WebSocket(`${protocol}://${location.host}/api/terminal/ws`)
  socket = next
  next.onopen = () => {
    state.value = 'open'
    append('\n[环境终端已连接]\n')
    const queued = pending
    pending = []
    for (const item of queued) send(item)
  }
  next.onmessage = (event) => {
    if (typeof event.data === 'string') append(event.data)
  }
  next.onclose = () => {
    state.value = 'closed'
    append('\n[环境终端已断开]\n')
  }
  next.onerror = () => {
    state.value = 'closed'
  }
}

function disconnect() {
  if (!socket) return
  socket.onclose = null
  socket.close()
  socket = null
}

function ensureConnected() {
  if (!socket || socket.readyState > WebSocket.OPEN) connect()
}

function submit() {
  const value = input.value
  input.value = ''
  ensureConnected()
  send(value + '\n')
  inputEl.value?.focus()
}

function run(command: string) {
  ensureConnected()
  send(command + '\n')
  inputEl.value?.focus()
}

function interrupt() {
  send('\u0003')
}

function clear() {
  output.value = ''
}

defineExpose({ run })

onMounted(connect)
onBeforeUnmount(() => {
  if (frame) cancelAnimationFrame(frame)
  disconnect()
})
</script>

<template>
  <div class="terminal-shell">
    <div class="terminal-head">
      <span class="terminal-state" :data-state="state">
        <i></i>{{ stateLabels[state] }}
      </span>
      <span class="terminal-cwd mono">项目根目录</span>
      <div class="terminal-actions">
        <button class="terminal-btn" type="button" title="发送 Ctrl+C" @click="interrupt">Ctrl+C</button>
        <button class="terminal-btn" type="button" @click="clear">清屏</button>
        <button class="terminal-btn" type="button" @click="connect">重连</button>
      </div>
    </div>

    <pre ref="outputEl" class="terminal-output">{{ output }}<span class="terminal-caret">_</span></pre>

    <form class="terminal-input-row" @submit.prevent="submit">
      <span class="terminal-prompt mono">$</span>
      <input
        ref="inputEl"
        v-model="input"
        class="terminal-input mono"
        type="text"
        spellcheck="false"
        autocomplete="off"
        autocapitalize="off"
        placeholder="输入命令后回车"
      />
      <button class="terminal-btn solid" type="submit">发送</button>
    </form>
  </div>
</template>

<style scoped>
.terminal-shell {
  display: grid;
  overflow: hidden;
  border-radius: var(--radius-sm);
  background: #1e1d1a;
}

.terminal-head {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 12px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.09);
  color: rgba(245, 243, 238, 0.58);
  font-family: var(--font-mono);
  font-size: 10.5px;
}

.terminal-state {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: #b9b3a7;
}

.terminal-state i {
  width: 5px;
  height: 5px;
  border-radius: 999px;
  background: var(--amber);
}

.terminal-state[data-state='open'] i {
  background: #8faf89;
}

.terminal-state[data-state='closed'] i {
  background: #b05a4d;
}

.terminal-cwd {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.terminal-actions {
  display: flex;
  gap: 4px;
  margin-left: auto;
}

.terminal-btn {
  padding: 4px 8px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 5px;
  background: transparent;
  color: rgba(245, 243, 238, 0.7);
  font-family: var(--font-mono);
  font-size: 10.5px;
  line-height: 1.4;
  cursor: pointer;
}

.terminal-btn:hover {
  border-color: rgba(255, 255, 255, 0.28);
  color: #f5f3ee;
}

.terminal-btn.solid {
  border-color: var(--clay);
  background: var(--clay);
  color: #1e1d1a;
}

.terminal-output {
  height: 450px;
  margin: 0;
  padding: 14px;
  overflow: auto;
  color: #e8e4da;
  font-family: var(--font-mono);
  font-size: 11.5px;
  line-height: 1.62;
  white-space: pre-wrap;
  word-break: break-word;
}

.terminal-caret {
  display: inline-block;
  width: 0.55em;
  color: #c9c3b7;
  animation: terminal-blink 1.1s steps(1) infinite;
}

.terminal-input-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.09);
  background: #14130f;
}

.terminal-prompt {
  color: var(--clay);
  font-size: 12px;
}

.terminal-input {
  flex: 1;
  min-width: 0;
  border: 0;
  background: transparent;
  color: #e8e4da;
  font-size: 12px;
  outline: none;
}

.terminal-input::placeholder {
  color: rgba(245, 243, 238, 0.32);
}

@keyframes terminal-blink {
  0%,
  55% {
    opacity: 1;
  }
  56%,
  100% {
    opacity: 0;
  }
}

@media (max-width: 900px) {
  .terminal-output {
    height: 340px;
  }
}
</style>
