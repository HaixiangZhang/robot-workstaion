# Robot Learning Studio 使用说明

在原 V1 工程上增加本地 Web 工作台，算法代码保持不变。

## 启动

```bash
conda activate lerobot
pip install -e '.[robot,test,server]'
ilbench-studio
```

浏览器打开 http://127.0.0.1:8765 。API 文档在 http://127.0.0.1:8765/docs 。可通过 STUDIO_PORT 修改端口。仅监听本机，不应公开到互联网。Linux/macOS 使用进程组停止任务；Windows 未验证。

## 前端

前端是 `web/` 下的 Vue 3 + TypeScript + Vite 工程。开发时：

```bash
cd web
npm install
npm run dev
```

Vite 在 http://127.0.0.1:5173 启动，并把 `/api` 代理到 8765。生产构建：

```bash
cd web
npm run build
```

`ilbench-studio` 会优先托管 `web/dist`，并支持 Vue Router 的 history fallback。未构建前端时 API 仍可用，但浏览器没有界面。

## 操作流程

1. 数据采集：填写已注册的 LeRobot 机器人、遥操作类型及 JSON 参数。确认安全后启动。录制过程中可在运行记录页控制夹爪；采集结束后自动生成质量报告与数据划分。
2. 数据集管理：填写 repo ID、本地路径、划分比例，执行检查。运行记录中复制生成的 split.json 路径。
3. 模型训练：选择策略，填写同一数据集和 split.json，先用少量步数验证。高级参数使用点分键 JSON，例如 `{"train.extra": {"num_workers": 2}}`。策略切换会重新加载配置并丢弃当前未提交表单。
4. 模型推理：填写 checkpoint（BC 为 bc.pt，原生策略为实际 pretrained_model 目录）、数据集及划分，选择测试帧数。仅离线推理。
5. 实验评估：填写真实试验结果 JSON 路径，格式见 USAGE.md。
6. 运行记录：查看进程状态、日志、指标和文件路径；停止按钮终止进程组，不是硬件急停。一次仅运行一个任务。服务重启后历史记录仍在，未追踪进程显示 interrupted；关闭服务前请先停止任务。
7. 配置中心：左侧参数树与右侧 YAML 源码双向联动。点击参数会打开对应 `configs/` 文件并定位行号；可直接在源码或表单中修改，保存后写入源文件并备份到 var/config-backups。共享文件会提示影响范围，受保护字段只读。

所有任务输出保存在 var/jobs/<id>/output，命令和状态在 job.json，日志在 console.log。无模拟数据。原生模型兼容性、真实数据集、GPU 和硬件仍需在目标环境验证。工作台不补齐 V1 算法限制。

## 接口

服务端按 `api → services → jobs/core` 分层，HTTP 层只做参数校验和序列化。完整接口见 [API.md](API.md)。运行日志通过 `/api/jobs/{id}/logs` 以 SSE 推送，前端只在任务运行时保持连接。
