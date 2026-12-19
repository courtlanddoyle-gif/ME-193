"""WAGO 221 series lever connectors: 221-413 (3-port, McMaster 8904T12) and 221-415 (5-port).

Part frame (SolidWorks Y-up): base on Y = 0, ports in a row along X, wire openings facing +Z,
centred on X and Z. Body (transparent like the real ones) and orange levers are separate bodies.
"""
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent

WIDTH = {3: 18.8, 5: 29.9}       # 221-413 / 221-415
DEPTH, HEIGHT = 18.6, 8.4
LEVER_T = 1.0
PITCH = 5.9
HOLE_W, HOLE_H, HOLE_Y0 = 5.0, 4.4, 0.6
BODY_COLOR = cq.Color(0.80, 0.84, 0.86, 0.55)
LEVER_COLOR = cq.Color(0.95, 0.55, 0.10)


def make_wago(n=3):
    w = WIDTH[n]
    body_h = HEIGHT - LEVER_T
    zf, zb = DEPTH / 2, -DEPTH / 2            # front (wire entry) / back
    body = (cq.Workplane("XY").box(w, body_h, DEPTH, centered=(True, False, True))
            .edges("|Y").fillet(1.2).faces(">Y").edges("|X and >Z").fillet(3.0))
    body = body.union(cq.Workplane("XY").box(w - 0.4, 0.6, 1.0).translate((0, 0.3, zf - 0.2)))   # front lip
    xs = [(i - (n - 1) / 2) * PITCH for i in range(n)]
    for x in xs:   # wire openings
        body = body.cut(cq.Workplane("XY").box(HOLE_W, HOLE_H, 12, centered=(True, False, False))
                        .edges("|Z").fillet(0.6).translate((x, HOLE_Y0, zf - 12 + 0.01)))
    for x in xs:   # lever hinge windows on the rear of the top
        body = body.cut(cq.Workplane("XY").box(4.0, 1.0, 4.0).translate((x, body_h - 0.5 + 0.01, zb + 4.0)))
    levers = None
    for x in xs:
        lv = (cq.Workplane("XY").box(5.6, LEVER_T + 2.0, 12.0, centered=(True, False, False))
              .translate((x, body_h - 2.0, zf - 12.3))
              .edges("|Y").fillet(1.0).faces(">Y").edges().fillet(0.4))
        levers = lv if levers is None else levers.union(lv)
    levers = levers.cut(body)
    return body, levers


def make_wago_solid(n=3):
    b, l = make_wago(n)
    return b.union(l)


if __name__ == "__main__":
    for n, pn in ((3, "221-413"), (5, "221-415")):
        b, l = make_wago(n)
        s = b.union(l)
        bb = s.val().BoundingBox()
        print(f"{pn}: valid={s.val().isValid()} {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f}")
        cq.exporters.export(s, str(HERE / f"WAGO_{pn}.step"))
        a = cq.Assembly(name=f"WAGO_{pn}_colored")
        a.add(b, name=f"wago_{pn}_housing", color=BODY_COLOR)
        a.add(l, name=f"wago_{pn}_levers", color=LEVER_COLOR)
        a.save(str(HERE / f"WAGO_{pn}_colored.step"))
