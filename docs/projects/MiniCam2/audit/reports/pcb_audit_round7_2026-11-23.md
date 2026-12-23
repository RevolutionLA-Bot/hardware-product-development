# MiniCam2 S10 复审（第七轮 / PCB）

日期：2026-11-23  
审核对象：`MiniCam2.kicad_pcb`（SHA-256 `1d7aed209394de306d99d88bed24f9b99721c2f788725c61c3d96175a97cf0e6`）  
对应整改：`docs/13_第七轮S10整改与未闭环报告_2026-11-23.md`  
审核阶段：PCB 布局布线（S2），不含 Gerber/CPL/3D 外壳/固件/实物

## 结论

**这版有实质进步：旧的 J3 PTH 压 U1 焊盘已消除，4 层和 SMT-only USB-C 的方向正确，parity 的 J3 别名也已清掉。但仍然不能冻结、不能出 Gerber、不能下单。**

硬阻断从 5 条收敛为：

1. **3 个 VIN_SYS 未连接**，现场 DRC 复核确认；其中至少一处是 U3 输入侧分支，VIN_SYS 没有完整的轨道路径从 SW1 到 U3。
2. **4 层板的 In1/In2 不是完整平面**：In1 被 54 段非 GND 信号切碎，In2 被 77 段非 VIN_SYS 信号切碎；VIN_SYS 平面只剩 2 个填充岛，`docs/13` 的“平面 0.5mΩ”不成立。
3. **P0-3 仍未闭环**：BAT 路径本身约 0.1345Ω，600mA 压降约 81mV，已经吃掉 3.65V 停录阈值 0.1V 余量的大部分；电池内阻/开关接触电阻还没算。
4. **P0-4 机械/接口契约仍未闭环**：摄像头模组/线序、J1/J2/J4 drop-in、SW1 NPTH 1.0mm/机械脚、安装孔/3D 都还是待实物项。

严格 DRC 仍是 **6 error / 66 warning**：3 个 unconnected + 3 个 NPTH courtyard；另有 64 条已登记的 parity warning（37 LCSC + 27 NC）。

---

## 1. 现场证据

| 检查 | S10 结果 | 证据 |
|---|---|---|
| 层数 | **4 层**（F/In1/In2/B） | `audit/live/analyze_pcb_r7.json` |
| 板框 | 25.00×25.00mm，1.6mm | 同上 |
| 封装/网络 | 37 封装 / 37 真实网络 / 0 unrouted（分析器口径） | 同上 |
| 走线 | 683 段：639×0.12mm，44×0.09mm | 同上 `tracks` |
| 过孔 | 93 个，0.45/0.2mm，环宽 0.125mm | 同上 `vias` |
| 铺铜 | F/B/In1 为 GND，In2 为 VIN_SYS；4 个 zone | 同上 `zones` |
| GND stitching | **24 个 GND 过孔** | 同上 `thermal` / `net_lengths` |
| DRC（含 parity） | **5 条 DRC + 3 未连接 + 64 parity** | `audit/live/drc_r7_audit.rpt` |
| 团队 DRC | 5 条 DRC + 3 未连接 + 64 parity（6 error/66 warning） | `audit/live_drc_s10_final.rpt` |
| 断言 | 21/22 PASS，唯一 FAIL = 3 VIN_SYS 未连接 | `audit/verify_pcb_s10_output.txt` |
| J3 | 0 个 PTH；4×SH SMD 接地；旧 HRO 坏样本能检出 2 处重叠 | `audit/verify_pcb_s10.py` |

现场 DRC：

```bash
kicad-cli pcb drc -o audit/live/drc_r7_audit.rpt --format report \
  --severity-all --schematic-parity --refill-zones MiniCam2.kicad_pcb
```

结果与团队 `live_drc_s10_final.rpt` 一致：**3 个 unconnected 全部是 VIN_SYS**。  
注意：`analyze_pcb.py` 的 `routing_complete=true` 只反映“每条网络有走线段”，不检查平面被切碎后的实际连通；本轮以 KiCad `unconnected_items` 为准。

---

## 2. 已修复/已改善项

### 2.1 P0-1 J3 PTH 压 U1 焊盘：已修复

- J3 换成 `MiniCam:USB_C_SMD_HC-TYPE-C-16P-012B`（C55014000，HC-TYPE-C-16P-012B），**PTH=0**。
- 4 个 `SH` 焊盘为 SMD 并全部接 GND；符号/封装同名，旧的 `J3.SH→S1` 别名已删除。
- `verify_pcb_s10.py` 的跨封装钻孔/焊盘检测为 0；把旧 HRO 封装放回能检出 2 处 U1 重叠，坏样本反证有效。
- **判定：旧 P0-1 的“钻孔切 U1 中心 GND 焊盘”已闭环。**

但仍有 3 条 `npth_inside_courtyard` error：

- J3 1 个 NPTH 定位孔在 U1 courtyard 内；
- SW1 2 个 NPTH 在 J2 courtyard 内。

它们不再有铜/焊盘重叠，属于“非金属定位孔位于另一面器件 body 下方”的机械交叠。需要 3D/实物确认模块与 SD 座底部 clearance，或做书面 waiver；不能因为“没有铜”就默认 0 error。

### 2.2 P0-2 2 层 0.09mm：按 JLC 4 层能力已闭环（但有新的平面问题）

- 板子确实是 4 层；JLC 4 层允许 0.09/0.09。
- 683 段中 44 段 0.09mm、639 段 0.12mm；过孔 0.45/0.2，环宽 0.125mm；DRC 没有 track_width/clearance/hole 违规。
- 通用 `analyze_pcb.py` 仍报 “0.09mm below advanced minimum 0.1mm”，这是通用 DFM profile；按 JLC 4 层能力表，0.09mm 在能力内，属于分析器口径差异，不是本轮硬阻断。
- **判定：fab capability 维度的 P0-2 已闭环。**

但 4 层实现方式有严重问题，见 §3.1：In1/In2 被当作信号层使用，平面被切碎。

### 2.3 P0-5 parity/断言：大部分闭环

- 64 条 parity = **37 个封装缺 LCSC + 27 个 `unconnected-(...)` NC 脚**；不再有 J3 SH/S1 冲突、没有“原理图中未找到引脚”类真实网络错配。
- `verify_pcb_s10.py` 已改为读含 parity 的 DRC，并删除 `minw>=0.09` 的自证判据；21/22 PASS，唯一 FAIL 是真实未连接。
- 37 个 LCSC 字段仍是显式 waiver；BOM 从 design.json 生成，因此当前电气/装配信息不受影响，但 PCB 自身的 SSOT 仍不完整。建议后续补齐字段，或把 waiver 写进 ICD/发布清单，而不是只写在断言脚本注释里。
- SW1 仍有 `lib_footprint_mismatch` warning（PCB 封装与库副本不一致），属于库漂移，不是电气错误；建议用库副本更新 PCB 封装或反向同步库。

### 2.4 其他改善

- GND stitching 从 1 个提升到 **24 个**。
- USB_DP 20.09mm / USB_DM 18.97mm，长度差从 12.36mm 降到 **1.12mm**；过孔 2/2（原 3/1）。
- CAM_D3 从 35.25mm/7 过孔降到 20.20mm/2 过孔。
- U2 输入 C5 从 9.89mm 降到 3.93mm；U1 的去耦 C4/C7/C2 仍保持 0.45/0.56/1.56mm。
- ICD 已把 MINI-1U 天线描述改成“有外接天线座、无板载天线净空区、U.FL 不焊”，R1 摄像头状态降为待实物验证；这两条 SSOT 修正正确。

---

## 3. 硬阻断

### P0-3A  3 个 VIN_SYS 未连接，VIN_SYS 没有完整轨道路径

现场 DRC 的 3 条 unconnected：

| # | 端点 A | 端点 B |
|---|---|---|
| 1 | Track [VIN_SYS] F.Cu @ (101.511,115.322)，0.565mm | Track [VIN_SYS] F.Cu @ (103.205,106.380)，0.202mm |
| 2 | Track [VIN_SYS] B.Cu @ (109.025,113.751)，3.511mm | Track [VIN_SYS] F.Cu @ (102.792,116.179)，0.579mm |
| 3 | Track [VIN_SYS] F.Cu @ (112.625,117.885)，0.765mm | Via [VIN_SYS] @ (122.351,108.673)，dangling |

另外 `via_dangling` 也指向 (122.351,108.673)，与第 3 条同源。

按当前 PCB 段长/线宽重算，**SW1 pin1 → U3 VIN 没有一条完整的轨道路径**；VIN_SYS 只能依赖 In2 平面，而 In2 平面被切碎（见 §3.2）。这意味着电源输入/去耦分支没有全部接通，不能冻结。

团队在 `docs/13` 里已经如实记录：Freerouting 在 In2 上布了 77 段其他网络，把 VIN_SYS 平面切成孤岛；2 个过孔落在孤岛。尝试补过孔、迁线、二次 Freerouting 均失败。**这是根因，不是补丁问题。**

### P0-3B  In1/In2 不是完整平面，4 层的“0.5mΩ”不成立

实际内层走线分布（从 PCB 解析）：

| 层 | 总段数 | 非平面网络段数 | 主要占用 |
|---|---:|---:|---|
| In1.Cu（应为 GND 平面） | 54 | **54 全部非 GND** | CAM_RESET 11、CAM_SCL 6、CAM_PWDN 6、CAM_D5 5、CAM_D3 5、CAM_D2 4、VBUS 3、SD_CLK 3… |
| In2.Cu（应为 VIN_SYS 平面） | 77 | **77 全部非 VIN_SYS** | BAT 12、LED_A 10、BOOT 8、3V3 6、EN 6、CHRG 5、CAM_D0 5、BAT_ADC 5、USB_DM 5、CAM_SDA 4、SD_CS 4… |

zone 填充：

- In1 GND：390.06mm²，填充率 **67.7%**，4 个填充区域；
- In2 VIN_SYS：360.39mm²，填充率 **62.6%**，**2 个填充区域**（这就是 3 个未连接的来源）。

`audit/ir_drop_s10.py` 第 22–24 行把 In2 当成“15×15mm 整平面”，算出 ~0.5mΩ；这个假设与实际 77 段切割、2 个岛、3 个 open 不符。**0.5mΩ 不能作为 P0-3 的证据。**

正确的 4 层做法是：In1/In2 保持完整参考/电源平面，不在内层布信号；所有信号走 F/B。当前 In1/In2 被当成信号层，4 层只解决了“0.09mm 可制造”，没有解决电源完整性和回流。

### P0-3C  BAT 路径仍吃掉 3.65V 阈值的大部分余量

按当前 BAT 段长/线宽（主线 0.12mm，42.08mm）重算：

- BAT J4→SW1：R ≈ **0.1345Ω**；245mA 压降 ≈ 33mV，600mA ≈ **80.7mV**；
- 3V3 U3→U1：R ≈ 0.0334Ω；600mA ≈ 20mV（改善明显）；
- VIN_SYS：当前**无完整轨道路径**（§3.1），平面修复前不能计算。

3.65V 停录阈值的 0.1V 余量，在 600mA 时 BAT 路径已经占掉 81mV，只剩约 19mV；这还没算 120mAh 电池内阻、SW1 接触电阻、温升。若平面修复后 VIN 再叠加几 mV，低电量峰值仍可能在固件停录前 Brown-out。

建议：

- 把 BAT 也加宽/铺铜，或把 J4→SW1→U3 的电源链集中重排；
- 重新按“电池内阻 + 开关 + BAT + VIN”总压降核算 3.65V/3.55V 阈值，必要时提高停录阈值；
- 首件实测 BAT、VIN_SYS、3V3 三点峰值波形，而不是只测电池电压。

### P0-4  机械/接口契约仍未闭环

ICD 已修正天线描述，R1 降为 `pending_physical_verification`，这是正确的；但仍缺：

- 摄像头模组型号/24P 线序实物验货；
- J1（AFC01 vs FH12 派生 land pattern）、J2（LCK vs Hirose）、J4（HCTL vs JST）机械叠图/实物测量；
- SW1 NPTH 1.0mm 孔径、pad4–7 机械脚通断实测；
- 安装孔/外壳固定方案（37 个封装无 `H*`，仍无板到壳固定定义）；
- 3D 外壳未做，J3 新 SMT-only USB-C 的插拔保持力/面板开孔未验证。

在这些实物证据之前，不能把接口/机械标成冻结。

---

## 4. 仍存在的 P1 / 装配风险

| 项 | 现状 | 影响 |
|---|---|---|
| 3 条 NPTH courtyard error | J3 NPTH 在 U1 下；SW1 NPTH 在 J2 下 | 无铜/无焊，但需 3D 确认 body clearance 或书面 waiver |
| fiducial | 两面 0 个 | 双面 SMT 贴装对位风险 |
| 测试点 | 0/36 网络 | 首件调试需飞线 |
| 丝印 | 37/37 位号隐藏，无板名/版本/开关标注 | 装配/维修辨识差 |
| 安装孔 | 无 | 外壳固定方案未定 |
| J3 边距 | courtyard 距板边 0.18mm | SMT-only 座 + 分板/面板化风险 |
| J1/SW2/SW3/U2/U3 边距 | 0.3 / 0.05 / 0.1mm | 侧按开关属功能需要；U2/U3 贴边需 panelization 复核 |
| 去耦 | U3 C1 6.16mm、C3 8.94mm、C2 9.44mm；U2 C5 3.93mm、C8 6.66mm | U3 输入/输出高频去耦仍偏远；U2 电池端仍缺近端 bulk |
| LDO 热 | 0.54W 峰值，无专用散热过孔阵列证据；U3 在板边 | 持续 600mA 峰值可能过热；需限流/换 LDO/测温和加铜 |
| USB 差分 | 长度差 1.12mm 已改善，但 proximity 未显示 DP/DM 并排；两条均走 In2 | FS 可工作，但共模/EMI/参考平面不理想 |
| 内层信号 | CAM_D3/CAM_D4 在 In1 上相邻约 12.5mm；USB/EN/BAT 在 In2 | 4 层平面被信号切碎，回流/串扰风险 |
| SW1 库漂移 | `lib_footprint_mismatch` | 封装库/PCB 不同步，后续更新可能改坏几何 |
| BOM 哈希 | `project.json release.bom_sha256` 仍是旧 `9816…`；实际 BOM 是 `bf1e…` | 发布记录与 BOM 不一致，必须更新 |

---

## 5. 判定与下一步

| 项目 | 判定 |
|---|---|
| P0-1 旧 J3 PTH 压 U1 | ✅ 闭环（SMT-only，0 PTH，坏样本反证） |
| P0-2 2 层 0.09mm vs JLC | ✅ fab capability 闭环（4 层 0.09 允许） |
| P0-5 parity/断言 | ⚠️ 大部分闭环（64 = 37 LCSC + 27 NC；SW1 库漂移仍 warning） |
| P0-3 电源压降/平面 | ❌ 未闭环（In1/In2 被切碎；BAT 0.1345Ω；VIN 无完整路径） |
| P0-4 机械/接口 | ❌ 待实物，未闭环 |
| 布线连通性 | ❌ **3 个 VIN_SYS 未连接** |
| 作为 S2 冻结基线 | **BLOCKED** |
| 进入 Gerber/CPL/打样 | **BLOCKED** |

**下一步顺序：**

1. **不要补丁式修 3 个 VIN_SYS**。按 `docs/13` 的方向 A 重排电源链（J4/SW1/U3/C1/C3/R14 集中），并把 In1/In2 保持为完整 GND/VIN_SYS 平面；所有信号走 F/B。若 25×25 放不下，评估 6 层或略加大板框。
2. 重排后按实际路径重算 BAT/VIN 压降，调整 3.65V/3.55V 阈值或加宽 BAT；U3 加热铜/过孔并限定持续电流。
3. 关闭 3 条 NPTH courtyard error：移动/换件，或用 3D 截面证据做书面 waiver；不要静默降级。
4. 先拿到摄像头模组/线序、J1/J2/J4 机械叠图、SW1 实物孔径/机械脚通断，再谈接口冻结。
5. 补 fiducial/测试点/版本丝印/安装孔方案；修正 `project.json` 的 BOM 哈希；37 个 LCSC 字段补齐或写进正式 waiver；同步 SW1 库。
6. 重跑含 parity 的 DRC + 断言；目标必须是 **0 unconnected + 明确的 0 error/waiver 清单**，而不是“Freerouting 0 unrouted”。

---

## 6. 证据文件

- `audit/live/drc_r7_audit.rpt`（本轮现场 DRC，含 parity）
- `audit/live/analyze_pcb_r7.json`（4 层结构、内层走线、zone 填充、net length、去耦）
- `audit/live_drc_s10_final.rpt`（团队 DRC，6 error/66 warning）
- `audit/verify_pcb_s10.py` / `audit/verify_pcb_s10_output.txt`（21/22 PASS）
- `audit/ir_drop_s10.py`（当前 0.5mΩ 估算；其 15×15mm 整平面假设不成立）
- `docs/13_第七轮S10整改与未闭环报告_2026-11-23.md`
- `docs/ICD.md`（已修正天线描述；摄像头/连接器仍待实物）
- `MiniCam2.kicad_pcb` / `MiniCam2.kicad_pro` / `BOM_JLC_V1.csv`