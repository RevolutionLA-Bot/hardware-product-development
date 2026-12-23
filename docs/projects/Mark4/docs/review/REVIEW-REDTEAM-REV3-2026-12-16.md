# spy-cam2 蓝军复审报告（rev3，2026-12-16）

> 角色：独立评审方（只读）。对象：`rev3` 整改后的原始产物；不采信 `RESPONSE-REDTEAM-REV2-2026-12-16.md` 的自述，全部现场复跑/复算。
> 快照：`audit/manifests/release-manifest.json` rev 20261216-rev3（16 个文件哈希逐个复算 **全部匹配**）；`output/fab/spy-cam2-final.zip` 仍为 f589b52e（与 rev2 相同，PCB/制造包未再改动）。

## 0. 结论

| 项 | 结论 |
|---|---|
| 上轮 7 条残项 | **6 条实证关闭**（R2-01、R2-02、R2-04、R2-05、R2-06 中的门禁/文档部分、R2-07）；R2-03 为“按实改文档 + 接受风险”，属实 |
| 新发现 | **1 条 S2 固件缺陷**（R3-01：看门狗已启用但 OFF 浅睡循环不喂狗，待机期可能周期性复位） |
| PCB / 制造包 | **可下单**（按用户已知情接受“无独立 KiCad DRC”为前提；门禁已如实 SKIP，不再有假 PASS） |
| 外壳 v5 + 加长帽 v5.1 | **结构断言通过**，可做 FDM 试装；最终结构仍待 M-04（模组实测 + 用户确认 ID → v6） |
| 成品可用 | 未验证（固件仍未上真机；首件按 `docs/DVT-CHECKLIST.md`） |

一句话：**这一轮整改是实的——门禁不再撒谎、拨杆帽两处都伸出外壁 2.1 mm、看门狗/欠压休息真的写进代码、SSOT 与项目状态已同步。剩下一个我自己查出来的固件小坑（看门狗在待机浅睡循环里没喂）需要补一行再编译；其余是明示的接受项和实物验证。**

## 1. 上轮残项复核

| ID | 复核结果 | 现场证据 |
|---|---|---|
| R2-01 V-01 | **关闭** | `find *.kicad_pcb` 在项目内为 0；占位板已移到 `HardWare/_archive/spy-cam2-placeholder-import-test.kicad_pcb`；`_aihw/bin/hw.py` 加护栏（superseded/_archive 或 0 footprint → SKIP）；`hw.py gates .` → **11/11 非失败、0 FAIL**，DRC 行如实 `SKIP 未找到 .kicad_pcb`；`project.json` 已更新（stage 3 / rev rev2 / design+release 指针 / 12 条 accepted_risks / 需求状态） |
| R2-02 M-03 | **关闭（待试装）** | v5.1 两枚帽：`lever-cap-v51-sw1.stl` 局部 ymax 10.51 → 世界舌尖 **40.10**；`sw2` ymax 9.70 → **40.10**；外壁 38.0 → **伸出 2.10 mm**（两处一致）；内槽改 2.0 mm + 底部 1.6 mm 卡口 + 4.3 mm 盲孔止挡；`check_v5.py` 新增 `tip_worst ≥ 39.5` 断言并通过，且 `old_cap_counterexample_fails`（旧帽 37.74 < 39.5）**按预期 FAIL**；帽与壳 0 重叠（窗口贯通） |
| R2-03 N-01 | **关闭（按实改文档 + 接受）** | 板未改（zip 哈希不变）；`docs/ICD.md:84` 已改为“C27 距 U4 约 10.4 mm；C24/C25 约 57–61 mm、C26 约 65 mm，属折衷，下版改进”；`project.json.accepted_risks` 登记“N-01 音频去耦折衷” |
| R2-04 固件 | **关闭（代码实锤）** | `spy-cam2.ino:145-161`：`ESP_RST_BROWNOUT` → 浅睡 60 s；`esp_task_wdt_config_t{30000ms, panic=true}` → `esp_task_wdt_init`，失败回退 `reconfigure` → `esp_task_wdt_add(NULL)`；loop 182/191 行 `esp_task_wdt_reset()`；`firmware/dist`、`firmware/build` 的 bin 均为 1 090 832 B、sha `18f561547570…`（与 manifest 一致） |
| R2-05 文档/SSOT | **关闭** | `docs/netlist_v4.csv` 存在且与 PCB 网表 `spy-cam2-net.net` 逐脚一致（60 网 / 233 脚 / **0 差异**）；`check_pinmap.py:14` 已指向 v4，29/29；`assert_power.py docs/netlist_v4.csv` ok；ICD 机械段已写侧窗/加长帽 2.1 mm/咬合 4.2 mm；RTM 与 DVT A4 的“6 mm”已改“4.2 mm”；旧外壳 v1–v4 已归档到 `_archive/spy-cam2-old-enclosure-v1-v4/` |
| R2-05 门禁 STL | **关闭** | 底壳让位孔改为贯通底面后重建：base 连通 28190/28190、非流形 0；门禁 3 个 STL 全 PASS；我的独立射线：boss 轴 (6.37,8.81) 仅实心 11.6–17.7（即 0–11.6 与 17.7–24.2 为通孔），壁点 (0.8,19) 底壳止于 24.2、上盖 24.2–25.33 → **base∩lid=0** |
| R2-07 BOM_v5 | **关闭** | 末尾 5 行已改回 `Comment=项目名`、Designator/Footprint/LCSC 空、备注在最后一列；`check_assembly.py` 57 位号一一对应；门禁 BOM/CPL 57=57 PASS |
| 回归 | **未回退** | 制造包 zip 哈希与 rev2 相同（f589b52e），139 唯一孔/57 位号/电源断言等上轮结论继续有效 |

## 2. 新发现问题

### R3-01（S2）看门狗已启用，但 OFF 浅睡循环不喂狗 → 待机时可能周期性复位

- **现象**：`setup()` 已 `esp_task_wdt_add(NULL)`（30 s 超时、`trigger_panic=true`）。`loop()` 在 `powerOffStable()` 分支调用 `lightSleepUntilOn()`（123–132 行），其 `while(!leverOn(SW_PWR_PIN)){ esp_light_sleep_start(); delay(5); }` **没有任何 `esp_task_wdt_reset()` 或 `esp_task_wdt_delete()`**；全文件 `esp_task_wdt_reset()` 只在 182/191 行（主循环路径）。
- **影响**：
  - 若 IDF 的 TWDT 在浅睡期间暂停计时：每次 0.5 s 唤醒后忙等 5 ms，活跃时间约 1% 占空比，累计约 30 s / 1% ≈ **50 分钟**后触发 panic 复位；复位原因不是 BROWNOUT，不会进 60 s 休息，LED 会闪一下后重新进睡眠。
  - 若 TWDT 跨浅睡继续计时：关拨杆后约 **30 s** 就会复位一次。
  - 无论哪种，都是“关机待机时周期性重启”，与 K4/待机预期不符；不丢数据（此时未录像），但属于必须修的固件缺陷。
- **修复（二选一，改完重编译并更新 manifest）**：
  1. 在 `lightSleepUntilOn()` 的 while 循环体里加 `esp_task_wdt_reset();`（唤醒后喂狗）；或
  2. 进入浅睡前 `esp_task_wdt_delete(NULL);`，`leverOn` 为真退出后 `esp_task_wdt_add(NULL);`。
  （`fatalRetry()` 15 s < 30 s、欠压休息在 `wdt_add` 之前，均无此问题。）
- **验收**：拨到“关”静置 ≥ 60 min，串口/灯无复位（或复现问题→修复后 60 min 不出现）；DVT 清单加一项“待机 60 分钟不复位”。

## 3. 仍未闭环（明示，均为已知项）

1. **无独立 KiCad DRC**：已如实 SKIP 并写入 `project.json.accepted_risks`；下单前要么人工用 KiCad 有头导入 `work/verify/ad/.../PCB1.pcbdoc` 跑一次，要么由用户明确接受。
2. **M-04 结构 ID**：v5 仍是竖放模组/26 mm/平端面 + 假设相机尺寸；等模组到货实测 + 用户确认“平放+斜切面+22 mm”后建 v6。**当前 v5/v5.1 只能算试装件，不是最终外壳。**
3. **N-01/N-02/F-05**：音频去耦折衷、MIC1 长线、无测试点——已入接受风险，下版改。
4. **DVT**：固件未上真机；`docs/DVT-CHECKLIST.md`（建议补 A5：待机 60 min 不复位）到货后按序执行。
5. 小提示：底壳固定柱的让位孔现在贯通底面（4×Ø1.6），会从底面看到 4 个小孔；这是消除内部封闭腔的结果，可接受，介意可在 v6 补盲盖/贴片。

## 4. 放行口径

- **设计闭环（可签字）**：PCB/制造包（rev2，哈希 f589b52e）—— 关闭；v5 外壳 + v5.1 帽结构断言 —— 关闭（试装件）；固件代码 —— 补 R3-01 后关闭。
- **可打样**：PCB 可下单（条件：用户接受无独立 DRC）；外壳可 FDM 试装（非最终 ID）；固件补 R3-01 后烧录并按 DVT 清单执行。
- **成品可用**：未验证（未贴片/未上电/未试装）。

## 5. 复核命令与输出摘要

```text
hw.py gates . → 11/11 非失败、0 FAIL（DRC 如实 SKIP；3 个 STL PASS；BOM/CPL 57=57；固件 bin 18f561547570；发布门禁 18/18）
check_pinmap.py → 29/29（读 docs/netlist_v4.csv）
assert_power.py docs/netlist_v4.csv output/fab/spy-cam2-net.net → ok / ok
check_assembly.py docs/BOM_v5.csv output/fab/spy-cam2-pos.csv 100 28 → 57 designators；inside
netlist_v4 ⇄ spy-cam2-net.net（自写）：60 网 / 233 脚 / 0 差异
manifest rev3：16 文件 mismatch/missing = 0；zip sha f589b52e（未变）
STL v5：base 连通 28190/28190、lid 17036/17036、非流形 0；boss 轴 [(11.6,17.7)]；壁点 base→24.2 / lid 24.2→25.33
拨杆帽 v5.1：sw1/sw2 世界舌尖均 40.10（伸出 2.10 mm）；check_v5 lever_reach PASS + old_cap_counterexample_fails PASS
固件 grep：esp_task_wdt_init/reconfigure/add 在 157–160 行；BROWNOUT_REST_MS 在 148–151 行使用；
          esp_task_wdt_reset 仅 182/191 行（lightSleepUntilOn 循环内无 → R3-01）
```

*评审人：蓝军（独立只读）· 2026-12-16 · 前两轮报告 `REVIEW-REDTEAM-2026-12-16.md`、`REVIEW-REDTEAM-REV2-2026-12-16.md` 继续有效。*
