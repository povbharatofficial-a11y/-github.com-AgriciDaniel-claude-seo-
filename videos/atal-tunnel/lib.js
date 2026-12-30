import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
export { THREE, RoundedBoxGeometry, mergeGeometries };
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, k) => a + (b - a) * k;
export const prog = (t, a, b) => clamp((t - a) / (b - a));
export const ease = (x) => x * x * (3 - 2 * x);
export const easeIn = (x) => x * x;
export const easeOut = (x) => 1 - (1 - x) ** 3;
export const back = (x) => x <= 0 ? 0 : x >= 1 ? 1 : 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2;
export function seeded(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let x = a; x = Math.imul(x ^ (x >>> 15), x | 1); x ^= x + Math.imul(x ^ (x >>> 7), x | 61); return ((x ^ (x >>> 14)) >>> 0) / 4294967296; }; }
const h2 = (i, j) => { let n = Math.imul(i, 374761393) + Math.imul(j, 668265263) | 0; n = Math.imul(n ^ (n >>> 13), 1274126177); return ((n ^ (n >>> 16)) >>> 0) / 4294967296; };
export function noise(x, y) { const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v);
  return lerp(lerp(h2(i, j), h2(i + 1, j), a), lerp(h2(i, j + 1), h2(i + 1, j + 1), a), b); }
export function fbm(x, y, o = 5) { let s = 0, a = .5; for (let k = 0; k < o; k++) { s += a * noise(x, y); x = x * 2.03 + 11.3; y = y * 2.03 + 7.7; a *= .5; } return s; }
export function ridged(x, y, o = 6) { let s = 0, a = .5, w = 1; for (let k = 0; k < o; k++) { const n = 1 - Math.abs(2 * noise(x, y) - 1); s += a * n * n * w; w = clamp(n * 1.6); x = x * 2.07 + 5.1; y = y * 2.07 + 9.2; a *= .5; } return s; }

// ---------- textures painted by code
export function tex(size, fn, rx = 1, ry = 1) { const c = document.createElement('canvas'); c.width = c.height = size; const g = c.getContext('2d'), im = g.createImageData(size, size);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) { const p = fn(x / size, y / size), k = (y * size + x) * 4; im.data[k] = p[0]; im.data[k + 1] = p[1]; im.data[k + 2] = p[2]; im.data[k + 3] = 255; }
  g.putImageData(im, 0, 0); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rx, ry); t.anisotropy = 8; return t; }
export function sign(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
// tileable-ish noise via mirrored coordinates
const m = (u) => Math.abs(2 * u - 1);
export const T = {
  concrete: (rx, ry, v = 150) => tex(256, (u, w) => { const n = fbm(m(u) * 6, m(w) * 6) * 55 + noise(u * 180, w * 180) * 16 - 30; return [v + n, v + n + 1, v + n + 3]; }, rx, ry),
  rock: (rx, ry, tint = [104, 96, 92]) => tex(512, (u, w) => { const n = ridged(m(u) * 5, m(w) * 5) * 150 - 65 + noise(u * 200, w * 200) * 22; return tint.map((c) => c + n); }, rx, ry),
  strata: () => tex(512, (u, w) => { const d = fbm(u * 4, w * 3) * .22, b = noise(3, (w + d) * 26) * 60 - 28, n = fbm(m(u) * 14, w * 14) * 46 - 22; return [92 + b + n, 80 + b * .9 + n, 78 + b * .8 + n]; }),
  asphalt: (rx, ry) => tex(256, (u, w) => { const n = noise(u * 200, w * 200) * 22 + fbm(m(u) * 5, m(w) * 5) * 18; return [44 + n, 46 + n, 50 + n]; }, rx, ry),
  snowRoad: (rx, ry) => tex(512, (u, w) => { const d = Math.abs(u - .5), tr = [.12, .3, .2, .38].reduce((s, c, i) => s + Math.exp(-(((d - c + .02 * (noise(w * 6 + i * 9, i) - .5)) / .035) ** 2)), 0), n = fbm(m(u) * 12, m(w) * 12), k = clamp(tr * .8 * (.55 + n * .7) + (noise(w * 90, u * 40) - .6) * .25 * tr); return [lerp(226, 74, k) + n * 22, lerp(233, 80, k) + n * 22, lerp(243, 92, k) + n * 18]; }, rx, ry),
};
export const std = (o) => new THREE.MeshStandardMaterial({ roughness: .85, ...o });
export const glow = (c, k = 1) => new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k) });
export function box(w, h, d, mat, x = 0, y = 0, z = 0, parent) { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat); b.position.set(x, y, z); b.castShadow = b.receiveShadow = true; parent && parent.add(b); return b; }

// ---------- snow mountains: colour comes from slope, height and noise
export function terrain(h, x0, x1, z0, z1, nx, nz, { rockAmt = 1, seed = 0, flat = false } = {}) {
  const pos = [], col = [], idx = [], e = .6, up = new THREE.Vector3(), rock = [.16, .165, .19], snow = [.80, .86, .95];
  for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) { const x = lerp(x0, x1, i / nx), z = lerp(z0, z1, j / nz), y = h(x, z); pos.push(x, y, z);
    up.set(h(x - e, z) - h(x + e, z), 2 * e, h(x, z - e) - h(x, z + e)).normalize();
    const n = fbm(x * .35 + seed, z * .35, 4), k = clamp((.80 - up.y + (n - .47) * .75) * 5) * rockAmt; for (let c = 0; c < 3; c++) col.push(lerp(snow[c], rock[c] * (.7 + n), k)); }
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + 1, c = a + nx + 1, d = c + 1; idx.push(a, c, b, b, c, d); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx); g.computeVertexNormals();
  const me = new THREE.Mesh(g, std({ vertexColors: true, roughness: .95, flatShading: flat })); me.receiveShadow = true; return me; }

// ---------- conifers with snow
export function trees(list, parent) { const parts = [], snow = [], tr = new THREE.CylinderGeometry(.12, .2, 1.4, 5); tr.translate(0, .7, 0);
  for (let k = 0; k < 4; k++) { const r = 1.5 - k * .32, c = new THREE.ConeGeometry(r, 2.1, 7); c.rotateY(k); c.translate(0, 1.9 + k * 1.25, 0); parts.push(c); const s = new THREE.ConeGeometry(r * .8, 1.25, 7); s.rotateY(k); s.translate(.06, 2.42 + k * 1.25, .05); snow.push(s); }
  const A = new THREE.InstancedMesh(mergeGeometries([tr, ...parts]), std({ color: 0x1d3030 }), list.length), B = new THREE.InstancedMesh(mergeGeometries(snow), std({ color: 0xdfe9f5 }), list.length), M = new THREE.Matrix4(), q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0);
  list.forEach(([x, y, z, s], i) => { M.compose(new THREE.Vector3(x, y - .2, z), q.setFromAxisAngle(Y, i * 1.7), new THREE.Vector3(s, s * 1.15, s)); A.setMatrixAt(i, M); B.setMatrixAt(i, M); });
  A.castShadow = true; A.frustumCulled = B.frustumCulled = false; parent.add(A, B); }

// ---------- vehicles (front looks to -z), drawn as instances
const bx = (w, h, d, x, y, z, r = 0) => { const g = r ? new RoundedBoxGeometry(w, h, d, 2, r) : new THREE.BoxGeometry(w, h, d); g.translate(x, y, z); return g.index ? g.toNonIndexed() : g; };
const trap = (w, h, l0, l1, y, zc, tw = .86) => { const g = new THREE.BoxGeometry(w, h, 1, 1, 1, 1).toNonIndexed(), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const top = p.getY(i) > 0; p.setZ(i, p.getZ(i) * (top ? l1 : l0) + (top ? .12 : 0) + zc); if (top) p.setX(i, p.getX(i) * tw); p.setY(i, p.getY(i) + y); } g.computeVertexNormals(); return g; };
const wheel = (x, z, r) => { const g = new THREE.CylinderGeometry(r, r, .24, 16); g.rotateZ(Math.PI / 2); g.translate(x, r, z); return g.toNonIndexed(); };
const hub = (x, z, r) => { const g = new THREE.CylinderGeometry(r * .58, r * .58, .27, 10); g.rotateZ(Math.PI / 2); g.translate(x, r, z); return g.toNonIndexed(); };
const clean = (a) => mergeGeometries(a.map((g) => { g.deleteAttribute('uv'); return g; }));
function kit(type) {
  if (type === 'truck') { const w = [-1.05, 1.05], z = [-2.7, 1.6, 2.7]; return { body: clean([bx(2.4, 2.1, 1.9, 0, 1.75, -3, .12), bx(2.5, 2.3, 5.4, 0, 2.15, 1, .05), bx(2.3, .4, 7.6, 0, .75, 0)]),
    dark: clean([bx(2.1, .85, .1, 0, 2.2, -3.96), bx(2.44, .7, 1, 0, 2.2, -3.1), ...z.flatMap((q) => w.map((x) => wheel(x, q, .52)))]), trim: clean([bx(2.2, .35, .12, 0, 1.25, -3.97), bx(2.3, .5, 1.3, 0, 3.0, -3.1, .1), bx(2.54, .18, 5.42, 0, 1.6, 1), bx(2.54, .18, 5.42, 0, 2.8, 1), ...z.flatMap((q) => w.map((x) => hub(x, q, .52)))]),
    snow: clean([bx(2.3, .2, 5.2, 0, 3.38, 1, .09)]), head: clean([-.85, .85].map((x) => bx(.35, .28, .08, x, .95, -4.0))), tail: clean([-1, 1].map((x) => bx(.25, .25, .08, x, .95, 3.74))) }; }
  const van = type === 'van', suv = type === 'suv', L = van ? 5 : suv ? 4.5 : 3.8, W = van ? 1.95 : suv ? 1.85 : 1.65, H = van ? .95 : suv ? .82 : .66, r = suv ? .38 : .32, zs = [-L * .31, L * .31], ws = [-W / 2 + .1, W / 2 - .1], cy = .32 + H, ch = van ? 1.05 : suv ? .68 : .6, l0 = van ? 4.3 : suv ? 3.05 : 2.35, l1 = van ? 3.9 : suv ? 2.35 : 1.45, zc = van ? .22 : suv ? .5 : .28;
  return { body: clean([bx(W, H, L, 0, .32 + H / 2, 0, .16), bx(W * .84, .1, l1 + .12, 0, cy + ch, zc + .12, .04), ...[-1, 1].flatMap((s) => [bx(.05, ch, .12, s * W * .455, cy + ch / 2, zc + .15), bx(.2, .13, .1, s * (W / 2 + .1), cy + .12, zc - l0 * .4)])]),
    dark: clean([trap(W * .95, ch, l0, l1, cy + ch / 2, zc), bx(W * .7, .2, .06, 0, .62, -L / 2 - .005), bx(W + .02, .16, L * .96, 0, .34, 0, .05), ...zs.flatMap((z) => ws.map((x) => wheel(x, z, r)))]),
    trim: clean([bx(.5, .13, .05, 0, .5, -L / 2 - .02), bx(.5, .13, .05, 0, .62, L / 2 + .02), ...zs.flatMap((z) => ws.map((x) => hub(x, z, r)))]),
    snow: clean([bx(W * .8, .16, l1 * .96, 0, cy + ch + .1, zc + .12, .07), bx(W * .8, .09, L * .2, 0, cy + .02, -L * .37, .04)]),
    head: clean([-1, 1].map((s) => bx(.34, .17, .08, s * W * .35, .3 + H * .68, -L / 2 - .005))), tail: clean([-1, 1].map((s) => bx(.2, .26, .08, s * W * .4, .3 + H * .72, L / 2 + .005))) }; }
const kits = {};
export class Fleet { constructor(type, n, parent, { snow = false, shadow = true } = {}) { const k = kits[type] ||= kit(type), M = { body: std({ roughness: .32, metalness: .25 }), dark: std({ color: 0x0c1016, roughness: .18, metalness: .4 }), trim: std({ color: type === 'truck' ? 0xe0a92e : 0xb8bec8, roughness: .4, metalness: .5 }), snow: std({ color: 0xeaf1fa }), head: glow(0xfff0cc, 2.2), tail: glow(0xff2a18, 1.7) };
    this.m = {}; for (const q in k) { if (q === 'snow' && !snow) continue; const i = this.m[q] = new THREE.InstancedMesh(k[q], M[q], n); i.frustumCulled = false; i.castShadow = shadow && (q === 'body' || q === 'dark'); i.receiveShadow = q === 'body'; parent.add(i); } this.o = new THREE.Object3D(); }
  set(i, x, y, z, ry, c) { this.o.position.set(x, y, z); this.o.rotation.set(0, ry, 0); this.o.updateMatrix(); for (const q in this.m) { this.m[q].setMatrixAt(i, this.o.matrix); this.m[q].instanceMatrix.needsUpdate = true; } if (c !== undefined) { this.m.body.setColorAt(i, new THREE.Color(c)); this.m.body.instanceColor.needsUpdate = true; } } }
export const PAINT = [0xf2f4f6, 0xe9ecef, 0xd9dde2, 0x9aa3ad, 0x2b3440, 0x7c1f22, 0x1f3e66, 0xf2f4f6, 0x40464d, 0xb9512b];

// ---------- soft round particles; everything is computed from t
export class Puffs { constructor(n, parent, additive = false) { this.n = n; const g = this.g = new THREE.BufferGeometry(); this.p = new Float32Array(n * 3); this.c = new Float32Array(n * 4); this.s = new Float32Array(n); g.setAttribute('position', new THREE.BufferAttribute(this.p, 3)); g.setAttribute('col', new THREE.BufferAttribute(this.c, 4)); g.setAttribute('size', new THREE.BufferAttribute(this.s, 1));
    this.u = { H: { value: 1920 } }; const mt = new THREE.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, clipping: false, blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending,
      vertexShader: 'attribute vec4 col;attribute float size;varying vec4 v;uniform float H;void main(){v=col;vec4 q=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*q;gl_PointSize=min(700.,size*H*projectionMatrix[1][1]*.5/max(.1,-q.z));}',
      fragmentShader: 'varying vec4 v;void main(){float d=length(gl_PointCoord-.5)*2.;float a=smoothstep(1.,.15,d);if(a*v.a<.004)discard;gl_FragColor=vec4(v.rgb,v.a*a);}' });
    this.o = new THREE.Points(g, mt); this.o.frustumCulled = false; this.o.renderOrder = 5; parent.add(this.o); }
  put(i, x, y, z, s, r, g, b, a) { this.p[i * 3] = x; this.p[i * 3 + 1] = y; this.p[i * 3 + 2] = z; this.s[i] = s; this.c.set([r, g, b, a], i * 4); }
  done() { for (const k of ['position', 'col', 'size']) this.g.attributes[k].needsUpdate = true; } }
export class Snow { constructor(n, parent, size = .09) { this.q = new Puffs(n, parent); const r = seeded(7); this.b = Array.from({ length: n }, () => [r(), r(), r(), r()]); this.size = size; }
  // a box of flakes that wraps around the camera
  at(t, cam, R = 26, wind = 3, fall = 3.4, a = .85) { const w = (v, c) => c + ((((v - c) % R) + R * 1.5) % R) - R / 2; this.b.forEach(([x, y, z, k], i) => { const sp = .7 + k * .6; this.q.put(i, w(x * R + t * wind * sp + Math.sin(t * 1.3 + k * 40) * .5, cam.position.x), w(y * R - t * fall * sp, cam.position.y), w(z * R + t * wind * .4, cam.position.z), this.size * (.6 + k), 1, 1, 1, a * clamp((Math.hypot(this.q.p[i * 3] - cam.position.x, this.q.p[i * 3 + 1] - cam.position.y, this.q.p[i * 3 + 2] - cam.position.z) / R - .13) * 9)); }); this.q.done(); } }

// ---------- people
export function person(jacket, parent, helmet) { const g = new THREE.Group(), J = std({ color: jacket }), D = std({ color: 0x20242c }), S = std({ color: 0xb98262 }), cap = (r, l, mt) => { const q = new THREE.Mesh(new THREE.CapsuleGeometry(r, l, 4, 10), mt); q.castShadow = true; return q; };
  const b = cap(.19, .42, J); b.position.y = 1.12; g.add(b); const h = new THREE.Mesh(new THREE.SphereGeometry(.125, 14, 10), S); h.position.y = 1.58; g.add(h); const hr = new THREE.Mesh(new THREE.SphereGeometry(helmet ? .155 : .137, 14, 8, 0, 7, 0, 1.6), std({ color: helmet || 0x15100e })); hr.position.y = 1.6; g.add(hr);
  g.L = []; for (const [x, y, mt, r, l] of [[-.1, .82, D, .085, .62], [.1, .82, D, .085, .62], [-.25, 1.36, J, .06, .46], [.25, 1.36, J, .06, .46]]) { const p = new THREE.Group(); p.position.set(x, y, 0); const c = cap(r, l, mt); c.position.y = -l / 2 - r * .6; p.add(c); g.add(p); g.L.push(p); }
  g.run = (ph, k = .8) => { const s = Math.sin(ph); g.L[0].rotation.x = s * k; g.L[1].rotation.x = -s * k; g.L[2].rotation.x = -s * k; g.L[3].rotation.x = s * k; g.position.y = g.y0 + Math.abs(Math.cos(ph)) * .06 * k; }; g.y0 = 0; parent.add(g); return g; }

// ---------- the tunnel: 10.5 m wide horseshoe, and the 3.6 x 2.25 m escape passage under the road
export const TOP = -.5, PH = 2.25, PW = 3.6;
export function arch(hw = 5.25, cy = 1.4, ry = 5.2, n = 40) { const p = [[-hw, 0]]; for (let i = 0; i <= n; i++) { const a = Math.PI - Math.PI * i / n; p.push([Math.cos(a) * hw, cy + Math.sin(a) * ry]); } p.push([hw, 0]); return p; }
export function sweep(prof, z0, z1, mat, seg = 1, close = false) { const pos = [], uv = [], idx = [], P = close ? [...prof, prof[0]] : prof; let L = 0; const len = P.map((q, i) => L += i ? Math.hypot(q[0] - P[i - 1][0], q[1] - P[i - 1][1]) : 0);
  for (let j = 0; j <= seg; j++) { const z = lerp(z0, z1, j / seg); P.forEach((q, i) => { pos.push(q[0], q[1], z); uv.push(len[i] / 6, z / 6); }); } const n = P.length; for (let j = 0; j < seg; j++) for (let i = 0; i < n - 1; i++) { const a = j * n + i; idx.push(a, a + 1, a + n, a + 1, a + n + 1, a + n); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals(); mat.side = THREE.DoubleSide; const me = new THREE.Mesh(g, mat); me.receiveShadow = true; return me; }
export function tunnel(z0, z1, parent, { passage = true } = {}) { const g = new THREE.Group(), L = z0 - z1, mid = (z0 + z1) / 2; parent.add(g);
  g.add(sweep(arch(), z0, z1, std({ map: T.concrete(1, 1, 168) }), 12));
  const road = new THREE.Mesh(new THREE.PlaneGeometry(8, L), std({ map: T.asphalt(2, L / 4), roughness: .6 })); road.rotation.x = -Math.PI / 2; road.position.set(0, .01, mid); road.receiveShadow = true; g.add(road);
  for (const s of [-1, 1]) { box(1.25, .22, L, std({ color: 0x8d9095 }), s * 4.62, .11, mid, g); const e = box(.12, .015, L, glow(0xf2f2ea, .8), s * 3.8, .025, mid, g); e.castShadow = false; }
  const dn = Math.floor(L / 6), dash = new THREE.InstancedMesh(new THREE.BoxGeometry(.14, .015, 2.6), glow(0xffc93a, .9), dn), Ln = Math.floor(L / 3), led = new THREE.InstancedMesh(new THREE.BoxGeometry(.22, .1, 2), glow(0xfff1d6, 2.6), Ln * 2), M = new THREE.Matrix4();
  for (let i = 0; i < dn; i++) dash.setMatrixAt(i, M.makeTranslation(0, .025, z0 - 2 - i * 6)); for (let i = 0; i < Ln; i++) for (const s of [0, 1]) led.setMatrixAt(i * 2 + s, M.makeTranslation(s ? 3.1 : -3.1, 5.35, z0 - 1.5 - i * 3)); dash.frustumCulled = led.frustumCulled = false; g.add(dash, led);
  for (const s of [-1, 1]) box(.7, .1, L, std({ color: 0x5a6068, metalness: .5 }), s * 3.6, 5.5, mid, g);
  const ex = sign(256, 128, (c, w, h) => { c.fillStyle = '#06934a'; c.fillRect(0, 0, w, h); c.fillStyle = '#fff'; c.font = '800 74px Mukta'; c.textAlign = 'center'; c.fillText('EXIT ↓', w / 2, 90); }), exm = new THREE.MeshBasicMaterial({ map: ex, side: THREE.DoubleSide });
  for (let z = z0 - 8; z > z1; z -= 25) for (const s of [-1, 1]) { const e = new THREE.Mesh(new THREE.PlaneGeometry(1.1, .55), exm); e.position.set(s * 4.75, 2.4, z); e.rotation.y = -s * .9; g.add(e); box(.25, .9, .6, std({ color: 0xb3201c }), s * 5.05, 1.2, z - 9, g); }
  if (passage) { const pt = T.concrete(1, 1, 176), pm = new THREE.MeshBasicMaterial({ map: pt, color: 0x4a7560 }); g.add(sweep([[-PW / 2, TOP], [-PW / 2, TOP - PH], [PW / 2, TOP - PH], [PW / 2, TOP]], z0, z1, pm, 8, true));
    for (const s of [-1, 1]) { const q = box(.03, .09, L, glow(0x2dff8e, 1.25), s * (PW / 2 - .03), TOP - PH + .35, mid, g); q.castShadow = false; const p = box(.14, .14, L, std({ color: 0xa3271f }), s * (PW / 2 - .16), TOP - .2, mid, g); p.castShadow = false; }
    const n = Math.floor(L / 4), l2 = new THREE.InstancedMesh(new THREE.BoxGeometry(.5, .06, 1.2), glow(0xd8ffe8, 2), n); for (let i = 0; i < n; i++) l2.setMatrixAt(i, M.makeTranslation(0, TOP - .05, z0 - 2 - i * 4)); l2.frustumCulled = false; g.add(l2);
    const ar = sign(256, 96, (c, w, h) => { c.fillStyle = '#05783d'; c.fillRect(0, 0, w, h); c.fillStyle = '#eafff2'; c.font = '800 66px Mukta'; c.textAlign = 'center'; c.fillText('EXIT ➜', w / 2, 70); }), am = new THREE.MeshBasicMaterial({ map: ar });
    for (let z = z0 - 5; z > z1; z -= 9) for (const s of [-1, 1]) { const e = new THREE.Mesh(new THREE.PlaneGeometry(1.1, .42), am); e.position.set(s * (PW / 2 - .02), TOP - .95, z); e.rotation.y = -s * Math.PI / 2; g.add(e); } }
  return g; }
