---
name: pixel-scene
description: Build lit, living pixel-art map scenes in Godot the T703/T709 way - one scene.json (paths, flagstone plazas, plateau cliff with stairs and waterfall, ponds/rivers, trees, props, lights, walker goals) -> terrain + prop generators (palette-locked sprites with normal, emissive and sway maps; foliage from /pixel-foliage) -> a Godot 4 project with Light2D + moon rim, particles, wind/water/waterfall/fog/god-ray shaders and collision polygons -> walker reachability check, still and seamless loop MP4 rendered under headless weston. Use for "map scene", "pixel map", "RPG map", "game level", "living scene", "night map", "shrine", "river", "waterfall", "T703 method", "walkable map", "collision map", "scene loop video". Not for single plants (pixel-foliage), characters (pixel-avatar) or title/key art (T704).
---

> Opt-in image model (T1632): create / draw / design / represent = make it yourself by code; an image model only when the requester asks for an AI image; a generated image is a concept, never the delivered asset.

# pixel-scene: scene.json -> lit, animated, walkable Godot map

Origin: T703 slice (Whispering Hollow), T707 foliage pass, T704 lighting techniques; generalised in T709. Guide: `guide pixel-scene`. Spec: `reference/scene-spec.md`.

## Workflow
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
4. `make-scene` to the drop folder; check `resp-check` on the page you write.

## Architecture
| Module | Role |
|---|---|
| `terrain.py` | ground sprite: grass/moss + AO under trees, worn paths, Voronoi flagstone plazas (curb, optional rune groove, `broken`), plateau + cliff face + stairs, ponds/streams + mud banks, tufts, decals |
| `props.py` / `flora.py` | non-foliage props: rune stone, dais crystal, lantern, stone lantern, torii gate, hokora shrine, campfire, log, stump, pillar, signpost, bridge, rock, placeholder figure; reeds, glowing mushrooms |
| `foliage_bridge.py` | trees/bushes/ferns/grass come only from `/pixel-foliage` (`species.PRESETS`); T707 `foliage.py` is the fallback (`PIXEL_SCENE_FOLIAGE=t707`) |
| `placers.py` | one `p_<kind>` per scene.json prop kind: sprite + collision + lights + emitters; `PFPlacer` maps species onto pixel-foliage |
| `graph.py` | nodes, collision shapes, lights, emitters -> `godot/art/built.json` |
| `textures.py` | `water.png` (flow, shore, mask), `fog.png`, `dapple.png` moon pool, `block_face/water.png`, waterfall node |
| `templates/godot/` | `main.gd` builds everything from built.json at runtime (no import step); shaders: sway, water, fall, fog, rays, post |

Open/closed: a new prop kind = one generator in `props.py` + one `p_<kind>` placer. Generators never know Godot; Godot never draws pixels.

## Knobs (scene.json, detail in reference/scene-spec.md)
| Knob | Effect |
|---|---|
| `period` | loop seconds (9); every shader is periodic in it, `make-scene` loops `period*30` frames |
| `look.ambient`, `look.moon` | CanvasModulate night tint, DirectionalLight2D moon colour/energy/height |
| `look.dof` | tilt-shift blur of the top/bottom bands; 0 keeps top crowns sharp (pixel-foliage pitfall) |
| `look.rays`, `moon_gap` | god-ray strength and origin (null = no rays, no moon dust) |
| `look.moon_reflect`, `look.waterline` | moon glitter point in still water; mirror line (default: top of the first pond) |
| `ground.*` | seed, base material, moss threshold, tuft count, petal/leaf decal rate and palette, flower pixels |
| `plazas[].runes / broken` | glowing groove colour; 0..1 share of missing flagstones and curb |
| `water.crossings` | rects cut out of the water block (bridges, fords) |
| `walker` | start, goals, radius (px) for `reach.py` |

## Costs and pitfalls (measured, details in the guide)
- Shrine template: build 8 s with pixel-foliage, still 10 s, full `make-scene` 74 s wall / 3.3 min CPU (brief budget 20 min).
- Godot sometimes stalls at start under weston: `render.sh` retries 3 times (one run cost 210 s instead of 74 s).
- Lights multiply albedo: a light right inside a stone prop (stone lantern) washes it white; darken the prop (`det -0.14`) or lower `energy`/`radius`.
- Movie Maker frames are sRGB; `get_image()` stills here are fine because `hdr_2d=false` (T704's linear pitfall applies only with hdr_2d on).
- GPUParticles are not periodic: the loop is a 30-frame crossfade whose last frame equals the head (seam 0.89 vs 0.81 max step).
- `pkill -f` patterns must be bracketed (`'[g]odot'`) or the hook kills your own shell.
