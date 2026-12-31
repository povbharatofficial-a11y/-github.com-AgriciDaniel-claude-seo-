"""Music and sound effects made from numbers (nothing to license), left quiet enough for a voice to sit on top.
usage: python audio.py work_dir out.wav   (work_dir holds edit.json and voice.wav; also writes out-novoice.wav)"""
import json, sys, wave, numpy as np
ED = json.load(open(sys.argv[1] + '/edit.json')); SR = 44100; K = ED['speed']; DUR = ED['end'] / K; N = int(SR * DUR); t = np.arange(N) / SR; rng = np.random.default_rng(4); fx = np.zeros((N, 2)); mus = np.zeros((N, 2)); X = lambda d: np.arange(int(d * SR)) / SR
def band(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR); s = np.fft.rfft(x) / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4); y = np.fft.irfft(s, len(x)); return y / (np.abs(y).max() + 1e-9)
env = lambda a, b, i=.4, o=.4: np.clip((t - a) / i, 0, 1) * np.clip((b - t) / o, 0, 1)
def add(buf, at, y, g=1, pan=0):   # effects are placed on the plan's clock, music on the real one
    s = max(0, int(at / (K if buf is fx else 1) * SR)); y = y[:max(0, N - s)]; buf[s:s + len(y), 0] += y * g * (1 - max(0, pan)); buf[s:s + len(y), 1] += y * g * (1 + min(0, pan))
def bed(a, b, lo, hi, g, wob=0, **k):
    for c in (0, 1): fx[:, c] += band(rng.normal(size=N), lo, hi) * env(a / K, b / K, **k) * g * (1 + wob * np.sin(2 * np.pi * .19 * t + c * 1.4 + 1.3 * np.sin(t * .6)))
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
S = ED['st']; bed(0, ED['end'], 160, 900, .085, .55, i=.1, o=.6); bed(0, S['record'], 500, 3200, .05, .7, i=.1); bed(S['bowl'], S['live'], 60, 240, .09, .3)
for i, q in enumerate(ED['shots'][1:]): whoosh(q['t'], .42, .3 if i % 3 else .24, 300, 5200 if i % 3 else 3000)
for a, g in ((.02, .8), (ED['shots'][1]['t'], .5), (S['still'], .6), (S['name'] + .5, .9), (S['dates'], .5), (S['minus'] + 1.6, .8), (S['record'], .6), (S['pahal'], .5), (S['foot'], .7), (S['why'], .7), (S['bowl'], .7), (S['heat'], .5), (S['wait'], .5), (S['khurd'], .5), (S['dare'], .6), (S['follow'], .7)): hit(a, g)
for s, g in ((2.52, .5), (3.72, .5), (4.97, .45), (25.95, .55), (26.2, .3), (26.7, .22), (65.9, .4), (67.4, .35)): crack(M(s), g)
groan(M(25.98), 1.1, .16)
for k in range(14): x = X(.05); add(fx, S['dec30'] + .5 + (S['minus'] + 1.1 - S['dec30']) * (k / 14) ** .8, np.sin(2 * np.pi * (1500 - 70 * k) * x) * np.exp(-90 * x), .06)
for _ in range(30): x = X(.02); add(fx, M(46.4) + rng.random() * 1.1, band(rng.normal(size=len(x)), 1500, 9000) * np.exp(-260 * x), .16 * rng.random() ** 2, rng.random() - .5)
for k in range(5): step(S['live'] + .1 + k * .42, .12, (-1) ** k * .2)
for a in (S['name'] + 1, S['chilla'], S['kalan'], S['dates'], S['dec30'], S['pahal'], S['bowl'] + .2, S['bowl'] + 1.1, S['pir'] + .35, S['great'] + .45, S['heat'], S['cold'], S['khurd'] + .9, S['bachha'] + .7): pop(a, .1)
for a, f in ((S['pir'] + .35, 880), (S['great'] + .45, 988), (S['snow'] + 1.1, 1175), (S['baby'], 1318), (S['comment'], 1175)): chime(a, f)
# music: santoor, plucked bass, warm strings, bamboo flute, tabla and shaker at 120 bpm, in a real hall reverb; it always plays at its own speed
beat = .5; bar = 2.; ch = [(146.83, 220, 293.66, 349.23, 440), (116.54, 174.61, 233.08, 293.66, 349.23), (130.81, 196, 261.63, 329.63, 392), (110, 164.81, 220, 277.18, 329.63)]; pat = [0, 2, 4, 3, 1, 3, 4, 2]; send = np.zeros((N, 2)); calm = lambda a: S['bowl'] < a * K < S['live']
def play(at, y, g, pan=0, wet=.3): add(mus, at, y, g, pan); add(send, at, y, g * wet, -pan * .5)
def santoor(at, f, g, pan):
    x = X(1.6); y = sum(sum(np.sin(2 * np.pi * f * d * h * (1 + .0003 * h * h) * x + h) * np.exp(-(2 + 1.5 * h) * x) / h ** 1.25 for h in range(1, 7)) for d in (.9985, 1.0015)); play(at, y * np.minimum(1, x / .003), g * .4, pan, .5)
def bass(at, f, d, g): x = X(d); play(at, (np.sin(2 * np.pi * f * x) + .35 * np.sin(4 * np.pi * f * x) + .12 * np.sin(6 * np.pi * f * x)) * np.minimum(1, x / .008) * np.exp(-2.2 * x) * np.minimum(1, (d - x) / .04), g, 0, .05)
def strings(at, f, d, g, pan):
    x = X(d); y = sum(sum(np.sin(2 * np.pi * f * q * h * x + h * j) / h ** 1.9 for h in range(1, 9)) for j, q in enumerate((.997, 1, 1.0035))); play(at, y * np.minimum(1, x / .45) * np.minimum(1, (d - x) / .6), g, pan, .6)
def flute(at, f, d, g):
    x = X(d); p = 2 * np.pi * np.cumsum(f * (1 - .03 * np.exp(-22 * x)) * (1 + .005 * np.sin(2 * np.pi * 5.2 * x) * np.clip((x - .18) / .3, 0, 1))) / SR; e = np.minimum(1, x / .07) * np.minimum(1, (d - x) / .12)
    play(at, (np.sin(p) + .28 * np.sin(2 * p) + .1 * np.sin(3 * p) + .05 * band(rng.normal(size=len(x)), 1500, 6000)) * e, g, .15, .9)
def tabla(at, kind, g):
    x = X(.45)
    if kind == 'ge': y = np.sin(2 * np.pi * (72 * x + 2.4 * (1 - np.exp(-22 * x)))) * np.exp(-7 * x) + .12 * band(rng.normal(size=len(x)), 200, 1500) * np.exp(-70 * x)
    else: y = (np.sin(2 * np.pi * 294 * x) + .5 * np.sin(2 * np.pi * 588 * x) + .25 * np.sin(2 * np.pi * 882 * x)) * np.exp(-(13 if kind == 'na' else 34) * x) + .25 * band(rng.normal(size=len(x)), 1500, 7000) * np.exp(-120 * x)
    play(at, y, g, 0 if kind == 'ge' else .2, .18)
last = DUR - 1.9   # the closing chord rings out from here
for b in range(int(DUR / bar) + 1):
    a = b * bar; c = ch[b % 4]; soft = calm(a + .5)
    if a >= last: break
    for j, f in enumerate((c[1], c[2], c[3])): strings(a, f, min(2.6, DUR - a), .03 if soft else .024, (-.5, 0, .5)[j])
    for q, d in ((0, .9), (1.5, .35), (2.5, .5)) if not soft else ((0, 1.8),): bass(a + q * beat, c[0] / 2, d, .2 if not soft else .17)
    for k in range(8):
        if soft and k % 2: continue
        santoor(a + k * beat / 2, c[pat[k]] * (2 if k in (2, 6) else 1), .12 if k % 4 == 0 else .085, (-1) ** k * .45)
    for q, kind, g in ((0, 'ge', .3), (.5, 'te', .06), (1, 'na', .1), (1.5, 'ge', .14), (2, 'ge', .22), (2.5, 'na', .08), (3, 'na', .1), (3.25, 'te', .05), (3.5, 'te', .07)) if not soft else ((0, 'ge', .2), (2, 'na', .06), (3, 'te', .04)): tabla(a + q * beat, kind, g)
    if not soft:
        for k in range(8): x = X(.07); play(a + k * beat / 2, band(rng.normal(size=len(x)), 5000, 13000) * np.exp(-60 * x) * np.minimum(1, x / .006), .022 if k % 2 else .012, -.35, .1)
tune = [(0, 587.33, 1.4), (1.5, 698.46, .45), (2, 659.25, .9), (3, 587.33, .9), (4, 466.16, 1.4), (5.5, 523.25, .45), (6, 587.33, 1.8), (8, 523.25, 1.4), (9.5, 587.33, .45), (10, 659.25, .9), (11, 523.25, .9), (12, 440, 1.4), (13.5, 554.37, .45), (14, 659.25, 1.8)]
for r in range(int(DUR / 8) + 1):
    if r % 2 == 0 or calm(r * 8 + 2):
        for q, f, d in tune:
            if r * 8 + q * beat + d * beat < last: flute(r * 8 + q * beat, f, d * beat + .08, .05)
for j, f in enumerate((73.42, 146.83, 220, 293.66, 349.23, 440)): santoor(last + j * .05, f * (2 if j else 1), .16, (-1) ** j * .4); strings(last, f, DUR - last, .02, (-1) ** j * .4)
tabla(last, 'ge', .35); bass(last, 73.42, 1.6, .22)
n = int(1.9 * SR); x = np.arange(n) / SR
for c in (0, 1): ir = band(rng.normal(size=n), 180, 6500) * np.exp(-3.4 * x) * np.minimum(1, x / .012); ir /= np.sqrt((ir ** 2).sum()); L = N + n; mus[:, c] += np.fft.irfft(np.fft.rfft(send[:, c], L) * np.fft.rfft(ir, L), L)[:N] * .8
mus *= .15 / np.sqrt((mus ** 2).mean()); fx *= .5; m = mus + fx; m *= np.minimum(1, (DUR - t) / .5)[:, None]
def save(p, z):   # peaks are turned down smoothly, never clipped
    h = SR // 200; q = np.abs(z).max(1); q = np.pad(q, (0, -len(q) % h)).reshape(-1, h).max(1); q = np.pad(q, 6, mode='edge'); q = np.array([q[i:i + 13].max() for i in range(len(q) - 12)]); gain = np.minimum(1, .85 / np.maximum(q, 1e-6)); gain = np.convolve(np.pad(gain, 3, mode='edge'), np.ones(7) / 7, 'valid'); z = z * np.interp(np.arange(len(z)), np.arange(len(gain)) * h + h / 2, gain)[:, None]; print('peak', np.abs(z).max().round(3), 'limited', round(float((gain < .98).mean()) * 100, 1), '% of the time, most', round(20 * np.log10(gain.min()), 1), 'dB')
    with wave.open(p, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((z.clip(-1, 1) * 32767).astype('<i2').tobytes())
save(sys.argv[2].replace('.wav', '-novoice.wav'), m)
with wave.open(sys.argv[1] + '/voice.wav') as w: v = np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768
v = np.pad(v, (0, max(0, N - len(v))))[:N]; h = SR // 100; on = (np.abs(v[:N // h * h]).reshape(-1, h).max(1) > .02).astype(float); on = np.convolve(np.pad(on, 12, mode='edge'), np.ones(25), 'valid').clip(0, 1); q = 1.; u = np.zeros_like(on)
for i, z in enumerate(on): q += (z - q) * (.2 if z > q else .05); u[i] = q
u = np.interp(t, np.arange(len(u)) / 100, u)[:, None]; f = np.fft.rfftfreq(N, 1 / SR); dip = 1 - .5 * np.exp(-(np.log2(np.maximum(f, 1) / 1900) / 1.1) ** 2); hollow = np.stack([np.fft.irfft(np.fft.rfft(m[:, c]) * dip, N) for c in (0, 1)], 1)   # under the voice the music leaves room where speech lives
under = m * (1 - u) + hollow * u * .27; save(sys.argv[2], under + v[:, None] * .95)
r = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9); k = u[:, 0] > .9; print('voice over music dB', round(r(v[k]) - r(under[k]), 1), '; music in the waits', round(r(m[~k]), 1))
