# MiniCam2 第四轮审核报告（BOM + 原理图，2026-11-23）

## 结论

**仍不通过，不能进入布局。**

第四轮有真实进步：

- J1 封装链接已从 `Connector_FFC-FPC:` 改为 `MiniCam:`，现场 ERC 的 `footprint_link_issues` 已归零；
- 旧 BOM 已移入 `audit/archive/`，根目录只剩一个 BOM；
- J3.SH 已接 GND；
- BAT_ADC 已接到 U1 pin8 / GPIO4，R14/R15=120k、C10=100nF；
- C6 已从 100nF 改为 1uF；
- MPN/厂商已写入 design.json 和原理图属性，37/37；
- SW1 符号语义已改成 pin2=COM，网表 `BAT→SW1.2`、`VIN_SYS→SW1.1` 正确；
- 现场 ERC 0 error / 218 warning；60 网络与交付网表逐节点一致；
- 分析器 0 error / 1 warning（仅“没有 datasheets 目录”），USB 5 pass / 0 fail。

但是，**上一轮最核心的 SW1 封装并没有真正修对**：焊盘数量从 3 变成 7 了，但焊盘的相对位置仍然是错的。另外，新 BOM 的格式会导致 JLC/普通 CSV 解析失败。

当前口径：**BOM + 原理图数字层仍未通过；不进入布局。**

---

## 一、现场证据

```bash
kicad-cli sch erc -o audit/live/erc_r4_audit.rpt MiniCam2.kicad_sch
kicad-cli sch export netlist -o audit/live/minicam2_r4_audit.net MiniCam2.kicad_sch
kicad-analyzer analyze_schematic.py MiniCam2.kicad_sch --stage schematic
```

| 项目 | 结果 |
|---|---|
| ERC | 0 error / 218 warning |
| warning 构成 | 210 off-grid + 7 lib_symbol + 1 lib_symbol_mismatch |
| footprint_link | **0** ✅ |
| 网络数 | 60（比上轮少 1：新增 BAT_ADC，移除 2 个未连接网络） |
| 现场网表 vs 交付网表 | 逐节点 0 差异 |
| BOM | 37 行数据（但首行是注释，见 S0-2） |
| 分析器 | 30 findings（0 error / 1 warning / 29 info），USB 5 pass |
| 测试点 | 0 |
| datasheets 目录 | 不存在；分析器 DS-002 警告 |

---

## 二、硬阻断（S0）

### S0-1 SW1 封装：焊盘数量对了，相对位置仍然错

**本轮封装的实际内容**

`_toolchain/libs/custom/MiniCam.pretty/SW_SPDT_MK-12C02-G020.kicad_mod`：

- 3 个信号焊盘：`0.9×1.25mm`，位置 `x=-1.5 / 0 / +1.5`，等间距 1.5mm；
- 4 个机械焊盘：`0.8×0.93` / `0.8×1.6`，位置 `x=±3.2`，`y=±1.6`；
- courtyard `7.8×4.2mm`；
- 没有定位孔。

**数据手册的实际焊盘图**

C963206 / MK-12C02-GXXX 的 `P.C.B LAND DIMENSION`：

- 信号焊盘尺寸 `0.9×1.25mm` 是对的；
- 但三个信号焊盘的间距**不是等间距 1.5mm**：
  - 左—中：`1.5mm`；
  - 中—右：`3.0mm`；
  - 总跨：`4.5mm`，不是 3.0mm；
- 4 个机械焊盘不是以信号焊盘为中心上下对称：
  - 以中间信号焊盘为原点，左侧机械脚约在 `x=-3.0mm`，右侧约在 `x=+4.5mm`；
  - 上下两排机械脚都在信号焊盘的**同一侧**（约 `y=+1.05mm` 和 `y=+3.31mm`），不是 `±1.6mm`；
- 水平尺寸链 `0.8 + 1.9 + 3 + 1.9 + 0.8 = 8.4mm`，机械焊盘外沿总宽约 8.4mm；当前封装只有 7.2mm；
- 焊盘图中间还有两个定位圆（约 3mm 间距），当前封装完全没有。

**判定**

- 第三个信号端子偏 `1.5mm`；
- 右侧机械脚偏约 `1.3–1.5mm`；
- 机械脚的 Y 方向关系完全不对：实物是“两排都在端子上方”，当前是“跨在端子两侧”；
- courtyard 宽度 `7.8mm` 小于实际机械焊盘外沿 `8.4mm`；
- 结论：**仍然焊不上这个开关**。这不是“首件再核对”的风险，是数据手册已经能判定的几何错误。

**证据图**

- 现场叠加图：`audit/live/sw1_team_vs_datasheet.png`（红=数据手册实测焊盘中心，蓝=当前封装焊盘中心，按中间信号焊盘对齐）；
- 叠加图上可以直观看到：当前 S3 在 +1.5mm，数据手册在 +3.0mm；当前机械脚在 ±1.6mm，数据手册两排都在信号焊盘上方。

**修复**

1. 按数据手册重新定义焊盘坐标：
   - 信号焊盘：`x=-1.5 / 0 / +3.0`（以中间脚为 0）；
   - 机械焊盘：左侧约 `-3.0mm`，右侧约 `+4.5mm`；两排 Y 坐标按数据手册的 `3.2mm` 尺寸链重新计算，不要再用 `±1.6`；
   - courtyard 至少覆盖 `8.4mm` 宽的实际焊盘外沿，再加 0.2–0.25mm 余量；
2. 确认两个定位圆是否为 NPTH 定位孔；若是，增加 2 个 NPTH；若不是，在封装/ICD 中写明它们的含义。
3. 用 1:1 打印叠图或实物卡尺复核，不能只用“pcbnew 能加载”当证据。
4. 重新生成网表/ERC，并在布局 DRC 中检查 courtyard。

**验收**

- 焊盘中心坐标与数据手册叠图重合；
- 第三个信号端子中心在 +3.0mm，不是 +1.5mm；
- 4 个机械脚在正确的一侧；
- courtyard 覆盖实际外沿；
- 1:1 实物/打印叠图通过。

---

### S0-2 当前 BOM 首行是注释，标准 CSV 解析错位；JLC 上传未验证

**证据**

`BOM_JLC_V1.csv` 第一行是：

```text
# MINICAM2 唯一有效 BOM / 由 design.json 生成(SSOT) / 生成于第四轮 2026-11-23
位号,值,封装,立创料号,库状态,MPN,厂商
U1,...
```

用标准 `csv.DictReader` 读取时：

- 第一行被当成表头；
- 实际表头 `位号,值,...` 被当成数据行；
- 结果：38 行、1 个唯一 LCSC、0 个有效 MPN。

这不是“显示问题”。标准 CSV 解析已经错位；JLC/贴片厂的 BOM 上传器通常默认第一行是列名，首行注释可能导致列映射失败。需要用 JLC 的 BOM 上传预览实测确认；在确认前不能算通过。你们自己的解析器可能跳过了注释，但交付物不能依赖“解析器会跳”。

**另外两个 BOM 数据问题**

- R14/R15 的 MPN 写成 `0402WGF1203TCE(120k)`，括号和“120k”不是 MPN 的一部分；应改成 `0402WGF1203TCE`。
- 报告说“BOM 由 design.json 生成”，但项目里没有 `gen_bom.py` 或等价脚本；`gen_schematic.py` 只生成 `design.json`，不生成 BOM。当前 BOM 实际上是手工/一次性产物，无法复现。

**修复**

1. 删除 BOM 首行注释，让 `位号,值,封装,...` 成为第一行；如果一定要写版本信息，放到单独的 `BOM_README.txt` 或 `project.json`。
2. 使用 JLC 的 BOM 模板列名（或至少保证第一行是纯表头）。
3. R14/R15 MPN 去掉 `(120k)` 注解。
4. 把 BOM 生成脚本纳入项目（如 `gen_bom.py`），由 `design.json` 生成 CSV；生成后自动校验 37 行、37 个 MPN、无重复位号。
5. 修好后重新计算 SHA-256，并更新 `project.json`/`audit/bom_sha256.txt`。

**验收**

- `csv.DictReader` 直接读取：37 行、列名正确、37 个 MPN；
- JLC BOM 上传预览能识别 37 个位号；
- 生成脚本可重复运行，输出与 BOM 一致。

---

## 三、布局前必须闭环（S1）

### S1-1 低电阈值 3.4V 低于 LDO 最低稳压 3.55V

**证据**

- ICD 第 3 节：`低电阈值建议 3.4V（ADC 1.7V）`；
- ICD 第 6 节：`AP2112K 250mV@600mA，最低稳压电池约 3.55V`；
- `project.json` K5：`BAT_ADC在3.4V前停录`。

**判定**

- 3.4V 已经低于 600mA 峰值下的 3.55V 最低稳压点；
- 固件在 3.4V 才停录时，3.3V 轨道可能已经在 dropout/跌落，SD 写入和摄像头可能先失效；
- 这是“停录阈值”和“LDO 能力”自相矛盾。应该反过来：先保证 3.3V 稳定，再停录。

**修复**

- 把低电阈值改到 **3.6–3.7V**（例如 3.65V）+ 0.1V 迟滞；
- 或者把 LDO 换成低压差/ buck，让 3.4V 仍能稳压；
- 在 ICD 和 `project.json` K5 中统一阈值，不要一处 3.4、一处 3.55。

---

### S1-2 电池分压器常接 BAT，关机后仍持续耗电 17.5µA

**证据**

- 网表：`R14.1=BAT`，`R14.2=BAT_ADC`，`R15.2=GND`；
- 120k+120k 分压，4.2V 时电流 `4.2/240k = 17.5µA`；
- 这个分压器在 SW1 之前，关机后仍然耗电。

**判定**

- 120mAh 电池：17.5µA × 24h = 420µAh/天，约 **0.35%/天、10.5%/月**；
- 设备关机存放一个月，电池会明显掉电；对 120mAh 小电池不能忽略；
- 报告里“比 1M 略耗电”说得太轻，实际是关机静态功耗的主要来源之一。

**修复（二选一）**

1. 把 R14 上端从 `BAT` 改到 `VIN_SYS`（开关之后）：开机才测量，关机不漏电；固件只需在运行时读电池电压。
2. 保留 BAT 采样，但改用更高阻值（如 1M/1M，2.1µA）或加一个 GPIO 控制的高侧开关，测量时短暂开启。

另外，120k/120k 的戴维南源阻抗是 60k；ESP32-S3 ADC 建议源阻抗更低。C10=100nF 可以帮助慢速采样，但固件必须做校准和多次平均。建议在 ICD 写明采样率、校准方法和误差范围。

---

### S1-3 J1 MP / J2 10-11 / J4 MP 仍未进入符号

**证据**

- J3.SH 已接 GND（已修）；
- J1 封装有 2 个 MP，J2 封装有 10/11，J4 封装有 MP；
- 但 `J1`/`J2`/`J4` 符号仍只有信号脚，网表里没有这些机械/屏蔽脚；
- ICD 第 5 节把它们列为“布局阶段必做”。

**判定**

- 这是“已知转交”，不是“已闭环”；
- 如果布局时直接把封装放上去，这些焊盘没有网络，DRC 会报未连接；如果手工在 PCB 里补 GND，又会和原理图网表不一致；
- 对 J1 FPC 的 2×MP、J2 的屏蔽脚，最好在符号里加 MP/SHIELD 脚并接 GND（或明确 no-connect），这样网表和 PCB 一致。

**修复**

- 在符号中增加机械/屏蔽脚：
  - J1：2×MP → GND；
  - J2：10/11 → GND；
  - J4：MP → 按实物确认后 GND 或 no-connect；
- 或者，如果确定只做机械固定、不接地，在符号中加 no-connect 标记并在 ICD 写明；
- 不要留到布局阶段靠手工改 PCB。

---

### S1-4 符号库表仍缺 3 个库，ERC 还有 7 条 lib_symbol 告警

**证据**

- `sym-lib-table` 只有 5 个库：Device、Connector、Connector_Generic、Battery_Management、Regulator_Linear；
- ERC 仍报：
  - `power` 缺 3 条（PWR_FLAG）；
  - `Switch` 缺 3 条（SW2/SW3 的 SW_Push）；
  - `Espressif` 缺 1 条（U1）；
- 另有 1 条 `lib_symbol_mismatch`：`AP2112K-3.3` 与 `Regulator_Linear` 库中符号有差异。

**判定**

- `fp-lib-table` 已经修好，`footprint_link_issues=0`，这是真进步；
- 但符号库还没配齐，ERC 的“符号与库一致”校验仍不完整；
- 这不影响当前网表连通性，但不满足“可复现、可复核”的要求；
- AP2112K 的 mismatch 需要确认是属性差异还是引脚差异，不能一句“配置提示”带过。

**修复**

- 把 `power`、`Switch`、`Espressif` 加入 `sym-lib-table`（指向 `kicad-symbols-master` 或自定义符号库）；
- 检查 AP2112K 的嵌入符号与库符号的引脚定义，确认 pin4 是 NC、pin3 是 EN；
- 重跑 ERC，目标是 `lib_symbol_issues=0`、`lib_symbol_mismatch=0`。

---

### S1-5 `project.json` 仍保留旧拓扑/旧料号描述

**证据**

- D3：`二极管OR隔离，USB只充电`——当前已删 D2/D5，无二极管；
- D13：`U3 C51186→C23380830`——当前是 C51118（D18 已纠正，但 D13 未标 superseded）；
- D16：`建3脚符号+封装`——当前是 7 焊盘封装（D19 已纠正，但 D16 未标 superseded）；
- `audit.live_erc` 写 220 warning，现场是 218；
- `audit.reviewer_report` 仍指向第一轮报告。

**判定**

- 报告说 S1-4“全部重写”，实际 `project.json` 仍有多处旧描述；
- 这个项目以 `project.json` 为决策日志，未来 agent 读到 D3/D13/D16 会得到错误结论；
- 属于 SSOT 漂移，不是文字瑕疵。

**修复**

- 把 D3/D13/D16 标为 `superseded_by_D17/D18/D19`，或直接改成当前事实；
- 更新 audit 字段的 ERC 数量和 reviewer_report；
- 增加一条“BOM 首行必须是表头”的发布规则，避免再犯。

---

### S1-6 电池采样和低电策略还没有固件接口定义

**证据**

- ICD 只写了“BAT_ADC=GPIO4，ADC 读值×2，阈值 3.4V”；
- 没有写 ADC 衰减、参考电压、采样周期、滤波/平均、迟滞、低电后行为（停录/关机/闪灯）；
- 没有写电池 PCM 截止电压和 3.3V 轨的最低工作电压之间的关系。

**判定**

- 硬件接口有了，但固件契约还不完整；
- 3.4V 阈值与 3.55V dropout 冲突（见 S1-1）；
- 这会直接导致首件固件行为不确定。

**修复**

- 在 ICD 增加“电池监测契约”：
  - ADC 通道、衰减、参考；
  - 采样周期和平均次数；
  - 低电阈值 3.6–3.7V、迟滞 0.1V；
  - 低电动作：先停 SD 写入、再提示、最后关机；
  - 与 PCM 截止电压的关系。

---

## 四、其他问题（P1/P2）

| 项 | 证据 | 建议 |
|---|---|---|
| R14/R15 MPN 带注解 | `0402WGF1203TCE(120k)` | 改为纯 MPN `0402WGF1203TCE` |
| datasheet 字段是首页 | U2/U3/J1/J2/J3/J4/SW1/D6 多为 `https://www.szlcsc.com/` | 放真实 PDF/链接；分析器 DS-002 仍报“无 datasheets 目录” |
| 充电电流口径不一致 | 分析器按 `1200/Rprog` 算 120mA；ICD 写 90mA | 用 TP4057 原厂表核对；120mAh 电池 90–120mA 都可接受，但文档要统一 |
| 0 个测试点 | 分析器 | 至少加 3V3、BAT、VIN_SYS、GND、EN、BOOT、UART TX/RX、USB D+/D- 测试点 |
| 210 条 off-grid | ERC | 生成器对齐 1.27/2.54mm 网格；不影响电气，但影响可编辑性 |
| AP2112K mismatch | ERC | 确认 pin3=EN、pin4=NC 与库一致 |
| 20/20 断言不可复现 | 报告写“20/20 PASS”，项目里没有断言脚本或输出文件 | 把断言脚本和 20 条结果放进 `audit/live/`，或删掉这个数字 |
| 无卡检测/UART 备份口 | J2 pin9、GPIO43/44 未接 | 固件需处理无卡；建议加 UART 测试点 |
| D6 7V standoff | C110753 | TP4057 abs max 约 6.5V；确认 7V 是否足够，必要时换 5.5–6V USB TVS |

---

## 五、第四轮已真实闭环的项（应保留）

| 项 | 证据 | 评价 |
|---|---|---|
| J1 封装链接 | 网表/BOM 均为 `MiniCam:AFC01...`；ERC footprint_link=0 | ✅ 真修 |
| 旧 BOM 隔离 | 根目录仅 `BOM_JLC_V1.csv`；旧版在 `audit/archive/` | ✅ 真修 |
| BOM 哈希 | `7aa72732...789de` 与实际 SHA-256 一致 | ✅ 真修 |
| J3.SH 接地 | 网表 `J3.SH=GND` | ✅ 真修 |
| BAT_ADC 接口 | `R14/R15/C10`，U1 pin8，网表 `BAT_ADC` | ✅ 硬件接口已加（阈值需改） |
| C6 EN 电容 | 1uF，约 10ms | ✅ 顺手修 |
| MPN 入 SSOT | design.json 37/37 有 MPN；原理图 37 个 MPN 属性 | ✅ 形式闭环（datasheet 质量待提高） |
| 封装可解析 | 37/37 封装文件存在；fp-lib-table 135 条路径有效 | ✅ 文件级闭环（SW1 几何另计） |
| 电气拓扑 | 60 网络与交付网表 0 差异；USB 5 pass | ✅ 真修 |
| ERC | 0 error；footprint_link=0 | ✅ 电气连通性成立 |

---

## 六、放行条件（全部满足才可进入布局）

1. **SW1 封装按数据手册重画并叠图通过**：信号焊盘 `-1.5/0/+3.0`，机械脚左侧约 `-3.0`、右侧约 `+4.5`，两排同侧；courtyard ≥8.4mm 宽；确认/增加 2 个定位孔。
2. **BOM 首行改为表头**：标准 CSV 解析 37 行、37 MPN；R14/R15 MPN 去注解；增加可复现的 BOM 生成脚本。
3. **低电阈值改到 3.6–3.7V**，与 AP2112K 3.55V dropout 留余量；同步 ICD/project.json K5。
4. **电池分压器改为 VIN_SYS 供电或高阻值**，消除关机 17.5µA 漏电；写明 ADC 校准。
5. **J1 MP / J2 10-11 / J4 MP 进符号**（GND 或 no-connect），不要留到 PCB 手工补。
6. **sym-lib-table 补齐 power/Switch/Espressif**，ERC 库告警归零；处理 AP2112K mismatch。
7. **project.json 旧条目标 superseded**；reviewer_report 指向最新；ERC 数量改成实际 218。
8. **重跑验收**：ERC 0 error、60 网络、BOM 37 行可被 CSV 解析、分析器 0 error、SW1 叠图通过。

完成后再做第五轮审核；本轮 **不进入布局、不打样、不下单**。

---

## 附录：SW1 数据手册 vs 当前封装（关键差异）

| 项目 | 数据手册 C963206 | 当前封装 | 判定 |
|---|---|---|---|
| 焊盘总数 | 7 + 2 个定位圆 | 7 | ⚠ 数量对，定位孔缺 |
| 信号焊盘 1–2 | 1.5mm 间距 | 1.5mm | ✅ |
| 信号焊盘 2–3 | **3.0mm 间距** | 1.5mm | ❌ 差 1.5mm |
| 信号总跨 | 4.5mm | 3.0mm | ❌ |
| 左机械脚 | 约 -3.0mm | -3.2mm | ≈ |
| 右机械脚 | 约 +4.5mm | +3.2mm | ❌ 差约 1.3mm |
| 机械脚 Y | 都在信号焊盘同一侧（约 +1.05/+3.31） | ±1.6mm（跨两侧） | ❌ |
| 机械脚外沿总宽 | 约 8.4mm | 7.2mm | ❌ |
| courtyard | ≥8.4×4.2mm | 7.8×4.2mm | ❌ 宽度不足 |
| 定位孔 | 2 个（约 3mm 间距） | 0 | ❌/待确认 |

数据手册来源：LCSC C963206 产品页附带 PDF（MK-12C02-GXXX，G-Switch），`P.C.B LAND DIMENSION`。
现场叠加图：`audit/live/sw1_team_vs_datasheet.png`。