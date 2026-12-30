"""Speed-ramped opening. python opening.py frames_dir : flight + flyin -> opening (one file per 30 fps frame)"""
import sys, os, shutil, subprocess, json
d = sys.argv[1]; o = f'{d}/opening'; shutil.rmtree(o, ignore_errors=True); os.makedirs(o)
fly = [*range(24, 95, 2), *range(96, 126), *range(127, 154, 2)]; ins = [round(145 + (258 - 145) * k / 26) for k in range(27)]
X = 3; seq = [f'{d}/flight/{i:04d}.jpg' for i in fly]; into = [f'{d}/flyin/{i:04d}.jpg' for i in ins]
for k, f in enumerate(seq + into[X:]): shutil.copy(f, f'{o}/{k:04d}.jpg')
for j in range(X):  # short dissolve in the dark doorway
    k = len(seq) - X + j; subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', seq[k], '-i', into[j], '-filter_complex', f'[0][1]blend=all_expr=A*{1 - (j + 1) / (X + 1)}+B*{(j + 1) / (X + 1)}', '-q:v', '3', f'{o}/{k:04d}.jpg'], check=True)
json.dump({x: len(os.listdir(f'{d}/{x}')) for x in os.listdir(d) if os.path.isdir(f'{d}/{x}')}, open(f'{d}/counts.json', 'w')); print(len(os.listdir(o)), 'frames')
