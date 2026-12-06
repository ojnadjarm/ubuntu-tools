#!/bin/bash
# pixel-avatar selftest: gait invariants, one lit frame with a normal map, hands (size, no orphans), new-avatar refuses overwrites.
set -eu
D=$(cd "$(dirname "$0")/.." && pwd); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
"$D/scripts/new-avatar" probe "$T" >/dev/null
if "$D/scripts/new-avatar" probe "$T" 2>/dev/null; then echo "FAIL overwrite allowed"; exit 1; fi
cd "$D/scripts" && python3 - "$T" <<'PY'
import sys, numpy as np
sys.path.insert(0, sys.argv[1])
from rig import gait, follow, root_path
import core, probe
kw = probe.GAIT
for f in range(8):
    g = gait(f / 8, **kw)
    assert -kw['bob_amp'] - 1e-9 <= g['b'] <= 1e-9, 'bob out of range'
    assert any(abs(y) < 1e-9 for _, y, _ in g['feet']), 'no planted foot at frame %d' % f
a, b = follow(root_path(**kw), 2.0, 0.3, 0.0), follow(root_path(**kw), 2.0, 0.3, 1.0)
assert np.allclose(a, b, atol=0.05), 'follow() not periodic'
m, mats = probe.build('walk', 0)
o = core.render(m, mats, 96, 96, (48, 88), 1.12, np.pi / 2)
core.overlay(o, m, None); n = core.normal_map(o)
px = int((o['rgba'][..., 3] > 0).sum())
assert 400 < px < 4000, 'sprite pixel count %d' % px
assert n.shape == (96, 96, 4) and (n[..., 3] > 0).sum() == px, 'normal map alpha differs from albedo'
from core import _nb
for anim, f in (('idle', 0), ('wave', 3)):
    m, mats = probe.build(anim, f); o = core.render(m, mats, 96, 96, (48, 88), 1.12, 0.0)
    hm = (o['pm'] == o['names'].index('hand')) & o['opaque']
    nb = sum(_nb(hm, dy, dx, False).astype(int) for dy, dx in ((1, 0), (0, 1), (-1, 0), (0, -1)))
    assert hm.sum() >= 12, 'hands too small: %d px in %s %d' % (hm.sum(), anim, f)
    assert not (hm & (nb == 0)).any(), 'orphan hand pixel in %s %d' % (anim, f)
print('PASS pixel-avatar selftest: %d px, hands ok' % px)
PY
