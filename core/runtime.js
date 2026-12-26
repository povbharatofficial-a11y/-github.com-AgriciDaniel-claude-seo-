// Scene runtime: every frame is a pure function of time. Exposes window.V and window.__scene.
(() => {
  const cfg = window.__CONFIG;
  const root = document.getElementById('root');
  const errors = [], frameFns = [], timelines = [], waits = [];
  const note = (e) => { const m = String((e && e.stack) || e); if (!errors.includes(m)) errors.push(m); };
  addEventListener('error', (e) => note(e.error || e.message));
  addEventListener('unhandledrejection', (e) => note(e.reason));

  const width = innerWidth, height = innerHeight, unit = Math.min(width, height) / 1080;
  document.documentElement.style.setProperty('--u', unit + 'px');
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, p) => a + (b - a) * p;

  // ---- easing
  const ease = { linear: (p) => p };
  const pow = { Quad: 2, Cubic: 3, Quart: 4, Quint: 5 };
  const base = {
    Expo: (p) => (p <= 0 ? 0 : p >= 1 ? 1 : 2 ** (10 * p - 10)),
    Sine: (p) => 1 - Math.cos((p * Math.PI) / 2),
    Circ: (p) => 1 - Math.sqrt(1 - p * p),
    Back: (p) => 2.70158 * p ** 3 - 1.70158 * p * p,
  };
  for (const k in pow) base[k] = (p) => p ** pow[k];
  for (const k in base) {
    const f = base[k];
    ease['in' + k] = f;
    ease['out' + k] = (p) => 1 - f(1 - p);
    ease['inOut' + k] = (p) => (p < 0.5 ? f(2 * p) / 2 : 1 - f(2 - 2 * p) / 2);
  }
  ease.outElastic = (p) => (p <= 0 ? 0 : p >= 1 ? 1 : 2 ** (-10 * p) * Math.sin(((p * 10 - 0.75) * 2 * Math.PI) / 3) + 1);
  ease.spring = ease.outElastic;
  const easing = (e) => (typeof e === 'function' ? e : ease[e] || ease.outCubic);

  // ---- seeded random and a virtual clock, so stray calls stay deterministic
  const makeRand = (seed) => { let s = seed >>> 0; return () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
  const rand = makeRand(cfg.seed || 1);
  let now = 0;
  Math.random = rand; Date.now = () => now * 1000; performance.now = () => now * 1000;
  window.fetch = () => Promise.reject(new Error('scenes have no network'));

  // ---- elements
  const SVG = new Set('svg g path circle ellipse rect line polyline polygon text tspan defs mask clipPath linearGradient radialGradient stop'.split(' '));
  function el(sel, attrs = {}, ...kids) {
    const tag = sel.match(/^[a-zA-Z0-9]+/)[0];
    const n = SVG.has(tag) ? document.createElementNS('http://www.w3.org/2000/svg', tag) : document.createElement(tag);
    for (const m of sel.matchAll(/([.#])([\w-]+)/g)) m[1] === '.' ? n.classList.add(m[2]) : (n.id = m[2]);
    for (const [k, v] of Object.entries(attrs)) {
      if (v == null) continue;
      if (k === 'parent') v.appendChild(n);
      else if (k === 'text') n.textContent = v;
      else if (k === 'html') n.innerHTML = v;
      else if (k === 'class') n.setAttribute('class', v);
      else if (k === 'style') typeof v === 'string' ? (n.style.cssText = v) : Object.assign(n.style, v);
      else n.setAttribute(k, v);
    }
    n.append(...kids.flat());
    return n;
  }

  // ---- timeline
  const TF = { x: 'px', y: 'px', z: 'px', xPercent: '%', yPercent: '%', scale: '', scaleX: '', scaleY: '', rotate: 'deg', rotateX: 'deg', rotateY: 'deg', skewX: 'deg', skewY: 'deg' };
  const TFN = { x: 'translateX', y: 'translateY', z: 'translateZ', xPercent: 'translateX', yPercent: 'translateY' };
  const UNITLESS = new Set(['opacity', 'zIndex', 'fontWeight', 'lineHeight', 'fillOpacity', 'strokeOpacity', 'flexGrow']);
  const isColor = (v) => typeof v === 'string' && CSS.supports('color', v);
  const probe = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const rgba = (c) => { probe.clearRect(0, 0, 1, 1); probe.fillStyle = c; probe.fillRect(0, 0, 1, 1); return [...probe.getImageData(0, 0, 1, 1).data]; };
  function mix(a, b, p) {
    if (typeof a === 'number' && typeof b === 'number') return lerp(a, b, p);
    if (isColor(a) && isColor(b)) { const x = rgba(a), y = rgba(b); return `rgba(${[0, 1, 2].map((i) => Math.round(lerp(x[i], y[i], p)))},${lerp(x[3], y[3], p) / 255})`; }
    const na = String(a).match(/-?[\d.]+/g) || []; let i = 0;
    return String(b).replace(/-?[\d.]+/g, (m) => lerp(parseFloat(na[i++] ?? m), parseFloat(m), p));
  }
  const store = new Map(); // element -> { base transform, props }
  const stateOf = (n) => { if (!store.has(n)) { const t = n.style.transform || getComputedStyle(n).transform; store.set(n, { base: t === 'none' ? '' : t, tf: {}, tracks: {} }); } return store.get(n); };
  function initial(n, k) {
    if (k in TF) return k.startsWith('scale') ? 1 : 0;
    if (k === 'text') return parseFloat(n.textContent) || 0;
    if (k === 'draw') return 1;
    if (k.startsWith('attr:')) return parseFloat(n.getAttribute(k.slice(5))) || 0;
    const v = k.startsWith('--') ? getComputedStyle(n).getPropertyValue(k) : getComputedStyle(n)[k];
    return /^-?[\d.]+(px)?$/.test(v) ? parseFloat(v) : v;
  }
  const format = (n, d = 0, sep = true) => { const [i, f] = Math.abs(n).toFixed(d).split('.'); return (n < 0 && +n.toFixed(d) ? '-' : '') + (sep ? i.replace(/\B(?=(\d{3})+$)/g, ',') : i) + (f ? '.' + f : ''); };
  function apply(n, st, k, v, o) {
    if (k in TF) st.tf[k] = v;
    else if (k === 'text') n.textContent = o.format ? o.format(v) : (o.prefix || '') + format(v, o.decimals || 0, o.separator !== false) + (o.suffix || '');
    else if (k === 'draw') { const L = n.getTotalLength(); n.style.strokeDasharray = L; n.style.strokeDashoffset = L * (1 - v); }
    else if (k.startsWith('attr:')) n.setAttribute(k.slice(5), v);
    else if (k.startsWith('--')) n.style.setProperty(k, v);
    else n.style[k] = typeof v === 'number' && !UNITLESS.has(k) ? v + 'px' : v;
  }
  const META = new Set(['decimals', 'prefix', 'suffix', 'separator', 'format']);
  function timeline() {
    let end = 0; const calls = [];
    const add = (target, from, to, opts = {}) => {
      if (typeof opts === 'number') opts = { at: opts };
      const { at = end, dur = 0.6, stagger = 0 } = opts, fn = easing(opts.ease || 'outCubic');
      const list = typeof target === 'string' ? [...root.querySelectorAll(target)] : target instanceof Element ? [target] : [...target];
      list.forEach((n, i) => {
        const st = stateOf(n), t0 = at + i * stagger;
        for (const k of new Set([...Object.keys(from || {}), ...Object.keys(to || {})])) {
          if (META.has(k)) continue;
          (st.tracks[k] ||= []).push({ t0, dur, fn, from: from?.[k], to: to?.[k], opts: to || {}, init: initial(n, k) });
          st.tracks[k].sort((a, b) => a.t0 - b.t0);
        }
        end = Math.max(end, t0 + dur);
      });
      return api;
    };
    const api = {
      to: (t, p, o) => add(t, null, p, o), from: (t, p, o) => add(t, p, null, o), fromTo: (t, a, b, o) => add(t, a, b, o),
      set: (t, p, at = 0) => add(t, null, p, { at, dur: 0 }), call: (fn, at = 0) => { calls.push({ fn, at }); return api; }, duration: () => end, calls,
    };
    timelines.push(api);
    return api;
  }
  function valueAt(track, t) {
    let prev = track[0].init, tw = null;
    for (const x of track) { if (x.t0 > t) break; if (tw) prev = tw.to ?? tw.init; tw = x; }
    if (!tw) return [track[0].from ?? track[0].init, track[0].opts];
    const p = tw.dur ? clamp((t - tw.t0) / tw.dur, 0, 1) : 1;
    return [mix(tw.from ?? prev, tw.to ?? tw.init, tw.fn(p)), tw.opts];
  }

  // ---- word timings
  const words = cfg.words || [];
  const norm = (s) => String(s).toLowerCase().normalize('NFKD').replace(/[^\p{L}\p{N}]/gu, '');
  function wordIndex(phrase, after = 0) {
    const q = String(phrase).split(/[\s]+/).map(norm).filter(Boolean);
    for (const eq of [(a, b) => a === b, (a, b) => a.startsWith(b)])
      for (let i = 0; q.length && i + q.length <= words.length; i++)
        if (words[i].start >= after && q.every((w, j) => eq(norm(words[i + j].word), w))) return i;
    return -1;
  }
  const find = (p, a = 0) => { const i = wordIndex(p, a); return i < 0 ? null : words[i].start; };
  const findEnd = (p, a = 0) => { const i = wordIndex(p, a); return i < 0 ? null : words[i + String(p).trim().split(/\s+/).length - 1].end; };

  const V = window.V = {
    duration: cfg.duration, width, height, unit, words, narration: cfg.narration || '',
    orientation: width === height ? 'square' : width > height ? 'landscape' : 'portrait',
    isPortrait: height > width, isLandscape: width > height, isSquare: width === height,
    s: (v) => v * unit, time: () => now, el, clamp, lerp, ease, easing, format, timeline, find, findEnd, wordIndex,
    $: (s, c = root) => c.querySelector(s), $$: (s, c = root) => [...c.querySelectorAll(s)],
    at: (p, a = 0) => { const t = find(p, a); if (t == null) { note(`word not found in narration: "${p}"`); return a; } return t; },
    map: (v, a, b, c, d) => lerp(c, d, (v - a) / (b - a)),
    progress: (t, a, b, e = 'linear') => easing(e)(clamp((t - a) / (b - a || 1e-9), 0, 1)),
    rand, makeRand, random: (a, b) => lerp(a, b, rand()), randInt: (a, b) => Math.floor(lerp(a, b + 1, rand())), pick: (a) => a[Math.floor(rand() * a.length)],
    onFrame: (fn) => frameFns.push(fn), wait: (p) => waits.push(p), error: note,
    fit(n, { min = 8, maxWidth, maxHeight } = {}) {
      if (typeof n === 'string') n = V.$(n);
      let fs = parseFloat(getComputedStyle(n).fontSize);
      const over = () => n.scrollWidth > (maxWidth ?? n.clientWidth) + 1 || n.scrollHeight > (maxHeight ?? Infinity) + 1;
      while (over() && fs > min) n.style.fontSize = (fs *= 0.96) + 'px';
    },
  };

  function seek(t) {
    now = t;
    for (const [n, st] of store) {
      for (const k in st.tracks) { const [v, o] = valueAt(st.tracks[k], t); try { apply(n, st, k, v, o); } catch (e) { note(e); } }
      const tf = Object.keys(TF).filter((k) => k in st.tf).map((k) => `${TFN[k] || k}(${st.tf[k]}${TF[k]})`).join(' ');
      if (tf) n.style.transform = `${st.base} ${tf}`;
    }
    for (const tl of timelines) for (const c of tl.calls) if (t >= c.at) try { c.fn(t); } catch (e) { note(e); }
    for (const f of frameFns) try { f(t); } catch (e) { note(e); }
  }

  window.__scene = {
    duration: cfg.duration, errors, seek, ready: null,
    boot(build) {
      this.ready = document.fonts.load('10px Anton').then(() => document.fonts.ready).then(async () => {
        const S = (window.SceneStyle ||= {});
        try { build(V, S, root); } catch (e) { note(e); if (S.fallback) { root.replaceChildren(); S.fallback(root, V.narration); } }
        await Promise.all(waits);
        seek(0);
      });
    },
  };
})();
