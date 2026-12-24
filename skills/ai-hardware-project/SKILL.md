---
name: ai-hardware-project
description: 在本工作区用 AI 从零做硬件产品的实战手册。覆盖 需求→方案→原理图→PCB→检查→打样→固件→外壳 的完整流程、五个必须由人确认的点、本机环境已实测的坑、以及必须避开的高风险设计。触发词：做硬件、画板子、做个设备、从想法到实物、原理图、PCB、打样、AI画板、硬件项目、嘉立创EDA画板、做一个XX、硬件产品、电路板。
---

# AI 做硬件产品：实战手册

> 这份手册沉淀的是**本机实测过的经验**，不是通用教程。
> 布线规范本身在 `lceda-layout-skill`（Phase 0-4 门禁 + 7 条铁律 + 43KB 完整规范），本手册不重复它，只讲**怎么用它、以及它没覆盖的东西**。

## 0. 三条最高纪律

1. **逐阶段暂停**。每做完一个阶段就停下，把结果用大白话讲给用户，等确认后再继续。不许一路画到底。
2. **禁止口头宣称通过**。要说「DRC 0 错误」，必须贴出工具的真实输出（`route_score.py` 指标、`cli_bridge.py --drc` 的 `passed` 字段）。没贴输出 = 没完成。
3. **不许替用户做决定**。工程名、板框尺寸、要不要用开关电源、预算——这些都要问，不要自己拍。

## 1. 完整流程

| 阶段 | 做什么 | 退出条件 |
| --- | --- | --- |
| **P0 需求与方案** | 把大白话需求翻译成技术方案：主控、零件、接口、供电方式、**明确说哪些做不了** | 用户确认方案 |
| **P1 原理图** | 建工程 → 器件选型（要立创编号且贴片库有货）→ 放器件 → 读引脚真实坐标 → 拉线 | ERC 通过 + **网表人工核对** |
| **P2 PCB** | 拉板框 → 导入变更 → 布局 → 布线（走 `lceda-layout-skill` 的 7 条铁律） | `route_score.py` 评分 + 官方严格 DRC 归零 |
| **P3 交付文件** | 导出 Gerber / BOM / 坐标文件 | 三个文件都存在且非空 |
| **P4 打样** | **用户自己上传付款**，AI 不碰钱 | 用户下单 |
| **P5 固件** | ESP-IDF 写程序（PowerShell + `env.ps1`） | 编译通过 |
| **P6 外壳** | FreeCAD 出 STEP/STL（参数化），Blender 出效果图 | 文件存在 |

## 2. 五个必须由人确认的点

| 点 | 为什么 |
| --- | --- |
| 需求与方案 | 只有用户知道要什么 |
| **网表核对** | 官方明说 AI 画的原理图会连错线，每次结果都不同 |
| 走线质量（老师傅 20 条） | DRC 查不出来，见 `references/DRC查不出来的20条.md` |
| 下单付款 | 不替用户花钱 |
| 实物上电 | 最终验证 |

## 3. 本机环境的硬事实（全部实测过）

**这些是官方文档和视频里都没有的坑。**

| 坑 | 真实情况 | 怎么办 |
| --- | --- | --- |
| 旧格式 `.eprj` | `lceda-pro open --path` 打开后**工程树为空**，取不到器件数/网表 | 只用 `.eprj3` 文件夹工程 |
| 网表导出 | `getNetlistFile()` 导出的是**当前活动原理图**，不是最后写入的那张 | 写入前先 `dmt_Schematic.getCurrentSchematicInfo()` 确认 |
| Source 写线 | 不合并、不吸附、不改写，端点必须**精确等于**引脚坐标 | 坐标一律从 `sch_SourcePin.getGeometry()` 读，**绝不自算** |
| 异步刷新 | `ok:true` 只表示写进了数据，网表/DRC 约 1 秒后才刷新 | 用对屏障：`waitForPersistReady`（落盘）/ `waitForAllDocsConsistent`（画布）/ `waitForReady`（工程树） |
| FreeCAD RPC | computer-use 无法把 FreeCAD 窗口置前，点不了按钮 | 用 `env/freecad-autostart-rpc.py` 启动时自动拉起 |
| ngspice | `ngspice.exe` 是 GUI 版，batch 无输出且挂起 | 用 `ngspice_con.exe`（已设 `NGSPICE_PATH`） |
| KiCad 库 | 便携版**不带符号/封装库** | 用 `libs/kicad-*-10.0.7`，环境变量已指好 |
| GitHub | 直连与 7890 代理均超时 | 用仓库快照；下载走清华/阿里镜像 |

## 4. 高风险红线

**开关电源会炸。** B 站 16.5 万播放的视频原话：「现阶段不要用人工智能设计开关电源，真的会炸的，真的会炸的，真的会炸的」。

所以：

- 能用 USB 直接供电的，**不要画开关电源**
- 必须用电池或高压的，电源部分**单独拉出来给用户看**，明确告知风险
- 老师傅规范里 L2 / L3 / L7 三条全是电源相关的，必须逐条查

其它红线：

- 未用树脂塞孔工艺**禁打盘中孔**
- 晶振下方**禁走线**，距板边 ≥5 mm
- 每个 IC 电源脚**单独配** 100 nF，距脚 ≤2 mm，不许共用

## 5. 成本与时间参考（来自真实案例）

| 项 | 金额 |
| --- | --- |
| AI 用量 | 约 500 元 |
| 打样 + 贴片 | 约 800 元 |
| **一次成功合计** | **约 1300 元** |

打样周期 **6 天**（下单→发货）。首次做很可能返工，建议预算按 **2000–3000 元** 准备。

## 6. 工具速查

```bash
# 门禁自检（必须用 venv 的 python，不带手工 export）
source _aihw/setup/env.sh
_aihw/.venv/Scripts/python.exe -X utf8 _aihw/bin/hw.py doctor

# 嘉立创 CLI
lceda-pro doctor              # connected:true 才能操作窗口
lceda-pro mode query          # 期望 HALF_OFFLINE
lceda-pro open                # 建会话，拿 sessionId
lceda-pro invoke --session <id> --code-file <脚本>
lceda-pro doc api --search <关键词>   # 写 API 前必查，签名以本机为准

# FreeCAD（自动拉起 RPC）
FreeCAD.exe <ws>/env/freecad-autostart-rpc.py

# 布线质检
python <skills>/lceda-layout-skill/tools/route_score.py --board <board.json> --rules <yaml> --output <out>
```

## 7. 参考文件（按需读，别一次全读）

| 文件 | 什么时候读 |
| --- | --- |
| `references/DRC查不出来的20条.md` | PCB 检查阶段 |
| `references/官方流程与限制.md` | 开工前、遇到 API 签名不确定时 |
| `references/成本与选型.md` | 做方案、估预算、选模型时 |
