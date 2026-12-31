"""Hindi voiceover with Veena (maya-research, open, Apache-2.0), voice "agastya".
  python speak.py make OUT SEED     every line -> OUT/<id>-SEED.wav   (needs llama-cpp-python, snac, torch and the Veena GGUF as $VEENA, one male take of line 2b as $REF)
  python speak.py fit OUT           joins the picked takes -> scenes/00N.wav and scenes/00N.words.json
To use your own voice (for example an ElevenLabs export), put 001.wav ... 007.wav in scenes/ instead."""
import json, os, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
here = Path(__file__).resolve().parent; SPEED = 1.2; SHOTS = [x / SPEED for x in (5.3, 6.6, 9.4, 10.6, 6.2, 7.0, 7.4)]; LEAD = [.03, .10, .42, .10, .10, .10, .10]; SR = 48000; GAPS = [.10, .22, .18, .25, 0, 0, .40]
LINES = {'1a': 'गुरेज़ घाटी में एवलांच!', '1b': 'पूरा गाँव बर्फ़ की चपेट में।', '1c': 'हेलीकॉप्टर भी नहीं पहुँचा!', '2a': 'ये है तुलैल इलाके का जीजी शेख गाँव।', '2b': 'भारी बर्फ़बारी से, करीब एक हफ़्ते से दुनिया से कटा हुआ।', '3a': 'अधिकारियों के मुताबिक, अट्ठाईस शव मिले हैं।', '3b': 'पंद्रह घायल, और दर्जनों लापता।', '3c': 'मुख्यमंत्री को आशंका है, संख्या साठ के करीब हो सकती है।', '4a': 'बचाव आसान नहीं है।', '4b': 'रास्ते बंद हैं, और मौसम ख़राब।', '4c': 'चिनूक हेलीकॉप्टर भी पास नहीं जा सके, क्योंकि उनकी तेज़ हवा से, दूसरा एवलांच आ सकता है।', '5a': 'फिर भी, स्थानीय लोग, पुलिस और बी आर ओ मिलकर, घायलों को निकालने में जुटे हैं।', '6a': 'इससे पहले, छब्बीस से उनतीस दिसंबर के बीच भी, गुरेज़ में एवलांच से ग्यारह लोगों की जान गई थी।', '7a': 'पहाड़ों में हैं, तो एवलांच की चेतावनी को हल्के में मत लीजिए।', '7b': 'गुरेज़ के लोगों के लिए, एक दुआ।'}
PICK = {'1a': 2, '1b': 3, '1c': 3, '3a': 3, '3b': 2, '6a': 3, '7a': 2}   # line -> seed; anything not listed uses seed 1

def make(out, seed):
    # Veena drifts between a male and a female voice from line to line, so every line is spoken as the continuation of one male recording (REF)
    import librosa, torch; from llama_cpp import Llama, LogitsProcessorList; from snac import SNAC
    L = Llama(os.environ['VEENA'], n_ctx=2048, n_threads=4, verbose=False); D = SNAC.from_pretrained('hubertsiuzdak/snac_24khz').eval(); a, _ = sf.read(os.environ['REF']); e = np.array([np.abs(a[i:i + 240]).max() for i in range(0, len(a) - 240, 240)]); a = a[:(np.where(e > .04 * e.max())[0][-1] + 6) * 240]; a = a[:len(a) // 2048 * 2048].astype('f4')
    with torch.inference_mode(): A, B, C = [z[0].tolist() for z in D.encode(torch.from_numpy(a)[None, None])]
    R = [128266 + v + 4096 * j for i in range(len(A)) for j, v in enumerate((A[i], B[2 * i], C[4 * i], C[4 * i + 1], B[2 * i + 1], C[4 * i + 2], C[4 * i + 3]))]
    for k, x in LINES.items():
        head = [128259] + L.tokenize(f"<spk_agastya> {LINES['2b']} {x}".encode(), add_bos=False, special=True) + [128260, 128261, 128257] + R; need = len(head) + int(len(x) * .045 * 84); o = []; L.set_seed(seed)
        def hold(ids, sc):
            if len(ids) < need: sc[[128258, 128262]] = -1e9
            return sc
        for t in L.generate(head, temp=.4, top_p=.9, top_k=0, repeat_penalty=1.05, reset=True, logits_processor=LogitsProcessorList([hold])):
            if t in (128258, 128262) or len(o) > 900: break
            if 128266 <= t < 128266 + 7 * 4096: o.append(t)
        q = R + o[:len(o) // 7 * 7]; A, B, C = [], [], []
        for i in range(0, len(q), 7): z = [max(0, min(4095, q[i + j] - 128266 - 4096 * j)) for j in range(7)]; A.append(z[0]); B += [z[1], z[4]]; C += [z[2], z[3], z[5], z[6]]
        with torch.inference_mode(): w = D.decode([torch.tensor(z)[None] for z in (A, B, C)]).squeeze().numpy()[len(R) // 7 * 2048:]
        f0, v, _ = librosa.pyin(w, fmin=60, fmax=400, sr=24000); print(k, 'pitch', round(float(np.median(f0[v]))), 'Hz (male is about 90-150)'); sf.write(f'{out}/{k}-agastya-{seed}.wav', w, 24000)

def quiet(a, s):
    h = int(.01 * s); e = np.array([np.sqrt((a[i:i + h] ** 2).mean()) for i in range(0, len(a) - h, h)]); return e < .035 * e.max(), h
def tidy(a, s):
    # cut the silence at both ends, level the line, shorten long breaths to .2 s
    q, h = quiet(a, s); i = np.where(~q)[0]; a = a[max(0, i[0] - 10) * h:(i[-1] + 8) * h].copy(); f = int(.015 * s); a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f); q, h = quiet(a, s); keep = np.ones(len(a), bool); k = 0
    while k < len(q):
        j = k
        while j < len(q) and q[j]: j += 1
        if k and j < len(q) and j - k > 20: keep[(k + 10) * h:(j - 10) * h] = False
        k = max(j, k + 1)
    b = a[keep]; loud = b[np.abs(b) > .02]; return b * (.13 / np.sqrt((loud ** 2).mean()))
WARM = 'highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=350:t=q:w=1.2:g=-1.5,equalizer=f=3500:t=q:w=1:g=2.5,acompressor=threshold=0.10:ratio=3.5:attack=4:release=110:makeup=2.6,alimiter=limit=0.72:attack=3:release=60:level=disabled'
def fit(out):
    for n in range(1, 8):
        GAP = GAPS[n - 1]
        parts, marks, at = [], [], 0.
        for k in [k for k in LINES if k[0] == str(n)]:
            a, s = sf.read(f'{out}/{k}-agastya-{PICK.get(k, 1)}.wav'); a = tidy(a, s); marks.append((k, at, at + len(a) / s)); parts += [a, np.zeros(int(GAP * s))]; at += len(a) / s + GAP
        a = np.concatenate(parts[:-1]); T = len(a) / s; tempo = max(1.18, T / (SHOTS[n - 1] - LEAD[n - 1] - .08)); src = here / f'scenes/{n:03}.src.wav'; dst = here / f'scenes/{n:03}.wav'; sf.write(src, a, s)
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-af', f'rubberband=tempo={tempo:.4f}:pitchq=quality:formant=preserved,{WARM}', '-ar', str(SR), '-ac', '1', dst], check=True); src.unlink()
        # word times: share each line out by syllables, then snap the commas to the real pauses
        a, s = sf.read(dst); q, h = quiet(a, s); W = []; P = []; k = 0
        while k < len(q):
            j = k
            while j < len(q) and q[j]: j += 1
            if j - k >= 6: P.append((k * .01, j * .01))
            k = max(j, k + 1)
        syl = lambda w: max(1, sum(1 for i, c in enumerate(w) if ('क' <= c <= 'ह' and not (i + 1 < len(w) and w[i + 1] == '्')) or 'अ' <= c <= 'औ'))
        for k, x, y in marks:
            x, y = x / tempo, y / tempo; ch = [c.split() for c in LINES[k].replace(',', ',|').split('|')]; tot = sum(syl(w) for c in ch for w in c); t = x; edge = [(x, None)]
            for c in ch[:-1]: t += (y - x) * sum(map(syl, c)) / tot; c1 = [p for p in P if p[0] > edge[-1][0] + .15 and abs((p[0] + p[1]) / 2 - t) < .7]; p = max(c1, key=lambda p: (p[1] - p[0]) - .25 * abs((p[0] + p[1]) / 2 - t)) if c1 else (t, t); edge.append((p[1], p[0])); t = p[1]
            edge.append((None, y))
            for i, c in enumerate(ch):
                b, e = edge[i][0], edge[i + 1][1]; z = sum(map(syl, c)); u = b
                for w in c: d = (e - b) * syl(w) / z; W.append(dict(word=w, start=round(u, 3), end=round(u + d, 3))); u += d
        (here / f'scenes/{n:03}.words.json').write_text(json.dumps(W, ensure_ascii=False)); print(n, 'tempo', round(tempo, 3), 'length', round(len(a) / s, 2), [(w['word'], w['start']) for w in W if w['word'][-1] in ',।'])
if __name__ == '__main__': make(sys.argv[2], int(sys.argv[3])) if sys.argv[1] == 'make' else fit(sys.argv[2])
