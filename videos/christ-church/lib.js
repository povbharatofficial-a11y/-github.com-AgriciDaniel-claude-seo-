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

