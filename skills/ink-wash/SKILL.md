---
name: ink-wash
description: Sumi-e ink and watercolour on rice paper made 100% with code (numpy + OpenCV + scikit-image + cairo, CPU, headless) - fibre paper, wet-in-wet blooms with tide lines and feathered halos, water backruns, granulating washes, bristle brushes with flying white, Beer-Lambert pigments. Use for "sumi-e", "ink wash", "watercolour", "rice paper", "ensō", "brush stroke", "ink bloom", "hand-painted look", or a narrated film in that style (T1461).
---

> Opt-in image model (T1632): create / draw / design / represent = make it yourself by code; an image model only when the requester asks for an AI image; a generated image is a concept, never the delivered asset.

Triggers: sumi-e, ink wash, ink painting, watercolor, watercolour, rice paper, xuan paper, ensō, enso, brush stroke, dry brush,
flying white, ink bloom, ink drop, bleeding pigment, backrun, wet-in-wet, granulation, hand-painted, ink-wash animation.

# ink-wash: paper -> ink events -> pigments -> frame

Engine: `scripts/ink.py` (one module, no state). Venv: `~/.local/opt/inkwash` (numpy, scipy, scikit-image, opencv-python-headless,
pycairo). Recreate: `uv venv ~/.local/opt/inkwash && VIRTUAL_ENV=~/.local/opt/inkwash uv pip install numpy scipy scikit-image opencv-python-headless pycairo pillow`.
Not for 3D (`/code-hero-render`), cutaway blueprints (`/cutaway-style`) or pixel art (`/pixel-avatar`).

## Steps (a narrated film; worked example `~/agent-work/motion/T1461/film/`)
```bash
PY=~/.local/opt/inkwash/bin/python; S=~/.claude/skills/ink-wash; P=~/agent-work/motion/<T>/film
mkdir -p $P/vo $P/audio && cp $S/scripts/ink.py $S/scripts/sheet.py $P/ && cp ~/agent-work/motion/T1461/film/{render.py,film.py} $P/
cp ~/.claude/skills/code-hero-render/templates/film/{make_timeline.py,make_subs.py} $P/     # Kokoro marks -> timeline.json; captions
# 1. vo/unit.json, marks are {name}word (the mark goes BEFORE the word) -> /kokoro-narration -> vo/render/cues.json -> make_timeline.py
# 2. film.py: Assets() precomputes paper + arrival maps once (parent, before fork); frame(t) -> RGB float
$PY render.py look/s1 "t=0.5,12,30,44" 12 && $PY sheet.py look/s1 look/s1.jpg 4 480   # look-dev stills, Read the sheet
$PY render.py look/d1 0:2040:24 12 && $PY sheet.py look/d1 look/d1.jpg 9 213          # 1 fps draft of the whole film
heavy run --ticket T<n> -- $PY render.py frames/final all 12                          # final: 1920x1350 open gate, f_%04d.png
python3 audio/score.py && ./encode.sh ~/drop/<T> && ./deliver.sh ~/drop/<T>           # T1461 versions: crop-only open gate
```

## API (`ink.py`)
| Call | Gives |
|---|---|
| `Paper(h, w, seed)` | `.albedo` (warm xuan, fibres, flecks, relief), `.tooth` (dry-brush breakup), `.cost` (bleed cost: low along fibres), `.light`, `.grain`, `.mottle` |
| `arrival(cost, [(y, x)])` | geodesic arrival map (skimage `MCP_Geometric`): ink reaches a pixel when `A < R` |
| `bloom(A, R, c0, edge, ew, core, halo, rings, tex)` | ink drop on wet paper: dense core, dark tide line at the front, inner tide rings, pale fibre halo past the front |
| `brush(h, w, path, width, rng, s_head, bristles, dry, press, lift, tooth, wet)` | bristle stroke up to fraction `s_head`; each bristle runs dry along the stroke (flying white) |
| `composite(albedo, [(pigment, conc)], light)` | Beer-Lambert: `paper * exp(-sum k_p c_p)`; pigments `sumi`, `indigo`, `ochre`, `vermilion` |
| `fbm`, `grf`, `fibres`, `smooth` | value noise, band-limited Gaussian field, cairo fibres, smoothstep |

## The look (what made it read as ink, T1461)
1. **Everything is a bloom.** A fog is 6 overlapping big blooms, not noise; a watercolour wash is ~80 small blooms of indigo and
   ochre on a jittered grid (pigment by the sign of a Gaussian field). Their overlapping tide lines are what reads as painted.
2. **Water backruns:** inside a second arrival map, scale the existing ink by `1 - 0.78 + 0.7 u^3` and add a rim: pale cauliflowers.
3. **Expansion = stretch + dilute:** `cv2.warpAffine` the ink about the centre and multiply by `1 - k`; ink stays on fixed paper.
4. **Sprites for things that move** (galaxies, dots): render a patch once it stops changing (`_static` cache), place it with a
   sub-pixel `warpAffine`, and multiply every patch by a round window (no squares).
5. **Brush:** 40-64 bristles with jittered even offsets (clumps read as parallel lines), width per bristle ≈ 3.6 × width / n,
   load `L0 - D u^1.5` with per-bristle sines (dry streaks), press blob at the start, `lift` taper. Ensō: 78 px, 64 bristles, dry 1.05.
6. **Pigments:** sumi `k = (2.45, 2.6, 2.8)` (warm black), indigo granulates hard (`1 + 0.9 (0.5 - tooth)`), vermilion for one accent.

## Pitfalls (measured, T1461)
- Kokoro marks: `{point}.` *removes* the word from the audio (the mark goes before the word: `{point}point.`); a one-word
  sentence (`{stars}Stars.`) has no timed word and stops the render: fold it into a longer sentence.
- Arrival units are cost x px: ≈ 1.3 per px for small blooms, 1.15 for frame-size ones (median over rings). Scale a resized
  arrival map by the resize factor (multiply, not divide): the T1461 draft showed square sprites from that bug.
- A bloom's halo runs to the patch edge: window every sprite or keep `R` under ~0.75 of the patch's edge arrival.
- Polar noise (`atan2` -> remap) leaves a seam at ±π: build radial streaks from a sum of `sin(k θ + φ)`, periodic by construction.
- Summed fog blooms go black fast: c0 0.09-0.15 per big bloom over a 0.3 base reads as a dark wash with structure.
- A single noise-thresholded wash reads as camouflage; the bloom-grid wash reads as watercolour.
- Speed: 1920x1350 open gate, 12 fork workers: 0.21 s/frame wall (whole 85 s film, 2040 frames, 420 s under `heavy`).
  Assets (2 full-frame + ~100 local arrival maps) take 16 s once in the parent. Workers must see frames in increasing time
  (Pool.imap chunks), because the static caches assume time only moves forward.
- `mv-encode --finish film` adds red halation to highlights > 0.8: on paper that is the whole frame. Use `--finish clean`.
- Captions: dark text on paper; the light style only while the fog is dark (end it at the clearing, not after). Unspoken words
  at alpha `&H60`: `&H8C` read as missing on paper. mv-review calls painted holds over 2 s `frozen`; intended holds pass.

## Files
- `scripts/ink.py` (engine), `scripts/sheet.py` (labelled contact sheet). Test: `bash tests/smoke.test.sh` (480 px, about 3 s).
- Worked film: `~/agent-work/motion/T1461/film/` (`film.py` beats, `render.py`, `audio/score.py`, `make_subs.py`, `encode.sh`, `deliver.sh`).
- Guide: `guide ink-wash`.
