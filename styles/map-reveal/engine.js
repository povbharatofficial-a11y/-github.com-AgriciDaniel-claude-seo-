// Map Reveal engine: one continuous world (Web Mercator) with real relief, a tilted camera, and word-synced overlays.
// A scene is data: S.render('map', root, { camera, layers, headline, kicker, stat, note }). See SKILL.md.
(() => {
  const S = (window.SceneStyle = {}), A = window.__ASSETS;
  const COLORS = { red: '#FF2A1A', yellow: '#FFE600', cyan: '#2BD4FF', green: '#3BE06A', orange: '#FF8A1E', white: '#FFFFFF' };
  const col = (c) => COLORS[c] || c || COLORS.red;
  const D = Math.PI / 180;
  const merc = ([lon, lat]) => [lon, -Math.asinh(Math.tan(lat * D)) / D]; // x right, y down, in degrees at the equator
  const PLACES = S.places = {
    siliguri: [88.43, 26.71], neck: [88.33, 26.55], 'nepal-edge': [88.145, 26.662], 'bangladesh-edge': [88.354, 26.579],
    nepal: [87.0, 27.0], bangladesh: [89.4, 24.6], bhutan: [90.4, 27.45], northeast: [93.6, 26.2], india: [80.5, 21.5],
    kolkata: [88.36, 22.57], parbatipur: [88.92, 25.66], lalmonirhat: [89.45, 25.92], guwahati: [91.74, 26.18],
    kishanganj: [87.95, 26.1], alipurduar: [89.53, 26.49], fakiragram: [90.2, 26.37],
    doklam: [88.92, 27.3], dumdangi: [88.17, 26.37], bagdogra: [88.32, 26.69],
  };
  const at2 = (p) => { const q = Array.isArray(p) ? p : PLACES[p]; if (!q) throw new Error('unknown place: ' + p); return merc(q); };
  // "Cut", "Cut-0.2", "again#5" (search after 5 s) or plain seconds
  const time = (v, d = 0) => {
    if (v == null) return d;
    if (typeof v === 'number') return v;
    const m = v.match(/^(.*?)(?:#([\d.]+))?([+-][\d.]+)?$/);
    return Math.max(0, V.at(m[1], +(m[2] || 0)) + +(m[3] || 0));
  };

  const relief = {};
  const loadRelief = () => { for (const n of ['wide', 'mid', 'close']) { const im = new Image(); im.src = A[`relief-${n}.jpg`]; relief[n] = im; V.wait(im.decode()); } };

  // ---- camera: span = degrees of longitude across the short side of the frame
  function camera(keys) {
    const ks = keys.map((k) => ({ t: time(k.at), dur: k.dur ?? 1.6, c: at2(k.place), span: k.span, ease: k.ease || 'inOutCubic' }));
    return (t) => {
      let cur = { x: ks[0].c[0], y: ks[0].c[1], span: ks[0].span };
      for (const k of ks.slice(1)) {
        if (t <= k.t) break;
        const p = V.progress(t, k.t, k.t + k.dur, k.ease), span = cur.span * (k.span / cur.span) ** p;
        const q = Math.abs(k.span / cur.span - 1) > 0.02 ? (span - cur.span) / (k.span - cur.span) : p; // keep pan and zoom in step
        cur = { x: V.lerp(cur.x, k.c[0], q), y: V.lerp(cur.y, k.c[1], q), span };
      }
      cur.span *= 1 - 0.035 * (t / V.duration); // never quite still
      return cur;
    };
  }

  S.render = (id, root, props) => {
    if (id !== 'map') throw new Error('unknown template: ' + id);
    const { width: W, height: H, unit: u } = V, geoIdx = A['relief.json'], geo = A['geo.json'];
    loadRelief();
    // the relief canvas is larger than the frame so the tilt never shows an edge
    const TILT = 20 * D, P = 2.4 * H, CW = Math.ceil(W * 1.5), CH = Math.ceil(H * 1.5);
    const mapC = V.el('canvas.mr-map', { parent: root, width: CW, height: CH });
    mapC.style.cssText = `left:${(W - CW) / 2}px;top:${(H - CH) / 2}px;width:${CW}px;height:${CH}px;transform:perspective(${P}px) rotateX(${TILT}rad)`;
    V.el('div.mr-vig', { parent: root });
    const over = V.el('canvas.mr-over', { parent: root, width: W, height: H });
    const m = mapC.getContext('2d', { alpha: false }), o = over.getContext('2d');
    const cam = camera(props.camera);
    const shakes = (props.shake || []).map((x) => time(x));
    let c, ppd, sx, sy;
    const flat = (p) => [(p[0] - c.x) * ppd, (p[1] - c.y) * ppd];
    const proj = (p) => { const [x, y] = flat(p), k = P / (P - y * Math.sin(TILT)); return [W / 2 + x * k + sx, H / 2 + y * Math.cos(TILT) * k + sy]; };

    const layers = (props.layers || []).map((l) => {
      const L = { ...l, t: time(l.at), end: l.end == null ? Infinity : time(l.end), dur: l.dur ?? 0.8, c: col(l.color) };
      if (l.geo) L.rings = geo[l.geo].map((r) => r.map(merc));
      if (l.place) L.p = at2(l.place);
      if (l.stops) { L.pts = l.stops.map(at2); L.seg = L.pts.map((q, i) => (i ? Math.hypot(q[0] - L.pts[i - 1][0], q[1] - L.pts[i - 1][1]) : 0)); L.len = L.seg.reduce((a, b) => a + b); L.cut = l.cutAt == null ? Infinity : time(l.cutAt); }
      if (l.from) { L.a = at2(l.from); L.b = at2(l.to); }
      return L;
    });
    const path = (ctx, pts, map) => { ctx.beginPath(); pts.forEach((q, i) => ctx[i ? 'lineTo' : 'moveTo'](...map(q))); };
    const outlined = (txt, x, y, size, fill, align = 'center', font = 'Anton') => {
      o.font = `${font === 'Inter' ? '800 ' : ''}${size}px ${font}, Impact, sans-serif`; o.textAlign = align; o.textBaseline = 'middle'; o.lineJoin = 'round';
      o.strokeStyle = '#060a14'; o.lineWidth = size * 0.2; o.strokeText(txt, x, y); o.fillStyle = fill; o.fillText(txt, x, y);
    };
    const draw = {
      area(l, t, a) {
        const p = V.progress(t, l.t, l.t + l.dur, 'outCubic'), beat = 0.5 + 0.5 * Math.sin((t - l.t) * 4);
        for (const r of l.rings) {
          path(m, r, (q) => { const [x, y] = flat(q); return [x + CW / 2, y + CH / 2]; }); m.closePath();
          m.globalAlpha = a * p * (0.42 + 0.08 * beat); m.fillStyle = l.c; m.fill();
          m.globalAlpha = a * p; m.lineJoin = 'round'; m.strokeStyle = 'rgba(6,10,20,.8)'; m.lineWidth = 11 * u; m.stroke(); m.strokeStyle = l.c; m.lineWidth = 5 * u; m.stroke();
        }
        m.globalAlpha = 1;
      },
      border(l, t, a) {
        const p = V.progress(t, l.t, l.t + l.dur, 'inOutQuad');
        path(o, l.rings[0].slice(0, Math.max(2, Math.ceil(l.rings[0].length * p))), proj);
        o.lineJoin = 'round'; o.strokeStyle = '#060a14'; o.lineWidth = 18 * u; o.stroke(); o.strokeStyle = l.c; o.lineWidth = 9 * u; o.stroke();
      },
      ring(l, t) {
        const [x, y] = proj(l.p), p = V.progress(t, l.t, l.t + 0.5, 'outBack'), r = (l.r || 90) * u;
        for (let i = 0; i < 2; i++) { const k = ((t - l.t) * 0.7 + i / 2) % 1; o.globalAlpha *= 1 - k; o.beginPath(); o.arc(x, y, r * (0.7 + k * 1.1), 0, 7); o.strokeStyle = l.c; o.lineWidth = 7 * u; o.stroke(); o.globalAlpha /= 1 - k || 1; }
        o.beginPath(); o.arc(x, y, r * 0.62 * p, 0, 7); o.lineWidth = 12 * u; o.strokeStyle = l.c; o.stroke();
        o.beginPath(); o.arc(x, y, 13 * u * p, 0, 7); o.fillStyle = '#fff'; o.fill();
      },
      label(l, t) {
        const [x, y] = proj(l.p), p = V.progress(t, l.t, l.t + 0.45, 'outBack'), size = (l.size || 62) * u * p;
        const X = x + (l.dx || 0) * u, Y = y + (l.dy || 0) * u;
        if (l.dot) { o.beginPath(); o.arc(x, y, 12 * u, 0, 7); o.fillStyle = '#fff'; o.fill(); o.lineWidth = 6 * u; o.strokeStyle = '#060a14'; o.stroke(); }
        if (size > 1) outlined(l.text.toUpperCase(), X, Y, size, l.color ? l.c : '#fff', l.align);
      },
      measure(l, t) {
        const p = V.progress(t, l.t, l.t + l.dur, 'outCubic'), a = proj(l.a), b0 = proj(l.b), b = [V.lerp(a[0], b0[0], p), V.lerp(a[1], b0[1], p)];
        const L = Math.hypot(b0[0] - a[0], b0[1] - a[1]) || 1, n = [-(b0[1] - a[1]) / L * 34 * u, (b0[0] - a[0]) / L * 34 * u];
        for (const [c1, w] of [['#060a14', 22], [l.c, 11]]) {
          o.strokeStyle = c1; o.lineWidth = w * u; o.lineCap = 'round'; o.beginPath(); o.moveTo(...a); o.lineTo(...b);
          for (const q of [a, b]) { o.moveTo(q[0] - n[0], q[1] - n[1]); o.lineTo(q[0] + n[0], q[1] + n[1]); } o.stroke();
        }
        if (l.text) outlined(l.text, (a[0] + b0[0]) / 2 + (l.dx || 0) * u, (a[1] + b0[1]) / 2 + (l.dy || 0) * u, (l.size || 110) * u * V.progress(t, l.t, l.t + 0.5, 'outBack') + 0.01, '#fff');
      },
      cut(l, t) { // red slash through a place
        const [x, y] = proj(l.p), p = V.progress(t, l.t, l.t + 0.18, 'outQuad'), r = (l.r || 330) * u;
        const x0 = x - r * 0.62, y0 = y - r; o.lineCap = 'round';
        for (const [c1, w] of [['#060a14', 46], [l.c, 28]]) { o.beginPath(); o.moveTo(x0, y0); o.lineTo(V.lerp(x0, x + r * 0.62, p), V.lerp(y0, y + r, p)); o.strokeStyle = c1; o.lineWidth = w * u; o.stroke(); }
      },
      route(l, t) {
        const walk = (f) => { let d = l.len * f; const pts = [l.pts[0]]; for (let i = 1; i < l.pts.length; i++) { const k = Math.min(1, d / l.seg[i]); pts.push([V.lerp(l.pts[i - 1][0], l.pts[i][0], k), V.lerp(l.pts[i - 1][1], l.pts[i][1], k)]); d -= l.seg[i]; if (d <= 0) break; } return pts; };
        const pts = walk(V.progress(t, l.t, l.t + l.dur, 'inOutSine')), dead = t > l.cut;
        path(o, pts, proj); o.lineCap = o.lineJoin = 'round';
        o.strokeStyle = '#060a14'; o.lineWidth = 24 * u; o.stroke();
        o.strokeStyle = dead ? '#7b8494' : l.c; o.lineWidth = 13 * u; o.setLineDash(l.style === 'solid' ? [] : [30 * u, 26 * u]); o.lineDashOffset = l.style === 'solid' || dead ? 0 : -t * 60 * u; o.stroke(); o.setLineDash([]);
        l.pts.slice(0, pts.length).forEach((q) => { const [x, y] = proj(q); o.beginPath(); o.arc(x, y, 13 * u, 0, 7); o.fillStyle = '#fff'; o.fill(); o.lineWidth = 6 * u; o.strokeStyle = '#060a14'; o.stroke(); });
        if (!dead) { const [x, y] = proj(pts[pts.length - 1]); o.beginPath(); o.arc(x, y, (22 + 4 * Math.sin(t * 9)) * u, 0, 7); o.fillStyle = l.c; o.fill(); o.lineWidth = 8 * u; o.strokeStyle = '#fff'; o.stroke(); }
      },
    };

    V.onFrame((t) => {
      c = cam(t); ppd = Math.min(W, H) / c.span; sx = sy = 0;
      for (const s of shakes) if (t >= s && t < s + 0.5) { const k = (1 - (t - s) / 0.5) ** 2 * 26 * u; sx += Math.sin(t * 95) * k; sy += Math.cos(t * 83) * k; }
      mapC.style.translate = `${sx}px ${sy}px`;
      m.globalAlpha = 1; m.fillStyle = '#061a3c'; m.fillRect(0, 0, CW, CH); m.imageSmoothingQuality = 'high';
      // sharper maps fade in as the camera gets close
      for (const [n, a] of [['wide', c.span > 4 ? 1 : 0], ['mid', V.progress(c.span, 22, 13)], ['close', V.progress(c.span, 3.6, 2.4)]]) {
        if (a <= 0) continue;
        const g = geoIdx[n], [x0, y0] = merc([g.w, g.n]), [x1, y1] = merc([g.e, g.s]);
        m.globalAlpha = a; m.drawImage(relief[n], (x0 - c.x) * ppd + CW / 2, (y0 - c.y) * ppd + CH / 2, (x1 - x0) * ppd, (y1 - y0) * ppd);
      }
      o.clearRect(0, 0, W, H);
      for (const l of layers) {
        if (t < l.t || t > l.end + 0.3) continue;
        const a = 1 - V.progress(t, l.end, l.end + 0.3); o.save(); o.globalAlpha = a; draw[l.type](l, t, a); o.restore();
      }
    });

    // ---- text on top of the map
    const tl = V.timeline(), top = V.isPortrait ? 0.125 : 0.06;
    for (const h of [props.headline || []].flat()) {
      const t0 = time(h.at), box = V.el('div.mr-head', { parent: root, style: { top: H * (h.y ?? top) + 'px' } });
      if (h.size) box.style.fontSize = V.s(h.size) + 'px';
      let em = false;
      const spans = h.text.replace(/\|/g, ' | ').split(/\s+/).map((w) => { if (w === '|') return V.el('br', { parent: box }); if (w.startsWith('*')) em = true; const n = V.el('span', { parent: box, text: w.replace(/\*/g, ''), class: em ? 'em' : '' }); if (w.endsWith('*')) em = false; box.append(' '); return n; });
      V.fit(box, { maxHeight: H * 0.24 });
      tl.fromTo(spans.filter((n) => n.tagName === 'SPAN'), { opacity: 0, scale: 1.7 }, { opacity: 1, scale: 1 }, { at: t0, dur: 0.28, stagger: 0.09, ease: 'outCubic' });
      if (h.end != null) tl.to(box, { opacity: 0 }, { at: time(h.end), dur: 0.2 });
    }
    if (props.kicker) {
      const k = V.el('div.mr-kick', { parent: root, text: props.kicker.text, style: { top: H * (V.isPortrait ? 0.078 : 0.02) + 'px', transform: 'translateX(-50%) skewX(-8deg)' } });
      tl.fromTo(k, { opacity: 0, y: -V.s(60) }, { opacity: 1, y: 0 }, { at: time(props.kicker.at, 0.1), dur: 0.35, ease: 'outBack' });
    }
    if (props.stat) {
      const s = props.stat, t0 = time(s.at);
      const box = V.el('div.mr-stat', { parent: root, style: { top: H * (s.y ?? (V.isPortrait ? 0.56 : 0.5)) + 'px', transform: 'translateX(-50%)' } });
      box.style.setProperty('--c', col(s.color || 'yellow'));
      const n = V.el('b', { parent: box, text: '0' }); V.el('i', { parent: box, text: s.caption });
      tl.fromTo(box, { opacity: 0, scale: 0.6 }, { opacity: 1, scale: 1 }, { at: t0, dur: 0.35, ease: 'outBack' });
      tl.fromTo(n, { text: 0 }, { text: s.value, prefix: s.prefix, suffix: s.suffix }, { at: t0, dur: s.dur ?? 0.9, ease: 'outCubic' });
    }
    if (props.note) V.el('div.mr-note', { parent: root, text: props.note, style: { top: H * (V.isPortrait ? 0.815 : 0.955) + 'px' } });
    if (props.flash) for (const x of props.flash) { const f = V.el("div.mr-flash", { parent: root }), t0 = time(x); V.onFrame((t) => (f.style.opacity = t < t0 ? 0 : 0.7 * (1 - V.progress(t, t0, t0 + 0.35)))); }
    S.captions(root);
  };

  // Short word-synced captions: up to 4 words, the spoken one turns yellow
  S.captions = (root) => {
    const groups = []; let g = [];
    for (const w of V.words) {
      if (g.length && [...g, w].map((x) => x.word).join(' ').length > 24) { groups.push(g); g = []; }
      g.push(w); if (g.length === 4 || /[.,?!]$/.test(w.word)) { groups.push(g); g = []; }
    }
    if (g.length) groups.push(g);
    const box = V.el('div.mr-cap', { parent: root, style: { top: V.height * (V.isPortrait ? 0.735 : 0.85) + 'px' } });
    const rows = groups.map((ws) => { const r = V.el('div', { parent: box, style: 'position:absolute;left:0;right:0' }); return { r, ws, sp: ws.map((w) => { const n = V.el('span', { parent: r, text: w.word }); r.append(' '); return n; }) }; });
    V.onFrame((t) => rows.forEach(({ r, ws, sp }, i) => {
      const next = rows[i + 1]?.ws[0].start ?? V.duration;
      const on = t >= ws[0].start - 0.03 && t < Math.min(next - 0.03, ws[ws.length - 1].end + 0.6);
      r.style.display = on ? '' : 'none';
      if (on) sp.forEach((n, j) => (n.style.color = t >= ws[j].start && (j === ws.length - 1 || t < ws[j + 1].start) ? '#FFE600' : '#fff'));
    }));
  };
  S.fallback = (root) => { root.style.background = '#0A1E3F'; S.captions(root); };
})();
