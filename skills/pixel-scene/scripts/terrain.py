#!/usr/bin/env python3
"""Ground layer from scene.json: grass + moss with AO, worn paths, flagstone plazas, plateau cliff with stairs, water, tufts, decals."""
import math

import numpy as np

import kit
from art import Sprite, MID, ellipse, poly, line, grid, rng, fbm, value_noise, dome, polyline_dist, smooth_path

TUFTS = [
    ["..x.x..", ".x.xx.x", "x.xox.x", ".ooxoo.", "..ooo.."],
    [".x...x.", "..x.x..", ".ox.xo.", "o.ooo.o", ".ooooo."],
    ["...x...", ".x.x.x.", "..xox..", ".ooooo."],
    ["x.....x", ".x.x.x.", ".ox.xo.", "..ooo.."],
    ["..x..", ".xox.", "ooooo"],
    [".x.x.", "x.o.x", ".ooo."],
]


def streams(spec):
    """Smoothed stream polylines with their half widths."""
    return [(smooth_path([tuple(p) for p in s['pts']], 6), s.get('width', 13) / 2) for s in spec.get('water', {}).get('streams', [])]


def plateau(spec, W, H):
    """Plateau top mask, cliff face band, depth into the face, per-column edge row, side walls."""
    c = spec.get('cliff')
    if not c:
        z = np.zeros((H, W), bool)
        return z, z, np.zeros((H, W), np.float32), np.zeros(W, int), z
    top = poly(W, H, c['poly'])
    edge = np.where(top.any(0), H - np.argmax(top[::-1], 0), 0)
    yy, xx = grid(H, W)
    has = top.any(0)
    face = (yy >= edge[None, :]) & (yy < edge[None, :] + c['height']) & has[None, :]
    side = top & ~(np.roll(top, 6, axis=1) & np.roll(top, -6, axis=1))
    side[:, :6] = side[:, -6:] = False
    return top, face, yy - edge[None, :], edge, side


def path_field(spec, W, H):
    """Distance to the nearest path minus its noisy half width (<0 inside)."""
    out = np.full((H, W), 99.0, np.float32)
    nz = value_noise(W, H, 7, 51) - 0.5
    for p in spec.get('paths', []):
        d = polyline_dist(W, H, smooth_path([tuple(q) for q in p['pts']], 8)) - (p['width'] / 2 + nz * 4)
        out = np.minimum(out, d)
    return out


def flagstones(W, H, cx, cy, rx, ry, seed, spacing=8.5):
    """Voronoi flagstones inside an ellipse: gap mask and per-stone dome height."""
    r = rng(seed)
    pts = []
    for ring_i in range(0, 9):
        rr = ring_i / 8.0
        n = max(1, int(2 * math.pi * rr * rx / spacing))
        for k in range(n):
            a = 2 * math.pi * k / n + r.uniform(-0.2, 0.2) + ring_i * 0.37
            pts.append((cx + math.cos(a) * rx * rr + r.uniform(-1.5, 1.5), cy + math.sin(a) * ry * rr + r.uniform(-1, 1)))
    yy, xx = grid(H, W)
    best = np.full((H, W), 1e9)
    second = np.full((H, W), 1e9)
    for (px, py) in pts:
        d = np.hypot(xx - px, (yy - py) * 1.4)
        upd = d < best
        second = np.where(upd, best, np.minimum(second, d))
        best = np.where(upd, d, best)
    return (second - best) < 1.6, np.clip((second - best) / 3.0, 0, 1) ** 0.5 * 2.2


def plaza(S, W, H, pz, seed):
    """Flagstone ellipse with a segmented curb and an optional glowing rune groove; returns (inside, curb)."""
    (cx, cy), (rx, ry) = pz['at'], pz['r']
    yy, xx = grid(H, W)
    inside = ellipse(W, H, cx, cy, rx, ry)
    gap, sh = flagstones(W, H, cx, cy, rx, ry, seed, pz.get('spacing', 8.5))
    flag = inside & ~gap
    if pz.get('broken'):
        flag &= fbm(W, H, 9, 2, seed + 5) < 1 - pz['broken']
    det = (value_noise(W, H, 6, 71) - 0.5) * 0.18 + (value_noise(W, H, 2, 72) - 0.5) * 0.06
    S.put(inside & ~flag, 'moss', 0.0, -0.08)
    S.put(flag, 'stone', sh, det - 0.02)
    ed = np.hypot((xx - cx) / rx, (yy - cy) / ry)
    curb = (ed > 0.93) & (ed < 1.1)
    ang = np.arctan2((yy - cy) / ry, (xx - cx) / rx)
    u = (ang + math.pi) / (2 * math.pi) * 44
    seg_gap = np.abs(u - u.astype(int) - 0.5) > 0.44
    curb_h = np.sqrt(np.clip(1 - ((ed - 1.015) / 0.085) ** 2, 0, 1)) * 3
    if pz.get('broken'):
        seg_gap |= value_noise(W, H, 14, seed + 6) < pz['broken'] * 0.6
    S.put(curb & ~seg_gap, 'stone', curb_h + 1, 0.06 + det)
    S.put(curb & seg_gap, 'moss', 0.0, -0.1)
    rc = pz.get('runes')
    if rc:
        groove = (np.abs(ed - 0.64) < 0.016) & (np.sin(ang * 16) > -0.55)
        glyph = (np.abs(ed - 0.64) < 0.05) & (np.abs(np.sin(ang * 16 + 2.2)) > 0.985)
        S.put(groove | glyph, 'rune', -0.5, -0.1)
        S.pin(groove, pz.get('groove_pal', 'M0'))
        S.pin(glyph, pz.get('glyph_pal', 'M1'))
        S.glow(groove, [c * 0.8 for c in rc], 0.28)
        S.glow(glyph, rc, 0.6)
    return inside | curb, curb, flag


def build(spec):
    """Paint the ground sprite; return (Sprite, masks) for water, fog, collision and scatter."""
    W, H = spec['size']
    g = spec.get('ground', {})
    seed = g.get('seed', 7)
    r = rng(seed)
    S = Sprite(W, H)
    yy, xx = grid(H, W)
    big, mid = fbm(W, H, 70, 3, seed), fbm(W, H, 16, 2, seed + 1)
    base_det = (big - 0.5) * 0.3 + (mid - 0.5) * 0.03 + g.get('lift', 0.0)
    ao = np.zeros((H, W), np.float32)
    for t in spec.get('trees', []):
        tx, ty = t['at']
        rad = 46 * t.get('scale', 1.0)
        ao += np.clip(1 - np.hypot((xx - tx - 8) / rad, (yy - ty + 6) / (rad * 0.7)), 0, 1) ** 1.3
    ao += np.clip(1 - yy / max(g.get('top_shadow', 70), 1), 0, 1) * 0.8
    ao = np.clip(ao, 0, 1.2)
    base = g.get('base', 'grass')
    S.put(np.ones((H, W), bool), base, 0.0, base_det - ao * 0.26)
    moss = (fbm(W, H, 28, 3, seed + 3) + (kit.BAYER[yy.astype(int) % 4, xx.astype(int) % 4] - 0.5) * 0.05 + ao * 0.12) > g.get('moss', 0.7)
    S.put(moss, 'moss', 0.2, base_det * 0.8 - ao * 0.12 - 0.02)

    top, face, face_d, edge, side = plateau(spec, W, H)
    c = spec.get('cliff') or {}
    if c:
        ch = c['height']
        strata = np.sin(yy * 1.3 + value_noise(W, H, 10, 61) * 5) * 0.06 + (value_noise(W, H, 3, 62) - 0.5) * 0.12
        fh = (ch - face_d) * 0.9
        S.put(face, 'stone', fh + (value_noise(W, H, 4, 63) - 0.5) * 3, strata - 0.05)
        S.pin(face & (value_noise(W, H, 2.5, 64) > 0.78) & (face_d > 3), 'N1')
        S.put(face & (face_d < (2 + value_noise(W, H, 3, 65) * 6)), 'moss', fh + 1, 0.05)
        if c.get('stairs'):
            s0, s1 = c['stairs']
            stair = face & (xx >= s0) & (xx < s1)
            step = (face_d // 5).astype(int)
            riser = stair & ((face_d % 5) >= 3)
            S.put(stair & ~riser, 'stone', (ch - step * 5).astype(np.float32) * 0.2, -0.16 + (value_noise(W, H, 3, 66) - 0.5) * 0.14)
            S.put(riser, 'stone', (ch - step * 5 - (face_d % 5 - 3) * 2).astype(np.float32) * 0.2, -0.3)
            S.pin(stair & ((xx == s0) | (xx == s1 - 1)), 'N2')

    pf = path_field(spec, W, H)
    dirt = pf < 0
    worn = np.clip(-pf / 5, 0, 1)
    S.put(dirt & ~face, 'dirt', worn * 0.3, -0.14 + worn * 0.1 + (mid - 0.5) * 0.14 - ao * 0.08)
    S.put((pf > -1.2) & (pf < 1.4) & (value_noise(W, H, 2, 52) > 0.45) & ~face, 'dirt', 0.1, -0.12)

    paved = np.zeros((H, W), bool)
    curbs = np.zeros((H, W), bool)
    flags = np.zeros((H, W), bool)
    for k, pz in enumerate(spec.get('plazas', [])):
        a, cb, fl = plaza(S, W, H, pz, seed + 9 + k)
        paved |= a
        curbs |= cb
        flags |= fl

    wspec = spec.get('water', {})
    pond = np.zeros((H, W), bool)
    for pp in wspec.get('ponds', []):
        pond |= poly(W, H, pp)
    smasks = []
    for k, (pts, hw) in enumerate(streams(spec)):
        smasks.append(polyline_dist(W, H, pts) < hw + 1.5 * value_noise(W, H, 9, 41 + k))
    water = pond.copy()
    for m in smasks:
        water |= m
    bank = (kit.blur(water.astype(np.float32), 2) > 0.02) & ~water
    S.put(bank & ~face, 'mud', 0.5, -0.02 + (value_noise(W, H, 2, 81) - 0.5) * 0.2)
    S.put(water, 'water', 0.0, -0.2)

    tuft_stamps = [kit.grid(t, {'o': 1, 'x': 2}) for t in TUFTS]
    near_path = np.clip(1 - np.abs(pf) / 10, 0, 1)
    clump = np.clip((fbm(W, H, 9, 2, seed + 21) - 0.5) * 5, 0, 1)
    dens = 0.04 + 0.85 * clump + 0.5 * near_path * (pf > 0) + 0.3 * np.clip(ao, 0, 1)
    dens[dirt | flags | water | face | bank | curbs] *= 0.05
    dens[paved & ~flags & ~curbs] = 0.25
    n = g.get('tufts', 6000)
    xs, ys = r.uniform(0, W, n), r.uniform(0, H, n)
    keep = r.random(n) < dens[ys.astype(int), xs.astype(int)]
    for x, y in zip(xs[keep].astype(int), ys[keep].astype(int)):
        st_ = tuft_stamps[r.integers(len(tuft_stamps))]
        h, w = st_.shape
        x0, y0 = x - w // 2, y - h
        if x0 < 0 or y0 < 0 or x0 + w > W or y0 + h > H:
            continue
        reg = (slice(y0, y0 + h), slice(x0, x0 + w))
        m1, m2 = st_ == 1, st_ == 2
        base_v = S.det[y, x]
        S.mat[reg][m1 | m2] = MID['moss' if moss[y, x] else base]
        S.hgt[reg][m1] += 0.5
        S.hgt[reg][m2] += 1.0
        S.det[reg][m1] = base_v + 0.07
        S.det[reg][m2] = base_v + 0.15
        if y0 + h < H:
            S.det[y0 + h, x0:x0 + w][m1[-1] | m2[-1]] -= 0.07
        S.fix[reg][m1 | m2] = kit.T
    dec = r.random((H, W))
    grassy = ~(water | face | bank | paved | dirt)
    for y, x in zip(*np.nonzero(grassy & (dec < g.get('leaves', 0.0006) + 0.004 * ao))):
        S.pin(line(W, H, [(x, y), (x + r.choice([-1, 1]), y)]), g.get('leaf_pals', ['R1', 'G0', 'G1', 'W2', 'R0'])[r.integers(5)])
    for y, x in zip(*np.nonzero((dirt | (np.abs(pf) < 2)) & (dec > 0.9985) & ~water)):
        m = ellipse(W, H, x, y, 1.2, 0.8)
        S.put(m, 'stone', dome(m, 1) + 1, -0.22)
    flowers = g.get('flowers', [['N10', [120, 170, 255], 0.5], ['V5', [190, 120, 255], 0.35], ['P0', None, 0]])
    for y, x in zip(*np.nonzero(grassy & (dec > 1 - g.get('flower_rate', 0.0025)))):
        pal, rgb, k = flowers[r.integers(len(flowers))]
        m = np.zeros((H, W), bool)
        m[y, x] = True
        S.pin(m, pal)
        if rgb:
            S.glow(m, rgb, k)
        if x + 1 < W:
            S.pin(np.roll(m, 1, 1), 'E3')
    return S, dict(water=water, pond=pond, streams=smasks, face=face, top=top, edge=edge, side=side,
                   dirt=dirt, paved=paved, bank=bank, pf=pf)
