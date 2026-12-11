<script setup lang="ts">
import { computed, ref } from 'vue'

import ConfigForm from '../components/ConfigForm.vue'
import CameraStream from '../components/CameraStream.vue'
import PageHeader from '../components/PageHeader.vue'
import { useExperiment } from '../composables/useExperiment'
import { errorMessage, formatValue } from '../lib/format'
import { getByPath, useConfigForm, type FieldSpec } from '../lib/config'

const fields: FieldSpec[] = [
  { key: 'robot.type', label: '机器人类型', placeholder: 'LeRobot 已注册类型' },
  { key: 'robot.plugin', label: '驱动包', placeholder: 'ilbench.hardware.dm_arm', help: '第三方设备通过 LeRobot 插件路径加载。' },
  { key: 'teleoperator.type', label: '遥操作类型', placeholder: 'LeRobot 已注册类型' },
  { key: 'record.fps', label: '采集频率', type: 'number', help: '必须与相机 fps 一致。' },
  { key: 'record.episodes', label: '轨迹数量', type: 'number' },
  { key: 'record.episode_time_s', label: '单条时长（秒）', type: 'number', help: '每条 episode 自动录制的时长。' },
  { key: 'record.reset_time_s', label: '复位时长（秒）', type: 'number', help: '换场景或复位阶段的时长。' },
  { key: 'record.resume', label: '续录已有数据集', type: 'boolean', help: 'dataset.root 已存在时必须开启，否则拒绝覆盖。' },
  { key: 'record.auto_inspect', label: '采集后自动检查', type: 'boolean', help: '生成 quality.json、split.json 和 manifest.json。' },
  { key: 'record.operator', label: '操作者', placeholder: '例如：张三' },
  { key: 'record.scene', label: '场景', placeholder: '例如：桌面左侧光照' },
  { key: 'record.notes', label: '备注', wide: true, placeholder: '异常情况、物体位置等' },
  { key: 'task.instruction', label: '任务指令', wide: true, placeholder: '例如：把方块放进盒子' },
  {
    key: 'robot.args',
    label: '机器人参数',
    type: 'json',
    wide: true,
    help: '串口、速度缩放、夹爪零位等设备参数。',
  },
  { key: 'teleoperator.args', label: '遥操作参数', type: 'json', wide: true },
  {
    key: 'camera.keys',
    label: '相机数据键',
    type: 'json',
    wide: true,
    help: '需要与数据集 feature 一致，例如 observation.images.USB Camera。',
  },
  {
    key: 'camera.devices',
    label: '相机设备',
    type: 'json',
    wide: true,
    help: '相机名称、设备节点、分辨率和 fps；名称要和相机数据键去前缀后一致。',
  },
]

const { studio, busy, message, validate, launch } = useExperiment('record')
const { values, collect } = useConfigForm(fields, computed(() => studio.config))
const confirmed = ref(false)
const streamCount = ref(-1)

async function check() {
  try {
    await validate(collect())
  } catch (cause) {
    message.value = errorMessage(cause)
  }
}

async function start() {
  if (!confirmed.value) {
    message.value = '请先确认现场安全。'
    return
  }
  try {
    await launch(collect(), { confirm: true })
  } catch (cause) {
    message.value = errorMessage(cause)
  }
}
</script>

<template>
  <PageHeader
    title="数据采集"
    description="连接真实机械臂和遥操作设备，采集带任务指令的演示数据。"
  >
    <template #actions>
      <RouterLink to="/inspect" class="btn ghost">导入已有数据集</RouterLink>
    </template>
  </PageHeader>

  <div class="wide-layout">
    <section class="panel">
      <header class="panel-head">
        <span class="panel-title">采集参数</span>
        <span class="tag" data-kind="shared">共用配置</span>
      </header>
      <div class="panel-body">
        <p v-if="!getByPath(studio.config, 'robot.type')" class="error-text robot-warning">
          robot.type 尚未配置。请先填写已注册的 LeRobot 机器人类型。
        </p>

        <ConfigForm :fields="fields" :values="values" :disabled="busy" />

        <div class="safety-line">
          <label class="check-row">
            <input v-model="confirmed" type="checkbox" />
            <span>我已确认急停可用、工作区无人，并准备好随时停止采集。</span>
          </label>
        </div>

        <div class="form-actions">
          <span class="form-message">{{ message }}</span>
          <button class="btn" type="button" :disabled="busy" @click="check">校验配置</button>
          <button class="btn primary" type="button" :disabled="busy || !confirmed" @click="start">
            {{ busy ? '正在提交…' : '开始采集' }}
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
          <p class="note stream-note">采集运行时会自动释放相机，请先停止预览再开始采集。</p>
        </div>
      </section>

      <div class="aside-grid">
        <section class="panel">
          <header class="panel-head"><span class="panel-title">数据集</span></header>
          <div class="panel-body">
            <div class="summary-list">
              <div>
                <span>repo_id</span>
                <b class="mono">{{ formatValue(getByPath(studio.config, 'dataset.repo_id')) }}</b>
              </div>
              <div>
                <span>root</span>
                <b class="mono">{{ formatValue(getByPath(studio.config, 'dataset.root')) }}</b>
              </div>
              <div>
                <span>任务</span>
                <b>{{ formatValue(getByPath(studio.config, 'task.instruction')) }}</b>
              </div>
            </div>
          </div>
        </section>

        <section class="panel">
          <header class="panel-head"><span class="panel-title">现场检查</span></header>
          <div class="panel-body">
            <ul class="check-list">
              <li>采集会连接真实机械臂并执行遥操作动作。</li>
              <li>确认急停可用、工作区无人、速度限制已设置。</li>
              <li>首次接臂先运行 <code>ilbench calibrate --side follower</code> 和 <code>--side leader</code>。</li>
              <li>可用 <code>ilbench hardware-check</code> 只读检查串口和电机。</li>
              <li>录制中可在「运行记录」页控制夹爪，或在终端执行 <code>ilbench gripper close</code>。</li>
              <li>异常 episode 会被质量检查标记，不要静默补帧。</li>
            </ul>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>

<style scoped>
.robot-warning {
  margin-bottom: 16px;
  padding: 9px 11px;
  border: 1px solid #d9b9b0;
  border-radius: 7px;
  background: var(--danger-soft);
}

.stream-note {
  margin-top: 10px;
}
</style>
