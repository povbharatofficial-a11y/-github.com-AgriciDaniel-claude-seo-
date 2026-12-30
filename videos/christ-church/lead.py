"""Two seconds of flight sound before the voice. python lead.py mix.wav out.wav"""
import sys, wave, numpy as np
SR = 44100; L = 2.0; rng = np.random.default_rng(8)
with wave.open(sys.argv[1]) as w: m = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2) / 32768
n = int(4.0 * SR); t = np.arange(n) / SR; out = np.vstack([np.zeros((int(L * SR), 2)), m])
def band(x, lo, hi): f = np.fft.rfftfreq(len(x), 1 / SR); X = np.fft.rfft(x) / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4); y = np.fft.irfft(X, len(x)); return y / np.abs(y).max()
for c in (0, 1):
    low, high = band(rng.normal(size=n), 120, 700), band(rng.normal(size=n), 600, 3200); g = np.minimum(1, t / .15) * np.interp(t, [0, 1.6, 2.05, 3.3, 3.65, 4.0], [.6, 1, .2, .2, .34, 0])
    out[:n, c] += (low * .55 + high * .3 * (1 + np.sin(2 * np.pi * 1.4 * t + c * 1.6)) * .5) * g * .8
x = np.arange(int(1.2 * SR)) / SR; out[:len(x)] += (np.sin(2 * np.pi * (46 * x + 5 * (1 - np.exp(-18 * x)))) * np.exp(-3.4 * x) * .45)[:, None]
out *= .94 / max(.94, np.abs(out).max())
with wave.open(sys.argv[2], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())
