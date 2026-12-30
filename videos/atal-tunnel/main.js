import { THREE, clamp, lerp, prog, ease, easeOut, back } from './lib.js';
import * as S from './scenes.js';
import { drawText } from './text.js';
const W = 1080, H = 1920, q = new URLSearchParams(location.search), out = document.getElementById('c'), g = out.getContext('2d', { willReadFrequently: true });
await Promise.all(['800', '600'].flatMap((w) => [document.fonts.load(w + ' 40px Mukta', 'अटल'), document.fonts.load(w + ' 40px Mukta', 'ATAL 12')]));
const R = new THREE.WebGLRenderer({ antialias: q.get('aa') !== '0', preserveDrawingBuffer: true }), px = +(q.get('px') || 1); R.setSize(W * px, H * px, false); R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.toneMapping = THREE.ACESFilmicToneMapping;
export const DUR = 69.6, CUTS = [[0, 'portal'], [1.15, 'inside'], [17.42, 'mountain'], [35.84, 'dig'], [47.07, 'jam'], [58.72, 'north'], [63.55, 'inside']];
const made = {}, get = (n) => made[n] ||= S[n](), b1 = document.createElement('canvas'); b1.width = 135; b1.height = 240; const bg = b1.getContext('2d');
const proj = (o) => (x, y, z) => { const v = new THREE.Vector3(x, y, z).project(o.c); return [(v.x + 1) / 2 * W, (1 - v.y) / 2 * H, v.z < 1]; };
window.frame = (t) => { const cut = [...CUTS].reverse().find((c) => t >= c[0]), o = get(cut[1]); const end = cut[0] > 60;
  o.upd(end ? 8.2 : t);
  if (end) { const k = t - 63.55, e = ease(prog(k, 0, 5)); o.c.fov = 48; o.c.updateProjectionMatrix(); const p = new THREE.Vector3(lerp(3, 0, e), lerp(3.4, -1.0, e), lerp(24, 12.5, e)); o.c.up.set(0, 1, 0); o.c.position.copy(p); o.c.lookAt(0, lerp(1.4, -1.2, e), 0); const dim = 1 - .72 * ease(prog(k, 1.4, 3)); o.dimTop = dim; } else o.dimTop = 1;
  R.clippingPlanes = o.clip != null ? [new THREE.Plane(new THREE.Vector3(-1, 0, 0), o.clip)] : []; R.toneMappingExposure = o.exp; R.render(o.s, o.c);
  g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1; g.filter = 'none'; g.drawImage(R.domElement, 0, 0, W, H);
  if (o.dimTop < 1) { const y = proj(o)(0, -.42, 0)[1], gr = g.createLinearGradient(0, y - 60, 0, y + 6); const a = 1 - o.dimTop; gr.addColorStop(0, `rgba(4,8,14,${a})`); gr.addColorStop(1, 'rgba(4,8,14,0)'); g.fillStyle = gr; g.fillRect(0, 0, W, y + 6); }
  // glow: keep only the bright parts, blur, add back
  bg.globalCompositeOperation = 'source-over'; bg.filter = 'brightness(.82) contrast(2.6)'; bg.drawImage(out, 0, 0, 135, 240); bg.filter = 'none'; g.globalCompositeOperation = 'screen'; g.globalAlpha = o.glow; g.filter = 'blur(26px)'; g.drawImage(b1, 0, 0, W, H); g.filter = 'none'; g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
  drawText(g, t, proj(o), o); return true; };
window.shot = (t, quality = .94) => { window.frame(t); return out.toDataURL('image/jpeg', quality); };
window.ready = true;
if (q.has('t')) window.frame(+q.get('t')); else if (!q.has('render')) { const t0 = performance.now(); (function loop() { window.frame(((performance.now() - t0) / 1000) % DUR); requestAnimationFrame(loop); })(); }
