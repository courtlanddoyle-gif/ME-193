"""Two WAGO 221-415 (5-port) connectors stuck to the latch-side wall of the motor box,
back to back, wire openings facing outwards (one toward each end of the box), levers facing in.
"""
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "../wago"), str(HERE / "../ptr-28483"), str(HERE / "../gear-motor")]
import motor_plate as mp  # noqa: E402
import wago as wg  # noqa: E402

import ptr28483 as box  # noqa: E402

CENTRE_X, CENTRE_Z = 0.0, 45.0   # middle of the pair on the latch wall (box coords, mm; Z from the box base)
BACK_GAP = 2.0                   # between the two backs
DRAFT_K = ((box.IN_TOP_D - box.IN_BOT_D) / 2) / (box.BODY_H - box.FLOOR_Z)


def locations():
    body = box.make_body().val()
    solid = wg.make_wago_solid(5).val()
    locs = wg.wall_pair_locations(-1, CENTRE_X, CENTRE_Z, DRAFT_K, box.IN_BOT_D / 2,
                                  z0=box.FLOOR_Z, gap=BACK_GAP)
    return [wg.push_to_wall(solid, l, body, -1) for l in locs]


if __name__ == "__main__":
    import fasteners as fs
    body, lev = wg.make_wago(5)
    solid = body.union(lev).val()
    others = {"plate": mp.make_plate().val(), "body": box.make_body().val(), "lid": box.make_lid().val()}
    others.update(mp.motor_parts())
    for n, sh, locs in fs.placements():
        for i, l in enumerate(locs):
            others[f"{n}_{i+1}"] = sh.val().moved(l)
    placed = [solid.moved(l) for l in locations()]
    for i, p in enumerate(placed):
        bb = p.BoundingBox()
        # which way the openings face: the front lip sits at the opening end
        print(f"wago {i+1}: x {bb.xmin:.1f}..{bb.xmax:.1f}  y {bb.ymin:.1f}..{bb.ymax:.1f}  z {bb.zmin:.2f}..{bb.zmax:.2f}")
    bad = sum(1 for p in placed for o in others.values() if p.intersect(o).Volume() > 1e-3)
    bad += placed[0].intersect(placed[1]).Volume() > 1e-3
    print("interferences:", bad)
    near = min(p.distance(o) for p in placed for k, o in others.items() if k not in ("plate", "body"))
    print(f"closest other part: {near:.1f} mm; gap to wall: {min(p.distance(others['body']) for p in placed):.3f} mm")

    from make_box_variants import Z_UP_TO_Y_UP
    a = cq.Assembly(name="motor_box_wagos_placed")
    for i, l in enumerate(locations()):
        a.add(body, name=f"mb_wago_221-415_{i+1}_housing", loc=Z_UP_TO_Y_UP * l, color=wg.BODY_COLOR)
        a.add(lev, name=f"mb_wago_221-415_{i+1}_levers", loc=Z_UP_TO_Y_UP * l, color=wg.LEVER_COLOR)
    a.save(str(HERE / "motor_box_wagos_placed.step"))
    print("exported")
