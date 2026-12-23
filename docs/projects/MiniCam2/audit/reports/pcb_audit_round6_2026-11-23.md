# MiniCam2 PCB 布线审核（第六轮 / S2）

日期：2026-11-23  
审核对象：`MiniCam2.kicad_pcb`（SHA-256 `663a81c58925565971a11f3340b5febcf8a11c881a91a90a0d10aa0d89bbdb11`）  
审核阶段：PCB 布局布线（S2），不含 Gerber/CPL/3D 外壳/固件/实物

## 结论

**布线“连通”已做到，但布局不能冻结、不能下单。**

- 通过：25.00×25.00mm 板框、37 个封装、974 段走线、61 个过孔、2 面 GND 铺铜、**0 个未连接**；37 个真实网络与冻结网表逐节点一致；BOM/design.json/PCB 位号 37/37 一致。
- 阻断：存在 **1 个 DRC 抓不到的同网络通孔/焊盘重叠**、**2 层板 0.09mm 线宽/间距低于 JLC 2 层标准**、**电源路径 IR 压降吃掉低压关机余量**，以及摄像头接口/连接器机械契约未闭环。当前板不能进入制造包。

> 团队报告中的“0 error / 6 warning”是**未启用 `--schematic-parity`、且把若干规则降为 warning**后的结果；不能作为“可冻结”的完整证据。现场重跑见下文。

---

## 1. 现场证据

| 检查 | 结果 | 证据 |
|---|---|---|
| 布线完整性 | 974 段 / 61 过孔 / 0 未连接 / 37 网络全通 | `audit/live/analyze_pcb_r6.json` |
| 板框/层数 | 25.00×25.00mm，2 层，1.6mm | 同上 `board_outline` / `statistics` |
| 线宽 | **974/974 段全部 0.09mm** | 同上 `tracks.width_distribution` |
| 最小间距 | 0.0902mm | 同上 `dfm_summary` |
| 过孔 | 0.6/0.3mm，环宽 0.15mm，61 个 | 同上 `vias` |
| DRC（含 parity） | **6 条 DRC + 0 未连接 + 69 条 Footprint/parity** | `audit/live/drc_r6_audit.rpt` |
| 无 parity 的团队 DRC | 0 error / 6 warning / 0 unconnected | `audit/final_drc_r1.rpt` |
| PCB 分析器 | 30 条（7 error / 23 warning），含 DFM-001 / PM-002 | `audit/live/analyze_pcb_r6.txt` |
| 位号一致性 | BOM 37 / design 37 / PCB 37，MPN/LCSC 无差异 | 本报告第 6 节 |

现场 DRC 命令：

```bash
kicad-cli pcb drc -o audit/live/drc_r6_audit.rpt --format report \
  --severity-all --schematic-parity --refill-zones MiniCam2.kicad_pcb
```

结果：`6 条 DRC 违规、0 未连接、69 条原理图一致性/Footprint 错误`。所有条目均带 `Local override; warning`，即严重级别被工程规则降为 warning；团队报告只引用了“0 error”，没有披露这 69 条。

---

## 2. P0 阻断项

### P0-1  J3 的 PTH 屏蔽脚与 U1 中心 GND 焊盘物理重叠（DRC 静默）

这是本轮最严重的隐藏缺陷，也是“0 error”不能证明可装配的直接反例。

坐标与尺寸（从 PCB 文件解析）：

| 对象 | 中心 | 焊盘 | 钻孔 |
|---|---|---|---|
| U1 pad `61`（GND） | (109.85, 108.30) | 1.2×1.2mm | — |
| U1 pad `61`（GND） | (109.85, 106.65) | 1.2×1.2mm | — |
| J3 pad `S1`（GND） | (109.82, 107.35) | 1.0×1.6mm | 0.6×1.2mm 椭圆 |

J3 的 S1 通孔与两个 U1 中心 GND 焊盘重叠：分别约 **1.0×0.45mm** 与 **1.0×0.70mm**；钻孔本身也切进两块 U1 焊盘。证据图：[overlap_u1_j3_r6.png](../live/overlap_u1_j3_r6.png)。

为什么 DRC 不报：J3 S1 与 U1 pad61 都是 GND，同网络铜皮重叠被 KiCad 视为合法；`pth_inside_courtyard` 只以 warning 报“孔在 U1 courtyard 内”，团队在 `docs/12` 第 62–64 行把这类 warning 解释为“双面贴装的预期形态”。但这不是单纯的 courtyard 交叠：

- U1 在 F 面，J3 在 B 面；J3 的 PTH 焊盘在 **F.Cu 也有环形焊盘**（`*.Cu`），正好压在 U1 的中心 GND 焊盘上。
- U1 的中心 GND 焊盘需要贴装/焊接；钻孔穿过焊盘会导致锡膏流失、焊盘有效面积减小，B 面焊接时还可能向 F 面冒锡，顶起模块或造成局部虚焊。
- 这不是靠“同网络所以电气没短路”可以接受的；它是装配/可靠性缺陷。

DRC 原始记录中对应的两条 warning：

```text
[pth_inside_courtyard] @(109.8200, 107.3500): PTH pad S1 [GND] of J3
                       @(111.5000, 108.3000): Footprint U1
[pth_inside_courtyard] @(109.8200, 103.1700): PTH pad S1 [GND] of J3
```

现有布局没有空间通过简单平移 U1 解决：U1 courtyard 15.85×16.0mm，J3 courtyard 10.64×9.42mm；在 25×25 内，U1 右移会出板，下移会与 F 面 J4 电池座冲突，左/上移仍覆盖 J3 通孔。可选方案只有：

1. **移动 J3 到不压 U1 的板边/角落**（会牵动 USB-C、J1、J4、J2 的整体布局）；
2. **换用无 PTH 屏蔽脚的 SMT-only USB-C**（需重新验证机械保持力与封装）；
3. **加大板框**（25×25 对当前器件组合已过约束）。

在这三条中选一条并重跑 3D/DRC 之前，PCB 不能冻结。

### P0-2  2 层板 0.09mm 线宽/间距低于 JLC 2 层标准

本机 JLC 能力表明确区分：

- 1–2 层标准：线宽/间距 **0.127mm (5mil)**（`C:\Users\LA-GPT\.agents\skills\jlcpcb\SKILL.md` 第 86–87 行）；
- 4+ 层：线宽/间距 0.09mm（同文件第 100–101 行）。

当前板是 **2 层**，但 974/974 段走线全部 0.09mm，最小间距 0.0902mm；工程规则把 `min_track_width` / `min_clearance` 也设成 0.09mm。team 的决策 D34 写得很直白：

> “25×25 高密度下 0.10mm 规则仍剩 2 未连接；0.09mm 满足断言且现场 DRC 0 error。”

这等于**把判据降到布线结果，而不是把布线做到制程能力**。`audit/verify_pcb.py` 第 67 行也把 `minw >= 0.09` 写成 PASS 条件，属于自证型断言。

后果：

- 按 JLC 2 层标准，当前 Gerber 会被判 0.09mm 线宽/间距超能力；团队在 `docs/12` 第 97 行仍把“0.09mm 的 JLC 制程能力确认”列为遗留项，说明冻结时并未确认。
- 即使某家 2 层厂能接受 3.5mil，也属于高成本/低良率档，不应作为默认量产基线。

可行路径：

- **A. 改 4 层**：JLC 4 层允许 0.09/0.09；可保留现有走线，增加内层 GND/电源平面，顺带解决地回流、电源压降和 LDO 散热。25×25 小板 4 层打样成本增加有限，是当前密度下更稳的方案。
- **B. 坚持 2 层**：按 ≥0.127mm 重布，电源网络单独加宽/铺铜；但团队已实测 0.10mm 剩 2 根未连接，0.127mm 很可能布不通，需重新评估板框/器件。

在选定工艺并重跑 DRC（按 fab 规则）之前，不能出制造包。

### P0-3  电源路径 IR 压降吃掉 3.65V 低压关机余量

当前 BAT/VIN_SYS 全部 0.09mm。按 PCB 走线图计算主路径（1oz 铜、25°C，R=ρL/(w·t)）：

| 路径 | 主路径长度 | 电阻 | 245mA 压降 | 600mA 压降 |
|---|---:|---:|---:|---:|
| J4 BAT → SW1 pin2 | 39.24mm | 0.214Ω | 52.5mV | 128.6mV |
| SW1 pin1 → U3 VIN | 44.42mm | 0.243Ω | 59.4mV | 145.5mV |
| 合计电池→LDO | 83.66mm | **0.457Ω** | **111.9mV** | **274.1mV** |

（3V3 主路径 U3→U1 约 12.70mm、0.069Ω，600mA 约 41.6mV；到 SD/摄像头的分支更长。）

这与 ICD 的低压策略冲突：

- ICD 第 101 行：AP2112K 600mA dropout 约 250mV，最低稳压电池约 3.55V；BAT_ADC 在 **3.65V** 停录，留 0.1V 余量。
- 但 3.65V 是 VIN_SYS 侧采样；电池到 LDO 的 0.457Ω 在 245mA 已经吃掉 0.112V，LDO 输入约 3.54V，已经贴近/低于 3.55V 最低稳压点；600mA 峰值时只剩 3.38V，LDO 必然跌出稳压。
- 电池内阻、开关接触电阻、温升还会叠加，实际更差。

后果：低电量时可能在固件触发 3.65V 停录前先 Brown-out/复位，SD 写入可能损坏文件。这不是“首件再测”的问题，是当前线宽与阈值组合的确定性问题。

修复方向：

- 把 BAT/VIN_SYS/3V3 主路径加宽到 ≥0.3–0.5mm 或直接铺铜/内层电源平面；
- 重新按“电池→开关→LDO”实际压降核算低压阈值，必要时把停录阈值提高到 3.7–3.75V，或换更低 dropout 的 LDO/buck；
- 在首件上同时测 VIN_SYS、3V3、BAT 三点在峰值负载下的波形，而不是只测电池电压。

### P0-4  摄像头/连接器机械契约未闭环，不能冻结接口

ICD 自己已经写明这些是待证项，但 `project.json` 仍把相关需求标成 `design_closed`，存在 SSOT 矛盾：

- **摄像头模组型号未定、24P 线序未验货**：ICD 第 106 行“本次模组型号未定；到货必须按线序报告通断验货后才能冻结接口”；`project.json` D4 却写“上次 24/24 已验证”，R1 标 `design_closed`。J1 的 3V3/GND/PWDN/RESET/XCLK/D0–D7 映射如果和目标模组不一致，板子直接报废。
- **J1/J2/J4 drop-in 未证**：ICD 第 107 行明确“J2（LCK vs Hirose 封装）、J4（HCTL vs JST 封装）、J1（AFC01 vs FH12 派生 land pattern）尚无机械叠图/实物测量证据”。这些是连接器封装能否装配的前提，不是“后续制造包再说”的项。
- **SW1 机械假设未证**：ICD 第 87 行：NPTH 孔径 1.0mm 是假设、pad4–7 是否可接地未用万用表确认。SW1 是自定义 7 焊盘封装，孔径/机械脚错 0.2mm 就可能装不进或翘起。
- **无安装孔 / 无 3D 机械契约**：37 个封装里没有 `H*`/MountingHole；全板只有 4 个 NPTH（SW1×2、J3×2）。当前没有板到外壳的固定方案（edge clamp 还是螺钉孔未定）。3D 后补时如果发现需要螺钉孔，25×25 已无空间，必然再改板。

结论：**S0 供应/机械契约没有闭环，S2 布局不应冻结。** 至少先拿到摄像头模组实物/线序报告、J1/J2/J4 机械叠图、SW1 实物孔径与机械脚通断，再决定板框和连接器。

### P0-5  SSOT/parity 不干净，“0 error”口径不成立

现场 `--schematic-parity` 的 69 条分类：

| 类别 | 数量 | 性质 | 处置 |
|---|---:|---|---|
| `footprint_symbol_field_mismatch` 缺 `LCSC` | 37 | 所有 PCB 封装缺 LCSC 字段 | 生成器补字段，或明确 BOM 只从 design.json 出 |
| `net_conflict` 的 27 个 `unconnected-(...)` | 27 | 原理图 NC 脚在 PCB 无网络 | 电气等价；但需在 SSOT 中显式登记/生成 no-connect 表示 |
| J3 S1 焊盘“原理图无对应引脚” | 4 | 符号只有 `SH`，封装是 4×`S1` | 建议符号增加 S1–S4 四个屏蔽脚（全 GND），不要长期靠 alias |
| J3 `SH` 引脚无焊盘 | 1 | 同上 | 同上 |
| SW1 库封装不匹配 | 1（在 6 条 DRC 中） | PCB 里 SW1 本体轮廓被放到 F.Fab，库是 F.SilkS | 用库副本更新 PCB 封装，或反向更新库并记录 |

另外 6 条 DRC warning：

- 3× `npth_inside_courtyard` + 2× `pth_inside_courtyard`：其中 2 条就是 P0-1 的 J3 PTH/U1；其余是 SW1 NPTH/J2 的对面交叠。不能一律按“预期”放行，至少 P0-1 必须修。
- 1× `lib_footprint_mismatch`：SW1 封装漂移，属真实库不同步。

团队 `audit/verify_pcb.py` 的做法进一步掩盖了问题：

- 第 39 行 `PAD_ALIAS = {('J3','SH'):'S1'}`：把 J3 的符号/封装不一致当成永久 alias；
- 第 67 行把 `minw >= 0.09` 作为 PASS；
- 第 74 行专门断言“J3.SH 别名 S1 焊盘接地”；
- 第 85 行只读 **没有 parity** 的 `audit/final_drc_r1.rpt`。

18/18 PASS 证明的是“在这套自定义判据下通过”，不是“KiCad 原生 SSOT + fab 规则下通过”。这正是我们在 skill 里反复强调的自证型检查。

---

## 3. P1 质量问题（不一定是冻结阻断，但会影响产品成功率）

### 3.1 GND  stitching 只有 1 个过孔

- GND 网络过孔数：**1**（`analyze_pcb_r6.json` `net_lengths`）。
- F.Cu GND 铺铜 203.4mm²（填充率 35.3%），B.Cu 281.7mm²（49.0%）；两面 GND 主要靠 J3 的 4 个 S1 PTH 相连，且都在同一角落。
- 结果：U1 中心 GND、摄像头/SD 回流路径的层间连接很弱；2 层板尤其需要大量 stitching。

建议：沿板边、U1 四周、J1/J2/J3 附近加 **20–30 个 GND stitching vias**；U3 附近加 4–6 个散热/接地过孔。若改 4 层，内层完整 GND 平面会显著改善。

### 3.2 关键去耦电容距离过远

`analyze_pcb_r6.json` `decoupling_proximity`：

- U2（TP4057）：C5 1uF 距 **9.89mm**，C8 10uF 距 **6.86mm**；充电器输入/电池端都缺本地电容。
- U3（AP2112K）：输入 C1 10uF 距 **6.16mm**、C3 100nF 距 **9.19mm**；输出 C2 100nF 0.46mm、C4/C7 3.4–3.7mm 尚可，但输入端偏远。
- J2 microSD 的 3V3 最近去耦电容约 **10.6mm**；SD 写入瞬态没有本地 bulk cap。
- J1 摄像头 3V3 有 C9 100nF 约 3.75mm，尚可；但只有 100nF，建议加 1uF。

建议：在 U2 的 VBUS/BAT 引脚旁各放 1uF/10uF，U3 输入旁放 1uF+100nF，J2 VDD 旁放 1uF/10uF；这些在 25×25 上很挤，进一步说明需要重新布局/4 层。

### 3.3 LDO 热设计没有落地

ICD 第 98–100 行：600mA 峰值 `(4.2−3.3)×0.6≈0.54W`，SOT-23-5 θJA 200–250°C/W，可能 >100°C 温升；措施写的是“U3 输入输出铺铜加大、加散热过孔”。但当前：

- 全板 GND 过孔只有 1 个，U3 附近没有散热过孔阵列；
- U3 在板边，courtyard 距板边 0.1mm，可铺铜面积有限；
- AP2112K 额定 600mA，而 ICD 自己估算峰值 600mA，没有电流余量。

建议：先按“持续 ≤300mA”冻结固件功耗策略，或换 1A LDO/带散热焊盘封装/buck；同时在 U3 周围加铜和过孔，首件必须测温升。

### 3.4 USB D+/D− 没有按差分对布

- USB_DP：19.43mm，3 个过孔；USB_DM：31.79mm，1 个过孔；长度差 **12.36mm**。
- 分析器的 `trace_proximity` 里 **没有 USB_DP/USB_DM 这一对**，说明两条线没有并排走。
- ESP32-S3 是全速 USB（12Mbps），长度差本身未必导致枚举失败；但共模/EMI/ESD 余量差，且这是产品级 USB 口，不是板内调试线。

建议：按差分对重布（等长、并排、尽量少过孔），至少把 12mm 的差和 3/1 过孔不对称消掉；若只做 FS，可在报告中明确接受，但仍不建议保留这种形态。

### 3.5 装配/可测试性缺口

- **0 个 fiducial**（两面都有 SMD，B 面 17 件、F 面 20 件；`FD-001` error/warning）。
- **0 个测试点**（`TE-001` warning；ICD 第 108 行自己建议加 3V3/BAT/VIN_SYS/GND/EN/UART 测试点，实际没有）。
- **37/37 位号在丝印上全部隐藏**；无板名、无版本号、无开关/连接器功能标注（`silkscreen_completeness=20%`）。
- **无安装孔**（见 P0-4）。
- J3 的 4 个 S1 是 PTH 屏蔽脚（无 paste），JLC 标准 SMT 流程不会自动焊；必须明确波峰/选择性焊/手工焊工艺，否则 USB-C 机械保持力不足。

这些不一定都要在 S2 解决，但必须在 S4 制造包前关闭；目前团队把它们留到“后面”，同时又宣布 PCB 冻结，顺序不对。

### 3.6 板边器件与面板化

- J1 距板边 0.3mm、SW2/SW3 courtyard 距边 0.05mm、U2/U3 courtyard 距边 0.1mm（PM-002）。
- SW2/SW3 是侧按开关，贴边是功能需要；U2/U3 贴边则是密度所迫。
- 0.05–0.1mm 的 courtyard 贴边对 SMT/分板/外壳让位都不友好；必须在 panelization 时用 rails/tab 或调整布局。

### 3.7 信号完整性/串扰（非阻断，建议复核）

- CAM_D3：35.25mm、7 个过孔；同组 CAM_D1 仅 8.32mm，数据线长度/过孔数差异大。
- `trace_proximity` 中 CAM_RESET↔SD_CS 约 10mm、BOOT↔CAM_SCL 约 5mm、CAM_D0↔LED_A 约 5.5mm、BAT↔USB_DM 约 4mm。
- EN 网络 68.48mm / 3 过孔，属于长高阻复位线。
- 在 DVP 24MHz、SD SPI 中等速率下未必失效，但这是自动布线“连通优先”的典型结果；建议至少把 CAM_D3 的 7 个过孔和 EN 的长路径优化。

---

## 4. SSOT/文档矛盾

1. **MINI-1U 天线描述错误**  
   ICD 第 12 行、`project.json` R5/D1（第 74、84 行）称“MINI-1U 无 U.FL 天线座，无天线净空要求”。ESP32-S3-MINI-1U 数据手册（`datasheets/U1_ESP32-S3-MINI-1U.pdf`）明确：  
   > “ESP32-S3-MINI-1U: External antenna via a connector”  
   不用 WiFi/BT 可以不接天线，但不能写成“没有天线座/无净空要求”。这会误导 3D 外壳和后续 RF 评估。
2. **摄像头线序状态矛盾**  
   ICD 第 106 行说模组未定、必须验货后才能冻结；`project.json` D4/R1 说上次已验证、`design_closed`。二者只能有一个是真的。
3. **project.json 仍是旧状态**  
   第 27 行 `audit.status` 结尾仍是“未布局”；第 5 行 `stage_name` 写“DRC 0 error/18/18”；这些与“S9-PCB布线冻结”不一致，且掩盖了 69 条 parity。
4. **docs/12 的口径过宽**  
   第 7 行“0 error / 6 warning / 0 unconnected”没有说明未启用 parity；第 62–64 行把 PTH 警告解释为“预期装配形态”，但 P0-1 证明其中一条不是；第 97 行又把 0.09mm 的 JLC 能力列为遗留项。也就是说，报告自己已经承认冻结条件未闭环。

---

## 5. 通过项（避免误伤）

这些是实测/解析通过的，不应在返工时破坏：

- 板框 25.00×25.00mm，37 个封装，974 段，61 过孔，2 面 GND 区，`routing_complete=true`，0 unconnected。
- 37 个真实网络与冻结网表逐节点一致；27 个 `unconnected-(...)` 是原理图 NC 标记，不是真实网络错连。
- BOM 37 行 / design.json 37 / PCB 37，位号、值、封装、LCSC、MPN 全部一致；BOM 首行是纯表头。
- SW1 v5 非对称焊盘 `-1.5/0/+3.0`、机械脚 `-3.1/+4.5`、2×NPTH、courtyard 8.4×4.4mm 与数据手册叠加误差 ≤0.07mm；这部分几何是对的（孔径 1.0mm 仍是假设）。
- J1/J2/J4 的机械脚已进符号并接 GND；J1 pin18/21–24 是 no-connect，没有被短接。
- 过孔 0.6/0.3、环宽 0.15mm，满足 JLC 2 层的最小过孔/环宽（0.45/0.2/0.125），不构成 DFM 阻断。
- 5 条 courtyard warning 中，SW1 NPTH/J2 的对面交叠从几何上看大概率是双面装配的正常形态；但 J3 PTH/U1 那两条不是，必须区分。

---

## 6. 返工顺序（建议）

1. **先解决 J3/U1 重叠**：移动 J3、换 SMT-only USB-C，或加大板框；重跑 3D 干涉 + DRC + parity。不要用“同网络”或“courtyard 交叠是预期”放行。
2. **定工艺/层数**：优先 4 层（0.09 允许、内层 GND/电源、解决 stitching/压降/散热）；若坚持 2 层，按 ≥0.127mm 重布并单独加宽电源。
3. **重算电源余量**：按实际 BAT→SW1→LDO 路径压降，调整 3.65V 停录阈值或换更低 dropout 器件；U3 加铜/过孔并限定持续电流。
4. **闭环接口契约**：摄像头模组实物/线序报告、J1/J2/J4 机械叠图、SW1 孔径/机械脚通断、安装孔/外壳固定方案。没有这些，不要把 R1/R4/R5 标成 `design_closed`。
5. **清 SSOT**：parity 69 条逐项关闭或书面 waiver；补 37 个 LCSC 字段；J3 符号增加 S1–S4 屏蔽脚；SW1 库/PCB 同步；修正 MINI-1U 天线描述和 project.json 状态。
6. **最后补制造/装配项**：GND stitching、去耦、USB 差分对、fiducial、测试点、版本丝印、J3 PTH 焊接工艺、panelization。

## 7. 判定

| 项目 | 判定 |
|---|---|
| 布线连通性 | **PASS**（0 unconnected，37 真实网络一致） |
| 作为 S2 布局冻结基线 | **BLOCKED** |
| 进入 Gerber/CPL/打样 | **BLOCKED** |
| 是否可宣称“可制造” | **否**；当前只有“数字层连通” |

**一句话：板子“通了”，但没有“能装、能焊、能稳定供电、能制造”。在 P0-1～P0-5 关闭前，不要冻结，也不要下单。**

---

## 8. 证据文件

- `audit/live/drc_r6_audit.rpt`（含 parity 的现场 DRC）
- `audit/live/analyze_pcb_r6.json` / `.txt`（结构、DFM、placement、去耦、net length）
- `audit/live/overlap_u1_j3_r6.png`（J3 S1 PTH 与 U1 GND 焊盘重叠图）
- `audit/live/pcb_top_r6.png` / `pcb_bottom_r6.png`（3D 视图；部分模型缺失，仅用于铜皮/布局参考）
- `audit/final_drc_r1.rpt`（团队无 parity 的 DRC）
- `audit/verify_pcb.py`（18 条自定义断言；第 39/67/74/85 行是口径问题）
- `docs/12_布局布线与DRC冻结报告_2026-11-23.md`
- `docs/ICD.md`
- `project.json`
- `C:\Users\LA-GPT\.agents\skills\jlcpcb\SKILL.md`（2 层 0.127mm / 4 层 0.09mm 能力表）