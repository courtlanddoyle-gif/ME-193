"""
Fasteners for the motor box adapter plate. Exported in motor box coordinates
(Y-up), ready to insert origin to origin, like the plate.

Motor bracket -> adapter plate: 4 x M5 x 16 hex bolts (ISO 4017), fed up from
underneath before the plate goes in the box. The hex head sits in the 5 mm gap
between the plate and the box floor. An M5 washer and hex nut go on top of the
bracket.

Adapter plate -> box: #8 x 5/16" pan-head wood screws into the enclosure's
Ø3.5 floor-boss pilot holes, in every plate hole except the ones covered by the
motor / bracket (mp.holes_under_motor()). Threads are simplified to plain cylinders.

Run:  python3 fasteners.py
"""
import math
from pathlib import Path
import cadquery as cq
import motor_plate as mp
import gear_motor as gm

HERE = Path(__file__).resolve().parent

# ---- M5 hex bolt / washer / nut (ISO 4017 / ISO 7089 / ISO 4032) ----
M5_D, M5_LEN = 5.0, 16.0
M5_HEAD_AF, M5_HEAD_K = 8.0, 3.5
M5_NUT_AF, M5_NUT_M = 8.0, 4.7
WASHER_OD, WASHER_ID, WASHER_T = 10.0, 5.3, 1.0
# ---- #8 pan-head wood screw ----
WS_HEAD_D, WS_HEAD_H = 7.9, 2.8      # #8 pan head (0.311" x 0.11")
WS_SHANK_D = 4.17                    # #8 major diameter (in the plate's Ø4.3 hole)
WS_MODEL_THREAD_D = 3.4              # threaded part modelled just under the Ø3.5 pilot (real threads cut into it)
WS_LEN = 5 / 16 * 25.4               # 7.94 mm under the head
WS_TIP = 2.0

def hex_prism(af, h, z0=0.0):
    return (cq.Workplane("XY").workplane(offset=z0).polygon(6, af / math.cos(math.pi / 6)).extrude(h)
            .edges(">Z or <Z").chamfer(0.3))


def make_bolt():
    """Origin = underside of the head bearing face... i.e. z=0 is where the head meets the shank;
    head goes down (-z), shank up (+z)."""
    head = hex_prism(M5_HEAD_AF, M5_HEAD_K, -M5_HEAD_K)
    shank = cq.Workplane("XY").circle(M5_D / 2).extrude(M5_LEN).faces(">Z").chamfer(0.5)
    return head.union(shank)


def make_washer():
    return cq.Workplane("XY").circle(WASHER_OD / 2).circle(WASHER_ID / 2).extrude(WASHER_T)


def make_nut():
    return hex_prism(M5_NUT_AF, M5_NUT_M).cut(cq.Workplane("XY").circle(M5_D / 2 - 0.4).extrude(M5_NUT_M))


def make_wood_screw():
    """Origin = underside of the head (sits on the plate top); screw points -z."""
    head = (cq.Workplane("XY").circle(WS_HEAD_D / 2).extrude(WS_HEAD_H)
            .faces(">Z").edges().fillet(1.2))
    for a in (0, 90):     # Phillips recess (cosmetic)
        head = head.cut(cq.Workplane("XY").box(4.0, 1.0, 2.0).translate((0, 0, WS_HEAD_H))
                        .rotate((0, 0, 0), (0, 0, 1), a))
    shank = cq.Workplane("XY").workplane(offset=-mp.PLATE_T).circle(WS_SHANK_D / 2 * 0.98).extrude(mp.PLATE_T)
    thread_len = WS_LEN - mp.PLATE_T - WS_TIP
    thread = (cq.Workplane("XY").workplane(offset=-mp.PLATE_T - thread_len)
              .circle(WS_MODEL_THREAD_D / 2).extrude(thread_len))
    tip = cq.Workplane().add(cq.Solid.makeCone(0.3, WS_MODEL_THREAD_D / 2, WS_TIP, cq.Vector(0, 0, -WS_LEN)))
    return head.union(shank).union(thread).union(tip)


def bolt_points():
    return mp.bracket_slot_centres()


def placements():
    """(name, shape, [Locations in box Z-up coords])"""
    bracket_top = mp.PLATE_TOP + gm.BR_T
    return [
        ("M5x16_hex_bolt", make_bolt(), [cq.Location(cq.Vector(x, y, mp.BOSS_TOP)) for x, y in bolt_points()]),
        ("M5_washer", make_washer(), [cq.Location(cq.Vector(x, y, bracket_top)) for x, y in bolt_points()]),
        ("M5_hex_nut", make_nut(), [cq.Location(cq.Vector(x, y, bracket_top + WASHER_T)) for x, y in bolt_points()]),
        ("no8x5-16_pan_wood_screw", make_wood_screw(),
         [cq.Location(cq.Vector(x, y, mp.PLATE_TOP)) for x, y in mp.screwed_holes()]),
    ]


if __name__ == "__main__":
    import ptr28483 as box
    plate = mp.make_plate().val()
    body = box.make_body().val()
    motor = mp.motor_parts()
    assert plate.isValid()
    others = {"plate": plate, "box body": body, **motor}
    print(f"gap under plate {mp.BOSS_TOP - box.FLOOR_Z:.2f} mm, hex head {M5_HEAD_K} mm")
    bolt_top = mp.BOSS_TOP + M5_LEN
    nut_top = mp.PLATE_TOP + gm.BR_T + WASHER_T + M5_NUT_M
    print(f"M5 bolt sticks out {bolt_top - nut_top:.2f} mm above the nut")
    print(f"wood screw tip {mp.PLATE_TOP - WS_LEN - box.FLOOR_Z:.2f} mm above the box floor")
    print("holes left empty (under the motor):", mp.holes_under_motor())
    print("wood screws:", len(mp.screwed_holes()))
    bad = 0
    for name, shape, locs in placements():
        assert shape.val().isValid(), name
        for i, loc in enumerate(locs):
            inst = shape.val().moved(loc)
            for on, o in others.items():
                v = inst.intersect(o).Volume()
                if v > 1e-3:
                    bad += 1
                    print(f"  INTERFERENCE {name}#{i+1} / {on}: {v:.3f} mm^3")
    print("fastener interferences:", bad)

    # export: one part file per fastener type + a placed assembly (motor box Y-up coords)
    zinc, black = cq.Color(0.72, 0.73, 0.75), cq.Color(0.15, 0.15, 0.16)
    assy = cq.Assembly(name="motor_box_fasteners_placed")
    for name, shape, locs in placements():
        cq.exporters.export(shape, str(HERE / f"mb_{name}.step"))
        for i, loc in enumerate(locs):
            assy.add(shape, name=f"mb_{name}_{i+1}", loc=mp.Z_UP_TO_Y_UP * loc,
                     color=black if "wood" in name else zinc)
    assy.export(str(HERE / "motor_box_fasteners_placed.step"))
    cq.exporters.export(cq.Workplane().add(mp.y_up(plate)), str(HERE / "motor_box_adapter_plate.step"))
    print("exported")
