"""Sculpts the people of the reel (invented people, nobody real): smooth bodies posed as pilots, passengers, walkers and cafe guests.
-> data/people.bin, data/people.json     usage: python people.py [test]"""
import json, sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from scipy.ndimage import map_coordinates as mc
from skimage.measure import marching_cubes
out = Path(__file__).resolve().parent / 'data'; A = lambda v: np.array(v, 'f4')
SKIN, COAT, LEG, BOOT, HAIR, SHELL, COLLAR, SOLE, STRAP, PACK, EYE, LIP, SHIRT = range(13)
def cone(P, a, b, r1, r2, sx=1., sz=1.):
    a, b = A(a), A(b); s = A([1 / sx, 1, 1 / sz]); q = (P - a) * s; d = (b - a) * s; h = np.clip((q @ d) / (d @ d + 1e-9), 0, 1); return np.linalg.norm(q - h[..., None] * d, axis=-1) - (r1 + (r2 - r1) * h)
def ell(P, c, r): r = A(r); k = np.linalg.norm((P - A(c)) / r, axis=-1); return (k - 1) * r.min()
def box(P, c, h, r=.01): q = np.abs(P - A(c)) - A(h) + r; return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
smin = lambda a, b, k: np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
def rx(a): c, s = np.cos(a), np.sin(a); return A([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = np.cos(a), np.sin(a); return A([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = np.cos(a), np.sin(a); return A([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def ik(a, c, l1, l2, pole):
    a, c = A(a), A(c); d = c - a; L = min(np.linalg.norm(d), (l1 + l2) * .995); u = d / (np.linalg.norm(d) + 1e-9); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = np.sqrt(max(0, l1 * l1 - x * x)); p = A(pole); p = p - u * (p @ u); p /= np.linalg.norm(p) + 1e-9
    return a + u * x + p * h, a + u * L
TH, SHN, UA, FA = .43, .42, .275, .255
def pose(k, f):
    """returns hip, torso turn B, head turn, legs (hip knee ankle footpitch), arms (shoulder elbow hand)"""
    w = 2 * np.pi * f; J = {'leg': {}, 'arm': {}}; ex = {}
    lean, yaw, hy, hz, nod, turn = 0, 0, .925, 0, 0, 0
    if k in ('walk', 'run'):
        R = k == 'run'; st = .60 if R else .33; duty = .42 if R else .6; lean = .30 if R else .05; hy = (.875 if R else .915) + (.035 if R else .017) * np.cos(2 * w + (.9 if R else 0)); yaw = (.16 if R else .09) * np.sin(w)
        hip = A([.012 * np.sin(w), hy, 0])
        for s, ph in ((-1, 0.), (1, np.pi)):
            c = ((w + ph) / (2 * np.pi)) % 1
            if c < duty: q = c / duty; z = st * (1 - 2 * q) - (.08 if R else 0); y = .085 + (.10 if R else .06) * max(0, (q - .7) / .3) ** 2; pit = -.2 * max(0, 1 - q * 8) + (.8 if R else .55) * max(0, (q - .65) / .35)
            else: q = (c - duty) / (1 - duty); z = -st - (.08 if R else 0) + 2 * st * (q * q * (3 - 2 * q)) + 0; y = .085 + (.42 if R else .13) * np.sin(np.pi * q ** .8) + .06 * (1 - q) ** 2; pit = (1.1 if R else .55) * (1 - q) ** 1.3 - .2 * q
            h = hip + A([s * .095, -.02, 0]); kn, an = ik(h, [s * .10, y, z], TH, SHN, [s * .08, 0, 1]); J['leg'][s] = (h, kn, an, pit)
    elif k in ('stand', 'photo', 'kite'):
        hip = A([.025, .925, 0]); yaw = .08; lean = .02
        for s in (-1, 1): h = hip + A([s * .095, -.02, 0]); kn, an = ik(h, [s * .13 + (.02 if s > 0 else 0), .085, .06 * s], TH, SHN, [s * .2, 0, 1]); J['leg'][s] = (h, kn, an, 0)
    elif k == 'sit':
        hip = A([0, .50, 0]); lean = .10; nod = .12
        for s in (-1, 1): h = hip + A([s * .10, 0, .02]); kn, an = ik(h, [s * .13, .085, .43 + .05 * s], TH, SHN, [s * .15, 1, .5]); J['leg'][s] = (h, kn, an, 0)
    elif k == 'floor':
        hip = A([0, .13, 0]); lean = -.10
        for s in (-1, 1): h = hip + A([s * .10, .01, .02]); kn, an = ik(h, [s * .16, .07, .52 + .10 * s], TH, SHN, [s * .5, 1, 0]); J['leg'][s] = (h, kn, an, -.2)
    elif k in ('pilot', 'guest', 'cheer'):
        hip = A([0, .70, 0]); lean = -.42 if k == 'pilot' else -.38; nod = .38
        for s in (-1, 1): h = hip + A([s * .10, .02, .03]); kn, an = ik(h, [s * (.20 if k == 'pilot' else .11), .43 + (.03 * s if k != 'pilot' else 0), .60 + .05 * s], TH, SHN, [s * .35, 1, .6]); J['leg'][s] = (h, kn, an, .35)
    B = ry(yaw) @ rx(lean); up = lambda v: hip + B @ A(v); J.update(hip=hip, B=B, up=up, head=up([0, .665, .02]), HR=ry(yaw * .3 + turn) @ rx(lean * .45 + nod))
    for s in (-1, 1):
        sh = up([s * .172, .445, -.005]); pole = [s * .5, -.4, -1]
        if k == 'walk': a = -s * np.sin(w + np.pi / 2) * .45; hd = sh + A([s * .06, -.50 * np.cos(a), .50 * np.sin(a) + .05])
        elif k == 'run': a = -s * np.sin(w + np.pi / 2); hd = up([s * .30, .30 + .06 * a, .16 + .16 * a]); pole = [s * 1, -.8, -.6]
        elif k == 'stand': hd = up([s * .255, -.055, .05]) if s < 0 else up([s * .235, -.03, .10]); pole = [s * .7, -.2, -1]
        elif k == 'photo': hd = up([s * .06, .52, .36]); pole = [s * .8, -1, -.2]
        elif k == 'kite': hd = up([s * .42, .62, .10]); pole = [s, -.6, -.4]
        elif k == 'sit': hd = up([s * .17, .17, .36]) if s < 0 else up([.09, .36, .30]); pole = [s * .8, -.7, -.3]
        elif k == 'floor': hd = up([s * .30, .02, -.20]) if s < 0 else up([.12, .22, .34]); pole = [s, .1, -.8]
        elif k == 'pilot': hd = up([s * .30, .80, .10]); pole = [s, -.4, -.2]
        elif k == 'guest': hd = up([s * .16, .34, .24]) if s < 0 else up([.30, .55, .44]); pole = [s * .9, -.8, -.2]
        elif k == 'cheer': hd = up([s * .62, .66, .12]); pole = [0, -1, -.3]
        e, h = ik(sh, hd, UA, FA, pole); J['arm'][s] = (sh, e, h)
    return J
def sculpt(a):
    style, kind, i, n, V = a; J = pose(kind, i / n); hip, B, up = J['hip'], J['B'], J['up']; girl = style in ('kurta', 'girl'); helm = style in ('helmet', 'girlhelmet')
    pts = np.array([p for l in J['leg'].values() for p in l[:3]] + [p for l in J['arm'].values() for p in l] + [J['head']]); lo, hi = pts.min(0) - .26, pts.max(0) + .26; lo[1] = min(lo[1], pts[:, 1].min() - .13)
    P = np.stack(np.meshgrid(*[np.arange(l, h, V, dtype='f4') for l, h in zip(lo, hi)], indexing='ij'), -1); L = (P - hip) @ B; X, Y, Z = L[..., 0], L[..., 1], L[..., 2]; D = {}
    sl = .90 if girl else 1.
    t = cone(L, [0, .06, 0], [0, .36, .004], .128 * sl, .148 * sl, 1.14, .80); t = smin(t, cone(L, [-.108 * sl, .432, -.008], [.108 * sl, .432, -.008], .078, .078), .10); t = smin(t, cone(L, [0, .44, 0], [0, .53, .012], .070, .055), .05)
    if girl: t = smin(t, np.minimum(ell(L, [-.062, .315, .098], [.062, .062, .05]), ell(L, [.062, .315, .098], [.062, .062, .05])), .05)
    kn = (J['leg'][-1][1] + J['leg'][1][1]) / 2 - hip; seat = kind in ('sit', 'floor', 'pilot', 'guest', 'cheer'); hem = -.12
    if style == 'kurta':
        dn = (kn / np.linalg.norm(kn)); b = B.T @ dn; q = cone(L, [0, .08, 0], b * .50, .145, .215, 1.1, .9 if not seat else .75)
        for s in (-1, 1): h, k, an, _ = J['leg'][s]; q = smin(q, cone(P, h, k, .115, .100), .06)
        q = np.maximum(q, (L @ A(b)) - .46 + .012 * np.sin(np.arctan2(X, Z) * 8)); t = smin(t, q, .05)
    else: t = smin(t, np.maximum(cone(L, [0, .10, 0], [0, -.13, 0], .158 * sl, .182 * sl, 1.14, .98), -(Y - hem)), .04)
    ang = np.arctan2(X, Z); t = t - .007 * np.sin(ang * 5 + 6 * Y + 1.6 * np.sin(11 * Y)) * np.clip(.32 - Y, 0, .4) * 3 - .0035 * np.sin(Y * 46 + 3 * np.sin(ang * 3)) * (np.abs(Y - .12) < .22)
    for s in (-1, 1):
        sh, e, h = J['arm'][s]; short = style == 'tee'; r = .058 * sl; ar = smin(cone(P, sh, e, r + .010, r - .004), cone(P, e, h, r - .005, .036), .03); q = np.linalg.norm(P - e, axis=-1); ar = ar - .006 * np.sin(q * 85) * np.exp(-q * 11)
        d = (h - e) / np.linalg.norm(h - e); hand = smin(ell(P, h + d * .045, [.034, .042, .040]), cone(P, h - d * .02, h + d * .10, .028, .020), .02); hand = smin(hand, cone(P, h + d * .03, h + d * .07 + B @ A([-s * .035, .02, .02]), .014, .011), .012)
        if short: m = sh + (e - sh) * .72; ar2 = np.maximum(ar - .012, (P - m) @ ((e - sh) / np.linalg.norm(e - sh))); t = smin(t, ar2, .035); hand = np.minimum(hand, ar + .008)
        else: t = smin(t, ar, .035)
        D[SKIN] = np.minimum(D.get(SKIN, 9), hand)
        hp, k, an, pit = J['leg'][s]; w1 = .088 if not girl else .084; lg = smin(cone(P, hp, k, w1, .060), cone(P, k, an, .060, .046), .04); q = np.linalg.norm(P - k, axis=-1); lg = lg - .0032 * np.sin(q * 80) * np.exp(-q * 10); q = (P - an) @ ((k - an) / np.linalg.norm(k - an)); lg = lg - .0035 * np.sin(q * 95) * np.exp(-np.abs(q - .06) * 14); D[LEG] = np.minimum(D.get(LEG, 9), smin(lg, cone(P, hip + A([-.06, -.02, 0]), hip + A([.06, -.02, 0]), .115, .115), .05))
        sd = (an - k) / np.linalg.norm(an - k); base = rx(pit) if not seat or kind == 'sit' else rx(pit - .9); F = A(base); toe = an + F @ A([.014 * s, -.045, .155]); heel = an + F @ A([0, -.040, -.035]); bt = smin(cone(P, heel, toe, .041, .034, 1.08), cone(P, an + A([0, -.01, 0]), an - sd * .05, .046, .045), .05); Q = (P - an) @ F; D[BOOT] = np.minimum(D.get(BOOT, 9), np.maximum(bt, -(Q[..., 1] + .062))); D[SOLE] = np.minimum(D.get(SOLE, 9), np.maximum(bt - .005, Q[..., 1] + .060))
    D[COAT] = t
    H = (P - J['head']) @ J['HR']; x, y, z = H[..., 0], H[..., 1], H[..., 2]; hs = .94 if girl else 1.; H = H / hs; x, y, z = x / hs, y / hs, z / hs
    hd = ell(H, [0, .045, -.006], [.076, .098, .094]); hd = smin(hd, ell(H, [0, -.030, .026], [.052, .058, .058]), .045); hd = smin(hd, cone(H, [0, .034, .090], [0, .000, .107], .008, .013), .016); hd = smin(hd, cone(H, [-.030, .046, .080], [.030, .046, .080], .012, .012), .02)
    hd = smin(hd, cone(H, [-.014, -.026, .088], [.014, -.026, .088], .009, .009), .012); hd = smin(hd, ell(H, [0, -.062, .072], [.020, .016, .016]), .025)
    for s in (-1, 1): hd = -smin(-hd, ell(H, [s * .031, .026, .100], [.016, .010, .014]), .010); hd = smin(hd, ell(H, [s * .045, -.004, .060], [.022, .018, .022]), .02); hd = smin(hd, ell(H, [s * .080, .010, -.008], [.010, .028, .018]), .010)
    hd = smin(hd, cone(H, [0, -.05, -.012], [0, -.15, -.03], .048, .056), .03) * hs; D[SKIN] = np.minimum(D[SKIN], hd)
    D[EYE] = np.minimum(ell(H, [-.031, .026, .086], [.012, .0085, .010]), ell(H, [.031, .026, .086], [.012, .0085, .010])) * hs
    brow = np.minimum(cone(H, [-.045, .046, .086], [-.018, .048, .096], .005, .0055), cone(H, [.045, .046, .086], [.018, .048, .096], .005, .0055)); D[LIP] = cone(H, [-.018, -.026, .094], [.018, -.026, .094], .006, .006) * hs
    st = .004 * np.sin(np.arctan2(x, z + .02) * 26 + 9 * y)
    cap = np.maximum(ell(H, [0, .056, -.014], [.086, .104, .104]) - st, -(y - .050 + .75 * np.minimum(z - .02, 0) + .0 * x)); cap = np.maximum(cap, -(ell(H, [0, -.005, .11], [.072, .082, .085])))
    if girl: lng = cone(H, [0, .04, -.050], [0, -.24, -.070], .080, .050, 1.08, .55) - st; lng = np.maximum(lng, -(ell(H, [0, -.02, .09], [.070, .11, .10]))); cap = smin(cap, lng, .03)
    elif style == 'casual' or style == 'tee': cap = smin(cap, ell(H, [0, .13, .03], [.060, .034, .056]) - st, .03)
    D[HAIR] = np.minimum(cap, brow) * hs
    if helm:
        s1 = ell(H, [0, .060, -.012], [.112, .118, .132]); s1 = np.maximum(s1, -(ell(H, [0, -.030, .135], [.088, .085, .10]))); s1 = np.maximum(s1, -(y + .030 + .25 * np.maximum(z, 0) * -1)); D[SHELL] = np.minimum(s1, np.maximum(ell(H, [0, .064, .012], [.119, .10, .137]), np.abs(y - .080 + .15 * z) - .010)) * hs; D[HAIR] = np.maximum(D[HAIR], -(D[SHELL] - .012))
        D[STRAP] = np.maximum(np.abs(np.linalg.norm(H - A([0, .02, -.01]), axis=-1) - .098) - .004, np.maximum(np.abs(z - .012 + .1 * y) - .011, y + .0)) * hs
    D[COLLAR] = np.sqrt((np.hypot(x, z + .016) - .062) ** 2 + ((y + .112 - .25 * z) * .8) ** 2) - .017
    if kind in ('pilot', 'guest', 'cheer', 'run', 'kite') or helm:
        for s in (-1, 1): D[STRAP] = np.minimum(D.get(STRAP, 9), np.maximum(t - .014, np.abs(X - s * (.115 - .10 * np.clip(Y - .1, 0, .2))) - .021)); D[STRAP] = np.minimum(D[STRAP], np.maximum(smin(cone(P, *J['leg'][s][:2], w1, .060), 9., .01) - .012, np.abs(np.linalg.norm(P - J['leg'][s][0], axis=-1) - .14) - .021))
        D[STRAP] = np.minimum(D[STRAP], np.maximum(t - .014, np.abs(Y - .19) - .018)); hang = kind in ('run', 'kite', 'walk', 'stand')
        if kind != 'cheer': pk = box(L, [0, .16, -.27], [.19, .30, .13], .10); pk = smin(pk, box(L, [0, -.09, -.18 if hang else -.05], [.20, .10, .20 if hang else .22], .08), .10); D[PACK] = pk - .006 * np.sin(Y * 30) * np.sin(X * 24)
    if kind == 'photo' or kind == 'guest': c = up([0, .56, .42]) if kind == 'photo' else J['arm'][1][2] + B @ A([0, .08, .04]); D[SOLE] = np.minimum(D[SOLE], box((P - c) @ B, [0, 0, 0], [.075, .040, .006], .004))
    ks = list(D); F = np.stack([D[k] for k in ks]); m = F.min(0); v, f, nn, _ = marching_cubes(m, 0., spacing=(V,) * 3); g = (v / V).T; gr = np.gradient(m, V); no = np.stack([mc(q, g, order=1) for q in gr], 1); no /= np.linalg.norm(no, axis=1, keepdims=True) + 1e-9
    v = v - no * mc(m, g, order=1)[:, None]; lab = np.argmin(np.stack([mc(q, (v / V).T, order=1) for q in F]), 0); mt = np.array(ks)[lab]; occ = np.clip(mc(m, ((v + no * .07) / V).T, order=1, mode='nearest') / .07, 0, 1)
    hands = [J['arm'][s][2].tolist() for s in (-1, 1)]
    return a[:4], (v + lo).astype('f4'), (no * 127).astype('i1'), np.stack([mt, occ * 255], 1).astype('u1'), f.astype('u4'), hands
if __name__ == '__main__':
    J = [('helmet', 'run', 10), ('girlhelmet', 'run', 10), ('casual', 'walk', 10), ('kurta', 'walk', 10), ('helmet', 'pilot', 1), ('girlhelmet', 'guest', 1), ('helmet', 'cheer', 1), ('helmet', 'kite', 1), ('casual', 'stand', 1), ('casual', 'photo', 1), ('tee', 'stand', 1), ('girl', 'photo', 1), ('girl', 'stand', 1), ('kurta', 'stand', 1), ('helmet', 'stand', 1), ('casual', 'sit', 1), ('girl', 'sit', 1), ('tee', 'sit', 1), ('casual', 'floor', 1), ('girl', 'floor', 1)]
    test = len(sys.argv) > 1; jobs = [(s, k, i, n, V) for V in ((.018,) if test else (.0125, .034)) for s, k, n in J for i in range(n) if not test or i == 3 or n == 1]; meta = {}; buf = bytearray()
    with Pool(3) as p:
        for (s, k, i, n), v, no, m, f, hd in p.imap(sculpt, jobs):
            lod = 'lo' if len(meta.get('hi', {})) and jobs[sum(len(x) for y in meta.values() for x in y.values())][4] > .03 else 'hi'
            e = dict(nv=len(v), nf=len(f), at=len(buf), hands=[[round(q, 3) for q in h] for h in hd]); n4 = np.zeros((len(v), 4), 'i1'); n4[:, :3] = no; m4 = np.zeros((len(v), 4), 'u1'); m4[:, :2] = m; q = np.zeros((len(v), 4), 'i2'); q[:, :3] = np.round(v * 15000).clip(-32767, 32767); buf += q.tobytes() + n4.tobytes() + m4.tobytes() + f.tobytes(); meta.setdefault(lod, {}).setdefault(f'{s}-{k}', []).append(e)
    name = 'people_test' if test else 'people'; (out / f'{name}.bin').write_bytes(buf); json.dump(meta, open(out / f'{name}.json', 'w')); print(len(buf) / 1e6, 'MB', len(jobs), 'bodies')
