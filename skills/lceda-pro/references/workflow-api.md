# 路线 A：用扩展 API（invoke）从原理图做到出板文件

> 片段改写自官方《For AI: EasyEDA Pro Command-Line Client》。
> **用之前在本机核对签名**（`lceda-pro doc api --class-name <C> --method-name <M>`、`--class-name I<选项接口>`）。
> 每个片段都是独立的 async 函数体：变量不跨 `invoke` 保留，所以每段都要重新取工程上下文。
> 建议把片段存成 `scripts/stepN_*.js` 再用 `--code-file` 跑，返回 JSON 落盘留证。

```bash
L=lceda-pro
S=$($L open | python -c "import sys,json;print(json.load(sys.stdin)['value']['sessionId'])")
echo "session=$S"
$L invoke --session $S --code-file step1_create_proj.js
```

## 阶段 1：建工程骨架

```javascript
// step1_create_proj.js
const uuid = await eda.dmt_Project.createProject(
  'MyBoard',            // 友好名（问用户）
  'my-board',           // 工程名：仅 a-zA-Z0-9 与中划线
  undefined,            // team：空 = 个人
  undefined,            // folder：空 = 根
  'Tutorial sample',    // 描述
  undefined,            // 协作模式
  EDMT_ProjectFileFormat.EPRJ3   // 文件夹工程
);
await eda.dmt_Project.openProject(uuid);
await eda.dmt_Project.waitForReady();

const schUuid  = await eda.dmt_Schematic.createSchematic();
const pageUuid = await eda.dmt_Schematic.createSchematicPage(schUuid);
const pcbUuid  = await eda.dmt_Pcb.createPcb();
const board    = await eda.dmt_Board.createBoard(schUuid, pcbUuid);
await eda.dmt_Project.waitForReady();

return { uuid, board, schematic: schUuid, page: pageUuid, pcb: pcbUuid };
```

`createProject` 只生成 `MyBoard.eprj3`，其余目录在显式建原理图/图页/PCB 后才出现；文件名以磁盘为准。

## 阶段 2：器件选型（锁定立创编号）

```javascript
// step2_search.js
const sysLib = await eda.lib_LibrariesList.getSystemLibraryUuid();
const items  = await eda.lib_Device.search('0603WAF1001T5E');
return {
  systemLibrary: sysLib,
  first: {
    name: items[0].name,
    uuid: items[0].uuid,
    lcsc: items[0].otherProperty?.supplierId,   // 精确编号请用 getByLcscIds()
    libraryUuid: items[0].libraryUuid
  }
};
```

- `search()` 是模糊的，可能给近似件或社区伪编号；精确件用 `getByLcscIds()` / `searchByProperties()`，批量用 `batchSearchDevices()`。
- 选型结果先列成表（位号 / 型号 / 立创编号 / 封装 / 数量）给用户确认，再动手画图。
- 库存与贴片库有货的判断交给 `lcsc` skill，不要只看库里能搜到。

## 阶段 3：放器件 + 读引脚几何

```javascript
// step3_place_source.js
const p = await eda.dmt_Project.getCurrentProjectInfo();
const ctx = {
  projectId: p.uuid,
  schematicName: p.data[0].schematic.name,
  pageName: p.data[0].schematic.page[0].name      // 是名字，不是图页 UUID
};
const LIB  = '0819f05c4eef4c71ace90d822a990e87';  // 换成 getSystemLibraryUuid() 的实测值
const R1K  = { libraryUuid: LIB, name: '0603WAF1001T5E' };
const R10K = { libraryUuid: LIB, name: '0603WAF1002T5E' };
const C100 = { libraryUuid: LIB, name: 'CC0603KRX7R9BB104' };

const placed = [];
for (const [ref, dev, x, y] of [
  ['R1', R1K, 400, 610],
  ['R2', R10K, 400, 510],
  ['C1', C100, 650, 510],
  ['R3', R1K, 150, 610]
]) {
  const r = await eda.sch_SourcePrimitiveComponent.add({
    ...ctx, ...dev, x, y, designator: ref, rotation: 90, mirror: false
  });
  if (!r.ok) throw new Error(ref + ': ' + JSON.stringify(r.error));
  const id  = r.value.primitiveId;                       // 字段名以本机 doc api 为准
  const geo = await eda.sch_SourcePin.getGeometry({ ...ctx, primitiveId: id });
  if (!geo.ok) throw new Error(ref + ' pins: ' + JSON.stringify(geo.error));
  placed.push({ ref, id, pins: geo.value });             // 这些点就是后面拉线的端点
}
return placed;
```

- `x/y` 是**锚点**，不是中心；要估本体范围先 `LIB_Symbol.getGeometry(symbolUuid, libraryUuid, subPartName?)`。
- 器件多时分批（每批 20–25 个），`--timeout` 留余量。
- **绝不自己算引脚坐标**，一律读 `getGeometry()`。

## 阶段 3b：网络符号

```javascript
// step4_flags_source.js
const p = await eda.dmt_Project.getCurrentProjectInfo();
const ctx = {
  projectId: p.uuid,
  schematicName: p.data[0].schematic.name,
  pageName: p.data[0].schematic.page[0].name
};
const vcc = await eda.sch_SourcePrimitiveComponent.addNetFlag({
  ...ctx, type: 'Power', net: 'VCC', x: 400, y: 660, rotation: 0, mirror: false
});
const gnd = await eda.sch_SourcePrimitiveComponent.addNetFlag({
  ...ctx, type: 'Ground', net: 'GND', x: 650, y: 410, rotation: 0, mirror: false
});
return { vcc, gnd };
```

`type` 取值：`Power` / `Ground` / `AnalogGround` / `ProtectGround`（`rotation` 缺省：电源符号朝上引脚在下，地符号朝下引脚在上）。

## 阶段 3c：拉线（端点必须精确）

```javascript
// step5_wire_source.js
const p = await eda.dmt_Project.getCurrentProjectInfo();
const ctx = {
  projectId: p.uuid,
  schematicName: p.data[0].schematic.name,
  pageName: p.data[0].schematic.page[0].name
};
// 坐标必须来自 step3 的 getGeometry() 结果，这里只是示意
const plan = [
  { tag: 'VCC->R1.1', line: [400, 660, 400, 630], net: 'VCC' },
  { tag: 'R1.2->R2.1', line: [400, 590, 400, 530] },
  { tag: 'C1.1->MID', line: [650, 530, 400, 530] },
  { tag: 'C1.2->GND', line: [650, 490, 650, 410] },
  { tag: 'R2.2->GND', line: [400, 490, 400, 410, 650, 410] },
  { tag: 'R3.1->VCC', line: [150, 630, 150, 660, 400, 660] },
  { tag: 'R3.2->GND', line: [150, 590, 150, 410, 400, 410] }
];
const made = [];
for (const seg of plan) {
  const { tag, ...opts } = seg;
  const r = await eda.sch_SourcePrimitiveWire.add({ ...ctx, ...opts });
  if (!r.ok) throw new Error(tag + ': ' + JSON.stringify(r.error));
  made.push({ tag, value: r.value });
}
return made;
```

Source 写线**不合并、不吸附、不改写**：线段只能水平/垂直；T 型连接先把已有线拆成两段；导线“路过”引脚不算连接。

## 阶段 4：落盘 → 校验 → 导出

```javascript
// step6_verify_source.js
const p = await eda.dmt_Project.getCurrentProjectInfo();
const ctx = {
  projectId: p.uuid,
  schematicName: p.data[0].schematic.name,
  pageName: p.data[0].schematic.page[0].name
};
let ready = await eda.sch_SourceDocument.waitForPersistReady({ projectId: ctx.projectId, timeoutMs: 60000 });
if (!ready.ok && ready.error?.code === 'PERSIST_TIMEOUT') {
  ready = await eda.sch_SourceDocument.waitForPersistReady({ projectId: ctx.projectId, timeoutMs: 120000 });
}
if (!ready.ok) throw new Error('persist failed: ' + JSON.stringify(ready.error));   // notApplicable 视为成功

const id = __CLI__.args?.primitiveId;   // 用 --args '{"primitiveId":"..."}' 传进来
const c  = id ? await eda.sch_SourcePrimitiveComponent.get({ ...ctx, primitiveId: id }) : undefined;
const g  = id ? await eda.sch_SourcePin.getGeometry({ ...ctx, primitiveId: id }) : undefined;
await eda.sch_Document.waitForAllDocsConsistent();   // DRC / 网表 / 区域查询前必须等画布重建
return { persist: ready, component: c, pinCount: g?.value?.length };
```

```javascript
// step6b_drc.js
await eda.sch_Document.save();
await eda.sch_Document.waitForAllDocsConsistent();
const verbose = await eda.sch_Drc.check(true, false, true);    // 违规详情数组
const passed  = await eda.sch_Drc.check(true, false, false);   // 通过布尔
return {
  violationCount: verbose.length,
  passed,
  violations: verbose.map(v => v.rule + '(' + v.type + '):' + v.primitives.map(x => x.name).join('|'))
};
```

本机 4.1.128 核实：`check(strict, userInterface, includeVerboseError)` 三个参数都必填；`includeVerboseError=true` 返回 `ISCH_DrcError[]`（`type` 为 `fatalError` / `error` / `warn`），`false` 返回布尔门禁；**`strict=true` 时 warning 也算不通过**——典型场景是刻意保留的悬空引脚（`CHECKFLOATPIN`），零 error 也会返回 `false`。只关心 error 就用详细模式按 `type` 过滤，别拿布尔值当“清零”的证明。`sch_Drc.check`、`pcb_Drc.check`、`pcb_Drc.checkDetailed`、`pcb_Drc.getDrcResult` 都是 beta。PCB 侧要明细用 `eda.pcb_Drc.checkDetailed()`（执行检查并返回展平明细）或 `getDrcResult()`（读最近一次结果）。

```javascript
// step7_netlist.js —— 导出网表并把连接断言成可机检的事实
const f   = await eda.sch_ManufactureData.getNetlistFile('MyBoard_NET', 'Protel2');
const txt = await f.text();
return { name: f.name, size: f.size, nets: txt.split('\n').slice(-24).join('\n') };
```

```javascript
// step8_bom.js
const DIR = 'C:/Users/username/Documents/LCEDA-Pro/projects/MyBoard/';
const csv  = await eda.sch_ManufactureData.getBomFile('BOM', 'csv');
const csvText = await csv.text();
const okCsv = await eda.sys_FileSystem.saveFileToFileSystem(
  DIR + 'BOM.csv', new Blob([csvText], { type: 'text/csv' }), undefined);
const xlsx = await eda.sch_ManufactureData.getBomFile('BOM', 'xlsx');
const okXlsx = await eda.sys_FileSystem.saveFileToFileSystem(DIR + 'BOM.xlsx', xlsx, undefined);
return { csvText, xlsxSize: xlsx.size, okCsv, okXlsx };   // 逐个检查布尔
```

```javascript
// step9_shot.js
const pageUuid = (await eda.dmt_Project.getCurrentProjectInfo()).data[0].schematic.page[0].uuid;
const tabId = await eda.dmt_EditorControl.openDocument(pageUuid);
await eda.dmt_EditorControl.zoomToAllPrimitives();
await eda.dmt_EditorControl.waitForDocumentReady(tabId);
const blob = await eda.dmt_EditorControl.getCurrentRenderedAreaImage(tabId);
const ok = await eda.sys_FileSystem.saveFileToFileSystem(DIR + 'sch.png', blob, undefined);
return { ok, size: blob.size };
```

整页图用 `SCH_ManufactureData.getPngFile(name, { width: 1400 })`。

**网表要人工核对**：AI 生成的原理图会连错，每次结果也可能不同。核对通过再进 PCB。

## 阶段 5：PCB（板框 → 导入变更 → 布局 → 自动布线 → DRC）

```javascript
// step10_pcb.js
const pcbUuid = (await eda.dmt_Project.getCurrentProjectInfo()).data[0].pcb.uuid;

// 1. 打开 PCB 文档（打开工程不会自动开图页）
const pcbTabId = await eda.dmt_EditorControl.openDocument(pcbUuid);
await eda.dmt_EditorControl.waitForDocumentReady(pcbTabId);

// 2. 板框：EPCB_LayerId.BOARD_OUTLINE = 11，用显式顶点的折线最稳
const poly = eda.pcb_MathPolygon.createPolygon([40, -340, 'L', 400, -340, 400, -120, 40, -120, 40, -340]);
const outline = await eda.pcb_PrimitivePolyline.create('', 11, poly, 10, false);

// 3. 导入原理图变更（force=true 跳过弹窗并等待完成；要求 PCB 与原理图挂在同一个 Board 下）
await eda.pcb_Document.importChanges(undefined, true);

// 4. 自动布线：作业模型，立即返回 jobId，轮询到终态
async function runAutoJob(start) {
  const { jobId } = await start();
  for (;;) {
    const status = await eda.pcb_Document.getAutoJobStatus(jobId);
    if (!status) throw new Error(`auto job ${jobId} not found`);
    if (['completed', 'failed', 'canceled'].includes(status.state)) {
      return { jobId, status, snapshot: await eda.pcb_Document.getAutoJobLog(jobId) };
    }
    await new Promise((resolve, reject) => {
      if (!eda.sys_Timer.setTimeoutTimer(`poll-${jobId}`, 1000, resolve)) reject(new Error('schedule failed'));
    });
  }
}
const route = await runAutoJob(() => eda.pcb_Document.startAutoRouting({ optimization: 2 }));
if (route.status.state !== 'completed') return { outline: outline.getState_PrimitiveId(), route };

// 5. 截图 + 保存
await eda.pcb_Document.zoomToBoardOutline();
const img = await eda.dmt_EditorControl.getCurrentRenderedAreaImage(pcbTabId);
await eda.sys_FileSystem.saveFileToFileSystem(DIR + 'pcb.png', img);
await eda.pcb_Document.save();
return { outline: outline.getState_PrimitiveId(), route, imgSize: img.size };
```

要点：

- **布局是你的活**：自己在板框内算坐标（网格或按功能块分组），用 `PCB_PrimitiveComponent.create()` / `modify()` 放或移；先 `getAll(...)` 读现状，别假设空板。
- 批量编辑用 `beginCommandGroup` / `commitCommandGroup` / `rollbackCommandGroup`，失败可整体撤销。
- 只有 `state: 'completed'` 才提交几何；超时、失败或 `cancelAutoJob()` 都会丢弃结果。
- 布线后 `PCB_Drc.check(true,false,false)` 确认连通；不过再 `pcb_Drc.checkDetailed()` 看详情。PCB DRC 还会比对原理图网表与 PCB 网表。
- 自动布线可能跑很久：先告知用户，并给 `--timeout` 留够（或拆成“启动作业”和“轮询状态”两次 invoke）。

## 阶段 6：导出制造文件

```javascript
// step11_export.js
const dir = 'C:/Users/username/Documents/LCEDA-Pro/projects/MyBoard/outputs/';   // 用新目录，避开不覆盖问题
const gerber = await eda.pcb_ManufactureData.getGerberFile('MyBoard-Gerber');
const bom    = await eda.pcb_ManufactureData.getBomFile('MyBoard-BOM', 'xlsx');
const pnp    = await eda.pcb_ManufactureData.getPickAndPlaceFile('MyBoard-PnP', 'csv');

const results = [
  await eda.sys_FileSystem.saveFileToFileSystem(dir, gerber),
  await eda.sys_FileSystem.saveFileToFileSystem(dir, bom),
  await eda.sys_FileSystem.saveFileToFileSystem(dir, pnp)
];
return { results, files: await eda.sys_FileSystem.listFilesOfFileSystem(dir) };
```

`saveFileToFileSystem` **不覆盖**：同名已存在返回 `false`。要么先 `deleteFileInFileSystem(uri)`，要么导出到新目录，并逐个检查布尔值。
同族还有 `get3DFile`（STEP）、`getPdfFile`、`getNetlistFile`、`getInteractiveBomFile`；方法名用 `doc api --class-name PCB_ManufactureData` 核实。

需要把 `File` / `Blob` 通过 JSON 传回来时先转 Base64：

```javascript
function toB64(b) {
  return new Promise(res => { const fr = new FileReader(); fr.onload = () => res(String(fr.result).split(',')[1] || ''); fr.readAsDataURL(b); });
}
```

## 阶段 7：交付 / 下单

```javascript
const url = await eda.pcb_ManufactureData.getPcbOrderUrl();
if (!url) throw new Error('order check not passed');
return url;                       // 默认只返回 URL；用户明确确认后才 eda.sys_Window.open(url, '_blank')
```

BOM 下单用 `sch_ManufactureData.getComponentsOrderUrl()` / `getSmtComponentsOrderUrl()`。这些 API 静默生成**真实订单数据**，不要替用户开页面；不要用 `place*Order`（beta、交互、参数预留）。
不想产生任何账号动作时，导出 Gerber/BOM/坐标交给用户就是合格交付。

## 收尾

```bash
lceda-pro session close --session $S --destroy true
```

只关自己（`origin: cli`）开的会话；用户开的窗口一律不动。
