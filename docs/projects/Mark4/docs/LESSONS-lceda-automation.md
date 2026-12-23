# 嘉立创EDA专业版 自动化操作经验（Mark4 实践，2026-12-13）

> 给后续继续用程序操作嘉立创EDA 的人或 AI 看。版本：嘉立创EDA专业版 4.1.126。

## 连接与会话

- 通过 `lceda` MCP 的 `lceda-pro help / discover / call` 使用；`call` 的参数是 `{path, input}`。
- 打开工程：`open`，参数 `path`（.eprj3 文件）、`headless`。返回 `sessionId`，后续 `invoke` 都要带它。
- 运行代码：`invoke`，参数 `session`、`code`（或 `codeFile`）、`timeout`。代码是 async 函数体，返回值原样返回。
- 工程标识：`eda.dmt_Project.getCurrentProjectInfo()` 可取工程 uuid、原理图名、页名。Mark4 的值：工程 `fd036a52d06b95fff15a55a437debd2c7eb2eff902b9edf6746b301a02962628`，原理图 `Schematic1_1`，页 `P1`（页 uuid `aaa5fea3aa445ae5`），PCB uuid `344db6b5d0ff0631`。
- 网表、设计检查、渲染等接口只对“已打开并激活的文档”有效：先 `eda.dmt_EditorControl.openDocument(uuid)` 再 `waitForDocumentReady(uuid)`。

## 画原理图

- 放置器件：`eda.sch_SourcePrimitiveComponent.add({projectId, schematicName, pageName, libraryUuid, name, x, y, designator, properties})`。
- 找器件：`eda.lib_Symbol.search(关键字)`，结果里的 `name` 多数不带料号后缀，要用型号名匹配。
- **`x`、`y` 是器件锚点，不是图形中心。** 按固定间距摆放会让图符互相重叠，导致连线错位。正确做法：读回图形外框，按外框尺寸排布。
- 读引脚位置：`eda.sch_SourcePin.getGeometry`，返回每个引脚的坐标、所在边、引脚名和编号。
- 连线：`eda.sch_SourcePrimitiveWire.add({..., line:[[x1,y1],[x2,y2]]})`，只能横平竖直。
- 网络标签：`eda.sch_SourcePrimitiveAttribute.addNetLabel({..., net, x, y})`。
- **网络标签必须在导线画好之后再挂**，先挂后画不会连通，文件检查会报“标签没有挂在导线上”。
- 上下排列的两个引脚，引线不要简单地向上下各伸一半，会在中间相碰造成短路。应画成“先短竖线、再横线”的折线，并长短交错。
- 导出网表：`eda.sch_ManufactureData.getNetlistFile('名称', 'Protel2')`，返回文件对象，用 `await f.text()` 读内容。网络段格式是：`(` 换行 网络名 换行 若干行 `位号-引脚 引脚名 ...` 换行 `)`。
- **核对连接关系的方法**：把导出的网表与设计连接表逐脚比对。这是唯一可靠的核对手段；器件查询接口不返回引脚上的网络名。
- 设计检查：`eda.sch_Drc.check(true, false, true)` 返回违规列表。
- 文件完整性检查（命令行）：`lceda-pro format validate --file <文件>`。
- 改图纸大小：`eda.dmt_Schematic.modifySchematicPageTitleBlock(true, {Size:{showTitle:false, showValue:false, value:'A2'}})`。
- 接地符号：`eda.sch_SourcePrimitiveComponent.addNetFlag({..., type:'Power', net:'GND', x, y})`，类型名首字母大写。

## 画电路板

- 从原理图导入零件：`eda.pcb_Document.importChanges(原理图uuid, true)`。**第一个参数是原理图 uuid，第二个才是“跳过确认框”**；把 `true` 传成第一个参数会弹出确认框，表现为“返回成功但没有零件”。
- 放置与读取：`eda.pcb_PrimitiveComponent.modify(id, {x, y, rotation})`；`getAll()`、`getAllPinsByPrimitiveId(id)` 可读每个焊盘的坐标和网络。坐标单位是 mil。
- 板框：必须用折线接口 `eda.pcb_PrimitivePolyline.create('', 11, 多边形, 线宽, false)`，多边形用 `eda.pcb_MathPolygon.createPolygon([x,y,'L',...])` 构造。
- 安装孔、走线孔：`eda.pcb_PrimitivePad.create(12, 编号, x, y, 0, ['ELLIPSE', w, h], '', ['ROUND', 孔径], 0, 0, 0, 是否金属化, 0)`。方孔和长圆孔在这个版本会报错，用圆孔。
- 保存到磁盘（不弹窗）：`eda.sys_FileSystem.saveFileToFileSystem(完整文件路径, 文件对象, 文件名)`。路径以反斜杠结尾会被当成目录。
- 导出三维模型：`eda.pcb_ManufactureData.get3DFile()`。

## 布线

- 嘉立创EDA 自带的自动布线（`eda.pcb_Document.autoRouting()`）在后台运行 15 分钟以上没有产出，不要依赖。
- 可行流程：导出布线文件 `eda.pcb_ManufactureData.getDsnFile()` → 用 Freerouting 布线 → `eda.pcb_Document.importAutoRouteSesFile(文件对象)` 导回。
- Freerouting 已部署在 `_toolchain/tools/autoroute/`（需要 Java 25，同目录下）。命令：`java -jar freerouting.jar -de 输入.dsn -do 输出.ses -mp 60`，耗时约 20–40 分钟。
- **导出布线文件前先清空板上走线**（`eda.pcb_Document.clearRouting()`），否则布线工具会在旧走线上续布，结果不完整。
- 布线间距由设计文件里的 `clearance` 决定，可用文本替换调整。0.15 mm 能全部布通；0.19 mm 会有网络布不通。
- 布线工具不知道某些东西需要避让：板边、非金属化孔、连接器外壳的长孔。做法：导出前临时把板框内缩、给孔加铜环、在长孔处放临时遮挡焊盘，布线导回后再还原（见 `work/pcb_restore_after_route.js`）。
- 设计检查：`eda.pcb_Drc.check(true, false, true)`，返回按类别分组的结果，每条带实际距离和要求值。
- 修改器件位置后要等几秒再跑设计检查，否则结果可能是移动前的。

## 通用

- 接口参数名经常和直觉不同，出错时先看报错信息，通常会直接说出需要哪个参数或合法取值。
- 截屏在这个环境下得到的是全白，不能靠截图确认画面。

## DRC 数值单位（2026-12-15 实测）

- 设计检查返回的 `minDistance` / `clearance` / `explanation.param` 里的数字，单位是 **0.254 mm（10 mil）**，不是 mil 也不是 mm。例：`clearance: 0.40157` = 4 mil（0.102 mm）；`0.6929` = 6.9 mil（0.176 mm）。
- 当前工程用的是编辑器自带规则集 “JLCPCB Capability(Two Layers Board)”：线到线 0.102 mm、线到焊盘 0.152 mm、过孔 0.152 mm、孔到铜 0.176 mm——即嘉立创两层板标准工艺，**不需要再手工下调**。看到“差一点点”的报错时，按 0.254 mm 换算后再判断真实差距。
- 位置字段 `errData.position` 的数值 ×10 = mil。
- USB-C（TYPE-C 16P QTWT）封装自带两个 Ø0.6 mm 定位柱孔，在封装里以“多层填充（FILL, layerId 12）”表示，设计检查视为槽孔；**它们会出现在板框文件里（真实切割）**，走线必须离孔心 ≥ 28.6 mil（孔径 11.8 + 间距 11.8 + 半线宽）。钻孔文件里不出现，不要以为不存在。
- 自动布线器不遵守禁布区；禁布框会被它穿线。自带规则里的“孔到铜”检查已能保护孔，因此电池线孔、安装孔、拨杆柱这些禁布框在最终版里可以只保留板边框，避免“禁布区 vs 走线”的假报错。
- 0.5 mm 间距的 USB-C 焊盘列（B7/A6/A7/B6 交错两根网络）在 4 mil 规则下几乎无法用纯顶层扇出：同一网络的相邻焊盘（A6 与 B6）必须靠底层绕行，且换层过孔在焊盘列右侧找不到合法位置。若将来重画，优先考虑把 A6/B6 或 A7/B7 在封装内就近合并为单焊盘。
