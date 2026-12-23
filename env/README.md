# 在新机器上重建 AI 硬件开发环境

这份指南写给 **AI Agent**（也给人看）：换一台电脑后，照着它把"用 AI 做硬件"的环境装齐，并**每一步都用命令验证**，不要凭"装过了"下结论。

原则：

- **先探测、再安装、装完就验**。所有路径用变量（`$HOME` / `%USERPROFILE%` / `<ws>`），不要写死用户名或盘符。
- **工具缺失只降低自动化程度，不降低验证标准**（见根目录 `SKILL.md`）。
- 大件（KiCad / FreeCAD 便携版、`_aihw`、`_toolchain`）**不在本仓库里**，含第三方二进制。2026-12-23 实测：KiCad 便携版 93,810 个文件 ≈ 3.19 GB、FreeCAD 便携版 35,637 个文件 ≈ 2.15 GB、`_aihw` 2,603 个文件 ≈ 66 MB（`_toolchain` 整体未测，还含 `libs` / `_downloads` / `_staging` 等，实际更大）。要么从旧机器整体拷贝（走网络或移动硬盘），要么按 `docs/toolchain/安装清单.md` 重新下载。
- 不要把任何 token、密码、API Key 写进工程、脚本或仓库。

**想一步到位**：把 [`env/DEPLOY-PROMPT.md`](DEPLOY-PROMPT.md) 里那段提示词整段贴给新机器的 Agent，它会按本文件执行并逐步验证。

## 0. 先跑体检，确认缺什么

```bash
bash env/verify-env.sh          # Git Bash / WSL / macOS / Linux
powershell -NoProfile -ExecutionPolicy Bypass -File env\verify-env.ps1   # 原生 Windows
```

两个脚本都是**只读**的：只打印版本与关键路径，不安装、不启动、不关闭任何程序。

## 1. 基础运行时

| 组件 | 要求 | 验证 |
| --- | --- | --- |
| Git（Git Bash / MSYS2） | 能跑 bash 脚本 | `git --version` |
| Python | ≥ 3.12（脚本用 `-X utf8` 避免中文控制台乱码） | `python --version` |
| Node.js | ≥ 20（官方 `easyeda-cli` skill 与 MCP 生态需要） | `node --version` |
| uv / uvx | FreeCAD MCP 服务端用 | `uv --version` |
| GitHub CLI（可选） | 拉官方仓库与 Release | `gh --version` |

## 2. 嘉立创EDA专业版桌面客户端（默认 EDA）

- 下载：<https://lceda.cn/page/download>（国内版，可执行文件 `lceda-pro`；国际版 <https://easyeda.com/page/download>，可执行文件 `easyeda-pro`）。
- **只有桌面专业版带 CLI**，网页/在线版没有会话与桥接能力。
- 版本门槛：CLI ≥ 4.1.70；Source API ≥ 4.1.83；落盘等待 ≥ 4.1.106；画布一致性等待 ≥ 4.1.118（建议直接装最新）。
- 客户端会**自动升级**，所以每次开工都现读 `--help` / `doc api`，不要凭记忆写命令。

验证：

```bash
lceda-pro --help        # 首行 = 产品名 + 版本
lceda-pro doctor        # connected:true 才能操作窗口；false 就先开编辑器或 lceda-pro open
lceda-pro mode query    # 期望 half_offline（半离线；offline 下系统库查询不走线上）
lceda-pro session list  # 看已有窗口；origin=user 的窗口不要关
```

找不到可执行文件时用官方只读探测器（装完 `easyeda-cli` skill 后可用）：

```bash
bash ~/.qoder-cn/skills/easyeda-cli/scripts/detect-easyeda-cli.sh --text
```

## 3. 便携工具链：KiCad + FreeCAD（路线 A / 复核用）

本机采用**免安装便携版**（当时账号无管理员权限）。来源与目录约定见 `docs/toolchain/安装清单.md`：

| 工具 | 来源 | 建议目录 |
| --- | --- | --- |
| 华秋 KiCad 10.0.7-2 | <https://kicad.eda.cn/download> | `<ws>/_toolchain/tools/KiCad-HuaQiu-10.0.7-2` |
| FreeCAD 1.1.4 | 官方 Windows 便携包 | `<ws>/_toolchain/tools/FreeCAD-1.1.4/...` |
| kicad-mcp-pro | 官方 MCP Pro Server | `<ws>/_toolchain/tools/kicad-mcp-pro-<ver>` |
| freecad-mcp | `uvx freecad-mcp` + FreeCAD 内 MCP Addon | `%APPDATA%\FreeCAD\v1-1\Mod\FreeCADMCP` |

要点：

- `kicad-cli` 只能**查和导出**（ERC/DRC/Gerber/钻孔/STEP/BOM/坐标），不能编辑。
- 操作 PCB 对象用 **KiCad 自带 Python**（含 `pcbnew`），不要用系统 Python。
- KiCad 全局库表指向 `<ws>/_toolchain/libs`（本机 81 个符号库 + 133 个封装库）；换机器后要重建库表。
- FreeCAD MCP 需要先在 FreeCAD 里启动 RPC Server（默认 `127.0.0.1:9875`），不要让 Agent 擅自重启 FreeCAD。
- `krt`（KiCadRoutingTools）**本机未安装**；旧开发机用它做自动布线，需要时按原仓库重新部署。

## 4. `_aihw` 门禁与脚手架

`_aihw` 把阶段门变成现场命令（`hw doctor / new / gates / manifest / status / report`），是路线 A 的执行层。**本仓库的 `aihw/` 目录就是它的文本部分**（`bin/hw.py`、`setup/`、`knowledge/`、`mcp/`、`template/`），可以直接从仓库重建；`vendor/kicad-happy`（第三方）与 `.venv`（依赖）不在仓库里，按 `aihw/setup/requirements*.txt` 装依赖，kicad-happy 的 11 个技能本机没有就另行获取。从旧机器整体拷贝仍然最省事。部署经过见 `docs/toolchain/_aihw-部署报告_2026-11-21.md`。

```bash
source _aihw/setup/env.sh          # Git Bash
# PowerShell（固件构建必须用它）：. .\_aihw\setup\env.ps1
python -X utf8 _aihw/bin/hw.py doctor
```

`_aihw/.venv` 里需要：requests、pyyaml、pypdf、numpy、shapely、trimesh。体检报告样本见 `docs/toolchain/_aihw-doctor-report-2026-12-18.md`。

## 5. 固件工具链

- ESP-IDF **v5.3.1**（本机在 `~/esp/v5.3.1/esp-idf`）。Git Bash 下 ESP-IDF 拒绝构建，**固件构建用 PowerShell** 加载 `_aihw/setup/env.ps1`。

## 6. Skills

见 [`skills/README.md`](../skills/README.md)：哪些随仓库分发、哪些按官方来源安装、哪些来源未标注只能从旧机器拷贝。

```bash
bash install.sh ~/.qoder-cn/skills      # 装 hardware-product-development + hardware-copilot + lceda-pro
```

## 7. 可选但常被问到

| 组件 | 为什么 | 现状 |
| --- | --- | --- |
| ngspice / LTspice / Xyce | `spice` skill 需要一个仿真器 | 本机**都没装**；不装就跑不了仿真 |
| Blender | 渲染 | 本机未装 |
| 官方扩展（KiPI 电源完整性、下单前 DFM、AI 生成外壳） | 补齐分析/下单/结构环节 | 需在嘉立创EDA 里**手动导入** `.eext` |
| MCP（lceda / kicad / freecad） | 让 Agent 直接调工具，而不只靠 CLI | 模板在 `aihw/mcp/*.mcp.json`，注册方法见第 10 节；MCP 会掉线，掉了不代表环境坏了 |

## 8. 已知坑（换机器时最容易踩）

- **MCP 会掉线**：本机 Qoder 曾接入 `lceda`（官方 `jlc-mcli`）与 `kicad` MCP，某次会话两者都断开了。**CLI 仍然可用**，不要因为 MCP 断了就以为环境坏了。
- **客户端自动升级**会让"记住的版本号"过期：命令与 API 签名一律以本机 `--help` / `doc api` 为准。
- **官方文档会滞后于本机**：官方 CLI 仓库 README 的快速开始写 `session open`，本机两个版本都没有这个子命令。
- **写盘白名单**：`SYS_FileSystem` 受 `config.json` 的 `APP_PROJECT_DIR` 约束；CLI 打开的会话可绕过，但写文件被拒时先查 `getProjectsPaths()`。
- **EDA 政策**（本机 2026-12-09 决定）：新项目默认嘉立创EDA，KiCad 用于旧项目与独立复核；**同一项目只保留一个 EDA 事实源**。详见 `docs/workspace/AGENTS.md`。

## 9. 装完怎么算"好了"

1. `env/verify-env.sh` / `.ps1` 无红项（缺的可选项单独说明）。
2. `lceda-pro doctor` → `connected:true`；`mode query` → `half_offline`。
3. `python -X utf8 _aihw/bin/hw.py doctor` 关键项 PASS。
4. Skills 能被 Agent 识别（列一次可用 skill）。
5. 拿一个**小任务**实跑一遍：让 Agent 用 `lceda-pro` 建一个空工程并导出网表，确认磁盘有产物——比"装上了"可靠得多。

## 10. MCP 注册（可选，但很多人要）

MCP 让 Agent 直接调工具，而不是只靠 CLI。**它不是必须的**：`hw.py` 的门禁与 `lceda-pro` CLI 都不依赖 MCP，先保证门禁和 CLI 能跑，再加 MCP。

模板在 `aihw/mcp/`，三个服务器：

| 服务器 | 启动方式 | 备注 |
| --- | --- | --- |
| `lceda` | `lceda-pro.exe --mcp stdio`（或 `easyeda-pro --mcp stdio`） | 官方 CLI 自带；也可以走 `lceda-pro --mcp http --port 3030 --token <t>`，对外暴露时**必须**绑 `--host` 并设 `--token` |
| `kicad` | `kicad-mcp-pro.exe --transport stdio --profile agent_full --mode write`，`env` 里 `KICAD_MCP_KICAD_CLI` 指向 `kicad-cli.exe` | 需要 KiCad 便携版在位 |
| `freecad` | `uv --directory <freecad-mcp 目录> run freecad-mcp` | 需先在 FreeCAD 里启动 RPC Server（默认 `127.0.0.1:9875`）；不要让 Agent 擅自重启 FreeCAD |

注册要点：

- 把对应 JSON 合并进 Agent 客户端的 MCP 配置，然后**重载客户端**；路径按新机器改（模板里是本机的绝对路径）。
- 逐个确认能连上；连不上就如实报告，不要假装可用。
- MCP 掉线很常见（本机 `lceda` 与 `kicad` 都掉过），**CLI 仍然可用**，不要因为 MCP 断了就以为环境坏了。
- 细节见 `aihw/mcp/README.md`。
