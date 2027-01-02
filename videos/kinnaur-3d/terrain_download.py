"""Heights (Copernicus 30 m) and colour (Sentinel-2) of Kinnaur -> SRC/*.npy, *.png.  usage: python terrain_download.py SRC [area...]"""
import sys, numpy as np, rasterio
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from PIL import Image
S = Path(sys.argv[1]); CRS = '+proj=tmerc +lat_0=31.5317 +lon_0=78.2521 +k=1 +x_0=0 +y_0=0 +datum=WGS84 +units=m'   # metres from the tower of Kalpa
D = {'sep': '2026/9/S2C_44RKV_20260920_0_L2A', 'oct2': '2026/10/S2A_44RKV_20261002_1_L2A', 'oct': '2026/10/S2C_44RKV_20261020_0_L2A', 'oct3': '2026/10/S2A_44RKV_20261022_1_L2A', 'nov': '2026/11/S2B_44RKV_20261104_0_L2A'}
AREAS = dict(kalpa=(-2500, -3500, 1201, 1201, 5, 'oct'), yulla=(-12060, -8030, 601, 601, 5, 'sep'), chit=(15450, 17930, 801, 801, 5, 'oct2'), shiv=(8650, -1530, 401, 401, 5, 'sep'), far=(-20000, -20000, 1251, 1251, 40, 'nov'))
SHARP = 12.5   # the distant mountains are painted in 12.5 m steps
def rd(u, a, b, rs, dt):
    x0, z0, w, h, st = a; out = np.zeros((b, h, w), dt)
    with rasterio.open(u) as s:
        for k in range(b): reproject(rasterio.band(s, k + 1), out[k], dst_transform=from_origin(x0 - st / 2, -z0 + st / 2, st, st), dst_crs=CRS, resampling=rs)
    return out
def one(n):
    *a, day = AREAS[n]; far = n == 'far'; tiles = [(31, 77), (31, 78)] if n in ('far',) else [(31, 78)]
    h = sum(rd(f'https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N{la}_00_E0{lo}_00_DEM/Copernicus_DSM_COG_10_N{la}_00_E0{lo}_00_DEM.tif', a, 1, Resampling.bilinear if far else Resampling.cubic_spline, 'float32')[0] for la, lo in tiles); np.save(S / f'{n}_h.npy', h)
    c = 0
    if far: a = [a[0] - 13.75, a[1] - 13.75, 4004, 4004, SHARP]
    for z in (['44/R/KV', '44/S/KA', '43/R/GQ', '43/S/GR'] if far else ['44/R/KV']):
        p = D[day].replace('44RKV', z.replace('/', '')); q = rd(f'https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/{z}/{p}/TCI.tif', a, 3, Resampling.cubic, 'uint8'); c = np.where(np.sum(c, 0) > 0, c, q) if np.ndim(c) else q
    Image.fromarray(np.moveaxis(c, 0, 2).astype('u1')).save(S / f'{n}_c.png'); return n, float(h.min()), float(h.max()), 'no colour', float((c.sum(0) == 0).mean())
with ThreadPoolExecutor(5) as x:
    for r in x.map(one, sys.argv[2:] or AREAS): print(r, flush=True)
