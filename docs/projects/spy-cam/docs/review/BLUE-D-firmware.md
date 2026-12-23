# 蓝军报告 D · 固件（spy-cam）

- 审查对象：`firmware/spy-cam/`（config.h、spy-cam.ino、camera.cpp/.h、recorder.cpp/.h、README.md、dist/）+ 原理图网表 `work/review-scratch/d.net`
- 基线：非 git 仓库；源码最后修改 2026-12-05 16:00:02，dist/*.bin 2026-12-05 16:01:52（晚于源码）
- **独立性声明**：两路固件子代理均因输出超限失败，本节由主代理审查，独立性较其他三路降级。
- 审查方式：逐文件通读 + 网表逐脚核对 + grep 取证；**未编译、未上实物**。

## 缺陷总表

| 编号 | 级别 | 定级依据 | 一句话 | 维度 | 位置（文件:行号） |
|---|---|---|---|---|---|
| D1 | 🟠 | 实测 | 换电池后第一次拨 ON 会被当成"自检"：只录 10 秒就休眠，用户以为在录其实没录 | 需求一致性 | spy-cam.ino:115-121 |
| D2 | 🟠 | 实测 | 自检文件实际叫 VID00000.AVI，三份文档都写 TEST00000.AVI，用户按文档找不到文件会误判整机坏了 | 文档一致性 | recorder.cpp:53 |
| D3 | 🟡 | 推理·待实测 | 没有低压检测：电池放到约 3.0 V 时会反复复位重试，直到保护板断电 | 错误处理 | spy-cam.ino:123 |
| D4 | 🟡 | 推理·待实测 | "待机 240 µA"没算每 0.5 s 定时唤醒的活动电流，且文档按 1000 mAh 电池算"4 个月"，实际电池是 300 mAh | 文档一致性 | spy-cam.ino:59 |
| D5 | 🟡 | 推理·待实测 | AVI 的 RIFF 长度字段比文件实际大小多 20 字节（按 256 算，应为 236） | 正确性 | recorder.cpp:43 |
| D6 | 🟡 | 推理·待实测 | SD 总线没有外部上拉，只靠 S3 内部约 45 kΩ 上拉，挑卡时有不稳定风险 | 架构/正确性 | d.net（/SD_CMD 仅 U1.31、J2.3） |
| D7 | 🟡 | 实测 | 分段时长文档互相矛盾：STATE.md 说每 30 分钟一段，代码和 README 是 5 分钟 | 文档一致性 | STATE.md:50 |
| D8 | 🟡 | 实测 | 注释称 GPIO2 是 strapping 脚，S3 的 strapping 脚是 GPIO0/3/45/46，注释误导 | 文档一致性 | config.h:27 |

🟡 修复方向：D3 下版加 ADC 分压测电池电压，低于 3.4 V 停录并休眠；D4 去掉定时轮询只留 GPIO 唤醒（或把轮询周期拉到 5 s 以上），文档按 300 mAh 重算；D5 把 256 改成 236；D6 下版在 CMD/D0~D3 加 10 kΩ 上拉；D7 统一 STATE.md 为 5 分钟；D8 改注释。

### D1 · 🟠 换电池后第一次拨 ON 只会录 10 秒自检

- **证据**：上电后若拨杆在 3 秒内一直是 OFF，就进入"自检待命"；之后第一次拨 ON 执行 `runSelfTest()`，录 10 秒后等待拨杆 OFF 并休眠。
- 复现命令：`grep -n "t0 < 3000\|g_selfTest" "C:/Users/HW/Desktop/HardWare/firmware/spy-cam/spy-cam.ino"`
  ```
  115:  while (millis() - t0 < 3000) { if (switchIsOn()) break; delay(20); }
  116:  g_selfTest = (millis() - t0 >= 3000);   // stayed OFF for the whole window -> next ON = self-test
  121:  if (g_selfTest && switchIsOn()) { g_selfTest = false; runSelfTest(); return; }
  ```
- **触发条件**：拨杆 OFF 时插上电池（这正是"换电使用"的标准动作：拆壳→拔旧电池→插新电池→拧回 4 颗螺丝，远超 3 秒），然后拨 ON。
- **后果**：设备只录一个 10 秒文件就休眠，没有任何灯或声音提示；用户以为在录，实际上什么都没录到。要再拨一次 OFF→ON 才真正开始录。
- **修复方向**：把自检触发条件改成不会在换电池时误触的手势，例如"上电后 1 秒内 ON→OFF→ON 快速拨两下"；正常路径下 OFF 超过 3 秒不再待命自检。

### D2 · 🟠 自检文件名与文档不符（VID 而非 TEST）

- **证据**：`startSegment()` 没有文件名参数，固定生成 `VID%05u.AVI`；全工程只有注释里出现 TEST。
- 复现命令：`grep -n "TEST\|VID%05u" "C:/Users/HW/Desktop/HardWare/firmware/spy-cam/recorder.cpp" "C:/Users/HW/Desktop/HardWare/firmware/spy-cam/spy-cam.ino" "C:/Users/HW/Desktop/HardWare/firmware/spy-cam/README.md" "C:/Users/HW/Desktop/HardWare/projects/spy-cam/output/ASSEMBLY.md"`
  ```
  recorder.cpp:53:  for(; next<65535; next++){ snprintf(_name,sizeof(_name),"%s/VID%05u.AVI",_dir,(unsigned)next); if(!_fs->exists(_name)) break; }
  spy-cam.ino:88:// Records a single 10-second /REC/TESTxxxx.AVI and goes back to sleep, so the user can verify
  README.md:95:2. 上电后**等 3 秒以上**再拨 ON → 自检：录 10 秒 `/REC/TEST00000.AVI`，然后自动休眠
  ASSEMBLY.md:70:5. 拨回 OFF，拔卡插电脑，`/REC/TEST00000.AVI` 应该能播
  ```
- **触发条件**：用户按 ASSEMBLY.md 第一次自检。
- **后果**：卡里只有 `VID00000.AVI`，找不到 `TEST00000.AVI`，零基础用户会判断"自检失败/板子坏了"。
- **修复方向**：`startSegment(const char* prefix)` 增加前缀参数，自检传 `"TEST"`；或把三份文档改成 VID。

## 引脚一致性核对（通过）

复现命令：`python "C:/Users/HW/Desktop/HardWare/projects/spy-cam/work/review-scratch/d-pins.py"`
```
/CAM_D0      J1.19, U1.18[IO10_18]      /SD_CMD      J2.3, U1.31[IO38_31]
/CAM_D1      J1.18, U1.12[IO8_12]        /SD_D2       J2.1, U1.38[IO2_38]
/CAM_PWDN    J1.20, U1.17[IO9_17]        /SW_SIG      R1.1, SW1.2, U1.35[IO42_35]
/PROG_RX     J4.3, U1.36[RXD0_36]        /PROG_EN     C7.1, J4.4, R2.2, U1.3[EN_3]
```
config.h 的 24 个引脚（摄像头 16、SD 6、拨杆 1、UART0 2）与网表逐脚一致；未使用 GPIO35/36/37（N16R8 Octal PSRAM 占用）和 GPIO45/46；GPIO3（CAM_RST）是 strapping 脚但默认上拉、摄像头复位释放，无影响。

## 维度覆盖声明

| 维度 | 结论 |
|---|---|
| 1 引脚一致性 | 已查，24/24 一致，未发现问题 |
| 2 需求一致性 | 已查：拨杆逻辑、5 分钟分段、64 MB 停录、自检均实现；D1 是自检触发条件与"换电使用"冲突 |
| 3 正确性/错误处理 | 已查：SD/摄像头/写入失败均走 `fatalRetry` 15 s 后重试，不会死循环撑满卡；无低压处理（D3）；`SD_MMC.begin` 第 4 参为 kHz 已落地（spy-cam.ino:33） |
| 4 数据完整性 | 已查：每秒回写 248 字节头并 flush（recorder.cpp:81）；idx1 仅干净关闭时写；掉电文件无索引但 RIFF/movi 长度每秒更新。**未实测**掉电文件能否被 VLC 播放 |
| 5 资源 | 已查：帧缓冲在 PSRAM（camera.cpp:26），idx 在 PSRAM（recorder.cpp:72）；File 在写失败路径关闭（recorder.cpp:69、78）；每段不重复 init 摄像头 |
| 6 烧录通道 | 已查：逻辑自洽（spy-cam.ino:22-29），flash.bat 接线与网表一致；**未上实物验证** |
| 7 构建产物 | 已查：dist/*.bin（16:01:52）晚于源码（16:00:02），未过期 |
| 8 文档一致性 | 已查：D2、D4、D7、D8 |
| 9 无网络代码 | 已查，grep WiFi/Bluetooth/http/WebServer 无命中 |

## 优先级路线图

- **P0（不改也能录，但第一次用就会困惑）**：D1、D2——固件小改 + 文档同步，烧录前改掉。
- **P1**：D3（低压处理）、D6（SD 上拉，下版硬件）。
- **P2**：D4、D5、D7、D8。

## 做得对的（保持）

- 引脚表与原理图完全一致，且避开了 N16R8 的禁区脚。
- AVI 头每秒回写、干净关闭才写 idx1，掉电最多丢最后一秒的帧计数。
- 没有任何网络/外传代码。
- 预编译镜像与源码时间线一致，flash.bat 接线说明正确。

## 未验证项

- "开机 2 秒收到串口同步包进下载模式"在实物上是否可行（README 已列为待验证）。
- OV2640 24P 模组的实际线序是否与 J1 一致（按 ESP32-CAM 标准线序设计，模组未到货）。
- SD 内部上拉对实际卡是否足够（D6）。
- 掉电（无 idx1）的 AVI 在 VLC/Windows 播放器中的表现（D5 相关）。
- 实际待机电流（D4）。
