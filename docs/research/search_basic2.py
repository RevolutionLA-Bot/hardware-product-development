#!/usr/bin/env python3
"""第二轮：寻找充电IC/连接器等的基础库候选。"""
import json
import time
import urllib.parse
import urllib.request

BASE = "https://jlcsearch.tscircuit.com/api/search"

QUERIES = [
    "Battery Charger", "battery management", "Li-ion charger", "Lithium Battery Charger",
    "TP4056 SOP8", "MCP73831", "BQ24040", " charging IC", "充电管理",
    "Micro SD Card Connector", "SD Card", "TF Card", "microSD socket",
    "FPC 24P", "FFC/FPC 24", "24P 0.5mm 连接器",
    "USB C 16P female", "TYPE-C 16P", "USB2.0 Type-C",
    "PH-2P JST", "JST PH 2", "1.25mm 2P connector",
    "磁珠 0805 600R", "2N7002", "AO3401", "SS14", "1N5819",
    "ESP32-S3-WROOM-1-N8R2", "ESP32-S3-MINI-1-N8",
]


def search(q, limit=50):
    url = f"{BASE}?q={urllib.parse.quote(q)}&full=true&limit={limit}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r).get("components", [])


for q in QUERIES:
    try:
        comps = search(q)
        basics = [c for c in comps if c.get("is_basic")]
        print(f"\n=== {q} === (total {len(comps)}, basic {len(basics)})")
        for c in basics[:15]:
            print(f"  C{c.get('lcsc')}  {c.get('mfr','')[:30]:<30} {c.get('package',''):<16} ${c.get('price')} | {c.get('description','')[:60]}")
    except Exception as e:
        print(f"\n=== {q} === ERROR {e}")
    time.sleep(0.4)
