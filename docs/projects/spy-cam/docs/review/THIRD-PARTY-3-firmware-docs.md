# 第三方复核 3 · 固件与文档（2026-12-06）

- 对象：`firmware/spy-cam/`（config.h、spy-cam.ino、recorder.cpp/.h 12-05 23:20；dist 23:24）及 `STATE.md`、`output/README.md`、`output/ASSEMBLY.md`、固件 README。
- **独立性声明**：三个固件复核子代理均因输出超限失败，本节由主代理完成；主代理同时是固件蓝军报告的作者，独立性降级。所有结论基于当场读取的代码与命令输出。

## 第一部分：蓝军意见逐项验证

| 编号 | 蓝军意见 | 验证结果 | 证据 |
|---|---|---|---|
| D1 | 换电池后首次 ON 被当成自检 | ✅ 已改：自检改为开机 10 秒内"ON<0.8 s→OFF→1 s 内再 ON"手势 | [spy-cam.ino:116](file:///C:/Users/HW/Desktop/HardWare/firmware/spy-cam/spy-cam.ino#L116) |
| D2 | 自检文件名 VID 而非 TEST | ✅ 已改 | [recorder.cpp:53](file:///C:/Users/HW/Desktop/HardWare/firmware/spy-cam/recorder.cpp#L53)、[spy-cam.ino:75](file:///C:/Users/HW/Desktop/HardWare/firmware/spy-cam/spy-cam.ino#L75) |
| D3 | 无低压处理 | ✅ 文档已写明低压反复重启风险（硬件推迟到下一版） | ASSEMBLY.md:105、固件 README:100 |
| D4 | 待机电流/电池容量措辞 | ✅ 改为"估算值、未实测"，按 300 mAh 说明 | ASSEMBLY.md:104 |
| D5 | RIFF 长度多 20 字节 | ✅ 已改为 `_moviBytes+236+(8+16f)`，按 AVI 结构独立核算正确 | recorder.cpp:43 |
| D6 | SD 无外部上拉 | ⏭ 推迟到下一版硬件（已记录） | STATE.md:98 |
| D7 | 分段时长文档矛盾 | ✅ 统一为 5 分钟 | STATE.md、ASSEMBLY.md:85 |
| D8 | GPIO2 strapping 注释 | ✅ 已改 | config.h |

## 场景走读（D1）

复现命令：`grep -n "sawShortOn\|SELFTEST" "C:/Users/HW/Desktop/HardWare/firmware/spy-cam/spy-cam.ino"`
```
117:  for(uint32_t t0=millis(); millis()-t0<SELFTEST_WINDOW_MS;){
119:      if(sawShortOn && millis()-tOff<SELFTEST_OFF_MAX_MS){ g_selfTest=true; break; }
121:      while(switchIsOn() && millis()-tOn<SELFTEST_ON_MAX_MS) delay(10);
122:      if(switchIsOn()) break;
123:      sawShortOn=true; tOff=millis();
125:      if(sawShortOn && millis()-tOff>=SELFTEST_OFF_MAX_MS) break;
```

| 场景 | 结果 | 依据 |
|---|---|---|
| (a) OFF 上电，3 秒后拨 ON 并保持 | ✅ 正常录制 | 第 121–122 行：ON 满 0.8 s 即退出手势检测 |
| (b) 开机时拨杆已 ON | ✅ 正常录制；启动多等约 0.8 s（另有开机 2 s 的下载监听） | 同上 |
| (c) ON 0.5 s→OFF→0.5 s 后 ON | ✅ 进自检 | 第 119 行 |
| (d) ON 0.3 s→OFF→2 s 后 ON | ✅ 不自检，OFF 稳定后休眠，下次 ON 正常录 | 第 125 行 |
| (e) 自检结束后 | ✅ 等 OFF 后休眠，再 ON 正常录 | 第 106–107 行 |
| (f) 10 秒窗口到期 | ✅ 手势检测关闭 | 第 117 行循环结束 |
| (g) 中间状态 | ⚠️ 见 T3-1 | 第 133 行 |

## 第二部分：新发现

| 编号 | 级别 | 定级依据 | 一句话 | 维度 | 位置（文件:行号） |
|---|---|---|---|---|---|
| T3-1 | 🟡 | 推理·待实测 | 手势的第二次 ON 若短于约 60 ms 就拨回 OFF，自检标志会残留，下一次 ON（哪怕是几小时后）会误录 10 秒自检而不是正常录制 | 正确性 | spy-cam.ino:133-134 |

修复方向：进入 `switchOffStable()` 分支前加 `g_selfTest=false;`（或在该分支里清除标志）。

## 其余核对

- 编译产物：`dist/spy-cam.ino.bin`（23:24:01）、`spy-cam-merged.bin`（23:24:27）晚于全部源码（23:20）；`work/fw-rebuild3.log` 中 warning 0 条、`compile_exit=0`。
- TEST 文件名 `TEST%05u.AVI` 符合 8.3 格式；编号计数器在 TEST/VID 间共用且跳过已存在文件，不会覆盖旧文件。
- 文档：BOM 开关为 MST-12D18G4 / C49023767；ASSEMBLY.md:24、75 与固件 README:24、96 的自检步骤与代码一致。
- RESPONSE 引用的 `work/review-fix/firmware-grep-evidence.txt` 等 5 个证据文件均存在。

## 第三部分：发布门结论

- 固件与文档的整改属实，可以随板烧录；T3-1 为低概率边界，建议顺手修。
- 保留意见：固件从未上实物；"串口同步包进下载模式"、自检手势的实际手感、低压重启均未实测。
