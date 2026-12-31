"""Joins the spoken lines into one track and works out when every line and word is said.
usage: python fit.py FOLDER_WITH_LINES  ->  sound/voice.wav, cues.json   (pick another take with PICK)
Own voice instead: record along with script-elevenlabs.md; the picture is already cut to those times."""
import json, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
from lines import LINES
here = Path(__file__).resolve().parent; SR = 48000; PICK = json.loads((here / 'pick.json').read_text()) if (here / 'pick.json').exists() else {}
TEMPO = {'1': 1.27}; GAP = {'1a': .10, '1b': .14, '1c': .34, '2a': .16, '2b': .20, '2c': .36, '3a': .34, '3b': .40, '4a': .22, '4b': .42, '5a': .30, '5b': .18, '5c': .46, '6a': .50, '6b': .50, '7a': .20, '7b': .42, '8a': .26, '8b': .40, '8c': 1.3}
WARM = 'highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=350:t=q:w=1.2:g=-1.5,equalizer=f=3500:t=q:w=1:g=2.5,acompressor=threshold=0.10:ratio=3.5:attack=4:release=110:makeup=2.6,alimiter=limit=0.72:attack=3:release=60:level=disabled'
def quiet(a, s): h = int(.01 * s); e = np.array([np.sqrt((a[i:i + h] ** 2).mean()) for i in range(0, len(a) - h, h)]); return e < .035 * e.max(), h
def runs(q):
    k = 0
    while k < len(q):
        j = k
        while j < len(q) and q[j]: j += 1
        if j > k: yield k, j
        k = max(j, k + 1)
def tidy(a, s):
    q, h = quiet(a, s); i = np.where(~q)[0]; a = a[max(0, i[0] - 6) * h:(i[-1] + 8) * h].copy(); f = int(.012 * s); a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f); q, h = quiet(a, s); keep = np.ones(len(a), bool)
    for k, j in runs(q):
        if k and j < len(q) and j - k > 20: keep[(k + 10) * h:(j - 10) * h] = False
    b = a[keep]; return b * (.13 / np.sqrt((b[np.abs(b) > .02] ** 2).mean()))
syl = lambda w: max(1, sum(1 for i, c in enumerate(w) if ('क' <= c <= 'ह' and not (i + 1 < len(w) and w[i + 1] == '्')) or 'अ' <= c <= 'औ'))
cue, words, track, at = {}, [], [np.zeros(int(.04 * SR))], .04
for k, text in LINES.items():
    a, s = sf.read(f'{sys.argv[1]}/{k}-agastya-{PICK.get(k, 1)}.wav'); sf.write(here / 'sound/a.wav', tidy(a, s), s); subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', here / 'sound/a.wav', '-af', f'rubberband=tempo={TEMPO.get(k[0], 1.19)}:pitchq=quality:formant=preserved,{WARM}', '-ar', str(SR), '-ac', '1', here / 'sound/b.wav'], check=True); a, s = sf.read(here / 'sound/b.wav'); d = len(a) / s
    q, h = quiet(a, s); P = [(i * .01, j * .01) for i, j in runs(q) if j - i >= 6]; ch = [c.split() for c in text.replace(',', ',|').replace('। ', '।| ').split('|')]; tot = sum(syl(w) for c in ch for w in c); t = 0; edge = [(0, None)]
    for c in ch[:-1]: t += d * sum(map(syl, c)) / tot; c1 = [p for p in P if p[0] > edge[-1][0] + .15 and abs((p[0] + p[1]) / 2 - t) < .7]; p = max(c1, key=lambda p: (p[1] - p[0]) - .25 * abs((p[0] + p[1]) / 2 - t)) if c1 else (t, t); edge.append((p[1], p[0])); t = p[1]
    edge.append((None, d))
    for i, c in enumerate(ch):
        b, e = edge[i][0], edge[i + 1][1]; z = sum(map(syl, c)); u = b
        for w in c: x = (e - b) * syl(w) / z; words.append(dict(line=k, word=w, start=round(at + u, 3), end=round(at + u + x, 3))); u += x
    cue[k] = [round(at, 3), round(at + d, 3)]; track += [a, np.zeros(int(GAP[k] * SR))]; at += d + int(GAP[k] * SR) / SR
v = np.concatenate(track); sf.write(here / 'sound/voice.wav', v, SR); D = round(np.ceil(len(v) / SR * 30) / 30, 3); (here / 'cues.json').write_text(json.dumps(dict(duration=D, lines=cue, words=words), ensure_ascii=False)); print(D, cue)
for f in 'ab': (here / f'sound/{f}.wav').unlink()
