# 蓝军评审整改响应（2026-12-16）

对应 `docs/review/REVIEW-REDTEAM-2026-12-16.md`（含附录 B）。状态口径：**已改并验证 / 已改待复验 / 需用户拍板 / 需实物 / 接受风险**。

## 阻断项

| ID | 整改 | 证据 | 状态 |
|---|---|---|---|
| E-01 Q3 方向与栅极 | 原理图交换 Q3.2→VSYS、Q3.3→VBATF；R9 100k→10k（料号 C25804）。新增回归断言脚本 `scripts/assert_power.py`：旧网表必须 FAIL、新网表必须 PASS。电路板导入变更并重布 VSYS/VBATF。 | `work/fab-check/netlist-post-e01.csv`；断言脚本两套输入实测（旧 FAIL/新 PASS）；`netlist-post-n01b.csv` 复核通过 | 已改，待实物验证（见 §6 必测） |
| M-01 合盖重叠 | 底壳侧壁止于合盖面 z=24.2；上盖做内嵌台阶（0.2 mm 单边间隙）。 | `enclosure/check-v5.json`：base∩lid=0 | 已改并验证 |
| M-02 螺丝行程 | 螺丝柱改为 Ø5–Ø2（穿板颈）–Ø5 通到合盖面；Ø1.6 导向孔自 17.7 至顶；上盖 Ø2.4。咬合段约 6 mm。 | `check-v5.json`：四个柱轴向 18–25.8 mm 全部无材料、z=20 处存在柱壁 | 已改并验证 |
| M-03 拨杆不可达 | 侧壁开窗（z 11.4–18.8）；新增打印件 `spy-cam2-lever-cap-v5`（套在拨杆上、带外伸舌片穿出窗口）。 | `check-v5.json`：两处窗口贯通、加长帽与壳体 0 重叠 | 已改，待试装调舌片尺寸 |
| M-04 结构方案偏离决策 | 未动 ID：等模组到货实测后与用户重新确认“平放+斜切面+22 mm”是否仍成立，再建 v6。当前 v5 参数仍含假设值（CAM 常量）。 | 本文件与 `docs/decisions.md` | 需用户拍板 + 模组实测 |
| E-02 音频主从/strapping | 硬件无法换脚（29 个可用 GPIO 全部占用，仅剩 IO0 为启动 strapping，比现方案更差）。分析：ES7210 无内部振荡器，复位期间无 MCLK 即无时钟输出，IO45/IO46 保持内部下拉，strapping 安全。固件新增“开录前 400 ms 全零探测 + 三闪告警 + 日志”。 | 引脚表 `docs/ICD.md`；`firmware/spy-cam2/spy-cam2.ino` 探测段；编译通过 | 分析+固件已改；示波器实测列入首件必测 |
| V-01 假 PASS | 从工程里移除空板占位文件（`work/verify/import-test.kicad_pcb` 已删除）；（见 REV2 复审 R2-01：`project.json` 已在 rev2/rev3 全面更新并指向 output/ 制造包）； 新增发布清单（哈希绑定）。门禁对非 KiCad 事实源的局限在 README 说明。 | `audit/manifests/release-manifest.json`（生成后）；`project.json` | 已改；KiCad 有头复核仍建议人工做一次 |
| F-01 重复钻孔 | `check_fab.py` 改为“去重计数 + 重复文件检测”（实测 248 条目→130 唯一孔、118 重复、并点名相同文件）；最终 zip 只保留一份 PTH 钻孔。 | 脚本输出：`130 unique holes`、`identical drill files: Drill_PTH_Through_Via.DRL` | 已改并验证 |
| F-02 BOM/CPL | 采购 BOM 升 v5：R9 独立行 10kΩ/C25804、1µF 行合并去重并加 C24/C25、100nF 行加 C26/C27、非贴片行清空位号；`check_assembly.py` 增加 BOM 重复位号检测。CPL 另生成毫米制版本供手工上传。 | `docs/BOM_v5.csv`；脚本跑通（旧 CPL 仅缺 4 个新电容，重导后清零） | 已改，待最终重导 |
| M-04 见上 | — | — | 需用户拍板 |

## 附录 B（S2/S3）

- **N-01 已改（有取舍）**：C26/C27（100 nF）置芯片下/上侧探针选出的净空位；C24/C25（1 µF）因音频区无 44 mil 级净空，改放 3V3 主电容区（U2/LDO 附近）。这一点低于评审“1 µF 贴引脚”的原始要求，已记录为布局空间限制下的折衷。
- **N-02 未改（记录）**：MIC1 模拟线仍长；本次改板范围已大，列为 DVT 试听项，下一版把 C13/C14 移到麦克风端并改差分。
- **N-03/N-04/N-05/N-06 已入风险清单 K17–K19** 并列入 DVT 必测；N-07/N-10/N-13 记录为“原型接受”；N-08 已把需求追溯矩阵并入 `docs/requirements.md`；N-12 固件已加去抖/看门狗/欠压休息；N-14 记录。
- **F-03/F-04**：仍需向供应商确认（USB-C 0.6 内轮廓工艺、摄像头线序规格书），到货实测。
- **F-05 测试点**：本版未加，维持记录；下版加。
- **F-07 文档同步**：ICD 电源表/LED 接法、自查报告结论、需求非目标与阈值口径、BOM 审核表旧料号已更新。
- **F-08**：USB 串阻/丝印细节按“首件可用优先”暂不动；制造 zip 将按白名单打包（去掉 GDL/GDD/飞针/必读）。

## 复核命令（都可现场重跑）

```bash
python -X utf8 scripts/assert_power.py docs/netlist_v3.csv work/fab-check/netlist-post-n01b.csv   # 旧 FAIL / 新 PASS
python -X utf8 scripts/check_fab.py <gerber_dir>
python -X utf8 scripts/check_assembly.py docs/BOM_v5.csv output/fab/spy-cam2-pos.csv 100 28
"C:/…/FreeCAD…/python.exe" -X utf8 work/enclosure/check_v5.py    # 外壳 v5 装配链
```
