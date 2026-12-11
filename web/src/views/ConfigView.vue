<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'

import type { ConfigParam } from '../api/types'
import AppIcon from '../components/AppIcon.vue'
import ConfigTree from '../components/ConfigTree.vue'
import FileTabs from '../components/FileTabs.vue'
import PageHeader from '../components/PageHeader.vue'
import YamlEditor from '../components/YamlEditor.vue'
import { useConfigEditor } from '../composables/useConfigEditor'

const {
  policy,
  policies,
  params,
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
} = useConfigEditor()

const yaml = ref<InstanceType<typeof YamlEditor>>()
const dirtySet = computed(() => new Set(dirty.value.map((file) => file.path)))

async function choose(param: ConfigParam) {
  select(param)
  await nextTick()
  yaml.value?.revealLine(param.line)
}

function update(param: ConfigParam, value: string) {
  patchParam(param, value)
}

function onCursor(line: number, column: number) {
  cursor.line = line
  cursor.column = column
}

async function onPolicy(event: Event) {
  await setPolicy((event.target as HTMLSelectElement).value)
}

onMounted(() => load())
</script>

<template>
  <PageHeader
    title="配置中心"
    description="左侧参数树与右侧 YAML 源码双向联动。保存会直接改写 configs/ 下的文件，并自动备份到 var/config-backups。"
  >
    <template #actions>
      <label class="policy-pick">
        <span>策略</span>
        <select :value="policy" :disabled="loading || saving" @change="onPolicy">
          <option v-for="name in policies" :key="name" :value="name">{{ name }}</option>
        </select>
      </label>
      <button class="btn ghost" type="button" :disabled="loading || saving" @click="reload">
        <AppIcon name="refresh" class="icon" />
        重新加载
      </button>
      <button class="btn primary" type="button" :disabled="!dirty.length || saving" @click="save">
        {{ saving ? '保存中…' : dirty.length ? `保存全部 · ${dirty.length}` : '保存全部' }}
      </button>
    </template>
  </PageHeader>

  <div class="config-layout">
    <section class="panel tree-panel">
      <header class="panel-head">
        <span class="panel-title">参数</span>
        <span class="tree-meta">{{ params.length }} 项</span>
      </header>
      <div class="tree-body">
        <ConfigTree
          v-if="params.length"
          :params="params"
          :selected="selectedPath"
          @select="choose"
          @update="update"
        />
        <div v-else class="empty">
          <strong>暂无参数</strong>
          <span>{{ loading ? '正在读取配置…' : '检查 configs/ 是否完整' }}</span>
        </div>
      </div>
    </section>

    <section class="panel editor-panel">
      <FileTabs
        :files="tabFiles"
        :active="activePath"
        :dirty="dirtySet"
        @select="openFile"
        @close="closeTab"
      />
      <div class="editor-body">
        <YamlEditor
          v-if="activeFile"
          ref="yaml"
          :model-value="activeFile.content"
          :path="activeFile.path"
          @update:model-value="setContent(activeFile.path, $event)"
          @cursor="onCursor"
        />
        <div v-else class="empty">
          <strong>未打开文件</strong>
          <span>从左侧点击任意参数定位源码</span>
        </div>
      </div>
      <footer class="editor-status">
        <span class="status-path">{{ activeFile?.name || '—' }}</span>
        <span class="status-cursor">行 {{ cursor.line }} · 列 {{ cursor.column }}</span>
        <span v-if="dirty.length" class="status-dirty">{{ dirty.length }} 个文件未保存</span>
        <span v-if="previewError" class="status-error" :title="previewError">{{ previewError }}</span>
        <span v-else class="status-ok">{{ dirty.length ? '预览有效' : '已同步' }}</span>
      </footer>
    </section>
  </div>
</template>

<style scoped>
.config-layout {
  display: grid;
  grid-template-columns: 340px minmax(0, 1fr);
  gap: 18px;
  height: clamp(520px, calc(100vh - 250px), 920px);
}

.tree-panel,
.editor-panel {
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}

.tree-meta {
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 10.5px;
}

.tree-body {
  flex: 1;
  min-height: 0;
  padding: 8px 6px 12px;
  overflow: auto;
}

.editor-body {
  flex: 1;
  min-height: 0;
  background: var(--paper);
}

.editor-status {
  display: flex;
  align-items: center;
  gap: 14px;
  min-height: 34px;
  padding: 0 14px;
  border-top: 1px solid var(--line);
  color: var(--muted);
  font-size: 11px;
}

.status-path {
  overflow: hidden;
  max-width: 42%;
  font-family: var(--font-mono);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.status-cursor,
.status-dirty {
  flex: none;
}

.status-error {
  overflow: hidden;
  margin-left: auto;
  max-width: 46%;
  color: var(--danger);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.status-ok {
  flex: none;
  margin-left: auto;
  color: var(--sage);
}

.policy-pick {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--muted);
  font-size: 11.5px;
}

.policy-pick select {
  min-width: 100px;
  padding: 6px 26px 6px 9px;
  border: 1px solid var(--line-strong);
  border-radius: 7px;
  background-color: var(--paper);
  color: var(--ink);
  font-size: 12px;
  appearance: none;
  background-image: linear-gradient(45deg, transparent 50%, var(--muted) 50%),
    linear-gradient(135deg, var(--muted) 50%, transparent 50%);
  background-position: calc(100% - 13px) 13px, calc(100% - 9px) 13px;
  background-size: 4px 4px, 4px 4px;
  background-repeat: no-repeat;
}

.policy-pick select:disabled {
  opacity: 0.5;
}

@media (max-width: 1080px) {
  .config-layout {
    grid-template-columns: 1fr;
    height: auto;
  }

  .tree-panel {
    max-height: 360px;
  }

  .editor-panel {
    height: 560px;
  }
}
</style>
