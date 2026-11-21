# Changelog

## v1.1.0 — 2026-11-21

加入可选的本地执行层，让 agent 能把阶段门真正跑起来。

- 新增 `references/local-toolchain.md`：`hw doctor/new/gates/manifest`、kicad-happy 深度分析、ESP-IDF 构建、FreeCAD MCP、常见假 FAIL 排查。
- `SKILL.md` 增加“执行层”章节：有 `_aihw` 工具链时优先现场验证，无工具时回退独立脚本，不降低证据标准。
- README 增加本地执行层用法。
- 明确边界：SKIP 不等于 PASS；工具退出码 0 不等于功能正确；MCP 不擅自重启 FreeCAD。

## v1.0.0 — 2026-11-21

首个公开版本。

- 阶段门工作流：供应链冻结、原理图、PCB、制造包、外壳、实物验证
- 验证纪律：现场实测 + 第一性原理 + 坏样本反证；证据等级 E0–E3
- 电气/固件协同：MCU 启动、电源预算、USB-C、DFT/DFM、上电与故障注入
- 机械外壳：真实包络、even-odd 截面、行程分段、公差链、自攻咬合
- 供应链：料号字段核对、库存/替代料、成本交期、三线版本同步
- 评审手册：角色分离、严重度 S0–S3、证据账本、预演失败、报告模板
- 脚本：`stl_section_audit.py`、`release_gate.py`、`audit_skeleton.py`
- 模板：评审报告、整改报告、发布清单

案例来源：一个真实口袋相机项目的 7 轮独立评审复盘（公开版已匿名化）。