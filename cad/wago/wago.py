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


def wall_pair_locations(wall, centre_x, centre_z, draft_k, wall_y0, z0=0.0, gap=2.0):
    """Two WAGOs stuck to a side wall of a PTR-28483 body (box Z-up frame), back to back,
    wire openings facing outwards (-X and +X), levers facing into the box, ports in a vertical row.
    wall = +1 for the hinge wall (+Y), -1 for the latch wall (-Y). wall_y0 = |y| of the inside wall at z0.
    Each WAGO is tilted to the wall draft; use push_to_wall() to seat it."""
    import math
    out = []
    tilt = cq.Location(cq.Vector(), cq.Vector(1, 0, 0), -wall * math.degrees(math.atan(draft_k)))
    wall_y = wall * (wall_y0 + (centre_z - z0) * draft_k)
    for sgn in (-1, 1):            # openings toward -X, then +X
        if wall > 0:   # part Y -> -Y
            rot = cq.Location(cq.Vector(), cq.Vector(1, 0, sgn), 180)
        else:          # part Y -> +Y
            rot = cq.Location(cq.Vector(), cq.Vector(0, 1, 0), 90 * sgn)
        x = centre_x + sgn * (DEPTH / 2 + gap / 2)
        out.append(cq.Location(cq.Vector(x, wall_y, centre_z)) * tilt * rot)
    return out


def push_to_wall(shape, loc, body, wall, clearance=0.05):
    """Slide shape (at loc) along Y toward/away from the wall until it is `clearance` away."""
    n = cq.Vector(0, wall, 0)
    w = shape.moved(loc)
    if w.intersect(body).Volume() > 1e-6:
        d = -0.5
        while w.moved(cq.Location(n * d)).intersect(body).Volume() > 1e-6:
            d -= 0.5
        w2 = w.moved(cq.Location(n * d))
        d = d + w2.distance(body) - clearance
    else:
        d = w.distance(body) - clearance
    return cq.Location(n * d) * loc
