#!/usr/bin/env python3
"""Take still pictures of a level page. Python 3 standard library only.

  shoot.py PROJECT "2.5:0,2.5:1"            stills: time in seconds, then the level
  shoot.py PROJECT --pair 2.5:3 --label X   before and after sheet (level 2 and level 3)
  shoot.py PROJECT --same 2.5:3             shoot twice, fail if the two pictures differ
  shoot.py PROJECT --strip 2.5 --levels 9   every level from 0 to 9 in one picture
  shoot.py PROJECT --serve                  serve the folder and print the address
  shoot.py --find-browser                   print the browser it will use

It drives a Chrome-family browser that is already on the computer, with its own
empty profile, so it never touches the windows you have open. Nothing is installed.
Set ANY_IDEA_BROWSER to the browser's path to choose one yourself.
"""
import argparse, functools, glob, html, http.server, os, shutil, struct, subprocess, sys, tempfile, threading, time, zlib

HOME = os.path.expanduser('~')
CREDIT = 'Built one level at a time with any-idea'


# ---------------------------------------------------------------- browser
def candidates():
    env = os.environ.get('ANY_IDEA_BROWSER')
    if env:
        yield env
    shells = []
    for root in ('Library/Caches/ms-playwright', '.cache/ms-playwright', 'AppData/Local/ms-playwright'):
        shells += glob.glob(os.path.join(HOME, root, 'chromium_headless_shell-*', '*', 'chrome-headless-shell*'))
    yield from sorted((s for s in shells if os.path.isfile(s)), reverse=True)
    if sys.platform == 'darwin':
        for app, exe in (('Google Chrome', 'Google Chrome'), ('Chromium', 'Chromium'),
                         ('Microsoft Edge', 'Microsoft Edge'), ('Brave Browser', 'Brave Browser')):
            for base in ('/Applications', os.path.join(HOME, 'Applications')):
                yield f'{base}/{app}.app/Contents/MacOS/{exe}'
    elif os.name == 'nt':
        for base in (os.environ.get('PROGRAMFILES', ''), os.environ.get('PROGRAMFILES(X86)', ''), os.environ.get('LOCALAPPDATA', '')):
            for rel in (r'Google\Chrome\Application\chrome.exe', r'Microsoft\Edge\Application\msedge.exe',
                        r'BraveSoftware\Brave-Browser\Application\brave.exe', r'Chromium\Application\chrome.exe'):
                if base:
                    yield os.path.join(base, rel)
    else:
        for name in ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge', 'brave-browser'):
            found = shutil.which(name)
            if found:
                yield found


def find_browser():
    for path in candidates():
        if path and os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None


# ---------------------------------------------------------------- pictures
def read_png(path):
    """Return (width, height, pixel bytes or None). Handles what Chrome writes: 8-bit RGB or RGBA."""
    data = open(path, 'rb').read()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('not a PNG file: ' + path)
    pos, idat, head = 8, [], None
    while pos < len(data):
        size, kind = struct.unpack('>I4s', data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + size]
        pos += 12 + size
        if kind == b'IHDR':
            head = struct.unpack('>IIBBBBB', body)
        elif kind == b'IDAT':
            idat.append(body)
        elif kind == b'IEND':
            break
    w, h, depth, ctype, _, _, interlace = head
    if depth != 8 or interlace or ctype not in (2, 6):
        return w, h, None
    bpp = 3 if ctype == 2 else 4
    raw, stride = zlib.decompress(b''.join(idat)), w * bpp
    out, prev, i = bytearray(h * stride), bytearray(stride), 0
    for y in range(h):
        f, line = raw[i], bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        if f == 1:
            for x in range(bpp, stride):
                line[x] = (line[x] + line[x - bpp]) & 255
        elif f == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(stride):
                line[x] = (line[x] + (((line[x - bpp] if x >= bpp else 0) + prev[x]) >> 1)) & 255
        elif f == 4:
            for x in range(stride):
                a, b, c = (line[x - bpp] if x >= bpp else 0), prev[x], (prev[x - bpp] if x >= bpp else 0)
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out[y * stride:(y + 1) * stride] = line
        prev = line
    return w, h, bytes(out)


def is_blank(path):
    """True when the picture is one flat colour (nothing was drawn)."""
    w, h, px = read_png(path)
    if px is None:
        return False
    bpp = len(px) // (w * h)
    seen = set()
    for k in range(0, w * h, max(1, (w * h) // 4000)):
        seen.add(px[k * bpp:k * bpp + 3])
        if len(seen) > 1:
            return False
    return True


def is_error_page(path):
    """True when the page drew its red 'level does not exist' screen (see the template harness)."""
    w, h, px = read_png(path)
    if px is None:
        return False
    bpp = len(px) // (w * h)
    step = max(1, (w * h) // 4000)
    picks = [px[k * bpp:k * bpp + 3] for k in range(0, w * h, step)]
    return sum(1 for c in picks if c == bytes((176, 0, 32))) > 0.7 * len(picks)


def differ(a, b):
    """Share of pixels that differ between two pictures, 0.0 to 1.0."""
    wa, ha, pa = read_png(a)
    wb, hb, pb = read_png(b)
    if (wa, ha) != (wb, hb) or pa is None or pb is None:
        return 1.0
    if pa == pb:
        return 0.0
    bpp = len(pa) // (wa * ha)
    return sum(1 for k in range(0, len(pa), bpp) if pa[k:k + bpp] != pb[k:k + bpp]) / (wa * ha)


# ---------------------------------------------------------------- server
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()


def serve(folder):
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=folder))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f'http://127.0.0.1:{srv.server_address[1]}'


# ---------------------------------------------------------------- heat
def cool_down(rest):
    """Wait so that pictures are at least `rest` seconds apart, and wait while the computer is hot."""
    stamp = os.path.join(tempfile.gettempdir(), 'any-idea-last-shot')
    if rest > 0 and os.path.exists(stamp):
        gap = rest - (time.time() - os.path.getmtime(stamp))
        if gap > 0:
            print(f'resting {gap:.0f} s so the computer stays cool')
            time.sleep(gap)
    cmd = os.environ.get('ANY_IDEA_HEAT_CMD')
    for _ in range(10):
        state = 'nominal'
        try:
            if cmd:
                state = (subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=20).stdout.split() or ['nominal'])[0].lower()
            elif sys.platform == 'darwin':
                out = subprocess.run(['pmset', '-g', 'therm'], capture_output=True, text=True, timeout=20).stdout
                limit = [int(l.split('=')[1]) for l in out.splitlines() if 'CPU_Speed_Limit' in l and '=' in l]
                state = 'hot' if limit and limit[0] < 100 else 'nominal'
        except Exception:
            state = 'nominal'
        if state in ('nominal', 'ok'):
            return
        if state in ('serious', 'critical'):
            sys.exit('STOPPED: the computer is too hot (' + state + '). Let it cool, then run this again.')
        print('the computer is warm (' + state + '), waiting 60 s')
        time.sleep(60)
    sys.exit('STOPPED: the computer stayed warm for 10 minutes.')


def touch_stamp():
    open(os.path.join(tempfile.gettempdir(), 'any-idea-last-shot'), 'w').close()


# ---------------------------------------------------------------- shooting
def snap(browser, url, out, w, h, wait_ms, software=False):
    profile = tempfile.mkdtemp(prefix='any-idea-')
    shell = 'headless-shell' in os.path.basename(browser)
    gpu = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] if software else \
          (['--use-angle=metal', '--enable-gpu'] if sys.platform == 'darwin' else ['--enable-gpu'])
    cmd = [browser, '--headless' if shell else '--headless=new', '--hide-scrollbars', '--mute-audio', '--no-first-run',
           '--no-default-browser-check', '--disable-extensions', '--force-device-scale-factor=1',
           f'--user-data-dir={profile}', f'--window-size={w},{h}', f'--screenshot={out}',
           f'--virtual-time-budget={wait_ms}', *gpu, url]
    try:
        if os.path.exists(out):
            os.remove(out)
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    except subprocess.TimeoutExpired:
        print('the browser took more than 3 minutes for one picture')
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    return os.path.exists(out)


def shoot(browser, base, out, w, h, wait_ms, page=''):
    """One picture, with a second try on the software renderer if the first is missing or blank."""
    url = base + '/' + page
    ok = snap(browser, url, out, w, h, wait_ms)
    if not ok or is_blank(out):
        ok = snap(browser, url, out, w, h, wait_ms, software=True)
    return ok


def parse_spec(text):
    """'2.5:0,2.5:1' -> [(2.5, 0), (2.5, 1)]"""
    jobs = []
    for part in text.split(','):
        t, _, level = part.strip().partition(':')
        try:
            jobs.append((float(t), int(level or 0)))
        except ValueError:
            sys.exit(f'Could not read "{part.strip()}". Write it as TIME:LEVEL, for example 2.5:3')
    return jobs


def num(t):
    return ('%g' % t).replace('.', '_')


def sheet_html(cells, w, credit=True):
    """cells: list of (label, file name). One row, or rows of six for long strips."""
    cols = min(len(cells), 6)
    boxes = ''.join(f'<figure><figcaption>{html.escape(label)}</figcaption><img src="{html.escape(name)}" width="{w}"></figure>'
                    for label, name in cells)
    foot = f'<p>{html.escape(CREDIT)}</p>' if credit else ''
    return ('<!doctype html><meta charset="utf-8"><style>body{margin:0;padding:14px;background:#111;font:600 15px system-ui,sans-serif;color:#fff}'
            f'.g{{display:grid;grid-template-columns:repeat({cols},{w}px);gap:12px}}figure{{margin:0}}'
            'figcaption{background:#fff;color:#111;border-radius:999px;padding:5px 12px;display:inline-block;margin-bottom:8px}'
            'img{display:block;border-radius:10px}p{margin:10px 2px 0;font:400 12px system-ui,sans-serif;color:#9aa0a6}</style>'
            f'<div class="g">{boxes}</div>{foot}')


def sheet_size(count, w, h, credit=True):
    cols = min(count, 6)
    rows = -(-count // cols)
    return 28 + cols * w + (cols - 1) * 12, 28 + rows * (h + 40) + (rows - 1) * 12 + (26 if credit else 0)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Take still pictures of a level page.')
    ap.add_argument('project', nargs='?', help='folder that holds index.html')
    ap.add_argument('spec', nargs='?', help='stills as TIME:LEVEL, comma separated')
    ap.add_argument('--pair', metavar='T:LEVEL', help='before and after sheet for LEVEL at time T')
    ap.add_argument('--same', metavar='T:LEVEL', help='shoot twice and compare')
    ap.add_argument('--strip', metavar='T', type=float, help='every level at time T in one picture')
    ap.add_argument('--levels', type=int, help='highest level number, for --strip')
    ap.add_argument('--label', default='', help='name of the new word, for --pair')
    ap.add_argument('--size', default='540x960', help='picture size, WIDTHxHEIGHT (default 540x960)')
    ap.add_argument('--out', default='shots', help='folder for pictures, inside the project (default shots)')
    ap.add_argument('--wait', type=int, default=8000, help='how long the page may take to draw, in ms (default 8000)')
    ap.add_argument('--rest', type=float, default=float(os.environ.get('ANY_IDEA_REST', 0)), help='seconds to rest between runs')
    ap.add_argument('--no-credit', action='store_true', help='leave the small credit line off sheets')
    ap.add_argument('--serve', action='store_true', help='serve the project and print the address')
    ap.add_argument('--find-browser', action='store_true')
    a = ap.parse_args(argv)

    browser = find_browser()
    if a.find_browser:
        print(browser or 'NO BROWSER FOUND. Install Chrome, or set ANY_IDEA_BROWSER to a Chrome-family browser.')
        return 0 if browser else 3
    if not a.project or not os.path.isfile(os.path.join(a.project, 'index.html')):
        ap.error('give the folder that holds index.html')
    project = os.path.abspath(a.project)
    srv, base = serve(project)
    if a.serve:
        print(f'Open {base}/ in your browser. Add ?level=0 to see the plain version. Press Ctrl+C to stop.')
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            return 0
    if not browser:
        print('NO BROWSER FOUND. Install Chrome, or set ANY_IDEA_BROWSER. The page itself still works: open it by hand.')
        return 3
    try:
        w, h = (int(x) for x in a.size.lower().split('x'))
    except ValueError:
        ap.error('--size looks like 540x960')
    out = os.path.join(project, a.out)
    os.makedirs(out, exist_ok=True)
    cool_down(a.rest)
    code, credit = 0, not a.no_credit

    def still(t, level, name=None):
        nonlocal code
        name = name or f'L{level:02d}-t{num(t)}.png'
        path = os.path.join(out, name)
        if not shoot(browser, base, path, w, h, a.wait, f'index.html?level={level}&t={t:g}'):
            print(f'FAILED: no picture for level {level} at {t:g} s')
            code = 2
            return None
        if is_blank(path):
            print(f'BLANK: {path} is one flat colour. Nothing was drawn. Open the page and check for errors.')
            code = 2
        elif is_error_page(path):
            print(f'WRONG LEVEL: the page says level {level} does not exist. Check the LEVELS list in the page.')
            os.remove(path)
            code = 2
            return None
        else:
            print(f'saved {path} ({w}x{h})')
        return name

    def sheet(cells, name, cell_w, cell_h):
        nonlocal code
        page = name.replace('.png', '.html')
        with open(os.path.join(out, page), 'w') as f:
            f.write(sheet_html(cells, cell_w, credit))
        sw, sh = sheet_size(len(cells), cell_w, cell_h, credit)
        path = os.path.join(out, name)
        if shoot(browser, base, path, sw, sh, 3000, f'{a.out}/{page}'):
            print(f'saved {path} ({sw}x{sh})')
        else:
            print('FAILED: could not make the sheet ' + name)
            code = 2

    if a.same:
        (t, level), = parse_spec(a.same)
        one, two = still(t, level, f'same-a-L{level:02d}.png'), still(t, level, f'same-b-L{level:02d}.png')
        if one and two:
            share = differ(os.path.join(out, one), os.path.join(out, two))
            if share == 0:
                print('SAME: the two pictures match exactly.')
            else:
                print(f'DIFFERENT: {share:.2%} of the pixels changed between two runs. Something in the scene is random or uses the clock.')
                code = 1
    elif a.pair:
        (t, level), = parse_spec(a.pair)
        if level < 1:
            ap.error('--pair needs level 1 or higher')
        before, after = still(t, level - 1), still(t, level)
        if before and after:
            if differ(os.path.join(out, before), os.path.join(out, after)) < 0.002:
                print('NO VISIBLE CHANGE: before and after are almost the same picture. Make the level stronger or pick a better moment.')
                code = code or 1
            sheet([('Before', before), ('After' + (': ' + a.label if a.label else ''), after)], f'pair-L{level - 1:02d}-L{level:02d}.png', w, h)
    elif a.strip is not None:
        if a.levels is None:
            ap.error('--strip needs --levels N (the highest level number)')
        cw = 216
        ch = round(h * cw / w)
        names = [(f'Level {n}', still(a.strip, n)) for n in range(a.levels + 1)]
        if all(n for _, n in names):
            for (_, one), (label, two) in zip(names, names[1:]):
                if differ(os.path.join(out, one), os.path.join(out, two)) == 0:
                    print(f'NO CHANGE: {label} is the same picture as the level before it. Does that level exist, and does it show at this moment?')
                    code = code or 1
            sheet(names, f'strip-t{num(a.strip)}.png', cw, ch)
    elif a.spec:
        for t, level in parse_spec(a.spec):
            still(t, level)
    else:
        ap.error('say what to shoot: a TIME:LEVEL list, --pair, --same or --strip')
    touch_stamp()
    srv.shutdown()
    return code


if __name__ == '__main__':
    sys.exit(main())
