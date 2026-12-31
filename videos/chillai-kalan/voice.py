"""Lays the two-host narration over the picture, sentence by sentence, and dips the music under it.
usage: python voice.py narration.mp3 bed.wav out.wav"""
import subprocess, sys, wave, numpy as np
SR = 44100; DUR = 71
# start and end in the recording, where it goes in the reel, tempo
CUES = [(0, 5.9, .1, 1.12), (6.3, 7.95, 5.5, 1), (8.43, 11.48, 7.4, 1.1), (11.9, 14.2, 10.5, 1), (14.55, 18.08, 14.1, 1), (18.52, 21.55, 18.15, 1.1), (21.92, 24.28, 21.05, 1.06), (24.65, 26.45, 23.4, 1),
        (26.74, 28.2, 25.5, 1), (28.43, 29.68, 27.75, 1), (29.9, 31.88, 30.1, 1), (32.32, 35.36, 34.2, 1), (35.83, 37.55, 37.45, 1), (37.67, 40.87, 39.7, 1), (41.15, 42.44, 43.1, 1), (42.87, 43.72, 44.65, 1),
        (43.95, 45.16, 46.35, 1), (45.27, 46.28, 47.8, 1), (46.51, 48.33, 49.5, 1), (48.78, 51.51, 52.05, 1), (51.83, 53.85, 55.5, 1), (54.11, 55.61, 58.15, 1), (55.87, 56.97, 59.8, 1), (57.38, 58.54, 61.2, 1),
        (58.73, 59.9, 62.85, 1), (60.09, 61.87, 65.3, 1), (62.23, 62.83, 67.8, 1), (63.01, 64.95, 68.85, 1)]
def ff(af, a=None, b=None): return np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', sys.argv[1], '-af', (f'atrim={a}:{b},asetpts=PTS-STARTPTS,' if b else '') + af, '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
CLEAR = 'highpass=f=75,equalizer=f=300:t=q:w=1.1:g=-1.5,equalizer=f=3400:t=q:w=1.1:g=2.5,deesser=i=0.25,acompressor=threshold=0.1:ratio=3:attack=6:release=120:makeup=2.2,alimiter=limit=0.89'
v = np.zeros(SR * DUR)
last = 0
for a, b, at, k in CUES:
    x = ff((f'atempo={k},' if k != 1 else '') + CLEAR, a, b).copy(); f = int(.015 * SR); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
    if at < last - .02: print('overlap', at, round(last, 2))
    s = int(at * SR); x = x[:len(v) - s]; v[s:s + len(x)] += x; last = at + len(x) / SR
with wave.open(sys.argv[2]) as w: bed = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2) / 32768
n = SR // 100; on = (np.abs(v[:len(v) // n * n]).reshape(-1, n).max(1) > .02).astype(float); on = np.convolve(np.pad(on, 14, mode='edge'), np.ones(29), 'valid').clip(0, 1); g = np.zeros_like(on); q = 0
for i, z in enumerate(on): q += (z - q) * (.22 if z > q else .05); g[i] = q
duck = 1 - .62 * np.interp(np.arange(len(v)), np.arange(len(g)) * n, g)
m = min(len(bed), len(v)); out = bed[:m] * duck[:m, None] + v[:m, None] * .92; pk = np.abs(out).max(); out = np.where(np.abs(out) > .8, np.sign(out) * (.8 + .16 * np.tanh((np.abs(out) - .8) / .16)), out)
with wave.open(sys.argv[3], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype('<i2').tobytes())
r = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9); k = np.interp(np.arange(m), np.arange(len(g)) * n, g) > .9; print('voice over music dB', round(r(v[:m][k]) - r((bed[:m] * duck[:m, None])[k]), 1), 'raw peak', round(pk, 2), 'last word ends', round(last, 2))
