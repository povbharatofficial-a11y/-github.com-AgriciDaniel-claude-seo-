"""Word-timed captions for the voice version.  usage: python captions.py  ->  sound/captions.ass"""
import json
from pathlib import Path
here = Path(__file__).resolve().parent; SHOTS = [4.4, 6.2, 8.6, 8.0, 5.2, 7.2, 6.3, 6.1]
def ts(x): c = round(x * 100); return f'{c // 360000}:{c // 6000 % 60:02}:{c // 100 % 60:02}.{c % 100:02}'
out = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: C,Noto Sans Devanagari,112,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,2,130,170,470,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
PHRASES = """हिमालय में|एक ऐसी झील है,|जिसका टापू|एक जगह टिकता ही नहीं।
ये है पराशर झील,|मंडी, हिमाचल प्रदेश।|समुद्र तल से|दो हज़ार सात सौ|तीस मीटर ऊपर।
इसका नाम|ऋषि पराशर पर है,|वेद व्यास के पिता।|मान्यता है कि उन्होंने|ज़मीन पर अपना|गुर्ज मारा,|और पानी फूटकर|झील बन गया।
किनारे पर है|तीन मंज़िला|लकड़ी का मंदिर।|माना जाता है, इसे|मंडी के राजा बाण सेन|ने बनवाया,|करीब सात सौ साल पहले।
कहते हैं,|पूरा मंदिर देवदार के|एक ही पेड़ से बना,|और इसमें|बारह साल लगे।
और वो टापू?|वो घास, जड़ों|और पुराने पौधों की|मोटी परत है।|वो तैरता है,|और अपनी जगह|बदलता रहता है।
झील कितनी गहरी है?|कोई पक्का आँकड़ा नहीं।|लोग मानते हैं,|इसका तल आज तक|किसी को नहीं मिला।
एक ऋषि की झील।|एक राजा का मंदिर।|और एक टापू,|जो कभी ठहरता नहीं।""".split('\n')
t0 = 0
for i, d in enumerate(SHOTS, 1):
    W = json.loads((here / f'scenes/{i:03}.words.json').read_text()); g = []; k = 0
    for p in PHRASES[i - 1].split('|'): n = len(p.split()); assert ' '.join(w['word'] for w in W[k:k + n]) == p, p; g.append((p, W[k]['start'], W[k + n - 1]['end'])); k += n
    assert k == len(W)
    for j, (p, a, b) in enumerate(g):
        e = min(g[j + 1][1] if j + 1 < len(g) else 99, b + .6)
        out += f"Dialogue: 0,{ts(t0 + .15 + a)},{ts(min(t0 + .15 + e, t0 + d))},C,,0,0,0,,{p}\n"
    t0 += d
(here / 'sound/captions.ass').write_text(out)
