# Modular Robot Learning Framework

> 基于 LeRobot 的可插拔真机模仿学习框架：BC / ACT / SmolVLA / π0.5 / GR00T N1.5 / 自定义策略

## 1. 目标与架构

第一阶段实现 BC、ACT、SmolVLA，后续策略通过插件接入。DM 为首个硬件适配目标，不限制其他机械臂。所有策略共享原始数据、任务、评估协议与安全控制；模型专属的数据转换、训练后端及推理运行时独立实现。本文是开发设计，不是已验证的可运行仓库。

```mermaid
flowchart TD
 A[Hydra 配置中心] --> B[硬件与遥操作]
 B --> C[统一 LeRobotDataset]
 C --> D[数据检查与划分]
 A --> E[Policy Registry]
 D --> E
 E --> F[BC / ACT / SmolVLA / Future plugins]
 F --> G[训练后端与 checkpoint]
 G --> H[统一推理运行时]
 H --> I[安全门控与真机]
 I --> J[统一评估]
```

## 2. 策略与扩展边界

| 插件 | 输入 | 后端 | 状态 |
|---|---|---|---|
| bc | RGB、状态 | 自定义 PyTorch CNN+MLP | 首批 |
| act | RGB、状态 | LeRobot | 首批 |
| smolvla | RGB、状态、语言 | LeRobot | 首批 |
| pi05 | 视觉、状态、语言 | 兼容版本 LeRobot 或独立后端 | 待验证 |
| groot_n15 | 视觉、状态、语言、embodiment | NVIDIA 官方兼容后端或适配器 | 待验证 |

BC/ACT 不接收语言，公平主实验使用单任务；VLA 预训练优势单独报告。不同后端可能需要独立环境，不能假设所有模型均可直接使用同一个 LeRobot 版本或同一套训练 CLI。

## 3. 工程目录

```text
RobotWorkStation/
├── pyproject.toml
├── README.md
├── .gitignore
├── configs/                    # 实验配置，按 policy 联动
│   ├── config.yaml
│   ├── robot/ camera/ teleoperator/ task/ record/ dataset/
│   ├── policy/ processor/ train/ inference/ backend/
│   └── evaluation/ safety/ logging/ hub/
├── src/ilbench/
│   ├── paths.py                # 项目根、配置、运行目录解析
│   ├── config/                 # loader / snapshot
│   ├── core/                   # 领域契约（预留）
│   ├── data/                   # dataset / inspect / record
│   ├── policies/
│   │   ├── base.py registry.py native.py
│   │   ├── bc/{model,trainer,runtime,plugin}.py
│   │   └── act.py smolvla.py pi05.py groot_n15.py
│   ├── runtime/                # safety / control_loop
│   ├── evaluation/             # metrics / report（预留）
│   ├── cli/                    # ilbench 命令入口
│   ├── server/                 # FastAPI 服务
│   │   ├── app.py
│   │   ├── api/                # routes + schemas
│   │   ├── services/           # config / job / dataset
│   │   └── jobs/               # store / runner / logs
│   ├── train.py inference.py evaluate.py
├── web/                        # Vue 3 + TypeScript + Vite
│   ├── src/{api,components,views,stores,lib,styles}
│   └── dist/                   # 构建产物，gitignore
├── tests/                      # core / policies / server
├── docs/                       # DESIGN / USAGE / STUDIO / API
├── scripts/
└── var/                        # 运行时产物，gitignore
    ├── jobs/<id>/              # job.json、console.log、output
    └── outputs/
```

### 3.1 配置组合与参数标记

🔴 `[POLICY]` 策略专属，自动随策略切换；🟠 `[TUNE]` 需要检查或调优；🔵 `[SHARED]` 实验共享，不应随策略任意修改。标记使用 YAML 注释，不作为传给模型的参数。

`configs/config.yaml`：

```yaml
defaults:
  - robot: dm
  - camera: dual
  - teleoperator: leader
  - task: pick_place
  - record: default
  - dataset: default
  - evaluation: default
  - safety: default
  - logging: default
  - _self_
  - policy: act  # 🔴 [POLICY] 唯一策略选择入口
seed: 42        # 🔵 [SHARED]
```

`configs/policy/act.yaml`（其他策略采用相同组合方式）：

```yaml
# @package _global_
defaults:
  - /processor: act
  - /train: act
  - /inference: act
  - /backend: lerobot
  - _self_
policy:
  name: act  # 🔴 [POLICY]
  plugin: ilbench.policies.act.plugin:ACTPlugin  # 🔴 [POLICY]
  pretrained_path: null  # 🔴 [POLICY]
  model:
    chunk_size: 100  # 🔴 [POLICY] 示例
    hidden_dim: 512  # 🔴 [POLICY] 示例
```

各组文件示例（每段为独立文件，Hydra 默认按组名打包）：

```yaml
# processor/act.yaml
image_keys: [observation.images.front, observation.images.wrist] # 🔴 [POLICY]
use_language: false # 🔴 [POLICY]
normalization: backend_default # 🔴 [POLICY]
# train/act.yaml
batch_size: 8 # 🟠 [TUNE]
learning_rate: 0.00001 # 🟠 [TUNE]
steps: 50000 # 🟠 [TUNE]
# inference/act.yaml
n_action_steps: 20 # 🟠 [TUNE]
checkpoint: null # 🔴 [POLICY] 真机推理必须显式指定
# dataset/default.yaml
root: datasets/pick_place # 🔵 [SHARED]
fps: 30 # 🔵 [SHARED]
split_manifest: datasets/splits/v1.json # 🔵 [SHARED]
# safety/default.yaml
require_calibration: true # 🔵 [SHARED]
require_estop: true # 🔵 [SHARED]
# 实际限位与速度由已验证机器人配置提供，缺失时拒绝启动
```

其他独立配置的字段约定：robot（型号、关节顺序、单位、通信、标定、限位）；camera（序列号、分辨率、频率）；teleoperator（设备、映射）；task（指令、成功条件、超时）；record（episode 数、保存路径、重录）；evaluation（场景清单、次数、指标）；logging（输出目录、日志后端）；backend（环境、入口、版本锁、通信协议）。均为共享字段，backend 选择除外（🔴）。

| 参数 | BC | ACT | SmolVLA | π0.5 / GR00T N1.5 |
|---|---|---|---|---|
| 🔴 权重 | 无 | 无 | smolvla_base | 对应官方权重，待验证 |
| 🔴 语言 | 否 | 否 | 是 | 是 |
| 🔴 动作块 | 1 | 100 示例 | 依 checkpoint | 依 checkpoint |
| 🔴 预处理 | 自定义 | 官方 | 官方 | 官方适配 |
| 🟠 batch / LR / precision | 独立 | 独立 | 独立 | 按显存及官方配置 |
| 🟠 执行步数 | 1 | 20 示例 | 按模型验证 | 按模型验证 |
| 🔵 原始数据、任务、安全 | 共用 | 共用 | 共用 | 共用 |

配置校验：拒绝未知字段；检查 checkpoint、图像键、动作维度、单位、关节顺序、语言、动作块长度和后端版本。保存 resolved_config.yaml、数据版本、Git commit、依赖锁、随机种子及处理器统计；推理默认恢复训练快照，禁止静默替换归一化参数。示例值不是已验证的官方默认值。

### 3.2 插件接口与注册代码

```python
# policies/base.py
from typing import Protocol, Any

class Runtime(Protocol):
    def reset(self) -> None: ...
    def predict(self, observation: dict) -> Any: ...
    # 返回 canonical action chunk [T, D]，已反归一化

class PolicyPlugin(Protocol):
    def validate(self, cfg, dataset_schema) -> None: ...
    def prepare_dataset(self, cfg, dataset) -> Any: ...
    def train(self, cfg, dataset, output_dir) -> str: ...
    def load_runtime(self, cfg, checkpoint) -> Runtime: ...

# policies/registry.py
from importlib import import_module

def load_plugin(cfg):
    module, symbol = cfg.policy.plugin.split(":", 1)
    if not module.startswith("ilbench.policies."):
        raise ValueError("Untrusted plugin module")
    return getattr(import_module(module), symbol)()
```

训练入口只负责配置解析、数据校验、调用插件和保存产物；不出现 `if policy == ...`。插件自行翻译框架 YAML 为官方后端参数，不能直接假设 YAML 键名等于官方 CLI。独立环境后端通过 subprocess 或 RPC 运行；RPC 返回动作、时间戳、错误状态，超时触发安全停止。外部插件如需支持可增加受信任的 Python entry points 白名单。

```python
# train.py (核心流程伪代码)
plugin = load_plugin(cfg)
plugin.validate(cfg, dataset.schema)
prepared = plugin.prepare_dataset(cfg, dataset)
checkpoint = plugin.train(cfg, prepared, output_dir)
# 保存 checkpoint manifest、resolved config、processor artifacts
```

### 3.3 数据与推理契约

原始 LeRobotDataset 保存 RGB、关节状态、动作、时间戳、episode、任务文本；固定关节顺序和物理单位。各插件可生成独立派生视图（图像重排、tokenization、embodiment 映射、action horizon），不得覆盖原始数据或改变共享划分。归一化仅使用训练集统计或 checkpoint 明确要求的统计。GR00T 的 embodiment 与 π0.5 的动作空间映射必须验证，不匹配时拒绝部署。

运行时统一接收带时间戳的 observation，返回物理单位的动作块。控制器按配置执行前 N 步，再获取新观测；过期动作丢弃，episode 重置清空缓存。硬件层独立执行限位、速度限制、看门狗、急停；模型不得绕过安全层。先离线回放、再低速受控真机验证。

### 3.4 切换策略及新增插件

以下为计划实现的 Hydra CLI（不是现成 LeRobot 命令）：

```bash
python -m ilbench.train policy=bc
python -m ilbench.train policy=act train.batch_size=16
python -m ilbench.train policy=smolvla
python -m ilbench.inference policy=act inference.checkpoint=/path/to/checkpoint
# 以下待插件、环境和权重验证完成后才可执行
python -m ilbench.train policy=pi05
python -m ilbench.train policy=groot_n15
```

新增策略：创建插件目录，实现四个接口；添加 policy/processor/train/inference 配置；必要时添加 backend 与独立依赖锁；验证数据契约、checkpoint 往返、动作反归一化、离线推理、超时和安全门控；通过测试后才允许真机运行。无需修改主训练入口、采集代码或安全控制器。

以下第 4–12 节保留首版采集、训练、推理与评估细节作为实现参考；其中旧路径和直接官方 CLI 示例应由新版插件及配置翻译层接管，具体 CLI 以锁定版本的帮助信息为准。

## 4. 环境搭建

建议 Ubuntu + Conda + NVIDIA CUDA。先根据显卡驱动与官方安装文档确定兼容版本，再锁定 LeRobot commit、PyTorch、CUDA、视频解码依赖。不要混用不同版本的数据集 API。

```bash
conda create -n lerobot-il python=3.12 -y
conda activate lerobot-il
# Python 版本为候选值，须与选定 LeRobot 版本核对
pip install 'lerobot[smolvla]'
lerobot-train --help
lerobot-record --help
python -c 'import torch; print(torch.cuda.is_available())'
pip freeze > requirements-lock.txt
```

自定义项目实现后使用 `pip install -e .`。官方命令参数以锁定版本的 `--help` 为准。GPU 建议从 12–24 GB 显存规划，SmolVLA 先做小 batch 冒烟测试；实际显存取决于图像尺寸、模型配置与精度。

## 5. 硬件接入与安全

建议双视角 RGB（固定相机 + 腕部相机）、机械臂、夹爪、主臂或手柄、独立急停。关节数 N、夹爪控制单位、CAN 设备和电机协议由实际设备确定。DM USB-CAN 若采用厂商串口协议，不能假设是 SocketCAN 或 SLCAN。

`scan.py` 只做无运动探测，枚举串口、CAN、相机，确认设备身份后保存配置。`dm_driver.py` 复用官方 SDK，负责状态读取和位置控制，不包含模型逻辑。`robot.py` 按选定 LeRobot 版本实现 Robot 接口，包括 `connect`、`disconnect`、`get_observation`、`send_action`、`observation_features`、`action_features`，以及版本要求的标定和配置方法。通过该版本支持的插件机制注册机器人类型，或在自定义入口显式实例化。`teleoperator.py` 输出与机器人一致的关节目标。

配置示意（不是真机可直接使用的参数）：

```yaml
robot:
  type: dm_custom
  transport: vendor_serial_can
  port: /dev/serial/by-id/REPLACE_ME
  can_bitrate: 500000 # 候选值，必须核对设备
  joint_names: []    # 标定后填写，禁止空配置使能
  calibration_file: configs/calibration.json
  control_fps: 30
  action_mode: joint_position_absolute
  units: rad
  limits: {}        # 必须填写每个关节的真实限制
  watchdog_ms: 200  # 候选值，实测验证后确定
```

安全模块必须独立于模型：检查 NaN、维度、关节位置、速度、每步变化量、反馈时效、碰撞风险及通信超时。异常时按设备安全策略停止或保持，不自动重新使能。首次执行采用低速、小范围、人工监督，保持独立物理急停可用。扫描与离线推理默认不使能电机。

## 6. 数据采集

### 6.1 数据契约

统一采用选定版本的 LeRobotDataset（建议 v3），由官方 writer 生成文件与元数据，不手工拼装 Parquet。每一帧对应同一控制周期内的观测和实际下发的专家动作。

| 字段 | 形状/类型 | 含义 |
|---|---|---|
| observation.images.front | H×W×3 RGB | 固定相机 |
| observation.images.wrist | H×W×3 RGB | 腕部相机 |
| observation.state | [D] float32 | 实际关节位置及夹爪状态 |
| action | [D] float32 | 安全检查后实际发送的关节目标 |
| task | string（逻辑字段） | 自然语言指令，由 writer 映射任务索引 |
| timestamp | float | episode 内时间 |
| episode_index / frame_index | int | 轨迹与帧编号 |

D 由机器人自由度和夹爪决定。RGB 存储与模型张量布局不同，转换交给 processor。关节顺序、单位、相机命名和动作语义在训练与推理中必须完全一致。额外记录专家原始动作、时间偏差、故障、成功标签到独立日志；不把未来状态误当当前动作。

### 6.2 采集计划

- 试采 5–10 条，检查视频、关节方向、时间同步与回放。
- 正式采集建议 150 条成功示范，每条约 10–20 秒，目标 30 Hz（以实际硬件吞吐为准）。约 45,000–90,000 帧。
- 随机化物体初始位置、姿态和允许范围内的光照；保留采集批次、操作者与场景编号。
- 每条 episode 独立复位，明确开始和结束；失败示范另存，不混入首轮成功 BC 训练集。
- 建议按 episode 划分 120/15/15 条训练/验证/离线测试，固定随机种子；同一连续轨迹及近重复场景不得跨集合泄漏。泛化场景另外留出。

### 6.3 采集代码职责

`record.py` 调用官方 writer 或官方 record 流程，统一管理连接、任务指令、episode、重录和结束。核心循环伪代码：

```python
# 伪代码：writer 和硬件接口按锁定版本实现
while episode_active:
    obs = robot.get_observation()
    expert_action = teleop.get_action()
    safe_action = safety.validate(expert_action, obs)
    sent_action = robot.send_action(safe_action)
    writer.add_frame(build_frame(obs, sent_action, task))
    rate.sleep()
writer.save_episode()
```

异常 episode 标记无效，不静默补帧。`inspect.py` 检查空帧、重复图像、丢帧、时间戳单调性、关节突变、动作范围和任务标签；`replay.py` 默认只显示轨迹，真机回放需要显式授权及安全检查。`split.py` 使用版本匹配的数据集工具导出独立 train/val/test 数据集，训练统计量只由 train 计算，验证和测试沿用训练归一化。

## 7. 模型训练（首批插件的实现参考）

### 7.1 BC（自定义）

每个视角使用 CNN（例如 ResNet18）提取特征，与关节状态拼接后进入 MLP，输出单步 D 维动作。基线可使用随机初始化视觉编码器；如使用 ImageNet 权重，必须记录预训练来源。

```python
# model.py 核心示意，非完整实现
import torch
from torch import nn
from torchvision.models import resnet18

class BC(nn.Module):
    def __init__(self, state_dim, action_dim, views=2):
        super().__init__()
        self.encoders = nn.ModuleList()
        for _ in range(views):
            net = resnet18(weights=None)
            net.fc = nn.Identity()
            self.encoders.append(net)
        self.head = nn.Sequential(
            nn.Linear(512 * views + state_dim, 256), nn.ReLU(),
            nn.Linear(256, 256), nn.ReLU(), nn.Linear(256, action_dim))

    def forward(self, images, state):
        features = [enc(img) for enc, img in zip(self.encoders, images)]
        return self.head(torch.cat([*features, state], dim=-1))
```

`dataset.py` 从 LeRobotDataset 读取样本；`processor.py` 处理 RGB、resize、状态与动作标准化并保存训练统计量；`train.py` 实现 DataLoader、AdamW、MSE、验证、checkpoint、随机种子及断点恢复。保存模型权重、优化器状态、processor、特征定义和配置。BC 不假定存在官方 `--policy.type=bc`；首版采用独立训练器，之后可注册自定义 LeRobot policy。

### 7.2 ACT（官方）

ACT 预测未来一段动作序列，通过 Transformer 和 CVAE 学习示范中的动作分布。使用官方 trainer，不重写损失与 padding mask。动作块长度和执行步数需要协调，必要时对 temporal ensemble 单独做消融。

```bash
export TRAIN_ID=local/pick_place_train
export TRAIN_ROOT="$PWD/data/processed/train"
lerobot-train \
  --dataset.repo_id="$TRAIN_ID" --dataset.root="$TRAIN_ROOT" \
  --policy.type=act --policy.device=cuda \
  --policy.repo_id=local/act_pick_place --policy.push_to_hub=false \
  --output_dir=var/outputs/train/act/seed42 --job_name=act_seed42 \
  --batch_size=16 --steps=50000 --seed=42 --wandb.enable=false
```

### 7.3 SmolVLA（官方）

使用 `lerobot/smolvla_base` 微调，保留自然语言指令。模型使用视觉语言编码与动作专家，采用 flow matching 动作学习。相机名称和数量可能需要按预训练配置进行映射，检查 checkpoint 的输入特征、状态/动作维度和 processor；禁止仅为了匹配形状而随意交换相机。

```bash
lerobot-train \
  --dataset.repo_id="$TRAIN_ID" --dataset.root="$TRAIN_ROOT" \
  --policy.path=lerobot/smolvla_base --policy.device=cuda \
  --policy.repo_id=local/smolvla_pick_place --policy.push_to_hub=false \
  --output_dir=var/outputs/train/smolvla/seed42 --job_name=smolvla_seed42 \
  --batch_size=8 --steps=50000 --seed=42 --wandb.enable=false
```

上述命令为待版本验证的模板，未在用户环境执行。若显存不足，降低 batch；梯度累积、混合精度、冻结模块等选项以该版本实际支持为准。

### 7.4 初始超参数

| 参数 | BC | ACT | SmolVLA |
|---|---:|---:|---:|
| Batch size | 32 | 16 | 8 |
| 更新步数 | 50k | 50k | 50k |
| 学习率 | 3e-4 | 官方默认起步 | 官方微调默认起步 |
| 动作块长度 | 1 | 50（候选） | 50（候选，优先保持预训练配置） |
| 执行步数 | 1 | 10（候选） | 10（候选） |
| 随机种子 | 42/43/44 | 42/43/44 | 42/43/44 |

先运行 100–500 steps 验证训练、保存、加载与推理，再正式训练。不同 batch 下相同步数并不等于相同数据曝光量或计算预算，报告训练样本数、GPU 时间，必要时增加等数据曝光对照。验证集选择 checkpoint；离线测试集仅用于最终报告。官方 trainer 的独立验证功能因版本而异，若不支持，则在保存的 checkpoint 上运行自定义离线验证脚本，不假设存在通用 val CLI。

## 8. 推理与部署（实现参考）

`runtime.py` 定义统一接口：`load(checkpoint)`、`reset()`、`predict(observation, task)`。BC 加载自定义权重与统计量；ACT/SmolVLA 加载官方 checkpoint 及对应 pre/post processor，使用 `select_action` 或版本对应接口。官方策略内部若已有动作队列，不再重复缓存动作块。

```python
# inference.py 伪代码
policy.reset()
while not stop_requested():
    obs = robot.get_observation()
    with torch.inference_mode():
        action = policy.predict(obs, task)
    command = safety.validate(action, obs)
    robot.send_action(command)
    rate.sleep()
```

每个 episode 重置模型队列和机器人状态。推理使用训练时相同的图像、状态、归一化和动作反归一化；模型输出必须转换为真实关节单位后才进入安全模块。同步推理若无法满足控制周期，先测量延迟并调整频率；异步动作块推理作为后续优化，需防止陈旧动作和队列超时。

实施顺序：离线样本预测 → 不下发动作的在线观测测试 → 低速单步执行 → 短轨迹 → 完整任务。官方策略也可使用 `lerobot-record --policy.path=<checkpoint>` 录制评估轨迹，前提是自定义机器人已正确注册并通过安全验证。

计划中的统一命令（实现项目代码后才可运行）：

```bash
python -m ilbench.hardware.scan --config configs/robot/dm.yaml
python -m ilbench.data.record --task pick_place --episodes 150
python -m ilbench.data.inspect --dataset data/raw/pick_place
python -m ilbench.data.split --seed 42
python -m ilbench.train --policy bc --seed 42
python -m ilbench.train --policy act --seed 42
python -m ilbench.train --policy smolvla --seed 42
python -m ilbench.inference --policy act --checkpoint PATH --dry-run
python -m ilbench.evaluate --policy act --checkpoint PATH --episodes 30 --execute
```

## 9. 实验评估

固定任务时限、机器人、控制频率、相机、起始条件与成功标准。建议每个模型种子在相同的 30 个预定义初始场景上测试，另外设置 20 个未见位置或光照的泛化场景；执行顺序随机化，避免电机温度和场景变化偏差。成功定义为物体完整进入目标区域且稳定停留至少 2 秒（候选标准）。人工干预、安全停止与超时计为失败并记录原因。

| 指标 | 计算方式 |
|---|---|
| 成功率 | 成功 episode / 总尝试次数 |
| 完成时间 | 成功 episode 的平均时间，同时报告超时数 |
| 动作误差 | 离线测试集反归一化后的 MAE / RMSE |
| 推理延迟 | 端到端 P50/P95，区分动作块生成与单步取出 |
| 控制频率 | 实际下发动作数 / 时间 |
| 资源开销 | 峰值显存、训练 GPU 小时、参数量 |
| 安全指标 | 限位拒绝、急停、超时、人工干预次数 |

动作误差不能替代真机成功率，且三种模型训练损失的数值不可直接横向比较。报告各随机种子结果、均值和不确定性（如按场景/种子分组 bootstrap）。

输出 `episodes.csv`（policy, seed, scene_id, success, duration_s, failure_reason, latency_ms）、`summary.json`、成功率图、延迟图和评估视频。训练日志记录数据集版本、split hash、Git commit、依赖、超参数、权重来源及 GPU 型号。

## 10. 开发顺序与验收

| 阶段 | 任务 | 验收条件 |
|---|---|---|
| P0 | 环境与硬件 | 扫描、标定、急停、反馈读取通过 |
| P1 | 遥操作和采集 | 10 条试采可读取，时间同步与回放通过 |
| P2 | 数据处理 | 固定划分，无泄漏，统计量可复现 |
| P3 | BC | 小数据过拟合测试、checkpoint 重载、离线推理通过 |
| P4 | ACT | 官方训练冒烟测试、动作块推理通过 |
| P5 | SmolVLA | 权重加载、语言和相机映射、微调通过 |
| P6 | 真机部署 | 三策略统一接口、安全故障注入测试通过 |
| P7 | 科研评估 | 固定场景对照实验及报告可复现 |

优先完成 P0–P3，再扩展 ACT 和 SmolVLA。硬件未通过安全验收前不得进入真机模型控制。

## 11. 待确认事项

- 机械臂型号、自由度、DM 电机及 USB-CAN 协议、夹爪接口。
- 遥操作方式、相机数量及安装位置、实际可持续控制频率。
- GPU 型号、显存、CUDA 版本和 LeRobot 版本。
- 最终任务、物体、场景范围及成功判定。

本 README 是工程规划与关键代码示例，不是已实现或已测试的完整仓库。所有候选硬件参数、超参数和命令需要在真实环境中核对。

## 12. 官方参考

- LeRobot: https://github.com/huggingface/lerobot
- Documentation: https://huggingface.co/docs/lerobot/index
- Imitation learning: https://huggingface.co/docs/lerobot/il_robots
- SmolVLA base checkpoint: https://huggingface.co/lerobot/smolvla_base
- SmolVLA paper: https://arxiv.org/abs/2506.01844
- ACT paper: https://arxiv.org/abs/2304.13705
