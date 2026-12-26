// Topic folder -> finished video. node pipeline.mjs <command> videos/<name> [scene]
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { chromium } from 'playwright';
import { buildScene } from './core/build-scene.mjs';
import { openScene, renderScene } from './core/render-scene.mjs';

const [cmd, dir, only] = process.argv.slice(2);
const HELP = `node pipeline.mjs <command> videos/<name> [scene]
  voice    speak every scene and time every word (local, free)
  build    script.json -> scenes/NNN.html
  check    open every scene, look for errors, write contact.png
  final    render changed scenes at 1080p30, join, mix sound -> final.mp4
  pack     captions.srt + youtube.json
  all      voice, build, check, final, pack
  regen    rebuild and re-render one scene, then join again`;
if (!cmd || !dir) { console.log(HELP); process.exit(cmd ? 1 : 0); }

const read = (f) => JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
const brief = read('brief.json'), script = read('script.json');
const FPS = 30, GAP = 0.32, TAIL = 1.2; // silence after each scene, and after the last one
const [W, H] = { '9:16': [1080, 1920], '16:9': [1920, 1080], '1:1': [1080, 1080] }[brief.aspect];
const f = (i, ext) => path.join(dir, 'scenes', String(i + 1).padStart(3, '0') + ext);
const py = process.env.PYTHON || (fs.existsSync('.venv/bin/python') ? '.venv/bin/python' : 'python3');
const probe = (file) => +execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file]);
const picked = script.scenes.map((s, i) => ({ ...s, i })).filter((s) => !only || s.i === only - 1);
const length = (i) => Math.round((probe(f(i, '.wav')) + (i === script.scenes.length - 1 ? TAIL : GAP)) * FPS) / FPS;

async function pool(items, n, fn) { const q = [...items]; await Promise.all(Array.from({ length: n }, async () => { while (q.length) await fn(q.shift()); })); }

const steps = {
  voice() { execFileSync(py, ['tools/voice.py', dir, ...(only ? ['--only', only] : [])], { stdio: 'inherit' }); },
  build() {
    for (const s of picked) buildScene({ template: s.template || 'map', props: s.props, code: s.code, style: path.join('styles', brief.style), words: read(`scenes/${path.basename(f(s.i, '.words.json'))}`), narration: s.narration, duration: length(s.i), seed: s.i + 1, out: f(s.i, '.html') });
    console.log('built', picked.length, 'scenes');
  },
  async check() {
    const browser = await chromium.launch(); let bad = 0; const shots = [];
    await pool(picked, 4, async (s) => {
      const d = length(s.i), scene = await openScene(browser, f(s.i, '.html'), W / 2, H / 2);
      for (const [k, p] of [0.02, 0.35, 0.68, 0.96].entries()) { await scene.seek(d * p); shots[s.i * 4 + k] = await scene.page.screenshot({ type: 'jpeg', quality: 80 }); }
      const errs = await scene.errors(); if (errs.length) { bad++; console.error(`scene ${s.i + 1}:\n  ${errs.join('\n  ')}`); }
      await scene.page.close();
    });
    const page = await browser.newPage({ viewport: { width: 1960, height: 800 } });
    const list = shots.map((b, k) => b && `<div><img src="data:image/jpeg;base64,${b.toString('base64')}"><b>${Math.floor(k / 4) + 1}</b></div>`).filter(Boolean);
    await page.setContent(`<style>body{margin:0;background:#111;display:grid;grid-template-columns:repeat(${W > H ? 4 : 8},1fr);gap:4px}div{position:relative}img{width:100%;display:block}b{position:absolute;left:4px;top:4px;background:#000;color:#fff;font:16px sans-serif;padding:2px 6px}</style>${list.join('')}`);
    await page.screenshot({ path: path.join(dir, 'contact.png'), fullPage: true });
    await browser.close();
    if (bad) throw new Error(`${bad} scene(s) have errors`);
    console.log('all scenes clean, see', path.join(dir, 'contact.png'));
  },
  async final() {
    const stale = script.scenes.map((_, i) => i).filter((i) => !fs.existsSync(f(i, '.mp4')) || fs.statSync(f(i, '.mp4')).mtimeMs < fs.statSync(f(i, '.html')).mtimeMs);
    const browser = await chromium.launch();
    await pool(stale, Math.min(4, os.availableParallelism()), async (i) => {
      const tmp = f(i, '.part.mp4'), errs = await renderScene({ browser, html: f(i, '.html'), duration: length(i), out: tmp, width: W, height: H, fps: FPS });
      if (errs.length) throw new Error(`scene ${i + 1}: ${errs.join('\n')}`);
      fs.renameSync(tmp, f(i, '.mp4')); console.log('rendered scene', i + 1);
    });
    await browser.close();
    const lens = script.scenes.map((_, i) => length(i));
    fs.writeFileSync(path.join(dir, 'scenes/list.txt'), lens.map((_, i) => `file '${path.basename(f(i, '.mp4'))}'`).join('\n'));
    execFileSync(py, ['tools/sound.py', dir, JSON.stringify(lens)], { stdio: 'inherit' });
    execFileSync('core/assemble.sh', [path.join(dir, 'scenes/list.txt'), path.join(dir, 'scenes/narration.wav'), path.join(dir, 'scenes/music.wav'), path.join(dir, 'final.mp4'), '0.5'], { stdio: 'inherit' });
    console.log('final.mp4', probe(path.join(dir, 'final.mp4')).toFixed(1) + 's');
  },
  pack() {
    const stamp = (t) => { const ms = Math.round(t * 1000), p = (n, l = 2) => String(n).padStart(l, '0'); return `${p(Math.floor(ms / 3600000))}:${p(Math.floor(ms / 60000) % 60)}:${p(Math.floor(ms / 1000) % 60)},${p(ms % 1000, 3)}`; };
    let at = 0; const cues = [], chapters = [];
    script.scenes.forEach((s, i) => {
      if (chapters.at(-1)?.title !== s.chapter) chapters.push({ title: s.chapter, at });
      let g = []; const flush = () => { if (g.length) cues.push({ a: at + g[0].start, b: at + g.at(-1).end, text: g.map((w) => w.word).join(' ') }); g = []; };
      for (const w of read(`scenes/${path.basename(f(i, '.words.json'))}`)) {
        if (g.length && ([...g, w].map((x) => x.word).join(' ').length > 42 || w.start - g.at(-1).end > 0.8)) flush();
        g.push(w); if (/[.?!]$/.test(w.word)) flush();
      }
      flush(); at += length(i);
    });
    fs.writeFileSync(path.join(dir, 'captions.srt'), cues.map((c, i) => `${i + 1}\n${stamp(c.a)} --> ${stamp(Math.min(c.b + 0.15, cues[i + 1]?.a ?? c.b + 0.15))}\n${c.text}\n`).join('\n'));
    const kept = chapters.filter((c, i) => (chapters[i + 1]?.at ?? at) - c.at >= 10), clean = (s) => s.replace(/[<>]/g, '');
    const mmss = (t) => `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
    const block = kept.length >= 3 && kept[0].at === 0 ? '\n\nChapters:\n' + kept.map((c) => `${mmss(c.at)} ${c.title}`).join('\n') : '';
    fs.writeFileSync(path.join(dir, 'youtube.json'), JSON.stringify({ title: clean(script.title).slice(0, 100), description: clean((script.description || script.scenes[0].narration) + block).slice(0, 5000), tags: script.tags || [] }, null, 2));
    console.log('captions.srt and youtube.json written');
  },
};
const plan = { all: ['voice', 'build', 'check', 'final', 'pack'], regen: ['build', 'final', 'pack'] }[cmd] || [cmd];
if (!steps[plan[0]]) { console.log(HELP); process.exit(1); }
for (const p of plan) await steps[p]();
