"""Sculpts the sheep and the dog of the meadow and the lane: soft-joined body parts in a distance field, turned into one smooth skin.
usage: python animals.py   ->  data/animal_*.bin, data/animals.json   (x right, y up, z forward, metres)"""
import json, numpy as np
from skimage.measure import marching_cubes
from scipy import ndimage as nd
OUT = {}
def cap(P, a, b, ra, rb):
    a, b = np.array(a, 'f4'), np.array(b, 'f4'); d = b - a; t = np.clip(((P - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(P - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
def ell(P, c, r, pitch=0):
    q = P - np.array(c, 'f4'); s, k = np.sin(pitch), np.cos(pitch); q = np.stack([q[..., 0], q[..., 1] * k + q[..., 2] * s, -q[..., 1] * s + q[..., 2] * k], -1); r = np.array(r, 'f4'); n = np.linalg.norm(q / r, axis=-1); m = np.linalg.norm(q / r ** 2, axis=-1); return n * (n - 1) / np.maximum(m, 1e-5)
def sm(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def worley(P, f, seed):
    rng = np.random.default_rng(seed); c = np.floor(P * f).astype(int); best = np.full(P.shape[:-1], 9., 'f4'); T = rng.random((32, 32, 32, 3)).astype('f4')
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for k in (-1, 0, 1):
                q = c + [i, j, k]; best = np.minimum(best, np.linalg.norm(q + T[q[..., 0] & 31, q[..., 1] & 31, q[..., 2] & 31] - P * f, axis=-1))
    return best
def build(name, lo, hi, st, field):
    ax = [np.arange(a, b, st, dtype='f4') for a, b in zip(lo, hi)]; P = np.stack(np.meshgrid(*ax, indexing='ij'), -1); d, col = field(P); d = nd.gaussian_filter(d, .6)
    v, f, n, _ = marching_cubes(d, 0); C = np.stack([nd.map_coordinates(col[..., i], v.T, order=1) for i in range(3)], 1); v = v * st + np.array(lo); n = -n if (n * (v - v.mean(0))).sum() < 0 else n
    np.concatenate([v.astype('<f4').ravel(), n.astype('<f4').ravel(), C.astype('<f4').ravel()]).tofile(f'data/animal_{name}.bin'); f.astype('<u4').tofile(f'data/animal_{name}_i.bin'); OUT[name] = [len(v), len(f)]; print(name, len(v), len(f))
def leg(P, hip, knee, hock, foot, r, s=1):   # upper, lower, hoof
    d = sm(cap(P, hip, knee, r[0], r[1]), cap(P, knee, hock, r[1], r[2]), .03); d = sm(d, cap(P, hock, foot, r[2], r[2] * 1.05), .015); return d
def sheep(pose, wool, face, horns=0, seed=1):
    graze, walk = pose == 'graze', pose == 'walk'
    def F(P):
        body = ell(P, (0, .60, -.02), (.205, .215, .40)); body = sm(body, ell(P, (0, .62, .24), (.175, .205, .20)), .10); body = sm(body, ell(P, (0, .585, -.28), (.185, .20, .19)), .10); hd = (0, .30, .70) if graze else (0, .965, .56); nk = (0, .50, .50) if graze else (0, .82, .46)
        body = sm(body, cap(P, (0, .68, .30), nk, .155, .115), .10); body = sm(body, cap(P, nk, tuple(np.array(hd) + (0, .04 if not graze else .05, -.05)), .112, .085), .06); body = sm(body, cap(P, (0, .66, -.42), (0, .47, -.48), .045, .030), .04)
        for s in (-1, 1): body = sm(body, ell(P, (s * .115, .50, -.27), (.085, .15, .13)), .05); body = sm(body, ell(P, (s * .105, .50, .25), (.07, .13, .09)), .05)
        w = worley(P, 15., seed); w2 = worley(P + 3., 34., seed + 1); body = body - .024 * (1 - w) - .008 * (1 - w2) + .010
        pt = .95 if graze else .42; dz = np.array([0, -np.sin(pt), np.cos(pt)]); up = np.array([0, np.cos(pt), np.sin(pt)]); h = np.array(hd); skin = cap(P, h, h + dz * .135, .066, .047); skin = sm(skin, cap(P, h + dz * .13, h + dz * .185, .044, .034), .03); skin = sm(skin, cap(P, h + dz * .02 - up * .03, h + dz * .15 - up * .03, .045, .030), .03)
        for s in (-1, 1):
            e = h + up * .035 - dz * .035 + np.array([s * .055, 0, 0]); skin = sm(skin, cap(P, e, e + np.array([s * .095, -.035, -.005]), .016, .010) * 1. , .012); skin = np.minimum(skin, cap(P, e + np.array([s * .05, -.018, 0]), e + np.array([s * .085, -.03, 0]), .019, .012)); eb = h + dz * .045 + up * .030 + np.array([s * .050, 0, 0]); skin = sm(skin, np.linalg.norm(P - eb, axis=-1) - .017, .01); ns = h + dz * .212 + np.array([s * .016, 0, 0]) - up * .002; skin = np.maximum(skin, -(np.linalg.norm(P - ns, axis=-1) - .008))
        for s in (-1, 1):
            a = .11 * s * (1 if walk else .15); fx, bx = s * .095, s * .105; lf = .05 if walk and s > 0 else 0; lb = .05 if walk and s < 0 else 0
            skin = np.minimum(skin, leg(P, (fx, .46, .25), (fx, .285 + lf, .262 + a * .8 + lf * .8), (fx, .075 + lf, .248 + a * 1.0 - lf), (fx, .03 + lf, .262 + a * 1.0 - lf), (.055, .032, .021))); skin = np.minimum(skin, leg(P, (bx, .46, -.28), (bx, .30 + lb * .5, -.345 - a * .5), (bx, .08 + lb, -.315 - a * 1.0), (bx, .03 + lb, -.300 - a * 1.0), (.065, .030, .021)))
        hoof = np.full(P.shape[:-1], 9., 'f4')
        for s in (-1, 1):
            a = .11 * s * (1 if walk else .15); lf = .05 if walk and s > 0 else 0; lb = .05 if walk and s < 0 else 0; hoof = np.minimum(hoof, cap(P, (s * .095, .028 + lf, .258 + a - lf), (s * .095, .020 + lf, .285 + a - lf), .027, .021)); hoof = np.minimum(hoof, cap(P, (s * .105, .028 + lb, -.302 - a), (s * .105, .020 + lb, -.275 - a), .027, .021))
        horn = np.full(P.shape[:-1], 9., 'f4')
        if horns:
            for s in (-1, 1):
                q = [h + up * .055 - dz * .02 + np.array([s * (.035 + .020 * i * .55), 0, 0]) + (up * np.cos(i * .62) + dz * -np.sin(i * .62)) * .070 - up * .070 for i in range(8)]
                for i in range(7): horn = sm(horn, cap(P, q[i], q[i + 1], .024 * (1 - i / 8.5), .024 * (1 - (i + 1) / 8.5)), .006)
        top = ell(P, h + up * .05 - dz * .03, (.062, .045, .062)) - .012 * (1 - worley(P, 26., 7)); body = np.minimum(body, top); d = np.minimum(sm(body, skin, .018), np.minimum(hoof, horn)); C = np.zeros(P.shape, 'f4'); W = np.array(wool); k = np.clip((.018 + skin - body) / .024, 0, 1)[..., None]; oc = np.clip(1.06 - .62 * w[..., None], .42, 1.) * np.clip(.62 + P[..., 1:2] * .58, .55, 1.); C = W * oc * k + np.array(face) * (1 - k); y = P[..., 1:2]; C = np.where(((hoof < skin) & (hoof < body))[..., None], np.array([.030, .024, .018]), C); C = np.where(((horn < skin) & (horn < body))[..., None], np.array([.30, .22, .13]), C)
        for s in (-1, 1): eb = h + dz * .047 + up * .030 + np.array([s * .060, 0, 0]); C = np.where((np.linalg.norm(P - eb, axis=-1) < .0135)[..., None], np.array([.006, .005, .004]), C)
        nz = h + dz * .215; C = np.where((np.linalg.norm(P - nz, axis=-1) < .030)[..., None], C * .45, C); return d, C
    return F
def dog():
    def F(P):
        b = ell(P, (0, .47, .14), (.108, .140, .17)); b = sm(b, ell(P, (0, .485, -.05), (.090, .105, .22)), .08); b = sm(b, ell(P, (0, .47, -.25), (.090, .115, .12)), .07); b = sm(b, cap(P, (0, .54, .22), (0, .70, .36), .078, .062), .06); h = np.array([0, .735, .40]); b = sm(b, ell(P, h, (.070, .066, .082)), .04); b = sm(b, cap(P, h + [0, -.016, .06], h + [0, -.034, .155], .036, .026), .035); b = sm(b, cap(P, h + [0, -.050, .05], h + [0, -.056, .125], .024, .014), .012)
        for s in (-1, 1):
            b = sm(b, cap(P, h + [s * .045, .045, -.015], h + [s * .062, .105, -.025], .024, .008), .014); b = sm(b, cap(P, h + [s * .060, .098, -.022], h + [s * .078, .070, .012], .010, .007), .012)
            b = sm(b, leg(P, (s * .065, .42, .20), (s * .068, .25, .175), (s * .068, .06, .205), (s * .068, .025, .215), (.050, .026, .018)), .03); b = sm(b, cap(P, (s * .068, .022, .212), (s * .068, .018, .248), .023, .018), .012); b = sm(b, leg(P, (s * .065, .44, -.26), (s * .072, .27, -.225), (s * .072, .17, -.325), (s * .072, .025, -.290), (.068, .036, .020)), .03); b = sm(b, cap(P, (s * .072, .022, -.290), (s * .072, .018, -.254), .023, .018), .012)
        t = [np.array(p) for p in ((0, .52, -.34), (0, .60, -.46), (.01, .71, -.50), (.02, .79, -.44), (.02, .80, -.37))]
        for i in range(4): b = sm(b, cap(P, t[i], t[i + 1], .030 - .004 * i, .028 - .005 * i), .02)
        b = b - .003 * nd.gaussian_filter(np.random.default_rng(3).normal(0, 1, b.shape), (1, 1, 2)) * 2; y = P[..., 1:2]; z = P[..., 2:3]; C = np.array([.27, .125, .042]) * (1 - .25 * np.clip((y - .5) * 5, 0, 1)); pale = np.clip((.40 - y) * 6, 0, 1) * .75; C = C * (1 - pale) + np.array([.48, .32, .18]) * pale; mz = np.clip((z - .49) * 22, 0, 1) * (y > .6); C = C * (1 - mz * .8) + np.array([.10, .055, .03]) * mz * .8; C = np.where((np.linalg.norm(P - (h + [0, -.024, .182]), axis=-1) < .020)[..., None], np.array([.01, .009, .009]), C)
        for s in (-1, 1): C = np.where((np.linalg.norm(P - (h + [s * .038, .012, .070]), axis=-1) < .013)[..., None], np.array([.006, .005, .004]), C)
        return b, C
    return F
W, T, D, B = (.66, .60, .48), (.50, .38, .24), (.060, .042, .030), (.13, .075, .042); bx = ((-.32, -.02, -.62), (.32, 1.16, 1.02))
build('ewe', *bx, .0092, sheep('stand', W, D)); build('graze', *bx, .0092, sheep('graze', W, T, seed=4)); build('walk', *bx, .0092, sheep('walk', (.62, .55, .43), D, seed=8)); build('ram', *bx, .0092, sheep('stand', (.58, .50, .38), T, 1, 12)); build('brown', *bx, .0092, sheep('graze', B, D, seed=15)); build('dog', (-.2, -.02, -.58), (.2, .92, .66), .0068, dog()); json.dump(OUT, open('data/animals.json', 'w'))
