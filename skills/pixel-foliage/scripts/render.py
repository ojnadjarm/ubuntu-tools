#!/usr/bin/env python3
"""Compositor: blit each piece's pose at its whole-pixel offset in z order; palette lookup for day/night, normal, emissive."""
from dataclasses import dataclass

import numpy as np

import palette as P
from rig import SHADOW


@dataclass
class Frame:
    lvl: np.ndarray
    rid: np.ndarray
    nrm: np.ndarray
    emi: np.ndarray
    rim: np.ndarray
    pid: np.ndarray


def order(rig):
    return sorted(range(len(rig.pieces)), key=lambda i: (rig.pieces[i].z, i))


def placed(rig, track, k, i):
    """(pose, x, y) of piece i at tick k, or None when hidden."""
    p = rig.pieces[i]
    pi = int(track.pose[k, i]) if track is not None else 0
    if pi < 0 or not p.poses:
        return None
    q = p.poses[min(pi, len(p.poses) - 1)]
    dx = int(track.dx[k, i]) if track is not None else 0
    dy = int(track.dy[k, i]) if track is not None else 0
    return q, q.x + dx, q.y + dy


def frame(rig, track, k):
    h, w = rig.h, rig.w
    f = Frame(np.full((h, w), -1, np.int16), np.zeros((h, w), np.int16), np.zeros((h, w, 3), np.float32),
              np.zeros((h, w, 3), np.float32), np.zeros((h, w), bool), np.full((h, w), -1, np.int32))
    f.nrm[..., 2] = 1
    for i in order(rig):
        pl = placed(rig, track, k, i)
        if pl is None:
            continue
        q, x, y = pl
        ph, pw = q.lvl.shape
        x0, y0, x1, y1 = max(0, x), max(0, y), min(w, x + pw), min(h, y + ph)
        if x0 >= x1 or y0 >= y1:
            continue
        s = (slice(y0 - y, y1 - y), slice(x0 - x, x1 - x))
        d = (slice(y0, y1), slice(x0, x1))
        m = q.lvl[s] >= 0
        if (q.rid[s] == SHADOW).any():
            # shadows only land on empty pixels (never over a plant part)
            m = m & ~((q.rid[s] == SHADOW) & (f.lvl[d] >= 0) & (f.rid[d] != SHADOW))
        for a, b in ((f.lvl, q.lvl), (f.rid, q.rid), (f.nrm, q.nrm), (f.emi, q.emi), (f.rim, q.rim)):
            a[d][m] = b[s][m]
        f.pid[d][m] = i
    return f


def rgba(f, theme, rim_keep=0.6):
    a = (f.lvl >= 0) & (f.rid != SHADOW)
    out = np.zeros(f.lvl.shape + (4,), np.uint8)
    out[..., :3] = P.rgb(theme, np.maximum(f.rid, 0), np.maximum(f.lvl, 0))
    out[..., 3] = a * 255
    if theme == 'night':
        rc = np.array(P.hex_rgb(P.RIM['night']), np.float32)
        r = f.rim & a
        out[r, :3] = (out[r, :3] * (1 - rim_keep) + rc * rim_keep).astype(np.uint8)
    s = f.rid == SHADOW
    sc = P.SHADOW[theme]
    out[s, :3] = sc[:3]
    out[s, 3] = np.where(f.lvl[s] >= 1, sc[3], int(sc[3] * 0.55))
    return out


def normal_rgba(f):
    a = (f.lvl >= 0) & (f.rid != SHADOW)
    n = f.nrm / np.maximum(np.linalg.norm(f.nrm, axis=-1, keepdims=True), 1e-6)
    out = np.zeros(f.lvl.shape + (4,), np.uint8)
    out[..., 0] = np.clip((n[..., 0] * 0.5 + 0.5) * 255, 0, 255)
    out[..., 1] = np.clip((-n[..., 1] * 0.5 + 0.5) * 255, 0, 255)  # OpenGL: +y up
    out[..., 2] = np.clip((n[..., 2] * 0.5 + 0.5) * 255, 0, 255)
    out[..., 3] = a * 255
    return out


def emissive_rgba(f):
    e = np.clip(f.emi, 0, 1)
    out = np.zeros(f.lvl.shape + (4,), np.uint8)
    out[..., :3] = (e * 255).astype(np.uint8)
    out[..., 3] = (e.max(-1) * 255).astype(np.uint8)
    return out
