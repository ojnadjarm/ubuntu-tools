---
name: pixel-foliage
description: Swaying pixel-art foliage. Use for tree sprite, pixel tree, bush, fern, grass tuft, sway, wind, canopy, flora, leaves moving, falling leaves. Not characters (/pixel-avatar), maps (/pixel-scene).
---

# pixel-foliage

He rejected two versions: "hot air animation" (pixels warped by a shader) and "I don't see leaf" (leaves too small). This one moves whole
pieces by whole pixels. `legacy/` serves only pixel-scene.

```bash
S=~/.claude/skills/pixel-foliage/scripts
python3 $S/preview.py /tmp/b.png oak fern --seed 4 --size 1.2     # x1 | x3 | x8 crop, day + night, 6 wind ticks (<1 s)
python3 $S/build.py <godot>/foliage oak fern tuft --seed 4 --size 1.2 --res res://foliage/   # files + .tscn + foliage_anim.gd
python3 $S/sheet.py ~/drop/<T>                                    # leaf boards x3/x8 day+night + 9 s wind MP4 x3
~/.claude/skills/pixel-foliage/tests/selftest.sh                  # after changing the scripts: 12 presets, deterministic, 0 warped px, 1 px steps
```
Presets: oak, willow, conifer, blossom, bush, holly, hydrangea, fern, tuft, tallgrass, meadow, glowflora, reed.

1. Pick a preset; change only seed and size first. The seed moves clusters and leaves, never the style.
2. A new plant is one builder in `plants.py` returning `Builder(...).finish()`: a static base piece (shadow, trunk,
   limbs), `b.cluster(...)` for leaf clusters (each gets loose edge leaves), `_chain_curve(...)` for blades, fronds and
   strands, `b.faller(...)` for leaves that detach. Register it in `PRESETS`.
3. Leaf shapes are profiles in `leafart.SHAPES` (`oak`, `round`, `blade`, `holly`, `broad`, `petal`); small stamps
   (`cherry`, `floret`, `hydra`, `berry`, `bell`) are strings in `leafart.flower`.
4. Colours come only from `palette.py` ramps (7 levels; the T710 colours, so maps keep their look).
5. Judge every change on the x3 board (that is game scale: 640x360 at 1080p) and the 9 s loop, never only at x8.

## What makes it read as leaves in wind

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
- Shape inside a 5 px glyph reads as dither: keep it solid and put the shape in the outline.

## In Godot

- Godot: the `.tscn` is a Sprite2D (CanvasTexture albedo + normal atlas, `hframes`/`vframes`, `offset = -pivot`) with
  `foliage_anim.gd` (copied next to the files): `frame = seq[floor((t + time_offset - global_position.x / speed) * fps) mod 108]`,
  and a `Glow` child (additive, unshaded) on the emissive atlas. A scene that builds sprites in code sets the same fields
  (see the T715 scene `main.gd` `_sprite`).
- In a lit night scene (CanvasModulate + lights) feed the DAY atlas; the night atlas is pre-graded. (night on night goes double dark).
