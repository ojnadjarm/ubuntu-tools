#!/usr/bin/env python3
"""Proof the motion is rigid: shape identity per piece per tick, seamless loop, 1 px steps, unbroken chains, rest holds;
flicker() is a method-neutral shimmer measure on any frame sequence."""
import numpy as np

import render


def shape_identity(rig, trk):
    """Every visible pixel of piece i at tick k equals pixel (y - oy, x - ox) of its current pose: returns
    (pixels checked, mismatches). A warp, resample or per-pixel displacement would show up as mismatches."""
    checked = bad = 0
    for k in range(trk.ticks):
        f = render.frame(rig, trk, k)
        for i in np.unique(f.pid):
            if i < 0:
                continue
            q, x, y = render.placed(rig, trk, k, int(i))
            ys, xs = np.nonzero(f.pid == i)
            ly, lx = ys - y, xs - x
            ok = (ly >= 0) & (lx >= 0) & (ly < q.lvl.shape[0]) & (lx < q.lvl.shape[1])
            bad += int((~ok).sum())
            ly, lx, ys, xs = ly[ok], lx[ok], ys[ok], xs[ok]
            same = (q.lvl[ly, lx] == f.lvl[ys, xs]) & (q.rid[ly, lx] == f.rid[ys, xs])
            checked += len(same)
            bad += int((~same).sum())
    return checked, bad


def motion_stats(rig, trk):
    """Loop seam, biggest per-tick step, chain gaps, share of ticks at the rest pose, pieces that move."""
    dx, dy, pose = trk.dx, trk.dy, trk.pose
    vis = pose >= 0
    both = vis & np.roll(vis, 1, 0)
    step = np.maximum(np.abs(dx - np.roll(dx, 1, 0)), np.abs(dy - np.roll(dy, 1, 0)))
    step_live = np.where(both, step, 0)
    roles = np.array([p.role for p in rig.pieces])
    swing = np.isin(roles, ('cluster', 'seg'))
    seam = int(step_live[0].max()) if len(step_live) else 0
    chain_gap = 0
    for i, p in enumerate(rig.pieces):
        if p.role == 'seg' and p.link > 1:
            prev = [j for j, q in enumerate(rig.pieces) if q.chain == p.chain and q.link == p.link - 1]
            if prev:
                chain_gap = max(chain_gap, int(np.abs(dx[:, i] - dx[:, prev[0]]).max()))
    rest = (dx[:, swing] == 0).all(1) & (dy[:, swing] == 0).all(1) if swing.any() else np.ones(trk.ticks, bool)
    moving = int(((dx != 0) | (dy != 0) | (pose > 0)).any(0).sum())
    moves = swing | (roles == 'fall')
    return dict(seam_step=seam, max_step=int(step_live[:, moves].max()) if moves.any() else 0,
                chain_gap=chain_gap, rest_share=round(float(rest.mean()), 3), moving=moving,
                pieces=len(rig.pieces), max_offset=int(np.abs(dx[:, swing]).max()) if swing.any() else 0)


def check(rig, trk):
    c, b = shape_identity(rig, trk)
    out = motion_stats(rig, trk)
    out.update(px_checked=c, px_warped=b, leaves=rig.extra.get('leaves', 0))
    out['ok'] = b == 0 and out['seam_step'] <= 1 and out['max_step'] <= 1 and out['chain_gap'] <= 1
    return out


def flicker(frames, tol=6):
    """Method-neutral shimmer measure on a frame sequence at the step rate: (changed pixels per frame, share of
    changes that flip back on the very next frame, A -> B -> A). Heat-haze displacement flickers; rigid swings hold."""
    f = np.stack(frames).astype(np.int16)
    ch = np.abs(f[1:] - f[:-1]).max(-1) > tol
    back = (np.abs(f[2:] - f[:-2]).max(-1) <= tol) & ch[:-1]
    return round(float(ch.sum()) / len(ch), 1), round(float(back.sum()) / max(1, ch[:-1].sum()), 3)
