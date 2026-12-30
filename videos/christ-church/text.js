import { clamp, lerp, prog, ease, easeOut, back } from './lib.js';
const W = 1080, H = 1920, YEL = '#ffd23f';
// caption chunks, times read from the recorded voice
const LINES = [[.12, `कहते@0 हैं,@.3 इस@.78 चर्च@1.0 में@1.32 | एक@1.66 पादरी@1.82 | औरतों@2.24 के@2.74 फैशन@2.82 पर@3.12 | इतना@3.32 भड़के,@3.64 | कि@4.26 पूरा@4.36 भाषण@4.64 | दे@5.0 डाला!@5.08 | अगले@5.7 संडे@6.0 | औरतों@6.36 ने@6.6 | जो@6.8 किया,@6.92 | वो@7.3 आख़िर@7.72 में@8.0`],
  [8.509, `ये@0 है@.28 शिमला@.44 का@.86 | क्राइस्ट@1.04 चर्च@1.42 | पहले@2.0 यहाँ@2.36 | एक@2.58 छोटा@2.68 चर्च@3.06 था,@3.32 | जो@3.5 अंग्रेज़ों@3.94 के@4.36 लिए@4.52 | कम@4.62 पड़ने@4.88 लगा@5.12`],
  [14.058, `तो@0 9@.14 सितंबर@.36 | 1844@.84 को@1.56 | बिशप@2.04 डैनियल@2.56 | विल्सन@2.96 ने@3.28 | नए@3.56 चर्च@3.88 का@4.12 | पत्थर@4.26 रखा@4.58 | डिज़ाइन@5.05 किया@5.56 | कर्नल@5.88 बोइलो@6.18 ने,@6.58 | जो@6.7 ताज@7.12 महल@7.4 की@7.6 | मरम्मत@7.74 पर@8.08 भी@8.26 | काम@8.38 कर@8.56 चुके@8.66 थे@8.9`],
  [23.347, `दो@0 साल@.26 में@.54 यहाँ@.8 | प्रार्थना@1.0 शुरू@1.38 | हो@1.66 गई@1.8 | पर@2.2 ऑफिशियल@2.38 | पवित्रीकरण@2.82 हुआ@3.36 | 1857@3.72 में,@4.84 | यानी@5.24 12@5.52 साल@6.0 बाद!@6.26`],
  [30.255, `इतनी@0 देर@.3 क्यों?@.54 | पुरानी@1.1 किताबों@1.46 में@1.82 | पक्की@2.08 वजह@2.38 | नहीं@2.6 मिली@2.82 | पर@2.98 चर्च@3.44 | चंदे@3.84 से@4.26 | बन@4.42 रहा@4.5 था,@4.72 | और@4.98 एक@5.36 पुरानी@5.48 | तोप@5.86 बेचकर@6.14 भी@6.46 | पैसा@6.62 जोड़ा@6.86 गया!@7.06`],
  [37.764, `सामने@0 की@.42 घड़ी,@.52 | 1860@1.08 में@2.1 | कर्नल@2.46 डंबलटन@2.76 | ने@3.15 लगवाई@3.3`],
  [41.623, `अब@0 वो@.32 किस्सा!@.56 | पादरी@1.34 बोले,@1.66 | औरतों@2.18 के@2.58 | चौड़े@2.76 गाउन@3.16 | चर्च@3.5 में@3.84 बहुत@4.12 | जगह@4.38 घेरते@4.6 हैं@4.96 | तो@5.14 अगले@5.48 संडे@5.78 | सारी@6.14 औरतें@6.62 | घुड़सवारी@7.08 के@7.68 | कपड़े@7.8 पहनकर@8.04 | आ@8.38 गईं!@8.5`],
  [50.522, `सेव@0 करो,@.3 | शेयर@.88 करो,@1.16 | और@1.7 फॉलो@1.82 करो@2.16 | POV@2.64 भारत!@3.4`]];
export const CAPS = LINES.flatMap(([o, s]) => s.split('|').map((c) => c.trim().split(' ').map((w) => { const [a, b] = w.split('@'); return [a, o + +b]; }))); CAPS.forEach((c, i) => { const n = CAPS[i + 1]; c.end = Math.min(n ? n[0][1] : 99, c.at(-1)[1] + 1.3); });
const font = (g, s, w = 800) => g.font = `${w} ${s}px Mukta`;
function txt(g, s, x, y, size, { fill = '#fff', al = 'center', w = 800, line = size * .16, a = 1, k = 1, rot = 0 } = {}) { if (a <= 0 || k <= 0) return; g.save(); g.globalAlpha = a; g.translate(x, y); g.rotate(rot); g.scale(k, k); font(g, size, w); g.textAlign = al; g.lineJoin = 'round'; g.shadowColor = 'rgba(0,0,0,.55)'; g.shadowBlur = size * .2; g.shadowOffsetY = size * .05; if (line) { g.lineWidth = line; g.strokeStyle = 'rgba(5,9,16,.92)'; g.strokeText(s, 0, 0); } g.shadowColor = 'transparent'; g.fillStyle = fill; g.fillText(s, 0, 0); g.restore(); }
function pill(g, s, x, y, size, { bg = 'rgba(6,11,20,.82)', fill = '#fff', a = 1, k = 1, edge } = {}) { if (a <= 0 || k <= 0) return; g.save(); g.globalAlpha = a; g.translate(x, y); g.scale(k, k); font(g, size); const w = g.measureText(s).width + size * 1.1, h = size * 1.5; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, h * .28); g.fillStyle = bg; g.fill(); if (edge) { g.lineWidth = 5; g.strokeStyle = edge; g.stroke(); } g.fillStyle = fill; g.textAlign = 'center'; g.fillText(s, 0, size * .33); g.restore(); }
const io = (t, a, b, i = .3, o = .25) => Math.min(prog(t, a, a + i), 1 - prog(t, b - o, b));
const shade = (g, y, h, a, down) => { const r = g.createLinearGradient(0, y, 0, y + h); r.addColorStop(down ? 0 : 1, `rgba(3,7,14,${a})`); r.addColorStop(down ? 1 : 0, 'rgba(3,7,14,0)'); g.fillStyle = r; g.fillRect(0, y, W, h); };
export function drawText(g, t, CUTS, label = '3D चित्रण', real = false) { shade(g, 0, 620, real ? .28 : .5, true); shade(g, 1150, 770, real ? .42 : .62, false); const ti = (s, y, sz, a, b, o = {}) => txt(g, s, 540, y, sz, { a: io(t, a, b, .12, .15), k: back(prog(t, a, a + .3)), ...o }), pl = (s, y, sz, a, b, o = {}) => pill(g, s, 540, y, sz, { a: io(t, a, b, .12, .15), k: back(prog(t, a, a + .3)), ...o });
  // hook
  ti('चर्च में पादरी', real ? 1120 : 330, 118, real ? 1.85 : -.4, real ? 3.2 : 2.2); ti('भड़क गए!', real ? 1270 : 480, 158, real ? 2.3 : -.2, real ? 3.2 : 2.2, { fill: YEL }); ti('वजह?', 330, 100, real ? 3.2 : 2.25, real ? 4.35 : 4.0); ti('औरतों का फैशन!', 460, 128, real ? 3.35 : 2.75, real ? 4.35 : 4.0, { fill: YEL }); ti('पूरा भाषण!', real ? 1230 : 330, 138, 4.4, 5.8, { fill: YEL }); ti('फिर अगले संडे…', 330, 118, 5.85, 8.38);
  // place, small church
  pl('क्राइस्ट चर्च, शिमला', 300, 72, 8.9, 10.1, { edge: YEL }); ti('पहले: छोटा चर्च', 330, 108, 10.5, 13.95); ti('जगह कम पड़ी!', 460, 100, 12.95, 13.95, { fill: YEL });
  // stone
  ti('9 सितंबर 1844', 330, 138, 14.15, 16.05, { fill: YEL }); pl('बिशप डैनियल विल्सन', real ? 205 : 310, 68, 16.1, 18.9, { edge: YEL }); ti('नींव का पत्थर', real ? 1240 : 450, 92, 18.2, 18.9); pl('डिज़ाइन: कर्नल बोइलो', real ? 190 : 310, 68, 19.1, 21.1, { edge: '#8fdcff' }); pl('ताज महल की मरम्मत', 310, 72, 21.2, 23.3, { edge: YEL }); if (t > 21.1 && t < 23.35) txt(g, 'सांकेतिक दृश्य', 540, 400, 38, { w: 600, line: 5, a: .8 });
  // years
  if (t > 23.33 && t < 25.5) { txt(g, String(Math.round(lerp(1844, 1846, prog(t, 23.45, 24.6)))), 540, 360, 210, { fill: YEL, a: io(t, 23.33, 25.5) }); ti('प्रार्थना शुरू', 480, 92, 24.4, 25.5); }
  if (t > 25.5 && t < 28.55) { txt(g, String(Math.floor(lerp(1846, 1857.01, prog(t, 25.6, 27.5)))), 540, 360, 210, { fill: YEL, a: io(t, 25.5, 28.55), k: 1 + .12 * Math.sin(prog(t, 27.5, 27.8) * Math.PI) }); ti('10 जनवरी · पवित्रीकरण', 480, 78, 27.65, 28.55); }
  ti('12 साल बाद!', 370, 158, 28.8, 30.2, { fill: YEL });
  // why
  ti('देर क्यों?', 330, 138, 30.55, 32.2, { fill: YEL }); ti('वजह: पता नहीं', 330, 104, 32.35, 33.2); ti('चंदे से बना', 330, 128, 34.05, 35.12, { fill: YEL }); ti('पुरानी तोप भी…', 330, 118, 35.7, 37.68, { fill: YEL });
  // clock
  ti('घड़ी लगी: 1860', 330, 120, 38.85, 41.5, { fill: YEL }); pl('कर्नल डंबलटन', 460, 66, 40.2, 41.5, { edge: YEL });
  // the story
  ti('अब वो किस्सा!', 330, 128, 41.95, 43.5, { fill: YEL }); ti('इतने चौड़े गाउन?', 330, 112, 44.3, 47.0); ti('जगह ही नहीं!', 460, 118, 45.95, 47.0, { fill: YEL }); ti('अगला संडे…', 330, 118, 47.1, 49.0); ti('राइडिंग ड्रेस!', real ? 1250 : 330, 138, 49.1, 50.4, { fill: YEL }); if (t > 41.55 && t < 50.4) txt(g, 'शिमला की पुरानी कहानी', 540, 185, 40, { w: 600, line: 5, a: .85 });
  // end card
  if (t > 50.45) { ti('क्राइस्ट चर्च, शिमला', real ? 1180 : 300, 96, 50.7, 99); ti('नींव 1844 · पवित्रीकरण 1857', real ? 1265 : 390, 56, 51.1, 99, { fill: YEL }); const a = prog(t, 54.5, 54.8); ti('POV भारत', 1430, 120, 54.5, 99, { fill: YEL }); txt(g, 'स्रोत: Buck (1904), Life of Daniel Wilson', 540, 1520, 38, { a: a * .9, w: 600, line: 5 }); }
  const c = t < 54.45 && CAPS.find((c) => t >= c[0][1] - .05 && t < c.end); if (c) { let s = 84; font(g, s); const ws = () => c.map((w) => g.measureText(w[0]).width), sp = 24; let m = ws(), tot = m.reduce((a, b) => a + b, 0) + sp * (c.length - 1); if (tot > 900) { s *= 900 / tot; font(g, s); m = ws(); tot = m.reduce((a, b) => a + b, 0) + sp * (c.length - 1); } let x = 540 - tot / 2; const k = lerp(.86, 1, easeOut(prog(t, c[0][1] - .05, c[0][1] + .12))); c.forEach((w, i) => { const on = t >= w[1] - .03 && (i === c.length - 1 || t < c[i + 1][1] - .03); txt(g, w[0], x + m[i] / 2, 1430, s, { fill: on ? YEL : '#fff', k, line: s * .2 }); x += m[i] + sp; }); }
  if (label && t < 54.4) txt(g, label, 540, 1540, 34, { w: 600, line: 4, a: .6 });
  // a quick flash on each change of place
  for (const [c] of CUTS) if (c && t >= c && t < c + .1) { g.fillStyle = `rgba(255,246,225,${.5 * (1 - (t - c) / .1)})`; g.fillRect(0, 0, W, H); }
  g.fillStyle = 'rgba(255,255,255,.18)'; g.fillRect(0, 0, W, 8); g.fillStyle = YEL; g.fillRect(0, 0, W * Math.max(0, t) / 57.4, 8); }
