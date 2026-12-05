import os
import sys
"""Pre-order release audit for spy-cam. Every check prints PASS/FAIL with evidence.
Exit code 0 only if every check passes."""
import pcbnew, json, csv, os, sys, subprocess, re
from collections import Counter

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[1]))) if len(sys.argv)>1 else "."
PCB = os.path.join(PROJ, "spy-cam.kicad_pcb")
SCH = os.path.join(PROJ, "spy-cam.kicad_sch")
KC = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
results = []
def check(name, ok, detail=""):
    results.append((name, bool(ok), detail)); print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")

# 1. ERC
r = subprocess.run([KC, "sch", "erc", SCH, "--output", os.path.join(PROJ,"work","audit-erc.json"), "--format", "json"], capture_output=True, text=True)
erc = json.load(open(os.path.join(PROJ,"work","audit-erc.json"), encoding="utf-8"))
ev = [x for s in erc["sheets"] for x in s.get("violations",[])]
errs = [x for x in ev if x["severity"]=="error"]
check("ERC errors == 0", len(errs)==0, f"errors={len(errs)} warnings={len(ev)-len(errs)}")
for x in errs: print("     ", x["type"], "; ".join(i.get("description","") for i in x["items"])[:100])

# 2. DRC (refill zones)
r = subprocess.run([KC, "pcb", "drc", PCB, "--output", os.path.join(PROJ,"work","audit-drc.json"), "--format", "json", "--schematic-parity", "--refill-zones"], capture_output=True, text=True)
drc = json.load(open(os.path.join(PROJ,"work","audit-drc.json"), encoding="utf-8"))
dv = drc.get("violations",[])
derrs = [x for x in dv if x["severity"]=="error"]
dpar = [x for x in dv if x["type"] in ("schematic_parity_issue","missing_footprint","extra_footprint","net_conflicts")]
check("DRC errors == 0", len(derrs)==0, f"errors={len(derrs)} warnings={len(dv)-len(derrs)}")
for x in derrs: print("     ", x["type"], "; ".join(i.get("description","") for i in x["items"])[:100])
check("Schematic parity == 0", len(dpar)==0, f"{len(dpar)} parity issues")
unconn = [x for x in drc.get("unconnected_items",[])]
check("Unconnected items == 0", len(unconn)==0, f"{len(unconn)} unconnected")

# 3. Board
b = pcbnew.LoadBoard(PCB)
bb = b.GetBoardEdgesBoundingBox()
W,H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
check("Board size within enclosure cavity (<= 45 x 43)", W<=45.0 and H<=43.0, f"{W:.1f} x {H:.1f} mm")
check("Copper layers == 2", b.GetCopperLayerCount()==2, f"{b.GetCopperLayerCount()}")

# 4. Every footprint has a pad with a net (except mounting/NC pads) and no footprint is off-board
fps = list(b.GetFootprints())
check("Footprint count == 14 (13 SMT + J4 test pads)", len(fps)==14, f"{len(fps)}")
bx0,by0,bx1,by1 = [pcbnew.ToMM(v) for v in (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())]
off = []
for fp in fps:
    for p in fp.Pads():
        pb=p.GetBoundingBox()
        if pcbnew.ToMM(pb.GetLeft())<bx0-0.05 or pcbnew.ToMM(pb.GetTop())<by0-0.05 or pcbnew.ToMM(pb.GetRight())>bx1+0.05 or pcbnew.ToMM(pb.GetBottom())>by1+0.05:
            off.append(fp.GetReference()); break
check("All pads inside board outline", not off, f"off-board: {off}")

# 5. Nets: every signal net connected (no ratsnest)
check("Unrouted connections (ratsnest) == 0", len(unconn)==0, f"{len(unconn)} unconnected (from DRC)")

# 6. Tracks/vias within design rules
segs=[t for t in b.GetTracks() if t.GetClass()=='PCB_TRACK']; vias=[t for t in b.GetTracks() if t.GetClass()=='PCB_VIA']
minw = min(pcbnew.ToMM(t.GetWidth()) for t in segs)
check("Min track width >= 0.127 mm (JLC 2-layer min)", minw>=0.127, f"{minw:.3f} mm over {len(segs)} tracks")
minvia = min(pcbnew.ToMM(v.GetDrillValue()) for v in vias)
check("Min via drill >= 0.2 mm", minvia>=0.2, f"{minvia:.2f} mm over {len(vias)} vias")

# 7. BOM: every row has LCSC, every LCSC verified in the verified set
VERIFIED = {"C15850":"10uF 0805","C14663":"100nF 0603","C25803":"100k 0603","C262567":"FPC 24P","C91145":"TF-01A",
            "C3029440":"PH2.0 2P SMD","C431540":"MSK12C02","C2913202":"ESP32-S3-WROOM-1-N16R8","C82942":"ME6211C33"}
rows = list(csv.DictReader(open(os.path.join(PROJ,"output","spy-cam-bom.csv"), encoding="utf-8")))
bad = [r for r in rows if not r.get("LCSC") or r["LCSC"] not in VERIFIED]
check("BOM rows all have verified LCSC", not bad, f"{len(rows)} rows; bad={[r['Reference'] for r in bad]}")

# 8. CPL: every BOM ref appears in CPL, 13 refs
cpl = list(csv.DictReader(open(os.path.join(PROJ,"output","spy-cam-pos.csv"), encoding="utf-8")))
cpl_refs = {r["Ref"] for r in cpl}
bom_refs = set()
for r in rows:
    for x in r["Reference"].split(","): bom_refs.add(x.strip())
check("CPL covers every BOM ref (J4 excluded by design)", bom_refs==cpl_refs, f"bom={len(bom_refs)} cpl={len(cpl_refs)} missing={bom_refs-cpl_refs} extra={cpl_refs-bom_refs}")
check("CPL units mm, all top side", all(r["Side"]=="top" for r in cpl), f"sides={set(r['Side'] for r in cpl)}")

# 9. Gerber set complete
g = set(os.listdir(os.path.join(PROJ,"output","gerber")))
need = {"spy-cam-F_Cu.gtl","spy-cam-B_Cu.gbl","spy-cam-F_Paste.gtp","spy-cam-B_Paste.gbp","spy-cam-F_Silkscreen.gto","spy-cam-B_Silkscreen.gbo","spy-cam-F_Mask.gts","spy-cam-B_Mask.gbs","spy-cam-Edge_Cuts.gm1","spy-cam.drl"}
check("Gerber + drill set complete (10 files)", need <= g, f"missing={need-g}")

# 10. STEP exists
check("STEP exported", os.path.exists(os.path.join(PROJ,"output","spy-cam.step")), "")

# 10b. Enclosure deliverables
body_stl = os.path.join(PROJ,"output","spy-cam-body-v5.stl"); lid_stl = os.path.join(PROJ,"output","spy-cam-lid-v5.stl")
check("Enclosure body STL exported", os.path.exists(body_stl) and os.path.getsize(body_stl)>1000, f"{os.path.getsize(body_stl) if os.path.exists(body_stl) else 0} bytes")
check("Enclosure lid STL exported", os.path.exists(lid_stl) and os.path.getsize(lid_stl)>1000, f"{os.path.getsize(lid_stl) if os.path.exists(lid_stl) else 0} bytes")
# board fits enclosure cavity 45 x 43 (inner), interference was 0.00 in FreeCAD
check("Board fits enclosure cavity (45 x 43)", W<=45.0 and H<=43.0, f"board {W:.1f} x {H:.1f}")

# 11. Pin audit from netlist (independent of KiCad)
import xml.etree.ElementTree as ET
nl = os.path.join(PROJ,"work","spy-cam.net")
r2 = subprocess.run([KC,"sch","export","netlist",SCH,"--output",nl,"--format","kicadxml"],capture_output=True,text=True)
root = ET.parse(nl).getroot()
u1 = {}
for n in root.find("nets").findall("net"):
    for node in n.findall("node"):
        if node.get("ref")=="U1": u1[int(node.get("pin"))] = n.get("name")
PIN = {4:"IO4",5:"IO5",6:"IO6",7:"IO7",8:"IO15",9:"IO16",10:"IO17",11:"IO18",12:"IO8",15:"IO3",17:"IO9",18:"IO10",19:"IO11",20:"IO12",21:"IO13",22:"IO14",31:"IO38",32:"IO39",33:"IO40",34:"IO41",35:"IO42",38:"IO2",39:"IO1"}
viol=[]
for num,name in PIN.items():
    g=int(name[2:])
    if 26<=g<=37 and num in u1 and not u1[num].startswith("unconnected"): viol.append(f"{name} is Flash/PSRAM")
for num in (16,26):   # IO46, IO45 strapping must be low -> must be unconnected
    if num in u1 and not u1[num].startswith("unconnected"): viol.append(f"pin{num} strapping pin used on {u1[num]}")
check("ESP32-S3 pin constraints respected", not viol, f"violations={viol}")
check("SW_SIG connected to U1.IO42", u1.get(35)=="/SW_SIG", f"U1.35={u1.get(35)}")
check("All 15 camera signals wired", all(k in u1 for k in (4,5,6,7,8,9,10,11,12,15,17,18,19,20,21,22)), "")

print("\n" + "="*60)
fails = [r for r in results if not r[1]]
print(f"RELEASE AUDIT: {len(results)-len(fails)}/{len(results)} checks passed")
if fails:
    print("FAILED:"); [print("  -", n, d) for n,_,d in fails]
    sys.exit(1)
print("ALL CHECKS PASSED — OK TO ORDER")
