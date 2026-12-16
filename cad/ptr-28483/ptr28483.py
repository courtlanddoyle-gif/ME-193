"""
Parametric model of a gray ABS hinged enclosure (PTR-28483 style),
built from the reference drawing dated 9/5/2025. Units: mm.

Axes: X = 210 mm lid width, Y = 160 mm lid depth (latches at -Y, hinges at +Y),
Z = up. The bottom of the feet sits at Z = 0.

Run:  python3 ptr28483.py   -> writes STEP + STL files next to this script.
Dimensions marked ASSUMED are not on the drawing and were estimated.
"""
from pathlib import Path
import cadquery as cq

OUT = Path(__file__).parent

# ---------------- drawing dimensions ----------------
WALL = 2.0
LID_W, LID_D = 210.0, 160.0            # 8.27 x 6.30 lid footprint
OVERALL_H = 100.0                      # 3.94 closed height
BODY_H = 80.0                          # 3.15 body height (to parting line)
FOOT_H = 1.5                           # .06 feet
IN_TOP_W, IN_TOP_D = 187.3, 139.6      # inside top
IN_BOT_W, IN_BOT_D = 184.3, 137.3      # inside bottom
INSIDE_DEPTH = 87.5                    # 3.44 inside depth, body + lid
OVERALL_D = 183.0                      # 7.20 incl. hinges / latches
LATCH_W, LATCH_H = 36.0, 46.6          # 1.42 wide, 1.84 tall

# inside floor bosses: dia 3.5 x 12
FLOOR_HOLES = ([(x, y) for x in (-80, -40, 0, 40, 80) for y in (-52.5, 52.5)]
               + [(-80, 0), (80, 0)])
FLOOR_HOLE_D = 3.5
# underside holes: dia 2.3 x 8 (170 x 120 corners + 90 pitch on the ends)
BOTTOM_HOLES = [(x, y) for x in (-85, 85) for y in (-60, -45, 45, 60)]
BOTTOM_HOLE_D = 2.3

# ---------------- ASSUMED dimensions ----------------
CORNER_R = 6.0          # outside corner radius in plan
FLANGE_H = 6.0          # rim at top of body that meets the lid
BOSS_D, BOSS_H = 7.0, 5.0
FOOT_W = 4.0            # width of perimeter foot rim
HINGE_X = 78.0          # hinge / latch centres (+/- X), scaled from drawing
TAB_W = 20.0            # padlock tab
LID_TOP_FILLET = 3.0

FLOOR_Z = FOOT_H + WALL                # inside floor height
LID_H = OVERALL_H - BODY_H             # 20
LID_CAVITY = INSIDE_DEPTH - (BODY_H - FLOOR_Z)   # inside depth that lives in the lid
EAR = (OVERALL_D - LID_D) / 2          # 11.5 how far hinges/latches stick out


def rrect_sketch(w, d, r):
    return cq.Sketch().rect(w, d).vertices().fillet(r)


def tapered_block(w0, d0, z0, w1, d1, z1, r):
    """Rounded-rectangle loft from (w0,d0) at z0 to (w1,d1) at z1."""
    return (cq.Workplane("XY").workplane(offset=z0)
            .placeSketch(rrect_sketch(w0, d0, r),
                         rrect_sketch(w1, d1, r).moved(cq.Location((0, 0, z1 - z0))))
            .loft())


def make_body():
    # tapered walls: outside = inside + 2*wall
    outer = tapered_block(IN_BOT_W + 2 * WALL, IN_BOT_D + 2 * WALL, FOOT_H,
                          IN_TOP_W + 2 * WALL, IN_TOP_D + 2 * WALL, BODY_H, CORNER_R)
    flange = (cq.Workplane("XY").workplane(offset=BODY_H - FLANGE_H)
              .placeSketch(rrect_sketch(LID_W, LID_D, CORNER_R)).extrude(FLANGE_H))
    body = outer.union(flange)

    cavity = tapered_block(IN_BOT_W, IN_BOT_D, FLOOR_Z,
                           IN_TOP_W + (IN_TOP_W - IN_BOT_W) * 0.01,
                           IN_TOP_D + (IN_TOP_D - IN_BOT_D) * 0.01,
                           BODY_H + 0.5, CORNER_R - WALL)
    body = body.cut(cavity)

    # perimeter foot rim
    bw, bd = IN_BOT_W + 2 * WALL, IN_BOT_D + 2 * WALL
    feet = (cq.Workplane("XY")
            .placeSketch(rrect_sketch(bw, bd, CORNER_R)
                         .push([(0, 0)]).rect(bw - 2 * FOOT_W, bd - 2 * FOOT_W, mode="s"))
            .extrude(FOOT_H))
    body = body.union(feet)

    # inside floor bosses with dia 3.5 holes
    pts = FLOOR_HOLES + BOTTOM_HOLES
    bosses = (cq.Workplane("XY").workplane(offset=FLOOR_Z - 0.1).pushPoints(pts)
              .circle(BOSS_D / 2).extrude(BOSS_H + 0.1))
    body = body.union(bosses)
    floor_holes = (cq.Workplane("XY").workplane(offset=FLOOR_Z).pushPoints(FLOOR_HOLES)
                   .circle(FLOOR_HOLE_D / 2).extrude(BOSS_H + 1))
    bottom_holes = (cq.Workplane("XY").workplane(offset=FOOT_H - 0.1).pushPoints(BOTTOM_HOLES)
                    .circle(BOTTOM_HOLE_D / 2).extrude(WALL + BOSS_H - 1.0))
    body = body.cut(floor_holes).cut(bottom_holes)

    # padlock tab at front centre
    tab = (cq.Workplane("XY").workplane(offset=BODY_H - 4)
           .center(0, -LID_D / 2 - EAR / 2 + 0.5)
           .rect(TAB_W, EAR + 1).extrude(4)
           .faces(">Z").workplane().circle(3.0).cutThruAll())
    body = body.union(tab)

    # hinge knuckles (body side) at back
    for sx in (-1, 1):
        knuckle = (cq.Workplane("YZ").workplane(offset=sx * HINGE_X - 15)
                   .center(LID_D / 2 + EAR - 5.5, BODY_H).circle(5.5).extrude(8)
                   .union(cq.Workplane("YZ").workplane(offset=sx * HINGE_X + 7)
                          .center(LID_D / 2 + EAR - 5.5, BODY_H).circle(5.5).extrude(8)))
        leaf = (cq.Workplane("XY").workplane(offset=BODY_H - 12)
                .center(sx * HINGE_X, LID_D / 2 + EAR / 2 - 1).rect(30, EAR - 2).extrude(12 - 5.5))
        gap = (cq.Workplane("XY").workplane(offset=BODY_H - 12)
               .center(sx * HINGE_X, LID_D / 2 + EAR / 2 - 1).rect(14.5, EAR).extrude(12))
        body = body.union(knuckle).union(leaf.cut(gap))
    return body


def make_lid():
    lid = (cq.Workplane("XY").workplane(offset=BODY_H)
           .placeSketch(rrect_sketch(LID_W, LID_D, CORNER_R)).extrude(LID_H)
           .faces(">Z").edges().fillet(LID_TOP_FILLET))
    pocket = (cq.Workplane("XY").workplane(offset=BODY_H - 0.1)
              .placeSketch(rrect_sketch(IN_TOP_W, IN_TOP_D, CORNER_R - WALL))
              .extrude(LID_CAVITY + 0.1))
    lid = lid.cut(pocket)
    # lid hinge knuckle (centre) + leaf
    for sx in (-1, 1):
        kn = (cq.Workplane("YZ").workplane(offset=sx * HINGE_X - 6.75)
              .center(LID_D / 2 + EAR - 5.5, BODY_H).circle(5.5).extrude(13.5))
        leaf = (cq.Workplane("XY").workplane(offset=BODY_H)
                .center(sx * HINGE_X, LID_D / 2 + EAR / 2 - 1).rect(13.5, EAR - 2).extrude(8))
        pin = (cq.Workplane("YZ").workplane(offset=sx * HINGE_X - 15)
               .center(LID_D / 2 + EAR - 5.5, BODY_H).circle(1.5).extrude(30))
        lid = lid.union(kn).union(leaf).cut(pin)
    # lid padlock tab
    tab = (cq.Workplane("XY").workplane(offset=BODY_H)
           .center(0, -LID_D / 2 - EAR / 2 + 0.5).rect(TAB_W, EAR + 1).extrude(4)
           .faces(">Z").workplane().circle(3.0).cutThruAll())
    return lid.union(tab)


def make_latch(sx):
    """Simplified over-centre latch at front, separate part."""
    y_out = -LID_D / 2 - EAR
    z_top = OVERALL_H - 2
    z_bot = OVERALL_H - LATCH_H
    upper = (cq.Workplane("XY").workplane(offset=BODY_H - FLANGE_H)
             .center(sx * HINGE_X, y_out + 2.5).rect(LATCH_W, 5).extrude(z_top - (BODY_H - FLANGE_H)))
    lower = (cq.Workplane("XY").workplane(offset=z_bot)
             .center(sx * HINGE_X, -LID_D / 2 + 2.0).rect(LATCH_W, 8).extrude(BODY_H - FLANGE_H - z_bot)
             .union(cq.Workplane("XY").workplane(offset=BODY_H - FLANGE_H - 4)
                    .center(sx * HINGE_X, (y_out - LID_D / 2 + 6) / 2 + 1.25)
                    .rect(LATCH_W, abs(y_out + LID_D / 2 - 6) + 2.5).extrude(4)))
    hook = (cq.Workplane("XY").workplane(offset=z_top - 3)
            .center(sx * HINGE_X, y_out + 5 + 3).rect(LATCH_W, 6).extrude(3))
    latch = upper.union(lower).union(hook)
    # grip ribs
    for i in range(4):
        latch = latch.cut(cq.Workplane("XY").workplane(offset=z_bot + 4 + i * 3.5)
                          .center(sx * HINGE_X, -LID_D / 2 - 2).rect(LATCH_W - 8, 1.5).extrude(1.5))
    return latch


if __name__ == "__main__":
    body, lid = make_body(), make_lid()
    latches = [make_latch(-1), make_latch(1)]

    cq.exporters.export(body, str(OUT / "ptr28483_body.step"))
    cq.exporters.export(lid, str(OUT / "ptr28483_lid.step"))
    cq.exporters.export(latches[0].union(latches[1]), str(OUT / "ptr28483_latches.step"))

    gray, clear = cq.Color(0.62, 0.64, 0.66), cq.Color(0.55, 0.57, 0.6)
    assy = (cq.Assembly(name="PTR-28483")
            .add(body, name="body", color=gray)
            .add(lid, name="lid", color=clear)
            .add(latches[0], name="latch_left", color=cq.Color(0.45, 0.46, 0.48))
            .add(latches[1], name="latch_right", color=cq.Color(0.45, 0.46, 0.48)))
    assy.export(str(OUT / "ptr28483_assembly.step"))
    cq.exporters.export(body, str(OUT / "ptr28483_body.stl"), tolerance=0.05)
    cq.exporters.export(lid, str(OUT / "ptr28483_lid.stl"), tolerance=0.05)

    bb = assy.toCompound().BoundingBox()
    print(f"assembly extents: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm")
    print(f"body valid={body.val().isValid()} lid valid={lid.val().isValid()}")
