# Cutaway plate art direction: draw a narrated technical-drawing plate (and the taste bar for any art direction)

Index: Cutaway plate art direction for learning games: ink-on-paper technical drawing, hatching, callouts on the spoken word, Byrne primaries, title block (signed); richness rules and look gate; button system (hatched section: primary/secondary/back/quiet/icon/toggle/tab, buttons.css); readouts on data plates (riveted maker's plate IN|TARGET|OUT + MISS, title-block tally with drum counter), cue layering; sheet changes (book-page turn held until the plate draws, press guard); kit ~/agents/kits/cutaway + starter; taste bar for any art direction (T71 verdicts); not the default look; skill /cutaway-style is a router to reference/*.md (T71, T75, T91, T96, T97, T101) · triggers: readout, readouts, tally, data plate, title block tally, dimension, drum counter, layering, z-order, button, buttons, cta, primary, secondary, quiet, hatch, cutaway, blueprint, technical drawing, explainer, plate, art direction, taste, drawing, hatching, callout, title block, patent, byrne, learning game, three.js, orthographic, mockup, art, style, look, visual quality, starter, sheet change, page turn, view transition, transition, transitions, legibility, press during load · verified 2026-10-20

Ticket: T71-T111 · Last verified: 2026-10-20 (T846 paths); 2026-09-26 kit tests 7 pass

## When to use
How-to: skill `/cutaway-style` (router to `reference/*.md`) and the kit. **Not the default look**: other projects explore
their own direction with mockups the owner judges. The taste bar below applies to any art direction.

## The standard of taste (owner's T71 verdicts)
| Mockup | Verdict | Why |
|---|---|---|
| Cutaway plate | "insanely good … the visual, art and good taste quality I want … 10 times better" | a real tradition (NASA cutaways, patent blueprints, Byrne's Euclid), faithful and dense |
| Rams plate | "good representation, not good art, but well designed … normal" | tidy, no tradition, no richness |
| Night bench | "a good attempt to represent 3D but not good quality" | faked depth (glow, bevels) reads as cheap |

Pick a real tradition and study it; one coherent idea; craft on every part; honest over impressive; build 2-3 mockups
and never ship a direction he has not seen.

## Owner choices
- Signatures (T81): `drawn: 'Claude', approved: 'Oscar Nadjar'`.
- Buttons (T91): B "hatched section" over title-block cells and keyed labels.
- Readouts (T95 → T97): loose centred text rows and a free-text tally were "lazy and out of tone"; he corrected "B" to "IS A": data plates.

## Exact commands
```bash
cd ~/agents/kits/cutaway && npm test            # 7 tests; `node --test test/` fails (directory read as a file)
cp -r ~/agents/kits/cutaway/starter ~/path/my-plate   # then the skill's reference/start-a-plate.md
node tools/fit-shots.ts left=slope,size         # per shot: what it cuts + nearest whole box on 5 viewports
node tools/shot.mjs http://127.0.0.1:18975/ 2560 out/s 1,8,18   # look gate per still
node tools/perf.mjs http://127.0.0.1:18975/
```

## Pitfalls (measured)
- **Sheet changes (T96)**: before, 8 blank and 75 white frames, the turn before the plate in 21/21 runs, a double press 2
  navigations; after, 0/0/0 and 10/10 presses. A leaf added at `pageswap` flashed a blank frame; without
  `preserveDrawingBuffer` 21 white frames; a clip-path turn stalled at 1920 (only transforms animate).
- **A press straddling the end of a page turn** (T107) clicked `<html>` and was lost; `turn.js` routes it after the turn. Measure with real presses.
- **Passing tests, empty look** (T75): framing and perf green, but 0.6 % primary, 48 % bare; owner-grade plates read 4.6-6.5 %.
  `look.mjs` gates it.
- **A title block cut at the frame edge** (T71, 2560): `framingFaults` over 5 viewports found 6 faults. Labels cut during
  narrated holds escape the static test: `heldFaults` checks every held moment.
- **Idle that was not idle**: the starter drew 180 frames in 3 s after the script ended; gate on `watching && playing` (2).
- **Dynamic `LineSegments2` truncated**: three caches `_maxInstanceCount` at the first draw.
- **Readouts (T97)**: 1 unit ≈ 0.62 px at 1920, so 14-unit labels read 8.7 px (use 18). Dotted leaders of 1.4-unit segments
  aliased (use dashed material). Keep the tally box 40 units from the plaque.
- **A sign on hatching is unreadable** (T109): the owner could not tell + from −; a paper ground behind the text fixed it.
- **Buttons**: ink/paper 13.5:1, blue hover 5.4:1, hatch 3.4:1; a chip inside a box is the anti-pattern.
- Headless stills without GPU flags fall back to software rendering.
- Stills after the script ended showed the wrong shot until the script was seeked to its end.

## Links
- Code: `~/agents/kits/cutaway/` (+ `starter/`); readouts `units/01-neuron/plate/parts/readout.ts`, sheet change `src/site/sheet/` (site repo)
- Reference: `~/agent-work/research/2026-09-24/T71/` (mockups, directions.md), `~/agent-work/research/2026-09-25/T91/mockups/buttons.html`
