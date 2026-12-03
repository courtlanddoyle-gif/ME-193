"""
Make fake "photos" of LEGO-brick flags (studs, brick seams, uneven light, camera noise,
a table around the flag) to test flag_vlm.py without a camera.

    python make_test_photos.py      -> test_photos/*.jpg
"""
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
LEGO = {"red": (196, 40, 27), "orange": (240, 120, 20), "yellow": (245, 205, 47), "green": (75, 151, 74),
        "blue": (13, 105, 171), "white": (242, 243, 242), "black": (20, 22, 26)}

# name: (orientation, stripes as (color, relative width))
FLAGS = {
    "france":    ("vertical",   [("blue", 1), ("white", 1), ("red", 1)]),
    "germany":   ("horizontal", [("black", 1), ("red", 1), ("yellow", 1)]),
    "mali":      ("vertical",   [("green", 1), ("yellow", 1), ("red", 1)]),
    "colombia":  ("horizontal", [("yellow", 2), ("blue", 1), ("red", 1)]),
    "mauritius": ("horizontal", [("red", 1), ("blue", 1), ("yellow", 1), ("green", 1)]),
    "india":     ("horizontal", [("orange", 1), ("white", 1), ("green", 1)]),
}


def lego_flag(orientation, stripes, seed, w=720, h=480):
    rnd = random.Random(seed)
    stud = 30                                         # one stud = 30 px
    cols, rows = w // stud, h // stud
    total = sum(wd for _, wd in stripes)
    n = cols if orientation == "vertical" else rows
    bounds, acc = [], 0
    for color, wd in stripes:
        acc += wd
        bounds.append((round(n * acc / total), color))

    def color_at(i):
        return next(c for b, c in bounds if i < b)

    im = Image.new("RGB", (cols * stud, rows * stud))
    d = ImageDraw.Draw(im)
    for r in range(rows):
        c = 0
        while c < cols:                                # bricks 2-4 studs long, staggered
            ln = rnd.choice([2, 3, 4])
            for cc in range(c, min(c + ln, cols)):
                base = np.array(LEGO[color_at(cc if orientation == "vertical" else r)])
                if orientation == "vertical" and color_at(cc) != color_at(c):
                    ln = cc - c
                    break
            ln = max(1, min(ln, cols - c))
            base = np.array(LEGO[color_at(c if orientation == "vertical" else r)])
            tint = base * rnd.uniform(0.93, 1.05)
            col = tuple(int(x) for x in np.clip(tint, 0, 255))
            x0, y0 = c * stud, r * stud
            d.rectangle([x0, y0, x0 + ln * stud - 1, y0 + stud - 1], fill=col)
            dark = tuple(int(x * 0.6) for x in col)
            d.rectangle([x0, y0, x0 + ln * stud - 1, y0 + stud - 1], outline=dark)
            for s in range(ln):                        # studs with highlight and shadow
                cx, cy = x0 + s * stud + stud / 2, y0 + stud / 2
                d.ellipse([cx - 9, cy - 9 + 2, cx + 9, cy + 9 + 2], fill=dark)
                d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=col)
                light = tuple(int(min(255, x * 1.15 + 25)) for x in col)
                d.arc([cx - 8, cy - 8, cx + 8, cy + 8], 180, 290, fill=light, width=2)
            c += ln
    return im


def photo(flag_img, seed):
    rnd = np.random.default_rng(seed)
    W, H = 900, 640
    table = np.ones((H, W, 3)) * np.array([150, 120, 90]) + rnd.normal(0, 6, (H, W, 1))
    img = Image.fromarray(np.clip(table, 0, 255).astype(np.uint8))
    f = flag_img.rotate(float(rnd.uniform(-2, 2)), expand=True, fillcolor=(150, 120, 90))
    f = f.resize((int(W * 0.86), int(H * 0.86)))
    img.paste(f, ((W - f.width) // 2, (H - f.height) // 2))
    a = np.asarray(img).astype(float)
    yy, xx = np.mgrid[0:H, 0:W]
    light = 0.85 + 0.25 * (1 - ((xx - W * 0.3) ** 2 + (yy - H * 0.2) ** 2) ** 0.5 / (W * 1.1))  # lamp top-left
    a = a * light[..., None] + rnd.normal(0, 7, a.shape)
    gx, gy = W * 0.62, H * 0.45                                                                 # glare spot
    glare = np.exp(-(((xx - gx) / 60) ** 2 + ((yy - gy) / 40) ** 2)) * 90
    a = a + glare[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))


def main():
    out = os.path.join(HERE, "test_photos")
    os.makedirs(out, exist_ok=True)
    for i, (name, (orient, stripes)) in enumerate(FLAGS.items()):
        p = photo(lego_flag(orient, stripes, i), i)
        p.save(os.path.join(out, f"{name}.jpg"), quality=88)
        print("wrote", os.path.join(out, f"{name}.jpg"))


if __name__ == "__main__":
    main()
