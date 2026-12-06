// v2 renderer.  GH-compatible:  node render.mjs OUTDIR A B [W] [SS]
// local extras:   node render.mjs --still OUT.png t   |  node render.mjs --sheet OUT.jpg t1,t2,...  [cols]
import { chromium } from 'playwright'; import http from 'http'; import fs from 'fs'; import path from 'path'; import { execSync } from 'child_process';
const argv = process.argv.slice(2); const FPS = 60;
const here = path.dirname(new URL(import.meta.url).pathname);
const root = process.env.WEB || (fs.existsSync(path.join(here, 'web2')) ? path.join(here, 'web2') : path.join(here, 'web'));
const MIME = { '.js': 'text/javascript', '.html': 'text/html', '.ttf': 'font/ttf' };
const srv = http.createServer((q, s) => { const u = decodeURIComponent(q.url.split('?')[0]); const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) { s.writeHead(404); return s.end(); } s.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'text/html' }); fs.createReadStream(p).pipe(s); }).listen(0);
await new Promise(r => srv.on('listening', r));
const br = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-sandbox'] });
const pg = await br.newPage({ viewport: { width: 1080, height: 1920 } });
const opts = { SUB: +(process.env.SUB || 5), NOLABEL: !!process.env.NOLABEL, CAM: process.env.CAM ? JSON.parse(process.env.CAM) : null, EXPR: process.env.EXPR || null, LOOK: process.env.LOOK ? JSON.parse(process.env.LOOK) : null };
await pg.addInitScript(o => { window.OPTS = o; }, opts);
pg.on('pageerror', e => console.log('ERR', e.message)); pg.on('console', m => console.log('PAGE', m.text()));
const tl = Date.now();
await pg.goto(`http://localhost:${srv.address().port}/index.html`); await pg.waitForFunction(() => window.ready || window.err, null, { timeout: 600000 });
const err = await pg.evaluate(() => window.err); if (err) { console.log('ERR', err); process.exit(1); }
console.log('loaded in', ((Date.now() - tl) / 1000).toFixed(1), 's');
const grab = async (f, q = 94, type = 'jpeg') => { const e = await pg.evaluate(f => { try { window.renderAt(f); } catch (e) { return 'E' + e.stack; } return ''; }, f); if (e) throw new Error(e); return await pg.screenshot(type === 'jpeg' ? { type, quality: q } : { type }); };
const t0 = Date.now(); let n = 0;
if (argv[0] === '--still') { fs.writeFileSync(argv[1], await grab(Math.round(+argv[2] * FPS), 95, argv[1].endsWith('.png') ? 'png' : 'jpeg')); n = 1; }
else if (argv[0] === '--sheet') {
  const ts = argv[2].split(',').map(Number); const cols = +(argv[3] || 5); const d = '/tmp/sh2_' + process.pid; fs.mkdirSync(d, { recursive: true });
  let i = 0; for (const t of ts) { fs.writeFileSync(`${d}/s${String(i++).padStart(3, '0')}.jpg`, await grab(Math.round(t * FPS), 88)); n++; }
  execSync(`ffmpeg -v error -y -pattern_type glob -i '${d}/s*.jpg' -vf "scale=270:-1,tile=${Math.min(cols, ts.length)}x${Math.ceil(ts.length / cols)}" -frames:v 1 ${argv[1]}`); execSync(`rm -rf ${d}`);
} else {
  const out = argv[0], a = +argv[1], b = +argv[2]; fs.mkdirSync(out, { recursive: true });
  for (let f = a; f <= b; f++) { const fn = path.join(out, `f${String(f).padStart(5, '0')}.jpg`); if (fs.existsSync(fn)) continue; fs.writeFileSync(fn, await grab(f, 94)); n++; if (n % 20 == 0) console.log('f', f, ((Date.now() - t0) / n / 1000).toFixed(2), 's/frame'); }
}
console.log(`done ${n} ${((Date.now() - t0) / Math.max(1, n) / 1000).toFixed(2)} s/frame`); await br.close(); srv.close();
