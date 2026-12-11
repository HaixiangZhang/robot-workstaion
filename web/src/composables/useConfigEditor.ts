import { computed, onScopeDispose, reactive, ref } from 'vue'

import { api } from '../api/client'
import type {
  ConfigKind,
  ConfigParam,
  ConfigPatchResult,
  ConfigPreviewResult,
  ConfigWorkspace,
} from '../api/types'
import { errorMessage } from '../lib/format'
import { useToast } from './useToast'

export interface EditorFile {
  path: string
  name: string
  content: string
  saved: string
  hash: string
}

function kindOf(value: unknown): ConfigKind {
  if (value === null) return 'null'
  if (typeof value === 'boolean') return 'boolean'
  if (typeof value === 'number') return 'number'
  return 'string'
}

export function useConfigEditor() {
  const toast = useToast()
  const policy = ref('bc')
  const policies = ref<string[]>([])
  const params = ref<ConfigParam[]>([])
  const files = reactive<Record<string, EditorFile>>({})
  const tabs = ref<string[]>([])
  const activePath = ref('')
  const selectedPath = ref('')
  const loading = ref(false)
  const saving = ref(false)
  const previewError = ref('')
  const cursor = reactive({ line: 1, column: 1 })

  let timer = 0
  let sequence = 0

  const dirty = computed(() =>
    Object.values(files).filter((file) => file.content !== file.saved),
  )
  const activeFile = computed(() => files[activePath.value])
  const tabFiles = computed(() =>
    tabs.value
      .map((path) => files[path])
      .filter((file): file is EditorFile => Boolean(file)),
  )

  function openFile(path: string) {
    if (!files[path]) return
    if (!tabs.value.includes(path)) tabs.value.push(path)
    activePath.value = path
  }

  function closeTab(path: string) {
    const index = tabs.value.indexOf(path)
    if (index < 0) return
    tabs.value.splice(index, 1)
    if (activePath.value !== path) return
    const next = tabs.value[index] ?? tabs.value[index - 1] ?? ''
    activePath.value = next
  }

  async function load(target = policy.value) {
    loading.value = true
    try {
      const workspace = await api.get<ConfigWorkspace>(
        `/config/workspace?policy=${encodeURIComponent(target)}`,
      )
      policy.value = workspace.policy
      policies.value = workspace.policies
      params.value = workspace.params
      for (const key of Object.keys(files)) delete files[key]
      for (const source of workspace.files) {
        files[source.path] = {
          path: source.path,
          name: source.name,
          content: source.content,
          saved: source.content,
          hash: source.hash,
        }
      }
      tabs.value = tabs.value.filter((path) => files[path])
      if (!tabs.value.length) {
        const first = workspace.params[0]?.file ?? workspace.files[0]?.path
        if (first) tabs.value.push(first)
      }
      if (!tabs.value.includes(activePath.value)) activePath.value = tabs.value[0] ?? ''
      selectedPath.value = ''
      previewError.value = ''
    } catch (cause) {
      toast.push('error', errorMessage(cause))
    } finally {
      loading.value = false
    }
  }

  function select(param: ConfigParam) {
    selectedPath.value = param.path
    openFile(param.file)
  }

  function setContent(path: string, content: string) {
    const file = files[path]
    if (!file || file.content === content) return
    file.content = content
    schedulePreview()
  }

  async function patchParam(param: ConfigParam, raw: unknown) {
    const file = files[param.file]
    if (!file || !param.editable) return
    let value: unknown = raw
    if (param.kind === 'number') {
      const number = Number(raw)
      if (raw === '' || raw === null || Number.isNaN(number)) {
        toast.push('error', `${param.path} 需要数字`)
        return
      }
      value = number
    } else if (param.kind === 'boolean') {
      value = raw === true || raw === 'true'
    } else if (param.kind === 'null') {
      value = raw === '' || raw === 'null' ? null : raw
    }
    try {
      const result = await api.post<ConfigPatchResult>('/config/patch', {
        file: param.file,
        path: param.local_path,
        value,
        content: file.content,
      })
      file.content = result.content
      param.value = value
      param.kind = kindOf(value)
      param.line = result.line
      param.column = result.column
      schedulePreview()
    } catch (cause) {
      toast.push('error', errorMessage(cause))
    }
  }

  function schedulePreview() {
    window.clearTimeout(timer)
    timer = window.setTimeout(runPreview, 260)
  }

  async function runPreview() {
    if (!dirty.value.length) {
      previewError.value = ''
      return
    }
    const current = ++sequence
    try {
      const result = await api.post<ConfigPreviewResult>('/config/preview', {
        policy: policy.value,
        files: Object.fromEntries(dirty.value.map((file) => [file.path, file.content])),
      })
      if (current !== sequence) return
      previewError.value = result.ok ? '' : result.error ?? '配置不合法'
      if (result.ok && result.params) params.value = result.params
    } catch (cause) {
      if (current !== sequence) return
      previewError.value = errorMessage(cause)
    }
  }

  async function save() {
    if (!dirty.value.length || saving.value) return
    saving.value = true
    try {
      await api.post('/config/save', {
        policy: policy.value,
        files: dirty.value.map((file) => ({
          path: file.path,
          content: file.content,
          hash: file.hash,
        })),
      })
      toast.push('ok', '配置已保存，已备份到 var/config-backups')
      await load(policy.value)
    } catch (cause) {
      const message = errorMessage(cause)
      previewError.value = message
      toast.push('error', message)
    } finally {
      saving.value = false
    }
  }

  async function setPolicy(value: string) {
    if (value === policy.value) return
    if (dirty.value.length && !window.confirm('有未保存的修改，切换策略会丢弃它们。继续？')) return
    await load(value)
  }

  async function reload() {
    if (dirty.value.length && !window.confirm('有未保存的修改，重新加载会丢弃它们。继续？')) return
    await load(policy.value)
  }

  onScopeDispose(() => window.clearTimeout(timer))

  return {
    policy,
    policies,
    params,
    files,
    tabs,
    activePath,
    activeFile,
    tabFiles,
    selectedPath,
    loading,
    saving,
    previewError,
    dirty,
    cursor,
    load,
    select,
    openFile,
    closeTab,
    setContent,
    patchParam,
    save,
    setPolicy,
    reload,
  }
}
