#!/usr/bin/env python3
"""Motion model: a travelling gust drives damped springs per hierarchy level (limb -> cluster -> leaf, chains), quantised to
whole pixels with hysteresis; leaves swap keyed poses at gust peaks; falling leaves follow stepped paths. Output: Track."""
import math
from dataclasses import dataclass

import numpy as np

PERIOD, FPS = 9.0, 12
SPEED = 120.0  # world px per second the gust front travels (+x)
# (start s, strength, rise s, release s): uneven gusts with calm holds between them; t = 0 is calm (loop seam)
GUSTS = ((0.7, 1.0, 0.35, 0.9), (3.9, 0.55, 0.5, 0.7), (6.2, 0.85, 0.3, 1.0))
SIM_HZ = 120


@dataclass
class Track:
    """Per tick and piece: whole-pixel offset (dx, dy) and pose index (-1 = hidden)."""
    dx: np.ndarray
    dy: np.ndarray
    pose: np.ndarray
    fps: int
    period: float
    speed: float

    @property
    def ticks(self):
        return self.dx.shape[0]


def gust(t):
    """Wind strength 0..~1 at time t (s), periodic in PERIOD; fast attack, slow release."""
    g = np.zeros_like(t, dtype=np.float64)
    for t0, a, rise, rel in GUSTS:
        s = np.mod(t - t0, PERIOD)
        up = np.clip(s / rise, 0, 1)
        up = up * up * (3 - 2 * up)
        g += a * np.where(s < rise, up, np.exp(-(s - rise) / rel))
    return g


def spring(drive, hz, zeta, dt):
    """Damped spring following drive(t); returns positions. Steady state = drive; overshoot gives the recoil."""
    w = 2 * math.pi * hz
    x = v = 0.0
    out = np.empty_like(drive)
    for i, d in enumerate(drive):
        a = w * w * (d - x) - 2 * zeta * w * v
        v += a * dt
        x += v * dt
        out[i] = x
    return out


def quantise(x, keep=0.6):
    """Whole pixels with hysteresis: the step changes only when x leaves the current pixel by more than `keep`."""
    q = np.empty(len(x), np.int32)
    cur = 0
    for i, v in enumerate(x):
        if abs(v - cur) > keep:
            cur = int(math.floor(v + 0.5))
        q[i] = cur
    return q


TURB = (10 / PERIOD, 17 / PERIOD)  # turbulence inside a gust, whole cycles per loop so the loop stays seamless


def _sim(delay, hz, zeta, amp, n_per, phase=0.0, turb=0.55):
    """Spring response to the gust seen at a delay (with in-gust turbulence that makes pieces swing back and forth),
    sampled over 3 periods; returns all of it at SIM_HZ."""
    dt = 1.0 / SIM_HZ
    t = np.arange(3 * n_per) * dt
    u = t - delay
    tb = 1 + turb * (0.65 * np.sin(2 * np.pi * TURB[0] * u + phase) + 0.35 * np.sin(2 * np.pi * TURB[1] * u + 1.7 * phase))
    return spring(amp * gust(u) * tb, hz, zeta, dt)


def track(rig, period=PERIOD, fps=FPS, speed=SPEED):
    n_per = int(round(period * SIM_HZ))
    ticks = int(round(period * fps))
    step = SIM_HZ // fps
    P = rig.pieces
    n = len(P)
    dx = np.zeros((ticks, n), np.int32)
    dy = np.zeros((ticks, n), np.int32)
    pose = np.zeros((ticks, n), np.int32)
    cache = {}

    def sampled(x):
        """Quantise over periods 2..3 (hysteresis settled) and keep period 3 at the tick rate."""
        q = quantise(x[n_per:])
        return q[n_per::step][:ticks]

    def limb(p):
        key = ('limb', p.params.get('limb', 0))
        if key not in cache:
            lx = p.params.get('limb_x', p.cx)
            cache[key] = _sim(lx / speed, 0.7 * p.stiff, 0.3, p.params.get('limb_amp', 1.0), n_per,
                               phase=0.9 * p.params.get('limb', 0))
        return cache[key]

    for i, p in enumerate(P):
        if p.role == 'static':
            continue
        delay = p.cx / speed
        if p.role == 'cluster':
            x = limb(p) + _sim(delay, 1.2 * p.stiff, 0.2, p.amp, n_per, phase=0.05 * p.cx + 0.08 * p.cy)
            q = sampled(x)
            dx[:, i] = q
            dy[:, i] = np.where(np.abs(q) >= 2, p.params.get('dip', 1), 0)
        elif p.role == 'seg':
            x = _sim(p.params.get('chain_x', p.cx) / speed, 0.9 * p.stiff, 0.28, p.amp, n_per, phase=0.11 * p.cx)
            q = sampled(x)
            dx[:, i] = q  # scaled per link below
            dy[:, i] = 0
        elif p.role == 'leaf':
            dx[:, i] = 0
            dy[:, i] = 0
        elif p.role == 'fall':
            _fall(p, i, dx, dy, pose, ticks, fps, period)
    # chains: link k of n follows the tip by (k/n)^1.4, never more than 1 px from its neighbour
    chains = {}
    for i, p in enumerate(P):
        if p.role == 'seg':
            chains.setdefault(p.chain, []).append(i)
    for idx in chains.values():
        idx.sort(key=lambda i: P[i].link)
        tip = dx[:, idx[-1]].copy()
        prev = np.zeros(ticks, np.int32)
        for i in idx:
            p = P[i]
            f = (p.link / p.links) ** p.params.get('curve', 1.4)
            want = np.floor(tip * f + 0.5).astype(np.int32)
            want = np.clip(want, prev - 1, prev + 1)
            dx[:, i] = want
            lean = np.abs(want)
            dy[:, i] = np.floor(lean * lean / (2.0 * max(1, p.params.get('arm', 8))) + 0.5).astype(np.int32) * p.params.get('lift', 1)
            prev = want
    # parents: clusters ride their parent's offset (chains hanging from a cluster), leaves ride their cluster
    for i, p in enumerate(P):
        if p.role in ('leaf', 'seg') and p.parent >= 0 and P[p.parent].role == 'cluster':
            dx[:, i] += dx[:, p.parent]
            dy[:, i] += dy[:, p.parent]
    for i, p in enumerate(P):
        if p.role in ('cluster', 'seg', 'leaf'):
            dx[:, i] = _one_px(dx[:, i])
            dy[:, i] = _one_px(dy[:, i])
    # leaf poses: tilt then flutter between tilt and underside while the local gust is strong; neighbours follow in turn
    for i, p in enumerate(P):
        if p.role != 'leaf':
            continue
        t = (np.arange(ticks) / fps)
        g = gust(t - p.cx / speed - p.params.get('lag', 0.0))
        th = p.params.get('thresh', 0.45)
        flutter = (np.floor(t * fps / 2 + p.params.get('ph', 0)) % 2).astype(int)
        np_ = len(p.poses)
        ps = np.where(g > th, 1, 0)
        if np_ > 2:
            ps = np.where(g > th + 0.25, 1 + flutter, ps)
        pose[:, i] = ps
    return Track(dx, dy, pose, fps, period, speed)


def _one_px(q):
    """Limit a periodic offset track to 1 px per tick (the follower catches up on the next ticks)."""
    out = q.copy()
    cur = int(q[-1])
    for _ in range(3):
        for k in range(len(q)):
            cur += int(np.clip(q[k] - cur, -1, 1))
            out[k] = cur
    return out


def _fall(p, i, dx, dy, pose, ticks, fps, period):
    """A detached leaf: appears at t0, falls 1 px per tick with a stepped side swing and wind drift, poses cycle
    flat -> edge -> underside -> edge, lies on the ground, then is gone."""
    t0 = p.params['t0']
    drop = p.params['drop']
    drift = p.params.get('drift', 0.6)
    lie = p.params.get('lie', 1.2)
    tpp = p.params.get('tpp', 1.4)
    fall_ticks = min(int(drop * tpp), ticks - int(lie * fps) - 2)
    y0 = drop - int(fall_ticks / tpp)  # a fall longer than the loop starts lower, so it ends before the loop wraps
    life = fall_ticks + int(lie * fps)
    k0 = int(round(t0 * fps))
    seq = p.params.get('seq', (0, 1, 2, 1))
    xs = np.empty(life, np.int32)
    for a in range(life):
        f = min(a, fall_ticks)
        swing = int(round(1.5 * math.sin(f / fall_ticks * math.pi * 2.2 + p.params.get('ph', 0))))
        x = int(round(drift * f * 0.35)) + swing
        xs[a] = x if a == 0 else xs[a - 1] + int(np.clip(x - xs[a - 1], -1, 1))
    for k in range(ticks):
        age = (k - k0) % ticks
        if age >= life:
            pose[k, i] = -1
            continue
        a = min(age, fall_ticks)
        dx[k, i], dy[k, i] = xs[age], y0 + int(round((drop - y0) * a / fall_ticks))
        pose[k, i] = seq[(a // 2) % len(seq)] if age < fall_ticks else 0
