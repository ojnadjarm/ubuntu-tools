"""Fixture score: the narration placed at its beat over a quiet pad -> audio/mix.wav."""
import json
import os
import subprocess
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TL = json.load(open(os.path.join(ROOT, "timeline.json")))
SR = 48000
N = int(SR * TL["duration"])
tg = np.arange(N) / SR
mix = 0.03 * np.sin(2 * np.pi * 110 * tg) * np.minimum(1, tg / 0.3)
for b, info in TL["beats"].items():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, "vo", "render", "audio", b + ".m4a"),
                          "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype="<f4").astype(float)
    i = int(info["at"] * SR)
    mix[i:i + len(x)] += x[: N - i]
st = np.clip(np.stack([mix, mix]), -1, 1)
with wave.open(os.path.join(HERE, "mix.wav"), "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((st.T * 32767).astype("<i2").tobytes())
print("mix", N / SR, "s")
