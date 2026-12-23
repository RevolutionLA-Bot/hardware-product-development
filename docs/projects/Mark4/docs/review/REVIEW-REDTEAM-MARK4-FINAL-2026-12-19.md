# Mark4 全量审核报告（2026-12-19，更名后）

> 角色：独立评审方（只读）。对象：`Projects/Mark4` 当前工作树（HEAD `46aae00`，工作区干净）全部交付件；现场重跑 + 独立复算，不采信 README/STATE/VERIFICATION 自述。
> 快照：`audit/manifests/release-manifest.json` rev `20261219-mark4.2`（17 个文件哈希逐个复算 **17/17 匹配**）；zip = `748c2de579`；网表 `mark4-net.net` = `d1c88418`；SMT BOM = `4796fd43`；pos-mm = `9356f412`；固件 bin = 1 091 408 B、`7d3c036d82`；3D = `mark4-pcb-3d-v7-parts.step`（`eff97a30`）；外壳 base = `81f8901a`、lid = `fa1a0fbe`。

## 0. 结论

| 交付件 | 结论 | 备注 |
|---|---|---|
| **PCB 制造包**（`output/fab/mark4-final.zip`） | ✅ **可下单** | 10 文件白名单、166 唯一孔 0 重复（0.3:88、0.31:68、0.6:2、1.0:2、1.5:2、2.2:4）、0.9 定位孔已取消、板框 100.00×27.99、连接器方向断言 PASS、网表 60 网 233 脚 0 差异 |
| **SMT**（`mark4-smt-bom.csv` + `mark4-pos-mm.csv`） | ✅ **可下单** | 30 行 / 57 位号 / 0 缺 LCSC；SW1/SW2 已换 G5（C49023768）、旋转 180°；编辑器 BOM 57 位号一致 |
| **3D 外壳 v6**（`mark4-base-v6.stl`、`mark4-lid-v6.stl`，**不再有拨杆帽**） | ✅ 可打印（**试装件**） | `check-v6` 21/21 PASS + 我的独立射线一致；仍受 K1（模组尺寸来自淘宝图）约束；正式打印单等试装 + 模组实测 |
| **固件**（`firmware/mark4/dist/mark4.ino.bin`） | ✅ 代码/编译一致（未上真机） | 1 091 408 B / `7d3c036d82`；build=dist=manifest；WiFi 仅录像时开、开而不录浅睡（N1 唤醒电平已改 HIGH）、看门狗/欠压休息均在码内核实 |
| 文档/清单/门禁 | ⚠️ 主体已同步，剩 6 处小漂移 | 见 §4（均不阻断下单） |

一句话：**PCB、SMT、3D 文件都过了复算，可以下单；两件外部事项仍未闭环——K9 模组 24P 线序（按 ICD §3A 向卖家要线序图）与 K1 模组实测 + 试装；另外 G5 规格书没入库，"推柄 +1.0 mm"目前是按 G4 模型推的，到货请量一下。**

---

## 1. 本轮（更名 Mark4 之后）变化核对

| 变化 | 我的核验结果 |
|---|---|
| 更名 Mark4 + 交付件 `mark4-*` | `output/fab/` 已是 `mark4-final.zip / mark4-net.net / mark4-pos.csv / mark4-pos-mm.csv / mark4-bom.csv / mark4-smt-bom.csv`；`output/3d/mark4-pcb-3d-v7-parts.step`；`enclosure/mark4-{base,lid}-v6.*`；固件 `firmware/mark4/`；EDA `design/lceda/mark4/mark4.eprj3`。旧 `BOM_v4.csv` 已不在 `output/fab/`。 |
| SW1/SW2 转 180° + 换 G5 | 网表：`SW1.1=GND、SW1.2=SW_PWR、SW1.3=NC`；`SW2.1=GND、SW2.2=SW_REC、SW2.3=NC`（pin1↔pin3 随镜像互换，等效 ON 方向不变）；BOM_v5/smt-bom/编辑器 BOM 均为 `MST-12D18G5 / C49023768`；pos-mm 两行 `Rotation=180`；`check_fab` 不再有 4×Ø0.9 孔。 |
| J4 两 Ø0.6 定位柱孔改 NPTH 焊盘 | NPTH 钻孔含 `T01 C0.60000` @ (4.777,11.1055)/(4.777,16.8853)；GKO 736 B 无切割弧；代价是 GTL/GBL 各出现一个 Ø0.001 mm 极小 flash、GTS/GBS 各 2 个 0.1026 开窗（见 §4）。 |
| 外壳 v6 优化（S2-A/B/C） | 上盖：mic 孔 Ø2.0 + 内密封环（OD6/ID2，z 13.9–19.0）、LED 孔 Ø3.0、沉头 Ø4.2；`check-v6.json` **21/21 PASS**（含 `fpc_corridor_clear` 3432 点 0 占用、`lever_reach`、`switch_peg_handling`）。我的独立射线：lid z 13.9–22.0；mic 中心空、r=1.6 处 13.9–22.0 实心（环壁）、r=3.6 处仅 19.0–22.0；LED 中心与 r=1.2 空、r=2.2 实心；base 止于 20.2、lid 20.2 起 → 无重叠。 |
| 拨杆帽取消 | `enclosure/` 仅 base/lid 两个 STL+STEP；`project.json.release.enclosure` 与 `output/README.md` 也只剩 2 个 STL。SW 推柄直接穿侧窗（G5 模型按 G4 3D 实体 +1.0 mm 推算：SW1 伸出 1.54 mm、SW2 2.35 mm）。 |
| 固件（WiFi 仅录像时开 / 开而不录浅睡 / 唤醒电平） | `net_start()` 只在 `startRecording()`、`net_stop()` 并入 `stopPeripherals()`；`standbyUntilRecOrOff()`：`SW_REC` 低电平唤醒、`SW_PWR` **高电平**唤醒（N1 已改对），退出时 disable 两个唤醒源；`lightSleepUntilOn()`：`SW_PWR` 低电平唤醒并 disable `SW_REC`；三个浅睡循环（140/154/165 行）都喂狗；`WIFI_AP_SSID "Mark4"`；`check_pinmap` 29/29。 |
| 原理图版式清理 | 重导网表与 PCB 网表 60 网 233 脚 0 差异（我独立比对，与签字版一致）。 |

## 2. 现场复验（本次全部重跑）

```text
manifest rev 20261219-mark4.2 → 17 文件，bad=0
hw.py gates . → 9/9 非失败、0 FAIL（audit/reports/gates-20261219-215305.md；发布门禁 19/19）
check_fab（从 mark4-final.zip 解包）→ 166 entries / 166 unique / 0 dup；hole spacing min 1.283 / via 0.468；outline 100.00×27.99；全部 ok
check_connectors → J4 朝左 ok；J1 朝右 ok（信号焊盘 95.262 内侧、固定脚 97.165 边侧）；J2 ok
assert_power → 12 规则 + 分压 4.545 V（R9=10k / R10=100k）ok；check_pinmap 29/29
网表比对（自写）：netlist_v4 60 网 233 脚 ↔ mark4-net.net 60 网 233 脚，0 差异
J1 24 脚表（ICD §3A）↔ netlist_v4：逐脚一致（10/11=NC；25/26=GND）
BOM：mark4-smt-bom.csv 30 行 / 57 位号 / 0 缺 LCSC；mark4-bom.csv 27 行 / 57 位号；check_assembly(BOM_v5 ↔ pos-mm) 57/57 PASS
外壳：check-v6.json 21/21 PASS；base/lid 非流形边 0、单连通（30548/30548、19786/19786）
固件：dist=build=7d3c036d82；源码与 bin 时间顺序正确（12-18 18:49 → 12-19 02:08）
git：HEAD 46aae00，工作区干净
```

## 3. 仍未闭环 / 需你拍板或外部确认

1. **K9 摄像头 24P 线序**：`docs/ICD.md §3A` 已把 J1 24 脚表定成采购规格（10/11=NC，12=D7…）；**买模组前必须向卖家要线序图逐脚对照**，且必须是 3.3 V 单电源带外围的模组（本板不提供 DVDD/DOVDD 轨）。立创官方表与本板不同，不可照抄。
2. **K1 模组实测 + 试装**：外壳 v6 的镜头窗、支撑台、限位筋、FPC 通道全部基于淘宝尺寸图（头 9×9×4.82、全长 21.5、尾 12.5×5.0）；到货卡尺复测并重跑 `check_v6.py`，先 FDM 试装（DVT A4/F3）。
3. **G5 推柄 +1.0 mm 的证据**：`datasheets/` 只有 G4 的 `C49023767.pdf`，**没有 G5 `C49023768` 规格书**；`check_v6.py` 是在 G4 3D 实体 tip_y（38.54/39.35）上加 1.0 mm 得 G5 伸出 1.54/2.35 mm。VERIFICATION §20 已把"G5 实物到货核对柄长"列为未闭环——请补 G5 规格书入库或到货实测；若 G5 并未加长 1 mm，SW1 只伸出 0.54 mm，会很难拨。
4. **SW1 装配动作**：SW1 转 180° 后 2 个 Ø0.7 定位柱落在板内（板坐标 y≈27.79），**贴片后、装壳前须剪平**（不剪会垫高 0.5 mm）；SW2 定位柱在板边外，无需处理。已写入 `output/README.md` 与 DVT A4。
5. **无独立 KiCad DRC**：门禁如实 SKIP，`accepted_risks` 已登记；接受或人工在 KiCad 复核一次。
6. 既有接受项不变：N-01 音频去耦折衷、N-02 MIC1 长线（42.40 mm）、F-05 无测试点、K17–K20、R6 充电灯语（CHRG→IO43 下版）、评审 #5 U4 去耦 3 mm、#7 测试点/0Ω。
7. 首件 DVT：`docs/DVT-CHECKLIST.md`（A1–A5、B1–B6、C1–C9、D1–D3、F1–F7）。

## 4. 本轮发现的小漂移（S3，不阻断下单，建议顺手修）

| # | 位置 | 现状 | 建议 |
|---|---|---|---|
| D1 | `scripts/check_assembly.py` | 位号按空格切分 → 对逗号位号的 `mark4-smt-bom.csv` 报 `EXTRA …`（EXIT 1）；只对 `docs/BOM_v5.csv` 通过（我独立解析 smt-bom：30 行 57 位号 0 缺料号，内容没问题） | `re.split(r'[,\s]+', des)`；或说明该脚本只验 BOM_v5 |
| D2 | `docs/risks.md:13` | K9 行格式损坏：新旧两行粘在一起（同时出现"中"和"高"） | 拆成一行，等级定一个 |
| D3 | `docs/requirements.md` | R11 写"孔底余 0.9 mm"（射线实测导向孔 13.7–20.2、螺钉尖 16.0 → 孔底余 **2.3 mm**）；R12 写 `check-v6.json 20/20`（现为 21/21） | 改 2.3 mm / 21/21 |
| D4 | `enclosure/README.md` | 残留两处旧文："4 个 STL 均…"（现 2 个）、"帽壁 1.2 mm 在下限附近"（帽已作废） | 改 2 个 STL，删帽壁句 |
| D5 | `firmware/mark4/mark4.ino:172` | 启动日志仍打印 `[spy-cam2] boot`（SSID 已是 Mark4） | 改成 `[mark4] boot` |
| D6 | git | 最新提交 `46aae00`（SW 修正 + 重导制造包 + 清单 rev mark4.2）**没有打 tag**；`v0.8-mark4` 指向更早的 `c14096a` | `git tag v0.8.1-mark4`（或 v0.9） |
| D7 | 制造包 DFM 预期 | 为让 0.6 孔回到 NPTH，GTL/GBL 各带 1 个 **Ø0.001 mm** 极小 flash、GTS/GBS 各 2 个 0.1026 开窗 | 嘉立创 DFM 可能就"极小焊盘"发问——确认是 NPTH 定位孔工艺残留、无电气意义即可；下单页一并确认 2×Ø0.6 圆孔 |
| D8 | `output/fab/verify/` | 解包出来的 10 个 Gerber/钻孔放在 `output/fab/` 下（白名单外） | 勿上传；可移到 work/ 避免误选 |

## 5. 下单清单（按 `output/README.md`）

- **PCB**：只传 `output/fab/mark4-final.zip`（`748c2de579…`）；2 层、1.6 mm、100×28；DFM 确认 2×Ø0.6 NPTH 与极小 flash；接受无独立 DRC；付款本人完成并归档。
- **SMT**：只传 `mark4-smt-bom.csv`（`4796fd43…`，30 行 57 位号）+ `mark4-pos-mm.csv`（`9356f412…`）；确认 **SW1/SW2 旋转 180°**、G5 料号 C49023768（库存 891，页面现查）；预览逐件核对 1 脚方向；13 行扩展料上料费。
- **3D**：只传 `enclosure/mark4-base-v6.stl`、`enclosure/mark4-lid-v6.stl` 各 1 件（**没有帽**）；黑色 PLA/FDM 试装件；装配前剪 SW1 定位柱；正式打印单等试装 + 模组实测。
- **固件**：`firmware/mark4/dist/mark4.ino.bin`（`7d3c036d82…`），SSID `Mark4`，按 `docs/DVT-CHECKLIST.md` 首件验证。

*评审人：蓝军（独立只读）· 2026-12-19 · 前几轮报告（REV1–REV4、FINAL 12-18、独立评审 12-18 FINAL/R2）继续有效。*
