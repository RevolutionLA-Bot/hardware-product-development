# _aihw — AI 硬件工程基础设施

> 把“用 AI 做硬件”从一次性对话，变成可复用的项目脚手架 + 门禁 + 知识库。
> 当前小相机（MiniCam）是流程验证；以后每个新项目都从这里开工。

## 快速开始

```bash
# 0) 加载工具链（可选；KiCad/ESP-IDF 不在 PATH 时用）
#    PowerShell（固件构建必须用这个）：
#    . .\_aihw\setup\env.ps1
source _aihw/setup/env.sh

# 1) 环境体检
python _aihw/bin/hw.py doctor

# 2) 新建项目
python _aihw/bin/hw.py new my-next-board --path Projects/my-next-board --git

# 3) 填需求/ICD，开始画图

# 4) 每次改完跑门禁
python _aihw/bin/hw.py gates Projects/my-next-board

# 5) 出制造包前生成发布清单
python _aihw/bin/hw.py manifest Projects/my-next-board
```

## 目录

```
_aihw/
├── bin/hw.py                 # 门禁 CLI（doctor/new/gates/manifest/status/report）
├── template/                 # 新项目脚手架
│   ├── project.json          # 需求、非目标、接口、决策、风险
│   ├── docs/ICD.md           # 接口契约
│   ├── design/ firmware/ enclosure/ fab/
│   └── audit/                # 门禁报告与发布清单
├── knowledge/
│   ├── AI_HARDWARE_PLAYBOOK.md   # 作业手册（先读这个）
│   ├── checklists/               # 阶段 0–5 清单
│   ├── dfm_jlc.md                # 嘉立创/3D 打印 DFM
│   ├── lessons_minicam.md        # 七轮返工真实教训
│   └── prompts.md                # 可复用提示词
├── mcp/                      # FreeCAD/KiCad MCP 配置模板与说明
├── setup/                    # venv/依赖/FreeCAD 插件/工具链环境脚本
└── vendor/                   # 第三方工具（kicad-happy 等）
```

## hw.py 命令

| 命令 | 作用 |
|---|---|
| `doctor` | 检查 KiCad/FreeCAD/ESP-IDF/uv/node/Python 模块/skill/MCP |
| `new <name>` | 从模板新建项目（`--git` 初始化仓库） |
| `gates <project>` | 现场跑 ERC/DRC/Gerber/钻孔/BOM/CPL/STL/固件配置/发布清单 |
| `manifest <project>` | 生成 `audit/manifests/release-manifest.json`（SHA256） |
| `status <project>` | 阶段、需求、上次门禁 FAIL |
| `report <project>` | 汇总最新门禁为 `audit/reports/summary.md` |

门禁规则：

- 每次现场调 `kicad-cli`，不读历史 JSON。
- ERC 必须 0 error；DRC 必须 0 error / 0 unconnected / 0 footprint error。
- Gerber 与交付 zip 归一化时间戳后比对；钻孔数比对。
- BOM/CPL 位号集合一致。
- STL 水密、单壳体、上下壳干涉采样 0。
- 任一 FAIL 退出码 1。

## 已部署的第三方能力

| 能力 | 位置 | 状态 |
|---|---|---|
| KiCad CLI 10.0.7 | `_toolchain/tools/KiCad-HuaQiu-10.0.7-2/bin/kicad-cli.exe` | 已用于 ERC/DRC/Gerber |
| FreeCAD 1.1.4 + FreeCADCmd | `_toolchain/tools/FreeCAD-1.1.4/.../bin` | 已接入 doctor |
| ESP-IDF 5.3.1 | `~/esp/v5.3.1/esp-idf` | `setup/env.ps1` 自动加载（Python 环境用 `idf5.3_py3.11_env`） |
| Python 依赖 | `_aihw/.venv` | requests/pyyaml/pypdf/numpy/shapely/trimesh |
| kicad-happy 11 个技能 | `~/.agents/skills/` 与 `~/.workbuddy/skills/` | kicad/emc/spice/bom/datasheets/立创/嘉立创/PCBWay/DigiKey/Mouser/element14 |
| FreeCAD MCP 插件 | `%APPDATA%\FreeCAD\v1-1\Mod\FreeCADMCP` | 已安装；RPC 需在 FreeCAD 里手动 Start |
| FreeCAD MCP 服务端 | `_toolchain/tools/freecad-mcp` | `uv run ... freecad-mcp --help` 实测通过 |
| MCP 配置模板 | `_aihw/mcp/*.mcp.json` | 需手动合并到客户端并重载 |
| KiCad MCP（可选） | `uvx kicad-mcp-pro` | 未安装（AGPL；CLI 流程不依赖它） |

kicad-happy 的深度分析可直接跑（MiniCam 已验证）：

```bash
python _aihw/vendor/kicad-happy/skills/kicad/scripts/analyze_schematic.py Projects/<proj>/<proj>.kicad_sch
python _aihw/vendor/kicad-happy/skills/kicad/scripts/analyze_pcb.py Projects/<proj>/<proj>.kicad_pcb --full
python _aihw/vendor/kicad-happy/skills/emc/scripts/analyze_emc.py Projects/<proj>/<proj>.kicad_pcb
```

## 实测状态（2026-11-21）

- MiniCam：`hw gates` 14/14 非失败，0 FAIL（ERC 0 error、DRC 0/0/0、Gerber V3 内容一致、66 孔、BOM/CPL 32/32、V9.2 五个 STL 水密且干涉 0、发布清单 135/135）。
- 空模板：`hw new` → `hw gates` → `hw manifest` 全流程通过（无设计文件时输出 SKIP/WARN，不崩溃）。
- `hw doctor`：KiCad/FreeCAD/ESP-IDF/uv/node/git/venv/技能/插件/模板全部 PASS。

## 已知边界

- 这套门禁只覆盖“数字阶段确定性缺陷”；实物到货、贴片、上电、试装必须按 `knowledge/checklists/` 走。
- FreeCAD RPC 与 MCP 客户端加载需人工启动/重载；不会自动重启正在运行的 FreeCAD。
- 技能有两份副本（`~/.agents/skills` 供 Qoder，`~/.workbuddy/skills` 供 WorkBuddy）；更新仓库后需重新执行 `install.ps1` 或手动同步。
- ESP-IDF 不支持 Git Bash 构建固件，请用 PowerShell 加载 `setup/env.ps1`。
- KiCad MCP 未默认安装；需要交互式操作时按 `mcp/README.md` 自行启用。

## 工作方式

1. **先读** `knowledge/AI_HARDWARE_PLAYBOOK.md`。
2. **每个项目**用 `hw new` 建，填 `project.json` + `docs/ICD.md`。
3. **每个阶段**：实现 → `hw gates` → 独立审核 → 单变量修复 → 回归。
4. **每次交付**：`hw manifest` + 发布清单 + 三栏口径（设计闭环/可打样/成品可用）。

## 维护

- 门禁脚本在 `bin/hw.py`；新增检查时加一条 `rec(...)`，并配一个坏样本反证。
- 模板改动对以后项目生效；已在进行的项目不自动覆盖。
- 第三方工具放 `vendor/`，安装脚本可重复执行。
- 不把令牌/密码写进任何文件；MCP 配置里也不放密钥。

## 边界

这套工具能提高“数字阶段确定性缺陷清零”的概率，但**不保证首板一次成功**。实物验证（到货、贴片、上电、试装）仍是独立阶段，必须按 checklist 做。