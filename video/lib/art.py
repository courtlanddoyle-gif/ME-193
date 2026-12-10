"""Original engraving-style illustrations, drawn in code.

Each function returns a straight-alpha RGBA PIL image (ink + paper fills on a
transparent background) at the requested scale. Pieces that animate separately
(door, drum, pin, ...) are separate functions.
"""
import math

import numpy as np

from .ink import Ink, INK, PAPER, BARN_RED

WOOD = (0xF3 / 255, 0xE6 / 255, 0xD3 / 255)  # very light, still within the cream family


# --------------------------------------------------------------------------- hen
def hen(scale=1.0, seed=3, facing=1):
    d = Ink(420, 380, scale, seed)
    c = d.ctx
    if facing < 0:
        c.translate(420, 0)
        c.scale(-1, 1)
    # tail (behind body): layered curved feathers
    feathers = [((150, 168), (96, 120), (70, 60), 22), ((140, 178), (84, 140), (52, 92), 20),
                ((156, 160), (118, 104), (104, 48), 20), ((132, 192), (80, 166), (44, 132), 18),
                ((162, 156), (140, 98), (138, 56), 16)]
    for (a, m, tip, wd) in feathers:
        ax, ay = a; mx, my = m; tx, ty = tip
        dx, dy = tx - ax, ty - ay
        L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
        f = [(ax + nx * wd * 0.5, ay + ny * wd * 0.5), (mx + nx * wd * 0.55, my + ny * wd * 0.55),
             (tx + nx * 3, ty + ny * 3), (tx - dx / L * 6, ty - dy / L * 6),
             (tx - nx * 3, ty - ny * 3), (mx - nx * wd * 0.5, my - ny * wd * 0.5), (ax - nx * wd * 0.5, ay - ny * wd * 0.5)]
        poly = d.shape_ink(f, w=2.0)
        d.line([a, m, tip], w=1.0, taper=0.4)
        d.hatch(f, angle=math.degrees(math.atan2(dy, dx)) + 35, spacing=3.6, w=0.75,
                within=[(ax - nx * 30, ay - ny * 30), (tx - nx * 30, ty - ny * 30), (tx, ty), (ax, ay)])
    # legs (behind body)
    for x0, x1 in ((200, 196), (238, 244)):
        d.line([(x0, 268), (x0 - 2, 300), (x1, 330)], w=5.5, taper=0.05)
        d.line([(x1, 330), (x1 - 26, 342)], w=2.6, taper=0.4)
        d.line([(x1, 330), (x1 + 4, 346)], w=2.6, taper=0.4)
        d.line([(x1, 330), (x1 + 26, 340)], w=2.6, taper=0.4)
        for k in range(4):
            y = 292 + k * 9
            d.line([(x0 - 6, y), (x0 + 3, y + 2)], w=0.9, taper=0.3)
    # body
    body = [(300, 160), (316, 205), (300, 248), (262, 276), (210, 286), (160, 272), (124, 240),
            (112, 205), (130, 168), (172, 148), (222, 146), (252, 126)]
    d.shape_ink(body, w=3.0)
    # belly shading
    d.hatch(body, angle=-30, spacing=4.0, w=0.95,
            within=[(110, 238), (320, 230), (320, 300), (110, 300)])
    d.hatch(body, angle=30, spacing=5.0, w=0.8,
            within=[(110, 262), (300, 255), (300, 300), (110, 300)])
    # breast scallops
    for r, (y, x0, x1) in enumerate([(178, 262, 300), (196, 255, 304), (214, 248, 302), (232, 240, 292)]):
        d.scallops(x0, y, x1, y + 4, 4, 5.5, w=1.1)
    # wing
    wing = [(165, 185), (215, 172), (262, 188), (262, 214), (232, 238), (190, 240), (150, 228), (142, 205)]
    d.shape_ink(wing, w=2.4)
    for k in range(6):
        y = 205 + k * 6
        d.line([(160 + k * 3, y), (205, y - 2 + k), (250 - k * 6, y - 6 + k * 2)], w=1.0, taper=0.35)
    for k in range(3):
        d.scallops(185, 186 + k * 8, 245, 190 + k * 8, 5, 4.5, w=0.9)
    d.hatch(wing, angle=-20, spacing=3.6, w=0.8, within=[(140, 222), (270, 214), (270, 250), (140, 250)])
    # neck + head
    neck = [(252, 126), (262, 92), (282, 66), (308, 62), (326, 78), (322, 104), (312, 130), (300, 160), (276, 162)]
    d.shape_ink(neck, w=2.8)
    d.strokes_along([(262, 104), (272, 130), (290, 150)], 9, 16, angle_off=0.9, w=1.0, side=-1)
    d.strokes_along([(312, 112), (306, 136), (300, 154)], 6, 12, angle_off=-0.8, w=1.0, side=1)
    # comb (dark, cross-hatched)
    comb = [(272, 72), (276, 52), (286, 58), (292, 42), (300, 54), (310, 44), (314, 60), (322, 58), (318, 74)]
    d.shape_ink(comb, w=2.2)
    d.hatch(comb, angle=50, spacing=2.6, w=0.8, cross=True)
    # beak
    d.shape_ink([(322, 80), (346, 88), (322, 94)], w=2.0, smooth=False)
    d.line([(324, 87), (340, 88)], w=0.9)
    # wattle
    wat = [(318, 96), (326, 100), (326, 116), (318, 122), (311, 110)]
    d.shape_ink(wat, w=1.8)
    d.hatch(wat, angle=40, spacing=2.4, w=0.7, cross=True)
    # eye
    d.circle(305, 79, 5.2, w=1.6)
    d.dot(306, 79, 2.6)
    d.arc(305, 79, 9, 3.6, 5.6, w=1.0)
    return d.image()


# --------------------------------------------------------------------------- chick
def chick(scale=1.0, seed=5, facing=1, pecking=False):
    d = Ink(220, 200, scale, seed)
    c = d.ctx
    if facing < 0:
        c.translate(220, 0)
        c.scale(-1, 1)
    for x in (92, 120):
        d.line([(x, 150), (x - 2, 176)], w=3.2, taper=0.05)
        d.line([(x - 2, 176), (x - 16, 184)], w=1.8)
        d.line([(x - 2, 176), (x + 2, 187)], w=1.8)
        d.line([(x - 2, 176), (x + 14, 183)], w=1.8)
    body = [(60, 110), (78, 78), (118, 70), (152, 88), (160, 120), (140, 152), (100, 160), (66, 142)]
    d.fill(body)
    d.line(body, w=2.2, closed=True, wobble=0.6)
    d.strokes_along([(64, 140), (96, 160), (140, 152)], 14, 6, w=0.9, side=-1)
    d.hatch(body, angle=-35, spacing=3.6, w=0.8, within=[(50, 125), (170, 120), (170, 170), (50, 170)])
    hx, hy = (150, 70) if not pecking else (160, 104)
    head = [(hx + 28 * math.cos(a), hy + 26 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
    d.fill(head)
    d.line(head, w=2.2, closed=True, wobble=0.5)
    d.strokes_along([(hx - 20, hy - 18), (hx, hy - 27), (hx + 18, hy - 20)], 6, 5, w=0.9, side=-1)
    bx = hx + 26
    d.shape_ink([(bx, hy - 2), (bx + 14, hy + 4), (bx, hy + 9)], w=1.6, smooth=False)
    d.dot(hx + 10, hy - 4, 3.0)
    wing = [(84, 104), (118, 98), (132, 118), (110, 134), (84, 126)]
    d.line(wing, w=1.4, closed=True)
    d.strokes_along([(90, 124), (112, 132)], 4, 6, w=0.8, side=-1)
    return d.image()


# --------------------------------------------------------------------------- coop
def coop_body(scale=1.0, seed=7, door_open=None):
    """Coop walls, legs and ramp. door_open: 0 closed .. 1 open (door raised)."""
    d = Ink(560, 420, scale, seed)
    # legs
    for x in (78, 452):
        d.shape_ink([(x, 300), (x + 22, 300), (x + 22, 392), (x, 392)], w=2.2, smooth=False)
        d.hatch([(x + 12, 300), (x + 22, 300), (x + 22, 392), (x + 12, 392)], angle=90, spacing=3, w=0.8, smooth=False)
    # walls
    wall = [(60, 40), (500, 40), (500, 310), (60, 310)]
    d.fill(wall, WOOD, smooth=False)
    for k in range(1, 12):
        y = 40 + k * 22.5
        d.line([(62, y), (498, y)], w=1.2, smooth=False, taper=0.03)
    rng = d.rng
    for k in range(12):
        y = 40 + k * 22.5
        for _ in range(3):
            x = rng.uniform(80, 470)
            d.line([(x, y + 7), (x + rng.uniform(20, 45), y + 8 + rng.uniform(-1, 1))], w=0.7, taper=0.5)
    # shade the lower part of wall and under the eaves
    d.hatch(wall, angle=90, spacing=4.5, w=0.7, within=[(55, 35), (505, 35), (505, 62), (55, 62)], smooth=False)
    d.hatch(wall, angle=-55, spacing=5.5, w=0.7, within=[(55, 280), (505, 280), (505, 315), (55, 315)], smooth=False)
    d.line(wall + [wall[0]], w=3.0, smooth=False, taper=0.01)
    # corner trim
    for x in (60, 482):
        d.shape_ink([(x, 40), (x + 18, 40), (x + 18, 310), (x, 310)], w=2.0, smooth=False)
    # window
    win = [(360, 110), (440, 110), (440, 190), (360, 190)]
    d.fill(win, INK, smooth=False)
    d.shape_ink([(352, 102), (448, 102), (448, 110), (352, 110)], w=1.6, smooth=False)
    d.shape_ink([(352, 190), (448, 190), (448, 198), (352, 198)], w=1.6, smooth=False)
    d.line([(400, 110), (400, 190)], w=4, smooth=False, color=WOOD)
    d.line([(360, 150), (440, 150)], w=4, smooth=False, color=WOOD)
    # door opening (dark interior)
    op = [(170, 160), (270, 160), (270, 310), (170, 310)]
    d.fill(op, INK, smooth=False)
    # guides
    for x in (160, 270):
        d.shape_ink([(x, 70), (x + 10, 70), (x + 10, 312), (x, 312)], w=1.6, smooth=False)
    if door_open is None:
        _ramp_and_ground(d, rng)
        return d.image()
    # sliding door
    lift = 140 * door_open
    dy0 = 160 - lift
    door = [(172, dy0), (268, dy0), (268, dy0 + 150), (172, dy0 + 150)]
    d.fill(door, WOOD, smooth=False)
    for k in range(1, 5):
        d.line([(174, dy0 + k * 30), (266, dy0 + k * 30)], w=1.0, smooth=False, taper=0.05)
    d.line(door + [door[0]], w=2.4, smooth=False, taper=0.01)
    d.line([(214, dy0 + 140), (226, dy0 + 140)], w=3, smooth=False)
    _ramp_and_ground(d, rng)
    return d.image()


def _ramp_and_ground(d, rng):
    ramp = [(170, 312), (270, 312), (330, 400), (230, 400)]
    d.shape_ink(ramp, w=2.4, smooth=False)
    for k in range(1, 5):
        t = k / 5
        x0 = 170 + (230 - 170) * t
        y0 = 312 + 88 * t
        d.line([(x0 + 2, y0), (x0 + 98, y0)], w=3.0, smooth=False)
    d.hatch(ramp, angle=-35, spacing=4, w=0.7, smooth=False, within=[(160, 360), (340, 360), (340, 410), (160, 410)])
    # ground tufts
    for x in (40, 120, 360, 520):
        for k in range(5):
            d.line([(x + k * 4, 404), (x + k * 4 + rng.uniform(-6, 6), 404 - rng.uniform(8, 18))], w=1.1, taper=0.6)
    d.line([(20, 404), (540, 406)], w=1.6, taper=0.2)


def coop_door(scale=1.0, seed=9):
    """The coop's sliding door on its own (design units match coop_body: 96 x 150)."""
    d = Ink(100, 154, scale, seed)
    door = [(2, 2), (98, 2), (98, 152), (2, 152)]
    d.fill(door, WOOD, smooth=False)
    for k in range(1, 5):
        d.line([(4, 2 + k * 30), (96, 2 + k * 30)], w=1.0, smooth=False, taper=0.05)
    d.line(door + [door[0]], w=2.4, smooth=False, taper=0.01)
    d.line([(44, 142), (56, 142)], w=3, smooth=False)
    return d.image()


def coop_roof(scale=1.0, seed=8):
    d = Ink(600, 220, scale, seed)
    roof = [(20, 200), (300, 20), (580, 200)]
    d.fill(roof, WOOD, smooth=False)
    # shingle rows
    for r in range(1, 9):
        y = 20 + r * 21
        half = (y - 20) / 180 * 280
        d.line([(300 - half, y), (300 + half, y)], w=1.1, smooth=False, taper=0.03)
        n = int(half * 2 / 26)
        for k in range(n):
            x = 300 - half + (k + 0.5 + (r % 2) * 0.5) * (2 * half / (n + 0.5))
            d.line([(x, y - 20), (x, y)], w=0.9, smooth=False, taper=0.2)
    # shadow on right slope
    d.hatch(roof, angle=65, spacing=4.2, w=0.75, smooth=False, within=[(300, 0), (600, 0), (600, 220), (300, 220)])
    d.line(roof, w=3.2, smooth=False, taper=0.02)
    d.line([(20, 200), (580, 200)], w=2.6, smooth=False, taper=0.02)
    # fascia board
    d.shape_ink([(14, 200), (586, 200), (586, 214), (14, 214)], w=2.0, smooth=False)
    d.hatch([(14, 200), (586, 200), (586, 214), (14, 214)], angle=90, spacing=3, w=0.7, smooth=False)
    # ridge cap
    d.shape_ink([(288, 14), (312, 14), (312, 30), (288, 30)], w=1.8, smooth=False)
    return d.image()


# --------------------------------------------------------------------------- phone
def phone_frame(screen_w, screen_h, scale=1.0, seed=11):
    """Phone body around a screen hole of screen_w x screen_h (design units).
    Returns (image, (screen_x, screen_y)) where the screen origin is in design units."""
    bez, top, bot = 26, 78, 70
    W, H = screen_w + 2 * bez + 20, screen_h + top + bot + 20
    d = Ink(W, H, scale, seed)
    x0, y0 = 10, 10
    x1, y1 = W - 10, H - 10
    r = 46
    body = []
    for (cx, cy, a0) in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for a in np.linspace(a0, a0 + 90, 6):
            body.append((cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))))
    d.fill(body, PAPER, smooth=False)
    # side shading
    d.hatch(body, angle=80, spacing=3.8, w=0.9, smooth=False, within=[(x1 - 24, y0), (x1 + 5, y0), (x1 + 5, y1), (x1 - 24, y1)])
    d.hatch(body, angle=10, spacing=4.2, w=0.9, smooth=False, within=[(x0, y1 - 22), (x1, y1 - 22), (x1, y1 + 5), (x0, y1 + 5)])
    d.line(body + [body[0]], w=3.4, smooth=False, taper=0.01)
    inner = [(x0 + 12, y0 + 12), (x1 - 12, y0 + 12), (x1 - 12, y1 - 12), (x0 + 12, y1 - 12)]
    d.line(inner + [inner[0]], w=1.2, smooth=False, taper=0.01)
    sx, sy = x0 + bez + 10 - 10, y0 + top
    sx = (W - screen_w) / 2
    scr = [(sx - 3, sy - 3), (sx + screen_w + 3, sy - 3), (sx + screen_w + 3, sy + screen_h + 3), (sx - 3, sy + screen_h + 3)]
    d.fill(scr, INK, smooth=False)
    # speaker + camera
    d.shape_ink([(W / 2 - 40, y0 + 36), (W / 2 + 40, y0 + 36), (W / 2 + 40, y0 + 46), (W / 2 - 40, y0 + 46)], w=1.6)
    d.circle(W / 2 + 64, y0 + 41, 6, w=1.4)
    # home button
    d.circle(W / 2, y1 - bot / 2 + 2, 20, w=2.0)
    d.circle(W / 2, y1 - bot / 2 + 2, 12, w=1.0, fill=None)
    # side button
    d.shape_ink([(x1 - 2, y0 + 170), (x1 + 6, y0 + 170), (x1 + 6, y0 + 240), (x1 - 2, y0 + 240)], w=1.6, smooth=False)
    return d.image(), (sx, sy), (W, H)


# --------------------------------------------------------------------------- manicule
def pointing_hand(scale=1.0, seed=13):
    """Vintage pointing hand (manicule) pointing left; fingertip at about (18, 62)."""
    d = Ink(420, 200, scale, seed)
    # cuff + sleeve
    sleeve = [(330, 40), (420, 30), (420, 170), (330, 160)]
    d.shape_ink(sleeve, w=2.4, smooth=False)
    d.hatch(sleeve, angle=70, spacing=4, w=0.9, smooth=False, cross=True)
    cuff = [(300, 34), (340, 30), (346, 166), (304, 164)]
    d.shape_ink(cuff, w=2.4, smooth=False)
    for k in range(4):
        x = 308 + k * 9
        d.line([(x, 36), (x + 2, 162)], w=1.0, smooth=False, taper=0.2)
    # back of the hand
    hand = [(302, 46), (250, 40), (196, 44), (150, 48), (120, 50), (60, 50), (24, 54), (14, 64), (22, 76),
            (60, 80), (120, 82), (132, 92), (128, 108), (134, 124), (130, 140), (150, 156), (210, 160), (260, 158), (304, 150)]
    d.shape_ink(hand, w=2.8)
    # curled fingers (three knuckle bumps)
    for k, y in enumerate((92, 113, 135)):
        f = [(150, y - 8), (128, y - 6), (122, y + 4), (130, y + 13), (170, y + 12)]
        d.line(f, w=2.0, taper=0.3)
    # thumb along top
    thumb = [(250, 44), (210, 30), (168, 30), (150, 38), (160, 50), (200, 54), (240, 60)]
    d.shape_ink(thumb, w=2.2)
    d.line([(158, 40), (168, 44)], w=1.0)
    # nail on index finger
    d.line([(24, 58), (40, 56), (44, 66), (28, 70)], w=1.1, taper=0.2)
    # knuckle creases
    for x in (100, 92):
        d.line([(x, 54), (x - 3, 66), (x, 77)], w=0.9, taper=0.4)
    # shading on underside
    d.hatch(hand, angle=-25, spacing=3.6, w=0.85, within=[(110, 120), (310, 110), (310, 170), (110, 170)])
    d.hatch(hand, angle=-15, spacing=3.4, w=0.8, within=[(10, 70), (130, 70), (130, 86), (10, 86)])
    return d.image()


# --------------------------------------------------------------------------- pitchfork
def pitchfork(scale=1.0, seed=17):
    d = Ink(150, 900, scale, seed)
    # handle
    h = [(66, 210), (84, 210), (88, 890), (62, 890)]
    d.shape_ink(h, w=2.2, smooth=False)
    for k in range(10):
        y = 240 + k * 64
        d.line([(70, y), (72, y + 40)], w=0.8, taper=0.5)
    d.hatch(h, angle=88, spacing=3.2, w=0.7, smooth=False, within=[(78, 200), (95, 200), (95, 900), (78, 900)])
    # ferrule
    fer = [(60, 170), (90, 170), (86, 214), (64, 214)]
    d.shape_ink(fer, w=2.0, smooth=False)
    d.hatch(fer, angle=90, spacing=3, w=0.8, smooth=False)
    # crosspiece + tines
    d.line([(22, 172), (40, 160), (75, 154), (110, 160), (128, 172)], w=7, taper=0.1)
    for x0, x1 in ((26, 14), (58, 54), (92, 98), (124, 138)):
        d.line([(x0, 168), (x0 + (x1 - x0) * 0.4, 90), (x1, 14)], w=8, taper=0.7, minw=0.12)
        d.line([(x0 + 2, 160), (x0 + (x1 - x0) * 0.4 + 2, 90)], w=1.2, color=(0.98, 0.96, 0.93))
    return d.image()


# --------------------------------------------------------------------------- rooster (corner peeker)
def rooster_peek(scale=1.0, seed=19):
    """Rooster head and neck rising from the bottom edge, facing left."""
    d = Ink(420, 620, scale, seed)
    neck = [(40, 620), (60, 540), (110, 470), (150, 400), (162, 300), (156, 210), (168, 150), (215, 112),
            (262, 128), (276, 190), (284, 270), (310, 360), (370, 440), (420, 500), (420, 620)]
    d.shape_ink(neck, w=3.0)
    rng = d.rng
    # hackles: long pointed strokes flowing down
    for k in range(34):
        t = k / 33
        x = 168 + t * 104 + rng.uniform(-5, 5)
        y = 190 + rng.uniform(-10, 30) + t * 30
        L = rng.uniform(150, 250)
        bend = rng.uniform(10, 40)
        d.line([(x, y), (x + bend * 0.3, y + L * 0.5), (x + bend, y + L)], w=1.5, taper=0.5, minw=0.1)
    # breast feathers: scallop rows
    for r in range(6):
        y = 470 + r * 26
        d.scallops(90 - r * 8, y, 300 + r * 14, y + 20, 9 + r, 9, w=1.1)
    d.hatch(neck, angle=70, spacing=4.2, w=0.8, within=[(30, 500), (160, 430), (190, 620), (30, 620)])
    d.hatch(neck, angle=-60, spacing=5, w=0.7, within=[(300, 380), (430, 420), (430, 620), (330, 620)])
    # head
    head = [(160, 150), (176, 112), (214, 96), (250, 104), (266, 136), (258, 170), (226, 186), (186, 184)]
    d.shape_ink(head, w=2.8)
    # comb
    comb = [(176, 112), (168, 80), (186, 86), (190, 52), (208, 74), (222, 40), (236, 72), (256, 50), (258, 84),
            (276, 76), (266, 108), (250, 104), (214, 96)]
    d.shape_ink(comb, w=2.4)
    d.hatch(comb, angle=60, spacing=2.8, w=0.8)
    # beak (left)
    d.shape_ink([(168, 128), (128, 142), (166, 150)], w=2.2, smooth=False)
    d.line([(166, 140), (140, 142)], w=1.0)
    # wattles
    w1 = [(170, 160), (186, 172), (190, 214), (176, 236), (160, 222), (158, 186)]
    d.shape_ink(w1, w=2.2)
    d.hatch(w1, angle=40, spacing=2.6, w=0.75, cross=True)
    # ear lobe + eye
    d.shape_ink([(228, 150), (244, 146), (248, 164), (232, 170)], w=1.6)
    d.circle(196, 128, 7, w=1.8)
    d.dot(195, 128, 3.6)
    d.arc(196, 128, 12, 3.4, 5.9, w=1.0)
    return d.image()
