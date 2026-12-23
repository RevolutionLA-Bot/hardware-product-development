# spy-cam2 下单前终审报告（rev4，2026-12-16）

> 角色：独立评审方（只读）。对象：呈交下单的当前版本全部原始文件；现场重跑，不采信自述。
> 快照：`audit/manifests/release-manifest.json` rev 20261216-rev4（16 个文件哈希逐个复算 **0 不符**）；制造包 zip 仍为 f589b52e（与 rev2 相同）；固件 bin = 1 090 848 B、sha `43ddafd6e329…`（`firmware/build` 与 `dist` 一致）。

## 0. 订单结论（先看这张表）

| 订单 | 结论 | 你必须当场确认/接受的 |
|---|---|---|
| **PCB（Gerber + 钻孔 zip）** | ✅ **可以下单** | ① 接受"无独立 KiCad DRC"（已写入 `accepted_risks`，门禁如实 SKIP）；② 下单页/工程确认里留意 USB-C 的两个 Ø0.6 内轮廓（在 GKO 里，不在钻孔文件里）能否做——不能做就让嘉立创 CAM 按最小锣刀处理或改 0.6 孔，**不要让它们被忽略** |
| **SMT（BOM + 坐标）** | ✅ **可以下单** | ① 下单页的贴片预览逐件核对 1 脚方向（U1 模块、U4 QFN、J4 USB-C、Q1/Q3、D2/D3、SW1/SW2 最容易转错）；② 库存/价格以页面现时为准（BOM 库存快照是 12-13）；③ 13 个扩展库料有上料费；④ BOM 用 `docs/BOM_v5.csv` 或编辑器 BOM `output/fab/spy-cam2-bom.csv`（前者末尾 5 行非贴片无位号，JLC 会自动忽略；不放心的删掉这 5 行再传） |
| **3D 结构件（底壳/上盖 v5 + 加长帽 v5.1×2）** | ⚠️ **只能当"试装件"打印，不是最终外壳** | **M-04 未闭环**：摄像头模组尺寸仍是假设值、未实测；当前 v5 是"竖放模组/26 mm/平端面"，与 12-13 已确认的"平放+顶端斜切面+约 22 mm"不一致。先 FDM 试装验证（DVT A4/A5），模组到货实测 + 你重新确认 ID 后建 v6 再下正式打印单 |

一句话：**PCB 和 SMT 的文件已经过全量复验，可以下单（按上表做两个确认）；3D 结构件现在只适合先打一套试装件，不能承诺"最终结构完全没问题"——那是唯一还没闭环的 M-04。**

---

## 1. R3-01 固件看门狗复核：已关闭

- `spy-cam2.ino:130` `lightSleepUntilOn()` 循环内 `esp_light_sleep_start(); esp_task_wdt_reset(); delay(5);`；`:138` `fatalRetry()` 同样加了；主循环 182/191 保留。
- 重编译产物：`firmware/build/spy-cam2.ino.bin` 与 `firmware/spy-cam2/dist/spy-cam2.ino.bin` 一致，1 090 848 B，sha `43ddafd6e329…`，与 rev4 manifest 一致；`hw.py gates` 固件行 PASS。
- `docs/DVT-CHECKLIST.md` 新增 A5（待机 ≥60 分钟不复位）。
- 小笔误（S3）：`VERIFICATION.md §9` 与 `RESPONSE-REDTEAM-REV3` 写的是 "1,090,438 B"，实际文件/清单/门禁都是 **1,090,848 B**（数字顺序写反），不影响功能，顺手改一下文字即可。

## 2. 全量复验结果（rev4 现场重跑）

| 项 | 结果 | 证据 |
|---|---|---|
| 发布清单 | ✅ 16/16 哈希匹配 | 自写脚本逐个 sha256/大小复算，bad=0 |
| 门禁 `hw.py gates .` | ✅ 11/11 非失败、0 FAIL | `audit/reports/gates-20261216-193309.md`；DRC 如实 SKIP（无 .kicad_pcb）；BOM/CPL 57=57；4 个 STL PASS；固件 PASS；发布门禁 18/18 |
| 制造包 zip | ✅ 10 个白名单文件 | GTL/GBL/GTS/GBS/GTO/GBO/GTP/GKO + PTH/NPTH 钻孔；无 GDL/GDD/飞针/必读 |
| 钻孔 | ✅ 139 唯一孔、0 重复 | 127×Ø0.3（via）+ 4×Ø0.9 + 2×Ø1.0 + 2×Ø1.5 + 4×Ø2.2；板框 100.00×27.99；孔在板内且边距 ≥0.2；最小光圈 0.152 mm |
| 网表 | ✅ 60 网 / 233 脚 / 0 差异 | `docs/netlist_v4.csv` ↔ `output/fab/spy-cam2-net.net` 逐脚一致；Q3.2=VSYS、Q3.3=VBATF、R9/R10 正确 |
| 电源断言 | ✅ 旧 FAIL / 新 PASS | `assert_power.py docs/netlist_v4.csv` ok；`output/fab/spy-cam2-net.net` ok |
| BOM / CPL | ✅ 57 位号一一对应 | `check_assembly.py` BOM_v5 ↔ pos：57/57、无重复、全在板内；SMT 30 行 LCSC 料号 **0 缺失**；pos-mm 毫米制、全部 Layer=T、旋转 0/90/180/270 |
| 外壳 STL | ✅ 4 个文件水密单连通 | base 28190/28190、lid 17036/17036、两枚帽 32/32，非流形边全 0 |
| 外壳装配链（独立复算） | ✅ | boss 轴 (6.37,8.81) 实心仅 11.6–17.7（导向孔 17.7–24.2，深 6.5；M2×6 咬合 4.2 mm）；壁点 (0.8,19) 底壳止于 24.2、上盖 24.2–25.33 → base∩lid=0；v5.1 两枚帽舌尖世界坐标均 **40.10**（外壁 38.0，伸出 2.10 mm）；`check-v5.json` 含旧帽反证（旧帽 37.74 必须 FAIL） |
| 固件 | ✅ 编译产物与源码同步 | 1090848 B；bin=build=dist=manifest；29/29 引脚表 |

## 3. 下单前还存在的"非文件错误"清单（都已明示）

**必须由你（用户）接受或确认的**
1. **无独立 KiCad DRC**：两次尝试导入均失败，本次门禁如实 SKIP；`project.json.accepted_risks` 已登记。想更稳：让开发者在有界面的 KiCad 里导入 `work/verify/ad/spy-cam2/Board1/PCB1.pcbdoc` 跑一次 DRC 再下单；不做则视为你接受该风险。
2. **M-04 结构 ID**：见 §0 第三行；影响的是 3D 结构件，不影响 PCB/SMT。
3. **3D 打印设置**：建议 PETG/ABS（PLA 约 55–60 ℃ 软化，壳内充电+WiFi 可能接近）；底壳开口朝上、上盖平面朝下打印；帽件很小（6.4×12.6×7 mm），其"底部 1.6 mm 卡口"处有一个约 0.2 mm 的凸台，普通 FDM 0.4 mm 喷嘴可能打不出——帽主要靠 1.6 mm 槽与 1.5 mm 拨杆的摩擦配合，试装时确认不掉即可；底壳底面有 4 个 Ø1.6 贯通小孔（消除内部封闭腔的结果），属可接受外观。

**下单页上要当场核对（不是设计缺陷，是流程防错）**
4. PCB 下单页：确认层数 2、尺寸 100×28、板厚 1.6、工艺确认单里那两个 Ø0.6 内轮廓被识别；收到 CAM 工程确认/DFM 提示要读一遍再付款。
5. SMT 下单页：上传 BOM（`docs/BOM_v5.csv` 或编辑器 BOM）+ `output/fab/spy-cam2-pos-mm.csv`，核对匹配到的料号、贴片预览的方向与位号位置；确认 13 个扩展库料的费用与库存；缺货料按 BOM 备注选同规格替代前先问开发者。
6. 3D 打印下单页：传 4 个 STL（base-v5、lid-v5、lever-cap-v51-sw1、lever-cap-v51-sw2 —— 注意两枚帽**长度不同，不能互换**）。

**已知接受、下版再改（`project.json.accepted_risks` 已列）**
7. N-01 音频去耦折衷（仅 C27 在 U4 旁 10.4 mm）；N-02 MIC1 长模拟线；F-05 无测试点；K17 无 NTC；K18 无热预算；K19 无 PTC/TVS/SD ESD；K20 D1/LDO 降额偏紧；K11/E-02 待 DVT 示波器；K12/K13 待实测。

## 4. 口径

- **设计闭环**：PCB/制造包 ✅（门禁如实、清单哈希锁定、断言+反证齐）；外壳 v5+v5.1 结构断言 ✅（试装件）；固件源码 ✅（编译通过，未上真机）。
- **可打样**：PCB ✅ 可下单（2 个确认项）；SMT ✅ 可下单（预览/库存核对）；3D ⚠️ 仅试装件。
- **成品可用**：未验证 —— 到货后按 `docs/DVT-CHECKLIST.md`（A1–A5、B1–B6、C1–C9、D1–D3）执行；固件、电池极性、USB-C 定位柱、摄像头线序/尺寸都在首件清单里。

*评审人：蓝军（独立只读）· 2026-12-16 · 前三轮报告：`REVIEW-REDTEAM-2026-12-16.md`、`REVIEW-REDTEAM-REV2-2026-12-16.md`、`REVIEW-REDTEAM-REV3-2026-12-16.md`。*
