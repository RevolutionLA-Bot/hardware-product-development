# 本地工具链与命令（可选执行层）

本 skill 的方法论不依赖任何特定工具。若工作区存在 `_aihw/bin/hw.py`，优先用它把检查真正跑起来；没有就回退到 `scripts/` 里的脚本和手工 `kicad-cli`。**工具缺失只能降低自动化程度，不能降低验证标准。**

## 0. 先探测，再决定用什么

在工作区根目录（下面记作 `<ws>`）执行：

```bash
python _aihw/bin/hw.py doctor
```

- 退出码 0：本地执行层可用，按本文命令走。
- 命令不存在或大面积 FAIL：不要假装跑过门禁；改用 `scripts/audit_skeleton.py`、`scripts/stl_section_audit.py`、`scripts/release_gate.py`，并把“未自动验证”的项列入交付风险。

路径约定：

- `<ws>`：包含 `_aihw/` 的工作区根目录。
- `<proj>`：具体项目目录，通常是 `<ws>/Projects/<name>`。
- 不要写死用户名或盘符；工具路径由 `hw doctor` 和环境脚本发现。

## 1. 新建项目：脚手架 + 单一事实源

```bash
python _aihw/bin/hw.py new <name> --path Projects/<name> --git
```

生成后先填三处，再开始画图：

1. `project.json`
   - `requirements`：P0/P1 需求与非目标；
   - `interfaces`：电源、连接器、信号、机械、固件接口；
   - `design.schematic` / `design.pcb`：明确当前版本的源文件；
   - `release.*`：交付用 Gerber zip、BOM、CPL、外壳 STL、固件、禁用 token。
2. `docs/ICD.md`：板框、安装孔、连接器位置/朝向、按键开口、螺丝、线序。
3. `docs/requirements.md`、`docs/risks.md`、`docs/decisions.md`：可测需求、风险与缓解、已拍板决策。

**反模式**：先画板再补文档；门禁会自动选中 `_backup`/`old` 历史文件时才发现版本错了。

## 2. 每轮改动后的门禁

```bash
python _aihw/bin/hw.py gates <proj>
```

它每次**现场调用** KiCad CLI，不读历史 JSON。检查项：

| 检查 | 通过条件 |
|---|---|
| ERC | 0 error |
| DRC | 0 error / 0 unconnected / 0 footprint error |
| Gerber/钻孔一致性 | 交付 zip 内每一层都能在现场重导中找到同名层且内容一致 |
| 钻孔数 | 交付包与现场导出一致 |
| BOM/CPL 位号 | 两边位号集合一致，无单边位号 |
| STL | 非流形边 0、单连通壳体 |
| 上下壳干涉 | 采样命中 0 |
| 固件 | bin 存在且记录 SHA256 |
| 固件配置 | `sdkconfig.defaults` 与 `build/config/sdkconfig.h` 的 SPIRAM/Flash 键一致 |
| 发布清单 | SHA256、禁用 token、BOM/CPL 位号全部通过 |

结果状态：

- `PASS`：该项通过。
- `FAIL`：必须修复；退出码为 1。
- `SKIP`：输入不存在（例如还没有 PCB）。**必须在交付说明里解释原因，不能当成 PASS。**
- `WARN`：非阻断，但要判断是否是可接受风险。

报告位置：`<proj>/audit/reports/gates-<时间>.md` 与 `gates-latest.json`。交付时把报告一起带上。

**不要只看全绿**：抽查关键数字（ERC error 数、DRC unconnected 数、钻孔数、BOM/CPL 数量、STL 连通数），确认检查的确实是当前版本。

## 3. 出制造包前：发布清单

```bash
python _aihw/bin/hw.py manifest <proj>
python _aihw/bin/hw.py gates <proj>
```

`manifest` 生成 `<proj>/audit/manifests/release-manifest.json`：文件 SHA256、版本、位号。先 manifest 再 gates，确保清单针对的是最终交付文件。

交付包改动后必须重新生成；不能沿用旧清单。

## 4. 深度电气/PCB/EMC 分析（kicad-happy，若已安装）

```bash
# 原理图：网络、电源树、稳压器、DFT、BOM 一致性
python _aihw/vendor/kicad-happy/skills/kicad/scripts/analyze_schematic.py <proj>/<name>.kicad_sch

# PCB：DFM、阻抗、回流、丝印、焊盘
python _aihw/vendor/kicad-happy/skills/kicad/scripts/analyze_pcb.py <proj>/<name>.kicad_pcb --full

# EMC 预合规风险
python _aihw/vendor/kicad-happy/skills/emc/scripts/analyze_emc.py <proj>/<name>.kicad_pcb
```

使用规则：

- 分析结果是**线索**，不是判决。逐条分到“真缺陷 / 需人工确认 / 可接受风险”。
- 不要把所有 WARNING 当 FAIL，也不要把“工具没报”当没问题。
- 结论要回到原始文件（网表、封装、datasheet）核对。

## 5. 固件构建与配置一致性

Windows 必须用 PowerShell 加载环境（ESP-IDF 不支持 Git Bash 构建）：

```powershell
. <ws>\_aihw\setup\env.ps1
cd <proj>\firmware
idf.py build
```

`env.ps1` 会做三件事：

1. 把 KiCad CLI 和 FreeCADCmd 加进 PATH；
2. 找到 `~/esp/*/esp-idf`；
3. 指向已安装的 ESP-IDF Python 虚拟环境，避免全局 Python 版本错配。

门禁只比对 SPIRAM/Flash 这几类关键配置；引脚映射、深睡 hold、唤醒源仍需按 `references/electrical-firmware.md` 人工核对。

从干净树重建一次，把工具链版本和 bin 哈希写进发布清单。

## 6. FreeCAD MCP（只在需要交互式外壳操作时）

前置条件（缺一不可）：

1. FreeCAD 已启动；
2. 工作台切到 **MCP Addon**；
3. 点 **Start RPC Server**（默认 `127.0.0.1:9875`）；
4. 客户端已加载 `<ws>/_aihw/mcp/freecad.mcp.json`。

先验证再操作：

```bash
uv run --directory <ws>/_toolchain/tools/freecad-mcp freecad-mcp --help
# FreeCAD 内启动 RPC 后，确认端口在监听
```

规则：

- **不要**擅自关闭或重启 FreeCAD；用户可能有未保存的工作。
- 修改模型前先保存/另存版本；改完重新导出 STL，再跑 `hw gates` 的 STL 与干涉检查。
- MCP 只负责交互式建模/查看；最终判据仍是导出的 STL 和门禁报告。

## 7. KiCad MCP（可选，不是必需）

`uvx kicad-mcp-pro` 等 KiCad MCP 适合交互式改图；本 skill 的 ERC/DRC/Gerber/BOM 检查用 CLI 即可完成。未安装时不要因此跳过门禁。

## 8. 常见假 FAIL / 假 PASS

| 现象 | 原因 | 处理 |
|---|---|---|
| ERC/DRC 结果异常差 | 选中了 `_backup`/`old` 文件 | 在 `project.json` 显式写 `design.schematic` / `design.pcb` |
| Gerber 文件名不同但内容对 | KiCad 8 用 `.gtl/.gbl`，KiCad 9+ 用 `.gbr` | 按层名（stem）对齐；忽略 `.gbrjob` 与创建时间 |
| 固件配置误报 | `CONFIG_X=y` vs `#define CONFIG_X 1` | 归一化 `y↔1` 后比较 |
| ESP-IDF 找不到 Python 环境 | 全局 Python 版本与安装时不一致 | 用 `setup/env.ps1`，它自动匹配 `idf5.3_py3.11_env` |
| 全部 SKIP 却是 0 FAIL | 没有输入文件 | 在交付说明中标注“未验证”，不能当完成 |
| 历史 STL 报非流形 | 扫描了整个 `enclosure/` | 在 `release.enclosure` 列出当前版本 STL |

## 9. 证据与交付

每次门禁后保留：

- `audit/reports/gates-<时间>.md`（人读）；
- `audit/reports/gates-latest.json`（机读）；
- `audit/manifests/release-manifest.json`（交付哈希）；
- 深度分析的原始输出（若使用 kicad-happy）。

补充命令（已实现，便于快速查看而不重跑门禁）：

```bash
python _aihw/bin/hw.py status <proj>    # 查看最近一次门禁结论与 FAIL 项，不重跑
python _aihw/bin/hw.py report <proj>    # 汇总最新门禁报告
```

`status` 只读最近一次结果；交付签字前仍须重跑 `hw gates`（现场证据，不读历史）。

交付结论严格分三栏：**设计闭环 / 可打样 / 成品可用**。门禁只能支撑前两栏；实物阶段按 `references/staged-workflow.md` 和阶段 5 清单单独做。

## 10. 安全与边界

- MCP 配置里不放 API key、令牌、密码；用环境变量或客户端凭据管理。
- FreeCAD RPC 只监听 localhost，不改公网。
- 不把“工具退出码 0”当“功能正确”；数字阶段清零不等于实物可用。