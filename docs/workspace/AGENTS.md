# HardWare 工作区 — AI 硬件开发规约（给 Qoder 读）

本工作区是"用 AI 做硬件"的实践场：需求 → 选型 → 原理图 → PCB → 外壳 → 制造 → 固件 → 实物验证。
方法论教程见 `AI硬件开发-导师指南.md`；工作区地图与项目状态见 `README.md`。
每个项目在 `Projects/<名称>/STATE.md` 维护跨会话状态：进入项目先读、离开前更新。

## 本机工具链（2026-12-13 核实）

| 工具 | 路径 / 命令 | 用途 |
|---|---|---|
| **嘉立创EDA专业版 4.1.126** | `C:\Program Files\lceda-pro`（`lceda-pro` 已在 PATH） | 新项目默认 EDA；Qoder 已接入 `lceda` MCP |
| **KiCad 华秋版 10.0.7** | `_toolchain\tools\KiCad-HuaQiu-10.0.7-2\bin\kicad.exe` | 打开旧 KiCad 工程 |
| **kicad-cli** | `_toolchain\tools\KiCad-HuaQiu-10.0.7-2\bin\kicad-cli.exe`（已验证 10.0.7） | 无头跑 ERC / DRC / 导出 Gerber、钻孔、STEP、BOM、坐标（只能查和导出，不能编辑） |
| **KiCad 自带 Python** | `_toolchain\tools\KiCad-HuaQiu-10.0.7-2\bin\python.exe` | 含 `pcbnew` 模块；操作 PCB 对象用它，不要用系统 Python |
| **KiCad MCP Pro 4.22.6** | `_toolchain\tools\kicad-mcp-pro-4.22.6`（Qoder 中为 `mcp__kicad__*`） | 读原理图/PCB、追网络、跑 ERC/DRC、导出；实时 IPC 修改需 KiCad 已打开并启用 IPC |
| **FreeCAD 1.1.4** | `_toolchain\tools\FreeCAD-1.1.4\FreeCAD_1.1.4-Windows-x86_64-py311\FreeCAD.exe` | 外壳建模 |
| **FreeCAD MCP** | 配置在 `_aihw\mcp\freecad.mcp.json` | 需在 Qoder 启用并先打开 FreeCAD |
| **hw.py 门禁** | `python -X utf8 _aihw\bin\hw.py {doctor,new,gates,manifest,status,report}` | 总检查员：现场跑 ERC/DRC/导出/发布清单，专治"AI 说没问题"和版本拿错 |
| **系统 Python** | `python`（3.14，`-X utf8`） | 跑脚本用；避免中文控制台乱码 |
| **krt（KiCadRoutingTools）** | **本机未安装** | 旧开发机用于自动布线；需要时按原仓库重新部署 |

KiCad 全局库表已指向 `_toolchain/libs`（81 个符号库 + 133 个封装库，2026-12-13 重建，原文件备份在 `_archive/kicad-global-lib-tables-backup-2026-12-13/`）；3D 模型目录未配置，不影响 ERC/DRC。

Skills 已装在 `~/.qoder-cn/skills/`（bom / lcsc / jlcpcb / kicad / emc / spice / datasheets / hardware-product-development 等 17 个），用 Skill 工具直接调用。

## EDA 政策（2026-12-09 用户决定）

- 新项目默认嘉立创EDA专业版；KiCad 用于旧项目（MiniCam / MiniCam2 / spy-cam）、独立复核或立创EDA 不擅长的场景。
- **同一项目只保留一个 EDA 事实源**，不并行维护两套源文件。
- 无论哪套：AI 生成的原理图必须人工核对网表；PCB 必须独立复跑 DRC；BOM/CPL 与实物封装核对后才可下单。
- 不把任何 token、密码写入工程或记忆。

## 开发流程（2026-12-13 用户采纳，权威版见 `AI硬件开发-标准流程.md`）

阶段：0 需求与选料 → 1 原理图 → 2 PCB → 3 制造包与下单 → 4 结构详设 → 5 到货 DVT；固件全程并行。六条硬规则：

1. **双EDA单向验证**：立创EDA 是唯一事实源；KiCad 只读复核导出快照（`work/verify/`），问题回立创EDA 改；项目首次转换先建保真度基线。
2. **AI 下单硬闸**：AI 备单并操作到支付页为止；付款前出示文件白名单/清单/总价；用户亲手付款；订单证据（订单号、截图、文件 SHA256）归档。
3. **BOM 迭代闭环**：EDA 重导 BOM 与采购 BOM/封装/位号三方核对；下单时价格库存快照；每料必带 C 料号。
4. **结构包络前置**：阶段 0 定包络，布局受其约束，PCB 冻结后再建详细壳；先 FDM 试装再下正式打印单；结构图必须来自真实 STEP/STL，AI 效果图只做外观方向。
5. **固件并行 + ICD 单一事实源**：引脚表同源原理图与固件，脚本比对；烧录口/测试点进阶段 0 清单。
6. **DVT 收尾 + 版本管理**：到货限流上电/烧录/功能/装配全过才算完；每项目 git 或阶段快照，下单包白名单。

## 常用导出命令（KiCad 工程）

```bash
KC="C:/Users/LA-GPT/Desktop/HardWare/_toolchain/tools/KiCad-HuaQiu-10.0.7-2/bin/kicad-cli.exe"

"$KC" sch erc 工程.kicad_sch --output erc.rpt --format json
"$KC" pcb drc 板子.kicad_pcb --output drc.rpt --format json --schematic-parity
"$KC" pcb export gerbers 板子.kicad_pcb --output gerber/ --layers F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts --no-protel-ext
"$KC" pcb export drill 板子.kicad_pcb --output gerber/ --format excellon
"$KC" pcb export pos 板子.kicad_pcb --output 坐标.csv --format csv --units mm --use-drill-file-origin
"$KC" pcb export step 板子.kicad_pcb --output 板子.step
"$KC" sch export bom 工程.kicad_sch --output bom.csv --fields "Reference,Value,Footprint,LCSC"
```

## 目录约定

```
HardWare/
├── README.md / AGENTS.md / AI硬件开发-导师指南.md
├── Projects/<项目名>/          ← 每个项目一个目录（自带 firmware/、docs/、enclosure/、work/、output/）
├── _toolchain/                 ← 工具与元件库（MCP 配置引用此路径，勿改名）
├── _aihw/                      ← hw.py 门禁、MCP 配置、知识库
├── _research/                  ← 调研资料、数据手册（datasheets/）、脚本
├── _archive/                   ← 迁移压缩包、旧机器文档存档
└── .workbuddy/memory/          ← 每日工作日志
```

## 工作纪律

1. **分阶段推进，每阶段停下等用户确认**：需求 → 选型 → 原理图 → 布局 → 布线 → 导出/下单。不要一口气做完。
2. **每个器件必须有 LCSC 料号**（`C` 开头）。没有就换料。
3. **零 DRC ≠ 能用**：krt 之类的快速检查不等于 KiCad DRC；布线后必须用 `kicad-cli pcb drc` 或 `mcp__kicad__run_drc` 复查，以 KiCad 为准。每个阶段收尾要给证据：ERC/DRC 报告、Gerber 与当前板逐文件一致、BOM/CPL/位号三方一致、3D 截图；**现场重跑，不读旧结果**。
4. **改用户工程前先备份**；中间文件放 `work/`，交付物放 `output/`，被取代文件进 `work/superseded/`。
5. 运行脚本用 `python -X utf8`，避免 Windows 控制台中文编码问题。
6. **FreeCAD 建模分步做、每步存新文件**（v1、v2……），它容易崩。
7. 用户是硬件零基础：解释术语用比喻、给检查清单，不要默认用户懂。
8. 交付汇报分三栏：**设计闭环 / 可打样 / 成品可用**；关键结论做独立评审，整改后复跑验证。
9. 布线前把嘉立创工艺下限写进 DRC 规则：钻孔 ≥ 0.3 mm、焊盘 ≥ 0.4 mm、线宽/线距 ≥ 0.09 mm。导出 Gerber 用 `--no-protel-ext`，导出前清空输出目录，只打包 Gerber、钻孔和 `.gbrjob`。
