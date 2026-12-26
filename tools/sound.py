"""Lay the scene voices end to end and synthesise an original music bed (no samples, nothing to license)."""
import json, sys
from pathlib import Path
import numpy as np
import soundfile as sf
video, lens = Path(sys.argv[1]) / "scenes", json.loads(sys.argv[2])
SR = 24000
n = round(sum(lens) * SR); voice = np.zeros(n, np.float32); pos = 0.0; cuts = []
for i, d in enumerate(lens, 1):
    a, _ = sf.read(video / f"{i:03}.wav", dtype="float32"); k = round(pos * SR); a = a[: n - k]; voice[k:k + len(a)] += a
    cuts.append(pos); pos += d
sf.write(video / "narration.wav", voice, SR)
t = np.arange(n) / SR; rng = np.random.default_rng(3); mus = np.zeros((n, 2))
chords = [(110, 130.81, 164.81), (87.31, 130.81, 174.61), (98, 146.83, 196), (82.41, 123.47, 164.81)]  # Am F G Em
bar = 60 / 84 * 8
for b in range(int(t[-1] / bar) + 1):
    s = round(b * bar * SR); e = min(n, round((b + 1.25) * bar * SR)); x = np.arange(e - s) / SR
    env = np.minimum(1, x / 1.2) * np.clip((1.25 * bar - x) / 1.4, 0, 1)
    for j, fr in enumerate(chords[b % 4]):
        for c, det in enumerate((0.997, 1.003)):
            mus[s:e, c] += env * 0.07 * sum(np.sin(2 * np.pi * fr * det * h * x + j) / h ** 1.8 for h in range(1, 6))
beat = 60 / 84
for b in range(int(t[-1] / beat)):
    s = round(b * beat * SR); x = np.arange(min(round(0.32 * SR), n - s)) / SR
    mus[s:s + len(x)] += (np.sin(2 * np.pi * (46 * x + 3.2 * (1 - np.exp(-28 * x)))) * np.exp(-11 * x) * (0.32 if b % 4 == 0 else 0.13))[:, None]
for c in cuts[1:]:  # soft whoosh into every new scene
    w = round(0.7 * SR); s = max(0, round((c - 0.4) * SR)); w = min(w, n - s); x = np.linspace(0, 1, w)
    noise = np.convolve(rng.normal(0, 1, w), np.ones(9) / 9, "same") * np.sin(np.pi * x) ** 3 * 0.16
    mus[s:s + w] += np.stack([noise * (1 - x), noise * x], 1)
mus *= np.clip((t[-1] - t) / 1.2, 0, 1)[:, None] * np.clip(t / 0.3, 0, 1)[:, None]
sf.write(video / "music.wav", mus / max(1, np.abs(mus).max() / 0.8), SR)
