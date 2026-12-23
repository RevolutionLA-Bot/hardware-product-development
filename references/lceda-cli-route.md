# 路线 B：用嘉立创EDA专业版 CLI 做板（lceda-pro / easyeda-cli）

本 skill 的阶段门、单一事实源、证伪纪律对两条工具链都成立；这条参考只解决"**换成嘉立创EDA 时，每道门具体怎么做**"。

## 0. 什么时候走这条路线

- 想把"画板 → 出制造文件 → 嘉立创下单"连成一条线，工程用 `.eprj3` 文件夹格式。
- **一块板只选一条路线**：要么 KiCad（`.kicad_sch` / `.kicad_pcb` + 本地 `_aihw` / kicad-happy / FreeCAD），要么嘉立创EDA（`.eprj3`）。混用会破坏单一事实源，也没法用同一套门禁。
- 选 KiCad 时用本 skill 的 `references/local-toolchain.md`；选嘉立创EDA 时用本文。

## 1. 两个 CLI skill 的分工（互补，不是二选一）

| 问题类型 | 问谁 |
| --- | --- |
| 客户端装在哪、哪个发行版、命令怎么用、API 签名、等待屏障、排错、怎么汇报 | **官方 `easyeda-cli`**（机制层，跨平台，随客户端更新）+ 本机 `--help` / `doc api` |
| 什么时候停、怎么验收、怎么和别的 skill 交接、这台机器的已知事实与坑 | **自研 `lceda-pro`**（流程层） |
| 两者说法冲突时 | **以本机为准**。实测：官方 CLI 仓库 README 写 `session open`，本机 4.1.126 / 4.1.128 都没有这个子命令 |

官方那份刻意不写死命令与 API 范例（CLI 还在演进），所以它不会告诉你"哪个阶段该停"；我们那份写了本机核对过的签名和可运行片段，所以**必须带版本与核对日期**，客户端一升级就可能过期。两者叠起来才完整：官方管"怎么查准"，我们管"什么时候别往下走"。

触发词高度重叠，**开工时点名**："用 lceda-pro 流程"或"用官方 easyeda-cli"。

## 2. 阶段门映射

| 阶段 | 本 skill 的退出条件 | 嘉立创EDA 路线怎么做 | 停点 |
| --- | --- | --- | --- |
| 0 契约与供应链冻结 | ICD 有据；关键件无缺货；替代件焊盘核对 | ICD 冻成表（板框/安装孔/连接器位置与朝向/按键开口/螺丝/线序）；用 `lcsc` 锁立创编号 + 库存 + 数据手册，`datasheets` 提参数 | ⏸ 用户确认 ICD 与选型表 |
| 1 原理图 | ERC 0 error；网表逐节点 | `sch_SourcePrimitiveComponent.add` 放器件 → `sch_SourcePin.getGeometry` 读引脚 → `sch_SourcePrimitiveWire.add` 拉线（**端点必须与引脚连接点完全一致，只有引脚是线段端点才算连接**）→ 放网络符号 → `waitForPersistReady` / `waitForAllDocsConsistent` → `sch_Drc.check` → `sch_ManufactureData.getNetlistFile` | ⛔ **网表必须人工核对**（AI 画的原理图会连错，每次结果也可能不同） |
| 2 PCB / 布线 | DRC 0 error / 0 未连接；网表↔PCB 一致；关键几何实测 | 画板框（`layerId 11`）→ `pcb_Document.importChanges(undefined, true)` → **自己算坐标布局**（官方明说内置自动布局效果差）→ `startAutoRouting({ optimization: 2 })` 轮询到 `completed` → `pcb_Drc.check` / `checkDetailed` | ⏸ |
| 3 制造包 | 现场重导逐字节一致；位号/坐标一致；料号在库 | `pcb_ManufactureData.getGerberFile` / `getBomFile` / `getPickAndPlaceFile` / `get3DFile`；`saveFileToFileSystem` **不覆盖**，先删或换目录并逐个检查返回布尔；清单哈希与禁用旧版本号检查沿用 `scripts/release_gate.py` 的思路 | ⏸ |
| 4 3D 外壳 | 真实包络零干涉；行程分段断言 + 反证 | 官方扩展 `eext-pcb-enclosure-generator`（解析 STEP，AI 生成外壳）；或导出 STEP 后走本 skill 的外壳门（`scripts/stl_section_audit.py`） | ⏸ |
| 5 实物验证 | 数字阶段无法完成，单列为未消解风险 | 首件上电顺序沿用 `references/electrical-firmware.md`；不承诺一次成功 | — |

固件与硬件同步：引脚映射 ↔ 网表逐项一致，网表来自 `getNetlistFile`（路线 A 的 `.kicad_sch` 换成 `.eprj3` 的 `sch/*.esch2`）。

### DRC 的坑（本机 4.1.128 核实）

- `sch_Drc.check(strict, userInterface, includeVerboseError)` 三参必填；`includeVerboseError=true` 返回违规数组（`type`: `fatalError` / `error` / `warn`），`false` 返回布尔门禁。
- **`strict=true` 时 warning 也算不通过**。典型场景：刻意保留的悬空引脚（`CHECKFLOATPIN`），零 error 也会返回 `false`。
- 所以"DRC 清零"的判据是**详细模式按 `type` 过滤后 0 个 error**，warning 单独列出说明；别拿布尔值当证明。
- PCB 侧要明细用 `pcb_Drc.checkDetailed()`（执行并返回展平明细）或 `getDrcResult()`（读最近一次结果）；`sch_Drc.check` / `pcb_Drc.check` / `checkDetailed` / `getDrcResult` 都是 beta。
- DRC 依赖画布：Source 写完必须先 `waitForAllDocsConsistent` 再读 DRC / 网表。

### 等待屏障别混用

| 下一步依赖什么 | 用哪个 |
| --- | --- |
| 磁盘上的 `.eprj3` 是最新（关工程 / 交付 / 别的进程要读） | `sch_SourceDocument.waitForPersistReady({ projectId, timeoutMs? })` |
| 画布重建完（DRC / 网表 / 区域查询 / 飞线 / 截图） | `sch_Document.waitForAllDocsConsistent({ timeoutMs })` |
| 工程树就绪 | `dmt_Project.waitForReady()` |
| 某个标签页打开完成 | `dmt_EditorControl.waitForDocumentReady(tabId)` |

批量写完再等一次；每写一条就加屏障会给后端加压。两条链独立，只等下一步真正依赖的那条。

### 实战补充（2026-12 在 4.1.126 / 4.1.128 上实测，仅供起点，每次以本机为准）

**API 坑（每个都踩过）：**
- `pcb_PrimitiveLine.create(net, layerInt, x1, y1, x2, y2, w, false)` 的 `layer` 必须是**整数**（传字符串会报 `Cannot read properties of undefined (reading 'primitiveId')`）；过孔按本机 `doc api` 的 `pcb_PrimitiveVia.create` 签名（本机实测 `(net, x, y, 12, 24)`）。
- `SYS_FileSystem.saveFileToFileSystem` **不覆盖同名文件**：先 `existsPathInFileSystem` + `deleteFileInFileSystem`，并逐个检查返回布尔。
- **连通端点必须与原始坐标双精度完全相等**（例：`3345.0014965985893, 738.55809659859`，手抄成 `3345, 738.558` 就不连通）。重建的线用导出 JSON 里的原始 double，不要四舍五入。
- LCEDA 会自动**拆分/合并同网走线**：整片重画后，原计划里"没变"的线可能已被改动/丢失——按几何比对把未匹配的 kept 线/过孔补回去（缺一条就多一条飞线/未连通）。
- 批量改线后：`pcb_PrimitivePour.rebuildAllCopperRegions()` → `pcb_Document.startCalculatingRatline()` → 等 5–6 s → `getRatlines({limit:500})` 与 `pcb_Drc.check(true, false, true)`。**ratline / DRC 的连接结果要等刷新后才准**；`getCalculatingRatlineStatus` 返回的是功能开关（active/inactive），不是进度。
- 铺铜连通性不能只看 DRC：解析 `getCopperRegion().pourFills[].path.complexPolygon`（单位 10 mil，含 ARC 记号），用点-多边形 + union-find 把 fill 岛 / pad / track / via 并起来，悬空 fill 岛加缝合过孔到主铜（本案例 C14.2 的 GND 岛被 CAM 走线围死，最后靠改布 CAM_RESET 竖线才闭合）。
- `pcb_Drc.check(true, false, true)` 返回按 `type` 分组的违规树（含 `errorType` 如 `Connection` / `Clearance`）；用它按类型计数，别拿布尔当证明。

**实测 DRC 阈值（4.1.126，用"逐步逼近最小间距"的办法实测出的可通过边界）：**

| 项 | 可通过下限 | 备注 |
|---|---|---|
| 走线-走线（边缘距） | **≥ 4 mil**（4.00 PASS） | 与嘉立创 2 层 1oz 0.10 mm 线距一致 |
| 走线-过孔 / 走线-焊盘（边缘距） | **≥ 6 mil** | |
| 走线 / 过孔到孔边 | **≥ 6.9 mil** | |
| 同网过孔-过孔（孔边距） | **≥ 11.8 mil** | 不同网更宽 |

- DRC 返回的 `minDistance` 单位是 **0.254 mm**（`0.40157` = 4 mil），换算时别当 mm/mil。
- 这些是自己 DRC 的边界，**不等于工艺下限**：嘉立创 2 层下限（钻孔 ≥0.3 mm、焊盘 ≥0.4 mm、线宽/线距 ≥0.09/0.10 mm）要写进设计规则 / 自检脚本，不要只依赖 EDA 默认 DRC。

**布线兜底：什么时候可以自研网格 A*（对"自动布线用成熟工具"的例外）**
- 顺序仍是：先试 `startAutoRouting` / Freerouting；只有当剩余少数网在既有结构（窄走廊、FPC/焊盘密集区）上**反复不收敛**、且没有更好的外部通道时才考虑自研。
- 可行配方（实测把 17 个 CAM 网全部布通）：5 mil 网格、逐网栅格化障碍（线宽/2 + 间距余量）、2 层 + 过孔代价、协商拥塞（PathFinder-lite，迭代抬高冲突网的历史代价）、最后用**连续几何独立 checker**（TT/TV/VV/PAD/HOLE 阈值取上表）验 0 违规。
- 三个关键教训：① 冲突评估里过孔要按**真实外形半径**（栅格化成一个像素会导致偏小、评估偏乐观）；② 冲突指标阈值必须与 DRC 边界一致（4.6–5 mil 的"小违规"会被 EDA DRC 抓出来）；③ 自研 checker 只做预筛，落盘后**必须由 EDA 现场跑 `pcb_Drc.check`**，以 EDA 为准。
- 修复停止规则同样适用：同一处连续两次补丁引入新违规 → 回到冲突最少的放宽版本，只对交叉的少数网做子集重谈（本案例 r7e 剩 1 对交叉 → r7g 两网重谈第 1 轮即 0 冲突）。
- 槽孔/相切孔：板框层（GKO）里的圆弧槽孔会被 CAM 当铣槽（低于 1.0 mm 槽宽下限）或识别失败；要把 0.6 mm 级定位柱孔剥出 GKO、以 NPTH 钻孔文件出（`fix_outline_cutouts` 思路），两个孔也不可相切（孔距断言会抓到 0.000 mm）。

**STEP 导出**：`get3DFile(name, 'step', ['Component Model'], 'Parts', true)` —— 必须是 **Parts 模式**；`Outfit` 模式会把整板合成一个实体，包络/干涉数字失真（外壳检查曾因此误判）。

## 3. 开工第一句话（复制即用）

**做新板（嘉立创EDA 路线）：**

```
我要做一块 <板名>，需求：<功能/非目标/尺寸/续航/成本上限/验收标准>。
用嘉立创EDA专业版的 CLI 路线（lceda-pro），按 hardware-product-development 的阶段门走：
1. 先判复杂度（L1/L2/L3），把接口契约（板框/安装孔/连接器位置与朝向/按键开口/线序）冻成表给我确认；
2. 关键器件用 lcsc 锁立创编号 + 库存 + 数据手册，选型表给我确认后再画原理图；
3. 原理图完成后导出网表并停下，等我人工核对通过再进 PCB；
4. PCB 布局自己算坐标，自动布线用超快引擎，DRC 要详细模式下 0 个 error（warning 单独列出来）；
5. 导出 Gerber/BOM/坐标/STEP 到工程目录，逐个确认文件存在且非空；
6. 下单链接只返回给我，不要替我打开页面。
每一步的关键命令都要检查返回值的 ok 与磁盘产物，并把返回 JSON 落盘留证。
```

**评审 / 蓝军入口：**

```
以独立评审方身份审这个硬件项目（<路径>），不要修改任何文件。
按 hardware-product-development 的 review-checklists 覆盖矩阵逐维取证，评审只认原始产物不认总结；
每条 PASS 附原始数值，每条"已修复"附文件/行号/几何数值；最后按"设计闭环 / 可打样 / 成品可用"三栏给结论。
```

## 4. 验收与交付口径（叠加本 skill 的三栏）

- 三栏照旧：设计闭环（可签字）/ 可打样 / 成品可用（未验证）。
- 下单纪律：只返回 URL，由用户决定是否打开；不要用 `place*Order`（beta、交互、参数预留）。
- 结果差异是正常的：器件位置、走线、网表、BOM 每次都可能不同；以 **DRC 0 个 error + BOM 每颗料有立创编号且贴片库有货** 为准。
- BOM 行数可能多于器件数（只放在 PCB 上的件，例如二维码）。

## 5. 已知限制（别承诺）

- **仿真**：CLI 没有专门的仿真命令；API 里有 `SCH_SimulationEngine.pushData`、`sch_ManufactureData.getSimulationNetlistFile`、`LIB_SimulationModel`，官方另有 `easyeda-simulation-engine`（NGspice + SimulIDE）与多个仿真扩展。**能否靠 invoke 端到端跑通未实测**，需要时现场验证并如实说明。
- **电磁 / 热**：嘉立创EDA 不支持；官方有 `eext-kipi-power-integrity` 扩展（基于 KiPI：DC 压降、电流密度、过孔电流、温度、AC PDN 阻抗、耦合噪声）。
- **3D 光追预览**只能在客户端手动打开，CLI 出不了光追图。
- **版本门槛**：CLI ≥ 4.1.70；Source API ≥ 4.1.83；落盘等待 ≥ 4.1.106；画布一致性等待 ≥ 4.1.118。客户端会**自动升级**（本机一天内从 4.1.126 升到 4.1.128），所以每次开工都现读 `--help` / `doc api`。
- **写盘白名单**：`SYS_FileSystem` 受 `APP_PROJECT_DIR` 约束；CLI 打开的会话可绕过，但写文件被拒时先查 `getProjectsPaths()`，写到 `projects/<工程>/` 下最省事。
- 走 API 路线时**不要手改 `.eprj3` 磁盘文件**（编辑器双向同步，并发改写会撞车）；要直接生成文件就走格式路线，且先 `format validate`。

## 6. 与其他 skill 的交接

| 环节 | 交给谁 |
| --- | --- |
| 选型 / 库存 / 数据手册 | `lcsc`（样机采购再上 `digikey` / `mouser` / `element14`）、`datasheets` |
| BOM 核对与导出 | `bom` |
| 打样 / 贴片规则与下单 | `jlcpcb`（备选 `pcbway`） |
| 原理图独立审查 | 官方 `easyeda-schematic-review-skill`（只读，55 条规则 + 证据要求；**尚未安装**） |
| 下单前 DFM | 官方扩展 `eext-jlc-order-dfm-checker`（**尚未安装**） |

`kicad` / `spice` / `emc` 读的是 KiCad 文件，**对 `.eprj3` 工程不直接适用**，除非导出或转换（如 `kicad-to-easyeda-eprj3`）。

## 7. 官方资料

完整索引（文档站、官方 GitHub 仓库、三条官方 AI 路线、API 稳定性承诺、社区方案标注）见 `lceda-pro` skill 的 `references/official-resources.md`。
