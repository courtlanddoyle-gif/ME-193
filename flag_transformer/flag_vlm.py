"""
Tiny VLM for flags: TEXT (the continent you type) + IMAGE (a photo of a LEGO flag)
-> the trained attention model guesses the next stripe, and we check it against the photo.

Two parallel preprocessing steps, then the same attention model as before:

    text  "EUROPE"  --> word token  --> E[EUROPE]                       \
                                                                         >-- + P[slot] --> attention --> next color
    image (photo)   --> 8x12 patches --> pixel votes --> visual token   /

Vision step (same rules as the class page vision.html / tiny_VLM.py):
  1. Take the middle 80% of the photo (the "white box") and chop it into 8 rows x 12 columns of patches.
  2. Every pixel in the middle half of a patch is turned into hue/saturation/value and
     gets one of the 7 color words by fixed rules. The word with the most votes wins the patch.
  3. Columns (vertical flag) or rows (horizontal flag), whichever is more uniform, give the stripes.
     Equal neighbors merge; anything narrower than 2 patches is thrown away as noise.
  4. Each stripe becomes a VISUAL TOKEN: the vote shares of all its pixels mix the color embeddings,
        token = sum over colors c of  share(c) * E[c]
     A clean stripe (100% one color) gives exactly that color's word vector;
     a blurry or glary stripe gives a blend, so the model "sees" the uncertainty.

Usage:
    python flag_vlm.py photo.jpg                       # asks for the continent
    python flag_vlm.py photo.jpg --continent europe
    python flag_vlm.py photo.jpg --model flag_model.json   # the 2-number model instead of the 8-number one
    python flag_vlm.py --camera                        # take a picture with the webcam (needs opencv-python)
Writes  <photo>_vlm.png  showing the patches, the stripes it read and its guesses.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- vision settings (same as vision.html)
ROWS, COLS, BOX, MIN_RUN, W = 8, 12, 0.8, 2, 640
NAMES = ["black", "white", "red", "orange", "yellow", "green", "blue"]
DISP = [(30, 30, 30), (250, 250, 250), (220, 40, 40), (255, 140, 0), (255, 220, 0), (40, 170, 60), (20, 100, 220)]
T = dict(vBlack=60, sWhite=60, vWhite=110, redLo=8, redHi=165, orange=16, yellow=35, green=85)

REGIONS = {"europe": "EUROPE", "eu": "EUROPE", "africa": "AFRICA", "asia": "ASIA",
           "americas": "AMERICAS", "america": "AMERICAS", "north america": "AMERICAS",
           "south america": "AMERICAS", "central america": "AMERICAS", "caribbean": "AMERICAS"}


# ---------------------------------------------------------------- 1. image -> patch words
def to_hsv(rgb):
    """RGB 0-255 -> OpenCV-style HSV: hue 0-179, saturation 0-255, value 0-255."""
    rgb = rgb.astype(float)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = mx - mn
    safe = np.where(d == 0, 1, d)
    h = np.where(mx == r, 60 * (((g - b) / safe) % 6),
        np.where(mx == g, 60 * ((b - r) / safe + 2), 60 * ((r - g) / safe + 4)))
    h = np.where(d == 0, 0, h)
    h = np.round(h / 2) % 180
    s = np.where(mx == 0, 0, np.round(255 * d / np.where(mx == 0, 1, mx)))
    return h, s, mx


def pixel_words(rgb):
    """The 7 rules: every pixel becomes the index of a color word."""
    h, s, v = to_hsv(rgb)
    w = np.full(h.shape, 6)                                   # 7: anything else -> blue
    w = np.where(h < T["green"], 5, w)                        # 6: green
    w = np.where(h < T["yellow"], 4, w)                       # 5: yellow
    w = np.where(h < T["orange"], 3, w)                       # 4: orange
    w = np.where((h < T["redLo"]) | (h >= T["redHi"]), 2, w)  # 3: red
    w = np.where(s < T["sWhite"], np.where(v > T["vWhite"], 1, 0), w)  # 2: white / black
    w = np.where(v < T["vBlack"], 0, w)                       # 1: very dark -> black
    return w


def read_patches(img):
    """Returns the resized image, the box, a ROWS x COLS grid of winning words,
    and the vote counts (ROWS x COLS x 7)."""
    img = img.convert("RGB")
    H = round(W * img.height / img.width)
    img = img.resize((W, H), Image.BILINEAR)
    px = np.asarray(img)
    x0, y0 = int(W * (1 - BOX) / 2), int(H * (1 - BOX) / 2)
    x1, y1 = W - x0, H - y0
    words = pixel_words(px[y0:y1, x0:x1])           # classify every pixel in the box once
    grid = np.zeros((ROWS, COLS), dtype=int)
    counts = np.zeros((ROWS, COLS, 7), dtype=int)
    rects = {}
    for r in range(ROWS):
        for c in range(COLS):
            xa, xb = x0 + (x1 - x0) * c // COLS, x0 + (x1 - x0) * (c + 1) // COLS
            ya, yb = y0 + (y1 - y0) * r // ROWS, y0 + (y1 - y0) * (r + 1) // ROWS
            ca, cb = xa + (xb - xa) // 4, xb - (xb - xa) // 4           # middle half only
            cya, cyb = ya + (yb - ya) // 4, yb - (yb - ya) // 4
            votes = np.bincount(words[cya - y0:cyb - y0, ca - x0:cb - x0].ravel(), minlength=7)
            counts[r, c] = votes
            grid[r, c] = int(np.argmax(votes))                         # most votes wins
            rects[r, c] = (xa, ya, xb, yb)
    return img, (x0, y0, x1, y1), grid, counts, rects


# ---------------------------------------------------------------- 2. patches -> stripes
def mode(line):
    return int(np.argmax(np.bincount(line, minlength=7)))


def runs(words):
    """Merge equal neighbors, drop runs shorter than MIN_RUN. Returns [(word, [line indexes])]."""
    out, i = [], 0
    while i < len(words):
        j = i
        while j < len(words) and words[j] == words[i]:
            j += 1
        if j - i >= MIN_RUN:
            if out and out[-1][0] == words[i]:
                out[-1][1].extend(range(i, j))
            else:
                out.append((words[i], list(range(i, j))))
        i = j
    return out


def read_stripes(grid, counts):
    cols, rows = grid.T, grid
    purity = lambda lines: sum(int((l == mode(l)).sum()) for l in lines)
    vertical = purity(cols) >= purity(rows)
    lines = cols if vertical else rows
    stripes = []
    for word, idx in runs([mode(l) for l in lines]):
        votes = counts[:, idx, :].sum((0, 1)) if vertical else counts[idx, :, :].sum((0, 1))
        stripes.append({"word": NAMES[word], "shares": votes / votes.sum(), "lines": idx})
    return ("vertical" if vertical else "horizontal"), stripes


# ---------------------------------------------------------------- 3. the language model (any D)
class FlagModel:
    def __init__(self, path):
        m = json.load(open(path))
        self.vocab = m["vocab"]
        self.outputs = m.get("outputs", self.vocab[:8])
        self.E = np.array(m["emb"])
        self.P = np.array(m["pos"])
        self.Wq, self.Wk, self.Wv = (np.array(m[k]) for k in ("Wq", "Wk", "Wv"))
        self.Wo, self.bo = np.array(m["Wo"]), np.array(m["bo"])
        self.D = self.E.shape[1]
        self.info = m

    def word(self, w):
        return self.E[self.vocab.index(w)]

    def visual_token(self, shares):
        """Mix the color word vectors by the stripe's pixel vote shares."""
        return sum(shares[k] * self.word(NAMES[k]) for k in range(7))

    def predict(self, tokens):
        """tokens: list of input vectors (already embedded). Returns probabilities for the next word."""
        h = np.array(tokens) + self.P[: len(tokens)]
        q, k, v = h @ self.Wq.T, h @ self.Wk.T, h @ self.Wv.T
        s = k @ q[-1] / np.sqrt(self.D)          # the last word looks at itself and everything before
        a = np.exp(s - s.max())
        a /= a.sum()
        o = h[-1] + a @ v                        # residual: o = h + c
        z = self.Wo @ o + self.bo
        p = np.exp(z - z.max())
        return p / p.sum(), a


# ---------------------------------------------------------------- picture in, picture out
def take_photo(path):
    try:
        import cv2
    except ImportError:
        sys.exit("--camera needs OpenCV:  pip install opencv-python   (or pass a photo file instead)")
    cam = cv2.VideoCapture(0)
    print("Hold the flag so it fills the middle of the picture. Press SPACE to take it, Q to quit.")
    while True:
        ok, frame = cam.read()
        if not ok:
            sys.exit("could not read from the camera")
        show = frame.copy()
        hh, ww = show.shape[:2]
        cv2.rectangle(show, (int(ww * 0.1), int(hh * 0.1)), (int(ww * 0.9), int(hh * 0.9)), (255, 255, 255), 2)
        cv2.imshow("flag camera", show)
        key = cv2.waitKey(30) & 0xFF
        if key == ord(" "):
            cv2.imwrite(path, frame)
            break
        if key == ord("q"):
            sys.exit()
    cam.release()
    cv2.destroyAllWindows()
    return path


def font(size):
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", size)
    except OSError:
        return ImageFont.load_default()


def draw_result(img, box, grid, rects, region, orientation, stripes, guess_rows, out_path):
    pic = img.copy()
    d = ImageDraw.Draw(pic)
    for (r, c), (xa, ya, xb, yb) in rects.items():
        d.rectangle([xa, ya, xb, yb], outline=(255, 255, 255))
        cx, cy, rad = (xa + xb) / 2, (ya + yb) / 2, max(3, (xb - xa) / 6)
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=DISP[grid[r, c]], outline=(0, 0, 0))
    d.rectangle(box, outline=(255, 255, 255), width=3)

    panel_h = 70 + 34 * len(guess_rows)
    out = Image.new("RGB", (pic.width, pic.height + panel_h), (245, 245, 245))
    out.paste(pic, (0, 0))
    d = ImageDraw.Draw(out)
    y = pic.height + 10
    d.text((10, y), f"Text: {region}    Image: {orientation} stripes", font=font(18), fill=(20, 20, 20))
    x = 10
    y += 30
    d.text((x, y), "I see:", font=font(16), fill=(20, 20, 20))
    x += 60
    for s in stripes:
        k = NAMES.index(s["word"])
        d.ellipse([x, y + 2, x + 14, y + 16], fill=DISP[k], outline=(0, 0, 0))
        d.text((x + 18, y), s["word"], font=font(16), fill=(20, 20, 20))
        x += 30 + int(d.textlength(s["word"], font=font(16)))
    y += 30
    for context, guess, pct, actual, ok in guess_rows:
        col = (30, 140, 60) if ok else (200, 40, 40)
        d.text((10, y), f"{context}  ->  guess {guess} ({pct:.0f}%)   photo: {actual}   {'MATCH' if ok else 'MISS'}",
               font=font(15), fill=col)
        y += 34
    out.save(out_path)


# ---------------------------------------------------------------- main
def ask_region(given):
    while True:
        text = given if given is not None else input("Which continent is this flag from? (Europe, Africa, Asia, Americas): ")
        key = text.strip().lower()
        if key in REGIONS:
            return REGIONS[key]
        print(f"  Sorry, I only know Europe, Africa, Asia or Americas (got '{text}').")
        if given is not None:
            sys.exit(1)


def bar(p, width=24):
    return "#" * int(round(p * width))


def main():
    ap = argparse.ArgumentParser(description="Text + image -> next flag stripe")
    ap.add_argument("photo", nargs="?", help="photo of a LEGO flag")
    ap.add_argument("--camera", action="store_true", help="take the photo with the webcam")
    ap.add_argument("--continent", help="skip the question, e.g. --continent europe")
    ap.add_argument("--model", default=os.path.join(HERE, "flag_model_8d.json"))
    args = ap.parse_args()

    if args.camera:
        args.photo = take_photo(os.path.join(os.getcwd(), "camera_flag.jpg"))
    if not args.photo:
        ap.error("give a photo file or --camera")

    model = FlagModel(args.model)
    print(f"Model: {os.path.basename(args.model)}  ({model.info.get('params')} numbers, vectors of {model.D})")

    # ---- image branch
    img, box, grid, counts, rects = read_patches(Image.open(args.photo))
    orientation, stripes = read_stripes(grid, counts)
    print("\nWhat the camera sees (one word per patch):")
    for row in grid:
        print("   " + " ".join(f"{NAMES[w]:>6}" for w in row))
    if not stripes:
        sys.exit("\nI could not find any stripes. Make the flag fill the middle 80% of the photo.")
    print(f"\nStripes ({orientation}): " + "  ".join(s["word"] for s in stripes))
    for i, s in enumerate(stripes, 1):
        top = sorted(range(7), key=lambda k: -s["shares"][k])[:2]
        mix = ", ".join(f"{NAMES[k]} {100 * s['shares'][k]:.0f}%" for k in top if s["shares"][k] > 0.005)
        print(f"   stripe {i}: {s['word']:<7} pixel votes: {mix}")
    stripes = stripes[: len(model.P) - 1]           # the model has room for the region + 5 stripes

    # ---- text branch
    region = ask_region(args.continent)

    # ---- tokens: 1 text token + visual tokens, then the same attention model
    tokens = [model.word(region)] + [model.visual_token(s["shares"]) for s in stripes]
    print(f"\nTokens going into the model: [{region} (text)] + "
          + " + ".join(f"[{s['word']} (image)]" for s in stripes))
    print("   visual token for stripe 1 = " + np.array2string(tokens[1], precision=2, suppress_small=True))

    # ---- main question: continent + first stripe -> next color, compare with the photo
    probs, att = model.predict(tokens[:2])
    order = np.argsort(-probs)
    guess = model.outputs[order[0]]
    actual = stripes[1]["word"] if len(stripes) > 1 else "END"
    print(f"\n{region} + {stripes[0]['word']}  ->  what comes next?")
    for k in order[:4]:
        print(f"   {model.outputs[k]:<7} {100 * probs[k]:5.1f}%  {bar(probs[k])}")
    print(f"   attention: {region} {100 * att[0]:.0f}%,  {stripes[0]['word']} {100 * att[1]:.0f}%")
    verdict = "MATCH - the guess is the color in the photo" if guess == actual else f"MISS - the photo shows {actual}"
    print(f"Best guess: {guess}.   Photo: {actual}.   {verdict}")

    # ---- the whole flag, one stripe at a time (each guess sees the real stripes so far)
    print("\nWhole flag, stripe by stripe:")
    rows, right = [], 0
    truth = [s["word"] for s in stripes] + ["END"]
    for n in range(1, len(tokens) + 1):
        p, _ = model.predict(tokens[:n])
        g = model.outputs[int(np.argmax(p))]
        ok = g == truth[n - 1]                   # tokens[:n] = region + n-1 stripes, so truth[n-1] is next
        context = " ".join([region] + truth[: n - 1])
        rows.append((context, g, 100 * p.max(), truth[n - 1], ok))
        right += ok
        print(f"   {context:<36} -> guess {g:<7} ({100 * p.max():4.0f}%)  photo: {truth[n - 1]:<7} {'MATCH' if ok else 'miss'}")
    print(f"   {right} of {len(rows)} guesses match the photo")

    out_path = os.path.splitext(args.photo)[0] + "_vlm.png"
    draw_result(img, box, grid, rects, region, orientation, stripes, rows, out_path)
    print(f"\nSaved picture: {out_path}")


if __name__ == "__main__":
    main()
