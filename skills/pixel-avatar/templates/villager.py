"""TEMPLATE villager: tunic, belt, trousers, boots, short hair; idle / walk / talk / wave. Copy, rename, restyle."""
import numpy as np
from core import pat, Model, V, sphere, ellipsoid, cone, torus, inter, warp
from rig import mats, ik, gait, root_path, follow, foot, swing_hand, yaw, lag, TAU
from hands import add_hand

# 1. Palette: ramps from rig.RAMPS (dark -> light). kind: cloth (default), skin, metal, emis (goes to the emissive map).
MATS = mats(
    tunic=('red', {'wrap': 0.35, 'gamma': 1.15}), trim=('gold', {'kind': 'metal'}), trousers='navy',
    boot=('leather', {'bias': -1.0}), belt='strap', skin=('skin', {'kind': 'skin', 'bias': 0.4}),
    hair=('wood', {'wrap': 0.5, 'gamma': 0.9, 'bias': 0.3}), sleeve=('linen', {'wrap': 0.4}),
)
MATS['hand'] = dict(MATS['skin'], ao=0.25)    # hands: own material (selective outline), little AO so 4-5 px stay light
# 2. Rows of the sheet: anim -> frame count (4 directions each). The last one is the signature move.
ANIMS = {'idle': 6, 'walk': 8, 'talk': 4, 'wave': 6}
# 3. Walk personality: stride/lift/bob in model units (1 unit ~ 1.1 px), stance = share of the cycle a foot is planted.
GAIT = dict(stride=4.6, lift=2.6, bob_amp=1.4, sway=0.7, hip_yaw=0.16, sh_yaw=0.12, arm=0.42, stance=0.6, heel=0.55)
HI = False                       # True while rendering portraits (bigger eye/mouth stamps)
SIZE = 1.0                       # sprite scale multiplier
HAND = 1.2                       # hand size (hands.add_hand); 1.1-1.35 reads at 1x
HEAD_Y = 42.5                    # head centre height, frames the portrait
PORTRAIT = [('talk', 0), ('idle', 4), ('talk', 1), ('wave', 3)]   # talk, blink, open mouth, signature
PFRAME = (3.0, 0.5)              # portrait zoom, head centre as a share of the portrait height
EYE = {'k': '#2e1c22', 'w': '#f0d4cc', 'i': '#32447c', 'h': '#f2f6ff', 'l': '#a86a4a'}
EYE_HI = pat(['.kkkk.', 'kwiihk', '.wiiw.', '..ll..'], EYE, 3, 1)
EYE_HI_BLINK = pat(['......', 'kkkkkk', '.llll.'], EYE, 3, 1)
MOUTH_HI = {0: pat(['kkk'], {'k': '#7a4c34'}, 1, 0), 1: pat(['kkkk', '.kk.'], {'k': '#4c1631'}, 2, 0),
            2: pat(['.kkk.', 'krrrk', '.kkk.'], {'k': '#4c1631', 'r': '#8e2240'}, 2, 0)}


def pose(anim, f):
    """Every pose knob for one frame; build() only reads this dict."""
    n = ANIMS[anim]; ph = f / n
    p = dict(b=0.0, lean=0.0, sx=0.0, pyaw=0.0, syaw=0.0, head=V(0, 0, 0), hair=V(0, 0, 0), hem=V(0, 0, 0),
             rh=V(-7.6, 21.0, 1.2), lh=V(7.6, 21.0, 1.2), feet=[V(-2.8, 0, 0.3), V(2.8, 0, 0.3)], fpitch=(0.0, 0.0),
             mouth=0, blink=False, chest=0.0, rgrip='relaxed', lgrip='relaxed', rpalm=None, lpalm=None, rpoint=None, lpoint=None)
    if anim == 'idle':
        br = np.sin(TAU * ph)
        p['b'] = 0.35 * br; p['chest'] = 0.4 * br; p['sx'] = 0.3 * np.sin(TAU * ph + 0.6)
        p['head'] = V(0.2 * lag(ph, 1, 0.1), 0.25 * br, 0)
        p['hair'] = V(lag(ph, 0.3, 0.2), 0, lag(ph, 0.3, 0.25))
        p['blink'] = f == 4
    elif anim == 'walk':
        g = gait(ph, **GAIT); rp = root_path(**GAIT)
        (z0, y0, a0), (z1, y1, a1) = g['feet']
        p['b'] = g['b']; p['lean'] = 1.2; p['sx'] = g['sway']; p['pyaw'] = g['pyaw']; p['syaw'] = g['syaw']
        p['feet'] = [V(-2.8, y0, z0 + 0.4), V(2.8, y1, z1 + 0.4)]; p['fpitch'] = (a0, a1)
        p['rh'] = swing_hand(V(-7.6, 21.0, 1.2), V(-5.6, 33.5, 0.6), g['arms'][0])
        p['lh'] = swing_hand(V(7.6, 21.0, 1.2), V(5.6, 33.5, 0.6), g['arms'][1])
        hr = follow(rp, 2.4, 0.3, ph); hm = follow(rp, 2.0, 0.3, ph)
        p['hair'] = V(-0.8 * hr[0], 0.6 * hr[1], -0.4 - 0.8 * hr[2])
        p['hem'] = V(-0.8 * hm[0], 0, -0.3 - 0.8 * hm[2] - 0.5 * hm[1])
        p['head'] = V(-0.3 * g['sway'], 0.3 * (gait(ph - 0.06, **GAIT)['b'] - g['b']), 0.2)
    elif anim == 'talk':
        p['head'] = V(0, [0, -0.5, 0.1, -0.3][f], 0.3)
        p['mouth'] = [0, 1, 0, 2][f]
        p['rh'] = [V(-7, 26, 5.5), V(-8, 29, 6.5), V(-7.5, 27.5, 6), V(-8.5, 29.5, 5.5)][f]
        p['rgrip'] = 'open'; p['rpalm'] = V(0.3, 1, 0.2)
        p['b'] = [0, -0.2, 0.1, -0.1][f]
    elif anim == 'wave':
        # anticipation dip, raise, three waves with the hand leading the forearm, settle
        p['b'] = [0, -0.6, 0.3, 0.2, 0.3, 0.1][f]
        p['rh'] = [V(-7.6, 21, 1.2), V(-8.5, 24, 2.5), V(-11, 41, 3), V(-8, 43, 3.5), V(-12, 42, 3), V(-9, 36, 3)][f]
        p['head'] = V([0, 0, -0.4, 0.3, -0.4, 0][f], [0, -0.3, 0.2, 0.2, 0.2, 0][f], 0.4)
        p['mouth'] = [0, 0, 1, 2, 1, 0][f]
        p['sx'] = [0, 0.2, 0.5, 0.4, 0.5, 0.2][f]
        p['hair'] = V([0, 0.2, -0.3, 0.3, -0.3, 0][f], 0, 0)
        p['rgrip'] = ['relaxed', 'relaxed', 'open', 'open', 'open', 'relaxed'][f]
        p['rpalm'] = [None, None, V(0, 0, 1), V(0.3, 0, 1), V(-0.3, 0, 1), V(0.3, 0, 1)][f]
        p['rpoint'] = [None, None, V(-0.2, 1, 0), V(0.3, 1, 0), V(-0.4, 1, 0), V(0, 1, 0.3)][f]
    return p


def build(anim, f):
    """Signed-distance model of one frame in character space: +y up, +z forward (faces the 'down' camera), feet at y 0."""
    p = pose(anim, f)
    m = Model(); b = p['b']; ln = p['lean']; sx = p['sx']
    m.sel = {'hand'}                 # hand material: orphan clean-up + shadow-side outline
    for g, k in (('body', 1.1), ('leg', 0.8), ('head', 0.8), ('hair', 0.9)):
        m.group(g, k)
    pel = V(sx, 21.5 + b, 0)
    chest = V(0.6 * sx, 29.5 + b + 0.3 * p['chest'], 0.4 * ln)
    neck = V(0.4 * sx, 35.0 + b, 0.6 * ln)
    # legs: hip -> knee (2-bone IK) -> ankle, foot rolled over heel/toe
    for side, ft, fp in ((-1, p['feet'][0], p['fpitch'][0]), (1, p['feet'][1], p['fpitch'][1])):
        hip = pel + yaw(V(2.5 * side, -1.4, 0), p['pyaw'])
        ank, fc, fr = foot(ft, fp, 2.0, V(0, 1.2, 1.3), toe=2.8)
        kn = ik(hip, ank, 9.6, 9.6, V(0, 0.1, 1))
        m.add(cone(hip, kn, 2.6, 2.1), 'trousers', 'leg')
        m.add(cone(kn, ank, 2.1, 1.7), 'boot', 'leg')
        m.add(ellipsoid(fc, (1.8, 1.3, 2.8), rot=fr), 'boot', 'leg')
    # tunic: torso + flared skirt that trails (hem) and follows the legs
    hem = p['hem']; fz = 0.12 * (p['feet'][0][2] + p['feet'][1][2])

    def skirt_w(P):
        k = np.clip((pel[1] + 2 - P[:, 1]) / 9.0, 0, 1)
        return np.stack([hem[0] * k, 0 * k, (hem[2] + fz) * k], 1)

    def tunic_tex(P, mt):
        mt = mt.copy(); q = P - skirt_w(P)
        mt[q[:, 1] < pel[1] - 7.2] = 'trim'
        mt[(np.abs(q[:, 0] - 0.4 * sx) < 0.6) & (q[:, 2] > 2.0) & (q[:, 1] > pel[1] + 4)] = 'trim'
        return mt
    skirt = inter(cone(pel + V(0, 3, 0), pel + V(0, -6.5, 0.2), 4.6, 6.4), lambda P: (pel[1] - 8.0) - P[:, 1])
    m.add(warp(skirt, skirt_w), 'tunic', 'body', tunic_tex)
    m.add(ellipsoid(chest, (5.4, 6.4, 4.0)), 'tunic', 'body', tunic_tex)
    m.add(torus(pel + V(0, 1.8, 0.1), 4.9, 0.85), 'belt')
    m.stamps.append((pel + V(0, 1.8, 5.6), {(0, 0): '#f2c45a', (1, 0): '#b8862e', (0, 1): '#b8862e'}, V(0, 0, 1)))
    m.add(cone(neck + V(0, -2, 0), neck + V(0, 2.2, 0.2), 1.8, 1.7), 'skin', 'body')
    # arms: shoulder (counter-rotated) -> elbow (IK) -> hand
    for side, hand in ((-1, p['rh']), (1, p['lh'])):
        hand = hand + V(0, b * 0.6, 0)
        sh = V(0.4 * sx, 33.5 + b, 0.4 * ln) + yaw(V(5.6 * side, 0, 0), p['syaw'])
        el = ik(sh, hand, 6.4, 6.4, V(side * 0.5, -0.4, -1))
        m.add(sphere(sh, 2.5), 'tunic', 'body')
        m.add(cone(sh, el, 2.2, 1.9), 'sleeve', 'arm%d' % side)
        g = 'rgrip' if side < 0 else 'lgrip'
        wr = add_hand(m, el, hand, side, p[g], p[g[0] + 'palm'], size=HAND, cuff=('belt', 1.45), point=p[g[0] + 'point'])
        m.add(cone(el, wr, 1.9, 1.5), 'sleeve', 'arm%d' % side)
        m.group('arm%d' % side, 0.6)
    # head, hair, face stamps
    H = V(0.3 * sx, HEAD_Y + b, 0.8 * ln) + p['head']
    m.add(sphere(H, 6.0), 'skin', 'head')
    m.add(ellipsoid(H + V(0, -1.2, 6.0), (0.9, 1.2, 0.9)), 'skin', 'head')
    hr = p['hair']
    m.add(ellipsoid(H + V(0, 2.2, -1.2), (6.4, 4.8, 6.0)), 'hair', 'hair')
    m.add(ellipsoid(H + V(0.6, 4.0, 3.6) + hr * 0.3, (4.4, 1.6, 2.0)), 'hair', 'hair')
    m.add(ellipsoid(H + V(0, -1.5, -4.4) + hr, (5.0, 4.4, 2.6)), 'hair', 'hair')
    eye = {(0, 0): '#2e1c22', (0, 1): '#32447c'} if not p['blink'] else {(0, 0): '#7a4c34', (1, 0): '#7a4c34'}
    if HI:
        eye = EYE_HI_BLINK if p['blink'] else EYE_HI
    for s in (-1, 1):
        m.stamps.append((H + V(2.3 * s, 0.3, 5.6), eye, V(0.2 * s, 0, 1), s > 0))
    if HI:
        m.stamps.append((H + V(0, -3.4, 5.6), MOUTH_HI[p['mouth']], V(0, 0, 1)))
    elif p['mouth']:
        m.stamps.append((H + V(-0.4, -3.4, 5.7), {(0, 0): '#4c1631', (1, 0): '#4c1631'}, V(0, 0, 1)))
    m.glow = None                # or (point, strength 0..1, rgb) for a light Godot follows per frame
    return m, MATS
