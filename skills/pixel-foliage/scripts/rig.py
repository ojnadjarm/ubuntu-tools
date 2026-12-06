#!/usr/bin/env python3
"""Rig data model: Pose (one painted pixel sprite), Piece (poses + motion role), Rig (pieces of one plant), Sprite painter."""
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw

import palette as P

SHADOW = -2  # ramp id of the semi-transparent contact shadow
LIGHT = np.array([-0.6, -0.8])  # screen-space direction towards the sun (up-left)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32


@dataclass
class Pose:
    """A cropped pixel sprite: level (-1 empty), ramp id, normal xyz, emissive rgb, night rim mask; (x, y) = top-left at rest."""
    lvl: np.ndarray
    rid: np.ndarray
    nrm: np.ndarray
    emi: np.ndarray
    rim: np.ndarray
    x: int
    y: int

    @property
    def mask(self):
        return self.lvl >= 0


@dataclass
class Piece:
    """One rigid part. role: static | cluster | leaf | seg | fall; parent = index of the piece it hangs from."""
    name: str
    poses: list
    z: int
    role: str = 'static'
    parent: int = -1
    amp: float = 1.0
    stiff: float = 1.0
    chain: int = -1
    link: int = 0
    links: int = 1
    cx: float = 0.0
    cy: float = 0.0
    params: dict = field(default_factory=dict)


@dataclass
class Rig:
    w: int
    h: int
    pivot: tuple
    kind: str
    pieces: list = field(default_factory=list)
    extra: dict = field(default_factory=dict)

    def add(self, piece):
        self.pieces.append(piece)
        return len(self.pieces) - 1


class Sprite:
    """Full-canvas paint buffer for one piece; pose() crops it."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.lvl = np.full((h, w), -1, np.int16)
        self.rid = np.zeros((h, w), np.int16)
        self.nrm = np.zeros((h, w, 3), np.float32)
        self.nrm[..., 2] = 1
        self.emi = np.zeros((h, w, 3), np.float32)

    def put(self, m, lvl, ramp, nrm=(0, 0, 1), emi=None):
        """Set pixels of mask m to a level (scalar or array) on a ramp."""
        lv = lvl[m] if isinstance(lvl, np.ndarray) else lvl
        self.lvl[m] = np.clip(lv, 0, P.LEVELS - 1)
        self.rid[m] = SHADOW if ramp == SHADOW else P.RID[ramp]
        self.nrm[m] = nrm
        if emi is not None:
            self.emi[m] = emi

    def blit(self, s, x, y):
        """Stamp a small (lvl, rid, nrm, emi) stamp with its top-left at (x, y); empty stamp pixels are skipped."""
        lvl, rid, nrm, emi = s
        h, w = lvl.shape
        x0, y0, x1, y1 = max(0, x), max(0, y), min(self.w, x + w), min(self.h, y + h)
        if x0 >= x1 or y0 >= y1:
            return
        sl = (slice(y0 - y, y1 - y), slice(x0 - x, x1 - x))
        m = lvl[sl] >= 0
        d = (slice(y0, y1), slice(x0, x1))
        self.lvl[d][m] = lvl[sl][m]
        self.rid[d][m] = rid[sl][m]
        self.nrm[d][m] = nrm[sl][m]
        self.emi[d][m] = emi[sl][m]

    def line(self, pts, lvl, ramp, width=1, nrm=(0, 0, 1)):
        im = Image.new('L', (self.w, self.h), 0)
        ImageDraw.Draw(im).line([tuple(map(float, p)) for p in pts], fill=255, width=width)
        m = np.array(im) > 127
        self.put(m, lvl, ramp, nrm)
        return m

    def poly(self, pts):
        im = Image.new('L', (self.w, self.h), 0)
        ImageDraw.Draw(im).polygon([tuple(map(float, p)) for p in pts], fill=255)
        return np.array(im) > 127

    def shadow(self, cx, cy, rx, ry, core=0.55):
        """Dithered two-step contact shadow (level 1 = dense core, 0 = soft ring) under what is already painted."""
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
        b = BAYER[yy % 4, xx % 4]
        outer = (d < 1) & ((d < 0.8) | (b > (d - 0.8) / 0.2)) & (self.lvl < 0)
        inner = (d < core) & ((d < core * 0.75) | (b > (d - core * 0.75) / (core * 0.25))) & (self.lvl < 0)
        self.put(outer & ~inner, 0, SHADOW)
        self.put(inner, 1, SHADOW)

    def pose(self):
        m = self.lvl >= 0
        if not m.any():
            return None
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sl = (slice(y0, y1), slice(x0, x1))
        return Pose(self.lvl[sl].copy(), self.rid[sl].copy(), self.nrm[sl].copy(), self.emi[sl].copy(),
                    np.zeros((y1 - y0, x1 - x0), bool), int(x0), int(y0))


def dilate(m, r):
    out = m.copy()
    h, w = m.shape
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] |= \
                    m[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


def erode(m, r):
    return ~dilate(~m, r)


def rest_alpha(rig):
    """Opaque mask of the rest pose (pose 0 of every non-fall piece; shadows excluded)."""
    a = np.zeros((rig.h, rig.w), bool)
    for p in rig.pieces:
        if p.role == 'fall' or not p.poses:
            continue
        q = p.poses[0]
        m = q.mask & (q.rid != SHADOW)
        a[q.y:q.y + m.shape[0], q.x:q.x + m.shape[1]] |= m
    return a


def bake_rim(rig):
    """Night moon rim: piece pixels on the up/left silhouette of the whole plant at rest (thin parts skipped)."""
    a = rest_alpha(rig)
    c = erode(dilate(a, 2), 2)
    up = np.zeros_like(c)
    up[1:] = c[:-1]
    left = np.zeros_like(c)
    left[:, 1:] = c[:, :-1]
    edge = a & ~(up & left)
    ys = np.nonzero(a.any(1))[0]
    if len(ys):
        edge[int(ys[0] + (ys[-1] - ys[0]) * rig.extra.get('rim_to', 0.55)):] = False
    for p in rig.pieces:
        if p.params.get('norim'):
            continue
        for q in p.poses:
            h, w = q.lvl.shape
            if p.role == 'fall':
                continue
            e = edge[q.y:q.y + h, q.x:q.x + w]
            q.rim = q.mask & (q.rid != SHADOW) & e[:h, :w]
