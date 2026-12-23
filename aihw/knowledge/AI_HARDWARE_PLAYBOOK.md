# AI 硬件作业手册（AI Hardware Playbook）

> 目标不是“让 AI 画一块板”，而是让 AI 和你一起把产品**收敛到可打样、可复现、可追溯**。
> 本手册配合 `_aihw/bin/hw.py`、`hardware-product-development` skill 和 KiCad/FreeCAD 使用。

---

## 1. 三条底线

1. **数字能定的缺陷，不推到实物。** ERC/DRC、网表、BOM/CPL、Gerber、STL 几何、料号库存，都能在电脑上确定，必须在打样前清零。
2. **生成者不给自己发合格证。** 设计用一个会话，审核用另一个会话/另一个 agent，只认原始产物。
3. **每条结论带证据。** 数值、文件、行号、命令输出；没有证据的 PASS 不算。

---

## 2. 角色

| 角色 | 谁来做 | 职责 |
|---|---|---|
| 产品负责人 | 你 | 定需求、非目标、预算、外观；拍板用户可见参数 |
| 架构/实现 | AI（主会话） | 方案、原理图、PCB、固件、外壳、文档 |
| 审核 | AI（独立会话）或你 | 找缺陷、给严重度、写证据、卡阶段门 |
| 工具执行 | AI + 本机 CLI | kicad-cli、FreeCAD、ESP-IDF、hw.py |

**硬规则**：实现 agent 不能同时担任本轮审核 agent。审核只读，不改设计。

---

## 3. 一个项目的标准循环

```
需求/ICD → 阶段 1 原理图 → 阶段 2 PCB → 阶段 3 制造包 → 阶段 4 外壳 → 阶段 5 实物
             ↑ 每阶段：实现 → 现场门禁 → 独立审核 → 单变量修复 → 回归
```

### 第 0 步：立项

```bash
python _aihw/bin/hw.py new my-next-board --path Projects/my-next-board --git
```

然后填：

- `project.json`：需求（P0/P1）、非目标、接口、电源、决策、风险。
- `docs/ICD.md`：板框、安装、连接器位置/朝向/线序、电源轨、机械边界。
- 冻结后再画图。任何接口变更视为重新开阶段。

### 第 1 步：原理图

- 先查启动（strapping/EN/BOOT/PSRAM/USB）、再查电源预算、最后查信号。
- 每个关键器件锁定**具体 MPN + 原厂 datasheet + 库存快照**。
- 完成后现场跑：

```bash
python _aihw/bin/hw.py gates Projects/my-next-board
```

审核 agent 的任务：按 S0–S3 找问题，每条附文件/行号/页码。

### 第 2 步：PCB

- DRC 0 error / 0 未连接；网表↔PCB 逐节点。
- 关键几何：连接器贴边、插头/卡通道、散热焊盘、固定脚中心距、安装孔。
- 预留测试点（3V3/VBAT/GND/UART/BOOT/EN）、电流跳线、fiducial、烧录口。
- 每轮改板全板重布，重导 Gerber/CPL/BOM。

### 第 3 步：制造包

```bash
python _aihw/bin/hw.py manifest Projects/my-next-board
python _aihw/bin/hw.py gates Projects/my-next-board
```

检查：

- Gerber zip 与现场重导的文件名/内容一致（时间戳归一）。
- 钻孔数一致；BOM/CPL/PCB 位号集合一致。
- 料号官网参数/库存；替代料焊盘；扩展库勾选；极性件方向。

### 第 4 步：外壳

- 只使用**真实件包络**：插头、卡、螺杆、镜头、电池、按键。
- 按行程分段设计：让位段/咬合段/孔底；不要用“通/不通”二元。
- 上限位留单边公差（≥0.2mm），靠压筋不靠硬挤。
- 导出 STL 后跑 `hw gates`（水密、连通、上下壳干涉采样）。
- 再用 `stl_section_audit.py` 对关键孔位做截面探针 + 旧版反证。

### 第 5 步：实物

按顺序，任何一步失败就停：

1. 目检 + 电源对地阻值 + 极性件方向。
2. 限流供电，测各电压轨。
3. 烧录、串口日志、复位原因。
4. LED/按键/USB。
5. 摄像头/存储/充电/电池。
6. 整机录像→保存→回放→关机；拔电恢复。
7. 装壳复测：按键、USB/SD、螺丝咬合、镜头视野。

记录板号、固件版本、每步实测值。

---

## 4. 每次修复的纪律

- **单变量**：一轮只改一类问题。
- **附证据**：改前数值、改后数值、验证命令。
- **配反证**：旧版/坏样本在同一判据下必须 FAIL。
- **派生量重算**：支撑柱高度、顶杆底、开关间隙、孔径、CPL 坐标。
- **停止规则**：修复引入的新缺陷 ≥ 原缺陷，或连续两次补丁产生新 FAIL → 回退到最近通过版本，重做机理分析。
- **文档同步**：代码/几何修了、文档没修 = 未完成。

---

## 5. 高频坑（按域）

### 电气
- LED/外设挂到 strapping 脚。
- PSRAM Octal/Quad 与模组不符。
- EN 没有 RC、复位键接到普通 GPIO。
- 电池经二极管 + LDO，压差吃掉大半容量。
- 充电电流小于系统负载。
- USB-C B6/B7 未短接、CC 未下拉。

### 料号/BOM
- 只看 C 编号，不核对阻值/容值/封装/极性。
- 连接器买成“同名不同封装”。
- 缺货件没在 BOM 阶段替换。
- 采购表指向废版 STL/Gerber。

### PCB/制造
- Gerber/CPL/钻孔是旧版。
- CPL Y 坐标符号错。
- 散热焊盘小于原厂 land pattern。
- 连接器没贴边、插头通道被器件挡。

### 固件
- 引脚映射手抄，和网表不一致。
- 序号扫描在 SD 挂载之前 → 覆盖录像。
- 掉电没回填索引/没 fsync。
- 深睡没 hold LED/使能，漏电。
- sdkconfig 三处不一致。

### 结构
- 用理想占位盒验证“零干涉”。
- 顶杆按旧支撑柱高度算，装壳即压开关。
- 螺柱孔堵死→改全通→丢咬合。
- 限位零公差、只限两侧导致 PCB 漂移。
- 电池没留膨胀余量、被螺丝柱顶住。

### 验证
- 自检脚本读旧 JSON、写死期望值、无条件 PASS。
- 点射线被 STL 内部重复面骗。
- 只比 zip↔目录，不与当前 PCB 现场重导比。
- 把“设计完成”说成“成品可用”。

---

## 6. 每次交付的口径

固定分三栏：

- **设计闭环**：哪些模块已清零，证据是什么。
- **可打样**：可以进入打样验证，列出首件/试装步骤。
- **成品可用**：未贴片/未上电/未试装；列必测项；不承诺一次成功。

---

## 7. 工具地图

| 工具 | 用途 |
|---|---|
| `_aihw/bin/hw.py doctor` | 环境体检 |
| `_aihw/bin/hw.py new` | 新项目脚手架 |
| `_aihw/bin/hw.py gates` | ERC/DRC/Gerber/钻孔/BOM/CPL/STL/发布清单 |
| `_aihw/bin/hw.py manifest` | 发布清单 SHA256 |
| `hardware-product-development` skill | 方法论、审查手册、报告模板 |
| `kicad-happy` skill pack（可选） | 电气深度分析、EMC、SPICE、datasheet、BOM |
| FreeCAD MCP | 外壳/装配交互建模 |
| KiCad MCP（可选） | 让 agent 直接读写 KiCad |

---

## 8. 下一个项目的最短路径

```bash
python _aihw/bin/hw.py new my-board --path Projects/my-board --git
# 填 project.json / docs/ICD.md
# 画原理图 → hw gates → 独立审核
# 画 PCB → hw gates → 独立审核
# 出 Gerber/BOM/CPL → hw manifest → hw gates
# 建外壳 → hw gates → 截面探针
# 打样 → 首件记录 → 装壳 → 复盘
```

一句话：**先把“怎么证明它对”设计好，再让 AI 开始做。**