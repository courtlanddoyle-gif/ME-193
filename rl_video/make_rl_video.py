"""
~33 s paper-cutout "stop motion" explainer: RL foundations (MDP, state, action, policy).
Renders frames with Pillow, then stitches them with ffmpeg.

    python make_rl_video.py            -> rl_foundations.mp4
"""
import math
import os
import random
import shutil
import subprocess
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1280, 720
POSES = 8                      # new "photo" 8x per second (stop-motion feel)
HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(HERE, "_frames")
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

INK = (40, 38, 52)
CREAM = (250, 246, 234)
RED = (214, 76, 60)
GREEN = (70, 160, 90)
BLUE = (66, 120, 200)
YELLOW = (245, 200, 70)
ORANGE = (236, 140, 50)

# grid world: 4 columns x 3 rows
CELL, GX, GY = 140, 300, 105
START, GOAL, PIT, WALL = (0, 2), (3, 0), (3, 1), (1, 1)


def cell_xy(c):
    return GX + c[0] * CELL + CELL // 2, GY + c[1] * CELL + CELL // 2


@lru_cache(None)
def font(size, bold=True):
    return ImageFont.truetype(FONT_B if bold else FONT_R, size)


# ---------------------------------------------------------------- sprites (paper pieces)
@lru_cache(None)
def card(text, size=34, bg=CREAM, fg=INK, pad=18, bold=True, border=None):
    f = font(size, bold)
    lines = text.split("\n")
    d0 = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    widths = [d0.textlength(l, font=f) for l in lines]
    lh = int(size * 1.25)
    w, h = int(max(widths)) + 2 * pad, lh * len(lines) + 2 * pad - int(size * 0.2)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=10, fill=bg, outline=border, width=3 if border else 0)
    for i, l in enumerate(lines):
        d.text(((w - widths[i]) / 2, pad + i * lh - 2), l, font=f, fill=fg)
    return im


@lru_cache(None)
def robot(scale=1.0):
    s = int(110 * scale)
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = s / 110
    d.line([55 * k, 8 * k, 55 * k, 24 * k], fill=INK, width=int(4 * k))
    d.ellipse([48 * k, 2 * k, 62 * k, 16 * k], fill=RED)
    d.rounded_rectangle([18 * k, 22 * k, 92 * k, 80 * k], radius=int(12 * k), fill=(150, 170, 190), outline=INK, width=int(3 * k))
    d.rounded_rectangle([28 * k, 32 * k, 82 * k, 60 * k], radius=int(8 * k), fill=(235, 240, 245))
    d.ellipse([36 * k, 38 * k, 50 * k, 52 * k], fill=INK)
    d.ellipse([60 * k, 38 * k, 74 * k, 52 * k], fill=INK)
    d.rectangle([40 * k, 66 * k, 70 * k, 71 * k], fill=INK)
    d.ellipse([20 * k, 78 * k, 46 * k, 104 * k], fill=INK)
    d.ellipse([64 * k, 78 * k, 90 * k, 104 * k], fill=INK)
    return im


@lru_cache(None)
def arrow(length=90, thick=26, color=ORANGE):
    """Paper arrow pointing right."""
    h = thick * 2
    im = Image.new("RGBA", (length, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    head = int(thick * 1.1)
    pts = [(0, h / 2 - thick / 3), (length - head, h / 2 - thick / 3), (length - head, 2),
           (length - 1, h / 2), (length - head, h - 2), (length - head, h / 2 + thick / 3), (0, h / 2 + thick / 3)]
    d.polygon(pts, fill=color, outline=INK)
    return im


@lru_cache(None)
def board():
    im = Image.new("RGBA", (4 * CELL + 16, 3 * CELL + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=12, fill=(120, 90, 60))
    for cx in range(4):
        for cy in range(3):
            x0, y0 = 8 + cx * CELL + 4, 8 + cy * CELL + 4
            box = [x0, y0, x0 + CELL - 8, y0 + CELL - 8]
            c = (cx, cy)
            if c == WALL:
                d.rectangle(box, fill=(90, 70, 55))
                for i in range(0, CELL, 18):
                    d.line([x0 + i, y0, x0, y0 + i], fill=(70, 55, 45), width=4)
                d.text((x0 + 22, y0 + 50), "WALL", font=font(26), fill=(200, 185, 165))
            elif c == GOAL:
                d.rectangle(box, fill=(175, 225, 170))
                cxm, cym = x0 + 66, y0 + 54
                star = [(cxm + (36 if i % 2 == 0 else 15) * math.sin(i * math.pi / 5),
                         cym - (36 if i % 2 == 0 else 15) * math.cos(i * math.pi / 5)) for i in range(10)]
                d.polygon(star, fill=YELLOW, outline=INK)
                d.text((x0 + 38, y0 + 94), "+10", font=font(26), fill=GREEN)
            elif c == PIT:
                d.rectangle(box, fill=(235, 225, 205))
                d.ellipse([x0 + 18, y0 + 22, x0 + 114, y0 + 96], fill=(30, 28, 35))
                d.text((x0 + 42, y0 + 98), "−10", font=font(26), fill=RED)
            else:
                d.rectangle(box, fill=(240, 232, 210))
                if c == START:
                    d.text((x0 + 26, y0 + 104), "start", font=font(20, False), fill=(130, 120, 100))
    return im


@lru_cache(None)
def env_icon():
    im = Image.new("RGBA", (220, 170), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 219, 169], radius=14, fill=(120, 90, 60))
    for cx in range(4):
        for cy in range(3):
            col = (175, 225, 170) if (cx, cy) == GOAL else (30, 28, 35) if (cx, cy) == PIT else \
                (90, 70, 55) if (cx, cy) == WALL else (240, 232, 210)
            d.rectangle([10 + cx * 50, 10 + cy * 50, 56 + cx * 50, 56 + cy * 50], fill=col)
    return im


@lru_cache(None)
def ring():
    im = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([3, 3, CELL - 4, CELL - 4], radius=10, outline=YELLOW, width=9)
    return im


@lru_cache(None)
def coin():
    im = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([2, 2, 37, 37], fill=YELLOW, outline=INK, width=3)
    return im


# ---------------------------------------------------------------- background + placing
def paper_bg():
    rnd = random.Random(1)
    im = Image.new("RGB", (W, H), (212, 186, 150))
    d = ImageDraw.Draw(im)
    for _ in range(9000):
        x, y = rnd.randrange(W), rnd.randrange(H)
        v = rnd.randint(-18, 18)
        d.point((x, y), fill=(212 + v, 186 + v, 150 + v))
    for _ in range(160):
        x, y = rnd.randrange(W), rnd.randrange(H)
        a = rnd.uniform(0, math.pi)
        L = rnd.randint(8, 30)
        d.line([x, y, x + L * math.cos(a), y + L * math.sin(a)], fill=(190, 162, 125), width=1)
    return im.filter(ImageFilter.GaussianBlur(0.6))


BG = None


class Frame:
    def __init__(self, pose):
        self.pose = pose
        self.im = BG.copy()
        # stop-motion light flicker
        f = 1 + random.Random(pose * 7).uniform(-0.025, 0.025)
        self.im = self.im.point(lambda v: max(0, min(255, int(v * f))))

    def place(self, sprite, cx, cy, key, rot=0.0, scale=1.0, jit=1.0):
        r = random.Random(hash((key, self.pose)) & 0xFFFFFFFF)
        cx += r.uniform(-1.8, 1.8) * jit
        cy += r.uniform(-1.8, 1.8) * jit
        rot += r.uniform(-0.8, 0.8) * jit
        if scale != 1.0:
            sprite = sprite.resize((max(1, int(sprite.width * scale)), max(1, int(sprite.height * scale))), Image.LANCZOS)
        sp = sprite.rotate(rot, expand=True, resample=Image.BICUBIC)
        shadow = Image.new("RGBA", sp.size, (0, 0, 0, 0))
        shadow.putalpha(sp.getchannel("A").point(lambda a: int(a * 0.35)))
        shadow = shadow.filter(ImageFilter.GaussianBlur(4))
        x, y = int(cx - sp.width / 2), int(cy - sp.height / 2)
        self.im.paste(shadow, (x + 5, y + 6), shadow)
        self.im.paste(sp, (x, y), sp)


def drop(t, t0, key=0):
    """Paper piece being placed: None before t0, then 3 poses of settling. Returns (dy, drot)."""
    if t < t0:
        return None
    k = int((t - t0) * POSES)
    steps = [(-46, -6), (-16, 3), (-4, -1)]
    if k < len(steps):
        dy, dr = steps[k]
        return dy, dr if key % 2 else -dr
    return 0, 0


def put(fr, t, t0, sprite, x, y, key, t1=None, rot=0.0, scale=1.0):
    if t1 is not None and t >= t1:
        return
    a = drop(t, t0, hash(key))
    if a is None:
        return
    fr.place(sprite, x, y + a[0], key, rot + a[1], scale)


def caption(fr, t, t0, text, key, t1=None, y=640):
    put(fr, t, t0, card(text, 30, bg=(255, 252, 240), border=INK), W // 2, y, key, t1)


def side(fr, t, t0, text, key, y, color, t1=None):
    put(fr, t, t0, card(text, 26, bg=color, fg=INK, border=INK), 1070, y, key, t1)


def hop_path(t, t0, path, dt):
    """Robot jumps cell to cell. Returns (x, y) with a little lift mid-hop."""
    if t < t0:
        return cell_xy(path[0])
    i = min(int((t - t0) / dt), len(path) - 1)
    x, y = cell_xy(path[i])
    if i < len(path) - 1 and (t - t0) % dt > dt * 0.6:   # mid-hop pose
        x2, y2 = cell_xy(path[i + 1])
        x, y = (x + x2) / 2, (y + y2) / 2 - 22
    return x, y


def popup(fr, t, t0, text, color, x, y, key, life=1.4):
    if t0 <= t < t0 + life:
        k = int((t - t0) * POSES)
        fr.place(card(text, 34, bg=color, fg=(255, 255, 255), border=INK), x, y - 50 - min(k, 5) * 7, key)


ARROW_ROT = {"R": 0, "U": 90, "L": 180, "D": -90}


def draw_board(fr, t, t0):
    put(fr, t, t0, board(), GX + 2 * CELL, GY + 1.5 * CELL, "board")


# ---------------------------------------------------------------- scenes  (local time t in seconds)
def s_title(fr, t):
    put(fr, t, 0.1, card("Reinforcement Learning", 64, bg=CREAM, border=INK), W // 2, 250, "t1")
    put(fr, t, 0.8, card("what happens in between?", 40, bg=YELLOW, border=INK), W // 2, 370, "t2", rot=-2)
    put(fr, t, 1.5, robot(1.3), W // 2, 520, "r0")
    put(fr, t, 2.2, card("1. Foundations: MDPs · states · actions · policies", 26, bg=(255, 252, 240)), W // 2, 650, "t3")


def s_loop(fr, t):
    ax, ex, y = 270, 1010, 300
    put(fr, t, 0.1, robot(1.4), ax, y, "ra")
    put(fr, t, 0.3, card("AGENT", 30, bg=BLUE, fg=(255, 255, 255), border=INK), ax, y + 105, "la")
    put(fr, t, 0.6, env_icon(), ex, y, "env")
    put(fr, t, 0.8, card("ENVIRONMENT", 30, bg=GREEN, fg=(255, 255, 255), border=INK), ex, y + 115, "le")
    put(fr, t, 1.4, arrow(420, 30, ORANGE), W // 2, 190, "a1")
    put(fr, t, 1.6, card("1  action a", 30, bg=CREAM, border=INK), W // 2, 130, "c1")
    put(fr, t, 2.4, arrow(420, 30, (150, 110, 200)), W // 2, 420, "a2", rot=180)
    put(fr, t, 2.6, card("2  new state s'  +  reward r", 30, bg=CREAM, border=INK), W // 2, 480, "c2")
    if t >= 3.2:                                        # a coin travels around the loop
        u = ((t - 3.2) * 0.45) % 1.0
        if u < 0.5:
            x, yy = 440 + (u / 0.5) * 400, 190
        else:
            x, yy = 840 - ((u - 0.5) / 0.5) * 400, 420
        fr.place(coin(), x, yy, "coin")
    caption(fr, t, 3.3, "Every step: look at the state → act → get feedback. Repeat.", "cap2")


def s_state_action(fr, t):
    draw_board(fr, t, 0.0)
    rx, ry = cell_xy(START)
    put(fr, t, 0.3, robot(), rx, ry, "rob")
    caption(fr, t, 0.4, "The setup is a Markov Decision Process (MDP): a world of squares.", "cap3")
    if t >= 1.3:
        put(fr, t, 1.3, ring(), rx, ry, "ring")
    side(fr, t, 1.4, "STATE  s\nwhere am I now?\n(all info needed\nto decide)", "s1", 200, YELLOW)
    for i, (d, dx, dy) in enumerate([("U", 0, -1), ("R", 1, 0), ("D", 0, 1), ("L", -1, 0)]):
        put(fr, t, 3.0 + i * 0.15, arrow(56, 20, ORANGE), rx + dx * 62, ry + dy * 62, f"aa{i}", rot=ARROW_ROT[d])
    side(fr, t, 3.2, "ACTIONS  a\nwhat can I do?\n↑  ↓  ←  →", "s2", 410, ORANGE)


def s_transition(fr, t):
    draw_board(fr, t, -1)
    x, y = hop_path(t, 0.6, [START, (1, 2)], 0.5)
    fr.place(robot(), x, y, "rob")
    put(fr, t, 0.2, arrow(70, 22, ORANGE), cell_xy(START)[0] + 50, cell_xy(START)[1] - 50, "mv", t1=1.3)
    popup(fr, t, 1.1, "−1", RED, *cell_xy((1, 2)), "p1")
    caption(fr, t, 0.1, "Act → the world answers with a new state and a reward.", "cap4", t1=3.4)
    side(fr, t, 0.8, "TRANSITION  P(s'|s,a)\nwhere did the action\ntake me? (can be\nrandom: wheels slip!)", "s3", 190, (200, 180, 235), t1=4.6)
    side(fr, t, 2.0, "REWARD  R\na score for that step\n(−1 per move,\n+10 goal, −10 pit)", "s4", 420, (175, 225, 170), t1=4.6)
    caption(fr, t, 3.4, "Markov: what happens next depends only on NOW (s, a), not the past.", "cap5")
    put(fr, t, 4.6, card("MDP =\n( S, A, P, R, γ )", 32, bg=CREAM, border=INK), 1075, 250, "mdp", rot=2)
    put(fr, t, 5.0, card("γ = how much future\nrewards count (0–1)", 24, bg=YELLOW, border=INK), 1070, 400, "gam")


BAD_POLICY = {(0, 0): "R", (1, 0): "R", (2, 0): "R", (0, 1): "U", (2, 1): "R",
              (0, 2): "R", (1, 2): "R", (2, 2): "U", (3, 2): "L"}


def draw_policy(fr, t, t0, flip_t=None):
    for i, (c, d) in enumerate(BAD_POLICY.items()):
        rot = ARROW_ROT[d]
        if c == (2, 1) and flip_t is not None and t >= flip_t:
            k = int((t - flip_t) * POSES)
            rot = [20, 45, 70][k] if k < 3 else 90
        x, y = cell_xy(c)
        put(fr, t, t0 + i * 0.2, arrow(84, 26, BLUE), x, y, f"pol{c}", rot=rot)


def s_policy(fr, t):
    draw_board(fr, t, -1)
    draw_policy(fr, t, 0.3)
    caption(fr, t, 0.1, "POLICY  π(s) → a :  the agent's rule — one action for every state.", "cap6")
    side(fr, t, 0.5, "This is the\n\"in between\":\nstate in,\naction out", "s5", 220, YELLOW)
    path = [START, (1, 2), (2, 2), (2, 1), PIT]
    x, y = hop_path(t, 2.4, path, 0.45)
    if t >= 2.4 + 4 * 0.45:
        y += 10                                       # sinks into the pit
    fr.place(robot(0.8), x, y - 30, "rob")
    popup(fr, t, 2.4 + 4 * 0.45, "−10", RED, *cell_xy(PIT), "p2", life=1.2)


def s_learn(fr, t):
    draw_board(fr, t, -1)
    draw_policy(fr, t, -5, flip_t=0.9)
    caption(fr, t, 0.1, "LEARNING: use the rewards you got to change π.", "cap7", t1=4.2)
    put(fr, t, 0.6, ring(), *cell_xy((2, 1)), "ring2", t1=1.8)
    path = [START, (1, 2), (2, 2), (2, 1), (2, 0), GOAL]
    x, y = hop_path(t, 1.6, path, 0.4)
    fr.place(robot(0.8), x, y - 30, "rob")
    popup(fr, t, 1.6 + 5 * 0.4, "+10", GREEN, *cell_xy(GOAL), "p3", life=2.0)
    side(fr, t, 3.4, "Goal: maximize\nthe total reward\nG = r₁ + γr₂ + γ²r₃ + …", "s6", 260, (175, 225, 170))
    caption(fr, t, 4.2, "state → π → action → reward → better π", "cap8", y=640)


SCENES = [(s_title, 3.5), (s_loop, 6.5), (s_state_action, 5.0), (s_transition, 6.0), (s_policy, 5.0), (s_learn, 7.0)]


def main():
    global BG
    BG = paper_bg()
    if os.path.exists(FRAMES):
        shutil.rmtree(FRAMES)
    os.makedirs(FRAMES)
    n = 0
    for scene, dur in SCENES:
        for k in range(int(dur * POSES)):
            fr = Frame(n)
            scene(fr, k / POSES)
            fr.im.convert("RGB").save(os.path.join(FRAMES, f"{n:04d}.png"))
            n += 1
    out = os.path.join(HERE, "rl_foundations.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(POSES), "-i",
                    os.path.join(FRAMES, "%04d.png"), "-r", "24", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", out], check=True)
    print(f"{n} poses, {n / POSES:.1f} s -> {out}")


if __name__ == "__main__":
    main()
