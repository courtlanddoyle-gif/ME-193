"""Build the full timeline: narration per scene -> SceneTiming list."""
import subprocess
import os

from .timeline import ROOT, SceneTiming, load_storyboard
from .voice import scene_voice


def clip_len(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                          "stream=nb_read_packets,r_frame_rate", "-of", "csv=p=0", os.path.join(ROOT, path)],
                         capture_output=True, text=True).stdout.strip().split(",")
    num, den = map(int, out[0].split("/"))
    return int(out[1]) / (num / den)


def build_plan(sb=None, allow_tts=True):
    sb = sb or load_storyboard()
    timings = []
    for sc in sb["scenes"]:
        if "footage" in sc:
            sc["footage"]["_len"] = clip_len(sc["footage"]["file"])
        vo = scene_voice(sc, allow_tts=allow_tts)
        timings.append(SceneTiming(sc, vo, sb["video"]))
    t = 0.0
    for tm in timings:
        tm.start = t
        t += tm.duration
    return sb, timings, t
