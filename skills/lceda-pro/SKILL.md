---
name: lceda-pro
description: >-
  用嘉立创EDA专业版（EasyEDA Pro / JLCEDA Pro）桌面客户端自带的 lceda-pro CLI（或它的 MCP 模式）驱动编辑器，
  从零做完一块板子：建工程 → 器件选型（立创编号）→ 原理图 → PCB 布局布线 → DRC 清零 → 导出网表/BOM/Gerber/坐标/STEP → 交付或返回下单链接。
  当用户提到 嘉立创EDA、lceda-pro、easyeda-pro、.eprj3 / .esch2 / .epcb2、eprj3 文件夹工程、Source API、doc api、format validate、
  “用 AI 画板子”“从原理图做到出板文件”“DRC 清零”“导出 Gerber / BOM / 坐标文件”“PCB 下单”，
  或要求用命令行/脚本自动操作 EDA 编辑器时，都应该用这个 skill。
  Also use for any request to drive EasyEDA Pro from the command line: create or open .eprj3 projects, draw schematics via the
  Source API, place and autoroute PCBs, run DRC, export netlist / BOM / Gerber / pick-and-place / STEP, or generate eprj3 source
  files directly — even when the user never says "lceda-pro" by name.
  本 skill 偏**流程与验收**（阶段门、停点、验收清单、提示词模板、本机已核实事实）；命令与 API 的机制细节优先用官方 `easyeda-cli` skill。
---

# lceda-pro：驱动嘉立创EDA专业版做板子

本 skill 是**流程层**：总控是 `hardware-product-development`（阶段门、单一事实源、评审、交付口径），本 skill 只把它的阶段门翻译到嘉立创EDA，并带上本机已核实的事实与坑。命令与 API 的**机制细节**（找客户端、查命令、读签名、等待屏障、排错）以官方 `easyeda-cli` skill 加本机 `--help` / `doc api` 为准，分工见 `references/official-resources.md` 第 8 节。两者说法冲突时**以本机为准**。

这个 skill 只负责一件事：**把 lceda-pro CLI 用对**（会话、信封、等待屏障、写盘边界、验收）。
器件选型与库存归 `lcsc`，下单与 DFM 规则归 `jlcpcb`，BOM 归 `bom`，数据手册归 `datasheets`/`digikey`/`mouser`/`element14`，
整体阶段门与评审归 `hardware-product-development`。跨 skill 的活按需交接，不要在这里重复实现。

## 开工前先确认（不要自己编）

1. 目标工程目录，或要打开的 `.eprj3`。
2. 要做什么：原理图 / PCB / 网表 / BOM / Gerber / 坐标 / STEP / 截图。
3. 改现有工程，还是新建。
4. 需要用户拍板的值：工程友好名、工程名（只能 `a-zA-Z0-9` 和中划线）、描述、叠层、板框尺寸。

提醒用户：导入 `.eext` 扩展这类只能手动做的步骤必须他自己点；在线版（网页版）没有会话与桥接能力，不支持。

## 阶段 0：环境自检（按顺序跑，先看清再动手）

```bash
lceda-pro --help          # 首行 = 产品名 + 版本；命令不在 PATH 就用完整路径
lceda-pro doctor          # connected:true 才能操作窗口；false 说明没有编辑器在跑
lceda-pro mode query      # 期望 half_offline（半离线）；online 无法切换
lceda-pro session list    # 看已有哪些窗口、origin 是 cli 还是 user
```

- `doctor` 返回 `connected:false` → 让用户打开嘉立创EDA，或自己 `lceda-pro open` 建一个会话。
- `versionMatch:false` → 重启编辑器；持续不匹配就升级客户端。
- 客户端数据目录里的 `config.json` 记录 `APP_PROJECT_DIR`（写盘白名单根）。**现读，不要凭记忆**。
- 只有桌面专业版带 CLI；国内版可执行文件叫 `lceda-pro`，国际版叫 `easyeda-pro`，下文统一写 `lceda-pro`。
- 找不到可执行文件时，用已安装的官方探测器（**只读**，只跑 `<exe> --help`，不安装/不启动/不关闭编辑器）：
  `bash ~/.qoder-cn/skills/easyeda-cli/scripts/detect-easyeda-cli.sh --text`（另有 `.ps1` / `.cmd` 版本）。
- 版本门槛（官方口径）：CLI ≥ 4.1.70；Source API ≥ 4.1.83；落盘等待 ≥ 4.1.106；画布一致性等待 ≥ 4.1.118（建议直接 4.1.118+）。版本偏低就明说缺哪个能力，别硬试。

本机实测基线（2026-12-18，**仅作参考，动手前重读**）：`C:/Program Files/lceda-pro/lceda-pro.exe`，`JLCEDA Pro 4.1.128.eafc08c8`（客户端会自动升级：前一天实测还是 4.1.126，已核对的命令与签名两版一致），
`mode = HALF_OFFLINE`，`config.json` 在 `C:/Users/LA-GPT/Documents/LCEDA-Pro/config.json`。
用户的工程可能放在 `APP_PROJECT_DIR` 之外——CLI 打开的会话可绕过白名单，但写文件被拒时先查 `SYS_FileSystem.getProjectsPaths()`。

## 硬规则（每条都有代价）

**会话与窗口**
- 一个编辑器窗口 = 一个 session。`open` 返回 `sessionId`，之后所有命令都要带它。
- 脚本自己开的窗口，用完 `session close --session <id> --destroy`（批量/循环里**必须**带 `--destroy`，否则每个调用泄漏一个渲染进程）。
- **绝不关闭或 abort 用户自己打开的会话**：关窗口可能丢掉他未保存的修改。`session abort` 只用于卡死的最后手段。
- 打开工程不等于打开图页：文档层 API（PCB 图元、自动布线）前先 `DMT_EditorControl.openDocument()` + `waitForDocumentReady(tabId)`。

**响应信封与“ok 不等于成功”**
- 所有命令返回同一个 JSON 信封：`{ ok, value, logs, durationMs }`，失败是 `{ ok:false, error:{code,message} }`。
- `invoke` 的 `ok:true` 只代表**代码跑完了**，业务成败看 `value`——在脚本里自己校验并 `throw`。
- `format validate` 的顶层 `ok` 可以是 `true` 而 `value.ok:false`（有 ERROR），要看 `value.summary` / `value.problems`。
- 每条关键命令都要：检查 `ok` → 检查 `value` → 检查磁盘产物 → 把返回 JSON 落盘留证。

**落盘与画布：四个屏障别混用**
| 想要什么 | 用哪个 |
| --- | --- |
| Source 数据写进磁盘文件（关工程/交付/给别的进程读） | `SCH_SourceDocument.waitForPersistReady({ projectId, timeoutMs })` |
| 画布重建完（DRC / 网表 / 区域查询 / 飞线 / 截图） | `SCH_Document.waitForAllDocsConsistent()` |
| 工程树就绪（createProject/openProject 之后） | `DMT_Project.waitForReady()` |
| 某个标签页打开完成 | `DMT_EditorControl.waitForDocumentReady(tabId)` |

Source 写入返回 ok 只表示进了落盘队列；网表/DRC/区域查询大约 1 秒后异步刷新，读到旧快照就等一下重试，**别把陈旧快照当成写入失败**。固定 sleep 不能替代屏障。

**写文件与路径**
- 路径一律用正斜杠（`C:/Users/...`），反斜杠过 shell/JSON 容易被吃掉。
- 只往工程目录里写（`projects/<工程名>/` 最省事）。`SYS_FileSystem.saveFileToFileSystem(uri, fileData, fileName?)` **不覆盖**：同名已存在会返回 `false`，要么先 `deleteFileInFileSystem`，要么导出到新目录，并且**逐个检查返回的布尔**。
- 走 API 路线时不要手改 `.eprj3` 磁盘文件——编辑器和磁盘双向同步，并发改写会撞车。要直接写文件就走路线 B，且先 `format validate`。

**规模与超时**
- 大代码用 `--code-file`（Windows 命令行约 32 KB 上限，超了 spawn 阶段就 `ENAMETOOLONG`，连信封都没有）。
- 器件多时分批 invoke，每批 20–25 个，`--timeout` 留余量（默认 60000 ms，上限 86400000）。超时后代码**不会**被中断，迟到结果被丢弃。
- `--args` 只能是 JSON 对象；走 MCP 时数组会被拒。

**发现而非猜测**
- 用命令前先 `--help`；写 API/格式代码前先 `doc api` / `doc format`。**本机安装的客户端是唯一权威**，在线文档和旧示例会滞后。
- 选项接口也能查：`lceda-pro doc api --class-name ISCH_SourcePrimitiveComponentAddOptions` 会给出字段、类型、必填和枚举值。
- 长操作（自动布线、几百颗器件）先告诉用户再跑。

## 阶段门流程（⏸ = 停下来等用户确认）

| 阶段 | 做什么 | 产物 / 验收 | 停 |
| --- | --- | --- | --- |
| 1 工程 | `createProject` + `openProject` + 建原理图/图页/PCB/Board | UUID 列表、磁盘出现工程目录 | ⏸ 工程名与目录确认后 |
| 2 选型 | 系统库查器件，锁定立创编号 | 器件表：位号/型号/立创编号/封装/数量，且贴片库有货 | ⏸ 用户点头再画图 |
| 3 原理图 | Source API 放器件、读引脚几何、拉线、放网络符号 | 图页源码文件、截图 | — |
| 4 校验 | 落盘屏障 → 画布屏障 → `SCH_Drc.check` → 导出网表 | DRC 0 违规；网表**人工核对**连接 | ⏸ 网表确认后才进 PCB |
| 5 PCB | 板框 → `importChanges(force=true)` → 布局 → 自动布线（作业轮询）→ `PCB_Drc.check` | DRC 0 个 error（warning 另计）、布线 `completed` | ⏸ |
| 6 导出 | Gerber / BOM / 坐标 / STEP 存到工程目录 | 文件存在且非空 | — |
| 7 交付 | 报告路径；下单只返回 URL | 订单链接或文件清单 | ⏸ 开下单页前必须确认 |

阶段 3–5 的可运行片段见 `references/workflow-api.md`。

## 两条路线怎么选

| | A：扩展 API（invoke） | B：直接写 `.eprj3` 源文件 |
| --- | --- | --- |
| 上手成本 | 低 | 中（要先读格式参考） |
| 适合 | 交互操作、校验、导出、自动化测试 | 批量生成、代码评审、Git 管理 |
| 器件库 | 编辑器内置可直接搜 | 必须从编辑器导出里捡 |

推荐混合：API 建骨架 → API 放一次器件并保存 → 从磁盘读库文档 → 脚本生成业务记录 → `format validate` → 等编辑器重载 → API 复核（对象数 / DRC / 截图）。细节见 `references/workflow-files.md`。

## 验收清单（交付前逐条对）

- DRC：PCB 设计规则检查 **0 个 error**。注意 `strict=true` 的布尔门禁把 warning 也算不通过（典型：刻意悬空的引脚 `CHECKFLOATPIN`），要区分就取详细模式按 `type` 过滤。
- 叠层、板框尺寸与需求一致（例：L1 信号 / In1 GND / In2 5V / L4 信号；3800 × 1950 mil = 96.5 × 49.5 mm）。
- BOM：每颗料都有立创编号，且嘉立创贴片库有货；BOM 行数可能比器件数多（只放在 PCB 上的件，如二维码）。
- 导出：Gerber（常为压缩包）、BOM、坐标文件存在且非空。
- 网表：**人工核对**。AI 生成的原理图会连错，每次跑出来的网表和 BOM 也可能不同。
- 器件位置、走线与参考工程不同是正常的；以 DRC 清零 + BOM 有货为准。

## 已知限制（别承诺做不到的事）

- **仿真没有一条龙命令。** CLI 没有专门的仿真命令（本机实测如此）；但 API 里确实有 `SCH_SimulationEngine.pushData`（向仿真内核发数据）、`SCH_ManufactureData.getSimulationNetlistFile`、`LIB_SimulationModel` 与 SPICE/动态引擎事件枚举，官方另有 `easyeda-simulation-engine`（NGspice + SimulIDE）和多个仿真扩展。**能不能靠 invoke 端到端跑仿真未实测**，需要时现场验证并如实说明，不要承诺。
- 嘉立创EDA 不支持 PCB 电磁/热仿真；官方有 `eext-kipi-power-integrity` 扩展（基于 KiPI 做 DC 压降、电流密度、过孔电流、温度、AC PDN 阻抗），要这类分析先查它。
- 3D 光追预览只能在客户端手动打开，CLI 出不了光追图。
- 器件搜索是模糊的：精确立创编号用 `getByLcscIds()` / `searchByProperties()`，批量用 `batchSearchDevices()`，别默认第一条命中就是目标料。
- 下单 API 是静默生成**真实订单数据**；不要用 `place*Order`（beta、交互、参数未定）。默认把 URL 给用户，由他决定是否打开。

## 故障速查

| 现象 | 处理 |
| --- | --- |
| `lceda-pro: command not found` | 用完整路径或重开终端；确认装的是专业版桌面客户端 |
| `doctor` → `connected:false` | 打开嘉立创EDA，或 `lceda-pro open` |
| 搜不到器件 | 查网络；确认 `mode query` 是 `half_offline`（`offline` 下系统库查询不走线上） |
| `invoke` ok 但结果不对 | 看 `value`，确认 session id 正确、工程/文档已打开 |
| 写文件被拒或看不见 | 路径在白名单外，查 `getProjectsPaths()`，写到 `projects/<工程>/` 下 |
| 导出返回 `false` | 同名文件已存在，先删或换目录 |
| `--code` 报 `ENAMETOOLONG` | 改用 `--code-file` |
| `invoke` 超时 | 抬 `--timeout`、拆小批次；代码可能还在跑 |
| 路径乱码 / 写入失败 | 工程放短的纯英文路径，不要空格 |
| PowerShell 抓不到输出 | 用 bash（Git Bash 正常）；或 `| Out-String` / `Start-Process -RedirectStandardOutput` |
| Agent 会话卡住 | 发“继续”；不行就关会话重开 |

## 官方资料与三条路线

官方把 **CLI 定为当前主推的 AI 接入方式**（lceda.cn/page/about：比 API 桥接更快更稳定更省 token），本 skill 走的就是这条。官方另有两条仍在维护的路线，以及一个与我们重叠的官方 skill：

| 路线 | 入口 | 什么时候换过去 |
| --- | --- | --- |
| CLI（本 skill） | 客户端自带 `lceda-pro` / `--mcp` | 默认走这条 |
| 桥接 | 官方 `easyeda-api-skill` + `run-api-gateway.eext`（WebSocket，端口 49620–49629） | Agent 不便跑 CLI、想用 HTTP `POST /execute`、调试扩展 |
| 格式生成 | 官方 `easyeda-format-skill`（JSON Schema + `validate-source.js`） | 批量生成、Git 管理、代码评审 |

值得知道的官方资产：

- **官方 `easyeda-cli-skill`**：与本 skill 同路线，带只读跨平台探测器（`scripts/detect-easyeda-cli.sh/.ps1/.cmd`），可与本 skill 并存；装它时 skills 目录用 `~/.qoder-cn/skills`（它 README 写的是 Claude Code 的路径）。
- **官方 `easyeda-schematic-review-skill`**：只读原理图审查（55 条规则 + AI 复核 + 证据要求 + 标注截图 + 离线 HTML 报告），正好补“网表人工核对”这一环，可当交叉验证用。
- 官方 `easyeda-client-cli` 仓库里有三篇文档：`easyeda-cli.md`、`cli-for-ai.md`、`easyeda-format.md`（V3 格式：日志文档、记录结构、最终一致性、单位体系）。
- 官方 `how-to-start-for-ai.md`（扩展 API 指南的 AI 版）比 `cli-for-ai.md` 更新更细，值得一并读。
- 按用途找官方扩展：自动布线（Freerouting / KiRouting / DeepPCB）、仿真（NGspice / SimulIDE / LTspice）、电源完整性（KiPI）、下单前 DFM 检查、AI 生成 3D 外壳、数据手册转 3D 模型——清单见 `references/official-resources.md`。

**官方文档会滞后于本机**，已实测到的冲突：`easyeda-client-cli` README 写 `session open` 与 `invoke --ext-uuid eda "<代码>"`，本机 4.1.126 / 4.1.128 却是顶层 `open` + `invoke --session <id> --code|--code-file`；两份 AI 文档对 DRC 的 `strict` 说法相反（本机 `doc api`：三参必填，`strict=true` 时 warning 也算不通过）。**一律以本机 `--help` / `doc api` 为准。**

## 参考文件（需要时再读）

- `references/official-resources.md`：官方文档站与 GitHub 仓库索引、三条路线对比、版本门槛、API 稳定性承诺、社区方案（标注非官方）。
- `references/cli-reference.md`：命令树、信封、invoke/doc/format 选项、已核实的关键 API 签名、坐标系、MCP 模式。
- `references/workflow-api.md`：路线 A 分阶段可运行 JS 片段（建工程→选型→原理图→校验→PCB→导出→下单）。
- `references/workflow-files.md`：路线 B，`.eprj3` 记录格式、写入规则、`format validate`、写后复核。
- `references/acceptance-and-troubleshooting.md`：验收细则、已知限制展开、提示词模板（准备提示词 + 设计提示词）。

## 权限与安全

- 逐条看过命令再批准，不要在有重要数据的机器上开“跳过所有权限”。
- 不要重命名或移动工程目录，也不要手改工程文件（文件夹工程与编辑器双向同步）。
- API Key 只放环境变量或工具自己的凭据存储，不进提示词、工程文件、README 或 git。
