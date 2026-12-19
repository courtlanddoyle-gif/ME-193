"""Part drawings ME-193-006 ... ME-193-021 (ME-193-019, the adapter plate, is dwg_adapter_plate.py).

Geometry comes from the team's SolidWorks STEP exports in source_step/ (the pin bracket and
motor box bodies were taken from the assemblies, where their holes were cut).
Run:  python parts.py            (all)      python parts.py 012 016   (some)
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
import cadquery as cq  # noqa: E402
import drawlib as D  # noqa: E402

IN = 25.4
SRC = HERE / "source_step"
OUT = HERE / "pdf"
OUT.mkdir(exist_ok=True)
DIM = "\u00d8"


def load(name):
    return cq.importers.importStep(str(SRC / name)).val()


def save(s, name):
    p = OUT / f"{s.dwg_no}_{name}"
    s.save(str(p) + ".pdf", str(p) + ".png")
    print("saved", p.name)


def f3(v_mm):
    return f"{v_mm / IN:.3f}"


def ords(view, pts_vals):
    """[(3-D point mm, value in)] -> ordinate feats on the sheet"""
    return [(view.P3(p), v) for p, v in pts_vals]


def hdim(s, view, a3, b3, off, text=None, side=None):
    a, b = view.P3(a3), view.P3(b3)
    D.dim_linear(s, a, b, off, text or f3(abs(np.dot(np.subtract(b3, a3), view.xd))), True, side)


def vdim(s, view, a3, b3, off, text=None, side=None):
    a, b = view.P3(a3), view.P3(b3)
    D.dim_linear(s, a, b, off, text or f3(abs(np.dot(np.subtract(b3, a3), view.yd))), False, side)


def cmark(s, view, c3, r_mm):
    D.centermark(s, view.P3(c3), r_mm * MMS(view))


def MMS(view):
    return view.scale / IN


# ------------------------------------------------------------------------------------------------
def lumber(no, L, qty, use):
    b = cq.Workplane().box(L * IN, 3.5 * IN, 1.5 * IN, centered=False).val()
    s = D.Sheet(f"2x4 Stud - {L} in Long", no, "1:4", "2X4 SPF LUMBER", finish="NONE",
                weight=D.weight_txt(b, D.DENS["spf"]),
                notes=["CUT TO LENGTH FROM NOMINAL 2X4\n(1.50 X 3.50 ACTUAL). NO HOLES.",
                       "SQUARE CUT ENDS. LENGTH TOLERANCE \u00b1 1/16.",
                       f"QTY {qty} REQUIRED: {use}."])
    v = D.layout(s, b, D.ortho_dirs((0, 0, 1), (1, 0, 0)), 0.25, (1.3, 4.3), iso_c=(9.0, 6.4), iso_scale=0.125)
    hdim(s, v["top"], (0, 0, 0), (L * IN, 0, 0), 0.4, f"{L:.2f}")
    vdim(s, v["front"], (0, 0, 0), (0, 3.5 * IN, 0), -0.35, "3.50")
    hdim(s, v["right"], (0, 0, 1.5 * IN), (0, 0, 0), -0.35, "1.50")
    save(s, f"2x4_{L}in")


def d006():
    lumber("ME-193-006", 24, 4, "2 WALL FRAME, 2 FEET")


def d007():
    lumber("ME-193-007", 21, 3, "WALL FRAME")


# ------------------------------------------------------------------------------------------------
def d008():
    p = load("plywood_wall_plate.step")          # X 0..24, Y 0..0.5 (thk), Z 0..-24
    s = D.Sheet("Plywood Wall Panel", "ME-193-008", "1:6", "1/2 IN PLYWOOD", finish="NONE",
                weight=D.weight_txt(p, D.DENS["plywood"]),
                notes=["ORDINATE DIMENSIONS FROM LOWER-LEFT\nCORNER OF FRONT VIEW (DATUM 0,0).",
                       "DOOR OPENING 10.00 X 12.00, OPEN AT\nBOTTOM EDGE.",
                       "4X HOLES: #10 WOOD SCREW CLEARANCE.",
                       "TOLERANCE ON CUT EDGES \u00b1 1/16."])
    # front: looking at the face from +Y, Z = 0 edge at the bottom
    v = D.layout(s, p, D.ortho_dirs((0, 1, 0), (1, 0, 0)), 1 / 6, (3.7, 3.3), gap=0.4,
                 iso_c=(9.6, 5.6), iso_scale=1 / 18, skip=("right",))
    exr = D.extents(p, D.ortho_dirs((0, 1, 0), (1, 0, 0))["right"])
    v["right"] = D.View(s, p, None, 1 / 6, (3.7 + 4 + 1.05, 3.3), anchor=exr[0], hidden=False,
                        direction=D.ortho_dirs((0, 1, 0), (1, 0, 0))["right"])
    f = v["front"]
    holes = [(13.6473, -0.5026), (15.6945, -0.5026), (14.7653, -16.8891), (14.7653, -14.8418)]
    r = 0.2047 / 2 * IN
    for x, z in holes:
        cmark(s, f, (x * IN, 0, z * IN), r)
    # X ordinates below
    pts = [((0, 0, 0), 0), ((1.5 * IN, 0, 0), 1.5), ((11.5 * IN, 0, 0), 11.5), ((24 * IN, 0, 0), 24.0)]
    pts += [((13.6473 * IN, 0, -0.5026 * IN + r), 13.6473), ((14.7653 * IN, 0, -14.8418 * IN + r), 14.7653),
            ((15.6945 * IN, 0, -0.5026 * IN + r), 15.6945)]
    D.ordinate(s, ords(f, pts), "x", f.P3((0, 0, 0))[1] - 0.4, -1)
    # Y ordinates left (value = -Z)
    pts = [((0, 0, 0), 0), ((0, 0, -24 * IN), 24.0), ((1.5 * IN, 0, -12 * IN), 12.0)]
    D.ordinate(s, ords(f, pts), "y", f.P3((0, 0, 0))[0] - 0.4, -1)
    pts = [((15.6945 * IN + r, 0, -0.5026 * IN), 0.5026), ((14.7653 * IN + r, 0, -14.8418 * IN), 14.8418),
           ((14.7653 * IN + r, 0, -16.8891 * IN), 16.8891)]
    D.ordinate(s, ords(f, pts), "y", f.P3((24 * IN, 0, 0))[0] + 0.35, +1)
    D.dia_callout(s, f, (14.7653 * IN, 0, -16.8891 * IN), r, 45, 0.45, f"4X {DIM}.205 THRU")
    hdim(s, v["right"], (0, 0, 0), (0, 12.7, 0), -0.35, ".500", side="right")
    save(s, "plywood_wall_panel")


def d009():
    p = load("door_body.step")                   # X 0..14, Y 0..0.5, Z 0..-12
    s = D.Sheet("Door", "ME-193-009", "1:4", "1/2 IN PLYWOOD", finish="NONE",
                weight=D.weight_txt(p, D.DENS["plywood"]),
                notes=["ORDINATE DIMENSIONS FROM LOWER-LEFT\nCORNER OF FRONT VIEW (DATUM 0,0).",
                       "3X HOLES: MOUNT PIN BRACKET\n(ME-193-012 / ME-193-013).",
                       "TOLERANCE ON CUT EDGES \u00b1 1/16."])
    v = D.layout(s, p, D.ortho_dirs((0, -1, 0), (1, 0, 0)), 0.25, (3.9, 3.35), gap=0.5,
                 iso_c=(9.2, 5.9), iso_scale=0.125)
    f = v["front"]
    holes = [(0.4220, -2.3012), (1.2358, -1.7135), (2.0977, -2.3012)]
    r = 0.1969 / 2 * IN
    for x, z in holes:
        cmark(s, f, (x * IN, 0, z * IN), r)
    bot = -12 * IN
    pts = [((0, 0, bot), 0), ((14 * IN, 0, bot), 14.0)] + \
          [((x * IN, 0, z * IN - r), x) for x, z in holes]
    D.ordinate(s, ords(f, pts), "x", f.P3((0, 0, bot))[1] - 0.4, -1, min_gap=0.19)
    pts = [((0, 0, bot), 0), ((0, 0, 0), 12.0),
           ((14 * IN, 0, -2.3012 * IN), 12 - 2.3012), ((14 * IN, 0, -1.7135 * IN), 12 - 1.7135)]
    feats = ords(f, pts)
    feats[2] = (np.array([f.P3((2.0977 * IN + r, 0, 0))[0], feats[2][0][1]]), feats[2][1])
    feats[3] = (np.array([f.P3((1.2358 * IN + r, 0, 0))[0], feats[3][0][1]]), feats[3][1])
    D.ordinate(s, feats[:2], "y", f.P3((0, 0, 0))[0] - 0.4, -1)
    xr = f.P3((14 * IN, 0, 0))[0]
    for (pt, val) in feats[2:]:                    # hole rows: leaders out to a column right of the view
        pass
    D.ordinate(s, feats[2:], "y", f.P3((2.0977 * IN, 0, 0))[0] + 0.55, +1, start_gap=0.04)
    D.dia_callout(s, f, (1.2358 * IN, 0, -1.7135 * IN), r, 60, 0.4, f"3X {DIM}.197 THRU")
    hdim(s, v["right"], (0, 0, -12 * IN), (0, 12.7, -12 * IN), -0.35, ".500", side="right")
    save(s, "door")


def strip(no, title, fname, L_in, scale, sc_txt, notes):
    p = load(fname)                              # X 0..0.996 (width), Y 0..L (length), Z 0..-0.5
    s = D.Sheet(title, no, sc_txt, "1/2 IN PLYWOOD", finish="NONE",
                weight=D.weight_txt(p, D.DENS["plywood"]), notes=notes)
    v = D.layout(s, p, D.ortho_dirs((0, 0, 1), (0, 1, 0)), scale, (1.6, 4.3), gap=0.8,
                 iso_c=(8.9, 6.4), iso_scale=scale / 2)
    L = L_in * IN
    w = 0.996 * IN
    hdim(s, v["top"], (0, 0, 0), (0, L, 0), 0.4, f"{L_in:.3f}")
    vdim(s, v["front"], (0, 0, 0), (w, 0, 0), -0.35, ".996", side="left")
    hdim(s, v["right"], (0, 0, 0), (0, 0, -12.7), -0.35, ".500", side="right")
    return s


def d010():
    s = strip("ME-193-010", "Door Top Strip", "door_top_strip.step", 14.0, 0.25, "1:4",
              ["RIP FROM 1/2 IN PLYWOOD. NO HOLES.", "TOLERANCE ON CUT EDGES \u00b1 1/16."])
    save(s, "door_top_strip")


def d011():
    s = strip("ME-193-011", "Platform Extension", "platform_extension.step", 200 / IN, 0.5, "1:2",
              ["RIP FROM 1/2 IN PLYWOOD. NO HOLES.",
               "SUPPORTS THE BACK OF THE MOTOR BOX\nWHERE IT OVERHANGS THE PLATFORM.",
               "TOLERANCE ON CUT EDGES \u00b1 1/16."])
    save(s, "platform_extension")


# ------------------------------------------------------------------------------------------------
PB_HOLES = [(0.3474, -1.3642), (0.9351, -0.5023), (0.9351, -2.1780)]


def pin_bracket_face(s, f, big_d, top):
    """Hole pattern on the face view (looking from -Y, Z up): datum lower-left corner."""
    r = 0.1969 / 2 * IN
    R = big_d / 2 * IN
    bot = -3.6 * IN
    yface = 0 if not top else 0
    for x, z in PB_HOLES:
        cmark(s, f, (x * IN, yface, z * IN), r)
    cmark(s, f, (0.7 * IN, 17.27 if top else 0, -3.2 * IN), R)
    pts = [((0, 0, bot), 0), ((1.4 * IN, 0, bot), 1.4), ((0.7 * IN, 0, -3.2 * IN - R), 0.7)] + \
          [((x * IN, 0, z * IN - r), x) for x, z in PB_HOLES[:2]]
    D.ordinate(s, ords(f, pts), "x", f.P3((0, 0, bot))[1] - 0.35, -1)
    pts = [((0, 0, bot), 0), ((0, 0, 0), 3.6), ((0, 0, -3.2 * IN), 0.4),
           ((0.3474 * IN - r, 0, -1.3642 * IN), 3.6 - 1.3642),
           ((0.9351 * IN - r, 0, -0.5023 * IN), 3.6 - 0.5023),
           ((0.9351 * IN - r, 0, -2.1780 * IN), 3.6 - 2.1780)]
    feats = ords(f, pts)
    x0 = f.P3((0, 0, 0))[0]
    feats[2] = (np.array([x0, feats[2][0][1]]), feats[2][1])
    D.ordinate(s, feats, "y", x0 - 0.4, -1)
    D.dia_callout(s, f, (0.9351 * IN, 0, -0.5023 * IN), r, 35, 0.5, f"3X {DIM}.197 THRU")
    D.dia_callout(s, f, (0.7 * IN, 0, -3.2 * IN), R, -30, 0.5, f"{DIM}{D.fmt(big_d)} THRU")


def d012():
    p = load("pin_bracket_top.step")             # X 0..1.4, profile in Y-Z, Z 0..-3.6
    s = D.Sheet("Pin Bracket - Top", "ME-193-012", "1:1", "304 STAINLESS STEEL, 0.090 SHEET",
                weight=D.weight_txt(p, D.DENS["ss304"]),
                notes=["ORDINATE DIMENSIONS FROM LOWER-LEFT\nCORNER OF FRONT VIEW (DATUM 0,0).",
                       "BEND RADIUS R.09 TYP. 2 BENDS, 90\u00b0.",
                       "PROFILE DIMENSIONS TO OUTSIDE\nOF MATERIAL.",
                       "BREAK ALL SHARP EDGES. DEBURR."])
    v = D.layout(s, p, D.ortho_dirs((0, -1, 0), (1, 0, 0)), 1.0, (3.6, 3.05), gap=1.6,
                 iso_c=(9.3, 6.4), iso_scale=0.75, skip=("top",))
    # top view is short (1.40 x .68): place it above the front by hand
    ex = D.extents(p, D.ortho_dirs((0, -1, 0), (1, 0, 0))["top"])
    v["top"] = D.View(s, p, None, 1.0, (3.6, 3.05 + 3.6 + 0.55), anchor=ex[0], hidden=False,
                      direction=D.ortho_dirs((0, -1, 0), (1, 0, 0))["top"])
    pin_bracket_face(s, v["front"], 0.38, True)
    r = v["right"]                               # profile: screen x = +Y, screen y = Z
    hdim(s, r, (0, 0, 0), (0, 17.27, 0), None, None) if False else None
    hdim(s, r, (0, 0, -3.6 * IN), (0, 17.27, -3.6 * IN), -0.35, ".680")
    vdim(s, r, (0, 17.27, 0), (0, 17.27, -2.6 * IN), 0.35, "2.600")
    vdim(s, r, (0, 17.27, -2.69 * IN), (0, 17.27, -3.6 * IN), 0.35, ".910")
    vdim(s, r, (0, 17.27, -2.6 * IN), (0, 17.27, -2.69 * IN), 0.95, ".090", side="right")
    save(s, "pin_bracket_top")


def d013():
    p = load("pin_bracket_bottom.step")          # flat 1.4 x .09 x 3.6
    s = D.Sheet("Pin Bracket - Bottom", "ME-193-013", "1:1", "304 STAINLESS STEEL, 0.090 SHEET",
                weight=D.weight_txt(p, D.DENS["ss304"]),
                notes=["ORDINATE DIMENSIONS FROM LOWER-LEFT\nCORNER OF FRONT VIEW (DATUM 0,0).",
                       "FLAT PART, NO BENDS.",
                       "BREAK ALL SHARP EDGES. DEBURR."])
    v = D.layout(s, p, D.ortho_dirs((0, -1, 0), (1, 0, 0)), 1.0, (3.6, 3.05), gap=1.6, vgap=0.55,
                 iso_c=(9.0, 6.3), iso_scale=0.75)
    pin_bracket_face(s, v["front"], 0.375, False)
    hdim(s, v["right"], (0, 0, -3.6 * IN), (0, 2.286, -3.6 * IN), -0.35, ".090", side="right")
    save(s, "pin_bracket_bottom")


# ------------------------------------------------------------------------------------------------
def drum_disc(no, title, fname, od, thk, mat, dens, qty, extra):
    p = load(fname)                              # disc in X-Z, thickness along Y
    s = D.Sheet(title, no, "3:2", mat, weight=D.weight_txt(p, dens),
                notes=[f"QTY {qty} REQUIRED PER WINCH DRUM.",
                       "4X HOLES: 10-24 BOLTS THROUGH\nPLATE / DRUM STACK.",
                       "CENTER HOLE: 3/8 IN INTERMEDIARY SHAFT.", extra])
    dirs = D.ortho_dirs((0, 1, 0), (1, 0, 0))
    sc = 1.5
    v = D.layout(s, p, dirs, sc, (3.6, 3.25), gap=1.0, vgap=0.5, iso_c=(9.6, 6.7), iso_scale=0.5)
    f = v["front"]
    y = thk * IN
    c = f.P3((0, y, 0))
    s.ax.add_patch(D.Circle(c, 0.75 * sc, fill=False, lw=0.3, ls=(0, (8, 2, 2, 2))))
    for a in (0, 90, 180, 270):
        hx, hz = 19.05 * math.cos(math.radians(a)), 19.05 * math.sin(math.radians(a))
        cmark(s, f, (hx, y, hz), 0.201 / 2 * IN)
    D.centermark(s, c, od / 2 * sc, ext=0.12)
    D.dia_callout(s, f, (0, y, 0), od / 2 * IN, 135, 0.45, f"{DIM}{D.fmt(od)}")
    D.dia_callout(s, f, (0, y, 0), 0.375 / 2 * IN, -60, 1.35, f"{DIM}.375 THRU")
    D.dia_callout(s, f, (-19.05, y, 0), 0.201 / 2 * IN, 210, 0.6,
                  f"4X {DIM}.201 THRU\nEQ. SP. ON {DIM}1.500 B.C.")
    hdim(s, v["right"], (0, 0, od / 2 * IN), (0, y, od / 2 * IN), -0.35, D.fmt(thk), side="right")
    return s


def d014():
    s = drum_disc("ME-193-014", "Winch Drum Plate", "drum_plate.step", 2.5, 0.09,
                  "304 STAINLESS STEEL, 0.090 SHEET", D.DENS["ss304"], 3, "BREAK ALL SHARP EDGES. DEBURR.")
    save(s, "winch_drum_plate")


def d015():
    s = drum_disc("ME-193-015", "Winch Drum Section", "delrin_drum.step", 2.0, 18 / IN,
                  "DELRIN (ACETAL) 2 IN ROD", D.DENS["delrin"], 2, "CUT FROM 2 IN DIA ROD. FACE BOTH ENDS.")
    save(s, "winch_drum_section")


# ------------------------------------------------------------------------------------------------
def d016():
    p = load("winch_drum_bracket.step")          # base in X-Z at Y 0..0.09, ears at |X| 1.234..1.324
    s = D.Sheet("Winch Drum Bracket", "ME-193-016", "1:1", "304 STAINLESS STEEL, 0.090 SHEET",
                weight=D.weight_txt(p, D.DENS["ss304"]),
                notes=["BEND RADIUS R.09 INSIDE TYP. 2 BENDS, 90\u00b0.",
                       "EAR SIDES TANGENT TO R.50 TOP.",
                       "BOTH EARS IDENTICAL. EAR HOLES\nCONCENTRIC: 3/8 IN SHAFT.",
                       "BREAK ALL SHARP EDGES. DEBURR."])
    dirs = D.ortho_dirs((0, 0, 1), (1, 0, 0))
    v = D.layout(s, p, dirs, 1.0, (3.85, 2.6), gap=0.75, vgap=1.05, iso_c=(9.15, 6.5), iso_scale=0.75)
    f, t, r = v["front"], v["top"], v["right"]
    X, T = 33.63, 2.286
    # front: profile
    hdim(s, f, (-31.34, 40, 0), (31.34, 40, 0), 0.0, "2.468") if False else None
    D.dim_linear(s, f.P3((-31.34, 30, 0)), f.P3((31.34, 30, 0)), 0.0, "2.468 INSIDE")
    vdim(s, f, (-X, 0, 0), (-X, 52.7, 0), -0.35, "2.074")
    hdim(s, f, (X - T, 14, 0), (X, 14, 0), 0.0, ".090", side="right")
    # top: base hole pattern, datum lower-left (screen y = -Z)
    hx, hz = 0.7766 * IN, 0.6213 * IN
    rh = 0.201 / 2 * IN
    for sx in (-1, 1):
        for sz in (-1, 1):
            cmark(s, t, (sx * hx, T, sz * hz), rh)
    zlo = 25.4                                    # top view: screen-bottom edge is Z = +25.4
    pts = [((-X, T, 25.4), 0), ((X, T, 25.4), 2 * X / IN),
           ((-hx, T, hz + rh), X / IN - 0.7766), ((hx, T, hz + rh), X / IN + 0.7766)]
    D.ordinate(s, ords(t, pts), "x", t.P3((0, 0, 25.4))[1] - 0.3, -1)
    pts = [((-X, T, zlo), 0), ((-X, T, -zlo), 2.0), ((-hx - rh, T, hz), 1 - 0.6213),
           ((-hx - rh, T, -hz), 1 + 0.6213)]
    D.ordinate(s, ords(t, pts), "y", t.P3((-X, 0, 0))[0] - 0.35, -1)
    D.dia_callout(s, t, (hx, T, hz), rh, -40, 0.5, f"4X {DIM}.201 THRU")
    # right: ear face (screen x = -Z, y = Y)
    yh = 1.574 * IN
    cmark(s, r, (X, yh, 0), 0.375 / 2 * IN)
    D.ordinate(s, ords(r, [((X, 0, 25.4), 0), ((X, yh, 12.7), 1.574)]), "y",
               r.P3((X, 0, -25.4))[0] + 0.35, +1)
    D.dia_callout(s, r, (X, yh, 0), 0.375 / 2 * IN, 200, 0.5, f"2X {DIM}.375 THRU", ha="right")
    D.dia_callout(s, r, (X, yh, 0), 12.7, 60, 0.3, "2X R.500")
    D.leader(s, f.P3((-31.34 + 2.3, 4.57 - 0.3, 0)) + np.array([0.0, 0.0]),
             f.P3((-31.34 + 2.3, 4.57 - 0.3, 0)) + np.array([0.35, 0.55]), "R.09 INSIDE TYP.")
    save(s, "winch_drum_bracket")


def d017():
    p = load("booster_block.step")               # X 0..2.288, Y 0..0.553 (thk), Z 0..-2.0
    s = D.Sheet("Bracket Booster Block", "ME-193-017", "1:1", "WOOD (PINE)", finish="NONE",
                weight=D.weight_txt(p, D.DENS["spf"]),
                notes=["ORDINATE DIMENSIONS FROM LOWER-LEFT\nCORNER OF FRONT VIEW (DATUM 0,0).",
                       "HOLE PATTERN MATCHES WINCH DRUM\nBRACKET BASE (ME-193-016).",
                       "TOLERANCE ON CUT EDGES \u00b1 1/32."])
    v = D.layout(s, p, D.ortho_dirs((0, 1, 0), (1, 0, 0)), 1.0, (4.2, 3.35), gap=1.3, vgap=0.65,
                 iso_c=(9.45, 6.6), iso_scale=0.6)
    f = v["front"]
    xs, zs = (0.3674, 1.9204), (-0.3787, -1.6213)
    rh = 0.2012 / 2 * IN
    for x in xs:
        for z in zs:
            cmark(s, f, (x * IN, 0, z * IN), rh)
    pts = [((0, 0, 0), 0), ((2.288 * IN, 0, 0), 2.288)] + [((x * IN, 0, zs[0] * IN + rh), x) for x in xs]
    D.ordinate(s, ords(f, pts), "x", f.P3((0, 0, 0))[1] - 0.35, -1)
    pts = [((0, 0, 0), 0), ((0, 0, -2 * IN), 2.0)] + [((xs[0] * IN - rh, 0, z * IN), -z) for z in zs]
    D.ordinate(s, ords(f, pts), "y", f.P3((0, 0, 0))[0] - 0.4, -1)
    D.dia_callout(s, f, (xs[1] * IN, 0, zs[1] * IN), rh, 35, 0.5, f"4X {DIM}.201 THRU")
    hdim(s, v["right"], (0, 0, 0), (0, 14.05, 0), -0.35, ".553", side="right")
    save(s, "booster_block")


def d018():
    p = load("motor_coupler.step")               # axis Z, motor end Z = 0, set screws on +Y
    s = D.Sheet("Motor Shaft Coupler", "ME-193-018", "2:1", "304 STAINLESS STEEL, 3/4 IN ROD",
                weight=D.weight_txt(p, D.DENS["ss304"]),
                notes=["CUT FROM 3/4 IN DIA ROD. FACE BOTH ENDS.",
                       f"{DIM}8 MM BORE DRILLED THRU FIRST, THEN\n{DIM}3/8 BORE FROM OPPOSITE END.",
                       "2X M3 X 0.5 TAPPED HOLES FOR M3 SOCKET\nHEAD SET SCREWS (ONE PER SHAFT).",
                       "CHAMFER OUTSIDE EDGES .02 X 45\u00b0."])
    dirs = D.ortho_dirs((-1, 0, 0), (0, 0, 1))  # axis horizontal, set screws up
    v = D.layout(s, p, dirs, 2.0, (4.3, 3.3), gap=0.65, iso_c=(9.0, 6.2), iso_scale=1.5, hidden=True)
    f, t, r = v["front"], v["top"], v["right"]
    R = 9.525
    L = 25.4
    hdim(s, f, (0, -R, 0), (0, -R, L), -0.4, "1.000")
    vdim(s, f, (0, -R, L), (0, R, L), 0.4, f"{DIM}.750")
    D.leader(s, f.P3((0, -4.0, 3)), f.P3((0, -4.0, 3)) + np.array([-0.5, -0.55]), f"{DIM}.315 (8 MM) THRU")
    D.leader(s, f.P3((0, 4.76, 16)), f.P3((0, 4.76, 16)) + np.array([0.9, 0.75]),
             f"{DIM}.375 \u2193 .500")
    # top view shows the tapped holes
    for z in (6.35, 19.05):
        cmark(s, t, (0, R, z), 1.25)
    hdim(s, t, (R, R, 0), (R, R, 6.35), 0.3, ".250", side="left")
    hdim(s, t, (R, R, 0), (R, R, 19.05), 0.65, ".750")
    D.dia_callout(s, t, (0, R, 19.05), 1.25, -45, 0.45, "2X M3 X 0.5 TAP THRU WALL")
    save(s, "motor_shaft_coupler")


# ------------------------------------------------------------------------------------------------
def box_sheet(no, title, notes):
    return D.Sheet(title, no, "1:3", "ABS, PTR-28483 ENCLOSURE", finish="AS SUPPLIED",
                   notes=notes)


def centerline(s, a, b):
    s.line([a, b], lw=0.3, ls=(0, (10, 2, 2, 2)))


def d020():
    p = load("motor_box_body.step")              # Y up 0..85.5, X +-105, Z +-91.5
    s = box_sheet("ME-193-020", "Motor Box (Modified)",
                  ["PURCHASED ENCLOSURE. MODIFY ONLY BY\nADDING THE 2 HOLES DIMENSIONED.",
                   "CABLE GLAND HOLE IN HINGE WALL.",
                   "MOTOR SHAFT HOLE IN END WALL,\nCONCENTRIC WITH MOTOR SHAFT.",
                   "LID, LATCHES AND HINGES NOT SHOWN."])
    dirs = D.ortho_dirs((0, 0, -1), (-1, 0, 0))   # front: hinge wall; right: -X end wall
    v = D.layout(s, p, dirs, 1 / 3, (3.75, 3.3), gap=0.65, iso_c=(9.0, 6.2), iso_scale=0.2)
    f, r = v["front"], v["right"]
    zf = -91.5
    gx, gy = 53.85, 29.9
    cmark(s, f, (gx, gy, zf), 7.3)
    centerline(s, f.P3((0, -5, zf)), f.P3((0, 92, zf)))
    hdim(s, f, (0, 85.5, zf), (gx, 85.5, zf), 0.35, "2.120")
    vdim(s, f, (gx, 0, zf), (gx, gy, zf), -0.9, "1.177", side="left")
    D.dia_callout(s, f, (gx, gy, zf), 7.3, 35, 0.4, f"{DIM}.575 THRU")
    xs, sy, sz = -105, 54.6, -33.0
    cmark(s, r, (xs, sy, sz), 4.78)
    centerline(s, r.P3((xs, -5, 0)), r.P3((xs, 92, 0)))
    hdim(s, r, (xs, 85.5, 0), (xs, 85.5, sz), 0.35, "1.299")
    vdim(s, r, (xs, 0, sz), (xs, sy, sz), -1.1, "2.150")
    D.dia_callout(s, r, (xs, sy, sz), 4.78, -40, 0.5, f"{DIM}.376 THRU")
    save(s, "motor_box_modified")


def d021():
    p = load("battery_box_body.step")
    s = box_sheet("ME-193-021", "Battery Box (Modified)",
                  ["PURCHASED ENCLOSURE. MODIFY ONLY BY\nADDING THE HOLE DIMENSIONED.",
                   "CABLE GLAND HOLE IN END WALL.",
                   "LID, LATCHES AND HINGES NOT SHOWN."])
    dirs = D.ortho_dirs((0, 0, 1), (1, 0, 0))     # right view looks at the +X end wall
    v = D.layout(s, p, dirs, 1 / 3, (3.75, 3.3), gap=0.65, iso_c=(9.0, 6.2), iso_scale=0.2)
    r = v["right"]
    xs, gy, gz = 105, 30.0, -55.65
    cmark(s, r, (xs, gy, gz), 7.3)
    centerline(s, r.P3((xs, -5, 0)), r.P3((xs, 92, 0)))
    hdim(s, r, (xs, 85.5, 0), (xs, 85.5, gz), 0.35, "2.191")
    vdim(s, r, (xs, 0, gz), (xs, gy, gz), 0.6, "1.181", side="right")
    D.dia_callout(s, r, (xs, gy, gz), 7.3, 150, 0.45, f"{DIM}.575 THRU")
    save(s, "battery_box_modified")


ALL = {k[1:]: fn for k, fn in globals().items() if k.startswith("d0") and callable(fn)}

if __name__ == "__main__":
    for k in (sys.argv[1:] or sorted(ALL)):
        ALL[k]()
