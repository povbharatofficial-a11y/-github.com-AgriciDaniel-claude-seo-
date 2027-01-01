"""Sculpts two sitting rhesus macaques (metres) -> data/monkey.bin/json. usage: python monkey.py"""
import json, numpy as np
from pathlib import Path
from skimage.measure import marching_cubes
D = Path(__file__).resolve().parent / 'data'
V = lambda *a: np.array(a, 'f4'); ln = lambda v: np.sqrt((v * v).sum(-1))
def ell(p, c, r, ax=0., ay=0., az=0.):
    q = p - V(*c)
    for a, (i, j) in ((ax, (1, 2)), (ay, (2, 0)), (az, (0, 1))):
        if a: s, k = np.sin(-a), np.cos(-a); u = q.copy(); u[:, i] = q[:, i] * k - q[:, j] * s; u[:, j] = q[:, i] * s + q[:, j] * k; q = u
    r = V(*r); a = ln(q / r); b = ln(q / (r * r)) + 1e-9; return a * (a - 1) / b
def cap(p, a, b, r0, r1): a, b = V(*a), V(*b); d = b - a; t = np.clip((p - a) @ d / (d @ d), 0, 1); return ln(p - a - t[:, None] * d) - (r0 + (r1 - r0) * t)
def su(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def U(k, *L):
    r = L[0]
    for x in L[1:]: r = su(r, x, k)
    return r
def chain(p, P, R, k=.012): return U(k, *[cap(p, P[i], P[i + 1], R[i], R[i + 1]) for i in range(len(P) - 1)])
def fingers(p, h, d, n=4, L=.045, sp=.014, r=.0065, up=(0, 0, 0)):
    h, d = V(*h), V(*d); d = d / ln(d); s = np.cross(d, V(0, 1, .2)); s /= ln(s); o = []
    for i in range(n): a = h + s * (i - (n - 1) / 2) * sp; m = a + d * L * .6; o.append(chain(p, [a, m, m + d * L * .35 + V(0, -.014, 0) + V(*up)], [r, r, r * .8], .004))
    o.append(chain(p, [h - s * sp * 1.6, h - s * sp * 2.2 + d * L * .35], [r, r * .8], .004)); return U(.006, *o)
HC = (0, .475, .055)
def head(p):
    x, y, z = HC; m = lambda s, c: (s * c[0], c[1], c[2])
    a = U(.02, ell(p, (x, y + .012, z - .012), (.066, .066, .074)), ell(p, (x, y - .030, z + .055), (.036, .032, .050), .15), ell(p, (x, y + .024, z + .046), (.050, .015, .024)), *[ell(p, (s * .040, y - .020, z + .020), (.028, .034, .038)) for s in (-1, 1)])
    for s in (-1, 1): a = np.maximum(a, -ell(p, (s * .0235, y + .004, z + .078), (.0135, .0105, .018)))
    for s in (-1, 1): a = np.maximum(a, -ell(p, (s * .007, y - .022, z + .104), (.0035, .0055, .008)))
    a = np.maximum(a, -ell(p, (0, y - .047, z + .096), (.026, .0024, .022)))
    return U(.006, a, ell(p, (0, y - .014, z + .088), (.013, .013, .018)))
def ears(p): return np.minimum(*[np.maximum(ell(p, (s * .071, HC[1] + .012, HC[2] - .012), (.012, .026, .021), 0, s * .5), -ell(p, (s * .081, HC[1] + .012, HC[2] - .002), (.010, .018, .013), 0, s * .5)) for s in (-1, 1)])
def eyes(p): return np.minimum(*[ell(p, (s * .0235, HC[1] + .003, HC[2] + .062), (.0125, .0125, .0125)) for s in (-1, 1)])
def body(p, pose):
    a = U(.05, ell(p, (0, .16, -.05), (.115, .135, .115)), ell(p, (0, .285, -.01), (.098, .12, .088), .15), ell(p, (0, .385, .015), (.060, .07, .055)))
    for s in (-1, 1):
        a = su(a, chain(p, [(s * .075, .13, -.02), (s * .125, .235, .115), (s * .095, .035, .105), (s * .098, .020, .185)], [.066, .042, .026, .017]), .03)
        a = su(a, ell(p, (s * .085, .345, .0), (.045, .05, .045)), .03)
    return a
def arms(p, pose):
    L = [[(-.10, .345, .01), (-.125, .215, .075), (-.055, .095, .155), (-.050, .060, .172)], [(.10, .345, .01), (.125, .215, .075), (.055, .095, .155), (.050, .060, .172)]]
    if pose: L[1] = [(.10, .345, .01), (.165, .235, .085), (.085, .345, .175), (.075, .365, .192)]
    return U(.01, *[chain(p, q, [.038, .027, .019, .015]) for q in L])
def skin(p, pose):
    o = [fingers(p, (s * .098, .018, .18), (s * .15, -.05, 1), L=.06, r=.008, sp=.016) for s in (-1, 1)] + [fingers(p, (-.05, .055, .172), (.1, -.35, 1))]
    o.append(fingers(p, (.072, .372, .197), (-.35, .55, .5)) if pose else fingers(p, (.05, .055, .172), (-.1, -.35, 1))); return U(.004, *o)
def tail(p): t = np.linspace(0, 1, 9); return chain(p, [(.02 + .22 * a ** 1.5, .05 - .03 * a, -.15 - .17 * np.sin(a * 2.2)) for a in t], list(.022 - .009 * t), .01)
blob, meta = b'', []
for pose in (0, 1):
    F = [('fur', lambda p: U(.03, su(body(p, pose), head(p), .022), arms(p, pose), tail(p))), ('skin', lambda p: np.minimum(skin(p, pose), ears(p))), ('eye', eyes)]; full = lambda p: np.minimum(F[0][1](p), F[1][1](p))
    for name, f in F:
        vox = dict(fur=.0042, skin=.0026, eye=.0022)[name]; lo, hi = (V(-.2, -.01, -.37), V(.3, .57, .27)) if name != 'eye' else (V(-.05, .45, .09), V(.05, .51, .15)); ax = [np.arange(a, b, vox, 'f4') for a, b in zip(lo, hi)]; P = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3); d = np.concatenate([f(q) for q in np.array_split(P, len(P) // 200000 + 1)]).reshape([len(a) for a in ax]); v, t, _, _ = marching_cubes(np.pad(d, 1, constant_values=1.), 0); v = ((v - 1) * vox + lo).astype('f4'); e = .0015
        n = np.stack([f(v + e * np.eye(3, dtype='f4')[i]) - f(v - e * np.eye(3, dtype='f4')[i]) for i in range(3)], -1); n /= np.maximum(ln(n), 1e-9)[:, None]; ao = np.ones(len(v))
        for s, w in ((.008, 14.), (.025, 7.), (.07, 2.5)): ao -= w * np.clip(s - full(v + n * s), 0, None)
        if name == 'eye': ao[:] = 1
        q = v - V(*HC); bare = np.zeros(len(v)) if name == 'fur' else np.ones(len(v))
        if name == 'fur': fc = 1 - np.clip((ln((q - V(0, -.012, .075)) / V(.046, .056, .07)) - .92) / .16, 0, 1); bare = np.maximum(fc, 0)
        if ((np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]) * n[t[:, 0]]).sum(-1)).mean() < 0: t = t[:, ::-1]
        parts = [np.round(v * 50000).astype('<i2').tobytes(), np.round(n * 127).astype('i1').tobytes(), (np.stack([np.clip(ao, .12, 1), bare], 1) * 255).astype('u1').tobytes(), t.astype('<u4').tobytes()]; off = []
        for b in parts: blob += b'\0' * (-len(blob) % 4); off.append(len(blob)); blob += b
        meta.append(dict(pose=pose, name=name, verts=len(v), tris=len(t), off=off)); print(pose, name, len(v), len(t), flush=True)
(D / 'monkey.bin').write_bytes(blob); json.dump(meta, open(D / 'monkey.json', 'w'))
