"""T1450 score (worked example, T1451 calm remix) + VO mix, numpy only: a warm pad per beat, one soft cue per picture beat, dark FFT reverb, 7 kHz low-pass, VO ducking.

python3 score.py  -> audio/score.wav (music alone), audio/vo.wav (placed narration), audio/mix.wav (ducked, not normalised)
Calm rule (T1451): bed >= 18 dB under the VO while it speaks, nothing above 7 kHz, bells at MIDI <= 81, one layer per cue.
Steady rule (T1469): pad partials identical in L and R, no vibrato, no swell, no tremolo, so mono cannot beat;
check with scripts/film-modcheck audio/score.py (worst 0.3-10 Hz modulation <= 1 dB in L, R and mono).
"""
import json
import os
import subprocess
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TL = json.load(open(os.path.join(ROOT, "timeline.json")))
C, BT = TL["cue"], TL["beats"]
SR, DUR = 48000, TL["duration"]
N = int(SR * DUR)
rng = np.random.default_rng(1450)
L = np.zeros(N)
R = np.zeros(N)
RV = np.zeros((2, N))  # extra reverb send
BED = 0.30  # bed level in the mix; sets the gap under the VO
DUCK = 0.84  # duck depth while the VO speaks (0.84 = -16 dB)
LP = (6000, 8000)  # bed low-pass: cosine roll-off between these, -6 dB at 7 kHz


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def put(sig, t, pan=0.0, gain=1.0, verb=0.0):
    """Add a mono signal at t seconds, equal-power pan -1..1; verb = extra send to the reverb."""
    i = int(t * SR)
    if i >= N:
        return
    s = sig[: N - i] * gain
    a = (pan + 1) * np.pi / 4
    L[i:i + len(s)] += s * np.cos(a)
    R[i:i + len(s)] += s * np.sin(a)
    if verb:
        RV[0, i:i + len(s)] += s * np.cos(a) * verb
        RV[1, i:i + len(s)] += s * np.sin(a) * verb


def tt(sec):
    return np.arange(int(sec * SR)) / SR


def bell(f, dur=3.5):
    """Soft bell: fundamental, octave and one quiet inharmonic partial, 12 ms attack."""
    t = tt(dur)
    parts = ((1.0, 1.0, 1.0), (2.0, 0.3, 1.6), (2.76, 0.08, 2.4))
    s = sum(a * np.exp(-t * d / dur * 3) * np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6)) for r, a, d in parts)
    return s * np.minimum(1, t / 0.012)


def marimba(f, dur=1.6):
    t = tt(dur)
    s = np.sin(2 * np.pi * f * t) * np.exp(-t * 3.2) + 0.2 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 11)
    return s * np.minimum(1, t / 0.004)


def pluck(f, dur=1.4):
    t = tt(dur)
    s = sum((0.5 ** k) * np.sin(2 * np.pi * f * (k + 1) * t) * np.exp(-t * (4 + 3 * k)) for k in range(3))
    return s * np.minimum(1, t / 0.006)


def thump(dur=0.9, f0=95, f1=42, amp=1.0):
    t = tt(dur)
    f = f1 + (f0 - f1) * np.exp(-t * 9)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return amp * np.sin(ph) * np.exp(-t * 4.5) * np.minimum(1, t / 0.003)


def band_noise(dur, lo, hi):
    n = int(dur * SR)
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    fr = np.fft.rfftfreq(n, 1 / SR)
    X[(fr < lo) | (fr > hi)] = 0
    y = np.fft.irfft(X, n)
    return y / (np.abs(y).max() + 1e-9)


def tock():
    """Low wooden clock tick."""
    t = tt(0.08)
    return np.sin(2 * np.pi * 820 * t) * np.exp(-t * 70) * np.minimum(1, t / 0.002)


def whoosh(dur=1.2, lo=150, hi=1800, rise=True):
    t = tt(dur)
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2 if not rise else (t / dur) ** 2 * np.exp(-((t - dur) ** 2) * 40)
    return band_noise(dur, lo, hi) * env


# ---------- pad: four voices, four harmonics ----------
SECTIONS = [  # (start, end, midi notes, level)
    (0.0, 4.0, [38, 45, 54, 61], 0.8),
    (4.0, 8.3, [35, 42, 50, 57], 0.65),
    (8.3, 15.6, [31, 38, 47, 54], 0.85),
    (15.6, 17.35, [40, 47, 55, 62], 0.8),
    (17.35, 20.1, [33, 40, 49, 59], 0.85),
    (20.1, 22.8, [34, 41, 45, 52], 0.7),
    (22.8, 25.4, [38, 45, 50, 54], 0.85),
    (25.4, 30.8, [31, 38, 47, 57], 0.8),
    (30.8, 33.9, [33, 40, 47, 52], 0.85),
    (33.9, 36.3, [38, 45, 54, 57], 0.95),
    (36.3, 39.7, [40, 47, 55, 62], 0.8),
    (39.7, 42.5, [38, 45, 54, 64], 0.95),
    (42.5, 46.4, [35, 42, 50, 52], 0.5),
    (46.4, 50.0, [31, 38, 47, 54], 1.05),
    (50.0, 53.0, [33, 40, 49, 57], 1.1),
    (53.0, 61.0, [38, 45, 54, 61], 1.0),
]


def pad():
    out = np.zeros((2, N))
    xf = 1.4
    for k, (a, b, notes, lvl) in enumerate(SECTIONS):
        t0, t1 = max(0.0, a - xf / 2), min(DUR, b + xf / 2)
        if k == 0:
            t0 = 0.0
        i0, i1 = int(t0 * SR), int(t1 * SR)
        t = np.arange(i1 - i0) / SR
        fade_in = 0.06 if k == 0 else xf
        fade_out = 3.5 if k == len(SECTIONS) - 1 else xf
        env = np.minimum(1, t / fade_in) * np.minimum(1, (t1 - t0 - t) / fade_out)
        env = np.sin(np.clip(env, 0, 1) * np.pi / 2) ** 2
        for side in (0, 1):
            acc = np.zeros(len(t))
            for m in notes:
                f = hz(m)
                for h in range(1, 5):
                    amp = (1 / h ** 2) * (0.35 if m < 45 else 1.0)
                    acc += amp * np.sin(2 * np.pi * f * h * (t + t0) + m * h + side)
            out[side, i0:i1] += acc * env * lvl / len(notes) ** 0.5
    return out


P = pad()
L += 0.32 * P[0]
R += 0.32 * P[1]

# ---------- events: one soft gesture per beat ----------
ig = TL["ignite"]
put(thump(1.2, 110, 38, 1.0), ig - 0.01, 0, 0.8)
put(bell(hz(62), 4.5), ig, 0, 0.22, 0.6)
put(bell(hz(69), 4.0), ig + 0.03, 0.25, 0.08, 0.6)
# light: a low breath, then two notes
put(whoosh(0.8), C["light"] - 0.8, 0, 0.08)
for m, d, p in ((69, 0, 0), (74, 0.04, -0.3)):
    put(bell(hz(m), 4.0), C["light"] + d, p, 0.10, 0.7)
# question: four curious plucks while the "?" drifts in, a soft bloop on contact
for i, m in enumerate((55, 59, 62, 66)):
    put(pluck(hz(m)), C["question"] - 1.2 + i * 0.55, -0.5 + 0.25 * i, 0.10, 0.4)
put(bell(hz(69), 2.5), C["question"] + 1.6, -0.3, 0.10, 0.7)
put(thump(0.5, 70, 50, 0.4), C["question"] + 1.6, 0, 0.5)
# proof: a three-note chord on "clicks"
for m, p in ((64, 0), (69, -0.3), (76, 0.3)):
    put(bell(hz(m), 4.5), C["clicks"], p, 0.09, 0.8)
put(thump(0.8, 90, 45, 0.7), C["clicks"], 0, 0.5)
# bug: a low 3 a.m. clock over a quiet tritone, resolved on "name"
tk = BT["b4"]["at"] - 0.6
while tk < C["name"] - 0.1:
    put(tock(), tk, 0.25, 0.06)
    tk += 0.5
dr = tt(C["name"] - BT["b4"]["at"] + 0.6)
drone = (np.sin(2 * np.pi * hz(52) * dr) + np.sin(2 * np.pi * hz(58) * dr * 1.003)) * np.minimum(1, dr / 1.0)
drone *= np.exp(-np.maximum(0, dr - (len(dr) / SR - 0.3)) * 20) * 0.6
put(drone, BT["b4"]["at"] - 0.6, 0.4, 0.03)
for m, p in ((66, 0), (69, -0.2), (74, 0.2)):
    put(bell(hz(m), 3.5), C["name"], p, 0.09, 0.7)
put(thump(0.7, 85, 45, 0.6), C["name"], 0, 0.5)
# understood: two heartbeats fall into step on "yes"
t_ = BT["b5"]["at"] - 1.0
end = BT["b6"]["at"] + 0.5
k = 0
while True:
    ts = (0.25 + k) / 0.9
    if ts > end:
        break
    if ts > t_:
        put(thump(0.35, 75, 48, 0.5), ts, -0.25, 0.45)
    k += 1
k = 0
while True:
    tp = (np.pi / 2 - 1.7 + 2 * np.pi * k) / (2 * np.pi * 0.8)
    if tp > C["yes"]:
        break
    if tp > t_:
        put(thump(0.35, 68, 44, 0.5), tp, 0.35, 0.4)
    k += 1
for m, p in ((69, -0.2), (74, 0.2)):
    put(bell(hz(m), 4.0), C["yes"], p, 0.09, 0.8)
# building: one low marimba note per block, rising; a chord on the keystone ("alone")
lands = []
for i in range(11):
    if i == 5:
        continue
    side = "L" if i < 5 else "R"
    delay = 0.42 * i if side == "L" else 0.42 * (10 - i) + 0.2
    lands.append((BT["b6"]["at"] + delay + 0.33, -0.5 if side == "L" else 0.5))
lands.sort()
for (tl_, p), m in zip(lands, (50, 52, 54, 57, 59, 62, 64, 66, 69, 71)):
    put(marimba(hz(m)), tl_, p, 0.18, 0.3)
    put(thump(0.25, 120, 70, 0.25), tl_, p, 0.2)
for m, p in ((50, 0), (57, -0.3), (62, 0.3), (66, 0)):
    put(bell(hz(m), 5.0), C["alone"], p, 0.10, 0.9)
put(thump(1.0, 100, 40, 0.9), C["alone"], 0, 0.55)
# the kid: a low rising whistle as the spark is sent, five soft notes on "on"
g = tt(1.45)
fsw = 400 + 500 * (g / 1.45) ** 1.5
put(np.sin(2 * np.pi * np.cumsum(fsw) / SR) * np.sin(np.pi * g / 1.45) ** 2, C["on"] - 1.5, 0.1, 0.03, 0.7)
for i, m in enumerate((66, 69, 74, 78, 81)):
    put(bell(hz(m), 2.5), C["on"] + 0.012 + i * 0.09, -0.4 + 0.2 * i, 0.05 * (0.9 ** i), 0.8)
put(thump(0.5, 80, 55, 0.5), C["on"], 0.1, 0.4)
# memory: one low note left alone
g = tt(4.6)
put(np.sin(2 * np.pi * hz(50) * g) * np.minimum(1, g / 0.8) * np.exp(-g * 0.35), C["remember"] - 0.2, 0, 0.12, 0.6)
# reveal: a low rising breath with the wave, a few soft notes on "now"
put(whoosh(2.6, 150, 1500), C["happened"] - 2.0, 0, 0.10, 0.8)
put(thump(1.6, 70, 32, 1.0), C["happened"] - 0.05, 0, 0.55)
for m, p in ((50, 0), (57, -0.4), (62, 0.4), (69, 0)):
    put(bell(hz(m), 6.0), C["happened"], p, 0.08, 1.0)
for k in range(12):
    tk = C["now"] - 0.3 + rng.uniform(0, 4.5) ** 1.2
    m = rng.choice([74, 76, 78, 81])
    put(bell(hz(m), 2.5), tk, rng.uniform(-0.8, 0.8), rng.uniform(0.02, 0.035), 0.9)
# take it: final warm chord and a ring across the floor
put(whoosh(0.9, 150, 1500, False), C["take"] - 0.2, 0, 0.05, 0.6)
for m, p in ((50, 0), (57, -0.3), (62, 0.3), (66, 0)):
    put(bell(hz(m), 6.5), C["take"], p, 0.10, 1.0)
put(thump(1.4, 90, 36, 0.9), C["take"], 0, 0.55)
put(bell(hz(62), 4.0), TL["card"] + 0.4, 0, 0.06, 1.0)

# ---------- reverb (FFT convolution with a dark, decaying stereo noise tail) ----------
dry = np.stack([L, R])
ir_t = np.arange(int(3.2 * SR)) / SR
ir = rng.standard_normal((2, len(ir_t))) * np.exp(-ir_t * 6.9 / 2.9)
ir[:, : int(0.012 * SR)] = 0
kern = np.ones(24) / 24
ir = np.stack([np.convolve(ch, kern, "same") for ch in ir])
ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
nfft = 1 << int(np.ceil(np.log2(N + len(ir_t))))
send = dry * 0.22 + RV
wet = np.stack([np.fft.irfft(np.fft.rfft(send[c], nfft) * np.fft.rfft(ir[c], nfft), nfft)[:N] for c in range(2)])
music = np.tanh((dry + 0.4 * wet) * 1.4) / 1.4
# warm tilt, then the low-pass (after the tanh glue, which adds harmonics)
fr = np.fft.rfftfreq(N, 1 / SR)
eq = np.interp(np.log10(np.maximum(fr, 1)), np.log10([1, 40, 90, 180, 400, 1200, 2500, 5000, 24000]),
               [-18, -9, -4, 0, 1, 0, -2, -5, -5])
lp = np.clip((LP[1] - fr) / (LP[1] - LP[0]), 0, 1)
gain = 10 ** (eq / 20) * np.sin(lp * np.pi / 2) ** 2
music = np.stack([np.fft.irfft(np.fft.rfft(music[c]) * gain, N) for c in range(2)])
tail = np.arange(N) / SR
music *= np.clip((DUR - tail) / 2.0, 0, 1)


def write(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x.T * 32767).astype("<i2").tobytes())


def lufs(src):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", src, "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True, check=True).stderr
    return float(err.rsplit("I:", 1)[1].split()[0])


# ---------- VO: level each clip to -16 LUFS (a peaky clip came out of Kokoro 4-8 dB quiet), limit, place ----------
vo = np.zeros(N)
spans = []
for b, info in BT.items():
    src = os.path.join(ROOT, "vo", "render", "audio", b + ".m4a")
    af = "volume=%.2fdB,alimiter=limit=0.89:level=false:latency=1" % (-16 - lufs(src))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-af", af, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype="<f4").astype(float)
    i = int(info["at"] * SR)
    vo[i:i + len(x)] += x[: N - i]
    on = np.nonzero(np.abs(x) > 0.01)[0]
    spans.append((info["at"] + on[0] / SR, info["at"] + on[-1] / SR))

# ducking: DUCK deep over each spoken line, 0.5 s in before it, 0.5 s hold and 0.6 s out after it (no pumping between words)
tg = np.arange(N) / SR
d = np.zeros(N)
for a, b in spans:
    d = np.maximum(d, np.clip(np.minimum((tg - a + 0.5) / 0.5, (b + 1.1 - tg) / 0.6), 0, 1))
duck = 1 - DUCK * np.sin(d * np.pi / 2) ** 2
mix = BED * music * duck + np.stack([vo, vo]) * 1.0
write(os.path.join(HERE, "score.wav"), music)
write(os.path.join(HERE, "vo.wav"), np.stack([vo, vo]))
write(os.path.join(HERE, "mix.wav"), mix * 0.8)
print("peak music %.2f mix %.2f" % (np.abs(music).max(), np.abs(mix).max()))
