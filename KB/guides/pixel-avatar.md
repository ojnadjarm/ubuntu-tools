# Build pixel-art character sprites (NPC avatars) with lit sheets, normal maps, portraits and real walk cycles (`/pixel-avatar`)

Index: AAA pixel NPC sprites the T702 way: posed SDF character modules ray-marched to Nocturne ramps + outlines, 4-direction universal sheet (96 px cells, layout.json with step_px + glow track), OpenGL normal + emissive maps for Godot, 4 portraits; keyed walk (contact/down/passing/up, heel-toe, sway, counter-rotation) + spring follow-through; template + new-avatar, culled render ~0.7 s/frame; mitten hands with grip states (T702, T705, T712) · triggers: avatar, hands, hand pose, grip, gauntlet, npc, sprite, sprite sheet, character sprite, pixel character, pixel art character, walk cycle, gait, follow-through, overshoot, cape, robe, normal map sprite, portrait, godot sprite, T702, sdf sprite · skill /pixel-avatar · verified 2026-10-20

Not for tiles or maps (`/pixel-scene`), title/key art, or image-model sprites (rejected by the owner: "702 wins").

## Pitfalls
- Load matters: a 3-NPC build took 11 min wall at load ~21. Check `uptime` first.
- A solid SDF robe hides the feet at any stride: raise the hem cut over the leading foot (DarkSaddler showed 0 boot px).
- Springs with f0 near 2 per cycle resonate with the bob (Grok's plume at 1.9 swung ±4.5 and flickered); f0 2.6, gain 1 swings ±1.1.
- New pose knobs must default to the old pose: a shoulder shift on `hipx` changed Luna's idle, talk and portraits. Pixel-diff the non-walk rows.
- A cuff wider than the palm hides the hand under the 22° camera when it swings behind the elbow: keep the walk rest hand forward of the elbow; every frame ≥ 8 px of hand.
- Hands: HAND 0.95 reads as a stump, use 1.1-1.35; the grip hole sits inside the fist (`hand - 1.8 d - 0.85 n`); hand material `ao=0.25` or it goes brown; a palm-up hand seen end-on stays dark: turn it with `point` and add `bias`.
- Stamps, lines and dots are drawn after projection and do not turn with the yaw: keep them small and give them a `facing` vector.
- Godot canvas shader: `TEXTURE` read in a helper function does not compile and a `sampler2D` argument logs `custom_samplers.has(...)`: inline the read with `#define`.

Pointer: `~/.claude/skills/pixel-avatar/`
