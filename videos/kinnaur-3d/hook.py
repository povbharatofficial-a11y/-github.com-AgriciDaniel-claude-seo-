"""Joins the pictures of hook.cjs into the first frames: the first three of the four moments per frame are joined by the
movement between them into a short, even blur (averaging them as they are shows stepped copies), and where two shots meet one melts into the other.
usage: python hook.py PICTURES_DIR FRAMES_DIR"""
import json, sys, os, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
SRC, OUT = sys.argv[1:3]; c = json.load(open(SRC + '/cuts.json')); S, J = c['S'], c['J']; F = {}
for n in os.listdir(SRC):
    if n.endswith('.jpg'): f, k, i = n[:-4].split('_'); F.setdefault(int(f), {}).setdefault(int(k), {})[int(i)] = f'{SRC}/{n}'
Y, X0 = np.mgrid[0:1920, 0:1080].astype(np.float32); N = 5
def lin(p): return (cv2.imread(p).astype(np.float32) / 255) ** 2.2
def between(pa, pb):  # N pictures from a to just before b, each moved along the flow
    ga, gb = (cv2.imread(p, 0) for p in (pa, pb)); D = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    h = lambda g: cv2.resize(g, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); up = lambda w: cv2.resize(w, (1080, 1920)) * 2
    ab, ba = up(D.calc(h(ga), h(gb), None)), up(D.calc(h(gb), h(ga), None)); a, b = lin(pa), lin(pb); T = 0
    w = lambda im, v, s: cv2.remap(im, X0 + v[..., 0] * s, Y + v[..., 1] * s, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    for i in range(N): u = i / N; T = T + w(a, ab, -u) * (1 - u) + w(b, ba, -(1 - u)) * u
    return T / N
def one(f):
    d = F[f]; K = [k for k in (0, 1, 2) if k in d]; A = {}; n = {}
    for i in {i for k in K for i in d[k]}:
        P = [d[k][i] for k in K if i in d[k]]
        A[i] = sum(between(p, q) for p, q in zip(P, P[1:])) / (len(P) - 1) if len(P) > 1 else lin(P[0])
    X = A[min(A)]
    if len(A) > 1: a, b = sorted(A); u = min(1, max(0, ((f + .275) / 30 - S[b][0] + J) / (2 * J))); e = u * u * (3 - 2 * u); X = A[a] * (1 - e) + A[b] * e
    cv2.imwrite(f'{OUT}/{f:06d}.png', np.clip(X ** (1 / 2.2) * 255 + .5, 0, 255).astype(np.uint8))
os.makedirs(OUT, exist_ok=True); cv2.setNumThreads(1)
with ThreadPoolExecutor(3) as x: list(x.map(one, sorted(F)))
print('frames', len(F))
