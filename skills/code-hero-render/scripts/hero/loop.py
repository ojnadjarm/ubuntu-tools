"""Loop-safe animation: easing windows, damped kicks, whole-cycle waves, per-frame keying to N+1 and a seam check."""
import math

TAU = math.tau


def ss(a, b, t):
    x = min(1.0, max(0.0, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)


def win(t, a, b, c, d):
    """0 before a, eases to 1 by b, holds, eases back to 0 between c and d."""
    return ss(a, b, t) * (1 - ss(c, d, t))


def lerp(a, b, k):
    return a + (b - a) * k


def kick(t, t0, amp, hz, damp, T=None):
    """Damped sine from t0; with T, the tail of the previous loop is added so a late kick crosses the seam cleanly."""
    def one(dt):
        return 0.0 if dt < 0 else amp * math.exp(-damp * dt) * math.sin(TAU * hz * dt)
    return one(t - t0) + (one(t + T - t0) if T else 0.0)


def cyc(t, T, k, phase=0.0):
    """sin with k whole cycles per loop (k int): the only safe periodic term."""
    return math.sin(TAU * k * t / T + phase)


def drift(items, t, T):
    """Bob a field (stage.field output) on z, one cycle per loop each."""
    for o, z0, amp, ph in items:
        o.location.z = z0 + amp * math.sin(TAU * t / T + ph)


def flatten(v, out=None):
    out = [] if out is None else out
    if isinstance(v, dict):
        for k in sorted(v):
            flatten(v[k], out)
    elif isinstance(v, (list, tuple)):
        for x in v:
            flatten(x, out)
    elif isinstance(v, (int, float)):
        out.append(float(v))
    return out


def seam(pose, T):
    """Largest |pose(T) - pose(0)| over every number in the pose dict; > 1e-3 means the loop pops."""
    a, b = flatten(pose(0.0)), flatten(pose(T))
    return max((abs(x - y) for x, y in zip(a, b)), default=0.0)


class Keyer:
    """Sets and keys values per frame; `obj` paths (location, rotation_euler, scale) and node sockets."""

    def __init__(self):
        self.f = 1

    def __call__(self, obj, path, value=None, index=-1):
        """Set obj.path (or one index of it) to value when given, then key it on the current frame."""
        if value is not None:
            setattr(obj, path, value) if index < 0 else getattr(obj, path).__setitem__(index, value)
        obj.keyframe_insert(path, index=index, frame=self.f)

    def socket(self, sock, value):
        """A node input or a Value node output (default_value)."""
        sock.default_value = value
        sock.keyframe_insert("default_value", frame=self.f)


def linearize():
    """Every fcurve key LINEAR. Blender 5 dropped Action.fcurves: walk layers -> strips -> channelbags (T1417 finding)."""
    import bpy
    n = 0
    for a in bpy.data.actions:
        for layer in a.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for k in fc.keyframe_points:
                            k.interpolation = "LINEAR"
                            n += 1
    return n


def key_loop(fps, T, pose, apply):
    """apply(p, key, t) for frames 1..N+1 (frame N+1 == frame 1 keeps motion blur right at the seam); returns N."""
    n = int(round(T * fps))
    key = Keyer()
    for f in range(1, n + 2):
        key.f = f
        t = (f - 1) / fps
        apply(pose(t), key, t)
    linearize()
    return n
