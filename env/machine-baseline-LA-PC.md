# 本机实测基线 — LA-PC（2026-12-23）

> 这是一份**证据快照**，不是标准。升级客户端或换环境后一切都会变，**动手前现读**（`--help` / `doc api` / `hw doctor`）。
> 旧机基线见同目录 `machine-baseline.md`，那份不要改。

## 系统与运行时

| 组件 | 实测值 | 验证命令 |
| --- | --- | --- |
| 系统 | Windows 10.0.19045 x64 | `systeminfo` |
| Shell | Git Bash（`C:\Program Files\Git\bin\bash.exe`） | `echo $SHELL` |
| Python | 3.12.9（`C:\Program Files\Python312`） | `python --version` |
| Node / npm | v24.21.0 / 12.0.2 | `node --version` |
| Git | 2.56.1.windows.1 | `git --version` |
| uv / uvx | 0.12.19（`%USERPROFILE%\.local\bin`） | `uv --version` |
| GitHub CLI | **未安装** | `gh --version` |

工作区根：`<ws>` = 本仓库根（`E:\HardWare`）。**不是**旧机的 `~/Desktop/HardWare`。

## 嘉立创EDA专业版（默认 EDA）

| 项 | 实测值 |
| --- | --- |
| 版本 | **4.1.128.eafc08c8**（buildId `v41.2.1-jlc-sa-win-x64.6`） |
| 可执行文件 | `C:\Program Files\lceda-pro\lceda-pro.exe`（已追加到用户 PATH） |
| 运行模式 | `HALF_OFFLINE` |
| 工程目录 | `C:\Users\59221\Documents\LAFILM\LCEDA\projects` |
| 写盘白名单 | `getProjectsPaths()` → 上述目录 + `Documents\LCEDA-Pro\example-projects` |
| 客户端 | 会自动升级；命令与 API 一律以本机 `--help` / `doc api` 为准 |

**本机两个坑**：
- 旧格式 `.eprj`（SQLite 单文件）用 `lceda-pro open --path` 打开后，**工程树为空**（`getCurrentProjectInfo()` 返回 null），取不到器件数/网表。只有 `.eprj3` 文件夹工程能正常驱动。
- `getNetlistFile()` 导出的是**当前活动原理图**，不是"最后一个被写入的原理图"。写入和导出的必须是同一张图，用 `dmt_Schematic.getCurrentSchematicInfo()` 确认。

## KiCad（路线 A / 独立复核）

| 项 | 实测值 |
| --- | --- |
| 发行版 | 华秋 KiCad **10.0.7**（便携版，目录 `KiCad-HuaQiu-10.0.7-2`） |
| 来源 | `https://down.eda.cn/data/kicad-release/kicad-huaqiu-10.0.7-2-x86_64.zip` |
| `kicad-cli` | 同目录 `bin\kicad-cli.exe`，**不在 PATH** |
| 自带 Python | `bin\python.exe` 3.11.5（操作 `pcbnew` 用它） |
| 体积 | 90,969 文件 / 3.2 GB |
| **注意** | 便携版**不带符号库与封装库**（`share/kicad` 里只有 demos/schemas） |

### 库表（2026-12-23 重建）

| 项 | 值 |
| --- | --- |
| 符号库 | **223** 个（`.kicad_symdir` 目录式，KiCad 10 新格式） |
| 封装库 | **155** 个（`.pretty`） |
| 来源 | 官方 GitLab `kicad/libraries/kicad-symbols` 与 `kicad-footprints`，**tag `10.0.7`**（与安装的 KiCad 版本严格一致） |
| 全局库表 | `%APPDATA%\kicad\10.0\sym-lib-table`、`fp-lib-table`（复制自库目录自带库表） |
| 解析验证 | 378 条 uri 全部可解析，0 失败 |

**不要用 master**：master 已进入 11.0 开发线，与 KiCad 10.0.7 不匹配。

### 3D 模型库

见文末「3D 模型库现状」。

## FreeCAD（外壳）

| 项 | 实测值 |
| --- | --- |
| 版本 | **1.1.4** Revision 20260928（便携版） |
| 目录 | `<ws>/_toolchain/tools/FreeCAD-1.1.4/FreeCAD_1.1.4-Windows-x86_64-py311` |
| 来源 | 官方 `FreeCAD_1.1.4-Windows-x86_64-py311.7z`，SHA256 `4828741f…b36f4d6d`（与官方一致） |
| 体积 | 35,582 文件 / 2.3 GB |
| freecad-mcp | `neka-nat/freecad-mcp` v0.1.34，克隆在 `<ws>/_toolchain/tools/freecad-mcp` |
| MCP Addon | 已装到 `%APPDATA%\FreeCAD\v1-1\Mod\FreeCADMCP` |
| RPC | **需在 FreeCAD 里手动点 Start RPC Server**（`127.0.0.1:9875`）；Agent 不擅自启动 FreeCAD |

## `_aihw` 门禁与脚手架

| 项 | 实测值 |
| --- | --- |
| 位置 | `<ws>/_aihw`（从仓库 `aihw/` 重建） |
| venv | `_aihw/.venv`，6 个依赖齐全（requests / pyyaml / pypdf / numpy / shapely / trimesh） |
| doctor | **22 项全 PASS**（2026-12-23 修完 5 个脚本 bug 后） |

**正确的 doctor 跑法**（不带任何手工 export）：

```bash
source _aihw/setup/env.sh
_aihw/.venv/Scripts/python.exe -X utf8 _aihw/bin/hw.py doctor
```

必须用 **venv 的 python**（系统 python 缺 pypdf/requests 会 FAIL）。

## 固件

| 项 | 实测值 |
| --- | --- |
| ESP-IDF | **v5.3.1**，位于 `C:\Users\59221\esp\v5.3.1\esp-idf` |
| python_env | `~/.espressif/python_env/idf5.3_py3.11_env` |
| **坑** | 本机默认 `python` 是 3.12，ESP-IDF 会去找不存在的 `idf5.3_py3.12_env`。用 `_aihw/setup/env.ps1`（它显式设 `IDF_PYTHON_ENV_PATH`）或手动指定 Python 3.11 |
| 构建 | Git Bash 下拒绝构建 → 用 PowerShell 加载 `_aihw/setup/env.ps1` |

## 新增的用户环境变量

| 变量 | 值 |
| --- | --- |
| `KICAD10_SYMBOL_DIR` | `<ws>\_toolchain\libs\kicad-symbols-10.0.7` |
| `KICAD10_FOOTPRINT_DIR` | `<ws>\_toolchain\libs\kicad-footprints-10.0.7` |
| `KICAD10_3DMODEL_DIR` | 见文末 3D 现状 |

用户 PATH 追加了 `C:\Program Files\lceda-pro`（原 54 条未动）。

## MCP 状态

| 服务器 | 状态 | 说明 |
| --- | --- | --- |
| `lceda` | ✅ 可调通 | `lceda-pro.exe --mcp stdio`，实际调用 `help` 返回完整命令树 |
| `kicad` | ✅ 可调通 | `uvx kicad-mcp-pro serve --transport stdio --profile agent_full --mode write`（**新版 4.35.2 需要 `serve` 子命令**，模板里的 4.22.6 没有） |
| `freecad` | ✅ 可调通 | `uvx freecad-mcp`；**需先用 `env/freecad-autostart-rpc.py` 启动 FreeCAD**（见下），否则调用报错 |

### FreeCAD RPC 自启（2026-12-24）

本机实测 **computer-use 无法把 FreeCAD 窗口置为前台**（`activate_window` 报 "could not be made foreground"，鼠标 `SetCursorPos` 报 `0x80070005`，键盘同样失败；改普通权限重启后依旧）。所以不能靠点「MCP Addon → Start RPC Server」。

改用启动脚本自动拉起：

```bash
FreeCAD.exe <ws>/env/freecad-autostart-rpc.py
```

脚本把 `%APPDATA%\FreeCAD\v1-1\Mod\FreeCADMCP` 加进 `sys.path`，用 `QtCore.QTimer.singleShot(4000, ...)` 在界面就绪后调 `rpc_server.start_rpc_server()`（默认 `127.0.0.1:9875`）。
实测：`get_rpc_status` → `healthy / ready / version_check: ok`，`create_document` 成功。

## Skills

| 目录 | 内容 |
| --- | --- |
| `~/.qoder-cn/skills` | 仓库三个（hardware-product-development / hardware-copilot / lceda-pro）+ 官方 `easyeda-cli`（commit `0bbcd31e`，SHA256 `ad74112b…61dda81a`）+ kicad-happy 的 11 个（bom / datasheets / digikey / element14 / emc / jlcpcb / kicad / lcsc / mouser / pcbway / spice） |
| `~/.agents/skills` | 另装一份仓库三个（`hw.py` 的 `SKILL_DIRS` 兼容旧机时会查这里） |

kicad-happy 11 个 skill：上游 `github.com/aklofas/kicad-happy`（MIT，Copyright (c) 2025 Andrew Klofas），快照 commit `6b9767e`（v3.0.2），来自仓库 `skills/kicad-happy/`。上游在本机不可达（GitHub 直连与 7890 代理均超时），`install-guidance.md` 拿不到。

## 跳过项

- `ltspice` / `xyce` 未安装（ngspice 已装，见「3D 与仿真」一节）
- 官方扩展 `.eext`（KiPI 电源完整性 / 下单前 DFM / AI 生成外壳）需在嘉立创EDA 里**手动导入**
- GitHub CLI 未安装

## 3D 与仿真（2026-12-24 新增）

### Blender 4.2.3 LTS

| 项 | 实测值 |
| --- | --- |
| 目录 | `<ws>/_toolchain/tools/blender-4.2.3-windows-x64`（937 MB） |
| 来源 | 清华镜像 `mirrors.tuna.tsinghua.edu.cn/blender/release/Blender4.2/`（官方 `download.blender.org` 被 Cloudflare 拦，403） |
| 驱动方式 | 无界面脚本 `blender.exe -b --python <script.py>` |
| 实测 | 建 10×10×10 盒子并导出 STL → 684 字节，成功 |

**FreeCAD vs Blender 实测对比**（同一个 10×10×10 盒子）：

| 能力 | FreeCAD 1.1.4 | Blender 4.2.3 |
| --- | --- | --- |
| AI 驱动 | MCP 实时调用 | 命令行脚本 |
| 建模 | 参数化（`Part::Box`） | 网格 |
| 导出 STEP | ✅ 6,854 字节 | ❌ 不支持 |
| 导出 STL | ✅ 684 字节 | ✅ 684 字节 |
| 渲染 | 弱 | 强 |

**做外壳用 FreeCAD**（唯一能出 STEP 的，STEP 是工业标准）；Blender 用于渲染展示图。

### ngspice 47

| 项 | 实测值 |
| --- | --- |
| 安装 | `choco install ngspice` → `C:\ProgramData\chocolatey\lib\ngspice\tools\Spice64\bin\` |
| **必须用** | `ngspice_con.exe`（控制台版）。`ngspice.exe` 是 GUI 版，batch 模式无输出且会挂起 |
| 环境变量 | `NGSPICE_PATH` = 上面 `ngspice_con.exe` 的全路径（spice skill 的 `find()` 第一个就查它） |
| PATH 兜底 | `C:\Users\59221\bin\ngspice.cmd`（包装到控制台版，已前置到用户 PATH） |

实测（RC 低通，R=1k / C=100n）：

```
fc = 1.591549e+03        理论 1592 Hz
gain_fc = -3.01136e+00   理论 -3 dB
```

spice skill 链路验证：`NgspiceBackend().find()` → `ngspice_con.exe`，`run()` 返回 `ok=True` 且带真实测量值。

> **注意**：嘉立创 CLI 不支持直接 SPICE 仿真。要仿真必须先从 EDA 导出网表，再喂给 ngspice。

## `_toolchain` 占用（2026-12-23）

| 目录 | 大小 |
| --- | --- |
| `tools/KiCad-HuaQiu-10.0.7-2` | 3.2 GB |
| `tools/FreeCAD-1.1.4` | 2.3 GB |
| `tools/freecad-mcp` | 16 MB |
| `libs/` | 3.7 GB |
| **合计** | **9.1 GB** |

## 3D 模型库现状（2026-12-23 最终结论）

**覆盖率 50% 是 KiCad 10.0.7 官方 3D 库的真实规模，不是部署缺失。**

| 来源 | 目录数 | `.step` | `.wrl` | 实测命中 |
| --- | --- | --- | --- | --- |
| GitLab `kicad-packages3D` tag `10.0.7` | 105 | 7,252 | 0 | 7,526 / 14,863 (50%) |
| 官方安装程序 `kicad-10.0.7-x86_64.exe` | 105 | 7,252 | 0 | 7,526 / 14,863 (50%) |

两者**内容完全相同**。封装库（tag 10.0.7）引用 14,863 个模型，官方 3D 库只提供 7,252 个，缺的是整个系列（如库里只有 `Molex_KK-254`，没有 `Molex_CLIK-Mate`）。

排查过程（都排除了）：
- 不是下载不完整：GitLab API 逐项交叉验证目录数与文件数，与官方完全一致
- 不是 LFS：`git lfs ls-files` 为空，`.gitattributes` 无 `filter=lfs`，库里无小于 1 KB 的指针文件
- 不是版本错配：master 与 10.0.7 两个组合都是 50%；官方安装包与 GitLab 仓库内容一致
- 官方下载站**没有**独立 3D 包（只有主安装程序），GitLab releases 只有 5.1.x 老版本且无附件

**影响范围**：只影响 STEP 导出与 3D 渲染；原理图 / PCB / DRC / Gerber / 网表 / BOM 均不受影响。

`KICAD10_3DMODEL_DIR` 指向 `<ws>\_toolchain\libs\kicad-packages3D-10.0.7`（与官方安装包内容一致，无需切换）。

### 附带安装的官方 KiCad（可选，冗余）

为验证官方 3D 包，安装了官方 `kicad-10.0.7-x86_64.exe` 到 `<ws>/_toolchain/tools/KiCad-official-10.0.7`（约 1.1 GB，NSIS 静默安装：`/S /currentuser /D=<路径>`）。
它自带 symbols/footprints（与 `libs/` 重复）和 3dmodels（与 `libs/kicad-packages3D-10.0.7` 重复）。
**门禁与 CLI 仍用华秋便携版**，这份可删。
