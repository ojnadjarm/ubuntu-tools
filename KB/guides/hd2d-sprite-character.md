# HD-2D battle sprite for any character (FF Brave Exvius / Octopath look) from a spec file

Index: HD-2D battle sprite for any character from a spec file (palette, plate/gladiator/robe/beast body, FFBE anime or lion/falcon/bear head, glowing sword/scimitar/staff, shield/orb, cape under the pauldrons, low/high guard, caster, brawler stance), 8-frame albedo + emissive + normal maps, Gamelyn pixel checksum selftest · triggers: HD-2D character, 2D HD sprite, FFBE sprite, brave exvius, octopath sprite, new hero sprite, party sprites, pixel knight, pixel mage, low guard · skill /hd2d-sprite-character · verified 2026-10-30

Not for Godot walk sheets (/pixel-avatar) or the 3D set (guide hd2d-sprite-scene). Modules and CLI: the skill's SKILL.md.

## Owner calls (2026-10-29)
- Heroes follow the character cards, not the game log (the log turned the lion gladiator human, the falcon vizier a
  sorceress). Ask for the cards; describe all four back and get a yes first.
- Steel blades unless the card says otherwise: Gamelyn a two-handed steel greatsword with a gold grip (`width` 2.9,
  `length` 31, no rune); the lion's scimitar steel. Steel ramp `#0b0e15`..`#eef2f6`, glow only on the edge (0.15).
- The vizier read "too simple" under a hood: no hood, a Dracula collar, stacked pauldron boxes with 0.13 gold rims and two
  spikes (rims at 0.2 read as solid gold), a tabard with a stamp.

## Pitfalls (measured)
- Stay at scale 1.6: a bigger scale shrinks the fixed-size eye stamps and changes the approved FFBE face.
- Hands are ~6 px: a rounded fist box + thumb cone, matte (`wrap` 0.55, `hand_bias` +0.5), TWO knuckle seams from the
  darker `hand_d`; four seams turned to a checker, metal shading to navy speckle. Thumbs and palms face `hands.VIEW`.
  Two-handed grip: hands 4.9 apart (2.8 fused into one lump). Elbow cops radius 1.7 (2.2 stole the read); gold cuffs
  smaller than the fist (2.5 looked like a gold ball).
- Check a x10 crop per frame for clipping, not the whole sheet: the staff at 3.4 out still grazed the pauldron rim
  (fix: spec `pose` moving the hilt +5.6 x, +1.2 z, staff (0.62, 1.0, 0.26)).
- Glowing blades go white in AgX: a saturated ramp topping at `#a8e0ff`, mask `glow` 0.55, emission = albedo² x 3.
  Spectral variant held cyan only with ramp top `#5adcc4`, Specular IOR Level 0, alpha 0.68 and an alpha aura plane.
- The god ray washes sprites: Gamelyn at x 1.6 lost the blade colour, at x 1.9-2.0 it held.
- Parts at nominal radii end inside a bigger body: draw straps as texture bands. Riders: on the shoulders, out and
  forward (sh + (-2.4, 6.4, 1.6)); drawn at 1x they blob, use `Scaled(m, c, k)` at 1.35-1.5x (T1431).
- Warm torches push maroon to salmon and brown to khaki: start fur ramps darker, bias 0.1.
- Stance hilt coordinates are absolute: a small body needs its own stance (kobold `skulk`). A spear along the facing
  foreshortens to a stub: aim it (0.72, 0.2, 0.62).
- Readability: snout to z 8.8 + open jaw reads reptile (7.4 read dog); frills in the scale hue (pink read as a bun);
  monkey: 1 px eyes and a V grin (2x2 eyes read as a skull); golden sheen only on the crown (on the body: tiger stripes).
- Party spacing: 2.5-3 m in depth between rows at lens 58 (0.5 m overlapped heads and feet).
- A held prop other than the orb: `offhand=None` keeps the stance's `off` hand; draw the prop in `extra()`.
- A sheath shows only on the off hip (x -6.8, forward 3.4) at yaw -0.6.
- Late-binding closures: a texture lambda capturing a reused name breaks in `extra()`; give closure vars unique names.
- Variant specs load `kobold.py` by path: copy the base with them. `glint` is opt-in so the Gamelyn checksum stays.

Selftest: `bash ~/.claude/skills/hd2d-sprite-character/tests/selftest.sh` (~70 s). Project: Tiny_Epic_Narrator PR #3.
