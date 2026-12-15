"""Narration: your recordings (vo/scene_XX.wav) if present, else a scratch TTS voice."""
import hashlib
import json
import os
import subprocess

import numpy as np
import soundfile as sf

from .timeline import ROOT, sentence_spans_from_text, sid_str, speech_bounds

SR = 48000
MODEL = os.path.join(ROOT, "tts", "en_US-ryan-high.onnx")
SCRATCH_DIR = os.path.join(ROOT, "vo", "scratch")
LENGTH_SCALE = 1.12   # slightly slower than the model default, about 2.5 words/s
SENTENCE_GAP = 0.22


def _tts_sentence(text, out):
    tmp = out + ".22k.wav"
    subprocess.run(["python3", "-m", "piper", "-m", MODEL, "-f", tmp, "--length-scale", str(LENGTH_SCALE)],
                   input=text.encode(), check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-ar", str(SR), "-ac", "1", out], check=True)
    os.remove(tmp)


def _trim(x, sr, thresh=0.01):
    idx = np.where(np.abs(x) > thresh * np.abs(x).max())[0]
    if len(idx) == 0:
        return x
    a = max(idx[0] - int(0.02 * sr), 0)
    b = min(idx[-1] + int(0.05 * sr), len(x))
    return x[a:b]


def scratch_scene(scene):
    """Synthesize one scene sentence by sentence; returns vo_info with exact sentence spans."""
    os.makedirs(SCRATCH_DIR, exist_ok=True)
    sid = scene["id"]
    key = hashlib.sha1(json.dumps([scene["narration"], LENGTH_SCALE, SENTENCE_GAP]).encode()).hexdigest()[:10]
    wav = os.path.join(SCRATCH_DIR, f"scene_{sid_str(sid)}.wav")
    meta = wav + ".json"
    if os.path.exists(meta):
        m = json.load(open(meta))
        if m.get("key") == key and os.path.exists(wav):
            return m["info"]
    parts, spans, t = [], [], 0.0
    for i, s in enumerate(scene["narration"]):
        p = os.path.join(SCRATCH_DIR, f"_s{sid_str(sid)}_{i}.wav")
        _tts_sentence(s, p)
        x, sr = sf.read(p)
        os.remove(p)
        x = _trim(x, sr)
        if parts:
            gap = np.zeros(int(SENTENCE_GAP * SR))
            parts.append(gap)
            t += SENTENCE_GAP
        spans.append((t, t + len(x) / SR))
        t += len(x) / SR
        parts.append(x)
    y = np.concatenate(parts)
    sf.write(wav, y, SR, subtype="PCM_16")
    info = {"wav": wav, "len": len(y) / SR, "sentences": spans, "source": "scratch TTS"}
    json.dump({"key": key, "info": info}, open(meta, "w"))
    return info


def recorded_scene(scene):
    wav = os.path.join(ROOT, "vo", f"scene_{sid_str(scene['id'])}.wav")
    if not os.path.exists(wav):
        return None
    on, off, total = speech_bounds(wav)
    spans = sentence_spans_from_text(scene["narration"], total, on, off)
    return {"wav": wav, "len": total, "sentences": spans, "source": "recording"}


def scene_voice(scene, allow_tts=True):
    info = recorded_scene(scene)
    if info:
        return info
    if allow_tts:
        return scratch_scene(scene)
    # estimate at 2.5 words/s
    words = sum(len(s.split()) for s in scene["narration"])
    L = words / 2.5
    return {"wav": None, "len": L, "sentences": sentence_spans_from_text(scene["narration"], L), "source": "estimate"}
