"""Drawn lines that are no crease (joints, cracks, chains, falls, flames, dust): mark seeds along world segments."""
from dataclasses import dataclass

import numpy as np

from .anchor import MARK, NEAR, U64, inside, mix, unit
from .scene import Seeds

ON, AIR = 2, 3  # mark kinds: a line on a surface (not drawn where its surface is not), a line in the air
FLOW_FADE = 0.15  # the share of a flowing line over which its marks fade in at its head and out at its foot


@dataclass
class Lines:
    """World segments at one t. Per line or one for all: width_m, kind, tone (its colour over the colour under it),
    glow (its own light), flow (m its marks have run from A to B: a fall), single (one dab at its middle: a speck),
    opacity, ident, rank (0..3: drawn after the lines of a lower rank), lift (m toward the eye its depth is taken at:
    a line drawn for a thing in the picture stands on its skin, not in it), N (the surface it lies on; None: it faces
    the camera)."""
    A: np.ndarray  # (n, 3)
    B: np.ndarray  # (n, 3)
    key: np.ndarray  # (n,) a stable number per line
    width_m: object = 0.02
    kind: object = AIR
    tone: object = 1.0
    glow: object = 0.0
    flow: object = 0.0
    single: object = False
    opacity: object = 1.0
    ident: object = 0
    N: np.ndarray = None
    rank: object = 0
    lift: object = 0.0


def join(parts):
    """One Lines of several."""
    def col(k, *w):
        return np.concatenate([np.broadcast_to(np.asarray(getattr(p, k) if getattr(p, k) is not None else 0.0, float), (len(p.key),) + w)
                               for p in parts] + [np.zeros((0,) + w)])
    return Lines(col("A", 3), col("B", 3), np.concatenate([np.asarray(p.key, np.int64) for p in parts] + [np.zeros(0, np.int64)]),
                 col("width_m"), col("kind"), col("tone"), col("glow", 3), col("flow"), col("single"), col("opacity"), col("ident"), col("N", 3), col("rank"), col("lift"))


def place(lines, cam, px_per_stroke, seed=0, rho=0.5, material=0) -> Seeds:
    """Mark seeds along the lines in view: octave j holds rho * 2^j a metre, one mark per px_per_stroke of screen
    (SeedBank's rule for creases); a seed's id comes from its line's key, never from the frame or the camera."""
    n = len(lines.key)
    per = lambda v, w=(): np.broadcast_to(np.asarray(v, float), (n,) + w)  # noqa: E731
    A, B, key = np.asarray(lines.A, float).reshape(n, 3), np.asarray(lines.B, float).reshape(n, 3), np.asarray(lines.key).astype(U64)
    D = B - A
    Ln = np.linalg.norm(D, axis=1)
    T = D / np.maximum(Ln, 1e-12)[:, None]
    W, H = cam.size
    f = cam.lens_mm / cam.sensor_mm * W
    s0 = np.clip(((cam.pos - A) * T).sum(1), 0.0, Ln)  # the line's nearest point to the camera
    lo = np.maximum(np.linalg.norm(A + s0[:, None] * T - cam.pos, axis=1), NEAR)
    top = np.log2(f * np.hypot(f, 0.5 * np.hypot(W, H)) / f / (lo * px_per_stroke) / rho)
    single, flow = per(lines.single) > 0, per(lines.flow)
    out = []
    for j in range(17):
        if j == 16:  # the specks: one mark each
            sel = np.nonzero(single)[0]
            cnt = np.ones(len(sel), np.int64)
        else:
            sel = np.nonzero((top >= j - 1) & ~single)[0]
            cnt = np.floor(Ln[sel] * rho * 2.0 ** j + unit(mix(seed, MARK, key[sel], j, 0xC0))).astype(np.int64)
        e = np.repeat(sel, cnt)
        if not len(e):
            continue
        idx = np.arange(len(e)) - np.repeat(np.cumsum(cnt) - cnt, cnt)
        ids = mix(seed, MARK, key[e], j, idx)
        s = np.where(single[e], 0.5, ((idx + unit(mix(ids, 1))) / np.repeat(cnt, cnt) + flow[e] / np.maximum(Ln[e], 1e-12)) % 1.0)
        P = A[e] + (s * Ln[e])[:, None] * T[e]
        xy, z = cam.project(P)
        L = np.log2(f / (np.maximum(z, NEAR) * px_per_stroke) / rho)
        op = np.where(single[e] | (j == 0), 1.0, np.clip(L - j + 1, 0.0, 1.0)) * per(lines.opacity)[e]
        op = op * np.where(flow[e] != 0, np.clip(np.minimum(s, 1 - s) / FLOW_FADE, 0.0, 1.0), 1.0)
        ok = (z > NEAR) & (op > 0) & inside(xy, cam)
        e, s, P = e[ok], s[ok], P[ok]
        P = P + per(lines.lift)[e, None] * (cam.pos - P) / np.linalg.norm(cam.pos - P, axis=1)[:, None]  # along its ray: the same place on the picture
        N = None if lines.N is None else per(lines.N, (3,))[e]
        if N is None or not N.any():
            N = np.zeros((len(e), 3))
        v = cam.pos - P
        v -= (v * T[e]).sum(1)[:, None] * T[e]  # toward the camera, square to the line
        N = np.where((np.abs(N).sum(1) > 0)[:, None], N, v / np.maximum(np.linalg.norm(v, axis=1), 1e-12)[:, None])
        span = np.where(single[e][:, None], np.inf, np.column_stack([s, 1 - s]) * Ln[e, None])
        px = np.where(single[e], px_per_stroke, px_per_stroke * 2.0 ** (L[ok] - j))
        k = len(e)
        out.append(Seeds(ids[ok], P, N, T[e], (16 * per(lines.rank)[e] + min(j, 15)).astype(np.uint8), np.full(k, material, np.int16),
                         per(lines.ident)[e].astype(np.int32), per(lines.kind)[e].astype(np.uint8), per(lines.width_m)[e].astype(np.float32),
                         Ln[e].astype(np.float32), np.zeros(k, np.uint8), op[ok].astype(np.float32), px.astype(np.float32),
                         span.astype(np.float32), per(lines.tone)[e].astype(np.float32), per(lines.glow, (3,))[e].astype(np.float32)))
    if not out:
        z = np.zeros(0)
        return Seeds(z.astype(U64), *(np.zeros((0, 3)),) * 3, z.astype(np.uint8), z.astype(np.int16), z.astype(np.int32), z.astype(np.uint8),
                     z.astype(np.float32), z.astype(np.float32), z.astype(np.uint8), z.astype(np.float32), z.astype(np.float32))
    return Seeds(*(np.concatenate([getattr(o, k) for o in out]) for k in Seeds.__dataclass_fields__))
