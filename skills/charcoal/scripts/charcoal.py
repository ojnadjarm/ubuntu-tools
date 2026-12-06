"""Charcoal and chalk on black paper made with code: paper tooth, pressure-vs-tooth deposit, chalk hatching, stump smudge, eraser lifts, chalk lettering."""
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(os.path.dirname(HERE), "fonts")
os.environ.setdefault("FONTCONFIG_FILE", os.path.join(FONTS, "fonts.conf"))
import cairo  # noqa: E402  (after FONTCONFIG_FILE)

PAPER = np.array([0.046, 0.045, 0.050], np.float32)
CHALK = np.array([0.93, 0.91, 0.86], np.float32)
SANGUINE = np.array([0.78, 0.36, 0.24], np.float32)
EMBER = np.array([0.50, 0.16, 0.10], np.float32)
CHARCOAL = np.array([0.24, 0.24, 0.26], np.float32)
HAND = "Caveat"


def noise(h, w, scale, seed):
    """Smooth value noise, about unit amplitude, feature size `scale` px."""
    rng = np.random.default_rng(abs(int(seed)))
    g = rng.standard_normal((int(h / scale) + 3, int(w / scale) + 3)).astype(np.float32)
    big = cv2.resize(g, (int(g.shape[1] * scale), int(g.shape[0] * scale)), interpolation=cv2.INTER_CUBIC)
    return big[:h, :w]


def hash1(k, seed=0):
    """Random 0..1 per integer index (line, stroke)."""
    return np.mod(np.sin(k * 12.9898 + seed * 78.233) * 43758.5453, 1.0)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def blur(x, s):
    return cv2.GaussianBlur(x, (0, 0), s) if s > 0.05 else x


class Paper:
    """Black pastel paper: `tooth` 0..1 equalised (peaks catch chalk first), `soft` tooth, `relief` shading, mottled `base` colour."""

    def __init__(self, h, w, seed=1):
        self.h, self.w = h, w
        n = 0.45 * noise(h, w, 1.4, seed) + 0.6 * noise(h, w, 2.6, seed + 1) + 0.35 * noise(h, w, 5.5, seed + 2)
        n += 0.18 * noise(h, w, 24, seed + 3)
        y = np.arange(h, dtype=np.float32)[:, None]
        n += 0.07 * np.sin(2 * np.pi * y / 5.3 + 1.4 * noise(h, w, 60, seed + 4))
        o = n.ravel().argsort()
        r = np.empty(o.size, np.float32)
        r[o] = np.linspace(0, 1, o.size, dtype=np.float32)
        self.tooth = r.reshape(h, w)
        self.soft = blur(self.tooth, 2.2)
        self.soft = (self.soft - self.soft.mean()) / (self.soft.std() * 4) + 0.5
        gy, gx = np.gradient(blur(self.tooth, 0.8))
        self.relief = np.clip(-(gx + gy) * 2.2, -1, 1).astype(np.float32)
        m = 1 + 0.09 * noise(h, w, 170, seed + 5) + 0.04 * noise(h, w, 30, seed + 6)
        self.base = PAPER[None, None, :] * m[..., None]
        Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
        self.Y, self.X = Y, X
        d = ((X - 0.36 * w) / w) ** 2 + ((Y - 0.30 * h) / h) ** 2
        self.light = (1.06 - 0.32 * d).astype(np.float32)


def deposit(P, paper, soft=0.10, tooth=None):
    """Chalk coverage for pressure P (0..~1.3): a stroke at pressure P covers the paper where tooth > 1 - P."""
    t = paper.tooth if tooth is None else tooth
    return smooth(0.0, soft, P - (1 - t))


def stump(S, paper, streak=None):
    """Stumped (smudged) chalk: pressed into the valleys, finer grain, optional smear streaks 0..1."""
    v = S * (0.55 + 0.45 * np.clip(paper.soft, 0, 1))
    if streak is not None:
        v = v * (0.72 + 0.56 * streak)
    return np.clip(v, 0, 1)


def streaks(a, ds, seed=0):
    """Smear streaks along iso-a lines: smooth 1D noise across a with period ~ds (world units)."""
    q = a / ds
    k = np.floor(q)
    f = q - k
    f = f * f * (3 - 2 * f)
    return hash1(k, seed) * (1 - f) + hash1(k + 1, seed) * f


def hatch(a, b, cov, s=6.5, seg=1.0, seed=0, base=1e-3, gap=0.18, width=0.95, wob=None):
    """Pressure of chalk strokes along iso-a lines (LOD keeps ~s px spacing), broken into tapered strokes along b (seg world units).
    cov 0..1 sets stroke width and pressure; wob (px field) lets lines wander off parallel; returns P for `deposit`."""
    gy, gx = np.gradient(a)
    ga = np.hypot(gx, gy) + 1e-9
    if wob is not None:
        a = a + wob * ga
    lv = np.log2(np.maximum(s * ga / base, 1e-9))
    L = np.floor(lv)
    f = lv - L
    d0 = base * np.exp2(L)
    q = a / d0
    k = np.round(q)
    dist = np.abs(q - k) * d0 / ga
    odd = np.mod(k, 2.0) != 0
    fade = np.where(odd, np.clip(1.0 - f, 0, 1) ** 1.5, 1.0)
    kid = k + L * 131.0
    u = b / (seg * (0.75 + 0.5 * hash1(kid, seed + 1))) + hash1(kid, seed + 2)
    j = np.floor(u)
    uf = u - j
    g = gap * (0.6 + 0.8 * hash1(kid * 7.0 + j, seed + 3))
    prof = smooth(0.0, 0.07, uf) * (1 - smooth(1 - g - 0.28, 1 - g, uf)) * (1.08 - 0.28 * uf)
    c = np.clip(cov, 0, 1.2)
    w = s * 0.5 * width * np.sqrt(c) * (0.75 + 0.5 * hash1(kid * 3.0 + j, seed + 4)) + 0.35
    lat = np.clip(1 - (dist / w) ** 2, 0, 1) ** 0.6
    return (0.35 + 0.85 * c) * prof * lat * fade * (0.8 + 0.4 * hash1(kid * 5.0 + j, seed + 5)) * (c > 0.02)


class Frame:
    """Trois-crayons composite on the paper: lay(coverage, pigment) in painting order, then photograph()."""

    def __init__(self, paper):
        self.p = paper
        self.c = paper.base.copy()

    def lay(self, cov, pig, a=1.0):
        m = np.clip(cov * a, 0, 1)[..., None]
        self.c = self.c * (1 - m) + pig[None, None, :] * m

    def tint(self, cov, cols):
        """Lay a coverage with a per-pixel pigment (H, W, 3)."""
        m = np.clip(cov, 0, 1)[..., None]
        self.c = self.c * (1 - m) + cols * m

    def photograph(self, flicker=0.0):
        """The sheet under a raking light: relief on the tooth, falloff, slight exposure flicker; returns uint8 RGB."""
        lum = self.c.mean(axis=2, keepdims=True)
        rel = 1 + (0.10 + 0.10 * lum) * self.p.relief[..., None]
        img = self.c * rel * self.p.light[..., None] * (1 + flicker)
        img = np.clip(img, 0, 1) ** (1 / 1.04)
        return (img * 255 + 0.5).astype(np.uint8)


class Sheet:
    """A cairo A8 layer: chalk lines (pressure along the path from width), filled shapes and hand lettering."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.surf = cairo.ImageSurface(cairo.FORMAT_A8, w, h)
        self.ctx = cairo.Context(self.surf)
        self.ctx.set_antialias(cairo.ANTIALIAS_GRAY)
        self.ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        self.ctx.set_line_join(cairo.LINE_JOIN_ROUND)

    def array(self):
        self.surf.flush()
        st = self.surf.get_stride()
        return np.frombuffer(self.surf.get_data(), np.uint8).reshape(self.h, st)[:, :self.w].astype(np.float32) / 255

    def line(self, pts, w, alpha=1.0, wob=0.0, seed=0, taper=0.18):
        """A chalk stick line: width w px with tapered ends, slight hand wobble."""
        p = np.asarray(pts, np.float64)
        if len(p) < 2:
            return
        seg = np.hypot(*np.diff(p, axis=0).T)
        Lt = seg.sum()
        if Lt < 0.5:
            return
        m = max(4, int(Lt / 3))
        cl = np.concatenate([[0], np.cumsum(seg)])
        u = np.linspace(0, Lt, m)
        x, y = np.interp(u, cl, p[:, 0]), np.interp(u, cl, p[:, 1])
        tx, ty = np.gradient(x), np.gradient(y)
        tn = np.hypot(tx, ty) + 1e-9
        nx, ny = -ty / tn, tx / tn
        if wob:
            rng = np.random.default_rng(abs(int(seed)))
            jit = np.interp(u, np.linspace(0, Lt, 7), rng.normal(0, wob, 7))
            x, y = x + nx * jit, y + ny * jit
        e = u / Lt
        prof = np.clip(np.minimum(e, 1 - e) / max(taper, 1e-3), 0, 1) ** 0.5
        hw = np.maximum(w * 0.5 * (0.35 + 0.65 * prof), 0.3)
        c = self.ctx
        c.move_to(x[0] + nx[0] * hw[0], y[0] + ny[0] * hw[0])
        for i in range(1, m):
            c.line_to(x[i] + nx[i] * hw[i], y[i] + ny[i] * hw[i])
        for i in range(m - 1, -1, -1):
            c.line_to(x[i] - nx[i] * hw[i], y[i] - ny[i] * hw[i])
        c.close_path()
        c.set_source_rgba(0, 0, 0, alpha)
        c.fill()

    def text(self, s, x, y, size, anchor="c", alpha=1.0, family=HAND, bold=True):
        """Hand lettering, baseline at y; anchor l/c/r. Returns the advance width."""
        c = self.ctx
        c.save()
        c.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
        c.set_font_size(size)
        ext = c.text_extents(s)
        dx = {"l": 0, "c": -ext.x_advance / 2, "r": -ext.x_advance}[anchor]
        c.move_to(x + dx, y)
        c.text_path(s)
        c.set_source_rgba(0, 0, 0, alpha)
        c.fill()
        c.restore()
        return ext.x_advance

    def width(self, s, size, family=HAND, bold=True):
        c = self.ctx
        c.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
        c.set_font_size(size)
        return c.text_extents(s).x_advance


def chalk_line_pressure(mask, paper, seed=0, var=0.25, scale=26):
    """Line mask -> stroke pressure with slow pressure variation along the line (the hand presses and lifts)."""
    return mask * (1.0 - var + var * 1.6 * (0.5 + 0.5 * noise(paper.h, paper.w, scale, seed)))


def wrap_balanced(s, size, maxw):
    """Split a caption into 1-2 lines of near-equal width."""
    sh = Sheet(8, 8)
    if sh.width(s, size) <= maxw:
        return [s]
    words = s.split()
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        sc = max(sh.width(a, size), sh.width(b, size))
        if best is None or sc < best[0]:
            best = (sc, [a, b])
    return [s] if best is None else best[1]
