# Sound profiles from a reference file

`node skills/ui-sound-design/tools/analyze-sound.mjs <file.wav|mp3>` prints a profile; its field logic is in that script.

1. Start from `synthesis_suggestion`: load the recipe named in `recipe_starting_point`, override its defaults.
2. Steer further tweaks with the `VOCABULARY MATCH` terms (same words as the vocabulary bridge).
3. Aim for the same character, not a copy: synthesis differs from a recording; the Refine loop dials it in.

Traps:
- `pitch.confidence` below 0.4: noise-based; ignore `fundamental_hz`.
- A pure tone shows `bandpass` at its fundamental in `filter_estimate`: an artefact; use the oscillator frequency.
- Under 20 ms: frequency resolution is poor; trust the tonality class over frequencies.
- Stereo is mixed to mono; low-bitrate MP3 skews the spectrum (WAV is best).
- Layered sounds confuse harmonic analysis: go by centroid and brightness.

Harmonic pattern to synthesis: harmonic = one oscillator + filter; partially inharmonic = FM, non-integer ratio;
inharmonic = high-ratio FM or noise + filter; many harmonics = sawtooth or detuned layers.
