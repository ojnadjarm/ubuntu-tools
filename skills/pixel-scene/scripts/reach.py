#!/usr/bin/env python3
"""Walker check: rasterise built.json collisions + cliff/water blocks, flood-fill a walker from scene.json walker.start,
report each goal reached, exit 1 if any is not; optional overlay on a still.
usage: reach.py SCENE.json GODOT_DIR [STILL.png OVERLAY.png]"""
import json
import os
import sys
from collections import deque

import numpy as np
from PIL import Image, ImageDraw

spec = json.load(open(sys.argv[1]))
A = os.path.join(sys.argv[2], 'art')
sc = json.load(open(os.path.join(A, 'built.json')))
W, H = sc['size']
wk = spec['walker']
rad = wk.get('radius', 3)
im = Image.new('L', (W, H), 0)
d = ImageDraw.Draw(im)
for c in sc['collide']:
    if c[0] == 'rect':
        d.rectangle([c[1], c[2], c[1] + c[3], c[2] + c[4]], fill=255)
    else:
        d.ellipse([c[1] - c[3], c[2] - c[4], c[1] + c[3], c[2] + c[4]], fill=255)
block = np.array(im) > 0
for nm in ('block_face.png', 'block_water.png'):
    block |= np.array(Image.open(os.path.join(A, nm))) > 127
pad = np.pad(block, rad)
grown = np.zeros_like(block)
for dy in range(-rad, rad + 1):
    for dx in range(-rad, rad + 1):
        if dx * dx + dy * dy <= rad * rad:
            grown |= pad[rad + dy:rad + dy + H, rad + dx:rad + dx + W]
seen = np.zeros_like(block)
sx, sy = wk['start']
q = deque([(sy, sx)])
seen[sy, sx] = True
assert not grown[sy, sx], 'walker.start is blocked'
while q:
    y, x = q.popleft()
    for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
        if 0 <= ny < H and 0 <= nx < W and not seen[ny, nx] and not grown[ny, nx]:
            seen[ny, nx] = True
            q.append((ny, nx))
ok = {k: bool(seen[max(0, y - 4):y + 5, max(0, x - 4):x + 5].any()) for k, (x, y) in wk['goals'].items()}
for k, v in ok.items():
    print(f'REACH {k}: {"yes" if v else "NO"}')
print(f'REACH {sum(ok.values())}/{len(ok)} goals, walkable {100 * seen.mean():.1f}%, blocked {100 * block.mean():.1f}%, '
      f'polygons {len(sc["collide"])}')
if len(sys.argv) > 4:
    base = Image.open(sys.argv[3]).convert('RGB')
    k = base.width // W
    ov = np.zeros((H, W, 4), np.uint8)
    ov[seen] = (60, 255, 200, 70)
    ov[block] = (255, 50, 80, 150)
    o = Image.fromarray(ov, 'RGBA').resize((W * k, H * k), Image.NEAREST)
    base.paste(o, (0, 0), o)
    dd = ImageDraw.Draw(base)
    for name, (x, y) in wk['goals'].items():
        dd.ellipse([x * k - 9, y * k - 9, x * k + 9, y * k + 9], outline=(255, 230, 120) if ok[name] else (255, 0, 0), width=4)
    base.save(sys.argv[4])
sys.exit(0 if all(ok.values()) else 1)
