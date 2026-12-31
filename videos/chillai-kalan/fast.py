"""Draws the fast cut: every shot re-timed with motion-compensated frames, and zoom or whip transitions between shots.
usage: python fast.py hd_frames work_dir out_dir [every_nth]"""
import json, math, os, shutil, sys, cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor
SRC, WORK, OUT = sys.argv[1:4]; E = json.load(open(WORK + '/edit.json')); SH = E['shots']; N = round(E['end'] * 30); W, H = 1080, 1920; T = 4   # a transition is 2T frames long
gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
def src(s, t):
    if s['b'] - s['a'] > 10: return float(np.interp(t, [m[0] for m in E['map']], [m[1] for m in E['map']]))
    return s['a'] + (s['b'] - s['a']) * (t - s['t']) / (s['e'] - s['t'])
def frame(s, t):
    lo, hi = math.ceil(s['a'] * 30 + .01), math.floor(s['b'] * 30 - .01); q = min(max(src(s, t) * 30, lo), hi); i = int(q); u = q - i; rd = lambda k: cv2.imread(f'{SRC}/{k:05d}.jpg'); A = rd(i)
    if .08 < u and i + 1 <= hi:
        B = rd(i + 1)
        if u > .92: A = B
        else:
            g = [cv2.resize(cv2.cvtColor(z, cv2.COLOR_BGR2GRAY), (W // 3, H // 3), interpolation=cv2.INTER_AREA) for z in (A, B)]; d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST); f = cv2.resize(d.calc(g[0], g[1], None), (W, H)) * 3
            A = cv2.addWeighted(cv2.remap(A, gx - f[..., 0] * u, gy - f[..., 1] * u, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), 1 - u, cv2.remap(B, gx + f[..., 0] * (1 - u), gy + f[..., 1] * (1 - u), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), u, 0)
    k = s['z'] * (1 + .05 * (t - s['t']) / (s['e'] - s['t'])) if s['b'] - s['a'] < 10 else 1   # a slow push keeps every shot alive
    return A, k
def place(A, k, dx=0, dy=0): return cv2.warpAffine(A, np.float32([[k, 0, W / 2 * (1 - k) + dx], [0, k, H / 2 * (1 - k) + dy]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
def zoomed(A, k, spread): return sum(place(A, k * (1 + spread * j / 6)).astype(np.float32) for j in range(7)) / 7
def one(n):
    o = f'{OUT}/{n:05d}.jpg'
    if os.path.exists(o): return
    t = n / 30; i = max(k for k, s in enumerate(SH) if t >= s['t'] - 1e-6); s = SH[i]; j = None
    if i + 1 < len(SH) and (s['e'] - t) * 30 < T: j = i
    elif i and (t - s['t']) * 30 < T: j = i - 1
    if j is None: A, k = frame(s, t); F = place(A, k) if k != 1 else A
    else:
        a, b = SH[j], SH[j + 1]; u = ((t - b['t']) * 30 + T) / (2 * T); e = u * u * (3 - 2 * u); v = 4 * u * (1 - u); (A, ka), (B, kb) = frame(a, t), frame(b, t); kind = j % 3
        if kind == 0: X = zoomed(A, ka * (1 + .7 * e), .16 * v); Y = zoomed(B, kb * (1.35 - .35 * e), .12 * v)
        else:
            m = int(1 + 170 * v); d = e; hor = kind == 1; L = W if hor else H; X = place(A, ka, *((-L * d, 0) if hor else (0, -L * d))); Y = place(B, kb, *((L * (1 - d), 0) if hor else (0, L * (1 - d))))
            c = np.clip(((gx if hor else gy) - L * (1 - d)) / 60 + .5, 0, 1)[..., None]; Z = X * (1 - c) + Y * c; Z = cv2.blur(Z.astype(np.float32), (m, 1) if hor else (1, m)); X = Y = Z
        F = X * (1 - e) + Y * e
    cv2.imwrite(o + '.tmp.jpg', np.clip(F, 0, 255).astype(np.uint8), [1, 96]); os.rename(o + '.tmp.jpg', o)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); cv2.setNumThreads(1); shutil.copy(SRC + '/map.json', OUT); shutil.copy(WORK + '/edit.json', OUT); st = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    with ProcessPoolExecutor(4) as x: list(x.map(one, range(0, N, st), chunksize=6))
    print('frames', len(os.listdir(OUT)) - 2, 'of', N)
