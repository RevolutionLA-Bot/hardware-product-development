#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发布门禁：文件哈希 + 禁用版本 token + BOM/CPL 位号集合一致性。

用途：把"这一版到底该由哪些文件组成"固化成 release-manifest.json，
每次交付/打样前跑一遍，防止旧 Gerber、旧外壳、旧采购表混入。

清单示例见 assets/release-manifest.example.json。

用法：
    python release_gate.py release-manifest.json
    python release_gate.py release-manifest.json --root <项目根> --json
    python release_gate.py release-manifest.json --no-token-scan

退出码：全 PASS 返回 0，任一 FAIL 返回 1。
"""
import argparse
import csv
import fnmatch
import hashlib
import json
import os
import re
import sys

DEFAULT_EXTS = ('.md', '.txt', '.csv', '.json', '.yaml', '.yml', '.py',
                '.c', '.h', '.cpp', '.kicad_pcb', '.kicad_sch', '.net')
DEFAULT_SKIP_DIRS = ('.git', 'node_modules', '__pycache__', 'dist',
                     'archive', 'history', 'backup', '历史', '备份')
REF_COLS = ('designator', 'designators', 'ref', 'refs', 'refdes',
            'reference', '位号', '元件位号')
RANGE_RE = re.compile(r'^([A-Za-z]+)(\d+)\s*[-~]\s*(?:([A-Za-z]+))?(\d+)$')
REF_RE = re.compile(r'\b([A-Za-z]{1,3})(\d{1,4})\b')


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def is_binary(path):
    try:
        with open(path, 'rb') as f:
            return b'\x00' in f.read(2048)
    except OSError:
        return True


def walk_text(root, exts, skip_dirs, max_kb):
    skip_dirs = {d.lower() for d in skip_dirs}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d.lower() not in skip_dirs]
        for name in filenames:
            p = os.path.join(dirpath, name)
            if not name.lower().endswith(tuple(exts)):
                continue
            try:
                if os.path.getsize(p) > max_kb * 1024 or is_binary(p):
                    continue
            except OSError:
                continue
            yield p


def expand_refs(cell):
    out = set()
    for part in re.split(r'[,;，；/\s]+', cell.strip()):
        if not part:
            continue
        m = RANGE_RE.match(part)
        if m:
            p1, n1, p2, n2 = m.groups()
            prefix = p1
            if p2 and p2.upper() != p1.upper():
                continue
            start, end = int(n1), int(n2)
            if 0 <= end - start <= 500:
                out.update(f'{prefix}{i}' for i in range(start, end + 1))
            continue
        out.update(f'{p.upper()}{n}' for p, n in REF_RE.findall(part))
    return out


def read_ref_csv(path, col_hint=None):
    """读取 BOM/CPL 的位号列，返回 (set, 错误信息)。"""
    with open(path, 'r', encoding='utf-8-sig', errors='ignore', newline='') as f:
        rows = list(csv.reader(f))
    if not rows:
        return set(), '空文件'
    header_i, col = None, None
    for i, row in enumerate(rows[:30]):
        for j, cell in enumerate(row):
            key = cell.strip().lower()
            if col_hint and key == col_hint.strip().lower():
                header_i, col = i, j
                break
            if not col_hint and any(c in key for c in REF_COLS):
                header_i, col = i, j
                break
        if col is not None:
            break
    if col is None:
        return set(), '找不到位号列（可用 --bom-col/--cpl-col 指定）'
    refs = set()
    for row in rows[header_i + 1:]:
        if col < len(row):
            refs |= expand_refs(row[col])
    return refs, '' if refs else '位号列为空'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('manifest')
    ap.add_argument('--root', default=None)
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--no-token-scan', action='store_true')
    ap.add_argument('--case-sensitive', action='store_true')
    ap.add_argument('--ext', default=','.join(DEFAULT_EXTS))
    ap.add_argument('--max-file-kb', type=int, default=4096)
    ap.add_argument('--bom-col', default=None)
    ap.add_argument('--cpl-col', default=None)
    args = ap.parse_args()

    mpath = os.path.abspath(args.manifest)
    root = os.path.abspath(args.root or os.path.dirname(mpath))
    with open(mpath, 'r', encoding='utf-8') as f:
        man = json.load(f)

    checks = []  # (name, pass, detail)

    # 1) 文件存在 + 哈希
    files = man.get('files', {})
    if not files:
        checks.append(('发布清单含文件', False, 'files 为空'))
    for rel, meta in files.items():
        p = rel if os.path.isabs(rel) else os.path.join(root, rel)
        if not os.path.isfile(p):
            checks.append((f'文件存在: {rel}', False, '缺失'))
            continue
        expect = (meta or {}).get('sha256', '') if isinstance(meta, dict) else str(meta)
        got = sha256(p)
        ok = (not expect) or got.lower() == expect.lower()
        checks.append((f'SHA256: {rel}', ok,
                       '未提供期望值，仅记录' if not expect else
                       (f'{got[:12]}…' if ok else f'实测 {got[:12]}… ≠ 清单 {expect[:12]}…')))
    # 清单自身不参与 token 扫描
    checks.append(('发布清单版本号', bool(man.get('rev')), str(man.get('rev', ''))))

    # 2) 禁用 token 扫描
    if not args.no_token_scan:
        tokens = [t for t in man.get('forbidden_tokens', []) if t]
        skip_dirs = tuple(man.get('exclude_dirs', [])) + DEFAULT_SKIP_DIRS
        exts = tuple(x.strip() for x in args.ext.split(',') if x.strip())
        hits = []
        for p in walk_text(root, exts, skip_dirs, args.max_file_kb):
            if os.path.abspath(p) == mpath:
                continue
            try:
                with open(p, 'r', encoding='utf-8', errors='ignore') as f:
                    for ln, line in enumerate(f, 1):
                        hay = line if args.case_sensitive else line.lower()
                        for t in tokens:
                            needle = t if args.case_sensitive else t.lower()
                            if needle in hay:
                                hits.append((os.path.relpath(p, root), ln, t))
                                if len(hits) >= 50:
                                    break
                        if len(hits) >= 50:
                            break
            except OSError:
                continue
            if len(hits) >= 50:
                break
        detail = '无' if not hits else '; '.join(
            f'{p}:{ln} 含 {t}' for p, ln, t in hits[:10])
        if len(hits) > 10:
            detail += f' …共 {len(hits)} 处'
        checks.append(('当前口径无禁用版本 token', not hits, detail))

    # 3) BOM/CPL 位号集合
    bom_rel, cpl_rel = man.get('bom_csv'), man.get('cpl_csv')
    bom = cpl = None
    if bom_rel:
        p = os.path.join(root, bom_rel)
        bom, err = read_ref_csv(p, args.bom_col) if os.path.isfile(p) else (set(), '缺失')
        checks.append(('BOM 位号可解析', bool(bom), err or f'{len(bom)} 个'))
    if cpl_rel:
        p = os.path.join(root, cpl_rel)
        cpl, err = read_ref_csv(p, args.cpl_col) if os.path.isfile(p) else (set(), '缺失')
        checks.append(('CPL 位号可解析', bool(cpl), err or f'{len(cpl)} 个'))
    if bom and cpl:
        only_bom, only_cpl = sorted(bom - cpl), sorted(cpl - bom)
        checks.append(('BOM/CPL 位号集合一致', not only_bom and not only_cpl,
                       f'仅BOM={only_bom[:8]} 仅CPL={only_cpl[:8]}'))
    expect_refs = man.get('refs')
    if expect_refs:
        for name, s in (('BOM', bom), ('CPL', cpl)):
            if s:
                checks.append((f'{name} 位号数={expect_refs}', len(s) == int(expect_refs),
                               f'{len(s)}'))

    ok_all = all(ok for _, ok, _ in checks)
    if args.json:
        print(json.dumps({'manifest': mpath, 'rev': man.get('rev'),
                          'checks': [{'name': n, 'pass': bool(ok), 'detail': d}
                                     for n, ok, d in checks],
                          'pass': ok_all}, ensure_ascii=False, indent=2))
    else:
        print(f'发布门禁: {os.path.basename(mpath)}  rev={man.get("rev", "?")}  root={root}')
        print('-' * 72)
        for name, ok, detail in checks:
            print(f'  {"PASS" if ok else "FAIL"}  {name:42s} {detail}')
        npass = sum(1 for _, ok, _ in checks if ok)
        print(f'\n发布门禁 {npass}/{len(checks)} PASS')
    sys.exit(0 if ok_all else 1)


if __name__ == '__main__':
    main()