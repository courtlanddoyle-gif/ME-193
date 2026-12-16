"""
Parametric model of a NEMA 4X nylon PG cable gland (NG-9511 to NG-9517 style),
built from the reference drawing rev. 2-24-23. Units: mm.

Axes are SolidWorks-friendly: Y is up and is the gland axis.
The assembly is shown installed in a 2 mm wall: the outside face of the wall
is at Y = 0 (outside = +Y), the inside face at Y = -WALL.

Run:  python3 cable_gland.py           -> all sizes
      python3 cable_gland.py NG-9514   -> one size
Output goes to ./<part no>/ : assembly STEP + one STEP per part + STL.
Dimensions marked ASSUMED are not on the drawing.
"""
import sys, math
from pathlib import Path
import cadquery as cq

OUT = Path(__file__).parent
WALL = 2.0   # enclosure wall used for the installed assembly (matches PTR-28483)

# Drawing table. A seal bore, B body bore, C thread major dia, D thread length,
# E body length, F washer thickness, G body hex across flats,
# H nut across corners, J nut thickness, K nut across flats.
# thread, cable min/max, hole min/max, then A..K
SIZES = {
    "NG-9511": ("PG-7",   3.0,  4.3, 12.5, 12.8,  4.0,  7.9, 12.1,  8.1, 28.0, 1.0, 15.2, 21.1, 5.3, 19.0),
    "NG-9512": ("PG-9",   4.0,  6.4, 15.2, 15.5,  5.7,  9.6, 14.5,  8.1, 29.8, 1.0, 18.4, 23.2, 4.8, 21.2),
    "NG-9513": ("PG-11",  5.0,  7.5, 18.6, 18.9,  7.4, 13.1, 18.2,  8.1, 31.4, 1.0, 21.4, 26.5, 5.3, 23.9),
    "NG-9514": ("PG-13.5",6.0, 11.0, 20.4, 20.7, 10.7, 15.2, 20.3,  9.1, 34.3, 1.0, 23.9, 29.3, 5.9, 26.8),
    "NG-9515": ("PG-16", 10.0, 13.0, 22.5, 22.8, 13.1, 17.1, 22.2,  9.3, 36.7, 1.0, 26.9, 32.8, 6.5, 29.9),
    "NG-9516": ("PG-21", 13.0, 17.0, 28.3, 28.7, 16.9, 21.8, 28.1, 10.4, 40.9, 1.0, 32.5, 39.4, 7.3, 36.1),
    "NG-9517": ("PG-29", 18.0, 24.0, 37.0, 37.4, 24.8, 29.9, 36.5, 10.9, 45.5, 1.3, 41.3, 50.0, 8.1, 46.0),
}
# PG thread pitch (mm), for the cosmetic-thread note only
PITCH = {"PG-7": 1.27, "PG-9": 1.41, "PG-11": 1.41, "PG-13.5": 1.41,
         "PG-16": 1.41, "PG-21": 1.588, "PG-29": 1.588}

# ---------------- ASSUMED proportions ----------------
HEX_T_RATIO = 0.22      # body hex thickness / G
UPPER_D_RATIO = 0.86    # upper (cable-nut) thread dia / G
SEAL_WALL = 1.2         # body wall around the seal pocket
SEAL_LEN_RATIO = 0.55   # seal length / upper section length
CAP_TOP = 2.5           # cable nut top wall
CAP_OVERHANG = 2.5      # cable nut top above body top
N_FINGERS = 6           # collet slots in body top
N_GRIPS = 16            # grip grooves on cable nut


def hexagon(af, h, y0, corner_d=None):
    """Hex prism along Y, across-flats af, from y0 to y0+h; optional corner trim."""
    s = cq.Workplane("XZ").workplane(offset=-y0).polygon(6, af / math.cos(math.pi / 6)).extrude(-h)
    if corner_d:
        s = s.intersect(cyl(corner_d, h, y0))
    return s


def cyl(d, h, y0):
    """Cylinder along +Y from y0, height h."""
    return cq.Workplane("XZ").workplane(offset=-y0).circle(d / 2).extrude(-h)


def build(pn):
    (thread, cmin, cmax, hmin, hmax, A, B, C, D, E, F, G, H, J, K) = SIZES[pn]
    hex_t = round(HEX_T_RATIO * G, 1)
    up_d = round(UPPER_D_RATIO * G, 1)
    y_hex0 = F                      # body hex sits on the washer
    y_hex1 = y_hex0 + hex_t
    y_bot = y_hex0 - D              # end of mounting thread
    y_top = y_bot + E               # top of body
    up_len = y_top - y_hex1
    seal_od = up_d - 2 * SEAL_WALL
    seal_len = SEAL_LEN_RATIO * up_len

    # ---- body ----
    body = (cyl(C, D, y_bot)
            .union(hexagon(G, hex_t, y_hex0))
            .union(cyl(up_d, up_len, y_hex1)))
    body = body.edges(cq.selectors.NearestToPointSelector((0, y_bot, C / 2))).chamfer(0.6)
    body = body.cut(cyl(B, E + 2, y_bot - 1))
    body = body.cut(cyl(seal_od, seal_len + 0.01, y_top - seal_len))
    slot_len = seal_len + 1.0
    for i in range(N_FINGERS):
        a = 180.0 / N_FINGERS * i
        slot = (cq.Workplane("XY").box(1.2, slot_len, up_d + 2)
                .translate((0, y_top - slot_len / 2 + 0.01, 0))
                .rotate((0, 0, 0), (0, 1, 0), a))
        body = body.cut(slot)

    # ---- cable seal ----
    seal = (cyl(seal_od - 0.2, seal_len, y_top - seal_len)
            .cut(cyl(A, seal_len + 2, y_top - seal_len - 1)))

    # ---- cable nut (dome cap) ----
    cap_od = G + 0.6
    cap_y0 = y_hex1 + 1.0
    cap_h = y_top + CAP_OVERHANG + CAP_TOP - cap_y0
    cap = cyl(cap_od, cap_h, cap_y0)
    cap = cap.faces(">Y").edges().fillet(min(cap_od * 0.18, CAP_TOP + CAP_OVERHANG - 0.3))
    cap = cap.cut(cyl(up_d, y_top + CAP_OVERHANG - cap_y0, cap_y0 - 0.01))
    cap = cap.cut(cyl(A + 1.0, cap_h + 2, cap_y0))
    g_r = 0.6
    for i in range(N_GRIPS):
        a = 2 * math.pi * i / N_GRIPS
        groove = (cyl(2 * g_r, cap_h * 0.6, cap_y0 - 0.1)
                  .translate((cap_od / 2 * math.cos(a), 0, cap_od / 2 * math.sin(a))))
        cap = cap.cut(groove)

    # ---- washer gasket ----
    washer = cyl(G * 1.08, F, 0).cut(cyl(C + 0.2, F + 2, -1))

    # ---- lock nut (inside the wall) ----
    nut = (hexagon(K, J, -WALL - J, corner_d=H)
           .cut(cyl(C, J + 2, -WALL - J - 1)))

    parts = {"body": body, "cable_seal": seal, "cable_nut": cap,
             "washer_gasket": washer, "lock_nut": nut}
    info = dict(thread=thread, pitch=PITCH[thread], cable=(cmin, cmax), hole=(hmin, hmax),
                hex_t=hex_t, up_d=up_d, seal_od=seal_od, seal_len=seal_len)
    return parts, info


def export(pn):
    parts, info = build(pn)
    d = OUT / pn
    d.mkdir(exist_ok=True)
    black, rubber = cq.Color(0.12, 0.12, 0.13), cq.Color(0.2, 0.2, 0.2)
    assy = cq.Assembly(name=pn)
    for name, shape in parts.items():
        assert shape.val().isValid(), f"{pn} {name} invalid"
        cq.exporters.export(shape, str(d / f"{pn}_{name}.step"))
        assy.add(shape, name=name, color=rubber if name in ("cable_seal", "washer_gasket") else black)
    assy.export(str(d / f"{pn}_assembly.step"))
    cq.exporters.export(assy.toCompound(), str(d / f"{pn}_assembly.stl"), tolerance=0.02)
    bb = assy.toCompound().BoundingBox()
    print(f"{pn} {info['thread']:8s} cable {info['cable'][0]}-{info['cable'][1]} mm, "
          f"hole {info['hole'][0]}-{info['hole'][1]} mm, extents "
          f"{bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f}")
    return parts


if __name__ == "__main__":
    for pn in (sys.argv[1:] or SIZES):
        export(pn)
