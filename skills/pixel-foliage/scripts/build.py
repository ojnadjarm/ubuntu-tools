#!/usr/bin/env python3
"""Build foliage files + Godot scenes. usage: build.py OUT [species ...|all] [--seed N] [--size F] [--res res://foliage/]"""
import argparse
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import export  # noqa: E402
import motion  # noqa: E402
import plants  # noqa: E402

TEMPL = os.path.join(HERE, '..', 'templates')


def build(out, name, seed=1, size=1.0, res='res://foliage/', stem=None):
    rig = plants.PRESETS[name](seed, size)
    trk = motion.track(rig)
    meta = export.save(rig, trk, os.path.join(out, stem or name), dict(species=name, seed=seed, scale=size), res)
    return rig, meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('names', nargs='*', default=['all'])
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--size', type=float, default=1.0)
    ap.add_argument('--res', default='res://foliage/')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    shutil.copy(os.path.join(TEMPL, 'foliage_anim.gd'), a.out)
    names = list(plants.PRESETS) if a.names in ([], ['all']) else a.names
    for n in names:
        _, m = build(a.out, n, a.seed, a.size, a.res)
        c = m['check']
        print(n, 'x'.join(map(str, m['size'])), 'frames', m['anim']['frames'], 'pieces', c['pieces'],
              'warped', c['px_warped'], 'ok' if c['ok'] else 'FAIL')


if __name__ == '__main__':
    main()
