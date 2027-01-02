"""The whole reel faster, picture, voice, captions and sound on one clock: 1.2x, the opening 1.3x with its gaps closed up.
usage: python faster.py old_work new_work   (writes voice.wav, edit.json and picture.txt, the ffmpeg time map)"""
import json, subprocess, sys, wave, numpy as np
OLD, OUT = sys.argv[1:3]; SR = 44100; d = json.load(open(OLD + '/edit.json')); END = d['end']
SEG = [(0, .93, 1.3), (.93, 1.05, 2.4), (1.05, 2.92, 1.3), (2.92, 3.08, 2.4), (3.08, 5.64, 1.3), (5.64, 6.28, 1.7), (6.28, END, 1.2)]
T = [0]; [T.append(T[-1] + (b - a) / k) for a, b, k in SEG]; A = [a for a, _, _ in SEG] + [END]; m = lambda t: round(float(np.interp(t, A, T)), 3)
v = np.zeros(int(T[-1] * SR) + 1, np.float32)
for (a, b, k), t0, t1 in zip(SEG, T, T[1:]):
    y = np.frombuffer(subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', OLD + '/voice.wav', '-af', f'atrim={a}:{b},asetpts=PTS-STARTPTS,rubberband=tempo={k}:formant=preserved:transients=crisp', '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).copy()
    i = int(t0 * SR); y = y[:min(int((t1 - t0) * SR), len(v) - i)]; n = 200; y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n); v[i:i + len(y)] += y; print(k, 'level at the join', np.abs(y[n:n + 400]).max().round(3), np.abs(y[-n - 400:-n]).max().round(3))
o = wave.open(OLD + '/voice.wav'); o = np.frombuffer(o.readframes(o.getnframes()), '<i2') / 32768; rms = lambda y: np.sqrt((y[np.abs(y) > .03] ** 2).mean())   # as loud as before, peaks held down smoothly
g = rms(o) / rms(v); v = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'volume={g},alimiter=limit=0.89:level=0:latency=1', '-f', 'f32le', '-'], input=v.astype(np.float32).tobytes(), capture_output=True, check=True).stdout, np.float32); print('gain', round(float(g), 2), 'rms', rms(o).round(3), rms(v).round(3))
mp = lambda q, ks: dict(q, **{k: m(q[k]) for k in ks}); new = dict(d, end=T[-1], tempo=1.2, st={k: m(x) for k, x in d['st'].items()}, en={k: m(x) for k, x in d['en'].items()}, words=[mp(w, 'ab') for w in d['words']], shots=[mp(q, 'te') for q in d['shots']])
json.dump(new, open(OUT + '/edit.json', 'w'), ensure_ascii=False)
with wave.open(OUT + '/voice.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((v * 32767).astype('<i2').tobytes())
e = f'{T[-1]}'
for (a, b, k), t0 in list(zip(SEG, T))[::-1]: e = f'if(lt(T,{b}),{t0:.6f}+(T-{a})/{k},{e})'
open(OUT + '/picture.txt', 'w').write(f"setpts='({e})/TB',fps=60"); print('length', round(T[-1], 3), {k: new['st'][k] for k in ('ridge', 'walk', 'tank', 'brit', 'y1864', 'pov')}, new['en']['pov'])
