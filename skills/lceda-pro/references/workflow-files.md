# 路线 B：直接生成 `.eprj3` 源文件

适合批量生成、代码评审、Git 管理。代价是必须先读格式参考，而且库文档（符号/封装/器件）无法手写，只能从编辑器导出里捡。
**推荐混合流程**：API 建骨架 → API 放一次器件并保存 → 从磁盘读库文档 → 脚本生成业务记录 → `format validate` → 等编辑器重载 → API 复核。

## 1. 工程目录结构

```
MyBoard/
├── MyBoard.eprj3                # 工程索引与元数据（建工程时唯一生成的文件）
├── sch/
│   └── <原理图名>/
│       ├── <图页名>.esch2       # 图页源码
│       ├── <原理图名>.ecfg      # 该原理图的设计规则与配置
│       └── <原理图名>.evar      # 装配变量
├── pcb/
│   └── <PCB 名>.epcb2
└── panel/
    └── <面板名>.epan2
```

文件名即文档名。`createProject()` 只生成 `.eprj3`，其余在显式创建原理图/图页/PCB/面板后才出现——**以磁盘实际文件名为准**。

## 2. 记录格式

`.esch2` / `.epcb2` / `.epan2` 共用一种记录格式，一行一条 JSON 记录：

```
{"type":"<type>","ticket":<逻辑时钟>,"id":"<id>"}||{<payload>}|
```

- 外壳与载荷用 `||` 分隔；行尾是 `|` 加 **LF**（不是 CRLF）。
- `type` 决定记录含义；`id` 通常是 16 位小写十六进制，但也有 keyed / singleton / composite / panel 形式（见 `TElementId` 系列），**不要只按长度或字符集校验 id**。
- 常见类型：原理图 `DOCHEAD` `META` `COMPONENT` `ATTR` `WIRE` `LINE` `TEXT`；PCB `DOCHEAD` `META` `COMPONENT` `ATTR` `PAD_NET` `NET` `POLY` `LINE` `LAYER` `RULE`。
- 没有独立的工程库：器件、符号、封装都以独立文档形式内嵌在同一个文件里。

## 3. 多文档结构

一个 `.esch2` 不是一页，而是一串以 `DOCHEAD` 开头的文档：

```
DOCHEAD docType=SYMBOL    uuid=<图纸符号>
DOCHEAD docType=SYMBOL    uuid=<器件符号 1>
DOCHEAD docType=SYMBOL    uuid=<器件符号 2>
DOCHEAD docType=FOOTPRINT uuid=<封装 1>
DOCHEAD docType=DEVICE    uuid=<器件 1>        # 只有 DOCHEAD 和 META
DOCHEAD docType=BLOB      uuid=BLOB
DOCHEAD docType=SCH_PAGE  uuid=<图页 uuid>     # 真正的图页内容
```

写入顺序必须与编辑器自己吐出的一致：`SYMBOL` → `FOOTPRINT` → `DEVICE` → `BLOB` → `SCH_PAGE`。

## 4. 查格式参考

```bash
lceda-pro doc format
lceda-pro doc format --class-name TMSchComponent
lceda-pro doc format --class-name TSchAttr
lceda-pro doc format --search stroke
```

| 想写什么 | 类型 |
| --- | --- |
| 原理图器件实例 | `TMSchComponent` |
| 原理图属性（位号/值/网络名…） | `TSchAttr` |
| 导线组 / 单段线 | `TWire` / `TSchLine` |
| PCB 器件实例 | `TMPcbComponent` |
| PCB 属性 | `TPcbAttr` |
| 焊盘—网络映射 | `TPadNetWire` |
| PCB 走线 / 板框折线 | `TPcbLine` / `TPcbPoly` + `TPcbBoard` |
| 各种图元 id 形态 | `TElementId` / `TSingletonElementId` / `TKeyedElementId` / `TCompositeElementId` |
| PART id | `TPartId` |

**逐字段读 `doc format` 的输出**，比从真实样本反推可靠得多；示例里的字段列表是删节的。当前 `doc format` 会把很多字段标成 `required: true`（如 `TMSchComponent.zIndex`、`TSchAttr.key/value/rotation`、`TSchLine` 的全部坐标字段），缺一个都会被校验器点名。

## 5. 收集库文档

符号文档包含整套图形定义（`PART` `PIN` `LINE` `POLY` `ATTR`），手写不现实。
做法：用 API 放一次器件并 `save()`，然后从磁盘读 `.esch2`，把 `SYMBOL` / `FOOTPRINT` / `DEVICE` 文档段**原样**拿来复用。

## 6. 写 SCH_PAGE 业务记录（示意，非完整记录）

```python
# COMPONENT：partId 指向 SYMBOL 文档里 PART 行的 id；
#            ATTR "Symbol" 指向 SYMBOL 文档 uuid，"Device" 指向 DEVICE 文档 uuid
comp = {
    "type": "COMPONENT", "ticket": tk, "id": cid,
    "body": {
        "partId": "0603WAF1001T5E.1",
        "x": 400, "y": 610,
        "rotation": 270,                    # 文件角度 = (360 - API 角度) % 360
        "isMirror": False,
        # attrs 恰好六个键，每个在磁盘上都是 JSON 字符串；pinClass / differentialPairClass 不属于它
        "attrs": {"DeviceName": "0603WAF1001T5E", "Devices": "[]",
                  "FootprintName": "R0603", "Footprints": "[]",
                  "SymbolName": "0603WAF1001T5E", "Symbols": "[]"},
        "zIndex": 4, "yAxisDirection": "up"
    }
}

# ATTR：一条记录一个键值对，parentId 指回器件
def attr(cid, key, value, x=None, y=None, z=0):
    return {"type": "ATTR", "ticket": tk, "id": new_id(), "body": {
        "x": x, "y": y, "rotation": 0, "color": None, "fontFamily": None,
        "fontSize": None, "fontWeight": None, "italic": None, "underline": None,
        "align": None, "value": value, "keyVisible": None, "valueVisible": None,
        "key": key, "fillColor": None, "parentId": cid, "zIndex": z,
        "yAxisDirection": "up"}}

attrs = [
    attr(cid, "Symbol", "c828663d1111a8cf"),
    attr(cid, "Device", "e16440afb3ce936d"),
    attr(cid, "Designator", "R1", x=410, y=610, z=2),
    attr(cid, "Name", "={Value}", x=410, y=600, z=30),
    attr(cid, "Manufacturer", "UNI-ROYAL"),
    attr(cid, "Manufacturer Part", "0603WAF1001T5E"),
    attr(cid, "Supplier", "LCSC"),
    attr(cid, "Supplier Part", "C21190"),
    attr(cid, "Value", "1kOhm"),
]

# WIRE（导线组）+ LINE（单段）
wire = {"type": "WIRE", "ticket": tk, "id": wid, "body": {"zIndex": 10}}
line = {"type": "LINE", "ticket": tk, "id": new_id(), "body": {
    "fillColor": None, "fillStyle": None, "strokeColor": None, "strokeStyle": None,
    "strokeWidth": None, "startX": 400, "startY": 630, "endX": 400, "endY": 660,
    "lineGroup": wid, "yAxisDirection": "up"}}
```

三条写入规则：

1. `partId` 必须是它所引用的 `SYMBOL` 文档里 `PART` 行的 id（形如 `0603WAF1001T5E.1`）。
2. `id` 在文档内唯一；普通图元用 16 位小写十六进制，其它 id 形态也存在，不要按长度/字符集校验。
3. `ticket` 在文档内唯一，且器件的 `ticket` 必须**小于**它自己属性的 `ticket`。

## 7. 写 PCB 业务记录

`.epcb2` 比 `.esch2` 多一层焊盘—网络映射：

```
SYMBOL × N / FOOTPRINT × N / DEVICE × N     # 库文档
PCB
 ├─ 板模板记录：LAYER(60) / LAYER_PHYS / RULE / PREFERENCE / PRIMITIVE / PANELIZE / D3_ATTRIBUTE …
 └─ 业务记录：NET / COMPONENT / ATTR / PAD_NET / POLY（板框）/ LINE（走线）
```

```python
# NET：每个网络一条
{"type": "NET", "id": '["NET","VCC"]', "body": {"netType": None, "specialColor": None,
  "retLine": True, "differentialName": None, "isPositiveNet": False, "equalLengthGroupName": None}}

# COMPONENT：器件实例（角度用 PCB 约定）
{"type": "COMPONENT", "id": cid, "body": {
  "partitionId": "", "groupId": 0, "layerId": 1,           # layerId 1 = 顶层
  "x": 307.15, "y": -222.71, "angle": 270,
  "attrs": {"Reuse Block": "", "Group ID": "", "Channel ID": "$1I5", "Unique ID": "gge1",
            "DeviceName": '{"name":"0603WAF1001T5E","source":"","uuid":"<DEVICE uuid>"}'},
  "locked": False, "zIndex": -1, "pinSwap": False,
  "pinSwapInfo": {cid + "e7": {"pinClass": "", "differentialPairClass": ""},
                  cid + "e8": {"pinClass": "", "differentialPairClass": ""}},
  "footprintPrimitives": True}}

# ATTR：复合 id = 器件 id + 本地 id
{"type": "ATTR", "id": cid + "e15", "body": {"parentId": cid, "layerId": 3, "key": "Footprint",
  "value": "<FOOTPRINT uuid>"}}

# PAD_NET：焊盘—网络映射（id 是数组字面量）
{"type": "PAD_NET", "id": '["PAD_NET","<cid>","2","e7"]',
 "body": {"partitionId": "", "padNet": "VCC", "padLen": None, "propagationDelay": None, "attrsMap": {}}}

# POLY：板框（layerId 11 = BOARD_OUTLINE）
{"type": "POLY", "id": pid, "body": {"partitionId": "", "groupId": 0, "netName": "",
  "layerId": 11, "width": 10, "path": [40, -340, "L", 400, -340, 400, -120, 40, -120, 40, -340],
  "locked": False, "zIndex": -1, "polyType": "NORMAL"}}

# LINE：走线
{"type": "LINE", "id": lid, "body": {"partitionId": "", "groupId": 0, "netName": "VCC",
  "layerId": 1, "startX": 307.15, "startY": -193.05, "endX": 339.49, "endY": -225.39,
  "width": 10, "locked": False, "zIndex": -1}}
```

id 关系：

- `PAD_NET` 的 id 是 `["PAD_NET", <器件 id>, <焊盘号>, <焊盘本地 id>]`，最后一段必须对上 `FOOTPRINT` 文档里对应 `PAD` 行的 id。
- `pinSwapInfo` 的键是 `<器件 id><焊盘本地 id>`。
- `ATTR` 的 id 是 `<器件 id><本地 id>`，本地 id 沿用编辑器的 `e0` / `e15` / `e16` 之类命名。
- 板框 `POLY` 用 `layerId: 11`。

写 PCB 文件的四条建议：板模板记录（`LAYER` `RULE` `PREFERENCE` `PRIMITIVE` …）原样复用编辑器生成的，不要手写；库文档从编辑器导出里捡；业务记录手写并校验引用完整性；写完核对器件数、走线数、`PCB_Net.getAllNetsName()`、PCB DRC 和渲染截图。

## 8. 写前校验（必做）

```bash
lceda-pro format validate --file path/to/P1.esch2
lceda-pro format validate --file path/to/file.esch2 --lenient true      # 旧编辑器文件：缺字段降级为警告
```

校验器检查整条记录流（结构、JSON、文档头、必填字段、跨原子引用、分组），逐条给出记录、文件行号、字段和修复提示；
有 ERROR 时 `value.ok:false`（顶层 `ok` 仍可能是 `true`），所以**要看 `value.summary` / `value.problems`**。
`--no-schema` 跳过逐原子字段检查，`--max-problems <n>` 只截断返回条数（汇总计数仍完整）。

内建校验器之外，写盘前再过一道自己的静态闸：

```python
part_ids = {rec.id for doc in docs if doc.docType == 'SYMBOL' for rec in doc.recs if rec.type == 'PART'}
doc_uuids = {d.uuid for d in docs}

for c in components:
    assert c.partId in part_ids or c.partId.startswith('pid'), c
    a = attrs_of(c)
    assert a['Symbol'] in doc_uuids and a['Device'] in doc_uuids

for l in lines:
    assert l.startX == l.endX or l.startY == l.endY      # 必须正交
    assert l.lineGroup in wire_ids
```

## 9. 写盘后复核

把生成内容写进 `build/P1.esch2`，复制到工程目录，等编辑器重载，再验：

```bash
cp build/P1.esch2 "C:/Users/username/Documents/LCEDA-Pro/projects/MyBoard/sch/Schematic1/P1.esch2"
```

```javascript
const comps = (await eda.sch_PrimitiveComponent.getAll())
  .map(c => c.getState_Designator() || c.getState_ComponentType());
const wires = await eda.sch_PrimitiveWire.getAllPrimitiveId();
const drc   = await eda.sch_Drc.check(true, false, false);
await eda.sch_ManufactureData.getPngFile('check', { width: 1400 });
return { comps, wireCount: wires.length, drcPassed: drc };
```

**只有对象数符合预期、DRC 通过、截图看起来对，才算写成功。** 数量不对就重写整个文件（编辑器会完整重载）。
复核前用 `waitForAllDocsConsistent()` / `waitForDocumentReady(tabId)` 等就绪，不要固定 sleep。

`.eprj3` 的双向同步是即时的：编辑器一保存，磁盘文件立刻更新，可以直接读回来当 diff 的参照答案。

## 10. 路线 B 检查清单

1. 用 API 建骨架（`createProject()` + `openProject()`），不手写索引文件。
2. 库文档从编辑器导出里捡，业务记录手写。
3. 写文件前用 `doc format --class-name <类型>` 逐字段读。
4. 守住三条写入规则（`partId` 指向 `PART` 行、文档内 `id` 唯一、文档内 `ticket` 唯一且器件 ticket 小于其属性）。
5. 行尾 `|` + LF，外壳与载荷用 `||` 分隔。
6. 写盘或打开前跑 `format validate --file <path>`。
7. 写完等就绪屏障，再验对象数、DRC、截图；数量不对就重写。
8. 别和编辑器抢盘：走 API 时不要同时手改同一个文件。
