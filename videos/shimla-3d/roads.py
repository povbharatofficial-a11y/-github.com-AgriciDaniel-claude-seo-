"""The road with cars through Sanjauli, from OpenStreetMap -> data/roads.json. usage: python roads.py SRC"""
import json, sys
from math import hypot
from pathlib import Path
from osm import read
L = lambda p: sum(hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(p, p[1:]))
# the part of Cart Road that starts at Sanjauli (1760 m east, 70 m south of the Ridge) and is about 1.2 km long
R = [p if hypot(p[0][0] - 1760, p[0][1] - 70) < 90 else p[::-1] for t, p in read(sys.argv[1]) if t.get('highway') == 'secondary' and 1000 < L(p) < 1500 and min(hypot(q[0] - 1760, q[1] - 70) for q in (p[0], p[-1])) < 90]
assert R; (Path(__file__).resolve().parent / 'data/roads.json').write_text(json.dumps({'cart': [[round(a, 2), round(b, 2)] for a, b in R[0]]})); print(len(R), len(R[0]), R[0][0], R[0][-1])
