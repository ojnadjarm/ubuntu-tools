#!/usr/bin/env python3
"""Leaf glyphs per species (hand-drawn masks in 8 directions) and the twig-based leafy crown painter."""
import math
from functools import lru_cache

import numpy as np

from core import KEY, line_mask

# 'X' leaf, 'v' midrib (one level darker on big leaves), 'c' centre (two levels darker: petals, florets), '.' empty.
# Each variant gives the leaf pointing up and pointing up-right; rot90 makes the other six directions.
GLYPHS = {
    'oak': [(('.X.', 'XXX', 'XXX', '.v.'), ('.XX', 'XXX', 'vX.')),
            (('..X..', '.XXX.', 'XXXXX', 'XXXXX', '.XXX.', '..v..'), ('...XX', '..XXX', '.XXXX', 'XXXX.', 'XXX..', 'v....')),
            (('.X.', 'XXX', '.v.'), ('XX', 'vX'))],
    'round': [(('.X.', 'XXX', 'XXX', '.v.'), ('.XX', 'XXX', 'vX.')),
              (('.XX.', 'XXXX', 'XXXX', '.vv.'), ('..X.', '.XXX', 'XXX.', 'vX..')),
              (('.X.', 'XXX', '.v.'), ('XX', 'vX'))],
    'holly': [(('..X..', 'XXXXX', '.XXX.', 'XXXXX', '..v..'), ('..X.X', '.XXXX', 'XXXX.', '.XXX.', 'v.X..')),
              (('X.X', 'XXX', 'XvX', '.X.'), ('.X.X', 'XXXX', '.XX.', 'v...'))],
    'willow': [(('X', 'X', 'X', 'v'), ('.X', 'X.')),
               (('.X', 'XX', 'X.'), ('..X', '.X.', 'X..'))],
    'broad': [(('.XXX.', 'XXXXX', 'XXvXX', 'XXvXX', '.XvX.', '..v..'), ('..XXX', '.XXXX', 'XXXXX', 'XvXX.', 'vXX..', 'v....')),
              (('.X.', 'XXX', 'XXX', 'XvX', '.v.'), ('.XX', 'XXX', 'XvX', 'v..'))],
}
FLOWERS = {
    'cherry': [('.X.', 'XcX', '.X.'), ('.X.X.', 'XXcXX', '.XXX.'), ('XX', 'XX')],
    'floret': [('X.X', '.c.', 'X.X'), ('.X.', 'XcX', '.X.')],
}


def parse(rows):
    a = np.array([list(r) for r in rows])
    return a != '.', a == 'v', a == 'c'


@lru_cache(maxsize=None)
def oriented(kind, var, d):
    """(mask, rib, centre) of glyph variant `var` of `kind` pointing in direction d (0 = up, clockwise in 45 deg)."""
    up, dg = GLYPHS[kind][var % len(GLYPHS[kind])]
    base = parse(up if d % 2 == 0 else dg)
    k = d // 2
    return tuple(np.rot90(m, -k) for m in base)


def direction(dx, dy):
    """8-way direction index from a screen vector (y down): 0 up, 2 right, 4 down, 6 left."""
    return int(round(math.atan2(dx, -dy) / (math.pi / 4))) % 8


def shade_leaf(mask, rib, ctr, base, r, glint=0.0):
    """Per-pixel levels for one accent leaf: flat body, lit up/left edge +1 on bright leaves, stem/midrib and
    flower centre darker, an optional glint on the lit tip. The cast shadow under it separates it from the mass."""
    p = np.pad(mask, 1)
    up_open = ~p[:-2, 1:-1] & mask
    lf_open = ~p[1:-1, :-2] & mask
    dn_open = ~p[2:, 1:-1] & mask
    rt_open = ~p[1:-1, 2:] & mask
    lv = np.full(mask.shape, base, np.int16)
    if base >= 4:
        lv[up_open | (lf_open & ~dn_open)] += 1
    lv[rib & dn_open] -= 1
    lv[ctr] -= 2
    if base >= 4 and r.random() < glint:
        ys, xs = np.nonzero(up_open)
        if len(ys):
            i = int(np.argmin(xs + ys))
            lv[ys[i], xs[i]] = base + 2
    return np.clip(lv, 1, 6)


def light_level(x, y, kx, ky, krx, kry, ccx, ccy, crx, cry, k, nk, bias, r):
    """Leaf base level from its cluster dome (0.68) and the whole-crown dome (0.32): grouped value bands."""
    nx, ny = (x - kx) / krx, (y - ky) / kry
    d = math.hypot(nx, ny)
    nz = math.sqrt(max(0.05, 1 - min(1.0, d) ** 2))
    lc = (nx * KEY[0] + ny * KEY[1] + nz * KEY[2]) / math.sqrt(nx * nx + ny * ny + nz * nz)
    Cx, Cy = (x - ccx) / crx, (y - ccy) / cry
    Cz = math.sqrt(max(0.05, 1 - min(1.0, Cx * Cx + Cy * Cy)))
    lr = (Cx * KEY[0] + Cy * KEY[1] + Cz * KEY[2]) / math.sqrt(Cx * Cx + Cy * Cy + Cz * Cz)
    v = 0.68 * lc + 0.32 * lr - 0.55 * max(0.0, ny - 0.15) + 0.1 * (k / max(1, nk - 1)) - 0.32 * max(0.0, Cy) ** 1.5 + bias + r.normal(0, 0.035)
    return (1 if v < 0.12 else 2 if v < 0.36 else 3 if v < 0.6 else 4), nz


def leafy_crown(cv, clusters, kind, ramp, wgt=1.0, bias=0.0, alt=None, glints=0.0, spacing=3.4, twig='bark',
                flip=0.55, big=0.6, accent=0.16, core_ramp=None, twig_p=0.6, flowers=None, flower_ramp=None, flower_p=0.0, holes=0.0):
    """Crown of real leaves: each cluster is a fan of twigs from a hidden spur; leaves sit alternately along every twig,
    pointing out along it, so edge leaves break the silhouette. One lit level per leaf from the domes (value grouping),
    lit edge / dark edge / midrib per glyph, twigs visible in the gaps over a dark core.
    alt(x, y, lvl, r) -> ramp or None swaps a leaf's ramp; flowers: FLOWERS key painted as petal clusters."""
    r = cv.r
    x0 = min(c[0] - c[2] for c in clusters); x1 = max(c[0] + c[2] for c in clusters)
    y0 = min(c[1] - c[3] for c in clusters); y1 = max(c[1] + c[3] for c in clusters)
    ccx, ccy, crx, cry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    nk = len(clusters)
    nvar = len(GLYPHS[kind])
    for k, (kx, ky, krx, kry) in enumerate(clusters):
        ph = r.random()
        wk = wgt * (0.55 + 0.45 * np.clip((ccy + cry - ky) / (2 * cry), 0, 1)) * (1.0 + 0.25 * abs(kx - ccx) / crx)
        core = cv.ellipse(kx, ky + kry * 0.1, krx * 0.72, kry * 0.7)
        cv.put(core, core_ramp or ramp, 1, hgt=kry * 0.3 + k, sway=wk, phase=ph, flex=wk)
        cv.norim[core] = False
        ox, oy = kx + r.uniform(-0.15, 0.15) * krx, ky + kry * 0.45
        per = 2 * math.pi * math.sqrt((krx * krx + kry * kry) / 2)
        nt = max(5, int(per / (spacing * 1.7)))
        leaves = []
        for i in range(nt):
            a = (i + r.uniform(-0.35, 0.35)) / nt * 2 * math.pi
            dx, dy = math.sin(a), -math.cos(a)
            if dy > 0.55 and r.random() < 0.55:
                continue
            ex, ey = kx + dx * krx * r.uniform(0.86, 1.08), ky + dy * kry * r.uniform(0.86, 1.08)
            pts = [(ox, oy), ((ox + ex) / 2 + r.uniform(-1, 1), (oy + ey) / 2 + r.uniform(-1, 1)), (ex, ey)]
            if r.random() < twig_p:
                cv.put(line_mask(cv.w, cv.h, pts[1:], 1) & ~cv.alpha | (line_mask(cv.w, cv.h, pts[1:], 1) & (cv.lvl == 1)),
                       twig, 2 if dx < 0 else 1, hgt=1, sway=wk, phase=ph, flex=wk)
            L = math.hypot(ex - ox, ey - oy)
            t0 = 0.12 + 0.25 * r.random()
            s = 0
            t = t0
            while t <= 1.0:
                px, py = ox + (ex - ox) * t, oy + (ey - oy) * t
                side = 1 if s % 2 == 0 else -1
                la = a + side * r.uniform(0.45, 0.85)
                lx, ly = px + math.sin(la) * 1.2, py - math.cos(la) * 1.2
                leaves.append((lx, ly, la, t))
                s += 1
                t += spacing / max(L, 1) * r.uniform(0.85, 1.2)
            leaves.append((ex + dx, ey + dy, a + r.uniform(-0.2, 0.2), 1.05))
            if r.random() < 0.5:
                fa = a + r.choice([-1, 1]) * r.uniform(0.5, 0.9)
                fx, fy = ox + (ex - ox) * 0.55, oy + (ey - oy) * 0.55
                for tt in (0.4, 0.75, 1.0):
                    leaves.append((fx + math.sin(fa) * krx * 0.4 * tt, fy - math.cos(fa) * kry * 0.4 * tt, fa + r.uniform(-0.3, 0.3), 0.9))
        zs = []
        for (lx, ly, la, t) in leaves:
            d = math.hypot((lx - kx) / krx, (ly - ky) / kry)
            zs.append(math.sqrt(max(0.0, 1 - min(1.0, d) ** 2)) + r.uniform(-0.15, 0.15))
        accents = []
        dome = lambda yy, xx, kx=kx, ky=ky, krx=krx, kry=kry, k=k: (
            np.sqrt(np.clip(1 - ((xx - kx) / (krx * 1.1)) ** 2 - ((yy - ky) / (kry * 1.1)) ** 2, 0, 1)) * kry * 0.7 + k * 1.5 + 2)
        for j in np.argsort(zs):
            lx, ly, la, t = leaves[j]
            base, nz = light_level(lx, ly, kx, ky, krx, kry, ccx, ccy, crx, cry, k, nk, bias, r)
            edge = math.hypot((lx - kx) / krx, (ly - ky) / kry)
            mo = dict(hgt=dome, sway=wk, phase=ph, flex=wk * (0.9 + 0.2 * edge),
                      flut=min(1.0, 0.35 + 0.65 * edge), flip=r.random() < flip)
            if flowers and r.random() < flower_p * (0.4 + 0.2 * base):
                m, rib, ctr = parse(FLOWERS[flowers][int(r.integers(len(FLOWERS[flowers])))])
                accents.append((m, rib, ctr, min(5, base + 1), lx, ly, flower_ramp, mo, False))
                continue
            var = 1 if r.random() < big else (0 if nvar < 3 or r.random() < 0.6 else 2)
            m, rib, ctr = oriented(kind, var, direction(math.sin(la), -math.cos(la)))
            rp = (alt(lx, ly, base, r) if alt else None) or ramp
            cv.leaf(m, np.full(m.shape, base, np.int16), int(round(lx)), int(round(ly)), rp, **mo)
            if r.random() < accent * (1.6 if base >= 3 else 0.7):
                accents.append((m, rib, ctr, base, lx, ly, rp, mo, True))
        for (m, rib, ctr, base, lx, ly, rp, mo, cast) in accents:
            x, y = int(round(lx)), int(round(ly))
            if cast and base >= 2:
                cv.leaf(m, np.full(m.shape, base - 1, np.int16), x + 1, y + 1, rp, over=True, **dict(mo, flip=False))
            up = min(5, base + 1) if cast else base
            cv.leaf(m, shade_leaf(m, rib, ctr, up, r, glints), x, y, rp, **mo)
        if holes > 0:
            for _ in range(int(holes * krx * kry / 60)):
                hx, hy = kx + r.uniform(-0.55, 0.55) * krx, ky + r.uniform(0.0, 0.6) * kry
                hm = cv.ellipse(hx, hy, r.uniform(0.8, 1.6), r.uniform(0.6, 1.2)) & (cv.lvl <= 2)
                cv.lvl[hm] = -1
                cv.norim[hm] = True
