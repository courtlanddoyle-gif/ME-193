"""Scene layouts and stop-motion animation.

All illustration motion is evaluated at 10 fps steps (pose held 3 frames at 30 fps).
Text is drawn last on its own layer from pre-rendered, fixed-position images.
Footage plays at 30 fps (real speed) inside a fixed-tilt photo print.
"""
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw

from . import art
from .look import (BAND, BROWN, FPS, H, W, Cutout, TextBlock, VideoPrint, bands, page, paste, print_frame)
from .timeline import ROOT

STEP_HZ = 10


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def kf(t, keys, fn=ease):
    """Piecewise interpolation of (time, value) keys; value may be tuple."""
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
        import json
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
        self.texts = []
        for el, t in zip(self.cfg.get("text", []), timing.text_times):
            kind = el.get("kind", "body")
            tb = TextBlock(el["lines"], kind=("body" if kind == "label" else kind), size=el.get("size"),
                           x=el["x"], y=el["y"], align=el.get("align", "left"),
                           bullet=(kind == "body" and el.get("bullet", True)))
            self.texts.append((tb, t))
        self.setup()

    # hooks
    def setup(self):
        pass

    def draw_art(self, f, ts, step):
        pass

    def draw_media(self, f, t):
        pass

    def render(self, fi):
        t = fi / FPS
        step = int(t * STEP_HZ + 1e-6)
        ts = step / STEP_HZ
        f = page()
        self.draw_art(f, ts, step)
        self.draw_media(f, t)
        for tb, t0 in self.texts:
            if t >= t0:
                op = min(1.0, (t - t0) / self.fade) if self.fade > 0 else 1.0
                tb.draw(f, op)
        bands(f)
        return f

    def text_boxes(self):
        return [(tb.box, t0, tb.words, tb.lines) for tb, t0 in self.texts]


# =========================================================================== scene 1: title
class S01(Scene):
    def setup(self):
        self.body = Cutout(art.coop_body(1.1, door_open=1.0), seed=101)
        self.roof = Cutout(art.coop_roof(1.1), seed=102)
        self.hen = Cutout(art.hen(0.85, facing=-1), seed=103)
        self.chick = Cutout(art.chick(0.9), seed=104)
        self.chick2 = Cutout(art.chick(0.8, facing=1, pecking=True, seed=9), seed=105)

    def draw_art(self, f, t, s):
        bx, by = 1250, 500
        y = kf(t, [(0.0, 1150.0), (0.9, by)])
        self.body.draw(f, bx, y, s)
        ry = kf(t, [(0.5, -320.0), (1.4, by - 220)])
        self.roof.draw(f, bx - 22, ry, s)
        hx = kf(t, [(1.3, 1960.0), (3.0, 1500.0)])
        bob = 6 * math.sin(s * 1.7) if 1.3 < t < 3.0 else 0
        self.hen.draw(f, hx, 720 + bob, s, rot=(3 if (s % 2 and t < 3.0) else 0))
        cx = kf(t, [(2.2, -260.0), (3.4, 150.0)])
        self.chick.draw(f, cx, 830 - (12 if (s % 3 == 0 and t < 3.4) else 0), s)
        cx2 = kf(t, [(2.6, -260.0), (3.8, 360.0)])
        self.chick2.draw(f, cx2, 845, s)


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

    def decor(self):
        pass

    def clip_frame_index(self, t):
        fc = self.cfg["footage"]
        return int(math.floor((t - fc["start"]) * FPS + 1e-6))

    def draw_media(self, f, t):
        if self.clip is None:
            return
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


# =========================================================================== scene 8: phone
class S08(Scene):
    SCREEN_H = 740
    BUTTONS = {"open": (0.765, 0.187), "close": (0.765, 0.311), "stop": (0.765, 0.438)}  # fractions of screen

    def setup(self):
        shot = Image.open(os.path.join(ROOT, "assets/phone_control_page.png")).convert("RGB")
        sw = int(round(self.SCREEN_H * shot.width / shot.height))
        self.sw = sw
        frame, (sx, sy), (pw, ph) = art.phone_frame(sw, self.SCREEN_H, 1.0)
        # the phone is held still (it carries a real screenshot, which has words on it)
        ph_cut = Cutout(frame, seed=801, boil=False)
        self.phone = ph_cut
        self.px, self.py = 1130, 1080 / 2 - ph / 2
        self.screen = (self.px + sx, self.py + sy)
        self.shot = shot.resize((sw, self.SCREEN_H), Image.LANCZOS)
        self.hand = Cutout(art.pointing_hand(1.15), seed=802)
        self.tip = (18 * 1.15, 62 * 1.15)
        self.chick = Cutout(art.chick(0.95), seed=803)
        self.rooster = Cutout(art.rooster_peek(0.78), seed=804)
        tm = self.tm
        self.t_tap = tm.cue_time("Tap Open")
        self.t_stop_rule = tm.cue_time("The motor also")

    def button_xy(self, name):
        fx, fy = self.BUTTONS[name]
        return self.screen[0] + fx * self.sw, self.screen[1] + fy * self.SCREEN_H

    def draw_art(self, f, t, s):
        self.rooster.draw(f, 720, 610, s)
        self.chick.draw(f, 140, 790, s)
        self.phone.draw(f, self.px, self.py, s)
        f.paste(self.shot, (int(round(self.screen[0])), int(round(self.screen[1]))))
        # hand: rests off to the right, then taps Open, Close, Stop in steps
        rest = (1960.0, 760.0)
        t0 = self.t_tap
        o, c, st = self.button_xy("open"), self.button_xy("close"), self.button_xy("stop")
        hover = lambda p: (p[0] + 24, p[1] + 18)
        keys = [(0.0, rest), (t0 - 0.6, rest), (t0 - 0.1, hover(o)), (t0 + 0.1, o), (t0 + 0.4, hover(o)),
                (t0 + 0.7, hover(c)), (t0 + 0.8, c), (t0 + 1.1, hover(c)), (t0 + 1.4, hover(st)), (t0 + 1.5, st),
                (t0 + 2.0, hover(st)), (t0 + 2.8, rest)]
        x, y = kf(t, keys, fn=lambda u: u)
        self.hand.draw(f, x - self.tip[0], y - self.tip[1], s)
        # small tap marks around the fingertip
        for name, tt in (("open", t0 + 0.1), ("close", t0 + 0.8), ("stop", t0 + 1.5)):
            if tt <= t < tt + 0.3:
                bx, by = self.button_xy(name)
                d = ImageDraw.Draw(f)
                for a in (-2.4, -1.9, -1.4):
                    d.line([(bx + 22 * math.cos(a), by + 22 * math.sin(a)),
                            (bx + 40 * math.cos(a), by + 40 * math.sin(a))], fill=BROWN + (255,), width=4)


SCENES = {1: S01, 5: S05, 8: S08}


def build_scene(timing, lite=False):
    cls = SCENES.get(timing.id, Scene)
    return cls(timing, lite=lite)
