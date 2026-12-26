#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 硬件工程工具包（stdlib only）。

命令：
  hw doctor                 检查 KiCad/FreeCAD/ESP-IDF/Python/MCP 环境
  hw new <name>             从模板新建项目
  hw gates <project>        现场跑 ERC/DRC/Gerber/钻孔/BOM/CPL/STL/发布清单
  hw manifest <project>     生成 release-manifest.json（SHA256）
  hw status <project>       查看阶段、需求、上次门禁结果
  hw report <project>       汇总最新门禁与发布清单为 Markdown

设计原则：
  - 每次运行都现场调用工具，不读历史结论；
  - 期望值来自文件/公式，不写死项目数字；
  - 失败不阻断其他检查，最后统一汇总；任一 FAIL 退出码 1。
"""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from datetime import datetime
from pathlib import Path

HOME = Path.home()
AIHW = Path(__file__).resolve().parent.parent


def _detect_workspace():
    """工作区根：HW_WORKSPACE > 本文件上两级 > 旧机默认路径。"""
    env = os.environ.get('HW_WORKSPACE')
    if env and Path(env).is_dir():
        return Path(env)
    if (AIHW / '_toolchain').is_dir() or (AIHW.parent / '_toolchain').is_dir():
        return AIHW.parent
    return HOME / 'Desktop' / 'HardWare'


WORKSPACE = _detect_workspace()
SKILL_DIRS = (HOME / '.qoder-cn' / 'skills', HOME / '.agents' / 'skills',
              HOME / '.workbuddy' / 'skills')
SKILL_SCRIPTS = next(
    (d / 'hardware-product-development' / 'scripts' for d in SKILL_DIRS
     if (d / 'hardware-product-development' / 'scripts').exists()),
    SKILL_DIRS[0] / 'hardware-product-development' / 'scripts')
REPO_SCRIPTS = Path(os.environ.get('HW_REPO_SCRIPTS') or
                    WORKSPACE / 'Projects' / 'hardware-product-development' / 'scripts')
TOOLCHAIN = Path(os.environ.get('HW_TOOLCHAIN') or WORKSPACE / '_toolchain')
VERSION = '1.0.0'


# ---------------------------------------------------------------- utils
def now():
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def stamp():
    return datetime.now().strftime('%Y%m%d-%H%M%S')


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def run(cmd, cwd=None, timeout=300):
    t0 = time.time()
    try:
        p = subprocess.run([str(c) for c in cmd], cwd=str(cwd) if cwd else None,
                           capture_output=True, text=True, timeout=timeout,
                           encoding='utf-8', errors='replace')
        return p.returncode, (p.stdout or '') + (p.stderr or ''), time.time() - t0
    except Exception as e:
        return 127, f'{type(e).__name__}: {e}', time.time() - t0


def find_kicad_cli():
    for cand in (os.environ.get('KICAD_CLI'), shutil.which('kicad-cli')):
        if cand and Path(cand).exists():
            return Path(cand)
    base = TOOLCHAIN / 'tools'
    for pat in ('KiCad-*/bin/kicad-cli.exe', 'KiCad-*/bin/kicad-cli'):
        hits = sorted(base.glob(pat))
        if hits:
            return hits[0]
    return None


def find_freecadcmd():
    for cand in (os.environ.get('FREECAD_CMD'), os.environ.get('FREECADCMD'),
                 shutil.which('FreeCADCmd'), shutil.which('freecadcmd')):
        if cand and Path(cand).exists():
            return Path(cand)
    hits = sorted((TOOLCHAIN / 'tools').glob('FreeCAD-*/**/FreeCADCmd.exe'))
    return hits[0] if hits else None


def find_espressif():
    v = os.environ.get('IDF_PATH')
    if v and Path(v).exists():
        return Path(v)
    if shutil.which('idf.py'):
        return Path(shutil.which('idf.py')).parent
    for p in (Path('C:/Espressif/frameworks'), HOME / 'esp' / 'esp-idf',
              TOOLCHAIN / 'tools'):
        if not p.exists():
            continue
        for pat in ('esp-idf*', 'esp-idf'):
            for hit in sorted(p.glob(pat)):
                if (hit / 'export.ps1').exists() or (hit / 'tools' / 'idf.py').exists():
                    return hit
    # EIM 布局：~/esp/vX.Y.Z/esp-idf
    for hit in sorted((HOME / 'esp').glob('*/esp-idf'), reverse=True):
        if (hit / 'export.ps1').exists() or (hit / 'tools' / 'idf.py').exists():
            return hit
    return None


def module_ok(name):
    import importlib.util
    return importlib.util.find_spec(name) is not None


def first_file(root, patterns, exclude_dirs=('audit', '.git', 'node_modules')):
    root = Path(root)
    cands = []
    for pat in patterns:
        for p in root.rglob(pat):
            if not p.is_file():
                continue
            parts = [x.lower() for x in p.parts]
            if any(x in exclude_dirs for x in parts):
                continue
            rel = p.relative_to(root)
            if any(part.lower() in ('backup', 'backups', 'old', 'archive', 'reference', '历史')
                   or part.startswith('_') for part in rel.parent.parts):
                continue
            if re.search(r'(^|[_-])(backup|before|old|archive|历史)', p.name.lower()):
                continue
            cands.append(p)
    cands.sort(key=lambda p: (len(p.relative_to(root).parts), str(p.relative_to(root)).lower()))
    return cands[0] if cands else None


# ---------------------------------------------------------------- doctor
def cmd_doctor(args):
    records = []

    def rec(name, ok, detail, required=True):
        records.append({'name': name, 'ok': bool(ok), 'detail': str(detail), 'required': required})

    rec('Python', sys.version_info >= (3, 10), sys.version.split()[0])
    kicad = find_kicad_cli()
    kv = ''
    if kicad:
        rc, out, _ = run([kicad, 'version'], timeout=30)
        kv = out.strip().splitlines()[0] if out.strip() else ''
    rec('KiCad CLI', bool(kicad), f'{kicad}  {kv}'.strip())

    fc = find_freecadcmd()
    rec('FreeCADCmd', bool(fc), fc or '未找到', required=False)

    for name in ('uv', 'uvx', 'node', 'npm', 'git'):
        p = shutil.which(name)
        rec(name, bool(p), p or '未找到', required=False)

    idf = find_espressif()
    rec('ESP-IDF', bool(idf), idf or '未找到（不影响 PCB/外壳）', required=False)

    for name, required in (('pypdf', True), ('requests', False)):
        rec(f'Python:{name}', module_ok(name), 'installed' if module_ok(name) else 'missing',
            required=required)

    venv_py = AIHW / '.venv' / 'Scripts' / 'python.exe'
    if not venv_py.exists():
        venv_py = AIHW / '.venv' / 'bin' / 'python'
    if venv_py.exists():
        code = ("import importlib.util,json; "
                "mods=['requests','trimesh','shapely','yaml','pypdf','numpy']; "
                "print(json.dumps({m: bool(importlib.util.find_spec(m)) for m in mods}))")
        rc, out, _ = run([venv_py, '-c', code], timeout=30)
        try:
            mods = json.loads(out.strip().splitlines()[-1])
        except Exception:
            mods = {}
        for m, ok in mods.items():
            rec(f'venv:{m}', ok, 'installed' if ok else 'missing', required=False)
    else:
        rec('venv', False, '未创建 _aihw/.venv（运行 setup）', required=False)

    skills = [d / 'hardware-product-development' / 'SKILL.md' for d in SKILL_DIRS]
    found = next((p for p in skills if p.exists()), skills[0])
    rec('hardware skill', found.exists(), found)

    fc_addon = Path(os.environ.get('APPDATA', HOME / 'AppData' / 'Roaming')) / 'FreeCAD' / 'v1-1' / 'Mod' / 'FreeCADMCP'
    rec('FreeCAD MCP addon', fc_addon.exists(), fc_addon, required=False)

    libs = TOOLCHAIN / 'libs'
    fp_libs = sorted(libs.glob('kicad-footprints*')) if libs.is_dir() else []
    rec('KiCad libs', bool(fp_libs), fp_libs[0] if fp_libs else libs, required=False)

    for name in ('freecad.mcp.json', 'kicad.mcp.json'):
        p = AIHW / 'mcp' / name
        rec(f'MCP 模板:{name}', p.exists(), p, required=False)

    # report
    lines = [f'# AI 硬件环境体检（{now()}）', '', '| 检查项 | 结果 | 详情 |', '|---|---|---|']
    for r in records:
        mark = 'PASS' if r['ok'] else ('WARN' if not r['required'] else 'FAIL')
        lines.append(f"| {r['name']} | {mark} | {r['detail']} |")
    report = AIHW / 'doctor-report.md'
    report.write_text('\n'.join(lines) + '\n', encoding='utf-8')

    for r in records:
        mark = 'PASS' if r['ok'] else ('WARN' if not r['required'] else 'FAIL')
        print(f"  {mark:4s}  {r['name']:24s} {r['detail']}")
    print(f'\n报告：{report}')
    return 0 if all(r['ok'] or not r['required'] for r in records) else 1


# ---------------------------------------------------------------- new
def cmd_new(args):
    dest = Path(args.path).resolve() if args.path else (Path.cwd() / args.name)
    if dest.exists() and any(dest.iterdir()) and not args.force:
        print(f'目标已存在且非空：{dest}\n用 --force 覆盖，或换一个路径。')
        return 2
    src = AIHW / 'template'
    shutil.copytree(src, dest, dirs_exist_ok=args.force)
    for p in dest.rglob('*'):
        if p.is_file() and p.suffix.lower() in ('.md', '.json', '.txt', '.csv', '.py'):
            t = p.read_text(encoding='utf-8')
            t = t.replace('{{PROJECT_NAME}}', args.name).replace('{{DATE}}', datetime.now().strftime('%Y-%m-%d'))
            p.write_text(t, encoding='utf-8')
    if args.git:
        run(['git', 'init', '-b', 'main'], cwd=dest)
    print(f'已创建：{dest}')
    print('下一步：')
    print(f'  1) 编辑 {dest / "project.json"}（需求、非目标、ICD、决策）')
    print(f'  2) 把 KiCad/固件/外壳文件放进 design/ firmware/ enclosure/')
    print(f'  3) python {AIHW / "bin" / "hw.py"} gates "{dest}"')
    return 0


# ---------------------------------------------------------------- parsing
def parse_erc(text):
    m = re.search(r'ERC messages:\s*(\d+)\s+Errors\s+(\d+)\s+Warnings', text)
    if m:
        return int(m.group(2)), int(m.group(1))
    return None, None


def parse_drc(text):
    unconn = re.search(r'Found\s+(\d+)\s+unconnected pads', text)
    fp = re.search(r'Found\s+(\d+)\s+Footprint errors', text)
    errors = len(re.findall(r'^\s*;\s*error\b', text, re.M))
    warnings = len(re.findall(r'^\s*;\s*warning\b', text, re.M))
    return errors, warnings, int(unconn.group(1)) if unconn else None, int(fp.group(1)) if fp else None


REF_COLS = ('designator', 'designators', 'ref', 'refs', 'refdes', 'reference', '位号', '元件位号')
RANGE_RE = re.compile(r'^([A-Za-z]+)(\d+)\s*[-~]\s*(?:([A-Za-z]+))?(\d+)$')
REF_RE = re.compile(r'\b([A-Za-z]{1,3})(\d{1,4})\b')


def expand_refs(cell):
    out = set()
    for part in re.split(r'[,;，；/\s]+', cell.strip()):
        if not part:
            continue
        m = RANGE_RE.match(part)
        if m:
            p1, n1, p2, n2 = m.groups()
            if p2 and p2.upper() != p1.upper():
                continue
            a, b = int(n1), int(n2)
            if 0 <= b - a <= 500:
                out.update(f'{p1}{i}' for i in range(a, b + 1))
            continue
        out.update(f'{p.upper()}{n}' for p, n in REF_RE.findall(part))
    return out


def read_refs(path):
    try:
        with open(path, 'r', encoding='utf-8-sig', errors='ignore', newline='') as f:
            rows = list(csv.reader(f))
    except Exception:
        return set()
    for i, row in enumerate(rows[:30]):
        for j, cell in enumerate(row):
            if cell.strip().lower() in REF_COLS:
                refs = set()
                for r in rows[i + 1:]:
                    if j < len(r):
                        refs |= expand_refs(r[j])
                return refs
    return set()


def find_bom_cpl(project):
    fab = project / 'fab'
    if not fab.exists():
        return None, None
    csvs = [p for p in fab.iterdir() if p.suffix.lower() == '.csv']
    bom = next((p for p in csvs if 'bom' in p.name.lower()), None)
    cpl = next((p for p in csvs if 'cpl' in p.name.lower() or 'pick' in p.name.lower()), None)
    return bom, cpl


def norm_gerber(data):
    try:
        s = data.decode('utf-8', 'ignore')
    except Exception:
        return data
    keep = []
    for line in s.splitlines():
        if re.search(r'TF\.CreationDate|TF\.GenerationSoftware|Created (?:by|on)|CreationDate|#@! TF|DRILL file .*\bdate\b', line):
            continue
        keep.append(line)
    return '\n'.join(keep).encode()


def canon_gerber_name(name):
    # KiCad 8 用 .gtl/.gbl 等扩展名，KiCad 9+ 统一 .gbr；按层名（stem）对齐
    p = Path(name)
    if p.suffix.lower() == '.gbrjob':
        return None
    return p.stem


def count_drill_holes(path):
    try:
        s = path.read_text(encoding='utf-8', errors='ignore')
    except Exception:
        return None
    return len(re.findall(r'^X[-0-9.]+Y[-0-9.]+', s, re.M))


# ---------------------------------------------------------------- gates
def load_stl_module():
    for base in (SKILL_SCRIPTS, REPO_SCRIPTS, AIHW / 'tools'):
        p = base / 'stl_section_audit.py'
        if p.exists():
            import importlib.util
            spec = importlib.util.spec_from_file_location('stl_audit', p)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            return m
    return None


def find_release_gate():
    for base in (SKILL_SCRIPTS, REPO_SCRIPTS, AIHW / 'tools'):
        p = base / 'release_gate.py'
        if p.exists():
            return p
    return None


def cmd_gates(args):
    project = Path(args.project).resolve()
    if not project.exists():
        print(f'项目不存在：{project}')
        return 2
    audit = project / 'audit'
    reports = audit / 'reports'
    live = audit / 'live'
    reports.mkdir(parents=True, exist_ok=True)
    live.mkdir(parents=True, exist_ok=True)

    recs = []

    def rec(name, status, detail):
        recs.append({'name': name, 'status': status, 'detail': str(detail)})

    pj = project / 'project.json'
    meta = json.loads(pj.read_text(encoding='utf-8')) if pj.exists() else {}
    design = meta.get('design') or {}
    release = meta.get('release') or {}

    def resolve(rel):
        if not rel:
            return None
        p = project / rel
        return p if p.exists() else None

    sch = resolve(design.get('schematic'))
    if sch is not None and sch.suffix.lower() != '.kicad_sch':
        sch = None
    if sch is None:
        sch = first_file(project, ('*.kicad_sch',))
    pcb = resolve(design.get('pcb'))
    if pcb is not None and pcb.suffix.lower() != '.kicad_pcb':
        pcb = None
    if pcb is None:
        pcb = first_file(project, ('*.kicad_pcb',))
    drc_skip_done = False
    if pcb is not None:
        try:
            _txt = pcb.read_text(encoding='utf-8', errors='ignore')[:400000]
        except Exception:
            _txt = ''
        if 'superseded' in pcb.parts or '_archive' in pcb.parts or '(footprint ' not in _txt:
            # R2-01: 0-footprint placeholder boards must never yield a green DRC.
            rec('DRC', 'SKIP', f'{pcb.name} 是占位/空板文件（0 footprint），拒绝判定；请指向真实 .kicad_pcb')
            pcb = None
            drc_skip_done = True
    kicad = find_kicad_cli()

    if not kicad:
        rec('KiCad CLI', 'FAIL', '未找到 kicad-cli')
    if sch and kicad:
        rpt = live / 'erc.rpt'
        rc, out, dur = run([kicad, 'sch', 'erc', '-o', rpt, sch], cwd=project, timeout=300)
        if rpt.exists():
            errors, warnings = parse_erc(rpt.read_text(encoding='utf-8', errors='ignore'))
            if errors is None:
                rec('ERC', 'FAIL', f'无法解析报告（rc={rc}）')
            else:
                rec('ERC', 'PASS' if errors == 0 else 'FAIL',
                    f'{errors} error / {warnings} warning  ({dur:.1f}s)')
        else:
            rec('ERC', 'FAIL', f'未生成报告 rc={rc} {out[:160]}')
    else:
        rec('ERC', 'SKIP', '未找到 .kicad_sch')

    if pcb and kicad:
        rpt = live / 'drc.rpt'
        rc, out, dur = run([kicad, 'pcb', 'drc', '-o', rpt, pcb], cwd=project, timeout=600)
        if rpt.exists():
            errors, warnings, unconn, fp = parse_drc(rpt.read_text(encoding='utf-8', errors='ignore'))
            ok = errors == 0 and unconn == 0 and fp == 0
            rec('DRC', 'PASS' if ok else 'FAIL',
                f'{errors} error / {warnings} warning / {unconn} unconnected / {fp} footprint error  ({dur:.1f}s)')
        else:
            rec('DRC', 'FAIL', f'未生成报告 rc={rc} {out[:160]}')
    elif not drc_skip_done:
        rec('DRC', 'SKIP', '未找到 .kicad_pcb')

    # Gerber / drill
    if pcb and kicad:
        gdir, ddir = live / 'gerber', live / 'drill'
        gdir.mkdir(exist_ok=True)
        ddir.mkdir(exist_ok=True)
        rc1, out1, _ = run([kicad, 'pcb', 'export', 'gerbers', '-o', gdir, pcb], cwd=project, timeout=300)
        rc2, out2, _ = run([kicad, 'pcb', 'export', 'drill', '-o', ddir, pcb], cwd=project, timeout=300)
        live_files = [p for p in list(gdir.iterdir()) + list(ddir.iterdir()) if p.is_file()]
        if rc1 != 0 or rc2 != 0 or not live_files:
            rec('Gerber/钻孔导出', 'FAIL', f'rc={rc1}/{rc2} {out1[:100]} {out2[:100]}')
        else:
            zips = sorted((project / 'fab').glob('*.zip')) if (project / 'fab').exists() else []
            z = resolve(release.get('gerber_zip')) or (max(zips, key=lambda p: p.stat().st_mtime) if zips else None)
            if not z:
                rec('Gerber/钻孔一致性', 'WARN', f'现场导出 {len(live_files)} 文件；fab/ 无 zip 可比对')
            else:
                with zipfile.ZipFile(z) as zf:
                    znames = {Path(n).name: zf.read(n) for n in zf.namelist() if not n.endswith('/')}
                lnames = {p.name: p.read_bytes() for p in live_files}
                zmap = {canon_gerber_name(n): (n, d) for n, d in znames.items() if canon_gerber_name(n)}
                lmap = {}
                for n, d in lnames.items():
                    k = canon_gerber_name(n)
                    if k:
                        lmap.setdefault(k, (n, d))
                missing, diff_bytes = [], []
                for k, (zn, zd) in zmap.items():
                    if k not in lmap:
                        missing.append(zn)
                    elif norm_gerber(zd) != norm_gerber(lmap[k][1]):
                        diff_bytes.append(zn)
                ok = not missing and not diff_bytes
                rec('Gerber/钻孔一致性', 'PASS' if ok else 'FAIL',
                    f'{z.name} vs 现场导出：缺失={missing[:5]} 内容差异={diff_bytes[:5]}')
                zdrl = [n for n in znames if n.lower().endswith('.drl')]
                ldrl = [p for p in live_files if p.suffix.lower() == '.drl']
                if zdrl and ldrl:
                    zc = sum(len(re.findall(r'^X[-0-9.]+Y[-0-9.]+', znames[n].decode('utf-8', 'ignore'), re.M)) for n in zdrl)
                    lc = sum(count_drill_holes(p) or 0 for p in ldrl)
                    rec('钻孔数', 'PASS' if zc == lc else 'FAIL', f'交付包 {zc} / 现场 {lc}')
    else:
        rec('Gerber/钻孔', 'SKIP', '无 PCB')

    # BOM/CPL
    bom, cpl = find_bom_cpl(project)
    bom = resolve(release.get('bom_csv')) or bom
    cpl = resolve(release.get('cpl_csv')) or cpl
    if bom and cpl:
        br, cr = read_refs(bom), read_refs(cpl)
        only_b, only_c = sorted(br - cr), sorted(cr - br)
        rec('BOM/CPL 位号', 'PASS' if br and cr and not only_b and not only_c else 'FAIL',
            f'BOM={len(br)} CPL={len(cr)} 仅BOM={only_b[:5]} 仅CPL={only_c[:5]}')
    else:
        rec('BOM/CPL 位号', 'SKIP', f'未找到 BOM/CPL（BOM={bom} CPL={cpl}）')

    # STL
    stl_mod = load_stl_module()
    enclosure = project / 'enclosure'
    rel_stls = [project / p for p in (release.get('enclosure') or []) if (project / p).exists()]
    if rel_stls:
        stls = rel_stls
    else:
        current = enclosure / 'current'
        stls = sorted((current if current.exists() else enclosure).glob('*.stl')) if enclosure.exists() else []
    if not stls:
        rec('STL', 'SKIP', 'enclosure/ 无 STL')
    elif not stl_mod:
        rec('STL', 'SKIP', '未找到 stl_section_audit.py')
    else:
        tris = {}
        all_ok = True
        for p in stls:
            try:
                t = stl_mod.read_stl(p)
                nm, nv, na, ncomp = stl_mod.nonmanifold_edges(t)
                ok = nm == 0 and ncomp == 0
                all_ok &= ok
                (x0, y0, z0), (x1, y1, z1) = stl_mod.bbox(t)
                rec(f'STL:{p.name}', 'PASS' if ok else 'FAIL',
                    f'{len(t)} facets, 非流形边={nm}, 连通={nv}/{na}, bbox={x1-x0:.1f}x{y1-y0:.1f}x{z1-z0:.1f}')
                tris[p.name.lower()] = t
            except Exception as e:
                rec(f'STL:{p.name}', 'FAIL', f'{type(e).__name__}: {e}')
                all_ok = False
        lower = next((t for n, t in tris.items() if 'lower' in n or 'bottom' in n), None)
        upper = next((t for n, t in tris.items() if 'upper' in n or 'top' in n), None)
        if lower and upper:
            try:
                hits, total = stl_mod.overlap_count(lower, upper, step=2.0, z_levels=8)
                rec('上下壳干涉采样', 'PASS' if hits == 0 else 'FAIL', f'命中 {hits}/{total}')
            except Exception as e:
                rec('上下壳干涉采样', 'WARN', f'{type(e).__name__}: {e}')

    # firmware
    fw_dir = project / 'firmware'
    bins = sorted(fw_dir.glob('build/*.bin')) if fw_dir.exists() else []
    if bins:
        rec('固件', 'PASS', '; '.join(f'{p.name} {p.stat().st_size} bytes {sha256(p)[:12]}' for p in bins))
    else:
        rec('固件', 'SKIP', '未找到 firmware/build/*.bin')

    # config consistency (ESP-IDF)
    defaults = fw_dir / 'sdkconfig.defaults' if fw_dir.exists() else None
    build_h = fw_dir / 'build' / 'config' / 'sdkconfig.h' if fw_dir.exists() else None
    if defaults and defaults.exists() and build_h and build_h.exists():
        pat = r'(CONFIG_(?:SPIRAM_MODE_|ESPTOOLPY_FLASHSIZE_)[A-Z0-9_]+)'

        def keys(p):
            out = {}
            for line in p.read_text(encoding='utf-8', errors='ignore').splitlines():
                line = line.strip()
                m = re.match(r'#define\s+' + pat + r'\s+(.*)', line)
                if not m:
                    m = re.match(pat + r'\s*=\s*(.*)', line)
                if m:
                    out[m.group(1)] = m.group(2).strip()
            return out

        def norm(v):
            v = str(v).strip().strip('"').lower()
            return {'y': '1', 'n': '0'}.get(v, v)

        a = {k: norm(v) for k, v in keys(defaults).items()}
        b = {k: norm(v) for k, v in keys(build_h).items()}
        diffs = {k: (a.get(k), b.get(k)) for k in set(a) | set(b) if a.get(k) != b.get(k)}
        detail = ('SPIRAM/Flash 配置一致（%d 项）' % len(set(a) | set(b))) if not diffs else str(diffs)[:300]
        rec('固件配置一致性', 'PASS' if not diffs else 'FAIL', detail)
    else:
        rec('固件配置一致性', 'SKIP', '无 sdkconfig.defaults 或 build 头文件')

    # release gate
    manifest = audit / 'manifests' / 'release-manifest.json'
    gate = find_release_gate()
    if manifest.exists() and gate:
        rc, out, _ = run([sys.executable, gate, manifest, '--root', project], timeout=180)
        last = (out.strip().splitlines()[-1] if out.strip() else '')
        rec('发布清单', 'PASS' if rc == 0 else 'FAIL', last)
    elif not manifest.exists():
        rec('发布清单', 'WARN', '未生成 audit/manifests/release-manifest.json')
    else:
        rec('发布清单', 'SKIP', '未找到 release_gate.py')

    # write report
    ts = stamp()
    md = reports / f'gates-{ts}.md'
    lines = [f'# 门禁报告 {project.name}（{now()}）', '', '| 检查 | 结果 | 详情 |', '|---|---|---|']
    for r in recs:
        lines.append(f"| {r['name']} | {r['status']} | {r['detail']} |")
    md.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    (reports / 'gates-latest.json').write_text(
        json.dumps({'project': str(project), 'time': now(), 'records': recs}, ensure_ascii=False, indent=2),
        encoding='utf-8')

    for r in recs:
        print(f"  {r['status']:4s}  {r['name']:28s} {r['detail']}")
    fails = [r for r in recs if r['status'] == 'FAIL']
    print(f'\n{md}')
    print(f"结果：{len(recs)-len(fails)}/{len(recs)} 非失败，{len(fails)} FAIL")
    return 1 if fails else 0


# ---------------------------------------------------------------- manifest
def cmd_manifest(args):
    project = Path(args.project).resolve()
    if not project.exists():
        print(f'项目不存在：{project}')
        return 2
    pj = project / 'project.json'
    meta = json.loads(pj.read_text(encoding='utf-8')) if pj.exists() else {}
    files = {}
    patterns = {
        'design': ('*.kicad_sch', '*.kicad_pcb', '*.kicad_pro', '*.net'),
        'fab': ('*',),
        'enclosure': ('*.stl', '*.step', '*.stp', '*.FCStd', '*.3mf'),
        'firmware': ('build/*.bin', 'build/*.elf', 'sdkconfig.defaults'),
    }
    for sub, pats in patterns.items():
        d = project / sub
        if not d.exists():
            continue
        for pat in pats:
            for p in d.rglob(pat):
                if p.is_file() and not any(x in p.parts for x in ('.git', '__pycache__')):
                    files[str(p.relative_to(project)).replace('\\', '/')] = {'sha256': sha256(p)}
    bom, cpl = find_bom_cpl(project)
    release = meta.get('release') or {}
    if release.get('bom_csv') and (project / release['bom_csv']).exists():
        bom = project / release['bom_csv']
    if release.get('cpl_csv') and (project / release['cpl_csv']).exists():
        cpl = project / release['cpl_csv']
    refs = len(read_refs(bom)) if bom else None
    man = {
        'project': meta.get('name', project.name),
        'rev': meta.get('rev', 'V0.1'),
        'date': datetime.now().strftime('%Y-%m-%d'),
        'toolchain': meta.get('toolchain', {}),
        'files': files,
        'bom_csv': str(bom.relative_to(project)).replace('\\', '/') if bom else None,
        'cpl_csv': str(cpl.relative_to(project)).replace('\\', '/') if cpl else None,
        'refs': refs,
        'forbidden_tokens': (meta.get('release') or {}).get('forbidden_tokens', []),
    }
    out = project / 'audit' / 'manifests' / 'release-manifest.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'已生成 {out}（{len(files)} 个文件，refs={refs}）')
    return 0


# ---------------------------------------------------------------- status/report
def cmd_status(args):
    project = Path(args.project).resolve()
    pj = project / 'project.json'
    if not pj.exists():
        print(f'未找到 {pj}')
        return 2
    meta = json.loads(pj.read_text(encoding='utf-8'))
    reqs = meta.get('requirements', [])
    open_reqs = [r for r in reqs if str(r.get('status', '')).lower() not in ('done', 'closed', 'ok')]
    print(f"项目：{meta.get('name')}  rev={meta.get('rev')}  stage={meta.get('stage')}")
    print(f"需求：{len(reqs)} 条，未关闭 {len(open_reqs)}")
    latest = project / 'audit' / 'reports' / 'gates-latest.json'
    if latest.exists():
        d = json.loads(latest.read_text(encoding='utf-8'))
        fails = [r for r in d.get('records', []) if r.get('status') == 'FAIL']
        print(f"上次门禁：{d.get('time')}，FAIL {len(fails)}")
        for r in fails:
            print(f"  FAIL  {r['name']}: {r['detail']}")
    else:
        print('上次门禁：无')
    return 0


def cmd_report(args):
    project = Path(args.project).resolve()
    latest = project / 'audit' / 'reports' / 'gates-latest.json'
    if not latest.exists():
        print('没有 gates-latest.json，先跑 hw gates。')
        return 2
    d = json.loads(latest.read_text(encoding='utf-8'))
    out = project / 'audit' / 'reports' / 'summary.md'
    lines = [f"# {project.name} 交付摘要", '', f"时间：{d.get('time')}", '',
             '| 检查 | 结果 | 详情 |', '|---|---|---|']
    for r in d.get('records', []):
        lines.append(f"| {r['name']} | {r['status']} | {r['detail']} |")
    fails = [r for r in d.get('records', []) if r['status'] == 'FAIL']
    lines += ['', f"结论：{'可进入下一阶段' if not fails else '存在阻断项'}", '']
    out.write_text('\n'.join(lines), encoding='utf-8')
    print(out)
    return 0


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(prog='hw', description='AI 硬件工程工具包')
    ap.add_argument('--version', action='version', version=VERSION)
    sub = ap.add_subparsers(dest='cmd', required=True)

    p = sub.add_parser('doctor', help='检查工具链')
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser('new', help='从模板新建项目')
    p.add_argument('name')
    p.add_argument('--path')
    p.add_argument('--force', action='store_true')
    p.add_argument('--git', action='store_true')
    p.set_defaults(func=cmd_new)

    p = sub.add_parser('gates', help='运行门禁')
    p.add_argument('project')
    p.set_defaults(func=cmd_gates)

    p = sub.add_parser('manifest', help='生成发布清单')
    p.add_argument('project')
    p.set_defaults(func=cmd_manifest)

    p = sub.add_parser('status', help='查看项目状态')
    p.add_argument('project')
    p.set_defaults(func=cmd_status)

    p = sub.add_parser('report', help='汇总最新门禁')
    p.add_argument('project')
    p.set_defaults(func=cmd_report)

    args = ap.parse_args()
    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())