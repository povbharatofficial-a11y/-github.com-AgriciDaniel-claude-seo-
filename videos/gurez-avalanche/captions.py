"""Word-timed captions for the voice version.  usage: python captions.py  ->  sound/captions.ass"""
import json
from pathlib import Path
here = Path(__file__).resolve().parent; SPEED = 1.2; SHOTS = [x / SPEED for x in (5.3, 6.6, 9.4, 10.6, 6.2, 7.0, 7.4)]
def ts(x): c = round(x * 100); return f'{c // 360000}:{c // 6000 % 60:02}:{c // 100 % 60:02}.{c % 100:02}'
out = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: C,Noto Sans Devanagari,96,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,2,130,170,470,1
Style: R,Noto Sans Devanagari,122,&H00FFFFFF,&H00FFFFFF,&H00232CD0,&H00232CD0,-1,0,0,0,100,100,0,0,3,4,0,2,60,60,470,1
Style: E,Noto Sans Devanagari,122,&H00FFFFFF,&H00FFFFFF,&H00E6E6E6,&H00E6E6E6,-1,0,0,0,100,100,0,0,3,8,0,2,60,60,470,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
PHRASES = """गुरेज़ घाटी में|एवलांच!|पूरा गाँव|बर्फ़ की चपेट में।|हेलीकॉप्टर भी नहीं पहुँचा!
ये है तुलैल इलाके का|जीजी शेख गाँव।|भारी बर्फ़बारी से,|करीब एक हफ़्ते से|दुनिया से कटा हुआ।
अधिकारियों के मुताबिक,|अट्ठाईस शव मिले हैं।|पंद्रह घायल,|और दर्जनों लापता।|मुख्यमंत्री को|आशंका है,|संख्या साठ के करीब|हो सकती है।
बचाव आसान नहीं है।|रास्ते बंद हैं,|और मौसम ख़राब।|चिनूक हेलीकॉप्टर भी|पास नहीं जा सके,|क्योंकि उनकी|तेज़ हवा से,|दूसरा एवलांच|आ सकता है।
फिर भी,|स्थानीय लोग, पुलिस|और बी आर ओ मिलकर,|घायलों को निकालने में|जुटे हैं।
इससे पहले,|छब्बीस से उनतीस|दिसंबर के बीच भी,|गुरेज़ में एवलांच से|ग्यारह लोगों की|जान गई थी।
पहाड़ों में हैं,|तो एवलांच की चेतावनी को|हल्के में मत लीजिए।|गुरेज़ के लोगों के लिए,|एक दुआ।""".split('\n')
t0 = 0
for i, d in enumerate(SHOTS, 1):
    W = json.loads((here / f'scenes/{i:03}.words.json').read_text()); g = []; k = 0
    for p in PHRASES[i - 1].split('|'): n = len(p.split()); assert ' '.join(w['word'] for w in W[k:k + n]) == p, p; g.append((p, W[k]['start'], W[k + n - 1]['end'])); k += n
    assert k == len(W)
    lead = [.03, .10, .42, .10, .10, .10, .10][i - 1]
    for j, (p, a, b) in enumerate(g):
        e = min(g[j + 1][1] if j + 1 < len(g) else 99, b + .6)
        q = p.replace(',', '').replace('!', '')   # these two marks come from another font and would put a step in the box
        for l, st, x, y in ((0, 'E', 26, 5), (1, 'R', 22, 1)): out += f"Dialogue: {l},{ts(t0 + lead + a)},{ts(min(t0 + lead + e, t0 + d))},{st},,0,0,0,,{{\\xbord{x}\\ybord{y}}}{q}\n"   # white on a red box with a thin light edge
    t0 += d
(here / 'sound/captions.ass').write_text(out)
# small label for the whole video: this is a 3D picture, not real footage
head = out.split('Dialogue:')[0].replace('Style: C,Noto Sans Devanagari,96', 'Style: C,Noto Sans Devanagari,38').replace(',1,5,2,2,130,170,470,1', ',1,3,0,7,44,44,64,1')
(here / 'sound/label.ass').write_text(head + f"Dialogue: 0,0:00:00.00,{ts(sum(SHOTS))},C,,0,0,0,,थ्री डी चित्रण, असली फुटेज नहीं\n")
