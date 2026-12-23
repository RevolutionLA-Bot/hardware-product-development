#!/usr/bin/env python3
"""按关键词搜索立创料库，筛选出基础库(is_basic=True)的候选料号。"""
import json
import time
import urllib.parse
import urllib.request

BASE = "https://jlcsearch.tscircuit.com/api/search"

QUERIES = [
    ("ESP32-S3 WROOM", "ESP32-S3-WROOM"),
    ("ESP32-S3 通用", "ESP32-S3"),
    ("ESP32-S3 MINI", "ESP32-S3-MINI"),
    ("ESP32-C3 MINI", "ESP32-C3-MINI"),
    ("microSD 卡座", "Micro SD Card"),
    ("microSD 卡座2", "TF卡座"),
    ("microSD 卡座3", "SD卡座"),
    ("FFC 24P 0.5", "FFC 24P 0.5mm"),
    ("FFC 24P 通用", "AFC01-S24FCC"),
    ("USB-C 16P", "TYPE-C-31-M-12"),
    ("USB-C 16P 通用", "USB-C 16P"),
    ("USB-C  receptacle", "USB Type-C 16P"),
    ("TP4056", "TP4056"),
    ("TP4057", "TP4057"),
    ("充电IC", "Li-ion 充电"),
    ("ME6211 3.3", "ME6211C33"),
    ("XC6206 3.3", "XC6206-3.3V"),
    ("AMS1117-3.3", "AMS1117-3.3"),
    ("LDO 3.3V", "3.3V LDO SOT-23"),
    ("轻触开关", "TS-1187A"),
]


def search(q, limit=30):
    url = f"{BASE}?q={urllib.parse.quote(q)}&full=true&limit={limit}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r).get("components", [])


for label, q in QUERIES:
    print(f"\n===== {label}  (q={q}) =====")
    try:
        comps = search(q)
        basics = [c for c in comps if c.get("is_basic")]
        others = [c for c in comps if not c.get("is_basic")]
        if basics:
            print("  [基础库]")
            for c in basics[:12]:
                print(f"    C{c.get('lcsc')}  {c.get('mfr','')[:28]:<28} {c.get('package',''):<14} ${c.get('price')} | {c.get('description','')[:55]}")
        if others:
            print(f"  [扩展库 {len(others)} 个，仅列前6]")
            for c in others[:6]:
                print(f"    C{c.get('lcsc')}  {c.get('mfr','')[:28]:<28} {c.get('package',''):<14} ${c.get('price')} | {c.get('description','')[:55]}")
        if not basics and not others:
            print("  (无结果)")
    except Exception as e:
        print(f"  ERROR {e}")
    time.sleep(0.5)
