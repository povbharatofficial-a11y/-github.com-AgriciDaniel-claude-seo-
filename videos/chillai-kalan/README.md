# Chillai Kalan 3D reel

59 second vertical reel (1080x1920, 30 fps) about Kashmir's 40 coldest days. Every picture is modelled and rendered in Blender (Cycles); no photo appears in it. One Hindi narrator with a short wait at each change of sentence, captions lit word by word, and soft zoom and drift transitions. The shots are rendered as a 71 second take and re-timed to the voice, and the whole plan plays 1.2 times faster at natural pitch.

| Part | File |
| --- | --- |
| Boats, houseboats, ice, trees, houses, snow | `blender/kit/scenery.py` |
| People in pherans | `blender/kit/human.py` |
| The 25 shots | `blender/scenes.py` |
| Kashmir valley from real heights | `blender/mapshot.py`, `kashmir-height.png` |
| In-between frames, upscale, brightness | `blender/frames.py` |
| Second host moved to the first host's voice | `onevoice.py` |
| Voice with timed waits, cut list, word timings | `cut.py` |
| Re-timed shots and transitions | `fast.py` |
| Hindi titles and captions | `main.js` |
| Music and effects | `audio.py` |

## Build

1. `pip install bpy scikit-image scipy opencv-python-headless`
2. In a work folder: run `blender/assets.py`, put the MPFB add-on in Blender's user extensions and unpack the MakeHuman system assets (CC0) in `mp/data`.
3. `CK_WORK=<work> python blender/scenes.py film 720 s01` for each shot `s01`-`s25`, then `python blender/mapshot.py film 720`.
4. `python blender/frames.py <work>/fr <work>/fin <work>/mappos.json`
5. `python onevoice.py narration.wav <work>/fast`, `python cut.py <work>/fast/one.wav <work>/fast 1.2` (the narration recording is not in the repository), then `python audio.py <work>/fast mix.wav`
6. `python fast.py <work>/fin <work>/fast <work>/ff`
7. `FRAMES=<work>/ff OUT=<out> DUR=58.9333 node render.mjs video 4`, then join picture and `mix.wav` with ffmpeg

## Sources

Heights: AWS Terrain Tiles, raised so the bowl is easy to read. Models, textures, skies: Poly Haven (CC0). Human base and skins: MakeHuman (CC0). Temperatures are those reported for 30 December 2026.
