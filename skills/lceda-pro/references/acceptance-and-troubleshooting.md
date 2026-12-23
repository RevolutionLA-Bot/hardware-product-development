# 验收、已知限制与提示词模板

来源：立创开源硬件平台教程《用 AI 调用嘉立创EDA专业版 CLI 设计 PCB》（oshwhub.com/article/article_lbarnkya）、
官方《For AI: EasyEDA Pro Command-Line Client》（prodocs.lceda.cn/storage/texts/api/guide/cli-for-ai.md）、
参考仓库 github.com/easyeda/using-easyeda-cli-to-design-pcb-with-ai，以及本机 4.1.126 / 4.1.128 实测。

## 1. 验收检查清单

| 检查项 | 验收要求 |
| --- | --- |
| DRC | 打开 PCB 跑一遍设计规则检查，**0 个 error**。注意 `strict=true` 的布尔门禁把 warning 也算不通过（典型：刻意悬空的引脚 `CHECKFLOATPIN`，零 error 也会返回 `false`），要区分 error / warning 就取详细模式按 `type` 过滤 |
| 叠层 | 与需求一致（参考工程：L1 信号 / In1 GND / In2 5V / L4 信号） |
| 外形 | 与需求一致（参考工程：3800 × 1950 mil = 96.5 × 49.5 mm） |
| BOM | 每颗料都有立创编号，且嘉立创贴片库有货；BOM 行数可能多于器件数（多出来的是只放在 PCB 上的件，如二维码 U6） |
| 导出 | Gerber（通常是压缩包）、BOM（CSV/XLSX）、坐标文件都要存在且非空 |
| 原理图 | 需求里的器件一颗不少（参考工程：256 颗 LED、两颗 HT16K33A、CH32V203C8T6、12 MHz 晶振、USB-C、保险丝、ME6211、LSM6DS3TR-C、三个按键、1×4 SWD 排针） |
| 网表 | **人工核对**连接是否正确 |

和参考工程对照：把 `sch/`、`pcb/`、`panel/` 和 `.eprj3` 放在一起（它是文件夹工程），在嘉立创EDA专业版里“文件 → 打开”选中 `.eprj3`，
对比原理图模块、叠层、外形、器件表和网表。**器件位置、走线、BOM 有差别是正常的**——Agent 每次走法不完全一样，以 DRC 清零和 BOM 有货为准。

交付前再自问三句：产物路径都报了吗？DRC 是我真跑出来的 0，还是我“认为”会是 0？网表有没有人看过？

## 2. 已知限制（如实告诉用户，不要含糊）

- **AI 生成的原理图需要人工检查。** 每次生成的网表和 BOM 都可能不一样。
- **CLI 没有专门的 SPICE 仿真命令。** 教程这句话成立，但要说准确：API 里存在 `SCH_SimulationEngine.pushData`、`SCH_ManufactureData.getSimulationNetlistFile`、`LIB_SimulationModel` 与 SPICE/动态引擎事件枚举（本机 `doc api` 实测），官方另有 `easyeda-simulation-engine`（NGspice + SimulIDE）与多个仿真扩展。**能否靠 invoke 端到端跑仿真未实测**，需要时现场验证并如实说明。
- **嘉立创EDA 不支持 PCB 电磁/热仿真。** 官方有 `eext-kipi-power-integrity` 扩展（基于 KiPI 做 DC 压降、电流密度、过孔电流、温度、AC PDN 阻抗与耦合噪声），要这类分析先查它；其它情况导出设计用外部工具。
- **演示视频里的仿真不是 CLI 自动完成的**，是手动操作 + KiPI 的效果，别把它当成 CLI 能力。
- **PCB 3D 光追渲染要手动打开**，CLI 出不了光追图。
- 器件搜索是模糊的，社区伪编号和近似件会混进来。
- 下单 API 静默生成真实订单数据；`place*Order` 是 beta、交互式、参数预留，不要用。

## 3. 常见问题

| 现象 | 处理 |
| --- | --- |
| `lceda-pro: command not found` | 用完整路径或重开终端；确认装的是**专业版桌面客户端**（只有它带 CLI） |
| `doctor` 返回 `connected:false` | 打开嘉立创EDA，或运行 `lceda-pro open` |
| `doctor` 返回 `versionMatch:false` | 重启编辑器；持续则升级客户端 |
| Agent 找不到器件 | 检查网络与器件库（半离线下系统库查询走线上） |
| DRC 不是 0 | 让 Agent 修完违规项再重跑 DRC，不许“下次再说” |
| `invoke` 返回 `ok:true` 但结果缺失 | `ok` 只表示代码跑了；看 `value`、核对 session id、确认工程/文档已打开 |
| 写文件被拒或看不见 | 路径在白名单外；查 `SYS_FileSystem.getProjectsPaths()`，写到 `projects/<工程>/` 下 |
| 导出返回 `false` | 同名文件已存在（不覆盖）；先 `deleteFileInFileSystem` 或换新目录 |
| `--code` 在 spawn 阶段报 `ENAMETOOLONG` | 源码超命令行上限，改 `--code-file` |
| `invoke` 超时 | 抬 `--timeout`（上限 86400000 ms）并拆小批次；代码可能仍在运行 |
| 文件格式字段与示例不符 | 文档/示例可能滞后，用本机 `doc format --class-name <类型>` 重查 |
| `--help` 输出与文档不一致 | 相信本机 `--help`（它会打印实际产品与版本） |
| AI 会话卡住 | 发送“继续”；不行就关闭会话再打开 |
| 路径乱码或写入失败 | 把工程移到短的纯英文路径，不要有空格 |
| PowerShell 抓不到输出 | 用 bash；或 `| Out-String` / `Start-Process -Wait -RedirectStandardOutput` |

## 4. 环境与成本提醒

- 客户端：嘉立创EDA专业版桌面客户端 4.1.70 及以上（CLI 内置，默认半离线，无需登录）。下载地址 lceda.cn/page/download。
- 系统：Windows 10（19041+）/ 11、macOS 或 Linux；内存 8 GB 以上（建议 16 GB）。
- 需要能访问嘉立创器件库的网络（Agent 要查立创编号）。
- 完整复刻一次是很长的 Agent 任务，token 消耗不小。预算紧张就把**原理图和 PCB 分两步做**，中间检查后再继续。
- 模型能力直接决定生成质量；越强的模型准确性和效果越好。
- API Key 只放环境变量或工具自己的凭据存储，不写进提示词、工程文件、README 或 git 提交。

## 5. 操作流程（给人看）

1. 手动建一个**纯英文短路径**的空目录（不要中文和空格），把 Agent 的工作目录设到它；询问是否信任目录时选“是”。
2. 先发**准备提示词**（见下）。
3. 它问工程名时，给一个短的纯英文名，例如 `prompt-badge`。
4. 再发**设计提示词**（见下）。
5. Agent 执行命令、写文件前会请求确认，**逐条看过再批准**；不要在有重要数据的机器上开“跳过所有权限”。
6. Agent 工作期间嘉立创EDA窗口开不开都可以；生成后可以让 Agent 用 CLI 打开工程，也可以自己双击 `.eprj3`。
7. **不要重命名或移动工程目录，也不要手动改工程文件**——文件夹工程和编辑器是双向同步的。
8. Agent 提问时按提示词里的要求回答；意外停下时让它继续。

一次典型流程：检查 CLI → 新建/打开工程 → 原理图设计 → PCB 布局布线 → DRC 清零 → 导出 Gerber/BOM/坐标 → PCB 下单。

## 6. 提示词模板

### 6.1 准备提示词（第一步）

```
请协助我通过嘉立创EDA专业版客户端的命令行（lceda-pro）完成设计任务，要求如下：
1. 严格遵循 https://prodocs.lceda.cn/storage/texts/api/guide/cli-for-ai.md 中的步骤执行；
2. 动手前先通过 lceda-pro doctor 确认端点连接状态，并向我确认工程名称等信息；
3. 关键命令执行后需检查返回值的 ok 字段与磁盘产物；
完成后汇报工程目录、导出产物路径与会话关闭情况。
```

### 6.2 设计提示词（第二步，按自己的板子改）

教程原例（32×8 LED 徽章）：

```
用嘉立创EDA专业版的命令行 lceda-pro，从零做一块「提示符徽章」：
1. 32×8 红色 LED 点阵（0402，256 颗），两颗 HT16K33A 各管半屏，各走一路 I²C，上拉接 5V
2. 主控 CH32V203C8T6 + 12 MHz 晶振；USB-C 供电兼通信，0.75 A 自恢复保险丝，ME6211 出 3V3
3. LSM6DS3TR-C 六轴 IMU 走 SPI；RESET、BOOT、MODE 三个按键；1×4 SWD 排针
4. 四层板 96.5 × 49.5 mm：L1 信号 / In1 GND / In2 5V / L4 信号
5. 每颗料都要有立创编号，选嘉立创贴片库有货的
6. 大体流程：工程创建 → 原理图创建 → 器件选型 → 原理图布局布线 → PCB 创建 → 导入变更 →
   PCB 布局布线 → DRC 清零 → 导出 Gerber、BOM、坐标文件 → PCB 下单
```

通用骨架（把 1–4 换成自己的需求）：

```
用嘉立创EDA专业版的命令行 lceda-pro，从零做一块 <板名>：
1. <主控 / 供电 / 接口 / 传感器等电路要求>
2. <交互与调试接口>
3. <层数、板框尺寸、叠层>
4. 每颗料都要有立创编号，选嘉立创贴片库有货的
5. 大体流程：工程创建 → 原理图创建 → 器件选型 → 原理图布局布线 → PCB 创建 → 导入变更 →
   PCB 布局布线 → DRC 清零 → 导出 Gerber、BOM、坐标文件 → <交付 / PCB 下单>
补充要求：器件选型表先给我确认再画图；原理图完成后先导出网表并停下等我核对；DRC 未清零不要声称完成；
下单链接只返回给我，不要替我打开页面。
```

## 7. 参考工程与延伸

- 参考工程：`board/rev3-4layer/`（四层、可直接下单）。参数：294 个器件；BOM 导出 295 行（多出的是只放在 PCB 上的 U6 二维码）；
  叠层 L1 / In1 GND / In2 5V / L4；外形 3800 × 1950 mil。
- 演示视频：《这块板，没有人碰过鼠标》（B 站 BV1ihk6zaEys）。
- 宣发片制作流程：`video-prompt.md` / `video-prompt-en.md`（分镜 → 真实 CLI 实操 → 画面采集 → Remotion 合成 → 配乐 → 渲染）。
- 官方 CLI for AI 文档：https://prodocs.lceda.cn/storage/texts/api/guide/cli-for-ai.md
- 官方 API 参考：https://prodocs.easyeda.com/en/api/reference/pro-api.html
