# 新硬件项目开工单（一页版）

> 目标：让 AI 先把“能证伪的数字闭环”做出来，再花钱打样。
> 完整方法论见 `AI_HARDWARE_PLAYBOOK.md`；这里只列每次开工都要做的事。

## 0. 开工前（每个新项目）

```bash
cd C:\Users\LA-GPT\Desktop\HardWare
python _aihw/bin/hw.py doctor
python _aihw/bin/hw.py new <项目名> --path Projects/<项目名> --git
```

然后先填这三个文件，再动 KiCad：

1. `project.json`：需求（P0/P1）、非目标、接口、关键决策、已知风险、交付路径。
2. `docs/ICD.md`：电源、连接器、信号电平、时序、机械接口、固件接口。
3. `docs/requirements.md` + `docs/risks.md`：每条需求可测；每条风险有缓解/验证。

**不要**先画板再补文档。SSOT 先立，后面所有检查都对着它。

## 1. 阶段门（没通过不进入下一阶段）

| 阶段 | 出口条件 | 命令/证据 |
|---|---|---|
| S0 选型 | 关键料号有货、生命周期 OK、封装与 datasheet 一致 | 料号表 + 截图/日期 |
| S1 原理图 | ERC 0 error；电源树/上拉/strapping 逐条核对 | `hw gates` |
| S2 PCB | DRC 0 error / 0 unconnected；DFM 规则过 | `hw gates` |
| S3 外壳 | STL 水密单壳体；上下壳/按键/PCB 干涉 0 | `hw gates` |
| S4 制造包 | Gerber 与现场导出一致；BOM/CPL 位号一致；清单 SHA256 | `hw manifest` + `hw gates` |
| S5 实物 | 到货核对、上电时序、bring-up、试装、回归 | `knowledge/checklists/stage5_bringup.md` |

## 2. 每一轮修改的固定循环

1. 先复现问题，记录**证据**（文件/行号/命令输出），不凭印象改。
2. 找到根因，只改一个变量。
3. 重新跑 `hw gates`，对比修改前后的记录。
4. 再做一次**反证**：故意构造坏样本，确认检查会 FAIL。
5. 更新 `docs/decisions.md` 或 `docs/risks.md`，防止下轮忘掉。

## 3. 深度分析（ERC/DRC 之外）

```bash
# 原理图：网络、电源树、稳压器、DFT、BOM 一致性
python _aihw/vendor/kicad-happy/skills/kicad/scripts/analyze_schematic.py <项目>.kicad_sch

# PCB：DFM、阻抗、回流、丝印、焊盘
python _aihw/vendor/kicad-happy/skills/kicad/scripts/analyze_pcb.py <项目>.kicad_pcb --full

# EMC 预合规风险（44 条规则）
python _aihw/vendor/kicad-happy/skills/emc/scripts/analyze_emc.py <项目>.kicad_pcb
```

分析结果要人工分级：真缺陷 / 需确认 / 可接受风险。不要把所有 WARNING 当 FAIL，也不要把“工具没报”当没问题。

## 4. 交付时必须说清三件事

- **设计闭环**：图、板、外壳、固件、制造文件互相一致。
- **可打样**：工厂能直接下单，不含猜测项。
- **成品可用**：实物功能、可靠性、合规、装配都验证过。

只做到前两项，就说“可打样”，不要说“已完成”。

## 5. 高频坑（来自真实返工）

1. 文档写 V3，实际导出 V2；交付包和现场文件不是同一版。
2. 料号/封装/极性三者不一致，ERC/DRC 都查不出来。
3. 只测“能跑”，没测“关不掉/充不进/装不上”。
4. 3D 外壳只看截图，不做截面和干涉采样。
5. 修一个缺陷时顺手改三个地方，引入新缺陷。
6. 用历史备份文件跑检查，得到假 PASS/假 FAIL。
7. 把“工具退出码 0”当成“功能正确”。

## 6. 每次收工前

```bash
python _aihw/bin/hw.py gates Projects/<项目名>
python _aihw/bin/hw.py status Projects/<项目名>
```

确认报告里没有 FAIL；WARN/SKIP 要能解释原因。然后把报告路径贴进项目 README 或变更记录。