#!/usr/bin/env python3
"""T703 props: rune stones, crystal dais, lanterns, camp, logs, ruins, bridge, rocks, placeholder party."""
import math

import numpy as np

from art import Sprite, ellipse, poly, line, grid, rng, value_noise, dome


def _cyl_x(xx, cx, half, r):
    u = np.clip((xx - cx) / max(half, 1e-3), -1, 1)
    return np.sqrt(1 - u * u) * r


def rune_stone(seed, hgt=30, wd=11):
    """Leaning monolith: lit top-left, carved glowing glyph on the face, moss collar."""
    r = rng(seed)
    w, h = wd + 8, hgt + 8
    cx, base = w / 2, h - 3
    lean = r.uniform(-2, 2)
    pts = [(cx - wd / 2, base), (cx + wd / 2, base), (cx + wd / 2 - 1 + lean, base - hgt + 5),
           (cx + 1 + lean + r.uniform(-1, 1), base - hgt), (cx - wd / 2 + 2 + lean, base - hgt + 3)]
    m = poly(w, h, pts)
    S = Sprite(w, h)
    yy, xx = grid(h, w)
    hv = _cyl_x(xx, cx + lean * (base - yy) / hgt, wd / 2, wd * 0.45) + dome(m, 2) * 0.6
    S.put(m, 'stone', hv + (value_noise(w, h, 2, seed) - 0.5) * 1.5, (value_noise(w, h, 4, seed + 1) - 0.5) * 0.14)
    moss = m & (yy > base - 4 - value_noise(w, h, 2, seed + 2) * 5)
    S.put(moss, 'moss', hv + 0.5, 0.0)
    cap = m & (yy < base - hgt + 6 + value_noise(w, h, 2, seed + 3) * 3) & (xx < cx + 1)
    S.put(cap, 'moss', hv + 0.8, 0.08)
    gx = cx + lean * 0.5
    g0 = base - hgt * 0.72
    strokes = [[(gx, g0), (gx, g0 + 12)], [(gx - 2, g0 + 3), (gx + 2, g0 + 1)], [(gx - 2, g0 + 8), (gx + 2, g0 + 6)],
               [(gx - 1, g0 + 12), (gx + 2, g0 + 14)]]
    glyph = np.zeros((h, w), bool)
    for s in strokes[:2 + r.integers(0, 3)]:
        glyph |= line(w, h, s)
    glyph &= m
    S.hgt[glyph] -= 1
    S.pin(glyph, 'M2')
    S.glow(glyph, (255, 80, 190), 1.0)
    return S, (int(cx), int(base))


def dais_crystal(seed=3):
    """Two-tier round dais with a faceted crystal cluster; the crystal core is emissive."""
    w, h = 64, 76
    cx = w / 2
    S = Sprite(w, h)
    yy, xx = grid(h, w)
    for (rx, ry, top, face) in ((28, 13, 60, 5), (19, 9, 54, 5)):
        topm = ellipse(w, h, cx, top, rx, ry)
        facem = (((xx - cx) / rx) ** 2 < 1) & (yy >= top) & (yy <= top + face + ry * np.sqrt(np.clip(1 - ((xx - cx) / rx) ** 2, 0, 1)))
        blocks = (np.sin((xx - cx) * 0.9) > 0.85)
        S.put(facem & ~topm, 'stone', (top + face + ry - yy) * 0.3 + _cyl_x(xx, cx, rx, 4) * 0.4, -0.12 - blocks * 0.08)
        ring = topm & (np.abs(np.hypot((xx - cx) / rx, (yy - top) / ry) - 0.86) < 0.07)
        S.put(topm, 'stone', 6.0 + face, 0.1 + (value_noise(w, h, 3, seed) - 0.5) * 0.12)
        S.pin(ring, 'V2')
    glyph = ellipse(w, h, cx, 54, 13, 6) & ~ellipse(w, h, cx, 54, 11.5, 5)
    S.pin(glyph, 'M1')
    S.glow(glyph, (255, 70, 180), 0.6)
    shards = [(0, 54, 7, 40), (-9, 56, 4, 20), (8, 57, 4.5, 24), (-4, 58, 3, 13), (13, 60, 3, 11), (-14, 61, 2.5, 9)]
    for (dx, by, hw, ht) in sorted(shards, key=lambda s: s[1]):
        x0 = cx + dx
        tilt = dx * 0.12
        pts = [(x0 - hw, by), (x0 + hw, by), (x0 + hw * 0.9 + tilt * ht * 0.1, by - ht * 0.75),
               (x0 + tilt * ht * 0.12, by - ht), (x0 - hw * 0.9 + tilt * ht * 0.1, by - ht * 0.75)]
        m = poly(w, h, pts)
        lit = m & (xx < x0 + tilt * (by - yy) * 0.1 - hw * 0.15)
        S.put(m, 'crystal', 8.0, -0.25)
        S.put(lit, 'crystal', 8.0, 0.0)
        S.put(m & (yy < by - ht * 0.72), 'crystal', 8.0, 0.15)
        core = m & (np.abs(xx - x0 - tilt * (by - yy) * 0.1) < hw * 0.35) & (yy > by - ht * 0.8)
        S.pin(core & (yy < by - 3), 'M3')
        k = 1.0 if dx == 0 else 0.6
        S.glow(m & ~lit, (120, 50, 230), 0.16 * k)
        S.glow(core, (255, 120, 220), 0.5 * k)
        S.pin(line(w, h, [(x0 - hw * 0.6, by - ht * 0.7), (x0 + tilt, by - ht + 2)]) & m, 'N11')
    return S, (int(cx), 68)


def lantern(seed):
    """Wooden post with crossbar and a hanging iron lantern; glass is emissive gold."""
    w, h = 18, 40
    S = Sprite(w, h)
    yy, xx = grid(h, w)
    post = (xx >= 6) & (xx <= 8) & (yy >= 6) & (yy <= 37)
    S.put(post, 'wood', _cyl_x(xx, 7, 1.5, 1.5), (value_noise(w, h, 2, seed) - 0.5) * 0.15)
    bar = (yy >= 6) & (yy <= 7) & (xx >= 6) & (xx <= 14)
    S.put(bar, 'wood', 2.0, 0.1)
    S.put((xx == 13) & (yy >= 8) & (yy <= 10), 'iron', 2.0, 0.0)
    frame = (xx >= 10) & (xx <= 16) & (yy >= 11) & (yy <= 19)
    glass = (xx >= 11) & (xx <= 15) & (yy >= 13) & (yy <= 18)
    S.put(frame, 'iron', 3.0, 0.0)
    S.put((yy == 11) & (xx >= 10) & (xx <= 16), 'iron', 4.0, 0.2)
    S.put(glass, 'gold', 3.0, 0.5)
    S.pin(glass, 'G2')
    S.pin(glass & (yy >= 15) & (yy <= 16) & (xx >= 12) & (xx <= 14), 'G3')
    bars = glass & ((xx == 13) | (yy == 14))
    S.pin(bars, 'N1')
    S.glow(glass & ~bars, (255, 190, 100), 0.7)
    S.glow(glass & (yy >= 15) & (yy <= 16) & (xx >= 12) & (xx <= 14), (255, 230, 160), 0.6)
    base = ellipse(w, h, 7, 37, 4, 1.8)
    S.put(base, 'stone', dome(base, 1.5) + 0.5, 0.0)
    return S, (7, 37), (13, 16)


def stones_ring(w, h, cx, cy, rx, ry, n, seed, size=2.6):
    r = rng(seed)
    S = Sprite(w, h)
    for i in range(n):
        a = 2 * math.pi * i / n + r.uniform(-0.15, 0.15)
        m = ellipse(w, h, cx + math.cos(a) * rx, cy + math.sin(a) * ry, size * r.uniform(0.8, 1.2), size * 0.75)
        S.put(m, 'stone', dome(m, 2) + 1, (r.random() - 0.5) * 0.15, mode='max')
    return S


def campfire(seed=5):
    """Stone ring, crossed logs and ember bed; the flame itself is Godot particles."""
    w, h = 30, 22
    S = stones_ring(w, h, 15, 13, 10, 5.5, 9, seed)
    yy, xx = grid(h, w)
    bed = ellipse(w, h, 15, 13, 7, 3.5)
    S.put(bed, 'mud', 0.5, -0.1)
    emb = bed & (value_noise(w, h, 1.5, seed) > 0.55)
    S.pin(emb, 'F1')
    S.pin(emb & (value_noise(w, h, 1.2, seed + 1) > 0.6), 'F2')
    S.glow(emb, (255, 110, 40), 0.9)
    for (a, b) in [((8, 15), (21, 10)), ((9, 10), (22, 15)), ((15, 7), (15, 16))]:
        m = line(w, h, [a, b], 2)
        S.put(m, 'wood', dome(m, 1.5) + 2, -0.1, mode='max')
        tip = ellipse(w, h, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 0.5, 1.5, 1)
        S.pin(tip & m, 'F2')
        S.glow(tip & m, (255, 130, 50), 0.7)
    return S, (15, 17)


def log(length, rad, seed, moss=True, cut_end=True):
    """Fallen log lying horizontally: bark cylinder, cut end with rings, moss on top."""
    w, h = length + 6, rad * 2 + 8
    S = Sprite(w, h)
    yy, xx = grid(h, w)
    cy = h / 2 + 1
    body = (np.abs(yy - cy) < rad) & (xx >= 3) & (xx < length)
    u = np.clip((yy - cy) / rad, -1, 1)
    hv = np.sqrt(1 - u * u) * rad
    grooves = np.sin(yy * 2.1 + value_noise(w, h, 5, seed) * 3) * 0.08
    S.put(body, 'bark', hv, grooves + (value_noise(w, h, 3, seed + 1) - 0.5) * 0.1)
    if cut_end:
        end = ellipse(w, h, length, cy, rad * 0.55, rad)
        S.put(end, 'wood', rad + 0.5, 0.2)
        rings = end & (np.abs(np.hypot((xx - length) / (rad * 0.55), (yy - cy) / rad) - 0.55) < 0.12)
        S.pin(rings, 'W2')
    if moss:
        mm = body & (yy < cy - rad * 0.3) & (value_noise(w, h, 3, seed + 2) > 0.45)
        S.put(mm, 'moss', hv + 0.6, 0.05)
    return S, (w // 2, int(cy + rad))


def stump(rad, seed):
    w, h = rad * 2 + 10, rad * 2 + 12
    S = Sprite(w, h)
    yy, xx = grid(h, w)
    cx, top = w / 2, rad * 0.6 + 2
    ht = rad
    side = (np.abs(xx - cx) < rad) & (yy >= top) & (yy <= top + ht + rad * 0.5 * np.sqrt(np.clip(1 - ((xx - cx) / rad) ** 2, 0, 1)))
    S.put(side, 'bark', _cyl_x(xx, cx, rad, rad), np.sin(xx * 1.7) * 0.06)
    for k, sx in enumerate((-1, 1, -0.3)):
        m = line(w, h, [(cx + sx * rad * 0.7, top + ht), (cx + sx * (rad + 4), top + ht + 4)], 2)
        S.put(m, 'bark', 2.0, -0.05, mode='max')
    tp = ellipse(w, h, cx, top, rad, rad * 0.5)
    S.put(tp, 'wood', rad + 2.0, 0.22)
    rings = tp & (np.abs(np.sin(np.hypot((xx - cx), (yy - top) * 2) * 1.6)) > 0.85)
    S.pin(rings, 'W2')
    return S, (int(cx), int(top + ht + rad * 0.5))


def pillar(seed):
    """Broken ruin column with ivy."""
    w, h = 22, 40
    S = Sprite(w, h)
    yy, xx = grid(h, w)
    cx = 11
    body = (np.abs(xx - cx) < 6) & (yy > 8 + value_noise(w, h, 1.5, seed) * 6) & (yy < 36)
    flutes = np.sin((xx - cx) * 1.6) * 0.07
    S.put(body, 'stone', _cyl_x(xx, cx, 6, 6), flutes + (value_noise(w, h, 3, seed + 1) - 0.5) * 0.12)
    base = (np.abs(xx - cx) < 8) & (yy >= 32) & (yy < 38)
    S.put(base, 'stone', _cyl_x(xx, cx, 8, 7), 0.05)
    ivy = body & (value_noise(w, h, 2, seed + 2) + (yy / h) * 0.6 > 0.95)
    S.put(ivy, 'leaf', S.hgt + 0.8, 0.1)
    chunk = ellipse(w, h, 18, 37, 3, 1.8)
    S.put(chunk, 'stone', dome(chunk, 1.5) + 1, 0.0, mode='max')
    return S, (cx, 37)


def signpost(seed):
    w, h = 26, 30
    S = Sprite(w, h)
    yy, xx = grid(h, w)
    post = (xx >= 12) & (xx <= 13) & (yy >= 4) & (yy <= 28)
    S.put(post, 'wood', 2.0, 0.0)
    b1 = poly(w, h, [(3, 6), (20, 5), (23, 8), (20, 11), (3, 11)])
    b2 = poly(w, h, [(5, 14), (22, 15), (22, 19), (5, 19), (2, 17)])
    S.put(b1, 'wood', 3.0, 0.15)
    S.put(b2, 'wood', 3.0, 0.08)
    S.pin(line(w, h, [(6, 8), (17, 8)]) & b1, 'W1')
    S.pin(line(w, h, [(7, 17), (19, 17)]) & b2, 'W1')
    return S, (12, 28)


def bridge(span=34, width=22, seed=8):
    """Plank bridge crossing the stream west-east; rails with posts."""
    w, h = span + 8, width + 14
    S = Sprite(w, h)
    yy, xx = grid(h, w)
    deck = (xx >= 4) & (xx < span + 4) & (yy >= 8) & (yy < 8 + width)
    plank = ((xx - 4) // 4).astype(int)
    seam = ((xx - 4) % 4) == 0
    arch = np.sin(np.clip((xx - 4) / span, 0, 1) * math.pi) * 3
    S.put(deck, 'wood', arch + 2, (np.sin(plank * 2.7) * 0.08) + (value_noise(w, h, 2, seed) - 0.5) * 0.1 - seam * 0.2)
    for ry in (6, 8 + width):
        rail = (yy >= ry - 2 - arch * 0.5) & (yy <= ry - arch * 0.5) & (xx >= 4) & (xx < span + 4)
        S.put(rail, 'wood', arch + 6, 0.12)
        for px in (4, 4 + span // 2, span + 2):
            p = (xx >= px) & (xx <= px + 1) & (yy >= ry - 6) & (yy <= ry + 1)
            S.put(p, 'wood', arch + 8, 0.05)
    return S, (w // 2, 8 + width + 2)


def rock(rx, ry, seed, moss=0.5):
    r = rng(seed)
    w, h = int(rx * 2 + 6), int(ry * 2 + 6)
    S = Sprite(w, h)
    cx, cy = w / 2, h / 2
    pts = []
    for i in range(10):
        a = 2 * math.pi * i / 10 + r.uniform(-0.2, 0.2)
        k = r.uniform(0.78, 1.05)
        pts.append((cx + math.cos(a) * rx * k, cy + min(math.sin(a), 0.75) * ry * k))
    m = poly(w, h, pts)
    yy, xx = grid(h, w)
    facets = value_noise(w, h, 3, seed) * 3
    S.put(m, 'stone', dome(m, min(rx, ry) * 0.9) + facets, (value_noise(w, h, 2, seed + 1) - 0.5) * 0.1)
    if moss > 0:
        mm = m & (yy < cy - ry * 0.1) & (value_noise(w, h, 3, seed + 2) > 1 - moss)
        S.put(mm, 'moss', S.hgt + 0.5, 0.06)
    return S, (int(cx), int(cy + ry * 0.7))


def figure(seed, cloak='cloak', staff=False):
    """Placeholder party member: hooded cloak silhouette with a rim-lit edge (avatars land in T701/T702)."""
    w, h = 20, 34
    S = Sprite(w, h)
    yy, xx = grid(h, w)
    cx = 10
    body = poly(w, h, [(cx - 3, 9), (cx + 3, 9), (cx + 7, 31), (cx - 7, 31)])
    hood = ellipse(w, h, cx, 9, 4.5, 5)
    S.put(body, cloak, _cyl_x(xx, cx, 7, 5) + (31 - yy) * 0.05, -0.05 + np.sin(xx * 1.4) * 0.05)
    S.put(hood, cloak, dome(hood, 3) + 4, 0.1)
    face = ellipse(w, h, cx + 0.5, 10.5, 2.2, 2)
    S.put(face, 'cloak', 2.0, -0.4)
    S.pin(face, 'N0')
    S.pin((yy == 10) & ((xx == cx - 1) | (xx == cx + 1)), 'N10')
    feet = (yy >= 31) & (yy <= 32) & (np.abs(xx - cx) < 5)
    S.put(feet, 'cloak', 0.5, -0.3)
    if staff:
        st = (xx == cx + 7) & (yy >= 4) & (yy <= 32)
        S.put(st, 'wood', 6.0, 0.1)
        orb = ellipse(w, h, cx + 7, 3, 1.6, 1.6)
        S.put(orb, 'shroom', 7.0, 0.4)
        S.glow(orb, (90, 255, 200), 1.0)
    return S, (cx, 32)


def bedroll(seed=2):
    w, h = 24, 14
    S = Sprite(w, h)
    yy, xx = grid(h, w)
    m = ellipse(w, h, 12, 7, 10, 4.5)
    S.put(m, 'cloak', dome(m, 3) + 1, -0.05 + np.sin(xx * 0.9) * 0.08)
    roll = ellipse(w, h, 19, 7, 3.5, 4.5)
    S.put(roll, 'cloak', dome(roll, 3) + 3, 0.05)
    return S, (12, 11)


def gate(seed=11, span=32, hgt=40):
    """Shrine gate (torii): two posts, tie beam, upswept lintel and a centre plaque; posts only collide."""
    w, h = span + 22, hgt + 10
    S = Sprite(w, h)
    yy, xx = grid(h, w)
    cx, base = w / 2, h - 2
    nz = (value_noise(w, h, 2, seed) - 0.5) * 0.12
    for px in (cx - span / 2, cx + span / 2):
        post = (np.abs(xx - px) <= 2) & (yy >= base - hgt + 8) & (yy <= base)
        S.put(post, 'red', _cyl_x(xx, px, 2.5, 2.5), nz - 0.14)
        foot = (np.abs(xx - px) <= 3) & (yy >= base - 3) & (yy <= base)
        S.put(foot, 'stone', _cyl_x(xx, px, 3.5, 3) + 0.5, -0.05)
    tie = (yy >= base - hgt + 14) & (yy <= base - hgt + 16) & (np.abs(xx - cx) <= span / 2 + 5)
    S.put(tie, 'red', 3.0, nz - 0.08)
    u = (xx - cx) / (w / 2 - 1)
    sweep = (u ** 4) * 4
    top = (yy >= base - hgt + 4 - sweep) & (yy <= base - hgt + 8 - sweep * 0.6) & (np.abs(u) <= 1)
    S.put(top, 'red', 4.0 + (base - hgt + 8 - yy) * 0.4, nz - 0.02)
    cap = (yy >= base - hgt + 2 - sweep) & (yy <= base - hgt + 3 - sweep) & (np.abs(u) <= 1)
    S.put(cap, 'iron', 6.0, 0.05)
    plaque = (np.abs(xx - cx) <= 3) & (yy >= base - hgt + 8) & (yy <= base - hgt + 14)
    S.put(plaque, 'wood', 4.5, 0.0)
    S.pin(plaque & (np.abs(xx - cx) <= 1) & (yy >= base - hgt + 10) & (yy <= base - hgt + 12), 'G2')
    moss = (top | tie) & (value_noise(w, h, 2, seed + 1) > 0.72)
    S.put(moss, 'moss', S.hgt + 0.4, 0.05)
    return S, (int(cx), int(base)), [(-span / 2, 0), (span / 2, 0)]


def stone_lantern(seed=12):
    """Stone shrine lantern (toro): wide foot, post, firebox with a glowing window, hipped cap."""
    w, h = 16, 32
    S = Sprite(w, h)
    yy, xx = grid(h, w)
    cx = 8
    nz = (value_noise(w, h, 2, seed) - 0.5) * 0.16 - 0.14
    foot = ellipse(w, h, cx, 28, 6, 2.5)
    S.put(foot, 'stone', dome(foot, 2) + 0.5, nz)
    post = (np.abs(xx - cx) <= 1.5) & (yy >= 18) & (yy <= 27)
    S.put(post, 'stone', _cyl_x(xx, cx, 2, 2) + 1, nz)
    shelf = (np.abs(xx - cx) <= 5) & (yy >= 16) & (yy <= 18)
    S.put(shelf, 'stone', 3.0, 0.08 + nz)
    box = (np.abs(xx - cx) <= 4) & (yy >= 10) & (yy <= 16)
    S.put(box, 'stone', _cyl_x(xx, cx, 4, 3) + 2, nz - 0.04)
    win = (np.abs(xx - cx) <= 1.5) & (yy >= 11) & (yy <= 14)
    S.pin(win, 'G2')
    S.pin(win & (yy >= 12) & (yy <= 13) & (np.abs(xx - cx) <= 0.5), 'G3')
    S.glow(win, (255, 190, 100), 0.9)
    roof = poly(w, h, [(1, 10), (15, 10), (11, 5), (5, 5)])
    S.put(roof, 'stone', 5.0 + (10 - yy) * 0.6, 0.1 + nz)
    knob = ellipse(w, h, cx, 4, 1.5, 1.5)
    S.put(knob, 'stone', 8.0, 0.15)
    moss = (roof | foot) & (value_noise(w, h, 2, seed + 1) > 0.6)
    S.put(moss, 'moss', S.hgt + 0.3, 0.04)
    return S, (cx, 29), (cx, 12)


def hokora(seed=13):
    """Small roadside shrine: stone plinth, wooden house with a glowing offering niche, gabled mossy roof."""
    w, h = 40, 44
    S = Sprite(w, h)
    yy, xx = grid(h, w)
    cx = w / 2
    nz = (value_noise(w, h, 2, seed) - 0.5) * 0.14
    plinth = (np.abs(xx - cx) <= 15) & (yy >= 34) & (yy <= 41)
    S.put(plinth, 'stone', (41 - yy) * 0.3 + 1 + _cyl_x(xx, cx, 15, 2), nz - 0.04)
    S.pin(plinth & (yy == 37), 'N2')
    body = (np.abs(xx - cx) <= 10) & (yy >= 18) & (yy <= 34)
    S.put(body, 'wood', _cyl_x(xx, cx, 10, 4) + 3, nz)
    S.pin(body & ((np.abs(xx - cx) == 10) | (np.abs(xx - cx) == 9)), 'W1')
    niche = (np.abs(xx - cx) <= 4) & (yy >= 23) & (yy <= 33)
    S.put(niche, 'gold', 2.0, 0.2)
    S.pin(niche, 'G1')
    flame = ellipse(w, h, cx, 28, 1.6, 2.6)
    S.pin(flame & niche, 'G3')
    S.glow(niche, (255, 170, 80), 0.6)
    S.glow(flame & niche, (255, 230, 160), 0.8)
    roof = poly(w, h, [(1, 20), (39, 20), (31, 8), (9, 8)])
    S.put(roof, 'iron', 6.0 + (20 - yy) * 0.5 + _cyl_x(xx, cx, 19, 2), 0.06 + nz)
    ridge = (yy >= 6) & (yy <= 8) & (np.abs(xx - cx) <= 12)
    S.put(ridge, 'red', 12.0, 0.1)
    S.pin(roof & (yy == 20), 'N1')
    moss = roof & (value_noise(w, h, 2.5, seed + 1) > 0.58)
    S.put(moss, 'moss', S.hgt + 0.4, 0.06)
    return S, (int(cx), 41), (int(cx), 27)
