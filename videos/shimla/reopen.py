"""The fast opening: puts the new first line over the old narration and moves everything after the tank CUT seconds earlier.
usage: python reopen.py old_work new_line.mp3 new_work   (old_work holds voice.wav and edit.json of the first cut)"""
import json, subprocess, sys, wave, numpy as np
SR = 44100; CUT = 35 / 30; TEMPO = 1.08; OLD, NEW, OUT = sys.argv[1:4]; d = json.load(open(OLD + '/edit.json')); END = 60.4
w = wave.open(OLD + '/voice.wav'); old = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; old = old.reshape(-1, w.getnchannels())[:, 0]; assert w.getframerate() == SR
CLEAR = 'highpass=f=75,equalizer=f=300:t=q:w=1.1:g=-1.5,equalizer=f=3400:t=q:w=1.1:g=2.5,deesser=i=0.25,acompressor=threshold=0.1:ratio=3:attack=6:release=120:makeup=2.2,alimiter=limit=0.89'
A, B = 5.19, 8.27; x = np.frombuffer(subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', NEW, '-af', f'atrim={A}:{B},asetpts=PTS-STARTPTS,atempo={TEMPO},{CLEAR}', '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).copy()
def put(v, at, y, fade=.012): y = y.copy(); n = int(fade * SR); y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n); i = int(at * SR); y = y[:len(v) - i]; v[i:i + len(y)] += y
rms = lambda y: np.sqrt((y[np.abs(y) > .03] ** 2).mean()); cut = lambda a, b: old[int(a * SR):int(b * SR)]; x *= rms(cut(3.2, 6.8)) / rms(x)
v = np.zeros(int(END * SR), np.float32); AT, K0, K1, T = .03, 4.265, 6.80, 3.12; at = lambda s: round(AT + (s - A) / TEMPO, 3); put(v, AT, x); put(v, T, cut(K0, K1)); put(v, 7.2 - CUT, old[int(7.2 * SR):])
W = [('शिमला', 5.23, 5.61, 'n0'), ('का', 5.61, 5.75, 'n0'), ('रिज,', 5.75, 6.1, 'n0'), ('और', 6.33, 6.49, 'n1'), ('इसके', 6.49, 6.71, 'n1'), ('नीचे', 6.71, 6.95, 'n1'), ('छुपा है', 6.95, 7.41, 'n2'), ('इतना', 7.41, 7.87, 'n3'), ('पानी!', 7.87, 8.24, 'n3')]
words = [dict(w=a, a=at(b), b=at(c), p=p) for a, b, c, p in W]; sh = lambda t: round(t - K0 + T, 3); words += [dict(w=a, a=sh(b), b=sh(c), p=p) for a, b, c, p in [('करीब', 4.27, 4.62, 't0'), ('45', 4.66, 5.5, 't1'), ('लाख', 5.5, 5.86, 't1'), ('लीटर', 5.86, 6.22, 't1'), ('पानी!', 6.24, 6.72, 't2')]]
words += [dict(q, a=round(q['a'] - CUT, 3), b=round(q['b'] - CUT, 3)) for q in d['words'] if q['a'] > 7.2]
st = {k: round(a - CUT, 3) for k, a in d['st'].items()}; en = {k: round(a - CUT, 3) for k, a in d['en'].items()}; st.update(ridge=.05, walk=at(6.33), dive=1.64, tank=T); en.update(ridge=at(6.1), walk=at(8.24), tank=sh(6.72))
shots = [dict(t=a, e=b, kind='v') for a, b in ((0, 1.64), (1.64, 3.08), (3.08, 7.42 - CUT))] + [dict(q, t=q['t'] - CUT, e=q['e'] - CUT) for q in d['shots'] if q['t'] > 7]
json.dump(dict(d, end=END, st=st, en=en, words=words, shots=shots), open(OUT + '/edit.json', 'w'), ensure_ascii=False)
o = wave.open(OUT + '/voice.wav', 'wb'); o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(v, -1, 1) * 32767).astype(np.int16).tobytes()); o.close(); print('line ends', at(8.24), 'tank', T, sh(6.72), 'then', st['brit'])
