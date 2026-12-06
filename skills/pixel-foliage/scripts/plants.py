#!/usr/bin/env python3
"""Species builders: each preset lays out a Rig of rigid pieces (base, clusters, edge leaves, segments, falling leaves)."""
import math

import numpy as np

import leafart as L
from rig import Piece, Rig, Sprite, bake_rim

Z_SHADOW, Z_BACK, Z_TRUNK, Z_MID, Z_FRONT, Z_EDGE, Z_FALL = 0, 10, 20, 30, 40, 50, 60


def rng(seed):
    return np.random.default_rng(seed)


def dome_normal(x, y, cx, cy, rx, ry):
    nx, ny = (x - cx) / max(rx, 1), (y - cy) / max(ry, 1)
    nz = math.sqrt(max(0.15, 1 - min(1, nx * nx + ny * ny)))
    v = np.array([nx * 0.8, ny * 0.8, nz])
    return v / np.linalg.norm(v)


def scatter(r, cx, cy, rx, ry, n, dmin, tries=600):
    """Up to n points in an ellipse, at least dmin apart (rejection sampling)."""
    pts = []
    for _ in range(tries):
        if len(pts) >= n:
            break
        a, d = r.uniform(0, 2 * math.pi), math.sqrt(r.uniform(0, 1))
        x, y = cx + math.cos(a) * d * rx, cy + math.sin(a) * d * ry
        if all((x - px) ** 2 + (y - py) ** 2 >= dmin * dmin for px, py in pts):
            pts.append((x, y))
    return pts


def leaf_level(x, y, cx, cy, rx, ry, base):
    """Value group: upper-left of the cluster one level up, lower rim one level down."""
    nx, ny = (x - cx) / rx, (y - cy) / ry
    lv = base
    if -0.6 * nx - 0.8 * ny > 0.3:
        lv += 1
    if ny > 0.5:
        lv -= 1
    return lv


class Builder:
    """Shared painting helpers bound to one rig."""

    def __init__(self, w, h, pivot, kind, seed):
        self.rig = Rig(int(w), int(h), pivot, kind)
        self.r = rng(seed)
        self.w, self.h = int(w), int(h)
        self.crown = (w / 2, h / 2, w / 2, h / 2)

    def sprite(self):
        return Sprite(self.w, self.h)

    def piece(self, name, sprites, z, role='static', **kw):
        poses = [s.pose() for s in sprites]
        if any(p is None for p in poses):
            return -1
        return self.rig.add(Piece(name, poses, z, role, **kw))

    def leaf_at(self, sp, x, y, ang, shape, ln, wd, lvl, ramp, hl=False, under=False, outline=1):
        n = dome_normal(x, y, *self.crown)
        st, (ox, oy) = L.leaf(shape, ln, wd, ang, lvl, ramp, nrm=n, hl=hl, under=under, outline=outline)
        sp.blit(st, int(round(x)) - ox, int(round(y)) - oy)

    def cluster(self, name, cx, cy, rx, ry, shape, ln, wd, base, ramp, z, amp=1.0, stiff=1.0, limb=0, limb_x=None,
                limb_amp=1.0, density=1.0, twig=True, edge=2, flowers=None, flower_p=0.0, under_ramp='under',
                dip=1, hl_p=0.25, flower_ramp='blossom', flower_lv=1):
        """One rigid leaf cluster: a twig fan, leaves pointing out from a point low in the cluster, painted bottom-up so
        upper leaves overlap lower ones (their dark lower edge separates them); plus `edge` loose leaves as their own
        pieces (poses: rest, tilted downwind, underside) that break the silhouette."""
        r = self.r
        sp = self.sprite()
        ox, oy = cx, cy + ry * 0.55
        if twig:
            for k in range(2 + (rx > 9)):
                a = -math.pi / 2 + r.uniform(-0.9, 0.9)
                ex, ey = ox + math.cos(a) * rx * 0.7, oy + math.sin(a) * ry * 0.8
                sp.line([(cx + r.uniform(-1, 1), cy + ry + 1), (ox, oy), (ex, ey)], 2, 'bark')
        inner_rx, inner_ry = max(1.5, rx - ln * 0.55), max(1.5, ry - ln * 0.55)
        n = int(density * (rx * ry * math.pi) / (ln * wd * 0.62)) + 2
        pts = scatter(r, cx, cy, inner_rx, inner_ry, n, ln * 0.5)
        pts.sort(key=lambda p: -p[1])
        for x, y in pts:
            ang = math.atan2(y - oy, x - ox) + r.uniform(-0.35, 0.35)
            lv = leaf_level(x, y, cx, cy, rx, ry, base)
            fl = flowers and r.uniform() < flower_p
            if fl:
                st, (fx, fy) = L.flower(r.choice(flowers), lv + flower_lv, flower_ramp, dome_normal(x, y, *self.crown))
                sp.blit(st, int(round(x)) - fx, int(round(y)) - fy)
            else:
                self.leaf_at(sp, x, y, ang, shape, ln + r.integers(-1, 1, endpoint=True), wd, lv, ramp,
                             hl=(lv > base and r.uniform() < hl_p))
        self.rig.extra['leaves'] = self.rig.extra.get('leaves', 0) + len(pts) + edge
        ci = self.piece(name, [sp], z, 'cluster', amp=amp, stiff=stiff, cx=cx, cy=cy,
                        params=dict(limb=limb, limb_x=cx if limb_x is None else limb_x, limb_amp=limb_amp, dip=dip))
        # loose edge leaves on the outer rim, downwind side first
        for k in range(edge):
            a = r.uniform(-2.6, 0.5) if k % 2 == 0 else r.uniform(-math.pi, -0.6)
            x, y = cx + math.cos(a) * (rx - ln * 0.35), cy + math.sin(a) * (ry - ln * 0.35)
            ang = a + r.uniform(-0.3, 0.3)
            lv = leaf_level(x, y, cx, cy, rx, ry, base)
            poses = []
            for tilt, und in ((0.0, False), (0.55, False), (0.55, True)):
                s2 = self.sprite()
                ta = ang + tilt * (1 if math.cos(ang) < 0.9 else -0.4)
                self.leaf_at(s2, x, y, ta, shape, ln, wd, lv, under_ramp if und else ramp, under=und)
                poses.append(s2)
            self.piece(name + '_e%d' % k, poses, z + 5, 'leaf', parent=ci, cx=x, cy=y,
                       params=dict(thresh=0.35 + 0.3 * r.uniform(), ph=r.integers(0, 2), lag=r.uniform(0, 0.15)))
        return ci

    def faller(self, name, x, y, ground_y, t0, shape, ln, wd, lvl, ramp, under_ramp='under', drift=0.7):
        """A leaf that detaches at t0 and falls to ground_y: poses flat, edge-on sliver, underside."""
        s0 = self.sprite()
        self.leaf_at(s0, x, y, 0.3, shape, ln, wd, lvl, ramp)
        s1 = self.sprite()
        self.leaf_at(s1, x, y, 0.15, 'blade', ln, max(1.6, wd * 0.35), lvl - 1, ramp, outline=None)
        s2 = self.sprite()
        self.leaf_at(s2, x, y, 2.7, shape, ln, wd, lvl, under_ramp, under=True)
        return self.piece(name, [s0, s1, s2], Z_FALL, 'fall', cx=x, cy=y,
                          params=dict(t0=t0, drop=int(ground_y - y), drift=drift, ph=self.r.uniform(0, 6), norim=True))

    def flower_faller(self, name, x, y, ground_y, t0, lvl=4):
        sps = []
        for kind in ('cherry', 'floret2', 'floret'):
            s = self.sprite()
            st, (fx, fy) = L.flower(kind, lvl, 'blossom')
            if kind != 'cherry':
                st = (np.where(st[0] >= 0, lvl, -1).astype(np.int16),) + st[1:]
            s.blit(st, int(x) - fx, int(y) - fy)
            sps.append(s)
        return self.piece(name, sps, Z_FALL, 'fall', cx=x, cy=y,
                          params=dict(t0=t0, drop=int(ground_y - y), drift=0.9, ph=self.r.uniform(0, 6), norim=True,
                                      seq=(1, 2, 1, 2)))

    def trunk(self, sp, bx, by, top, wb, wt, lean=0.0, roots=3):
        """Tapered trunk lit from the left (3 bands), dark right edge, bark strokes, root flares."""
        r = self.r
        h = by - top
        for yy in range(int(top), int(by) + 1):
            f = (by - yy) / max(1, h)
            wdt = wb + (wt - wb) * f ** 0.8
            c = bx + lean * f * h + 0.8 * math.sin(f * 3.1 + r.uniform(0, 0.2))
            x0, x1 = int(round(c - wdt / 2)), int(round(c + wdt / 2))
            for xx in range(x0, x1 + 1):
                u = (xx - x0) / max(1, x1 - x0)
                lv = 4 if u < 0.3 else (3 if u < 0.7 else 2)
                if xx == x1:
                    lv = 0
                elif xx == x0:
                    lv = 3
                sp.put(np.s_[yy, xx], lv, 'bark', (-0.6 + u * 1.2, 0, 0.8))
        for k in range(int(wb // 2)):
            x = bx + r.uniform(-wb * 0.3, wb * 0.2)
            y0 = r.uniform(top + 2, by - 6)
            sp.line([(x, y0), (x + lean * 4, y0 + r.uniform(3, 6))], 2, 'bark')
        for k in range(roots):
            side = -1 if k % 2 == 0 else 1
            ln = r.uniform(3, 6) * (1 + 0.3 * k)
            pts = [(bx + side * wb * 0.35, by - 3), (bx + side * (wb * 0.5 + ln), by + 1), (bx + side * wb * 0.2, by + 1)]
            m = sp.poly(pts) & (sp.lvl < 0)
            sp.put(m, 3 if side < 0 else 2, 'bark')
            edge = m & ~np.roll(m, -1, 0)
            sp.put(edge, 1, 'bark')

    def limb(self, sp, x0, y0, x1, y1, w=2):
        sp.line([(x0, y0), ((x0 + x1) / 2 + self.r.uniform(-2, 2), (y0 + y1) / 2), (x1, y1)], 3, 'bark', width=w)
        sp.line([(x0 + 1, y0 + 1), ((x0 + x1) / 2 + 1, (y0 + y1) / 2 + 1), (x1 + 1, y1 + 1)], 1, 'bark', width=1)

    def finish(self):
        bake_rim(self.rig)
        return self.rig


# ---------------------------------------------------------------- trees

def _broadleaf(seed, size, kind, shape, ln, wd, ramp, base=3, flowers=None, flower_p=0.0, fall_n=3, petals=0,
               under_ramp='under', crown=(58, 44, 33), fork=0, low=(), wide=0.0):
    s = size
    W, H = int(round(104 * s)) + 8, int(round(100 * s))
    bx, by = W // 2 - 4, H - 6
    b = Builder(W, H, (bx, by), 'tree', seed)
    r = b.r
    ccx, ccy, crx, cry = bx + 1, by - crown[0] * s, crown[1] * s, crown[2] * s
    b.crown = (ccx, ccy, crx, cry)
    b.rig.extra['crop_y'] = int(ccy - 8 * s)
    base_sp = b.sprite()
    base_sp.shadow(bx + 3, by + 1, 30 * s, 6 * s)
    b.piece('shadow', [base_sp], Z_SHADOW)
    tr = b.sprite()
    top_y = ccy + cry * 0.35
    b.trunk(tr, bx, by, top_y, 12 * s, 7 * s, lean=r.uniform(-0.04, 0.04))
    # cluster layout: an outer ring with gaps, an inner pair, darker back clusters filling behind the gaps
    front = [(-0.68, 0.12), (-0.42, -0.45), (0.05, -0.68), (0.46, -0.42), (0.7, 0.1), (-0.36, 0.56), (0.38, 0.55),
             (-0.12, -0.02), (0.22, 0.12)] + list(low)
    back = [(-0.52, -0.1), (0.52, -0.12), (-0.18, -0.48), (0.24, -0.5), (0.0, 0.38), (-0.66, 0.42), (0.66, 0.42)]
    for k, (fx, fy) in enumerate(front[:7]):
        x, y = ccx + fx * crx, ccy + fy * cry
        x0, y0 = bx + r.uniform(-1, 1), top_y + 4
        if fork:
            f = (x - bx) / crx
            x0, y0 = x0 + f * 3 * s, y0 + fork * s * (1 - abs(f)) * r.uniform(0.3, 1)
        b.limb(tr, x0, y0, x, y + 5 * s, w=2)
    b.piece('trunk', [tr], Z_TRUNK, params=dict(norim=True))

    def lvl_at(fy, fx):
        lit = -0.55 * fx - 0.85 * fy
        return base + (1 if lit > 0.25 else 0) + (1 if lit > 0.7 else 0) - (1 if lit < -0.35 else 0)

    def limb_of(fx):
        return 0 if fx < -0.2 else (2 if fx > 0.2 else 1)

    for k, (fx, fy) in enumerate(back):
        x = ccx + (fx + r.uniform(-0.04, 0.04)) * crx
        y = ccy + (fy + r.uniform(-0.04, 0.04)) * cry
        sd = limb_of(fx)
        b.cluster('back%d' % k, x, y, 15 * s, 12 * s, shape, ln * s ** 0.3, wd * s ** wide, lvl_at(fy, fx) - 2, ramp, Z_BACK,
                  amp=0.6, limb=sd, limb_x=ccx + (sd - 1) * crx * 0.5, limb_amp=0.7, edge=0, twig=False,
                  flowers=flowers, flower_p=flower_p * 0.5, dip=0)
    for k, (fx, fy) in enumerate(front):
        x = ccx + fx * crx + r.uniform(-1.5, 1.5)
        y = ccy + fy * cry + r.uniform(-1.5, 1.5)
        sd = limb_of(fx)
        hi = fy < -0.3
        inner = 7 <= k < 9
        rr = (12 if inner else 14) * s
        b.cluster('c%d' % k, x, y, rr, rr * 0.82, shape, ln * s ** 0.3, wd * s ** wide, lvl_at(fy, fx), ramp,
                  Z_MID if inner else Z_FRONT, amp=1.3 if hi else 0.9, limb=sd,
                  limb_x=ccx + (sd - 1) * crx * 0.5, limb_amp=1.8 if hi else 1.2,
                  edge=0 if inner else 2, flowers=flowers, flower_p=flower_p, under_ramp=under_ramp)
    for k in range(fall_n):
        a = r.uniform(-0.6, 0.6)
        x = ccx + a * crx
        y = ccy + cry * r.uniform(0.2, 0.5)
        b.faller('fall%d' % k, x, y, by - r.uniform(-1, 3), [1.0, 4.3, 6.6, 2.2][k % 4] + r.uniform(0, 0.4), shape,
                 ln * 0.9, wd, base + 1, ramp, under_ramp)
    for k in range(petals):
        x = ccx + r.uniform(-0.7, 0.7) * crx
        y = ccy + cry * r.uniform(-0.1, 0.5)
        b.flower_faller('petal%d' % k, x, y, by - r.uniform(-1, 3), (k * 1.47 + 0.9) % 9.0)
    return b.finish()


def oak(seed=1, size=1.0):
    """Broad crown low on a short trunk: a front cluster hides the fork, limbs leave the trunk at staggered heights."""
    return _broadleaf(seed, size, 'tree', 'oak', 8, 5, 'leaf', crown=(52, 48, 37), fork=10, low=((0.0, 0.6),), wide=0.3)


def blossom(seed=1, size=1.0):
    return _broadleaf(seed, size, 'tree', 'round', 6, 4, 'leaf', base=3, flowers=['cherry', 'cherry2'], flower_p=0.62,
                      fall_n=0, petals=6)



def willow(seed=1, size=1.0):
    """Flat dome of blade-leaf clusters; strands of blade leaves hang as chains that trail the gust."""
    s = size
    W, H = int(round(104 * s)) + 8, int(round(98 * s))
    bx, by = W // 2 - 4, H - 6
    b = Builder(W, H, (bx, by), 'tree', seed)
    r = b.r
    ccx, ccy, crx, cry = bx + 1, by - 62 * s, 46 * s, 22 * s
    b.crown = (ccx, ccy, crx, cry)
    b.rig.extra['crop_y'] = int(ccy)
    sh = b.sprite()
    sh.shadow(bx + 3, by + 1, 32 * s, 6 * s)
    b.piece('shadow', [sh], Z_SHADOW)
    tr = b.sprite()
    b.trunk(tr, bx, by, ccy + cry * 0.4, 13 * s, 8 * s, lean=r.uniform(-0.05, 0.05))
    for fx in (-0.6, -0.2, 0.25, 0.6):
        b.limb(tr, bx, ccy + cry * 0.7, ccx + fx * crx, ccy - cry * 0.2, w=2)
    b.piece('trunk', [tr], Z_TRUNK, params=dict(norim=True))
    cl = []
    lay = [(-0.72, 0.2, 0), (-0.4, -0.35, 1), (0.0, -0.55, 1), (0.4, -0.35, 1), (0.74, 0.2, 0), (-0.25, 0.35, 0),
           (0.28, 0.35, 0)]
    for k, (fx, fy, hi) in enumerate(lay):
        x, y = ccx + fx * crx, ccy + fy * cry
        sd = 0 if fx < -0.2 else (2 if fx > 0.2 else 1)
        if k < 5:
            b.cluster('b%d' % k, x + 6 * s, y + 5 * s, 15 * s, 9 * s, 'blade', 7, 2.6, 1 + hi, 'willow', Z_BACK,
                      amp=0.5, limb=sd, limb_x=ccx + (sd - 1) * crx * 0.5, limb_amp=0.6, edge=0, twig=False, dip=0,
                      density=1.5)
        cl.append((b.cluster('c%d' % k, x, y, 17 * s, 11 * s, 'blade', 7, 2.6, 3 + hi - (fy > 0.3), 'willow',
                             Z_FRONT if fy > -0.5 else Z_MID, amp=0.8, limb=sd, limb_x=ccx + (sd - 1) * crx * 0.5,
                             limb_amp=0.9, edge=1, twig=False, dip=0, density=1.6), x, y))
    chain = 0
    for k in range(14):
        fx = -0.92 + 1.84 * (k + r.uniform(0.2, 0.8)) / 14
        x0 = ccx + fx * crx
        y0 = ccy + cry * (0.55 - 0.6 * fx * fx) + r.uniform(-1, 2)
        ln = (24 + 20 * (1 - abs(fx)) + r.uniform(-4, 4)) * s
        par = min(cl, key=lambda c: (c[1] - x0) ** 2 + (c[2] - y0) ** 2)[0]
        front = k % 3 != 1
        b.strand(chain, x0, y0, ln, par, Z_EDGE if front else Z_BACK, 3 if front else 2)
        chain += 1
    for k in range(3):
        x = ccx + r.uniform(-0.6, 0.6) * crx
        b.faller('fall%d' % k, x, ccy + cry * 0.6, by - r.uniform(-1, 3), [1.1, 4.4, 6.7][k], 'blade', 6, 2.4, 4,
                 'willow')
    return b.finish()


def _strand(self, chain, x0, y0, ln, parent, z, lv, seg=7):
    """A hanging willow strand: a 1 px stem with alternating blade leaves, cut into rigid links of `seg` px."""
    n = max(2, int(ln // seg))
    r = self.r
    for k in range(n):
        sp = self.sprite()
        ya, yb = y0 + k * seg, y0 + (k + 1) * seg
        sp.line([(x0, ya), (x0, yb - 1)], lv - 1, 'willow')
        for j in range(2):
            yy = ya + 1 + j * 3.5
            side = 1 if (k * 2 + j) % 2 == 0 else -1
            ang = math.pi / 2 + side * (0.45 + r.uniform(-0.1, 0.1))
            self.leaf_at(sp, x0 + side * 0.5, yy, ang, 'blade', 6, 2.4, lv + (side < 0), 'willow')
        self.piece('s%d_%d' % (chain, k), [sp], z, 'seg', parent=parent, chain=chain, link=k + 1, links=n, amp=2.6,
                   stiff=0.8, cx=x0, cy=ya, params=dict(chain_x=x0, lift=-1, arm=ln, curve=1.2, norim=True))


Builder.strand = _strand


def conifer(seed=1, size=1.0, tiers=6):
    """Stacked tiers of needle sprays (chevrons with a lit upper-left), each tier a rigid piece; tips sway most."""
    s = size
    W, H = int(round(62 * s)), int(round(88 * s))
    bx, by = W // 2, H - 5
    b = Builder(W, H, (bx, by), 'tree', seed)
    r = b.r
    b.crown = (bx, by - 44 * s, 26 * s, 40 * s)
    b.rig.extra['crop_y'] = int(by - 60 * s)
    sh = b.sprite()
    sh.shadow(bx + 2, by + 1, 20 * s, 4 * s)
    b.piece('shadow', [sh], Z_SHADOW)
    tr = b.sprite()
    b.trunk(tr, bx, by, by - 70 * s, 6 * s, 3, roots=2)
    b.piece('trunk', [tr], Z_TRUNK, params=dict(norim=True))
    top = by - 82 * s
    base_y = by - 10 * s
    for t in range(tiers):
        f = t / (tiers - 1)  # 0 bottom .. 1 top
        yb = base_y - (base_y - top - 10 * s) * f ** 0.95
        hw = (26 - 18 * f) * s
        th = (15 - 5 * f) * s
        sp = b.sprite()
        yt = yb - th
        mass = sp.poly([(bx, yt), (bx - hw * 0.8, yb - 2), (bx + hw * 0.8, yb - 2)])
        sp.put(mass, 1, 'pine')
        # sprays: needle-clump glyphs fanning out and down from the trunk, painted from the back row to the front
        sprays = []
        nper = max(2, int(hw / 5))
        for side in (-1, 1):
            for j2 in range(nper):
                u = (j2 + 1) / nper
                x0 = bx + side * hw * (u - 0.45) * 0.9
                y0 = yt + th * (0.25 + 0.5 * u) + r.uniform(-1, 1)
                ang = math.pi / 2 - side * (1.15 - 0.35 * u) + r.uniform(-0.12, 0.12)
                sprays.append((y0, x0, ang, side, u))
        sprays.append((yt + 2, bx, -math.pi / 2, 0, 0))
        sprays.sort()
        for y0, x0, ang, side, u in sprays:
            lv = 3 + (side < 0) + (u < 0.5 and side <= 0)
            ln = (7 + 5 * u) * s ** 0.4
            b.leaf_at(sp, x0, y0, ang, 'blade', ln, 3.6, min(lv, 4), 'pine')
        b.piece('tier%d' % t, [sp], Z_FRONT + t, 'cluster', amp=0.4 + 1.0 * f, stiff=1.3, cx=bx, cy=yb,
                params=dict(limb=0, limb_x=bx, limb_amp=0.3 + 0.6 * f, dip=0, norim=t < tiers - 1))
    return b.finish()


def _shrub(seed, size, shape, ln, wd, ramp, lay, flowers=None, flower_p=0.0, flower_ramp='blossom', flower_lv=1,
           fall_n=1, W0=52, H0=38):
    s = size
    W, H = int(round(W0 * s)), int(round(H0 * s))
    bx, by = W // 2, H - 4
    b = Builder(W, H, (bx, by), 'shrub', seed)
    r = b.r
    crx, cry = W * 0.42, H * 0.38
    b.crown = (bx, by - cry, crx, cry)
    b.rig.extra['crop_y'] = 2
    sh = b.sprite()
    sh.shadow(bx + 2, by, crx * 1.1, 4 * s)
    st = b.sprite()
    for k in range(4):
        st.line([(bx + r.uniform(-4, 4), by), (bx + r.uniform(-12, 12) * s, by - cry)], 2, 'bark')
    b.piece('shadow', [sh], Z_SHADOW)
    b.piece('stems', [st], Z_BACK - 1, params=dict(norim=True))
    for k, (fx, fy, rr) in enumerate(lay):
        x, y = bx + fx * crx, by - cry + fy * cry
        hi = fy < -0.2
        fl = flowers if (flowers and (fy < 0.3)) else None
        b.cluster('c%d' % k, x, y, rr * s, rr * 0.8 * s, shape, ln, wd, 3 + hi - (fy > 0.4), ramp,
                  Z_FRONT + k if fy > -0.6 else Z_MID, amp=1.0, stiff=1.2, limb=k % 2, limb_x=bx, limb_amp=0.8,
                  edge=1, twig=False, flowers=fl, flower_p=flower_p, flower_ramp=flower_ramp, flower_lv=flower_lv,
                  dip=0)
    for k in range(fall_n):
        b.faller('fall%d' % k, bx + r.uniform(-0.5, 0.5) * crx, by - cry, by - r.uniform(0, 2), 4.5 + 3 * k, shape,
                 ln - 1, wd, 4, ramp)
    return b.finish()


SHRUB = [(-0.62, 0.35, 11), (0.6, 0.38, 11), (-0.3, -0.25, 12), (0.3, -0.3, 12), (0.0, 0.42, 11), (0.0, -0.55, 10)]


def bush(seed=1, size=1.0):
    return _shrub(seed, size, 'round', 6, 4.2, 'leaf', SHRUB)


def holly(seed=1, size=1.0):
    return _shrub(seed, size, 'holly', 7, 4.6, 'holly', SHRUB, flowers=['berry'], flower_p=0.18, flower_ramp='berry',
                  flower_lv=0, fall_n=0)


def hydrangea(seed=1, size=1.0):
    return _shrub(seed, size, 'broad', 7, 5.5, 'leaf', SHRUB, flowers=['hydra'], flower_p=0.7,
                  flower_ramp='flower', flower_lv=0, fall_n=0)


def _chain_curve(b, chain, pts, seg_px, paint, z, amp, parent=-1, lift=1, stiff=1.0, curve=1.4):
    """Cut a polyline into rigid links of about seg_px; paint(sprite, k, n, sub_points) draws link k."""
    d = [0.0]
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        d.append(d[-1] + math.hypot(x1 - x0, y1 - y0))
    total = d[-1]
    n = max(2, int(round(total / seg_px)))
    ids = []
    for k in range(n):
        a, c = total * k / n, total * (k + 1) / n
        sub = [p for p, dd in zip(pts, d) if a - 1e-6 <= dd <= c + 1e-6]
        sub = [_at(pts, d, a)] + sub + [_at(pts, d, c)]
        sp = b.sprite()
        paint(sp, k, n, sub)
        if (sp.lvl >= 0).any():
            ids.append(b.piece('ch%d_%d' % (chain, k), [sp], z, 'seg', parent=parent, chain=chain, link=k + 1, links=n,
                               amp=amp, stiff=stiff, cx=pts[0][0], cy=pts[0][1],
                               params=dict(chain_x=pts[0][0], lift=lift, arm=total, curve=curve, norim=True)))
    return ids


def _at(pts, d, a):
    for (p0, p1), d0, d1 in zip(zip(pts[:-1], pts[1:]), d[:-1], d[1:]):
        if d0 <= a <= d1:
            t = (a - d0) / max(1e-6, d1 - d0)
            return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)
    return pts[-1]


def arc(x0, y0, ang, ln, bend, n=12):
    pts, x, y = [], x0, y0
    for k in range(n + 1):
        pts.append((x, y))
        a = ang + bend * k / n
        x, y = x + math.cos(a) * ln / n, y + math.sin(a) * ln / n
    return pts


def fern(seed=1, size=1.0):
    """Fronds as chains: each link is a rachis piece with a pair of leaflets; back fronds darker."""
    s = size
    W, H = int(round(58 * s)), int(round(38 * s))
    bx, by = W // 2, H - 4
    b = Builder(W, H, (bx, by), 'ground', seed)
    r = b.r
    b.crown = (bx, by - 12, 24, 14)
    b.rig.extra['crop_y'] = 2
    sh = b.sprite()
    sh.shadow(bx + 1, by, 20 * s, 3.5 * s)
    b.piece('shadow', [sh], Z_SHADOW)
    angs = [-2.35, -0.8, -2.0, -1.15, -1.6]
    for k, a0 in enumerate(angs):
        back = k < 2
        ln = (24 - 4 * abs(a0 + 1.57) + r.uniform(-1, 1.5)) * s
        bend = 1.1 if a0 > -1.57 else -1.1
        pts = arc(bx + r.uniform(-1.5, 1.5), by - 1, a0 + r.uniform(-0.08, 0.08), ln, bend)
        lv = 3

        def paint(sp, j, n, sub, lv=lv, bend=bend, back=back):
            sp.line(sub, lv - 1, 'fern')
            (xa, ya), (xb, yb) = sub[0], sub[-1]
            ang = math.atan2(yb - ya, xb - xa)
            mx, my = (xa + xb) / 2, (ya + yb) / 2
            for q in (0.25, 0.75):
                px, py = xa + (xb - xa) * q, ya + (yb - ya) * q
                ll = 4.5 * (1 - 0.7 * (j + q) / n) + 1
                for side in (-1, 1):
                    la = ang + side * 0.95
                    up_side = math.sin(la) < math.sin(ang)
                    ex, ey = px + math.cos(la) * ll, py + math.sin(la) * ll
                    sp.line([(px, py), (ex, ey)], (lv + 1 if up_side else lv - 1) - back, 'fern')

        _chain_curve(b, k, pts, 3.6 * s, paint, Z_BACK + k if back else Z_FRONT + k, amp=2.8, lift=1, stiff=0.9)
    return b.finish()


def _grass(seed, size, n, hmin, hmax, heads=None, W0=26, H0=28, ramp='grass'):
    s = size
    W, H = int(round(W0 * s)), int(round(H0 * s))
    bx, by = W // 2, H - 3
    b = Builder(W, H, (bx, by), 'ground', seed)
    r = b.r
    b.crown = (bx, by - hmax * 0.5, W / 2, hmax / 2)
    b.rig.extra['crop_y'] = 0
    sh = b.sprite()
    sh.shadow(bx, by, W * 0.38, 2.5)
    b.piece('shadow', [sh], Z_SHADOW)
    for k in range(n):
        u = (k + 0.5) / n - 0.5
        x0 = bx + u * W * 0.5 + r.uniform(-1, 1)
        ht = r.uniform(hmin, hmax) * s * (1 - 0.35 * abs(u))
        lean = u * 1.1 + r.uniform(-0.2, 0.2)
        pts = arc(x0, by, -math.pi / 2 + lean * 0.4, ht, lean * 0.6, 8)
        lv = 3 + (k % 3 == 0) - (k % 4 == 1)
        head = heads[k % len(heads)] if heads and k % 2 == 0 else None

        def paint(sp, j, nn, sub, lv=lv, head=head):
            w = 2 if j < nn - 1 else 1
            sp.line(sub, lv, ramp, width=w)
            if w == 2:
                # dark right edge so neighbouring blades separate
                m = (sp.lvl >= 0) & np.hstack([sp.lvl[:, 1:] < 0, np.ones((sp.h, 1), bool)])
                sp.put(m, lv - 2, ramp)
            if j == nn - 1 and head:
                hx, hy = sub[-1]
                if head == 'seed':
                    sp.put(np.s_[int(hy) - 3:int(hy) + 1, int(hx)], 4, 'stem')
                    sp.put(np.s_[int(hy) - 2:int(hy), int(hx) + 1], 2, 'stem')
                elif head == 'cattail':
                    x, y = int(hx), int(hy)
                    sp.put(np.s_[y - 7:y - 5, x], 3, 'stem')
                    sp.put(np.s_[y - 5:y + 1, x - 1], 4, 'bark')
                    sp.put(np.s_[y - 5:y + 1, x], 2, 'bark')
                    sp.put(np.s_[y - 5, x - 1:x + 1], 5, 'bark')
                else:
                    stp, (fx, fy) = L.flower('floret', 4, head)
                    sp.blit(stp, int(hx) - fx, int(hy) - fy - 1)

        _chain_curve(b, k, pts, 4.0, paint, Z_FRONT + (k % 3) * 2 + (k % 2), amp=2.2 if ht > 12 else 1.6, lift=1,
                     stiff=1.1, curve=1.6)
    return b.finish()


def tuft(seed=1, size=1.0):
    return _grass(seed, size, 8, 8, 14)


def tallgrass(seed=1, size=1.0):
    return _grass(seed, size, 9, 13, 22, heads=['seed'], W0=30, H0=30)


def meadow(seed=1, size=1.0):
    return _grass(seed, size, 8, 7, 13, heads=['flower', 'petal', 'flower'], W0=28, H0=24)


def reed(seed=1, size=1.0):
    """Cattail clump for pond and stream banks: tall, nearly upright blades, every other one with a brown head."""
    return _grass(seed, size, 10, 16, 28, heads=['cattail'], W0=24, H0=40)


def glowflora(seed=1, size=1.0):
    """Glowing caps (stiff, still) and two moonbells on stalk chains; emissive on caps and bells."""
    s = size
    W, H = int(round(44 * s)), int(round(32 * s))
    bx, by = W // 2, H - 4
    b = Builder(W, H, (bx, by), 'ground', seed)
    r = b.r
    b.crown = (bx, by - 10, 18, 10)
    b.rig.extra['crop_y'] = 2
    sh = b.sprite()
    sh.shadow(bx, by, 17 * s, 3)
    b.piece('shadow', [sh], Z_SHADOW)
    caps = b.sprite()
    for k, (dx, ht, rw) in enumerate([(-7, 7, 5), (3, 10, 6), (10, 5, 3.5), (-13, 4, 3)]):
        x, y = bx + dx, by - ht * s
        caps.line([(x, by), (x, y)], 4, 'stem', width=2)
        for yy in range(int(-rw * 0.7), 1):
            for xx in range(int(-rw), int(rw) + 1):
                if (xx / rw) ** 2 + (yy / (rw * 0.7)) ** 2 <= 1:
                    lv = 5 if xx < 0 and yy < -1 else (4 if yy < 0 else 2)
                    e = np.array([0.35, 0.95, 0.85]) * (0.6 + 0.1 * lv)
                    caps.put(np.s_[int(y) + yy, int(x) + xx], lv, 'cap', emi=e)
        caps.put(np.s_[int(y) + 1, int(x - rw + 1):int(x + rw)], 1, 'cap')
    b.piece('caps', [caps], Z_FRONT)
    for k, (dx, ht) in enumerate([(-3, 20), (8, 15)]):
        pts = arc(bx + dx, by, -math.pi / 2 + 0.1, ht * s, 0.7, 8)

        def paint(sp, j, n, sub):
            sp.line(sub, 3, 'stem')
            if j == n - 1:
                stp, (fx, fy) = L.flower('bell', 4, 'cap')
                hx, hy = sub[-1]
                x0, y0 = int(hx) - fx, int(hy) - fy + 2
                sp.blit(stp, x0, y0)
                m = np.zeros_like(sp.lvl, bool)
                m[y0:y0 + 4, x0:x0 + 4] = sp.lvl[y0:y0 + 4, x0:x0 + 4] >= 0
                sp.emi[m] = (0.5, 0.95, 1.0)

        _chain_curve(b, k, pts, 4.0, paint, Z_FRONT + 2 + k, amp=1.4, lift=1)
    return b.finish()


PRESETS = {'oak': oak, 'willow': willow, 'conifer': conifer, 'blossom': blossom, 'bush': bush, 'holly': holly,
           'hydrangea': hydrangea, 'fern': fern, 'tuft': tuft, 'tallgrass': tallgrass, 'meadow': meadow,
           'glowflora': glowflora, 'reed': reed}
