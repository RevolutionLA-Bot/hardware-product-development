#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""光学窗 / FOV 射线断言模板（带反证自测）。

用途：验证"镜头前表面 → 外壳外表面"这段里，视场锥（FOV）是否被壳/盖挡住，
并断言镜头凹深（recess）上限。与生成器无关：直接读导出的二进制 STL。

配置区（按项目改）：
    STL_FILES    外壳/上盖等 STL 列表（多个件按并集处理）
    LENS_ORIGIN  镜头前表面中心 (x, y, z)，mm（外壳坐标系）
    AXIS         光轴方向单位向量（如 (1,0,0) 水平向前；或 (0,0,1) 朝上）
    UP / SIDE    与光轴正交的两个方向（竖直/水平）
    HALF_V / HALF_H  垂直/水平视场半角（度）。4:3 传感器：tan(h)=tan(diag)*4/5, tan(v)=tan(diag)*3/5
    MAX_RECESS   镜头前表面到外壳外表面的最大允许距离（mm，建议 <=3.5）
    RECESS       实际凹深（mm，用于断言）；WINDOW_R 端面处窗半径（用于余量倍数）
    STEP / T_MAX 射线步长 / 最大追踪距离

原理：
    从 LENS_ORIGIN 沿 8 条视场边缘方向（垂直 ±、水平 ±、4 角）发射射线，
    与 STL 三角面做 Möller–Trumbore 求交；在 t ∈ (eps, T_MAX) 内命中任何
    三角面即判该方向被挡。另算余量倍数 = WINDOW_R / (RECESS * tan(最大半角))。

用法：
    python fov_ray_assert.py                 # 按配置区跑
    python fov_ray_assert.py --selftest      # 合成"有缝/无缝"两套网格反证判据有效

退出码：全 PASS 返回 0，任一 FAIL 返回 1。
"""
import math
import os
import struct
import sys
import tempfile

# ---------------- 配置区（按项目改） ----------------
STL_FILES = []                       # 例：['enclosure/mark4-base-v6.stl', 'enclosure/mark4-lid-v6.stl']
LENS_ORIGIN = (0.0, 0.0, 0.0)        # 镜头前表面中心
AXIS = (1.0, 0.0, 0.0)              # 光轴（水平向前）
UP = (0.0, 0.0, 1.0)                # 竖直方向
SIDE = (0.0, 1.0, 0.0)              # 水平方向
HALF_V = 20.0                        # 垂直视场半角（度） 62° 对角 4:3 → 约 20°
HALF_H = 26.0                        # 水平视场半角（度） → 约 26°
MAX_RECESS = 3.5                     # 凹深上限（mm）
RECESS = 2.6                         # 实际凹深（mm）
WINDOW_R = 5.0                       # 端面处窗半径（mm）
MARGIN_MIN = 2.0                     # 余量倍数下限
STEP = 0.25                          # 射线采样步长（mm）
T_MAX = 60.0                         # 最大追踪距离（mm）


def read_stl(path):
    """读 STL（ASCII 或二进制都支持），返回 [(v0, v1, v2), ...]。"""
    raw = open(path, 'rb').read()
    if raw[:5].lower() == b'solid' and b'facet' in raw[:2000]:
        import re as _re
        out = []
        cur = []
        for m in _re.finditer(rb'vertex\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)', raw):
            cur.append((float(m.group(1)), float(m.group(2)), float(m.group(3))))
            if len(cur) == 3:
                out.append((cur[0], cur[1], cur[2])); cur = []
        return out
    tris = []
    n = struct.unpack('<I', raw[80:84])[0]
    data = raw[84:84 + n * 50]
    for i in range(n):
        off = i * 50 + 12
        vals = struct.unpack('<9f', data[off:off + 36])
        tris.append(((vals[0], vals[1], vals[2]), (vals[3], vals[4], vals[5]), (vals[6], vals[7], vals[8])))
    return tris


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def ray_hits_triangle(origin, d, v0, v1, v2, t_min=1e-3, t_max=1e9):
    """Möller–Trumbore。返回命中 t 或 None。"""
    e1 = _sub(v1, v0)
    e2 = _sub(v2, v0)
    p = _cross(d, e2)
    det = _dot(e1, p)
    if abs(det) < 1e-12:
        return None
    inv = 1.0 / det
    tv = _sub(origin, v0)
    u = _dot(tv, p) * inv
    if u < -1e-9 or u > 1 + 1e-9:
        return None
    q = _cross(tv, e1)
    v = _dot(d, q) * inv
    if v < -1e-9 or u + v > 1 + 1e-9:
        return None
    t = _dot(e2, q) * inv
    if t <= t_min or t >= t_max:
        return None
    return t


def trace(tris, origin, d, t_max):
    """沿方向 d 追踪：命中返回最近 t，否则 None。先做包围盒粗筛。"""
    best = None
    for (v0, v1, v2) in tris:
        t = ray_hits_triangle(origin, d, v0, v1, v2, 1e-3, t_max if best is None else best)
        if t is not None:
            best = t
    return best


def build_rays(half_v, half_h):
    """8 条视场边缘方向：垂直 ±、水平 ±、4 角。"""
    tv = math.tan(math.radians(half_v))
    th = math.tan(math.radians(half_h))
    a, u, s = AXIS, UP, SIDE
    rays = []
    for name, coef in (('v+', (1, tv, 0)), ('v-', (1, -tv, 0)), ('h+', (1, 0, th)), ('h-', (1, 0, -th)),
                       ('c++', (1, tv, th)), ('c+-', (1, tv, -th)), ('c-+', (1, -tv, th)), ('c--', (1, -tv, -th))):
        d = tuple(a[i] * coef[0] + u[i] * coef[1] + s[i] * coef[2] for i in range(3))
        n = math.sqrt(_dot(d, d))
        rays.append((name, tuple(x / n for x in d)))
    return rays


def run(tris, lens, half_v, half_h, t_max, window_r=None, recess=None, margin_min=None):
    rays = build_rays(half_v, half_h)
    blocked = []
    for name, d in rays:
        t = trace(tris, lens, d, t_max)
        if t is not None:
            blocked.append('%s@t=%.2f' % (name, t))
    ok = not blocked
    margin = None
    if window_r is not None and recess is not None:
        margin = window_r / (recess * max(math.tan(math.radians(half_v)), math.tan(math.radians(half_h))))
        if margin_min is not None and margin < margin_min:
            ok = False
    return ok, blocked, margin, len(rays)


def box_tris(x0, x1, y0, y1, z0, z1):
    """轴对齐长方体 → 12 个三角形。"""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    q = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    tris = []
    for a, b, c, d in q:
        tris.append((v[a], v[b], v[c]))
        tris.append((v[a], v[c], v[d]))
    return tris


def selftest():
    """合成两套网格反证判据：有开口 → PASS；开口太小 → FAIL。"""
    ok_all = True
    # 墙板 x∈[2.6, 4.2]，中间留方孔半宽 w（四周曲线用 4 个盒子围出方形通道）
    def make_plate(w):
        x0, x1 = 2.6, 4.2
        big = 30.0
        return (box_tris(x0, x1, -big, -w, -big, big) +   # 下
                box_tris(x0, x1, w, big, -big, big) +     # 上
                box_tris(x0, x1, -w, w, w, big) +         # 前
                box_tris(x0, x1, -w, w, -big, -w))        # 后
    lens = (0.0, 0.0, 0.0)
    # 视场半角 20/26，recess 2.6 → 最大半展 2.6*tan(26°)=1.27；w=3.0 通，w=0.5 挡
    ok_good, blk_good, _, _ = run(make_plate(3.0), lens, 20, 26, 20)
    ok_bad, blk_bad, _, _ = run(make_plate(0.5), lens, 20, 26, 20)
    ok_all &= (ok_good is True) and (ok_bad is False) and len(blk_bad) > 0
    print('selftest good sample (slit w=3.0): %s %s' % ('PASS' if ok_good else 'FAIL', blk_good))
    print('selftest bad  sample (slit w=0.5): %s %s  (must FAIL)' % ('PASS' if ok_bad else 'FAIL', blk_bad[:4]))
    # 余量倍数反证：窗半径 5 / (2.6 * tan26°) = 3.94 → PASS；窗半径 1.2 → 0.95 < 2 → FAIL
    _, _, m1, _ = run(make_plate(3.0), lens, 20, 26, 20, window_r=5.0, recess=2.6, margin_min=2.0)
    ok_m1 = m1 is not None and m1 >= 2.0
    _, _, m2, _ = run(make_plate(3.0), lens, 20, 26, 20, window_r=1.2, recess=2.6, margin_min=2.0)
    ok_m2 = m2 is not None and m2 >= 2.0
    ok_all &= ok_m1 and (not ok_m2)
    print('selftest margin window_r=5.0 -> %.2fx (%s); window_r=1.2 -> %.2fx (%s, must FAIL)'
          % (m1, 'ok' if ok_m1 else 'bad', m2, 'ok' if ok_m2 else 'bad'))
    return 0 if ok_all else 1


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--selftest':
        sys.exit(selftest())
    if not STL_FILES:
        print('请在配置区填写 STL_FILES 后再运行（或 --selftest）'); sys.exit(2)
    tris = []
    for f in STL_FILES:
        if not os.path.exists(f):
            print('MISSING', f); sys.exit(2)
        tris.extend(read_stl(f))
    ok, blocked, margin, nrays = run(tris, LENS_ORIGIN, HALF_V, HALF_H, T_MAX, WINDOW_R, RECESS, MARGIN_MIN)
    print('STL:', ', '.join(STL_FILES), '| triangles', len(tris))
    print('%s FOV rays: %d 条边缘射线，遮挡 %d %s' % ('PASS' if not blocked else 'FAIL', nrays, len(blocked), blocked[:8]))
    print('%s recess %.2f mm (上限 %.2f)' % ('PASS' if RECESS <= MAX_RECESS else 'FAIL', RECESS, MAX_RECESS))
    print('%s margin %.2fx (窗半径 %.1f / (凹深 %.1f × tan%.0f°)，下限 %.1fx)'
          % ('PASS' if margin >= MARGIN_MIN else 'FAIL', margin, WINDOW_R, RECESS, max(HALF_V, HALF_H), MARGIN_MIN))
    ok = ok and RECESS <= MAX_RECESS
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
