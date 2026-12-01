// Renders p5.brush layers listed in <project>/scene.json in headless Chrome via a parallel tab pool
// and writes <project>/public/brush/<id>_<seed>.png (plus _bg0.png when layer.dual is true).
// usage: node render_brush.mjs <engineDir> <projectDir> [layerId ...]
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';

const [engineDir, projectDir, ...only] = process.argv.slice(2);
const require = createRequire(path.join(engineDir, 'package.json'));
const puppeteer = require('puppeteer-core');

function findChrome() {
  if (process.env.CHROME_PATH && fs.existsSync(process.env.CHROME_PATH)) return process.env.CHROME_PATH;
  const root = path.join(engineDir, 'node_modules/.remotion/chrome-headless-shell');
  const stack = [root];
  while (stack.length) {
    const d = stack.pop();
    if (!fs.existsSync(d)) continue;
    for (const f of fs.readdirSync(d, { withFileTypes: true })) {
      const p = path.join(d, f.name);
      if (f.isDirectory()) stack.push(p);
      else if (/^chrome-headless-shell(\.exe)?$/.test(f.name)) return p;
    }
  }
  throw new Error('No headless Chrome found. Run: python3 scripts/vox.py setup');
}

const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
const server = http.createServer((req, res) => {
  const url = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  const [, mount, ...rest] = url.split('/');
  const base = mount === 'engine' ? engineDir : mount === 'project' ? projectDir : null;
  const p = base && path.join(base, ...rest);
  if (!p || !p.startsWith(base) || !fs.existsSync(p)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': types[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
}).listen(0);
const port = server.address().port;

const { layers } = JSON.parse(fs.readFileSync(path.join(projectDir, 'scene.json')));
const targetLayers = layers.filter((l) => !only.length || only.includes(l.id));
const out = path.join(projectDir, 'public/brush');
fs.mkdirSync(out, { recursive: true });

const jobs = [];
for (const l of targetLayers) {
  const bgs = l.dual ? [255, 0] : [255];
  for (const seed of [1, 2, 3]) {
    for (const bg of bgs) jobs.push({ l, seed, bg });
  }
}

if (jobs.length) {
  const browser = await puppeteer.launch({
    executablePath: findChrome(), headless: 'shell',
    args: ['--no-first-run', '--use-mock-keychain', '--enable-unsafe-swiftshader'],
  });
  const poolSize = Math.max(1, Math.min(6, os.cpus().length, jobs.length));
  let idx = 0;
  const donePerLayer = new Map();

  const worker = async () => {
    const page = await browser.newPage();
    page.on('pageerror', (e) => console.error('pageerror', e.message));
    while (idx < jobs.length) {
      const { l, seed, bg } = jobs[idx++];
      const qs = `layer=${encodeURIComponent(l.id)}&seed=${seed}${bg === 0 ? '&bg=0' : ''}`;
      await page.goto(`http://localhost:${port}/engine/brush/render.html?${qs}`);
      await page.waitForFunction('window.__done === true', { timeout: 180000 });
      const data = await page.evaluate(() => document.querySelector('canvas').toDataURL('image/png'));
      const suffix = bg === 0 ? `_bg0` : '';
      fs.writeFileSync(path.join(out, `${l.id}_${seed}${suffix}.png`), Buffer.from(data.split(',')[1], 'base64'));
      const n = (donePerLayer.get(l.id) || 0) + 1;
      donePerLayer.set(l.id, n);
      if (n === (l.dual ? 6 : 3)) console.log('rendered', l.id);
    }
    await page.close();
  };

  await Promise.all(Array.from({ length: poolSize }, worker));
  await browser.close();
}
server.close();
