"""Sculpts the statue as signed distance fields and writes statue.bin + statue.json. python sculpt.py [voxel scale]"""
import json, sys, os
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from skimage.measure import marching_cubes
Q = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
HERE = os.path.dirname(os.path.abspath(__file__))
A = lambda *v: np.array(v, np.float32)
ln = lambda v: np.sqrt((v * v).sum(-1))
def ell(p, c, r):
    q = (p - A(*c)) / A(*r); k0 = ln(q); k1 = ln(q / A(*r)); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def cone(p, a, b, ra, rb):
    a, b = A(*a), A(*b); d = b - a; h = np.clip(((p - a) @ d) / (d @ d), 0, 1); return ln(p - a - h[:, None] * d) - (ra + (rb - ra) * h)
def su(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def ss(a, b, k): return -su(-a, b, k)      # a minus b
def un(*d):
    r = d[0]
    for x in d[1:]: r = np.minimum(r, x)
    return r
def mx(*d):
    r = d[0]
    for x in d[1:]: r = np.maximum(r, x)
    return r
def box(p, c, h, r=.1):
    q = np.abs(p - A(*c)) - A(*h) + r; return ln(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r
def ring(p, c, axis, R, r, flat=1.0):
    n = A(*axis); n = n / ln(n); q = p - A(*c); h = q @ n; rad = ln(q - h[:, None] * n); return np.sqrt((rad - R) ** 2 + (h / flat) ** 2) - r
def curve(pts, n):
    pts = np.array(pts, float); P = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]]); out = []
    for i in range(1, len(P) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = P[i - 1:i + 3]; out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [pts[-1]])
def tube(p, pts, r):
    r = np.broadcast_to(r, len(pts)); return un(*[cone(p, pts[i], pts[i + 1], r[i], r[i + 1]) for i in range(len(pts) - 1)])

# ---------------------------------------------------------------- body
RS, RE, RW = (-3.85, 20.5, -.1), (-4.55, 16.3, -.45), (-4.55, 13.0, .6)
LS, LE, LW = (3.85, 20.5, -.1), (4.75, 16.2, -.5), (3.15, 13.75, 1.9)
def torso(p):
    d = ell(p, (0, 14.2, 0), (2.95, 2.3, 2.0))
    d = su(d, ell(p, (0, 16.6, .1), (2.6, 2.6, 1.75)), 1.0)
    d = su(d, ell(p, (0, 19.4, 0), (3.45, 2.8, 2.05)), 1.0)
    for s in (-1, 1):
        d = su(d, ell(p, (s * 1.55, 19.75, 1.3), (1.65, 1.1, .85)), .35)
        d = su(d, cone(p, (0, 22.8, -.3), (s * 3.1, 21.3, -.2), .85, .85), .9)
        d = su(d, ell(p, (s * 2.6, 18.6, -.6), (1.1, 2.2, 1.3)), .6)
    return d
def limbs(p):
    d = un(*[ell(p, (s * 3.85, 20.6, -.05), (1.25, 1.45, 1.35)) for s in (-1, 1)])
    d = su(d, cone(p, RS, RE, 1.12, .84), .5); d = su(d, ell(p, (-4.15, 18.5, .15), (1.0, 1.6, 1.05)), .4)
    d = su(d, cone(p, RE, RW, .88, .52), .4); d = su(d, cone(p, LS, LE, 1.12, .84), .5)
    d = su(d, ell(p, (4.25, 18.5, .15), (1.0, 1.6, 1.05)), .4); return su(d, cone(p, LE, LW, .88, .52), .4)
def hands(p):
    d = ell(p, (-4.58, 12.05, .95), (.62, .95, .5))
    for i, x in enumerate((-5.05, -4.75, -4.45, -4.15)):
        d = su(d, un(cone(p, (x, 11.75, 1.25), (x - .03, 11.0, 1.62), .2, .18), cone(p, (x - .03, 11.0, 1.62), (x, 10.35 + abs(i - 1.4) * .13, 1.5), .18, .14)), .1)
    d = su(d, cone(p, (-4.1, 12.3, 1.0), (-3.95, 11.3, 1.5), .22, .16), .15)
    e = ell(p @ np.array([[.8, .6, 0], [-.6, .8, 0], [0, 0, 1]], np.float32), tuple(np.array([2.6, 13.25, 2.35]) @ np.array([[.8, .6, 0], [-.6, .8, 0], [0, 0, 1]])), (.5, .85, .42))
    for i in range(4):
        a = np.array([2.35 - i * .0, 13.35 - i * .27, 2.6]); b = a + [-.65, -.38, .22]; c = b + [-.35, -.5, -.12]
        e = su(e, un(cone(p, a, b, .2, .18), cone(p, b, c, .18, .13)), .09)
    e = su(e, cone(p, (2.6, 13.7, 2.4), (1.95, 13.75, 2.85), .22, .16), .15)
    return un(d, e)
LEG = [((-1.5, 13.4, 0), (-1.75, 7.5, .25), (-1.75, 1.5, -.35)), ((1.45, 13.4, .1), (1.65, 7.4, .85), (1.75, 1.45, .55))]
def legs(p):
    out = []
    for s, (h, k, a) in zip((-1, 1), LEG):
        d = su(cone(p, h, k, 1.72, 1.12), cone(p, k, a, 1.05, .62), .5)
        d = su(d, ell(p, (k[0], 5.2, (k[2] + a[2]) / 2 - .35), (1.05, 1.9, 1.05)), .5)
        d = su(d, ell(p, (k[0], k[1] - .05, k[2] + .75), (.62, .75, .5)), .3)
        d = su(d, ell(p, (k[0] - s * .55, 9.0, k[2] + .4), (.75, 1.5, .95)), .4)
        f = su(cone(p, (a[0], 1.0, a[2] - .35), (a[0] + s * .25, .5, a[2] + 1.9), .72, .5), ell(p, (a[0] + s * .22, .38, a[2] + 1.6), (.88, .42, 1.0)), .4)
        for i in range(5):
            x = a[0] + s * .22 - s * .68 + s * i * .34; big = .27 - i * .025
            f = su(f, cone(p, (x, .34, a[2] + 2.2), (x + s * .03, .27, a[2] + 2.95 - i * .13), big, big * .9), .1)
        d = su(d, f, .5); out.append(np.maximum(d, -p[:, 1]))
    return un(*out)
TAIL = curve([(.2, 13, -1.9), (.3, 10, -3.0), (1.6, 6, -3.7), (3.9, 3.4, -3.4), (5.3, 2.7, -1.6), (4.6, 2.2, .1), (2.2, 1.9, -1.4), (-1, 2.1, -2.4), (-3.3, 3.6, -2.6), (-3.7, 5.6, -2.4)], 7)
def body(p): return un(su(torso(p), limbs(p), .45), hands(p), legs(p), tube(p, TAIL, np.linspace(.48, .24, len(TAIL))))
def navel(p): return ell(p, (0, 16.75, 1.95), (.16, .12, .3))

# ---------------------------------------------------------------- head, tilted down a little
ty, tx, C0 = np.radians(-7), np.radians(9), A(0, 24, 0)
RM = (np.array([[np.cos(ty), 0, np.sin(ty)], [0, 1, 0], [-np.sin(ty), 0, np.cos(ty)]]) @ np.array([[1, 0, 0], [0, np.cos(tx), -np.sin(tx)], [0, np.sin(tx), np.cos(tx)]])).astype(np.float32)
loc = lambda p: (p - C0) @ RM + C0
def head(p):
    neck = cone(p, (0, 21.6, -.2), (0, 24.3, .1), 1.2, 1.05); p = loc(p)
    d = ell(p, (0, 25.7, 0), (1.62, 1.9, 1.75))
    d = su(d, ell(p, (0, 24.55, .55), (1.28, 1.0, 1.15)), .5)
    for s in (-1, 1):
        d = su(d, ell(p, (s * .85, 25.0, 1.0), (.55, .5, .55)), .3)
        d = su(d, cone(p, (s * .2, 26.02, 1.75), (s * 1.12, 26.2, 1.22), .17, .15), .2)
    d = su(d, ell(p, (0, 24.6, 1.6), (.95, .72, .8)), .3)
    for s in (-1, 1): d = ss(d, ell(p, (s * .62, 25.62, 1.85), (.42, .21, .36)), .2)
    for s in (-1, 1):
        eye = ell(p, (s * .62, 25.6, 1.33), (.38, .27, .36)); d = su(d, eye, .04)
        d = np.minimum(d, np.maximum(ell(p, (s * .62, 25.62, 1.36), (.43, .3, .39)), 25.52 - p[:, 1] + .05 * np.abs(p[:, 0] - s * .62)))
    d = su(d, cone(p, (0, 25.85, 1.68), (0, 25.16, 2.2), .17, .27), .18)
    for s in (-1, 1): d = su(d, ell(p, (s * .25, 25.06, 2.15), (.2, .15, .2)), .08)
    for s in (-1, 1): d = ss(d, ell(p, (s * .14, 24.96, 2.4), (.07, .05, .12)), .04)
    lip = curve([(-.8, 24.2, 1.95), (-.42, 24.4, 2.3), (0, 24.46, 2.42), (.42, 24.4, 2.3), (.8, 24.2, 1.95)], 4)
    d = ss(d, tube(p, lip, .045), .09); d = su(d, ell(p, (0, 24.22, 2.05), (.5, .15, .28)), .08); d = su(d, ell(p, (0, 23.85, 1.3), (.5, .35, .45)), .3)
    cheek = np.clip((np.abs(p[:, 0]) - .85) / .3, 0, 1) * np.clip((25.4 - p[:, 1]) / .4, 0, 1); d = d - .02 * cheek * np.sin(p[:, 1] * 22 + np.abs(p[:, 0]) * 14)
    for s in (-1, 1):
        e = ell(p, (s * 1.78, 25.55, .0), (.2, .62, .42)); e = ss(e, ell(p, (s * 1.98, 25.6, .12), (.16, .38, .22)), .1); d = su(d, e, .12)
    return su(d, neck, .5)
def hair(p):
    q = loc(p); d = ell(q, (0, 24.9, -.65), (1.85, 1.9, 1.45)); d = su(d, ell(p, (0, 22.9, -1.1), (2.35, .95, 1.0)), .6)
    for s in (-1, 1):
        d = su(d, cone(q, (s * 1.55, 25.4, -.3), (s * 1.85, 23.5, -.05), .42, .55), .3)
        d = su(d, ell(p, (s * 2.1, 22.85, .0), (.78, .6, .75)), .3)
    a = np.arctan2(p[:, 0], -p[:, 2]); return d + .055 * np.sin(a * 17 + p[:, 1] * 1.5)

# ---------------------------------------------------------------- cloth
def hem(p): x = p[:, 0]; return np.where(p[:, 2] > 0, np.interp(x, [-3.2, -.6, .4, 2.6, 3.4], [12.7, 12.4, 10.6, 9.9, 9.9]), 11.6).astype(np.float32)
def skirt0(p):
    d = su(ell(p, (0, 14.2, 0), (2.95, 2.3, 2.0)), un(*[cone(p, h, k, 1.75, 1.15) for h, k, _ in LEG]), 1.1)
    return su(d, ell(p, (1.1, 12.0, 1.0), (1.9, 2.3, 1.2)), .8)
def skirt(p):
    d = skirt0(p) - .2; x, y = p[:, 0], p[:, 1]
    ang = np.arctan2(x + .5, 15.6 - y); fan = np.sin(ang * 19) * np.clip((15.4 - y) / 2, 0, 1); wrap = np.sin((y + .10 * x * x) * 9.5)
    w = np.clip((x + .9) / .6, 0, 1) * np.clip((14.8 - y) / .8, 0, 1) * (p[:, 2] > -.5)
    return mx(d - .06 - .13 * (fan * w + wrap * (1 - w)), hem(p) - y, y - 15.3, -(skirt0(p) + .1))
def shawl(p):
    x, y, z = p.T; t = su(torso(p), limbs(p), .45)
    over = mx(t - .24 - .09 * np.sin(x * 10 + y * .8), -(t + .1), x + 2.25, -4.75 - x, 15.0 + np.clip(z * .8 + .5, 0, 1) * (2.6 - (x + 2.3) * .9) - y)
    back = box(p, (-3.35, 13.4, -1.85 ), (1.15, 7.6, .22), .15) - .1 * np.sin(x * 9 + np.sin(y * .5) * .6)
    side = box(p, (4.6 , 10.4, -1.0), (.24, 5.4, 1.15), .15) - .1 * np.sin(z * 9 + np.sin(y * .6) * .5)
    side = un(side, box(p, (3.9, 11.2, -1.75), (.8, 4.8, .2), .15) - .09 * np.sin(x * 10))
    wrapd = mx(cone(p, LE, (3.75, 14.65, 1.0), 1.12, .8) - .07 * np.sin((x - z) * 6 + y * 3), y - 16.6)
    return un(over, back * .8, side * .8, wrapd)

# ---------------------------------------------------------------- gold and garland
def gold(p):
    x, y, z = p.T; q = loc(p); X, Y, Z = q.T
    s0 = su(torso(p), skirt0(p), .3); th = np.arctan2(x, z)
    belt = mx(np.abs(s0 - .26) - .14, np.abs(y - 15.35 - .1 * np.cos(th)) - .42) - .035 * np.sin(th * 26) * (np.abs(y - 15.4) < .25)
    med = un(ell(p, (-.05, 15.35, 2.3), (.72, .82, .28)), ring(p, (-.05, 15.35, 2.42), (0, 0, 1), .42, .09), ell(p, (-.05, 15.35, 2.55), (.2, .24, .15)))
    hb = mx(np.abs(skirt0(p) - .3) - .1, np.abs(y - hem(p) - .22) - .2, x + .9)
    hb2 = mx(np.abs(skirt0(p) - .32) - .09, np.abs(y - hem(p) - .2) - .17, .8 - x, -z)
    def band(a, b, t, R, r, f=1.): a, b = np.array(a), np.array(b); return ring(p, a + (b - a) * t, b - a, R, r, f)
    arms = un(band(RS, RE, .5, 1.08, .1, 1.6), band(RS, RE, .6, 1.05, .07), band(LS, LE, .5, 1.08, .1, 1.6), band(LS, LE, .6, 1.05, .07), ell(p, (-5.25, 18.25, .0), (.18, .45, .42)), ell(p, (5.4, 18.25, .1), (.18, .45, .42)),
              band(RE, RW, .93, .66, .12, 1.4), band(LE, LW, .95, .66, .12, 1.4), *[ring(p, (a[0], 1.95, a[2] + .0), (0, 1, .1), .86, .13, 1.2) for _, _, a in LEG])
    # crown
    q = q - A(0, .42, 0); Y = Y - .42
    a = np.arctan2(X, Z); dome = mx(ell(q, (0, 27.0, -.05), (1.98, 2.75, 2.08)), 26.75 - Y)
    top = 27.35 + .75 * np.exp(-(a / .55) ** 2) + .22 * np.abs(np.cos(a * 4))
    rel = .05 * np.sin(a * 24) * np.sin((Y - 26.6) * 11)
    band_ = mx(np.abs(ell(q, (0, 26.9, -.05), (1.98, 3.2, 2.08))) - .1 - rel, 26.35 - Y, Y - top)
    rim = ring(q, (0, 26.45, -.05), (0, 1, 0), 2.0, .12)
    prof = [(29.55, 1.2), (29.72, 1.22), (29.85, .75), (30.35, .55), (30.5, .82), (30.65, .8), (30.8, .42), (31.0, .58), (31.2, .55), (31.35, .28), (31.55, .4), (31.8, .52), (32.1, .42), (32.6, .16), (33.1, .03)]
    r = np.interp(Y, [a for a, _ in prof], [b for _, b in prof]); fin = mx((np.sqrt(X * X + Z * Z) - r) * .7, 29.3 - Y, Y - 33.1)
    ear = un(*[ring(q, (s * 1.85, 24.3, .05), (1, 0, .3), .24, .07) for s in (-1, 1)])
    # mace
    T, B = np.array([-4.65, 11.7, 1.35]), np.array([-5.0, 2.7, 2.9]); ax = (B - T) / np.linalg.norm(B - T); v = p - A(*T); h = v @ A(*ax); rad = ln(v - h[:, None] * A(*ax)); L = np.linalg.norm(B - T)
    shaft = mx((rad - .3 - .06 * np.sin(h * 7)) * .8, -h, h - L); knob = ell(p, T, (.42, .35, .42))
    pa = np.arctan2(p[:, 0] - B[0], p[:, 2] - B[2]); ball = (ell(p, B, (1.5, 1.4, 1.5)) - .1 * np.abs(np.sin(pa * 9))) * .8
    collar = un(ring(p, B - ax * 1.45, ax, .5, .2), ring(p, B - ax * 1.95, ax, .4, .13)); foot = cone(p, B + ax * 1.3, B + ax * 1.9, .5, .25)
    return un(belt, med, hb, hb2, arms, dome, band_, rim, fin, ear, shaft, knob, ball, collar, foot)
def rest(xy, lift):                         # drop a curve onto the chest
    out = []
    for x, y in xy:
        zs = np.linspace(4, -1, 400, dtype=np.float32); d = torso(np.stack([np.full(400, x), np.full(400, y), zs], 1).astype(np.float32)); k = np.argmax(d < lift); out.append((x, y, zs[k]))
    return out
half = [(1.45, 22.0), (1.6, 21.0), (1.4, 19.9), (1.0, 18.8), (.95, 17.8), (.95, 17.0), (.6, 16.55), (0, 16.45)]
GR = rest(half, .2); GL = [(-x, y, z) for x, y, z in reversed(GR[:-1])]
GC = curve([(0, 22.9, -1.4), (1.3, 22.9, -1.2), *GR, *GL, (-1.3, 22.9, -1.2), (0, 22.9, -1.4)], 6)
def garland(p): return tube(p, GC, .36) - .055 * (np.sin(p[:, 0] * 13) * np.sin(p[:, 1] * 13) * np.sin(p[:, 2] * 13)) - .03 * np.sin(p[:, 1] * 27 + p[:, 0] * 19)
NK = rest([(np.sin(a) * 1.35, 22.0 - np.cos(a) * 1.05) for a in np.linspace(-1.25, 1.25, 11)], .06)
def necklace(p): return un(*[ell(p, c, (.2, .27, .13)) for c in NK], tube(p, np.array(NK) + [0, .3, -.02], .07))

# ---------------------------------------------------------------- meshing
GROUPS = [('body', lambda p: ss(body(p), navel(p), .15), (-6, 0, -4.6), (6.2, 24, 4.2), .075), ('head', head, (-2.4, 21.6, -2.3), (2.4, 28, 3.2), .05), ('hair', hair, (-3.2, 21.5, -2.6), (3.2, 27.2, 1.4), .065),
          ('cloth', lambda p: un(skirt(p), shawl(p)), (-5.2, 4.5, -3), (5.6, 23, 3.8), .075), ('gold', gold, (-6.8, 0, -3), (6, 33.4, 5), .07), ('garland', lambda p: un(garland(p), necklace(p)), (-2.6, 15.6, -2.8), (2.6, 23.6, 3.6), .055)]
pool = ThreadPoolExecutor(4)
def ev(f, p): return np.concatenate(list(pool.map(f, np.array_split(p, max(1, len(p) // 60000)))))
FULL = lambda p: un(body(p), head(p), hair(p), skirt(p), shawl(p), gold(p), garland(p))
lerp = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[:, None]
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255
def colour(name, p):
    y = p[:, 1]; pink, red = hexc('f97c89'), hexc('cf3b46')
    if name == 'gold': return np.tile(hexc('d9a945'), (len(p), 1))
    if name == 'garland': return np.where((necklace(p) < garland(p))[:, None], hexc('f0959a'), hexc('8f1420'))
    c = lerp(red, pink, (y - 8.5) / 6)
    if name == 'head':
        q = loc(p); X, Y, Z = q.T; u = (np.abs(np.hypot(X, np.minimum(Y - 26.25, 0) * .8) - .17) < .045) & (Y < 26.75) & (Y > 26.0) | (np.abs(X) < .035) & (Y > 26.15) & (Y < 26.7)
        c[u & (Z > 1)] = hexc('a01826'); lid = (np.abs(Y - 25.5) < .045) & (np.abs(np.abs(X) - .62) < .36) & (Z > 1.3); c[lid] = hexc('5a1a20')
        c[(np.abs(Y - 26.17) < .06) & (np.abs(np.abs(X) - .65) < .42) & (Z > 1.1)] = hexc('c04a58'); c[(np.abs(Y - 24.44 + .3 * X * X) < .05) & (np.abs(X) < .75) & (Z > 1.8)] = hexc('a83444')
    if name == 'cloth': c = c * .96
    return c
blob, meta = b'', []
for name, f, lo, hi, vox in GROUPS:
    vox *= Q; ax = [np.arange(a, b + vox, vox, np.float32) for a, b in zip(lo, hi)]; shape = tuple(map(len, ax))
    P = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3); D = np.pad(ev(f, P).reshape(shape), 1, constant_values=1.)
    v, t, _, _ = marching_cubes(D, 0); v = ((v - 1) * vox + lo).astype(np.float32); e = .03
    n = np.stack([ev(f, v + e * np.eye(3, dtype=np.float32)[i]) - ev(f, v - e * np.eye(3, dtype=np.float32)[i]) for i in range(3)], -1); n /= np.maximum(ln(n), 1e-9)[:, None]
    ao = np.ones(len(v))
    for d, w in ((.15, 1.2), (.4, .7), (1.0, .35), (2.2, .16)): ao -= w * np.clip(d - ev(FULL, (v + n * d).astype(np.float32)), 0, None)
    ao = np.clip(ao, .18, 1); col = np.clip(colour(name, v) * 255, 0, 255)
    t = t[:, ::-1] if ((np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]) * n[t[:, 0]]).sum(-1)).mean() < 0 else t
    parts = [np.round(v * 900).astype('<i2').tobytes(), np.round(n * 127).astype('i1').tobytes(), np.concatenate([col, ao[:, None] * 255], 1).astype('u1').tobytes(), t.astype('<u4').tobytes()]
    off = []
    for b in parts: blob += b'\0' * (-len(blob) % 4); off.append(len(blob)); blob += b
    meta.append(dict(name=name, verts=len(v), tris=len(t), off=off)); print(name, shape, len(v), len(t), flush=True)
open(HERE + '/statue.bin', 'wb').write(blob); json.dump(meta, open(HERE + '/statue.json', 'w')); print(len(blob) / 1e6, 'MB')
