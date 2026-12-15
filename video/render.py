#!/usr/bin/env python3
"""Render the whole design video:  python3 render.py

Reads storyboard.yaml, makes (or reuses) narration, renders every scene at
1920x1080 30 fps, mixes audio to -16 LUFS, and writes:
  out/prototype2_video.mp4, out/prototype2_video.srt, out/chapters/*.mp4,
  out/render_report.md  (timing + automatic checks)
Drop your own recordings in vo/scene_01.wav ... vo/scene_11.wav and re-run to
replace the scratch voice.
"""
import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from lib.plan import build_plan  # noqa: E402
from lib.timeline import min_read, sid_str  # noqa: E402

BUILD = os.path.join(ROOT, "build")
OUT = os.path.join(ROOT, "out")
SR = 48000
FPS = 30


def sh(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


# --------------------------------------------------------------------------- video
def render_scene(sid):
    from lib.scenes import build_scene
    sb, timings, _ = build_plan()
    tm = next(t for t in timings if t.id == sid)
    sc = build_scene(tm)
    path = os.path.join(BUILD, "scenes", f"scene_{sid_str(sid)}.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "14",
                           "-tune", "animation", "-x264-params", "keyint=150:min-keyint=30",
                           "-pix_fmt", "yuv420p", "-r", str(FPS), path], stdin=subprocess.PIPE)
    text_hashes = [set() for _ in sc.texts]
    clip_idx = []
    art_hash, moving = None, []   # times when the illustration layer changes
    for fi in range(sc.nframes):
        t = fi / FPS
        im = sc.render(fi, check=True)
        rgb = im.convert("RGB")
        ff.stdin.write(rgb.tobytes())
        if fi % 3 == 0:
            h = hashlib.md5(sc._art.tobytes()).hexdigest()
            if art_hash is not None and h != art_hash:
                moving.append(round(t, 2))
            art_hash = h
        a = np.asarray(rgb)
        for k, (tb, t0) in enumerate(sc.texts):
            if t >= t0 + sc.fade + 1e-6:
                x0, y0, x1, y1 = tb.box
                text_hashes[k].add(hashlib.md5(a[y0:y1, x0:x1].tobytes()).hexdigest())
        if hasattr(sc, "clip") and sc.clip is not None:
            clip_idx.append(sc.clip_frame_index(t))
    ff.stdin.close()
    ff.wait()
    rep = {"id": sid, "frames": sc.nframes, "violations": sc.violations[:20], "n_violations": len(sc.violations),
           "text": [{"lines": tb.lines, "box": tb.box, "t_in": t0, "words": tb.words,
                     "on_screen": sc.dur - t0 - sc.fade, "need": min_read(tb.words),
                     "distinct_after_fade": len(text_hashes[k]),
                     "size": tb.size, "kind": tb.kind} for k, (tb, t0) in enumerate(sc.texts)],
           "sfx": sc.sfx, "art_changes": moving}
    if clip_idx:
        n = len(sc.clip)
        played = [i for i in clip_idx if 0 <= i < n]
        rep["clip"] = {"file": sc.cfg["footage"]["file"], "clip_frames": n, "first_used": min(played),
                       "last_used": max(played), "distinct_used": len(set(played)),
                       "sequential": all(b - a == 1 for a, b in zip(played, played[1:])),
                       "display_w": sc.clip.w, "display_h": sc.clip.h,
                       "source_w": sc.clip.src_w, "source_h": sc.clip.src_h}
    with open(path + ".json", "w") as f:
        json.dump(rep, f, indent=1)
    return rep


# --------------------------------------------------------------------------- audio
def load_mono(path):
    x, sr = sf.read(path, always_2d=True)
    x = x.mean(1)
    if sr != SR:
        x = signal.resample_poly(x, SR, sr)
    return x


def loud(x):
    meter = pyln.Meter(SR)
    if len(x) < SR * 0.5:
        x = np.concatenate([x, np.zeros(int(SR * 0.5))])
    return meter.integrated_loudness(x)


def rustle(seed, dur=0.28):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    noise = rng.normal(0, 1, n)
    b, a = signal.butter(2, [900 / (SR / 2), 7000 / (SR / 2)], "band")
    x = signal.lfilter(b, a, noise)
    crinkle = np.clip(rng.normal(0, 1, n), 0, None) ** 3
    crinkle = signal.lfilter([1], [1, -0.995], crinkle * 0.02)
    env = np.exp(-np.linspace(0, 5, n)) * np.minimum(1, np.linspace(0, 30, n))
    y = x * (0.4 + crinkle) * env
    return y / (np.abs(y).max() + 1e-9)


def footage_audio(path):
    tmp = os.path.join(BUILD, "fa_" + os.path.basename(path) + ".wav")
    sh(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(ROOT, path), "-vn", "-ac", "1", "-ar", str(SR), tmp])
    return load_mono(tmp)


def build_audio(timings, total, reports):
    n = int(math.ceil(total * SR)) + SR
    vo = np.zeros(n)
    bed = np.zeros(n)
    sources = {}
    for tm in timings:
        if tm.vo.get("wav"):
            x = load_mono(tm.vo["wav"])
            g = 10 ** ((-16 - loud(x)) / 20)
            i = int((tm.start + tm.vo_start) * SR)
            vo[i:i + len(x)] += x * g
            sources[tm.id] = tm.vo["source"]
        fc = tm.cfg.get("footage")
        if fc and fc.get("volume_db") is not None:
            x = footage_audio(fc["file"])
            # motor/room noise sits far under the narration: about 22 LU below it
            g = 10 ** ((-38 - loud(x)) / 20)
            fade = int(0.15 * SR)
            x = x.copy()
            x[:fade] *= np.linspace(0, 1, fade)
            x[-fade:] *= np.linspace(1, 0, fade)
            i = int((tm.start + fc["start"]) * SR)
            bed[i:i + len(x)] += x[: len(bed) - i] * g
        for k, ts in enumerate(reports[tm.id]["sfx"]):
            r = rustle(int(hashlib.md5(str(tm.id).encode()).hexdigest()[:6], 16) + k)
            i = int((tm.start + ts) * SR)
            bed[i:i + len(r)] += r[: len(bed) - i] * 10 ** (-34 / 20)
    mix = vo + bed
    mix = mix[: int(round(total * SR))]
    # final loudness -16 LUFS measured on the stereo file we deliver (the mono mix is
    # copied to both channels, which reads 3 LU louder than mono), true peak under -1.5 dBFS
    st = pyln.Meter(SR).integrated_loudness(np.stack([mix, mix], 1))
    g = 10 ** ((-16 - st) / 20)
    mix *= g
    up = signal.resample_poly(mix, 4, 1)
    peak = np.abs(up).max()
    lim = 10 ** (-1.5 / 20)
    if peak > lim:
        # soft-knee limiter on the few loud peaks
        thr = lim * 0.8
        absx = np.abs(mix)
        over = absx > thr
        mix[over] = np.sign(mix[over]) * (thr + (lim - thr) * np.tanh((absx[over] - thr) / (lim - thr)))
    path = os.path.join(BUILD, "mix.wav")
    sf.write(path, np.stack([mix, mix], 1), SR, subtype="PCM_24")
    return path, sources


# --------------------------------------------------------------------------- captions
def fmt(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def split_caption(text, max_chars=84):
    if len(text) <= max_chars:
        return [text]
    words = text.split()
    best, bi = None, None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        score = abs(len(a) - len(b)) - (25 if a.endswith((",", ":", ";")) else 0)
        if best is None or score < best:
            best, bi = score, i
    return split_caption(" ".join(words[:bi]), max_chars) + split_caption(" ".join(words[bi:]), max_chars)


def wrap2(text, width=42):
    if len(text) <= width:
        return text
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    return "\n".join(lines)


def write_srt(timings, path, offset=0.0, only=None):
    cues = []
    for tm in timings:
        if only and tm.id not in only:
            continue
        for s, a, b in tm.sentences:
            parts = split_caption(s)
            tot = sum(len(p) for p in parts)
            t = tm.start + a
            for p in parts:
                d = (b - a) * len(p) / tot
                cues.append((t - offset, t + d - offset, p))
                t += d
    with open(path, "w") as f:
        for i, (a, b, txt) in enumerate(cues, 1):
            end = b + 0.15
            if i < len(cues):
                end = min(end, cues[i][0] - 0.02)   # never overlap the next caption
            f.write(f"{i}\n{fmt(max(a, 0))} --> {fmt(end)}\n{wrap2(txt)}\n\n")
    return len(cues)


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
    args = ap.parse_args()
    os.makedirs(os.path.join(BUILD, "scenes"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "chapters"), exist_ok=True)

    print("1/6 narration + timeline", flush=True)
    sb, timings, total = build_plan()
    for tm in timings:
        print(f"   scene {str(tm.id):>3}  {tm.duration:6.2f} s   narration {tm.vo['len']:5.2f} s ({tm.vo['source']})")
    print(f"   total {total:.2f} s", flush=True)
    if total > sb["video"]["max_total"]:
        print(f"!! WARNING: total {total:.2f} s is over {sb['video']['max_total']:.0f} s. Shorten a recording "
              "or lower a min_duration in storyboard.yaml.", flush=True)

    print("2/6 rendering scenes", flush=True)
    ids = [tm.id for tm in timings]
    order = sorted(ids, key=lambda i: -next(t.duration for t in timings if t.id == i))
    with Pool(args.jobs) as pool:
        reps = {}
        for r in pool.imap_unordered(render_scene, order):
            reps[r["id"]] = r
            print(f"   scene {str(r['id']):>3} done ({r['frames']} frames)", flush=True)

    print("3/6 joining scenes", flush=True)
    lst = os.path.join(BUILD, "scenes", "list.txt")
    with open(lst, "w") as f:
        for i in ids:
            f.write(f"file 'scene_{sid_str(i)}.mp4'\n")
    silent = os.path.join(BUILD, "video_silent.mp4")
    sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent])

    print("4/6 audio mix", flush=True)
    mix, sources = build_audio(timings, total, reps)

    print("5/6 final file, captions, chapters", flush=True)
    final = os.path.join(OUT, "prototype2_video.mp4")
    sh(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", final])
    write_srt(timings, os.path.join(OUT, "prototype2_video.srt"))
    chap_files = []
    for key, ch in sb["chapters"].items():
        scs = [t for t in timings if t.id in ch["scenes"]]
        a, b = scs[0].start, scs[-1].start + scs[-1].duration
        name = f"chapter_{key}_" + ch["title"].lower().replace(" ", "_") + ".mp4"
        p = os.path.join(OUT, "chapters", name)
        sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", final, "-t", f"{b - a:.3f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
            "-af", f"afade=t=in:d=0.2,afade=t=out:st={b - a - 0.3:.3f}:d=0.3",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", p])
        write_srt(timings, p[:-4] + ".srt", offset=a, only=set(ch["scenes"]))
        chap_files.append((key, ch["title"], name, b - a))

    print("6/6 report", flush=True)
    write_report(sb, timings, total, reps, sources, chap_files)
    print(f"done: {final}  ({total:.2f} s)")


def write_report(sb, timings, total, reps, sources, chap_files):
    L = ["# Render report", "", f"Total length: **{total:.2f} s** ({int(total // 60)}:{total % 60:05.2f})", ""]
    L += ["| Scene | Start | Length | Narration | Source |", "|---|---|---|---|---|"]
    for tm in timings:
        L.append(f"| {tm.id} | {tm.start:.2f} | {tm.duration:.2f} | {tm.vo['len']:.2f} | {tm.vo['source']} |")
    L += ["", "## Chapters", ""]
    for key, title, name, d in chap_files:
        L.append(f"- {key}: {title} -> `out/chapters/{name}` ({d:.2f} s)")
    L += ["", "## Text checks (from the rendered frames)", "",
          "| Scene | Text | Size px | Appears | On screen | Needed | Distinct states after fade-in | Art overlaps |",
          "|---|---|---|---|---|---|---|---|"]
    ok = True
    for tm in timings:
        r = reps[tm.id]
        for el in r["text"]:
            good = el["on_screen"] + 1e-6 >= el["need"] and el["distinct_after_fade"] <= 1
            ok &= good
            L.append(f"| {tm.id} | {' / '.join(el['lines'])} | {el['size']} | {el['t_in']:.2f} s | "
                     f"{el['on_screen']:.2f} s | {el['need']:.2f} s | {el['distinct_after_fade']} | "
                     f"{'none' if r['n_violations'] == 0 else r['n_violations']} |")
        ok &= r["n_violations"] == 0
    L += ["", f"All text checks pass: **{ok}**", "", "## When illustrations move",
          "", "Art is pixel-identical between consecutive 10 fps steps except in these windows "
          "(entrances and purposeful moves only):", ""]
    for tm in timings:
        ch = reps[tm.id]["art_changes"]
        win = []
        for t in ch:
            if win and t - win[-1][1] <= 0.11:
                win[-1][1] = t
            else:
                win.append([t, t])
        still = tm.duration - sum(b - a + 0.1 for a, b in win)
        L.append(f"- Scene {tm.id}: " + (", ".join(f"{a - 0.1:.1f}-{b:.1f} s" for a, b in win) or "no motion")
                 + f"  (still {still:.1f} of {tm.duration:.1f} s)")
    L += ["", "## Footage", ""]
    for tm in timings:
        c = reps[tm.id].get("clip")
        if c:
            L.append(f"- Scene {tm.id} `{c['file']}`: source {c['source_w']}x{c['source_h']} (portrait="
                     f"{c['source_h'] > c['source_w']}), shown whole at {c['display_w']}x{c['display_h']}; frames used "
                     f"{c['first_used']}..{c['last_used']} of {c['clip_frames']} ({c['distinct_used']} distinct, "
                     f"one per output frame in order: {c['sequential']})")
    with open(os.path.join(OUT, "render_report.md"), "w") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
