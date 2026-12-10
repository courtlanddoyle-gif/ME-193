"""More original engraving-style illustrations: animals, sky, icons, mechanism, drives."""
import math

import numpy as np

from .ink import Ink, INK, PAPER, BARN_RED

WOOD = (0xF3 / 255, 0xE6 / 255, 0xD3 / 255)
CLEAR = (0xF7 / 255, 0xF3 / 255, 0xEE / 255)


def _ell(cx, cy, rx, ry, n=14, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)
    out = []
    for a in np.linspace(0, 2 * math.pi, n, endpoint=False):
        x, y = rx * math.cos(a), ry * math.sin(a)
        out.append((cx + x * c - y * s, cy + x * s + y * c))
    return out


def _flip(d, w, facing):
    if facing < 0:
        d.ctx.translate(w, 0)
        d.ctx.scale(-1, 1)


# --------------------------------------------------------------------------- raccoon (walking, facing right)
def raccoon(scale=1.0, seed=31, facing=1, stride=0):
    d = Ink(460, 260, scale, seed)
    _flip(d, 460, facing)
    # tail with rings
    tail = [(120, 120), (80, 128), (40, 150), (18, 184), (30, 200), (64, 178), (102, 160), (132, 150)]
    d.shape_ink(tail, w=2.2)
    for k, x in enumerate((36, 60, 86, 110)):
        band = [(x - 8, 140 + k * -6), (x + 6, 136 - k * 6), (x + 2, 196 - k * 12), (x - 12, 200 - k * 10)]
        d.hatch(tail, angle=70, spacing=2.4, w=0.8, cross=True, within=band)
    d.strokes_along([(24, 196), (60, 178), (110, 158)], 12, 7, w=0.8, side=1)
    # legs (alternate stride)
    o = 10 if stride % 2 else -10
    for x0, dx in ((160, o), (196, -o), (310, -o), (346, o)):
        leg = [(x0 - 12, 170), (x0 + 12, 170), (x0 + 10 + dx, 236), (x0 - 8 + dx, 236)]
        d.shape_ink(leg, w=2.0)
        d.hatch(leg, angle=60, spacing=2.8, w=0.8, cross=True)
        d.line([(x0 - 12 + dx, 238), (x0 + 16 + dx, 238)], w=3.0)
    # body
    body = [(120, 128), (160, 92), (240, 80), (320, 90), (370, 118), (372, 160), (330, 186), (240, 192), (160, 184), (122, 160)]
    d.shape_ink(body, w=2.8)
    d.strokes_along([(150, 100), (240, 84), (330, 96)], 22, 9, w=0.9, side=-1)
    d.hatch(body, angle=-30, spacing=3.2, w=0.85, within=[(110, 150), (380, 140), (380, 200), (110, 200)])
    d.hatch(body, angle=40, spacing=4.4, w=0.7, within=[(110, 100), (380, 90), (380, 150), (110, 160)])
    # head
    head = [(352, 92), (372, 60), (404, 56), (430, 76), (452, 100), (448, 112), (420, 120), (384, 128), (356, 118)]
    d.shape_ink(head, w=2.6)
    for ex in ((372, 62, 370, 32, 392, 56), (398, 56, 404, 28, 418, 62)):
        ear = [(ex[0], ex[1]), (ex[2], ex[3]), (ex[4], ex[5])]
        d.shape_ink(ear, w=2.0, smooth=False)
        d.hatch(ear, angle=80, spacing=2.6, w=0.7, smooth=False)
    # mask
    mask = [(380, 84), (402, 74), (428, 82), (440, 96), (424, 98), (404, 92), (388, 98)]
    d.solid(mask)
    d.dot(414, 86, 3.4, color=PAPER)
    d.dot(415, 86, 1.6)
    d.dot(450, 103, 4.2)
    d.line([(430, 112), (446, 110)], w=1.2)
    d.strokes_along([(360, 110), (380, 124)], 5, 7, w=0.8, side=1)
    return d.image()


def raccoon_stand(scale=1.0, seed=33, pull=0):
    """Raccoon up on its hind legs, front paws raised up-right (to grab a door edge)."""
    d = Ink(300, 420, scale, seed)
    tail = [(110, 330), (60, 350), (24, 380), (34, 400), (80, 392), (124, 370)]
    d.shape_ink(tail, w=2.2)
    for k, x in enumerate((44, 70, 96)):
        band = [(x - 8, 350), (x + 6, 346), (x + 4, 400), (x - 10, 402)]
        d.hatch(tail, angle=70, spacing=2.4, w=0.8, cross=True, within=band)
    # hind legs
    for x0 in (120, 176):
        leg = [(x0 - 18, 330), (x0 + 18, 330), (x0 + 16, 396), (x0 - 14, 396)]
        d.shape_ink(leg, w=2.0)
        d.hatch(leg, angle=60, spacing=2.8, w=0.8, cross=True)
        d.line([(x0 - 18, 400), (x0 + 22, 400)], w=3.2)
    body = [(100, 330), (92, 250), (112, 170), (160, 132), (206, 150), (220, 230), (210, 320), (160, 350)]
    d.shape_ink(body, w=2.8)
    d.strokes_along([(100, 300), (96, 230), (120, 160)], 14, 9, w=0.9, side=1)
    d.hatch(body, angle=-25, spacing=3.2, w=0.85, within=[(80, 260), (150, 260), (150, 360), (80, 360)])
    d.hatch(body, angle=50, spacing=4.4, w=0.7, within=[(150, 140), (230, 140), (230, 340), (150, 340)])
    # arms reaching up and right (pull shifts paws down a few px)
    py = 4 if pull % 2 else 0
    for (sx, sy, ex, ey) in ((196, 196, 262, 96 + py), (172, 214, 240, 116 + py)):
        mid = ((sx + ex) / 2 + 8, (sy + ey) / 2 + 6)
        d.line([(sx, sy), mid, (ex, ey)], w=30, taper=0.0)
        d.line([(sx, sy), mid, (ex, ey)], w=24, taper=0.0, color=PAPER)
        d.ctx.save()
        d.hatch([(sx - 20, sy), (ex - 20, ey), (ex + 20, ey), (sx + 20, sy)], angle=30, spacing=2.8, w=0.75,
                smooth=False, within=[(sx, sy + 20), (ex + 6, ey + 6), (ex + 30, ey + 30), (sx + 30, sy + 30)])
        d.ctx.restore()
        for k in range(4):
            d.line([(ex - 8 + k * 6, ey - 2), (ex - 4 + k * 7, ey - 18)], w=2.0, taper=0.5)
    # head looking up-right
    head = [(130, 150), (138, 108), (168, 82), (204, 78), (226, 96), (222, 124), (196, 146), (160, 160)]
    d.shape_ink(head, w=2.6)
    for ear in ([(142, 104), (128, 70), (162, 88)], [(170, 84), (176, 52), (196, 80)]):
        d.shape_ink(ear, w=2.0, smooth=False)
        d.hatch(ear, angle=80, spacing=2.6, w=0.7, smooth=False)
    mask = [(150, 118), (172, 100), (204, 96), (222, 104), (206, 116), (180, 116), (160, 128)]
    d.solid(mask)
    d.dot(192, 106, 3.4, color=PAPER)
    d.dot(193, 106, 1.6)
    d.dot(226, 100, 4.0)
    return d.image()


# --------------------------------------------------------------------------- fox (standing, facing left)
def fox(scale=1.0, seed=37, facing=-1):
    d = Ink(440, 280, scale, seed)
    _flip(d, 440, -facing)  # drawn facing right
    tail = [(120, 130), (70, 140), (24, 180), (20, 214), (54, 206), (96, 180), (132, 160)]
    d.shape_ink(tail, w=2.2)
    d.hatch(tail, angle=60, spacing=3.0, w=0.8, within=[(40, 120), (140, 120), (140, 200), (40, 200)])
    tip = [(20, 214), (24, 186), (44, 196), (54, 206)]
    d.fill(tip, PAPER)
    d.strokes_along([(26, 204), (70, 186), (120, 160)], 14, 8, w=0.8, side=1)
    for x0 in (158, 186, 300, 326):
        leg = [(x0 - 9, 170), (x0 + 9, 170), (x0 + 7, 250), (x0 - 5, 250)]
        d.shape_ink(leg, w=1.8)
        d.hatch(leg, angle=70, spacing=2.4, w=0.8, cross=True, within=[(x0 - 12, 210), (x0 + 12, 210), (x0 + 12, 256), (x0 - 12, 256)])
    body = [(124, 136), (170, 104), (260, 100), (330, 108), (360, 130), (350, 166), (300, 180), (200, 182), (140, 166)]
    d.shape_ink(body, w=2.6)
    d.hatch(body, angle=35, spacing=3.6, w=0.8, within=[(120, 100), (370, 100), (370, 140), (120, 150)])
    d.strokes_along([(150, 168), (240, 182), (330, 172)], 14, 7, w=0.8, side=1)
    head = [(330, 112), (350, 84), (376, 78), (432, 100), (436, 110), (392, 120), (360, 136)]
    d.shape_ink(head, w=2.4)
    for ear in ([(352, 86), (352, 44), (372, 80)], [(368, 80), (380, 44), (390, 86)]):
        d.shape_ink(ear, w=2.0, smooth=False)
        d.hatch(ear, angle=80, spacing=2.4, w=0.7, smooth=False, cross=True)
    d.hatch(head, angle=20, spacing=3.2, w=0.7, within=[(340, 70), (440, 70), (440, 100), (340, 96)])
    d.dot(438, 104, 3.4)
    d.dot(384, 94, 2.6)
    d.line([(378, 90), (392, 92)], w=1.2)
    return d.image()


# --------------------------------------------------------------------------- sky
def moon(scale=1.0, seed=41):
    """Crescent moon, lit on the left."""
    d = Ink(240, 240, scale, seed)
    cx, cy, R = 120, 120, 100
    ix, iy = 175, 120
    outer = [(cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a))) for a in np.linspace(70, 290, 26)]
    p0, p1 = outer[-1], outer[0]
    r = math.hypot(p0[0] - ix, p0[1] - iy)
    a0 = math.degrees(math.atan2(p0[1] - iy, p0[0] - ix)) % 360
    a1 = math.degrees(math.atan2(p1[1] - iy, p1[0] - ix)) % 360
    inner = [(ix + r * math.cos(math.radians(a)), iy + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 22)]
    cres = outer + inner[1:-1]
    d.fill(cres, PAPER, smooth=False)
    d.hatch(cres, angle=-40, spacing=3.4, w=0.8, smooth=False, within=[(0, 150), (110, 150), (110, 240), (0, 240)])
    d.line(cres + [cres[0]], w=2.6, smooth=False, taper=0.01)
    for (x, y, rr) in ((48, 140, 7), (70, 186, 5), (40, 96, 4)):
        d.arc(x, y, rr, 0.2, 3.6, w=1.0)
    return d.image()


def sun(scale=1.0, seed=43):
    d = Ink(260, 260, scale, seed)
    for k in range(16):
        a = k * math.pi / 8
        r0, r1 = 66, (112 if k % 2 == 0 else 96)
        d.line([(130 + r0 * math.cos(a), 130 + r0 * math.sin(a)), (130 + r1 * math.cos(a), 130 + r1 * math.sin(a))],
               w=4.0 if k % 2 == 0 else 2.6, taper=0.5)
    disc = d.circle(130, 130, 56, w=2.8)
    d.hatch(disc, angle=-45, spacing=3.8, w=0.8, within=[(130, 60), (200, 60), (200, 200), (60, 200)])
    return d.image()


def snowflake(scale=1.0, seed=45):
    d = Ink(160, 160, scale, seed)
    d.circle(80, 80, 74, w=2.0)
    for k in range(6):
        a = k * math.pi / 3
        ux, uy = math.cos(a), math.sin(a)
        d.line([(80, 80), (80 + 60 * ux, 80 + 60 * uy)], w=3.0, smooth=False, taper=0.2)
        for r, L in ((28, 14), (44, 11)):
            px, py = 80 + r * ux, 80 + r * uy
            for sgn in (1, -1):
                b = a + sgn * 0.75
                d.line([(px, py), (px + L * math.cos(b), py + L * math.sin(b))], w=2.0, smooth=False, taper=0.3)
    return d.image()


def raindrop(scale=1.0, seed=47):
    d = Ink(60, 90, scale, seed)
    drop = [(30, 4), (44, 36), (50, 58), (40, 80), (20, 80), (10, 58), (16, 36)]
    d.shape_ink(drop, w=2.2)
    d.hatch(drop, angle=-50, spacing=3.0, w=0.8, within=[(30, 40), (60, 40), (60, 90), (30, 90)])
    d.arc(24, 58, 10, 2.4, 3.6, w=1.4)
    return d.image()


def ant(scale=1.0, seed=49):
    d = Ink(160, 160, scale, seed)
    d.circle(80, 80, 74, w=2.0)
    for (x, y, rx, ry) in ((42, 92, 22, 15), (78, 84, 12, 9), (110, 74, 14, 11)):
        e = _ell(x, y, rx, ry, 12)
        d.solid(e)
    for k, x in enumerate((70, 80, 88)):
        d.line([(x, 86), (x - 14 + k * 6, 104), (x - 22 + k * 10, 118)], w=1.6, taper=0.2)
        d.line([(x, 84), (x - 6 + k * 6, 66), (x - 16 + k * 12, 56)], w=1.6, taper=0.2)
    d.line([(118, 66), (128, 48), (138, 44)], w=1.4)
    d.line([(116, 66), (120, 46), (124, 38)], w=1.4)
    return d.image()


def battery_dead(scale=1.0, seed=51):
    d = Ink(160, 160, scale, seed)
    d.circle(80, 80, 74, w=2.0)
    shell = [(34, 52), (118, 52), (118, 108), (34, 108)]
    d.shape_ink(shell, w=3.0, smooth=False)
    d.shape_ink([(118, 68), (130, 68), (130, 92), (118, 92)], w=2.2, smooth=False)
    d.fill([(40, 58), (52, 58), (52, 102), (40, 102)], BARN_RED, smooth=False)
    # empty-cell dashes
    for x in (62, 80, 98):
        d.line([(x, 62), (x, 98)], w=1.0, smooth=False, taper=0.1)
    # snowflake-cold marks
    d.line([(62, 124), (98, 124)], w=1.6)
    for k in range(3):
        d.line([(66 + k * 14, 118), (72 + k * 14, 130)], w=1.2)
    return d.image()


def red_x(scale=1.0, seed=53, size=60):
    d = Ink(size + 20, size + 20, scale, seed)
    d.line([(10, 12), (size / 2 + 10, size / 2 + 8), (size + 10, size + 8)], w=6, color=BARN_RED, taper=0.3)
    d.line([(size + 8, 10), (size / 2 + 12, size / 2 + 12), (12, size + 10)], w=6, color=BARN_RED, taper=0.3)
    return d.image()


def check_mark(scale=1.0, seed=55, size=90):
    d = Ink(size + 20, size + 20, scale, seed)
    d.line([(10, size * 0.55), (size * 0.38, size + 4), (size + 10, 10)], w=9, taper=0.25, smooth=False)
    return d.image()


def cotter_pin(scale=1.0, seed=57):
    """Cotter pin lying horizontally; loop on the right, legs pointing left. ~140 x 40."""
    d = Ink(150, 44, scale, seed)
    d.line([(6, 18), (104, 18), (122, 10), (140, 16), (140, 28), (122, 34), (104, 26), (10, 26)], w=3.0, taper=0.05)
    d.line([(104, 22), (60, 22)], w=1.2)
    d.circle(126, 22, 8, w=2.4)
    return d.image()


# --------------------------------------------------------------------------- mechanism parts (design units = px at scale 1)
def plywood_panel(w, h, scale=1.0, seed=61):
    d = Ink(w, h, scale, seed)
    r = [(4, 4), (w - 4, 4), (w - 4, h - 4), (4, h - 4)]
    d.fill(r, WOOD, smooth=False)
    rng = d.rng
    for k in range(int(h / 26)):
        y = 14 + k * 26 + rng.uniform(-4, 4)
        x0 = rng.uniform(10, w * 0.4)
        pts = [(x0 + t * rng.uniform(80, 200), y + math.sin(t * 2.1 + k) * 3) for t in range(5)]
        d.line(pts, w=0.8, taper=0.4)
    d.line(r + [r[0]], w=3.0, smooth=False, taper=0.01)
    for (x, y) in ((22, 22), (w - 22, 22)):
        d.circle(x, y, 4, w=1.4)
    return d.image()


def door_panel(w, h, scale=1.0, seed=63, bracket=True):
    d = Ink(w + 70, h, scale, seed)
    r = [(3, 3), (w - 3, 3), (w - 3, h - 3), (3, h - 3)]
    d.fill(r, (0xEE / 255, 0xDE / 255, 0xC6 / 255), smooth=False)
    rng = d.rng
    for k in range(int(h / 22)):
        y = 12 + k * 22 + rng.uniform(-3, 3)
        x0 = rng.uniform(10, w * 0.5)
        d.line([(x0, y), (x0 + rng.uniform(60, 160), y + rng.uniform(-3, 3))], w=0.8, taper=0.4)
    d.hatch(r, angle=90, spacing=4.0, w=0.7, smooth=False, within=[(w - 22, 0), (w + 4, 0), (w + 4, h), (w - 22, h)])
    d.line(r + [r[0]], w=3.0, smooth=False, taper=0.01)
    if bracket:
        # steel pin bracket sticking out of the right edge, about 60% down
        by = h * 0.62
        br = [(w - 30, by - 14), (w + 62, by - 14), (w + 62, by + 14), (w - 30, by + 14)]
        d.shape_ink(br, w=2.0, smooth=False)
        d.hatch(br, angle=0, spacing=3.4, w=0.7, smooth=False)
        d.circle(w + 48, by, 6, w=1.6)
    return d.image()


def rail(h, scale=1.0, seed=65):
    d = Ink(24, h, scale, seed)
    r = [(3, 2), (21, 2), (21, h - 2), (3, h - 2)]
    d.shape_ink(r, w=1.8, smooth=False)
    d.line([(12, 6), (12, h - 6)], w=1.0, smooth=False, taper=0.02)
    d.hatch(r, angle=90, spacing=3.0, w=0.6, smooth=False, within=[(14, 0), (24, 0), (24, h), (14, h)])
    for y in range(30, int(h) - 20, 90):
        d.circle(12, y, 3, w=1.0)
    return d.image()


def wheel(r, scale=1.0, seed=67, spokes=4, angle=0.0, flange=True):
    """Pulley / drum seen face-on. angle (rad) turns the spokes."""
    R = r + (6 if flange else 0)
    d = Ink(2 * R + 8, 2 * R + 8, scale, seed)
    c = R + 4
    if flange:
        d.circle(c, c, R, w=2.4)
    rim = d.circle(c, c, r, w=2.6)
    d.hatch(rim, angle=-35, spacing=3.4, w=0.7, within=_ell(c + r * 0.35, c + r * 0.35, r * 0.9, r * 0.9))
    for k in range(spokes):
        a = angle + k * 2 * math.pi / spokes
        d.line([(c + 0.25 * r * math.cos(a), c + 0.25 * r * math.sin(a)), (c + 0.85 * r * math.cos(a), c + 0.85 * r * math.sin(a))],
               w=3.2, smooth=False, taper=0.1)
    d.circle(c, c, r * 0.22, w=2.0)
    d.dot(c, c, r * 0.08)
    return d.image()


def clear_box(w, h, scale=1.0, seed=69, content="battery"):
    """Clear IP67 enclosure with latches; content: battery | motor."""
    d = Ink(w, h, scale, seed)
    r = [(6, 6), (w - 6, 6), (w - 6, h - 6), (6, h - 6)]
    d.fill(r, CLEAR, smooth=False)
    inner = [(22, 22), (w - 22, 22), (w - 22, h - 22), (22, h - 22)]
    if content == "battery":
        b = [(44, 40), (w - 44, 40), (w - 44, h - 36), (44, h - 36)]
        d.shape_ink(b, w=2.0, smooth=False)
        d.hatch(b, angle=90, spacing=6, w=0.6, smooth=False, within=[(44, 40), (w, 40), (w, 70), (44, 70)])
        d.shape_ink([(60, 26), (84, 26), (84, 40), (60, 40)], w=1.6, smooth=False)
        d.shape_ink([(w - 84, 26), (w - 60, 26), (w - 60, 40), (w - 84, 40)], w=1.6, smooth=False)
        d.line([(72, 30), (90, 14), (130, 20)], w=2.2, color=BARN_RED)
        d.line([(w - 72, 30), (w - 90, 16)], w=2.2)
    else:
        m = [(60, h / 2 - 34), (w - 70, h / 2 - 34), (w - 70, h / 2 + 34), (60, h / 2 + 34)]
        d.shape_ink(m, w=2.2, smooth=False)
        d.hatch(m, angle=0, spacing=3.6, w=0.7, smooth=False, within=[(60, h / 2 + 8), (w, h / 2 + 8), (w, h), (60, h)])
        for x in range(80, int(w) - 80, 18):
            d.line([(x, h / 2 - 34), (x, h / 2 + 34)], w=0.8, smooth=False, taper=0.05)
        d.shape_ink([(w - 70, h / 2 - 20), (w - 44, h / 2 - 20), (w - 44, h / 2 + 20), (w - 70, h / 2 + 20)], w=1.8, smooth=False)
        d.shape_ink([(6, h / 2 - 7), (60, h / 2 - 7), (60, h / 2 + 7), (6, h / 2 + 7)], w=1.6, smooth=False)  # shaft
        brd = [(40, h - 60), (w - 40, h - 60), (w - 40, h - 30), (40, h - 30)]
        d.shape_ink(brd, w=1.6, smooth=False)
        for k in range(10):
            x = 50 + k * (w - 100) / 10
            d.line([(x, h - 60), (x + 10, h / 2 + 40)], w=1.0, color=BARN_RED if k % 3 == 0 else INK)
    # clear lid: glare strokes + double outline
    d.line([(30, h * 0.30), (w * 0.35, 22)], w=1.0, taper=0.5)
    d.line([(40, h * 0.42), (w * 0.48, 26)], w=0.8, taper=0.5)
    d.line(r + [r[0]], w=3.0, smooth=False, taper=0.01)
    d.line(inner + [inner[0]], w=1.0, smooth=False, taper=0.01)
    for y in (h * 0.25, h * 0.75):
        latch = [(w - 10, y - 16), (w + 0, y - 16), (w + 0, y + 16), (w - 10, y + 16)]
        d.shape_ink([(w - 12, y - 16), (w - 2, y - 16), (w - 2, y + 16), (w - 12, y + 16)], w=1.6, smooth=False)
        d.shape_ink([(2, y - 16), (12, y - 16), (12, y + 16), (2, y + 16)], w=1.6, smooth=False)
    return d.image()


# --------------------------------------------------------------------------- the four drive options (each ~320 x 360)
def drive_power_screw(scale=1.0, seed=71):
    d = Ink(320, 380, scale, seed)
    d.shape_ink([(60, 20), (260, 20), (260, 40), (60, 40)], w=2.2, smooth=False)
    rod = [(150, 40), (170, 40), (170, 320), (150, 320)]
    d.shape_ink(rod, w=2.0, smooth=False)
    for y in range(46, 318, 9):
        d.line([(150, y), (170, y + 6)], w=1.0, smooth=False, taper=0.1)
    nut = [(124, 150), (196, 150), (196, 196), (124, 196)]
    d.shape_ink(nut, w=2.4, smooth=False)
    d.hatch(nut, angle=0, spacing=3.4, w=0.7, smooth=False)
    door = [(30, 120), (124, 120), (124, 300), (30, 300)]
    d.shape_ink(door, w=2.4, smooth=False)
    d.hatch(door, angle=90, spacing=6, w=0.6, smooth=False, within=[(100, 110), (130, 110), (130, 310), (100, 310)])
    mot = [(130, 320), (190, 320), (190, 370), (130, 370)]
    d.shape_ink(mot, w=2.4, smooth=False)
    d.hatch(mot, angle=45, spacing=3.4, w=0.7, smooth=False, cross=True)
    return d.image()


def drive_rack_pinion(scale=1.0, seed=73):
    d = Ink(320, 380, scale, seed)
    rack = [(120, 20), (150, 20), (150, 360), (120, 360)]
    d.shape_ink(rack, w=2.2, smooth=False)
    for y in range(28, 352, 16):
        d.shape_ink([(150, y), (164, y + 3), (164, y + 9), (150, y + 12)], w=1.4, smooth=False)
    d.hatch(rack, angle=90, spacing=3.4, w=0.7, smooth=False)
    door = [(20, 60), (120, 60), (120, 260), (20, 260)]
    d.shape_ink(door, w=2.4, smooth=False)
    cx, cy, R = 212, 190, 46
    pts = []
    for k in range(48):
        a = k * 2 * math.pi / 48
        rr = R + (9 if (k // 2) % 2 == 0 else 0)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.shape_ink(pts, w=2.0, smooth=False)
    d.circle(cx, cy, 14, w=2.0)
    d.hatch(pts, angle=-40, spacing=3.6, w=0.7, smooth=False, within=_ell(cx + 20, cy + 20, 40, 40))
    return d.image()


def drive_worm(scale=1.0, seed=75):
    d = Ink(320, 380, scale, seed)
    cx, cy, R = 160, 150, 70
    pts = []
    for k in range(60):
        a = k * 2 * math.pi / 60
        rr = R + (8 if (k // 2) % 2 == 0 else 0)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.shape_ink(pts, w=2.0, smooth=False)
    drum = d.circle(cx, cy, 34, w=2.4)
    d.hatch(drum, angle=-40, spacing=3.2, w=0.7)
    worm = [(40, 236), (280, 236), (280, 280), (40, 280)]
    d.shape_ink(worm, w=2.4, smooth=False)
    for x in range(48, 278, 12):
        d.line([(x, 236), (x + 10, 280)], w=1.4, smooth=False, taper=0.1)
    mot = [(280, 226), (316, 226), (316, 290), (280, 290)]
    d.shape_ink(mot, w=2.2, smooth=False)
    d.hatch(mot, angle=45, spacing=3.4, w=0.7, smooth=False, cross=True)
    d.line([(160, 116), (160, 20)], w=2.0, smooth=False)
    d.shape_ink([(120, 4), (200, 4), (200, 24), (120, 24)], w=2.0, smooth=False)
    return d.image()


def drive_cable_loop(scale=1.0, seed=77):
    d = Ink(320, 380, scale, seed)
    door = [(20, 110), (130, 110), (130, 270), (20, 270)]
    d.shape_ink(door, w=2.4, smooth=False)
    d.hatch(door, angle=90, spacing=6, w=0.6, smooth=False, within=[(106, 100), (140, 100), (140, 280), (106, 280)])
    d.shape_ink([(126, 200), (196, 200), (196, 216), (126, 216)], w=1.8, smooth=False)
    top = (210, 46)
    bot = (210, 326)
    d.line([(186, 46), (186, 326)], w=2.0, smooth=False, taper=0.01)
    d.line([(234, 46), (234, 326)], w=2.0, smooth=False, taper=0.01)
    t = d.circle(*top, 24, w=2.4)
    d.circle(*top, 6, w=1.6)
    b = d.circle(*bot, 30, w=2.6)
    d.hatch(b, angle=-40, spacing=3.2, w=0.7)
    d.circle(*bot, 8, w=1.6)
    # loop arrows
    for (x, y, up) in ((186, 120, True), (234, 260, False)):
        s = -1 if up else 1
        d.line([(x - 10, y + 10 * s), (x, y), (x + 10, y + 10 * s)], w=2.4, smooth=False)
    mot = [(250, 300), (310, 300), (310, 352), (250, 352)]
    d.shape_ink(mot, w=2.2, smooth=False)
    d.hatch(mot, angle=45, spacing=3.4, w=0.7, smooth=False, cross=True)
    return d.image()
