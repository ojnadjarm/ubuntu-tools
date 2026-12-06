---
name: code-hero-render
description: AAA hero shots and character loops made 100% with code (Blender EEVEE by script + numpy audio, no AI image model, no stock) - the T1415 self-portrait look as a library. Use for "made with code", "no AI image", "hero shot", "character loop", "Blender by script", "logo loop", Discord art, a "shocking and breathtaking" render.
---

> Opt-in image model (T1632): create / draw / design / represent = make it yourself by code; an image model only when the requester asks for an AI image; a generated image is a concept, never the delivered asset.

Triggers: hecho con código, sin IA, handcrafted render, self-portrait, mascot loop, logo island, hero loop, product hero, bokeh,
volumetric shaft, coat + SSS ceramic, procedural textures, loop seam, Discord mp4 ≤ 25 MB, square or 16:9 loop. Origin: T1415
(the droid), T1417 (packaged + Mooblox island proof). The bar, in the owner's words: "AAA, shocking and breathtaking".

# code-hero-render: 3 concepts → pick → build → light → loop → grade → encode

Library: `scripts/hero/` (bpy, imported by the shot through `sys.path`). CLIs: `scripts/hero-render`, `hero-encode`, `hero-audio`, `film-modcheck`.
Not for multi-shot edits, VO or titles (`/motion-video`), rigged human characters (`/char3d`) or pixel art (`/pixel-avatar`).

## Steps
```bash
S=~/.claude/skills/code-hero-render; P=~/agent-work/motion/<T>/<name>; mkdir -p $P/audio
cp $S/templates/shot.py $P/                                   # 1. replace subject(); keep build/pose/apply
$S/scripts/hero-render $P/shot.py $P concepts neon,dusk,studio  # 2. 3 stills on 3 rig presets -> concepts/sheet.jpg; Read it, pick
#   (for 3 different SUBJECTS, branch on a.concept inside build(); judge face/silhouette/room to act, as T1415 did)
$S/scripts/hero-render $P/shot.py $P stills 1,40,90 -- --concept dusk   # 3. look-dev rounds, ~6-20 s each; Read stills/sheet.jpg
$S/scripts/hero-render $P/shot.py $P draft -- --concept dusk            # 4. 480 px / 8 samples, 1.4-1.9 s/frame; check the acting
echo '[{"t": 0.5, "kind": "bell", "pan": 0, "f": 523}]' > $P/audio/cues.json                     # 5. hand-written cue list, format: hero-audio --help
$S/scripts/hero-audio $P/audio/score.wav --seconds <T> --root 110 --mood minor --cues $P/audio/cues.json   # 5. stats only, never play
$S/scripts/hero-render $P/shot.py $P final -- --concept dusk            # 6. 1080 / 32 / raytrace, 9.3-10.4 s/frame (background run)
$S/scripts/hero-encode $P/frames/final ~/drop/<T>/<name>.mp4 --audio $P/audio/score.wav --clean   # 7. grade, ≤ 25 MB, poster, seam
```
Add `-- --aspect 16:9` (or 9:16, 4:5) to any pass for another frame. Write `~/drop/<T>/index.html` (responsive 400-2560) and
send the link (`/drop-link`). Put it side by side with `~/drop/T1415/poster.jpg`, the quality reference.

## The look (defaults in the library; the numbers are in reference/recipe.md)
1. **Shape:** soft toy forms. `rounded_box` (bevel + subsurf), spheres and tori; thin matte tori break up big forms; a face or one focal landmark.
2. **Materials:** `ceramic` (coat 0.8 + SSS 0.12), `clay(lit, shade)` (noise mottling + micro bump), `glass_matrix` (black glass with a dot
   matrix), `emissive` at 14-40 into bloom, `holo_code` (procedural code listing), `glossy_floor` / `water`.
3. **Light:** `stage.rig(preset, rim_a, rim_b)`: a warm key, a cool fill, **two saturated complementary rims**, and one spot shaft that
   alone lights the fog (`volume` 3.5; every other light has 0). `eyelight` (specular 0) lifts a face. Presets: neon, dusk, studio.
4. **Depth:** `stage.halo` (emissive rings 9-11 m back) plus `stage.field`/`code_glyphs` scattered in depth; camera at 70-85 mm,
   **f/0.45-1.0**, focus on an empty at the subject, so the background melts to bokeh.
5. **Loop:** `pose(t)` is pure. Periodic terms use `cyc(t, T, k)` with whole k; beats use `win`; reactions use `kick(..., T)`.
   `cli.run` prints `SEAM` (it must be 0), keys frames 1..N+1 and sets them LINEAR.
6. **Grade:** AgX Medium High Contrast; Bloom 0.55, Fog Glow 0.3, dispersion 0.005, vignette 0.28; `hero-encode` adds levels
   (lift 0.008, white 0.965) and mv-encode `--finish film --grain 1.5`.
7. **Sound:** `hero-audio`: a pad with whole cycles per loop plus cues timed to the picture's beats, tanh glue, then -16 LUFS on encode.

## Pitfalls (measured, detail in reference/recipe.md)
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
- Final 1080p: 9.3-10.4 s/frame (32 samples + raytrace). 10 s at 30 fps = 52 min. Draft at 480/8 first.
- **Film sound rule** (T1451, owner on T1450: "too loudy and high pitch, a little confusing"): bed >= 18 dB under the VO while it
  speaks (duck -16 dB over each spoken span, 0.5 s ahead), low-pass the bed at 7 kHz after the tanh glue, bells at MIDI <= 81
  without the 5.4x/8.9x partials, one cue layer per beat. T1450 bed sat 14.7 dB under the VO (worst line 5.4); T1451 28.9 (26.2),
  bed energy above 6 kHz between lines -61.7 -> -79.7 dBFS, cue events 187 -> 96. Level every Kokoro clip to -16 LUFS first:
  two peaky clips came out 4.6 and 7.6 dB quiet. Fix sound by remux (`-c:v copy`), never a re-render. Measure, remux and
  spectrum scripts: `~/agent-work/motion/T1451/{measure.py,remux.sh,spectrum.sh}`.
- **Steady, mono-safe pad** (T1469, owner on all 9 night films: "that wou wou wou sound"): `pad()` had L/R partials
  detuned ±0.0016-0.0018·√h (they beat 0.2-8 Hz once a phone folds to mono), a vibrato multiplied into the phase
  (`f * vib * t`: pitch drift grows with t; with `0.02 * m % 5` T1450 drifted ±150 cents at 5 s, ±600 at 30 s, ~1 Hz) and an
  8 s swell. Worst bed modulation 0.3-10 Hz was 4.3-10.8 dB (mono worst in 9/9), now 0.27-0.89. Same partials in L and R
  (width from the reverb), no vibrato (or integrate `cumsum(f) / SR`), no swell, no tremolo on drones, no detuned pairs.
  Check every score: `scripts/film-modcheck audio/score.py` (exit 1 over 1 dB). `hero-audio` (T1470): detune ±0.1-0.4 Hz,
  3-per-loop tremolo and `--swell` gone (flag removed), L/R differ by a 1 rad phase only: 5-12 s loops 5.1-10.5 -> 0.01 dB.

## Film mode: a linear narrated short instead of a loop (T1450, `templates/film/`)
```bash
F=$S/templates/film; P=~/agent-work/motion/<T>/film; mkdir -p $P/vo $P/audio; cp $F/*.py $F/*.sh $P/; mv $P/score.py $P/audio/
# 1. vo/unit.json, one clip per beat with {cue} marks -> Kokoro (/kokoro-narration) -> vo/render/cues.json
# 2. make_timeline.py: set AT (each clip's start) -> timeline.json {fps, duration, ignite, card, beats, cue}; picture, score and captions all read it
# 3. shot.py: pose(t) reads C["cue"]; stills: blender -b --factory-startup -P shot.py -- stills/s_ --stills 1,300 --size 360 --samples 8 --raytrace --fast --depth 8 --shutter 0
# 4. final: heavy run --ticket T<n> -- blender -b --factory-startup -P shot.py -- frames/final/f_ --size 1125 --samples 12 --raytrace --fast
# 5. $S/scripts/film-modcheck audio/score.py (bed wobble <= 1 dB); python3 audio/score.py; python3 make_subs.py; ./encode.sh ~/drop/<T>
# 6. ./deliver.sh ~/drop/<T>  (poster with title, 3 stills, contact sheet, tweet into index.html)
```
- **Open gate:** render 1600x1125 once. 16:9 is the centre 1600x900 and 4:5 the centre 900x1125, both upscaled 1.2x with
  lanczos. Keep subjects within +-0.9 m of the aim at 7 m and 70 mm.
- **Speed:** keys only the frames being rendered (+-1), so a 10-still look-dev run costs 20 s. 12 samples + raytrace + `--fast`
  (volume tile 8/32 samples, 1 shadow ray) ran 3.4-4.2 s/frame at 1600x1125 (Iris Xe). 1920x1350 at 24 samples was 12 s.
  12 against 24 samples was indistinguishable in the close-up. Without raytrace the floor loses the emitter reflections.

## Files
- `scripts/hero/`: `prims` (shapes, `outline` = extruded 2D polylines with holes), `materials`, `stage`, `look`, `loop`, `cli`.
- `templates/shot.py`: the starter. Worked example: `~/agent-work/motion/T1417/mooblox/shot.py` (logo island + extruded wordmark).
- `tests/`: `python3 tests/loop.test.py`, `bash tests/audio.test.sh`, `bash tests/smoke.test.sh` (96 px Blender, about 15 s),
  `bash tests/encode.test.sh`.
- Postmortem: `~/agent-work/research/2026-10-27/T1417/POSTMORTEM.md`. Guide: `guide code-hero-render`.
