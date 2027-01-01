"""Writes ELEVENLABS-SCRIPT.md from cues.json, so its times always match the video.  usage: python script.py"""
import json
from pathlib import Path
from lines import LINES
here = Path(__file__).resolve().parent; C = json.loads((here / 'cues.json').read_text()); T = C['lines']; K = list(T); D = C['duration']
SEEN = {'1a': 'Leap off the edge, then the whole valley and snow peaks', '1b': 'Non-stop dive into the cafe table, chai and siddu, zoom out to the pilot, sky full of gliders, snowy jeep', '1c': 'Misty forest, zoom into the sunset glider, then the lit-up cafes', '2a': 'Billing board, canopy opens',
 '2b': 'Three running steps, take-off', '2c': 'Your own shoes over the forest, then the valley', '3a': 'Dhauladhar appears behind the glider', '3b': 'Slow turn before the snow wall', '4a': 'World Cup: gliders circling together',
 '4b': 'Flying among many gliders, golden sky', '5a': 'Looking straight down on Bir', '5b': 'Terraced fields, tea garden, monastery', '5c': 'Landing by the fence, prayer flags, market', '6a': 'Jeep and walkers, evening light',
 '6b': 'Scooter and haystack, pink sky, the last glider crosses the sun', '7a': 'Cafe lane, neon board', '7b': 'Chai and siddu, A-frame cottages', '8a': 'Two friends watch the gliders', '8b': 'Take-off, then the cafe', '8c': 'Tandem flies into the sunset'}
TAG = {'1a': 'excited', '1c': 'curious', '2a': 'calm', '2b': 'excited', '3a': 'amazed', '4a': 'proud', '5a': 'excited', '6a': 'softly', '7a': 'warmly', '8a': 'playful', '8c': 'excited'}
m = lambda x: f'{int(x // 60)}:{x % 60:04.1f}'; nxt = lambda k: T[K[K.index(k) + 1]][0] if k != K[-1] else D; gap = lambda k: nxt(k) - T[k][1]
o = [f'# Bir Billing reel: voice script for ElevenLabs\n\nThe video is {D:.0f} seconds. Start each line at the time shown and finish it before the next line starts.\n', '| Line | Start | End | What is on screen | Say this |', '|---|---|---|---|---|']
o += [f'| {k} | {m(T[k][0])} | {m(T[k][1])} | {SEEN[k]} | {LINES[k]} |' for k in K]
a, b = T['2b']; o += ['', f'**Moments to match:** "ज़मीन ख़त्म" as the feet leave the ground (about {m(b - .5)}), "धौलाधार" with the snow peaks (about {m(T["3a"][1] - .8)}), "सूरज के सामने से" as the last glider crosses the sun (about {m(T["6b"][1] - 1.3)}).', '',
 '## Copy and paste: with pauses\n\nFor Multilingual v2. The breaks are the same length as the pauses in the video. Suggested settings: speed 1.1, stability 45, similarity 80.\n']
def para(f): 
    r = []; 
    for s in '12345678': r.append(' '.join(f(k) for k in K if k[0] == s))
    return '\n\n'.join(r)
o += [para(lambda k: LINES[k] + (f' <break time="{gap(k):.1f}s" />' if k != K[-1] and gap(k) >= .25 else '')), '', '## Copy and paste: with emotion tags\n\nOnly for the Eleven v3 model. Other models may read the tags aloud.\n', para(lambda k: (f'[{TAG[k]}] ' if k in TAG else '') + LINES[k]), '', '## Copy and paste: plain\n', para(lambda k: LINES[k]), '',
 '## If your voice comes out longer or shorter\n\nMake one file per numbered part (1 to 8) and place each file at the start time of its first line: ' + ', '.join(f'part {s} at {m(T[s + "a"][0])}' for s in '12345678') + '.\n']
(here / 'ELEVENLABS-SCRIPT.md').write_text('\n'.join(o))
