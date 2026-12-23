# spy-cam2 全量终审报告（v6 外壳 / rev6+，2026-12-18）

> 角色：独立评审方（只读）。对象：本次交付清单里的全部原始产物；逐项现场复跑/独立复算，不采信 `VERIFICATION.md` 与 `STATE.md` 的自述。
> 快照：`audit/manifests/release-manifest.json` rev `20261217-v6-enclosure`（26 个文件哈希逐个复算 **26/26 匹配**）；制造包 zip = 7d22199b（91 176 B，已与 rev2 的 f589b52e 不同——板子经过 rev5/rev6 重布）；固件 bin = 1 090 880 B、sha `0ba40012bf5e`；3D = `spy-cam2-pcb-3d-v7-parts.step`（72c02200db）。

## 0. 结论

| 交付件 | 结论 | 说明 |
|---|---|---|
| **PCB 制造包**（`output/fab/spy-cam2-final.zip`） | ✅ **可下单** | 门禁 11/11 0 FAIL；170 唯一孔 0 重复；连接器方向断言 + 反证通过；网表↔PCB 60 网 233 脚 0 差异；0.6 定位孔已从 GKO 移入 NPTH |
| **SMT**（BOM + 坐标） | ✅ **可下单** | 57 位号一一对应；BOM_v5 30 行贴片料 0 缺 LCSC；pos-mm 毫米制；编辑器 BOM 同为 57；下单页仍需看贴片预览 |
| **3D 外壳 v6**（base / lid / 帽 sw1 / 帽 sw2） | ✅ **文件可打印（试装件）**；⚠️ 两件事只能实物确认 | 18/18 断言 PASS + 我的独立射线复算一致；STL 水密单连通；但模组尺寸来自淘宝图（未实测）、FPC 折回路径未建模、**摄像头模组 24P 线序（K9）仍 open** |
| **固件**（`firmware/spy-cam2/dist/spy-cam2.ino.bin`） | ✅ 代码/编译产物一致 | 1 090 880 B / 0ba40012bf5e；WiFi 仅录像时开、看门狗、欠压休息均在代码里核实；未上真机 |
| **文档/清单/门禁** | ⚠️ 主体更新，剩 4 处小漂移 | 见 §4 |

一句话：**PCB、SMT、3D 的当前文件都经得起复算，可以下单；但"完全没有问题"有两件事我不能替你打包票，它们不是文件错，而是外部条件——① 摄像头模组必须向卖家要到 24P 线序图并对上 J1 表（K9，高）；② 外壳 v6 的贴合度要等模组到货实测 + FDM 试装一次（K1），这两项都在 `docs/DVT-CHECKLIST.md` 里。**

---

## 1. 本轮变化与复验（相对 rev4）

- **制造包已换新**：rev5（J4 转向 180°+USB 重布）、rev6（J1 转向 180° 开口朝右、MK1 迁至距 MK2 49.5 mm、J1 +3V3 改底层、N1–N4、G1–G3 护栏）之后整板重布，zip 哈希 7d22199b；`check_fab` / `check_assembly` / `check_connectors` / `assert_power` / `check_pinmap` 全部现场重跑 PASS。
- **钻孔**：170 唯一孔、0 重复（0.3:88 + 0.31:68 = 156 via；NPTH 14 = 2×Ø0.6 J4 定位柱 + 4×Ø0.9 + 2×Ø1.0 + 2×Ø1.5 + 4×Ø2.2）；板框 100.00×27.99；孔在板内、边距 ≥0.2；孔距 min 1.283（≥0.45）/ 过孔 0.468（≥0.254）；最小光圈 0.15189。
- **GKO**：已无 0.6 切割弧（`I0J-` 不再出现），J4 两个 Ø0.6 定位柱孔在 NPTH 钻孔文件里（T05 → (4.777,11.1055)/(4.777,16.8855)）——上一轮"0.6 内轮廓 CAM 识别"的隐患消除。
- **连接器方向**（`check_connectors.py`）：J4 开口朝左、12 个信号焊盘 x 5.864..5.865 在内侧；J1 开口朝右、本体 x 95.408..99.982、24 个信号焊盘 cx 95.262 在板内侧、2 个固定脚 cx 97.165 在边侧、无悬出；J2 信号排在轮廓内侧。`--selftest` 两个反例（J1 转 180°、J2 翻转）均 FAIL。
- **网表/电源**：`docs/netlist_v4.csv` ↔ `spy-cam2-net.net` 60 网 / 233 脚 / 0 差异；`assert_power.py` 12 规则 + 分压（R9=10k/R10=100k → Vgate 4.545 V）PASS；`check_pinmap` 29/29。
- **SMT**：`check_assembly` 57 位号一一对应、全在板内；`spy-cam2-bom.csv`（编辑器）与 `BOM_v5.csv` 均 57 位号；`spy-cam2-pos-mm.csv` 毫米制、57 行、Layer 全 T。
- **门禁**：`hw.py gates .` → **11/11 非失败、0 FAIL**（`audit/reports/gates-20261218-014610.md`，本次评审生成）；发布门禁 28/28 PASS；ERC/DRC 如实 SKIP（无 .kicad_pcb）。
- **固件**：`spy-cam2.ino` 里 `net_start()` 只在 `startRecording()` 末尾调用、`net_stop()` 并入 `stopPeripherals()`，`loop()` 里旧的"待机开热点"已删除；`lightSleepUntilOn()` / `fatalRetry()` 循环内 `esp_task_wdt_reset()` 仍在（139/147）；`ESP_RST_BROWNOUT` 60 s 休息仍在；`firmware/build` 与 `dist` 的 bin 同为 0ba40012bf5e。

## 2. 外壳 v6 独立复算（不复用 check_v6 的结论）

| 项 | 我的射线/几何结果 | 判定 |
|---|---|---|
| base / lid 外形 | base bbox z 0..20.2；lid z 19.0..22.0；非流形边 0，连通 30548/30548、18868/18868 | ✅ |
| 合盖重叠 | 壁点 (0.8,19)：底壳止于 20.2，上盖 20.2–21.33 → **0 重叠** | ✅ |
| 螺丝轴 (6.37,8.81) | 轴线实心仅 12.6–13.7（颈部顶）；导向孔 13.7–20.2（深 6.5），上盖 Ø2.4 通孔；M2×6 从盖顶 22.0 拧入 → 咬合 20.2→16.0 = **4.2 mm**，孔底余 2.3 | ✅ |
| 镜头窗 | 沿 X、在 (y=19,z=9.5) 处无右端壁材料；r=4.6 处无材料；r=5.4 处仅有 114.4–115.0 的倒角壁 → Ø10 直孔 + Ø12 外口倒角；镜头前表面 x=113.4、端面 116.0 → 凹深 2.6 | ✅ |
| 摄像头头包络 | (x=110,z=9.5) 沿 y：只有 0–1.6 与 36.4–38 两壁，中间为空 → 9×9×4.82 头放得下；`check-v6` 0 重叠 | ✅（尺寸依据是淘宝图，K1 待实测） |
| 拨杆帽 v6 | sw1/sw2 世界舌尖均 **40.10**（外壁 38.0 → 伸出 **2.10**；-0.55 窜动后 39.55 ≥ 39.5）；帽高 6.0，顶 18.6 < 上盖内面 19.0；帽腔 (0.1,0.1) 处 0–4.3 空、4.3–6.0 实心（4.3 深腔 + 顶止挡）；(0.1,0.9) 处 0–0.8 实心（1.6 卡口台阶）、0.8–4.3 空 | ✅ |
| 盖面孔位 vs 新贴片坐标 | MK1(1620,90)→盖面 (43.71,7.29)；MK2→(93.16,9.50)；D2→(19.83,8.00)；D3→(34.56,8.00)，全部与 `pos-mm` 换算一致；孔轴通、孔边有壁 | ✅ |
| 侧窗 / USB / SD | 侧壁 (28.98,37.2) 与 (69.77,37.2) 沿 z 在 12.4–18.8 为空（窗口）；USB 中心线 x<2.1 无料；SD 窗左右 4 mm 通、下沿余量 0.4 | ✅ |
| 旧帽反证 | v5.1 帽顶 19.6 > 19.0，与盖重叠 20.64 mm³ → 断言按预期 FAIL | ✅ |
| 壁厚 | 主壁 1.6、限位筋 1.5×1.6、帽 X 壁 1.2 / Y 壁 1.4；按嘉立创 FDM 参数（推荐 ≥1.6、<1.2 易缺料）检查通过 | ⚠️ 1.2 为下限附近，试装时留意帽壁 |

**仍需实物确认（不是文件缺陷）**：K1 模组实测尺寸/镜头中心；FPC 从头部折回 J1 的弯折路径未建模（`check_v6` 只验头部包络）；**K9 摄像头 24P 线序**（本项目 J1 表 10/11=空、12=D7、13=D6…；立创·衡山派官方表 10=DVDD、11=DOVDD、13=XCLK → 不一致；不能照抄"10/11 接 GND"）。下单买模组前必须向卖家索要线序图逐脚对照 `netlist_v4.csv` 第 3 节。

## 3. 仍需你（用户）知道/接受的事项

1. **无独立 KiCad DRC**：门禁如实 SKIP（`accepted_risks` 已登记）。可让人在有界面 KiCad 里导入一次，或接受。
2. **K9 模组线序（高）** 与 **K1 模组实测**：见 §2；影响摄像头能否出图与外壳最终定型，不影响这次 PCB/SMT/外壳文件本身。
3. **3D 结构件**：当前 v6 四件（base、lid、帽 sw1、帽 sw2——两枚帽长度不同，不可互换）用作 **FDM 试装件**很合适；正式打印单建议试装 + 模组测量之后再下。
4. **接受风险照旧**：N-01 音频去耦折衷、N-02/MIC1 净空小段 0.34 mm、F-05 无测试点、K17–K20（无 NTC/热预算/保险丝 TVS/降额）、第 11 轮评审的 #3 充电灯语 CHRG→IO43 下版、#5 U4 去耦 3 mm、#7 测试点/0Ω。
5. **首件 DVT**（`docs/DVT-CHECKLIST.md`）到货后逐项做：A1–A5、B1–B6、C1–C9、D1–D3。

## 4. 发现的文档/流程小漂移（不阻断下单，建议顺手修）

| # | 位置 | 现状 | 应为 |
|---|---|---|---|
| D1 | `docs/ICD.md:116` | 仍写"外壳 116 × 38 × **26** mm"（同文件 117 行已写 v6 22 mm 摄像头） | 116×38×22，与 `project.json` 一致 |
| D2 | `docs/ICD.md:12` | "外壳 v3/v4 模型" | v6 |
| D3 | `enclosure/README.md` | 仍只描述 v5 / v5.1，无 v6（时间戳 12-16） | 补 v6 一节（4 个文件、18/18、帽不可互换） |
| D4 | git 工作区 | 最后一次提交是 `5073a62`/tag `v0.6-rev6`；之后 v6 外壳、固件 WiFi、清单、文档全部**未提交**（`git status` 一大串 M/??） | commit + tag（如 `v0.7-v6`）后再下单 |
| D5 | `audit/manifests/release-manifest.json` | 26 个文件里混入被取代的 v54 底/盖、v51 帽；`enclosure/` 目录仍留着 v5/v51/v53/v54 文件 | 归档旧版或标注 superseded；`project.json.release` 已只指 v6，下单按 project.json 取即可 |

## 5. 下单操作清单（照着做）

- **PCB**：传 `output/fab/spy-cam2-final.zip`（10 文件白名单，勿再加别的）；2 层、1.6 mm、100×28；读一遍嘉立创 CAM 确认再付款；接受"无独立 DRC"。
- **SMT**：传 `docs/BOM_v5.csv`（或 `output/fab/spy-cam2-bom.csv`）+ `output/fab/spy-cam2-pos-mm.csv`；核对贴片预览的 1 脚方向（U1、U4、J4、Q1/Q3、D2/D3、SW1/SW2）与位号位置；核对 13 个扩展库料的费用与实时库存（BOM 库存快照为 12-13）。
- **3D**：传 `enclosure/spy-cam2-base-v6.stl`、`spy-cam2-lid-v6.stl`、`spy-cam2-lever-cap-v6-sw1.stl`、`spy-cam2-lever-cap-v6-sw2.stl`（两枚帽不可互换）；建议 PETG/ABS；先试装（A4）。
- **固件**：`firmware/spy-cam2/dist/spy-cam2.ino.bin`（0ba40012bf5e），首次烧录按 README/DVT。

## 6. 复核命令与输出摘要

```text
manifest rev 20261217-v6-enclosure → 26 files, bad=0
hw.py gates . → 11/11 非失败、0 FAIL（audit/reports/gates-20261218-014610.md；发布门禁 28/28）
check_fab rev6zip → 170 entries / 170 unique / 0 dup；0.3:88, 0.31:68, 0.6:2, 0.9:4, 1:2, 1.5:2, 2.2:4；outline 100.00×27.99；hole spacing ok；EXIT 0
check_assembly BOM_v5 + pos → 57 designators、inside；check_pinmap → 29/29；assert_power → 12 规则 + Vgate 4.545 V ok
check_connectors → J4 朝左 ok / J1 朝右 ok / J2 ok；--selftest 两反例均 FAIL
网表比对（自写）：60 网 233 脚 ↔ PCB 60 网 233 脚，0 差异
STL 射线：base 止 20.2 / lid 20.2 起；boss 轴 12.6–13.7 实心 + 13.7–20.2 空；镜头窗 r≤4.6 空、r=5.4 有 114.4–115.0 倒角壁；帽舌尖 40.10 / 伸出 2.10；帽腔 0–4.3 空、4.3–6.0 顶止挡
固件 bin=build=dist=0ba40012bf5e（1 090 880 B）；grep net_start→startRecording、net_stop→stopPeripherals；sleep 循环 esp_task_wdt_reset 139/147
```

*评审人：蓝军（独立只读）· 2026-12-18 · 前几轮报告（REV1–REV4）继续有效。*
