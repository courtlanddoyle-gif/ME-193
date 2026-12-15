#!/usr/bin/env python3
"""Check the finished file:  python3 check.py

- ffprobe: resolution, frame rate, codecs, pixel format, duration, size
- loudness (EBU R128 integrated) and true peak of the final mix
- frames pulled from every scene of the final MP4 -> out/review/final_scene_XX.png
- text stationarity in the encoded file: each text box compared across several
  decoded frames while it is on screen (reports the largest pixel difference)
- appends the results to out/render_report.md
"""
import json
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from lib.plan import build_plan  # noqa: E402
from lib.timeline import sid_str  # noqa: E402

OUT = os.path.join(ROOT, "out")
FINAL = os.path.join(OUT, "prototype2_video.mp4")


def frame_at(t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", FINAL, "-frames:v", "1", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3)


def main():
    L = ["", "## Final file checks (check.py)", ""]
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", FINAL],
                                   capture_output=True, text=True).stdout)
    v = next(s for s in pr["streams"] if s["codec_type"] == "video")
    a = next(s for s in pr["streams"] if s["codec_type"] == "audio")
    dur = float(pr["format"]["duration"])
    size = int(pr["format"]["size"]) / 1e6
    L.append(f"- Video: {v['codec_name']} {v['width']}x{v['height']} {v['pix_fmt']} at {v['r_frame_rate']} fps")
    L.append(f"- Audio: {a['codec_name']} {a['sample_rate']} Hz, {a['channels']} ch")
    L.append(f"- Duration: {dur:.2f} s ({int(dur // 60)}:{dur % 60:05.2f}); 1:45-2:00 window: {105 <= dur <= 120}")
    L.append(f"- File size: {size:.1f} MB (limit 200 MB)")
    eb = subprocess.run(["ffmpeg", "-nostats", "-i", FINAL, "-af", "ebur128=peak=true", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", eb)[-1]
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", eb)[-1]
    L.append(f"- Loudness: {I} LUFS integrated (target -16), true peak {tp} dBFS")

    sb, timings, total = build_plan()
    os.makedirs(os.path.join(OUT, "review"), exist_ok=True)
    worst = 0
    rows = []
    for tm in timings:
        t_mid = tm.start + tm.duration * 0.75
        Image.fromarray(frame_at(t_mid)).save(os.path.join(OUT, "review", f"final_scene_{sid_str(tm.id)}.png"))
        rep = json.load(open(os.path.join(ROOT, "build", "scenes", f"scene_{sid_str(tm.id)}.mp4.json")))
        for el in rep["text"]:
            t0 = tm.start + el["t_in"] + 0.35
            t1 = tm.start + tm.duration - 0.1
            ts = np.linspace(t0, t1, 4)
            x0, y0, x1, y1 = el["box"]
            crops = [frame_at(t)[y0:y1, x0:x1].astype(int) for t in ts]
            d = max(np.abs(c - crops[0]).max() for c in crops[1:])
            mean = max(np.abs(c - crops[0]).mean() for c in crops[1:])
            worst = max(worst, d)
            rows.append(f"| {tm.id} | {' / '.join(el['lines'])} | {d} | {mean:.3f} |")
    L += ["", "Text regions in the encoded MP4, 4 frames per text element while on screen",
          "(source frames are pixel-identical, see the table above; here only H.264 coding noise can differ):", "",
          "| Scene | Text | Max pixel diff (0-255) | Mean diff |", "|---|---|---|---|"] + rows
    L.append(f"\nLargest difference in any text region: {worst} (0-255 scale)")
    with open(os.path.join(OUT, "render_report.md"), "a") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L[:8]))
    print(f"largest text-region difference: {worst}")


if __name__ == "__main__":
    main()
