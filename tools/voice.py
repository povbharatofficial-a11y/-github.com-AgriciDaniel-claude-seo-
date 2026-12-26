"""script.json -> scenes/NNN.wav + NNN.words.json (free, local).
usage: python tools/voice.py videos/<name> [--only 3]
Uses Kokoro for speech. If scenes/NNN.mp3 exists (your own recording or an ElevenLabs export), it is used instead."""
import argparse, difflib, json, re, subprocess, urllib.request
from pathlib import Path
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"
REL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
SR = 24000
ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--only", type=int)
args = ap.parse_args()
video = Path(args.video); scenes = video / "scenes"; scenes.mkdir(exist_ok=True)
brief = json.loads((video / "brief.json").read_text()); script = json.loads((video / "script.json").read_text())
norm = lambda s: re.sub(r"[^\w]", "", s.lower())

def kokoro():
    from kokoro_onnx import Kokoro
    MODELS.mkdir(exist_ok=True)
    for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        if not (MODELS / f).exists(): urllib.request.urlretrieve(REL + f, MODELS / f)
    return Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))

def align(text, heard, total):
    """Give every script word a time: matched words take the heard time, the rest are spread between neighbours."""
    want = text.split(); times = [None] * len(want)
    sm = difflib.SequenceMatcher(None, [norm(w) for w in want], [norm(h[0]) for h in heard], autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if j2 == j1: continue
        if tag == "equal":
            for i, j in zip(range(i1, i2), range(j1, j2)): times[i] = heard[j][1:]
        elif tag == "replace":
            a, b = heard[j1][1], heard[j2 - 1][2]; n = [max(1, len(norm(w))) for w in want[i1:i2]]; c = np.cumsum([0] + n) / sum(n)
            for k, i in enumerate(range(i1, i2)): times[i] = (a + (b - a) * c[k], a + (b - a) * c[k + 1])
    for i, t in enumerate(times):
        if t is None:
            a = times[i - 1][1] if i else 0.0; nxt = next((x for x in times[i + 1:] if x), None); b = nxt[0] if nxt else total
            times[i] = (a, max(a, min(b, a + 0.3)))
    return [dict(word=w, start=round(float(t[0]), 3), end=round(float(t[1]), 3)) for w, t in zip(want, times)], sm.ratio()

from faster_whisper import WhisperModel
ears = WhisperModel("base.en" if brief.get("language", "en") == "en" else "small", device="cpu", compute_type="int8")
tts = None
for i, s in enumerate(script["scenes"], 1):
    if args.only and i != args.only: continue
    wav, own = scenes / f"{i:03}.wav", scenes / f"{i:03}.mp3"
    if own.exists():
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", own, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        a = np.frombuffer(raw, np.float32)
    else:
        tts = tts or kokoro()
        a, _ = tts.create(s.get("say", s["narration"]), voice=brief["voice"], speed=brief.get("speed", 1.0), lang="en-gb" if brief["voice"][0] == "b" else "en-us")
    sf.write(wav, a, SR)
    total = len(a) / SR
    a16 = np.interp(np.arange(0, total, 1 / 16000), np.arange(len(a)) / SR, a).astype(np.float32)
    segs, _ = ears.transcribe(a16, word_timestamps=True, language=brief.get("language", "en"), condition_on_previous_text=False)
    heard = [(w.word, w.start, w.end) for g in segs for w in g.words]
    words, score = align(s["narration"], heard, total)
    (scenes / f"{i:03}.words.json").write_text(json.dumps(words))
    print(f"{i:03} {total:5.2f}s match {score:.2f}  heard: {''.join(h[0] for h in heard).strip()}")
