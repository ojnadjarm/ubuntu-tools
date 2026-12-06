"""Hero loop starter: one subject on the T1415 stage; copy to ~/agent-work/motion/<T>/<name>/shot.py and replace subject().

blender -b --factory-startup -P shot.py -- <prefix> [--concept neon|dusk|studio] [--stills 1,45] [--size N] [--aspect 1:1|16:9]
"""
import math
import os
import sys

sys.path.insert(0, os.path.expanduser(os.environ.get("HERO_LIB", "~/.claude/skills/code-hero-render/scripts")))
from hero import cli, loop, stage  # noqa: E402
from hero import look as K  # noqa: E402
from hero import materials as M  # noqa: E402
from hero import prims as P  # noqa: E402
from hero.loop import cyc, kick, win  # noqa: E402

T, FPS = 4.0, 30
ACCENT_A, ACCENT_B = stage.CYAN, stage.CORAL


def subject():
    """A ceramic pebble with a glass visor and two emissive eyes; returns the named pivots apply() animates."""
    shell, visor, eye = M.ceramic(), M.glass_matrix(dots=ACCENT_B), M.emissive("eye", ACCENT_B, 30)
    root = P.empty("root")
    P.rounded_box("shell", (1.2, 0.95, 1.0), 0.34, shell, (0, 0, 0), root)
    P.sphere("visor", 0.5, visor, (0, -0.4, 0.05), (0.95, 0.35, 0.6), root)
    P.torus("frame", 0.48, 0.03, M.matte(), (0, -0.41, 0.05), (math.pi / 2, 0, 0), root).scale = (1, 0.62, 1)
    eyes = [P.rounded_box(f"eye{s}", (0.14, 0.04, 0.26), 0.06, eye, (s * 0.2, -0.56, 0.06), root) for s in (-1, 1)]
    stage.eyelight(ACCENT_B, root, (0, -1.0, 0.1))
    return {"root": root, "eyes": eyes, "eye": eye}


def build(scene, a):
    concept = a.concept or "neon"
    p = stage.PRESETS[concept]
    stage.world(scene, p["zenith"], p["horizon"], p["world"], p["fog"], p["fog_color"])
    stage.rig(concept, ACCENT_A, ACCENT_B, floor_z=-1.2)
    stage.floor(p["floor"], z=-1.2)
    stage.halo((ACCENT_B, ACCENT_A))
    r = subject()
    r["field"] = stage.code_glyphs(count=40)
    focus = P.empty("focus", (0, -0.5, 0.05))
    r["cam"] = K.camera((0, -6.4, 0.9), P.empty("aim", (0, 0, 0.0)), lens=70, fstop=0.45, focus=focus)
    return r


def pose(t):
    """Everything as a function of t; periodic terms use whole cycles per T (cyc), beats use win/kick."""
    blink = win(t, 1.5, 1.56, 1.6, 1.68)
    return {"z": 0.06 * cyc(t, T, 2), "rz": 0.12 * cyc(t, T, 1) + kick(t, 3.6, 0.05, 2.0, 5, T),
            "eye_h": 1 - 0.92 * blink, "glow": 26 + 8 * (0.5 + 0.5 * cyc(t, T, 2)),
            "cam": (0.25 * cyc(t, T, 1), -6.4, 0.9 + 0.05 * cyc(t, T, 1, 1.0))}


def apply(r, p, key, t):
    key(r["root"], "location", (0, 0, p["z"]))
    key(r["root"], "rotation_euler", (0, 0, p["rz"]))
    for e in r["eyes"]:
        key(e, "scale", (1, 1, p["eye_h"]))
    key.socket(M.strength_socket(r["eye"]), p["glow"])
    loop.drift(r["field"], t, T)
    for o, *_ in r["field"]:
        key(o, "location", index=2)
    key(r["cam"], "location", p["cam"])


cli.run(build, pose, apply, T, FPS)
