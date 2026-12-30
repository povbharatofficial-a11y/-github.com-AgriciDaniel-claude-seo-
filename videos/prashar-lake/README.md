# Prashar Lake 3D reel

A 52 second vertical reel, made in code (three.js). Eight shots, 1080x1920, 30 frames a second.

- `SCRIPT.md`: the script in English and Hindi, with the fact check and sources
- `index.html`: the 3D scene. Open it in a browser to play it (`?t=20` shows one moment)
- `speak.py`: Hindi voiceover (local Kokoro voice). The English lines are in `script.en.json`. Then run `tools/voice.py videos/prashar-lake` for word timings
- `sound.py`: music and sound effects, all synthesised, nothing to license
- `captions.py`: word-timed captions

## Use your own voice

Put your recordings in `scenes/001.mp3` to `008.mp3`, run `tools/voice.py`, then `sound.py`. Each recording must fit its shot:
4.4, 6.2, 8.6, 8.0, 5.2, 7.2, 6.3 and 6.1 seconds. If your words differ from the script, change `script.json` and the phrases in `captions.py` too.

## Render

    python3 .claude/skills/any-idea/scripts/render.py videos/prashar-lake --seconds 52
    ffmpeg -i video.mp4 -i sound/mix.wav -vf ass=sound/captions.ass:fontsdir=fonts -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 256k reel.mp4

The photos used as reference are not in this folder and are not used in the picture.
