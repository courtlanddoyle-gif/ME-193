"""Generate narration in the reference voice with Chatterbox, one take per sentence.

usage: clone.py REF_WAV OUT_DIR [take_index]
Writes OUT_DIR/<sid>_<i>_t<take>.wav for every sentence of the storyboard.
"""
import sys, re, json, os, zlib
import torch, torchaudio, yaml
from chatterbox.tts import ChatterboxTTS

ref, out_dir = sys.argv[1], sys.argv[2]
take = int(sys.argv[3]) if len(sys.argv) > 3 else 0
only = sys.argv[4].split(",") if len(sys.argv) > 4 else None
os.makedirs(out_dir, exist_ok=True)
torch.set_num_threads(4)
model = ChatterboxTTS.from_pretrained(device="cpu")
model.prepare_conditionals(ref, exaggeration=0.45)

sb = yaml.safe_load(open(os.path.join(os.path.dirname(__file__), "..", "storyboard.yaml")))
for s in sb["scenes"]:
    for i, sent in enumerate(s.get("narration", [])):
        key = f"{s['id']}_{i}"
        if only and key not in only:
            continue
        p = os.path.join(out_dir, f"{key}_t{take}.wav")
        if os.path.exists(p):
            continue
        torch.manual_seed(1000 * take + zlib.crc32(key.encode()) % 997)
        wav = model.generate(sent, exaggeration=0.45, cfg_weight=0.5, temperature=0.7)
        torchaudio.save(p, wav, model.sr)
        print(key, round(wav.shape[-1] / model.sr, 2), flush=True)
