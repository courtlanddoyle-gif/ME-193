"""
Parametric model of a 60GB-775F style 12 V DC gear motor (775 motor + 60 mm
square spur gearbox) with an L mounting bracket. Built from the supplier drawing.
Units: mm.

Axes (SolidWorks-friendly): Y up, shaft axis along Z.
Gearbox front face at Z = 0, output shaft points +Z, motor extends to -Z.
Shaft centre at X = 0, Y = 0.

Run:  python3 gear_motor.py        -> 60 RPM version (L = 36)
      python3 gear_motor.py 100    -> any speed in the table
Dimensions marked ASSUMED are not on the drawing.
"""
import sys
from pathlib import Path
import cadquery as cq

OUT = Path(__file__).parent

# ---------------- from the drawing ----------------
GB_SQ = 60.0                 # gearbox front flange 60 x 60
GB_ROUND_D = 60.0            # round gearbox housing behind the flange (Ø60)
HOLE_SQ = 50.0               # 4-M4 on 50 x 50
SHAFT_D = 8.0
SHAFT_EXT = 26.0             # gearbox face to shaft tip (includes boss)
FLAT_LEN = 19.0              # D-flat length from tip
FLAT_ACROSS = 7.0            # across the D-flat
BOSS_D, BOSS_H = 24.0, 6.0
MOTOR_D = 42.0
MOTOR_LEN = 69.0             # gearbox rear face to motor end
# gearbox length L by no-load RPM
GB_LEN = {5: 40, 10: 40, 20: 40, 30: 40, 60: 36, 100: 36,
          200: 33.5, 300: 28.5, 500: 28.5, 750: 28.5}
# rated torque kg.cm, for the printout
TORQUE = {5: 60, 10: 50, 20: 37, 30: 33, 60: 17.5, 100: 11.4,
          200: 6.3, 300: 4.8, 500: 3.15, 750: 2.0}

# ---------------- ASSUMED ----------------
GB_CORNER_R = 3.0
GB_FLANGE_T = 5.0            # square flange thickness (photo: "only a few mm")
M4_TAP = 3.3                 # tap drill for M4 holes
M4_DEPTH = 8.0
ASSY_SCREW_R = 26.0          # Phillips screws on the gearbox face (cosmetic)
COLLAR_D, COLLAR_LEN = 44.0, 3.0   # adapter ring between gearbox and motor
END_BOSS_D, END_BOSS_H = 12.0, 3.0  # rear bearing boss on motor end cap
BR_T = 3.0                   # bracket thickness (steel)
BR_DROP = 10.0               # bracket face extends this far below the gearbox before the bend
BR_BASE_LEN = 79.0           # bracket base: ~3/4 of gearbox + motor length (36 + 69 = 105)
BR_CORNER_R = 4.0
BR_RING_R, BR_RING_D = 19.0, 5.0   # 8 extra holes in pairs around the centre (photo)
BR_CENTRE_HOLE = 25.0        # clears the Ø24 boss
BR_HOLE = 4.5                # M4 clearance
BR_SLOT = (5.5, 20.0)        # base mounting slots (width, length), run front-to-back
BR_SLOT_X = 18.0             # slots at +/- this X
BR_SLOT_Z = (-20.0, -60.0)   # slot centres along the base: one front, one rear on each side
SCREW_LEN = 8.0              # M4 x 8 button-head screws


def zcyl(d, z0, h):
    """Cylinder along +Z from z0, height h (negative h goes -Z)."""
    return cq.Workplane("XY").workplane(offset=z0).circle(d / 2).extrude(h)


def make_gearbox(L):
    flange = (cq.Workplane("XY").workplane(offset=-GB_FLANGE_T)
              .rect(GB_SQ, GB_SQ).extrude(GB_FLANGE_T)
              .edges("|Z").fillet(GB_CORNER_R))
    housing = zcyl(GB_ROUND_D, -GB_FLANGE_T + 0.01, -(L - GB_FLANGE_T + 0.01))
    housing = housing.faces("<Z").edges().fillet(1.0)
    gb = flange.union(housing)
    # four M4 tapped holes (modelled at tap drill size) through the square flange corners
    pts = [(x, y) for x in (-HOLE_SQ / 2, HOLE_SQ / 2) for y in (-HOLE_SQ / 2, HOLE_SQ / 2)]
    gb = gb.cut(cq.Workplane("XY").workplane(offset=1).pushPoints(pts)
                .circle(M4_TAP / 2).extrude(-(GB_FLANGE_T + 2)))
    # cosmetic assembly screw heads on the cross
    for x, y in [(ASSY_SCREW_R, 0), (-ASSY_SCREW_R, 0), (0, ASSY_SCREW_R), (0, -ASSY_SCREW_R)]:
        gb = gb.cut(cq.Workplane("XY").center(x, y).circle(2.5).extrude(-0.6))
        gb = gb.cut(cq.Workplane("XY").center(x, y).rect(3.2, 0.6).extrude(-1.2))
        gb = gb.cut(cq.Workplane("XY").center(x, y).rect(0.6, 3.2).extrude(-1.2))
    # boss and shaft
    gb = gb.union(zcyl(BOSS_D, 0, BOSS_H))
    shaft = zcyl(SHAFT_D, 0, SHAFT_EXT).faces(">Z").chamfer(0.5)
    flat_cut = (cq.Workplane("XY").box(SHAFT_D + 2, SHAFT_D, FLAT_LEN + 0.01, centered=(True, False, False))
                .translate((0, SHAFT_D / 2 - (SHAFT_D - FLAT_ACROSS), SHAFT_EXT - FLAT_LEN)))
    shaft = shaft.cut(flat_cut)   # flat on the +Y side
    return gb.union(shaft)


def make_motor(L):
    z0 = -L
    can_len = MOTOR_LEN - COLLAR_LEN - END_BOSS_H
    m = zcyl(COLLAR_D, z0, -COLLAR_LEN)
    can = zcyl(MOTOR_D, z0 - COLLAR_LEN, -can_len)
    can = can.faces("<Z").edges().fillet(1.5)
    m = m.union(can)
    # cooling vents near the rear (cosmetic)
    zv = z0 - COLLAR_LEN - can_len + 10
    for a in (0, 90, 180, 270):
        vent = (cq.Workplane("XY").box(8, 3, 7).translate((0, MOTOR_D / 2, zv))
                .rotate((0, 0, 0), (0, 0, 1), a + 45))
        m = m.cut(vent)
    z_end = z0 - MOTOR_LEN + END_BOSS_H
    m = m.union(zcyl(END_BOSS_D, z_end, -END_BOSS_H))
    # two solder terminals
    for x in (-12, 12):
        m = m.union(cq.Workplane("XY").box(3.5, 0.6, 8).translate((x, 0, z_end - 4)))
    return m


def make_bracket():
    """L bracket: vertical plate on the gearbox face, dropping BR_DROP below the
    gearbox, then bending back into a base that runs under the gearbox and motor."""
    y_bot = -GB_SQ / 2 - BR_DROP - BR_T          # underside of the base
    y_top = GB_SQ / 2
    plate_h = y_top - y_bot
    plate = (cq.Workplane("XY").center(0, (y_top + y_bot) / 2).rect(GB_SQ, plate_h).extrude(BR_T)
             .edges("|Z and >Y").fillet(BR_CORNER_R))
    base = (cq.Workplane("XY").box(GB_SQ, BR_T, BR_BASE_LEN + BR_T, centered=(True, False, False))
            .translate((0, y_bot, -BR_BASE_LEN))
            .edges("|Y and <Z").fillet(BR_CORNER_R))
    br = plate.union(base)
    br = br.edges(cq.selectors.NearestToPointSelector((0, y_bot, BR_T))).fillet(BR_T)  # outside of bend
    br = br.cut(zcyl(BR_CENTRE_HOLE, -1, BR_T + 2))
    pts = [(x, y) for x in (-HOLE_SQ / 2, HOLE_SQ / 2) for y in (-HOLE_SQ / 2, HOLE_SQ / 2)]
    br = br.cut(cq.Workplane("XY").workplane(offset=-1).pushPoints(pts)
                .circle(BR_HOLE / 2).extrude(BR_T + 2))
    import math
    ring = [(BR_RING_R * math.cos(math.radians(a + d)), BR_RING_R * math.sin(math.radians(a + d)))
            for a in (0, 90, 180, 270) for d in (-20, 20)]
    br = br.cut(cq.Workplane("XY").workplane(offset=-1).pushPoints(ring)
                .circle(BR_RING_D / 2).extrude(BR_T + 2))
    w, l = BR_SLOT
    for x in (-BR_SLOT_X, BR_SLOT_X):
        for zc in BR_SLOT_Z:
            slot = (cq.Workplane("XY").box(w, BR_T + 2, l - w).translate((x, y_bot + BR_T / 2, zc))
                    .union(cq.Workplane("XZ").workplane(offset=-(y_bot - 1))
                           .pushPoints([(x, zc - (l - w) / 2), (x, zc + (l - w) / 2)])
                           .circle(w / 2).extrude(-(BR_T + 2))))
            br = br.cut(slot)
    return br


def make_screw(x, y):
    head = zcyl(7.6, BR_T, 2.2).faces(">Z").edges().fillet(0.9)
    head = head.cut(cq.Workplane("XY").workplane(offset=BR_T + 2.2)
                    .polygon(6, 2.5 / 0.866).extrude(-1.3))
    body = zcyl(4.0, BR_T, -SCREW_LEN)
    return head.union(body).translate((x, y, 0))


def export(rpm):
    L = GB_LEN[rpm]
    tag = f"60GB-775F-{rpm}"
    d = OUT / tag
    d.mkdir(exist_ok=True)
    parts = {"gearbox": make_gearbox(L), "motor": make_motor(L), "bracket": make_bracket()}
    screws = [make_screw(x, y) for x in (-HOLE_SQ / 2, HOLE_SQ / 2) for y in (-HOLE_SQ / 2, HOLE_SQ / 2)]
    steel, dark, grey = cq.Color(0.75, 0.76, 0.78), cq.Color(0.2, 0.2, 0.22), cq.Color(0.6, 0.6, 0.62)
    assy = cq.Assembly(name=tag)
    for name, shp in parts.items():
        assert shp.val().isValid(), name
        cq.exporters.export(shp, str(d / f"{tag}_{name}.step"))
        assy.add(shp, name=name, color={"gearbox": grey, "motor": steel, "bracket": dark}[name])
    # screws: one part file, four instances
    screw0 = make_screw(0, 0)
    cq.exporters.export(screw0, str(d / f"{tag}_M4x8_screw.step"))
    for i, (x, y) in enumerate([(x, y) for x in (-25, 25) for y in (-25, 25)]):
        assy.add(screw0, name=f"M4x8_screw_{i+1}", loc=cq.Location((x, y, 0)), color=dark)
    assy.export(str(d / f"{tag}_assembly.step"))
    cq.exporters.export(assy.toCompound(), str(d / f"{tag}_assembly.stl"), tolerance=0.05)
    bb = assy.toCompound().BoundingBox()
    print(f"{tag}: gearbox L={L}, rated torque {TORQUE[rpm]} kg.cm, extents "
          f"{bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm "
          f"(Z {bb.zmin:.1f} to {bb.zmax:.1f})")
    return parts, screws


if __name__ == "__main__":
    for r in (sys.argv[1:] or ["60"]):
        export(int(r))
