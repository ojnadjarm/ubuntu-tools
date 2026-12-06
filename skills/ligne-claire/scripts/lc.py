"""Ligne claire kit (pycairo + numpy): paper, clean ink lines, flat colour, clouds, water, panels, captions, balloons, SFX."""
import math

import cairo
import numpy as np


def hexc(h, a=None):
    h = h.lstrip("#")
    c = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return c if a is None else c + (a,)


INK = hexc("#1b1714")
PAPER = hexc("#f6f0e1")
RED = hexc("#d2412b")
MODE = {"ink_only": False, "reveal": None}


def _reveal_cut(P, closed=False):
    """Draw-on: while MODE['reveal'] < 1 each line shows only its first part, each line starting a little later."""
    r = MODE["reveal"]
    if r is None or r >= 1:
        return P, closed
    P = np.asarray(P, float)
    d = (abs(math.sin(P[0][0] * 12.9898 + P[0][1] * 78.233)) * 43758.5453) % 1 * 0.45
    f = max(0.0, min(1.0, (r - d) / 0.55))
    if f <= 0:
        return None, closed
    if closed:
        P = np.vstack([P, P[:1]])
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    if f >= 1 or L[-1] <= 0:
        return P, False
    cut = f * L[-1]
    i = int(np.searchsorted(L, cut))
    i = max(1, min(i, len(P) - 1))
    k = (cut - L[i - 1]) / max(L[i] - L[i - 1], 1e-9)
    return np.vstack([P[:i], P[i - 1] + (P[i] - P[i - 1]) * k]), False


def dots_ok():
    r = MODE["reveal"]
    return r is None or r > 0.7


def mix(a, b, k):
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


def cr(pts, n=10, closed=False):
    """Catmull-Rom spline through pts -> dense (m, 2) polyline."""
    P = np.asarray(pts, float)
    if closed:
        P = np.vstack([P[-1], P, P[0], P[1]])
    else:
        P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    u = np.linspace(0, 1, n, endpoint=False)[:, None]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    out.append(P[-2][None] if not closed else P[1][None])
    return np.vstack(out)


def path(ctx, P, closed=False):
    ctx.move_to(*P[0])
    for p in P[1:]:
        ctx.line_to(*p)
    if closed:
        ctx.close_path()


def fill(ctx, P, col, alpha=1.0):
    """Flat colour fill; in ink-only mode every fill is paper (line art keeps its occlusion)."""
    path(ctx, P, True)
    c = PAPER if MODE["ink_only"] else col
    ctx.set_source_rgba(*c[:3], alpha)
    ctx.fill()


def stroke(ctx, P, w, closed=False, col=INK, alpha=1.0):
    if MODE["ink_only"] and col is not INK:
        return
    P, closed = _reveal_cut(P, closed)
    if P is None or len(P) < 2:
        return
    path(ctx, P, closed)
    ctx.set_source_rgba(*col[:3], alpha)
    ctx.set_line_width(w)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()


def shape(ctx, P, col, w=2.6, alpha=1.0):
    """Closed shape: flat fill + clean contour."""
    fill(ctx, P, col, alpha)
    stroke(ctx, P, w, True, alpha=alpha)


def brush(ctx, P, w, taper=0.3, col=INK, alpha=1.0, swell=0.12):
    """Brush-pen stroke: a filled polygon, thin at both ends, slightly fuller in the middle."""
    if MODE["ink_only"] and col is not INK:
        return
    P, _ = _reveal_cut(P)
    if P is None or len(P) < 2:
        return
    P = np.asarray(P, float)
    d = np.gradient(P, axis=0)
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    if L[-1] < 1e-6:
        return
    u = L / L[-1]
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    nrm /= np.maximum(np.hypot(*nrm.T), 1e-9)[:, None]
    tp = max(taper, 1e-3)
    prof = np.clip(np.minimum(u, 1 - u) / tp, 0, 1)
    prof = 0.25 + 0.75 * np.sin(prof * np.pi / 2) ** 0.8
    prof *= 1 + swell * np.sin(u * np.pi)
    hw = (w / 2) * prof[:, None]
    A, B = P + nrm * hw, P - nrm * hw
    path(ctx, np.vstack([A, B[::-1]]), True)
    ctx.set_source_rgba(*col[:3], alpha)
    ctx.fill()


def circle_pts(cx, cy, rx, ry=None, n=48, a0=0.0, a1=2 * math.pi):
    ry = rx if ry is None else ry
    a = np.linspace(a0, a1, n)
    return np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], 1)


def rect_pts(x, y, w, h):
    return np.array([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], float)


def cloud(ctx, x, y, w, h, seed=0, col=None, lw=2.4):
    """Hergé-style cloud: the upper envelope of 4-6 round puffs over a flat base, white fill, one clean contour."""
    rng = np.random.default_rng(seed)
    k = int(rng.integers(4, 7))
    cx = np.linspace(x + w * 0.16, x + w * 0.84, k) + rng.uniform(-0.04, 0.04, k) * w
    r = h * rng.uniform(0.42, 0.66, k)
    r[k // 2] = h * 0.82
    base = y + h
    xs = np.linspace(x, x + w, 160)
    top = np.full_like(xs, base)
    for c, rr in zip(cx, r):
        d = rr ** 2 - (xs - c) ** 2
        yy = np.where(d > 0, base - 0.18 * h - np.sqrt(np.maximum(d, 0)), base)
        top = np.minimum(top, yy)
    keep = top < base - 1
    xs, top = xs[keep], top[keep]
    P = np.vstack([np.stack([xs, top], 1), [[xs[-1], base - 0.05 * h], [xs[0], base - 0.05 * h]]])
    shape(ctx, P, col or hexc("#fbf8ef"), lw)
    # one inner curl per cloud, the way a cartoonist suggests volume
    i = int(len(xs) * 0.62)
    Q = np.array([[xs[i] - 0.10 * w, top[i] + 0.42 * h], [xs[i], top[i] + 0.28 * h], [xs[i] + 0.10 * w, top[i] + 0.36 * h]])
    brush(ctx, cr(Q, 6), lw * 0.9, 0.4)


def waves(ctx, x0, x1, y0, y1, t, seed=0, n=40, lw=1.8, col=INK, drift=6.0, length=(18, 46)):
    """Short horizontal brush ticks on flat water, drifting slowly."""
    rng = np.random.default_rng(seed)
    for _ in range(n):
        u = rng.uniform(0, 1)
        v = rng.uniform(0, 1) ** 1.6
        ln = rng.uniform(*length) * (0.5 + v)
        y = y0 + (y1 - y0) * v
        x = x0 + (x1 - x0 + 120) * ((u + t * drift / (x1 - x0 + 1) * (0.4 + v)) % 1) - 60
        bob = 1.5 * math.sin(t * 1.3 + u * 20)
        P = np.array([[x - ln / 2, y + bob], [x - ln / 6, y - 2.5 * (0.5 + v) + bob], [x + ln / 2, y + bob]])
        brush(ctx, cr(P, 6), lw * (0.6 + 0.7 * v), 0.45, col)


def paper_tile(size=1024, seed=7):
    """Periodic paper texture, values ~0.94..1.0 (multiplied over the finished frame) -> cairo ImageSurface."""
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(size)[:, None], np.fft.fftfreq(size)[None, :]
    r = np.hypot(*f) + 1e-6

    def band(lo, hi, amp):
        X = np.fft.fft2(rng.standard_normal((size, size)))
        X *= np.exp(-((np.log(r) - math.log((lo * hi) ** 0.5)) ** 2) / (2 * (math.log(hi / lo) / 2) ** 2))
        y = np.real(np.fft.ifft2(X))
        return amp * y / (y.std() + 1e-9)

    g = 1.0 - 0.006 * np.abs(band(0.002, 0.01, 1)) - 0.008 * band(0.05, 0.25, 1).clip(-2, 2) - 0.007 * np.abs(band(0.25, 0.5, 1))
    g = np.clip(g, 0.9, 1.0)
    tint = np.stack([g, g * 0.997, g * 0.99], -1)
    a = (np.clip(tint, 0, 1) * 255).astype(np.uint8)
    buf = np.zeros((size, size, 4), np.uint8)
    buf[..., 0], buf[..., 1], buf[..., 2], buf[..., 3] = a[..., 2], a[..., 1], a[..., 0], 255
    return cairo.ImageSurface.create_for_data(memoryview(buf).cast("B"), cairo.FORMAT_RGB24, size, size), buf


# ---------- type ----------
def font(ctx, size, face="Comic Neue", bold=True):
    ctx.select_font_face(face, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def text_w(ctx, s):
    return ctx.text_extents(s).x_advance


def caption_box(ctx, rows, cx, top, size, pad=(30, 18), lead=1.22, fill_col=hexc("#fbefae"), max_w=None,
                face="Comic Neue", alpha=1.0, lw=2.6, align="center"):
    """Comic narration box: pale yellow, clean ink border, upper-case lettering.

    rows: list of lines; each line a list of (word, colour) runs. Returns the box rect."""
    font(ctx, size, face)
    sp = text_w(ctx, " ")
    widths = [sum(text_w(ctx, w) for w, _ in r) + sp * (len(r) - 1) for r in rows]
    bw = max(widths) + 2 * pad[0]
    asc = size * 0.74
    bh = len(rows) * size * lead - (lead - 1) * size + 2 * pad[1] + 4
    x0 = cx - bw / 2
    P = rect_pts(x0, top, bw, bh)
    ctx.save()
    ctx.set_source_rgba(*fill_col[:3], alpha)
    path(ctx, P, True)
    ctx.fill()
    stroke(ctx, P, lw, True, alpha=alpha)
    y = top + pad[1] + asc + 2
    for r, wd in zip(rows, widths):
        x = cx - wd / 2 if align == "center" else x0 + pad[0]
        for w, c in r:
            ctx.move_to(x, y)
            ctx.set_source_rgba(*c[:3], alpha)
            ctx.show_text(w)
            x += text_w(ctx, w) + sp
        y += size * lead
    ctx.restore()
    return x0, top, bw, bh


def wrap(ctx, words, size, max_w, face="Comic Neue"):
    """Greedy wrap of [(word, colour)] into rows no wider than max_w."""
    font(ctx, size, face)
    sp = text_w(ctx, " ")
    rows, cur, cw = [], [], 0
    for w, c in words:
        ww = text_w(ctx, w)
        if cur and cw + sp + ww > max_w:
            rows.append(cur)
            cur, cw = [], 0
        cw += (sp if cur else 0) + ww
        cur.append((w, c))
    if cur:
        rows.append(cur)
    return rows


def balloon(ctx, cx, cy, w, h, tail, text_rows=None, size=40, alpha=1.0, thought=False, fill_col=None, lw=2.6):
    """Speech (or thought) balloon: an ellipse-ish outline with a tail to `tail` (x, y); lettering centred."""
    fc = fill_col or hexc("#fffdf6")
    ctx.save()
    a = np.linspace(0, 2 * math.pi, 120, endpoint=False)
    if thought:
        k = 9
        rr = 1 + 0.10 * np.abs(np.sin(a * k / 2))
    else:
        rr = np.ones_like(a)
    P = np.stack([cx + w / 2 * rr * np.cos(a), cy + h / 2 * rr * np.sin(a)], 1)
    if not thought:
        ang = math.atan2(tail[1] - cy, tail[0] - cx)
        i0 = int(((ang - 0.16) % (2 * math.pi)) / (2 * math.pi) * 120)
        i1 = int(((ang + 0.16) % (2 * math.pi)) / (2 * math.pi) * 120)
        pts = list(P[: i0 + 1]) + [np.array(tail, float)] + list(P[i1:]) if i0 < i1 else list(P)
        P = np.array(pts)
    ctx.set_source_rgba(*fc[:3], alpha)
    path(ctx, P, True)
    ctx.fill()
    stroke(ctx, P, lw, True, alpha=alpha)
    if thought:
        tx, ty = tail
        for i, s in enumerate((0.11, 0.075, 0.05)):
            k = 0.55 + 0.17 * i
            bx, by = cx + (tx - cx) * k, cy + h / 2 * 0.95 + (ty - cy - h / 2) * (k - 0.4) / 0.6
            Q = circle_pts(bx, by, w * s * 0.5, h * s * 0.5 * 1.3, 28)
            ctx.set_source_rgba(*fc[:3], alpha)
            path(ctx, Q, True)
            ctx.fill()
            stroke(ctx, Q, lw * 0.9, True, alpha=alpha)
    if text_rows:
        font(ctx, size)
        n = len(text_rows)
        y = cy - (n - 1) * size * 0.6 + size * 0.36
        for row in text_rows:
            if isinstance(row, str):
                row = [(row, INK)]
            sp = text_w(ctx, " ")
            wd = sum(text_w(ctx, w) for w, _ in row) + sp * (len(row) - 1)
            x = cx - wd / 2
            for w, c in row:
                ctx.move_to(x, y)
                ctx.set_source_rgba(*c[:3], alpha)
                ctx.show_text(w)
                x += text_w(ctx, w) + sp
            y += size * 1.2
    ctx.restore()


def sfx(ctx, s, x, y, size, rot=-0.12, fill_col=hexc("#f7c948"), alpha=1.0, scale=1.0):
    """Onomatopoeia: Bangers letters, yellow fill, heavy ink outline (drawn outline-first)."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(scale, scale)
    font(ctx, size, "Bangers", False)
    w = text_w(ctx, s)
    ctx.move_to(-w / 2, size * 0.35)
    ctx.text_path(s)
    ctx.set_source_rgba(*INK[:3], alpha)
    ctx.set_line_width(size * 0.12)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke_preserve()
    ctx.set_source_rgba(*fill_col[:3], alpha)
    ctx.fill()
    ctx.restore()
