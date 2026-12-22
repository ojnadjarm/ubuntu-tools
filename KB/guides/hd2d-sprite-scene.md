# HD-2D scene: pixel-art sprites in a lit 3D diorama (Octopath / FF Brave Exvius look), made with code
Words: HD-2D, Octopath, diorama, sprites in a 3D scene, Blender

Not for flat pixel maps or painted cards. Set script: Tiny_Epic_Narrator `arte/hd2d/cripta_hd2d.py` (PR #3);
sprites: `/hd2d-sprite-character`. Each sprite frame is a keyed vertical plane, one visible per scene frame.

- Cost is GPU-bound and linear in samples (~1.2 s each): 8 TAA samples look the same as 16 (19 vs 46 s a frame at
  1080p); two Blender processes in parallel gave no gain. Run one at a time.
- Volume factor low (0.4-0.8) on many cyan lights, or the fog washes grey-green. World volume showed no shafts; a fog
  cube with Principled Volume did.
- Shadow pool overflow with many lights: `shadow_pool_size = "1024"` and `shadow=False` on small candle lights.
- Scale a plane without `transform_apply` and Object coords stay local (2 giant bricks). A plane rotated 90° on X is
  still flat in local XY: read Generated Y. bmesh half-arch: after rotation (pi/2, 0, 0) delete `v.co.y < 0`.
- Pixel scale: plane metres per sprite px = PX * depth * (36 / lens) / 1920 keeps every sprite on one screen grid; more
  detail = raise spec `scale` and shrink the plane pixel by the same ratio.
- Blades must point at the enemy (dir (-0.66, 0.62, 0.42) at yaw -0.6): vertical or by-the-head guards cover the face.
  Wide low base for battle idles. A round cone blade reads as a light-saber: diamond-section SDF with fuller and edges.
- An emissive 'ice' blade blooms to white: a blue steel ramp with `kind: metal` keeps it bluish; runes as dots at emission 0.5.
- Gold bands on every plate read as stripes: one band per piece, 1 px rivets, hollow lames.
- Emissive props: the tomb glow plane must sit above the rim box (z 1.71); a flat emissive plane reads as a screen,
  noise-ramped emission + low volume reads as mist. Falling stones and puffs stay out of the party side (x < 0.6).
- Wall props above z ~6.4 at y 12.4 fall out of frame (lens 58, pitch 19). Window spot: 8000 W, blend 0.9 (14000 W blew
  a white disc).
