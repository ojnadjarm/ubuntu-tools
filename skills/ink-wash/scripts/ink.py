"""Sumi-e ink and watercolour on rice paper, numpy + OpenCV + cairo: paper, fibre bleeds, washes, bristle strokes, Beer-Lambert pigments."""
import math

import cairo
import cv2
import numpy as np
from skimage.graph import MCP_Geometric

PIGMENT = {  # absorption per RGB at concentration 1 (Beer-Lambert)
    "sumi": np.array([2.45, 2.6, 2.8], np.float32),
    "indigo": np.array([1.55, 1.05, 0.42], np.float32),
    "vermilion": np.array([0.12, 1.45, 1.85], np.float32),
    "ochre": np.array([0.22, 0.55, 1.25], np.float32),
}
PAPER = np.array([0.935, 0.905, 0.835], np.float32)


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def fbm(h, w, scale, octaves, rng, gain=0.55):
    """Fractal value noise, std about 1, features of `scale` px at the first octave."""
    out = np.zeros((h, w), np.float32)
    amp, s = 1.0, float(scale)
    for _ in range(octaves):
        gh, gw = max(2, int(h / s) + 2), max(2, int(w / s) + 2)
        g = rng.standard_normal((gh, gw)).astype(np.float32)
        out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        amp *= gain
        s /= 2
    return out / (out.std() + 1e-6)


def grf(h, w, k0, width, rng):
    """Band-limited Gaussian random field (CMB-like blobs), peak wavelength w/k0 px, std 1."""
    x = rng.standard_normal((h, w)).astype(np.float32)
    fy = np.fft.fftfreq(h)[:, None] * h / w
    fx = np.fft.rfftfreq(w)[None, :]
    k = np.sqrt(fx ** 2 + fy ** 2) * w
    filt = np.exp(-((np.log(k + 1e-6) - math.log(k0)) ** 2) / (2 * width ** 2))
    y = np.fft.irfft2(np.fft.rfft2(x) * filt, s=(h, w)).astype(np.float32)
    return y / (y.std() + 1e-6)


def fibres(h, w, n, rng, lw=(0.35, 1.4), length=(25, 260), alpha=(0.25, 1.0)):
    """Random curved paper fibres rasterised with cairo -> float map 0..1."""
    surf = cairo.ImageSurface(cairo.FORMAT_A8, w, h)
    cx = cairo.Context(surf)
    cx.set_line_cap(cairo.LINE_CAP_ROUND)
    for _ in range(n):
        x, y = rng.uniform(-50, w + 50), rng.uniform(-50, h + 50)
        a = rng.uniform(0, 2 * math.pi)
        L = rng.uniform(*length)
        bend = rng.normal(0, 0.9)
        pts = []
        for k in range(4):
            u = k / 3
            ang = a + bend * (u - 0.5)
            pts.append((x + math.cos(ang) * L * u, y + math.sin(ang) * L * u))
        cx.move_to(*pts[0])
        cx.curve_to(*pts[1], *pts[2], *pts[3])
        cx.set_line_width(rng.uniform(*lw))
        cx.set_source_rgba(0, 0, 0, rng.uniform(*alpha))
        cx.stroke()
    buf = np.ndarray((h, surf.get_stride()), np.uint8, surf.get_data())[:, :w]
    return buf.astype(np.float32) / 255.0


class Paper:
    """Xuan paper: albedo, tooth (dry-brush breakup) and bleed cost (ink runs along fibres)."""

    def __init__(self, h, w, seed=7):
        rng = np.random.default_rng(seed)
        self.h, self.w = h, w
        cloud = fbm(h, w, 420, 5, rng)
        f_fine = fibres(h, w, 9000, rng, lw=(0.3, 1.0), alpha=(0.15, 0.7))
        f_long = fibres(h, w, 1400, rng, lw=(0.6, 1.8), length=(80, 420), alpha=(0.2, 0.8))
        grain = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 0.8)
        grain /= grain.std() + 1e-6
        mottle = fbm(h, w, 60, 4, rng)
        alb = PAPER[None, None, :] * (1 + 0.010 * cloud[..., None] + 0.008 * mottle[..., None])
        alb = alb * (1 - 0.05 * f_fine[..., None] * np.array([0.7, 0.85, 1.25], np.float32))
        alb = alb + 0.045 * cv2.GaussianBlur(f_long, (0, 0), 0.6)[..., None]
        flecks = fibres(h, w, 260, rng, lw=(0.8, 2.2), length=(2, 9), alpha=(0.4, 1.0))
        alb = alb * (1 - 0.22 * flecks[..., None] * np.array([0.8, 0.9, 1.1], np.float32))
        alb = alb * (1 + 0.014 * grain[..., None])
        rel = cv2.GaussianBlur(f_long * 0.7 + f_fine * 0.5 + 0.15 * grain, (0, 0), 1.0)
        alb = alb * (1 + 0.6 * (np.roll(rel, 1, 1) - rel)[..., None] * 0.08)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r2 = ((xx - 0.38 * w) / w) ** 2 + ((yy - 0.3 * h) / h) ** 2
        self.light = (1.03 - 0.16 * r2).astype(np.float32)
        self.albedo = np.clip(alb, 0, 1).astype(np.float32)
        self.tooth = np.clip(0.5 + 0.22 * grain + 0.18 * mottle + 0.35 * cv2.GaussianBlur(f_fine, (0, 0), 0.6), 0, 1)
        lobes = fbm(h, w, 70, 4, rng)
        fib = cv2.GaussianBlur(np.maximum(f_fine, f_long), (0, 0), 0.9)
        perm = 0.30 + 1.6 * fib + 0.22 * np.clip(lobes, -1.5, 2.0)
        self.cost = (1.0 / np.clip(perm, 0.12, 3.0)).astype(np.float32)
        self.grain = grain
        self.mottle = mottle


def arrival(cost, seeds):
    """Geodesic arrival map from seed points [(y, x)] through the paper's bleed cost."""
    m = MCP_Geometric(cost, fully_connected=True)
    a, _ = m.find_costs([(int(y), int(x)) for y, x in seeds])
    return a.astype(np.float32)


def bloom(A, R, c0, edge=0.55, ew=4.0, core=0.42, halo=0.22, rings=(0.7,), soft=1.6, tex=None):
    """Ink drop on wet paper: dense core, grey body, dark tide line at the front, tide rings inside, a pale fibre halo past it."""
    if R <= 0:
        return np.zeros_like(A)
    u = A / R
    inside = np.clip((R - A) / soft + 0.5, 0, 1)
    body = c0 * (0.22 + 0.78 * np.exp(-(u / core) ** 2))
    d = np.maximum(R - A, 0)
    body = body + c0 * edge * np.exp(-d / ew)
    for k, f in enumerate(rings):
        body = body + c0 * edge * 0.22 * np.exp(-np.abs(A - f * R) / (ew * 2.2)) * (A < f * R + 2)
    if tex is not None:
        body = body * (1 + tex)
    out = body * inside
    if halo:
        out = out + c0 * halo * np.exp(-np.maximum(A - R, 0) / (0.035 * R + 3)) * (1 - inside)
    return out.astype(np.float32)


def composite(albedo, layers, light=None):
    """Beer-Lambert: paper * exp(-sum k_p c_p); layers = [(pigment, conc map)]."""
    od = np.zeros(albedo.shape, np.float32)
    for p, c in layers:
        k = PIGMENT[p] if isinstance(p, str) else p
        od += c[..., None] * k[None, None, :]
    out = albedo * np.exp(-od)
    if light is not None:
        out = out * light[..., None]
    return out


def brush(h, w, path, width, rng, s_head=1.0, bristles=46, load0=1.0, dry=0.9, press=1.25, lift=0.25, tooth=None,
          seed_off=None, wet=0.6):
    """Bristle brush stroke along `path` (N x 2, y/x px), drawn up to fraction s_head -> ink concentration map.

    Each bristle carries its own ink load that runs dry along the stroke (flying white), broken by the paper tooth.
    """
    p = np.asarray(path, np.float64)
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    S = s[-1]
    u = s / S
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    nrm = np.stack([-t[:, 1], t[:, 0]], 1)
    wid = width * (1 + (press - 1) * np.exp(-u * 18)) * np.clip((1 - u) / lift, 0.18, 1) ** 0.6
    r = rng if seed_off is None else np.random.default_rng(seed_off)
    offs = np.sort(np.clip(np.linspace(-0.5, 0.5, bristles) + r.normal(0, 0.012, bristles), -0.5, 0.5))
    L0 = load0 * r.uniform(0.8, 1.1, bristles)
    D = dry * r.uniform(0.45, 1.5, bristles) * (1 + 1.4 * np.abs(offs))
    phase = r.uniform(0, 100, bristles)
    freq = r.uniform(9, 31, bristles)
    surf = cairo.ImageSurface(cairo.FORMAT_A8, w, h)
    cx = cairo.Context(surf)
    cx.set_operator(cairo.OPERATOR_LIGHTEN if hasattr(cairo, "OPERATOR_LIGHTEN") else cairo.OPERATOR_OVER)
    cx.set_line_cap(cairo.LINE_CAP_ROUND)
    n_draw = int(np.searchsorted(u, s_head, side="right"))
    if n_draw < 2:
        return np.zeros((h, w), np.float32)
    step = 2
    for k in range(bristles):
        o = offs[k]
        nk = n_draw if s_head >= 1 else max(2, n_draw - int(abs(o) * 2 * width / max(seg.mean(), 1e-6) * 0.5))
        load = L0[k] - D[k] * u ** 1.5 + 0.22 * np.sin(phase[k] + s / freq[k]) * u ** 0.8
        py = p[:, 0] + nrm[:, 0] * o * wid
        px = p[:, 1] + nrm[:, 1] * o * wid
        for i in range(0, nk - 1, step):
            j = min(i + step, nk - 1)
            a = float(np.clip(load[i], 0, 1))
            if a <= 0.02:
                continue
            cx.set_line_width(max(0.8, wid[i] / bristles * 3.6 * (0.7 + 0.3 * a)))
            cx.set_source_rgba(0, 0, 0, a)
            cx.move_to(px[i], py[i])
            cx.line_to(px[j], py[j])
            cx.stroke()
    buf = np.ndarray((h, surf.get_stride()), np.uint8, surf.get_data())[:, :w].astype(np.float32) / 255.0
    lm = cv2.GaussianBlur(buf, (0, 0), 0.6)
    if tooth is None:
        tooth = np.full((h, w), 0.5, np.float32)
    cov = smooth(lm - 0.6 * tooth, 0.0, 0.22)
    c = cov * (0.55 + 0.45 * smooth(lm, 0.3, 0.95))
    bleed = cv2.GaussianBlur(c, (0, 0), 2.6)
    c = np.maximum(c, wet * bleed * smooth(lm, 0.55, 0.98))
    return c.astype(np.float32)
