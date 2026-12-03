"""
LIVE tiny VLM for flags: webcam video + the continent -> next-stripe guess, every frame.

Hold a LEGO flag so it fills the white box. Each frame goes through the same steps as flag_vlm.py:
patches -> pixel votes -> stripes -> visual tokens, plus the continent as a text token,
then the trained attention model guesses the color after stripe 1 and checks it against the video.

Because a live picture flickers (hands move, glare shifts), the stripes are only "locked in"
when the same list was read in most of the last few frames.

Keys (click the video window first):
    1 = EUROPE   2 = AFRICA   3 = ASIA   4 = AMERICAS
    SPACE = freeze / unfreeze      S = save a screenshot      Q or ESC = quit

Usage:
    python flag_vlm_live.py                         # webcam 0, asks for nothing: press 1-4 for the continent
    python flag_vlm_live.py --continent europe      # start with a continent already chosen
    python flag_vlm_live.py --camera 1              # a different webcam
    python flag_vlm_live.py --video clip.mp4 --out result.mp4 --no-window    # run on a recorded video
    python flag_vlm_live.py --model flag_model.json # the 2-number model

Needs:  pip install opencv-python numpy pillow
"""
import argparse
import os
import sys
from collections import Counter, deque

import numpy as np
from PIL import Image

try:
    import cv2
except ImportError:
    sys.exit("This needs OpenCV:  pip install opencv-python")

import flag_vlm as vlm

KEYS = {ord("1"): "EUROPE", ord("2"): "AFRICA", ord("3"): "ASIA", ord("4"): "AMERICAS"}
BGR = [tuple(int(x) for x in reversed(c)) for c in vlm.DISP]   # OpenCV draws in blue-green-red
WHITE, BLACK, GREEN, RED, GRAY = (255, 255, 255), (0, 0, 0), (60, 170, 60), (40, 40, 210), (90, 90, 90)
PANEL_H = 200
HISTORY, NEED = 8, 5          # stripes must be the same in 5 of the last 8 frames to lock in


def text(img, s, x, y, scale=0.6, color=BLACK, bold=1):
    cv2.putText(img, s, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, color, bold + 1, cv2.LINE_AA)


def chip(img, word, x, y):
    k = vlm.NAMES.index(word) if word in vlm.NAMES else None
    if k is not None:
        cv2.circle(img, (x + 8, y - 6), 8, BGR[k], -1)
        cv2.circle(img, (x + 8, y - 6), 8, BLACK, 1)
        x += 20
    text(img, word, x, y, 0.6)
    return x + int(cv2.getTextSize(word, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0][0]) + 16


class Live:
    def __init__(self, model, region):
        self.model = model
        self.region = region
        self.history = deque(maxlen=HISTORY)

    def analyze(self, frame_bgr):
        """Vision + language on one frame. Returns the picture with everything drawn on it."""
        rgb = Image.fromarray(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB))
        img, box, grid, counts, rects = vlm.read_patches(rgb)
        orientation, stripes = vlm.read_stripes(grid, counts)
        stripes = stripes[: len(self.model.P) - 1]
        self.history.append(tuple(s["word"] for s in stripes))

        view = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR).copy()
        for (r, c), (xa, ya, xb, yb) in rects.items():                      # patch grid + vote dots
            cv2.rectangle(view, (xa, ya), (xb, yb), (230, 230, 230), 1)
            rad = max(3, (xb - xa) // 6)
            ctr = ((xa + xb) // 2, (ya + yb) // 2)
            cv2.circle(view, ctr, rad, BGR[grid[r, c]], -1)
            cv2.circle(view, ctr, rad, BLACK, 1)
        cv2.rectangle(view, box[:2], box[2:], WHITE, 3)

        out = np.full((view.shape[0] + PANEL_H, view.shape[1], 3), 245, np.uint8)
        out[: view.shape[0]] = view
        y = view.shape[0] + 28
        text(out, f"Continent (text): {self.region or '?  press 1-4'}", 10, y, 0.65)
        text(out, "1 Europe  2 Africa  3 Asia  4 Americas", out.shape[1] - 330, y, 0.45, GRAY, 0)

        y += 32
        text(out, "I see:", 10, y, 0.6)
        x = 80
        for s in stripes:
            x = chip(out, s["word"], x, y)
        if not stripes:
            text(out, "(no stripes - fill the white box with the flag)", 80, y, 0.55, GRAY, 0)

        locked = self.locked()
        y += 34
        if self.region is None:
            text(out, "Press 1, 2, 3 or 4 to tell me the continent.", 10, y, 0.6, RED)
        elif locked is None:
            text(out, "Hold still...  (reading the stripes)", 10, y, 0.6, GRAY)
        else:
            self.draw_guess(out, locked, stripes, y)
        return out

    def locked(self):
        """The stripe list seen in most of the recent frames, or None while it is still changing."""
        if not self.history:
            return None
        seq, n = Counter(self.history).most_common(1)[0]
        return seq if n >= NEED and len(seq) >= 1 else None

    def draw_guess(self, out, seq, stripes, y):
        m = self.model
        live = {s["word"]: s["shares"] for s in stripes}
        tokens = [m.word(self.region)] + [m.visual_token(live.get(w, np.eye(7)[vlm.NAMES.index(w)])) for w in seq]
        probs, att = m.predict(tokens[:2])
        order = np.argsort(-probs)
        guess = m.outputs[order[0]]
        actual = seq[1] if len(seq) > 1 else "END"
        ok = guess == actual
        text(out, f"{self.region} + {seq[0]}  ->  guess: {guess} {100 * probs[order[0]]:.0f}%", 10, y, 0.65)
        text(out, f"video: {actual}   {'MATCH' if ok else 'MISS'}", 10, y + 30, 0.65, GREEN if ok else RED)
        # top-3 bars
        bx = out.shape[1] - 250
        for i, k in enumerate(order[:3]):
            yy = y - 14 + i * 22
            name = m.outputs[k]
            text(out, name, bx, yy + 12, 0.45, BLACK, 0)
            col = BGR[vlm.NAMES.index(name)] if name in vlm.NAMES else GRAY
            w = int(150 * probs[k])
            cv2.rectangle(out, (bx + 70, yy), (bx + 70 + w, yy + 14), col, -1)
            cv2.rectangle(out, (bx + 70, yy), (bx + 220, yy + 14), GRAY, 1)
        # whole flag score
        truth = list(seq) + ["END"]
        right = sum(m.outputs[int(np.argmax(m.predict(tokens[:n])[0]))] == truth[n - 1] for n in range(1, len(tokens) + 1))
        text(out, f"whole flag: {right} of {len(tokens)} guesses match", 10, y + 60, 0.5, GRAY, 0)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Live video + continent -> next flag stripe")
    ap.add_argument("--camera", type=int, default=0, help="webcam number (0 is the built-in one)")
    ap.add_argument("--video", help="use a video file instead of the webcam")
    ap.add_argument("--continent", help="start with this continent (europe, africa, asia, americas)")
    ap.add_argument("--model", default=os.path.join(here, "flag_model_8d.json"))
    ap.add_argument("--out", help="also save the annotated video to this .mp4 file")
    ap.add_argument("--no-window", action="store_true", help="don't open a window (for recorded videos)")
    args = ap.parse_args()

    model = vlm.FlagModel(args.model)
    region = vlm.REGIONS.get(args.continent.strip().lower()) if args.continent else None
    live = Live(model, region)

    cap = cv2.VideoCapture(args.video if args.video else args.camera)
    if not cap.isOpened():
        sys.exit("Could not open the " + ("video file" if args.video else f"camera {args.camera}"))
    fps = cap.get(cv2.CAP_PROP_FPS) or 15
    writer, frozen, shown, shots = None, False, None, 0
    print(f"Model: {os.path.basename(args.model)} ({model.info.get('params')} numbers). "
          "Keys: 1-4 continent, SPACE freeze, S screenshot, Q quit.")

    while True:
        if not frozen:
            ok, frame = cap.read()
            if not ok:
                break
            shown = live.analyze(frame)
            if args.out:
                if writer is None:
                    writer = cv2.VideoWriter(args.out, cv2.VideoWriter_fourcc(*"mp4v"), fps,
                                             (shown.shape[1], shown.shape[0]))
                writer.write(shown)
        if args.no_window:
            continue
        disp = shown.copy()
        if frozen:
            text(disp, "FROZEN (space)", 10, 30, 0.8, WHITE, 2)
        cv2.imshow("flag VLM - live", disp)
        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):
            break
        if key in KEYS:
            live.region = KEYS[key]
            if frozen:                         # redraw the frozen frame with the new continent
                shown = live.analyze(frame)
        elif key == ord(" "):
            frozen = not frozen
        elif key == ord("s"):
            shots += 1
            name = f"flag_live_{shots}.png"
            cv2.imwrite(name, shown)
            print("saved", name)

    cap.release()
    if writer:
        writer.release()
        print("Saved video:", args.out)
    if not args.no_window:
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
