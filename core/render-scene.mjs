// One HTML page -> one MP4 (silent; assemble.sh adds the sound), or stills with --stills 0.5,2
// node core/render-scene.mjs --html out/001.html --duration 2 --out out/001.mp4 [--size 1920x1080] [--fps 30]
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { chromium } from 'playwright';

export async function openScene(browser, html, width, height) {
  const page = await browser.newPage({ viewport: { width, height } });
  const pageErrors = [];
  page.on('pageerror', (e) => pageErrors.push(String(e)));
  await page.goto(pathToFileURL(path.resolve(html)).href);
  await page.evaluate(() => window.__scene.ready);
  return { page, seek: (t) => page.evaluate((x) => window.__scene.seek(x), t), errors: async () => [...pageErrors, ...(await page.evaluate(() => window.__scene.errors))] };
}

export async function renderScene({ browser, html, duration, out, width = 1920, height = 1080, fps = 30 }) {
  const scene = await openScene(browser, html, width, height);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', fps, '-i', '-',
    '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'fast', '-crf', '23', '-threads', '2',
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-video_track_timescale', '30000', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = once(ff, 'close');
  const frames = Math.round(duration * fps);
  for (let i = 0; i < frames; i++) {
    await scene.seek(i / fps);
    if (!ff.stdin.write(await scene.page.screenshot({ type: 'jpeg', quality: 94 }))) await once(ff.stdin, 'drain');
  }
  ff.stdin.end();
  const [code] = await done;
  const errors = await scene.errors();
  await scene.page.close();
  if (code) throw new Error(`ffmpeg failed for ${out}`);
  return errors;
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const s = { type: 'string' };
  const { values: a } = parseArgs({ options: { html: s, duration: s, out: s, size: { type: 'string', default: '1920x1080' }, fps: { type: 'string', default: '30' } } });
  const [width, height] = a.size.split('x').map(Number);
  const browser = await chromium.launch();
  const errors = await renderScene({ browser, html: a.html, duration: +a.duration, out: a.out, width, height, fps: +a.fps });
  await browser.close();
  if (errors.length) { console.error('page errors:\n' + errors.join('\n')); process.exit(1); }
  console.log('rendered', a.out);
}
