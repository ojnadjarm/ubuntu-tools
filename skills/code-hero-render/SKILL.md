---
name: code-hero-render
description: Hero shots and character loops made with code in Blender, no AI image. Use for made with code, no AI image, hero shot, character loop, Blender by script, logo loop, Discord art, a breathtaking render.
---

# code-hero-render

His bar: "AAA, shocking and breathtaking". Put yours beside a frame of `~/agent-work/motion/T1415/out/agents-g.mp4`.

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
`-- --aspect 16:9` (or 9:16, 4:5) works on any pass. A second of the final costs about five minutes of his laptop: stills first, then the
draft, then one final. Worked example: `~/agent-work/motion/T1417/mooblox/shot.py`.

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

## Sound

- He found a film score "too loudy and high pitch, a little confusing": the music sits at least 18 dB under the voice, no bells high up, one
  layer of sounds. Fix sound by remux (`-c:v copy`), never with a new render.
- He heard "that wou wou wou sound" in nine films: detuned left and right notes beat once a phone plays mono. Run
  `scripts/film-modcheck audio/score.py` on every score. `hero-audio` is already safe.
- Never play the audio on this machine: `hero-audio` prints the levels.

## Film mode: a linear narrated short instead of a loop (`templates/film/`)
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

Blender traps, fonts, captions and the exact numbers: `reference/recipe.md`. The library is `scripts/hero/`.
