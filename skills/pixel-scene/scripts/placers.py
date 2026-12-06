#!/usr/bin/env python3
"""scene.json entries -> sprites, shadows, collision, lights, emitters; one placer per kind (new kind = one function)."""
import math

import flora
import props

FLOWERS = {'violet': (['V2', 'V4', 'V6'], (190, 120, 255)), 'pink': (['M0', 'M2', 'M3'], (255, 120, 200)),
           'gold': (['G1', 'G2', 'G3'], (255, 210, 120))}
BLOOMS = {'blue': ('N10', (120, 170, 255)), 'violet': ('V5', (190, 120, 255)), 'mint': ('T7', (120, 255, 210))}


class Placer:
    """Binds the graph and the foliage module; `place(kind, entry, i)` dispatches on the entry kind."""

    def __init__(self, g, fo):
        self.g, self.fo = g, fo

    def place(self, e, i):
        getattr(self, 'p_' + e['kind'])(e, i, *e['at'])

    def shade(self, name, rx, ry, x, y, seed, core=0.5):
        im, (px, py) = self.fo.shade(rx, ry, seed, core)
        self.g.image(name, im, x - px, y - py, 'shade')

    # foliage (drawn by pixel-foliage)
    def tree(self, t, i):
        g, fo = self.g, self.fo
        tx, ty = t['at']
        sc, seed, sp = t.get('scale', 1.0), t.get('seed', 11 + i), t['species']
        if sp == 'pine':
            P = fo.conifer(int(24 * sc), t.get('tiers', 5), seed)
            g.add(f'pine{i}', P, (P.w // 2, P.h - 6), tx, ty, sway=1.0, shape=('rect', tx - 4, ty - 3, 8, 5))
            self.shade(f'pshade{i}', 15 * sc, 6 * sc, tx + 4, ty - 1, seed)
            return
        tl = int(30 * sc)
        Tr, piv = fo.trunk(int(7 * sc) + 2, tl + 20, seed, rootlen=int(15 * sc))
        g.add(f'trunk{i}', Tr, piv, tx, ty, shape=('rect', tx - 8 * sc, ty - 6, 16 * sc, 8))
        cy = ty - tl - 32 * sc * 0.7
        fg = sp == 'fg'
        if sp == 'willow':
            C = fo.willow(int(50 * sc), int(34 * sc), seed + 100)
            g.add(f'canopy{i}', C, (C.w // 2, int(34 * sc) + 6), tx + 4, cy, layer='canopy', sway=1.0)
        else:
            bl = FLOWERS['pink'] if sp == 'blossom' else None
            C = fo.broadleaf(int((52 if fg else 57) * sc), int(38 * sc), seed + 100,
                             kind='fg' if fg else ('blossom' if bl else 'oak'), blossom=bl)
            g.add(f'canopy{i}', C, (C.w // 2, C.h // 2), tx + 4, cy, layer='fg' if fg else 'canopy', sway=1.0)
        if not fg:
            g.emitter('petals' if sp == 'blossom' else 'leaves', tx + 4, cy + 10 * sc, w=40 * sc, h=14 * sc,
                      **({'color': [255, 150, 210]} if sp == 'blossom' else {}))
            self.shade(f'tshade{i}', 40 * sc, 15 * sc, tx + 8, ty - 4, seed)
            for j, dx in enumerate((-11 * sc, 10 * sc)):
                S = fo.tuft(9, 8, 700 + i * 2 + j)
                g.add(f'roottuft{i}_{j}', S, (S.w // 2, S.h - 2), tx + dx, ty + 1 + j, sway=1.0)

    def p_shrub(self, e, i, x, y, kind='shrub'):
        rx, ry = e.get('r', [14, 9])
        flw = FLOWERS.get(e.get('flowers'))
        S = self.fo.shrub(int(rx * 1.3), int(ry * 1.3), e.get('seed', 160 + i), kind=kind, flowers=flw,
                          berries=kind == 'holly')
        self.g.add(f'bush{i}', S, (S.w // 2, S.h // 2 + ry // 2), x, y, sway=1.0,
                   shape=('ellipse', x, y - 2, rx * 0.8, ry * 0.5))
        if flw:
            self.g.emitter('petals', x, y - ry, w=rx, h=4, color=list(flw[1]))
        self.shade(f'bshade{i}', rx * 1.1, ry * 0.6, x + 2, y - 1, 160 + i, core=0.4)

    def p_holly(self, e, i, x, y):
        self.p_shrub(e, i, x, y, kind='holly')

    def p_fern(self, e, i, x, y):
        S = self.fo.fern(e.get('r', 11), e.get('seed', 140 + i))
        self.g.add(f'fern{i}', S, (S.w // 2, S.h - 4), x, y, sway=1.0)

    def p_tuft(self, e, i, x, y):
        wd, ht = e.get('size', [12, 12])
        S = self.fo.tuft(wd, ht, e.get('seed', 300 + i), bloom=BLOOMS.get(e.get('bloom')), heads=e.get('heads', False))
        self.g.add(f'tall{i}', S, (S.w // 2, S.h - 2), x, y, sway=1.0)

    def p_reeds(self, e, i, x, y):
        S = flora.reeds(e.get('n', 9), e.get('seed', 180 + i))
        self.g.add(f'reeds{i}', S, (S.w // 2, S.h - 2), x, y, sway=1.0)

    # props
    def p_mushrooms(self, e, i, x, y):
        self.g.add(f'shroom{i}', flora.mushrooms(e.get('seed', 60 + i)), (14, 18), x, y)
        self.g.light('point', x, y - 6, [90, 255, 200], 0.35, 54, 34, flicker=0.3)

    def p_lantern(self, e, i, x, y):
        S, piv, glass = props.lantern(e.get('seed', 40 + i))
        self.g.add(f'lantern{i}', S, piv, x, y, shape=('rect', x - 2, y - 2, 4, 3))
        self._warm(x - piv[0] + glass[0], y - piv[1] + glass[1], e)

    def p_stone_lantern(self, e, i, x, y):
        S, piv, glass = props.stone_lantern(e.get('seed', 12 + i))
        self.g.add(f'toro{i}', S, piv, x, y, shape=('rect', x - 5, y - 3, 10, 5))
        self._warm(x - piv[0] + glass[0], y - piv[1] + glass[1], e, energy=1.0, radius=70)

    def _warm(self, gx, gy, e, energy=1.3, radius=92):
        col = e.get('color', [255, 176, 96])
        self.g.light('point', gx, gy, col, e.get('energy', energy), e.get('radius', radius), 26, flicker=0.18)
        self.g.emitter('halo', gx, gy, color=[min(255, c + 14) for c in col], size=e.get('halo', 26))

    def p_hokora(self, e, i, x, y):
        S, piv, glow = props.hokora(e.get('seed', 13 + i))
        self.g.add(f'hokora{i}', S, piv, x, y, shape=('rect', x - 16, y - 8, 32, 9))
        gx, gy = x - piv[0] + glow[0], y - piv[1] + glow[1]
        self.g.light('point', gx, gy + 6, e.get('color', [255, 170, 80]), e.get('energy', 1.0), e.get('radius', 100), 20, flicker=0.25)
        self.g.emitter('motes', gx, gy - 4, w=10, h=6, color=[255, 200, 120])

    def p_gate(self, e, i, x, y):
        S, piv, posts = props.gate(e.get('seed', 11 + i), span=e.get('span', 32), hgt=e.get('height', 40))
        self.g.add(f'gate{i}', S, piv, x, y)
        for dx, _ in posts:
            self.g.collide.append(('rect', x + dx - 3, y - 3, 6, 4))

    def p_rune_stone(self, e, i, x, y):
        seed = e.get('seed', i + 1)
        S, piv = props.rune_stone(seed, hgt=e.get('height', 26 + (seed * 7) % 9), wd=10 + seed % 3)
        self.g.add(f'rune{i}', S, piv, x, y, shape=('rect', x - 5, y - 4, 10, 6))
        self.g.light('point', x, y - 14, e.get('color', [255, 70, 190]), 0.55, 34, 14, flicker=0.25)

    def p_ring_stones(self, e, i, x, y):
        """Rune stones on an ellipse: at = centre, r = radii, angles in degrees (0 = east, +y down)."""
        rx, ry = e['r']
        for k, ang in enumerate(e['angles']):
            a = math.radians(ang)
            self.p_rune_stone(dict(e, seed=k + 1), f'{i}_{k}', x + math.cos(a) * rx, y + math.sin(a) * ry)

    def p_dais(self, e, i, x, y):
        S, piv = props.dais_crystal()
        self.g.add(f'dais{i}', S, piv, x, y + 16, shape=('ellipse', x, y + 6, 26, 12))
        self.g.light('point', x, y - 22, [160, 84, 255], 1.8, 200, 46, flicker=0.12)
        self.g.light('point', x, y - 18, [255, 90, 200], 0.9, 80, 30, flicker=0.2)
        self.g.emitter('motes', x, y - 10, w=30, h=20)

    def p_campfire(self, e, i, x, y):
        S, piv = props.campfire()
        self.g.add(f'campfire{i}', S, piv, x, y, shape=('ellipse', x, y - 4, 11, 6))
        self.g.light('point', x, y - 10, [255, 128, 50], 2.0, 120, 22, flicker=0.45)
        self.g.emitter('fire', x, y - 5)
        for k, (dx, dy, ln) in enumerate(e.get('seats', [])):
            S, piv = props.log(ln, 4, 90 + k, moss=False)
            self.g.add(f'seat{i}_{k}', S, piv, x + dx, y + dy, shape=('rect', x + dx - ln / 2, y + dy - 7, ln, 7))

    def p_log(self, e, i, x, y):
        ln, rad = e.get('length', 40), e.get('radius', 5)
        S, piv = props.log(ln, rad, e.get('seed', 95 + i))
        self.g.add(f'log{i}', S, piv, x, y, shape=('rect', x - ln / 2, y - 2 * rad, ln, 2 * rad))

    def p_stump(self, e, i, x, y):
        rad = e.get('r', 6)
        S, piv = props.stump(rad, e.get('seed', 96 + i))
        self.g.add(f'stump{i}', S, piv, x, y, shape=('ellipse', x, y - 4, rad + 1, rad * 0.6))

    def p_pillar(self, e, i, x, y):
        S, piv = props.pillar(e.get('seed', 98 + i))
        self.g.add(f'pillar{i}', S, piv, x, y, shape=('rect', x - 7, y - 5, 14, 6))

    def p_signpost(self, e, i, x, y):
        S, piv = props.signpost(e.get('seed', 100 + i))
        self.g.add(f'sign{i}', S, piv, x, y, shape=('rect', x - 2, y - 4, 4, 4))

    def p_bridge(self, e, i, x, y):
        S, piv = props.bridge(span=e.get('span', 38), width=e.get('width', 20))
        self.g.add(f'bridge{i}', S, piv, x, y + e.get('width', 20) // 2 + 2, layer='bridge')

    def p_rock(self, e, i, x, y):
        rx, ry = e.get('r', [7, 5])
        S, piv = props.rock(rx, ry, e.get('seed', 120 + i), moss=e.get('moss', 0.5))
        self.g.add(f'rock{i}', S, piv, x, y, shape=None if e.get('walk') else ('ellipse', x, y - ry * 0.4, rx, ry * 0.6),
                   layer=e.get('layer', 'ysort'))

    def p_figure(self, e, i, x, y):
        S, piv = props.figure(e.get('seed', 200 + i), e.get('cloak', 'cloak'), e.get('staff', False))
        self.g.add(f'party{i}', S, piv, x, y, shape=('rect', x - 4, y - 3, 8, 4))

    def p_light(self, e, i, x, y):
        self.g.light(e.get('light', 'point'), x, y, e['color'], e['energy'], e['radius'], e.get('z', 20),
                     **{k: v for k, v in e.items() if k in ('flicker', 'phase')})


class PFPlacer(Placer):
    """Foliage from the pixel-foliage skill: one sprite per plant (crown, trunk, contact shadow), night albedo."""
    TREE = {'oak': 'oak', 'fg': 'oak', 'blossom': 'blossom', 'willow': 'willow', 'pine': 'conifer'}
    SIZE = 1.25

    def plant(self, name, preset, seed, size, x, y, shape=None, layer='ysort'):
        cv, piv, _ = self.fo.PRESETS[preset](seed, size)
        meta = cv.save(f'{self.g.out}/{name}', piv)
        f = meta['files']
        files = {'albedo': f['night'], 'normal': f['normal'], 'sway': f['sway']}
        if 'emissive' in f:
            files['emissive'] = f['emissive']
        self.g.add_files(name, files, meta['size'], piv, x, y, layer=layer, shape=shape, sway=1.0)
        return cv

    def tree(self, t, i):
        tx, ty = t['at']
        sc, sp = t.get('scale', 1.0), t['species']
        preset = self.TREE[sp] if self.TREE[sp] in self.fo.PRESETS else 'oak'
        self.plant(f'tree{i}', preset, t.get('seed', 11 + i), sc * self.SIZE, tx, ty, layer='fg' if sp == 'fg' else 'ysort',
                   shape=('rect', tx - 6 * sc, ty - 5, 12 * sc, 7))
        if sp not in ('fg', 'pine'):
            self.g.emitter('petals' if sp == 'blossom' else 'leaves', tx, ty - 60 * sc, w=40 * sc, h=14 * sc,
                           **({'color': [255, 150, 210]} if sp == 'blossom' else {}))

    def p_shrub(self, e, i, x, y, kind='bush'):
        rx, ry = e.get('r', [14, 9])
        preset = {'pink': 'hydrangea', 'violet': 'hydrangea'}.get(e.get('flowers'), kind)
        self.plant(f'bush{i}', preset if preset in self.fo.PRESETS else 'bush', e.get('seed', 160 + i), rx / 16, x, y,
                   shape=('ellipse', x, y - 2, rx * 0.8, ry * 0.5))

    def p_holly(self, e, i, x, y):
        self.p_shrub(e, i, x, y, kind='holly')

    def p_fern(self, e, i, x, y):
        self.plant(f'fern{i}', 'fern', e.get('seed', 140 + i), e.get('r', 11) / 12, x, y)

    def p_tuft(self, e, i, x, y):
        preset = 'meadow' if e.get('bloom') else ('tallgrass' if e.get('heads') else 'tuft')
        self.plant(f'tall{i}', preset if preset in self.fo.PRESETS else 'tuft', e.get('seed', 300 + i), 1.0, x, y)
