import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { api } from '../api/client'
import type {
  Artifacts,
  CommandPayload,
  CommandResult,
  Config,
  DatasetPreview,
  DatasetScan,
  GripperCommand,
  JobDetail,
  JobSummary,
  LaunchPayload,
  TerminalResult,
} from '../api/types'
import { errorMessage } from '../lib/format'

export const useStudio = defineStore('studio', () => {
  const policies = ref<string[]>([])
  const policy = ref('bc')
  const config = ref<Config>({})
  const jobs = ref<JobSummary[]>([])
  const loading = ref(false)
  const error = ref('')

  const running = computed(() => jobs.value.filter((job) => job.status === 'running'))

  async function init() {
    loading.value = true
    try {
      const [policyList, resolved, jobList] = await Promise.all([
        api.get<string[]>('/policies'),
        api.get<Config>(`/config?policy=${encodeURIComponent(policy.value)}`),
        api.get<JobSummary[]>('/jobs'),
      ])
      policies.value = policyList
      config.value = resolved
      jobs.value = jobList
      error.value = ''
    } catch (cause) {
      error.value = errorMessage(cause)
    } finally {
      loading.value = false
    }
  }

  async function loadConfig() {
    try {
      config.value = await api.get<Config>(`/config?policy=${encodeURIComponent(policy.value)}`)
      error.value = ''
    } catch (cause) {
      error.value = errorMessage(cause)
      throw cause
    }
  }

  async function setPolicy(value: string) {
    policy.value = value
    await loadConfig()
  }

  async function loadJobs() {
    try {
      jobs.value = await api.get<JobSummary[]>('/jobs')
    } catch (cause) {
      error.value = errorMessage(cause)
    }
  }

  async function launch(payload: LaunchPayload) {
    const job = await api.post<JobSummary>('/launch', payload)
    await loadJobs()
    return job
  }

  async function stop(id: string) {
    await api.post<{ ok: boolean }>('/stop', { id })
    await loadJobs()
  }

  async function setGripper(id: string, command: GripperCommand) {
    return api.post<{ ok: boolean; command: string; file: string }>(
      `/jobs/${encodeURIComponent(id)}/gripper`,
      { command },
    )
  }

  async function validate(overrides: Record<string, unknown>) {
    return api.post<Config>('/validate', { policy: policy.value, overrides })
  }

  async function command(payload: CommandPayload) {
    return api.post<CommandResult>('/command', payload)
  }

  async function terminal(payload: CommandPayload) {
    return api.post<TerminalResult>('/terminal', payload)
  }

  async function datasetPreview(payload: { policy: string; root?: string }) {
    return api.post<DatasetPreview>('/dataset/preview', payload)
  }

  async function scanDatasets() {
    return api.get<DatasetScan>('/dataset/scan')
  }

  async function artifacts() {
    return api.get<Artifacts>(`/artifacts?policy=${encodeURIComponent(policy.value)}`)
  }

  async function detail(id: string) {
    return api.get<JobDetail>(`/detail?id=${encodeURIComponent(id)}`)
  }

  return {
    policies,
    policy,
    config,
    jobs,
    loading,
    error,
    running,
    init,
    loadConfig,
    setPolicy,
    loadJobs,
    launch,
    stop,
    setGripper,
    validate,
    command,
    terminal,
    datasetPreview,
    scanDatasets,
    artifacts,
    detail,
  }
})
