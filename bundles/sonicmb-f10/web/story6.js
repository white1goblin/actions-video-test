// ===== sonicmb story: MrBeast vs Sonic =====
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
import * as SN from './sonic9.js';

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

// ======================= MRBEAST vs SONIC — TIMELINE (story seconds; hitstops/slow-mo/replays in remap6.js) =======================
export const TL = { HOOK: 1.6, ARR: 2.4, BRIBE: 3.5, TOSS: 4.45, CATCHR: 4.85, CHARGE: 4.95, LAUNCH: 5.25, DASH: 5.4, H1: 6.45, H2: 6.75, H3: 7.05, H4: 7.35,
  STORM0: 8.15, STORM1: 8.9, KICK: 9.15, DOLL0: 9.55, RED: 10.4, LASER: 11.0, LHIT: 11.05, SNAP: 11.62, CAR0: 11.75, RAM: 12.3, TWR1: 12.55, CASE: 14.0, EMER: 15.0, BEAST: 15.6,
  DASH2: 16.5, GRAB: 17.0, THROW: 17.35, TWR2: 17.65, LEAP: 18.4, STOMP: 18.9, LOW0: 19.4, FAKE: 20.6, BLUR: 21.7, SHRINK: 21.9, DOLLY0: 22.2, DOLLY1: 22.88, BACK: 22.9, TURN: 23.25,
  TEASE: 23.9, SUPER: 24.6, FINE: 25.5, CLASH0: 26.4, CLASH: 26.6, M1A: 28.3, M1B: 28.9, COMET: 30.2, BIG: 30.85, M2A: 31.5, MHIT: 32.2, SPLIT: 32.55, M2B: 33.5, LAND: 33.7, DETR: 34.4,
  M3A: 35.0, M3B: 36.3, WIN: 36.4, END: 39.0 };
const T7 = TL;
const GOLD = '255,200,40', MONEY = '60,230,110', SKY = '80,190,255', CYAN = '120,230,255';
Object.assign(POSES, {
  wag: { lean: 4, hd: -6, hF: [112, -66], hB: [-14, 118], fF: [40, 184], fB: [-40, 184] },
  toss: { lean: 14, hd: -4, hF: [124, -44], hB: [-20, 100], fF: [70, 180], fB: [-60, 180] },
  cheer: { lean: -8, hd: -20, hF: [54, -150], hB: [30, -152], fF: [56, 184], fB: [-56, 184] },
  lookHands: { lean: 22, hd: 26, hF: [70, 50], hB: [56, 62], fF: [40, 184], fB: [-40, 184] },
  float: { lean: 6, hd: -4, hF: [44, 90], hB: [-30, 96], fF: [30, 150], fB: [-30, 172] },
  holdOut: { lean: 6, hd: 2, hF: [118, 14], hB: [96, 26], fF: [50, 184], fB: [-50, 184] },
  grabCase: { lean: 12, hd: 4, hF: [128, 6], hB: [112, 16], fF: [60, 182], fB: [-60, 182] },
  caseUp: { lean: -14, hd: -10, hF: [10, -160], hB: [-8, -150], fF: [70, 182], fB: [-70, 182] },
  flail: { lean: -4, hd: 10, hF: [90, -60], hB: [-80, -70], fF: [40, 184], fB: [-40, 184] },
  catchHi: { lean: -2, hd: -8, hF: [120, -60], hB: [40, 40], fF: [60, 182], fB: [-60, 182] },
});
const runK = (t0, t1, x0, x1, fc, n) => { const o = []; for (let i = 0; i <= n; i++) { const u = i / n; o.push(k(t0 + (t1 - t0) * u, i % 2 ? 'runup2' : 'runup', x0 + (x1 - x0) * u, null, fc)); } return o; };
const arcP = (a, b, u, h) => { const p = mix(a, b, u); return [p[0], p[1] - h * Math.sin(u * Math.PI)]; };
// ======================= MRBEAST (B) =======================
const B = prep([
  k(0, 'stance', 320, null, -1), k(1.6, 'stance', 320), k(1.68, 'wave', 320, null, -1, 'oo'), k(2.3, ['wave', { hF: [70, -140] }], 320), k(2.45, 'block', 335, null, -1, 'o'), k(2.9, 'stance', 320, null, -1, 'o'),
  k(3.45, 'stance', 320), k(3.55, 'holdOut', 305, null, -1, 'oo'), k(4.4, 'holdOut', 305), k(4.78, ['holdOut', { hF: [92, -40] }], 305, null, -1, 'o'), k(4.86, ['holdOut', { hF: [74, -66] }], 305), k(5.36, ['holdOut', { hF: [62, -80] }], 305),
  k(5.4, 'hurtAir', 360, -220, -1, 'oo'), k(5.65, 'hurtAir', 620, -260, -1), k(5.85, 'skid', 760, null, -1, 'i'), k(6.05, 'kneel', 770, null, -1, 'o'), k(6.3, 'rise', 770), k(6.44, 'rise', 772),
  k(6.45, 'hurtAir', 795, -270, -1, 'oo'), k(6.74, 'hurtAir', 840, -480, -1), k(6.75, 'hurtAir', 852, -492, -1, 'oo'), k(7.04, 'hurtAir', 900, -600, -1), k(7.05, 'hurtAir', 912, -610, -1, 'oo'), k(7.34, 'hurtAir', 945, -560, -1),
  k(7.35, 'hurtAir', 965, -220, -1, 'oo'), k(7.45, 'lieB', 980, -30, -1, 'i'), k(7.75, 'lieB', 980, -30, -1), k(7.9, 'kneel', 980, null, -1, 'o'), k(8.02, 'rise', 980),
  k(8.08, 'raise', 980, null, -1, 'oo'), k(8.2, 'throw', 975, null, -1, 'oo'), k(8.5, ['throw', { lean: 20 }], 975), k(8.75, 'throw', 975), k(8.9, 'aim', 980, null, -1, 'o'), k(9.13, 'aim', 982),
  k(9.15, 'hurt', 1010, null, -1, 'oo'), k(9.3, 'hurtAir', 1280, -200, -1, 'o'), k(9.5, 'skid', 1560, null, -1, 'i'), k(9.7, 'stance2', 1570, null, -1, 'o'), k(9.95, 'smug', 1570, null, -1, 'o'),
  k(10.3, 'point', 1570, null, -1, 'oo'), k(10.9, 'point', 1572), k(11.1, 'smug', 1570, null, -1, 'o'), k(11.55, 'smug', 1570), k(11.62, 'snap', 1580, null, -1, 'oo'), k(11.95, 'snap', 1580), k(12.05, 'point', 1590, null, -1, 'o'), k(12.6, 'point', 1590), k(12.8, 'smug', 1590, null, -1, 'o'),
  k(13.5, 'smug', 1590), ...walk(13.5, 13.95, 1590, 1000, -1, 0.22, 'stance'), k(14.0, 'holdOut', 990, null, -1, 'oo'), k(14.9, 'holdOut', 990), k(15.0, 'raise', 990, null, -1, 'o'), k(15.5, 'raise', 990), k(15.6, 'roar', 990, null, -1, 'oo'), k(16.3, 'roar', 990), k(16.45, 'smug', 990, null, -1, 'o'), k(16.95, 'smug', 990),
  k(17.0, 'catchHi', 985, null, -1, 'oo'), k(17.28, 'caseUp', 992, null, -1, 'o'), k(17.35, 'throw', 980, null, -1, 'oo'), k(17.7, ['throw', { lean: 20 }], 980), k(18.1, 'smug', 990, null, -1, 'o'), k(18.3, 'crouch', 990, null, -1, 'o'),
  k(18.42, 'jump', 880, -220, -1, 'o'), k(18.65, 'tuck', 60, -620, -1), k(18.85, 'tuck', -800, -200, -1), k(18.9, 'land', -850, null, -1, 'i'), k(19.3, 'land', -850), k(19.6, 'smug', -850, null, -1, 'o'), k(20.45, 'smug', -850),
  k(20.55, 'cheer', -850, null, -1, 'oo'), k(21.69, 'cheer', -850), k(21.78, 'hurt', -840, null, -1, 'oo'), k(22.0, 'stance', -850, null, -1, 'o'), k(22.2, 'lookHands', -850, null, -1, 'o'), k(22.9, 'lookHands', -850), k(23.2, 'stance', -850, null, -1, 'o'),
  k(23.3, 'lean', -850, null, 1, 'oo'), k(24.55, 'lean', -850), k(24.62, 'hurt', -875, null, 1, 'oo'), k(24.95, 'block', -880, null, 1, 'o'), k(25.5, 'stance', -880, null, 1, 'o'), k(25.62, 'snap', -880, null, 1, 'oo'), k(26.3, 'snap', -880),
  k(26.4, 'twin', -880, null, 1, 'oo'), k(27.8, ['twin', { lean: 12 }], -875), k(28.3, ['twin', { lean: 14 }], -872), k(29.2, ['twin', { lean: -8 }], -880), k(30.1, ['twin', { lean: -16 }], -890), k(30.5, 'block', -890, null, 1, 'o'), k(30.84, 'block', -890),
  k(30.85, 'hurtAir', -905, -300, 1, 'oo'), k(31.1, 'hurtAir', -1000, -900, 1), k(31.5, 'hurtAir', -1150, -2300, 1), k(39, 'hurtAir', -1150, -2300, 1),
]);
// ======================= SONIC (N) =======================
const scOf = { B: t => 1.04 * (1 + 0.6 * (EASE.oo(clamp((t - T7.BEAST) / 0.4, 0, 1)) - EASE.io(clamp((t - T7.SHRINK) / 0.3, 0, 1)))), N: () => 0.9 };
const FIG = { B: { K: B, seed: 2, who: 'B', ov: null } };
const fRaw = (id, t) => memo('r' + id, t, () => { const f = FIG[id], sc = scOf[id](t), S0 = motion(f.K, t, f.seed, null, 0); S0.y *= sc; if (id === 'N') { S0.tk = 0.66; S0.lk = 1.14; } const J = solve(S0, sc); return { S: S0, J, JR: J }; });
// spin-ball path (homing, dashes, comet); body keys follow it so the camera frames the ball
const bSp = t => fRaw('B', t).J.Sp, bHand = t => fRaw('B', t).J.hF;
function ballN(t) {
  if (t >= 4.95 && t < 5.25) return [-160 + Math.sin(t * 60) * 3, -46];
  if (t >= 5.25 && t < 5.4) { const u = EASE.i((t - 5.25) / 0.15); return mix([-160, -46], add(bSp(5.4), [-50, 20]), u); }
  if (t >= 5.4 && t < 5.8) return arcP(add(bSp(5.4), [-50, 20]), [20, -60], (t - 5.4) / 0.4, 260);
  const H = [[6.15, [20, -60]], [6.45, add(bSp(6.45), [-40, 0])], [6.75, add(bSp(6.75), [-30, 30])], [7.05, add(bSp(7.05), [-30, 30])], [7.35, add(bSp(7.35), [-10, -60])], [7.75, [600, -60]]];
  for (let i = 0; i < H.length - 1; i++) if (t >= H[i][0] && t < H[i + 1][0]) { const u = (t - H[i][0]) / (H[i + 1][0] - H[i][0]); return arcP(H[i][1], H[i + 1][1], i === 0 ? EASE.i(u) : u, i === 0 ? 120 : i === 4 ? 220 : 170); }
  if (t >= 16.5 && t < 17.0) return mix([-450, -60], bHand(17.0), EASE.i((t - 16.5) / 0.5));
  if (t >= 17.0 && t < 17.35) return add(fRaw('B', t).J.hF, [0, 0]);
  if (t >= 17.35 && t < 17.66) return mix(bHand(17.35), [-1150, -430], EASE.i((t - 17.35) / 0.31));
  if (t >= 30.2 && t < 30.85) return mix([-210, -250], add(bSp(30.85), [30, 0]), EASE.i((t - 30.2) / 0.65));
  if (t >= 30.85 && t < 31.25) return arcP(add(bSp(30.85), [30, 0]), [-700, -420], (t - 30.85) / 0.4, 260);
  return null; }
const isBall = t => !!ballN(t);
const ballKeys = (a, b) => { const o = []; for (let t = a; t < b - 1e-6; t += 0.05) { const p = ballN(+t.toFixed(3)); o.push(k(+t.toFixed(3), 'tuck', p[0], p[1] + 40, 1, 'l')); } return o; };
const N = prep([
  k(0, 'runup', -1600, null, 1), k(2.4, 'runup', -1500, null, 1), k(2.5, 'runup2', -600, null, 1, 'l'), k(2.56, 'skid', -230, null, 1, 'i'), k(2.68, 'skid', -186, null, 1), k(2.8, 'wag', -180, null, 1, 'o'),
  k(3.0, ['wag', { hF: [118, -82] }], -180), k(3.15, 'wag', -180), k(3.3, ['wag', { hF: [118, -82] }], -180), k(3.45, 'stance2', -180, null, 1, 'o'), k(4.3, 'stance2', -180), k(4.38, 'crouch', -180, null, 1, 'o'), k(4.45, 'toss', -180, null, 1, 'oo'),
  k(4.7, 'stance2', -180, null, 1, 'o'), k(4.9, 'crouch', -170, null, 1, 'o'), ...ballKeys(4.95, 5.8), k(5.85, 'land', 20, null, 1, 'i'), k(6.05, 'stance2', 20, null, 1, 'o'), k(6.12, 'crouch', 20, null, 1, 'o'),
  ...ballKeys(6.15, 7.75), k(7.8, 'land', 600, null, 1, 'i'), k(8.0, 'stance2', 600, null, 1, 'o'), k(8.15, 'block', 600, null, 1, 'o'), k(8.85, ['block', { lean: -8 }], 592),
  k(8.95, 'dash', 700, null, 1, 'o'), k(9.08, 'jump', 800, -150, 1, 'o'), k(9.15, 'airKick', 860, -200, 1, 'oo'), k(9.3, 'tuck', 850, -150, 1, 'o'), k(9.45, 'land', 840, null, 1, 'i'), k(9.65, 'stance2', 840, null, 1, 'o'),
  k(10.05, 'crouch', 830, null, 1, 'o'), k(10.25, 'dash', 900, null, 1, 'o'), k(10.4, 'skid', 1000, null, 1, 'i'), k(10.72, 'skid', 1080, null, 1), k(10.82, 'flail', 1085, null, 1, 'o'), k(11.03, ['flail', { hd: 18 }], 1085),
  k(11.05, 'hurtAir', 1050, -220, 1, 'oo'), k(11.3, 'hurtAir', 950, -130, 1), k(11.45, 'lieB', 900, -30, 1, 'i'), k(11.65, 'lieB', 900, -30, 1), k(11.8, 'kneel', 900, null, 1, 'o'), k(12.0, 'rise', 900), k(12.28, 'rise', 900),
  k(12.3, 'hurtAir', 860, -250, 1, 'oo'), k(12.55, 'hurtAir', -420, -330, 1, 'l'), k(12.7, 'hurtAir', -450, -150, 1), k(14.5, 'kneel', -450, null, 1), k(14.62, 'rise', -450, null, 1, 'oo'), k(14.85, 'stance2', -450, null, 1, 'o'),
  k(16.35, 'stance2', -450), k(16.45, 'crouch', -450, null, 1, 'o'), ...ballKeys(16.5, 17.66), k(17.7, 'hurtAir', -1150, -400, 1), k(21.6, 'hurtAir', -1150, -400, 1),
  k(21.7, 'runup', -1800, null, 1), k(21.765, 'runup2', -750, null, 1, 'l'), k(21.83, 'runup', 300, null, 1, 'l'), k(22.85, 'runup', 300, null, 1),
  k(22.9, 'stance', -200, null, -1), k(23.0, 'wag', -200, null, -1, 'oo'), k(23.25, ['wag', { hF: [118, -82] }], -200), k(23.45, 'wag', -200), k(23.75, 'stance2', -200, null, -1, 'o'), k(23.95, 'power', -200, null, -1, 'o'), k(24.55, 'power', -200),
  k(24.6, 'roar', -200, -80, -1, 'oo'), k(25.2, ['roar', { hd: -12 }], -200, -80), k(25.4, 'float', -200, -80, -1, 'o'), k(26.3, 'float', -200, -80),
  k(26.4, 'twin', -200, null, -1, 'oo'), k(27.8, ['twin', { lean: -10 }], -195), k(28.3, ['twin', { lean: -14 }], -190), k(29.2, ['twin', { lean: 20 }], -200), k(30.1, ['twin', { lean: 26 }], -210), k(30.16, 'crouch', -210, null, -1, 'o'),
  ...ballKeys(30.2, 31.25).map(q => ({ ...q, fc: -1 })), k(31.3, 'float', -700, -380, -1, 'o'), k(33.5, 'float', -700, -400, -1), k(33.7, 'land', -700, null, -1, 'i'), k(34.0, 'stance', -700, null, -1, 'o'),
  k(34.4, 'roar', -700, null, -1, 'oo'), k(34.9, 'stance', -700, null, -1, 'o'), k(36.3, 'stance', -700), k(36.4, 'wag', -700, null, -1, 'oo'), k(36.6, ['wag', { hF: [118, -82] }], -700), k(36.75, 'wag', -700), k(36.9, ['wag', { hF: [118, -82] }], -700),
  k(37.1, 'wag', -700), k(37.4, 'point', -700, null, -1, 'o'), k(39.0, ['point', { hF: [150, -40] }], -700),
]);
FIG.N = { K: N, seed: 1, who: 'N', ov: null };
const SUPA = t => t >= T7.SUPER && t < T7.DETR ? 1 : 0;
const rotOf = (id, t) => 0;
// ======================= STATE TRACKS =======================
const EX = {
  N: [[0, 'smirk'], [2.56, 'grin'], [2.8, 'smirk'], [3.6, 'serious'], [4.2, 'smirk'], [4.5, 'grin'], [4.9, 'angry'], [5.85, 'grin'], [6.12, 'angry'], [7.8, 'smirk'], [8.15, 'angry'], [8.95, 'shout'], [9.45, 'smirk'],
    [10.05, 'angry'], [10.4, 'shock'], [10.82, 'pain'], [11.05, 'pain'], [11.8, 'angry'], [12.3, 'pain'], [14.62, 'shock'], [15.2, 'angry'], [16.45, 'yell'], [17.0, 'shock'], [17.35, 'pain'],
    [22.9, 'smirk'], [23.0, 'wink'], [23.5, 'smirk'], [23.95, 'serious'], [24.6, 'yell'], [25.0, 'grin'], [25.4, 'smirk'], [26.4, 'yell'], [27.4, 'pain'], [28.9, 'angry'], [29.4, 'yell'], [30.16, 'angry'], [31.3, 'smirk'],
    [33.7, 'smirk'], [34.4, 'grin'], [35, 'smirk'], [36.4, 'wink'], [36.7, 'grin'], [37.4, 'smirk']],
  B: [[0, 'grin'], [1.68, 'grin'], [2.45, 'shock'], [2.9, 'smirk'], [3.55, 'grin'], [4.86, 'grin'], [5.2, 'shock'], [5.4, 'pain'], [6.3, 'angry'], [6.45, 'pain'], [7.9, 'angry'], [8.08, 'shout'], [8.5, 'grin'], [8.9, 'shock'], [9.15, 'pain'],
    [9.7, 'angry'], [9.95, 'smirk'], [10.3, 'shout'], [10.9, 'grin'], [11.62, 'smirk'], [12.0, 'shout'], [12.6, 'grin'], [13.5, 'smirk'], [14.0, 'grin'], [15.6, 'yell'], [16.3, 'grin'], [17.0, 'smirk'], [17.35, 'shout'], [18.1, 'grin'],
    [18.4, 'yell'], [19.6, 'smirk'], [20.55, 'grin'], [21.78, 'shock'], [22.2, 'shock'], [23.3, 'shock'], [24.62, 'pain'], [24.95, 'shock'], [25.5, 'angry'], [26.4, 'yell'], [27.4, 'grin'], [28.9, 'shock'], [29.4, 'pain'], [30.5, 'shock'], [30.85, 'pain']],
};
const GLW = { N: [[0, 0], [24.5, 0], [24.6, 1], [34.4, 1], [34.45, 0]], B: [[0, 0], [15.5, 0], [15.6, 1], [21.8, 1], [21.9, 0], [26.4, 0], [26.5, 0.7], [30.85, 0.7], [30.9, 0]] };
const DMG = { N: [[0, 0], [11.0, 0], [11.1, 0.3], [17.6, 0.3], [17.7, 0.7], [22.8, 0.7], [22.9, 0.2], [24.5, 0.2], [24.6, 0]], B: [[0, 0], [5.35, 0], [5.45, 0.3], [7.3, 0.3], [7.4, 0.6], [15.5, 0.6], [15.6, 0], [24.5, 0], [24.65, 0.3], [30.8, 0.3], [30.9, 1]] };
const HANDS = { B: [[0, 'fist'], [1.65, 'palm'], [2.4, 'fist'], [3.5, 'palm'], [5.4, 'fist'], [8.0, 'palm'], [9.15, 'fist'], [10.25, 'thumb'], [10.95, 'fist'], [11.58, 'palm'], [12.0, 'thumb'], [12.7, 'fist'], [13.95, 'palm'], [15.55, 'fist'],
  [16.95, 'palm'], [17.6, 'fist'], [20.5, 'palm'], [21.75, 'fist'], [22.15, 'palm'], [23.25, 'fist'], [25.6, 'palm'], [26.35, 'palm'], [30.5, 'fist']], N: [[0, 'fist'], [2.75, 'thumb'], [3.45, 'fist'], [4.4, 'palm'], [4.7, 'fist'], [22.95, 'thumb'], [23.75, 'fist'], [26.35, 'palm'], [30.15, 'fist'], [36.35, 'thumb'], [37.35, 'fist']] };
const TALK = [['B', 1.7, 2.3], ['B', 3.58, 4.2], ['B', 10.35, 10.85], ['B', 11.65, 12.2], ['B', 14.05, 14.55], ['B', 22.3, 22.8], ['B', 25.6, 26.25], ['N', 2.78, 3.4], ['N', 14.62, 14.95], ['N', 22.95, 23.6], ['N', 25.0, 25.5], ['N', 36.6, 37.6]];
const mouthT = (id, t) => { for (const [w, a, b] of TALK) if (w === id && t >= a && t <= b) return 0.45 + 0.45 * Math.sin((t - a) * 23) * Math.sin((t - a) * 9 + 1); return 0; };
const auraA = { N: t => track([[0, 0], [4.9, 0], [5.0, 0.6], [5.8, 0], [6.12, 0], [6.2, 0.5], [7.75, 0], [8.9, 0], [8.95, 0.6], [9.4, 0], [16.4, 0], [16.5, 0.6], [17.6, 0], [23.9, 0], [24.3, 0.5], [24.6, 1.3], [25.4, 1.0], [26.4, 0.75], [30.1, 0.75], [30.2, 1.3], [31.3, 1.0], [34.4, 0.8], [34.6, 0]], t),
  B: t => track([[0, 0], [8.0, 0], [8.1, 0.8], [8.9, 0.4], [9.15, 0], [15.5, 0], [15.6, 1.2], [16.4, 0.8], [21.75, 0.8], [21.9, 0], [25.6, 0], [26.4, 1.1], [30.85, 1.1], [30.9, 0]], t) };
const raAt = t => auraA.N(t), maAt = t => auraA.B(t);
const auraKind = (id, t) => id === 'B' ? 'money' : (SUPA(t) ? 'super' : 'sky');
// ---------- aim fixes ----------
const AIMS = [{ id: 'N', t: T7.KICK, key: 'fF', tgt: () => add(fRaw('B', T7.KICK).J.Sp, [-20, -10]), a: 8.95, b: 9.35 }];
const rotJ = (J, r) => { const o = { ...J }; o.rot = r; return o; };
const aimD = {};
function aimOv(id) { const list = AIMS.filter(a => a.id === id); if (!list.length) return null;
  return (Sx, tt) => { for (const A of list) { if (tt < A.a || tt > A.b) continue; const key = id + A.t; if (!aimD[key]) { const r = fRaw(id, A.t).JR[A.key], g = A.tgt(); aimD[key] = [(g[0] - r[0]) / scOf[id](A.t), (g[1] - r[1]) / scOf[id](A.t)]; }
      const d = aimD[key], w = sstep(A.a, A.a + (A.t - A.a) * 0.7, tt) * (1 - sstep(A.t + (A.b - A.t) * 0.3, A.b, tt)); Sx.x += d[0] * w; if (!A.gx) Sx.y += d[1] * w; } return Sx; }; }
FIG.N.ov = aimOv('N');
const fighter = (id, t) => memo(id, t, () => { const f = FIG[id], sc = scOf[id](t), S0 = motion(f.K, t, f.seed, f.ov, 0); S0.y *= sc; if (id === 'N') { S0.tk = 0.66; S0.lk = 1.14; } const J0 = solve(S0, sc); return { S: S0, J: J0, JR: J0, rot: 0 }; });
const fighterN = t => fighter('N', t), fighterB = t => fighter('B', t);
const KEY = { N: fighterN, B: fighterB };
const jp = (id, t, key) => KEY[id](t).JR[key];
const visible = (id, t) => id === 'N' ? (t >= 2.4 && !(t > 12.72 && t < 14.5) && !(t > 17.68 && t < 21.7) && !(t > 21.84 && t < 22.9)) : t < 31.5;
const ST = (id, t) => ({ who: FIG[id].who, ...exprB(EX[id], t), eyeGlow: track(GLW[id], t), dmg: track(DMG[id], t), hand: step(HANDS[id], t, 'fist'), handB: (t > 26.35 && t < 30.15) || (id === 'B' && t > 20.5 && t < 21.75) ? 'palm' : 'fist',
  sweat: id === 'B' && (t > 22.2 && t < 23.9 || t > 29.2 && t < 30.85), super: id === 'N' ? SUPA(t) : 0, hsq: id === 'N' ? 1.42 : 1 });

// ======================= MONEY CANNON (replaces the doll beat 9.55-12.9) =======================
const CNX = 1850, CN = { DROP: 9.55, LAND: 9.98, AIM0: 10.36, AIM1: 10.56, FIRE: 10.97, GONE: 12.9 };
const cnTgt = () => fRaw('N', T7.LHIT).J.Sp;
function cannonGeo(t) { const piv = [CNX - 20, -235], tg = cnTgt(), aim = Math.atan2(tg[1] - piv[1], tg[0] - piv[0]);
  const up = Math.PI + 0.55, a = t < CN.AIM0 ? up : t < CN.AIM1 ? lerp(up, aim, EASE.oo((t - CN.AIM0) / (CN.AIM1 - CN.AIM0))) : aim + (t > CN.FIRE ? -0.12 * Math.exp(-(t - CN.FIRE) * 7) * Math.sin(Math.min(1, (t - CN.FIRE) * 12) * Math.PI) : 0);
  const rec = t > CN.FIRE ? 70 * Math.exp(-(t - CN.FIRE) * 6) * Math.min(1, (t - CN.FIRE) * 40) : 0, d = [Math.cos(a), Math.sin(a)];
  const drop = t < CN.LAND ? -1600 * Math.pow(1 - clamp((t - CN.DROP) / (CN.LAND - CN.DROP), 0, 1), 2) : 0;
  const sq = t > CN.LAND && t < CN.LAND + 0.3 ? Math.sin((t - CN.LAND) / 0.3 * Math.PI) * 0.12 * Math.exp(-(t - CN.LAND) * 6) : 0;
  const p2 = [piv[0] - d[0] * rec, piv[1] + drop - d[1] * rec]; return { piv: p2, a, d, muz: add(p2, mul(d, 430)), drop, sq }; }
function moneyCannon(ctx, t, al = 1) { if (t < CN.DROP || t > CN.GONE + 0.4 || al <= 0) return; const G = cannonGeo(t); ctx.save(); ctx.globalAlpha *= al;
  const GRN = '#1f7a45', GRNS = '#0f4d2a', GRNH = '#47b26f', GLD = '#f5c542', GLDS = '#b8861b', ink = (w = 8) => { ctx.lineWidth = w; ctx.strokeStyle = INK; ctx.lineJoin = 'round'; ctx.stroke(); };
  ctx.save(); ctx.translate(CNX, G.drop); ctx.scale(1 + G.sq, 1 - G.sq);
  // carriage + two big gold wheels
  ctx.beginPath(); ctx.moveTo(-200, -60); ctx.lineTo(170, -60); ctx.lineTo(110, -230); ctx.lineTo(-120, -250); ctx.closePath(); ctx.fillStyle = GRNS; ctx.fill(); ink(9);
  ctx.beginPath(); ctx.moveTo(-180, -80); ctx.lineTo(150, -80); ctx.lineTo(120, -110); ctx.lineTo(-160, -110); ctx.closePath(); ctx.fillStyle = GLDS; ctx.fill();
  for (const wx of [-130, 110]) { ctx.save(); ctx.translate(wx, -88); ctx.beginPath(); ctx.arc(0, 0, 88, 0, TAU); ctx.fillStyle = GLD; ctx.fill(); ink(9); ctx.beginPath(); ctx.arc(0, 0, 66, 0, TAU); ctx.fillStyle = GLDS; ctx.fill(); ink(5);
    ctx.rotate(t * 0.3); for (let i = 0; i < 8; i++) { ctx.rotate(TAU / 8); ctx.beginPath(); ctx.rect(-5, 0, 10, 64); ctx.fillStyle = GLD; ctx.fill(); ink(3); }
    ctx.beginPath(); ctx.arc(0, 0, 18, 0, TAU); ctx.fillStyle = GLD; ctx.fill(); ink(5); ctx.restore(); }
  ctx.restore();
  // barrel (tapered, banded, $ emblem), drawn along its axis
  ctx.save(); ctx.translate(G.piv[0], G.piv[1]); ctx.rotate(G.a); if (Math.cos(G.a) < 0) ctx.scale(1, -1); const L = 430;
  const shake = t > 10.56 && t < CN.FIRE ? Math.sin(t * 90) * 3 * (t - 10.56) / 0.4 : 0; ctx.translate(0, shake);
  ctx.beginPath(); ctx.moveTo(-90, -78); ctx.lineTo(L - 30, -64); ctx.lineTo(L - 30, 64); ctx.lineTo(-90, 78); ctx.arc(-90, 0, 78, Math.PI / 2, Math.PI * 1.5); ctx.closePath();
  ctx.fillStyle = lg(ctx, 0, -78, 0, 78, [[0, GRNH], [0.35, GRN], [1, GRNS]]); ctx.fill(); ink(9);
  for (const bx of [40, 190, 330]) { ctx.beginPath(); ctx.rect(bx, -74 + bx * 0.03, 26, 148 - bx * 0.06); ctx.fillStyle = lg(ctx, 0, -74, 0, 74, [[0, '#fff1a8'], [0.4, GLD], [1, GLDS]]); ctx.fill(); ink(5); }
  ctx.beginPath(); ctx.ellipse(L - 30, 0, 26, 92, 0, 0, TAU); ctx.fillStyle = lg(ctx, 0, -92, 0, 92, [[0, '#fff1a8'], [0.5, GLD], [1, GLDS]]); ctx.fill(); ink(8);
  ctx.beginPath(); ctx.ellipse(L - 22, 0, 16, 62, 0, 0, TAU); ctx.fillStyle = '#06140b'; ctx.fill();
  // bills stuffed in the muzzle before firing
  if (t < CN.FIRE) for (let i = 0; i < 4; i++) $.bill(ctx, L - 20 + 18, -30 + i * 20, 1.1, Math.PI / 2 + Math.sin(i * 2 + t * 6) * 0.25, 1, 1);
  ctx.restore();
  { const e = add(G.piv, mul(G.d, 115)); ctx.save(); ctx.translate(e[0], e[1]); ctx.beginPath(); ctx.arc(0, 0, 44, 0, TAU); ctx.fillStyle = GLD; ctx.fill(); ink(6);
    ctx.fillStyle = GRNS; ctx.font = '62px MB'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('$', 0, 3); ctx.restore(); }
  // charge glow + bills sucked into the muzzle
  if (t > 10.56 && t < CN.FIRE) { const c = (t - 10.56) / (CN.FIRE - 10.56); ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, G.muz[0], G.muz[1], 90 + 160 * c, '90,255,150', 0.25 + 0.5 * c); ctx.restore();
    for (let i = 0; i < 10; i++) { const ph = (t * 2.2 + hash(i)) % 1, an = hash(i * 3) * TAU + t * 2, r = 380 * (1 - ph); $.bill(ctx, G.muz[0] + Math.cos(an) * r, G.muz[1] + Math.sin(an) * r * 0.7, 1.0 * (1 - ph * 0.5), an + ph * 6, Math.cos(t * 12 + i), clamp(ph * 3, 0, 1) * c); } }
  ctx.restore(); }
// the cash wave: a curved green shock front packed with bills, muzzle -> Sonic (FIRE..LHIT) and on past him
function cashWave(ctx, t) { const a = t - CN.FIRE; if (a < 0 || a > 0.55) return; const G = cannonGeo(CN.FIRE), tg = cnTgt(), D = Math.hypot(tg[0] - G.muz[0], tg[1] - G.muz[1]), d = G.d;
  const dist = a < 0.08 ? D * EASE.i(a / 0.08) : D + (a - 0.08) * 2200, f = add(G.muz, mul(d, dist)), n = [-d[1], d[0]], fade = clamp(1 - (a - 0.15) / 0.4, 0, 1), wdt = 120 + dist * 0.35;
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  ctx.fillStyle = lg(ctx, G.muz[0], G.muz[1], f[0], f[1], [[0, 'rgba(60,230,110,0)'], [0.7, `rgba(60,230,110,${0.35 * fade})`], [1, `rgba(200,255,210,${0.75 * fade})`]]);
  ctx.beginPath(); ctx.moveTo(G.muz[0] + n[0] * 60, G.muz[1] + n[1] * 60); ctx.lineTo(f[0] + n[0] * wdt, f[1] + n[1] * wdt); ctx.quadraticCurveTo(f[0] + d[0] * 90, f[1] + d[1] * 90, f[0] - n[0] * wdt, f[1] - n[1] * wdt); ctx.lineTo(G.muz[0] - n[0] * 60, G.muz[1] - n[1] * 60); ctx.closePath(); ctx.fill();
  if (a < 0.12) glow(ctx, G.muz[0], G.muz[1], 260, '200,255,210', 0.9 * (1 - a / 0.12)); ctx.restore();
  for (let i = 0; i < 34; i++) { const v = (hash(i * 7) - 0.5) * 2, back = hash(i * 3) * 0.45, q = add(add(G.muz, mul(d, dist * (1 - back * (1 - Math.abs(v) * 0.3)))), mul(n, v * wdt * (1 - back))); $.bill(ctx, q[0], q[1], 1.2 + hash(i) * 0.8, Math.atan2(d[1], d[0]) + v + a * 8 * (hash(i * 5) - 0.5), Math.cos(a * 30 + i), fade); } }
// ======================= CAMERA =======================
const CU = (id, tt, key, o = [0, 0]) => { const p = fRaw(id, tt).J[key]; return [p[0] + o[0], p[1] + o[1]]; };
const CAM = [
  C(0, 320, -330, 1.35, 's'), C(1.6, 320, -330, 1.35, 's'), C(2.38, 312, -330, 1.42),
  C(2.4, -60, -330, 1.18, 's'), C(2.7, -140, -330, 1.2), C(2.72, -180, -300, 1.9, 's'), C(3.46, -180, -310, 2.0),
  C(3.48, 300, -320, 1.6, 's'), C(4.4, 300, -320, 1.72), C(4.42, 70, -360, 0.9, 's'), C(4.95, 60, -360, 0.92),
  C(4.97, -150, -150, 2.0, 's'), C(5.24, -150, -150, 2.35), C(5.26, 100, -330, 1.0, 's'), C(6.1, 450, -330, 1.0),
  C(6.12, 700, -500, 0.85, 's'), C(7.7, 800, -450, 0.85), C(7.72, 980, -330, 1.4, 's'), C(8.15, 980, -340, 1.5),
  C(8.17, 760, -420, 0.75, 's'), C(8.9, 760, -420, 0.78), C(8.92, 900, -330, 1.0, 's'), C(9.5, 1000, -330, 1.0),
  C(9.52, 1500, -450, 0.75, 's'), C(10.1, 1480, -430, 0.78), C(10.12, 900, -330, 1.0, 's'), C(10.85, 1050, -330, 1.05),
  C(10.87, ...add(cannonGeo(10.9).muz, [60, 0]), 1.45, 's'), C(10.98, ...add(cannonGeo(10.9).muz, [60, 0]), 1.6), C(11.0, 1000, -400, 0.9, 's'), C(11.58, 960, -380, 0.95),
  C(11.6, 1570, -360, 1.55, 's'), C(11.88, 1570, -360, 1.65), C(11.9, 1200, -330, 1.0, 's'), C(12.28, 960, -330, 1.0),
  C(12.32, 300, -380, 0.85, 's'), C(13.5, -380, -420, 0.85), C(13.52, 1000, -330, 1.35, 's'), C(14.15, 960, -330, 1.42),
  C(14.17, 880, -420, 2.5, 's'), C(14.58, 880, -440, 2.75), C(14.6, -450, -300, 1.6, 's'), C(14.98, -450, -300, 1.7),
  C(15.0, 990, -450, 1.0, 's'), C(15.58, 990, -480, 1.0), C(15.6, 980, -650, 0.72, 's'), C(16.4, 900, -650, 0.7),
  C(16.42, -450, -330, 1.16, 's'), C(16.98, 600, -420, 1.16), C(17.0, ...CU('B', 17.05, 'hF', [0, 20]), 1.8, 's'), C(17.33, ...CU('B', 17.05, 'hF', [0, 20]), 1.95),
  C(17.35, 600, -560, 1.16, 's'), C(17.66, -1100, -560, 1.16), C(18.35, -1100, -540, 1.16), C(18.37, 990, -600, 1.16, 's'), C(19.38, -850, -600, 1.16),
  C(19.4, -1280, -170, 1.3, 's'), C(20.5, -1300, -190, 1.4), C(20.52, -850, -700, 0.85, 's'), C(22.18, -850, -720, 0.88),
  C(22.2, -850, -340, 1.3, 's'), C(22.88, -850, -330, 1.85), C(22.9, -200, -240, 1.6, 's'), C(23.6, -200, -260, 1.75),
  C(23.62, -850, -330, 1.5, 's'), C(23.88, -850, -330, 1.56), C(23.9, -500, -420, 0.85, 's'), C(24.58, -480, -420, 0.86),
  C(24.6, -200, -240, 1.25, 's'), C(24.75, -200, -280, 1.75), C(25.48, -200, -290, 1.85), C(25.5, -860, -330, 1.6, 's'), C(26.38, -860, -340, 1.7),
  C(26.4, -525, -450, 0.8, 's'), C(28.28, -525, -470, 0.82), C(28.3, -525, -470, 0.82, 's'), C(28.9, -700, -380, 1.4, 's'), C(29.4, -700, -380, 1.5), C(29.42, -330, -380, 1.4, 's'), C(29.9, -330, -380, 1.5),
  C(29.92, -525, -450, 0.8, 's'), C(30.18, -525, -450, 0.82), C(30.2, -450, -350, 0.95, 's'), C(30.85, -800, -350, 1.0),
  C(30.87, -950, -600, 1.2, 's'), C(31.48, -1100, -1600, 1.2), C(31.5, -1100, -1600, 1.2, 's'),
  C(33.5, -700, -330, 1.0, 's'), C(34.98, -700, -330, 1.1), C(35.0, -700, -330, 1.1, 's'), C(36.3, -700, -300, 1.5, 's'), C(37.5, -700, -300, 1.6), C(39.0, -700, -310, 1.72),
];
const WHIPS = [[6.12, 1], [8.92, 1], [9.52, 1], [11.9, -1], [15.6, 1], [17.35, -1], [18.37, -1], [22.9, 1], [26.4, 1], [33.5, -1], [29.42, 1]];
const whipOff = t => { let o = 0, v = 0; for (const [c, d] of WHIPS) { const a = t - c; if (a > -0.1 && a < 0) { const u = (a + 0.1) / 0.1; o += d * u * u * u; v = Math.max(v, u * u); } else if (a >= 0 && a < 0.12) { const u = a / 0.12; o -= d * Math.pow(1 - u, 3); v = Math.max(v, (1 - u) * (1 - u)); } } return [o, v]; };
const SHAKE = [[2.56, 14, 0.3], [5.4, 50, 0.8], [6.45, 12, 0.2], [6.75, 12, 0.2], [7.05, 14, 0.2], [7.35, 40, 0.6], [8.15, 6, 0.8], [9.15, 22, 0.4], [9.6, 20, 0.6], [11.05, 30, 0.5], [12.3, 40, 0.5], [12.55, 50, 1.2],
  [15.6, 50, 1.1], [17.0, 10, 0.2], [17.65, 50, 1.3], [18.9, 80, 1.1], [21.7, 20, 0.3], [24.6, 60, 1.0], [26.6, 30, 0.5], [26.7, 7, 3.4], [28.15, 30, 0.8], [30.85, 70, 0.7], [33.7, 30, 0.5], [34.4, 16, 0.4]];
const FLASH = [[2.4, 0.2, 0.15, '120,200,255'], [5.4, 0.35, 0.2, '170,220,255'], [7.35, 0.3, 0.2, '170,220,255'], [10.97, 0.3, 0.2, '160,255,190'], [11.05, 0.4, 0.25, '120,255,150'], [12.3, 0.3, 0.2], [15.6, 0.55, 0.35, '120,255,150'], [18.9, 0.4, 0.3, '120,255,150'],
  [21.7, 0.35, 0.15, '120,200,255'], [24.6, 0.4, 0.3, '255,230,120'], [26.6, 0.3, 0.2, '255,240,200'], [30.85, 0.3, 0.15, '255,250,240'], [34.4, 0.4, 0.25, '180,220,255'], [36.4, 0.3, 0.2, '120,200,255']];
const IMPACT = [5.4, 6.45, 6.75, 7.05, 7.35, 9.15, 11.05, 12.3, 12.55, 15.6, 17.0, 17.65, 18.9, 24.6, 26.6, 30.85];
const IFMAP = { 5.4: ['inv', 6], 7.35: ['bw', 4], 9.15: ['cyan', 4], 11.05: ['green', 6], 12.3: ['bw', 4], 15.6: ['green', 6], 18.9: ['bw', 5], 24.6: ['goldsil', 8], 30.85: ['spark', 12] };
const HSAMP = { 5.4: 30, 6.45: 8, 6.75: 8, 7.05: 10, 7.35: 22, 9.15: 16, 11.05: 22, 12.3: 26, 12.55: 20, 15.6: 26, 17.0: 8, 17.65: 24, 18.9: 34, 24.6: 30, 26.6: 18, 30.85: 36 };
const DECALS = [{ t: 7.35, x: 980, s: 0.9, seed: 1 }, { t: 18.9, x: -850, s: 1.8, seed: 3 }, { t: 30.85, x: -890, s: 1.6, seed: 4 }];
const FISS = [[7.35, 980, 0.9, 1, SKY, 0.5], [15.6, 990, 1.4, 2, MONEY, 0.8], [18.9, -850, 2.0, 3, MONEY, 0.6], [24.6, -200, 1.3, 4, GOLD, 0.8], [26.6, -525, 1.2, 5, GOLD, 1.0], [30.85, -890, 2.2, 6, GOLD, 0.5]];
const ROCKS = [[15.6, 990, 1.3, 2, 16, 'lift', MONEY, 700, 1.6], [18.9, -850, 1.8, 3, 24, 'fling', MONEY], [24.6, -200, 1.2, 4, 18, 'lift', GOLD, 700, 1.8], [26.7, -525, 1.3, 5, 20, 'lift', '255,240,200', 900, 2.0], [30.85, -890, 1.8, 6, 24, 'fling', '255,220,140'],
  [12.55, -450, 1.0, 7, 12, 'fling', '200,200,220'], [17.65, -1150, 1.3, 8, 16, 'fling', '200,200,220']];
const HITS = [[9.15, 'N', 'fF', 1.2, SKY]];
const SLAMS = [[2.56, -200, 0.5, SKY], [5.4, 300, 1.2, SKY], [7.35, 980, 1.4, SKY], [9.5, 1560, 0.6, '255,255,255'], [11.05, 1085, 1.0, MONEY], [9.98, CNX, 0.9, MONEY], [12.3, 900, 1.0, '255,220,120'], [12.55, -450, 1.4, '220,220,240'], [15.6, 990, 2.0, MONEY],
  [17.65, -1150, 1.8, '220,220,240'], [18.9, -850, 3.0, MONEY], [24.6, -200, 2.4, GOLD], [26.6, -525, 1.6, GOLD], [30.85, -890, 2.6, '255,240,200'], [33.7, -700, 1.2, GOLD], [34.4, -700, 1.0, SKY]];
const DUSTS = [[2.56, -200, 0.7, 1], [5.85, 760, 0.7, 2], [7.35, 980, 1.2, 3], [7.8, 600, 0.6, 4], [9.5, 1560, 0.7, 5], [9.98, CNX, 1.1, 22], [10.5, 1040, 0.8, 6], [11.45, 900, 0.7, 7], [12.6, -450, 1.8, 8], [13.0, -350, 1.4, 9], [15.6, 990, 1.4, 10],
  [17.7, -1150, 1.0, 11], [18.1, -1000, 0.8, 12], [18.9, -850, 1.1, 13], [24.6, -200, 1.4, 14], [26.6, -525, 1.2, 15], [30.85, -890, 2.0, 16], [33.7, -700, 1.0, 17]];
const CRATERS = [[7.35, 980, 0.8, 2], [18.9, -850, 1.6, 3], [30.85, -890, 1.5, 4]];
const GSMOKE = [[12.6, -450, 0.6], [17.7, -1150, 0.32], [18.9, -850, 0.26], [30.85, -890, 0.6]];
const SPEED = [[2.4, 2.56, 1, '160,220,255'], [5.25, 5.4, 1, '160,220,255'], [6.15, 7.4, 0.5, '160,220,255'], [10.25, 10.4, 0.6, '255,255,255'], [12.3, 12.55, 0.9, '255,255,255'], [15.6, 16.0, 0.8, '160,255,180'], [16.5, 17.0, 0.6, '160,220,255'],
  [17.35, 17.65, 0.9, '255,255,255'], [21.7, 21.84, 1, '160,220,255'], [24.6, 25.1, 1, '255,230,140'], [26.6, 28.25, 0.35, '255,255,255'], [30.2, 30.85, 1, '255,220,120']];
const RINGS = [[5.4, 'dash', 1.2, 0.5], [7.35, [980, -60], 1.4, 0.6], [11.05, 'lhit', 1.2, 0.5], [12.55, [-450, -300], 1.6, 0.7], [15.6, [990, -500], 2.0, 0.8], [17.65, [-1150, -430], 1.6, 0.6], [18.9, [-850, -60], 2.6, 0.9],
  [24.6, [-200, -300], 2.2, 0.9], [26.6, 'cl', 2.2, 0.8], [30.85, 'big', 1.8, 0.6]];
const FLARES = [[5.4, 'dash', 1.0, '170,220,255', 0.5], [15.6, [990, -600], 1.5, '120,255,150', 0.9], [24.6, [-200, -140], 1.5, '255,220,90', 0.8], [26.6, 'cl', 1.3, '255,240,200', 0.8], [30.85, 'big', 1.7, '255,200,90', 0.8]];
const DUTCH = { 1.6: -0.04, 2.72: 0.06, 3.48: -0.05, 4.97: 0.07, 6.12: -0.05, 7.72: 0.05, 9.52: -0.07, 10.87: 0.05, 11.6: -0.06, 12.32: 0.05, 14.17: -0.06, 14.6: 0.06, 15.6: -0.08, 17.0: 0.06, 17.35: -0.05,
  19.4: 0.04, 20.52: -0.07, 22.2: 0.03, 22.9: 0.08, 23.62: -0.05, 24.6: 0.1, 25.5: -0.06, 28.9: -0.06, 29.42: 0.06, 30.2: -0.05, 30.87: 0.08, 33.5: 0.04, 36.3: -0.04 };
const DOLLX = 1700;
const POI = [[8.17, 8.9, 120, -1000, 1080, 0], [10.12, 10.85, 1250, -560, 1640, 0], [9.52, 10.1, CNX - 260, -700, CNX + 260, 0], [12.32, 13.5, -700, -760, -200, 0], [15.0, 15.58, 760, -760, 1220, 0], [15.6, 16.4, 680, -1150, 1300, 0], 
  [20.52, 22.18, -1150, -1150, -550, 0], [26.4, 28.28, -1020, -700, -60, 0], [29.92, 30.18, -1020, -700, -60, 0]];
const SPECIAL = [[0, T7.HOOK, 'hook'], [T7.M1A, T7.M1B, 'moon1'], [T7.M2A, T7.M2B, 'moon2'], [T7.M3A, T7.M3B, 'moon3']];
const specialAt = t => { for (const s of SPECIAL) if (t >= s[0] && t < s[1]) return s[2]; return null; };
const CUTS = CAM.filter(c => c[2] === 's').map(c => c[0]);
const BOUNDS = [...CUTS.map(s2o), ...SEG_BOUNDS, ...SPECIAL.map(s => s2o(s[0])), ...SPECIAL.map(s => s2o(s[1]))].sort((a, b) => a - b);
export function subT(tf, o) { let t = Math.max(0, tf + o); for (const b of BOUNDS) { if (tf < b && t >= b) t = b - 1e-4; if (t < b && tf >= b) t = b; } return t; }
const shotOf = t => { let s = 0; for (const c of CUTS) if (c <= t + 1e-9) s = c; return s; };
const bbR = (id, t) => { const F0 = KEY[id](t); return bboxJ(F0.J, id === 'N' ? 1.45 : 1.15); };
function subjects(t) { const o = []; for (const id of ['N', 'B']) if (visible(id, t)) o.push(bbR(id, t));
  for (const [a, b, x0, y0, x1, y1] of POI) if (t >= a && t <= b) o.push([x0, y0, x1, y1, -1]); return o; }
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
const carX = t => t < T7.CAR0 ? 1750 : t < T7.RAM ? lerp(1750, 1000, EASE.i(clamp((t - 11.9) / 0.4, 0, 1))) : 1000 - 2600 * (t - T7.RAM) - 900 * (t - T7.RAM) * (t - T7.RAM);
const FOLLOW = [[13.52, 13.95, t => fighterB(t).J.Sp[0] - 40, 0.85], [16.5, 17.0, t => ballN(t)[0] + 120, 1], [17.35, 17.66, t => ballN(t)[0] - 100, 1], [18.37, 19.38, t => fighterB(t).J.Sp[0] - 60, 0.9], [11.9, 12.3, t => carX(t) + 60, 0.8], [12.32, 12.6, t => fighterN(t).J.Sp[0] + 80, 0.7], [30.87, 31.5, t => fighterB(t).J.Sp[0] + 120, 1]];
const FOLLOWY = [[30.87, 31.5, t => fighterB(t).J.Sp[1] + 150, 1]];
const bigPt = () => fighterB(T7.BIG).J.Sp;
const SLOWZ = [[5.3, 5.4], [30.6, 30.85]];
function camAt(t) {
  if (CAMTAG === 'low') { const c = bigPt(); const z = 1.75, rot = -0.16; const sx = noise1(TOUT * 40) * HSK, sy = noise1(TOUT * 43 + 3) * HSK;
    return { x: c[0] + 160 + sx / z, y: c[1] + 60 + sy / z, z, q: HSK, rot }; }
  const s0 = shotOf(t), u = (t - s0) / CDT, n = Math.floor(u), f = u - n; const a = camSmooth(s0 + n * CDT), b = shotOf(s0 + (n + 1) * CDT) === s0 ? camSmooth(s0 + (n + 1) * CDT) : a;
  let x = lerp(a.x, b.x, f), y = lerp(a.y, b.y, f), z = Math.exp(lerp(a.lz, b.lz, f));
  let sx = 0, sy = 0; for (const [t0, A, d] of SHAKE) { if (t < t0 || t > t0 + d) continue; const uu = (t - t0) / d, amp = A * (1 - uu) * (1 - uu); sx += noise1(t * 40 + t0) * amp; sy += noise1(t * 43 + t0 * 3) * amp; }
  sx += noise1(TOUT * 47) * HSK; sy += noise1(TOUT * 51 + 7) * HSK * 0.7;
  let push = 0, roll = 0; for (const ti of IMPACT) { const ag = t - ti; if (ag < -0.12 || ag > 1.2) continue; push += ag < 0 ? -0.025 * Math.sin((ag + 0.12) / 0.12 * Math.PI) : 0.09 * Math.exp(-ag * 5) * (1 - Math.exp(-ag * 60)); if (ag > 0) roll += 0.03 * Math.exp(-ag * 4) * Math.sin(ag * 22); }
  for (const [a0, b0] of SLOWZ) if (t > a0 && t < b0) push += 0.14 * EASE.i((t - a0) / (b0 - a0));
  if (CAMTAG === 'hs') push += 0.05;
  z *= 1 + push; const rot = (DUTCH[s0] || 0) + roll + noise1(t * 0.7 + 3) * 0.006;
  for (const [a0, b0, fx, w0] of FOLLOW) if (t >= a0 && t < b0) x = lerp(x, fx(t), w0);
  for (const [a0, b0, fy, w0] of FOLLOWY) if (t >= a0 && t < b0) y = lerp(y, fy(t), w0);
  const [wo] = whipOff(t); x += wo * 1500 / z;
  return { x: x + sx / z, y: y + sy / z + noise1(t * 0.9) * 3, z, q: Math.hypot(sx, sy), rot };
}
// dolly zoom ("oh no"): fighters push in (CAM keys) while the sky/skyline is rendered with a pulled-back zoom
const dollyK = t => t < T7.DOLLY0 || t >= T7.DOLLY1 ? 1 : lerp(1, 0.42, EASE.io((t - T7.DOLLY0) / (T7.DOLLY1 - T7.DOLLY0)));
// ======================= PROPS / PATHS =======================
const ptOf = (p, t) => p === 'cl' ? clashAt(Math.min(t, T7.COMET - 0.01)) : p === 'big' ? bigPt() : p === 'dash' ? add(bSp(5.4), [-50, 20]) : p === 'lhit' ? fighterN(T7.LHIT).J.Sp : p;
const casePos = t => { const J = fighterB(t).J; return add(J.hF, [-26 * J.fc, 8]); };
const EMHOME = () => casePos(14.5);
function emPos(t) { // 7 emerald positions (null = not shown), with which side of the body (z) for draw order
  const o = [];
  for (let i = 0; i < 7; i++) {
    if (t < T7.CASE + 0.05) return null;
    const c0 = casePos(Math.min(t, 14.9)), an = i / 7 * TAU;
    if (t < T7.EMER) { const u = EASE.oo(clamp((t - T7.CASE - 0.05 - i * 0.04) / 0.35, 0, 1)); o.push([c0[0] + Math.cos(an) * 70 * u, c0[1] - 60 - 110 * u + Math.sin(an) * 30 * u + Math.sin(t * 4 + i) * 6, 0, 1]); continue; }
    if (t < 21.76) { const S = fighterB(t).J.Sp, sc = scOf.B(t), r = 170 * sc, a2 = t * 2.4 + an, z = Math.sin(a2), tgt = [S[0] + Math.cos(a2) * r, S[1] + z * r * 0.28 - 10 * sc];
      const u = EASE.io(clamp((t - T7.EMER) / 0.45, 0, 1)); const st = [c0[0] + Math.cos(an) * 70, c0[1] - 170 + Math.sin(an) * 30]; o.push([lerp(st[0], tgt[0], u), lerp(st[1], tgt[1], u), z, 1 + 0.5 * (sc - 1)]); continue; }
    if (t >= 22.9 && t < T7.SUPER + 0.05) { const S = fighterN(t).J.Sp, sp = t < T7.TEASE ? 2.6 : 2.6 + (t - T7.TEASE) * 14, sh = t < T7.TEASE ? 1 : 1 - EASE.i(clamp((t - T7.TEASE) / 0.7, 0, 1)) * 0.8;
      const a2 = t * sp + an, z = Math.sin(a2), r = 135 * sh; o.push([S[0] + Math.cos(a2) * r, S[1] + z * r * 0.3 - 20 - (t > T7.TEASE ? (t - T7.TEASE) * 60 : 0), z, 0.9]); continue; }
    if (t >= T7.DETR && t < T7.DETR + 0.9) { const S = fighterN(T7.DETR).J.Sp, u = (t - T7.DETR) / 0.9; o.push([S[0] + Math.cos(an) * 900 * u, S[1] + Math.sin(an) * 600 * u - 300 * u, 1, 0.9 * (1 - u)]); continue; }
    return null;
  }
  return o; }
function drawEmeralds(ctx, t, side) { const P = emPos(t); if (!P) return; P.forEach((p, i) => { if (side === 'back' && p[2] > 0 || side === 'front' && p[2] <= 0) return; SN.emerald(ctx, p[0], p[1], 0.9 * p[3] * (0.85 + 0.2 * p[2]), SN.EMC[i], Math.sin(t * 3 + i) * 0.3, Math.min(1, p[3] * 1.2)); }); }
// beam clash
const beamN0 = t => add(handMid2(fighterN(t).J), [-70, 0]), beamB0 = t => add(handMid2(fighterB(t).J), [24, 0]);
function handMid2(J) { return mix(J.hF, J.hB, 0.5); }
const CLX = [[26.4, -540], [26.6, -540], [27.4, -360], [27.9, -300], [28.4, -300], [29.0, -500], [29.8, -690], [30.2, -740]];
function clashAt(t) { const x = track(CLX, t), a = beamB0(t), b = beamN0(t), u = clamp((x - a[0]) / (b[0] - a[0]), 0.05, 0.95); return [x, lerp(a[1], b[1], u) + Math.sin(t * 30) * 4]; }
// rings: scatter when hit, shield, single rolling ring, rain at the end
function ringScatter(ctx, t) { const a = t - T7.LHIT; if (a < 0 || a > 1.4) return; const c = fighterN(T7.LHIT).J.Sp;
  for (let i = 0; i < 18; i++) { const an = -Math.PI / 2 + (hash(i * 3) - 0.5) * 2.6, sp = 700 + hash(i * 5) * 600, vx = Math.cos(an) * sp, vy = Math.sin(an) * sp; let x = c[0] + vx * a, y = c[1] + vy * a + 1600 * a * a;
    if (y > -18) { y = -18 - Math.abs(Math.sin(a * 9 + i)) * 60 * Math.exp(-a * 2); } SN.ring(ctx, x, y, 17, a * 12 + i, a > 1.0 ? (1.4 - a) / 0.4 * (Math.sin(a * 40) > 0 ? 1 : 0.3) : 1, 0.4); } }
function ringShield(ctx, t, front) { if (t < 8.15 || t > 8.95) return; const c = fighterN(t).J.Sp, a = clamp((t - 8.15) / 0.12, 0, 1) * clamp((8.95 - t) / 0.1, 0, 1);
  for (let i = 0; i < 9; i++) { const an = t * 7 + i * TAU / 9, z = Math.sin(an); if (front ? z <= 0 : z > 0) continue; SN.ring(ctx, c[0] + Math.cos(an) * 120, c[1] + z * 36 - Math.cos(an * 2) * 14, 20, an * 2, a, 0.6); } }
const RRAD = 46;
const rollRing = t => { if (t < 19.55 || t > 22.2) return null; const u = clamp((t - 19.55) / 0.75, 0, 1), x = lerp(-1150, -1330, EASE.o(u)); const fall = clamp((t - 20.3) / 0.35, 0, 1); return [x, -RRAD * (1 - fall * 0.85) - 4, fall]; };
function drawRollRing(ctx, t) { const r = rollRing(t); if (!r) return; const [x, y, f] = r; ctx.save(); ctx.translate(x, y); if (f > 0) { ctx.scale(1, 1 - 0.85 * EASE.i(f)); ctx.rotate(Math.sin(f * 20) * 0.1 * (1 - f)); } ctx.rotate(-(t - 19.55) * 4 * (1 - f)); SN.ring(ctx, 0, 0, RRAD, 0, 1, 0.9); ctx.restore(); }
// world towers (city blocks that get smashed)
const TOWERS = [{ x: -450, w: 380, h: 640, seed: 3, col: '#3b4262', tc: T7.TWR1, dir: -1 }, { x: -1150, w: 440, h: 980, seed: 7, col: '#45395e', tc: T7.TWR2, dir: -1 }];
// far towers crumbling during the clash (screen space, parallax)
function farTowers(ctx, cam, t) { if (t < 25.4 || t > 31.5) return; const gy = (0 - cam.y) * cam.z + AY;
  for (const [wx, w, h, sd, tc, d] of [[-1500, 300, 900, 11, 28.15, -1], [-560, 360, 1100, 12, 28.6, 1], [250, 300, 850, 13, 28.3, 1]]) { const sx = AX + (wx - cam.x) * cam.z * 0.45, s = 0.55 * Math.min(1.4, cam.z);
    ctx.save(); ctx.translate(sx, gy - 40 * s); ctx.scale(s, s); ctx.globalAlpha = 0.9; SN.tower(ctx, 0, w, h, sd, '#2a2f4a', t - tc, d, 0.8, clamp((t - tc + 0.5) / 0.4, 0, 1)); ctx.restore(); } }
// ---------- shared drawing helpers ----------
function confetti(ctx, age, rings = 0) { if (age < 0) return; const COL = rings ? ['#2f7bff', '#ffd34a', '#ffffff', '#5fd0ff', '#e3202c', '#ffe9a0'] : ['#2fd25a', '#ffd34a', '#ffffff', '#6fd27c', '#2a7de1'];
  ctx.save(); for (let i = 0; i < 240; i++) { const sp = 260 + hash(i * 3) * 360, y = -60 - hash(i * 5 + 1) * 1500 + age * sp, x = hash(i * 7 + 2) * (W + 200) - 100 + Math.sin(age * (2 + hash(i)) + i) * 50; if (y > H + 40 || y < -60) continue;
    if (i % 9 === 0) { if (rings) SN.ring(ctx, x, y, 16, age * 6 + i, 1, 0.3); else $.bill(ctx, x, y, 1.6, age * 3 + i, Math.cos(age * 8 + i), 1); continue; }
    const fl = Math.cos(age * (6 + hash(i + 3) * 8) + i); ctx.save(); ctx.translate(x, y); ctx.rotate(age * 3 + i); ctx.scale(1, Math.max(0.15, Math.abs(fl))); ctx.fillStyle = COL[i % COL.length]; ctx.fillRect(-14, -7, 28, 14); ctx.fillStyle = 'rgba(0,0,0,.25)'; if (fl < 0) ctx.fillRect(-14, -7, 28, 14); ctx.restore(); }
  ctx.restore(); }
function say(ctx, lines, x, y, size, fill, grgb, age, maxW = 470, rot = -0.04, dur = 99) { if (age < 0 || age > dur) return; const u = EASE.oo(clamp(age / 0.14, 0, 1)), out = clamp((dur - age) / 0.15, 0, 1); ctx.save(); ctx.font = `${size}px MB`; const mw = Math.max(...lines.map(l => ctx.measureText(l).width)), fit = Math.min(1, maxW / mw);
  ctx.translate(x, y); ctx.rotate(rot); ctx.scale(fit * lerp(1.4, 1, u), fit * lerp(1.4, 1, u)); ctx.globalAlpha = u * out; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
  lines.forEach((l, i) => { const yy = (i - (lines.length - 1) / 2) * size * 1.05; ctx.fillStyle = 'rgba(0,0,6,.85)'; ctx.fillText(l, size * 0.06, yy + size * 0.09); ctx.shadowColor = `rgba(${grgb},1)`; ctx.shadowBlur = size * 0.5; ctx.lineWidth = size * 0.18; ctx.strokeStyle = INK; ctx.strokeText(l, 0, yy); ctx.shadowBlur = 0;
    ctx.fillStyle = lg(ctx, 0, yy - size / 2, 0, yy + size / 2, [[0, '#ffffff'], [1, fill]]); ctx.fillText(l, 0, yy); }); ctx.restore(); }
// ======================= LIGHTS =======================
function lightsAt(t, FT) {
  const L0 = []; const A = (p, rgb, I, Rr = 600) => { if (I > 0.01) L0.push({ p, rgb, I, R: Rr }); };
  if (visible('N', t)) A(FT.N.J.Sp, SUPA(t) ? '255,210,60' : '60,170,255', auraA.N(t) * 0.8 * (SUPA(t) ? 0.55 : 1), 560); if (visible('B', t)) A(FT.B.J.Sp, '60,230,110', auraA.B(t) * 0.75, 560 * scOf.B(t));
  { const b = ballN(t); if (b) A(b, SUPA(t) ? '255,210,60' : '80,190,255', 1.0, 520); }
  if (t > 10.56 && t < 11.3) { const G = cannonGeo(t); A(G.muz, '90,255,150', t < CN.FIRE ? (t - 10.56) / 0.41 * 1.2 : 1.8 * Math.exp(-(t - CN.FIRE) * 6), 800); }
  { const P = emPos(t); if (P) P.forEach((p, i) => A([p[0], p[1]], SN.hexRgb(SN.EMC[i]), 0.1 * p[3], 260)); }
  if (t > T7.CLASH0 && t < T7.COMET) { const c = clashAt(t); A(add(c, [-60, 0]), MONEY, 1.6, 1000); A(add(c, [60, 0]), GOLD, 1.7, 1000); }
  if (t > T7.WIN) A([-700, -900], '120,190,255', 0.8, 1200);
  for (const [t0, x, s, , rgb, sp] of FISS) { const ag = t - t0; if (ag > 0) A([x, -10], rgb, 0.5 * s * clamp(1 - (ag - (sp || 0.35)) / 3.5, 0.15, 1) * clamp(ag / 0.2, 0, 1), 520 * s); }
  for (const [t0, p, rgb, s, d] of [[T7.DASH, 'dash', '170,220,255', 1.2, 0.6], [T7.H4, [980, -100], SKY, 1.2, 0.6], [T7.LHIT, 'lhit', '255,60,40', 1.2, 0.6], [T7.BEAST, [990, -500], MONEY, 1.7, 1.0], [T7.STOMP, [-850, -100], MONEY, 1.6, 0.9],
    [T7.SUPER, [-200, -140], GOLD, 1.4, 1.0], [T7.CLASH, 'cl', '255,240,220', 1.35, 0.6], [T7.BIG, 'big', '255,200,90', 1.8, 0.8]])
    { const ag = t - t0; if (ag >= 0 && ag < d) A(ptOf(p, t0), rgb, s * 1.6 * Math.pow(1 - ag / d, 2) * (t0 === T7.BIG ? 1 - 0.7 * sstep(0.09, 0.2, ag) : 1), 700 * s); }
  { const tm = tameAt(t); if (tm > 0.01) for (const l of L0) l.I *= 1 - 0.45 * tm; }
  return L0;
}
function hitPulse(who, t) { let a = 0; for (const th of IMPACT) { const ag = t - th; if (ag >= 0 && ag < 0.5) a += 0.5 * Math.exp(-ag * 9) * Math.cos(ag * 38); } return clamp(a, -0.6, 0.9); }
const dollRise = t => clamp((t - T7.DOLL0) / 0.45, 0, 1);
const dollFace = t => t < T7.RED - 0.05 ? 0 : EASE.io(clamp((t - (T7.RED - 0.05)) / 0.1, 0, 1));
const dollEye = t => t < 10.88 ? 0 : t < 11.2 ? 1 : 0.5;
const dollA = t => 1 - clamp((t - 12.9) / 0.35, 0, 1);
const EYES = () => Q.dollEyes(DOLLX, 1, 1);

// ======================= RENDER =======================
export function render(ctx, tOut) {
  TOUT = tOut; const [t, cam, seg] = o2sx(tOut); CAMTAG = cam; SEGNOW = seg;
  HSK = cam === 'hs' ? (HSAMP[seg.a] || 14) * Math.pow(1 - (tOut - seg.o0) / (seg.o1 - seg.o0), 1.5) : cam === 'low' ? 10 : 0;
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  const sp = specialAt(t);
  if (sp === 'hook') { hook9(ctx, t); grain(ctx, t); return; }
  if (sp && sp.startsWith('moon')) { moonShot(ctx, t, sp); if (cam === 'hs' && IFMAP[seg.a]) { const [mode, n] = IFMAP[seg.a], fi = (tOut - seg.o0) * 60; if (fi < n) impactFX(ctx, mode, fi / n, t); } texts(ctx, t); grain(ctx, t); return; }
  fight(ctx, t);
  if (cam === 'hs' && IFMAP[seg.a]) { const [mode, n] = IFMAP[seg.a], fi = (tOut - seg.o0) * 60; if (fi < n) impactFX(ctx, mode, fi / n, t); }
  texts(ctx, t); grain(ctx, t);
}
let LASTF = null, SIL2 = null;
function silIF(ctx, u, t) { const L = LASTF; if (!L) return; const fi = Math.round(u * 8), ph = Math.floor(fi / 2) % 2;
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); const sp = w2s(CAMNOW, add(L.Js.N.Sp, [0, -30]));
  ctx.fillStyle = ph ? '#d9970f' : '#0b0704'; ctx.fillRect(0, 0, W, H);
  if (!ph) { ctx.globalCompositeOperation = 'lighter'; glow(ctx, sp[0], sp[1], 520, '255,170,30', 0.35); ctx.globalCompositeOperation = 'source-over'; }
  const R = rng(500 + Math.floor(fi / 2)); ctx.fillStyle = ph ? 'rgba(50,24,0,.8)' : 'rgba(255,200,60,.85)';
  for (let i = 0; i < 64; i++) { const a = R() * TAU, w = 0.006 + R() * 0.022, r0 = 230 + R() * 260, r1 = 2600; ctx.beginPath(); ctx.moveTo(sp[0] + Math.cos(a) * r0, sp[1] + Math.sin(a) * r0); ctx.lineTo(sp[0] + Math.cos(a - w) * r1, sp[1] + Math.sin(a - w) * r1); ctx.lineTo(sp[0] + Math.cos(a + w) * r1, sp[1] + Math.sin(a + w) * r1); ctx.closePath(); ctx.fill(); }
  if (!SIL2) { SIL2 = mkCv(W, H, SS); ssPatch(SIL2.getContext('2d'), SS); } const o = SIL2.getContext('2d');
  o.setTransform(1, 0, 0, 1, 0, 0); o.globalCompositeOperation = 'source-over'; o.clearRect(0, 0, W, H); o.setTransform(L.Mx); drawFighter(o, L.Js.N, L.Sts.N, t);
  const tint = c => { o.setTransform(1, 0, 0, 1, 0, 0); o.globalCompositeOperation = 'source-in'; o.fillStyle = c; o.fillRect(0, 0, W, H); o.globalCompositeOperation = 'source-over'; };
  tint(ph ? '#fff3c8' : '#ffb21e'); for (let i = 0; i < 12; i++) { const a = i / 12 * TAU; ctx.drawImage(SIL2, Math.cos(a) * 9, Math.sin(a) * 9, W, H); }
  tint(ph ? '#140a02' : '#fff6dc'); ctx.drawImage(SIL2, 0, 0, W, H);
  ctx.restore(); }
function impactFX(ctx, mode, u, t) {
  if (mode === 'goldsil') { silIF(ctx, u, t); return; }
  if (mode === 'spark') { const sp = w2s(CAMNOW, bigPt()); $.sparkGrowth(ctx, sp, u, '255,200,40', '255,255,255'); return; }
  if (mode === 'green' || mode === 'gold' || mode === 'red' || mode === 'cyan') { F.impactFrame(ctx, 'bw'); ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = mode === 'green' ? 'rgb(80,230,110)' : mode === 'gold' ? 'rgb(255,200,60)' : mode === 'cyan' ? 'rgb(90,200,255)' : 'rgb(255,70,50)'; ctx.fillRect(0, 0, W, H); ctx.restore(); return; }
  F.impactFrame(ctx, mode);
}
function moonFnFor(t) { const crack = t < 28.4 ? 0 : t < T7.MHIT ? 0.55 : t < T7.SPLIT ? 0.55 + 0.45 * clamp((t - T7.MHIT) / 0.3, 0, 1) : 1, split = t < T7.SPLIT ? 0 : 0.6 * EASE.oo(clamp((t - T7.SPLIT) / 0.95, 0, 1));
  return (ctx, mx, my) => SN.bigMoon(ctx, mx, my, 110, crack, split, t); }
function fight(ctx, t) {
  const cam = camAt(t), tb = t;
  const Sm = new DOMMatrix().translate(W / 2, H / 2).rotate(cam.rot * 180 / Math.PI).translate(-W / 2, -H / 2);
  const Mx = Sm.translate(AX, AY).scale(cam.z, cam.z).translate(-cam.x, -cam.y);
  CAMNOW = { ...cam, S: Sm, M: Mx };
  const FT = { N: fighterN(tb), B: fighterB(tb) };
  const LS = lightsAt(t, FT);
  const tints = [['60,150,255', track([[0, 0.15], [5.0, 0.3], [6.0, 0.15], [22.9, 0.2], [24.5, 0.1], [34.4, 0.3], [36.4, 0.35]], t)], ['60,230,110', track([[0, 0], [8.0, 0.3], [9.0, 0], [15.5, 0], [15.7, 0.5], [21.8, 0.4], [22.0, 0], [26.4, 0.4], [30.85, 0.4], [31.0, 0]], t)],
    ['255,200,50', track([[24.5, 0], [24.7, 0.4], [26.0, 0.28], [26.6, 0.4], [30.85, 0.45], [31.2, 0.25], [34.4, 0.25], [34.6, 0]], t)]];
  const ENV = { decals: DECALS, tints, lights: LS, M: Mx, quake: cam.q * 0.9 + (t > 26.6 && t < 30.85 ? 7 : 0) + (t > 18.9 && t < 19.5 ? 6 : 0), fires: track([[0, 0.1], [12.5, 0.15], [17.7, 0.3], [26.6, 0.45], [31, 0.5], [36.4, 0.3]], t), dark: 0, slams: SLAMS, moonFn: moonFnFor(t) }; ENV.blow = blowAt(t);
  const dk = dollyK(t); let camS = cam, SmS = Sm, MxS = Mx;
  if (dk < 0.999) { const gy = (0 - cam.y) * cam.z + AY, z2 = cam.z * dk; camS = { ...cam, z: z2, y: -(gy - AY) / z2 }; MxS = Sm.translate(AX, AY).scale(z2, z2).translate(-camS.x, -camS.y); }
  skyLayer(ctx, camS, t, SmS, MxS, ENV, FT.N, FT.B, LS);
  ctx.save(); ctx.setTransform(Sm); farTowers(ctx, cam, t); ctx.restore();
  ctx.save(); ctx.setTransform(Mx);
  ctx.restore();
  ctx.setTransform(Sm); ENV.groundOnly = true; drawCity(ctx, cam, t, ENV);
  groundGrade(ctx, Mx, cam, t, FT.N, FT.B);
  ctx.setTransform(Mx);
  // towers behind the fighters
  for (const T of TOWERS) { const ag = t - T.tc; SN.tower(ctx, T.x, T.w, T.h, T.seed, T.col, ag, T.dir, 1, clamp((t - T.tc + 0.06) / 0.06, 0, 1)); }
  moneyCannon(ctx, t, t < T7.CAR0 ? 1 : 0);
  const shadow = (x, y, s = 1, a = 1) => { const h = clamp(-(y + 186) / 700, 0, 1); ctx.fillStyle = rg(ctx, x, 12, 0, 120 * s * (1 - h * 0.5), [[0, `rgba(0,0,0,${0.55 * (1 - h) * a})`], [1, 'rgba(0,0,0,0)']]); ctx.save(); ctx.translate(x, 12); ctx.scale(1, 0.16); ctx.translate(-x, -12); ctx.beginPath(); ctx.arc(x, 12, 120 * s * (1 - h * 0.5), 0, TAU); ctx.fill(); ctx.restore(); };
  if (t > T7.CLASH) F.trench(ctx, -860, -220, clamp((t - T7.CLASH) / 0.3, 0, 1), t - T7.CLASH, GOLD, 12);
  for (const [t0, x, s, seed, rgb, sp] of FISS) if (t >= t0) F.fissures(ctx, x, t - t0, s, seed, rgb, 3.5, sp || 0.35, 9);
  for (const [t0, x, s, seed] of CRATERS) if (t >= t0) F.crater(ctx, x, t - t0, s, seed);
  // auras
  soft(ctx, Mx, (o) => { for (const [id, rgb] of [['N', SUPA(t) ? '255,210,60' : '60,170,255'], ['B', '60,230,110']]) { const a = auraA[id](t); if (a > 0 && visible(id, t) && !(id === 'N' && isBall(t))) F.aura(o, FT[id].JR, t, a * (id === 'N' && SUPA(t) ? 0.42 : 1), rgb, 1.7 * (id === 'B' ? scOf.B(t) : 1)); } for (const l of LS) if (l.I > 0.3) glow(o, l.p[0], l.p[1], l.R * 0.6, l.rgb, Math.min(0.5, l.I * 0.18)); });
  for (const id of ['N', 'B']) { const a = auraA[id](t); if (a > 0.05 && visible(id, t) && !(id === 'N' && isBall(t))) F.flameAura(ctx, FT[id].JR, t, a * (id === 'N' && SUPA(t) ? 0.75 : 1), auraKind(id, t), id === 'N' ? 1 : 2, 1.3 * (id === 'B' ? scOf.B(t) : 1)); }
  for (const [t0, x, s, seed, n, mode, rgb, span, dur] of ROCKS) F.rocks(ctx, x, t - t0, s, seed, n, mode, rgb, span || 500, dur || 2.5);
  // speed afterimages (Sonic)
  const ghostRGB = SUPA(t) ? '255,210,80' : '90,170,255';
  for (const [a, b, dt, al] of [[2.4, 2.75, 0.025, 0.2], [8.95, 9.2, 0.03, 0.15], [10.25, 10.6, 0.035, 0.14], [21.7, 21.84, 0.012, 0.3]]) if (t >= a && t <= b && visible('N', t)) for (let i = 1; i <= 5; i++) drawGhost(ctx, fighterN(tb - i * dt).J, ghostRGB, al * (1 - i / 6));
  // blue streak lines for the dash entrances
  for (const [a, b] of [[2.4, 2.62], [21.7, 21.9]]) if (t >= a && t <= b) { const J = FT.N.J, x1 = J.Sp[0], fade = 1 - (t - a) / (b - a); ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (const [dy, w, c] of [[-60, 26, '60,140,255'], [-20, 40, '90,180,255'], [30, 22, '200,240,255']]) { ctx.fillStyle = lg(ctx, x1 - 1400, 0, x1, 0, [[0, `rgba(${c},0)`], [1, `rgba(${c},${0.8 * fade})`]]); ctx.fillRect(x1 - 1400, J.Sp[1] + dy - w / 2, 1400, w); } ctx.restore(); }
  // ring shield (back half), emeralds (back half)
  ringShield(ctx, t, false); drawEmeralds(ctx, t, 'back');
  // lambo (self-driving) + car spawn
  if (t > T7.SNAP + 0.1 && t < 13.2) { const a = clamp((t - T7.CAR0) / 0.15, 0, 1); Q.lambo(ctx, carX(t), 1, -1, t, t > 11.9 ? -t * 40 : 0, a, 1 - a * 0.7); }
  // fighters
  const Js = {}, Sts = {};
  for (const id of ['N', 'B']) { const f = FT[id]; Js[id] = f.J; let lit = litFor(f.JR, LS);
    if (id === 'B' && t > T7.FAKE && t < T7.BLUR) lit = { ...lit, rim: '255,230,150', rimA: 1 };
    Sts[id] = { ...ST(id, t), vel: f.S.vel, lag: f.S.lag, ss: f.S.ss, smear: smearOf(KEY[id], tb), rim: lit.rim, rimA: lit.rimA, wind: clamp(-f.S.lag[0] * f.S.fc * 0.03, -1, 2.5) + Math.sin(t * 3.1 + id.charCodeAt(0)) * 0.12, hsx: 1 + hitPulse(id, t) * 0.18, mo: mouthT(id, t), _lit: lit }; }
  LASTF = { Js, Sts, Mx };
  for (const id of ['N', 'B']) if (visible(id, t) && !(id === 'N' && isBall(t))) shadow(FT[id].S.x, FT[id].S.y, id === 'B' ? scOf.B(t) : 1);
  const dF = id => { if (!visible(id, t)) return; if (id === 'N' && isBall(t)) { const p = ballN(t), sup = SUPA(t); if (t >= T7.COMET && t < T7.BIG + 0.01) comet2(ctx, p, sub(p, ballN(Math.max(T7.COMET, t - 0.03)) || p), 70, t); SN.spinBall(ctx, p[0], p[1], 46 * (sup ? 1.15 : 1), t, sup); return; }
    litDraw(ctx, Mx, Sts[id]._lit, bbR(id, t), c => drawFighter(c, Js[id], Sts[id], t)); };
  if (SUPA(t) && visible('N', t) && !isBall(t)) { const hd = FT.N.J.Hd, hr = SK.HR * 0.9 * 1.42 * 2.3; ctx.fillStyle = rg(ctx, hd[0], hd[1], 0, hr, [[0, 'rgba(26,14,0,.5)'], [0.6, 'rgba(26,14,0,.28)'], [1, 'rgba(26,14,0,0)']]); ctx.beginPath(); ctx.arc(hd[0], hd[1], hr, 0, TAU); ctx.fill(); }
  for (const id of ['B', 'N']) dF(id);
  ringShield(ctx, t, true); drawEmeralds(ctx, t, 'front');
  setShade(MOON.shd);
  // ---------- PROPS ----------
  // briefcase: cash (bribe) -> exploded by the spin dash; later the emerald case
  if (t > 3.5 && t < T7.DASH) { const p = casePos(t); Q.briefcase(ctx, p, 1.0, clamp((t - 3.55) / 0.15, 0, 1), t, 0.08 * Math.sin(t * 3)); }
  { const a = t - T7.DASH; if (a >= 0 && a < 1.6) { const p = casePos(T7.DASH); $.billStorm(ctx, p[0], p[1], a, 60, 11, 1500, 1.6, 1.6); F.impact(ctx, p[0], p[1], a, 1.5, SKY, 81); F.sparks(ctx, p[0], p[1], a, 40, 82, '200,235,255', 1500, 800, 1.4); } }
  if (t > 13.9 && t < T7.EMER + 0.4) { const p = casePos(Math.min(t, 14.9)); Q.briefcase(ctx, p, 1.0, clamp((t - 14.0) / 0.12, 0, 1), t, 0.06 * Math.sin(t * 3), 1 - clamp((t - T7.EMER) / 0.4, 0, 1)); if (t > 14.0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, p[0], p[1] - 80, 260, '200,255,220', 0.5); ctx.restore(); } }
  // the ring toss gag: one ring flies to MrBeast
  if (t > T7.TOSS && t < T7.DASH) { const a = add(fighterN(T7.TOSS).J.hF, [10, -10]), b = add(fRaw('B', T7.CATCHR).J.hF, [0, -14]); const p = t < T7.CATCHR ? arcP(a, b, (t - T7.TOSS) / (T7.CATCHR - T7.TOSS), 180) : add(fighterB(t).J.hF, [0, -14]); SN.ring(ctx, p[0], p[1], 20, t * 9, 1, 0.7);
    if (t > T7.CATCHR && t < T7.CATCHR + 0.4) F.sparks(ctx, p[0], p[1], t - T7.CATCHR, 12, 33, '255,230,120', 400, 300, 0.6); }
  // spin-dash charge dust + ball impacts
  if (t > T7.CHARGE && t < T7.LAUNCH) for (let i = 0; i < 3; i++) F.dust(ctx, -200 - i * 30, 0, ((t - T7.CHARGE) * 3 + i / 3) % 0.6, 0.5, 40 + i);
  for (const th of [T7.H1, T7.H2, T7.H3, T7.H4]) { const a = t - th; if (a >= 0 && a < 0.6) { const p = ballN(th - 0.001) || bSp(th); F.impact(ctx, p[0] + 30, p[1], a, th === T7.H4 ? 1.4 : 0.8, SKY, Math.floor(th * 10)); F.sparks(ctx, p[0] + 30, p[1], a, 16, Math.floor(th * 10) + 1, '200,235,255', 900, 600, 0.8); } }
  if (t > 6.12 && t < T7.H4) { const tgt = t < T7.H1 ? T7.H1 : t < T7.H2 ? T7.H2 : t < T7.H3 ? T7.H3 : T7.H4; const p = bSp(tgt); SN.reticle(ctx, p[0], p[1], 70, t, clamp((tgt - t) / 0.1, 0.3, 1)); }
  // cash blade storm vs ring shield
  if (t > T7.STORM0 && t < T7.STORM1) { const a = clamp((t - T7.STORM0) / 0.12, 0, 1), e = t - T7.STORM0, NS = add(fighterN(t).J.Sp, [0, -20]), o = add(fighterB(t).J.hF, [-20, 0]);
    // a wide storm of bills: launched from MrBeast's hand in big arcs over the whole sky, raining in on Sonic from every angle;
    // two thirds hit the ring shield (sparks, then flutter down), the rest whip past him
    const bz = (p0, p1, p2, u) => [(1 - u) * (1 - u) * p0[0] + 2 * u * (1 - u) * p1[0] + u * u * p2[0], (1 - u) * (1 - u) * p0[1] + 2 * u * (1 - u) * p1[1] + u * u * p2[1]];
    for (let i = 0; i < 54; i++) { const ph = hash(i * 3 + 1), spd = 1.5 + hash(i) * 0.9, k = e * spd + ph; if (k < 1 && ph > e * spd * 2.5 + 0.03) continue; const u = (k % 1) * 1.3;
      const cp = [lerp(o[0], NS[0], 0.45) + (hash(i * 7) - 0.4) * 1200, -650 - hash(i * 11) * 900], hit = i % 3 !== 0, dv = norm(sub(cp, NS));
      const tg = hit ? add(NS, mul(dv, 150)) : [NS[0] - 700 - hash(i * 13) * 500, -1000 + hash(i * 17) * 1000];
      let p, rot = Math.atan2(cp[1] - o[1], cp[0] - o[0]) * 0.3 + Math.sin(i) * 0.3 + u * 2, al = a;
      if (u <= 1) p = bz(o, cp, tg, u); else if (hit) { const w = (u - 1) / 0.3; p = [tg[0] + dv[0] * w * 120 + Math.sin(i + w * 7) * 20, tg[1] + dv[1] * w * 60 + w * w * 260]; rot += w * 8; al *= 1 - w; if (w < 0.2) F.sparks(ctx, tg[0], tg[1], w * 0.3, 5, i, '255,240,160', 380, 0, 0.5); }
      else { const w = (u - 1) / 0.3; p = add(tg, mul(norm(sub(tg, cp)), w * 500)); al *= 1 - w; }
      $.bill(ctx, p[0], p[1], 1.25 + hash(i + 7) * 0.9, rot, Math.cos(e * 14 + i), al); } }
  if (t > 7.95 && t < T7.STORM0) $.billsDrift(ctx, t, FT.B.J.Sp[0], FT.B.J.Sp[1] - 100, 240, 220, 16, 7, 1.3, clamp((t - 7.95) / 0.15, 0, 1));
  // doll lasers + ring scatter
  cashWave(ctx, t);
  { const a = t - T7.LHIT; if (a >= 0 && a < 0.8) { const p = fighterN(T7.LHIT).J.Sp; F.impact(ctx, p[0], p[1], a, 1.4, MONEY, 71); F.sparks(ctx, p[0], p[1], a, 30, 72, '200,255,200', 1300, 800, 1.2); $.billStorm(ctx, p[0], p[1], a, 26, 73, 1300, 1.3, 1.2); } }
  ringScatter(ctx, t);
  // car spawn + ram
  { const a = t - T7.CAR0; if (a >= 0 && a < 0.8) { $.coinBurst(ctx, 1750, -120, a, 22, 91, 1100, 14); F.sparks(ctx, 1750, -120, a, 26, 92, '200,255,200', 1000, 600, 1.1); } }
  { const a = t - T7.RAM; if (a >= 0 && a < 0.8) { const p = [930, -150]; F.impact(ctx, p[0], p[1], a, 1.5, '255,220,120', 93); F.sparks(ctx, p[0], p[1], a, 30, 94, '255,230,160', 1200, 700, 1.1); } }
  for (const [th, p, sd] of [[T7.TWR1, [-450, -330], 95], [T7.TWR2, [-1150, -430], 96]]) { const a = t - th; if (a >= 0 && a < 1.2) { F.impact(ctx, p[0], p[1], a, 1.8, '230,230,255', sd); F.sparks(ctx, p[0], p[1], a, 40, sd + 1, '230,230,255', 1500, 900, 1.4); F.bigBoom(ctx, p[0], -100, a, th === T7.TWR2 ? 0.6 : 1.0, '140,130,160', sd + 2, 0.35); } }
  // emerald beast transformation burst
  { const a = t - T7.BEAST; if (a >= 0 && a < 1.4) { const p = add(FT.B.J.Sp, [0, -80]); F.impact(ctx, p[0], p[1], a, 2.4, MONEY, 82); F.sparks(ctx, p[0], p[1], a, 50, 83, '200,255,200', 1600, 600, 1.6); $.billStorm(ctx, p[0], p[1], a, 50, 84, 1500, 1.6, 1.4); } }
  { const a = t - T7.GRAB; if (a >= 0 && a < 0.5) { const p = bHand(T7.GRAB); F.impact(ctx, p[0], p[1], a, 0.9, MONEY, 86); } }
  { const a = t - T7.STOMP; if (a >= 0 && a < 1.4) { const p = [-850, -60]; F.impact(ctx, p[0], p[1], a, 2.6, MONEY, 87); F.sparks(ctx, p[0], p[1], a, 50, 88, '200,255,200', 1800, 700, 1.6); F.bigBoom(ctx, p[0], -60, a, 0.65, '120,200,140', 89, 0.4); } }
  // fake win: confetti in world, the blur steals the emeralds
  { const a = t - T7.BLUR; if (a >= 0 && a < 0.6) { const p = fighterB(T7.BLUR + 0.06).J.Sp; F.sparks(ctx, p[0], p[1] - 40, a, 40, 61, '160,220,255', 1500, 400, 1.4); for (let i = 0; i < 7; i++) F.sparks(ctx, p[0] + Math.cos(i) * 160, p[1] + Math.sin(i) * 40, a, 6, 62 + i, SN.hexRgb(SN.EMC[i]), 500, 300, 0.7); } }
  // super transformation
  { const a = t - T7.SUPER; if (a >= 0 && a < 1.4) { const p = add(FT.N.J.Sp, [0, 40]); ctx.save(); ctx.globalAlpha = 1 - 0.55 * sstep(0.0, 0.08, a); F.impact(ctx, p[0], p[1], a, 1.9, GOLD, 51); ctx.restore(); F.sparks(ctx, p[0], p[1], a, 60, 52, '255,240,170', 1800, 500, 1.6); for (let i = 0; i < 7; i++) F.sparks(ctx, p[0], p[1], a, 8, 53 + i, SN.hexRgb(SN.EMC[i]), 1100, 300, 0.9); } }
  if (t > T7.TEASE && t < T7.SUPER) { const p = FT.N.J.Sp; ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, p[0], p[1] - 40, 200 + (t - T7.TEASE) * 300, '255,240,180', 0.3 + (t - T7.TEASE) * 0.6); ctx.restore(); }
  // money gathering for the beam
  if (t > 25.62 && t < T7.CLASH0) $.billsDrift(ctx, t, FT.B.J.Sp[0], FT.B.J.Sp[1] - 120, 300, 260, 20, 9, 1.3, clamp((t - 25.62) / 0.2, 0, 1));
  // beam clash: MONEY BEAM (green money) vs SUPER SONIC BOOST (gold)
  if (t >= T7.CLASH0 + 0.1 && t < T7.COMET + 0.25) { const c = clashAt(Math.min(t, T7.COMET)), g = EASE.oo(clamp((t - (T7.CLASH0 + 0.1)) / 0.12, 0, 1)), a = beamN0(Math.min(t, T7.COMET)), b = beamB0(t), w = 118 + 12 * Math.sin(t * 18);
    const part = t > T7.COMET ? clamp((t - T7.COMET) / 0.25, 0, 1) : 0;
    $.toonBeam(ctx, b, mix(b, c, g), w * (1 - part * 0.6), t, '40,200,90', '200,255,200', null, 0, 0.6, 0.45);
    if (t < T7.COMET) SN.boostBeam(ctx, a, mix(a, c, g), w * 0.85, t);
    if (g >= 1 && t < T7.COMET) { for (let i = 0; i < 5; i++) $.bill(ctx, lerp(b[0], c[0], ((t * 2 + i / 5) % 1)), lerp(b[1], c[1], ((t * 2 + i / 5) % 1)) + Math.sin(t * 20 + i) * 50, 1.5, t * 4 + i, Math.cos(t * 14 + i), 0.9);
      ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, c[0] - 110, c[1], 300, MONEY, 0.5); glow(ctx, c[0] + 110, c[1], 300, GOLD, 0.5); glow(ctx, c[0], c[1], 120, '255,250,230', 0.35); ctx.restore();
      F.clashWaves(ctx, c[0], c[1], t - T7.CLASH); for (let i = 0; i < 6; i++) F.bolt(ctx, c[0], c[1], c[0] + (hash(i + Math.floor(t * 20)) - 0.5) * 1100, c[1] + (hash(i * 5 + Math.floor(t * 20)) - 0.5) * 1100, i + Math.floor(t * 30), 5, i % 2 ? MONEY : GOLD, '255,255,255');
      F.sparks(ctx, c[0], c[1], (t - T7.CLASH) % 0.5, 34, Math.floor((t - T7.CLASH) * 2) + 90, '255,240,200', 1600, 300, 1.3); } }
  { const a = t - T7.BIG; if (a >= 0 && a < 1.3) { const p = bigPt(), cap = 1 - sstep(0.09, 0.17, a) * 0.88; ctx.save(); ctx.globalAlpha = cap; F.impact(ctx, p[0], p[1], a, 2.6, '255,200,60', 97); F.sparks(ctx, p[0], p[1], a, 60, 98, '255,230,150', 1900, 700, 1.6); ctx.restore(); $.billStorm(ctx, p[0], p[1], a, 50, 12, 1600, 1.8, 2); } }
  // win: money + rings rain down
  if (t > 33.6 && t < 39) { const e = t - 33.6; for (let i = 0; i < 26; i++) { const x = -1250 + hash(i * 7) * 1100, y = -1500 + ((e * (300 + hash(i) * 200) + hash(i * 3) * 1500) % 1500); if (i % 2) $.bill(ctx, x, y, 1.4, e * 3 + i, Math.cos(e * 8 + i), 1); else SN.ring(ctx, x, y, 16, e * 6 + i, 1, 0.3); } }
  { const a = t - T7.DETR; if (a >= 0 && a < 1.0) { const p = add(FT.N.J.Sp, [0, -60]); F.impact(ctx, p[0], p[1], a, 1.4, CYAN, 41); F.sparks(ctx, p[0], p[1], a, 30, 42, '200,240,255', 1200, 500, 1.2); } }
  // ---------- HITS ----------
  HITS.forEach(([th, who, key, s, rgb], i) => { const age = t - th; if (age < 0 || age > 1.0) return; const p = jp(who, th, key); F.impact(ctx, p[0], p[1], age, s, rgb || '255,255,255', i + 1); F.sparks(ctx, p[0], p[1], age, 18, i + 3, rgb || '255,230,200', 900, 600, s); });
  for (const [t0, x, s, rgb] of SLAMS) F.shockwave(ctx, x, 0, t - t0, s, rgb, 0.9 + s * 0.12);
  for (const [t0, x, s, seed] of DUSTS) F.dust(ctx, x, 0, t - t0, s, seed);
  F.groundSmoke(ctx, t, GSMOKE, cam);
  // ---------- SCREEN FX ----------
  ctx.setTransform(Sm);
  if (t > T7.STOMP && t < T7.STOMP + 0.7) fgRocks(ctx, w2s(cam, [-850, -40]), t - T7.STOMP, 17, '200,255,200');
  if (t > T7.BIG && t < T7.BIG + 0.7) fgRocks(ctx, w2s(cam, [-890, -40]), t - T7.BIG, 19, '255,220,140');
  if (t > T7.TWR2 && t < T7.TWR2 + 1.5) glassRain(ctx, t - T7.TWR2, cam);
  fgRubble(ctx, cam, t);
  for (const [a, b, kk, rgb] of SPEED) if (t >= a && t <= b) F.speedLines(ctx, t, 'radial', kk * (1 - (t - a) / (b - a) * 0.4), rgb);
  for (const [t0, wp, s, rgb, d] of FLARES) { const age = t - t0; if (age < 0 || age > d) continue; const sp = w2s(cam, ptOf(wp, t0)); F.lensFlare(ctx, sp[0], sp[1], s * cam.z, rgb, (1 - age / d)); }
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  for (const [t0, wp, s, d] of RINGS) { const age = t - t0; if (age < 0 || age > d) continue; const sp = w2s(cam, ptOf(wp, t0)); F.distortRing(ctx, sp[0], sp[1], age / d, s * cam.z); }
  if (t > T7.CLASH && t < T7.COMET) F.heatWarp(ctx, 400, 1500, 2.5, t);
  F.embers(ctx, t, 40, '120,255,150', track([[0, 0], [15.5, 0], [15.7, 0.8], [21.8, 0.5], [21.9, 0], [26.4, 0.5], [30.85, 0.8], [31, 0]], t), 3);
  F.embers(ctx, t, 50, '255,215,90', track([[24.5, 0], [24.7, 1], [26.4, 0.6], [30.85, 1], [31.5, 0.6], [34.4, 0.4], [34.6, 0]], t), 7);
  if (t > T7.FAKE && t < T7.BLUR + 0.05) confetti(ctx, t - T7.FAKE, 0);
  if (t > T7.BLUR && t < T7.BLUR + 0.5) { ctx.save(); ctx.globalAlpha = 1 - (t - T7.BLUR) / 0.5; ctx.translate((t - T7.BLUR) * 2600, 0); confetti(ctx, T7.BLUR - T7.FAKE, 0); ctx.restore(); }
  if (t > T7.WIN) confetti(ctx, t - T7.WIN - 0.05, 1);
  post(ctx, t, cam, LS);
  if (rollRing(t)) { ctx.setTransform(Mx); drawRollRing(ctx, t); ctx.setTransform(1, 0, 0, 1, 0, 0); }
}
function comet2(ctx, p, dir, r, t) { const d = norm(dir[0] || dir[1] ? dir : [-1, 0]), n = [-d[1], d[0]], L = 900, tail = sub(p, mul(d, L));
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (const [w, c, a] of [[r * 2.6, '255,170,20', 0.35], [r * 1.5, '255,220,90', 0.55], [r * 0.6, '255,252,225', 0.8]]) { ctx.fillStyle = lg(ctx, p[0], p[1], tail[0], tail[1], [[0, `rgba(${c},${a})`], [1, `rgba(${c},0)`]]);
    ctx.beginPath(); ctx.moveTo(p[0] + n[0] * w, p[1] + n[1] * w); ctx.lineTo(tail[0], tail[1]); ctx.lineTo(p[0] - n[0] * w, p[1] - n[1] * w); ctx.closePath(); ctx.fill(); }
  ctx.restore(); }
let WH1 = null;
function post(ctx, t, cam, LS) {
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  godRays(ctx, cam, LS, t); const tm = tameAt(t); bloom(ctx, 0.26 * (1 - 0.7 * tm)); grade(ctx, t);
  if (tm > 0.01) { ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = `rgba(200,190,192,${0.7 * tm})`; ctx.fillRect(0, 0, W, H); ctx.restore(); }
  { let ca = 0; for (const t0 of IMPACT) { const a = t - t0; if (a >= 0 && a < 0.3) ca = Math.max(ca, 1 - a / 0.3); } if (CAMTAG === 'hs') ca = Math.max(ca, 0.6); if (ca > 0.02) chromAb(ctx, 6 * ca); }
  { const [, v] = whipOff(t); if (v > 0.03) { if (!WH1) WH1 = mkCv(W, H, SS); const c = WH1.getContext('2d'); c.globalCompositeOperation = 'copy'; c.drawImage(ctx.canvas, 0, 0);
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); for (let i = 1; i <= 5; i++) { ctx.globalAlpha = 0.32; ctx.drawImage(WH1, (i - 3) * 34 * v, 0, W, H); } ctx.restore(); } }
  const inIF = CAMTAG === 'hs' && IFMAP[SEGNOW.a] && (TOUT - SEGNOW.o0) * 60 < IFMAP[SEGNOW.a][1];
  for (const [t0, a, d, rgb] of FLASH) { if (t < t0 || t > t0 + d) continue; const u = (t - t0) / d; ctx.fillStyle = `rgba(${rgb || '255,255,255'},${a * (1 - u) * (1 - u) * (inIF ? 0.2 : CAMTAG === 'hs' ? 0.35 : 1) * ((t0 === 15.6 || t0 === 24.6 || t0 === 30.85) ? 0.55 : 1)})`; ctx.fillRect(0, 0, W, H); }
  ctx.fillStyle = rg(ctx, W / 2, H / 2, H * 0.38, H * 0.75, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,12,.5)']]); ctx.fillRect(0, 0, W, H);
  if (t > T7.END - 0.35) { ctx.fillStyle = `rgba(0,0,0,${clamp((t - (T7.END - 0.35)) / 0.35, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
}
function texts(ctx, t) {
  const Y = 410, Sh = (txt, t0, dur, col, gc, size = 120, y = Y) => F.shout(ctx, null, txt, W / 2, y, t - t0, dur, col, gc, size), Cp = (txt, t0, t1, col) => F.caption(ctx, txt, 1500, t - t0, t1 - t0, col);
  const BC = '#c8ffd6', NC = '#bfe2ff';
  if (t > 1.65 && t < 2.38) say(ctx, ['THE CHAMPION RETURNS'], 540, 640, 58, '#c8ffd6', '60,230,110', t - 1.65, 860, -0.03, 0.72);
  Cp('"What\'s up guys?"', 1.68, 2.36, BC);
  Cp('"You\'re too slow!"', 2.76, 3.45, NC);
  Cp('"That\'s one million dollars..."', 3.56, 4.12, BC); Cp('"...for your rings."', 4.12, 4.62, BC);
  Sh('SPIN DASH!', 5.4, 0.85, '#e0f2ff', 'rgba(60,160,255,1)', 140);
  Sh('HOMING ATTACK!', 6.45, 0.95, '#e0f2ff', 'rgba(60,160,255,1)', 112);
  Sh('CASH BLADE STORM!', 8.1, 0.8, '#eaffd8', 'rgba(60,230,110,1)', 100); Sh('RING SHIELD!', 8.42, 0.5, '#fff6c8', 'rgba(255,200,40,1)', 110, 1400);
  Sh('MONEY CANNON!', 10.4, 0.6, '#eaffd8', 'rgba(60,230,110,1)', 128); Cp('Uh-oh...', 10.58, 10.98, NC);
  Cp('"Get out of here!"', 11.66, 12.25, BC);
  Cp('"I bought all seven."', 14.05, 14.58, BC); Cp('"Whoa!"', 14.62, 15.0, NC);
  Sh('EMERALD BEAST MODE', 15.62, 1.0, '#eaffd8', 'rgba(60,230,110,1)', 92);
  Cp('"Gotcha."', 17.02, 17.34, BC);
  if (t > T7.FAKE && t < T7.BLUR + 0.25) { const e = t - T7.FAKE, br = t > T7.BLUR ? (t - T7.BLUR) / 0.25 : 0, gl = t > T7.BLUR - 0.05 ? (hash(Math.floor(t * 50)) - 0.5) * 60 : 0; ctx.save(); ctx.translate(gl + br * 900, 0); ctx.rotate(br * 0.25); ctx.globalAlpha = 1 - br;
    F.slam(ctx, 'MRBEAST', W / 2, 400, e, 130, '#c8ffd6', 'rgba(60,230,110,1)'); F.slam(ctx, 'WINS AGAIN!', W / 2, 540, e - 0.18, 120, '#ffffff', 'rgba(255,210,60,1)'); ctx.restore(); }
  Cp('"...my emeralds?!"', 22.3, 22.86, BC);
  Cp('"You\'re too slow!"', 22.96, 23.62, NC);
  Sh('SUPER SONIC', 24.62, 1.0, '#fff4c0', 'rgba(255,200,40,1)', 140); Cp('"Oh yeah!"', 25.0, 25.48, '#fff0b0');
  Cp('"Fine. Let\'s go BIG."', 25.62, 26.3, BC);
  Sh('MONEY BEAM', 26.42, 0.8, '#eaffd8', 'rgba(60,230,110,1)', 110, 400); Sh('SUPER SONIC BOOST', 26.5, 0.75, '#fff4c0', 'rgba(255,200,40,1)', 100, 1440);
  Sh('SONIC SPEED!', 30.02, 0.75, '#fff4c0', 'rgba(255,200,40,1)', 140);
  if (t >= T7.M3A && t < T7.M3B) say(ctx, ['REMATCH?'], 380, 1240, 96, '#c8ffd6', '60,230,110', t - (T7.M3A + 0.4), 700, -0.06, T7.M3B - T7.M3A - 0.45);
  if (t > T7.WIN) { const e = t - T7.WIN; F.slam(ctx, 'SONIC', W / 2, 400, e - 0.05, 150, '#bfe2ff', 'rgba(40,140,255,1)'); F.slam(ctx, 'WINS!', W / 2, 550, e - 0.27, 150, '#fff4c0', 'rgba(255,200,40,1)'); }
  Cp('"Too easy! Piece of cake!"', 36.7, 38.55, NC);
}
// ---------- HOOK (frame 1: both faces, names, VS, WHO WINS?) ----------
function hook9(ctx, t) {
  const u = EASE.oo(clamp(t / 0.45, 0, 1));
  const clipTop = () => { ctx.beginPath(); ctx.moveTo(-50, -50); ctx.lineTo(W + 50, -50); ctx.lineTo(W + 50, 860); ctx.lineTo(-50, 1068); ctx.closePath(); ctx.clip(); };
  const clipBot = () => { ctx.beginPath(); ctx.moveTo(-50, 1068); ctx.lineTo(W + 50, 852); ctx.lineTo(W + 50, H + 50); ctx.lineTo(-50, H + 50); ctx.closePath(); ctx.clip(); };
  ctx.save(); clipTop(); ctx.fillStyle = lg(ctx, 0, 0, 0, 1060, [[0, '#0b3d1e'], [0.6, '#0f6a34'], [1, '#05200f']]); ctx.fillRect(0, 0, W, 1070);
  for (let i = 0; i < 26; i++) { const x = hash(i) * W, y = ((hash(i + 3) * 1100 + t * (220 + hash(i + 1) * 200)) % 1150) - 60; $.bill(ctx, x, y, 1.5, t * 2 + i, Math.cos(t * 6 + i), 0.55); }
  ctx.globalCompositeOperation = 'lighter'; glow(ctx, 600, 470, 520, '80,255,140', 0.25); ctx.globalCompositeOperation = 'source-over';
  ctx.translate(lerp(560, 600, u), 470); ctx.rotate(-0.06); ctx.scale(1.95, 1.95); anyHead6(ctx, 'B', { expr: 'grin', bust: 1, wind: 0.3 + Math.sin(t * 4) * 0.1 }, t); ctx.restore();
  ctx.save(); clipBot(); ctx.fillStyle = lg(ctx, 0, 860, 0, H, [[0, '#06204f'], [0.5, '#0b3aa0'], [1, '#020a24']]); ctx.fillRect(0, 850, W, H);
  ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < 40; i++) { const y = 900 + hash(i * 3) * 1000, x = ((hash(i) * 1600 - t * (1800 + hash(i + 2) * 1400)) % 1600 + 1600) % 1600 - 260; ctx.fillStyle = `rgba(120,200,255,${0.25 + hash(i + 5) * 0.3})`; ctx.fillRect(x, y, 160 + hash(i) * 260, 3 + hash(i + 1) * 5); }
  glow(ctx, 470, 1450, 520, '60,160,255', 0.3); ctx.globalCompositeOperation = 'source-over';
  ctx.translate(lerp(520, 480, u), 1450); ctx.rotate(0.05); ctx.scale(-1.8, 1.8); anyHead6(ctx, 'N', { expr: 'smirk', bust: 1, wind: 0.4 }, t); ctx.restore();
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; F.bolt(ctx, -20, 1064, W + 20, 856, Math.floor(t * 20), 8, '200,230,255', '255,255,255', 0.06); ctx.restore();
  say(ctx, ['MRBEAST'], 540, 800, 150, '#c8ffd6', '60,230,110', t + 0.3, 900, -0.05, 99);
  say(ctx, ['SONIC'], 540, 1160, 170, '#bfe2ff', '40,140,255', t + 0.3, 900, -0.05, 99);
  { ctx.save(); ctx.translate(W / 2, 962); const s = 1 + 0.06 * Math.sin(t * 10); ctx.scale(s, s); ctx.rotate(-0.18); ctx.font = '210px MB'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.shadowColor = 'rgba(255,220,60,1)'; ctx.shadowBlur = 50; ctx.lineWidth = 22; ctx.strokeStyle = '#000'; ctx.strokeText('VS', 0, 0); ctx.shadowBlur = 0; ctx.fillStyle = lg(ctx, 0, -100, 0, 100, [[0, '#fff'], [0.5, '#ffd34a'], [1, '#ff8a1a']]); ctx.fillText('VS', 0, 0); ctx.restore(); }
  say(ctx, ['WHO WINS?'], 540, 1690, 140, '#ffffff', '255,255,255', t + 0.3, 900, -0.03, 99);
  if (t > T7.HOOK - 0.12) { ctx.fillStyle = `rgba(255,255,255,${clamp((t - (T7.HOOK - 0.12)) / 0.12, 0, 1) * 0.9})`; ctx.fillRect(0, 0, W, H); }
}
// ---------- MOON SHOTS (screen space) ----------
function skyBG(ctx, t, glowA = 0) { ctx.fillStyle = lg(ctx, 0, 0, 0, H, [[0, '#03040f'], [0.55, '#0d1236'], [1, '#2a1640']]); ctx.fillRect(0, 0, W, H);
  for (let i = 0; i < 220; i++) { const x = hash(i * 1.3) * W, y = hash(i * 2.7) * H * 0.85, s = 1 + hash(i) * 2.4; ctx.fillStyle = `rgba(255,255,255,${0.3 + 0.6 * Math.abs(Math.sin(t * 3 + i))})`; ctx.fillRect(x, y, s, s); } }
function skylineStrip(ctx, t, y0, wreck = 0, glowc = null) { const Rn = i => hash(4242 + i); ctx.save();
  if (glowc) { ctx.globalCompositeOperation = 'lighter'; glow(ctx, W / 2, y0 + 40, 900, glowc, 0.55); ctx.globalCompositeOperation = 'source-over'; }
  ctx.fillStyle = '#05060d'; ctx.beginPath(); ctx.moveTo(-20, H); let x = -20; let i = 0; while (x < W + 40) { const w = 60 + Rn(i) * 120, h = (120 + Rn(i + 50) * 360) * (1 - wreck * Rn(i + 9) * 0.7); ctx.lineTo(x, y0 - h); ctx.lineTo(x + w * (wreck > 0 && Rn(i + 3) < 0.5 ? 0.6 : 1), y0 - h + (wreck > 0 ? Rn(i + 7) * 60 * wreck : 0)); x += w; i++; } ctx.lineTo(W + 40, H); ctx.closePath(); ctx.fill();
  ctx.fillStyle = 'rgba(255,210,120,.55)'; for (let k2 = 0; k2 < 120; k2++) { const xx = Rn(k2 * 3) * W, yy = y0 - Rn(k2 * 5) * 300; if (Rn(k2 + 99) < 0.5) ctx.fillRect(xx, yy, 6, 9); } ctx.restore(); }
function moonShot(ctx, t, kind) {
  ctx.setTransform(1, 0, 0, 1, 0, 0); const sh = (HSK || 0) + (kind === 'moon1' ? 8 : 0), sx = noise1(t * 40) * sh, sy = noise1(t * 43 + 2) * sh;
  ctx.save(); ctx.translate(sx, sy); skyBG(ctx, t);
  if (kind === 'moon1') { const u = (t - T7.M1A) / (T7.M1B - T7.M1A), z = 1 + u * 0.08; ctx.translate(W / 2, 760); ctx.scale(z, z); ctx.translate(-W / 2, -760);
    SN.bigMoon(ctx, 560, 620, 300, EASE.oo(clamp((t - (T7.M1A + 0.08)) / 0.4, 0, 1)) * 0.55, 0, t);
    // the clash light pours up from the city
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = lg(ctx, 0, H, 0, 900, [[0, 'rgba(255,220,120,.6)'], [0.5, 'rgba(80,255,140,.25)'], [1, 'rgba(0,0,0,0)']]); ctx.fillRect(0, 900, W, H - 900); ctx.restore();
    skylineStrip(ctx, t, 1640, clamp((t - T7.M1A) / 0.5, 0, 1), '255,210,90'); }
  if (kind === 'moon2') { const crack = 0.55 + 0.45 * clamp((t - T7.MHIT) / 0.3, 0, 1), split = t < T7.SPLIT ? 0 : 0.62 * EASE.oo(clamp((t - T7.SPLIT) / 0.95, 0, 1)), z = 1 + (t - T7.M2A) * 0.05;
    ctx.translate(W / 2, 700); ctx.scale(z, z); ctx.translate(-W / 2, -700);
    const ip = [520, 720]; SN.bigMoon(ctx, 540, 640, 330, crack, split, t, [ip[0], ip[1], t - T7.MHIT]);
    if (t < T7.MHIT) { const u = EASE.i(clamp((t - T7.M2A) / (T7.MHIT - T7.M2A), 0, 1)), p = [lerp(620, ip[0], u), lerp(1900, ip[1], u)], s = lerp(1.1, 0.25, u);
      ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = lg(ctx, p[0], p[1], p[0] + 80, p[1] + 700 * s, [[0, 'rgba(120,255,160,.7)'], [1, 'rgba(120,255,160,0)']]); ctx.beginPath(); ctx.moveTo(p[0] - 40 * s, p[1]); ctx.lineTo(p[0] + 140 * s, p[1] + 900 * s); ctx.lineTo(p[0] + 40 * s, p[1]); ctx.fill(); ctx.restore();
      skylineStrip(ctx, t, 1820, 0.6); ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(t * 14); ctx.scale(s * 0.7, s * 0.7); anyHead6(ctx, 'B', { expr: 'pain', dmg: 1, wind: 1 }, t); ctx.restore(); }
    else skylineStrip(ctx, t, 1820, 0.6); }
  if (kind === 'moon3') { const z = 1 + (t - T7.M3A) * 0.04; ctx.translate(W / 2, 760); ctx.scale(z, z); ctx.translate(-W / 2, -760);
    const br = 1.02 + (t - T7.M3A) * 0.05, L = SN.largestPiece(), Rm = 720, pc = SN.pieceOff(L, br), pcs = SN.bigMoon(ctx, 540 - pc[0] * Rm, 980 - pc[1] * Rm, Rm, 1, 0.62 * br, t + 2), P = pcs.find(p => p.cell === L);
    // MrBeast stuck on top of the biggest irregular fragment, waving
    let top = null; if (P) for (const q of L.poly) { const s2 = P.tr(q); if (!top || s2[1] < top[1]) top = s2; }
    const hx = top ? top[0] : 400, hy = top ? top[1] + 30 : 500;
    ctx.save(); ctx.translate(hx, hy + Math.sin(t * 3) * 4); ctx.rotate(-0.2); ctx.scale(0.36, 0.36); anyHead6(ctx, 'B', { expr: 'pain', dmg: 1, bust: 1, wind: 0.4 }, t); ctx.restore();
    { const bx = hx + 22, by = hy + 150; ctx.save(); // he is wedged into the rock: a broken crater lip + rubble over his waist
      ctx.fillStyle = rg(ctx, bx, by, 10, 170, [[0, 'rgba(20,18,22,.75)'], [1, 'rgba(20,18,22,0)']]); ctx.beginPath(); ctx.ellipse(bx, by + 10, 170, 40, 0, 0, TAU); ctx.fill();
      const Rk = rng(1234); for (let i = 0; i < 16; i++) { const x = bx + (Rk() - 0.5) * 300, y = by + (Rk() - 0.3) * 34, sz = 14 + Rk() * 26; ctx.beginPath(); for (let k = 0; k < 7; k++) { const a = k / 7 * TAU + Rk() * 0.4, rr = sz * (0.6 + Rk() * 0.4); k ? ctx.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr * 0.75) : ctx.moveTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr * 0.75); } ctx.closePath();
        ctx.fillStyle = i % 3 ? '#9c9aa0' : '#7a7880'; ctx.fill(); ctx.save(); ctx.clip(); ctx.fillStyle = 'rgba(235,232,226,.7)'; ctx.beginPath(); ctx.arc(x - sz * 0.4, y - sz * 0.4, sz * 0.8, 0, TAU); ctx.fill(); ctx.restore(); }
      ctx.restore(); }
    skylineStrip(ctx, t, 1860, 0.8); }
  ctx.restore();
  ctx.fillStyle = rg(ctx, W / 2, H / 2, H * 0.38, H * 0.75, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,12,.55)']]); ctx.fillRect(0, 0, W, H);
  for (const [t0, a, d, rgb] of [[T7.MHIT, 0.42, 0.3, '255,240,200'], [T7.SPLIT, 0.28, 0.3, '255,190,110']]) { if (t < t0 || t > t0 + d) continue; const uu = (t - t0) / d; ctx.fillStyle = `rgba(${rgb},${a * (1 - uu) * (1 - uu) * (CAMTAG === 'hs' ? 0.4 : 1)})`; ctx.fillRect(0, 0, W, H); }
  if (t < T7.M1A + 0.06 || (t >= T7.M2A && t < T7.M2A + 0.06) || (t >= T7.M3A && t < T7.M3A + 0.06)) { ctx.fillStyle = 'rgba(255,255,255,.35)'; ctx.fillRect(0, 0, W, H); }
}
const GRADE = [[0, [80, 160, 255, 0.12]], [5.4, [120, 200, 255, 0.14]], [8.1, [60, 220, 120, 0.14]], [9.52, [120, 140, 200, 0.1]], [10.4, [60, 230, 110, 0.16]], [11.6, [255, 200, 90, 0.12]], [15.6, [60, 230, 110, 0.22]], [19.4, [120, 130, 160, 0.2]], [20.52, [255, 210, 90, 0.16]],
  [22.2, [120, 140, 200, 0.14]], [22.9, [80, 160, 255, 0.16]], [24.6, [255, 200, 50, 0.24]], [26.4, [255, 200, 90, 0.16]], [30.85, [255, 210, 120, 0.16]], [33.5, [120, 180, 255, 0.12]], [36.3, [80, 160, 255, 0.14]]];
const DESAT = [[0, 0], [19.4, 0], [19.45, 0.65], [20.5, 0.65], [20.55, 0], [22.2, 0], [22.25, 0.35], [22.85, 0.35], [22.9, 0]];
function tameAt(t) { let m = 0;
  const inIF = CAMTAG === 'hs' && SEGNOW && IFMAP[SEGNOW.a] && (TOUT - SEGNOW.o0) * 60 < IFMAP[SEGNOW.a][1];
  for (const [e, k2] of [[5.4, 0.8], [7.35, 0.6], [11.05, 0.6], [15.6, 1.4], [18.9, 1.2], [24.6, 1.4], [26.6, 1.0], [30.85, 1.2]]) { const a = t - e;
    if (Math.abs(a) < 1e-6 && CAMTAG === 'hs') { if (!inIF) m = Math.max(m, k2 * 0.95); continue; }
    if (a <= 0 || a > 1.2) continue; m = Math.max(m, k2 * (a < 0.03 ? 0.6 + 0.4 * a / 0.03 : Math.exp(-(a - 0.03) * 2.4))); }
  if (t > 26.6 && t < 30.2) m = Math.max(m, 0.5 * sstep(26.6, 26.8, t));
  return Math.min(m, 1.4); }
const blowAt = t => track([[0, 0.05], [18.9, 0.05], [19.0, 0.4], [26.6, 0.4], [28.2, 0.9], [30.85, 1]], t);
export function init() { initBG(); }
export const DBG = { fighterN, fighterB, camAt, clashAt, TL, jp, fRaw, ballN, emPos };

