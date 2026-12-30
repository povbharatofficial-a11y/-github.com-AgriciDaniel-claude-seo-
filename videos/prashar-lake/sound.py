"""Original sound, made from nothing but maths: tanpura drone, bamboo flute, wind, water, the rod's strike.
usage: python sound.py   ->  sound/music.wav (no voice) and sound/mix.wav (voice + music)"""
import json
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
here = Path(__file__).resolve().parent; (here / 'sound').mkdir(exist_ok=True)
SR = 48000; SHOTS = [4.4, 6.2, 8.6, 8.0, 5.2, 7.2, 6.3, 6.1]; ST = np.cumsum([0] + SHOTS); N = int(ST[-1] * SR); t = np.arange(N) / SR; rng = np.random.default_rng(4)
mus = np.zeros((N, 2)); fx = np.zeros((N, 2)); SA = 138.59                       # C sharp
def put(buf, s, at, pan=0.):
    i = int(at * SR); s = s[:max(0, N - i)]; buf[i:i + len(s), 0] += s * (1 - max(0, pan)); buf[i:i + len(s), 1] += s * (1 + min(0, pan))
band = lambda x, lo, hi: sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)
# tanpura: Pa Sa' Sa' Sa, each string with a slow shimmer of overtones
def string(f, d=6.5):
    x = np.arange(int(d * SR)) / SR; s = sum(np.sin(2 * np.pi * f * h * (1 + .00012 * h * h) * x + h) * np.exp(-x * (.45 + .09 * h)) * (.45 + .55 * np.sin(2 * np.pi * (.13 * h) * x + h) ** 2) / h ** .85 for h in range(1, 15)); return s * np.minimum(1, x / .008)
strs = [string(SA * 1.5 / 2 * 1), string(SA), string(SA), string(SA / 2)]
for k in range(int(ST[-1] / 1.05)): put(mus, strs[k % 4] * .035, k * 1.05, [-.35, .25, -.2, .3][k % 4])
# warm pad
for f, a in ((SA / 2, .05), (SA * .75, .03), (SA, .025), (SA * 1.5, .012)): mus += (a * (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 1.003 * t)) * (.75 + .25 * np.sin(2 * np.pi * .06 * t + f)))[:, None]
# flute, raga Bhupali (Sa Re Ga Pa Dha), slides between notes
S = {'s': 1, 'r': 9 / 8, 'g': 5 / 4, 'p': 3 / 2, 'd': 5 / 3, 'S': 2, 'R': 9 / 4, 'G': 5 / 2}
def phrase(at, notes, gain=.085):
    tot = sum(d for _, d in notes); x = np.arange(int((tot + .5) * SR)) / SR; f = np.zeros_like(x); a = np.zeros_like(x); c = 0
    for n, d in notes: m = (x >= c); f[m] = S[n] * SA * 2; c += d
    k = int(.055 * SR); f = np.convolve(np.pad(f, k, 'edge'), np.ones(k) / k, 'same')[k:-k]; a = np.minimum(1, x / .18) * np.clip((tot + .4 - x) / .6, 0, 1); f *= 1 + .006 * np.sin(2 * np.pi * 5.1 * x) * np.minimum(1, x / 1.2); ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) + .28 * np.sin(2 * ph) + .1 * np.sin(3 * ph) + .22 * band(rng.normal(0, 1, len(x)), 1200, 3800); put(mus, s * a * gain * (.85 + .15 * np.sin(2 * np.pi * 5.1 * x)), at, -.1)
phrase(.3, [('p', .7), ('d', .5), ('S', 2.4)]); phrase(ST[1] + .2, [('g', .6), ('p', .6), ('d', .5), ('p', 1.6), ('g', .5), ('r', .5), ('s', 2)], .07); phrase(ST[2] + .4, [('s', 1.2), ('r', .5), ('g', 2.2)], .055)
phrase(ST[2] + 6.5, [('p', .5), ('d', .4), ('S', 1.8)], .08); phrase(ST[3] + .3, [('S', 1), ('d', .5), ('p', 1.5), ('g', .5), ('p', 2.2)], .07); phrase(ST[4] + .3, [('g', .5), ('p', .5), ('d', .5), ('S', .9), ('R', .5), ('G', 2.4)], .08); phrase(ST[5] + .2, [('d', .8), ('p', .6), ('g', 1.8)], .065); phrase(ST[7] + .1, [('p', .5), ('d', .5), ('S', 1), ('R', .5), ('S', 2.8)], .1)
# low drum under the story parts
def drum(g=1.): x = np.arange(int(.9 * SR)) / SR; return g * np.sin(2 * np.pi * (52 * x + 3.6 * (1 - np.exp(-26 * x)))) * np.exp(-5.5 * x)
for s0, e0, gap in ((ST[1], ST[2], 2.1), (ST[3], ST[4], 2.1), (ST[4], ST[4] + 4.6, .52), (ST[7], ST[7] + 4.4, 2.1)):
    for i, b in enumerate(np.arange(s0, e0 - .2, gap)): put(mus, drum(.2 if gap > 1 or i % 4 == 0 else .09), b)
# echo of the valley
ir = rng.normal(0, 1, (int(2.6 * SR), 2)) * np.exp(-np.arange(int(2.6 * SR)) / SR * 2.4)[:, None]; wet = np.stack([fftconvolve(mus[:, c], ir[:, c])[:N] for c in (0, 1)], 1); mus = mus + wet * .010
# wind, birds, strike, rising water, tree and timber, under water
wind = band(rng.normal(0, 1, N), 180, 900) * (.55 + .45 * np.sin(2 * np.pi * .11 * t) * np.sin(2 * np.pi * .037 * t + 1)); dry = np.interp(t, [0, ST[5] + 3.35, ST[5] + 3.6, ST[7] - .1, ST[7] + .4, ST[8]], [1, 1, 0, 0, 1, 1]); fx += (wind * .035 * dry)[:, None]
for b in (1.2, 1.5, 3.8, 7.1, 7.35, 10.6, 26, 26.3, 34.0, 46.8, 47.1, 49.5): x = np.arange(int(.16 * SR)) / SR; put(fx, .03 * np.sin(2 * np.pi * (3300 * x + 3800 * x * x * np.sin(40 * x))) * np.sin(np.pi * x / .16) ** 2, b, rng.uniform(-.7, .7))
hit = ST[2] + 5.95; x = np.arange(int(3 * SR)) / SR; put(fx, .75 * np.sin(2 * np.pi * (38 * x + 5 * (1 - np.exp(-20 * x)))) * np.exp(-2.6 * x) + .25 * band(rng.normal(0, 1, len(x)), 60, 700) * np.exp(-5 * x), hit)
x = np.arange(int(4.2 * SR)) / SR; put(fx, .11 * band(rng.normal(0, 1, len(x)), 300, 2400) * np.sin(np.pi * x / 4.2) ** 1.2 * (.7 + .3 * np.sin(2 * np.pi * 3.1 * x)), hit + .3)
for i, a in enumerate((1.15, 1.6, 2.1, 2.55, 3.05, 3.5)): x = np.arange(int(.35 * SR)) / SR; put(fx, .2 * (np.sin(2 * np.pi * (170 + 22 * i) * x) + .6 * np.sin(2 * np.pi * (431 + 40 * i) * x)) * np.exp(-19 * x) + .1 * rng.normal(0, 1, len(x)) * np.exp(-60 * x), ST[4] + a)
u = ST[5] + 3.5; x = np.arange(int((ST[7] - u) * SR)) / SR; under = band(rng.normal(0, 1, len(x)), 40, 210) * .10 + .06 * np.sin(2 * np.pi * 46 * x) * (1 + .3 * np.sin(2 * np.pi * .3 * x)); put(fx, under * np.minimum(1, x / .25) * np.clip((x[-1] - x) / .5, 0, 1), u); x = np.arange(int(.9 * SR)) / SR; put(fx, .3 * band(rng.normal(0, 1, len(x)), 200, 1800) * np.exp(-5 * x) * np.minimum(1, x / .02), u - .05)
for i in range(26): b = u + .3 + rng.uniform(0, 1.) ** .8 * 10; d = .05 + rng.uniform(0, .07); x = np.arange(int(d * SR)) / SR; put(fx, .05 * np.sin(2 * np.pi * (380 + rng.uniform(0, 500)) * (x + 3 * x * x)) * np.sin(np.pi * x / d), b, rng.uniform(-.6, .6))
# the flight into the temple: a rising rush of air, then temple bells and a glow
x = np.arange(int(3.6 * SR)) / SR; env = (x / 3.0) ** 2.2 * np.clip((3.5 - x) / .5, 0, 1); n = rng.normal(0, 1, len(x)); lo2, hi2 = band(n, 120, 600), band(n, 700, 4200); put(fx, env * (.50 * lo2 + .34 * hi2 * np.clip(x / 3, 0, 1) ** 1.5), .1, -.25); put(fx, env * (.50 * band(rng.normal(0, 1, len(x)), 120, 600) + .30 * hi2 * np.clip(x / 3, 0, 1) ** 1.5), .13, .25)
def bell(f, d=4.5, g=.16): x = np.arange(int(d * SR)) / SR; return g * sum(a * np.sin(2 * np.pi * f * h * x) * np.exp(-x * q) for h, a, q in ((.5, .35, .7), (1, 1, .9), (1.19, .5, 1.3), (1.56, .35, 1.8), (2.0, .55, 1.7), (2.74, .3, 2.6), (3.76, .18, 4), (5.4, .1, 7))) * np.minimum(1, x / .002)
for at, f, g, p in ((3.05, 523, .20, -.1), (3.5, 659, .11, .3), (ST[1] + 2.4, 523, .045, .4), (ST[3] + .15, 523, .13, -.3), (ST[3] + 1.0, 659, .07, .3), (ST[3] + 4.0, 523, .10, .2), (ST[4] + 4.35, 659, .12, 0), (ST[7] + 3.4, 523, .09, .1)): put(fx, bell(f, g=g), at, p)
# small waves on the shore, footsteps in the grass before the strike, crickets at dawn
for a0, a1, g in ((0, 1.4, .02), (ST[1], ST[2], .05), (ST[5], ST[5] + 3.3, .05), (ST[7] + .2, ST[8], .045)):
    for b in np.arange(a0, a1 - .5, .62): d = .55 + rng.uniform(0, .4); x = np.arange(int(d * SR)) / SR; put(fx, g * band(rng.normal(0, 1, len(x)), 350, 1500) * np.sin(np.pi * x / d) ** 2, b + rng.uniform(0, .25), rng.uniform(-.5, .5))
x = np.arange(int(5.6 * SR)) / SR; put(fx, .010 * np.sin(2 * np.pi * 4300 * x) * (np.sin(2 * np.pi * 17 * x) > .2) * (np.sin(2 * np.pi * .9 * x) > -.2) * np.sin(np.pi * x / 5.6) ** .5, ST[2] + .1, .4)
x = np.arange(int(.7 * SR)) / SR; put(fx, .20 * band(rng.normal(0, 1, len(x)), 300, 2600) * np.sin(np.pi * x / .7) ** 2, hit - .55)
# the music goes dull while the camera is under water
lo = sosfilt(butter(2, 420, fs=SR, output='sos'), mus, axis=0); w = 1 - dry[:, None]; mus = mus * (1 - w) + lo * w * 1.3
fade = (np.clip(t / .25, 0, 1) * np.clip((ST[-1] - t) / 1.4, 0, 1))[:, None]; bed = (mus * 1.25 + fx) * fade; bed = np.tanh(bed / np.abs(bed).max() * 1.35) * .8
sf.write(here / 'sound/music.wav', bed, SR)
only = fx + np.stack([fftconvolve(fx[:, c], ir[:, c])[:N] for c in (0, 1)], 1) * .012; lv = np.sqrt(fftconvolve((only ** 2).mean(1), np.ones(SR // 2) / (SR // 2), 'same').clip(1e-9)); only = only * np.clip((.06 / lv) ** .55, .6, 5)[:, None]; only = only * fade * 1.8; only = np.tanh(only) * .85; sf.write(here / 'sound/effects.wav', only, SR)     # effects alone, no music, no voice
voice = np.zeros(N); 
for i in range(8):
    a, sr = sf.read(here / f'scenes/{i + 1:03}.wav'); a = np.interp(np.arange(0, len(a) / sr, 1 / SR), np.arange(len(a)) / sr, a); k = int((ST[i] + .15) * SR); voice[k:k + len(a)] += a
voice *= .86 / np.abs(voice).max(); e = np.sqrt(fftconvolve(voice ** 2, np.ones(int(.25 * SR)) / (.25 * SR), 'same').clip(0)); duck = 1 - .66 * np.clip(e / .06, 0, 1); duck = fftconvolve(duck, np.ones(int(.3 * SR)) / (.3 * SR), 'same')
mix = bed * duck[:, None] * .75 + voice[:, None]; mix = np.tanh(mix * 1.05) * .92; sf.write(here / 'sound/mix.wav', mix, SR); print('ok', round(ST[-1], 2), 's')
