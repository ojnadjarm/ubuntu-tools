"""Copperplate engraving made with code: tone + coordinate fields -> burin lines (LOD, swell, cross-hatch, lozenge dots, flicks) -> intaglio print."""
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(os.path.dirname(HERE), "fonts")
os.environ.setdefault("FONTCONFIG_FILE", os.path.join(FONTS, "fonts.conf"))
import cairo  # noqa: E402  (after FONTCONFIG_FILE)

PAPER = np.array([238, 231, 214], np.float32) / 255
INK = np.array([27, 24, 23], np.float32) / 255
ROMAN, ITALIC, CAPS = "IM FELL English", "IM FELL English", "IM FELL English SC"


def noise(h, w, scale, seed):
    """Smooth value noise, about unit amplitude, feature size `scale` px."""
    rng = np.random.default_rng(abs(int(seed)))
    g = rng.standard_normal((int(h / scale) + 3, int(w / scale) + 3)).astype(np.float32)
    big = cv2.resize(g, (int(g.shape[1] * scale), int(g.shape[0] * scale)), interpolation=cv2.INTER_CUBIC)
    return big[:h, :w]


def hash1(k, seed=0):
    """Per-line random 0..1 from an integer line index."""
    return np.mod(np.sin(k * 12.9898 + seed * 78.233) * 43758.5453, 1.0)


def grad(a):
    gy, gx = np.gradient(a)
    return gx, gy


class Burin:
    """One pull of the press: the engraver's hand for a pose (wobble, pressure), reseeded per pose for a hand-made boil."""

    def __init__(self, h, w, pose=0, wob=0.30, press=0.03):
        self.h, self.w = h, w
        self.wob = noise(h, w, 46, pose * 7 + 1) * wob
        self.press = 1 + press * noise(h, w, 28, pose * 7 + 2)
        self.Y, self.X = np.mgrid[0:h, 0:w].astype(np.float32)
        self.pose = pose


def family(a, cov, burin, s=5.5, base=1e-3, g=None, flick=0.42, ref=None, seed=0):
    """Ink of burin lines along iso-values of a (world units). Screen spacing s px held by LOD line insertion; cov 0..1 coverage.
    Returns (ink, frac offset 0..0.5 from the line, local line spacing px) for lozenge dots."""
    gx, gy = grad(a) if g is None else g
    ga = np.hypot(gx, gy) + 1e-9
    lv = np.log2(np.maximum(s * ga / base, 1e-9))
    L = np.floor(lv)
    f = lv - L
    d0 = base * np.exp2(L)
    q = (a + burin.wob * ga) / d0
    k = np.round(q)
    fr = np.abs(q - k)
    dist = fr * d0 / ga
    odd = np.mod(k, 2.0) != 0
    fade = np.where(odd, np.clip(1.0 - f, 0, 1) ** 1.5, 1.0)
    w = cov * s * 0.5 * fade * burin.press * (0.9 + 0.2 * hash1(k + L * 131.0, seed))
    dash = np.ones_like(w)
    lo = w < flick
    if lo.any():
        tx, ty = -gy / ga, gx / ga
        rx, ry = (burin.w / 2, burin.h / 2) if ref is None else ref
        along = (burin.X - rx) * tx + (burin.Y - ry) * ty
        per = 9.0 + 6.0 * hash1(k, seed + 3)
        duty = np.clip(w / flick, 0, 1)
        ph = np.mod(along / per + hash1(k, seed + 5), 1.0)
        dash = np.where(lo, np.clip((duty - ph) * per * 0.7 + 0.5, 0, 1) * np.clip((ph) * per * 0.7 + 0.5, 0, 1), 1.0)
        w = np.where(lo, flick * np.clip(duty * 3, 0, 1), w)
    ink = np.clip(np.minimum(w + 0.5 - dist, 2 * w), 0, 1) * dash
    return ink, fr, d0 / ga


def engrave(T, a, b=None, burin=None, s=7.0, ga=None, gb=None, dots=True, seed=0, ref=None):
    """Tone T (0 paper .. 1 black) -> ink with lines along a, cross lines along b in the mid-darks, lozenge dots in the deepest darks."""
    T = np.clip(T, 0, 1)
    c1 = 0.70 * np.clip(T / 0.58, 0, 1) ** 1.1
    i1, f1, s1 = family(a, c1, burin, s, g=ga, seed=seed, ref=ref)
    if b is None:
        return i1
    c2 = 0.58 * np.clip((T - 0.50) / 0.42, 0, 1)
    i2, f2, s2 = family(b, c2, burin, s * 1.05, g=gb, seed=seed + 11, flick=0.0, ref=ref)
    ink = 1 - (1 - i1) * (1 - i2)
    if dots:
        c3 = np.clip((T - 0.80) / 0.18, 0, 1)
        r = c3 * 0.26 * np.minimum(s1, s2)
        d = np.hypot((0.5 - f1) * s1, (0.5 - f2) * s2)
        ink = 1 - (1 - ink) * (1 - np.clip(np.minimum(r + 0.5 - d, 2 * r), 0, 1))
    return ink


def over(ink, mask, add):
    """Paint `add` ink into the region `mask` (0..1), replacing what was under it."""
    return ink * (1 - mask) + add * mask


# ---------- contours and lettering (cairo, A8 ink layer) ----------
class Sheet:
    """A cairo A8 ink layer the size of the plate: burin contours, lettering, filled masks."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.surf = cairo.ImageSurface(cairo.FORMAT_A8, w, h)
        self.ctx = cairo.Context(self.surf)
        self.ctx.set_antialias(cairo.ANTIALIAS_GRAY)

    def array(self):
        self.surf.flush()
        st = self.surf.get_stride()
        return np.frombuffer(self.surf.get_data(), np.uint8).reshape(self.h, st)[:, :self.w].astype(np.float32) / 255

    def swell(self, pts, w, taper=0.25, seed=0, wob=0.25, alpha=1.0, n=None):
        """A burin cut along pts: width w px swelling from fine tapered ends, slight hand wobble."""
        p = np.asarray(pts, np.float64)
        if len(p) < 2:
            return
        seg = np.hypot(*np.diff(p, axis=0).T)
        Lt = seg.sum()
        if Lt < 0.5:
            return
        m = n or max(4, int(Lt / 3))
        cl = np.concatenate([[0], np.cumsum(seg)])
        u = np.linspace(0, Lt, m)
        x, y = np.interp(u, cl, p[:, 0]), np.interp(u, cl, p[:, 1])
        tx, ty = np.gradient(x), np.gradient(y)
        tn = np.hypot(tx, ty) + 1e-9
        nx, ny = -ty / tn, tx / tn
        rng = np.random.default_rng(abs(int(seed)))
        jit = np.interp(u, np.linspace(0, Lt, 6), rng.normal(0, wob, 6))
        x, y = x + nx * jit, y + ny * jit
        e = u / Lt
        tp = max(taper, 1e-3)
        prof = np.clip(np.minimum(e, 1 - e) / tp, 0, 1) ** 0.6
        hw = np.maximum(w * 0.5 * (0.25 + 0.75 * prof), 0.18)
        c = self.ctx
        c.move_to(x[0] + nx[0] * hw[0], y[0] + ny[0] * hw[0])
        for i in range(1, m):
            c.line_to(x[i] + nx[i] * hw[i], y[i] + ny[i] * hw[i])
        for i in range(m - 1, -1, -1):
            c.line_to(x[i] - nx[i] * hw[i], y[i] - ny[i] * hw[i])
        c.close_path()
        c.set_source_rgba(0, 0, 0, alpha)
        c.fill()

    def text(self, s, x, y, size, family=ROMAN, italic=False, anchor="l", alpha=1.0, matrix=None):
        """Engraved lettering, baseline at y; anchor l/c/r; optional cairo matrix (affine onto a receding plane)."""
        c = self.ctx
        c.save()
        c.select_font_face(family, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        c.set_font_size(size)
        ext = c.text_extents(s)
        dx = {"l": 0, "c": -ext.x_advance / 2, "r": -ext.x_advance}[anchor]
        if matrix is not None:
            c.transform(matrix)
        c.move_to(x + dx, y)
        c.text_path(s)
        c.set_source_rgba(0, 0, 0, alpha)
        c.fill()
        c.restore()
        return ext.x_advance

    def width(self, s, size, family=ROMAN, italic=False):
        c = self.ctx
        c.select_font_face(family, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        c.set_font_size(size)
        return c.text_extents(s).x_advance


def mask(w, h, draw):
    """Rasterise a filled shape to a 0..1 mask: draw(ctx) builds the path."""
    sh = Sheet(w, h)
    draw(sh.ctx)
    sh.ctx.set_source_rgba(0, 0, 0, 1)
    sh.ctx.fill()
    return sh.array()


def wrap_balanced(s, size, maxw, family=ITALIC, italic=True):
    """Split a caption into 1-2 lines of near-equal width."""
    sh = Sheet(8, 8)
    if sh.width(s, size, family, italic) <= maxw:
        return [s]
    words = s.split()
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        wa, wb = sh.width(a, size, family, italic), sh.width(b, size, family, italic)
        sc = max(wa, wb)
        if best is None or sc < best[0]:
            best = (sc, [a, b])
    return [s] if best is None else best[1]


# ---------- the press ----------
class Press:
    """Paper, plate tone, plate mark, ink spread: turns a full-frame ink map into an intaglio print (fixed paper, boiling ink)."""

    def __init__(self, W, H, plate, seed=1465, paper=PAPER):
        self.W, self.H, self.plate = W, H, plate
        x0, y0, x1, y1 = plate
        fib = 0.012 * noise(H, W, 2.2, seed) + 0.018 * noise(H, W, 60, seed + 1) + 0.010 * noise(H, W, 7, seed + 2)
        Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
        laid = 0.006 * np.sin(Y * 2 * np.pi / 3.1) + 0.012 * np.exp(-((np.mod(X, 92) - 46) / 3.0) ** 2)
        light = 1.0 - 0.045 * ((X / W - 0.35) ** 2 + (Y / H - 0.3) ** 2)
        inside = ((X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)).astype(np.float32)
        inside = cv2.GaussianBlur(inside, (0, 0), 1.0)
        film = inside * (0.035 + 0.018 * noise(H, W, 140, seed + 3) + 0.010 * np.clip(noise(H, W, 18, seed + 4), -1, 1))
        # plate mark: the bevelled edge pressed into the paper, lit from the top left
        dxl, dxr, dyt, dyb = X - x0, x1 - X, Y - y0, y1 - Y
        bev = 7.0
        emb = np.zeros_like(X)
        band = lambda d: np.clip(1 - np.abs(d + bev / 2) / (bev / 2 + 1), 0, 1)  # noqa: E731
        inny = (Y > y0 - bev) & (Y < y1 + bev)
        innx = (X > x0 - bev) & (X < x1 + bev)
        emb += np.where(inny, band(dxl), 0) * 0.05 - np.where(inny, band(dxr), 0) * 0.07
        emb += np.where(innx, band(dyt), 0) * 0.05 - np.where(innx, band(dyb), 0) * 0.07
        emb = cv2.GaussianBlur(emb, (0, 0), 1.2)
        base = paper[None, None, :] * (1 + fib + laid)[..., None] * light[..., None]
        base = base * (1 - film)[..., None]
        base = base * (1 + emb)[..., None]
        self.paper = base.astype(np.float32)
        self.seed = seed

    def print(self, ink, pose=0):
        ink = cv2.GaussianBlur(ink.astype(np.float32), (0, 0), 0.55)
        ink = np.clip(ink * 1.18, 0, 1)
        dens = 0.975 + 0.025 * np.clip(noise(self.H, self.W, 90, self.seed + 97 + (pose % 3)), -1.5, 1.5)
        ink = ink * dens
        rel = cv2.GaussianBlur(ink, (0, 0), 1.0)
        gy, gx = np.gradient(rel)
        sheen = (-gx - gy) * 0.10
        out = self.paper * (1 - ink[..., None]) + INK[None, None, :] * ink[..., None]
        out = out * (1 + sheen[..., None])
        return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


def plate_rect(W, H, side=None, top=None, bottom=None):
    """Plate inside the sheet with a lower margin for the engraved caption."""
    side = side if side is not None else int(W * 0.034)
    top = top if top is not None else int(H * 0.045)
    bottom = bottom if bottom is not None else int(H * 0.135)
    return (side, top, W - side, H - bottom)
