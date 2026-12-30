"""Word-timed captions for the voice version.  usage: python captions.py  ->  sound/captions.ass"""
import json
from pathlib import Path
here = Path(__file__).resolve().parent; SHOTS = [5.6, 8.3, 10.4, 8.7, 7.2, 8.6, 7.3, 6.9]
def ts(x): c = round(x * 100); return f'{c // 360000}:{c // 6000 % 60:02}:{c // 100 % 60:02}.{c % 100:02}'
out = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: C,Carlito,78,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,2,130,170,470,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
PHRASES = """In the Himalayas,|there is a lake|with an island|that will not stay|in one place.
This is Prashar Lake,|in Mandi, Himachal Pradesh.|Two thousand seven hundred|and thirty metres|above the sea.
It is named after|the sage Parashar,|father of Ved Vyas.|Legend says|he struck the ground|with his rod,|and water rose|to form this lake.
Beside it stands|a three-tiered|wooden temple,|credited to|King Ban Sen of Mandi.|It is around|seven hundred years old.
People here say|the whole temple|came from a single|deodar tree,|and took twelve years|to build.
And the island?|It is a thick mat|of living grass, roots|and old plant matter.|It floats,|and drifts|across the water.
How deep is the lake?|There is no|confirmed figure.|Local belief says|no one has ever|found the bottom.
A sage's lake.|A king's temple.|And an island|that never stays still.""".split('\n')
t0 = 0
for i, d in enumerate(SHOTS, 1):
    W = json.loads((here / f'scenes/{i:03}.words.json').read_text()); g = []; k = 0
    for p in PHRASES[i - 1].split('|'): n = len(p.split()); assert ' '.join(w['word'] for w in W[k:k + n]) == p, p; g.append((p, W[k]['start'], W[k + n - 1]['end'])); k += n
    assert k == len(W)
    for j, (p, a, b) in enumerate(g):
        e = min(g[j + 1][1] if j + 1 < len(g) else 99, b + .6)
        out += f"Dialogue: 0,{ts(t0 + .35 + a)},{ts(min(t0 + .35 + e, t0 + d))},C,,0,0,0,,{p}\n"
    t0 += d
(here / 'sound/captions.ass').write_text(out)
