# 蓝军复审（REV3）整改响应（2026-12-16，rev4）

对应 `docs/review/REVIEW-REDTEAM-REV3-2026-12-16.md`。上轮 7 条残项：6 条实证关闭 + R2-03 按实改文档；本轮仅 1 条新缺陷。

| ID | 整改 | 证据 | 状态 |
|---|---|---|---|
| R3-01 看门狗浅睡不喂 | `spy-cam2.ino` 第 130 行 `lightSleepUntilOn()` 循环内加 `esp_task_wdt_reset()`；第 138 行 `fatalRetry()` 循环内同样加（虽 15 s < 30 s，一并加固）；主循环 182/191 行保留 | 重编译通过：1,090,438 B（34%）/ 94,288（28%）；`firmware/spy-cam2/dist` 与 `firmware/build` bin 同步（新 sha）；`grep esp_task_wdt_reset` = 130/138/182/191 四行 | 已改并验证编译；待 DVT A5 实测（待机 60 min 不复位） |

## 同步更新

- `docs/DVT-CHECKLIST.md` 新增 **A5**：电源拨杆拨到“关”静置 ≥60 分钟无复位。
- `firmware/spy-cam2/README.md` 整改说明补“浅睡循环内喂狗”。
- `docs/VERIFICATION.md` §9；`STATE.md`；发布清单 **rev 20261216-rev4**。
- 制造包 zip 哈希未变（f589b52e），PCB 结论沿用 rev2。
- `hw.py gates .` 与 `release_gate.py` 已按新清单重跑通过（见 `audit/reports/` 最新报告）。

## 仍未闭环（与 REV3 报告第 3 节一致）

1. 无独立 KiCad DRC（门禁如实 SKIP；待人工复核或用户接受）。
2. M-04 结构 ID 待模组实测 + 用户确认 → v6。
3. N-01/N-02/F-05 为已接受的下版改进。
4. DVT（含新增 A5）到货后按清单执行。
