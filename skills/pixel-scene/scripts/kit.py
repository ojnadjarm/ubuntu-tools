#!/usr/bin/env python3
"""Nocturne-AAA kit: palette, indexed drawing helpers, normal maps and a Light2D-style compositor."""
import os

import numpy as np
from PIL import Image, ImageFont, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, '..', 'fonts')

T = 255

PALETTE = [
    ('N0', '06071a'), ('N1', '0c1028'), ('N2', '131a3c'), ('N3', '1b2550'), ('N4', '253265'), ('N5', '32447c'),
    ('N6', '435a94'), ('N7', '5a76ac'), ('N8', '7894c4'), ('N9', '9db5da'), ('N10', 'c8dbf0'), ('N11', 'f2f6ff'),
    ('T0', '0a1f2c'), ('T1', '0f3140'), ('T2', '14464f'), ('T3', '1b5e60'), ('T4', '257a70'), ('T5', '379a83'),
    ('T6', '5ec29c'), ('T7', 'a4f0cc'),
    ('V0', '1d1335'), ('V1', '2c1b4f'), ('V2', '41286b'), ('V3', '5c3889'), ('V4', '7e52ac'), ('V5', 'a77ad0'),
    ('V6', 'd0a8ee'),
    ('M0', '5e1a5e'), ('M1', '9c2c7c'), ('M2', 'de4f9e'), ('M3', 'ff9ccc'),
    ('G1', 'b8862e'), ('G2', 'f2c45a'), ('G3', 'fff2b0'),
    ('W0', '2e1c22'), ('W1', '4f3028'), ('W2', '7a4c34'), ('S2', 'a86a4a'),
    ('P0', 'f0d4cc'), ('P1', 'c49aa8'),
    ('E0', '15291f'), ('E1', '24452e'), ('E2', '3a6a3a'), ('E3', '6a9a4e'),
    ('R0', '4c1631'), ('R1', '8e2240'), ('R2', 'd0404a'),
    # AAA extension (+10): skin, ember/flame, deep gold, lush foliage tips
    ('G0', '6e4a1c'), ('S1', '6a4232'), ('S3', 'd89a74'), ('F1', 'c0501e'), ('F2', 'ff8a3a'),
    ('E4', '94c070'), ('E5', 'c8e89a'), ('R3', 'f08070'), ('B0', '22303a'), ('B1', '3a4a52'),
]
NAMES = [n for n, _ in PALETTE]
RGB = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for _, h in PALETTE], dtype=np.float32)
IDX = {n: i for i, n in enumerate(NAMES)}
globals().update(IDX)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32

RAMP_N = [N0, N1, N2, N3, N4, N5, N6, N7, N8, N9, N10, N11]
RAMP_T = [T0, T1, T2, T3, T4, T5, T6, T7]
RAMP_V = [V0, V1, V2, V3, V4, V5, V6]
RAMP_M = [M0, M1, M2, M3]
RAMP_GOLD = [G0, G1, G2, G3]
RAMP_WOOD = [W0, W1, W2, S2]
RAMP_SKIN = [W1, S1, S2, S3, P0]
RAMP_LEAF = [E0, E1, E2, E3, E4, E5]
RAMP_RED = [R0, R1, R2, R3]
RAMP_FIRE = [F1, F2, G2, G3]
RAMP_STONE = [N1, B0, B1, N6, N8, N9]


def write_palette(path):
    with open(path, 'w') as f:
        f.write('; Nocturne-AAA-57 (T699 style B-AAA source-art palette; lit output is unconstrained)\n')
        for _, h in PALETTE:
            f.write('#' + h + '\n')


def layer(w, h, fill=T):
    """Indexed canvas; T = transparent."""
    return np.full((h, w), fill, dtype=np.uint8)


def paste(dst, src, x, y):
    """Paste indexed src (T transparent) onto dst at x, y with clipping."""
    h, w = src.shape
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x0 >= x1 or y0 >= y1:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    d = dst[y0:y1, x0:x1]
    m = s != T
    d[m] = s[m]


def grid(rows, key):
    """Char-grid sprite: rows of chars, key maps char -> palette index; '.' transparent."""
    h, w = len(rows), max(len(r) for r in rows)
    a = layer(w, h)
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != '.' and c != ' ':
                a[y, x] = key[c]
    return a


def ramp_shade(mask, ramp, light, t_dither=True):
    """Fill mask with a ramp by a light value array in 0..1, Bayer-dithered only at step edges."""
    h, w = mask.shape
    yy, xx = np.mgrid[0:h, 0:w]
    n = len(ramp)
    v = np.clip(light, 0, 0.999) * n
    if t_dither:
        v = v + (BAYER[yy % 4, xx % 4] - 0.5) * 0.5
    k = np.clip(v.astype(int), 0, n - 1)
    out = layer(w, h)
    out[mask] = np.array(ramp, dtype=np.uint8)[k[mask]]
    return out


def to_rgb(a, bg=None):
    """Indexed -> float RGB (h,w,3) 0..255 and alpha (h,w)."""
    alpha = (a != T).astype(np.float32)
    safe = np.where(a == T, 0, a)
    rgb = RGB[safe]
    if bg is not None:
        rgb[a == T] = RGB[bg]
        alpha[:] = 1
    return rgb, alpha


def save_indexed(a, path, scale=1, bg=N0):
    rgb, _ = to_rgb(a, bg)
    save_rgb(rgb, path, scale)


def save_rgb(rgb, path, scale=1):
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGB')
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    im.save(path)
    return im


# ---------------------------------------------------------------- height, normals, light

def erode_dist(mask, maxd=12):
    """Chamfer distance to the mask edge (4-neighbour erosion count), capped at maxd."""
    d = np.zeros(mask.shape, np.float32)
    cur = mask.copy()
    for i in range(maxd):
        if not cur.any():
            break
        d += cur
        p = np.pad(cur, 1)
        cur = cur & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return d


def dome(mask, radius=6.0):
    """Rounded height for a form: sqrt profile of edge distance."""
    d = np.clip(erode_dist(mask, int(radius) + 1) / radius, 0, 1)
    return np.sqrt(1 - (1 - d) ** 2) * radius


def normals(height, strength=1.0):
    """Normal map (h,w,3) in -1..1 from a height field; y up = toward screen top."""
    p = np.pad(height, 1, mode='edge')
    dx = (p[1:-1, 2:] - p[1:-1, :-2]) * 0.5 * strength
    dy = (p[2:, 1:-1] - p[:-2, 1:-1]) * 0.5 * strength
    n = np.stack([-dx, dy, np.ones_like(height)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def normal_png(n, path, alpha=None):
    """Godot-convention normal map PNG (x right, y up, OpenGL style)."""
    rgb = (n * 0.5 + 0.5) * 255
    if alpha is not None:
        im = Image.fromarray(np.dstack([rgb, alpha * 255]).astype(np.uint8), 'RGBA')
    else:
        im = Image.fromarray(rgb.astype(np.uint8), 'RGB')
    im.save(path)


def blur(img, r):
    """Separable box blur x3 (approximates gaussian), any channel count."""
    out = img.astype(np.float32)
    for _ in range(3):
        for ax in (0, 1):
            p = np.pad(out, [(r, r) if a == ax else (0, 0) for a in range(out.ndim)], mode='edge')
            c = np.cumsum(p, axis=ax, dtype=np.float32)
            c = np.concatenate([np.zeros_like(np.take(c, [0], axis=ax)), c], axis=ax)
            n = out.shape[ax]
            out = (np.take(c, range(2 * r + 1, 2 * r + 1 + n), axis=ax) - np.take(c, range(0, n), axis=ax)) / (2 * r + 1)
    return out


class Light:
    """Point light like Godot PointLight2D: position, colour, energy, radius, height (z for normal maps)."""

    def __init__(self, x, y, color, energy=1.0, radius=80, z=24, steps=0):
        self.x, self.y, self.color, self.energy = x, y, np.array(color, np.float32) / 255, energy
        self.radius, self.z, self.steps = radius, z, steps


def light_field(h, w, n, lights, ambient, sun=None):
    """Per-pixel light colour (h,w,3): ambient (CanvasModulate) + stepped point lights with N.L + optional directional."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    acc = np.ones((h, w, 3), np.float32) * (np.array(ambient, np.float32) / 255)
    if sun is not None:
        d, col, e = sun
        d = np.array(d, np.float32)
        d = d / np.linalg.norm(d)
        ndl = np.clip((n * d).sum(-1), 0, 1)
        acc += ndl[..., None] * (np.array(col, np.float32) / 255) * e
    for L in lights:
        lx, ly = L.x - xx, -(L.y - yy)
        dist = np.sqrt(lx ** 2 + ly ** 2)
        att = np.clip(1 - dist / L.radius, 0, 1) ** 2
        if L.steps:
            q = att * L.steps + (BAYER[yy.astype(int) % 4, xx.astype(int) % 4] - 0.5) * 0.6
            att = np.clip(np.floor(q) / L.steps, 0, 1)
        v = np.stack([lx, ly, np.full_like(lx, L.z)], -1)
        v /= np.linalg.norm(v, axis=-1, keepdims=True)
        ndl = np.clip((n * v).sum(-1), 0, 1) * 0.75 + 0.25
        acc += (att * ndl * L.energy)[..., None] * L.color
    return acc


def composite(albedo, n, lights, ambient, emissive=None, sun=None, bloom=(6, 0.9)):
    """Lit frame: albedo * light + emissive, then selective bloom from emissive only (Godot glow on HDR > 1)."""
    h, w, _ = albedo.shape
    out = albedo * light_field(h, w, n, lights, ambient, sun)
    if emissive is not None:
        out = out + emissive
        if bloom:
            out = out + blur(emissive, bloom[0]) * bloom[1]
    return np.clip(out, 0, 255)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def text_rgb(rgb, x, y, s, f, color, shadow=None):
    """Crisp 1-bit text onto an RGB float array."""
    h, w, _ = rgb.shape
    im = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = '1'
    d.text((x, y), s, font=f, fill=255)
    m = np.array(im) > 127
    if shadow is not None:
        sm = np.zeros_like(m)
        sm[1:, 1:] = m[:-1, :-1]
        rgb[sm & ~m] = np.array(shadow, np.float32)
    rgb[m] = np.array(color, np.float32)
    return m
