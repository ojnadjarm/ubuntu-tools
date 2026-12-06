---
name: riso-print
description: Risograph print look made 100% with code (numpy + pycairo + OpenCV, CPU, headless) - spot-ink plates drawn as density maps, AM halftone screens per plate angle, grain, paper tooth, ink starvation, drum banding, misregistration with per-print jitter, Neugebauer overprints (blue over fluorescent pink = purple), official Riso ink colours. Use for "risograph", "riso print", "riso zine", "two-colour print", "spot colour", "halftone", "misregistration", "screen print look", "overprint", or a narrated film in that style (T1463).
---

> Opt-in image model (T1632): create / draw / design / represent = make it yourself by code; an image model only when the requester asks for an AI image; a generated image is a concept, never the delivered asset.

Triggers: risograph, riso, riso zine, spot colour, spot ink, two-colour print, duotone print, halftone, halftone dots, grain touch,
misregistration, off register, overprint, fluorescent pink, Riso Blue, screen print look, zine, print texture, printed animation.

# riso-print: plates (density) -> screen -> ink texture -> register -> overprint on paper

Engine: `scripts/riso.py` (one module). Venv `~/.local/opt/inkwash` (numpy, opencv, pycairo; recipe in `/ink-wash`). Fonts (OFL) in
`fonts/`: Archivo Black (titles, captions), Space Mono Bold (lab labels), Anton, Space Grotesk; `riso.py` sets `FONTCONFIG_FILE` to
`fonts/fonts.conf` on import. Not for ink wash (`/ink-wash`), clean-line comics (`/ligne-claire`) or 3D (`/code-hero-render`).

## Steps (a narrated film; worked example `~/agent-work/motion/T1463/film/`)
```bash
PY=~/.local/opt/inkwash/bin/python; S=~/.claude/skills/riso-print; P=~/agent-work/motion/<T>/film
bash $S/tests/smoke.test.sh                                   # 7 PASS lines, about 2 s
mkdir -p $P/vo $P/audio && cp ~/agent-work/motion/T1463/film/{film.py,render.py,sheet.py,make_timeline.py,render_all.sh,encode.sh,deliver.sh} $P/
# 1. vo/unit.json ({name}word marks) -> /kokoro-narration -> make_timeline.py (silence before each line) -> timeline.json
# 2. film.py: S (scene starts), one scene_<name>(t, cut, blue, pink) per beat drawing into the two Plates; captions drawn in the frame
$PY render.py look/s1 16x9 "t=2,9,25,46,66" 11 && $PY sheet.py look/s1 look/s1.jpg 4 480   # look-dev stills, Read the sheet
heavy run --ticket T<n> -- ./render_all.sh                     # both cuts natively (16:9 and 4:5)
$PY audio/score.py && ./encode.sh ~/drop/<T> && ./deliver.sh ~/drop/<T>
```

## API (`riso.py`)
| Call | Gives |
|---|---|
| `Press(w, h, inks=("blue","fluorescent_pink"), paper="natural", angles=(15,75), seed=)` | the machine: screens, paper, textures, Neugebauer primaries |
| `press.print([dens_ink0, dens_ink1], k)` | RGB uint8; `k` = print number (`frame // 2`); grain and jitter cycle through `boil=3` states |
| `Plate(w, h)` | one ink's master: `.ctx` (cairo A8, alpha = ink density), `.add(field)` merges a numpy 0..1 field |
| `INKS`, `PAPERS`, `OVERPRINT` | Riso ink sRGB values; papers; overprint colours where multiply is wrong (fluorescents) |
| `text(ctx, s, x, y, size, family, anchor)`, `wrap_balanced` | type on a plate (baseline y); even caption lines, no widows |
| `wobble(densify(pts), amp, seed)`, `path` | hand-drawn polyline |
| `swatch_sheet(press, png)` | test print: every ink and overprint at 10-100 % |

## The look (what made it read as riso)
1. Two inks with meaning (T1463: blue = how light travels, pink = where it lands); their overprint is the third colour, held back for the payoff.
2. Every tone is a halftone: density in a plate is screened by a threshold map (round dot, 6.5 px cells at 1080 p, blue 15°, pink 75°),
   so a ramp of alpha "inks in" as growing dots. Solids stay solid but show tooth, starvation mottle and pinholes.
3. The second plate sits 3-4 px off register; every print adds a 0.6 px jitter and new grain, which gives the hand-printed boil.
4. A paper margin around the image and captions printed in ink in the bottom band; lab labels in Space Mono on a paper knockout.
5. Overprint by Neugebauer primaries (per-pixel coverage of each ink, every subset's colour), not plain multiply: Riso Blue x
   Fluorescent Pink by multiply is navy (0, 34, 133); printed it reads purple, `OVERPRINT` sets (84, 50, 148).

## Pitfalls (measured, T1463)
- `np.random.default_rng(seed)` rejects negative seeds: `wobble` takes `abs(seed)` (a scene passed `int(ys * 10)` with ys < 0).
- Wave fields drawn full frame ran under the captions: knock out a margin and the caption band on every plate after the scene.
- Labels at 22 px over halftone were unreadable at 1080 p; 27-30 px Space Mono on a paper knockout reads.
- A plane wave drawn as vertical crest bands read as "stripes" (the film's other motif): draw light as wavy rays instead.
- Dots are best drawn as one cairo path (new_sub_path + arc per dot, one fill): 18,000 dots stay well under 0.1 s.
- File size: a new grain, jitter and paper every print made the 88 s 16:9 master 627 MB at crf 16 (57.8 MB per 10 s at crf 20
  `-tune grain`). `Press(boil=3)` cycles 3 grain/jitter states over a fixed paper (screen scene 57.8 -> 10.1 MB per 10 s at crf 18,
  `-refs 8`); drawing on twos (`t = floor(t * 12) / 12`) halves the moving-wave scenes; crf 24 without `-tune grain` keeps the dots
  (wave scene 23.6 MB per 10 s; `-tune grain` cost 57 % more at the same crf).
- Speed (12 fork workers, `heavy`): about 0.26 s a frame wall for 1920x1080 with a full-frame two-slit field at half resolution.
