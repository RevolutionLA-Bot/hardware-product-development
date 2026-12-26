# 验证记录（Mark4 电路板 rev2，2026-12-16，蓝军评审整改后）

所有结论均为本次整改后现场重跑；快照 `audit/manifests/release-manifest.json`（rev 20261216-rev2）。

## 1. 编辑器设计检查（嘉立创EDA 专业版 4.1.126）

- 最终：**0 错误、0 未连通**。
- 整改内容：Q3 电源切换管方向修正（E-01）、R9 100k→10k、新增 C24–C27 音频去耦（N-01）、VSYS/VBATF/+3V3 局部重布、17 条零长度 GND 垃圾线清除。

## 2. 制造文件核对（scripts/check_fab.py，白名单包）

`output/fab/mark4-final.zip` 仅含 10 个制造文件（去掉 GDL/GDD/飞针/必读与重复钻孔）：

```
ok  drill files: 139 entries, 139 unique holes, 0 duplicates
    hole sizes (mm: count): 0.3: 127, 0.9: 4, 1: 2, 1.5: 2, 2.2: 4
ok  4×Ø2.2（安装孔）/ 2×Ø1.5（电池线孔）/ 4×Ø0.9（拨杆柱）/ 2×Ø1.0（SD 定位）
ok  最小孔 0.3 mm；板框 100.00 × 27.99 mm；所有孔在板内、孔边 ≥0.2 mm
```

> 与评审 F-01 对照：旧包 248 条目=130 唯一孔+118 重复；新包 **139 唯一孔（127 via + 12 NPTH）、0 重复**。

## 3. 网表与电源回归

- 电路板 ↔ 原理图：60 条网络、0 差异（整改中新增 4 电容后仍一致）。
- `scripts/assert_power.py`：旧网表 `netlist_v3.csv` **FAIL**、整改后 `netlist-post-n01b.csv` 与 PCB 网表 `net-rev2.net` **PASS**（Q3.2=VSYS、Q3.3=VBATF）。

## 4. 贴片装配核对

`docs/BOM_v5.csv` ↔ `output/fab/mark4-pos.csv`：**57 个位号一一对应**（53 + 新增 C24–C27），无重复、全部在板框内；另出毫米制 `mark4-pos-mm.csv` 供手工上传。

## 5. 外壳 v5 装配链检查（work/enclosure/check_v5.py）

`enclosure/check-v5.json` 全部 PASS：

- base∩lid = 0（评审 M-01 修复）；
- 四个螺丝柱轴向 18–25.8 mm 全通、z=20 有咬合壁（M-02）；
- 两个拨杆侧窗贯通、加长帽与壳体 0 重叠（M-03，需试装调舌片）；
- USB/SD 开口贯通；
- 电池/摄像头/镜头/USB 插头/SD/插头包络与壳、板全 0。
- **注意**：三维模型需用“零件模式（Parts）”导出；整体模式（Outfit）会把全板合成一个实体，导致包络数字失真。`output/3d/mark4-pcb-3d-v5-parts.step` 为可用版本。

## 6. 固件

- 编译通过：程序 34%、内存 28%；`check_pinmap.py` 29/29。
- 新增：录像拨杆去抖、30 s 任务看门狗、欠压复位休息 60 s、开录前 400 ms 音频全零探测（日志+三闪）。
- **仍未上真机**；按 `docs/DVT-CHECKLIST.md` 执行首件。

## 7. 未完成/待人工

- KiCad 独立 DRC：本机导入器不可用（EasyEDA Pro 不认文件夹工程、Altium 导入无界面崩溃）；建议下单前人工用 KiCad 打开 `work/verify/ad/Mark4/Board1/PCB1.pcbdoc` 复核一次。
- M-04（结构 ID 与实测包络）待摄像头模组到货并由用户重新确认；N-02（MIC1 长模拟线）记为下版改进；测试点（F-05）本版未加。


## 8. REV2 复审整改（rev3，2026-12-16）

- **门禁**：`hw.py gates .` → **11/11 非失败、0 FAIL**（`audit/reports/gates-20261216-162225.md`）；DRC 如实 SKIP（不再出现空板假 PASS；`_aihw/bin/hw.py` 已加护栏）。
- **固件**：`setup()` 真实加入 `esp_task_wdt_init+add`（失败回退 reconfigure）与 `ESP_RST_BROWNOUT` 60 s 浅睡休息；重新编译 34%/28%（bin sha 18f561547570…）。
- **外壳 v5 修订**：底壳四个螺丝柱让位孔贯通底面（消除封闭内腔）：STL 审计 base 连通 28190/28190、lid 17036/17036、非流形 0。加长帽 **v5.1**（sw1/sw2 各自长度，舌尖 40.1 mm，最坏 39.55 ≥ 39.5，含卡口/止挡）——`check_v5.py` 全 PASS，且旧 v5 帽反证 FAIL（37.74）。
- **文档/SSOT**：`docs/netlist_v4.csv` 成为网表存档（`check_pinmap.py` 指向它 29/29）；`project.json` 更新（stage 3 / rev2 / design+release 指针 / accepted_risks / 需求状态）；ICD 机械段与去耦描述按实修正（R2-03）。
- **发布清单**：`audit/manifests/release-manifest.json` rev **20261216-rev3**，`release_gate.py` 18/18 PASS。
- **BOM_v5** 非贴片 5 行恢复 Comment=项目名（R2-07）。
- 仍未闭环：KiCad 独立 DRC（已明示 SKIP，建议人工复核）、M-04 结构 ID（待模组实测+用户确认）、首件 DVT。


## 9. REV3 复审整改（rev4，2026-12-16）

- **R3-01（固件看门狗）**：`lightSleepUntilOn()` 与 `fatalRetry()` 的浅睡循环内加 `esp_task_wdt_reset()`（第 130/138 行；主循环 182/191 行保留）。重新编译：1,090,438 B（34%）/ 94,288（28%），bin 同步到 `firmware/build/`。
- DVT 清单新增 **A5 待机 60 分钟不复位**（R3-01 验收）。
- 清单升 **rev 20261216-rev4**（固件 bin 哈希更新）；制造包 zip 哈希未变（f589b52e），上轮结论继续有效。
- 回应文档：`docs/review/RESPONSE-REDTEAM-REV3-2026-12-16.md`。
- 仍未闭环（未变）：无独立 KiCad DRC（如实 SKIP，待人工/用户接受）、M-04 结构 ID（待模组+用户确认 → v6）、首件 DVT。


## 10. 第五轮独立评审整改（rev5，2026-12-17）

- **S0-1 J4 转向**：J4 rot 90→270；USB 5 网重布（自动布线 + 网格 A* 双层寻路 work/pcb_astar2*.js）；编辑器 DRC **0 错/0 未连/0 间距**。`scripts/check_connectors.py`：新 Gerber 信号焊盘 x=5.864..5.865mm PASS，旧 rev2 Gerber 反证 FAIL（1.247）。
- **S1-2 板框槽孔**：`scripts/fix_outline_cutouts.py` 在 make_release 时剥离 GKO 的 D11 圆块并注入 NPTH；`check_fab.py`：146 唯一孔 0 重复（0.3:130, 0.6:4[两腰形槽], 0.9:4, 1.0:2, 1.5:2, 2.2:4），板框 100.00×27.99，全部在板内。
- **#6 MIC1**：MK1 从 (330,440) 迁至 (3450,710)，MIC1_OUT 走线 5.6mm（原 74.17mm）；外壳 v5.3 进音孔同步。
- **外壳 v5.3**：SD 窗口下沿余量 0.4mm、上盖沉头孔 Ø3.8×1.4；`check_v5.py` 全 PASS（含旧帽反证）。
- **固件**：去抖仅变化采样、音频循环排空、看门狗/欠压休息保留；重编译 1,090,832 B sha 9c18aa0a0daf。
- **装配/电源/门禁**：check_assembly 57 位号 PASS；assert_power 12 规则+分压 PASS；`hw.py gates .` 11/11 非失败 0 FAIL；发布清单 rev 20261217-rev5。
- **流程**：git 首次提交 7674a98，tag v0.5-rev5，固件 bin 入库。
- 未做/待定：#3(R6 灯语)、#4(J1 10/11)、#5(U4 去耦)、#7(测试点)、#10(WiFi 策略)、#13-15/18(外壳 v6 项，需模组实测+用户拍板)、#20 人工签字。


## 11. 第二轮独立评审整改（rev6，2026-12-17）

- **N1（J4 定位孔）**：`scripts/fix_outline_cutouts.py` 重写（圆弧圆心 = 当前点 + (I,J)）；C5187472 机械图 2×Ø0.50 定位柱 5.78 mm → NPTH **2 个 Ø0.6 圆孔** @ (4.777,11.1055)/(4.777,16.8855) mm。`make_release` 输出 `cutouts moved to NPTH: [(4.777, 11.1055), (4.777, 16.8855)]`；`check_fab.py`：0.6:2、170 唯一孔 0 重复、孔距 min 1.283 mm（≥0.45）/ 过孔 0.468 mm（≥0.254）；rev5 raw 反证 FAIL（0.6:4、相切 0.000 mm）。
- **N2（J1 转向）**：J1 rot 270→90（中心 (3788,551)），16 路 CAM + SCL-B 走线重布（PathFinder `route_r7e.py`+`route_r7g.py` → `route_plan_r7.json`，落盘 `work/r7_apply.js`）。编辑器 DRC **0 错 / 0 未连 / 0 间距、ratlines 0**（`work/review-r6/drc_r8_final.json`；最终板 1397 tracks / 156 vias / 271 pads）。`check_connectors.py`：J1 body 95.408..99.982，pads cx 95.262 在内侧，nails cx 97.165 在边侧；`--selftest` 两反证均 FAIL。ICD 更新（`docs/ICD.md:23`）。
- **N3（MK1 移位）**：MK1→(1620,90)，MK2 (3567,177)，间距 **49.50 mm**（40–50）。MIC1_OUT 以 L2 为主 + 两侧 L2 GND 护线 G6/G10 接地（短桩入覆铜/过孔 (2123,647)+(2058,678)）。⚠️ 净空区：底层线在 x 52.5–53.7 mm、y 24.3–24.6 mm 小段入净空区（最深 0.34 mm；L2 被 +3V3 过孔与 CAM_SCL 夹死无替代，见 `work/review-r6/mic1out_keepout_path.json`），如实未完全满足；rev5 既有走线也穿过该区。
- **N4（沉头孔）**：外壳 **v5.4**（`work/enclosure/build_v54.py`）：沉头孔 Ø4.2×1.4、进音孔随 MK1 迁至 (1620,90)；`enclosure/check-v54.json` 全 PASS（含旧 (3450,710) 处反证）。
- **护栏 G1–G3**：`check_fab.py` 孔距断言（rev5 FAIL / rev6 PASS）；`check_connectors.py` 真方向判据 + 反证自测；`assert_power.py --selftest`（12 规则+12 变异体+旧网表 FAIL 2 条）。
- **导出与门禁**：`output/fab/mark4-final.zip`（10 文件白名单，sha 见清单）、`mark4-pos-mm.csv`、`mark4-bom.csv`、`mark4-net.net`（与 rev5 网表一致）；`output/3d/mark4-pcb-3d-v7-parts.step`（Parts 模式重导）。`check_fab` ✓ `check_assembly` 57 位号 ✓ `check_connectors` ✓ `assert_power` ✓ `check_pinmap` 29/29 ✓ `check_v5.py`（v54 + v7 模型）✓。发布清单 rev **20261217-rev6**；`hw.py gates .` 11/11 非失败 0 FAIL（内含发布门禁 20/20 PASS）。
- **未做/待定**：#3 R6 灯语、#5 U4 去耦、#7 测试点/0Ω、#10 WiFi 策略（用户）、#13–15/#18 外壳 v6（模组实测+用户）、#4 J1 10/11 脚、#20 人工签字。

## 12. 外壳 v6：22 mm 薄机身（2026-12-17，用户拍板「按薄的」）

- **决策闭环**：`docs/decisions.md` 12-17 节（机身 22 mm、WiFi 仅录像时开、充电灯接受现状、模组淘宝尺寸图）。
- **摄像头模组实测替代数据**（淘宝优信电子 OV2640 尺寸图，`work/review-tmp/yx/d8.png`）：镜头头部 9.0×9.0 mm、含镜头总厚 4.82 mm、全长 21.5 mm、排线宽 6.5/厚 0.3、尾端 12.5×5.0、24P 0.5 间距、镜头 4.3 mm EFL / FOV 62°。信泰微电子同款「OV2640（带座子）」¥4.7 起。**到货仍需卡尺实测 + 线序核对（K1/K9、DVT A2）**。
- **v6 参数**（`work/enclosure/build_v6.py`、`enclosure/report-v6.json`）：外形 116×38×**22**，右上 45° 斜切面（直角边 14，外斜面 x+z=124）；电池仓净高 **9.4**（PZ 10.0→11.0）；PCB 面 12.6，上盖内面 19.0（Z_SPLIT 20.2 + 台阶 1.2）；摄像头平放在右端支撑台（中心 (107.6,19.0)，头顶 9.62），斜切面镜头窗 **Ø12**（法向 (1,0,1)/√2，中心 (107.6,19.0,16.4)）；拨杆帽高 7.0→**6.0**（`work/enclosure/build_caps_v6.py`）；板上螺丝柱下段 Ø3.6 避开 J1 固定脚，上段 Ø5。
- **`work/enclosure/check_v6.py` → `enclosure/check-v6.json`：15/15 PASS**：壳/盖各 1 有效实体且 0 重叠；真实板三维模型（v7-parts）按 (2.56,5,11) 放置后与壳/盖 **0 mm³**、板顶 18.21 < 内面 19.0；电池包络 (40×30×8.5) 0 重叠；摄像头头包络 0 重叠且内斜面余量 0.02 mm（x=112.10：9.64 vs 头顶 9.62）；**Ø12 斜切面窗 8 条视场边缘射线（垂直半角 20°、水平 26°、4 角）0 遮挡**；M2×6 咬合 4.2 mm、沉头 Ø4.2；拨杆帽伸出 1.55 mm（含窜动余量）与壳/盖 0 重叠；**旧 v5.1 帽反证 FAIL**（顶 19.60 顶到上盖，重叠 20.64 mm³）；USB/SD/麦克风/指示灯开口全通、SD 下沿余量 0.4 mm。
- **STL 水密**：`work/enclosure/check_stl_v6.py` — 4 个 STL 均 solid=True、单连通、无非流形边。
- **仍未闭环**：模组实物到货实测（尺寸/镜头中心/线序）、SW1 定位柱伸出量、FDM 试装（DVT A4）、首件 DVT；**固件 WiFi 策略已按用户拍板实现**：`Mark4.ino` 中 `net_start()` 移入 `startRecording()`、`net_stop()` 并入 `stopPeripherals()`，开机/待机不再开热点；重编译 1,090,880 B sha `0ba40012bf5e`，`firmware/build/` 与发布清单 rev 20261217-v6-enclosure 同步，`hw.py gates .` 11/11 非失败 0 FAIL（发布门禁 28/28）。

## 13. 不等实物的资料求证与整改（2026-12-18）

用户要求「等实物的不要等，去各方面求证」，改以公开规格书 / 官方工艺文档交叉核对：

| 待实物项 | 求证来源 | 结论与动作 |
|---|---|---|
| SW1 定位柱是否顶电池（评审 #14） | `datasheets/C49023767.pdf`（MST-12D18G4 规格书，3× 放大核对） | 2×Ø0.7 定位柱，总高 4.0、壳高 3.5 → **伸出 0.5 mm**；板上 Ø0.9 NPTH、板厚 1.6 → 柱完全埋在板内，**不顶电池、无穿刺风险**。推柄 1.5×1.5、总高 4.0 → v6 帽内腔深 4.3 可容纳。`check-v6.json` `switch_peg_does_not_pierce` PASS |
| 803040 电池带保护板厚度 | 1688 三家规格（8×30×40「+保护板+线」40MM*30MM*8MM）、淘宝百科 803040 命名规则（前两位 0.1mm 单位） | 带板成品 **8.0 mm**（不是假设的 8.5）；v6 电池仓 9.4 → 余量 1.4 mm，比原设计更宽松 |
| 摄像头排线与 J1 是否匹配 | `datasheets/C262567.pdf`（AFC07 系列 24P 0.5mm，Lower SMT CONN，推荐 FPC 尺寸 `(N+1)*0.50±0.05`、厚 `0.30±0.03`） | N=24 → 推荐 FPC **12.5±0.05 宽、0.30±0.03 厚**；淘宝尺寸图模组尾端 12.5×5.0、排线 0.30 厚 → **机械匹配**；J1 开口朝右端也符合 datasheet Circuit 1 方向 |
| 24P 线序（R14 / K9 / 评审 #4） | CSDN《嵌入式摄像头模组选型手册》明确「不同模组厂商引脚顺序可能略有差异」；嘉立创/立创·衡山派官方 24Pin DVP 摄像头接口表（10=DVDD、11=DOVDD、12=D7、13=XCLK…） | 与本项目 `docs/netlist_v4.csv` 的 J1 表（10/11 空、12=D7、13=D6、14=D5…）**不一致** → 证实「ESP32-CAM 兼容 24P」不是唯一标准。评审 #4「J1 的 10、11 脚接 GND」**不能照做**（立创官方表把这两脚定义为电源）。结论：下单前必须向卖家索取该模组的**线序图**再逐脚对照；这是唯一还真正需要外部资料的一项，其余均已闭环 |
| 嘉立创 3D 打印工艺（正式打印单） | `jlc-3dp.cn/processParam.html?type=1` 工艺参数页 + PLA 高性能工程塑料专栏 | 推荐模型壁厚 ≥2 mm、特殊定位/卡扣 ≥1.5 mm；PLA/FDM 公差 ±0.3 mm 或 0.4%，推荐最小壁厚 ≥1.6 mm、<1.2 易缺料变形；树脂 1–3 天 0.15 mm/0.15%；逸料孔 ≥2.5 mm。**v6 原 0.5 mm 限位筋与 0.6 mm 帽壁不合格** |
| 外壳渲染图 | `work/enclosure/export_tris_v6.py` + `render_v6.py`（Z-buffer 逐像素渲染真实 STEP 网格） | `output/verify/v6-hero.png` / `v6-front.png` / `v6-side.png` / `v6-open.png` 四视角；已在会话内呈现图集 |

**按资料整改**：限位筋 0.5→**1.5 宽×1.6 高**（支撑台同步加宽到 10×12），拨杆帽外框 6.4→**7.6 宽**（X 侧壁 0.6→1.2、Y 侧壁 1.1→1.4）；壳/盖 STEP/STL 与两枚帽重新导出。`work/enclosure/check_v6.py` 新增 `jlc_fdm_min_wall`、`switch_peg_does_not_pierce` 两条断言 → **`enclosure/check-v6.json` 17/17 PASS**；4 STL 仍 solid/单连通/无非流形；`hw.py gates .` 11/11 非失败 0 FAIL（发布门禁 28/28）。

**仍待外部资料**：所购模组的 24P 线序图（向卖家索取）与镜头中心偏差实测；FDM 试装与首件 DVT 属实物验证，不以资料替代。


## 14. 镜头改水平（2026-12-18，用户要求平放即水平拍摄）

- 原 v6 模组「平放、镜头朝 +Z（正上）」→ 平放桌面拍天花板，不符合用户要求。
- **改法**（`work/enclosure/build_v6.py`）：模组**立放**，镜头轴**水平 +X**：头部 9(Y)×9(Z)×4.82(X)，x 102.70..107.52、z 5.00..14.00、镜头中心 (y=19.0, z=9.5)；镜头窗改为沿 +X 的 **Ø10 水平圆孔**（x 106.5→116.5，穿过 45° 斜切面）；支撑台 z 1.6..5.0（x 102.6..107.62, y 13..25）+ 两侧限位筋 1.5×1.6；右上 45° 斜切面保留为造型。
- `work/enclosure/check_v6.py`：`env_camera_head` 改为立放包络（与壳/盖/板 0 重叠；头顶 z=14.0 处内斜面 x=107.74 > 头前 107.52）；`lens_fov_clear` 改为水平轴射线（垂直 ±20°、水平 ±26°、4 角共 8 条）→ **0 遮挡**。**17/17 PASS**；4 STL 水密单连通；`hw.py gates .` 11/11 非失败 0 FAIL。
- 渲染重出：`output/verify/v6-hero.png` / `v6-front.png` / `v6-side.png` / `v6-open.png`（`render_v6.py` 镜头玻璃/环改到水平孔内）。
- 备注：模组排线（总长 21.5、头 4.82 深）需从头部折回 J1（板面右端 x≈98.8、z=12.6），弯折路径未建模 → 试装确认（K1）。


## 15. 端面改垂直 + 镜头贴近端面（2026-12-18，用户提问「外壳会不会挡视野 / 为啥不垂直」）

- **视野复核**：斜切面版镜头前表面 x=107.52 距外表面 x=114.5 → 凹深 **6.98 mm**。`lens_fov_clear` 8 条视场边缘射线（垂直 ±20°、水平 ±26°、4 角）0 遮挡，角部余量 0.79 mm（Ø10 管 r=5 vs 角射线在端面半径 4.21）→ 62° 镜头几何上不挡；但凹深大、杂光/落灰风险、换 120° 广角会暗角。
- **改法**（`work/enclosure/build_v6.py` 重写）：去掉 45° 斜切面（`prism/CHAM/INNER_CHAM` 全删），外轮廓恢复 116×38×22 圆角盒、**右端面垂直**；摄像头立放前移：头 x 108.58..113.40（镜头前表面距外端面 **2.6 mm** = 壁厚 1.6 + 间隙 1.0）；镜头窗 = 沿 +X 的 **Ø10** 通孔 + 外口 **Ø12×1.0 倒角**（x 115.0..117）；支撑台 x 108.48..113.5、z 1.6..5.0，限位筋 1.5×1.6 不变。
- **`work/enclosure/check_v6.py` → `enclosure/check-v6.json`：18/18 PASS**（新增 `lens_recess_ok`：凹深 2.60 ≤ 3.5 mm）；`env_camera_head` 0 重叠；`lens_fov_clear` 8 条射线 0 遮挡——视场锥在端面半径 1.56 mm（tan31°×2.6）< 窗半径 5 mm，**3.2 倍余量**，换 120° 广角（半角 60°→4.5 mm）也不挡；4 STL 水密单连通；`hw.py gates .` 11/11 非失败 0 FAIL。
- 渲染重出：`output/verify/v6-hero.png` / `v6-front.png` / `v6-side.png` / `v6-open.png` 并再次呈现图集。


## 16. 全量终审（蓝军，2026-12-18）与文档漂移修正

报告 `docs/review/REVIEW-REDTEAM-FINAL-2026-12-18.md`：**PCB 制造包可下单、SMT 可下单、外壳 v6 文件可打印（试装件）、固件一致、门禁 11/11 0 FAIL**；独立复算 18 项与 `check_v6.py` 一致；仅剩外部条件 K1（模组实测）/K9（模组线序）。§4 文档漂移 D1–D5 已修：

- **D1/D2（ICD）**：`docs/ICD.md` §6 外壳改 116×38×22 v6、右端面垂直；§1 依据改「外壳 v6 模型」；拨杆行更新为 v6 侧窗 z 12.4–18.8 + v6 帽高 6.0。
- **D3**：`enclosure/README.md` 增 v6 一节（4 个文件、18/18、两帽不可互换、试装件定位）。
- **D4**：git 提交 `2227000` + tag `v0.7-v6`（v6 外壳/固件 WiFi/清单/文档）；本节的修正随后另提交并打 tag `v0.7-v6.1`。
- **D5**：旧版 v5/v5.1/v5.3/v5.4 的 STL/STEP/JSON 已 `git mv` 到 `work/superseded/enclosure-v5/`；`scripts/make_manifest.py` 去掉 v54/v51 条目；发布清单升 rev **20261218-v6-final**（20 文件 0 缺失）；`hw.py gates .` 11/11 非失败 0 FAIL（发布门禁 22/22）。
- **摄像头线序采购规格（用户拍板：下单时直接向卖家要求线序）**：`docs/ICD.md` 新增 §3A（J1 24 脚线序表：1/24=+3V3、2/3/22/23=GND、4=SCL、5=SDA、6=VSYNC、7=HREF、8=PCLK、9=XCLK、10/11=NC、12–19=D7–D0、20=PWDN、21=RESET；另 25/26 固定脚 GND）；要求 FPC 12.5±0.05×0.30±0.03、**3.3 V 单电源带外围模组**（不买需主机供 DVDD/AVDD 的裸模组）；`docs/supply-snapshot.md`、`docs/BOM_v5.csv`、`risks.md` K9、`requirements.md` R14 同步。


## 17. 第七轮签字评审（REVIEW-INDEPENDENT-2026-12-18-FINAL）优化响应

评审签字：PCB/SMT 可下单、3D 结构件 v6 可下单（仅试装件）、固件可随板烧录。本轮 S2-A～S2-E 与 DVT 建议逐项落地：

| 项 | 评审发现 | 优化与证据 |
|---|---|---|
| S2-A 灯孔可视性 | LED 孔 Ø1.6、埋深 8.6 → 可视半角 ±5.3° | 上盖灯孔 Ø1.6 → **Ø3.0**（`build_v6.py` `LED_HOLE=3.0`）；`check-v6.json` `led_visibility_angle` ±**9.9°**、`lid_holes` open/wall 通过；渲染重出 |
| S2-B 麦克风孔/密封 | Ø1.0 孔 + 5.4 mm 空气腔、无密封 | 进音孔 Ø1.0 → **Ø2.0**；上盖内侧加**密封环** OD6.0 / ID2.0，z 13.9–19.0（麦克风顶 13.6，留 0.3 间隙）；`lid_holes` 断言孔通、环壁实、环外空、环底 13.6 无料；`pcb_model_no_overlap` 0.0 确认不碰其他器件 |
| S2-C FPC 折叠路径 | 未建模、未验通道 | `check_v6.py` 新增 `fpc_corridor_clear`：x 102.65–108.45 × y 15.75–22.25 × z 1.8–18.8 共 3432 采样点，壳/盖占用 **0**（通道 5.8×6.5×17.0 mm；头后 108.58 − J1 口 102.54 = 6.04 mm）；DVT F3 实物弯折确认 |
| S2-D 开机不录续航 | 开而不录约 30–50 mA，与关机无法区分 | 固件新增 `standbyUntilRecOrOff()`：电源开 + 录像杆关 → 浅睡眠（灯常亮），GPIO 唤醒源 = 录像杆(IO44 低) 或 电源杆(IO21 低)；`lightSleepUntilOn()` 进入前 `gpio_wakeup_disable(SW_REC_PIN)` 防互相唤醒；`loop()` 的 `delay(50)` 空闲循环替换为浅睡。重编译 1,091,408 B sha `7ab9f0dd5054`（`firmware/build` 已同步） |
| S2-E MIC1 模拟线 42.4 mm | 取舍，WiFi 开启底噪待实测 | 保留取舍（K N-02）；DVT 新增 **F6** 专项听测 |
| §1.10 丝印越界 | 48 个图元越出上板边（最大 3.875 mm） | **未改**（S3，嘉立创自动裁切，不阻断）；若后续改板一并挪位号 |
| §5.2 BOM | BOM_v5 末尾 5 行非贴片（无位号/料号） | 新增 SMT 专用 **`output/fab/mark4-smt-bom.csv`**（30 行，只含有位号+LCSC 的贴片料）→ 上传嘉立创 SMT 用此文件；BOM_v5 仍作采购总表 |
| §6 DVT 增补 | F1–F7 | 已写入 `docs/DVT-CHECKLIST.md` 第 F 节 |

**复验**：`check_v6.py` **20/20 PASS**（新增 `led_visibility_angle`、`fpc_corridor_clear`，`lid_holes` 扩展密封环断言）；4 个 STL 水密单连通（lid 39600 面，连通 19786/19786）；发布清单 rev **`20261218-v6.2`**（21 文件，0 缺失）；`hw.py gates .` **11/11 非失败 0 FAIL**（发布门禁 23/23）。git 提交 + tag `v0.7-v6.2`。


## 18. 第八轮签字评审 R2（REVIEW-INDEPENDENT-2026-12-18-R2）整改

评审复验：PCB 制造包未变（7d22199b…）上轮签字有效；S2-A/B/C 改动实证关闭；新发现 N1（S1）唤醒电平配反、N2/N3（S3）。逐项处理：

- **N1（S1，必须改）**：`firmware/Mark4/Mark4.ino` `standbyUntilRecOrOff()`：`gpio_wakeup_enable(SW_PWR_PIN, GPIO_INTR_LOW_LEVEL)` → **`GPIO_INTR_HIGH_LEVEL`**（电源杆 OFF = 上拉高电平；armed 时 IO21=低，不再一入睡就立即返回）；注释同步。重编译 1,091,408 B，sha **`8c2fefcbaec2a57d`**（`firmware/build` 与 `dist` 同步；发布清单 rev **`20261218-v6.3`**）。
- **N2（S3）**：`output/fab/mark4-smt-bom.csv` 位号改**逗号分隔**（CSV 引号，如 `"Q1,Q3"`、`"C2,C4,C6,C26,C27"`）；复读 30 数据行、位号总数 57、0 缺 LCSC。
- **N3（S3）**：`docs/DVT-CHECKLIST.md` F1 判据改为「正对孔能看清灯语（必须）+ 侧面 45° 能看到孔内微光（记录，不设合格线）」。
- 评审 §6 回复表已填（N1–N3 已完成；1–3 不做（本轮）；4 如实 SKIP（接受风险）；5/6 待人工；7/8 采购规格已定、待下单/到货）。
- 复验：`hw.py gates .` 11/11 非失败 0 FAIL（固件 1,091,408 B `8c2fefcbaec2`；发布门禁 PASS）；git 提交 + tag `v0.7-v6.3`。


## 19. 原理图版式清理（2026-12-19，用户要求：出界/压字）

用户反馈导出的原理图"不美观：有重叠、有超出图纸"→ 仅动**位置**、不动任何电气连接；改后重新导出网表做逐网逐脚比对。

- **出界（A4 图框 0..2338 × 0..1652 单位，内框 ~10）**：
  - 顶边外 4 个器件（J4、C20、C21、C22 + 17 根引线 + 标签）→ 移到页面右侧空白区（J4 1810,1170；C20 1780,990；C21 1800,680；C22 1780,850），整组相对位置不变；
  - 左边外溢的 18 根 J1 引线/标签（x 最小 -74）→ 全页内容统一右移 **+170**（同时右边界 2130 < 2328、顶 1580 < 1642 ✓）。
- **压字**：删掉 2 个无父级的孤儿网络标签属性（`CHG_PROG`@595,960 压 `CHG_LED_A`；`AUD_REFQ12`@1034,1430 压 C17 区；同时清掉了 format validate 的 2 个 REF_DANGLING error → 现 **0 error**）；SD_CMD 引线 1456→1492 与标签同步移开 AUD_REFQ12；GND 竖标签 1005→1030；SW1 位号 760→778。
- **做法**：`lceda-pro open --headless` 会话导出/核对；源文件按行 JSON 平移（COMPONENT x/y、LINE start/end、ATTR x/y，仅页文档段 ≥ line 2756），`lceda-pro format validate` 校验通过。
- **证据（现场重跑）**：从清理后的工程重新导出 Protel 网表 → 与签字版 `output/fab/mark4-net.net` 语义比对：**60 网 / 233 脚 / 0 差异**；页面元件坐标核对（J1 230,980；J4 1810,1170；U4 1250,200）；引线包围盒 x 96..2130、y 80..1580（全在图框内）。
- **交付图**：`output/verify/mark4-schematic.png`（4000 宽，重导）+ 5 张局部：`sch-crop-mcu-j1.png`、`sch-crop-power.png`、`sch-crop-audio.png`、`sch-crop-passives.png`、`sch-crop-usbc-moved.png`（原 4 张已按新坐标重切）。


## 20. 拨杆朝向修正（2026-12-19，用户从 PCB 渲染发现：SW1/SW2 推柄朝板内）

**问题**：MST-12D18G4 封装原点在焊盘行（中间焊盘），推柄丝印/实体在 y 负方向；元件 0° 摆放时推柄朝板内（-Y）。v6 侧窗/拨杆帽按"推柄在元件原点朝 +Y"假设布置 → 装壳后推柄缩在壳内、窗口落空、帽腔套不到推柄（v5/v6 的 lever_reach 断言只验了帽↔壳，没验帽↔真实推柄）。用户要求：不重新布线，**原地转 180° + 换同系列加长柄 G5（C49023768）+ 剪 SW1 定位柱说明**。

**LCEDA 工程改动（唯一事实源）**：
- PCB：`pcb_PrimitiveComponent.modify(SW1/SW2, {rotation: 180, supplierId: 'C49023768', manufacturerId: 'MST-12D18G5'})`；`pcb_PrimitiveAttribute.modify` 把两位号丝印挪到 (900,850)/(2530,850) mil、0°。
- 原理图：SW1/SW2 符号水平镜像（`mirror: true`，pin1↔pin3 位置互换，GND 线改接 pin1）+ Supplier Part → C49023768 / Manufacturer Part → MST-12D18G5；`pcb_Document.importChanges(..., true)` 同步 → PAD_NET：SW1.1/SW2.1 = GND，pin3 空脚（SW_PWR/SW_REC 仍 pin2）。
- 定位孔：SW 封装内 2×Ø0.9 孔 FILL（layer 12）删除（转 180° 后 SW1 两孔跨板边 y=27.79、SW2 两孔在板外 y=28.60）→ NPTH 少 4×Ø0.9；原孔位空置不保留。
- J4 两个 Ø0.6 定位柱孔：客户端升到 v4.1.128 后，原 FILL 圆弧孔被导到 GKO 切割层（控制实验：未改动的备份工程用同版本导出同样如此，NPTH 无 0.6、GKO 多两圈）。改为 NPTH 焊盘（PAD layer 12，hole Ø0.6，plated=false，defaultPad 0×0）→ 0.6 孔回到 NPTH 钻孔；代价是顶/底铜各多 2 个 Ø0.001 mm 极小 flash、阻焊各多 2 个 Ø0.1026 开窗（在钻孔内，无电气影响）。
- `lceda-pro format validate`：PCB 4 error/6 warning 与改前完全相同（CLI schema 对编辑器保存文件的既有告警，未新增）；原理图 0 error。

**证据（现场重跑）**：
- **编辑器 DRC**（`pcb_Drc.check(true,false,true)`）：`[]` 0 错误（含 netlist 校验）。
- **网表**：原理图 ↔ 板 60 网；与旧网表比对，唯一连通性差异 `GND: SW1.3 SW2.3 → SW1.1 SW2.1`；`docs/netlist_v4.csv` 同步；`assert_power.py` PASS（12 规则）、`check_pinmap.py` 29/29。
- **Gerber 几何对比**（控制法：备份工程+同版本导出 vs 修复后导出，按光圈规范化的几何操作多重集）：顶铜、底铜、顶/底阻焊、钢网、底丝印 **0 差异**（除上述 2 个 Ø0.001/0.1026 极小项）；顶丝印 76 对线段差异（SW1/SW2 轮廓旋转 + 位号丝印）；GKO 轮廓不变、无切割圈。
- **钻孔**（`check_fab.py`）：166 唯一孔 0 重复（0.3:88、0.31:68、0.6:2[J4 定位柱]、1.0:2、1.5:2、2.2:4；**0.9 已取消**），孔距 min 1.283/0.468 mm，全部在板内；板框 100.00×27.99。**下单 DFM 仍须确认 2×Ø0.6 被识别为圆孔 NPTH**。
- **CPL/BOM**：`mark4-pos.csv` / `mark4-pos-mm.csv` SW1/SW2 Rotation=**180**；`check_assembly.py` 57 位号 PASS；`mark4-bom.csv`、`mark4-smt-bom.csv`、`docs/BOM_v5.csv` SW 行 → **MST-12D18G5 / C49023768**（$0.1017，库存 891）；`mark4-net.net` 重导。
- **3D 模型重导** `output/3d/mark4-pcb-3d-v7-parts.step`：SW1 solid 板 y 23.84–33.54、SW2 24.65–34.35（推柄朝 +Y 朝外）；knob tip z 3.39–4.89（板坐标）。
- **`check_v6.py` → `check-v6.json` 21/21 PASS**：`lever_reach` — 真实 PCB STEP 开关实体：G4 模型 tip_y 38.54/39.35（伸出 0.54/1.35），+1.0 mm（G5）→ **1.54 / 2.35 mm**；朝外、窗 x/z 内、∩base=∩lid=0；`switch_peg_handling` — SW1 定位柱板坐标 y=27.79（板内→**须剪除**），SW2 y=28.60（板边外→无需处理）；旧拨杆帽断言删除。
- **器件干涉**（新 STEP，107 solids 两两求交）：所有重叠（10 处）均为同封装模型内部（D2/D3 LED、J1 内部等）；跨器件碰撞 0；R1↔SW1 最近 0.29 mm；开关↔底壳/上盖 0 mm³。
- **归档**：旧拨杆帽 4 个文件+报告+`build_caps_v6.py` → `work/superseded/enclosure-v6-lever-caps/`。
- **装配说明**：SW1 两个 Ø0.7×0.5 定位柱（y 27.79）用斜口钳剪平（不剪会垫高开关 0.5 mm 使引脚悬空）；SW2 定位柱在板边外无需处理；推柄直接从侧窗伸出，不再装帽。
  - **2026-12-26 更新**：嘉立创在炉前把 **SW1、SW2 两颗的定位柱都削掉**了（PCB 未开定位孔，定位柱会把开关垫高 0.5 mm 使引脚悬空，见该订单问客记录），**不需再手工剪**；削柱后没有定位基准，到货要确认引脚贴实、推柄位置与伸出量（1.54 / 2.35 mm）。
- **写实渲染**（用户要求：不炫酷、要真实性，检查元件干涉）：`output/verify/pcb-real-hero.png` / `pcb-real-top.png` / `pcb-real-back.png` / `pcb-real-sw1.png` / `pcb-real-sw2.png`（真实 STEP 几何、浅灰棚拍背景、中性白光；脚本 `work/enclosure/export_real_tris.py` + `render_pcb_real.py`）。SW1/SW2 推柄清晰朝板外越过上长边；全板 57 器件、107 个实体两两求交 0 跨器件干涉（10 处重叠均为同封装模型内部：D2/D3 LED 与 J1 连接器自身的分件）。
- **G5 规格书已入库（12-19 晚，Mark4 审核未闭环项 #3 关闭）**：`datasheets/C49023768.pdf`（首韩 MST-12D18G5 承认书 + 图纸）——侧视图推柄长度标注 **5**（G4 同图为 4）→ **+1.0 mm 由规格书确认**，不再是推算；推柄 1.5×1.5、2-Ø0.7 定位柱、总高 4.0/壳高 3.5、动作力 200gf±30gf 与 G4 相同。到货仍复量一次即可。
- **未闭环**：DVT A4 试装（推柄手感/50 次拨动/工厂炉前削柱后的焊接状态与推柄位置）、JLC DFM 对 0.6 孔的识别。


## 21. Mark4 全量审核（REVIEW-REDTEAM-MARK4-FINAL-2026-12-19）D1–D8 修正

审核结论：PCB 制造包可下单（zip `748c2de579…`，166 唯一孔 0 重复）、SMT 可下单（`mark4-smt-bom.csv` 30 行 57 位号）、外壳 v6 可打印（试装件，`check-v6` 21/21）、固件代码/编译一致；门禁 9/9。§4 小漂移 D1–D8（全部 S3）逐条修：

| # | 修正 | 证据 |
|---|---|---|
| D1 | `scripts/check_assembly.py` 位号切分 `des.split()` → `re.split(r'[,\s]+', des)` | `check_assembly.py docs/BOM_v5.csv output/fab/mark4-pos-mm.csv` → ok 57；`check_assembly.py output/fab/mark4-smt-bom.csv output/fab/mark4-pos-mm.csv` → **ok 57**（原先 EXTRA/EXIT 1 已消除） |
| D2 | `docs/risks.md` K9 粘连行拆为单行，等级定 **高** | K9 一行、5 列完整 |
| D3 | `docs/requirements.md` R11 孔底余 0.9 → **2.3 mm**（两处）；R12 `20/20` → **21/21** | grep 无残留 |
| D4 | `enclosure/README.md`：4 个 STL → **2 个 STL（base/lid）**；删「帽壁 1.2 mm」句，改「装配前剪平 SW1 的 2 个定位柱」 | v6 节 |
| D5 | 固件启动日志 `[spy-cam2] boot` → **`[mark4] boot`**；网页 `<title>`/文本 `spy-cam2` → `Mark4`；重编译 1,091,408 B | bin sha **`0b66741f11abbe82`**，`firmware/build` 与 `dist` 同步；`check_pinmap` 29/29 |
| D6 | git：本提交打 tag **`v0.8.1-mark4`**（此前 `v0.8-mark4` 在 c14096a；46aae00 与本次修正合并为一个带 tag 的版本） | `git tag` |
| D7 | `output/README.md` 增 DFM 预期说明：GTL/GBL 各 1 个 Ø0.001 flash、GTS/GBS 各 2 个 0.1026 开窗 = 2×Ø0.6 NPTH 定位孔工艺残留，无电气意义；DFM 发问照此答复 | output/README §下单注意 4 |
| D8 | `output/fab/verify/`（解包 Gerber，白名单外）移到 `work/fab-check/output-fab-verify/` | `output/fab/` 只剩 6 个交付件（zip/net/pos/pos-mm/bom/smt-bom） |
| G5 规格书 | 从立创商城下载 `C49023768` 规格书入库 `datasheets/C49023768.pdf`，确认推柄 5.0 vs G4 4.0 → +1.0 mm 实证 | §20 已更新 |

复验：`hw.py gates .` 结果见 `audit/reports/gates-latest.md`（9/9 非失败 0 FAIL）；发布清单 rev **`20261219-mark4.3`**；`check_v6.py` 仍 21/21。
