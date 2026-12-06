#!/usr/bin/env python3
"""Unlit albedo composite of art/built.json for fast layout checks (Godot is the real render).
usage: preview.py GODOT_DIR OUT.png [SCALE]"""
import json
import os
import sys

from PIL import Image

A = os.path.join(sys.argv[1], 'art')
sc = json.load(open(os.path.join(A, 'built.json')))
order = {'ground': 0, 'shade': 1, 'plateau': 2, 'fall': 3, 'bridge': 4, 'ysort': 5, 'canopy': 6, 'fg': 7}
im = Image.new('RGBA', tuple(sc['size']), (0, 0, 0, 255))
for n in sorted(sc['nodes'], key=lambda n: (order[n['layer']], n['sort'])):
    if 'albedo' in n['files']:
        s = Image.open(os.path.join(A, n['files']['albedo'])).convert('RGBA')
        layer = Image.new('RGBA', im.size)
        layer.paste(s, (n['x'], n['y']))
        im = Image.alpha_composite(im, layer)
k = int(sys.argv[3]) if len(sys.argv) > 3 else 2
im.resize((im.width * k, im.height * k), Image.NEAREST).save(sys.argv[2])
