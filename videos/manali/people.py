"""Sculpts the people of the Manali reel (invented people, nobody real): smooth bodies posed as pilots, passengers, walkers and cafe guests.
-> data/people.bin, data/people.json     usage: python people.py [test]"""
import json, sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from scipy.ndimage import map_coordinates as mc
from skimage.measure import marching_cubes
out = Path(__file__).resolve().parent / 'data'; A = lambda v: np.array(v, 'f4')
SKIN, COAT, LEG, BOOT, HAIR, SHELL, COLLAR, SOLE, STRAP, PACK, EYE, LIP, SHIRT = range(13)
def cone(P, a, b, r1, r2, sx=1., sz=1.):
    a, b = A(a), A(b); s = A([1 / sx, 1, 1 / sz]); q = (P - a) * s; d = (b - a) * s; h = np.clip((q @ d) / (d @ d + 1e-9), 0, 1); return np.linalg.norm(q - h[..., None] * d, axis=-1) - (r1 + (r2 - r1) * h)
def ell(P, c, r): r = A(r); k = np.linalg.norm((P - A(c)) / r, axis=-1); return (k - 1) * r.min()
def box(P, c, h, r=.01): q = np.abs(P - A(c)) - A(h) + r; return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
smin = lambda a, b, k: np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
def rx(a): c, s = np.cos(a), np.sin(a); return A([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = np.cos(a), np.sin(a); return A([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = np.cos(a), np.sin(a); return A([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def ik(a, c, l1, l2, pole):
    a, c = A(a), A(c); d = c - a; L = min(np.linalg.norm(d), (l1 + l2) * .995); u = d / (np.linalg.norm(d) + 1e-9); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = np.sqrt(max(0, l1 * l1 - x * x)); p = A(pole); p = p - u * (p @ u); p /= np.linalg.norm(p) + 1e-9
    return a + u * x + p * h, a + u * L
TH, SHN, UA, FA = .43, .42, .275, .255
def pose(k, f):
    """returns hip, torso turn B, head turn, legs (hip knee ankle footpitch), arms (shoulder elbow hand)"""
    w = 2 * np.pi * f; J = {'leg': {}, 'arm': {}}; ex = {}
    lean, yaw, hy, hz, nod, turn = 0, 0, .925, 0, 0, 0
    if k in ('walk', 'run', 'hwalk'):
        R = k == 'run'; st = .60 if R else .33; duty = .42 if R else .6; lean = .30 if R else .05; hy = (.875 if R else .915) + (.035 if R else .017) * np.cos(2 * w + (.9 if R else 0)); yaw = (.16 if R else .09) * np.sin(w)
        hip = A([.012 * np.sin(w), hy, 0])
        for s, ph in ((-1, 0.), (1, np.pi)):
            c = ((w + ph) / (2 * np.pi)) % 1
            if c < duty: q = c / duty; z = st * (1 - 2 * q) - (.08 if R else 0); y = .085 + (.10 if R else .06) * max(0, (q - .7) / .3) ** 2; pit = -.2 * max(0, 1 - q * 8) + (.8 if R else .55) * max(0, (q - .65) / .35)
            else: q = (c - duty) / (1 - duty); z = -st - (.08 if R else 0) + 2 * st * (q * q * (3 - 2 * q)) + 0; y = .085 + (.42 if R else .13) * np.sin(np.pi * q ** .8) + .06 * (1 - q) ** 2; pit = (1.1 if R else .55) * (1 - q) ** 1.3 - .2 * q
            h = hip + A([s * .095, -.02, 0]); kn, an = ik(h, [s * .10, y, z], TH, SHN, [s * .08, 0, 1]); J['leg'][s] = (h, kn, an, pit)
    elif k in ('stand', 'photo', 'kite', 'hold', 'talk'):
        hip = A([.025, .925, 0]); yaw = .08; lean = .02; nod = -.06 if k == 'hold' else .05
        for s in (-1, 1): h = hip + A([s * .095, -.02, 0]); kn, an = ik(h, [s * .13 + (.02 if s > 0 else 0), .085, .06 * s], TH, SHN, [s * .2, 0, 1]); J['leg'][s] = (h, kn, an, 0)
    elif k in ('sit', 'warm'):
        hip = A([0, .50, 0]); lean = .10 if k == 'sit' else .34; nod = .12
        for s in (-1, 1): h = hip + A([s * .10, 0, .02]); kn, an = ik(h, [s * .13, .085, .43 + .05 * s], TH, SHN, [s * .15, 1, .5]); J['leg'][s] = (h, kn, an, 0)
    elif k == 'floor':
        hip = A([0, .13, 0]); lean = -.10
        for s in (-1, 1): h = hip + A([s * .10, .01, .02]); kn, an = ik(h, [s * .16, .07, .52 + .10 * s], TH, SHN, [s * .5, 1, 0]); J['leg'][s] = (h, kn, an, -.2)
    elif k in ('pilot', 'guest', 'cheer'):
        hip = A([0, .70, 0]); lean = -.42 if k == 'pilot' else -.38; nod = .38
        for s in (-1, 1): h = hip + A([s * .10, .02, .03]); kn, an = ik(h, [s * (.20 if k == 'pilot' else .11), .43 + (.03 * s if k != 'pilot' else 0), .60 + .05 * s], TH, SHN, [s * .35, 1, .6]); J['leg'][s] = (h, kn, an, .35)
    elif k in ('ride', 'ride2'):
        hip = A([0, .88 if k == 'ride' else .93, 0]); lean = .10; nod = .02
        for s in (-1, 1): h = hip + A([s * .10, 0, .02]); kn, an = ik(h, [s * (.15 if k == 'ride' else .24), .40, .40 if k == 'ride' else .16], TH, SHN, [s * .35, .6, 1]); J['leg'][s] = (h, kn, an, .95)
    elif k == 'board':
        hip = A([0, .62, -.16]); lean = .62; nod = -.30; yaw = .25; turn = .35
        for s in (-1, 1): h = hip + A([s * .10, -.01, .02]); kn, an = ik(h, [s * .30, .085, .03], TH, SHN, [s * .55, .1, 1]); J['leg'][s] = (h, kn, an, 0)
    B = ry(yaw) @ rx(lean); up = lambda v: hip + B @ A(v); J.update(hip=hip, B=B, up=up, head=up([0, .665, .02]), HR=ry(yaw * .3 + turn) @ rx(lean * .45 + nod))
    for s in (-1, 1):
        sh = up([s * .172, .445, -.005]); pole = [s * .5, -.4, -1]
        if k in ('hold', 'hwalk') and s > 0: hd = up([.13, .26, .25]); pole = [1, -1, -.2]
        elif k == 'hold': hd = up([s * .22, .03, .12]); pole = [s * .7, -.2, -1]
        elif k == 'talk' and s > 0: hd = up([.24, .27, .36]); pole = [.8, -1, -.2]
        elif k == 'talk': hd = up([s * .23, -.03, .08]); pole = [s * .7, -.2, -1]
        elif k == 'ride': hd = A([s * .31, 1.06, .56]); pole = [s, -.5, -.5]
        elif k == 'ride2': hd = up([s * .16, .34, .40]); pole = [s * .9, -.8, -.2]
        elif k == 'board': hd = up([s * .60, .30, .22]); pole = [s * .3, -.6, -1]
        elif k == 'warm': hd = up([s * .11, .20, .47]); pole = [s * .8, -.9, -.2]
        elif k in ('walk', 'hwalk'): a = -s * np.sin(w + np.pi / 2) * .45; hd = sh + A([s * .06, -.50 * np.cos(a), .50 * np.sin(a) + .05])
        elif k == 'run': a = -s * np.sin(w + np.pi / 2); hd = up([s * .30, .30 + .06 * a, .16 + .16 * a]); pole = [s * 1, -.8, -.6]
        elif k == 'stand': hd = up([s * .255, -.055, .05]) if s < 0 else up([s * .235, -.03, .10]); pole = [s * .7, -.2, -1]
        elif k == 'photo': hd = up([s * .06, .52, .36]); pole = [s * .8, -1, -.2]
        elif k == 'kite': hd = up([s * .42, .62, .10]); pole = [s, -.6, -.4]
        elif k == 'sit': hd = up([s * .17, .17, .36]) if s < 0 else up([.09, .36, .30]); pole = [s * .8, -.7, -.3]
        elif k == 'floor': hd = up([s * .30, .02, -.20]) if s < 0 else up([.12, .22, .34]); pole = [s, .1, -.8]
        elif k == 'pilot': hd = up([s * .30, .80, .10]); pole = [s, -.4, -.2]
        elif k == 'guest': hd = up([s * .16, .34, .24]) if s < 0 else up([.30, .55, .44]); pole = [s * .9, -.8, -.2]
        elif k == 'cheer': hd = up([s * .62, .66, .12]); pole = [0, -1, -.3]
        e, h = ik(sh, hd, UA, FA, pole); J['arm'][s] = (sh, e, h)
    return J
