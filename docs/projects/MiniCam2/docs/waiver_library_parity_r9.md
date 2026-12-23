# MiniCam2 R9 — 库/字段类告警正式登记（waiver）

日期：2026-11-24
适用基线：PCB `36244a63…7851c2e` / BOM `bf1e249…f3bae`
关联评审：`audit/reports/pcb_audit_round9_2026-11-24.md` §2.1、§3（P0-5）、§4.4

本文登记三类**非电气、非制造阻断**的告警，说明证据、风险与解除条件。登记不等于消除，相关 warning 仍在原始报告中。

## 1. SW1 `lib_footprint_mismatch`（1 条 warning）

### 差异实测

证据：`audit/sw1_lib_diff_output.txt`（脚本 `audit/check_sw1_lib_diff.py`，只读对比）。

| 项 | 库副本 | PCB 实例 | 影响 |
|---|---|---|---|
| 7 个信号/机械焊盘自身旋转角 | 0° | 90°（局部坐标） | 焊盘长宽方向不同；直接覆盖库会改变以后放置时的焊盘形状 |
| 焊盘层序 | `F.Cu / F.Paste / F.Mask` | `F.Cu / F.Mask / F.Paste` | 语义相同，顺序不同 |
| 2 个 NPTH 编号 | `NP1` / `NP2` | 空编号 | KiCad 比较时视为不同焊盘标识 |
| 文件大小 | 9 焊盘 | 9 焊盘（2 个空号 NPTH） | 数量一致 |

### 本轮决定：不覆盖库文件

- 把 PCB 实例直接写回库会把 90° 局部旋转固化进库，以后从库放置该封装时 0.9×1.25 焊盘方向会转 90°，属于**改变可制造几何**，风险大于消除一条 warning 的收益。
- 当前 PCB 已冻结并经现场 DRC 验证（0 unconnected、0 short/clearance）。库副本不同步不影响这块板的制造文件正确性。
- 正确做法：在制造包阶段用 KiCad 的"从 PCB 更新封装"功能同步，并对同步前后做焊盘世界坐标/尺寸断言，确认几何未变后再重新冻结。

### A5 追加实测（2026-11-24，C1–C3 已执行，判定不值得同步）

证据：`audit/sw1_world_coord_check.py` / `audit/sw1_world_coord_output.txt`、`audit/sw1_sync_from_lib.py`（同步脚本，仅在临时副本试过，未写主板）。

- **C2 已做**：实测库定义与 PCB 实例的 **9/9 焊盘世界坐标/尺寸/形状完全一致**。之前看到的"焊盘自身旋转角 0° vs 90°、层序、NP 编号"是局部表示差异，套用 footprint 90° 旋转后世界几何相同。
- **C1/C3 试过**：在临时副本上用库定义更新 PCB 实例，`lib_footprint_mismatch` 确实消失（0 条），但引入 **6 条 `silk_over_copper`**（库封装丝印框压自家焊盘：SW1 pad1/2/3/7 + 2 个 NPTH）。这是"消 1 条 warning、添 6 条违规"的坏交易。
- 注意：该保存流程会自动生成精简 `.kicad_pro` 丢失 fab 规则（DRC 一度爆 730 条默认规则违规），必须拷回原 `.kicad_pro` 才恢复。这是 KiCad `FootprintLoad` 保存的副作用，已登记。

**判定：保持"不覆盖库 + 不同步实例"，接受 1 条 `lib_footprint_mismatch` warning。** 它不是电气/制造缺陷，且同步的净效果是变差。临时副本已删除，主板 SHA 仍为 `b7319954…d296efc`。

若将来必须消除该 warning：需在库里修正 SW1 丝印框（避开 pad1/2/3/7 与 2 个 NPTH）后再受控同步，并重跑 9/9 世界几何断言 + 现场 DRC。

## 2. 37 个封装缺 `LCSC` 字段（parity warning）

- BOM `BOM_JLC_V1.csv` 37 行/37 MPN，`design.json` 与原理图属性均含 LCSC/MPN（37/37），哈希 `bf1e249…f3bae` 与 `audit/bom_sha256.txt` 一致。
- 缺字段只发生在 PCB 封装属性侧；现场 parity 报告显示**无 J3 SH/S1 别名、无真实网络错配**，不是装配信息错误。
- CPL/贴片坐标文件的位号—封装—坐标来自 PCB，LCSC 映射来自 `design.json`/BOM，不依赖 PCB 的 LCSC 属性字段。
- 解除条件：制造包阶段从 `design.json` 批量写入 PCB 封装 `LCSC` 字段，重跑 parity 断言并重新冻结哈希。若不写，须在 CPL/BOM 配对说明中正式登记本 waiver。

## 3. 27 个 `unconnected-(J1-Pin_n-PadN)` NC 脚（parity warning）

- 源原理图把 J1 pin18/21/22/23/24 等未使用脚设为独立 no-connect（决策 D30），不建"NC 网络"、不铜连在一起，这是避免把悬空脚短接的正确做法。
- KiCad parity 把 no-connect 标记以网络名形式列出，形成 27 条 warning；无真实网络错配。
- 解除条件：在 ICD/线序契约中正式登记这些 pin 为 no-connect，并在到货验货时按 `CAM-OV2640-24P-DVP-V1` 逐脚通断确认；不通过改原理图把它们连到同一网络。

## 4. 判定

- 三类告警均为**登记项**，当前不影响电气基线的 PASS 判定，也不构成下单许可。
- 本文件不把任何 DRC error 降级；3 条 NPTH courtyard error 另见 `docs/waiver_npth_r9.md`，仍待 3D/实物确认。
- 制造评审前若 C1–C3 未完成，上述 waiver 必须随包提交，不得省略。
