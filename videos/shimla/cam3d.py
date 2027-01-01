"""3D camera moves through still pictures: depth is estimated, then every output pixel is traced through the relief, so near things pass far things.
usage: cam3d.py work_dir depth_model.onnx name[,name] [only_frames]   (work_dir holds edit.json and stills.json)
stills.json: name -> {src, x (where the 9:16 window sits), pad (sky added on top), crop, move: [side, rise, zoom from, zoom to], focus: [x, y] the camera flies towards, gap: widest near thing in px, sat}"""
import cv2, json, numpy as np, os, sys, onnxruntime as ort
WORK, MODEL, NAMES = sys.argv[1], sys.argv[2], sys.argv[3].split(','); W, H = 1080, 1920; cv2.setNumThreads(1)
ED = json.load(open(WORK + '/edit.json')); ST = json.load(open(WORK + '/stills.json')); so = ort.SessionOptions(); so.intra_op_num_threads = 2; net = ort.InferenceSession(MODEL, so)
def load(c):
    im = cv2.imread(c['src']); h, w = im.shape[:2]; a = c.get('crop', [0, 0, 1, 1]); im = im[int(a[1] * h):int(a[3] * h), int(a[0] * w):int(a[2] * w)]; h, w = im.shape[:2]
    if c.get('pad'):   # clear sky carried upwards
        p = int(h * c['pad']); top = cv2.GaussianBlur(cv2.resize(im[:6], (w, p)), (0, 0), 25); im = np.vstack([top, im]); h += p
    if w / h > 9 / 16: k = int(h * 9 / 16); x = int((w - k) * c.get('x', .5)); im = im[:, x:x + k]
    else: k = int(w * 16 / 9); y = int((h - k) * c.get('y', .5)); im = im[y:y + k]
    small = im.shape[1] < W; im = cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4 if small else cv2.INTER_AREA)
    if im.shape and small: im = cv2.bilateralFilter(im, 5, 14, 2)
    im = cv2.addWeighted(im, 1.5, cv2.GaussianBlur(im, (0, 0), 2), -.5, 0); hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.float32); hsv[..., 1] *= c.get('sat', 1.08); hsv[..., 2] = 255 * (hsv[..., 2] / 255) ** c.get('gamma', 1); return cv2.cvtColor(hsv.clip(0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR)
def depth(im):
    t = cv2.resize(im, (518, 924))[:, :, ::-1].astype(np.float32) / 255; t = ((t - [.485, .456, .406]) / [.229, .224, .225]).transpose(2, 0, 1)[None].astype(np.float32); d = net.run(None, {net.get_inputs()[0].name: t})[0].squeeze(); lo, hi = np.percentile(d, [1, 99]); d = ((d - lo) / (hi - lo)).clip(0, 1).astype(np.float32); return cv2.bilateralFilter(cv2.dilate(cv2.resize(d, (W // 2, H // 2), interpolation=cv2.INTER_CUBIC), np.ones((5, 5))), 9, .08, 4)
def behind(im, D, gap):   # what stands behind the near things: their edges are taken away and the gap is filled from the far side
    low = cv2.erode(D, np.ones((gap, gap))); near = ((D - low) > .05).astype(np.uint8); near = cv2.dilate(near, np.ones((5, 5))); q = cv2.resize(im, (W // 4, H // 4), interpolation=cv2.INTER_AREA); m = cv2.resize(near, (W // 4, H // 4), interpolation=cv2.INTER_NEAREST); m = cv2.dilate(m, np.ones((3, 3)))
    fill = cv2.resize(cv2.inpaint(q, m, 4, cv2.INPAINT_TELEA), (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32); noise = np.random.default_rng(1).normal(0, 3, (H, W, 1)); a = cv2.GaussianBlur(cv2.resize(m * 1., (W, H)), (0, 0), 3)[..., None]; return np.clip(im * (1 - a) + (fill + noise) * a, 0, 255).astype(np.uint8), cv2.GaussianBlur(low, (0, 0), 6)
def trace(D, at, w2, h2, X, n=40):
    hit = np.zeros_like(X); done = np.zeros(X.shape, bool); pg = None
    for i in range(n + 1):
        q = 1 - i / n; x, y = at(q); g = cv2.remap(D, (x + 1) * w2 / 2 - .5, (y + 1) * h2 / 2 - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) - q; new = (g >= 0) & ~done; hit = np.where(new, q if pg is None else q + np.clip(g / (g - pg + 1e-6), 0, 1) / n, hit); done |= new; pg = g
    return cv2.medianBlur(hit.astype(np.float32), 5)
def frame(im, D, B, DB, edge, m, u, fx=0, fy=0):
    w2, h2 = W // 2, H // 2; X, Y = np.meshgrid((np.arange(w2, dtype=np.float32) + .5) / w2 * 2 - 1, (np.arange(h2, dtype=np.float32) + .5) / h2 * 2 - 1); e = .5 * u + .5 * u * u * (3 - 2 * u); cx, cy, z = m[0] * (2 * e - 1), m[1] * (2 * e - 1), m[2] + (m[3] - m[2]) * e
    def at(q): k = (1.06 + 1.1 * (abs(m[0]) + abs(m[1])) * .65) * (1 + z * (.12 + .88 * q)); return (X - fx) / k + fx + cx * (q - .35), (Y - fy) / k + fy + cy * (q - .35)
    big = lambda v, s: cv2.resize(((v + 1) * s / 2 - .5).astype(np.float32), (W, H)); x, y = at(trace(D, at, w2, h2, X)); xb, yb = at(trace(DB, at, w2, h2, X, 24)); get = lambda I, x, y: cv2.remap(I, big(x, W), big(y, H), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    # where the picture would be stretched over the side of a near thing, the layer behind it is shown
    steep = cv2.remap(edge, (x + 1) * w2 / 2 - .5, (y + 1) * h2 / 2 - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); gx, gy = cv2.Sobel(x, cv2.CV_32F, 1, 0, ksize=3) / 8 * w2 / 2, cv2.Sobel(y, cv2.CV_32F, 0, 1, ksize=3) / 8 * h2 / 2
    a = ((steep > .5) & ((np.minimum(gx, gy) < .42 / (1 + z * .5)))).astype(np.float32); a = cv2.GaussianBlur(cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((5, 5))), (0, 0), 1); a = cv2.resize(a, (W, H)).clip(0, 1)[..., None]
    return np.clip(get(im, x, y) * (1 - a) + get(B, xb, yb) * a, 0, 255).astype(np.uint8)
for name in NAMES:
    c = ST[name]; s = next(q for q in ED['shots'] if q['src'] == name); n = round((s['e'] - s['t']) * 30) + 10; o = f'{WORK}/p_{name}'; os.makedirs(o, exist_ok=True); im = load(c); D = depth(im); B, DB = behind(im, D, c.get('gap', 45)); edge = ((cv2.dilate(D, np.ones((5, 5))) - cv2.erode(D, np.ones((5, 5)))) > .045).astype(np.float32); cv2.imwrite(o + '/depth.png', (D * 255).astype(np.uint8))   # five spare frames at each end for the transitions
    for i in ([int(float(v) * (n - 1)) for v in sys.argv[4].split(',')] if len(sys.argv) > 4 else range(n)): cv2.imwrite(f'{o}/{i:04d}.jpg', frame(im, D, B, DB, edge, c['move'], i / (n - 1), *c.get('focus', [0, 0])), [1, 95])
