"""Shared entry for a shot script: parse argv after --, build, key the loop, add the look, render stills or the sequence."""
import argparse
import sys

import bpy

from . import look as K
from . import loop
from . import prims as P


def args(extra=None):
    ap = argparse.ArgumentParser(prog="shot.py")
    ap.add_argument("prefix", help="output path prefix, e.g. frames/final/f_")
    ap.add_argument("--stills", default="", help="comma frame list: render only these")
    ap.add_argument("--size", type=int, default=1080, help="short side in px")
    ap.add_argument("--aspect", default="1:1", choices=sorted(K.ASPECTS))
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--raytrace", action="store_true")
    ap.add_argument("--shutter", type=float, default=0.5, help="motion blur shutter, 0 = off")
    ap.add_argument("--frames", default="", help="a-b subrange of the loop")
    ap.add_argument("--concept", default="", help="free variant name handed to build()")
    for flag, kw in (extra or {}).items():
        ap.add_argument(flag, **kw)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return ap.parse_args(argv)


def run(build, pose, apply, T, fps=30, extra=None):
    """build(scene, a) -> ctx (may hold 'look': kwargs); pose(t) -> dict; apply(ctx, p, key, t) sets and keys values."""
    a = args(extra)
    gap = loop.seam(pose, T)
    print(f"SEAM {gap:.6f}" + ("  <- loop pops: a periodic term is not whole cycles per T" if gap > 1e-3 else ""))
    scene = P.reset()
    res = K.resolution(a.size, a.aspect)
    K.render_settings(scene, res, a.samples, fps=fps, shutter=a.shutter, raytrace=a.raytrace,
                      depth="16" if not a.stills else "8")
    ctx = build(scene, a)
    n = loop.key_loop(fps, T, pose, lambda p, key, t: apply(ctx, p, key, t))
    first, last = (int(x) for x in a.frames.split("-")) if a.frames else (1, n)
    scene.frame_start, scene.frame_end = first, last
    K.look(scene, res, **ctx.get("look", {}))
    if a.stills:
        for f in (int(x) for x in a.stills.split(",")):
            scene.frame_set(f)
            scene.render.filepath = f"{a.prefix}{f:04d}.png"
            bpy.ops.render.render(write_still=True)
    else:
        scene.render.filepath = a.prefix
        bpy.ops.render.render(animation=True)
