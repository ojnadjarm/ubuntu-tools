#!/usr/bin/env python3
"""Species presets: each preset(seed, size) -> (Canvas, pivot, meta) with the ground point as pivot."""
import math

import numpy as np

from core import Canvas, rng, poly_mask, line_mask, shift
from leaves import leafy_crown


# ---- shared parts ---------------------------------------------------------------------------------------------
def crown_layout(cx, cy, rx, ry, r, n=None, flat=1.0, drop=0.0):
    """Big leaf clusters filling a crown: back mass, outer lobed ring, lit inner/top clusters; back to front."""
    out = [(cx, cy, rx * 0.74, ry * 0.72)]
    k = n or max(5, int((rx + ry) / 11))
    a0 = r.uniform(0, 1)
    ring = []
    for i in range(k):
        a = (i + a0) / k * 2 * math.pi + r.uniform(-0.2, 0.2)
        dd = r.uniform(0.5, 0.62)
        s = r.uniform(0.4, 0.5)
        ring.append((cx + math.cos(a) * rx * dd, cy + math.sin(a) * ry * dd * flat + drop * max(0, math.sin(a)),
                     rx * s, ry * s * r.uniform(0.85, 1.0)))
    ring.sort(key=lambda c: c[1])
    out += ring
    for i in range(max(2, k // 3)):
        a = r.uniform(math.pi * 1.0, math.pi * 1.9)
        dd = r.uniform(0.1, 0.35)
        out.append((cx + math.cos(a) * rx * dd, cy + math.sin(a) * ry * dd - ry * 0.05, rx * r.uniform(0.34, 0.42),
                    ry * r.uniform(0.32, 0.4)))
    out.insert(1 + k // 2, (cx + rx * r.uniform(-0.1, 0.1), cy + ry * 0.05, rx * 0.5, ry * 0.45))
    return out


def trunk(cv, bx, by, wb, th, r, roots=4, rootlen=None, top_shadow=8, ramp='bark'):
    """Tapered bark column with flared roots sinking into the ground; lit left, furrows, crown shadow at the top."""
    xx, yy = cv.xx, cv.yy
    up = np.clip((by - yy) / th, 0, 1)
    half = wb * (1 - 0.25 * up) + np.clip(1 - (by - yy) / (wb * 1.6), 0, 1) ** 2 * wb * 0.9
    body = (np.abs(xx - bx) < half) & (yy <= by) & (yy >= by - th)
    u = np.clip((xx - bx) / np.maximum(half, 1), -1, 1)
    v = 0.78 - 0.62 * (u + 1) / 2
    col = np.floor(xx - bx + 0.5).astype(int)
    furrow = (np.abs(np.sin(col * 1.9 + r.uniform(0, 6))) > 0.82) & (np.abs(u) < 0.75)
    lv = np.where(v > 0.62, 4, np.where(v > 0.42, 3, np.where(v > 0.26, 2, 1))) - furrow * 1
    knot = (r.random(lv.shape) < 0.012) & (lv >= 3)
    lv = lv + knot
    lv = np.where((by - yy) > th - top_shadow, np.minimum(lv, 1 + (u < -0.3)), lv)
    lv = np.where(yy > by - 1.5, np.minimum(lv, 2), lv)
    cv.put(body, ramp, np.clip(lv, 1, 5), hgt=np.sqrt(np.clip(1 - u * u, 0, 1)) * wb, sway=0)
    cv.norim |= body
    rootlen = rootlen or wb * 2.2
    for i in range(roots):
        s = -1 if i % 2 == 0 else 1
        ln = rootlen * r.uniform(0.6, 1.0) * (1.0 if i < 2 else 0.6)
        x0, y0 = bx + s * wb * r.uniform(0.3, 0.7), by - wb * r.uniform(0.8, 1.4)
        x1, y1 = bx + s * (wb + ln), by + r.uniform(0.0, 2.0)
        top = [(x0, y0), (x0 + s * ln * 0.45, y0 + (y1 - y0) * 0.55), (x1, y1)]
        th_ = [2.4, 1.8, 1.0]
        pts = [(x - 0, y - t) for (x, y), t in zip(top, th_)] + [(x, y + t * 0.6) for (x, y), t in reversed(list(zip(top, th_)))]
        m = poly_mask(cv.w, cv.h, pts) & ~body
        upper = m & ~shift(m, 1, 0)
        lv = np.full(m.shape, 3 if s < 0 else 2)
        lv[upper] = 4 if s < 0 else 3
        lv[m & ~shift(m, -1, 0)] = 1
        cv.put(m, ramp, lv, hgt=1.5, sway=0)
        cv.norim |= m
    return body


def branches(cv, bx, top, spread, r, n=3, ramp='bark'):
    """Limbs from the trunk top fanning into the crown (seen through gaps and under the lower clusters)."""
    for i in range(n):
        s = (i - (n - 1) / 2) / max(1, (n - 1) / 2)
        ex, ey = bx + s * spread + r.uniform(-2, 2), top - spread * r.uniform(0.5, 0.8)
        mid = (bx + s * spread * 0.4, top - spread * 0.25)
        cv.stroke([(bx + s, top + 4), mid], ramp, 2 if s > 0 else 3, sway=0, width=3)
        cv.stroke([mid, (ex, ey)], ramp, 2 if s > 0 else 3, sway=0.3, width=2)


def blade(cv, x0, y0, ln, bend, lvl, ramp, phase, wbase=2, tip=1):
    """Grass blade: tapered (2 px base -> 1 px tip) curved stroke; tip one level lighter on the lit side."""
    pts = [(x0 + bend * t ** 1.6, y0 - ln * t) for t in np.linspace(0, 1, 6)]
    half = len(pts) // 2
    if wbase > 1:
        cv.stroke(pts[:half + 1], ramp, [lvl - 1] * half, sway=lambda f: f * 0.4, phase=phase, hgt=1, width=wbase)
    cv.stroke(pts[half:], ramp, [lvl, lvl, lvl + tip][:len(pts) - half - 1] + [lvl + tip] * 3, sway=lambda f: 0.4 + 0.6 * f,
              phase=phase, hgt=2)
    return pts[-1]


def tuft_at(cv, cx, by, wd, ht, r, ramp='grass', n=None, lean=0.0):
    """Ground tuft: blades fanning from a dark base, back blades darker, lit blades lean toward the light."""
    n = n or max(4, int(wd * 1.1))
    bl = sorted([(r.random(), cx + wd * (r.random() - 0.5)) for _ in range(n)])
    tips = []
    for dep, x0 in bl:
        ln = ht * r.uniform(0.5, 1.0) * (0.75 + 0.25 * dep)
        bend = (x0 - cx) * 0.9 + r.uniform(-1.5, 1.5) + lean
        lvl = 2 + int(round(dep * 2)) + (bend < 0)
        tips.append(blade(cv, x0, by, ln, bend, lvl, ramp, (x0 * 0.07) % 1.0, wbase=2 if ln > 5 else 1))
    base = (np.abs(cv.xx - cx) <= wd * 0.4) & (cv.yy >= by - 1) & (cv.yy <= by) & cv.alpha
    cv.lvl[base] = 1
    return tips


# ---- trees ----------------------------------------------------------------------------------------------------
def oak(seed=1, size=1.0):
    """Broad oak: 6-9 leaf clusters on a domed crown, limbs, flared roots, contact shadow and base tufts."""
    r = rng(seed)
    rx, ry = 40 * size, 32 * size
    tl = 20 * size
    w, h = int(2 * rx + 16), int(2 * ry + tl + 14)
    cv = Canvas(w, h, seed)
    cx, cy = w / 2, ry + 5
    bx, by = cx + r.uniform(-2, 2), h - 6
    cv.contact_shadow(bx + 5 * size, by + 1, rx * 0.95, 6 * size + 2)
    trunk(cv, bx, by, 6.5 * size, by - cy - ry * 0.3, r, roots=5, top_shadow=int(6 * size))
    branches(cv, bx, cy + ry * 0.55, rx * 0.5, r)
    leafy_crown(cv, crown_layout(cx, cy, rx, ry, r), 'oak', 'leaf', wgt=1.0, glints=0.25, holes=0.5)
    for s in (-1, 1):
        tuft_at(cv, bx + s * 9 * size, by + 1, 7, 6, r)
    return cv.finish(), (int(bx), int(by)), {'kind': 'tree'}


def blossom(seed=1, size=1.0):
    """Cherry: pink bundle crown over a green-shadowed core, dark curved trunk, petals settled in the shade."""
    r = rng(seed)
    rx, ry = 38 * size, 28 * size
    tl = 20 * size
    w, h = int(2 * rx + 16), int(2 * ry + tl + 14)
    cv = Canvas(w, h, seed)
    cx, cy = w / 2, ry + 5
    bx, by = cx + r.uniform(-2, 2), h - 6
    cv.contact_shadow(bx + 5 * size, by + 1, rx * 0.95, 6 * size + 2)
    trunk(cv, bx, by, 5 * size, by - cy - ry * 0.3, r, roots=4, top_shadow=int(6 * size))
    branches(cv, bx, cy + ry * 0.55, rx * 0.55, r, n=4)
    alt = lambda x, y, lv, rr: 'leaf' if lv <= 1 and rr.random() < 0.6 else None
    leafy_crown(cv, crown_layout(cx, cy, rx, ry, r), 'round', 'blossom', alt=alt, glints=0.3, flowers='cherry',
                flower_ramp='blossom', flower_p=0.3, accent=0.1, holes=0.4, core_ramp='leaf')
    pts = np.argwhere((cv.shade > 0) & ~cv.alpha)
    for (y, x) in pts[r.random(len(pts)) < 0.035]:
        cv.put((cv.yy == y) & (cv.xx == x), 'blossom', int(r.integers(3, 6)))
        cv.norim[y, x] = True
    for s_ in (-1, 1):
        tuft_at(cv, bx + s_ * 8 * size, by + 1, 6, 5, r)
    return cv.finish(), (int(bx), int(by)), {'kind': 'tree', 'petals': True}


def willow(seed=1, size=1.0):
    """Weeping willow: flat bundle dome, then curtains of hanging leaf ribbons (dashed lit leaves, tips sway most)."""
    r = rng(seed)
    rx, ry = 40 * size, 20 * size
    drop = 38 * size
    w, h = int(2 * rx + 14), int(2 * ry + drop + 16)
    cv = Canvas(w, h, seed)
    cx, cy = w / 2, ry + 4
    bx, by = cx + r.uniform(-2, 2), h - 6
    cv.contact_shadow(bx + 4 * size, by + 1, rx * 0.9, 6 * size + 2)
    trunk(cv, bx, by, 6 * size, by - cy, r, roots=4, top_shadow=int(10 * size))

    def curtain(front):
        for g in np.arange(-0.95, 0.96, 0.095 / max(0.6, size)):
            if (r.random() < 0.5) != front:
                continue
            gx = cx + (g + r.uniform(-0.03, 0.03)) * rx
            ph = r.random()
            for j in range(int(r.integers(1, 3))):
                x = gx + j * 2.0
                u = (x - cx) / rx
                ytop = cy + ry * 0.55 * math.sqrt(max(0, 1 - u * u)) - 3
                ln = drop * (0.55 + 0.45 * r.random()) * (1 - 0.45 * u * u) * (0.75 if not front else 1.0)
                lean = 1.5 * u
                n = max(4, int(ln / 2))
                pts = [(x + lean * t * t, ytop + ln * t) for t in np.linspace(0, 1, n + 1)]
                lit = (3 if u < 0.1 else 2) + (1 if front and j == 0 else 0) - (0 if front else 1)
                cv.stroke(pts, 'willow', max(1, lit - 1), sway=lambda f: 0.5 + 1.3 * f, phase=ph, hgt=2)
                for k in range(1, int(ln), 2):
                    f = k / ln
                    sx_ = -1 if (k // 2 + j) % 2 == 0 else 1
                    px, py = x + lean * f * f, ytop + ln * f
                    m = np.array([[1, 0], [1, 0], [0, 1]], bool) if r.random() < 0.35 and f < 0.85 else np.array([[1], [1]], bool)
                    if sx_ < 0:
                        m = m[:, ::-1]
                    lv = lit + (1 if sx_ < 0 and u < 0.3 else 0) - (1 if f > 0.85 else 0)
                    cv.leaf(m, np.full(m.shape, max(1, lv), np.int16), int(round(px + sx_ * (1 + m.shape[1] // 2) - (m.shape[1] // 2 if sx_ > 0 else 0))) + (0 if sx_ < 0 else 0),
                            int(round(py)) + 1, 'willow', hgt=2, sway=0.5 + 1.3 * f, phase=ph, flex=0.5 + 1.3 * f, flut=1.0,
                            flip=r.random() < 0.6, thin=True)
    curtain(False)
    leafy_crown(cv, crown_layout(cx, cy, rx, ry, r, flat=0.8), 'willow', 'willow', wgt=0.6, glints=0.15, spacing=2.6, big=0.5, twig_p=0.1)
    curtain(True)
    return cv.finish(rim_keep=0.6), (int(bx), int(by)), {'kind': 'tree'}


def conifer(seed=1, size=1.0, tiers=6):
    """Pine: tiers drawn bottom-up so each skirt hangs over the one below; each tier is a dark skirt covered by needle
    sprays (herringbone branches, drooping tips past the edge), lit left / shadow right."""
    r = rng(seed)
    rx = 22 * size
    H = rx * 3.0
    w, h = int(2 * rx + 12), int(H + 16)
    cv = Canvas(w, h, seed)
    cx, by = w / 2, h - 5
    cv.contact_shadow(cx + 4 * size, by + 1, rx * 0.95, 5 * size + 2)
    trunk(cv, cx, by, 3.5 * size, 14 * size, r, roots=2, rootlen=6 * size, top_shadow=int(8 * size))
    xx, yy = cv.xx, cv.yy
    base = by - 9 * size
    step = (base - 6) / (tiers + 0.6)
    for k in range(tiers):
        f = k / max(1, tiers - 1)
        hw = rx * (1.0 - 0.8 * f) + 2
        bot = base - k * step
        top = bot - step * 1.9
        u = (xx - cx) / hw
        period = max(4.0, 5 * size)
        saw = np.abs(((xx - cx + r.uniform(0, period)) % period) / period - 0.5) * 2
        edge = bot - 2.5 * (1 - u * u) * (1 - f * 0.5) + np.clip(np.abs(u) - 0.6, 0, 1) * 6 - saw * 3
        side = top + (bot - top) * np.abs(u) ** 1.3
        m = (np.abs(u) < 1) & (yy <= edge) & (yy >= side)
        ny = np.clip((yy - side) / np.maximum(edge - side, 1), 0, 1)
        v = 0.66 - 0.5 * u - 0.38 * ny ** 1.5 + 0.08 * f + r.normal(0, 0.02)
        lv = np.where(v > 0.78, 4, np.where(v > 0.52, 3, np.where(v > 0.3, 2, 1)))
        sw, ph = 0.3 + 0.7 * f, (k * 0.23 + seed * 0.1) % 1
        old = cv.alpha & ~m & shift(m, -2, 0) & (yy > bot - 3)
        cv.lvl[old] = 1
        cv.put(m, 'pine', lv, hgt=(1 - ny) * 4 + k * 2, sway=sw, phase=ph)
        needle_sprays(cv, cx, hw, m, lv, ny, r, sw, ph, k)
    tipm = (np.abs(xx - cx) < 0.6) & (yy < base - tiers * step - 0.5) & (yy > base - tiers * step - 5 * size)
    cv.put(tipm, 'pine', 3, sway=1.0, phase=0.9)
    return cv.finish(rim_keep=0.7), (int(cx), int(by)), {'kind': 'tree'}


def needle_sprays(cv, cx, hw, m, lv, ny, r, sw, ph, k):
    """Needles on one tier: short sprays slanting down and outward from the trunk (one level up on the lit left, one
    down on the shade side, staggered so they never merge), and needle points hanging below the tier edge."""
    one = np.ones((1, 1), bool)
    def put(x, y, l, fl, over=True):
        if 0 <= x < cv.w and 0 <= y < cv.h and (not over or cv.lvl[y, x] >= 2):
            cv.leaf(one, np.full((1, 1), int(np.clip(l, 1, 5)), np.int16), x, y, 'pine', hgt=2 + k * 2, sway=sw, phase=ph,
                    flex=sw * (0.7 + 0.5 * fl), flut=0.25 + 0.75 * fl, over=over, thin=not over)
    ys, xs = np.nonzero(m)
    for (y, x) in zip(ys, xs):
        s_ = 1 if x >= cx else -1
        u = (x - cx) / hw
        if not (0.1 < ny[y, x] < 0.75) or abs(x - cx) < 1.5:
            continue
        if (x * 2 + y * 3 + k) % 5 or r.random() < 0.2:
            continue
        b = lv[y, x]
        l = b + 1 if u < 0.15 else max(1, b - 1) if b >= 3 else b + 1
        for j in range(2 + (abs(u) > 0.5)):
            put(x + s_ * j, y + j // 2, l + (1 if j == 0 and u < -0.3 else 0), abs(u))
    edge = m & ~shift(m, -1, 0)
    ys, xs = np.nonzero(edge)
    for (y, x) in zip(ys, xs):
        u = (x - cx) / hw
        if (x + k) % 3 == 0 and abs(u) > 0.15:
            put(x, y + 1, (3 if u < 0 else 2), 1.0, over=False)
            if abs(u) > 0.5 and r.random() < 0.5:
                put(x + (1 if u > 0 else -1), y + 2, 2, 1.0, over=False)


def _shrub(seed, size, ramp, kind, alt=None, glints=0.2, n=None, rx=18, ry=13, **kw):
    r = rng(seed)
    rx, ry = rx * size, ry * size
    w, h = int(2 * rx + 10), int(2 * ry + 6)
    cv = Canvas(w, h, seed)
    by = h - 4
    cx, cy = w / 2, by - ry * 0.95
    cv.contact_shadow(cx + 3 * size, by, rx * 1.0, 4 * size + 1.5)
    cl = [(cx, cy + ry * 0.1, rx * 0.8, ry * 0.75)]
    k = n or max(3, int(rx / 5))
    for i in range(k):
        a = math.pi * (1.05 + 0.9 * i / max(1, k - 1)) + r.uniform(-0.15, 0.15)
        cl.append((cx + math.cos(a) * rx * 0.5, cy + math.sin(a) * ry * 0.35 + ry * 0.15, rx * r.uniform(0.45, 0.55), ry * r.uniform(0.55, 0.65)))
    cl.append((cx - rx * 0.12, cy - ry * 0.2, rx * 0.5, ry * 0.55))
    cl.append((cx + rx * 0.05, cy + ry * 0.35, rx * 0.6, ry * 0.5))
    leafy_crown(cv, cl, kind, ramp, wgt=0.7, alt=alt, glints=glints, **kw)
    tuft_at(cv, cx - rx * 0.6, by, 5, 4, r)
    tuft_at(cv, cx + rx * 0.7, by, 4, 3, r)
    return cv, r, (int(cx), int(by))


def bush(seed=1, size=1.0):
    """Round leafy bush: 5-7 bundle clusters, dark skirt where it meets the ground."""
    cv, r, pv = _shrub(seed, size, 'leaf', 'round', spacing=3.0)
    return cv.finish(), pv, {'kind': 'shrub'}


def holly(seed=1, size=1.0):
    """Holly: small glossy dark bundles with bright glints and red berry pairs on the lit side."""
    cv, r, pv = _shrub(seed, size, 'holly', 'holly', glints=0.6, rx=16, ry=13, spacing=3.2, accent=0.15)
    cand = np.argwhere(cv.alpha & (cv.lvl >= 2) & (cv.lvl <= 4))
    for (y, x) in cand[r.random(len(cand)) < 0.025]:
        for dy, dx, lv in ((0, 0, 3), (0, 1, 2), (-1, 0, 5), (1, 0, 1), (1, 1, 1)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < cv.h and 0 <= xx < cv.w and cv.alpha[yy, xx]:
                cv.put((cv.yy == yy) & (cv.xx == xx), 'berry', lv, sway=cv.sway[y, x], phase=cv.phase[y, x])
    return cv.finish(), pv, {'kind': 'shrub'}


def hydrangea(seed=1, size=1.0):
    """Flowering bush: broad leaves, then 4-6 domed flower heads on the lit upper half, each a mound of 4-petal
    florets shaded by the head dome (faint glow at night)."""
    cv, r, pv = _shrub(seed, size, 'leaf', 'broad', glints=0.0, rx=19, ry=13, spacing=3.6, big=0.5)
    ys, xs = np.nonzero(cv.alpha & (cv.yy < pv[1] - 4))
    top, x0, x1 = ys.min(), xs.min(), xs.max()
    nh = int(4 + 2 * size)
    for i in range(nh):
        hx = x0 + (x1 - x0) * (i + 0.5 + r.uniform(-0.25, 0.25)) / nh
        col = ys[np.abs(xs - hx) < 1.5]
        if not len(col):
            continue
        hy = col.min() + r.uniform(3.0, 6.5) * size
        hr = r.uniform(3.6, 4.8) * size ** 0.5
        head = cv.ellipse(hx, hy, hr, hr * 0.85)
        cv.put(head, 'flower', 1, hgt=6, sway=0.8, phase=r.random(), flut=0.6)
        fl = []
        for gy in np.arange(hy - hr, hy + hr + 1, 2.0):
            for gx in np.arange(hx - hr, hx + hr + 1, 2.0):
                x, y = gx + (1.0 if int(gy) % 4 < 2 else 0.0) + r.uniform(-0.4, 0.4), gy + r.uniform(-0.4, 0.4)
                if ((x - hx) / hr) ** 2 + ((y - hy) / (hr * 0.85)) ** 2 < 0.95:
                    fl.append((y, x))
        for (y, x) in sorted(fl):
            nx, ny = (x - hx) / hr, (y - hy) / hr
            v = 0.55 - 0.45 * nx - 0.55 * ny + r.normal(0, 0.06)
            base = 5 if v > 0.8 else 4 if v > 0.45 else 3 if v > 0.1 else 2
            m = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)
            lv = np.full((3, 3), base, np.int16)
            lv[1, 1] = base - 2 if base >= 4 else base - 1
            if base >= 4:
                lv[0, 1] = min(6, base + 1)
            cv.leaf(m, np.clip(lv, 1, 6), int(round(x)), int(round(y)), 'flower', hgt=7 - ny, sway=0.8,
                    phase=cv.phase[int(hy), int(hx)], flex=0.8, flut=0.5, flip=False)
    fl = cv.alpha & (cv.rid == __import__('palette').RID['flower'])
    cv.emi[fl & (cv.lvl >= 4)] = (40, 60, 120)
    return cv.finish(), pv, {'kind': 'shrub'}


def fern(seed=1, size=1.0):
    """Fern: 7 arching fronds (comb of 1 px pinnae every 2 px, longest mid-frond), lit upper pinnae, darker back
    fronds drawn first, dark heart where the fronds meet the ground."""
    r = rng(seed)
    rad = 20 * size
    w, h = int(rad * 2.1 + 8), int(rad * 1.25 + 8)
    cv = Canvas(w, h, seed)
    cx, by = w / 2, h - 3
    cv.contact_shadow(cx + 2, by, rad * 0.75, 3 * size + 1.5)
    n = 5
    fr = []
    for i in range(n):
        a = math.radians(200 + 140 * i / (n - 1) + r.uniform(-5, 5))
        fr.append((-abs(math.cos(a)), a, rad * r.uniform(0.8, 1.0)))
    fr.sort()
    for depth, (_, a, ln) in enumerate(fr):
        back = depth >= n - 3
        dx, dy = math.cos(a), math.sin(a)
        droop = ln * (0.1 + 0.5 * abs(dx))
        P_ = lambda t: (cx + dx * ln * t, by - 1 + dy * ln * t + droop * t * t)
        ph = r.random()
        lit = 4 - (1 if back else 0) - (1 if dx > 0.5 else 0)
        before = cv.alpha.copy()
        L = ln * 1.15
        for i in range(2, int(L), 3):
            t = i / L
            (px, py), (qx, qy) = P_(t), P_(min(1, t + 0.05))
            tx, ty = qx - px, qy - py
            tl = math.hypot(tx, ty) or 1
            tx, ty = tx / tl, ty / tl
            wl = (3.8 * size + 0.6) * math.sin(math.pi * min(1.0, t * 1.05)) ** 0.7 * (1 - 0.3 * t) + 0.6
            for s in (-1, 1):
                nx, ny = -ty * s, tx * s
                ex, ey = px + (nx * 0.85 + tx * 0.5) * wl, py + (ny * 0.85 + ty * 0.5) * wl
                up = ny < 0
                lv = lit - (0 if up else 1)
                mo = dict(sway=0.3 + 0.9 * t, phase=ph, hgt=2 + t * 2, flut=0.5 + 0.5 * t, lr=r.random())
                cv.stroke([(px, py), (ex, ey)], 'fern', [lv], **mo)
                if wl > 1.6:
                    cv.stroke([(px + tx, py + ty), (px + tx + (ex - px) * 0.6, py + ty + (ey - py) * 0.6)], 'fern',
                              [lv + (1 if up and lv >= 3 else -1)], **mo)
                if up and wl > 2:
                    cv.put((np.abs(cv.xx - round(ex)) < 0.5) & (np.abs(cv.yy - round(ey)) < 0.5), 'fern', lv + 1, thin=True, **mo)
        cv.stroke([P_(t) for t in np.linspace(0, 1, 9)], 'fern', [lit + 1] * 8, sway=lambda f: 0.3 + 0.9 * f, phase=ph, hgt=3)
        new = cv.alpha & ~before
        gap = before & ~new & (shift(new, 1, 0) | shift(new, 0, 1) | shift(new, 0, -1))
        cv.lvl[gap] = np.maximum(1, cv.lvl[gap] - 2)
    heart = cv.ellipse(cx, by - 1, 2.5 * size + 1, 2) & cv.alpha
    cv.lvl[heart] = 1
    return cv.finish(outline=False), (int(cx), int(by)), {'kind': 'ground'}


def tuft(seed=1, size=1.0):
    """Short meadow tuft."""
    r = rng(seed)
    w, h = int(16 * size + 6), int(12 * size + 4)
    cv = Canvas(w, h, seed)
    cv.contact_shadow(w / 2 + 1, h - 2, 7 * size, 2)
    tuft_at(cv, w / 2, h - 2, 10 * size, 9 * size, r, n=int(11 * size))
    return cv.finish(outline=False), (w // 2, h - 2), {'kind': 'ground'}


def tallgrass(seed=1, size=1.0):
    """Tall grass with drooping seed heads (pale stems, gold heads)."""
    r = rng(seed)
    w, h = int(20 * size + 8), int(24 * size + 6)
    cv = Canvas(w, h, seed)
    cv.contact_shadow(w / 2 + 1, h - 2, 8 * size, 2)
    tips = tuft_at(cv, w / 2, h - 2, 12 * size, 20 * size, r, n=int(12 * size))
    for (tx, ty) in tips:
        if r.random() < 0.45:
            for k in range(3):
                m = (np.abs(cv.xx - (tx + (k > 1))) < 0.5) & (np.abs(cv.yy - (ty + k)) < 0.5)
                cv.put(m, 'petal', 3 - (k == 2) + (k == 0), sway=1.0, phase=(tx * 0.07) % 1.0, thin=True)
    return cv.finish(outline=False), (w // 2, h - 2), {'kind': 'ground'}


def meadow(seed=1, size=1.0):
    """Wildflower tuft: short blades with 2x2 flowers (white, yellow centre) and a few blue ones."""
    r = rng(seed)
    w, h = int(18 * size + 6), int(14 * size + 4)
    cv = Canvas(w, h, seed)
    cv.contact_shadow(w / 2 + 1, h - 2, 8 * size, 2)
    tips = tuft_at(cv, w / 2, h - 2, 12 * size, 10 * size, r, n=int(10 * size))
    for i, (tx, ty) in enumerate(tips):
        if r.random() < 0.5:
            ramp = 'flower' if i % 3 == 0 else 'petal'
            for dy, dx, lv in ((0, 0, 5), (0, 1, 4), (1, 0, 4), (1, 1, 3), (-1, 0, 6)):
                m = (np.abs(cv.xx - (int(tx) + dx)) < 0.5) & (np.abs(cv.yy - (int(ty) + dy)) < 0.5)
                cv.put(m, ramp if lv != 6 else 'petal', lv if ramp == 'petal' else lv, sway=1.0, phase=(tx * 0.07) % 1.0, thin=True)
            c = (np.abs(cv.xx - int(tx)) < 0.5) & (np.abs(cv.yy - int(ty)) < 0.5)
            cv.put(c, 'petal', 3 if ramp == 'petal' else 5, sway=1.0, phase=(tx * 0.07) % 1.0, thin=True)
    return cv.finish(outline=False), (w // 2, h - 2), {'kind': 'ground'}


def glowflora(seed=1, size=1.0):
    """Night flora: a ring of glowing caps (cyan) and two moonbells on curved stems; emissive map drives the glow."""
    r = rng(seed)
    w, h = int(34 * size + 8), int(24 * size + 6)
    cv = Canvas(w, h, seed)
    by = h - 4
    cv.contact_shadow(w / 2 + 1, by, 13 * size, 3)
    caps = [(dx * size + r.uniform(-1, 1), b * size, cr * size * r.uniform(0.9, 1.1))
            for dx, b, cr in ((-7, 3, 4.2), (6, 2, 3.6), (0, 0, 5.8), (9, -1, 2.6))]
    caps.sort(key=lambda c: c[1], reverse=True)
    for i in range(2):
        sx = w / 2 + (-6 if i == 0 else 7) * size
        ln = (17 if i == 0 else 13) * size
        pts = [(sx + 5 * size * math.sin(t * 2.4) * (1 if i else -1), by - ln * math.sin(t * 2.0) / math.sin(2.0) * 0.9) for t in np.linspace(0, 1, 8)]
        cv.stroke(pts, 'stem', [2] * 7, sway=lambda f: f, phase=0.3 * i, hgt=1)
        bx_, by_ = pts[-1]
        stamp = [[-1, 5, 4, -1], [5, 5, 4, 3], [6, -1, -1, 6]]
        for j, row in enumerate(stamp):
            for i_, lv in enumerate(row):
                if lv >= 0:
                    m = (np.abs(cv.xx - (round(bx_) - 1 + i_)) < 0.5) & (np.abs(cv.yy - (round(by_) + 1 + j)) < 0.5)
                    cv.put(m, 'cap', lv, sway=1.0, phase=0.3 * i, hgt=2)
                    cv.emi[m] = (140, 255, 240) if lv == 6 else (60, 200, 210)
    for (dx, back, cr) in caps:
        x, gy = w / 2 + dx, by - back
        cr *= 1 - back / (14 * size)
        ht = cr * 1.1
        sw = max(1.0, cr * 0.32)
        st = (np.abs(cv.xx - x) < sw) & (cv.yy <= gy) & (cv.yy >= gy - ht)
        cv.put(st, 'stem', np.where(cv.xx < x - sw * 0.3, 4, np.where(cv.xx < x + sw * 0.5, 3, 2)), hgt=1)
        top = gy - ht
        cap = cv.ellipse(x, top + 1.5, cr, cr * 1.05) & (cv.yy <= top + 1.5)
        lip = cap & ~shift(cap, -1, 0)
        d = (cv.xx - (x - cr * 0.35)) ** 2 + (cv.yy - (top - cr * 0.35)) ** 2
        lv = np.where(d < (cr * 0.4) ** 2, 6, np.where(cv.xx < x + cr * 0.35, 5, 4))
        ring = (shift(cap, 1, 0) | shift(cap, -1, 0) | shift(cap, 0, 1) | shift(cap, 0, -1)) & ~cap & cv.alpha
        cv.lvl[ring] = 1
        cv.put(cap, 'cap', lv, hgt=3)
        cv.lvl[lip] = 3
        cv.emi[cap] = (40, 170, 190)
        cv.emi[cap & (cv.lvl >= 6)] = (150, 255, 240)
    tuft_at(cv, w / 2 - 9 * size, by, 5, 5, r)
    tuft_at(cv, w / 2 + 11 * size, by, 4, 4, r)
    return cv.finish(), (w // 2, by), {'kind': 'ground', 'glow': True}


PRESETS = {'oak': oak, 'willow': willow, 'conifer': conifer, 'blossom': blossom, 'bush': bush, 'holly': holly,
           'hydrangea': hydrangea, 'fern': fern, 'tuft': tuft, 'tallgrass': tallgrass, 'meadow': meadow,
           'glowflora': glowflora}
