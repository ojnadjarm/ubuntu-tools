#!/usr/bin/env python3
"""Build foliage sprites + Godot scenes. usage: build.py OUT [species ...|all] [--seed N] [--size F] [--res res://foliage/]"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import species  # noqa: E402
import wind  # noqa: E402

TEMPL = os.path.join(HERE, '..', 'templates')


def tscn(meta, name, res, theme, phase):
    """Sprite2D scene: CanvasTexture (albedo + normal), sway ShaderMaterial, pivot at the ground point, glow child."""
    f = meta['files']
    w, h = meta['size']
    px, py = meta['pivot']
    ext = [('Texture2D', f[theme]), ('Texture2D', f['normal']), ('Texture2D', f['sway']), ('Shader', 'foliage.gdshader')]
    glow = 'emissive' in f
    if glow:
        ext += [('Texture2D', f['emissive']), ('Shader', 'foliage_glow.gdshader')]
    ext += [('Texture2D', f['motion'])]
    under = f.get('under' if theme == 'day' else 'under_night')
    if under:
        ext += [('Texture2D', under)]
    out = ['[gd_scene load_steps=%d format=3]' % (len(ext) + 3 + glow), '']
    out += ['[ext_resource type="%s" path="%s%s" id="%d"]' % (t, res, p, i + 1) for i, (t, p) in enumerate(ext)]
    loose, bob, ripple = meta.get('wind', [0.5, 0.0, 0.0])
    params = ['shader_parameter/sway_tex = ExtResource("3")', 'shader_parameter/tex_size = Vector2(%d, %d)' % (w, h),
              'shader_parameter/amp = 1.0', 'shader_parameter/phase = %.3f' % phase,
              'shader_parameter/motion_tex = ExtResource("%d")' % (5 + 2 * glow), 'shader_parameter/has_motion = true',
              'shader_parameter/loose = %.2f' % loose, 'shader_parameter/bob = %.2f' % bob, 'shader_parameter/ripple = %.2f' % ripple]
    if under:
        params += ['shader_parameter/under_tex = ExtResource("%d")' % (6 + 2 * glow), 'shader_parameter/has_under = true']
    out += ['', '[sub_resource type="CanvasTexture" id="ct"]', 'diffuse_texture = ExtResource("1")',
            'normal_texture = ExtResource("2")', 'texture_filter = 1', '',
            '[sub_resource type="ShaderMaterial" id="mat"]', 'shader = ExtResource("4")'] + params + \
           ['shader_parameter/rim_gain = 0.0']
    if glow:
        out += ['', '[sub_resource type="ShaderMaterial" id="glow"]', 'shader = ExtResource("6")'] + params + \
               ['shader_parameter/strength = %.1f' % (1.0 if theme == 'night' else 0.25)]
    out += ['', '[node name="%s" type="Sprite2D"]' % name.capitalize(), 'texture_filter = 1', 'material = SubResource("mat")',
            'texture = SubResource("ct")', 'centered = false', 'offset = Vector2(%d, %d)' % (-px, -py)]
    if glow:
        out += ['', '[node name="Glow" type="Sprite2D" parent="."]', 'texture_filter = 1', 'material = SubResource("glow")',
                'texture = ExtResource("5")', 'centered = false', 'offset = Vector2(%d, %d)' % (-px, -py)]
    return '\n'.join(out) + '\n'


def write_shaders(out):
    """Copy the sway and glow shaders with the shared wind code (templates/wind.gdshaderinc) inlined at //@WIND."""
    inc = open(os.path.join(TEMPL, 'wind.gdshaderinc')).read()
    for g in ('foliage.gdshader', 'foliage_glow.gdshader'):
        with open(os.path.join(out, g), 'w') as f:
            f.write(open(os.path.join(TEMPL, g)).read().replace('//@WIND', inc))


def build(out, name, seed=1, size=1.0, res='res://foliage/', stem=None):
    stem = stem or name
    cv, pivot, extra = species.PRESETS[name](seed, size)
    meta = cv.save(os.path.join(out, stem), pivot, dict(extra, species=name, seed=seed, scale=size,
                                                       wind=list(wind.SPECIES.get(name, (0.5, 0.0, 0.0)))))
    for theme in ('day', 'night'):
        suffix = '' if theme == 'day' else '_night'
        with open(os.path.join(out, stem + suffix + '.tscn'), 'w') as f:
            f.write(tscn(meta, stem, res, theme, (seed * 0.137) % 1.0))
    return cv, meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('names', nargs='*', default=['all'])
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--size', type=float, default=1.0)
    ap.add_argument('--res', default='res://foliage/')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    names = list(species.PRESETS) if a.names in ([], ['all']) else a.names
    write_shaders(a.out)
    for n in names:
        _, meta = build(a.out, n, a.seed, a.size, a.res)
        print(n, 'x'.join(map(str, meta['size'])), 'pivot', meta['pivot'], ' '.join(sorted(meta['files'])))


if __name__ == '__main__':
    main()
