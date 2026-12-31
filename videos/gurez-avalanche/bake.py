"""Real elevation data of Gurez/Tulail (open AWS Terrain Tiles) -> snow valley the page can draw.
usage: python bake.py path/to/H.npy  ->  data/*.png, data/*.bin, data/world.json. The village position and houses are illustrative."""
import sys, json, time
from pathlib import Path
import numpy as np, numba as nb
from scipy.ndimage import gaussian_filter as gf, map_coordinates as mc, zoom
from PIL import Image
out = Path(__file__).resolve().parent / 'data'; T0 = time.time(); S = 31.46; EX = 1.22; OX, OZ = 1335.0, 929.0; BASE = 2672.0
SUN = np.array([-.62, .52, .46]); SUN /= np.linalg.norm(SUN); rng = np.random.default_rng(7)
def log(*a): print(round(time.time() - T0, 1), *a, flush=True)
@nb.njit(parallel=True, fastmath=True, cache=True)
def noise(n, m, f, seed, kind, octs):
    o = np.zeros((n, m), np.float32)
    def h(i, j): 
        k = (i * 374761393 + j * 668265263 + seed * 1442695041) & 0xffffffff; k = ((k ^ (k >> 13)) * 1274126177) & 0xffffffff; return ((k ^ (k >> 16)) & 0xffff) / 65535.
    for y in nb.prange(n):
        for x in range(m):
            s = 0.; a = .5; X = x * f; Y = y * f; w = 1.
            for k in range(octs):
                i = int(np.floor(X)); j = int(np.floor(Y)); u = X - i; v = Y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
                q = (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
                if kind: q = 1 - abs(2 * q - 1); q = q * q * w; w = min(1., q * 1.7)
                s += a * q; a *= .5; X, Y = X * 1.62 + Y * 1.2 + 5.1, Y * 1.62 - X * 1.2 + 9.7
            o[y, x] = s
    return o
@nb.njit(cache=True, fastmath=True)
def erode(H, n, seed):
    np.random.seed(seed); N = H.shape[0]
    for d in range(n):
        x = np.random.random() * (N - 5) + 2; y = np.random.random() * (N - 5) + 2; dx = dy = 0.; v = 1.; w = 1.; c = 0.
        for s in range(70):
            i = int(x); j = int(y); u = x - i; q = y - j; a = H[j, i]; b = H[j, i + 1]; e = H[j + 1, i]; f = H[j + 1, i + 1]
            gx = (b - a) * (1 - q) + (f - e) * q; gy = (e - a) * (1 - u) + (f - b) * u; h = a * (1 - u) * (1 - q) + b * u * (1 - q) + e * (1 - u) * q + f * u * q
            dx = dx * .25 - gx * .75; dy = dy * .25 - gy * .75; l = (dx * dx + dy * dy) ** .5
            if l < 1e-6: break
            dx /= l; dy /= l; x += dx; y += dy
            if x < 2 or y < 2 or x > N - 4 or y > N - 4: break
            I = int(x); J = int(y); U = x - I; Q = y - J; h2 = H[J, I] * (1 - U) * (1 - Q) + H[J, I + 1] * U * (1 - Q) + H[J + 1, I] * (1 - U) * Q + H[J + 1, I + 1] * U * Q; D = h2 - h
            cap = max(-D, .02) * v * w * 2.2
            if c > cap or D > 0: am = min(D, c) if D > 0 else (c - cap) * .3; c -= am
            else: am = -min((cap - c) * .28, -D); c -= am
            H[j, i] += am * (1 - u) * (1 - q); H[j, i + 1] += am * u * (1 - q); H[j + 1, i] += am * (1 - u) * q; H[j + 1, i + 1] += am * u * q
            v = min(6., (max(0., v * v - D)) ** .5); w *= .985
@nb.njit(parallel=True, fastmath=True, cache=True)
def shadow(H, sx, sy, sz, px, soft, steps):
    n, m = H.shape; o = np.ones((n, m), np.float32); l = (sx * sx + sz * sz) ** .5; ux = sx / l; uz = sz / l; tan = sy / l; top = H.max()
    for y in nb.prange(n):
        for x in range(m):
            h0 = H[y, x] + .25; r = 1.; d = 1.
            for k in range(steps):
                X = x + ux * d; Y = y + uz * d; i = int(X); j = int(Y)
                if i < 0 or j < 0 or i >= m or j >= n: break
                ray = h0 + d * px * tan
                if ray > top: break
                r = min(r, .5 + (ray - H[j, i]) / (d * px * soft))
                if r <= 0: break
                d *= 1.012; d += .8
            o[y, x] = max(0., min(1., r))
    return o
@nb.njit(parallel=True, fastmath=True, cache=True)
def ao(H, px, dirs, steps):
    n, m = H.shape; o = np.zeros((n, m), np.float32)
    for y in nb.prange(n):
        for x in range(m):
            s = 0.
            for a in range(dirs):
                ux = np.cos(a * 6.2832 / dirs + .2); uz = np.sin(a * 6.2832 / dirs + .2); t = 0.; d = 1.
                for k in range(steps):
                    i = int(x + ux * d); j = int(y + uz * d)
                    if i < 0 or j < 0 or i >= m or j >= n: break
                    t = max(t, (H[j, i] - H[y, x]) / (d * px)); d = d * 1.35 + .5
                s += 1 - t / (1 + t * t) ** .5
            o[y, x] = s / dirs
    return o
sm = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
def slope(H, px): gy, gx = np.gradient(H, px); return gx, gy, np.hypot(gx, gy)
def png(name, *ch): Image.fromarray(np.dstack([np.clip(c * 255 + .5, 0, 255) for c in ch]).astype('u1')).save(out / name, compress_level=4)
def normal(name, H, px): gx, gy, _ = slope(H, px); l = 1 / np.sqrt(gx * gx + gy * gy + 1); png(name, -gx * l * .5 + .5, l, -gy * l * .5 + .5)
W = (gf(np.load(sys.argv[1]).astype('f4'), .7) - BASE) * EX
# ---- far: the whole region, 64 x 48 km
F = zoom(W, 2, order=1)[:3072, :4096]; F = gf(F, 1.2); _, _, s0 = slope(F, S / 2); F += (noise(3072, 4096, .11, 3, 1, 5) - .3) * 60 * np.clip(s0, 0, 1.1); gx, gy, sl = slope(F, S / 2); n1 = noise(3072, 4096, .03, 5, 0, 5)
sh = shadow(F, *SUN, S / 2, .10, 260); A = ao(F[::2, ::2], S, 12, 14); A = zoom(A, 2, order=1); alt = F / EX + BASE
forest = sm(.42, .60, n1 + .22 * np.clip(-gy, -1, 1) * -1 * .6) * sm(3350, 2950, alt) * sm(.22, .4, sl) * sm(34, 0, np.maximum(0, 2380 - alt)); png('far_a.png', sm(.92, 1.45, sl + (n1 - .5) * .6), np.zeros_like(sl), forest); png('far_b.png', sh, A, sh); normal('far_n.png', F, S / 2); log('far')
# ---- hero: 4 km of Tulail valley, with fine detail added
N = 2048; C = 128; X0, Y0 = 1276, 841; px = C * S / N; g = np.arange(N) * C / N; yy, xx = np.meshgrid(g + Y0, g + X0, indexing='ij'); H = mc(W, [yy, xx], order=3).astype('f4'); H0 = H.copy(); _, _, s0 = slope(gf(H, 8), px)
H += ((noise(N, N, .013, 11, 1, 7) - .32) * 50 + (noise(N, N, .045, 14, 1, 5) - .32) * 26) * sm(.12, .75, s0) + (noise(N, N, .05, 12, 0, 6) - .5) * 9 * sm(.1, .5, s0); erode(H, 900000, 3); log('eroded')
e = np.minimum.outer(np.minimum(np.arange(N), N - 1 - np.arange(N)), np.full(N, N)); e = np.minimum(e, e.T); H = H0 + (H - H0) * sm(10, 170, e)
wx = lambda i: (X0 + np.asarray(i) * C / N - OX) * S; wz = lambda j: (Y0 + np.asarray(j) * C / N - OZ) * S; ix = lambda x: (np.asarray(x) / S + OX - X0) * N / C; iz = lambda z: (np.asarray(z) / S + OZ - Y0) * N / C
flat = gf(sm(.30, .10, s0), 10); H = H * (1 - flat) + gf(H, 14) * flat
# river along the valley floor
js = np.array([np.argmin(gf(H0[:, i], 12)[880:N - 40]) + 880 for i in range(0, N, 32)], 'f4'); js = np.interp(np.arange(N), np.arange(0, N, 32), gf(js, 1.6)) + 9 * np.sin(np.arange(N) / 70) + 5 * np.sin(np.arange(N) / 31 + 1)
dr = np.abs(np.arange(N)[:, None] - js[None]) * px / np.sqrt(1 + np.gradient(js) ** 2)[None]; rl = gf(np.array([H[int(js[i]), i] for i in range(N)]), 40) - 3.2; hw = 10 + 4 * np.sin(np.arange(N) / 53)[None]; bank = sm(hw - 2, hw + 13, dr); H = np.where(dr < 60, (rl[None] - 1) * (1 - bank) + H * bank, H); water = sm(hw + 1.5, hw - 1, dr + (noise(N, N, .09, 21, 0, 4) - .5) * 9)
# where the snow runs: steepest way down from under the ridge
K = gf(H, 22); gyk, gxk = np.gradient(K); best = None
for si, sj in [(a, b) for a in range(760, 1140, 20) for b in (680, 740, 800, 860)]:
    x, y = float(si), float(sj); P = [(x, y)]; 
    for k in range(900):
        a, b = gxk[int(y), int(x)], gyk[int(y), int(x)]; l = np.hypot(a, b) + 1e-6
        if l * 1 / px < .05 or not (20 < x < N - 20 and 20 < y < N - 20): break
        x -= a / l * 2; y -= b / l * 2; P.append((x, y))
    P = np.array(P); drop = K[int(P[0, 1]), int(P[0, 0])] - K[int(P[-1, 1]), int(P[-1, 0])]; sc = drop - max(0, js[int(P[-1, 0])] - P[-1, 1] - 170) * 2 - abs(P[-1, 0] - P[0, 0]) * .8
    if best is None or sc > best[0]: best = (sc, drop, P)
P = best[2]; log('path drop', best[1], 'len', len(P) * 2 * px, 'start', wx(P[0, 0]), wz(P[0, 1]), 'end', wx(P[-1, 0]), wz(P[-1, 1]))
d = P[-1] - P[-25]; d = d / np.linalg.norm(d); P = np.vstack([P, P[-1] + d * np.arange(2, 120, 2)[:, None]]); P = np.column_stack([gf(P[:, 0], 14), gf(P[:, 1], 14)])
end = P[-59]; vx = float(wx(end[0])); vz = float(wz(js[int(end[0])] - 85)); dp = np.full((N, N), 1e9, 'f4'); yy, xx = np.mgrid[0:N, 0:N]
for k in range(0, len(P), 6): dp = np.minimum(dp, np.hypot(xx - P[k, 0], yy - P[k, 1]) * px)
gx, gy, sl = slope(gf(H, 1.2), px); at = lambda A, x, z: A[int(np.clip(iz(z), 0, N - 1)), int(np.clip(ix(x), 0, N - 1))]
road = np.zeros((N, N), 'f4'); rdj = js - 30 / 1.0; rd = np.abs(np.arange(N)[:, None] - gf(rdj, 25)[None]) * px; road = sm(4.2, 2.8, rd)
# houses near the foot of the slope, on the flat side of the river
hs = []; tries = 0
while len(hs) < 38 and tries < 60000:
    tries += 1; x = vx + rng.normal(0, 130); z = vz + rng.normal(0, 60)
    if at(sl, x, z) > .24 or at(dr, x, z) < 34 or z > wz(at(np.broadcast_to(js[None], (N, N)), x, z)) or abs(at(rd, x, z)) < 12: continue
    if any(np.hypot(x - q[0], z - q[1]) < 23 for q in hs): continue
    hs.append([x, z, float(rng.choice([0, 1.571]) + rng.normal(.12, .13)), float(rng.uniform(.85, 1.2)), float(at(H, x, z))])
log('houses', len(hs), 'village', vx, vz)
for x, z, r, s, h in hs: H[(np.hypot(wx(xx[0])[None] - x, wz(yy[:, 0])[:, None] - z) < 8)] = h      # a level pad under every house
H = np.where(road > .05, gf(H, 3), H)
fm = noise(N, N, .012, 31, 0, 5); tr = []; tries = 0; keep = {}
while len(tr) < 15000 and tries < 900000:
    tries += 1; i = rng.integers(6, N - 6); j = rng.integers(6, N - 6); s = sl[j, i]; h = H[j, i]
    if s < .16 or s > 1.35 or h > 900 or h < 4 or dp[j, i] < 62 + 30 * fm[j, i] or dr[j, i] < 24 or road[j, i] > .02: continue
    if rng.random() > sm(.40, .60, fm[j, i] + (.10 if gy[j, i] < 0 else 0)) * sm(900, 480, h): continue
    c = (i // 3, j // 3)
    if c in keep: continue
    x, z = float(wx(i + rng.random())), float(wz(j + rng.random()))
    if any(np.hypot(x - q[0], z - q[1]) < 13 for q in hs): continue
    keep[c] = 1; tr.append([x, z, float(H[j, i]), float(rng.uniform(9, 21) * (1 - .35 * sm(500, 900, h)))])
log('trees', len(tr))
B = zoom(H, 2, order=1).astype('f4'); B0 = B.copy(); p2 = px / 2; yy2, xx2 = np.mgrid[-14:15, -14:15]
for x, z, h, t in tr:
    i, j = int(ix(x) * 2), int(iz(z) * 2)
    if 15 < i < 4080 and 15 < j < 4080: r = np.hypot(xx2, yy2) * p2; B[j - 14:j + 15, i - 14:i + 15] = np.maximum(B[j - 14:j + 15, i - 14:i + 15], np.where(r < t * .2, h + t * (1 - r / (t * .22)), -1e9))
for x, z, r, s, h in hs:
    i, j = int(ix(x) * 2), int(iz(z) * 2); X, Z = xx2 * p2, yy2 * p2; u = X * np.cos(r) - Z * np.sin(r); v = X * np.sin(r) + Z * np.cos(r); B[j - 14:j + 15, i - 14:i + 15] = np.maximum(B[j - 14:j + 15, i - 14:i + 15], np.where((abs(u) < 6 * s) & (abs(v) < 4.6 * s), h + (7.2 - abs(v) * .62) * s, -1e9))
sh = shadow(B, *SUN, p2, .035, 330); log('shadow'); s1 = shadow(H, *SUN, px, .06, 300); A = ao(H, px, 14, 15); A2 = ao(B[::1, ::1], p2, 8, 7)
rock = sm(.98, 1.32, sl + (noise(N, N, .06, 41, 0, 5) - .5) * .85); up = lambda a: zoom(a, 2, order=1)
rock = rock * sm(25, 90, dp); png('hero_a.png', up(rock), up(water), up(road)); png('hero_b.png', sh, np.minimum(up(A), .35 + .65 * A2), up(s1)); normal('hero_n.png', B0 + (noise(4096, 4096, .16, 51, 0, 5) - .5) * .9 * up(1 - water), p2)
gf(H, .6)[::2, ::2].astype('f4').tofile(out / 'hero_h.bin'); F[::3, ::3].astype('f4').tofile(out / 'far_h.bin')
r4 = lambda a: [round(float(v), 3) for v in a]
json.dump(dict(sun=r4(SUN), hero=dict(n=1024, x0=float(wx(0)), z0=float(wz(0)), size=C * S), far=dict(w=1366, h=1024, x0=-OX * S, z0=-OZ * S, step=S * 1.5, sx=4096 * S / 2, sz=3072 * S / 2), path=[r4((wx(a), at(H, wx(a), wz(b)), wz(b))) for a, b in P[::4]], houses=[r4(h) for h in hs], trees=[r4(t) for t in tr], river=[r4((wx(i), rl[i], wz(js[i]))) for i in range(0, N, 32)], village=[vx, float(at(H, vx, vz)), vz], end=len(P[::4]) - 15), open(out / 'world.json', 'w')); log('done')
q = np.asarray(Image.open(out / 'hero_b.png').resize((1000, 1000)))[..., 0] / 255.; a = np.asarray(Image.open(out / 'hero_a.png').resize((1000, 1000))) / 255.; im = np.dstack([.25 + .7 * q] * 3) * (1 - a[..., :1] * .6) * (1 - a[..., 1:2] * np.array([.8, .5, .4])); im = (im * 255).astype('u1')
for k in P[::4]: im[int(k[1] * 1000 / N) - 1:int(k[1] * 1000 / N) + 1, int(k[0] * 1000 / N) - 1:int(k[0] * 1000 / N) + 1] = (255, 0, 0)
for h in hs: i, j = int(ix(h[0]) * 1000 / N), int(iz(h[1]) * 1000 / N); im[j - 1:j + 2, i - 1:i + 2] = (255, 160, 0)
Image.fromarray(im).save(sys.argv[2])
