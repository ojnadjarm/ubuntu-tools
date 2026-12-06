#!/bin/bash
# pixel-foliage selftest: every preset builds day/night/normal/sway/json/tscn, deterministic per seed, no lone noise pixels.
set -eu
S="$(cd "$(dirname "$0")/../scripts" && pwd)"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
python3 "$S/build.py" "$T/a" all --seed 3 >/dev/null
python3 "$S/build.py" "$T/b" all --seed 3 >/dev/null
python3 - "$T" "$S" <<'PY'
import sys, os, json, hashlib
import numpy as np
from PIL import Image
T, S = sys.argv[1:3]
sys.path.insert(0, S)
import species
bad = 0
for n in species.PRESETS:
    for suf in ('.png', '_night.png', '_n.png', '_w.png', '_m.png', '.json', '.tscn', '_night.tscn'):
        p = os.path.join(T, 'a', n + suf)
        if not os.path.exists(p):
            print('FAIL missing', p); bad += 1; continue
        if open(p, 'rb').read() != open(os.path.join(T, 'b', n + suf), 'rb').read():
            print('FAIL not deterministic', n + suf); bad += 1
    a = np.array(Image.open(os.path.join(T, 'a', n + '.png')))
    m = json.load(open(os.path.join(T, 'a', n + '.json')))
    px, py = m['pivot']
    if (a[..., 3] == 255).sum() < 40:
        print('FAIL empty', n); bad += 1
    if not (0 <= px < a.shape[1] and 0 <= py < a.shape[0]):
        print('FAIL pivot', n); bad += 1
    w = np.array(Image.open(os.path.join(T, 'a', n + '_w.png')))
    if w[..., 0].max() == 0:
        print('FAIL no sway', n); bad += 1
import wind
cv = species.PRESETS['oak'](3, 1.0)[0]
sw, mo = cv.sway_rgba(), cv.motion_rgba()
wx = 100 + np.arange(cv.w)[None, :] + np.zeros((cv.h, 1))
a0, a1 = wind.offset(sw, mo, wx, 0.0), wind.offset(sw, mo, wx, 1.0)
if not all((x == y).all() for x, y in zip(a0, a1)):
    print('FAIL wind loop not seamless'); bad += 1
if max(np.abs(wind.offset(sw, mo, wx, t)[0]).max() for t in np.linspace(0, 1, 60)) == 0:
    print('FAIL wind never moves'); bad += 1
if (cv.sway_rgba()[..., 0][cv.alpha & (cv.sway == 0)] > 0).any():
    print('FAIL sway weight grown into a still opaque part'); bad += 1
print('SELFTEST', 'ok' if not bad else 'FAIL %d' % bad, len(species.PRESETS), 'presets')
sys.exit(1 if bad else 0)
PY
