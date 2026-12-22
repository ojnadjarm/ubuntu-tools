# Writing a character

## What a character module holds (see `templates/villager.py`)
| Name | Meaning |
|---|---|
| `MATS` | `mats(name=ramp or (ramp, {kind, wrap, gamma, bias}))`; kind `cloth`/`skin`/`metal`/`emis` (emis -> emissive map) |
| `ANIMS` | ordered `{anim: frames}`: idle, walk, talk, signature; each becomes 4 rows |
| `GAIT` | `gait()` kwargs: stride, lift, bob_amp, sway, hip_yaw, sh_yaw, arm, stance, heel, arm_lag |
| `pose(anim, f)` | every knob for one frame (dict); `build()` reads only this |
| `build(anim, f)` | returns `(Model, MATS)`; space: +y up, +z forward (faces the down camera), feet on y 0, ~45 units tall |
| `HI`, `PORTRAIT`, `PFRAME`, `HEAD_Y`, `SIZE` | portrait stamps flag, 4 `(anim, frame)`, zoom + head share, head height, scale |
| `m.glow` | `(point, 0..1, rgb)` or None: per-frame light position written to layout.json for Godot |

## The walk
- `g = gait(ph, **GAIT)`: 8 frames = contact, down, passing, up per foot; stance 0.55 (light) to 0.66 (heavy) of the cycle.
- Feet: `foot(ft, pitch, ankle_h, centre)` rolls heel-strike -> flat -> toe-off; legs by `ik()`.
- Pelvis: `b` (lowest at down, highest at up), `sway` over the stance foot, hips `yaw(off, g['pyaw'])`, shoulders `yaw(off, g['syaw'])` opposite.
- Arms: `swing_hand(rest, shoulder, g['arms'][i])` pendulum arc lagging the shoulders; the elbow bends going forward.
- Secondary: `follow(root_path(**GAIT), f0, zeta, ph)` = steady-state spring-damper offset. f0 1.4-1.7 heavy cloth (cape, robe), 2-2.6 hair/plume, 3+ stiff pads; zeta 0.22-0.4. Gain x1-2.5 per element; f0 near 2 resonates with the bob (big overshoot).
- Personality lives in GAIT + which springs exist: elder = short stance-heavy step + planted staff + robe hem kicked by the knees; ranger = long stride, short stance, high lift, big counter-rotation; knight = wide stance, deep down pose (`crouch`), rolling shoulders, heavy springs.
- Robes hide legs: warp the hem forward per leg (`x`-weighted foot z) and lift the hem cut over the leading foot so the boot shows.
- `layout.json` walk rows carry `step_px`: move the sprite that many px per frame (side view) and the planted foot does not slide.

## Hands (`scripts/hands.py`)
- `wr = add_hand(m, el, hand, side, grip, palm, axis=None, size=HAND, cuff=(mat, r), point=None, reach=0.8)` adds palm, two-segment fingers and thumb, then returns the forearm end. End the sleeve/forearm cone at `wr`, never at `hand`, or its round tip swallows the palm. IK still targets `hand`, so arms and timing do not move.
- Grip states: `open`, `relaxed`, `hook` (bowstring), `fist`, `grip`. Passing `axis` (staff/bow up, sword blade dir, shield up) makes a fist whose curled fingers sit around that line through `hand`: the prop shows above and below, and the fingers are in front of it.
- Per-frame pose knobs `rgrip/lgrip`, `rpalm/lpalm` (palm normal hint) and `rpoint/lpoint` (the wrist bends toward it: a wave points up, a talk gesture opens palm up). Their defaults (relaxed, palm in/back) reproduce a hanging hand.
- Give hands their own material, `MATS['hand'] = dict(MATS['skin'], ao=0.25[, bias])` (gauntlets: a metal ramp), and set `m.sel = {'hand'}` in `build()`. The core then removes orphan hand pixels, puts the darkest step on the hand's shadow-side edge, and keeps stamps and lines from drawing over a hand that is in front of them.
- Size `HAND` 1.1-1.35 (palm about 4-5 px wide at SCALE 1.12). Under 1.0 the hand reads as a stump again. Add a value break between sleeve and hand: a `cuff` band (Mira belt, Grok dsteel) or a gold bell edge.

## What went wrong before
- A solid robe hides the feet at any stride: lift the hem cut over the leading foot.
- Springs with f0 near 2 per cycle resonate with the bob (a plume at 1.9 swung 4.5 px and flickered); f0 2.6 with gain 1 swings 1.1.
- A shoulder shift on `hipx` changed Luna's idle, talk and portraits: a new pose knob defaults to the old pose; compare the rows you did
  not mean to change, pixel by pixel.
- A cuff wider than the palm hides the hand when it swings behind the elbow: keep the walk's rest hand in front of the elbow.
- The grip hole sits inside the fist (`hand - 1.8 d - 0.85 n`). A palm-up hand seen end-on stays dark: turn it with `point`, add `bias`.
  A hand in front of an orb hides it: move the prop above the palm.
- Stamps, lines and dots are drawn after projection and do not turn with the yaw: keep them small and give them a `facing` vector.
- Cost grows with prims times silhouette pixels.
