# {{PROJECT_NAME}}

一个用 AI 辅助开发的硬件项目。先读 `docs/ICD.md` 和 `project.json`，再动原理图。

## 快速开始

```bash
# 环境体检
python ../_aihw/bin/hw.py doctor

# 跑门禁（ERC/DRC/Gerber/钻孔/BOM/CPL/STL/发布清单）
python ../_aihw/bin/hw.py gates .

# 生成发布清单
python ../_aihw/bin/hw.py manifest .

# 查看状态
python ../_aihw/bin/hw.py status .
```

## 阶段门

| 阶段 | 产物 | 放行条件 |
|---|---|---|
| 0 需求与契约 | `project.json`、`docs/ICD.md` | 需求/非目标/接口/电源/机械边界冻结 |
| 1 原理图 | `design/*.kicad_sch` | ERC 0 error；网表逐节点；启动脚/电源树有据 |
| 2 PCB | `design/*.kicad_pcb` | DRC 0 error / 0 未连接；关键几何实测；DFT/DFM |
| 3 制造包 | `fab/` | Gerber 现场重导一致；BOM/CPL/PCB 位号一致；料号在库 |
| 4 外壳 | `enclosure/*.stl` | 真实包络零干涉；水密单连通；螺丝咬合/按键行程 |
| 5 实物 | `audit/reports/` | 首件上电、试装、充电/录像等实测记录 |

上一阶段不满足，不要进入下一阶段。

## 目录

- `design/` — KiCad 工程、网表
- `firmware/` — 固件源码与 `build/`
- `enclosure/` — STL/STEP/FreeCAD
- `fab/` — Gerber zip、BOM、CPL、钻孔
- `docs/` — ICD、需求、决策、风险
- `audit/` — 门禁报告与发布清单
- `scripts/` — 项目专用检查脚本（可选）

## 约定

- `project.json` 是需求与接口的单一事实源；文档数字从它派生。
- 不手改生成文件；改生成器或源文件后重跑门禁。
- 每个修复配一条可证伪断言；每个版本生成发布清单。
- 交付口径分三栏：设计闭环 / 可打样 / 成品可用。