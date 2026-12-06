#!/usr/bin/env python3
"""Data textures for the shaders and collision: water flow/shore, fog density, moon dapple, block masks."""
import math
import os

import numpy as np
from PIL import Image

import kit
from art import grid, fbm, ellipse


def water(out, W, H, masks, stream_pts):
    """water.png RGBA: flow x/y (0.5 = still), shore distance, mask."""
    yy, xx = grid(H, W)
    flow = np.zeros((H, W, 2), np.float32)
    for (pts, _), m in zip(stream_pts, masks['streams']):
        best = np.full((H, W), 1e9)
        for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
            dx, dy = x1 - x0, y1 - y0
            L = math.hypot(dx, dy) or 1
            t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / (L * L), 0, 1)
            d = np.hypot(xx - (x0 + t * dx), yy - (y0 + t * dy))
            upd = (d < best) & m & ~masks['pond']
            flow[upd] = (dx / L, dy / L)
            best = np.where(upd, d, best)
    shore = np.clip(kit.erode_dist(masks['water'], 12) / 12, 0, 1)
    rgba = np.dstack([flow[..., 0] * 0.5 + 0.5, flow[..., 1] * 0.5 + 0.5, shore, masks['water'].astype(np.float32)])
    Image.fromarray((rgba * 255).astype(np.uint8), 'RGBA').save(os.path.join(out, 'water.png'))


def fog(out, W, H, masks, spec):
    """fog.png L: dense over water and the top band, thin on plazas and clearings."""
    f = spec.get('fog', {})
    yy, xx = grid(H, W)
    d = np.clip(kit.blur(masks['water'].astype(np.float32), 10) * 3, 0, 1) * f.get('water', 0.35)
    d += np.clip(1 - yy / 90, 0, 1) * f.get('top', 0.7)
    d += np.clip((yy - (H - 60)) / 60, 0, 1) * f.get('bottom', 0.5)
    d += (fbm(W, H, 50, 3, 900) - 0.4) * 0.6
    for (cx, cy), (rx, ry) in [(p['at'], p['r']) for p in spec.get('plazas', [])] + [(c['at'], c['r']) for c in f.get('clear', [])]:
        d -= np.clip(1 - np.hypot((xx - cx) / (rx * 1.3), (yy - cy) / (ry * 1.3)), 0, 1) * 0.7
    Image.fromarray((np.clip(d, 0, 1) * 255).astype(np.uint8), 'L').save(os.path.join(out, 'fog.png'))


def dapple(out):
    """dapple.png: soft moon pool broken by leaf holes, a PointLight2D texture."""
    s = 256
    yy, xx = grid(s, s)
    r = np.hypot((xx - s / 2) / (s / 2), (yy - s / 2) / (s / 2 * 0.8))
    v = np.clip(1 - r, 0, 1) ** 1.2 * (0.35 + 0.65 * np.clip((fbm(s, s, 20, 3, 77) - 0.42) * 4, 0, 1))
    Image.fromarray((np.dstack([np.ones((s, s, 3)), v[..., None]]) * 255).astype(np.uint8), 'RGBA').save(
        os.path.join(out, 'dapple.png'))


def blocks(out, W, H, masks, spec):
    """block_face.png + block_water.png: cliff face and side walls minus stairs, water minus crossings."""
    yy, xx = grid(H, W)
    face = masks['face'] | masks['side']
    st = (spec.get('cliff') or {}).get('stairs')
    if st:
        face &= ~((xx >= st[0]) & (xx < st[1]) & masks['face'])
    wet = masks['water'].copy()
    for (x0, y0, x1, y1) in spec.get('water', {}).get('crossings', []):
        wet &= ~((xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1))
    for nm, m in (('face', face), ('water', wet)):
        Image.fromarray((m * 255).astype(np.uint8), 'L').save(os.path.join(out, f'block_{nm}.png'))


def waterfall(g, masks, spec):
    """Waterfall strip node over the cliff face at cliff.fall plus its mist emitter."""
    c = spec.get('cliff') or {}
    if not c.get('fall'):
        return
    x0, x1 = c['fall']
    top = int(min(masks['edge'][x0:x1]))
    g.nodes.append(dict(name='waterfall', files={}, x=x0, y=top - 1, w=x1 - x0, h=c['height'] + 4, layer='fall', sort=0))
    g.emitter('mist', (x0 + x1) / 2, top + c['height'] + 2, w=x1 - x0)
