// Scene code (or template + props) -> one self-contained HTML page.
// node core/build-scene.mjs --code demo/hello.js --duration 2 --out out/001.html [--style styles/x] [--props p.json --template id] [--words w.json]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';

const here = path.dirname(fileURLToPath(import.meta.url));
const MIME = { '.jpg': 'image/jpeg', '.png': 'image/png', '.woff2': 'font/woff2' };
const js = (v) => JSON.stringify(v).replace(/</g, '\\u003c');

export function buildScene({ code, template, props, style, words = [], narration = '', duration, seed = 1, out }) {
  let css = '', engine = '', assets = {};
  if (style) {
    css = fs.readFileSync(path.join(style, 'engine.css'), 'utf8');
    engine = fs.readFileSync(path.join(style, 'engine.js'), 'utf8');
    const dir = path.join(style, 'assets');
    for (const f of fs.existsSync(dir) ? fs.readdirSync(dir) : []) {
      const ext = path.extname(f), file = path.join(dir, f);
      if (ext === '.json') assets[f] = JSON.parse(fs.readFileSync(file, 'utf8'));
      else if (MIME[ext]) assets[f] = `data:${MIME[ext]};base64,${fs.readFileSync(file, 'base64')}`;
    }
    css = css.replace(/asset\(([^)]+)\)/g, (_, f) => `url(${assets[f]})`);
  }
  const body = code ?? `S.render(${js(template)}, root, ${js(props)});`;
  const html = `<!doctype html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0}html,body{width:100%;height:100%;overflow:hidden;background:#07090f}#root{position:absolute;inset:0;overflow:hidden}
${css}</style></head><body><div id="root"></div>
<script>window.__CONFIG=${js({ duration, words, narration, seed })};window.__ASSETS=${js(assets)};</script>
<script>${fs.readFileSync(path.join(here, 'runtime.js'), 'utf8')}</script>
<script>${engine}</script>
<script>__scene.boot(function scene(V, S, root) {
${body}
});</script></body></html>`;
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, html);
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const s = { type: 'string' };
  const { values: a } = parseArgs({ options: { code: s, template: s, props: s, style: s, words: s, narration: s, duration: s, out: s } });
  const json = (f) => f && JSON.parse(fs.readFileSync(f, 'utf8'));
  buildScene({ ...a, code: a.code && fs.readFileSync(a.code, 'utf8'), props: json(a.props), words: json(a.words), duration: +a.duration });
  console.log('built', a.out);
}
