"""Stained glass made with code: leaded pieces -> label raster -> pot-metal glass, lead, grisaille, backlight, halation."""
import math
import os

import numpy as np

FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")
os.environ.setdefault("FONTCONFIG_FILE", os.path.join(FONTS, "fonts.conf"))
import cairo  # noqa: E402  (after FONTCONFIG_FILE)
import cv2  # noqa: E402

SERIF = "IM FELL English"

# Pot-metal glass as linear transmittance at nominal thickness (Chartres palette: cobalt blue, copper ruby, ...).
GLASS = {
    "blue": (0.026, 0.080, 0.58),
    "deepblue": (0.012, 0.045, 0.36),
    "skyblue": (0.20, 0.42, 0.78),
    "ruby": (0.72, 0.030, 0.045),
    "rose": (0.80, 0.20, 0.26),
    "gold": (0.92, 0.58, 0.07),
    "amber": (0.78, 0.36, 0.05),
    "green": (0.10, 0.44, 0.13),
    "leaf": (0.32, 0.60, 0.10),
    "sea": (0.04, 0.34, 0.42),
    "murrey": (0.36, 0.07, 0.30),
    "violet": (0.22, 0.10, 0.52),
    "white": (0.80, 0.84, 0.72),
    "clear": (0.90, 0.92, 0.86),
    "flesh": (0.86, 0.62, 0.48),
    "smoke": (0.16, 0.14, 0.13),
}


def lin(c):
    return np.asarray(c, np.float32)


class Cam:
    """World -> pixel: centre (cx, cy) in world units, s px per unit, frame w x h."""

    def __init__(self, cx, cy, s, w, h):
        self.cx, self.cy, self.s, self.w, self.h = cx, cy, s, w, h

    def apply(self, ctx):
        ctx.translate(self.w / 2, self.h / 2)
        ctx.scale(self.s, self.s)
        ctx.translate(-self.cx, -self.cy)

    def bounds(self, pad=0.0):
        hw, hh = self.w / 2 / self.s + pad, self.h / 2 / self.s + pad
        return self.cx - hw, self.cy - hh, self.cx + hw, self.cy + hh

    def grid(self):
        xs = (np.arange(self.w, dtype=np.float32) - self.w / 2 + 0.5) / self.s + self.cx
        ys = (np.arange(self.h, dtype=np.float32) - self.h / 2 + 0.5) / self.s + self.cy
        return xs, ys


class Piece:
    """One cut piece of glass: polygon (n, 2) in world units, glass key or RGB, light level, texture frame."""
    __slots__ = ("poly", "glass", "light", "seed", "org", "ang", "bbox", "streak")

    def __init__(self, poly, glass, light=1.0, seed=0, org=None, ang=None, streak=0.0):
        self.poly = np.asarray(poly, np.float64)
        self.glass = glass
        self.light = light
        self.seed = seed
        self.org = org if org is not None else self.poly.mean(0)
        self.ang = ang if ang is not None else ((seed * 2.39996) % math.pi)
        lo, hi = self.poly.min(0), self.poly.max(0)
        self.bbox = (lo[0], lo[1], hi[0], hi[1])
        self.streak = streak

    def moved(self, dx=0.0, dy=0.0, rot=0.0, sc=1.0, about=None, light=None):
        """A copy moved rigidly (texture travels with it)."""
        c = self.org if about is None else np.asarray(about)
        ca, sa = math.cos(rot), math.sin(rot)
        R = np.array([[ca, -sa], [sa, ca]]) * sc
        p = (self.poly - c) @ R.T + c + (dx, dy)
        o = (np.asarray(self.org) - c) @ R.T + c + (dx, dy)
        return Piece(p, self.glass, self.light if light is None else light, self.seed, o, self.ang + rot, self.streak)


# ---------------------------------------------------------------- textures (tileable, built once)
_TEX = {}


def _tile_noise(n, sig, rng, aniso=(1.0, 1.0)):
    x = rng.standard_normal((n, n)).astype(np.float32)
    F = np.fft.rfft2(x)
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.rfftfreq(n)[None, :]
    g = np.exp(-2 * (np.pi * sig) ** 2 * ((fx * aniso[0]) ** 2 + (fy * aniso[1]) ** 2))
    y = np.fft.irfft2(F * g, (n, n)).astype(np.float32)
    return (y - y.mean()) / (y.std() + 1e-9)


def textures(n=1024, seed=11):
    """Glass thickness field (mottle + streaks + ream + seeds), grisaille stipple and stone grain, all tileable n x n."""
    if n in _TEX:
        return _TEX[n]
    rng = np.random.default_rng(seed)
    mottle = 0.55 * _tile_noise(n, 22, rng) + 0.3 * _tile_noise(n, 7, rng) + 0.15 * _tile_noise(n, 2.2, rng)
    streak = _tile_noise(n, 3.0, rng, (1.0, 14.0))
    ream = np.sin(np.linspace(0, 2 * np.pi * 9, n, endpoint=False)[:, None] + 2.2 * _tile_noise(n, 40, rng))
    ream = (ream + 0.15 * _tile_noise(n, 1.4, rng)).astype(np.float32)
    seeds = np.zeros((n, n), np.float32)
    for _ in range(int(n * n / 9000)):
        x, y, r = rng.integers(0, n), rng.integers(0, n), rng.uniform(0.8, 2.8)
        cv2.ellipse(seeds, (int(x), int(y)), (int(round(r * rng.uniform(1.0, 1.8))), int(round(r))), float(rng.uniform(0, 180)),
                    0, 360, 1.0, -1, cv2.LINE_AA)
    seeds = cv2.GaussianBlur(seeds, (0, 0), 0.6)
    rim = np.clip(cv2.GaussianBlur(seeds, (0, 0), 1.4) - seeds, 0, 1)
    thick = (0.30 * mottle + 0.06 * streak + 0.08 * ream - 0.7 * seeds + 1.2 * rim).astype(np.float32)
    stipple = (0.6 * _tile_noise(n, 1.2, rng) + 0.4 * _tile_noise(n, 5, rng)).astype(np.float32)
    stone = (0.5 * _tile_noise(n, 30, rng) + 0.3 * _tile_noise(n, 6, rng) + 0.2 * _tile_noise(n, 1.5, rng)).astype(np.float32)
    pyr = [thick]
    for _ in range(4):
        pyr.append(cv2.resize(cv2.GaussianBlur(pyr[-1], (0, 0), 1.0), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA))
    _TEX[n] = dict(n=n, thick=pyr, stipple=stipple, stone=stone, streak=streak)
    return _TEX[n]


def _sample(tex, u, v, n):
    """Bilinear sample of a tileable texture at tile-pixel coords (any range)."""
    m = tex.shape[0]
    k = m / n
    return cv2.remap(tex, np.mod(u * k, m).astype(np.float32), np.mod(v * k, m).astype(np.float32),
                     cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


# ---------------------------------------------------------------- rasterising
def _path(ctx, poly):
    ctx.move_to(*poly[0])
    for p in poly[1:]:
        ctx.line_to(*p)
    ctx.close_path()


def labels(pieces, cam):
    """Label raster (int32, 0 = no glass) of pieces in order (later ones cover earlier), no antialiasing."""
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, cam.w, cam.h)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_NONE)
    cam.apply(ctx)
    x0, y0, x1, y1 = cam.bounds(2.0)
    for i, p in enumerate(pieces):
        b = p.bbox
        if b[2] < x0 or b[0] > x1 or b[3] < y0 or b[1] > y1:
            continue
        k = i + 1
        ctx.set_source_rgb(((k >> 16) & 255) / 255.0, ((k >> 8) & 255) / 255.0, (k & 255) / 255.0)
        _path(ctx, p.poly)
        ctx.fill()
    surf.flush()
    a = np.ndarray((cam.h, surf.get_stride() // 4), np.uint32, surf.get_data())[:, : cam.w]
    return (a & 0xFFFFFF).astype(np.int32)


class Paint:
    """Grisaille on the glass: trace lines, matte washes (blurred, stippled) and stickwork scratched out of the matte."""

    def __init__(self, cam):
        self.cam = cam
        self.trace = cairo.ImageSurface(cairo.FORMAT_A8, cam.w, cam.h)
        self.matte = cairo.ImageSurface(cairo.FORMAT_A8, cam.w, cam.h)
        self.tc, self.mc = cairo.Context(self.trace), cairo.Context(self.matte)
        for c in (self.tc, self.mc):
            cam.apply(c)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.set_line_join(cairo.LINE_JOIN_ROUND)

    def line(self, pts, w, alpha=1.0, taper=True):
        """A brush trace line (world units), swelling in the middle when taper."""
        pts = np.asarray(pts, float)
        c = self.tc
        if not taper or len(pts) < 3:
            c.set_source_rgba(0, 0, 0, alpha)
            c.set_line_width(w)
            c.move_to(*pts[0])
            for p in pts[1:]:
                c.line_to(*p)
            c.stroke()
            return
        n = len(pts)
        for i in range(n - 1):
            f = math.sin(math.pi * (i + 0.5) / (n - 1)) ** 0.6
            c.set_source_rgba(0, 0, 0, alpha)
            c.set_line_width(w * (0.35 + 0.65 * f))
            c.move_to(*pts[i])
            c.line_to(*pts[i + 1])
            c.stroke()

    def fill(self, poly, alpha=1.0, matte=True):
        c = self.mc if matte else self.tc
        c.set_source_rgba(0, 0, 0, alpha)
        _path(c, np.asarray(poly))
        c.fill()

    def scratch(self, pts, w):
        """Stickwork: a line of clean glass taken out of the matte."""
        c = self.mc
        c.save()
        c.set_operator(cairo.OPERATOR_CLEAR)
        c.set_line_width(w)
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        c.stroke()
        c.restore()

    def text(self, s, x, y, size, alpha=1.0, family=SERIF, anchor="c", slant=False, weight=0.0):
        c = self.tc
        c.select_font_face(family, cairo.FONT_SLANT_ITALIC if slant else cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        c.set_font_size(size)
        e = c.text_extents(s)
        dx = {"c": -e.x_bearing - e.width / 2, "l": -e.x_bearing, "r": -e.x_bearing - e.width}[anchor]
        c.move_to(x + dx, y - e.y_bearing - e.height / 2)
        c.set_source_rgba(0, 0, 0, alpha)
        c.text_path(s)
        if weight > 0:
            c.fill_preserve()
            c.set_line_width(weight)
            c.stroke()
        else:
            c.fill()

    def arrays(self, matte_blur):
        def get(s):
            s.flush()
            return np.ndarray((self.cam.h, s.get_stride()), np.uint8, s.get_data())[:, : self.cam.w].astype(np.float32) / 255
        tr = get(self.trace)
        mt = get(self.matte)
        if matte_blur > 0.3:
            mt = cv2.GaussianBlur(mt, (0, 0), matte_blur)
        if tr.any():
            tr = cv2.GaussianBlur(tr, (0, 0), 0.55)
        return tr, mt


class Iron:
    """Saddle bars and armature: opaque iron lines (world units)."""

    def __init__(self, cam):
        self.cam = cam
        self.s = cairo.ImageSurface(cairo.FORMAT_A8, cam.w, cam.h)
        self.c = cairo.Context(self.s)
        cam.apply(self.c)
        self.c.set_line_cap(cairo.LINE_CAP_BUTT)

    def line(self, pts, w):
        self.c.set_line_width(w)
        self.c.move_to(*pts[0])
        for p in pts[1:]:
            self.c.line_to(*p)
        self.c.stroke()

    def arc(self, x, y, r, w):
        self.c.set_line_width(w)
        self.c.new_sub_path()
        self.c.arc(x, y, r, 0, 2 * math.pi)
        self.c.stroke()

    def array(self):
        self.s.flush()
        return np.ndarray((self.cam.h, self.s.get_stride()), np.uint8, self.s.get_data())[:, : self.cam.w].astype(np.float32) / 255


# ---------------------------------------------------------------- the photograph
def aces(x):
    return np.clip(x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)


def to_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def render(pieces, cam, sky, paint=None, iron=None, lead_w=0.8, exposure=1.0, stone=0.016, grain=0.012, seed=0,
           tex_scale=34.0, halation=1.0, spill=None, return_linear=False, courses=True):
    """Composite one frame -> uint8 RGB (or linear float when return_linear).

    sky(X, Y) -> (h, w, 3) or scalar radiance behind the glass; X, Y are 1-D world coords of columns and rows.
    tex_scale: world units per texture tile (each piece samples its own rotated, offset window of the same sheet).
    """
    T = textures()
    n = T["n"]
    x0, y0, x1, y1 = cam.bounds(2.0)
    pieces = [p for p in pieces if not (p.bbox[2] < x0 or p.bbox[0] > x1 or p.bbox[3] < y0 or p.bbox[1] > y1)]
    lab = labels(pieces, cam)
    h, w = lab.shape
    s = cam.s
    npc = len(pieces) + 1
    col = np.zeros((npc, 3), np.float32)
    lit = np.zeros(npc, np.float32)
    ox = np.zeros(npc, np.float32)
    oy = np.zeros(npc, np.float32)
    ang = np.zeros(npc, np.float32)
    sd = np.zeros(npc, np.int64)
    strk = np.zeros(npc, np.float32)
    for i, p in enumerate(pieces):
        k = i + 1
        col[k] = GLASS[p.glass] if isinstance(p.glass, str) else p.glass
        lit[k] = p.light
        ox[k], oy[k] = p.org
        ang[k] = p.ang
        sd[k] = p.seed
        strk[k] = p.streak
    ca, sa = np.cos(ang), np.sin(ang)
    hsh = (sd * 2654435761 + 12345) % 4294967296
    offu = (hsh % 1024).astype(np.float32) * (n / 1024)
    offv = ((hsh // 1024) % 1024).astype(np.float32) * (n / 1024)
    # each sheet of pot-metal glass differs a little: density and tint per piece
    dens = (np.exp(0.34 * (((hsh // 1048576) % 1000) / 500.0 - 1.0))).astype(np.float32)
    tint = 1 + 0.06 * (((hsh[:, None] // np.array([7, 11, 13])) % 100) / 50.0 - 1.0).astype(np.float32)
    col = np.clip(col * tint, 1e-4, 0.98)
    glass = lab > 0
    xs, ys = cam.grid()
    X = np.broadcast_to(xs[None, :], (h, w))
    Y = np.broadcast_to(ys[None, :].T, (h, w))
    dx, dy = X - ox[lab], Y - oy[lab]
    k = n / tex_scale
    u = (dx * ca[lab] - dy * sa[lab]) * k + offu[lab]
    v = (dx * sa[lab] + dy * ca[lab]) * k + offv[lab]
    lvl = int(np.clip(np.floor(np.log2(max(1.0, k / s * 1.0))), 0, 4))
    th = _sample(T["thick"][lvl], u, v, n)
    # lead: distance to the nearest label change
    e = np.zeros((h, w), bool)
    e[:, :-1] |= lab[:, :-1] != lab[:, 1:]
    e[:-1, :] |= lab[:-1, :] != lab[1:, :]
    d = cv2.distanceTransform((~e).astype(np.uint8), cv2.DIST_L2, 5)
    hw = max(0.6, 0.5 * lead_w * s)
    lead = np.clip(hw + 0.5 - d, 0, 1)
    # glass: Beer-Lambert on the hand-blown thickness, a little grime along the leads
    thick = dens[lab][..., None] * (1.0 + th[..., None] * (1.0 + 2.5 * strk[lab][..., None]))
    base = col[lab]
    Tg = np.power(np.maximum(base, 1e-4), thick)
    grime = 1.0 - 0.48 * np.exp(-np.maximum(d - hw, 0) / max(0.8, 1.3 * lead_w * s))
    # weathering: dark crusts and pits from centuries outside, fixed to the window, not the piece
    crust = _sample(T["stipple"], X * 3.1 + 200, Y * 3.1, n)
    grime = grime * (1 - 0.55 * np.clip((crust - 1.55) * 1.6, 0, 1))
    Tg *= grime[..., None]
    if paint is not None:
        tr, mt = paint.arrays(matte_blur=max(0.5, 0.22 * s))
        st = _sample(T["stipple"], u * 1.6, v * 1.6, n)
        mt = np.clip(mt * (0.82 + 0.28 * st), 0, 1)
        pa = np.clip(1 - (1 - np.clip(tr * (0.92 + 0.12 * st), 0, 1)) * (1 - 0.93 * mt), 0, 1)
        Tg *= (1 - 0.985 * pa)[..., None]
    L = sky(xs, ys)
    rad = Tg * lit[lab][..., None] * L
    rad[~glass] = 0
    rad *= (1 - lead)[..., None]
    if iron is not None:
        ir = iron.array()
        rad *= (1 - ir)[..., None]
        lead = np.maximum(lead, ir)
    # interior side: lead, iron and stone catch a little of the coloured light around them
    sm = cv2.resize(rad, (max(1, w // 8), max(1, h // 8)), interpolation=cv2.INTER_AREA)
    amb = cv2.resize(cv2.GaussianBlur(sm, (0, 0), 2.5), (w, h), interpolation=cv2.INTER_LINEAR)
    prof = np.sqrt(np.clip(1 - (d / (hw + 0.5)) ** 2, 0, 1))
    leadc = (0.006 + 0.05 * amb) * (0.55 + 0.45 * prof)[..., None]
    rad += leadc * lead[..., None]
    ston = (~glass)
    if ston.any():
        sg = _sample(T["stone"], X * 9.0, Y * 9.0, n)
        alb = (1 + 0.35 * sg) * masonry(X, Y) if courses else (1 + 0.35 * sg)
        sc = (stone * alb)[..., None] * np.float32([1.0, 0.93, 0.84]) + 0.35 * amb * alb[..., None]
        if spill is not None:
            sc += spill
        rad = np.where(ston[..., None], sc * (1 - lead[..., None]) + rad, rad)
    # halation: bright glass bleeds over the leads (blue spreads furthest), then a wide atmospheric bloom
    g1 = cv2.GaussianBlur(rad, (0, 0), max(0.7, 0.45 * lead_w * s))
    q = cv2.resize(rad, (max(1, w // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA)
    g2 = cv2.resize(cv2.GaussianBlur(q, (0, 0), 2.2), (w, h), interpolation=cv2.INTER_LINEAR)
    q2 = cv2.resize(q, (max(1, w // 16), max(1, h // 16)), interpolation=cv2.INTER_AREA)
    g3 = cv2.resize(cv2.GaussianBlur(q2, (0, 0), 3.0), (w, h), interpolation=cv2.INTER_LINEAR)
    hb = np.float32([1.0, 1.05, 1.35]) * halation
    out = rad * (1 - 0.22 * halation) + 0.22 * halation * g1 + 0.06 * hb * g2 + 0.025 * hb * g3
    if return_linear:
        return out
    return finish(out, exposure, grain, seed)


def masonry(X, Y, course=24.0, block=(30.0, 46.0), joint=0.9):
    """Ashlar albedo: courses of blocks with darker mortar joints and a per-block tone."""
    row = np.floor(Y / course)
    bl = block[0] + (block[1] - block[0]) * ((row * 0.618) % 1.0)
    xs = X + row * 17.3
    col = np.floor(xs / bl)
    fy = Y - row * course
    fx = xs - col * bl
    dj = np.minimum(np.minimum(fy, course - fy), np.minimum(fx, bl - fx))
    tone = 0.8 + 0.4 * (((row * 73.1 + col * 31.7) * 0.6180339) % 1.0)
    return (tone * (0.35 + 0.65 * np.clip(dj / joint, 0, 1))).astype(np.float32)


def finish(out, exposure=1.0, grain=0.012, seed=0):
    h, w = out.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    vig = 1 - 0.28 * (((xx - w / 2) / (0.75 * w)) ** 2 + ((yy - h / 2) / (0.75 * h)) ** 2)
    img = to_srgb(aces(out * exposure * vig[..., None]))
    if grain:
        r = np.random.default_rng(seed)
        img = img + grain * cv2.GaussianBlur(r.standard_normal((h, w)).astype(np.float32), (0, 0), 0.7)[..., None]
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


# ---------------------------------------------------------------- shapes
def circle(cx, cy, r, n=None):
    n = n or max(24, int(r * 6))
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)


def ring_segs(cx, cy, r0, r1, k, a0=0.0, n=8):
    """k ring segments between radii r0 and r1 (a leaded band)."""
    out = []
    for i in range(k):
        a = np.linspace(a0 + 2 * np.pi * i / k, a0 + 2 * np.pi * (i + 1) / k, n)
        outer = np.stack([cx + r1 * np.cos(a), cy + r1 * np.sin(a)], 1)
        inner = np.stack([cx + r0 * np.cos(a[::-1]), cy + r0 * np.sin(a[::-1])], 1)
        out.append(np.vstack([outer, inner]))
    return out


def wedge(cx, cy, r, a0, a1, n=10):
    a = np.linspace(a0, a1, n)
    return np.vstack([[cx, cy], np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)])


def lancet(x0, x1, y_spring, y_bottom, n=40):
    """Equilateral pointed arch: apex above the springing line; polygon clockwise from bottom left."""
    w = x1 - x0
    a = np.linspace(0, math.radians(60), n)
    left = np.stack([x1 - w * np.cos(a), y_spring - w * np.sin(a)], 1)
    right = np.stack([x0 + w * np.cos(a[::-1]), y_spring - w * np.sin(a[::-1])], 1)
    return np.vstack([[x0, y_bottom], left, right[1:], [x1, y_bottom]])


def voronoi_cells(x0, y0, x1, y1, size, rng, relax=2):
    """Roughly equal pieces tiling a box (Lloyd-relaxed Voronoi), for cutting a ground into glass."""
    from scipy.spatial import Voronoi
    n = max(4, int((x1 - x0) * (y1 - y0) / size ** 2))
    P = np.stack([rng.uniform(x0, x1, n), rng.uniform(y0, y1, n)], 1)
    pad = 3 * size
    for it in range(relax + 1):
        mirror = np.vstack([P, P * [-1, 1] + [2 * (x0 - pad), 0], P * [-1, 1] + [2 * (x1 + pad), 0],
                            P * [1, -1] + [0, 2 * (y0 - pad)], P * [1, -1] + [0, 2 * (y1 + pad)]])
        vor = Voronoi(mirror)
        cells = []
        for i in range(n):
            reg = vor.regions[vor.point_region[i]]
            if -1 in reg or not reg:
                cells.append(None)
                continue
            cells.append(vor.vertices[reg])
        if it < relax:
            P = np.array([c.mean(0) if c is not None else p for c, p in zip(cells, P)])
    return [c for c in cells if c is not None]


def clip_poly(poly, clip):
    """Sutherland-Hodgman: poly clipped by a convex clip polygon (both (n, 2))."""
    out = [tuple(p) for p in poly]
    cp = [tuple(p) for p in clip]
    area = sum(cp[i][0] * cp[(i + 1) % len(cp)][1] - cp[(i + 1) % len(cp)][0] * cp[i][1] for i in range(len(cp)))
    sgn = 1 if area > 0 else -1
    for i in range(len(cp)):
        a, b = cp[i], cp[(i + 1) % len(cp)]
        inp, out = out, []
        if not inp:
            break

        def inside(p):
            return sgn * ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) >= 0

        def inter(p, q):
            x1, y1, x2, y2 = p[0], p[1], q[0], q[1]
            x3, y3, x4, y4 = a[0], a[1], b[0], b[1]
            den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
            if abs(den) < 1e-12:
                return q
            t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
            return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))

        s = inp[-1]
        for e in inp:
            if inside(e):
                if not inside(s):
                    out.append(inter(s, e))
                out.append(e)
            elif inside(s):
                out.append(inter(s, e))
            s = e
    return np.array(out) if len(out) >= 3 else None


def inside_convex(pts, poly):
    """True when every point lies inside the convex polygon."""
    pts, poly = np.asarray(pts, float), np.asarray(poly, float)
    a, b = poly, np.roll(poly, -1, axis=0)
    area = np.sum(a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1])
    cr = (b[None, :, 0] - a[None, :, 0]) * (pts[:, None, 1] - a[None, :, 1]) - \
         (b[None, :, 1] - a[None, :, 1]) * (pts[:, None, 0] - a[None, :, 0])
    return bool(np.all(np.sign(area) * cr >= -1e-9))


def wobble(poly, amp, seed, freq=0.35):
    """Hand-cut edges: displace a densified outline by a smooth noise along its length."""
    poly = np.asarray(poly, float)
    seg = np.vstack([poly, poly[:1]])
    pts = []
    for a, b in zip(seg[:-1], seg[1:]):
        L = np.hypot(*(b - a))
        m = max(1, int(L / 1.2))
        for t in np.arange(m) / m:
            pts.append(a + (b - a) * t)
    pts = np.array(pts)
    if amp <= 0 or len(pts) < 4:
        return pts
    r = np.random.default_rng(seed)
    ph = r.uniform(0, 2 * np.pi, 3)
    s = np.cumsum(np.r_[0, np.hypot(*np.diff(pts, axis=0).T)])
    off = sum(np.sin(s * freq * f + p) / f for f, p in zip((1.0, 2.3, 4.1), ph))
    c = pts.mean(0)
    nrm = pts - c
    nrm /= np.maximum(np.hypot(*nrm.T), 1e-6)[:, None]
    return pts + nrm * (amp * off / 1.6)[:, None]
