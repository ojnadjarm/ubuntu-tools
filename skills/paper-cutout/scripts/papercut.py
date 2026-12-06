"""paper-cutout: a multiplane paper diorama renderer (numpy + pycairo + OpenCV, CPU, headless).

Hand-cut card pieces sit on parallel planes at real depths (mm, z toward the camera). One key light casts every plane's shadow
onto each plane behind it (offset = gap x light slope, penumbra and fade grow with the gap), cut edges catch or lose the light,
a pinhole camera gives parallax and a shallow focus, and frames run on twos with handled pieces nudged a hair per pose.
"""
import math
import os
import zlib

import cairo
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("FONTCONFIG_FILE", os.path.join(os.path.dirname(HERE), "fonts", "fonts.conf"))

CARD = {  # card stock colours (sRGB 0-255)
    "cream": (240, 230, 208), "ivory": (247, 241, 226), "white": (246, 244, 238), "kraft": (196, 160, 112),
    "ochre": (214, 160, 72), "mustard": (226, 182, 64), "terracotta": (190, 92, 62), "coral": (217, 119, 87),
    "brick": (150, 66, 48), "rose": (222, 160, 150), "sage": (150, 168, 128), "olive": (112, 122, 72),
    "teal": (52, 112, 118), "petrol": (30, 72, 86), "navy": (28, 38, 66), "night": (20, 26, 46), "ink": (34, 30, 30),
    "sky": (150, 186, 200), "dusk": (92, 110, 150), "ice": (200, 226, 232), "brown": (118, 78, 50),
    "walnut": (88, 58, 40), "sun": (246, 196, 72), "sunlight": (250, 222, 140), "orange": (232, 132, 52),
    "red": (196, 62, 52), "blue": (58, 98, 160), "green": (88, 138, 92), "grey": (150, 146, 140),
}
TEX_PX_PER_MM = 6.0
TEX_SCALE = 1.25  # texture surfaces store lum / TEX_SCALE so lum can go above 1


def rgb(c, k=1.0):
    """Card colour name or tuple -> float RGB 0..1, times k."""
    c = CARD.get(c, c) if isinstance(c, str) else c
    return tuple(min(1.0, k * v / 255.0) for v in c)


def _hash(*a):
    return zlib.crc32(":".join(str(x) for x in a).encode())


def _rng(*a):
    return np.random.default_rng(_hash(*a))


# ---------------------------------------------------------------- paper
def _pblur(x, sigma):
    """Periodic Gaussian blur (FFT), so a texture tiles without seams."""
    f = np.fft.rfft2(x)
    ky = np.fft.fftfreq(x.shape[0])[:, None]
    kx = np.fft.rfftfreq(x.shape[1])[None, :]
    return np.fft.irfft2(f * np.exp(-2 * (np.pi * sigma) ** 2 * (kx ** 2 + ky ** 2)), x.shape)


PAPER_KINDS = {  # mottle, tooth (relief), tooth scale px, fibre amount, fibre count, specks
    "cartridge": (0.016, 0.030, 1.3, 0.05, 2600, 0),
    "card": (0.020, 0.045, 1.6, 0.07, 3600, 0),
    "watercolour": (0.022, 0.090, 3.2, 0.04, 1800, 0),
    "kraft": (0.045, 0.040, 1.4, 0.13, 5200, 260),
    "vellum": (0.050, 0.012, 1.2, 0.03, 900, 0),
    "smooth": (0.010, 0.016, 1.0, 0.03, 1200, 0),
}
_TEX = {}


def paper_texture(kind="card", size=1024, seed=0):
    """Tileable paper luminance (float32, mean 1): mottling, tooth lit from the upper left, fibres, kraft specks."""
    key = (kind, size, seed)
    if key in _TEX:
        return _TEX[key]
    mott_a, tooth_a, tooth_s, fib_a, fib_n, specks = PAPER_KINDS[kind]
    rng = np.random.default_rng(1000 + seed + 17 * list(PAPER_KINDS).index(kind))

    def nz(s):
        b = _pblur(rng.standard_normal((size, size)), s)
        return b / (b.std() + 1e-9)

    mott = 0.55 * nz(60) + 0.35 * nz(18) + 0.2 * nz(5)
    h = 0.7 * nz(tooth_s) + 0.45 * nz(tooth_s * 2.6)
    gx = np.roll(h, -1, 1) - np.roll(h, 1, 1)
    gy = np.roll(h, -1, 0) - np.roll(h, 1, 0)
    relief = 0.45 * gx + 0.6 * gy
    lum = 1 + mott_a * mott + tooth_a * relief / (relief.std() + 1e-9) * 0.5
    surf = cairo.ImageSurface(cairo.FORMAT_A8, size, size)
    dark = cairo.ImageSurface(cairo.FORMAT_A8, size, size)
    for s in (surf, dark):
        ctx = cairo.Context(s)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        n = fib_n // 2
        for _ in range(n):
            x, y = rng.uniform(0, size, 2)
            a = rng.uniform(0, np.pi)
            ln = rng.uniform(5, 26)
            bend = rng.uniform(-0.5, 0.5)
            ctx.set_line_width(rng.uniform(0.5, 1.3))
            ctx.set_source_rgba(0, 0, 0, rng.uniform(0.25, 0.9))
            for ox in (-size, 0, size):
                for oy in (-size, 0, size):
                    if not (-30 < x + ox < size + 30 and -30 < y + oy < size + 30):
                        continue
                    x0, y0 = x + ox, y + oy
                    ctx.move_to(x0, y0)
                    ctx.curve_to(x0 + math.cos(a) * ln * 0.33, y0 + math.sin(a) * ln * 0.33,
                                 x0 + math.cos(a + bend) * ln * 0.66, y0 + math.sin(a + bend) * ln * 0.66,
                                 x0 + math.cos(a + bend) * ln, y0 + math.sin(a + bend) * ln)
                    ctx.stroke()
        if specks and s is dark:
            for _ in range(specks):
                x, y = rng.uniform(0, size, 2)
                ctx.arc(x, y, rng.uniform(0.5, 1.6), 0, 2 * np.pi)
                ctx.fill()
    fl = np.ndarray((size, surf.get_stride()), np.uint8, surf.get_data())[:, :size] / 255.0
    fd = np.ndarray((size, dark.get_stride()), np.uint8, dark.get_data())[:, :size] / 255.0
    lum += fib_a * (fl - fd) * 0.6 - (0.25 if specks else 0) * (fd > 0.8) * 0.3
    lum += 0.010 * nz(0.6)
    lum = (lum / lum.mean()).astype(np.float32)
    _TEX[key] = lum
    return lum


_PAT = {}


def _pattern(kind, seed):
    key = (kind, seed)
    if key not in _PAT:
        lum = paper_texture(kind, 1024, seed)
        g = np.clip(lum / TEX_SCALE * 255, 0, 255).astype(np.uint8)
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, 1024, 1024)
        a = np.ndarray((1024, s.get_stride() // 4, 4), np.uint8, s.get_data())
        a[:, :1024, 0] = g
        a[:, :1024, 1] = g
        a[:, :1024, 2] = g
        s.mark_dirty()
        p = cairo.SurfacePattern(s)
        p.set_extend(cairo.EXTEND_REPEAT)
        p.set_filter(cairo.FILTER_GOOD)
        _PAT[key] = (s, p)
    return _PAT[key][1]


# ---------------------------------------------------------------- shapes (local mm, y up)
def _noise1(n_knots, rng):
    return rng.standard_normal(n_knots + 3)


def _smooth(v, s):
    i = np.floor(s).astype(int)
    f = s - i
    f = f * f * (3 - 2 * f)
    return v[i % len(v)] * (1 - f) + v[(i + 1) % len(v)] * f


def cut(ring, seed=0, amp=0.22, step=0.9, corner=0.35):
    """Hand-cut a closed polygon: resample every edge at `step` mm (vertices stay corners) and push the outline along its
    normal by slow and quick wobble, as a blade drawn by hand does. Returns an (n, 2) array."""
    p = np.asarray(ring, float)
    out = []
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        n = max(1, int(np.hypot(*(b - a)) / step))
        t = np.arange(n)[:, None] / n
        out.append(a + (b - a) * t)
    q = np.concatenate(out)
    seg = np.hypot(*np.diff(np.vstack([q, q[:1]]), axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)[:-1]])
    rng = _rng("cut", seed)
    v1, v2 = rng.standard_normal(4096), rng.standard_normal(4096)
    off = amp * (0.75 * _smooth(v1, s / 14.0) + 0.35 * _smooth(v2, s / 2.6))
    tng = np.roll(q, -1, 0) - np.roll(q, 1, 0)
    nrm = np.stack([tng[:, 1], -tng[:, 0]], 1)
    nrm /= np.hypot(*nrm.T)[:, None] + 1e-9
    return q + nrm * off[:, None]


def circle(r, cx=0.0, cy=0.0, n=None):
    n = n or max(24, int(2 * np.pi * r / 0.8))
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)


def ellipse(rx, ry, cx=0.0, cy=0.0, n=None):
    n = n or max(24, int(np.pi * (rx + ry) / 0.8))
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], 1)


def rect(w, h, cx=0.0, cy=0.0):
    return np.array([[cx - w / 2, cy - h / 2], [cx + w / 2, cy - h / 2], [cx + w / 2, cy + h / 2], [cx - w / 2, cy + h / 2]])


def rrect(w, h, r, cx=0.0, cy=0.0, n=6):
    pts = []
    for (sx, sy, a0) in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        ccx, ccy = cx + sx * (w / 2 - r), cy + sy * (h / 2 - r)
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((ccx + r * math.cos(a), ccy + r * math.sin(a)))
    return np.array(pts)


def star(n, r1, r2, cx=0.0, cy=0.0, rot=0.0):
    a = rot + np.arange(2 * n) * np.pi / n
    r = np.where(np.arange(2 * n) % 2 == 0, r1, r2)
    return np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)


def blob(r, seed=0, k=0.12, cx=0.0, cy=0.0, n=None):
    """Lumpy disc: a circle whose radius wanders by k."""
    c = circle(r, cx, cy, n)
    a = np.linspace(0, 1, len(c), endpoint=False)
    rng = _rng("blob", seed)
    v = rng.standard_normal(9)
    rr = 1 + k * _smooth(v, a * 8)
    return np.stack([cx + (c[:, 0] - cx) * rr, cy + (c[:, 1] - cy) * rr], 1)


def glyphs(s, size, family="Archivo Black", spacing=0.0):
    """Text -> list of (char, rings, advance x) in mm, baseline y=0, y up (each glyph cut as its own piece)."""
    surf = cairo.RecordingSurface(cairo.CONTENT_ALPHA, None)
    ctx = cairo.Context(surf)
    ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    out, x = [], 0.0
    for ch in s:
        ext = ctx.text_extents(ch)
        if ch != " ":
            ctx.new_path()
            ctx.move_to(0, 0)
            ctx.text_path(ch)
            rings, cur = [], []
            for kind, pts in ctx.copy_path_flat():
                if kind == cairo.PATH_MOVE_TO:
                    if len(cur) > 2:
                        rings.append(np.array(cur))
                    cur = [(pts[0], -pts[1])]
                elif kind == cairo.PATH_LINE_TO:
                    cur.append((pts[0], -pts[1]))
                elif kind == cairo.PATH_CLOSE_PATH:
                    if len(cur) > 2:
                        rings.append(np.array(cur))
                    cur = []
            if len(cur) > 2:
                rings.append(np.array(cur))
            out.append((ch, rings, x))
        x += ext.x_advance + spacing * size
    return out, x


# ---------------------------------------------------------------- pieces
class Piece:
    """One cut card. rings: [outer, hole, ...] in local mm (y up), already cut(); z: plane depth in mm (toward camera).
    jit: hand nudge amplitude in mm (per pose); glow: emission strength (backlit vellum, a lamp); text: printed ink lines
    [(str, x, y, size_mm, family, colour, anchor)]; stroke: draw rings as open lines of this width (thread, wire)."""
    __slots__ = ("rings", "x", "y", "z", "rot", "sc", "color", "paper", "seed", "jit", "glow", "alpha", "text", "stroke",
                 "curl", "id", "screen", "scx", "scy")

    def __init__(self, rings, x=0.0, y=0.0, z=0.0, rot=0.0, sc=1.0, color="cream", paper="card", seed=0, jit=0.0,
                 glow=0.0, alpha=1.0, text=None, stroke=0.0, curl=0.035, id=None, screen=False, scx=None, scy=None):
        self.rings = rings if isinstance(rings, list) else [rings]
        self.x, self.y, self.z, self.rot, self.sc = x, y, z, rot, sc
        self.scx, self.scy = scx, scy
        self.color, self.paper, self.seed, self.jit, self.glow = color, paper, seed, jit, glow
        self.alpha, self.text, self.stroke, self.curl = alpha, text, stroke, curl
        self.id = id if id is not None else seed
        self.screen = screen


class Cam:
    """Pinhole camera looking down -z from (x, y, z) mm; f in px*mm; principal point shifted by (sx, sy) px (shift lens)."""

    def __init__(self, w, h, view_w=400.0, dist=700.0, x=0.0, y=0.0, sx=0.0, sy=0.0):
        self.w, self.h = w, h
        self.f = w * dist / view_w
        self.x, self.y, self.z = x, y, dist
        self.sx, self.sy = sx, sy

    def s(self, z):
        return self.f / (self.z - z)

    def c(self):
        return self.w / 2 + self.sx, self.h / 2 + self.sy

    def px(self, X, Y, Z):
        s = self.s(Z)
        cx, cy = self.c()
        return cx + (X - self.x) * s, cy - (Y - self.y) * s


class Light:
    """Key light: slope = shadow shift (x, y) in mm per mm of gap (y up); soft = penumbra sigma (mm) at 0 gap plus per mm;
    key/amb = direct and ambient share; pool = (x, y, radius mm) of the lamp's bright pool on the set (None = even)."""

    def __init__(self, slope=(0.30, -0.36), soft=(0.35, 0.085), key=0.62, amb=0.46, strength=0.92, pool=None,
                 pool_k=0.28, rim=(0.20, 0.30), ao=0.30, warm=(1.03, 1.0, 0.95), maxgap=160.0):
        self.slope, self.soft, self.key, self.amb, self.strength, self.maxgap = slope, soft, key, amb, strength, maxgap
        self.pool, self.pool_k, self.rim, self.ao, self.warm = pool, pool_k, rim, ao, warm


def _surface(w, h):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    return s, cairo.Context(s)


def _arr(s, w, h):
    return np.ndarray((h, s.get_stride() // 4, 4), np.uint8, s.get_data())[:, :w]


def _path(ctx, p):
    for ring in p.rings:
        if p.stroke:
            ctx.move_to(*ring[0])
            for q in ring[1:]:
                ctx.line_to(*q)
        else:
            ctx.move_to(*ring[0])
            for q in ring[1:]:
                ctx.line_to(*q)
            ctx.close_path()


def _bbox(p):
    a = np.concatenate(p.rings)
    return a.min(0), a.max(0)


def _place(ctx, p, cam, pose, s):
    cx, cy = cam.c()
    x, y, rot = p.x, p.y, p.rot
    if p.jit and pose is not None:
        r = _rng("jit", p.id, pose)
        dx, dy, dr = r.standard_normal(3) * np.array([p.jit, p.jit, p.jit * 0.35])
        x, y, rot = x + dx, y + dy, rot + math.radians(dr)
    if p.screen:
        ctx.translate(x, y)
        ctx.rotate(-rot)
        ctx.scale(p.sc, -p.sc)
    else:
        ctx.translate(cx + (x - cam.x) * s, cy - (y - cam.y) * s)
        ctx.scale(s, -s)
        ctx.rotate(rot)
        ctx.scale(p.scx if p.scx is not None else p.sc, p.scy if p.scy is not None else p.sc)


def _draw_plane(pieces, cam, pose, w, h, s):
    """Rasterise one plane: colour (premultiplied ARGB, with curl gradient and ink), paper luminance, emission."""
    col, cc = _surface(w, h)
    tex = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    tc = cairo.Context(tex)
    tc.set_source_rgb(1 / TEX_SCALE, 1 / TEX_SCALE, 1 / TEX_SCALE)
    tc.paint()
    emit = None
    for p in pieces:
        for ctx in (cc, tc):
            ctx.save()
            _place(ctx, p, cam, pose, s)
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        lo, hi = _bbox(p)
        r, g, b = rgb(p.color)
        if p.stroke:
            cc.set_line_width(p.stroke)
            cc.set_line_cap(cairo.LINE_CAP_ROUND)
            cc.set_line_join(cairo.LINE_JOIN_ROUND)
            _path(cc, p)
            cc.set_source_rgba(r, g, b, p.alpha)
            cc.stroke()
        else:
            rr = _rng("curl", p.id)
            a = rr.uniform(0, 2 * np.pi)
            c0 = (lo + hi) / 2
            ext = max(hi - lo) / 2 + 1e-3
            gr = cairo.LinearGradient(c0[0] - math.cos(a) * ext, c0[1] - math.sin(a) * ext,
                                      c0[0] + math.cos(a) * ext, c0[1] + math.sin(a) * ext)
            k0, k1 = 1 + p.curl, 1 - p.curl
            gr.add_color_stop_rgba(0, min(1, r * k0), min(1, g * k0), min(1, b * k0), p.alpha)
            gr.add_color_stop_rgba(1, r * k1, g * k1, b * k1, p.alpha)
            _path(cc, p)
            cc.set_source(gr)
            cc.fill()
            _path(tc, p)
            pat = _pattern(p.paper, p.seed % 4)
            m = cairo.Matrix(xx=TEX_PX_PER_MM, yy=-TEX_PX_PER_MM, x0=(p.seed * 137) % 1024, y0=(p.seed * 71) % 1024)
            pat.set_matrix(m)
            tc.set_source(pat)
            tc.fill()
        if p.text:
            for (st, tx, ty, size, fam, tcol, anchor) in p.text:
                cc.save()
                cc.scale(1, -1)
                cc.select_font_face(fam, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                cc.set_font_size(size)
                wd = cc.text_extents(st).x_advance
                x0 = tx - (wd / 2 if anchor == "c" else wd if anchor == "r" else 0)
                cc.move_to(x0, -ty)
                cc.set_source_rgba(*rgb(tcol), 0.92 * p.alpha)
                cc.show_text(st)
                cc.restore()
        if p.glow:
            if emit is None:
                emit, ec = _surface(w, h)
            ec.save()
            _place(ec, p, cam, pose, s)
            ec.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            _path(ec, p)
            ec.set_source_rgba(min(1, r * p.glow), min(1, g * p.glow), min(1, b * p.glow), 1)
            ec.fill()
            ec.restore()
        for ctx in (cc, tc):
            ctx.restore()
    col.flush()
    tex.flush()
    ca = _arr(col, w, h)
    rows = np.flatnonzero(ca[..., 3].any(1))
    if len(rows) == 0:
        return None
    cols = np.flatnonzero(ca[rows[0]:rows[-1] + 1, :, 3].any(0))
    return col, tex, emit, (rows[0], rows[-1] + 1, cols[0], cols[-1] + 1)


def _blur(x, sig):
    """Gaussian blur; big sigmas run on a smaller copy."""
    if sig < 0.3:
        return x
    k = 1 if sig < 5 else 2 if sig < 12 else 4
    if k == 1 or min(x.shape[:2]) < 8 * k:
        return cv2.GaussianBlur(x, (0, 0), sig)
    h, w = x.shape[:2]
    sm = cv2.resize(x, (max(1, w // k), max(1, h // k)), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(sm, (0, 0), sig / k), (w, h), interpolation=cv2.INTER_LINEAR)


def render(pieces, cam, light, pose=0, focus=None, dof=0.0, bg=(0.0, 0.0, 0.0), half=2):
    """Composite all pieces front to back with shadows, rims, light pool and focus blur. Returns float RGB (h, w, 3)."""
    w, h = cam.w, cam.h
    zs = {}
    zmax = max([p.z for p in pieces if not p.screen] or [0.0])
    for p in pieces:
        z = zmax + 25.0 if p.screen else p.z
        if not p.screen and z > cam.z - 40:
            continue
        zs.setdefault(round(z, 2), []).append(p)
    planes = sorted(zs.items(), key=lambda kv: -kv[0])
    hw, hh = w // half, h // half
    cx, cy = cam.c()
    lx, ly = -0.6, -0.8  # toward the light, screen axes (y down)
    out = np.zeros((h, w, 3), np.float32)
    oa = np.zeros((h, w), np.float32)
    oe = np.zeros((h, w, 3), np.float32)
    casters = []
    pool = None
    if light.pool is not None:
        px, py, pr = light.pool
    for z, ps in planes:
        s = cam.s(z)
        dr = _draw_plane(ps, cam, pose, w, h, s)
        if dr is None:
            continue
        col, tex, emit, (y0, y1, x0, x1) = dr
        sg = 0.0
        if dof and focus is not None and not ps[0].screen:
            sg = dof * abs(z - focus) * s / cam.s(focus)
            sg = sg if sg > 0.45 else 0.0
        m = 4 + int(3 * sg)
        Y0, Y1, X0, X1 = max(0, y0 - m), min(h, y1 + m), max(0, x0 - m), min(w, x1 + m)
        ca = _arr(col, w, h)[Y0:Y1, X0:X1].astype(np.float32) / 255.0
        cl, al = ca[..., 2::-1], ca[..., 3]
        tx = _arr(tex, w, h)[Y0:Y1, X0:X1, 0].astype(np.float32) * (TEX_SCALE / 255.0)
        em = _arr(emit, w, h)[Y0:Y1, X0:X1, 2::-1].astype(np.float32) / 255.0 if emit is not None else None
        # light at half resolution over the plane's box: shadows of every plane in front, contact darkening, lamp pool
        hy0, hy1, hx0, hx1 = Y0 // half, -(-Y1 // half), X0 // half, -(-X1 // half)
        vis = np.ones((hy1 - hy0, hx1 - hx0), np.float32)
        ao = np.ones_like(vis)
        hcx, hcy = cx / half, cy / half
        for (zc, sc, ac, cb) in casters:
            gap = zc - z
            if gap > light.maxgap:
                continue
            r = s / sc
            ox = gap * light.slope[0] * s / half
            oy = -gap * light.slope[1] * s / half
            sig = max(0.6, (light.soft[0] + light.soft[1] * gap) * s / half)
            pad = int(3 * sig) + 2
            bx0, by0 = r * cb[0] + hcx * (1 - r) + ox - pad, r * cb[1] + hcy * (1 - r) + oy - pad
            bx1, by1 = r * cb[2] + hcx * (1 - r) + ox + pad, r * cb[3] + hcy * (1 - r) + oy + pad
            if bx1 < hx0 or bx0 > hx1 or by1 < hy0 or by0 > hy1:
                continue
            py0, px0 = max(0, hy0 - pad), max(0, hx0 - pad)
            py1, px1 = min(hh, hy1 + pad), min(hw, hx1 + pad)
            M = np.float32([[r, 0, hcx - r * hcx + ox - px0], [0, r, hcy - r * hcy + oy - py0]])
            sh = cv2.warpAffine(ac, M, (px1 - px0, py1 - py0), flags=cv2.INTER_LINEAR, borderValue=0)
            if sh.max() < 1e-3:
                continue
            fade = light.strength / (1 + gap / 260.0)
            vis *= 1 - fade * _blur(sh, sig)[hy0 - py0:hy1 - py0, hx0 - px0:hx1 - px0]
            if gap < 40:
                M[0, 2] -= ox * 0.75
                M[1, 2] -= oy * 0.75
                sh0 = cv2.warpAffine(ac, M, (px1 - px0, py1 - py0), flags=cv2.INTER_LINEAR, borderValue=0)
                sa = max(0.6, (0.5 + 0.25 * gap) * s / half)
                ao *= 1 - light.ao * math.exp(-gap / 9.0) * _blur(sh0, sa)[hy0 - py0:hy1 - py0, hx0 - px0:hx1 - px0]
        lit = light.amb + light.key * vis
        if light.pool is not None:
            yy, xx = np.mgrid[hy0:hy1, hx0:hx1].astype(np.float32)
            wx = cam.x + (xx * half - cx) / s
            wy = cam.y - (yy * half - cy) / s
            d2 = ((wx - px) ** 2 + (wy - py) ** 2) / pr ** 2
            lit *= 1 - light.pool_k * np.clip(d2, 0, 2.2) / 2.2
        lit *= ao
        lit = cv2.resize(lit, ((hx1 - hx0) * half, (hy1 - hy0) * half), interpolation=cv2.INTER_LINEAR)
        lit = lit[Y0 - hy0 * half:Y1 - hy0 * half, X0 - hx0 * half:X1 - hx0 * half]
        # cut-edge rim: edges facing the lamp catch it, the far edges fall into their own thickness
        ab = cv2.GaussianBlur(al, (0, 0), 0.9)
        gx = cv2.Sobel(ab, cv2.CV_32F, 1, 0, ksize=3) / 8
        gy = cv2.Sobel(ab, cv2.CV_32F, 0, 1, ksize=3) / 8
        rim = np.clip(-(gx * lx + gy * ly) * 2.6, -1, 1)
        lit = lit * (1 + light.rim[0] * np.maximum(rim, 0) - light.rim[1] * np.maximum(-rim, 0))
        pc = cl * (tx * lit)[..., None]
        if em is not None:
            em = em * tx[..., None]
        if sg:
            pc = cv2.GaussianBlur(pc, (0, 0), sg)
            al = cv2.GaussianBlur(al, (0, 0), sg)
            if em is not None:
                em = cv2.GaussianBlur(em, (0, 0), sg)
        k = (1 - oa[Y0:Y1, X0:X1])[..., None]
        out[Y0:Y1, X0:X1] += k * pc
        if em is not None:
            oe[Y0:Y1, X0:X1] += k * em
        oa[Y0:Y1, X0:X1] += k[..., 0] * al
        full = np.zeros((h, w), np.float32)
        full[Y0:Y1, X0:X1] = al
        casters.append((z, s, cv2.resize(full, (hw, hh), interpolation=cv2.INTER_AREA), (X0 / half, Y0 / half, X1 / half, Y1 / half)))
    out += (1 - oa)[..., None] * np.array(bg, np.float32)
    out *= np.array(light.warm, np.float32)
    return out + oe


def finish(img, pose, seed=0, grain=0.014, vignette=0.24, bloom=0.30, flicker=0.006):
    """Photograph the set: bloom on bright spots, lens vignette, exposure flicker and grain per pose -> uint8 RGB."""
    h, w = img.shape[:2]
    r = _rng("fin", seed, pose)
    img = img * (1 + flicker * r.standard_normal())
    br = np.maximum(img - 0.82, 0)
    if bloom and br.max() > 0:
        sm = cv2.resize(br, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
        b = cv2.GaussianBlur(sm, (0, 0), 6) * 0.6 + cv2.GaussianBlur(sm, (0, 0), 22) * 0.4
        img = img + bloom * cv2.resize(b, (w, h), interpolation=cv2.INTER_LINEAR)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = ((xx - w / 2) / (w / 2)) ** 2 * 0.8 + ((yy - h / 2) / (h / 2)) ** 2 * 0.8
    img = img * (1 - vignette * np.clip(d, 0, 2) ** 1.2 / 2 ** 1.2)[..., None]
    n = r.standard_normal((h // 2, w // 2)).astype(np.float32)
    n = cv2.resize(cv2.GaussianBlur(n, (0, 0), 0.6), (w, h), interpolation=cv2.INTER_LINEAR)
    img = img + grain * n[..., None]
    img = img / (1 + 0.08 * np.maximum(img - 0.75, 0) * 4)
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
