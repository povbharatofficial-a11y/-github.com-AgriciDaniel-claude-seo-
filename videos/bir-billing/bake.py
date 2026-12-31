"""Real land of Bir and Billing -> data/ : heights (Copernicus 30 m), colour (Sentinel-2, 18 Oct 2026), roads, houses, tea, fields (OpenStreetMap).
usage: python bake.py SRC   (SRC holds far.npy near.npy near_oct.png far_oct.png bir.osm from terrain_download.py)"""
import json, sys, xml.etree.ElementTree as E
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
S = Path(sys.argv[1]); D = Path(__file__).resolve().parent / 'data'; D.mkdir(exist_ok=True)
LL = lambda a, b: ((a - 76.7084) * 94350, (32.0430 - b) * 110870); rng = np.random.default_rng(5)
far, near = np.load(S / 'far.npy'), np.load(S / 'near.npy'); NX, NZ = -3000, -4000
near = nd.gaussian_filter(near, 1.2)
r = E.parse(S / 'bir.osm').getroot(); N = {n.get('id'): LL(float(n.get('lon')), float(n.get('lat'))) for n in r.iter('node')}
W = [({k.get('k'): k.get('v') for k in w.iter('tag')}, [N[x.get('ref')] for x in w.iter('nd')]) for w in r.iter('way')]
def samp(A, x0, z0, st, x, z, o=1): return nd.map_coordinates(A, [(np.asarray(z) - z0) / st, (np.asarray(x) - x0) / st], order=o, mode='nearest')
oct_ = np.asarray(Image.open(S / 'near_oct.png')).astype('f4') / 255
lum = oct_.mean(2); green = oct_[..., 1] - .5 * (oct_[..., 0] + oct_[..., 2]); forest = np.clip((.20 - nd.gaussian_filter(lum, 1.0)) / .06, 0, 1) * np.clip((nd.gaussian_filter(green, 1.5) + .012) / .02, 0, 1)
WID = {'tertiary': 6.2, 'residential': 4, 'unclassified': 4.2, 'service': 3.4, 'living_street': 3.6, 'trunk': 8, 'secondary': 7, 'track': 2.6, 'path': 1.3, 'footway': 1.3, 'steps': 1.3}
roads = [(t['highway'], p) for t, p in W if t.get('highway') in WID]
landing = [p for t, p in W if t.get('name') == 'Bir Paragliding Landing Zone'][0]; tea = [p for t, p in W if t.get('crop') == 'tea']
def hero(name, x0, z0, size, n):
    st = size / n; g = x0 + np.arange(n) * st; X, Z = np.meshgrid(g, z0 + np.arange(n) * st); h = samp(near, NX, NZ, 5, X, Z, 3).astype('f4'); K = 2; near_house = np.zeros((n, n), 'f4')
    def poly(ps, w=None):
        im = Image.new('L', (n * K, n * K)); d = ImageDraw.Draw(im); q = lambda p: [((x - x0) / st * K, (z - z0) / st * K) for x, z in p]
        for p in ps:
            if w is None: d.polygon(q(p), fill=255)
            else:
                a = q(p[1]); ww = max(1, int(round(WID[p[0]] * w / st * K))); d.line(a, fill=255, width=ww, joint='curve')
                for c in a: d.ellipse([c[0] - ww / 2, c[1] - ww / 2, c[0] + ww / 2, c[1] + ww / 2], fill=255)
        return np.asarray(im.resize((n, n), Image.BOX)).astype('f4') / 255
    F = samp(forest, NX, NZ, 5, X, Z).astype('f4'); big = [q for q in roads if WID[q[0]] > 2]; R = poly(big, 1); Rp = poly([q for q in roads if WID[q[0]] <= 2.6], 1)
    if name == 'bir':
        L = poly([landing]); s = L > .5; A = np.stack([X[s], Z[s], np.ones(s.sum())], 1); c = np.linalg.lstsq(A, nd.gaussian_filter(h, 8)[s], rcond=None)[0]; plane = c[0] * X + c[1] * Z + c[2]
        e = np.clip(1 - nd.distance_transform_edt(L < .5) * st / 26, 0, 1); e = e * e * (3 - 2 * e); h = h * (1 - e) + (plane + .35 * nd.gaussian_filter(rng.normal(0, 1, (n, n)), 9) * 9) * e
        T = np.zeros((n, n), 'f4')
        for p in tea: T = np.maximum(T, poly([p]))
        fld = np.clip(1 - F * 1.6, 0, 1) * (1 - nd.gaussian_filter(L, 3)) * (1 - T); fld = nd.gaussian_filter(fld, 2); ed = np.minimum(np.minimum(X - x0, x0 + size - X), np.minimum(Z - z0, z0 + size - Z)); fld = fld * np.clip((ed - 10) / 40, 0, 1)
        q = h + .5 * nd.gaussian_filter(rng.normal(0, 1, (n, n)), 14) * 14; hs = 1.9; k = q / hs; f = k - np.floor(k); ter = (np.floor(k) + np.clip((f - .80) / .20, 0, 1)) * hs - (q - h)
        h = h * (1 - fld) + ter * fld; riser = np.clip((f - .74) / .1, 0, 1) * fld
    else:
        L = poly([p for t, p in W if 'Paragliding Takeoff' in t.get('name', '')]); T = fld = riser = np.zeros((n, n), 'f4'); h = h + .5 * nd.gaussian_filter(rng.normal(0, 1, (n, n)), 5) * 5 * .35
    # roads: level across, smooth along
    Rw = np.clip(nd.gaussian_filter(poly(big, 1.7), 1.0), 0, 1); hb = nd.gaussian_filter(h, 5 if name == 'bir' else 6); h = h * (1 - Rw) + (hb - .05) * Rw
    B = []
    for t, p in W:
        if 'building' not in t or len(p) < 4: continue
        P = np.array(p[:-1]); c = P.mean(0)
        if not (x0 + 10 < c[0] < x0 + size - 10 and z0 + 10 < c[1] < z0 + size - 10): continue
        best = None
        for a in np.linspace(0, np.pi / 2, 46)[:-1]:
            u = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); q = P @ u.T; lo, hi = q.min(0), q.max(0); ar = np.prod(hi - lo)
            if best is None or ar < best[0]: best = (ar, a, hi - lo, (lo + hi) / 2 @ u)
        ar, a, wd, c = best
        if ar < 14: continue
        i, j = int((c[0] - x0) / st), int((c[1] - z0) / st); dx, dz = X - c[0], Z - c[1]; u, v = abs(dx * np.cos(a) + dz * np.sin(a)) - wd[0] / 2, abs(-dx * np.sin(a) + dz * np.cos(a)) - wd[1] / 2; dd = np.maximum(u, v); inn = dd < 0; y = float(h[inn].mean()) if inn.any() else float(h[j, i])
        m = np.clip(1 - (dd - .5) / 4, 0, 1) * (1 - Rw); h = h * (1 - m) + y * m; near_house = np.maximum(near_house, np.clip(1 - (dd - 1) / 5, 0, 1)); fld = fld * (1 - m); riser = riser * (1 - m)
        B.append([round(float(c[0]), 2), round(y, 2), round(float(c[1]), 2), round(float(wd[0]), 1), round(float(wd[1]), 1), round(float(-a), 3), {'monastery': 1, 'industrial': 2}.get(t['building'], 0)])
    if name == 'bir': h[0] = h[0]
    h.astype('f4').tofile(D / f'{name}_h.bin'); c = samp3(oct_, X, Z)
    Image.fromarray((np.clip(np.stack([np.maximum(R, Rp * .55), F, L], 2), 0, 1) * 255).astype('u1')).save(D / f'{name}_m.png')
    nh = near_house if name == 'bir' else L * 0
    Image.fromarray((np.clip(np.stack([riser * .5 + fld * .5, T, nh], 2), 0, 1) * 255).astype('u1')).save(D / f'{name}_k.png')
    return dict(x0=x0, z0=z0, size=size, n=n), B, dict(F=F, R=nd.gaussian_filter(np.maximum(R, Rp), 1.2), L=nd.gaussian_filter(L, 2), T=T, H=nh, h=h, st=st, x0=x0, z0=z0, n=n, fld=fld, riser=riser)
def samp3(A, X, Z): return np.stack([samp(A[..., i], NX, NZ, 5, X, Z) for i in range(3)], -1)
bi, B, G = hero('bir', -760, -760, 2048, 1024); tp, B2, G2 = hero('top', 3010, -2040, 640, 1024)
print(len(B), 'houses in Bir,', len(B2), 'on top', 'landing', G['h'][380, 390], 'top', G2['h'].max())
far.astype('f4').tofile(D / 'far_h.bin'); near.astype('f4').tofile(D / 'near_h.bin')
for t in ('far', 'near'): Image.open(S / f'{t}_oct.png').save(D / f'{t}_c.jpg', quality=93)
# trees: [x, z, size, kind]; kind 0 round leafy, 1 conifer
T = []; sp = 11.; gx, gz = np.meshgrid(np.arange(NX + 40, NX + 7960, sp), np.arange(NZ + 40, NZ + 6900, sp)); gx = gx + rng.uniform(-5, 5, gx.shape); gz = gz + rng.uniform(-5, 5, gz.shape); p = samp(forest, NX, NZ, 5, gx, gz); y = samp(near, NX, NZ, 5, gx, gz); u = rng.random(gx.shape); keep = u < p * .95 + .035 * (y < 1700)
for g in (G, G2):
    ins = (gx > g['x0'] + 4) & (gx < g['x0'] + g['st'] * g['n'] - 6) & (gz > g['z0'] + 4) & (gz < g['z0'] + g['st'] * g['n'] - 6); s = lambda k: samp(g[k], g['x0'], g['z0'], g['st'], gx, gz)
    keep &= ~(ins & ((s('R') > .04) | (s('L') > .02) | (s('T') > .3) | (s('H') > .25)))
gx, gz, y = gx[keep], gz[keep], y[keep]; kind = (rng.random(len(gx)) < np.clip((y - 1500) / 900, .06, .42)).astype('f4'); size = rng.uniform(.7, 1.3, len(gx)) * np.where(p[keep] > .4, 1.12, .82)
np.stack([gx, gz, size, kind], 1).astype('f4').tofile(D / 'trees.bin'); print(len(gx), 'trees')
main = [[t, [[round(a, 1), round(b, 1)] for a, b in q]] for t, q in roads if WID[t] > 3 and any(-760 < a < 1288 and -760 < b < 1288 for a, b in q)]
json.dump(dict(bir=bi, top=tp, far=dict(x0=-24000, z0=-38000, step=40, w=1201, h=1301), near=dict(x0=NX, z0=NZ, step=5, w=1601, h=1401), houses=B, topHouses=B2, landing=[[round(a, 1), round(b, 1)] for a, b in landing], tea=[[[round(a, 1), round(b, 1)] for a, b in q] for q in tea], roads=main, nTrees=int(len(gx))), open(D / 'world.json', 'w'))
