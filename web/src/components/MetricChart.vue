<script setup lang="ts">
import { computed } from 'vue'

import type { MetricPoint } from '../api/types'

const props = defineProps<{ metrics: MetricPoint[] }>()

const values = computed(() =>
  props.metrics.map((metric) => Number(metric.val_mse)).filter((value) => Number.isFinite(value)),
)

const points = computed(() => {
  const data = values.value
  if (data.length < 2) return ''
  const width = 600
  const height = 132
  const pad = 12
  const min = Math.min(...data)
  const max = Math.max(...data)
  const span = max - min || 1
  return data
    .map((value, index) => {
      const x = pad + (index * (width - pad * 2)) / (data.length - 1)
      const y = height - pad - ((value - min) / span) * (height - pad * 2)
      return `${x},${y}`
    })
    .join(' ')
})

const latest = computed(() =>
  values.value.length ? values.value[values.value.length - 1].toFixed(5) : '—',
)
</script>

<template>
  <div v-if="points" class="metric-chart">
    <svg viewBox="0 0 600 132" preserveAspectRatio="none" role="img" aria-label="验证 MSE 曲线">
      <line class="axis" x1="12" y1="120" x2="588" y2="120" />
      <polyline class="line" :points="points" />
    </svg>
    <div class="metric-meta"><span>验证 MSE</span><b>{{ latest }}</b></div>
  </div>
  <p v-else class="note">还没有可绘制的验证指标。BC 每 100 步写入一次 metrics.jsonl。</p>
</template>
