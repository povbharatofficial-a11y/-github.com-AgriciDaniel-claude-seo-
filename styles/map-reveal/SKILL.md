# Map Reveal: how to write a scene

Every scene is one continuous relief map with a moving camera. A scene is data in `script.json`, not code:

```json
{ "chapter": "The danger", "narration": "...", "say": "optional respelling for the voice",
  "props": { "camera": [], "layers": [], "headline": {}, "kicker": {}, "stat": {}, "note": "", "flash": [], "shake": [] } }
```

**Times.** Any `at` / `end` is seconds, or a word copied from that scene's narration: `"Cut"`, `"Cut-0.2"` (0.2 s before), `"again#5"` (search after 5 s). A word that is not in the narration fails `check`.

**Places.** A name from `PLACES` in `engine.js`, or `[lon, lat]`. Never guess coordinates; look them up.

**camera.** `[{ at, place, span, dur }]`. `span` is degrees of longitude across the short side of the frame: 30 is all of India, 5 a region, 1 a district. The first key is the opening frame. Always move at least once.

**layers** (all take `at`, `end`, `color`):

| type | fields | draws |
|---|---|---|
| `area` | `geo`, `dur` | glowing filled region |
| `border` | `geo`, `dur` | outline that draws itself |
| `ring` | `place`, `r` | pulsing target |
| `label` | `place`, `text`, `size`, `dx`, `dy`, `dot` | outlined label |
| `measure` | `from`, `to`, `text` | ruler between two points |
| `cut` | `place`, `r` | red slash |
| `route` | `stops`, `dur`, `style`, `cutAt` | travelling route; goes dead at `cutAt` |

`geo` is a key of `assets/geo.json`: Nepal, Bhutan, Bangladesh, Northeast. Add more in `tools/make-geo.mjs`.
Relief covers longitude 58-106, latitude -2 to 46, sharpest around the corridor. Add regions in `tools/make-relief.py`.

**headline.** `{ text, at, end, size }` or a list. `*stars*` are yellow, `|` breaks the line. 2 to 5 words. One on screen at a time, and end it before a `stat` that sits in the same spot (`y: 0.13`).

## Rules
- First frame must already show the subject. Something new happens every 2 to 3 seconds.
- Keep one colour per subject across the whole video.
- Schematic lines get a `note` that says so.
- Check every border and name. Natural Earth draws de facto lines, so do not outline all of India or show Kashmir, Aksai Chin or other disputed borders from this data.
- Nothing important in the bottom 20% of a vertical frame; the Shorts and Reels buttons cover it.
