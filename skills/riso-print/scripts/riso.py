"""Risograph print emulation: spot-ink plates (density maps) -> halftone, grain, paper tooth, misregistration, overprint."""
import itertools
import os

import cairo
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("FONTCONFIG_FILE", os.path.join(os.path.dirname(HERE), "fonts", "fonts.conf"))

INKS = {  # Riso Kagaku spot inks as printed on white stock (sRGB)
    "black": (0, 0, 0), "blue": (0, 120, 191), "medium_blue": (50, 85, 164), "federal_blue": (61, 85, 136),
    "teal": (0, 131, 138), "green": (0, 169, 92), "mint": (130, 216, 213), "yellow": (255, 232, 0),
    "sunflower": (255, 181, 17), "orange": (255, 108, 47), "red": (255, 102, 94), "bright_red": (241, 80, 96),
    "fluorescent_pink": (255, 72, 176), "fluorescent_orange": (255, 116, 119), "purple": (118, 91, 167),
    "burgundy": (145, 78, 114),
}
PAPERS = {"natural": (244, 238, 225), "cream": (247, 240, 222), "white": (250, 249, 246), "kraft": (214, 190, 153)}
OVERPRINT = {  # measured-looking overprints where plain multiply is wrong (fluorescent inks glow through)
    ("blue", "fluorescent_pink"): (84, 50, 148),
    ("blue", "yellow"): (0, 132, 92),
    ("fluorescent_pink", "yellow"): (255, 92, 82),
}


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def value_noise(h, w, scale, rng, octaves=1):
    """Smooth value noise in 0..1, feature size `scale` px, fractal octaves."""
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        s = max(1.0, scale / 2 ** o)
        gh, gw = int(np.ceil(h / s)) + 3, int(np.ceil(w / s)) + 3
        g = rng.random((gh, gw)).astype(np.float32)
        up = cv2.resize(g, (int(gw * s), int(gh * s)), interpolation=cv2.INTER_CUBIC)
        out += amp * up[:h, :w]
        tot += amp
        amp *= 0.5
    return out / tot


def fibres(h, w, rng, n=6, length=19):
    """Paper fibre field: white noise smeared along a few random directions."""
    base = rng.random((h, w)).astype(np.float32)
    acc = np.zeros((h, w), np.float32)
    for k in range(n):
        a = rng.uniform(0, np.pi)
        ker = np.zeros((length, length), np.float32)
        c = length // 2
        for s in np.linspace(-c, c, length * 2):
            ker[int(round(c + s * np.sin(a))), int(round(c + s * np.cos(a)))] = 1
        ker /= ker.sum()
        acc += cv2.filter2D(base, -1, ker, borderType=cv2.BORDER_WRAP)
    acc /= n
    return (acc - acc.mean()) / (acc.std() + 1e-6)


def spot_map(h, w, cell, angle_deg, ox=0.0, oy=0.0):
    """AM halftone threshold map (round dot, 0 at cell centres) on a screen rotated by angle_deg."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    a = np.deg2rad(angle_deg)
    u = ((x + ox) * np.cos(a) + (y + oy) * np.sin(a)) / cell
    v = (-(x + ox) * np.sin(a) + (y + oy) * np.cos(a)) / cell
    s = (2 - np.cos(2 * np.pi * u) - np.cos(2 * np.pi * v)) / 4
    return (0.015 + 0.97 * s).astype(np.float32)


class Plate:
    """One ink's master: a cairo A8 surface (coverage 0..1) with a world->pixel transform; numpy fields can be merged in."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.surf = cairo.ImageSurface(cairo.FORMAT_A8, w, h)
        self.ctx = cairo.Context(self.surf)
        self.ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        self.ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        self.extra = None

    def add(self, field):
        """Merge a float density field (h, w) 0..1 by 'screen' (1 - (1-a)(1-b))."""
        f = np.clip(field, 0, 1).astype(np.float32)
        self.extra = f if self.extra is None else 1 - (1 - self.extra) * (1 - f)

    def density(self):
        self.surf.flush()
        st = self.surf.get_stride()
        a = np.frombuffer(self.surf.get_data(), np.uint8).reshape(self.h, st)[:, : self.w].astype(np.float32) / 255
        return a if self.extra is None else 1 - (1 - a) * (1 - self.extra)


class Press:
    """The riso machine: fixed screens, paper and textures; `print(plates, k)` makes one RGB frame (print number k boils)."""

    def __init__(self, w, h, inks=("blue", "fluorescent_pink"), paper="natural", cell=None, angles=(15, 75), seed=1,
                 offsets=None, jitter=0.6, grain=0.22, starve=0.18, tooth=0.10, gain=1.0, margin=48, boil=3):
        self.w, self.h, self.inks = w, h, list(inks)
        sc = min(w, h) / 1080.0
        self.sc = sc
        self.cell = cell or 6.5 * sc
        self.jitter, self.grain, self.starve, self.tooth, self.gain = jitter * sc, grain, starve, tooth, gain
        self.boil = boil
        self.offsets = offsets or [(0.0, 0.0)] + [(3.2 * sc * (1 if i % 2 else -1), -2.4 * sc) for i in range(1, len(inks))]
        rng = np.random.default_rng(seed)
        self.M = M = int(margin * sc)
        H, W = h + 2 * M, w + 2 * M
        self.spots = [spot_map(h, w, self.cell, angles[i % len(angles)], rng.uniform(0, 9), rng.uniform(0, 9))
                      for i in range(len(inks))]
        self.fine = (rng.random((H, W)).astype(np.float32) - 0.5)
        self.fine = cv2.GaussianBlur(self.fine, (0, 0), 0.7 * sc) * 3.2
        self.mottle = value_noise(H, W, 90 * sc, rng, 3)
        self.fib = fibres(H, W, rng)
        self.speck = value_noise(H, W, 2.2 * sc, rng, 1)
        band = value_noise(1, H, 160 * sc, rng, 2)[0]
        self.band = np.repeat(band[:, None], W, axis=1)  # drum banding runs across the feed
        pap = np.array(PAPERS.get(paper, paper), np.float32) / 255
        self.paper_rgb = pap
        tex = 1 - 0.035 * np.clip(self.fib, -3, 3) / 3 - 0.02 * (self.mottle - 0.5)
        self.paper = tex[..., None] * pap[None, None, :]
        self.prims = self._primaries()

    def _primaries(self):
        """Neugebauer primaries: the colour of every subset of inks overprinted, as transmittance over the paper."""
        n = len(self.inks)
        out = {}
        for bits in itertools.product((0, 1), repeat=n):
            names = [self.inks[i] for i in range(n) if bits[i]]
            if not names:
                out[bits] = np.ones(3, np.float32)
                continue
            key = tuple(sorted(names))
            if len(names) == 2 and key in {tuple(sorted(k)) for k in OVERPRINT}:
                rgb = next(v for k, v in OVERPRINT.items() if tuple(sorted(k)) == key)
                out[bits] = np.array(rgb, np.float32) / 255 / self.paper_rgb
            else:
                t = np.ones(3, np.float32)
                for nm in names:
                    t = t * np.array(INKS.get(nm, nm), np.float32) / 255
                out[bits] = t
        return out

    def _slice(self, tex, ox, oy):
        M = self.M
        return tex[M + oy: M + oy + self.h, M + ox: M + ox + self.w]

    def coverage(self, i, dens, k):
        """Screen one plate: grain-perturbed density against its halftone map, then starvation, tooth and specks."""
        r = np.random.default_rng(1000 + 7919 * k + i)
        ox, oy = (int(v) for v in r.integers(-self.M + 1, self.M - 1, 2))
        d = np.clip(dens, 0, 1) ** self.gain
        fine = self._slice(self.fine, ox, oy)
        mid = 0.35 + 2.6 * d * (1 - d)
        dn = d + self.grain * fine * mid
        aa = 0.06
        cov = smoothstep(self.spots[i] - aa, self.spots[i] + aa, dn)
        st = self.starve * (self._slice(self.mottle, ox, oy) - 0.35) + 0.05 * (self._slice(self.band, 0, oy) - 0.5)
        tooth = self.tooth * np.clip(self._slice(self.fib, -ox, -oy), 0, 3) / 3
        sp = self._slice(self.speck, -oy, ox)
        holes = smoothstep(0.80, 0.86, sp) * 0.85
        cov = cov * np.clip(1 - st - tooth - holes, 0, 1)
        return cov

    def register(self, cov, i, k):
        """Shift a plate off register: fixed plate offset + small per-print jitter + a hair of rotation."""
        r = np.random.default_rng(55 + 104729 * k + i)
        dx, dy = self.offsets[i]
        dx += r.normal(0, self.jitter)
        dy += r.normal(0, self.jitter)
        rot = r.normal(0, 0.03) * (1 if i else 0)
        A = cv2.getRotationMatrix2D((self.w / 2, self.h / 2), rot, 1.0)
        A[0, 2] += dx
        A[1, 2] += dy
        return cv2.warpAffine(cov, A, (self.w, self.h), flags=cv2.INTER_LINEAR, borderValue=0)

    def print(self, densities, k=0, registered=None):
        """densities: list of (h, w) 0..1 maps, one per ink in order. k: print number (frame // 2 for 12 prints/s).
        Grain and jitter cycle through `boil` states (None = new every print) and the paper stays put, so H.264 can reuse them."""
        k = k % self.boil if self.boil else k
        covs = []
        for i, dens in enumerate(densities):
            c = self.coverage(i, dens, k)
            if registered is None or not registered[i]:
                c = self.register(c, i, k)
            covs.append(c)
        n = len(covs)
        r = np.random.default_rng(31)
        ox, oy = (int(v) for v in r.integers(-self.M + 1, self.M - 1, 2))
        paper = self.paper[self.M + oy: self.M + oy + self.h, self.M + ox: self.M + ox + self.w]
        acc = np.zeros((self.h, self.w, 3), np.float32)
        for bits, t in self.prims.items():
            wgt = np.ones((self.h, self.w), np.float32)
            for i in range(n):
                wgt = wgt * (covs[i] if bits[i] else 1 - covs[i])
            acc += wgt[..., None] * t[None, None, :]
        img = paper * acc
        return np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8)


def wobble(pts, amp, seed, freq=0.012):
    """Hand-drawn wobble: offset a dense polyline (N,2 px) by smooth noise along its length."""
    p = np.asarray(pts, np.float64)
    if len(p) < 2:
        return p
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    r = np.random.default_rng(abs(int(seed)))
    ph = r.uniform(0, 6.3, 4)
    nx = np.sin(seg * freq * 6.28 + ph[0]) * 0.6 + np.sin(seg * freq * 2.3 * 6.28 + ph[1]) * 0.4
    ny = np.sin(seg * freq * 6.28 + ph[2]) * 0.6 + np.sin(seg * freq * 1.7 * 6.28 + ph[3]) * 0.4
    return p + amp * np.stack([nx, ny], 1)


def densify(pts, step=6.0):
    """Resample a polyline every `step` px (so wobble has points to bend)."""
    p = np.asarray(pts, np.float64)
    out = [p[0]]
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, int(np.hypot(*(b - a)) / step))
        for j in range(1, n + 1):
            out.append(a + (b - a) * j / n)
    return np.array(out)


def path(ctx, pts, closed=False):
    ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)
    if closed:
        ctx.close_path()


def text(ctx, s, x, y, size, family="Archivo Black", anchor="l", alpha=1.0, spacing=0.0):
    """Draw a text run with its baseline at y; anchor l|c|r; returns the advance width in px."""
    ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    wd = ctx.text_extents(s).x_advance + spacing * size * max(0, len(s) - 1)
    x0 = x - (wd / 2 if anchor == "c" else wd if anchor == "r" else 0)
    ctx.set_source_rgba(0, 0, 0, alpha)
    if spacing == 0:
        ctx.move_to(x0, y)
        ctx.show_text(s)
    else:
        cx = x0
        for ch in s:
            ctx.move_to(cx, y)
            ctx.show_text(ch)
            cx += ctx.text_extents(ch).x_advance + spacing * size
    return wd


def text_width(ctx, s, size, family="Archivo Black"):
    ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    return ctx.text_extents(s).x_advance


def wrap(ctx, s, size, maxw, family="Archivo Black"):
    """Greedy word wrap to lines no wider than maxw px."""
    words, lines, cur = s.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if cur and text_width(ctx, t, size, family) > maxw:
            lines.append(cur)
            cur = wd
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def wrap_balanced(ctx, s, size, maxw, family="Archivo Black"):
    """Wrap to the fewest lines that fit maxw, then narrow the measure so the lines come out even (no widows)."""
    lines = wrap(ctx, s, size, maxw, family)
    if len(lines) < 2:
        return lines
    lo, hi = maxw * 0.4, maxw
    for _ in range(14):
        mid = (lo + hi) / 2
        if len(wrap(ctx, s, size, mid, family)) > len(lines):
            lo = mid
        else:
            hi = mid
    return wrap(ctx, s, size, hi, family)


def swatch_sheet(press, path_png):
    """Test print: every ink and overprint at 10..100 % tints."""
    w, h = press.w, press.h
    plates = [Plate(w, h) for _ in press.inks]
    n = len(plates)
    for i, p in enumerate(plates):
        for j in range(10):
            x0 = 40 + j * (w - 80) / 10
            p.ctx.set_source_rgba(0, 0, 0, (j + 1) / 10)
            p.ctx.rectangle(x0 + 4, 40 + i * (h - 80) / (n + 1), (w - 80) / 10 - 8, (h - 80) / (n + 1) - 12)
            p.ctx.fill()
            p.ctx.rectangle(x0 + 4, 40 + n * (h - 80) / (n + 1), (w - 80) / 10 - 8, (h - 80) / (n + 1) - 12)
            p.ctx.fill()
    img = press.print([p.density() for p in plates], 0)
    cv2.imwrite(path_png, img[..., ::-1])
    return img
