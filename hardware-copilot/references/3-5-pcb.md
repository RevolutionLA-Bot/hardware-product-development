# 阶段 3-5：原理图 → 布局 → 布线（KiCad）

这三个阶段是工程核心。用户看不懂原理图和 PCB，所以**你替他守门**：每一关都有你自己必须跑完的审查清单，然后只把用户能判断的东西（图、数字、选择题）给他。方法论细节用 `kicad-easyeda-pcb` skill（读它的 `references/design-and-layout.md`、`routing-and-copper.md`），本文只写本 skill 的接口和审查清单。

## 元件库五步链（每个元件都必须走；2026-12-05 固化）

背景：spy-cam 曾用"近似封装"去配料号，被嘉立创 SMT 工程师退回（J2 板上是 Molex 焊盘却选了 TF-01A，J3/SW1 同类问题）。凡是 KiCad 标准库里没有的具体型号（模组、连接器、开关、卡座），一律按这五步走：

1. **定料号**：选型时就定死 C 编号，确认基础库/扩展库与库存；禁止"先画封装再找料"。
2. **取官方数据**：用 C 编号从嘉立创 EDA 元件 API（`https://easyeda.com/api/products/<C编号>/components?version=6.5.42`，`packageDetail.dataStr.shape` 里的 `PAD~` 行，单位 0.254mm）或直接用 `easyeda2kicad` 取符号+封装+3D。禁止凭照片或"尺寸接近"手画。
3. **转换**：`python -m easyeda2kicad --lcsc_id Cxxxxx --full --output <项目>/libs/`（生成 `.kicad_sym` + `.pretty/*.kicad_mod` + `.3dshapes/*.step|.wrl`，料号写进字段）。
4. **登记与关联**：`libs/` 放进项目并在 KiCad 登记符号库/封装库；原理图符号的 Footprint 字段填转换出的封装名，LCSC 字段填 C 编号。
5. **上板前核对**：封装 0° 方向、焊盘尺寸/间距、1 脚位置与官方图一致；BOM/坐标/位号三者一致；对不上宁可换料或不贴，不带病下单。

两条判据：

- ERC/DRC 报"在库中找不到封装"是**链接警告**（自建封装没登记或名字不符），登记项目库即可；不影响已画进板子的数据。
- 各家库的 0° 约定不同；有方向元件在 SMT 下单时仍要逐件核对预览，拿不准就买工程师方向确认。

## 阶段 3：原理图

### 怎么做

1. 建工程：`mcp__kicad__create_kicad_project`（在 `projects/<name>/`）。
2. 放元件：`mcp__kicad__add_component_from_library`（KiCad 自带库），或 `search_parts_registry` / `download_registry_part`（PartReel 零件库，21,000+ 验证过的零件）。模组、USB-C、按键、LED、电容电阻都在 KiCad 库里有。
3. 连线：`add_wire` / `add_label`。用网络标签（label）而不是拉长线，图面干净。
4. 给每个符号填 LCSC 属性（BOM 导出要用）。
5. 跑 ERC：`mcp__kicad__run_erc` 或 `kicad-cli sch erc`。

### 你必须自己跑的审查（用户看不懂，这是你替他守的门）

- [ ] **主控逐脚核对**：每个用到的 GPIO 对照 datasheet 引脚表。
  - ESP32-C3：GPIO0/1 被模组内部 32k 晶振占（模组版通常引出但别用）；GPIO2/8/9 是 strapping 脚，上电时电平决定启动模式——GPIO9 必须下拉（或留 BOOT 按键），GPIO2/8 要上拉或悬空；GPIO11 是 VDD_SPI 别碰；GPIO12-17 是 Flash 别碰。可用：GPIO3/4/5/6/7/10（+ 18/19 USB）。
  - ESP32-S3：strapping 脚 GPIO0/3/45/46；GPIO19/20 USB；GPIO26-32 Flash/PSRAM 别碰；GPIO33-37 可能被 octal PSRAM 占。
  - 深睡唤醒脚有限（C3 只能 GPIO0-5），按键要能唤醒就放这几个。
  - 用 `mcp__kicad__analyze_pin_functions` / `detect_pin_conflicts` 辅助。
- [ ] **电源链**：USB 5V → LDO IN，LDO OUT = 3.3V → 所有 IC 的 VCC。每个 IC 都有 GND。LDO 输入输出各一个电容（1-10µF + 100nF）。
- [ ] **去耦**：每个 IC 电源脚旁 100nF。
- [ ] **I2C**：SDA/SCL 各一个 4.7kΩ 上拉到 3.3V（很多传感器模块自带，裸芯片要加）。
- [ ] **复位**：EN 脚 10kΩ 上拉 + 100nF 到地（模组通常自带）。
- [ ] **LED**：每个 LED 串 1kΩ（3.3V 约 1.3mA，够亮；要更亮用 470Ω）。
- [ ] **按键**：一端 GPIO 一端 GND，内部上拉，并联 100nF 去抖（可选）。
- [ ] **USB-C 母座**：CC1/CC2 各 5.1kΩ 下拉（否则电脑不给电），VBUS → LDO，GND 接地。D+/D- 悬空（不用数据）或接模组 USB 脚。
- [ ] **所有元件有 LCSC 料号**，没有就换。
- [ ] 每个符号的封装字段按"元件库五步链"来自官方数据；ERC 报"找不到封装"必须处理（登记项目库或换料），不能放着不管。
- [ ] ERC = 0 错误。警告逐条看，有些是误报（比如"电源输入未驱动"）。

### 给用户看

```
## 原理图完成

**结论**：电源、主控、按键、LED、传感器全部连好，ERC 0 错误。

**改了什么**：（相对上一版，第一版写"从零画"）

**验证**：ERC 0 错误 / 3 警告（都是"电源脚未标记"的误报，已确认）/ 引脚表逐脚对过 datasheet

**图**：[原理图 PNG]  ——这是"电线走向图"，每个方框是一个元件，线是"谁连谁"。你不用看懂细节。

**引脚分配表**（你可以拿 datasheet 的引脚表对）：
| GPIO | 用途 | 约束 |
|---|---|---|
| GPIO4 | 主键 | 可深睡唤醒 |
| GPIO5 | VBUS 检测 | 可深睡唤醒 |
| GPIO8 | WS2812 | strapping，已上拉 |
| GPIO9 | BOOT | strapping，已下拉 |
...

**器件清单**：
| 编号 | 器件 | 干什么 | LCSC | 单价 |
|---|---|---|---|---|
| U1 | ESP32-C3 模组 | 小电脑 | C701342 | ¥8.5 |
| U2 | RT9080 | 5V→3.3V 变压器 | C ...) | ¥0.3 |
...

<details>技术细节：……</details>

**下一步**：确认后开始 PCB 布局。或者你想改什么？
```

## 阶段 4：PCB 布局

### 怎么做

1. 从原理图更新到 PCB：`mcp__kicad__setup_pcb_layout`，板框 = 阶段 2 定的尺寸（`Edge.Cuts` 层画矩形，圆角用 Arc）。
2. 摆放：按功能分区（电源 / 主控 / 接口 / 传感器），遵守 `kicad-easyeda-pcb` 的 `design-and-layout.md`。
3. 导出 3D：`kicad-cli pcb render --side top` 或 `export_pcb_3d`；导出 STEP 给外壳用：`kicad-cli pcb export step`。
4. 外壳干涉检查：把 STEP 导入 FreeCAD，和外壳 v1 做 `common()`，体积 > 0 就是干涉。

### 你能判断的布局直觉（用户看不懂，但你能）

- [ ] 接口靠板边朝外：USB 口前端齐平或凸出板边 0.5mm，开口朝壳外
- [ ] 天线区伸出板边，下方和附近无铜（ESP32 模组天线端）——模组放板边，天线朝外
- [ ] 晶振（模组内置的不用管）贴近主控，下面不走线
- [ ] 电源部分（LDO、电容）和射频/天线分开
- [ ] 按键位置和外壳开孔对齐
- [ ] 元件不重叠、不在板边 1mm 内、丝印不压焊盘
- [ ] 板子能放进外壳（干涉检查）

### 给用户看

- **3D 渲染图**（最重要）——"这是板子做出来长什么样，你看 USB 口是不是朝外、按键位置对不对"
- **俯视示意图**，中文标注："这块是电脑（主控）/ 这块是电源 / 这是 USB 口 / 这是天线，别挡着它"
- 干涉检查结果："板子放进外壳，没有碰撞"

## 阶段 5：布线

### 怎么做

1. 分析：`plan-pcb-routing` skill（识别差分对、电源网、扇出）。
2. 自动布线：`cd tools/KiCadRoutingTools && python -X utf8 py_router/autoroute.py in.kicad_pcb out.kicad_pcb`。先用 `--dry-run` 看计划。
3. **必须**用 KiCad 本体复查：`mcp__kicad__run_drc` 或 `kicad-cli pcb drc`。krt 自己的 DRC 看不见封装里无网络属性的铜，部署当天实测漏了 14 个错。
4. 有错就修：krt 重跑 / `route.py --nets` 只重布几根 / 用 pcbnew 手动调。用 `review-routed-board` skill 做 QA。
5. 铺铜：GND 铺满两层，`kicad-cli pcb drc --refill-zones` 后再查一次。

### 抽卡规则

- DRC 有错 → 先看是什么错：短路/间距 → 重跑或手调；未连接 → 重跑或手布
- 天线附近绕线、差分对没耦合 → 让 krt 改或手动
- 跑 3 次还不满意 → 停下来，换布局或手动布关键线，告诉用户"自动布线搞不定这几根，我手动调"
- **永远以 KiCad DRC 为准**，krt 的 check_drc 只作参考

### 给用户看

- 布线后的板子图
- **验证数字**："KiCad DRC：0 错误，X 警告（丝印压焊盘，不影响功能）"
- 手动改了哪里、为什么

**下一步**：确认后导出制造文件。
