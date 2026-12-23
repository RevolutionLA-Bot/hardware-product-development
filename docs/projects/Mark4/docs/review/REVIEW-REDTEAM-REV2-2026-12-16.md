# spy-cam2 蓝军复审报告（rev2，2026-12-16）

> 角色：独立评审方（只读）。对象：整改后的原始产物，不采信 `docs/review/RESPONSE-REDTEAM-2026-12-16.md` 的自述结论；每条都现场复跑/独立复算。
> 快照：`output/fab/spy-cam2-final.zip` = f589b52e；`spy-cam2-net.net` = 5abf2be2；`spy-cam2-pos.csv` = 67088c7b；`docs/BOM_v5.csv` = 195ff3d5；`audit/manifests/release-manifest.json` 13 个文件哈希**全部匹配**。

## 0. 结论

| 项 | 结论 |
|---|---|
| 上轮 8 阻断项 | **5 项实证关闭**（E-01、M-01、M-02、F-01、F-02）；**1 项转 DVT**（E-02，已加自检）；**2 项未清**（V-01、M-03） |
| 未闭环 | M-04（结构 ID + 相机假设，已知遗留） |
| PCB / 制造包 | **有条件可下单**：先完成一次真正的独立 DRC（或用户书面接受无独立 DRC），并修 R2-05 的文档指针 |
| 外壳 v5 | **不可打印**：M-03 残项（加长帽舌尖伸出不足/两处不一致/检查未验） |
| 成品可用 | 未验证：固件仍未上真机，`docs/DVT-CHECKLIST.md` 已就位 |

一句话：**电气与制造包的整改是真做了、我复算通过；但“独立验证”仍是假 PASS（空板占位文件被挪到 work/superseded 后又被门禁选中），拨杆加长帽的舌尖伸出量不足以支撑“结构验证通过”的说法，外壳 v5 还不能打印。**

---

## 1. 已实证关闭的项

| ID | 复核结果 | 证据（现场） |
|---|---|---|
| E-01 Q3 方向/栅极 | **关闭（设计）** | 新网表：`VBATF = Q1.2 + Q3.3`、`VSYS = Q3.2 + ...`、`LSG = Q3.1 + R10.1 + R9.2`、`VBUS` 含 `R9.1`；BOM_v5 R9=10 kΩ/C25804、R10=100 kΩ；`assert_power.py`：旧 `docs/netlist_v3.csv` FAIL、新网表与 PCB 网 PASS；插 USB 时 Vgs=5×100/110−4.6≈−0.05 V → 关断，体二极管 VBATF→VSYS 阻断 USB→电池 | 
| M-01 合盖重叠 | **关闭** | v5 STL 射线 (0.8,19)：底壳材料止于 z=24.2，上盖自 24.2 起（24.2–25.33）；底壳/上盖非流形边=0；`base∩lid=0` |
| M-02 螺丝行程 | **关闭（文档数字需改）** | 螺柱轴 (6.37,8.81)：底壳实心 0–0.6 与 10.6–17.7，17.7–24.2 为 Ø1.6 导向孔，上盖 Ø2.4 通孔；**M2×6 从盖顶拧入的实际咬合 = 24.2→20.0 = 4.2 mm（不是 6 mm）**，孔底余 2.3 mm；功能成立 |
| F-01 重复钻孔 | **关闭** | 新 zip 仅 10 个文件（白名单），仅一份 `Drill_PTH_Through.DRL`（127 via）+ `Drill_NPTH_Through.DRL`（12 NPTH）= **139 唯一孔、0 重复**；`check_fab.py` 已加去重与重复文件检测，实测通过；板框 100.00×27.99、孔在板内且边距≥0.2；Gerber 最小光圈 0.152 mm |
| F-02 BOM/CPL | **关闭**（残 S3 见 R2-07） | `BOM_v5.csv`：C7 只出现一次（1 µF 共 14 颗含 C24/C25）、R9 独立 10 kΩ 行、C2/C4/C6/C26/C27 100 nF；`check_assembly.py` 57 位号与 pos 一一对应、无重复；编辑器 BOM 同样 57 位号；`spy-cam2-pos-mm.csv` 毫米制已生成（C1=38.608 mm 与 1520 mil 一致） |
| 网表↔PCB | **一致** | 原理图新网表（`work/fab-check/netlist-post-n01b.csv`）与 PCB 网表 `output/fab/spy-cam2-net.net`：60 网、233 引脚、**0 差异**；C24–C27 均在 `+3V3/GND` 之间 |
| 发布清单 | **一致** | manifest 13 个文件 SHA256/大小逐个复算全部匹配 |
| E-02 音频 strapping | **转 DVT** | 固件已加 400 ms 全零探测 + 三闪告警 + 日志（`AUDIO_PROBE_MS`）；硬件无法换脚的说明已记录；仍需首件 B3/C3 示波器实测（LRCK 16 kHz、SCLK 512 kHz、冷启动 20 次） |
| 补审接受项 | **已登记** | N-03/N-04/N-05/N-06 → 风险 K17–K20 + DVT 清单；N-02 延后；N-08 RTM 并入 `requirements.md` |

---

## 2. 未关闭项与新增残项

### R2-01（S1）V-01 未修复：假 DRC PASS 仍在，project.json 也没改

- **现象**：空板占位文件只是从 `work/verify/` 挪到了 `work/superseded/import-test-placeholder.kicad_pcb`（2 129 B，footprint/segment/net 计数全 0）。`hw.py gates` 仍在项目内递归找 `*.kicad_pcb`，再次选中它，报告依旧 **DRC PASS（0/0/0/0）**（`audit/reports/gates-20261216-160557.md`）。
- **另一处不实**：响应文档说“`project.json` 的真实产物指针改为 `output/` 制造包”——实际 `project.json` 仍是 `stage: 0`、`rev: V0.1`、`design.schematic/pcb` 为空、`release.*` 全空、`accepted_risks` 为空、需求状态全 open。
- **影响**：独立验证链仍然缺失，且门禁继续给出虚假的绿色 DRC。
- **修复**：把占位板移出项目目录（或让门禁跳过 `work/superseded` 且遇到 0 footprint 判 FAIL）；`project.json` 落实指针/阶段/接受风险；下单前用 KiCad 有头导入 Altium 导出跑一次真 DRC，或在发布清单里写明“无独立 DRC，用户接受”。
- **验收**：门禁报告不再出现对空板的 DRC PASS；`project.json.design/release` 指向 `output/fab/*`；有独立 DRC 报告或书面接受记录。

### R2-02（S1）M-03 残：拨杆加长帽舌尖伸出不足、两处不一致，检查脚本没验伸出量

- **几何复算**（帽按设计放在 (cx, cy, PCB_TOP=11.6)，舌片局部 y=1.9–8.7）：
  - SW1（cy=29.59）：舌尖 y=38.29，距外壁 y=38.0 **只伸出 0.29 mm**；
  - SW2（cy=30.40）：舌尖 y=39.10，伸出 **1.10 mm**；
  - 帽内槽 2.6 mm 宽 vs 拨杆 1.5 mm → y 向窜动 ±0.55 mm；SW1 最差位置舌尖 37.74，**完全退到外壁以内**。
- **检查脚本的盲区**：`check_v5.py` 的 `capa` 盒长度 8.8，从 cy−2.1 起 → 止于 cy+6.7 = 36.29（SW1）/37.1（SW2），SW1 连墙内表面 36.4 都没碰到，因此“cap∩base=0”通过，但**从未验证“穿过窗口并伸出≥可拨长度”**。
- **影响**：外壳 v5 直接打印，SW1 很可能拨不到；加长帽仅靠摩擦套在拨杆上、无卡扣/限位，可能掉落在壳内。
- **修复（v5.1）**：按两处开关 y 坐标分别计算舌片长度，使伸出外壁 ≥1.5 mm；加止挡/卡扣；`check_v5.py` 增加断言：舌尖 y ≥ 38.0+1.5、帽与窗口沿程无碰壁，并在 v5 旧模型上验证必须 FAIL。
- **验收**：断言通过 + FDM 试装拨动 50 次不掉帽。

### R2-03（S2）N-01 未落实：4 颗新去耦电容里 3 颗离 U4 很远，ICD 描述与坐标矛盾

- **实测位置**（`output/fab/spy-cam2-pos.csv`）：U4(82.55, 11.43)；C24(26.42, 19.30) **56.7 mm**、C25(22.35, 19.30) **60.7 mm**、C26(18.29, 18.29) **64.6 mm**、C27(76.71, 20.07) **10.4 mm**。
- **矛盾**：`docs/ICD.md:84` 写“C26 贴芯片下方、C27 贴芯片上方”；响应写“C26/C27 置芯片下/上侧探针选出的净空位”；实测 C26 在板左端，不成立。响应已承认 C24/C25 放在 3V3 主电容区（折衷），但 C26/C27 的“本地”说法只有一半属实（仅 C27 在 10 mm 处）。
- **影响**：不是阻断，但音频芯片电源去耦基本没改善（仅多一颗 100 nF 在 10 mm 外）。
- **修复**：下一版把 C26 挪到 U4 旁 ≥ 无；当前版先改 ICD/响应文字与风险登记（若愿意改板需重新布线/重导/重验，不建议临时打补丁）。

### R2-04（S2）固件声明与代码不一致：任务看门狗未初始化、欠压休息未实现

- `spy-cam2.ino` 只有 `#include "esp_task_wdt.h"` 与两处 `esp_task_wdt_reset()`（167/176 行），**没有 `esp_task_wdt_init` / `esp_task_wdt_add`** → 看门狗未启用，reset 调用无效。
- `config.h:66` 定义了 `BROWNOUT_REST_MS`，但**全固件没有使用** → “欠压复位休息 60 s”未实现。
- 已实现的是：录像拨杆去抖 `recLeverStable()`、开录前 400 ms 音频全零探测；dist 的 bin 生成于 ino 修改之后（08:34 > 08:32），编译产物不旧。
- **修复**：要么在 `setup()` 补 `esp_task_wdt_init(LOOP_WDT_S, true)` + `esp_task_wdt_add(NULL)`、在重启路径读 `esp_reset_reason()` 并延时 60 s；要么把 `docs/VERIFICATION.md §6`、响应与 `STATE` 的“已加”改成“未实现”。改代码后需重新编译。

### R2-05（S2）文档/SSOT 漂移

- `project.json`：stage 0、rev V0.1、需求全 open、`design`/`release` 空、`accepted_risks` 空（见 R2-01）。
- **没有 `docs/netlist_v4.csv`**：新网表只存在 `work/fab-check/netlist-post-n01b.csv`；`scripts/check_pinmap.py:14` 仍读旧的 `docs/netlist_v3.csv`（GPIO 未变所以能过，但 SSOT 指向旧文件）。
- `docs/ICD.md` 机械段仍写“拨杆在上长边（旧顶窗）”，未写 v5 的侧壁窗口与加长帽；ICD:84 见 R2-03。
- `requirements.md` RTM 与 DVT A4 里“咬合段 6 mm / 拧入 6 mm”应为 4.2 mm（见 M-02）；“v5 侧窗+加长帽结构验证通过”与 R2-02 不符。
- `hw.py gates` 仍 5 个 FAIL：`enclosure/` 里 v1–v4 旧 STL 未归档 + v5 base 连通性 26358/28190（内部腔体，与 v1–v5 底座一致的老问题）；Gerber/BOM 检查因路径约定跳过。

### R2-06（S2）M-04 未闭环（已知遗留）

- 摄像头模组尺寸仍是 `CAM=dict(x=103,board=1.6,h=21,lens_len=9,lens_d=14)` 假设；ID 未按 `decisions.md`（平放+斜切面+约 22 mm）重开。外壳 v5 只解了合盖/螺丝/拨杆三题，**不是最终结构**。

### R2-07（S3）BOM_v5 非贴片行列错位

- `docs/BOM_v5.csv` 末尾 5 行把“非贴片”写进了 `LCSC Part #` 列、备注跑到了最后一列；若把 `BOM_v5.csv` 直接上传嘉立创会报错。实际贴片请用编辑器 BOM（`output/fab/spy-cam2-bom.csv`，27 组 57 位号，干净）；顺手把 BOM_v5 的 5 行改回 `Comment=项目名、LCSC 留空、备注在最后`即可。

---

## 3. 覆盖矩阵（18 维，rev2）

| # | 维度 | 状态 | 说明 |
|---|---|---|---|
| 1 | 需求与 RTM | ⚠️ | RTM 已并入 `requirements.md`，但 project.json 未同步；RTM 中两处表述与实测不符（R2-02/R2-05） |
| 2 | 电源入口与保护 | ✅ | E-01 关闭；Q1/TP4056 复核通过 |
| 3 | 充电与电池安全 | ⚠️ | 设计通过；N-03/NTC、N-04/PTC 为已接受风险（K17/K19），DVT 必测 |
| 4 | MCU 最小系统 | ✅ | EN/IO45-46 分析 + 音频自检 + DVT B3/C3 |
| 5 | 去耦与电源完整性 | ⚠️ | U4 仅 C27 在 10.4 mm；C24/C25/C26 远离（R2-03） |
| 6 | 接口与 ESD | ⚠️ | 已接受（K19）：无 SD/CC TVS |
| 7 | 模拟/音频 | ⚠️ | MIC1 长线延期（N-02）；U4 去耦同上 |
| 8 | 通信总线 | ✅ | I2C 上拉/地址未变；pinmap 29/29 |
| 9 | 未用脚/默认电平 | ⚠️ | ES7210 未用输入悬空（K15，低） |
| 10 | 固件协同 | ⚠️ | 去抖/音频探测已加；看门狗/欠压休息声明不实（R2-04） |
| 11 | PCB/DFM | ⚠️ | 制造包数字全过；独立 DRC 仍缺（R2-01） |
| 12 | DFT/可测试性 | ⚠️ | 测试点未加（F-05，下版）；DVT 清单已就位 |
| 13 | 结构/装配 | ❌ | v5 M-01/M-02 关闭；M-03 残、M-04 未闭环 → 外壳不可打印 |
| 14 | 制造包与版本 | ✅ | 白名单 zip、139 唯一孔、57 位号、manifest 13/13、assert_power 旧 FAIL 新 PASS |
| 15 | 供应链 | ⚠️ | 料号未变；新增 C24–C27 沿用 C15849/C28233；库存快照仍旧（12-13） |
| 16 | 文档/评审记录 | ⚠️ | 响应/验证更新及时；project.json/netlist_v4/ICD 机械段未同步（R2-05） |
| 17 | EMC/认证 | ⚠️ | 非目标；K16 天线、N-14 保留 |
| 18 | 评审自身 | ✅ | 所有结论现场重跑；反证：旧网表 FAIL、旧 zip 248→新 139、旧 v4 外壳 FAIL |

---

## 4. 放行条件与整改顺序

**A. PCB / 制造包（rev2）——有条件可下单**
1. 处理 R2-01：移走/隔离占位 `.kicad_pcb`（或修正门禁），用 KiCad 有头复核一次 Altium 导出；无条件做则在发布清单与用户确认里写明“接受无独立 DRC”。
2. 修 R2-07（BOM_v5 非贴片 5 行）；上传用编辑器 BOM + `spy-cam2-pos-mm.csv`。
3. 更新 `project.json`（stage/rev/design/release/accepted_risks/需求状态）、归档 `docs/netlist_v4.csv` 并让 `check_pinmap.py` 指向它、修正 ICD 机械段与 R2-03/R2-05 文字。
4. 已知接受：N-01 音频去耦折衷、N-02 长模拟线、K17–K20（后续版本改）。
5. 下单前仍由用户本人在嘉立创页面确认并付款。

**B. 外壳 v5 —— 暂不可打印**
1. 按 R2-02 改 v5.1 舌尖长度（两处独立计算）、加止挡；`check_v5.py` 增加舌尖伸出量断言 + 旧模型反证。
2. 模组到货实测 + 用户确认 ID（平放+斜切面+22 mm 是否仍成立）→ 建 v6；之后再打印试装（DVT A4）。
3. 归档 v1–v4 旧 STL（移出 `enclosure/`），消除门禁 5 个 FAIL。

**C. 固件**
1. 按 R2-04 补看门狗初始化/欠压休息，或改文档；重新编译并更新 manifest（`spy-cam2.ino.bin` 哈希会变）。
2. 首件按 `docs/DVT-CHECKLIST.md` 执行（A1–D3），尤其 B3/B5/B6/C3。

**停止规则不变**：上游改动（PCB/外壳/固件）任一变更后，重跑全部断言（assert_power、check_fab、check_assembly、check_v5、manifest）并更新发布清单；连续两次补丁引入新 FAIL 则回退。

---

## 5. 复核命令与输出摘要

```text
python -X utf8 scripts/assert_power.py docs/netlist_v3.csv work/fab-check/netlist-post-n01b.csv output/fab/spy-cam2-net.net
  → 旧 netlist_v3 FAIL（Q3-2/Q3-3 不在目标网）；新网表 ok；PCB 网 ok
python -X utf8 scripts/check_fab.py work/review_tmp/rev2zip
  → 139 entries, 139 unique holes, 0 duplicates；hole sizes 0.3:127, 0.9:4, 1:2, 1.5:2, 2.2:4；板框 100.00×27.99；全部 ok
python -X utf8 scripts/check_assembly.py docs/BOM_v5.csv output/fab/spy-cam2-pos.csv 100 28
  → 57 designators match one-to-one；all positions inside
python -X utf8 scripts/check_pinmap.py → 29/29
网表比对（自写）：sch 60 网 233 脚 ↔ pcb 60 网 233 脚，0 差异；VBATF={Q1.2,Q3.3}；VSYS={C8.1,D1.1,Q3.2,U2.1,U2.3}；LSG={Q3.1,R10.1,R9.2}
manifest：13 files，mismatch/missing = 0
STL v5 射线：boss 轴 (6.37,8.81) 底壳 [0–0.6]∪[10.6–17.7]，17.7–24.2 空；壁点 (0.8,19) 底壳止于 24.2、上盖 24.2–25.33；非流形边 base/lid/cap = 0
拨杆帽：SW1 舌尖伸出 0.29 mm（±0.55 窜动后可退到 37.74，外壁 38.0）；SW2 1.10 mm
电容到 U4 距离：C24 56.7 / C25 60.7 / C26 64.6 / C27 10.4 mm
hw.py gates：13/18 非失败，5 FAIL（STL v1–v5）；DRC PASS 仍跑在 work/superseded/import-test-placeholder.kicad_pcb（2129 B，0 footprint）
固件 grep：无 esp_task_wdt_init/esp_task_wdt_add；BROWNOUT_REST_MS 仅定义未使用
```

*评审人：蓝军（独立只读）· 2026-12-16 · 上一轮报告 `docs/review/REVIEW-REDTEAM-2026-12-16.md`（含附录 B）仍然有效。*
