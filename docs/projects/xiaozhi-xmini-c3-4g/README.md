# xiaozhi-xmini-c3-4g

第一版小智 AI 语音终端验证项目：克隆/借鉴虾哥团队的 **XMINI C3 4G V3**。

- 参考工程：[XMINI C3 4G V3（OSHWHub）](https://oshwhub.com/tenclass01/xmini_c3_4g)
- 固件：[78/xiaozhi-esp32](https://github.com/78/xiaozhi-esp32)，板型 `xmini-c3-4g`
- 参考许可证：CC BY-NC 4.0（仅学习/个人验证，不商业销售）
- 主控：ESP32-C3；4G：ML307R-DL；屏幕：0.96 寸 128×64 OLED；音频：ES8311 + NS4150B + ZTS6216；电池：300mAh LiPo；板框：36×36 mm

## 当前状态

- 阶段 0：需求/ICD/风险/决策草案已建立。
- 参考工程完整 BOM 已通过 OSHWHub 公开 API 导出：`docs/BOM_full_reference.csv`（43 行）。
- 参考原理图/PCB 图已保存：`docs/reference_sch.png`、`docs/reference_pcb.png`。
- 已在本机新建立创EDA 空工程：`C:\Users\LA-GPT\Desktop\LA\LCEDA\projects\小智 XMINI C3 4G 克隆\小智 XMINI C3 4G 克隆.eprj3`。
- 克隆参考工程到账号需要登录立创EDA（浏览器右上角“登录”）；登录完成后再执行另存/克隆，避免重画。
- 已知设计风险：参考板没有 load-sharing 电源路径；Flash 型号/电压疑问；GPIO0 复用；4G 峰值电流；天线净空。

先读 [`docs/requirements.md`](docs/requirements.md)、[`docs/ICD.md`](docs/ICD.md)、[`docs/risks.md`](docs/risks.md) 和 [`project.json`](project.json)。

## 工具链

- **立创EDA 专业版 4.1.126**（唯一 EDA 事实源）
- KiCad 10.0.7（仅复核/备选，不并行维护第二套源文件）
- ESP-IDF 6.0.1+（官方固件要求；本机现有 5.3.1，第一版优先用预编译固件）

## 阶段门

| 阶段 | 产物 | 放行条件 |
|---|---|---|
| 0 需求与契约 | `project.json`、`docs/ICD.md` | 需求/非目标/接口/电源/机械边界冻结 |
| 1 原理图 | 立创EDA `.eprj3` + 网表 | 原生 DRC 0；网表逐节点；启动脚/电源树有据 |
| 2 PCB | 立创EDA PCB | DRC 0/0 未连接；关键几何实测；DFT/DFM |
| 3 制造包 | `fab/` | Gerber 现场重导一致；BOM/CPL/PCB 位号一致；料号在库 |
| 4 外壳 | `enclosure/*.stl` | 真实包络零干涉；水密单连通；按键行程 |
| 5 实物 | `audit/reports/` | 首件上电、4G 注网、语音、充电/续航实测 |

## 参考命令

```bash
# 本地环境体检（KiCad/FreeCAD/IDF/MCP）
python ../_aihw/bin/hw.py doctor

# 阶段 0 完成后，按项目需要补充检查
python ../_aihw/bin/hw.py gates .
```
