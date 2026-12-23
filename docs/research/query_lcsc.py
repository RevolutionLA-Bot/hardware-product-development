#!/usr/bin/env python3
"""批量查询立创/嘉立创料号：是否基础库(basic)、价格、库存等。"""
import json
import sys
import time
import urllib.parse
import urllib.request

BASE = "https://jlcsearch.tscircuit.com/api/search"

PARTS = """
C16133 C52923 C1555 C2286 C72043 C151983 C8598 C396643 C47647 C165948
C124359 C239062 C262276 C85840 C38117 C8545 C15127 C423262 C423299 C11702
C25744 C23186 C247100 C338650 C318884 C12044 C2892669 C2157792 C128413 C78988
C90465 C29175 C347457 C2913202 C181780 C364577 C32346
""".split()

TARGET = {
    "C16133": "100uF 钽电容 CASE-B", "C52923": "10uF 0402", "C1555": "22pF 0402",
    "C2286": "LED 红 0603", "C72043": "LED 绿 0603", "C151983": "ESD二极管 SOD-523",
    "C8598": "肖特基 B5819W SOD-123", "C396643": "IR LED 850nm 0603",
    "C47647": "JST-PH 2P 座", "C165948": "USB-C 母座 16P", "C124359": "2x10 排针 2.54",
    "C239062": "1.25mm 2P 座", "C262276": "FFC 24P 0.5mm 座", "C85840": "磁珠 0805 220R",
    "C38117": "电感 10uH SWPA4030", "C8545": "2N7002 SOT-23", "C15127": "AO3401A SOT-23",
    "C423262": "976k 0402", "C423299": "215k 0402", "C11702": "1k 0402",
    "C25744": "10k 0402", "C23186": "5.1k 0603", "C247100": "2.43R 0805",
    "C338650": "轻触开关 90度", "C318884": "轻触开关 TS-1187A",
    "C12044": "TP4057 充电IC SOT23-6", "C2892669": "XC6206-2.8V LDO SOT-23",
    "C2157792": "PCF85063 RTC SO-8", "C128413": "SN74LVC1G373 SOT23-6",
    "C78988": "SY8089 DCDC SOT23-5", "C90465": "PIR AS312", "C29175": "RT9166-1.2V LDO",
    "C347457": "AP1511B SOT23-6", "C2913202": "ESP32-S3-WROOM-1-N16R8",
    "C181780": "MT9284-28J SOT23-6", "C364577": "LTR-303ALS 环境光",
    "C32346": "32.768kHz 晶振",
}


def query(part):
    url = f"{BASE}?q={urllib.parse.quote(part)}&full=true&limit=5"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        data = json.load(r)
    comps = data.get("components", [])
    for c in comps:
        if "C" + str(c.get("lcsc", "")) == part:
            return c
    return comps[0] if comps else None


def main():
    results = []
    for i, p in enumerate(PARTS, 1):
        try:
            c = query(p)
            if not c:
                print(f"{i:2d}/{len(PARTS)} {p:9s} NOT FOUND", flush=True)
                results.append((p, TARGET.get(p, ""), "?", "?", "?", "NOT FOUND"))
                continue
            is_basic = c.get("is_basic")
            pref = c.get("is_preferred")
            price = c.get("price")
            stock = c.get("stock")
            mfr = c.get("mfr", "")
            desc = c.get("description", "")
            tag = "BASIC " if is_basic else "EXTEND"
            print(
                f"{i:2d}/{len(PARTS)} {p:9s} {tag} pref={pref} price={price} stock={stock} | {TARGET.get(p,'')} | {mfr} {desc[:45]}",
                flush=True,
            )
            results.append(
                (p, TARGET.get(p, ""), "是" if is_basic else "否", "是" if pref else "否",
                 price, f"{mfr} {desc}")
            )
        except Exception as e:
            print(f"{i:2d}/{len(PARTS)} {p:9s} ERROR {e}", flush=True)
            results.append((p, TARGET.get(p, ""), "?", "?", "?", f"ERROR {e}"))
        time.sleep(0.45)

    print("\n===== SUMMARY TABLE =====")
    print(f"{'料号':<11}{'用途':<26}{'基础库':<8}{'优选':<6}{'单价$'}")
    for r in results:
        print(f"{r[0]:<11}{r[1]:<26}{r[2]:<8}{r[3]:<6}{r[4]}")


if __name__ == "__main__":
    main()
