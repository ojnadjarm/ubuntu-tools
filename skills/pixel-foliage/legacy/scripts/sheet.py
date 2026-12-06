#!/usr/bin/env python3
"""Catalogue sheet (every species day | night at xN, labelled) and a seamless wind MP4 (day row over night row, wind.py).
usage: sheet.py OUTDIR [--x 4] [--seed 1] [--secs 9] [--no-mp4]"""
import argparse
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import species  # noqa: E402
import wind  # noqa: E402

FONT = os.path.expanduser('~/.claude/skills/pixel-avatar/assets/Silkscreen-Regular.ttf')
GROUND = {'day': ((96, 132, 70), (70, 102, 56)), 'night': ((16, 28, 44), (11, 20, 34))}
INK = {'day': (236, 240, 214), 'night': (200, 220, 255)}


def blur(a, r):
    """Box blur (separable, repeated 3x ~ gaussian) for the glow pass."""
    for _ in range(3):
        for ax in (0, 1):
            c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(a.ndim)], mode='edge'), axis=ax)
            a = (np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)
    return a


def compose(rgba, emi, theme, bg):
    """Sprite over a ground colour; at night the emissive map adds a soft glow and its own bright core."""
    a = rgba[..., 3:4] / 255.0
    out = bg * (1 - a) + rgba[..., :3] * a
    if theme == 'night' and emi is not None and emi.max() > 0:
        out = out + blur(emi, 3) * 1.4 + emi * 0.35
    return np.clip(out, 0, 255)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--x', type=int, default=4)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--secs', type=float, default=9.0)
    ap.add_argument('--no-mp4', action='store_true')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    items = []
    for n in species.PRESETS:
        cv, pv, _ = species.PRESETS[n](a.seed, 1.0)
        items.append((n, cv, pv))
    font = ImageFont.truetype(FONT, 8 * a.x // 2) if os.path.exists(FONT) else ImageFont.load_default()

    # catalogue: 3 species per row, each cell = day | night, xN, label above
    cols, pad, lab = 3, 4, 12
    cw = max(cv.w for _, cv, _ in items) * 2 + pad * 3
    rows = [items[i:i + cols] for i in range(0, len(items), cols)]
    rh = [max(cv.h for _, cv, _ in r) + pad * 2 + lab for r in rows]
    W, H = cw * cols, sum(rh)
    sheet = np.zeros((H, W, 3), np.float32) + (8, 10, 22)
    labels = []
    y = 0
    for r, hh in zip(rows, rh):
        for k, (n, cv, pv) in enumerate(r):
            x = k * cw
            for j, th in enumerate(('day', 'night')):
                cx = x + pad + j * (cw // 2)
                g0, g1 = GROUND[th]
                cell = np.zeros((hh - lab - pad, cw // 2 - pad, 3), np.float32) + g0
                cell[-int(cell.shape[0] * 0.3):] = g1
                ox, oy = (cell.shape[1] - cv.w) // 2, cell.shape[0] - cv.h - 2
                rgba = cv.rgba(th).astype(np.float32)
                region = cell[oy:oy + cv.h, ox:ox + cv.w]
                cell[oy:oy + cv.h, ox:ox + cv.w] = compose(rgba, cv.emi, th, region)
                sheet[y + lab:y + lab + cell.shape[0], cx:cx + cell.shape[1]] = cell
                labels.append((cx + 2, y + 2, '%s  %s' % (n, th), INK[th]))
        y += hh
    big = Image.fromarray(sheet.astype(np.uint8)).resize((W * a.x, H * a.x), Image.NEAREST)
    d = ImageDraw.Draw(big)
    for (lx, ly, t, c) in labels:
        d.text((lx * a.x, ly * a.x), t, font=font, fill=c)
    p = os.path.join(a.out, 'pixel-foliage-catalogue-x%d.png' % a.x)
    big.save(p, optimize=True)
    print(p, big.size)
    if a.no_mp4:
        return

    # sway MP4: 640x360 art at x3 (1920x1080), day row on top, night row below, seamless loop of `secs`
    AW, AH = 640, 360
    base = {}
    order = ['oak', 'willow', 'conifer', 'blossom', 'bush', 'holly', 'hydrangea', 'fern', 'tuft', 'tallgrass', 'meadow', 'glowflora']
    tot = sum(dict((n, cv) for n, cv, _ in items)[n].w for n in order)
    gap = (AW - tot) / (len(order) + 1)
    lay, x = [], gap
    for n in order:
        cv, pv = [(c, q) for m, c, q in items if m == n][0]
        lay.append((n, cv, pv, int(round(x))))
        x += cv.w + gap
    for th in ('day', 'night'):
        base[th] = [(cv.rgba(th), cv.sway_rgba(), cv.motion_rgba(), cv.under_rgba(th) if cv.flip.any() else None, cv.emi, cv, x0,
                     wind.SPECIES.get(n, (0.5, 0.0, 0.0))) for n, cv, pv, x0 in lay]
    tmp = tempfile.mkdtemp(prefix='pf-sway-')
    fps = 30
    nf = int(a.secs * fps)
    for f in range(nf):
        t = f / fps
        fr = np.zeros((AH, AW, 3), np.float32)
        for j, th in enumerate(('day', 'night')):
            g0, g1 = GROUND[th]
            y0 = j * AH // 2
            fr[y0:y0 + AH // 2] = g0
            ground = y0 + AH // 2 - 26
            fr[ground:y0 + AH // 2] = g1
            for (rgba, sw, mo, und, emi, cv, x0, (lo, bo, ri)) in base[th]:
                kw = dict(loose=lo, bob=bo, ripple=ri)
                im = wind.frame(rgba, sw, mo, t / a.secs, x0, under=und, **kw)
                em = wind.frame(emi, sw, mo, t / a.secs, x0, **kw)
                oy = ground + 6 - cv.h
                sub = fr[oy:oy + cv.h, x0:x0 + cv.w]
                fr[oy:oy + cv.h, x0:x0 + cv.w] = compose(im.astype(np.float32), em, th, sub)
        Image.fromarray(fr.astype(np.uint8)).resize((AW * 3, AH * 3), Image.NEAREST).save(os.path.join(tmp, 'f%04d.png' % f))
    mp4 = os.path.join(a.out, 'pixel-foliage-sway.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(tmp, 'f%04d.png'),
                    '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', mp4], check=True)
    Image.open(os.path.join(tmp, 'f0000.png')).save(os.path.join(a.out, 'pixel-foliage-sway-poster.png'))
    subprocess.run(['rm', '-rf', tmp])
    print(mp4, nf, 'frames')


if __name__ == '__main__':
    main()
