# Make an AAA hero shot or character loop 100% with code (Blender EEVEE by script, numpy audio, no AI image)

Index: AAA hero shot / character or logo loop made 100% with code: Blender EEVEE by script (hero library: coat+SSS ceramic, clay, glass dot matrix, holo code, warm key + complementary rims + one volumetric shaft, f/0.45-1.0 bokeh halo, AgX + bloom), loop-safe pose(t) with SEAM check, numpy audio bed, levels + film grade, Discord ≤ 25 MB encode; 3 concepts → pick → stills → draft → final (T1415, T1417); film mode = narrated 45-90 s short from one open-gate render, 16:9 + 4:5, word-lit captions, numpy score on Kokoro cues (T1450); steady mono-safe pad, wobble check film-modcheck (T1469) · triggers: made with code, wobble, wou wou, beating, mono fold-down, viral video, short film, narrated film, x video, twitter video, hecho con código, no ai image, without ai, handcrafted render, hero shot, hero loop, character loop, logo loop, mascot, self-portrait, blender by script, bpy, eevee, discord art, bokeh, volumetric, procedural texture, loop seam, shocking and breathtaking · skill /code-hero-render · verified 2026-11-03

Quality bar: the T1415 droid (`~/agent-work/motion/T1415/out/agents-g.mp4`). Not for multi-shot edits, VO or titles
(/motion-video), rigged humans (/char3d) or pixel sprites (/pixel-avatar).

## Pitfalls
- The measured pitfalls (Blender 5 channelbags, Mix sockets, volume, bokeh, seam, film sound and wobble) are in SKILL.md.
- Never play the audio on this machine: `hero-audio` prints LUFS and peak only.
- Measure the loop seam on the lossless PNGs, not the mp4: H.264 gave 0.923 vs 0.960 where the PNGs gave 0.9827 vs 0.9823.
- End card over a bright bokeh field reads busy: a layer-0 libass `\p1` black box (`\1a&H48&\blur60`) behind the text fixes it with no re-render.
- Wobble measurement: take the envelope as sqrt(low-passed x**2); 10 ms RMS blocks alias 98-100 Hz chord difference tones to 2 Hz, and a Hilbert envelope shows 1.8 Hz beats that are not in the power.

Pointer: `/code-hero-render` skill; postmortem `~/agent-work/research/2026-10-27/T1417/POSTMORTEM.md`
