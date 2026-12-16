"""Speaker similarity (cosine of Chatterbox VoiceEncoder embeddings) between each take
and held-out real narration (the 36.5-48.4 s reference excluded). Also prints a
ceiling (real vs real) and a floor (the old Piper scratch voice). Writes sim.json."""
import glob, json, os
import numpy as np, librosa
from chatterbox.models.voice_encoder import VoiceEncoder

D = os.environ.get("VC_WORK", "build/voice_clone")
ve = VoiceEncoder()
import torch
from huggingface_hub import hf_hub_download
ve.load_state_dict(torch.load(hf_hub_download("ResembleAI/chatterbox", "ve.pt"), map_location="cpu"))
ve.eval()

def emb(wavs):
    e = ve.embeds_from_wavs(wavs, sample_rate=16000)
    e = e.mean(0)
    return e / np.linalg.norm(e)

full, _ = librosa.load(f"{D}/vref/full.wav", sr=16000)
def cut(a, b): return full[int(a * 16000):int(b * 16000)]
held_a = [cut(0, 36), cut(50, 100)]
held_b = [cut(100, 159)]
ref_emb = emb(held_a + held_b)
print("ceiling real 0-100 vs real 100-159:", round(float(emb(held_a) @ emb(held_b)), 3))
scr = sorted(glob.glob(os.path.join(os.path.dirname(__file__), "..", "vo", "scratch", "scene_*.wav")))
if scr:
    sw = [librosa.load(p, sr=16000)[0] for p in scr if not p.endswith(".22k.wav")][:6]
    print("floor  old scratch voice vs real:", round(float(emb(sw) @ ref_emb), 3))
out = {}
for p in sorted(glob.glob(f"{D}/takes/*_t*.wav")):
    a, _ = librosa.load(p, sr=16000)
    out[os.path.basename(p)[:-4]] = round(float(emb([a]) @ ref_emb), 3)
v = np.array(list(out.values()))
print(f"takes: n={len(v)} mean={v.mean():.3f} min={v.min():.3f}")
json.dump(out, open(f"{D}/sim.json", "w"), indent=1)
