"""
Aluminium adapter plate for the motor box (PTR-28483 enclosure). It screws onto
the enclosure's moulded floor bosses, and the 60GB-775F gear motor's L-bracket
bolts onto it. The plate's slots run perpendicular to the bracket's slots, so
each bolt sits where two slots cross and the motor can be adjusted in both
directions.

Motor position (as in the build photo, box hung with hinges up): hinge side,
left end, output shaft pointing out through the left wall.

Everything is exported in the motor box's coordinates (Y-up, same as
../ptr-28483/motor_box): feet on Y = 0, latches toward +Z, hinges toward -Z,
box centred on X = Z = 0. In SolidWorks: Insert Component, click the green
check without clicking in the view, and the part lands in place
(origin to origin).

Run:  python3 motor_plate.py
"""
import sys, math
from pathlib import Path
import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ptr-28483"))
sys.path.insert(0, str(HERE.parent / "gear-motor"))
import ptr28483 as box
import gear_motor as gm

# ---------------- plate ----------------
PLATE_T = 3.175                    # 1/8" aluminium sheet (5052-H32 suggested)
PLATE_X = (-91.0, 91.0)            # full floor: inside of walls at boss-top height is +/-92.25
PLATE_Y = (-67.5, 67.5)            # full floor: inside of walls at boss-top height is +/-68.7
PLATE_CORNER_R = 5.0
# every enclosure floor mounting boss (12 x Ø3.5 pilot holes, ptr28483.FLOOR_HOLES)
SCREW_BOSSES = list(box.FLOOR_HOLES)
SCREW_CLEAR_D = 4.3                # #8 wood screw clearance
# motor position
GB_FACE_X = -44.0                  # gearbox front face, box x. Leaves ~22 mm from the shaft tip to the left
                                   # wall for the shaft coupler (as in the photo) and puts the plate slots
                                   # midway between the floor bosses
MOTOR_Y = 33.0                     # motor axis, front-to-back (hinge side)
SLOT_W = 5.5                       # same as the bracket slots (M5)
SLOT_LEN = 20.0                    # overall slot length (gives +/-7.25 mm travel with M5)

BOSS_TOP = box.FLOOR_Z + box.BOSS_H                 # plate underside, box coords
PLATE_TOP = BOSS_TOP + PLATE_T
INNER_HALF_W_FLOOR = box.IN_BOT_W / 2               # inside of the walls at the floor

# motor frame -> box frame (box Z-up): shaft (motor +Z) -> box -X, motor +Y -> box +Z
BR_BOTTOM = -(gm.GB_SQ / 2 + gm.BR_DROP + gm.BR_T)               # bracket underside in motor frame
SHAFT_Z = PLATE_TOP - BR_BOTTOM
MOTOR_LOC = (cq.Location(cq.Vector(GB_FACE_X, MOTOR_Y, SHAFT_Z))
             * cq.Location(cq.Vector(), cq.Vector(0, 0, 1), -90)
             * cq.Location(cq.Vector(), cq.Vector(1, 0, 0), 90))
Z_UP_TO_Y_UP = cq.Location(cq.Vector(), cq.Vector(1, 0, 0), -90)   # (x,y,z) -> (x, z, -y)


def motor_to_box(x, z):
    """Point on the bracket base (motor frame X, Z) -> box (x, y)."""
    return GB_FACE_X - z, MOTOR_Y - x


def holes_under_motor():
    """Plate holes covered by the motor / bracket in top view (no screws go in these)."""
    x0, x1 = GB_FACE_X - gm.SHAFT_EXT, GB_FACE_X + gm.GB_LEN[60] + gm.MOTOR_LEN + 5   # shaft tip (-x) .. motor end (+x)
    y0, y1 = MOTOR_Y - gm.GB_SQ / 2, MOTOR_Y + gm.GB_SQ / 2
    lo_x, hi_x = min(x0, x1), max(x0, x1)
    return [(x, y) for x, y in SCREW_BOSSES if lo_x <= x <= hi_x and y0 <= y <= y1]


def screwed_holes():
    covered = holes_under_motor()
    return [h for h in SCREW_BOSSES if h not in covered]


def bracket_slot_centres():
    return [motor_to_box(sx * gm.BR_SLOT_X, zc) for sx in (-1, 1) for zc in gm.BR_SLOT_Z]


def make_plate():
    w, d = PLATE_X[1] - PLATE_X[0], PLATE_Y[1] - PLATE_Y[0]
    cx, cy = sum(PLATE_X) / 2, sum(PLATE_Y) / 2
    p = (cq.Workplane("XY").workplane(offset=BOSS_TOP).center(cx, cy)
         .rect(w, d).extrude(PLATE_T).edges("|Z").fillet(PLATE_CORNER_R))
    p = p.cut(cq.Workplane("XY").workplane(offset=BOSS_TOP - 1).pushPoints(SCREW_BOSSES)
              .circle(SCREW_CLEAR_D / 2).extrude(PLATE_T + 2))
    # slots across the box (along Y), perpendicular to the bracket's slots (along X)
    p = p.cut(cq.Workplane("XY").workplane(offset=BOSS_TOP - 1).pushPoints(bracket_slot_centres())
              .slot2D(SLOT_LEN, SLOT_W, angle=90).extrude(PLATE_T + 2))
    return p


def motor_parts():
    L = gm.GB_LEN[60]
    parts = {"gearbox": gm.make_gearbox(L), "motor": gm.make_motor(L), "bracket": gm.make_bracket()}
    for i, (x, y) in enumerate([(x, y) for x in (-25, 25) for y in (-25, 25)]):
        parts[f"M4x8_screw_{i+1}"] = gm.make_screw(x, y)
    return {k: v.val().moved(MOTOR_LOC) for k, v in parts.items()}


def y_up(shape):
    return shape.moved(Z_UP_TO_Y_UP)


if __name__ == "__main__":
    plate = make_plate().val()
    motor = motor_parts()
    body, lid = box.make_body().val(), box.make_lid().val()
    latches = [box.make_latch(-1).val(), box.make_latch(1).val()]
    assert plate.isValid()
    # slot / screw-hole clearance (edge to edge)
    for sx, sy in bracket_slot_centres():
        for bx, by in SCREW_BOSSES:
            dy = max(0.0, abs(by - sy) - (SLOT_LEN - SLOT_W) / 2)
            gap = math.hypot(bx - sx, dy) - SLOT_W / 2 - SCREW_CLEAR_D / 2
            assert gap > 3.0, f"slot at ({sx:.1f},{sy:.1f}) too close to hole ({bx},{by}): {gap:.2f} mm"
    print(f"shaft tip to left wall: {GB_FACE_X - gm.SHAFT_EXT + INNER_HALF_W_FLOOR:.1f} mm")

    # ---- checks (box coords) ----
    print(f"plate {PLATE_X[1]-PLATE_X[0]:.0f} x {PLATE_Y[1]-PLATE_Y[0]:.0f} x {PLATE_T} mm, "
          f"underside on boss tops at {BOSS_TOP:.2f} mm above the box base")
    print(f"shaft axis {SHAFT_Z:.2f} mm above the box base, gearbox face at x = {GB_FACE_X:.2f}")
    for n, s in [("plate", plate)] + list(motor.items()):
        for bn, b in (("box body", body), ("lid", lid), ("latch L", latches[0]), ("latch R", latches[1])):
            v = s.intersect(b).Volume()
            if v > 1e-3:
                print(f"  INTERFERENCE {n} / {bn}: {v:.3f} mm^3")
    for n in ("bracket",):
        v = motor[n].intersect(plate).Volume()
        print(f"  bracket / plate overlap: {v:.4f} mm^3 (0 = sitting on top)")
    allm = cq.Compound.makeCompound(list(motor.values())).BoundingBox()
    print(f"motor+bracket: x {allm.xmin:.1f}..{allm.xmax:.1f}  y {allm.ymin:.1f}..{allm.ymax:.1f}  "
          f"z {allm.zmin:.2f}..{allm.zmax:.2f}  (lid inside top at z = {box.BODY_H + box.LID_CAVITY:.1f})")
    for c in bracket_slot_centres():
        print(f"  slot centre x {c[0]:.2f}  y {c[1]:.2f}")

    # ---- export (motor box Y-up coords) ----
    alu, grey, steel, dark = (cq.Color(0.78, 0.80, 0.83), cq.Color(0.6, 0.6, 0.62),
                              cq.Color(0.75, 0.76, 0.78), cq.Color(0.2, 0.2, 0.22))
    cq.exporters.export(cq.Workplane().add(y_up(plate)), str(HERE / "motor_box_adapter_plate.step"))
    ma = cq.Assembly(name="motor_box_gear_motor_placed")
    cols = {"gearbox": grey, "motor": steel, "bracket": dark}
    for n, s in motor.items():
        ma.add(cq.Workplane().add(y_up(s)), name=f"mb_{n}", color=cols.get(n, dark))
    ma.export(str(HERE / "motor_box_gear_motor_placed.step"))
    # flat DXF for cutting (mm, plate's own coords: lower-left corner at 0,0)
    flat = (make_plate().translate((-PLATE_X[0], -PLATE_Y[0], -BOSS_TOP))
            .faces(">Z").wires())
    cq.exporters.export(cq.Workplane().add(flat.vals()), str(HERE / "motor_box_adapter_plate_mm.dxf"))
