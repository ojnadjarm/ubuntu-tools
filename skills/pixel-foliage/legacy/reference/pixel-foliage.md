# pixel-foliage method notes (T710)

## Master techniques applied
| Technique | Source | Where in code |
|---|---|---|
| Canopy from circles, then leaf bundles laid by an implied light | Slynyrd Pixelblog 44 (top-down trees) | `species.crown_layout`, `Canvas.crown` |
| Same bundle in dark, mid and light variants on one ramp | Slynyrd 44 | stamp offsets -1/0/+1 over the bundle base level |
| Suggest leaves, do not draw each one; variation becomes noise | Slynyrd 15 (plant life) | one level per bundle; `clean()` |
| Large single-colour clusters with a rim of shadow or highlight | PixelJoint critique practice | arc highlight on the top rim, crescent on the underside |
| Selective outline, shaded to the light | selout tutorials | `finish()`: level 0 down/right, rim up/left |
| Foliage sits on the ground: contact shadow, roots, tufts | Sea of Stars / Eastward props | `contact_shadow`, `trunk` roots, `tuft_at` |
| Per-cluster wind, whole-pixel steps | Octopath HD-2D / Owlboy foliage feel | `_w.png` G phase per cluster, shader `round()` |
| Hue-shifted ramps: blue shadows, yellow lights; night is a remap | Magic Forest / Darkwood plan (T697 B-08/B-09) | `palette.RAMPS` day/night |

## Value bands (leaf ramps)
0 outline · 1 core shadow (cluster cores, crown underside) · 2 shadow · 3 mid · 4 light · 5 highlight arc · 6 glint (holly, blossom).
Bundle base level from `v = 0.68*cluster_dome + 0.32*crown_dome - underside - crown_bottom^1.5 + depth`: below 0.12 -> 1, below 0.36 -> 2, below 0.6 -> 3, else 4.

## Iteration log (x4 crops in ~/agent-work/research/2026-10-19/T710/)
r1 uniform texture, trunk too long · r2 clusters readable, "+" sparkles · r3 arc highlights, deeper underside · r4 all species, fern blob, night grass all rim · r5-r7 fern comb + gap shadow, mushroom domes + ring · r8 four oak seeds consistent, donut fixed · r9 shrubs grounded, hydrangea florets, night contrast up; compare with T707 on the same ground.

## T713 leaf and wind rounds (~/agent-work/research/2026-10-20/T713/)
r0 T710 diagnosis (blob stamps, no leaf edges) · r1 twig-fan glyphs, noisy · r2 bigger and sparser glyphs, checker · r3 flat mass + accent leaves with cast shadow · r4 solid almond glyphs · b5 night, clusters clearer · b6-b7 shrubs, holly glyph, florets, cast shadows only on the crown · b8-b9 willow leaf chains, fewer strands · r9-r12 conifer needle sprays · b13 fern leaflets · b14 stronger cluster undersides · b15-b16 all species, denser needles, 5 fronds · b17 donut fix, 3 seeds.
Wind: m1 the first metric was flawed (the max over the window caught the lag-0 shoulder) · m2 ACF peak after the first zero crossing, plus activity synchrony · per-gust shapes · trunk tear fix · subtler flips.
