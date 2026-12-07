# 3D character by code: spec -> rigged, animated, rendered, QA'd character + glTF (char3d)

Index: code-driven 3D character in headless Blender 5.0.1: spec JSON -> MPFB body + ARKit-52/visemes face, hair curves + cards, garments, props, Rigify rig, baked clips (no foot slide), cloth + spring secondary, EEVEE Full HD renders, glTF (rig, morphs, one animation per clip, 0/0 validator), automatic QA (T1032) · triggers: 3d character, character, char3d, darksaddler 3d, mpfb, makehuman, rigify, rig, skin weights, arkit, blendshapes, shape keys, visemes, lip sync, eyelid, blink, beard, hair curves, hair cards, robe, cloth, spring bones, walk cycle, foot sliding, mocap, cmu, bvh, turntable, eevee, gltf, glb, morph targets, gltf_validator, character qa · skill /char3d · verified 2026-10-20

Not for pixel sprites (/pixel-avatar), game integration (/gamedev) or 3D shots without a character (/motion-video).

## Pitfalls
- Full list per stage: SKILL.md "Pitfalls". The ones it lacks:
- Cornea catchlight: a 2.5 % Fresnel cornea under a 0.25 m key gives 0-1 px over luma 0.93; a specular-only eye light
  (`diffuse_factor` 0, 20 W, 0.1 m disc by the camera) gives 9-13 px. Iris albedo above ~0.15 reads pale grey: use 0.5× the colour.
- Blink keyed but never seen: motion read `face.controls['blink.L']` while facerig published only ARKit names, so drivers
  overrode the keys; facerig now also publishes `blink.L/R`.
- The distro Blender has no OIDN: Cycles finals need the official tarball. EEVEE 1080p 32 spp = 6.9 s wide, 10.7 s close-up; timings double at load 13-22.

Pointer: `/char3d` skill; design `~/agent-work/research/2026-10-20/T1032/ARCH.md`
