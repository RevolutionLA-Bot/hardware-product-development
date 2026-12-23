# PC 性能猫（pc-performance-cat）

一块 2.0 寸 TFT，一只黑猫。猫的活泼/安静，直接反映这台电脑当前的性能状态。

效果预览：[docs/preview.png](docs/preview.png)（按固件坐标/配色渲染的 CALM 状态一帧，非实拍；实际屏幕是 320×240、点阵字体）

- 电脑空闲：猫蜷起来睡觉，呼吸很慢，飘着 `z z`
- 轻度使用：猫坐着舔毛、眨眼、尾巴慢慢摆
- 中度使用：猫起身走动，耳朵竖起来，眼睛发亮
- 高负载：猫来回快走，尾巴抬高
- 很高负载：猫进入 zoomies，来回跑，脚下有尘土
- 内存 > 82%：猫背上一个沉重的小背包
- 网络有流量：一只萤火虫飞进来，猫盯着它看

屏幕上还有一条很克制的 HUD：时间、CPU、RAM、NET、DSK 四个小进度条，底部是猫的状态和“生命值”。没有触摸、没有按钮、没有 SD 卡、没有 GPU 依赖，当前 10 根线就能跑。

## 硬件

- ESP32 DevKit V1（30 针，ESP32-WROOM-32）
- 2.0 寸 TFT：背面 `TFT 2.0-KGM265EQ-8Pin`，8Pin SPI，带 microSD 卡座（本版不用卡）
- 母对母杜邦线 10 根（两块板都是公针）

接线见 [`docs/wiring.md`](docs/wiring.md)。核心只有一句：**TFT 的 VCC 接 ESP32 的 3V3，不要接 5V。**

## 烧录固件

本工程用 PlatformIO。已经验证 `pio run` 编译通过。

```bash
cd C:/Users/LA-GPT/Desktop/HardWare/Projects/pc-performance-cat/firmware
C:/Users/LA-GPT/.platformio/penv/Scripts/pio.exe run -t upload
```

如果 `pio` 已经在 PATH 里，直接 `pio run -t upload`。串口被占用时先关掉 Arduino IDE / PlatformIO 的串口监视器。

上电后先出现约 1 秒的 `PC CAT` 启动画面，然后进入房间场景。没有收到电脑数据时，猫会睡觉，HUD 时间显示 `--:--`、右下角红点，底部显示 `WAITING`。

## 运行电脑端

```bash
cd C:/Users/LA-GPT/Desktop/HardWare/Projects/pc-performance-cat/pc
python -m pip install -r requirements.txt
python pc_monitor.py
```

脚本会自动找 CP210x/CH340 串口；找不到就指定：

```bash
python pc_monitor.py --port COM5
```

**运行脚本前必须关掉 Arduino/PlatformIO 的串口监视器**，否则 COM 口被占用。脚本打开串口时 ESP32 会复位一次，等 1～2 秒启动完就正常。

数据格式（每 0.5 秒一行，115200）：

```
HH:MM,cpu,ram,disk,rx_kbps,tx_kbps,temp
21:34,23.4,58.1,12.0,120.5,30.2,-1.0
```

- `cpu/ram/disk`：0～100
- `rx/tx`：KB/s；固件按 1 MB/s = 100 归一化
- `temp`：没有可用的温度源时是 -1；本版不显示温度，猫的“热”由持续高负载体现

## 想改哪里

- **引脚/驱动/屏幕方向**：`firmware/platformio.ini`
  - 默认 ST7789、横屏 320×240、SPI 40MHz
  - 如果点不亮：先把 `TFT_DC` 和 `TFT_RST` 对调（2 ↔ 4）再编译
  - 如果颜色是负片：删掉 `-DTFT_INVERSION_ON=1`
  - 如果红蓝反了：加 `-DTFT_RGB_ORDER=TFT_BGR`
  - 如果花屏/不稳定：把 `-DSPI_FREQUENCY=40000000` 降到 `27000000`
  - 如果驱动不是 ST7789：把 `-DST7789_DRIVER=1` 换成 `-DILI9341_DRIVER=1`
  - 如果画面上下颠倒：把 `firmware/src/main.cpp` 里的 `tft.setRotation(1)` 改成 `3`
  - 如果背光只有把 P5 接到 3V3 才亮：把 `TFT_BACKLIGHT_ON` 改成 `LOW`，并把 `main.cpp` 里的 `digitalWrite(TFT_BL, HIGH)` 改成 `LOW`
- **颜色、布局、帧率、状态阈值**：`firmware/src/config.h`
- **猫的动作**：`firmware/src/cat.cpp`
- **房间背景、HUD**：`firmware/src/scene.cpp`
- **电脑端指标**：`pc/pc_monitor.py`

## 已知限制

- 这块 TFT 没有触摸；正面那排图标是保护膜印刷，不是触摸键。本版不需要输入。
- 没有 NVIDIA 显卡也能跑；GPU 指标本版不做。
- Windows 上 `psutil` 通常拿不到 CPU 温度；`temp` 字段保留，当前不显示。
- SD 卡槽本版不接；猫的动画全部在代码里画出来，不需要图片/字库。
- **硬件还没上机验证**：固件已编译通过，PC 脚本已做语法检查；实际点屏、颜色、方向要等晚上接线后确认。
- 板上 P15/P2/P0/P5 与 CS/DC/RST/BL 的对应是按常见 ESP32 TFT 接法推断的；如果点不亮，先换 DC/RST，再用万用表追线。
- 如果接屏后 ESP32 不启动或烧录失败：先拔掉屏幕再烧录；必要时把 CS/BL 换到别的空闲 GPIO，并同步改 `platformio.ini`。

## 下一步

1. 晚上接线、烧录、跑 `pc_monitor.py`，先确认能出画面。
2. 如果一切正常，下一步加 3 个按键（喂食/玩耍/睡觉），接 D16/D17/D23；代码已经按“无按键也能跑”设计，按键是锦上添花。
3. 再往后可以 3D 打印一个小电视外壳/底座，把 ESP32 和屏装进去。
