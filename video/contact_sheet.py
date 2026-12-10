"""Contact sheet: 3 frames from every scene (for review)."""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib.plan import build_plan  # noqa: E402
from lib.scenes import build_scene  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
only = [int(a) for a in sys.argv[1:]]
sb, timings, total = build_plan()
rows = []
for tm in timings:
    if only and tm.id not in only:
        continue
    sc = build_scene(tm)
    ims = []
    for frac in (0.3, 0.62, 0.97):
        fi = int(tm.duration * frac * 30)
        im = sc.render(fi).convert("RGB").resize((640, 360), Image.LANCZOS)
        ImageDraw.Draw(im).text((8, 4), f"S{tm.id} {fi/30:.1f}s", fill=(200, 0, 0),
                                font=ImageFont.truetype(os.path.join(ROOT, "fonts/Outfit-Medium.ttf"), 22))
        ims.append(im)
    row = Image.new("RGB", (640 * 3 + 20, 360), "white")
    for k, im in enumerate(ims):
        row.paste(im, (k * 650, 0))
    rows.append(row)
    print("scene", tm.id, "done", flush=True)
os.makedirs(os.path.join(ROOT, "out", "review"), exist_ok=True)
for i in range(0, len(rows), 4):
    chunk = rows[i:i + 4]
    sheet = Image.new("RGB", (chunk[0].width, 370 * len(chunk)), "white")
    for k, r in enumerate(chunk):
        sheet.paste(r, (0, k * 370))
    sheet.save(os.path.join(ROOT, "out", "review", f"contact_{i // 4 + 1}.png"))
