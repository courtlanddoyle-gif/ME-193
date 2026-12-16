# Design video: Reliable Automatic Chicken Coop Door

ME 74 Senior Capstone, Prototype 2. A 1:56 stop-motion video in the style of our
slides, built entirely from code.

## Re-render everything

```bash
python3 render.py && python3 check.py
```

That writes:

| File | What it is |
|---|---|
| `out/prototype2_video.mp4` | the video (1920x1080, 30 fps, H.264 + AAC, -16 LUFS) |
| `out/prototype2_video.srt` | captions from the narration (not burned in) |
| `out/chapters/chapter_*.mp4` (+ `.srt`) | chapters A-D as separate clips for sharing |
| `out/render_report.md` | scene timings and the automatic text, footage and audio checks |
| `out/review/` | frames pulled from the final file |

`python3 style_frames.py` renders the style frames next to slide 1, and
`python3 contact_sheet.py [scene ids]` renders 3 frames per scene for review.

## Edit wording or timing

Everything you'd want to change is in **`storyboard.yaml`**: on-screen text,
positions, narration, and minimum scene lengths. The code enforces the text rules:
text never moves, it fades in within 0.25 s, and it stays on screen for at least
max(3 s, words / 2.5 + 1.5 s). A scene gets longer automatically if narration or
reading time needs it.

## Use your own narration

1. Read `vo/script.md` (one numbered line per scene, with target lengths).
2. Save each take as `vo/scene_01.wav` ... `vo/scene_11.wav`, plus `vo/scene_08b.wav` for "Runs on its own".
3. Run `python3 render.py`. Your recordings replace the scratch voice. Each one is
   levelled automatically. A scene that's too short for its take gets longer holds
   (the audio is never sped up). The new total is printed, with a warning if it
   goes over 2:00.

If a scene has no recording, the scratch text-to-speech voice (Piper,
`tts/en_US-ryan-high.onnx`) is used for it.

### Narration cloned from a sample of your voice

`voice_clone/` makes the `vo/scene_XX.wav` files in your own voice from about 2 minutes
of your past narration, using Chatterbox (Resemble AI, MIT license), which runs locally
on the CPU. Chatterbox puts an inaudible watermark in its output that marks it as
AI-generated. Steps (Python 3.11 env with `chatterbox-tts`, `librosa`, `setuptools<81`;
a second env with `faster-whisper`, `scipy`, `pyyaml` for scoring):

1. Cut about 12 s of clean speech to `build/voice_clone/ref.wav` (24 kHz mono), and keep
   the whole sample as `build/voice_clone/vref/full.wav` for scoring.
2. `python voice_clone/clone.py build/voice_clone/ref.wav build/voice_clone/takes 0`, then the same with `1`
   (two takes of every sentence; about 20 min on 4 cores).
3. `python voice_clone/sim.py` (likeness to held-out parts of your sample) and
   `python voice_clone/score.py` (Whisper transcript vs the script).
4. `python voice_clone/assemble.py 0.30` picks the best take per sentence, trims it, and
   writes `vo/scene_XX.wav` with 0.3 s between sentences. Then run `python3 render.py`.

Your source audio and the cloned WAVs are not committed (the repo is public). A line you
record yourself as `vo/scene_XX.wav` replaces the cloned one for that scene.

## Setup (once)

```bash
pip install cairosvg piper-tts pyloudnorm soundfile scipy pillow numpy pyyaml
```

Also needs `ffmpeg`. Fonts (Zen Antique and Outfit, the fonts our slides use,
both Open Font License) are in `fonts/`. The Piper voice model downloads from
`huggingface.co/rhasspy/piper-voices` (`en/en_US/ryan/high`) into `tts/`.
The clips (`clips/`) and source PDFs (`sources/`) aren't in git because of their size.

## How it's built

- `lib/ink.py`: engraving-style pen strokes and hatching (Cairo)
- `lib/art.py`, `lib/art2.py`: all illustrations, original and drawn in code
- `lib/look.py`: cream page and bands, hand-cut paper cut-outs with shadow and
  "boil", photo prints, and text blocks
- `lib/scenes.py`: scene layouts and stop-motion animation (motion stepped at
  10 fps on 30 fps video; art drawn on its own layer and checked against text)
- `lib/timeline.py`, `lib/voice.py`, `lib/plan.py`: narration timing and cues
- `render.py`: render, mix, mux, captions, chapters, report
