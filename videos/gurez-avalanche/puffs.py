"""Powder-snow puffs, lit from six sides so the page can relight them. -> data/puff_a.png (from right, top, front), data/puff_b.png (from left, below, alpha)"""
import numpy as np, sys
from pathlib import Path
from scipy.ndimage import zoom, gaussian_filter as gf
from PIL import Image
sys.argv = ['x']; n = 160; out = Path(__file__).resolve().parent / 'data'; rng = np.random.default_rng(5); A = np.zeros((1024, 1024, 3)); B = A.copy(); g = np.linspace(-1, 1, n); Y, X, Z = np.meshgrid(-g, g, g, indexing='ij')
def nz(f): k = rng.random((f + 3,) * 3); return zoom(k, n / (f), order=3)[:n, :n, :n]
for v in range(16):
    # a cluster of round billows, each with smaller ones on it
    d = np.full((n, n, n), 9.); 
    for i in range(26): c = rng.normal(0, .30, 3) * [1, .85, 1]; r = rng.uniform(.17, .40) * (1 - .3 * np.linalg.norm(c)); d = np.minimum(d, np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2) - r)
    b = lambda f: np.abs(2 * nz(f) - 1); d = d + .15 * (b(6) - .3) + .085 * (b(13) - .3) + .045 * (b(27) - .3) + .02 * (b(52) - .3); den = np.clip(-d / .06, 0, 1) * np.clip((.97 - np.sqrt(X * X + Y * Y + Z * Z)) / .15, 0, 1); k = 13. / n
    cx = np.cumsum(den, 1); cy = np.cumsum(den, 0); cz = np.cumsum(den[:, :, ::-1], 2)[:, :, ::-1]; ph = lambda c: .72 * np.exp(-c * k * 1.0) + .28 * np.exp(-c * k * .22); T = np.exp(-(cz - den) * k * 2.2); w = T * (1 - np.exp(-den * k * 2.2)); al = w.sum(2); m = np.maximum(al, 1e-4); I = lambda q: (w * q).sum(2) / m
    r, t, f, l, u = I(ph(cx[:, -1:] - cx)), I(ph(cy)), I(ph(cz)), I(ph(cx)), I(ph(cy[-1:] - cy)); j, i = divmod(v, 4)
    for D, ch in ((A, (r, t, f)), (B, (l, u, al))):
        for c, q in enumerate(ch): D[j * 256:j * 256 + 256, i * 256:i * 256 + 256, c] = np.clip(zoom(q, 256 / n, order=1), 0, 1)
for D, f in ((A, 'puff_a.png'), (B, 'puff_b.png')): Image.fromarray((D * 255 + .5).astype('u1')).save(out / f)
