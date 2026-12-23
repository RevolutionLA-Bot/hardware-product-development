# MiniCam2 第三轮审核报告（BOM + 原理图，2026-11-22）

## 结论

**仍不通过，不能进入布局。**

第三轮的真实修复成立：

- `CAM_D4` 已从 GPIO45 移到 GPIO39；
- 摄像头默认态已改为 PWDN 上拉 / RESET 下拉；
- D2/D5 已删除，USB 不再直供系统；
- U3 已换回 Diodes 原厂 C51118；
- ICD v3 引脚表与现场网表一致；
- ERC 0 error，61 个网络与交付网表完全一致；
- BOM 34 行与 design.json 34 个位号一致。

但本轮发现 **3 个硬阻断** 和 **8 个布局前必须闭环的问题**。其中最关键的是：

> **SW1 选的是 7 焊盘的 C963206，但现有封装只有 3 个焊盘，而且焊盘间距、尺寸、机械固定脚全部与数据手册不符。这块板现在焊不上这个开关。**

这不是“首件再核对”的风险，是已经可以用数据手册判定的封装错误。上一轮报告里“KiCad 加载验证通过”只能证明文件语法没坏，不能证明焊盘几何正确。

本轮范围仅 BOM + 原理图。没有 PCB、DRC、Gerber、外壳、固件，不下打样/下单结论。

---

## 一、现场证据

```bash
# 现场 ERC
kicad-cli sch erc -o audit/live/erc_r3_audit.rpt MiniCam2.kicad_sch

# 现场网表
kicad-cli sch export netlist -o audit/live/minicam2_r3_audit.net MiniCam2.kicad_sch

# 交付网表对比
diff <(标准化 audit/live/minicam2_r3_audit.net) <(标准化 minicam2.net)
```

结果：

| 项目 | 结果 |
|---|---|
| ERC | 0 error / 268 warning |
| warning 构成 | 199 off-grid + 37 lib_symbol + 32 footprint_link |
| 网络数 | 61 |
| 现场网表 vs 交付网表 | 0 差异 |
| BOM | 34 行，18 个唯一 LCSC，34/34 位号与 design.json 一致 |
| 分析器 | 30 findings（2 error / 28 info），USB 5 pass / 0 fail |
| 测试点 | 0 |
| 数据手册覆盖 | 0/20（分析器口径） |
| MPN 覆盖 | 0/34（分析器口径，MPN 只在 BOM CSV 里，不在原理图属性里） |

分析器的 2 个 error 是 `DS-001`（无数据手册）和 `SS-001`（MPN 覆盖 0）。它们不是电气错误，但说明“可追溯性”和“独立复核”还不成立。

---

## 二、硬阻断（S0）

### S0-1 SW1 封装与 C963206 实物不符，当前无法贴装

**证据**

- BOM 第 9 行：`SW1 = C963206 / MK-12C02-G020 / G-Switch`。
- LCSC 页面：封装 `SMD, 6.6x1.4mm`、`1A @ 6V`、`SPDT`。
- 立创数据手册（C963206，扫描版 PDF，但焊盘图可读；型号 MK-12C02-GXXX，G020 高度 2.0mm）明确给出 **7 个焊盘**：
  - 3 个端子焊盘：`0.9 × 1.25mm`，间距 `1.5mm`，外侧总跨 `3mm`；
  - 4 个机械固定焊盘：宽 `0.8mm`，上排高 `0.93mm`，下排高 `1.6mm`，上下中心跨 `3.2mm`；
  - 本体 `6.6 × 2.7mm`，G020 高度 `2.0mm`。
- 当前封装 `_toolchain/libs/custom/MiniCam.pretty/SW_SPDT_MK-12C02-G020.kicad_mod`：
  - 只有 3 个焊盘；
  - `0.7 × 1.2mm`；
  - 间距 `2.2mm`（x = -2.2 / 0 / +2.2）；
  - 没有 4 个机械固定焊盘；
  - courtyard 只有 `7.2 × 2.2mm`；
  - 文件第 3 行自己写着：`PAD GEOMETRY BASED ON LCSC PACKAGE DESCRIPTION - VERIFY AGAINST REAL PART BEFORE PRODUCTION`。

**判定**

- 端子间距 `2.2mm` vs 实物 `1.5mm`，每个端子偏 `0.7mm`；
- 缺 4 个机械固定脚，开关没有机械锚定；
- courtyard 高度 `2.2mm` vs 实际焊盘跨度约 `4.2–4.5mm`，会与相邻器件重叠；
- 焊盘尺寸 `0.7 × 1.2` vs 数据手册 `0.9 × 1.25`；
- 这不是“可能不兼容”，是 **焊盘位置对不上，无法回流焊**。

**符号语义也有错**

- `SW_SPDT.kicad_sym` 第 60 行描述：`pin1=COM(BAT), pin2=NO(VIN_SYS), pin3=NC`。
- 数据手册电路图显示：**中间端子是 COM**，左右两端是 A/B 两个 throw。
- 当前网表 `BAT→pin1`、`VIN_SYS→pin2`、`pin3=NC` 在“pin2 是中间端子”的前提下功能上仍能工作（BAT 在 throw，VIN_SYS 在 COM，另一个 throw 悬空），但符号语义写反了。以后任何人按 `pin1=COM` 去改电路都会踩坑。
- 必须把符号/封装/ICD 的语义统一成实际端子顺序，并用实物万用表确认“哪两个脚在拨到 ON 时导通”。

**修复**

1. 按数据手册 `P.C.B LAND DIMENSION` 重画 7 焊盘封装：
   - 3 个端子：`0.9 × 1.25mm`，`1.5mm` 间距；
   - 4 个机械脚：按 `0.8 / 0.93 / 1.6 / 3.2mm` 画；
   - courtyard 按实际焊盘外扩，至少覆盖 `7.8 × 4.2mm`；
   - 明确 pad 编号：建议 `1=左 throw`、`2=COM`、`3=右 throw`、`4–7=机械脚`。
2. 机械脚是否接地必须先确认。若外壳与端子导通，接地会短路；若外壳绝缘，可接地或悬空。用实物万用表验证后再决定。
3. 更新 `SW_SPDT.kicad_sym` 的 pin 名称/描述，改成 `1=NO(BAT), 2=COM(VIN_SYS), 3=NC`（或按实际编号），不要再写 `1=COM`。
4. 用实物或 1:1 打印图做 1:1 叠图，确认端子和固定脚都对得上。
5. 重跑 ERC/网表；布局前用 DRC 检查 courtyard 是否与相邻器件冲突。
6. 因为 courtyard 从 `2.2mm` 高变成约 `4.2mm` 高，**25×25 的面积/高度预算要重算**，不能继续引用 76% 利用率。

**验收证据**

- 封装焊盘数 = 7；
- 端子间距 = 1.5mm；
- 机械脚 4 个；
- 1:1 打印叠图照片；
- 实物导通/极性记录；
- ERC 中 SW1 无 footprint 链接错误；
- 布局 DRC 中 SW1 courtyard 不与其他器件重叠。

---

### S0-2 J1 的封装库链接断了，布局会找不到 FPC 座

**证据**

- BOM 第 5 行：`J1` 的封装是 `Connector_FFC-FPC:AFC01-S24FCC-00_1x24-1MP_P0.50mm_Horizontal`。
- 标准库 `_toolchain/libs/kicad-footprints-master/Connector_FFC-FPC.pretty` 里没有 `AFC01...`，只有 Hirose FH12、Molex、TE 等。
- 实际自定义封装在 `_toolchain/libs/custom/MiniCam.pretty/AFC01-S24FCC-00_1x24-1MP_P0.50mm_Horizontal.kicad_mod`。
- ERC 第 584 行明确报：`当前配置中不包含封装库 'Connector_FFC-FPC'`（J1）。
- 该封装文件第 5 行的描述仍写着 `Hirose FH12 ...`，与实际 MPN `AFC01-S24FCC-00` 不一致。

**判定**

- 现在原理图里的 J1 不是指向 `MiniCam` 库，而是指向一个不包含该封装的标准库；
- 进入 PCB 时 J1 会显示封装缺失，或者被迫手工替换，破坏 SSOT；
- 这是当前就能修的链接错误，不应留到布局阶段。

**修复**

1. 把 J1 封装改成 `MiniCam:AFC01-S24FCC-00_1x24-1MP_P0.50mm_Horizontal`。
2. 把封装描述改成 JS AFC01 的真实来源，不再写 Hirose FH12；如果确实是 FH12 兼容件，要写明“基于 FH12 land pattern，AFC01 实测兼容”。
3. 重新生成网表，确认 J1 的 footprint 字符串变为 `MiniCam:...`。
4. 重跑 ERC，确认 J1 的 `footprint_link_issues` 消失。

---

### S0-3 根目录旧 BOM 仍含错误料号，是采购/贴片事故源

**证据**

根目录同时存在：

- `BOM_JLC_V1.csv`（当前版，34 行）；
- `BOM_带MPN.csv`（旧版，仍在根目录）。

旧版内容：

- `U3 = C51186 / AP2112K-3.3`（C51186 查无此料）；
- `SW1 = C431540 / MSK12C02`（50mA 滑动开关，带不动系统）；
- `D2 = 1N5819W`、`D5 = 1N5819W`（已删除的二极管 OR）；
- `R1 = 2k`（旧充电电流，3.2C，会伤 120mAh 电池）。

`project.json` 第 18 行自己也承认：`BOM_带MPN.csv为旧版(R1=2k错误)，已被预览面板锁定无法删除；以BOM_JLC_V1.csv为准`。

**判定**

- 这是 BOM 阶段最危险的一类问题：**当前版和旧版同名同目录并存，且旧版含多个错误料号**；
- 采购、贴片厂、未来接手的 agent 只要拿错一次，就会买到不存在的 U3、50mA 开关和已删除的二极管；
- “以某个文件为准”的口头约定不能替代文件系统隔离。

**修复**

1. 立即把 `BOM_带MPN.csv` 移出根目录，改名为 `audit/archive/BOM_旧版_勿用_2026-11-21.csv`，或直接删除（先确认预览面板不再锁定）。
2. 根目录只保留一个 release BOM：`BOM_JLC_V1.csv`。
3. 在 `project.json` 的 `release` 中加 `bom_csv` 指向 `BOM_JLC_V1.csv`，让 `hw.py gates` 能自动检查 BOM，而不是跳过。
4. 给当前 BOM 加 SHA-256，写入 `project.json` 或 release 记录；采购前核对哈希。
5. 在 BOM 文件头加一行“唯一有效版本”，禁止再生成同目录旧版。

---

## 三、布局前必须闭环（S1）

### S1-1 没有电池电压采样，“固件低电停录”无法实现

**证据**

- 网表 `BAT` 只连：`C8`、`C9`、`J4.1`、`SW1.1`、`U2.3`；没有任何电阻分压到 ADC。
- `docs/ICD.md` 第 74 行写：“AP2112K 最低稳压电池电压约 3.425V……固件仍需在低电时提前停止录像。”
- `docs/ICD.md` 第 77 行写：“本版为全新项目，尚无固件；开关机/摄像头初始化/低电停录需后续编写。”
- `project.json` K5 把“固件低电停录”当作 LDO dropout 的缓解措施。

**判定**

- 硬件没有电池电压测量，固件无法知道电池是否接近 3.4V；
- 只能靠计时估算或等到 LDO 掉出稳压/brownout，那时 SD 写入可能已经损坏文件；
- 这不是“固件以后写”的问题，是**接口没留**。布局前不解决，后面只能改板。

**修复（二选一，必须明确）**

方案 A（推荐）：加电池电压分压。

- `BAT → 1MΩ → GPIO4(ADC1_CH3, pin8) → 1MΩ → GND`；
- ADC 节点加 `100nF` 到 GND；
- 4.2V 时 ADC 约 2.1V，3.0V 时约 1.5V，均在 3.3V ADC 范围内；
- 漏电流约 2.1µA，对 120mAh 电池可忽略；
- 不要用 GPIO3（strapping 脚），优先 GPIO4 或 GPIO5（pin8/pin9，ADC1_CH3/CH4）；
- 在 ICD 中写明分压比、ADC 通道、低电阈值和迟滞。

方案 B：明确取消“低电停录”。

- 在 ICD/需求中写清楚：设备不测量电池电压，用户自行在低电前充电；
- 删除 K5 中“固件低电停录”的缓解描述；
- 接受 brownout/文件损坏风险，并在用户手册中说明。

不允许继续保留“硬件没采样、文档却说固件会停录”的矛盾状态。

---

### S1-2 屏蔽/固定脚接地与 ICD 不一致

**证据**

`docs/ICD.md` 第 67 行写：

> 屏蔽/固定脚接地：USB-C 的 S1、microSD 的 10/11、FPC 的 2×MP → GND。

现场网表/符号实际：

- `J3 pinSH` = `unconnected-(J3-SHIELD-PadSH)`，USB-C 屏蔽脚未接地；
- `J1` 符号只有 1–24 脚，封装有 2 个 `MP` 焊盘，网表没有 MP 网络；
- `J2` 符号只有 1–9 脚，封装有 `10/11` 机械焊盘，网表没有 10/11；
- `J4` 封装有 `MP` 焊盘，符号只有 1/2 脚。

**判定**

- ICD 说已接地，实际没有；
- USB-C 金属壳悬空，ESD/EMC 和插拔受力都不利；
- FPC/microSD 固定脚不接地，机械强度和屏蔽效果打折；
- 布局时这些焊盘会变成“无网络焊盘”，DRC 会报未连接，最后又要在 PCB 里手工补，破坏 SSOT。

**修复**

1. J3：把 `SH` 脚接到 `GND`（或按 EMC 方案经 1MΩ//4.7nF 接 GND，二选一并在 ICD 写明）。
2. J1：在符号中增加 2 个 `MP` 脚，接 `GND`；或明确这 2 个脚只做机械固定、不接地，并同步修改 ICD。
3. J2：在符号中增加 `10/11` 屏蔽脚，接 `GND`。
4. J4：确认 `MP` 脚是机械固定还是屏蔽；若只是固定，可悬空，但要在 ICD 写明，不能让 DRC 随机处理。
5. 重新生成网表，确认这些脚都有明确网络或明确 no-connect。

---

### S1-3 标准符号/封装库表未配置，ERC 的 32+37 条库告警不是“无害”

**证据**

- 项目 `fp-lib-table` 只注册了两个自定义库：
  - `Espressif`；
  - `MiniCam`。
- 全局表 `C:/Users/LA-GPT/AppData/Roaming/kicad/10.0/fp-lib-table` 指向：
  - `_toolchain/tools/KiCad-HuaQiu-10.0.7-2/share/kicad/template/fp-lib-table`，该文件不存在。
- 标准库实际在：
  - `_toolchain/libs/kicad-footprints-master/`（142 个 `.pretty`）；
  - `_toolchain/libs/kicad-symbols-master/`。
- 因此 ERC 报：
  - 37 条 `lib_symbol_issues`（Device、power、Connector、Switch、Regulator_Linear 等）；
  - 32 条 `footprint_link_issues`（Resistor_SMD、Capacitor_SMD、Connector_JST 等）。

**判定**

- 这些告警不是电气错误，但意味着 **符号/封装没有和库做链接校验**；
- 项目换一台机器、换一个 KiCad 配置，就可能打不开或找不到封装；
- J1 的 `Connector_FFC-FPC` 链接错误就是被这堆告警掩盖的典型；
- 一个“可复现”的硬件项目，不能依赖某台机器上碰巧存在的全局库。

**修复**

1. 修正全局表，或给项目加完整的 `fp-lib-table`/`sym-lib-table`，指向 `_toolchain/libs/kicad-footprints-master` 和 `kicad-symbols-master`。
2. 确保 34 个位号的封装全部能解析；J1 用 `MiniCam`，SW1 用新封装。
3. 重跑 ERC，目标：`lib_symbol_issues = 0`、`footprint_link_issues = 0`。
4. 在 `project.json` 记录库版本/路径，避免下次换机器再次漂移。

---

### S1-4 `project.json`/ICD 仍在描述旧拓扑和旧热分析

**证据**

`project.json`：

- 第 23 行：`本轮已整改4项电气/选型，2项(S0-3封装/S0-5板尺寸)待用户或布局阶段`——这是上一轮状态，不是本轮；
- 第 39 行：R2 实现仍写 `TP4057+SW1+二极管OR`；
- 第 47 行：R3 实现仍写 `D2/D5二极管OR隔离`；
- 第 86 行：D3 仍写 `二极管OR隔离，USB只充电`；
- 第 219 行：K3 仍写 `MINI-1U/AFC01正式封装缺失`——文件其实已存在，问题是 J1 链接和 SW1 几何；
- 第 254 行：K8 自己承认 SW1 封装依据立创描述，未核对数据手册。

`docs/ICD.md`：

- 第 71 行：`U3（AP2112K）铺铜散热：USB 5V→3.3V 在 245mA 约 0.32W`——当前 LDO 输入是电池 `VIN_SYS`，不是 USB 5V；这句既是旧拓扑，也算错了功耗；
- 第 74 行：仍把“固件低电停录”当作缓解；
- 第 77 行：又说没有固件。

**判定**

- 这个项目的规则是“改设计先改生成器，再重跑”，但 `project.json` 和 ICD 没跟上；
- 未来 agent 读 `project.json` 会以为还有 D2/D5、以为封装缺失、以为 S0 只修了 4 项；
- 这属于 SSOT 漂移，不是文字瑕疵。

**修复**

1. 同步 `project.json`：
   - R2/R3/D3 改成“USB 只充电，电池经 1A 开关直供 LDO，无二极管”；
   - audit.status 改成第三轮实际状态；
   - K3 改成“J1 链接错误 / SW1 焊盘错误”，不要写“封装缺失”；
   - 增加电池采样决策、SW1 封装决策、旧 BOM 隔离决策。
2. 修正 ICD 热分析：
   - LDO 输入按电池 `3.0–4.2V` 计算，不按 USB 5V；
   - 245mA 时约 `(4.2-3.3)×0.245=0.22W`；
   - 600mA 时约 `0.54W`；
   - 明确这是 SOT-23-5 的散热风险，需要铺铜/实测或改 buck。
3. 删除“无固件”和“固件低电停录”之间的自相矛盾，改成明确的接口/需求。

---

### S1-5 MPN 只在 BOM CSV，不在原理图/SSOT

**证据**

- 分析器：`MPN coverage 0/34`，`design.json` 中 `MPN` 出现次数为 0；
- BOM CSV 有 MPN/厂商，但 `design.json` 只有 LCSC；
- 分析器 `missing_mpn` 列出全部 34 个位号。

**判定**

- BOM 是手工/独立维护的，重新从 `design.json` 生成就会丢 MPN；
- 这与“生成器是 SSOT”的规则冲突，也给旧 BOM 混入留下空间；
- 对采购和替代料审核，MPN/厂商是主键，不能只存在一个 CSV 里。

**修复**

- 在 `design.json`/原理图符号属性中增加 `MPN`、`Manufacturer`、`Datasheet`；
- 由生成器输出 BOM，或至少用脚本校验 BOM 与 design.json 的 MPN 一致；
- 重新跑分析器，目标是 MPN 覆盖 34/34、datasheet 覆盖关键器件。

---

### S1-6 J2/J4/AFC01 的“drop-in 兼容”还没有证据

**证据**

- J2：BOM MPN `LCK-TF-01AH1809-YLG`（LCK），封装用 `Connector_Card:microSD_HC_Hirose_DM3D-SF`（Hirose）。
- J4：BOM MPN `HC-GH-2PWT`（HCTL），封装用 `Connector_JST:JST_GH_SM02B-GHS-TB...`（JST）。
- J1：MPN `AFC01-S24FCC-00`（JS），封装文件描述却是 `Hirose FH12`。
- 第三轮报告第 55 行写“两者是 drop-in 兼容替代，已登记需在布局阶段核对实物 footprint”。

**判定**

- “drop-in”目前是结论，不是证据；
- 连接器的塑壳高度、固定脚位置、触点行程只要有一项不同，就会出现插不进/虚焊/高度超差；
- 这类问题到布局阶段才发现，会直接推翻 25×25 的面积和 11mm 厚度。

**修复**

- 为 J2/J4/J1 各附一份“MPN 数据手册机械图 vs 采用封装”的叠图或关键尺寸对照表；
- 至少核对：pin pitch、pad size、固定脚位置、本体高度、插入方向；
- 如果拿不到数据手册，就用实物 1:1 打印叠图 + 卡尺测量；
- 核对结果写入 ICD，未核对前不要把“drop-in”写成事实。

---

### S1-7 LDO 热预算仍是估算，且文档算错输入电压

**证据**

- U3 = AP2112K-3.3，SOT-23-5，无散热焊盘；
- 分析器估算 3V3 负载 245mA；
- ICD 用 `USB 5V→3.3V` 算 0.32W，但当前 LDO 输入是电池 `VIN_SYS`；
- 电池 4.2V、245mA 时约 0.22W；600mA 时约 0.54W；
- SOT-23-5 的 θJA 取决于铜箔，常见约 200–250°C/W；0.54W 可能带来 100°C 以上温升。

**判定**

- 245mA 平均负载可能还能靠铺铜撑住；
- 600mA 峰值（ESP32-S3 + 摄像头 + SD 写 + LED）在 SOT-23-5 上很可能触发过热保护或长期降额；
- 这不是“布局时再说”的问题，布局前要决定：加大铜箔/散热过孔、限制峰值电流，还是换 buck。

**修复**

- 重新做最坏情况电流预算（不是只有 ESP32 的 240mA，要把摄像头、SD、LED 算进去）；
- 按电池 4.2V 输入重算 LDO 功耗；
- 在 ICD 写明允许的持续/峰值电流和铜箔面积；
- 如果 600mA 峰值成立，建议改用带散热焊盘的 LDO 或 TPS63031 一类 buck-boost；
- 首件必须实测 U3 温升，不是只写“铺铜”。

---

### S1-8 “边充边录”不成立，充电电流小于系统电流

**证据**

- R1 = 10k → TP4057 充电约 90mA；
- 系统 3V3 负载分析器估算 245mA（还不含摄像头/SD 峰值）；
- USB 只经 TP4057 充电，不进系统；系统始终从电池取电。

**判定**

- 开关打开、USB 插入时，系统电流大于充电电流，电池净放电；
- 这种情况下 TP4057 可能长期停留在恒流/未充满状态，用户会感觉“插着电也充不满”；
- 如果用户期望边充边录，这个架构不满足。

**修复（产品决策）**

- 明确写入 ICD/用户手册：**充电时请关机（SW1 断开）**；
- 或者改用带 power-path 的充电器（如 BQ24075/BQ25185），让 USB 同时供系统并充电；
- 如果保留现方案，不要在市场文案/需求里写“支持边充边录”。

---

## 四、其他应修项（P2，不单独阻断但会咬人）

| 项 | 证据 | 建议 |
|---|---|---|
| EN RC 只有 1ms | R3=10k、C6=100nF | 改成 1µF（约 10ms），提高电池热插拔/慢上电复位可靠性 |
| GPIO45/46/3 悬空 | 网表 unconnected | GPIO45 决定 VDD_SPI，建议 10k 下拉；GPIO46/3 至少加测试点或按官方默认确认 |
| 199 条 off-grid | ERC | 生成器把线/引脚对齐到 1.27mm 或 2.54mm 网格，减少误连风险 |
| 0 个测试点 | 分析器 | 至少加 3V3、VIN_SYS、BAT、GND、EN、BOOT、UART TX/RX、USB D+/D- 测试点；否则首件只能飞线 |
| USB D+/D- 无 ESD | ICD 已登记接受 | 这是产品级风险；若外壳可插拔频繁，建议加 USBLC6-2SC6 一类阵列 |
| D6 是 7V standoff / 25V clamp | C110753 规格 | TP4057  abs max 通常约 6.5V；确认 7V standoff 是否足够，必要时换 5.5–6V standoff 的 USB TVS |
| 无卡检测 | J2 pin9 未接 | 固件必须处理“无卡/写失败”，或把 CD 接到空闲 GPIO |
| 无 UART 测试点 | GPIO43/44 未接 | USB Serial/JTAG 失效时没有备份调试口，建议加 2 个测试点 |

---

## 五、第三轮已真实修复的项（应保留）

| 项 | 证据 | 评价 |
|---|---|---|
| CAM_D4 → GPIO39 | 网表 `CAM_D4=J1.14+U1.35`，GPIO39 非 strapping | ✅ 真修 |
| 摄像头默认关闭 | R12 3V3→PWDN，R13 RESET→GND | ✅ 真修 |
| D2/D5 删除 | `VBUS` 只到 U2/D6/R7/J3，`VIN_SYS` 只到 SW1.2/U3/C1/C3 | ✅ 真修，消除二极管压降 |
| U3 换 C51118 | BOM 第 4 行 Diodes 原厂 | ✅ 真修 |
| ICD 引脚表 v3 | 23 条信号与网表逐条一致 | ✅ 真修 |
| BOM 34 行 / design 34 位号 | 无缺漏、无重复 | ✅ 真同步（但 MPN 仍不在 SSOT） |
| ERC 0 error / 61 网表 | 现场复跑一致 | ✅ 电气连通性成立 |

这些修复是真实的，不应因为本轮新问题而否定。

---

## 六、放行条件（全部满足才可进入布局）

1. **SW1 封装重画并验证**：7 焊盘、1.5mm 端子间距、4 个机械脚、正确 courtyard；符号语义改成 `2=COM`；1:1 实物/打印叠图通过。
2. **J1 链接修复**：改成 `MiniCam:AFC01...`；J1 MP、J3 SH、J2 10/11 按 ICD 接 GND 或有明确 no-connect。
3. **旧 BOM 隔离**：根目录只留 `BOM_JLC_V1.csv`；旧 BOM 移入 archive；`project.json` 增加 `release.bom_csv` 和 BOM 哈希。
4. **电池采样决策**：加分压到 GPIO4/5，或明确取消“低电停录”并修改 K5/ICD。
5. **库表修复**：34 个封装全部可解析；ERC 的 `lib_symbol_issues`/`footprint_link_issues` 归零。
6. **SSOT 同步**：`project.json` 删除 D2/D5/二极管 OR 旧描述；ICD 热分析按电池输入重算；MPN 进入 design.json/schematic。
7. **J2/J4/AFC01 兼容证据**：机械图叠图或实物测量，未验证前不能写“drop-in”。
8. **重跑验收**：ERC 0 error、网表 61 网络、BOM 34 行、分析器 USB 5 pass，并附本轮报告。

完成后再做第四轮审核；本轮 **不进入布局、不打样、不下单**。

---

## 附录：SW1 数据手册焊盘 vs 当前封装

| 项目 | 数据手册 C963206 | 当前封装 | 判定 |
|---|---|---|---|
| 焊盘总数 | 7 | 3 | ❌ |
| 端子焊盘 | 3 × 0.9×1.25mm | 3 × 0.7×1.2mm | ❌ |
| 端子间距 | 1.5mm | 2.2mm | ❌ |
| 机械固定脚 | 4 个（0.8 宽，0.93/1.6 高，3.2 跨距） | 0 | ❌ |
| Courtyard | 约 7.8×4.2mm | 7.2×2.2mm | ❌ |
| 本体 | 6.6×2.7mm，G020 高 2.0mm | 未体现 | ⚠ |
| 符号语义 | 中间端子 COM | 描述 pin1=COM | ❌ 语义写反 |

数据手册来源：LCSC C963206 产品页附带 PDF（MK-12C02-GXXX，G-Switch），焊盘图 `P.C.B LAND DIMENSION`。