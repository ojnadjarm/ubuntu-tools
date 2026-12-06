#!/usr/bin/env python3
"""Board for one or more presets: day | night at x1, x3, x8 crop, plus a strip of 6 wind ticks at x3.
usage: preview.py OUT.png NAME [NAME ...] [--seed N] [--size F]"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motion  # noqa: E402
import render  # noqa: E402
import plants  # noqa: E402

GROUND = {'day': ((94, 134, 68), (78, 112, 58)), 'night': ((18, 26, 44), (12, 18, 32))}


def on_ground(rgba, theme, emi=None):
    """Composite an RGBA sprite over a two-tone ground (sky/grass split at 70%), adding glow at night."""
    h, w = rgba.shape[:2]
    g0, g1 = GROUND[theme]
    bg = np.zeros((h, w, 3), np.float32) + g0
    bg[int(h * 0.7):] = g1
    a = rgba[..., 3:4] / 255.0
    out = bg * (1 - a) + rgba[..., :3] * a
    if emi is not None:
        out += emi[..., :3] * (emi[..., 3:4] / 255.0) * (0.8 if theme == 'night' else 0.2)
    return np.clip(out, 0, 255).astype(np.uint8)


def up(a, k):
    return np.repeat(np.repeat(a, k, 0), k, 1)


def board(rig, trk, peaks=6):
    rows = []
    f0 = render.frame(rig, trk, 0)
    for th in ('day', 'night'):
        im = on_ground(render.rgba(f0, th), th, render.emissive_rgba(f0))
        h, w = im.shape[:2]
        cw, ch = min(w, 40), min(h, 30)
        ys, xs = np.nonzero(render.rgba(f0, th)[..., 3] == 255)
        cx = int(np.clip(xs.mean() - cw / 2 - 4, 0, w - cw))
        cy = int(np.clip(ys.mean() - ch / 2 if rig.kind != 'tree' else rig.extra.get('crop_y', ys.min()), 0, h - ch))
        crop = up(im[cy:cy + ch, cx:cx + cw], 8)
        H = max(3 * h, crop.shape[0])
        cells = [np.pad(im, ((0, H - h), (0, 2), (0, 0))), np.pad(up(im, 3), ((0, H - 3 * h), (0, 2), (0, 0))),
                 np.pad(crop, ((0, H - crop.shape[0]), (0, 0), (0, 0)))]
        rows.append(np.concatenate(cells, 1))
    # wind strip: ticks around the first gust at x3, day
    ks = np.linspace(int(0.4 * trk.fps), int(2.6 * trk.fps), peaks).astype(int)
    strip = [np.pad(up(on_ground(render.rgba(render.frame(rig, trk, k), 'day'), 'day'), 3), ((0, 0), (0, 2), (0, 0)))
             for k in ks]
    rows.append(np.concatenate(strip, 1))
    wmax = max(r.shape[1] for r in rows)
    return np.concatenate([np.pad(r, ((0, 4), (0, wmax - r.shape[1]), (0, 0)), constant_values=12) for r in rows], 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('names', nargs='+')
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--size', type=float, default=1.0)
    a = ap.parse_args()
    boards = []
    for n in a.names:
        rig = plants.PRESETS[n](a.seed, a.size)
        boards.append(board(rig, motion.track(rig)))
    wmax = max(b.shape[1] for b in boards)
    out = np.concatenate([np.pad(b, ((0, 6), (0, wmax - b.shape[1]), (0, 0)), constant_values=4) for b in boards], 0)
    Image.fromarray(out).save(a.out)
    print(a.out, out.shape[1], 'x', out.shape[0])


if __name__ == '__main__':
    main()
