"""hero.loop without Blender: whole-cycle terms close the seam, kick(T=...) wraps, win stays in 0..1, seam() catches a pop."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from hero import loop  # noqa: E402

T = 5.0
ok = True


def check(name, cond):
    global ok
    print(("ok   " if cond else "FAIL ") + name)
    ok &= bool(cond)


good = lambda t: {"a": loop.cyc(t, T, 3), "b": [loop.win(t, 1, 1.5, 2, 2.5), loop.kick(t, 4.6, 0.3, 2, 4, T)]}
bad = lambda t: {"a": math.sin(math.tau * 0.65 * t)}
check("seam of whole-cycle pose is 0", loop.seam(good, T) < 1e-9)
check("seam of a 0.65 Hz term pops", loop.seam(bad, T) > 1e-3)
check("kick with T wraps its tail across the seam", abs(loop.kick(0.0, 4.6, 0.3, 2, 4, T) - loop.kick(T, 4.6, 0.3, 2, 4, T)) < 1e-9
      and abs(loop.kick(0.2, 4.6, 0.3, 2, 4, T)) > 1e-3)
check("win stays in 0..1", all(0 <= loop.win(i / 100, 1, 1.5, 2, 2.5) <= 1 for i in range(500)))
check("flatten walks dicts, lists, tuples", loop.flatten({"x": (1, 2), "y": [3, {"z": 4}]}) == [1.0, 2.0, 3.0, 4.0])
sys.exit(0 if ok else 1)
