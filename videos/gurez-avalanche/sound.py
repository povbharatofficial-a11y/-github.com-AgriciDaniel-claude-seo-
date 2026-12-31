"""Original sound: wind, slab crack, avalanche rumble, rotor, snow machine, footsteps and a soft low tone. No drums, no hero music.
usage: python sound.py  ->  sound/effects.wav (no voice, no music) and sound/mix.wav (voice + soft tone + effects)"""
from pathlib import Path
import subprocess
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
here = Path(__file__).resolve().parent; SR = 48000; SHOTS = [5.3, 6.6, 9.4, 10.6, 6.2, 7.0, 7.4]; ST = np.cumsum([0] + SHOTS); N = int(round(ST[-1] * SR)); t = np.arange(N) / SR; rng = np.random.default_rng(3); fx = np.zeros((N, 2)); mus = np.zeros((N, 2))
X = lambda d: np.arange(int(d * SR)) / SR; band = lambda x, lo, hi: sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x); nz = lambda d: rng.normal(0, 1, int(d * SR))
def put(b, s, at, pan=0.):
    i = int(at * SR); s = s[:max(0, N - i)]; b[i:i + len(s), 0] += s * (1 - max(0, pan)); b[i:i + len(s), 1] += s * (1 + min(0, pan))
gate = lambda a, b, f=.3: np.clip((t - a) / f + 1, 0, 1) * np.clip((b - t) / f + 1, 0, 1)
# wind, stronger in the storm shots
lvl = np.interp(t, [0, 5.3, 8.8, 9, 11.8, 14.3, 21.3, 21.4, 31.8, 32, 38, 38.2, 45, 45.2, 52.5], [.5, .4, .4, 1.1, 1, 1.3, 1.0, 1.2, 1.1, .7, .7, .4, .4, .75, .6])
for c in (0, 1): w = rng.normal(0, 1, N); fx[:, c] += lvl * (.050 * band(w, 160, 800) * (.6 + .4 * np.sin(2 * np.pi * .13 * t + c)) + .018 * band(w, 900, 2600) * (.5 + .5 * np.sin(2 * np.pi * .21 * t + 2 * c) ** 2))
# whoosh on each quick cut
def whoosh(at, d=.55, g=.30, pan=0.): x = X(d); e = np.sin(np.pi * np.clip(x / d, 0, 1) ** .7) ** 2; put(fx, g * e * (band(nz(d), 250, 1400) + .5 * band(nz(d), 1400, 5200) * (x / d)), at - d * .55, pan)
for i, c in enumerate([.72, 1.36, 1.98, 2.62, 3.24, 3.84, 4.42, 5.3, 8.8, 12.75, 15.46, 16.46, 17.76, 24.3, 27.9, 38.1]): whoosh(max(c, .31), pan=[-.4, .4][i % 2])
def boom(at, g=.7): x = X(2.2); put(fx, g * np.sin(2 * np.pi * (36 * x + 4 * (1 - np.exp(-18 * x)))) * np.exp(-2.4 * x) + g * .4 * band(nz(2.2), 50, 420) * np.exp(-4 * x), at)
def crack(at, g=.5): 
    for k, d in enumerate((0, .035, .09, .16)): x = X(.25); put(fx, g * (.9 ** k) * band(nz(.25), 500, 5200) * np.exp(-34 * x), at + d, [-.3, .3][k % 2])
def rumble(a, b, g=.6, peak=.8): 
    d = b - a; x = X(d); e = np.interp(x / d, [0, peak, 1], [.12, 1, 0]) ** 1.3
    for p in (-.5, .5): put(fx, g * e * (band(nz(d), 28, 130) * 1.5 + .55 * band(nz(d), 130, 700) * (.7 + .3 * np.sin(2 * np.pi * 5.3 * x + p)) + .16 * band(nz(d), 1500, 6000) * e), a, p)
boom(.0, .45); crack(1.42); rumble(1.4, 2.7, .35, .7); rumble(3.2, 3.95, .22, .5); rumble(4.3, 6.0, .55, .55); boom(4.42, .7)
crack(11.98, .6); boom(12.0, .5); rumble(12.0, 15.6, .80, .62); boom(14.1, .55); rumble(38.1, 44.9, .20, .5); crack(28.6, .28); rumble(28.6, 32.1, .22, .6)
# snow hiss as the cloud settles
x = X(4.5); put(fx, .05 * band(nz(4.5), 2500, 9000) * np.exp(-.7 * x), 14.2, .2)
# snow machine, then the two-rotor helicopter
x = X(3.1); put(fx, .14 * (np.sign(np.sin(2 * np.pi * 31 * x)) * .4 + np.sin(2 * np.pi * 62 * x) + .5 * band(nz(3.1), 80, 500)) * np.minimum(1, x / .2) * np.clip((3.1 - x) / .3, 0, 1), 21.25, -.3)
d = 7.7; x = X(d); ph = 2 * np.pi * 11.3 * x; chop = np.clip(np.sin(ph), 0, 1) ** 5 + .7 * np.clip(np.sin(ph + 2.0), 0, 1) ** 5; far = np.interp(x, [0, 3.5, 3.7, d], [1, 1, .5, .42]); put(fx, .34 * far * chop * (band(nz(d), 50, 320) * 1.3 + .5 * np.sin(2 * np.pi * 45 * x)) * np.minimum(1, x / .3) * np.clip((d - x) / .5, 0, 1) + .02 * far * np.sin(2 * np.pi * 640 * x), 24.3, .1)
# steps and shovels in the snow
for k, b in enumerate(np.arange(32.1, 37.8, .29)): x = X(.2); put(fx, .10 * band(nz(.2), 700, 3800) * np.sin(np.pi * x / .2) ** 1.5 * (.6 + .4 * rng.random()), b + rng.uniform(0, .05), rng.uniform(-.6, .6))
for b in (32.7, 34.1, 35.6, 37.0): x = X(.45); put(fx, .12 * band(nz(.45), 1200, 5200) * np.exp(-7 * x), b, rng.uniform(-.4, .4))
# soft low tone: D and A, a quiet minor colour near the end
for f, a, g0, g1 in ((73.4, .05, 0, 53), (110, .032, 5, 53), (146.8, .020, 14, 53), (174.6, .016, 14, 38), (220, .012, 32, 53), (174.6, .016, 45, 53), (293.7, .007, 45, 53)):
    for c, dt in ((0, .9985), (1, 1.0015)): mus[:, c] += a * np.sin(2 * np.pi * f * dt * t) * (.7 + .3 * np.sin(2 * np.pi * .07 * t + f)) * gate(g0 + 1.5, g1, 1.5)
ir = rng.normal(0, 1, (int(2.4 * SR), 2)) * np.exp(-np.arange(int(2.4 * SR)) / SR * 2.3)[:, None]; rev = lambda b, g: b + g * np.stack([fftconvolve(b[:, c], ir[:, c])[:N] for c in (0, 1)], 1); fx = rev(fx, .010); mus = rev(mus, .010)
fade = (np.clip(t / .04, 0, 1) * np.clip((ST[-1] - t) / 1.0, 0, 1))[:, None]; only = np.tanh(fx * fade * 1.7) * .88
# the effects are laid out on the original 52.5 s timeline, then everything is played SPEED times faster (same pitch)
SPEED = 1.2; M = int(round(N / SPEED))
def quick(x): sf.write(here / 'sound/q.wav', x * .2, SR, subtype='FLOAT'); subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', here / 'sound/q.wav', '-af', f'atempo={SPEED}', '-c:a', 'pcm_f32le', here / 'sound/q2.wav'], check=True); y = sf.read(here / 'sound/q2.wav')[0] * 5; return np.pad(y, ((0, max(0, M - len(y))), (0, 0)))[:M]
fx, mus, only = quick(fx), quick(mus), quick(only); fade = np.interp(np.arange(M) * SPEED, np.arange(N), fade[:, 0])[:, None]; ST = ST / SPEED; N = M; sf.write(here / 'sound/effects.wav', only, SR)
v = np.zeros(N)
for i in range(7): a, sr = sf.read(here / f'scenes/{i + 1:03}.wav'); a = np.interp(np.arange(0, len(a) / sr, 1 / SR), np.arange(len(a)) / sr, a); k = int((ST[i] + [.03, .10, .42, .10, .10, .10, .10][i]) * SR); a = a[:N - k]; v[k:k + len(a)] += a
v *= .86 / np.abs(v).max(); e = np.sqrt(fftconvolve(v ** 2, np.ones(SR // 4) / (SR // 4), 'same').clip(0)); duck = fftconvolve(1 - .84 * np.clip(e / .06, 0, 1), np.ones(int(.25 * SR)) / int(.25 * SR), 'same')
sf.write(here / 'sound/mix.wav', np.tanh((np.tanh(fx * 1.2) * .62 + mus * 1.5) * fade * duck[:, None] + v[:, None]) * .93, SR); print('ok', N / SR)
