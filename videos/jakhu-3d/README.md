# Jakhu temple in 3D

A 13 second animated scene: the Hanuman statue sculpted in code, a deodar forest, the temple grounds and the hills.

```bash
pip install numpy scikit-image
python sculpt.py 1.05   # statue.bin, statue.json
python make.py          # index.html, open it in a browser
python ../../.claude/skills/any-idea/scripts/render.py . --seconds 13.0667   # video.mp4, needs ffmpeg
```

Edit `scene.src.html` for the scene, `sculpt.py` for the statue. `viewer.html` shows the statue alone (serve the folder first).

Uses three.js (MIT) and the fonts Marcellus and Noto Sans Devanagari (SIL OFL 1.1).
