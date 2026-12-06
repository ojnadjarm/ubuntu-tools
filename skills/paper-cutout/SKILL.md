---
name: paper-cutout
description: Paper cut-out stop-motion diorama made 100% with code (numpy + pycairo + OpenCV, CPU, headless) - hand-cut card pieces on parallel planes in a shallow box, real cast shadows that soften with the gap, contact shadows, lit cut edges, curl, paper fibre and tooth (cartridge, card, watercolour, kraft, vellum), a warm lamp pool, depth of field, light through holes and vellum, puppets on twos with a hand boil. Use for "paper cut-out", "papercraft", "paper diorama", "layered card", "shadow box", "multiplane", "stop-motion look", "Reiniger", "Tearaway", or a narrated film in that style (T1464).
---

> Opt-in image model (T1632): create / draw / design / represent = make it yourself by code; an image model only when the requester asks for an AI image; a generated image is a concept, never the delivered asset.

Triggers: paper cut-out, cut paper, papercraft, paper craft, paper diorama, diorama, layered card, layered paper, shadow box,
multiplane, stop-motion, stop motion look, cardboard set, kraft paper, craft knife, Reiniger, Norstein, Tearaway, paper theatre.

# paper-cutout: hand-cut pieces on z planes -> per-plane shadows -> lit paper -> photographed set

Engine: `scripts/papercut.py` (one module). Venv `~/.local/opt/inkwash` (numpy, opencv, pycairo; recipe in `/ink-wash`). Font (OFL)
in `fonts/`: Archivo Black; captions use the system Nimbus Mono PS Bold. `papercut.py` sets `FONTCONFIG_FILE` on import.
Not for riso print (`/riso-print`), ink wash (`/ink-wash`), clean-line comics (`/ligne-claire`) or real 3D (`/code-hero-render`).

## Steps (a narrated film; worked example `~/agent-work/motion/T1464/film/`)
```bash
PY=~/.local/opt/inkwash/bin/python; S=~/.claude/skills/paper-cutout; P=~/agent-work/motion/<T>/film
bash $S/tests/smoke.test.sh                                   # 4 PASS lines, about 10 s
mkdir -p $P/vo $P/audio && cp ~/agent-work/motion/T1464/film/{film.py,render.py,sheet.py,make_timeline.py,render_all.sh,encode.sh,deliver.sh} $P/
# 1. vo/unit.json ({name}word marks) -> /kokoro-narration -> make_timeline.py (silence before each line) -> timeline.json
# 2. film.py: S (scene starts), scene_<name>(t, cut) -> (pieces, cam, light, bg); caption_piece(t, cut) is a screen piece
$PY render.py look/s1 16x9 "t=2,9,25,46,66" 12 && $PY sheet.py look/s1 look/s1.jpg 4 480   # look-dev stills, Read the sheet
heavy run --ticket T<n> -- ./render_all.sh                    # both cuts natively (16:9 and 4:5); frame_key dedupe
$PY audio/score.py && ./encode.sh ~/drop/<T> && ./deliver.sh ~/drop/<T>
```

## API (`papercut.py`)
| Call | Gives |
|---|---|
| `cut(ring, seed, amp=0.22, step=0.9)` | a hand-cut outline: resampled, knife wobble, slightly rounded corners; shapes `circle rect rrect ellipse star blob` |
| `glyphs(s, size, family)` | cut letters: `[(ch, rings, advance)], width` in mm, ready for `Piece` |
| `Piece(rings, x, y, z, rot, sc, color, paper, seed, jit, glow, alpha, text, stroke, curl, id, screen)` | one card; rings `[outer, hole...]` in mm; `z` toward the camera; `text` printed ink lines; `glow` emission (vellum, lamp); `screen=True` = pixel coordinates, no parallax or DOF |
| `Cam(w, h, view_w, dist, x, y, sx, sy)` | pinhole looking down -z; `view_w` mm visible at z=0; `sx, sy` shift lens (px) |
| `Light(slope, soft, key, amb, strength, pool, pool_k, rim, ao, warm, maxgap)` | key light: shadow offset = gap x slope, blur = soft0 + soft1 x gap; `pool=(x, y, r)` lamp falloff, `None` for night |
| `render(pieces, cam, light, pose, focus, dof, bg)` | float RGB; `bg` colour or an image array (a pre-rendered table); `pose` drives the boil |
| `finish(img, pose, seed, grain, vignette, bloom, flicker)` | photograph the set -> uint8 RGB |
| `CARD`, `PAPER_KINDS`, `paper_texture(kind, size, seed)` | card colours; tileable paper luminance |

## The look (what made it read as paper)
1. Every outline goes through `cut()`; nothing is a perfect vector shape. Letters are cut glyphs, not drawn type.
2. Each plane casts onto every plane behind it: offset grows with the gap and the blur grows with it, so a card 2 mm off the wall
   has a crisp dark edge and one 60 mm off has a soft pale one. A contact (AO) term darkens tight gaps.
3. Cut edges catch the key light on one side and fall dark on the other (alpha gradient vs light direction); each piece has a
   faint curl gradient and its own paper texture (kraft specks, watercolour tooth, cartridge fibre).
4. Puppets on twos (`tp = floor(t * 12) / 12`) with `jit` nudges per pose; the camera on ones; shallow focus on the hero plane.
5. Light comes through paper: stars are pinholes, the sun is a hole lit through vellum, glow multiplied by the paper texture.
6. Show the craft: T1464's last shot pulls out of the box onto the cutting mat with the offcuts of every shape in the film.

## Pitfalls (measured, T1464)
- A glow piece on top read blown white at glow >= 1, then dull tan as plain card. A hole in the dark card with a backlit vellum
  disc behind it (glow 0.5, warm colour) reads as light. No lamp pool on a night card (`Light(pool=None)`).
- Depth of field blurred screen-space captions: screen pieces skip DOF. A horizontal motion blur on a pan smeared them too:
  restore the caption box afterwards with a feathered mask.
- Speed: a 5-plane 1080p frame took 2 s; per-plane ROI, downsampled blur for large sigma, caster bbox culling and `maxgap=160`
  brought it to 0.6 s. Busy scenes (kitchen, 560 atoms) run 3-5 s a frame per worker.
- Init (all paper textures plus a top-down table render) costs about 16 s: do it once before the fork pool (`film.init()`), never
  per worker. `frame_key` (pose, camera) dedupes on-twos frames: 1295 unique of 2013 in the 16:9 cut.
- A big flat surface seen in perspective (the table in the pull-back): render it once top-down (`Cam(dist=1e6)`) and warp it per
  frame with a homography; drawing it as pieces each frame cost several seconds.
- The taller 4:5 frame sees past the rendered table's far edge (a black band in the pull-back): pad the far side with a
  mirrored strip of plain boards; `BORDER_REFLECT` on the warp mirrored the cutting mat into the sky.
- Frame each cut on its own: a 16:9 framing put the falling cup out of the 4:5 frame, and a 4:5 view wider than the set's
  height (350 mm) showed black under the floor. Contact-sheet the whole 4:5 render, not only look-dev stills.
- Tags under the caption band were hidden (SAME ENERGY in both cuts): keep labels above the lower 22 % of the frame.
- Particles that fly on (twenty IR photons) drifted across the pan onto the next subject: fade them out by distance.
- `sheet.py` crashed on a dir mixing 16:9 and 4:5 frames: one look dir per cut.
- Full render (12 fork workers, `heavy`): 16:9 634 s (0.32 s a frame wall), 4:5 487 s; fixes re-render only their frame range.
