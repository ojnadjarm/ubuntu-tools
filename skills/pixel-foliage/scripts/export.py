#!/usr/bin/env python3
"""Files for one rig: rest stills (day, night, normal, emissive), unique-frame atlases, .json, .tscn (day, night)."""
import json
import math
import os

import numpy as np
from PIL import Image

import checks
import motion
import render


def rest_track(rig, trk):
    """Every piece at rest, falling leaves hidden: the still used by static consumers."""
    z = np.zeros((1, len(rig.pieces)), np.int32)
    pose = np.array([[-1 if p.role == 'fall' else 0 for p in rig.pieces]], np.int32)
    return motion.Track(z, z.copy(), pose, trk.fps, trk.period, trk.speed)


def unique_frames(trk):
    """Ticks -> unique state index (holds share one atlas cell)."""
    keys, seq = {}, []
    for k in range(trk.ticks):
        key = (trk.dx[k].tobytes(), trk.dy[k].tobytes(), trk.pose[k].tobytes())
        if key not in keys:
            keys[key] = (len(keys), k)
        seq.append(keys[key][0])
    first = [k for _, k in sorted(keys.values())]
    return seq, first


def atlas(images, cols):
    h, w = images[0].shape[:2]
    rows = math.ceil(len(images) / cols)
    out = np.zeros((rows * h, cols * w, 4), np.uint8)
    for i, im in enumerate(images):
        r, c = divmod(i, cols)
        out[r * h:(r + 1) * h, c * w:(c + 1) * w] = im
    return out, rows


def save(rig, trk, prefix, meta_extra=None, res='res://foliage/', check=True):
    stem = os.path.basename(prefix)
    out_dir = os.path.dirname(prefix)
    files = {}
    rest = render.frame(rig, rest_track(rig, trk), 0)
    stills = {'day': render.rgba(rest, 'day'), 'night': render.rgba(rest, 'night'), 'normal': render.normal_rgba(rest),
              'emissive': render.emissive_rgba(rest)}
    glow = stills['emissive'][..., 3].any()
    suffix = {'day': '', 'night': '_night', 'normal': '_n', 'emissive': '_e'}
    seq, first = unique_frames(trk)
    frames = [render.frame(rig, trk, k) for k in first]
    cols = min(len(frames), 12)
    for kind, im in stills.items():
        if kind == 'emissive' and not glow:
            continue
        fn = stem + suffix[kind] + '.png'
        Image.fromarray(im).save(os.path.join(out_dir, fn), optimize=True)
        files[kind] = fn
        conv = {'day': lambda f: render.rgba(f, 'day'), 'night': lambda f: render.rgba(f, 'night'),
                'normal': render.normal_rgba, 'emissive': render.emissive_rgba}[kind]
        sheet, rows = atlas([conv(f) for f in frames], cols)
        fn = stem + suffix[kind] + '_sheet.png'
        Image.fromarray(sheet).save(os.path.join(out_dir, fn), optimize=True)
        files[kind + '_sheet'] = fn
    meta = dict(size=[rig.w, rig.h], pivot=[int(rig.pivot[0]), int(rig.pivot[1])], files=files, kind=rig.kind,
                anim=dict(fps=trk.fps, period=trk.period, speed=trk.speed, frames=len(frames), cols=cols, rows=rows,
                          seq=seq), method='T715 rigid pieces')
    meta.update(meta_extra or {})
    if check:
        meta['check'] = checks.check(rig, trk)
    with open(prefix + '.json', 'w') as f:
        json.dump(meta, f)
    for theme in ('day', 'night'):
        with open(prefix + ('' if theme == 'day' else '_night') + '.tscn', 'w') as f:
            f.write(tscn(meta, stem, res, theme))
    return meta


def tscn(meta, name, res, theme):
    """Sprite2D with hframes/vframes over the atlas (albedo + normal CanvasTexture), foliage_anim.gd, Glow child."""
    f, a = meta['files'], meta['anim']
    px, py = meta['pivot']
    alb = f['day_sheet' if theme == 'day' else 'night_sheet']
    ext = [('Texture2D', alb), ('Texture2D', f['normal_sheet']), ('Script', 'foliage_anim.gd')]
    glow = 'emissive_sheet' in f
    if glow:
        ext.append(('Texture2D', f['emissive_sheet']))
    out = ['[gd_scene load_steps=%d format=3]' % (len(ext) + 2 + glow), '']
    out += ['[ext_resource type="%s" path="%s%s" id="%d"]' % (t, res, p, i + 1) for i, (t, p) in enumerate(ext)]
    out += ['', '[sub_resource type="CanvasTexture" id="ct"]', 'diffuse_texture = ExtResource("1")',
            'normal_texture = ExtResource("2")', 'texture_filter = 1']
    if glow:
        out += ['', '[sub_resource type="CanvasItemMaterial" id="add"]', 'blend_mode = 1', 'light_mode = 1']
    seq = ', '.join(str(s) for s in a['seq'])
    out += ['', '[node name="%s" type="Sprite2D"]' % name.capitalize(), 'texture_filter = 1', 'texture = SubResource("ct")',
            'centered = false', 'offset = Vector2(%d, %d)' % (-px, -py), 'hframes = %d' % a['cols'],
            'vframes = %d' % a['rows'], 'script = ExtResource("3")', 'seq = PackedInt32Array(%s)' % seq,
            'fps = %.1f' % a['fps'], 'period = %.1f' % a['period'], 'speed = %.1f' % a['speed']]
    if glow:
        out += ['', '[node name="Glow" type="Sprite2D" parent="."]', 'texture_filter = 1', 'material = SubResource("add")',
                'texture = ExtResource("4")', 'centered = false', 'offset = Vector2(%d, %d)' % (-px, -py),
                'hframes = %d' % a['cols'], 'vframes = %d' % a['rows'],
                'modulate = Color(1, 1, 1, %.2f)' % (1.0 if theme == 'night' else 0.25)]
    return '\n'.join(out) + '\n'
