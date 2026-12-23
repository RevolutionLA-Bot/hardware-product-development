# lceda-pro CLI 速查

> 权威来源是**本机安装的客户端**：`lceda-pro <command> --help`、`lceda-pro doc api`、`lceda-pro doc format`。
> 本文签名在 `JLCEDA Pro 4.1.126.e878aa07`（2026-12-17）与 `4.1.128.eafc08c8`（2026-12-18）上各核对过一遍，两版一致。客户端会自动升级，版本变了就现读，别照抄。

## 1. 命令树

| 用途 | 命令 |
| --- | --- |
| 总览 / 版本 | `lceda-pro --help`（首行 = 产品名 + 版本） |
| 命令模糊搜索 | `lceda-pro --search <keyword>` |
| 任意子命令用法 | `lceda-pro <command> --help` |
| 探测端点 | `lceda-pro doctor` |
| 开窗口 / 开工程 | `lceda-pro open [--path <.eprj/.eprj2/.eprj3/.elib>] [--headless <boolean>]` |
| 置前窗口 | `lceda-pro activate` |
| 优雅停服务 | `lceda-pro stop` |
| 会话列表 | `lceda-pro session list` |
| 关闭会话 | `lceda-pro session close --session <id> [--destroy <boolean>]` |
| 强杀卡死会话 | `lceda-pro session abort --session <id>`（最后手段，丢未保存修改） |
| 运行模式 | `lceda-pro mode query` / `lceda-pro mode switch --target half_offline\|offline` |
| 执行 JS | `lceda-pro invoke --session <id> ...` |
| 列出会话已知扩展 | `lceda-pro functions --session <id>` |
| 查编辑器 API | `lceda-pro doc api [--search <kw>] [--class-name <C>] [--method-name <M>]` |
| 查扩展注入 API | `lceda-pro doc external --session <id> [--class-name <group>]` |
| 查设计文件格式 | `lceda-pro doc format [--search <kw>] [--class-name <T>]` |
| 校验 eprj3 源文件 | `lceda-pro format validate --file <path> [--lenient <boolean>] [--no-schema <boolean>] [--max-problems <n>]` |
| 当 MCP 服务器 | `lceda-pro --mcp stdio` / `lceda-pro --mcp http [--host --port --token --cors]` |

要点：

- 只有 `--help`、`doctor`、`doc api`、`doc format`、`format validate` 不需要编辑器在跑；其余要桥接（同一时间只有一个桥）。
- `mode switch` 是**全局**的（所有窗口一起变，窗口与会话本身不重载、在跑的 invoke 不受影响），online 不能作为目标也不能从它切走；返回 `{previous, mode, changed}`。
- 模式决定系统库行为：**half_offline 下系统库查询走线上**，切到 offline 就查不到线上器件——搜不到料时先看模式。
- `session close` 默认**不**销毁可见窗口（窗口可能属于用户、可能含未保存修改）；脚本/循环里必须显式 `--destroy true`。
- `open` 不带 `--path` 只会开一个空编辑器；带 `--path` 才是打开工程，且**不会**自动打开图页。
- `--mcp http` 要对外暴露时必须绑 `--host` 并设 `--token`，否则等于把编辑器开放给所有能连到该端口的人。

## 2. 响应信封

```json
{ "ok": true, "value": {}, "logs": [], "durationMs": 12 }
{ "ok": false, "error": { "code": "EXECUTION_ERROR", "message": "..." } }
```

- 一般只看顶层 `ok`。
- 两个例外：`invoke` 的 `ok:true` 只表示代码跑完（看 `value`）；`format validate` 的 `ok:true` 可能伴随 `value.ok:false`（看 `value.summary` / `value.problems`）。
- `--help` 的示例里出现过 `--fail-on-problem`，但选项列表里没有它——用之前先 `--help` 确认本机是否支持。

## 3. invoke 选项

| 选项 | 说明 |
| --- | --- |
| `--session` | 会话 id（字符串或正整数） |
| `--code` | 源码片段（async 函数体），用 `return` 返回结果，可直接 `await`；约 32 KB 命令行上限 |
| `--code-file` | 从文件读源码（`-` = stdin）；大代码/生成代码用它 |
| `--fn` | 函数名，默认 `run` |
| `--args` | JSON 对象，代码里通过 `__CLI__.args` 读；非对象值被拒（`INVALID_ARGS`），MCP 上数组被拒 |
| `--ext-uuid` | 扩展 id，默认 `eda` |
| `--timeout` | 单次调用预算 ms，1–86400000，默认 60000；超时后代码**不中断**，迟到结果被丢弃（`error.cause.executionState`） |

代码契约：每次 `invoke` 都是全新的函数体，**变量不跨调用保留**——每个片段都要重新取工程上下文（或用 `--args` 传 id）。
CLI 默认已开全部权限，脚本可读写本地文件、访问系统接口，不需要额外开关——所以更要只写工程目录内。

## 4. 会话

```bash
lceda-pro open                      # → value.sessionId / renderId / path / headless
lceda-pro open --path "C:/.../MyBoard/MyBoard.eprj3"
lceda-pro open --headless true      # 隐藏窗口
lceda-pro session list              # origin: cli | user，status: alive | closed
lceda-pro session close --session <id> --destroy true
```

`session list` 里的 `origin` 决定能不能动它：`user` 的窗口不要关。

## 5. 查 API 的三级渐进

```bash
lceda-pro doc api                                        # value.types：全部类/接口/枚举
lceda-pro doc api --search createBoard                   # → { name, comment, visibility, matchedMethods }
lceda-pro doc api --class-name DMT_Project               # value.methods + callPath
lceda-pro doc api --class-name DMT_Project --method-name createProject   # params / returns / isAsync / example
lceda-pro doc api --class-name ISCH_SourcePrimitiveComponentAddOptions   # 选项接口的 fields（含 required / enumValues）
lceda-pro doc api --class-name EPCB_LayerId              # 枚举值
lceda-pro doc format --class-name TMSchComponent         # 记录字段定义
```

- `callPath` 就是 `eda` 上的属性名：`DMT_Project` → `eda.dmt_Project.createProject(...)`。
- 域前缀：`DMT_` 文档树/工程/板/编辑器控制，`SCH_` 原理图图元，`PCB_` PCB 图元，`LIB_` 器件库，`SYS_` 系统，`E*_` 枚举。
- 英文关键词搜索更准（`--search`）；国内版返回的 `comment` 是中文。
- 不是每个方法都带 `example`，没有就按参数类型推。
- PCB / DMT 的 Source 类在 `doc api` 里是 @alpha 或缺席，**用前必须在本机核实**，不要抄文档签名。
- **`doc api` 没列出方法 ≠ 运行时没有这个类型**（官方 how-to-start-for-ai 明确提醒：`SCH_SourceDrc`、`SCH_SourceNet` 就是这种）：实际调用验证，失败再回退到文档层类。
- 同一个方法在不同官方文档里参数写法可能不同（例：`lib_Device.search` 单参 vs 带分页参数）→ 用 `doc api --class-name LIB_Device --method-name search` 核对本机签名。

## 6. 已核实的关键签名（4.1.126 / 4.1.128）

工程与文档

| 方法 | 参数 | 返回 |
| --- | --- | --- |
| `eda.dmt_Project.createProject` | `projectFriendlyName`（必填）, `projectName`（仅 `a-zA-Z0-9` 与中划线，可省）, `teamUuid?`, `folderUuid?`, `description?`, `collaborationMode?`, `fileFormat?`（默认 EPRJ3，仅半离线/全离线生效） | 工程 UUID，`undefined` = 失败 |
| `eda.dmt_Project.openProject` / `waitForReady` / `getCurrentProjectInfo` | — | — |
| `eda.dmt_Schematic.createSchematic` / `createSchematicPage` | — | UUID |
| `eda.dmt_Pcb.createPcb` / `eda.dmt_Board.createBoard(schUuid, pcbUuid)` | — | UUID / 板名 |
| `eda.dmt_EditorControl.openDocument(uuid)` / `waitForDocumentReady(tabId)` / `zoomToAllPrimitives()` / `getCurrentRenderedAreaImage(tabId)` | — | tabId / 图像 Blob |

原理图 Source（首选，按名字寻址，不依赖当前打开的图页）

| 方法 | 选项字段 | 返回 |
| --- | --- | --- |
| `eda.sch_SourcePrimitiveComponent.add` | `projectId`, `schematicName`, `pageName`, `libraryUuid`, `name`, `x`, `y`（必填）；`designator?`, `rotation?`, `mirror?`, `subPartName?`, `properties?`（整表覆盖式写入） | `{ok,value}`，value 含图元 ID 与位号 |
| `...addNetFlag` | `projectId`, `schematicName`, `pageName`, `type`（`Power` / `Ground` / `AnalogGround` / `ProtectGround`）, `net`, `x`, `y`；`rotation?`, `mirror?` | 网络符号图元 ID |
| `eda.sch_SourcePrimitiveWire.add` | `projectId`, `schematicName`, `pageName`, `line`（`Array<number>` 或 `Array<Array<number>>`）；`net?` | 导线组 ID 与写入的网络名 |
| `eda.sch_SourcePin.getGeometry` | `projectId`, `schematicName`, `pageName`, `primitiveId` | 引脚几何列表（连接点、`side`、`length`、`direction`、`bodyBBox`） |
| `eda.sch_SourceDocument.waitForPersistReady` | `{ projectId }` + `docIds?`, `timeoutMs?`（默认 30000，上限 120000） | 已排空或 `notApplicable` |

- Source 写入**不合并、不吸附、不改写**已有导线：端点必须与 `getGeometry()` 的连接点完全一致；线段只能水平或垂直；T 型连接要先拆成两段；导线“路过”引脚不算连接。
- `add` 的 `x/y` 是器件**锚点**，不是几何中心；要判断本体范围先读 `LIB_Symbol.getGeometry(symbolUuid, libraryUuid, subPartName?)`。
- `properties` 里不要塞内部键（`Symbol` / `Device` / `Footprint` / `Unique ID` …），会被拒。
- `PERSIST_TIMEOUT` 可重试（抬到上限），`PERSIST_FAILED` 是真失败，`INTERNAL_ERROR` 是内核错误，云端/非文件夹工程返回 `{ notApplicable: true }` 视为成功。

器件库

| 方法 | 用途 |
| --- | --- |
| `eda.lib_LibrariesList.getSystemLibraryUuid()` | 系统库 UUID（半离线下去线上查） |
| `eda.lib_Device.search(key, libraryUuid?, classification?, symbolType?, itemsOfPage?, page?)` | 模糊搜索，可能返回近似件或社区伪编号。本机签名如此（官方 how-to-start-for-ai 里的 `search('STM32F103C8T6', undefined, undefined, undefined, 5, 1)` 正是这个形状）；返回 `Array<ILIB_DeviceSearchItem>`，条目里有 `symbol.uuid` / `symbol.libraryUuid` 可直接喂给 `LIB_Symbol.getGeometry` |
| `getByLcscIds()` / `searchByProperties()` | 精确按立创编号查 |
| `batchSearchDevices()` | 批量选型 |

校验与导出

| 方法 | 参数 | 返回 |
| --- | --- | --- |
| `eda.sch_Drc.check(strict, userInterface, includeVerboseError)`（beta，三参必填） | 非交互写法 `check(strict, false, false)`；`includeVerboseError=true` 返回 `ISCH_DrcError[]`（`type`: `fatalError` / `error` / `warn`）；**`strict=true` 时 warning 也算不通过**（如刻意悬空引脚 `CHECKFLOATPIN`）；依赖画布，Source 写完要先 `waitForAllDocsConsistent` | 布尔门禁或违规数组 |
| `eda.pcb_Drc.check(true,false,false)` / `checkDetailed()` / `getDrcResult()`（均 beta） | `checkDetailed` 执行检查并返回展平明细；`getDrcResult` 读最近一次结果 | 通过布尔 / 明细 |
| `eda.sch_ManufactureData.getNetlistFile(name, 'Protel2')` | — | `File` |
| `eda.sch_ManufactureData.getBomFile(fileName?, fileType: 'xlsx'\|'csv', template?, filterOptions?, statistics?, property?, columns?, assemblyVariantsConfig?)` | — | `File \| undefined` |
| `eda.sch_ManufactureData.getPngFile(name, { width })` | — | `File` |
| `eda.pcb_ManufactureData.getGerberFile(fileName?, colorSilkscreen?, unit?: 'mm'\|'inch', digitalFormat?, other?, layers?, objects?)` | `objects` 默认按嘉立创生产需求 | `File \| undefined` |
| `eda.pcb_ManufactureData.getBomFile(name, 'xlsx')` / `getPickAndPlaceFile(name, 'csv')` / `get3DFile(...)` / `getPdfFile(...)` / `getInteractiveBomFile(...)` | — | `File` |
| `eda.pcb_Net.getAllNetsName()` | — | 网络名列表 |

PCB 文档

| 方法 | 说明 |
| --- | --- |
| `eda.pcb_Document.importChanges(uuid?, force?)` | 相当于“设计 → 导入变更”；`force=true` 跳过弹窗并等待完成；游离 PCB 返回 `false` |
| `eda.pcb_Document.startAutoRouting(props?)` | 返回作业句柄 `{ jobId }`，立即返回 |
| `getAutoJobStatus(jobId)` | `state`: `queued` / `running` / `completed` / `canceled` / `failed`，另有 `progress` / `error` / `partial` |
| `getAutoJobLog(jobId)` | `{ logs, result, progress }` |
| `cancelAutoJob(jobId)` | 取消（已算出的几何被丢弃，只有 `completed` 才提交） |
| `beginCommandGroup` / `commitCommandGroup` / `rollbackCommandGroup` | 批量编辑可整体回滚 |
| `eda.pcb_Document.save()` / `eda.sch_Document.save()` | 保存 |

- 自动布线用超快引擎：`optimization: 2`（`EPCB_AutoRoutingOptimization.ULTRA_FAST`）。该引擎下 `RoutingNets` / `cornerStyle` / `layers` / `ignoreNets` 被忽略，布线范围由 `engineConfig.classes` / `skipNets` 决定；层字段非法会在返回 `jobId` 之前抛 `INVALID_PARAM`。
- PCB 编辑器激活时 `SCH_Document.waitForAllDocsConsistent()` 返回 `ok:false` 且 `timeout:false`、时长 0，表示“不可用”而不是“超时”。

文件与环境

| 方法 | 说明 |
| --- | --- |
| `eda.sys_FileSystem.saveFileToFileSystem(uri, fileData, fileName?)` | `uri` 以 `/` 结尾视为目录；**没有 force 参数**，返回布尔 |
| `readFileFromFileSystem(uri)` / `listFilesOfFileSystem(dir, recursive?)` / `deleteFileInFileSystem(uri, force?)` | — |
| `getProjectsPaths()` / `getEdaPath()` / `getLibrariesPaths()` | 白名单根目录 |
| `eda.sys_Environment.isClient()` / `isHalfOfflineMode()` / `getEditorCurrentVersion()` | 环境自检 |
| `eda.sys_Window.open(url, '_blank')` | 同步、无返回值 |

下单（静默生成真实订单数据）

| 用途 | API |
| --- | --- |
| PCB 打样 | `eda.pcb_ManufactureData.getPcbOrderUrl()` |
| 器件/BOM | `pcb_` 或 `sch_ManufactureData.getComponentsOrderUrl()` |
| SMT | `getSmtComponentsOrderUrl()` |
| 布局服务 / 3D 外壳 | `getLayoutOrderUrl()` / `get3DShellOrderUrl()` |

不满足下单条件时返回 `undefined`。默认把 URL 交还用户，不要替他开页面；不要用 `place*Order`。

## 7. 坐标系与单位

| 域 | 约定 |
| --- | --- |
| 原理图 | 单位 10 mil；原点左下角，Y 向上；A4 = 1170 × 825 |
| PCB | 单位 mil；`layerId` `1` = 顶层，`11` = 板框层 |
| 角度 | API 逆时针为正；原理图文件里 `COMPONENT.rotation = (360 - API 角度) % 360`，PCB 的 `COMPONENT.angle` 直接用 API 角度 |

## 8. MCP 模式

```bash
lceda-pro --mcp stdio                       # 本地客户端
lceda-pro --mcp http --port 3030 --token <t> --host 127.0.0.1 --cors <origin>
```

本环境已接入 `lceda` MCP：`mcp__lceda__lceda-pro_help` → `lceda-pro_discover` → `lceda-pro_call`，
命令树与 CLI 相同（`activate` / `open` / `stop` / `doctor` / `session` / `mode` / `invoke` / `functions` / `doc` / `format`）。
`call` 传 `path` + `input` 对象；返回仍是同样的 JSON 信封，语义一点没变——该验的 `ok` / `value` / 磁盘产物一样要验。

## 9. Shell 注意事项

- 优先用 bash（Git Bash 下可执行文件可直接跑、stdout 正常捕获）。
- **PowerShell 抓不到这个程序的 stdout**：`$x = & lceda-pro --help` 和 `> out.txt` 都是空的。用 `| Out-String` 或 `Start-Process -Wait -RedirectStandardOutput`。
- 含空格的路径加引号。
- 脚本里路径写正斜杠。
