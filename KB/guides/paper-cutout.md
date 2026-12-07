# Make a paper cut-out stop-motion diorama with code (layered card, real shadows, a narrated paper film)

Index: paper cut-out stop-motion diorama made with code (numpy + pycairo + OpenCV): hand-cut card on z planes, real cast shadows softening with the gap, contact shadows, lit cut edges, curl, paper textures, lamp pool, DOF, light through holes and vellum, puppets on twos; 84 s narrated paper film on entropy and the arrow of time (T1464) · triggers: paper cut-out, papercraft, paper diorama, layered card, shadow box, multiplane, stop-motion, kraft paper, Reiniger, Tearaway · skill /paper-cutout · verified 2026-11-03

Not for riso print (`/riso-print`), ink wash (`/ink-wash`), clean-line comics (`/ligne-claire`), true 3D (`/code-hero-render`).

## Pitfalls
- A glow piece on top read blown white, then dull tan; a hole in dark card with backlit vellum behind it (glow 0.5) reads as light. No lamp pool on a night card (`Light(pool=None)`).
- DOF and motion blur smeared screen-space captions: screen pieces skip DOF; restore the caption box after the blur.
- Init costs about 16 s: run it before the fork pool. `frame_key` dedupes frames on twos (1295 unique of 2013).
- A table in perspective: render it once top-down (`Cam(dist=1e6)`) and warp it per frame with a homography.
- A pull-back saw past the table's far edge: pad with a mirrored strip of plain boards (`BORDER_REFLECT` mirrored the cutting mat into view).
- Frame each cut on its own (16:9 framing dropped the cup out of 4:5; a wide 4:5 showed black under the floor): contact-sheet both full renders.
- Labels in the bottom 22 % hide under the captions. `sheet.py` crashes on a dir mixing 16:9 and 4:5 frames.
- Busy scenes run 3-5 s a frame per worker; a full cut took ~10 min on 12 workers under `heavy`.

Pointer: `~/.claude/skills/paper-cutout/scripts/papercut.py`; film `~/agent-work/motion/T1464/film/`
