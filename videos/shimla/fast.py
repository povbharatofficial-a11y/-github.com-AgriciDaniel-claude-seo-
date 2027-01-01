"""Builds the silent picture: video clips re-timed with motion-compensated frames, 3D stills, and zoom transitions between full pictures.
usage: python fast.py work_dir out_dir [every_nth]   (work_dir: edit.json, v_<clip>/NNNN.jpg at 24 fps, p_<still>/NNNN.jpg with 5 spare frames at each end)"""
import glob, json, os, sys, cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor
WORK, OUT = sys.argv[1:3]; E = json.load(open(WORK + '/edit.json')); SH = E['shots']; N = round(E['end'] * 30); W, H, CF = 1080, 1920, 24
gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32)); T = [2 if SH[i + 1]['e'] - SH[i + 1]['t'] < 1 or SH[i]['e'] - SH[i]['t'] < 1 else 4 for i in range(len(SH) - 1)]   # a transition is 2T frames long
def sharp(A): return cv2.addWeighted(A, 1.45, cv2.GaussianBlur(A, (0, 0), 1.8), -.45, 0)
def up(A): return A if A.shape[1] == W else cv2.resize(A, (W, H), interpolation=cv2.INTER_LANCZOS4)
def frame(s, t):
    if s['kind'] == 'p': n = len(glob.glob(f"{WORK}/p_{s['src']}/0*.jpg")); return cv2.imread(f"{WORK}/p_{s['src']}/{min(n - 1, max(0, round((t - s['t']) * 30) + 5)):04d}.jpg")
    q = (s['a'] + (s['b'] - s['a']) * (t - s['t']) / (s['e'] - s['t'])) * CF; q = min(max(q, s['a'] * CF - 2), s['b'] * CF + 2, len(glob.glob(f"{WORK}/v_{s['src']}/*.jpg")) - 1.01); q = max(q, 0); i = int(q); u = q - i; rd = lambda k: cv2.imread(f"{WORK}/v_{s['src']}/{k:04d}.jpg"); A = rd(i)
    if .08 < u:
        B = rd(i + 1)
        if u > .92: A = B
        else:
            h, w = A.shape[:2]; X, Y = gx[:h, :w], gy[:h, :w]; g = [cv2.resize(cv2.cvtColor(z, cv2.COLOR_BGR2GRAY), (w // 2, h // 2), interpolation=cv2.INTER_AREA) for z in (A, B)]; d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST); f = cv2.resize(d.calc(g[0], g[1], None), (w, h)) * 2
            A = cv2.addWeighted(cv2.remap(A, X - f[..., 0] * u, Y - f[..., 1] * u, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 1 - u, cv2.remap(B, X + f[..., 0] * (1 - u), Y + f[..., 1] * (1 - u), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), u, 0)
    return sharp(up(A))
def place(A, k): return cv2.warpAffine(A, np.float32([[k, 0, W / 2 * (1 - k)], [0, k, H / 2 * (1 - k)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
def zoomed(A, k, spread): return sum(place(A, k * (1 + spread * j / 6)).astype(np.float32) for j in range(7)) / 7
def one(n):
    o = f'{OUT}/{n:05d}.jpg'
    if os.path.exists(o): return
    t = n / 30; i = max(k for k, s in enumerate(SH) if t >= s['t'] - 1e-6); s = SH[i]; j = None
    if i + 1 < len(SH) and (s['e'] - t) * 30 < T[i]: j = i
    elif i and (t - s['t']) * 30 < T[i - 1]: j = i - 1
    if j is None: F = frame(s, t)
    else:   # odd cuts fly in, even cuts pull out
        b = SH[j + 1]; u = ((t - b['t']) * 30 + T[j]) / (2 * T[j]); e = u * u * (3 - 2 * u); v = 4 * u * (1 - u); A, B = frame(SH[j], t), frame(b, t)
        if j % 3 != 1: X = zoomed(A, 1 + .9 * e, .2 * v); Y = zoomed(B, 1.4 - .4 * e, .14 * v)
        else: X = zoomed(A, 1 + .15 * e, .06 * v); Y = zoomed(B, 1.7 - .7 * e, .2 * v)
        F = X * (1 - e) + Y * e
    cv2.imwrite(o + '.tmp.jpg', np.clip(F, 0, 255).astype(np.uint8), [1, 95]); os.rename(o + '.tmp.jpg', o)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); cv2.setNumThreads(1); st = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    with ProcessPoolExecutor(4) as x: list(x.map(one, range(0, N, st), chunksize=6))
    print('frames', len(glob.glob(OUT + '/*.jpg')), 'of', N)
