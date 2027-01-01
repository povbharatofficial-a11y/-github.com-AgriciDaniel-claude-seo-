// light, air, sky and film: shared by everything in the picture
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
export { THREE, mergeGeometries };
export const { sin, cos, abs, min, max, floor, hypot, exp, PI, atan2, sqrt } = Math;
export const clamp = (x, a = 0, b = 1) => min(b, max(a, x)), step = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); }, mix = (a, b, t) => a + (b - a) * t;
export const h2 = (i, j) => { const s = sin(i * 127.1 + j * 311.7) * 43758.5453; return s - floor(s); }, hash = (i, k = 0) => h2(i * 1.37 + 3.1, k * 13.3 + 5.7);
export const V3 = (...a) => new THREE.Vector3(...a), C3 = (r, g, b) => new THREE.Color().setRGB(r, g, b, THREE.LinearSRGBColorSpace), HX = (h) => new THREE.Color(h);
const tl = new THREE.TextureLoader();
export const tex = async (f, srgb, rep) => { const t = await tl.loadAsync('data/' + f); t.anisotropy = 8; t.wrapS = t.wrapT = rep ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.flipY = false; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; };
export const NZ = await tex('noise.png', 0, 1);
export const U = { uT: { value: 0 }, uSun: { value: V3(0, 1, 0) }, uSunC: { value: C3(1, 1, 1) }, uFogC: { value: C3(1, 1, 1) }, uFogS: { value: C3(1, 1, 1) }, uFd: { value: .00004 }, uFh: { value: 1 }, uTop: { value: C3(0, 0, 0) }, uLow: { value: C3(0, 0, 0) }, uCl: { value: .5 }, uStar: { value: 0 }, uNight: { value: 0 }, uNz: { value: NZ }, uWind: { value: 1 }, uSnow: { value: 0 }, uHaze: { value: 0 }, uSeas: { value: new THREE.Vector4(0, 0, -1, .5) }, uSnH: { value: 1e5 }, uWet: { value: 0 }, uMist: { value: new THREE.Vector4(0, 0, 0, 1) } };
export const GL = `
uniform float uSnH, uT, uFd, uFh, uCl, uStar, uNight, uWind, uSnow, uHaze, uWet; uniform vec4 uSeas, uMist; uniform vec3 uSun, uSunC, uFogC, uFogS, uTop, uLow; uniform sampler2D uNz;
float vn(vec2 p){ return texture2D(uNz, p / 64.).g; }
float fb(vec2 p){ return texture2D(uNz, p / 64.).r; }
float h1(vec2 p){ p = fract(p * vec2(.1031, .1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float SNW(vec3 p){ return uSnow * smoothstep(-uSeas.w, uSeas.w, dot(p.xz, uSeas.xy) - uSeas.z + (fb(p.xz * .03) - .5) * uSeas.w * 1.6) + (uSnH > 9e4 ? 0. : smoothstep(-260., 260., p.y - uSnH + (fb(p.xz * .0031) - .5) * 700. + (fb(p.xz * .021) - .5) * 260.)) * (1. - uSnow); }
vec3 air(vec3 c, vec3 p){ vec3 v = p - cameraPosition; float d = length(v), h = clamp((p.y + 100.) / 3200., 0., 1.), f = 1. - exp(-pow(d * uFd, 1.12) * mix(1., .30, h) * uFh); f = max(f, uHaze * (1. - exp(-d / 420.)) * exp(-max(p.y - 40., 0.) / 160.)); if (uMist.y > 0.) { float m = exp(-max(p.y - uMist.x, 0.) / uMist.z) * (1. - exp(-d / uMist.w)) * uMist.y; m *= .45 + 1.1 * fb(p.xz * .012 + vec2(uT * .25, p.y * .02)); f = max(f, clamp(m, 0., .96)); } float g = pow(max(dot(v / d, uSun), 0.), 5.); return mix(c, uFogC + uFogS * g, clamp(f, 0., 1.)); }
`;
const C = THREE.ShaderChunk;
C.fog_pars_vertex = '#ifdef USE_FOG\nvarying vec3 vWP;\n#endif';
C.fog_vertex = `#ifdef USE_FOG
vec4 wpF = vec4(transformed, 1.);
#ifdef USE_INSTANCING
wpF = instanceMatrix * wpF;
#endif
vWP = (modelMatrix * wpF).xyz;
#endif`;
C.fog_pars_fragment = '#ifdef USE_FOG\nvarying vec3 vWP;\n#endif'; C.fog_fragment = '#ifdef USE_FOG\ngl_FragColor.rgb = air(gl_FragColor.rgb, vWP);\n#endif';
// M: a normal three.js material plus our air, small surface detail and light coming through cloth or leaves
let mid = 0;
export function M(o = {}, x = {}) {
  const K = x.std ? THREE.MeshStandardMaterial : x.basic ? THREE.MeshBasicMaterial : THREE.MeshLambertMaterial, m = new K(o), id = 'm' + mid++; m.customProgramCacheKey = () => id;
  m.onBeforeCompile = (s) => { Object.assign(s.uniforms, U, x.un || {}); s.vertexShader = 'uniform float uT, uWind;\n' + (x.vh || '') + '\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n' + (x.vs || '')); 
    s.fragmentShader = GL + (x.fh || '') + '\n' + s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n' + (x.grain ? `{ float q = min(length(vWP - cameraPosition) / 60., 1.); diffuseColor.rgb *= mix(${(1 - x.grain).toFixed(3)} + ${(2 * x.grain).toFixed(3)} * fb(vWP.xz * 1.7 + vWP.y * 2.3), 1., q * .7); }` : '') + (x.fs || ''))
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + (x.nm || ''))
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + (x.em || ''))
      .replace('#include <opaque_fragment>', (x.trans ? `{ vec3 sv = normalize((viewMatrix * vec4(uSun, 0.)).xyz); outgoingLight += diffuseColor.rgb * uSunC * (${x.trans.toFixed(3)} ) * (max(dot(-normal, sv), 0.) * .8 + .2 * pow(max(dot(normalize(vWP - cameraPosition), uSun), 0.), 6.)); }\n` : '') + (x.end || '') + '\n#include <opaque_fragment>'); };
  return m; }
// ---- sky
export function sky(scene) {
  const g = new THREE.SphereGeometry(1, 64, 40), m = new THREE.ShaderMaterial({ uniforms: U, side: THREE.BackSide, depthWrite: false, vertexShader: 'varying vec3 vD; void main(){ vD = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.); gl_Position = p.xyww; }',
    fragmentShader: GL + `varying vec3 vD;
    float dens(vec2 q){ return fb(q) * .62 + fb(q * 2.9 + 7.) * .27 + fb(q * 7.7 + 3.) * .14; }
    void main(){ vec3 v = normalize(vD); float y = max(v.y, 0.), g = max(dot(v, uSun), 0.); vec3 c = mix(uLow, uTop, pow(clamp(y * 1.35, 0., 1.), .52));
      c += uFogS * (pow(g, 5.) * .55 + pow(g, 40.) * 1.1); float disc = smoothstep(.99972, .99985, g); c += uSunC * disc * 7.;
      if (uStar > 0.) { vec2 s = vec2(atan(v.z, v.x) * 90., v.y * 110.); vec2 i = floor(s); float r = h1(i); vec2 o = fract(s) - .5 - (vec2(h1(i + 3.), h1(i + 9.)) - .5) * .7; c += uStar * step(.86, r) * smoothstep(.10, .0, length(o)) * (.3 + 2.2 * pow(h1(i + 5.), 5.)) * vec3(.85, .92, 1.1) * smoothstep(.03, .25, v.y); }
      vec2 q = v.xz / (v.y + .16) * 2.6 + uT * vec2(.030, .012); float e = smoothstep(.0, .10, v.y); float n = dens(q), lit = clamp((n - dens(q + uSun.xz * .16)) * 5. + .55, 0., 1.);
      float cov = smoothstep(.66 - .30 * uCl, .92 - .30 * uCl, n) * e; vec3 cc = mix(uFogC * .62 + uLow * .12, uSunC * .26 + uFogC * .55 + uFogS * pow(g, 3.) * .9, lit); c = mix(c, cc, cov * .88 * step(.001, uCl));
      float w = smoothstep(.50, .85, fb(q * vec2(.35, 1.3) + 20.)) * e * .30 * uCl; c = mix(c, uFogC * .9 + uSunC * .12, w); gl_FragColor = vec4(c, 1.); }` });
  const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.renderOrder = -5; scene.add(o); return o; }
// ---- film: glow, blur for the fast moves, colour
export function film(renderer) {
  const o = { type: THREE.HalfFloatType, depthBuffer: false }, mk = () => new THREE.WebGLRenderTarget(4, 4, o), A = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4, depthTexture: new THREE.DepthTexture(4, 4, THREE.FloatType) }), O = [mk(), mk()], B = [mk(), mk(), mk(), mk()], sc = new THREE.Scene(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), vs = 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }';
  const mat = (fs, un) => new THREE.ShaderMaterial({ uniforms: un, vertexShader: vs, fragmentShader: 'varying vec2 u; ' + fs, depthTest: false, depthWrite: false });
  const br = mat('uniform sampler2D t; uniform vec2 px; uniform float ex; void main(){ vec3 c = vec3(0); for (int i = -1; i < 3; i++) for (int j = -1; j < 3; j++) c += min(texture2D(t, u + px * (vec2(i, j) - .5) * 1.6).rgb, vec3(14.)); c *= ex / 16.; float l = max(c.r, max(c.g, c.b)); gl_FragColor = vec4(c * smoothstep(.85, 2.2, l), 1.); }', { t: { value: null }, px: { value: V3() }, ex: { value: 1 } });
  const bl = mat('uniform sampler2D t; uniform vec2 d; void main(){ vec3 c = texture2D(t, u).rgb * .16; float w = .16; for (int i = 1; i < 9; i++) { float g = exp(-float(i * i) / 26.) * .16; c += g * (texture2D(t, u + d * float(i)).rgb + texture2D(t, u - d * float(i)).rgb); w += 2. * g; } gl_FragColor = vec4(c / w, 1.); }', { t: { value: null }, d: { value: V3() } });
  // contact shadow: how much of the sky each point can see, measured from the depth of the picture
  const ZP = 'uniform sampler2D dp; uniform vec2 pr, nf; uniform vec2 px; float zv(vec2 q){ float d = texture2D(dp, q).r; return nf.x * nf.y / (nf.y - d * (nf.y - nf.x)); } vec3 vp(vec2 q){ float z = zv(q); return vec3((q * 2. - 1.) * pr * z, -z); }\n', oU = { dp: { value: null }, pr: { value: new THREE.Vector2() }, nf: { value: new THREE.Vector2() }, px: { value: new THREE.Vector2() } };
  const ao = mat(ZP + `void main(){ vec3 p = vp(u); float z = -p.z; if (z > 900.) { gl_FragColor = vec4(1., 900., 0., 1.); return; } vec3 l = vp(u - vec2(px.x, 0.)), r = vp(u + vec2(px.x, 0.)), a = vp(u - vec2(0., px.y)), b = vp(u + vec2(0., px.y)); vec3 dx = abs(l.z - p.z) < abs(r.z - p.z) ? p - l : r - p, dy = abs(a.z - p.z) < abs(b.z - p.z) ? p - a : b - p; vec3 n = normalize(cross(dx, dy)); float R = clamp(.30 + z * .035, .30, 9.), s = 0., rot = 6.283 * fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); vec2 k = R / (z * pr); k *= min(1., .16 / max(k.x, k.y));
    for (int i = 0; i < 18; i++) { float q = (float(i) + .5) / 18., g = float(i) * 2.39996 + rot; vec2 w = u + vec2(cos(g), sin(g)) * k * q; if (w.x < 0. || w.y < 0. || w.x > 1. || w.y > 1.) continue; vec3 d = vp(w) - p; float e = length(d); s += max(0., dot(d, n) / max(e, 1e-4) - .08) * smoothstep(R * 1.6, R * .4, e); } gl_FragColor = vec4(clamp(1. - s / 18. * 2.6, 0., 1.), z, 0., 1.); }`, oU);
  const ab = mat('uniform sampler2D t; uniform vec2 d; void main(){ vec2 c = texture2D(t, u).rg; float s = c.r, w = 1.; for (int i = -3; i <= 3; i++) { if (i == 0) continue; vec2 q = texture2D(t, u + d * float(i)).rg; float k = exp(-abs(q.g - c.g) / (c.g * .02 + .02)); s += q.r * k; w += k; } gl_FragColor = vec4(s / w, c.g, 0., 1.); }', { t: { value: null }, d: { value: new THREE.Vector2() } });
  const F = { tO: { value: null }, uAo: { value: 1 }, t: { value: null }, g1: { value: null }, g2: { value: null }, uB: { value: new THREE.Vector2() }, uZ: { value: 0 }, uEx: { value: 1 }, uSat: { value: 1.12 }, uFl: { value: 0 }, uFc: { value: C3(1, 1, 1) }, uGlow: { value: .5 }, uVig: { value: .22 }, uTint: { value: C3(1, 1, 1) } };
  const fin = mat(`uniform sampler2D t, g1, g2, tO; uniform float uAo; uniform vec2 uB; uniform float uZ, uEx, uSat, uFl, uGlow, uVig; uniform vec3 uFc, uTint;
    vec3 aces(vec3 x){ x = mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777) * x; x = (x * (x + .0245786) - .000090537) / (x * (.983729 * x + .4329510) + .238081); return clamp(mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602) * x, 0., 1.); }
    void main(){ vec3 c = vec3(0); float b = length(uB) + abs(uZ); if (b > .002) { float j = fract(sin(dot(u, vec2(12.9898, 78.233))) * 43758.5453); for (int i = 0; i < 18; i++) { float k = (float(i) + j) / 18. - .5; vec2 q = u + uB * k; q = .5 + (q - .5) * (1. + uZ * k); q = abs(q); q = 1. - abs(1. - q); c += min(texture2D(t, q).rgb, vec3(9.)); } c /= 18.; } else c = texture2D(t, u).rgb; { vec2 o = texture2D(tO, u).rg; float l = max(c.r, max(c.g, c.b)) * uEx; c *= mix(1., pow(o.r, 1.35), uAo * exp(-o.g / 420.) * (1. - .75 * smoothstep(.9, 2.4, l))); }
      c = (c * uEx + (texture2D(g1, u).rgb * .6 + texture2D(g2, u).rgb * .8) * uGlow) * uTint; vec2 r = (u - .5) * vec2(.8, 1.); c *= 1. - uVig * smoothstep(.22, .75, length(r)); c = aces(c * 1.55); float l = dot(c, vec3(.2126, .7152, .0722)); c = max(mix(vec3(l), c, uSat), 0.); c = pow(c, vec3(1. / 2.2)); c = mix(c, uFc, uFl); gl_FragColor = vec4(c, 1.); }`, F);
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), fin); quad.frustumCulled = false; sc.add(quad); let w = 0, h = 0;
  const pass = (m, to) => { quad.material = m; renderer.setRenderTarget(to); renderer.render(sc, cam); };
  return { F, render(scene, camera) { const s = renderer.getDrawingBufferSize(new THREE.Vector2()); if (s.x !== w || s.y !== h) { w = s.x; h = s.y; A.setSize(w, h); B[0].setSize(w >> 2, h >> 2); B[1].setSize(w >> 2, h >> 2); B[2].setSize(w >> 4, h >> 4); B[3].setSize(w >> 4, h >> 4); O.forEach((o) => o.setSize(w >> 1, h >> 1)); }
    renderer.setRenderTarget(A); renderer.clear(); renderer.render(scene, camera); const th = Math.tan(camera.fov * Math.PI / 360); oU.dp.value = A.depthTexture; oU.pr.value.set(th * camera.aspect, th); oU.nf.value.set(camera.near, camera.far); oU.px.value.set(2 / w, 2 / h); pass(ao, O[0]); ab.uniforms.t.value = O[0].texture; ab.uniforms.d.value.set(2 / w, 0); pass(ab, O[1]); ab.uniforms.t.value = O[1].texture; ab.uniforms.d.value.set(0, 2 / h); pass(ab, O[0]); F.tO.value = O[0].texture; br.uniforms.ex.value = F.uEx.value; br.uniforms.t.value = A.texture; br.uniforms.px.value.set(1 / w, 1 / h, 0); pass(br, B[0]);
    const bb = (i, j, k) => { bl.uniforms.t.value = B[i].texture; bl.uniforms.d.value.set(k / B[i].width, 0, 0); pass(bl, B[j]); bl.uniforms.t.value = B[j].texture; bl.uniforms.d.value.set(0, k / B[j].height, 0); pass(bl, B[i]); };
    bb(0, 1, 1); bl.uniforms.t.value = B[0].texture; bl.uniforms.d.value.set(0, 0, 0); pass(bl, B[2]); bb(2, 3, 1.2); F.t.value = A.texture; F.g1.value = B[0].texture; F.g2.value = B[2].texture; pass(fin, null); } }; }
// ---- small builders: every prop is boxes, tubes and sheets joined into one mesh with its own colours
export class Kit { constructor() { this.g = []; }
  add(geo, col, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, s = 1) { let g = geo.index ? geo.toNonIndexed() : geo.clone(); for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k); if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2)); const m = new THREE.Matrix4().compose(V3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz, 'YXZ')), typeof s === 'number' ? V3(s, s, s) : V3(...s)); g.applyMatrix4(m); const c = HX(col), n = g.attributes.position.count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) { a[i * 3] = c.r; a[i * 3 + 1] = c.g; a[i * 3 + 2] = c.b; } g.setAttribute('color', new THREE.BufferAttribute(a, 3)); g.morphAttributes = {}; this.g.push(g); return this; }
  box(w, h, d, col, x, y, z, rx, ry, rz) { return this.add(new THREE.BoxGeometry(w, h, d), col, x, y, z, rx, ry, rz); }
  cyl(r, h, col, x, y, z, rx, ry, rz, r2 = r, n = 10) { return this.add(new THREE.CylinderGeometry(r2, r, h, n), col, x, y, z, rx, ry, rz); }
  bar(a, b, r, col, n = 7) { const A = V3(...a), B = V3(...b), d = B.clone().sub(A), L = d.length(), g = new THREE.CylinderGeometry(r, r, L, n); g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(V3(0, 1, 0), d.normalize())); A.add(B).multiplyScalar(.5); return this.add(g, col, A.x, A.y, A.z); }
  quad(a, b, c, d, col) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([...a, ...b, ...c, ...a, ...c, ...d], 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1], 2)); g.computeVertexNormals(); return this.add(g, col); }
  done() { const g = mergeGeometries(this.g); this.g = []; return g; } }
export const PAINT = M({ vertexColors: true, side: THREE.DoubleSide }, { grain: .16 }), GLOSS = M({ vertexColors: true, roughness: .28, metalness: .15, side: THREE.DoubleSide }, { std: 1 });
export const canvas = (w, h, f, srgb = 1) => { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
export const mesh = (g, m, x = 0, y = 0, z = 0, ry = 0, sh = 1) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.rotation.y = ry; o.castShadow = !!sh; o.receiveShadow = true; return o; };

export const sign = Math.sign;
