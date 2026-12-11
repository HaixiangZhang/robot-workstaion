<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { basicSetup } from 'codemirror'
import { EditorState } from '@codemirror/state'
import { EditorView } from '@codemirror/view'
import { yaml } from '@codemirror/lang-yaml'
import { HighlightStyle, syntaxHighlighting } from '@codemirror/language'
import { tags } from '@lezer/highlight'

const props = defineProps<{
  modelValue: string
  path: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
  cursor: [line: number, column: number]
}>()

const host = ref<HTMLElement>()
let view: EditorView | null = null
let syncing = false

const theme = EditorView.theme(
  {
    '&': {
      height: '100%',
      backgroundColor: 'transparent',
      color: 'var(--ink)',
      fontSize: '12.5px',
    },
    '.cm-scroller': {
      fontFamily: 'var(--font-mono)',
      lineHeight: '1.75',
    },
    '.cm-content': { padding: '14px 0', caretColor: 'var(--clay)' },
    '.cm-gutters': {
      border: 'none',
      backgroundColor: 'transparent',
      color: 'var(--muted)',
      paddingRight: '10px',
    },
    '.cm-activeLine': { backgroundColor: 'rgba(184, 92, 56, 0.055)' },
    '.cm-activeLineGutter': { backgroundColor: 'transparent', color: 'var(--clay)' },
    '&.cm-focused': { outline: 'none' },
    '.cm-selectionBackground, &.cm-focused .cm-selectionBackground, ::selection': {
      backgroundColor: 'var(--clay-soft) !important',
    },
    '.cm-cursor': { borderLeftColor: 'var(--clay)' },
    '.cm-searchMatch': { backgroundColor: 'var(--sage-soft)' },
  },
  { dark: false },
)

const highlight = HighlightStyle.define([
  { tag: tags.comment, color: '#9b958b', fontStyle: 'italic' },
  { tag: tags.propertyName, color: '#1e1d1a', fontWeight: '650' },
  { tag: tags.string, color: '#8a5a3b' },
  { tag: tags.number, color: '#4b6b53' },
  { tag: tags.bool, color: '#4b6b53' },
  { tag: tags.null, color: '#8c9199' },
  { tag: tags.atom, color: '#4b6b53' },
  { tag: tags.punctuation, color: '#7c776e' },
])

function build(content: string): EditorState {
  return EditorState.create({
    doc: content,
    extensions: [
      basicSetup,
      yaml(),
      theme,
      syntaxHighlighting(highlight),
      EditorView.updateListener.of((update) => {
        if (update.docChanged && !syncing) {
          emit('update:modelValue', update.state.doc.toString())
        }
        if (update.docChanged || update.selectionSet) {
          const head = update.state.selection.main.head
          const line = update.state.doc.lineAt(head)
          emit('cursor', line.number, head - line.from + 1)
        }
      }),
    ],
  })
}

function rebuild(content: string) {
  if (!view) return
  view.setState(build(content))
  const line = view.state.doc.lineAt(0)
  emit('cursor', line.number, 1)
}

function revealLine(line: number) {
  if (!view) return
  const target = Math.min(Math.max(line, 1), view.state.doc.lines)
  const info = view.state.doc.line(target)
  view.dispatch({
    selection: { anchor: info.from, head: info.to },
    scrollIntoView: true,
  })
  view.focus()
}

onMounted(() => {
  view = new EditorView({ state: build(props.modelValue), parent: host.value! })
})

onBeforeUnmount(() => {
  view?.destroy()
  view = null
})

watch(
  () => props.path,
  () => rebuild(props.modelValue),
)

watch(
  () => props.modelValue,
  (value) => {
    if (!view) return
    const current = view.state.doc.toString()
    if (value === current) return
    syncing = true
    view.dispatch({ changes: { from: 0, to: current.length, insert: value } })
    syncing = false
  },
)

defineExpose({ revealLine })
</script>

<template>
  <div ref="host" class="yaml-editor"></div>
</template>

<style scoped>
.yaml-editor {
  height: 100%;
  overflow: hidden;
}

.yaml-editor :deep(.cm-editor) {
  height: 100%;
}

.yaml-editor :deep(.cm-scroller) {
  overflow: auto;
}
</style>
