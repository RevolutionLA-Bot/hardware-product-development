"""Parse a .kicad_sch, resolve every placed symbol's pin connection-point
absolute coordinates, write JSON. Handles KiCad 10 nested unit symbols."""
import re, json, sys, math

path, out = sys.argv[1], sys.argv[2]
t = open(path, encoding="utf-8").read()

def match_paren(s, i):
    depth = 0
    while i < len(s):
        c = s[i]
        if c == '(': depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0: return i
        i += 1
    return len(s) - 1

libs_start = t.find("(lib_symbols")
libs_end = t.find("\n  (symbol (lib_id", libs_start)
libs = t[libs_start:libs_end]

# walk every "(symbol \"NAME\"" occurrence; collect pins from its own block
# (nested unit blocks are separate symbol entries, so no double counting:
#  we only scan text between this entry's start and the next "(symbol \"" entry)
entries = [(m.start(), m.group(1)) for m in re.finditer(r'\(symbol "([^"]+)"', libs)]
libpins = {}  # base name -> {num: pin}
for k, (pos, name) in enumerate(entries):
    end = entries[k+1][0] if k+1 < len(entries) else len(libs)
    blk = libs[pos:end]
    base = re.sub(r'_\d+_\d+$', '', name)
    pins = libpins.setdefault(base, {})
    for pm in re.finditer(r'\(pin\s+(\w+)\s+(\w+)\s*\(at\s+([-\d.]+)\s+([-\d.]+)\s+(\d+)\)\s*\(length\s+([-\d.]+)\)(.*?)\(number "([^"]*)"', blk, re.S):
        ptype, pstyle, px, py, pang, plen, rest, pnum = pm.groups()
        nm = re.search(r'\(name "([^"]*)"', rest)
        pins[pnum] = dict(x=float(px), y=float(py), angle=int(pang), length=float(plen),
                          name=nm.group(1) if nm else '', type=ptype)

# placed instances
insts = []
for m in re.finditer(r'\(symbol \(lib_id "([^"]+)"\) \(at ([-\d.]+) ([-\d.]+) (\d+)\)(?: \(mirror ([xy])\))?', t[libs_end:]):
    lib, X, Y, rot, mirror = m.group(1), float(m.group(2)), float(m.group(3)), int(m.group(4)), m.group(5) or ''
    seg = t[libs_end+m.start():libs_end+m.start()+900]
    rm = re.search(r'\(property "Reference" "([^"]+)"', seg)
    vm = re.search(r'\(property "Value" "([^"]*)"', seg)
    insts.append(dict(ref=rm.group(1) if rm else '?', lib=lib, x=X, y=Y, rot=rot, mirror=mirror, value=vm.group(1) if vm else '?'))

def xform(px, py, rot, mirror):
    x, y = px, -py
    if mirror == 'x': y = -y
    if mirror == 'y': x = -x
    r = math.radians(rot)
    return x*math.cos(r) + y*math.sin(r), -x*math.sin(r) + y*math.cos(r)

result = {}
for inst in insts:
    base = inst['lib'].split(':')[-1]
    pins = libpins.get(base, {})
    rows = []
    for num, p in sorted(pins.items(), key=lambda kv: (len(kv[0]), kv[0])):
        dx, dy = xform(p['x'], p['y'], inst['rot'], inst['mirror'])
        rows.append(dict(num=num, name=p['name'], type=p['type'], x=round(inst['x']+dx, 2), y=round(inst['y']+dy, 2)))
    result[inst['ref']] = dict(lib=inst['lib'], value=inst['value'], x=inst['x'], y=inst['y'], rot=inst['rot'], pins=rows)

json.dump(result, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for ref, d in sorted(result.items()):
    print(f"{ref} {d['lib']} @({d['x']},{d['y']}) rot={d['rot']} pins={len(d['pins'])}")
    for p in d['pins']:
        print(f"   {p['num']:>3} {p['name']:<14} {p['type']:<13} ({p['x']:.2f},{p['y']:.2f})")
