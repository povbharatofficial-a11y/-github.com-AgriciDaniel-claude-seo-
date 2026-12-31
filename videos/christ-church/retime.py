"""Fit a new recording to the reel. python retime.py folder_with_r0..r7.wav out.wav timing.js(on)
Shortens long pauses, raises the tempo a little, and writes pairs of (old word time, new word time) that move captions, cuts and sounds."""
import sys, re, json, wave, subprocess, numpy as np
D, out, js = sys.argv[1:4]; TEMPO, KEEP, SR = 1.12, .2, 44100
W = ["0 .38 .95 1.08 1.5 1.9 2.06 2.6 3.18 3.38 3.82 4.14 4.48 5.34 5.57 5.82 6.3 6.48 7.41 7.74 8.1 8.56 8.7 9 9.73 9.88 10.24",
 "0 .32 .52 1.02 1.36 1.72 2.69 3 3.32 3.48 3.94 4.24 4.85 5.05 5.54 5.7 6 6.18 6.48",
 "0 .2 .44 1.1 1.92 2.84 3.1 3.58 3.98 4.22 4.58 4.88 5.08 5.5 6.43 6.86 7.16 7.6 8.04 8.64 8.78 9.08 9.36 9.5 9.92 10.12 10.26 10.48 10.64 10.92",
 "0 .3 .62 .88 1.14 1.6 1.86 2 2.7 2.86 3.36 4.02 4.42 5.8 6.3 6.58 7.08 7.4",
 "0 .36 .66 1.48 1.84 2.26 2.61 2.9 3.18 3.42 4.06 4.2 4.64 5.14 5.3 5.42 5.66 6.27 6.42 6.58 7 7.22 7.72 7.92 8.3 8.56",
 "0 .5 .64 1.45 2.42 2.82 3.28 3.78 3.9",
 "0 .36 .66 1.76 2.06 2.85 3.32 3.46 3.88 4.3 4.68 4.98 5.28 5.54 5.9 6.63 6.76 7.12 7.54 8.04 8.69 9.32 9.46 9.74 10.16 10.27",
 "0 .38 .95 1.34 1.98 2.1 2.54 3.2 3.84"]
src = re.search(r'const LINES = (\[\[.*?\]\]);', open('text.js').read(), re.S)[1]
old = [(float(a), [float(x) for x in re.findall(r'@([\d.]+)', b)]) for a, b in re.findall(r'\[([\d.]+), `(.*?)`\]', src, re.S)]
pairs, parts, at = [], [np.zeros(int(.12 * SR))], .12
for i, ws in enumerate(W):
    ws = [float(x) for x in ws.split()]; o, ow = old[i]; assert len(ws) == len(ow), (i, len(ws), len(ow))
    with wave.open(f'{D}/r{i}.wav') as w: a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
    e = np.sqrt(np.convolve(a ** 2, np.ones(882) / 882, 'same')); q = np.concatenate([[0], (e < 10 ** (-38 / 20)).astype(int), [0]]); d = np.flatnonzero(np.diff(q)); cut = []
    for s, f in zip(d[::2], d[1::2]):
        last = f >= len(a) - 900; keep = int((.16 if last else KEEP) * SR)
        if f - s > keep: m = s + keep // 2; cut.append((m, m + f - s - keep))
    pos = lambda x: (x * SR - sum(max(0, min(x * SR, f) - s) for s, f in cut)) / SR / TEMPO
    y = np.zeros(0); p = 0
    for s, f in cut + [(len(a), len(a))]:
        g = a[p:s].copy(); n = min(220, len(g) // 2); r = np.linspace(0, 1, n)
        if n: g[:n] *= r; g[-n:] *= r[::-1]
        y = np.concatenate([y, g]); p = f
    y = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={TEMPO}', '-f', 'f32le', '-'], input=y.astype(np.float32).tobytes(), capture_output=True, check=True).stdout, np.float32)
    pairs += [(round(o + u, 3), round(at + pos(v), 3)) for u, v in zip(ow, ws)]; parts += [y, np.zeros(int(.1 * SR))]; at += len(y) / SR + .1
v = np.concatenate(parts); v /= np.abs(v).max() / .95; end = round(at - .1, 3); pairs.append((54.45, end))
with wave.open(out, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((v * 32767).astype(np.int16).tobytes())
open(js, 'w').write(f'// made by retime.py: [time in the first recording, time in this one]\nexport const PAIRS = {json.dumps(pairs)};\nexport const END = {round(end + 2.95, 2)};\n'); assert all(b[1] > a[1] and b[0] > a[0] for a, b in zip(pairs, pairs[1:]))
M = lambda t: float(np.interp(t, [0] + [p[0] for p in pairs], [0] + [p[1] for p in pairs])); print('voice end', end, 'cut to priest', M(2.4667), 'day', M(10.12) - M(8.4), 'starts', [round(M(o), 2) for o, _ in old])
