// ===== realistic moon (v10): baked cratered texture + terminator, impact crater, glowing fracture network,
// irregular Voronoi chunks, debris rocks + dust ring. All geometry in unit-disk coords (y down), radius r on screen.
import { TAU, clamp, lerp, hash, rng, glow, rg, EASE } from './core.js';

const N = 1536, RR = N / 2 - 2;
export const CRATER = [-0.06, 0.24]; // impact point (unit coords), = moon2 impact (520,720) on (540,640) r330
let TEX = null;
const sm = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
function vnoise(x, y, s) { const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  const h = (i, j) => hash(i * 157.3 + j * 311.7 + s * 71.1); return lerp(lerp(h(xi, yi), h(xi + 1, yi), u), lerp(h(xi, yi + 1), h(xi + 1, yi + 1), u), v); }
function fbm(x, y, s, o = 4) { let a = 0, w = 0.5, f = 1; for (let i = 0; i < o; i++) { a += w * vnoise(x * f, y * f, s + i * 13); f *= 2.03; w *= 0.5; } return a; }
function makeTex() {
  const Hh = new Float32Array(N * N), Al = new Float32Array(N * N);
  // albedo: highlands + maria (dark, smooth) + fine mottling
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const x = (i - N / 2) / RR, y = (j - N / 2) / RR; const k = j * N + i;
    const m = sm(0.5, 0.62, fbm(x * 1.6 + 3, y * 1.6 + 1, 5, 4)); const mot = fbm(x * 9, y * 9, 9, 4);
    Al[k] = (0.8 - 0.3 * m) * (0.9 + 0.2 * mot); Hh[k] = (fbm(x * 14, y * 14, 21, 3) - 0.5) * 3 * (1 - 0.6 * m); }
  // craters (power law sizes): bowl + raised rim, darker floor on big ones, bright ejecta/rays on a few young ones
  const R = rng(9137);
  for (let c = 0; c < 420; c++) { const a = R() * TAU, d = Math.sqrt(R()) * 1.02, cx = N / 2 + Math.cos(a) * d * RR, cy = N / 2 + Math.sin(a) * d * RR;
    const rr = RR * (0.008 + 0.13 * Math.pow(R(), 7)), dep = rr * 0.22, rim = rr * 0.09, young = rr > RR * 0.035 && R() < 0.25;
    const ext = rr * (young ? 3.2 : 1.5), x0 = Math.max(0, cx - ext | 0), x1 = Math.min(N - 1, cx + ext | 0), y0 = Math.max(0, cy - ext | 0), y1 = Math.min(N - 1, cy + ext | 0); const rs = R() * 100;
    for (let j = y0; j <= y1; j++) for (let i = x0; i <= x1; i++) { const dx = i - cx, dy = j - cy, q = Math.hypot(dx, dy) / rr; const k = j * N + i;
      if (q < 1) Hh[k] += dep * (q * q - 1); Hh[k] += rim * Math.exp(-Math.pow((q - 1) / 0.2, 2));
      if (q < 0.85 && rr > RR * 0.05) Al[k] *= 0.93;
      if (young && q > 0.9 && q < 3.2) { const an = Math.atan2(dy, dx), ray = Math.pow(Math.max(0, Math.sin(an * 9 + rs) * Math.sin(an * 4 - rs)), 6); Al[k] += 0.16 * ray * Math.exp(-(q - 1) * 0.9) + 0.06 * Math.exp(-(q - 1) * 2.5); } } }
  const cv = document.createElement('canvas'); cv.width = N; cv.height = N; const g = cv.getContext('2d'); const im = g.createImageData(N, N), D = im.data;
  const L = [-0.62, -0.4, 0.67], ln = Math.hypot(...L); L[0] /= ln; L[1] /= ln; L[2] /= ln;
  for (let j = 1; j < N - 1; j++) for (let i = 1; i < N - 1; i++) { const x = (i - N / 2) / RR, y = (j - N / 2) / RR, r2 = x * x + y * y; if (r2 > 1.0) continue; const k = j * N + i;
    const z = Math.sqrt(Math.max(0, 1 - r2)); const gx = (Hh[k + 1] - Hh[k - 1]) * 0.5, gy = (Hh[k + N] - Hh[k - N]) * 0.5;
    let nx = x - gx * 0.9, ny = y - gy * 0.9, nz = z; const nl = Math.hypot(nx, ny, nz); nx /= nl; ny /= nl; nz /= nl;
    const lam = nx * L[0] + ny * L[1] + nz * L[2], big = x * L[0] + y * L[1] + z * L[2];
    const term = sm(-0.12, 0.22, big), sh = Math.pow(clamp(lam, 0, 1), 0.6) * term, al = clamp(Al[k], 0, 1.1);
    let b = al * (0.06 + 1.0 * sh) * (0.86 + 0.14 * z); const es = (1 - term) * 0.05 * al;
    const edge = clamp((1 - Math.sqrt(r2)) * RR * 1.2, 0, 1);
    D[k * 4] = clamp(b * 240 + es * 120, 0, 255); D[k * 4 + 1] = clamp(b * 236 + es * 140, 0, 255); D[k * 4 + 2] = clamp(b * 226 + es * 200, 0, 255); D[k * 4 + 3] = 255 * edge; }
  g.putImageData(im, 0, 0); return cv;
}
// ---------- fracture geometry (Voronoi cells clipped to the disk, jagged shared edges) ----------
let CELLS = null, EDGES = null, ROCKS = null;
function clipHalf(poly, si, sj) { const m = [(si[0] + sj[0]) / 2, (si[1] + sj[1]) / 2], n = [sj[0] - si[0], sj[1] - si[1]]; const f = p => (p[0] - m[0]) * n[0] + (p[1] - m[1]) * n[1]; const out = [];
  for (let i = 0; i < poly.length; i++) { const a = poly[i], b = poly[(i + 1) % poly.length], fa = f(a), fb = f(b); if (fa <= 0) out.push(a); if (fa * fb < 0) { const u = fa / (fa - fb); out.push([a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, 1]); } } return out; }
const ekey = (a, b) => { const A = `${a[0].toFixed(4)},${a[1].toFixed(4)}`, B = `${b[0].toFixed(4)},${b[1].toFixed(4)}`; return A < B ? [A + '|' + B, false] : [B + '|' + A, true]; };
function jag(a, b, seed) { let pts = [a, b]; let amp = Math.hypot(b[0] - a[0], b[1] - a[1]) * 0.16; let s = seed;
  for (let lv = 0; lv < 4; lv++) { const o = [pts[0]]; for (let i = 0; i < pts.length - 1; i++) { const p = pts[i], q = pts[i + 1], dx = q[0] - p[0], dy = q[1] - p[1], L = Math.hypot(dx, dy) || 1; const d = (hash(s += 1.7) - 0.5) * 2 * amp;
      o.push([(p[0] + q[0]) / 2 - dy / L * d, (p[1] + q[1]) / 2 + dx / L * d]); o.push(q); } pts = o; amp *= 0.5; } return pts; }
function build() {
  const R = rng(4411); const seeds = [];
  for (let i = 0; i < 5; i++) { const a = R() * TAU, d = 0.08 + R() * 0.3; seeds.push([CRATER[0] + Math.cos(a) * d, CRATER[1] + Math.sin(a) * d * 0.9]); }
  for (let i = 0; i < 6; i++) { const a = i / 6 * TAU + R() * 0.6 + 0.3, d = 0.72 + R() * 0.2; seeds.push([Math.cos(a) * d, Math.sin(a) * d]); }
  const circ = []; for (let i = 0; i < 160; i++) { const a = i / 160 * TAU; circ.push([Math.cos(a), Math.sin(a), 0]); }
  const EM = new Map();
  CELLS = seeds.map((s, i) => { let p = circ.slice(); seeds.forEach((s2, j) => { if (j !== i) p = clipHalf(p, s, s2); });
    // replace internal edges (both endpoints off the rim) by shared jagged polylines
    const out = []; for (let k = 0; k < p.length; k++) { const a = p[k], b = p[(k + 1) % p.length]; const ma = Math.hypot((a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
      if (ma < 0.985 && Math.hypot(b[0] - a[0], b[1] - a[1]) > 1e-3) { const [key, rev] = ekey(a, b); let e = EM.get(key); if (!e) { const A = rev ? b : a, B = rev ? a : b; e = { pts: jag(A, B, key.length * 3.1 + A[0] * 91 + B[1] * 37) }; EM.set(key, e); }
        const pts = rev ? e.pts.slice().reverse() : e.pts; for (let q = 0; q < pts.length - 1; q++) out.push(pts[q]); } else out.push(a); }
    let cx = 0, cy = 0, A = 0; for (let k = 0; k < out.length; k++) { const a = out[k], b = out[(k + 1) % out.length], c = a[0] * b[1] - b[0] * a[1]; A += c; cx += (a[0] + b[0]) * c; cy += (a[1] + b[1]) * c; } A /= 2; cx /= 6 * A; cy /= 6 * A;
    const dx = cx - CRATER[0], dy = cy - CRATER[1], dl = Math.hypot(dx, dy) || 1, near = dl < 0.45;
    return { poly: out, c: [cx, cy], area: Math.abs(A), dir: [dx / dl, dy / dl], sp: (near ? 1.25 : 0.5) * (0.7 + hash(i * 3.3) * 0.6), rot: (hash(i * 7.1) - 0.5) * (near ? 1.6 : 0.6), i }; });
  EDGES = [...EM.values()].map(e => { const d0 = Math.hypot(e.pts[0][0] - CRATER[0], e.pts[0][1] - CRATER[1]), d1 = Math.hypot(e.pts[e.pts.length - 1][0] - CRATER[0], e.pts[e.pts.length - 1][1] - CRATER[1]);
    return d0 <= d1 ? { pts: e.pts, d0, d1 } : { pts: e.pts.slice().reverse(), d0: d1, d1: d0 }; });
  // extra hairline cracks radiating from the crater
  for (let b = 0; b < 9; b++) { let a = b / 9 * TAU + hash(b * 5.5) * 0.5, p = [CRATER[0] + Math.cos(a) * 0.08, CRATER[1] + Math.sin(a) * 0.08]; const pts = [p];
    for (let k = 0; k < 7; k++) { a += (hash(b * 13 + k) - 0.5) * 0.9; p = [p[0] + Math.cos(a) * 0.06, p[1] + Math.sin(a) * 0.06]; if (Math.hypot(...p) > 0.97) break; pts.push(p); }
    EDGES.push({ pts, d0: 0.08, d1: 0.08 + 0.06 * pts.length, hair: 1 }); }
  const Rr = rng(771); ROCKS = []; for (let i = 0; i < 70; i++) { const a = Rr() * TAU, sh = []; const nv = 6 + (Rr() * 3 | 0); for (let k = 0; k < nv; k++) { const q = k / nv * TAU + Rr() * 0.5, rr = 0.6 + Rr() * 0.5; sh.push([Math.cos(q) * rr, Math.sin(q) * rr]); }
    ROCKS.push({ a, sp: 0.5 + Rr() * 1.9, s: 0.008 + Math.pow(Rr(), 2.5) * 0.06, sh, spin: (Rr() - 0.5) * 9, z: Rr() < 0.5 ? 0.35 : 1, d0: Rr() * 0.2 }); }
}
function polyPath(ctx, pts, r) { ctx.beginPath(); ctx.moveTo(pts[0][0] * r, pts[0][1] * r); for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0] * r, pts[i][1] * r); ctx.closePath(); }
function puff(ctx, x, y, R, rgb, a) { if (a <= 0.004) return; ctx.fillStyle = rg(ctx, x, y, 0, R, [[0, `rgba(${rgb},${a})`], [0.55, `rgba(${rgb},${a * 0.5})`], [1, `rgba(${rgb},0)`]]); ctx.beginPath(); ctx.arc(x, y, R, 0, TAU); ctx.fill(); }
function cracks(ctx, r, c, hot) { if (c <= 0) return; const Rc = Math.pow(c, 1.2) * 1.6; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  for (const e of EDGES) { if (Rc <= e.d0) continue; const f = clamp((Rc - e.d0) / (e.d1 - e.d0 + 0.05), 0, 1), m = Math.max(2, Math.ceil(e.pts.length * f)); const w = e.hair ? 0.6 : 1;
    const path = () => { ctx.beginPath(); ctx.moveTo(e.pts[0][0] * r, e.pts[0][1] * r); for (let i = 1; i < m; i++) ctx.lineTo(e.pts[i][0] * r, e.pts[i][1] * r); };
    path(); ctx.strokeStyle = 'rgba(14,10,12,.92)'; ctx.lineWidth = r * 0.026 * w; ctx.stroke();
    if (hot > 0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; path(); ctx.strokeStyle = `rgba(255,110,30,${0.22 * hot})`; ctx.lineWidth = r * 0.08 * w; ctx.stroke(); ctx.strokeStyle = `rgba(255,170,60,${0.85 * hot})`; ctx.lineWidth = r * 0.011 * w; ctx.stroke(); ctx.strokeStyle = `rgba(255,240,190,${0.6 * hot})`; ctx.lineWidth = r * 0.004 * w; ctx.stroke(); ctx.restore(); } } }
function crater(ctx, r, k, hot) { if (k <= 0) return; const [x, y] = [CRATER[0] * r, CRATER[1] * r], cr = r * 0.15 * EASE.oo(clamp(k, 0, 1));
  ctx.save(); // ejecta blanket + rays
  ctx.fillStyle = rg(ctx, x, y, cr * 0.8, cr * 2.6, [[0, 'rgba(235,230,220,.55)'], [1, 'rgba(235,230,220,0)']]); ctx.beginPath(); ctx.arc(x, y, cr * 2.6, 0, TAU); ctx.fill();
  ctx.strokeStyle = 'rgba(240,236,228,.35)'; ctx.lineCap = 'round'; for (let i = 0; i < 16; i++) { const a = i / 16 * TAU + hash(i) * 0.3, l = cr * (1.6 + hash(i * 3) * 1.8); ctx.lineWidth = cr * (0.06 + hash(i * 7) * 0.1); ctx.beginPath(); ctx.moveTo(x + Math.cos(a) * cr, y + Math.sin(a) * cr); ctx.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); ctx.stroke(); }
  // bowl: shadowed on the upper-left (light comes from the upper-left, the near wall hides it), lit far wall
  ctx.fillStyle = rg(ctx, x - cr * 0.25, y - cr * 0.25, cr * 0.1, cr, [[0, 'rgba(25,20,22,.95)'], [0.7, 'rgba(60,54,56,.9)'], [1, 'rgba(120,112,110,.9)']]); ctx.beginPath(); ctx.ellipse(x, y, cr, cr * 0.92, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = 'rgba(225,218,205,.75)'; ctx.beginPath(); ctx.ellipse(x, y, cr, cr * 0.92, 0, -0.4, 1.9); ctx.ellipse(x - cr * 0.12, y - cr * 0.1, cr * 0.86, cr * 0.8, 0, 1.9, -0.4, true); ctx.fill();
  ctx.strokeStyle = 'rgba(250,246,238,.8)'; ctx.lineWidth = cr * 0.08; ctx.beginPath(); ctx.ellipse(x, y, cr * 1.02, cr * 0.94, 0, 0, TAU); ctx.stroke();
  if (hot > 0) { ctx.globalCompositeOperation = 'lighter'; puff(ctx, x, y, cr * 1.3, '255,120,40', 0.7 * hot); puff(ctx, x, y, cr * 0.55, '255,220,150', 0.8 * hot); }
  ctx.restore(); }
// state: crack 0..1 (fracture network spreading from the crater), crat 0..1 (crater), brk 0..1+ (chunks separating), hot 0..1 (glow)
export function moonDraw(ctx, cx, cy, r, crack, crat, brk, t, hot = 1, opt = {}) {
  if (!TEX) { TEX = makeTex(); build(); }
  const out = [];
  ctx.save(); ctx.translate(cx, cy);
  // halo
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 0, 0, r * 1.9, '190,200,230', 0.16); ctx.restore();
  if (brk <= 0) {
    ctx.drawImage(TEX, -r * N / 2 / RR, -r * N / 2 / RR, r * N / RR, r * N / RR);
    ctx.save(); ctx.beginPath(); ctx.arc(0, 0, r * 0.995, 0, TAU); ctx.clip(); crater(ctx, r, crat, hot); cracks(ctx, r, crack, hot); ctx.restore();
    if (crat > 0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; puff(ctx, CRATER[0] * r, CRATER[1] * r, r * 0.5, '255,150,70', 0.25 * hot * crat); ctx.restore(); }
    for (const C of CELLS) out.push({ c: [cx + C.c[0] * r, cy + C.c[1] * r], ang: 0, cell: C, off: [0, 0] });
  } else {
    const b = brk, e = EASE.o(clamp(b, 0, 1)) + Math.max(0, b - 1) * 0.35;
    // hot core light through the gaps
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; puff(ctx, CRATER[0] * r, CRATER[1] * r, r * (0.6 + e * 0.9), '255,140,60', 0.75 * hot * Math.max(0.15, 1 - b * 0.8)); puff(ctx, CRATER[0] * r, CRATER[1] * r, r * 0.35, '255,230,170', 0.7 * hot * Math.max(0, 1 - b)); ctx.restore();
    // dust cloud behind
    for (let i = 0; i < 26; i++) { const a = hash(i * 3.7) * TAU, d = (0.1 + hash(i * 1.9) * 0.6) * r * (0.4 + e * 1.4); puff(ctx, CRATER[0] * r + Math.cos(a) * d, CRATER[1] * r + Math.sin(a) * d * 0.8, r * (0.18 + hash(i) * 0.22) * (0.6 + e), '120,112,112', 0.35 * clamp(1.6 - b, 0, 1)); }
    const order = CELLS.slice().sort((p, q) => p.sp - q.sp);
    for (const C of order) { const off = [C.dir[0] * C.sp * e * 0.3 * r, C.dir[1] * C.sp * e * 0.3 * r], ang = C.rot * e * 0.4;
      ctx.save(); ctx.translate(C.c[0] * r + off[0], C.c[1] * r + off[1]); ctx.rotate(ang); ctx.translate(-C.c[0] * r, -C.c[1] * r);
      polyPath(ctx, C.poly, r); ctx.save(); ctx.clip(); ctx.drawImage(TEX, -r * N / 2 / RR, -r * N / 2 / RR, r * N / RR, r * N / RR); crater(ctx, r, crat, hot * 0.6);
      // broken faces: dark rough rim along the fracture + hot inner glow that cools down
      ctx.beginPath(); ctx.arc(0, 0, r * 0.975, 0, TAU); ctx.clip();
      polyPath(ctx, C.poly, r); ctx.strokeStyle = 'rgba(40,34,36,.85)'; ctx.lineWidth = r * 0.05; ctx.stroke();
      if (hot > 0) { ctx.globalCompositeOperation = 'lighter'; polyPath(ctx, C.poly, r); ctx.strokeStyle = `rgba(255,120,40,${0.55 * hot * clamp(1.3 - b, 0.12, 1)})`; ctx.lineWidth = r * 0.05; ctx.stroke(); }
      ctx.restore(); ctx.restore();
      const tr = p => { const x = (p[0] - C.c[0]) * r, y = (p[1] - C.c[1]) * r, ca = Math.cos(ang), sa = Math.sin(ang); return [cx + C.c[0] * r + off[0] + x * ca - y * sa, cy + C.c[1] * r + off[1] + x * sa + y * ca]; };
      out.push({ c: tr(C.c), ang, cell: C, tr }); }
    // debris rocks (near + far layers) and an expanding dust ring
    for (const k of ROCKS) { const d = (k.d0 + k.sp * e * 0.75) * r, x = CRATER[0] * r + Math.cos(k.a) * d, y = CRATER[1] * r + Math.sin(k.a) * d * 0.85, s = k.s * r * (k.z < 1 ? 0.7 : 1.2);
      ctx.save(); ctx.translate(x, y); ctx.rotate(k.spin * b); ctx.beginPath(); k.sh.forEach((p, i) => i ? ctx.lineTo(p[0] * s, p[1] * s) : ctx.moveTo(p[0] * s, p[1] * s)); ctx.closePath();
      ctx.fillStyle = k.z < 1 ? '#5c5a62' : '#8d8a90'; ctx.fill(); ctx.save(); ctx.clip(); ctx.fillStyle = 'rgba(230,226,220,.75)'; ctx.beginPath(); ctx.arc(-s * 0.5, -s * 0.5, s * 0.9, 0, TAU); ctx.fill(); ctx.restore();
      if (hot > 0 && b < 0.9) { ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = `rgba(255,130,50,${0.5 * hot * (1 - b / 0.9)})`; ctx.fill(); } ctx.restore(); }
    const ringR = r * (0.7 + 1.9 * EASE.o(clamp(b, 0, 1.4) / 1.4)), ra = 0.5 * clamp(1.5 - b, 0, 1);
    for (let i = 0; i < 64; i++) { const a = i / 64 * TAU + hash(i) * 0.1, rr = ringR * (0.92 + hash(i * 5) * 0.16); puff(ctx, CRATER[0] * r + Math.cos(a) * rr, CRATER[1] * r * 0.6 + Math.sin(a) * rr * 0.28, r * (0.1 + hash(i * 2.3) * 0.1), '170,165,170', ra * (0.5 + 0.5 * hash(i * 9))); }
  }
  ctx.restore();
  return out;
}
export function largestPiece() { if (!CELLS) { TEX = makeTex(); build(); } return CELLS.reduce((a, b) => (b.area > a.area && b.c[1] < 0.3 ? b : a), CELLS[CELLS.length - 1]); }
export function pieceOff(C, brk) { const e = EASE.o(clamp(brk, 0, 1)) + Math.max(0, brk - 1) * 0.35; return [C.c[0] + C.dir[0] * C.sp * e * 0.3, C.c[1] + C.dir[1] * C.sp * e * 0.3]; }
