# अटल टनल के नीचे एक और टनल: 3D reel

1080x1920, 30 fps, 69.6 s. Every model, texture and sound is made in code. Photos were used only as a modelling reference.

| File | What it holds |
|---|---|
| `lib.js` | textures, terrain, trees, cars, people, tunnel |
| `scenes.js` | the six sets and their cameras |
| `text.js` | titles, labels, captions timed to the recorded voice |
| `main.js`, `index.html` | shot order, glow, live preview |
| `render.mjs` | stills and video |
| `audio.py` | music and sound effects, mixed under the voice |

```bash
node render.mjs stills 0.4,12,60      # check pictures
node render.mjs video 4               # picture only, needs playwright and ffmpeg
ffmpeg -i voice.mp3 -ac 1 -ar 44100 voice.wav
python audio.py voice.wav mix.wav     # voice.mp3 is the recorded narration
ffmpeg -i scenes/picture.mp4 -i mix.wav -c:v libx264 -crf 18 -c:a aac out.mp4
```

`THREE_DIR` points at a local copy of three 0.187.0 when there is no internet. `OUT` changes the output folder.

## Facts used

| Fact | Source |
|---|---|
| 9.02 km, above 10,000 ft, world's longest highway tunnel above that height | PIB, World Book of Records UK |
| Escape tunnel 3.6 x 2.25 m, fireproof, under the road | PIB |
| Manali to Leh 46 km and 4 to 5 hours shorter; Lahaul was cut off about 6 months a year | PIB |
| Seri Nala fault zone 587 m; decision June 2000, opening October 2020 | PIB |
| Design traffic 3,000 cars and 1,500 trucks a day | PIB |
| 28,210 vehicles in 24 hours, December 2023 (28,210 / 86,400 s = one every 3.06 s) | Business Today |

The mountain is a model, not to scale. The jam scene and fire scene are illustrations, not records of an event.
