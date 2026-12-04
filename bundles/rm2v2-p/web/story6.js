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

// ======================= rm2 v2 TIMELINE (story seconds; hitstops/slow-mo/replays live in remap6.js) =======================
// Surprise structure: hook = RONALDO vs ELON MUSK only. 1v1 -> Musk calls Zuck -> Ronaldo calls Messi -> 2 VS 2.
export const TL = { HOOK1: 1.8, P1: 2.7, P2: 2.98, KICK1: 3.4, TAG0: 4.42, TAGHIT: 4.6, BREAK: 5.5, BALL0: 5.6, KB: 6.38, SHIELD: 6.1, WALLHIT: 6.7, MHIT: 6.74,
  CALL1: 7.4, CALL1E: 8.4, PORTAL: 8.4, DIVE: 9.35, LIKE: [11.15, 11.4, 11.65], CALL2: 12.1, CALL2E: 13.0, COMET0: 13.05, COMET: 13.55, MLAND: 13.95, VS2: 14.45,
  JJ: 15.8, ZGONE: 16.45, PASS1: 16.95, PASS2: 17.2, VOLLEY: 17.52, VHIT: 17.8, BLIZ0: 18.45, BLIZ1: 19.55, ZBACK: 18.95, BEAMC: 19.62, CRASH: 20.0, LOW0: 20.5,
  ECU0: 21.9, ECU1: 22.8, MPOW: 23.25, SIUU: 24.3, SHOT: 25.2, PIN: 25.4, POUT: 25.5, RHIT: 25.7, LHIT: 25.95, RISE: 26.4, SPLIT0: 27.2, SPLIT1: 27.7, BEAM: 27.75, DET: 29.7,
  UHOH: 30.2, CHIP: 30.45, KICK: 31.1, BIG: 31.35, CRATER: 31.9, THUMB: 32.35, WIN: 33.3, END: 36.8 };
const T7 = TL;
const GOLD = '255,170,40', CYAN = '80,220,255', MONEY = '120,255,140', SKY = '130,205,255', META = '40,130,255';
Object.assign(POSES, { float: { lean: 4, hd: -8, hF: [80, 30], hB: [-70, 40], fF: [36, 166], fB: [-40, 146] } });
const runKeys = (t0, t1, x0, x1, fc, n) => { const o = []; for (let i = 0; i <= n; i++) { const u = i / n; o.push(k(t0 + (t1 - t0) * u, i % 2 ? 'runup2' : 'runup', x0 + (x1 - x0) * u, null, fc)); } return o; };
// ======================= RONALDO (G) =======================
const R = prep([
  k(1.8, 'stance', -330, null, 1), k(2.0, 'stance', -330), k(2.12, ['crouch', { lean: 30 }], -345, null, 1, 'o'), k(2.4, 'dash', 20, null, 1, 'i'), k(2.55, 'stance2', 92, null, 1, 'o'),
  k(2.7, 'punch', 105, null, 1, 'oo'), k(2.84, 'stance2', 100, null, 1, 'o'), k(2.98, 'cross', 112, null, 1, 'oo'), k(3.1, 'stance2', 108, null, 1, 'o'), k(3.25, ['stance2', { lean: -6 }], 100), k(3.4, 'kickHi', 118, null, 1, 'oo'), k(3.62, 'stance', 100, null, 1, 'o'),
  k(4.45, 'stance2', 100), k(4.6, 'hurt', 90, null, 1, 'oo'), k(4.68, 'frozen', 88, null, 1, 'o'), k(5.45, 'frozen', 88), k(5.5, 'roar', 95, null, 1, 'oo'), k(5.85, 'stance2', 100, null, 1, 'o'),
  k(6.0, 'fkStance', 60), k(6.15, 'runup', 90), k(6.25, 'runup2', 118), k(6.32, ['plant', { fF: [-100, 140], fB: [40, 186] }], 136, null, 1, 'o'), k(6.38, ['strike', { fF: [150, 156], lean: -8 }], 152, null, 1, 'oo'), k(6.65, 'follow', 162, null, 1, 'o'), k(7.0, 'stance', 165),
  k(9.15, 'block', 168, null, 1, 'o'), k(9.35, 'block', 165), k(9.37, 'hurtAir', 40, -280, 1, 'oo'), k(9.8, 'lieB', -300, -30, 1, 'i'), k(10.3, 'lieB', -300, -30, 1), k(10.5, 'sitUp', -300, -70, 1), k(10.7, 'rise', -300), k(10.9, 'stance2', -300, null, 1, 'o'),
  k(11.1, 'block', -300, null, 1, 'o'), k(11.15, 'hurt', -320, null, 1, 'oo'), k(11.27, 'block', -335, null, 1, 'o'), k(11.4, 'hurt', -360, null, 1, 'oo'), k(11.52, 'block', -375, null, 1, 'o'), k(11.65, 'hurtAir', -480, -200, 1, 'oo'), k(12.0, 'kneel', -560, null, 1, 'i'),
  k(14.0, 'kneel', -560), k(14.2, 'rise', -560), k(14.45, 'stance', -560, null, 1, 'o'), k(16.6, 'stance2', -560),
  ...runKeys(16.65, 17.1, -545, -170, 1, 5), k(17.2, ['strike', { fF: [130, 120], lean: -4 }], -150, null, 1, 'oo'), k(17.45, 'follow', -140, null, 1, 'o'), k(17.8, 'stance2', -135),
  k(18.6, 'block', -135, null, 1, 'o'), k(19.4, ['block', { lean: -10 }], -320), k(19.98, ['block', { lean: -6 }], -330), k(20.0, 'hurtAir', -260, -320, 1, 'oo'), k(20.45, 'lieB', -180, -30, 1, 'i'), k(23.6, 'lieB', -180, -30, 1),
  k(23.75, 'crouch', -180, null, 1, 'o'), k(23.95, ['jump', { hF: [104, -92] }], -180, -420, 1, 'o'), k(24.1, ['jump', { hF: [84, -4], hB: [-10, -30] }], -180, -470, 1, 'l'), k(24.3, 'siu', -180, null, 1, 'i'), k(24.7, ['siu', { lean: -22, hd: -34 }], -180), k(25.0, 'stance', -180),
  k(25.65, 'stance2', -180), k(25.7, 'hurt', -150, null, 1, 'oo'), k(25.9, 'kneel', -110, null, 1, 'i'), k(26.5, 'kneel', -110), k(26.75, 'rise', -110), k(27.0, 'stance', -110, null, 1, 'o'),
  k(27.7, 'twin', -340, null, 1), k(28.5, ['twin', { lean: 8 }], -345), k(28.9, ['twin', { lean: 20, fF: [110, 140], fB: [-110, 150] }], -370), k(29.3, ['twin', { lean: 26, fF: [100, 130], fB: [-120, 140] }], -380),
  k(29.45, ['twin', { lean: 30, fF: [120, 150], fB: [-130, 130] }], -330, null, 1, 'oo'), k(29.7, ['twin', { lean: 18 }], -330), k(29.85, 'stance2', -330, null, 1, 'o'),
  ...runKeys(29.9, 30.45, -320, -20, 1, 4), k(30.55, 'crouch', -40, null, 1, 'o'), k(30.7, 'tuck', -60, -450, 1, 'o'), k(30.98, 'bike', -45, -630, 1, 'c'), k(31.1, 'bike2', -40, -630, 1, 'oo'), k(31.4, 'tuck', -50, -460, 1, 'o'), k(31.8, 'land', -60, null, 1, 'i'), k(32.2, 'stance', -20, null, 1, 'o'),
  k(33.25, 'stance', -70, null, 1), k(33.33, 'crouch', -70, null, 1, 'o'), k(33.42, 'jump', -70, -200, 1, 'o'), k(33.55, 'siu', -70, null, 1, 'i'), k(36.8, ['siu', { lean: -22, hd: -34 }], -70),
]);
// ======================= MESSI (L) =======================
const L = prep([
  k(0, 'tuck', -100, -1400, 1), k(13.6, 'tuck', -100, -1400, 1), k(13.95, 'heroLand', -260, null, 1, 'i'), k(14.35, 'stance', -260, null, 1, 'o'), k(15.5, 'stance2', -255),
  k(15.7, 'stance2', -250), k(15.8, 'duck', -200, null, 1, 'oo'), k(16.1, 'stance2', 120, null, 1, 'o'), k(16.85, 'stance2', 120), k(16.95, 'heelFlick', 125, null, 1, 'oo'), k(17.05, 'stance2', 130, null, 1, 'o'),
  ...runKeys(17.1, 17.4, 135, 230, 1, 2), k(17.45, ['plantCock', { fF: [-120, 90] }], 238, null, 1, 'o'), k(17.52, ['strike', { fF: [150, 156], lean: -8 }], 245, null, 1, 'oo'), k(17.8, 'follow', 252, null, 1, 'o'), k(18.2, 'stance2', 255),
  k(18.6, 'block', 255, null, 1, 'o'), k(19.4, ['block', { lean: -10 }], 70), k(19.98, ['block', { lean: -6 }], 60), k(20.0, 'hurtAir', 110, -300, 1, 'oo'), k(20.45, 'lieB', 150, -30, 1, 'i'), k(22.85, 'lieB', 150, -30, 1),
  k(22.95, 'kneel', 150, null, 1, 'o'), k(23.1, 'rise', 150), k(23.25, ['raise', { hF: [20, -160] }], 150, null, 1, 'oo'), k(24.6, ['raise', { hF: [24, -164] }], 150), k(24.85, 'stance2', 150, null, 1, 'o'),
  k(25.0, 'plant', 160, null, 1, 'o'), k(25.1, ['plantCock', { fF: [-120, 90] }], 165, null, 1), k(25.2, ['strike', { fF: [150, 156], lean: -8 }], 170, null, 1, 'oo'), k(25.45, 'follow', 175, null, 1, 'o'), k(25.8, 'stance2', 178),
  k(25.95, 'hurt', 210, null, 1, 'oo'), k(26.2, 'kneel', 240, null, 1, 'i'), k(26.6, 'kneel', 240), k(26.85, 'rise', 240), k(27.05, 'stance', 240, null, 1, 'o'),
  k(27.7, 'twin', -110, null, 1), k(28.5, ['twin', { lean: 8 }], -115), k(28.9, ['twin', { lean: 20, fF: [110, 140], fB: [-110, 150] }], -130), k(29.3, ['twin', { lean: 26, fF: [100, 130], fB: [-120, 140] }], -140),
  k(29.45, ['twin', { lean: 30, fF: [120, 150], fB: [-130, 130] }], -100, null, 1, 'oo'), k(29.7, ['twin', { lean: 18 }], -100), k(29.82, 'stance', -100, null, 1, 'o'),
  ...runKeys(29.88, 30.35, -90, 140, 1, 4), k(30.45, 'juggle', 150, null, 1, 'oo'), k(30.55, 'crouch', 170, null, 1, 'o'), k(30.68, 'jump', 170, -250, 1, 'o'), k(30.85, 'airKick', 200, -285, 1, 'oo'), k(31.05, 'tuck', 225, -225, 1, 'o'), k(31.45, 'land', 300, null, 1, 'i'), k(32.0, 'stance', 300, null, 1, 'o'),
  k(33.0, 'stance', 230, null, -1), k(33.25, 'stance', 230, null, -1), k(33.42, ['raise', { hF: [20, -160] }], 230, null, -1, 'oo'), k(36.8, ['raise', { hF: [24, -164] }], 230, null, -1),
]);
// ======================= MUSK (E) =======================
const M = prep([
  k(1.8, 'smug', 330, null, -1), k(2.6, 'smug', 330), k(2.7, 'hurt', 350, null, -1, 'oo'), k(2.85, 'stance2', 358, null, -1, 'o'), k(2.98, 'hurt', 378, null, -1, 'oo'), k(3.12, 'stance2', 384, null, -1, 'o'), k(3.38, 'stance2', 388),
  k(3.4, 'hurtAir', 520, -240, -1, 'oo'), k(3.72, 'skid', 640, null, -1, 'i'), k(4.0, 'stance', 650, null, -1, 'o'), k(4.1, 'smug', 650), k(4.2, 'snap', 650, null, -1, 'oo'), k(4.3, 'stance2', 650, null, -1, 'o'), k(4.42, 'throw', 640, null, -1, 'oo'),
  k(4.75, 'stance', 645, null, -1, 'o'), k(4.95, 'shrug', 650, null, -1), k(5.45, 'shrug', 650), k(5.6, 'stance2', 650, null, -1, 'o'), k(6.0, 'stance2', 650),
  k(6.1, ['palm', { lean: 6 }], 650, null, -1, 'oo'), k(6.7, 'palm', 650), k(6.74, 'hurt', 690, null, -1, 'oo'), k(6.95, 'hurtAir', 820, -260, -1, 'o'), k(7.3, 'kneel', 900, null, -1, 'i'),
  k(9.6, 'kneel', 900), k(9.85, 'rise', 890), k(10.1, 'stance', 860, null, -1, 'o'), ...walk(10.1, 10.6, 860, 740, -1, 0.25, 'smug'), k(17.78, 'smug', 740),
  k(17.8, 'hurt', 780, null, -1, 'oo'), k(18.05, 'skid', 840, null, -1, 'o'), k(18.3, 'stance2', 840, null, -1, 'o'),
  k(18.4, ['raise', { hF: [40, -150], hB: [60, -120] }], 840, null, -1, 'oo'), k(19.35, ['raise', { hF: [44, -154], hB: [64, -124] }], 840), k(19.5, 'aim', 840, null, -1, 'o'), k(20.2, ['aim', { lean: 4 }], 840), k(20.5, 'smug', 840, null, -1, 'o'), k(26.2, 'smug', 840),
  k(26.4, 'crouch', 840, null, -1, 'o'), k(26.7, 'float', 860, -300, -1, 'o'), k(27.2, ['raise', { hF: [40, -150] }], 880, -400, -1),
  k(27.7, 'aim', 880, -400, -1), k(28.9, ['aim', { lean: -12 }], 880, -405), k(29.3, ['aim', { lean: -14 }], 885, -410), k(29.45, ['aim', { lean: 4, hd: 10 }], 895, -400, -1, 'oo'), k(29.68, 'aim', 890, -400),
  k(29.72, 'hurtAir', 920, -450, -1, 'oo'), k(30.05, 'land', 810, null, -1, 'i'), k(30.3, 'stance2', 810, null, -1, 'o'), k(31.33, ['stance2', { lean: -4 }], 810),
  k(31.35, 'hurt', 820, null, -1, 'oo'), k(31.6, 'hurtAir', 860, -300, -1, 'o'), k(31.9, 'lieB', 940, -30, -1, 'i'), k(32.15, 'sitUp', 940, -70, -1, 'o'), k(32.35, ['sitUp', { hF: [40, -125], hd: 14 }], 940, -70, -1, 'oo'), k(36.8, ['sitUp', { hF: [44, -128], hd: 14 }], 940, -70, -1),
]);
// ======================= ZUCKERBERG (Z) =======================
const Z = prep([
  k(0, ['punch', { lean: 50, hd: -10 }], 620, -1250, -1), k(8.55, ['punch', { lean: 50, hd: -10 }], 620, -1250, -1), k(9.15, ['punch', { lean: 45 }], 360, -520, -1, 'i'), k(9.35, ['punch', { lean: 40 }], 320, -300, -1, 'oo'),
  k(9.6, 'heroLand', 360, null, -1, 'i'), k(10.0, 'stance', 360, null, -1, 'o'), k(10.3, 'smug', 360, null, -1), k(10.8, 'smug', 360),
  k(10.9, 'crouch', 350, null, -1, 'o'), k(11.05, 'dashF', -60, null, -1, 'oo'), k(11.15, 'punch', -95, null, -1, 'oo'), k(11.27, 'stance2', -110, null, -1, 'o'), k(11.4, 'cross', -135, null, -1, 'oo'), k(11.52, 'stance2', -150, null, -1, 'o'),
  k(11.65, 'upper', -170, null, -1, 'oo'), k(11.95, 'stance', -120, null, -1, 'o'), k(12.1, 'smug', -100, null, -1), k(13.5, 'smug', -90),
  k(13.55, 'hurt', -70, null, -1, 'oo'), k(13.75, 'hurtAir', 120, -250, -1, 'o'), k(14.05, 'kneel', 300, null, -1, 'i'), k(14.4, 'rise', 310), k(14.6, 'stance', 320, null, -1, 'o'), k(15.45, 'stance2', 320),
  k(15.55, 'crouch', 310, null, -1, 'o'), k(15.8, ['dash', { hF: [120, 40], hB: [110, 60] }], -60, null, -1, 'oo'), k(15.95, ['dash', { hF: [110, 70] }], -180, null, -1), k(16.1, ['crouch', { lean: 50 }], -300, null, -1, 'oo'), k(16.3, 'kneel', -330, null, -1, 'i'),
  k(18.8, 'stance', 540, null, -1), k(18.95, 'land', 540, null, -1, 'o'), k(19.2, 'smug', 540, null, -1, 'o'), k(19.4, 'smug', 540), k(19.5, ['raise', { hF: [40, -150] }], 540, null, -1, 'oo'), k(20.3, ['raise', { hF: [40, -150] }], 540), k(20.6, 'smug', 540, null, -1, 'o'), k(25.0, 'smug', 540),
  k(25.12, ['palm', { lean: 6 }], 540, null, -1, 'oo'), k(25.6, 'palm', 540), k(25.8, 'smug', 540, null, -1, 'o'), k(26.3, 'smug', 540),
  k(26.4, 'crouch', 540, null, -1, 'o'), k(26.7, 'float', 560, -320, -1, 'o'), k(27.2, ['raise', { hF: [40, -150] }], 580, -430, -1),
  k(27.7, 'twin', 580, -430, -1), k(28.9, ['twin', { lean: -12 }], 580, -435), k(29.3, ['twin', { lean: -14 }], 585, -440), k(29.45, ['twin', { lean: 4, hd: 10 }], 595, -430, -1, 'oo'), k(29.68, 'twin', 590, -430),
  k(29.72, 'hurtAir', 620, -480, -1, 'oo'), k(30.05, 'land', 540, null, -1, 'i'), k(30.3, 'stance2', 540, null, -1, 'o'), k(31.33, ['stance2', { lean: -4 }], 540),
  k(31.35, 'hurt', 560, null, -1, 'oo'), k(31.62, 'hurtAir', 900, -320, -1, 'o'), k(31.92, 'lieB', 1220, -30, -1, 'i'), k(32.15, 'sitUp', 1220, -70, -1, 'o'), k(32.42, ['sitUp', { hF: [40, -125], hd: 18 }], 1220, -70, -1, 'oo'), k(36.8, ['sitUp', { hF: [44, -128], hd: 18 }], 1220, -70, -1),
]);
// ======================= STATE TRACKS =======================
const EX = {
  R: [[0, 'smirk'], [2.1, 'angry'], [2.7, 'shout'], [3.5, 'smirk'], [4.6, 'shock'], [5.45, 'yell'], [5.9, 'angry'], [6.3, 'shout'], [6.9, 'smirk'], [9.1, 'shock'], [9.37, 'pain'], [10.6, 'angry'], [11.15, 'pain'], [14.2, 'smirk'], [16.8, 'serious'], [17.2, 'shout'], [17.5, 'smirk'], [18.6, 'pain'],
    [23.75, 'angry'], [23.95, 'shout'], [24.7, 'smirk'], [25.7, 'pain'], [26.8, 'angry'], [27.7, 'yell'], [28.8, 'pain'], [29.4, 'yell'], [30.5, 'yell'], [31.8, 'grin'], [33.4, 'shout']],
  L: [[0, 'serious'], [13.9, 'serious'], [14.4, 'smirk'], [15.75, 'serious'], [16.1, 'smirk'], [17.45, 'shout'], [17.8, 'smirk'], [18.6, 'pain'], [22.95, 'angry'], [23.25, 'shout'], [24.6, 'serious'], [25.15, 'shout'], [25.4, 'smirk'], [25.7, 'shock'], [25.95, 'pain'],
    [26.8, 'angry'], [27.7, 'yell'], [28.8, 'pain'], [29.4, 'yell'], [30.4, 'shout'], [31.45, 'grin'], [33.4, 'grin']],
  M: [[0, 'smirk'], [2.7, 'pain'], [3.6, 'angry'], [4.1, 'grin'], [4.42, 'shout'], [4.75, 'smirk'], [5.5, 'shock'], [6.1, 'angry'], [6.72, 'pain'], [9.85, 'angry'], [10.4, 'grin'], [17.8, 'pain'], [18.3, 'angry'], [18.4, 'shout'], [19.3, 'grin'], [20.5, 'smirk'],
    [21.4, 'talk'], [21.8, 'grin'], [25.6, 'grin'], [26.5, 'talk'], [27.1, 'angry'], [27.7, 'yell'], [28.8, 'grin'], [29.45, 'shock'], [29.7, 'pain'], [30.15, 'shock'], [31.35, 'pain'], [32.3, 'smirk']],
  Z: [[0, 'angry'], [8.55, 'shout'], [9.6, 'smirk'], [10.9, 'angry'], [11.1, 'shout'], [11.95, 'smirk'], [13.55, 'pain'], [14.6, 'angry'], [15.55, 'shout'], [15.95, 'shock'], [16.1, 'pain'], [18.6, 'smirk'], [19.5, 'grin'], [20.6, 'smirk'], [20.75, 'talk'], [21.35, 'smirk'],
    [25.1, 'grin'], [25.8, 'talk'], [26.3, 'smirk'], [27.7, 'yell'], [28.8, 'grin'], [29.45, 'shock'], [29.7, 'pain'], [30.15, 'shock'], [31.35, 'pain'], [32.38, 'smirk']],
};
const GLW = { R: [[0, 0], [5.45, 0], [5.5, 0.7], [6.9, 0.3], [23.9, 0.3], [24.3, 1], [31.8, 1], [32.3, 0.4]], L: [[0, 0], [22.9, 0], [23.0, 0.8], [23.25, 1], [31.8, 1], [32.3, 0.4]],
  M: [[0, 0], [18.3, 0], [18.4, 0.6], [19.6, 0.2], [26.4, 0.2], [26.7, 1], [29.7, 1], [29.75, 0]], Z: [[0, 0.6], [9.7, 0.2], [26.4, 0.2], [26.7, 1], [29.7, 1], [29.75, 0]] };
const DMG = { R: [[0, 0.2], [9.3, 0.2], [9.4, 0.5], [11.6, 0.5], [11.7, 0.7]], L: [[0, 0], [19.9, 0], [20.0, 0.5]], M: [[0, 0.3], [2.7, 0.3], [2.75, 0.45], [6.7, 0.45], [6.75, 0.8], [17.8, 0.8], [17.85, 0.9], [31.3, 0.9], [31.4, 1]], Z: [[0, 0], [13.5, 0], [13.6, 0.4], [31.3, 0.4], [31.4, 1]] };
const HANDS = { M: [[0, 'fist'], [4.1, 'palm'], [4.75, 'fist'], [4.9, 'palm'], [5.5, 'fist'], [6.05, 'palm'], [6.75, 'fist'], [18.35, 'palm'], [19.45, 'fist'], [26.6, 'palm'], [27.6, 'fist'], [32.3, 'thumb']],
  Z: [[0, 'fist'], [19.45, 'palm'], [20.4, 'fist'], [25.05, 'palm'], [25.7, 'fist'], [26.6, 'palm'], [27.6, 'fist'], [32.35, 'thumb']], R: [[0, 'fist'], [27.6, 'palm'], [29.8, 'fist']], L: [[0, 'fist'], [27.6, 'palm'], [29.8, 'fist']] };
const TALK = [['M', 4.8, 5.3], ['Z', 20.8, 21.35], ['M', 21.45, 21.8], ['Z', 25.8, 26.3], ['M', 26.5, 27.1], ['M', 30.22, 30.45], ['Z', 32.45, 33.0], ['L', 16.1, 16.45]];
const mouthT = (id, t) => { for (const [w, a, b] of TALK) if (w === id && t >= a && t <= b) return 0.45 + 0.45 * Math.sin((t - a) * 23) * Math.sin((t - a) * 9 + 1); return 0; };
const auraA = { R: t => track([[0, 0], [5.45, 0], [5.55, 1.1], [6.2, 0.45], [7.0, 0.25], [9.3, 0.25], [9.4, 0], [23.9, 0], [24.35, 1.2], [24.9, 0.8], [27.7, 0.9], [29.7, 1.2], [31.8, 0.9], [33.3, 0.55]], t),
  L: t => track([[0, 0], [13.6, 0.7], [14.4, 0.2], [15.0, 0], [23.0, 0], [23.25, 1.2], [24.6, 0.8], [27.7, 0.9], [29.7, 1.2], [31.8, 0.9], [33.3, 0.55]], t),
  M: t => track([[0, 0], [18.3, 0], [18.45, 0.8], [19.6, 0.3], [20.4, 0], [26.4, 0], [26.7, 1.3], [29.7, 1.4], [29.75, 0]], t),
  Z: t => track([[0, 0.9], [9.7, 0.4], [10.5, 0], [10.9, 0.5], [11.8, 0], [26.4, 0], [26.7, 1.3], [29.7, 1.4], [29.75, 0]], t) };
const raAt = t => Math.max(auraA.R(t), auraA.L(t)), maAt = t => Math.max(auraA.M(t), auraA.Z(t));
const pantAmt = t => track([[0, 0], [20.5, 0], [20.8, 1.2], [21.9, 1.2], [22.1, 0], [31.8, 0], [32.1, 0.8], [33.2, 0.2]], t);
const LSC = 0.94; // Messi drawn a little shorter than Ronaldo
const FIG = { R: { K: R, seed: 1, who: 'G', ov: null, sc: 1 }, L: { K: L, seed: 3, who: 'L', ov: null, sc: LSC }, M: { K: M, seed: 2, who: 'E', ov: null, sc: 1 }, Z: { K: Z, seed: 4, who: 'Z', ov: null, sc: 1 } };
const fighter = (id, t) => memo(id, t, () => { const f = FIG[id], S = motion(f.K, t, f.seed, f.ov, id === 'R' || id === 'L' ? pantAmt(t) : 0); if (f.sc !== 1) S.y *= f.sc; return { S, J: solve(S, f.sc) }; });
const fighterR = t => fighter('R', t), fighterL = t => fighter('L', t), fighterM = t => fighter('M', t), fighterZ = t => fighter('Z', t);
const KEY = { R: fighterR, L: fighterL, M: fighterM, Z: fighterZ };
const visible = (id, t) => id === 'L' ? t >= 13.6 : id === 'Z' ? t >= 8.55 && !(t > T7.ZGONE && t < T7.ZBACK) : true;
const ST = (id, t) => ({ who: FIG[id].who, ...exprB(EX[id], t), eyeGlow: track(GLW[id], t), dmg: track(DMG[id], t), hand: step(HANDS[id], t, 'fist'), sweat: (id === 'R' || id === 'L') && t > 20.5 && t < 21.9,
  num7: id === 'R' ? clamp((auraA.R(t) - 0.4) * 1.5, 0, 1) : 0, xglow: id === 'M' || id === 'Z' ? track(GLW[id], t) : 0,
  cannon: id === 'M' && t > 19.48 && t < 20.4, cannonFn: (c, hn, el) => $.armCannon(c, hn, el, 1.0, t, t > T7.BEAMC && t < 20.3 ? 1 : 0, 0) });

// ======================= CAMERA =======================
const CAM = [
  C(1.8, -330, -330, 1.3, 's'), C(2.38, -20, -330, 1.25), C(2.42, 210, -300, 1.0, 's'), C(3.38, 250, -300, 1.05),
  C(3.42, 480, -300, 1.0, 's'), C(3.97, 600, -300, 1.05),
  C(4.0, 645, -360, 1.45, 's'), C(4.33, 648, -360, 1.62),
  C(4.35, 430, -330, 1.2, 's'), C(4.6, 180, -330, 1.25),
  C(4.62, 100, -320, 1.5, 's'), C(5.45, 100, -330, 1.68),
  C(5.5, 250, -320, 1.0, 's'), C(5.95, 300, -300, 1.0),
  C(6.0, 110, -280, 1.32, 's'), C(6.37, 140, -280, 1.45),
  C(6.4, 480, -300, 1.0, 's'), C(7.35, 700, -300, 1.0),
  C(8.4, 380, -700, 1.0, 's'), C(9.3, 250, -380, 1.0),
  C(9.36, 60, -300, 1.0, 's'), C(10.02, 0, -300, 1.0),
  C(10.05, 560, -360, 1.3, 's'), C(10.85, 560, -380, 1.4),
  C(10.9, -100, -320, 1.0, 's'), C(12.05, -300, -320, 1.05),
  C(13.0, -400, -600, 1.0, 's'), C(13.57, -100, -330, 1.0),
  C(13.6, -380, -420, 1.0, 's'), C(14.4, -410, -330, 1.05),
  C(14.45, -410, -330, 1.2, 's'), C(14.88, -380, -330, 1.26), C(14.9, 530, -330, 1.2, 's'), C(15.38, 560, -330, 1.26),
  C(15.4, -20, -320, 1.0, 's'), C(16.4, -60, -320, 1.0),
  C(16.45, -150, -300, 1.0, 's'), C(17.5, 100, -300, 1.0),
  C(17.55, 640, -330, 1.3, 's'), C(18.2, 700, -330, 1.38),
  C(18.25, 800, -360, 1.42, 's'), C(18.6, 805, -370, 1.56),
  C(18.62, -130, -330, 1.0, 's'), C(19.45, -150, -330, 1.05),
  C(19.5, 720, -330, 1.16, 's'), C(19.78, 730, -330, 1.25), C(19.8, -200, -330, 0.95, 's'), C(20.45, -150, -330, 1.0),
  C(20.5, -20, -140, 1.3, 's'), C(21.85, -20, -170, 1.42),
  C(22.8, 150, -250, 1.35, 's'), C(23.6, 150, -360, 1.25),
  C(23.65, -180, -460, 1.0, 's'), C(24.3, -180, -380, 1.0), C(24.85, -120, -380, 1.05),
  C(24.9, 300, -300, 1.0, 's'), C(25.45, 320, -300, 1.0),
  C(25.47, -300, -300, 1.0, 's'), C(26.35, -60, -300, 1.0),
  C(26.4, 700, -500, 1.0, 's'), C(27.15, 720, -560, 1.05),
  C(27.7, 270, -420, 0.72, 's'), C(28.4, 270, -420, 0.74),
  C(28.45, -225, -340, 1.38, 's'), C(28.95, -230, -340, 1.55),
  C(29.0, 735, -600, 1.36, 's'), C(29.3, 735, -600, 1.5),
  C(29.32, 270, -440, 0.72, 's'), C(29.7, 270, -440, 0.72),
  C(29.72, 150, -360, 0.95, 's'), C(30.18, 250, -360, 1.0),
  C(30.2, 660, -400, 1.3, 's'), C(30.45, 660, -400, 1.42),
  C(30.47, 250, -420, 0.95, 's'), C(31.35, 300, -420, 1.0),
  C(31.36, 800, -350, 0.9, 's'), C(31.95, 1000, -300, 0.95),
  C(32.0, 1080, -210, 1.2, 's'), C(33.25, 1080, -220, 1.26),
  C(33.3, 75, -250, 1.2, 's'), C(36.8, 75, -270, 1.26),
];
const WHIPS = [[14.9, 1], [4.35, -1], [6.4, 1], [17.55, 1], [25.47, -1], [29.72, -1], [13.6, -1]]; // [cut t, direction]: whip pan hides the cut
const whipOff = t => { let o = 0, v = 0; for (const [c, d] of WHIPS) { const a = t - c; if (a > -0.1 && a < 0) { const u = (a + 0.1) / 0.1; o += d * u * u * u; v = Math.max(v, u * u); } else if (a >= 0 && a < 0.12) { const u = a / 0.12; o -= d * Math.pow(1 - u, 3); v = Math.max(v, (1 - u) * (1 - u)); } } return [o, v]; };
const SHAKE = [[2.7, 14, 0.25], [2.98, 14, 0.25], [3.4, 26, 0.4], [4.6, 18, 0.3], [5.5, 50, 0.8], [6.7, 40, 0.6], [9.35, 80, 1.2], [11.15, 10, 0.15], [11.4, 10, 0.15], [11.65, 18, 0.3], [13.55, 35, 0.5], [13.95, 30, 0.5],
  [17.8, 30, 0.5], [18.45, 8, 1.1], [20.0, 60, 1.0], [23.25, 30, 0.6], [24.3, 80, 1.1], [25.7, 30, 0.5], [27.75, 25, 0.5], [27.8, 7, 1.9], [29.45, 22, 0.3], [29.7, 90, 0.9], [30.85, 14, 0.2], [31.1, 30, 0.3], [31.35, 60, 0.6], [31.9, 70, 1.0], [33.55, 30, 0.6]];
const FLASH = [[5.5, 0.5, 0.25, '255,170,60'], [6.7, 0.4, 0.2, '140,255,160'], [9.35, 0.6, 0.3, '120,170,255'], [13.55, 0.45, 0.2, '170,220,255'], [20.0, 0.55, 0.3, '140,255,160'], [23.25, 0.45, 0.3, '170,220,255'], [24.3, 0.3, 0.2, '255,190,70'],
  [25.7, 0.35, 0.2], [27.75, 0.35, 0.25], [29.7, 0.5, 0.15, '255,250,240'], [31.9, 0.45, 0.25, '200,210,255'], [33.55, 0.3, 0.2, '255,210,90']];
const IMPACT = [2.7, 3.4, 4.6, 5.5, 6.7, 9.35, 13.55, 17.8, 20.0, 24.3, 25.7, 27.75, 29.7, 31.35, 31.9];
const IFMAP = { 5.5: ['bw', 5], 6.7: ['green', 5], 9.35: ['inv', 8], 13.55: ['sky', 5], 20.0: ['green', 6], 24.3: ['bw', 6], 25.7: ['inv', 4], 31.35: ['spark', 12] };
const HSAMP = { 2.7: 12, 2.98: 12, 3.4: 18, 4.6: 12, 5.5: 24, 6.7: 24, 9.35: 36, 11.15: 8, 11.4: 8, 11.65: 12, 13.55: 20, 17.8: 20, 20.0: 30, 24.3: 30, 25.7: 18, 29.7: 26, 30.85: 10, 31.35: 36, 31.9: 30 };
const DECALS = [{ t: 5.5, x: 95, s: 0.9, seed: 1 }, { t: 9.35, x: 100, s: 1.4, seed: 2 }, { t: 24.3, x: -180, s: 1.5, seed: 3 }, { t: 31.9, x: 1080, s: 1.9, seed: 4 }];
const FISS = [[5.5, 95, 1.0, 1, GOLD, 0.5], [9.4, 100, 1.5, 2, META, 0.6], [23.25, 150, 1.2, 3, SKY, 1.0], [24.3, -180, 1.7, 4, GOLD], [27.8, -220, 1.0, 5, GOLD, 1.0], [27.8, 700, 1.0, 6, CYAN, 1.0], [31.9, 1080, 2.0, 7, '255,190,120']];
const ROCKS = [[5.5, 95, 0.8, 2, 12, 'fling', GOLD], [9.4, 100, 1.5, 1, 24, 'fling', META], [23.25, 150, 1.2, 3, 16, 'lift', SKY, 700, 1.6], [24.3, -180, 1.7, 4, 26, 'fling', GOLD], [27.8, 200, 1.4, 5, 22, 'lift', '255,240,200', 1000, 2.0], [31.9, 1080, 1.6, 6, 24, 'fling', '255,200,140']];
const HITS = [[2.7, 'R', 'hF', 0.9, GOLD], [2.98, 'R', 'hB', 0.8, GOLD], [3.4, 'R', 'fF', 1.2, GOLD], [11.15, 'Z', 'hF', 0.8, META], [11.4, 'Z', 'hB', 0.8, META], [11.65, 'Z', 'hF', 1.1, META]];
const SLAMS = [[2.7, 330, 0.35, GOLD], [3.4, 480, 0.5, GOLD], [5.5, 95, 1.3, GOLD], [6.7, 480, 1.1, MONEY], [9.4, 100, 2.8, '120,170,255'], [13.55, -70, 1.0, SKY], [13.95, -260, 1.0, SKY], [17.8, 780, 0.9, SKY], [20.0, -50, 1.7, '120,255,150'],
  [23.25, 150, 2.4, SKY], [24.3, -180, 3.2, '255,200,90'], [25.7, -150, 0.9, SKY], [29.7, 200, 3.2, '255,220,140'], [31.35, 600, 2.6, GOLD], [31.9, 1080, 2.2, '255,255,255'], [33.55, -70, 1.3, GOLD]];
const DUSTS = [[3.72, 640, 0.6, 1], [5.5, 95, 1.0, 2], [7.3, 900, 0.7, 3], [9.4, 100, 1.8, 4], [9.8, -300, 0.8, 5], [12.0, -560, 0.6, 6], [13.95, -260, 1.0, 7], [14.05, 300, 0.7, 8], [16.1, -300, 0.7, 9], [18.05, 840, 0.6, 10],
  [20.45, 0, 1.0, 11], [24.3, -180, 2.0, 12], [30.05, 600, 1.0, 13], [31.9, 1080, 1.4, 14], [31.8, -20, 0.6, 15], [33.55, -100, 0.8, 16]];
const CRATERS = [[9.4, 100, 1.2, 2], [24.3, -180, 1.4, 3], [31.9, 1080, 1.8, 4]];
const TRAILS = [[2.55, 2.72, 'R', 'hF', '255,190,80'], [2.88, 3.0, 'R', 'hB', '255,190,80'], [3.28, 3.42, 'R', 'fF', '255,190,80'], [6.3, 6.4, 'R', 'fF', '255,190,80'], [10.98, 11.16, 'Z', 'hF', '120,170,255'], [11.3, 11.42, 'Z', 'hB', '120,170,255'],
  [11.55, 11.67, 'Z', 'hF', '120,170,255'], [17.1, 17.22, 'R', 'fF', '255,190,80'], [17.42, 17.54, 'L', 'fF', '180,225,255'], [25.12, 25.22, 'L', 'fF', '180,225,255'], [30.95, 31.12, 'R', 'fF', '255,170,60'], [30.72, 30.88, 'L', 'fF', '170,220,255']];
const GSMOKE = [[9.4, 100, 1.0], [20.0, -100, 0.7], [24.3, -180, 1.1], [29.7, 250, 0.7], [31.9, 1080, 0.4]];
const SPEED = [[2.25, 2.55, 0.7, '255,220,170'], [8.6, 9.35, 0.9, '150,190,255'], [11.0, 11.1, 0.8, '150,190,255'], [13.05, 13.55, 0.8, '190,230,255'], [13.6, 13.95, 0.8, '190,230,255'], [17.55, 17.8, 0.8, '190,230,255'],
  [19.6, 20.0, 0.6, '170,255,160'], [23.25, 23.8, 0.6, '190,230,255'], [24.3, 24.7, 1, '255,240,200'], [27.75, 29.45, 0.4, '255,255,255'], [29.9, 31.35, 0.9, '255,255,255']];
const RINGS = [[5.5, [95, -200], 1.2, 0.5], [6.7, [480, -200], 1.1, 0.45], [9.35, [100, -60], 2.4, 0.9], [13.55, 'zc', 1.0, 0.4], [20.0, [-100, -200], 1.4, 0.6], [23.25, [150, -200], 1.8, 0.7], [24.3, [-180, -60], 2.6, 0.9],
  [27.8, 'cl', 1.2, 0.5], [29.7, 'cl', 2.6, 0.8], [31.35, 'big', 1.6, 0.5], [31.9, [1080, -60], 2.0, 0.8]];
const FLARES = [[5.5, [95, -200], 1.0, '255,190,80', 0.5], [9.35, [100, -60], 1.4, '140,190,255', 0.8], [23.25, [150, -200], 1.2, '190,230,255', 0.7], [24.3, [-180, -60], 1.6, '255,200,90', 0.8], [29.7, 'cl', 2.0, '255,240,220', 0.8], [31.35, 'big', 1.6, '255,210,120', 0.8]];
const DUTCH = { 1.8: -0.04, 3.42: 0.05, 4.0: -0.08, 4.62: 0.06, 6.0: -0.07, 8.4: 0.06, 10.05: -0.06, 10.9: 0.04, 13.0: 0.07, 13.6: -0.05, 14.45: -0.07, 15.4: 0.05, 17.55: 0.07, 18.25: -0.08, 18.62: 0.05, 20.5: -0.06, 22.8: -0.06, 23.65: 0.05,
  24.9: 0.04, 25.47: -0.05, 26.4: 0.06, 28.45: 0.06, 29.0: -0.07, 30.2: 0.05, 30.47: -0.04, 32.0: 0.05, 33.3: -0.05 };
const POI = [[8.4, 9.3, -100, -1500, 900, 0], [13.0, 13.55, -1100, -1500, 0, 0], [19.8, 20.45, -780, -500, 250, 0], [27.7, 28.45, -500, -650, 1000, 0], [29.32, 29.7, -500, -650, 1000, 0], [31.36, 31.95, 500, -600, 1400, 0]];
const SPECIAL = [[0, 1.8, 'hook'], [7.4, 8.4, 'call1'], [12.1, 13.0, 'call2'], [21.9, 22.8, 'ecu'], [27.2, 27.7, 'split']];
const CUTS = CAM.filter(c => c[2] === 's').map(c => c[0]);
const BOUNDS = [...CUTS.map(s2o), ...SEG_BOUNDS, ...SPECIAL.map(s => s2o(s[0])), ...SPECIAL.map(s => s2o(s[1]))].sort((a, b) => a - b);
export function subT(tf, o) { let t = Math.max(0, tf + o); for (const b of BOUNDS) { if (tf < b && t >= b) t = b - 1e-4; if (t < b && tf >= b) t = b; } return t; }
const shotOf = t => { let s = 1.8; for (const c of CUTS) if (c <= t + 1e-9) s = c; return s; };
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
  if (CAMTAG === 'low' || CAMTAG === 'pov') { const c = bigPt(), lo = CAMTAG === 'low';
    const z = lo ? 1.7 : 2.8 + (t - 31.2) * 2, rot = lo ? -0.16 : 0.12; const sx = noise1(TOUT * 40) * HSK, sy = noise1(TOUT * 43 + 3) * HSK;
    return { x: (lo ? c[0] - 160 : c[0] - 40) + sx / z, y: (lo ? c[1] + 60 : c[1] - 10) + sy / z, z, q: HSK, rot }; }
  const s0 = shotOf(t), u = (t - s0) / CDT, n = Math.floor(u), f = u - n; const a = camSmooth(s0 + n * CDT), b = shotOf(s0 + (n + 1) * CDT) === s0 ? camSmooth(s0 + (n + 1) * CDT) : a;
  let x = lerp(a.x, b.x, f), y = lerp(a.y, b.y, f), z = Math.exp(lerp(a.lz, b.lz, f));
  let sx = 0, sy = 0; for (const [t0, A, d] of SHAKE) { if (t < t0 || t > t0 + d) continue; const uu = (t - t0) / d, amp = A * (1 - uu) * (1 - uu); sx += noise1(t * 40 + t0) * amp; sy += noise1(t * 43 + t0 * 3) * amp; }
  sx += noise1(TOUT * 47) * HSK; sy += noise1(TOUT * 51 + 7) * HSK * 0.7;
  let push = 0, roll = 0; for (const ti of IMPACT) { const ag = t - ti; if (ag < -0.12 || ag > 1.2) continue; push += ag < 0 ? -0.025 * Math.sin((ag + 0.12) / 0.12 * Math.PI) : 0.09 * Math.exp(-ag * 5) * (1 - Math.exp(-ag * 60)); if (ag > 0) roll += 0.03 * Math.exp(-ag * 4) * Math.sin(ag * 22); }
  for (const ti of [2.98, 11.15, 11.4, 11.65, 30.85, 31.1]) { const ag = t - ti; if (ag > 0 && ag < 0.4) push += 0.04 * Math.exp(-ag * 9); }
  for (const [a0, b0] of [[9.15, 9.35], [17.62, 17.8], [24.12, 24.3], [31.12, 31.35], [6.55, 6.7]]) if (t > a0 && t < b0) push += 0.12 * EASE.i((t - a0) / (b0 - a0)); // slow-mo crash-in
  if (CAMTAG === 'hs') push += 0.05;
  z *= 1 + push; const rot = (DUTCH[s0] || 0) + roll + noise1(t * 0.7 + 3) * 0.006;
  const [wo] = whipOff(t); x += wo * 1500 / z;
  return { x: x + sx / z, y: y + sy / z + noise1(t * 0.9) * 3, z, q: Math.hypot(sx, sy), rot };
}
// ======================= PROPS / PATHS =======================
const footOf = (id, tt, o = [6, -22]) => { const f = KEY[id](tt).J.fF; return [f[0] + o[0] * KEY[id](tt).S.fc, Math.min(-24, f[1] + o[1] + 22)]; };
const arc = (a, b, u, h) => { const p = mix(a, b, u); return [p[0], p[1] - h * Math.sin(u * Math.PI)]; };
const zChest = () => fighterZ(T7.COMET).J.Sp;
// Messi's ball: comet in from the sky -> Zuck -> back to Messi's foot -> dribble -> heel pass -> Ronaldo one-touch -> Messi volley -> Musk
function messiBall(t) {
  if (t < T7.COMET0 || t >= T7.VHIT + 0.6) return null;
  if (t < T7.COMET) return null; // drawn as comet
  const lf = footOf('L', 14.3, [8, -10]);
  if (t < 14.3) return arc(zChest(), lf, (t - T7.COMET) / (14.3 - T7.COMET), 380);
  if (t < 15.7) return footOf('L', Math.min(t, 15.5), [8, -10]);
  if (t < 16.1) { const f = fighterL(t).J; return [f.H[0] + 70 * f.fc, -24 - Math.abs(Math.sin(t * 15)) * 24]; }
  if (t < T7.PASS1) return footOf('L', Math.min(t, 16.85), [8, -10]);
  const r = footOf('R', T7.PASS2, [8, -6]); if (t < T7.PASS2) return arc(footOf('L', T7.PASS1, [-30, -6]), r, (t - T7.PASS1) / (T7.PASS2 - T7.PASS1), 60);
  const v = footOf('L', T7.VOLLEY, [6, -6]); if (t < T7.VOLLEY) return arc(r, v, (t - T7.PASS2) / (T7.VOLLEY - T7.PASS2), 200);
  const m = fighterM(T7.VHIT).J.Sp; if (t < T7.VHIT) return arc(v, m, (t - T7.VOLLEY) / (T7.VHIT - T7.VOLLEY), 120);
  return arc(m, [m[0] - 200, -24], (t - T7.VHIT) / 0.6, 300);
}
const comet0 = [-1100, -1500];
const cometP = t => { const u = EASE.i(clamp((t - T7.COMET0) / (T7.COMET - T7.COMET0), 0, 1)); return mix(comet0, zChest(), u); };
// knuckleball: dropped from the sky to Ronaldo's foot, smashes through Musk's cash shield
const WALLX = 470;
const kbRest = () => footOf('R', T7.KB, [10, -2]);
function dropBall(t) { const u = clamp((t - T7.BALL0) / 0.38, 0, 1), p = kbRest(); return [p[0], lerp(-1200, p[1], u * u)]; }
function kbBall(t) { const a = kbRest(), b = [WALLX, -200], m = fighterM(T7.MHIT).J.Sp;
  if (t < T7.WALLHIT) { const u = clamp((t - T7.KB) / (T7.WALLHIT - T7.KB), 0, 1), p = mix(a, b, u); return [p[0] + 22 * Math.sin(u * 40) * Math.sin(u * Math.PI), p[1] - 160 * Math.sin(u * Math.PI)]; }
  if (t < T7.MHIT) return mix(b, m, (t - T7.WALLHIT) / (T7.MHIT - T7.WALLHIT));
  const u = (t - T7.MHIT) / 0.5; return [m[0] + 700 * u, m[1] - 900 * u]; }
// price tag
const tagFrom = () => fighterM(T7.TAG0).J.hF, tagTo = () => fighterR(T7.TAGHIT + 0.08).J.Sp;
// counter shot: Messi -> Zuck's portal -> out behind the footballers -> Ronaldo -> Messi
const PORTC = [390, -260], PORTD = [-640, -300];
function counterBall(t) { const a = footOf('L', T7.SHOT, [6, -6]);
  if (t < T7.PIN) return arc(a, PORTC, (t - T7.SHOT) / (T7.PIN - T7.SHOT), 60);
  if (t < T7.POUT) return null;
  const r = fighterR(T7.RHIT).J.Sp; if (t < T7.RHIT) return mix(PORTD, r, (t - T7.POUT) / (T7.RHIT - T7.POUT));
  const l = fighterL(T7.LHIT).J.Sp; if (t < T7.LHIT) return arc(r, l, (t - T7.RHIT) / (T7.LHIT - T7.RHIT), 160);
  if (t < T7.LHIT + 0.6) return arc(l, [l[0] + 300, -24], (t - T7.LHIT) / 0.6, 380); return null; }
// GOAT combo
const MKT = 30.85, mKick = () => { const f = fighterL(MKT).J.fF; return [f[0] + 14, f[1] - 6]; };
const kickPt = () => { const f = fighterR(T7.KICK).J.fF; return [f[0] + 10, f[1] - 4]; };
function goatBall(t) { const P = kickPt(), lf = footOf('L', T7.CHIP, [6, -8]);
  if (t < T7.CHIP) { const f = fighterL(t).J; return t < 29.88 ? footOf('L', 29.88, [6, -8]) : [f.H[0] + 70, -24 - Math.abs(Math.sin(t * 15)) * 24]; }
  const Q = mKick(); if (t < MKT) return arc(lf, Q, (t - T7.CHIP) / (MKT - T7.CHIP), 260);
  if (t < T7.KICK) return arc(Q, P, (t - MKT) / (T7.KICK - MKT), 160);
  const u = clamp((t - T7.KICK) / (T7.BIG - T7.KICK), 0, 1); return mix(P, bigPt(), EASE.i(u)); }
const muzzle = t => { const m = fighterM(t).J; return add(m.hF, mul(norm(sub(m.hF, m.eF)), 70)); };
const PORTA = [660, -280], PORTB = [-700, -320];
const beamGR = t => { const J = fighterR(t).J; return add(handMid(J), [22, 0]); }, beamGL = t => { const J = fighterL(t).J; return add(handMid(J), [22, 0]); };
const mergeG = t => add(mix(beamGR(t), beamGL(t), 0.5), [130, -30]);
const beamB0 = t => { const m = fighterM(t).J, z = fighterZ(t).J; return add(mix(add(m.hF, mul(norm(sub(m.hF, m.eF)), 18)), handMid(z), 0.5), [-60, 20]); };
const CLX = [[27.75, 330], [28.3, 300], [28.8, 150], [29.2, 90], [29.35, 100], [29.5, 360], [29.7, 360]];
function clashAt(t) { const x = track(CLX, t), a = mergeG(t), b = beamB0(t), u = clamp((x - a[0]) / (b[0] - a[0]), 0.05, 0.95); return [x, lerp(a[1], b[1], u) + Math.sin(t * 30) * 4]; }
const ptOf = (p, t) => p === 'cl' ? clashAt(Math.min(t, 29.69)) : p === 'big' ? bigPt() : p === 'zc' ? zChest() : p;
// ---------- props ----------
function portal(ctx, p, r, t, a = 1, sy = 1) { if (a <= 0.01 || r < 2) return; ctx.save(); ctx.translate(p[0], p[1]); ctx.scale(1, sy); ctx.globalAlpha = a;
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 0, 0, r * 2.2, META, 0.45); ctx.restore();
  ctx.fillStyle = rg(ctx, 0, 0, 0, r, [[0, 'rgba(10,20,60,.95)'], [0.7, 'rgba(20,60,180,.85)'], [1, 'rgba(60,140,255,0)']]); ctx.beginPath(); ctx.arc(0, 0, r, 0, TAU); ctx.fill();
  ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < 6; i++) { ctx.strokeStyle = `rgba(${i % 2 ? '120,190,255' : '40,120,255'},${0.75 - i * 0.1})`; ctx.lineWidth = (12 - i) * Math.max(1, r / 200); ctx.beginPath(); ctx.arc(0, 0, r * (0.5 + i * 0.09), t * (3 + i) + i, t * (3 + i) + i + 4.2); ctx.stroke(); }
  ctx.lineWidth = 14 * Math.max(1, r / 200); ctx.strokeStyle = 'rgba(160,210,255,.9)'; ctx.beginPath(); ctx.arc(0, 0, r * 0.96, 0, TAU); ctx.stroke(); ctx.restore();
  ctx.save(); ctx.globalAlpha = a; metaLogo(ctx, p[0], p[1], r / 60, 1); ctx.restore(); }
function likeFist(ctx, p, s, a = 1, dir = -1, rot = 0) { if (a <= 0.01) return; ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(rot); ctx.scale(s * dir, s); ctx.globalAlpha = a;
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 0, 0, 120, META, 0.7); ctx.restore();
  const fist = () => { ctx.beginPath(); ctx.roundRect(-40, -18, 70, 58, 18); }, thumb = () => { ctx.beginPath(); ctx.roundRect(-30, -70, 26, 60, 13); };
  for (const f of [thumb, fist]) { f(); ctx.lineWidth = 12; ctx.strokeStyle = INK; ctx.stroke(); }
  for (const f of [thumb, fist]) { f(); ctx.fillStyle = '#1877f2'; ctx.fill(); }
  ctx.fillStyle = '#0f5bc4'; ctx.beginPath(); ctx.roundRect(-40, 18, 70, 22, 12); ctx.fill();
  ctx.strokeStyle = 'rgba(255,255,255,.85)'; ctx.lineWidth = 4; for (const y of [0, 14, 28]) { ctx.beginPath(); ctx.moveTo(-8, y); ctx.lineTo(26, y); ctx.stroke(); }
  ctx.fillStyle = 'rgba(255,255,255,.5)'; ctx.beginPath(); ctx.roundRect(-24, -62, 8, 40, 4); ctx.fill(); ctx.restore(); }
function ballonOrbit(ctx, c, t, a) { if (a <= 0.01) return; for (let i = 0; i < 8; i++) { const an = t * 3 + i * TAU / 8, x = c[0] + Math.cos(an) * 280, y = c[1] + Math.sin(an) * 90, front = Math.sin(an) > 0, r = front ? 34 : 24;
  ctx.save(); ctx.globalAlpha = a; ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, x, y, 70, '255,210,90', 0.7); ctx.restore(); ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.lineWidth = 7; ctx.strokeStyle = INK; ctx.stroke();
    ctx.fillStyle = rg(ctx, x - r * 0.3, y - r * 0.3, 2, r * 1.1, [[0, '#fff6c8'], [0.5, '#f2c33a'], [1, '#a5720e']]); ctx.fill(); ctx.restore(); } }
function skyComet(ctx, p, dir, r, t) { const d = norm(dir), n = [-d[1], d[0]], tail = sub(p, mul(d, 900));
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (const [w, c, a] of [[r * 3, '40,120,255', 0.35], [r * 1.7, '140,210,255', 0.55], [r * 0.7, '255,240,190', 0.85]]) { ctx.fillStyle = lg(ctx, p[0], p[1], tail[0], tail[1], [[0, `rgba(${c},${a})`], [1, `rgba(${c},0)`]]);
    ctx.beginPath(); ctx.moveTo(p[0] + n[0] * w, p[1] + n[1] * w); ctx.lineTo(tail[0], tail[1]); ctx.lineTo(p[0] - n[0] * w, p[1] - n[1] * w); ctx.closePath(); ctx.fill(); } glow(ctx, p[0], p[1], r * 4, SKY, 0.5); ctx.restore(); F.football(ctx, p[0], p[1], r * 0.8, t, 1, 20); }
function priceTag(ctx, p, s, rot, t, a = 1, crack = 0) { if (a <= 0.01) return; ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(rot); ctx.scale(s, s); ctx.globalAlpha *= a;
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 0, 0, 160, '120,255,140', 0.5 + 0.2 * Math.sin(t * 20)); ctx.restore();
  const sh = () => { ctx.beginPath(); ctx.moveTo(-80, -44); ctx.lineTo(56, -44); ctx.lineTo(100, 0); ctx.lineTo(56, 44); ctx.lineTo(-80, 44); ctx.quadraticCurveTo(-92, 44, -92, 32); ctx.lineTo(-92, -32); ctx.quadraticCurveTo(-92, -44, -80, -44); ctx.closePath(); };
  sh(); ctx.lineWidth = 9; ctx.strokeStyle = INK; ctx.lineJoin = 'round'; ctx.stroke(); ctx.fillStyle = lg(ctx, 0, -44, 0, 44, [[0, '#fff6c8'], [1, '#e8c860']]); ctx.fill();
  ctx.save(); sh(); ctx.clip(); ctx.fillStyle = 'rgba(160,110,10,.35)'; ctx.fillRect(-100, 24, 220, 30); ctx.restore();
  ctx.beginPath(); ctx.arc(70, 0, 9, 0, TAU); ctx.fillStyle = INK; ctx.fill();
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.font = '40px MB'; ctx.fillStyle = '#c3122c'; ctx.fillText('SOLD', -14, -12); ctx.font = '30px MB'; ctx.fillStyle = '#0e7a3a'; ctx.fillText('$1.00', -14, 22);
  if (crack > 0) { ctx.strokeStyle = INK; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(-60, -44); ctx.lineTo(-30, -4 * crack); ctx.lineTo(-50, 20); ctx.lineTo(-20, 44); ctx.stroke(); }
  ctx.restore(); }
function goldCrust(ctx, J, t, crack, a) { if (a <= 0.01) return; const c = add(J.Sp, [0, -30]), Rn = rng(31), pts = [];
  for (let i = 0; i < 14; i++) { const an = i / 14 * TAU, rr = 1 + (Rn() - 0.5) * 0.35; pts.push([c[0] + Math.cos(an) * 175 * rr, c[1] + Math.sin(an) * 290 * rr + (Math.sin(an) > 0 ? 40 : 0)]); }
  ctx.save(); ctx.globalAlpha = a; ctx.beginPath(); pts.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath();
  ctx.fillStyle = 'rgba(255,196,60,.38)'; ctx.fill(); ctx.lineWidth = 8; ctx.strokeStyle = INK; ctx.lineJoin = 'round'; ctx.stroke();
  ctx.save(); ctx.clip(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(255,240,170,.55)'; ctx.lineWidth = 4;
  for (let i = 0; i < 14; i += 2) { ctx.beginPath(); ctx.moveTo(c[0], c[1]); ctx.lineTo(pts[i][0], pts[i][1]); ctx.stroke(); }
  const sw = ((t * 1.5) % 1) * 700 - 350; ctx.fillStyle = lg(ctx, c[0] + sw - 60, 0, c[0] + sw + 60, 0, [[0, 'rgba(255,255,255,0)'], [0.5, 'rgba(255,255,220,.45)'], [1, 'rgba(255,255,255,0)']]); ctx.fillRect(c[0] - 400, c[1] - 400, 800, 800); ctx.restore();
  if (crack > 0) { const R2 = rng(55); ctx.strokeStyle = INK; ctx.lineWidth = 5; for (let i = 0; i < 1 + crack * 7; i++) { let p = [c[0] + (R2() - 0.5) * 80, c[1] + (R2() - 0.5) * 120]; ctx.beginPath(); ctx.moveTo(p[0], p[1]); for (let j = 0; j < 4; j++) { p = add(p, [(R2() - 0.5) * 120, (R2() - 0.5) * 160]); ctx.lineTo(p[0], p[1]); } ctx.stroke(); } }
  ctx.font = '46px MB'; ctx.textAlign = 'center'; ctx.fillStyle = 'rgba(255,250,210,.9)'; for (let i = 0; i < 3; i++) { const q = pts[i * 4 + 1]; ctx.fillText('$', lerp(c[0], q[0], 0.6), lerp(c[1], q[1], 0.6)); }
  ctx.restore(); }
function goldShatter(ctx, c, age) { if (age < 0 || age > 0.9) return; const Rn = rng(77); ctx.save(); for (let i = 0; i < 26; i++) { const an = Rn() * TAU, sp = 700 + Rn() * 1300, x = c[0] + Math.cos(an) * sp * age, y = c[1] + Math.sin(an) * sp * age + 900 * age * age, s = 14 + Rn() * 30;
  ctx.save(); ctx.translate(x, y); ctx.rotate(age * 10 * (Rn() - 0.5)); ctx.globalAlpha = 1 - age / 0.9; ctx.beginPath(); ctx.moveTo(0, -s); ctx.lineTo(s * 0.7, s * 0.2); ctx.lineTo(-s * 0.4, s * 0.8); ctx.closePath(); ctx.fillStyle = 'rgba(255,205,70,.9)'; ctx.fill(); ctx.lineWidth = 4; ctx.strokeStyle = INK; ctx.stroke(); ctx.restore(); } ctx.restore(); }
function blizzard(ctx, t, t0, t1) { const a = clamp((t - t0) / 0.15, 0, 1) * clamp((t1 - t) / 0.25, 0, 1); if (a <= 0) return; const e = t - t0;
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 200, -400, 1400, '120,255,140', 0.12 * a); ctx.restore();
  for (let i = 0; i < 150; i++) { const sp = 2000 + hash(i) * 1800, y0 = -1300 + hash(i * 3 + 1) * 1380, s = 1.4 + hash(i * 5 + 2) * 3.2, ph = hash(i * 7 + 3);
    const x = 1500 - ((e + ph * 1.6) * sp) % 3200, y = y0 + Math.sin(e * 6 + i) * 40;
    if (i % 7 === 0) $.coin(ctx, x, y, 16 + hash(i + 9) * 26, e * 20 + i, a); else $.bill(ctx, x, y, s, e * (3 + hash(i + 4) * 5) + i, Math.cos(e * 11 + i), a); } }
function skyCrack(ctx, sp, age, rgb, seed, s = 1) { if (age < 0 || age > 1.6) return; const g = clamp(age / 0.14, 0, 1), a = 1 - clamp((age - 0.9) / 0.7, 0, 1); const Rn = rng(seed), segs = [];
  const grow = (p, dir, len, depth) => { let q = p; const pts = [p]; const n = 7; for (let i = 0; i < n; i++) { dir += (Rn() - 0.5) * 0.9; q = add(q, [Math.cos(dir) * len / n, Math.sin(dir) * len / n]); pts.push(q); if (depth < 2 && Rn() < 0.35) grow(q, dir + (Rn() - 0.5) * 1.6, len * 0.5, depth + 1); } segs.push([pts, depth]); };
  for (let k = 0; k < 5; k++) grow(sp, -Math.PI / 2 + (k - 2) * 0.55 + (Rn() - 0.5) * 0.3, (700 + Rn() * 600) * s, 0);
  ctx.save(); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  const path = (pts) => { const m = Math.max(2, Math.ceil(pts.length * g)); ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < m; i++) ctx.lineTo(pts[i][0], pts[i][1]); };
  for (const [pts, d] of segs) { path(pts); ctx.strokeStyle = `rgba(0,0,10,${0.55 * a})`; ctx.lineWidth = (14 - d * 4) * s; ctx.stroke(); }
  ctx.globalCompositeOperation = 'lighter';
  for (const [pts, d] of segs) { path(pts); ctx.strokeStyle = `rgba(${rgb},${0.45 * a})`; ctx.lineWidth = (26 - d * 7) * s; ctx.stroke(); path(pts); ctx.strokeStyle = `rgba(255,255,255,${0.95 * a})`; ctx.lineWidth = (4.5 - d) * s; ctx.stroke(); }
  ctx.restore(); }
function confetti(ctx, age) { if (age < 0) return; const COL = ['#ffd34a', '#ffe9a0', '#f2b21c', '#ffffff', '#e0182d', '#9fd6f6', '#ffcf3a'];
  ctx.save(); for (let i = 0; i < 280; i++) { const sp = 260 + hash(i * 3) * 360, y = -60 - hash(i * 5 + 1) * 1500 + age * sp, x = hash(i * 7 + 2) * (W + 200) - 100 + Math.sin(age * (2 + hash(i)) + i) * 50; if (y > H + 40 || y < -60) continue;
    const kind = i % 19 === 0 ? 'ball' : i % 9 === 0 ? 'spark' : 'paper';
    if (kind === 'ball') { F.football(ctx, x, y, 22, age * 3 + i, 1, 6); ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, x, y, 50, '255,210,90', 0.35); ctx.restore(); continue; }
    if (kind === 'spark') { const tw = 0.5 + 0.5 * Math.sin(age * 14 + i), r = 10 + 16 * tw; ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = `rgba(255,220,120,${0.9 * tw})`; ctx.beginPath(); for (let q = 0; q < 8; q++) { const an = q * Math.PI / 4, rr = q % 2 ? r * 0.25 : r; ctx.lineTo(x + Math.cos(an) * rr, y + Math.sin(an) * rr); } ctx.closePath(); ctx.fill(); glow(ctx, x, y, r * 2.5, '255,200,80', 0.3 * tw); ctx.restore(); continue; }
    const fl = Math.cos(age * (6 + hash(i + 3) * 8) + i); ctx.save(); ctx.translate(x, y); ctx.rotate(age * 3 + i); ctx.scale(1, Math.max(0.15, Math.abs(fl))); ctx.fillStyle = COL[i % COL.length]; ctx.fillRect(-14, -7, 28, 14); ctx.fillStyle = 'rgba(0,0,0,.25)'; if (fl < 0) ctx.fillRect(-14, -7, 28, 14); ctx.restore(); }
  ctx.restore(); }
function phoneIcon(ctx, skin = '#e0b08a') { ctx.save(); ctx.translate(-34, 30); ctx.rotate(0.25); ctx.beginPath(); ctx.roundRect(-18, -66, 36, 104, 10); ctx.lineWidth = 7; ctx.strokeStyle = INK; ctx.stroke(); ctx.fillStyle = '#20232c'; ctx.fill(); ctx.fillStyle = '#3a3f4c'; ctx.fillRect(-12, -58, 24, 84);
  ctx.beginPath(); ctx.roundRect(-30, 10, 56, 62, 22); ctx.lineWidth = 7; ctx.stroke(); ctx.fillStyle = skin; ctx.fill(); ctx.strokeStyle = 'rgba(0,0,0,.45)'; ctx.lineWidth = 3; for (const y of [26, 40, 54]) { ctx.beginPath(); ctx.moveTo(-26, y); ctx.lineTo(4, y); ctx.stroke(); } ctx.restore(); }
function say(ctx, lines, x, y, size, fill, grgb, age, maxW = 470, rot = -0.04) { if (age < 0) return; const u = EASE.oo(clamp(age / 0.14, 0, 1)); ctx.save(); ctx.font = `${size}px MB`; const mw = Math.max(...lines.map(l => ctx.measureText(l).width)), fit = Math.min(1, maxW / mw);
  ctx.translate(x, y); ctx.rotate(rot); ctx.scale(fit * lerp(1.5, 1, u), fit * lerp(1.5, 1, u)); ctx.globalAlpha = u; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
  lines.forEach((l, i) => { const yy = (i - (lines.length - 1) / 2) * size * 1.05; ctx.fillStyle = 'rgba(0,0,6,.85)'; ctx.fillText(l, size * 0.06, yy + size * 0.09); ctx.shadowColor = `rgba(${grgb},1)`; ctx.shadowBlur = size * 0.5; ctx.lineWidth = size * 0.18; ctx.strokeStyle = INK; ctx.strokeText(l, 0, yy); ctx.shadowBlur = 0;
    ctx.fillStyle = lg(ctx, 0, yy - size / 2, 0, yy + size / 2, [[0, '#ffffff'], [1, fill]]); ctx.fillText(l, 0, yy); }); ctx.restore(); }

// ======================= LIGHTS =======================
function lightsAt(t, FT) {
  const L0 = []; const A = (p, rgb, I, Rr = 600) => { if (I > 0.01) L0.push({ p, rgb, I, R: Rr }); };
  A(FT.R.J.Sp, '255,140,40', auraA.R(t) * 0.8, 560); if (visible('L', t)) A(FT.L.J.Sp, SKY, auraA.L(t) * 0.8, 560); A(FT.M.J.Sp, '70,200,255', auraA.M(t) * 0.7, 560); if (visible('Z', t)) A(FT.Z.J.Sp, META, auraA.Z(t) * 0.7, 560);
  if (t > T7.PORTAL && t < 9.6) A([500, -1200], META, 1.4, 1000);
  if (t > T7.TAG0 && t < T7.BREAK) A(t < T7.TAGHIT ? mix(tagFrom(), tagTo(), (t - T7.TAG0) / (T7.TAGHIT - T7.TAG0)) : tagTo(), MONEY, 0.9, 500);
  if (t > 4.62 && t < 5.5) A(FT.R.J.Sp, '255,200,60', 0.8, 500);
  if (t > T7.KB && t < T7.MHIT) A(kbBall(t), GOLD, 1.2, 700);
  if (t > T7.SHIELD && t < T7.WALLHIT) A([WALLX, -300], MONEY, 0.8, 600);
  if (t > T7.COMET0 && t < T7.COMET) A(cometP(t), SKY, 1.3, 800);
  if (t > T7.BLIZ0 && t < T7.BLIZ1) A([0, -400], MONEY, 0.8, 1200);
  if (t > T7.BEAMC && t < 20.3) { A(PORTA, MONEY, 1.0, 700); A(PORTB, MONEY, 1.3, 800); }
  if (t > T7.SHOT && t < T7.LHIT) { const b = counterBall(t); if (b) A(b, SKY, 1.2, 700); }
  if (t > T7.BEAM && t < T7.DET) { const c = clashAt(t); A(add(c, [-60, 0]), GOLD, 1.6, 1000); A(add(c, [60, 0]), '90,170,255', 1.5, 1000); }
  if (t > T7.CHIP && t < T7.BIG) A(goatBall(t), GOLD, 1.3, 700);
  if (t > T7.WIN) A([65, -900], '255,210,120', 0.8, 1200);
  for (const [t0, x, s, , rgb, sp] of FISS) { const ag = t - t0; if (ag > 0) A([x, -10], rgb, 0.5 * s * clamp(1 - (ag - (sp || 0.35)) / 3.5, 0.15, 1) * clamp(ag / 0.2, 0, 1), 520 * s); }
  for (const [t0, p, rgb, s, d] of [[T7.DET, 'cl', '255,240,220', 2.0, 0.6], [T7.CRATER, [1080, -60], '255,210,160', 1.6, 1.0], [T7.SIUU, [-180, -60], GOLD, 1.8, 1.0], [T7.MPOW, [150, -200], SKY, 1.6, 1.0], [T7.WALLHIT, [WALLX, -200], MONEY, 1.2, 0.6],
    [T7.CRASH, [-100, -200], MONEY, 1.4, 0.8], [T7.DIVE, [100, -60], META, 1.8, 0.9], [T7.BREAK, [95, -200], GOLD, 1.3, 0.6], [T7.BIG, 'big', GOLD, 1.8, 0.8]]) { const ag = t - t0; if (ag >= 0 && ag < d) A(ptOf(p, t0), rgb, s * 1.6 * Math.pow(1 - ag / d, 2), 700 * s); }
  return L0;
}
function hitPulse(who, t) { let a = 0; for (const [th, w, key, s] of HITS) { if (w === who) continue; const ag = t - th; if (ag >= 0 && ag < 0.5) a += s * Math.exp(-ag * 9) * Math.cos(ag * 38); } for (const th of IMPACT) { const ag = t - th; if (ag >= 0 && ag < 0.5) a += 0.5 * Math.exp(-ag * 9) * Math.cos(ag * 38); } return clamp(a, -0.6, 0.9); }

// ======================= RENDER =======================
export function render(ctx, tOut) {
  TOUT = tOut; const [t, cam, seg] = o2sx(tOut); CAMTAG = cam; SEGNOW = seg;
  HSK = cam === 'hs' ? (HSAMP[seg.a] || 14) * Math.pow(1 - (tOut - seg.o0) / (seg.o1 - seg.o0), 1.5) : (cam === 'low' || cam === 'pov') ? 10 : 0;
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  if (t < T7.HOOK1) return hook2(ctx, t);
  if (t >= T7.CALL1 && t < T7.CALL1E) return callSplit(ctx, t, T7.CALL1, ['G', 'E'], ['MARK.', 'I NEED', 'BACKUP!'], ['SAY', 'LESS.'], 'M', 'Z');
  if (t >= T7.CALL2 && t < T7.CALL2E) return callSplit(ctx, t, T7.CALL2, ['G', 'L'], ['LEO.', 'NOW.'], ['VAMOS.'], 'R', 'L');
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
  const tints = [['255,90,30', track([[5.4, 0], [5.6, 0.5], [6.5, 0.15], [24.2, 0], [24.4, 0.6], [27.7, 0.4], [29.7, 0.6], [31.8, 0.3]], t)], ['60,150,255', track([[8.4, 0.3], [9.4, 0.5], [10.5, 0], [26.4, 0], [26.8, 0.5], [29.7, 0.5], [30.5, 0.1]], t)]];
  const ENV = { decals: DECALS, tints, lights: LS, M: Mx, quake: cam.q * 0.9 + (t > 27.8 && t < 29.7 ? 7 : 0) + (t > 24.3 && t < 25.0 ? 6 : 0), fires: track([[0, 0.15], [9.4, 0.3], [24.3, 0.45], [31.9, 0.5], [33.3, 0.3]], t), dark: 0, slams: SLAMS }; ENV.blow = blowAt(t);
  skyLayer(ctx, cam, t, S, Mx, ENV, FT.R, FT.M, LS);
  // sky cracks (screen space, behind the fighters)
  ctx.save(); ctx.setTransform(S);
  for (const [t0, wp, rgb, sd, s] of [[T7.DIVE, [500, -1200], '120,170,255', 3, 1.3], [T7.MPOW, [150, -700], SKY, 5, 1.2], [T7.SIUU, [-180, -650], '255,170,60', 7, 1.4], [T7.DET, 'cl', '255,230,180', 9, 1.5], [T7.BIG, 'big', '255,200,90', 11, 1.4]]) { const ag = t - t0; if (ag >= 0 && ag < 1.6 && !(t0 === T7.BIG && t > 32.0)) skyCrack(ctx, w2s(cam, ptOf(wp, t0)), ag, rgb, sd, s); }
  ctx.restore();
  ctx.setTransform(S); ENV.groundOnly = true; drawCity(ctx, cam, t, ENV);
  groundGrade(ctx, Mx, cam, t, FT.R, FT.M);
  ctx.setTransform(Mx);
  const shadow = (x, y, s = 1, a = 1) => { const h = clamp(-(y + 186) / 700, 0, 1); ctx.fillStyle = rg(ctx, x, 12, 0, 120 * s * (1 - h * 0.5), [[0, `rgba(0,0,0,${0.55 * (1 - h) * a})`], [1, 'rgba(0,0,0,0)']]); ctx.save(); ctx.translate(x, 12); ctx.scale(1, 0.16); ctx.translate(-x, -12); ctx.beginPath(); ctx.arc(x, 12, 120 * s * (1 - h * 0.5), 0, TAU); ctx.fill(); ctx.restore(); };
  if (t > T7.BEAM) F.trench(ctx, -360, 330, clamp((t - T7.BEAM) / 0.3, 0, 1), t - T7.BEAM, GOLD, 12);
  if (t > T7.KB) F.trench(ctx, kbRest()[0], WALLX, clamp((t - T7.KB) / 0.3, 0, 1), t - T7.KB, GOLD, 13);
  for (const [t0, x, s, seed, rgb, sp] of FISS) if (t >= t0) F.fissures(ctx, x, t - t0, s, seed, rgb, 3.5, sp || 0.35, 9);
  for (const [t0, x, s, seed] of CRATERS) if (t >= t0) F.crater(ctx, x, t - t0, s, seed);
  // portals (behind fighters)
  if (t > T7.PORTAL - 0.05 && t < 9.6) { const u = EASE.oo(clamp((t - T7.PORTAL) / 0.3, 0, 1)) * (1 - clamp((t - 9.2) / 0.4, 0, 1)); portal(ctx, [500, -1200], 420 * u, t, 1, 0.8); }
  if (t > 16.3 && t < 16.6) { const u = Math.sin(clamp((t - 16.3) / 0.3, 0, 1) * Math.PI); portal(ctx, [-330, -40], 200 * u, t, 1, 0.3); }
  if (t > 18.75 && t < 19.15) { const u = Math.sin(clamp((t - 18.75) / 0.4, 0, 1) * Math.PI); portal(ctx, [540, -200], 220 * u, t, 1, 1.3); }
  if (t > 19.48 && t < 20.4) { const u = EASE.oo(clamp((t - 19.48) / 0.2, 0, 1)) * (1 - clamp((t - 20.15) / 0.25, 0, 1)); portal(ctx, PORTA, 200 * u, t, 1, 1.3); portal(ctx, PORTB, 220 * u, t + 1, 1, 1.3); }
  if (t > 25.1 && t < 25.75) { const u = EASE.oo(clamp((t - 25.1) / 0.15, 0, 1)) * (1 - clamp((t - 25.55) / 0.2, 0, 1)); portal(ctx, PORTC, 200 * u, t, 1, 1.3); portal(ctx, PORTD, 200 * u, t + 1, 1, 1.3); }
  // auras (bigger)
  soft(ctx, Mx, (o) => { for (const [id, rgb] of [['R', '255,150,30'], ['L', SKY], ['M', '70,210,255'], ['Z', META]]) { const a = auraA[id](t); if (a > 0 && visible(id, t)) F.aura(o, FT[id].J, t, a, rgb, 1.7); } for (const l of LS) if (l.I > 0.3) glow(o, l.p[0], l.p[1], l.R * 0.6, l.rgb, Math.min(0.5, l.I * 0.18)); });
  for (const [id, kind, sd] of [['R', 'gold', 1], ['L', 'sky', 3], ['M', 'cyan', 2], ['Z', 'meta', 4]]) { const a = auraA[id](t); if (a > 0.05 && visible(id, t)) F.flameAura(ctx, FT[id].J, t, a * (id === 'M' || id === 'Z' ? 0.85 : 1), kind, sd, 1.4); }
  for (const [t0, x, s, seed, n, mode, rgb, span, dur] of ROCKS) F.rocks(ctx, x, t - t0, s, seed, n, mode, rgb, span || 500, dur || 2.5);
  if (t > T7.SHIELD && t < T7.WALLHIT) $.cashWall(ctx, WALLX, (t - T7.SHIELD) / 0.15, t, 230, 620);
  if (t > 23.1 && t < 24.7) ballonOrbit(ctx, add(FT.L.J.Sp, [0, -40]), t, clamp((t - 23.15) / 0.2, 0, 1) * clamp((24.7 - t) / 0.3, 0, 1));
  // ghosts / afterimages
  if (t >= 13.6 && t <= 13.95) for (let i = 1; i <= 5; i++) drawGhost(ctx, fighterL(tb - i * 0.04).J, '150,210,255', 0.16 * (1 - i / 6));
  if (t >= 15.75 && t <= 16.12) for (let i = 1; i <= 5; i++) drawGhost(ctx, fighterL(tb - i * 0.035).J, '150,210,255', 0.15 * (1 - i / 6));
  if (t >= 2.3 && t <= 2.6) for (let i = 1; i <= 4; i++) drawGhost(ctx, fighterR(tb - i * 0.035).J, '255,200,80', 0.14 * (1 - i / 5));
  if (t >= 8.6 && t <= 9.36) for (let i = 1; i <= 4; i++) drawGhost(ctx, fighterZ(tb - i * 0.04).J, '80,140,255', 0.14 * (1 - i / 5));
  if (t >= 11.0 && t <= 11.7) for (let i = 1; i <= 3; i++) drawGhost(ctx, fighterZ(tb - i * 0.03).J, '80,140,255', 0.12 * (1 - i / 4));
  if (t >= 30.6 && t <= 31.12) for (let i = 1; i <= 4; i++) { drawGhost(ctx, fighterR(tb - i * 0.03).J, '255,150,40', 0.12 * (1 - i / 5)); drawGhost(ctx, fighterL(tb - i * 0.03).J, '150,210,255', 0.12 * (1 - i / 5)); }
  for (const [a, b, who, key, rgb] of TRAILS) if (t >= a && t <= b) F.trail(ctx, trailPts(KEY[who], tb, key, 9), 30, rgb);
  // fighters
  const jit = (t > 27.8 && t < 29.7) ? 2.5 : (t > 4.62 && t < 5.5) ? 1.2 * clamp((t - 5.0) / 0.5, 0, 1) : 0, Js = {}, Sts = {};
  for (const id of ['R', 'L', 'M', 'Z']) { const f = FT[id]; Js[id] = jit && (id === 'R' || t > 27) ? jitterJ(f.J, t + id.charCodeAt(0), jit) : f.J; const lit = litFor(Js[id], LS);
    let spinX = null; if (id === 'R') { const su = clamp((tb - 23.95) / 0.33, 0, 1); if (su > 0 && su < 1) spinX = Math.cos(EASE.io(su) * TAU); }
    if (id === 'L' && t > 15.8 && t < 16.1) { const su = (t - 15.8) / 0.3; spinX = Math.cos(EASE.io(su) * TAU); } // roulette under Zuck's arm
    Sts[id] = { ...ST(id, t), spinX, vel: f.S.vel, lag: f.S.lag, ss: f.S.ss, smear: smearOf(KEY[id], tb), rim: lit.rim, rimA: lit.rimA, wind: clamp(-f.S.lag[0] * f.S.fc * 0.03, -1, 2.5) + Math.sin(t * 3.1 + id.charCodeAt(0)) * 0.12, hsx: 1 + hitPulse(id, t) * 0.18, mo: mouthT(id, t), _lit: lit };
    if (id === 'Z' && t > 16.3 && t < T7.ZGONE) Sts[id].alpha = clamp((T7.ZGONE - t) / 0.15, 0, 1);
    if (id === 'Z' && t > T7.ZBACK && t < T7.ZBACK + 0.15) Sts[id].alpha = clamp((t - T7.ZBACK) / 0.15, 0, 1); }
  for (const id of ['R', 'L', 'M', 'Z']) if (visible(id, t)) shadow(FT[id].S.x, FT[id].S.y);
  const dF = id => { if (visible(id, t)) litDraw(ctx, Mx, Sts[id]._lit, bboxJ(Js[id]), c => drawFighter(c, Js[id], Sts[id], t)); };
  const order = (t > 30.4 && t < 31.6) ? ['M', 'Z', 'L', 'R'] : (t > 15.7 && t < 16.2) ? ['M', 'R', 'Z', 'L'] : ['Z', 'M', 'L', 'R'];
  for (const id of order) dF(id);
  setShade(MOON.shd);
  // ---------- PROPS ----------
  // Zuck's giant LIKE fist on the dive
  if (t > 8.55 && t < 9.5) { const J = FT.Z.J, a = clamp((9.5 - t) / 0.12, 0, 1); likeFist(ctx, add(J.hF, [-30, 20]), 3.4, a, -1, -0.5); }
  // price tag
  if (t > 4.2 && t < T7.TAG0) priceTag(ctx, add(FT.M.J.hF, [-20, -40]), 0.9, 0.3, t, 1);
  if (t >= T7.TAG0 && t < T7.TAGHIT) { const u = (t - T7.TAG0) / (T7.TAGHIT - T7.TAG0), p = arc(tagFrom(), tagTo(), u, 120); priceTag(ctx, p, lerp(1.2, 2.4, u), u * 9, t, 1); F.trail(ctx, [p, arc(tagFrom(), tagTo(), Math.max(0, u - 0.1), 120), arc(tagFrom(), tagTo(), Math.max(0, u - 0.2), 120)], 40, MONEY); }
  if (t >= 4.62 && t < T7.BREAK) goldCrust(ctx, FT.R.J, t, clamp((t - 5.05) / 0.4, 0, 1), clamp((t - 4.62) / 0.06, 0, 1));
  if (t >= T7.TAGHIT && t < T7.BREAK) priceTag(ctx, add(FT.R.J.Sp, [10, -30]), 1.5, -0.12 + Math.sin(t * 7) * 0.05, t, 1, clamp((t - 5.1) / 0.3, 0, 1));
  goldShatter(ctx, add(FT.R.J.Sp, [0, -30]), t - T7.BREAK);
  { const a = t - T7.BREAK; if (a >= 0 && a < 1.0) { const p = add(FT.R.J.Sp, [0, -30]); F.impact(ctx, p[0], p[1], a, 1.6, GOLD, 21); F.sparks(ctx, p[0], p[1], a, 30, 22, '255,220,150', 1200, 700, 1.3); $.billStorm(ctx, p[0], p[1], a, 14, 23, 900, 1.3, 1.6); } }
  // knuckleball
  if (t > T7.BALL0 && t < T7.KB) { const p = t < T7.BALL0 + 0.38 ? dropBall(t) : kbRest(); F.football(ctx, p[0], p[1], 26, t, 1, 14); if (t > 5.95) F.flameBall(ctx, p[0], p[1], 26, t, 0, -1, clamp((t - 5.95) / 0.2, 0, 1)); }
  if (t >= T7.KB && t < T7.MHIT + 0.5) { const p = kbBall(t), q = kbBall(t - 0.02); F.fireBall(ctx, p[0], p[1], 60, t, p[0] - q[0], p[1] - q[1]); }
  { const a = t - T7.WALLHIT; if (a >= 0 && a < 2.4) { $.billStorm(ctx, WALLX, -300, a, 90, 5, 1800, 2.2, 1.5); if (a < 0.9) F.impact(ctx, WALLX, -250, a, 1.8, MONEY, 44); } }
  { const a = t - T7.MHIT; if (a >= 0 && a < 0.8) { const p = fighterM(T7.MHIT).J.Sp; F.impact(ctx, p[0], p[1], a, 1.2, GOLD, 45); F.sparks(ctx, p[0], p[1], a, 24, 46, '255,220,150', 1100, 700, 1.1); } }
  // Zuck dive impact
  { const a = t - T7.DIVE; if (a >= 0 && a < 1.2) { const p = [140, -120]; F.impact(ctx, p[0], p[1], a, 2.6, META, 47); F.sparks(ctx, p[0], p[1], a, 40, 48, '170,210,255', 1700, 800, 1.6); for (let i = 0; i < 6; i++) likeFist(ctx, add(p, [Math.cos(i * 1.1) * a * 1300, Math.sin(i * 1.7) * a * 700 - a * 400]), 1.0, clamp(1 - a / 1.0, 0, 1), i % 2 ? 1 : -1, i); } }
  // like barrage: giant thumbs flying off Zuck's fists
  for (const [th, key] of [[11.15, 'hF'], [11.4, 'hB'], [11.65, 'hF']]) { const ag = t - th + 0.08; if (ag > 0 && ag < 0.5) { const h = fighterZ(th).J[key]; likeFist(ctx, add(h, [-40 - ag * 500, -20 - ag * 80]), 1.5 + ag * 2.2, 1 - clamp((ag - 0.28) / 0.22, 0, 1), -1, -0.2); } }
  // comet + messi ball
  if (t > T7.COMET0 && t < T7.COMET) { const p = cometP(t), q = cometP(t - 0.02); skyComet(ctx, p, sub(p, q), 44, t); }
  { const a = t - T7.COMET; if (a >= 0 && a < 0.9) { const p = zChest(); F.impact(ctx, p[0], p[1], a, 1.6, SKY, 31); F.sparks(ctx, p[0], p[1], a, 30, 32, '200,235,255', 1200, 800, 1.2); } }
  { const b = messiBall(t); if (b) { if (t > T7.VOLLEY && t < T7.VHIT) { const q = messiBall(t - 0.02); skyComet(ctx, b, sub(b, q), 36, t); } else F.football(ctx, b[0], b[1], 24, t, 1, 12); } }
  { const a = t - T7.VHIT; if (a >= 0 && a < 0.8) { const p = fighterM(T7.VHIT).J.Sp; F.impact(ctx, p[0], p[1], a, 1.4, SKY, 33); F.sparks(ctx, p[0], p[1], a, 26, 34, '200,235,255', 1100, 700, 1.1); } }
  // blizzard + market crash
  blizzard(ctx, t, T7.BLIZ0, T7.BLIZ1);
  if (t > T7.BEAMC && t < 20.35) { const g = EASE.oo(clamp((t - T7.BEAMC) / 0.12, 0, 1)), fd = clamp((20.35 - t) / 0.2, 0, 1), m0 = muzzle(t), w = (90 + 10 * Math.sin(t * 20)) * fd;
    $.toonBeam(ctx, m0, mix(m0, PORTA, g), w, t, '60,220,110', '255,230,90');
    const g2 = EASE.oo(clamp((t - 19.8) / 0.2, 0, 1)); if (g2 > 0) $.toonBeam(ctx, PORTB, mix(PORTB, [500, -200], g2), w * 1.3, t, '60,220,110', '255,230,90'); }
  { const a = t - T7.CRASH; if (a >= 0 && a < 1.2) { for (const id of ['R', 'L']) { const p = KEY[id](T7.CRASH).J.Sp; F.impact(ctx, p[0], p[1], a, 1.5, MONEY, id === 'R' ? 51 : 52); } $.billStorm(ctx, -100, -250, a, 50, 8, 1400, 1.8, 1.8); } }
  // counter (portal redirect)
  if (t > T7.SHOT && t < T7.LHIT + 0.6) { const p = counterBall(t), q = counterBall(t - 0.02); if (p) { if (q && t < T7.RHIT) skyComet(ctx, p, sub(p, q), 40, t); else F.football(ctx, p[0], p[1], 26, t, 1, 16); } }
  { const a = t - T7.RHIT; if (a >= 0 && a < 0.8) { const p = fighterR(T7.RHIT).J.Sp; F.impact(ctx, p[0], p[1], a, 1.3, SKY, 35); F.sparks(ctx, p[0], p[1], a, 24, 36, '200,235,255', 1100, 700, 1.0); } }
  { const a = t - T7.LHIT; if (a >= 0 && a < 0.6) { const p = fighterL(T7.LHIT).J.Sp; F.impact(ctx, p[0], p[1], a, 0.9, SKY, 37); } }
  // beam-o-war (screen-filling)
  if (t >= T7.BEAM - 0.1 && t < T7.DET) { const c = clashAt(t), g = EASE.oo(clamp((t - (T7.BEAM - 0.1)) / 0.12, 0, 1)), aR = beamGR(t), aL = beamGL(t), mg = mergeG(t), b = beamB0(t), w = 120 + 12 * Math.sin(t * 18);
    $.toonBeam(ctx, b, mix(b, c, g), w * 1.1, t, '40,130,255', '150,255,190');
    $.toonBeam(ctx, aL, mix(aL, mg, g), w * 0.5, t, '110,190,255', '255,245,200'); $.toonBeam(ctx, aR, mix(aR, mg, g), w * 0.5, t, '255,120,30', '255,220,90');
    if (g >= 1) { $.toonBeam(ctx, mg, c, w, t, '255,150,40', '255,250,220');
      ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, c[0], c[1], 380, '255,255,255', 0.45); ctx.restore(); F.fireBall(ctx, c[0] - 50, c[1], 70, t, 1, 0); F.football(ctx, c[0] - 50, c[1], 46, t, 1, 20); likeFist(ctx, add(c, [90, -10]), 1.1, 0.9, -1); $.coin(ctx, c[0] + 80, c[1] + 70, 30, t * 20);
      F.clashWaves(ctx, c[0], c[1], t - T7.BEAM); for (let i = 0; i < 6; i++) F.bolt(ctx, c[0], c[1], c[0] + (hash(i + Math.floor(t * 20)) - 0.5) * 1100, c[1] + (hash(i * 5 + Math.floor(t * 20)) - 0.5) * 1100, i + Math.floor(t * 30), 5, i % 2 ? '120,190,255' : '255,170,40', '255,255,255');
      F.sparks(ctx, c[0], c[1], (t - T7.BEAM) % 0.5, 34, Math.floor((t - T7.BEAM) * 2) + 90, '255,240,200', 1600, 300, 1.3); } }
  F.bigBoom(ctx, ...clashAt(29.69), t - T7.DET, 1.1, '255,150,50', 91, 0.35);
  // GOAT COMBO ball
  if (t >= 29.85 && t < T7.BIG + 0.01) { const p = goatBall(t), q = goatBall(t - 0.02); if (t < T7.KICK) { F.football(ctx, p[0], p[1], 26, t, 1, 16); if (t > T7.CHIP) F.flameBall(ctx, p[0], p[1], 26, t, 0, -1, clamp((t - T7.CHIP) / 0.3, 0, 1)); }
    else { comet(ctx, p, sub(p, q), 90, t); skyComet(ctx, add(p, [0, 30]), sub(p, q), 40, t); } }
  { const a = t - MKT; if (a >= 0 && a < 0.6) { const p = mKick(); F.impact(ctx, p[0], p[1], a, 0.9, SKY, 61); F.sparks(ctx, p[0], p[1], a, 16, 62, '200,235,255', 800, 600, 0.8); } }
  { const a = t - T7.BIG; if (a >= 0 && a < 1.3) { const p = bigPt(); F.impact(ctx, p[0], p[1], a, 2.4, GOLD, 92); F.sparks(ctx, p[0], p[1], a, 60, 93, '255,220,150', 1900, 700, 1.6); $.billStorm(ctx, p[0], p[1], a, 50, 7, 1500, 1.8, 2); for (let i = 0; i < 6; i++) likeFist(ctx, add(p, [Math.cos(i * 1.3) * a * 1100, Math.sin(i * 1.9) * a * 700 - a * 250]), 0.9, clamp(1 - a / 0.9, 0, 1), i % 2 ? 1 : -1, i); } }
  F.bigBoom(ctx, 1080, -60, t - T7.CRATER, 1.0, '110,100,140', 94, 0.45);
  if (t > 30.6 && t < 31.4) { dF('L'); dF('R'); }
  if (t > 32.0 && t < 33.3) $.billsDrift(ctx, t, 1080, -750, 900, 300, 5, 11, 1.2, clamp((t - 32.0) / 0.3, 0, 1));
  for (const [id, t0] of [['M', 32.4], ['Z', 32.47]]) { const a = t - t0; if (a > 0 && t < T7.WIN) { const h = KEY[id](t).J.hF; likeFist(ctx, add(h, [0, -70 - a * 30]), 0.35 * EASE.oo(clamp(a / 0.2, 0, 1)), clamp(a / 0.1, 0, 1), -1); } }
  // ---------- HITS ----------
  HITS.forEach(([th, who, key, s, rgb], i) => { const age = t - th; if (age < 0 || age > 1.0) return; const p = KEY[who](th).J[key]; F.impact(ctx, p[0], p[1], age, s, rgb || '255,255,255', i + 1); F.sparks(ctx, p[0], p[1], age, 18, i + 3, rgb || '255,230,200', 900, 600, s); });
  for (const [t0, x, s, rgb] of SLAMS) F.shockwave(ctx, x, 0, t - t0, s, rgb, 0.9 + s * 0.12);
  for (const [t0, x, s, seed] of DUSTS) F.dust(ctx, x, 0, t - t0, s, seed);
  F.groundSmoke(ctx, t, GSMOKE, cam);
  // ---------- SCREEN FX ----------
  ctx.setTransform(S);
  if (t > T7.CRATER && t < T7.CRATER + 0.7) fgRocks(ctx, w2s(cam, [1080, -40]), t - T7.CRATER, 17, '255,200,140');
  if (t > T7.DIVE && t < T7.DIVE + 0.7) fgRocks(ctx, w2s(cam, [100, -40]), t - T7.DIVE, 19, '140,180,255');
  if (t > 24.3 && t < 25.8) glassRain(ctx, t - 24.3, cam);
  fgRubble(ctx, cam, t);
  for (const [a, b, kk, rgb] of SPEED) if (t >= a && t <= b) F.speedLines(ctx, t, 'radial', kk * (1 - (t - a) / (b - a) * 0.4), rgb);
  if (t > T7.BLIZ0 && t < T7.BLIZ1) F.speedLines(ctx, t, 'left', 0.8, '170,255,180');
  for (const [t0, wp, s, rgb, d] of FLARES) { const age = t - t0; if (age < 0 || age > d) continue; const sp = w2s(cam, ptOf(wp, t0)); F.lensFlare(ctx, sp[0], sp[1], s * cam.z, rgb, (1 - age / d)); }
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  for (const [t0, wp, s, d] of RINGS) { const age = t - t0; if (age < 0 || age > d) continue; const sp = w2s(cam, ptOf(wp, t0)); F.distortRing(ctx, sp[0], sp[1], age / d, s * cam.z); }
  if (t > T7.BEAM && t < T7.DET) F.heatWarp(ctx, 400, 1500, 2.5, t);
  F.embers(ctx, t, 50, '255,170,60', track([[2, 0.2], [5.4, 0.2], [5.6, 0.8], [6.5, 0.2], [24.2, 0.1], [24.4, 1], [27.7, 0.6], [29.7, 1], [31.9, 0.6]], t), 3);
  F.embers(ctx, t, 40, '120,200,255', track([[8.4, 0.3], [9.5, 0.6], [10.5, 0.1], [23.1, 0.1], [23.3, 0.9], [24.3, 0.3], [26.5, 0.3], [26.8, 0.8], [29.7, 0.8], [30.2, 0.2]], t), 7);
  if (t > T7.WIN) confetti(ctx, t - T7.WIN - 0.05);
  post(ctx, t, cam, LS);
}
let WH1 = null;
function post(ctx, t, cam, LS) {
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  godRays(ctx, cam, LS, t); bloom(ctx, 0.26); grade(ctx, t);
  { let ca = 0; for (const t0 of IMPACT) { const a = t - t0; if (a >= 0 && a < 0.3) ca = Math.max(ca, 1 - a / 0.3); } if (CAMTAG === 'hs') ca = Math.max(ca, 0.6); if (ca > 0.02) chromAb(ctx, 6 * ca); }
  // whip-pan smear
  { const [, v] = whipOff(t); if (v > 0.03) { if (!WH1) WH1 = mkCv(W, H, SS); const c = WH1.getContext('2d'); c.globalCompositeOperation = 'copy'; c.drawImage(ctx.canvas, 0, 0);
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); for (let i = 1; i <= 5; i++) { ctx.globalAlpha = 0.32; ctx.drawImage(WH1, (i - 3) * 34 * v, 0, W, H); } ctx.restore(); } }
  const inIF = CAMTAG === 'hs' && IFMAP[SEGNOW.a] && (TOUT - SEGNOW.o0) * 60 < IFMAP[SEGNOW.a][1];
  for (const [t0, a, d, rgb] of FLASH) { if (t < t0 || t > t0 + d) continue; const u = (t - t0) / d; ctx.fillStyle = `rgba(${rgb || '255,255,255'},${a * (1 - u) * (1 - u) * (inIF ? 0.2 : 1)})`; ctx.fillRect(0, 0, W, H); }
  if (t < 1.95) { ctx.fillStyle = `rgba(255,255,255,${clamp(1 - (t - 1.8) / 0.15, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
  ctx.fillStyle = rg(ctx, W / 2, H / 2, H * 0.38, H * 0.75, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,12,.5)']]); ctx.fillRect(0, 0, W, H);
  if (t > T7.END - 0.3) { ctx.fillStyle = `rgba(0,0,0,${clamp((t - (T7.END - 0.3)) / 0.3, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
}
function texts(ctx, t) {
  const Y = 360, S = (txt, t0, dur, col, gc, size = 120, y = Y) => F.shout(ctx, null, txt, W / 2, y, t - t0, dur, col, gc, size), Cp = (txt, t0, t1, col) => F.caption(ctx, txt, 1500, t - t0, t1 - t0, col);
  S('PRICE TAG CURSE!', 4.15, 0.85, '#eaffd8', 'rgba(70,230,110,1)', 104); Cp('Bought.', 4.8, 5.35, '#b8ffc0');
  S('NOT FOR SALE!', 5.5, 0.85, '#fff1b8', 'rgba(255,120,30,1)', 116);
  S('KNUCKLEBALL!', 6.2, 0.95, '#fff1b8', 'rgba(255,170,40,1)', 120);
  S('ZUCKERBERG JOINS!', 9.4, 1.0, '#e6f0ff', 'rgba(40,120,255,1)', 100);
  S('LIKE BARRAGE!', 10.95, 0.95, '#e6f0ff', 'rgba(40,120,255,1)', 120);
  S('MESSI JOINS!', 13.95, 0.85, '#ffffff', 'rgba(110,190,255,1)', 120);
  S('2 VS 2', 14.5, 0.85, '#ffffff', 'rgba(255,255,255,1)', 200, 600);
  S('JIU-JITSU GRAB!', 15.5, 0.55, '#e6f0ff', 'rgba(40,120,255,1)', 104); Cp('Nope.', 16.1, 16.5, '#cfeaff');
  S('ONE-TWO!', 17.0, 0.95, '#ffffff', 'rgba(110,190,255,1)', 130);
  S('DOLLAR BLIZZARD!', 18.35, 1.1, '#eaffd8', 'rgba(70,230,110,1)', 104);
  S('METAVERSE MARKET CRASH!', 19.55, 0.95, '#e6ffd8', 'rgba(70,230,110,1)', 84);
  Cp("You've been blocked.", 20.8, 21.35, '#8fbaff'); Cp('Ka-ching.', 21.45, 21.85, '#b8ffc0');
  S("8 BALLON D'ORS", 23.25, 0.95, '#fff1b8', 'rgba(255,200,60,1)', 104);
  S('CR7 MODE', 23.75, 0.45, '#ffffff', 'rgba(255,80,40,1)', 140); F.shout(ctx, null, 'SIUUU!!!', W / 2, 360, t - 24.25, 0.9, '#fff4c8', 'rgba(255,170,40,1)', 200);
  S('REDIRECTED!', 25.45, 0.75, '#e6f0ff', 'rgba(40,120,255,1)', 120); Cp('Return to sender.', 25.8, 26.35, '#8fbaff');
  Cp('Fine. FULL POWER.', 26.5, 27.15, '#9fe8ff');
  S('META-CHART MEGA BEAM', 27.7, 0.7, '#e6f0ff', 'rgba(40,120,255,1)', 84, 330); S('GOAT BEAM', 27.77, 0.65, '#fff1b8', 'rgba(255,140,30,1)', 110, 1440);
  Cp('...uh oh.', 30.22, 30.45, '#9fe8ff');
  S('GOAT COMBO!', 30.5, 0.85, '#ffffff', 'rgba(255,170,40,1)', 140);
  Cp('...like and subscribe.', 32.45, 33.2, '#8fbaff');
  if (t > T7.WIN) { const e = t - T7.WIN; F.slam(ctx, 'RONALDO & MESSI', W / 2, 300, e - 0.2, 96, '#ffd34a', 'rgba(255,160,40,1)'); F.slam(ctx, 'WIN!', W / 2, 430, e - 0.42, 150, '#ffffff', 'rgba(130,205,255,1)');
    F.slam(ctx, 'SUBSCRIBE', W / 2, 600, e - 0.75, 96, '#ffffff', 'rgba(255,60,60,1)'); }
}
function ecuMessi(ctx, t) { // ECU of Messi's eye opening sky-blue, "Not yet."
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  const u = (t - T7.ECU0) / (T7.ECU1 - T7.ECU0), b = Math.max(Math.exp(-Math.max(0, t - 22.0) * 9), t > 22.3 ? Math.exp(-(t - 22.3) * 9) : 0), z = 4.6 * (1 + u * 0.12 + b * 0.02);
  const open = clamp((t - 22.3) / 0.2, 0, 1), crash = t > 22.62 ? 1 + EASE.oo(clamp((t - 22.62) / 0.1, 0, 1)) * 0.5 : 1;
  const mo = t > 22.35 && t < 22.62 ? 0.45 + 0.45 * Math.sin((t - 22.35) * 23) : 0;
  ctx.save(); ctx.translate(540 - 44 * z * crash, 980); ctx.scale(z * crash, z * crash); anyHead6(ctx, 'L', { expr: open > 0.5 ? 'angry' : 'pain', eyeGlow: open, dmg: 0.6, noBlink: true, wind: 0.2, mo }, t); ctx.restore();
  ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = rg(ctx, 540, 960, 60, 640, [[0, 'rgba(255,255,255,1)'], [0.4, 'rgba(40,55,80,1)'], [1, 'rgba(0,0,0,1)']]); ctx.fillRect(0, 0, W, H); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, 660); ctx.fillRect(0, 1260, W, H); ctx.restore();
  if (open > 0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 540, 975, 300, SKY, 0.5 * open); ctx.restore(); }
  F.caption(ctx, 'Not yet.', 1500, t - 22.32, 0.45, '#cfeaff'); grain(ctx, t);
}
// ---------- special shots ----------
const PBG = { R: ['#ffb020', '#a23a05', '#3a0a02'], L: ['#bfe6ff', '#3a8fd8', '#0a2a5a'], M: ['#0a3a4a', '#05202c', '#020a10'], Z: ['#2a6cff', '#0a2a8a', '#020a30'] };
const PGL = { R: '255,90,40', L: '130,205,255', M: '80,220,255', Z: '40,130,255' };
function panelBG(ctx, id, y0, y1, t) { ctx.fillStyle = lg(ctx, 0, y0, 0, y1, [[0, PBG[id][0]], [0.5, PBG[id][1]], [1, PBG[id][2]]]); ctx.fillRect(-50, y0 - 50, W + 100, y1 - y0 + 100);
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (let k = 0; k < 30; k++) { const xx = hash(k + y0) * W, ph = (t * (0.8 + hash(k + 1)) + hash(k + 2)) % 1, yy = y1 - ph * (y1 - y0), rr = 30 + hash(k + 3) * 90; glow(ctx, xx, yy, rr, PGL[id], 0.35 * (1 - ph)); } ctx.restore(); }
const DTOP = 1060, DBOT = 860; // diagonal divider y at x=0 / x=W
function clipHalf(ctx, top) { ctx.beginPath(); if (top) { ctx.moveTo(-50, -50); ctx.lineTo(W + 50, -50); ctx.lineTo(W + 50, DBOT - 8); ctx.lineTo(-50, DTOP - 8); } else { ctx.moveTo(-50, DTOP + 8); ctx.lineTo(W + 50, DBOT + 8); ctx.lineTo(W + 50, H + 50); ctx.lineTo(-50, H + 50); } ctx.closePath(); ctx.clip(); }
function divider(ctx, t) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(255,255,255,.95)'; ctx.lineWidth = 10; ctx.beginPath(); ctx.moveTo(-10, DTOP); ctx.lineTo(W + 10, DBOT); ctx.stroke(); F.bolt(ctx, -20, DTOP, W + 20, DBOT, Math.floor(t * 20), 8, '200,220,255', '255,255,255', 0.06); ctx.restore(); }
function bust(ctx, id, x, y, s, flip, st, t) { ctx.save(); ctx.translate(x, y); ctx.scale(s * flip, s); anyHead6(ctx, id, { bust: 1, wind: 0.35 + Math.sin(t * 4) * 0.15, ...st }, t); ctx.restore(); }
function hook2(ctx, t) { // Part-1-style hook: RONALDO vs ELON MUSK only (the 2v2 is the surprise)
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H); const u = EASE.oo(clamp(t / 0.3, 0, 1));
  ctx.save(); clipHalf(ctx, true); panelBG(ctx, 'R', 0, DTOP, t); bust(ctx, 'R', lerp(-300, 290, u), 630, 2.05, 1, { expr: 'smirk', eyeGlow: 0.35 }, t); ctx.restore();
  ctx.save(); clipHalf(ctx, false); panelBG(ctx, 'M', DBOT, H, t); bust(ctx, 'M', lerp(1400, 790, u), 1310, 2.1, -1, { expr: 'grin', eyeGlow: 0.25 }, t); ctx.restore();
  divider(ctx, t);
  say(ctx, ['RONALDO'], 790, 600, 110, '#ffd34a', '255,60,60', t - 0.12, 440, -0.12);
  say(ctx, ['ELON', 'MUSK'], 280, 1390, 120, '#bff4ff', '80,210,255', t - 0.28, 420, -0.12);
  const vu = clamp((t - 0.55) / 0.18, 0, 1); if (vu > 0) { ctx.save(); ctx.translate(W / 2, 962); const s = lerp(3, 1, EASE.oo(vu)); ctx.scale(s, s); ctx.rotate(-0.18); ctx.font = '200px MB'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.shadowColor = 'rgba(255,40,40,1)'; ctx.shadowBlur = 50; ctx.lineWidth = 22; ctx.strokeStyle = '#000'; ctx.strokeText('VS', 0, 0); ctx.shadowBlur = 0; ctx.fillStyle = lg(ctx, 0, -100, 0, 100, [[0, '#fff'], [0.5, '#ffd34a'], [1, '#ff3a1a']]); ctx.fillText('VS', 0, 0); ctx.restore(); }
  F.shout(ctx, null, 'WHO WINS?', W / 2, 250, t - 0.9, 0.95, '#fff', 'rgba(255,255,255,1)', 150);
  if (t < 0.08) { ctx.fillStyle = `rgba(255,255,255,${0.7 * (1 - t / 0.08)})`; ctx.fillRect(0, 0, W, H); }
  if (t > 0.55 && t < 0.65) { ctx.fillStyle = `rgba(255,255,255,${0.5 * (1 - (t - 0.55) / 0.1)})`; ctx.fillRect(0, 0, W, H); }
  if (t > 1.65) { ctx.fillStyle = `rgba(255,255,255,${clamp((t - 1.65) / 0.15, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
  grain(ctx, t); }
function callSplit(ctx, t, t0, who, la, lb, A, B) { // quick split-screen phone call: caller top, callee bottom
  const e = t - t0; ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H); const u = EASE.oo(clamp(e / 0.2, 0, 1)), v = EASE.oo(clamp((e - 0.38) / 0.2, 0, 1));
  const ring = e < 0.45 ? Math.abs(Math.sin(e * 40)) : 0;
  ctx.save(); clipHalf(ctx, true); panelBG(ctx, A, 0, DTOP, t); ctx.save(); ctx.translate(lerp(-400, 0, u), 0);
  bust(ctx, A, 300, 660, 1.8, 1, { expr: A === 'M' ? 'angry' : 'serious', dmg: A === 'M' ? 0.8 : 0.5, eyeGlow: 0.2, mo: e > 0.05 && e < 0.4 ? 0.5 + 0.4 * Math.sin(e * 25) : 0 }, t);
  ctx.save(); ctx.translate(300, 660); ctx.scale(1.8, 1.8); phoneIcon(ctx, A === 'M' ? '#f1c7a5' : '#d9a172'); ctx.restore(); ctx.restore(); ctx.restore();
  ctx.save(); clipHalf(ctx, false); panelBG(ctx, B, DBOT, H, t); ctx.save(); ctx.translate(lerp(500, 0, v), 0);
  bust(ctx, B, 790, 1360, 1.8, -1, { expr: v > 0.5 ? 'smirk' : 'serious', eyeGlow: 0.4 + 0.3 * v, mo: e > 0.5 && e < 0.85 ? 0.5 + 0.4 * Math.sin(e * 25) : 0 }, t);
  ctx.save(); ctx.translate(790, 1360); ctx.scale(-1.8, 1.8); phoneIcon(ctx, B === 'Z' ? '#f6dccb' : '#e8b48e'); ctx.restore(); ctx.restore(); ctx.restore();
  divider(ctx, t);
  if (ring > 0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 790, 1360, 420, PGL[B], 0.25 * ring); ctx.restore(); }
  say(ctx, la, 790, 470, 92, A === 'M' ? '#bff4ff' : '#ffd34a', PGL[A], e - 0.06, 420, -0.06);
  say(ctx, lb, 290, 1270, 110, B === 'Z' ? '#cfe0ff' : '#cfeaff', PGL[B], e - 0.5, 420, -0.06);
  if (e < 0.06) { ctx.fillStyle = `rgba(255,255,255,${0.6 * (1 - e / 0.06)})`; ctx.fillRect(0, 0, W, H); }
  grain(ctx, t); }
// four diagonal panels (final-clash split): [id, bg gradient, glow]
const P4 = [['R', PBG.R, PGL.R], ['L', PBG.L, PGL.L], ['M', PBG.M, PGL.M], ['Z', PBG.Z, PGL.Z]];
function panels4(ctx, t, eyes) {
  const u = EASE.oo(clamp(t / 0.3, 0, 1)), D = 90;
  P4.forEach(([id, g, gc], i) => {
    ctx.save(); ctx.beginPath(); const x0 = i % 2 ? 548 : -10, x1 = i % 2 ? W + 10 : 532, yt0 = i < 2 ? -10 : (i % 2 ? 960 - D + 8 : 960 + D + 8), yb = i < 2 ? (i % 2 ? 960 - D - 8 : 960 + D - 8) : H + 10;
    ctx.moveTo(x0, yt0); ctx.lineTo(x1, yt0); ctx.lineTo(x1, yb); ctx.lineTo(x0, yb); ctx.closePath(); ctx.clip();
    ctx.fillStyle = lg(ctx, 0, yt0, 0, yb, [[0, g[0]], [0.5, g[1]], [1, g[2]]]); ctx.fillRect(x0 - 50, yt0 - 50, x1 - x0 + 100, yb - yt0 + 100);
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (let k = 0; k < 24; k++) { const xx = x0 + hash(k + i * 50) * (x1 - x0), ph = (t * (0.8 + hash(k + 1)) + hash(k + 2)) % 1, yy = yb - ph * (yb - yt0), rr = 30 + hash(k + 3) * 70; glow(ctx, xx, yy, rr, gc, 0.35 * (1 - ph)); } ctx.restore();
    const cx = (x0 + x1) / 2, cy = (yt0 + yb) / 2, fl = i % 2 ? -1 : 1, slide = (1 - u) * (i % 2 ? 500 : -500);
    ctx.translate(cx + slide + (eyes ? -10 * fl : 0), cy + (eyes ? 40 : 150)); const sc = eyes ? 2.6 : 0.92; ctx.scale(sc * fl, sc);
    anyHead6(ctx, id, { expr: 'angry', eyeGlow: 0.6 + 0.4 * Math.sin(t * 9), dmg: id === 'M' ? 1 : 0.4, wind: 0.4 }, t + i);
    ctx.restore(); });
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(255,255,255,.95)'; ctx.lineWidth = 10; ctx.beginPath(); ctx.moveTo(-10, 960 + D); ctx.lineTo(W + 10, 960 - D); ctx.stroke(); ctx.beginPath(); ctx.moveTo(540, -10); ctx.lineTo(540, H + 10); ctx.stroke(); glow(ctx, 540, 960, 260, '255,255,255', 0.3); ctx.restore();
}
function split4(ctx, t) { const u = t - T7.SPLIT0; ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H); panels4(ctx, 0.5 + u, true);
  ctx.fillStyle = rg(ctx, W / 2, H / 2, H * 0.3, H * 0.75, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,0,.55)']]); ctx.fillRect(0, 0, W, H);
  F.shout(ctx, null, 'FINAL CLASH', W / 2, 960, u - 0.05, 0.45, '#ffffff', 'rgba(255,255,255,1)', 130); grain(ctx, t); }
const GRADE = [[0, [120, 140, 200, 0]], [1.8, [255, 140, 60, 0.14]], [3.95, [60, 220, 120, 0.2]], [4.62, [255, 200, 80, 0.2]], [5.5, [255, 120, 40, 0.2]], [7.0, [60, 220, 120, 0.16]], [8.4, [40, 110, 255, 0.22]], [10.9, [40, 110, 255, 0.2]], [13.0, [110, 190, 255, 0.22]],
  [14.45, [150, 150, 200, 0.12]], [16.45, [255, 160, 80, 0.14]], [18.25, [60, 220, 120, 0.22]], [19.5, [60, 220, 120, 0.22]], [20.5, [120, 130, 160, 0.2]], [22.8, [110, 190, 255, 0.24]], [23.65, [255, 90, 40, 0.26]], [24.9, [110, 190, 255, 0.18]],
  [26.3, [40, 130, 255, 0.24]], [27.7, [200, 120, 255, 0.14]], [29.72, [120, 140, 255, 0.14]], [31.36, [120, 140, 220, 0.16]], [33.3, [255, 200, 120, 0.1]]];
const DESAT = [[0, 0], [20.5, 0], [20.6, 0.6], [21.85, 0.6], [21.9, 0], [29.45, 0], [29.5, 0.5], [29.68, 0.5], [29.7, 0]];
const blowAt = t => track([[0, 0.1], [24.2, 0.1], [24.4, 0.6], [29.7, 0.8], [29.8, 1]], t);
export function init() { initBG(); }
export const DBG = { fighterR, fighterL, fighterM, fighterZ, camAt, clashAt, TL };

