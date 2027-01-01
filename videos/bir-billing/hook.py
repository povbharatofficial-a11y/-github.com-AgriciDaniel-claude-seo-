"""Joins the pictures of hook.cjs into the first 199 frames: four moments per frame are averaged, and where two zooms meet one melts into the other.
usage: python hook.py PICTURES_DIR FRAMES_DIR"""
import json, sys, os, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
SRC, OUT = sys.argv[1:3]; c = json.load(open(SRC + '/cuts.json')); S, J = c['S'], c['J']; F = {}
for n in os.listdir(SRC):
    if n.endswith('.jpg'): f, k, i = n[:-4].split('_'); F.setdefault(int(f), {}).setdefault(int(k), {})[int(i)] = f'{SRC}/{n}'
def one(f):
    A = 0
    for k, d in F[f].items():
        t = (f + k / 4 * .55) / 30; im = {i: (cv2.imread(p).astype(np.float32) / 255) ** 2.2 for i, p in d.items()}
        if len(im) == 1: X = next(iter(im.values()))
        else: a, b = sorted(im); u = min(1, max(0, (t - S[b][0] + J) / (2 * J))); e = u * u * (3 - 2 * u); X = im[a] * (1 - e) + im[b] * e
        A = A + X
    cv2.imwrite(f'{OUT}/{f:06d}.png', np.clip((A / len(F[f])) ** (1 / 2.2) * 255 + .5, 0, 255).astype(np.uint8))
os.makedirs(OUT, exist_ok=True); cv2.setNumThreads(1)
with ThreadPoolExecutor(3) as x: list(x.map(one, sorted(F)))
print('frames', len(F))
