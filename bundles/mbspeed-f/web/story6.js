// ===== mbspeed story: MrBeast vs IShowSpeed =====
import { ssPatch } from './core.js';
import { o2sx, s2o, OUT_TOTAL, SEG_BOUNDS, SEGS } from './remap6.js';
let TOUT = 0, CAMTAG = null, SEGNOW = null;
import { W, H, TAU, clamp, lerp, sstep, hash, rng, EASE, track, step, rg, lg, glow, INK, add, mix, sub, mul, norm, noise1, win, springLag } from './core.js';
import { prep, sampleK, solve, drawFighter, drawGhost, ronaldoHead, muskHead, SK, POSES, PKEYS, unP, groundHip, setShade } from './char.js';
import { initBG, drawCity, AX, AY } from './bg.js';
import * as F from './fx.js';
import * as $ from './money6.js';
import * as Q from './mb8.js';
export const OUT_DUR = OUT_TOTAL;
export const SS = +((typeof location !== 'undefined' && new URLSearchParams(location.search).get('ss')) || 2);
import { anyHead6, metaLogo } from './fig6.js';

Object.assign(POSES, {
  heelFlick: { lean: 14, hd: 10, hF: [60, 40], hB: [-50, 50], fF: [44, 184], fB: [-96, 92] },
  heroLand: { lean: 36, hd: -14, hF: [86, 150], hB: [-96, 30], fF: [84, 110], fB: [-86, 150] },
  plantCock: { lean: 0, hd: -12, hF: [-80, -10], hB: [96, -36], fF: [-140, 60], fB: [34, 186] },
  mStance: { lean: -2, hd: -6, hF: [44, 30], hB: [-10, 110], fF: [66, 184], fB: [-62, 184] },
});
const k = (t, p, x, y = null, fc, e = 'c', arc) => { const o = { t, p, x, y, e }; if (fc != null) o.fc = fc; if (arc) o.arc = arc; return o; };
function walk(t0, t1, x0, x1, fc, stride = 0.42, base = 'stance') {
  const out = []; const n = Math.max(2, Math.round((t1 - t0) / stride)); for (let i = 1; i <= n; i++) { const u = i / n; const p = i === n ? base : (i % 2 ? ['runup', { lean: 6, hF: [40, 70], hB: [-30, 90], fF: [60, 176], fB: [-50, 168] }] : ['runup2', { lean: 6, hF: [-30, 90], hB: [40, 70], fF: [-40, 176], fB: [50, 168] }]);
    out.push(k(t0 + (t1 - t0) * u, p, lerp(x0, x1, u), null, fc)); } return out; }

const TRUCK_S = 1.05;

function life(S, t, seed, amp = 1, pant = 0) {
  const P = S.P, n = (a, f) => noise1(t * f + seed * 13.7 + a * 5.1);
  const br = Math.sin(t * (pant > 0.3 ? 7.5 : 2.6) + seed) * (1 + pant * 2.2);
  const Q = { lean: P.lean + n(1, 1.3) * 1.6 * amp + br * 1.2, hd: P.hd + n(2, 1.1) * 2.5 * amp + br * 1.6 * pant,
    hF: [P.hF[0] + n(3, 1.7) * 3 * amp, P.hF[1] + n(4, 1.9) * 3 * amp - br * 2], hB: [P.hB[0] + n(5, 1.6) * 3 * amp, P.hB[1] + n(6, 1.5) * 3 * amp - br * 2], fF: P.fF, fB: P.fB, bend: P.bend };
  S.P = Q; S.y += (S.grounded ? br * 0.9 * (0.5 + pant) : 0); return S;
}
const AL = [0.28, 0.32, 0.55, 0.5, 0.4, 0.4, 0.35, 0.35, 0.14, 0.14, 0.14, 0.14]; // x, y, lean, hd, hF.., hB.., fF.., fB..
function filt(K, t, ov) {
  const raw = (tt) => { let S = sampleK(K, tt); if (ov) S = ov({ ...S }, tt); return S; };
  const vec = (tt) => { const S = raw(tt); return [S.x, S.y, ...PKEYS(S.P)]; };
  const S0 = raw(t), p = vec(t), acc = new Array(p.length).fill(0); let ws = 0;
  for (const x of [-2, -1.5, -1, -0.5, 0.5, 1, 1.5, 2]) { const q = vec(t + x * 0.05), w = Math.exp(-x * x / 2); ws += w; for (let i = 0; i < p.length; i++) acc[i] += q[i] * w; }
  ws += 1; const v = p.map((q, i) => q + AL[i] * (q - (acc[i] + q) / ws));
  const P = unP(v.slice(2)); let y = v[1]; const gh = groundHip(P);
  if (S0.grounded) y = gh; else if (S0.y <= groundHip(S0.P) + 1) y = Math.min(y, gh);
  return { x: v[0], y, fc: S0.fc, P, grounded: S0.grounded, raw };
}
const CACHE = new Map();
function memo(key, t, fn) { const k = key + (Math.round(t * 1e5)); let v = CACHE.get(k); if (v) return v; if (CACHE.size > 20000) CACHE.clear(); v = fn(); CACHE.set(k, v); return v; }
function motion(K, t, seed, ov, pantF, amp = 1) {
  const S = filt(K, t, ov);
  // spring follower on the root -> body lag (bend, hem/sleeve flaps, hair)
  const rootV = (tt) => { const q = S.raw(tt); return [q.x, q.y]; };
  const sp = springLag(rootV, t, 11, 0.32, 0.6, 1 / 200);
  const lag = [clamp(sp.off[0], -90, 90), clamp(sp.off[1], -90, 90)];
  S.P = { ...S.P, bend: clamp(-lag[0] * S.fc * 0.16, -22, 22) + (S.P.bend || 0) };
  // squash / stretch from filtered root kinematics
  const h = 0.025, a0 = filt(K, t - h, ov), a1 = filt(K, t + h, ov);
  const vx = (a1.x - a0.x) / (2 * h), vy = (a1.y - a0.y) / (2 * h), ay = (a1.y - 2 * S.y + a0.y) / (h * h);
  const L = life(S, t, seed, amp, pantF);
  L.lag = lag; L.vel = [vx, vy];
  const spd = Math.hypot(vx, vy), st = clamp((spd - 900) / 9000, 0, 0.13), sq = clamp(-ay * 5e-6, -0.08, 0.2) * (L.grounded || L.y > -260 ? 1 : 0.3);
  L.ss = { sx: (1 + st) / (1 + sq * 0.6), sy: (1 - sq) / (1 + st * 0.5), a: spd > 50 ? Math.atan2(vy, vx) : 0, px: L.x, py: 0 };
  L.ss.py = L.grounded ? 0 : L.y; if (Math.abs(L.ss.sx - 1) < 0.004 && Math.abs(L.ss.sy - 1) < 0.004) L.ss = null;
  return L;
}
const smearOf = (fn, t) => { const o = {}; for (const k of ['hF', 'hB', 'fF', 'fB']) { o[k] = []; for (let i = 0; i < 6; i++) o[k].push(fn(t - i * 0.009).J[k]); } return o; };
function exprB(arr, t) { let i = -1; for (let k = 0; k < arr.length; k++) { if (t >= arr[k][0]) i = k; else break; } if (i < 0) return { expr: arr[0][1] };
  return { expr: arr[i][1], expr2: i > 0 ? arr[i - 1][1] : arr[i][1], ew: Math.min(1, (t - arr[i][0]) / 0.14) }; }
const C = (t, x, y, z, e = 'c') => [t, [x, y, z], e];
let SOFT = null, CAMNOW = null;
function soft(ctx, M, fn) { if (window.NOSOFT) return; if (!SOFT) { SOFT = document.createElement('canvas'); SOFT.width = W / 4; SOFT.height = H / 4; }
  const o = SOFT.getContext('2d'); o.setTransform(1, 0, 0, 1, 0, 0); o.clearRect(0, 0, SOFT.width, SOFT.height);
  o.setTransform(new DOMMatrix().scale(0.25, 0.25).multiply(M)); fn(o);
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'lighter'; ctx.drawImage(SOFT, 0, 0, W, H); ctx.restore(); }
function bboxJ(J, padH = 1.15) { let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const k of ['H', 'Sh', 'hF', 'hB', 'fF', 'fB', 'kF', 'kB', 'eF', 'eB']) { const p = J[k]; x0 = Math.min(x0, p[0] - 26); x1 = Math.max(x1, p[0] + 26); y0 = Math.min(y0, p[1] - 26); y1 = Math.max(y1, p[1] + 30); }
  const h = J.Hd, r = SK.HR * padH * 1.25; x0 = Math.min(x0, h[0] - r); x1 = Math.max(x1, h[0] + r); y0 = Math.min(y0, h[1] - r * 1.25); y1 = Math.max(y1, h[1] + r); return [x0, y0, x1, y1]; }
const SAFE = [60, 330, 1020, 1560];
const CAMC = new Map(), CDT = 1 / 240;
function camSmooth(t) {
  const s0 = shotOf(t), n = Math.floor((t - s0) / CDT + 1e-6), key = s0 + ':' + n;
  if (CAMC.has(key)) return CAMC.get(key);
  let st; if (n <= 0) { const r = camRaw(s0); st = { x: r.x, y: r.y, lz: Math.log(r.z), vx: 0, vy: 0, vz: 0 }; }
  else { let k = n - 1; while (k > 0 && !CAMC.has(s0 + ':' + k)) k--; let p = CAMC.get(s0 + ':' + k) || camSmooth(s0); for (let i = k + 1; i <= n; i++) { const r = camRaw(s0 + i * CDT), w = 10, z = 1, h = CDT;
      const ax = -w * w * (p.x - r.x) - 2 * z * w * p.vx, ay = -w * w * (p.y - r.y) - 2 * z * w * p.vy, az = -w * w * (p.lz - Math.log(r.z)) - 2 * z * w * p.vz;
      const q = { vx: p.vx + ax * h, vy: p.vy + ay * h, vz: p.vz + az * h }; q.x = p.x + q.vx * h; q.y = p.y + q.vy * h; q.lz = p.lz + q.vz * h; CAMC.set(s0 + ':' + i, q); p = q; } st = p; }
  CAMC.set(key, st); return st;
}
export function w2s(cam, p) { const x = (p[0] - cam.x) * cam.z + AX - W / 2, y = (p[1] - cam.y) * cam.z + AY - H / 2, c = Math.cos(cam.rot || 0), s = Math.sin(cam.rot || 0); return [x * c - y * s + W / 2, x * s + y * c + H / 2]; }
function vel(fn, t) { const a = fn(t).S, b = fn(t - 1 / 60).S; return [(a.x - b.x) * 60, (a.y - b.y) * 60]; }
function trailPts(fn, t, key, n = 7) { const o = []; for (let i = 0; i < n; i++) o.push(fn(t - i / 120).J[key]); return o; }
function jitterJ(J, t, a) { const dx = noise1(t * 70) * a, dy = noise1(t * 73 + 5) * a; const o = {}; for (const key in J) { const v = J[key]; o[key] = Array.isArray(v) && v.length === 2 && typeof v[0] === 'number' && !['up', 'hup', 'dHi', 'dLo', 'fwd'].includes(key) ? [v[0] + dx, v[1] + dy] : v; } return o; }
const bez = (a, c, b, u) => [lerp(lerp(a[0], c[0], u), lerp(c[0], b[0], u), u), lerp(lerp(a[1], c[1], u), lerp(c[1], b[1], u), u)];

function plasma(ctx, x, y, r, t, a = 1) {
  if (r <= 0) return; ctx.save(); ctx.globalAlpha = a; ctx.globalCompositeOperation = 'lighter'; glow(ctx, x, y, r * 4.5, CYAN, 0.9);
  for (let i = 0; i < 6; i++) { const an = hash(i + Math.floor(t * 24)) * TAU, L = r * (1.6 + hash(i * 3 + Math.floor(t * 24)) * 1.8); F.bolt(ctx, x, y, x + Math.cos(an) * L, y + Math.sin(an) * L, i + Math.floor(t * 30) * 7, 2.5, '80,220,255', '230,255,255', 0.35); }
  ctx.fillStyle = rg(ctx, x, y, 0, r, [[0, '#ffffff'], [0.4, 'rgba(200,250,255,.95)'], [0.8, 'rgba(60,200,255,.7)'], [1, 'rgba(40,150,255,0)']]); ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  ctx.strokeStyle = 'rgba(220,250,255,.9)'; ctx.lineWidth = 3; for (let k2 = 0; k2 < 2; k2++) { ctx.beginPath(); ctx.ellipse(x, y, r * 1.4, r * 0.4, t * 6 + k2 * 1.6, 0, TAU); ctx.stroke(); } ctx.restore();
}
const handMid = (J) => mix(J.hF, J.hB, 0.5);

const MOON = { rim: '150,175,255', rimA: 0.55, shd: [-0.42, 0.9] };
function litFor(J, L) {
  const c = J.Sp; let s = [0, 0, 0], tot = 0, d = [0, 0];
  for (const l of L) { const dd = sub(c, l.p), q = dd[0] * dd[0] + dd[1] * dd[1], w = l.I / (1 + q / (l.R * l.R)); const rgb = l.rgb.split(',').map(Number); s = s.map((v, i) => v + rgb[i] * w); tot += w; d = add(d, mul(norm(dd), w)); }
  if (tot < 0.04) return { ...MOON, tint: 0 };
  const k = clamp(tot, 0, 1), col = s.map(v => Math.round(clamp(v / tot, 0, 255)));
  const mixC = col.map((v, i) => Math.round(lerp([150, 175, 255][i], v, k)));
  return { rim: mixC.join(','), rimA: clamp(0.55 + tot * 0.5, 0.55, 1), shd: norm(mix(MOON.shd, norm(d), k)), tint: clamp(tot * 0.26, 0, 0.3), tintC: col.join(','), lp: sub(c, mul(norm(d), 300)) };
}
let OFF = null;
function litDraw(ctx, M, lit, bb, fn) {
  setShade(lit.shd);
  if (!lit.tint || lit.tint < 0.02) { fn(ctx); return; }
  if (!OFF) { OFF = document.createElement('canvas'); OFF.width = W * SS; OFF.height = H * SS; ssPatch(OFF.getContext('2d'), SS); } const o = OFF.getContext('2d');
  const p0 = M.transformPoint(new DOMPoint(bb[0], bb[1])), p1 = M.transformPoint(new DOMPoint(bb[2], bb[3])), p2 = M.transformPoint(new DOMPoint(bb[0], bb[3])), p3 = M.transformPoint(new DOMPoint(bb[2], bb[1]));
  const sx0 = clamp(Math.floor(Math.min(p0.x, p1.x, p2.x, p3.x)) - 40, 0, W), sx1 = clamp(Math.ceil(Math.max(p0.x, p1.x, p2.x, p3.x)) + 40, 0, W), sy0 = clamp(Math.floor(Math.min(p0.y, p1.y, p2.y, p3.y)) - 40, 0, H), sy1 = clamp(Math.ceil(Math.max(p0.y, p1.y, p2.y, p3.y)) + 40, 0, H);
  if (sx1 <= sx0 || sy1 <= sy0) return;
  o.setTransform(1, 0, 0, 1, 0, 0); o.globalCompositeOperation = 'source-over'; o.globalAlpha = 1; o.clearRect(sx0, sy0, sx1 - sx0, sy1 - sy0);
  o.setTransform(M); fn(o);
  o.globalCompositeOperation = 'source-atop'; const c = mix([(bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2], lit.lp, 0.5), e = add(c, sub(c, lit.lp));
  o.fillStyle = lit.flat ? (lit.headC ? rg(o, lit.headC[0], lit.headC[1], lit.headC[2] * 0.9, lit.headC[2] * 1.7, [[0, `rgba(${lit.tintC},${lit.tint * 0.16})`], [1, `rgba(${lit.tintC},${lit.tint})`]]) : `rgba(${lit.tintC},${lit.tint})`) : lg(o, lit.lp[0], lit.lp[1], e[0], e[1], [[0, `rgba(${lit.tintC},${lit.tint})`], [0.5, `rgba(${lit.tintC},${lit.tint * 0.55})`], [1, `rgba(${lit.tintC},${lit.tint * 0.1})`]]); o.fillRect(bb[0] - 200, bb[1] - 200, bb[2] - bb[0] + 400, bb[3] - bb[1] + 400);
  o.globalCompositeOperation = 'source-over';
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.drawImage(OFF, sx0 * SS, sy0 * SS, (sx1 - sx0) * SS, (sy1 - sy0) * SS, sx0, sy0, sx1 - sx0, sy1 - sy0); ctx.restore();
}
const MOUTH = {};
function mouthOpen(who, t) { const tab = (window.MOUTHS || {})[who]; if (!tab) return 0; let v = 0; for (const [t0, env] of tab) { const i = Math.floor((TOUT - s2o(t0)) * 50); if (i >= 0 && i < env.length) v = Math.max(v, env[i]); } return v; }

function techBG(ctx, t) {
  ctx.fillStyle = lg(ctx, 0, 900, 0, H, [[0, '#021226'], [0.5, '#053a66'], [1, '#0aa0d8']]); ctx.fillRect(0, 0, W, H);
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(90,220,255,.18)'; ctx.lineWidth = 2;
  for (let i = -10; i <= 10; i++) { ctx.beginPath(); ctx.moveTo(540 + i * 60, 1150); ctx.lineTo(540 + i * 260, H); ctx.stroke(); }
  for (let j = 0; j < 12; j++) { const y = 1150 + Math.pow((j + (t * 2) % 1) / 12, 2) * 800; ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
  for (let i = 0; i < 40; i++) { const x = hash(i) * W, ph = (t * (0.6 + hash(i + 1)) + hash(i + 2)) % 1, y = H - ph * 900; ctx.fillStyle = `rgba(140,240,255,${0.7 * (1 - ph)})`; ctx.fillRect(x, y, 3, 18); } ctx.restore();
}
function hook(ctx, t) {
  const u = EASE.oo(clamp(t / 0.35, 0, 1));
  ctx.save(); ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(W, 0); ctx.lineTo(W, 860); ctx.lineTo(0, 1060); ctx.closePath(); ctx.clip();
  ctx.fillStyle = lg(ctx, 0, 0, 0, 1060, [[0, '#ffb020'], [0.5, '#a23a05'], [1, '#3a0a02']]); ctx.fillRect(0, 0, W, 1060);
  ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < 60; i++) { const x = hash(i) * W, ph = (t * (0.8 + hash(i + 1)) + hash(i + 2)) % 1, y = 1100 - ph * 1100, rr = 40 + hash(i + 3) * 120; ctx.fillStyle = rg(ctx, x, y, 0, rr, [[0, `rgba(255,${150 + hash(i) * 80 | 0},40,${0.5 * (1 - ph)})`], [1, 'rgba(255,60,0,0)']]); ctx.fillRect(x - rr, y - rr, 2 * rr, 2 * rr); } ctx.restore();
  ctx.save(); ctx.beginPath(); ctx.moveTo(0, 1060); ctx.lineTo(W, 860); ctx.lineTo(W, H); ctx.lineTo(0, H); ctx.closePath(); ctx.clip(); techBG(ctx, t); ctx.restore();
  const gx = lerp(-400, 610, u), nx = lerp(1500, 470, u);
  const clipTop = () => { ctx.beginPath(); ctx.moveTo(-50, -50); ctx.lineTo(W + 50, -50); ctx.lineTo(W + 50, 860); ctx.lineTo(-50, 1068); ctx.closePath(); ctx.clip(); };
  const clipBot = () => { ctx.beginPath(); ctx.moveTo(-50, 1068); ctx.lineTo(W + 50, 852); ctx.lineTo(W + 50, H + 50); ctx.lineTo(-50, H + 50); ctx.closePath(); ctx.clip(); };
  ctx.save(); clipTop(); ctx.translate(gx, 420); ctx.rotate(-0.08); ctx.scale(2.05, 2.05); ronaldoHead(ctx, { expr: 'smirk', eyeGlow: 0.35, bust: 1, wind: 0.4 + Math.sin(t * 4) * 0.2 }, t); ctx.restore();
  ctx.save(); clipBot(); ctx.translate(nx, 1430); ctx.rotate(0.06); ctx.scale(-2.1, 2.1); muskHead(ctx, { expr: 'grin', eyeGlow: 0.25, bust: 1, wind: 0.3 }, t); ctx.restore();
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; F.bolt(ctx, -20, 1064, W + 20, 856, Math.floor(t * 20), 8, '200,220,255', '255,255,255', 0.06); ctx.restore();
  F.shout(ctx, null, 'RONALDO', 540, 800, t - 0.35, 1.95, '#fff', 'rgba(255,60,60,1)', 390);
  F.shout(ctx, null, 'ELON MUSK', 540, 1150, t - 0.5, 1.8, '#fff', 'rgba(80,210,255,1)', 400);
  const vu = clamp((t - 0.7) / 0.2, 0, 1); if (vu > 0) { ctx.save(); ctx.translate(W / 2, 962); const s = lerp(3, 1, EASE.oo(vu)); ctx.scale(s, s); ctx.rotate(-0.18); ctx.font = '220px MB'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.shadowColor = 'rgba(255,40,40,1)'; ctx.shadowBlur = 50; ctx.lineWidth = 22; ctx.strokeStyle = '#000'; ctx.strokeText('VS', 0, 0); ctx.fillStyle = lg(ctx, 0, -100, 0, 100, [[0, '#fff'], [0.5, '#ffd34a'], [1, '#ff3a1a']]); ctx.fillText('VS', 0, 0); ctx.restore(); }
  F.shout(ctx, null, 'WHO WINS?', W / 2, 1640, t - 1.3, 1.0, '#fff', 'rgba(255,255,255,1)', 250);
  if (t > 0.03 && t < 0.15) { ctx.fillStyle = `rgba(255,255,255,${0.6 * (1 - (t - 0.03) / 0.12)})`; ctx.fillRect(0, 0, W, H); }
  if (t > 0.7 && t < 0.8) { ctx.fillStyle = `rgba(255,255,255,${0.5 * (1 - (t - 0.7) / 0.1)})`; ctx.fillRect(0, 0, W, H); }
  if (t > 2.15) { ctx.fillStyle = `rgba(255,255,255,${clamp((t - 2.15) / 0.15, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
}
const mkCv = (w, h, ss = 1) => { const c = document.createElement('canvas'); c.width = Math.round(w * ss); c.height = Math.round(h * ss); return c; };
let SKYB = null, SKYQ = null, SKYF = null;
function skyLayer(ctx, cam, t, S, M, ENV, r, m, LS) {
  if (!SKYB) { SKYB = mkCv(W / 2, H / 2); SKYQ = mkCv(W / 6, H / 6); SKYF = mkCv(W, H, Math.min(SS, 2)); }
  // close-ups (camera zoom > ~2) render the sky/skyline at full resolution with only a light depth blur, so the city
  // stays crisp instead of upscaled mush; wide shots keep the cheap half-res buffer
  const hi = cam.z > 2.0, BUF = hi ? SKYF : SKYB, rs0 = BUF.width / W;
  const o = BUF.getContext('2d'); o.setTransform(1, 0, 0, 1, 0, 0); o.globalAlpha = 1; o.globalCompositeOperation = 'source-over'; o.fillStyle = '#070a1e'; o.fillRect(0, 0, BUF.width, BUF.height);
  o.setTransform(new DOMMatrix().scale(rs0, rs0).multiply(S));
  drawCity(o, cam, t, { ...ENV, skyOnly: true });
  const gy = (0 - cam.y) * cam.z + AY, ra = raAt(t), ma = maAt(t);
  const rs = M.transformPoint(new DOMPoint(r.J.Sp[0], r.J.Sp[1])), ms = M.transformPoint(new DOMPoint(m.J.Sp[0], m.J.Sp[1]));
  // smoke bank above the skyline (depth + contrast), thickens with destruction
  const dmg = track([[0, 0.25], [9.95, 0.25], [10.5, 0.45], [23.5, 0.5], [24.2, 0.75], [38.45, 0.8], [39, 1]], t);
  for (let i = 0; i < 16; i++) { const x = ((hash(i * 3) * W * 1.6 - cam.x * cam.z * 0.06 + t * 8) % (W * 1.6) + W * 1.6) % (W * 1.6) - W * 0.3, y = gy - 560 - hash(i * 5) * 520, rr = 170 + hash(i) * 230;
    o.fillStyle = rg(o, x, y, 0, rr, [[0, `rgba(10,6,14,${0.42 * dmg})`], [1, 'rgba(10,6,14,0)']]); o.beginPath(); o.arc(x, y, rr, 0, TAU); o.fill(); }
  // split atmosphere: warm on Ronaldo's side, cool on Musk's side (only when the fighters' powers are up)
  o.globalCompositeOperation = 'lighter';
  if (t > 6.3) { glow(o, rs.x, gy - 200, 900, '255,90,20', 0.08 + 0.22 * Math.min(1, ra)); glow(o, ms.x, gy - 200, 900, '20,150,255', 0.07 + 0.22 * Math.min(1, ma)); }
  o.globalCompositeOperation = 'source-over';
  // darken + calm the city behind active auras so windows don't fizz through them
  for (const [p, a] of [[rs, ra], [ms, ma]]) if (a > 0.05) { const R0 = 560 * cam.z; o.fillStyle = rg(o, p.x, p.y, 0, R0, [[0, `rgba(4,3,8,${0.6 * Math.min(1, a)})`], [0.6, `rgba(4,3,8,${0.3 * Math.min(1, a)})`], [1, 'rgba(4,3,8,0)']]); o.fillRect(p.x - R0, p.y - R0, 2 * R0, 2 * R0); }
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over'; ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high'; ctx.drawImage(BUF, 0, 0, W, H);
  const q = SKYQ.getContext('2d'); q.imageSmoothingQuality = 'high'; q.drawImage(BUF, 0, 0, SKYQ.width, SKYQ.height);
  ctx.globalAlpha = hi ? 0.22 : clamp(0.3 + 0.35 * (cam.z - 0.9) / 0.8 + 0.25 * Math.max(Math.min(1, ra), Math.min(1, ma)), 0.25, 0.8); ctx.drawImage(SKYQ, 0, 0, W, H); ctx.restore();
}
function groundGrade(ctx, M, cam, t, r, m) {
  ctx.save(); ctx.setTransform(M); const x0 = cam.x - 1600 / cam.z, w = 3200 / cam.z;
  ctx.fillStyle = lg(ctx, 0, 30, 0, 900, [[0, 'rgba(4,4,10,0)'], [0.35, 'rgba(4,4,10,.3)'], [1, 'rgba(4,4,10,.7)']]); ctx.fillRect(x0, 30, w, 2400);
  ctx.globalCompositeOperation = 'lighter'; ctx.translate(0, 50); ctx.scale(1, 0.2); const ra = raAt(t), ma = maAt(t);
  if (ra > 0.05) glow(ctx, r.S.x, 0, 640, '255,140,30', 0.24 * Math.min(1, ra)); if (ma > 0.05) glow(ctx, m.S.x, 0, 640, '40,170,255', 0.22 * Math.min(1, ma));
  ctx.restore();
}
function tireSmoke(ctx, tr, t) {
  for (const wx of [-205, 212]) for (let i = 0; i < 12; i++) { const ph = (t * 3 + i / 12) % 1, px = tr.x - wx * TRUCK_S + ph * 300 + Math.sin(i * 3 + t) * 20, py = -20 - ph * 140, rr = 30 + ph * 120, al = (1 - ph) * 0.4;
    ctx.fillStyle = rg(ctx, px, py, 0, rr, [[0, `rgba(190,190,205,${al})`], [1, 'rgba(150,150,170,0)']]); ctx.beginPath(); ctx.arc(px, py, rr, 0, TAU); ctx.fill(); }
}
function comet(ctx, p, dir, r, t) {
  const d = norm(dir), n = [-d[1], d[0]], L = 900, tail = sub(p, mul(d, L));
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (const [w, c, a] of [[r * 2.6, '255,110,20', 0.35], [r * 1.5, '255,190,70', 0.55], [r * 0.6, '255,250,220', 0.8]]) { ctx.fillStyle = lg(ctx, p[0], p[1], tail[0], tail[1], [[0, `rgba(${c},${a})`], [1, `rgba(${c},0)`]]);
    ctx.beginPath(); ctx.moveTo(p[0] + n[0] * w, p[1] + n[1] * w); ctx.lineTo(tail[0], tail[1]); ctx.lineTo(p[0] - n[0] * w, p[1] - n[1] * w); ctx.closePath(); ctx.fill(); }
  ctx.restore(); F.fireBall(ctx, p[0], p[1], r, t, d[0], d[1]);
}
let SIL = null;
function silhouette(ctx, M, J, st, t, a) {
  if (a <= 0) return; if (!SIL) { SIL = mkCv(W, H, SS); ssPatch(SIL.getContext('2d'), SS); } const o = SIL.getContext('2d');
  o.setTransform(1, 0, 0, 1, 0, 0); o.globalCompositeOperation = 'source-over'; o.clearRect(0, 0, W, H); o.setTransform(M); drawFighter(o, J, st, t);
  o.setTransform(1, 0, 0, 1, 0, 0); o.globalCompositeOperation = 'source-in'; o.fillStyle = '#03040a'; o.fillRect(0, 0, W, H); o.globalCompositeOperation = 'source-over';
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = a; ctx.drawImage(SIL, 0, 0, W, H); ctx.restore();
}
function fgRocks(ctx, sp, age, seed, rgb) { // rocks thrown toward the camera (screen space, growing)
  const Rn = rng(seed * 41 + 1);
  for (let i = 0; i < 9; i++) { const a = -Math.PI / 2 + (Rn() - 0.5) * 2.6, sp0 = 500 + Rn() * 900, d0 = Rn() * 0.12, sz = 14 + Rn() * 22, spin = (Rn() - 0.5) * 8, sh = []; const nv = 7; for (let k = 0; k < nv; k++) { const q = k / nv * TAU + Rn() * 0.4, rr = 0.7 + Rn() * 0.4; sh.push([Math.cos(q) * rr, Math.sin(q) * rr * 0.85]); }
    const tt = age - d0; if (tt <= 0) continue; const g = Math.exp(tt * 3.2), x = sp[0] + Math.cos(a) * sp0 * tt * g * 0.8, y = sp[1] + Math.sin(a) * sp0 * tt * g * 0.6 + 600 * tt * tt, s = sz * g; if (s > 900) continue;
    ctx.save(); ctx.translate(x, y); ctx.rotate(spin * tt + i); ctx.beginPath(); sh.forEach((p, k) => k ? ctx.lineTo(p[0] * s, p[1] * s) : ctx.moveTo(p[0] * s, p[1] * s)); ctx.closePath();
    ctx.fillStyle = '#0d0d14'; ctx.fill(); ctx.lineWidth = Math.max(2, s * 0.05); ctx.strokeStyle = INK; ctx.stroke(); ctx.clip(); ctx.rotate(-(spin * tt + i)); const dx = sp[0] - x, dy = sp[1] - y, l = Math.hypot(dx, dy) || 1;
    ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = `rgba(${rgb},.45)`; ctx.beginPath(); ctx.arc(dx / l * s * 0.9, dy / l * s * 0.9, s * 0.9, 0, TAU); ctx.fill(); ctx.restore(); }
}
function glassRain(ctx, age, cam) { // windows blown out by the aura blast: glints falling in front of the skyline
  const a = clamp(1 - (age - 1.0) / 0.7, 0, 1); if (a <= 0) return; ctx.save(); ctx.globalCompositeOperation = 'lighter';
  if (age < 0.15) { ctx.fillStyle = `rgba(255,200,140,${0.25 * (1 - age / 0.15)})`; ctx.fillRect(0, 300, W, 900); }
  for (let i = 0; i < 140; i++) { const x0 = hash(i * 1.7) * W, y0 = 380 + hash(i * 2.3) * 800, vx = (hash(i + 4) - 0.5) * 300, tt = Math.max(0, age - hash(i + 9) * 0.15), x = x0 + vx * tt, y = y0 + 220 * tt + 900 * tt * tt * 0.5;
    const tw = 0.4 + 0.6 * Math.abs(Math.sin(age * 18 + i)), sz = 1.5 + hash(i + 2) * 3; ctx.fillStyle = `rgba(${hash(i) < 0.6 ? '255,220,170' : '190,235,255'},${a * tw})`; ctx.fillRect(x - sz, y - sz * 0.3, sz * 2, sz * 0.6); ctx.fillRect(x - sz * 0.3, y - sz, sz * 0.6, sz * 2); }
  ctx.restore();
}
function fgRubble(ctx, cam, t) { // out-of-focus foreground rubble with parallax (depth layer)
  const gy = (0 - cam.y) * cam.z + AY; if (gy > H - 140) return; const n = t < 9.95 ? 4 : t < 23.5 ? 7 : 10, Rn = rng(77);
  for (let i = 0; i < 10; i++) { const bx = Rn() * (W + 600), s = 50 + Rn() * 80, yo = Rn() * 50, warm = Rn() < 0.5; if (i >= n) continue; const x = ((bx - cam.x * cam.z * 1.5) % (W + 600) + (W + 600)) % (W + 600) - 300, y = H - 10 - yo, pts = [];
    for (let k = 0; k <= 6; k++) { const a = Math.PI + k / 6 * Math.PI; pts.push([x + Math.cos(a) * s * (1.2 + hash(i * 7 + k) * 0.5), y + Math.sin(a) * s * (0.5 + hash(i * 3 + k) * 0.4)]); }
    ctx.beginPath(); pts.forEach((p, k) => k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.lineTo(x + s * 1.7, H + 20); ctx.lineTo(x - s * 1.7, H + 20); ctx.closePath(); ctx.fillStyle = '#040407'; ctx.fill();
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = warm ? 'rgba(255,130,40,.35)' : 'rgba(60,180,255,.35)'; ctx.lineWidth = 3; ctx.beginPath(); pts.slice(1, 5).forEach((p, k) => k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke(); ctx.restore(); }
}
function crackedScreen(ctx, sp, age, seed, s) {
  const a = clamp(1 - (age - 0.45) / 0.35, 0, 1); if (a <= 0) return; const Rn = rng(seed * 17), g = EASE.oo(clamp(age / 0.08, 0, 1));
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.lineCap = 'round'; ctx.lineJoin = 'miter';
  const lines = []; for (let i = 0; i < 14; i++) { let an = i / 14 * TAU + Rn() * 0.3, x = sp[0], y = sp[1]; const pts = [[x, y]], L = (500 + Rn() * 900) * g; for (let k = 0; k < 7; k++) { an += (Rn() - 0.5) * 0.5; x += Math.cos(an) * L / 7; y += Math.sin(an) * L / 7; pts.push([x, y]); } lines.push(pts); }
  for (const [w, c] of [[7, `rgba(0,0,0,${0.55 * a})`], [2.5, `rgba(255,255,255,${0.9 * a})`]]) { ctx.strokeStyle = c; ctx.lineWidth = w; for (const P of lines) { ctx.beginPath(); P.forEach((p, k) => k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke(); }
    for (const rr of [70, 170]) { ctx.beginPath(); lines.forEach((P, k) => { const q = P[Math.min(P.length - 1, rr === 70 ? 1 : 2)]; k ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]); }); ctx.closePath(); ctx.stroke(); } }
  ctx.fillStyle = `rgba(255,255,255,${0.12 * a})`; ctx.beginPath(); lines.forEach((P, k) => { const q = P[1]; k ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]); }); ctx.closePath(); ctx.fill();
  ctx.restore();
}
function splitEyes(ctx, t) { // split screen: both sets of eyes before the last rush
  const u = (t - 41.9) / 0.55, z = 4.0 * (1 + u * 0.08); ctx.setTransform(1, 0, 0, 1, 0, 0);
  const half = (top, draw, bg, glowc) => { ctx.save(); ctx.beginPath(); if (top) { ctx.moveTo(0, 0); ctx.lineTo(W, 0); ctx.lineTo(W, 900); ctx.lineTo(0, 1020); } else { ctx.moveTo(0, 1020); ctx.lineTo(W, 900); ctx.lineTo(W, H); ctx.lineTo(0, H); } ctx.closePath(); ctx.clip();
    ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H); draw(); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = top ? 'rgb(255,214,180)' : 'rgb(240,222,210)'; ctx.fillRect(0, 0, W, H); ctx.restore(); };
  half(true, () => { ctx.save(); ctx.translate(540 - 51 * z + (1 - u) * 40, 470); ctx.scale(z, z); ronaldoHead(ctx, { expr: 'angry', eyeGlow: 0.4 + u * 0.6, dmg: 1, sweat: true, wind: 0.3 }, t); ctx.restore(); }, '#2a0d05');
  half(false, () => { ctx.save(); ctx.translate(540 + 51 * z - (1 - u) * 40, 1400); ctx.scale(-z, z); muskHead(ctx, { expr: 'angry', eyeGlow: 0.3 + u * 0.7, dmg: 1, sweat: true, wind: 0.3 }, t); ctx.restore(); }, '#04182a');
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(255,255,255,.9)'; ctx.lineWidth = 10; ctx.beginPath(); ctx.moveTo(-10, 1022); ctx.lineTo(W + 10, 898); ctx.stroke(); glow(ctx, 540, 960, 300, '255,255,255', 0.25); ctx.restore();
  ctx.fillStyle = rg(ctx, W / 2, H / 2, H * 0.3, H * 0.75, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,0,.6)']]); ctx.fillRect(0, 0, W, H); grade(ctx, t, true); grain(ctx, t);
}
let GR = null;
function grain(ctx, t) {
  if (!GR) { GR = []; for (let k = 0; k < 4; k++) { const c = mkCv(256, 256), g = c.getContext('2d'), im = g.createImageData(256, 256), Rn = rng(k + 11); for (let i = 0; i < im.data.length; i += 4) { const v = 128 + (Rn() + Rn() + Rn() - 1.5) * 120; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255; } g.putImageData(im, 0, 0); GR.push(c); } }
  const f = Math.max(0, Math.floor(t * 60)), g = GR[f % 4]; ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'overlay'; ctx.globalAlpha = 0.06; const ox = -hash(f) * 256, oy = -hash(f + 7) * 256;
  for (let y = oy; y < H; y += 256) for (let x = ox; x < W; x += 256) ctx.drawImage(g, x, y); ctx.restore();
}
let BL1 = null, BL2 = null;
function bloom(ctx, amt) { if (window.NOBL) return;
  if (!BL1) { BL1 = mkCv(W / 4, H / 4); BL2 = mkCv(W / 8, H / 8); }
  const a = BL1.getContext('2d'), b = BL2.getContext('2d'); a.setTransform(1, 0, 0, 1, 0, 0); a.globalCompositeOperation = 'copy'; a.filter = 'brightness(0.55) contrast(3.0) saturate(1.3)'; a.drawImage(ctx.canvas, 0, 0, BL1.width, BL1.height); a.filter = 'none';
  b.globalCompositeOperation = 'copy'; b.filter = 'blur(6px)'; b.drawImage(BL1, 0, 0, BL2.width, BL2.height); b.filter = 'none';
  a.filter = 'blur(5px)'; a.drawImage(BL2, 0, 0, BL1.width, BL1.height); a.filter = 'none'; a.globalCompositeOperation = 'source-over';
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'screen'; ctx.globalAlpha = amt; ctx.drawImage(BL1, 0, 0, W, H); ctx.globalAlpha = amt * 0.6; ctx.drawImage(BL2, 0, 0, W, H); ctx.restore();
}
function grade(ctx, t, nod = false) {
  const g = track(GRADE, t), d = nod ? 0 : track(DESAT, t); ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0);
  if (d > 0.01) { ctx.globalCompositeOperation = 'saturation'; ctx.globalAlpha = d; ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H); }
  if (g[3] > 0.01) { ctx.globalCompositeOperation = 'soft-light'; ctx.globalAlpha = g[3]; ctx.fillStyle = `rgb(${g[0] | 0},${g[1] | 0},${g[2] | 0})`; ctx.fillRect(0, 0, W, H); }
  ctx.restore();
}
let CA1 = null, CA2 = null;
function chromAb(ctx, px) {
  if (!CA1) { CA1 = mkCv(W, H, SS); CA2 = mkCv(W, H, SS); } const cw = CA1.width, ch = CA1.height, a = CA1.getContext('2d'), b = CA2.getContext('2d');
  for (const [c, col] of [[a, 'rgb(255,0,0)'], [b, 'rgb(0,0,255)']]) { c.globalCompositeOperation = 'copy'; c.drawImage(ctx.canvas, 0, 0); c.globalCompositeOperation = 'multiply'; c.fillStyle = col; c.fillRect(0, 0, cw, ch); }
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = 'rgb(0,255,0)'; ctx.fillRect(0, 0, W, H); ctx.globalCompositeOperation = 'lighter';
  const k = px / 540; ctx.drawImage(CA1, -W * k / 2, -H * k / 2, W * (1 + k), H * (1 + k)); ctx.drawImage(CA2, W * k / 2, H * k / 2, W * (1 - k), H * (1 - k)); ctx.restore();
}
function godRays(ctx, cam, LS, t) {
  let best = null; for (const l of LS) if (l.I > 1.1 && (!best || l.I > best.I)) best = l; if (!best) return; const sp = w2s(cam, best.p), a = clamp((best.I - 1.1) / 1.5, 0, 1) * 0.09;
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'lighter';
  for (let i = 0; i < 16; i++) { const an = hash(i + 2) * TAU + t * 0.05, L = 1600, w = 0.02 + hash(i) * 0.05; ctx.fillStyle = lg(ctx, sp[0], sp[1], sp[0] + Math.cos(an) * L, sp[1] + Math.sin(an) * L, [[0, `rgba(${best.rgb},${a})`], [1, `rgba(${best.rgb},0)`]]);
    ctx.beginPath(); ctx.moveTo(sp[0], sp[1]); ctx.lineTo(sp[0] + Math.cos(an - w) * L, sp[1] + Math.sin(an - w) * L); ctx.lineTo(sp[0] + Math.cos(an + w) * L, sp[1] + Math.sin(an + w) * L); ctx.closePath(); ctx.fill(); }
  ctx.restore();
}
function endCrack(ctx, t) { // crack across the end card leaking gold and cyan light
  const age = t - 47.25; if (age < 0) return; const g = EASE.oo(clamp(age / 0.25, 0, 1)), Rn = rng(808), P = []; let y = 1140; for (let i = 0; i <= 18; i++) { y += (Rn() - 0.5) * 34; P.push([-20 + i / 18 * (W + 40), y]); }
  const n = Math.max(2, Math.ceil(P.length * g)), Q = P.slice(0, n), pul = 0.85 + 0.15 * Math.sin(t * 6);
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (const [w, al] of [[60, 0.12], [26, 0.3], [9, 0.8], [3, 1]]) { ctx.lineWidth = w; ctx.lineJoin = 'miter'; ctx.lineCap = 'round';
    ctx.strokeStyle = lg(ctx, 0, 0, W, 0, [[0, `rgba(255,170,40,${al * pul})`], [0.45, `rgba(255,220,150,${al * pul})`], [0.55, `rgba(160,235,255,${al * pul})`], [1, `rgba(60,200,255,${al * pul})`]]); ctx.beginPath(); Q.forEach((p, k) => k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke(); }
  for (let i = 0; i < 12; i++) { const p = Q[Math.floor(hash(i) * (Q.length - 1))], up = i % 2 ? -1 : 1, c = p[0] < W / 2 ? '255,170,40' : '80,210,255', L = 260 + hash(i + 3) * 400;
    ctx.fillStyle = lg(ctx, p[0], p[1], p[0], p[1] + up * L, [[0, `rgba(${c},${0.18 * g})`], [1, `rgba(${c},0)`]]); ctx.beginPath(); ctx.moveTo(p[0] - 12, p[1]); ctx.lineTo(p[0] + 12, p[1]); ctx.lineTo(p[0] + 60 + hash(i) * 40, p[1] + up * L); ctx.lineTo(p[0] - 60 - hash(i) * 40, p[1] + up * L); ctx.closePath(); ctx.fill(); }
  if (age < 0.2) { glow(ctx, 540, 1140, 700, '255,255,255', 0.6 * (1 - age / 0.2)); }
  ctx.restore();
}

// ======================= MRBEAST vs ISHOWSPEED — TIMELINE (story seconds; hitstops/slow-mo/replays in remap6.js) =======================
export const TL = { DROP: 0.55, TALK0: 2.0, P1: 3.12, P2: 3.35, UP: 3.55, KB: 3.8, FLIP: 4.28, STORM0: 6.45, STORM1: 7.6, BARK: 7.72,
  DOLL0: 9.95, RED: 10.42, GREEN: 11.3, BONK: 11.62, LZA: 12.0, LZB: 12.65, WOOF: 13.3, DBOOM: 13.68, CASE0: 14.6, GRAB: 15.2, SLAM: 15.7,
  BAR: 17.1, GOLD: 17.88, SHIN: 18.85, BEAM0: 19.55, BEAMHIT: 19.75, LOW0: 20.35, ECU0: 21.9, ECU1: 22.8, SIUU: 23.6, SHAT: 23.86,
  SNAP: 25.15, CAR: 25.45, CART: 25.85, RAM: 27.25, A1: 27.5, A2: 27.68, A3: 27.85, CLASH: 28.4, DET: 30.35, BALL0: 30.55, BOUNCE: 31.05, KICK: 31.6, BIG: 31.9, CRATER: 32.4,
  FAKE: 32.8, OUT: 33.7, BTN: 34.6, PRESS: 35.0, TRAP: 35.15, DROP2: 35.45, SPLASH: 35.85, POP: 36.2, WIN: 36.6, CHECK0: 37.15, CHECK1: 37.6, JER0: 38.1, JER1: 38.55, HAPPY: 38.9, END: 40.8 };
const T7 = TL;
const GOLD = '255,190,40', RED = '255,50,35', MONEY = '120,255,140', SKY = '130,205,255', CHOC = '120,60,25';
Object.assign(POSES, {
  dive: { lean: 34, hd: -6, hF: [110, 20], hB: [-60, -90], fF: [70, 70], fB: [-80, 140] },
  star: { lean: 0, hd: 8, hF: [100, -110], hB: [-70, -120], fF: [84, 160], fB: [-74, 168] },
  slide: { lean: -58, hd: 24, hF: [-40, 80], hB: [-100, 30], fF: [180, 112], fB: [118, 150] },
  barkF: { lean: 28, hd: 8, hF: [-70, 50], hB: [-100, 30], fF: [100, 172], fB: [-96, 168] },
  barkUp: { lean: -10, hd: -30, hF: [-70, 50], hB: [-100, 30], fF: [80, 178], fB: [-80, 176] },
  holdOut: { lean: 6, hd: 2, hF: [118, 14], hB: [96, 26], fF: [50, 184], fB: [-50, 184] },
  grabCase: { lean: 12, hd: 4, hF: [128, 6], hB: [112, 16], fF: [60, 182], fB: [-60, 182] },
  caseUp: { lean: -14, hd: -10, hF: [10, -160], hB: [-8, -150], fF: [70, 182], fB: [-70, 182] },
  caseSlam: { lean: 34, hd: -4, hF: [160, -24], hB: [150, -14], fF: [100, 170], fB: [-96, 166] },
  drive: { lean: -10, hd: -2, hF: [90, 20], hB: [80, 30], fF: [130, 0], fB: [120, 10] },
  ride: { lean: 26, hd: -8, hF: [96, 30], hB: [86, 40], fF: [50, 182], fB: [-46, 182] },
  press: { lean: 30, hd: 14, hF: [96, 150], hB: [-20, 110], fF: [60, 182], fB: [-60, 182] },
  catch2: { lean: -6, hd: -16, hF: [70, -140], hB: [50, -134], fF: [40, 184], fB: [-40, 184] },
  holdUp: { lean: -4, hd: -10, hF: [96, -96], hB: [80, -90], fF: [40, 184], fB: [-40, 184] },
  flail: { lean: -4, hd: 10, hF: [90, -60], hB: [-80, -70], fF: [40, 184], fB: [-40, 184] },
  beamDn: { lean: 18, hd: 10, hF: [126, 40], hB: [120, 66], fF: [70, 180], fB: [-70, 180] },
  craterSit: { lean: -12, hd: 12, hF: [40, -120], hB: [-42, 112], fF: [124, 40], fB: [96, 50] },
});
const runKeys = (t0, t1, x0, x1, fc, n) => { const o = []; for (let i = 0; i <= n; i++) { const u = i / n; o.push(k(t0 + (t1 - t0) * u, i % 2 ? 'runup2' : 'runup', x0 + (x1 - x0) * u, null, fc)); } return o; };
// ---------- vehicles ----------
const CARX0 = 1200, CART0 = 25.5, CARV = 1371;
const carX = t => t < CART0 ? CARX0 : CARX0 + CARV * (t - CART0) + (t > T7.RAM ? 4000 * (t - T7.RAM) * (t - T7.RAM) : 0);
const cartX = t => t < T7.CART ? -40 : Math.min(3190, -40 + 2440 * (t - T7.CART));
const SEATY = -112, CARTY = -262;
const driveKeys = () => { const o = []; for (let t = T7.CAR; t <= T7.RAM + 0.001; t += 0.1) o.push(k(+t.toFixed(3), 'drive', carX(t) - 30, SEATY, 1, 'l')); return o; };
const cartKeys = () => { const o = []; for (let t = T7.CART + 0.1; t <= T7.RAM + 0.001; t += 0.1) o.push(k(+t.toFixed(3), ['ride', { lean: 26 + Math.sin(t * 9) * 6 }], cartX(t) - 20, CARTY, 1, 'l')); return o; };
// ======================= MRBEAST (B) =======================
const B = prep([
  k(0, 'block', 230, null, -1), k(0.5, 'block', 230), k(0.55, ['block', { lean: -16 }], 250, null, -1, 'oo'), k(0.8, ['block', { lean: -6 }], 300, null, -1, 'o'), k(1.3, 'stance', 300, null, -1, 'o'),
  k(1.95, 'stance', 300), k(2.08, 'point', 300, null, -1, 'oo'), k(2.8, 'point', 302), k(2.95, 'stance2', 285, null, -1, 'o'),
  k(3.05, 'stance2', 262), k(3.12, 'block', 264, null, -1, 'oo'), k(3.24, 'stance2', 258, null, -1, 'o'), k(3.35, 'cross', 246, null, -1, 'oo'), k(3.46, 'stance2', 250, null, -1, 'o'),
  k(3.55, 'hurt', 288, null, -1, 'oo'), k(3.68, 'stance2', 272, null, -1, 'o'), k(3.8, 'kickMid', 256, null, -1, 'oo'), k(3.97, 'stance2', 262, null, -1, 'o'), k(4.26, 'stance2', 262),
  k(4.28, 'hurtAir', 300, -300, -1, 'oo'), k(4.6, 'hurtAir', 560, -330, -1), k(4.85, 'skid', 690, null, -1, 'i'), k(5.2, 'kneel', 700, null, -1, 'o'), k(5.55, 'rise', 700), k(5.8, 'stance', 700, null, -1, 'o'),
  k(5.95, ['raise', { hB: [50, -140], hF: [30, -150] }], 700, null, -1, 'oo'), k(6.35, ['raise', { hB: [54, -144], hF: [34, -154] }], 700), k(6.45, 'throw', 690, null, -1, 'oo'), k(6.75, ['throw', { lean: 20 }], 690), k(7.4, 'aim', 700, null, -1, 'o'), k(7.7, 'aim', 700),
  k(7.78, 'hurt', 730, null, -1, 'oo'), k(7.95, 'hurtAir', 830, -220, -1, 'o'), k(8.3, 'skid', 930, null, -1, 'i'), k(8.6, 'kneel', 940, null, -1, 'o'), k(8.95, 'rise', 940), k(9.15, 'smug', 940, null, -1, 'o'),
  k(13.62, 'smug', 940), k(13.95, 'lean', 950, null, -1, 'oo'), k(14.15, 'stance', 940, null, -1, 'o'),
  ...walk(14.2, 14.6, 940, 600, -1, 0.2, 'holdOut'), k(15.15, 'holdOut', 600), k(15.25, ['holdOut', { hF: [70, 30], hB: [60, 40] }], 602, null, -1, 'o'), k(15.66, 'stance2', 600),
  k(15.7, 'hurtAir', 680, -260, -1, 'oo'), k(16.1, 'lieB', 800, -30, -1, 'i'), k(16.7, 'lieB', 800, -30, -1), k(16.95, 'kneel', 800, null, -1, 'o'),
  k(17.15, ['kneel', { hF: [44, -44] }], 800, null, -1, 'o'), k(17.3, ['kneel', { hF: [30, -58] }], 800), k(17.45, ['kneel', { hF: [44, -44] }], 800), k(17.6, ['kneel', { hF: [30, -58] }], 800), k(17.75, 'rise', 800, null, -1, 'o'),
  k(17.88, 'roar', 800, null, -1, 'oo'), k(18.5, 'roar', 800), k(18.7, 'smug', 800, null, -1, 'o'), k(19.3, 'smug', 800), k(19.45, 'beamDn', 800, null, -1, 'oo'), k(20.1, ['beamDn', { lean: 22 }], 800), k(20.45, 'smug', 800, null, -1, 'o'),
  k(23.82, 'smug', 800), k(23.86, 'hurt', 840, null, -1, 'oo'), k(24.05, 'hurtAir', 900, -200, -1, 'o'), k(24.35, 'skid', 960, null, -1, 'i'), k(24.65, 'kneel', 970, null, -1, 'o'), k(24.85, 'rise', 970), k(25.0, 'stance', 970, null, -1, 'o'),
  k(25.12, 'snap', 970, null, -1, 'oo'), k(25.44, 'snap', 970),
  ...driveKeys(),
  k(27.3, 'jump', 3690, -380, -1), k(27.45, 'block', 3670, -430, -1, 'o'), k(27.5, ['block', { lean: -14 }], 3685, -440, -1, 'oo'), k(27.6, 'tuck', 3680, -445, -1, 'o'),
  k(27.68, 'airKick', 3650, -450, -1, 'oo'), k(27.78, 'tuck', 3670, -445, -1, 'o'), k(27.85, 'hurtAir', 3760, -430, -1, 'oo'), k(28.1, 'skid', 3880, null, -1, 'i'), k(28.32, 'stance2', 3870, null, -1, 'o'),
  k(28.4, 'twin', 3870, null, -1, 'oo'), k(29.2, ['twin', { lean: -4 }], 3860), k(29.45, ['twin', { lean: 14 }], 3850, null, -1), k(30.1, ['twin', { lean: -12 }], 3890), k(30.3, ['twin', { lean: -18 }], 3900),
  k(30.35, 'hurtAir', 3960, -260, -1, 'oo'), k(30.7, 'skid', 4050, null, -1, 'i'), k(31.0, 'stance2', 4040, null, -1, 'o'), k(31.88, 'stance2', 4040),
  k(31.9, 'hurt', 4070, null, -1, 'oo'), k(32.15, 'hurtAir', 4250, -300, -1, 'o'), k(32.4, 'lieB', 4420, -30, -1, 'i'), k(33.55, 'lieB', 4420, -30, -1), k(33.75, 'rise', 4420, null, -1, 'o'),
  ...walk(33.85, 34.55, 4400, 3990, -1, 0.23, 'smug'), k(34.85, 'smug', 3990), k(35.0, 'press', 3985, null, -1, 'oo'), k(35.3, 'press', 3985), k(35.45, 'smug', 3990, null, -1, 'o'),
  ...walk(35.9, 36.5, 3990, 3730, -1, 0.2, 'stance'), k(37.0, 'stance', 3730), k(37.15, 'throw', 3725, null, -1, 'oo'), k(37.5, 'stance', 3730, null, -1, 'o'), k(37.95, 'stance', 3730),
  k(38.1, 'throw', 3725, null, -1, 'oo'), k(38.45, 'smug', 3730, null, -1, 'o'), k(39.5, ['wave', {}], 3730, null, -1, 'o'), k(40.8, ['wave', { hF: [70, -150] }], 3730),
]);
// ======================= ISHOWSPEED (S) =======================
const S = prep([
  k(0, 'dive', -40, -880, 1), k(0.5, 'dive', 60, -520, 1, 'i'), k(0.56, ['dive', { lean: 20 }], 50, -520, 1, 'oo'), k(0.75, 'tuck', -120, -650, 1, 'o'), k(1.0, 'tuck', -250, -420, 1), k(1.16, 'land', -290, null, 1, 'i'), k(1.45, 'stance2', -285, null, 1, 'o'),
  k(2.5, 'stance2', -285), k(2.62, 'roar', -285, null, 1, 'oo'), k(2.85, 'stance2', -280, null, 1, 'o'),
  k(2.95, ['crouch', { lean: 30 }], -275, null, 1, 'o'), k(3.05, 'dash', -60, null, 1, 'i'), k(3.12, 'punch', 15, null, 1, 'oo'), k(3.24, 'stance2', 10, null, 1, 'o'), k(3.35, 'duck', 5, null, 1, 'oo'), k(3.46, 'stance2', 8, null, 1, 'o'),
  k(3.55, ['punch', { hF: [150, -64], lean: 14 }], 24, null, 1, 'oo'), k(3.68, 'stance2', 18, null, 1, 'o'), k(3.8, 'block', -12, null, 1, 'oo'), k(3.95, 'stance2', -25, null, 1, 'o'),
  k(4.05, 'crouch', -22, null, 1, 'o'), k(4.15, 'jump', -12, -120, 1, 'o'), k(4.28, 'follow', 0, -230, 1, 'oo'), k(4.45, 'tuck', -50, -320, 1, 'o'), k(4.62, 'tuck', -100, -220, 1), k(4.75, 'land', -110, null, 1, 'i'), k(5.0, 'stance', -110, null, 1, 'o'),
  k(5.15, 'shrug', -110, null, 1, 'oo'), k(5.8, 'shrug', -112), k(5.95, 'stance2', -115, null, 1, 'o'),
  k(6.45, 'stance2', -115), k(6.55, 'block', -130, null, 1, 'o'), k(7.3, ['block', { lean: -8 }], -205), k(7.45, 'crouch', -205, null, 1, 'o'), k(7.6, ['roar', { hd: -30 }], -205), k(7.72, 'barkF', -195, null, 1, 'oo'), k(8.3, 'barkF', -190), k(8.5, 'stance2', -195, null, 1, 'o'),
  k(9.9, 'stance2', -195), ...runKeys(9.95, 10.22, -190, 120, 1, 3), k(10.3, 'crouch', 130, null, 1, 'o'), k(10.4, 'jump', 140, -300, 1, 'o'), k(10.47, 'star', 145, -370, 1, 'oo'), k(11.4, 'star', 145, -370, 1),
  k(11.62, 'star', 145, -245, 1, 'i'), k(11.74, 'star', 145, -245, 1), k(11.76, ['rise', { hF: [16, -76] }], 150, null, 1), k(11.95, 'stance2', 150, null, 1, 'o'),
  k(12.1, 'crouch', 152, null, 1, 'o'), k(12.2, 'jump', 160, -260, 1, 'o'), k(12.32, 'tuck', 168, -340, 1), k(12.48, 'land', 175, null, 1, 'i'), k(12.62, 'runup', 180, null, 1, 'o'),
  k(12.76, 'slide', 200, null, 1, 'o'), k(12.98, 'slide', 270, null, 1), k(13.1, 'rise', 285, null, 1, 'o'), k(13.18, 'stance2', 290, null, 1, 'o'),
  k(13.24, 'crouch', 290, null, 1, 'o'), k(13.3, 'barkUp', 295, null, 1, 'oo'), k(13.85, 'barkUp', 295), k(14.05, 'stance2', 290, null, 1, 'o'),
  k(14.95, 'stance2', 292), k(15.05, ['stance2', { hd: 14 }], 296), k(15.2, 'grabCase', 316, null, 1, 'oo'), k(15.4, 'caseUp', 300, null, 1, 'o'), k(15.6, 'caseUp', 302), k(15.7, 'caseSlam', 330, null, 1, 'oo'), k(16.0, 'caseSlam', 336), k(16.25, 'stance2', 330, null, 1, 'o'),
  k(16.4, ['shrug', {}], 330, null, 1, 'o'), k(17.0, 'stance2', 330, null, 1, 'o'), k(17.9, ['block', { lean: -10 }], 320, null, 1, 'o'), k(18.45, 'stance2', 330),
  ...runKeys(18.5, 18.78, 340, 540, 1, 3), k(18.85, 'punch', 560, null, 1, 'oo'), k(19.0, ['hurt', { hF: [60, -40] }], 545, null, 1, 'o'), k(19.25, ['hurt', { hF: [70, -30] }], 540), k(19.4, 'stance2', 420, null, 1, 'o'), k(19.6, 'block', 400, null, 1, 'o'), k(19.74, 'block', 400),
  k(19.76, 'hurtAir', 260, -320, 1, 'oo'), k(20.25, 'lieB', -120, -30, 1, 'i'), k(22.8, 'lieB', -120, -30, 1),
  k(22.9, 'kneel', -120, null, 1, 'o'), k(23.05, 'rise', -120), k(23.15, 'crouch', -120, null, 1, 'o'), k(23.32, ['jump', { hF: [104, -92] }], -100, -480, 1, 'o'), k(23.46, ['jump', { hF: [84, -4], hB: [-10, -30] }], -80, -520, 1, 'l'), k(23.6, 'siu', -60, null, 1, 'i'),
  k(24.0, ['siu', { lean: -22, hd: -34 }], -60), k(24.35, 'stance', -60, null, 1, 'o'), k(25.5, 'stance2', -55), k(25.62, 'crouch', -50, null, 1, 'o'), k(25.75, 'jump', -40, -320, 1, 'o'),
  k(T7.CART, ['ride', {}], cartX(T7.CART) - 20, CARTY, 1, 'i'), ...cartKeys(),
  k(27.3, 'jump', 3390, -400, 1), k(27.5, 'punch', 3400, -440, 1, 'oo'), k(27.6, 'tuck', 3395, -445, 1, 'o'), k(27.68, 'block', 3385, -450, 1, 'oo'), k(27.78, 'tuck', 3390, -450, 1, 'o'),
  k(27.85, 'airKick', 3405, -445, 1, 'oo'), k(28.0, 'tuck', 3385, -330, 1, 'o'), k(28.15, 'land', 3360, null, 1, 'i'), k(28.32, 'stance2', 3350, null, 1, 'o'),
  k(28.4, 'twin', 3350, null, 1, 'oo'), k(29.2, ['twin', { lean: -14 }], 3330), k(29.35, ['twin', { lean: -18 }], 3320), k(29.5, ['twin', { lean: 24 }], 3340, null, 1, 'oo'), k(30.3, ['twin', { lean: 30 }], 3360),
  k(30.35, 'hurtAir', 3260, -200, 1, 'oo'), k(30.6, 'skid', 3190, null, 1, 'i'), k(30.85, 'stance2', 3195, null, 1, 'o'),
  ...runKeys(30.9, 31.2, 3200, 3390, 1, 3), k(31.28, 'crouch', 3400, null, 1, 'o'), k(31.4, 'tuck', 3415, -430, 1, 'o'), k(31.52, 'bike', 3435, -600, 1, 'c'), k(31.6, 'bike2', 3445, -600, 1, 'oo'), k(31.85, 'tuck', 3440, -430, 1, 'o'),
  k(32.1, 'land', 3430, null, 1, 'i'), k(32.4, 'stance', 3440, null, 1, 'o'), k(32.5, 'crouch', 3440, null, 1, 'o'), k(32.6, 'jump', 3445, -200, 1, 'o'), k(32.75, 'siu', 3450, null, 1, 'i'), k(33.85, ['siu', { lean: -22, hd: -34 }], 3450),
  k(34.05, 'stance', 3450, null, 1, 'o'), k(35.12, 'stance', 3450), k(35.25, ['flail', { hd: 22 }], 3450, null, 1, 'o'), k(35.44, ['flail', { hd: 26 }], 3450, -186, 1), k(35.8, 'star', 3450, 320, 1, 'i'), k(36.15, 'star', 3450, 320, 1),
  k(36.35, ['flail', { hd: -6 }], 3450, 45, 1, 'o'), k(36.6, ['flail', { hd: 4, hF: [80, -40], hB: [-70, -50] }], 3450, 45, 1), k(37.4, ['stance2', { hF: [80, 40], hB: [60, 50] }], 3450, 45, 1),
  k(37.55, 'catch2', 3450, 45, 1, 'o'), k(37.7, 'holdUp', 3450, 45, 1, 'oo'), k(38.85, 'holdUp', 3450, 45, 1),
  k(38.95, ['holdUp', { hd: -24, lean: -12 }], 3450, 45, 1, 'oo'), k(39.15, 'holdUp', 3450, 45, 1, 'o'), k(39.3, ['holdUp', { hd: -24, lean: -12 }], 3450, 45, 1, 'oo'), k(39.5, 'holdUp', 3450, 45, 1, 'o'),
  k(39.65, ['holdUp', { hd: -24, lean: -12 }], 3450, 45, 1, 'oo'), k(39.85, 'holdUp', 3450, 45, 1, 'o'), k(40.8, 'holdUp', 3450, 45, 1),
]);
// rotations (backflips, upside-down freeze); radians, applied about the spine centre
const flipU = (t, a, b) => { const u = clamp((t - a) / (b - a), 0, 1); return u < 0.25 ? 0.4 * Math.pow(u / 0.25, 2) * 0.25 : 0.1 + 0.9 * EASE.io((u - 0.25) / 0.75); };
function rotOf(id, t) {
  if (id !== 'S') return 0;
  if (t > 0.6 && t < 1.12) return -TAU * EASE.io(clamp((t - 0.6) / 0.52, 0, 1));
  if (t > 4.14 && t < 4.74) return -TAU * flipU(t, 4.14, 4.74);
  if (t > 10.38 && t < 11.75) return -Math.PI * EASE.oo(clamp((t - 10.38) / 0.1, 0, 1));
  if (t > 12.22 && t < 12.5) return -TAU * EASE.io(clamp((t - 12.22) / 0.27, 0, 1));
  return 0;
}
const scOf = { B: t => 1.04 * (1 + 0.62 * (EASE.oo(clamp((t - 17.88) / 0.4, 0, 1)) - EASE.io(clamp((t - 23.86) / 0.3, 0, 1)))), S: () => 0.97 };
// ======================= STATE TRACKS =======================
const EX = {
  S: [[0, 'yell'], [0.56, 'shout'], [1.2, 'smirk'], [2.45, 'shock'], [2.62, 'yell'], [2.9, 'angry'], [3.12, 'shout'], [3.3, 'angry'], [3.55, 'shout'], [3.75, 'angry'], [4.28, 'yell'], [4.8, 'grin'], [5.15, 'yell'], [5.9, 'serious'],
    [6.55, 'pain'], [7.45, 'angry'], [7.6, 'yell'], [8.4, 'grin'], [9.9, 'angry'], [10.4, 'grin'], [10.47, 'shock'], [11.55, 'pain'], [11.95, 'angry'], [12.2, 'shout'], [12.5, 'grin'], [12.78, 'shout'], [13.1, 'grin'], [13.28, 'yell'], [13.9, 'grin'],
    [14.6, 'serious'], [14.95, 'grin'], [15.2, 'smirk'], [15.4, 'angry'], [15.65, 'yell'], [16.0, 'grin'], [17.9, 'shock'], [18.5, 'angry'], [18.85, 'shout'], [18.95, 'pain'], [19.55, 'shock'], [19.76, 'pain'],
    [22.85, 'angry'], [23.1, 'yell'], [24.0, 'grin'], [24.4, 'smirk'], [25.6, 'shout'], [25.95, 'yell'], [26.4, 'angry'], [27.3, 'angry'], [27.5, 'shout'], [27.7, 'angry'], [27.85, 'yell'], [28.4, 'yell'], [29.15, 'pain'], [29.45, 'yell'],
    [30.35, 'pain'], [30.85, 'angry'], [31.3, 'yell'], [32.1, 'grin'], [32.6, 'yell'], [34.05, 'shock'], [34.5, 'serious'], [35.15, 'shock'], [35.5, 'yell'], [36.3, 'shock'], [36.8, 'pain'], [37.5, 'shock'], [37.75, 'grin'], [38.55, 'shock'],
    [38.9, 'yell'], [39.1, 'grin'], [39.25, 'yell'], [39.45, 'grin'], [39.6, 'yell'], [39.8, 'grin']],
  B: [[0, 'angry'], [0.55, 'pain'], [1.0, 'grin'], [1.95, 'grin'], [2.9, 'smirk'], [3.12, 'angry'], [3.55, 'pain'], [3.7, 'angry'], [4.28, 'pain'], [5.5, 'angry'], [5.95, 'shout'], [6.5, 'grin'], [7.5, 'shock'], [7.78, 'pain'], [8.95, 'smirk'], [9.2, 'grin'],
    [10.4, 'smirk'], [13.62, 'shock'], [14.15, 'smirk'], [14.6, 'grin'], [15.3, 'shock'], [15.7, 'pain'], [16.95, 'smirk'], [17.3, 'grin'], [17.88, 'yell'], [18.6, 'grin'], [18.85, 'smirk'], [19.45, 'shout'], [20.45, 'grin'], [20.9, 'smirk'],
    [23.6, 'shock'], [23.86, 'pain'], [24.85, 'angry'], [25.1, 'grin'], [25.5, 'shout'], [26.2, 'grin'], [27.3, 'angry'], [27.5, 'shout'], [27.68, 'angry'], [27.85, 'pain'], [28.4, 'yell'], [29.2, 'grin'], [29.5, 'shock'], [30.35, 'pain'],
    [31.0, 'angry'], [31.6, 'shock'], [31.9, 'pain'], [33.75, 'smirk'], [34.3, 'grin'], [35.0, 'smirk'], [35.5, 'grin'], [37.1, 'grin'], [37.15, 'shout'], [37.5, 'grin']],
};
const GLW = { S: [[0, 0.3], [1.2, 0], [7.5, 0], [7.72, 0.8], [8.3, 0], [13.25, 0], [13.3, 0.8], [13.9, 0], [22.85, 0], [22.9, 1], [32.1, 1], [32.6, 0.6], [35.1, 0.4], [35.2, 0]],
  B: [[0, 0], [17.8, 0], [17.9, 1], [23.86, 1], [23.9, 0.2], [24.5, 0], [28.3, 0], [28.4, 0.8], [30.35, 0.8], [30.4, 0]] };
const DMG = { S: [[0, 0], [19.7, 0], [19.8, 0.5], [30.3, 0.5], [30.4, 0.7]], B: [[0, 0], [4.27, 0], [4.3, 0.3], [15.68, 0.3], [15.72, 0.6], [17.8, 0.6], [17.9, 0], [23.84, 0], [23.88, 0.5], [31.85, 0.5], [31.95, 1], [33.6, 1], [33.8, 0.35]] };
const HANDS = { B: [[0, 'fist'], [2.05, 'fist'], [5.9, 'palm'], [6.8, 'fist'], [14.2, 'fist'], [15.3, 'palm'], [15.6, 'fist'], [19.4, 'palm'], [20.4, 'fist'], [28.35, 'palm'], [30.35, 'fist'], [34.95, 'palm'], [35.4, 'fist'], [37.1, 'palm'], [37.55, 'fist'], [38.05, 'palm'], [38.5, 'fist'], [39.45, 'palm']],
  S: [[0, 'fist'], [5.1, 'palm'], [5.9, 'fist'], [28.35, 'palm'], [30.35, 'fist'], [35.2, 'palm'], [36.15, 'fist'], [36.3, 'palm'], [37.6, 'fist']] };
const TALK = [['B', 2.0, 2.85], ['B', 9.2, 9.8], ['B', 14.65, 15.15], ['B', 20.95, 21.4], ['B', 25.15, 25.42], ['B', 34.3, 34.85], ['S', 5.15, 5.75]];
const mouthT = (id, t) => { for (const [w, a, b] of TALK) if (w === id && t >= a && t <= b) return 0.45 + 0.45 * Math.sin((t - a) * 23) * Math.sin((t - a) * 9 + 1); return 0; };
const auraA = { S: t => track([[0, 0.5], [0.6, 0.5], [1.3, 0], [7.5, 0], [7.72, 0.9], [8.4, 0], [13.25, 0], [13.3, 0.7], [13.9, 0], [22.85, 0], [23.0, 0.8], [23.6, 1.3], [24.4, 0.8], [27.3, 0.7], [27.42, 0.3], [27.92, 0.3], [28.4, 1.0], [30.35, 1.2], [31.0, 0.8], [32.1, 1.0], [33.0, 0.5], [35.1, 0.3], [35.2, 0]], t),
  B: t => track([[0, 0], [5.9, 0], [6.0, 0.8], [6.6, 0.4], [7.7, 0], [17.85, 0], [17.95, 0.9], [18.6, 0.6], [19.4, 0.6], [19.6, 0.9], [20.3, 0.6], [23.86, 0.6], [23.95, 0], [28.3, 0], [28.4, 1.1], [30.35, 1.2], [30.45, 0]], t) };
const raAt = t => auraA.S(t), maAt = t => auraA.B(t);
const pantAmt = t => track([[0, 0], [20.3, 0], [20.6, 1.2], [21.9, 1.2], [22.1, 0]], t);
// ---------- aim fixes: move the attacker's root so the strike lands on the target (computed once from the raw keys) ----------
const AIMS = [
  { id: 'S', t: T7.DROP, key: 'kF', tgt: () => { const J = fRaw('B', T7.DROP).J; return add(mix(J.hF, J.hB, 0.5), [-24, -10]); }, a: 0.0, b: 0.75 },
  { id: 'S', t: T7.P1, key: 'hF', tgt: () => { const J = fRaw('B', 3.08).J; return add(mix(J.hF, J.hB, 0.5), [-16, 0]); }, a: 2.98, b: 3.24, gx: 1 },
  { id: 'S', t: T7.UP, key: 'hF', tgt: () => add(fRaw('B', 3.5).J.Hd, [-10, 30]), a: 3.44, b: 3.68, gx: 1 },
  { id: 'S', t: T7.FLIP, key: 'fF', tgt: () => add(fRaw('B', 4.24).J.Hd, [-20, 26]), a: 4.0, b: 4.7 },
  { id: 'S', t: T7.SLAM, key: 'hF', tgt: () => add(fRaw('B', T7.SLAM).J.Hd, [-70, 40]), a: 15.45, b: 16.1, gx: 1 },
  { id: 'S', t: T7.A3, key: 'fF', tgt: () => add(fRaw('B', T7.A3).J.Sp, [-30, 10]), a: 27.62, b: 28.05 },
];
const LSC = 1;
const FIG = { S: { K: S, seed: 1, who: 'S', ov: null }, B: { K: B, seed: 2, who: 'B', ov: null } };
const rotJ = (J, r) => { if (!r) return J; const c = Math.cos(r), s = Math.sin(r), p = J.Sp, R = q => [p[0] + (q[0] - p[0]) * c - (q[1] - p[1]) * s, p[1] + (q[0] - p[0]) * s + (q[1] - p[1]) * c]; const o = { ...J };
  for (const kk of ['H', 'Sh', 'ShF', 'ShB', 'HF', 'HB', 'Nk', 'Hd', 'eF', 'hF', 'eB', 'hB', 'kF', 'fF', 'kB', 'fB']) o[kk] = R(J[kk]); o.rot = r; return o; };
const fRaw = (id, t) => memo('r' + id, t, () => { const f = FIG[id], sc = scOf[id](t), S0 = motion(f.K, t, f.seed, null, 0); S0.y *= sc; const J = solve(S0, sc); return { S: S0, J, JR: rotJ(J, rotOf(id, t)) }; });
const aimD = {};
function aimOv(id) { const list = AIMS.filter(a => a.id === id); if (!list.length) return null;
  return (Sx, tt) => { for (const A of list) { if (tt < A.a || tt > A.b) continue; const key = id + A.t; if (!aimD[key]) { const r = fRaw(id, A.t).JR[A.key], g = A.tgt(); aimD[key] = [(g[0] - r[0]) / scOf[id](A.t), (g[1] - r[1]) / scOf[id](A.t)]; }
      const d = aimD[key], w = sstep(A.a, A.a + (A.t - A.a) * 0.7, tt) * (1 - sstep(A.t + (A.b - A.t) * 0.3, A.b, tt)); Sx.x += d[0] * w; if (!A.gx) Sx.y += d[1] * w; } return Sx; }; }
// v2: separation offsets so bodies don't overlap on the duck-under-cross and the mid-air exchange (root dx/dy, smooth in/out)
const SEP = [{ id: 'S', a: 3.15, b: 3.47, dx: -80, dy: 0 }, { id: 'B', a: 3.15, b: 3.47, dx: 55, dy: 0 },
  { id: 'B', a: 27.62, b: 27.84, dx: 160, dy: 0 }, { id: 'S', a: 27.62, b: 27.84, dx: -50, dy: -50 }];
function sepOv(id, base) { const L = SEP.filter(q => q.id === id); return (Sx, tt) => { if (base) Sx = base(Sx, tt) || Sx; for (const q of L) { if (tt < q.a || tt > q.b) continue; const r = (q.b - q.a) * 0.3, w = sstep(q.a, q.a + r, tt) * (1 - sstep(q.b - r, q.b, tt)); Sx.x += q.dx * w; Sx.y += q.dy * w; } return Sx; }; }
FIG.S.ov = sepOv('S', aimOv('S')); FIG.B.ov = sepOv('B', null);
const fighter = (id, t) => memo(id, t, () => { const f = FIG[id], sc = scOf[id](t), S0 = motion(f.K, t, f.seed, f.ov, id === 'S' ? pantAmt(t) : 0); S0.y *= sc; const J0 = solve(S0, sc); const rot = rotOf(id, t); return { S: S0, J: J0, JR: rotJ(J0, rot), rot }; });
const fighterS = t => fighter('S', t), fighterB = t => fighter('B', t);
const KEY = { S: fighterS, B: fighterB };
const jp = (id, t, key) => KEY[id](t).JR[key];
const visible = (id, t) => id === 'S' ? !(t > 35.78 && t < T7.POP) : true;
const ST = (id, t) => ({ who: FIG[id].who, ...exprB(EX[id], t), eyeGlow: track(GLW[id], t), dmg: track(DMG[id], t), hand: step(HANDS[id], t, 'fist'), handB: id === 'B' && t > 28.35 && t < 30.35 || id === 'S' && t > 28.35 && t < 30.35 ? 'palm' : 'fist',
  sweat: id === 'S' && (t > 10.5 && t < 11.5 || t > 20.4 && t < 21.9), rot: KEY[id](t).rot });

// ======================= CAMERA =======================
const CAM = [
  C(0, 110, -600, 1.2, 's'), C(0.54, 140, -520, 1.3), C(0.56, 20, -420, 0.75, 's'), C(1.9, 10, -380, 0.78),
  C(1.95, 300, -380, 1.5, 's'), C(2.5, 300, -390, 1.6), C(2.52, -285, -380, 1.55, 's'), C(2.9, -280, -390, 1.62),
  C(2.92, 120, -330, 1.0, 's'), C(3.48, 130, -330, 1.06), C(3.5, 170, -350, 1.3, 's'), C(4.0, 150, -350, 1.35),
  C(4.02, 160, -380, 1.0, 's'), C(4.5, 200, -380, 1.02), C(4.52, 520, -330, 1.0, 's'), C(5.05, 600, -330, 1.02),
  C(5.07, -110, -360, 1.55, 's'), C(5.88, -110, -370, 1.65),
  C(5.9, 700, -420, 1.4, 's'), C(6.42, 700, -440, 1.55), C(6.44, 150, -340, 1.0, 's'), C(7.42, 60, -340, 1.04),
  C(7.44, -190, -380, 1.6, 's'), C(7.7, -190, -380, 1.72), C(7.72, -40, -360, 1.16, 's'), C(8.35, 900, -360, 1.2),
  C(8.37, 900, -380, 1.35, 's'), C(9.9, 900, -380, 1.42),
  C(9.92, 1010, -520, 1.16, 's'), C(10.38, 1270, -1230, 1.16), C(10.4, 160, -420, 1.5, 's'), C(10.98, 160, -400, 1.7),
  C(11.0, 1250, -1250, 1.6, 's'), C(11.28, 1250, -1250, 1.75), C(11.3, 300, -500, 0.9, 's'), C(11.74, 250, -420, 0.95),
  C(11.76, 500, -560, 0.68, 's'), C(12.0, 520, -560, 0.68), C(12.02, 200, -380, 1.18, 's'), C(12.6, 210, -380, 1.2), C(12.62, 240, -330, 1.25, 's'), C(13.25, 280, -330, 1.25), C(13.27, 300, -420, 1.35, 's'), C(13.6, 320, -500, 1.25), C(13.62, 900, -560, 0.85, 's'), C(14.15, 900, -500, 0.95),
  C(14.17, 450, -350, 1.2, 's'), C(14.6, 450, -350, 1.22), C(14.62, 470, -300, 2.1, 's'), C(14.98, 470, -300, 2.2), C(15.0, 300, -390, 1.9, 's'), C(15.4, 300, -390, 2.0),
  C(15.42, 450, -340, 1.0, 's'), C(16.4, 520, -320, 1.02),
  C(16.42, 790, -330, 1.45, 's'), C(17.82, 790, -380, 1.55), C(17.84, 750, -560, 0.75, 's'), C(18.45, 750, -600, 0.72),
  C(18.47, 640, -560, 0.66, 's'), C(19.3, 640, -560, 0.68), C(19.32, 560, -520, 0.8, 's'), C(20.3, 450, -500, 0.82),
  C(20.35, -110, -260, 1.35, 's'), C(21.1, -110, -270, 1.42), C(21.12, 700, -650, 0.8, 's'), C(21.88, 700, -680, 0.82),
  C(22.8, -110, -300, 1.3, 's'), C(23.25, -90, -420, 1.2), C(23.27, 250, -420, 0.85, 's'), C(23.84, 300, -420, 0.85), C(23.86, 800, -420, 1.15, 's'), C(24.6, 900, -380, 1.2),
  C(24.62, 1060, -360, 1.2, 's'), C(25.43, 1080, -360, 1.22),
  C(25.45, carX(25.45) - 60, -330, 1.35, 's'), C(25.83, carX(25.83) + 40, -330, 1.4), C(25.85, 120, -380, 1.3, 's'), C(26.35, cartX(26.35) + 40, -400, 1.3),
  C(26.37, cartX(26.37) + 120, -360, 1.16, 's'), C(26.78, cartX(26.78) + 120, -360, 1.18), C(26.8, carX(26.8) - 140, -360, 1.16, 's'), C(27.23, carX(27.23) - 140, -360, 1.18),
  C(27.25, 3520, -520, 1.15, 's'), C(28.12, 3550, -480, 1.15),
  C(28.14, 3610, -420, 0.8, 's'), C(28.9, 3610, -420, 0.82), C(28.92, 3330, -360, 1.45, 's'), C(29.3, 3330, -360, 1.6), C(29.32, 3880, -380, 1.45, 's'), C(29.68, 3880, -380, 1.6),
  C(29.7, 3610, -420, 0.78, 's'), C(30.33, 3610, -420, 0.8),
  C(30.35, 3610, -400, 0.85, 's'), C(31.38, 3560, -440, 0.85), C(31.4, 3600, -500, 0.85, 's'), C(31.9, 3700, -500, 0.86),
  C(31.92, 4200, -380, 0.95, 's'), C(32.45, 4300, -350, 1.0), C(32.47, 3450, -380, 1.3, 's'), C(33.68, 3450, -390, 1.38),
  C(33.7, 4200, -400, 1.0, 's'), C(34.55, 4050, -380, 1.05), C(34.57, 3990, -360, 1.35, 's'), C(34.97, 3990, -360, 1.4), C(34.99, 3895, -260, 2.4, 's'), C(35.13, 3895, -260, 2.6),
  C(35.15, 3470, -140, 1.25, 's'), C(35.84, 3470, -130, 1.3), C(35.86, 3600, -380, 0.9, 's'), C(36.55, 3590, -360, 0.92),
  C(36.57, 3590, -330, 1.0, 's'), C(38.85, 3590, -340, 1.04), C(38.87, 3470, -200, 1.55, 's'), C(40.8, 3470, -205, 1.65),
];
const WHIPS = [[2.52, -1], [4.52, 1], [6.44, -1], [8.37, 1], [13.62, 1], [21.12, 1], [23.86, 1], [25.85, -1], [29.32, 1], [31.92, 1], [33.7, 1]];
const whipOff = t => { let o = 0, v = 0; for (const [c, d] of WHIPS) { const a = t - c; if (a > -0.1 && a < 0) { const u = (a + 0.1) / 0.1; o += d * u * u * u; v = Math.max(v, u * u); } else if (a >= 0 && a < 0.12) { const u = a / 0.12; o -= d * Math.pow(1 - u, 3); v = Math.max(v, (1 - u) * (1 - u)); } } return [o, v]; };
const SHAKE = [[0.55, 60, 0.9], [3.12, 10, 0.15], [3.35, 10, 0.15], [3.55, 18, 0.3], [3.8, 12, 0.2], [4.28, 30, 0.5], [4.85, 14, 0.3], [6.45, 8, 1.1], [7.72, 50, 0.9], [9.95, 22, 0.6], [10.42, 10, 0.3], [11.62, 18, 0.3],
  [12.27, 10, 0.4], [12.87, 10, 0.4], [13.68, 45, 0.7], [13.95, 30, 0.5], [15.7, 30, 0.5], [16.1, 16, 0.4], [17.88, 40, 1.0], [18.85, 8, 0.2], [19.55, 20, 0.4], [19.75, 60, 1.0], [23.6, 80, 1.1], [23.86, 40, 0.6],
  [25.15, 18, 0.4], [27.25, 30, 0.4], [27.5, 12, 0.15], [27.68, 12, 0.15], [27.85, 26, 0.3], [28.1, 18, 0.3], [28.45, 7, 1.9], [30.35, 90, 0.9], [31.05, 8, 0.2], [31.6, 30, 0.3], [31.9, 60, 0.6], [32.4, 70, 1.0],
  [35.0, 10, 0.2], [35.15, 18, 0.3], [35.85, 30, 0.5], [36.2, 14, 0.3], [36.6, 20, 0.4]];
const FLASH = [[0.55, 0.3, 0.2, '255,200,120'], [4.28, 0.3, 0.2], [7.72, 0.45, 0.25, '255,90,70'], [10.42, 0.35, 0.3, '255,40,40'], [11.3, 0.3, 0.25, '80,255,120'], [13.68, 0.5, 0.3, '255,200,140'], [15.7, 0.4, 0.2, '140,255,160'],
  [17.88, 0.6, 0.35, '255,220,90'], [19.75, 0.55, 0.3, '255,220,90'], [23.6, 0.35, 0.2, '255,120,60'], [25.15, 0.35, 0.25, '255,220,90'], [30.35, 0.3, 0.15, '255,250,240'], [32.4, 0.45, 0.25, '255,220,160'], [35.15, 0.3, 0.2, '255,60,60'], [36.6, 0.3, 0.2, '255,210,90']];
const IMPACT = [0.55, 3.12, 3.55, 4.28, 7.72, 13.68, 15.7, 17.88, 19.75, 23.6, 23.86, 27.5, 27.68, 27.85, 30.35, 31.6, 31.9, 32.4, 35.15];
const IFMAP = { 0.55: ['inv', 6], 4.28: ['bw', 5], 7.72: ['red', 6], 15.7: ['green', 5], 19.75: ['gold', 7], 23.6: ['bw', 6], 30.35: ['inv', 4], 31.9: ['spark', 12] };
const HSAMP = { 0.55: 30, 3.12: 8, 3.55: 14, 3.8: 8, 4.28: 22, 7.72: 30, 11.62: 10, 13.68: 26, 15.7: 26, 17.88: 20, 19.75: 32, 23.6: 34, 27.5: 8, 27.68: 8, 27.85: 16, 30.35: 30, 31.9: 36, 32.4: 26 };
const DECALS = [{ t: 0.55, x: 240, s: 1.0, seed: 1 }, { t: 23.6, x: -60, s: 1.5, seed: 3 }, { t: 32.4, x: 4420, s: 1.8, seed: 4 }];
const FISS = [[0.55, 240, 1.1, 1, GOLD, 0.5], [7.72, -195, 0.8, 2, RED, 0.6], [17.88, 800, 1.2, 3, GOLD, 0.8], [19.75, 300, 1.2, 4, GOLD, 0.5], [23.6, -60, 1.7, 5, RED], [28.45, 3350, 1.0, 6, RED, 1.0], [28.45, 3870, 1.0, 7, GOLD, 1.0], [32.4, 4420, 2.0, 8, '255,200,120']];
const ROCKS = [[0.55, 240, 0.9, 2, 14, 'fling', GOLD], [17.88, 800, 1.2, 3, 16, 'lift', GOLD, 700, 1.6], [19.75, 280, 1.2, 1, 18, 'fling', GOLD], [23.6, -60, 1.7, 4, 26, 'fling', RED], [28.5, 3600, 1.3, 5, 20, 'lift', '255,240,200', 900, 2.0], [32.4, 4420, 1.6, 6, 24, 'fling', '255,200,140']];
const HITS = [[3.12, 'S', 'hF', 0.7, RED], [3.55, 'S', 'hF', 1.0, RED], [3.8, 'B', 'fF', 0.7, SKY], [4.28, 'S', 'fF', 1.3, RED], [18.85, 'S', 'hF', 0.6, '255,255,255'], [27.5, 'S', 'hF', 0.8, RED], [27.68, 'B', 'fF', 0.8, GOLD], [27.85, 'S', 'fF', 1.2, RED]];
const SLAMS = [[0.55, 240, 1.4, GOLD], [4.85, 690, 0.5, SKY], [7.72, -195, 1.6, RED], [8.3, 930, 0.6, SKY], [11.62, 145, 0.6, '255,255,255'], [13.95, 1080, 1.0, '255,200,140'], [16.1, 800, 0.8, MONEY], [17.88, 800, 2.0, GOLD], [19.75, 300, 1.6, GOLD],
  [23.6, -60, 3.2, '255,120,60'], [24.35, 960, 0.8, GOLD], [27.25, 3300, 1.2, '255,200,100'], [28.1, 3880, 0.8, GOLD], [28.15, 3360, 0.6, RED], [30.35, 3600, 3.0, '255,220,140'], [31.9, 4040, 2.2, RED], [32.4, 4420, 2.2, '255,255,255'], [32.75, 3450, 1.2, RED], [35.85, 3450, 1.3, CHOC]];
const DUSTS = [[0.55, 240, 1.3, 1], [1.16, -290, 0.6, 2], [4.85, 690, 0.7, 3], [8.3, 930, 0.7, 4], [11.62, 145, 0.7, 5], [13.95, 1080, 1.0, 6], [16.1, 800, 0.8, 7], [17.88, 800, 1.4, 8], [20.25, -120, 1.0, 9], [23.6, -60, 2.0, 10],
  [24.35, 960, 0.8, 11], [27.3, 3200, 1.0, 12], [28.1, 3880, 0.8, 13], [28.15, 3360, 0.7, 14], [30.7, 4050, 0.8, 15], [30.6, 3190, 0.8, 16], [32.4, 4420, 1.6, 17], [32.75, 3450, 0.8, 18], [33.75, 4400, 1.0, 19]];
const CRATERS = [[0.55, 240, 0.8, 2], [23.6, -60, 1.3, 3], [32.4, 4420, 1.7, 4]];
const TRAILS = [[3.0, 3.13, 'S', 'hF', '255,120,80'], [3.45, 3.56, 'S', 'hF', '255,120,80'], [3.7, 3.81, 'B', 'fF', '120,190,255'], [27.4, 27.51, 'S', 'hF', '255,120,80'], [27.6, 27.69, 'B', 'fF', '255,210,90'], [27.78, 27.86, 'S', 'fF', '255,120,80'], [31.45, 31.62, 'S', 'fF', '255,150,60']];
const GSMOKE = [[0.55, 240, 0.6], [23.6, -60, 1.0], [30.35, 3600, 0.8], [32.4, 4420, 0.9], [35.85, 3450, 0.3]];
const SPEED = [[0.0, 0.55, 0.9, '255,220,170'], [3.0, 3.12, 0.6, '255,220,170'], [6.45, 7.4, 0.5, '170,255,180'], [7.72, 8.1, 0.9, '255,120,100'], [9.95, 10.3, 0.4, '255,255,255'], [17.88, 18.3, 0.8, '255,230,140'],
  [19.55, 19.75, 0.7, '255,230,140'], [23.32, 23.6, 0.8, '255,160,120'], [23.6, 24.0, 1, '255,230,200'], [25.45, 27.25, 0.55, '255,255,255'], [28.45, 30.3, 0.35, '255,255,255'], [31.0, 31.6, 0.8, '255,255,255'], [31.6, 31.9, 1, '255,220,160']];
const RINGS = [[0.55, [240, -380], 1.4, 0.6], [4.28, 'flip', 1.0, 0.4], [7.72, 'bark', 1.6, 0.7], [13.68, 'dhead', 1.4, 0.6], [15.7, [530, -400], 1.0, 0.45], [17.88, [800, -400], 1.8, 0.8], [19.75, [300, -300], 1.6, 0.6], [23.6, [-60, -100], 2.6, 0.9],
  [30.35, 'cl', 2.6, 0.8], [31.9, 'big', 1.8, 0.6], [32.4, [4420, -60], 2.0, 0.8]];
const FLARES = [[0.55, [240, -380], 1.0, '255,210,140', 0.5], [7.72, 'bark', 1.2, '255,90,70', 0.6], [17.88, [800, -500], 1.6, '255,220,90', 0.9], [19.75, [300, -300], 1.2, '255,220,90', 0.7], [23.6, [-60, -100], 1.4, '255,120,60', 0.8], [30.35, 'cl', 1.4, '255,240,220', 0.8], [31.9, 'big', 1.6, '255,170,90', 0.8]];
const DUTCH = { 0: -0.06, 0.56: 0.04, 1.95: -0.05, 2.52: 0.06, 3.5: -0.05, 4.02: 0.05, 5.07: -0.06, 5.9: 0.07, 7.44: -0.06, 8.37: 0.05, 10.4: -0.07, 11.0: 0.05, 13.27: -0.05, 14.62: 0.06, 15.0: -0.06, 16.42: 0.05, 17.84: -0.08, 18.47: 0.05,
  20.35: -0.06, 21.12: 0.06, 22.8: -0.05, 23.86: 0.06, 25.45: -0.05, 25.85: 0.06, 27.25: -0.05, 28.92: 0.06, 29.32: -0.06, 31.92: 0.05, 32.47: -0.04, 34.57: 0.05, 34.99: -0.07, 35.15: 0.04, 38.87: -0.03 };
const DOLLX = 1250;
const POI = [[0, 0.54, -150, -1000, 380, 0], [9.92, 10.38, DOLLX - 300, -1550, DOLLX + 300, 0], [11.76, 12.0, -50, -1550, DOLLX + 300, 0], [13.62, 14.15, 800, -600, 1300, 0], [17.84, 18.45, 600, -1000, 1000, 0], [18.47, 19.3, 420, -1080, 1050, 0], [19.32, 20.3, 150, -1000, 1000, 0],
  [21.12, 21.88, 550, -1000, 1000, 0], [23.27, 23.84, -200, -600, 900, 0], [26.37, 27.23, -1, -1, -1, -2], [28.14, 28.9, 3250, -650, 3970, 0], [29.7, 30.33, 3250, -650, 3970, 0], [30.35, 31.38, 3150, -700, 4080, 0], [31.4, 31.9, 3350, -760, 4080, 0],
  [33.7, 34.55, 3950, -500, 4450, 0], [35.86, 36.55, 3300, -500, 3800, 0]];
const SPECIAL = [[21.9, 22.8, 'ecu']];
const CUTS = CAM.filter(c => c[2] === 's').map(c => c[0]);
const BOUNDS = [...CUTS.map(s2o), ...SEG_BOUNDS, ...SPECIAL.map(s => s2o(s[0])), ...SPECIAL.map(s => s2o(s[1]))].sort((a, b) => a - b);
export function subT(tf, o) { let t = Math.max(0, tf + o); for (const b of BOUNDS) { if (tf < b && t >= b) t = b - 1e-4; if (t < b && tf >= b) t = b; } return t; }
const shotOf = t => { let s = 0; for (const c of CUTS) if (c <= t + 1e-9) s = c; return s; };
const bbR = (id, t) => { const F0 = KEY[id](t); const b = bboxJ(F0.J, 1.15); if (!F0.rot) return b; const c = F0.J.Sp, r = F0.rot, cs = Math.cos(r), sn = Math.sin(r); let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const [x, y] of [[b[0], b[1]], [b[2], b[1]], [b[0], b[3]], [b[2], b[3]]]) { const X = c[0] + (x - c[0]) * cs - (y - c[1]) * sn, Y = c[1] + (x - c[0]) * sn + (y - c[1]) * cs; x0 = Math.min(x0, X); x1 = Math.max(x1, X); y0 = Math.min(y0, Y); y1 = Math.max(y1, Y); } return [x0, y0, x1, y1]; };
function subjects(t) { const o = []; for (const id of ['S', 'B']) if (visible(id, t)) o.push(bbR(id, t));
  for (const [a, b, x0, y0, x1, y1] of POI) if (t >= a && t <= b) { if (y1 === -2) { const cx = carX(t), cc = cartX(t); o.push([Math.min(cx, cc) - 220, -420, Math.max(cx, cc) + 300, 0, 0]); } else o.push([x0, y0, x1, y1, 0]); } return o; }
function camRaw(t) {
  const c = track(CAM, t), z1 = c[2] * 1.8; let x = c[0], y = c[1], z = z1;
  if (c[2] >= 1.157) return { x, y, z: c[2] * 1.34 * 1.12 };
  const vx0 = c[0] - 540 / z1, vx1 = c[0] + 540 / z1, vy0 = c[1] - 1150 / z1, vy1 = c[1] + 770 / z1;
  let U = null; for (const b of subjects(t)) { const ix = Math.max(0, Math.min(b[2], vx1) - Math.max(b[0], vx0)), iy = Math.max(0, Math.min(b[3], vy1) - Math.max(b[1], vy0)); const fr = ix * iy / ((b[2] - b[0]) * (b[3] - b[1]));
    if (fr > (b[4] != null ? b[4] : 0.02)) U = U ? [Math.min(U[0], b[0]), Math.min(U[1], b[1]), Math.max(U[2], b[2]), Math.max(U[3], b[3])] : b.slice(0, 4); }
  if (!U) return { x, y, z: z1 * 1.12 };
  const zf = Math.min((SAFE[2] - SAFE[0]) / (U[2] - U[0]), (SAFE[3] - SAFE[1]) / (U[3] - U[1]));
  z = clamp(Math.min(z1 * 1.45, zf), z1 * 0.5, 3.4);
  const ux = (U[0] + U[2]) / 2, uy = (U[1] + U[3]) / 2; x = lerp(x, ux, 0.55); y = lerp(y, uy + 120 / z, 0.45);
  const xlo = U[2] - (SAFE[2] - 540) / z, xhi = U[0] + (540 - SAFE[0]) / z; x = xlo > xhi ? (xlo + xhi) / 2 : clamp(x, xlo, xhi);
  const ylo = U[3] - (SAFE[3] - 1150) / z, yhi = U[1] + (1150 - SAFE[1]) / z; y = ylo > yhi ? (ylo + yhi) / 2 : clamp(y, ylo, yhi);
  return { x, y, z };
}
let HSK = 0;
const FOLLOW = [[25.45, 25.85, t => carX(t) - 50, 1], [25.85, 26.37, t => cartX(t) + 90, 1], [26.37, 26.8, t => cartX(t) + 120, 1], [26.8, 27.25, t => carX(t) - 140, 1]];
const bigPt = () => fighterB(T7.BIG).J.Sp;
const SLOWZ = [[4.18, 4.28], [19.6, 19.75], [23.45, 23.6], [31.42, 31.6]];
function camAt(t) {
  if (CAMTAG === 'low' || CAMTAG === 'pov') { const c = bigPt(), lo = CAMTAG === 'low';
    const z = lo ? 1.7 : 2.6 + (t - 31.7) * 2, rot = lo ? -0.16 : 0.12; const sx = noise1(TOUT * 40) * HSK, sy = noise1(TOUT * 43 + 3) * HSK;
    return { x: (lo ? c[0] - 180 : c[0] - 60) + sx / z, y: (lo ? c[1] + 60 : c[1] - 10) + sy / z, z, q: HSK, rot }; }
  const s0 = shotOf(t), u = (t - s0) / CDT, n = Math.floor(u), f = u - n; const a = camSmooth(s0 + n * CDT), b = shotOf(s0 + (n + 1) * CDT) === s0 ? camSmooth(s0 + (n + 1) * CDT) : a;
  let x = lerp(a.x, b.x, f), y = lerp(a.y, b.y, f), z = Math.exp(lerp(a.lz, b.lz, f));
  let sx = 0, sy = 0; for (const [t0, A, d] of SHAKE) { if (t < t0 || t > t0 + d) continue; const uu = (t - t0) / d, amp = A * (1 - uu) * (1 - uu); sx += noise1(t * 40 + t0) * amp; sy += noise1(t * 43 + t0 * 3) * amp; }
  sx += noise1(TOUT * 47) * HSK; sy += noise1(TOUT * 51 + 7) * HSK * 0.7;
  let push = 0, roll = 0; for (const ti of IMPACT) { const ag = t - ti; if (ag < -0.12 || ag > 1.2) continue; push += ag < 0 ? -0.025 * Math.sin((ag + 0.12) / 0.12 * Math.PI) : 0.09 * Math.exp(-ag * 5) * (1 - Math.exp(-ag * 60)); if (ag > 0) roll += 0.03 * Math.exp(-ag * 4) * Math.sin(ag * 22); }
  for (const [a0, b0] of SLOWZ) if (t > a0 && t < b0) push += 0.12 * EASE.i((t - a0) / (b0 - a0)); // slow-mo crash-in
  if (CAMTAG === 'hs') push += 0.05;
  z *= 1 + push; const rot = (DUTCH[s0] || 0) + roll + noise1(t * 0.7 + 3) * 0.006;
  for (const [a0, b0, fx, w0] of FOLLOW) if (t >= a0 && t < b0) x = lerp(x, fx(t), w0);
  const [wo] = whipOff(t); x += wo * 1500 / z;
  return { x: x + sx / z, y: y + sy / z + noise1(t * 0.9) * 3, z, q: Math.hypot(sx, sy), rot };
}
// ======================= PROPS / PATHS =======================
const arc = (a, b, u, h) => { const p = mix(a, b, u); return [p[0], p[1] - h * Math.sin(u * Math.PI)]; };
const mouthPt = (id, t) => { const F0 = KEY[id](t), J = F0.JR; const fc = F0.J.fc; const d = norm(sub(J.Hd, J.Nk)); return add(add(J.Hd, mul(d, 10)), [fc * 44 * Math.cos(F0.rot || 0), 18]); };
const barkAng = 0;
const dollRise = t => clamp((t - T7.DOLL0) / 0.45, 0, 1);
const dollFace = t => t < T7.RED - 0.05 ? 0 : t < T7.GREEN ? EASE.io(clamp((t - (T7.RED - 0.05)) / 0.1, 0, 1)) : t < 11.95 ? 1 - EASE.io(clamp((t - T7.GREEN) / 0.1, 0, 1)) : EASE.io(clamp((t - 11.95) / 0.1, 0, 1));
const dollEye = t => t < T7.RED ? 0 : t < T7.GREEN ? 0.9 : t < 11.95 ? 0 : t < T7.DBOOM ? 1 : 0;
const dollHead = t => { if (t < T7.DBOOM) return null; const u = clamp((t - T7.DBOOM) / 0.4, 0, 1), dx = -170 * u, dy = lerp(0, 1070, u * u) - 500 * Math.sin(u * Math.PI); const b = t > T7.DBOOM + 0.4 ? Math.max(0, Math.sin((t - T7.DBOOM - 0.4) * 14)) * 60 * Math.exp(-(t - T7.DBOOM - 0.4) * 5) : 0; return [dx - (t > T7.DBOOM + 0.4 ? (t - T7.DBOOM - 0.4) * 80 : 0), dy - b, u * 5 + (t > T7.DBOOM + 0.4 ? (t - T7.DBOOM - 0.4) * 3 : 0)]; };
const dollA = t => 1 - clamp((t - 14.2) / 0.35, 0, 1);
const dollBroken = t => clamp((t - T7.DBOOM) / 0.5, 0, 1);
const EYES = () => Q.dollEyes(DOLLX, 1, 1);
const lzA = t => { const u = clamp((t - T7.LZA) / 0.55, 0, 1); return [lerp(900, -600, u), -20]; };
const lzB = t => { const u = clamp((t - T7.LZB) / 0.45, 0, 1); return [lerp(900, -500, u), -340]; };
const rayGround = (e, p) => { const d = sub(p, e); if (d[1] <= 0) return add(p, mul(norm(d), 600)); const k2 = (0 - e[1]) / d[1]; return add(e, mul(d, Math.max(1, k2))); };
// briefcase: held by B, grabbed by S, slammed into B's face
const casePos = t => { if (t < T7.GRAB) { const J = fighterB(t).J; return [add(J.hF, [-30 * J.fc * -1 + 0, 6]), 0.12 * Math.sin(t * 3), t > T7.CASE0 ? clamp((t - T7.CASE0) / 0.15, 0, 1) : 0];
  } const J = fighterS(t).J; const p = add(J.hF, [20, -6]); const r = t < 15.4 ? 0 : t < T7.SLAM ? -0.4 - 0.3 * Math.sin(t * 20) : 0.5; return [p, r, t < 15.3 ? 1 : 0]; };
// chocolate bar in B's hand
const barPos = t => { const J = fighterB(t).J; return [add(J.hF, [-14, 72]), 0.3]; };
const barBites = t => (t > 17.3 ? 1 : 0) + (t > 17.6 ? 1 : 0) + (t > 17.75 ? 1 : 0);
// gold beam (giant) and clash beams
const handMidR = J => mix(J.hF, J.hB, 0.5);
const gbeam0 = t => add(handMidR(fighterB(t).J), [-30, 10]), gbeamHit = () => fighterS(T7.BEAMHIT).J.Sp;
const beamS0 = t => add(handMidR(fighterS(t).J), [22, 0]), beamB0 = t => add(handMidR(fighterB(t).J), [-22, 0]);
const CLX = [[28.4, 3610], [28.9, 3600], [29.2, 3520], [29.4, 3470], [29.5, 3480], [30.0, 3680], [30.3, 3760], [30.35, 3760]];
function clashAt(t) { const x = track(CLX, t), a = beamS0(t), b = beamB0(t), u = clamp((x - a[0]) / (b[0] - a[0]), 0.05, 0.95); return [x, lerp(a[1], b[1], u) + Math.sin(t * 30) * 4]; }
// football for the bicycle kick
const kickPt = () => { const f = fighterS(T7.KICK).JR.fF; return [f[0] + 10, f[1] - 4]; };
function ballP(t) { if (t < T7.BALL0) return null; const g = [3470, -26];
  if (t < T7.BOUNCE) { const u = (t - T7.BALL0) / (T7.BOUNCE - T7.BALL0); return [lerp(3560, g[0], u), lerp(-1500, g[1], u * u)]; }
  const P = kickPt(); if (t < T7.KICK) return arc(g, P, (t - T7.BOUNCE) / (T7.KICK - T7.BOUNCE), 320);
  const u = clamp((t - T7.KICK) / (T7.BIG - T7.KICK), 0, 1); return mix(P, bigPt(), EASE.i(u)); }
const checkP = t => { const a = add(fighterB(T7.CHECK0).J.hF, [-20, -20]), b = add(handMidR(fighterS(T7.CHECK1 + 0.1).J), [10, -66]); if (t < T7.CHECK0) return null; if (t < T7.CHECK1) { const u = (t - T7.CHECK0) / (T7.CHECK1 - T7.CHECK0); return [arc(a, b, u, 260), u * 6.28 * 1.5]; } return [add(handMidR(fighterS(t).J), [10, -66]), 0]; };
const jerP = t => { const a = add(fighterB(T7.JER0).J.hF, [-20, -20]), b = add(fighterS(T7.JER1).J.Sh, [-100, 16]); if (t < T7.JER0) return null; if (t < T7.JER1) { const u = (t - T7.JER0) / (T7.JER1 - T7.JER0); return [arc(a, b, u, 300), u * 9]; } return [add(fighterS(t).J.Sh, [-100, 16]), -0.9 + 0.1 * Math.sin(t * 3)]; };
const PITX = 3450;
const ptOf = (p, t) => p === 'cl' ? clashAt(Math.min(t, T7.DET - 0.01)) : p === 'big' ? bigPt() : p === 'bark' ? mouthPt('S', T7.BARK) : p === 'flip' ? jp('S', T7.FLIP, 'fF') : p === 'dhead' ? [DOLLX - 170, -1270] : p;
// ---------- shared drawing helpers ----------
function skyCrack(ctx, sp, age, rgb, seed, s = 1) { if (age < 0 || age > 1.6) return; const g = clamp(age / 0.14, 0, 1), a = 1 - clamp((age - 0.9) / 0.7, 0, 1); const Rn = rng(seed), segs = [];
  const grow = (p, dir, len, depth) => { let q = p; const pts = [p]; const n = 7; for (let i = 0; i < n; i++) { dir += (Rn() - 0.5) * 0.9; q = add(q, [Math.cos(dir) * len / n, Math.sin(dir) * len / n]); pts.push(q); if (depth < 2 && Rn() < 0.35) grow(q, dir + (Rn() - 0.5) * 1.6, len * 0.5, depth + 1); } segs.push([pts, depth]); };
  for (let k2 = 0; k2 < 5; k2++) grow(sp, -Math.PI / 2 + (k2 - 2) * 0.55 + (Rn() - 0.5) * 0.3, (700 + Rn() * 600) * s, 0);
  ctx.save(); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  const path = (pts) => { const m = Math.max(2, Math.ceil(pts.length * g)); ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < m; i++) ctx.lineTo(pts[i][0], pts[i][1]); };
  for (const [pts, d] of segs) { path(pts); ctx.strokeStyle = `rgba(0,0,10,${0.55 * a})`; ctx.lineWidth = (14 - d * 4) * s; ctx.stroke(); }
  ctx.globalCompositeOperation = 'lighter';
  for (const [pts, d] of segs) { path(pts); ctx.strokeStyle = `rgba(${rgb},${0.45 * a})`; ctx.lineWidth = (26 - d * 7) * s; ctx.stroke(); path(pts); ctx.strokeStyle = `rgba(255,255,255,${0.95 * a})`; ctx.lineWidth = (4.5 - d) * s; ctx.stroke(); }
  ctx.restore(); }
function confetti(ctx, age) { if (age < 0) return; const COL = ['#ffd34a', '#ffe9a0', '#f2b21c', '#ffffff', '#e0182d', '#2a7de1', '#6fd27c'];
  ctx.save(); for (let i = 0; i < 280; i++) { const sp = 260 + hash(i * 3) * 360, y = -60 - hash(i * 5 + 1) * 1500 + age * sp, x = hash(i * 7 + 2) * (W + 200) - 100 + Math.sin(age * (2 + hash(i)) + i) * 50; if (y > H + 40 || y < -60) continue;
    if (i % 11 === 0) { $.bill(ctx, x, y, 1.6, age * 3 + i, Math.cos(age * 8 + i), 1); continue; }
    if (i % 17 === 0) { $.coin(ctx, x, y, 18, age * 12 + i, 1); continue; }
    const fl = Math.cos(age * (6 + hash(i + 3) * 8) + i); ctx.save(); ctx.translate(x, y); ctx.rotate(age * 3 + i); ctx.scale(1, Math.max(0.15, Math.abs(fl))); ctx.fillStyle = COL[i % COL.length]; ctx.fillRect(-14, -7, 28, 14); ctx.fillStyle = 'rgba(0,0,0,.25)'; if (fl < 0) ctx.fillRect(-14, -7, 28, 14); ctx.restore(); }
  ctx.restore(); }
function say(ctx, lines, x, y, size, fill, grgb, age, maxW = 470, rot = -0.04, dur = 99) { if (age < 0 || age > dur) return; const u = EASE.oo(clamp(age / 0.14, 0, 1)), out = clamp((dur - age) / 0.15, 0, 1); ctx.save(); ctx.font = `${size}px MB`; const mw = Math.max(...lines.map(l => ctx.measureText(l).width)), fit = Math.min(1, maxW / mw);
  ctx.translate(x, y); ctx.rotate(rot); ctx.scale(fit * lerp(1.4, 1, u), fit * lerp(1.4, 1, u)); ctx.globalAlpha = u * out; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
  lines.forEach((l, i) => { const yy = (i - (lines.length - 1) / 2) * size * 1.05; ctx.fillStyle = 'rgba(0,0,6,.85)'; ctx.fillText(l, size * 0.06, yy + size * 0.09); ctx.shadowColor = `rgba(${grgb},1)`; ctx.shadowBlur = size * 0.5; ctx.lineWidth = size * 0.18; ctx.strokeStyle = INK; ctx.strokeText(l, 0, yy); ctx.shadowBlur = 0;
    ctx.fillStyle = lg(ctx, 0, yy - size / 2, 0, yy + size / 2, [[0, '#ffffff'], [1, fill]]); ctx.fillText(l, 0, yy); }); ctx.restore(); }

// ======================= LIGHTS =======================
function lightsAt(t, FT) {
  const L0 = []; const A = (p, rgb, I, Rr = 600) => { if (I > 0.01) L0.push({ p, rgb, I, R: Rr }); };
  if (visible('S', t)) A(FT.S.J.Sp, '255,70,40', auraA.S(t) * 0.8, 560); A(FT.B.J.Sp, '255,200,60', auraA.B(t) * 0.75, 560 * scOf.B(t));
  if (t > T7.DOLL0 && t < 14.4) { const e = dollEye(t); if (e > 0) for (const p of EYES()) A(p, '255,40,30', 1.0 * e, 700); }
  if (t > T7.LZA && t < T7.LZA + 0.6) A(lzA(t), '255,40,30', 1.2, 600); if (t > T7.LZB && t < T7.LZB + 0.5) A(lzB(t), '255,40,30', 1.2, 600);
  if (t > T7.CASE0 && t < T7.GRAB) A(casePos(t)[0], '255,220,90', 0.9, 450);
  if (t > T7.BEAM0 && t < 20.3) { A(gbeam0(t), GOLD, 1.4, 800); A(gbeamHit(), GOLD, 1.2, 800); }
  if (t > T7.CLASH && t < T7.DET) { const c = clashAt(t); A(add(c, [-60, 0]), RED, 1.9, 1000); A(add(c, [60, 0]), GOLD, 1.4, 1000); }
  if (t > T7.BALL0 && t < T7.BIG) { const b = ballP(t); if (b) A(b, '255,140,40', 1.2, 700); }
  if (t > T7.BTN && t < 36.0) A([3895, -200], '255,40,40', 0.7, 400);
  if (t > T7.WIN) A([3600, -900], '255,210,120', 0.8, 1200);
  for (const [t0, x, s, , rgb, sp] of FISS) { const ag = t - t0; if (ag > 0) A([x, -10], rgb, 0.5 * s * clamp(1 - (ag - (sp || 0.35)) / 3.5, 0.15, 1) * clamp(ag / 0.2, 0, 1), 520 * s); }
  for (const [t0, p, rgb, s, d] of [[T7.DROP, [240, -380], '255,210,140', 1.2, 0.6], [T7.BARK, 'bark', RED, 1.3, 0.7], [T7.DBOOM, 'dhead', '255,200,140', 1.5, 0.8], [T7.GOLD, [800, -500], GOLD, 1.6, 1.0], [T7.BEAMHIT, [300, -300], GOLD, 1.5, 0.8],
    [T7.SIUU, [-60, -100], '255,90,40', 1.6, 1.0], [T7.SNAP, [1200, -150], GOLD, 1.2, 0.6], [T7.DET, 'cl', '255,240,220', 1.35, 0.6], [T7.BIG, 'big', '255,170,90', 1.8, 0.8], [T7.CRATER, [4420, -60], '255,210,160', 1.6, 1.0], [T7.TRAP, [PITX, 0], '255,60,60', 0.8, 0.5]])
    { const ag = t - t0; if (ag >= 0 && ag < d) A(ptOf(p, t0), rgb, s * 1.6 * Math.pow(1 - ag / d, 2) * (t0 === T7.BIG ? 1 - 0.7 * sstep(0.09, 0.2, ag) : 1), 700 * s); }
  { const tm = tameAt(t); if (tm > 0.01) for (const l of L0) l.I *= 1 - 0.45 * tm; }
  return L0;
}
function hitPulse(who, t) { let a = 0; for (const [th, w, key, s] of HITS) { if (w === who) continue; const ag = t - th; if (ag >= 0 && ag < 0.5) a += s * Math.exp(-ag * 9) * Math.cos(ag * 38); } for (const th of IMPACT) { const ag = t - th; if (ag >= 0 && ag < 0.5) a += 0.5 * Math.exp(-ag * 9) * Math.cos(ag * 38); } return clamp(a, -0.6, 0.9); }

// ======================= RENDER =======================
export function render(ctx, tOut) {
  TOUT = tOut; const [t, cam, seg] = o2sx(tOut); CAMTAG = cam; SEGNOW = seg;
  HSK = cam === 'hs' ? (HSAMP[seg.a] || 14) * Math.pow(1 - (tOut - seg.o0) / (seg.o1 - seg.o0), 1.5) : (cam === 'low' || cam === 'pov') ? 10 : 0;
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  if (t >= T7.ECU0 && t < T7.ECU1) return ecuSpeed(ctx, t);
  fight(ctx, t);
  if (cam === 'hs' && IFMAP[seg.a]) { const [mode, n] = IFMAP[seg.a], fi = (tOut - seg.o0) * 60; if (fi < n) impactFX(ctx, mode, fi / n, t); }
  texts(ctx, t); grain(ctx, t);
}
function impactFX(ctx, mode, u, t) {
  if (mode === 'spark') { const sp = w2s(CAMNOW, bigPt()); $.sparkGrowth(ctx, sp, u, '255,120,40', '255,255,255'); return; }
  if (mode === 'green' || mode === 'gold' || mode === 'red') { F.impactFrame(ctx, 'bw'); ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = mode === 'green' ? 'rgb(80,230,110)' : mode === 'gold' ? 'rgb(255,200,60)' : 'rgb(255,70,50)'; ctx.fillRect(0, 0, W, H); ctx.restore(); return; }
  F.impactFrame(ctx, mode);
}
function fight(ctx, t) {
  const cam = camAt(t), tb = t;
  const Sm = new DOMMatrix().translate(W / 2, H / 2).rotate(cam.rot * 180 / Math.PI).translate(-W / 2, -H / 2);
  const Mx = Sm.translate(AX, AY).scale(cam.z, cam.z).translate(-cam.x, -cam.y);
  CAMNOW = { ...cam, S: Sm, M: Mx };
  const FT = { S: fighterS(tb), B: fighterB(tb) };
  const LS = lightsAt(t, FT);
  const tints = [['255,60,30', track([[0, 0.3], [1.5, 0.1], [7.6, 0.1], [7.8, 0.5], [8.6, 0.1], [23.5, 0.1], [23.7, 0.6], [25.0, 0.3], [28.4, 0.4], [30.35, 0.6], [31.0, 0.3], [32.5, 0.4], [35.0, 0.1]], t)],
    ['255,190,50', track([[17.8, 0], [18.0, 0.5], [20.3, 0.4], [23.8, 0.3], [24.0, 0], [28.4, 0], [28.6, 0.4], [30.35, 0.5], [30.6, 0], [36.6, 0], [37.0, 0.3]], t)]];
  const ENV = { decals: DECALS, tints, lights: LS, M: Mx, quake: cam.q * 0.9 + (t > 28.45 && t < 30.35 ? 7 : 0) + (t > 23.6 && t < 24.3 ? 6 : 0), fires: track([[0, 0.15], [0.6, 0.3], [23.6, 0.45], [32.4, 0.5], [36.6, 0.3]], t), dark: 0, slams: SLAMS }; ENV.blow = blowAt(t);
  skyLayer(ctx, cam, t, Sm, Mx, ENV, FT.S, FT.B, LS);
  // robot doll (far behind) + sky cracks
  ctx.save(); ctx.setTransform(Mx);
  if (t > T7.DOLL0 && t < 14.6) { ctx.globalAlpha = dollA(t); Q.robotDoll(ctx, DOLLX, 1, dollRise(t), dollFace(t), dollEye(t), t, dollHead(t), dollBroken(t)); ctx.globalAlpha = 1; }
  ctx.restore();
  ctx.save(); ctx.setTransform(Sm);
  for (const [t0, wp, rgb, sd, s] of [[T7.DROP, [240, -600], '255,210,140', 3, 1.0], [T7.GOLD, [800, -900], GOLD, 5, 1.3], [T7.SIUU, [-60, -650], '255,90,40', 7, 1.4], [T7.DET, 'cl', '255,230,180', 9, 1.5], [T7.BIG, 'big', '255,160,80', 11, 1.4]]) { const ag = t - t0; if (ag >= 0 && ag < 1.6 && !(t0 === T7.BIG && t > 32.45)) { ctx.globalAlpha = t0 === T7.BIG ? 1 - 0.55 * sstep(0.1, 0.25, ag) : 1; skyCrack(ctx, w2s(cam, ptOf(wp, t0)), ag, rgb, sd, s); ctx.globalAlpha = 1; } }
  ctx.restore();
  ctx.setTransform(Sm); ENV.groundOnly = true; drawCity(ctx, cam, t, ENV);
  groundGrade(ctx, Mx, cam, t, FT.S, FT.B);
  ctx.setTransform(Mx);
  const shadow = (x, y, s = 1, a = 1) => { const h = clamp(-(y + 186) / 700, 0, 1); ctx.fillStyle = rg(ctx, x, 12, 0, 120 * s * (1 - h * 0.5), [[0, `rgba(0,0,0,${0.55 * (1 - h) * a})`], [1, 'rgba(0,0,0,0)']]); ctx.save(); ctx.translate(x, 12); ctx.scale(1, 0.16); ctx.translate(-x, -12); ctx.beginPath(); ctx.arc(x, 12, 120 * s * (1 - h * 0.5), 0, TAU); ctx.fill(); ctx.restore(); };
  if (t > T7.CLASH) F.trench(ctx, 3360, 3860, clamp((t - T7.CLASH) / 0.3, 0, 1), t - T7.CLASH, RED, 12);
  for (const [t0, x, s, seed, rgb, sp] of FISS) if (t >= t0) F.fissures(ctx, x, t - t0, s, seed, rgb, 3.5, sp || 0.35, 9);
  for (const [t0, x, s, seed] of CRATERS) if (t >= t0) F.crater(ctx, x, t - t0, s, seed);
  // laser scorch lines on the ground
  if (t > T7.LZA && t < 13.4) { const u = clamp((t - T7.LZA) / 0.55, 0, 1); ctx.save(); ctx.globalAlpha = clamp((13.4 - t) / 0.4, 0, 1); ctx.strokeStyle = 'rgba(20,6,6,.7)'; ctx.lineWidth = 10; ctx.beginPath(); ctx.moveTo(900, 2); ctx.lineTo(lerp(900, -600, u), 2); ctx.stroke(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(255,80,40,.5)'; ctx.lineWidth = 4; ctx.stroke(); ctx.restore(); }
  // pit / trapdoor / chocolate
  if (t > T7.TRAP && t < T7.SPLASH) Q.trapdoor(ctx, PITX, (t - T7.TRAP) / 0.12, t);
  if (t >= T7.SPLASH) Q.chocoPit(ctx, PITX, t, 1);
  Q.redButton(ctx, 3895, t > T7.BTN ? (t - T7.BTN) / 0.3 : 0, t > T7.PRESS && t < T7.PRESS + 0.3 ? 1 : 0, t);
  // auras
  soft(ctx, Mx, (o) => { for (const [id, rgb] of [['S', '255,60,40'], ['B', '255,200,60']]) { const a = auraA[id](t); if (a > 0 && visible(id, t)) F.aura(o, FT[id].JR, t, a, rgb, 1.7 * (id === 'B' ? scOf.B(t) : 1)); } for (const l of LS) if (l.I > 0.3) glow(o, l.p[0], l.p[1], l.R * 0.6, l.rgb, Math.min(0.5, l.I * 0.18)); });
  for (const [id, kind, sd] of [['S', 'red', 1], ['B', 'cash', 2]]) { const a = auraA[id](t); if (a > 0.05 && visible(id, t) && !(id === 'S' && t > 36)) F.flameAura(ctx, FT[id].JR, t, a, kind, sd, 1.4 * (id === 'B' ? scOf.B(t) : 1)); }
  for (const [t0, x, s, seed, n, mode, rgb, span, dur] of ROCKS) F.rocks(ctx, x, t - t0, s, seed, n, mode, rgb, span || 500, dur || 2.5);
  // ghosts
  if (t >= 2.98 && t <= 3.12) for (let i = 1; i <= 4; i++) drawGhost(ctx, fighterS(tb - i * 0.03).J, '255,120,80', 0.14 * (1 - i / 5));
  if (t >= 9.95 && t <= 10.3) for (let i = 1; i <= 4; i++) drawGhost(ctx, fighterS(tb - i * 0.035).J, '255,120,80', 0.12 * (1 - i / 5));
  if (t >= 30.9 && t <= 31.3) for (let i = 1; i <= 4; i++) drawGhost(ctx, fighterS(tb - i * 0.03).J, '255,150,40', 0.12 * (1 - i / 5));
  for (const [a, b, who, key, rgb] of TRAILS) if (t >= a && t <= b) { const air = a > 27.3 && a < 27.9; F.trail(ctx, trailPts(KEY[who], tb, key, air ? 6 : 9), air ? 18 : 30, rgb, air ? 0.4 : 1); }
  // vehicles behind the riders
  const inCar = t >= T7.CAR && t < T7.RAM + 0.05;
  // fighters
  const jit = (t > 28.45 && t < 30.35) ? 2.5 : (t > 10.47 && t < 11.4) ? 2.2 : 0, Js = {}, Sts = {};
  for (const id of ['S', 'B']) { const f = FT[id]; Js[id] = jit ? jitterJ(f.J, t + id.charCodeAt(0), jit) : f.J; let lit = litFor(f.JR, LS);
    if (id === 'B') { const g = clamp((t - T7.GOLD) / 0.2, 0, 1) * (1 - clamp((t - T7.SHAT) / 0.15, 0, 1)); if (g > 0) lit = { ...lit, tint: 0.5 * g, tintC: '255,190,40', lp: add(f.J.Sp, [-200, -500]), flat: 1, headC: [f.JR.Hd[0], f.JR.Hd[1], 41 * scOf.B(t)] }; }
    if (id === 'S' && t > T7.POP) lit = { ...lit, tint: 0.42, tintC: '92,44,18', lp: add(f.J.Sp, [0, -500]), flat: 1 };
    Sts[id] = { ...ST(id, t), vel: f.S.vel, lag: f.S.lag, ss: f.S.ss, smear: f.rot ? {} : smearOf(KEY[id], tb), rim: lit.rim, rimA: lit.rimA, wind: clamp(-f.S.lag[0] * f.S.fc * 0.03, -1, 2.5) + Math.sin(t * 3.1 + id.charCodeAt(0)) * 0.12, hsx: 1 + hitPulse(id, t) * 0.18, mo: mouthT(id, t), _lit: lit };
    if (id === 'B' && t > T7.GOLD && t < T7.SHAT + 0.2) Sts[id].eyeGlow = 1; }
  for (const id of ['S', 'B']) if (visible(id, t) && !(id === 'S' && (t > T7.TRAP || inCar)) && !(id === 'B' && inCar)) shadow(FT[id].S.x, FT[id].S.y, id === 'B' ? scOf.B(t) : 1);
  const bbF = id => bbR(id, t);
  const dF = id => { if (!visible(id, t)) return; const pit = id === 'S' && t > T7.TRAP;
    if (pit) { ctx.save(); if (t < T7.POP) Q.pitClip(ctx, PITX); else { ctx.beginPath(); ctx.rect(PITX - 4000, -6000, 8000, 6000 + Q.PIT.cy - 6); } ctx.clip(); if (t > 35.6 && t < T7.POP) ctx.globalAlpha = clamp(1 - (t - 35.6) / 0.2, 0, 1); }
    litDraw(ctx, Mx, Sts[id]._lit, bbF(id), c => drawFighter(c, Js[id], Sts[id], t)); if (pit) ctx.restore(); };
  if (inCar) { const cx = carX(t); dF('B'); Q.lambo(ctx, cx, 1, 1, t, t * 40, 1, 0); }
  else if (t > T7.SNAP - 0.05 && t < T7.CAR) { const u = clamp((t - T7.SNAP) / 0.18, 0, 1); Q.lambo(ctx, CARX0, 1, -1, t, 0, u, 1 - u * 0.6); }
  if (t >= T7.CAR && t < 29.5) { const x = carX(t); if (!inCar) Q.lambo(ctx, x, 1, 1, t, t * 40, 1, 0); }
  const order = ['B', 'S'];
  for (const id of order) if (!(id === 'B' && inCar)) dF(id);
  // shopping cart over Speed's legs
  if (t > 25.6 && t < 31) { const ride = t >= T7.CART && t < T7.RAM + 0.05; const x = t < T7.CART ? lerp(-900, -40, clamp((t - 25.6) / 0.25, 0, 1)) : cartX(t);
    if (t < T7.RAM + 0.05) Q.cart(ctx, x, 1, 1, t, t * 30, ride ? clamp((t - T7.CART) / 0.3, 0, 1) : 0); else { ctx.save(); ctx.translate(3190, 0); ctx.rotate(-1.35 * EASE.oo(clamp((t - T7.RAM) / 0.4, 0, 1))); Q.cart(ctx, 0, 1, 1, t, 0, 0); ctx.restore(); } }
  setShade(MOON.shd);
  // ---------- PROPS ----------
  // money storm (B gathers bills, throws them as blades) and the bark that blows them back
  if (t > 5.9 && t < T7.STORM0) $.billsDrift(ctx, t, FT.B.J.Sp[0], FT.B.J.Sp[1] - 100, 260, 240, 18, 7, 1.3, clamp((t - 5.9) / 0.2, 0, 1));
  if (t > T7.STORM0 && t < T7.BARK + 0.02) { const a = clamp((t - T7.STORM0) / 0.12, 0, 1), e = t - T7.STORM0;
    for (let i = 0; i < 70; i++) { const ph = hash(i * 3 + 1), sp = 1500 + hash(i) * 900, y = -520 + hash(i * 5 + 2) * 480, x = 700 - ((e + ph * 0.9) * sp) % 1300; if (x < -260) continue; $.bill(ctx, x, y + Math.sin(e * 9 + i) * 26, 1.5 + hash(i + 7) * 1.4, -0.15 + Math.sin(i) * 0.2, Math.cos(e * 14 + i), a); }
    for (const th of [6.7, 6.95, 7.2]) { const ag = t - th; if (ag >= 0 && ag < 0.4) { const p = add(FT.S.J.Sp, [30, -40 + 30 * Math.sin(th * 7)]); F.impact(ctx, p[0], p[1], ag, 0.6, MONEY, Math.floor(th * 10)); F.sparks(ctx, p[0], p[1], ag, 10, Math.floor(th * 10), '200,255,200', 600, 400, 0.6); } } }
  Q.barkWave(ctx, mouthPt('S', T7.BARK), 0, t - T7.BARK, 1.0); { const a = t - T7.BARK; if (a >= 0 && a < 1.6) $.billStorm(ctx, 300, -300, a, 70, 9, 1900, 1.6, 1.5); }
  // doll lasers + bark
  if (t > T7.LZA && t < T7.LZA + 0.6) { const [e1, e2] = EYES(), p = lzA(t); Q.laser(ctx, e1, rayGround(e1, p), t, 0.9); Q.laser(ctx, e2, rayGround(e2, add(p, [40, 0])), t, 0.9); F.sparks(ctx, p[0], -10, (t * 7) % 0.3, 8, Math.floor(t * 20), '255,120,80', 600, 900, 0.6); }
  if (t > T7.LZB && t < T7.LZB + 0.5) { const [e1, e2] = EYES(), p = lzB(t); Q.laser(ctx, e1, rayGround(e1, p), t, 0.9); Q.laser(ctx, e2, rayGround(e2, add(p, [30, 40])), t, 0.9); }
  Q.barkWave(ctx, mouthPt('S', T7.WOOF), -0.86, t - T7.WOOF, 1.5, 6, 0.6);
  { const a = t - T7.DBOOM; if (a >= 0 && a < 1.2) { const p = [DOLLX, -1270]; F.impact(ctx, p[0], p[1], a, 2.2, '255,200,140', 71); F.sparks(ctx, p[0], p[1], a, 40, 72, '255,220,160', 1500, 900, 1.5); F.bigBoom(ctx, DOLLX, -1150, a, 0.8, '255,170,80', 73, 0.6); } }
  if (t > 11.62 && t < 12.0) Q.bonk(ctx, add(FT.S.JR.Hd, [0, 40]), t, clamp((12.0 - t) / 0.15, 0, 1));
  // briefcase
  if (t > 14.15 && t < T7.SLAM + 0.05) { const [p, r, o] = casePos(t); Q.briefcase(ctx, p, 1.1, o, t, r); }
  { const a = t - T7.SLAM; if (a >= 0 && a < 1.6) { const p = add(fighterB(T7.SLAM).J.Hd, [-30, 0]); F.impact(ctx, p[0], p[1], a, 1.4, MONEY, 81); $.billStorm(ctx, p[0], p[1], a, 60, 11, 1500, 1.6, 1.6); if (a < 0.5) Q.briefcase(ctx, add(p, [-40 + a * 300, -a * 600 + a * a * 1500]), 1.1, 1, t, a * 12, 1); } }
  // Feastables bar + gold transformation
  if (t > T7.BAR && t < 17.92) { const [p, r] = barPos(t); Q.feastBar(ctx, p, 0.8, r, barBites(t), t, clamp((t - T7.BAR) / 0.1, 0, 1)); for (const tb2 of [17.3, 17.6, 17.75]) Q.crumbs(ctx, add(FT.B.J.Hd, [-40, 30]), t - tb2, Math.floor(tb2 * 10)); }
  { const a = t - T7.GOLD; if (a >= 0 && a < 1.4) { const p = add(FT.B.J.Sp, [0, -80]); F.impact(ctx, p[0], p[1], a, 2.4, GOLD, 82); F.sparks(ctx, p[0], p[1], a, 50, 83, '255,230,140', 1600, 600, 1.6); $.coinBurst(ctx, p[0], p[1], a, 26, 84, 1300, 16); } }
  // giant gold beam
  if (t > T7.BEAM0 && t < 20.35) { const g = EASE.oo(clamp((t - T7.BEAM0) / 0.15, 0, 1)), fd = clamp((20.35 - t) / 0.25, 0, 1), m0 = gbeam0(t), hp = t < T7.BEAMHIT ? gbeamHit() : add(fighterS(t).J.Sp, [0, 0]), w = (110 + 12 * Math.sin(t * 20)) * fd;
    $.toonBeam(ctx, m0, mix(m0, hp, g), w, t, '255,170,30', '255,250,215'); if (g >= 1) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, hp[0], hp[1], 300, '255,220,120', 0.5 * fd); ctx.restore(); for (let i = 0; i < 4; i++) $.coin(ctx, hp[0] + Math.cos(t * 9 + i * 1.7) * 90, hp[1] + Math.sin(t * 7 + i) * 70, 18, t * 20 + i, fd); } }
  { const a = t - T7.BEAMHIT; if (a >= 0 && a < 1.2) { const p = gbeamHit(); F.impact(ctx, p[0], p[1], a, 1.8, GOLD, 85); F.sparks(ctx, p[0], p[1], a, 40, 86, '255,230,160', 1500, 800, 1.4); } }
  // SIUUU shatter of the gold form
  { const a = t - T7.SIUU; if (a >= 0 && a < 1.2) { const p = [-60, -120]; F.impact(ctx, p[0], p[1], a, 2.4, RED, 87); F.sparks(ctx, p[0], p[1], a, 50, 88, '255,190,140', 1800, 700, 1.6); F.bigBoom(ctx, -60, -60, a, 1.0, '255,100,40', 89, 0.5); } }
  { const a = t - T7.SHAT; if (a >= 0 && a < 0.9) { const c = add(fighterB(T7.SHAT).J.Sp, [0, -60]); const Rn = rng(77); for (let i = 0; i < 30; i++) { const an = Rn() * TAU, sp = 700 + Rn() * 1400, x = c[0] + Math.cos(an) * sp * a, y = c[1] + Math.sin(an) * sp * a + 900 * a * a, s = 16 + Rn() * 34;
      ctx.save(); ctx.translate(x, y); ctx.rotate(a * 10 * (Rn() - 0.5)); ctx.globalAlpha = 1 - a / 0.9; ctx.beginPath(); ctx.moveTo(0, -s); ctx.lineTo(s * 0.7, s * 0.2); ctx.lineTo(-s * 0.4, s * 0.8); ctx.closePath(); ctx.fillStyle = 'rgba(255,205,70,.95)'; ctx.fill(); ctx.lineWidth = 4; ctx.strokeStyle = INK; ctx.stroke(); ctx.restore(); } } }
  // car spawn burst
  { const a = t - T7.SNAP; if (a >= 0 && a < 0.8) { $.coinBurst(ctx, CARX0, -120, a, 22, 91, 1100, 14); F.sparks(ctx, CARX0, -120, a, 26, 92, '255,230,140', 1000, 600, 1.1); } }
  { const a = t - T7.RAM; if (a >= 0 && a < 0.8) { const p = [3330, -150]; F.impact(ctx, p[0], p[1], a, 1.3, '255,200,100', 93); F.sparks(ctx, p[0], p[1], a, 24, 94, '255,220,160', 1100, 700, 1.0); } }
  // beam clash
  if (t >= T7.CLASH - 0.1 && t < T7.DET) { const c = clashAt(t), g = EASE.oo(clamp((t - (T7.CLASH - 0.1)) / 0.12, 0, 1)), a = beamS0(t), b = beamB0(t), w = 118 + 12 * Math.sin(t * 18);
    $.toonBeam(ctx, b, mix(b, c, g), w, t, '255,170,30', '255,236,150', null, 0, 0.55, 0.3); $.toonBeam(ctx, a, mix(a, c, g), w * 1.04, t, '240,24,30', '255,96,70', null, 0, 0.55, 0.55);
    if (g >= 1) { for (let i = 0; i < 3; i++) Q.barkWave(ctx, a, 0, ((t - T7.CLASH) * 1.6 + i * 0.33) % 1 * 0.5, 0.5, 1, 0.5);
      ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, c[0] - 110, c[1], 300, '255,40,30', 0.55); glow(ctx, c[0] + 110, c[1], 300, '255,170,30', 0.45); glow(ctx, c[0], c[1], 120, '255,240,220', 0.35); ctx.restore(); $.coin(ctx, c[0] + 60, c[1] + 50, 30, t * 20); F.fireBall(ctx, c[0] - 50, c[1], 64, t, 1, 0, 1, 14, '255,60,40');
      F.clashWaves(ctx, c[0], c[1], t - T7.CLASH); for (let i = 0; i < 6; i++) F.bolt(ctx, c[0], c[1], c[0] + (hash(i + Math.floor(t * 20)) - 0.5) * 1100, c[1] + (hash(i * 5 + Math.floor(t * 20)) - 0.5) * 1100, i + Math.floor(t * 30), 5, i % 2 ? '255,80,60' : '255,190,40', '255,255,255');
      F.sparks(ctx, c[0], c[1], (t - T7.CLASH) % 0.5, 34, Math.floor((t - T7.CLASH) * 2) + 90, '255,240,200', 1600, 300, 1.3); } }
  F.bigBoom(ctx, ...clashAt(T7.DET - 0.01), t - T7.DET, 1.1, '255,150,50', 95, 0.35);
  // bicycle-kick ball
  { const b = ballP(t); if (b && t < T7.BIG + 0.01) { const q = ballP(t - 0.02) || b; if (t < T7.KICK) { F.football(ctx, b[0], b[1], 26, t, 1, 14); if (t > T7.BOUNCE) F.flameBall(ctx, b[0], b[1], 26, t, 0, -1, clamp((t - T7.BOUNCE) / 0.3, 0, 1)); } else { comet(ctx, b, sub(b, q), 90, t); F.football(ctx, b[0], b[1], 30, t, 1, 30); } } }
  { const a = t - T7.KICK; if (a >= 0 && a < 0.6) { const p = kickPt(); F.impact(ctx, p[0], p[1], a, 1.0, RED, 96); } }
  { const a = t - T7.BIG; if (a >= 0 && a < 1.3) { const p = bigPt(), cap = 1 - sstep(0.09, 0.17, a) * 0.88; ctx.save(); ctx.globalAlpha = cap; F.impact(ctx, p[0], p[1], a, 2.4, '255,140,40', 97); F.sparks(ctx, p[0], p[1], a, 60, 98, '255,220,150', 1900, 700, 1.6); ctx.restore(); $.billStorm(ctx, p[0], p[1], a, 40, 12, 1500, 1.8, 2); } }
  F.bigBoom(ctx, 4420, -60, t - T7.CRATER, 1.0, '110,100,140', 99, 0.45);
  if (t > 33.6 && t < 34.4) { ctx.save(); ctx.globalAlpha = clamp((34.4 - t) / 0.4, 0, 1) * 0.7; for (let i = 0; i < 6; i++) F.smoke(ctx, 4420 + (i - 2.5) * 90, -120 - i % 2 * 60, 0.6 + (t - 33.6) * 0.5, 1.2, 40 + i, '200,195,210'); ctx.restore(); }
  // trapdoor drop + chocolate
  Q.chocoSplash(ctx, PITX, 10, t - T7.SPLASH, 1.0, 5);
  if (t > T7.POP) { const J = FT.S.J; Q.chocoRing(ctx, J.H[0] + 6, Q.PIT.cy - 4, t); Q.chocoSplash(ctx, PITX, 10, t - T7.POP, 0.5, 9); }
  // check + jersey
  { const c = checkP(t); if (c) Q.bigCheck(ctx, c[0], 0.85, c[1]); }
  { const j = jerP(t); if (j) Q.jersey(ctx, j[0], 0.6, j[1]); }
  Q.barkWave(ctx, mouthPt('S', 38.95), -1.2, t - 38.95, 0.5, 3, 0.5); Q.barkWave(ctx, mouthPt('S', 39.3), -1.6, t - 39.3, 0.5, 3, 0.5); Q.barkWave(ctx, mouthPt('S', 39.65), -1.9, t - 39.65, 0.5, 3, 0.5);
  // ---------- HITS ----------
  HITS.forEach(([th, who, key, s, rgb], i) => { const age = t - th; if (age < 0 || age > 1.0) return; const p = jp(who, th, key); const air = th > 27.4 && th < 27.9; // v3: mid-air exchange decluttered
    ctx.save(); if (air) ctx.globalAlpha = th > 27.8 ? 0.7 : 0.5; F.impact(ctx, p[0], p[1], age, air ? s * 0.6 : s, rgb || '255,255,255', i + 1); F.sparks(ctx, p[0], p[1], age, air ? 6 : 18, i + 3, rgb || '255,230,200', air ? 650 : 900, 600, air ? s * 0.7 : s); ctx.restore(); });
  { const a = t - T7.DROP; if (a >= 0 && a < 1.0) { const p = jp('S', T7.DROP, 'kF'); F.impact(ctx, p[0], p[1], a, 1.8, '255,200,120', 61); F.sparks(ctx, p[0], p[1], a, 40, 62, '255,230,190', 1500, 800, 1.4); } }
  for (const [t0, x, s, rgb] of SLAMS) F.shockwave(ctx, x, 0, t - t0, s, rgb, 0.9 + s * 0.12);
  for (const [t0, x, s, seed] of DUSTS) F.dust(ctx, x, 0, t - t0, s, seed);
  F.groundSmoke(ctx, t, GSMOKE, cam);
  // ---------- SCREEN FX ----------
  ctx.setTransform(Sm);
  if (t > T7.CRATER && t < T7.CRATER + 0.7) fgRocks(ctx, w2s(cam, [4420, -40]), t - T7.CRATER, 17, '255,200,140');
  if (t > T7.DROP && t < T7.DROP + 0.7) fgRocks(ctx, w2s(cam, [240, -40]), t - T7.DROP, 19, '255,200,140');
  if (t > T7.SIUU && t < T7.SIUU + 1.5) glassRain(ctx, t - T7.SIUU, cam);
  fgRubble(ctx, cam, t);
  for (const [a, b, kk, rgb] of SPEED) if (t >= a && t <= b) F.speedLines(ctx, t, a === 25.45 ? 'left' : 'radial', kk * (1 - (t - a) / (b - a) * 0.4), rgb);
  for (const [t0, wp, s, rgb, d] of FLARES) { const age = t - t0; if (age < 0 || age > d) continue; const sp = w2s(cam, ptOf(wp, t0)); F.lensFlare(ctx, sp[0], sp[1], s * cam.z, rgb, (1 - age / d)); }
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  for (const [t0, wp, s, d] of RINGS) { const age = t - t0; if (age < 0 || age > d) continue; const sp = w2s(cam, ptOf(wp, t0)); F.distortRing(ctx, sp[0], sp[1], age / d, s * cam.z); }
  if (t > T7.CLASH && t < T7.DET) F.heatWarp(ctx, 400, 1500, 2.5, t);
  F.embers(ctx, t, 50, '255,90,50', track([[0, 0.3], [1.5, 0.1], [7.6, 0.1], [7.8, 0.6], [8.6, 0.1], [23.5, 0.1], [23.7, 1], [25.5, 0.4], [28.4, 0.7], [30.35, 1], [32.4, 0.6], [35.2, 0.1]], t), 3);
  F.embers(ctx, t, 40, '255,210,90', track([[17.8, 0], [17.95, 0.9], [20.3, 0.5], [23.9, 0.5], [24.0, 0], [28.4, 0], [28.5, 0.7], [30.35, 0.8], [30.6, 0]], t), 7);
  if (t > T7.WIN) confetti(ctx, t - T7.WIN - 0.05);
  post(ctx, t, cam, LS);
}
let WH1 = null;
function post(ctx, t, cam, LS) {
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  godRays(ctx, cam, LS, t); const tm = tameAt(t); bloom(ctx, 0.26 * (1 - 0.7 * tm)); grade(ctx, t);
  if (tm > 0.01) { ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = `rgba(200,190,192,${0.7 * tm})`; ctx.fillRect(0, 0, W, H); ctx.restore(); }
  { let ca = 0; for (const t0 of IMPACT) { const a = t - t0; if (a >= 0 && a < 0.3) ca = Math.max(ca, 1 - a / 0.3); } if (CAMTAG === 'hs') ca = Math.max(ca, 0.6); if (ca > 0.02) chromAb(ctx, 6 * ca); }
  { const [, v] = whipOff(t); if (v > 0.03) { if (!WH1) WH1 = mkCv(W, H, SS); const c = WH1.getContext('2d'); c.globalCompositeOperation = 'copy'; c.drawImage(ctx.canvas, 0, 0);
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); for (let i = 1; i <= 5; i++) { ctx.globalAlpha = 0.32; ctx.drawImage(WH1, (i - 3) * 34 * v, 0, W, H); } ctx.restore(); } }
  const inIF = CAMTAG === 'hs' && IFMAP[SEGNOW.a] && (TOUT - SEGNOW.o0) * 60 < IFMAP[SEGNOW.a][1];
  for (const [t0, a, d, rgb] of FLASH) { if (t < t0 || t > t0 + d) continue; const u = (t - t0) / d; ctx.fillStyle = `rgba(${rgb || '255,255,255'},${a * (1 - u) * (1 - u) * (inIF ? 0.2 : CAMTAG === 'hs' ? 0.35 : 1) * ((t0 === 17.88 || t0 === 19.75 || t0 === 23.6 || t0 === 30.35) ? 0.55 : 1)})`; ctx.fillRect(0, 0, W, H); }
  if (t < 0.05) { ctx.fillStyle = `rgba(255,255,255,${0.25 * (1 - t / 0.05)})`; ctx.fillRect(0, 0, W, H); }
  ctx.fillStyle = rg(ctx, W / 2, H / 2, H * 0.38, H * 0.75, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,12,.5)']]); ctx.fillRect(0, 0, W, H);
  if (t > T7.END - 0.35) { ctx.fillStyle = `rgba(0,0,0,${clamp((t - (T7.END - 0.35)) / 0.35, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
}
// $ counter: lead -1 MrBeast .. +1 Speed
const LEAD = [[0, 0], [2.3, 0], [3.6, 0.15], [4.35, 0.45], [6.8, 0.2], [7.85, 0.7], [9.5, 0.55], [10.6, 0.2], [11.7, -0.25], [13.75, 0.75], [15.1, 0.2], [15.8, 0.85], [17.95, 0.3], [19.85, -0.9], [21.0, -1], [23.65, -0.2], [23.95, 0.3], [26.0, 0.3],
  [27.9, 0.55], [29.3, -0.35], [30.4, 0.3], [31.95, 1], [33.65, 1], [33.95, 0.6], [35.25, -1], [40.8, -1]];
const leadPulse = t => { let p = 0; for (const [tt] of LEAD) { const a = t - tt; if (a >= 0 && a < 0.35 && tt > 2.3) p = Math.max(p, Math.exp(-a * 9)); } return p; };
function texts(ctx, t) {
  const Y = 410, Sh = (txt, t0, dur, col, gc, size = 120, y = Y) => F.shout(ctx, null, txt, W / 2, y, t - t0, dur, col, gc, size), Cp = (txt, t0, t1, col) => F.caption(ctx, txt, 1500, t - t0, t1 - t0, col);
  // hook title (frame 1)
  if (t < 1.95) { say(ctx, ['MRBEAST'], 540, 380, 140, '#ffd34a', '42,125,225', t - 0.0, 860, -0.05, 1.9); say(ctx, ['VS'], 540, 505, 90, '#ffffff', '255,255,255', t - 0.12, 300, -0.05, 1.78); say(ctx, ['ISHOWSPEED'], 540, 625, 140, '#ff6a5a', '255,40,30', t - 0.2, 860, -0.05, 1.7); }
  if (t > 2.0 && t < 2.95) say(ctx, ['"LAST ONE STANDING', 'WINS $1,000,000!"'], 540, 1420, 76, '#ffe9a0', '255,200,40', t - 2.02, 900, -0.03, 0.93);
  Sh('BACKFLIP KICK!', 4.3, 0.85, '#ffe0d8', 'rgba(255,60,40,1)', 116);
  Cp("THAT'S IT?!", 5.15, 5.8, '#ffb0a0');
  Sh('CASH BLADE STORM!', 6.0, 1.0, '#eaffd8', 'rgba(70,230,110,1)', 100);
  Sh('BARK!', 7.72, 0.8, '#ffe0d8', 'rgba(255,30,20,1)', 220);
  Cp('Okay... new challenge.', 9.2, 9.85, '#bcd8ff');
  Sh('RED LIGHT!', 10.42, 0.85, '#ffd0d0', 'rgba(255,20,20,1)', 150); Sh('GREEN LIGHT!', 11.3, 0.45, '#d8ffd8', 'rgba(40,220,80,1)', 130);
  Cp('OW.', 11.65, 11.95, '#ffb0a0'); Sh('PARKOUR!', 12.05, 0.85, '#ffffff', 'rgba(255,80,60,1)', 140); Sh('WOOF!', 13.3, 0.75, '#ffe0d8', 'rgba(255,30,20,1)', 210);
  Cp('Walk away now.', 14.65, 15.2, '#bcd8ff'); Sh('NAH!', 15.7, 0.8, '#ffffff', 'rgba(255,40,30,1)', 210);
  Sh('FEASTABLES GOLD MODE', 17.9, 1.0, '#fff1b8', 'rgba(255,190,40,1)', 92); Cp('...ow.', 19.0, 19.45, '#ffb0a0'); Sh('GOLD BEAM!', 19.55, 0.8, '#fff1b8', 'rgba(255,190,40,1)', 130);
  Cp('Too easy.', 20.95, 21.5, '#bcd8ff');
  F.shout(ctx, null, 'SIUUU!!!', W / 2, Y, t - 23.55, 0.95, '#fff4c8', 'rgba(255,90,40,1)', 200);
  Cp('Catch me if you can!', 25.15, 25.75, '#bcd8ff'); Sh('CART MODE!', 26.0, 0.8, '#ffe0d8', 'rgba(255,60,40,1)', 140);
  Sh('MONEY BEAM', 28.4, 0.75, '#fff1b8', 'rgba(255,190,40,1)', 110, 400); Sh('BARK BEAM', 28.47, 0.7, '#ffe0d8', 'rgba(255,40,30,1)', 110, 1440);
  Sh('BICYCLE KICK!', 31.05, 0.75, '#ffffff', 'rgba(255,120,40,1)', 130);
  if (t > T7.FAKE && t < 33.7) { const e = t - T7.FAKE, gl = t > 33.45 ? (hash(Math.floor(t * 40)) - 0.5) * 40 : 0; ctx.save(); ctx.translate(gl, 0); ctx.globalAlpha = t > 33.5 ? clamp((33.7 - t) / 0.2, 0, 1) : 1; F.slam(ctx, 'ISHOWSPEED', W / 2, 400, e - 0.0, 104, '#ff6a5a', 'rgba(255,40,30,1)'); F.slam(ctx, 'WINS!', W / 2, 530, e - 0.2, 150, '#ffffff', 'rgba(255,120,80,1)'); ctx.restore(); }
  if (t > 33.5 && t < 33.75) say(ctx, ['...?'], 840, 640, 90, '#ffffff', '255,255,255', t - 33.5, 300, 0.1, 0.25);
  Cp('Not so fast.', 34.3, 34.9, '#bcd8ff');
  Sh('ELIMINATED', 35.5, 0.95, '#ffd0d0', 'rgba(255,20,20,1)', 150);
  if (t > T7.WIN) { const e = t - T7.WIN; F.slam(ctx, 'MRBEAST', W / 2, 400, e - 0.1, 130, '#ffd34a', 'rgba(42,125,225,1)'); F.slam(ctx, 'WINS!', W / 2, 545, e - 0.32, 150, '#ffffff', 'rgba(255,200,60,1)'); }
  say(ctx, ['*happy barking*'], 540, 690, 58, '#ffc8c0', '255,60,40', t - 39.0, 700, -0.03, 1.4);
  // $1,000,000 counter
  const ca = clamp((t - 2.35) / 0.15, 0, 1) * (t > T7.WIN ? clamp(1 - (t - T7.WIN) / 0.3, 0, 1) : 1);
  Q.counterHUD(ctx, track(LEAD, t), leadPulse(t) + (t > 2.35 && t < 2.6 ? 1 - (t - 2.35) / 0.25 : 0), ca, t);
}
function ecuSpeed(ctx, t) { // ECU of Speed's eye snapping open red: "NOT TODAY."
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  const u = (t - T7.ECU0) / (T7.ECU1 - T7.ECU0), b = Math.max(Math.exp(-Math.max(0, t - 22.0) * 9), t > 22.3 ? Math.exp(-(t - 22.3) * 9) : 0), z = 4.6 * (1 + u * 0.12 + b * 0.02);
  const open = clamp((t - 22.3) / 0.2, 0, 1), crash = t > 22.62 ? 1 + EASE.oo(clamp((t - 22.62) / 0.1, 0, 1)) * 0.5 : 1;
  const mo = t > 22.35 && t < 22.62 ? 0.45 + 0.45 * Math.sin((t - 22.35) * 23) : 0;
  ctx.save(); ctx.translate(540 - 44 * z * crash, 980); ctx.scale(z * crash, z * crash); anyHead6(ctx, 'S', { expr: open > 0.5 ? 'angry' : 'pain', eyeGlow: open, dmg: 0.5, noBlink: true, wind: 0.2, mo }, t); ctx.restore();
  ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = rg(ctx, 540, 975, 120, 760, [[0, 'rgba(255,255,255,1)'], [0.55, 'rgba(190,140,130,1)'], [1, 'rgba(0,0,0,1)']]); ctx.fillRect(0, 0, W, H); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, 660); ctx.fillRect(0, 1260, W, H); ctx.restore();
  if (open > 0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 540, 975, 300, '255,40,30', 0.5 * open); ctx.restore(); }
  F.caption(ctx, 'NOT TODAY.', 1500, t - 22.32, 0.45, '#ffb0a0'); grain(ctx, t);
}
const GRADE = [[0, [255, 150, 80, 0.14]], [2.9, [120, 140, 200, 0.08]], [5.9, [60, 220, 120, 0.16]], [7.72, [255, 70, 50, 0.2]], [8.5, [120, 140, 200, 0.1]], [10.42, [255, 40, 40, 0.24]], [11.3, [60, 220, 120, 0.16]], [12.0, [255, 50, 50, 0.2]],
  [14.15, [255, 200, 90, 0.12]], [17.88, [255, 190, 50, 0.24]], [20.35, [120, 130, 160, 0.2]], [22.8, [255, 70, 40, 0.24]], [24.6, [255, 160, 80, 0.14]], [25.45, [255, 200, 90, 0.14]], [28.4, [255, 120, 60, 0.16]], [30.35, [120, 140, 255, 0.12]],
  [31.92, [255, 140, 60, 0.16]], [33.7, [120, 140, 200, 0.12]], [35.15, [255, 60, 60, 0.18]], [36.6, [255, 200, 120, 0.12]]];
const DESAT = [[0, 0], [20.35, 0], [20.45, 0.6], [21.85, 0.6], [21.9, 0], [10.42, 0], [29.4, 0], [29.45, 0.4], [29.55, 0], [33.4, 0], [33.6, 0.35], [33.9, 0]].sort((a, b) => a[0] - b[0]);
function tameAt(t) { let m = 0; // v2: also tames the hitstop freeze frames after the impact frame (story t == event t) and the beam clash plateau
  const inIF = CAMTAG === 'hs' && SEGNOW && IFMAP[SEGNOW.a] && (TOUT - SEGNOW.o0) * 60 < IFMAP[SEGNOW.a][1];
  for (const [e, k2] of [[0.55, 1.0], [17.88, 1.4], [19.75, 1.3], [23.6, 1.1], [30.35, 1.4], [31.9, 1.2], [32.4, 1.0], [13.68, 0.8], [7.72, 0.6], [15.7, 0.6]]) { const a = t - e;
    if (Math.abs(a) < 1e-6 && CAMTAG === 'hs') { if (!inIF) m = Math.max(m, k2 * 0.95); continue; }
    if (a <= 0 || a > 1.2) continue; m = Math.max(m, k2 * (a < 0.03 ? 0.6 + 0.4 * a / 0.03 : Math.exp(-(a - 0.03) * 2.4))); }
  if (t > 28.4 && t < 30.3) m = Math.max(m, 0.5 * sstep(28.4, 28.6, t));
  return Math.min(m, 1.4); }
const blowAt = t => track([[0, 0.1], [23.5, 0.1], [23.7, 0.6], [30.35, 0.8], [30.45, 1]], t);
export function init() { initBG(); }
export const DBG = { fighterS, fighterB, camAt, clashAt, TL, jp, fRaw };

