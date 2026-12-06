---
name: pixel-foliage
description: Make AAA pixel-art foliage the T715 way - trees (oak, willow, conifer, blossom), shrubs (bush, holly, hydrangea), fern, grass tufts (tuft, tallgrass, meadow) and glowing night flora, each a rig of rigid pixel pieces (leaf clusters of big readable leaves with a lit half and a dark lower edge, loose edge leaves, blade/frond/strand links, falling leaves and petals) moved by a travelling gust in whole-pixel steps with rest holds, baked to sprite atlases (day, night, normal, emissive) plus .json and Godot .tscn that pick the frame by time and world x - no displacement shader, every piece keeps its shape every frame (checked). Use for "tree sprite", "foliage", "bush", "fern", "grass tuft", "pixel tree", "sway", "wind", "canopy", "flora", "leaves moving", "falling leaves", a map that needs vegetation (pixel-scene calls this). Not for characters (pixel-avatar) or whole maps/tiles (pixel-scene).
---

> Opt-in image model (T1632): create / draw / design / represent = make it yourself by code; an image model only when the requester asks for an AI image; a generated image is a concept, never the delivered asset.

# pixel-foliage: rigid-piece rigs -> baked wind atlases -> Godot scenes

Origin: T715 (rebuilt from zero after the owner rejected T710/T713: "hot air animation", "I don't see leaf").
Guide: `guide pixel-foliage`. Design: `~/agent-work/research/2026-10-20/T715/` (RESEARCH.md, ARCH.md, rounds/CRITIQUE.md).
The old displacement method lives in `legacy/` (scripts, shaders, selftest, old SKILL as README.md). `scripts/species.py`
is only a shim that re-exports the legacy `PRESETS` for pixel-scene's `foliage_bridge`; new code imports `plants`.

## Workflow
```bash
S=~/.claude/skills/pixel-foliage/scripts
python3 $S/preview.py /tmp/b.png oak fern --seed 4 --size 1.2     # x1 | x3 | x8 crop, day + night, 6 wind ticks (<1 s)
python3 $S/build.py <godot>/foliage oak fern tuft --seed 4 --size 1.2 --res res://foliage/   # files + .tscn + foliage_anim.gd
python3 $S/sheet.py ~/drop/<T>                                    # leaf boards x3/x8 day+night + 9 s wind MP4 x3
~/.claude/skills/pixel-foliage/tests/selftest.sh                  # 12 presets, deterministic, 0 warped px, 1 px steps
```
1. Pick a preset; change only seed and size first. The seed moves clusters and leaves, never the style.
2. A new plant is one builder in `plants.py` returning `Builder(...).finish()`: a static base piece (shadow, trunk,
   limbs), `b.cluster(...)` for leaf clusters (each gets loose edge leaves), `_chain_curve(...)` for blades, fronds and
   strands, `b.faller(...)` for leaves that detach. Register it in `PRESETS`.
3. Leaf shapes are profiles in `leafart.SHAPES` (`oak`, `round`, `blade`, `holly`, `broad`, `petal`); small stamps
   (`cherry`, `floret`, `hydra`, `berry`, `bell`) are strings in `leafart.flower`.
4. Colours come only from `palette.py` ramps (7 levels; the T710 colours, so maps keep their look).
5. Judge every change on the x3 board (that is game scale: 640x360 at 1080p) and the 9 s loop, never only at x8.

## Rules (measured in T715, see the guide)
- Motion is rigid: a piece is blitted at a whole-pixel offset or swapped for a keyed pose. No shader or resample may
  move a pixel inside a piece. `checks.shape_identity` must report 0 warped px.
- Leaves need 7-9 px length at size 1, a lit half (+1), a shaded half, a dark lower/right edge (level 1) and a 1 px
  stem. Clusters are painted bottom-up so each upper leaf's dark edge separates it from the one below.
- Fewer, bigger leaves: ~200 on an oak (T713 had ~400 glyphs of 3-5 px that merged into texture).
- Gaps: back clusters two levels darker, limbs visible between front clusters, edge leaves stick out of the crown.
- Wind = 3 uneven gusts per 9 s loop travelling +x at 120 px/s; springs per limb and per cluster with in-gust
  turbulence; quantised with hysteresis; at most 1 px per 1/12 s step; 27-71% of ticks at the rest pose.
- Hierarchy: cluster offset = limb spring + cluster spring; edge leaves ride their cluster and swap poses (rest,
  tilted, underside) only above their gust threshold; chain links follow the tip by (k/n)^1.4, never 2 px from a neighbour.
- Night rim only on the upper 55% of the closed silhouette at 60% strength; trunks and thin parts get none.

## Presets
| Preset | Kind | Pieces | Notes |
|---|---|---|---|
| `oak` | tree 112x100 | 35 | 9 front + 7 back clusters of 8x5 almond leaves, 16 edge leaves, 3 falling leaves |
| `willow` | tree 112x98 | 85 | dark back layer + dense dome of blade clusters, 14 hanging strands (24-44 px, 7 px links) trailing up to 5 px |
| `conifer` | tree 62x88 | 8 | 6 tiers of drooping needle sprays; top tiers sway most, night rim only on the top tier |
| `blossom` | tree 112x100 | 38 | 5-petal cherry flowers among round leaves, 6 petals fall |
| `bush` / `holly` / `hydrangea` | shrub 52x38 | ~15 | round leaves; holly leaves + berries; broad leaves + 4x4 flower heads |
| `fern` | ground 58x38 | ~30 | 5 fronds as chains of ladder leaflets |
| `tuft` / `tallgrass` / `meadow` | ground 24-30 px | ~20-38 | blades in 4 px links; seed heads; floret flowers |
| `glowflora` | ground 44x32 | 11 | glowing caps (static) + 2 moonbells on stalk chains; `_e` drives the glow |
| `reed` | ground 24x40 | ~11 | cattail clump: 10 tall blades in 4 px links, brown heads on every other blade |

## Outputs (per plant, pivot = ground point)
- Kept from T710: `<n>.png` (day albedo, rest pose), `<n>_night.png`, `<n>_n.png` (OpenGL normal), `<n>_e.png` when it
  glows, `<n>.json` (`size, pivot, files, kind, species, seed, scale`), `<n>.tscn`, `<n>_night.tscn`. A static consumer
  that only reads the stills keeps working.
- New: `<n>_sheet.png`, `<n>_night_sheet.png`, `<n>_n_sheet.png`, `<n>_e_sheet.png`: atlases of the unique wind frames,
  `cols` x `rows` cells of `size`. json `anim = {fps 12, period 9, speed 120, frames, cols, rows, seq}`: `seq[tick]` is
  the atlas cell for each of the 108 ticks. json `check` holds the rigidity proof.
- Godot: the `.tscn` is a Sprite2D (CanvasTexture albedo + normal atlas, `hframes`/`vframes`, `offset = -pivot`) with
  `foliage_anim.gd` (copied next to the files): `frame = seq[floor((t + time_offset - global_position.x / speed) * fps) mod 108]`,
  and a `Glow` child (additive, unshaded) on the emissive atlas. A scene that builds sprites in code sets the same fields
  (see the T715 scene `main.gd` `_sprite`).
- Dropped: `_w`, `_m`, `_u` maps and `foliage.gdshader` (displacement). Maps still on them: `legacy/scripts` (pixel-scene gets them through the `species.py` shim).
- In a lit night scene (CanvasModulate + lights) feed the DAY atlas; the night atlas is pre-graded.
