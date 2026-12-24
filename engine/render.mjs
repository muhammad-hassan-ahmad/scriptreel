// Renders a film page frame-by-frame with headless Chrome over CDP. No npm dependencies (Node >= 22 built-in WebSocket).
// usage: node render.mjs <projectDir> <outDir> [fps=30] [workers=4] [from] [to] [comma,separated,times]
// env: FILM=film.html (page inside projectDir), THEME=light|dark (passed as ?theme=), CHROME=/path/to/chrome
// The page must define window.render(t) (pure function of time; may return a promise) and window.DURATION; set window.W3D_READY=false until async setup is done.
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync, mkdtempSync, readFileSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import http from 'node:http';
import path from 'node:path';

const [projArg, outDir, fpsArg = '30', workersArg = '4', fromArg, toArg, onlyArg] = process.argv.slice(2);
if (!projArg || !outDir) { console.error('usage: node render.mjs <projectDir> <outDir> [fps] [workers] [from] [to] [times]'); process.exit(2); }
const ROOT = path.resolve(projArg), FPS = +fpsArg, WORKERS = +workersArg;
mkdirSync(outDir, { recursive: true });
const sizeM = existsSync(path.join(ROOT, 'timeline.js')) && readFileSync(path.join(ROOT, 'timeline.js'), 'utf8').match(/"size":\s*\[\s*(\d+),\s*(\d+)\s*\]/);
const [VW, VH] = sizeM ? [+sizeM[1], +sizeM[2]] : [1920, 1080];

const PF = process.env.ProgramFiles || 'C:\\Program Files', PF86 = process.env['ProgramFiles(x86)'] || 'C:\\Program Files (x86)', LAD = process.env.LOCALAPPDATA || '';
const CHROME = process.env.CHROME || [
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/Applications/Chromium.app/Contents/MacOS/Chromium',
  '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser',
  path.join(PF, 'Google/Chrome/Application/chrome.exe'), path.join(PF86, 'Google/Chrome/Application/chrome.exe'), path.join(LAD, 'Google/Chrome/Application/chrome.exe'),
  path.join(PF86, 'Microsoft/Edge/Application/msedge.exe'), path.join(PF, 'Microsoft/Edge/Application/msedge.exe')].find(existsSync);
if (!CHROME) { console.error('Chrome, Chromium or Edge not found; set CHROME=<path to the browser executable>'); process.exit(2); }
const port = 9300 + Math.floor(Math.random() * 500);
const profile = mkdtempSync(path.join(process.env.TMPDIR || tmpdir(), 'reel-chrome-'));
const chrome = spawn(CHROME, [
  '--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`,
  '--hide-scrollbars', '--force-device-scale-factor=1', '--no-first-run', '--no-default-browser-check',
  '--disable-gpu-vsync', '--enable-gpu', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader',
  ...(process.platform === 'darwin' ? ['--use-angle=metal'] : []),
  `--window-size=${VW},${VH}`, 'about:blank'], { stdio: 'ignore' });
process.on('exit', () => { try { chrome.kill(); } catch {} });

const sleep = ms => new Promise(r => setTimeout(r, ms));
async function json(p, method = 'GET') {
  for (let i = 0; i < 80; i++) { try { const r = await fetch(`http://127.0.0.1:${port}${p}`, { method }); return await r.json(); } catch { await sleep(250); } }
  throw new Error('chrome did not start');
}

// serve the project over loopback HTTP: ES modules (three.js) do not load from file://
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.wav': 'audio/wav' };
const srv = http.createServer((req, res) => {
  const p = path.normalize(path.join(ROOT, decodeURIComponent(new URL(req.url, 'http://x').pathname)));
  if (!p.startsWith(ROOT) || !existsSync(p)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'content-type': MIME[path.extname(p)] || 'application/octet-stream' }); res.end(readFileSync(p));
});
await new Promise(r => srv.listen(0, '127.0.0.1', r));

class Page {
  constructor(ws) { this.ws = ws; this.id = 0; this.pending = new Map(); this.errors = [];
    ws.onmessage = ev => { const m = JSON.parse(ev.data);
      if (m.method === 'Runtime.exceptionThrown') this.errors.push(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text);
      if (m.id && this.pending.has(m.id)) { const { res, rej } = this.pending.get(m.id); this.pending.delete(m.id); m.error ? rej(new Error(JSON.stringify(m.error))) : res(m.result); } }; }
  static async open(url) {
    const t = await json('/json/new?about:blank', 'PUT');
    const ws = new WebSocket(t.webSocketDebuggerUrl);
    await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
    const p = new Page(ws);
    await p.send('Page.enable'); await p.send('Runtime.enable');
    await p.send('Emulation.setDeviceMetricsOverride', { width: VW, height: VH, deviceScaleFactor: 1, mobile: false });
    await p.send('Page.navigate', { url });
    for (let i = 0; i < 150; i++) {
      const r = await p.send('Runtime.evaluate', { expression: 'document.readyState==="complete" && typeof window.render==="function" && window.W3D_READY!==false && document.fonts.status==="loaded"', returnByValue: true });
      if (r.result.value) return p; await sleep(100);
    }
    throw new Error('page never became ready' + (p.errors.length ? ': ' + p.errors.join(' | ') : ''));
  }
  send(method, params = {}) { const id = ++this.id; this.ws.send(JSON.stringify({ id, method, params })); return new Promise((res, rej) => this.pending.set(id, { res, rej })); }
  async frame(t, file) {
    const r = await this.send('Runtime.evaluate', { expression: `render(${t})`, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(`render(${t}) threw: ${r.exceptionDetails.exception?.description || r.exceptionDetails.text}`);
    for (let a = 0; a < 3; a++) {
      try {
        const s = await Promise.race([this.send('Page.captureScreenshot', { format: 'jpeg', quality: 93, fromSurface: true, captureBeyondViewport: false }),
          sleep(15000).then(() => { throw new Error('timeout'); })]);
        writeFileSync(file, Buffer.from(s.data, 'base64')); return;
      } catch (e) { if (a === 2) throw e; }
    }
  }
}

await json('/json/version');
const url = `http://127.0.0.1:${srv.address().port}/${process.env.FILM || 'film.html'}${process.env.THEME ? '?theme=' + process.env.THEME : ''}`;
const first = await Page.open(url);
const DURATION = (await first.send('Runtime.evaluate', { expression: 'window.DURATION', returnByValue: true })).result.value;
let frames;
if (onlyArg) frames = onlyArg.split(',').map(s => ({ t: +s, name: `t_${(+s).toFixed(2)}.jpg` }));
else {
  const from = fromArg ? +fromArg : 0, to = toArg ? +toArg : DURATION;
  const n0 = Math.round(from * FPS), n1 = Math.round(to * FPS);
  frames = []; for (let n = n0; n < n1; n++) frames.push({ t: n / FPS, name: `f_${String(n).padStart(5, '0')}.jpg` });
}
const pages = [first]; for (let i = 1; i < Math.min(WORKERS, frames.length); i++) pages.push(await Page.open(url));
let next = 0, done = 0; const t0 = Date.now();
await Promise.all(pages.map(async p => {
  while (next < frames.length) { const f = frames[next++]; await p.frame(f.t, path.join(outDir, f.name)); done++;
    if (done % 300 === 0) console.log(`${done}/${frames.length} frames, ${((Date.now() - t0) / 1000).toFixed(0)}s`); }
}));
const errs = pages.flatMap(p => p.errors);
if (errs.length) console.warn('page errors:', [...new Set(errs)].slice(0, 5).join(' | '));
console.log(`rendered ${frames.length} frames in ${((Date.now() - t0) / 1000).toFixed(1)}s, duration ${DURATION}s`);
srv.close(); chrome.kill(); process.exit(0);
