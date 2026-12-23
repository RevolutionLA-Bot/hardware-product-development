# MiniCam2 第五轮审核报告（BOM + 原理图，2026-11-23）

## 结论

**数字层硬件（原理图 / BOM / 封装）通过；整体评审为“条件通过”，暂不冻结基线。**

这轮两个硬阻断已经真正修好：

- **SW1 几何**：新封装与数据手册焊盘图叠图，所有焊盘中心误差 ≤0.07mm；信号焊盘 `-1.5/0/+3.0`，4 个机械脚同侧，2 个 NPTH 定位孔，courtyard 8.4×4.4mm。
- **BOM 格式**：首行纯表头，`csv.DictReader` 直接解析 37 行 / 37 个 MPN；R14/R15 MPN 去掉 `(120k)`；`gen_bom.py` 可重复生成，哈希稳定。

现场复跑：

- ERC **0 error / 219 warning**（215 off-grid + 4 lib_symbol_mismatch）；
- `footprint_link_issues = 0`、`lib_symbol_issues = 0`；
- 60 网络与交付网表逐节点 0 差异；
- 分析器 **0 error / 0 warning / 28 info**，USB 5 pass / 0 fail；
- MPN 37/37；37/37 封装文件可解析；
- `verify_round5.py` 复跑 **23/23 PASS**。

但 **`project.json` 和 ICD 还保留了会误导后续布局/固件的旧值**。这些不是板子问题，不需要改封装/网表，但按你们“单一事实源”的规则，必须先同步，否则不能把当前状态当作冻结基线。

---

## 一、现场证据

```bash
kicad-cli sch erc -o audit/live/erc_r5_audit.rpt MiniCam2.kicad_sch
kicad-cli sch export netlist -o audit/live/minicam2_r5_audit.net MiniCam2.kicad_sch
python gen_bom.py
python audit/verify_round5.py
```

| 项目 | 结果 |
|---|---|
| ERC | 0 error / 219 warning |
| warning 构成 | 215 off-grid + 4 lib_symbol_mismatch |
| footprint_link / lib_symbol | 0 / 0 ✅ |
| 网络数 | 60 |
| 现场网表 vs 交付网表 | 0 差异 |
| BOM | 37 行、37 MPN、首行纯表头 |
| BOM 生成 | `gen_bom.py` 可重复，SHA-256 稳定 |
| 分析器 | 0 error / 0 warning / 28 info |
| 测试点 | 0 |
| 断言 | 23/23 PASS（脚本复跑） |

补充说明：`audit/verify_round5_output.txt` 只保存了最后 4 行 + 总结，不是完整 23 行；脚本本身能复跑全部 23 条。建议把完整输出重定向保存，避免“输出文件看起来只有 4 条”的误解。

---

## 二、两个硬阻断：已真正闭环

### S0-1 SW1 封装几何

新封装 `SW_SPDT_MK-12C02-G020.kicad_mod`：

| 项目 | 数据手册 | 新封装 | 误差 |
|---|---|---|---|
| S1 | -1.5, 0 | -1.5, 0 | 0 |
| S2 (COM) | 0, 0 | 0, 0 | 0 |
| S3 | +3.0, 0 | +3.0, 0 | 0 |
| 左上机械脚 | -3.05, +3.31 | -3.10, +3.25 | ≤0.06mm |
| 右上机械脚 | +4.54, +3.31 | +4.50, +3.25 | ≤0.06mm |
| 左下机械脚 | -3.05, +1.05 | -3.10, +0.99 | ≤0.06mm |
| 右下机械脚 | +4.54, +1.05 | +4.50, +0.99 | ≤0.06mm |
| NP1 | -0.74, +2.19 | -0.75, +2.12 | ≤0.07mm |
| NP2 | +2.24, +2.19 | +2.25, +2.12 | ≤0.07mm |
| Courtyard | ≥8.4×4.2 | 8.4×4.4 | 满足 |

- 叠图：`audit/live/sw1_v5_vs_datasheet.png`（红=数据手册实测，蓝=v5 封装，按 S2 对齐；所有点重合）。
- 数据手册扫描：`audit/live/c963206_raw0.jpg`；焊盘放大：`audit/live/c963206_land_zoom2.png`。
- NPTH 孔径实测约 0.95mm，封装用 1.0mm；差异可接受，但仍是“假设值”，首件要核。

**注意**：根目录的 `sw1_team_vs_datasheet.png` 仍是第四轮的旧叠加图（蓝色仍是错误的 1.5/1.5、±3.2、±1.6）。报告里不要拿它当 v5 证据；请用 `audit/live/sw1_v5_vs_datasheet.png` 替换。

### S0-2 BOM 格式

- 首行现在是 `位号,值,封装,立创料号,库状态,MPN,厂商,Datasheet`，没有 `#` 注释；
- `csv.DictReader` 直接读取 37 行；
- 37/37 MPN 非空，R14/R15 为 `0402WGF1203TCE`（无 `(120k)`）；
- `gen_bom.py` 生成后自检行数、重复位号、MPN、旧料号黑名单，并回读校验；
- 现场重跑生成器，BOM 与 SHA-256 不变：
  - `9816c5a374f2f55fda3d0e86ebf808801c8cb4eff28a63e4a9fbce5f9826ba6b`。

JLC 网页上传预览仍未实测；这是下单前的在线步骤，不影响当前布局准备，但不能把“JLC 可上传”写成已验证事实。

---

## 三、必须同步的 SSOT 旧值（条件通过的原因）

### S1-1 `project.json` 仍描述旧 SW1 几何

证据：

- D19（约第 209 行）仍写：`7焊盘(3端子0.9x1.25@1.5mm+4机械脚), courtyard 7.8x4.2mm`；
- K8（约第 337 行）仍写：`7焊盘/1.5mm/4机械脚/courtyard7.8x4.2`；
- K11（约第 358 行）仍写：`SW1 courtyard 2.2->4.2mm`。

实际 v5 封装：

- 信号 `-1.5/0/+3.0`（1.5 + 3.0，非等间距）；
- 机械脚 `-3.1/+4.5`、两排同侧；
- courtyard `8.4×4.4mm`；
- 2×NPTH。

**风险**：未来布局 agent 读 `project.json` 会按 7.8×4.2 的旧 courtyard 排器件，或者按 1.5/1.5 重建封装，直接回到第四轮的错误。

**修复**：

- 更新 D19 的 `choice`/`why` 为 v5 几何；
- 更新 K8 描述为“几何已闭环，剩余 NPTH 孔径/机械脚接地实物核对”；
- 更新 K11 为 `courtyard 8.4×4.4`；
- 或增加 D25 并在 D19/K8/K11 标 `superseded_by_D25`。

---

### S1-2 `project.json` D22 仍写低电阈值 3.4V

证据：

- D22（约第 230 行）：`低电阈值3.4V由固件实现`；
- ICD 第 3.1 节：`3.65V + 0.1V 迟滞`；
- K5：`3.65V 停录`。

**风险**：固件 agent 读 D22 会实现 3.4V，低于 AP2112K 600mA 的 3.55V 最低稳压点，可能出现 3.3V 先掉、SD 先坏。

**修复**：

- 把 D22 的 `choice` 改为 `3.65V + 0.1V 迟滞`；
- 或标 `superseded_by_D25` 并指向 ICD 3.1。

---

### S1-3 ICD 内还有两处旧 courtyard

证据：

- `docs/ICD.md` 第 22 行：`SW1 courtyard 由 2.2→4.2mm`；
- 第 88 行：`SW1 courtyard 从 2.2mm 增到 4.2mm`；
- 第 85 行：`SW1 courtyard 2.2→8.4×4.4mm`（正确）。

**判定**：同一份 ICD 里 4.2 和 8.4×4.4 并存，布局人员可能拿错。

**修复**：删除/修正第 22、88 行为 `8.4×4.4mm`，并注明“非对称焊盘 + 2 NPTH”。

---

### S1-4 低电关机 3.45V 需要写清负载条件

证据：

- ICD 第 3.1 节：`3.65V 停录`，然后 `电压 <3.45V 关机`；
- AP2112K 600mA dropout 250mV → 最低 3.55V；245mA 约 100mV → 最低 3.4V。

**判定**：

- 3.45V 关机只有在“停录后负载已降到 ≤245mA”时才安全；
- 如果关机前摄像头/ESP32 仍有峰值，3.45V 可能已经 dropout；
- 这不是必然错误，但契约必须写清“关机时的负载上限”，否则固件实现会踩边界。

**修复**：

- 推荐关机阈值改到 3.55–3.60V；
- 或明确：停录后关闭摄像头/SD，负载 ≤200mA，3.45V 才允许关机；
- 在 ICD 3.1 加一行“关机前负载上限”。

---

### S1-5 J1 的 `NC` 是一个真实网络，不是 no-connect

证据：

- 网表：`J1` pin18、21、22、23、24 全部连到网络 `NC`；
- 生成器 `NETS['J1']` 把这些脚映射成字符串 `'NC'`；
- 因此它们在 PCB 上会通过铜连在一起，而不是各自 no-connect。

**判定**：

- 如果这 5 个脚在模组契约里确实是 NC，连在一起通常不会立刻坏，但不是好实践；
- 如果其中任何一个是屏蔽/地/预留电源，当前 `NC` 网络就是错误连接；
- 未来 agent 也可能把 `NC` 误当信号网。

**修复**：

- 对这 5 个脚分别放 no-connect 标记，不要建 `NC` 网络；
- 或在 ICD 明确写“这些脚在模组内部悬空，允许互连”，并保留证据；
- 如果模组契约未定，先按 no-connect 处理。

---

### S1-6 证据图片/输出文件有旧版

证据：

- 根目录 `sw1_team_vs_datasheet.png` 仍是第四轮旧叠加图（蓝色旧封装）；
- `audit/verify_round5_output.txt` 只有 4 行 + `23/23 PASS`，不是完整 23 行；
- `project.json` 的 `reviewer_report_latest` 仍指向 round3。

**修复**：

- 用 `audit/live/sw1_v5_vs_datasheet.png` 替换/新增 v5 叠加图；
- 把 `verify_round5.py` 的完整输出重定向保存；
- 更新 `reviewer_report_latest` 到本轮报告。

---

## 四、剩余物理/在线验证项（不阻塞当前数字层，但布局/下单前要做）

1. **SW1 NPTH 孔径**：实测约 0.95mm，封装用 1.0mm；首件用卡尺/实物确认，若定位柱是 1.2mm 则要改。
2. **SW1 机械脚 pad4-7 是否接地**：数据手册未写外壳是否导通；布局前万用表测，绝缘可接地，导通必须悬空。
3. **J1/J2/J4 drop-in**：AFC01 vs FH12、LCK vs Hirose、HCTL vs JST 仍需机械叠图/实物测量；未证前不要写成事实。
4. **JLC BOM 上传预览**：标准 CSV 已通过，但网页上传仍需实测（列名映射、Datasheet 额外列是否被忽略）。
5. **LDO 热**：0.54W 峰值在 SOT-23-5 上仍可能 >100°C 温升；ICD 已写“持续 ≤300mA + 首件实测”，布局时要给铜箔/散热过孔，必要时换 buck。
6. **测试点/ESD/卡检测/UART**：0 测试点、USB D± 无 ESD、J2 pin9 未接、GPIO43/44 未接；布局阶段补测试点。
7. **摄像头 24P 线序**：本次模组未定，到货逐脚验货后才能冻结接口。
8. **datasheets 覆盖**：目前只有 U1/U2/SW1 三份 PDF；U3/J1/J2/J3/J4/D6 仍是首页链接。分析器不再报 DS-002，但这些器件的 pin-level 结论还没有本地 datasheet 支撑。

---

## 五、这轮已真实闭环的项

| 项 | 证据 | 评价 |
|---|---|---|
| SW1 几何 | 叠图误差 ≤0.07mm；7 SMD + 2 NPTH；courtyard 8.4×4.4 | ✅ 真修 |
| SW1 符号语义 | pin2=COM，网表 BAT→pin2、VIN_SYS→pin1 | ✅ 真修 |
| BOM 首行/MPN | 37 行、37 MPN、R14/R15 纯料号 | ✅ 真修 |
| BOM 生成器 | `gen_bom.py` 可重复，哈希稳定 | ✅ 真修 |
| 电池采样 | R14 上端 VIN_SYS，关机零漏电；3.65V 阈值 | ✅ 真修 |
| J1/J2/J4 机械脚 | MP1/MP2、10/11、MP 均接 GND | ✅ 真修 |
| J3.SH | 接 GND | ✅ 真修 |
| sym-lib-table | 8 库，lib_symbol_issues=0 | ✅ 真修 |
| 网表/ERC | 60 网络一致；0 error；footprint_link=0 | ✅ 真修 |
| 分析器 | 0 error / 0 warning；USB 5 pass | ✅ 真修 |
| 断言 | 23/23 可复跑 | ✅ 真修（输出文件需补全） |

---

## 六、放行条件

**硬件层已经可以进入布局准备；但按 SSOT 规则，先把下面 6 项文档/契约同步，再冻结基线：**

1. `project.json` D19/K8/K11 改成 v5 几何（`-1.5/0/+3.0`、`-3.1/+4.5` 同侧、`8.4×4.4`、2×NPTH）。
2. `project.json` D22 改成 `3.65V + 0.1V 迟滞`。
3. `ICD` 第 22/88 行删掉 `4.2mm`，统一为 `8.4×4.4mm`。
4. ICD 3.1 写清“关机前负载上限”，或把关机阈值改到 3.55–3.60V。
5. J1 的 `NC` 改成独立 no-connect（或给出模组内部悬空证据）。
6. 替换旧叠加图、补全断言输出、更新 `reviewer_report_latest`。

这些不需要改板；完成后即可进入布局。布局阶段再做：SW1 NPTH 孔径/机械脚接地实测、J1/J2/J4 机械兼容、LDO 温升、测试点、JLC BOM 预览。

---

## 附录：v5 SW1 叠图证据

- `audit/live/sw1_v5_vs_datasheet.png`
- 红点：数据手册像素实测焊盘中心（S2 为原点，148px/mm）；
- 蓝圈：v5 封装焊盘中心（按 S2 对齐）；
- 所有信号/机械/NPTH 中心误差 ≤0.07mm。