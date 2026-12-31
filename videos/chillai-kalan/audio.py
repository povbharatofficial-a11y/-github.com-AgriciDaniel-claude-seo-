"""Music and sound effects made from numbers (nothing to license), left quiet enough for a voice to sit on top.
usage: python audio.py out.wav"""
import sys, wave, numpy as np
SR = 44100; DUR = 71.; N = int(SR * DUR); t = np.arange(N) / SR; rng = np.random.default_rng(4); fx = np.zeros((N, 2)); mus = np.zeros((N, 2)); X = lambda d: np.arange(int(d * SR)) / SR
def band(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR); s = np.fft.rfft(x) / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4); y = np.fft.irfft(s, len(x)); return y / (np.abs(y).max() + 1e-9)
env = lambda a, b, i=.4, o=.4: np.clip((t - a) / i, 0, 1) * np.clip((b - t) / o, 0, 1)
def add(buf, at, y, g=1, pan=0): s = max(0, int(at * SR)); y = y[:max(0, N - s)]; buf[s:s + len(y), 0] += y * g * (1 - max(0, pan)); buf[s:s + len(y), 1] += y * g * (1 + min(0, pan))
def bed(a, b, lo, hi, g, wob=0, **k):
    for c in (0, 1): fx[:, c] += band(rng.normal(size=N), lo, hi) * env(a, b, **k) * g * (1 + wob * np.sin(2 * np.pi * .19 * t + c * 1.4 + 1.3 * np.sin(t * .6)))
def whoosh(at, d=.6, g=.3, lo=300, hi=4200): x = np.linspace(0, 1, int(d * SR)); y = band(rng.normal(size=len(x)), lo, hi) * np.sin(np.pi * x ** 1.6) ** 2; add(fx, at - d * .62, y * (1 - x * .5), g, -.2); add(fx, at - d * .62, y * x, g * .6, .3)
def hit(at, g=.6, f=42): x = X(1.6); add(fx, at, np.sin(2 * np.pi * (f * x + 5 * (1 - np.exp(-18 * x)))) * np.exp(-3.4 * x) + band(rng.normal(size=len(x)), 60, 900) * np.exp(-16 * x) * .5, g)
def crack(at, g=.4, n=9, spread=.28):
    x = X(.35); add(fx, at, band(rng.normal(size=len(x)), 900, 9000) * np.exp(-38 * x) + np.sin(2 * np.pi * (170 * x + 6 * (1 - np.exp(-40 * x)))) * np.exp(-20 * x) * .6, g)
    for _ in range(n): d = rng.random() ** 1.5 * spread; y = X(.09); add(fx, at + .02 + d, (np.sin(2 * np.pi * (1800 + 4200 * rng.random()) * y) * .5 + band(rng.normal(size=len(y)), 2500, 12000)) * np.exp(-(70 + 60 * rng.random()) * y), g * .32 * rng.random(), rng.random() * 1.4 - .7)
def groan(at, d, g): x = X(d); p = 2 * np.pi * np.cumsum(330 * np.exp(-3.2 * x) + 70) / SR; add(fx, at, np.sin(p + .8 * np.sin(p * .5)) * np.exp(-3 * x / d) * np.minimum(1, x * 60), g)
def pop(at, g=.1): x = X(.12); add(fx, at, np.sin(2 * np.pi * (560 + 800 * x) * x) * np.exp(-34 * x), g)
def step(at, g=.14, pan=0): x = X(.2); add(fx, at, band(rng.normal(size=len(x)), 700, 5200) * np.exp(-17 * x) * (1 + .7 * np.sin(2 * np.pi * 46 * x)), g, pan)
def chime(at, f, g=.07): x = X(2.2); add(fx, at, sum(a * np.sin(2 * np.pi * f * h * x) * np.exp(-x * (1.6 + h)) for h, a in ((1, 1), (2.01, .4), (3.02, .18))), g, rng.random() - .5)
# wind and places
bed(0, 71, 160, 900, .085, .55, o=2.5); bed(0, 5.2, 500, 3200, .05, .7); bed(25.2, 29.2, 300, 1800, .05, .6); bed(43, 44.5, 300, 2400, .06, .6); bed(9.8, 13.9, 600, 4200, .035, .2); bed(52, 55.4, 500, 5200, .06, .25)
CUT = [.8, 1.5, 3.3, 5.2, 7.3, 9.8, 13.9, 18.1, 20.8, 23, 25.2, 27.6, 29.2, 43, 44.5, 46.3, 47.7, 49.2, 52, 53.7, 55.4, 57.9, 62.7, 65.2, 67.6]
for c in CUT: whoosh(c, .45 if c < 5 else .6, .34 if c < 5 else .2)
for a, g in ((.03, .8), (1.5, .45), (2.1, .55), (5.2, .7), (13.9, .4), (16.9, .7), (18.6, .55), (21.3, .55), (25.3, .6), (28., .75), (37, .5), (43, .5), (49.2, .4), (57.9, .4), (66.1, .7), (69.2, .6)): hit(a, g)
for a, g in ((2.52, .5), (3.72, .5), (4.97, .45), (25.95, .55), (26.2, .3), (26.7, .22), (65.9, .4), (67.4, .35)): crack(a, g)
for k in range(9): crack(1.6 + k * .1, .035, 2, .05)                                    # icicle growing
groan(25.98, 1.3, .16); groan(26.6, 1., .1); groan(8.2, 1.6, .05); groan(14.4, 1.8, .05)
for k in range(40): pop(10.2 + 2.7 * k / 40, .035)                                      # 40 days ticking
for k in range(14): x = X(.05); add(fx, 14.9 + 2 * (k / 14) ** .8, np.sin(2 * np.pi * (1500 - 70 * k) * x) * np.exp(-90 * x), .06)   # mercury falling
for k in range(3): step(43.15 + k * .58, .2, (-1) ** k * .3)
for k in range(9): step(58.0 + k * .628, .13, (-1) ** k * .3)
for k in range(5): whoosh(7.9 + k * 1.42 if k < 2 else 67.9 + (k - 2) * 1.42, .7, .07, 250, 1500)   # oar through water
for _ in range(60): x = X(.02); add(fx, 46.35 + rng.random() * 1.35, band(rng.normal(size=len(x)), 1500, 9000) * np.exp(-260 * x), .16 * rng.random() ** 2, rng.random() - .5)   # coals
bed(46.3, 47.7, 80, 500, .08, .4, i=.15, o=.15); bed(47.7, 49.2, 200, 1200, .04, .9, i=.15, o=.15)
for a in (5.8, 9.9, 14.1, 19.5, 31.3, 31.9, 34.5, 35.6, 48.1, 58.9, 59.6, 61.4, 68.9): pop(a, .1)
for a, f in ((30.2, 1175), (34.4, 880), (35.5, 988), (61.45, 1318), (61.8, 1568), (55.6, 1175), (56.4, 1318)): chime(a, f)
x = X(3); add(fx, 37.2, np.sin(2 * np.pi * np.cumsum(180 + 130 * x) / SR) * np.sin(np.pi * x / 3) ** 2, .05); add(fx, 40.1, np.sin(2 * np.pi * np.cumsum(300 - 65 * x) / SR) * np.sin(np.pi * x / 3) ** 2, .07)  # heat rising, cold sinking
# santoor-like hammered strings over a slow drone, 92 bpm; busier in the hook, lighter under the explanations
beat = 60 / 92; bar = beat * 4; ch = [(146.83, 220, 293.66, 349.23, 440), (130.81, 196, 261.63, 329.63, 392), (116.54, 174.61, 233.08, 293.66, 349.23), (110, 164.81, 220, 277.18, 329.63)]; pat = [0, 2, 4, 3, 1, 3, 4, 2]
def santoor(at, f, g, pan):
    x = X(1.5)
    for d in (.997, 1.003): add(mus, at, sum(np.sin(2 * np.pi * f * d * h * (1 + .0004 * h * h) * x) * np.exp(-(2.2 + 1.7 * h) * x) / h ** .9 for h in (1, 2, 3, 4, 5, 6)), g * .5, pan)
for k in range(int(DUR / (beat / 2))):
    a = k * beat / 2; c = ch[int(a / bar) % 4]; q = 29.2 < a < 43; hook = a < 5.2
    if q and k % 2: continue
    santoor(a, c[pat[k % 8]] * (2 if k % 8 in (2, 6) else 1), (.13 if hook else .085) * (1 if k % 4 == 0 else .75), (-1) ** k * .4)
    if (hook or 57.9 < a < 71) and k % 4 == 3: [santoor(a + beat / 8 * j, c[4] * 2, .035, .2) for j in range(1, 4)]
for b in range(int(DUR / bar) + 1):
    s = int(b * bar * SR); e = min(N, s + int(bar * 1.2 * SR)); x = np.arange(e - s) / SR
    if e > s: ev = np.minimum(1, x / .5) * np.clip((bar * 1.2 - x) / .7, 0, 1); [mus.__setitem__(slice(s, e), mus[s:e] + (ev * .03 * sum(np.sin(2 * np.pi * f * h * x + j) / h ** 2 for h in range(1, 5)))[:, None]) for j, f in enumerate(ch[b % 4][:4])]
for k in range(int(DUR / beat)):
    a = k * beat; x = X(.4)
    if 29.2 < a < 43 and k % 4: continue
    if k % 4 in (0, 2): add(mus, a, np.sin(2 * np.pi * (52 * x + 3.2 * (1 - np.exp(-28 * x)))) * np.exp(-9 * x), .26 if k % 4 == 0 else .16)
    elif not 13.9 < a < 27: y = X(.12); add(mus, a, (np.sin(2 * np.pi * 330 * y) + band(rng.normal(size=len(y)), 500, 3000)) * np.exp(-42 * y), .06)
r = int(.11 * SR); wet = np.zeros_like(mus)   # small hall
for j in range(1, 9): d = r * j + 700 * (j % 3); wet[d:, j % 2] += mus[:-d, 0] * .5 ** (j * .62) * .4; wet[d:, 1 - j % 2] += mus[:-d, 1] * .5 ** (j * .62) * .3
m = (mus + wet) * .8 + fx * .8; m *= np.minimum(1, (DUR - t) / 1.3)[:, None]; m = np.tanh(m * 1.15); m *= .84 / np.abs(m).max()
with wave.open(sys.argv[1], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((m * 32767).astype('<i2').tobytes())
