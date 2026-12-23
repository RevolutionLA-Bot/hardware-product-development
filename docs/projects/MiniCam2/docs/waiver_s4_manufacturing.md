# MiniCam2 S4 — 制造要素 waiver（round10 整改后）

日期：2026-11-24
适用基线：`audit/baseline_s4_round10/`（PCB SHA `f30c3fc60b5e21e612d6a8cd5e8b041b0ae10d4c85b342c2272592ce368d4628`，状态**在制，非冻结**）
来源：评审 round9/round10 + 现场 DRC + 空位扫描

## 一、已落地（round10 整改后）

| 项 | 结果 | 证据 |
|---|---|---|
| A1 fiducial | **FID1 F 面 @(123,123.25) + FID2 B 面 @(123,123)**，标准 Ø1mm 铜/Ø2mm 开窗 | `gen_s4_fid2_text.py`，DRC 无新增违规 |
| A2 测试可达性 | **7 个关键网络过孔局部开窗**（front+back no-tent），探针可达；CAM_VSYNC 用 J1.7 焊盘 | `gen_s4_tp_open.py`，文件层 7×`(front no)` |
| A6 字段 | 37/37 LCSC/MPN/Manufacturer/Datasheet 同步 | parity 65→28（后因 FID2 增至 29，含 2 extra_fp + 27 NC） |
| 电气拓扑 | 走线 793、过孔 106、0 unconnected、In1/In4 各 1 岛不变 | `audit/s4_round10_drc.rpt` + `s4_round10_verify.txt` 36/36 |
| DRC | 4 violations（3 NPTH error + 1 SW1 lib warning），无新增 | 同上 |

> 关键修复：pcbnew 的 `Flip`/`SetLayerAndFlip` 在本机对 Fiducial 封装 **segfault**，B 面 fiducial 改用纯文本镜像派生（FID1 块复制→改层 F.*→B.*、加 hide 文本、换 UUID）。踩坑已记入 memory。

## 二、仍登记 waiver 的项

| 项 | 现状 | 原因 | 解除条件 |
|---|---|---|---|
| A1 第 3 个 fiducial | 板上 2（F1+B1）+ 拼板每面 3 个已定义 | 板内无第三个干净位置；评审 round10 要求"每面 3 个或拼板 fiducial" | 拼板工艺边规格已定 `docs/panel_edges_spec_s4.md`，**待出图 + JLC 确认**；FID1 开窗距下板边 0.75mm 需 JLC 确认 |
| A3 位号丝印 | 全隐藏 | 显示 U/J/SW 11 个 → 10+ 条 silk 违规；评审判"WIP 可隐藏、冻结不可" | 位号由 CPL 提供（评审认可）；板上不再显示 |
| A4 板名/版本丝印 | 转拼板工艺边 | 板内 3.0×0.6 / 2.0×0.5mm 全 0 候选 | 工艺边规格已定 `docs/panel_edges_spec_s4.md`，**待出图** |
| A7 安装孔 | **关闭：板上无孔（决策 A）** | 独立验证 Ø2.2~1.0mm 全 0 候选；夹持区扫描四边 0 段，卡扣亦不可行 | 外壳胶粘/热熔柱固定（已冻结于 `docs/mechanical_interface_contract_s4.md`）；不改板框、不重布线 |
| A5 SW1 库同步 | 未同步 | 9/9 焊盘世界几何一致；临时副本试过从库更新，消 1 条 warning 但引入 6 条 silk 违规，净效果变差 | 修正库丝印框后再受控同步；详见 `docs/waiver_library_parity_r9.md` §A5 |
| 3× NPTH courtyard | 仍 error | 板上共 4 个 NPTH，全部做了 body 投影：3 个落在对面板 body 内、J3 第 2 个在 body 外 1.19mm（安全）。3D 模型缺失，C1–C4 未闭环 | 补 3D 模型或实物截面；详见 `docs/waiver_npth_r9.md` |
| CAM_VSYNC 测试点 | 用 J1.7 焊盘 | 该网络过孔 (117.45,116.10) 开窗会压 U1/J2 丝印（2 条 silk_over_copper） | 如需板上测试点，走重布线；当前 J1.7 焊盘探针可达 |

## 三、`extra_footprint` 口径

`extra_footprint`（FID1 + FID2 无原理图符号）属于 29 个 parity 项，**不是** 4 个 DRC violations 之一。4 violations = 3 NPTH + 1 SW1 lib mismatch。已修正 docs/16、评审提交索引、project.json。

## 四、判定

- S4 板是**在制基线**，不是制造冻结。
- 可投产 **NO**：Gerber/CPL **已出**（送审/询价包，`fab/`），但 3D/固件未出、拼板 Gerber 待 JLC 回传、A0 实物项与上述 waiver 未闭环。
- **A7 安装孔已关闭**（板上无孔，外壳胶粘/热熔柱固定，用户选 A）；当前最大阻断转为：**JLC 17 项确认 0 回复 + 拼板 Gerber 未回传 + NPTH 3D 截面 + A0 实物项**。
- 决策依据与夹持区实测见 `docs/DECISION_REQUEST_fixed_method.md`；拼板规格见 `docs/panel_edges_spec_s4.md`。
