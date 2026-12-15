"""Storyboard -> concrete timeline (scene starts, narration timing, text cue times)."""
import math
import os
import re

import numpy as np
import soundfile as sf
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_storyboard(path=None):
    with open(path or os.path.join(ROOT, "storyboard.yaml")) as f:
        return yaml.safe_load(f)


def sid_str(sid):
    """Scene id for file names: 8 -> '08', '8b' -> '08b'."""
    s = str(sid)
    m = re.match(r"(\d+)(.*)", s)
    return m.group(1).zfill(2) + m.group(2) if m else s


def min_read(words):
    """Rule 6: max(3 s, words / 2.5 + 1.5 s)."""
    return max(3.0, words / 2.5 + 1.5)


def speech_bounds(wav_path, thresh_db=-40):
    """First and last time (s) with speech energy, and total length."""
    x, sr = sf.read(wav_path, always_2d=True)
    x = x.mean(1)
    win = int(sr * 0.02)
    n = len(x) // win
    if n == 0:
        return 0.0, len(x) / sr, len(x) / sr
    e = np.sqrt((x[: n * win].reshape(n, win) ** 2).mean(1) + 1e-12)
    db = 20 * np.log10(e / (np.abs(x).max() + 1e-9) + 1e-12)
    idx = np.where(db > thresh_db)[0]
    if len(idx) == 0:
        return 0.0, len(x) / sr, len(x) / sr
    return idx[0] * win / sr, (idx[-1] + 1) * win / sr, len(x) / sr


class SceneTiming:
    def __init__(self, cfg, vo_info, video_cfg):
        self.cfg = cfg
        self.id = cfg["id"]
        self.vo_start = cfg.get("vo_start", 0.4)
        self.fade = video_cfg.get("text_fade", 0.25)
        # vo_info: {"wav": path or None, "len": seconds, "sentences": [(start, end), ...] relative to wav start}
        self.vo = vo_info
        sents = cfg["narration"]
        self.sentences = [(s, self.vo_start + a, self.vo_start + b) for s, (a, b) in zip(sents, vo_info["sentences"])]
        need = self.vo_start + vo_info["len"] + cfg.get("tail", video_cfg.get("scene_tail", 0.6))
        self.reasons = {"narration": need}
        dur = max(cfg.get("min_duration", 0), need)
        if "footage" in cfg:
            # clip length + start offset + a short hold on the last frame
            self.reasons["footage"] = cfg["footage"]["start"] + cfg["footage"]["_len"] + cfg["footage"].get("hold", 0.25)
            dur = max(dur, self.reasons["footage"])
        # text cue times
        self.text_times = []
        for el in cfg.get("text", []):
            if "at" in el:
                t = float(el["at"])
            elif "cue" in el:
                t = self.cue_time(el["cue"])
            else:
                t = None  # from_end: resolved below
            self.text_times.append(t)
        # reading-time rule may extend the scene
        for el, t in zip(cfg.get("text", []), self.text_times):
            words = sum(len(l.split()) for l in el["lines"])
            if t is not None:
                req = t + self.fade + min_read(words)
                if req > dur:
                    self.reasons[f"read:{el['lines'][0][:20]}"] = req
                    dur = req
        # round UP to a whole frame so no text ends up a fraction of a frame short
        self.duration = math.ceil(dur * 30 - 1e-6) / 30.0
        for i, el in enumerate(cfg.get("text", [])):
            if self.text_times[i] is None:
                fe = float(el.get("from_end", 3.0))
                words = sum(len(l.split()) for l in el["lines"])
                fe = max(fe, min_read(words) + self.fade)
                self.text_times[i] = self.duration - fe

    def cue_time(self, phrase):
        p = phrase.lower()
        for s, a, b in self.sentences:
            k = s.lower().find(p)
            if k >= 0:
                # proportional position within the sentence, nudged slightly early
                return max(0.0, a + (b - a) * (k / max(len(s), 1)) - 0.15)
        raise ValueError(f"scene {self.id}: cue '{phrase}' not found in narration")


def sentence_spans_from_text(sentences, wav_len, onset=0.0, offset=None):
    """Estimate sentence spans inside one recording by character count."""
    offset = wav_len if offset is None else offset
    total = sum(len(s) for s in sentences) or 1
    spans, t = [], onset
    for s in sentences:
        d = (offset - onset) * len(s) / total
        spans.append((t, t + d))
        t += d
    return spans
