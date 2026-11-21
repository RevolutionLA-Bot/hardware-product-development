#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通用 STL 几何独立复核模板（水密 / 单一连通 / even-odd 截面 / 包络 / 干涉）。

设计意图：不信任生成脚本的内部形状，直接读导出的 STL，用与建模不同的方法
独立复核。even-odd 截面法能穿透"STL 内部重复面骗过点射线"的问题：重复面只
产生成对重合线段，判内外时成对抵消，不会凭空造出实体。

用法（作为模板，需按项目改配置区）：
    python stl_section_audit.py <part.stl> [old_bad_sample.stl]
    python stl_section_audit.py <lower.stl> --overlap <upper.stl>
    python stl_section_audit.py <part.stl> --json

配置区说明：
    PROBES    — (x, y, z, expect_solid, label)；expect_solid=True 表示该点
                截面内必须有料，False 表示必须是孔/空腔。
    OLD_PROBE — 坏样本反证探针：同一判据测旧版必须得到相反结论。
    SHELL_CONNECTIVITY — 是否做单一壳体 BFS（默认 True）。
    OVERLAP_STEP / OVERLAP_Z_LEVELS — 干涉采样的网格步长与层数（粗查，非证明）。

原理：
    section(): 三角面与 z=常数平面求交线段集合。
    inside():  从点向右水平射线，穿过的线段数奇数=点在截面内（even-odd）。
    nonmanifold_edges(): 每条边使用次数必须为 2（水密）+ 顶点 BFS 连通（单壳）。
    overlap(): 在两者包围盒交集内按网格采样，统计同时位于两个实体内的点。

退出码：全 PASS 返回 0，任一 FAIL 返回 1。
"""
import json
import os
import re
import struct
import sys
from collections import Counter, defaultdict


# ============ 配置区（按项目修改）============
# 探针：(x, y, z, expect_solid, label)
# 例：螺柱分段孔——孔底以下实心、引导孔内空、咬合环带有料、让位段贯通
PROBES = [
    # (2.2, 12.0, 10.2, True,  '孔底以下轴线实心(盲孔非通孔)'),
    # (2.2, 12.0, 12.0, False, '引导孔内为空'),
    # (3.4, 12.0, 14.5, True,  '咬合环带有料'),
    # (2.2, 12.0, 16.5, False, '让位段贯通'),
]
# 坏样本反证：(x, y, z, expect_on_OLD, label)
OLD_PROBE = None   # (2.2, 12.0, 10.2, False, '反证:旧版同点必须是通孔')
SHELL_CONNECTIVITY = True
OVERLAP_STEP = 1.5        # mm，干涉粗查网格步长
OVERLAP_Z_LEVELS = 12     # 干涉粗查层数
# ==========================================


VRE = re.compile(r'^\s*vertex\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)')


def read_stl(path):
    """读 STL，返回三角面列表 [(p0,p1,p2), ...]；自动识别二进制/ASCII。"""
    with open(path, 'rb') as f:
        head = f.read(84)
        if len(head) < 84:
            raise ValueError(f'文件过短: {path}')
        f.seek(0)
        size = os.path.getsize(path)
        n = struct.unpack('<I', head[80:84])[0]
        if 84 + n * 50 == size:
            f.read(84)
            tris = []
            for _ in range(n):
                v = struct.unpack('<12fH', f.read(50))
                tris.append((tuple(v[3:6]), tuple(v[6:9]), tuple(v[9:12])))
            return tris
    # ASCII
    tris, cur = [], []
    with open(path, 'r', errors='ignore') as f:
        for line in f:
            m = VRE.match(line)
            if m:
                cur.append(tuple(float(x) for x in m.groups()))
                if len(cur) == 3:
                    tris.append(tuple(cur))
                    cur = []
    if not tris:
        raise ValueError(f'无法解析 STL: {path}')
    return tris


def bbox(tris):
    xs = [p[0] for t in tris for p in t]
    ys = [p[1] for t in tris for p in t]
    zs = [p[2] for t in tris for p in t]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def nonmanifold_edges(tris):
    """返回 (非流形边数, 连通顶点数, 总顶点数, 多壳体标志)。"""
    e = Counter()
    adj = defaultdict(list)
    for a, b, c in tris:
        for p, q in ((a, b), (b, c), (c, a)):
            pk = tuple(round(t, 4) for t in p)
            qk = tuple(round(t, 4) for t in q)
            e[tuple(sorted((pk, qk)))] += 1
            adj[pk].append(qk)
            adj[qk].append(pk)
    nm = sum(1 for v in e.values() if v != 2)
    if not adj:
        return nm, 0, 0, 1
    seen, stack = set(), [next(iter(adj))]
    while stack:
        v = stack.pop()
        if v in seen:
            continue
        seen.add(v)
        stack.extend(adj[v])
    ncomp_bad = 0 if len(seen) == len(adj) else 1
    return nm, len(seen), len(adj), ncomp_bad


def section(tris, z):
    """求 z 平面与全部三角面的交线段集合。"""
    segs = []
    for a, b, c in tris:
        pts = []
        for p, q in ((a, b), (b, c), (c, a)):
            zp, zq = p[2], q[2]
            if (zp < z <= zq) or (zq < z <= zp):
                t = (z - zp) / (zq - zp)
                pts.append((p[0] + t * (q[0] - p[0]),
                            p[1] + t * (q[1] - p[1])))
        if len(pts) == 2:
            segs.append((pts[0], pts[1]))
    return segs


def inside(segs, x, y):
    """even-odd 判点 (x,y) 是否在截面内（有料）。"""
    cnt = 0
    for (x1, y1), (x2, y2) in segs:
        if (y1 > y) != (y2 > y):
            xi = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if xi > x:
                cnt += 1
    return cnt % 2 == 1


def overlap_count(tris_a, tris_b, step=OVERLAP_STEP, z_levels=OVERLAP_Z_LEVELS):
    """在 A/B 包围盒交集内粗采样，统计同时位于两个实体内部的点。

    这是粗查（用于发现明显穿插），不是干涉证明；结果 >0 必须人工复核。
    """
    (ax0, ay0, az0), (ax1, ay1, az1) = bbox(tris_a)
    (bx0, by0, bz0), (bx1, by1, bz1) = bbox(tris_b)
    x0, y0, z0 = max(ax0, bx0), max(ay0, by0), max(az0, bz0)
    x1, y1, z1 = min(ax1, bx1), min(ay1, by1), min(az1, bz1)
    if x1 <= x0 or y1 <= y0 or z1 <= z0:
        return 0, 0
    hits = total = 0
    for k in range(z_levels):
        z = z0 + (z1 - z0) * (k + 0.5) / z_levels
        sa, sb = section(tris_a, z), section(tris_b, z)
        if not sa or not sb:
            continue
        x = x0 + step * 0.5
        while x < x1:
            y = y0 + step * 0.5
            while y < y1:
                total += 1
                if inside(sa, x, y) and inside(sb, x, y):
                    hits += 1
                y += step
            x += step
    return hits, total


def main():
    argv = sys.argv[1:]
    overlap_path = None
    if '--overlap' in argv:
        i = argv.index('--overlap')
        if i + 1 < len(argv):
            overlap_path = argv[i + 1]
        del argv[i:i + 2]
    as_json = '--json' in argv
    args = [a for a in argv if not a.startswith('--')]
    if not args:
        print(__doc__)
        sys.exit(2)
    stl_path = args[0]
    old_path = args[1] if len(args) > 1 else None

    tris = read_stl(stl_path)
    (x0, y0, z0), (x1, y1, z1) = bbox(tris)
    nm, nv, na, ncomp = nonmanifold_edges(tris)
    checks = [
        ('水密(非流形边=0)', nm == 0, f'{nm}'),
        ('STL 非空', len(tris) > 0, f'{len(tris)} facets'),
    ]
    if SHELL_CONNECTIVITY:
        checks.append(('单一壳体(连通BFS)', ncomp == 0,
                       f'连通顶点={nv}/{na}'))

    for x, y, z, want, label in PROBES:
        got = inside(section(tris, z), x, y)
        checks.append((label, got == want,
                       f'{"有料" if got else "空"} / 期望{"有料" if want else "空"}'))

    if old_path and OLD_PROBE:
        x, y, z, want_old, label = OLD_PROBE
        got = inside(section(read_stl(old_path), z), x, y)
        checks.append((label, got == want_old,
                       f'旧版{"有料" if got else "空"} / 期望{"有料" if want_old else "空"}'))

    overlap_hits = None
    if overlap_path:
        hits, total = overlap_count(tris, read_stl(overlap_path))
        overlap_hits = hits
        checks.append(('包围盒交集内无共同实体采样点', hits == 0,
                       f'命中 {hits}/{total} 采样点'))

    ok_all = all(ok for _, ok, _ in checks)
    if as_json:
        print(json.dumps({
            'file': stl_path,
            'facets': len(tris),
            'z_range': [z0, z1],
            'bbox': [[x0, y0, z0], [x1, y1, z1]],
            'checks': [{'name': n, 'pass': bool(ok), 'detail': d}
                       for n, ok, d in checks],
            'overlap_hits': overlap_hits,
            'pass': ok_all,
        }, ensure_ascii=False, indent=2))
    else:
        print(f'{os.path.basename(stl_path)}: {len(tris)} facets, '
              f'非流形边={nm}, 连通顶点={nv}/{na}, 多壳体={ncomp}')
        print(f'  bbox=({x0:.2f},{y0:.2f},{z0:.2f})..({x1:.2f},{y1:.2f},{z1:.2f}), '
              f'z 范围 {z1 - z0:.2f} mm')
        print('-' * 64)
        for label, ok, detail in checks:
            print(f'  {"OK  " if ok else "FAIL"}  {label:36s} {detail}')
        npass = sum(1 for _, ok, _ in checks if ok)
        print(f'\n独立 STL 复核 {npass}/{len(checks)} 通过')
    sys.exit(0 if ok_all else 1)


if __name__ == '__main__':
    main()