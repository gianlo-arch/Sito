// node esporta.mjs cartella [--indici 0-7763] [--t 1,9.6,30] [--fps 30] [--da 0] [--a 258.8] [--size 1080x1350]
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url';
const { chromium } = createRequire(import.meta.url)('playwright');
const qui = path.dirname(fileURLToPath(import.meta.url)), out = process.argv[2], arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
fs.mkdirSync(out, { recursive: true });
const tipi = { '.html': 'text/html', '.js': 'text/javascript', '.m4a': 'audio/mp4' };
const srv = http.createServer((q, r) => { const f = path.join(qui, path.normalize(new URL(q.url, 'http://x').pathname)); fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': tipi[path.extname(f)] || 'text/plain' }); r.end(e ? '' : d); }); }).listen(0);
const size = arg('size', '1080x1350'), b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage();
p.on('console', m => m.type() === 'error' && console.log('ERR', m.text())); p.on('pageerror', e => console.log('ERR', e.message));
await p.goto(`http://localhost:${srv.address().port}/index.html?cattura=${size}&tela=${arg('tela', 1400)}`);
await p.waitForFunction('window.pronto||window.errore', null, { timeout: 60000 }); const err = await p.evaluate('window.errore'); if (err) { console.log('ERR', err); process.exit(1); }
const fps = +arg('fps', 12), lista = arg('indici') ? arg('indici').split(',').flatMap(r => { const [x, y] = r.split('-').map(Number); return Array.from({ length: (y ?? x) - x + 1 }, (_, i) => [x + i, (x + i) / fps]); }) : arg('t') ? arg('t').split(',').map((t, i) => [i, +t]) : Array.from({ length: Math.floor((+arg('a', 258.8) - +arg('da', 0)) * fps) }, (_, i) => [i + Math.round(+arg('da', 0) * fps), +arg('da', 0) + i / fps]);
const ogni = +arg('ogni', 1), fase = +arg('fase', 0); const t0 = Date.now(); let n = 0;
for (const [i, t] of lista) {
  if (i % ogni !== fase) continue;
  const f = path.join(out, `f_${String(i).padStart(5, '0')}.jpg`); if (fs.existsSync(f)) continue;
  const d = await p.evaluate(t => { window.disegna(t); return document.getElementById('c').toDataURL('image/jpeg', 0.95); }, t);
  fs.writeFileSync(f, Buffer.from(d.split(',')[1], 'base64')); n++;
}
console.log(`${n} fotogrammi, ${((Date.now() - t0) / 1000 / Math.max(1, n)).toFixed(2)} s l'uno`); await b.close(); srv.close();
