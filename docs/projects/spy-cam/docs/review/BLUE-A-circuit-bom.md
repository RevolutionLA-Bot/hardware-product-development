# 蓝军 A 评审报告 · 电路原理图 + BOM（spy-cam）

- 评审角色：蓝军 A（敌意审查，只找问题并给证据）
- 基线：`spy-cam.kicad_sch`（2026-12-05 20:06）、`spy-cam.kicad_pcb`（20:11）、`output/spy-cam-bom-jlc.csv`、`output/spy-cam-cpl-jlc.csv`
- 现场重跑时间：2026-12-05 20:36–20:57（kicad-cli 10.0.8；KiCad 自带 Python/pcbnew）
- 中间文件：全部在 `work/review-scratch/a-*`，没有改动任何工程文件
- 结论先行：**本轮没有找到能当场证明的 🔴/🟠 缺陷**；找到 13 条 🟡（其中 6 条是实测到的事实，7 条是推理风险）。原理图连线和 BOM 与开发方自述一致的地方见"做得对的"。

## 缺陷总表

| 编号 | 级别 | 定级依据 | 一句话 | 维度 | 位置（文件:行号） |
|---|---|---|---|---|---|
| A1 | 🟡 | 推理·待实测 | U1 模组 3V3 脚附近没有去耦电容：最近的 C5(10µF)、C6(100nF) 离 U1 焊盘 2 有 15.15 mm、15.99 mm（距离实测），是否引起复位需实测 | 电源树/架构 | spy-cam.kicad_pcb:546（U1）、:90（C5）、:2461（C6） |
| A2 | 🟡 | 实测 | "三个封装按嘉立创官方数据重画"在工程里找不到证据：`C431540_easyeda.json` 和 `C3029440_easyeda.json` 两个文件都是 403 报错页 | BOM 一致性 | work/ds/C431540_easyeda.json:1；work/ds/C3029440_easyeda.json:1；STATE.md:10 |
| A3 | 🟡 | 实测 | J4 在原理图里的封装名 `PinHeader_01x05_P2.54mm_Vertical` 在 KiCad 官方库中不存在（官方名为 `PinHeader_1x05_…`）；J4 还标着"进 BOM"且带料号 C124375，却没有出现在交付的 BOM/CPL 里 | BOM 一致性 | spy-cam.kicad_sch:4690、:4681-4693；output/spy-cam-bom-jlc.csv:1-12 |
| A4 | 🟡 | 实测 | 工程目录没有 fp-lib-table，三个自制封装库没有登记；KiCad 一致性检查现有 29 条警告（14 条封装名缺库名、14 条缺 LCSC 字段、1 条 SW1 焊盘 1 网络冲突），与"只剩 J3 MP 1 条"的说法不符 | 正确性 | spy-cam.kicad_pcb:1478、:90、:3656；STATE.md:9-10 |
| A5 | 🟡 | 实测 | PCB 上 14 个封装没有 LCSC 字段（只有 R2、C7 有），从 PCB 重新导 BOM/坐标会丢 14 个位号的料号 | BOM 一致性 | spy-cam.kicad_pcb:90-3656（C1–C6、J1–J4、R1、SW1、U1、U2） |
| A6 | 🟡 | 推理·待实测 | 电池经 J3 直接进 LDO，没有防反接器件；装配说明只靠"插不进就是反了"的机械防呆，没要求核对红线是否落在 +BATT（J3 脚 1） | 需求一致性 | spy-cam.kicad_sch:4663（J3）；output/ASSEMBLY.md:45 |
| A7 | 🟡 | 推理·待实测 | I2C（CAM_SCL/CAM_SDA）和 SD 卡线（CMD、D0–D3）都没有外部上拉电阻，网表里每条只有两个节点，能否识别摄像头和 SD 卡全靠内部上拉 | 正确性 | spy-cam.kicad_sch:3774-3786、3902-3946 |
| A8 | 🟡 | 推理·待实测 | LDO 是固定 3.3V 的 ME6211，电池降到约 3.4V 以下后 3V3 会跟着电池往下掉；板上没有欠压复位芯片，低压时能否可靠启动需实测 | 电源树/架构 | spy-cam.kicad_sch:4623（U2） |
| A9 | 🟡 | 推理·待实测 | 烧录口 J4 是不贴元件的通孔焊盘（不在 BOM/CPL），ASSEMBLY.md 说用 pogo 夹、STATE.md 说用排针加杜邦线，购物清单里没有 pogo 夹；用户不焊接，接触是否可靠未验证 | 需求一致性 | output/ASSEMBLY.md:14；STATE.md:73；output/spy-cam-cpl-jlc.csv:2-16 |
| A10 | 🟡 | 推理·待实测 | J4 没有 IO0：烧空片没问题，以后更新固件要靠固件自己监听串口进下载模式，或者用镊子短接模组上的 IO0 焊盘 | 需求一致性 | spy-cam.kicad_sch:4681（J4）；output/ASSEMBLY.md:24 |
| A11 | 🟡 | 实测 | STATE.md 有 6 处与现状不符（J2 封装、"C25804 缺货"、"26 网络"、"一致性只剩 J3 MP"、"ERC 1 警告"、"9 行 BOM / CPL 13"） | 文档一致性 | STATE.md:9-10、50、53、68、71 |
| A12 | 🟡 | 实测 | 需求写"充电一次录 2h+"，实际买的是 300mAh 电池，STATE.md 自己估算单块只录 1.1–1.5h | 需求一致性 | STATE.md:17、73 |
| A13 | 🟡 | 推理·待实测 | 摄像头复位线 CAM_RST 接在启动配置脚 GPIO3 上；按资料该脚上电默认上拉、只管 JTAG 来源，不影响启动，但这是查资料得出的，没有实测 | 正确性 | spy-cam.kicad_sch:3894、3898 |

🔴/🟠 条目：无，所以没有展开小节。

## 🟡 条目的修复方向（每条一句）

- A1：把 C5、C6 挪到 U1 焊盘 2 旁边（目标 3 mm 以内，至少同一片铺铜的近旁）；到货后用示波器看 U1 焊盘 2 的 3V3 纹波再定是否必须改板。
- A2：重新保存三份嘉立创官方封装数据到 `work/ds/`（或直接附嘉立创 SMT 工程师确认的截图），再把 `footprints/*.kicad_mod` 的焊盘坐标与官方数据逐项对比并留档。
- A3：把原理图 J4 的 Footprint 字段改成 PCB 上实际使用的 `Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical`，并在原理图里把 J4 设为"不进 BOM / DNP"，让意图写在单一事实源里。
- A4：在工程目录加 `fp-lib-table`，把 `Connector_Card`、`Connector_JST`、`Button_Switch_SMD` 指向 `footprints/*.pretty`；把 PCB 封装的库名补全。
- A5：从原理图"更新 PCB"一次，把 LCSC 字段同步到全部封装，然后重新导出 BOM/CPL 并与现有 csv 对比。
- A6：在 ASSEMBLY.md 的"插电池"一步加一句"插电前用万用表量 J3 脚 1 对脚 2 应为电池正电压"；下一版考虑串一个 MOSFET 防反接。
- A7：下一版在 CAM_SCL、CAM_SDA、SD_CMD、SD_D0–D3 上各加 10k 上拉到 3V3；本版到货后若摄像头或 SD 识别不稳，先怀疑这里。
- A8：在 ASSEMBLY.md 写明"电池电压低于约 3.4V 后请换电"；下一版考虑加欠压复位或把电池截止电压写进固件。
- A9：统一烧录夹具的说法，并把要买的夹具（pogo 夹或 1×5 排针）写进购物清单。
- A10：下一版给 J4 增加 IO0 焊盘。
- A11：更新 STATE.md 的 6 处过期描述。
- A12：把"一句话需求"的续航改成与 300mAh 电池相符的数字，或换更大的电池。
- A13：无需改动，到货后确认上电后摄像头能正常出图即可。

## 证据附录（全部为 2026-12-05 20:36–20:57 现场运行，工程根目录下执行）

复现命令 `KC="C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"; "$KC" sch erc spy-cam.kicad_sch --format json -o work/review-scratch/a-erc.json`（输出见下）

```
发现 4 条违规项
已将 ERC 报告保存到文件 work/review-scratch/a-erc.json
```

`a-erc.json` 内容：错误 0 条，警告 4 条，全部是 `footprint_link_issues`：
J3（`Connector_JST` 中找不到 `PH2.0-2P_WAFER-PH2.0-2PWB`）、SW1（`Button_Switch_SMD` 中找不到 `SW_SPDT_MSK12C02`）、J4（`Connector_PinHeader_2.54mm` 中找不到 `PinHeader_01x05_P2.54mm_Vertical`）、J2（`Connector_Card` 中找不到 `microSD_TF-01A`）。其中前三个自制封装是因为工程没有库表（见下），J4 那一条是封装名本身写错（见 A3）。

复现命令 `"$KC" sch export netlist spy-cam.kicad_sch -o work/review-scratch/a.net && "C:/Program Files/KiCad/10.0/bin/python.exe" work/review-scratch/pcb_parity.py spy-cam.kicad_pcb work/review-scratch/a.net`（原理图网表逐焊盘对比 PCB）

```
netlist nodes: 107  nets: 29
footprints on PCB: 16
PAD-ONLY-ON-PCB ('J1', 'MP'): pcb net=''
PAD-ONLY-ON-PCB ('J2', '9'): pcb net=''
PAD-ONLY-ON-PCB ('J3', 'MP'): pcb net=''
PAD-ONLY-ON-PCB ('SW1', 'MP'): pcb net=''
PAD-ONLY-ON-PCB ('U1', ''): pcb net=''
mismatch count: 5
```

解读：107 个原理图节点在 PCB 上网络全部一致，多出来的 5 个焊盘都是无网络的固定脚/检测脚/散热焊盘。J4 的 2、3、4 脚在 PCB 上分别是 `/PROG_TX`、`/PROG_RX`、`/PROG_EN`（见 `a-fp-pads.txt`），"J4 可烧录"的连线这一项成立。

复现命令 `"$KC" pcb drc spy-cam.kicad_pcb --schematic-parity --format json -o work/review-scratch/a-drc-parity.json`

```
violations 14 {('warning', 'silk_edge_clearance'): 4, ('warning', 'silk_overlap'): 4, ('warning', 'silk_over_copper'): 6}
unconnected_items 0 {}
schematic_parity 29 {('warning', 'footprint_symbol_mismatch'): 14, ('warning', 'footprint_symbol_field_mismatch'): 14, ('warning', 'net_conflict'): 1}
  parity: warning net_conflict | 焊盘缺少原理图 (unconnected-(SW1-A-Pad1)) 指定的网络 | ['F.Cu 上 SW1 的焊盘 1 [<no net>]']
```

解读：DRC 错误 0、未连接 0；一致性警告 29 条。14 条"封装名不匹配"是 PCB 封装名缺库名前缀（如 `C_0805_2012Metric` 对 `Capacitor_SMD:C_0805_2012Metric`）；14 条"封装中缺少符号字段 'LCSC'"对应 C1–C6、J1–J4、R1、SW1、U1、U2；唯一一条网络冲突是 **SW1 焊盘 1**，不是 STATE.md 写的 J3 MP（A4、A11）。

复现命令 `"C:/Program Files/KiCad/10.0/bin/python.exe" work/review-scratch/bom_check.py`（BOM、CPL 对原理图网表，并量 PCB 上电容到引脚的距离）

```
schematic components: 16
BOM rows: 11 designators: 15
J4	NOT IN BOM	 sch value='PROG_UART' fp=Connector_PinHeader_2.54mm:PinHeader_01x05_P2.54mm_Vertical LCSC=C124375
schematic-vs-BOM differences: 1
schematic refs with empty LCSC: []
CPL designators: 15 | in BOM not in CPL: [] | in CPL not in BOM: []
U1.2 (3V3) at (18.01,24.25)
   C5.+3V3 pad -> U1.2: 15.15
   C6.+3V3 pad -> U1.2: 15.99
   C3.+3V3 pad -> U1.2: 19.75
   C4.+3V3 pad -> U1.2: 22.67
   C5.+3V3 pad -> J2.4 (SD VDD): 11.67
   C3.+3V3 pad -> U2.5: 7.06
   C4.+3V3 pad -> U2.5: 3.83
   C1.+BATT pad -> U2.1: 8.24
   C3.+3V3 pad -> J1 3V3 pads: 23.56
```

（原输出里离 J1 的 3V3 焊盘最近的是 C3，23.56 mm；C4、C5、C6 分别是 26.49、23.91、25.92 mm。）

解读：原理图 16 个元件、15 个在 BOM 且值/封装/料号三项全部一致，唯一差异是 J4（A3）；CPL 与 BOM 的位号集合一致。+3V3 上的电容齐全（C3、C5 各 10µF，C4、C6 各 100nF），但离用电器远（A1）。

复现命令 `grep -c "<H1>403 ERROR</H1>" work/ds/C431540_easyeda.json work/ds/C3029440_easyeda.json; ls fp-lib-table sym-lib-table`

```
work/ds/C431540_easyeda.json:1
work/ds/C3029440_easyeda.json:1
ls: cannot access 'fp-lib-table': No such file or directory
ls: cannot access 'sym-lib-table': No such file or directory
```

复现命令 `grep -n "PinHeader_01x05" spy-cam.kicad_sch | cut -c1-110; ls "C:/Program Files/KiCad/10.0/share/kicad/footprints/Connector_PinHeader_2.54mm.pretty/" | grep -c "PinHeader_01x05"`

```
4690:  (property "Footprint" "Connector_PinHeader_2.54mm:PinHeader_01x05_P2.54mm_Vertical" (at 50.0 55.08 0)
0
```

（PCB 上 J4 实际使用的封装在 `spy-cam.kicad_pcb:1478`，名为 `PinHeader_1x05_P2.54mm_Vertical`，与官方库一致。）

复现命令 `grep -n -o "Molex 47219 封装，尺寸接近\|10k C25804 缺货\|26 网络\|J3 的 MP 焊盘 1 条\|仅剩 J3 MP 1 条\|ERC 0 错误 / 1 警告\|9 行 BOM\|CPL 13/13\|录 2h+\|单块约录 1.1–1.5h" STATE.md`

```
9:J3 的 MP 焊盘 1 条
10:仅剩 J3 MP 1 条
17:录 2h+
50:Molex 47219 封装，尺寸接近
53:10k C25804 缺货
68:ERC 0 错误 / 1 警告
68:26 网络
71:9 行 BOM
71:CPL 13/13
73:单块约录 1.1–1.5h
```

复现命令 `python -X utf8 work/review-scratch/jlc_parts.py C15850,C14663,C262567,C91145,C3029440,C25803,C431540,C2913202,C82942,C25804,C15849`（抓取 jlcpcb.com 元件页，2026-12-05 20:47）

```
=== C15850 | title: CL21A106KAYNNNE | Samsung Electro-Mechanics | JLCPCB
=== C14663 | title: CC0603KRX7R9BB104 | YAGEO | JLCPCB
=== C262567 | title: AFC07-S24FCA-00 | JUSHUO | JLCPCB
=== C91145 | title: TF-01A | Korean Hroparts Elec | JLCPCB
=== C3029440 | title: WAFER-PH2.0-2PWB | XUNPU | JLCPCB
=== C25803 | title: 0603WAF1003T5E | UNI-ROYAL(Uniroyal Elec) | JLCPCB
=== C431540 | title: MSK12C02 | SHOU HAN | JLCPCB
=== C2913202 | title: ESP32-S3-WROOM-1-N16R8 | Espressif Systems | JLCPCB
=== C82942 | title: ME6211C33M5G-N | MICRONE(Nanjing Micro One Elec) | JLCPCB
=== C25804 | title: 0603WAF1002T5E | UNI-ROYAL(Uniroyal Elec) | JLCPCB
=== C15849 | title: CL10A105KB8NNNC | Samsung Electro-Mechanics | JLCPCB
```

11 个料号的型号全部对得上 BOM 里的值（1003 = 100k，1002 = 10k，106 = 10µF，104 = 100nF，105 = 1µF）。库存与库类型（`python -X utf8 work/review-scratch/jlc_one.py <料号>`，同一批抓取）：

| 料号 | 器件型号 | 库类型 | overseasStockCount | stockCount |
|---|---|---|---|---|
| C15850 | CL21A106KAYNNNE | base（基础料） | 8882607 | 0 |
| C14663 | CC0603KRX7R9BB104 | base | 33733436 | 0 |
| C15849 | CL10A105KB8NNNC | base | 14194642 | 0 |
| C25803 | 0603WAF1003T5E | base | 15417421 | 2284 |
| C25804 | 0603WAF1002T5E | base | 49985967 | 0 |
| C82942 | ME6211C33M5G-N | expand（扩展料） | 262662 | 0 |
| C2913202 | ESP32-S3-WROOM-1-N16R8 | expand | 41159 | 2749 |
| C262567 | AFC07-S24FCA-00 | expand | 25407 | 18951 |
| C91145 | TF-01A | expand | 105854 | 1 |
| C3029440 | WAFER-PH2.0-2PWB | expand | 287512 | 300 |
| C431540 | MSK12C02 | expand | 249049 | 2577 |

两个库存字段的含义没有核实（哪一个是贴片可用的实时库存），只能说明这些料号目前在嘉立创库内且不是零库存。

## 正确性核对用的连接表（来自 a.net）

| 外设脚 | 信号 | 模组 U1 脚 | GPIO | 备注 |
|---|---|---|---|---|
| J1-4 | CAM_SCL | 5 | 5 | 无外部上拉（A7） |
| J1-5 | CAM_SDA | 4 | 4 | 无外部上拉（A7） |
| J1-6 | CAM_VSYNC | 6 | 6 | |
| J1-7 | CAM_HREF | 7 | 7 | |
| J1-8 | CAM_PCLK | 8 | 15 | |
| J1-9 | CAM_XCLK | 9 | 16 | |
| J1-12 … J1-19 | CAM_D7 … CAM_D0 | 19,20,21,22,10,11,12,18 | 11,12,13,14,17,18,8,10 | |
| J1-20 | CAM_PWDN | 17 | 9 | |
| J1-21 | CAM_RST | 15 | 3 | 启动配置脚（A13） |
| J1-1、J1-24 | +3V3 | U2 脚 5 | — | 无就近电容（A1） |
| J1-2、3、22、23 | GND | | | |
| J1-10、J1-11 | 不连接 | | | 有不连接标志 |
| J2-1、2、3、5、7、8 | SD_D2、SD_D3、SD_CMD、SD_CLK、SD_D0、SD_D1 | 38、39、31、32、33、34 | 2、1、38、39、40、41 | 无外部上拉（A7） |
| J2-4、J2-6、J2-SH | +3V3、GND、GND | | | |
| J2 焊盘 9 | 不连接（官方名称 CD，卡检测） | | | 固件不用卡检测 |
| SW1-2（公共端） | SW_SIG | 35 | 42 | 经 R1 100k 上拉到 3V3 |
| SW1-3 | GND | | | 另一档接地 |
| SW1-1 | 不连接 | | | |
| J4-1、2、3、4、5 | +3V3、PROG_TX、PROG_RX、PROG_EN、GND | 2、37、36、3、1 | TXD0、RXD0、EN | 与自述一致 |

U1 上没有使用的脚：13/14（GPIO19/20，USB）、16（GPIO46）、23（GPIO21）、24（GPIO47）、25（GPIO48）、26（GPIO45）、27（GPIO0）、28–30（GPIO35/36/37）全部带不连接标志，没有被误连；GPIO26–32 在 N16R8 上不可用，符号里本来就没有引出。
EN 脚（U1 脚 3）上：R2 10k 接 3V3、C7 1µF 接地、J4-4 并联在上面，接法与开发方引用的数据手册建议（10k + 1µF）一致；模组内部已有上拉，R2 是冗余但无害。U2：脚 1 VIN 和脚 3 CE 都接 +BATT，脚 2 接地，脚 5 输出 +3V3，输入侧 C1 10µF + C2 100nF，输出侧 C3 10µF + C4 100nF。

## 维度覆盖声明

1. 需求一致性：**有条件通过**。"拨杆一开就录"由 SW1 + R1 + GPIO42 实现（拨杆只接 GPIO，不是电源开关，模组一直带电，关机靠固件轻睡眠）；"锂电直供、不充电"成立（J3 → U2 → 3V3，板上没有充电电路）；"J4 可烧录"的连线成立（3V3/TXD0/RXD0/EN/GND 五个焊盘网络正确，PCB 已同步）。遗留：J4 焊盘不贴件、夹具没买（A9）、无 IO0（A10）、续航与需求不符（A12）、电池防反接没有说明（A6）。
2. 电源树/架构：**有条件通过**。LDO 输入输出电容齐全（输入 10µF+100nF，输出 10µF+100nF），3V3 上共 2×10µF + 2×100nF；EN 的 10k + 1µF 接法与数据手册建议一致，R2 冗余但无害；ME6211 额定 500mA，嘉立创元件页描述里模组的电流标注是 355mA，余量够。遗留：电容离 U1 的 3V3 脚 15 mm（A1）、电池低压时 3V3 跟着掉且无欠压复位（A8）。ME6211 压差和电容下限没有独立核对原文（见"未验证项"）。
3. 正确性：**通过（连线层面）**。摄像头 D0–D7、PCLK、XCLK、VSYNC、HREF、SDA、SCL、PWDN、RESET 与模组引脚一一对应，没有占用 GPIO35/36/37，也没有占用 GPIO19/20；启动配置脚里 GPIO0、GPIO45、GPIO46 都没有连接，只有 GPIO3 接了摄像头复位（A13）；SD 的 6 根信号线直接接模组，没有外部上拉（A7），卡座检测脚（焊盘 9）不连接；拨杆三脚接法为"公共端 = 信号、一档接地、一档悬空"；J4 五个焊盘网络正确；模组未用脚全部有不连接标志。遗留风险都是"能不能稳定工作"级别的，不是"接错线"级别的。
4. BOM 一致性：**有条件通过**。原理图 15 个贴装元件的值、封装、料号与 BOM csv 逐项一致，CPL 与 BOM 位号集合一致（15 个）；11 个料号在嘉立创页面上查到的型号与 BOM 的值全部对得上；J2 的封装名 `microSD_TF-01A`、J3 的 `PH2.0-2P_WAFER-PH2.0-2PWB`、SW1 的 `SW_SPDT_MSK12C02` 与三种料的型号（TF-01A、WAFER-PH2.0-2PWB、MSK12C02）对应。遗留：J4 的封装名写错且"不贴"的意图没写进原理图（A3）、PCB 封装缺 LCSC 字段（A5）、官方封装数据的证据缺失（A2）。
5. 供应链：**通过（带保留）**。11 个料号都能在 jlcpcb.com 打开，5 个基础料、6 个扩展料，页面显示均有库存；两个库存字段的含义未核实。
6. 文档一致性：**不通过**。STATE.md 有 6 处过期描述（A11），续航与需求不符（A12），"官方封装数据"的证据文件是报错页（A2）。
7. ERC 现场重跑：**错误 0 条，警告 4 条**，4 条都是"在库中找不到封装"（J3、SW1、J4、J2），内容见证据附录。开发方"ERC 0 错误"的说法属实。

## 优先级路线图

- P0（下单前就要做，不改板）：A2 补齐三份官方封装数据并留档（或把嘉立创工程师的确认截图存档）；A6 在装配说明里加"插电池前量极性"一步；A9 定下烧录夹具并补进购物清单。理由：这三条决定板子到手后能不能顺利贴装和点亮，而且都不需要改板。
- P1（到货后第一件事）：A1 用示波器看 U1 焊盘 2 的 3V3 纹波和录像时的复位情况；A7 看摄像头和 SD 卡能否稳定识别；A8 把电池放到低压看是否可靠启动。任何一条不过，就进入下一版改板。
- P2（下一版改板）：A1 把 C5/C6 挪到 3V3 脚旁；A7 加 I2C/SD 上拉；A10 J4 加 IO0；A8 加欠压复位或固件低压关机；A3/A4/A5 修库表、封装名、LCSC 字段；A11/A12 改文档。

## 做得对的

- 原理图网表与 PCB 焊盘网络 107/107 一致，包括上一版出过问题的 J4 的 2、3、4 脚（证据见附录）。
- EN 脚现在有 10k 上拉 + 1µF 电容，且引到 J4，可用镊子短接复位进烧录。
- 摄像头和 SD 卡的引脚分配避开了 N16R8 上不可用的 GPIO35/36/37 和 USB 脚 GPIO19/20；启动配置脚 GPIO0/45/46 全部留空。
- 15 个贴装元件的值、封装、料号在原理图、BOM、CPL 三处一致；11 个料号全部有效且与型号对应。
- 没有充电电路这件事是明确决定并且真的没画，和需求一致。
- ERC 确实是 0 错误，DRC 0 错误、0 未连接，开发方的自述在这两项上属实。

## 未验证项

- 三个自制封装（J2、J3、SW1）的焊盘坐标是否与嘉立创官方数据一致：工程里的证据文件是 403 报错页（A2），我本人只从嘉立创接口取到了元件符号的引脚名称，没有取到焊盘数据，所以只能对照 PDF 图目测：SW1 三脚间距 1.5/3.0 mm、固定脚 1.2×0.7 mm 与图纸一致；J3 信号脚 1.0×3.5 mm、间距 2.0 mm 与图纸一致，固定脚的偏移没法目测确认；J2 九个触点 0.6×1.3 mm、间距 1.1 mm 与图纸一致，四个壳焊盘的位置没法目测确认。
- ME6211 的压差、对电容的最小要求、引脚定义：没有独立核对数据手册原文，只确认了原理图符号的引脚定义（1 VIN、2 VSS、3 CE、4 NC、5 VOUT）。
- ESP32-S3 数据手册中 EN 的 RC 建议、GPIO3 启动配置的含义、去耦电容的位置要求：本机没有 PDF 文本工具，没有读原文；A1、A8、A13 的判断依据是乐鑫在线硬件设计指南的公开页面（见文末来源），所以这三条都定为"推理·待实测"。
- 摄像头模组、SD 卡座是否自带 I2C/SD 上拉电阻，J3 上电池红线的朝向，pogo 夹或排针能否可靠接触 J4：都要实物验证。
- 两个嘉立创库存字段（overseasStockCount、stockCount）哪个是贴片可用的实时库存。
- PCB 布线、Gerber、坐标文件、外壳不在本报告范围内。

来源：
- [ESP32-S3 硬件设计指南 · 原理图设计（乐鑫官方）](https://docs.espressif.com/projects/esp-hardware-design-guidelines/zh_CN/latest/esp32s3/schematic-checklist.html)
- [ESP32 硬件设计指南 · 原理图设计（乐鑫官方，含电池供电需加电源监测的说明）](https://docs.espressif.com/projects/esp-hardware-design-guidelines/zh_CN/latest/esp32/schematic-checklist.html)
- [JLCPCB 元件页 C2913202](https://jlcpcb.com/partdetail/C2913202)、[C82942](https://jlcpcb.com/partdetail/C82942)、[C91145](https://jlcpcb.com/partdetail/C91145)，其余 8 个料号用同一地址格式
