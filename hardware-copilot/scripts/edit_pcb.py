import sys
"""Deterministic .kicad_pcb editor via s-expression text manipulation (no pcbnew/SWIG).
- Removes all (segment ...) and (via ...) tracks
- Re-places footprints by editing their (at x y rot) in the footprint block
- Rewrites Edge.Cuts outline
Usage: python edit_pcb.py <in.kicad_pcb> <out.kicad_pcb>"""
import re, sys

src, dst = sys.argv[1], sys.argv[2]
t = open(src, encoding="utf-8").read()

# ---- 1. strip tracks & vias ----
def strip_blocks(text, tag):
    """remove every top-level "\\t(tag ... ) block by paren matching"""
    out = []; i = 0; n = 0
    pat = "\n\t(" + tag + "\n"
    while True:
        j = text.find(pat, i)
        if j < 0: out.append(text[i:]); break
        out.append(text[i:j])
        d = 0; k = j + 1
        while k < len(text):
            c = text[k]
            if c == '(': d += 1
            elif c == ')':
                d -= 1
                if d == 0: break
            k += 1
        i = k + 1; n += 1
    return "".join(out), n
t, n_seg = strip_blocks(t, "segment")
t, n_via = strip_blocks(t, "via")
# remove orphaned (net N) leftovers is not needed; KiCad tolerates
print(f"stripped {n_seg} segments, {n_via} vias")

# ---- 2. re-place footprints ----
PLACE = {  # ref: (x, y, rot). Pad extents (rot 90): 0805 = 1.4 x 2.8, 0603 = 1.0 x 1.6, SOT-23-5 = 2.6 x 3.6, J3 = 1.2 x 3.8
    "C1": (42.3, 26.5, 90),   # +BATT in   -> y 25.1..27.9
    "C2": (42.3, 30.0, 90),   # +BATT in   -> y 28.6..31.4
    "U2": (42.3, 34.5, 90),   # LDO        -> y 32.7..36.3
    "J3": (33.0, 39.0, 90),   # battery    -> y 37.1..40.9
    "C3": (37.5, 26.5, 90),   # +3V3 out   -> y 25.1..27.9
    "C4": (37.5, 30.0, 90),   # +3V3 out   -> y 28.6..31.4
    "C5": (33.5, 28.5, 0),    # module decoupling -> x 32.1..34.9, y 24.8..26.2 (J2 right edge 29.6)
    "C6": (33.5, 30.5, 0),
}
def repl_footprint(m):
    blk = m.group(0)
    rm = re.search(r'\(property "Reference" "([^"]+)"', blk)
    if not rm or rm.group(1) not in PLACE: return blk
    x, y, r = PLACE[rm.group(1)]
    blk2 = re.sub(r'\(at [-\d.]+ [-\d.]+(?: [-\d.]+)?\)', f'(at {x} {y} {r})', blk, count=1)
    return blk2
# footprint blocks start with (footprint "..." (layer ...) ... (at x y r) ... ) -- match until the next (footprint or end
t = re.sub(r'\(footprint "[^"]+"\s*\(layer "[^"]+"\)(?:.|\n)*?\(property "Reference" "[^"]+"', lambda m: repl_footprint(m) if False else m.group(0), t)
# simpler: iterate footprint blocks by finding each "(footprint " and its matching close paren
out = []; i = 0
while True:
    j = t.find('(footprint "', i)
    if j < 0: out.append(t[i:]); break
    out.append(t[i:j])
    # match parens
    d = 0; k = j
    while k < len(t):
        c = t[k]
        if c == '(': d += 1
        elif c == ')':
            d -= 1
            if d == 0: break
        k += 1
    blk = t[j:k+1]
    rm = re.search(r'\(property "Reference" "([^"]+)"', blk)
    if rm and rm.group(1) in PLACE:
        x, y, r = PLACE[rm.group(1)]
        blk = re.sub(r'\(at [-\d.]+ [-\d.]+(?: [-\d.]+)?\)', f'(at {x} {y} {r})', blk, count=1)
        print(f"moved {rm.group(1)} -> ({x},{y},{r})")
    out.append(blk); i = k + 1
t = "".join(out)

# ---- 3. rewrite Edge.Cuts ----
t = re.sub(r'\n\t\(gr_(line|arc)\s*(?:.|\n)*?\(layer "Edge.Cuts"\)(?:.|\n)*?\n\t\)', '', t)
t = re.sub(r'\n\t\(gr_(line|arc)[^\n]*\n(?:[^\n]*\n)*?[^\n]*\(layer "Edge.Cuts"\)[^\n]*\n\t\)', '', t)
BW,BH,NX,NY0,NY1 = 44.0,42.0,12.0,11.5,19.5
pts = [(NX,0),(BW,0),(BW,BH),(0,BH),(0,NY1),(NX,NY1),(NX,NY0),(0,NY0),(0,0),(NX,0)]
lines = ""
import uuid
for (x1,y1),(x2,y2) in zip(pts[:-1], pts[1:]):
    lines += f'\t(gr_line (start {x1} {y1}) (end {x2} {y2})\n\t\t(stroke (width 0.15) (type default))\n\t\t(layer "Edge.Cuts")\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
# insert after the last (gr_ ... ) or before the first (footprint / (net / (segment
anchor = t.find('\n\t(net ')
if anchor < 0: anchor = t.find('\n\t(footprint ')
t = t[:anchor] + "\n" + lines + t[anchor:]
open(dst, "w", encoding="utf-8").write(t)
print("saved", dst)
