"""
Winch drum bracket: 0.09" laser-cut sheet metal with two 90 deg bends (U bracket).
Flat-pattern geometry was read directly from "Winch Drum Bracket.SLDPRT"
(its embedded geometry), then folded here with the same bend settings:
inside bend radius 0.09", K-factor 0.5.

Dimensions below are in INCHES; files are exported in mm (SolidWorks shows either).

Folded part axes (SolidWorks-friendly): Y up. The base lies on Y = 0 (outside face
down, screwed to the board), centred on the origin; the ears point +Y. The axle
holes are on the X axis direction, centre at Y = AXLE_HEIGHT, Z = 0.

Run:  python3 winch_bracket.py
"""
import math
from pathlib import Path
import cadquery as cq

OUT = Path(__file__).parent
IN = 25.4

# ---- flat pattern, from the SLDPRT ----
T = 0.09                      # thickness
HALF_W = 1.0                  # 2.0 wide centre panel
BEND_X = 1.25                 # bend lines at +/-1.25 (also where the ear taper starts)
EAR_X = 2.75                  # ear hole / end-arc centre
EAR_R = 0.5                   # rounded ear tip
EAR_HOLE_D = 0.375
BOLT_HOLE_D = 0.201
BOLT_HOLES = [(sx * 0.77663, sz * 0.62130) for sx in (-1, 1) for sz in (-1, 1)]
# ---- bend settings, from the SLDPRT sheet-metal feature ----
BEND_R = 0.09                 # inside radius
K = 0.5
BEND_ANGLE = 90.0

BA = math.radians(BEND_ANGLE) * (BEND_R + K * T)      # bend allowance = 0.2121"
FLAT_END = BEND_X - BA / 2                            # where the flat base stops
EAR_START = BEND_X + BA / 2                           # where the flat ear starts (in the flat)

def ear_half_width(x):
    """Half width of the flat pattern at flat position x (x >= BEND_X, before the tip arc)."""
    # tangent point from (BEND_X, HALF_W) to circle (EAR_X, 0, EAR_R)
    dx, dy = EAR_X - BEND_X, -HALF_W
    d2 = dx * dx + dy * dy
    L = math.sqrt(d2 - EAR_R ** 2)
    # unit vector along the tangent line from the start point
    ang = math.atan2(dy, dx) + math.asin(EAR_R / math.sqrt(d2))
    return HALF_W + (x - BEND_X) * math.tan(ang)


def tangent_point():
    dx, dy = EAR_X - BEND_X, -HALF_W
    d = math.hypot(dx, dy)
    ang = math.atan2(dy, dx) + math.asin(EAR_R / d)
    L = math.sqrt(d * d - EAR_R ** 2)
    return BEND_X + L * math.cos(ang), HALF_W + L * math.sin(ang)


def flat_outline():
    """Closed 2D outline of the flat blank in the (x, z) plane, as a Workplane wire on XZ."""
    tx, tz = tangent_point()
    w = (cq.Workplane("XY")
         .moveTo(-BEND_X, HALF_W).lineTo(BEND_X, HALF_W).lineTo(tx, tz)
         .threePointArc((EAR_X + EAR_R, 0), (tx, -tz))
         .lineTo(BEND_X, -HALF_W).lineTo(-BEND_X, -HALF_W).lineTo(-tx, -tz)
         .threePointArc((-EAR_X - EAR_R, 0), (-tx, tz)).close())
    return w


def make_flat():
    """Flat pattern (as laser cut), lying in the XZ plane, 0.09 thick in +Y."""
    s = flat_outline().extrude(T)                          # in XY plane, thickness along Z
    cut = (cq.Workplane("XY").workplane(offset=-1).pushPoints(BOLT_HOLES).circle(BOLT_HOLE_D / 2).extrude(2)
           .union(cq.Workplane("XY").workplane(offset=-1).pushPoints([(-EAR_X, 0), (EAR_X, 0)])
                  .circle(EAR_HOLE_D / 2).extrude(2)))
    s = s.cut(cut)
    # rotate so the sheet lies in XZ with thickness along +Y
    return s.rotate((0, 0, 0), (1, 0, 0), -90)


def make_ear(side):
    """Ear standing up from the bend. Built on a YZ workplane: local x -> world Y (up),
    local y -> world Z (across), extruded along +X (the sheet thickness)."""
    tx, tz = tangent_point()
    w0 = ear_half_width(EAR_START)
    up0 = T + BEND_R                                   # ear starts level with the bend centre
    hole_up = EAR_X - EAR_START
    ear = (cq.Workplane("YZ", origin=(FLAT_END + BEND_R, up0, 0))
           .moveTo(0, w0).lineTo(tx - EAR_START, tz)
           .threePointArc((EAR_X + EAR_R - EAR_START, 0), (tx - EAR_START, -tz))
           .lineTo(0, -w0).close()
           .extrude(T))
    ear = ear.cut(cq.Workplane("YZ", origin=(FLAT_END, up0, 0)).center(hole_up, 0)
                  .circle(EAR_HOLE_D / 2).extrude(1))
    return ear if side > 0 else ear.mirror("YZ")


def make_bend(side, n_seg=8):
    """90 deg bend, inside radius BEND_R, built from short slices so its width follows
    the flat-pattern taper (the taper starts at the bend line)."""
    out = None
    for i in range(n_seg):
        a0, a1 = BEND_ANGLE * i / n_seg, BEND_ANGLE * (i + 1) / n_seg
        xm = FLAT_END + BA * (i + 0.5) / n_seg          # flat position at slice middle
        hw = HALF_W if xm <= BEND_X else ear_half_width(xm)
        ring = (cq.Solid.makeCylinder(BEND_R + T, 2 * hw, cq.Vector(0, 0, -hw))
                .cut(cq.Solid.makeCylinder(BEND_R, 2 * hw, cq.Vector(0, 0, -hw))))
        ray = lambda a, r: (r * math.cos(math.radians(a - 90)), r * math.sin(math.radians(a - 90)))
        sector = (cq.Workplane("XY").workplane(offset=-hw - 1)
                  .polyline([(0, 0), ray(a0, 1), ray((a0 + a1) / 2, 1.5), ray(a1, 1)]).close()
                  .extrude(2 * hw + 2))
        sl = cq.Workplane("XY").add(ring).intersect(sector)
        out = sl if out is None else out.union(sl)
    out = out.translate((FLAT_END, T + BEND_R, 0))      # bend centre, axis along Z
    return out if side > 0 else out.mirror("YZ")


def make_folded():
    base = cq.Workplane("XZ", origin=(0, T, 0)).rect(2 * FLAT_END, 2 * HALF_W).extrude(T)
    base = base.cut(cq.Workplane("XZ", origin=(0, 2, 0)).pushPoints(BOLT_HOLES)
                    .circle(BOLT_HOLE_D / 2).extrude(3))
    out = base
    for side in (1, -1):
        out = out.union(make_bend(side)).union(make_ear(side))
    return out


AXLE_HEIGHT = T + BEND_R + (EAR_X - EAR_START)         # axle centre above the base underside


if __name__ == "__main__":
    folded = make_folded()
    flat = make_flat()
    for n, s in (("folded", folded), ("flat_pattern", flat)):
        v = s.val()
        assert v.isValid(), n
        bb = v.BoundingBox()
        print(f"{n}: valid, {bb.xlen:.4f} x {bb.ylen:.4f} x {bb.zlen:.4f} in, vol {v.Volume():.4f} in^3")
    print(f"axle hole centre {AXLE_HEIGHT:.4f} in above base underside; "
          f"ears {2 * (FLAT_END + BEND_R + T):.4f} in outside, {2 * (FLAT_END + BEND_R):.4f} in inside")
    mm = lambda s: cq.Workplane("XY").add(s.val().scale(IN))
    cq.exporters.export(mm(folded), str(OUT / "Winch_Drum_Bracket_folded.step"))
    cq.exporters.export(mm(flat), str(OUT / "Winch_Drum_Bracket_flat.step"))
    cq.exporters.export(mm(folded), str(OUT / "Winch_Drum_Bracket_folded.stl"), tolerance=0.02)
    # DXF of the flat blank for the laser (inches)
    dxf = cq.Workplane("XY").add(flat_outline().val()).add(
        [cq.Wire.makeCircle(BOLT_HOLE_D / 2, cq.Vector(x, z, 0), cq.Vector(0, 0, 1)) for x, z in BOLT_HOLES] +
        [cq.Wire.makeCircle(EAR_HOLE_D / 2, cq.Vector(x, 0, 0), cq.Vector(0, 0, 1)) for x in (-EAR_X, EAR_X)])
    cq.exporters.export(dxf, str(OUT / "Winch_Drum_Bracket_flat_inches.dxf"))
