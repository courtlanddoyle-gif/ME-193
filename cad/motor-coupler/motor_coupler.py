"""Shaft coupler: 60GB-775F motor shaft (Ø8 mm, D-flat) -> 3/8" intermediary shaft.

Made from 3/4" round bar stock: Ø8 mm hole drilled all the way through, a 3/8" hole
drilled half way from the other end (with its 118° drill-point bottom), and two
M3 tapped holes (one per shaft) holding M3 socket head cap screws used as set screws.

Part frame (SolidWorks Y-up): coupler axis on Z, motor end at Z = 0,
intermediary end at Z = COUPLER_LEN, set screws on +Y.
"""
import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
IN = 25.4

# ---- edit these to match the real part ----
STOCK_D = 0.75 * IN            # 3/4" bar
COUPLER_LEN = 1.0 * IN         # cut length (estimated from your photo, ~1.35 x the diameter)
MOTOR_BORE_D = 8.0             # motor shaft Ø8 (drilled through)
SHAFT2_D = 0.375 * IN          # intermediary shaft (assumed 3/8")
SHAFT2_DEPTH = COUPLER_LEN / 2 # "half way through" (full-diameter depth, drill point beyond)
DRILL_POINT = 118.0
EDGE_CHAMFER = 0.5

TAP_DRILL_D = 2.5              # M3 x 0.5 tap drill
SCREW_Z = (COUPLER_LEN / 4, 3 * COUPLER_LEN / 4)   # motor-side, intermediary-side

# M3 socket head cap screw (ISO 4762)
SHCS_HEAD_D, SHCS_HEAD_H = 5.5, 3.0
SHCS_HEX_AF, SHCS_HEX_DEPTH = 2.5, 1.5
SHCS_LEN = 8.0
SHCS_MODEL_D = TAP_DRILL_D     # threaded shank modelled at the tap-drill size (no false interference)

# motor shaft D-flat: flat is 7 mm across -> flat face 3.0 mm from the axis
MOTOR_FLAT_Y = 7.0 - MOTOR_BORE_D / 2


def make_coupler():
    c = cq.Workplane("XY").circle(STOCK_D / 2).extrude(COUPLER_LEN).edges().chamfer(EDGE_CHAMFER)
    c = c.cut(cq.Workplane("XY").circle(MOTOR_BORE_D / 2).extrude(COUPLER_LEN))
    # 3/8" blind hole from the far end, with drill point
    z0 = COUPLER_LEN - SHAFT2_DEPTH
    c = c.cut(cq.Workplane("XY").workplane(offset=z0).circle(SHAFT2_D / 2).extrude(SHAFT2_DEPTH))
    tip_h = (SHAFT2_D / 2) / math.tan(math.radians(DRILL_POINT / 2))
    c = c.cut(cq.Workplane().add(cq.Solid.makeCone(0, SHAFT2_D / 2, tip_h,
                                                   cq.Vector(0, 0, z0 - tip_h))))
    # M3 tapped holes from +Y down to the bores
    for z in SCREW_Z:
        c = c.cut(cq.Workplane("XZ").workplane(offset=-STOCK_D).center(0, z)
                  .circle(TAP_DRILL_D / 2).extrude(STOCK_D))   # XZ normal is -Y: offset -STOCK_D puts it at +Y
    return c


def make_shcs(length=SHCS_LEN):
    """M3 SHCS, Y-up: head on top, head underside at Y = 0, shank down -Y."""
    head = cq.Workplane("XZ").circle(SHCS_HEAD_D / 2).extrude(-SHCS_HEAD_H)       # y 0..3
    head = head.faces(">Y").edges().chamfer(0.3)
    hex_ = (cq.Workplane("XZ").workplane(offset=-SHCS_HEAD_H).polygon(6, SHCS_HEX_AF / math.cos(math.pi / 6))
            .extrude(SHCS_HEX_DEPTH))
    head = head.cut(hex_)
    shank = cq.Workplane("XZ").circle(SHCS_MODEL_D / 2).extrude(length).faces("<Y").chamfer(0.3)
    return head.union(shank)


def screw_locations():
    """(head-underside y, z) for each screw in the coupler frame: tip touches the shaft."""
    tips = (MOTOR_FLAT_Y, SHAFT2_D / 2)       # motor side lands on the D-flat
    return [(tip + SHCS_LEN, z) for tip, z in zip(tips, SCREW_Z)]


if __name__ == "__main__":
    sys.path[:0] = [str(HERE / "../motor-box-plate"), str(HERE / "../ptr-28483"), str(HERE / "../gear-motor")]
    import gear_motor as gm
    import motor_plate as mp
    import ptr28483 as box

    coupler = make_coupler()
    screw = make_shcs()
    assert coupler.val().isValid() and screw.val().isValid()
    print(f"coupler volume {coupler.val().Volume():.1f} mm^3")
    for (y, z), name in zip(screw_locations(), ("motor side", "intermediary side")):
        out = y - STOCK_D / 2
        print(f"{name}: screw at z={z:.2f}, threads showing above the coupler {out:.2f} mm (~{out/0.5:.0f} threads)")

    # --- placed in the motor box: motor shaft tip seats against the step between the two bores
    seat = gm.SHAFT_EXT - (COUPLER_LEN - SHAFT2_DEPTH)
    in_motor = cq.Location(cq.Vector(0, 0, seat))
    placed = {"coupler": coupler.val().moved(mp.MOTOR_LOC * in_motor)}
    for i, (y, z) in enumerate(screw_locations()):
        placed[f"set_screw_{i+1}"] = screw.val().moved(mp.MOTOR_LOC * in_motor * cq.Location(cq.Vector(0, y, z)))

    # interference checks (Z-up box frame)
    others = dict(mp.motor_parts())
    others.update(body=box.make_body().val(), lid=box.make_lid().val(), plate=mp.make_plate().val())
    bad = 0
    for pn, p in placed.items():
        for on, o in others.items():
            v = p.intersect(o).Volume()
            if v > 0.05:
                bad += 1
                print(f"  INTERFERENCE {pn} / {on}: {v:.3f} mm^3")
    print("interferences:", bad)
    bb = placed["coupler"].BoundingBox()
    print(f"coupler box x {bb.xmin:.1f}..{bb.xmax:.1f}; inner left wall at floor ~ x {-box.IN_BOT_W/2:.1f}")
    print(f"free shaft length on the motor between gearbox boss and coupler: {seat - gm.BOSS_H:.1f} mm")

    # --- exports
    alu, black = cq.Color(0.80, 0.81, 0.83), cq.Color(0.12, 0.12, 0.13)
    cq.exporters.export(coupler, str(HERE / "motor_coupler.step"))
    cq.exporters.export(screw, str(HERE / "M3x8_socket_head_cap_screw.step"))
    a = cq.Assembly(name="motor_coupler_assembly")
    a.add(coupler, name="motor_coupler", color=alu)
    for i, (y, z) in enumerate(screw_locations()):
        a.add(screw, name=f"M3x8_set_screw_{i+1}", loc=cq.Location(cq.Vector(0, y, z)), color=black)
    a.save(str(HERE / "motor_coupler_assembly.step"))
    b = cq.Assembly(name="motor_box_coupler_placed")
    for n, s in placed.items():
        b.add(s.moved(mp.Z_UP_TO_Y_UP), name=f"mb_{n}", color=alu if n == "coupler" else black)
    b.save(str(HERE / "motor_box_coupler_placed.step"))
    print("exported")
