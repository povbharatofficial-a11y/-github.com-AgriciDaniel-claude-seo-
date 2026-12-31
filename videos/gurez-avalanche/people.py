"""Sculpts the rescuers in winter clothes: smooth body shapes, posed through a walking and a digging cycle. -> data/people.bin, data/people.json"""
import json, sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from skimage.measure import marching_cubes
out = Path(__file__).resolve().parent / 'data'; V = .019; A = np.array
SKIN, COAT, LEG, BOOT, HAT, GLOVE, SCARF, WOOD, METAL, PACK = range(10)
def cone(P, a, b, r1, r2, sx=1., sz=1.):
    a, b = A(a, 'f4'), A(b, 'f4'); s = A([1 / sx, 1, 1 / sz], 'f4'); q = (P - a) * s; d = (b - a) * s; h = np.clip((q @ d) / (d @ d), 0, 1); return np.linalg.norm(q - h[..., None] * d, axis=-1) - (r1 + (r2 - r1) * h)
def ell(P, c, r, R=None): q = P - A(c, 'f4'); q = q @ R if R is not None else q; r = A(r, 'f4'); k = np.linalg.norm(q / r, axis=-1); return (k - 1) * r.min()
smin = lambda a, b, k: np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
def rx(a): c, s = np.cos(a), np.sin(a); return A([[1, 0, 0], [0, c, -s], [0, s, c]], 'f4')
def ry(a): c, s = np.cos(a), np.sin(a); return A([[c, 0, s], [0, 1, 0], [-s, 0, c]], 'f4')
def ik(a, c, l1, l2, pole): a, c = A(a, float), A(c, float); d = c - a; L = min(np.linalg.norm(d), (l1 + l2) * .995); u = d / np.linalg.norm(d); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = np.sqrt(max(0, l1 * l1 - x * x)); p = A(pole, float); p = p - u * (p @ u); p /= np.linalg.norm(p); return a + u * x + p * h, a + u * L
def pose(anim, f, long_coat=False):
    w = 2 * np.pi * f; J = {}
    if anim == 'walk':
        lean = .10; hip = A([.012 * np.sin(w), .905 + .018 * np.cos(2 * w), 0.]); yaw = .10 * np.sin(w)
        for s, ph in ((-1, 0.), (1, np.pi)):
            c = (w + ph) % (2 * np.pi) / (2 * np.pi)                # 0..0.6 on the ground, then swing
            if c < .6: z = .30 - .60 * c / .6; y = .085 + .06 * max(0, (c - .45) / .15) ** 2; pit = -.18 * max(0, 1 - c / .08) + .55 * max(0, (c - .42) / .18)
            else: q = (c - .6) / .4; z = -.30 + .60 * (q * q * (3 - 2 * q)); y = .085 + .06 * (1 - q) ** 2 + .13 * np.sin(np.pi * q); pit = .55 * (1 - q) ** 1.5 - .18 * q
            h = hip + A([s * .095, -.02, 0]); k, a = ik(h, [s * .10, y, z], .43, .42, [s * .1, 0, 1]); J['leg', s] = (h, k, a, pit)
        sw = {s: -s * np.sin(w + np.pi / 2) * .42 for s in (-1, 1)}
    else:
        c = np.sin(w); lean = .50 + .16 * c; hip = A([0, .83 - .02 * c, -.10]); yaw = .28 * np.sin(w + .9)
        for s, z in ((-1, .20), (1, -.22)): h = hip + A([s * .10, -.02, 0]); k, a = ik(h, [s * .16, .085, z], .43, .42, [s * .25, 0, 1]); J['leg', s] = (h, k, a, .12 if z < 0 else 0)
    B = ry(yaw) @ rx(lean); up = lambda v: hip + B @ A(v, 'f4'); J['hip'] = hip; J['B'] = B; J['up'] = up; J['head'] = up([0, .70, .03]) ; J['HR'] = ry(yaw * .3) @ rx(lean * .55)
    if anim == 'walk':
        for s in (-1, 1):
            sh = up([s * .195, .465, 0]); 
            if s == 1: hand = up([.24, .20, .36])                                       # torch held forward
            else: hand = sh + A([-.05 if not long_coat else -.16, -.50 * np.cos(sw[s]), .52 * np.sin(sw[s]) + .06])
            e, h = ik(sh, hand, .275, .26, [s * .55, -.35, -1]); J['arm', s] = (sh, e, h)
        J['tool'] = ('torch', J['arm', 1][2], ry(yaw) @ rx(.18) @ A([0, 0, 1.]))
    else:
        c = np.sin(w + .9); g1 = A([.05 + .16 * c, .74 + .10 * c, .44]); d = A([-.10 - .25 * c, -.62 + .20 * c, .62]); d /= np.linalg.norm(d); g0 = g1 - d * .46
        for s, h in ((-1, g1), (1, g0)): sh = up([s * .195, .465, 0]); e, h2 = ik(sh, h, .275, .26, [s * .9, -.2, -.6]); J['arm', s] = (sh, e, h2)
        J['tool'] = ('shovel', g0, d)
    return J
def sculpt(a):
    style, anim, i, n = a; J = pose(anim, i / n, style == 'pheran'); lo, hi = A([-.62, -.02, -.85]), A([.62, 1.86, 1.25 if anim == 'dig' else .85]); g = [np.arange(l, h, V, dtype='f4') for l, h in zip(lo, hi)]; P = np.stack(np.meshgrid(*g, indexing='ij'), -1); up, B, hip = J['up'], J['B'], J['hip']; D = {}
    L = (P - hip.astype('f4')) @ B; y = L[..., 1]                        # body space
    long = style == 'pheran'; bulk = {'pheran': 1.08, 'puffer': 1.10, 'parka': 1.04}[style]
    t = cone(L, [0, .03, 0], [0, .40, .005], .150 * bulk, .165 * bulk, 1.16, .86); t = smin(t, cone(L, [-.13, .445, -.005], [.13, .445, -.005], .092 * bulk, .092 * bulk), .10); t = smin(t, cone(L, [0, .44, 0], [0, .57, .015], .085, .066), .06)
    hem = -.50 if long else -.13 if style == 'puffer' else -.26; fl = .245 if long else .172 * bulk; wv = A([0, 0, 0]); kn = (J['leg', -1][1] + J['leg', 1][1]) / 2 - hip; dn = B.T @ A([0, -1., .10 if anim == 'dig' else 0.]); dn /= np.linalg.norm(dn); hv = dn * -hem + (B.T @ A([0, 0, kn[2] * .5])) * (.9 if long else .3)
    s = cone(L, [0, .12, 0], hv * 1.12, .155 * bulk, fl * (1.12 if anim == 'dig' and long else 1), 1.12, 1.0 if long else .88); s = np.maximum(s, -(-(L @ dn.astype('f4')) - hem + (.015 * np.sin(np.arctan2(L[..., 0], L[..., 2]) * 7)))); t = smin(t, s, .05)
    if long:                                              # the coat drapes over the thighs and knees
        for sd in (-1, 1): hp, k, an, _ = J['leg', sd]; q = smin(cone(P, hp, k, .125, .105), cone(P, k, k + (an - k) * .45, .105, .10), .04); t = smin(t, np.maximum(q, -(-(L @ dn.astype('f4')) - hem)), .07)
    ang = np.arctan2(L[..., 0], L[..., 2])
    if style == 'puffer': t = t - .011 * np.abs(np.sin(y * 34)) ** .6 + .006
    else: t = t - .008 * np.sin(ang * 6 + 5 * y + 1.3 * np.sin(9 * y)) * np.clip(.30 - y, 0, .5) * 3 - .004 * np.sin(y * 40 + 3 * np.sin(ang * 3)) * (np.abs(y - .15) < .22)
    if style == 'parka': t = np.minimum(t, np.maximum(cone(L, [0, .055, 0], [0, .085, 0], .176, .176, 1.14, .90), np.abs(y - .07) - .018))
    for sd in (-1, 1):
        sh, e, h = J['arm', sd]; r = .072 if not long else .082; ar = smin(cone(P, sh, e, r * bulk, .060 * bulk), cone(P, e, h + (e - h) * .10, .060 * bulk, .050 if not long else .066), .03); q = np.linalg.norm(P - e.astype('f4'), axis=-1); ar = ar - .005 * np.sin(q * 85) * np.exp(-q * 9); t = smin(t, ar, .055)
        d = (h - e) / np.linalg.norm(h - e); gl = smin(ell(P, h + d * .035, [.040, .040, .046]), cone(P, h, h + d * .075, .036, .028), .02); D[GLOVE] = np.minimum(D.get(GLOVE, 9), gl)
        hp, k, an, pit = J['leg', sd]; lg = smin(cone(P, hp, k, .092, .064), cone(P, k, an, .064, .050), .04); q = P[..., 1] - an[1]; lg = lg - .005 * np.sin(q * 60) * np.exp(-np.abs(q - .10) * 7); D[LEG] = np.minimum(D.get(LEG, 9), lg)
        F = rx(pit); toe = an + F @ A([.012 * sd, -.040, .155]); heel = an + F @ A([0, -.040, -.035]); bt = smin(cone(P, heel, toe, .046, .041, 1.05), cone(P, an + A([0, -.02, 0]), an + (k - an) * .52, .056, .066), .05); D[BOOT] = np.minimum(D.get(BOOT, 9), bt)
    D[COAT] = t; H = (P - J['head'].astype('f4')) @ J['HR']; X, Y, Z = H[..., 0], H[..., 1], H[..., 2]
    hd = ell(H, [0, .035, 0], [.076, .100, .092]); hd = smin(hd, ell(H, [0, -.035, .030], [.056, .062, .062]), .04); hd = smin(hd, cone(H, [0, .030, .088], [0, -.004, .106], .010, .015), .018); hd = smin(hd, cone(H, [-.036, .043, .078], [.036, .043, .078], .012, .012), .02)
    for q in (-1, 1): hd = np.maximum(hd, -(ell(H, [q * .031, .022, .098], [.017, .011, .016]))); hd = smin(hd, ell(H, [q * .045, -.005, .062], [.022, .020, .022]), .02); hd = smin(hd, ell(H, [q * .079, .012, -.004], [.012, .030, .019]), .008)
    hd = smin(hd, cone(H, [0, -.05, 0], [0, -.13, -.01], .050, .056), .03); D[SKIN] = hd
    if style == 'puffer': hat = np.maximum(ell(H, [0, .048, -.004], [.094, .106, .108]), -(Y - .042 + .25 * np.minimum(Z, 0))); hat = np.minimum(hat, np.maximum(ell(H, [0, .055, -.004], [.102, .13, .116]), np.abs(Y - .064 + .22 * np.minimum(Z, 0)) - .021))
    elif style == 'pheran': hat = np.maximum(cone(H, [0, .055, -.004], [0, .115, -.006], .098, .083, .96, 1.08), np.maximum(-(Y - .056), Y - .150)); hat = np.minimum(hat, np.maximum(ell(H, [0, .055, -.004], [.104, .2, .120]), np.abs(Y - .074) - .020))
    else: hood = np.abs(ell(H, [0, .030, -.022], [.122, .150, .132]) + .012) - .012; hat = np.maximum(hood, -(ell(H, [0, .025, .13], [.080, .110, .13]))); hat = smin(hat, cone(H, [0, -.10, -.04], [0, -.06, -.05], .11, .11), .03); hat = np.maximum(hat, -(ell(H, [0, .02, .13], [.074, .100, .13])))
    D[HAT] = hat; sc = np.sqrt((np.hypot(X, Z + .004) - .078) ** 2 + ((Y + .098 - .16 * Z) * .72) ** 2) - .036 - .005 * np.sin(np.arctan2(X, Z) * 9 + 60 * Y); D[SCARF] = sc if style != 'parka' else sc + .02
    if style == 'parka': D[PACK] = np.maximum(ell(L, [0, .27, -.24], [.165, .23, .115]), -9.); D[PACK] = np.minimum(D[PACK], ell(L, [0, .14, -.30], [.11, .08, .07])); 
    kind, g0, d = J['tool']; d = A(d, 'f4')
    if kind == 'shovel':
        D[WOOD] = cone(P, g0 - d * .10, g0 + d * .98, .017, .017); b0 = g0 + d * 1.0; zv = d; xv = np.cross(d, [0, 1, 0]); xv /= np.linalg.norm(xv); yv = np.cross(xv, zv); q = (P - b0.astype('f4')) @ np.stack([xv, yv, zv], 1).astype('f4'); D[METAL] = np.max([np.abs(q[..., 0]) - .125, np.abs(q[..., 1] - 1.6 * q[..., 0] ** 2) - .013, np.abs(q[..., 2] - .14) - .165], 0)
    else: D[METAL] = cone(P, g0 - d * .06, g0 + d * .13, .017, .024)
    ks = list(D); F = np.stack([D[k] for k in ks]); m = F.min(0); v, f, nn, _ = marching_cubes(m, 0., spacing=(V,) * 3); idx = tuple(np.clip(np.round(v / V).astype(int), 0, A(m.shape) - 1).T); from scipy.ndimage import map_coordinates as mc; mt = A(ks)[np.stack([mc(q, (v / V).T, order=1) for q in F]).argmin(0)]
    gr = np.gradient(m, V); no = np.stack([mc(q, (v / V).T, order=1) for q in gr], 1); no /= np.linalg.norm(no, axis=1, keepdims=True) + 1e-9
    # darken folds: how much body is just outside the surface
    occ = np.clip(mc(m, ((v + no * .07) / V).T, order=1, mode='nearest') / .07, 0, 1); tip = g0 + d * (.14 if kind == 'torch' else 0); return (style, anim, i), (v + lo).astype('f4'), (no * 127).astype('i1'), np.stack([mt, (occ * 255)], 1).astype('u1'), f.astype('u4'), [float(q) for q in tip]
if __name__ == '__main__':
    jobs = [(s, a, i, n) for s, a, n in (('puffer', 'walk', 24), ('pheran', 'walk', 24), ('parka', 'dig', 20), ('puffer', 'dig', 20), ('pheran', 'dig', 20)) for i in range(n)]; meta = {}; buf = bytearray(); preview = len(sys.argv) > 1
    if preview: jobs = [j for j in jobs if j[2] in (3, 13)]
    with Pool(2) as p:
        for (s, a, i), v, n, m, f, tip in p.imap(sculpt, jobs):
            e = dict(nv=len(v), nf=len(f), at=len(buf), tip=tip); n4 = np.zeros((len(v), 4), 'i1'); n4[:, :3] = n; m4 = np.zeros((len(v), 4), 'u1'); m4[:, :2] = m; q = np.zeros((len(v), 4), 'i2'); q[:, :3] = np.round(v * 15000).clip(-32767, 32767); buf += q.tobytes() + n4.tobytes() + m4.tobytes() + f.tobytes(); meta.setdefault(f'{s}-{a}', {})[i] = e
    name = 'people_test' if preview else 'people'; (out / f'{name}.bin').write_bytes(buf); json.dump(meta, open(out / f'{name}.json', 'w')); print(len(buf) / 1e6, 'MB', len(jobs), 'poses')
