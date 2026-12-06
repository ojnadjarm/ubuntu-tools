#!/usr/bin/env python3
"""Render avatar modules to Godot sheets: albedo, normal (OpenGL y-up), emissive mask, glow albedo, portraits, layout.json."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import sys, json, time, argparse, importlib, numpy as np
from multiprocessing import Pool
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from core import render, overlay, normal_map, project

DIRS = [('down', 0.0), ('left', -np.pi / 2), ('right', np.pi / 2), ('up', np.pi)]
CELL, PIV, SCALE, PCELL = 96, (48, 88), 1.12, 96


def job(args):
    name, anim, f, dname, yaw = args
    t = time.process_time()
    core.set_pitch(22.0)
    mod = importlib.import_module(name); mod.HI = False
    m, mats = mod.build(anim, f)
    sc = SCALE * getattr(mod, 'SIZE', 1.0)
    o = render(m, mats, CELL, CELL, PIV, sc, yaw)
    overlay(o, m, None)
    glow = None
    if getattr(m, 'glow', None):
        x, y, _ = project(m.glow[0], o['R'], PIV, sc)
        glow = [round(float(x), 1), round(float(y), 1), round(float(m.glow[1]), 2)]
    return args, o['rgba'], normal_map(o), (o['emis'] * 255).astype(np.uint8), glow, time.process_time() - t


def pjob(args):
    name, f = args
    t = time.process_time()
    mod = importlib.import_module(name); mod.HI = True
    core.set_pitch(8.0)
    m, mats = mod.build(*mod.PORTRAIT[f])
    sc, cy = mod.PFRAME
    o = render(m, mats, PCELL, PCELL, (PCELL / 2 + 4, PCELL * cy + mod.HEAD_Y * sc), sc, 0.38, ss=2)
    overlay(o, m, None)
    return args, o['rgba'], normal_map(o), time.process_time() - t


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--src', required=True, help='dir holding the character modules (<name>.py)')
    ap.add_argument('--out', required=True)
    ap.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument('names', nargs='+')
    a = ap.parse_args()
    sys.path.insert(0, os.path.abspath(a.src)); os.makedirs(a.out, exist_ok=True)
    t0 = time.time(); jobs = []; layout = {}
    for c in a.names:
        mod = importlib.import_module(c); row = 0; layout[c] = {}
        for anim, n in mod.ANIMS.items():
            for dname, yaw in DIRS:
                e = layout[c]['%s_%s' % (anim, dname)] = {'row': row, 'frames': n}
                g = getattr(mod, 'GAIT', None)
                if anim == 'walk' and g:
                    e['step_px'] = round(2 * g['stride'] / g.get('stance', 0.6) / n * SCALE * getattr(mod, 'SIZE', 1.0), 2)
                for f in range(n):
                    jobs.append((c, anim, f, dname, yaw))
                row += 1
    with Pool(a.jobs) as pool:
        res = pool.map(job, jobs, chunksize=1)
        pres = pool.map(pjob, [(c, f) for c in a.names for f in range(4)])
    for c in a.names:
        rows = max(v['row'] for v in layout[c].values()) + 1
        cols = max(v['frames'] for v in layout[c].values())
        alb = Image.new('RGBA', (CELL * cols, CELL * rows)); nrm = Image.new('RGBA', alb.size); em = Image.new('L', alb.size, 0)
        for (cc, anim, f, dname, yaw), rgba, nm, emis, glow, _ in res:
            if cc != c: continue
            key = '%s_%s' % (anim, dname); r = layout[c][key]['row']
            if glow: layout[c][key].setdefault('glow', {})[f] = glow
            for im, arr, mode in ((alb, rgba, 'RGBA'), (nrm, nm, 'RGBA'), (em, emis, 'L')):
                im.paste(Image.fromarray(arr, mode), (f * CELL, r * CELL))
        ga = np.array(alb); ga[np.array(em) == 0] = 0
        Image.fromarray(ga, 'RGBA').save('%s/%s_g.png' % (a.out, c))
        alb.save('%s/%s.png' % (a.out, c)); nrm.save('%s/%s_n.png' % (a.out, c)); em.save('%s/%s_e.png' % (a.out, c))
        ps = Image.new('RGBA', (PCELL * 4, PCELL)); pn = Image.new('RGBA', ps.size)
        for (cc, f), rgba, nm, _ in pres:
            if cc != c: continue
            ps.paste(Image.fromarray(rgba, 'RGBA'), (f * PCELL, 0)); pn.paste(Image.fromarray(nm, 'RGBA'), (f * PCELL, 0))
        ps.save('%s/%s_portrait.png' % (a.out, c)); pn.save('%s/%s_portrait_n.png' % (a.out, c))
    lp = a.out + '/layout.json'
    old = json.load(open(lp)) if os.path.exists(lp) else {}
    old.update({c: {'cell': CELL, 'pivot': PIV, 'anims': layout[c]} for c in a.names})
    json.dump(old, open(lp, 'w'), indent=1)
    cpu = sum(r[-1] for r in res) + sum(r[-1] for r in pres)
    print('frames %d portraits %d wall %.0fs cpu %.0fs' % (len(res), len(pres), time.time() - t0, cpu))


if __name__ == '__main__':
    main()
