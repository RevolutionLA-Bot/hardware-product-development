# 蓝军复审（REV2）整改响应（2026-12-16，rev3）

对应 `docs/review/REVIEW-REDTEAM-REV2-2026-12-16.md`。

| ID | 整改动作 | 证据（现场复跑） | 状态 |
|---|---|---|---|
| R2-01 V-01 | 占位板 `import-test-placeholder.kicad_pcb` 已移出项目（`HardWare/_archive/`）；`hw.py` 加护栏（非 .kicad_pcb 或 0 footprint 或位于 superseded/_archive 一律不判定）；`project.json` 全面更新（stage=3/rev=rev2/design/release/accepted_risks/需求状态） | `hw.py gates .` → **11/11 非失败、0 FAIL**；DRC 行如实 `SKIP 未找到 .kicad_pcb`（不再有假 PASS）；`audit/reports/gates-20261216-162225.md` | 已改并验证；独立 KiCad DRC 仍缺 → 列入 accepted_risks，待人工或用户接受 |
| R2-02 M-03 残 | 重做加长帽 v5.1（`enclosure/spy-cam2-lever-cap-v51-sw1/sw2.*`）：按两处开关 y 分别算舌长，两处舌尖世界坐标均到 **40.1 mm**（外壁 38.0，最坏窜动 −0.55 后 39.55 ≥ 39.5）；内槽改 2.0 mm + 底部 1.6 mm 卡口 + 4.3 mm 顶止挡 | `work/enclosure/check_v5.py`：`lever_reach` PASS（tip=40.10 worst=39.55≥39.5、window、无碰壳）；`old_cap_counterexample_fails` PASS（旧帽 worst 37.74 < 39.5 必须 FAIL） | 已改并验证；仍需 FDM 试装拨 50 次 |
| R2-03 N-01 | 不改板；按实修改文字：`docs/ICD.md` 去耦段写明“仅 C27 距 U4 10.4 mm；C24/C25 在 3V3 主区 57–61 mm、C26 在板左端 65 mm”；`project.json` accepted_risks 登记；BOM_v5 备注同步 | `output/fab/spy-cam2-pos.csv` 坐标 | 已改（文档如实）；下版改进 |
| R2-04 固件 | 在 `setup()` 真实加入：欠压复位（`ESP_RST_BROWNOUT`）先浅睡 60 s；`esp_task_wdt_init(&cfg)`+失败回退 `reconfigure`，`esp_task_wdt_add(NULL)`；loop 内保留 `esp_task_wdt_reset()` | 重新编译通过（34%/28%，bin sha `18f561547570…`）；grep：`spy-cam2.ino` 第 158/160 行出现 init/add、第 148/151 行使用 BROWNOUT_REST_MS | 已改并验证编译；仍未上真机 |
| R2-05 文档/SSOT | `docs/netlist_v4.csv` 建立并作为 SSOT（`check_pinmap.py` 指向它，29/29 通过；`assert_power.py` 通过）；ICD 机械段改写（v5 侧窗+加长帽 v5.1、螺丝咬合 4.2 mm、净表 v4）；requirements RTM/DVT 中“6 mm”改 4.2 mm；`project.json` 更新；旧外壳 v1–v4 模型归档到 `HardWare/_archive/spy-cam2-old-enclosure-v1-v4/` | gates 11/11；`check_pinmap` 29/29；assert_power ok | 已改并验证 |
| R2-05 门禁 STL | 查明底壳 1832 面游离岛 = 四个螺丝柱底部让位孔（z 0.6–10.6 封闭内腔，历代底座老问题）；改为贯通到底面（z −1..10.6）后重建 | STL 审计：base 连通 28190/28190、lid 17036/17036、非流形 0；gates 全 PASS | 已改并验证 |
| R2-06 M-04 | 未动（等模组到货实测 + 用户确认“平放+斜切面+22 mm”后建 v6） | `enclosure/` 仅 v5 | 待用户拍板 |
| R2-07 BOM_v5 | 末尾 5 行改回 `Comment=项目名、Designator/Footprint/LCSC 空、备注在最后一列`；文件仍 57 位号校验通过 | `check_assembly.py`：57 位号一一对应；gates BOM/CPL 57=57 PASS | 已改并验证 |

## 发布清单

`audit/manifests/release-manifest.json` 现为 **rev 20261216-rev3**（包含：制造包 zip、PCB 网表、pos/pos-mm、编辑器 BOM、BOM_v5、3D 零件模型、v5 外壳 step/stl、v5.1 两枚加长帽、netlist_v4、rev2 门禁报告、固件 bin），`release_gate.py` **18/18 PASS**。

## 复核命令

```bash
cd Projects/spy-cam2
python -X utf8 ../../_aihw/bin/hw.py gates .                      # 11/11 非失败、0 FAIL
python -X utf8 scripts/check_pinmap.py                            # 29/29（读 netlist_v4）
python -X utf8 scripts/assert_power.py docs/netlist_v4.csv output/fab/spy-cam2-net.net
python -X utf8 scripts/check_fab.py work/fab-check/rev2-gerber    # 139 unique holes, 0 dup
python -X utf8 scripts/check_assembly.py docs/BOM_v5.csv output/fab/spy-cam2-pos.csv 100 28
"C:/…/FreeCAD…/python.exe" -X utf8 work/enclosure/check_v5.py     # 全 PASS（含旧帽反证）
```

## 仍未闭环（明示）

1. KiCad 独立 DRC：缺（门禁已如实 SKIP，不再假 PASS）；建议人工复核或在发布接受项中由用户签字接受。
2. M-04 结构 ID 与摄像头实测包络：待模组到货 + 用户确认 → v6。
3. R2-02 试装：v5.1 帽需 FDM 打印后手动拨动 50 次验证。
4. 固件 DVT（E-02 示波器、看门狗/欠压实测）。
