"""Shots with fast movement, built from the real sharpened frames (blending between frames smears them).
python opening.py hd_dir frames_dir : flight over Shimla -> door -> priest, 134 frames at 30 fps, and the daytime street shot"""
import sys, os, shutil, subprocess, json
h, d = sys.argv[1:3]
def fresh(n): shutil.rmtree(f'{d}/{n}', ignore_errors=True); os.makedirs(f'{d}/{n}'); return f'{d}/{n}'
o = fresh('opening'); m = len(os.listdir(f'{d}/flyin')); INS, X = 27, 3
seq = [f'{h}/F/{i:04d}.jpg' for i in [*range(1, 37, 2), *range(37, 104), *range(105, 154, 2)]]; k = len(seq)  # fast, normal, fast
into = [f'{d}/flyin/{round(145 + (m - 2 - 145) * j / (INS - 1)):04d}.jpg' for j in range(INS)]
for j, f in enumerate(seq + into[X:]): shutil.copy(f, f'{o}/{j:04d}.jpg')
for j in range(X):  # short dissolve in the dark doorway
    q = (j + 1) / (X + 1); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', seq[k - X + j], '-i', into[j], '-filter_complex', f'[0][1]blend=all_expr=A*{1 - q}+B*{q}', '-q:v', '2', f'{o}/{k - X + j:04d}.jpg'], check=True)
o = fresh('day')
for j in range(66): shutil.copy(f'{h}/A/{j + 8:04d}.jpg', f'{o}/{j:04d}.jpg')
json.dump({x: len(os.listdir(f'{d}/{x}')) for x in os.listdir(d) if os.path.isdir(f'{d}/{x}')}, open(f'{d}/counts.json', 'w')); print(len(os.listdir(f'{d}/opening')), 'opening frames')
