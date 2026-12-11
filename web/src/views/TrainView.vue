<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'

import ConfigForm from '../components/ConfigForm.vue'
import PageHeader from '../components/PageHeader.vue'
import PolicySelect from '../components/PolicySelect.vue'
import type { Config } from '../api/types'
import { useExperiment } from '../composables/useExperiment'
import { useToast } from '../composables/useToast'
import { errorMessage, formatValue } from '../lib/format'
import { getByPath, useConfigForm, type FieldSpec } from '../lib/config'

const fields: FieldSpec[] = [
  { key: 'dataset.repo_id', label: '数据集 repo_id', placeholder: 'local/pick_place' },
  { key: 'dataset.root', label: '本地路径', placeholder: 'data/recordings/pick_place' },
  {
    key: 'dataset.split_file',
    label: '固定划分文件',
    wide: true,
    placeholder: '留空则按 dataset 配置比例划分',
  },
  { key: 'train.steps', label: '训练步数', type: 'number' },
  { key: 'train.batch_size', label: 'Batch size', type: 'number' },
  { key: 'train.lr', label: '学习率', type: 'number' },
  { key: 'train.device', label: '设备', type: 'select', options: ['cuda', 'cpu'] },
  { key: 'train.checkpoint_every', label: '保存间隔', type: 'number' },
  { key: 'train.resume', label: '恢复权重', wide: true, placeholder: '可选：checkpoint 路径' },
]

const { studio, busy, message, validate, launch } = useExperiment('train')
const toast = useToast()
const { values, collect } = useConfigForm(fields, computed(() => studio.config))
const extra = ref('{}')
const validated = ref<Config | null>(null)
const commandText = ref('')
const commandBusy = ref(false)
const terminalBusy = ref(false)

const shown = computed(() => validated.value ?? studio.config)

function parseExtra(): Record<string, unknown> {
  const text = extra.value.trim()
  if (!text) return {}
  let parsed: unknown
  try {
    parsed = JSON.parse(text)
  } catch {
    throw new Error('高级覆盖不是合法 JSON')
  }
  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
    throw new Error('高级覆盖必须是 JSON 对象')
  }
  return parsed as Record<string, unknown>
}

function overrides() {
  return { ...parseExtra(), ...collect() }
}

async function refreshCommand(changes: Record<string, unknown>) {
  commandBusy.value = true
  try {
    const result = await studio.command({ action: 'train', policy: studio.policy, overrides: changes })
    commandText.value = result.display
  } catch (cause) {
    message.value = errorMessage(cause)
  } finally {
    commandBusy.value = false
  }
}

onMounted(() => refreshCommand({}))
watch(() => studio.policy, () => {
  validated.value = null
  refreshCommand({})
})

async function start() {
  try {
    await launch(overrides())
  } catch (cause) {
    message.value = errorMessage(cause)
  }
}

async function check() {
  try {
    const changes = overrides()
    const config = await validate(changes)
    if (config) {
      validated.value = config
      await refreshCommand(changes)
    }
  } catch (cause) {
    message.value = errorMessage(cause)
  }
}

async function copyCommand() {
  if (!commandText.value) return
  try {
    await navigator.clipboard.writeText(commandText.value)
    message.value = '命令已复制。'
    toast.push('ok', '命令已复制')
  } catch {
    message.value = '复制失败，请手动选择命令。'
  }
}

async function openTerminal() {
  terminalBusy.value = true
  try {
    const result = await studio.terminal({
      action: 'train',
      policy: studio.policy,
      overrides: overrides(),
    })
    message.value = `已在 ${result.terminal} 中打开训练命令。`
  } catch (cause) {
    message.value = errorMessage(cause)
  } finally {
    terminalBusy.value = false
  }
}

function closeBrowser() {
  window.close()
  window.setTimeout(() => {
    if (!window.closed) {
      message.value = '浏览器不允许脚本关闭此页面，请手动关闭标签页。'
      toast.push('error', message.value)
    }
  }, 200)
}
</script>

<template>
  <PageHeader
    title="模型训练"
    description="用同一份数据划分训练策略。先跑少量步数验证链路，再开始正式训练。"
  >
    <template #actions>
      <PolicySelect />
      <RouterLink to="/jobs" class="btn ghost">运行记录</RouterLink>
    </template>
  </PageHeader>

  <div class="wide-layout">
    <section class="panel">
      <header class="panel-head">
        <span class="panel-title">训练参数</span>
        <span class="tag" data-kind="tune">可调参数</span>
      </header>
      <div class="panel-body">
        <ConfigForm :fields="fields" :values="values" :disabled="busy" />

        <label class="field wide extra-field">
          <span class="field-label">高级覆盖 <span class="tag" data-kind="shared">可选</span></span>
          <textarea v-model="extra" spellcheck="false" />
          <span class="field-hint">
            点分键 JSON，例如 <span class="inline-code">{"+train.extra.num_workers": 2}</span>。
            表单字段优先于这里的高级覆盖。
          </span>
        </label>

        <div class="form-actions">
          <span class="form-message">{{ message }}</span>
          <button class="btn" type="button" :disabled="busy" @click="check">校验配置</button>
          <button class="btn primary" type="button" :disabled="busy" @click="start">
            {{ busy ? '正在提交…' : '开始训练' }}
          </button>
        </div>
      </div>
    </section>

    <div class="wide-aside">
      <section class="panel">
        <header class="panel-head">
          <span class="panel-title">训练配置</span>
          <span class="tag" data-kind="policy">{{ studio.policy }}</span>
        </header>
        <div class="panel-body">
          <div class="summary-list">
            <div>
              <span>策略</span>
              <b class="mono">{{ studio.policy }}</b>
            </div>
            <div>
              <span>插件</span>
              <b class="mono">{{ formatValue(getByPath(shown, 'policy.plugin')) }}</b>
            </div>
            <div>
              <span>后端命令</span>
              <b class="mono">{{ formatValue(getByPath(shown, 'backend.train_command')) }}</b>
            </div>
            <div>
              <span>步数 / batch</span>
              <b class="mono">
                {{ formatValue(getByPath(shown, 'train.steps')) }} /
                {{ formatValue(getByPath(shown, 'train.batch_size')) }}
              </b>
            </div>
            <div>
              <span>学习率</span>
              <b class="mono">{{ formatValue(getByPath(shown, 'train.lr')) }}</b>
            </div>
            <div>
              <span>设备</span>
              <b class="mono">{{ formatValue(getByPath(shown, 'train.device')) }}</b>
            </div>
          </div>
        </div>
      </section>

      <section class="panel">
        <header class="panel-head">
          <span class="panel-title">命令行</span>
          <span class="tag" data-kind="shared">CLI</span>
        </header>
        <div class="panel-body">
          <div class="command-line">
            <code class="command-text">{{ commandBusy ? '生成中…' : commandText }}</code>
            <button class="btn" type="button" :disabled="!commandText || commandBusy" @click="copyCommand">
              复制
            </button>
          </div>
          <div class="command-actions">
            <button class="btn" type="button" :disabled="terminalBusy || commandBusy" @click="openTerminal">
              {{ terminalBusy ? '正在打开…' : '打开终端' }}
            </button>
            <button class="btn" type="button" @click="closeBrowser">关闭浏览器</button>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.extra-field {
  margin-top: 18px;
}

.command-line {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 11px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--bone);
}

.command-text {
  flex: 1;
  min-width: 0;
  overflow-x: auto;
  color: var(--ink-soft);
  font-family: var(--font-mono);
  font-size: 11.5px;
  white-space: nowrap;
}

.command-line .btn {
  flex: none;
  min-height: 28px;
  padding: 5px 10px;
  font-size: 11.5px;
}

.command-actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
}
</style>
