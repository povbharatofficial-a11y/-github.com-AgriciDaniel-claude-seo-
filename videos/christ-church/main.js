import { THREE } from './lib.js';
import * as S from './scenes.js';
import { drawText } from './text.js';
const W = 1080, H = 1920, q = new URLSearchParams(location.search), out = document.getElementById('c'), g = out.getContext('2d', { willReadFrequently: true });
await Promise.all(['800', '600'].flatMap((w) => [document.fonts.load(w + ' 40px Mukta', 'चर्च'), document.fonts.load(w + ' 40px Mukta', 'POV 12')]));
const R = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); R.setSize(W, H, false); R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.toneMapping = THREE.ACESFilmicToneMapping; R.localClippingEnabled = true;
export const DUR = 57.4, CUTS = [[0, 'inside'], [8.4, 'day'], [10.12, 'old'], [18.93, 'design'], [21.13, 'taj'], [23.33, 'old'], [30.2, 'book'], [33.2, 'money'], [37.7, 'old'], [41.55, 'inside'], [50.45, 'snow']];
const mk = { inside: S.inside, day: () => S.town('day'), snow: () => S.town('snow'), old: S.old, design: S.design, taj: S.taj, book: S.book, money: S.money }, made = {}, get = (n) => made[n] ||= mk[n](), b1 = document.createElement('canvas'); b1.width = 135; b1.height = 240; const bg = b1.getContext('2d');
window.frame = (t) => { const o = get([...CUTS].reverse().find((c) => t >= c[0])[1]); o.upd(t); R.toneMappingExposure = o.exp; R.render(o.s, o.c);
  g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1; g.filter = 'saturate(1.12) contrast(1.04)'; g.drawImage(R.domElement, 0, 0, W, H); g.filter = 'none';
  bg.globalCompositeOperation = 'source-over'; bg.filter = 'brightness(.8) contrast(2.6)'; bg.drawImage(out, 0, 0, 135, 240); bg.filter = 'none'; g.globalCompositeOperation = 'screen'; g.globalAlpha = o.glow; g.filter = 'blur(26px)'; g.drawImage(b1, 0, 0, W, H); g.filter = 'none'; g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
  if (window.plain) return true; drawText(g, t, CUTS); return true; };
window.shot = (t, k = .94) => { window.frame(t); return out.toDataURL('image/jpeg', k); }; window.ready = true;
if (!q.has('render')) { const t0 = performance.now(); (function loop() { window.frame(((performance.now() - t0) / 1000) % DUR); requestAnimationFrame(loop); })(); }
