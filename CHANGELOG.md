# Changelog

## v1.6.0 — 2026-12-23

把 Mark4 项目的线序事故（八轮评审全 PASS、下单后插上摄像头模组不工作、损失 ¥591.55）固化成方法论与门禁。

- **新增 `references/external-interface-provenance.md`**：对外接口的外部事实源。核心命题是 **SSOT 有两层**——内部层（网表/ICD）只能保证"没把自己搞乱"，外部层（原厂 datasheet/官方原理图/实物实测）才保证"没搞错世界"。含：每条外部事实必须能指回原文页码或表名、阶段门必须问外部可证伪的问题、"上电前想象"推演、关键器件阶段 0 到手、上电前通断检查表、多模型评审的正确姿势、门禁实现建议，以及完整事故数据。
- **`SKILL.md` 核心模型改写**：SSOT 从一层扩成两层（内部层 + 外部层），并写明"指不回原文 = 阻断项"。
- **`SKILL.md` 阶段门加严**：阶段 0 加"线序原文已存档、关键器件已到货实测"；阶段 1 加"线序表每行能指回原文"和"上电前想象推演"；阶段 2 加"板边连接器开口方向人工确认"；阶段 3 加"上电前通断检查表，没有不许下单"。并加一段说明：阶段门不要只问"网表和 PCB 一致吗"（答案在项目内部，天然容易 PASS），要问"插上真器件第一个动作会不会烧"。
- **`SKILL.md` 失败模式 7 → 8**：新增「外部事实无出处」，标注为最贵的一种（数字阶段不暴露，只有插上真器件才暴露，那时钱已经花出去）。
- **`SKILL.md` 铁律 7 → 8**：新增「外部事实必须带出处，阶段门必须问外部可证伪的问题」。
- **`references/review-checklists.md` 覆盖矩阵 19 → 20 维**：新增「对外接口外部事实源」，并加 §2.11 逐条勾选清单（含"器件引脚定义查的是管脚描述表还是只看封装示意图"——真实案例：UMW XC6206 第 1 页把 SOT-23 单脚标成"2"、物理上是 3 脚）。

## v1.5.0 — 2026-12-23

把本机已沉淀但仓库里没有的东西补齐，并给新机器一份可直接贴的部署提示词。

- 新增 `env/DEPLOY-PROMPT.md`：一段可直接贴给新机器 Agent 的部署提示词（先摸底、装一个验一个、大件先问、不写死路径、不碰 token、收尾给验收报告）。
- 新增 `aihw/`：`_aihw` 的文本部分（`bin/hw.py`、`setup/`、`knowledge/` 含嘉立创 DFM、MiniCam 返工教训与可复用提示词、`mcp/` 三个模板、`template/` 项目脚手架），新机器可从仓库重建；`vendor/kicad-happy` 与 `.venv` 不含在内。
- 新增 `docs/projects/`：Mark4 / MiniCam2 / spy-cam / pc-performance-cat / xiaozhi-xmini-c3-4g / Xiaoxiaobai 的 md/txt 经验文档；排除 `work/` 过程文件、`audit/orders/` 订单证据，以及 4 个含订单/地址信息的文件。
- 新增 `docs/research/`：选型约束分析、BOM 定稿与引脚映射、LCSC 核查结果等笔记。
- 新增 `docs/workspace/README.md`：工作区地图与项目状态。
- 同步本机 skill 的新增内容到根 skill：`references/mentor-mode.md`（全程导师 / 助手模式）、`scripts/fov_ray_assert.py`、`scripts/wake_level_check.py`，以及 electrical-firmware / mechanical-enclosure / staged-workflow / supply-chain-and-sync / verification-discipline 五份参考文档的新增段落（低功耗唤醒电平真值表、光学窗与 FOV 原则 10、交付前检查项、电池 PH2.0 线序教训、控制组对照）。
- `SKILL.md` 补"全程导师 / 全程助手模式"一节、评审"先覆盖后取证"（19 维）、自动布线兜底条件；评审清单条目更新为 19 维（v2，Mark4 八轮评审）。
- `env/README.md` 增加第 10 节 MCP 注册（lceda / kicad / freecad 的启动方式与注意事项），并说明 `_aihw` 可从 `aihw/` 重建。
- 未纳入：11 个来源未标注的 skill；各项目的设计文件 / Gerber / 固件 / STL（体积大且可能含订单与地址信息）；`_toolchain` 便携版二进制。

## v1.4.0 — 2026-12-23

把"换一台电脑也能开工"补齐：环境重建指南 + 嘉立创EDA CLI 路线 + 可复现的 skill 分发。

- 新增 `env/`：`README.md`（分步安装 + 验证命令 + 已知坑）、`machine-baseline.md`（本机实测基线，带日期）、`verify-env.sh` / `verify-env.ps1`（只读体检）。
- 新增 `references/lceda-cli-route.md`：路线 B（嘉立创EDA CLI）——两个 CLI skill 的分工、阶段门到 `.eprj3` 的映射、DRC 判据（详细模式 0 个 error；布尔门禁把 warning 也算不通过）、开工/评审提示词、已知限制、与其他 skill 的交接。
- 新增 `references/review-checklists.md`：18 维评审覆盖矩阵与各域清单（此前只存在于本机 skill 目录）。
- 新增 `skills/lceda-pro/`：嘉立创EDA CLI 流程层 skill（官方资料索引、本机已核实签名、路线 A/B 片段、验收与提示词模板）。
- 新增 `skills/README.md`：随仓库分发 / 按官方来源安装（`easyeda-cli` 固定 commit + SHA256）/ 来源未标注的 11 个 skill 如何处理。
- 新增 `docs/workspace/`（工作区规约、标准流程、导师指南）与 `docs/toolchain/`（安装清单、`_aihw` 部署与体检报告）。
- `SKILL.md` 增加"开工第一句话"与"工具链路线"两节；阶段门、执行层、资源清单同步路线 B 指引。
- `install.sh` / `install.ps1` 现在一并安装 `lceda-pro`，并提示 Qoder 的 skills 目录。
- 证据来源：2026-12-17 ~ 12-23 本机实测。期间客户端从 4.1.126 自动升级到 4.1.128，已核对的命令与 API 签名两版一致；官方文档与本机存在已知差异（如官方 README 的 `session open`），一律以本机 `--help` / `doc api` 为准。

## v1.3.1 — 2026-12-05

两套 skill 合并到同一个仓库分发。

- 新增 `hardware-copilot/`：对话式全流程 skill（需求访谈 → 选型 → 下单 → 固件 → 验收），来自本机工作区，含嘉立创下单手册 `references/8-ordering.md` 和踩坑清单 `references/pitfalls.md`。
- `install.ps1` / `install.sh` 现在一次安装两个 skill；`hardware-copilot/` 不存在时自动跳过。
- README 增加"两套 skill 怎么配合"：根目录 skill 管验证纪律，`hardware-copilot` 管流程和体验。

## v1.3.0 — 2026-12-05

补上"设计闭环 → 真实订单"之间缺失的一步：下单。

- 新增 `references/jlc-ordering.md`：嘉立创下单实战（AI 代操作到付款前），含下单前门禁、PCB/SMT/3D 打印各选项、匹配页提交失败时的兜底顺序、配件采购注意事项，以及第二个真实项目 spy-cam 的下单复盘。
- `SKILL.md` 实操流程新增"3.5 下单（嘉立创）"，资源清单同步；下单前门禁并入阶段 3 的检查项。
- 经验来源：spy-cam 项目（KiCad 设计、嘉立创制造）2026-11-29 ~ 12-05 的实际下单过程；该项目实物尚未到货验证，本条只涉及下单流程。

## v1.2.0 — 2026-11-22

从匿名化方法论仓库升级为"方法论 + 完整真实项目"仓库，并加入复杂度分级。

- 新增 `MiniCam/` 完整正式交付物：最终原理图/PCB/工程文件、Gerber/钻孔/BOM/CPL、固件源码与 `minicam.bin`、V9.2 外壳 STL、20 份设计与评审文档、门禁样本。实名公开，不再匿名化。
- 新增 `references/complex-products.md`：L1/L2/L3 复杂度分级、架构门与接口矩阵、RTM、分层自动化验证、SI/PI、并行开发、合规量产、从头做复杂产品的前置动作清单。
- `SKILL.md` 增加复杂度分级入口与阶段门升级导航。
- `references/local-toolchain.md` 补记 `hw status` / `hw report` 子命令；强调签字前仍须现场重跑，不读历史结果。
- README 重写为实名项目介绍 + skill 方法 + 文档索引；保留 MIT 许可与诚实口径（设计闭环通过、成品可用性未验证）。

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