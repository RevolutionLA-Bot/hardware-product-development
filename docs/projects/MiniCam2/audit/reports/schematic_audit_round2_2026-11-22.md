# MiniCam2 第二轮审核报告（BOM + 原理图阶段，2026-11-22）

## 结论

**仍不通过，不能进入布局。**

- 上一轮 S0-1（USB 直充电池）**已真实修复**：网表里 `BAT → SW1 → BAT_SW → D5 → VIN_SYS`，D5 反向阻断，USB 5V 不再能回到电池。
- 但本轮新增/遗留 4 个 S0：**CAM_D4 接到 GPIO45 strapping 脚**、**SW1 的 BOM/封装仍是 50mA 轻触开关**、**D5 压降吃掉 LDO 余量**、**ICD 引脚表与网表不一致**。
- ERC 仍是 0 电气 error / 280 warning；这只证明连通性，不证明可用。
- 当前没有 PCB，DRC/布局/制造包不在本轮范围；但这些问题必须在布局前改完。

---

## 一、现场证据

```bash
kicad-cli sch erc -o audit/live/erc_latest.rpt MiniCam2.kicad_sch
kicad-cli sch export netlist -o audit/live/minicam2_latest.net MiniCam2.kicad_sch
```

- ERC：**0 error / 280 warning**（205 off-grid、39 lib_symbol、36 footprint_link）。
- 网表：**61 个网络**；现场导出与仓库 `minicam2.net` 逐网络连通关系**完全一致**。
- 器件：36 个位号；`BOM_JLC_V1.csv` 36 行、19 个唯一立创料号、36/36 位号与 `design.json` 一致。
- 分析器：30 findings，2 error（MPN/datasheet 覆盖）0 warning；USB TVS 检查已通过。

### 上一轮问题状态

| 上轮问题 | 状态 | 证据 |
|---|---|---|
| S0-1 USB 直充电池 | ✅ 已修复 | `BAT` 只连 `SW1.2`，`BAT_SW` 只连 `D5.2`；`VIN_SYS` 连 `D5.1`（阴极），无 `VIN_SYS→BAT` 直通 |
| S0-2 SW1 选型 | ❌ 未闭环 | BOM 仍是 `Button_Switch_SMD:SW_SPST_B3U-1000P`，MPN 却写 `MSK12C02` |
| S0-3 关键封装 | ⚠ 部分闭环 | MINI-1U/AFC01 文件已建；但无 `fp-lib-table`，ERC 仍报 36 条 footprint link |
| S0-4 电池/R1 | ✅ 基本闭环 | 120mAh 带保护板；R1=10k；BAT 端 C8=10uF、C9=100nF |
| S0-5 板尺寸 | ⚠ 决策冲突 | project.json D12=25×25 双面/11mm；docs/05 仍写 25×25×9mm；docs/06 又说 25×25×9 不可行 |

---

## 二、S0 阻断项

### S0-A（新）CAM_D4 接在 GPIO45 strapping 脚，且摄像头默认上电

**证据**

- 现场网表：`CAM_D4` = `J1.14` + `U1.41`；U1 pin41 = **GPIO45**（`gen_schematic.py:173` 注释还写着“非 strapping”）。
- Espressif 明确：ESP32-S3 strapping 脚是 **GPIO0 / GPIO3 / GPIO45 / GPIO46**；GPIO45 在复位时决定 **VDD_SPI 电压**。
- R12 把 `CAM_PWDN` 下拉、R13 把 `CAM_RESET` 上拉（`gen_schematic.py:209-210`）：
  - OV2640 常见极性：PWDN 高=掉电，RESET 低=复位；
  - 下拉 PWDN + 上拉 RESET = **上电即让摄像头工作**，数据线可能在复位窗口驱动 GPIO45。
- 结果：摄像头 D4 可能在启动瞬间改变 VDD_SPI 配置，导致 Flash/PSRAM 起不来、启动不稳定或无法下载。

**修复**

- 把 `CAM_D4` 移到非 strapping 脚（可用的如 GPIO33/34/39/40，具体按模组可用性选）；或
- 把默认态改成“摄像头关闭”：PWDN 上拉、RESET 下拉，固件启动后再释放；两者最好同时做。
- 修改后必须重跑网表断言：**所有摄像头/SD 信号不得落在 GPIO0/3/45/46**。

### S0-B SW1 仍是 50mA 轻触开关，BOM/封装/MPN 三者不一致

**证据**

- `BOM_JLC_V1.csv:9`：
  `SW1,PWR_SW,Button_Switch_SMD:SW_SPST_B3U-1000P,C431540,EXT,MSK12C02,Kanghou`
- B3U-1000P 是 **2 脚 SPST-NO 轻触开关，触点 50mA/12V**；MSK12C02 是 **7 脚 SPDT 滑动开关**，常见规格 0.3A/4V 或 0.5A/12V（不同批次有差异）。
- ICD 写“MSK12C02 ≥1A”，但所选 C431540 的公开规格并不支持 1A；封装也仍是 B3U 的 2 脚。
- 这是“料号、封装、MPN 三者不一致”，不是“布局阶段再换封装”就能带过的 BOM 错误。

**修复**

- 先定真实开关型号和额定电流（系统峰值至少按 0.5A，建议 ≥1A 余量）。
- 在生成器里换真实符号/封装（7 脚或所选封装），BOM/ICD 用同一个料号。
- 如果坚持用 2 脚开关，必须选 2 脚 latching 且额定电流足够的型号，不能拿 B3U。

### S0-C D5 压降把 LDO 余量吃光，电池后段无法稳压

**证据**

- 电池供电路径：`BAT → SW1 → BAT_SW → D5(1N5819W) → VIN_SYS → AP2112K → 3V3`。
- 1N5819W 在 100–300mA 下典型压降约 0.25–0.4V。
- AP2112K-3.3 在 300mA 下典型 dropout 约 125mV（600mA 约 250mV）。
- 最低可稳压电池电压约：`3.3 + 0.125 + 0.3 ≈ 3.73V`。
- 120mAh 电池标称 3.7V；也就是说电池从 4.2V 放到约 3.73V 后，3.3V 就开始跌落，**大部分容量用不上**，25–45 分钟续航会明显缩水，SD 写入也可能提前不稳。

**修复（三选一）**

1. 用理想二极管/PMOS 反灌阻断替代 D5（压降可降到几十 mV）。
2. 改回 buck-boost（如上次 MiniCam 的 TPS63031），彻底解决低压段。
3. 如果不需要“USB 插入时系统运行”，删掉 D2 和 D5，系统只从电池经开关供电；USB 只给 TP4057 充电，路径最短、压降最小。

### S0-D ICD 引脚表与网表不一致，SSOT 实际已分裂

**证据（现场网表真实映射）**

| 信号 | U1 脚 | GPIO |
|---|---:|---|
| CAM_D0 | 5 | GPIO1 |
| CAM_D1 | 6 | GPIO2 |
| CAM_D2 | 25 | GPIO21 |
| CAM_D3 | 34 | GPIO38 |
| CAM_D4 | 41 | **GPIO45** |
| CAM_D5 | 10 | GPIO6 |
| CAM_D6 | 11 | GPIO7 |
| CAM_D7 | 12 | GPIO8 |
| CAM_XCLK | 13 | GPIO9 |
| CAM_PCLK | 14 | GPIO10 |
| CAM_VSYNC | 15 | GPIO11 |
| CAM_HREF | 16 | GPIO12 |
| CAM_SDA | 17 | GPIO13 |
| CAM_SCL | 18 | GPIO14 |
| SD_CS | 19 | GPIO15 |
| SD_MOSI | 20 | GPIO16 |
| SD_MISO | 21 | GPIO17 |
| SD_CLK | 27 | GPIO47 |
| CAM_PWDN | 37 | GPIO41 |
| CAM_RESET | 38 | GPIO42 |

但 `docs/ICD.md:32` 写的是：

- `D0-D7 = GPIO1,2,6,7,8,9,10,11`（错，且把 XCLK/PCLK 混进数据线）
- `XCLK/PCLK/VSYNC/HREF = GPIO12,13,14,15`（错，实际 9,10,11,12）
- `SDA/SCL = GPIO16,17`（错，实际 13,14）
- 同段又写 `CAM_D2/D3/D4 = GPIO21,38,45`，与上一行自相矛盾。

同时 ICD 还有过期内容：

- 板尺寸/电池仍写“未定”，但 `project.json` 已定 D12/D7；
- `R1=2k ≈400mA`，实际已改 10k；
- 写“MINI-1U/AFC01 封装待补”，实际文件已建。

**后果**：固件团队按 ICD 接线会直接错；后续 agent 也会读到错版本。SSOT 只在名义上存在。

**修复**

- 以现场网表为准重新生成 ICD 引脚表；把 `project.json` 的 decisions/risks 状态同步。
- 加一条自动断言：ICD 引脚表 vs 网表逐项比对，不一致就 FAIL。
- 确认 `CAM_D4` 改到非 strapping 后，ICD/BOM/生成器同时更新。

---

## 三、S1 重要问题

1. **U3 的 BOM 厂商不一致**：`BOM_JLC_V1.csv:4` 写 `AP2112K-3.3TRG1 / Diodes Inc`，但立创 C23380830 页面是 **TECH PUBLIC** 的 AP2112K-3.3TRG1；若要 Diodes 原厂，常见条目是 C51118。必须二选一并改 BOM/MPN。
2. **J2/J4 是“封装品牌 ≠ MPN 品牌”**：J2 用 Hirose DM3D-SF 封装，MPN 写 LCK；J4 用 JST GH 封装，MPN 写 HCTL。若是 drop-in 兼容件，需给出兼容性证据；否则换回对应原厂料。
3. **BOM 的 MPN 没有进原理图**：BOM CSV 里 36/36 有 MPN，但分析器从原理图读到 0/36，sourcing gate 仍会报错。建议把 MPN 写进符号属性，或明确 BOM CSV 为唯一料号源并让工具读它。
4. **36 条 footprint link 警告**：MINI-1U/AFC01 文件虽已建，但项目没有 `fp-lib-table`，KiCad 仍无法解析。布局前必须加项目库表，并确认 `ERC` 的 footprint 警告消失。
5. **USB 插入即给系统供电**：D2 让 `VBUS→VIN_SYS` 常通；开关断开时插 USB，系统仍会启动，这与 ICD“USB 只充电”不一致。要么接受“USB 可独立运行”，要么删 D2/加负载开关。
6. **LDO 热预算**：USB 4.6V→3.3V、245mA 约 0.32W；加摄像头/SD 动态负载后需核算 SOT-23-5 温升，布局要给 U3 铺铜。
7. **EN RC 100nF**：约 1ms，低于 Espressif 常见 10k+1uF 建议；电池热插拔/慢上电时可能复位不可靠，建议复核。
8. **AFC01 封装描述仍是 Hirose FH12**：需确认这是 AFC01 的可替代 land pattern，不是“名字改了、几何没改”。
9. **摄像头 24P 实物线序仍未锁定**：仍沿用上次契约，模组型号未定；到货必须逐脚通断验货。
10. **文档/决策冲突**：`docs/05` 25×25×9mm、`docs/06` 25×25×9 不可行、`docs/07`/`project.json` 25×25 双面 11mm；先冻结一套，再同步所有文档。

---

## 四、本轮确认已修好的部分

- **USB 直充路径已消除**：`VIN_SYS` 不能经 SW1/D5 回到 `BAT`；D5 方向正确。
- **电池参数已落地**：120mAh 带保护板；R1=10k；BAT 端 10uF+100nF。
- **VBUS TVS 已加**：D6 接 VBUS/GND；分析器 USB compliance 5 pass / 0 fail。
- **MINI-1U/AFC01 封装文件已建**：MINI-1U 73 焊盘（65 唯一编号）、AFC01 26 焊盘。
- **BOM 位号一致**：36 行 = 36 位号；现场网表 61 网络与交付网表逐网络一致。
- **ERC 0 电气 error**：连通性层面没有未连/短路/电源脚未驱动。

---

## 五、复审门槛

1. `CAM_D4` 移出 GPIO45；PWDN/RESET 默认态改为“摄像头关闭”或给出等效证据。
2. SW1 换成真实 latching、额定电流足够的型号；符号/封装/BOM/ICD 一致。
3. D5 改为理想二极管/PMOS、buck-boost，或改成“USB 只充电”的无 D2/D5 拓扑。
4. ICD 引脚表按现场网表重写；project.json 文档状态同步。
5. U3/J2/J4 的 MPN/厂商/封装三者核对；BOM 的 MPN 能进入自动检查。
6. 加 `fp-lib-table`，让 36 条 footprint link 警告归零或可解释。
7. 重新跑 ERC + 网表 + 分析器，再提交。

当前可以继续做 BOM 料号核对和原理图修改，**不建议开始布局**。

## 审核产物

- `audit/live/erc_latest.rpt`
- `audit/live/minicam2_latest.net`
- `audit/live/analyze_latest.json`
- `audit/reports/gates-20261122-154739.md`