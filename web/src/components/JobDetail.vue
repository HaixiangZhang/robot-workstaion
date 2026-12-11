<script setup lang="ts">
import { computed } from 'vue'

import type { GripperCommand, JobDetail } from '../api/types'
import { actionLabels, formatTime } from '../lib/format'
import { useToast } from '../composables/useToast'
import AppIcon from './AppIcon.vue'
import LogPanel from './LogPanel.vue'
import MetricChart from './MetricChart.vue'
import StatusPill from './StatusPill.vue'

const props = defineProps<{
  detail: JobDetail
  streamedLog?: string
  streaming?: boolean
}>()
defineEmits<{ stop: []; gripper: [command: GripperCommand] }>()

const toast = useToast()
const fullLog = computed(() => (props.detail.log || '') + (props.streamedLog || ''))
const running = computed(() => props.detail.job.status === 'running')
const recentMetrics = computed(() => props.detail.metrics.slice(-8))
const metricKeys = computed(() => (recentMetrics.value[0] ? Object.keys(recentMetrics.value[0]) : []))

async function copy(text: string) {
  try {
    await navigator.clipboard.writeText(text)
    toast.push('ok', '路径已复制')
  } catch {
    toast.push('error', '无法写入剪贴板')
  }
}
</script>

<template>
  <section class="panel job-detail">
    <header class="panel-head">
      <div>
        <div class="detail-title">
          {{ actionLabels[detail.job.action] || detail.job.action }}
          <span class="mono muted">{{ detail.job.policy }}</span>
        </div>
        <div class="detail-meta">{{ detail.job.id }} · {{ formatTime(detail.job.created) }}</div>
      </div>
      <div class="detail-actions">
        <StatusPill :status="detail.job.status" />
        <button v-if="running" class="btn danger" type="button" @click="$emit('stop')">
          <AppIcon name="stop" class="icon" />
          停止进程
        </button>
      </div>
    </header>

    <div class="panel-body job-detail-body">
      <details>
        <summary>实际执行命令</summary>
        <pre class="code-block">{{ detail.job.command.join(' ') }}</pre>
      </details>

      <div v-if="running && detail.job.action === 'record' && detail.job.gripper" class="gripper-bar">
        <div class="gripper-info">
          <span class="detail-section-title">夹爪控制</span>
          <span class="note">写入命令文件，驱动在下一帧读取，不会打断录制按键。</span>
        </div>
        <div class="gripper-actions">
          <button class="btn" type="button" @click="$emit('gripper', 'open')">张开</button>
          <button class="btn" type="button" @click="$emit('gripper', 'close')">闭合</button>
          <button class="btn ghost" type="button" @click="$emit('gripper', 'toggle')">切换</button>
        </div>
      </div>

      <LogPanel
        :text="fullLog"
        :live="running"
        :label="'var/jobs/' + detail.job.id + '/console.log'"
      />

      <div class="detail-grid">
        <section>
          <h3 class="detail-section-title">训练指标</h3>
          <MetricChart :metrics="detail.metrics" />
          <table v-if="recentMetrics.length" class="metrics-table">
            <thead>
              <tr>
                <th v-for="key in metricKeys" :key="key">{{ key }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(metric, index) in recentMetrics" :key="index">
                <td v-for="key in metricKeys" :key="key">{{ metric[key] }}</td>
              </tr>
            </tbody>
          </table>
        </section>

        <section>
          <h3 class="detail-section-title">输出文件</h3>
          <div v-if="detail.artifacts.length" class="artifact-list">
            <div v-for="path in detail.artifacts" :key="path" class="artifact-row">
              <span class="artifact-path" :title="path">{{ path }}</span>
              <button class="icon-btn" type="button" title="复制路径" @click="copy(path)">
                <AppIcon name="copy" />
              </button>
            </div>
          </div>
          <p v-else class="note">任务还没有输出文件。</p>
        </section>
      </div>
    </div>
  </section>
</template>

<style scoped>
.job-detail-body {
  display: grid;
  gap: 16px;
}

.detail-title {
  font-family: var(--font-display);
  font-size: 20px;
  font-weight: 520;
  line-height: 1.2;
}

.detail-meta {
  margin-top: 3px;
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 10.5px;
}

.detail-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.detail-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
  gap: 26px;
}

.detail-section-title {
  margin-bottom: 10px;
  color: var(--ink-soft);
  font-size: 12px;
  font-weight: 600;
}

.artifact-list {
  max-height: 280px;
  overflow: auto;
}

.gripper-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--bone);
}

.gripper-info {
  display: grid;
  gap: 3px;
}

.gripper-info .detail-section-title {
  margin-bottom: 0;
}

.gripper-actions {
  display: flex;
  gap: 8px;
}

@media (max-width: 1180px) {
  .detail-grid {
    grid-template-columns: 1fr;
  }
}
</style>
