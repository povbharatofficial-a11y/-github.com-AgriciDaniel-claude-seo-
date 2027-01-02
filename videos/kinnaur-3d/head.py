"""The face of the marble Buddha, sculpted from smooth solids -> data/buddha.bin (positions, normals, faces)"""
import json, numpy as np
from pathlib import Path
from scipy import ndimage as nd
from skimage.measure import marching_cubes
st = .0032; X, Y, Z = np.meshgrid(np.arange(-.20, .20, st), np.arange(-.26, .30, st), np.arange(-.19, .19, st), indexing='ij', sparse=True)
def el(c, r, rx=0, rz=0):   # ellipsoid, turned about x then z
    x, y, z = X - c[0], Y - c[1], Z - c[2]; y, z = y * np.cos(rx) - z * np.sin(rx), y * np.sin(rx) + z * np.cos(rx); x, y = x * np.cos(rz) - y * np.sin(rz), x * np.sin(rz) + y * np.cos(rz); q = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2); return (q - 1) * min(r)
def U(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def C(a, b, k): return -U(-a, b, k)   # a without b
f = el((0, 0, 0), (.098, .125, .108)); f = U(f, el((0, -.062, .030), (.070, .066, .066)), .035); f = U(f, el((0, -.112, .062), (.026, .020, .022)), .025)
for s in (-1, 1):
    f = U(f, el((s * .047, -.032, .064), (.034, .034, .026)), .022); f = C(f, el((s * .040, .018, .112), (.030, .013, .020)), .016); f = U(f, el((s * .039, .012, .089), (.0245, .0125, .0155)), .005); f = C(f, el((s * .039, .0035, .1055), (.0215, .0022, .0045), rz=s * .10), .003); f = U(f, el((s * .040, .038, .094), (.030, .0042, .008), rz=-s * .14), .006)
    f = U(f, el((s * .0115, -.034, .113), (.0085, .0075, .009)), .006); e = C(el((s * .104, -.022, -.004), (.013, .062, .024), rz=s * .05), el((s * .116, -.010, .004), (.008, .034, .012)), .006); f = U(f, U(e, el((s * .106, -.082, 0), (.010, .024, .013)), .012), .007)
f = U(f, el((0, .002, .108), (.0085, .036, .012), rx=-.14), .010); f = U(f, el((0, -.029, .118), (.0125, .0100, .0125)), .008)
f = U(f, el((0, -.062, .104), (.0225, .0062, .0095)), .005); f = U(f, el((0, -.0745, .1015), (.0180, .0068, .0095)), .005); f = C(f, el((0, -.0675, .1125), (.0250, .0014, .006)), .0025); f = U(f, el((0, .050, .1035), (.0055, .0055, .004)), .002)
neck = U(el((0, -.17, -.005), (.055, .10, .052)), el((0, -.25, -.01), (.12, .05, .08)), .04); f = U(f, neck, .02)
cap = U(el((0, .030, -.012), (.106, .112, .107)), el((0, .142, -.012), (.050, .050, .050)), .020); cut = .048 + .9 * np.maximum(0, -Z + .03) * -1.0   # hairline falls towards the back
cap = np.maximum(cap, (cut - Y) * .8)
g = np.random.default_rng(3); n = 620; i = np.arange(n) + .5; ph = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** .5) * i; d = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1)
bump = np.full(np.broadcast_shapes(X.shape, Y.shape, Z.shape), 1., 'f4'); ax, ay, az = X.ravel(), Y.ravel(), Z.ravel()
def curl(c, r):
    global bump
    sl = tuple(slice(max(0, int((v - r * 1.7 - o[0]) / st)), int((v + r * 1.7 - o[0]) / st) + 1) for v, o in zip(c, (ax, ay, az))); x, y, z = np.ix_(ax[sl[0]], ay[sl[1]], az[sl[2]]); bump[sl] = np.minimum(bump[sl], np.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) - r)
for q in d:
    p = np.array([0, .030, -.012]) + q * [.106, .112, .107]
    if p[1] > .052 - .9 * max(0, -p[2] + .03) and np.hypot(p[0], p[2] + .012) > (.045 if p[1] > .09 else 0): curl(p, .0098)
    p = np.array([0, .142, -.012]) + q * .050
    if p[1] > .125 and abs(ph[0]) < 9 and g.random() < .42: curl(p, .0088)
f = U(f, cap, .004); f = U(f, bump, .0035); v, t, no, _ = marching_cubes(f.astype('f4'), 0, spacing=(st,) * 3); v += [ax[0], ay[0], az[0]]; no = -no if (no * v).sum() < 0 else no; t = t[:, ::-1] if np.cross(v[t[0, 1]] - v[t[0, 0]], v[t[0, 2]] - v[t[0, 0]]) @ no[t[0, 0]] < 0 else t
D = Path(__file__).resolve().parent / 'data'; (D / 'buddha.bin').write_bytes(v.astype('<f4').tobytes() + no.astype('<f4').tobytes() + t.astype('<u4').tobytes()); json.dump(dict(nv=len(v), nf=len(t)), open(D / 'buddha.json', 'w')); print(len(v), len(t))
