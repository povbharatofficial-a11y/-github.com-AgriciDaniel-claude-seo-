"""Plans the reel: the spoken lines, faster than recorded (the opening fastest, with no gap), a wait at every new topic, and word timings for the captions.
usage: python cut.py narration.mp3 work_dir  ->  work_dir/voice.wav, edit.json"""
import json, subprocess, sys, wave, numpy as np
SR = 44100; A, B = 1.34, 1.18
# name, start and end in the recording, wait after it, words (_ joins words lit together; / starts a new caption; shown=spoken)
P = [('kailash', .03, 1.05, .03, 'किन्नर कैलाश!'), ('cutroad', 6.22, 7.82, .03, 'पहाड़ काटकर / निकली सड़क!'), ('hlake', 39.08, 40.01, .02, 'झील के बीच,'), ('hkr', 40.17, 41.17, .03, 'कृष्ण जी / का मंदिर!'), ('hveil', 35.79, 37.01, .03, 'चेहरे पूरे / ढके हुए!'), ('hwed', 34.48, 35.52, .04, 'दूल्हा और दुल्हन!'), ('name', 8.16, 9.33, .30, 'ये है किन्नौर!'),
     ('road', 9.51, 11.46, .16, 'ये है / हिंदुस्तान तिब्बत / रोड।'), ('rock', 11.86, 13.22, .02, 'कहीं सिर के / ऊपर चट्टान,'), ('drop', 13.22, 14.37, .25, 'कहीं सीधी खाई!'), ('roghi', 14.72, 16.02, .12, 'और रोघी का / ये किनारा,'), ('dare', 16.27, 17.63, .65, 'नीचे झाँकने की / हिम्मत है?'),
     ('peo', 18.16, 19.18, .12, 'ये रिकांग पिओ,'), ('hq', 19.49, 20.59, .30, 'किन्नौर का / मुख्यालय।'), ('bud', 21.02, 22.02, .08, 'हिंदू और बौद्ध,'), ('sath', 22.20, 22.90, .25, 'साथ साथ।'), ('pas', 23.23, 23.91, .08, 'और पास में,'), ('chand', 24.14, 25.31, .65, 'माँ चंडिका / का मंदिर।'),
     ('kalpa', 25.74, 26.88, .22, 'फिर आता है / कल्पा!'), ('peaks', 27.23, 29.05, .12, 'सामने किन्नर / कैलाश की / चोटियाँ,'), ('feet', 1.05, 3.10, 0, 'करीब 16,000=सोलह_हज़ार / फीट पर,'), ('ling', 3.10, 4.96, .60, 'कुदरत का / बनाया शिवलिंग!'), ('white', 29.31, 30.98, .65, 'और सर्दियों में, / सब सफेद!'),
     ('raul', 31.33, 32.67, .25, 'यहीं मनता है / रौलाने।'), ('two', 33.01, 34.16, .10, 'दो पुरुष / बनते हैं,'), ('wed', 34.48, 35.52, .12, 'दूल्हा और दुल्हन,'), ('veil', 35.79, 37.01, .65, 'चेहरे पूरे / ढके हुए!'),
     ('yulla', 37.43, 38.72, .22, 'अब चलो / युल्ला कांडा।'), ('lake', 39.08, 40.01, .08, 'झील के बीच,'), ('krish', 40.17, 41.17, .28, 'कृष्ण जी / का मंदिर!'), ('high', 41.55, 44.45, .65, 'इसे दुनिया का / सबसे ऊँचा / कृष्ण मंदिर / माना जाता है।'),
     ('chit', 44.86, 45.91, .18, 'और फिर छितकुल!'), ('last', 46.22, 49.10, .30, 'बस्पा नदी के / किनारे, इस / घाटी का आखिरी / गाँव।'), ('night', 49.53, 50.14, .08, 'रात में,'), ('stars', 50.32, 51.35, .60, 'तारे जैसे / हाथ में!'),
     ('ask', 51.73, 53.09, .18, 'किन्नौर में पहले / कहाँ जाओगे?'), ('com', 53.37, 53.97, .08, 'कमेंट करो,'), ('fol', 54.14, 54.93, 0, 'और फॉलो करो,'), ('pov', 54.93, 56.12, 0, 'POV=पीओवी भारत!')]
CLEAR = 'highpass=f=75,equalizer=f=300:t=q:w=1.1:g=-1.5,equalizer=f=3400:t=q:w=1.1:g=2.5,deesser=i=0.25,acompressor=threshold=0.1:ratio=3:attack=6:release=120:makeup=2.2,alimiter=limit=0.89'
def ff(a, b, k): return np.frombuffer(subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', sys.argv[1], '-af', f'atrim={a}:{b},asetpts=PTS-STARTPTS,rubberband=tempo={k}:formant=preserved:transients=crisp,{CLEAR}', '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).copy()
# SNAP: these lines stay a whole number of frames away from the place their pictures were drawn for
at = .06; SNAP = dict(road=7.152, white=23.936); st, en, words, seg = {}, {}, [], []; i = 0
while i < len(P):   # lines that run on in the recording are cut out as one piece
    j = i
    while j + 1 < len(P) and P[j + 1][1] == P[j][2]: j += 1
    k = A if i < 7 else B; a, b = P[i][1], P[j][2]; a0 = max(0, a - .04); q = SNAP.get(P[i][0]); at += 0 if q is None else (-((at + (a - a0) / k - q) * 30) % 1) / 30; x = ff(a0, b + .07, k); n = int(.012 * SR); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n); loud = x[np.abs(x) > .03]; x *= np.clip(.17 / np.sqrt((loud ** 2).mean()), .75, 1.35); seg.append((at, x)); t0 = at + (a - a0) / k
    for key, c, d, _, s in P[i:j + 1]:
        s0, s1 = t0 + (c - a) / k, t0 + (d - a) / k; st[key], en[key] = round(s0, 3), round(s1, 3)
        grp = [g for g, h in enumerate(s.split(' / ')) for _ in h.split()]; w = [(q.split('=') * 2)[:2] for q in s.split() if q != '/']; ln = [len(z.strip(',।!?')) + .6 for _, z in w]; cu = np.concatenate([[0], np.cumsum(ln)]) / sum(ln); words += [dict(w=q.replace('_', ' '), a=round(s0 + (s1 - s0) * cu[m], 3), b=round(s0 + (s1 - s0) * cu[m + 1], 3), p=f'{key}{grp[m]}') for m, (q, _) in enumerate(w)]
    at = t0 + (b - a) / k + P[j][3]; i = j + 1
END = round((en['pov'] + .9) * 30) / 30; v = np.zeros(int(SR * END))
for a, x in seg: i = int(a * SR); x = x[:len(v) - i]; v[i:i + len(x)] += x
json.dump(dict(end=END, speed=1, tempo=1.15, st=st, en=en, words=words), open(sys.argv[2] + '/edit.json', 'w'), ensure_ascii=False)
with wave.open(sys.argv[2] + '/voice.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((v.clip(-1, 1) * 32767).astype('<i2').tobytes())
print('length', END, 'peak', np.abs(v).max().round(3)); print(' '.join(f'{k}:{st[k]:.2f}-{en[k]:.2f}' for k in st))
