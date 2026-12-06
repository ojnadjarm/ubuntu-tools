#!/usr/bin/env python3
"""pixel-foliage core: a tone-level canvas, leaf-glyph stamping, strokes, cleanup, selective outline, export (albedo, normal, sway, motion, undersides)."""
import json
import os

import numpy as np
from PIL import Image, ImageDraw

import palette as P

KEY = np.array([-0.55, -0.62, 0.56])  # light from upper-left-front; screen y points down
KEY = KEY / np.linalg.norm(KEY)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32


def rng(seed):
    return np.random.default_rng(seed)


def shift(m, dy, dx, fill=False):
    """Array moved by (dy, dx) (out[y, x] = m[y - dy, x - dx]) with constant fill."""
    out = np.full_like(m, fill)
    h, w = m.shape[:2]
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = m[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


def line_mask(w, h, pts, width=1):
    im = Image.new('L', (w, h), 0)
    ImageDraw.Draw(im).line([tuple(map(float, p)) for p in pts], fill=255, width=width)
    return np.array(im) > 127


def poly_mask(w, h, pts):
    im = Image.new('L', (w, h), 0)
    ImageDraw.Draw(im).polygon([tuple(map(float, p)) for p in pts], fill=255)
    return np.array(im) > 127


class Canvas:
    """Tone levels per pixel on one of the palette ramps, plus height, emissive, sway weight/phase, rim and ground shade."""

    def __init__(self, w, h, seed):
        self.w, self.h, self.r = int(w), int(h), rng(seed)
        self.lvl = np.full((self.h, self.w), -1, np.int16)
        self.rid = np.zeros((self.h, self.w), np.int16)
        self.hgt = np.zeros((self.h, self.w), np.float32)
        self.emi = np.zeros((self.h, self.w, 3), np.float32)
        self.sway = np.zeros((self.h, self.w), np.float32)
        self.phase = np.zeros((self.h, self.w), np.float32)
        self.thin = np.zeros((self.h, self.w), bool)
        self.shade = np.zeros((self.h, self.w), np.float32)
        self.norim = np.zeros((self.h, self.w), bool)
        self.flex = np.zeros((self.h, self.w), np.float32)
        self.flut = np.zeros((self.h, self.w), np.float32)
        self.lrand = np.zeros((self.h, self.w), np.float32)
        self.flip = np.zeros((self.h, self.w), bool)
        self.detail = np.zeros((self.h, self.w), bool)
        self.yy, self.xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)

    @property
    def alpha(self):
        return self.lvl >= 0

    def put(self, m, ramp, lvl, hgt=0.0, sway=0.0, phase=0.0, thin=False, flex=None, flut=0.0, lr=None):
        """Write a region: ramp name, level (scalar or array), height, sway weight and phase; motion: flex (branch bend,
        default = sway), flut (leaf flutter), lr (per-leaf random, default = phase)."""
        val = lambda v: v[m] if isinstance(v, np.ndarray) else v
        self.lvl[m] = np.clip(val(lvl), 0, P.LEVELS - 1)
        self.rid[m] = P.RID[ramp]
        self.hgt[m] = val(hgt)
        self.sway[m] = val(sway)
        self.phase[m] = val(phase)
        self.thin[m] = thin
        self.flex[m] = val(sway if flex is None else flex)
        self.flut[m] = val(flut)
        self.lrand[m] = val(phase if lr is None else lr)
        self.flip[m] = False
        self.detail[m] = False

    def leaf(self, m, lv, cx, cy, ramp, hgt=2.0, sway=0.0, phase=0.0, flex=0.0, flut=0.0, flip=False, over=False, thin=False):
        """Stamp one leaf glyph (mask + levels) centred on (cx, cy); the whole leaf shares one flutter random and flip;
        over=True paints only on pixels already opaque (cast shadows); hgt may be a function (yy, xx) -> height."""
        gh, gw = m.shape
        y0, x0 = cy - gh // 2, cx - gw // 2
        sy0, sx0 = max(0, -y0), max(0, -x0)
        sy1, sx1 = min(gh, self.h - y0), min(gw, self.w - x0)
        if sy0 >= sy1 or sx0 >= sx1:
            return
        sl = (slice(y0 + sy0, y0 + sy1), slice(x0 + sx0, x0 + sx1))
        mm = m[sy0:sy1, sx0:sx1]
        if over:
            mm = mm & (self.lvl[sl] >= 0)
        self.lvl[sl][mm] = lv[sy0:sy1, sx0:sx1][mm]
        self.rid[sl][mm] = P.RID[ramp]
        if callable(hgt):
            yy, xx = np.mgrid[y0 + sy0:y0 + sy1, x0 + sx0:x0 + sx1]
            self.hgt[sl][mm] = hgt(yy, xx)[mm] + 0.6
        else:
            self.hgt[sl][mm] = hgt + 0.6
        self.sway[sl][mm] = sway
        self.phase[sl][mm] = phase
        self.thin[sl][mm] = thin
        self.flex[sl][mm] = flex
        self.flut[sl][mm] = flut
        self.lrand[sl][mm] = self.r.random()
        self.flip[sl][mm] = flip
        self.detail[sl][mm] = True

    def ellipse(self, cx, cy, rx, ry):
        return ((self.xx - cx) / rx) ** 2 + ((self.yy - cy) / ry) ** 2 <= 1.0

    def contact_shadow(self, cx, cy, rx, ry, core=0.55):
        """Dithered two-step ground shadow (dense core under the trunk, soft ring) below everything already painted."""
        d = np.sqrt(((self.xx - cx) / rx) ** 2 + ((self.yy - cy) / ry) ** 2)
        b = BAYER[self.yy.astype(int) % 4, self.xx.astype(int) % 4]
        outer = (d < 1) & ((d < 0.8) | (b > (d - 0.8) / 0.2))
        inner = (d < core) & ((d < core * 0.75) | (b > (d - core * 0.75) / (core * 0.25)))
        self.shade = np.maximum(self.shade, np.where(inner, 1.0, np.where(outer, 0.55, 0.0)))

    def stroke(self, pts, ramp, lvls, sway=None, phase=0.0, hgt=2.0, width=1, thin=None, flut=0.0, lr=None):
        """Polyline segment by segment; lvls per segment (or one int); sway grows along it unless given."""
        for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
            m = line_mask(self.w, self.h, [a, b], width)
            f = (i + 1) / (len(pts) - 1)
            lv = lvls[i] if hasattr(lvls, '__len__') else lvls
            sw = f if sway is None else (sway(f) if callable(sway) else sway)
            self.put(m, ramp, int(round(lv)), hgt=hgt, sway=sw, phase=phase, thin=(width == 1) if thin is None else thin,
                     flut=flut, lr=lr)

    def clean(self, passes=2):
        """Kill noise: a pixel whose level matches none of its 4 neighbours takes the most common neighbour level;
        lone pixels with <= 1 opaque neighbour drop (thin strokes keep theirs)."""
        for _ in range(passes):
            a = self.alpha
            nbs = [shift(self.lvl, dy, dx, -1) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            same = sum((n == self.lvl).astype(int) for n in nbs)
            opaque = sum((n >= 0).astype(int) for n in nbs)
            st = np.stack(nbs)
            best = np.full(self.lvl.shape, -1, np.int16)
            cnt = np.zeros(self.lvl.shape, int)
            for n in nbs:
                c = (st == n[None]).sum(0) * (n >= 0)
                better = c > cnt
                best[better], cnt[better] = n[better], c[better]
            fix = a & (same == 0) & (cnt >= 2) & ~self.thin & ~self.detail
            self.lvl[fix] = best[fix]
            lone = a & (opaque <= 1) & ~self.thin & ~self.detail
            self.lvl[lone] = -1
            n8 = opaque + sum((shift(self.lvl, dy, dx, -1) >= 0).astype(int) for dy, dx in ((1, 1), (1, -1), (-1, 1), (-1, -1)))
            self.lvl[a & (n8 == 0) & ~self.thin] = -1
            hole = ~a & (opaque == 4)
            self.lvl[hole] = best[hole]
            self.rid[hole] = shift(self.rid, -1, 0)[hole]

    def finish(self, outline=True, rim_keep=0.75):
        """Selective outline: level 0 on the shadow-side (down/right) silhouette; rim mask on the lit (up/left) edge."""
        self.clean()
        a = self.alpha
        if outline:
            dn = a & (~shift(a, -1, 0) | ~shift(a, 0, -1)) & ~self.thin
            self.lvl[dn] = 0
        up = a & (~shift(a, 1, 0) | ~shift(a, 0, 1)) & (self.lvl >= 2) & ~self.norim & ~self.thin
        keep = rng(int(self.r.integers(1 << 30))).random(a.shape) < rim_keep
        nb = shift(up, 0, 1) | shift(up, 0, -1) | shift(up, 1, 0) | shift(up, -1, 0)
        self.rim = up & (keep | nb) & (nb | shift(up, 1, 1) | shift(up, 1, -1))
        return self

    # ---- output -------------------------------------------------------------------------------------------
    def rgba(self, theme):
        """Albedo RGBA for 'day' or 'night': palette lookup, rim (night moon rim, day sun-lit edge), ground shade."""
        a = self.alpha
        lv = self.lvl.astype(int).copy()
        if theme == 'day':
            lv[self.rim] = np.minimum(lv[self.rim] + 1, P.LEVELS - 2)
        out = np.zeros((self.h, self.w, 4), np.uint8)
        out[..., :3] = P.rgb(theme, self.rid, lv)
        out[..., 3] = a * 255
        if theme == 'night':
            out[self.rim, :3] = P.hex_rgb(P.RIM['night'])
        s = (~a) & (self.shade > 0)
        sc = P.SHADOW[theme]
        out[s, :3] = sc[:3]
        out[s, 3] = (self.shade[s] * sc[3]).astype(np.uint8)
        return out

    def normal_rgba(self, strength=0.9):
        """OpenGL (y-up) normal map from the height field; flat outside alpha."""
        hp = np.pad(self.hgt * self.alpha, 1, mode='edge')
        dx = (hp[1:-1, 2:] - hp[1:-1, :-2]) * 0.5 * strength
        dy = (hp[2:, 1:-1] - hp[:-2, 1:-1]) * 0.5 * strength
        n = np.dstack([-dx, dy, np.ones_like(dx)])
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        out = ((n * 0.5 + 0.5) * 255).astype(np.uint8)
        return np.dstack([out, (self.alpha * 255).astype(np.uint8)])

    def sway_rgba(self):
        """R = sway weight / 2, G = phase, B = rim, A = 1; weights grown 2 px into the transparent margin (never into
        still opaque parts such as the trunk) so shifted pixels sample a weight."""
        wt, ph = np.clip(self.sway * self.alpha / 2, 0, 1), self.phase * self.alpha
        for _ in range(2):
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                sw, sp = shift(wt, dy, dx, 0.0), shift(ph, dy, dx, 0.0)
                grow = (wt == 0) & (sw > 0) & ~self.alpha
                wt, ph = np.where(grow, sw, wt), np.where(grow, sp, ph)
        return (np.dstack([wt, ph, self.rim.astype(float), np.ones_like(wt)]) * 255).astype(np.uint8)

    def motion_rgba(self):
        """Motion map (T713): R = branch flex / 2, G = leaf flutter, B = per-leaf random, A = 1; grown 2 px like _w."""
        a = self.alpha
        ch = [np.clip(self.flex * a / 2, 0, 1), np.clip(self.flut * a, 0, 1), self.lrand * a]
        for _ in range(2):
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                sh = [shift(c, dy, dx, 0.0) for c in ch]
                grow = (ch[0] == 0) & (sh[0] > 0) & ~self.alpha
                ch = [np.where(grow, b, c) for c, b in zip(ch, sh)]
        return (np.dstack(ch + [np.ones_like(ch[0])]) * 255).astype(np.uint8)

    def under_rgba(self, theme):
        """Underside albedo for leaves a gust can flip: same level on the paler 'under' ramp for green leaves, one level
        up otherwise (petals)."""
        m = self.flip & self.alpha & (self.lvl >= 1)
        green = np.isin(self.rid, [P.RID[k] for k in P.UNDER_FROM])
        rid = np.where(green, P.RID['under'], self.rid)
        out = np.zeros((self.h, self.w, 4), np.uint8)
        out[..., :3] = P.rgb(theme, rid, np.where(green, self.lvl, np.minimum(self.lvl.astype(int) + 1, P.LEVELS - 1)))
        out[..., 3] = m * 255
        return out

    def save(self, prefix, pivot, extra=None):
        """Write <prefix>.png (day), _night.png, _n.png, _e.png (if any glow), _w.png, _m.png (motion), _u.png and
        _night_u.png (leaf undersides, if any leaf flips) and <prefix>.json."""
        base = os.path.basename(prefix)
        Image.fromarray(self.rgba('day'), 'RGBA').save(prefix + '.png')
        Image.fromarray(self.rgba('night'), 'RGBA').save(prefix + '_night.png')
        Image.fromarray(self.normal_rgba(), 'RGBA').save(prefix + '_n.png')
        files = {'day': base + '.png', 'night': base + '_night.png', 'normal': base + '_n.png', 'sway': base + '_w.png'}
        Image.fromarray(self.sway_rgba(), 'RGBA').save(prefix + '_w.png')
        Image.fromarray(self.motion_rgba(), 'RGBA').save(prefix + '_m.png')
        files['motion'] = base + '_m.png'
        if self.flip.any():
            for th, suf in (('day', '_u.png'), ('night', '_night_u.png')):
                Image.fromarray(self.under_rgba(th), 'RGBA').save(prefix + suf)
            files['under'], files['under_night'] = base + '_u.png', base + '_night_u.png'
        if self.emi.max() > 0:
            e = np.clip(self.emi, 0, 255)
            Image.fromarray(np.dstack([e, e.max(-1)]).astype(np.uint8), 'RGBA').save(prefix + '_e.png')
            files['emissive'] = base + '_e.png'
        meta = {'size': [self.w, self.h], 'pivot': [int(pivot[0]), int(pivot[1])], 'files': files}
        meta.update(extra or {})
        with open(prefix + '.json', 'w') as f:
            json.dump(meta, f, indent=1)
        return meta
