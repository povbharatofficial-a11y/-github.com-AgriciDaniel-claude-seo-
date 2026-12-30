"""Opening, 30 fps: the flight over Shimla, through the door, up to the priest. python opening.py frames_dir seconds"""
import sys, os, shutil, subprocess, json
import numpy as np
d, total = sys.argv[1], round(float(sys.argv[2]) * 30); o = f'{d}/opening'; shutil.rmtree(o, ignore_errors=True); os.makedirs(o)
n = len(os.listdir(f'{d}/flight')); m = len(os.listdir(f'{d}/flyin')); INS, X = 27, 3; k = total - INS + X
u = np.linspace(0, 1, k); at = np.interp(u, [0, .2, .55, .84, 1], [0, .22, .52, .79, .972]) * (n - 1)  # quick start, a moment on the church, fast dive
seq = [f'{d}/flight/{round(i):04d}.jpg' for i in at]; into = [f'{d}/flyin/{round(145 + (m - 2 - 145) * j / (INS - 1)):04d}.jpg' for j in range(INS)]
for j, f in enumerate(seq + into[X:]): shutil.copy(f, f'{o}/{j:04d}.jpg')
for j in range(X):  # short dissolve in the dark doorway
    q = (j + 1) / (X + 1); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', seq[k - X + j], '-i', into[j], '-filter_complex', f'[0][1]blend=all_expr=A*{1 - q}+B*{q}', '-q:v', '2', f'{o}/{k - X + j:04d}.jpg'], check=True)
json.dump({x: len(os.listdir(f'{d}/{x}')) for x in os.listdir(d) if os.path.isdir(f'{d}/{x}')}, open(f'{d}/counts.json', 'w')); print(len(os.listdir(o)), 'frames')
