"""Music and sound effects made from numbers (nothing to license), left quiet enough for a voice to sit on top.
usage: python audio.py work_dir out.wav   (work_dir holds edit.json and voice.wav; also writes out-novoice.wav)"""
import json, sys, wave, numpy as np
ED = json.load(open(sys.argv[1] + '/edit.json')); SR = 44100; DUR = ED['end']; N = int(SR * DUR); t = np.arange(N) / SR; rng = np.random.default_rng(4); fx = np.zeros((N, 2)); mus = np.zeros((N, 2)); X = lambda d: np.arange(int(d * SR)) / SR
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
def M(s):   # second of the long render -> second of this cut
    for q in ED['shots']:
        if q['a'] <= s <= q['b']: return float(np.interp(s, [m[1] for m in ED['map']], [m[0] for m in ED['map']])) if q['b'] - q['a'] > 10 else q['t'] + (s - q['a']) / (q['b'] - q['a']) * (q['e'] - q['t'])
    return 999
S = ED['st']; bed(0, DUR, 160, 900, .085, .55, i=.1, o=.6); bed(0, S['record'], 500, 3200, .05, .7, i=.1); bed(S['bowl'], S['live'], 60, 240, .09, .3)
for i, q in enumerate(ED['shots'][1:]): whoosh(q['t'], .42, .3 if i % 3 else .24, 300, 5200 if i % 3 else 3000)
for a, g in ((.02, .8), (ED['shots'][1]['t'], .5), (S['still'], .6), (S['name'] + .5, .9), (S['dates'], .5), (S['minus'] + 1.6, .8), (S['record'], .6), (S['pahal'], .5), (S['foot'], .7), (S['why'], .7), (S['bowl'], .7), (S['heat'], .5), (S['wait'], .5), (S['khurd'], .5), (S['dare'], .6), (S['follow'], .7)): hit(a, g)
for s, g in ((2.52, .5), (3.72, .5), (4.97, .45), (25.95, .55), (26.2, .3), (26.7, .22), (65.9, .4), (67.4, .35)): crack(M(s), g)
groan(M(25.98), 1.1, .16)
for k in range(14): x = X(.05); add(fx, S['dec30'] + .5 + (S['minus'] + 1.1 - S['dec30']) * (k / 14) ** .8, np.sin(2 * np.pi * (1500 - 70 * k) * x) * np.exp(-90 * x), .06)
for _ in range(30): x = X(.02); add(fx, M(46.4) + rng.random() * 1.1, band(rng.normal(size=len(x)), 1500, 9000) * np.exp(-260 * x), .16 * rng.random() ** 2, rng.random() - .5)
for k in range(5): step(S['live'] + .1 + k * .42, .12, (-1) ** k * .2)
for a in (S['name'] + 1, S['chilla'], S['kalan'], S['dates'], S['dec30'], S['pahal'], S['bowl'] + .2, S['bowl'] + 1.1, S['pir'] + .35, S['great'] + .45, S['heat'], S['cold'], S['khurd'] + .9, S['bachha'] + .7): pop(a, .1)
for a, f in ((S['pir'] + .35, 880), (S['great'] + .45, 988), (S['snow'] + 1.1, 1175), (S['baby'], 1318), (S['comment'], 1175)): chime(a, f)
# santoor-like hammered strings over a slow drone, 118 bpm, with no quiet stretch
beat = 60 / 118; bar = beat * 4; ch = [(146.83, 220, 293.66, 349.23, 440), (130.81, 196, 261.63, 329.63, 392), (116.54, 174.61, 233.08, 293.66, 349.23), (110, 164.81, 220, 277.18, 329.63)]; pat = [0, 2, 4, 3, 1, 3, 4, 2]
def santoor(at, f, g, pan):
    x = X(1.5)
    for d in (.997, 1.003): add(mus, at, sum(np.sin(2 * np.pi * f * d * h * (1 + .0004 * h * h) * x) * np.exp(-(2.2 + 1.7 * h) * x) / h ** .9 for h in (1, 2, 3, 4, 5, 6)), g * .5, pan)
for k in range(int(DUR / (beat / 2))):
    a = k * beat / 2; c = ch[int(a / bar) % 4]; q = False; hook = a < S['name']
    if q and k % 2: continue
    santoor(a, c[pat[k % 8]] * (2 if k % 8 in (2, 6) else 1), (.13 if hook else .085) * (1 if k % 4 == 0 else .75), (-1) ** k * .4)
    if (hook or a > S['wait']) and k % 4 == 3: [santoor(a + beat / 8 * j, c[4] * 2, .035, .2) for j in range(1, 4)]
for b in range(int(DUR / bar) + 1):
    s = int(b * bar * SR); e = min(N, s + int(bar * 1.2 * SR)); x = np.arange(e - s) / SR
    if e > s: ev = np.minimum(1, x / .5) * np.clip((bar * 1.2 - x) / .7, 0, 1); [mus.__setitem__(slice(s, e), mus[s:e] + (ev * .03 * sum(np.sin(2 * np.pi * f * h * x + j) / h ** 2 for h in range(1, 5)))[:, None]) for j, f in enumerate(ch[b % 4][:4])]
for k in range(int(DUR / beat)):
    a = k * beat; x = X(.4)
    if k % 4 in (0, 2): add(mus, a, np.sin(2 * np.pi * (52 * x + 3.2 * (1 - np.exp(-28 * x)))) * np.exp(-9 * x), .26 if k % 4 == 0 else .16)
    else: y = X(.12); add(mus, a, (np.sin(2 * np.pi * 330 * y) + band(rng.normal(size=len(y)), 500, 3000)) * np.exp(-42 * y), .06)
r = int(.11 * SR); wet = np.zeros_like(mus)   # small hall
for j in range(1, 9): d = r * j + 700 * (j % 3); wet[d:, j % 2] += mus[:-d, 0] * .5 ** (j * .62) * .4; wet[d:, 1 - j % 2] += mus[:-d, 1] * .5 ** (j * .62) * .3
m = (mus + wet) * .8 + fx * .8; m *= np.minimum(1, (DUR - t) / .5)[:, None]; m = np.tanh(m * 1.15); m *= .84 / np.abs(m).max()
def save(p, z):
    with wave.open(p, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((z * 32767).astype('<i2').tobytes())
save(sys.argv[2].replace('.wav', '-novoice.wav'), m)
with wave.open(sys.argv[1] + '/voice.wav') as w: v = np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768
v = np.pad(v, (0, max(0, N - len(v))))[:N]; h = SR // 100; on = (np.abs(v[:N // h * h]).reshape(-1, h).max(1) > .02).astype(float); on = np.convolve(np.pad(on, 12, mode='edge'), np.ones(25), 'valid').clip(0, 1); q = 1.; u = np.zeros_like(on)
for i, z in enumerate(on): q += (z - q) * (.22 if z > q else .05); u[i] = q
duck = 1 - np.interp(t, np.arange(len(u)) / 100, u) * .72; o = m * duck[:, None] + v[:, None] * .93; o = np.where(np.abs(o) > .8, np.sign(o) * (.8 + .16 * np.tanh((np.abs(o) - .8) / .16)), o); save(sys.argv[2], o)
r = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9); k = duck < .4; print('voice over music dB', round(r(v[k]) - r((m * duck[:, None])[k]), 1))
