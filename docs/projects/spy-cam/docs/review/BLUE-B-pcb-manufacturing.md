# spy-cam 蓝军评审 B：PCB 布线 + 制造文件

评审对象：`spy-cam.kicad_pcb`（12-05 20:11）、`output/` 待下单包。只读审查，未改任何项目文件；中间文件在 `work/review-scratch/`（`b-` 前缀），复现脚本 `rB1.sh`–`rB4.sh` 同目录。

## 缺陷总表

| 编号 | 级别 | 定级依据 | 一句话 | 维度 | 位置（文件:行号） |
|---|---|---|---|---|---|
| B1 | 🔴 | 实测 | J2(TF-01A)、SW1(MSK12C02) 各缺 2 个定位柱孔，整板 0 个非金属化孔，料装不到底 | 6 焊盘可制造性 | spy-cam.kicad_pcb:2028、spy-cam.kicad_pcb:3656、spy-cam.drl（4 个刀具全是 Plated） |
| B2 | 🟠 | 实测 | U1 内嵌天线 keepout 落在板外不生效；天线段 B.Cu 铺铜覆盖 325/481 个采样点，F.Cu 20 处、B.Cu 6 处走线/过孔 | 4 天线 keepout | spy-cam.kicad_pcb:1287 |
| B3 | 🟠 | 实测 | 自述"一致性仅剩 J3 MP 1 条"不实：现场重跑得 29 条 parity 警告 + 14 条 DRC 丝印警告 | 1 DRC/ERC | STATE.md:9 |
| B4 | 🟠 | 实测 | `output/spy-cam.step` 是 11-29 旧板（17 个元件实例，当前板 19 个），外壳干涉检查基于旧板 | 10 文档一致性 | output/spy-cam.step |
| B5 | 🟡 | 推理·待实测 | 铜到板边最小 0.200 mm，与工程自设下限相等，零余量 | 5 工艺下限 | spy-cam.kicad_pcb 走线 /CAM_PWDN (24.5,0.3)-(34.4,0.3) |
| B6 | 🟡 | 推理·待实测 | J4 烧录焊盘 Ø1.7 / 孔 1.0，环宽 0.35 mm，细 pogo 针尖可掉进孔里 | 6 焊盘可制造性 | spy-cam.kicad_pcb:1478 |
| B7 | 🟡 | 推理·待实测 | J2 封装原点比焊盘包围盒中心偏 1.69 mm，CPL 的 Mid X/Y 与嘉立创库原点是否重合未验证 | 8 BOM/CPL vs PCB | output/spy-cam-cpl-jlc.csv:10 |
| B8 | 🟡 | 推理·待实测 | +BATT 全程 0.2 mm（IPC-2221 估算约 0.74 A/10°C）；去耦电容离 U1 的 3V3 脚 16–22 mm | 2 载流与电源 | spy-cam.kicad_pcb 网络 +BATT 的 14 段走线 |
| B9 | 🟡 | 推理·待实测 | 6 处丝印压焊盘（J3 MP×2、J2 SH×2、SW1 MP×2）、4 处被板边裁切、4 处重叠 | 5 工艺下限 | work/review-scratch/b-drc.json |
| B10 | 🟡 | 实测 | 根目录 `.filled`（11-30，14 个元件）与 `output/spy-cam-gerber-v3.zip` 是过期文件，README 却称旧版已移走 | 10 文档一致性 | spy-cam.kicad_pcb.filled、output/spy-cam-gerber-v3.zip |
| B11 | 🟡 | 推理·待实测 | 14 个封装的库名缺库昵称、PCB 上缺 LCSC 字段，BOM 只能手写，后续易漂移 | 1 DRC/ERC | spy-cam.kicad_pcb:90 |

### B1 · 🔴 J2 与 SW1 各缺 2 个定位柱孔，整板没有任何非金属化孔

复现命令：`bash work/review-scratch/rB1.sh`

```
NPTH pads in spy-cam.kicad_pcb: 0
drill tools in v4 zip:
; #@! TA.AperFunction,Plated,PTH,ViaDrill T1C0.300 ; #@! TA.AperFunction,Plated,PTH,ComponentDrill T2C0.300 ; #@! TA.AperFunction,Plated,PTH,ViaDrill T3C0.400 ; #@! TA.AperFunction,Plated,PTH,ComponentDrill T4C1.000
pads on J2 / SW1 (number, attribute, drill):
  J2 [('1', 'SMD'), ('2', 'SMD'), ('3', 'SMD'), ('4', 'SMD'), ('5', 'SMD'), ('6', 'SMD'), ('7', 'SMD'), ('8', 'SMD'), ('9', 'SMD'), ('SH', 'SMD'), ('SH', 'SMD'), ('SH', 'SMD'), ('SH', 'SMD')]
  SW1 [('1', 'SMD'), ('2', 'SMD'), ('3', 'SMD'), ('MP', 'SMD'), ('MP', 'SMD'), ('MP', 'SMD'), ('MP', 'SMD')]
official JLC footprints (image.easyeda.com SVG, layer 12 = drill hole):
  f66711cfd33f4c908e1bafbce46c9bda : drill-hole circles (layer 12) = 2
  9a08f47f425f4bad84311d285e13676f : drill-hole circles (layer 12) = 2
```

- 触发条件：贴 C91145（TF-01A）和 C431540（MSK12C02）这两颗料。两颗料底部都有定位柱：
  - 嘉立创官方封装图（`image.easyeda.com/component_svgs/prod/` 上 C431540 的 `f66711cf…svg`、C91145 的 `9a08f47f…svg`）各画了 2 个钻孔圆（MSK12C02：孔 Ø0.76 / 焊盘 Ø0.90；TF-01A：孔 Ø0.80 / 焊盘 Ø1.00）。
  - 数据手册（`work/ds/C91145_TF-01A.pdf` 的 PCB Layout 标 "2-Ø1.00"，间距 8.00；`work/ds/C431540_MSK12C02.pdf` 第 1 页标 "2-Ø0.85"、柱子 "Ø0.75±0.1" 凸出壳底 0.55 mm）；LCSC 页面对 TF-01A 写明 "With Positioning Posts"。
- 后果：定位柱顶在板面上，元件被架高约 0.5 mm，TF-01A 的 9 个触点 + 4 个壳脚、MSK12C02 的 3 个引脚 + 4 个固定脚都悬在焊盘上方，回流焊焊不上。SD 卡座和拨动开关都会失效，且与上次被嘉立创退回的"料与焊盘不符"是同一类问题。开发方称按"嘉立创官方数据"重画，但 `work/ds/C3029440_easyeda.json`、`C431540_easyeda.json` 都只有 919 字节，内容是 CloudFront 403 错误页；焊盘坐标确实与官方一致（本次用官方 SVG 逐项核对过），只是把孔丢了。
- 修复方向：
  1. J2 加 2 个 NPTH（钻 0.8、焊盘 Ø1.0），J2 局部坐标 (-4.95, +3.70)、(+3.05, +3.70)，即板坐标 (17.05, 38.20)、(25.05, 38.20)，这两处现在只有 B.Cu 铺铜，无需挪线。
  2. SW1 加 2 个 NPTH（钻 0.75、焊盘 Ø0.9），局部 (±1.5, 0)，即板坐标 (40.0, 9.0)、(40.0, 12.0)；这里现有 /CAM_SDA、/SW_SIG、/CAM_PWDN 走线经过，需要先挪开。
  3. 改完重铺铜、重跑 DRC、重导 Gerber，并确认新钻孔文件里出现 NonPlated 刀具。

### B2 · 🟠 U1 内嵌天线 keepout 不生效，天线段下面有铺铜、走线和过孔

复现命令：`bash work/review-scratch/rB3.sh`

```
3 test GND tracks added (antenna section x9.25-15.25 / left of module / would-be keepout strip): items_not_allowed = 0
positive control, board-level keepout drawn over one test track: items_not_allowed = 1
  F.Cu: tracks/vias in rect: 20 ['TRACK(+3V3)@11.20,24.60', 'VIA(+3V3)@11.20,24.60', 'TRACK(/PROG_EN)@13.60,23.20', 'TRACK(/PROG_EN)@10.30,26.50', 'TRACK(/CAM_D3)@15.30,11.80', 'VIA(/CAM_D3)@15.30,11.80', 'TRACK(/CAM_RST)@13.40,13.60', 'VIA(/CAM_RST)@13.40,13.70', 'TRACK(/SD_CLK)@26.40,8.50', 'TRACK(/SD_D0)@16.10,17.40', 'TRACK(/SD_D1)@16.50,17.50', 'TRACK(/SW_SIG)@13.10,17.50'] | non-U1 pads in rect: [] | fill coverage on 0.5mm grid: 0/481
  B.Cu: tracks/vias in rect: 6 ['VIA(+3V3)@11.20,24.60', 'TRACK(+3V3)@10.60,24.60', 'TRACK(+3V3)@8.50,26.70', 'VIA(/CAM_D3)@15.30,11.80', 'VIA(/CAM_RST)@13.40,13.70', 'TRACK(/CAM_RST)@13.40,28.70'] | non-U1 pads in rect: [] | fill coverage on 0.5mm grid: 325/481
```

- 事实：U1（ESP32-S3-WROOM-1，位于 (22,15.5)、旋转 90°）的天线端在板的左侧，模组天线段占板坐标 x 9.25–15.25、y 6.5–24.5，正对左侧 12×8 凹口。U1 封装内嵌的规则区（`spy-cam.kicad_pcb:1287`）存的是局部坐标 (-15.75,-4)…(6.75,4)，pcbnew 读出的全局包围盒就是 x[-15.75,6.75]、y[-4,4]——在板外。在原型区和"若规则区生效应在的位置"各放 1 根测试走线，DRC 报 0 条 `items_not_allowed`；对照组（板级规则区压在同一根测试走线上）报 1 条，说明检查本身有效、内嵌规则区是死的。
- 后果：天线段下 B.Cu 铺铜覆盖率 68%（325/481），两层共有走线/过孔穿过，其中 +3V3 过孔 (11.2, 24.6)、/CAM_D3 过孔 (15.3, 11.8)、/CAM_RST 过孔 (13.4, 13.7) 就在模组天线段的边缘或正下方。固件目前没有用 Wi-Fi/BLE（`firmware/spy-cam` 里没有 WiFi/BT 调用），所以不阻断本次功能；但 Espressif 对天线下方禁铜的要求没满足，STATE.md:69 的"零 keepout 违规"是空真，以后改板也不会被 DRC 拦。丝印上没有 keepout 标注（板级图形只有 16 条 Edge.Cuts 线）。
- 修复方向：删掉失效的内嵌规则区，在板级新建覆盖 x ≤ 15.5 的 F.Cu + B.Cu 规则区（禁走线、过孔、铺铜），把 +3V3、/CAM_D3、/CAM_RST、/SW_SIG 等移出天线段，重铺铜，并在丝印标出 "ANTENNA KEEP-OUT"。

### B3 · 🟠 自述"原理图一致性仅剩 1 条"不实：现场重跑是 29 条 parity 警告 + 14 条 DRC 警告

复现命令：`bash work/review-scratch/rB2.sh`

```
发现 14 条违规项
发现 0 个未连接的项目
发现 29 个原理图一致性问题
errors  : 0
warnings: 43
unconnected_items: 0
violations       : {'silk_edge_clearance': 4, 'silk_overlap': 4, 'silk_over_copper': 6}
schematic_parity : {'footprint_symbol_mismatch': 14, 'footprint_symbol_field_mismatch': 14, 'net_conflict': 1}
```

- 事实：29 条 parity 警告 = 14 条 `footprint_symbol_mismatch`（C1–C6、J1–J4、R1、SW1、U1、U2 的 PCB 封装库名没带库昵称，如 `C_0805_2012Metric` 对 `Capacitor_SMD:C_0805_2012Metric`）+ 14 条 `footprint_symbol_field_mismatch`（同样这 14 个封装在 PCB 上缺 `LCSC` 字段）+ 1 条 `net_conflict`（SW1 焊盘 1 在 PCB 上无网络，原理图给的是 `unconnected-(SW1-A-Pad1)`，电气等价）。`STATE.md:9` 写"仅剩 J3 的 MP 焊盘 1 条历史警告"，`:10` 写 14 条丝印警告，`:11` 写 19 条；现场是 14 + 29。开发方说的"J3 MP"那 1 条其实是 DRC 的 `silk_over_copper`，不是 parity。
- 后果：STATE.md:8 自己记录了上次 Y6 事故的根因是"只统计了错误和未连接数"而漏看 parity；这次"0 错误 / 0 未连接"的口径仍然把 29 条警告留在视线外。R2、C7 的封装带完整库名和 LCSC 字段，其余 14 个没有，说明 PCB 没有整体从原理图同步过，BOM 只能手工维护（B11）。
- 修复方向：给 14 个封装补上库昵称，从原理图更新 PCB 把 LCSC 字段带到封装上，让 parity 归零；交付口径固定写"错误 / 警告 / 未连接 / parity"四个数。

### B4 · 🟠 `output/spy-cam.step` 是 11-29 的旧板，外壳干涉检查对的是旧布局

复现命令：`bash work/review-scratch/rB4.sh`

```
output/spy-cam.step  component_instances=17  bytes=2502036 mtime=2026-11-29 18:12
work/review-scratch/b-fresh.step  component_instances=19  bytes=2499978 mtime=2026-12-05 21:08
```

- 事实：当前板用 kicad-cli 现场导出的 STEP 有 19 个元件实例，交付目录里的 STEP 只有 17 个（少 R2、C7），文件日期 11-29 18:12，早于 11-30 的过孔/铺铜修改和 12-05 的 J2/J3/SW1 重画、J3 上移 2.5 mm / 左移 0.6 mm、C4 移位（STATE.md:10）。`output/README.md:13` 称该 STEP"已用于外壳干涉检查"。
- 后果（推理，未实测）：下壳 v5 和上盖 v5b 是对着旧板核的，电池接头 J3、SD 卡槽、拨动开关滑钮、J4 开口与外壳的相对位置都可能变了。
- 修复方向：重新导出 STEP，对 J3、J2、SW1、J4 四处重做干涉检查后再确认外壳。

## 维度覆盖声明

| 维度 | 结论 | 证据 |
|---|---|---|
| 1 DRC/ERC 现场重跑 | 0 错误 / 43 警告（14 DRC + 29 parity）/ 0 未连接；ERC 0 错误 / 4 警告（J2、J3、J4、SW1 的封装库链接找不到）。未连接 0 条，无可列。parity 29 条逐类见 B3 | `rB2.sh`、`work/review-scratch/b-erc.json` |
| 2 载流与电源路径 | 未发现问题（估算）。+3V3 44 段全是 0.3 mm，+BATT（J3→U2 的 VIN/CE→C1/C2）14 段全是 0.2 mm，GND 走线 0.3 mm；过孔 0.4 钻×77、0.3 钻×2。IPC-2221 外层公式、1 oz 铜估算：0.2 mm 约 0.74 A、0.3 mm 约 1.01 A（均为 10°C 温升），500 mA 峰值够用。余量小见 B8 | `work/review-scratch/b-tracks.py` |
| 3 铺铜与旧缺陷复发 | 未复发。当前 1 个 GND zone（B.Cu，已填充，3445 个顶点、1397.07 mm²），与现场重铺结果完全一致；v4.zip 的 B_Cu.gbr 有 1 个 G36 区域 + 3586 个 D01；旧包 `work/gerber-old` 的 B_Cu 只有 9912 字节、0 个区域。`.filled` 是 11-30 旧板（14 个元件、81 个过孔），不是当前板的填充结果 | `work/review-scratch/b-refill.py`、`b-filled-cmp.py` |
| 4 天线 keepout | 有问题，见 B2 | `rB3.sh` |
| 5 工艺下限 | 工程规则：线宽/线距 0.127、过孔 0.6/0.3、孔 0.3、铜到边 0.2、孔到孔 0.2。实测：最小线宽 0.127（/CAM_D1，9 段），最小过孔钻 0.3（Ø0.6，2 个），最小 PTH 焊盘 Ø0.6（钻 0.3，U1 散热孔 11 个），最小 SMD 焊盘宽 0.3（J1），铜到板边 0.200（B5），丝印压焊盘 6 处（B9）。Edge.Cuts 16 段首尾相接，中心线包围盒 44×42，但不是矩形：四角各切掉 3.6×3.6，左侧有 12×8 凹口；线宽 0.15 | `work/review-scratch/b-edge.py`、`b-tracks.py`、`b-zone.py` |
| 6 焊盘可制造性 | J4：5 个 PTH，Ø1.7（1 号为方形）、钻 1.0、间距 2.54（B6）。J2：信号 0.6×1.3、壳 1.2×1.4 与 1.2×2.0；J3：信号 1.0×3.5、焊耳 1.5×3.5；SW1：信号 0.6×1.524、固定脚 1.2×0.7。以上全部在 F.Cu + F.Mask + F.Paste。J2/J3/SW1 的焊盘坐标、SW1 的引脚编号与嘉立创官方封装图一致，唯独少了定位柱孔（B1）。U1 散热焊盘 3.9×3.9 没有锡膏层，与 KiCad 库一致 | `work/review-scratch/b-pads.txt`、`b-fp-glob.py` |
| 7 制造包一致性 | 成立。v4.zip 的 11 个文件与当前 PCB 现场重导逐文件比较，时间戳归一后全部相同 | `work/review-scratch/b-gerber-cmp.txt` |
| 8 BOM/CPL vs PCB | 位号三方一致：BOM 15 = CPL 15 = PCB 贴片 15，J4（插件）两边都没有，无多无漏。CPL 的坐标和旋转与 `kicad-cli pcb export pos` 逐行相同；辅助原点为 (0,0)，加不加 `--use-drill-file-origin` 结果相同；Gerber、钻孔、CPL 共用同一坐标系。原点偏移风险见 B7 | `work/review-scratch/pos/` |
| 9 BOM/CPL 格式 | 表头与嘉立创模板一致（`Comment,Designator,Footprint,LCSC Part #`、`Designator,Mid X,Mid Y,Layer,Rotation`），层名 Top，无需"不贴"标注 | `output/spy-cam-bom-jlc.csv`、`spy-cam-cpl-jlc.csv` |
| 10 文档一致性 | README 称 v4 为当前版，属实；v3.zip 应清理（B10）；STEP 过期（B4） | B4、B10 |

## 路线图

- P0（下单前必须做）：B1 补 4 个定位柱孔，重铺铜、重跑 DRC、重导 Gerber 和钻孔。
- P1（下单前应做）：B4 重导 STEP 并复核外壳；B3/B11 同步原理图到 PCB、parity 归零；B2 建板级天线规则区并挪线；B7 上传 CPL 后在嘉立创预览里核对 J2 的落点，或恢复购买方向确认服务（STATE.md:8 写改选免费项，README:37 仍建议选 10 元确认，两处口径需统一）。
- P2（可随后续版本）：B5 铜到边留到 0.3 mm；B6 评估 pogo 针尖直径；B8 +BATT 加宽到 0.3 mm、去耦电容靠近 U1；B9 清理丝印；B10 清理 `.filled` 和 v3.zip。

## 做得对的

- v4.zip 与当前 PCB 逐字节一致，BOM、CPL、PCB 三方位号一致，坐标原点统一。
- B.Cu 铺铜在当前板和 v4 中都在，且填充数据是最新的。
- 线宽、过孔、钻孔、焊盘都在嘉立创 2 层工艺下限之内；+3V3 和 GND 用 0.3 mm。
- J2、J3、SW1 重画后的焊盘坐标与嘉立创官方封装一致，修正了上次选错料的问题。

## 未验证项

- 嘉立创对 0.200 mm 铜到板边的实际判定（B5）。
- 嘉立创库封装的原点与 KiCad 封装原点是否重合（B7），只对 J2 有可见偏移风险，其余 14 个贴片件原点都在焊盘包围盒中心。
- J4 对 pogo 针的实际接触可靠性（B6）。
- U2（ME6211，SOT-23-5）在 500 mA 峰值下的发热，属原理图范围，未评估。
- J1 的嘉立创官方封装把信号脚排在距固定脚 1.9 mm 处，KiCad 库是 2.35 mm，差 0.45 mm，未判定谁对。
- 各 LCSC 料号的库存和是否基础库，未核对。
