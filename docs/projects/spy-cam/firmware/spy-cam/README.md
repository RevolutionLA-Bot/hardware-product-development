# spy-cam 固件与烧录说明

## 文件

```
firmware/spy-cam/
├── spy-cam.ino    主程序（Arduino）
├── config.h       引脚定义——必须和原理图一致（已核对）
├── camera.*       OV2640 初始化（esp32-camera，Arduino-ESP32 core 自带）
├── recorder.*     MJPEG-AVI 录制（5 分钟分段，每秒落盘，断电安全）
└── dist/          预编译好的固件 + 免安装烧录工具（见"方式 A"）
```

**编译状态**：已用 arduino-cli 1.1.1 + **esp32 core 4.0.0** 编译通过（2026-12-07 按独立评审建议整改后、开启全部警告重新编译，0 警告 0 错误）：
程序 499,324 字节（3 MB 分区的 15%），全局变量 35,936 字节（10%）。2026-12-05 修复了 SD 卡时钟参数单位错误（`SD_MMC.begin()` 第 4 个参数是 kHz，原代码传了 Hz，实际会把卡钳到 40 MHz）；同日按蓝军评审整改：自检改成"开机 10 秒内快速拨两下"的手势（换电池后直接拨 ON 一定是正常录制；第二次拨到 ON 的时间太短时自检自动取消，不会留到下次开机误触发）、自检文件名改为 `TESTxxxxx.AVI`（与本文档一致）、AVI 文件头的 RIFF 长度字段修正（原多写 20 字节）；12-07 按独立评审建议：录制时 5 秒拿不到画面就自动重启（摄像头排线松动时不会卡死，重启后能响应开关）、电池欠压导致复位后先休眠 5 分钟（不再反复重启录像耗尽电池）、合并镜像改用双线模式并附合并脚本、修正引脚注释（GPIO2/GPIO8 在 ESP32-S3 上不是启动配置脚）。**还没在实物上跑过**——第一次上电按下面的自检流程验证。

## 行为

| 拨杆 | 做什么 |
|---|---|
| ON（打到录制位） | 读卡、开摄像头、开始录 `/REC/VID00000.AVI`，每 5 分钟一个文件 |
| OFF | 停录、写完文件头、关摄像头和 SD、进 light sleep（估算约 240 µA，未实测；不含每 0.5 秒定时唤醒的额外耗电） |
| 再 ON | 立刻唤醒继续录（不用拔电池） |
| 开机后 10 秒内快速拨两下：ON 不到 1 秒 → OFF → 1 秒内再 ON | **自检模式**：录一个 10 秒的 `/REC/TEST00000.AVI` 然后休眠。第一次装好就用它确认"能不能录" |
| 换电池后正常拨 ON（不管之前 OFF 了多久） | 直接开始正常录制（不会进自检） |

无 LED、无声音、无按键。文件用 VLC / PotPlayer 直接播放（MJPEG-AVI）。

## 怎么烧录

**板子没有 USB 口**，靠板边的 **5 个烧录焊盘 J4**（板子左下角，从上到下）。

**供电方式只用一种：烧录时给板子插电池**（插电池前先按 `output/ASSEMBLY.md` 步骤 3 核对极性），USB 转串口模块的 3V3 线**不要接**。J4 的 3V3 焊盘和板上稳压器的输出是同一条线，电池和外接 3.3 V **不要同时接**；也不建议"不插电池、只靠转串口模块供电"，小功率模块可能带不动。

```
J4 焊盘（从 PCB 顶端往下数）
  1  3V3   ──┐  ← 不接（板上稳压器的输出；烧录时不要接外接 3.3 V）
  2  TX    ──┤  ← 接 USB-TTL 的 RX
  3  RX    ──┤  ← 接 USB-TTL 的 TX
  4  EN    ──┤  ← 平时不接；进不了下载模式时用镊子把它和 GND 短接一下（复位）
  5  GND   ──┘  ← 接 USB-TTL 的 GND
```

**买什么**：USB-TTL 转接器（CH340 或 CP2102 芯片，¥5-10），**3.3V 电平**。淘宝搜"USB转TTL CH340 3.3V"。
**怎么夹**：4 根杜邦线（母头）一端插 USB-TTL 的针，另一端用**pogo pin 测试夹**（¥10，搜"pogo pin 测试夹"）夹在 J4 焊盘上。或者直接把 5 针排针**焊在 J4 上**（之后反复插）。

> **J4 上没有 IO0 脚**，所以电脑没法像普通开发板那样一键让芯片进下载模式。固件里做了一个替代办法：
> **开机后 2 秒内**，如果串口收到烧录工具的同步包（46 字节/包），芯片就自己重启进下载模式。
> - 按常规，全新的空芯片上电时就处于下载模式，第一次烧录一般不用管这一步（**这一点还没有在实物上证实**）。如果烧录工具连不上，直接用下面的兜底办法，不要去改硬件。
> - 以后更新固件：先运行烧录命令，看到 `Connecting...` 时把 **EN 和 GND 短接一下**（复位），固件就会进下载模式。
> - **兜底**：如果上述办法在实物上不生效，用细针把模组上的 IO0 焊盘（0.9 mm 间距）短接到 GND，同时点一下 EN 复位，也能进下载模式。第一次烧录成功后请专门实测一次更新流程，确认可行再装壳。
> - 下一版硬件会把 IO0 引出到 J4。

### 方式 A：用预编译固件（推荐——不用装 Arduino IDE，也不用装 Python）

`firmware/spy-cam/dist/` 里已经放好：

| 文件 | 干什么 |
|---|---|
| `spy-cam-merged.bin` | 完整镜像（bootloader + 分区表 + 程序），从 flash 的 0 地址烧，565 KB。闪存模式为双线（DIO），与 Arduino 核心自己烧录时的设置一致 |
| `merge.bat` | 重新生成上面这个合并镜像的脚本，在 `dist` 文件夹里双击运行；两次运行的结果逐字节相同 |
| `esptool.exe` | 乐鑫官方烧录工具（core 4.0.0 自带的 v5.3.1，独立可执行） |
| `flash.bat` | 一键脚本（英文提示，避免中文乱码） |
| `spy-cam.ino.bin` / `.bootloader.bin` / `.partitions.bin` / `boot_app0.bin` | 分开的原始文件，给其他工具（如乐鑫 Flash Download Tool）用 |
| `spy-cam.ino.elf` | 带调试符号，崩溃时用 `esp32_exception_decoder` 查原因用 |

步骤：
1. 插好电池（先核对极性），再把 USB-TTL 的 RX、TX、GND 三根线接到 J4（3V3 不接），设备管理器看 COM 口号（如 `COM5`）
2. 双击 `flash.bat`，输入 `COM5` 回车（或在终端里 `flash.bat COM5`）
3. 看到 `Connecting....` 时，用镊子把 **EN（J4.4）和 GND（J4.5）短接一下**松开（第一次烧空片可以跳过）
4. 看到 `Hash of data verified` 和 `OK.` 就是成功。**烧完把电池拔掉再插上（断电重启）**（不是只按 EN 复位）——进下载模式用的那个 RTC 位如果 ROM 没自动清掉，只按 EN 会再进一次下载模式，断电一定会清；正常启动后固件也会主动清它。

### 方式 B：Arduino IDE（要改代码时用）

1. **装 Arduino IDE 2.x** → Boards Manager 搜 `esp32` 安装 **esp32 by Espressif Systems 4.0.0**（本固件按这个版本编译验证过；代码里用的 API 在 3.x 也一样，但 4.0 的 `fs::FS` 去掉了 `totalBytes()`，所以空间检查走的是 `SD_MMC.totalBytes()`）
2. 打开 `firmware/spy-cam/spy-cam.ino`
3. **Tools 设置**（缺一不可）：
   - Board: **ESP32S3 Dev Module**
   - PSRAM: **OPI PSRAM** ← 不选这个摄像头初始化会失败
   - Flash Size: **16MB**
   - Partition Scheme: **16M Flash (3MB APP/9.9MB FATFS)**
   - USB CDC On Boot: **Disabled**
   - Upload Speed: 921600（不稳就降 460800）
   - Port: 选 USB-TTL 的 COM 口
4. 点 **Upload**。看到 `Connecting.....` 时 EN 短接 GND 一下（同方式 A 第 3 步）。
5. 看到 `Hard resetting via RTS pin...` 或 `Done uploading` 就是成功。

### 方式 C：命令行（arduino-cli，本机已装在 `tools/arduino-cli/`）

```bash
tools/arduino-cli/arduino-cli.exe compile \
  --fqbn "esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=default,CPUFreq=240,UploadSpeed=921600,FlashMode=qio,DebugLevel=none,LoopCore=1,EventsCore=1,EraseFlash=none,JTAGAdapter=default" \
  --output-dir firmware/spy-cam/dist firmware/spy-cam
```

### 重新生成合并镜像

`dist\merge.bat` 用本文件夹里的几个独立文件生成 `spy-cam-merged.bin`，闪存模式固定为双线（DIO）：

```
esptool.exe --chip esp32s3 merge-bin --flash-mode dio --flash-freq 80m --flash-size 16MB -o spy-cam-merged.bin 0x0 spy-cam.ino.bootloader.bin 0x8000 spy-cam.ino.partitions.bin 0xe000 boot_app0.bin 0x10000 spy-cam.ino.bin
```

不要改成四线模式（QIO）：单独烧录各文件时用的是双线模式，两种烧法应当一致。

## 第一次上电：自检

1. 烧完固件，拔掉 USB-TTL，插好电池和 microSD 卡（FAT32，先在电脑上格式化一次），拨杆保持 **OFF**
2. 插上电池后 **10 秒内**快速拨两下：拨到 ON（不到 1 秒就拨回）→ OFF → 1 秒内再拨到 ON → 自检：录 10 秒 `/REC/TEST00000.AVI`，然后自动休眠
3. 拔卡插电脑，用 VLC 播放那个文件：有画面 = 整机 OK
4. 接着正常用：拨 ON 就录，拨 OFF 就停。平时直接拨 ON 一定是正常录制，不会误入自检

> **电池电压低时**：这块板没有欠压检测。电池放到约 3.4 V 以下，稳压器会跟着掉压，设备可能反复重启、录不进去——遇到这种情况直接换充满的电池。下一版硬件会加电池电压检测。

想看串口输出（排错用）：接上 USB-TTL，打开串口工具（115200），复位一下，正常会打印：

```
[spy-cam] boot
[sd] OK, 31910 MB, free 31900 MB
[cam] OK 720p MJPEG
[avi] /REC/VID00000.AVI 1280x720 @20fps
[main] RECORDING
```

## 常见问题

| 现象 | 原因 | 解决 |
|---|---|---|
| `[cam] NO PSRAM` | Tools 里 PSRAM 没选 OPI | 选 OPI PSRAM 重新烧 |
| `[cam] init failed: 0x105` (ESP_ERR_NO_MEM) | 同上，或摄像头排线没插好 | 检查 PSRAM 设置；重新插 J1 排线 |
| `[cam] init failed: 0x20004` | 摄像头没响应（SCCB 不通） | 检查 24P 排线方向、J1 是否焊好 |
| `[sd] mount failed` | 没卡 / 卡坏 / SDMMC 脚问题 | 换卡；用万用表量 J2 焊盘 |
| `[sd] low space` | 卡满了 | 换卡或删文件（留 64 MB 余量） |
| 上传时一直 `Connecting.....` | 没进下载模式 | 烧录命令运行中，把 EN 和 GND 短接一下；检查 TX/RX 是否接反 |
| 录出来的视频很快/很慢 | 弱光下曝光拉长 | 正常，固件用实测帧率回写，回放速度正确 |
| 开机就进下载模式、不录 | J4 的 RX 脚上接了会发数据的东西；或上次下载模式留下的 RTC 位没清 | 拔掉 USB-TTL 再上电；**断电重新上电**（不是按 EN） |
| 烧完后按 EN 不启动 | 同上，RTC 位按 EN 复位不清 | 断电重上电；如果每次都这样告诉 AI，固件里换别的进下载模式办法 |

## 引脚对照（config.h ↔ 原理图）

| 信号 | GPIO | KiCad 网络 |
|---|---|---|
| CAM_D0..D7 | 10, 8, 18, 17, 14, 13, 12, 11 | /CAM_D0../CAM_D7 |
| XCLK / PCLK / VSYNC / HREF | 16 / 15 / 6 / 7 | |
| SIOD / SIOC | 4 / 5 | CAM_SDA / CAM_SCL |
| PWDN / RESET | 9 / 3 | |
| SD CMD / CLK / D0..D3 | 38 / 39 / 40, 41, 2, 1 | /SD_CMD ... |
| 拨杆 | 42 | /SW_SIG（100k 上拉，ON = LOW） |
| 烧录 TX / RX | 43 / 44 | UART0（J4.2 / J4.3） |
