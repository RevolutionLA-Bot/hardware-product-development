# kicad-happy 的 11 个 skill（快照）

这个目录是 **kicad-happy** 的 `skills/` 快照，用来在连不上 GitHub 的机器上部署。

| 项 | 值 |
| --- | --- |
| 上游 | <https://github.com/aklofas/kicad-happy> |
| 许可 | MIT，Copyright (c) 2025 Andrew Klofas（见同目录 `LICENSE`） |
| 快照来源 | 本机 `_aihw/vendor/kicad-happy` 的 clone，commit `6b9767e`（CHANGELOG v3.0.2） |
| 与上游差异 | **无**——逐文件比对一致（忽略 `__pycache__` / `*.pyc`），没有本地修改 |
| 包含 | `bom` `datasheets` `digikey` `element14` `emc` `jlcpcb` `kicad` `lcsc` `mouser` `pcbway` `spice` |

## 怎么装

上游可达时**优先直接 clone 上游**（能拿到更新）；连不上再用这份快照。两种方式都是把 11 个目录拷进 Agent 的 skills 目录（Qoder 是 `~/.qoder-cn/skills`），然后重启 Agent 运行时。

```bash
# 方式一：上游（推荐）
git clone https://github.com/aklofas/kicad-happy.git
git -C kicad-happy checkout 6b9767e          # 与本目录快照一致
# 动手前先读 kicad-happy/install-guidance.md —— 它明确写给 AI agent，含各平台坑

# 方式二：本目录快照
cp -R skills/kicad-happy/{bom,datasheets,digikey,element14,emc,jlcpcb,kicad,lcsc,mouser,pcbway,spice} ~/.qoder-cn/skills/
```

## 依赖

- Python 3.10+（上游 CI 测 3.10 / 3.12）。
- **无必需依赖**：分析脚本只用标准库。
- 可选：`requests`（HTTP）、`playwright`（JS 重的 PDF 站点）、`pdftotext`（PDF 提取）、`jsonschema`（数据手册提取的合并/校验）。
- `spice` 需要 `ngspice` / `LTspice` / `Xyce` 之一（自动探测）；都不装就跑不了仿真。
- `kicad` / `spice` / `emc` 读的是 `.kicad_sch` / `.kicad_pcb` / Gerber 文件，**对 `.eprj3` 工程不直接适用**。

## 升级与许可

- 快照不会自动同步；要更新就重新 clone 上游并覆盖。
- MIT 允许再分发，但必须保留 `LICENSE` 与版权声明——不要删掉同目录的 `LICENSE`。
