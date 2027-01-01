"""Real human bodies for the reel: MakeHuman shapes, clothes, hair and skins (CC0), posed here as pilots, guests and travellers. Invented people.
usage: python humans.py ASSETS [quick]   ASSETS = the 'assets' folder of the ara3d-data npm package (CC0, only its data files are read)"""
import gzip, json, struct, sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from skimage.measure import marching_cubes
from people import pose, rx, ry, cone, ell, box, smin, A as arr
AS = Path(sys.argv[1]); out = Path(__file__).resolve().parent / 'data'
def pack(f):
    b = gzip.decompress((AS / f).read_bytes()); n = struct.unpack('<I', b[4:8])[0]; j = json.loads(b[8:8 + n]); o = 8 + n; T = dict(Float32Array='f4', Uint32Array='u4', Uint16Array='u2', Int16Array='i2', Uint8Array='u1'); o = (o + 3) // 4 * 4
    return j['meta'], {a['name']: np.frombuffer(b, T[a['type']], a['length'], o + a['offset']) for a in j['arrays']}
BM, BA = pack('base.pack'); TM, TA = pack('targets.pack'); REST0 = BA['positions'].reshape(-1, 3)
def target(name):
    s, n, k = TM['targets'][name]; n and None; i = TA['idx'][s:s + n].astype(int); d = np.stack([(TA[c + 'lo'][s:s + n].astype('u2') | (TA[c + 'hi'][s:s + n].astype('u2') << 8)).astype('i2') for c in 'xyz'], 1).cumsum(0).astype('i2') * k
    return np.cumsum(i), d
def shape(w):
    v = REST0.copy()
    for k, x in w.items():
        if k in TM['targets']: i, d = target(k); np.add.at(v, i, d * x)
        else: print('no target', k)
    return v
def skinw():
    W = np.zeros((BM['vertexCount'], len(BM['bones'])), 'f4'); r = np.repeat(np.arange(BM['vertexCount']), np.diff(BA['wOff'])); np.add.at(W, (r, BA['wBone']), BA['wVal']); return W / np.maximum(W.sum(1, keepdims=True), 1e-6)
def proxy(kind, name, V, W, puff=0):
    m, a = pack(f'proxies/{kind}_{name}.pack'); R = a['refs'].reshape(-1, 3); w = a['weights'].reshape(-1, 3); s = arr([abs(V[p][k] - V[q][k]) / d for k, (p, q, d) in enumerate(m['scale'])]); v = (V[R] * w[..., None]).sum(1) + a['offsets'].reshape(-1, 3) * s; sw = (W[R] * w[..., None]).sum(1); sw = np.maximum(sw, 0); sw /= sw.sum(1, keepdims=True) + 1e-6
    n = a['faceSizes']; st = np.r_[0, np.cumsum(n)[:-1]]; F, U = [], []
    for k in range(2, int(n.max())): q = n > k; F.append(np.stack([a['faceVerts'][st[q]], a['faceVerts'][st[q] + k - 1], a['faceVerts'][st[q] + k]], 1)); U.append(np.stack([a['faceUVs'][st[q]], a['faceUVs'][st[q] + k - 1], a['faceUVs'][st[q] + k]], 1))
    return dict(v=v, w=sw, f=np.concatenate(F).astype(int), t=np.concatenate(U).astype(int), uv=a['uvs'].reshape(-1, 2), cut=a['deleteVerts'].astype(int))
def norm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def vnormals(v, f): n = np.zeros_like(v); c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); [np.add.at(n, f[:, k], c) for k in range(3)]; return norm(n)
orth = lambda M: (lambda u: u[0] @ u[2])(np.linalg.svd(M)); lerpR = lambda a, b, t: orth(a * (1 - t) + b * t)
def frame(d, p): d = norm(d); n = norm(np.cross(d, p)); return np.stack([d, n, np.cross(d, n)], 1)
def rodr(ax, a): K = arr([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
NAMES = [b['name'] for b in BM['bones']]; PAR = {b['name']: b['parent'] for b in BM['bones']}
def order(): o, s = [], set(); [(o.append(x), s.add(x)) for _ in range(40) for x in NAMES if x not in s and (PAR[x] is None or PAR[x] in s or PAR[x] not in NAMES)]; return o
def posed(V, kind, f):
    """rotation and place of every bone for one pose"""
    jt = lambda b, e='head': V[BM['joints'][f'{b}____{e}']].mean(0); J = pose(kind, f); H = {b: jt(b) for b in NAMES}; G = {}; I = np.eye(3); seat = kind in ('sit', 'floor', 'pilot', 'guest', 'cheer', 'warm', 'ride', 'ride2'); B = J['B']; HR = J['HR']; pel = lerpR(ry(np.arctan2(B[0, 2], B[2, 2])), B, .75 if seat else .45)
    for k, t in (('root', 0), ('spine05', .1), ('spine04', .3), ('spine03', .55), ('spine02', .85), ('spine01', 1)): G[k] = lerpR(pel, B, t)
    for k, t in (('neck01', .3), ('neck02', .55), ('neck03', .8), ('head', 1)): G[k] = lerpR(B, HR, t)
    fwd = B @ arr([0, 0, 1])
    for s, q in ((1, 'L'), (-1, 'R')):
        h, kn, an, pit = J['leg'][s]; a, b, c = H['upperleg01.' + q], H['lowerleg01.' + q], H['foot.' + q]; ln = norm(an - h); off = kn - h - ln * ((kn - h) @ ln); pole = norm(off + fwd * .02) if np.linalg.norm(off) > .01 else fwd; Z = arr([0, 0, 1.]); n0 = frame(b - a, Z), frame(c - b, Z); g1 = frame(kn - h, pole) @ n0[0].T; g2 = frame(an - kn, pole if abs(norm(an - kn) @ pole) < .95 else -norm(kn - h)) @ n0[1].T
        for k in ('upperleg01.', 'upperleg02.'): G[k + q] = g1
        for k in ('lowerleg01.', 'lowerleg02.'): G[k + q] = g2
        G['foot.' + q] = pel @ (rx(pit) if not seat or kind in ('sit', 'warm') else rx(pit - .95)); sh, e, hd = J['arm'][s]; a, b, c = H['upperarm01.' + q], H['lowerarm01.' + q], H['wrist.' + q]; Z = arr([0, 0, -1.]); ln = norm(hd - sh); off = e - sh - ln * ((e - sh) @ ln); pole = norm(off) if np.linalg.norm(off) > .012 else -fwd
        G['clavicle.' + q] = B @ rodr(arr([0, 0, 1.]), s * max(0, (norm(e - sh) @ B[:, 1])) * .35); u = frame(e - sh, pole) @ frame(b - a, Z).T; w = frame(hd - e, pole if abs(norm(hd - e) @ pole) < .97 else norm(sh - e) * -1) @ frame(c - b, Z).T; G['shoulder01.' + q] = lerpR(G['clavicle.' + q], u, .4)
        for k in ('upperarm01.', 'upperarm02.'): G[k + q] = u
        G['lowerarm01.' + q] = w; G['lowerarm02.' + q] = w; G['wrist.' + q] = w; m = [H[f'finger{i}-1.{q}'] for i in (2, 5)]; d = norm(H['finger3-1.' + q] - H['wrist.' + q]); pn = norm(np.cross(m[1] - m[0], d)); pn = pn if pn @ arr([-s * .6, -.8, 0]) > 0 else -pn; ax = norm(np.cross(d, pn)); curl = dict(run=1.0, pilot=1.15, kite=1.1, photo=.75, guest=.7, cheer=.12, stand=.38, sit=.55, walk=.42, floor=.35, hold=.95, hwalk=.95, talk=.25, ride=1.0, ride2=.5, board=.5, warm=.12)[kind]
        for i in range(2, 6):
            for j in range(1, 4): G[f'finger{i}-{j}.{q}'] = w @ rodr(ax, curl * (.45 + .1 * i / 5 if j == 1 else .55 + .45 * (j - 1)) * (1.15 if j == 3 else 1))
        for j in range(1, 4): G[f'finger1-{j}.{q}'] = w @ rodr(norm(np.cross(norm(H['finger1-3.' + q] - H['finger1-1.' + q]), pn)), curl * .22 * j)
    P, R = {}, {}
    for b in order(): p = PAR[b]; R[b] = G.get(b, R.get(p, I)); P[b] = H[b] if p not in P else P[p] + R[p] @ (H[b] - H[p])
    y = min(P['foot.L'][1], P['foot.R'][1]); r = (H['upperleg01.L'][1] - H['foot.L'][1]) / .82; want = min(J['leg'][s][2][1] for s in (-1, 1)); lift = want - .085
    if seat and kind not in ('sit', 'warm'): sh = J['hip'] - P['root']; sh[0] = 0
    else: sh = arr([0, lift * r + H['foot.L'][1] - y, 0]); sh[2] = J['hip'][2] * 0 - (P['root'][2] - H['root'][2])
    return np.stack([R[b] for b in NAMES]), np.stack([P[b] + sh for b in NAMES]), np.stack([H[b] for b in NAMES])
def mc(fn, lo, hi, V): P = np.stack(np.meshgrid(*[np.arange(a, b, V, dtype='f4') for a, b in zip(lo, hi)], indexing='ij'), -1); v, f, _, _ = marching_cubes(fn(P), 0., spacing=(V,) * 3); return v + arr(lo), f[:, ::-1].astype(int)
def helmet(V):
    q = V[:13380]; hd = V[BM['joints']['head____head']].mean(0); q = q[q[:, 1] > hd[1] - .10]; top = q[:, 1].max(); q = q[np.abs(q[:, 1] - (top - .09)) < .02]; q = q[np.abs(q[:, 0]) < .1]; c = arr([0, top - .098, (q[:, 2].max() + q[:, 2].min()) / 2]); w = np.abs(q[:, 0]).max(); d = np.ptp(q[:, 2]) / 2
    def f(P): L = P - c; x, y, z = L[..., 0], L[..., 1], L[..., 2]; o = ell(L, [0, .006, -.004], [w + .030, .125, d + .032]); i = ell(L, [0, .0, -.004], [w + .012, .108, d + .012]); s = np.maximum(o, -i); cut = np.maximum(-(z - .030), y - .040 - .0 * z); s = -smin(-s, smin(cut, 9., .01), .006); s = np.maximum(s, -(y + .052 + .028 * np.clip(z / .1, -1, 1))); rib = np.minimum(np.abs(x) - .004, np.abs(np.abs(x) - .045) - .0035); return np.where((o > -.004) & (rib < 0) & (y > .03), s + .003, s)
    v, fc = mc(f, c - .20, c + .20, .0062); ys = lambda P: P
    g = lambda P: np.maximum(np.abs(np.linalg.norm((P - c) / arr([w + .010, .165, d]), axis=-1) - 1) * .08 - .002, np.maximum(np.abs(P[..., 2] - c[2] - .012 - .22 * (c[1] - P[..., 1])) - .008, P[..., 1] - c[1] + .04)); v2, f2 = mc(g, c - .20, c + .12, .005); return (v, fc), (v2, f2)
def podpack(V):
    b = V[BM['joints']['spine03____head']].mean(0); p = V[BM['joints']['root____head']].mean(0); back = V[:13380][np.abs(V[:13380][:, 1] - b[1]) < .03][:, 2].min()
    def f(P): X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; a = box(P, [0, b[1] + .05, back - .10], [.17, .26, .085], .075); a = smin(a, box(P, [0, p[1] - .03, back - .04], [.20, .10, .13], .07), .10); return a + .004 * (np.abs(((Y * 9) % 1) - .5) < .06) - .004 * np.sin(X * 31) * np.sin(Y * 23)
    return mc(f, [-.3, p[1] - .25, back - .30], [.3, b[1] + .42, back + .16], .013)
CAST = dict(                                                       # sex, muscle, weight, height, face mix, skin, outfit, hair, shoes, thickness of the jacket, gear
 ravi=('male', .1, .1, .4, (.5, .25, .25), 'young_caucasian_male', 'male_casualsuit03', 'short04', 'shoes01', .016, 0), kabir=('male', .0, .3, .2, (.45, .35, .2), 'young_caucasian_male2', 'male_casualsuit05', 'short01', 'shoes04', .018, 0), tenzin=('male', .1, .0, .3, (.2, .75, .05), 'young_asian_male', 'male_casualsuit05', 'short02', 'shoes01', .010, 0),
 arjun=('male', .0, .55, .1, (.6, .2, .2), 'young_caucasian_male', 'male_casualsuit03', 'short03', 'shoes01', .012, 0), rohan=('male', .25, -.15, .7, (.55, .25, .2), 'young_caucasian_male2', 'male_casualsuit05', 'short04', 'shoes04', .018, 0),
 isha=('female', .0, .0, .3, (.6, .2, .2), 'young_caucasian_female', 'male_casualsuit03', 'long01', 'shoes01', .014, 0), meera=('female', .0, .15, .3, (.55, .25, .2), 'young_caucasian_female2', 'male_casualsuit05', 'braid01', 'shoes04', .016, 0), dolma=('female', .0, .1, .2, (.25, .7, .05), 'young_asian_female', 'male_casualsuit03', 'ponytail01', 'shoes01', .015, 0),
 priya=('female', .0, .25, .1, (.6, .25, .15), 'young_caucasian_female', 'male_casualsuit05', 'long01', 'shoes01', .014, 0), nisha=('female', .1, -.15, .5, (.5, .35, .15), 'young_caucasian_female2', 'male_casualsuit03', 'rehmanpolanski_hair_bun_brown', 'shoes04', .012, 0))
FULL = [('walk', 10), ('stand', 1), ('photo', 1), ('sit', 1), ('hold', 1), ('talk', 1), ('warm', 1)]; POSES = {n: FULL for n in CAST}
for n in ('isha', 'meera', 'kabir', 'dolma'): POSES[n] = FULL + [('hwalk', 10)]
POSES['rohan'] = FULL + [('ride', 1), ('board', 1)]; POSES['ravi'] = FULL + [('ride', 1)]; POSES['isha'] = POSES['isha'] + [('ride2', 1)]
SKIN, TOP, LOW, HAIR, SHOE, EYE, SHELL, STRAP, PACK = range(9)
def build(name):
    sx, mus, wt, ht, race, skin, fit, hair, shoe, puff, gear = CAST[name]; w = {f'macrodetails/{r}-{sx}-young': x for r, x in zip(('caucasian', 'asian', 'african'), race)}; mu = 'maxmuscle' if mus > 0 else 'averagemuscle'
    for m, a in (('averagemuscle', 1 - mus), ('maxmuscle', mus)):
        for g, b in (('averageweight', 1 - abs(wt)), ('maxweight' if wt > 0 else 'minweight', abs(wt))):
            if a * b > 0: w[f'macrodetails/universal-{sx}-young-{m}-{g}'] = a * b; w[f'macrodetails/proportions/{sx}-young-{m}-{g}-idealproportions'] = .6 * a * b; w[f'macrodetails/height/{sx}-young-{m}-{g}-maxheight'] = ht * a * b
    if sx == 'female': pass
    V = shape(w); V = V * .1; V[:, 1] -= V[:13380][:, 1].min(); V *= dict(pilot=1.74, guest=1.76, ravi=1.73, kabir=1.78, tenzin=1.70, girlpilot=1.63, isha=1.62, meera=1.65, dolma=1.58, arjun=1.72, rohan=1.80, priya=1.60, nisha=1.67)[name] / V[:13380][:, 1].max(); W = skinw(); parts = []; f4 = BA['faceVerts'].reshape(-1, 4).astype(int); t4 = BA['faceUVs'].reshape(-1, 4).astype(int); body = dict(v=V, w=W, uv=BA['uvs'].reshape(-1, 2))
    scale = lambda p: p; clo = proxy('outfit', fit, V * 10, W); clo['v'] = clo['v'] * .1; sho = proxy('shoes', shoe, V * 10, W); sho['v'] = sho['v'] * .1; dead = np.zeros(len(V), bool); dead[clo['cut']] = 1; dead[sho['cut']] = 1; ok = (f4 < 13380).all(1) & ~dead[f4].all(1); f4, t4 = f4[ok], t4[ok]; body['f'] = np.r_[f4[:, [0, 1, 2]], f4[:, [0, 2, 3]]]; body['t'] = np.r_[t4[:, [0, 1, 2]], t4[:, [0, 2, 3]]]
    cv = clo['v']; n = vnormals(cv, clo['f']); hip = V[BM['joints']['upperleg01.L____head']].mean(0)[1]; ty = cv[clo['f']][:, :, 1].mean(1); isl = np.zeros(len(clo['uv']), int) - 1                         # top or trousers: by connected pieces of cloth
    par = np.arange(len(clo['uv'])); find = lambda a: a if par[a] == a else find(par[a])
    sys.setrecursionlimit(20000)
    for a, b, c in clo['t']:
        r = [find(a), find(b), find(c)]; par[r[1]] = par[r[2]] = r[0]; par[a] = par[b] = par[c] = r[0]
    root = np.array([find(a) for a in clo['t'][:, 0]]); lowf = np.zeros(len(root), bool)
    for r in np.unique(root): q = root == r; lowf[q] = cv[clo['f'][q]][..., 1].min() < hip * .62 
    isTop = np.zeros(len(cv)); isTop[clo['f'][~lowf]] = 1; isTop[clo['f'][lowf]] = 0; cv = cv + n * (puff * isTop * (.80 + .20 * np.sin(cv[:, 1] * 2 * np.pi / .075)))[:, None] if puff else cv; cv = cv + n * (.004 * (1 - isTop))[:, None]; clo['v'] = cv
    hr = proxy('hair', hair, V * 10, W); hr['v'] = hr['v'] * .1; ey = proxy('eyes', 'low-poly', V * 10, W); ey['v'] = ey['v'] * .1; br = proxy('eyebrows', 'eyebrow001' if sx == 'male' else 'eyebrow006', V * 10, W); br['v'] = br['v'] * .1; la = proxy('eyelashes', 'eyelashes01', V * 10, W); la['v'] = la['v'] * .1
    Z = 2048; at = Image.new('RGBA', (Z, Z), (128, 128, 128, 255)); im = lambda f, s: Image.open(AS / 'textures' / f).convert('RGBA').resize((s, s), Image.LANCZOS); sk = np.asarray(im(f'skin_{skin}.jpg', 1024)).astype('f4'); tint = dict(ravi=(.78, .68, .60), kabir=(.87, .78, .70), pilot=(.72, .61, .53), guest=(.85, .75, .67), tenzin=(.86, .74, .62), isha=(.90, .78, .68), meera=(.82, .69, .58), dolma=(.92, .80, .70), girlpilot=(.86, .73, .62), arjun=(.80, .69, .60), rohan=(.72, .61, .52), priya=(.84, .71, .60), nisha=(.76, .64, .54))[name]; sk[..., :3] *= arr(tint); at.paste(Image.fromarray(sk.clip(0, 255).astype('u1')), (0, 0))
    a = im(f'outfit_{fit}_solid.jpg', 1024); b = im(f'outfit_{fit}_dye.jpg', 1024); mk = Image.new('L', (1024, 1024)); dr = ImageDraw.Draw(mk); [dr.polygon([(x * 1024, (1 - y) * 1024) for x, y in clo['uv'][t]], fill=255) for t in clo['t'][lowf]]; a = Image.blend(a, a.filter(ImageFilter.GaussianBlur(22)), .92) if fit.startswith('female') or fit == 'male_casualsuit06' else a; a.paste(b, (0, 0), mk.filter(ImageFilter.MaxFilter(5))); at.paste(a, (1024, 0)); h = np.asarray(im(f'hair_{hair}.png', 1024)).astype('f4').copy(); g = h[..., :3].mean(-1, keepdims=True); m = g[h[..., 3] > 128].mean(); h[..., :3] = (g / m * arr([33, 26, 22])).clip(0, 150); at.paste(Image.fromarray(h.astype('u1')), (0, 1024)); at.paste(im(f'outfit_{shoe}.jpg', 512), (1024, 1024)); at.paste(im('eyes_darkbrown.png', 256), (1536, 1024)); q = np.asarray(im('eyebrows_eyebrow001.png' if sx == 'male' else 'eyebrows_eyebrow006.png', 256)).copy(); q[..., :3] = (22, 17, 14); at.paste(Image.fromarray(q), (1792, 1024)); q = np.asarray(im('eyelashes_eyelashes01.png', 256)).copy(); q[..., :3] = (12, 10, 9); at.paste(Image.fromarray(q), (1536, 1280))
    al = np.asarray(at)[1536, 1040]; at.save(out / f'human_{name}.webp', quality=92, method=4, exact=True)
    P = [(body, (0, 0, 1024), SKIN, None), (clo, (1024, 0, 1024), TOP, lowf), (hr, (0, 1024, 1024), HAIR, None), (sho, (1024, 1024, 512), SHOE, None), (ey, (1536, 1024, 256), EYE, None), (br, (1792, 1024, 256), HAIR, None), (la, (1536, 1280, 256), HAIR, None)]
    VV, WW, FF, TT, KK, SM = [], [], [], [], [], []; base = 0
    def put(p, rc, k, low):
        nonlocal base; key = p['f'].astype('i8') * 1000003 + p['t']; kk = np.full(len(p['f']), k); kk = np.where(low, LOW, k) if low is not None else kk; key = key * 10 + kk[:, None]; u, i, inv = np.unique(key, return_index=True, return_inverse=True); vi = p['f'].reshape(-1)[i]; ti = p['t'].reshape(-1)[i]; uv = p['uv'][ti]; VV.append(p['v'][vi]); WW.append(p['w'][vi]); TT.append(np.stack([(rc[0] + np.clip(uv[:, 0], 0, 1) * rc[2]) / Z, (rc[1] + (1 - np.clip(uv[:, 1], 0, 1)) * rc[2]) / Z], 1)); KK.append(np.repeat(kk, 3)[i]); FF.append(inv.reshape(-1, 3) + base); SM.append(vi + 100000 * len(SM)); base += len(vi)
    for p in P: put(*p)
    if gear:
        (hv, hf), (sv, sf) = helmet(V); hb = NAMES.index('head')
        def solid(v, f, k, wt): nonlocal base; VV.append(v.astype('f4')); WW.append(wt); TT.append(np.zeros((len(v), 2)) + .75); KK.append(np.full(len(v), k)); FF.append(f + base); SM.append(np.arange(len(v)) + 100000 * len(SM)); base += len(v)
        one = lambda n, b: np.eye(len(NAMES), dtype='f4')[np.full(n, NAMES.index(b))]; solid(hv, hf, SHELL, one(len(hv), 'head')); solid(sv, sf, STRAP, one(len(sv), 'head')); hy = hv[:, 1].max() - .20; q = WW[2]; keep = ~((VV[2][FF[2] - len(VV[0]) - len(VV[1])][..., 1].max(1) > hy)); FF[2] = FF[2][keep]
        if name != 'girlpilot' or 1: pv, pf = podpack(V); solid(pv, pf, PACK, one(len(pv), 'spine03') if name == 'pilot' else one(len(pv), 'root'))
    v, wt, f, t, k, sm = np.concatenate(VV), np.concatenate(WW), np.concatenate(FF), np.concatenate(TT), np.concatenate(KK), np.concatenate(SM); us, sm = np.unique(sm, return_inverse=True); buf = bytearray(); meta = dict(nv=len(v), nf=len(f), h=float(v[:, 1].max()), poses={}); q = np.zeros((len(v), 4), 'i2'); q[:, :3] = np.round(v * 15000); q[:, 3] = k; buf += q.tobytes() + np.round(t * 65535).astype('u2').tobytes() + f.astype('u4').tobytes(); order_ = [a for a in POSES[name]]
    for kind, n in order_:
        for i in range(n):
            R, Pp, Hh = posed(V, kind, i / n); M = np.einsum('vb,bij->vij', wt, R); T = np.einsum('vb,bi->vi', wt, Pp - np.einsum('bij,bj->bi', R, Hh)); x = np.einsum('vij,vj->vi', M, v) + T
            if kind in ('walk', 'hwalk', 'stand', 'photo', 'sit', 'warm', 'hold', 'talk', 'board'): x[:, 1] -= x[:, 1].min()
            s = np.zeros((len(us), 3)); s[sm] = x; no = vnormals(s, sm[f])[sm]; c = np.zeros((len(v), 4), 'i2'); c[:, :3] = np.round(x * 15000).clip(-32767, 32767); d = np.zeros((len(v), 4), 'i1'); d[:, :3] = no * 127; meta['poses'].setdefault(kind, []).append(len(buf)); buf += c.tobytes() + d.tobytes()
    (out / f'human_{name}.bin').write_bytes(buf); return name, meta
if __name__ == '__main__':
    N = list(CAST) if len(sys.argv) < 3 else sys.argv[2].split(','); M = json.load(open(out / 'humans.json')) if (out / 'humans.json').exists() else {}
    with Pool(3) as p:
        for n, m in p.imap_unordered(build, N): M[n] = m; print(n, m['nv'], m['nf'], round(m['h'], 2), 'm', flush=True)
    json.dump(M, open(out / 'humans.json', 'w'))
