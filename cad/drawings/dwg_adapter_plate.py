"""ME-193-019  Motor box adapter plate."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "../motor-box-plate"), str(HERE / "../ptr-28483"), str(HERE / "../gear-motor")]
import numpy as np
import drawlib as D
import motor_plate as mp

IN = 25.4
plate = mp.y_up(mp.make_plate().val())          # face normal +Y; top view screen = (x, y_box)
X0, Y0 = mp.PLATE_X[0], mp.PLATE_Y[0]           # datum: lower-left corner in the top view
W, H = mp.PLATE_X[1] - X0, mp.PLATE_Y[1] - Y0
SC = 0.5

s = D.Sheet("Motor Box Adapter Plate", "ME-193-019", "1:2", "304 STAINLESS STEEL, 0.125 SHEET",
            weight=D.weight_txt(mp.make_plate().val(), D.DENS["ss304"]),
            notes=["ORDINATE DIMENSIONS FROM LOWER-LEFT\nCORNER OF TOP VIEW (DATUM 0,0).",
                   "12X HOLES: CLEARANCE FOR #8 WOOD SCREWS\nINTO ENCLOSURE FLOOR BOSSES.",
                   "4X SLOTS: FOR M5 BOLTS FROM MOTOR\nBRACKET. PERPENDICULAR TO BRACKET SLOTS.",
                   "BREAK ALL SHARP EDGES. DEBURR."])

top = D.View(s, plate, "top", SC, origin=(1.55, 4.5), anchor=(X0, Y0), hidden=False)
y_thk = plate.BoundingBox().ymin
front = D.View(s, plate, "front", SC, origin=(1.55, 3.55), anchor=(X0, y_thk), hidden=False)
right = D.View(s, plate, "right", SC, origin=(5.95, 3.55), anchor=(Y0, y_thk), hidden=False)
iso = D.View(s, plate, "iso", SC, origin=(8.35, 6.15), anchor="center", hidden=False)

P = lambda x, y: top.P([(x, y)])[0]                                   # noqa: E731
r_h = mp.SCREW_CLEAR_D / 2
holes = mp.SCREW_BOSSES
slots = mp.bracket_slot_centres()
for (x, y) in holes:
    D.centermark(s, P(x, y), r_h * SC / IN)
for (x, y) in slots:
    D.centermark(s, P(x, y), mp.SLOT_W / 2 * SC / IN)

# X ordinates along the top: plate edges, hole columns, slot columns
top_y = P(0, mp.PLATE_Y[1])[1]
feats = [(P(X0, mp.PLATE_Y[1]), 0.0), (P(mp.PLATE_X[1], mp.PLATE_Y[1]), W / IN)]
for x in sorted({h[0] for h in holes}):
    ytop = max(h[1] for h in holes if h[0] == x)
    feats.append((P(x, ytop + r_h), (x - X0) / IN))
for x in sorted({sl[0] for sl in slots}):
    ytop = max(sl[1] for sl in slots if sl[0] == x)
    feats.append((P(x, ytop + mp.SLOT_LEN / 2), (x - X0) / IN))
D.ordinate(s, feats, "x", top_y + 0.42, +1)

# Y ordinates on the left: edges and hole rows
left_x = P(X0, 0)[0]
feats = [(P(X0, Y0), 0.0), (P(X0, mp.PLATE_Y[1]), H / IN)]
for y in sorted({h[1] for h in holes}):
    xl = min(h[0] for h in holes if h[1] == y)
    feats.append((P(xl - r_h, y), (y - Y0) / IN))
D.ordinate(s, feats, "y", left_x - 0.42, -1)
# Y ordinates on the right: slot centres
right_x = P(mp.PLATE_X[1], 0)[0]
feats = []
for y in sorted({sl[1] for sl in slots}):
    xr = max(sl[0] for sl in slots if sl[1] == y)
    feats.append((P(xr + mp.SLOT_W / 2, y), (y - Y0) / IN))
D.ordinate(s, feats, "y", right_x + 0.42, +1)

# callouts
hx, hy = holes[-1] if False else (40, -52.5)
c = P(hx, hy)
r = r_h * SC / IN
D.leader(s, c + np.array([r * 0.7, -r * 0.7]), c + np.array([0.35, -0.38]), f"12X \u00d8{D.fmt(mp.SCREW_CLEAR_D/IN)} THRU")
sx, sy = (16, 15)
c = P(sx + mp.SLOT_W / 2, sy - 4)
D.leader(s, c, c + np.array([0.45, -0.55]),
         f"4X SLOT {D.fmt(mp.SLOT_W/IN)} WIDE\nX {D.fmt(mp.SLOT_LEN/IN)} LONG, THRU")
cx, cy = mp.PLATE_X[0], mp.PLATE_Y[0]
cr = mp.PLATE_CORNER_R
c = P(cx + cr - cr * 0.707, cy + cr - cr * 0.707)
D.leader(s, c, c + np.array([0.2, -0.3]), f"4X R{D.fmt(cr/IN)}")

# thickness on the front view
fb = front.bbox()
D.dim_linear(s, (fb[0], fb[1]), (fb[0], fb[3]), -0.3, D.fmt(mp.PLATE_T/IN), horizontal=False, text_side="left")

out = HERE / "pdf" / "ME-193-019_motor_box_adapter_plate"
s.save(str(out) + ".pdf", str(out) + ".png")
print("saved", out)
