# Christ Church, Shimla: 3D reel (57 s, 1080x1920)

Everything is modelled in code with three.js; the photos were only used as reference.

- `kit.js` church, people and props, `scenes.js` the shots, `text.js` titles and word-timed captions, `audio.py` music and effects
- Stills: `node render.mjs stills 1,5,9`; picture: `node render.mjs video 4` (set `OUT`, `THREE_DIR`)
- Sound: `python audio.py voice.wav mix.wav` (44.1 kHz mono voice; `voice.mp3` is the narration)

Sources: E. J. Buck, *Simla Past and Present* (1904); J. Bateman, *Life of Daniel Wilson*. The gown and riding-dress story is told as tradition. Faces, clothes and the Taj Mahal scaffolding are illustrative.

## Version 2: realistic (`real.html`, `real.js`)

AI-generated clips (church shots guided by reference photos) cut to the same voice, captions and sound. The clips are not in the repository.

- `frames.sh` turns each shot into 60 fps frames in one folder per shot, plus `counts.json` (`{"shot": frame count}`)
- `opening.py` joins the flight over Shimla and the fly-in into one speed-ramped opening
- Picture: `DUR=58.4 FRAMES=<frames folder> PAGE=real.html OUT=<out> node render.mjs video 4`
- Sound: EQ and compress the voice, `python audio.py voice-clear.wav mix-clear.wav clear`, then `python lead.py mix-clear.wav mix-v3.wav`
- The people are fictional and the pictures are AI-generated

### HD version
- `hd.py` sharpens each clip, `hdframes.sh` turns the result into 60 fps shots, then `opening.py <hd> <frames>`
- The reel now has two seconds of flight before the voice: render with `DUR=59.4`
- New voice: `retime.py` trims pauses, lifts the tempo a little and writes `timing.js`, which moves captions, cuts and sounds to the new words
- Sound: `python audio.py voice-raju-clear.wav mix-raju.wav clear timing.js`, then `lead.py`; render with `DUR` set to the length of the result
