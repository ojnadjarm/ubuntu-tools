---
name: familiars-style
description: Agents drawn as Familiars, his toon creature look, role worn as gear. Use for Familiars, agent avatars, creatures, court creatures, agent mascot, any place an agent needs a face.
---

# familiars-style

His pick: "I like a lot the Familiars so A" (2026-11-09). The code is `~/agents/dashboard/static/next/js/{familiars,gl/familiars}/` and
`avatar.js`; for another project copy it from there. Screens call `creature(id, state, role)`; the 3D stage is `gl/creatures.js`.

1. **One creature per id.** `genome(id, role)` is the only source of looks: hue, build, eyes, topper, mouth, spots, tail. The SVG and the
   3D body read the same genome. A new trait draws from its random numbers after the old ones, or every creature changes.
2. **Role is gear, never colour:** po headset, manager bow tie, worker hard hat, crew bare. A role missing from `ROLES` wears a hard hat.
3. **State is acted by pose:** working at a laptop, idle sway, talking, error "!" on a red pad, asleep "z" and dim.
4. **Toon, not realistic:** two tones and a rim, an ink outline, no textures, no shadow maps.
5. **The orchestrator** is one hand-built creature: navy coat with coral lining, cream head, gold eyes, a halo, a lantern, one mote per running
   agent. Coral is its colour alone. On screen it carries the orchestrator's display name.
6. Sleeping creatures cost no frames. Names stay off the bodies.

Measure on the real GPU (`--use-angle=gl-egl --ignore-gpu-blocklist --enable-gpu`): headless Chromium alone runs at 3 fps.
