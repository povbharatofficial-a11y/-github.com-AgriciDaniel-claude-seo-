"""Voiceover with the Hindi names spelled out in phonetics, so they are said properly.
usage: python speak.py   ->  scenes/NNN.mp3, then run tools/voice.py for word timings.
To use your own voice, put your recordings in scenes/001.mp3 ... 008.mp3 instead."""
import json, os, subprocess, sys
from pathlib import Path
import soundfile as sf
from kokoro_onnx import Kokoro
here = Path(__file__).resolve().parent; root = here.parents[1]; os.makedirs(here / 'scenes', exist_ok=True)
tts = Kokoro(str(root / 'models/kokoro-v1.0.onnx'), str(root / 'models/voices-v1.0.bin'))
NAMES = {'Prashar': 'pɹəˈɑːʃə', 'Parashar': 'pəɹˈɑːʃə', 'Mandi': 'mˈʌndi', 'Himachal': 'hɪmˈɑːtʃəl', 'Pradesh': 'pɹədˈeɪʃ', 'Ved': 'vˈeɪd', 'Vyas': 'viˈɑːs', 'Ban': 'bˈɑːn', 'Sen': 'sˈeɪn', 'deodar': 'dˈiːədˌɑː'}
import re
for i, s in enumerate(json.loads((here / 'script.json').read_text())['scenes'], 1):
    out, parts = '', re.split('(' + '|'.join(rf'\b{n}\b' for n in NAMES) + ')', s['narration'])
    for p in parts:
        if p in NAMES: out += NAMES[p]
        elif p.strip(): out += (' ' if p[0] == ' ' else '') + tts.tokenizer.phonemize(p, 'en-gb').strip() + (' ' if p[-1] == ' ' else '')
        else: out += p
    a, sr = tts.create(out, voice='bm_george', speed=1.0, is_phonemes=True)
    w = here / f'scenes/{i:03}.src.wav'; sf.write(w, a, sr)
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', w, '-b:a', '192k', here / f'scenes/{i:03}.mp3'], check=True); w.unlink()
    print(i, round(len(a) / sr, 2), out)
