---
name: pixel-avatar
description: Build AAA pixel-art character sprites (RPG avatars / NPCs) the T702 way - each character is a small Python signed-distance model posed per frame, ray-marched to palette-ramp pixel art with outlines, plus OpenGL normal map, emissive mask, glow light track and 4 portraits, in a universal sheet Godot imports (rows = anim x down/left/right/up, 96 px cells, layout.json). Walk cycles come from a keyed gait (contact/down/passing/up, heel-toe roll, hip sway, hip/shoulder counter-rotation, pendulum arms), mitten hands with grip states (open/relaxed/hook/fist/grip on a staff, bow, sword or shield) and spring-damper follow-through for capes, robes, hair, plumes. Use for "avatar", "NPC sprite", "character sprite sheet", "pixel character", "walk cycle", "sprite normal map", "portrait", "T702 method", "new character", "Godot sprite sheet". Not for maps/tiles (T703) or title/key art (T704).
---

> Opt-in image model (T1632): create / draw / design / represent = make it yourself by code; an image model only when the requester asks for an AI image; a generated image is a concept, never the delivered asset.

# pixel-avatar: posed SDF characters -> lit pixel sheets

Origin and judged quality: T702 (owner: "702 wins"), walks refined in T705, hands rebuilt in T712. Guide: `guide pixel-avatar`.

## Workflow
```bash
S=~/.claude/skills/pixel-avatar/scripts
$S/new-avatar mira ~/agent-work/research/<date>/<T>/chars          # copy the template
python3 $S/preview.py --src <chars> mira walk /tmp/mira-walk.png    # 32 frames, ~5 s: iterate here
python3 $S/build.py   --src <chars> --out <out> mira                # every sheet + portraits + layout.json
python3 $S/sheet.py   --src <out>   --out ~/drop/<T> mira           # labelled sheet, maps strip, anims MP4
```
1. Copy the template (`templates/villager.py`); restyle in this order: `MATS` palette, silhouette prims in `build()`, then poses.
2. Iterate one anim with `preview.py` (rows down/left/right/up). Judge side views for gait, front for sway/bob. Read one PNG, not a loop of shots.
3. Build, then `sheet.py`; drop the sheet + MP4 for the owner. Godot reads `<name>.png`, `_n.png`, `_e.png`/`_g.png`, `layout.json`.
4. Keep palettes on `rig.RAMPS` (Nocturne AAA 57 colours); add a ramp there, never a free colour.

## Character module contract (see the template)
| Name | Meaning |
|---|---|
| `MATS` | `mats(name=ramp or (ramp, {kind, wrap, gamma, bias}))`; kind `cloth`/`skin`/`metal`/`emis` (emis -> emissive map) |
| `ANIMS` | ordered `{anim: frames}`: idle, walk, talk, signature; each becomes 4 rows |
| `GAIT` | `gait()` kwargs: stride, lift, bob_amp, sway, hip_yaw, sh_yaw, arm, stance, heel, arm_lag |
| `pose(anim, f)` | every knob for one frame (dict); `build()` reads only this |
| `build(anim, f)` | returns `(Model, MATS)`; space: +y up, +z forward (faces the down camera), feet on y 0, ~45 units tall |
| `HI`, `PORTRAIT`, `PFRAME`, `HEAD_Y`, `SIZE` | portrait stamps flag, 4 `(anim, frame)`, zoom + head share, head height, scale |
| `m.glow` | `(point, 0..1, rgb)` or None: per-frame light position written to layout.json for Godot |

## Walk recipe (what made T705 read as a walk)
- `g = gait(ph, **GAIT)`: 8 frames = contact, down, passing, up per foot; stance 0.55 (light) to 0.66 (heavy) of the cycle.
- Feet: `foot(ft, pitch, ankle_h, centre)` rolls heel-strike -> flat -> toe-off; legs by `ik()`.
- Pelvis: `b` (lowest at down, highest at up), `sway` over the stance foot, hips `yaw(off, g['pyaw'])`, shoulders `yaw(off, g['syaw'])` opposite.
- Arms: `swing_hand(rest, shoulder, g['arms'][i])` pendulum arc lagging the shoulders; the elbow bends going forward.
- Secondary: `follow(root_path(**GAIT), f0, zeta, ph)` = steady-state spring-damper offset. f0 1.4-1.7 heavy cloth (cape, robe), 2-2.6 hair/plume, 3+ stiff pads; zeta 0.22-0.4. Gain x1-2.5 per element; f0 near 2 resonates with the bob (big overshoot).
- Personality lives in GAIT + which springs exist: elder = short stance-heavy step + planted staff + robe hem kicked by the knees; ranger = long stride, short stance, high lift, big counter-rotation; knight = wide stance, deep down pose (`crouch`), rolling shoulders, heavy springs.
- Robes hide legs: warp the hem forward per leg (`x`-weighted foot z) and lift the hem cut over the leading foot so the boot shows.
- `layout.json` walk rows carry `step_px`: move the sprite that many px per frame (side view) and the planted foot does not slide.

## Hands (T712: `scripts/hands.py`)
- `wr = add_hand(m, el, hand, side, grip, palm, axis=None, size=HAND, cuff=(mat, r), point=None, reach=0.8)` adds palm, two-segment fingers and thumb, then returns the forearm end. End the sleeve/forearm cone at `wr`, never at `hand`, or its round tip swallows the palm. IK still targets `hand`, so arms and timing do not move.
- Grip states: `open`, `relaxed`, `hook` (bowstring), `fist`, `grip`. Passing `axis` (staff/bow up, sword blade dir, shield up) makes a fist whose curled fingers sit around that line through `hand`: the prop shows above and below, and the fingers are in front of it.
- Per-frame pose knobs `rgrip/lgrip`, `rpalm/lpalm` (palm normal hint) and `rpoint/lpoint` (the wrist bends toward it: a wave points up, a talk gesture opens palm up). Their defaults (relaxed, palm in/back) reproduce a hanging hand.
- Give hands their own material, `MATS['hand'] = dict(MATS['skin'], ao=0.25[, bias])` (gauntlets: a metal ramp), and set `m.sel = {'hand'}` in `build()`. The core then removes orphan hand pixels, puts the darkest step on the hand's shadow-side edge, and keeps stamps and lines from drawing over a hand that is in front of them.
- Size `HAND` 1.1-1.35 (palm about 4-5 px wide at SCALE 1.12). Under 1.0 the hand reads as a stump again. Add a value break between sleeve and hand: a `cuff` band (Mira belt, Grok dsteel) or a gold bell edge.

## Sheet layout (Godot)
- `<name>.png` albedo RGBA, cell 96x96, pivot (48, 88) = ground point; columns = frames, rows = `anim_dir` in `ANIMS` order x (down, left, right, up).
- `<name>_n.png` OpenGL (y-up) normal map, same grid -> CanvasTexture normal; `<name>_e.png` emissive mask (L); `<name>_g.png` albedo where emissive (additive glow pass).
- `<name>_portrait.png` + `_portrait_n.png`: 4 x 96 strip (talk, blink, open mouth, signature) rendered at 8 deg pitch, x2 supersampled.
- `layout.json`: `{name: {cell, pivot, anims: {anim_dir: {row, frames, step_px?, glow?: {frame: [x, y, strength]}}}}}`.

## Costs and pitfalls (measured, details in the guide)
- Cost scales with prims x near-silhouette pixels: villager-class (28 prims) 96 frames + 4 portraits = 37 s wall / 318 s CPU; DarkSaddler-class is ~5x per frame. `core.CULL` (coarse 1-ray pass) cut a frame 3.2 -> 0.66 s CPU, pixel-identical.
- `preview.py`/`build.py` use cpu_count-2 workers; check `uptime` first, never start on a saturated CPU.
- `pkill -f` patterns must be bracketed (`'[p]review.py'`) or the hook kills your own shell.
- A solid SDF robe hides the feet entirely: no amount of stride shows until the hem cut is lifted.
- Overlays (stamps/lines/dots) are 2D after projection: they do not rotate with yaw, keep them small.
- Hands (T712), measured: sphere hands about 3 px across at 1x read as stumps, and props ran through them. Palm-up hands seen end-on from the front come out dark: aim them sideways (`point`) and lift them with `bias`. A hand in front of an orb or stamp hides it, so move the prop above the palm. New prims change ray-march steps, which flips a few seam pixels elsewhere (Mira: 40 px outside the hands, 6,431 inside).
- Defaults of every new pose knob must reproduce the old pose exactly; pixel-diff the non-walk rows after a walk change (T705 caught a Luna idle regression this way). `tests/selftest.sh` checks gait invariants + one lit frame.
