"""Real land of Shimla -> data/ : heights (Copernicus), colour (Sentinel-2), roads and houses (OpenStreetMap). usage: python bake.py SRC"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from osm import read
S = Path(sys.argv[1]); D = Path(__file__).resolve().parent / 'data'; rng = np.random.default_rng(7); OS = read(S)
NEAR = dict(town=(-2000, -4000, 1601, 1601), lodge=(-5000, -1500, 601, 601)); HERO = dict(town=(-800, -1100, 2.5, 1024), lodge=(-3700, -450, 1.25, 1024))
WID = {'tertiary': 6.5, 'residential': 4.2, 'unclassified': 5, 'service': 4, 'pedestrian': 6, 'trunk': 8, 'secondary': 7, 'primary': 7.5, 'living_street': 5}
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def samp(A, x0, z0, st, x, z, o=1): r = nd.map_coordinates(A, [(np.atleast_1d(z) - z0) / st, (np.atleast_1d(x) - x0) / st], order=o, mode='nearest'); return r if np.ndim(x) else float(r[0])
def resamp(p, d): p = np.array(p, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; q = np.linspace(0, s[-1], max(2, int(s[-1] / d))); return np.stack([np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])], 1)
def dist(X, Z, p):
    b = np.full(X.shape, 1e9, 'f4'); a = np.zeros(X.shape, 'f4'); s = 0.
    for (x0, z0), (x1, z1) in zip(p[:-1], p[1:]):
        L = np.hypot(x1 - x0, z1 - z0) + 1e-6; i0, i1 = np.searchsorted(X[0], [min(x0, x1) - 60, max(x0, x1) + 60]); j0, j1 = np.searchsorted(Z[:, 0], [min(z0, z1) - 60, max(z0, z1) + 60]); W = (slice(j0, j1), slice(i0, i1)); u = np.clip(((X[W] - x0) * (x1 - x0) + (Z[W] - z0) * (z1 - z0)) / L / L, 0, 1); d = np.hypot(X[W] - x0 - u * (x1 - x0), Z[W] - z0 - u * (z1 - z0)); k = d < b[W]; b[W][k] = d[k]; a[W][k] = (s + u * L)[k]; s += L
    return b, a
near = {k: nd.gaussian_filter(np.load(S / f'{k}_h.npy'), 2.2) for k in NEAR}; col = {k: np.asarray(Image.open(S / f'{k}_oct.png')).astype('f4') / 255 for k in NEAR}
def forest(c): lum = nd.gaussian_filter(c.mean(2), .8); g = nd.gaussian_filter(c[..., 1] - .5 * (c[..., 0] + c[..., 2]), 1.); return np.clip((.215 - lum) / .05, 0, 1) * np.clip((g + .012) / .02, 0, 1)
FO = {k: forest(c) for k, c in col.items()}; print({k: f.mean() for k, f in FO.items()})
# ---- stages
PLAZA = [(-212, -82), (-192, -92), (-130, -70), (-51, -55), (0, -60), (45, -70), (78, -80), (122, -62), (126, -12), (176, -12), (176, 27), (104, 27), (91, -4), (52, -11), (8, -22), (-62, -34), (-130, -48), (-188, -64)]
RY = ([-200, -120, 0, 95, 130, 180], [2199.5, 2201, 2203.8, 2207, 2207.6, 2207.8])
MALL = [(-198, -79), (-174, -52), (-154, -40), (-136, -29), (-114, -14), (-90, -3), (-63, 3), (-30, 4), (-7, 2), (25, 2), (54, 11), (70, 22), (80, 36), (95, 52), (125, 59), (167, 72), (204, 90), (232, 117)]
MY = ([0, 30, 75, 140, 260, 420, 520], [2199.4, 2198, 2196.2, 2195, 2194.2, 2192.4, 2192])
JAKHU = [(845, 388), (872, 372), (903, 350)]
W = dict(grids={}, near={}, houses=[]); G = {}
def hero(name):
    x0, z0, st, n = HERO[name]; a0, b0, _, _ = NEAR[name]; g = x0 + np.arange(n) * st; X, Z = np.meshgrid(g, z0 + np.arange(n) * st); h = samp(near[name], a0, b0, 5, X, Z, 3).astype('f4'); h += nd.gaussian_filter(rng.normal(0, 1, (n, n)), 8 / st) * 8 / st * .8; free = np.ones((n, n), 'f4'); c = np.stack([samp(col[name][..., i], a0, b0, 5, X, Z) for i in range(3)], -1); R = np.zeros((n, n), 'f4'); lawn = R.copy(); pad = R.copy(); hb = nd.gaussian_filter(h, 10 / st); raw = h.copy()
    for t, p in OS:
        if t.get('highway') not in WID or t.get('tunnel') or len(p) < 2 or not any(x0 < a < x0 + n * st and z0 < b < z0 + n * st for a, b in p): continue
        if t.get('name') == 'The Ridge' or (t.get('name') == 'Mall Road' and t['highway'] == 'unclassified'): pass
        p = resamp(p, 6.); d, s = dist(X, Z, p); w = WID[t['highway']] / 2; y = nd.gaussian_filter1d(samp(hb, x0, z0, st, p[:, 0], p[:, 1]), 3); L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; m = 1 - ss(w + 1, w + 7, d); h = h * (1 - m) + np.interp(s, L, y) * m; R = np.maximum(R, 1 - ss(w - .6, w + .9, d))
    def level(d, y, soft=14., k=6):
        nonlocal h, pad, free; m = 1 - ss(0, soft, d); h = h * (1 - m) + y * m; free = free * (d > k)
    if name == 'town':
        d = np.hypot(X - 868, Z - 372) - 46; level(d, np.minimum(h, 2452) * .25 + 2451 * .75, 30); dj, _ = dist(X, Z, JAKHU); level(dj - 27, np.full_like(h, 2452.), 26, 8); pad = np.maximum(pad, 1 - ss(20, 28, dj)); W['jakhuY'] = 2452.
        p = resamp(MALL, 4); d, s = dist(X, Z, p); level(d - 5.6, np.interp(s, *MY), 12, 9.5); R = np.where(d < 30, R * ss(8, 14, d), R); R = np.maximum(R, 1 - ss(5., 6., d)); L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; W['mall'] = [[round(float(a), 2), round(float(np.interp(q, *MY)), 2), round(float(b), 2)] for (a, b), q in zip(p, L)]
        im = Image.new('L', (n * 2, n * 2)); ImageDraw.Draw(im).polygon([((a - x0) / st * 2, (b - z0) / st * 2) for a, b in PLAZA], fill=1); q = np.asarray(im).astype(bool); d = (nd.distance_transform_edt(~q) - nd.distance_transform_edt(q))[::2, ::2] * st / 2; y = np.interp(X, *RY).astype('f4')
        side = (Z > np.interp(X, [-200, -62, 52, 91], [-60, -30, -8, 0])); dm, _ = dist(X, Z, p); soft = np.where(side & (X < 100), np.clip(dm - 5.6, 2., 12), 16.); m = 1 - ss(0, 1, d / soft); h = h * (1 - m) + y * m; free *= d > 7; R = np.maximum(R, 1 - ss(-.8, .6, d)); W['plaza'] = PLAZA; W['ridge'] = RY
    else:
        LC = (-3146., 126.); a = np.deg2rad(18.); u = (X - LC[0]) * np.cos(a) - (Z - LC[1]) * np.sin(a); v = (X - LC[0]) * np.sin(a) + (Z - LC[1]) * np.cos(a); y = float(np.percentile(hb[(abs(u) < 60) & (abs(v) < 40)], 70)); d = np.maximum(np.abs(u) - 78, np.maximum(-38 - v, v - 92)); level(d, y, 30); W['lodge'] = [*LC, float(a), y]; lawn = np.maximum(lawn, (1 - ss(-3, 0, np.maximum(np.abs(u) - 74, np.maximum(-34 - v, v - 88))))); R = R * ss(-4, 2, d); print('lodge y', y)
    B = []; occ = np.zeros((n, n), 'f4')
    def stamp(x, z, r): j, i = int((z - z0) / st), int((x - x0) / st); k = int(r / st) + 1; occ[max(0, j - k):j + k + 1, max(0, i - k):i + k + 1] = 1
    for t, p in OS:
        if 'building' not in t or len(p) < 4: continue
        P = np.array(p[:-1]); q = P.mean(0)
        if not (x0 + 15 < q[0] < x0 + st * n - 15 and z0 + 15 < q[1] < z0 + st * n - 15): continue
        best = None
        for a in np.linspace(0, np.pi / 2, 46)[:-1]:
            u = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); v = P @ u.T; lo, hi = v.min(0), v.max(0); ar = np.prod(hi - lo)
            if best is None or ar < best[0]: best = (ar, a, hi - lo, (lo + hi) / 2 @ u)
        ar, a, wd, q = best
        if ar < 20 or ar > 1700 or free[int((q[1] - z0) / st), int((q[0] - x0) / st)] < .5: continue
        B.append([q[0], q[1], wd[0], wd[1], -a, 0]); stamp(q[0], q[1], max(wd) * .5 + .5)
    mapped = len(B); lum = c.mean(2); red = c[..., 0] - c[..., 1]; gy, gx = np.gradient(hb, st); sl = np.hypot(gx, gy)
    FF = samp(FO[name], a0, b0, 5, X, Z).astype('f4'); urb = np.maximum(ss(.16, .24, nd.gaussian_filter(lum, 3 / st)), ss(.0, .03, nd.gaussian_filter(red, 3 / st))) * (FF < .35) * (sl < .9); dens = nd.gaussian_filter((urb > .5).astype('f4'), 30 / st)
    if name == 'town':
        cand = np.stack([rng.uniform(x0 + 20, x0 + n * st - 20, 90000), rng.uniform(z0 + 20, z0 + n * st - 20, 90000)], 1)
        for x, z in cand:
            j, i = int((z - z0) / st), int((x - x0) / st)
            if urb[j, i] < .5 or free[j, i] < .5 or rng.random() > dens[j, i] * 1.6: continue
            w, dd = rng.uniform(8, 15), rng.uniform(7, 10.5); k = int(max(w, dd) * .46 / st) + 1
            if occ[j - k:j + k + 1, i - k:i + k + 1].any() or (R[j - k:j + k + 1, i - k:i + k + 1] > .4).any(): continue
            B.append([x, z, w, dd, float(np.arctan2(gx[j, i], gy[j, i])) + np.pi + rng.normal(0, .1), 2]); stamp(x, z, max(w, dd) * .5)
    hh = []
    for x, z, w, d, a, t in B:
        k = np.hypot(w, d) / 2; j, i = int((z - z0) / st), int((x - x0) / st); K = int(k * .8 / st) + 1; q = h[max(0, j - K):j + K + 1, max(0, i - K):i + K + 1]; y = float(np.percentile(q, 45)); hh.append([round(v, 2) for v in (x, y, z, w, d, a)] + [t, round(y - float(q.min()) + 2, 1)]); free[max(0, j - K):j + K + 1, max(0, i - K):i + K + 1] = 0
    W['houses'] += hh; h.astype('f4').tofile(D / f'{name}_h.bin'); Image.fromarray((np.clip(np.stack([R, nd.gaussian_filter(FF, 1) * (pad < .5), lawn], 2), 0, 1) * 255).astype('u1')).save(D / f'{name}_m.png'); Image.fromarray((pad * 255).astype('u1')).save(D / f'{name}_p.png'); W['grids'][name] = dict(x0=x0, z0=z0, st=st, n=n); print(name, mapped, len(hh), 'houses', h.min(), h.max()); return dict(x0=x0, z0=z0, st=st, n=n, free=free * (nd.gaussian_filter(R, 1) < .05) * (lawn < .1), pad=pad)
for k in HERO: G[k] = hero(k)
for k in NEAR: near[k].astype('f4').tofile(D / f'near_{k}_h.bin'); Image.open(S / f'{k}_oct.png').save(D / f'near_{k}_c.jpg', quality=94); W['near'][k] = dict(zip(('x0', 'z0', 'w', 'h'), NEAR[k]))
np.load(S / 'far_h.npy').astype('f4').tofile(D / 'far_h.bin'); f = np.asarray(Image.open(S / 'far_oct.png')).copy(); bad = (f.min(2) > 250).mean(0) > .9; k = int(bad.sum()); f[:, :k] = f[:, k:2 * k][:, ::-1]; Image.fromarray(f).save(D / 'far_c.jpg', quality=93); W['far'] = dict(x0=-20000, z0=-24000, w=1001, h=1001)
TR = []
for k, (x0, z0, w, h) in NEAR.items():
    sp = 8.; gx, gz = np.meshgrid(np.arange(x0 + 30, x0 + w * 5 - 40, sp), np.arange(z0 + 30, z0 + h * 5 - 40, sp)); gx = gx + rng.uniform(-3.6, 3.6, gx.shape); gz = gz + rng.uniform(-3.6, 3.6, gz.shape); p = samp(FO[k], x0, z0, 5, gx, gz); keep = rng.random(gx.shape) < p * 1.1 + .03; g = G[k]; e = g['st'] * g['n']; ins = (gx > g['x0'] + 2) & (gx < g['x0'] + e - 4) & (gz > g['z0'] + 2) & (gz < g['z0'] + e - 4); keep &= ~(ins & (samp(g['free'], g['x0'], g['z0'], g['st'], gx, gz) < .6)); gx, gz, p = gx[keep], gz[keep], p[keep]
    TR.append(np.stack([gx, gz, rng.uniform(.62, 1.15, len(gx)), (rng.random(len(gx)) < .25 + .7 * p)], 1))
TR = np.concatenate(TR).astype('f4'); TR.tofile(D / 'trees.bin'); W['nTrees'] = len(TR); json.dump(W, open(D / 'world.json', 'w')); print(len(W['houses']), 'houses', len(TR), 'trees')
