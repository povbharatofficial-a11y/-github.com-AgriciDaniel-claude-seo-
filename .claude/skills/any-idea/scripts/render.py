#!/usr/bin/env python3
"""Render a level page to a video file. Python 3 standard library, plus ffmpeg to join the frames.

  render.py PROJECT --seconds 8                       1080x1920, 30 frames a second, PROJECT/video.mp4
  render.py PROJECT --seconds 8 --chunk 60 --rest 60  fanless laptop: 60 frames, rest a minute, repeat
  render.py PROJECT --seconds 8 --level 3             the video of one level
  render.py PROJECT --seconds 2 --size 540x960 --fps 15   a quick small preview

The page draws each frame for an exact time and hands it to this script, so the video
is the same every time. Afterwards it saves a small sheet of frames from the finished
video in PROJECT/shots/video-sheet.png. Look at that sheet before you say the video is good.
"""
import argparse, functools, http.server, os, shutil, subprocess, sys, tempfile, threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shoot


def chunks(total, size):
    """[(0, 60), (60, 120), ...] covering 0..total."""
    size = size if size and size > 0 else total
    return [(a, min(a + size, total)) for a in range(0, total, size)]


def make_handler(folder, frames, done, problem):
    class Handler(shoot.Quiet):
        def do_POST(self):
            body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
            if self.path.startswith('/frame/'):
                with open(os.path.join(frames, '%06d.png' % int(self.path.rsplit('/', 1)[1])), 'wb') as f:
                    f.write(body)
            elif self.path == '/error':
                problem.append(body.decode('utf-8', 'replace'))
                done.set()
            elif self.path == '/done':
                done.set()
            self.send_response(204)
            self.end_headers()
    return functools.partial(Handler, directory=folder)


def run_chunk(browser, url, w, h, done, limit, frames=None, stall=90):
    profile = tempfile.mkdtemp(prefix='any-idea-')
    shell = 'headless-shell' in os.path.basename(browser)
    gpu = ['--use-angle=metal', '--enable-gpu'] if sys.platform == 'darwin' else ['--enable-gpu']
    proc = subprocess.Popen([browser, '--headless' if shell else '--headless=new', '--hide-scrollbars', '--mute-audio',
                             '--no-first-run', '--no-default-browser-check', '--disable-extensions',
                             '--force-device-scale-factor=1', f'--user-data-dir={profile}', f'--window-size={w},{h}',
                             '--remote-debugging-port=0', *gpu, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        waited, last, quiet = 0, -1, 0      # stop early when no new frame arrives for `stall` seconds
        while waited < limit:
            if done.wait(timeout=5):
                return True
            waited += 5
            count = len(os.listdir(frames)) if frames else -1
            quiet = 0 if count != last else quiet + 5
            last = count
            if frames and quiet >= stall:
                return False
        return False
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=20)
        except subprocess.TimeoutExpired:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Render a level page to a video file.')
    ap.add_argument('project', help='folder that holds index.html')
    ap.add_argument('--seconds', type=float, required=True, help='length of the video')
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--size', default='1080x1920', help='WIDTHxHEIGHT (default 1080x1920)')
    ap.add_argument('--level', type=int, help='render this level (default: the highest)')
    ap.add_argument('--chunk', type=int, default=0, help='frames per batch, with a rest between batches')
    ap.add_argument('--rest', type=float, default=float(os.environ.get('ANY_IDEA_REST', 0)), help='seconds to rest between batches')
    ap.add_argument('--out', default='video.mp4', help='file name inside the project (default video.mp4)')
    a = ap.parse_args(argv)

    project = os.path.abspath(a.project)
    if not os.path.isfile(os.path.join(project, 'index.html')):
        ap.error('give the folder that holds index.html')
    browser = shoot.find_browser()
    if not browser:
        print('NO BROWSER FOUND. Install Chrome, or set ANY_IDEA_BROWSER.')
        return 3
    if not shutil.which('ffmpeg'):
        print('ffmpeg is not installed, so the frames can not be joined into a video. Ask the user before installing it.')
        return 4
    try:
        w, h = (int(x) for x in a.size.lower().split('x'))
    except ValueError:
        ap.error('--size looks like 1080x1920')
    total = round(a.seconds * a.fps)
    frames, done, problem = tempfile.mkdtemp(prefix='any-idea-frames-'), threading.Event(), []
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), make_handler(project, frames, done, problem))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{srv.server_address[1]}/index.html?export={a.fps}' + (f'&level={a.level}' if a.level is not None else '')

    for start, end in chunks(total, a.chunk):
        shoot.cool_down(a.rest)
        done.clear()
        ok = run_chunk(browser, f'{base}&from={start}&to={end}', w, h, done, limit=60 + (end - start) * 20, frames=frames)
        shoot.touch_stamp()
        got = len(os.listdir(frames))
        if problem:
            print(f'WRONG LEVEL: the page says level {a.level} does not exist. Check the LEVELS list in the page.')
            shutil.rmtree(frames, ignore_errors=True)
            return 2
        if not ok or got < end:
            print(f'FAILED: got {got} of {total} frames (stopped in frames {start} to {end}). '
                  'Check that the page has the export part of the template harness. Frames kept in ' + frames)
            return 2
        print(f'frames {start} to {end} of {total} done')
    srv.shutdown()

    out = os.path.join(project, a.out)
    join = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(a.fps), '-i', os.path.join(frames, '%06d.png'),
                           '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out])
    if join.returncode or not os.path.exists(out):
        print('FAILED: ffmpeg could not join the frames. Frames kept in ' + frames)
        return 2
    shutil.rmtree(frames, ignore_errors=True)
    real = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0:s=x', out],
                          capture_output=True, text=True).stdout.strip() if shutil.which('ffprobe') else ''
    print(f'saved {out} ({real or a.size}, {a.fps} frames a second, {a.seconds:g} s)')
    if real and real != f'{w}x{h}':
        print(f'NOTE: you asked for {w}x{h} but the page drew {real}. The page sets its own size; change it there.')

    shots = os.path.join(project, 'shots')
    os.makedirs(shots, exist_ok=True)
    sheet = os.path.join(shots, 'video-sheet.png')
    every = max(a.seconds / 6, 1 / a.fps)
    made = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', out, '-vf', f'fps=1/{every:.4f},scale=240:-2,tile=6x1',
                           '-frames:v', '1', sheet])
    if made.returncode == 0 and os.path.exists(sheet):
        print(f'saved {sheet} (six moments from the finished video, look at it)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
