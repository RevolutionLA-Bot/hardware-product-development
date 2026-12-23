# pc-performance-cat — 项目状态

## 当前阶段

阶段 0：需求与选料完成；阶段 1（固件/PC 工具原型）代码已写好，**待上机点屏验证**。

## 目标

用 ESP32 + 2.0 寸 TFT 做一只黑猫：猫的活泼/安静状态反映当前电脑性能。
- 电脑空闲 → 猫睡觉
- 轻度使用 → 猫坐着/舔毛/眨眼
- 中度 → 猫走动、耳朵竖起
- 高负载 → 快走/zoomies
- 内存高 → 背小背包
- 网络有流量 → 萤火虫出现，猫盯着看

## 已确定

- 屏幕：2.0 寸 TFT，背面 `TFT 2.0-KGM265EQ-8Pin`，8Pin SPI，3.3V
- 主控：ESP32 DevKit V1（30 针）
- 方向：横屏 320×240
- 无 GPU、无触摸、无按键、无 SD 卡、无额外传感器
- 电脑数据：USB 串口，CSV，每 0.5s 一行
- 固件：PlatformIO + TFT_eSPI 2.5.43，ST7789 驱动（可切 ILI9341）
- 猫：纯代码绘制，168×132 透明 sprite，约 30fps；背景只画一次，只更新猫/HUD/环境小点

## 验证记录（2026-12-13）

- `pio run`：**SUCCESS**，Flash 350,365 / 1,310,720 bytes（26.7%），静态 RAM 22,856 / 327,680 bytes（7.0%）
- 预览图：`docs/preview.png`（Pillow 按固件坐标/配色渲染，CALM 状态；非实拍）
- `python -m py_compile pc/pc_monitor.py`：OK
- 硬件：**未上机**；屏幕引脚对应关系按常见 ESP32 TFT 接法推断，需点屏确认

## 下一步

1. 按 `docs/wiring.md` 接线（10 根，3.3V），烧录，拍照片。
2. 确认启动画面、颜色、方向；如异常按 README 的排查顺序调整 `platformio.ini`。
3. 运行 `pc/pc_monitor.py`，确认 HUD 数据、猫的状态切换。
4. 稳定后再考虑：3 个按键（D16/D17/D23）、3D 打印底座、可选 SD 卡字库/图片。

## 风险

- 屏幕引脚映射不确定：P15/P2/P0/P5 与 CS/DC/RST/BL 可能不是推断的顺序；3.3V 信号不会烧，最多点不亮。
- Windows 上 CPU 温度通常不可用；本版不显示温度，“热”由持续高负载代替。
- 没有按键：猫是自动行为，不能喂食/玩耍；代码结构已为按键预留。
- 没有 SD 卡：所有动画/字体在代码里，不依赖外部资源。

## 关键文件

- `README.md`：总说明、烧录/运行、排查
- `docs/wiring.md`：接线表与安全检查
- `firmware/platformio.ini`：引脚、驱动、SPI、编译配置
- `firmware/src/config.h`：颜色、布局、阈值
- `firmware/src/cat.cpp`：猫的绘制与状态机
- `firmware/src/scene.cpp`：房间、HUD、环境光
- `pc/pc_monitor.py`：电脑端指标发送
