# Procedural world validators (z-fight, floating, overlap, stairs, materials) and hallway streaming

Index: generated world glitches as validators counting a class to 0 over every seed: coplanar/z-fight over every surface kind pair, floating props, prop overlaps, stair orientation + reachability, kerb gaps, material audit; hallway streaming (walk time > build time, stream on entry, chunked worker posts, 0 pops) (T1405, Mooblox T1382-T1394) · triggers: procedural, procedural generation, z-fighting, z-fight, flicker, flickering, coplanar, floating, overlap, stairs backwards, placement, validator, seeds, material audit, hallway, streaming, pop, popping, stutter, island swap, level load, three.js world · verified 2026-10-27
A generated world glitches (z-fight, floating or overlapping props, wrong-facing stairs, wrong materials, a pop when the next
area loads): one validator per glitch class over every seed, the test asserts 0. Not for hand-built levels: fix the instance.

## Pitfalls
- Fix the generator, not the instance, and widen the audit to every surface-kind pair the first time: the coplanar audit took
  3 rounds (T1382, T1386, T1389) because each fix covered only the reported pair; the owner found each gap by eye.
- The material audit found what stills missed: 535 wrong-layer parts in 59 of 97 models, and a vertex that made a house a
  98 km line since round 2 (T1374 r20).
- Direction is not enough: a stair facing a prop head-on points the right way and is unusable. Check reachability.
- Hallway streaming (owner: "the last part of the puzzle"): the walk at run speed must outlast the next area's worst build plus
  a margin (T1394: bridges 6 → 38 m for a 1.9 s build), build on entry, post worker results in parts, let fog hide the swap.
- Draw characters only in the current area: kids on far islands looked wrong against far stand-ins (owner, round 1).
- These are tier `content` in `change-class` (tsc + vitest related, no perf gate); only hallway and streaming are `engine`.

Pointer: `~/projects/personal/mooblox/client/test/world/` (coplanar, placement, stairs, kerb, surface-audit, hallway).
