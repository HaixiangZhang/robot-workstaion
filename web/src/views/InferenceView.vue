<script setup lang="ts">
import { computed, ref } from 'vue'

import CameraStream from '../components/CameraStream.vue'
import ConfigForm from '../components/ConfigForm.vue'
import PageHeader from '../components/PageHeader.vue'
import { useExperiment } from '../composables/useExperiment'
import { errorMessage, formatValue } from '../lib/format'
import { getByPath, useConfigForm, type FieldSpec } from '../lib/config'

const fields: FieldSpec[] = [
  { key: 'dataset.repo_id', label: '数据集 repo_id', placeholder: 'local/pick_place' },
  { key: 'dataset.root', label: '本地路径', placeholder: 'data/recordings/pick_place' },
  { key: 'dataset.split_file', label: '固定划分文件', wide: true, placeholder: '可选' },
  {
    key: 'inference.checkpoint',
    label: 'Checkpoint 路径',
    wide: true,
    placeholder: 'BC 为 bc.pt，原生策略为 pretrained_model 目录',
  },
  { key: 'inference.device', label: '设备', type: 'select', options: ['cpu', 'cuda'] },
  { key: 'inference.max_steps', label: '最大测试帧数', type: 'number' },
  {
    key: 'inference.split',
    label: '测试划分',
    type: 'select',
    options: ['test', 'val', 'train'],
  },
]

const { studio, busy, message, validate, launch } = useExperiment('inference')
const { values, collect } = useConfigForm(fields, computed(() => studio.config))
const streamCount = ref(-1)

async function start() {
  const changes = collect()
  if (!changes['inference.checkpoint'] && !getByPath(studio.config, 'inference.checkpoint')) {
    message.value = '请填写 checkpoint 路径。'
    return
  }
  try {
    await launch(changes)
  } catch (cause) {
    message.value = errorMessage(cause)
  }
}

async function check() {
  try {
    await validate(collect())
  } catch (cause) {
    message.value = errorMessage(cause)
  }
}
</script>

<template>
  <PageHeader
    title="模型推理"
    description="在真实数据集的测试划分上做离线推理，输出预测、目标、MSE 和延迟。"
  >
    <template #actions>
      <RouterLink to="/jobs" class="btn ghost">运行记录</RouterLink>
    </template>
  </PageHeader>

  <div class="wide-layout">
    <section class="panel">
      <header class="panel-head">
        <span class="panel-title">推理参数</span>
        <span class="tag" data-kind="tune">可调参数</span>
      </header>
      <div class="panel-body">
        <ConfigForm :fields="fields" :values="values" :disabled="busy" />
        <div class="form-actions">
          <span class="form-message">{{ message }}</span>
          <button class="btn" type="button" :disabled="busy" @click="check">校验配置</button>
          <button class="btn primary" type="button" :disabled="busy" @click="start">
            {{ busy ? '正在提交…' : '开始推理' }}
          </button>
        </div>
      </div>
    </section>

    <div class="wide-aside">
      <section v-if="streamCount !== 0" class="panel">
        <header class="panel-head">
          <span class="panel-title">实时画面</span>
          <span class="tag" data-kind="shared">MJPEG</span>
        </header>
        <div class="panel-body">
          <CameraStream @availability="streamCount = $event" />
        </div>
      </section>

      <div class="aside-grid">
        <section class="panel">
          <header class="panel-head"><span class="panel-title">Checkpoint</span></header>
          <div class="panel-body">
            <div class="summary-list">
              <div>
                <span>当前路径</span>
                <b class="mono">{{ formatValue(getByPath(studio.config, 'inference.checkpoint')) }}</b>
              </div>
              <div>
                <span>策略</span>
                <b class="mono">{{ studio.policy }}</b>
              </div>
            </div>
            <p class="panel-note">
              BC 使用训练输出的 <span class="inline-code">bc.pt</span>；ACT、SmolVLA 等原生策略使用
              <span class="inline-code">pretrained_model</span> 目录。
            </p>
          </div>
        </section>

        <section class="panel">
          <header class="panel-head"><span class="panel-title">说明</span></header>
          <div class="panel-body">
            <ul class="check-list">
              <li>这一版只做离线推理，不向真实硬件下发动作。</li>
              <li>推理使用与训练一致的图像键、归一化和动作反归一化。</li>
              <li>模型输出必须是物理单位，安全门控不属于本页。</li>
            </ul>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>
