"""Real land of Manali, the Atal Tunnel gates and Marhi -> data/ : heights (Copernicus 30 m), colour (Sentinel-2, Oct 2026), roads, rivers, houses (OpenStreetMap).
usage: python bake.py SRC   (SRC holds the files of terrain_download.py and src/*.osm)"""
import json, sys, xml.etree.ElementTree as E
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from pyproj import Transformer
from scipy import ndimage as nd
S = Path(sys.argv[1]); D = Path(__file__).resolve().parent / 'data'; D.mkdir(exist_ok=True); rng = np.random.default_rng(7)
T = Transformer.from_crs(4326, 32643, always_xy=True); CX, CY = T.transform(77.186, 32.2455)
def osm(f):
    r = E.parse(S / 'src' / (f + '.osm')).getroot(); N = {}
    for n in r.iter('node'): x, y = T.transform(float(n.get('lon')), float(n.get('lat'))); N[n.get('id')] = (x - CX, CY - y)
    return [({k.get('k'): k.get('v') for k in w.iter('tag')}, [N[x.get('ref')] for x in w.iter('nd') if x.get('ref') in N]) for w in r.iter('way')]
OS = {k: osm(k) for k in ('town', 'north', 'south', 'marhi')}
NEAR = dict(town=(-4000, -5000, 1601, 1601), north=(-4000, -24000, 1001, 1001), south=(-7000, -15000, 801, 801), marhi=(1000, -13500, 801, 801))
HERO = dict(town=(-1500, -1560, 2.5, 1024), north=(-3000, -22650, 2., 1024), south=(-5560, -13320, .625, 1024), marhi=(1900, -12450, 2., 1024))
WID = {'tertiary': 6.5, 'residential': 4.2, 'unclassified': 5, 'service': 4, 'pedestrian': 6, 'trunk': 8, 'secondary': 7.5, 'primary': 8, 'track': 3}
def samp(A, x0, z0, st, x, z, o=1): r = nd.map_coordinates(A, [(np.atleast_1d(z) - z0) / st, (np.atleast_1d(x) - x0) / st], order=o, mode='nearest'); return r if np.ndim(x) else float(r[0])
def resamp(p, d):
    p = np.array(p, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; n = max(2, int(s[-1] / d)); q = np.linspace(0, s[-1], n); return np.stack([np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])], 1)
def dist(X, Z, p):
    "distance to a polyline and place along it"
    b = np.full(X.shape, 1e9, 'f4'); a = np.zeros(X.shape, 'f4'); s = 0.
    for (x0, z0), (x1, z1) in zip(p[:-1], p[1:]):
        L = np.hypot(x1 - x0, z1 - z0) + 1e-6; m = 90 + L; i0, i1 = np.searchsorted(X[0], [min(x0, x1) - 90, max(x0, x1) + 90]); j0, j1 = np.searchsorted(Z[:, 0], [min(z0, z1) - 90, max(z0, z1) + 90]); W = (slice(j0, j1), slice(i0, i1)); u = ((X[W] - x0) * (x1 - x0) + (Z[W] - z0) * (z1 - z0)) / L / L; u = np.clip(u, 0, 1); d = np.hypot(X[W] - x0 - u * (x1 - x0), Z[W] - z0 - u * (z1 - z0)); k = d < b[W]; b[W][k] = d[k]; a[W][k] = (s + u * L)[k]; s += L
    return b, a
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
near, col = {}, {}
for k, (x0, z0, w, h) in NEAR.items(): near[k] = nd.gaussian_filter(np.load(S / f'{k}_h.npy'), 1.2); col[k] = np.asarray(Image.open(S / f'{k}_oct.png')).astype('f4') / 255
def forest(c): lum = nd.gaussian_filter(c.mean(2), .8); g = nd.gaussian_filter(c[..., 1] - .5 * (c[..., 0] + c[..., 2]), 1.2); return np.clip((.165 - lum) / .05, 0, 1) * np.clip((g + .016) / .02, 0, 1)
FO = {k: forest(c) for k, c in col.items()}; FO['north'] *= 0
# ---- stages: flat places where the scenes play. Each: name, grid, centre, half size (across, along), angle, drop towards the front
A0 = 2.356                                                          # the temple looks to the north-east
TEMPLE = (-499., -319.); fx, fz = np.sin(A0), np.cos(A0)
MALL = [(318., 262.), (346., -40.)]; LANE = [(-871., -868.), (-869., -938.), (-870., -974.), (-871., -1016.), (-876., -1073.), (-875., -1130.)]
W = dict(grids={}, near={}, houses=[], roads={}, rivers={})
def hero(name):
    x0, z0, st, n = HERO[name]; a0, b0, _, _ = NEAR[name]; g = x0 + np.arange(n) * st; X, Z = np.meshgrid(g, z0 + np.arange(n) * st); h = samp(near[name], a0, b0, 5, X, Z, 3).astype('f4'); h += nd.gaussian_filter(rng.normal(0, 1, (n, n)), 8 / st) * 8 / st * .8; ways = OS[name]; free = np.ones((n, n), 'f4'); c = np.stack([samp(col[name][..., i], a0, b0, 5, X, Z) for i in range(3)], -1)
    R = np.zeros((n, n), 'f4'); wat = np.zeros((n, n), 'f4'); bed = np.zeros((n, n), 'f4'); pad = np.zeros((n, n), 'f4')
    rd = [(t['highway'], p) for t, p in ways if t.get('highway') in WID and not t.get('tunnel') and not t.get('bridge')]
    hb = nd.gaussian_filter(h, 10 / st)
    for t, p in rd:
        if not any(x0 < a < x0 + n * st and z0 < b < z0 + n * st for a, b in p): continue
        if name == 'north' and t == 'trunk': continue
        d, _ = dist(X, Z, p); w = WID[t] / 2 * (1.25 if name == 'marhi' else 1); m = 1 - ss(w + 1, w + 7, d); h = h * (1 - m) + hb * m; R = np.maximum(R, 1 - ss(w - .6, w + .9, d))
    # rivers: a channel with water, gravel beside it
    for nm, t, w in {'town': [('beas', 'Beas', 34.), ('manalsu', 'Manalsu Nala', 12.)], 'north': [('chandra', 'Chandra', 34.)]}.get(name, []):
        P = []; [P.extend(q if not P or np.hypot(P[-1][0] - q[0][0], P[-1][1] - q[0][1]) < 300 else []) for tt, q in ways if tt.get('name') == t and 'waterway' in tt and len(q) > 8]
        P = np.array(P); P = P[(P[:, 0] > x0 - 200) & (P[:, 0] < x0 + n * st + 200) & (P[:, 1] > z0 - 200) & (P[:, 1] < z0 + n * st + 200)]; P = resamp(P, 7.); P = nd.gaussian_filter1d(P, 5, axis=0); k = np.arange(len(P)); nrm = np.gradient(P, axis=0); nrm = np.stack([-nrm[:, 1], nrm[:, 0]], 1) / np.hypot(*nrm.T)[:, None]; P = P + nrm * (w * .55 * np.sin(k / 13.) + w * .3 * np.sin(k / 5.3 + 1))[:, None]
        y = samp(nd.minimum_filter(hb, int(30 / st)), x0, z0, st, P[:, 0], P[:, 1]); y = nd.gaussian_filter1d(y, 8); y = np.minimum.accumulate(y) if y[0] > y[-1] else np.minimum.accumulate(y[::-1])[::-1]; y = nd.gaussian_filter1d(y, 4)
        d, s = dist(X, Z, P); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; wy = np.interp(s, L, y); ww = w / 2 * (1 + .25 * np.sin(s / 37.) + .12 * np.sin(s / 11.)); q = ss(ww * .55, ww * 1.05, d); ch = wy - 1.1 + 1.25 * q; out = ss(ww, ww + w * 1.2, d); ch = ch + out * 1.3 + .25 * nd.gaussian_filter(rng.normal(0, 1, (n, n)), 2.5 / st) * 2.5 / st; m = 1 - ss(ww + w * 1.1, ww + w * 2.2, d); h = h * (1 - m) + np.minimum(ch, np.where(d < ww, ch, 1e9)) * m; wat = np.maximum(wat, 1 - ss(ww - 1, ww + 1, d)); bed = np.maximum(bed, m); free *= 1 - (d < w * 1.6); W['rivers'][nm] = [[round(float(a), 1), round(float(b), 2), round(float(e), 1)] for a, b, e in zip(P[:, 0], y, P[:, 1])]; W['rivers'][nm + '_w'] = w
    lum = c.mean(2); g = c[..., 1] - .5 * (c[..., 0] + c[..., 2])
    if name in ('town', 'north'): dr = nd.distance_transform_edt(wat < .5) * st; bed = np.maximum(bed, ss(.24, .34, nd.gaussian_filter(lum, 5 / st)) * (dr < (105 if name == 'town' else 90)) * (X > 60 if name == 'town' else 1) * (1 - R))
    def level(d, y, soft=14.):
        nonlocal h, pad, free; m = 1 - ss(0, soft, d); h = h * (1 - m) + y * m; pad = np.maximum(pad, 1 - ss(-1, 2, d)); free = free * (d > 6)
    if name == 'town':
        ux, uz = X - TEMPLE[0], Z - TEMPLE[1]; f = ux * fx + uz * fz; r = ux * fz - uz * fx; y0 = float(samp(h, x0, z0, st, *TEMPLE)); W['templeY'] = y0
        dA = np.maximum(np.abs(r) - 17, np.maximum(f - 8.7, -12 - f)); dB = np.maximum(np.abs(r) - 30, np.maximum(f - 62, 8.7 - f)); yB = y0 - 3.4 - .035 * np.maximum(0, f - 20)
        level(dB, yB, 20); level(dA, y0, 9); m = (f > 8.7) & (np.abs(r) < 30) & (f < 62); h[m] = yB[m]
        for nm, p, wd in (('mall', resamp(MALL, 8), 31.), ('lane', resamp(LANE, 6), 13.)):
            d, s = dist(X, Z, p); L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; y = nd.gaussian_filter1d(samp(hb, x0, z0, st, p[:, 0], p[:, 1]), 6); y = np.interp(L, [0, L[-1]], [y[0], y[-1]]) if nm == 'mall' else y; level(d - wd, np.interp(s, L, y), 16); W[nm] = [[round(float(a), 2), round(float(b), 2), round(float(e), 2)] for a, b, e in zip(p[:, 0], y, p[:, 1])]; R = R * (d > wd)
        for nm, cx, cz, rr in (('cottage', -742., 372., 17.), ('hotel', 612., 455., 34.), ('cafe', -1010., -1120., 15.)):
            d = np.hypot(X - cx, Z - cz) - rr; level(d, float(samp(hb, x0, z0, st, cx, cz)), 18); R = R * (d > 0); W[nm] = [cx, cz]
        W['meadow'] = [-1010., 330.]; dm = np.hypot((X + 1010) / 1., (Z - 330) / 1.) - 52; ym = float(samp(hb, x0, z0, st, -1010., 330.)); level(dm, ym - .055 * (X + 1010) + .9 * nd.gaussian_filter(rng.normal(0, 1, (n, n)), 9) * 9, 45); free = free * (np.hypot((X + 1010) / 75, (Z - 330) / 95) > 1)
    if name == 'marhi':
        cx, cz = 3010., -11560.; d = np.maximum(np.abs(X - cx) - 62, np.abs(Z - cz) - 95); W['lot'] = [cx, cz]
    if name == 'south':
        p0, p1 = [p for t, p in ways if t.get('tunnel')][0][:2]; a = np.arctan2(p1[0] - p0[0], p1[1] - p0[1]); W['south'] = [p0[0], p0[1], a]; ux, uz = X - p0[0], Z - p0[1]; f = ux * np.sin(a) + uz * np.cos(a); r = ux * np.cos(a) - uz * np.sin(a); y0 = float(samp(hb, x0, z0, st, p0[0] - 20 * np.sin(a), p0[1] - 20 * np.cos(a))); W['southY'] = y0; yr = y0 + .03 * np.minimum(0, f); level(np.maximum(np.abs(r + 0 * f) - 15, np.maximum(f - 26, -300 - f)), yr, 26); R = np.maximum(R * 0, (1 - ss(7.6, 8.4, np.abs(r))) * (f < 30))
    # houses
    B = []
    for t, p in ways:
        if 'building' not in t or len(p) < 4: continue
        P = np.array(p[:-1]); q = P.mean(0)
        if not (x0 + 15 < q[0] < x0 + st * n - 15 and z0 + 15 < q[1] < z0 + st * n - 15): continue
        best = None
        for a in np.linspace(0, np.pi / 2, 46)[:-1]:
            u = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); v = P @ u.T; lo, hi = v.min(0), v.max(0); ar = np.prod(hi - lo)
            if best is None or ar < best[0]: best = (ar, a, hi - lo, (lo + hi) / 2 @ u)
        ar, a, wd, q = best
        if ar < 20 or free[int((q[1] - z0) / st), int((q[0] - x0) / st)] < .5: continue
        B.append([q[0], q[1], wd[0], wd[1], -a, 0])
    occ = np.zeros((n, n), 'f4')
    def stamp(x, z, r): j, i = int((z - z0) / st), int((x - x0) / st); k = int(r / st) + 1; occ[max(0, j - k):j + k + 1, max(0, i - k):i + k + 1] = 1
    for b in B: stamp(b[0], b[1], max(b[2], b[3]) * .5 + 1)
    if name == 'town':
        urb = ss(.13, .22, nd.maximum_filter(lum, int(8 / st))) * (bed < .3) * (nd.gaussian_filter(FO_(name, X, Z), 2) < .35); gy, gx = np.gradient(hb, st); sl = np.hypot(gx, gy); urb = urb * (sl < .5); dens = nd.gaussian_filter((urb > .5).astype('f4'), 40 / st); cand = np.stack([rng.uniform(x0 + 20, x0 + n * st - 20, 60000), rng.uniform(z0 + 20, z0 + n * st - 20, 60000)], 1)
        for x, z in cand:
            j, i = int((z - z0) / st), int((x - x0) / st)
            if urb[j, i] < .5 or free[j, i] < .5 or rng.random() > dens[j, i] * 1.5 or lum[j, i] < .13: continue
            big = dens[j, i] > .5; w, d = (rng.uniform(11, 19), rng.uniform(9, 13)) if big else (rng.uniform(8, 13), rng.uniform(7, 10)); k = int(max(w, d) * .5 / st) + 1
            if occ[j - k:j + k + 1, i - k:i + k + 1].any() or (R[j - k:j + k + 1, i - k:i + k + 1] > .4).any(): continue
            B.append([x, z, w, d, float(np.arctan2(gx[j, i], gy[j, i])) + rng.normal(0, .12), 1 if big else 2]); stamp(x, z, max(w, d) * .5 + .5)
    hh = []
    for x, z, w, d, a, t in B:
        k = np.hypot(w, d) / 2; j, i = int((z - z0) / st), int((x - x0) / st); K = int(k / st) + 1; y = float(np.percentile(h[max(0, j - K):j + K + 1, max(0, i - K):i + K + 1], 62)); hh.append([round(v, 2) for v in (x, y, z, w, d, a)] + [t]); free[max(0, j - K):j + K + 1, max(0, i - K):i + K + 1] = 0
    W['houses'] += hh; h.astype('f4').tofile(D / f'{name}_h.bin'); Image.fromarray((np.clip(np.stack([R, nd.gaussian_filter(FO_(name, X, Z), 1), np.maximum(wat, bed * .6)], 2), 0, 1) * 255).astype('u1')).save(D / f'{name}_m.png')
    Image.fromarray((pad * 255).astype('u1')).save(D / f'{name}_p.png'); W['grids'][name] = dict(x0=x0, z0=z0, st=st, n=n); print(name, len(hh), 'houses', h.min(), h.max()); return dict(x0=x0, z0=z0, st=st, n=n, free=free * (1 - (nd.gaussian_filter(R, 1) > .05)) * (bed < .25), pad=pad)
def FO_(k, X, Z): a, b, _, _ = NEAR[k]; return samp(FO[k], a, b, 5, X, Z).astype('f4')
G = {k: hero(k) for k in HERO}
for k in NEAR: near[k].astype('f4').tofile(D / f'near_{k}_h.bin'); Image.open(S / f'{k}_oct.png').save(D / f'near_{k}_c.jpg', quality=94); W['near'][k] = dict(zip(('x0', 'z0', 'w', 'h'), NEAR[k]))
np.load(S / 'far.npy').astype('f4').tofile(D / 'far_h.bin'); Image.open(S / 'far_oct.png').save(D / 'far_c.jpg', quality=93); W['far'] = dict(x0=-20000, z0=-44000, w=1001, h=1401)
TR = []
for k, (x0, z0, w, h) in NEAR.items():
    if k == 'north': continue
    sp = 8.6; gx, gz = np.meshgrid(np.arange(x0 + 30, x0 + w * 5 - 40, sp), np.arange(z0 + 30, z0 + h * 5 - 40, sp)); gx = gx + rng.uniform(-3.6, 3.6, gx.shape); gz = gz + rng.uniform(-3.6, 3.6, gz.shape); p = samp(FO[k], x0, z0, 5, gx, gz); keep = rng.random(gx.shape) < p * 1.1 + (.03 if k == 'town' else .004); g = G[k]; e = g['st'] * g['n']; ins = (gx > g['x0'] + 2) & (gx < g['x0'] + e - 4) & (gz > g['z0'] + 2) & (gz < g['z0'] + e - 4); keep &= ~(ins & (samp(g['free'], g['x0'], g['z0'], g['st'], gx, gz) < .6)); gx, gz, p = gx[keep], gz[keep], p[keep]; y = samp(near[k], x0, z0, 5, gx, gz); kind = (rng.random(len(gx)) < np.where(p > .5, .93, .45)).astype('f4'); size = rng.uniform(.62, 1.25, len(gx)) * np.where(p > .5, 1, .62) * np.clip((4100 - y) / 900, .35, 1); TR.append(np.stack([gx, gz, size, kind], 1)); print(k, len(gx), 'trees')
TR = np.concatenate(TR).astype('f4'); TR.tofile(D / 'trees.bin'); W['nTrees'] = len(TR)
tr = [(t, p) for t, p in OS['north'] if t.get('highway') == 'trunk' and t.get('name') in ('Manali-Leh', 'Atal Tunnel')]
W['roads'] = dict(north=[dict(tunnel=bool(t.get('tunnel')), bridge=bool(t.get('bridge')), p=[[round(a, 1), round(b, 1)] for a, b in p]) for t, p in tr], marhi=[[[round(a, 1), round(b, 1)] for a, b in p] for t, p in OS['marhi'] if t.get('highway') in ('tertiary', 'track', 'unclassified')], highway=[[round(a, 1), round(b, 1)] for a, b in [p for t, p in OS['town'] if t.get('name') == 'Kullu Manali Highway' and len(p) == 39][0]])
json.dump(W, open(D / 'world.json', 'w')); print({k: W[k] for k in ('templeY', 'south', 'southY', 'cottage', 'hotel')}, W['mall'][0], W['mall'][-1], W['rivers']['beas'][::40], W['roads']['north'])
