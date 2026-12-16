"""
Adafruit Perma-Proto half-sized breadboard PCB (product 571 / 1609) with an
Arduino Nano ESP32 (ABX00083, with headers) plugged in at one end, straddling
the centre channel. Units: mm.

Breadboard (from Adafruit's tech specs): 3.2" x 2.0" (81 x 51 mm), 0.063" FR4,
1.2 mm plated holes on a 0.1" grid, 30 columns of A-E / F-J 5-hole strips,
4 power rails, 2 x 0.125" mounting holes 2.9" apart.

Nano ESP32: Arduino's official STEP (docs.arduino.cc, ABX00083-step.zip,
CC BY-SA) for the PCB and components. Its header bodies are replaced with
standard 0.1" male headers (pins down, black spacer under the board) to match
the "with headers" version, which plugs into the breadboard.

Axes (SolidWorks-friendly): Y up, breadboard underside on Y = 0, the board's
3.2" length along X and 2.0" width along Z, centred on the origin.
Columns 1..30 run -X -> +X; rows A..E are at -Z, F..J at +Z.
The Nano sits in columns 1-15, rows D and H, USB-C toward the -X edge.

Run:  python3 breadboard_esp32.py   (downloads the Arduino STEP if not present)
"""
import io, sys, zipfile, urllib.request
from pathlib import Path
import cadquery as cq

OUT = Path(__file__).parent
IN = 25.4
P = 0.1 * IN                                  # 2.54 mm pitch

# ---- breadboard ----
BB_L, BB_W, BB_T = 3.2 * IN, 2.0 * IN, 0.063 * IN
BB_CORNER_R = 2.5                             # ASSUMED
HOLE_D = 1.2
MOUNT_D, MOUNT_X = 0.125 * IN, 1.45 * IN      # 2.9" apart, on the centre line (ASSUMED position)
COLS = [(k - 14.5) * P for k in range(30)]    # column 1 at -36.83 ... column 30 at +36.83
ROW_Z = {r: -(0.15 + 0.1 * i) * IN for i, r in enumerate("EDCBA")}
ROW_Z.update({r: (0.15 + 0.1 * i) * IN for i, r in enumerate("FGHIJ")})
RAIL_Z = [-0.85 * IN, -0.75 * IN, 0.75 * IN, 0.85 * IN]   # ASSUMED: 0.2" outside rows A / J
PAD_D, PAD_T = 2.0, 0.035                     # ASSUMED gold pad rings on both faces

# ---- Nano ESP32 (Arduino STEP coordinates: x along board, y across, z up, PCB z -1.61..0) ----
NANO_URL = "https://docs.arduino.cc/resources/models/ABX00083-step.zip"
NANO_STEP = OUT / "_vendor" / "NANO_ESP32.step"
NANO_PCB_T = 1.61
NANO_PIN_X0 = 3.81                            # first pin centre (USB end)
NANO_ROW_Y = (1.27, 16.51)                    # 0.6" row spacing
N_PINS = 15
# ---- male header (standard 0.1") ----
SPACER_H = 2.5
PIN_SQ = 0.64
PIN_ABOVE = 1.5                               # pin tip above the Nano PCB top
PIN_BELOW_SPACER = 6.0

# placement
FIRST_COL = 1
ROW_LOW, ROW_HIGH = "D", "H"                  # 0.25" + 0.35" = 0.6"
Y_SPACER_BOT = BB_T
Y_NANO_BOT = BB_T + SPACER_H
NANO_DY = Y_NANO_BOT + NANO_PCB_T              # Arduino z -> world Y offset


def nano_location():
    """Arduino STEP coords -> world: rotate -90 deg about X ((x,y,z) -> (x, z, -y)),
    then put pin 1 on column FIRST_COL / row H, and pin row y=16.51 on row D."""
    dx = COLS[FIRST_COL - 1] - NANO_PIN_X0
    dz = ROW_Z[ROW_HIGH] + NANO_ROW_Y[0]
    assert abs((-NANO_ROW_Y[1] + dz) - ROW_Z[ROW_LOW]) < 1e-6
    return cq.Location(cq.Vector(dx, NANO_DY, dz)) * cq.Location(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), -90)


def load_nano():
    if not NANO_STEP.exists():
        NANO_STEP.parent.mkdir(exist_ok=True)
        data = urllib.request.urlopen(NANO_URL, timeout=60).read()
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            NANO_STEP.write_bytes(z.read("NANO_ESP32.step"))
    s = cq.importers.importStep(str(NANO_STEP))
    keep = []
    for so in s.solids().vals():
        bb = so.BoundingBox()
        is_header = (bb.zmax > 8.0 and bb.zmin < -3.0 and bb.xlen > 15 and bb.ylen < 2.7)
        if not is_header:
            keep.append(so)
    return cq.Compound.makeCompound(keep), len(s.solids().vals()) - len(keep)


def make_breadboard():
    bb = (cq.Workplane("XZ", origin=(0, BB_T, 0)).rect(BB_L, BB_W).extrude(BB_T)
          .edges("|Y").fillet(BB_CORNER_R))
    term = [(x, ROW_Z[r]) for x in COLS for r in "ABCDEFGHIJ"]
    rails = [(x, z) for x in COLS for z in RAIL_Z]
    holes = term + rails
    pads = None
    for y0 in (BB_T, -PAD_T):            # rings on top and bottom
        ring = (cq.Workplane("XZ", origin=(0, y0 + PAD_T, 0)).pushPoints(holes)
                .circle(PAD_D / 2).extrude(PAD_T))
        pads = ring if pads is None else pads.union(ring)
    bb = bb.cut(cq.Workplane("XZ", origin=(0, 5, 0)).pushPoints(holes).circle(HOLE_D / 2).extrude(10))
    bb = bb.cut(cq.Workplane("XZ", origin=(0, 5, 0)).pushPoints([(-MOUNT_X, 0), (MOUNT_X, 0)])
                .circle(MOUNT_D / 2).extrude(10))
    pads = pads.cut(cq.Workplane("XZ", origin=(0, 5, 0)).pushPoints(holes).circle(HOLE_D / 2).extrude(10))
    return bb, pads, len(holes)


def make_header(row):
    """One 15-pin male header in world coords, in breadboard row `row`."""
    z = ROW_Z[row]
    x0 = COLS[FIRST_COL - 1]
    xs = [x0 + i * P for i in range(N_PINS)]
    spacer = (cq.Workplane("XZ", origin=(0, Y_SPACER_BOT + SPACER_H, 0))
              .center(x0 + (N_PINS - 1) * P / 2, z).rect(N_PINS * P, P).extrude(SPACER_H)
              .edges("|Y").chamfer(0.3))
    y_top = NANO_DY + PIN_ABOVE
    y_bot = Y_SPACER_BOT - PIN_BELOW_SPACER
    pins = (cq.Workplane("XZ", origin=(0, y_top, 0)).pushPoints([(x, z) for x in xs])
            .rect(PIN_SQ, PIN_SQ).extrude(y_top - y_bot)
            .faces("<Y or >Y").chamfer(0.15))
    return spacer, pins


if __name__ == "__main__":
    board, pads, n_holes = make_breadboard()
    nano, n_removed = load_nano()
    nano_w = cq.Workplane("XY").add(nano.moved(nano_location()))
    hdr = {r: make_header(r) for r in (ROW_LOW, ROW_HIGH)}
    spacers = hdr[ROW_LOW][0].union(hdr[ROW_HIGH][0])
    pins = hdr[ROW_LOW][1].union(hdr[ROW_HIGH][1])

    for n, s in (("breadboard", board), ("pads", pads), ("spacers", spacers), ("pins", pins)):
        assert s.val().isValid(), n
    white, gold, black, steel, green = (cq.Color(0.95, 0.95, 0.95), cq.Color(0.83, 0.69, 0.22),
                                        cq.Color(0.08, 0.08, 0.08), cq.Color(0.8, 0.75, 0.55),
                                        cq.Color(0.1, 0.45, 0.55))
    assy = (cq.Assembly(name="breadboard_esp32")
            .add(board, name="perma_proto_half", color=white)
            .add(pads, name="perma_proto_pads", color=gold)
            .add(nano_w, name="nano_esp32", color=green)
            .add(spacers, name="nano_header_spacers", color=black)
            .add(pins, name="nano_header_pins", color=steel))
    assy.export(str(OUT / "breadboard_esp32_assembly.step"))
    cq.exporters.export(board, str(OUT / "perma_proto_half.step"))
    cq.exporters.export(nano_w, str(OUT / "nano_esp32_with_headers_placed.step"))
    cq.exporters.export(assy.toCompound(), str(OUT / "breadboard_esp32_assembly.stl"), tolerance=0.05)

    # checks: every Nano pin lands in a breadboard hole; pins don't hit the board
    hole_pts = {(round(x, 3), round(z, 3)) for x in COLS for z in list(ROW_Z.values()) + RAIL_Z}
    pin_pts = [(round(COLS[FIRST_COL - 1] + i * P, 3), round(ROW_Z[r], 3)) for r in (ROW_LOW, ROW_HIGH)
               for i in range(N_PINS)]
    print(f"breadboard holes: {n_holes}, Nano header bodies removed from Arduino model: {n_removed}")
    print("all 30 Nano pins on breadboard holes:", all(p in hole_pts for p in pin_pts))
    print("pin/board interference mm^3:", round(pins.val().intersect(board.val()).Volume(), 4))
    print("nano/board interference mm^3:", round(nano_w.val().intersect(board.val()).Volume(), 4))
    b = assy.toCompound().BoundingBox()
    print(f"assembly extents {b.xlen:.2f} x {b.ylen:.2f} x {b.zlen:.2f} mm (X {b.xmin:.2f}..{b.xmax:.2f})")
