---
name: pixel-foliage
description: Make AAA pixel-art foliage the T710/T713 way - trees (oak, willow, conifer, blossom), shrubs (bush, holly, hydrangea), fern, grass tufts (tuft, tallgrass, meadow) and glowing night flora, each from a seed + size, painted with species leaf glyphs on twig fans (readable single leaves, petals, florets, needles) in grouped value bands with selective outlines, in Magic Forest day and Darkwood night palettes, plus OpenGL normal map, emissive, sway + motion maps, leaf undersides and ready Godot .tscn scenes whose wind is a travelling gust field (branch lag, recoil, leaf flutter and flip, seamless loop). Use for "tree sprite", "foliage", "bush", "fern", "grass tuft", "pixel tree", "sway", "canopy", "flora", "glowing mushrooms", "T710 method", a map that needs vegetation (T709 calls this). Not for characters (pixel-avatar) or whole maps/tiles (map-scene skill).
---

# pixel-foliage: leaf-glyph sprites -> day/night pixel foliage + wind-driven Godot scenes

Origin: T710 (rebuilt T707's foliage), T713 (real leaves + natural wind). Guide: `guide pixel-foliage`. Method detail: `reference/pixel-foliage.md`.

## Workflow
```bash
S=~/.claude/skills/pixel-foliage/scripts
python3 $S/preview.py /tmp/oak.png oak --seed 4 --size 1.2 --x 4   # day | night at x4: iterate here (<1 s)
python3 $S/build.py <godot>/foliage oak fern tuft --seed 4 --size 1.2  # sprites + .json + .tscn (day, _night) + shaders
python3 $S/sheet.py ~/drop/<T>                                       # catalogue x4 + 9 s wind MP4 (~25 s)
$S/godot-check.sh <project> <outdir> 60                              # headless weston + Movie Maker frames
~/.claude/skills/pixel-foliage/tests/selftest.sh                     # 12 presets build, deterministic, wind loop seamless
```
1. Pick a preset and only change the seed and size first. The seed changes cluster layout, never the style.
2. A new species is one function in `species.py`: a `Canvas`, ground shadow, trunk/stems, then `leafy_crown()` (leaves.py) or strokes, then `cv.finish()`. Register it in `PRESETS` and give it a stiffness row in `wind.SPECIES`.
   New leaf shapes are strings in `leaves.GLYPHS` (pointing up and up-right; rot90 makes the other 6 directions).
3. Colours only come from `palette.py` ramps (7 levels; 0 = outline). To add a ramp, give it both a day and a night list, level for level.
4. Read one preview PNG per change. Judge at x4 and at x1, side by side with what came before (`compare.py` pattern in the T710 research dir).

## Presets
| Preset | Kind | Notes |
|---|---|---|
| `oak` | tree 96x98 | 7-9 clusters of almond/lobed leaves on twig fans, cast-shadow accent leaves, limbs, roots |
| `willow` | tree 94x94 | flat dome of blade leaves; curtains of strands with alternating leaves, trail most in wind |
| `conifer` | tree 56x82 | 6 tiers, herringbone needle sprays, needle points under each tier; stiff in wind |
| `blossom` | tree 92x90 | 5-petal cherry flowers + petal clumps, green leaves in the shade; petals on the ground |
| `bush` / `holly` / `hydrangea` | shrub ~46x32 | round leaves; spiky glossy holly leaves + berries; broad leaves + domed heads of 4-petal florets |
| `fern` | ground 50x33 | 5 fronds, tapered leaflets every 3 px, back fronds darker; bobs in gusts |
| `tuft` / `tallgrass` / `meadow` | ground 22-28 px | tapered blades; seed heads; 2x2 flowers |
| `glowflora` | ground 42x30 | glowing caps + 2 moonbells; `_e.png` drives the glow |

## Knobs
| Knob | Where | Effect |
|---|---|---|
| `--seed N` | build/preview/sheet | layout, bundle stamps, phases; same seed = same bytes |
| `--size F` | build/preview | scales radii (0.6-2.0); bundle radius grows with sqrt(size) so leaves stay leaf-sized |
| `--res res://path/` | build | resource prefix written into the .tscn files |
| glyph set | `leafy_crown(cv, clusters, kind, ramp)` | `oak`, `round`, `holly`, `willow`, `broad` (leaves.GLYPHS) |
| `spacing`, `big` | `leafy_crown` | px between leaves on a twig (2.6 willow - 3.6 broad); share of the big glyph variant |
| `accent` | `leafy_crown` | share of leaves drawn as single lit leaves with a cast shadow (0.1-0.16; 0.25 reads busy) |
| `flowers`, `flower_p` | `leafy_crown` | `cherry` / `floret` glyphs painted as accents (blossom 0.3) |
| `holes`, `twig_p`, `core_ramp` | `leafy_crown` | sky/branch gaps per cluster, visible twig share, ramp of the dark cluster core |
| `wgt`, `glints`, `alt`, `flip` | `leafy_crown` | sway weight per cluster, glint chance on bright accents, per-leaf ramp swap, share of leaves that can flip |
| `loose`, `bob`, `ripple` | `wind.SPECIES` -> .json `wind` + shader | stiffness class (0.15 conifer .. 1.0 willow), downward press in gusts (fern 0.6), travelling grass ripple |
| `gust_len` | shader | world px per loop the gust front travels (1920 = crosses a 640 px screen in 3 s) |
| `rim_keep`, `outline` | `cv.finish` | how much of the night rim survives (0.6-0.75); selective outline off for grass |
| `amp`, `period`, `phase` | shader | sway px (1 = up to 2 px at weight 1), loop seconds (9 = T707/T704 loop), per-instance offset |
| `strength` | glow shader | 1.0 night, 0.25 day |

## Outputs (per species, pivot = ground point)
- `<n>.png` day albedo, `<n>_night.png` Darkwood night albedo with the moon rim baked in, `<n>_n.png` OpenGL normal map.
- `<n>_w.png` sway map: R = weight/2, G = cluster phase, B = rim mask (the T707 contract, unchanged). `<n>_e.png` emissive RGBA when the species glows.
- `<n>_m.png` motion map (T713, additive): R = branch flex/2 (0 on trunks), G = leaf flutter, B = per-leaf random; one value per leaf glyph so a leaf moves as a unit.
- `<n>_u.png` / `<n>_night_u.png` leaf undersides (alpha = leaves a gust may flip). Old consumers ignore `_m`/`_u`; the old sway shader still works on `_w`.
- `<n>.json` `{size, pivot, files, species, seed, scale, kind, wind: [loose, bob, ripple]}`; `files` gains `motion`, `under`, `under_night`. `<n>.tscn` and `<n>_night.tscn`: a Sprite2D with a CanvasTexture (albedo + normal, nearest), the wind ShaderMaterial, `offset = -pivot`, and a `Glow` child (additive, unshaded) when there is an `_e`.
- `foliage.gdshader` and `foliage_glow.gdshader` are written next to them with `templates/wind.gdshaderinc` inlined at `//@WIND`; `scripts/wind.py` is its numpy mirror (keep both in step).

## Rules that made it pass (measured in the guide)
- Leaves (T713): mass leaves are flat glyphs at their band level; only 10-16% become accent leaves (one level up, lit edge, cast shadow one px down-right). Per-leaf edge shading on every leaf is checkerboard noise.
- Glyph interiors stay solid: lobes and ribs inside 5 px leaves read as dither at x8. Put the shape in the outline (almond, notch, spikes), the stem as one dark pixel.
- Leaves sit on twig fans from a hidden spur low in each cluster, starting at 12-37% of the twig; starting later leaves a dark donut in big front clusters.
- `clean()` skips leaf pixels (`detail`); it used to erase every leaf tip on the silhouette.
- Leaf heights follow the cluster dome (`hgt` function), so scene lights still band each cluster; flat per-leaf heights left night crowns one dark mass.
- In a lit night scene (CanvasModulate + moon), feed the DAY albedo; the night albedo is pre-graded and goes double dark.
- Wind (T713): a world-space gust field (3 gusts per loop, uneven spacing, strength and shape), fast attack, slow release, damped recoil past rest; lag per cluster and along willow strands; flutter at 23 cycles per loop gated by the gust; flips only in gust peaks. No global envelope, no symmetric sine, no brightness breathing (the old glow shader pulsed 0.85-1.0).
- Sway/motion weights grow 2 px only into transparent pixels; growing into the trunk tore it in gusts.
- Value grouping: each bundle gets one level from its cluster dome (0.68) plus the whole crown (0.32). Band edges then interlock in leaf shapes. Per-pixel lighting gives noise instead.
- Highlights are arcs on the top rim of a bundle, and only on level-4 bundles (35% of level 3). Highlights everywhere are the busy look T707 had.
- Undersides shrink: bundles stop earlier on the low and right side of each cluster, so the dark core shows as the gap between clusters.
- Selective outline: level 0 only on the down/right silhouette. The up/left edge gets the rim: the sun edge (+1) by day, `RIM` cyan at night. Thin strokes never get the rim.
- `clean()` gives a pixel that matches none of its 4 neighbours the majority level. It drops spurs that have one neighbour. Run it before the outline.
- Everything sits on the ground: a dithered 2-step contact shadow, roots or a dark base row, tufts at the base.
- Sway moves whole clusters and whole leaves in px steps (one flex per cluster, one flutter random per leaf), never per-pixel gradients (those tear).
- Tilt-shift grades soften the top crowns: keep crowns out of the top 14% band, or set `dof` 0 for that band (guide).
