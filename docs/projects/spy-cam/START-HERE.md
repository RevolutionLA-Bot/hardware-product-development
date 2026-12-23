# spy-cam 微型隐蔽摄像机 —— 从这里开始（2026-12-13 迁入本工作区）

本工程从旧开发机导出后并入工作区，现位于 `C:\Users\LA-GPT\Desktop\HardWare\Projects\spy-cam`。
原始导出压缩包与旧机器 AGENTS.md 存档在 `HardWare\_archive\`。

## 目录

```
Projects/spy-cam/
├── STATE.md                        ★ 先读这个：当前阶段、已做决定、下一步、已知问题
├── spy-cam.kicad_pro/.sch/.pcb     KiCad 10 工程（打开 .kicad_pro）
├── fp-lib-table + footprints/      工程封装库
├── docs/review/                    各轮评审报告与回复
├── enclosure/                      外壳 FreeCAD 源文件（v7a5 下壳 / v7b7 上盖 / v7.1 装配）
├── output/                         当前交付物（Gerber v6、BOM/CPL、板子 STEP、外壳 v7.2 STL/STEP、文档）
├── work/                           中间文件：scripts/、dfm/、enclosure/、backup-*/、archive/、superseded/
└── firmware/spy-cam/               固件（Arduino 源码 + dist/ 免安装烧录包）
    └── dist/                       预编译合并镜像、esptool.exe、flash.bat、merge.bat
```

## 本机继续开发需要

- **KiCad 10**：本机为华秋 10.0.7（`HardWare\_toolchain\tools\KiCad-HuaQiu-10.0.7-2\bin\kicad.exe`），打开 `spy-cam.kicad_pro`
- **FreeCAD 1.1**（可选，改外壳用）：`HardWare\_toolchain\tools\FreeCAD-1.1.4\`；重建脚本 `work/enclosure/build_v7.py`
- **CH340 驱动**（烧录用，Windows 一般自动装）
- **VLC**（播放录出来的 MJPEG-AVI 验证）

## 快速掌握现状

1. 读 `STATE.md`（当前阶段 = 9 固件 bring-up；摄像头 12-15 到货自检；外壳 v7.2 运输中）。
2. 烧录注意：**板子没引出 IO0**，烧录要短接模块 U1.27（IO0）焊盘到屏蔽罩 + EN(J4.4)+GND 复位进下载模式；细节见 STATE 12-13 记录与 `firmware/spy-cam/README.md`。
3. 已知硬件问题（下一版改板）：**J3 PH2.0 防呆与脚序相反**（本板须把电池插头翻转插入）；**摄像头必须用"ESP32-CAM 兼容"24P 模组**（通用裸模组线序不同、缺三路电源，不能用）。
