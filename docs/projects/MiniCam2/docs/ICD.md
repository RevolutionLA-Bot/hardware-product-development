# MiniCam2 接口控制文档（ICD）— 冻结候选 v7

> 审核第七轮返工后（2026-11-23）。本文件与 `project.json`、`gen_schematic.py`、`gen_bom.py` 共同构成单一事实源（SSOT）。
> **规则：改设计 = 改 `gen_schematic.py`，再重新生成 `.kicad_sch` / `design.json` / 网表 / BOM；不要在 KiCad 里直接改图后保存**（会被下次生成覆盖）。
> 本版引脚映射**由现场网表 + 原理图符号自动生成**，不手写。
> v5 相对 v4：SW1 封装按数据手册像素实测重画（非对称 1.5+3.0、机械脚同侧、2×NPTH）；BOM 改由 `gen_bom.py` 生成（首行纯表头）；电池采样上端改 VIN_SYS（关机不漏电）；低电阈值 3.4→3.65V；J1/J2/J4 机械脚进符号接 GND；sym-lib-table 补全。
> v6 相对 v5（第六轮同步，不改板）：SW1 courtyard 全篇统一 8.4×4.4mm（删旧 4.2/7.8×4.2）；低电关机阈值 3.45→3.55V 并写明停录后负载上限 ≤100mA；J1 pin18/21–24 由真实 `NC` 网络改为独立 no-connect；证据图/断言输出/评审报告指针同步到 v5/round5/round6。
> v7 相对 v6（第七/八轮 PCB 返工，不改原理图）：J3 换 SMT-only 座（C55014000，零 PTH）；板由 2 层改 **6 层**（In1=GND / In4=VIN_SYS 完整平面，F/In2/In3/B 布信号），解决第七轮"内层被切碎"硬阻断；VIN_SYS 主路径电阻从切碎时的 227mΩ 降到 ~16mΩ（600mA 压降 9.6mV）。低电阈值维持 3.65V 停录 / 3.55V 关机 / ≤100mA，新增 `audit/ir_drop_r9.py` 主路径核算（电池内阻与开关接触电阻为假设，需首件实测）。

## 1. 项目定位与合规
- 用途：紧凑硬件设计工程验证与技术积累。经用户声明，不用于非法目的。
- 形态：分体式微型摄像头。主板 + 摄像头模组并排平放，经约 3cm FPC 排线连接。
- 存储：microSD 本地存储，**不使用 WiFi/蓝牙**（故选 MINI-1U **外接天线座版本**：datasheet p2 "External antenna via a connector"；它**有天线座但无板载 PCB 天线净空区**，U.FL 座本设计不焊。不可写成"无天线座"，以免误导外壳/RF 评估）。

## 2. 已冻结决策
| 项 | 决策 | 依据 |
|---|---|---|
| 主控 | ESP32-S3-MINI-1U-N4R2，C22356044（15.4×15.4mm，2MB PSRAM） | 最小带 PSRAM 模组；外接天线座版本，**无板载天线净空区**（p10）；U.FL 座不焊 |
| 摄像头接口 | 24P/0.5mm FPC 座 C262276（AFC01-S24FCC-00），线序 `CAM-OV2640-24P-DVP-V1`，封装 `MiniCam:AFC01-...` | 契约沿用上次；**本次模组型号未定、24P 线序未到货验货**（第六轮 P0-4），不得标 design_closed |
| 扩展库 | 允许（用户授权），全部贴片件在库 | 基础库无法覆盖主控/连接器 |
| 供电拓扑（v3） | **USB 只经 TP4057 充电，不进系统；电池经 1A 开关直供 VIN_SYS → AP2112K LDO → 3V3。无二极管。** | 审核 S0-C：删除 D2/D5（1N5819W 0.3V 压降吃掉 LDO 余量） |
| 电源开关（v4 修正） | **SW1 = C963206（MK-12C02-G020，1A/6V SPDT 拨动，7 焊盘）**。实物中部端子=COM(pin2)接 BAT；两侧 throw 中 pin1=NO 接 VIN_SYS、pin3=NC 悬空；pad4-7 机械脚无电气网络。 | 审核 S0-B + 第四轮：原 C431540/B3U 均 50mA；数据手册焊盘图确认 7 焊盘、COM=中脚 |
| 摄像头默认态（v3） | **PWDN 上拉 R12（高=掉电）、RESET 下拉 R13（低=复位），上电摄像头关闭，固件启动后再释放** | 审核 S0-A：避免启动窗口数据线驱动 strapping 脚 |
| 板尺寸 | **25×25mm 双面贴装，整机厚度 11mm**（用户选 B 方案） | 单面放不下 954mm² 元件；叠厚核算 10.36mm。SW1 courtyard 8.4×4.4mm（非对称焊盘 + 2×NPTH）。第七轮起 PCB 改 **6 层**（见 §叠层），厚度需按 6 层板 1.6mm 重核整机叠厚 |
| 电池 | 3.7V 120mAh 带保护板，251025（2.5×20×25mm），JST-GH1.25 红正黑负，电商外购 | 11mm 放宽后叠厚可行；必须带 PCM |
| 充电电流 | R1=10k → TP4057 datasheet 典型 90mA（分析器按 1200/R 估算 120mA 为上界）；对 120mAh 均安全 | 原 2k=380mA 伤电池；文档与分析器口径差异已登记，非电气错误 |
| 电池电压采样（v5 改） | R14/R15=120k/120k 分压（1/2）→ BAT_ADC=U1 pin8(GPIO4,ADC1_CH3)，C10=100nF；**上端接 VIN_SYS（开关后），关机不漏电** | 评审 S1-2：原接 BAT 关机仍耗 17.5µA（10.5%/月）；改接开关后彻底消除 |
| 充电策略（v4 明确） | **充电时必须关机（SW1 断开）**。USB 只充电不进系统；90mA 充电 < 系统负载，不支持边充边录。 | 布局前项 S1-8：避免"插电充不满" |

### 2.1 PCB 叠层（v7 / 第七轮用户拍板 6 层）

| 层 | 用途 | 说明 |
|---|---|---|
| F.Cu | 信号 + 元件 | 表层元件面 |
| In1.Cu | **GND 完整平面** | 零信号走线，单填充岛；37 个 GND stitching 过孔 |
| In2.Cu | 信号 | 4 信号层之一 |
| In3.Cu | 信号 | 4 信号层之一 |
| In4.Cu | **VIN_SYS 完整平面** | 零信号走线，单填充岛；SW1/C3/U3/R14/C1 共 6 过孔全落平面内 |
| B.Cu | 信号 + 元件 | 底层元件面 |

Fab 规则（JLC 6 层能力）：线宽 0.09mm / 间距 0.09mm / 过孔 0.45-0.2mm / 板边铜 0.30mm。
层级由来：4 层（2 信号 + 2 平面）下 25×25 放不下全部信号（6 个 J1 FPC↔U1 跨层未连接无法闭环），用户 2026-11-23 拍板改 6 层。

## 3. 电气接口（原理图已闭环）
- **电源树（v3）**：USB VBUS → TP4057(U2) → BAT（只充电）；BAT → SW1(pin2 COM → pin1 NO) → VIN_SYS → AP2112K(U3) → 3V3。
  - 无 D2/D5；USB 不进系统，插 USB 时若开关断开则系统不得电（只充电）——这是有意的取舍。
  - BAT 端 C8=10uF + C9=100nF。
- **电池采样（v5）**：VIN_SYS（开关后）→ R14(120k) → BAT_ADC → R15(120k) → GND，C10(100nF) 到 GND。只在开机时测量，关机零漏电。VIN_SYS 无二极管 = 电池电压，ADC 读值×2 = 电池电压。

### 3.1 电池监测契约（固件接口，评审 S1-6）
| 项 | 约定 |
|---|---|
| ADC | GPIO4 = ADC1_CH3；分压 1/2（120k/120k）；源阻抗 60k |
| 衰减/参考 | 建议 `ADC_ATTEN_DB_12`（0–3.3V 满量程），片上参考；首件需校准 |
| 采样 | 每 2s 采 8 次取平均；C10=100nF 提供滤波；固件做偏移/增益两点校准 |
| 低电阈值 | **3.65V**（ADC 读 1.825V）+ 0.1V 迟滞（回差到 3.75V 恢复）；在 3.75V 以上才允许重新开录 |
| 为何 3.65 而非 3.4 | AP2112K 600mA 峰值最低稳压 ≈3.55V；3.4V 时 3V3 轨已 dropout，SD/摄像头先失效。必须先停录再掉压。评审 S1-1 |
| 低电动作 | ①停止 microSD 写入并 fclose；②关摄像头与 SD 供电/时钟，LED 慢闪；③电压 **<3.55V 关机**（切断 SW1 或深睡）。**禁止在 3.55–3.65V 区间重新开启 SD 写入或摄像头** |
| 关机前负载上限 | 3.55V 关机阈值仅适用于**停录且关摄像头/SD 后负载 ≤100mA** 的情形（此时 dropout 余量 ≥0.1V）。若实测该阶段负载 >100mA，必须先把阈值抬到 ≥3.60V 或降低负载；不得沿用旧 3.45V |
| 与 PCM 关系 | 电池保护板欠压截止通常 2.8–3.0V；本阈值 3.65V 远高于 PCM 截止，先由固件有序停录，避免 PCM 硬切断导致文件损坏 |
- 复位/BOOT：SW2/SW3 轻触 C231329；EN 10k 上拉（R3）+ 按键，EN 电容 C6=1uF（约 10ms，提高慢上电复位可靠性）。
- 摄像头 DVP：J1 24P 接 U1；SCL/SDA 4.7k 上拉（R9/R10）；PWDN 上拉 R12、RESET 下拉 R13（默认关闭）。
- microSD：SPI 模式（CS/MOSI/MISO/CLK），DAT1/2/3 未用；CS 10k 上拉 R11。卡检测 CD(pin9) 未接，固件须处理无卡/写失败。
- USB：GPIO19(D-)/GPIO20(D+) USB Serial/JTAG；CC1/CC2 各 5.1k 下拉（R4/R5）；VBUS TVS D6=C110753（7V standoff/单向）；**屏蔽脚 J3.SH 已接 GND（v4）**。
- **J1 悬空脚（v6）**：pin18/21/22/23/24 不建任何网络，逐个放 no-connect；网表中只出现 `unconnected-(J1-Pin_xx-Padxx)`，不再有 `NC` 网络把这 5 脚铜连。本次摄像头模组型号未定，到货若确认某脚为电源/地，必须显式写入 `NETS` 并重新生成，不得默认沿用。

## 4. GPIO 引脚映射（★ 由现场网表自动生成，2026-11-23）

| 信号 | ESP32 GPIO | 模组 pin |
|---|---|---|
| CAM_D0 | GPIO1 | 5 |
| CAM_D1 | GPIO2 | 6 |
| BAT_ADC | GPIO4 | 8 |
| CAM_D5 | GPIO6 | 10 |
| CAM_D6 | GPIO7 | 11 |
| CAM_D7 | GPIO8 | 12 |
| CAM_XCLK | GPIO9 | 13 |
| CAM_PCLK | GPIO10 | 14 |
| CAM_VSYNC | GPIO11 | 15 |
| CAM_HREF | GPIO12 | 16 |
| CAM_SDA | GPIO13 | 17 |
| CAM_SCL | GPIO14 | 18 |
| SD_CS | GPIO15 | 19 |
| SD_MOSI | GPIO16 | 20 |
| SD_MISO | GPIO17 | 21 |
| USB_DM | GPIO19 | 23 |
| USB_DP | GPIO20 | 24 |
| CAM_D2 | GPIO21 | 25 |
| SD_CLK | GPIO47 | 27 |
| LED_K | GPIO48 | 30 |
| CAM_D3 | GPIO38 | 34 |
| CAM_D4 | GPIO39 | 35 |
| CAM_PWDN | GPIO41 | 37 |
| CAM_RESET | GPIO42 | 38 |

**strapping 核验**：官方 datasheet v1.7 第 13 页明确 strapping = **GPIO0 / GPIO3 / GPIO45 / GPIO46**。
本设计中 GPIO0 仅作 BOOT（下载键），其余摄像头/SD 信号**全部避开** strapping（含已修正的 CAM_D4：GPIO45→GPIO39）。判据已用坏样本反证（把 GPIO45 塞回必须被抓到）。
固件注意：GPIO19/20 为 USB Serial/JTAG 专用；不用 WiFi 时不初始化天线相关 GPIO。

## 5. PCB 阶段必做
- **J1 2×MP（MP1/MP2）、J2 10/11、J4 MP 已进符号并接 GND（v5）**：符号/网表/封装三者一致，不再留到 PCB 手工补。J4 标准库封装两个 MP pad 同名，符号一个 MP pin 映射两个 pad，ERC 0 error。
- **SW1 机械脚 pad4-7 + 2×NPTH 定位孔**：封装已按数据手册像素实测重画；pad4-7 默认悬空（数据手册未写外壳是否导通，布局前用万用表确认：绝缘可接地、导通必须悬空）。NPTH 孔径 1.0mm 为假设（手册未标尺寸），首件实物核对。
- **SW1 courtyard 2.2→8.4×4.4mm**：25×25 面积/11mm 叠厚预算须在布局阶段重算，不再引用 76%。
- FPC 排线金手指朝下插入（下接触 Flip-Top），线序按扫描件逐脚验货。
- 双面布局：大件分面（主控与 microSD 不同面）；电池与 B 面元件错开；主控下方地铜完整。
- **J1 pin18/21–24 为独立 no-connect**：布局时不得为这 5 脚铺铜或连到 `NC` 网络；到货线序确认后再决定是否改网表。
- 除去上述项，25×25 的面积/叠厚预算须在布局阶段按实际 courtyard 重算，不再直接引用 76% 利用率。
- U3（AP2112K）铺铜散热，见第 6 节热分析；首件实测温升。

## 6. 热分析（v4 按电池输入重算，非 USB 5V）
- LDO 输入是电池 `VIN_SYS`（3.0–4.2V），**不是 USB 5V**（v3 曾误按 5V 算 0.32W）。
- 满电 4.2V、245mA 平均负载：`(4.2−3.3)×0.245 ≈ 0.22W`。
- 600mA 峰值（ESP32-S3 + 摄像头 + SD 写 + LED，估算）：`(4.2−3.3)×0.6 ≈ 0.54W`。
- SOT-23-5 无散热焊盘，θJA 常约 200–250°C/W；0.54W 可能带来 >100°C 温升，触发过热保护/降额。
- **措施**：U3 输入输出铺铜加大、加散热过孔；允许持续电流 ≤ 300mA（首件实测确认）；若峰值持续超限，改带散热焊盘 LDO 或 buck。首件必须实测 U3 温升。
- LDO dropout：AP2112K 250mV@600mA，最低稳压电池约 3.3+0.25≈3.55V；配合 BAT_ADC 在 **3.65V** 提前停录（留 0.1V 余量），与第 3.1 节一致。

## 7. 已知限制（登记，非阻断）
- 数据线 ESD：仅 VBUS 加 TVS；USB D+/D-、SD 信号 ESD 未加，接受风险（紧凑取舍）。若插拔频繁，建议加 USBLC6-2SC6。
- D6（C110753）为 7V standoff，TP4057 abs max 通常约 6.5V；需确认 7V 是否足够，必要时换 5.5–6V standoff 的 USB TVS。
- 摄像头 24P 线序为"沿用上次契约"，本次模组型号未定；到货必须按线序报告通断验货后才能冻结接口。
- J2（LCK MPN vs Hirose 封装）、J4（HCTL vs JST 封装）、J1（JS AFC01 vs FH12 派生 land pattern）的 drop-in 兼容**尚无机械叠图/实物测量证据**，列为待证，不写成事实。
- 无卡检测、无 UART 测试点（GPIO43/44 未接）、0 个测试点：首件调试可能需飞线，建议布局阶段加 3V3/BAT/VIN_SYS/GND/EN/UART 测试点。
- **固件尚未编写**（本项目全新）；需要实现：开关机、摄像头初始化、BAT_ADC 低电停录、SD 写失败处理。硬件接口均已预留（含 BAT_ADC）。

## 8. 数据可追溯性（v5）
- MPN/厂商/Datasheet 已写入 `design.json` 与原理图符号属性（37/37），MPN 为纯料号（无 `(120k)` 之类注解）。
- **BOM 由 `gen_bom.py` 从 design.json 生成**（可重复运行），首行是纯表头（无 `#` 注释），标准 `csv.DictReader` 回读 37 行校验通过；黑名单料号（C51186/C431540 等）会阻断生成。
- 唯一有效 BOM：`BOM_JLC_V1.csv`，SHA-256 写在 `audit/bom_sha256.txt`；旧 BOM 已移入 `audit/archive/`。版本说明放在 `project.json`，不放 BOM 文件头。
- `datasheets/` 收录关键器件 PDF（U1/U2/SW1 三份），design.json 的 Datasheet 字段指向本地路径；其余通用阻容料给立创链接。分析器 DS-002（无 datasheets 目录）已消除。
- 库表：`fp-lib-table`（135 条）、`sym-lib-table`（8 库含 power/Switch/Espressif）。ERC 仅剩 210 条 off-grid（warning）+ 4 条 `lib_symbol_mismatch`（PWR_FLAG×3/AP2112K×1，内嵌符号与聚合库属性差异，非电气错误）；**0 error，footprint_link=0，pin_not_connected=0**。封装解析独立硬证据：37/37 经 pcbnew 实测可加载。
- SW1 几何证据：`audit/live/c963206_raw0.jpg`（原厂扫描）、`c963206_land_zoom2.png`（焊盘图放大）、**`audit/live/sw1_v5_vs_datasheet.png`（v5 叠加对比，唯一有效）**；根目录 `sw1_team_vs_datasheet.png` 已在第六轮更新为同一张 v5 图，旧版归档在 `audit/archive/`。像素测量脚本见第五轮报告，数据手册标注尺寸链交叉验证通过。
