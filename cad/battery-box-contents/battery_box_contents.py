"""Power-Sonic PS-1270 12 V 7 Ah SLA battery and WAGO 221-413 3-port lever connector
(McMaster 8904T12), plus their positions inside the battery box (PTR-28483 copy).

Part frames (SolidWorks Y-up):
  battery: standing upright, base on Y = 0, length along X, terminals at the -X end of the top.
  wago:    base on Y = 0, 3 ports across X, wire openings facing +Z.

Battery box placement (matches the photo, viewed through the lid with the hinges on the right):
  battery lies on its side with the label up, long way along the box, top cover (terminals)
  facing the hinge wall, terminals toward the -X end, pushed against the latch wall and the +X end
  wall, sitting on the floor bosses. Two WAGOs stuck to the hinge wall, levers facing in,
  wire openings facing the battery terminals (-X).
"""
import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "../ptr-28483"))
import ptr28483 as box  # noqa: E402

# ---------------- PS-1270 (datasheet; +/-2 mm) ----------------
BAT_L, BAT_W, BAT_H, BAT_TH = 151.0, 65.0, 94.0, 100.0
BAT_LID_H = 12.0            # blue top cover (ASSUMED from photos)
BAT_EDGE_R = 2.0
TERM_X = -BAT_L / 2 + 9.0   # terminals near the -X end (ASSUMED from the datasheet drawing)
TERM_Z = (-20.0, 20.0)      # (+ red, - black)
TAB_W, TAB_T, TAB_H = 4.75, 0.8, 6.0   # F1 faston 0.187" x 0.032", reaches TH = 100

# ---------------- WAGO 221-413 (McMaster 8904T12 drawing) ----------------
WG_W, WG_D, WG_H = 18.8, 18.6, 8.4
WG_LEVER_T = 1.0
WG_PITCH = 5.65
WG_HOLE_W, WG_HOLE_H, WG_HOLE_Z0 = 5.0, 4.4, 0.6

# ---------------- placement in the battery box (box Z-up coords) ----------------
CLEAR = 2.0                       # gap to the latch wall and the +X end wall
WAGO_X = (2.0, 27.0)              # centres along the hinge wall
WAGO_Z = 40.0                     # centre height above the box base


def make_battery():
    case_h = BAT_H - BAT_LID_H
    case = (cq.Workplane("XY").box(BAT_L - 1.0, case_h, BAT_W - 1.0, centered=(True, False, True))
            .edges("|Y").fillet(BAT_EDGE_R))
    lid = (cq.Workplane("XY").box(BAT_L, BAT_LID_H, BAT_W, centered=(True, False, True))
           .translate((0, case_h, 0)).edges("|Y").fillet(BAT_EDGE_R).faces(">Y").edges().fillet(1.0))
    # shallow terminal recess at the -X end of the cover
    recess = cq.Workplane("XY").box(16, 1.5, BAT_W - 12, centered=(False, False, True)).translate(
        (-BAT_L / 2 + 1, BAT_H - 1.5, 0))
    lid = lid.cut(recess)
    parts = {"case": case, "cover": lid}
    for i, z in enumerate(TERM_Z):
        base = cq.Workplane("XY").box(7, 2.0, 7).translate((TERM_X, BAT_H - 1.5 + 1.0, z))
        tab = (cq.Workplane("XY").box(TAB_W, TAB_H + 0.5, TAB_T, centered=(True, False, True))
               .translate((TERM_X, BAT_H - 0.5, z)))
        tab = tab.cut(cq.Workplane("XY").box(1.6, 1.6, 2).translate((TERM_X, BAT_TH - 2.5, z)))
        parts[f"term_base_{'pos' if i == 0 else 'neg'}"] = base
        parts[f"terminal_{'pos' if i == 0 else 'neg'}"] = tab
    return parts


def battery_solid():
    s = None
    for p in make_battery().values():
        s = p if s is None else s.union(p)
    return s


def make_wago():
    body_h = WG_H - WG_LEVER_T
    zf, zb = WG_D / 2, -WG_D / 2           # front (wire entry) / back
    body = (cq.Workplane("XY").box(WG_W, body_h, WG_D, centered=(True, False, True))
            .edges("|Y").fillet(1.2).faces(">Y").edges("|X and >Z").fillet(3.0))
    # foot lip at the front bottom
    body = body.union(cq.Workplane("XY").box(WG_W - 0.4, 0.6, 1.0).translate((0, 0.3, zf - 0.2)))
    xs = [(-1 + i) * WG_PITCH * 1.1 for i in range(3)]
    for x in xs:   # wire openings
        body = body.cut(cq.Workplane("XY").box(WG_HOLE_W, WG_HOLE_H, 12, centered=(True, False, False))
                        .edges("|Z").fillet(0.6).translate((x, WG_HOLE_Z0, zf - 12 + 0.01)))
    for x in xs:   # test/hinge windows on the rear of the top
        body = body.cut(cq.Workplane("XY").box(4.0, 1.0, 4.0).translate((x, body_h - 0.5 + 0.01, zb + 4.0)))
    levers = None
    for x in xs:
        lv = (cq.Workplane("XY").box(5.6, WG_LEVER_T + 2.0, 12.0, centered=(True, False, False))
              .translate((x, body_h - 2.0, zf - 12.3))
              .edges("|Y").fillet(1.0).faces(">Y").edges().fillet(0.4))
        levers = lv if levers is None else levers.union(lv)
    levers = levers.cut(body)
    return body, levers


def battery_box_locations():
    """Locations in the Z-up box frame."""
    floor_top = box.FLOOR_Z + box.BOSS_H                 # battery rests on the 5 mm floor bosses
    y0 = -box.IN_BOT_D / 2 + CLEAR                        # latch wall side
    x1 = box.IN_BOT_W / 2 - CLEAR                         # +X end wall
    # battery part (Y-up, standing) lying on its side: part X -> box X, part Y -> box Y, part Z -> box Z
    bat = cq.Location(cq.Vector(x1 - BAT_L / 2, y0, floor_top + BAT_W / 2))
    # wago: part X -> box -Z, part Y -> box -Y (levers face in), part Z -> box -X (openings face -X)
    k = ((box.IN_TOP_D - box.IN_BOT_D) / 2) / (box.BODY_H - box.FLOOR_Z)   # wall draft (y per z)
    tilt = cq.Location(cq.Vector(), cq.Vector(1, 0, 0), -math.degrees(math.atan(k)))
    wall_y = box.IN_BOT_D / 2 + (WAGO_Z - box.FLOOR_Z) * k
    rot = cq.Location(cq.Vector(), cq.Vector(1, 0, -1), 180)
    wagos = [cq.Location(cq.Vector(x, wall_y, WAGO_Z)) * tilt * rot for x in WAGO_X]
    return bat, wagos


if __name__ == "__main__":
    sys.path.insert(0, str(HERE / "../ptr-28483"))
    from make_box_variants import Z_UP_TO_Y_UP

    bat_parts = make_battery()
    bat = battery_solid()
    wbody, wlev = make_wago()
    wago = wbody.union(wlev)
    for n, s in (("battery", bat), ("wago", wago)):
        bb = s.val().BoundingBox()
        print(f"{n}: valid={s.val().isValid()}  {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f}")

    bat_loc, wago_locs = battery_box_locations()
    body, lid = box.make_body().val(), box.make_lid().val()
    latches = [box.make_latch(s).val() for s in (-1, 1)]
    others = {"body": body, "lid": lid, "latch_l": latches[0], "latch_r": latches[1]}
    placed = {"battery": bat.val().moved(bat_loc)}
    # push each wago against the wall (keep 0.05 mm so they don't count as interfering)
    nrm = cq.Vector(0, 1, 0)
    for i, loc in enumerate(wago_locs):
        w = wago.val().moved(loc)
        d = w.distance(body)
        if w.intersect(body).Volume() > 1e-6:
            d = -1.0
            while w.moved(cq.Location(nrm * d)).intersect(body).Volume() > 1e-6:
                d -= 0.5
        step = d - 0.05
        wago_locs[i] = cq.Location(nrm * step) * loc
        placed[f"wago_{i+1}"] = wago.val().moved(wago_locs[i])
        print(f"wago {i+1}: gap to wall {placed[f'wago_{i+1}'].distance(body):.3f} mm")
    bad = 0
    for pn, p in placed.items():
        for on, o in list(others.items()) + [(k, v) for k, v in placed.items() if k > pn]:
            v = p.intersect(o).Volume()
            if v > 1e-3:
                bad += 1
                print(f"  INTERFERENCE {pn} / {on}: {v:.3f}")
    print("interferences:", bad)
    bbb = placed["battery"].BoundingBox()
    print(f"battery in box: x {bbb.xmin:.1f}..{bbb.xmax:.1f}  y {bbb.ymin:.1f}..{bbb.ymax:.1f}  z {bbb.zmin:.1f}..{bbb.zmax:.1f}")
    print(f"battery top to lid top-of-body (z={box.BODY_H}): {box.BODY_H - bbb.zmax:.1f} mm; "
          f"terminal tips to hinge wall: {box.IN_BOT_D/2 - bbb.ymax:.1f} mm")
    print(f"battery to latch wall {placed['battery'].distance(body):.2f} mm")

    # ---- exports
    colors = {"case": cq.Color(0.86, 0.87, 0.86), "cover": cq.Color(0.20, 0.28, 0.62),
              "term_base_pos": cq.Color(0.80, 0.10, 0.10), "term_base_neg": cq.Color(0.08, 0.08, 0.08),
              "terminal_pos": cq.Color(0.85, 0.85, 0.87), "terminal_neg": cq.Color(0.85, 0.85, 0.87)}
    cq.exporters.export(bat, str(HERE / "PS-1270_battery.step"))
    cq.exporters.export(wago, str(HERE / "WAGO_221-413.step"))
    bat_asm = cq.Assembly(name="PS-1270_battery_colored")
    for n, p in bat_parts.items():
        bat_asm.add(p, name=f"ps1270_{n}", color=colors[n])
    bat_asm.save(str(HERE / "PS-1270_battery_colored.step"))

    grey, orange = cq.Color(0.45, 0.45, 0.47), cq.Color(0.95, 0.55, 0.10)
    a = cq.Assembly(name="battery_box_contents_placed")
    a.add(bat, name="battery_box_PS-1270_battery", loc=Z_UP_TO_Y_UP * bat_loc, color=cq.Color(0.86, 0.87, 0.86))
    for i, loc in enumerate(wago_locs):
        a.add(wbody, name=f"battery_box_wago_{i+1}", loc=Z_UP_TO_Y_UP * loc, color=grey)
        a.add(wlev, name=f"battery_box_wago_{i+1}_levers", loc=Z_UP_TO_Y_UP * loc, color=orange)
    a.save(str(HERE / "battery_box_contents_placed.step"))
    print("exported")
