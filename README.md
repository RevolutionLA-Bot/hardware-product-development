# 硬件产品开发方法论（AI Agent Skill）

> 让 AI Agent 把硬件项目从"看起来对"收敛到"可打样"的阶段门与验证纪律。
> 来自一个真实口袋相机项目 **7 轮独立评审**的复盘：从"上电即失败、无法贴装、外壳装不起来"到"设计闭环、脚本可复现、采购链完整"。

An Agent Skill for AI-driven hardware product development: stage gates, single source of truth, falsifiable verification, release gates, and mechanical/enclosure checks.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 这是什么

`hardware-product-development` 是一个可被 Agent Skills 兼容运行时直接加载的技能包，覆盖：

- 原理图 / PCB / 布线 / Gerber / BOM / CPL / 钻孔
- 3D 外壳 / 装配 / 公差 / 螺丝咬合 / 运动链
- 固件与硬件引脚、配置、上电、掉电、深睡协同
- 供应链 / 料号 / 库存 / 替代料 / 发布清单
- 独立评审：严重度、证据账本、反证、报告模板

它不是"一键画板"教程，而是一套**防止自证、防止跨域返工、防止把数字闭环说成成品可用**的工程纪律。

## 为什么需要

七轮返工暴露出的问题，大多不是"不会画 PCB"：

| 失败模式 | 真实表现 |
|---|---|
| 自证型检查 | 自检脚本读旧 JSON、把错误值写死成 PASS |
| 文档/采购漂移 | CAD 已升级，采购表仍写废版 |
| 料号≠封装≠实物 | C 编号的阻值/封装与 BOM 标注不符 |
| 修复过冲 | 孔堵死→改全通（丢咬合）→再改两段孔 |
| 多变量迭代 | 一轮同时改 5 个器件 + 重布 + 换壳 |
| 几何检查共用生成假设 | 检查脚本用生成器写死的插入深度/板框/间距 |
| 口径混用 | "设计完成"被读成"成品可用" |

这个 skill 把对应的对策固化成阶段门、断言协议和可执行脚本。

## 核心方法

```
需求/ICD ──► design.json / 网表(SSOT) ──► 原理图 ──► PCB ──► 制造包
                  │                                  │
                  ├────────► 固件引脚映射 ◄──────────┤
                  │                                  ▼
                  └────────► 外壳包络/开口 ◄──── 板框/接口位置
                                     │
                                     ▼
                            发布清单 + 文档/采购表
```

**七条铁律**（全文见 [SKILL.md](SKILL.md)）：

1. 上游冻结再动下游；接口/板框变更视为重新开阶段。
2. 每条断言能证伪：现场实测 + 第一性原理 + 坏样本反证。
3. 按运动链/行程分段设计，不用"通/不通"二元。
4. 三维用 even-odd 截面法，不信点射线；再独立做水密/连通检查。
5. 单一事实源 + 版本约束图；改一处常量，所有派生量重算。
6. 单变量修复 + 停止规则；过冲就回退，不叠补丁。
7. 设计闭环 ≠ 成品可用；数字能确定的缺陷必须清零。

## 目录结构

```
hardware-product-development/
├── SKILL.md                        # 技能入口：阶段门、铁律、实操流程
├── references/
│   ├── staged-workflow.md          # 阶段门、退出条件、回归矩阵
│   ├── verification-discipline.md  # 证伪三要素、证据等级、自证陷阱
│   ├── electrical-firmware.md      # MCU/电源/USB/接口/DFT/上电/故障注入
│   ├── mechanical-enclosure.md     # 真实包络、截面法、公差、螺丝咬合
│   ├── supply-chain-and-sync.md    # 料号/库存/替代料/成本/版本同步
│   ├── audit-playbook.md           # 评审角色、严重度、证据账本、模板
│   └── local-toolchain.md          # 可选执行层：hw 门禁、kicad-happy、ESP-IDF、FreeCAD MCP
├── scripts/
│   ├── audit_skeleton.py           # 现场核验骨架（重导 + 公式 + 反证）
│   ├── stl_section_audit.py        # STL 水密/连通/截面/干涉
│   └── release_gate.py             # 哈希 + 禁用 token + 位号集合
├── assets/
│   ├── audit-report-template.md
│   ├── fix-report-template.md
│   └── release-manifest.example.json
├── install.sh
├── install.ps1
├── CHANGELOG.md
└── LICENSE
```

## 安装

### WorkBuddy / Cherry Studio

把整个 `hardware-product-development` 目录放进技能目录：

- Windows：`C:\Users\<你>\.workbuddy\skills\`
- macOS / Linux：`~/.workbuddy/skills/`

或直接运行：

```powershell
# Windows PowerShell
.\install.ps1
```

```bash
# macOS / Linux
./install.sh
```

### Claude Code / 其他 Agent Skills 运行时

把目录复制到对应技能目录（如 `~/.claude/skills/` 或项目的 `.claude/skills/`）。运行时读取的是 `SKILL.md`。

## 使用

加载后，用自然语言触发即可：

- "用这个 skill 从零做一个 ESP32 传感器节点，先出阶段计划和接口契约。"
- "审核这个 KiCad 项目，按 S0–S3 给阻断项，每条附证据和反证。"
- "检查 BOM/CPL/Gerber/钻孔是否与当前 PCB 一致，生成发布清单。"
- "用截面法验证外壳螺柱孔：进得去、锁得住、不顶底。"
- "这个项目能不能打样？按设计闭环/可打样/成品可用三栏给结论。"

## 可执行门禁

### 1. STL 截面复核

```bash
python scripts/stl_section_audit.py enclosure/lower.stl \
  --overlap enclosure/upper.stl
```

- 水密：非流形边必须为 0
- 单壳体：顶点连通 BFS
- 截面探针：在配置区写 `(x, y, z, 期望有料, 标签)`
- 坏样本反证：同一判据测旧版必须相反
- 干涉粗查：包围盒交集内网格采样，命中 > 0 需人工复核

### 2. 发布门禁

```bash
python scripts/release_gate.py release-manifest.json
```

- 文件 SHA256 与清单一致
- 当前口径不含禁用版本 token
- BOM/CPL 位号集合与数量一致

清单模板见 [assets/release-manifest.example.json](assets/release-manifest.example.json)。

### 3. 现场核验骨架

```bash
python scripts/audit_skeleton.py
```

这是模板：按项目实现 `check_erc_drc`、`check_netlist_vs_pcb`、`check_firmware_pinmap`、`check_release_gate` 等分节。三条铁律写在文件头。

### 4. 本地执行层（可选）

如果工作区带 `_aihw` 工程环境，skill 会优先用它把门禁真正跑起来：

```bash
python _aihw/bin/hw.py doctor                 # 探测工具链
python _aihw/bin/hw.py new demo --path Projects/demo
python _aihw/bin/hw.py gates Projects/demo     # ERC/DRC/Gerber/BOM/STL/固件/清单
python _aihw/bin/hw.py manifest Projects/demo  # SHA256 发布清单
```

还可调用 kicad-happy 做原理图/PCB/EMC 深度分析；固件构建用 PowerShell 加载 `_aihw/setup/env.ps1`；FreeCAD MCP 用于交互式外壳操作。完整命令、状态含义与假 FAIL 排查见 [references/local-toolchain.md](references/local-toolchain.md)。

没有 `_aihw` 时自动回退到上面的独立脚本，方法不变。

## 七轮返工复盘（匿名化案例）

> 公开版隐去项目名、料号与具体尺寸，保留方法、版本演进与教训。

| 轮次 | 典型缺陷 | 教训 |
|---|---|---|
| 1 | PSRAM OCT 配 Quad 模组；LED 挂 strapping 脚；外壳悬空/无固定 | 启动脚与封装先查，结构先想装配 |
| 2 | 三组电阻料号与封装全错；下单文件指向旧版 | C 编号必须逐字段核对 |
| 3 | 开关/卡座/电池座三个连接器全错 | 料号 ≠ 封装 ≠ 实物 |
| 4 | 连接器固定脚按错图纸改封装；电池座缺货 | 原厂图纸的尺寸界线要读对 |
| 5 | 固定脚中心距误读（内缘距当中心距）；螺柱孔堵死 | 期望值从公式算，不写死 |
| 6 | 孔从堵死改成全通，丢失自攻咬合 | 按行程分段：让位段 + 咬合段 + 实心孔底 |
| 7 | 终检通过 | 现场重跑、反证、发布清单、口径分离 |

## 适用与边界

**适用**：PCB + 固件 + 外壳的一体化硬件产品；设计改版；打样前评审；AI 生成交付物的独立复核。

**不替代**：专业 DFM/DFT 评审、EMC/安规/无线认证、电池运输合规、医疗/车规等功能安全评估。这些仍需相应资质与实测。

**诚实口径**：本 skill 能提高"数字阶段确定性缺陷清零"的概率，但不保证首板一次成功；实物验证仍是独立阶段。

## 贡献

欢迎 Issue / PR。提交判据时请保持三条：

1. 现场实测，不读历史结果；
2. 期望值来自 datasheet/公式，不写死结论；
3. 配一个坏样本反证。

## 许可证

[MIT](LICENSE)。可自由使用、修改、分发，保留版权与许可声明即可。

## 免责声明

本仓库提供工程方法与检查模板，不构成对任何具体产品安全性、合规性或可制造性的保证。硬件打样与量产请结合原厂 datasheet、板厂/贴片厂工艺能力和必要的专业评审。