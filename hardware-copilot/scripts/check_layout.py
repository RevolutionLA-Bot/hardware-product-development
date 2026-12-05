import sys
"""Data-driven placement check for spy-cam: real pad bboxes + keepouts, pairwise overlap test."""
import pcbnew, itertools, sys
b = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv)>1 else "spy-cam.kicad_pcb")
MM = pcbnew.ToMM
boxes = {}
for fp in b.GetFootprints():
    xs=[];ys=[]
    for p in fp.Pads():
        bb=p.GetBoundingBox(); xs+=[MM(bb.GetLeft()),MM(bb.GetRight())]; ys+=[MM(bb.GetTop()),MM(bb.GetBottom())]
    boxes[fp.GetReference()] = (min(xs),min(ys),max(xs),max(ys))
keepouts = []
for fp in b.GetFootprints():
    for z in fp.Zones():
        if z.GetIsRuleArea():
            bb=z.GetBoundingBox(); keepouts.append((fp.GetReference(), MM(bb.GetLeft()),MM(bb.GetTop()),MM(bb.GetRight()),MM(bb.GetBottom())))
# also board-level rule areas
for z in b.Zones():
    if z.GetIsRuleArea():
        bb=z.GetBoundingBox(); keepouts.append(("BOARD", MM(bb.GetLeft()),MM(bb.GetTop()),MM(bb.GetRight()),MM(bb.GetBottom())))
print("BOARD:", MM(b.GetBoardEdgesBoundingBox().GetWidth()), "x", MM(b.GetBoardEdgesBoundingBox().GetHeight()))
print("\nFOOTPRINT pad extents (mm):")
for r,(x0,y0,x1,y1) in sorted(boxes.items()):
    print(f"  {r:5} x[{x0:5.1f},{x1:5.1f}] y[{y0:5.1f},{y1:5.1f}]  ({x1-x0:.1f} x {y1-y0:.1f})")
print("\nKEEPOUTS:")
for k in keepouts: print("  ", k)
def overlap(a,b,m=0.0):
    return not (a[2]+m<=b[0] or b[2]+m<=a[0] or a[3]+m<=b[1] or b[3]+m<=a[1])
print("\nOVERLAPS (pad boxes, margin 0.3mm):")
bad=0
for (ra,a),(rb,bx) in itertools.combinations(sorted(boxes.items()),2):
    if overlap(a,bx,0.3):
        bad+=1; print(f"  {ra} x {rb}")
print("none" if not bad else f"{bad} overlaps")
print("\nIN KEEPOUT (owner excluded):")
bad=0
for r,(x0,y0,x1,y1) in sorted(boxes.items()):
    for (owner,kx0,ky0,kx1,ky1) in keepouts:
        if owner==r: continue
        if overlap((x0,y0,x1,y1),(kx0,ky0,kx1,ky1),0.0):
            bad+=1; print(f"  {r} inside keepout of {owner}  [{kx0:.1f},{ky0:.1f},{kx1:.1f},{ky1:.1f}]")
print("none" if not bad else f"{bad} violations")
# board edge check
bb=b.GetBoardEdgesBoundingBox(); bx0,by0,bx1,by1=MM(bb.GetLeft()),MM(bb.GetTop()),MM(bb.GetRight()),MM(bb.GetBottom())
print("\nOUTSIDE BOARD:")
bad=0
for r,(x0,y0,x1,y1) in sorted(boxes.items()):
    if x0<bx0-0.01 or y0<by0-0.01 or x1>bx1+0.01 or y1>by1+0.01:
        bad+=1; print(f"  {r} x[{x0:.1f},{x1:.1f}] y[{y0:.1f},{y1:.1f}] vs board x[{bx0:.1f},{bx1:.1f}] y[{by0:.1f},{by1:.1f}]")
print("none" if not bad else f"{bad} outside")
