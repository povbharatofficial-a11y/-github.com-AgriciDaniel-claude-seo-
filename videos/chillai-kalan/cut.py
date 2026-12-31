"""Plans the reel: narration lines with a short wait at every change of sentence, the shots that follow them, and word timings for the captions.
usage: python cut.py one.wav work_dir [speed]  ->  work_dir/voice.wav, edit.json"""
import json, subprocess, sys, wave, numpy as np
SR = 44100; TEMPO = 1.05; K = float(sys.argv[3]) if len(sys.argv) > 3 else 1   # K plays the whole reel faster: times in edit.json stay as planned, voice.wav is K times shorter at the same pitch
# name, start and end in the recording, wait after it, words (_ joins words that are lit together; / starts a new caption; "shown=spoken" when the caption uses figures)
P = [('water', .04, 2.74, .3, 'कश्मीर में पानी / पाइप के अंदर ही / जम रहा_है,'), ('still', 3.1, 5.01, .12, 'और ये ठंड / अभी एक महीना'), ('more', 5.13, 5.88, .75, 'और चलेगी!'),
     ('name', 6.31, 7.89, .9, 'नाम है चिल्लई_कलां।'), ('chilla', 8.45, 9.97, .4, 'चिल्ला यानी 40=चालीस दिन,'), ('kalan', 10.37, 11.43, .7, 'कलां यानी बड़ा।'), ('dates', 11.94, 14.18, .9, '21=इक्कीस दिसंबर से / 29=उनतीस जनवरी तक।'),
     ('dec30', 14.57, 15.31, .3, '30=तीस दिसंबर,'), ('minus', 15.64, 18.04, .7, 'श्रीनगर माइनस 8.3!=आठ_दशमलव_तीन'), ('record', 18.54, 21.51, .75, 'रिकॉर्ड में / दिसंबर की / चौथी सबसे ठंडी रात।'), ('pahal', 21.94, 23.24, .15, 'पहलगाम और गुलमर्ग,'), ('thirteen', 23.39, 24.24, .75, 'माइनस 13।=तेरह'),
     ('dal', 24.68, 26.41, .35, 'डल_झील के कुछ / हिस्से जम गए,'), ('foot', 26.77, 28.16, .7, 'बर्फ पर पैर / मत रखना!'), ('why', 28.45, 29.64, 1, 'पर इतनी ठंड क्यों?'),
     ('bowl', 29.93, 31.84, 1, 'कश्मीर घाटी / एक बड़ा कटोरा है।'), ('pir', 32.35, 33.73, .55, 'एक तरफ पीर पंजाल,'), ('great', 33.85, 35.32, 1, 'दूसरी तरफ / ग्रेटर हिमालय।'), ('heat', 35.86, 37.51, .6, 'रात में गर्मी / निकल जाती_है,'), ('cold', 37.69, 39.21, .15, 'और ठंडी, भारी हवा'), ('sink', 39.35, 40.83, 1, 'इसी कटोरे में / बैठ जाती_है।'),
     ('live', 41.19, 42.39, .75, 'तो लोग रहते / कैसे हैं?'), ('pheran', 42.89, 43.68, .25, 'ऊनी फेरन,'), ('kangri', 43.97, 45.12, .17, 'कोयले वाली कांगड़ी'), ('harisa', 45.29, 46.24, .6, 'और गरम हरीसा।'), ('wait', 46.54, 48.29, .75, 'फिर_भी इसका / इंतज़ार होता_है!'), ('snow', 48.81, 51.47, .4, 'यही बर्फ गर्मियों में / झेलम को / पानी देती_है,'), ('apple', 51.86, 53.81, .75, 'और सेब को भी / यही ठंड चाहिए।'),
     ('khurd', 54.14, 55.58, .3, 'इसके बाद चिल्लई_खुर्द,'), ('small', 55.9, 56.94, .5, 'यानी छोटी ठंड।'), ('bachha', 57.41, 58.47, .3, 'फिर चिल्लई_बच्चा,'), ('baby', 58.76, 59.86, .75, 'यानी बेबी ठंड!'), ('dare', 60.12, 61.83, .6, 'माइनस 8=आठ में / डल_झील जाओगे?'), ('comment', 62.26, 62.79, .25, 'कमेंट करो,'), ('follow', 63.04, 63.84, .15, 'और फॉलो करो'), ('pov', 63.99, 64.89, 0, 'POV=पीओवी भारत!')]
CLEAR = 'highpass=f=75,equalizer=f=300:t=q:w=1.1:g=-1.5,equalizer=f=3400:t=q:w=1.1:g=2.5,deesser=i=0.25,acompressor=threshold=0.1:ratio=3:attack=6:release=120:makeup=2.2,alimiter=limit=0.89'
ff = lambda a, b: np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', sys.argv[1], '-af', f'atrim={a}:{b},asetpts=PTS-STARTPTS,atempo={TEMPO * K},{CLEAR}', '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).copy()
at = .06; st, en, words, seg = {}, {}, [], []
for key, a, b, wait, s in P:
    a0 = max(0, a - .04); x = ff(a0, b + .06); n = int(.012 * SR); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n); loud = x[np.abs(x) > .03]; x *= np.clip(.17 / np.sqrt((loud ** 2).mean()), .75, 1.35); seg.append((at, x)); s0 = at + (a - a0) / TEMPO; s1 = s0 + (b - a) / TEMPO; st[key], en[key] = round(s0, 3), round(s1, 3)
    grp = [i for i, h in enumerate(s.split(' / ')) for _ in h.split()]; w = [(q.split('=') * 2)[:2] for q in s.split() if q != '/']; ln = [len(z.strip(',।!?')) + .6 for _, z in w]; c = np.concatenate([[0], np.cumsum(ln)]) / sum(ln); words += [dict(w=q.replace('_', ' '), a=round(s0 + (s1 - s0) * c[i], 3), b=round(s0 + (s1 - s0) * c[i + 1], 3), p=f'{key}{grp[i]}') for i, (q, _) in enumerate(w)]
    at = s1 + wait - (.04 / TEMPO)
END = round((en['pov'] + .8) * 30) / 30; v = np.zeros(int(SR * END / K))
for a, x in seg: i = int(a / K * SR); x = x[:len(v) - i]; v[i:i + len(x)] += x
# shots: when they start (line, share of it), then the piece of the long render they show, zoom; a cut falls just before the line it belongs to
f = lambda p, u=0: 0 if p == 'water' and u == 0 else round(st[p] - .09 + (en[p] - st[p]) * u, 3)
SH = [(f('water'), 0, .78, 1), (f('water', .29), 1.55, 3.26, 1), (f('still'), 3.4, 5.16, 1), (f('more'), 5.25, 7.25, 1), (f('name'), 7.35, 9.75, 1), (f('chilla'), 9.85, 12, 1), (f('dates'), 12, 13.8, 1.12), (f('dec30'), 13.95, 16.6, 1), (f('minus', .33), 16.3, 18.05, 1.12), (f('record'), 18.15, 19.6, 1), (f('record', .5), 19.6, 20.75, 1.1),
      (f('pahal'), 20.85, 22.95, 1), (f('dal'), 23.05, 25.15, 1), (f('foot'), 25.3, 26.35, 1), (f('why'), 27.62, 29.15, 1), (f('bowl'), 29.2, 43, 1), (f('live'), 43.05, 44.45, 1), (f('pheran'), 44.6, 46.25, 1), (f('kangri'), 46.35, 47.65, 1), (f('harisa'), 47.75, 49.15, 1), (f('wait'), 49.3, 51.95, 1), (f('snow'), 52.05, 53.65, 1), (f('snow', .42), 53.75, 55.35, 1),
      (f('apple'), 55.45, 57.85, 1), (f('khurd'), 57.95, 60.3, 1), (f('bachha'), 60.4, 62.65, 1.08), (f('baby'), 62.75, 65.15, 1), (f('dare'), 65.25, 67.55, 1), (f('comment'), 67.7, 70.95, 1)]
shots = [dict(t=s[0], e=(SH[i + 1][0] if i + 1 < len(SH) else END), a=s[1], b=s[2], z=s[3]) for i, s in enumerate(SH)]
MAP = [(f('bowl'), 29.2), (f('pir'), 33.9), (f('great'), 35.4), (f('heat'), 37.1), (f('cold'), 39.8), (f('live'), 43)]
json.dump(dict(end=END, speed=K, st=st, en=en, words=words, shots=shots, map=MAP), open(sys.argv[2] + '/edit.json', 'w'), ensure_ascii=False)
with wave.open(sys.argv[2] + '/voice.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((v.clip(-1, 1) * 32767).astype('<i2').tobytes())
print('length', round(END / K, 2)); print(' '.join(f"{s['t']:.2f}+{s['e'] - s['t']:.2f}(x{(s['b'] - s['a']) / (s['e'] - s['t']):.1f})" for s in shots))
