#!/usr/bin/env python3
"""Small non-foliage flora props: cattail reeds and glowing mushroom clusters (trees, bushes, grass: pixel-foliage)."""
import numpy as np

from art import Sprite, ellipse, line, grid, rng, dome


def reeds(n, seed, wd=14, ht=22):
    """Cattail clump: tall blades and brown heads, sway weight grows with height."""
    r = rng(seed)
    w, h = wd + 6, ht + 4
    S = Sprite(w, h)
    yy, xx = grid(h, w)
    for i in range(n):
        x0 = 3 + r.uniform(0, wd)
        tl = r.uniform(0.55, 1.0) * ht
        lean = r.uniform(-4, 4)
        pts = [(x0, h - 2), (x0 + lean * 0.5, h - 2 - tl * 0.6), (x0 + lean, h - 2 - tl)]
        S.put(line(w, h, pts, 1), 'reed', 2.0, r.uniform(-0.1, 0.15), mode='max')
        if i % 3 == 0:
            hx, hy = x0 + lean * 0.8, h - 2 - tl * 0.85
            S.put(ellipse(w, h, hx, hy, 1.0, 2.5), 'wood', 3.0, 0.05, mode='max')
    S.sway = np.clip((h - yy) / h, 0, 1) * S.alpha
    return S


def mushrooms(seed, n=4, mat_cap='cap'):
    """Glowing mushroom cluster: violet caps with mint gill rims and spots (emissive), pale stems."""
    r = rng(seed)
    w, h = 28, 20
    S = Sprite(w, h)
    yy, xx = grid(h, w)
    caps = sorted((h - 2 - r.uniform(0, 5), 5 + r.uniform(0, 17), r.uniform(2.6, 4.4)) for _ in range(n))
    for (y, x, s) in caps:
        stem = (np.abs(xx - x) <= 0.9) & (yy <= y) & (yy >= y - s * 1.3)
        S.put(stem, 'foam', 1.5, -0.15)
        cy, rx, ry = y - s * 1.4, s * 1.35, s * 0.8
        cap = ellipse(w, h, x, cy, rx, ry) & (yy <= cy + ry * 0.35)
        S.put(cap, mat_cap, dome(cap, s * 0.7) + 3, -0.12)
        gill = cap & (yy >= np.floor(cy + ry * 0.35))
        S.pin(gill, 'T6')
        S.glow(gill, (70, 255, 200), 0.45)
        hl = cap & (yy <= cy - ry * 0.45) & (xx <= x - rx * 0.2)
        S.pin(hl, 'V5')
        spots = cap & ~gill & ~hl & (((yy * 3 + xx * 2 + int(x)) % 7) == 0)
        S.pin(spots, 'T7')
        S.glow(spots, (90, 255, 210), 0.3)
    return S

