# 阶段 2：外观与结构（FreeCAD）

## 目的

让用户看到两样东西：**它长什么样**（效果图，选方向用）和**它能不能装起来**（FreeCAD 模型 + 剖面图，确认结构用）。阶段 2 只做结构 v1（简单几何体），阶段 7 用真实 PCB 定稿。

## 前提

FreeCAD 必须打开，RPC 服务器在跑（已配置自动启动，`mcp__freecad__get_rpc_status` 确认 `rpc_server: running`）。没开就启动：`powershell -Command "Start-Process 'C:\Program Files\FreeCAD 1.1\bin\FreeCAD.exe'"`，等 20 秒再查。

## 第一步：效果图（选方向）

用 ImageGen 工具生成 2-3 张外观概念图。提示词要写清：产品类型、关键特征（几个按键、屏幕、接口）、风格（简洁/复古/工业）、白色背景、产品摄影角度。

**告诉用户**："这是概念图，不是尺寸依据。比例可能不对，我们只从里面提取'你喜欢哪个方向'和几个硬数字（按键数、接口位置）。"

用户选了之后，提取硬约束写进 STATE.md：长×宽×高（估）、按键数和位置、接口类型和位置、LED 位置。

## 第二步：结构 v1（FreeCAD 建模）

**分步建模，每步存新文件**（`enclosure/v1.FCStd`、`v2.FCStd`……）。FreeCAD 容易崩，一次建复杂模型崩了就全没。每一步用 `mcp__freecad__execute_code` 跑 Part 脚本，`include_screenshot: true` 让用户看到。

**步骤 1：壳体**——一个盒子，外形 = 需求单尺寸，壁厚 2mm（3D 打印最小壁厚），内腔挖空，留底。
```python
import FreeCAD as App, Part
doc = App.newDocument('enclosure')  # 或 getDocument
W, D, H, T = 60.0, 40.0, 15.0, 2.0
outer = Part.makeBox(W, D, H)
inner = Part.makeBox(W-2*T, D-2*T, H-T, App.Vector(T, T, T))
shell = outer.cut(inner)
obj = doc.addObject('Part::Feature', 'Shell_v1'); obj.Shape = shell
doc.recompute(); doc.saveAs(r'C:\...\enclosure\v1.FCStd')
```

**步骤 2：开口**——USB 口（正面，按 USB-C 母座尺寸 9×3.2mm 留 0.3mm 余量）、按键孔（顶部，按按键尺寸）、LED 导光孔、麦克风孔（如果需要）。

**步骤 3：PCB 占位**——用一个和 PCB 估算尺寸一样的方块放在内腔底部，标注"这是板子的位置"。阶段 7 会换成真实 STEP。

**步骤 4：固定柱**——四角 M2 螺丝柱（外径 4mm、内孔 2.2mm、高度到板子底面）或卡扣。新手用螺丝柱，简单可靠。

## 第三步：验证能不能装起来——剖面图

这是虾哥视频里 AI 做的、最有价值的一步。**每个关键部位切一个剖面**，检查：
- 按键行程：按键顶部到壳顶的距离 = 按键高度 - 壳厚，要能按下去
- PCB 到壳顶：板子上最高的元件（电容、接口）会不会顶到壳
- USB 口：母座前端要凸出或齐平壳面，开口够大
- 麦克风孔：孔要对准麦克风位置，孔后面留导音腔
- 螺丝柱：不碰到板子上的元件

用 FreeCAD 切剖面并截图：
```python
# 切 Y 平面剖面
section = shell.common(Part.makeBox(W+10, 0.01, H+10, App.Vector(-5, y_pos, -5)))
# 或者用 Part 的 section 方法，再用 Draft/Shapes 投影到 2D
```
更简单：用 `get_view` 从正视图（Front/Right）截图，配合 `execute_code` 把壳体设为半透明，用户直接看内部。

**给用户看**：爆炸图（Isometric）、正视图、侧视图，中文标注每个部件："这是上盖 / 这是板子 / 这是 USB 口 / 这是按键"。

## 第四步：确认

用户看了说"可以" → 把尺寸约束写进 STATE.md，进阶段 3。用户说"按键想放侧面" → 改模型，存 v2.FCStd，再看。

## 常见问题

- **FreeCAD 崩了**：重开，打开最近的 .FCStd，从那一步继续。所以每步存档很重要。
- **用户想要好看的曲面**：第一版不做曲面，直角盒就行。告诉他"先验证能装，美观第二版"。
- **用户不知道要多大**：给参照物——"手掌大（约 100×70mm）/ 钥匙扣大（50×30mm）/ 香皂盒大（90×60×30mm）"。
- **需要 PCB 真实尺寸才能建壳**：先用估算（元件数 × 面积 + 30% 余量），阶段 4 布局完再用真实值回来更新。
