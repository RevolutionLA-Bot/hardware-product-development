# 本机实测基线（2026-12-23）

> 这是一份**证据快照**，不是标准。换机器、升级客户端后一切都会变，**动手前现读**（`--help` / `doc api` / `hw doctor`）。
> 路径是本机实际值，含用户名与盘符；新机器请用变量替换。

## 系统与运行时

| 组件 | 实测值 | 验证命令 |
| --- | --- | --- |
| 系统 | Windows 10.0.19045 x64 | `systeminfo` |
| Shell | Git Bash（`C:\Program Files\Git\bin\bash.exe`） | `echo $SHELL` |
| Git | 2.56.1.windows.2（`C:\Program Files\Git\ucrt64\bin\git.EXE`） | `git --version` |
| Python | 3.14.5（`C:\Python314\python`） | `python --version` |
| Node / npm | v24.15.0 / 随 Node（`C:\Program Files\nodejs`） | `node --version` |
| uv / uvx | `C:\Users\LA-GPT\.local\bin` | `uv --version` |
| GitHub CLI | 2.101.0 | `gh --version` |

## 嘉立创EDA专业版（默认 EDA）

| 项 | 实测值 |
| --- | --- |
| 版本 | **4.1.128.eafc08c8**（buildId `v41.2.1-jlc-sa-win-x64.6`） |
| 可执行文件 | `C:\Program Files\lceda-pro\lceda-pro.exe`（已在 PATH） |
| 运行模式 | `HALF_OFFLINE` |
| 数据目录 | `C:\Users\LA-GPT\Documents\LCEDA-Pro`（`config.json` 记录 `APP_PROJECT_DIR`） |
| `APP_PROJECT_DIR` | `C:\Users\LA-GPT\Desktop\LA\LCEDA\projects`、`C:\Users\LA-GPT\Documents\LCEDA-Pro\example-projects` |
| 自动升级 | 2026-12-17 实测 4.1.126 → 2026-12-18 实测 4.1.128；已核对的命令与 API 签名两版一致 |
| MCP | Qoder 曾接入 `lceda` MCP（官方 `jlc-mcli` 三件套 help/discover/call）；**2026-12-23 会话中已断开**，CLI 仍可用 |

验证：`lceda-pro --help` / `doctor` / `mode query` / `session list`。

## KiCad（路线 A / 独立复核）

| 项 | 实测值 |
| --- | --- |
| 发行版 | 华秋 KiCad **10.0.7-2**（便携版，来源 kicad.eda.cn/download） |
| 目录 | `C:\Users\LA-GPT\Desktop\HardWare\_toolchain\tools\KiCad-HuaQiu-10.0.7-2` |
| `kicad-cli` | 同目录 `bin\kicad-cli.exe`，10.0.7，**不在 PATH**（只能查/导出，不能编辑） |
| 自带 Python | `bin\python.exe` 3.11.5（numpy / scipy / shapely 已装；操作 `pcbnew` 用它） |
| 全局库表 | 指向 `_toolchain\libs`（81 个符号库 + 133 个封装库，2026-12-13 重建；备份在 `_archive/kicad-global-lib-tables-backup-2026-12-13/`） |
| KiCad MCP | `_toolchain\tools\kicad-mcp-pro-4.22.6`；Qoder 中为 `mcp__kicad__*`，**2026-12-23 已断开** |
| krt（KiCadRoutingTools） | **本机未安装**（旧开发机用于自动布线） |

## FreeCAD（外壳）

| 项 | 实测值 |
| --- | --- |
| 版本 | **1.1.4**（便携版） |
| 目录 | `_toolchain\tools\FreeCAD-1.1.4\FreeCAD_1.1.4-Windows-x86_64-py311` |
| 命令 | `freecad` / `freecadcmd` 已在 PATH；另有 `python-freecad` 包装（`~/.local/bin`） |
| freecad-mcp | v0.1.32，装在 `%APPDATA%\FreeCAD\v1-1\Mod\FreeCADMCP` 与便携版内置 `Mod` 两处；服务端 `uvx freecad-mcp` |
| RPC | 需在 FreeCAD 里手动启动，默认 `127.0.0.1:9875` |

## `_aihw` 门禁与脚手架

| 项 | 实测值 |
| --- | --- |
| 位置 | `C:\Users\LA-GPT\Desktop\HardWare\_aihw` |
| 入口 | `python -X utf8 _aihw\bin\hw.py {doctor,new,gates,manifest,status,report}` |
| 环境脚本 | `_aihw\setup\env.sh`（Git Bash）/ `env.ps1`（PowerShell，固件构建必须用它） |
| venv 依赖 | requests、pyyaml、pypdf、numpy、shapely、trimesh |
| MCP 模板 | `_aihw\mcp\freecad.mcp.json`、`kicad.mcp.json` |
| 内含 | `template/`、`knowledge/`（含各阶段检查表、嘉立创 DFM、返工教训、可复用提示词）、`vendor/kicad-happy`（11 个技能） |
| 证据 | `docs/toolchain/_aihw-部署报告_2026-11-21.md`、`docs/toolchain/_aihw-doctor-report-2026-12-18.md` |

## 固件

| 项 | 实测值 |
| --- | --- |
| ESP-IDF | **v5.3.1**，位于 `C:\Users\LA-GPT\esp\v5.3.1\esp-idf` |
| 构建 | Git Bash 下 ESP-IDF 拒绝构建 → 用 PowerShell 加载 `_aihw\setup\env.ps1` |

## Skills 目录（本机有多套，Qoder 为主）

| 目录 | 数量 | 说明 |
| --- | --- | --- |
| `~/.qoder-cn/skills` | 19 | **Qoder 主目录**：14 个硬件相关（`hardware-product-development`、`lceda-pro`、官方 `easyeda-cli`、`kicad`、`spice`、`emc`、`bom`、`lcsc`、`jlcpcb`、`pcbway`、`digikey`、`mouser`、`element14`、`datasheets`）+ 5 个其他 |
| `~/.agents/skills` | 25 | 含同一批硬件 skill 与 `hardware-product-development` |
| `~/.workbuddy/skills` | 13 | 含 `hardware-copilot` |
| `~/.claude/skills` | 8 | 非硬件 |

三套目录内容**会漂移**（本会话只改了 Qoder 那套）。把仓库当唯一事实源，用 `install.sh` / `install.ps1` 重新安装来收敛。

## 未安装 / 缺口

- 仿真器：`ngspice`、`ltspice`、`xyce` 都不在 PATH → `spice` skill 现在跑不了仿真。
- Blender 未安装。
- 官方扩展（KiPI 电源完整性、下单前 DFM、AI 生成外壳）未导入。
- 11 个选型/分析 skill 的 frontmatter **只有 `name`，没有来源与许可信息** → 不放进公开仓库，见 `skills/README.md`。

## 远程与身份

- 本仓库远程：`git@gitcode.com:LLLAAAAA/hardware-product-development.git`（SSH，`git ls-remote` 通过）。
- 仓库为**公开**仓库（未登录可取 raw README）。
- Git 身份与凭据由本机 Git 配置管理；**不要把任何 token / 密钥写进仓库**。

## 工具链体积（2026-12-23 实测）

| 目录 | 文件数 | 体积 |
| --- | --- | --- |
| `_toolchain/tools/KiCad-HuaQiu-10.0.7-2` | 93,810 | ≈ 3.19 GB（3,342,055,119 B） |
| `_toolchain/tools/FreeCAD-1.1.4` | 35,637 | ≈ 2.15 GB（2,308,900,105 B） |
| `_aihw` | 2,603 | ≈ 66 MB（68,708,863 B） |

`_toolchain` **整体未测**（还含 `libs`、`_downloads`、`_staging`、`freecad-mcp`、`kicad-mcp-pro`、`autoroute` 等），实际占用比上表更大。结论：这三块都不适合进仓库；换机器时整体拷贝或按 `docs/toolchain/安装清单.md` 重新下载。

## 证据来源

本会话实测（2026-12-17 ~ 12-23）、`docs/workspace/AGENTS.md`（2026-12-13 核实）、`docs/toolchain/安装清单.md`（2026-11-19）、`docs/toolchain/_aihw-部署报告_2026-11-21.md`、`docs/toolchain/_aihw-doctor-report-2026-12-18.md`。
