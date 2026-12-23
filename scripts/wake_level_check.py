#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""低功耗唤醒电平静态检查模板（真值表，带反证自测）。

问题：`while (armed) { esp_light_sleep_start(); }` 如果 armed 状态的电平已经等于
`gpio_wakeup_enable(pin, GPIO_INTR_LOW/HIGH_LEVEL)` 的触发电平，浅睡会立即返回，
循环退化成 delay 空转——"开而不录/待机"永远跑活动电流（30–50 mA）。

做法（不跑板子，静态解析源码）：
  1. 从 config.h / .ino 读 `#define XXX_PIN n` 与 `#define XXX_ON_LEVEL 0|1`；
  2. 找每个 `gpio_wakeup_enable((gpio_num_t)PIN, GPIO_INTR_{LOW,HIGH}_LEVEL)`；
  3. 取它后面紧跟的 `while(条件) { ... esp_light_sleep_start ... }`；
  4. 从条件里推 armed 状态时 PIN 的电平：
       leverOn(PIN)  → armed 时 PIN = ON_LEVEL
       !leverOn(PIN) → armed 时 PIN = 1 - ON_LEVEL
  5. armed 电平 == 触发电平 → FAIL（唤醒条件在入睡前已满足）。

用法：  python wake_level_check.py [config.h] [firmware.ino ...]
        python wake_level_check.py --selftest
退出码：全 PASS 返回 0，任一 FAIL 返回 1。
"""
import os
import re
import sys
import tempfile


def parse_text(text):
    """返回 (defines, findings)，findings = [(pin, trigger, armed_level_or_None, cond)]。"""
    defines = {m.group(1): int(m.group(2)) for m in re.finditer(r'#define\s+(\w+)\s+(\d+)\b', text)}
    on_level = 0
    for k in ('SW_ON_LEVEL',):
        if k in defines:
            on_level = defines[k]
    findings = []
    for m in re.finditer(r'gpio_wakeup_enable\s*\(\s*\(gpio_num_t\)\s*(\w+)\s*,\s*GPIO_INTR_(LOW|HIGH)_LEVEL\s*\)', text):
        pin, trig = m.group(1), (0 if m.group(2) == 'LOW' else 1)
        armed = None
        cond = ''
        seg = text[m.end():m.end() + 4000]
        wm = re.search(r'while\s*\(', seg)
        if wm:
            i = wm.end(); depth = 1; j = i
            while j < len(seg) and depth > 0:
                if seg[j] == '(':
                    depth += 1
                elif seg[j] == ')':
                    depth -= 1
                j += 1
            cond = seg[i:j - 1].strip().replace('\n', ' ')
            body = seg[j:j + 400]
            if 'esp_light_sleep_start' in body:
                present = bool(re.search(r'(?<![!])\bleverOn\s*\(\s*' + re.escape(pin) + r'\s*\)', cond))
                negated = bool(re.search(r'!\s*leverOn\s*\(\s*' + re.escape(pin) + r'\s*\)', cond))
                if present and not negated:
                    armed = on_level
                elif negated and not present:
                    armed = 1 - on_level
        findings.append((pin, trig, armed, cond))
    return defines, findings


def check_file(path):
    text = open(path, encoding='utf-8', errors='replace').read()
    defines, findings = parse_text(text)
    results = []
    for pin, trig, armed, cond in findings:
        if armed is None:
            results.append((False, '?', pin, trig, None, cond, '无法从 while 条件推断 armed 电平（人工核对）'))
            continue
        ok = (armed != trig)
        results.append((ok, 'stead', pin, trig, armed, cond,
                        'armed=IO%s 触发=%s -> %s' % ('LOW' if armed == 0 else 'HIGH', 'LOW' if trig == 0 else 'HIGH',
                                                      'ok（相反）' if ok else 'FAIL：armed 时唤醒条件已满足，浅睡立即返回')))
    # 清理提示：该文件里 gpio_wakeup_enable 过的 pin 是否有对应 disable
    warns = []
    for pin in sorted({f[0] for f in findings}):
        if ('gpio_wakeup_disable' not in text) or (pin not in text.split('gpio_wakeup_disable', 1)[-1][:4000] if 'gpio_wakeup_disable' in text else True):
            warns.append('未见 gpio_wakeup_disable(%s)（多唤醒源残留风险，醒来后应清理）' % pin)
    return results, warns


def report(paths):
    ok_all = True
    for p in paths:
        res, warns = check_file(p)
        print('== %s  (%d wakeup sources)' % (p, len(res)))
        for ok, _, pin, trig, armed, cond, msg in res:
            print('  %s %-12s trig=%s armed=%s | while(%s) | %s'
                  % ('PASS' if ok else 'FAIL', pin, 'LOW' if trig == 0 else 'HIGH',
                     '?' if armed is None else ('LOW' if armed == 0 else 'HIGH'), cond[:80], msg))
            ok_all &= ok
        for w in warns:
            print('  WARN', w)
    return 0 if ok_all else 1


BAD = '''#define SW_PWR_PIN 21
#define SW_REC_PIN 44
#define SW_ON_LEVEL 0
static void standbyUntilRecOrOff(){
  pinMode(SW_PWR_PIN, INPUT_PULLUP); pinMode(SW_REC_PIN, INPUT_PULLUP);
  gpio_wakeup_enable((gpio_num_t)SW_REC_PIN, GPIO_INTR_LOW_LEVEL);   // record ON = low
  gpio_wakeup_enable((gpio_num_t)SW_PWR_PIN, GPIO_INTR_LOW_LEVEL);   // BUG: OFF = HIGH, not low
  esp_sleep_enable_gpio_wakeup();
  while(!leverOn(SW_REC_PIN) && leverOn(SW_PWR_PIN)){
    esp_light_sleep_start(); esp_task_wdt_reset(); delay(5);
  }
  gpio_wakeup_disable((gpio_num_t)SW_REC_PIN);
  gpio_wakeup_disable((gpio_num_t)SW_PWR_PIN);
}
'''
GOOD = BAD.replace('gpio_wakeup_enable((gpio_num_t)SW_PWR_PIN, GPIO_INTR_LOW_LEVEL);   // BUG: OFF = HIGH, not low',
                   'gpio_wakeup_enable((gpio_num_t)SW_PWR_PIN, GPIO_INTR_HIGH_LEVEL);  // power OFF = pulled HIGH')


def selftest():
    d = tempfile.mkdtemp(prefix='wake_lvl_')
    bad = os.path.join(d, 'bad.ino'); good = os.path.join(d, 'good.ino')
    open(bad, 'w', encoding='utf-8').write(BAD)
    open(good, 'w', encoding='utf-8').write(GOOD)
    rc_bad = report([bad]); rc_good = report([good])
    ok = (rc_bad == 1) and (rc_good == 0)
    print('selftest: buggy sample rc=%d (must be 1), fixed sample rc=%d (must be 0) -> %s'
          % (rc_bad, rc_good, 'OK' if ok else 'BROKEN'))
    return 0 if ok else 1


def main():
    args = sys.argv[1:]
    if args and args[0] == '--selftest':
        sys.exit(selftest())
    if not args:
        # 默认：从当前目录向上找 firmware/*/config.h + *.ino（模板，按项目改）
        hits = []
        for root, _, files in os.walk('.'):
            for f in files:
                if f == 'config.h' or f.endswith('.ino'):
                    hits.append(os.path.join(root, f))
        args = hits[:4]
    if not args:
        print(__doc__); sys.exit(2)
    sys.exit(report(args))


if __name__ == '__main__':
    main()
