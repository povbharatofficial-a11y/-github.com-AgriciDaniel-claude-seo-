"""Word-timed red-box captions.  usage: python captions.py  ->  sound/captions.ass, sound/label.ass"""
import json
from pathlib import Path
here = Path(__file__).resolve().parent; cues = json.loads((here / 'cues.json').read_text()); DUR = cues['duration']
def ts(x): c = round(x * 100); return f'{c // 360000}:{c // 6000 % 60:02}:{c // 100 % 60:02}.{c % 100:02}'
HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: C,Noto Sans Devanagari,38,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,-1,0,0,0,100,100,0,0,1,3,0,7,44,44,64,1
Style: R,Noto Sans Devanagari,112,&H00FFFFFF,&H00FFFFFF,&H00232CD0,&H00232CD0,-1,0,0,0,100,100,0,0,3,4,0,2,60,60,470,1
Style: E,Noto Sans Devanagari,112,&H00FFFFFF,&H00FFFFFF,&H00E6E6E6,&H00E6E6E6,-1,0,0,0,100,100,0,0,3,8,0,2,60,60,470,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
PHRASES = {
 '1a': 'बीर बिलिंग!', '1b': 'कहते हैं,|दुनिया की|दूसरी सबसे ऊँची|पैराग्लाइडिंग साइट!', '1c': 'पर इसका|असली जादू,|शाम को|शुरू होता है!',
 '2a': 'सुबह,|बिलिंग टॉप।|ऊँचाई,|चौबीस सौ मीटर।', '2b': 'तीन कदम दौड़ो,|और ज़मीन ख़त्म!', '2c': 'पैरों के नीचे|घने जंगल,|और एक किलोमीटर|गहरी घाटी।',
 '3a': 'और सामने,|धौलाधार!', '3b': 'बर्फ़ की|ऐसी दीवार,|जैसे किसी ने|आसमान के किनारे|खड़ी कर दी हो।',
 '4a': 'इसी आसमान में,|दो हज़ार पंद्रह में,|भारत का पहला|पैराग्लाइडिंग|वर्ल्ड कप हुआ!', '4b': 'चालीस से ज़्यादा|देशों के पायलट,|और रंगों से भरा|आसमान!',
 '5a': 'अब नीचे देखो!', '5b': 'सीढ़ीदार खेत,|चाय के बागान,|और मॉनेस्ट्री की|सुनहरी छतें।', '5c': 'फिर हरे मैदान पर|लैंडिंग,|और हवा में लहराते|प्रार्थना के झंडे।',
 '6a': 'और फिर,|वो पल!', '6b': 'सूरज ढलता है,|पहाड़ गुलाबी|हो जाते हैं,|और आख़िरी ग्लाइडर,|सूरज के सामने से|उतरता है।',
 '7a': 'रात को,|रोशनी से जगमगाते|छोटे छोटे कैफ़े।', '7b': 'गरम चाय,|गरम सिड्डू,|और लकड़ी के|प्यारे कॉटेज।',
 '8a': 'बताओ,|पहले क्या करोगे?', '8b': 'उड़ान,|या कैफ़े?', '8c': 'जिसके साथ|जाना है,|उसे अभी|भेज दो!' }
g = []
for k, s in PHRASES.items():
    W = [w for w in cues['words'] if w['line'] == k]; i = 0
    for p in s.split('|'): n = len(p.split()); assert ' '.join(w['word'] for w in W[i:i + n]) == p, (p, W[i:i + n]); g.append((p, W[i]['start'], W[i + n - 1]['end'])); i += n
    assert i == len(W), k
out = HEAD
for j, (p, a, b) in enumerate(g):
    e = min(g[j + 1][1] if j + 1 < len(g) else DUR, b + .45); q = p.replace(',', '').replace('!', '').replace('?', '')
    for l, st, x, y in ((0, 'E', 26, 5), (1, 'R', 22, 1)): out += f"Dialogue: {l},{ts(a)},{ts(e)},{st},,0,0,0,,{{\\xbord{x}\\ybord{y}}}{q}\n"
(here / 'sound/captions.ass').write_text(out); (here / 'sound/label.ass').write_text(HEAD + f"Dialogue: 0,0:00:00.00,{ts(DUR)},C,,0,0,0,,थ्री डी चित्रण, असली फुटेज नहीं\n")
print(len(g), 'captions, shortest', round(min((g[i + 1][1] if i + 1 < len(g) else DUR) - g[i][1] for i in range(len(g))), 2), 's')
