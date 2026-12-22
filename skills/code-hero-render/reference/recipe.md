# Recipe: the measured numbers behind the look (T1415 droid, T1417 Mooblox island)

## Light rig (`stage.rig`, positions × `scale` around `target`; neon preset = T1415)
| Light | Kind, size | Power | Colour | Place (x, y, z) | volume |
|---|---|---|---|---|---|
| key | Area 2.2 m | 260 (neon) / 340 (dusk) / 300 (studio) | warm 1.0/0.88/0.78 | (-2.6, -3.4, 3.2) front left high | 0 |
| fill | Area 3 m | 70 / 60 / 120 | cool 0.65/0.78/1.0 | (3.2, -2.6, 0.2) front right low | 0 |
| rimA | Area 1 m | 420 × `rims` | accent A (cyan, teal) | (-2.6, 2.4, 1.8) back left | 0 |
| rimB | Area 1 m | 380 × `rims` | accent B (coral) | (2.7, 2.2, 1.4) back right | 0 |
| shaft | Spot 28 deg, blend 0.5 | 2600 / 2200 / 900 | sky white or warm | (0.6, 3.5, 7.5) aimed at the floor | **3.5** |
| eyelight | Point 0.2 m | 6-25 | accent | 0.5-1 m in front of the face, parented | 0, specular 0 |
The power scales with `scale²`. For a subject about 3 m across (the Mooblox island at scale 1.15), `rims=2.2` was needed for
the rim to read.

## World and floor
- neon: navy 0.006/0.009/0.022 at 0.5, fog 0.012 (anisotropy 0.55); glossy black floor (0.012/0.014/0.02, roughness 0.16, coat 0.4).
- dusk: zenith 0.012/0.03/0.06, horizon 0.32/0.12/0.06, fog 0.008 warm; `water` (deep #0E3A4A ↔ shallow #1F7A78, stretched wave bump 0.35).
  With raytracing on, the halo rings mirror in the water (screen space).
- studio: warm grey cyclorama (the floor curves up after y 6), fog 0.003, vignette 0.18.

## Materials
| Name | Key values |
|---|---|
| ceramic | base 0.88/0.86/0.82, roughness 0.32, coat 0.8 (coat roughness 0.03), SSS 0.12 radius (0.25, 0.18, 0.12) scale 0.05 |
| clay(lit, shade) | noise scale 7 → map 0.35-0.7 → 55 % toward the shade colour; fine noise × 9 → bump 0.12, roughness ± 0.1 |
| glass_matrix | roughness 0.04, coat 1.0, emission = (sin 180x · sin 180z > 0.6) × 0.12 |
| emissive | eyes 30-40, core 16-48, bulb 10-80, LEDs 10-16, windows 3.5-5.5, bokeh props 3-6 |
| holo_code | 16 rows visible, period 24 rows, scanlines sin(420 v), keyword split 12-42 %, strength 0.6 + 9 × lit |

## Camera and look
- T1415: 70 mm, f/0.45, 6.4 m, focus on an empty at the visor. T1417: 85 mm, f/1.0, 12 m, 19 deg down, focus between the
  island front and the wordmark (DOF about 1.2 m, which holds both).
- The framing scales with distance/lens: 70 mm at 9.4 m equals 85 mm at 11.5 m. To widen, raise the ratio.
- AgX "Medium High Contrast"; Bloom 0.55 (threshold 0.9, size 0.12), Fog Glow 0.3 (threshold 1.2, size 0.05), dispersion 0.005,
  vignette 0.28 (ellipse 1.05 + 25 % blur).
- Encode: levels pre-grade (lift 0.008, white 0.965) then `mv-encode --preset h264-web --finish film --grain 1.5`, which gave
  Y 17-237. A 1080² 10 s loop came out at 3.5 Mbps (4.6 MB), far under Discord's 25 MB.

## Render times (Iris Xe laptop, Blender 5.0.1, `nice`; hero-render now uses `heavy run`, `HERO_TICKET` names the ticket)
| Pass | Setting | Time |
|---|---|---|
| concept | 720-960 px, 16-24 samples, no blur | 6-8 s per still |
| look-dev | 720 px, 16 samples (+ raytrace) | 6-20 s per still |
| draft | 480 px, 8 samples | 1.4 s/frame (T1417), 1.9 s/frame with raytrace (T1415) |
| final | 1080 px, 32 samples, raytrace, 16-bit PNG | 10.4 s/frame (T1415, 300 frames 52 min), 9.3 s/frame (T1417, 150 frames 23.3 min) |
A 16-bit 1080² PNG is about 5.8 MB, so 300 frames take 1.7 GB: run `hero-encode --clean`.

## Loop maths
- `cyc(t, T, k)` with integer k is the only safe periodic term. 0.7 Hz over 5 s = 3.5 cycles: the value can match at the seam
  while the motion reverses, and `seam()` compares values only (`tests/loop.test.py` uses 0.65 Hz for that reason).
- A symmetric prop may turn a quarter per loop about its own axis (Euler X, applied first). Do it in apply(), not pose(), so
  `SEAM` stays 0, and keep the object origin at its centre (`prims` applies scale only). T1417 got this wrong once: seam
  SSIM 0.884 against 0.956 for a normal step. After the fix: 0.950 against 0.948.
- Keys run 1..N+1 so the motion blur at frame N samples toward a frame equal to frame 1.
- Audio: every pad partial is rounded to whole cycles per T; cue tails past T wrap to the start (`place` mod N).

## What went wrong before

- Blender 5.0: `Action.fcurves` is gone (use `loop.linearize`); Mix node sockets are by index (6/7 in, 2 out; `Graph.mix_rgb`).
- Volume on the key or rim lights washes the frame out; fog over 0.012 turns everything blue-grey (T1415 concepts used 0.035).
- Same framing at 85 mm/11.5 m and 70 mm/9.4 m: to widen, change the distance-to-focal ratio, not the lens alone.
- f/1.4 at 9 m leaves the field objects sharp and busy; use f/0.6-1.0 and keep the field out of the subject's box.
- `transform_apply()` defaults bake location and rotation into the mesh: the T1415 lib3d did that, so a spun prop orbited the
  world origin and the T1417 seam popped (SSIM 0.884 vs 0.956). `prims` applies scale only; `hero-encode` WARNs on a pop, measured
  on the PNGs (the mp4 biases it: 0.923 vs 0.960 there, against 0.9827 vs 0.9823 on the frames).
- A quarter turn per loop keeps a cube identical only about its own axis: key Euler X (applied first, local), not Z.
- An emitter keyed to strength 0 still renders as a black silhouette (rings, orbs): scale it to 0.0001 while it is off (T1450).
- Area lights show in a glossy floor as bright rectangles once the camera cranes up: fade the rig before a high shot (T1450).
- The volume shaft shows as stacked grey blocks (`--fast` 8 px volume tiles) against black sky: fade it to 0 before the horizon enters (T1450).
- 3200 `bmesh.ops.create_icosphere` calls into one bmesh took over 3 min. Tiling one icosphere through `from_pydata`, with
  per-orb point attributes (read by the Attribute node), took under 1 s (T1450 lantern field).
- libass and fontconfig have no family called "Inter Display Bold", so it fell back to Noto Sans. Use `Inter Display` with Bold -1.
  "Inter Display SemiBold" and "Inter Display Medium" do resolve as families.
- `mv-encode --finish film` runs its halation after `--burn`, which gives white captions a red halo. Finish the picture first
  (crf 12), then burn the captions in a second pass (`templates/film/encode.sh`).
- An end card over a bright bokeh field reads busy: a black libass box behind the text (`\p1`, `\1a&H48&\blur60`, layer 0) fixes it without a re-render.
