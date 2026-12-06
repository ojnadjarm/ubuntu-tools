#!/bin/bash
# pixel-foliage selftest: 12 presets build every file, deterministic per seed, every piece keeps its shape every tick
# (0 warped px), loop seam and every tick step at most 1 px, chains unbroken, rest holds, Godot scene points at the atlas.
set -eu
S="$(cd "$(dirname "$0")/../scripts" && pwd)"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
python3 "$S/build.py" "$T/a" all --seed 3 >/dev/null
python3 "$S/build.py" "$T/b" all --seed 3 >/dev/null
python3 - "$T" "$S" <<'PY'
import sys, os, json
import numpy as np
from PIL import Image
T, S = sys.argv[1:3]
sys.path.insert(0, S)
import plants
bad = 0
for n in plants.PRESETS:
    for suf in ('.png', '_night.png', '_n.png', '_sheet.png', '_night_sheet.png', '_n_sheet.png', '.json', '.tscn',
                '_night.tscn'):
        p = os.path.join(T, 'a', n + suf)
        if not os.path.exists(p):
            print('FAIL missing', p); bad += 1; continue
        if open(p, 'rb').read() != open(os.path.join(T, 'b', n + suf), 'rb').read():
            print('FAIL not deterministic', n + suf); bad += 1
    m = json.load(open(os.path.join(T, 'a', n + '.json')))
    c, an = m['check'], m['anim']
    if c['px_warped']:
        print('FAIL warped pixels', n, c['px_warped']); bad += 1
    if c['seam_step'] > 1 or c['max_step'] > 1 or c['chain_gap'] > 1:
        print('FAIL step/seam/chain', n, c); bad += 1
    if c['moving'] == 0 or c['max_offset'] == 0:
        print('FAIL never moves', n); bad += 1
    if not 0.2 <= c['rest_share'] <= 0.85:
        print('FAIL rest hold share', n, c['rest_share']); bad += 1
    sh = Image.open(os.path.join(T, 'a', n + '_sheet.png'))
    w, h = m['size']
    if sh.size != (w * an['cols'], h * an['rows']) or max(an['seq']) >= an['frames'] or len(an['seq']) != 108:
        print('FAIL atlas layout', n); bad += 1
    a = np.array(Image.open(os.path.join(T, 'a', n + '.png')))
    if (a[..., 3] == 255).sum() < 40:
        print('FAIL empty', n); bad += 1
    t = open(os.path.join(T, 'a', n + '.tscn')).read()
    if 'hframes = %d' % an['cols'] not in t or 'foliage_anim.gd' not in t:
        print('FAIL tscn', n); bad += 1
import motion, checks
c = checks.check(rig := plants.oak(1352, 1.75), motion.track(rig))  # agent-world oak variant 1 (T714)
if not c['ok']:
    print('FAIL oak seed 1352 size 1.75', c); bad += 1
if not os.path.exists(os.path.join(T, 'a', 'foliage_anim.gd')):
    print('FAIL no foliage_anim.gd'); bad += 1
print('SELFTEST', 'ok' if not bad else 'FAIL %d' % bad, len(plants.PRESETS), 'presets')
sys.exit(1 if bad else 0)
PY
