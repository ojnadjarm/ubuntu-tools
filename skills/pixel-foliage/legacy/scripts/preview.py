#!/usr/bin/env python3
"""Quick look: one or more species, day and night side by side at xN on a ground swatch. usage: preview.py OUT.png oak [fern ...] [--x 4] [--seed 1] [--size 1]"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import species  # noqa: E402

GROUND = {'day': (74, 108, 58), 'night': (14, 26, 40)}


def on_ground(rgba, theme):
    h, w = rgba.shape[:2]
    bg = np.zeros((h, w, 3), np.float32) + GROUND[theme]
    yy = np.arange(h)[:, None, None]
    bg = np.where(yy < h * 0.55, bg * 0.82, bg)
    a = rgba[..., 3:4] / 255.0
    return (bg * (1 - a) + rgba[..., :3] * a).astype(np.uint8)


def render(name, seed, size):
    cv, pivot, meta = species.PRESETS[name](seed, size)
    return cv, pivot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('names', nargs='+')
    ap.add_argument('--x', type=int, default=4)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--size', type=float, default=1.0)
    a = ap.parse_args()
    tiles = []
    for n in a.names:
        cv, _ = render(n, a.seed, a.size)
        tiles.append(np.concatenate([on_ground(cv.rgba('day'), 'day'), np.zeros((cv.h, 4, 3), np.uint8),
                                     on_ground(cv.rgba('night'), 'night')], 1))
    H = max(t.shape[0] for t in tiles)
    row = np.concatenate([np.pad(t, ((H - t.shape[0], 0), (0, 6), (0, 0))) for t in tiles], 1)
    Image.fromarray(row).resize((row.shape[1] * a.x, row.shape[0] * a.x), Image.NEAREST).save(a.out)
    print(a.out, row.shape[1], 'x', row.shape[0])


if __name__ == '__main__':
    main()
