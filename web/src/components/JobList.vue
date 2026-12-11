<script setup lang="ts">
import type { JobSummary } from '../api/types'
import { actionLabels, formatTime } from '../lib/format'
import StatusPill from './StatusPill.vue'

defineProps<{ jobs: JobSummary[]; selectedId?: string }>()
defineEmits<{ select: [id: string] }>()
</script>

<template>
  <div v-if="jobs.length" class="job-list">
    <button
      v-for="job in jobs"
      :key="job.id"
      class="job-row"
      :class="{ active: job.id === selectedId }"
      type="button"
      @click="$emit('select', job.id)"
    >
      <span class="job-main">
        <span class="job-title">
          {{ actionLabels[job.action] || job.action }}
          <span class="mono muted">{{ job.policy }}</span>
        </span>
        <span class="job-meta">{{ job.id }} · {{ formatTime(job.created) }}</span>
      </span>
      <StatusPill :status="job.status" />
    </button>
  </div>
  <div v-else class="empty">
    <strong>还没有运行记录</strong>
    <span>从数据采集或模型训练开始，任务会出现在这里。</span>
  </div>
</template>
