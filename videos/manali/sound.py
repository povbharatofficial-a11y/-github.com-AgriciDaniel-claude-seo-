"""All sound is made here from noise and simple tones (no samples, no songs): whooshes, river, wind, rain, bells, crowd, sheep, scooter, cars, tunnel, fire,
and a hill tune (flute, plucked strings, hand drum) written for this film.   usage: python sound.py  ->  sound/mix.wav, sound/effects.wav"""
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve
here = Path(__file__).resolve().parent; (here / 'sound').mkdir(exist_ok=True); DUR = 65.; SR = 48000; N = int(DUR * SR); t = np.arange(N) / SR; rng = np.random.default_rng(8); fx = np.zeros((N, 2)); mus = np.zeros((N, 2)); pi2 = 2 * np.pi
C = dict(dive=0, night0=2.05, momo=2.75, burst=3.45, sheep0=4.2, season=5., road=8.6, river=11.2, tilt=14.2, temple=16.2, tsnow=19.2, mall=21.2, rain=24., durga=26.4, night=28.6, lane=31.2, craft=33.8, cafe=36., meadow=38.6, south=41.6, north=44.6, sissu=47.4, board=49.4, marhi=51.2, hotel=53.2, fire=55.4, end=59.)
K = list(C); S = lambda k: (C[k], C[K[K.index(k) + 1]] if k != K[-1] else DUR)
X = lambda d: np.arange(int(d * SR)) / SR; nz = lambda d: rng.normal(0, 1, int(d * SR)); band = lambda x, lo, hi: sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)
def put(b, s, at, pan=0.):
    i = int(max(0, at) * SR); s = s[:max(0, N - i)]; b[i:i + len(s), 0] += s * (1 - max(0, pan)); b[i:i + len(s), 1] += s * (1 + min(0, pan))
def env(d, a=.15, r=.2): x = X(d); return np.clip(x / a, 0, 1) * np.clip((d - x) / r, 0, 1)
def bed(k, g, lo, hi, wob=.3, f=.4, a=.15):
    s, e = S(k); d = e - s + .15
    for c in (-.6, .6): x = X(d); put(fx, g * band(nz(d), lo, hi) * (1 - wob + wob * np.sin(pi2 * f * x + c * 3)) * env(d, a, .18), s - .05, c)
def whoosh(at, d=.5, g=.30, pan=0.): x = X(d); e = np.sin(np.pi * np.clip(x / d, 0, 1) ** .7) ** 2; put(fx, g * e * (band(nz(d), 220, 1300) + .55 * band(nz(d), 1300, 5200) * (x / d)), at - d * .55, pan)
def boom(at, g, f=42): x = X(1.6); put(fx, g * np.sin(pi2 * (f * x + 3.5 * (1 - np.exp(-16 * x)))) * np.exp(-3.2 * x), at)
def bell(at, f, g, r=1.6, pan=0.):
    for m, (q, a, e) in enumerate(((1, 1, 1), (2.01, .5, 1.5), (2.76, .35, 2.2), (4.1, .18, 3.4))): x = X(3.2); put(fx, g * a * np.sin(pi2 * f * q * x) * np.exp(-r * e * x) * np.clip(x / .003, 0, 1), at, pan)
for i, k in enumerate(K[1:]): whoosh(C[k], .46, .34 if C[k] <= 5 else .17, [-.4, .4][i % 2])
x = X(1.55); put(fx, .24 * (x / 1.55) ** 2.2 * np.clip((1.55 - x) / .05, 0, 1) * band(nz(1.55), 260, 3000), .0)
for k, g in (('night0', .34), ('momo', .28), ('burst', .42), ('sheep0', .28), ('season', .34), ('river', .2), ('temple', .3), ('mall', .2), ('south', .3), ('north', .38), ('board', .3), ('fire', .22), ('end', .36)): boom(C[k], g)
boom(1.5, .36); bell(1.5, 523, .07, 1.4)
bed('season', .05, 180, 1100); x = X(2.4); put(fx, .05 * np.sin(np.pi * x / 2.4) ** 2 * band(nz(2.4), 2500, 9000), 5.6)
def motor(a, b, g, f=36, pan=0., up=.04): d = b - a; x = X(d); ph = pi2 * f * (x + up * x ** 2); put(fx, g * (np.sin(ph) + .55 * np.sin(2 * ph + .4) + .35 * np.sin(3 * ph) + .5 * band(nz(d), 60, 420)) * env(d, .1, .15), a, pan)
motor(*S('road'), .05, 38); bed('road', .03, 300, 1800); motor(9.7, 10.9, .07, 52, .5, -.06)
for f, p in ((392, -.1), (494, .1)): x = X(.42); put(fx, .030 * np.sign(np.sin(pi2 * f * x)) * env(.42, .02, .05), 9.5, p)
for a, g, lo, hi in (('river', .12, 250, 1900), ('river', .05, 1900, 7000), ('hotel', .05, 250, 2200)): bed(a, g, lo, hi, .35, .9)
def birds(a, b, g=.016):
    q = a + .1
    while q < b - .2:
        f0 = rng.uniform(2600, 4600); pan = rng.uniform(-.7, .7)
        for j in range(rng.integers(2, 5)): x = X(.07); put(fx, g * np.sin(pi2 * (f0 * x + 9000 * x ** 2 * rng.choice([-1, 1]))) * np.sin(np.pi * x / .07) ** 2, q + j * .1, pan)
        q += rng.uniform(.35, .8)
for k in ('tilt', 'temple', 'cafe', 'meadow', 'sheep0'): birds(*S(k))
for k in ('tilt', 'tsnow', 'end'): bed(k, .035, 200, 900)
for q, f in ((16.5, 784), (17.4, 880), (18.3, 659), (19.6, 784), (26.8, 698), (27.6, 880)): bell(q, f, .045, 1.5, rng.uniform(-.4, .4))
def murmur(a, b, g):
    d = b - a
    for p in (-.7, -.2, .3, .7): f = rng.uniform(2.4, 4.4); x = X(d); put(fx, g * band(nz(d), 240, 1150) * (.35 + .65 * np.clip(np.sin(pi2 * f * x + rng.random() * 6) + .5 * np.sin(pi2 * f * .37 * x), 0, 1.5)) * env(d, .1, .15), a, p)
for k, g in (('night0', .05), ('temple', .03), ('mall', .055), ('rain', .025), ('durga', .03), ('night', .055), ('lane', .035), ('craft', .035), ('cafe', .03), ('marhi', .04), ('fire', .025)): murmur(*S(k), g)
bed('rain', .10, 1500, 9000, .1); bed('rain', .05, 300, 1200, .1); s, e = S('rain')
for q in np.arange(s, e, .028): x = X(.03); put(fx, .05 * rng.random() * np.sin(pi2 * rng.uniform(1500, 4200) * x) * np.exp(-160 * x), q + rng.uniform(0, .02), rng.uniform(-.9, .9))
motor(*S('lane'), .085, 58, 0, .05); motor(*S('south'), .07, 42, 0, .05); bed('south', .05, 120, 700, .15); motor(*S('sissu'), .07, 44, -.2, .04); bed('sissu', .05, 300, 2400); bed('north', .075, 180, 1500, .5, .5); motor(*S('marhi'), .035, 31)
for q, f in ((34.5, 196), (35.1, 247), (35.45, 294)): 
    L = int(SR / f); b = rng.uniform(-1, 1, L); o = np.zeros(SR); 
    for i in range(0, SR, L): o[i:i + L] = b[:min(L, SR - i)]; b = .5 * (b + np.roll(b, 1)) * .995
    put(fx, .10 * o, q, .2)
def sheep(at, g=.05, f=430, pan=0.): x = X(.62); ph = pi2 * f * (x - .10 * x ** 2) + 2.2 * np.sin(pi2 * 7.5 * x); s = sum(np.sin(j * ph) / j * a for j, a in ((1, .5), (2, 1), (3, .9), (4, .5), (5, .3))); put(fx, g * s * env(.62, .05, .2) * (1 + .5 * np.sin(pi2 * 7.5 * x)), at, pan)
sheep(4.42, .05); sheep(38.95, .045, 400, -.4); sheep(39.9, .04, 520, .4); sheep(40.8, .03, 380, .1)
for q in np.arange(38.8, 41.5, .37): bell(q + rng.uniform(0, .2), rng.uniform(1900, 2400), .006, 9, rng.uniform(-.6, .6))
s, e = S('board'); d = e - s; x = X(d); put(fx, .15 * band(nz(d), 900, 7500) * (.35 + .65 * np.abs(np.sin(1.9 * x + .6))) * env(d, .1, .15), s)
bed('hotel', .012, 3000, 5000); s, e = S('fire'); bed('fire', .05, 120, 700, .4, 1.3)
for q in np.arange(s, e, .05):
    if rng.random() > .45: x = X(.025); put(fx, .16 * rng.random() ** 2 * band(nz(.025), 1200, 7000) * np.exp(-170 * x), q + rng.uniform(0, .04), rng.uniform(-.4, .4))
for a, f, p in ((s, 4300, .5), (C['hotel'], 3900, -.5)): d = 3.; x = X(d); put(fx, .007 * np.sin(pi2 * f * x) * (np.sin(pi2 * 17 * x) > .1) * env(d, .2, .3), a, p)
# ---- the tune: 104 beats a minute, D major five-note hill scale
B = 60 / 104; n2f = lambda n: 146.83 * 2 ** (n / 12)
def pluck(f, d=1.3, br=.5):
    L = max(2, int(round(SR / f))); n = int(d * SR); b = rng.uniform(-1, 1, L); b = (1 - br) * np.convolve(np.r_[b, b], np.ones(5) / 5, 'same')[:L] + br * b; o = np.zeros(n)
    for i in range(0, n, L): o[i:i + L] = b[:min(L, n - i)]; b = .5 * (b + np.roll(b, 1)) * .996
    return o * np.clip((d - X(d)[:n]) / .1, 0, 1)
cache = {}
def P(n, at, g, pan=0.):
    if n not in cache: cache[n] = pluck(n2f(n))
    put(mus, g * cache[n], at, pan)
def flute(n, at, d, g, sl=0): x = X(d); f = n2f(n) * 2 ** (sl * np.exp(-x * 18) / 12) * (1 + .0045 * np.sin(pi2 * 5.2 * x) * np.clip((x - .18) / .2, 0, 1)); ph = pi2 * np.cumsum(f) / SR; put(mus, g * (np.sin(ph) + .28 * np.sin(2 * ph) + .10 * np.sin(3 * ph) + .05 * band(nz(d), 1500, 6000)) * env(d, .05, .10), at, .12)
def dhum(at, g): x = X(.34); put(mus, g * np.sin(pi2 * (62 * x + 2.2 * (1 - np.exp(-30 * x)))) * np.exp(-9 * x), at)
def ta(at, g, p=.2): x = X(.11); put(mus, g * (band(nz(.11), 900, 5200) * np.exp(-48 * x) + .6 * np.sin(pi2 * 330 * x) * np.exp(-40 * x)), at, p)
def sh(at, g, p): x = X(.05); put(mus, g * band(nz(.05), 5000, 12000) * np.exp(-70 * x), at, p)
chords = [[0, 7, 12, 16], [-3, 4, 9, 12], [5, 9, 12, 17], [7, 11, 14, 19]]; nb = int(DUR / B) + 1
lev = lambda q: 0 if q < 5 else .55 if q < 14.2 else .75 if q < 21.2 else 1. if q < 41.6 else .45 if q < 44.6 else 1.05 if q < 53.2 else .45 if q < 59 else 1.05
for b in range(nb):
    q = b * B; l = lev(q); c = chords[(b // 4) % 4]
    for h, j in enumerate((0, 2, 1, 3) if b % 2 == 0 else (2, 3, 1, 2)):
        if q + h * B / 4 < DUR - 1.4 and (l > .5 or h % 2 == 0): P(c[j] + 12, q + h * B / 4, .060 * max(l, .6), -.35 if h % 2 else .3)
    if b % 4 == 0 and q < DUR - 1: P(c[0] - 12 + (12 if c[0] < 0 else 0), q, .16 * max(l, .5))
    if l >= .7 and q < 63.6:
        for h, w in ((0, 1), (.75, .6), (1.5, .8)) if b % 2 == 0 else ((.5, .7),): dhum(q + h * B, .22 * w * l)
        for h, w in ((.5, .8), (1, 1), (1.25, .4), (1.75, .6)) if b % 2 == 0 else ((0.75, .5),): ta(q + h * B, .085 * w * l, .25)
        for h in range(4): sh(q + h * B / 4, .020 * l * (1.3 if h == 2 else .8), .5)
tune = [(12, 1), (14, .5), (16, 1.5), (19, 1), (21, .5), (19, 1.5), (16, 1), (14, 1), (12, .5), (14, .5), (16, 2), (None, 1), (19, 1), (21, .5), (24, 1.5), (21, 1), (19, .5), (16, 1.5), (14, 1), (16, 1), (14, .5), (12, 2.5), (None, 1)]
for start, stop, g in ((8 * B + .6, 21, .050), (24 * B + 7.4, 41.4, .048), (47.4, 53, .052), (55.4, 64.2, .055)):
    q = round(start / B) * B; i = 0
    while q < stop:
        n, d = tune[i % len(tune)]; d *= B
        if n is not None and q + d < stop + .6: flute(n, q, d * .97, g, -1.2 if i % 3 == 0 else 0)
        q += d; i += 1
for n, at, g in ((0, 62.9, .2), (7, 62.95, .14), (12, 63., .14), (16, 63.05, .12), (19, 63.1, .10)): P(n, at, g)
for f, g in ((73.4, .020), (110, .014), (146.8, .010)): mus += (g * np.sin(pi2 * f * t) * np.clip((t - 4) / 3, 0, 1) * (.8 + .2 * np.sin(pi2 * .1 * t)))[:, None]
ir = rng.normal(0, 1, (int(1.9 * SR), 2)) * np.exp(-np.arange(int(1.9 * SR)) / SR * 3.2)[:, None]; rev = lambda b, g: b + g * np.stack([fftconvolve(b[:, c], ir[:, c])[:N] for c in (0, 1)], 1); fx = rev(fx, .007); mus = rev(mus, .012)
fade = (np.clip(t / .01, 0, 1) * np.clip((DUR - t) / .8, 0, 1))[:, None]; r = lambda x: round(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9), 1)
for nm, y in (('effects', np.tanh(fx * fade * 2.2) * .86), ('mix', np.tanh((fx * 1.5 + mus * 2.3) * fade) * .90)): wavfile.write(here / f'sound/{nm}.wav', SR, (np.clip(y, -1, 1) * 32767).astype(np.int16)); print(nm, r(y), 'dB, parts', [r(y[int(a * SR):int((a + 5) * SR)]) for a in range(0, 65, 5)], 'peak', round(np.abs(y).max(), 2))
