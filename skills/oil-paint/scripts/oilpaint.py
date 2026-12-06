"""Impressionist oil paint made with code: bristle strokes with paint load and impasto, seeded on a source picture.

Strokes live in a plane's own pixels (Meier-style anchoring, so a moving camera never swims), take their colour from the
source at their centre each frame (Litwinowicz), and are layered coarse to fine where the picture needs detail (Hertzmann).
Each stroke is a warped bristle sprite (alpha, second-colour streak, paint height). The frame is lit as a varnished canvas
under a gallery light: the height field gives the ridges and grooves their shading and glints. numpy + OpenCV, CPU only.
"""
import math
import os

import numpy as np
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(os.path.dirname(HERE), "fonts")
os.environ.setdefault("FONTCONFIG_FILE", os.path.join(FONTS, "fonts.conf"))
import cairo  # noqa: E402  (after FONTCONFIG_FILE)

SERIF = "Cormorant Garamond"
MAXLEV = 8


def _load_c():
    """Compile oilc.c next to this file when missing or older, and load it with ctypes."""
    import ctypes
    import subprocess
    src = os.path.join(HERE, "oilc.c")
    lib = os.path.join(HERE, "_oilc.so")
    if not os.path.exists(lib) or os.path.getmtime(lib) < os.path.getmtime(src):
        tmp = lib + ".%d" % os.getpid()
        subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", tmp, src, "-lm"], check=True)
        os.replace(tmp, lib)
    so = ctypes.CDLL(lib)
    f = so.paint_strokes
    P = np.ctypeslib.ndpointer
    fp, ip = P(np.float32, flags="C_CONTIGUOUS"), P(np.int32, flags="C_CONTIGUOUS")
    i, fl = ctypes.c_int, ctypes.c_float
    f.argtypes = [fp, fp, i, i, fp, ip, ip, ip, ip, fp, fl, i, fp, fp, fp, fp, fp, ip, fp, fp, fp, fp, fl]
    f.restype = None
    return f


_PAINT = _load_c()
LUMA = np.array([0.299, 0.587, 0.114], np.float32)


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def fbm(h, w, rng, octaves=4, base=4):
    """Tileable-ish value noise in 0..1 (sum of upsampled random grids)."""
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        n = base * 2 ** o
        g = rng.random((n + 1, n + 1)).astype(np.float32)
        out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        tot += amp
        amp *= 0.5
    return np.clip(out / tot, 0, 1)


# ------------------------------------------------------------------ brushes
class BrushBank:
    """Bristle-stroke masters (alpha, streak, height) along +x, with blurred half-size copies for small strokes."""

    ASPECTS = (1.5, 2.3, 3.4)

    def __init__(self, seed=7, per=6, length=384):
        rng = np.random.default_rng(seed)
        self.L = length
        self.masters = []  # [variant] -> list of pyramid levels (H, W, 3) float32
        self.aspect = []
        self.body_w = []
        for a in self.ASPECTS:
            for _ in range(per):
                m, bw = self._make(a, rng)
                pyr = [m]
                while pyr[-1].shape[1] > 24:
                    pyr.append(cv2.pyrDown(pyr[-1]))
                self.masters.append(pyr)
                self.aspect.append(a)
                self.body_w.append(bw)
        self.aspect = np.array(self.aspect, np.float32)
        self._atlas()

    def _atlas(self):
        """Every pyramid level of every variant in one flat float32 array, for the C compositor."""
        nv = len(self.masters)
        self.off = np.zeros(nv * MAXLEV, np.int32)
        self.mw = np.zeros(nv * MAXLEV, np.int32)
        self.mh = np.zeros(nv * MAXLEV, np.int32)
        self.nlev = np.array([min(len(p), MAXLEV) for p in self.masters], np.int32)
        chunks, pos = [], 0
        for k, pyr in enumerate(self.masters):
            for lev, m in enumerate(pyr[:MAXLEV]):
                self.off[k * MAXLEV + lev] = pos
                self.mh[k * MAXLEV + lev], self.mw[k * MAXLEV + lev] = m.shape[:2]
                chunks.append(np.ascontiguousarray(m, np.float32).ravel())
                pos += m.size
        self.atlas = np.concatenate(chunks)
        self.bw = np.array(self.body_w, np.float32)

    def pick(self, aspect, rng):
        """Variant index per stroke: nearest aspect class, random member."""
        aspect = np.asarray(aspect, np.float32)
        cls = np.abs(np.log(aspect[:, None] / np.array(self.ASPECTS)[None])).argmin(1)
        per = len(self.masters) // len(self.ASPECTS)
        return (cls * per + rng.integers(0, per, len(aspect))).astype(np.int32)

    def _make(self, aspect, rng):
        L = self.L
        W = int(round(L / aspect))
        pad = int(W * 0.18) + 4
        hh, ww = W + 2 * pad, L + 2 * pad
        x = (np.arange(ww, dtype=np.float32) - pad) / L
        y = (np.arange(hh, dtype=np.float32) - pad - W / 2) / (W / 2)
        X, Y = np.meshgrid(x, y)
        bend = rng.uniform(-0.3, 0.3)
        yc = bend * ((2 * X - 1) ** 2 - 1 / 3)
        # width: a round touch-down, a slight swell, a ragged taper where the brush lifts
        t0 = 0.5 / aspect * rng.uniform(0.3, 0.6)
        start = np.sqrt(np.clip(1 - (1 - np.clip(X / t0, 0, 1)) ** 2, 0, 1))
        lift = rng.uniform(0.5, 0.75)
        taper = 1 - rng.uniform(0.2, 0.45) * np.clip((X - lift) / (1 - lift), 0, 1) ** 1.3
        nx = fbm(1, ww, rng, 4, 6)[0]
        wob_top = 1 + 0.10 * (nx - 0.5) * 2
        wob_bot = 1 + 0.10 * (np.roll(nx, ww // 3) - 0.5) * 2
        wprof = start * taper
        V = (Y - yc) / np.maximum(wprof, 1e-3)
        edge = np.where(V < 0, wob_top[None, :], wob_bot[None, :])
        inside = smooth((edge - np.abs(V)) * W / 2 / 3.5) * (X >= -0.01) * (X <= 1.02)
        # bristles: each a ridge across the width with its own load and its own run-out point
        nb = max(12, W // 3)
        off = np.linspace(-1.05, 1.05, nb) + rng.normal(0, 0.35 / nb, nb)
        sig = 1.25 / nb
        load = rng.uniform(0.55, 1.0, nb)
        runout = rng.uniform(0.62, 1.06, nb) - 0.2 * np.abs(off) ** 2
        streak_v = np.clip(0.5 + rng.choice([-1, 1]) * 0.75 * off + rng.normal(0, 0.35, nb), 0, 1)
        cov = np.zeros_like(X)
        stk = np.zeros_like(X)
        wsum = np.full_like(X, 1e-4)
        dry = fbm(hh, ww, rng, 3, 10)
        for i in range(nb):
            g = np.exp(-((V - off[i]) / sig) ** 2)
            run = smooth((runout[i] - X) / 0.18)
            ld = load[i] * run * (0.75 + 0.25 * (1 - X))
            cov += g * ld
            stk += g * streak_v[i]
            wsum += g
        cov = cov / (cov.max() + 1e-6)
        # dry brush: towards the run-out the paint catches only the high spots
        dryness = np.clip((X - 0.45) / 0.55, 0, 1)
        cov = cov * smooth((cov + 0.35 * dry - 0.55 * dryness + 0.15) / 0.35)
        alpha = np.clip(cov * 1.9, 0, 1) * inside
        streak = cv2.GaussianBlur(stk / wsum, (0, 0), 1.2)
        # paint height: a heap where it touched down, ridges pushed to the edges, grooves between bristles
        heap = 0.3 * np.exp(-((X - t0 * 0.8) / 0.09) ** 2) * np.clip(1 - V ** 2, 0, 1)
        ridge = 0.32 * np.exp(-((np.abs(V) - 0.86) / 0.13) ** 2) * smooth((lift + 0.15 - X) / 0.2)
        body = 0.45 + 0.35 * (1 - X)
        groove = 0.55 + 0.45 * np.clip(cov / (cov.mean() + 1e-6) * 0.5, 0, 1)
        height = (body * groove + heap + ridge) * alpha
        height = 0.14 * (0.6 * cv2.GaussianBlur(height, (0, 0), W / 18) + 0.4 * height)
        m = np.dstack([alpha, streak.astype(np.float32), height.astype(np.float32)]).astype(np.float32)
        return m, W

    def sprite(self, k, ang, length, width, fx=0.0, fy=0.0):
        """Warped (alpha, streak, height) for one stroke; the stroke centre lands at (cx + fx, cy + fy) of the output."""
        pyr = self.masters[k]
        sx = length / self.L
        lev = 0
        while lev + 1 < len(pyr) and sx * (2 ** (lev + 1)) <= 1.25:
            lev += 1
        m = pyr[lev]
        mh, mw = m.shape[:2]
        sc = 2 ** lev
        sx = length / (self.L / sc)
        sy = width / (self.body_w[k] / sc)
        c, s = math.cos(ang), math.sin(ang)
        hw = 0.5 * (abs(c) * mw * sx + abs(s) * mh * sy)
        hh = 0.5 * (abs(s) * mw * sx + abs(c) * mh * sy)
        ow, oh = int(2 * hw) + 3, int(2 * hh) + 3
        A = np.array([[c * sx, -s * sy], [s * sx, c * sy]], np.float32)
        cm = np.array([mw / 2, mh / 2], np.float32)
        co = np.array([ow / 2 + fx, oh / 2 + fy], np.float32)
        M = np.hstack([A, (co - A @ cm)[:, None]])
        out = cv2.warpAffine(m, M, (ow, oh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        out[..., 2] *= width / 2  # height in units of the half-width, so slopes keep when a stroke is scaled
        return out, ow / 2, oh / 2


# ------------------------------------------------------------------ stroke seeding (in a plane's own pixels)
def orientation(src, sigma):
    """Stroke angle along the edges (perpendicular to the luminance gradient) and its coherence 0..1."""
    y = (src[..., :3] @ LUMA).astype(np.float32)
    gx = cv2.Sobel(y, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(y, cv2.CV_32F, 0, 1, ksize=3)
    jxx = cv2.GaussianBlur(gx * gx, (0, 0), sigma)
    jyy = cv2.GaussianBlur(gy * gy, (0, 0), sigma)
    jxy = cv2.GaussianBlur(gx * gy, (0, 0), sigma)
    phi = 0.5 * np.arctan2(2 * jxy, jxx - jyy) + np.pi / 2
    tr = jxx + jyy
    coh = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2) / (tr + 1e-6)
    mag = np.sqrt(tr)
    return phi, coh * smooth(mag / (mag.mean() * 0.6 + 1e-6)), mag


def seed_strokes(src, scale, radius, rng, mask=None, detail=None, thresh=0.0, angle_field=None, aspect=2.3,
                 spacing=0.62, coh_min=0.25, bank=None, length_jit=0.25):
    """One layer of strokes over a source.

    src: (h, w, 3) float sRGB at 1/scale of the plane's pixels; radius: half stroke width in plane px.
    mask: (h, w) 0..1 where the layer may paint; detail: (h, w) map, strokes only where detail > thresh (Hertzmann).
    angle_field: (h, w) default angle (radians) used where the picture has no clear direction.
    aspect: float or (h, w) map of length / width. Returns a dict of per-stroke arrays in plane px.
    """
    h, w = src.shape[:2]
    step = 2 * radius * spacing
    gx = np.arange(step / 2, w * scale, step)
    gy = np.arange(step / 2, h * scale, step)
    X, Y = np.meshgrid(gx, gy)
    X = (X + rng.uniform(-0.5, 0.5, X.shape) * step).ravel()
    Y = (Y + rng.uniform(-0.5, 0.5, Y.shape) * step).ravel()
    ix = np.clip((X / scale).astype(int), 0, w - 1)
    iy = np.clip((Y / scale).astype(int), 0, h - 1)
    keep = np.ones(len(X), bool)
    if mask is not None:
        keep &= mask[iy, ix] > 0.5
    if detail is not None:
        keep &= detail[iy, ix] > thresh + rng.uniform(-0.3, 0.3, len(X)) * thresh
    X, Y, ix, iy = X[keep], Y[keep], ix[keep], iy[keep]
    phi, coh, mag = orientation(src, max(1.0, radius / scale * 1.2))
    a_img = phi[iy, ix]
    c = np.clip((coh[iy, ix] - coh_min) / (1 - coh_min), 0, 1)
    if angle_field is not None:
        a_def = angle_field[iy, ix]
        # blend on the doubled angle (strokes are undirected for the field)
        z = c * np.exp(2j * a_img) + (1 - c) * np.exp(2j * a_def)
        ang = 0.5 * np.angle(z)
    else:
        a_def = angle_noise(h, w, rng)[iy, ix]
        z = c * np.exp(2j * a_img) + (1 - c) * np.exp(2j * a_def)
        ang = 0.5 * np.angle(z)
    ang = ang + rng.normal(0, 0.12, len(X)) + np.pi * rng.integers(0, 2, len(X))
    asp = aspect[iy, ix] if isinstance(aspect, np.ndarray) else np.full(len(X), aspect, np.float32)
    wid = 2 * radius * np.exp(rng.normal(0, 0.16, len(X)))
    # strokes stop at strong edges (Litwinowicz): shorter where the gradient is steep
    e = mag[iy, ix] / (np.percentile(mag, 97) + 1e-6)
    ln = wid * asp * rng.uniform(1 - length_jit, 1 + length_jit, len(X)) * np.clip(1.15 - 0.6 * e * (1 - c), 0.55, 1.0)
    n = len(X)
    out = dict(x=X.astype(np.float32), y=Y.astype(np.float32), ang=ang.astype(np.float32), len=ln.astype(np.float32),
               wid=wid.astype(np.float32), jit=rng.random((n, 6)).astype(np.float32),
               order=rng.permutation(n).astype(np.int32), rank=rng.random(n).astype(np.float32))
    out["var"] = bank.pick(np.clip(asp * 0 + ln / wid, 1.2, 4.0), rng) if bank is not None else np.zeros(n, np.int32)
    for k in list(out):
        out[k] = out[k][out["order"]] if k != "order" else out[k]
    return out


def angle_noise(h, w, rng, base=0.6, spread=0.5, cells=3):
    """A painter's default stroke direction for flat areas: patches that turn slowly around a preferred angle."""
    return (base + spread * (fbm(h, w, rng, 3, cells) - 0.5) * 2).astype(np.float32)


def concat(*sets):
    """Join stroke dicts (painted in the given order)."""
    keys = [k for k in sets[0] if k != "order"]
    return {k: np.concatenate([s[k] for s in sets]) for k in keys}


def sample(src, scale, x, y):
    """Bilinear colour of src (h, w, 3) at plane px (x, y) arrays."""
    h, w = src.shape[:2]
    fx = np.clip(x / scale - 0.5, 0, w - 1.001)
    fy = np.clip(y / scale - 0.5, 0, h - 1.001)
    x0 = fx.astype(int)
    y0 = fy.astype(int)
    ax = (fx - x0)[:, None]
    ay = (fy - y0)[:, None]
    a = src[y0, x0] * (1 - ax) + src[y0, x0 + 1] * ax
    b = src[y0 + 1, x0] * (1 - ax) + src[y0 + 1, x0 + 1] * ax
    return (a * (1 - ay) + b * ay).astype(np.float32)


def broken(col, jit, amount=1.0, shadow_tint=(0.34, 0.30, 0.58), light_tint=(1.0, 0.88, 0.62), tints=1.0):
    """Impressionist broken colour: per-stroke value and warm/cool jitter, coloured shadows, warm lights (tints=0: none)."""
    col = np.asarray(col, np.float32)
    y = col @ LUMA
    v = 1 + amount * 0.07 * (jit[:, 0] - 0.5) * 2
    temp = amount * 0.055 * (jit[:, 1] - 0.5) * 2
    warm = np.array([1.0, 0.25, -0.9], np.float32)
    chroma = 1 + amount * 0.25 * (jit[:, 2] - 0.5) * 2
    out = (y[:, None] + (col - y[:, None]) * chroma[:, None]) * v[:, None] + temp[:, None] * warm * (0.3 + y[:, None])
    sh = tints * amount * 0.30 * smooth((0.40 - y) / 0.3) * (jit[:, 4] > 0.6)
    lt = tints * amount * 0.20 * smooth((y - 0.62) / 0.25) * (jit[:, 4] < 0.3)
    out = out * (1 - sh[:, None]) + np.asarray(shadow_tint, np.float32) * (y[:, None] + 0.05) * 1.6 * sh[:, None]
    out = out * (1 - lt[:, None]) + np.asarray(light_tint, np.float32) * y[:, None] * 1.05 * lt[:, None]
    return np.clip(out, 0, 1)


def grey(col, tint=(0.985, 0.99, 1.0)):
    """Black-and-white paint: the colour's value in lead white and ivory black."""
    y = np.asarray(col, np.float32) @ LUMA
    return np.clip(y[:, None] * np.asarray(tint, np.float32), 0, 1)


# ------------------------------------------------------------------ canvas and the painted frame
class Linen:
    """Primed linen fixed to the frame (as each frame of a painted film sits on the same board): albedo and height."""

    def __init__(self, w, h, seed=3, period=4.6, ground=(0.80, 0.77, 0.70)):
        rng = np.random.default_rng(seed)
        X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        u, v = X / period, Y / period
        iu, iv = np.floor(u), np.floor(v)
        fu, fv = u - iu, v - iv
        tu = rng.uniform(0.75, 1.25, int(w / period) + 2)[iu.astype(int)]
        tv = rng.uniform(0.75, 1.25, int(h / period) + 2)[iv.astype(int)]
        warp = np.clip(np.cos(np.pi * (fu - 0.5)), 0, 1) ** 0.7 * tu
        weft = np.clip(np.cos(np.pi * (fv - 0.5)), 0, 1) ** 0.7 * tv
        over = ((iu + iv) % 2) == 0
        hgt = np.where(over, 0.65 * warp + 0.35 * weft * 0.6, 0.65 * weft + 0.35 * warp * 0.6)
        slub = fbm(h, w, rng, 3, 24)
        hgt = hgt * (0.8 + 0.4 * slub)
        self.height = (hgt * 0.9).astype(np.float32)
        mott = fbm(h, w, rng, 4, 6)
        alb = np.asarray(ground, np.float32)[None, None] * (0.94 + 0.08 * mott[..., None]) * (0.9 + 0.1 * hgt[..., None])
        self.albedo = alb.astype(np.float32)


class Frame:
    """One painted frame: paint strokes in screen px onto the linen, then light it."""

    def __init__(self, linen, bank, base=None):
        self.bank = bank
        self.img = linen.albedo.copy() if base is None else base.astype(np.float32).copy()
        self.hgt = linen.height.copy()
        self.h, self.w = self.img.shape[:2]

    def paint(self, x, y, ang, ln, wid, var, c1, c2=None, op=None, hs=1.0, level=0.8):
        """Strokes at screen centres (x, y): angle, length, width in px; c1/c2 (n, 3) colours; op opacity 0..1."""
        n = len(x)
        if n == 0:
            return
        f32 = lambda v: np.ascontiguousarray(v, np.float32)  # noqa: E731
        c1 = f32(c1)
        c2 = c1 if c2 is None else f32(c2)
        op = np.ones(n, np.float32) if op is None else f32(np.broadcast_to(op, (n,)))
        hs = f32(np.broadcast_to(np.asarray(hs, np.float32), (n,)))
        bk = self.bank
        _PAINT(self.img, self.hgt, self.w, self.h, bk.atlas, bk.off, bk.mw, bk.mh, bk.nlev, bk.bw, float(bk.L), n,
               f32(x), f32(y), f32(ang), f32(ln), f32(wid), np.ascontiguousarray(var, np.int32), c1, c2, op, hs, level)

    def finish(self, light=(-0.55, -0.62, 0.56), relief=0.55, gloss=0.10, shine=28.0, exposure=1.0, vignette=0.10):
        """Raking gallery light over the paint relief, varnish glints, a soft vignette -> uint8 RGB."""
        hgt = cv2.GaussianBlur(self.hgt, (0, 0), 0.8)
        gx = cv2.Sobel(hgt, cv2.CV_32F, 1, 0, ksize=3) * (relief / 8)
        gy = cv2.Sobel(hgt, cv2.CV_32F, 0, 1, ksize=3) * (relief / 8)
        L = np.asarray(light, np.float32)
        L = L / np.linalg.norm(L)
        nz = 1 / np.sqrt(1 + gx * gx + gy * gy)
        ndl = (-gx * L[0] - gy * L[1] + L[2]) * nz
        shade = np.clip(0.42 + 0.58 * ndl / L[2], 0.55, 1.35)
        Hh = L + np.array([0, 0, 1], np.float32)
        Hh = Hh / np.linalg.norm(Hh)
        ndh = np.clip((-gx * Hh[0] - gy * Hh[1] + Hh[2]) * nz, 0, 1)
        spec = gloss * ndh ** shine
        img = self.img * shade[..., None] * exposure + spec[..., None] * np.array([1.0, 0.97, 0.9], np.float32)
        if vignette:
            yy, xx = np.ogrid[:self.h, :self.w]
            r2 = ((xx - self.w / 2) / (self.w / 2)) ** 2 + ((yy - self.h / 2) / (self.h / 2)) ** 2
            img = img * (1 - vignette * np.clip(r2 - 0.25, 0, 1.5))[..., None]
        return np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ source pictures
def cairo_surface(w, h):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    return surf, cairo.Context(surf)


def surface_rgb(surf):
    """cairo ARGB32 surface -> (h, w, 3) float sRGB (un-premultiplied, alpha ignored) and alpha (h, w)."""
    surf.flush()
    w, h = surf.get_width(), surf.get_height()
    a = np.ndarray((h, surf.get_stride() // 4, 4), np.uint8, surf.get_data())[:, :w].astype(np.float32) / 255
    al = a[..., 3]
    rgb = a[..., [2, 1, 0]] / np.maximum(al[..., None], 1e-4)
    return np.clip(rgb, 0, 1), al
