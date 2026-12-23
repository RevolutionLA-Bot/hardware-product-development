# Mark4 固件（第一版）

**状态：编译通过，但还没有在实物电路板上运行过。** 电路板到货后必须按下面的调试清单逐项验证，验证通过之前不能当作可用固件。

- 编译环境：Arduino-ESP32 核心库 3.2.0（基于 ESP-IDF 5.4），arduino-cli 1.3.1，目标芯片 ESP32-S3
- 编译结果（2026-12-15）：程序 1,089,082 字节（占 34%），全局变量 93,264 字节（占 28%）
- 引脚核对：`python -X utf8 scripts/check_pinmap.py` → 29 个引脚全部与原理图连接表一致

## 功能

| 功能 | 做法 |
|---|---|
| 电源拨杆（关） | 关闭 WiFi、摄像头、SD 卡，音频芯片置为掉电，主控进浅睡眠；指示灯常亮；拨到“开”立即唤醒 |
| 录像拨杆（开） | 开始录像：指示灯闪一下后熄灭，录制期间不亮 |
| 录像拨杆（关） | 停止录像：指示灯闪一下后回到常亮 |
| 烧录时不闪灯 | 开机没有任何闪灯动作；指示灯高电平点亮，复位期间引脚悬空为低，所以烧录时是灭的 |
| 录像文件 | `/REC/VIDxxxxx.AVI`，MJPEG 画面 + 16 千赫 16 位立体声 PCM 声音，同一文件内交错存放；每 5 分钟一个文件；每秒回写一次文件头，断电最多丢 1 秒 |
| WiFi 实时画面 | 热点名 `Mark4`，密码 `12345678`；手机连接后浏览器打开 `http://192.168.4.1`；只传画面，不传声音 |
| 保护 | 录像时 5 秒收不到画面数据自动重启；存储空间不足 64 MB 时不再开始新文件；初始化失败 15 秒后重试 |
| 评审整改（12-16） | 录像拨杆 60 ms 去抖；主循环 30 s 任务看门狗（待机浅睡与重试循环内也喂狗，评审 R3-01）；欠压复位后先休息 60 s；开录前 400 ms 音频全零探测，全零时打日志并闪灯三次（评审 N-12/E-02） |

## 编译

在本文件上一级目录（`Projects/Mark4`）运行：

```bash
"C:/Users/LA-GPT/AppData/Local/Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe" compile \
  --fqbn "esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc,CPUFreq=240,FlashMode=qio,DebugLevel=none,LoopCore=1,EventsCore=1,EraseFlash=none" \
  --libraries firmware/mark4/libraries --output-dir firmware/mark4/dist firmware/mark4
```

## 烧录

1. 用 USB-C 线连接电脑。**先把电源拨杆拨到“开”**：待机时主控在睡眠，USB 可能不响应。
2. Arduino IDE：开发板选 “ESP32S3 Dev Module”，PSRAM 选 “OPI PSRAM”，Flash Size 选 “16MB”，Partition Scheme 选 “APP:3MB, FATFS:9MB” 类似选项，USB Mode 选 “Hardware CDC and JTAG”，CDC On Boot 选 “Enabled”。
3. 主控芯片自带 USB 下载功能，正常情况下不需要按任何按键就能直接烧录。若连不上，先把拨杆拨到“开”，等 2 秒再试。

## 到货后调试清单（按顺序做，前一项不过不做下一项）

1. **指示灯**：装上电池，拨到“开”再拨回“关”，待机时灯应常亮。
2. **串口日志**：用 USB-C 连电脑，打开串口（115200 或 USB 串口），应看到 `[Mark4] boot`。
3. **存储卡**：拨动录像拨杆，日志应出现 `[sd] OK`。换 2–3 种品牌的卡各试一次。
4. **摄像头**：日志应出现 `[cam] OK 720p MJPEG`；录一段后把卡插到电脑上确认文件能播放。
5. **音频芯片应答**：日志不应出现 `ES7210 did not answer on I2C`。出现则检查焊接和供电。
6. **音频时钟（关键）**：录像时用示波器或逻辑分析仪量音频芯片第 10 脚（应为 16 千赫）和第 9 脚（应为 512 千赫）。**没有波形**说明芯片没有工作在主模式，需要在固件 `audio.cpp` 的 `codec_config()` 末尾补写主从模式寄存器（地址 0x08），具体数值要查芯片寄存器手册或乐鑫音频框架的驱动。
7. **声音**：播放录像文件，确认有声音、左右两个麦克风都有声音、声音与画面同步。
8. **WiFi 画面**：手机连接热点，打开 `http://192.168.4.1`，应看到实时画面。
9. **待机电流**：拨到“关”，用万用表量整机电流，目标不超过 2 毫安。超过则重点检查音频芯片是否真的掉电。

## 已知限制

- 音频芯片的主从模式寄存器没有离线确认（见 `docs/risks.md` 的 K11），这是第一次调试最可能出问题的地方。
- WiFi 只传画面，不传声音。
- 充电时充电红灯常亮，固件无法关闭。
- 录像期间如果手机一直看画面，耗电会增加，续航会短于 3 小时。
- `libraries/es7210` 是乐鑫官方组件库里的驱动（Apache-2.0 许可），源码未改动。
