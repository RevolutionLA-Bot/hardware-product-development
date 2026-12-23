# enclosure/

放外壳源文件与导出：

- `*.stl`（打印件，文件名带 lower/upper/plunger 等语义）
- `*.step` / `*.stp`（装配/加工）
- `*.FCStd`（FreeCAD 源）

放行条件：

- [ ] STL 非流形边 0、单一连通
- [ ] 上下壳干涉采样 0（命中需人工复核）
- [ ] 真实插头/卡/螺杆/镜头/电池/按键零干涉
- [ ] PCB 固定方案成立（螺丝或夹持，X/Y/Z 三向受限）
- [ ] 螺柱孔分段：让位段通、咬合段有料、孔底实心
- [ ] 顶杆静止间隙、按键行程在规格内
- [ ] 采购总表/打印说明与 STL 文件名、版本一致

## v5 / v5.1（2026-12-16，蓝军评审整改）

- v5：底壳止于合盖面 24.2、上盖内嵌台阶（合盖零重叠）；螺丝柱通到合盖面、Ø1.6 导向孔 17.7→顶（M2×6 咬合 4.2 mm）；拨杆窗口移到 y=W 侧壁（z 11.4–18.8）；螺丝柱底面孔贯通到底面（消除封闭内腔）。
- v5.1：加长帽 `mark4-lever-cap-v51-sw1/sw2`（按开关 y 分别算舌长，舌尖 40.1 mm；卡口 1.6 + 顶止挡）。
- 检查：`work/enclosure/check_v5.py`（含机器判据与旧帽反证），结果 `check-v5.json`。
- v1–v4 模型已归档到 `HardWare/_archive/mark4-old-enclosure-v1-v4/`。

## v6（2026-12-18，用户确认 22 mm 薄机身 + 水平镜头 + 端面垂直）

当前唯一有效版本，`enclosure/` 只保留 v6 文件：

| 文件 | 说明 |
|---|---|
| `mark4-base-v6.stl` / `.step` | 底壳：116×38×22 圆角盒；电池仓净高 9.4（z 1.6→11.0）；4 根螺丝柱；右端面垂直 + Ø10 水平镜头窗（外口 Ø12×1.0 倒角）；摄像头支撑台（z 1.6–5.0）+ 两侧限位筋 1.5×1.6；侧窗 z 12.4–18.8；USB/SD 口 |
| `mark4-lid-v6.stl` / `.step` | 上盖：z 20.2–22.0，内嵌台阶 1.2 落到 19.0；沉头孔 Ø4.2×1.4；进音孔 Ø2.0 (1620,90)/(3567,177) + 内侧密封环 OD6/ID2 (z 13.9–19.0)；指示灯孔 Ø3.0 (680,118)/(1260,118)（12-18 评审 S2-A/B 优化） |

- 生成脚本：`work/enclosure/build_v6.py`；报告 `report-v6.json`。
- 检查：`work/enclosure/check_v6.py` → `check-v6.json` **21/21 PASS**（真实板 3D 模型与壳/盖 0 重叠、立放摄像头包络 0 重叠、水平视场 8 条边缘射线 0 遮挡、镜头前缩进 2.6 mm、嘉立创 FDM 最小壁厚、**SW 转 180° 后推柄穿侧窗/伸出量/定位柱处理**）。
- **2026-12-19 拨杆修正**：v6 拨杆帽作废（开关原地转 180° 后推柄直接伸出侧窗，不再需要帽）。旧帽文件已归档到 `work/superseded/enclosure-v6-lever-caps/`。
- STL 水密：`work/enclosure/check_stl_v6.py`，2 个 STL（base / lid）均 solid/单连通/无非流形边。
- 渲染图：`output/verify/v6-hero.png`、`v6-front.png`、`v6-side.png`、`v6-open.png`、`v6-exploded.png`（真实 STEP 网格）。
- 用途：**先 FDM 试装件**；模组到货实测 + 试装通过后再下正式打印单（K1）。装配前剪平 SW1 的 2 个定位柱（见 `output/README.md`）。
- 旧版 v5 / v5.1 / v5.3 / v5.4 的 STL/STEP/报告已归档到 `work/superseded/enclosure-v5/`；v1–v4 在 `HardWare/_archive/mark4-old-enclosure-v1-v4/`。
