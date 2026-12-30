"""Music bed and sound effects made from numbers (nothing to license), mixed under the voice.
usage: python audio.py voice.wav out.wav"""
import sys, wave, numpy as np
SR = 44100; DUR = 69.6; N = int(SR * DUR); t = np.arange(N) / SR; rng = np.random.default_rng(4); fx = np.zeros((N, 2)); mus = np.zeros((N, 2))
def band(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR); X = np.fft.rfft(x); X *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4); y = np.fft.irfft(X, len(x)); return y / (np.abs(y).max() + 1e-9)
def env(a, b, i=.4, o=.4): return np.clip((t - a) / i, 0, 1) * np.clip((b - t) / o, 0, 1)
def add(buf, at, y, g=1, pan=0):
    s = max(0, int(at * SR)); y = y[: N - s]; buf[s:s + len(y), 0] += y * g * (1 - max(0, pan)); buf[s:s + len(y), 1] += y * g * (1 + min(0, pan))
def bed(a, b, lo, hi, g, wob=0, **k):
    for c in (0, 1): fx[:, c] += band(rng.normal(size=N), lo, hi) * env(a, b, **k) * g * (1 + wob * np.sin(2 * np.pi * .23 * t + c * 1.4 + np.sin(t * .7)))
def whoosh(at, d=.7, g=.3, lo=300, hi=3800):
    n = int(d * SR); x = np.linspace(0, 1, n); y = band(rng.normal(size=n), lo, hi) * np.sin(np.pi * x ** 1.6) ** 2; add(fx, at - d * .62, y * (1 - x * .5), g, -.2); add(fx, at - d * .62, y * x, g * .6, .3)
def hit(at, g=.6, f=44):
    x = np.arange(int(1.6 * SR)) / SR; add(fx, at, np.sin(2 * np.pi * (f * x + 5 * (1 - np.exp(-18 * x)))) * np.exp(-3.6 * x) + band(rng.normal(size=len(x)), 60, 900) * np.exp(-16 * x) * .5, g)
# places
bed(0, 1.3, 200, 1500, .16, .5, i=.02); bed(1.1, 13.2, 45, 240, .13, .2); bed(13, 17.45, 90, 700, .17, .3); bed(17.4, 26.7, 200, 900, .05, .6); bed(26.5, 31.2, 250, 1700, .19, .7, o=1.2); bed(35.8, 44.8, 400, 6500, .15, .15, i=.2, o=1.4); bed(35.8, 47, 40, 160, .16, .2); bed(47, 58.8, 220, 1200, .08, .6); bed(58.7, 63.6, 200, 1100, .08, .6); bed(63.5, 69.6, 45, 200, .1, .2, o=1.2)
for k in range(95): # fire crackle
    a = 13.2 + rng.random() * 4; n = int(.012 * SR); add(fx, a, rng.normal(size=n) * np.exp(-np.arange(n) / SR * 420), .1 * rng.random(), rng.random() - .5)
for k, a in enumerate(np.arange(3.1, 13, 1.06)): whoosh(a, .8, .05, 90, 700) # cars passing
for c in (7.71, 17.42, 26.67, 35.84, 58.72, 63.55): whoosh(c)
whoosh(1.9, 1.0, .42, 120, 2500)
for a, g in ((1.2, .55), (2.05, .8), (13.1, .75), (21.4, .4), (27.4, .5), (31.6, .4), (47.07, .85), (55.3, .9), (56.2, .4), (66.6, .8)): hit(a, g)
for a in (8.3, 10.1, 12.0, 23.9, 25.1, 33.6, 37.05, 38.35, 47.7, 57.7): # label pops
    x = np.arange(int(.12 * SR)) / SR; add(fx, a, np.sin(2 * np.pi * (620 + 900 * x) * x) * np.exp(-34 * x), .1)
for k in range(46): # counters tick
    for a, b in ((18.6, 21.4), (52.6, 55.25)):
        x = np.arange(int(.025 * SR)) / SR; add(fx, a + (b - a) * (k / 46), np.sin(2 * np.pi * 1700 * x) * np.exp(-190 * x), .05)
n = int(2.4 * SR); x = np.linspace(0, 1, n); add(fx, 44.67, (band(rng.normal(size=n), 200, 5000) * .6 + np.sin(2 * np.pi * np.cumsum(90 + 420 * x ** 2) / SR) * .3) * x ** 2.4, .38) # riser into the light
# music: dark pulse that opens up after the tunnel breaks through
bpm = 100; beat = 60 / bpm; bar = beat * 4; chords = [(55, 82.41, 130.81, 164.81), (43.65, 87.31, 130.81, 174.61), (65.41, 98, 130.81, 196), (49, 98, 146.83, 196)]
for b in range(int(DUR / bar) + 1):
    s = int(b * bar * SR); e = min(N, s + int(bar * 1.15 * SR)); x = np.arange(e - s) / SR; ev = np.minimum(1, x / .5) * np.clip((bar * 1.15 - x) / .6, 0, 1)
    for j, f in enumerate(chords[b % 4]):
        for c, d in enumerate((.9975, 1.0025)): mus[s:e, c] += ev * .055 * sum(np.sin(2 * np.pi * f * d * h * x + j) / h ** 1.7 for h in range(1, 7))
for k in range(int(DUR / (beat / 2))):
    a = k * beat / 2; f = chords[int(a / bar) % 4][[0, 2, 1, 3, 0, 2, 3, 1][k % 8]] * 2; x = np.arange(int(.3 * SR)) / SR; add(mus, a, sum(np.sin(2 * np.pi * f * h * x) / h for h in (1, 2, 3)) * np.exp(-13 * x), .05 + .03 * (a > 47), (-1) ** k * .35)
for k in range(int(DUR / beat)):
    a = k * beat
    if a < 2 or 44.7 < a < 47: continue
    x = np.arange(int(.3 * SR)) / SR; add(mus, a, np.sin(2 * np.pi * (48 * x + 3 * (1 - np.exp(-30 * x)))) * np.exp(-12 * x), .3 if k % 2 == 0 else .13)
    if a > 17: x = x[: int(.05 * SR)]; add(mus, a + beat / 2, band(rng.normal(size=len(x)), 5000, 14000) * np.exp(-80 * x), .05)
with wave.open(sys.argv[1]) as w: v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768; assert w.getframerate() == SR and w.getnchannels() == 1
v = np.pad(v, (0, max(0, N - len(v))))[:N]; v /= np.abs(v).max(); w = int(.12 * SR); level = np.sqrt(np.convolve(v ** 2, np.ones(w) / w, 'same')); duck = 1 - .5 * np.clip(level / .1, 0, 1); duck = np.convolve(duck, np.ones(w) / w, 'same')[:, None]
fade = np.clip((DUR - t) / 1.1, 0, 1)[:, None]; mix = (mus * .62 + fx * .6) * duck * fade + v[:, None] * .92; mix = np.tanh(mix * 1.05); mix /= np.abs(mix).max() / .94
with wave.open(sys.argv[2], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
