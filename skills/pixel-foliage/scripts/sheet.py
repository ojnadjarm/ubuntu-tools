#!/usr/bin/env python3
"""Catalogue boards (x3 and x8, day and night) and a 9 s wind MP4 of every preset at x3 (1920x1080), piped to ffmpeg.
usage: sheet.py OUT_DIR [--seed N] [--no-mp4]"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export  # noqa: E402
import motion  # noqa: E402
import render  # noqa: E402
import plants  # noqa: E402
from preview import GROUND, on_ground, up  # noqa: E402

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
ORDER = ['oak', 'willow', 'conifer', 'blossom', 'bush', 'holly', 'hydrangea', 'fern', 'tuft', 'tallgrass', 'meadow',
         'glowflora']


class Placed:
    """A rig placed in a world at (x, ground y); frames cached per (tick, theme)."""

    def __init__(self, rig, x, gy):
        self.rig, self.trk = rig, motion.track(rig)
        self.x, self.gy = int(x), int(gy)
        self.cache = {}

    def tick(self, t):
        """The tick Godot would show: the gust reaches world x later (x / speed)."""
        n = self.trk.ticks
        return int(np.floor((t - self.x / self.trk.speed) * self.trk.fps)) % n

    def rgba(self, t, theme):
        k = (self.tick(t), theme)
        if k not in self.cache:
            f = render.frame(self.rig, self.trk, k[0])
            self.cache[k] = (render.rgba(f, theme), render.emissive_rgba(f))
        return self.cache[k]


def world_frame(items, t, theme, W=640, H=360, bands=None):
    g0, g1 = GROUND[theme]
    fr = np.zeros((H, W, 3), np.float32) + g1
    for y0, y1 in (bands or [(0, 0)]):
        fr[y0:y1] = g0
    glow = np.zeros_like(fr)
    for it in sorted(items, key=lambda q: q.gy):
        im, em = it.rgba(t, theme)
        px, py = it.rig.pivot
        x0, y0 = it.x - px, it.gy - py
        h, w = im.shape[:2]
        sx0, sy0, sx1, sy1 = max(0, -x0), max(0, -y0), min(w, W - x0), min(h, H - y0)
        if sx0 >= sx1 or sy0 >= sy1:
            continue
        sub = fr[y0 + sy0:y0 + sy1, x0 + sx0:x0 + sx1]
        a = im[sy0:sy1, sx0:sx1, 3:4] / 255.0
        sub[:] = sub * (1 - a) + im[sy0:sy1, sx0:sx1, :3] * a
        e = em[sy0:sy1, sx0:sx1]
        glow[y0 + sy0:y0 + sy1, x0 + sx0:x0 + sx1] += e[..., :3] * (e[..., 3:4] / 255.0)
    if glow.any():
        k = 0.8 if theme == 'night' else 0.2
        fr += glow * k
    return np.clip(fr, 0, 255).astype(np.uint8)


def encoder(path, w, h, fps=24):
    return subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s',
                             '%dx%d' % (w, h), '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'medium',
                             '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path],
                            stdin=subprocess.PIPE)


def layout(seed, W=640, H=360):
    """Two rows per theme band: trees on the back row, shrubs and ground plants in front."""
    rows = [(['oak', 'willow', 'conifer', 'blossom'], 0.47), (['bush', 'holly', 'hydrangea', 'fern', 'tuft',
                                                                  'tallgrass', 'meadow', 'glowflora'], 0.94)]
    items = []
    for names, gy in rows:
        rigs = [plants.PRESETS[n](seed, 1.0) for n in names]
        tot = sum(r.w for r in rigs)
        gap = (W - tot) / (len(rigs) + 1)
        x = gap
        for r in rigs:
            items.append(Placed(r, x + r.pivot[0], int(H * gy)))
            x += r.w + gap
    return items


def catalogue(seed, scale, theme):
    rigs = [(n, plants.PRESETS[n](seed, 1.0)) for n in ORDER]
    cols, pad, lab = 4, 6, 12
    cw = max(r.w for _, r in rigs) + pad * 2
    rows = [rigs[i:i + cols] for i in range(0, len(rigs), cols)]
    rh = [max(r.h for _, r in row) + pad * 2 + lab for row in rows]
    W, H = cw * cols, sum(rh)
    sheet = np.zeros((H, W, 3), np.uint8) + np.array((8, 10, 22), np.uint8)
    labels, y = [], 0
    for row, hh in zip(rows, rh):
        for k, (n, r) in enumerate(row):
            trk = motion.track(r)
            f = render.frame(r, export.rest_track(r, trk), 0)
            cell = np.zeros((hh - lab, cw - pad, 4), np.uint8)
            im = render.rgba(f, theme)
            ox, oy = (cell.shape[1] - r.w) // 2, cell.shape[0] - r.h - 2
            cell[oy:oy + r.h, ox:ox + r.w] = im
            emi = np.zeros_like(cell)
            emi[oy:oy + r.h, ox:ox + r.w] = render.emissive_rgba(f)
            sheet[y + lab:y + hh, k * cw:k * cw + cell.shape[1]] = on_ground(cell, theme, emi)
            labels.append((k * cw + 2, y + 2, n))
        y += hh
    big = Image.fromarray(up(sheet, scale))
    d = ImageDraw.Draw(big)
    font = ImageFont.truetype(FONT, 4 * scale) if os.path.exists(FONT) else ImageFont.load_default()
    for lx, ly, t in labels:
        d.text((lx * scale, ly * scale), t, font=font, fill=(230, 230, 210))
    return big


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--no-mp4', action='store_true')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for th in ('day', 'night'):
        for sc in (3, 8):
            p = os.path.join(a.out, 'leaf-board-x%d-%s.png' % (sc, th))
            catalogue(a.seed, sc, th).save(p, optimize=True)
            print(p)
    if a.no_mp4:
        return
    items = layout(a.seed)
    fps, secs = 24, motion.PERIOD
    p = os.path.join(a.out, 'pixel-foliage-wind-x3.mp4')
    enc = encoder(p, 1920, 1080, fps)
    for k in range(int(secs * fps)):
        t = k / fps
        top = world_frame(items, t, 'day', bands=[(0, int(360 * 0.33)), (int(360 * 0.5), int(360 * 0.8))])
        enc.stdin.write(up(top, 3).tobytes())
    enc.stdin.close()
    enc.wait()
    print(p)


if __name__ == '__main__':
    main()
