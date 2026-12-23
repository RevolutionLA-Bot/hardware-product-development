# HardWare — AI 硬件开发工作区

用 AI 完成"想法 → 原理图 → PCB → 外壳 → 制造 → 固件 → 实物"全流程的实践场。
工作规约见 [AGENTS.md](AGENTS.md)；方法论教程见 [AI硬件开发-导师指南.md](AI硬件开发-导师指南.md)；**标准流程（2026-12-13 采纳）见 [AI硬件开发-标准流程.md](AI硬件开发-标准流程.md)**。
每个项目的跨会话状态在各自 `STATE.md`，进入项目先读、离开前更新。

## 项目一览（2026-12-13）

| 项目 | 状态 | 工具链 | 入口 |
|---|---|---|---|
| [spy-cam](Projects/spy-cam/STATE.md) | **阶段 9 固件 bring-up**：PCB Y8 + SMT 已到货，烧录验证通过（boot、SD 968MB）；等摄像头（ESP32-CAM 兼容款，12-15 到）做 10 秒自检后装壳；外壳 v7.2 运输中 | KiCad 10 | [START-HERE](Projects/spy-cam/START-HERE.md) |
| [MiniCam](Projects/MiniCam) | 袖珍相机一代：全流程审核完毕，CPL 镜像问题已修正、清单已提交嘉立创 | KiCad 10 | 项目目录 |
| [MiniCam2](Projects/MiniCam2) | 袖珍相机二代（含外壳 STEP/STL 与原理图功能区地图） | KiCad 10 | 项目目录 |
| [xiaozhi-xmini-c3-4g](Projects/xiaozhi-xmini-c3-4g/STATE.md) | 小智 XMINI C3 4G 克隆：阶段 0-需求 / 1-方案（并行）；本地立创EDA 工程在 `C:\Users\LA-GPT\Desktop\LA\LCEDA\projects\` | 立创EDA 专业版 | [STATE](Projects/xiaozhi-xmini-c3-4g/STATE.md) |
| [Xiaoxiaobai](Projects/Xiaoxiaobai/复刻规划.md) | 「小小白」桌面人形机器人复刻：阶段 0 完成（仿真 Web UI、8 个预训练策略、MuJoCo 控制循环已跑通）；无 PCB，买模块 + 3D 打印 + 装配 | MuJoCo / 上游镜像 | [复刻规划](Projects/Xiaoxiaobai/复刻规划.md) |
| [hardware-product-development](Projects/hardware-product-development/README.md) | 方法论与验证纪律仓库克隆（skills 源） | — | [README](Projects/hardware-product-development/README.md) |

## 支撑目录

- `_toolchain/` — 工具与元件库：KiCad 华秋 10.0.7、KiCad MCP Pro 4.22.6、FreeCAD 1.1.4、元件符号/封装库（KiCad 全局库表已指向 `_toolchain/libs`，2026-12-13 重建）。**MCP 配置引用此路径，勿改名。**
- `_aihw/` — 硬件工程基础设施：`bin/hw.py` 门禁（doctor/new/gates/manifest/status/report）、`mcp/` 配置、`knowledge/` 知识库（playbook、嘉立创 DFM、MiniCam 教训、[从设计文件到成品的四个环节](_aihw/knowledge/从设计文件到成品的四个环节.html)）。
- `_research/` — 调研资料与脚本；数据手册在 `_research/datasheets/`（如 ESP32-S3-MINI-1 v1.7）。
- `_archive/` — 迁移存档：spy-cam 原导出压缩包（144 MB）、旧开发机 AGENTS.md（路径已失效，仅存档）。
- `.workbuddy/memory/` — 每日工作日志（2026-11-19 起）。

## 常用入口

- **新项目**：默认嘉立创EDA专业版；阶段、门禁与 AI/用户分工按[标准流程](AI硬件开发-标准流程.md)，检查清单在 `_aihw/knowledge/checklists/`。
- **阶段门禁**：`python -X utf8 _aihw/bin/hw.py gates Projects/<项目名>`（同样可用 `doctor`/`status`/`manifest`/`report`；项目参数用相对路径）。
- **KiCad 工程查证**：`_toolchain/tools/KiCad-HuaQiu-10.0.7-2/bin/kicad-cli.exe`（命令示例见 AGENTS.md）。
- **spy-cam 烧录**：`Projects/spy-cam/firmware/spy-cam/dist/flash.bat`（免装 Arduino IDE；注意板子未引出 IO0，需短接 U1.27 焊盘进下载模式，细节见固件 README）。
