# Christ Church, Shimla: 3D reel (57 s, 1080x1920)

Everything is modelled in code with three.js; the photos were only used as reference.

- `kit.js` church, people and props, `scenes.js` the shots, `text.js` titles and word-timed captions, `audio.py` music and effects
- Stills: `node render.mjs stills 1,5,9`; picture: `node render.mjs video 4` (set `OUT`, `THREE_DIR`)
- Sound: `python audio.py voice.wav mix.wav` (44.1 kHz mono voice; `voice.mp3` is the narration)

Sources: E. J. Buck, *Simla Past and Present* (1904); J. Bateman, *Life of Daniel Wilson*. The gown and riding-dress story is told as tradition. Faces, clothes and the Taj Mahal scaffolding are illustrative.

## Version 2: realistic (`real.html`, `real.js`)

AI-generated clips (church shots guided by reference photos) cut to the same voice, captions and sound. The clips are not in the repository.

- `frames.sh` turns each shot into 60 fps frames in one folder per shot, plus `counts.json` (`{"shot": frame count}`)
- Picture: `FRAMES=<frames folder> PAGE=real.html OUT=<out> node render.mjs video 4`; then join with `mix.wav`
- The people are fictional; the reel carries an "AI चित्रण" label
