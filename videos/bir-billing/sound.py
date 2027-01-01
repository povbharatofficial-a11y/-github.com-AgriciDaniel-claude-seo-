"""All sound is made here from noise and simple tones (no samples, no songs): wind, whooshes on the cuts, running steps, canopy flap,
eagle, jeep, monastery gong, flags, birds, crickets, fire-like cafe murmur, chai, and one soft warm tone.
usage: python sound.py  ->  sound/effects.wav (no voice, no tone) and sound/mix.wav (voice + tone + effects)"""
import json
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
here = Path(__file__).resolve().parent; C = json.loads((here / 'cues.json').read_text()); L = {k: v[0] for k, v in C['lines'].items()}; DUR = C['duration']
SR = 48000; N = int(round(DUR * SR)); t = np.arange(N) / SR; rng = np.random.default_rng(5); fx = np.zeros((N, 2)); mus = np.zeros((N, 2)); pi2 = 2 * np.pi
X = lambda d: np.arange(int(d * SR)) / SR; nz = lambda d: rng.normal(0, 1, int(d * SR))
band = lambda x, lo, hi: sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)
def put(b, s, at, pan=0.):
    i = int(max(0, at) * SR); s = s[:max(0, N - i)]; b[i:i + len(s), 0] += s * (1 - max(0, pan)); b[i:i + len(s), 1] += s * (1 + min(0, pan))
def env(d, a=.15, r=.2): x = X(d); return np.clip(x / a, 0, 1) * np.clip((d - x) / r, 0, 1)
gate = lambda a, b, f=.25: np.clip((t - a) / f + 1, 0, 1) * np.clip((b - t) / f + 1, 0, 1)
# shot starts, same rules as shots.js
CUT = dict(leap0=0, dive=.48, table=1.20, siddu=1.95, glider=2.52, swarm=3.20, snow=3.84, fern=4.34, sun=4.84, cafe=5.70, board=L['2a'] - .12, inflate=L['2a'] + 1.27, take=L['2b'] - .06, shoes=L['2c'] - .08, chase=L['2c'] + 1.71,
  orbit=L['3a'] - .12, wall=L['3b'] + 1.34, cup=L['4a'] - .1, cup2=L['4a'] + 2.72, beside=L['4b'] - .05, gold=L['4b'] + 1.9, down=L['5a'] - .13, terr=L['5b'] - .02, tea=L['5b'] + 1.05, mon=L['5b'] + 2.03, land=L['5c'] - .08,
  flags=L['5c'] + 1.88, market=L['5c'] + 2.98, jeep=L['6a'] - .2, hay=L['6b'] - .1, pink=L['6b'] + 1.34, last=L['6b'] + 2.69, night=L['7a'] - .12, neon=L['7a'] + 1.36, chai=L['7b'] - .08, cott=L['7b'] + 1.66, couple=L['8a'] - .14, leap=L['8b'] - .1, friends=L['8b'] + .62, end=L['8c'] - .1)
K = list(CUT); S = lambda k: (CUT[k], CUT[K[K.index(k) + 1]] if k != K[-1] else DUR)
# air: strong in flight, light on the ground, almost none in the evening
lv = dict(leap0=1.3, dive=1.7, table=.5, siddu=.08, swarm=1.4, glider=1.2, snow=.7, fern=.35, sun=.6, cafe=.15, board=.6, inflate=.9, take=1.1, shoes=1.3, chase=1.3, orbit=1.1, wall=1.3, cup=1.1, cup2=1.3, beside=1.3, gold=.8, down=1.2, terr=.5, tea=.35, mon=.4, land=.7, flags=.8, market=.25, jeep=.3, hay=.35, pink=.3, last=.5, night=.14, neon=.12, chai=.08, cott=.12, couple=.4, leap=1.2, friends=.1, end=.9)
tp, vp = [], []
for k in K: a, b = S(k); tp += [a + .06, b - .06]; vp += [lv[k]] * 2
air = np.interp(t, tp, vp)
for c in (0, 1): w = rng.normal(0, 1, N); fx[:, c] += air * (.062 * band(w, 150, 850) * (.65 + .35 * np.sin(pi2 * .23 * t + c)) + .022 * band(w, 900, 3200) * (.5 + .5 * np.sin(pi2 * .37 * t + 2 * c) ** 2))
def whoosh(at, d=.5, g=.30, pan=0.): x = X(d); e = np.sin(np.pi * np.clip(x / d, 0, 1) ** .7) ** 2; put(fx, g * e * (band(nz(d), 220, 1300) + .55 * band(nz(d), 1300, 5200) * (x / d)), at - d * .55, pan)
for i, k in enumerate(K[1:]): whoosh(CUT[k], .46 if CUT[k] < 6 else .5, .36 if CUT[k] < 6 else .22, [-.4, .4][i % 2])
def boom(at, g): x = X(1.6); put(fx, g * np.sin(pi2 * (42 * x + 3.5 * (1 - np.exp(-16 * x)))) * np.exp(-3.2 * x), at)
for k, g in (('dive', .34), ('siddu', .30), ('glider', .40), ('swarm', .22), ('snow', .26), ('sun', .34), ('orbit', .42), ('cup', .30), ('hay', .30), ('leap', .30), ('end', .34)): boom(CUT[k], g)
def steps(a, b, dt, g, lo=250, hi=2600):
    for q in np.arange(a, b, dt): x = X(.16); put(fx, g * (.7 + .3 * rng.random()) * (band(nz(.16), lo, hi) * np.exp(-26 * x) + .5 * np.sin(pi2 * 75 * x) * np.exp(-30 * x)), q + rng.uniform(0, .015), rng.uniform(-.3, .3))
def flap(at, d, g, r=9.): x = X(d); put(fx, g * band(nz(d), 180, 1900) * (.25 + np.clip(np.sin(pi2 * r * x + 1.5 * np.sin(5 * x)), 0, 1) ** 3) * env(d, .08, .25), at, rng.uniform(-.3, .3))
flap(.0, .5, .30, 11); x = X(1.45); put(fx, .20 * (x / 1.45) ** 2 * np.clip((1.45 - x) / .05, 0, 1) * band(nz(1.45), 300, 2600), .45)  # the dive gets louder until it lands at the table
a, b = S('take'); steps(a + .1, a + 1.05, .21, .30); flap(a, b - a, .20, 8); a, b = S('inflate'); flap(a, b - a, .30, 6); steps(CUT['leap'], CUT['leap'] + .3, .18, .24); flap(CUT['leap'], .8, .18, 10)
a, b = S('flags'); flap(a, b - a, .20, 7); a, b = S('fern'); steps(a + .1, b, .36, .12, 500, 3500); a, b = S('market'); steps(a + .1, b, .33, .07); a, b = S('jeep'); steps(a + .3, b, .35, .06)
def motor(a, b, g, f=36, pan=0.): d = b - a; x = X(d); ph = pi2 * f * (x + .04 * x ** 2); put(fx, g * (np.sin(ph) + .55 * np.sin(2 * ph + .4) + .35 * np.sin(3 * ph) + .5 * band(nz(d), 60, 420)) * env(d, .1, .15), a, pan)
motor(*S('snow'), .11, 40, -.2); motor(*S('jeep'), .055, 34, .3)
def eagle(at, g=.05): x = X(.75); f = 2900 - 900 * (x / .75) ** 1.4 + 60 * np.sin(pi2 * 26 * x); put(fx, g * np.sin(pi2 * np.cumsum(f) / SR) * np.sin(np.pi * x / .75) ** .6 * (.8 + .2 * rng.random(len(x))), at, .4)
eagle(CUT['chase'] + .25); eagle(CUT['orbit'] + .7, .028)
def birds(a, b, g=.018):
    q = a + .1
    while q < b - .2:
        f0 = rng.uniform(2600, 4600); pan = rng.uniform(-.7, .7)
        for j in range(rng.integers(2, 5)): x = X(.07); put(fx, g * np.sin(pi2 * (f0 * x + 9000 * x ** 2 * rng.choice([-1, 1]))) * np.sin(np.pi * x / .07) ** 2, q + j * .1, pan)
        q += rng.uniform(.35, .8)
for k in ('board', 'terr', 'tea', 'market', 'couple'): birds(*S(k))
birds(*S('fern'), .012)
for m, (f, g, r) in enumerate(((172, .16, .9), (258, .07, 1.2), (431, .05, 1.8), (690, .03, 2.6))): x = X(4.); put(fx, g * np.sin(pi2 * f * x + .6 * np.sin(pi2 * 1.7 * x)) * np.exp(-r * x) * np.clip(x / .01, 0, 1), CUT['mon'] + .1, [-.1, .1][m % 2])
def murmur(a, b, g):
    d = b - a
    for p in (-.6, -.1, .5): f = rng.uniform(2.4, 4.2); x = X(d); put(fx, g * band(nz(d), 260, 1100) * (.35 + .65 * np.clip(np.sin(pi2 * f * x + rng.random() * 6) + .5 * np.sin(pi2 * f * .37 * x), 0, 1.5)) * env(d, .1, .15), a, p)
for k, g in (('table', .06), ('cafe', .05), ('land', .04), ('market', .05), ('jeep', .035), ('pink', .03), ('night', .05), ('neon', .05), ('friends', .06), ('chai', .025)): murmur(*S(k), g)
def crickets(a, b, g=.010): d = b - a; x = X(d); put(fx, g * np.sin(pi2 * 4300 * x) * (np.sin(pi2 * 17 * x) > .1) * (np.sin(pi2 * 1.3 * x) > -.3) * env(d, .1, .15), a, .5); put(fx, .7 * g * np.sin(pi2 * 3900 * x) * (np.sin(pi2 * 15 * x + 1) > .1) * (np.sin(pi2 * 1.05 * x + 2) > -.2) * env(d, .1, .15), a, -.5)
for k in ('table', 'cafe', 'night', 'neon', 'cott', 'friends'): crickets(*S(k))
put(fx, .05 * np.sin(pi2 * 3100 * X(.5)) * np.exp(-11 * X(.5)), CUT['siddu'] + .1, .2); a, b = S('chai'); d = b - a; x = X(d); put(fx, .035 * band(nz(d), 900, 4200) * (.6 + .4 * np.sin(pi2 * 7 * x)) * env(d, .1, .7), a)
for q, f in ((.25, 3100), (.9, 3650)): x = X(.5); put(fx, .035 * (np.sin(pi2 * f * x) + .5 * np.sin(pi2 * f * 2.7 * x)) * np.exp(-13 * x), a + q, .2)
# soft warm tone (D major), opening up for the mountains and the sunset
for f, g, a, b in ((73.4, .046, 0, DUR), (110, .030, 1, DUR), (146.8, .020, CUT['orbit'], DUR), (185, .015, CUT['orbit'], CUT['down']), (220, .013, CUT['cup'], CUT['down']), (185, .015, CUT['hay'], DUR), (220, .012, CUT['hay'], DUR), (293.7, .008, CUT['last'], DUR), (440, .004, CUT['last'], DUR)):
    for c, dt in ((0, .9985), (1, 1.0015)): mus[:, c] += g * np.sin(pi2 * f * dt * t) * (.7 + .3 * np.sin(pi2 * .09 * t + f)) * gate(a + .8, b, .8)
ir = rng.normal(0, 1, (int(2.2 * SR), 2)) * np.exp(-np.arange(int(2.2 * SR)) / SR * 2.6)[:, None]; rev = lambda b, g: b + g * np.stack([fftconvolve(b[:, c], ir[:, c])[:N] for c in (0, 1)], 1); fx = rev(fx, .009); mus = rev(mus, .012)
fade = (np.clip(t / .02, 0, 1) * np.clip((DUR - t) / .7, 0, 1))[:, None]; sf.write(here / 'sound/effects.wav', np.tanh(fx * fade * 2.0) * .88, SR)
a, sr = sf.read(here / 'sound/voice.wav'); a = np.interp(np.arange(0, len(a) / sr, 1 / SR), np.arange(len(a)) / sr, a)[:N]; v = np.zeros(N); v[:len(a)] = a; v *= .9 / np.abs(v).max()
e = np.sqrt(fftconvolve(v ** 2, np.ones(SR // 5) / (SR // 5), 'same').clip(0)); duck = fftconvolve(1 - .80 * np.clip(e / .05, 0, 1), np.ones(int(.2 * SR)) / int(.2 * SR), 'same')
mix = (np.tanh(fx * 1.4) * .62 + mus * 1.4) * fade * duck[:, None] + v[:, None]; sf.write(here / 'sound/mix.wav', np.tanh(mix * 1.05) * .94, SR)
r = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9); print('ok', N / SR, 'voice', round(r(v), 1), 'bed under voice', round(r((mix - v[:, None])[np.abs(e) > .05]), 1), 'effects', round(r(sf.read(here / 'sound/effects.wav')[0]), 1), 'dB')
