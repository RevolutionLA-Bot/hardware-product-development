# 摄像头模组选型锁定 + 线序结论更正（2026-11-25）

## 摘要

上一份 `TECHNICAL_RESEARCH_2026-11-25.md` §4 的"板 J1 线序与标准 OV2640 不兼容、必须定制 FPC"结论**错误，现予撤回**。经二次核实：板上 J1 线序与主流现货 OV2640 24P 摄像头模组（ESP32-CAM 通用型、板载 LDO、单 3.3V 供电）**逐脚完全一致**，可直接采购现货，无需定制排线、无需改原理图。已锁定推荐型号与尺寸，作为 3D 外壳的上游输入。

## 1. 线序核实（决定性证据）

板上 J1 线序（从 `minicam2.net` 提取）：

```
pin1=GND   pin2=3V3   pin3=GND   pin4=PWDN  pin5=RESET pin6=XCLK
pin7=VSYNC pin8=HREF  pin9=PCLK  pin10-17=D0-D7
pin18=NC   pin19=SCL  pin20=SDA  pin21-24=NC
```

主流现货 OV2640 24P FPC 模组线序（多来源一致，含选型手册 `blog.mickeyzzc.tech/posts/iot/embedded-camera-modules-reference`）：

```
pin1=GND   pin2=VCC(3.3V)  pin3=GND   pin4=PWDN  pin5=RESET pin6=XCLK
pin7=VSYNC pin8=HREF  pin9=PCLK  pin10-17=D0-D7
pin18=NC   pin19=SIOC(SCL) pin20=SIOD(SDA) pin21-24=NC
```

**逐脚一致。** 上一轮错误地把"AI-Thinker ESP32-CAM 开发板上的裸传感器座"（pin2=SDA、pin20=DOVDD、pin22=AVDD、pin24=DVDD，需要外部三路电源）当成了"标准摄像头模组"——那是**开发板侧的座**，不是**带板载 LDO 的成品摄像头模组**。两者线序不同，比错了对象。

板上只从 pin2 取 3.3V、pin20/21 NC 的设计，与**板载 LDO 的成品摄像头模组**完全匹配（模组内部从 3.3V 自生 DOVDD/AVDD/DVDD）。这一点上一轮 §4.2 其实判断对了，但 §4.1/4.3 的"不兼容/定制 FPC"结论与之自相矛盾。

## 2. 锁定的摄像头模组（3D 外壳上游输入）

| 参数 | 值 |
|---|---|
| 推荐型号 | OV2640 2MP 摄像头模组（ESP32-CAM 通用型，板载 LDO） |
| 传感器 | OmniVision OV2640，1/4"，200 万像素 1600×1200 |
| 接口 | 24P 0.5mm 间距 FPC（bottom-contact），DVP 8bit + SCCB |
| 供电 | 单 3.3V（板载 LDO 自生三路电压）——与板 J1 pin2 匹配 |
| 线序 | 与板 J1 逐脚一致（见 §1），**现货直插，无需定制** |
| 尺寸 | **21.0mm（含排线）× 12.5mm × 6.0mm（含镜头）** |
| 镜头 | 固定焦点 micro M6，FOV 66°，带 IR cut |
| 重量 | 约 3g |
| 参考 | iFuture BR1-IFT-019-01 / 选型手册 OV2640 24PIN |

**说明**：
- 尺寸 6.0mm 是"含镜头总高"，是外壳镜头孔/整机叠厚的关键输入。
- 镜头中心坐标、FPC 出线方向在本条来源未给出，**做 3D 外壳前仍需实物到货实测镜头中心**，或向供应商索取机械图纸。这一点不因型号锁定而消除。

## 3. 结论与后续

- **不改原理图**：板 J1 线序已与现货模组一致。
- **不改布线**：J1 相关走线不动。
- **摄像头采购**：直接买上述 ESP32-CAM 通用型 OV2640 24P 模组（板载 LDO 型）。到货后实测镜头中心坐标 + FPC 出线方向 → 才能定外壳镜头孔。
- 上一轮 `TECHNICAL_RESEARCH_2026-11-25.md` §4 以本文档为准，不再作为"需定制 FPC"的依据。
