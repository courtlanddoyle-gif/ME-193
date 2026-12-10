"""Render style frames (scenes 1, 5 and 8) next to slide 1 for a theme check."""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib.plan import build_plan  # noqa: E402
from lib.scenes import build_scene  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "out", "style_frames")
os.makedirs(OUT, exist_ok=True)
slide = os.path.join(ROOT, "build", "slide1_1080-01.png")
if not os.path.exists(slide):
    subprocess.run(["pdftoppm", "-f", "1", "-l", "1", "-scale-to-x", "1920", "-scale-to-y", "1080", "-png",
                    os.path.join(ROOT, "sources/Prototype_2_Slides_2.pdf"), slide[:-7]], check=True)
sb, timings, total = build_plan()
picks = {1: None, 5: 6.0, 8: None}
for tm in timings:
    if tm.id not in picks:
        continue
    sc = build_scene(tm)
    t = picks[tm.id]
    if t is None:
        t = tm.duration - 0.2
    if tm.id == 8:
        t = sc.t_tap + 0.15  # finger on the Open button
    fr = sc.render(int(t * 30)).convert("RGB")
    p = os.path.join(OUT, f"style_scene{tm.id:02d}.png")
    fr.save(p)
    ref = Image.open(slide).convert("RGB")
    pair = Image.new("RGB", (1920 * 2 + 40, 1080 + 90), (255, 255, 255))
    pair.paste(ref, (0, 90))
    pair.paste(fr, (1960, 90))
    d = ImageDraw.Draw(pair)
    f = ImageFont.truetype(os.path.join(ROOT, "fonts/Outfit-Medium.ttf"), 44)
    d.text((20, 20), "Slide 1 (reference)", font=f, fill=(0, 0, 0))
    d.text((1980, 20), f"Video, scene {tm.id} at {t:.1f} s", font=f, fill=(0, 0, 0))
    pair.save(os.path.join(OUT, f"compare_scene{tm.id:02d}.png"))
    print("wrote", p)
print(f"total planned length {total:.2f} s")
for tm in timings:
    print(f"scene {tm.id:2d}: {tm.duration:6.2f} s  vo {tm.vo['len']:5.2f} s  ({tm.vo['source']})  "
          + ", ".join(f"{k}={v:.1f}" for k, v in tm.reasons.items()))
