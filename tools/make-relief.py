"""Bake shaded-relief maps from public elevation tiles (AWS Terrain Tiles).
usage: python tools/make-relief.py            -> styles/map-reveal/assets/relief-*.jpg + relief.json"""
import io, json, math, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "styles/map-reveal/assets"
URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
# name: (west, south, east, north, tile zoom, output width, relief strength)
REGIONS = {
    "wide":  (58, -2, 106, 46, 6, 2200, 1.0),
    "mid":   (82, 16, 98, 33, 8, 2400, 1.0),
    "close": (86.8, 24.9, 90.2, 28.6, 10, 2200, 1.0),
}
RAMP = [(-6000, (4, 18, 48)), (-3000, (7, 34, 82)), (-200, (14, 70, 130)), (-1, (38, 128, 170)),
        (0, (74, 124, 52)), (80, (92, 142, 56)), (300, (142, 152, 66)), (900, (186, 150, 78)),
        (2000, (168, 112, 62)), (3500, (142, 98, 72)), (4800, (176, 146, 122)), (5600, (238, 238, 242)), (9000, (255, 255, 255))]

def px(lon, lat, z):
    n = 256 * 2 ** z
    return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n

def tile(z, x, y):
    for i in range(4):
        try:
            b = urllib.request.urlopen(URL.format(z=z, x=x, y=y), timeout=30).read()
            a = np.asarray(Image.open(io.BytesIO(b)).convert("RGB"), dtype=np.float32)
            return x, y, a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
        except Exception:
            if i == 3: raise
            time.sleep(1 + i)

meta = {}
for name, (w, s, e, n, z, width, k) in REGIONS.items():
    x0, y0 = px(w, n, z); x1, y1 = px(e, s, z)
    tx0, ty0, tx1, ty1 = int(x0 // 256), int(y0 // 256), int(x1 // 256), int(y1 // 256)
    dem = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256), np.float32)
    jobs = [(z, x, y) for x in range(tx0, tx1 + 1) for y in range(ty0, ty1 + 1)]
    with ThreadPoolExecutor(16) as ex:
        for x, y, a in ex.map(lambda j: tile(*j), jobs):
            dem[(y - ty0) * 256:(y - ty0 + 1) * 256, (x - tx0) * 256:(x - tx0 + 1) * 256] = a
    dem = dem[int(y0) - ty0 * 256:int(y1) - ty0 * 256, int(x0) - tx0 * 256:int(x1) - tx0 * 256]
    height = round(width * dem.shape[0] / dem.shape[1])
    dem = np.asarray(Image.fromarray(dem).resize((width, height), Image.LANCZOS))
    mpp = 111320 * math.cos(math.radians((n + s) / 2)) * (e - w) / width
    gy, gx = np.gradient(dem, mpp)
    ex_ = k * (mpp / 90) ** 0.42 * 1.6                       # exaggerate more when zoomed out
    gx, gy = gx * ex_, gy * ex_
    shade = np.clip((-0.55 * -gx + -0.55 * -gy + 0.72) / np.sqrt(gx ** 2 + gy ** 2 + 1) / 0.72, 0.18, 1.55)
    ks = np.array([r[0] for r in RAMP], np.float32)
    rgb = np.stack([np.interp(dem, ks, [r[1][c] for r in RAMP]) for c in range(3)], -1)
    land = (dem >= 0)[..., None]
    rgb = rgb * np.where(land, shade[..., None], 0.75 + 0.25 * shade[..., None])
    rng = np.random.default_rng(7)
    rgb += rng.normal(0, 3.5, dem.shape)[..., None] * land
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    img.save(OUT / f"relief-{name}.jpg", quality=84, optimize=True)
    meta[name] = dict(w=w, s=s, e=e, n=n)
    print(name, img.size, (OUT / f"relief-{name}.jpg").stat().st_size // 1024, "KB", len(jobs), "tiles")
(OUT / "relief.json").write_text(json.dumps(meta))
