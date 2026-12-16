"""Score every take: word error vs the script (Whisper) and speaker similarity
to held-out parts of the real narration (Chatterbox's voice encoder, via a
separate env, saved to sim.json). Writes scores.json."""
import glob, json, os, re, sys
import numpy as np, soundfile as sf, yaml
from faster_whisper import WhisperModel

D = os.environ.get("VC_WORK", "build/voice_clone")
sb = yaml.safe_load(open(os.path.join(os.path.dirname(__file__), "..", "storyboard.yaml")))
script = {f"{s['id']}_{i}": t for s in sb["scenes"] for i, t in enumerate(s.get("narration", []))}

NUM = {"ten": "10", "two": "2", "fifteen": "15", "thirty": "30", "four": "4"}
def norm(t):
    t = t.lower().replace("wi-fi", "wifi").replace("wi fi", "wifi").replace("-", " ")
    w = re.findall(r"[a-z0-9']+", t)
    return [NUM.get(x, x) for x in w]

def wer(ref, hyp):
    r, h = norm(ref), norm(hyp)
    d = np.zeros((len(r) + 1, len(h) + 1), int)
    d[:, 0] = range(len(r) + 1); d[0, :] = range(len(h) + 1)
    for i in range(1, len(r) + 1):
        for j in range(1, len(h) + 1):
            d[i, j] = min(d[i-1, j] + 1, d[i, j-1] + 1, d[i-1, j-1] + (r[i-1] != h[j-1]))
    return d[-1, -1] / max(1, len(r))

m = WhisperModel("small.en", device="cpu", compute_type="int8")
sim = json.load(open(f"{D}/sim.json")) if os.path.exists(f"{D}/sim.json") else {}
out = {}
for p in sorted(glob.glob(f"{D}/takes/*_t*.wav")):
    name = os.path.basename(p)[:-4]
    key = name.rsplit("_t", 1)[0]
    a, sr = sf.read(p, dtype="float32")
    import scipy.signal as ss
    a16 = ss.resample_poly(a, 16000, sr).astype("float32")
    segs, _ = m.transcribe(a16, beam_size=5)
    hyp = " ".join(s.text.strip() for s in segs)
    out[name] = {"wer": round(wer(script[key], hyp), 3), "hyp": hyp, "len": round(len(a) / sr, 2),
                 "sim": sim.get(name)}
    print(f"{name:8s} wer={out[name]['wer']:.2f} sim={out[name]['sim']} {hyp}", flush=True)
json.dump(out, open(f"{D}/scores.json", "w"), indent=1)
