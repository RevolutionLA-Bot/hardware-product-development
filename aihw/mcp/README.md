# MCP 配置说明

MCP 让 agent 直接调用 KiCad/FreeCAD，而不是只靠 CLI。它不是必须的：
`hw.py` 的门禁不依赖 MCP，先保证门禁能跑，再加交互式工具。

## 1. FreeCAD MCP

已克隆：`_toolchain/tools/freecad-mcp`。

### 安装插件（只需一次）

```powershell
# 在仓库根目录
powershell -ExecutionPolicy Bypass -File _aihw/setup/install_freecad_addon.ps1
```

它会把 `addon/FreeCADMCP` 复制到：

```
%APPDATA%\FreeCAD\v1-1\Mod\FreeCADMCP
```

不会重启 FreeCAD。下次你方便时重启 FreeCAD：

1. 打开 FreeCAD；
2. 工作台选择 **MCP Addon**；
3. 点 **Start RPC Server**（默认 `127.0.0.1:9875`）。

### 配置 MCP 客户端

把 `mcp/freecad.mcp.json` 的内容合并到你的 MCP 配置（WorkBuddy/Qoder/Claude Code）。
如果客户端报 `EFTYPE/uv_spawn`，把 `command` 改成：

```json
["cmd", "/c", "freecad-mcp"]
```

或使用绝对路径的 `freecad-mcp.exe`。

### 验证

```bash
uv run --directory _toolchain/tools/freecad-mcp freecad-mcp --help
```

2026-11-21 实测：服务端启动参数正常，uv 已自动建好
`_toolchain/tools/freecad-mcp/.venv`。FreeCAD 运行时再检查端口：

```powershell
Test-NetConnection -ComputerName 127.0.0.1 -Port 9875
```

## 2. KiCad MCP（可选）

`mcp/kicad.mcp.json` 使用 `uvx kicad-mcp-pro`。先手动验证：

```bash
uvx kicad-mcp-pro --help
```

注意：

- 该项目是 AGPL-3.0；
- 不同 KiCad MCP 对 KiCad 版本/运行状态要求不同；
- 如果连不上，先用 `kicad-cli` + `hw gates` 的 CLI 流程，不影响出活。

备选：

- `mixelpixx/KiCAD-MCP-Server`（MIT，3.5k★）
- `lamaalrajih/kicad-mcp`（MIT）
- `Seeed-Studio/kicad-mcp-server`

## 3. 加载与回滚

- WorkBuddy/Qoder：把 JSON 合并到用户/项目 MCP 配置，重启或重新加载会话。
- Claude Code：放到项目 `.mcp.json` 或用户配置。
- 回滚：删除对应 `mcpServers` 条目；FreeCAD 插件删除
  `%APPDATA%\FreeCAD\v1-1\Mod\FreeCADMCP` 文件夹。

## 4. 安全

- MCP 配置里不要放 API key/令牌；用环境变量或客户端凭据管理。
- FreeCAD RPC 默认只监听 localhost，不要改成公网。
- 不要让 agent 在你未保存工作时重启 FreeCAD。