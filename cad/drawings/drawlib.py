"""Small drafting library: ANSI A (11 x 8.5 in) sheets in the team's SolidWorks title-block style,
hidden-line projected views of STEP/CadQuery shapes (OpenCASCADE HLR), and ANSI-style dimensions.

Sheet coordinates are inches from the lower-left corner of the paper. Views map model millimetres
to sheet inches at the view scale, so the printed PDF is true to scale.
"""
import datetime
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Arc, Circle, Polygon, Rectangle  # noqa: E402

import cadquery as cq  # noqa: E402
from OCP.BRepAdaptor import BRepAdaptor_Curve  # noqa: E402
from OCP.GCPnts import GCPnts_QuasiUniformDeflection  # noqa: E402
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt  # noqa: E402
from OCP.HLRAlgo import HLRAlgo_Projector  # noqa: E402
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape  # noqa: E402
from OCP.TopAbs import TopAbs_EDGE  # noqa: E402
from OCP.TopExp import TopExp_Explorer  # noqa: E402
from OCP.TopoDS import TopoDS  # noqa: E402

MM = 1 / 25.4
TEAM = "RELIABLE AUTOMATIC\nCHICKEN COOP DOOR"
DRAFTERS = "Courtland"           # default name in the DRAWN box
# who designed each part (shown in the DRAWN box), by drawing number
DESIGNERS = {"ME-193-012": "Raph", "ME-193-013": "Raph", "ME-193-017": "Raph", "ME-193-019": "Josh"}
DATE = datetime.date.today().strftime("%m/%d/%y")
REV = "P2"                      # Prototype 2
from matplotlib import font_manager as _fm  # noqa: E402
for _p in ("/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyreadventor-regular.otf",
           "/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyreadventor-bold.otf"):
    try:
        _fm.fontManager.addfont(_p)
    except Exception:
        pass
FONT = "TeX Gyre Adventor"      # free metric clone of ITC Avant Garde Gothic, close to Century Gothic
LW_VIS, LW_HID, LW_THIN = 0.7, 0.45, 0.35
TXT = 8.5                       # dimension text size (pt) ~ 0.12 in
plt.rcParams["font.family"] = FONT

# standard view directions (normal toward the viewer, screen-x direction) in the part frame
VIEWS = {
    "front": ((0, 0, 1), (1, 0, 0)),     # looking down -Z: screen x = X, y = Y
    "top": ((0, 1, 0), (1, 0, 0)),       # looking down -Y: screen x = X, y = -Z
    "right": ((1, 0, 0), (0, 0, -1)),    # looking down -X: screen x = -Z, y = Y
    "iso": ((1, 1, 1), (1, 0, -1)),
}


# ------------------------------------------------------------------------------------------------
class Sheet:
    def __init__(self, title, dwg_no, scale_txt, material, finish="AS FABRICATED", sheet="1 OF 1",
                 notes=None, weight="", drawn=None):
        self.drawn = drawn or DESIGNERS.get(dwg_no, DRAFTERS)
        self.fig = plt.figure(figsize=(11, 8.5))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, 11)
        self.ax.set_ylim(0, 8.5)
        self.ax.set_aspect("equal")
        self.ax.axis("off")
        self.title, self.dwg_no = title, dwg_no
        self._frame()
        self._title_block(title, dwg_no, scale_txt, material, finish, sheet, weight)
        if notes:
            self.note_block(notes)

    # ---- primitives
    def line(self, pts, lw=LW_VIS, ls="-", color="k", z=2):
        pts = np.asarray(pts)
        self.ax.plot(pts[:, 0], pts[:, 1], color=color, lw=lw, ls=ls, solid_capstyle="round", zorder=z)

    def text(self, x, y, s, size=TXT, ha="center", va="center", rot=0, weight="normal", **kw):
        self.ax.text(x, y, s, fontsize=size, ha=ha, va=va, rotation=rot, fontweight=weight,
                     family=FONT, zorder=5, **kw)

    def arrow(self, tip, frm):
        """Filled ANSI arrowhead at tip, pointing away from frm."""
        tip, frm = np.asarray(tip, float), np.asarray(frm, float)
        d = tip - frm
        n = np.linalg.norm(d)
        if n < 1e-9:
            return
        d /= n
        p = np.array([-d[1], d[0]])
        L, W = 0.11, 0.035
        self.ax.add_patch(Polygon([tip, tip - d * L + p * W / 2, tip - d * L - p * W / 2], closed=True,
                                  fc="k", ec="k", lw=0.3, zorder=4))

    # ---- frame and title block (SolidWorks ANSI A style)
    def _frame(self):
        x0, y0, x1, y1 = 0.5, 0.5, 10.5, 8.0
        self.ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, lw=1.0))
        for i, lab in enumerate(("2", "1")):
            xc = x0 + (x1 - x0) * (0.25 + 0.5 * i)
            self.text(xc, y1 + 0.22, lab, size=14)
            self.text(xc, y0 - 0.22, lab, size=14)
        for i, lab in enumerate(("A", "B")):
            yc = y0 + (y1 - y0) * (0.25 + 0.5 * i)
            self.text(x0 - 0.22, yc, lab, size=14)
            self.text(x1 + 0.22, yc, lab, size=14)
        xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
        for a, b in (((xm, y1), (xm, y1 + 0.35)), ((xm, y0), (xm, y0 - 0.35)),
                     ((x0, ym), (x0 - 0.35, ym)), ((x1, ym), (x1 + 0.35, ym))):
            self.line([a, b], lw=0.4)

    def _title_block(self, title, dwg_no, scale_txt, material, finish, sheet, weight):
        X0, Y0, X1, Y1 = 3.25, 0.5, 10.5, 2.25
        ax = self.ax
        R = lambda x, y, w, h: ax.add_patch(Rectangle((x, y), w, h, fill=False, lw=0.6))  # noqa: E731
        R(X0, Y0, X1 - X0, Y1 - Y0)
        # columns
        c1, c2, c3, c4 = 4.35, 5.4, 6.6, 7.75          # team | tolerances | names | title
        rows = np.linspace(Y0 + 0.2, Y1, 7)
        # team / application block
        self.line([(c2, Y0), (c2, Y1)], lw=0.6)
        self.line([(X0, rows[-2]), (c2, rows[-2])], lw=0.4)
        self.text(X0 + 0.05, Y1 - 0.13, "TEAM", size=9, ha="left")
        self.text(c1 - 0.02, Y1 - 0.13, TEAM, size=5.2, ha="left", va="center")
        self.text(X0 + 0.05, rows[-2] - 0.12, "ME-193: SENIOR DESIGN", size=5.5, ha="left")
        self.line([(c1 - 0.05, rows[-2]), (c1 - 0.05, Y1)], lw=0.4)
        self.line([(X0, Y0 + 0.2), (c2, Y0 + 0.2)], lw=0.4)
        self.text((X0 + c2) / 2, Y0 + 0.1, "APPLICATION", size=5.5)
        self.line([(X0, Y0 + 0.4), (c2, Y0 + 0.4)], lw=0.4)
        self.text((X0 + c1) / 2 - 0.05, Y0 + 0.3, "NEXT ASSY", size=5.5)
        self.text((c1 + c2) / 2 - 0.02, Y0 + 0.3, "USED ON", size=5.5)
        self.line([(c1 - 0.05, Y0 + 0.2), (c1 - 0.05, Y0 + 0.4)], lw=0.4)
        # tolerance block
        self.line([(c3, Y0), (c3, Y1)], lw=0.6)
        self.text(c2 + 0.04, Y1 - 0.09, "UNLESS OTHERWISE SPECIFIED:", size=4.6, ha="left")
        self.text(c2 + 0.05, Y1 - 0.42, "DIMENSIONS ARE IN INCHES\nTOLERANCES:\nANGULAR: BEND \u00b1 1\u00b0\n"
                  "TWO PLACE DECIMAL .XX \u00b1 .01\nTHREE PLACE DECIMAL .XXX \u00b1 .005", size=4.4, ha="left",
                  va="top", linespacing=1.1)
        self.line([(c2, Y1 - 0.18), (c3, Y1 - 0.18)], lw=0.4)
        self.line([(c2, Y0 + 0.62), (c3, Y0 + 0.62)], lw=0.4)
        self.text(c2 + 0.04, Y0 + 0.51, "MATERIAL:\n" + material, size=4.3, ha="left", linespacing=1.1)
        self.line([(c2, Y0 + 0.4), (c3, Y0 + 0.4)], lw=0.4)
        self.text(c2 + 0.05, Y0 + 0.3, "FINISH: " + finish, size=4.6, ha="left")
        self.line([(c2, Y0 + 0.2), (c3, Y0 + 0.2)], lw=0.4)
        self.text((c2 + c3) / 2, Y0 + 0.1, "DO NOT SCALE DRAWING", size=5.5)
        # names block
        self.line([(c4, Y0), (c4, Y1)], lw=0.6)
        nrows = [Y1 - 0.18 * i for i in range(7)]
        labels = ["", "DRAWN", "CHECKED", "ENG APPR.", "MFG APPR.", "Q.A."]
        cn, cd = c3 + 0.47, c3 + 0.85
        for i in range(1, 7):
            self.line([(c3, nrows[i]), (c4, nrows[i])], lw=0.4)
        self.line([(cn, nrows[5]), (cn, Y1)], lw=0.4)
        self.line([(cd, nrows[5]), (cd, Y1)], lw=0.4)
        self.text((cn + cd) / 2, Y1 - 0.09, "NAME", size=5)
        self.text((cd + c4) / 2, Y1 - 0.09, "DATE", size=5)
        for i, lab in enumerate(labels):
            if lab:
                self.text(c3 + 0.04, nrows[i] - 0.09, lab, size=4.8, ha="left")
        self.text((cn + cd) / 2, nrows[1] - 0.09, self.drawn, size=4.4 if len(self.drawn) < 12 else 3.4)
        self.text((cd + c4) / 2, nrows[1] - 0.09, DATE, size=4.6)
        self.text(c3 + 0.04, nrows[6] - 0.09, "COMMENTS:", size=4.8, ha="left")
        self._projection_symbol(c3 + 0.52, Y0 + 0.33)
        # title / size / dwg no / rev / scale
        self.line([(c4, Y0 + 0.25), (X1, Y0 + 0.25)], lw=0.4)
        self.line([(c4, Y0 + 0.72), (X1, Y0 + 0.72)], lw=0.4)
        self.line([(c4, Y1 - 0.3), (X1, Y1 - 0.3)], lw=0.4)
        self.text(c4 + 0.05, Y1 - 0.42, "TITLE:", size=6, ha="left")
        self.text((c4 + X1) / 2, (Y0 + 0.72 + Y1 - 0.3) / 2 - 0.08, title, size=15 if len(title) < 22 else 12)
        self.line([(c4 + 0.42, Y0 + 0.25), (c4 + 0.42, Y0 + 0.72)], lw=0.4)
        self.line([(X1 - 0.45, Y0 + 0.25), (X1 - 0.45, Y0 + 0.72)], lw=0.4)
        self.text(c4 + 0.05, Y0 + 0.63, "SIZE", size=6, ha="left")
        self.text(c4 + 0.21, Y0 + 0.4, "A", size=17, weight="bold")
        self.text(c4 + 0.47, Y0 + 0.63, "DWG.  NO.", size=6, ha="left")
        self.text((c4 + X1) / 2 + 0.05, Y0 + 0.42, dwg_no, size=17)
        self.text(X1 - 0.225, Y0 + 0.63, "REV", size=6)
        self.text(X1 - 0.225, Y0 + 0.43, REV, size=9)
        self.text(c4 + 0.05, Y0 + 0.12, "SCALE: " + scale_txt, size=6.5, ha="left")
        self.text(c4 + 1.05, Y0 + 0.12, "WEIGHT: " + weight, size=6.5, ha="left")
        self.text(X1 - 0.05, Y0 + 0.12, "SHEET " + sheet, size=6.5, ha="right")
        # proprietary box
        self.ax.add_patch(Rectangle((2.3, Y0), X0 - 2.3, 0.85, fill=False, lw=0.6))
        self.text(2.775, Y0 + 0.75, "PROPRIETARY AND CONFIDENTIAL", size=3.6, weight="bold")
        self.text(2.33, Y0 + 0.65, "THE INFORMATION CONTAINED IN THIS\nDRAWING IS THE SOLE PROPERTY OF\n"
                  "TUFTS UNIVERSITY. ANY REPRODUCTION\nIN PART OR AS A WHOLE WITHOUT THE\nWRITTEN PERMISSION OF "
                  "TUFTS\nUNIVERSITY IS PROHIBITED.", size=3.3, ha="left", va="top", linespacing=1.15)

    def _projection_symbol(self, x, y):
        """Third-angle projection symbol: truncated cone side view, then end view to its right."""
        s = 0.16
        self.line([(x - 0.3, y - s * 0.5), (x - 0.3, y + s * 0.5), (x, y + s), (x, y - s), (x - 0.3, y - s * 0.5)], lw=0.5)
        self.line([(x - 0.33, y), (x + 0.03, y)], lw=0.3, ls=(0, (6, 2, 1, 2)))
        self.ax.add_patch(Circle((x + 0.28, y), s, fill=False, lw=0.5))
        self.ax.add_patch(Circle((x + 0.28, y), s * 0.5, fill=False, lw=0.5))
        self.line([(x + 0.07, y), (x + 0.49, y)], lw=0.3, ls=(0, (6, 2, 1, 2)))
        self.line([(x + 0.28, y - s - 0.03), (x + 0.28, y + s + 0.03)], lw=0.3, ls=(0, (6, 2, 1, 2)))
        self.text(x + 0.1, y - 0.26, "THIRD ANGLE PROJECTION", size=3.6)

    def note_block(self, notes, x=0.65, y=3.05):
        """notes: list of strings; use '\n' inside a note for its continuation lines (indented)."""
        self.text(x, y, "NOTES:", size=7.5, ha="left", va="top", weight="bold")
        lines = []
        for i, n in enumerate(notes):
            parts = n.split("\n")
            lines.append(f"{i+1}.  {parts[0]}")
            lines += ["     " + q for q in parts[1:]]
        self.text(x, y - 0.18, "\n".join(lines), size=6.2, ha="left", va="top", linespacing=1.35)

    def save(self, path_pdf, path_png=None):
        self.fig.savefig(path_pdf)                       # exactly 11 x 8.5 in: prints true to scale
        if path_png:
            self.fig.savefig(path_png, dpi=150)
        plt.close(self.fig)


# ------------------------------------------------------------------------------------------------
def _edges(shape):
    out = []
    if shape is None or shape.IsNull():
        return out
    ex = TopExp_Explorer(shape, TopAbs_EDGE)
    while ex.More():
        e = TopoDS.Edge_s(ex.Current())
        try:
            c = BRepAdaptor_Curve(e)
            d = GCPnts_QuasiUniformDeflection(c, 0.01)
            if d.IsDone() and d.NbPoints() > 1:
                out.append(np.array([[d.Value(i).X(), d.Value(i).Y()] for i in range(1, d.NbPoints() + 1)]))
        except Exception:
            pass
        ex.Next()
    return out


def project(shape, normal, xdir, hidden=True):
    """HLR projection. Returns (visible polylines, hidden polylines) in mm, projector 2-D frame."""
    algo = HLRBRep_Algo()
    algo.Add(shape.wrapped if hasattr(shape, "wrapped") else shape)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*normal), gp_Dir(*xdir))))
    algo.Update()
    algo.Hide()
    h = HLRBRep_HLRToShape(algo)
    vis = _edges(h.VCompound()) + _edges(h.OutLineVCompound())
    hid = (_edges(h.HCompound()) + _edges(h.OutLineHCompound())) if hidden else []
    return vis, hid


class View:
    """A projected view placed on a sheet. origin = sheet point (in) of the model point `anchor` (mm, 2-D)."""

    def __init__(self, sheet, shape, kind, scale, origin, anchor=None, hidden=True, label=None, direction=None):
        self.s, self.scale = sheet, scale
        n, xd = direction if direction else VIEWS[kind]
        self.xd = np.asarray(xd, float) / np.linalg.norm(xd)
        nn = np.asarray(n, float) / np.linalg.norm(n)
        self.yd = np.cross(nn, self.xd)
        self.vis, self.hid = project(shape, n, xd, hidden)
        allp = np.vstack(self.vis + self.hid) if (self.vis or self.hid) else np.zeros((1, 2))
        self.min, self.max = allp.min(0), allp.max(0)
        if isinstance(anchor, str) and anchor == "center":
            anchor = (self.min + self.max) / 2
        self.anchor = np.array(anchor if anchor is not None else self.min, float)
        self.origin = np.array(origin, float)
        for p in self.hid:
            sheet.line(self.P(p), lw=LW_HID, ls=(0, (4, 2.5)))
        for p in self.vis:
            sheet.line(self.P(p), lw=LW_VIS)
        if label:
            bb = self.bbox()
            sheet.text((bb[0] + bb[2]) / 2, bb[1] - 0.25, label, size=7)

    def P3(self, pts3):
        """model 3-D mm point(s) -> sheet inches (same projection as the HLR view)"""
        a = np.atleast_2d(np.asarray(pts3, float))
        uv = np.stack([a @ self.xd, a @ self.yd], axis=1)
        out = self.P(uv)
        return out[0] if np.ndim(pts3) == 1 else out

    def P(self, pts):
        """model 2-D mm -> sheet inches"""
        return (np.asarray(pts, float) - self.anchor) * MM * self.scale + self.origin

    def bbox(self):
        a, b = self.P(self.min), self.P(self.max)
        return a[0], a[1], b[0], b[1]


def ortho_dirs(n, xd):
    """Third-angle view set from a chosen front view (normal toward viewer, screen-x)."""
    n, xd = np.asarray(n, float), np.asarray(xd, float)
    u = np.cross(n, xd)
    iso_n = n + u + xd
    return {"front": (tuple(n), tuple(xd)), "top": (tuple(u), tuple(xd)),
            "right": (tuple(xd), tuple(-n)), "iso": (tuple(iso_n), tuple(xd - n))}


def extents(shape, direction):
    """2-D projected extents (mm) of a shape for a view direction, without drawing."""
    vis, _ = project(shape, *direction, hidden=False)
    a = np.vstack(vis)
    return a.min(0), a.max(0)


def layout(sheet, shape, dirs, scale, front_ll, gap=0.55, iso_c=None, iso_scale=None, hidden=False,
           skip=(), vgap=None):
    """Place front (lower-left corner at front_ll), top above it, right beside it, iso centred at iso_c."""
    ex = {k: extents(shape, dirs[k]) for k in ("front", "top", "right")}
    sz = {k: (ex[k][1] - ex[k][0]) * MM * scale for k in ex}
    fx, fy = front_ll
    v = {}
    v["front"] = View(sheet, shape, None, scale, (fx, fy), anchor=ex["front"][0], hidden=hidden,
                      direction=dirs["front"])
    if "top" not in skip:
        v["top"] = View(sheet, shape, None, scale, (fx, fy + sz["front"][1] + (gap if vgap is None else vgap)), anchor=ex["top"][0],
                        hidden=hidden, direction=dirs["top"])
    if "right" not in skip:
        v["right"] = View(sheet, shape, None, scale, (fx + sz["front"][0] + gap, fy), anchor=ex["right"][0],
                          hidden=hidden, direction=dirs["right"])
    if iso_c is not None:
        v["iso"] = View(sheet, shape, None, iso_scale or scale, iso_c, anchor="center", hidden=False,
                        direction=dirs["iso"])
    return v


def dia_callout(s, view, centre3, r_mm, ang_deg, length, text, ha=None):
    """Leader from the edge of a circle (centre3 in model mm, radius r_mm) out at ang_deg on the sheet."""
    c = view.P3(centre3)
    a = math.radians(ang_deg)
    d = np.array([math.cos(a), math.sin(a)])
    tip = c + d * r_mm * MM * view.scale
    leader(s, tip, tip + d * length, text, ha=ha)


def weight_txt(shape, density_lb_in3):
    return f"{shape.Volume() / 16387.064 * density_lb_in3:.2f} LB"


DENS = {"ss304": 0.289, "delrin": 0.051, "plywood": 0.020, "spf": 0.0155}


# ------------------------------------------------------------------------------------------------
def fmt(v_in, places=3):
    """ANSI inch style: no leading zero for values under 1 (.503)."""
    t = f"{v_in:.{places}f}"
    return t[1:] if t.startswith("0.") else t


def dim_linear(s, p1, p2, offset, text, horizontal=True, text_side=None):
    """Horizontal or vertical linear dimension between sheet points p1, p2.
    offset: signed distance (in) of the dimension line from p1/p2 (perpendicular)."""
    p1, p2 = np.asarray(p1, float), np.asarray(p2, float)
    gap, over = 0.06, 0.1
    if horizontal:
        y = (p1[1] if offset > 0 else p1[1]) + offset if abs(p1[1] - p2[1]) < 1e-9 else \
            (max(p1[1], p2[1]) + offset if offset > 0 else min(p1[1], p2[1]) + offset)
        sgn = 1 if offset > 0 else -1
        for p in (p1, p2):
            s.line([(p[0], p[1] + sgn * gap), (p[0], y + sgn * over)], lw=LW_THIN)
        a, b = (p1[0], y), (p2[0], y)
        width = abs(b[0] - a[0])
        tw = 0.065 * len(text) + 0.1
        if width > tw + 0.25:
            s.line([a, b], lw=LW_THIN)
            s.arrow(a, b)
            s.arrow(b, a)
            s.text((a[0] + b[0]) / 2, y + 0.035, text, va="bottom")
        else:                      # arrows outside
            lo, hi = (a, b) if a[0] < b[0] else (b, a)
            s.line([(lo[0] - 0.3, y), (hi[0] + 0.3, y)], lw=LW_THIN)
            s.arrow(lo, (lo[0] - 0.3, y))
            s.arrow(hi, (hi[0] + 0.3, y))
            if text_side == "left":
                s.text(lo[0] - 0.33, y, text, ha="right")
            else:
                s.text(hi[0] + 0.33, y, text, ha="left")
    else:
        x = (max(p1[0], p2[0]) + offset) if offset > 0 else (min(p1[0], p2[0]) + offset)
        sgn = 1 if offset > 0 else -1
        for p in (p1, p2):
            s.line([(p[0] + sgn * gap, p[1]), (x + sgn * over, p[1])], lw=LW_THIN)
        a, b = (x, p1[1]), (x, p2[1])
        height = abs(b[1] - a[1])
        tw = 0.065 * len(text) + 0.1
        if height > tw + 0.25:
            s.line([a, b], lw=LW_THIN)
            s.arrow(a, b)
            s.arrow(b, a)
            s.text(x - 0.035, (a[1] + b[1]) / 2, text, rot=90, ha="right" if False else "center", va="bottom")
        else:
            lo, hi = (a, b) if a[1] < b[1] else (b, a)
            s.line([(x, lo[1] - 0.3), (x, hi[1] + 0.3)], lw=LW_THIN)
            s.arrow(lo, (x, lo[1] - 0.3))
            s.arrow(hi, (x, hi[1] + 0.3))
            s.text(x + (0.06 if text_side != "left" else -0.06), hi[1] + 0.32, text,
                   ha="left" if text_side != "left" else "right", va="bottom")


def ordinate(s, feats, axis, line_pos, side, min_gap=0.17, start_gap=0.06):
    """Ordinate dimensions. feats: list of (sheet_point, value_in). axis 'x' -> vertical leaders to a row
    at y=line_pos (side +1 above / -1 below); axis 'y' -> horizontal leaders to a column at x=line_pos
    (side -1 left / +1 right). Close values are jogged apart."""
    feats = sorted(feats, key=lambda f: f[0][0] if axis == "x" else f[0][1])
    pos = [f[0][0] if axis == "x" else f[0][1] for f in feats]
    tp = list(pos)
    for i in range(1, len(tp)):                       # spread label positions
        if tp[i] - tp[i - 1] < min_gap:
            tp[i] = tp[i - 1] + min_gap
    shift = (max(0.0, tp[-1] - pos[-1])) / 2 if len(tp) > 1 else 0
    tp = [t - shift for t in tp] if shift else tp
    for i in range(1, len(tp)):
        if tp[i] - tp[i - 1] < min_gap:
            tp[i] = tp[i - 1] + min_gap
    jog = 0.12
    for (pt, val), p, t in zip(feats, pos, tp):
        txt = "0" if abs(val) < 5e-4 else fmt(val)
        if axis == "x":
            y0 = pt[1] + side * start_gap
            yj = line_pos - side * jog
            pts = [(p, y0), (p, yj), (t, line_pos)] if abs(t - p) > 1e-6 else [(p, y0), (p, line_pos)]
            s.line(pts, lw=LW_THIN)
            s.text(t, line_pos + side * 0.04, txt, rot=90, ha="center", va="bottom" if side > 0 else "top")
        else:
            x0 = pt[0] + side * start_gap
            xj = line_pos - side * jog
            pts = [(x0, p), (xj, p), (line_pos, t)] if abs(t - p) > 1e-6 else [(x0, p), (line_pos, p)]
            s.line(pts, lw=LW_THIN)
            s.text(line_pos + side * 0.04, t, txt, ha="left" if side > 0 else "right")


def leader(s, tip, elbow, text, ha=None):
    tip, elbow = np.asarray(tip, float), np.asarray(elbow, float)
    right = (elbow[0] >= tip[0]) if ha is None else (ha == "left")
    end = elbow + np.array([0.15 if right else -0.15, 0])
    s.line([tip, elbow, end], lw=LW_THIN)
    s.arrow(tip, elbow)
    s.text(end[0] + (0.04 if right else -0.04), end[1], text, ha="left" if right else "right",
           linespacing=1.2)


def centermark(s, c, r, ext=0.06):
    c = np.asarray(c, float)
    L = r + ext
    for d in ((1, 0), (0, 1)):
        d = np.array(d)
        s.line([c - d * L, c + d * L], lw=0.3, ls=(0, (8, 2, 2, 2)))
