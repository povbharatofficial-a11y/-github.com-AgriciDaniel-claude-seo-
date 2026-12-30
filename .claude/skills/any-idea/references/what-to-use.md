# What to use

Pick the lightest thing that can show the idea. Say your pick and the reason in one line before you build.

## The build tool

| The idea is | Use | Why |
|---|---|---|
| A 3D scene, a product, a street, a game moment | A web page with three.js | Opens in a browser, nothing to install, and every level can be a switch |
| A flat logo, text, icons, a chart that moves | A web page with 2D canvas or SVG | 3D adds nothing here. The words are motion words |
| Needs sculpted characters or a film quality offline render | Blender, only if the user says yes to installing it | Heavy. Ask first, and say how long renders will take on their computer |

Default is the web page. A first run that picks a tool the user has to install usually ends with nothing to show.

## three.js version

The template pins three.js r187 from a CDN. In that release the classic WebGL post-processing passes (ambient occlusion, screen space reflections, bloom) are in `three/addons/`. Check the docs for the version you load before you use a pass, and keep the version pinned so the picture does not change later.

## Free assets (ask before downloading)

| Need | Where | Licence |
|---|---|---|
| Textures and sky photos for lighting (HDRI) | polyhaven.com | CC0, free for any use |
| Breaking objects into pieces | the `three-pinata` library | MIT, and it can take a seed so the break is the same every time |

Keep downloads small on a laptop: 1k textures are enough for a phone screen. Write down every asset and its licence in a `SOURCES.txt` next to the page.

## Pictures and checking

`scripts/shoot.py` takes the stills. It uses a Chrome-family browser already on the computer (Chrome, Chromium, Brave, Edge) and installs nothing.

## A cover or a reference picture

Any image model works for a cover or a mood picture. The scene itself is built in code, so it stays editable and costs nothing to re-render.

## Cost on a laptop

Say this next to each word, in the roadmap and in ADD mode.

- Light: materials, lights, fog, colour, easing and other motion words.
- Medium: shadows, bloom, a few thousand instances, simple particles.
- Heavy: mirrored renders (planar reflections), cloth, tens of thousands of particles, ambient occlusion at full size. Test these with small stills first.
