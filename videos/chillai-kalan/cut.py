"""Plans the fast cut: narration phrases with every pause taken out, the shots that follow them, and word timings for the captions.
usage: python cut.py narration.mp3 work_dir  ->  work_dir/voice.wav, edit.json"""
import json, subprocess, sys, wave, numpy as np
SR = 44100; TEMPO = 1.08
# start, end in the recording, words (a _ joins words that are lit together; "shown=spoken" when the caption uses figures)
P = [(0, 2.74, 'कश्मीर में पानी पाइप के अंदर ही जम रहा_है,'), (3.09, 5.0, 'और ये ठंड अभी एक महीना'), (5.14, 5.88, 'और चलेगी!'), (14.58, 15.31, '30=तीस दिसंबर,'), (15.64, 18.04, 'श्रीनगर माइनस 8.3!=आठ_दशमलव_तीन'),
     (18.55, 21.51, 'रिकॉर्ड में दिसंबर की चौथी सबसे ठंडी रात।'), (21.95, 23.23, 'पहलगाम और गुलमर्ग,'), (23.40, 24.24, 'माइनस 13।=तेरह'), (24.68, 26.41, 'डल_झील के कुछ हिस्से जम गए,'), (26.78, 28.16, 'बर्फ पर पैर मत रखना!'),
     (29.93, 31.84, 'कश्मीर घाटी एक बड़ा कटोरा है।'), (32.35, 33.73, 'एक तरफ पीर पंजाल,'), (33.86, 35.32, 'दूसरी तरफ ग्रेटर हिमालय।'), (35.86, 37.51, 'रात में गर्मी निकल जाती_है,'), (37.69, 39.21, 'और ठंडी, भारी हवा'), (39.35, 40.82, 'इसी कटोरे में बैठ जाती_है।'),
     (46.54, 48.29, 'फिर_भी इसका इंतज़ार होता_है!'), (48.81, 51.47, 'यही बर्फ गर्मियों में झेलम को पानी देती_है,'), (51.86, 53.81, 'और सेब को भी यही ठंड चाहिए।'), (60.12, 61.83, 'माइनस 8=आठ में डल_झील जाओगे?'), (62.26, 62.79, 'कमेंट करो,'), (63.04, 63.84, 'और फॉलो करो'), (63.99, 64.89, 'POV=पीओवी भारत!')]
CLEAR = 'highpass=f=75,equalizer=f=300:t=q:w=1.1:g=-1.5,equalizer=f=3400:t=q:w=1.1:g=2.5,deesser=i=0.25,acompressor=threshold=0.1:ratio=3:attack=6:release=120:makeup=2.2,alimiter=limit=0.89'
ff = lambda a, b: np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', sys.argv[1], '-af', f'atrim={a}:{b},asetpts=PTS-STARTPTS,atempo={TEMPO},{CLEAR}', '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).copy()
at = .06; st, en, words, seg = [], [], [], []
for a, b, s in P:
    x = ff(max(0, a - .03), b + .05); n = int(.012 * SR); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n); seg.append((at, x)); lead = .03 / TEMPO if a else 0; s0, s1 = at + lead, at + lead + (b - a) / TEMPO; st.append(s0); en.append(s1)
    w = [(q.split('=') * 2)[:2] for q in s.split()]; ln = [len(z.strip(',।!?')) + .6 for _, z in w]; c = np.concatenate([[0], np.cumsum(ln)]) / sum(ln); words += [dict(w=q.replace('_', ' '), a=round(s0 + (s1 - s0) * c[i], 3), b=round(s0 + (s1 - s0) * c[i + 1], 3), p=len(st) - 1) for i, (q, _) in enumerate(w)]
    at = s1 + (.045 if s[-1] in '।!?' else .01)
END = round(en[-1] + .75, 2); v = np.zeros(int(SR * END))
for a, x in seg: i = int(a * SR); x = x[:len(v) - i]; v[i:i + len(x)] += x
# shots: when they start (phrase, share of it), then the piece of the long render they show, zoom
f = lambda p, u=0: 0 if p == 0 and u == 0 else round(st[p] + (en[p] - st[p]) * u, 3)
SH = [(f(0), 0, .78, 1), (f(0, .26), 1.55, 3.26, 1), (f(1), 3.4, 5.16, 1), (f(1, .62), 5.25, 7.25, 1), (f(3), 13.95, 16.6, 1), (f(4, .33), 16.3, 18.05, 1.45), (f(5), 18.15, 20.75, 1), (f(5, .5), 9.85, 13.8, 1), (f(6), 20.85, 22.95, 1), (f(7), 27.62, 29.15, 1), (f(8), 23.05, 25.15, 1), (f(9), 25.6, 27.5, 1),
      (f(10), 29.2, 43, 1), (f(16), 44.6, 46.25, 1), (f(16, .34), 46.35, 47.65, 1), (f(16, .67), 47.75, 49.15, 1), (f(17), 52.05, 53.65, 1), (f(17, .42), 53.75, 55.35, 1), (f(18), 55.45, 57.85, 1), (f(19), 65.25, 67.55, 1), (f(20), 62.75, 65.15, 1), (f(21, .3), 67.7, 70.95, 1)]
shots = [dict(t=s[0], e=(SH[i + 1][0] if i + 1 < len(SH) else END), a=s[1], b=s[2], z=s[3]) for i, s in enumerate(SH)]
MAP = [(f(10), 29.2), (f(11), 33.9), (f(12), 35.4), (f(13), 37.1), (f(14), 39.8), (f(16), 43)]
json.dump(dict(end=END, st=st, en=en, words=words, shots=shots, map=MAP), open(sys.argv[2] + '/edit.json', 'w'), ensure_ascii=False)
with wave.open(sys.argv[2] + '/voice.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((v.clip(-1, 1) * 32767).astype('<i2').tobytes())
q = np.abs(v); k = SR // 100; e = q[:len(q) // k * k].reshape(-1, k).max(1) > .02; g = m = 0
for z in e[:int(en[-1] * 100)]: g = 0 if z else g + 1; m = max(m, g)
print('length', END, 'longest gap in speech', m / 100, 's'); print(' '.join(f"{s['t']:.2f}+{s['e'] - s['t']:.2f}(x{(s['b'] - s['a']) / (s['e'] - s['t']):.1f})" for s in shots))
