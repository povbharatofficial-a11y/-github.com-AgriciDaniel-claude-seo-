// node thumb.mjs out.png [scale]   cover picture, 1080x1920 times scale
import { createRequire } from 'node:module'; import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright'), here = import.meta.dirname, three = process.env.THREE_DIR, [out, scale = '2'] = process.argv.slice(2);
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.woff2': 'font/woff2' }, srv = http.createServer((q, r) => { const f = path.join(here, path.normalize(q.url.split('?')[0])); if (!f.startsWith(here) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(0, '127.0.0.1'); await new Promise((r) => srv.once('listening', r));
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage(); p.on('pageerror', (e) => console.log('PAGE ERROR', e.message));
if (three) await p.route('https://cdn.jsdelivr.net/npm/three@0.187.0/**', (r) => r.fulfill({ path: path.join(three, r.request().url().split('three@0.187.0/')[1]), contentType: 'text/javascript' }));
await p.goto(`http://127.0.0.1:${srv.address().port}/index.html?render`); await p.waitForFunction('window.ready', null, { timeout: 60000 });
const url = await p.evaluate(async (k) => {
  const { THREE } = await import('./lib.js'), S = await import('./scenes.js'), W = 1080, H = 1920, o = S.inside(); o.upd(10.4);
  const c = o.c; c.fov = 48; c.position.set(0, -.22, 12.6); c.up.set(0, 1, 0); c.lookAt(0, -.22, 0); c.setViewOffset(W, H, 0, -212, W, H); c.updateProjectionMatrix();
  o.s.children.filter((m) => m.run).forEach((m, i) => { m.visible = i < 5; m.y0 = -2.75; m.run(i * 1.9 + .8, .7); m.position.x = [-.85, .75, -.1, 1.15, -1.2][i]; m.position.z = [-1.6, -2.6, -4.6, -6.5, -8][i]; });
  const L = new THREE.PointLight(0xa8ffd6, 9, 16, 1.2); L.position.set(0, -1, -1.5); o.s.add(L);
  const R = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); R.setSize(W * k, H * k, false); R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1.15; R.render(o.s, c);
  const cv = document.createElement('canvas'); cv.width = W * k; cv.height = H * k; const g = cv.getContext('2d'); g.scale(k, k); g.drawImage(R.domElement, 0, 0, W, H);
  const P = (x, y) => { const v = new THREE.Vector3(x, y, 0).project(c); return [(v.x + 1) / 2 * W, (1 - v.y) / 2 * H]; }, [x0, y0] = P(-1.8, -.5), [x1, y1] = P(1.8, -2.75), road = P(0, 0)[1];
  // darker above, bright below
  let r = g.createLinearGradient(0, 0, 0, road); r.addColorStop(0, 'rgba(3,8,16,.88)'); r.addColorStop(.62, 'rgba(3,8,16,.34)'); r.addColorStop(1, 'rgba(3,8,16,0)'); g.fillStyle = r; g.fillRect(0, 0, W, road);
  const pass = document.createElement('canvas'); pass.width = (x1 - x0) * k; pass.height = (y1 - y0) * k; pass.getContext('2d').drawImage(cv, x0 * k, y0 * k, pass.width, pass.height, 0, 0, pass.width, pass.height); g.globalCompositeOperation = 'screen'; g.globalAlpha = .28; g.drawImage(pass, x0, y0, x1 - x0, y1 - y0); g.save(); g.beginPath(); g.rect(0, 0, W, H); g.rect(x0, y0, x1 - x0, y1 - y0); g.clip('evenodd'); g.globalAlpha = .8; g.filter = `blur(${60 * k}px)`; g.fillStyle = '#19c97a'; g.fillRect(x0 - 10, y0 - 10, x1 - x0 + 20, y1 - y0 + 20); g.filter = 'none'; g.restore(); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
  g.lineJoin = 'round'; g.strokeStyle = '#4dffab'; g.lineWidth = 9; g.shadowColor = '#2dff8e'; g.shadowBlur = 40 * k; g.strokeRect(x0, y0, x1 - x0, y1 - y0); g.shadowBlur = 0;
  const T = (s, x, y, size, fill) => { g.font = `800 ${size}px Mukta`; g.textAlign = 'center'; g.lineWidth = size * .19; g.strokeStyle = '#05090f'; g.strokeText(s, x, y); g.fillStyle = fill; g.fillText(s, x, y); };
  T('अटल टनल के नीचे', 540, 440, 124, '#fff'); T('एक और टनल!', 540, 620, 172, '#ffd23f');
  // arrow from the road to the hidden tunnel
  const A = () => { g.beginPath(); g.moveTo(962, road - 170); g.bezierCurveTo(1040, road + 60, 1010, y0 + 150, x1 + 48, y0 + 175); g.stroke(); g.beginPath(); g.moveTo(x1 + 100, y0 + 118); g.lineTo(x1 + 36, y0 + 177); g.lineTo(x1 + 106, y0 + 222); g.stroke(); }; g.lineCap = 'round'; g.lineWidth = 40; g.strokeStyle = '#05090f'; A(); g.lineWidth = 22; g.strokeStyle = '#ffd23f'; A();
  return cv.toDataURL('image/png'); }, +scale);
fs.writeFileSync(out, Buffer.from(url.split(',')[1], 'base64')); await b.close(); srv.close();
