#!/usr/bin/env python3
"""Leaf art: one readable leaf (shape outline, lit half, shaded half, dark lower edge, midrib), flowers, needles, as stamps."""
import math

import numpy as np

import palette as P
from rig import LIGHT

# half-width profile along the leaf (s = 0 base .. 1 tip) per shape, as a share of the full width
SHAPES = {
    'oak': lambda s: np.sin(np.pi * np.clip(s, 0, 1) ** 0.85) ** 0.75 * (1 + 0.16 * np.sin(s * 3 * np.pi) * (s > 0.25)),
    'round': lambda s: np.sqrt(np.clip(1 - (2 * s - 1) ** 2, 0, 1)),
    'blade': lambda s: np.sin(np.pi * np.clip(s, 0, 1) ** 0.6) ** 0.9,
    'holly': lambda s: np.sin(np.pi * np.clip(s, 0, 1) ** 0.9) ** 0.7 * (1 + 0.32 * (np.sin(s * 4.5 * np.pi) > 0.55)),
    'broad': lambda s: np.sin(np.pi * np.clip(s, 0, 1) ** 0.7) ** 0.55,
    'petal': lambda s: np.sqrt(np.clip(1 - (2 * s - 1) ** 2, 0, 1)) ** 0.8,
}


def _normal(base, side, tilt=0.35):
    n = np.array(base, np.float32) + tilt * np.array([side[0], side[1], 0.0], np.float32)
    return n / np.linalg.norm(n)


def leaf(shape, length, width, ang, lvl, ramp, nrm=(0, 0, 1), rib=None, outline=1, hl=False, stem=True, under=False):
    """Leaf stamp pointing at angle ang (radians, screen y down) from its base; returns (stamp, (ox, oy)) with the
    base at stamp pixel (ox, oy). Lit half = lvl + 1, shaded half = lvl, lower/right edge = outline level."""
    ux, uy = math.cos(ang), math.sin(ang)
    vx, vy = -uy, ux
    r = int(math.ceil(length + 2))
    n = 2 * r + 1
    ss = 4
    g = (np.arange(n * ss) + 0.5) / ss - r - 0.5
    X, Y = np.meshgrid(g, g)
    u = X * ux + Y * uy
    v = X * vx + Y * vy
    s = u / length
    hw = 0.5 * width * SHAPES[shape](s) + 0.15
    inside = (s >= 0) & (s <= 1) & (np.abs(v) <= hw)
    cov = inside.reshape(n, ss, n, ss).mean(axis=(1, 3))
    m = cov >= 0.42
    # pixel centres in leaf coords
    c = np.arange(n) - r
    CX, CY = np.meshgrid(c, c)
    pu = CX * ux + CY * uy
    pv = CX * vx + CY * vy
    lit_side = 1 if (vx * LIGHT[0] + vy * LIGHT[1]) > 0 else -1
    lit = (pv * lit_side) > 0.35
    if under:
        lit = ~lit
    lv = np.where(lit, lvl + 1, lvl).astype(np.int16)
    if rib is None:
        rib = length >= 7
    if rib:
        rm = (np.abs(pv) < 0.5) & (pu > 0.5) & (pu < length * 0.72) & m
        lv[rm] = lvl - 1 if not under else lvl
    if hl:
        top = (pv * lit_side > 0.35) & (pu > length * 0.3) & (pu < length * 0.8)
        lv[top & m & (pv * lit_side < width * 0.32)] = min(lvl + 2, P.LEVELS - 1)
    # outline: edge pixels whose open side faces down or right
    if outline is not None:
        open_d = np.zeros_like(m)
        open_d[:-1] = ~m[1:]
        open_r = np.zeros_like(m)
        open_r[:, :-1] = ~m[:, 1:]
        open_u = np.zeros_like(m)
        open_u[1:] = ~m[:-1]
        open_l = np.zeros_like(m)
        open_l[:, 1:] = ~m[:, :-1]
        dark = m & (open_d | open_r)
        lv[dark] = outline
        light_edge = m & (open_u | open_l) & ~dark & (pv * lit_side > 0)
        if not under:
            lv[light_edge] = np.minimum(lv[light_edge] + (1 if hl else 0), P.LEVELS - 1)
    if stem:
        bx, by = r - int(round(ux * 1.0)), r - int(round(uy * 1.0))
        if not m[by, bx]:
            m[by, bx] = True
            lv[by, bx] = max(outline or 1, lvl - 1)
    lvl_a = np.where(m, lv, -1).astype(np.int16)
    rid = np.full((n, n), P.RID[ramp], np.int16)
    nr = np.zeros((n, n, 3), np.float32)
    sd = np.array([vx, vy]) * lit_side
    nr[...] = _normal(nrm, -sd * 0.0, 0)
    nr[lit] = _normal(nrm, -sd)
    nr[~lit] = _normal(nrm, sd)
    emi = np.zeros((n, n, 3), np.float32)
    return crop((lvl_a, rid, nr, emi), r, r)


def crop(stamp, ox, oy):
    lvl = stamp[0]
    ys, xs = np.nonzero(lvl >= 0)
    if len(ys) == 0:
        return stamp, (ox, oy)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return tuple(a[y0:y1, x0:x1] for a in stamp), (ox - x0, oy - y0)


def flower(kind, lvl, ramp, nrm=(0, 0, 1)):
    """Small flower stamps: 'cherry' 5-petal 5x5 with a dark centre, 'floret' 3x3 cross with a centre, 'star' 3x3."""
    pats = {
        'cherry': ['.aa..', 'abbaa', 'abcba', '.abba', '..aa.'],
        'cherry2': ['..aa.', 'aabba', 'abcba', 'aabb.', '.aa..'],
        'floret': ['.a.', 'aca', '.a.'],
        'floret2': ['.aa', 'aca', 'aa.'],
        'berry': ['ab', 'bc'],
        'hydra': ['.ab.', 'abcb', 'bcba', '.aa.'],
        'bell': ['.bb.', 'baab', 'aaaa', 'a..a'],
    }
    rows = pats[kind]
    h, w = len(rows), len(rows[0])
    lv = np.full((h, w), -1, np.int16)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == 'a':
                lv[y, x] = lvl
            elif ch == 'b':
                lv[y, x] = lvl + 1
            elif ch == 'c':
                lv[y, x] = lvl - 2 if kind.startswith('cherry') else lvl + 2
    rid = np.full((h, w), P.RID[ramp], np.int16)
    nr = np.zeros((h, w, 3), np.float32) + _normal(nrm, (0, 0))
    return (np.clip(lv, -1, P.LEVELS - 1), rid, nr, np.zeros((h, w, 3), np.float32)), (w // 2, h // 2)
