"""
Clean solid model of a 22 mm micro cheek block (Harken 233 style), rebuilt from
the manufacturer's IGES surfaces (233.IGS), which do not close into solids.
Units: mm.

Axes (SolidWorks-friendly): Y up. The mounting surface is Y = 0, the block is
64 mm long along X, and the two #10 / 5 mm mounting holes are at X = +/-26 (52 mm
spacing), Z = 0. The sheave axis is vertical (Y) at X = SHEAVE_X, Z = 0; line
runs around the sheave in the XZ plane, between the two straps.

Run:  python3 cheek_block.py
"""
import math
from pathlib import Path
import cadquery as cq

OUT = Path(__file__).parent

# ---- measured from 233.IGS (rounded to 0.01 mm) ----
T = 1.22                     # stainless strap thickness
HOLE_X = 26.0                # mounting holes at +/-26 (52 mm spacing)
MOUNT_HOLE_D = 5.2
FOOT_R = 6.0                 # rounded foot ends, centred on the holes
STRAP_W = 12.6               # strap width through the legs
PLATE_R = 11.89              # round cheek plates (Ø23.78)
SHEAVE_X = -2.10             # sheave sits 2.1 mm off the mounting-hole centre
SHEAVE_Y0, SHEAVE_Y1 = 3.50, 12.39
SHEAVE_R = 11.43             # Ø22.86 flanges ("22 mm sheave")
GROOVE_BOTTOM_R, GROOVE_Y = 9.64, 7.95
GROOVE_LO_Y, GROOVE_HI_Y = 4.09, 11.79
COUNTERBORE_R = 7.95         # bearing pocket in top of sheave
BALL_D, BALL_PCR, BALL_Y, N_BALLS = 3.18, 6.20, 10.46, 8
HUB_R = 4.60
BORE_R = 4.75                # sheave bore clearance around hub
CAP_R, CAP_Y0, CAP_Y1 = 7.21, 12.11, 12.97
RIVET_D = 3.36
HEAD_D = 8.05
TOP_HEAD_Y1 = 15.84          # dome top
BOT_HEAD_Y0 = 0.32           # bottom head, just above the mounting surface
TOP_PLATE_Y0 = 12.97         # underside of the top strap plate
BOT_PLATE_Y1 = 2.87          # top of the bottom strap plate
TOP_HOLE_D, TOP_HOLE_PCR = 3.58, 7.72
TOP_HOLE_ANGLES = (41, 82, 123, -41, -82, -123)   # deg from +X about the sheave axis


def mirrored(half):
    """half: list of (x, y) from left foot to centre; mirror to a closed outline."""
    return half + [(-x, y) for x, y in reversed(half)]


def plan_outline(foot_r, ymin=-1, ymax=20):
    """Plan-view (XZ) shape of a strap: straight band, round feet, round cheek plate."""
    h = ymax - ymin
    wp = lambda: cq.Workplane("XZ", origin=(0, ymax, 0))
    band = wp().rect(2 * HOLE_X, STRAP_W).extrude(h)
    feet = wp().pushPoints([(-HOLE_X, 0), (HOLE_X, 0)]).circle(foot_r).extrude(h)
    plate = wp().center(SHEAVE_X, 0).circle(PLATE_R).extrude(h)
    return band.union(feet).union(plate)


def holes(shape, pts, d):
    return shape.cut(cq.Workplane("XZ", origin=(0, 30, 0)).pushPoints(pts).circle(d / 2).extrude(60))


def make_strap_top():
    # side profile. outer = upper surface, left foot -> centre; inner = lower surface, centre -> left foot
    outer = [(-32.2, 2.43), (-20.88, 2.43), (-19.39, 3.48), (-16.16, 12.35), (-14.50, 14.19)]
    inner = [(-13.53, 12.97), (-15.02, 11.93), (-18.25, 3.06), (-18.85, 2.10), (-20.85, 1.21), (-32.2, 1.21)]
    prof = (outer + [(-x, y) for x, y in reversed(outer)]
            + [(-x, y) for x, y in reversed(inner)] + inner)
    s = cq.Workplane("XY").polyline(prof).close().extrude(PLATE_R + 1, both=True)
    s = s.intersect(plan_outline(FOOT_R))
    s = holes(s, [(-HOLE_X, 0), (HOLE_X, 0)], MOUNT_HOLE_D)
    s = holes(s, [(SHEAVE_X, 0)], RIVET_D + 0.1)
    tp = [(SHEAVE_X + TOP_HOLE_PCR * math.cos(math.radians(a)), TOP_HOLE_PCR * math.sin(math.radians(a)))
          for a in TOP_HOLE_ANGLES]
    return holes(s, tp, TOP_HOLE_D)


def make_strap_bottom():
    top = [(-31.8, 1.21), (-20.85, 1.21), (-18.85, 2.04), (-16.86, BOT_PLATE_Y1)]
    bot = [(-16.86, BOT_PLATE_Y1 - T), (-17.99, 1.18), (-20.85, 0.0), (-31.8, 0.0)]
    prof = (top + [(-x, y) for x, y in reversed(top)]
            + [(-x, y) for x, y in reversed(bot)] + bot)
    s = cq.Workplane("XY").polyline(prof).close().extrude(PLATE_R + 1, both=True)
    s = s.intersect(plan_outline(FOOT_R - 0.4))
    s = holes(s, [(-HOLE_X, 0), (HOLE_X, 0)], MOUNT_HOLE_D)
    return holes(s, [(SHEAVE_X, 0)], RIVET_D + 0.1)


def make_sheave():
    r_round = 0.5
    prof = [(BORE_R, SHEAVE_Y0), (SHEAVE_R - r_round, SHEAVE_Y0), (SHEAVE_R, SHEAVE_Y0 + r_round),
            (SHEAVE_R, GROOVE_LO_Y)]
    w = cq.Workplane("XY").polyline(prof).threePointArc((GROOVE_BOTTOM_R, GROOVE_Y), (SHEAVE_R, GROOVE_HI_Y))
    w = w.polyline([(SHEAVE_R, GROOVE_HI_Y), (SHEAVE_R, SHEAVE_Y1 - r_round),
                    (SHEAVE_R - r_round, SHEAVE_Y1), (COUNTERBORE_R, SHEAVE_Y1),
                    (COUNTERBORE_R, BALL_Y), (BORE_R, BALL_Y)]).close()
    sh = w.revolve(360, (0, 0, 0), (0, 1, 0))
    race = (cq.Workplane("XY").center(BALL_PCR, BALL_Y).circle(BALL_D / 2 + 0.03)
            .revolve(360, (-BALL_PCR, 0, 0), (-BALL_PCR, 1, 0)))
    sh = sh.cut(race)
    return sh.translate((SHEAVE_X, 0, 0))


def make_ball():
    return cq.Workplane("XY").sphere(BALL_D / 2)


def ball_locations():
    return [cq.Location((SHEAVE_X + BALL_PCR * math.cos(a), BALL_Y, BALL_PCR * math.sin(a)))
            for a in [math.radians(22.5 + 45 * k) for k in range(N_BALLS)]]


def ycyl(r, y0, y1, x=SHEAVE_X):
    return cq.Workplane("XZ", origin=(0, y1, 0)).center(x, 0).circle(r).extrude(y1 - y0)


def make_hub():
    return ycyl(HUB_R, BOT_PLATE_Y1, CAP_Y0).cut(ycyl(RIVET_D / 2, 0, 20))


def make_cap():
    return ycyl(CAP_R, CAP_Y0, CAP_Y1).cut(ycyl(RIVET_D / 2, 0, 20))


def make_rivet():
    shaft = ycyl(RIVET_D / 2, BOT_HEAD_Y0, TOP_HEAD_Y1 - 0.5)
    top = ycyl(HEAD_D / 2, TOP_PLATE_Y0 + T, TOP_HEAD_Y1).faces(">Y").edges().fillet(1.4)
    bot = ycyl(HEAD_D / 2, BOT_HEAD_Y0, BOT_PLATE_Y1 - T).faces("<Y").edges().fillet(0.5)
    return shaft.union(top).union(bot)


def build():
    return {"strap_top": make_strap_top(), "strap_bottom": make_strap_bottom(),
            "sheave": make_sheave(), "hub": make_hub(), "bearing_cap": make_cap(),
            "rivet": make_rivet()}


if __name__ == "__main__":
    parts = build()
    ball = make_ball()
    tag = "233_cheek_block"
    steel, black, grey = cq.Color(0.80, 0.81, 0.83), cq.Color(0.12, 0.12, 0.13), cq.Color(0.6, 0.6, 0.62)
    colours = {"strap_top": steel, "strap_bottom": steel, "sheave": black,
               "hub": grey, "bearing_cap": grey, "rivet": steel}
    assy = cq.Assembly(name=tag)
    for n, s in parts.items():
        assert s.val().isValid(), n
        cq.exporters.export(s, str(OUT / f"{tag}_{n}.step"))
        assy.add(s, name=n, color=colours[n])
    cq.exporters.export(ball, str(OUT / f"{tag}_ball.step"))
    for i, loc in enumerate(ball_locations()):
        assy.add(ball, name=f"ball_{i+1}", loc=loc, color=grey)
    assy.export(str(OUT / f"{tag}_assembly.step"))
    cq.exporters.export(assy.toCompound(), str(OUT / f"{tag}_assembly.stl"), tolerance=0.01)

    # interference check between parts
    solids = dict(parts)
    for i, loc in enumerate(ball_locations()):
        solids[f"ball_{i+1}"] = ball.val().moved(loc)
    names = list(solids)
    get = lambda n: solids[n].val() if hasattr(solids[n], "val") else solids[n]
    clashes = []
    for a in range(len(names)):
        for b in range(a + 1, len(names)):
            v = get(names[a]).intersect(get(names[b])).Volume()
            if v > 1e-3:
                clashes.append(f"{names[a]} / {names[b]}: {v:.3f} mm^3")
    bb = assy.toCompound().BoundingBox()
    print(f"extents {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f} mm")
    print("interferences:", clashes or "none")
