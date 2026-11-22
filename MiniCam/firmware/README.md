# MiniCam 固件（ESP-IDF 工程）

这是给你这块 PCB 配套的完整固件源码。芯片是 **ESP32-S3-MINI-1-N4R2**（带 2MB PSRAM）。

## 这个程序做什么

1. 上电/按 SW2 唤醒 → 初始化 SD 卡和摄像头
2. 立即开始录像，写成一个标准视频文件 `VID_0001.AVI`（MJPEG 编码，640×480，12 帧/秒）
3. 每录 10 秒打印一次进度（通过 USB 串口）
4. **再按一下 SW2** → 停止录像、保存并关闭文件 → 主控进入深度睡眠（关机）
5. 下次按 SW2 又唤醒，固件**先挂载 SD 卡、再扫描**卡上已有的 `VID_xxxx.AVI` 并续下一个序号（第二轮复审曾发现"扫描早于挂载"导致恒从 0001 开始覆盖旧录像，已修复并重新编译验证）
6. **全程不录音**——硬件上没有麦克风，代码也不初始化音频

## 为什么用 ESP-IDF 而不是 Arduino

你问过这个问题。两者都是给 ESP32 写代码的方式，**芯片还是你板子上那颗 ESP32-S3，没有区别**。区别在于：

- **Arduino**：像"自动挡"，简单但对摄像头 + PSRAM + 深度睡眠这种组合支持弱、坑多。
- **ESP-IDF**（本工程用的）：乐鑫官方的"手动挡"，性能、内存、低功耗控制都到位，摄像头组件 `esp32-camera` 也是官方维护的。

所以这类带摄像头的低功耗产品，我选 ESP-IDF——更稳。你不需要懂它，编译烧录照着下面的步骤敲命令即可。

## 引脚映射（全部来自本项目原理图，不是照抄开发板）

```
摄像头 DVP : D0..D7 = GPIO1..8,  XCLK=9, PCLK=10, VSYNC=11, HREF=12
SCCB(I2C)  : SDA=GPIO13, SCL=GPIO14
microSD SPI: CS=GPIO15, MOSI=GPIO16, MISO=GPIO17, CLK=GPIO18
原生 USB   : D-=GPIO19, D+=GPIO20   （下载程序 + 看日志，不需要 CH340）
用户按键 SW2: GPIO21（内部上拉，按下接地）
摄像头控制  : PWDN=GPIO41, RESET=GPIO42（V2 已补进 24P FFC）
LED D1     : GPIO48 —— 低电平点亮；开机快闪3下，录像时常亮，停止/关机熄灭
             V2 已把 LED 从 strapping 脚 GPIO45 移走，避免上电时把 VDD_SPI 误设成 1.8V
SW1        : 接模块 EN（pin45），真正复位；SW3 接 GPIO0 = BOOT，仅下载用
```

V2 已按"板载稳压型 24P OV2640 DVP 模组"常用线序接入 PWDN/RESET。**摄像头线序仍必须与采购的具体模组 datasheet 逐脚核对**；不同厂商的 24P 定义并不统一，这是实物试产第一项要验证的内容。

AVI 写卡增强（V2→V3，第二轮复审后加固）：
- 每 120 帧回写一次 **RIFF 总长/帧数/长度/真实帧率**并 `fflush`（IDF 下等价于 f_sync 落盘）；
  **idx1 索引仍在正常关闭时写**——真掉电文件没有 idx1，但 RIFF 与帧数完整，主流播放器仍可顺序解码（VLC 已验证此类结构可播）；
- 每次 `fwrite`、头写入、checkpoint、关闭回填均检查返回值，卡满/拔卡立即停写并标记文件不完整；
- 按实际取帧时间回填平均帧率，避免写死 12fps 播放加速；
- 掉电后序号以 SD 卡实际文件为准（先挂载再扫描），不覆盖旧录像。

## 编译与烧录（需要一台电脑，Windows/Linux/macOS 均可）

### 1. 安装 ESP-IDF（一次性）
到乐鑫官网下载 ESP-IDF 安装包（Windows 用 Windows Installer），版本建议 **v5.1 或更高**。安装时勾选 ESP32-S3 工具链。安装完会有一个 "ESP-IDF Command Prompt"（Windows）或执行 `. ./export.sh`（Linux/macOS）——**下面所有命令都在这个环境里敲**。

### 2. 编译
在本目录（`firmware/`）下：
```
idf.py set-target esp32s3
idf.py build
```
第一次编译会从网络下载 `esp32-camera` 组件（在 `idf_component.yml` 里声明的），需要联网。

> **本机（你这台电脑）已装好 ESP-IDF v5.3.1**，且已编译成功。本工程的构建包装脚本在
> `C:\Users\LA-GPT\Desktop\HardWare\_toolchain\build_minicam.ps1`，用它可一键重编（它绕过了
> 官方 `export.ps1` 的代理变量冲突问题）：
> ```powershell
> & "C:\Users\LA-GPT\Desktop\HardWare\_toolchain\build_minicam.ps1" build
> ```
> 生成的烧录文件在 `firmware/build/`：`minicam.bin`、`bootloader/bootloader.bin`、
> `partition_table/partition-table.bin`。

### 3. 烧录
用一根**能传数据的** USB-C 线连接电脑和摄像机，然后：
```
idf.py -p COMx flash monitor
```
- `COMx` 换成电脑识别到的串口号（Windows 设备管理器里看；macOS 一般是 `/dev/cu.usbmodemxxx`）。
- 如果提示找不到芯片：按住板上的 **SW3（GPIO0/BOOT 键）**，再点一下 SW1（EN 复位）或重新插 USB，进入下载模式后松开 SW3。（SW1 是 EN 复位键，不是 BOOT 键——旧版 README 此处写错，已更正。）
- `monitor` 会实时打印日志，你能看到"开始录像""已录 N 帧"等信息。按 `Ctrl+]` 退出监控。

## 首次测试建议（不在真板上盲调）

1. 先用一块 **ESP32-S3 开发板 + OV2640 摄像头 + SD 卡模块** 按上面的引脚映射接好，烧同一份代码，验证"按键→录像→存卡"逻辑通了（这一步能提前发现绝大多数问题）。
2. 确认 SD 卡是 **FAT32** 格式（16GB 以内 easiest）。
3. 摄像头排线方向：金属触点朝向 FFC 座子的弹片面。如果不确定，把实物照片发我确认——线序错了只会"没图像"，不会烧板。

## 关于板上的两颗 LED（V2 已修正 strapping 问题）

- **D1 状态灯**：`3V3 → R2(1k) → D1.A → D1.K → GPIO48`（**非 strapping 脚**），固件输出低电平时点亮。开机快闪 3 下；开始录像常亮；停止录像/关机熄灭。
- **D3 充电灯**：`VBUS → R7(1k) → D3.A → D3.K → TP4057.CHRG`，插入 USB 正在充电时由充电 IC 直接拉低点亮，**不需要固件参与，关机状态也有效**；充满或拔电后熄灭。

V1 曾把 D1 接到 GPIO45（strapping 脚，上电采样决定 VDD_SPI 电压，有把 Flash 误设 1.8V 导致启动失败的风险）；**V2 已移到 IO48，此风险消除**。深睡时固件用 `gpio_hold_en` 锁住 IO48 熄灭态，防止 pad 高阻导致 LED 微亮漏电。

## 我已经验证过的 / 还没验证的

- ✅ **AVI 录像文件格式**：用 Python 复刻写文件算法生成样例，ffprobe 成功识别为 `mjpeg / 640x480 / 24帧 / avi` 可播放视频。证据：`validate_avi.py`（运行需 ffmpeg/ffprobe 在 PATH 中）。
- ✅ **引脚映射**：逐条对照原理图网表确认，非杜撰。
- ✅ **完整编译通过（2026-11-21，第二轮复审加固后 V3 重编）**：用本机 ESP-IDF **v5.3.1** + Xtensa ESP32-S3 工具链实际编译成功，生成 `build/minicam.bin`（`0x71400` = 463,872 字节，app 分区剩余 56%）。日志：`../fw_build_v3.log`。V1→V3 修过的真实问题：`ESP_LOGI` 类型不匹配、`esp_vfs_fat_sdspi_mount` 参数错误、PSRAM OCT→QUAD、**扫描序号早于 SD 挂载（数据丢失）**、avi_open 失败死循环、深睡 LED/PWDN/唤醒脚漏电。
- ✅ **PSRAM QUAD 已核实**：`CONFIG_SPIRAM_MODE_QUAD=y`，`build/config/sdkconfig.h` 回读确认 QUAD/80MHz 生效。
- ✅ **关键函数已链接**：符号表中确认 `app_main`、`esp_camera_init`、`esp_vfs_fat_sdspi_mount`、`esp_deep_sleep_start` 均在固件中。
- ⚠️ **编译通过不等于真板可启动**：摄像头 24P 线序必须按采购的具体模组 datasheet 逐脚核对；SD 实际初始化、深度睡眠按键唤醒、电池/充电仍需实物验证。数字设计已收敛，措辞为"可进入打样验证"，不是"保证可用"。
- ⚠️ **掉电 AVI 的 idx1 索引仍只在正常关闭写**：V3 已让 checkpoint 回填 RIFF 总长/帧数/帧率，掉电文件可被播放器顺序解码，但没有 idx1 索引，拖动进度条可能不准。彻底解决需改用分段文件或每次 fsync 索引，属后续加固。
- ⚠️ **无电池电压 ADC 监测（硬件限制）**：PCB 未做电池分压采样电路，无法做低压预警/优雅停录，仅依赖 ESP32 默认 brownout（LVL7）复位兜底。要低压保护需改板加分压电阻。

## 录像时长参考

默认 VGA/12fps 录像电流约 200mA，500mAh 电池充满约录 **2–2.5 小时**。详见 `../放心手册_自证与科普.md` 第一节。
