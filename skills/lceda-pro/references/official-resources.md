# 官方资料索引与三条官方 AI 路线

> 核对时间 2026-12-18。来源：prodocs.lceda.cn、lceda.cn/page/about、github.com/easyeda（用 `gh api` 实读 README 与仓库列表）、本机 `lceda-pro doc api`。
> 链接和星标数会变，用之前先确认；**命令与 API 签名一律以本机 `--help` / `doc api` 为准**。

## 1. 一句话结论

官方把 **CLI 路线**定为当前主推的 AI 接入方式。lceda.cn/page/about 原文：

> 专业版客户端CLI使用文档（github.com/easyeda/easyeda-cli-skill）：可以通过操作客户端CLI实现完整编辑器API能力，**比使用API桥接更快更稳定更省token，目前主推荐这个方式通过AI使用嘉立创EDA专业版**。

本 skill 走的就是这条。官方另有两条仍在维护的路线（桥接 skill、格式生成 skill），并且**已经有一个与我们高度重叠的官方 `easyeda-cli-skill`**（见第 8 节）。

## 2. 官方文档站（prodocs.lceda.cn）

| 用途 | 链接 |
| --- | --- |
| 扩展 API 开发指南首页（什么是扩展 API、四个分类与命名前缀、“I 开头不等于接口”、读参考文档的常识） | /cn/api/guide/ |
| **For AI：快速开始（CLI 优先）**——官方给 Agent 的总入口：CLI 路线 + 扩展工程初始化 | /storage/texts/api/guide/how-to-start-for-ai.md |
| **For AI：命令行客户端**（= easyeda-client-cli 仓库里的 cli-for-ai.md） | /storage/texts/api/guide/cli-for-ai.md |
| 命令行客户端（人读版） | /cn/api/guide/cli.html |
| 如何开始（人读） / 调用扩展 API / 扩展配置文件 / 错误处理 / 多语言 / 内联框架 / 扩展广场 | /cn/api/guide/how-to-start.html、invoke-apis.html、extension-json.html、error-handling.html、i18n.html、inline-frame.html、extensions-marketplace.html |
| **接口稳定性**（API 版本承诺） | /cn/api/guide/stability.html |
| 辅助项目：easyeda-api-sdk、pro-api-types | /cn/api/guide/ancillary-projects.html |
| 扩展的获取和使用（用户视角） | /cn/api/user-guide/using-extension.html |
| **API 参考**（含 `DMT_Source*`、`SCH_Source*`、`SCH_SimulationEngine`、`LIB_SimulationModel`、`ISCH_DocumentAutoLayoutOptions` / `AutoRoutingOptions` 等） | /cn/api/reference/pro-api.html |
| 仿真教程 / 编辑器教程 / 常见问题 | /cn/simulation/introduction/、/cn/introduction/introduction/、/cn/faq/ |
| 国际版对应站 | prodocs.easyeda.com（how-to-start-for-ai 里给的 CLI 文档地址是 prodocs.easyeda.com/docs/cli-for-ai.md） |

### how-to-start-for-ai.md 里值得抄进肌肉记忆的要点

- CLI 是推荐集成路径；推荐**半离线 + 本地 `.eprj3`**；不要让 AI 直接读写 `.eprj3`（编辑器双向同步，并发改写会撞车）。
- 优先 Source 类；PCB Source 是 alpha、help 里没有签名 → **实际调用验证；不要因为 `doc api` 没列出方法就断定类型不存在**（`SCH_SourceDrc`、`SCH_SourceNet` 就是这种）。
- 等待屏障签名：`sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 })`、`dmt_Project.waitForReady(projectUuid?, timeoutMs?)`、`sch_SourceDocument.waitForPersistReady({ projectId, docIds?, timeoutMs? })`。
  **批量写完再等一次**——每写一条就加屏障会给后端加压。两条链独立，只等下一步真正依赖的那条。
- 器件搜索带分页参数：`lib_Device.search('STM32F103C8T6', undefined, undefined, undefined, 5, 1)`；结果里有 `dev.symbol.uuid` / `dev.symbol.libraryUuid`，可直接喂给 `lib_Symbol.getGeometry`。
- 导线 `line` 也可以是点数组 `[[x1,y1],[x2,y2]]`；**只有当引脚是某条线段的端点时才算连接**（比“交叉不算连接”更严格）。
- 官方明说：**不要依赖内置自动布局，效果差**（API 里确实有 `ISCH_DocumentAutoLayoutOptions`）。
- 扩展工程是另一条赛道：Node ≥ 20.17.0；`git clone --depth=1 https://github.com/easyeda/easyeda-api-sdk.git`；`extension.json` 的 `name` 只能 `a-z0-9-`、5–30 字符，`uuid` 留空由首次 build 回填；入口 `/src/index.ts`；`npm run build` → `build/dist/<name>_v<version>.eext`；**导入只能人工**（高级 → 扩展管理器 → 导入）；改完要升 version。

## 3. 官方 GitHub（github.com/easyeda，100+ 仓库）

### 3.1 官方 AI Skill 包（Agent Skills 标准）

| 仓库 | 干什么 | 关键点 |
| --- | --- | --- |
| **easyeda-cli-skill** | CLI 路线官方 skill + 跨平台探测器 | `scripts/detect-easyeda-cli.sh / .ps1 / .cmd` **只读**检测安装目录、发行版、版本、是否在 PATH，不安装/不启动/不关闭编辑器；安装 = 下载 ZIP → 改名 `easyeda-cli` → 放进 skills 目录（`SKILL.md` 直接在文件夹里）→ 重启 Agent |
| **easyeda-api-skill** | 桥接路线官方 skill | 结构化 API 文档 + Node WebSocket 桥接服务（端口 49620–49629）+ 编辑器内 `run-api-gateway.eext`；用 Releases zip 安装后 `npm install`；在线 API 文档 https://easyeda.github.io/easyeda-api-skill/ ；用 `curl POST /execute` 发代码 |
| **easyeda-format-skill** | 格式生成 skill | 类型索引 / 文档层 / 图元层 / 示例 / JSON Schema + `validate.js`（单条图元）+ `validate-source.js`（整份 eprj3 源文件）；在线文档 https://easyeda.github.io/easyeda-format-skill/ ；`FORMATLOG_*.md` 记录 V3→V4 变化 |
| **easyeda-schematic-review-skill** | 只读原理图审查 | 55 条规则（R001–R060）+ AI 复核；每条发现必须引用器件 UID/引脚/网络/属性/DRC/BOM 行；P0/P1 配标注截图；离线 HTML 报告；支持 Bridge / CLI / 离线 `.enet` 三模式；**只读，不改工程**；不审 PCB 布局、走线、SI、仿真 |
| **spice-model-skill** | 数据手册 → ngspice 模型 | 按器件族给建模套路并跑仿真验证；缺 ngspice 时下载到私有目录；不是安全沙箱（`.control` 能读写文件）；不等于厂商认证模型 |
| extension-dev-skill、extension-dev-mcp-tools | 让 Agent 开发 / 调试扩展 | 官方扩展开发技能包与 MCP 调试服务 |
| easyeda-eprj3-skill、easyeda-eprj3-format、easyeda-enhanced-schematic-skill、easyeda-file-format、easyeda-file-format-v2、easyeda-netlist-format、easyeda-std-file-format | 格式族 | 写文件前先看对应格式定义 |

### 3.2 CLI、桥接与框架

- **easyeda-client-cli**：CLI 官方仓库，三篇文档——`easyeda-cli.md`（双语概览）、`cli-for-ai.md`（给 Agent）、`easyeda-format.md`（`.eprj3` / `.epro2` 背后的 V3 格式：日志文档、记录结构、最终一致性、单位体系）。
- **eext-run-api-gateway**：编辑器内的 WebSocket 网关扩展（桥接路线必需）。
- **jlc-mcli**（npm `@jlceda/mcli`，预览版）：一棵命令树同时服务 shell 与 MCP 的框架——本会话接入的 `lceda` MCP 三件套（help / discover / call）就是它。

### 3.3 按用途找官方扩展（需要时去查，别自己重造）

| 用途 | 官方仓库 |
| --- | --- |
| 自动布线 | `easyeda-pcb-router`（基于 Freerouting 的无 GUI CLI 服务）、`eext-freerouting-intergration`、`eext-kirouting-integration`、`eext-rubberband-autorouter`、`eext-open-auto-router`、`eext-deeppcb-autorouter`（接 DeepPCB 做 AI 布线） |
| 仿真 | `easyeda-simulation-engine`（NGspice + SimulIDE）、`eext-simulation-with-ngspice` / `-simulide` / `-ltspice`、`circuitjs1-easyeda`、`eext-circuitjs1-simulator` |
| 电源完整性 / 信号分析 | `eext-kipi-power-integrity`（基于 KiPI：DC 压降、电流密度、过孔电流、温度、AC PDN 阻抗、耦合噪声）、`eext-timing-analysis`、`eext-diff-pair-assistant`、`eext-quick-equal-length`、`eext-signal-absence-detection`、`eext-netlist-explorer`、`eext-bom-compare` |
| 下单前检查 | `eext-jlc-order-dfm-checker` |
| 3D / 外壳 | `eext-pcb-enclosure-generator`（解析 PCB STEP，AI 生成 3D 外壳并可对话微调）、`eext-device-model-generator`（数据手册 PDF → 3D 模型）、`easyeda-3d-raytracer-material`（光追材质，可让 AI 生成）、`eext-pcb-render-with-blender` |
| 编辑器内 AI | `eext-easyeda-api-agent`（自然语言/语音调扩展 API）、`eext-chat-with-ai-kimi`、`eext-ai-library-builder`、`eext-ai-symbol-builder`、`eext-ai-device-standardization`、`eext-ai-reuse-block-placement`、`eext-knowledge-base`、`eext-datasheet-helper` |
| 导入导出 / 转换 | `kicad-to-easyeda-eprj3`、`eext-export-hyperlynx`、`eext-export-gencad`、`eext-mcad-integration-with-freecad` / `-fusion360` / `-solidworks`、`eext-export-design-report`、`eext-export-design-archive`、`eext-interactive-bom`、`eext-interactive-html-bom` |
| 教程案例 | `using-easyeda-cli-to-design-pcb-with-ai`（本 skill 的来源教程） |

### 3.4 版本门槛（来自 easyeda-cli-skill README）

| 能力 | 最低客户端版本 |
| --- | --- |
| CLI 本体 | v4.1.70+ |
| Source API | v4.1.83+ |
| 落盘等待 `waitForPersistReady` | v4.1.106+ |
| 画布一致性等待 `waitForAllDocsConsistent` | v4.1.118+（官方建议直接用 v4.1.118+） |

本机 4.1.128 全部满足。客户端下载：lceda.cn/page/download（国内版）/ easyeda.com/page/download（国际版）。

## 4. 三条官方 AI 路线怎么选

| 路线 | 入口 | 适合 | 代价 |
| --- | --- | --- | --- |
| **CLI（本 skill）** | 客户端自带 `lceda-pro` / `easyeda-pro`，或它的 `--mcp` 模式 | 官方主推；本地工程、交互操作、校验、导出、CI | 需要桌面客户端在跑；命令与签名随版本变，必须现读 |
| **桥接** | `easyeda-api-skill` + `run-api-gateway.eext` | Agent 不便跑 CLI、想用 HTTP `POST /execute`、做扩展调试 | 多装一个扩展 + Node 服务；官方说比 CLI 更慢更费 token |
| **格式生成** | `easyeda-format-skill`（JSON Schema + 校验器） | 批量生成、Git 管理、代码评审 | 库文档要从编辑器导出里捡；V3/V4 有差异；必须 `validate` |

推荐混合：CLI 建骨架 → CLI 放一次器件并保存 → 读盘捡库文档 → 脚本生成业务记录 → `format validate` → 等重载 → CLI 复核。

## 5. 官方对扩展 API 的稳定性承诺（stability 页）

- 扩展 API 有**自己的** `major.minor.patch`，不等于客户端版本号；大更新通常跟随客户端的主要/次要版本。
- 破坏性改动（删已弃用方法、改行为）只在 **major**；新 API 与缺陷修复在 **minor**；**类型定义**的改动可能出现在 **patch**（不影响运行代码）。
- “开发阶段的 API” 只有扩展被设为开发版本时可用，文档里有显著标识——脚本里碰到这类 API 要格外小心。
- 官方承诺尽可能延长已弃用方法的生命周期，但**扩展不会自动升级到 major**。

## 6. 已观察到的“官方文档 ≠ 本机”实例（一律以本机为准）

- easyeda-client-cli README 的快速开始写 `session open` 和 `invoke --ext-uuid eda "<代码>"`；本机 4.1.126 与 4.1.128 都是顶层 `open` + `invoke --session <id> --code|--code-file`。
- how-to-start-for-ai 的 DRC 示例用 `check(false, false, false)`（strict=false），cli-for-ai 却说 strict 目前恒传 `true` → 用本机 `doc api` 签名确认。
- cli-for-ai 里 `lib_Device.search('0603WAF1001T5E')` 是单参，how-to-start-for-ai 里带分页参数。

## 7. 社区 / 第三方（**非官方**，自行判断风险）

- `biosshot/easyeda-copilot`：第三方 MCP + `.eext` 扩展，把 MCP Agent 接到真实原理图/PCB 数据。
- npm `lceda-connect`：第三方 MCP/CLI；API 文档材料来自 easyeda-api-skill，但只装 npm 包时没有文档数据可用。
- `easyeda-agent`（GitCode 镜像）：CLI / daemon / 连接器三层，提供 typed 原理图/PCB 动作，MCP 只是可选入口。
- Qoder 市场 Skill「嘉立创 EDA 插件构建器」（即 `extension-dev-skill`）：让 Agent 帮你写扩展插件。
- 媒体文章（eet-china、pcpop、CSDN、掘金等）只作背景，不作依据。

## 8. 我们这个 skill 和官方 easyeda-cli-skill 的关系

- 官方那个偏“通用 Agent + 跨平台探测”；我们这个偏“你的机器 + 你的流程”：已在本机核对过的签名、阶段门与 ⏸ 停点、验收清单、提示词模板、官方资料索引，以及与 `lcsc` / `jlcpcb` / `bom` / `hardware-product-development` 的分工。
- 两者不冲突，可以并存。需要跨平台找客户端时，直接用官方只读探测器：`bash <官方 skill 目录>/scripts/detect-easyeda-cli.sh --text`。
- 装官方 skill 时注意：它 README 写的是 Claude Code 的 `~/.claude/skills`；Qoder 用 `~/.qoder-cn/skills`（`SKILL.md` 必须直接在该文件夹里）。
