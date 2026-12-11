<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import type { GripperCommand, JobDetail as JobDetailData } from '../api/types'
import { openJobStream } from '../api/stream'
import AppIcon from '../components/AppIcon.vue'
import JobDetail from '../components/JobDetail.vue'
import JobList from '../components/JobList.vue'
import PageHeader from '../components/PageHeader.vue'
import { useToast } from '../composables/useToast'
import { errorMessage } from '../lib/format'
import { useStudio } from '../stores/studio'

const studio = useStudio()
const route = useRoute()
const router = useRouter()
const toast = useToast()

const selectedId = ref(typeof route.query.id === 'string' ? route.query.id : '')
const detail = ref<JobDetailData | null>(null)
const streamedLog = ref('')
const streaming = ref(false)
const detailLoading = ref(false)

let closeStream: (() => void) | null = null
let detailTimer: number | null = null
let listTimer: number | null = null

function stopStream() {
  closeStream?.()
  closeStream = null
  streaming.value = false
}

function isRunning() {
  return detail.value?.job.status === 'running'
}

async function loadDetail(id = selectedId.value) {
  if (!id) {
    detail.value = null
    return
  }
  detailLoading.value = true
  try {
    const data = await studio.detail(id)
    detail.value = data
    if (data.job.status !== 'running') {
      stopStream()
      streamedLog.value = ''
    }
  } catch (cause) {
    detail.value = null
    toast.push('error', errorMessage(cause))
  } finally {
    detailLoading.value = false
  }
}

function startStream() {
  stopStream()
  const job = detail.value
  if (!selectedId.value || !job) return
  const offset = new Blob([job.log || '']).size
  streaming.value = true
  closeStream = openJobStream(selectedId.value, offset, {
    onChunk: (chunk) => {
      streamedLog.value += chunk
    },
    onEnd: async () => {
      streaming.value = false
      streamedLog.value = ''
      await loadDetail()
      await studio.loadJobs()
    },
    onError: async () => {
      streaming.value = false
      streamedLog.value = ''
      await loadDetail()
    },
  })
}

async function selectJob(id: string) {
  if (selectedId.value === id) return
  selectedId.value = id
  await router.replace({ path: '/jobs', query: { id } })
}

async function stopJob() {
  if (!selectedId.value) return
  try {
    await studio.stop(selectedId.value)
    toast.push('info', '已发送停止信号')
    await loadDetail()
    await studio.loadJobs()
  } catch (cause) {
    toast.push('error', errorMessage(cause))
  }
}

async function refresh() {
  await studio.loadJobs()
  if (selectedId.value) await loadDetail()
}

const gripperLabels: Record<GripperCommand, string> = {
  open: '张开',
  close: '闭合',
  toggle: '切换',
}

async function setGripper(command: GripperCommand) {
  if (!selectedId.value) return
  try {
    await studio.setGripper(selectedId.value, command)
    toast.push('ok', `夹爪命令已发送：${gripperLabels[command]}`)
  } catch (cause) {
    toast.push('error', errorMessage(cause))
  }
}

watch(
  selectedId,
  async (id) => {
    stopStream()
    streamedLog.value = ''
    detail.value = null
    if (!id) return
    await loadDetail(id)
    if (isRunning()) startStream()
  },
  { immediate: true },
)

watch(
  () => route.query.id,
  (value) => {
    const id = typeof value === 'string' ? value : ''
    if (id && id !== selectedId.value) selectedId.value = id
  },
)

onMounted(async () => {
  await studio.loadJobs()
  listTimer = window.setInterval(() => studio.loadJobs(), 5000)
  detailTimer = window.setInterval(async () => {
    if (!selectedId.value || !detail.value) return
    try {
      const data = await studio.detail(selectedId.value)
      if (data.job.status !== 'running') {
        detail.value = data
        streamedLog.value = ''
        stopStream()
        await studio.loadJobs()
      } else {
        detail.value = { ...data, log: detail.value.log }
      }
    } catch {
      // Keep the last known detail during a transient refresh failure.
    }
  }, 3000)
})

onUnmounted(() => {
  stopStream()
  if (detailTimer) window.clearInterval(detailTimer)
  if (listTimer) window.clearInterval(listTimer)
})
</script>

<template>
  <PageHeader
    title="运行记录"
    description="查看真实进程状态、控制台输出、训练指标和产物路径。"
  >
    <template #actions>
      <button class="btn ghost" type="button" @click="refresh">
        <AppIcon name="refresh" class="icon" />
        刷新
      </button>
    </template>
  </PageHeader>

  <div class="jobs-layout">
    <section class="panel jobs-side">
      <header class="panel-head">
        <span class="panel-title">任务</span>
        <span class="mono muted">{{ studio.jobs.length }}</span>
      </header>
      <div class="panel-body tight">
        <JobList :jobs="studio.jobs" :selected-id="selectedId" @select="selectJob" />
      </div>
    </section>

    <section v-if="detail" class="jobs-main">
      <JobDetail
        :detail="detail"
        :streamed-log="streamedLog"
        :streaming="streaming"
        @stop="stopJob"
        @gripper="setGripper"
      />
    </section>

    <section v-else class="panel jobs-empty">
      <div class="empty">
        <strong>{{ detailLoading ? '正在读取任务…' : '选择一个任务' }}</strong>
        <span>左侧列表中的运行记录会在这里展开日志、指标和输出文件。</span>
      </div>
    </section>
  </div>
</template>

<style scoped>
.jobs-layout {
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr);
  gap: 20px;
  align-items: start;
}

.jobs-side {
  position: sticky;
  top: 88px;
  display: flex;
  flex-direction: column;
  max-height: calc(100vh - 112px);
}

.jobs-side .panel-body {
  overflow: auto;
}

.jobs-main {
  min-width: 0;
}

.jobs-empty {
  display: grid;
  min-height: 420px;
  place-items: center;
}

@media (max-width: 820px) {
  .jobs-layout {
    grid-template-columns: 1fr;
  }

  .jobs-side {
    position: static;
    max-height: none;
  }
}
</style>
