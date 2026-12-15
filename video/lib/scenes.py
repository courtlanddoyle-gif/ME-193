"""Scene layouts and stop-motion animation.

All illustration motion is evaluated at 10 fps steps (pose held 3 frames at 30 fps).
Art is drawn on its own transparent layer, so every frame can be checked to make sure
no art touches visible text. Text is drawn last from pre-rendered, fixed-position
images. Footage plays at 30 fps (real speed) inside a fixed-tilt photo print.
"""
import json
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw

from . import art, art2
from .look import (BROWN, FPS, H, W, Cutout, TextBlock, VideoPrint, bands, page, paste, print_frame)
from .timeline import ROOT

STEP_HZ = 10
TEXT_CLEAR = 6  # px of clear space kept around text


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def lin(u):
    return min(max(u, 0.0), 1.0)


def kf(t, keys, fn=ease):
    """Piecewise interpolation of (time, value) keys; value may be a tuple."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys[:-1], keys[1:]):
        if t <= t1:
            u = fn((t - t0) / max(t1 - t0, 1e-6))
            if isinstance(v0, tuple):
                return tuple(a + (b - a) * u for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * u
    return keys[-1][1]


class Footage:
    """Decoded clip frames (auto-rotated by ffmpeg), at a given display height."""

    def __init__(self, path, height):
        path = os.path.join(ROOT, path)
        probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                "stream=width,height:stream_side_data=rotation", "-of", "json", path],
                               capture_output=True, text=True).stdout
        st = json.loads(probe)["streams"][0]
        w, h = st["width"], st["height"]
        rot = 0
        for sd in st.get("side_data_list", []):
            rot = int(sd.get("rotation", 0))
        if abs(rot) in (90, 270):
            w, h = h, w
        self.src_w, self.src_h = w, h
        self.h = height
        self.w = int(round(height * w / h))
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={self.w}:{self.h}:flags=lanczos",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        n = len(raw) // (self.w * self.h * 3)
        self.frames = np.frombuffer(raw, np.uint8)[: n * self.w * self.h * 3].reshape(n, self.h, self.w, 3)

    def __len__(self):
        return len(self.frames)

    def frame(self, i):
        i = min(max(i, 0), len(self.frames) - 1)
        return Image.fromarray(self.frames[i])


class Scene:
    def __init__(self, timing, lite=False):
        self.tm = timing
        self.cfg = timing.cfg
        self.dur = timing.duration
        self.nframes = int(round(self.dur * FPS))
        self.fade = timing.fade
        self.lite = lite
        self.sfx = []          # times (s) of paper-rustle sound effects
        self.violations = []   # (frame, text) where art touched visible text
        self.texts = []
        for el, t in zip(self.cfg.get("text", []), timing.text_times):
            kind = el.get("kind", "body")
            tb = TextBlock(el["lines"], kind=("body" if kind == "label" else kind), size=el.get("size"),
                           x=el["x"], y=el["y"], align=el.get("align", "left"),
                           bullet=(kind == "body" and el.get("bullet", True)))
            self.texts.append((tb, t))
        self._art_step = None
        self._art = None
        self.setup()

    # hooks
    def setup(self):
        pass

    def draw_art(self, f, ts, step):
        pass

    def draw_media(self, f, t):
        pass

    def cue(self, phrase):
        return self.tm.cue_time(phrase)

    def render(self, fi, check=False):
        t = fi / FPS
        step = int(t * STEP_HZ + 1e-6)
        ts = step / STEP_HZ
        if step != self._art_step:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            self.draw_art(layer, ts, step)
            self._art, self._art_step = layer, step
        layer = self._art
        if self.has_media():
            layer = layer.copy()
            self.draw_media(layer, t)
        f = page()
        f.alpha_composite(layer)
        visible = []
        for tb, t0 in self.texts:
            if t >= t0:
                op = min(1.0, (t - t0) / self.fade) if self.fade > 0 else 1.0
                tb.draw(f, op)
                visible.append(tb)
        if check:
            a = np.asarray(layer.getchannel("A"))
            for tb in visible:
                x0, y0, x1, y1 = tb.box
                x0, y0 = max(x0 - TEXT_CLEAR, 0), max(y0 - TEXT_CLEAR, 0)
                x1, y1 = min(x1 + TEXT_CLEAR, W), min(y1 + TEXT_CLEAR, H)
                if a[y0:y1, x0:x1].max(initial=0) > 10:
                    self.violations.append((fi, tb.lines[0]))
        bands(f)
        return f

    def has_media(self):
        return False

    def text_boxes(self):
        return [(tb.box, t0, tb.words, tb.lines) for tb, t0 in self.texts]


# =========================================================================== shared pieces
class Coop:
    """Coop made of separate paper pieces: body, roof and a sliding door."""
    DOOR = (172, 160)   # door top-left in body design units when closed
    LIFT = 140

    def __init__(self, scale, seed):
        self.s = scale
        self.body = Cutout(art.coop_body(scale), seed=seed)
        self.roof = Cutout(art.coop_roof(scale), seed=seed + 1)
        self.door = Cutout(art.coop_door(scale), seed=seed + 2)

    def draw(self, f, x, y, step, door_open=1.0, roof_y=None, body_y=None, door_vis=True):
        s = self.s
        by = y if body_y is None else body_y
        self.body.draw(f, x, by, step)
        if door_vis:
            self.door.draw(f, x + self.DOOR[0] * s, by + (self.DOOR[1] - self.LIFT * door_open) * s, step)
        ry = (y - 220 * s) if roof_y is None else roof_y
        self.roof.draw(f, x - 20 * s, ry, step)

    def ramp_point(self, x, y):
        return x + 220 * self.s, y + 312 * self.s


class Mechanism:
    """Our prototype as paper pieces: plywood wall, door on drawer slides, cable loop over a
    top pulley and around a drum, and the two clear boxes. Design units: 900 x 940."""
    DOOR_X, DOOR_W, DOOR_H = 70, 420, 400
    CLOSED_Y, OPEN_Y = 480, 110
    PULLEY = (568, 80)
    DRUM = (568, 810)
    R = 30
    N_DRUM = 12

    def __init__(self, x, y, s, seed=900, pin=True):
        self.x, self.y, self.s = x, y, s
        panel = art2.plywood_panel(900, 940, s, seed)
        rail = art2.rail(820, s)
        pim = panel.copy()
        for rx in (self.DOOR_X - 26, self.DOOR_X + self.DOOR_W + 2):
            pim.alpha_composite(rail, (int(rx * s), int(100 * s)))
        self.panel = Cutout(pim, seed=seed)
        self.door = Cutout(art2.door_panel(self.DOOR_W, self.DOOR_H, s), seed=seed + 1)
        self.pulley = Cutout(art2.wheel(self.R, s, spokes=3), seed=seed + 2)
        self.drums = [Cutout(art2.wheel(self.R + 4, s, spokes=4, angle=k * (math.pi / 2) / self.N_DRUM, flange=True),
                             seed=seed + 3) for k in range(self.N_DRUM)]
        self.bat = Cutout(art2.clear_box(240, 230, s, content="battery"), seed=seed + 4)
        self.ele = Cutout(art2.clear_box(260, 220, s, content="motor"), seed=seed + 5)
        self.pin = Cutout(art2.cotter_pin(s * 0.9), seed=seed + 6) if pin else None

    def P(self, px, py):
        return self.x + px * self.s, self.y + py * self.s

    def door_top(self, lift):
        return self.CLOSED_Y + (self.OPEN_Y - self.CLOSED_Y) * lift

    def bracket(self, lift):
        return self.DOOR_X + self.DOOR_W + 48, self.door_top(lift) + self.DOOR_H * 0.62

    def draw(self, f, step, lift=0.0, cable_lift=None, arrows=0, pin_offset=None, show_pin=True):
        """lift: door position 0 (closed) .. 1 (open). cable_lift: cable position (defaults to door).
        arrows: +1 door going up, -1 going down, 0 none."""
        s = self.s
        cl = lift if cable_lift is None else cable_lift
        self.panel.draw(f, *self.P(0, 0), step)
        self.bat.draw(f, *self.P(640, 110), step)
        self.ele.draw(f, *self.P(626, 700), step)
        # cable loop (ink on the page)
        d = ImageDraw.Draw(f)
        lx, rx = self.PULLEY[0] - self.R, self.PULLEY[0] + self.R
        top, bot = self.PULLEY[1], self.DRUM[1]
        w = max(2, int(round(3.2 * s)))
        for xx in (lx, rx):
            d.line([self.P(xx, top), self.P(xx, bot)], fill=BROWN + (255,), width=w)
        if arrows:
            for xx, sgn in ((lx, -arrows), (rx, arrows)):
                for yy in (top + 160, (top + bot) / 2 + 120):
                    ax, ay = self.P(xx, yy)
                    h = 16 * s * sgn
                    d.line([(ax - 14 * s, ay - h), (ax, ay), (ax + 14 * s, ay - h)], fill=BROWN + (255,), width=w + 1)
        self.pulley.draw(f, *self.P(self.PULLEY[0] - self.R - 10, self.PULLEY[1] - self.R - 10), step)
        ang = cl * (self.CLOSED_Y - self.OPEN_Y) / self.R  # radians the drum has turned
        k = int(round((ang % (math.pi / 2)) / (math.pi / 2) * self.N_DRUM)) % self.N_DRUM
        self.drums[k].draw(f, *self.P(self.DRUM[0] - self.R - 14, self.DRUM[1] - self.R - 14), step)
        self.door.draw(f, *self.P(self.DOOR_X, self.door_top(lift)), step)
        if self.pin is not None and show_pin:
            bx, by = self.bracket(cl)
            ox = 0 if pin_offset is None else pin_offset
            self.pin.draw(f, *self.P(bx - 120 + ox, by - 20), step)


# =========================================================================== 1: title
class S01(Scene):
    def setup(self):
        self.coop = Coop(1.1, 101)
        self.hen = Cutout(art.hen(0.85, facing=-1), seed=104)
        self.chick = Cutout(art.chick(0.9), seed=105)
        self.chick2 = Cutout(art.chick(0.8, facing=1, pecking=True, seed=9), seed=106)
        self.sfx = [0.1, 0.6, 1.4, 2.3, 2.7]

    def draw_art(self, f, t, s):
        bx, by = 1250, 500
        body_y = kf(t, [(0.0, 1150.0), (0.9, by)])
        roof_y = kf(t, [(0.5, -320.0), (1.4, by - 220 * 1.1)])
        self.coop.draw(f, bx, by, s, door_open=1.0, roof_y=roof_y, body_y=body_y)
        hx = kf(t, [(1.3, 1960.0), (3.0, 1500.0)])
        bob = 6 * math.sin(s * 1.7) if 1.3 < t < 3.0 else 0
        self.hen.draw(f, hx, 720 + bob, s, rot=(3 if (s % 2 and t < 3.0) else 0))
        cx = kf(t, [(2.2, -260.0), (3.4, 150.0)])
        self.chick.draw(f, cx, 830 - (12 if (s % 3 == 0 and t < 3.4) else 0), s)
        cx2 = kf(t, [(2.6, -260.0), (3.8, 360.0)])
        self.chick2.draw(f, cx2, 845, s)


# =========================================================================== 2: the problem
class S02(Scene):
    def setup(self):
        self.coop = Coop(1.0, 201)
        self.moon = Cutout(art2.moon(0.9), seed=204)
        self.rac = [Cutout(art2.raccoon(0.95, stride=k), seed=205 + k) for k in range(2)]
        self.fox = [Cutout(art2.fox(0.8, facing=1), seed=207)]
        self.icons = [(Cutout(art2.snowflake(1.0), seed=210), self.cue("ice jams"), 150),
                      (Cutout(art2.ant(1.0), seed=211), self.cue("insects"), 350),
                      (Cutout(art2.battery_dead(1.0), seed=212), self.cue("batteries die"), 550)]
        self.t_fox = self.cue("foxes")
        self.sfx = [0.3, self.t_fox] + [t for _, t, _ in self.icons]

    def draw_art(self, f, t, s):
        mx = 1610
        my = kf(t, [(0.0, 520.0), (5.0, 50.0)], fn=lin)
        self.moon.draw(f, mx, my, s)
        self.coop.draw(f, 1250, 560, s, door_open=1.0)
        rx = kf(t, [(0.2, -470.0), (6.5, 800.0)], fn=lin)
        moving = t < 6.5
        self.rac[(s // 2) % 2 if moving else 0].draw(f, rx, 770, s)
        fx = kf(t, [(self.t_fox + 1.5, -420.0), (self.t_fox + 6.5, 120.0)], fn=lin)
        self.fox[0].draw(f, fx, 800, s, rot=(2 if (s % 2 and fx < 120) else 0))
        for cut, t0, x in self.icons:
            if t >= t0:
                dy = -14 if t < t0 + 0.1 else 0
                cut.draw(f, x, 540 + dy, s)


# =========================================================================== 3: our solution
class S03(Scene):
    def setup(self):
        ph = Image.open(os.path.join(ROOT, "assets/prototype_photo.png"))
        self.photo = print_frame(ph, 860, tilt=2.2)
        self.rooster = Cutout(art.rooster_peek(0.72), seed=301)
        self.sfx = [0.05, 0.5]

    def draw_art(self, f, t, s):
        self.rooster.draw(f, 650, 640, s)
        dy = kf(t, [(0.0, -40.0), (0.3, 0.0)])
        paste(f, self.photo, 1340 - self.photo.width / 2, 545 - self.photo.height / 2 + dy)


# =========================================================================== 4: how it works
class S04(Scene):
    def setup(self):
        self.m = Mechanism(880, 72, 0.95, seed=400)
        self.t_cable = self.cue("stainless")
        t0 = self.t_cable + 0.6
        self.keys = [(0.0, 0.0), (t0, 0.0), (t0 + 2.6, 1.0), (t0 + 3.6, 1.0), (t0 + 6.2, 0.0), (self.dur, 0.0)]
        self.sfx = [0.1]

    def draw_art(self, f, t, s):
        lift = kf(t, self.keys, fn=lin)
        prev = kf(max(t - 0.1, 0), self.keys, fn=lin)
        arrows = 1 if lift > prev + 1e-4 else (-1 if lift < prev - 1e-4 else 0)
        self.m.draw(f, s, lift=lift, arrows=arrows)


# =========================================================================== footage scenes (5, 7)
class FootageScene(Scene):
    PRINT_H = 900
    TILT = -2.0
    CENTER = (520, 540)

    def setup(self):
        fc = self.cfg["footage"]
        self.clip = Footage(fc["file"], self.PRINT_H) if not self.lite else None
        self.vp = None
        self.decor()

    def has_media(self):
        return self.clip is not None

    def decor(self):
        pass

    def clip_frame_index(self, t):
        fc = self.cfg["footage"]
        return int(math.floor((t - fc["start"]) * FPS + 1e-6))

    def draw_media(self, f, t):
        if self.vp is None:
            self.vp = VideoPrint(self.clip.w, self.clip.h, self.PRINT_H, tilt=self.TILT)
        im = self.vp.render(self.clip.frame(self.clip_frame_index(t)))
        paste(f, im, self.CENTER[0] - im.width / 2, self.CENTER[1] - im.height / 2)


class S05(FootageScene):
    def decor(self):
        self.fork = Cutout(art.pitchfork(0.95), seed=501)
        self.chick = Cutout(art.chick(1.0, facing=-1), seed=502)

    def draw_art(self, f, t, s):
        self.fork.draw(f, 1730, 150, s, rot=-6)
        self.chick.draw(f, 1380, 820, s)


class S07(FootageScene):
    TILT = 2.0

    def decor(self):
        self.drops = [Cutout(art2.raindrop(1.1, seed=700 + k), seed=700 + k) for k in range(5)]
        self.chick = Cutout(art.chick(1.0, facing=-1, pecking=True), seed=710)

    def draw_art(self, f, t, s):
        for k, cut in enumerate(self.drops):
            period = 2.0
            ph = ((t + k * 0.43) % period) / period
            x = 1630 + (k * 53) % 230
            y = 20 + ph * 820
            cut.draw(f, x, y, s)
        self.chick.draw(f, 1380, 820, s)


# =========================================================================== 6: raccoon test
class S06(Scene):
    def setup(self):
        self.m = Mechanism(1150, 64, 0.74, seed=600)
        self.rac = [Cutout(art2.raccoon_stand(1.0, pull=k), seed=610 + k) for k in range(2)]
        self.t_test = self.cue("In testing")
        self.sfx = [0.3, 0.9]

    def draw_art(self, f, t, s):
        self.m.draw(f, s, lift=0.0)
        # paws reach the bottom edge of the closed door
        dx, dy = self.m.P(self.m.DOOR_X + 90, self.m.CLOSED_Y + self.m.DOOR_H)
        x0 = dx - 262
        y0 = dy - 96 + 8
        enter = kf(t, [(0.2, -500.0), (1.2, 0.0)], fn=lin)
        tug = (s // 2) % 2 if t > 1.2 else 0
        self.rac[tug].draw(f, x0 + enter, y0 + (6 if tug else 0), s, rot=(-2 if tug else 1))
        if t > 1.2 and tug:
            d = ImageDraw.Draw(f)
            for k in range(3):
                ax = dx - 30 + k * 24
                d.line([(ax, dy + 10), (ax + 6, dy + 26)], fill=BROWN + (255,), width=3)


# =========================================================================== 8: phone
class Phone:
    """Phone cut-out holding a real screenshot (held still: the screenshot has words on it)."""

    def __init__(self, asset, screen_h, center_x, crop=None, seed=801):
        shot = Image.open(os.path.join(ROOT, asset)).convert("RGB")
        if crop:
            shot = shot.crop(crop)
        self.sw = int(round(screen_h * shot.width / shot.height))
        self.sh = screen_h
        frame, (sx, sy), (pw, ph) = art.phone_frame(self.sw, screen_h, 1.0)
        self.cut = Cutout(frame, seed=seed)
        self.px, self.py = int(round(center_x - pw / 2)), int(round(1080 / 2 - ph / 2))
        self.screen = (self.px + sx, self.py + sy)
        self.shot = shot.resize((self.sw, screen_h), Image.LANCZOS)

    def draw(self, f, step):
        self.cut.draw(f, self.px, self.py, step)
        f.paste(self.shot, (int(round(self.screen[0])), int(round(self.screen[1]))))


class S08(Scene):
    SCREEN_H = 800
    # button centres as fractions of the (cropped) screenshot
    BUTTONS = {"open": (0.83, 0.288), "close": (0.83, 0.432), "stop": (0.83, 0.579)}
    # crop above the door-position buttons (internal tuning, not shown); keeps manual control + status
    CROP = (0, 0, 826, 1272)

    def setup(self):
        self.ph = Phone("assets/phone_manual_and_status.png", self.SCREEN_H, 1438, crop=self.CROP)
        self.sw = self.ph.sw
        self.screen = self.ph.screen
        self.hand = Cutout(art.pointing_hand(1.15), seed=802)
        self.tip = (18 * 1.15, 62 * 1.15)
        self.chick = Cutout(art.chick(0.95), seed=803)
        self.rooster = Cutout(art.rooster_peek(0.78), seed=804)
        self.t_tap = self.cue("Tap Open")
        self.sfx = [0.1, self.t_tap - 0.6]

    def button_xy(self, name):
        fx, fy = self.BUTTONS[name]
        return self.screen[0] + fx * self.sw, self.screen[1] + fy * self.SCREEN_H

    def draw_art(self, f, t, s):
        self.rooster.draw(f, 720, 610, s)
        self.chick.draw(f, 140, 790, s)
        self.ph.draw(f, s)
        rest = (1960.0, 760.0)
        t0 = self.t_tap
        o, c, st = self.button_xy("open"), self.button_xy("close"), self.button_xy("stop")
        hover = lambda p: (p[0] + 24, p[1] + 18)
        keys = [(0.0, rest), (t0 - 0.6, rest), (t0 - 0.1, hover(o)), (t0 + 0.1, o), (t0 + 0.4, hover(o)),
                (t0 + 0.7, hover(c)), (t0 + 0.8, c), (t0 + 1.1, hover(c)), (t0 + 1.4, hover(st)), (t0 + 1.5, st),
                (t0 + 2.0, hover(st)), (t0 + 2.8, rest)]
        x, y = kf(t, keys, fn=lin)
        self.hand.draw(f, x - self.tip[0], y - self.tip[1], s)
        for name, tt in (("open", t0 + 0.1), ("close", t0 + 0.8), ("stop", t0 + 1.5)):
            if tt <= t < tt + 0.3:
                bx, by = self.button_xy(name)
                d = ImageDraw.Draw(f)
                for a in (-2.4, -1.9, -1.4):
                    d.line([(bx + 22 * math.cos(a), by + 22 * math.sin(a)),
                            (bx + 40 * math.cos(a), by + 40 * math.sin(a))], fill=BROWN + (255,), width=4)


# =========================================================================== 9: manual backup
class S09(Scene):
    def setup(self):
        self.m = Mechanism(1100, 120, 0.8, seed=900)
        self.hand = Cutout(art.pointing_hand(1.0), seed=910)
        self.tip = (18, 62)
        t0 = self.cue("pull the cotter")
        self.t_pin = t0
        self.t_lift = self.cue("lift the door")
        self.sfx = [t0, self.t_lift]

    def draw_art(self, f, t, s):
        m = self.m
        t0, t1 = self.t_pin, self.t_lift
        # pin: in the bracket, then pulled out to the right
        pull = kf(t, [(t0 + 0.4, 0.0), (t0 + 1.0, 230.0)], fn=lin)
        lift = kf(t, [(t1 + 0.3, 0.0), (t1 + 2.0, 0.85)], fn=lin)
        m.draw(f, s, lift=lift, cable_lift=0.0, pin_offset=pull)
        bx, by = m.bracket(0.0)
        pin_head = m.P(bx + 26 + pull, by)
        under = m.P(m.DOOR_X + m.DOOR_W - 40, m.door_top(lift) + m.DOOR_H + 30)
        rest = (1960.0, 960.0)
        keys = [(0.0, rest), (t0 - 0.2, rest), (t0 + 0.4, pin_head)]
        if t <= t0 + 1.0:
            hx, hy = kf(t, keys, fn=lin) if t < t0 + 0.4 else pin_head
        else:
            hx, hy = kf(t, [(t0 + 1.0, pin_head), (t1 + 0.3, under)], fn=lin) if t < t1 + 0.3 else under
        self.hand.draw(f, hx - self.tip[0], hy - self.tip[1], s, rot=(0 if t < t0 + 1.0 else -20))


# =========================================================================== 10: how we built it
class S10(Scene):
    XS = (330, 750, 1170, 1590)

    def setup(self):
        fns = (art2.drive_power_screw, art2.drive_rack_pinion, art2.drive_worm, art2.drive_cable_loop)
        self.sk = [Cutout(fn(0.95), seed=1000 + k) for k, fn in enumerate(fns)]
        self.x_marks = [Cutout(art2.red_x(1.0, size=110, seed=1010 + k), seed=1010 + k) for k in range(3)]
        self.check = Cutout(art2.check_mark(1.0, size=120), seed=1020)
        self.t_cmp = self.cue("compared")
        self.t_slow = self.cue("too slow")
        self.t_chose = self.cue("chose")
        self.sfx = [self.t_cmp + 0.2 * k for k in range(4)] + [self.t_slow, self.t_chose]

    def draw_art(self, f, t, s):
        w, h = 320 * 0.95, 380 * 0.95
        for k, (x, cut) in enumerate(zip(self.XS, self.sk)):
            t0 = self.t_cmp + 0.2 * k if k > 0 else min(self.t_slow - 0.6, self.t_cmp)
            if k == 0:
                t0 = 0.3
            if t >= t0:
                dy = -16 if t < t0 + 0.1 else 0
                cut.draw(f, x - w / 2, 440 + dy, s)
        for k, (x, cut) in enumerate(zip(self.XS[:3], self.x_marks)):
            tx = self.t_slow + 0.2 if k == 0 else self.t_chose - 0.6 + 0.25 * (k - 1)
            if t >= tx:
                cut.draw(f, x - 65, 560, s)
        if t >= self.t_chose + 0.3:
            self.check.draw(f, self.XS[3] + 40, 400, s)


# =========================================================================== 11: next steps
class S11(Scene):
    def setup(self):
        self.coop = Coop(1.0, 1100)
        self.sun = Cutout(art2.sun(0.8), seed=1104)
        self.moon = Cutout(art2.moon(0.8), seed=1105)
        self.hen = Cutout(art.hen(0.7, facing=-1), seed=1106)
        self.chick = Cutout(art.chick(0.7, facing=-1), seed=1107)
        self.sfx = [0.5, 4.3]

    def draw_art(self, f, t, s):
        cx, cy = 1180, 560
        sy = kf(t, [(0.0, 120.0), (3.5, 420.0)], fn=lin)
        if t < 3.6:
            self.sun.draw(f, 1420, sy, s)
        my = kf(t, [(4.5, 430.0), (6.6, 70.0)], fn=lin)
        if t >= 4.5:
            self.moon.draw(f, 1560, my, s)
        door = kf(t, [(4.3, 1.0), (5.3, 0.0)], fn=lin)
        self.coop.draw(f, cx, cy, s, door_open=door)
        rx, ry = self.coop.ramp_point(cx, cy)
        ground = cy + 404
        hx = kf(t, [(0.3, 1960.0), (2.6, rx + 40), (3.3, rx - 110)], fn=lin)
        if t < 3.4:
            hy = kf(t, [(2.6, ground - 242.0), (3.3, ry - 242.0)], fn=lin)
            self.hen.draw(f, hx, hy, s, rot=(3 if s % 2 else 0))
        chx = kf(t, [(0.9, 1960.0), (3.2, rx + 50), (3.8, rx - 70)], fn=lin)
        if t < 3.9:
            chy = kf(t, [(3.2, ground - 131.0), (3.8, ry - 131.0)], fn=lin)
            self.chick.draw(f, chx, chy, s)


# =========================================================================== 8b: runs on its own
class S08b(Scene):
    """A day passes over the coop (sun steps along an arc, door opens after sunrise; sun sets,
    moon rises, door closes after sunset), then a hard cut to the phone in automatic mode."""
    ARC_C, ARC_RX, ARC_RY = (1480, 660), 370, 520

    def setup(self):
        self.coop = Coop(0.9, 850)
        self.sun = Cutout(art2.sun(0.7), seed=853)
        self.moon = Cutout(art2.moon(0.75), seed=854)
        self.phone = Phone("assets/phone_automatic_mode.png", 800, 1438, seed=855)
        self.t_phone = self.dur - float(self.cfg.get("phone_seconds", 5.0))
        T = self.t_phone
        self.k_sun = (0.3, T * 0.52)                   # sunrise -> sunset
        self.k_open = (self.k_sun[0] + 0.9, self.k_sun[0] + 1.6)
        self.k_moon = (T * 0.58, T * 0.82)
        self.k_close = (T * 0.70, T * 0.78)
        self.sfx = [0.3, self.k_open[0], self.k_close[0], T]

    def draw_art(self, f, t, s):
        if t >= self.t_phone:
            self.phone.draw(f, s)
            return
        a0, a1 = self.k_sun
        if a0 <= t <= a1:
            u = (t - a0) / (a1 - a0)
            ang = math.pi + u * math.pi            # left horizon -> top -> right horizon
            cx = self.ARC_C[0] + self.ARC_RX * math.cos(ang)
            cy = self.ARC_C[1] + self.ARC_RY * math.sin(ang)
            self.sun.draw(f, cx - 91, cy - 91, s)
        if t >= self.k_moon[0]:
            my = kf(t, [(self.k_moon[0], 700.0), (self.k_moon[1], 110.0)])
            self.moon.draw(f, 1735, my, s)
        door = kf(t, [(self.k_open[0], 0.0), (self.k_open[1], 1.0), (self.k_close[0], 1.0), (self.k_close[1], 0.0)],
                  fn=lin)
        self.coop.draw(f, 1250, 600, s, door_open=door)


SCENES = {1: S01, 2: S02, 3: S03, 4: S04, 5: S05, 6: S06, 7: S07, 8: S08, "8b": S08b, 9: S09, 10: S10, 11: S11}


def build_scene(timing, lite=False):
    return SCENES[timing.id](timing, lite=lite)
