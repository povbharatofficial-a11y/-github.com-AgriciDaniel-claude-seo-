// version 2: realistic clips, cut to the same voice, with the same captions
import { drawText } from './text.js';
import { clamp, lerp, ease } from './lib.js';
const W = 1080, H = 1920, out = document.getElementById('c'), g = out.getContext('2d', { willReadFrequently: true });
await Promise.all(['800', '600'].flatMap((w) => [document.fonts.load(w + ' 40px Mukta', 'चर्च'), document.fonts.load(w + ' 40px Mukta', 'POV 12')]));
g.imageSmoothingQuality = 'high'; const N = await (await fetch('frames/counts.json')).json();
const LEAD = 2; // seconds of flight before the voice
// [start in reel, shot, from, to (0-1 of the shot), zoom from, zoom to]
export const EDIT = [[-LEAD, 'opening', 0, 1, 1, 1], [2.4667, 'vicar', .02, 1, 1, 1], [3.2, 'ladies', .35, .95, 1, 1.03], [4.35, 'vicar', .45, .9, 1, 1.05], [5.8, 'habits', 0, .24, 1, 1.08],
  [8.4, 'day', .1, 1, 1, 1.04], [10.12, 'chapel', 0, 1, 1, 1.12], [14.03, 'stone', 0, 1, 1, 1.05], [16.1, 'bishop', 0, 1, 1, 1.04], [18.93, 'study', .1, 1, 1, 1.05], [21.13, 'taj', 0, .72, 1, 1.03],
  [23.33, 'prayer', 0, 1, 1, 1.05], [25.5, 'building', 0, 1, 1, 1.04], [27.6, 'consecrate', 0, 1, 1.04, 1.18], [30.2, 'book', 0, 1, 1, 1.03], [33.2, 'coins', 0, 1, 1, 1.05], [35.15, 'cannon', 0, 1, 1, 1.08],
  [37.7, 'clock', 0, 1, 1, 1.02], [41.55, 'evening', 0, .5, 1, 1.04], [43.55, 'ladies', .45, 1, 1.05, 1.1], [44.6, 'squeeze', 0, 1, 1, 1.06], [47.05, 'habits', .15, 1, 1, 1.03], [49.35, 'stunned', .1, 1, 1, 1.04],
  [50.45, 'snow', 0, 1, 1, 1.05], [54.45, 'evening', .4, 1, 1, 1.05]];
const FLASH = [[0], [8.4], [10.12], [18.93], [21.13], [23.33], [30.2], [33.2], [37.7], [41.55], [50.45]];
window.shot = async (T, k = .98) => { const t = T - LEAD, i = EDIT.findLastIndex((e) => t >= e[0]), [a, n, p, q, z0, z1] = EDIT[i], b = EDIT[i + 1]?.[0] ?? 57.4, u = clamp((t - a) / (b - a), 0, 1);
  if (!n) { g.fillStyle = '#0a1018'; g.fillRect(0, 0, W, H); } else { const f = Math.min(N[n] - 1, n === 'opening' || n === 'day' ? Math.round((t - a) * 30) : Math.round(lerp(p, q, u) * (N[n] - 1))), im = await createImageBitmap(await (await fetch(`frames/${n}/${String(f).padStart(4, '0')}.jpg`)).blob()), z = lerp(z0, z1, ease(u)) * (a <= 2.5 ? 1 : 1 + .05 * Math.exp(-(t - a) * 14));
    g.filter = 'saturate(1.05) contrast(1.03)'; g.drawImage(im, W / 2 - W * z / 2, H * .45 - H * .45 * z, W * z, H * z); g.filter = 'none'; im.close(); }
  drawText(g, t, FLASH, '', true); return out.toDataURL('image/jpeg', k); }; window.ready = true;
