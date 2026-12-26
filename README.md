# Video with code

Turns a written script into a narrated, animated map video. No camera, no editing app, no paid API.

```bash
npm install && npx playwright install chromium      # also needs ffmpeg
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
node pipeline.mjs all videos/chickens-neck          # -> videos/chickens-neck/final.mp4
```

The first run downloads the voice and speech-recognition models (about 500 MB).

## Make another video
1. Copy `videos/chickens-neck` to `videos/<name>` without its `scenes` folder. Edit `brief.json` (aspect `9:16`, `16:9` or `1:1`, voice, speed).
2. Write `script.json`. Rules for scenes are in `styles/map-reveal/SKILL.md`. A coding agent can draft it; check every fact yourself.
3. Run one step at a time: `voice`, `build`, `check` (look at `contact.png`), `final`, `pack`.
4. To fix one scene: edit it, then `node pipeline.mjs regen videos/<name> 3`. If its narration changed, run `voice videos/<name> 3` first.

**Your own voice:** put `scenes/001.mp3`, `002.mp3` and so on in the video folder (a recording or an ElevenLabs export) and run `voice`. They are used instead of the built-in voice and timed the same way.

## Layout
| Path | What it is |
|---|---|
| `core/` | animation runtime, page builder, frame renderer, final mix |
| `styles/map-reveal/` | the map style: engine, art, scene rules |
| `tools/` | voice and word timing, music, map data |
| `videos/<name>/` | one video: brief, script, captions, upload text |

## Credits
Elevation: AWS Terrain Tiles (SRTM, GMTED2010, ETOPO1 and others). Outlines: Natural Earth (public domain).
Fonts: Anton and Inter (SIL OFL 1.1). Voice: Kokoro-82M (Apache 2.0). Music is synthesised by `tools/sound.py`.
