# Lit, living pixel-art map scene in Godot from a scene.json (pixel-scene skill)

Index: lit living pixel-art map scenes in Godot from one scene.json: terrain (paths, flagstone plazas, plateau cliff + stairs + waterfall, ponds/rivers), props, foliage via /pixel-foliage, Light2D + moon rim, particles, wind/water/fog/god-ray shaders, collision + walker check, still + seamless loop MP4 under headless weston; shrine template 74 s wall (T703, T707, T709) · triggers: map scene, pixel map, rpg map, game level, living scene, night map, shrine, river, waterfall, walkable map, collision map, scene loop, T703 method · skill /pixel-scene · verified 2026-10-20

Not for single plants (`/pixel-foliage`), characters (`/pixel-avatar`) or title/key art.

## Pitfalls
- A light inside a stone prop washes it white: lower the prop's detail by 0.14, energy 0.7, radius 56.
- The hokora light (1.6/130) plus the moon pool (2.0) blew the plaza white-green: hokora 1.0/100, moon pool 1.3/140.
- GPUParticles do not repeat with the period: the loop is a 30-frame crossfade with `t = (j+1)/fade`.
- The tilt-shift `post.gdshader` blurs the top 14 %: `look.dof` 0 (the shrine template) or keep crowns lower.
- pixel-foliage draws a whole tree as one sprite (pivot = ground); `PFPlacer` scales trees x1.25 to match T707 sizes.
- `new-scene` and `make-scene` have no `--help`: usage is their line-2 comment.

Pointer: `~/.claude/skills/pixel-scene/` (`reference/scene-spec.md`)
