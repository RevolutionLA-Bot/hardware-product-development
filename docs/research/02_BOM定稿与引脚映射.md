# 最小可行 BOM 定稿 + 引脚映射（第一版）

> 用户四项决策：按建议全砍 / ESP32-S3-MINI-1-N8 / 板载 microSD / 摄像头模组自带 LDO
> 目标板：35 × 35 mm，2 层板，1.6mm，Green Mask，HASL

## 1. 定稿 BOM

| 位号 | 器件 | 规格 | LCSC 料号 | 基础库 | 封装 |
|---|---|---|---|---|---|
| U1 | ESP32-S3-MINI-1-N8 | MCU 模组 8MB Flash | C2913206 | ❌扩展 | Espressif:ESP32-S3-MINI-1 |
| U2 | TP4057 | 锂电充电 IC SOT23-6 | C12044 | ❌扩展(优选) | Package_TO_SOT_SMD:SOT-23-6 |
| U3 | AP2112K-3.3 | 3.3V LDO 600mA SOT23-5 | C51186 | ❌扩展 | Package_TO_SOT_SMD:SOT-23-5 |
| J1 | FFC 24P 0.5mm 座 | 摄像头接口（模组自带LDO，单3.3V） | C262276 | ❌扩展 | Connector_FFC-FPC:Hirose_FH12-24S-0.5SH |
| J2 | microSD 卡座 | TF PUSH 卡座 | C393941 | ❌扩展 | Connector_Card:microSD_HC_Hirose_DM3D-SF |
| J3 | USB-C 16P 座 | 充电 + USB 串口烧录 | C165948 | ❌扩展 | Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12 |
| J4 | 1.25mm 2P 座 | 锂电池接口 | C239062 | ❌扩展 | Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm |
| SW1 | 轻触开关 | 复位 / BOOT（下载） | C318884 | ✅基础 | Button_Switch_SMD:SW_SPST_B3U-1000P |
| SW2 | 轻触开关 | 快门触发 | C318884 | ✅基础 | 同上 |
| D1 | LED 0603 | 电源指示 | C2286 | ✅基础 | LED_SMD:LED_0603_1608Metric |
| D2 | 肖特基二极管 | 电源防倒灌 SOD-123 | C8598 | ✅基础 | Diode_SMD:D_SOD-123 |
| R1 | 10k 0402 | TP4057 PROG 设定充电电流 | C25744 | ✅基础 | Resistor_SMD:R_0402_1005Metric |
| R2 | 1k 0402 | LED 限流 | C11702 | ✅基础 | 同上 |
| R3 | 10k 0402 | BOOT 上拉 | C25744 | ✅基础 | 同上 |
| R4 | 0Ω 0402 | 可选跳线 | C17061 | ✅基础 | 同上 |
| C1,C2 | 10uF 0603 | 电源去耦 | C19702 | ✅基础 | Capacitor_SMD:C_0603_1608Metric |
| C3,C4 | 100nF 0402 | 芯片去耦 | C307331 | ✅基础 | Capacitor_SMD:C_0402_1005Metric |
| C5 | 10uF 0603 | LDO 输出 | C19702 | ✅基础 | 同上 |
| C6 | 1uF 0402 | TP4057 输入 | C52923 | ✅基础 | 同上 |

**统计**：21 个位号 / 18 种料；基础库 10 种，扩展库 8 种（ unavoidable）。

## 2. ESP32-S3-MINI-1 引脚映射（关键）

采用官方 Espressif 符号的引脚名。摄像头 DVP 接口需要 8 位数据 + 时钟，microSD 用 SPI。

| 功能 | ESP32 GPIO | 说明 |
|---|---|---|
| 摄像头 DVP D0-D7 | GPIO1-8 (通过 FFC) | 8 位并行数据 |
| 摄像头 XCLK | GPIO9 | 主时钟输出 |
| 摄像头 PCLK | GPIO10 | 像素时钟 |
| 摄像头 VSYNC | GPIO11 | 场同步 |
| 摄像头 HREF | GPIO12 | 行同步 |
| 摄像头 SDA/SCL | GPIO13/GPIO14 | SCCB 配置 |
| 摄像头 3V3 | 3V3 | 模组自带 LDO |
| microSD CS | GPIO15 | SPI CS |
| microSD MOSI | GPIO16 | SPI MOSI |
| microSD MISO | GPIO17 | SPI MISO |
| microSD SCK | GPIO18 | SPI CLK |
| microSD VDD | 3V3 | |
| USB D- / D+ | GPIO19 / GPIO20 | USB Serial/JTAG |
| 复位 | GPIO3 (EN 实际为独立脚) | 按键到 GND |
| BOOT | GPIO0 | 按键到 GND，10k 上拉 |
| 状态 LED | GPIO21 | 经 1k 限流 |
| TP4057 CHRG | GPIO47 | 充电状态（可选） |

> 注：FFC 24P 具体线序按摄像头模组排线定义，第一版先按 DVP 标准引脚映射，实际投产前需按所选模组 datasheet 核对线序。

## 3. 电源树

```
USB-C VBUS ──> TP4057(VCC) ──> BAT ──> 锂电
                  │
                VBUS ──> AP2112K-3.3 (LDO) ──> 3V3 ──> ESP32 / 摄像头 / microSD
                                              │
                                            D1 LED 指示
```

- TP4057 PROG 经 R1=10k 到 GND → 充电电流约 100mA（10k 对应约 100mA，安全值）
- USB-C CC1/CC2 各经 5.1k 到 GND（R5/R6，基础库 C23186）

## 4. 设计约束与妥协（诚实说明）

- **未做完整 DVP 阻抗匹配/等长**：35×35mm 2 层板、15fps OV2640 下通常可接受，但不保证量产一致性。
- **FFC 排线线序**：按通用 OV2640 DVP 24P 定义，需按实际模组核对。
- **ESP32 天线净空区**：MINI-1 是 PCB 天线模组，板边需留净空，布局时优先保证。
