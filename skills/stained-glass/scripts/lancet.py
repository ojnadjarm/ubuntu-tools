"""Chartres-style lancet builders: border, mosaic ground, medallion frames, quarries, saddle bars (lists of Piece)."""
import math

import numpy as np

from stainedglass import Piece, circle, clip_poly, inside_convex, lancet, ring_segs, voronoi_cells, wobble


class Lancet:
    """A lancet opening x0..x1, springing line ys, sill yb; border width bw; medallion centres my (radius mr)."""

    def __init__(self, x0, x1, ys, yb, bw=7.0, mr=38.0, my=(), seed=1):
        self.x0, self.x1, self.ys, self.yb, self.bw, self.mr, self.my = x0, x1, ys, yb, bw, mr, list(my)
        self.seed = seed
        self.outline = lancet(x0, x1, ys, yb)
        self.inner = lancet(x0 + bw, x1 - bw, ys, yb - bw)
        self.cx = 0.5 * (x0 + x1)
        self.apex = ys - (x1 - x0) * math.sin(math.radians(60))

    def border(self, colours=("ruby", "blue"), pearl="white", step=6.0):
        """Outer fillet, a band of alternating blocks with pearls between them; follows the arch."""
        out = []
        o = self.outline
        # walk the outline (minus the sill) and cut the band into blocks of ~step length
        pts = np.asarray(o, float)
        seg = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
        L = seg[-1]
        k = int(L / step)
        cx = self.cx
        for i in range(k):
            s0, s1 = L * i / k, L * (i + 1) / k
            ss = np.linspace(s0, s1, 6)
            p = np.stack([np.interp(ss, seg, pts[:, 0]), np.interp(ss, seg, pts[:, 1])], 1)
            nrm = self._inward(p, cx)
            a = p + nrm * 0.9
            b = p + nrm * (self.bw - 1.1)
            out.append(Piece(np.vstack([a, b[::-1]]), colours[i % len(colours)], seed=self.seed * 1000 + i))
            # pearl at the joint
            q = p[0] + nrm[0] * (0.5 * self.bw)
            out.append(Piece(circle(q[0], q[1], 1.15, 14), pearl, seed=self.seed * 1000 + 500 + i))
        # thin white fillets on the inside of the band
        for i in range(k):
            s0, s1 = L * i / k, L * (i + 1) / k
            ss = np.linspace(s0, s1, 6)
            p = np.stack([np.interp(ss, seg, pts[:, 0]), np.interp(ss, seg, pts[:, 1])], 1)
            nrm = self._inward(p, cx)
            a = p + nrm * (self.bw - 1.1)
            b = p + nrm * self.bw
            out.append(Piece(np.vstack([a, b[::-1]]), "white", seed=self.seed * 1000 + 900 + i))
        # sill band
        y0, y1 = self.yb - self.bw, self.yb
        n = int((self.x1 - self.x0) / step)
        for i in range(n):
            xa = self.x0 + (self.x1 - self.x0) * i / n
            xb = self.x0 + (self.x1 - self.x0) * (i + 1) / n
            out.append(Piece([[xa, y0 + 1.1], [xb, y0 + 1.1], [xb, y1 - 0.9], [xa, y1 - 0.9]], colours[(i + 1) % 2],
                             seed=self.seed * 1000 + 700 + i))
        return out

    def _inward(self, p, cx):
        d = np.gradient(p, axis=0)
        n = np.stack([-d[:, 1], d[:, 0]], 1)
        n /= np.maximum(np.hypot(*n.T), 1e-9)[:, None]
        # inward = towards the axis / downwards in the arch
        ref = np.stack([np.full(len(p), cx), np.maximum(p[:, 1], self.ys) + 10], 1) - p
        sgn = np.sign((n * ref).sum(1))
        sgn[sgn == 0] = 1
        return n * sgn[:, None]

    def mosaic(self, a=("blue", "ruby"), node="gold", cell=11.0, light=1.0):
        """Chartres ground: a lattice of diamonds in two colours with small node pieces, clipped to the field."""
        out = []
        h = cell / 2
        x0, x1 = self.x0 + self.bw, self.x1 - self.bw
        ytop, ybot = self.apex, self.yb - self.bw
        clip = self.inner
        k = 0
        for j in range(int((ybot - ytop) / h) + 3):
            y = ytop + j * h
            for i in range(int((x1 - x0) / cell) + 3):
                x = self.cx + (i - (x1 - x0) / cell / 2 - 1) * cell + (h if j % 2 else 0)
                d = np.array([[x, y - h], [x + h, y], [x, y + h], [x - h, y]])
                c = clip_poly(d, clip) if not self._inside(d) else d
                if c is None:
                    continue
                col = a[(i + j) % 2] if (j % 4) in (1, 3) else a[0]
                out.append(Piece(c, col, light, seed=self.seed * 7000 + k))
                k += 1
        nodes = []
        for j in range(int((ybot - ytop) / h) + 3):
            y = ytop + j * h
            if j % 2:
                continue
            for i in range(int((x1 - x0) / cell) + 3):
                x = self.cx + (i - (x1 - x0) / cell / 2 - 1) * cell
                if self._inside(circle(x, y, 1.9, 4)):
                    nodes.append(Piece(circle(x, y, 1.6, 12), node, light, seed=self.seed * 9000 + k))
                    k += 1
        return out + nodes

    def _inside(self, poly):
        return inside_convex(poly, self.inner)

    def frame(self, cy, outer="ruby", pearl="white", pearls=40, light=1.0):
        """Medallion frame: a ruby band and a white pearl band around the scene field (radius mr)."""
        r = self.mr
        out = [Piece(p, outer, light, seed=int(cy) * 31 + i) for i, p in enumerate(ring_segs(self.cx, cy, r - 2.6, r, 12))]
        out += [Piece(p, "white", light, seed=int(cy) * 37 + i) for i, p in enumerate(ring_segs(self.cx, cy, r - 3.8, r - 2.6, 12))]
        for i in range(pearls):
            a = 2 * math.pi * i / pearls
            out.append(Piece(circle(self.cx + (r - 1.3) * math.cos(a), cy + (r - 1.3) * math.sin(a), 0.85, 10), pearl, light,
                             seed=int(cy) * 41 + i))
        return out

    def field(self, cy):
        """The scene disc inside the frame."""
        return circle(self.cx, cy, self.mr - 3.8, 120)

    def bars(self, iron, every=None, w=1.3):
        """Saddle bars across the opening, interrupted around medallions by the armature rings."""
        for cy in self.my:
            iron.arc(self.cx, cy, self.mr + 0.3, w)
        ys = []
        for a, b in zip(self.my[:-1], self.my[1:]):
            ys.append(0.5 * (a + b))
        for y in ys:
            iron.line([(self.x0 + 0.5, y), (self.x1 - 0.5, y)], w)
        for cy in self.my:
            iron.line([(self.x0 + 0.5, cy), (self.cx - self.mr - 0.3, cy)], w)
            iron.line([(self.cx + self.mr + 0.3, cy), (self.x1 - 0.5, cy)], w)


def ground(clip, size, colours, rng, light=1.0, seed=0, wob=0.0):
    """A ground cut into roughly equal pieces (Voronoi), clipped to a convex clip polygon."""
    lo, hi = clip.min(0), clip.max(0)
    out = []
    for i, c in enumerate(voronoi_cells(lo[0], lo[1], hi[0], hi[1], size, rng)):
        q = clip_poly(c, clip)
        if q is None:
            continue
        col = colours[i % len(colours)] if isinstance(colours, (list, tuple)) else colours
        out.append(Piece(wobble(q, wob, seed + i) if wob else q, col, light, seed=seed + i))
    return out


def quarries(clip, d, glass="clear", light=1.0, seed=0, ang=math.pi / 4):
    """Plain glazing: diamond quarries of diagonal d clipped to a convex polygon."""
    lo, hi = clip.min(0), clip.max(0)
    out = []
    h = d / 2
    k = 0
    for j in range(int((hi[1] - lo[1]) / h) + 3):
        y = lo[1] + (j - 1) * h
        for i in range(int((hi[0] - lo[0]) / d) + 3):
            x = lo[0] + (i - 1) * d + (h if j % 2 else 0)
            q = clip_poly(np.array([[x, y - h], [x + h * 0.78, y], [x, y + h], [x - h * 0.78, y]]), clip)
            if q is not None:
                out.append(Piece(q, glass, light, seed=seed + k))
                k += 1
    return out
