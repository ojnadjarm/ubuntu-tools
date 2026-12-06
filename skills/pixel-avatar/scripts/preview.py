#!/usr/bin/env python3
"""Fast look at one anim: every frame x 4 directions (rows down/left/right/up), nearest x zoom, one PNG."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import sys, time, argparse, importlib
from multiprocessing import Pool
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from core import render, overlay
from build import DIRS, CELL, PIV, SCALE


def job(a):
    name, anim, f, dname, y = a
    core.set_pitch(22.0)
    mod = importlib.import_module(name)
    m, mats = mod.build(anim, f)
    o = render(m, mats, CELL, CELL, PIV, SCALE * getattr(mod, 'SIZE', 1.0), y)
    overlay(o, m, None)
    return a, o['rgba']


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--src', required=True); ap.add_argument('--zoom', type=int, default=2)
    ap.add_argument('name'); ap.add_argument('anim'); ap.add_argument('out')
    a = ap.parse_args(); sys.path.insert(0, os.path.abspath(a.src))
    n = importlib.import_module(a.name).ANIMS[a.anim]; t = time.time()
    with Pool(max(1, (os.cpu_count() or 2) - 2)) as pool:
        res = pool.map(job, [(a.name, a.anim, f, d, y) for d, y in DIRS for f in range(n)], chunksize=1)
    sheet = Image.new('RGBA', (CELL * n, CELL * 4), (24, 30, 58, 255))
    for (_, _, f, d, _), rgba in res:
        im = Image.fromarray(rgba, 'RGBA'); sheet.paste(im, (f * CELL, [x[0] for x in DIRS].index(d) * CELL), im)
    sheet.resize((sheet.width * a.zoom, sheet.height * a.zoom), Image.NEAREST).save(a.out)
    print('ok %.1fs' % (time.time() - t))
