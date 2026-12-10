"""Engraving-style ink drawing primitives (Cairo).

Everything is drawn in brown ink on a transparent surface. Shapes are given as
lists of control points and smoothed with Catmull-Rom splines, so illustrations
can be authored as plain coordinate lists. Strokes are filled polygons with a
tapered, slightly varying width, like a dip pen. Shading is parallel hatching
(optionally crossed) clipped to a region, as in old engravings.
"""
import math
import random

import cairocffi as cairo
import numpy as np
from PIL import Image

INK = (0x4A / 255, 0x32 / 255, 0x18 / 255)
PAPER = (0xFB / 255, 0xF6 / 255, 0xEF / 255)
BARN_RED = (0x8E / 255, 0x3B / 255, 0x2E / 255)


def catmull(pts, closed=False, n=12):
    """Smooth curve through pts (Catmull-Rom). Returns list of (x, y)."""
    pts = [tuple(map(float, p)) for p in pts]
    if len(pts) < 3:
        if len(pts) == 2:
            (x0, y0), (x1, y1) = pts
            return [(x0 + (x1 - x0) * t / n, y0 + (y1 - y0) * t / n) for t in range(n + 1)]
        return pts
    if closed:
        P = [pts[-1]] + pts + [pts[0], pts[1]]
        segs = len(pts)
    else:
        P = [pts[0]] + pts + [pts[-1]]
        segs = len(pts) - 1
    out = []
    for i in range(segs):
        p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(P[segs + 1] if not closed else out[0])
    return out


class Ink:
    """A drawing sheet. Design coordinates are multiplied by `scale`."""

    def __init__(self, w, h, scale=1.0, seed=1):
        self.w, self.h, self.scale = w, h, scale
        self.W, self.H = int(math.ceil(w * scale)), int(math.ceil(h * scale))
        self.surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, self.W, self.H)
        self.ctx = cairo.Context(self.surf)
        self.ctx.scale(scale, scale)
        self.ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        self.ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        self.rng = random.Random(seed)

    # ---------- paths
    def _path(self, pts, closed=True):
        c = self.ctx
        c.new_path()
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        if closed:
            c.close_path()

    def shape(self, pts, smooth=True):
        return catmull(pts, closed=True) if smooth else list(pts) + [pts[0]]

    # ---------- fills
    def fill(self, pts, color=PAPER, smooth=True, alpha=1.0):
        poly = self.shape(pts, smooth)
        self._path(poly)
        self.ctx.set_source_rgba(*color, alpha)
        self.ctx.fill()
        return poly

    def solid(self, pts, smooth=True, color=INK):
        return self.fill(pts, color=color, smooth=smooth)

    # ---------- strokes
    def line(self, pts, w=2.0, smooth=True, closed=False, taper=0.25, wobble=0.0, color=INK, minw=0.35):
        """Tapered pen stroke through pts."""
        if smooth and len(pts) > 2:
            poly = catmull(pts, closed=closed)
        else:
            poly = list(pts) + ([pts[0]] if closed else [])
            # subdivide straight lines so taper works
            sub = []
            for a, b in zip(poly[:-1], poly[1:]):
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                k = max(2, int(L / 4))
                for i in range(k):
                    sub.append((a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k))
            sub.append(poly[-1])
            poly = sub
        if wobble:
            poly = [(x + self.rng.uniform(-wobble, wobble), y + self.rng.uniform(-wobble, wobble)) for x, y in poly]
        n = len(poly)
        if n < 2:
            return
        # cumulative length
        L = [0.0]
        for a, b in zip(poly[:-1], poly[1:]):
            L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        tot = L[-1] or 1.0
        left, right = [], []
        ph = self.rng.uniform(0, 6.28)
        for i, (x, y) in enumerate(poly):
            a = poly[max(i - 1, 0)]
            b = poly[min(i + 1, n - 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            d = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / d, dx / d
            t = L[i] / tot
            if closed or taper <= 0:
                prof = 1.0
            else:
                e = min(t, 1 - t) / taper
                prof = minw + (1 - minw) * min(1.0, e) ** 0.7
            ww = w * prof * (1 + 0.12 * math.sin(ph + L[i] * 0.05)) / 2
            left.append((x + nx * ww, y + ny * ww))
            right.append((x - nx * ww, y - ny * ww))
        self._path(left + right[::-1])
        self.ctx.set_source_rgb(*color)
        self.ctx.fill()

    def outline(self, pts, w=2.4, smooth=True, color=INK):
        """Closed contour with slightly varying width."""
        self.line(pts, w=w, smooth=smooth, closed=True, color=color)

    def shape_ink(self, pts, w=2.4, smooth=True, fill=PAPER):
        """Fill with paper (hides what's behind) then outline."""
        poly = self.fill(pts, fill, smooth)
        self.line(pts, w=w, smooth=smooth, closed=True)
        return poly

    def dot(self, x, y, r, color=INK):
        self.ctx.new_path()
        self.ctx.arc(x, y, r, 0, 2 * math.pi)
        self.ctx.set_source_rgb(*color)
        self.ctx.fill()

    def circle(self, x, y, r, w=2.0, fill=PAPER):
        pts = [(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
        if fill is not None:
            self.fill(pts, fill)
        self.line(pts, w=w, closed=True)
        return pts

    def arc(self, x, y, r, a0, a1, w=2.0, taper=0.3):
        pts = [(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(a0, a1, 10)]
        self.line(pts, w=w, taper=taper)

    # ---------- hatching
    def hatch(self, region, angle=45, spacing=5.0, w=1.1, cross=False, within=None, smooth=True,
              wave=0.6, jitter=0.8, color=INK, cross_angle=None):
        """Parallel hatching clipped to `region` (and optionally to `within`)."""
        c = self.ctx
        c.save()
        poly = self.shape(region, smooth) if smooth else list(region)
        self._path(poly)
        c.clip()
        if within is not None:
            p2 = self.shape(within, True)
            self._path(p2)
            c.clip()
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        R = math.hypot(max(xs) - min(xs), max(ys) - min(ys)) / 2 + 4
        angles = [angle] + ([cross_angle if cross_angle is not None else angle + 70] if cross else [])
        for ang in angles:
            a = math.radians(ang)
            ux, uy = math.cos(a), math.sin(a)
            vx, vy = -uy, ux
            k = -R
            while k <= R:
                off = k + self.rng.uniform(-jitter, jitter) * 0.5
                p0 = (cx + vx * off - ux * R, cy + vy * off - uy * R)
                pts = []
                steps = 8
                for s in range(steps + 1):
                    t = s / steps
                    px = p0[0] + ux * 2 * R * t
                    py = p0[1] + uy * 2 * R * t
                    wv = math.sin(t * 6.0 + k) * wave
                    pts.append((px + vx * wv, py + vy * wv))
                self.line(pts, w=w * self.rng.uniform(0.8, 1.15), taper=0.08, color=color)
                k += spacing
        c.restore()

    def strokes_along(self, curve, n, length, angle_off=0.0, w=1.2, side=1, curl=0.0, smooth=True):
        """Short feather/fur strokes leaving a curve."""
        pts = catmull(curve, closed=False) if smooth else curve
        L = len(pts)
        for i in range(n):
            j = int((i + 0.5) / n * (L - 1))
            a = pts[max(j - 1, 0)]
            b = pts[min(j + 1, L - 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            d = math.hypot(dx, dy) or 1
            nx, ny = -dy / d * side, dx / d * side
            ang = math.atan2(ny, nx) + angle_off + self.rng.uniform(-0.15, 0.15)
            ln = length * self.rng.uniform(0.75, 1.2)
            x, y = pts[j]
            mx = x + math.cos(ang) * ln * 0.5 + math.cos(ang + 1.57) * curl
            my = y + math.sin(ang) * ln * 0.5 + math.sin(ang + 1.57) * curl
            ex, ey = x + math.cos(ang) * ln, y + math.sin(ang) * ln
            self.line([(x, y), (mx, my), (ex, ey)], w=w, taper=0.5)

    def scallops(self, x0, y0, x1, y1, n, size, w=1.2, flip=1):
        """A row of small U-shaped feather scallops from (x0,y0) to (x1,y1)."""
        for i in range(n):
            t = (i + 0.5) / n
            x = x0 + (x1 - x0) * t + self.rng.uniform(-1, 1)
            y = y0 + (y1 - y0) * t + self.rng.uniform(-1, 1)
            s = size * self.rng.uniform(0.85, 1.15)
            self.line([(x - s, y), (x - s * 0.6, y + s * 0.8 * flip), (x, y + s * flip),
                       (x + s * 0.6, y + s * 0.8 * flip), (x + s, y)], w=w, taper=0.4)

    # ---------- export
    def image(self):
        """Return straight-alpha RGBA PIL image."""
        self.surf.flush()
        buf = np.ndarray((self.H, self.W, 4), dtype=np.uint8, buffer=self.surf.get_data(),
                         strides=(self.surf.get_stride(), 4, 1)).copy()
        # cairo: premultiplied BGRA
        b, g, r, a = [buf[..., i].astype(np.float32) for i in range(4)]
        af = np.maximum(a, 1) / 255.0
        out = np.stack([np.clip(r / af, 0, 255), np.clip(g / af, 0, 255), np.clip(b / af, 0, 255), a], -1)
        return Image.fromarray(out.astype(np.uint8), "RGBA")
