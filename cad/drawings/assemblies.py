import re
"""Assembly drawings ME-74-001 ... ME-74-005, two sheets each:
  sheet 1: assembled front / top / right / iso views with overall dimensions
  sheet 2: exploded iso view with balloons and a bill of materials

Geometry: the team's full SolidWorks assembly (source_step/full_assembly.step.gz, read by asmload.py).
All positions are in the assembly's world frame (inches below; Y up, mechanism side toward -Z).
Run:  python assemblies.py            (all)      python assemblies.py 002   (some)
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
import cadquery as cq  # noqa: E402
from matplotlib.patches import Circle  # noqa: E402
import asmload as A  # noqa: E402
import drawlib as D  # noqa: E402

IN = 25.4
OUT = HERE / "pdf"
OUT.mkdir(exist_ok=True)
FRONT = ((0, 0, -1), (-1, 0, 0))          # look at the mechanism side; screen x = -X, screen y = Y
DIRS = D.ortho_dirs(*FRONT)
ISO = ((-1, 1, -1), (-1, 0, 1))
TREE = None


def tree():
    global TREE
    if TREE is None:
        TREE = A.load()
    return TREE


def nodes(name, parent=None):
    """All nodes with this name (optionally only under `parent`), in file order."""
    out = []

    def walk(ns):
        for n in ns:
            if n["name"] == name:
                out.append(n)
            walk(n["children"])
    walk(parent["children"] if parent else tree())
    return out


def top(name):
    return [n for n in tree() if n["name"] == name]


def moved(shape, d_in):
    return shape.moved(cq.Location(cq.Vector(*[v * IN for v in d_in]))) if any(d_in) else shape


class Item:
    def __init__(self, pn, desc, insts, explode=(0, 0, 0), bal=None, bal_inst=0, in_ortho=True, bal_abs=None, no=None):
        """insts: list of nodes (or shapes). explode: one (dx,dy,dz) in inches for all, or a list per instance.
        bal: balloon position relative to its anchor (sheet inches), else automatic."""
        self.pn, self.desc, self.no = pn, desc, no
        self.shapes = [i["shape"] if isinstance(i, dict) else i for i in insts]
        ex = explode if isinstance(explode, list) else [explode] * len(self.shapes)
        self.ex = ex
        self.bal, self.bal_inst, self.in_ortho, self.bal_abs = bal, bal_inst, in_ortho, bal_abs

    @property
    def qty(self):
        return len(self.shapes)


def compound(shapes):
    return cq.Compound.makeCompound(shapes)


# ------------------------------------------------------------------------------------------------
def _item_key(it):
    m = re.match(r"([A-Z]*)(\d+)([A-Z]*)", str(it.no))
    return (m.group(1) != "", int(m.group(2)), m.group(3))


BOM_NOTE = "ITEM NOS. MATCH REPORT BOM (APPENDIX C).\nLETTER SUFFIX: CUSTOM PART MADE FROM, OR\nPART SUPPLIED WITH, THAT BOM ITEM."


def bom_table(s, items, x1=10.5, y0=2.25, widths=(0.38, 1.05, 2.37, 0.35), rh=0.165):
    x0 = x1 - sum(widths)
    rows = [("ITEM NO.", "PART NUMBER", "DESCRIPTION", "QTY.")] + \
           [(str(it.no), it.pn, it.desc, str(it.qty)) for it in sorted(items, key=_item_key)]
    n = len(rows)
    ytop = y0 + rh * n
    for r in range(n + 1):
        s.line([(x0, y0 + rh * r), (x1, y0 + rh * r)], lw=0.6 if r in (n, n - 1) else 0.4)
    xs = [x0]
    for w in widths:
        xs.append(xs[-1] + w)
    for x in xs:
        s.line([(x, y0), (x, ytop)], lw=0.4)
    for r, row in enumerate(rows):
        yc = ytop - rh * (r + 0.5)
        for c, txt in enumerate(row):
            if c == 2:
                s.text(xs[c] + 0.04, yc, txt, size=5.2 if r else 5.6, ha="left",
                       weight="bold" if r == 0 else "normal")
            else:
                s.text((xs[c] + xs[c + 1]) / 2, yc, txt, size=5.2 if r else 5.6,
                       weight="bold" if r == 0 else "normal")
    return (x0, y0, x1, ytop)


def balloon(s, num, at, anchor):
    at, anchor = np.asarray(at, float), np.asarray(anchor, float)
    r = 0.12
    d = anchor - at
    L = np.linalg.norm(d)
    if L > r:
        s.line([at + d / L * r, anchor], lw=D.LW_THIN)
    s.ax.add_patch(Circle(anchor, 0.018, color="k", zorder=4))
    s.ax.add_patch(Circle(at, r, fill=True, fc="white", ec="k", lw=0.6, zorder=6))
    s.ax.text(at[0], at[1], str(num), fontsize=7.5 if len(str(num)) < 3 else 6, ha="center", va="center", family=D.FONT, zorder=7)


def _densify(polys, step=0.02):
    out = []
    for p in polys:
        for a, b in zip(p[:-1], p[1:]):
            n = max(1, int(np.linalg.norm(b - a) / step))
            out.append(a + (b - a) * np.linspace(0, 1, n, endpoint=False)[:, None])
    return np.vstack(out) if out else np.zeros((0, 2))


def anchor_point(view, shape, scene_pts):
    """A point on the outline of `shape` that is also visible in the whole scene, near the part's middle."""
    from scipy.spatial import cKDTree
    vis, _ = D.project(shape, view.dirn, view.xd, hidden=False)
    if not vis:
        return view.P3(np.array(shape.Center().toTuple()))
    pts = _densify([view.P(p) for p in vis])
    c = (pts.min(0) + pts.max(0)) / 2
    d, _ = cKDTree(scene_pts).query(pts)
    ok = pts[d < 0.006]
    cand = ok if len(ok) else pts
    # prefer points a little inside the part's extent, not its extreme corners
    return cand[np.argmin(np.linalg.norm(cand - c, axis=1))]


def place_balloons(anchors, centre, avoid, reach=0.75, overrides=None, scene=None):
    """Push balloons outward from the view centre, then relax so they don't overlap each other or `avoid`
    rectangles (x0,y0,x1,y1)."""
    P = []
    for i, a in enumerate(anchors):
        if overrides and overrides[i] is not None:
            P.append(a + np.asarray(overrides[i], float))
            continue
        d = a - centre
        n = np.linalg.norm(d)
        d = d / n if n > 1e-6 else np.array([0, 1.0])
        P.append(a + d * reach)
    P = np.array(P, float)
    fixed = [o is not None for o in (overrides or [None] * len(anchors))]
    from scipy.spatial import cKDTree
    kd = cKDTree(scene) if scene is not None and len(scene) else None
    # first pull each balloon out of the drawing along its ray until it clears the lines
    for i in range(len(P)):
        if fixed[i] or kd is None:
            continue
        d = P[i] - anchors[i]
        d = d / (np.linalg.norm(d) + 1e-9)
        for _ in range(60):
            if kd.query(P[i])[0] > 0.2:
                break
            P[i] = P[i] + d * 0.05
    for _ in range(300):
        moved_any = False
        for i in range(len(P)):
            if fixed[i]:
                continue
            f = np.zeros(2)
            for j in range(len(P)):
                if i != j:
                    d = P[i] - P[j]
                    n = np.linalg.norm(d)
                    if n < 0.34:
                        f += (d / (n + 1e-9)) * (0.34 - n) * 0.5 if n > 1e-6 else np.array([0.05, 0.05])
            x0, y0, x1, y1 = 0.75, 0.75, 10.25, 7.75
            P[i] = np.clip(P[i] + f, [x0, y0], [x1, y1])
            for (a, b, c, e) in avoid:
                if a - 0.15 < P[i][0] < c + 0.15 and b - 0.15 < P[i][1] < e + 0.15:
                    P[i][1] = e + 0.16 if P[i][1] > (b + e) / 2 else b - 0.16
                    if P[i][1] < 0.8:
                        P[i][0] = a - 0.16
            if np.linalg.norm(f) > 1e-4:
                moved_any = True
        if not moved_any:
            break
    return P


def ring_balloons(anchors, bbox, avoid, margin=0.45, gap=0.36):
    """Balloons on an ellipse around the view, ordered by the angle of their anchors (few crossings)."""
    x0, y0, x1, y1 = bbox
    c = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
    a, b = (x1 - x0) / 2 + margin, (y1 - y0) / 2 + margin
    ang = np.array([np.arctan2((p[1] - c[1]) / b, (p[0] - c[0]) / a) for p in anchors])
    order = np.argsort(ang)
    th = ang[order].copy()
    pt = lambda t: c + np.array([a * np.cos(t), b * np.sin(t)])  # noqa: E731

    def bad(p):
        if not (0.8 < p[0] < 10.2 and 0.8 < p[1] < 7.7):
            return True
        return any(r[0] - 0.16 < p[0] < r[2] + 0.16 and r[1] - 0.16 < p[1] < r[3] + 0.16 for r in avoid)
    for _ in range(400):                          # spread apart along the ellipse, skip forbidden areas
        changed = False
        for k in range(len(th)):
            if bad(pt(th[k])):
                th[k] += 0.02 if np.sin(th[k]) > -0.2 else -0.02
                changed = True
        for k in range(len(th)):
            j = (k + 1) % len(th)
            d = np.linalg.norm(pt(th[k]) - pt(th[j]))
            if d < gap and len(th) > 1:
                th[k] -= 0.01
                th[j] += 0.01
                changed = True
        if not changed:
            break
    P = np.zeros((len(anchors), 2))
    for k, i in enumerate(order):
        P[i] = pt(th[k])
    return P


# ------------------------------------------------------------------------------------------------
class AsmDrawing:
    def __init__(self, no, title, items, scale, sc_txt, iso_scale, iso_sc_txt, notes1, front_ll, gap=0.6,
                 vgap=None, iso_c=(8.6, 6.1), ex_scale=None, ex_c=(3.6, 5.0), ex_sc_txt=None, dims=None,
                 iso1_scale=None, notes2=None, reach=0.75, ring=False, ring_margin=0.45):
        self.__dict__.update(locals())

    def run(self):
        name = self.title.lower().replace(" ", "_").replace("-", "")
        # ---------------- sheet 1: assembled
        if os.environ.get("SHEET") != "2":
            self.sheet1(name)
        if os.environ.get("SHEET") != "1":
            self.sheet2(name)

    def sheet1(self, name):
        s = D.Sheet(self.title, self.no, self.sc_txt, "SEE BOM, SHEET 2", finish="-", sheet="1 OF 2",
                    notes=self.notes1)
        ortho = compound([sh for it in self.items if it.in_ortho for sh in it.shapes])
        full = compound([sh for it in self.items for sh in it.shapes])
        v = D.layout(s, ortho, DIRS, self.scale, self.front_ll, gap=self.gap, vgap=self.vgap)
        iso1 = D.View(s, full, None, self.iso1_scale or self.iso_scale, self.iso_c, anchor="center",
                      hidden=False, direction=ISO)
        if self.iso1_scale and self.iso1_scale != self.scale:
            b = iso1.bbox()
            s.text((b[0] + b[2]) / 2, b[1] - 0.2, f"SCALE {self.iso_sc_txt}", size=6.5)
        bb = ortho.BoundingBox()
        x0, x1, y0, y1, z0, z1 = bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax
        f, r = v["front"], v["right"]
        D.dim_linear(s, f.P3((x1, y0, z0)), f.P3((x0, y0, z0)), -0.4, f"{(x1 - x0) / IN:.2f}")
        D.dim_linear(s, f.P3((x1, y0, z0)), f.P3((x1, y1, z0)), -0.4, f"{(y1 - y0) / IN:.2f}", horizontal=False)
        D.dim_linear(s, r.P3((x0, y0, z0)), r.P3((x0, y0, z1)), -0.4, f"{(z1 - z0) / IN:.2f}")
        if self.dims:
            self.dims(s, v)
        s.save(str(OUT / f"{self.no}_{name}_sh1.pdf"), str(OUT / f"{self.no}_{name}_sh1.png"))
        print("saved", self.no, "sheet 1")
    def sheet2(self, name):
        self.notes2 = (self.notes2 or []) + [BOM_NOTE]
        s = D.Sheet(self.title, self.no, self.ex_sc_txt or self.iso_sc_txt, "SEE BOM", finish="-",
                    sheet="2 OF 2", notes=self.notes2)
        shapes = [moved(sh, e) for it in self.items for sh, e in zip(it.shapes, it.ex)]
        ex = D.View(s, compound(shapes), None, self.ex_scale or self.iso_scale, self.ex_c, anchor="center",
                    hidden=False, direction=ISO)
        ex.dirn = ISO[0]
        tb = bom_table(s, self.items)
        anchors, overrides = [], []
        scene = _densify([ex.P(p) for p in ex.vis], 0.01)
        for it in self.items:
            k = min(it.bal_inst, it.qty - 1)
            anchors.append(anchor_point(ex, moved(it.shapes[k], it.ex[k]), scene))
            overrides.append(it.bal)
        b = ex.bbox()
        centre = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2])
        avoid = [tb, (3.25, 0.5, 10.5, 2.25), (2.3, 0.5, 3.25, 1.35)]
        if self.notes2:
            avoid.append((0.6, 2.2, 3.3, 3.1))
        if self.ring:
            P = ring_balloons(np.array(anchors), b, avoid, self.ring_margin)
        else:
            P = place_balloons(np.array(anchors), centre, avoid, self.reach, overrides, scene)
        for i, (p, a) in enumerate(zip(P, anchors)):
            if self.items[i].bal_abs is not None:
                p = np.asarray(self.items[i].bal_abs, float)
            balloon(s, self.items[i].no, p, a)
        s.save(str(OUT / f"{self.no}_{name}_sh2.pdf"), str(OUT / f"{self.no}_{name}_sh2.png"))
        print("saved", self.no, "sheet 2")


# ------------------------------------------------------------------------------------------------
def a002():
    mb = top("motor_box_assembly")[0]
    gm = nodes("motor_box_gear_motor_placed", mb)[0]
    fa = nodes("motor_box_fasteners_placed", mb)[0]
    co = nodes("motor_coupler_assembly", mb)[0]
    bb = nodes("breadboard_esp32_assembly", mb)[0]
    gl = [n for n in top("Cable gland - 9512_assembly") if n["shape"].BoundingBox().ymax < 9.2 * IN]
    seals = nodes("Lip Seal_9562K42", mb) + top("Lip Seal_9562K42")
    k = lambda n, p: nodes(n, p)  # noqa: E731
    gear = compound([c["shape"] for c in gm["children"]])
    nano = compound([c["shape"] for c in bb["children"] if c["name"].startswith("nano")])
    board = compound([c["shape"] for c in bb["children"] if c["name"].startswith("perma")])
    items = [
        Item("ME-74-020", "MOTOR BOX ENCLOSURE, MODIFIED", k("motor_box_body", mb), no="16A"),
        Item("PTR-28483", "ENCLOSURE LID, CLEAR (W/ ENCL.)", k("motor_box_lid", mb), (0, 10.5, -2.0), in_ortho=False, no="16C"),
        Item("PTR-28483", "LATCH (SUPPLIED W/ ENCLOSURE)",
             k("motor_box_latch_left", mb) + k("motor_box_latch_right", mb), no="16D"),
        Item("ME-74-019", "MOTOR BOX ADAPTER PLATE", k("motor_box_adapter_plate_V2", mb), (0, 0, -3.0), no="28A"),
        Item("#8 X 5/16", "PAN HEAD WOOD SCREW, #8 X 5/16", k("mb_no8x5-16_pan_wood_screw_1", fa), (0, 0, -4.0), no="43A"),
        Item("M5 X 16", "HEX BOLT, M5 X 16, 18-8 SS", k("mb_M5x16_hex_bolt_1", fa), (0, 0, -2.0), no="43B"),
        Item("60GB-775F", "12 V GEAR MOTOR W/ BRACKET, 60 RPM", [gear], (0, 0, -4.6), no="3"),
        Item("M5", "FLAT WASHER, M5, 18-8 SS", k("mb_M5_washer_1", fa), (0, -2.6, -6.2), no="43C"),
        Item("M5", "HEX NUT, M5, 18-8 SS", k("mb_M5_hex_nut_1", fa), (0, -2.6, -6.8), no="43D"),
        Item("ME-74-018", "MOTOR SHAFT COUPLER", k("motor_coupler", co), (1.6, 0, -4.6), no="30A"),
        Item("92311A245", "SET SCREW, CUP POINT, 18-8 SS", k("M3x8_set_screw_1", co), (1.6, 0.6, -4.6), no="44"),
        Item("9562K42", "LIP SEAL, 3/8 SHAFT", seals, [(2.8, 0, -4.6), (3.5, 0, -4.6)], no="32"),
        Item("ADAFRUIT 1609", "PERMA-PROTO HALF BREADBOARD", [board], (0, 0, -5.2), no="5"),
        Item("ABX00083", "ARDUINO NANO ESP32 W/ HEADERS", [nano], (0, 0.9, -5.2), no="1"),
        Item("WAGO 221-415", "LEVER CONNECTOR, 5-PORT", nodes("WAGO_221-415_colored", mb), (0, 0, -5.2), no="18"),
        Item("NG-9512", "CABLE GLAND", gl, (0, 2.2, 0), no="17"),
    ]
    AsmDrawing("ME-74-002", "Motor Box Assembly", items, 1 / 3, "1:3", 1 / 4, "1:4",
               ["LID NOT SHOWN IN FRONT, TOP AND RIGHT\nVIEWS (CLEAR POLYCARBONATE).",
                "MOTOR BOX HANGS OFF THE PLATFORM;\nBACK SUPPORTED BY ME-74-011.",
                "SHAFT HOLE IN END WALL SEALED WITH\nLIP SEALS (ITEM 32).",
                "WIRE PER WIRING DIAGRAM."],
               (3.7, 2.95), gap=0.6, vgap=0.5, iso_c=(8.7, 6.2), ex_scale=1 / 4, ex_c=(4.6, 4.9),
               ex_sc_txt="1:4", ring=True, ring_margin=0.35).run()


def a003():
    bx = top("battery_box_assembly")[0]
    ct = nodes("battery_box_contents_placed", bx)[0]
    gl = [n for n in top("Cable gland - 9512_assembly") if n["shape"].BoundingBox().ymax > 9.2 * IN]
    wagos = [compound([a["shape"], b["shape"]]) for a, b in
             zip(nodes("battery_box_wago_1", ct), nodes("battery_box_wago_1_levers", ct))]
    items = [
        Item("ME-74-021", "BATTERY BOX ENCLOSURE, MODIFIED", nodes("battery_box_body", bx), no="16B"),
        Item("PTR-28483", "ENCLOSURE LID, CLEAR (W/ ENCL.)", nodes("battery_box_lid", bx), (0, 0, -7.0),
             in_ortho=False, no="16C"),
        Item("PTR-28483", "LATCH (SUPPLIED W/ ENCLOSURE)",
             nodes("battery_box_latch_left", bx) + nodes("battery_box_latch_right", bx), no="16D"),
        Item("PS-1270", "BATTERY, 12 V 7 AH SLA (POWER-SONIC)", nodes("battery_box_PS-1270_battery", ct),
             (0, 0, -4.0), no="6"),
        Item("WAGO 221-413", "LEVER CONNECTOR, 3-PORT", wagos, (1.2, 0, -4.0), no="19"),
        Item("NG-9512", "CABLE GLAND", gl, (0, -2.2, 0), no="17"),
    ]
    AsmDrawing("ME-74-003", "Battery Box Assembly", items, 1 / 3, "1:3", 1 / 4, "1:4",
               ["LID NOT SHOWN IN FRONT, TOP AND RIGHT\nVIEWS (CLEAR POLYCARBONATE).",
                "WAGO CONNECTORS ADHERED TO THE\nINSIDE OF THE HINGE WALL.",
                "BATTERY RESTS ON THE ENCLOSURE FLOOR."],
               (3.7, 2.95), gap=0.6, vgap=0.5, iso_c=(8.7, 6.2), ex_scale=1 / 4, ex_c=(4.6, 5.2)).run()


def a004():
    wd = top("Winch Drum Assembly")[0]
    plates = sorted(nodes("Stainless steel plates", wd), key=lambda n: n["shape"].BoundingBox().xmin)
    drums = sorted(nodes("Delrin drum", wd), key=lambda n: n["shape"].BoundingBox().xmin)
    dz = -3.2
    items = [
        Item("ME-74-016", "WINCH DRUM BRACKET", nodes("Winch Drum Bracket", wd), (0, 0, -1.4), no="28B"),
        Item("ME-74-017", "BRACKET BOOSTER BLOCK", nodes("Winch bracket booster block", wd), no="24B"),
        Item("ME-74-014", "WINCH DRUM PLATE", plates, [(-1.3, 0, dz), (0, 0, dz), (1.3, 0, dz)], no="28C"),
        Item("ME-74-015", "WINCH DRUM SECTION", drums, [(-0.65, 0, dz), (0.65, 0, dz)], no="27A"),
        Item("89535K87", "SHAFT, 3/8 X 6 IN, 304 SS", nodes("Intermediary Shaft", wd), (0, 0, -5.4), no="31"),
        Item("92314A253", "SCREW, 2 IN LONG, 18-8 SS", nodes("2 inch Bolt for winch drum_92314A253", wd),
             (3.4, 0, dz), no="38"),
        Item("91831A011", "NYLON-INSERT LOCKNUT, 18-8 SS", nodes("Nut for winch drum_91831A011", wd),
             (-2.9, 0, dz), no="39"),
    ]
    AsmDrawing("ME-74-004", "Winch Drum Assembly", items, 0.5, "1:2", 0.5, "1:2",
               ["DRUM STACK: PLATE, DELRIN, PLATE,\nDELRIN, PLATE (ITEMS 28C, 27A).",
                "SHAFT PASSES THROUGH BRACKET EARS\nAND DRUM STACK; COUPLED TO MOTOR\nBY ME-74-018.",
                "BRACKET AND BOOSTER BLOCK MOUNT\nTO PLYWOOD WALL PANEL."],
               (4.0, 3.7), gap=0.9, vgap=0.8, iso_c=(8.6, 6.3), ex_scale=0.6,
               ex_c=(4.2, 5.3), ex_sc_txt="3:5", reach=0.6).run()


def a005():
    screws = [n for n in top("Wood Screw - for slides and pin bracket_90294A150")
              if n["shape"].BoundingBox().ymin > 5 * IN]
    items = [
        Item("ME-74-009", "DOOR", top("Door body"), no="25C"),
        Item("ME-74-010", "DOOR TOP STRIP", top("Top plate for door"), (0, 2.0, 0), no="25D"),
        Item("ME-74-012", "PIN BRACKET - TOP", nodes("Top_Bracket"), (0, 0, -2.0), no="28D"),
        Item("ME-74-013", "PIN BRACKET - BOTTOM", nodes("Bottom_Bracket"), (0, 0, -3.2), no="28E"),
        Item("90294A150", "WOOD SCREW", screws, (0, 0, -4.8), no="42"),
        Item("92390A269", "CLEVIS PIN", top("Clevis Pin_92390A269"), (0, 0, -6.5), no="36"),
        Item("92375A200", "COTTER PIN", top("Cotter Pin_92375A200"), (3.0, 0, 0), no="37"),
    ]
    AsmDrawing("ME-74-005", "Door Assembly", items, 1 / 4, "1:4", 1 / 6, "1:6",
               ["PIN BRACKETS (ITEMS 28D, 28E) SCREWED TO\nDOOR FACE THROUGH BOTH PLATES.",
                "WINCH LINE ATTACHES AT CLEVIS PIN.",
                "DOOR RIDES ON DRAWER SLIDES\n(SEE ME-74-001)."],
               (3.7, 3.35), gap=0.6, vgap=0.6, iso_c=(8.9, 6.3), iso1_scale=1 / 6, ex_scale=1 / 5,
               ex_c=(4.3, 5.4), ex_sc_txt="1:5").run()


def a001():
    t = tree()
    sub = lambda n: [x["shape"] for x in t if x["name"] == n]  # noqa: E731
    gl = top("Cable gland - 9512_assembly")
    door = compound([x["shape"] for x in t if x["name"] in
                     ("Door body", "Top plate for door", "Pin Bracket", "Clevis Pin_92390A269",
                      "Cotter Pin_92375A200")] +
                    [n["shape"] for n in top("Wood Screw - for slides and pin bracket_90294A150")
                     if n["shape"].BoundingBox().ymin > 5 * IN])
    mbox = compound(sub("motor_box_assembly") + sub("Lip Seal_9562K42") +
                    [g["shape"] for g in gl if g["shape"].BoundingBox().ymax < 9.2 * IN])
    bbox_ = compound(sub("battery_box_assembly") +
                     [g["shape"] for g in gl if g["shape"].BoundingBox().ymax > 9.2 * IN])
    pulleys = sorted(top("Pulley_assembly"), key=lambda n: -n["shape"].BoundingBox().ymin)
    low_screws = [n for n in top("Wood Screw - for slides and pin bracket_90294A150")
                  if n["shape"].BoundingBox().ymin < 5 * IN]
    items = [
        Item("ME-74-006/007", "WALL FRAME, 2X4 (4X 24 IN, 3X 21 IN)", top("Wooden frame"), no="24A"),
        Item("ME-74-008", "PLYWOOD WALL PANEL", top("Plywood wall plate"), no="25A"),
        Item("ME-74-011", "PLATFORM EXTENSION", top("extension piece for platform"), bal_abs=(6.2, 4.62), no="25B"),
        Item("13875A12", "DRAWER SLIDE", top("Drawer slides_13875A12"), (0, 0, -2.0), no="26"),
        Item("ME-74-005", "DOOR ASSEMBLY", [door], (0, 9.0, -4.0), no="S5"),
        Item("HARKEN 233", "MICRO CHEEK BLOCK, 22 MM", pulleys, (0, 0, -3.0), no="33"),
        Item("92210A151", "SCREW, 18-8 SS (TOP BLOCK)", top("18-8 Bolt for pulley_92210A151"), (0, 0, -4.5), no="40"),
        Item("91831A007", "NYLON-INSERT LOCKNUT, 18-8 SS", top("18-8 Nut_91831A007"), (0, 0, 2.0), no="41"),
        Item("90294A150", "WOOD SCREW (BOTTOM BLOCK)", low_screws, (0, 0, -4.5), no="42"),
        Item("ME-74-002", "MOTOR BOX ASSEMBLY", [mbox], (-10.0, 0, -6.0), bal_abs=(5.0, 2.6), no="S2"),
        Item("ME-74-004", "WINCH DRUM ASSEMBLY", top("Winch Drum Assembly"), (0, 0, -7.0), no="S4"),
        Item("ME-74-003", "BATTERY BOX ASSEMBLY", [bbox_], (-10.0, 0, -6.0), bal_abs=(6.2, 5.1), no="S3"),
    ]
    AsmDrawing("ME-74-001", "Chicken Coop Door Assembly", items, 1 / 12, "1:12", 1 / 20, "1:20",
               ["SUB-ASSEMBLIES S2-S5: ME-74-002 MOTOR\nBOX, -003 BATTERY BOX, -004 WINCH\nDRUM, -005 DOOR.",
                "DOOR SHOWN RAISED (OPEN).",
                "WINCH LINE RUNS FROM DRUM OVER THE\nCHEEK BLOCKS TO THE DOOR CLEVIS PIN\n(NOT SHOWN)."],
               (3.6, 2.95), gap=0.6, vgap=0.5, iso_c=(8.7, 6.4), iso1_scale=1 / 20,
               ex_scale=1 / 10, ex_c=(3.75, 5.15), ex_sc_txt="1:10", ring=True, ring_margin=0.3).run()


ALL = {k[1:]: fn for k, fn in globals().items() if k.startswith("a0") and callable(fn)}

if __name__ == "__main__":
    for k in (sys.argv[1:] or sorted(ALL)):
        ALL[k]()
