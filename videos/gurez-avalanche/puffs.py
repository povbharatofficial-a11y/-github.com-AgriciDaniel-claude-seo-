"""Powder-snow puffs, lit from six sides so the page can relight them. -> data/puff_a.png (from right, top, front), data/puff_b.png (from left, below, alpha)"""
import numpy as np, sys
from pathlib import Path
from scipy.ndimage import zoom, gaussian_filter as gf
from PIL import Image
from multiprocessing import Pool
out = Path(__file__).resolve().parent / 'data'; n = 200; TILE = 512
def tile(v):
    rng = np.random.default_rng(50 + v); g = np.linspace(-1, 1, n, dtype='f4'); Y, X, Z = np.meshgrid(-g, g, g, indexing='ij')
    def nz(f): k = rng.random((f + 4,) * 3).astype('f4'); return zoom(k, n / f, order=2 if f < 60 else 1)[:n, :n, :n]
    # a cluster of round billows, each covered in smaller and smaller ones, with torn powder at the rim
    d = np.full((n, n, n), 9., 'f4')
    for i in range(34): c = rng.normal(0, .29, 3) * [1, .85, 1]; r = rng.uniform(.13, .37) * (1 - .3 * np.linalg.norm(c)); d = np.minimum(d, np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2) - r)
    b = lambda f: np.abs(2 * nz(f) - 1); d = d + .15 * (b(6) - .3) + .095 * (b(13) - .3) + .060 * (b(26) - .3) + .036 * (b(50) - .3) + .02 * (b(90) - .3)
    den = (np.clip(-d / .045, 0, 1) + .10 * np.clip(.10 - d, 0, .1) / .1 * (nz(40) > .52)) * np.clip((.97 - np.sqrt(X * X + Y * Y + Z * Z)) / .15, 0, 1); k = 13. / n
    cx = np.cumsum(den, 1); cy = np.cumsum(den, 0); cz = np.cumsum(den[:, :, ::-1], 2)[:, :, ::-1]; ph = lambda c: .76 * np.exp(-c * k * 1.35) + .24 * np.exp(-c * k * .24); T = np.exp(-(cz - den) * k * 2.6); w = T * (1 - np.exp(-den * k * 2.6)); al = w.sum(2); m = np.maximum(al, 1e-4); I = lambda q: (w * q).sum(2) / m
    r, t, f, l, u = I(ph(cx[:, -1:] - cx)), I(ph(cy)), I(ph(cz)), I(ph(cx)), I(ph(cy[-1:] - cy)); return [np.clip(zoom(q, TILE / n, order=3), 0, 1).astype('f4') for q in (r, t, f, l, u, al)]
if __name__ == '__main__':
    A = np.zeros((TILE * 4, TILE * 4, 3), 'f4'); B = A.copy()
    with Pool(4) as p:
        for v, (r, t, f, l, u, al) in enumerate(p.imap(tile, range(16))):
            j, i = divmod(v, 4); s = np.s_[j * TILE:(j + 1) * TILE, i * TILE:(i + 1) * TILE]
            for c, (a, b) in enumerate(zip((r, t, f), (l, u, al))): A[s][..., c] = a; B[s][..., c] = b
    for D, f in ((A, 'puff_a.png'), (B, 'puff_b.png')): Image.fromarray((D * 255 + .5).astype('u1')).save(out / f)
