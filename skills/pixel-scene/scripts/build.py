#!/usr/bin/env python3
"""scene.json -> every texture plus art/built.json for the Godot project.
usage: build.py SCENE.json GODOT_DIR"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import foliage_bridge  # noqa: E402
import graph  # noqa: E402
import placers  # noqa: E402
import terrain  # noqa: E402
import textures  # noqa: E402


def main(spec_path, godot):
    t0 = time.time()
    spec = json.load(open(spec_path))
    W, H = spec['size']
    out = os.path.join(godot, 'art')
    api, fo, src = foliage_bridge.load(os.environ.get('PIXEL_SCENE_FOLIAGE'))
    G, masks = terrain.build(spec)
    g = graph.Graph(out, masks['top'] if spec.get('cliff') else None)
    files, _ = G.save(os.path.join(out, 'ground'), outline=False, band=0.5, dith=0.55, cluster=True)
    g.nodes.append(dict(name='ground', files=files, x=0, y=0, w=W, h=H, layer='ground', sort=-1000))
    p = (placers.PFPlacer if api == 'pf' else placers.Placer)(g, fo)
    for i, t in enumerate(spec.get('trees', [])):
        p.tree(t, i)
    for i, e in enumerate(spec.get('props', [])):
        p.place(e, i)
    textures.water(out, W, H, masks, terrain.streams(spec))
    textures.fog(out, W, H, masks, spec)
    textures.dapple(out)
    textures.blocks(out, W, H, masks, spec)
    textures.waterfall(g, masks, spec)
    for k, l in enumerate(spec.get('lights', [])):
        g.light(l['kind'], *l['at'], l['color'], l['energy'], l['radius'], l.get('z', 20),
                **{a: b for a, b in l.items() if a in ('flicker', 'phase')})
    pond_y = [y for pp in spec.get('water', {}).get('ponds', []) for _, y in pp]
    look = spec.get('look', {})
    g.save(size=[W, H], ambient=look.get('ambient', [46, 54, 108]),
           moon=look.get('moon', dict(color=[140, 180, 255], energy=0.5, height=0.6)),
           period=spec.get('period', 9.0), waterline=look.get('waterline', min(pond_y) if pond_y else -1),
           cliff=(spec.get('cliff') or {}).get('height', 0), moon_reflect=look.get('moon_reflect', [W - 40, H // 2]),
           moon_gap=spec.get('moon_gap'), rays=look.get('rays', 0.28), haze=look.get('haze', [0.1, 0.14, 0.27]),
           motes=look.get('motes', True), dof=look.get('dof', 1.0), falling=look.get('falling', [0.85, 0.45, 0.25]))
    print(f'BUILD nodes {len(g.nodes)} lights {len(g.lights)} collide {len(g.collide)} emit {len(g.emit)} '
          f'foliage {api} {src} {time.time() - t0:.1f}s')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
