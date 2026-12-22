# A generated world glitches: one check per kind of glitch, over every seed
Words: procedural world, z-fighting, flicker, floating props, overlap, stairs, validator, streaming, hallway

A generated world glitches (z-fight, floating or overlapping props, wrong-facing stairs, wrong materials, a pop when the next
area loads): one validator per glitch class over every seed, the test asserts 0. Not for hand-built levels: fix the instance.

- Fix the generator, not the instance, and widen the audit to every surface-kind pair the first time: the coplanar audit took
  3 rounds because each fix covered only the reported pair; the owner found each gap by eye.
- The material audit found what stills missed: 535 wrong-layer parts in 59 of 97 models, and a vertex that made a house a
  98 km line since round 2.
- Direction is not enough: a stair facing a prop head-on points the right way and is unusable. Check reachability.
- Hallway streaming (owner: "the last part of the puzzle"): the walk at run speed must outlast the next area's worst build plus
  a margin, build on entry, post worker results in parts, let fog hide the swap.
- Draw characters only in the current area: kids on far islands looked wrong against far stand-ins (owner, round 1).

Code: `~/projects/personal/mooblox/client/test/world/` (coplanar, placement, stairs, kerb, surface-audit, hallway).
