"""Plans the reel: narration lines with a wait at every change of sentence, the shots that follow them, and word timings for the captions.
usage: python cut.py narration.wav work_dir  ->  work_dir/voice.wav, edit.json"""
import json, subprocess, sys, wave, numpy as np
SR = 44100; TEMPO = 1.05
# name, start and end in the recording, wait after it, words (_ joins words lit together; / starts a new caption; shown=spoken)
P = [('ridge', .0, 1.28, .2, 'शिमला का रिज!'), ('walk', 1.58, 2.91, .45, 'आप इसके / ऊपर घूमते हैं,'), ('tank', 3.24, 6.96, .75, 'और नीचे / छुपा_है करीब / 45=पैंतालीस लाख लीटर / पानी!'),
     ('brit', 7.47, 9.03, .2, 'अंग्रेज़ों के / ज़माने का टैंक,'), ('old', 9.29, 11.21, .8, 'करीब 140=एक_सौ_चालीस / साल पुराना।'),
     ('y1864', 11.73, 14.49, .3, '1864=अठारह_सौ_चौंसठ में / अंग्रेज़ों ने / शिमला को बनाया,'), ('cap', 14.81, 16.27, .85, 'अपनी गर्मियों / की राजधानी।'),
     ('church', 16.83, 18.5, .25, 'रिज पर खड़ा ये / क्राइस्ट चर्च,'), ('y1857', 18.75, 20.52, .85, '1857=अठारह_सौ_सत्तावन से / यहीं है।'),
     ('mall', 21.02, 22.19, .3, 'ये है / मॉल रोड,'), ('cars', 22.52, 23.93, .2, 'यहाँ आम गाड़ियाँ / नहीं चलतीं,'), ('foot', 24.18, 25.32, .75, 'बस पैदल चलो!'),
     ('gaiety', 25.75, 26.92, .25, 'ये गेयटी / थिएटर,'), ('y1887', 27.23, 29.43, .8, '1887=अठारह_सौ_सत्तासी से / नाटकों का घर।'),
     ('lodge', 29.85, 31.26, .25, 'और वाइसरीगल / लॉज,'), ('part', 31.54, 33.8, .85, 'यहीं हुई_थी / भारत के बँटवारे / पर चर्चा।'),
     ('peak', 34.31, 36.72, .3, 'सबसे ऊँची / चोटी पर / जाखू मंदिर,'), ('han', 37.1, 39.73, .65, 'और 108=एक_सौ_आठ फीट के / हनुमान जी!'), ('spec', 39.97, 41.39, .15, 'बस चश्मा / संभालना,'), ('monkey', 41.57, 42.64, .85, 'बंदर देख / रहे_हैं!'),
     ('sanj', 43.12, 45.67, .75, 'शाम को संजौली / सोने जैसी / चमकती_है।'), ('night', 46.1, 48.45, .8, 'रात में / पूरा शहर / तारों जैसा।'),
     ('carn', 48.81, 51.02, .2, 'सर्दियों में / विंटर कार्निवल / की रौनक,'), ('snow', 51.32, 53.69, .85, 'और फिर वही शिमला, / बर्फ की / चादर में!'),
     ('fav', 54.19, 56.32, .4, 'शिमला में आपकी / फेवरेट जगह / कौन_सी है?'), ('com', 56.64, 57.22, .25, 'कमेंट करो,'), ('fol', 57.41, 58.24, .12, 'और फॉलो करो'), ('pov', 58.31, 59.0, 0, 'POV=पीओवी भारत!')]
CLEAR = 'highpass=f=75,equalizer=f=300:t=q:w=1.1:g=-1.5,equalizer=f=3400:t=q:w=1.1:g=2.5,deesser=i=0.25,acompressor=threshold=0.1:ratio=3:attack=6:release=120:makeup=2.2,alimiter=limit=0.89'
ff = lambda a, b: np.frombuffer(subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', sys.argv[1], '-af', f'atrim={a}:{b},asetpts=PTS-STARTPTS,atempo={TEMPO},{CLEAR}', '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).copy()
at = .08; st, en, words, seg = {}, {}, [], []
for key, a, b, wait, s in P:
    a0 = max(0, a - .04); x = ff(a0, b + .06); n = int(.012 * SR); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n); loud = x[np.abs(x) > .03]; x *= np.clip(.17 / np.sqrt((loud ** 2).mean()), .75, 1.35); seg.append((at, x)); s0 = at + (a - a0) / TEMPO; s1 = s0 + (b - a) / TEMPO; st[key], en[key] = round(s0, 3), round(s1, 3)
    grp = [i for i, h in enumerate(s.split(' / ')) for _ in h.split()]; w = [(q.split('=') * 2)[:2] for q in s.split() if q != '/']; ln = [len(z.strip(',।!?')) + .6 for _, z in w]; c = np.concatenate([[0], np.cumsum(ln)]) / sum(ln); words += [dict(w=q.replace('_', ' '), a=round(s0 + (s1 - s0) * c[i], 3), b=round(s0 + (s1 - s0) * c[i + 1], 3), p=f'{key}{grp[i]}') for i, (q, _) in enumerate(w)]
    at = s1 + wait - (.04 / TEMPO)
END = round((en['pov'] + 1.0) * 30) / 30; v = np.zeros(int(SR * END))
for a, x in seg: i = int(a * SR); x = x[:len(v) - i]; v[i:i + len(x)] += x
f = lambda p, u=0: 0 if p == 'ridge' and u == 0 else round(st[p] - .09 + (en[p] - st[p]) * u, 3)
# shots: start, source (v = clip and the seconds used, p = 3D camera move through a still), photographer shown on screen
SH = [(0, 'p', 'statue1'), (.72, 'v', 'hook1', 1.35, 1.95), (1.02, 'v', 'hook1', 2.1, 3.9), (1.85, 'v', 'hook1', 4.15, 6.3), (2.65, 'v', 'tank', .1, 2.7), (f('tank'), 'v', 'tank', 6.1, 9.9),
      (f('brit'), 'v', 'tank', 9.9, 11.4), (f('old'), 'v', 'tank', 3.25, 5.8), (f('y1864'), 'v', 'mall', .05, 3.0), (f('cap'), 'v', 'mall', 3.0, 4.4), (f('church'), 'v', 'hook1', 2.1, 4.0), (f('y1857'), 'p', 'church'),
      (f('mall'), 'v', 'mall', 4.75, 9.4), (f('gaiety'), 'v', 'mall', 9.7, 14.25), (f('lodge'), 'p', 'lodge'), (f('part'), 'p', 'lodge2'), (f('peak'), 'p', 'temple', '@xplorer.dileep'), (f('han'), 'p', 'statue2'), (f('spec'), 'p', 'monkey1'), (f('monkey'), 'p', 'monkey2'),
      (f('sanj'), 'p', 'sanjauli', '@iamadarsh_c'), (f('night'), 'p', 'night', '@harshchahandee'), (f('night', .55), 'p', 'townhall', '@harshchahandee'), (f('carn'), 'p', 'carnival', '@anamikajhamta'), (f('snow'), 'p', 'snow1', '@aman_perhate'), (f('snow', .5), 'p', 'snow2', '@sulkh'),
      (f('fav'), 'v', 'tank', .1, 2.9), (f('fav', .36), 'v', 'hook1', 4.15, 6.4), (f('fav', .7), 'v', 'mall', 7.2, 9.4), (f('com'), 'v', 'hook1', 2.1, 3.3), (f('fol'), 'v', 'tank', 3.3, 5.9)]
shots = []
for i, s in enumerate(SH):
    q = dict(t=s[0], e=SH[i + 1][0] if i + 1 < len(SH) else END, kind=s[1], src=s[2])
    if s[1] == 'v': q.update(a=s[3], b=s[4])
    elif len(s) > 3: q['by'] = s[3]
    shots.append(q)
json.dump(dict(end=END, speed=1, st=st, en=en, words=words, shots=shots), open(sys.argv[2] + '/edit.json', 'w'), ensure_ascii=False)
with wave.open(sys.argv[2] + '/voice.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((v.clip(-1, 1) * 32767).astype('<i2').tobytes())
print('length', END); print(' '.join(f"{s['src']}:{s['t']:.2f}+{s['e'] - s['t']:.2f}" + (f"(x{(s['b'] - s['a']) / (s['e'] - s['t']):.2f})" if 'a' in s else '') for s in shots))
