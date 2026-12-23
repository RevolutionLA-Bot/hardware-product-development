# MiniCam2 接口控制文档（ICD）— 冻结版 v3

> 审核第三轮整改后（2026-11-22）。本文件与 `project.json`、`gen_schematic.py` 共同构成单一事实源（SSOT）。
> **规则：改设计 = 改 `gen_schematic.py`，再重新生成 `.kicad_sch`；不要在 KiCad 里直接改图后保存**（会被下次生成覆盖）。
> 本版所有引脚映射**由现场网表 + 原理图符号自动生成**，不手写，避免 v2 的映射错误。

## 1. 项目定位与合规
- 用途：紧凑硬件设计工程验证与技术积累。经用户声明，不用于非法目的。
- 形态：分体式微型摄像头。主板 + 摄像头模组并排平放，经约 3cm FPC 排线连接。
- 存储：microSD 本地存储，**不使用 WiFi/蓝牙**（故选 MINI-1U 外接天线版，U.FL 座不焊）。

## 2. 已冻结决策
| 项 | 决策 | 依据 |
|---|---|---|
| 主控 | ESP32-S3-MINI-1U-N4R2，C22356044（15.4×15.4mm，2MB PSRAM） | 最小带 PSRAM 模组；不用 WiFi 故无天线净空 |
| 摄像头接口 | 24P/0.5mm FPC 座 C262276（AFC01-S24FCC-00），线序 `CAM-OV2640-24P-DVP-V1` | 复用上次项目 24/24 验证契约 |
| 扩展库 | 允许（用户授权），全部贴片件在库 | 基础库无法覆盖主控/连接器 |
| 供电拓扑（v3 改） | **USB 只经 TP4057 充电，不进系统；电池经 1A 开关直供 VIN_SYS → AP2112K LDO → 3V3。无二极管。** | 审核 S0-C：删除 D2/D5（1N5819W 0.3V 压降吃掉 LDO 余量） |
| 电源开关（v3 改） | **SW1 = C963206（MK-12C02-G020，1A/6V SPDT 拨动），pin1=COM 接 BAT、pin2=NO 接 VIN_SYS、pin3=NC 悬空** | 审核 S0-B：原 C431540/B3U 均 50mA，带不动系统 |
| 摄像头默认态（v3 改） | **PWDN 上拉 R12（高=掉电）、RESET 下拉 R13（低=复位），上电摄像头关闭，固件启动后再释放** | 审核 S0-A：避免启动窗口数据线驱动 strapping 脚 |
| 板尺寸 | **25×25mm 双面贴装，整机厚度 11mm**（用户选 B 方案） | 单面放不下 954mm² 元件；叠厚核算 10.36mm |
| 电池 | 3.7V 120mAh 带保护板，251025（2.5×20×25mm），JST-GH1.25 红正黑负，电商外购 | 9→11mm 放宽后叠厚可行；必须带 PCM |
| 充电电流 | R1=10k → 约 90mA（TP4057 RPROG=10K 实测值） | 120mAh 的 0.75C；原 2k=380mA 伤电池 |

## 3. 电气接口（原理图已闭环）
- **电源树（v3）**：USB VBUS → TP4057(U2) → BAT（只充电）；BAT → SW1(pin1→pin2) → VIN_SYS → AP2112K(U3) → 3V3。
  - 无 D2/D5；USB 不进系统，插 USB 时若开关断开则系统不得电（只充电）——这是有意的取舍。
  - BAT 端 C8=10uF + C9=100nF。
- 复位/BOOT：SW2/SW3 轻触 C231329；EN 10k 上拉（R3）+ 按键。
- 摄像头 DVP：J1 24P 接 U1；SCL/SDA 4.7k 上拉（R9/R10）；PWDN 上拉 R12、RESET 下拉 R13（默认关闭）。
- microSD：SPI 模式（CS/MOSI/MISO/CLK），DAT1/2/3 未用；CS 10k 上拉 R11。
- USB：GPIO19(D-)/GPIO20(D+) USB Serial/JTAG；CC1/CC2 各 5.1k 下拉（R4/R5）；VBUS TVS D6=C110753（7V 单向）。

## 4. GPIO 引脚映射（★ 由现场网表自动生成，2026-11-22）

| 信号 | ESP32 GPIO | 模组 pin |
|---|---|---|
| CAM_D0 | GPIO1 | 5 |
| CAM_D1 | GPIO2 | 6 |
| CAM_D2 | GPIO21 | 25 |
| CAM_D3 | GPIO38 | 34 |
| CAM_D4 | GPIO39 | 35 |
| CAM_D5 | GPIO6 | 10 |
| CAM_D6 | GPIO7 | 11 |
| CAM_D7 | GPIO8 | 12 |
| CAM_XCLK | GPIO9 | 13 |
| CAM_PCLK | GPIO10 | 14 |
| CAM_VSYNC | GPIO11 | 15 |
| CAM_HREF | GPIO12 | 16 |
| CAM_SDA | GPIO13 | 17 |
| CAM_SCL | GPIO14 | 18 |
| CAM_PWDN | GPIO41 | 37 |
| CAM_RESET | GPIO42 | 38 |
| SD_CS | GPIO15 | 19 |
| SD_MOSI | GPIO16 | 20 |
| SD_MISO | GPIO17 | 21 |
| SD_CLK | GPIO47 | 27 |
| USB_DM | GPIO19 | 23 |
| USB_DP | GPIO20 | 24 |
| LED_K | GPIO48 | 30 |

**strapping 核验**：官方 datasheet v1.7 第 13 页明确 strapping = **GPIO0 / GPIO3 / GPIO45 / GPIO46**。
本设计中 GPIO0 仅作 BOOT（下载键），其余摄像头/SD 信号**全部避开** strapping（含已修正的 CAM_D4：GPIO45→GPIO39）。
固件注意：GPIO19/20 为 USB Serial/JTAG 专用；不用 WiFi 时不初始化天线相关 GPIO。

## 5. PCB 阶段必做（原理图符号无这些脚，不能在此处理）
- 屏蔽/固定脚接地：USB-C 的 S1、microSD 的 10/11、FPC 的 2×MP → GND。
- FPC 排线金手指朝下插入（下接触 Flip-Top），线序按扫描件逐脚验货。
- 双面布局：大件分面（主控与 microSD 不同面）；电池与 B 面元件错开；主控下方地铜完整。
- 补项目 `fp-lib-table` 注册自定义库（Espressif.pretty / MiniCam.pretty），消除 footprint 链接警告。
- U3（AP2112K）铺铜散热：USB 5V→3.3V 在 245mA 约 0.32W，需实测温升。

## 6. 已知限制（登记，非阻断）
- LDO 压差：现无 D5 压降后，AP2112K 最低稳压电池电压约 3.3+0.125≈3.425V，比 v2 的 3.73V 明显改善；固件仍需在低电时提前停止录像。
- 数据线 ESD：仅 VBUS 加 TVS；USB D+/D-、SD 信号 ESD 未加，登记为接受风险（紧凑取舍）。
- 摄像头 24P 线序为"沿用上次契约"，本次模组型号未定；到货必须按线序报告通断验货后才能冻结接口。
- 本版为全新项目，**尚无固件**；开关机/摄像头初始化/低电停录需后续编写。
