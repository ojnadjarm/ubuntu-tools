---
name: familiars-style
description: Draw agents as "Familiars" - the owner's chosen creature look (T1515, look A) - soft toon 3D creatures with an ink outline, one stable creature per id, role worn as gear (CEO crown, PO, worker hard hat, crew) and five acted states (working, idle, talking, error, sleep), with a matching SVG for lists. Use for "Familiars", "agent avatars", "creatures", "court creatures", "agent mascot", or any new place an agent needs a face.
---

> Opt-in image model (T1632): create / draw / design / represent = make it yourself by code; an image model only when the requester asks for an AI image; a generated image is a concept, never the delivered asset.

# familiars-style: the Familiars, as a kit and a set of rules

Owner, 2026-11-09, on the three T1515 mock looks: "I like a lot the Familiars so A". Live in the fleet panel
(`~/agents/dashboard/static/next/js/`, the source of truth); `kit/` here is a copy to start another project from.

## Rules that always apply
1. **One creature per id.** `genome(id, role)` is the only source of looks: hue, build, eyes, topper, mouth, spots, tail.
   Never add a random or time-based trait; the SVG and the 3D body read the same genome.
2. **Role is gear, never colour:** ceo crown, po headset, manager bow tie, worker hard hat, crew bare. States are acted by pose
   (working at a laptop, idle sway, talking, error "!" and red pad, sleep "z" and dim), never by a label alone.
3. **Toon, not realistic:** two-tone shading + rim, ink back-face hull outline, no textures, no shadow maps.
   Colours are authored in display space and converted once in the composite.
4. **Calm budget:** sleeping creatures cost no frames; only awake ones ask for 30 fps; nothing runs on its own timer.
5. **Labels stay off bodies:** reserve the full box (x ± 0.65 s, y − 0.88 s … y + 0.76 s of drawn size s) for a creature.

## Kit (`~/.claude/skills/familiars-style/kit/`, plain ES modules, no build)
| File | Concern |
|---|---|
| `familiars/genome.js` | `genome(id, role)`, `ROLES`, `POSES`, `pose(state)`, `hash`, `hsl`, `css` (needs `rng` from `shapes.js`) |
| `familiars/svg.js` | `svg(genome, state)`: the list avatar, class `cr <state>` |
| `avatar.js` | `creature(id, state, role, opts)`: the one call screens use |
| `gl/familiars/geo.js` | primitives, bone rig, merged mesh |
| `gl/familiars/body.js` | `build(genome)` → `{mesh, bones, pose, update(t, weights)}`; the creature design lives here |
| `gl/familiars/glsl.js` | skinned toon body, ink hull, composite shaders (GLSL ES 3.0) |
| `gl/familiars/layer.js` | `createFamiliars({T, r, cam, quad})` → `draw(list, S, t, dt)`, `drop(id)`, `busy` |

`draw` takes creatures far to near as `{id, role, state, x, y, size, yaw, lift, squash, fade}` in target pixels (y up) and
needs three.js (`T`), a renderer `r`, a full-screen `quad(fs, uniforms, blend, extra)` helper and an HDR target `S.hdr`.
The panel's caller is `gl/creatures.js` (ring placement, entrance, leap, name tags).

## Measured (2026-11-09, Iris Xe, 1366×768, 15 creatures on the Court)
- 43 draw calls a frame for the whole stage (V1 mock: 388): 2 per creature (body + hull) + 1 composite per pass.
- 60 fps while interacting, 30 fps settled with awake creatures; ~4.3–5.3k triangles and 18–24 bones per creature, 1–3 ms to build.
- Projected body bounds in body units: x −0.83…0.92, y −0.25…2.08 (badge and pad included); `UNIT = 0.7`, `FEET = 0.58`.

## CEO: the Conductor (T1515-V4, 2026-11-10)
The orchestrator's animal form: one fixed, hand-built creature, not a genome draw. "Conductor" is the module name only;
every label on screen shows the orchestrator's display name (owner, 2026-11-10).
- Parts: floor-length navy coat with coral lining and 5 hem scallops, stand-up collar, gold spark clasp, cream head with
  navy cap, half-lid gold eyes, two ear tufts, coral spark-halo (ring + 8 spokes), ledger arm, conducting arm, hip lantern,
  3-bone tail with the lamp, and one mote per running agent (12 drawn at most) with mint threads while working.
- Palette: navy `#2a3466` / `#1d2340`, coral `#D97757`, cream `#f3e9dc`, gold `#e2b04a`, mint threads, red only for "needs you".
  Coral is the CEO's alone: `HUES` holds 238 where 24 was (same length, so every other creature keeps its hue slot).
- Files: `gl/familiars/ceo.js` (`build()` → `update(t, w, live)`, `BONES = 50`), `gl/familiars/ceo-motes.js`
  (`attach(rig, anchors)` → `sync(list, mesh)`, `step(...)`), `familiars/ceo-svg.js` (`ceoSvg(state, {motes, lamp})`).
  `creature(id, state, "ceo", opts)` and `layer.js` role `"ceo"` pick them; `live = {motes: [{id, hue}], lamp, failing}`.
- Measured (Iris Xe, 1366×768, Court with 13 creatures + the CEO): 43 draws a frame, 59.8 fps; the CEO is 2 draws,
  7940 vertices, 11744 triangles, 50 bones, motes and threads included.
- Pitfalls (measured): motes and threads as separate meshes would add 24 draws, so they are bones of the one mesh and a
  hidden mote has scale 0; a mote's hue is repainted in `aCol`/`aShade`, so the caller must set `needsUpdate` when
  `update` returns `recolor`; the shader's bone array is sized per creature (`body(50)` here, `body(28)` for the rest);
  24 live canvases on one page fall to 24 fps at 2560, so lists use the SVG twin and pass motes only from 48 px up;
  the stage scissor (x ±1.2 size, y −1.2…+1.6 size) bounds the mote rings (radius 1.3 units round y 2.2).
- Model sheet, 5 poses video, perf: `~/drop/T1515-V4/` (`index.html`, `poses.mp4`, `perf.json`, `before/`, `after/`).
- V5 polish (2026-11-10, measured): the Court box stretched to the tall side pane's grid row, so at 1366x768 the eye sat
  below the fold; `court.js` `fold(b)` clamps the fit box to the visible height (min 240 px). Lids are domes in the face cream (a darker lid read as a swollen bag), 0.62 eye radii deep so the iris never pokes through (0.53 did), with an
  ink half-torus on a bone at 0.22 eye radii; in the SVG a stroked sclera read as glasses, so the eye has no ring, only the lid line.
  The muzzle is a flush patch (z scale 0.03): a 0.09 deep sphere read as dough. Error keeps the normal colours (`tint: 0`). Parts that must not dim in sleep (halo ring,
  lamp) use `flag: 0`; sleep dims the rest by 0.14, not 0.42. Motes ride 2 tilted rings (r 1.18 / 1.0, tilt 0.5 / -0.42)
  round y 1.12; a thread is hidden when its hand-to-mote segment passes within 0.5 units of the face (25 of 100 in the SVG).
  SVG lamp r 10 at (86,32): fine = coral, talking = lighter + ring, needs you = red with "!" and 3 rays, readable at 48 px.
  A model sheet paints its grid as stills (one view per frame, then stops): 60.3 fps at 400-2560 where 24 live canvases gave 24.
  Court draws are 2 a creature + 15: 51 with 18 creatures, 43 with 14. Evidence: `~/drop/T1515-V5/` (`sheet.png`, `perf.json`).

## Pitfalls
- The scene renderer has no depth buffer: creatures need their own depth + MSAA target, then one composite. Drawing them
  straight into the HDR target sorts wrong.
- Headless Chromium falls back to SwiftShader (3 fps): measure with `--use-angle=gl-egl --ignore-gpu-blocklist --enable-gpu`.
- Every module `gl/creatures.js` imports is loaded by `tests/test_next.js` in Node: no DOM at module load.
- A new trait must draw from the genome's rng **after** the existing draws, or every existing creature changes.
- Guide: `guide familiars-style`.
