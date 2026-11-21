#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通用硬件设计现场核验骨架（现场重跑 + 第一性原理断言 + 坏样本反证）。

这是模板，不是可直接运行的具体审计。按项目替换为实际的：
  - TOOL 路径、输入文件路径、期望值（从 datasheet/公式算，不写死结论）；
  - 各 check_* 函数体；
  - 关键断言配坏样本反证。

三条铁律（写每条断言时自检）：
  1. 现场实测：每次运行都调工具重导，不读自己上次写的 JSON；
  2. 第一性原理：期望值从 datasheet/几何公式算，不硬编码结论数字；
  3. 坏样本反证：旧版坏样本跑同一判据必须 FAIL，否则判据失效。

严禁：
  - 无条件 PASS：rec("xxx=44", True)
  - 写死期望值：把结论数字直接塞进断言
  - 空转检查：条件不满足时不建实体仍打印 0

退出码：全 PASS 返回 0，任一 FAIL 返回 1。
"""
import os
import sys
import json
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
# TOOL = r'<path/to/kicad-cli.exe>'   # 按项目配置
# BOARD = os.path.join(HERE, 'design.kicad_pcb')

RESULTS = []


def rec(name, cond, detail=''):
    """统一记录一条断言结果。"""
    RESULTS.append((name, bool(cond), detail))
    print(f'  {"PASS" if cond else "FAIL"}  {name}' + (f'  [{detail}]' if detail else ''))
    return cond


# ---------- 现场重跑工具（示例：kicad-cli ERC/DRC）----------
def rerun_cli(tag, cmd, parse_fn):
    """每次运行都现场调用工具，解析结果并记录。不读历史 JSON。"""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        ok, detail = parse_fn(r)
        rec(f'现场重跑 {tag}', ok, f'exit={r.returncode}; {detail}')
        return ok
    except Exception as ex:
        rec(f'现场重跑 {tag}', False, f'异常 {ex}')
        return False


def check_erc_drc():
    """示例分节：现场跑 ERC/DRC，断言 0 error。按项目实现 parse。"""
    # 示例（伪代码，需按项目填）：
    # out = os.path.join(tempfile.mkdtemp(), 'erc.rpt')
    # rerun_cli('ERC', [TOOL, 'sch', 'erc', '-o', out, SCH], parse_erc)
    # rec('ERC error=0', err_count == 0, f'{err_count} error')
    pass


# ---------- 第一性原理断言示例 ----------
def check_derived_dimension(measured, datasheet_edges):
    """期望值从 datasheet 公式算，不写死。例：中心距 = 内缘距 + 脚宽。"""
    expected = sum(datasheet_edges)      # 不写 14.6，而是 12.6 + 2.0
    rec('固定脚中心距=原厂公式', abs(measured - expected) < 0.05,
        f'实测 {measured:.3f} / 公式 {expected:.3f}')


# ---------- 坏样本反证示例 ----------
def check_with_bad_sample(judge_fn, new_sample, old_bad_sample, expect_new, expect_old):
    """同一判据：新版必须为 expect_new，旧版坏样本必须为 expect_old。"""
    got_new = judge_fn(new_sample)
    got_old = judge_fn(old_bad_sample)
    rec('判据对新版结论正确', got_new == expect_new,
        f'得到 {got_new} / 期望 {expect_new}')
    rec('反证:旧版坏样本结论相反', got_old == expect_old,
        f'得到 {got_old} / 期望 {expect_old}')


# ---------- 一致性比对示例（现场重导逐字节）----------
def check_regenerated_consistency(pkg_path, regenerate_fn, norm_fn):
    """现场从当前设计重导制造文件，与交付包逐字节比对（归一化时间戳后）。"""
    tmp = tempfile.mkdtemp()
    regenerated = regenerate_fn(tmp)
    same = all(norm_fn(pkg_path[n]) == norm_fn(regenerated[n]) for n in pkg_path)
    rec('交付包=现场重导(逐字节)', same, f'{len(pkg_path)} 文件')


# ---------- 固件协同检查示例 ----------
def check_firmware_pinmap(netlist_pins, firmware_pins):
    """netlist_pins/firmware_pins: {signal: pin}；逐项比对，不靠人眼。

    至少覆盖：摄像头数据/时钟/同步、SD SPI、USB、按键、LED、PWDN/RESET。
    建议从网表与固件头文件分别解析生成，禁止手抄。
    """
    diffs = {k: (netlist_pins.get(k), firmware_pins.get(k))
             for k in set(netlist_pins) | set(firmware_pins)
             if netlist_pins.get(k) != firmware_pins.get(k)}
    rec('固件引脚映射=网表', not diffs, f'差异 {diffs or "无"}')


def check_config_consistency(config_values):
    """config_values: {配置项: [值1, 值2, 值3]}；例如 defaults/sdkconfig/build 头文件。"""
    bad = {k: v for k, v in config_values.items() if len(set(v)) > 1}
    rec('配置文件多处一致', not bad, f'不一致 {bad or "无"}')


# ---------- 发布门禁 ----------
def check_release_gate(manifest_path):
    """调用 release_gate.py：哈希 + 禁用 token + BOM/CPL 位号集合。"""
    gate = os.path.join(os.path.dirname(__file__), 'release_gate.py')
    try:
        r = subprocess.run([sys.executable, gate, manifest_path],
                           capture_output=True, text=True, timeout=120)
        tail = (r.stdout or '').strip().splitlines()[-1:] or ['']
        rec('发布门禁', r.returncode == 0, tail[0])
        return r.returncode == 0
    except Exception as ex:
        rec('发布门禁', False, f'异常 {ex}')
        return False


def main():
    print('MiniCam 风格现场核验（模板）')
    check_erc_drc()
    # 按项目添加各分节：
    #   check_netlist_vs_pcb()       网表逐节点
    #   check_bom_cpl_pcb()          位号三方一致
    #   check_real_geometry()        真实几何（包络体/焊盘/贴边）
    #   check_gerber_drill()         现场重导 + 钻孔
    #   check_firmware_pinmap()      固件映射 = 网表
    #   check_config_consistency()   defaults/sdkconfig/build 三处一致
    #   check_release_gate()         发布清单哈希 + 旧 token + 位号集合
    #   check_enclosure_stl()        STL 水密/截面（见 stl_section_audit.py）

    npass = sum(1 for _, ok, _ in RESULTS if ok)
    n = len(RESULTS)
    print('-' * 56)
    print(f'核验结果 {npass}/{n} PASS')
    for name, ok, detail in RESULTS:
        if not ok:
            print(f'  FAILED: {name}  {detail}')
    sys.exit(0 if npass == n else 1)


if __name__ == '__main__':
    main()
