// ===== rm2 story: Ronaldo + Messi vs Musk + Zuckerberg (2v2, Part 2) =====
import { ssPatch } from './core.js';
import { o2sx, s2o, OUT_TOTAL, SEG_BOUNDS, SEGS } from './remap6.js';
let TOUT = 0, CAMTAG = null, SEGNOW = null;
import { W, H, TAU, clamp, lerp, sstep, hash, rng, EASE, track, step, rg, lg, glow, INK, add, mix, sub, mul, norm, noise1, win, springLag } from './core.js';
import { prep, sampleK, solve, drawFighter, drawGhost, ronaldoHead, muskHead, SK, POSES, PKEYS, unP, groundHip, setShade } from './char.js';
import { initBG, drawCity, AX, AY } from './bg.js';
import * as F from './fx.js';
import * as $ from './money6.js';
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
  o.fillStyle = lg(o, lit.lp[0], lit.lp[1], e[0], e[1], [[0, `rgba(${lit.tintC},${lit.tint})`], [0.5, `rgba(${lit.tintC},${lit.tint * 0.55})`], [1, `rgba(${lit.tintC},${lit.tint * 0.1})`]]); o.fillRect(bb[0] - 200, bb[1] - 200, bb[2] - bb[0] + 400, bb[3] - bb[1] + 400);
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
function endCard(ctx, t) {
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  { const z = 1 + (t - 44.45) * 0.008; ctx.setTransform(z, 0, 0, z, W / 2 * (1 - z), 900 * (1 - z)); }
  const a = clamp((t - 44.75) / 0.6, 0, 1);
  F.embers(ctx, t, 30, '255,170,60', a * 0.5, 3); F.embers(ctx, t, 30, '80,220,255', a * 0.5, 9);
  F.slam(ctx, 'WHO WINS?', W / 2, 330, t - 44.95, 150, '#ffffff', 'rgba(255,255,255,.9)');
  if (t > 45.9) { const u = EASE.oo(clamp((t - 45.9) / 0.5, 0, 1)), b = 1 + 0.02 * Math.sin(t * 2);
    ctx.save(); ctx.globalAlpha = u; ctx.translate(lerp(-200, 255, u), 700); ctx.scale(1.62 * b, 1.62 * b); ronaldoHead(ctx, { expr: 'angry', eyeGlow: 0.5, dmg: 1, bust: 1, wind: 0.3 }, t); ctx.restore(); glow(ctx, 255, 700, 360, GOLD, 0.22 * u);
    ctx.save(); ctx.globalAlpha = u; ctx.translate(lerp(1280, 825, u), 700); ctx.scale(-1.62 * b, 1.62 * b); muskHead(ctx, { expr: 'angry', eyeGlow: 0.2, dmg: 1, bust: 1, wind: 0.3 }, t); ctx.restore(); glow(ctx, 825, 700, 360, CYAN, 0.22 * u);
    ctx.fillStyle = lg(ctx, 0, 1010, 0, 1140, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,0,1)']]); ctx.fillRect(-200, 1010, W + 400, 130); ctx.fillStyle = '#000'; ctx.fillRect(-200, 1139, W + 400, 700);
    F.slam(ctx, '?', W / 2, 690, t - 46.1, 200, '#ffd34a', 'rgba(255,200,60,1)'); }
  F.slam(ctx, 'PART 2 SOON', W / 2, 1290, t - 46.6, 110, '#ffd34a', 'rgba(255,160,40,1)');
  endCrack(ctx, t);
  F.slam(ctx, 'SUBSCRIBE TO FIND OUT', W / 2, 1420, t - 47.9, 64, '#ffffff', 'rgba(80,210,255,1)');
  if (t > 52.2) { ctx.fillStyle = `rgba(0,0,0,${clamp((t - 52.2) / 0.3, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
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

// ======================= rm2 TIMELINE (story seconds; hitstops/replays live in remap6.js) =======================
export const TL = { HOOK0: 0.6, HOOK1: 2.0, CALL0: 3.4, PORTAL: 4.6, ZLAND: 5.5, RCALL: 6.6, MESSI0: 7.4, MTRAP: 8.5, STAND: 9.05, LIKE: [10.0, 10.25, 10.5], GAT0: 11.1, GAT1: 11.85,
  TAKE: 12.6, COMBO0: 13.3, BEAMC: 13.6, COMBO: 14.0, LOW0: 14.6, ECU0: 16.4, ECU1: 17.4, MPOW: 18.1, SIUU: 19.5, ANK0: 20.0, CURL: 21.55, CURLHIT: 21.9, KB: 22.62, SHIELD: 22.4, WALLHIT: 22.9,
  EX: [23.6, 23.85, 24.5], RISE: 24.85, SPLIT0: 25.6, SPLIT1: 26.1, BEAM: 26.15, DET: 29.0, CHIP: 29.3, KICK: 30.1, BIG: 30.35, CRATER: 31.0, POSE: 32.3, END: 34.0 };
const T7 = TL;
const GOLD = '255,170,40', CYAN = '80,220,255', MONEY = '120,255,140', SKY = '130,205,255', META = '40,130,255';
const runKeys = (t0, t1, x0, x1, fc, n) => { const o = []; for (let i = 0; i <= n; i++) { const u = i / n; o.push(k(t0 + (t1 - t0) * u, i % 2 ? 'runup2' : 'runup', x0 + (x1 - x0) * u, null, fc)); } return o; };
// ======================= RONALDO (G) =======================
const R = prep([
  k(2.0, 'stance', -320, null, 1), k(3.0, ['stance', { hd: 4 }], -320), k(4.6, 'stance', -320), k(6.2, ['stance', { hd: -6 }], -320), k(6.45, 'stance2', -320, null, 1, 'o'),
  k(6.6, ['stance', { hF: [0, -46], hd: -8 }], -320, null, 1, 'o'), k(7.3, ['stance', { hF: [0, -46], hd: -8 }], -320), k(7.5, 'stance', -320, null, 1, 'o'), k(9.6, 'stance2', -320),
  k(10.9, 'stance2', -320), k(11.05, 'block', -320, null, 1, 'oo'), k(11.4, ['block', { lean: -6 }], -370), k(11.9, ['block', { lean: -10 }], -420), k(12.1, 'stance2', -420, null, 1, 'o'),
  k(12.3, 'block', -420), k(12.4, 'hurt', -430, null, 1, 'oo'), k(12.48, 'hurtAir', -440, -330, 1, 'o'), k(12.6, 'lieB', -460, -30, 1, 'oo'), k(13.0, 'lieB', -460, -30, 1), k(13.3, 'sitUp', -460, -70, 1), k(13.55, 'rise', -460), k(13.8, 'stance', -460, null, 1, 'o'),
  k(13.98, 'stance', -460), k(14.0, 'hurtAir', -380, -320, 1, 'oo'), k(14.5, 'lieB', -280, -30, 1, 'i'), k(16.0, 'lieB', -280, -30, 1), k(18.8, ['lieB', { hF: [60, 10] }], -280, -30, 1),
  k(18.95, 'crouch', -280, null, 1, 'o'), k(19.15, ['jump', { hF: [104, -92] }], -280, -420, 1, 'o'), k(19.3, ['jump', { hF: [84, -4], hB: [-10, -30] }], -280, -470, 1, 'l'), k(19.5, 'siu', -280, null, 1, 'i'), k(19.9, ['siu', { lean: -22, hd: -34 }], -280), k(20.3, 'stance', -280),
  k(22.2, 'stance', -280), k(22.35, 'fkStance', -300), k(22.45, 'runup', -270), k(22.53, 'runup2', -240), k(22.58, ['plant', { fF: [-100, 140], fB: [40, 186] }], -222, null, 1, 'o'), k(22.62, ['strike', { fF: [150, 156], lean: -8 }], -205, null, 1, 'oo'), k(22.9, 'follow', -195, null, 1, 'o'), k(23.15, 'stance', -190),
  k(23.35, 'dash', 300, null, 1, 'i'), k(23.55, 'stance2', 440, null, 1, 'o'), k(23.6, 'punch', 445, null, 1, 'oo'), k(23.72, 'stance2', 443, null, 1, 'o'), k(23.85, 'cross', 448, null, 1, 'oo'), k(23.97, 'stance2', 446, null, 1, 'o'), k(24.3, 'stance2', 446), k(24.5, 'kickHi', 455, null, 1, 'oo'), k(24.75, 'stance', 440, null, 1, 'o'),
  k(26.0, 'twin', -120, null, 1), k(27.0, ['twin', { lean: 8 }], -125), k(27.6, ['twin', { lean: 20, fF: [110, 140], fB: [-110, 150] }], -150, null, 1), k(28.2, ['twin', { lean: 26, fF: [100, 130], fB: [-120, 140] }], -160, null, 1),
  k(28.5, ['twin', { lean: 30, fF: [120, 150], fB: [-130, 130] }], -100, null, 1, 'oo'), k(29.0, ['twin', { lean: 18 }], -100), k(29.2, 'stance2', -100, null, 1, 'o'),
  k(29.4, 'crouch', -40, null, 1, 'o'), k(29.65, 'tuck', 120, -420, 1, 'o'), k(29.95, 'bike', 230, -560, 1, 'c'), k(30.1, 'bike2', 240, -560, 1, 'oo'), k(30.35, 'tuck', 300, -430, 1, 'o'), k(30.8, 'land', 380, null, 1, 'i'), k(31.2, 'stance', 380, null, 1, 'o'),
  k(32.0, 'stance', 430), k(32.3, 'stance', 430), k(32.45, 'jump', 430, -220, 1, 'o'), k(32.6, 'siu', 430, null, 1, 'i'), k(34.0, ['siu', { lean: -22, hd: -34 }], 430),
]);
// ======================= MESSI (L) =======================
const L = prep([
  k(2.0, 'stance', -1600, null, 1), k(7.4, 'runup', -1500, null, 1), ...runKeys(7.45, 8.35, -1450, -80, 1, 7), k(8.5, ['stance', { fF: [70, 150] }], -60, null, 1, 'o'), k(9.6, 'stance2', -60),
  k(9.95, 'stance2', -60), k(10.0, 'hurt', -90, null, 1, 'oo'), k(10.12, 'block', -100, null, 1, 'o'), k(10.25, 'hurt', -125, null, 1, 'oo'), k(10.37, 'block', -135, null, 1, 'o'), k(10.5, 'hurtAir', -300, -250, 1, 'oo'), k(10.85, 'land', -420, null, 1, 'i'), k(11.3, 'stance', -420, null, 1, 'o'),
  k(13.9, 'stance', -360), k(13.98, 'stance', -360), k(14.0, 'hurtAir', -300, -260, 1, 'oo'), k(14.45, 'lieB', -120, -30, 1, 'i'), k(16.5, 'lieB', -120, -30, 1), k(17.4, ['lieB', { hF: [60, 10] }], -120, -30, 1),
  k(17.55, 'kneel', -40, null, 1, 'o'), k(17.8, 'rise', 0), k(18.1, ['raise', { hF: [20, -160] }], 0, null, 1, 'oo'), k(19.6, ['raise', { hF: [24, -164] }], 0), k(19.9, 'stance2', 0, null, 1, 'o'),
  ...runKeys(20.05, 21.2, 20, 880, 1, 9), k(21.3, 'plant', 900, null, -1, 'o'), k(21.45, ['plantCock', { fF: [-120, 90] }], 905, null, -1), k(21.55, ['strike', { fF: [150, 156], lean: -8 }], 910, null, -1, 'oo'), k(21.85, 'follow', 915, null, -1, 'o'), k(22.2, 'stance', 915, null, -1), ...runKeys(22.35, 23.3, 900, -560, -1, 8), k(23.5, 'stance', -560, null, 1, 'o'), k(25.5, 'stance', -560, null, 1),
  k(26.0, 'twin', -300, null, 1), k(27.0, ['twin', { lean: 8 }], -305), k(27.6, ['twin', { lean: 20, fF: [110, 140], fB: [-110, 150] }], -330, null, 1), k(28.2, ['twin', { lean: 26, fF: [100, 130], fB: [-120, 140] }], -340, null, 1),
  k(28.5, ['twin', { lean: 30, fF: [120, 150], fB: [-130, 130] }], -290, null, 1, 'oo'), k(29.0, ['twin', { lean: 18 }], -290), k(29.15, 'stance', -280, null, 1, 'o'), k(29.3, 'juggle', -270, null, 1, 'oo'),
  k(29.55, 'crouch', -230, null, 1, 'o'), k(29.7, 'jump', -180, -250, 1, 'o'), k(29.85, 'airKick', -140, -300, 1, 'oo'), k(30.1, 'tuck', -90, -230, 1, 'o'), k(30.5, 'land', -40, null, 1, 'i'), k(31.2, 'stance', 0, null, 1, 'o'),
  k(32.0, 'stance', 120, null, 1), k(32.3, 'stance', 120), k(32.5, ['raise', { hF: [20, -160] }], 120, null, 1, 'oo'), k(34.0, ['raise', { hF: [24, -164] }], 120),
]);
// ======================= MUSK (E) =======================
const M = prep([
  k(2.0, ['kneel', { hd: 20 }], 520, null, -1), k(2.5, ['kneel', { hd: -10 }], 520), k(2.8, 'rise', 520), k(3.1, 'stance', 520, null, -1, 'o'), k(3.3, 'smug', 520, null, -1),
  k(3.45, ['stance', { hF: [0, -46], hd: -6 }], 520, null, -1, 'o'), k(4.55, ['stance', { hF: [0, -46], hd: -6 }], 520), k(4.75, 'smug', 520, null, -1, 'o'), k(9.6, 'smug', 520),
  k(10.8, 'stance', 520, null, -1), k(10.95, 'snap', 520, null, -1, 'oo'), k(11.1, 'aim', 520, null, -1, 'o'), k(11.9, ['aim', { lean: 4 }], 520), k(12.2, 'smug', 520, null, -1, 'o'),
  k(13.3, 'smug', 520), k(13.45, 'aim', 520, null, -1, 'oo'), k(14.2, ['aim', { lean: 4 }], 520), k(14.5, 'smug', 520, null, -1, 'o'), k(20.6, 'smug', 520),
  k(20.85, 'stance2', 520, null, -1), k(20.95, 'duck', 510, null, -1, 'oo'), k(21.2, 'stance2', 520, null, 1, 'o'), k(21.95, 'stance2', 520, null, 1), k(22.05, 'stance2', 520, null, -1, 'o'),
  k(22.4, ['palm', { lean: 6 }], 520, null, -1, 'oo'), k(22.88, 'palm', 520), k(22.92, 'hurt', 560, null, -1, 'oo'), k(23.15, 'skid', 640, null, -1, 'o'), k(23.4, 'stance2', 645, null, -1),
  k(23.6, 'hurt', 655, null, -1, 'oo'), k(23.72, 'stance2', 650, null, -1, 'o'), k(23.85, 'block', 652, null, -1, 'oo'), k(23.97, 'stance2', 650, null, -1, 'o'), k(24.3, 'stance2', 650), k(24.5, 'hurtAir', 760, -200, -1, 'oo'), k(24.85, 'land', 860, null, -1, 'i'),
  k(25.1, 'crouch', 860, null, -1, 'o'), k(25.35, 'float', 800, -300, -1, 'o'), k(25.6, ['raise', { hF: [40, -150] }], 790, -380, -1),
  k(26.0, 'aim', 790, -380, -1), k(27.6, ['aim', { lean: -12 }], 790, -385), k(28.2, ['aim', { lean: -14 }], 795, -390), k(28.5, ['aim', { lean: 4, hd: 10 }], 805, -380, -1, 'oo'), k(30.2, 'aim', 800, -380),
  k(30.35, 'hurt', 800, -390, -1, 'oo'), k(30.6, 'hurtAir', 1000, -300, -1, 'o'), k(31.0, 'lieB', 1150, -30, -1, 'i'), k(31.5, 'lieB', 1150, -30, -1), k(31.7, ['lieB', { hF: [20, -150] }], 1150, -30, -1, 'o'), k(34.0, ['lieB', { hF: [24, -156] }], 1150, -30, -1),
]);
// ======================= ZUCKERBERG (Z) =======================
const Z = prep([
  k(2.0, 'stance', 900, -620, -1), k(4.6, ['stance', { lean: -10 }], 900, -620, -1), k(5.0, ['crouch', { lean: 10 }], 800, -420, -1), k(5.45, 'crouch', 720, -120, -1), k(5.5, 'land', 700, null, -1, 'oo'), k(5.9, 'stance', 700, null, -1, 'o'), k(6.1, 'smug', 700, null, -1),
  k(9.5, 'stance', 700, null, -1), k(9.6, 'stance', 700), k(9.75, 'crouch', 690, null, -1, 'o'), k(9.9, 'dashF', 200, null, -1, 'oo'), k(10.0, 'punch', 120, null, -1, 'oo'), k(10.12, 'stance2', 110, null, -1, 'o'), k(10.25, 'cross', 95, null, -1, 'oo'), k(10.37, 'stance2', 90, null, -1, 'o'),
  k(10.5, 'upper', 80, null, -1, 'oo'), k(10.8, 'stance', 160, null, -1, 'o'), k(12.0, 'stance', 200, null, -1), k(12.1, 'crouch', 190, null, -1, 'o'), k(12.35, ['dash', { hF: [120, 40], hB: [110, 60] }], -220, null, -1, 'oo'), k(12.45, ['dash', { hF: [110, 70] }], -260, null, -1),
  k(12.6, ['crouch', { lean: 50 }], -300, null, -1, 'oo'), k(12.9, 'crouch', -290, null, -1), k(13.15, 'stance', -150, null, -1, 'o'), k(13.3, ['raise', { hF: [40, -150] }], 250, null, -1, 'o'), k(14.4, ['raise', { hF: [40, -150] }], 250), k(14.7, 'smug', 250, null, -1, 'o'),
  k(20.3, 'stance2', 250, null, -1), k(20.45, 'dash', 160, null, -1, 'oo'), k(20.7, 'skid', 60, null, -1, 'o'), k(21.0, 'stance2', 70, null, 1, 'o'), k(21.85, 'stance2', 70, null, 1), k(21.9, 'hurt', 40, null, 1, 'oo'), k(22.2, 'hurtAir', -120, -200, 1, 'o'), k(22.5, 'land', -200, null, 1, 'i'), k(22.8, 'stance', -200, null, 1, 'o'),
  k(24.4, 'stance', -200, null, 1), k(24.55, 'crouch', -200, null, 1, 'o'), k(24.62, 'float', -200, -200, 1), k(24.85, 'float', 940, -380, -1), k(25.6, ['raise', { hF: [40, -150] }], 950, -420, -1),
  k(26.0, 'twin', 950, -420, -1), k(27.6, ['twin', { lean: -12 }], 950, -425), k(28.2, ['twin', { lean: -14 }], 955, -430), k(28.5, ['twin', { lean: 4, hd: 10 }], 965, -420, -1, 'oo'), k(30.2, 'twin', 960, -420),
  k(30.35, 'hurt', 960, -420, -1, 'oo'), k(30.65, 'hurtAir', 1150, -320, -1, 'o'), k(31.0, 'lieB', 1320, -30, -1, 'i'), k(31.4, 'lieB', 1320, -30, -1), k(31.6, ['lieB', { hF: [20, -150] }], 1320, -30, -1, 'o'), k(34.0, ['lieB', { hF: [24, -156] }], 1320, -30, -1),
]);
// the GOAT COMBO: pull both strikers' roots so their kicking feet meet the ball at the same point on contact
let KP = null; const kickPt = () => KP || (KP = (() => { const s = sampleK(R, T7.KICK); return solve(s).fF; })());
const OVD = {};
function meet(id, K, tgtOff) { return (S, t) => { if (t < 29.6 || t > 30.6) return S; if (!OVD[id]) { const J = solve(sampleK(K, T7.KICK)), P = add(kickPt(), tgtOff); OVD[id] = [P[0] - J.fF[0], P[1] - J.fF[1]]; }
  const w = sstep(29.6, 29.98, t) * (1 - sstep(30.2, 30.6, t)); S.x += OVD[id][0] * w; S.y += OVD[id][1] * w; return S; }; }
const lOverride = null;
// ======================= STATE TRACKS =======================
const EX = {
  R: [[0, 'smirk'], [6.2, 'shock'], [6.6, 'serious'], [7.5, 'smirk'], [11.0, 'angry'], [12.4, 'pain'], [13.6, 'angry'], [14.0, 'pain'], [18.95, 'angry'], [19.15, 'shout'], [19.9, 'smirk'], [22.4, 'shout'], [22.9, 'smirk'], [23.4, 'angry'], [26.1, 'yell'], [27.6, 'pain'], [28.4, 'yell'], [29.4, 'yell'], [30.8, 'grin'], [32.45, 'shout']],
  L: [[0, 'serious'], [7.4, 'serious'], [8.5, 'smirk'], [10.0, 'pain'], [11.3, 'angry'], [14.0, 'pain'], [17.55, 'angry'], [18.1, 'shout'], [19.9, 'serious'], [21.5, 'shout'], [21.9, 'smirk'], [26.1, 'yell'], [27.6, 'pain'], [28.4, 'yell'], [29.3, 'shout'], [30.8, 'grin'], [32.5, 'grin']],
  M: [[0, 'pain'], [2.6, 'angry'], [3.1, 'smirk'], [3.5, 'talk'], [4.1, 'smirk'], [5.6, 'grin'], [10.95, 'grin'], [12.2, 'smirk'], [13.45, 'grin'], [15.9, 'talk'], [16.3, 'grin'], [20.9, 'shock'], [21.3, 'angry'], [22.4, 'smirk'], [22.92, 'pain'], [23.4, 'angry'], [23.6, 'pain'], [25.0, 'talk'], [25.55, 'angry'], [26.1, 'yell'], [27.6, 'grin'], [28.5, 'shock'], [29.0, 'yell'], [30.2, 'shock'], [30.35, 'pain']],
  Z: [[0, 'smirk'], [5.5, 'serious'], [5.75, 'talk'], [6.15, 'smirk'], [9.75, 'angry'], [10.0, 'shout'], [10.8, 'smirk'], [12.1, 'angry'], [12.9, 'grin'], [13.3, 'smirk'], [15.1, 'talk'], [15.6, 'smirk'], [20.45, 'shout'], [20.7, 'shock'], [21.9, 'pain'], [22.8, 'angry'], [26.1, 'yell'], [27.6, 'grin'], [28.5, 'shock'], [29.0, 'yell'], [30.2, 'shock'], [30.35, 'pain']],
};
const GLW = { R: [[0, 0], [19.4, 0], [19.55, 1], [30.8, 1], [31.5, 0.3]], L: [[0, 0], [16.9, 0], [17.0, 0.8], [18.1, 1], [30.8, 1], [31.5, 0.3]], M: [[0, 0], [10.9, 0], [11.0, 0.6], [12.0, 0.1], [25.0, 0.1], [25.3, 1], [30.35, 1], [30.4, 0]], Z: [[0, 0], [9.7, 0], [9.8, 0.6], [10.8, 0.1], [25.0, 0.1], [25.3, 1], [30.35, 1], [30.4, 0]] };
const DMG = { R: [[0, 0.4], [12.5, 0.4], [12.6, 0.7], [30, 0.7]], L: [[0, 0], [10.0, 0], [10.1, 0.3], [14.0, 0.3], [14.05, 0.6]], M: [[0, 0.8], [22.9, 0.8], [23.0, 1]], Z: [[0, 0], [21.85, 0], [21.95, 0.4], [30.3, 0.4], [30.4, 1]] };
const HANDS = { M: [[0, 'fist'], [3.4, 'palm'], [4.6, 'fist'], [22.35, 'palm'], [22.95, 'fist'], [25.4, 'palm'], [26.0, 'fist'], [31.65, 'thumb']], Z: [[0, 'fist'], [13.25, 'palm'], [14.5, 'fist'], [25.4, 'palm'], [26.0, 'fist'], [31.55, 'thumb']], R: [[0, 'fist'], [26.0, 'palm'], [29.2, 'fist']], L: [[0, 'fist'], [26.0, 'palm'], [29.15, 'fist']] };
const TALK = [['M', 2.25, 2.7], ['M', 3.5, 4.0], ['Z', 4.05, 4.5], ['Z', 5.75, 6.15], ['R', 6.75, 7.25], ['L', 8.75, 9.05], ['Z', 15.1, 15.6], ['L', 16.9, 17.3], ['M', 25.0, 25.5], ['Z', 31.7, 32.2]];
const mouthT = (id, t) => { for (const [w, a, b] of TALK) if (w === id && t >= a && t <= b) return 0.45 + 0.45 * Math.sin((t - a) * 23) * Math.sin((t - a) * 9 + 1); return 0; };
const auraA = { R: t => track([[0, 0], [19.45, 0], [19.6, 1.1], [26, 1.0], [29.0, 1.3], [30.8, 1.0], [32, 0.5]], t), L: t => track([[0, 0], [7.45, 0.25], [8.5, 0], [17.0, 0], [18.1, 1.1], [19.7, 0.7], [20, 0.9], [29.0, 1.3], [30.8, 1.0], [32, 0.5]], t),
  M: t => track([[0, 0], [25.0, 0], [25.3, 1.0], [30.35, 1.2], [30.4, 0]], t), Z: t => track([[0, 0], [9.75, 0], [9.85, 0.5], [10.8, 0], [25.0, 0], [25.3, 1.0], [30.35, 1.2], [30.4, 0]], t) };
const raAt = t => Math.max(auraA.R(t), auraA.L(t)), maAt = t => Math.max(auraA.M(t), auraA.Z(t));
const pantAmt = t => track([[0, 0], [14.5, 0], [14.8, 1.2], [17.3, 1.2], [17.6, 0], [31.0, 0], [31.3, 1.0], [32.2, 0.3]], t);
const FIG = { R: { K: R, seed: 1, who: 'G', ov: null }, L: { K: L, seed: 3, who: 'L', ov: lOverride }, M: { K: M, seed: 2, who: 'E', ov: null }, Z: { K: Z, seed: 4, who: 'Z', ov: null } };
const fighter = (id, t) => memo(id, t, () => { const f = FIG[id], S = motion(f.K, t, f.seed, f.ov, id === 'R' || id === 'L' ? pantAmt(t) : 0); return { S, J: solve(S) }; });
const fighterR = t => fighter('R', t), fighterL = t => fighter('L', t), fighterM = t => fighter('M', t), fighterZ = t => fighter('Z', t);
const KEY = { R: fighterR, L: fighterL, M: fighterM, Z: fighterZ };
const visible = (id, t) => id === 'L' ? t >= 7.35 : id === 'Z' ? t >= 4.7 && !(t > 24.58 && t < 24.86) : true;
const ST = (id, t) => ({ who: FIG[id].who, ...exprB(EX[id], t), eyeGlow: track(GLW[id], t), dmg: track(DMG[id], t), hand: step(HANDS[id], t, 'fist'), sweat: (id === 'R' || id === 'L') && t > 14.6 && t < 17.4,
  num7: id === 'R' ? clamp((auraA.R(t) - 0.4) * 1.5, 0, 1) : 0, xglow: id === 'M' || id === 'Z' ? track(GLW[id], t) : 0,
  cannon: id === 'M' && ((t > 10.95 && t < 12.1) || (t > 13.45 && t < 14.4)), cannonFn: (c, hn, el) => $.armCannon(c, hn, el, 0.85, t, t > T7.GAT0 && t < T7.GAT1 ? 1 : 0, 0) });

// ======================= CAMERA =======================
const CU = (fn, j, tt, o) => { const p = fn(tt).J[j]; return [p[0] + o[0], p[1] + o[1]]; };
const CAM = [
  C(2.0, 520, -230, 1.38, 's'), C(3.35, 520, -280, 1.28),
  C(3.4, 420, -360, 1.3, 's'), C(4.55, 430, -380, 1.45),
  C(4.6, 820, -560, 0.82, 's'), C(5.45, 730, -380, 0.92), C(5.6, 700, -300, 1.3, 's'), C(6.15, 690, -300, 1.42),
  C(6.2, -320, -320, 1.5, 's'), C(7.35, -320, -330, 1.62),
  C(7.4, -1300, -300, 1.2, 's'), C(8.4, -260, -300, 1.2, 'o'), C(8.5, -200, -330, 1.0, 's'), C(9.0, -190, -330, 1.05),
  C(9.05, 200, -380, 0.8, 's'), C(9.55, 200, -400, 0.84),
  C(9.6, 300, -330, 1.0, 's'), C(10.75, 40, -330, 1.05),
  C(10.8, 470, -330, 1.3, 's'), C(11.3, 450, -330, 1.4), C(11.35, -360, -320, 1.3, 's'), C(11.95, -400, -320, 1.4),
  C(12.0, -100, -330, 1.05, 's'), C(13.15, -330, -300, 1.1),
  C(13.2, -50, -400, 0.82, 's'), C(14.55, -150, -360, 0.86),
  C(14.6, -200, -120, 1.25, 's'), C(15.45, -200, -140, 1.35), C(15.5, 400, -300, 1.3, 's'), C(16.35, 400, -320, 1.4),
  C(17.4, 0, -250, 1.32, 's'), C(18.75, -20, -340, 1.2),
  C(18.8, -280, -450, 0.82, 's'), C(19.5, -280, -400, 0.86), C(19.95, -280, -380, 0.9),
  C(20.0, -60, -330, 1.0, 's'), C(21.25, 780, -330, 1.0, 'o'), C(21.3, 480, -380, 0.8, 's'), C(21.95, 480, -380, 0.84),
  C(22.0, 100, -380, 0.84, 's'), C(23.25, 200, -380, 0.86),
  C(23.3, 540, -320, 1.2, 's'), C(24.8, 600, -330, 1.25),
  C(24.85, 870, -520, 1.2, 's'), C(25.55, 870, -600, 1.25),
  C(26.15, 400, -400, 0.84, 's'), C(27.15, 400, -400, 0.87),
  C(27.2, -200, -330, 1.38, 's'), C(27.95, -190, -330, 1.55),
  C(28.0, 870, -560, 1.42, 's'), C(28.45, 870, -560, 1.58),
  C(28.5, 400, -420, 0.86, 's'), C(29.0, 400, -420, 0.86), C(29.6, 200, -500, 0.82), C(30.1, 400, -520, 0.86),
  C(30.36, 900, -400, 0.88, 's'), C(31.0, 1150, -300, 0.85),
  C(31.4, 1235, -260, 0.95, 's'), C(32.25, 1235, -280, 1.0),
  C(32.3, 275, -330, 1.22, 's'), C(33.95, 275, -370, 1.3),
];
const SHAKE = [[2.0, 8, 0.4], [5.5, 30, 0.6], [10.0, 8, 0.15], [10.25, 8, 0.15], [10.5, 14, 0.25], [11.1, 5, 0.8], [12.6, 40, 0.8], [14.0, 55, 1.0], [18.1, 22, 0.5], [19.5, 60, 1.0], [21.9, 20, 0.4], [22.9, 30, 0.5], [23.6, 8, 0.15], [23.85, 8, 0.15], [24.5, 14, 0.3],
  [26.15, 20, 0.5], [29.85, 14, 0.2], [26.2, 6, 2.8], [28.5, 22, 0.4], [29.0, 80, 0.8], [30.1, 30, 0.3], [30.35, 50, 0.5], [31.0, 70, 1.2]];
const FLASH = [[5.5, 0.5, 0.25, '160,200,255'], [12.6, 0.4, 0.25], [14.0, 0.6, 0.35, '170,255,160'], [18.1, 0.5, 0.35, '190,230,255'], [19.5, 0.5, 0.3, '255,210,90'], [21.9, 0.5, 0.25, '180,225,255'], [22.9, 0.5, 0.3, '170,255,160'],
  [26.15, 0.4, 0.3], [29.0, 1, 0.22], [31.0, 0.7, 0.4, '255,220,170']];
const IMPACT = [5.5, 12.6, 14.0, 19.5, 21.9, 22.9, 26.15, 29.0, 30.35, 31.0];
const IFMAP = { 12.6: ['inv', 6], 14.0: ['green', 6], 19.5: ['bw', 6], 21.9: ['sky', 5], 30.35: ['spark', 12] };
const HSAMP = { 29.85: 10, 5.5: 16, 10.0: 8, 10.25: 8, 10.5: 12, 12.6: 26, 14.0: 30, 19.5: 26, 21.9: 16, 22.9: 20, 23.6: 8, 23.85: 8, 24.5: 12, 30.35: 34, 31.0: 30 };
const PART1 = 520;
const DECALS = [{ t: -5, x: PART1, s: 1.3, seed: 1 }, { t: 12.6, x: -460, s: 0.8, seed: 2 }, { t: 19.5, x: -280, s: 1.5, seed: 3 }, { t: 31.0, x: 1235, s: 1.9, seed: 4 }];
const FISS = [[-5, PART1, 1.1, 1, MONEY, 0.5], [12.6, -460, 0.7, 2, META, 0.4], [18.1, 0, 1.1, 3, SKY, 1.0], [19.5, -280, 1.5, 4, GOLD], [26.2, -200, 0.9, 5, GOLD, 1.0], [26.2, 870, 0.9, 6, CYAN, 1.0], [31.0, 1235, 2.0, 7, '255,235,200']];
const ROCKS = [[5.5, 700, 0.8, 1, 12, 'fling', META], [12.6, -460, 0.8, 2, 12, 'fling', '255,255,255'], [18.1, 0, 1.0, 3, 14, 'lift', SKY, 600, 1.6], [19.5, -280, 1.3, 4, 18, 'fling', GOLD], [26.2, 300, 1.3, 5, 20, 'lift', '255,240,200', 900, 2.8], [31.0, 1235, 1.5, 6, 22, 'fling', '255,230,200']];
const HITS = [[10.0, 'Z', 'hF', 0.6, META], [10.25, 'Z', 'hB', 0.6, META], [10.5, 'Z', 'hF', 0.9, META], [23.6, 'R', 'hF', 0.5, GOLD], [23.85, 'R', 'hB', 0.45, '255,255,255'], [24.5, 'R', 'fF', 0.8, GOLD]];
const SLAMS = [[5.5, 700, 0.8, '160,200,255'], [12.6, -460, 0.9, '255,255,255'], [14.45, -150, 0.5, '220,220,255'], [18.1, 0, 1.0, SKY], [19.5, -280, 1.7, '255,200,90'], [31.0, 1235, 1.7, '255,255,255'], [30.8, 300, 0.4, '220,220,255'], [32.6, 430, 0.6, GOLD]];
const DUSTS = [[5.5, 700, 1.0, 1], [8.5, -60, 0.6, 2], [10.85, -420, 0.6, 3], [12.6, -460, 1.2, 4], [14.5, -200, 0.9, 5], [19.5, -280, 2.0, 6], [20.7, 60, 0.7, 7], [22.5, -200, 0.7, 8], [23.15, 640, 0.6, 9], [24.85, 860, 0.7, 10], [31.0, 1235, 1.3, 11], [30.8, 300, 0.7, 12]];
const CRATERS = [[-5, PART1, 1.2, 1], [12.6, -460, 0.6, 2], [19.5, -280, 1.4, 3], [31.0, 1235, 1.8, 4]];
const TRAILS = [[9.88, 10.02, 'Z', 'hF', '120,170,255'], [10.2, 10.3, 'Z', 'hB', '120,170,255'], [10.42, 10.52, 'Z', 'hF', '120,170,255'], [12.25, 12.4, 'Z', 'hF', '120,170,255'], [21.45, 21.6, 'L', 'fF', '180,225,255'], [22.55, 22.66, 'R', 'fF', '255,190,80'],
  [23.55, 23.65, 'R', 'hF', '255,230,180'], [23.8, 23.9, 'R', 'hB', '255,230,180'], [24.42, 24.55, 'R', 'fF', '255,190,80'], [29.9, 30.12, 'R', 'fF', '255,170,60'], [29.72, 29.88, 'L', 'fF', '170,220,255']];
const GSMOKE = [[12.6, -460, 0.7], [14.0, -300, 1.0], [19.5, -280, 1.4], [29.0, 300, 1.0], [31.0, 1235, 0.45]];
const SPEED = [[4.6, 5.5, 0.6, '150,190,255'], [7.4, 8.45, 0.9, '190,230,255'], [9.85, 10.0, 0.8, '150,190,255'], [12.3, 12.6, 0.8, '255,255,255'], [13.6, 14.1, 0.6, '170,255,160'], [17.9, 18.6, 0.6, '190,230,255'], [19.5, 19.9, 1, '255,240,200'],
  [20.05, 21.3, 0.75, '190,230,255'], [22.62, 22.9, 0.7, '255,230,180'], [26.15, 29.0, 0.45, '255,255,255'], [29.6, 30.35, 1, '255,255,255']];
const RINGS = [[5.5, [700, -60], 1.0, 0.45], [12.6, [-460, -60], 1.0, 0.45], [14.0, [-330, -200], 1.2, 0.5], [18.1, [0, -200], 1.6, 0.7], [19.5, [-280, -60], 2.2, 0.9], [21.9, 'zc', 0.8, 0.4], [22.9, [420, -160], 0.9, 0.45], [26.2, 'cl', 1.2, 0.5], [29.0, 'cl', 2.4, 0.8], [30.35, 'big', 1.4, 0.5], [31.0, [1235, -60], 2.0, 0.8]];
const FLARES = [[5.5, [700, -60], 0.9, '160,200,255', 0.5], [18.1, [0, -200], 1.2, '190,230,255', 0.7], [19.5, [-280, -60], 1.6, '255,200,90', 0.8], [29.0, 'cl', 2.0, '255,255,255', 0.8], [31.0, [1235, -60], 1.6, '255,230,200', 0.8]];
const DUTCH = { 2.0: -0.04, 6.2: 0.05, 9.05: -0.07, 10.8: 0.04, 11.35: -0.05, 12.0: 0.04, 14.6: -0.06, 15.5: 0.05, 17.4: -0.06, 21.3: 0.04, 23.3: -0.05, 24.85: 0.06, 27.2: 0.06, 28.0: -0.06, 31.4: 0.05, 32.3: -0.05 };
const POI = [[4.6, 5.5, 650, -900, 1150, -300], [13.2, 14.5, -900, -500, 600, 0], [21.3, 21.95, 0, -500, 950, 0], [26.15, 27.15, -400, -600, 1050, 0], [28.5, 30.35, -400, -700, 1050, 0], [30.36, 31.4, 700, -600, 1400, 0]];
const SPECIAL = [[0, 0.6, 'ff'], [0.6, 2.0, 'hook'], [16.4, 17.4, 'ecu'], [25.6, 26.1, 'split'], [34.0, 99, 'end']];
const CUTS = CAM.filter(c => c[2] === 's').map(c => c[0]);
const BOUNDS = [...CUTS.map(s2o), ...SEG_BOUNDS, ...SPECIAL.map(s => s2o(s[0]))].sort((a, b) => a - b);
export function subT(tf, o) { let t = Math.max(0, tf + o); for (const b of BOUNDS) { if (tf < b && t >= b) t = b - 1e-4; if (t < b && tf >= b) t = b; } return t; }
const shotOf = t => { let s = 2.0; for (const c of CUTS) if (c <= t + 1e-9) s = c; return s; };
function subjects(t) { const o = []; for (const id of ['R', 'L', 'M', 'Z']) if (visible(id, t)) o.push(bboxJ(KEY[id](t).J));
  for (const [a, b, x0, y0, x1, y1] of POI) if (t >= a && t <= b) o.push([x0, y0, x1, y1, 0]); return o; }
function camRaw(t) {
  const c = track(CAM, t), z1 = c[2] * 1.8; let x = c[0], y = c[1], z = z1;
  if (c[2] >= 1.157) return { x, y, z: c[2] * 1.34 * 1.12 };
  const vx0 = c[0] - 540 / z1, vx1 = c[0] + 540 / z1, vy0 = c[1] - 1150 / z1, vy1 = c[1] + 770 / z1;
  let U = null; for (const b of subjects(t)) { const ix = Math.max(0, Math.min(b[2], vx1) - Math.max(b[0], vx0)), iy = Math.max(0, Math.min(b[3], vy1) - Math.max(b[1], vy0)); const fr = ix * iy / ((b[2] - b[0]) * (b[3] - b[1]));
    if (fr > (b[4] != null ? b[4] : 0.02)) U = U ? [Math.min(U[0], b[0]), Math.min(U[1], b[1]), Math.max(U[2], b[2]), Math.max(U[3], b[3])] : b.slice(0, 4); }
  if (!U) return { x, y, z: z1 * 1.12 };
  const zf = Math.min((SAFE[2] - SAFE[0]) / (U[2] - U[0]), (SAFE[3] - SAFE[1]) / (U[3] - U[1]));
  z = clamp(Math.min(z1 * 1.45, zf), z1 * 0.55, 3.4);
  const ux = (U[0] + U[2]) / 2, uy = (U[1] + U[3]) / 2; x = lerp(x, ux, 0.55); y = lerp(y, uy + 120 / z, 0.45);
  const xlo = U[2] - (SAFE[2] - 540) / z, xhi = U[0] + (540 - SAFE[0]) / z; x = xlo > xhi ? (xlo + xhi) / 2 : clamp(x, xlo, xhi);
  const ylo = U[3] - (SAFE[3] - 1150) / z, yhi = U[1] + (1150 - SAFE[1]) / z; y = ylo > yhi ? (ylo + yhi) / 2 : clamp(y, ylo, yhi);
  return { x, y, z };
}
let HSK = 0;
const bigPt = () => mix(fighterM(T7.BIG).J.Sp, fighterZ(T7.BIG).J.Sp, 0.5);
function camAt(t) {
  if (CAMTAG === 'ffw') return { x: 420, y: -440, z: 0.86 * 1.55 * 1.12, q: 0, rot: -0.06 };
  if (CAMTAG === 'low' || CAMTAG === 'pov') { const c = bigPt(), lo = CAMTAG === 'low';
    const z = lo ? 1.6 : 2.8 + (t - 30.2) * 2, rot = lo ? -0.16 : 0.12; const sx = noise1(TOUT * 40) * HSK, sy = noise1(TOUT * 43 + 3) * HSK;
    return { x: (lo ? c[0] - 160 : c[0] - 40) + sx / z, y: (lo ? c[1] + 60 : c[1] - 10) + sy / z, z, q: HSK, rot }; }
  const s0 = shotOf(t), u = (t - s0) / CDT, n = Math.floor(u), f = u - n; const a = camSmooth(s0 + n * CDT), b = shotOf(s0 + (n + 1) * CDT) === s0 ? camSmooth(s0 + (n + 1) * CDT) : a;
  let x = lerp(a.x, b.x, f), y = lerp(a.y, b.y, f), z = Math.exp(lerp(a.lz, b.lz, f));
  let sx = 0, sy = 0; for (const [t0, A, d] of SHAKE) { if (t < t0 || t > t0 + d) continue; const uu = (t - t0) / d, amp = A * (1 - uu) * (1 - uu); sx += noise1(t * 40 + t0) * amp; sy += noise1(t * 43 + t0 * 3) * amp; }
  sx += noise1(TOUT * 47) * HSK; sy += noise1(TOUT * 51 + 7) * HSK * 0.7;
  let push = 0, roll = 0; for (const ti of IMPACT) { const ag = t - ti; if (ag < -0.12 || ag > 1.2) continue; push += ag < 0 ? -0.025 * Math.sin((ag + 0.12) / 0.12 * Math.PI) : 0.09 * Math.exp(-ag * 5) * (1 - Math.exp(-ag * 60)); if (ag > 0) roll += 0.03 * Math.exp(-ag * 4) * Math.sin(ag * 22); }
  for (const ti of [10.0, 10.25, 10.5, 23.6, 23.85, 24.5]) { const ag = t - ti; if (ag > 0 && ag < 0.4) push += 0.04 * Math.exp(-ag * 9); }
  if (CAMTAG === 'hs') push += 0.05;
  z *= 1 + push; const rot = (DUTCH[s0] || 0) + roll + noise1(t * 0.7 + 3) * 0.006;
  return { x: x + sx / z, y: y + sy / z + noise1(t * 0.9) * 3, z, q: Math.hypot(sx, sy), rot };
}
// ======================= PROPS / PATHS =======================
const footOf = (id, tt, o = [6, -22]) => { const f = KEY[id](tt).J.fF; return [f[0] + o[0] * KEY[id](tt).S.fc, Math.min(-24, f[1] + o[1] + 22)]; };
function messiBall(t) { // dribble ball (7.4-8.5 run-in, 20.05-21.3 ANKARA run), rest under the foot otherwise
  if (t < T7.MESSI0) return null;
  if (t < T7.MTRAP || (t >= 20.0 && t < 21.3)) { const f = fighterL(t).J; const lead = [f.H[0] + 95 * f.fc, -24 - Math.abs(Math.sin(t * 15)) * 30]; return lead; }
  if (t < 9.6) return footOf('L', T7.MTRAP, [8, -10]);
  if (t >= 17.4 && t < 20.0) return [90, -24];
  if (t >= 21.3 && t < T7.CURL) { const f = footOf('L', T7.CURL, [6, -6]), p = [fighterL(21.3).J.H[0] + 95, -24], u = clamp((t - 21.3) / (T7.CURL - 21.3), 0, 1); return mix(p, f, u); }
  return null;
}
const MKT = 29.85, mKick = () => { const f = fighterL(MKT).J.fF; return [f[0] + 14, f[1] - 6]; };
const curlP0 = () => footOf('L', T7.CURL, [6, -6]), zChest = () => fighterZ(T7.CURLHIT).J.Sp;
function curlBall(t) { const a = curlP0(), b = zChest(), u = clamp((t - T7.CURL) / (T7.CURLHIT - T7.CURL), 0, 1), c = [mix(a, b, 0.5)[0], -760]; const q = 1 - u; return [q * q * a[0] + 2 * q * u * c[0] + u * u * b[0], q * q * a[1] + 2 * q * u * c[1] + u * u * b[1]]; }
const kbRest = () => footOf('R', T7.KB, [10, -2]);
function ricochet(t) { const a = zChest(), b = kbRest(), u = clamp((t - T7.CURLHIT) / (22.4 - T7.CURLHIT), 0, 1); const p = mix(a, b, u); return [p[0], Math.min(-24, p[1] - 500 * Math.sin(u * Math.PI))]; }
const WALLX = 420;
function kbBall(t) { const a = kbRest(), b = [WALLX, -160], u = clamp((t - T7.KB) / (T7.WALLHIT - T7.KB), 0, 1), p = mix(a, b, u); return [p[0] + 18 * Math.sin(u * 40) * Math.sin(u * Math.PI), p[1] - 140 * Math.sin(u * Math.PI)]; }
function goatBall(t) { const P = kickPt(), lf = footOf('L', T7.CHIP, [6, -8]);
  if (t < T7.CHIP) return lf;
  const Q = mKick(); if (t < MKT) { const u = (t - T7.CHIP) / (MKT - T7.CHIP); const p = mix(lf, Q, u); return [p[0], p[1] - 260 * Math.sin(u * Math.PI)]; }
  if (t < T7.KICK) { const u = (t - MKT) / (T7.KICK - MKT); const p = mix(Q, P, u); return [p[0], p[1] - 160 * Math.sin(u * Math.PI)]; }
  const u = clamp((t - T7.KICK) / (T7.BIG - T7.KICK), 0, 1); return mix(P, bigPt(), EASE.i(u)); }
const muzzle = t => { const m = fighterM(t).J; return add(m.hF, mul(norm(sub(m.hF, m.eF)), 58)); };
const gatTgt = t => fighterR(Math.max(0, t - 0.14)).J.Sp;
const PORTA = [360, -250], PORTB = [-760, -250];
const beamG0 = t => { const r = fighterR(t).J, l = fighterL(t).J; return mix(mix(r.hF, r.hB, 0.5), mix(l.hF, l.hB, 0.5), 0.5); };
const beamGR = t => { const J = fighterR(t).J; return add(handMid(J), [22, 0]); }, beamGL = t => { const J = fighterL(t).J; return add(handMid(J), [22, 0]); };
const mergeG = t => add(mix(beamGR(t), beamGL(t), 0.5), [110, -20]);
const beamB0 = t => { const m = fighterM(t).J, z = fighterZ(t).J; return add(mix(add(m.hF, mul(norm(sub(m.hF, m.eF)), 18)), handMid(z), 0.5), [-60, 20]); };
const CLX = [[26.15, 330], [26.9, 300], [27.5, 140], [28.1, 80], [28.4, 90], [28.6, 360], [28.8, 330], [29.0, 330]];
function clashAt(t) { const x = track(CLX, t), a = mergeG(t), b = beamB0(t), u = clamp((x - a[0]) / (b[0] - a[0]), 0.05, 0.95); return [x, lerp(a[1], b[1], u) + Math.sin(t * 30) * 4]; }
const ptOf = (p, t) => p === 'cl' ? clashAt(Math.min(t, 28.99)) : p === 'big' ? bigPt() : p === 'zc' ? zChest() : p;
// ---------- new props ----------
function surfboard(ctx, p, ang, s = 1) { ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(ang); ctx.scale(s, s);
  const sh = () => { ctx.beginPath(); ctx.moveTo(-120, 0); ctx.quadraticCurveTo(-110, -16, -20, -17); ctx.quadraticCurveTo(110, -15, 140, 0); ctx.quadraticCurveTo(110, 15, -20, 15); ctx.quadraticCurveTo(-110, 14, -120, 0); ctx.closePath(); };
  sh(); ctx.lineWidth = 9; ctx.strokeStyle = INK; ctx.stroke(); ctx.fillStyle = '#f4f2ea'; ctx.fill();
  ctx.save(); sh(); ctx.clip(); ctx.fillStyle = '#1877f2'; ctx.fillRect(-130, -4, 280, 8); ctx.fillStyle = 'rgba(0,0,0,.18)'; ctx.fillRect(-130, 6, 280, 12); ctx.restore();
  ctx.fillStyle = INK; ctx.beginPath(); ctx.moveTo(-90, 14); ctx.lineTo(-70, 40); ctx.lineTo(-60, 14); ctx.closePath(); ctx.fill(); ctx.restore(); }
function portal(ctx, p, r, t, a = 1, sy = 1) { if (a <= 0.01 || r < 2) return; ctx.save(); ctx.translate(p[0], p[1]); ctx.scale(1, sy); ctx.globalAlpha = a;
  ctx.fillStyle = rg(ctx, 0, 0, 0, r, [[0, 'rgba(10,20,60,.95)'], [0.7, 'rgba(20,60,180,.85)'], [1, 'rgba(60,140,255,0)']]); ctx.beginPath(); ctx.arc(0, 0, r, 0, TAU); ctx.fill();
  ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < 5; i++) { ctx.strokeStyle = `rgba(${i % 2 ? '120,190,255' : '40,120,255'},${0.7 - i * 0.1})`; ctx.lineWidth = 10 - i; ctx.beginPath(); ctx.arc(0, 0, r * (0.55 + i * 0.1), t * (3 + i) + i, t * (3 + i) + i + 4.2); ctx.stroke(); }
  ctx.lineWidth = 14; ctx.strokeStyle = 'rgba(160,210,255,.9)'; ctx.beginPath(); ctx.arc(0, 0, r * 0.96, 0, TAU); ctx.stroke(); ctx.restore();
  ctx.save(); ctx.globalAlpha = a; metaLogo(ctx, p[0], p[1], r / 60, 1); ctx.restore(); }
function likeFist(ctx, p, s, a = 1, dir = -1) { if (a <= 0.01) return; ctx.save(); ctx.translate(p[0], p[1]); ctx.scale(s * dir, s); ctx.globalAlpha = a;
  glow(ctx, 0, 0, 90, META, 0.6);
  const fist = () => { ctx.beginPath(); ctx.roundRect(-40, -18, 70, 58, 18); }, thumb = () => { ctx.beginPath(); ctx.roundRect(-30, -70, 26, 60, 13); };
  for (const f of [thumb, fist]) { f(); ctx.lineWidth = 12; ctx.strokeStyle = INK; ctx.stroke(); }
  for (const f of [thumb, fist]) { f(); ctx.fillStyle = '#1877f2'; ctx.fill(); }
  ctx.strokeStyle = 'rgba(255,255,255,.85)'; ctx.lineWidth = 4; for (const y of [0, 14, 28]) { ctx.beginPath(); ctx.moveTo(-8, y); ctx.lineTo(26, y); ctx.stroke(); }
  ctx.fillStyle = 'rgba(255,255,255,.5)'; ctx.beginPath(); ctx.roundRect(-24, -62, 8, 40, 4); ctx.fill(); ctx.restore(); }
const HOLO = { c: null };
function hologram(ctx, p, s, t, a, mo) { if (a <= 0.01) return; if (!HOLO.c) { HOLO.c = document.createElement('canvas'); HOLO.c.width = 400; HOLO.c.height = 460; }
  const o = HOLO.c.getContext('2d'); o.setTransform(1, 0, 0, 1, 0, 0); o.globalCompositeOperation = 'source-over'; o.clearRect(0, 0, 400, 460);
  o.save(); o.translate(200, 200); o.scale(-0.95, 0.95); anyHead6(o, 'Z', { expr: mo > 0 ? 'talk' : 'smirk', mo, wind: 0.1, bust: 1 }, t); o.restore();
  o.globalCompositeOperation = 'source-atop'; o.fillStyle = 'rgba(60,150,255,.55)'; o.fillRect(0, 0, 400, 460); o.fillStyle = 'rgba(0,10,40,.35)'; for (let y = (t * 120) % 8; y < 460; y += 8) o.fillRect(0, y, 400, 3);
  ctx.save(); ctx.globalAlpha = a * (0.75 + 0.25 * Math.sin(t * 40) * Math.sin(t * 13)); ctx.drawImage(HOLO.c, p[0] - 200 * s, p[1] - 200 * s, 400 * s, 460 * s);
  ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = a * 0.35; ctx.fillStyle = lg(ctx, p[0], p[1] + 260 * s, p[0], p[1] - 160 * s, [[0, 'rgba(80,170,255,.8)'], [1, 'rgba(80,170,255,0)']]);
  ctx.beginPath(); ctx.moveTo(p[0] - 14, p[1] + 270 * s); ctx.lineTo(p[0] + 14, p[1] + 270 * s); ctx.lineTo(p[0] + 170 * s, p[1] - 160 * s); ctx.lineTo(p[0] - 170 * s, p[1] - 160 * s); ctx.closePath(); ctx.fill(); ctx.restore(); }
function phone(ctx, J, fc) { const h = J.hF; ctx.save(); ctx.translate(h[0] - 4 * fc, h[1] - 6); ctx.rotate(-0.15 * fc); ctx.beginPath(); ctx.roundRect(-8, -22, 16, 36, 5); ctx.lineWidth = 6; ctx.strokeStyle = INK; ctx.stroke(); ctx.fillStyle = '#20232c'; ctx.fill(); ctx.fillStyle = '#6fb6ff'; ctx.fillRect(-6, -19, 12, 30); ctx.restore(); }
function ballonOrbit(ctx, c, t, a) { if (a <= 0.01) return; for (let i = 0; i < 8; i++) { const an = t * 3 + i * TAU / 8, x = c[0] + Math.cos(an) * 190, y = c[1] + Math.sin(an) * 60, front = Math.sin(an) > 0;
  ctx.save(); ctx.globalAlpha = a; glow(ctx, x, y, 40, '255,210,90', 0.6); ctx.beginPath(); ctx.arc(x, y, front ? 20 : 15, 0, TAU); ctx.lineWidth = 6; ctx.strokeStyle = INK; ctx.stroke(); ctx.fillStyle = rg(ctx, x - 6, y - 6, 2, 22, [[0, '#fff6c8'], [0.5, '#f2c33a'], [1, '#a5720e']]); ctx.fill(); ctx.restore(); } }
function skyComet(ctx, p, dir, r, t) { const d = norm(dir), n = [-d[1], d[0]], tail = sub(p, mul(d, 700));
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (const [w, c, a] of [[r * 2.4, '40,120,255', 0.35], [r * 1.4, '140,210,255', 0.55], [r * 0.6, '255,240,190', 0.8]]) { ctx.fillStyle = lg(ctx, p[0], p[1], tail[0], tail[1], [[0, `rgba(${c},${a})`], [1, `rgba(${c},0)`]]);
    ctx.beginPath(); ctx.moveTo(p[0] + n[0] * w, p[1] + n[1] * w); ctx.lineTo(tail[0], tail[1]); ctx.lineTo(p[0] - n[0] * w, p[1] - n[1] * w); ctx.closePath(); ctx.fill(); } ctx.restore(); F.football(ctx, p[0], p[1], r * 0.8, t, 1, 20); }

// ======================= LIGHTS =======================
function lightsAt(t, FT) {
  const L0 = []; const A = (p, rgb, I, Rr = 600) => { if (I > 0.01) L0.push({ p, rgb, I, R: Rr }); };
  A(FT.R.J.Sp, '255,140,40', auraA.R(t) * 0.8, 520); A(FT.L.J.Sp, SKY, auraA.L(t) * 0.8, 520); A(FT.M.J.Sp, '70,200,255', auraA.M(t) * 0.7, 520); A(FT.Z.J.Sp, META, auraA.Z(t) * 0.7, 520);
  if (t > T7.PORTAL && t < 6.0) A([900, -620], META, 1.2, 800);
  if (t > 3.5 && t < 4.6) A(add(FT.M.J.Hd, [-160, -60]), '90,170,255', 0.8, 500);
  if (t > T7.GAT0 && t < T7.GAT1) A(muzzle(t), '255,220,90', 0.9, 500);
  if (t > T7.BEAMC && t < 14.3) { A(PORTA, MONEY, 1.0, 600); A(PORTB, MONEY, 1.2, 700); }
  if (t > T7.CURL && t < T7.CURLHIT) A(curlBall(t), SKY, 1.1, 600);
  if (t > T7.KB && t < T7.WALLHIT) A(kbBall(t), GOLD, 1.1, 600);
  if (t > T7.BEAM && t < T7.DET) { const c = clashAt(t); A(add(c, [-60, 0]), GOLD, 1.5, 900); A(add(c, [60, 0]), '90,170,255', 1.4, 900); }
  if (t > T7.CHIP && t < T7.BIG) A(goatBall(t), GOLD, 1.3, 700);
  for (const [t0, x, s, , rgb, sp] of FISS) { const ag = t - t0; if (ag > 0) A([x, -10], rgb, 0.5 * s * clamp(1 - (ag - (sp || 0.35)) / 3.5, 0.15, 1) * clamp(ag / 0.2, 0, 1), 520 * s); }
  for (const [t0, p, rgb, s, d] of [[T7.DET, 'cl', '255,255,255', 2.0, 0.6], [T7.CRATER, [1235, -60], '255,230,200', 1.8, 1.4], [T7.SIUU, [-280, -60], GOLD, 1.6, 1.0], [T7.MPOW, [0, -200], SKY, 1.4, 1.0], [T7.WALLHIT, [WALLX, -160], MONEY, 1.0, 0.6], [T7.COMBO, [-330, -200], MONEY, 1.4, 0.8]]) { const ag = t - t0; if (ag >= 0 && ag < d) A(ptOf(p, t0), rgb, s * 1.6 * Math.pow(1 - ag / d, 2), 700 * s); }
  return L0;
}
function hitPulse(who, t) { let a = 0; for (const [th, w, key, s] of HITS) { if (w === who) continue; const ag = t - th; if (ag >= 0 && ag < 0.5) a += s * Math.exp(-ag * 9) * Math.cos(ag * 38); } for (const th of IMPACT) { const ag = t - th; if (ag >= 0 && ag < 0.5) a += 0.5 * Math.exp(-ag * 9) * Math.cos(ag * 38); } return clamp(a, -0.6, 0.9); }

// ======================= RENDER =======================
export function render(ctx, tOut) {
  TOUT = tOut; const [t, cam, seg] = o2sx(tOut); CAMTAG = cam; SEGNOW = seg;
  HSK = cam === 'hs' ? (HSAMP[seg.a] || 14) * Math.pow(1 - (tOut - seg.o0) / (seg.o1 - seg.o0), 1.5) : (cam === 'low' || cam === 'pov') ? 10 : 0;
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  if (t < T7.HOOK0) return flashForward(ctx, t);
  if (t < T7.HOOK1) return hook4(ctx, (t - T7.HOOK0) / (T7.HOOK1 - T7.HOOK0), t);
  if (t >= T7.END) return endCard4(ctx, t - T7.END);
  if (t >= T7.ECU0 && t < T7.ECU1) return ecuMessi(ctx, t);
  if (t >= T7.SPLIT0 && t < T7.SPLIT1) return split4(ctx, t);
  fight(ctx, t);
  if (cam === 'hs' && IFMAP[seg.a]) { const [mode, n] = IFMAP[seg.a], fi = (tOut - seg.o0) * 60; if (fi < n) impactFX(ctx, mode, fi / n, t); }
  texts(ctx, t); grain(ctx, t);
}
function impactFX(ctx, mode, u, t) {
  if (mode === 'spark') { const sp = w2s(CAMNOW, bigPt()); $.sparkGrowth(ctx, sp, u); return; }
  if (mode === 'green' || mode === 'sky') { F.impactFrame(ctx, 'bw'); ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = mode === 'green' ? 'rgb(80,230,110)' : 'rgb(110,190,255)'; ctx.fillRect(0, 0, W, H); ctx.restore(); return; }
  F.impactFrame(ctx, mode);
}
function fight(ctx, t) {
  const cam = camAt(t), tb = t;
  const S = new DOMMatrix().translate(W / 2, H / 2).rotate(cam.rot * 180 / Math.PI).translate(-W / 2, -H / 2);
  const Mx = S.translate(AX, AY).scale(cam.z, cam.z).translate(-cam.x, -cam.y);
  CAMNOW = { ...cam, S, M: Mx };
  const FT = { R: fighterR(tb), L: fighterL(tb), M: fighterM(tb), Z: fighterZ(tb) };
  const LS = lightsAt(t, FT);
  const tints = [['255,90,30', track([[19.4, 0], [20.2, 0.6], [26, 0.4], [29, 0.6], [31, 0.3]], t)], ['60,150,255', track([[9.7, 0], [10.0, 0.25], [11, 0], [25.0, 0], [25.6, 0.5], [29, 0.5], [30.5, 0.1]], t)]];
  const ENV = { decals: DECALS, tints, lights: LS, M: Mx, quake: cam.q * 0.9 + (t > 26.2 && t < 29.0 ? 7 : 0) + (t > 19.5 && t < 20.5 ? 5 : 0), fires: track([[0, 0.2], [19.5, 0.25], [20, 0.45], [31.0, 0.6], [32, 0.8]], t), dark: 0, slams: SLAMS }; ENV.blow = blowAt(t);
  skyLayer(ctx, cam, t, S, Mx, ENV, FT.R, FT.M, LS);
  ctx.setTransform(S); ENV.groundOnly = true; drawCity(ctx, cam, t, ENV);
  groundGrade(ctx, Mx, cam, t, FT.R, FT.M);
  ctx.setTransform(Mx);
  const shadow = (x, y, s = 1, a = 1) => { const h = clamp(-(y + 186) / 700, 0, 1); ctx.fillStyle = rg(ctx, x, 12, 0, 120 * s * (1 - h * 0.5), [[0, `rgba(0,0,0,${0.55 * (1 - h) * a})`], [1, 'rgba(0,0,0,0)']]); ctx.save(); ctx.translate(x, 12); ctx.scale(1, 0.16); ctx.translate(-x, -12); ctx.beginPath(); ctx.arc(x, 12, 120 * s * (1 - h * 0.5), 0, TAU); ctx.fill(); ctx.restore(); };
  if (t > T7.BEAM) F.trench(ctx, -200, 330, clamp((t - T7.BEAM) / 0.3, 0, 1), t - T7.BEAM, GOLD, 12);
  if (t > T7.KB) F.trench(ctx, kbRest()[0], WALLX, clamp((t - T7.KB) / 0.3, 0, 1), t - T7.KB, GOLD, 13);
  for (const [t0, x, s, seed, rgb, sp] of FISS) if (t >= t0) F.fissures(ctx, x, t - t0, s, seed, rgb, 3.5, sp || 0.35, 9);
  for (const [t0, x, s, seed] of CRATERS) if (t >= t0) F.crater(ctx, x, t - t0, s, seed);
  if (t < 4.2) $.billsDrift(ctx, t, PART1, -300, 700, 600, 14, 5, 1.2, 1);
  // portals (behind fighters)
  if (t > T7.PORTAL - 0.05 && t < 6.2) { const u = EASE.oo(clamp((t - T7.PORTAL) / 0.3, 0, 1)) * (1 - clamp((t - 5.8) / 0.4, 0, 1)); portal(ctx, [900, -620], 200 * u, t, 1, 1.2); }
  if (t > T7.COMBO0 && t < 14.5) { const u = EASE.oo(clamp((t - T7.COMBO0) / 0.25, 0, 1)) * (1 - clamp((t - 14.2) / 0.3, 0, 1)); portal(ctx, PORTA, 120 * u, t, 1, 1.3); portal(ctx, PORTB, 120 * u, t + 1, 1, 1.3); }
  for (const [p, a0] of [[[-200, -120], 24.5], [[940, -380], 24.75]]) { const ag = t - a0; if (ag > 0 && ag < 0.5) portal(ctx, p, 140 * Math.sin(ag / 0.5 * Math.PI), t, 1, 1.4); }
  // auras
  soft(ctx, Mx, (o) => { for (const [id, rgb] of [['R', '255,150,30'], ['L', SKY], ['M', '70,210,255'], ['Z', META]]) { const a = auraA[id](t); if (a > 0 && visible(id, t)) F.aura(o, FT[id].J, t, a, rgb, 1.15); } for (const l of LS) if (l.I > 0.3) glow(o, l.p[0], l.p[1], l.R * 0.6, l.rgb, Math.min(0.5, l.I * 0.18)); });
  for (const [id, kind, sd] of [['R', 'gold', 1], ['L', 'sky', 3], ['M', 'cyan', 2], ['Z', 'meta', 4]]) { const a = auraA[id](t); if (a > 0.05 && visible(id, t)) F.flameAura(ctx, FT[id].J, t, a * (id === 'M' || id === 'Z' ? 0.8 : 1), kind, sd); }
  for (const [t0, x, s, seed, n, mode, rgb, span, dur] of ROCKS) F.rocks(ctx, x, t - t0, s, seed, n, mode, rgb, span || 500, dur || 2.5);
  if (t > T7.SHIELD && t < T7.WALLHIT) $.cashWall(ctx, WALLX, (t - T7.SHIELD) / 0.15, t, 150, 330);
  if (t > 17.9 && t < 19.4) ballonOrbit(ctx, add(FT.L.J.Sp, [0, -30]), t, clamp((t - 17.95) / 0.2, 0, 1) * clamp((19.4 - t) / 0.3, 0, 1));
  // ghosts / afterimages
  if ((t >= 7.4 && t <= 8.5) || (t >= 20.05 && t <= 21.3)) for (let i = 1; i <= 5; i++) drawGhost(ctx, fighterL(tb - i * 0.045).J, '150,210,255', 0.14 * (1 - i / 6));
  if (t >= 9.85 && t <= 10.55) for (let i = 1; i <= 3; i++) drawGhost(ctx, fighterZ(tb - i * 0.03).J, '80,140,255', 0.12 * (1 - i / 4));
  if (t >= 29.6 && t <= 30.12) for (let i = 1; i <= 4; i++) { drawGhost(ctx, fighterR(tb - i * 0.03).J, '255,150,40', 0.12 * (1 - i / 5)); drawGhost(ctx, fighterL(tb - i * 0.03).J, '150,210,255', 0.12 * (1 - i / 5)); }
  if (t >= 23.3 && t <= 23.55) for (let i = 1; i <= 4; i++) drawGhost(ctx, fighterR(tb - i * 0.035).J, '255,200,80', 0.13 * (1 - i / 5));
  for (const [a, b, who, key, rgb] of TRAILS) if (t >= a && t <= b) F.trail(ctx, trailPts(KEY[who], tb, key, 9), 26, rgb);
  // fighters
  const jit = (t > 26.2 && t < 29.0) ? 2.5 : 0, Js = {}, Sts = {};
  for (const id of ['R', 'L', 'M', 'Z']) { const f = FT[id]; Js[id] = jit ? jitterJ(f.J, t + id.charCodeAt(0), jit) : f.J; const lit = litFor(Js[id], LS);
    let spinX = null; if (id === 'R') { const su = clamp((tb - 19.15) / 0.33, 0, 1); if (su > 0 && su < 1) spinX = Math.cos(EASE.io(su) * TAU); }
    if (id === 'L' && t > 20.5 && t < 21.0) { const su = (t - 20.5) / 0.4; if (su < 1) spinX = Math.cos(EASE.io(su) * TAU); } // roulette spin past Zuck
    Sts[id] = { ...ST(id, t), spinX, vel: f.S.vel, lag: f.S.lag, ss: f.S.ss, smear: smearOf(KEY[id], tb), rim: lit.rim, rimA: lit.rimA, wind: clamp(-f.S.lag[0] * f.S.fc * 0.03, -1, 2.5) + Math.sin(t * 3.1 + id.charCodeAt(0)) * 0.12, hsx: 1 + hitPulse(id, t) * 0.18, mo: mouthT(id, t), _lit: lit };
    if (id === 'Z' && t > 24.5 && t < 24.9) Sts[id].alpha = clamp(1 - (t - 24.5) / 0.08, 0, 1) + clamp((t - 24.8) / 0.06, 0, 1); }
  for (const id of ['R', 'L', 'M', 'Z']) if (visible(id, t)) shadow(FT[id].S.x, FT[id].S.y);
  const dF = id => { if (visible(id, t)) litDraw(ctx, Mx, Sts[id]._lit, bboxJ(Js[id]), c => drawFighter(c, Js[id], Sts[id], t)); };
  // surfboard under Zuck's feet during the entrance; stuck in the ground after landing
  if (t > 4.7 && t < 5.5) { const J = FT.Z.J, p = add(mix(J.fF, J.fB, 0.5), [0, 18]); surfboard(ctx, p, -0.28 + Math.sin(t * 9) * 0.05, 1); }
  if (t >= 5.5 && t < 9.6) { const u = clamp((t - 5.5) / 0.35, 0, 1), p = [lerp(700, 860, u), lerp(-40, -130, Math.sin(u * Math.PI)) - u * 40]; surfboard(ctx, p, lerp(0, -1.35, EASE.o(u)) + u * 0 , 1); }
  const order = (t > 29.5 && t < 30.6) ? ['M', 'Z', 'L', 'R'] : (t > 20.0 && t < 21.4) ? ['M', 'Z', 'R', 'L'] : ['Z', 'M', 'L', 'R'];
  for (const id of order) dF(id);
  if (t > 3.45 && t < 4.6) phone(ctx, FT.M.J, -1); if (t > 6.62 && t < 7.4) phone(ctx, FT.R.J, 1);
  setShade(MOON.shd);
  // ---------- PROPS ----------
  if (t > 3.5 && t < 4.6) hologram(ctx, add(FT.M.J.Hd, [-210, -70]), 0.42, t, clamp((t - 3.5) / 0.15, 0, 1) * clamp((4.6 - t) / 0.1, 0, 1), mouthT('Z', t));
  { const b = messiBall(t); if (b) F.football(ctx, b[0], b[1], 24, t, 1, 12); }
  for (const [th, key] of [[10.0, 'hF'], [10.25, 'hB'], [10.5, 'hF']]) { const ag = t - th + 0.1; if (ag > 0 && ag < 0.45) { const h = fighterZ(th).J[key]; likeFist(ctx, add(h, [-30 - ag * 300, -10 - ag * 60]), 0.9 + ag * 0.8, 1 - clamp((ag - 0.25) / 0.2, 0, 1)); } }
  if (t > T7.GAT0 && t < T7.GAT1 + 0.5) { $.coinStream(ctx, muzzle(t), gatTgt(t), t, T7.GAT0, T7.GAT1, 16, 2, 13); $.coinHits(ctx, add(gatTgt(t), [-60, 60]), t, T7.GAT0, T7.GAT1, 16, 2); }
  if (t > T7.BEAMC && t < 14.35) { const g = EASE.oo(clamp((t - T7.BEAMC) / 0.12, 0, 1)), fd = clamp((14.35 - t) / 0.2, 0, 1), m0 = muzzle(t), w = (40 + 6 * Math.sin(t * 20)) * fd;
    $.toonBeam(ctx, m0, mix(m0, PORTA, g), w, t, '60,220,110', '255,230,90');
    const g2 = EASE.oo(clamp((t - 13.8) / 0.2, 0, 1)); if (g2 > 0) $.toonBeam(ctx, PORTB, mix(PORTB, [-100, -250], g2), w * 1.1, t, '60,220,110', '255,230,90'); }
  if (t > T7.CURL && t < T7.CURLHIT) { const p = curlBall(t), q = curlBall(t - 0.03); skyComet(ctx, p, sub(p, q), 30, t); }
  { const a = t - T7.CURLHIT; if (a >= 0 && a < 0.9) { const p = zChest(); F.impact(ctx, p[0], p[1], a, 1.1, SKY, 31); F.sparks(ctx, p[0], p[1], a, 26, 32, '200,235,255', 900, 800, 1); } }
  if (t > T7.CURLHIT && t < T7.KB) { const p = t < 22.4 ? ricochet(t) : kbRest(); F.football(ctx, p[0], p[1], 24, t, 1, 14); if (t > 22.2) F.flameBall(ctx, p[0], p[1], 24, t, 0, -1, clamp((t - 22.2) / 0.2, 0, 1)); }
  if (t >= T7.KB && t < T7.WALLHIT) { const p = kbBall(t), q = kbBall(t - 0.02); F.fireBall(ctx, p[0], p[1], 34, t, p[0] - q[0], p[1] - q[1]); }
  { const a = t - T7.WALLHIT; if (a >= 0 && a < 2.2) { $.billStorm(ctx, WALLX, -160, a, 60, 5, 1300, 1.5, 2.2); if (a < 0.8) F.impact(ctx, WALLX, -160, a, 1.2, MONEY, 44); } }
  if (t > 11.0 && t < 11.3) { const h = FT.M.J.hF; ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, h[0], h[1] - 20, 60, '255,255,255', 1 - (t - 11.0) / 0.3); ctx.restore(); }
  // beam-o-war
  if (t >= T7.BEAM - 0.1 && t < T7.DET) { const c = clashAt(t), g = EASE.oo(clamp((t - (T7.BEAM - 0.1)) / 0.12, 0, 1)), aR = beamGR(t), aL = beamGL(t), mg = mergeG(t), b = beamB0(t), w = 50 + 6 * Math.sin(t * 18);
    $.toonBeam(ctx, b, mix(b, c, g), w * 1.05, t, '40,130,255', '150,255,190');
    $.toonBeam(ctx, aL, mix(aL, mg, g), w * 0.55, t, '110,190,255', '255,245,200'); $.toonBeam(ctx, aR, mix(aR, mg, g), w * 0.55, t, '255,120,30', '255,220,90');
    if (g >= 1) { $.toonBeam(ctx, mg, c, w, t, '255,150,40', '255,250,220');
      glow(ctx, c[0], c[1], 200, '255,255,255', 0.4); F.fireBall(ctx, c[0] - 36, c[1], 40, t, 1, 0); F.football(ctx, c[0] - 36, c[1], 30, t, 1, 20); likeFist(ctx, add(c, [70, -10]), 0.55, 0.9, -1); $.coin(ctx, c[0] + 60, c[1] + 40, 16, t * 20);
      F.clashWaves(ctx, c[0], c[1], t - T7.BEAM); for (let i = 0; i < 4; i++) F.bolt(ctx, c[0], c[1], c[0] + (hash(i + Math.floor(t * 20)) - 0.5) * 600, c[1] + (hash(i * 5 + Math.floor(t * 20)) - 0.5) * 600, i + Math.floor(t * 30), 4, i % 2 ? '120,190,255' : '255,170,40', '255,255,255');
      F.sparks(ctx, c[0], c[1], (t - T7.BEAM) % 0.5, 30, Math.floor((t - T7.BEAM) * 2) + 90, '255,240,200', 1300, 300, 1.1); } }
  F.bigBoom(ctx, ...clashAt(28.99), t - T7.DET, 1.4, '255,240,220', 91, 0.6);
  // GOAT COMBO ball
  if (t >= T7.DET + 0.1 && t < T7.BIG + 0.01) { const p = goatBall(t), q = goatBall(t - 0.02); if (t < T7.KICK) { F.football(ctx, p[0], p[1], 26, t, 1, 16); if (t > 29.6) F.flameBall(ctx, p[0], p[1], 26, t, 0, -1, clamp((t - 29.6) / 0.3, 0, 1)); }
    else { comet(ctx, p, sub(p, q), 64, t); skyComet(ctx, add(p, [0, 30]), sub(p, q), 30, t); } }
  { const a = t - MKT; if (a >= 0 && a < 0.6) { const p = mKick(); F.impact(ctx, p[0], p[1], a, 0.8, SKY, 61); F.sparks(ctx, p[0], p[1], a, 16, 62, '200,235,255', 800, 600, 0.8); } }
  { const a = t - T7.BIG; if (a >= 0 && a < 1.2) { const p = bigPt(); F.impact(ctx, p[0], p[1], a, 1.9, GOLD, 92); F.sparks(ctx, p[0], p[1], a, 50, 93, '255,220,150', 1500, 700, 1.4); $.billStorm(ctx, p[0], p[1], a, 30, 7, 1100, 1.3, 2); for (let i = 0; i < 5; i++) likeFist(ctx, add(p, [Math.cos(i * 1.3) * a * 900, Math.sin(i * 1.9) * a * 600 - a * 200]), 0.5, clamp(1 - a / 0.9, 0, 1), i % 2 ? 1 : -1); } }
  F.bigBoom(ctx, 1235, -60, t - T7.CRATER, 1.1, '255,230,200', 94, 0.6);
  if (t > 29.5 && t < 30.4) { dF('L'); dF('R'); }
  if (t > 31.0 && t < 34.0) $.billsDrift(ctx, t, 1235, -350, 900, 800, 12, 11, 1.2, clamp((t - 31.2) / 0.5, 0, 1));
  // ---------- HITS ----------
  HITS.forEach(([th, who, key, s, rgb], i) => { const age = t - th; if (age < 0 || age > 1.0) return; const p = KEY[who](th).J[key]; F.impact(ctx, p[0], p[1], age, s, rgb || '255,255,255', i + 1); F.sparks(ctx, p[0], p[1], age, 18, i + 3, rgb || '255,230,200', 900, 600, s); });
  { const a = t - T7.COMBO; if (a >= 0 && a < 1.0) { for (const id of ['R', 'L']) { const p = KEY[id](T7.COMBO).J.Sp; F.impact(ctx, p[0], p[1], a, 1.0, MONEY, id === 'R' ? 51 : 52); } $.billStorm(ctx, -330, -200, a, 30, 8, 900, 1.2, 1.6); } }
  { const a = t - T7.TAKE; if (a >= 0 && a < 0.8) F.impact(ctx, -460, -40, a, 1.2, '255,255,255', 53); }
  for (const [t0, x, s, rgb] of SLAMS) F.shockwave(ctx, x, 0, t - t0, s, rgb, 0.9);
  if (t > T7.SIUU && t < T7.SIUU + 1.2) { const a = t - T7.SIUU; ctx.save(); ctx.translate(-280, -20); ctx.scale(1, 0.3); ctx.strokeStyle = `rgba(255,210,80,${1 - a / 1.2})`; ctx.lineWidth = 40 * (1 - a / 1.2) + 6; ctx.beginPath(); ctx.arc(0, 0, 80 + 2400 * EASE.o(a / 1.2), 0, TAU); ctx.stroke(); ctx.restore(); }
  if (t > T7.MPOW && t < T7.MPOW + 1.0) { const a = t - T7.MPOW; ctx.save(); ctx.translate(0, -20); ctx.scale(1, 0.3); ctx.strokeStyle = `rgba(160,220,255,${1 - a})`; ctx.lineWidth = 30 * (1 - a) + 6; ctx.beginPath(); ctx.arc(0, 0, 80 + 1800 * EASE.o(a), 0, TAU); ctx.stroke(); ctx.restore(); }
  for (const [t0, x, s, seed] of DUSTS) F.dust(ctx, x, 0, t - t0, s, seed);
  F.groundSmoke(ctx, t, GSMOKE, cam);
  // ---------- SCREEN FX ----------
  ctx.setTransform(S);
  if (t > T7.CRATER && t < T7.CRATER + 0.7) fgRocks(ctx, w2s(cam, [1235, -40]), t - T7.CRATER, 17, '255,200,140');
  if (t > 19.5 && t < 21.0) glassRain(ctx, t - 19.5, cam);
  fgRubble(ctx, cam, t);
  for (const [a, b, kk, rgb] of SPEED) if (t >= a && t <= b) F.speedLines(ctx, t, 'radial', kk * (1 - (t - a) / (b - a) * 0.4), rgb);
  for (const [t0, wp, s, rgb, d] of FLARES) { const age = t - t0; if (age < 0 || age > d) continue; const sp = w2s(cam, ptOf(wp, t0)); F.lensFlare(ctx, sp[0], sp[1], s * cam.z, rgb, (1 - age / d)); }
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  for (const [t0, wp, s, d] of RINGS) { const age = t - t0; if (age < 0 || age > d) continue; const sp = w2s(cam, ptOf(wp, t0)); F.distortRing(ctx, sp[0], sp[1], age / d, s * cam.z); }
  if (t > T7.BEAM && t < T7.DET) F.heatWarp(ctx, 400, 1500, 2.5, t);
  F.embers(ctx, t, 50, '255,170,60', track([[2, 0.3], [3, 0.1], [19.4, 0.1], [19.6, 1], [26, 0.6], [29, 1], [31, 0.6]], t), 3);
  F.embers(ctx, t, 40, '120,200,255', track([[17.9, 0], [18.2, 0.8], [19.5, 0.3], [25, 0.3], [25.4, 0.8], [30.4, 0.8], [31, 0.2]], t), 7);
  post(ctx, t, cam, LS);
}
function post(ctx, t, cam, LS) {
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  godRays(ctx, cam, LS, t); bloom(ctx, 0.26); grade(ctx, t);
  { let ca = 0; for (const t0 of IMPACT) { const a = t - t0; if (a >= 0 && a < 0.3) ca = Math.max(ca, 1 - a / 0.3); } if (CAMTAG === 'hs') ca = Math.max(ca, 0.6); if (ca > 0.02) chromAb(ctx, 6 * ca); }
  const inIF = CAMTAG === 'hs' && IFMAP[SEGNOW.a] && (TOUT - SEGNOW.o0) * 60 < IFMAP[SEGNOW.a][1];
  for (const [t0, a, d, rgb] of FLASH) { if (t < t0 || t > t0 + d) continue; const u = (t - t0) / d; ctx.fillStyle = `rgba(${rgb || '255,255,255'},${a * (1 - u) * (1 - u) * (inIF ? 0.2 : 1)})`; ctx.fillRect(0, 0, W, H); }
  if (t < 2.2) { ctx.fillStyle = `rgba(255,255,255,${clamp(1 - (t - 2.0) / 0.2, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
  ctx.fillStyle = rg(ctx, W / 2, H / 2, H * 0.38, H * 0.75, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,12,.5)']]); ctx.fillRect(0, 0, W, H);
  if (t > T7.END - 0.12) { ctx.fillStyle = `rgba(0,0,0,${clamp((t - (T7.END - 0.12)) / 0.12, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
}
function texts(ctx, t) {
  const Y = 360, S = (txt, t0, dur, col, gc, size = 120, y = Y) => F.shout(ctx, null, txt, W / 2, y, t - t0, dur, col, gc, size), Cp = (txt, t0, t1, col) => F.caption(ctx, txt, 1500, t - t0, t1 - t0, col);
  Cp('Round 2.', 2.25, 2.75, '#b8ffc0'); Cp('Mark. I need backup.', 3.5, 4.02, '#9fe8ff'); Cp('Say less.', 4.06, 4.55, '#8fbaff');
  S('ZUCKERBERG JOINS!', 5.45, 1.0, '#e6f0ff', 'rgba(40,120,255,1)', 100); Cp("Let's connect.", 5.75, 6.15, '#8fbaff');
  Cp('Leo. Now.', 6.75, 7.3, '#ffd34a');
  S('MESSI JOINS!', 8.45, 0.95, '#ffffff', 'rgba(110,190,255,1)', 120); Cp('Vamos.', 8.75, 9.05, '#cfeaff');
  S('2 VS 2', 9.08, 0.55, '#ffffff', 'rgba(255,255,255,1)', 150, 960);
  S('LIKE BARRAGE!', 9.7, 1.05, '#e6f0ff', 'rgba(40,120,255,1)', 120);
  S('GOLD-COIN GATLING!', 10.95, 1.0, '#fff4b0', 'rgba(255,200,40,1)', 100);
  S('JIU-JITSU TAKEDOWN!', 12.1, 1.05, '#e6f0ff', 'rgba(40,120,255,1)', 96);
  S('METAVERSE MARKET CRASH!', 13.3, 1.2, '#e6ffd8', 'rgba(70,230,110,1)', 84);
  Cp("You've been blocked.", 15.1, 15.65, '#8fbaff'); Cp('Ka-ching.', 15.9, 16.35, '#b8ffc0');
  S("8 BALLON D'ORS", 18.15, 1.2, '#fff1b8', 'rgba(255,200,60,1)', 104);
  S('CR7 MODE', 19.05, 0.45, '#ffffff', 'rgba(255,80,40,1)', 140); F.shout(ctx, null, 'SIUUU!!!', W / 2, 360, t - 19.45, 0.9, '#fff4c8', 'rgba(255,170,40,1)', 200);
  S('ANKARA MESSI!', 20.05, 1.25, '#ffffff', 'rgba(110,190,255,1)', 120);
  S('KNUCKLEBALL!', 22.45, 0.9, '#fff1b8', 'rgba(255,170,40,1)', 120);
  Cp('Fine. FULL POWER.', 25.0, 25.55, '#9fe8ff');
  S('META-CHART MEGA BEAM', 26.1, 0.95, '#e6f0ff', 'rgba(40,120,255,1)', 84, 330); S('GOAT BEAM', 26.17, 0.88, '#fff1b8', 'rgba(255,140,30,1)', 110, 1440);
  S('GOAT COMBO!', 29.35, 1.0, '#ffffff', 'rgba(255,170,40,1)', 140);
  Cp('...like and subscribe.', 31.7, 32.25, '#8fbaff');
  S('RONALDO & MESSI WIN!', 32.6, 1.5, '#ffffff', 'rgba(255,190,60,1)', 92);
}
function ecuMessi(ctx, t) { // ECU of Messi's eye opening sky-blue, "Not yet."
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  const u = (t - T7.ECU0) / (T7.ECU1 - T7.ECU0), b = Math.max(Math.exp(-Math.max(0, t - 16.5) * 9), t > 16.85 ? Math.exp(-(t - 16.85) * 9) : 0), z = 4.6 * (1 + u * 0.12 + b * 0.02);
  const open = clamp((t - 16.85) / 0.22, 0, 1), crash = t > 17.2 ? 1 + EASE.oo(clamp((t - 17.2) / 0.1, 0, 1)) * 0.5 : 1;
  ctx.save(); ctx.translate(540 - 44 * z * crash, 980); ctx.scale(z * crash, z * crash); anyHead6(ctx, 'L', { expr: open > 0.5 ? 'angry' : 'pain', eyeGlow: open, dmg: 0.6, noBlink: true, wind: 0.2, mo: mouthT('L', t) }, t); ctx.restore();
  ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = rg(ctx, 540, 960, 60, 640, [[0, 'rgba(255,255,255,1)'], [0.4, 'rgba(40,55,80,1)'], [1, 'rgba(0,0,0,1)']]); ctx.fillRect(0, 0, W, H); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, 660); ctx.fillRect(0, 1260, W, H); ctx.restore();
  if (open > 0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 540, 975, 300, SKY, 0.5 * open); ctx.restore(); }
  F.caption(ctx, 'Not yet.', 1500, t - 16.9, 0.45, '#cfeaff'); grain(ctx, t);
}
// four diagonal panels (hook + final-clash split): [id, bg gradient, glow]
const P4 = [['R', ['#ffb020', '#a23a05', '#3a0a02'], '255,90,40'], ['L', ['#bfe6ff', '#3a8fd8', '#0a2a5a'], '130,205,255'], ['M', ['#0a3a4a', '#05202c', '#020a10'], '80,220,255'], ['Z', ['#2a6cff', '#0a2a8a', '#020a30'], '40,130,255']];
function panels4(ctx, t, eyes) {
  const u = EASE.oo(clamp(t / 0.3, 0, 1)), D = 90;
  const quad = i => { const top = i < 2, left = i % 2 === 0, ym = 960 + (left ? D : -D), y0 = top ? -50 : ym, y1 = top ? ym : H + 50, mx = top ? 560 : 520;
    return [[left ? -50 : mx + (top ? 40 : 0), top ? -50 : ym], [left ? mx - (top ? 0 : 40) : W + 50, top ? -50 : ym], [left ? mx - (top ? 40 : 0) : W + 50, top ? ym : H + 50], [left ? -50 : mx + (top ? 0 : 40), top ? ym : H + 50]]; };
  P4.forEach(([id, g, gc], i) => { const q = [[i % 2 ? 540 : 0, i < 2 ? 0 : 960 + (i % 2 ? -D : D)], [i % 2 ? W : 540, i < 2 ? 0 : 960 + (i % 2 ? -D : D)]];
    ctx.save(); ctx.beginPath(); const x0 = i % 2 ? 548 : -10, x1 = i % 2 ? W + 10 : 532, yt0 = i < 2 ? -10 : (i % 2 ? 960 - D + 8 : 960 + D + 8), yb = i < 2 ? (i % 2 ? 960 - D - 8 : 960 + D - 8) : H + 10;
    const sk = 40; ctx.moveTo(x0 + (i % 2 ? sk : 0), yt0); ctx.lineTo(x1 - (i % 2 ? 0 : -0), yt0); ctx.lineTo(x1, yb); ctx.lineTo(x0 - (i % 2 ? -0 : 0), yb); ctx.closePath(); ctx.clip();
    ctx.fillStyle = lg(ctx, 0, yt0, 0, yb, [[0, g[0]], [0.5, g[1]], [1, g[2]]]); ctx.fillRect(x0 - 50, yt0 - 50, x1 - x0 + 100, yb - yt0 + 100);
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (let k = 0; k < 24; k++) { const xx = x0 + hash(k + i * 50) * (x1 - x0), ph = (t * (0.8 + hash(k + 1)) + hash(k + 2)) % 1, yy = yb - ph * (yb - yt0), rr = 30 + hash(k + 3) * 70; glow(ctx, xx, yy, rr, gc, 0.35 * (1 - ph)); } ctx.restore();
    const cx = (x0 + x1) / 2, cy = (yt0 + yb) / 2, fl = i % 2 ? -1 : 1, slide = (1 - u) * (i % 2 ? 500 : -500);
    ctx.translate(cx + slide + (eyes ? -10 * fl : 0), cy + (eyes ? 40 : 150)); const sc = eyes ? 2.6 : 0.92; ctx.scale(sc * fl, sc);
    anyHead6(ctx, id, eyes ? { expr: 'angry', eyeGlow: 0.6 + 0.4 * Math.sin(t * 9), dmg: id === 'M' ? 1 : 0.4, wind: 0.4 } : { expr: id === 'M' || id === 'Z' ? 'grin' : 'smirk', eyeGlow: 0.3, bust: 1, wind: 0.4 + Math.sin(t * 4) * 0.2 }, t + i);
    ctx.restore(); });
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(255,255,255,.95)'; ctx.lineWidth = 10; ctx.beginPath(); ctx.moveTo(-10, 960 + D); ctx.lineTo(W + 10, 960 - D); ctx.stroke(); ctx.beginPath(); ctx.moveTo(540, -10); ctx.lineTo(540, H + 10); ctx.stroke(); glow(ctx, 540, 960, 260, '255,255,255', 0.3); ctx.restore();
}
function hook4(ctx, u, tAbs) { const t = u * 1.4; ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H); panels4(ctx, t, false);
  F.shout(ctx, null, 'RONALDO + MESSI', 540, 640, t - 0.1, 1.4, '#fff', 'rgba(255,170,40,1)', 110);
  F.shout(ctx, null, 'MUSK + ZUCKERBERG', 540, 1290, t - 0.25, 1.25, '#fff', 'rgba(60,160,255,1)', 100);
  const vu = clamp((t - 0.45) / 0.18, 0, 1); if (vu > 0) { ctx.save(); ctx.translate(W / 2, 962); const s = lerp(3, 1, EASE.oo(vu)); ctx.scale(s, s); ctx.rotate(-0.16); ctx.font = '200px MB'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.shadowColor = 'rgba(255,40,40,1)'; ctx.shadowBlur = 50; ctx.lineWidth = 22; ctx.strokeStyle = '#000'; ctx.strokeText('VS', 0, 0); ctx.shadowBlur = 0; ctx.fillStyle = lg(ctx, 0, -100, 0, 100, [[0, '#fff'], [0.5, '#ffd34a'], [1, '#ff3a1a']]); ctx.fillText('VS', 0, 0); ctx.restore(); }
  F.shout(ctx, null, 'WHO WINS?', W / 2, 1560, t - 0.8, 0.7, '#fff', 'rgba(255,255,255,1)', 170);
  if (t < 0.08) { ctx.fillStyle = `rgba(255,255,255,${0.7 * (1 - t / 0.08)})`; ctx.fillRect(0, 0, W, H); }
  if (t > 0.45 && t < 0.55) { ctx.fillStyle = `rgba(255,255,255,${0.5 * (1 - (t - 0.45) / 0.1)})`; ctx.fillRect(0, 0, W, H); }
  grain(ctx, tAbs); }
function split4(ctx, t) { const u = t - T7.SPLIT0; ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H); panels4(ctx, 0.5 + u, true);
  ctx.fillStyle = rg(ctx, W / 2, H / 2, H * 0.3, H * 0.75, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,0,.55)']]); ctx.fillRect(0, 0, W, H);
  F.shout(ctx, null, 'FINAL CLASH', W / 2, 960, u - 0.05, 0.45, '#ffffff', 'rgba(255,255,255,1)', 130); grain(ctx, t); }
function endCard4(ctx, e) {
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = rg(ctx, 540, 700, 50, 900, [[0, 'rgba(70,40,10,1)'], [0.6, 'rgba(15,20,40,1)'], [1, 'rgba(0,0,0,1)']]); ctx.fillRect(0, 0, W, H);
  { const z = 1 + e * 0.01; ctx.setTransform(z, 0, 0, z, W / 2 * (1 - z), 900 * (1 - z)); }
  F.embers(ctx, e + 40, 40, '255,170,60', 0.6, 3); F.embers(ctx, e + 40, 40, '130,205,255', 0.6, 9);
  const u = EASE.oo(clamp((e - 0.15) / 0.45, 0, 1)), b = 1 + 0.02 * Math.sin(e * 2);
  if (u > 0) { ctx.save(); ctx.globalAlpha = u; ctx.translate(lerp(-200, 290, u), 640); ctx.scale(1.5 * b, 1.5 * b); anyHead6(ctx, 'R', { expr: 'grin', eyeGlow: 0.5, bust: 1, wind: 0.3, dmg: 0.4 }, e); ctx.restore(); glow(ctx, 290, 640, 340, GOLD, 0.2 * u);
    ctx.save(); ctx.globalAlpha = u; ctx.translate(lerp(1280, 790, u), 640); ctx.scale(-1.5 * b, 1.5 * b); anyHead6(ctx, 'L', { expr: 'grin', eyeGlow: 0.5, bust: 1, wind: 0.3 }, e); ctx.restore(); glow(ctx, 790, 640, 340, SKY, 0.2 * u); }
  ctx.fillStyle = lg(ctx, 0, 980, 0, 1110, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,0,1)']]); ctx.fillRect(-200, 980, W + 400, 131); ctx.fillStyle = '#000'; ctx.fillRect(-200, 1110, W + 400, 900);
  F.slam(ctx, 'RONALDO & MESSI', W / 2, 1190, e - 0.55, 96, '#ffd34a', 'rgba(255,160,40,1)');
  F.slam(ctx, 'WIN!', W / 2, 1330, e - 0.85, 150, '#ffffff', 'rgba(130,205,255,1)');
  F.slam(ctx, 'SUBSCRIBE', W / 2, 1480, e - 1.5, 84, '#ffffff', 'rgba(255,60,60,1)');
  F.slam(ctx, 'FOR THE NEXT FIGHT', W / 2, 1560, e - 1.75, 46, '#cfe3ff', 'rgba(80,160,255,1)');
  if (e < 0.1) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = `rgba(255,255,255,${1 - e / 0.1})`; ctx.fillRect(0, 0, W, H); }
  if (e > 2.75) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = `rgba(0,0,0,${clamp((e - 2.75) / 0.25, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
  grain(ctx, e + 40);
}
function flashForward(ctx, t) { // cold open: the 2v2 beam clash, inverted starburst at 0.3
  CAMTAG = 'ffw'; fight(ctx, 27.9 + t * 0.3); ctx.setTransform(1, 0, 0, 1, 0, 0);
  if (t > 0.28 && t < 0.38) { F.impactFrame(ctx, 'inv'); $.starburst(ctx, [540, 900], t, '0,0,0', 0.8); }
  if (t < 0.03) { ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H); }
  if (t > 0.5) { ctx.fillStyle = `rgba(255,255,255,${clamp((t - 0.5) / 0.1, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
  F.shout(ctx, null, 'RONALDO + MESSI vs MUSK + ZUCKERBERG', W / 2, 360, t, 0.6, '#ffffff', 'rgba(255,190,60,1)', 64);
  grain(ctx, t);
}
const GRADE = [[0, [120, 140, 200, 0.0]], [2.0, [60, 200, 120, 0.16]], [4.6, [40, 110, 255, 0.2]], [6.2, [255, 160, 80, 0.16]], [7.4, [90, 170, 255, 0.18]], [9.6, [40, 110, 255, 0.2]], [10.8, [60, 200, 140, 0.2]], [12.0, [40, 110, 255, 0.2]], [13.2, [60, 220, 120, 0.22]], [14.6, [120, 130, 160, 0.2]],
  [17.4, [110, 190, 255, 0.24]], [18.8, [255, 90, 40, 0.26]], [20.0, [110, 190, 255, 0.2]], [22.0, [255, 160, 80, 0.2]], [24.85, [40, 130, 255, 0.24]], [26.15, [210, 170, 120, 0.18]], [29.0, [210, 170, 120, 0.18]], [31.0, [140, 140, 170, 0.2]], [32.3, [255, 180, 70, 0.24]]];
const DESAT = [[0, 0], [14.6, 0], [14.7, 0.6], [16.35, 0.6], [16.4, 0], [28.75, 0], [28.8, 0.5], [28.98, 0.5], [29.0, 0]];
const blowAt = t => track([[0, 0.1], [19.4, 0.1], [19.6, 0.6], [29.0, 0.8], [29.1, 1]], t);
export function init() { initBG(); }
export const DBG = { fighterR, fighterL, fighterM, fighterZ, camAt, clashAt, TL };

