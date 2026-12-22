---
name: pixel-scene
description: Pixel-art map scenes in Godot. Use for pixel map, RPG map, game level, living scene, night map, shrine, river, waterfall, walkable map, collision map, scene loop video. Not plants (/pixel-foliage).
---

# pixel-scene

One `scene.json` becomes a lit, animated, walkable Godot map. Every key: `reference/scene-spec.md`.

```bash
S=~/.claude/skills/pixel-scene/scripts
$S/new-scene <work>/myscene [spec.json]             # scene.json (default templates/shrine.json) + godot/ runtime
python3 $S/build.py <work>/myscene/scene.json <work>/myscene/godot && python3 $S/preview.py <work>/myscene/godot /tmp/p.png 2   # ~8 s, unlit layout check
$S/render.sh <work>/myscene/godot still /tmp/s.png 120                  # one lit 1920x1080 frame (~10 s)
python3 $S/reach.py <work>/myscene/scene.json <work>/myscene/godot /tmp/s.png /tmp/walk.png   # exit 1 = a goal unreachable
$S/make-scene <work>/myscene ~/drop/<T>                                 # build + still + walker + 9 s loop MP4 (75 s wall)
```
1. Copy the template spec and change the layout in this order: `size`, `cliff`, `water`, `paths`, `plazas`, then `trees` and `props`, then `lights` and `look`.
2. Iterate on `preview.py` (unlit, 8 s) until the layout reads. Then render one lit still and read it. One PNG per change, never a loop of shots.
3. Run the walker check: every goal is reached, rivers only cross at `water.crossings`, the plateau only through `cliff.stairs`.
4. `make-scene` into the drop folder.

A new kind of prop is a generator in `props.py` plus a `p_<kind>` in `placers.py`. Trees and plants come from `/pixel-foliage`.

## What went wrong before

- Godot sometimes stalls at start under weston: `render.sh` tries 3 times.
- Lights multiply albedo: a light right inside a stone prop (stone lantern) washes it white; darken the prop (`det -0.14`) or lower `energy`/`radius`.
- Movie Maker frames are sRGB; `get_image()` stills here are fine because `hdr_2d=false` (T704's linear pitfall applies only with hdr_2d on).
- GPUParticles are not periodic: the loop is a 30-frame crossfade whose last frame equals the head (seam 0.89 vs 0.81 max step).
- A shrine light of 1.6/130 (energy/radius) with a moon pool of 2.0 blew the plaza white-green: 1.0/100 and 1.3/140 held.
- The tilt-shift (`look.dof`) blurs the top 14 %: keep tree crowns lower, or set it to 0.
