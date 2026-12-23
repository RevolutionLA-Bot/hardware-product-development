# Mark4（代号）

细长遥控器造型的手持音视频记录器。立创EDA 专业版为设计事实源；数据手册、门禁报告、评审记录都在本目录内。

- **当前版本**：v0.7-v6.3 + 更名整理（2026-12-19）；发布清单 rev `20261219-mark4`
- **门禁**：`python -X utf8 ../../_aihw/bin/hw.py gates .` → 11/11 非失败、0 FAIL（发布门禁 23/23）
- **状态**：设计/制造文件/外壳 v6/固件全部完成；**尚未下单、未打印、未到货 DVT**

---

## 一、先看这些（按用途）

| 你要做什么 | 看这个文件 |
|---|---|
| **去嘉立创下单** | [`output/README.md`](output/README.md) —— 唯一的下单操作指引（白名单、工艺选项、核对项、红线） |
| PCB 打样上传件 | [`output/fab/mark4-final.zip`](output/fab/mark4-final.zip)（Gerber + 钻孔，10 文件白名单） |
| SMT 贴片上传件 | [`output/fab/mark4-smt-bom.csv`](output/fab/mark4-smt-bom.csv)（30 行 / 57 位号）+ [`output/fab/mark4-pos-mm.csv`](output/fab/mark4-pos-mm.csv)（毫米制坐标） |
| 采购总表（含自购件） | [`docs/BOM_v5.csv`](docs/BOM_v5.csv) |
| 3D 打印（试装件） | [`enclosure/mark4-base-v6.stl`](enclosure/mark4-base-v6.stl)、[`mark4-lid-v6.stl`](enclosure/mark4-lid-v6.stl)（SW 转 180° 后推柄直接伸出侧窗，无需拨杆帽；装配前剪 SW1 定位柱） |
| 外观/结构图 | [`output/verify/v6-hero.png`](output/verify/v6-hero.png) · `v6-front/side/open/exploded.png` |
| 电路板 3D 模型 | [`output/3d/mark4-pcb-3d-v7-parts.step`](output/3d/mark4-pcb-3d-v7-parts.step) |
| 固件 | [`firmware/mark4/dist/mark4.ino.bin`](firmware/mark4/dist/mark4.ino.bin)（1,091,408 B，sha `7d3c036d829a`，未上真机） |
| 接口契约 / 引脚表 | [`docs/ICD.md`](docs/ICD.md)（含 §3A 摄像头 24P 线序采购规格） |
| 首件到货验证清单 | [`docs/DVT-CHECKLIST.md`](docs/DVT-CHECKLIST.md)（A–F 共 40+ 项） |
| 验证记录 | [`docs/VERIFICATION.md`](docs/VERIFICATION.md)（§1–§18） |
| 评审与整改 | [`docs/review/`](docs/review/)（8 轮独立评审 + 回复表） |
| 决策 / 风险 / 需求 | [`docs/decisions.md`](docs/decisions.md)、[`docs/risks.md`](docs/risks.md)、[`docs/requirements.md`](docs/requirements.md) |
| 发布清单 / 门禁 | [`audit/manifests/release-manifest.json`](audit/manifests/release-manifest.json)、[`audit/reports/`](audit/reports/) |
| 跨会话状态 | [`STATE.md`](STATE.md)、[`project.json`](project.json) |

## 二、目录地图

```
Mark4/
├── README.md               ← 本文件（项目总览与入口）
├── STATE.md                ← 跨会话工作日志（最近在最后）
├── project.json            ← 需求/接口/发布路径的单一事实源
├── output/                 ← 【交付物】
│   ├── README.md           ←   下单指引（唯一操作手册）
│   ├── fab/                ←   嘉立创产线文件：mark4-final.zip、mark4-smt-bom.csv、mark4-pos-mm.csv、mark4-net.net、mark4-bom.csv、mark4-pos.csv、verify/
│   ├── 3d/                 ←   mark4-pcb-3d-v7-parts.step（真实板 3D 模型）
│   └── verify/             ←   铜层目检图 + v6 外壳渲染图（hero/front/side/open/exploded）
├── enclosure/              ← 【外壳 v6】mark4-{base,lid}-v6.stl/.step、check-v6.json、README.md（旧拨杆帽已废，归档 work/superseded/enclosure-v6-lever-caps/）
├── firmware/
│   ├── build/              ←   门禁读取的发布二进制（mark4.ino.*.bin）
│   └── mark4/              ←   固件源码（mark4.ino 等）、dist/ 编译产物、README.md（编译/烧录/调试）
├── design/lceda/mark4/     ← 立创EDA 工程（唯一事实源）：mark4.eprj3 + sch/ + pcb/
├── docs/                   ← ICD、需求、决策、风险、VERIFICATION、DVT 清单、BOM_v5、netlist_v4、review/（评审）
├── scripts/                ← 项目校验脚本（check_fab / check_connectors / check_assembly / assert_power / check_pinmap / make_manifest / make_release / fix_outline_cutouts / render_gerber）
├── datasheets/             ← 器件规格书 PDF（J1/J4/SW/芯片等）
├── audit/                  ← manifests/release-manifest.json、reports/gates-latest.json + 最新门禁报告
├── fab/                    ← 旧的预留目录（只有 README，可忽略）
└── work/                   ← 工具与存档
    ├── enclosure/          ←   v6 外壳生成/检查/渲染脚本（build_v6.py、check_v6.py、render_v6*.py 等）
    └── archive/            ←   【历史与过程文件，归档勿删】
        ├── pcb-route-scripts/   自动布线/布线/布局脚本（pcb_*.js 等）
        ├── sch-scripts/         原理图修订脚本（sch_*.js）
        ├── r6-r8-scripts/       rev6 布线修复脚本（r6_*/r7_*/r8_*.js）
        ├── reviews/             各轮评审过程的中间产物
        ├── fab-check/           制造包核对的原始解压/对比件（rev2/rev5/rev6）
        ├── old-3d/              旧版 PCB 3D 模型（v1–v7 work 副本）
        ├── old-enclosure-v5/    旧外壳 v5/v5.1/v5.3/v5.4 文件与旧版 BOM/README 存档
        ├── enclosure-old/       旧外壳生成/检查脚本及 v1/v2 规格说明
        ├── docs-old/            旧版 BOM_v1–v4、netlist_v1–v3、旧 fab BOM
        └── gate-reports/        历史门禁报告（最新一份留在 audit/reports/）
```

## 三、阶段门与约定

| 阶段 | 产物 | 放行条件 |
|---|---|---|
| 0 需求与契约 | `project.json`、`docs/ICD.md` | 需求/非目标/接口/电源/机械边界冻结 |
| 1 原理图 | `design/lceda/mark4/mark4.eprj3`（立创EDA 事实源） | 编辑器设计检查 0 错；网表逐节点（`docs/netlist_v4.csv`） |
| 2 PCB | 同上工程内 PCB1；制造包在 `output/fab/` | 编辑器 DRC 0 错/0 未连；独立脚本核对；连接器方向人工目检 |
| 3 制造包 | `output/fab/` + `output/README.md` | Gerber 现场重导一致；BOM/CPL/PCB 位号一致；料号在库；评审签字 |
| 4 外壳 | `enclosure/` | 真实包络零干涉；水密单连通；螺丝咬合/按键行程；评审签字 |
| 5 实物 | `docs/DVT-CHECKLIST.md`、`audit/reports/` | 首件上电、试装、充电/录像/录音等实测记录 |

- `project.json` 是需求与接口的单一事实源；文档数字从它派生。
- 不手改生成文件；改生成器或源文件后重跑门禁。
- 每个修复配一条可证伪断言；每个版本生成发布清单。
- 交付口径分三栏：设计闭环 / 可打样 / 成品可用。

## 四、常用命令

```bash
# 环境体检
python -X utf8 ../../_aihw/bin/hw.py doctor
# 跑门禁（ERC/DRC/Gerber/钻孔/BOM/CPL/STL/发布清单）
python -X utf8 ../../_aihw/bin/hw.py gates .
# 生成发布清单（改版本号）
python -X utf8 scripts/make_manifest.py 20261219-mark4
# 外壳 v6 重新生成 + 检查（FreeCADCmd）
"../../_toolchain/tools/FreeCAD-1.1.4/FreeCAD_1.1.4-Windows-x86_64-py311/FreeCADCmd.exe" work/enclosure/build_v6.py
"../../_toolchain/tools/FreeCAD-1.1.4/FreeCAD_1.1.4-Windows-x86_64-py311/FreeCADCmd.exe" work/enclosure/check_v6.py
# 固件编译（输出到 firmware/mark4/dist，再把 3 个 bin 拷到 firmware/build）
"C:/Users/LA-GPT/AppData/Local/Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe" compile \
  --fqbn "esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc,CPUFreq=240,FlashMode=qio,DebugLevel=none,LoopCore=1,EventsCore=1,EraseFlash=none" \
  --libraries firmware/mark4/libraries --output-dir firmware/mark4/dist firmware/mark4
```

## 五、命名说明（2026-12-19）

- 项目代号改为 **Mark4**；产线文件名统一为 `mark4-*`（Gerber zip / BOM / 坐标 / 外壳 STL / 固件），嘉立创侧看不到旧代号。
- 立创EDA 工程、固件工程、文档与脚本已同步改名；`docs/review/` 下历史评审报告保留原文（历史记录）。
- 架构性内部名称（如原理图网络名 `CAM_*`、固件宏 `CAM_PIN_*`）未改——它们只在设计源与代码里，不进嘉立创产线文件。
