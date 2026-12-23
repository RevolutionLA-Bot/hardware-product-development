# MiniCam2 S4 制造包 — 评审提交索引（在制，非冻结）

日期：2026-11-24
提交对象：评审专家
提交定位：**制造包阶段"在制"评审** —— 请判定是否允许继续改板 + 是否可进入制造冻结 gate。
**不是**可投产评审；Gerber/CPL/3D 外壳/固件未出。

## 0. 一句话状态

BOM/原理图/6 层布线三件套已通过设计阶段条件性评审（round9）；S4 制造包在制：
加了 1 个 fiducial + 37/37 字段同步，电气拓扑未变；多项制造要素因 25×25 空间
不足或实物未到登记 waiver。**可继续在制，不可冻结，不可下单。**

## 1. 当前基线哈希（请核对）

| 对象 | SHA-256 | 状态 |
|---|---|---|
| PCB | `b7319954a4462ae3354f25aa2eadc3f398cf23a6f5c29a986bc572bcdd296efc` | S4 在制，`audit/baseline_s4_wip/` |
| PCB（R9 电气冻结） | `36244a6335e076c4313505f65373eb14eb94d2880f6dfef32ebd6a0827851c2e` | `audit/baseline_pcb_r9_frozen/`，保留 |
| 原理图 | `751f4dcdeb38e4640b43b95dc7f330bd2d97e3d65b49401ab2b624ed0f2e1436` | 未变 |
| 网表 | `321d4005766bb24fe7cf27f94903a0e54c6d37ed37919b8d9295e1501421408e` | 未变 |
| BOM | `bf1e2498a2df93b242f3ab872fb336a0a2be4426eae04a5c0bac2deb3c4f3bae` | 37 行/37 MPN，未变 |

## 2. 请评审的核心结论

| 项 | 判定 | 证据 |
|---|---|---|
| 电气拓扑（0 unconnected） | PASS | `audit/s4_drc.rpt` |
| 6 层平面（In1/In4 各 1 岛） | PASS | 第十一轮报告 §三 + `audit/s4_verify_output.txt` |
| 断言 | 34/34 PASS | `audit/s4_verify_output.txt` |
| 压降（BAT 123.9/VIN 16.1/3V3 69.0 mΩ） | 拓扑未变，与 R9 一致 | `audit/verify_ir_drop_topology_output.txt` |
| DRC 严格 0 违规 | NO：4 违规（**3 NPTH error + 1 SW1 lib_footprint_mismatch warning**）；另 28 parity 含 extra_fp FID1 + 27 NC | `audit/s4_drc.rpt` |
| 制造包冻结 | NO：fiducial 只 1/3、测试点 0、位号全隐藏、无板名、无安装孔 | `docs/waiver_s4_manufacturing.md` |
| 机械/接口 | 阻塞：摄像头型号/叠图/SW1 孔径/3D 模型未到 | `docs/physical_verification_checklist.md` |
| 可投产 | NO | — |

## 3. 本轮相对 R9 的改动（可审查）

1. `gen_s4_board.py`：从 R9 板派生，加 FID1 光学点（123.00,123.25）+ 37/37 字段同步（LCSC/MPN/Manufacturer/Datasheet）；走线 793/过孔 106 段数不变。
2. `audit/verify_pcb_s4.py`：34 项断言（R9 的 29 项 + S4 制造要素 5 项；位号集合排除 FID 核对）。
3. `audit/npth_body_clearance_r9.py`：3 个 NPTH 的 body 投影判定——**真实落在对面板 body 内**，非仅 courtyard。
4. `audit/sw1_world_coord_check.py`：SW1 库定义 vs PCB 实例 9/9 焊盘世界几何一致；`audit/sw1_sync_from_lib.py` 实测同步会引入 6 条 silk 违规，判定不值得同步。
5. `audit/ir_drop_r9_topology.py`：拓扑复算（R9 已建，S4 复算一致）。

## 4. 请评审重点裁决

1. **A0-5 NPTH**：2D body 投影确认 3 孔在实体 body 内，本机无 3D 模型；是否必须等实物到货后再定移孔？（当前不擅自移）
2. **fiducial 1/3**：25×25 满板只有一个干净位置，是否接受版级/拼板 fiducial 方案？
3. **测试点 0**：几何空位充足（Ø0.8mm F面74/B面81）但接网络需重布线——是否要求走完整重布线，还是接受首件飞线？
4. **位号/板名全隐藏**：显示会引入 10+ silk 违规——是否接受版本记录在 project.json/文件名？
5. **SW1 lib warning**：9/9 世界几何一致，同步净效果变差（消 1 条 warning 添 6 条 silk 违规）——是否接受保留 warning？
6. **安装孔**：依赖机械接口契约的实物项未到——是否接受先冻结接口概念再落孔？

## 5. 文档入口

- 主报告：`docs/16_第十一轮S4制造包在制报告_2026-11-24.md`
- 前一阶段：`docs/15_阶段定位与第九轮评审整改报告_2026-11-24.md`、`docs/14_第九轮6层布线闭环报告_2026-11-23.md`
- 评审原始结论：`audit/reports/pcb_audit_round9_2026-11-24.md`
- 制造包清单/实物清单：`docs/manufacturing_package_checklist.md`、`docs/physical_verification_checklist.md`
- Waiver：`docs/waiver_npth_r9.md`、`docs/waiver_library_parity_r9.md`、`docs/waiver_s4_manufacturing.md`
- 机械接口：`docs/mechanical_interface_contract_s4.md`
- ICD：`docs/ICD.md` v7
- 状态机：`project.json`（rev S14 / stage 4）
