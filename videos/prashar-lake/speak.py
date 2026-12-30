"""Hindi voiceover, quick and tight (long pauses are cut down).
usage: python speak.py   ->  scenes/NNN.mp3, then run tools/voice.py for word timings.
To use your own voice, put your recordings in scenes/001.mp3 ... 008.mp3 instead."""
import json, os, subprocess
from pathlib import Path
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
here = Path(__file__).resolve().parent; root = here.parents[1]; os.makedirs(here / 'scenes', exist_ok=True); brief = json.loads((here / 'brief.json').read_text())
tts = Kokoro(str(root / 'models/kokoro-v1.0.onnx'), str(root / 'models/voices-v1.0.bin'))
def tighten(a, sr, keep=.2):
    """No pause longer than `keep` seconds, no silence at the ends."""
    n = int(.01 * sr); e = np.array([np.sqrt((a[i:i + n] ** 2).mean()) for i in range(0, len(a) - n, n)]); loud = e > .006; idx = np.where(loud)[0]; out = []; k = int(keep / .01); quiet = 0
    for j in range(max(0, idx[0] - 9), min(len(e), idx[-1] + 12)): quiet = 0 if loud[j] else quiet + 1; out += [a[j * n:(j + 1) * n]] if quiet <= k else []
    return np.concatenate(out)
for i, s in enumerate(json.loads((here / 'script.json').read_text())['scenes'], 1):
    ph = ''
    for c in s['narration'].replace('।', '.').replace('?', '?|').replace('.', '.|').replace(',', ',|').split('|'):
        if c.strip(): ph += tts.tokenizer.phonemize(c.strip(' ,.?'), 'hi').strip().replace('r.', 'ɽ') + c.strip()[-1] + ' '
    a, sr = tts.create(ph.strip(), voice=brief['voice'], speed=brief['speed'], is_phonemes=True); a = tighten(a, sr)
    w = here / f'scenes/{i:03}.src.wav'; sf.write(w, a, sr); subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', w, '-b:a', '192k', here / f'scenes/{i:03}.mp3'], check=True); w.unlink()
    print(i, round(len(a) / sr, 2), ph, set(ph) - set(tts.tokenizer.vocab))
