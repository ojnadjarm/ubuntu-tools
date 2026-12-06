#!/usr/bin/env python3
"""T703 art primitives: masks, noise, material+height sprites shaded by the moon key light into Nocturne-AAA-57."""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw

import kit
from kit import T, BAYER, IDX

I = IDX
KEY = np.array([-0.55, 0.6, 0.58])
KEY = KEY / np.linalg.norm(KEY)

MAT = {
    'grass': [I['N1'], I['T0'], I['E0'], I['E1'], I['E2'], I['E3'], I['E4']],
    'moss': [I['T0'], I['E0'], I['T1'], I['E1'], I['T2'], I['E2'], I['T3'], I['E3']],
    'leaf': [I['N1'], I['T0'], I['E0'], I['T1'], I['E1'], I['T2'], I['E2'], I['E3'], I['E4'], I['E5']],
    'leafblue': [I['N0'], I['N1'], I['N2'], I['T0'], I['T1'], I['T2'], I['T3'], I['T4'], I['T5']],
    'pine': [I['N0'], I['N1'], I['T0'], I['T1'], I['T2'], I['T3'], I['T4'], I['T5']],
    'bark': [I['N0'], I['W0'], I['B0'], I['W1'], I['S1'], I['W2'], I['S2']],
    'dirt': [I['N1'], I['W0'], I['B0'], I['W1'], I['S1'], I['W2'], I['P1']],
    'stone': [I['N1'], I['N2'], I['B0'], I['N3'], I['B1'], I['N5'], I['N6'], I['N7'], I['N8'], I['N9']],
    'rune': [I['N1'], I['V0'], I['V1'], I['B0'], I['V2'], I['N4'], I['V3'], I['N6'], I['V4'], I['N8'], I['V5']],
    'wood': [I['W0'], I['W1'], I['S1'], I['W2'], I['S2'], I['S3']],
    'iron': [I['N0'], I['N1'], I['B0'], I['N3'], I['B1'], I['N6']],
    'gold': [I['G0'], I['G1'], I['G2'], I['G3']],
    'water': [I['N0'], I['N1'], I['T0'], I['N2'], I['T1'], I['N3'], I['T2']],
    'cloth': [I['V0'], I['V1'], I['V2'], I['V3'], I['V4'], I['V5']],
    'cloak': [I['N0'], I['N1'], I['N2'], I['N3'], I['N4'], I['N5'], I['N6']],
    'red': [I['R0'], I['R1'], I['R2'], I['R3']],
    'shroom': [I['T2'], I['T4'], I['T5'], I['T6'], I['T7']],
    'cap': [I['V1'], I['V2'], I['V3'], I['V4'], I['V5'], I['V6']],
    'crystal': [I['V1'], I['V2'], I['V3'], I['V4'], I['V5'], I['V6'], I['M3'], I['N11']],
    'foam': [I['N5'], I['N7'], I['N8'], I['N9'], I['N10'], I['N11']],
    'flowerb': [I['N6'], I['N8'], I['N9'], I['N10']],
    'flowerm': [I['M0'], I['M1'], I['M2'], I['M3']],
    'flowerg': [I['G1'], I['G2'], I['G3']],
    'skin': [I['W1'], I['S1'], I['S2'], I['S3'], I['P0']],
    'fire': [I['F1'], I['F2'], I['G2'], I['G3']],
    'mud': [I['N0'], I['W0'], I['B0'], I['W1'], I['B1']],
    'reed': [I['E0'], I['E1'], I['E2'], I['E3'], I['G1']],
    'fern': [I['T0'], I['T1'], I['E1'], I['T3'], I['E2'], I['E3'], I['E4']],
}
MID = {k: i for i, k in enumerate(MAT)}
MNAME = list(MAT)


def rng(seed):
    return np.random.default_rng(seed)


def grid(h, w):
    return np.mgrid[0:h, 0:w].astype(np.float32)


def mask_draw(w, h, fn):
    im = Image.new('L', (w, h), 0)
    fn(ImageDraw.Draw(im))
    return np.array(im) > 127


def ellipse(w, h, cx, cy, rx, ry):
    return mask_draw(w, h, lambda d: d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255))


def poly(w, h, pts):
    return mask_draw(w, h, lambda d: d.polygon([tuple(map(float, p)) for p in pts], fill=255))


def line(w, h, pts, width=1):
    return mask_draw(w, h, lambda d: d.line([tuple(map(float, p)) for p in pts], fill=255, width=width))


def value_noise(w, h, cell, seed):
    """Smooth value noise 0..1."""
    g = rng(seed).random((int(h / cell) + 3, int(w / cell) + 3))
    yy, xx = grid(h, w) / cell
    x0, y0 = xx.astype(int), yy.astype(int)
    fx, fy = xx - x0, yy - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = g[y0, x0] * (1 - fx) + g[y0, x0 + 1] * fx
    b = g[y0 + 1, x0] * (1 - fx) + g[y0 + 1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


def fbm(w, h, cell, octaves, seed, gain=0.5):
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        out += value_noise(w, h, max(1.0, cell / 2 ** o), seed + o * 17) * amp
        tot += amp
        amp *= gain
    return out / tot


def dist_inside(mask, maxd=24):
    return kit.erode_dist(mask, maxd)


def dome(mask, radius):
    d = np.clip(dist_inside(mask, int(radius) + 1) / max(radius, 1e-3), 0, 1)
    return np.sqrt(1 - (1 - d) ** 2) * radius


def polyline_dist(w, h, pts):
    """Distance field to a polyline (pixels)."""
    yy, xx = grid(h, w)
    best = np.full((h, w), 1e9, np.float32)
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy or 1
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / L2, 0, 1)
        d = np.hypot(xx - (x0 + t * dx), yy - (y0 + t * dy))
        best = np.minimum(best, d)
    return best


def smooth_path(pts, n=8):
    """Catmull-Rom resample of a control polyline."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = map(np.array, p[i - 1:i + 3])
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                              (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(np.array(pts[-1]))
    return [tuple(x) for x in out]


class Sprite:
    """Material id + height + value detail + emissive; render() shades by the key light and locks to the palette."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.mat = np.full((h, w), -1, np.int16)
        self.hgt = np.zeros((h, w), np.float32)
        self.det = np.zeros((h, w), np.float32)
        self.emi = np.zeros((h, w, 3), np.float32)
        self.fix = np.full((h, w), T, np.uint8)
        self.sway = np.zeros((h, w), np.float32)
        self.phase = np.zeros((h, w), np.float32)
        self.rim = np.zeros((h, w), np.float32)

    def put(self, mask, mat, hgt=None, det=0.0, mode='set'):
        """Write a material region; hgt array or scalar; mode 'set' replaces, 'max' keeps the taller."""
        hv = hgt if isinstance(hgt, np.ndarray) else np.full(mask.shape, hgt or 0.0, np.float32)
        if mode == 'max':
            mask = mask & ((hv >= self.hgt) | (self.mat < 0))
        self.mat[mask] = MID[mat]
        self.hgt[mask] = hv[mask]
        dv = det if isinstance(det, np.ndarray) else np.full(mask.shape, det, np.float32)
        self.det[mask] = dv[mask]
        self.fix[mask] = T

    def pin(self, mask, pal):
        """Fixed palette colour over shading (glyphs, glints, outlines)."""
        self.fix[mask & (self.mat >= 0)] = I[pal] if isinstance(pal, str) else pal

    def glow(self, mask, rgb, k=1.0):
        self.emi[mask] += np.array(rgb, np.float32) * k

    @property
    def alpha(self):
        return self.mat >= 0

    def normals(self, strength=1.0):
        return kit.normals(self.hgt, strength)

    def render(self, base=0.32, gain=0.62, cav=0.06, outline=True, key=KEY, band=0.22, dith=0.42, cluster=False):
        n = self.normals()
        ndl = np.clip((n * key).sum(-1), -1, 1)
        hb = kit.blur(self.hgt, 2)
        v = base + gain * ndl + self.det + np.clip(self.hgt - hb, -3, 3) * cav
        h, w = self.mat.shape
        yy, xx = np.mgrid[0:h, 0:w]
        out = np.full((h, w), T, np.uint8)
        if cluster:
            rr = np.random.default_rng(4242)
            off = rr.integers(0, 3, w)
            cells = rr.random(((h + 3) // 3 + 1, w))
            pat = cells[((yy + off[None, :]) // 3), xx]
        else:
            pat = BAYER[yy % 4, xx % 4]
        for name, ramp in MAT.items():
            m = self.mat == MID[name]
            if not m.any():
                continue
            q = np.clip(v, 0, 0.999) * len(ramp)
            fr = q - np.floor(q)
            edge = (fr < band) | (fr > 1 - band)
            q = q + np.where(edge, (pat - 0.5) * dith, 0)
            k = np.clip(q.astype(int), 0, len(ramp) - 1)
            out[m] = np.array(ramp, np.uint8)[k[m]]
        f = self.fix != T
        out[f] = self.fix[f]
        if outline:
            a = self.alpha
            p = np.pad(a, 1)
            edge = a & ~(p[2:, 1:-1] & p[1:-1, 2:])
            dark = {MID[k]: MAT[k][0] for k in MAT}
            for mid, c in dark.items():
                e = edge & (self.mat == mid) & ~f
                out[e] = c
        return out

    def save(self, prefix, normal_strength=1.0, **kw):
        idx = self.render(**kw)
        rgb, _ = kit.to_rgb(idx)
        a = (self.alpha * 255).astype(np.uint8)
        Image.fromarray(np.dstack([rgb.astype(np.uint8), a]), 'RGBA').save(prefix + '.png')
        n = self.normals(normal_strength)
        kit.normal_png(n, prefix + '_n.png', self.alpha.astype(np.float32))
        files = {'albedo': os.path.basename(prefix) + '.png', 'normal': os.path.basename(prefix) + '_n.png'}
        if self.emi.max() > 0:
            e = np.clip(self.emi, 0, 255)
            ea = np.clip(e.max(-1), 0, 255)
            Image.fromarray(np.dstack([e, ea]).astype(np.uint8), 'RGBA').save(prefix + '_e.png')
            files['emissive'] = os.path.basename(prefix) + '_e.png'
        if self.sway.max() > 0:
            wt, ph = np.clip(self.sway / 2, 0, 1), self.phase.copy()
            for _ in range(2):
                p, q = np.pad(wt, 1), np.pad(ph, 1)
                for sl in ((slice(1, -1), slice(2, None)), (slice(1, -1), slice(0, -2)), (slice(2, None), slice(1, -1))):
                    grow = (wt == 0) & (p[sl] > 0)
                    wt, ph = np.where(grow, p[sl], wt), np.where(grow, q[sl], ph)
            rgba = np.dstack([wt, ph, np.clip(self.rim, 0, 1), np.ones_like(wt)])
            Image.fromarray((rgba * 255).astype(np.uint8), 'RGBA').save(prefix + '_w.png')
            files['sway'] = os.path.basename(prefix) + '_w.png'
        return files, idx


def paste_sprite(dst, src, x, y):
    """Composite src Sprite onto dst Sprite at x, y (top-left), all channels."""
    h, w = src.h, src.w
    x0, y0, x1, y1 = max(0, x), max(0, y), min(dst.w, x + w), min(dst.h, y + h)
    if x0 >= x1 or y0 >= y1:
        return
    sl_d = (slice(y0, y1), slice(x0, x1))
    sl_s = (slice(y0 - y, y1 - y), slice(x0 - x, x1 - x))
    m = src.alpha[sl_s]
    for attr in ('mat', 'hgt', 'det', 'fix', 'sway', 'phase', 'rim'):
        d, s = getattr(dst, attr)[sl_d], getattr(src, attr)[sl_s]
        d[m] = s[m]
    dst.emi[sl_d][m] += src.emi[sl_s][m]


def write_json(path, data):
    with open(path, 'w') as f:
        json.dump(data, f, indent=1)
