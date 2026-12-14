"""Page, cut-outs, photo prints and text cards: the slide theme brought to life."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

W, H = 1920, 1080
FPS = 30
STEP = 3  # illustration motion is held 3 frames -> 10 fps
CREAM = (0xF8, 0xF1, 0xEA)
BROWN = (0x4A, 0x32, 0x18)
PAPER = (0xFB, 0xF6, 0xEF)
BAND = 32  # px, measured from the slides at 1080p (top and bottom)

FONT_DIR = __file__.rsplit("/", 2)[0] + "/fonts"
TITLE_FONT = FONT_DIR + "/ZenAntique-Regular.ttf"
BODY_FONT = FONT_DIR + "/Outfit-Regular.ttf"
BODY_FONT_MED = FONT_DIR + "/Outfit-Medium.ttf"


# --------------------------------------------------------------------------- page
_page_cache = {}


def page():
    """Cream page with faint, static paper grain and the slide bands."""
    if "page" in _page_cache:
        return _page_cache["page"].copy()
    rng = np.random.default_rng(42)
    base = np.ones((H, W, 3), np.float32) * np.array(CREAM, np.float32)
    fine = rng.normal(0, 1, (H, W)).astype(np.float32)
    coarse = ndimage.gaussian_filter(rng.normal(0, 1, (H // 4, W // 4)).astype(np.float32), 3)
    coarse = np.kron(coarse, np.ones((4, 4), np.float32))[:H, :W]
    coarse /= coarse.std() + 1e-6
    fibres = ndimage.gaussian_filter(rng.normal(0, 1, (H, W)).astype(np.float32), (0.6, 6))
    fibres /= fibres.std() + 1e-6
    g = fine * 1.4 + coarse * 0.7 + fibres * 0.6
    base += g[..., None] * np.array([1.0, 0.95, 0.85], np.float32)
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    _page_cache["page"] = img
    return img.copy()


def bands(frame):
    d = ImageDraw.Draw(frame)
    d.rectangle([0, 0, W, BAND - 1], fill=BROWN + (255,))
    d.rectangle([0, H - BAND, W, H], fill=BROWN + (255,))
    return frame


# --------------------------------------------------------------------------- cut-outs
def make_cutout(art, margin=9, seed=0, shadow=(6, 8), shadow_blur=6, shadow_alpha=0.30):
    """Turn ink art (RGBA) into a hand-cut paper piece with a soft lifted shadow.

    Returns (sprite RGBA, anchor offset) where anchor offset is where the art's
    (0,0) sits inside the sprite."""
    rng = np.random.default_rng(seed)
    pad = margin + 24
    a = np.array(art)
    h, w = a.shape[:2]
    big = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.uint8)
    big[pad:pad + h, pad:pad + w] = a
    alpha = big[..., 3] > 20
    alpha = ndimage.binary_closing(alpha, iterations=4)
    alpha = ndimage.binary_fill_holes(alpha)
    dist = ndimage.distance_transform_edt(~alpha)
    # scissor wobble: low-frequency noise on the cut distance, plus a few straight-ish facets
    nz = ndimage.gaussian_filter(rng.normal(0, 1, dist.shape), 14)
    nz /= np.abs(nz).max() + 1e-6
    nz2 = ndimage.gaussian_filter(rng.normal(0, 1, dist.shape), 3)
    nz2 /= np.abs(nz2).max() + 1e-6
    cut = dist < (margin + nz * margin * 0.55 + nz2 * 1.2)
    cut = ndimage.binary_opening(cut, iterations=2)
    cut = ndimage.binary_fill_holes(cut)
    cutf = ndimage.gaussian_filter(cut.astype(np.float32), 0.7)
    # paper with grain + slightly darker cut edge
    paper = np.ones(cut.shape + (3,), np.float32) * np.array(PAPER, np.float32)
    paper += rng.normal(0, 2.0, cut.shape)[..., None]
    edge = cut & ~ndimage.binary_erosion(cut, iterations=2)
    paper[edge] *= 0.93
    out = np.zeros(cut.shape + (4,), np.float32)
    out[..., :3] = paper
    out[..., 3] = cutf * 255
    # ink over paper
    ia = big[..., 3:4].astype(np.float32) / 255
    out[..., :3] = out[..., :3] * (1 - ia) + big[..., :3].astype(np.float32) * ia
    piece = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")
    # shadow
    sx, sy = shadow
    sh = np.zeros_like(cutf)
    sh = ndimage.shift(cutf, (sy, sx), order=1)
    sh = ndimage.gaussian_filter(sh, shadow_blur) * shadow_alpha
    sprite = np.zeros(cut.shape + (4,), np.float32)
    sprite[..., :3] = np.array(BROWN, np.float32) * 0.6
    sprite[..., 3] = sh * 255
    spr = Image.fromarray(np.clip(sprite, 0, 255).astype(np.uint8), "RGBA")
    spr.alpha_composite(piece)
    return spr, (pad, pad)


class Cutout:
    """A paper piece. Place it by where its art origin should land on the page."""

    def __init__(self, art, seed=0, boil=False, margin=9, **kw):
        self.sprite, self.anchor = make_cutout(art, margin=margin, seed=seed, **kw)
        self.seed = seed
        self.boil = boil
        self._cache = {}

    def posed(self, step, rot=0.0):
        """Sprite for a 10 fps step: tiny random rotation (+-1 deg) and offset (+-2 px)."""
        if not self.boil:
            key = ("still", round(rot, 2))
            r = rot
            ox = oy = 0
        else:
            rr = random.Random(self.seed * 7919 + step)
            r = rot + rr.uniform(-1.0, 1.0)
            ox, oy = rr.randint(-2, 2), rr.randint(-2, 2)
            key = (round(r, 2),)
        if key not in self._cache:
            if abs(r) < 1e-3:
                im = self.sprite
                cx, cy = 0, 0
            else:
                im = self.sprite.rotate(r, resample=Image.BICUBIC, expand=True)
                cx = (im.width - self.sprite.width) / 2
                cy = (im.height - self.sprite.height) / 2
            if len(self._cache) > 64:
                self._cache.clear()
            self._cache[key] = (im, cx, cy)
        im, cx, cy = self._cache[key]
        return im, int(round(-self.anchor[0] - cx + ox)), int(round(-self.anchor[1] - cy + oy))

    def draw(self, frame, x, y, step, rot=0.0):
        im, dx, dy = self.posed(step, rot)
        _paste_clipped(frame, im, int(round(x)) + dx, int(round(y)) + dy)

    @property
    def size(self):
        return self.sprite.width - 2 * self.anchor[0], self.sprite.height - 2 * self.anchor[1]


def _paste_clipped(frame, im, x, y):
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + im.width, frame.width), min(y + im.height, frame.height)
    if x1 <= x0 or y1 <= y0:
        return
    frame.alpha_composite(im.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


def paste(frame, im, x, y):
    _paste_clipped(frame, im, int(round(x)), int(round(y)))


# --------------------------------------------------------------------------- photo prints
def print_frame(img, height, tilt=-2.0, border=16, seed=0):
    """A photo print: thin cream border, fixed tilt, soft shadow. Returns (sprite, inner_box_fn)."""
    ratio = img.width / img.height
    ih = height
    iw = int(round(ih * ratio))
    photo = img.convert("RGB").resize((iw, ih), Image.LANCZOS)
    pw, ph = iw + 2 * border, ih + 2 * border
    card = Image.new("RGBA", (pw, ph), PAPER + (255,))
    card.paste(photo, (border, border))
    d = ImageDraw.Draw(card)
    d.rectangle([0, 0, pw - 1, ph - 1], outline=(0xE4, 0xD8, 0xC8, 255), width=1)
    return _tilt_with_shadow(card, tilt)


def _tilt_with_shadow(card, tilt, shadow=(7, 10), blur=9, alpha=0.32):
    pad = 40
    cw, ch = card.size
    canvas = Image.new("RGBA", (cw + 2 * pad, ch + 2 * pad), (0, 0, 0, 0))
    m = Image.new("L", canvas.size, 0)
    m.paste(255, (pad + shadow[0], pad + shadow[1], pad + shadow[0] + cw, pad + shadow[1] + ch))
    m = m.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * alpha))
    sh = Image.new("RGBA", canvas.size, tuple(int(c * 0.6) for c in BROWN) + (0,))
    sh.putalpha(m)
    canvas.alpha_composite(sh)
    canvas.alpha_composite(card, (pad, pad))
    out = canvas.rotate(tilt, resample=Image.BICUBIC, expand=True)
    return out


class VideoPrint:
    """A photo print whose picture is a playing clip. Tilt is fixed while it plays."""

    def __init__(self, frame_w, frame_h, height, tilt=-2.0, border=16):
        self.h = height
        self.w = int(round(height * frame_w / frame_h))
        self.border = border
        self.tilt = tilt
        self.pw, self.ph = self.w + 2 * border, self.h + 2 * border

    def render(self, frame_rgb):
        card = Image.new("RGBA", (self.pw, self.ph), PAPER + (255,))
        card.paste(frame_rgb.resize((self.w, self.h), Image.LANCZOS), (self.border, self.border))
        d = ImageDraw.Draw(card)
        d.rectangle([0, 0, self.pw - 1, self.ph - 1], outline=(0xE4, 0xD8, 0xC8, 255), width=1)
        return _tilt_with_shadow(card, self.tilt)


# --------------------------------------------------------------------------- text
class TextBlock:
    """Crisp static text rendered once. kind: title | body | box (cream on brown) | label."""

    def __init__(self, lines, kind="body", size=None, x=0, y=0, align="left", width=None,
                 pad=(30, 22), line_gap=1.22, font=None, bullet=False):
        if isinstance(lines, str):
            lines = [lines]
        self.lines, self.kind, self.x, self.y = lines, kind, x, y
        if kind == "title":
            size = size or 96
            font = font or TITLE_FONT
            fg, bg = BROWN, None
        elif kind == "box":
            size = size or 46
            font = font or BODY_FONT
            fg, bg = CREAM, BROWN
        else:
            size = size or 48
            font = font or BODY_FONT
            fg, bg = BROWN, None
        self.size = size
        f = ImageFont.truetype(font, size)
        asc, desc = f.getmetrics()
        lh = int(round(size * line_gap))
        widths = [f.getlength(l) for l in lines]
        tw = int(math.ceil(max(widths)))
        th = lh * (len(lines) - 1) + asc + desc
        px, py = pad if bg else (0, 0)
        bul = int(size * 0.85) if bullet else 0
        if bullet:
            px = bul
        bw = (width or tw + 2 * px) if bg else tw + bul
        im = Image.new("RGBA", (int(bw), th + 2 * py), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if bg:
            d.rectangle([0, 0, im.width, im.height], fill=bg + (255,))
        if bullet:
            r = size * 0.13
            cy = py + (asc + desc) * 0.55
            d.ellipse([size * 0.12, cy - r, size * 0.12 + 2 * r, cy + r], fill=fg + (255,))
        for i, l in enumerate(lines):
            lw = widths[i]
            if align == "center":
                lx = (im.width - lw) / 2
            else:
                lx = px
            d.text((int(round(lx)), py + i * lh), l, font=f, fill=fg + (255,))
        self.im = im
        if align == "center" and kind != "box":
            self.x = int(round(x - im.width / 2))
        elif bullet:
            self.x = int(round(x - bul))
        self.line_boxes = [(self.x, self.y + py + i * lh, self.x + im.width, self.y + py + i * lh + asc + desc)
                           for i in range(len(lines))]

    @property
    def box(self):
        return (self.x, self.y, self.x + self.im.width, self.y + self.im.height)

    @property
    def words(self):
        return sum(len(l.split()) for l in self.lines)

    def draw(self, frame, opacity=1.0):
        if opacity <= 0:
            return
        im = self.im
        if opacity < 1:
            im = im.copy()
            a = im.getchannel("A").point(lambda v: int(v * opacity))
            im.putalpha(a)
        frame.alpha_composite(im, (self.x, self.y))
