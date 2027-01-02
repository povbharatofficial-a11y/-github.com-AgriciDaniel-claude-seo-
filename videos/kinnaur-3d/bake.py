"""Real land of Kinnaur -> data/ : heights (Copernicus), colour (Sentinel-2), roads, rivers and houses (OpenStreetMap). usage: python bake.py SRC
Metres east (x) and south (z) of the tower of Kalpa, 31.5317 N 78.2521 E."""
import glob, json, sys, xml.etree.ElementTree as E
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from pyproj import Transformer
from scipy import ndimage as nd
S = Path(sys.argv[1]); D = Path(__file__).resolve().parent / 'data'
T = Transformer.from_crs(4326, '+proj=tmerc +lat_0=31.5317 +lon_0=78.2521 +k=1 +x_0=0 +y_0=0 +datum=WGS84 +units=m', always_xy=True)
def osm():
    N, seen, W = {}, set(), []
    for f in sorted(glob.glob(f'{S}/src/m*.osm')):
        r = E.parse(f).getroot()
        for n in r.iter('node'): x, y = T.transform(float(n.get('lon')), float(n.get('lat'))); N[n.get('id')] = (x, -y)
        for w in r.iter('way'):
            if w.get('id') not in seen: seen.add(w.get('id')); W.append(({k.get('k'): k.get('v') for k in w.iter('tag')}, [N[q.get('ref')] for q in w.iter('nd') if q.get('ref') in N]))
    return W
OS = osm(); NEAR = dict(kalpa=(-2500, -3500, 1201), yulla=(-12060, -8030, 601), chit=(15450, 17930, 801), shiv=(8650, -1530, 401))
HERO = dict(kalpa=(-640, -640, 1.25, 1024, 'kalpa'), peo=(700, -2400, 2.5, 1024, 'kalpa'), yulla=(-11205, -7170, 1.25, 1024, 'yulla'), chit=(16170, 18650, 2.5, 1024, 'chit'), shiv=(9250, -920, .78125, 1024, 'shiv'))
LAKE = (-10566., -6530.); SHIV = (9660., -535.); WID = {'tertiary': 5.5, 'residential': 4, 'unclassified': 4.5, 'service': 3.6, 'trunk': 7, 'secondary': 5.5, 'living_street': 4, 'road': 4, 'track': 3, 'footway': 2.2, 'path': 1.6}
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def samp(A, x0, z0, st, x, z, o=1): r = nd.map_coordinates(A, [(np.atleast_1d(z) - z0) / st, (np.atleast_1d(x) - x0) / st], order=o, mode='nearest'); return r if np.ndim(x) else float(r[0])
def resamp(p, d): p = np.array(p, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; q = np.linspace(0, s[-1], max(2, int(s[-1] / d))); return np.stack([np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])], 1)
def dist(X, Z, p, m=60):
    b = np.full(X.shape, 1e9, 'f4'); a = np.zeros(X.shape, 'f4'); s = 0.
    for (x0, z0), (x1, z1) in zip(p[:-1], p[1:]):
        L = np.hypot(x1 - x0, z1 - z0) + 1e-6; i0, i1 = np.searchsorted(X[0], [min(x0, x1) - m, max(x0, x1) + m]); j0, j1 = np.searchsorted(Z[:, 0], [min(z0, z1) - m, max(z0, z1) + m]); W = (slice(j0, j1), slice(i0, i1)); u = np.clip(((X[W] - x0) * (x1 - x0) + (Z[W] - z0) * (z1 - z0)) / L / L, 0, 1); d = np.hypot(X[W] - x0 - u * (x1 - x0), Z[W] - z0 - u * (z1 - z0)); k = d < b[W]; b[W][k] = d[k]; a[W][k] = (s + u * L)[k]; s += L
    return b, a
near = {k: nd.gaussian_filter(np.load(S / f'{k}_h.npy'), 1.2 if k == 'shiv' else 2.) for k in NEAR}; col = {}
for k in NEAR:
    c = np.asarray(Image.open(S / f'{k}_c.png')).astype('f4') / 255; bad = nd.binary_dilation(c.sum(2) == 0, iterations=6); i = nd.distance_transform_edt(bad, return_distances=False, return_indices=True); col[k] = c[tuple(i)]
def forest(c): lum = nd.gaussian_filter(c.mean(2), .8); g = nd.gaussian_filter(c[..., 1] - .5 * (c[..., 0] + c[..., 2]), 1.); return np.clip((.25 - lum) / .06, 0, 1) * np.clip((g + .012) / .02, 0, 1)
FO = {k: forest(c) * (1 if k in ('kalpa', 'chit') else 0) for k, c in col.items()}; print({k: round(float(f.mean()), 2) for k, f in FO.items()})
W = dict(grids={}, near={}, houses=[], rivers={}, lake=[*LAKE], shiv=[*SHIV])
# rivers: the water never runs uphill, and the near land is cut down to it
def river(name, key, w):
    L = [p for t, p in OS if t.get('name') == name and len(p) > 2]; p = max(L, key=len); x0, z0, n = NEAR[key]; p = resamp(p, 12); q = (p[:, 0] > x0 + 40) & (p[:, 0] < x0 + n * 5 - 50) & (p[:, 1] > z0 + 40) & (p[:, 1] < z0 + n * 5 - 50); i = np.flatnonzero(q); p = p[i[0]:i[-1] + 1]; p = nd.gaussian_filter1d(p, 2, axis=0, mode='nearest')
    lo = nd.minimum_filter(near[key], 7); y = samp(lo, x0, z0, 5, p[:, 0], p[:, 1]); f = y[0] > y[-1]; y = np.minimum.accumulate(y if f else y[::-1]); y = nd.gaussian_filter1d(y if f else y[::-1], 6); g = np.arange(n) * 5.; X, Z = np.meshgrid(x0 + g, z0 + g); d, s = dist(X, Z, p, 90); Lc = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; m = 1 - ss(w, w + 34, d); near[key] = near[key] * (1 - m) + (np.interp(s, Lc, y) - 1.3) * m; W['rivers'][name] = [[round(float(a), 1), round(float(b), 2), round(float(c), 1)] for (a, c), b in zip(p, y)]; W['rivers'][name + '_w'] = w; print(name, len(p), y[0], y[-1]); return p
RIV = dict(chit=river('Baspa', 'chit', 13.), kalpa=river('Sutlej', 'kalpa', 26.))
def hero(name):
    rng = np.random.default_rng(len(name) * 7); x0, z0, st, n, nk = HERO[name]; a0, b0, _ = NEAR[nk]; X, Z = np.meshgrid(x0 + np.arange(n) * st, z0 + np.arange(n) * st); h = samp(near[nk], a0, b0, 5, X, Z, 3).astype('f4'); rough = 2.2 if name == 'shiv' else .7; h += nd.gaussian_filter(rng.normal(0, 1, (n, n)), 8 / st) * 8 / st * rough + nd.gaussian_filter(rng.normal(0, 1, (n, n)), 2.5 / st) * 2.5 / st * rough * .3
    free = np.ones((n, n), 'f4'); c = np.stack([samp(col[nk][..., i], a0, b0, 5, X, Z) for i in range(3)], -1); R = np.zeros((n, n), 'f4'); lawn = R.copy(); pad = R.copy()
    if name in ('kalpa', 'chit'):   # field terraces held by stone walls
        q = nd.gaussian_filter(h, 14 / st); gy, gx = np.gradient(q, st); sl = np.hypot(gx, gy); stp = 2.4; f = h / stp; t = (np.floor(f) + ss(.72, 1., f - np.floor(f))) * stp; m = .75 * ss(.10, .2, sl) * (1 - ss(.55, .8, sl)); h = h * (1 - m) + t * m
    hb = nd.gaussian_filter(h, 9 / st); roads = []
    def level(d, y, soft=14., k=6):
        nonlocal h, free; m = 1 - ss(0, soft, d); h = h * (1 - m) + y * m; free = free * (d > k)
    for t, p in OS:
        hw = t.get('highway')
        if hw not in WID or len(p) < 2 or not any(x0 < a < x0 + n * st and z0 < b < z0 + n * st for a, b in p): continue
        p = resamp(p, 5.); d, s = dist(X, Z, p); w = WID[hw] / 2; y = nd.gaussian_filter1d(samp(hb, x0, z0, st, p[:, 0], p[:, 1]), 4); L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; m = 1 - ss(w + .8, w + 6, d); h = h * (1 - m) + np.interp(s, L, y) * m; R = np.maximum(R, (1 - ss(w - .5, w + .7, d)) * (.5 if hw in ('path', 'track', 'footway') else 1)); roads.append([hw, [[round(float(a), 1), round(float(b), 1)] for a, b in p]])
    W.setdefault('roads', {})[name] = roads
    if name == 'kalpa':
        y = float(samp(hb, x0, z0, st, 0., 0.)); W['kalpaY'] = y
        for (x, z, rx, rz, dy) in ((0, 0, 17, 15, 0), (-28, -2, 9, 26, -3.), (-34, 38, 17, 15, -3.2)): level(np.maximum(abs(X - x) - rx, abs(Z - z) - rz), y + dy, 9, 1.5)
        R *= np.hypot(X + 10, Z) > 52
    if name == 'yulla':
        q = np.hypot((X - LAKE[0]) / 27., (Z - LAKE[1]) / 34.); a = np.arctan2(Z - LAKE[1], X - LAKE[0]); q = q * (1 + .07 * np.sin(a * 3 + 1) + .05 * np.sin(a * 5)); y = float(np.percentile(hb[q < 1.1], 42)); W['lakeY'] = y; d = (q - 1) * 30; level(d - 7, y + .55, 16, 0); bed = y + .55 - 2.6 * (1 - ss(-9, 1.5, d)); h = np.where(d < 4, np.minimum(h, bed + .25 * (1 - ss(-1, 1, d))), h); free *= d > 6; hx, hz = LAKE[0] + 44, LAKE[1] - 8; k = np.exp(-(((X - hx) / 15) ** 2 + ((Z - hz) / 24) ** 2)); h += 10 * k * (d > 0) * ss(0, 12, d)
    if name == 'shiv':
        y = float(np.percentile(hb[np.hypot(X - SHIV[0], Z - SHIV[1]) < 9], 80)); W['shivY'] = y; level(np.hypot(X - SHIV[0], Z - SHIV[1]) - 9, y, 26, 12)
    for key, p in RIV.items():
        if nk == key: d, s = dist(X, Z, p, 60); w = W['rivers'][{'chit': 'Baspa', 'kalpa': 'Sutlej'}[key] + '_w']; free *= d > w + 5; pad = np.maximum(pad, (1 - ss(w + 6, w + 22, d)) * .9)
    B = []; occ = np.zeros((n, n), 'f4')
    def stamp(x, z, r): j, i = int((z - z0) / st), int((x - x0) / st); k = int(r / st) + 1; occ[max(0, j - k):j + k + 1, max(0, i - k):i + k + 1] = 1
    if name in ('kalpa', 'peo', 'chit'):
        for t, p in OS:
            if 'building' not in t or len(p) < 4: continue
            P = np.array(p[:-1]); q = P.mean(0)
            if not (x0 + 15 < q[0] < x0 + st * n - 15 and z0 + 15 < q[1] < z0 + st * n - 15): continue
            if name == 'chit' and np.hypot(q[0] - 17440, q[1] - 19900) > 420 or name == 'peo' and q[0] < 640 or name == 'kalpa' and np.hypot(q[0] + 8, q[1] - 5) < 62 or t.get('name') == 'Kothi Mata Mandir': continue
            best = None
            for a in np.linspace(0, np.pi / 2, 46)[:-1]:
                u = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); v = P @ u.T; lo, hi = v.min(0), v.max(0); ar = np.prod(hi - lo)
                if best is None or ar < best[0]: best = (ar, a, hi - lo, (lo + hi) / 2 @ u)
            ar, a, wd, q = best
            if 20 < ar < 1500 and free[int((q[1] - z0) / st), int((q[0] - x0) / st)] > .5: B.append([q[0], q[1], wd[0], wd[1], -a, 0]); stamp(q[0], q[1], max(wd) * .5 + .5)
        mapped = len(B); lum = c.mean(2); red = c[..., 0] - c[..., 1]; gy, gx = np.gradient(hb, st); sl = np.hypot(gx, gy); hp = lum - nd.gaussian_filter(lum, 28 / st); FF = samp(FO[nk], a0, b0, 5, X, Z).astype('f4')
        urb = (np.maximum(ss(.05, .11, nd.gaussian_filter(hp, 3 / st)), ss(.04, .08, nd.gaussian_filter(red, 3 / st)) if name == 'peo' else 0) > .5) & (sl < .95); dens = nd.gaussian_filter(urb.astype('f4'), 26 / st); C = dict(kalpa=(-10, 20, 260, 1.), peo=(1750, -1120, 620, 1.), chit=(17440, 19900, 330, 1.))[name]; core = np.exp(-(((X - C[0]) ** 2 + (Z - C[1]) ** 2) / C[2] ** 2) * 1.6)
        for x, z in np.stack([rng.uniform(x0 + 20, x0 + n * st - 20, 60000), rng.uniform(z0 + 20, z0 + n * st - 20, 60000)], 1):
            j, i = int((z - z0) / st), int((x - x0) / st); pr = dens[j, i] * 2.2 * (.25 + core[j, i]) + (core[j, i] > .55) * .30
            if free[j, i] < .5 or sl[j, i] > .95 or rng.random() > pr or (name == 'kalpa' and np.hypot(x + 8, z - 5) < 62): continue
            if name == 'chit' and (np.hypot(x - C[0], (z - C[1]) * 1.25) > 175 + 40 * rng.random() or rng.random() < .35): continue
            big = name == 'peo' and rng.random() < .25; w, dd = (rng.uniform(15, 27), rng.uniform(9, 13)) if big else (rng.uniform(7.5, 13), rng.uniform(6.5, 9.5)); k = int(max(w, dd) * .5 / st) + 1
            if occ[max(0, j - k):j + k + 1, max(0, i - k):i + k + 1].any() or (R[max(0, j - k):j + k + 1, max(0, i - k):i + k + 1] > .6).any(): continue
            B.append([x, z, w, dd, float(np.arctan2(-gx[j, i], -gy[j, i])) + rng.normal(0, .12), 1 if big else 2]); stamp(x, z, max(w, dd) * .5)
        hh = []
        for x, z, w, d, a, t in B:
            k = np.hypot(w, d) / 2; j, i = int((z - z0) / st), int((x - x0) / st); K = int(k * .8 / st) + 1; q = h[max(0, j - K):j + K + 1, max(0, i - K):i + K + 1]; y = float(np.percentile(q, 50)); hh.append([round(float(v), 2) for v in (x, y, z, w, d, a)] + [t, round(y - float(q.min()) + 2, 1)]); free[max(0, j - K):j + K + 1, max(0, i - K):i + K + 1] = 0
        W['houses'] += hh; print(name, mapped, len(hh), 'houses')
    else: FF = R * 0
    h.astype('f4').tofile(D / f'{name}_h.bin'); Image.fromarray((np.clip(np.stack([R, nd.gaussian_filter(FF, 1), lawn], 2), 0, 1) * 255).astype('u1')).save(D / f'{name}_m.png'); Image.fromarray((pad * 255).astype('u1')).save(D / f'{name}_p.png'); W['grids'][name] = dict(x0=x0, z0=z0, st=st, n=n, near=nk); print(name, h.min(), h.max()); return dict(x0=x0, z0=z0, st=st, n=n, near=nk, free=free * (nd.gaussian_filter(R, 1) < .05))
G = {k: hero(k) for k in HERO}
for k in NEAR: near[k].astype('f4').tofile(D / f'near_{k}_h.bin'); Image.fromarray((col[k] * 255).astype('u1')).save(D / f'near_{k}_c.jpg', quality=94); W['near'][k] = dict(x0=NEAR[k][0], z0=NEAR[k][1], w=NEAR[k][2], h=NEAR[k][2])
np.load(S / 'far_h.npy').astype('f4').tofile(D / 'far_h.bin'); Image.open(S / 'far_c.png').save(D / 'far_c.jpg', quality=93); W['far'] = dict(x0=-20000, z0=-20000, w=1251, h=1251)
TR = []; rng = np.random.default_rng(7)
for k in ('kalpa', 'chit'):
    x0, z0, w = NEAR[k]; sp = 9.; gx, gz = np.meshgrid(np.arange(x0 + 30, x0 + w * 5 - 40, sp), np.arange(z0 + 30, z0 + w * 5 - 40, sp)); gx = gx + rng.uniform(-4, 4, gx.shape); gz = gz + rng.uniform(-4, 4, gz.shape); p = samp(FO[k], x0, z0, 5, gx, gz); y = samp(near[k], x0, z0, 5, gx, gz); d = dist(*np.meshgrid(x0 + np.arange(w) * 5., z0 + np.arange(w) * 5.), RIV[k], 60)[0]; keep = (rng.random(gx.shape) < p * 1.05 + (.05 if k == 'kalpa' else .004)) & (samp(d, x0, z0, 5, gx, gz) > 34) & (y < 3950)
    for g in G.values():
        if g['near'] != k: continue
        e = g['st'] * g['n']; ins = (gx > g['x0'] + 2) & (gx < g['x0'] + e - 4) & (gz > g['z0'] + 2) & (gz < g['z0'] + e - 4); keep &= ~(ins & (samp(g['free'], g['x0'], g['z0'], g['st'], gx, gz) < .6))
    gx, gz, p = gx[keep], gz[keep], p[keep]; TR.append(np.stack([gx, gz, rng.uniform(.55, 1.05, len(gx)), (rng.random(len(gx)) < .12 + .8 * p)], 1))
TR = np.concatenate(TR).astype('f4'); TR.tofile(D / 'trees.bin'); W['nTrees'] = len(TR); json.dump(W, open(D / 'world.json', 'w')); print(len(W['houses']), 'houses', len(TR), 'trees', {k: W[k] for k in ('kalpaY', 'lakeY', 'shivY')})
