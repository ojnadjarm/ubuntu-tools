#!/usr/bin/env python3
"""Wind field, numpy mirror of templates/wind.gdshaderinc: travelling gusts, branch lag + recoil, leaf flutter and flip.
Used by sheet.py (MP4s) and the motion metrics; keep both files in step."""
import numpy as np

G_OFF = (0.0, 0.41, 0.69)
G_STR = (1.0, 0.62, 0.38)
G_RISE = (0.07, 0.12, 0.045)
G_FALL = (0.24, 0.15, 0.11)
TAU, TS = 0.05, 0.11
TWO_PI = 2 * np.pi
# species -> (loose, bob, ripple): stiffness class, downward press in gusts, travelling grass ripple
SPECIES = {'oak': (0.45, 0.1, 0.0), 'willow': (1.0, 0.15, 0.0), 'conifer': (0.15, 0.0, 0.0), 'blossom': (0.5, 0.1, 0.0),
           'bush': (0.35, 0.1, 0.0), 'holly': (0.25, 0.05, 0.0), 'hydrangea': (0.4, 0.15, 0.0), 'fern': (0.75, 0.6, 0.0),
           'tuft': (0.9, 0.3, 1.0), 'tallgrass': (1.0, 0.3, 1.0), 'meadow': (0.9, 0.3, 1.0), 'glowflora': (0.6, 0.2, 0.0)}


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def env(s, rise, fall):
    return smoothstep(0, rise, s) * (1 - smoothstep(rise, rise + fall, s))


def recoil(s, rise, fall):
    q = s - (rise + fall * 0.6)
    return np.where(q > 0, -np.exp(-np.maximum(q, 0) / TAU) * np.sin(TWO_PI * q / TS), 0.0)


def gust(u, ov):
    g = 0.0
    for off, st, ri, fa in zip(G_OFF, G_STR, G_RISE, G_FALL):
        s = np.mod(u - off, 1.0)
        g = g + st * (env(s, ri, fa) + ov * recoil(s, ri, fa))
    return g


def offset(sw, mo, wx, t_loop, amp=1.0, inst_phase=0.0, loose=0.5, bob=0.0, ripple=0.0, gust_len=1920.0):
    """(dx, dy, flip) whole-pixel arrays for every texel; sw/mo are the _w/_m RGBA arrays (uint8), wx world x per texel."""
    sw = sw.astype(np.float32) / 255.0
    has = mo is not None
    mo = mo.astype(np.float32) / 255.0 if has else None
    flex = mo[..., 0] * 2 if has else sw[..., 0] * 2
    flut = mo[..., 1] if has else 0.0
    lr = mo[..., 2] if has else sw[..., 1]
    cp = sw[..., 1] + inst_phase
    u = t_loop - wx / gust_len
    lag = 0.025 * np.mod(cp, 1.0) + 0.035 * loose * flex
    g = gust(u - lag, 0.35 + 0.45 * loose)
    br = (0.16 * np.sin(TWO_PI * (5 * u + cp)) + 0.1 * np.sin(TWO_PI * (7 * u + 1.7 * cp + 0.3))
          + 0.07 * np.sin(TWO_PI * (11 * u + 2.9 * cp)))
    gate = np.clip(g * 1.3, 0, 1)
    rip = ripple * 0.5 * np.sin(TWO_PI * (4 * t_loop - wx / 48.0 + 0.15 * lr)) * (0.35 + 0.65 * gate)
    fl = np.sin(TWO_PI * (23 * t_loop + lr * 7.0))
    dx = amp * (1.6 * flex * (g * (1 + 0.6 * loose) + br + rip) + flut * (0.15 + 0.85 * gate) * fl * 1.1)
    dy = amp * bob * flex * np.maximum(g, 0) * 1.5
    flip = (gate > 0.45 + 0.5 * lr) & (fl > 0.5)
    return np.floor(dx + 0.5).astype(int), np.floor(dy + 0.5).astype(int), flip


def frame(img, sw, mo, t_loop, x0, under=None, **kw):
    """One wind frame of a sprite layer (any channels) whose left edge sits at world x x0; same sampling as the shader."""
    h, w = sw.shape[:2]
    wx = x0 + np.arange(w)[None, :] + np.zeros((h, 1))
    dx, dy, flip = offset(sw, mo, wx, t_loop, **kw)
    ys = np.clip(np.arange(h)[:, None] - dy, 0, h - 1)
    xs = np.clip(np.arange(w)[None, :] - dx, 0, w - 1)
    out = img[ys, xs].copy()
    if under is not None:
        u = under[ys, xs]
        m = flip & (u[..., 3] > 0)
        out[m, :3] = u[m, :3]
    return out


def legacy_frame(img, sw, t, period=9.0, amp=1.0, phase=0.0):
    """T710 sway (per-cluster sines, one global gust): kept for before/after comparisons."""
    h, w = sw.shape[:2]
    a = t * TWO_PI / period
    cp = sw[..., 1] / 255.0 * TWO_PI + phase
    gst = 0.55 + 0.45 * np.sin(a + phase * 0.5)
    wave = (np.sin(a * 2 + cp) * 0.8 + np.sin(a * 3 + cp * 1.7 + 1.3) * 0.35) * gst
    off = np.round(wave * amp * sw[..., 0] / 255.0 * 2).astype(int)
    xs = np.clip(np.arange(w)[None, :] - off, 0, w - 1)
    return img[np.arange(h)[:, None], xs]
