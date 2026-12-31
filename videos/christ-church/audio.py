"""Music bed and sound effects made from numbers (nothing to license), mixed under the voice.
usage: python audio.py voice.wav out.wav [clear] [timing.js]   (clear: voice well in front, quieter music; timing.js moves the sounds to a new recording)"""
import sys, re, json, wave, numpy as np
_J = next((open(a).read() for a in sys.argv if a.endswith('.js')), ''); P = np.array(json.loads(re.search(r'PAIRS = (.*?);', _J)[1])) if _J else np.array([[0., 0.], [99., 99.]])
M = lambda x: float(np.interp(x, [0, *P[:, 0]], [0, *P[:, 1]]) + max(0, x - P[-1, 0]))
SR = 44100; DUR = float(re.search(r'END = ([\d.]+)', _J)[1]) if _J else 57.4; N = int(SR * DUR); t = np.arange(N) / SR; rng = np.random.default_rng(4); fx = np.zeros((N, 2)); mus = np.zeros((N, 2))
def band(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR); X = np.fft.rfft(x); X *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4); y = np.fft.irfft(X, len(x)); return y / (np.abs(y).max() + 1e-9)
def env(a, b, i=.4, o=.4): return np.clip((t - a) / i, 0, 1) * np.clip((b - t) / o, 0, 1)
def add(buf, at, y, g=1, pan=0):
    if buf is fx: at = M(at)
    s = max(0, int(at * SR)); y = y[: N - s]; buf[s:s + len(y), 0] += y * g * (1 - max(0, pan)); buf[s:s + len(y), 1] += y * g * (1 + min(0, pan))
def bed(a, b, lo, hi, g, wob=0, **k):
    a, b = M(a), M(b)
    for c in (0, 1): fx[:, c] += band(rng.normal(size=N), lo, hi) * env(a, b, **k) * g * (1 + wob * np.sin(2 * np.pi * .23 * t + c * 1.4 + np.sin(t * .7)))
def whoosh(at, d=.7, g=.3, lo=300, hi=3800):
    n = int(d * SR); x = np.linspace(0, 1, n); y = band(rng.normal(size=n), lo, hi) * np.sin(np.pi * x ** 1.6) ** 2; add(fx, at - d * .62, y * (1 - x * .5), g, -.2); add(fx, at - d * .62, y * x, g * .6, .3)
def hit(at, g=.6, f=44):
    x = np.arange(int(1.6 * SR)) / SR; add(fx, at, np.sin(2 * np.pi * (f * x + 5 * (1 - np.exp(-18 * x)))) * np.exp(-3.6 * x) + band(rng.normal(size=len(x)), 60, 900) * np.exp(-16 * x) * .5, g)
def tone(at, f, d, g, hs=((1, 1),), pan=0):
    x = np.arange(int(min(d * 5, 5) * SR)) / SR; add(fx, at, sum(a * np.sin(2 * np.pi * f * h * x) * np.exp(-x * h ** .6 / d) for h, a in hs), g, pan)
def bell(at, f=294, g=.22): tone(at, f, 1.1, g, ((.5, .6), (1, 1), (1.19, .7), (1.5, .4), (2, .6), (2.52, .3), (3.01, .2)))
def coin(at, g=.05): tone(at, 2600 + rng.random() * 2600, .09, g, ((1, 1), (1.47, .7), (2.09, .4)), rng.random() * 1.4 - .7)
def pop(at, g=.1): x = np.arange(int(.12 * SR)) / SR; add(fx, at, np.sin(2 * np.pi * (620 + 900 * x) * x) * np.exp(-34 * x), g)
def boing(at, g=.2): x = np.arange(int(.55 * SR)) / SR; add(fx, at, np.sin(2 * np.pi * np.cumsum(170 + 260 * x + 40 * np.sin(2 * np.pi * 11 * x)) / SR) * np.exp(-5 * x), g)
def claps(a, b, g=.05):
    for _ in range(int((b - a) * 130)): n = int(.02 * SR); add(fx, a + rng.random() * (b - a), band(rng.normal(size=n), 900, 4200) * np.exp(-np.arange(n) / SR * 210), g * (.4 + rng.random()), rng.random() * 1.6 - .8)
# places
bed(8.4, 14, 220, 1500, .06, .5); bed(14, 18.9, 250, 1600, .05, .6); bed(23.3, 25.5, 200, 1500, .06, .5); bed(50.4, 57.4, 180, 900, .08, .7, o=1.5); bed(25.6, 27.6, 300, 2500, .1, .9)
for c in (2.2, 4.0, 5.8, 8.4, 10.12, 14.03, 16.1, 18.93, 21.13, 23.33, 25.5, 30.2, 33.2, 35.15, 37.7, 41.55, 43.55, 47.05, 49.05, 50.45): whoosh(c, .5, .26)
for a, g in ((.05, .7), (4.4, .5), (12.95, .4), (18.3, .85), (28.8, .6), (32.3, .5), (39.45, .9), (49.1, .8), (54.5, .7)): hit(a, g)
for k in range(5): # knocking on the pulpit
    x = np.arange(int(.12 * SR)) / SR; add(fx, (2.5 if _J else .35) + k * .37, np.sin(2 * np.pi * 150 * x) * np.exp(-45 * x), .3)
for a in (8.9, 10.5, 14.15, 16.1, 19.1, 21.2, 24.4, 27.65, 34.05, 35.7, 38.85, 40.2, 44.3, 47.1, 50.7): pop(a)
for a in (24.4, 25.1, 27.7, 28.4, 41.0, 51.0, 51.9, 54.5): bell(a, 294 if int(a * 10) % 2 else 247, .17)
claps(17.6, 18.9); claps(27.7, 30.1, .06); claps(39.5, 41.3, .04)
for k in range(9): x = np.arange(int(.06 * SR)) / SR; add(fx, 23.4 + k * .21, (np.sin(2 * np.pi * 1450 * x) + rng.normal(size=len(x)) * .3) * np.exp(-70 * x), .09, .5 - k % 2) # hammers
for k in range(6): whoosh(30.8 + k * .3, .3, .13, 1500, 8000) # pages
for _ in range(60): coin(33.3 + rng.random() * 1.8)
for _ in range(36): coin(36.4 + rng.random() * 1.0)
for k in range(8): x = np.arange(int(.03 * SR)) / SR; add(fx, 39.7 + k * .22, np.sin(2 * np.pi * (2100 if k % 2 else 1700) * x) * np.exp(-160 * x), .13)
for k in range(11): x = np.arange(int(.025 * SR)) / SR; add(fx, 25.7 + k * .172, np.sin(2 * np.pi * 1700 * x) * np.exp(-190 * x), .1)
boing(44.05); boing(45.25, .26)
for k in range(9): x = np.arange(int(.05 * SR)) / SR; add(fx, 47.1 + k * .22, band(rng.normal(size=len(x)), 200, 1600) * np.exp(-90 * x), .12, .4 - .8 * (k % 2)) # steps
# music: quick plucked strings with a soft drum, 126 bpm
bpm = 126; beat = 60 / bpm; bar = beat * 4; chords = [(146.83, 174.61, 220, 293.66), (116.54, 174.61, 233.08, 293.66), (174.61, 220, 261.63, 349.23), (130.81, 196, 261.63, 329.63)]
for k in range(int(DUR / (beat / 2))):
    a = k * beat / 2; c = chords[int(a / bar) % 4]; f = c[[0, 2, 3, 1, 2, 3, 1, 2][k % 8]] * (2 if k % 8 in (2, 5) else 1); x = np.arange(int(.35 * SR)) / SR; add(mus, a, sum(np.sin(2 * np.pi * f * h * x) * np.exp(-(9 + 4 * h) * x) / h for h in (1, 2, 3, 4, 5)), .15, (-1) ** k * .4)
for b in range(int(DUR / bar) + 1):
    s = int(b * bar * SR); e = min(N, s + int(bar * 1.15 * SR)); x = np.arange(e - s) / SR; ev = np.minimum(1, x / .3) * np.clip((bar * 1.15 - x) / .5, 0, 1)
    if e > s:
        for j, f in enumerate(chords[b % 4]): mus[s:e] += (ev * .035 * sum(np.sin(2 * np.pi * f * h * x + j) / h ** 1.8 for h in range(1, 6)))[:, None]
for k in range(int(DUR / beat)):
    a = k * beat; x = np.arange(int(.3 * SR)) / SR
    if 32.2 < a < 33.1 or 7.4 < a < 8.3: continue
    if k % 2 == 0: add(mus, a, np.sin(2 * np.pi * (50 * x + 3 * (1 - np.exp(-30 * x)))) * np.exp(-12 * x), .34); add(mus, a, np.sin(2 * np.pi * chords[int(a / bar) % 4][0] / 2 * x) * np.exp(-7 * x), .16)
    else: y = x[: int(.1 * SR)]; add(mus, a, band(rng.normal(size=len(y)), 1200, 6000) * np.exp(-45 * y), .09)
    y = x[: int(.04 * SR)]; add(mus, a + beat / 2, band(rng.normal(size=len(y)), 6000, 14000) * np.exp(-95 * y), .05)
with wave.open(sys.argv[1]) as w: v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768; assert w.getframerate() == SR and w.getnchannels() == 1
v = np.pad(v, (0, max(0, N - len(v))))[:N]; v /= np.abs(v).max(); w = int(.12 * SR); level = np.sqrt(np.convolve(v ** 2, np.ones(w) / w, 'same')); CLEAR = 'clear' in sys.argv; duck = 1 - (.68 if CLEAR else .5) * np.clip(level / .1, 0, 1); duck = np.convolve(duck, np.ones(w) / w, 'same')[:, None]
fade = np.clip((DUR - t) / 1.1, 0, 1)[:, None]; mix = (mus * (.4 if CLEAR else .62) + fx * (.36 if CLEAR else .6)) * duck * fade + v[:, None] * .92; mix = np.tanh(mix * 1.05); mix /= np.abs(mix).max() / .94
with wave.open(sys.argv[2], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
