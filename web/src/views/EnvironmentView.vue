<script setup lang="ts">
import { ref } from 'vue'

import PageHeader from '../components/PageHeader.vue'
import TerminalPanel from '../components/TerminalPanel.vue'
import { useToast } from '../composables/useToast'

const toast = useToast()
const terminal = ref<InstanceType<typeof TerminalPanel> | null>(null)

const groups = [
  {
    label: 'Python 环境',
    items: [
      {
        title: '检查解释器',
        description: '查看当前 Python 路径和版本',
        command: 'which python && python -V',
      },
      {
        title: '检查关键依赖',
        description: '验证 ilbench、lerobot、torch、fastapi 可导入',
        command: `PYTHONPATH=src python -c "import ilbench, lerobot, torch, fastapi; print('依赖导入正常')"`,
      },
      {
        title: '检查 pip 依赖',
        description: '检查已安装包是否存在冲突',
        command: 'python -m pip check',
      },
      {
        title: '新建 conda 环境',
        description: '创建名为 lerobot 的 Python 3.10 环境',
        command: 'conda create -n lerobot python=3.10 -y',
      },
      {
        title: '新建 venv 环境',
        description: '在项目根目录创建 .venv 并激活',
        command: 'python -m venv .venv && source .venv/bin/activate',
      },
      {
        title: '安装项目依赖',
        description: '以可编辑模式安装当前项目',
        command: 'python -m pip install -e .',
      },
    ],
  },
  {
    label: '硬件检查',
    items: [
      {
        title: '检查 USB 设备',
        description: '列出 USB 总线上的设备',
        command: 'lsusb',
      },
      {
        title: '检查串口',
        description: '查找 ttyUSB / ttyACM 设备节点',
        command: 'ls -l /dev/ttyUSB* /dev/ttyACM* 2>/dev/null || echo "未发现串口设备"',
      },
      {
        title: '检查摄像头',
        description: '查找 /dev/video* 设备节点',
        command: 'ls -l /dev/video* 2>/dev/null || echo "未发现摄像头设备"',
      },
      {
        title: '检查 GPU',
        description: '查看 NVIDIA 显卡和驱动状态',
        command: 'nvidia-smi',
      },
      {
        title: '机械臂自检',
        description: '只读检查串口和电机，不下发动作',
        command: 'PYTHONPATH=src python -m ilbench.hardware.dm_arm.check',
      },
      {
        title: '从臂零位标定',
        description: '把当前从臂姿态写入零位，执行期间不要扶臂',
        command: 'PYTHONPATH=src python -m ilbench.hardware.dm_arm.calibration --side follower',
      },
      {
        title: '主臂中点标定',
        description: '写入主臂编码器中点偏移，执行后重启主臂',
        command: 'PYTHONPATH=src python -m ilbench.hardware.dm_arm.calibration --side leader',
      },
      {
        title: '遥操作跟随',
        description: '主从臂跟随 30 秒，用于采集前验证；确认现场安全',
        command: 'PYTHONPATH=src python -m ilbench.hardware.dm_arm.teleop --duration 30',
      },
      {
        title: '从臂平滑复位',
        description: '低速回到零位，速度缩放默认 0.2；确认工作区无遮挡',
        command: 'PYTHONPATH=src python -m ilbench.hardware.dm_arm.reset --speed 0.2',
      },
      {
        title: '夹爪张开',
        description: '向采集进程发送夹爪命令；也可用 close / toggle',
        command: 'PYTHONPATH=src python -m ilbench.hardware.dm_arm.gripper open',
      },
    ],
  },
  {
    label: '项目检查',
    items: [
      {
        title: '运行测试',
        description: '执行完整 pytest 测试集',
        command: 'PYTHONPATH=src pytest -q',
      },
      {
        title: '构建前端',
        description: '检查前端类型并构建静态资源',
        command: 'cd web && npm run build',
      },
    ],
  },
]

function execute(command: string) {
  terminal.value?.run(command)
  toast.push('ok', '已发送到终端')
}

async function copy(command: string) {
  try {
    await navigator.clipboard.writeText(command)
    toast.push('ok', '命令已复制')
  } catch {
    toast.push('error', '复制失败，请手动选择命令')
  }
}
</script>

<template>
  <PageHeader
    title="环境准备"
    description="在网页终端中检查 Python 环境、依赖、串口、USB 和相机，确认无误后再开始采集。"
  >
    <template #actions>
      <RouterLink to="/record" class="btn ghost">下一步：数据采集</RouterLink>
    </template>
  </PageHeader>

  <div class="setup-layout">
    <section class="panel">
      <header class="panel-head">
        <span class="panel-title">环境终端</span>
        <span class="tag" data-kind="shared">PTY</span>
      </header>
      <div class="panel-body terminal-body">
        <TerminalPanel ref="terminal" />
      </div>
    </section>

    <aside class="wide-aside">
      <section class="panel">
        <header class="panel-head">
          <span class="panel-title">快捷命令</span>
          <span class="mono muted">点击执行</span>
        </header>
        <div class="panel-body quick-body">
          <div v-for="group in groups" :key="group.label" class="quick-group">
            <span class="quick-label">{{ group.label }}</span>
            <div v-for="item in group.items" :key="item.title" class="quick-item">
              <div class="quick-info">
                <span class="quick-title">{{ item.title }}</span>
                <span class="quick-desc">{{ item.description }}</span>
                <code class="quick-code">{{ item.command }}</code>
              </div>
              <div class="quick-actions">
                <button class="btn" type="button" @click="execute(item.command)">执行</button>
                <button class="btn ghost" type="button" @click="copy(item.command)">复制</button>
              </div>
            </div>
          </div>
        </div>
      </section>
    </aside>
  </div>
</template>

<style scoped>
.setup-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(300px, 0.9fr);
  gap: 20px;
  align-items: start;
}

.terminal-body {
  padding: 12px;
}

.quick-body {
  max-height: 620px;
  overflow-y: auto;
}

.quick-group + .quick-group {
  margin-top: 18px;
  padding-top: 16px;
  border-top: 1px solid var(--line);
}

.quick-label {
  display: block;
  margin-bottom: 6px;
  color: var(--muted);
  font-size: 11px;
  letter-spacing: 0.04em;
  text-transform: uppercase;
}

.quick-item {
  display: grid;
  gap: 8px;
  padding: 11px 0;
  border-bottom: 1px solid var(--line);
}

.quick-item:last-child {
  border-bottom: 0;
  padding-bottom: 0;
}

.quick-info {
  display: grid;
  gap: 3px;
  min-width: 0;
}

.quick-title {
  font-size: 12.5px;
  font-weight: 580;
}

.quick-desc {
  color: var(--muted);
  font-size: 11px;
  line-height: 1.5;
}

.quick-code {
  display: block;
  margin-top: 2px;
  padding: 5px 7px;
  overflow-x: auto;
  border-radius: 5px;
  background: var(--bone);
  color: var(--ink-soft);
  font-family: var(--font-mono);
  font-size: 10.5px;
  white-space: nowrap;
}

.quick-actions {
  display: flex;
  gap: 6px;
}

.quick-actions .btn {
  min-height: 28px;
  padding: 5px 10px;
  font-size: 11.5px;
}

@media (max-width: 1080px) {
  .setup-layout {
    grid-template-columns: 1fr;
  }
}
</style>
