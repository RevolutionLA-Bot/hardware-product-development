# MiniCam2 R9 复审（设计阶段综合评审 / 6 层 PCB）

日期：2026-11-24  
审核对象：`MiniCam2.kicad_pcb`（SHA-256 `36244a6335e076c4313505f65373eb14eb94d2880f6dfef32ebd6a0827851c2e`）  
审核定位：**设计阶段综合评审；不是可投产评审**  
证据目录：`audit/live/`、`audit/baseline_pcb_r9_frozen/`

## 结论

**BOM / 原理图 / 6 层 PCB 三件套可以作为制造包与 3D 的“电气基线”，条件性通过设计阶段评审；但不能宣告“可投产”。**

- 现场 DRC：**0 unconnected、0 short/clearance、In1/In4 完整单岛**；Freerouting 与 KiCad 复核一致。
- 6 层结构：In1=GND、In4=VIN_SYS，**零信号段、各 1 个填充岛**；In2/In3 为信号层。
- 29/29 断言复跑 PASS；含内层零信号、单岛、VIN 过孔落平面、旧 HRO 坏样本反证。
- 现场 ERC：**0 error / 214 warning**（210 off-grid + 4 lib_symbol_mismatch），不是旧 r6 报告。
- 仍有 **3 条 error 级 NPTH courtyard**（J3 在 U1 下、SW1×2 在 J2 下）和 SW1 库副本不同步 warning。它们是机械/库问题，不是电气连通问题，但“0 error”仍未达成。
- P0-4 实物项、制造包 P1、Gerber/CPL/3D/固件仍未完成；**不能下单**。

> 准确口径：**电气/平面层 PASS；机械/制造释放 CONDITIONAL；可投产 NO。**

---

## 1. 哈希与送审基线核对

| 对象 | 现场 SHA-256 | 结论 |
|---|---|---|
| PCB | `36244a63…7851c2e` | 与 `audit/baseline_pcb_r9_frozen/sha256.txt` 一致 |
| 原理图 | `751f4dc…f2e1436` | 与 project.json 一致 |
| 网表 | `321d400…1421408e` | 与 project.json 一致 |
| BOM | `bf1e249…f3bae` | 与 `audit/bom_sha256.txt` 一致；37 行/37 MPN |
| 冻结基线 | `audit/baseline_pcb_r9_frozen/` | PCB/BOM 哈希一致，含生成器/DRC/断言 |

BOM/design/PCB 位号 37/37 一致；值、封装、LCSC、MPN 无差异；J3 已是 `C55014000 / HC-TYPE-C-16P-012B`。BOM 与 project.json `release.bom_sha256` 已同步为 `bf1e…`，round7 指出的旧 `9816…` 已修正。

---

## 2. 现场复跑结果

### 2.1 DRC（含 parity）

```bash
kicad-cli pcb drc -o audit/live/drc_r9_audit.rpt --format report \
  --severity-all --schematic-parity --refill-zones MiniCam2.kicad_pcb
```

现场结果：

- **0 unconnected**
- **0 shorting/clearance/hole/edge/track_width**
- 3 条 `npth_inside_courtyard`：error 级
  - J3 NPTH @ (108.39,103.70) 在 U1 courtyard 内；
  - SW1 NPTH @ (121.18,107.75) 与 (121.18,104.75) 在 J2 courtyard 内。
- 1 条 `lib_footprint_mismatch`：SW1 PCB 封装与库副本不同步（warning）。
- 64 条 parity：37 个封装缺 LCSC + 27 个 `unconnected-(...)` NC 脚；**无 J3 SH/S1 冲突、无真实网络错配**。

等价口径：**3 error / 65 warning / 0 unconnected**，与 `audit/final_drc_r9.rpt` 一致。  
注意：3 条 NPTH error 仍是 error，不是“已闭环”；只能作为 3D/机械 waiver 的待办项。

### 2.2 ERC（当前原理图现场重跑）

```bash
kicad-cli sch erc -o audit/live/erc_r9_audit.rpt --severity-all MiniCam2.kicad_sch
```

结果：**0 error / 214 warning**：

- `endpoint_off_grid` ×210（warning）
- `lib_symbol_mismatch` ×4（PWR_FLAG×3 + AP2112K×1，warning）

这直接替代旧的 `live_erc_r6.rpt`。电气规则层面没有 error；4 条库符号 warning 与 K12 登记一致，不影响网表/封装。

### 2.3 结构分析

`audit/live/analyze_pcb_r9_audit.json`：

| 项 | 结果 |
|---|---|
| 层数/板框 | 6 层 / 25.00×25.00mm / 1.6mm |
| 封装/网络 | 37 / 37 |
| 走线/过孔 | 793 段 / 106 个，0.45/0.2，环宽 0.125mm |
| 宽度 | 751×0.12mm + 42×0.09mm |
| 内层 | In1 0 段、In4 0 段；In2 70 段、In3 77 段 |
| 平面 | In1 GND 1 岛 511.96mm²（88.9%）；In4 VIN_SYS 1 岛 482.59mm²（83.8%） |
| GND stitching | 37 个 GND 过孔 |
| VIN_SYS 过孔 | 6/6 落 In4 平面（断言） |

### 2.4 断言

`verify_pcb_r9.py` 用 KiCad Python 复跑：**29/29 PASS**，包括：

- 6 层、板框 25×25、37 位号；
- 37 真实网络逐节点 0 缺失（无 J3 别名）；
- In1/In4 零信号段 + 单岛；
- VIN_SYS 6/6 过孔落 In4；
- J3 0 PTH、4×SH SMD 接地；
- 跨封装钻孔不切 SMD 焊盘；
- 旧 HRO 坏样本能检出 2 处 U1 重叠；
- DRC 含 parity、0 unconnected、0 short/clearance；
- 未布线基线 >100 未连接的反证。

这是一次实质性的门禁改进，round7 指出的“自证型断言”已经明显修正。

---

## 3. 已闭环/已改善

### P0-1 J3 PTH 压 U1：闭环

J3 是 SMT-only（0 PTH），4×SH SMD 接地；旧 HRO 封装坏样本能检出 2 处 U1 重叠。旧的“钻孔切 U1 中心 GND 焊盘”缺陷已不存在。

### P0-2 制程能力：闭环（6 层）

6 层、0.09/0.09、0.45/0.2、板边 0.30；现场 DRC 无 track/clearance 违规。通用分析器的 0.09<0.1 是通用 profile，不代表 JLC 6 层能力；JLC 4+ 层允许 0.09。K13 仍建议下单前向 JLC 书面确认 0.09/0.09。

### P0-5 parity/断言：大部分闭环

64 条 parity 为 37 LCSC + 27 NC；无真实网络错配，无 J3 别名。29/29 已读含 parity 的 DRC，并新增内层平面检查。  
剩余：37 个 LCSC 字段仍缺（BOM 从 design.json 生成，当前不影响装配信息），SW1 仍有库副本 warning；建议补齐/同步，或在发布清单里正式登记 waiver。

### 其他改善

- GND stitching 从 24 提升到 **37**；
- VIN_SYS 平面从“被 77 段切碎”变为 **完整单岛**，6/6 过孔落平面；
- USB_DP/DM 长度 19.18/21.24mm（差 2.06mm），2/2 过孔；`trace_proximity` 显示 DP/DM 相邻约 2.5mm，已明显好于 round7；
- CAM_D3 22.52mm/1 过孔，CAM_D3/D4 串扰从 12.5mm 降到 3mm 量级；
- 6 层板 In1/In4 完整平面，0 unconnected。

---

## 4. 仍需关闭/修正

### 4.1 P0-3 压降：数字被主路径近似高估，不能称“完全闭环”

`audit/ir_drop_r9.py` 用直线距离×绕线系数估算主路径，输出：

- BAT：主路径 113.4mΩ，但脚本同时打印“网络总串联上界 161.6mΩ/21段”；
- VIN_SYS：16.1mΩ（平面 1.08mΩ + 表层引线 15.0mΩ）；
- 3V3：主路径 34.9mΩ，但“网络总串联上界 262.3mΩ/57段”。

按实际 PCB 拓扑（6 层、段长/线宽、过孔连通）重算最短电阻路径：

| 路径 | 脚本主路径 | 拓扑估算 | 600mA 压降 |
|---|---:|---:|---:|
| BAT J4→SW1 | 113.4mΩ | **123.9mΩ** | **74.4mV** |
| VIN_SYS SW1→U3 | 16.1mΩ | 16.1mΩ（平面路径，合理） | 9.6mV |
| 3V3 U3→U1 | 34.9mΩ | **69.0mΩ** | **41.4mV** |

结论：

- **VIN_SYS 16mΩ 可以接受**：In4 单岛、6/6 过孔，平面路径成立。
- **3V3 35mΩ 偏乐观**：实际拓扑约 69mΩ，600mA 约 41mV；仍可接受（3.26V），但摘要不应写 35mΩ 作为已验证值。
- **BAT 113mΩ 偏乐观**：实际约 124mΩ；加上电池内阻 150mΩ、SW1 接触 50mΩ（脚本假设），600mA 电池侧总压降约 **194mV**。
- 关键点：**BAT_ADC 接在 VIN_SYS 侧**。BAT 路径压降不会直接吃掉 LDO 的 3.65V 阈值余量，而是让电池在更高电压就触发 3.65V 停录，表现为**可用容量/续航缩短**；LDO 输入仍是 VIN_SYS 约 3.64V，600mA dropout 3.55V 还有约 90mV 余量（VIN 引线 9.6mV）。不要把它简单写成“电池压降吃掉 LDO 余量”。
- 因此 P0-3 应改为：**主路径实质改善；BAT/3V3 数值需按拓扑修正；低电停录/续航需首件实测标定**。不建议仅凭 113/35mΩ 宣称闭环，也不建议盲目把阈值抬到 3.75V——那会进一步缩短续航；应先测电池内阻/实际容量和 LDO 输入。

### 4.2 3 条 NPTH courtyard error

- J3 定位孔 0.65mm 在 U1 body 下；
- SW1 两孔 1.0mm 在 J2 body 下。

没有铜/焊盘重叠（跨封装钻孔检测通过），但 DRC 仍是 error。需要 3D 截面确认 body clearance，或书面 waiver；在 waiver 前不能写“0 error”。

### 4.3 P0-4 机械/接口仍待实物

- 摄像头 24P 线序未到货验货；J1/J2/J4 drop-in 未机械叠图；SW1 NPTH 孔径/机械脚未实测；无安装孔/外壳固定方案。
- J3 已换 SMT-only 座，插拔保持力/面板开孔需 3D/实物验证。
- 6 层 1.6mm 与整机 11mm 叠厚待重核（K26）。

### 4.4 制造包 P1

- fiducial 0；测试点 0/36；37 位号全隐藏；无板名/版本号；无安装孔。
- J3 边距 0.18mm、SW2/SW3 0.05mm、U2/U3 0.1mm；需 panelization/分板复核。
- U3 热：0.54W 峰值；37 个 GND stitching 有帮助，但没有专用散热过孔阵列证据；持续 300mA 以上必须测温/限流。
- 去耦：U3 C1 6.16mm、C3 8.94mm、C2 9.44mm；U2 C5 3.93mm、C8 6.66mm；仍偏远，建议制造包前复核。
- 6 层 stackup：F/In1(GND)/In2(sig)/In3(sig)/In4(VIN)/B；In2/In3 相邻信号层，In3 以 VIN 为参考，SI/EMC 需复核（FS USB/DVP 可能可接受，但不是理想参考）。
- SW1 库副本不同步；建议同步库/PCB。
- Gerber / CPL / 3D 外壳 / 固件均未产出。

---

## 5. 判定

| 评审对象 | 判定 |
|---|---|
| BOM（37/37，MPN/LCSC 一致，hash 匹配） | **PASS** |
| 原理图（ERC 0 error；214 warning） | **PASS（warning 已登记）** |
| 6 层 PCB 电气/平面（0 unconnected、0 short/clearance、In1/In4 单岛） | **PASS** |
| 29/29 断言 | **PASS** |
| DRC 严格 0 error | **NO**（3 NPTH error 未闭环） |
| P0-3 压降 | **部分通过**（VIN 好；BAT/3V3 数字需修正；停录/续航待实测） |
| P0-4 机械/接口 | **未闭环**（待实物） |
| 制造包/可投产 | **NO**（P1 + Gerber/CPL/3D/固件未做） |

### 给送审专家的准确问题

建议写成：

> “请评审 BOM、原理图、6 层 PCB 三件套，判定是否允许进入制造包阶段；当前 0 unconnected、In1/In4 完整单岛，但仍有 3 条 NPTH courtyard error（需 3D/waiver）、P0-4 实物项和制造包 P1 未闭环。不作为可投产评审。”

**回答：可以进入制造包阶段（条件性），但不能发布/下单。**  
条件：3 条 NPTH 先做 3D/waiver；P0-4 与 P1 纳入制造包 gate；BAT/3V3 压降与低电停录首件实测；Gerber/CPL/3D/固件完成后重新评审。

---

## 6. 证据文件

- `audit/live/drc_r9_audit.rpt`（现场 DRC，含 parity；0 unconnected）
- `audit/live/erc_r9_audit.rpt`（现场 ERC；0 error/214 warning）
- `audit/live/analyze_pcb_r9_audit.json`（6 层结构、内层、zone、net length）
- `audit/verify_pcb_r9_output.txt` / `audit/verify_pcb_r9.py`（29/29）
- `audit/ir_drop_r9.py`（主路径/总串联上界；注意 113/35mΩ 是近似值）
- `audit/baseline_pcb_r9_frozen/sha256.txt`（PCB/BOM 冻结哈希）
- `docs/14_第九轮6层布线闭环报告_2026-11-23.md`
- `docs/ICD.md` v7
- `project.json`（K15/K16/K17/K23/K24/K25/K26 状态）