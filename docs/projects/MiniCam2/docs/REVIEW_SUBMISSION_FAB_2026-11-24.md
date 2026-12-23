# MiniCam2-S4 — 制造包送审索引（给评审专家）

日期：2026-11-24
送审对象：**S4 制造包资料包**（不是"可投产判定"）
一句话定位：**制造资料已出齐、可送审；制造冻结与下单请评审裁决，我方不预先宣称。**

## 一、送审基线

| 对象 | 值 |
|---|---|
| 单板 PCB | `MiniCam2.kicad_pcb` SHA `f30c3fc60b5e21e612d6a8cd5e8b041b0ae10d4c85b342c2272592ce368d4628` |
| 基线 | `audit/baseline_s4_round10/`（在制，非制造冻结） |
| DRC | 4 violations（3 NPTH error + 1 SW1 lib warning）、0 unconnected |
| 断言 | 36/36 PASS（`audit/s4_round10_verify.txt`） |
| 制造包哈希清单 | `fab/SHA256SUMS.txt`（**26 文件**，`sha256sum -c` 全 OK；archive 不参与交付） |

## 二、本次新增的制造资料（已出，可评审）

| 类别 | 文件 | 内容 / 校验 |
|---|---|---|
| Gerber | `fab/gerber/` 13 个 + gbrjob | 6 铜层 + 双阻焊/丝印/锡膏 + 板框；带 X2 层功能标记；In1/In4 各 1 岛已核 |
| 钻孔 | `fab/drill/MiniCam2-PTH.drl` / `-NPTH.drl` / `drill_report.txt` / `drl_map.pdf` | PTH Ø0.2×106；NPTH **Ø0.8×2（J3，2026-11-25 由 0.65 扩大）** + Ø1.0×2（SW1）（共 4 孔） |
| 贴片坐标 | **唯一交付** `fab/CPL_boardrel_top.csv`(18)/`CPL_boardrel_bottom.csv`(19) + 约定说明 `fab/docs/CPL_convention.md` | 37 件、fiducial 已剔除；板相对（0–25mm、板左下角原点）、统一顶视图投影、**底面 X 不镜像**；C1 待 JLC 确认镜像规则；绝对版已移 `fab/archive/` 不交付 |
| 装配图 | `fab/docs/assembly_top.pdf` / `assembly_bottom.pdf` | 正反面对位图（位号已隐藏，由 CPL 提供） |
| 拼板工艺 | `fab/docs/panel_layout.svg` | 2×2、62.5×62.5、工艺边 5mm、每面 3 光学点、铣槽+邮票孔；**F/B 光学点已真正错开、投影重合 0** |
| 工厂确认 | `fab/JLC_CONFIRMATION_REQUEST.md` | A 制程 4 + B 拼板 5 + C 装配 8 = **17 项**待 JLC 书面答复 |
| 制造说明 | `fab/README.md` | 资料清单 / gbrjob 三参数澄清 / 坐标原点说明 / 仍待实物项 |

### 针对评审裁决的第二轮优化（2026-11-24）

评审送审裁决指出的 5 类可修问题已全部落实：

1. **F/B 拼板光学点同坐标** → B 面改为 (60,60)/(2.5,31.25)/(31.25,2.5)，F/B 投影重合数 **0**，预览不再互相覆盖，规格文档同步。
2. **CPL 底面镜像实质错误（二次评审发现）** → 实测绝对版底面含 X 镜像（`rel_x=−abs_x−100`），与板相对版"不止原点不同"；改为**只交付一套**（板相对、顶视图投影、底面 X 不镜像），绝对版移入 archive，新增 `CPL_convention.md` 定死约定，C1 要求 JLC 书面确认顶视图 +8.25 vs 底视图 −8.25，防止 B 面贴反。
3. **gbrjob 参数不完整** → 新增 `fab/README.md` 逐条澄清 Finish/Revision/Size（不改写 KiCad 原始输出，保留证据）。
4. **JLC 确认项不足** → 13 项扩到 17 项（补坐标原点、BOM 表头、表面处理、gbrjob 尺寸、版本号、J2 超板边）。
5. **SSOT 漂移** → project.json audit.status、K18/K19/K25 与 NPTH waiver 基线全部同步到 S17 当前口径。

> 评审指出的硬阻塞（JLC 17 项 0 回复、拼板无 Gerber、3 NPTH 3D 截面、实物项、固件）**不在本轮可修范围**，仍如实标 NO。

## 三、我方判定（供评审核对，不是结论）

| 项 | 状态 |
|---|---|
| S3 设计三件套 | 条件性通过 |
| 制造资料包（Gerber/钻孔/CPL/装配/拼板图/确认清单） | **已出齐** |
| 制造冻结 | **NO**（JLC 17 项 0 回复、拼板 Gerber 未回传、NPTH 3D 未闭环、A0 实物未到货） |
| 可投产 / 下单 | **NO** |

## 四、请评审重点裁决

1. **这版制造资料是否够格进入制造冻结 gate？** 若否，缺哪一项（JLC 书面答复 / NPTH 截面 / 实物到货）？
2. **拼板方案**：2×2 + 铣槽+邮票孔 + 每面 3 光学点，是否接受？还是坚持加大板框/改工艺？
3. **NPTH 3 条 error**：waiver C1–C4 未闭环，是否仍是阻断？J3 第 2 孔已证在 body 外 1.19mm（安全）。
4. **fiducial**：单板 F1+B1 + 拼板每面 3 个，是否满足双面 SMT？FID1 开窗距板边 0.75mm 是否需移？
5. **测试可达性**：7 个关键过孔局部开窗、CAM_VSYNC 用 J1.7 焊盘，是否接受替代实体测试点？
6. **文档/SSOT 与 CPL 底面镜像**：第三轮已修二次评审指出的 CPL 镜像实质错误（只交付一套、底面顶视图投影+X 不镜像、约定见 `CPL_convention.md`、C1 待 JLC 确认）与四处 SSOT 旧口径；请复核是否彻底。

## 五、文档入口

- 本轮出图说明：`docs/19_第十四轮制造包出图报告_2026-11-24.md`
- 固定方式决策 A：`docs/DECISION_REQUEST_fixed_method.md`
- 拼板规格：`docs/panel_edges_spec_s4.md`
- 机械契约：`docs/mechanical_interface_contract_s4.md`
- 制造要素 waiver：`docs/waiver_s4_manufacturing.md`
- 评审 round10 裁决整改：`docs/17_第十二轮S4制造包round10整改报告_2026-11-24.md`
