"""Pick the best take per sentence (lowest word error, then highest speaker
similarity), trim silence, join sentences with a natural pause and write
video/vo/scene_XX.wav (48 kHz mono 16-bit)."""
import json, os, sys
import numpy as np, soundfile as sf, yaml
from scipy.signal import resample_poly

D = os.environ.get("VC_WORK", "build/voice_clone")
VO = os.path.join(os.path.dirname(__file__), "..", "vo")
GAP = float(sys.argv[1]) if len(sys.argv) > 1 else 0.30
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib.timeline import sid_str

sc = json.load(open(f"{D}/scores.json"))
sim = json.load(open(f"{D}/sim.json"))
sb = yaml.safe_load(open(os.path.join(os.path.dirname(__file__), "..", "storyboard.yaml")))

def trim(x, sr, pad=0.06):
    win = int(sr * 0.01)
    n = len(x) // win
    e = np.sqrt((x[: n * win].reshape(n, win) ** 2).mean(1))
    on = np.where(e > e.max() * 0.02)[0]
    a, b = on[0] * win, (on[-1] + 1) * win
    a = max(0, a - int(pad * sr)); b = min(len(x), b + int(pad * sr))
    y = x[a:b].copy()
    f = int(0.015 * sr)
    y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f)
    # longest internal pause, to catch odd hesitations
    e2 = e[on[0]:on[-1] + 1] > e.max() * 0.02
    runs, cur = [], 0
    for v in e2:
        cur = 0 if v else cur + 1
        runs.append(cur)
    return y, max(runs) * 0.01

report = []
for s in sb["scenes"]:
    parts = []
    for i, text in enumerate(s.get("narration", [])):
        key = f"{s['id']}_{i}"
        cands = [k for k in sc if k.rsplit("_t", 1)[0] == key]
        best = min(cands, key=lambda k: (sc[k]["wer"], -sim[k]))
        x, sr = sf.read(f"{D}/takes/{best}.wav", dtype="float32")
        x = resample_poly(x, 48000, sr).astype("float32")
        y, pause = trim(x, 48000)
        parts.append(y)
        report.append((key, best, sc[best]["wer"], sim[best], round(len(y) / 48000, 2), pause))
    if not parts:
        continue
    gap = np.zeros(int(GAP * 48000), "float32")
    out = parts[0]
    for p in parts[1:]:
        out = np.concatenate([out, gap, p])
    out = out / np.abs(out).max() * 0.89
    sf.write(f"{VO}/scene_{sid_str(s['id'])}.wav", out, 48000, subtype="PCM_16")
for r in report:
    print("%-6s %-9s wer=%.2f sim=%.3f len=%5.2fs longest_pause=%.2fs" % r)
