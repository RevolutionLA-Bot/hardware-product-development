# MiniCam2 原理图独立审核报告（2026-11-22）

## 结论

**不通过，不能进入布局/打样。**

- 电气连通性：现场重跑 ERC **0 error / 250 warning**；现场导出网表 30 个位号、60 个网络，与仓库内 `minicam2.net` 的连通关系完全一致。
- 但原理图存在 **S0 安全/功能阻断**：电源路径会绕过充电器直充电池、电源开关是 50mA 轻触开关、关键封装缺失、电池规格未定。
- 项目级还有 **22×18mm 目标不可行** 的既有结论（文档已记录），必须先把板尺寸/功能取舍拍板。

结论口径：**电气连线基本对，但这不是一张可以交给团队往下走的原理图。**

---

## 一、独立证据

### 1. ERC（现场重跑，不读旧报告）

命令：

```bash
kicad-cli sch erc -o audit/live/erc.rpt MiniCam2.kicad_sch
```

结果：

- 违规 250 条，其中 **error 0 条**；
- warning 分类：`endpoint_off_grid` 187、`lib_symbol_issues` 33、`footprint_link_issues` 30。

解释：

- 187 条 off-grid 是生成器把引脚标签放在非 2.54mm 网格上，属于可读性/规范问题，不直接影响电气。
- 33 条符号库、30 条封装库警告说明**库表没有配置完整**；其中包含关键封装无法解析，不能当作“无影响”。

### 2. 网表

- 现场导出：`audit/live/minicam2.net`
- 与仓库内 `minicam2.net` 按“网络名 → (位号, 引脚)”比对：**60/60 网络连通关系一致**。
- 器件数：30 个位号。

### 3. 独立分析器（kicad-happy）

`analyze_schematic.py` 结果：29 条 findings，其中 error 2、warning 1、info 26。

关键 error/warning：

- `SS-001`：BOM 的 MPN 覆盖率为 0/21（只有 LCSC C 号，没有厂商 MPN），无法完成“料号 = 封装 = 实物”的供应链闭环。
- `DS-001`：没有 datasheet 目录，器件规格无法被自动核对。
- `UC-002`：USB-C 的 VBUS 没有 TVS/ESD 保护。

---

## 二、S0 阻断项（必须改完再继续）

### S0-1 电源路径会绕过 TP4057 直充电池

**证据（网表/生成器）**

- `D2`：pin1 = K = `VIN_SYS`，pin2 = A = `VBUS` → 导通方向是 **VBUS → VIN_SYS**。
- `SW1`：pin1 = `VIN_SYS`，pin2 = `BAT`。
- `U2` TP4057 的 BAT pin3 与 `J4` 电池正极同属 `BAT` 网络。

因此开关闭合时存在：

```text
USB 5V → D2 → VIN_SYS → SW1 → BAT → 电池
```

**后果**

- USB 插入时，电池看到的不是 TP4057 的恒流/恒压输出，而是约 4.5–4.7V 的直通电压。
- TP4057 检测到 BAT 过压会停止充电，但**外部直通路径仍然存在**，电池可能被持续过压/大电流充电。
- 这不是“充电慢”的问题，是**电池安全**问题。

**修复方向（三选一）**

1. **最简、最稳**：删掉 D2，系统只从电池经开关供电；USB 只负责给 TP4057 充电。这样没有直通路径，但 USB 插入且开关断开时设备不运行。
2. **保留 USB 供电**：改用电荷泵/电源路径充电器（如 BQ24075/BQ25185 一类带 system output 的器件），不要再让电池与 USB 直接并到同一根 `VIN_SYS`。
3. **保留二极管 OR**：电池侧增加理想二极管/反灌阻断（BAT → VIN_SYS 只能出不能进），并配一个真正的负载开关；不能只靠机械开关直接并接。

### S0-2 SW1 不是电源开关，而是 50mA 轻触开关

**证据**

- `gen_schematic.py:112`：`SW1` 使用 `Switch:SW_Push`，封装 `Button_Switch_SMD:SW_SPST_B3U-1000P`，LCSC `C393937`。
- B3U-1000P 是 Omron 超小型轻触开关，触点额定 **50mA / 12V DC**，SPST-NO 瞬时闭合。
- 文档 `01_第一步_BOM定稿...` 的 BOM 表却写的是 `C431540 MSK12C02` **拨动开关**；设计与 BOM 已经漂移。

**后果**

- 作为电源开关：松手即断电，设备无法保持开机。
- 即使换成某种“按一下锁住”的结构，B3U 的 50mA 触点也远小于系统峰值电流（ESP32-S3 + 摄像头 + SD 可达数百 mA），会烧触点或接触不良。
- 这与用户“一个拨动开关”的要求直接冲突。

**修复**

- 选一个**latching、额定电流 ≥1A** 的电源开关（或 PMOS/负载开关 + 按键软锁存）。
- 开关位置、极性、额定电流写进 ICD；BOM 与原理图使用同一个料号。
- 若坚持用轻触按键，必须增加软锁存电路，不能把按键直接串在电池主回路。

### S0-3 关键封装缺失/不匹配，布局阶段无法开始

**证据**

- `U1` 的 footprint 是 `Espressif:ESP32-S3-MINI-1U`，但库里只有：
  - `_toolchain/libs/custom/Espressif.pretty/ESP32-S3-MINI-1.kicad_mod`
  - 没有 `ESP32-S3-MINI-1U.kicad_mod`
- 该 MINI-1 footprint 的 courtyard 约 **21.1mm 长**，对应 20.5mm 的 MINI-1；MINI-1U 是 15.4×15.4mm。直接用它会把 5mm 天线区带进来，和“更紧凑”目标冲突。
- `J1` 的 footprint 是 `Connector_FFC-FPC:AFC01-S24FCC-00_...`，但库里没有这个 footprint；只有一个独立的 `afc01_footprint.txt`，且其描述写的是 **Hirose FH12-24S-0.5SH**，不是 AFC01。
- ERC 的 30 条 `footprint_link_issues` 与这些缺失/不匹配一致。

**后果**

- PCB 阶段无法正确放置 U1/J1；强行布局会出现封装错、焊盘错、装配错。
- MINI-1 footprint 的 20.5mm 本体直接破坏紧凑目标。

**修复**

- 从 Espressif 官方 DXF/STEP 或官方 KiCad 库补齐 `ESP32-S3-MINI-1U` footprint，核对 65 个焊盘、EPAD、 courtyard。
- 把 `afc01_footprint.txt` 整理成项目 `.pretty` 库中的正式 `.kicad_mod`，清除库内 net 名称，核对：
  - 24 个触点 0.5mm 间距；
  - 两个 MP 固定脚中心距；
  - 下接触/上接触方向与排线金手指朝向；
  - 与 C262276 实物图一致。
- USB-C 的 S1 屏蔽脚、microSD 的 10/11 脚、FPC 的 MP 脚目前不在符号里，进入 PCB 前必须明确接 GND 或按 datasheet 处理。

### S0-4 电池规格未定，充电电流/保护没有闭环

**证据**

- 文档 `00/01` 明确：锂电池“具体规格待定”。
- `R1 = 2k`，按 TP4057 datasheet 表：**400mA** 充电电流。
- 没有 BAT 端 10uF 电容（TP4057 datasheet 建议 VIN 1uF、BAT 10uF）。
- TP4057 只负责充电，不含放电欠压/过流保护；是否使用带 PCM 的保护板电池未写明。

**后果**

- 400mA 对 300mAh 级小电池是 1.3C，偏大；对 1000mAh 才是 0.4C。电池未定就不能冻结 R1。
- 没有放电保护时，低电量会过放；没有 BAT 电容，充电环路/热插拔瞬态可能不稳。
- SOT-23-6 在 400mA 下本身已处于 datasheet 提醒的散热边界。

**修复**

- 先锁定电池：容量、持续/峰值放电、是否带保护板、充电温度范围。
- 按电池规格重算 R1；优先 ≤0.5C，400mA 只在电池容量足够且热设计通过时使用。
- BAT 端加 10uF + 100nF，靠近 U2；必要时加 0.5–1Ω 输入耗散电阻或铺铜散热。
- 若电池不带保护板，增加欠压/过流保护或明确选用带 PCM 的电池。

### S0-5 22×18mm 目标仍不成立（项目级）

文档 `02` 已用 courtyard 实测：总占用约 913mm²，22×18mm 只有 396mm²；仅 microSD 座 + 主控就 474mm² > 396mm²。

这不是原理图错误，但它是**布局前的硬阻断**。在板尺寸/功能取舍未拍板前，团队不应该往下走。

可选方向：

- **A（推荐首版）**：放宽到约 36×36mm 或 40×30mm，保留全部功能，先验证产品闭环。
- **B**：保住小尺寸，砍掉 microSD 或 USB-C 等功能。
- **C**：换更小 SD 座/6P USB，目标约 30×30mm，但仍达不到 22×18。

---

## 三、S1 重要问题（不改也能画，但会在样机阶段咬人）

1. **TP4057 散热与 BAT 电容**：400mA + SOT-23-6 已接近 datasheet 的热限制；建议降流或加铜/输入电阻，并补 BAT 10uF。
2. **LDO 热预算**：AP2112K 从 USB 经 D2 后的约 4.6V 降到 3.3V，按 245mA 估算耗散约 0.32W；加摄像头/SD 动态负载后更高。SOT-23-5 在紧凑外壳内可能触发热保护，需计算并铺铜，或改回 buck-boost。
3. **低压跌落**：电池低于约 3.4–3.5V 后 LDO 进入 dropout，SD 写入和摄像头可能不稳；若电池保护板截止 3.0V，ESP32-S3 可能先 brownout。需要提高截止电压或加电池电压检测/固件提前停止录制。
4. **摄像头 PWDN/RESET 默认态未定义**：J1 pin4/5 直接到 GPIO41/42，没有上/下拉。上电时摄像头可能被使能并驱动 D0–D7；其中 **CAM_D3 = GPIO3 是 strapping 脚**，存在启动模式被摄像头输出影响的风险。建议给 PWDN/RESET 明确默认电平，或把 D3 换到非 strapping GPIO。
5. **USB/SD 无 ESD**：J3 VBUS/D+/D-、J2 SD 信号是用户可接触接口；分析器已报 `UC-002`。至少 VBUS 加 TVS，USB 数据加 ESD 阵列。
6. **连接器屏蔽/固定脚未接地**：USB-C 的 S1、microSD 的 10/11、FPC 的 MP 不在符号网络中；布局前要明确 GND 处理，否则屏蔽/机械脚浮空。
7. **BOM/料号漂移**：
   - SW1：文档 C431540 拨动开关 vs 原理图 C393937 轻触开关；
   - SW2/SW3：文档 C318884 vs 原理图 C231329；
   - 所有器件缺 MPN/厂商字段，分析器判定 sourcing 0% 覆盖。
8. **摄像头 24P 线序仍未锁定到实物**：当前沿用上次项目的 `CAM-OV2640-24P-DVP-V1` 契约，但本次模组“型号待定”。24P 没有统一标准，必须拿到本次模组的原厂线序图并做通断验证，否则原理图不能冻结接口。
9. **生成器是隐藏的单一事实源**：`gen_schematic.py` 会覆盖 `MiniCam2.kicad_sch` 和 `design.json`。如果团队直接在 KiCad 里改图，下次跑生成器会丢改动。必须明确：改脚本，还是冻结脚本后只改 KiCad。
10. **项目治理缺失**：MiniCam2 还没有 `project.json`、`docs/ICD.md`、`requirements/risks/decisions`；`hw gates` 无法锁定当前版本路径，后续容易选错文件。

---

## 四、S2 建议（不阻断）

- EN 复位 RC 目前 10k + 100nF（约 1ms）；对照 Espressif 推荐值确认是否改为 1uF。
- 增加 3V3/VBAT/GND、UART0 测试点；至少保留 USB Serial/JTAG 之外的恢复手段。
- J1 只有 2 个 GND，信号/GND 比 10.5:1；布局时保证 FPC 下方完整地平面，必要时在 PCB 上增加接地过孔/屏蔽。
- 清理 187 条 off-grid warning，配置 KiCad 符号/封装库表，避免真实错误被噪声淹没。
- 确认 U1 C22356044 库存（38 片）是否覆盖本轮打样数量；不足则提前备货/找替代。

---

## 五、重新提交审核的条件

满足以下条件后再复审：

1. 电源路径改为“充电器与系统隔离”的安全拓扑；D2/SW1 直通路径消失。
2. 换用 latching、额定电流足够的电源开关，BOM 与原理图料号一致。
3. 补齐 `ESP32-S3-MINI-1U` 与 `AFC01-S24FCC-00` 的正式 footprint，并处理 MP/S1/10/11 接地。
4. 锁定电池规格、保护方式和 R1 充电电流；补 BAT 10uF。
5. 明确摄像头模组型号/线序，PWDN/RESET 有默认态，GPIO3 strapping 风险消除。
6. 板尺寸/功能取舍拍板；若仍要 22×18mm，先改架构而不是硬布局。
7. 建立 `project.json` + ICD + 需求/风险记录，明确生成器与 KiCad 文件谁是 SSOT。
8. 重跑 ERC、现场网表、分析器，并附原始输出。

---

## 六、本次审核产物

- `audit/live/erc.rpt` — 现场 ERC
- `audit/live/minicam2.net` — 现场网表
- `audit/live/analyze_schematic.json` — kicad-happy 分析
- 本报告

## 参考

- Espressif ESP32-S3-MINI-1/1U 数据手册（管脚布局与 15.4×15.4mm 尺寸）
- TP4057 数据手册（本地 `_research/audit2/tp4057.txt`）：RPROG=2k → 400mA；SOT-23-6 400mA 以上散热注意；BAT 建议 10uF
- Omron B3U-1000P：SPST-NO 轻触开关，触点额定 50mA / 12V DC