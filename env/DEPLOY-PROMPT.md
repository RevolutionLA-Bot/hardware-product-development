# 部署提示词（直接复制给新机器上的 Agent）

把下面整段贴给你的 Agent 即可。它假设新机器能访问 GitCode、能装软件；Agent 会按仓库里的 `env/README.md` 执行，并逐步验证。

---

```
请把这台机器部署成我的 AI 硬件开发环境。仓库是唯一事实源：
https://gitcode.com/LLLAAAAA/hardware-product-development
先 git clone 到本地（例如 ~/hardware-product-development），然后严格按仓库里的 env/README.md 从头到尾执行。

硬规则（违反就停下来问我）：

1. 先摸底再动手：先跑 env/verify-env.sh（Windows 原生用 env/verify-env.ps1），把现状和缺项列出来；不要凭"应该装过了"下结论。
2. 装一个验一个：每装完一个组件立刻用命令验证（版本号 / doctor / 一个最小可跑任务）。验证不过就停下报告失败输出，不要继续往下装，也不要绕过。
3. 路径用变量（$HOME / %USERPROFILE% / <ws>），不要写死用户名或盘符。
4. 大件先问我：KiCad 便携版 ≈3.19 GB、FreeCAD 便携版 ≈2.15 GB，本机没有时先问"从旧机器拷贝，还是按 docs/toolchain/安装清单.md 重新下载"，不要擅自下载几个 GB。
5. 嘉立创EDA 只装桌面专业版（https://lceda.cn/page/download），装完验证 lceda-pro --help / lceda-pro doctor / lceda-pro mode query。记住客户端会自动升级：命令与 API 一律以本机 --help 和 doc api 为准，不要照抄文档。
6. _aihw 从仓库的 aihw/ 目录重建（bin / setup / knowledge / mcp / template）。vendor/kicad-happy 与 .venv 不在仓库里：venv 依赖按 aihw/setup/requirements*.txt 装，kicad-happy 的 11 个技能若本机没有就列出来问我。装完跑 python -X utf8 aihw/bin/hw.py doctor。
7. Skills：先 bash install.sh ~/.qoder-cn/skills 装仓库自带的三个（hardware-product-development、hardware-copilot、lceda-pro）；再按 skills/README.md 装官方 easyeda-cli（固定 commit 0bbcd31e0903db6b4ca2db35129d8a68fea27bb0，zip 的 SHA256 必须是 ad74112b8479491fe6522e65e114ccdd761e1fc35ea2fd78141ca04d61dda81a）。
   那 11 个来源未标注的 skill（bom / lcsc / jlcpcb / pcbway / digikey / mouser / element14 / datasheets / kicad / spice / emc）不要从网上乱找，列出来问我怎么拿。
8. MCP：按 aihw/mcp/ 里的三个模板注册 lceda（lceda-pro.exe --mcp stdio）、kicad（kicad-mcp-pro，env 里指到 kicad-cli）、freecad（uvx freecad-mcp，需先在 FreeCAD 里启动 RPC Server）。MCP 不是必须的，门禁不依赖它；注册完逐个确认能连上，连不上就如实报告，不要假装可用。
9. 安全：不要把任何 token、密码、API Key 写进仓库、工程文件或脚本；不要动我已有的工程和数据；删除、覆盖、卸载、强制推送这类操作先问我。
10. 收尾给我一份验收报告：每个组件的实测版本 + 验证命令的真实输出、仍缺失的项、以及一个最小实跑结果（用 lceda-pro 建一个空工程并导出网表，确认磁盘上真有产物）。
11. 验收只开你自己新建的工程，不要 open 我已有的工程。客户端启动时会同步工程目录，open 已有工程会改动它的 mtime；一旦需要取证，先记录文件大小与 SHA256，打开后必须比对并如实说明是否一致。
12. 收尾必须关掉你自己开的会话：`lceda-pro session list` 找出 origin=cli 的全部会话，逐个 `lceda-pro session close --session <id> --destroy true`，再 `lceda-pro stop` 确认没有残留 lceda-pro 进程。origin=user 的窗口一律不动。
```

---

## 使用说明

- 想省事：把上面整段贴过去就行，Agent 会自己去读 `env/README.md`、`skills/README.md`、`aihw/mcp/README.md`。
- 装到一半卡住：让它"把当前进度、失败输出和下一步建议写出来"，再决定是继续还是换方案。
- 装完以后：让它按 `SKILL.md` 里的"开工第一句话"开工，或按 `references/lceda-cli-route.md` 走嘉立创EDA CLI 路线。
- 换机器后第一件事仍然是跑 `env/verify-env.sh`——环境会漂移，基线只作参考。
