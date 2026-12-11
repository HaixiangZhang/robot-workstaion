import { reactive, watch, type Ref } from 'vue'

export type FieldType = 'text' | 'number' | 'json' | 'select' | 'boolean'

export interface FieldSpec {
  key: string
  label: string
  type?: FieldType
  help?: string
  placeholder?: string
  options?: string[]
  wide?: boolean
}

export type FieldTag = 'policy' | 'tune' | 'shared'

export function getByPath(source: Record<string, any>, path: string): unknown {
  return path.split('.').reduce<any>((node, part) => (node == null ? undefined : node[part]), source)
}

export function fieldTag(key: string): FieldTag {
  if (/^(policy|processor|backend)\./.test(key)) return 'policy'
  if (/^(train|inference)\./.test(key)) return 'tune'
  return 'shared'
}

export function tagText(key: string): string {
  return { policy: '策略', tune: '调优', shared: '共享' }[fieldTag(key)]
}

export function useConfigForm(fields: FieldSpec[], config: Ref<Record<string, any>>) {
  const values = reactive<Record<string, any>>({})

  function reset() {
    for (const field of fields) {
      const raw = getByPath(config.value, field.key)
      values[field.key] = field.type === 'json' ? JSON.stringify(raw ?? {}, null, 2) : raw ?? ''
    }
  }

  watch(config, reset, { immediate: true, deep: true })

  function collect(): Record<string, unknown> {
    const result: Record<string, unknown> = {}
    for (const field of fields) {
      let value = values[field.key]
      if (field.type === 'json') {
        try {
          value = JSON.parse(value || '{}')
        } catch {
          throw new Error(`${field.label} 不是合法 JSON`)
        }
      }
      if (typeof value === 'string' && value.trim() === '') value = null
      const original = getByPath(config.value, field.key)
      if (JSON.stringify(value) !== JSON.stringify(original)) {
        result[field.key] = value
      }
    }
    return result
  }

  return { values, reset, collect }
}
