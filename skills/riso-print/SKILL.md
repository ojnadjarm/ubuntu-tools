---
name: riso-print
description: Risograph print look made with code. Use for risograph, riso print, riso zine, two-colour print, spot colour, halftone, misregistration, screen print look, overprint, a narrated film in that style.
---

# riso-print

Engine: `scripts/riso.py`; the docstrings explain the calls, `swatch_sheet` prints every ink. Python:
`~/.local/opt/inkwash/bin/python`. Fonts: Archivo Black for titles and captions, Space Mono Bold for labels.

## A film

`film-scaffold riso-print <name> --plan` prints the seven steps, from narration to delivery. Worked film: `~/agent-work/motion/T1463/film/`.
In `film.py` each `scene_<name>(t, cut, blue, pink)` draws into the two plates, captions included. `render_all.sh` renders both cuts.

## What makes it read as riso and not as a filter

1. Two inks with meaning (T1463: blue = how light travels, pink = where it lands); their overprint is the third colour, held back for the payoff.
2. Every tone is a halftone: density in a plate is screened by a threshold map (round dot, 6.5 px cells at 1080 p, blue 15°, pink 75°),
   so a ramp of alpha "inks in" as growing dots. Solids stay solid but show tooth, starvation mottle and pinholes.
3. The second plate sits 3-4 px off register; every print adds a 0.6 px jitter and new grain, which gives the hand-printed boil.
4. A paper margin around the image and captions printed in ink in the bottom band; lab labels in Space Mono on a paper knockout.
5. Overprint by Neugebauer primaries (per-pixel coverage of each ink, every subset's colour), not plain multiply: Riso Blue x
   Fluorescent Pink by multiply is navy (0, 34, 133); printed it reads purple, `OVERPRINT` sets (84, 50, 148).

## What went wrong before

- Wave fields drawn full frame ran under the captions: knock out a margin and the caption band on every plate after the scene.
- Labels at 22 px over halftone were unreadable at 1080 p; 27-30 px Space Mono on a paper knockout reads.
- A plane wave drawn as vertical crest bands read as "stripes" (the film's other motif): draw light as wavy rays instead.
- Dots are best drawn as one cairo path (new_sub_path + arc per dot, one fill): 18,000 dots stay well under 0.1 s.
- Speed (12 fork workers, `heavy`): about 0.26 s a frame wall for 1920x1080 with a full-frame two-slit field at half resolution.
- Grain makes huge files (627 MB for 88 s). `Press(boil=3)`, drawing on twos and crf 24 without `-tune grain` bring it to about 6 MB per 10 s.
