"""Heights (Copernicus 30 m) and colour (Sentinel-2, Oct 2026) of Shimla -> SRC/*.npy, *.png.  usage: python terrain_download.py SRC"""
import sys, numpy as np, rasterio
from pathlib import Path
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from pyproj import Transformer
from PIL import Image
S = Path(sys.argv[1]); CX, CY = Transformer.from_crs(4326, 32643, always_xy=True).transform(77.1746, 31.1044)
AREAS = dict(town=(-2000, -4000, 1601, 1601, 5), lodge=(-5000, -1500, 601, 601, 5), far=(-20000, -24000, 1001, 1001, 40))
def rd(u, a, b, rs, dt):
    x0, z0, w, h, st = a; out = np.zeros((b, h, w), dt)
    with rasterio.open(u) as s:
        for k in range(b): reproject(rasterio.band(s, k + 1), out[k], dst_transform=from_origin(CX + x0 - st / 2, CY - z0 + st / 2, st, st), dst_crs='EPSG:32643', resampling=rs)
    return out
for n, a in AREAS.items():

    h = sum(rd(f'https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N{la}_00_E0{lo}_00_DEM/Copernicus_DSM_COG_10_N{la}_00_E0{lo}_00_DEM.tif', a, 1, Resampling.bilinear if n == 'far' else Resampling.cubic_spline, 'float32')[0] for la, lo in ([(31, 77), (30, 77), (31, 76), (30, 76)] if n == 'far' else [(31, 77)])); np.save(S / f'{n}_h.npy', h); print(n, h.min(), h.max(), flush=True)
    c = None
    for t in sys.argv[2:]:
        q = rd(f'https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/43/R/{t}/TCI.tif', a, 3, Resampling.average if n == 'far' else Resampling.cubic, 'uint8'); q = np.where(q.sum(0) == 0, 255, q).astype('f4'); c = [q] if c is None else c + [q]
    c = np.stack(c); k = np.argsort(c.sum(1), 0)[:3]; c = np.take_along_axis(c, k[:, None].repeat(3, 1), 0).mean(0).clip(0, 255).astype('uint8')   # the darkest days of each place: no clouds
    Image.fromarray(np.moveaxis(c, 0, 2)).save(S / f'{n}_oct.png'); print(n, 'colour', (c.sum(0) == 0).mean(), c.mean(), flush=True)
