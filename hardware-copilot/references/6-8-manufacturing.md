# 阶段 6-8：制造文件 → 下单（嘉立创）

## 阶段 6：导出制造文件

### 用 kicad-cli（在 `projects/<name>/` 下）

```bash
KC="C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"
mkdir -p output/gerber

# Gerber（双层板 8 层；四层板加 In1.Cu,In2.Cu）
"$KC" pcb export gerbers <name>.kicad_pcb --output output/gerber/ \
  --layers F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts

# 钻孔
"$KC" pcb export drill <name>.kicad_pcb --output output/gerber/ --format excellon

# 坐标文件（CPL）
"$KC" pcb export pos <name>.kicad_pcb --output output/pos.csv --format csv --units mm --use-drill-file-origin

# BOM（含 LCSC 字段）
"$KC" sch export bom <name>.kicad_sch --output output/bom.csv --fields "Reference,Value,Footprint,LCSC" --group-by "Value,Footprint,LCSC"

# 3D STEP（给外壳用）
"$KC" pcb export step <name>.kicad_pcb --output output/<name>.step
```

把 `output/gerber/` 打包成 `<name>_gerber.zip`（嘉立创要 zip）。

### 制造前检查（`kicad-easyeda-pcb` 的 `templates/release-check.md` 逐项过）

- [ ] Gerber 层数对（双层 8 个文件，四层 10 个）
- [ ] 板框闭合、尺寸和外壳一致
- [ ] 钻孔文件有，过孔和元件孔分开（PTH / NPTH）
- [ ] BOM 每行有 LCSC 料号、数量对、封装和价值对
- [ ] 坐标文件只含贴片元件（直插的不该在）、单位 mm、原点统一
- [ ] 底面元件的坐标（嘉立创会处理旋转，但要看预览）
- [ ] DRC 最终零错误（导出前再跑一次）
- [ ] 板厚 1.6mm、阻焊颜色、表面处理（喷锡/沉金）定了

### 给用户看

```
## 制造文件就绪

**结论**：Gerber、钻孔、BOM、坐标四个文件都导出了，检查清单 8/8 通过。

**文件**（在 `output/`）：
| 文件 | 干什么 |
|---|---|
| <name>_gerber.zip | 板子的"图纸"，工厂照这个做板 |
| bom.csv | 元件清单，贴片厂照这个买料 |
| pos.csv | 每个元件放哪、朝哪，贴片机照这个贴 |

**BOM**：
| 元件 | 数量 | 单价 | LCSC | 库 | 基础/扩展 |
|---|---|---|---|---|---|
| ESP32-C3 模组 | 1 | ¥8.5 | C701342 | 有 | 基础 |
...

**成本估算**：PCB ¥0-20（打样活动）+ 元件 ¥45 + SMT 工程费 ¥50 + 焊点 ¥3 + 扩展料 N×¥xx ≈ **¥100-150**
（虾哥那块板 SMT 800 元是因为元件多、扩展料 18 种）

**下一步**：确认后我给你下单指引。
```

## 阶段 8：嘉立创下单（用户操作）

**下单是用户自己做**（涉及登录、付款）。你给一份逐步指引，每个参数推荐一个值并说为什么。读 `jlcpcb` skill 了解当前规则。

### PCB 订单（先下这个）

1. 打开 https://pcb.jlc.com/ → PCB 下单
2. 上传 `_gerber.zip`，系统自动识别尺寸和层数——**看预览图**，确认板框和尺寸对
3. 参数推荐：
   - 板子层数：2（和设计一致）
   - 尺寸：自动识别
   - 板厚：1.6mm
   - 数量：5（最小）
   - 阻焊颜色：绿（最便宜最快）
   - 表面处理：喷锡（有铅最便宜；无铅稍贵）
   - 铜厚：1oz
   - 过孔处理：盖油
4. 1-6 层小板经常免费打样（官网 ¥20/5 片起，活动价 0 元），运费另算约 ¥10-20

### SMT 订单（PCB 下完再下这个，或者先不下）

**第一块板建议**：只打 PCB 不贴片，或只贴主控 + 电阻电容（手焊 USB 口和按键）。先验证流程。

1. 同一页面 → SMT 贴片 → 上传 `bom.csv` + `pos.csv`
2. 系统匹配元件——**看哪些没匹配上**（料号错或没货），告诉你，你换料重新导出
3. 看基础库/扩展库标记：扩展料每种收换料费
4. **贴片预览**：看每个元件位置和方向，特别是 IC 的 1 脚、二极管、LED、电解电容——方向反了板子就废
5. 选贴片面：单面（全在正面）或双面（双面贵）
6. 付款

### 给用户的指引格式

逐步截图说明（用 WebFetch 抓嘉立创页面或凭知识描述），每步"点什么 → 看什么 → 填什么"。记录订单号和预计到货到 STATE.md。

## 等板子期间

可以做阶段 7（外壳定稿，用真实 PCB 的 STEP）和阶段 9 的固件预写（不用板子就能写的部分：引脚定义、外设初始化、串口打印框架）。
