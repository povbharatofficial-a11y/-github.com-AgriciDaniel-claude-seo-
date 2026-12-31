# Chillai Kalan 3D reel

71 second vertical reel (1080x1920, 30 fps) about Kashmir's 40 coldest days. Every picture is modelled and rendered in Blender (Cycles); no photo appears in it. No voiceover: music, effects and short Hindi titles are timed to the script so a voice can be recorded on top.

| Part | File |
| --- | --- |
| Boats, houseboats, ice, trees, houses, snow | `blender/kit/scenery.py` |
| People in pherans | `blender/kit/human.py` |
| The 25 shots | `blender/scenes.py` |
| Kashmir valley from real heights | `blender/mapshot.py`, `kashmir-height.png` |
| In-between frames, upscale, brightness | `blender/frames.py` |
| Hindi titles | `main.js` |
| Music and effects | `audio.py` |

## Build

1. `pip install bpy scikit-image scipy opencv-python-headless`
2. In a work folder: run `blender/assets.py`, put the MPFB add-on in Blender's user extensions and unpack the MakeHuman system assets (CC0) in `mp/data`.
3. `CK_WORK=<work> python blender/scenes.py film 720 s01` for each shot `s01`-`s25`, then `python blender/mapshot.py film 720`.
4. `python blender/frames.py <work>/fr <work>/fin <work>/mappos.json`
5. `FRAMES=<work>/fin OUT=<out> DUR=71 node render.mjs video 4`, `python audio.py bed.wav`, then join the two with ffmpeg.

## Sources

Heights: AWS Terrain Tiles, raised so the bowl is easy to read. Models, textures, skies: Poly Haven (CC0). Human base and skins: MakeHuman (CC0). Temperatures are those reported for 30 December 2026.

## Voice version

`voice.py narration.mp3 bed.wav out.wav` lays the two-host Hindi narration on the scenes and lowers the music under it. The narration recording is not in the repository.
