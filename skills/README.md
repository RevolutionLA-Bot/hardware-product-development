# Skills：哪些随仓库走，哪些按来源装

新机器上要装三类 skill，处理方式不同。**不要把来源不明的第三方 skill 整包塞进公开仓库。**

## 1. 随本仓库分发（直接装）

| Skill | 位置 | 作用 |
| --- | --- | --- |
| `hardware-product-development` | 仓库根目录（`SKILL.md` + `references/` + `scripts/` + `assets/`） | 验证纪律：阶段门、单一事实源、可证伪检查、交付口径、独立评审 |
| `hardware-copilot` | `hardware-copilot/` | 对话式全流程：需求访谈 → 选型 → 下单 → 固件 → 验收，带零基础用户做决定 |
| `lceda-pro` | `skills/lceda-pro/` | 嘉立创EDA CLI 的**流程层**：阶段门映射、停点、验收清单、提示词模板、本机已核实事实、官方资料索引 |

安装（一次装三个）：

```bash
bash install.sh ~/.qoder-cn/skills                                   # Git Bash / macOS / Linux
powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 -Target "$HOME\.qoder-cn\skills"
```

装完重启 Agent 运行时，再列一次可用 skill 确认被识别。

仓库根 skill 已包含 `references/mentor-mode.md`（全程导师 / 助手模式）与 19 维 `references/review-checklists.md`（v2）。本机其它 skills 目录（`~/.agents`、`~/.workbuddy`）里的旧副本会漂移，需要时用 `install.sh` / `install.ps1` 重装收敛。

## 2. 官方来源（按来源装，别复制进仓库）

### 必装：`easyeda-cli`（嘉立创EDA CLI 的机制层）

- 仓库：<https://github.com/easyeda/easyeda-cli-skill>（Apache-2.0，官方 `easyeda` 组织）
- 本机安装时固定在 commit `0bbcd31e0903db6b4ca2db35129d8a68fea27bb0`（2026-12-09）
- 该 commit 的 zipball SHA256：`ad74112b8479491fe6522e65e114ccdd761e1fc35ea2fd78141ca04d61dda81a`
- 内容只有 `SKILL.md`、`README.md`、`LICENSE`、`.gitignore` 和 3 个探测脚本（`.sh` / `.ps1` / `.cmd`），无 `node_modules`、无安装脚本

安装：

```bash
# 1) 取固定 commit 的压缩包（gh 可用时）
gh api "repos/easyeda/easyeda-cli-skill/zipball/0bbcd31e0903db6b4ca2db35129d8a68fea27bb0" > easyeda-cli.zip
sha256sum easyeda-cli.zip        # 应等于上面的 SHA256
# 2) 解压后把目录改名为 easyeda-cli，放进 skills 目录（SKILL.md 必须直接在该目录里）
# 3) 验证（只读探测器：只跑 <exe> --help，不安装/不启动/不关闭编辑器）
bash ~/.qoder-cn/skills/easyeda-cli/scripts/detect-easyeda-cli.sh --text
```

它和 `lceda-pro` 是**互补**关系，不是二选一：官方那份管"怎么查准命令与 API、跨平台找到客户端、等待屏障、排错"；
`lceda-pro` 管"什么时候停、怎么验收、怎么和别的 skill 交接"。冲突时以本机 `--help` / `doc api` 为准。详见 `references/lceda-cli-route.md` 第 1 节。

### 可选（都是官方 `easyeda` 组织，**本机未安装**）

| Skill | 用途 |
| --- | --- |
| `easyeda-api-skill` | 桥接路线（WebSocket + `run-api-gateway.eext`），Agent 不便跑 CLI 时用 |
| `easyeda-format-skill` | 直接生成 `.eprj3` 源文件（JSON Schema + `validate-source.js`） |
| `easyeda-schematic-review-skill` | 只读原理图审查（55 条规则 + 每条发现必须给证据 + 离线 HTML 报告） |
| `spice-model-skill` | 数据手册 → ngspice 模型并验证 |
| `extension-dev-skill` / `extension-dev-mcp-tools` | 让 Agent 开发/调试嘉立创EDA 扩展 |

## 3. 来源未标注（只能从旧机器拷贝）

本机 `~/.qoder-cn/skills` 里这 11 个 skill 的 frontmatter **只有 `name`，没有 license / author / source**：

`bom`、`lcsc`、`jlcpcb`、`pcbway`、`digikey`、`mouser`、`element14`、`datasheets`、`kicad`、`spice`、`emc`

处理方式：

- **不要**在确认来源与许可前放进公开仓库。
- 新机器直接从旧机器拷贝整个 skills 目录（或拷这 11 个子目录），再用 `install.sh` 装本仓库的三个。
- 想长期可复现，就把它们的来源查清并记到本文件（或各自仓库的 README），之后改成按来源安装。
- `spice` 需要本机装一个仿真器（`ngspice` / `ltspice` / `xyce`），本机目前都没装；`kicad` / `spice` / `emc` 读的是 KiCad 文件，对 `.eprj3` 工程不直接适用。

## 4. 目标目录与"多套目录会漂移"

本机同时存在多套 skills 目录（实测数量见 `env/machine-baseline.md`）：

| 目录 | 谁在用 |
| --- | --- |
| `~/.qoder-cn/skills` | **Qoder（主）** |
| `~/.agents/skills` | 另一套运行时（含同一批硬件 skill） |
| `~/.workbuddy/skills` | 含 `hardware-copilot` |
| `~/.claude/skills` | 非硬件 |

它们会各自漂移（本仓库这次的新增只进了 Qoder 那套）。**把本仓库当唯一事实源**，需要哪套就用 `install.sh` / `install.ps1` 重新装一遍。

## 5. 官方扩展（不是 skill，是编辑器扩展）

`eext-kipi-power-integrity`（电源完整性）、`eext-jlc-order-dfm-checker`（下单前 DFM）、`eext-pcb-enclosure-generator`（AI 生成外壳）等装在嘉立创EDA 里，需要**人工导入** `.eext`（高级 → 扩展管理器 → 导入），Agent 装不了。清单见 `skills/lceda-pro/references/official-resources.md`。
