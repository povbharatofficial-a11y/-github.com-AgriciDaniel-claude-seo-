"""Hindi voiceover: two voices blended for a deeper storyteller, each sentence said on its own, then warmed and levelled.
Every scene is spoken as slowly as its picture allows. usage: python speak.py  ->  scenes/NNN.mp3, then tools/voice.py for word timings.
To use your own voice (for example an ElevenLabs export), put 001.mp3 ... 008.mp3 in scenes/ instead."""
import json, os, re, subprocess
from pathlib import Path
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
here = Path(__file__).resolve().parent; root = here.parents[1]; os.makedirs(here / 'scenes', exist_ok=True)
SHOTS = [4.4, 6.2, 8.6, 8.0, 5.2, 7.2, 6.3, 6.1]
tts = Kokoro(str(root / 'models/kokoro-v1.0.onnx'), str(root / 'models/voices-v1.0.bin')); voice = .6 * tts.get_voice_style('hm_omega') + .4 * tts.get_voice_style('hm_psi')
def trim(a, sr):
    n = int(.01 * sr); e = np.array([np.sqrt((a[i:i + n] ** 2).mean()) for i in range(0, len(a) - n, n)]); i = np.where(e > .005)[0]; a = a[max(0, i[0] - 5) * n:(i[-1] + 9) * n].copy(); f = int(.012 * sr); a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f); return a
def say(text, speed):
    out = []
    for s in re.findall(r'[^।?]+[।?]', text):
        ph = ' '.join(tts.tokenizer.phonemize(c.strip(' ,।?'), 'hi').strip().replace('r.', 'ɽ') + (',' if c.endswith(',') else '?' if c.endswith('?') else '.') for c in re.findall(r'[^,।?]+[,।?]', s)); a, sr = tts.create(ph, voice=voice, speed=speed, is_phonemes=True); out += [trim(a, sr), np.zeros(int(.17 * sr))]
    return np.concatenate(out[:-1]), sr
WARM = 'highpass=f=65,equalizer=f=150:t=q:w=1:g=3,equalizer=f=420:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.2:g=2.5,equalizer=f=7500:t=q:w=1.5:g=-2,acompressor=threshold=0.09:ratio=3:attack=8:release=140:makeup=2,aecho=0.9:0.5:23|41:0.10|0.06,alimiter=limit=0.9'
for i, s in enumerate(json.loads((here / 'script.json').read_text())['scenes'], 1):
    for speed in (1.08, 1.12, 1.16, 1.2, 1.24, 1.28, 1.32):
        a, sr = say(s['narration'], speed)
        if len(a) / sr <= SHOTS[i - 1] - .3: break
    w = here / f'scenes/{i:03}.src.wav'; sf.write(w, a, sr); subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', w, '-af', WARM, '-ar', '48000', '-b:a', '192k', here / f'scenes/{i:03}.mp3'], check=True); w.unlink(); print(i, 'speed', speed, round(len(a) / sr, 2), 'of', SHOTS[i - 1], flush=True)
