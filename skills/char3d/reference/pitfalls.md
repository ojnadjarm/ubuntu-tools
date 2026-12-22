# What goes wrong, per stage (Blender 5.0.1, distro build, Iris Xe)

**Body and face**
- MPFB face targets need the `faceunits01` + `visemes02` packs; without them `load_targets` returns silently (1.05 s, 0 keys): assert the shape-key count (92 with both packs, 9.6 s, cache the .blend).
- MPFB rigify rigs need `addon_utils.enable('rigify')` first (else NotImplementedError); `rigify_generate` of `human` = 706-930 bones in 1-5 s, `basic_human` 222 bones in 0.1-0.2 s.
- A linear shape-key blink cuts into the eyeball (lid 5 % off the eye, 80 deg travel -> 19.6 % deep mid-blink): rotate lid bones about the eye centre.
- EEVEE renders a refracting (Transmission) cornea black, raytracing on or off: use a Fresnel gloss / blended cornea (Alpha 0.08, Specular IOR Level 1, `BLENDED`) and a concave iris set inside the eyeball. UV-sphere eyeballs show the pole seam: point the pole forward.
- Cornea catchlight: a 2.5 % Fresnel cornea under a 0.25 m key gives 0-1 bright px; a specular-only eye light (`diffuse_factor` 0, 20 W, 0.1 m disc by the camera) gives 9-13. Iris albedo above ~0.15 reads pale grey: use half the colour.
- A blink keyed but never seen: the drivers overrode it, because the face rig published only ARKit names; it now publishes `blink.L/R` too.
- `Grid to Mesh` threshold defaults to 0.1 (0 verts on an SDF); `SDF Grid Fillet` gave 0 verts: use Offset(+r) then Offset(-r). SDF/voxel meshes have no UVs or loops: props only, never deforming parts.

**Rig and motion**
- Bone heat fails on code-built multi-shell bodies (100 % unweighted) or "succeeds" wrong on a proxy (toe on DEF-spine, mesh 55 mm under ground): use analytic capsule weights (0.006-0.069 s, min z -0.02 mm), transfer to garments.
- Rigify `IK_Stretch` defaults to 1.0: set 0, and keep every stance within 0.97 x leg length (0.5 m stride on a 0.99 m leg drifted 48 mm).
- Foot sliding is keying: bake IK targets every frame (0.13 mm drift); 14 sparse Bezier keys slid 64-108 mm.
- Pose-bone `.location` is bone-local (feet went sideways / 52 cm underground): convert with `bone.matrix_local.to_3x3().inverted()`; bake world positions after `frame_set`, never read F-curves.
- Blender 5.0 has no `action.fcurves`: use `bpy_extras.anim_utils.action_get_channelbag_for_slot(action, slot).fcurves`.
- CMU mocap contacts slide 9-29 mm raw: lock the ball of the foot (IK chain 3, smoothstep 3 frames) -> 0.0 mm; ankle-only locks leave 9-13 mm and pop. `import_anim.bvh` loses `global_scale` after `read_factory_settings`: call `io_anim_bvh.import_bvh.load` directly.

**Secondary**
- Surface Deform bind fails on the robe (`Target contains concave polygons`, even after split_concave): the robe stayed skin-only while its trims and the inner robe rode the cloth; secondary falls back to a Mesh Cache (overwrite) on the garment itself.
- Garment drape (2026-10-20): partly pinned bell sleeves and one-sided layer colliders never settle (17-49 mm a frame after 180 frames): pin sleeves, drape against the body only, refit layers after; settles in 60-71 frames (0.83 mm last frame).
- Cloth never converges to a loop (1.9-8.8 cm per-period error): take a late cycle and crossfade the seam over 8 frames in body-local space. Self-collision at 8k verts costs 9x (2.2 s/frame): sim a 2-5k cage, collide with a <= 1k proxy.
- Spring chains loop exactly with zeta 0.65-0.75 and 3 periods of pre-roll (<= 1e-5 rad); zeta 0.39 needs 10 periods.
- Drivers: only simple expressions run in `-b --factory-startup` (autoexec off); a driver on an unassigned material never updates.

**Lookdev and render**
- The distro Blender has no OpenImageDenoise or OSL: Cycles finals need the official tarball; EEVEE is the default (1080p 32 spp 6.9 s wide, 10.7 s close-up; 13x cheaper than Cycles CPU).
- EEVEE timings double at load 13-22 (parallel lanes): measure at load <= 3. SSS speckles at 32 spp in close-ups: 64 spp.
- Particle beards cost +5.4 s/frame and spray out ungroomed; 5.0 curves have 15x more geometry by default: keep the curve `resolution` low.
- AgX hides clipping (+4 EV = 0.07 % clipped): pair clip % with mean/p99 luma. The RGBA alpha includes the ground: mask the subject by projection.

**AAA asset (detail, retopo, UV, bake, LOD)**
- 4K set = 14.2M-tri high, ~329 s of bakes and 15.9 GB RSS per part: one bake at a time under the render lock; iterate at 2K (63 s per set) or 1K (15 s).
- QuadriFlow returns CANCELLED ("needs to be manifold") on voxel output even with 0 non-manifold edges: `remove_doubles(1e-5)` + `dissolve_degenerate`, else Instant Meshes `-d -b -f N/4` (pure-quad mode subdivides once).
- Weave at scale 400 aliases into moire in a unique 4K bake: weave and pores go in tiling detail normals, never in the unique bake.
- A tube robe baked a normal map with mean R 0.70 (0.5 expected): gate every bake on a flat-plane test (mean R/G 0.5 +- 0.02).
- The distro build lacks Draco (`libextern_draco.so`) and the glTF exporter writes no `MSFT_lod`: LODs are separate `<id>_LOD<n>.glb` files from gltfpack (`-si`), validated one by one.
- `BVHTree.overlap` misses coplanar UV triangles: use `bpy.ops.uv.select_overlap` (works headless). `Image.pixels.foreach_set` needs float32.

**QA** (the fixes live in `qa_metrics.py`: SG jitter, pseudo-normal depth, `layer_poke`, `video_loop`)
- Bone heat warns but `--python-exit-code 1` does not catch it: gate on unweighted count and min z.

**Export (glTF)**: hair as cards, no `export_apply`, one NLA track per clip, skinned meshes unparented, morph normals off: `stages/export.py` does each; keep it that way.
