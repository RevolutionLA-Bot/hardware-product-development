# 硬件产品开发方法论 + MiniCam 完整实战项目

> 同步维护于 [GitCode](https://gitcode.com/LLLAAAAA/hardware-product-development) 与 [GitHub](https://github.com/RevolutionLA-Bot/hardware-product-development) · Also maintained on [GitCode](https://gitcode.com/LLLAAAAA/hardware-product-development) and [GitHub](https://github.com/RevolutionLA-Bot/hardware-product-development) — both stay in sync.

> 一套让 AI Agent 把硬件项目从"看起来对"收敛到"可打样"的阶段门与验证纪律，
> 外加一个从零设计、历经 **7 轮独立评审** 的真实口袋相机项目 **全部正式交付物**。

An Agent Skill for AI-driven hardware product development — plus the complete, real deliverables
of a pocket camera project that went through 7 independent review rounds: from "fails on power-up,
can't be assembled" to "design closed, scripts reproducible, procurement chain complete".

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

<img src="MiniCam/enclosure/enclosure_preview_v92.png" alt="MiniCam 口袋相机外壳预览" width="360" align="right" />


---

## 这个仓库有什么

| 目录 | 内容 |
|---|---|
| `SKILL.md` + `references/` + `scripts/` + `assets/` | **硬件产品开发 skill**（可被 Agent Skills 运行时直接加载） |
| `hardware-copilot/` | **对话式全流程 skill**：从需求访谈、选型、下单到固件和验收，带零基础用户逐步做决定；含嘉立创下单手册和踩坑清单 |
| `MiniCam/design/` | 最终原理图、PCB、工程文件、BOM、CPL、采购总表 |
| `MiniCam/fab/` | Gerber 包、钻孔、用于下单的 BOM/CPL |
| `MiniCam/firmware/` | 完整固件源码、sdkconfig、编译产物 `minicam.bin` |
| `MiniCam/enclosure/` | V9.2 五个 STL（上下壳 + 三个顶杆）、打印说明、预览图 |
| `MiniCam/docs/` | 七轮复审/整改报告、复盘、功能论证、下单与实测清单等 20 份文档 |
| `MiniCam/audit/` | 门禁与发布清单样本 |

**这不是教程仓库**，而是一套工程纪律 + 一个真实项目的完整工程档案。你可以只读 skill 学方法，
也可以打开 `MiniCam/` 看这些方法在一个 32 位号、双层板、带 3D 外壳的项目里如何落地。

---

## Skill：核心方法

`hardware-product-development` 覆盖原理图 / PCB / 布线 / Gerber / BOM / CPL / 钻孔、
3D 外壳 / 装配 / 公差 / 螺丝咬合、固件与硬件协同、供应链、独立评审。

它解决的不是"会不会画 PCB"，而是三类真正的难点：

- **检查会撒谎**：生成者自检，脚本读旧结果、写死期望、只验自己想验的；
- **跨域强耦合**：一个常量改动波及原理图/PCB/固件/BOM/CPL/外壳/文档多条线；
- **数字正确 ≠ 实物可用**：ERC/DRC 全绿仍可能插不进、锁不上、开不了机。

### 四根支柱

1. **阶段门**：供应链冻结 → 原理图 → PCB/布线 → 制造包 → 外壳 → 实物验证，不可跳级。
2. **单一事实源（SSOT）**：网表/引脚/位号/板框只在一处定义，下游全部派生。
3. **可证伪验证**：现场实测 + 第一性原理期望值 + 坏样本反证，缺一不可。
4. **口径分离**：设计闭环 / 可打样 / 成品可用分栏，不拿"待实物验证"掩盖数字阶段能确定的缺陷。

### 七条铁律

1. 上游冻结再动下游；接口/板框变更视为重新开阶段。
2. 每条断言能证伪：现场实测 + 第一性原理 + 坏样本反证。
3. 按运动链/行程分段设计，不用"通/不通"二元。
4. 三维用 even-odd 截面法，不信点射线；再独立做水密/连通检查。
5. 单一事实源 + 版本约束图；改一处常量，所有派生量重算。
6. 单变量修复 + 停止规则；过冲就回退，不叠补丁。
7. 设计闭环 ≠ 成品可用；数字能确定的缺陷必须清零。

### 复杂度分级（v1.2 新增）

方法来自单板样机，但按复杂度分级扩展，内核不变：

- **L1 单板样机**（如 MiniCam）：直接用全部阶段门。
- **L2 增强单板**：多电源域、高速接口、>100 位号、BGA、需过 EMC → 加 SI/PI、时序、DFT、RTM。
- **L3 多板/系统**：多主控、板间接口、并行开发、量产认证 → 前置架构门（接口矩阵）、配置管理、系统集成验证。

详见 [`references/complex-products.md`](references/complex-products.md)。

完整方法见 [`SKILL.md`](SKILL.md)，各域清单见 [`references/`](references/)。

> **v1.3 新增** [`references/jlc-ordering.md`](references/jlc-ordering.md)：把"设计闭环"变成真实订单的一步——嘉立创下单实战。
> AI 可以把 PCB、SMT、3D 打印的订单做到付款前（付款由用户完成）；文中给出下单前门禁、每个选项选什么、
> 卡住时的兜底顺序，以及第二个真实项目 **spy-cam** 的下单复盘（6 天里踩过的坑及代价）。

**两套 skill 怎么配合**（v1.3.1 起同仓库分发）：根目录的 `hardware-product-development` 管验证纪律——阶段门、能证伪的检查、交付口径；
`hardware-copilot/` 管流程和体验——怎么和用户对话、每一步给什么选项、怎么把订单做到付款前。两个一起装、一起用。
`hardware-copilot` 的自动化部分默认配合 KiCad、krt、FreeCAD 工具链（见其 `SKILL.md` 开头的环境说明），没有这些工具时流程和检查清单仍然适用。

---

## MiniCam 项目：完整实战档案

一个袖珍相机：ESP32-S3（4MB Flash + 2MB PSRAM）+ OV2640 摄像头 + TF 卡 + 锂电供电/充电/保护 +
3D 打印外壳。目标功能链：一键开机录像 → TF 保存 → 再按关机 → 不录音 → 电池供电/充电。

### 关键设计参数

- **主控**：ESP32-S3-MINI-1-N4R2，Quad PSRAM
- **摄像头**：OV2640 24P/0.5mm FFC，DVP + SCCB，PWDN=IO41 / RESET=IO42
- **电源**：TP4057 充电 + TPS63031 升降压（EN=VIN，PS/SYNC=GND，FB=VOUT）
- **PCB**：双层 1.6mm，5×5cm，32 位号，自动布线（Freerouting）
- **外壳**：V9.2，SLA，螺柱两段孔（Ø2.3 让位 + Ø1.7 自攻盲孔），三个顶杆
- **固件**：ESP-IDF 5.3.1，`CONFIG_SPIRAM_MODE_QUAD=y`

### 最终状态与诚实口径

- ERC：0 error；DRC：0 error / 0 未连接；Gerber 现场重导逐字节一致；STL 几何独立复核通过。
- **设计闭环通过、可进入打样验证**；**成品可用性未验证**（未贴片、未上电、未试装）。
  只有真正依赖实物的项（摄像头线序到货验货、M2 实际咬合、上电录像充电、SMT 极性件方向）留到打样。

### 七轮迭代脉络（真实案例）

| 轮次 | 主要缺陷 | 收敛动作 |
|---|---|---|
| 1 | ERC 23 error / DRC 53 violations；LED 挂 strapping IO45；PSRAM OCT；USB-C 不翻转 | V2 重做：换 N4R2、LED→GPIO48、PSRAM QUAD |
| 2 | 三组电阻料号与实体不符；固件序号扫描早于 SD 挂载（覆盖录像）；文档旧版 | 官网核实料号、固件移到挂载后、文档全链同步 |
| 3 | 连接器料号与封装不符；audit 自证；外壳"修一半" | 料号逐项核对、audit_v3→v4、外壳升级 |
| 4 | 主控电源焊盘偏小；连接器固定脚错配；缺货料；外壳干涉 | 换在库料、固定脚按原厂图改、全板重布 |
| 5 | 固定脚内缘距误当中心距；螺柱孔堵死；顶杆常压开关；镜头孔被挡；限位零公差 | 中心距 12.6+2.0=14.6 全板重布、两段孔、外壳 V9.1 |
| 6 | 螺柱孔从"堵"修过头成"全通"，M2 自攻无咬合；采购表仍指废版 | 两段孔（让位 Ø2.3 + 自攻 Ø1.7）、采购链同步、audit_v6 |
| 7 | **0 项新确定性缺陷** | 设计闭环签字 |

**规律**：前四轮主要暴露电气/供应链问题，后三轮主要暴露机械可装配性问题——两类问题需要完全不同的检查手段。

完整复盘见 [`MiniCam/docs/MiniCam七轮迭代复盘_难点工作量与经验_2026-11-21.md`](MiniCam/docs/)。

### 文档索引（`MiniCam/docs/`）

- `MiniCam七轮迭代复盘_难点工作量与经验_2026-11-21.md` — 难点/工作量/可迁移经验
- `评审过程_七轮审核总结_2026-11-21.md` — 七轮评审汇总
- `第二~六轮复审整改报告` — 每轮根因、逐条整改、回归
- `功能实现论证.md` — 功能链逐项论证
- `摄像头模组锁定与24P线序核对报告_2026-11-21.md` — 接口锁定
- `V3改板报告_2026-11-21.md` — 改板决策
- `最终检查报告_编译与全产物核验.md` — 终检证据
- `工程结构与环境上手指南.md` — 工程结构与工具链
- `嘉立创下单执行包_照着点即可_2026-11-21.md` / `下单操作清单.md` — 下单步骤
- `收货到实测_逐步执行清单_2026-11-21.md` — 首件实测清单
- `设计答疑与装配验证.md` / `放心手册_自证与科普.md` / `整机成本测算.md` / `交付状态与风险确认.md`

---

## 安装 skill

### WorkBuddy / Cherry Studio

把仓库根目录的 `SKILL.md`、`references/`、`scripts/`、`assets/` 放进技能目录，再把 `hardware-copilot/` 整个目录放进技能目录：

- Windows：`C:\Users\<你>\.workbuddy\skills\hardware-product-development\` 和 `…\skills\hardware-copilot\`
- macOS / Linux：`~/.workbuddy/skills/hardware-product-development/` 和 `~/.workbuddy/skills/hardware-copilot/`

或直接运行 `install.ps1`（Windows，可加 `-Target <技能目录>`）/ `install.sh`（macOS/Linux，可把技能目录作为第一个参数），两个 skill 会一起安装。

### Claude Code / 其他 Agent Skills 运行时

把上述部分复制到对应技能目录（如 `~/.claude/skills/hardware-product-development/` 和 `~/.claude/skills/hardware-copilot/`）。运行时读取各自的 `SKILL.md`。

---

## 可执行门禁

```bash
# STL 水密/连通/截面/干涉 + 坏样本反证
python scripts/stl_section_audit.py MiniCam/enclosure/MiniCam_v92_lower.stl \
  --overlap MiniCam/enclosure/MiniCam_v92_upper.stl

# 发布门禁：哈希 + 禁用 token + 位号集合
python scripts/release_gate.py release-manifest.json

# 现场核验骨架（模板，按项目实现各分节）
python scripts/audit_skeleton.py
```

若工作区带 `_aihw` 工程环境，skill 会优先用 `hw doctor/gates/manifest/status/report` 现场跑门禁；
无工具时回退独立脚本，**工具缺失只降低自动化程度，不降低证据标准**。详见
[`references/local-toolchain.md`](references/local-toolchain.md)。

---

## 适用与边界

**适用**：PCB + 固件 + 外壳的一体化硬件产品；设计改版；打样前评审；AI 生成交付物的独立复核。

**不替代**：专业 DFM/DFT 评审、EMC/安规/无线认证、电池运输合规、医疗/车规等功能安全评估。
复杂产品（L2/L3）的 SI 仿真、认证、EMC 实验室结论属于"专业验证"，拿到报告前不得写入"设计闭环"。

**诚实口径**：本仓库能提高"数字阶段确定性缺陷清零"的概率，但不保证首板一次成功；
实物验证仍是独立阶段。MiniCam 至今未贴片、未上电、未试装。

---

---

## 在新机器上重建 AI 硬件开发环境

换电脑不用重新摸索：`env/` 是一份给 Agent 看的环境重建指南加只读体检脚本，`skills/` 说明哪些 skill 随仓库走、哪些按官方来源安装。

| 目录 | 内容 |
|---|---|
| `env/README.md` | 分步安装（运行时 / 嘉立创EDA / KiCad + FreeCAD 便携版 / `_aihw` / ESP-IDF / skills）、每步验证命令、已知坑 |
| `env/machine-baseline.md` | 一台真实机器的实测基线（版本、路径、验证命令），带日期，仅作参考 |
| `env/verify-env.sh` · `env/verify-env.ps1` | 只读体检：打印版本与关键路径，不安装、不启动、不关闭任何程序 |
| `skills/` | 随仓库分发的 `lceda-pro`（嘉立创EDA CLI 流程层）、官方 `easyeda-cli` 的固定版本安装说明、kicad-happy 11 个 skill 的快照（MIT，含上游 LICENSE） |
| `docs/workspace/` | 工作区规约（工具链登记、EDA 政策、六条硬规则）、标准流程、导师指南 |
| `docs/toolchain/` | 工具链安装清单、`_aihw` 部署报告与体检报告 |
| `aihw/` | `_aihw` 的文本部分（`hw.py`、环境脚本、知识库、MCP 模板、项目脚手架），新机器可从仓库重建 |
| `docs/projects/` | 各项目的经验文档（Mark4 / MiniCam2 / spy-cam / pc-performance-cat / xiaozhi-xmini-c3-4g / Xiaoxiaobai 的 md/txt，不含设计文件与订单证据） |
| `docs/research/` | 选型与约束分析笔记、BOM 定稿与引脚映射、LCSC 核查结果 |
| `env/DEPLOY-PROMPT.md` | 一段可直接贴给新机器 Agent 的部署提示词 |

一条命令装三个 skill（`hardware-product-development` + `hardware-copilot` + `lceda-pro`）：

```bash
bash install.sh ~/.qoder-cn/skills
```

---

## 贡献

欢迎 Issue / PR。提交判据时请保持三条：

1. 现场实测，不读历史结果；
2. 期望值来自 datasheet/公式，不写死结论；
3. 配一个坏样本反证。

## 找得到我 / Find me

刘昂（RevolutionLA）—— 做本地优先的 AI 工具、开源硬件和昇腾部署。这个项目在 [GitHub](https://github.com/RevolutionLA-Bot/hardware-product-development) 与 [GitCode](https://gitcode.com/LLLAAAAA/hardware-product-development) 同步维护。

[GitHub 主页](https://github.com/RevolutionLA-Bot) · [GitCode 主页](https://gitcode.com/LLLAAAAA) · [个人站](https://revolutionla-bot.github.io/) · 公众号《理工男的内心骄傲》

有问题请开 Issue；想聊聊合作，欢迎邮件 [liuang0307@foxmail.com](mailto:liuang0307@foxmail.com)。

## 许可证

[MIT](LICENSE)。可自由使用、修改、分发，保留版权与许可声明即可。

## 免责声明

本仓库提供工程方法与一个真实项目的工程档案，不构成对任何具体产品安全性、合规性或可制造性的保证。
硬件打样与量产请结合原厂 datasheet、板厂/贴片厂工艺能力和必要的专业评审。
