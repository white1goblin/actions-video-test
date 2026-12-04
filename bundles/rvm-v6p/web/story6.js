// ===== v6 story: Ronaldo vs Musk (HITSTOP-style restyle, re-paced script from research/fight_script_craft.md §4) =====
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

// ======================= v6 TIMELINE (story seconds; hitstops/replays live in remap6.js) =======================
export const TL = { HOOK0: 0.6, HOOK1: 2.0, JUG: [2.2, 2.5, 2.8], FLICK: 2.92, TRUCK0: 3.0, TRUCK1: 3.6, KICK: 5.56, WINDOW: 6.5, BIKE: 8.45, METEOR: 8.8,
  SNAP: 11.3, GAT0: 11.7, GAT1: 13.35, TRAP0: 13.55, TRAP: 13.88, TAPS: [14.2, 14.5, 14.8], VOLLEY: 15.05, CANNON: 15.3, EX: [15.9, 16.1, 16.3, 16.55, 16.82, 17.05],
  WALL0: 17.6, FKICK: 17.78, WALLHIT: 17.95, SIGN0: 19.15, SIGN1: 19.45, DROP: 19.6, SOLD: 20.0, LOW0: 20.5, ECU0: 22.1, ECU1: 23.5, CR7: 23.6, SPIN: 25.8, SIUU: 26.15,
  MRISE: 27.7, CANDLE0: 28.2, CANDLE1: 28.9, SPLIT0: 29.0, SPLIT1: 29.5, BEAM: 29.65, CUR: 30.5, CUM: 31.7, SIL: 32.5, DET: 33.2, BIG: 33.75, CRATER: 34.3, AFTER: 34.5,
  THUMB: 36.0, DOGE: 37.3, END: 38.8 };
const T6 = TL;
const TRUCK_X = 760;
function truckAt(t) {
  const o = { show: true, x: TRUCK_X, y: 0, tilt: 0, crack: 0, lights: 0, spin: 0 };
  if (t < T6.TRUCK0 || t > 9.7) { o.show = false; return o; }
  if (t < T6.TRUCK1) { const u = EASE.o((t - T6.TRUCK0) / (T6.TRUCK1 - T6.TRUCK0)); o.x = lerp(1750, TRUCK_X, u); o.tilt = Math.sin(u * Math.PI) * 0.06; o.lights = 1; o.spin = -u * 30; return o; }
  o.lights = clamp(1 - (t - T6.TRUCK1) / 0.6, 0, 1);
  if (t >= T6.WINDOW) { o.crack = EASE.oo(clamp((t - T6.WINDOW) / 0.08, 0, 1)); const u = t - T6.WINDOW; if (t < T6.METEOR) { o.x += 16 * Math.exp(-u * 6) * Math.sin(u * 30); o.tilt = -0.04 * Math.exp(-u * 5) * Math.sin(u * 25); } }
  if (t >= T6.METEOR) { const u = EASE.o((t - T6.METEOR) / 0.9); o.x = lerp(TRUCK_X, 1700, u); o.y = -500 * Math.sin(u * Math.PI); o.tilt = -2.4 * u; o.spin = u * 20; }
  return o;
}
// ======================= RONALDO =======================
const R = prep([
  k(2.0, 'juggle', -200, null, 1), k(2.2, ['stance', { fF: [50, 184] }], -200), k(2.35, 'juggle', -200), k(2.5, ['stance', { fF: [50, 184] }], -200), k(2.65, 'juggle', -200), k(2.8, ['stance', { lean: 10 }], -200), k(2.92, 'heelFlick', -198, null, 1, 'oo'), k(3.15, 'stance', -205),
  ...walk(3.3, 4.2, -205, -330, 1, 0.45, 'fkStance'), k(4.4, 'fkStance', -330), k(4.95, ['fkStance', { lean: 4, hd: -2 }], -330),
  k(5.08, 'runup', -300), k(5.2, 'runup2', -262), k(5.3, 'runup', -232), k(5.38, ['plant', { fF: [-100, 140], fB: [40, 186] }], -212, null, 1, 'o'), k(5.5, ['plantCock', { fF: [-120, 90] }], -208), k(5.53, 'plantCock', -206), k(5.56, ['strike', { fF: [150, 156], lean: -8 }], -196, null, 1, 'oo'), k(5.85, 'follow', -185, null, 1, 'o'), k(6.3, 'stance', -180),
  k(7.2, 'stance', -180), k(7.32, 'runup', -70), k(7.45, 'runup2', 60), k(7.58, 'runup', 170), k(7.7, 'crouch', 215, null, 1, 'o'), k(7.98, 'tuck', 330, -700, 1, 'o'), k(8.28, 'bike', 395, -860, 1, 'c'), k(8.45, 'bike2', 405, -850, 1, 'oo'),
  k(8.7, 'tuck', 300, -600, 1, 'o'), k(9.1, 'land', 150, null, 1, 'i'), k(9.4, 'stance', 150, null, 1, 'o'), k(10.4, ['stance', { hd: 6 }], 150), k(11.2, 'stance2', 150),
  k(11.6, 'stance2', 150), k(11.75, 'crouch', 140, null, 1, 'o'), k(12.0, 'jump', 10, -330, 1, 'o'), k(12.25, 'land', -80, null, 1, 'i'), k(12.45, 'duck', -100, null, 1, 'oo'), k(12.7, 'dash', -160, null, 1, 'i'), k(12.95, 'skid', -300, null, 1, 'o'), k(13.2, 'block', -300, null, 1, 'o'), k(13.5, 'stance', -300),
  k(13.75, 'stance', -300), k(13.88, ['held', { lean: -24, hd: -12, hF: [-60, 40], hB: [-80, 30] }], -302, null, 1, 'oo'), k(14.05, 'stance', -300, null, 1, 'o'),
  k(14.2, 'juggle', -300), k(14.35, ['stance', { fF: [50, 184] }], -300), k(14.5, 'juggle', -300), k(14.65, ['stance', { fF: [50, 184] }], -300), k(14.8, 'juggle', -300), k(14.95, ['plantCock', { fF: [-110, 70] }], -302), k(15.05, ['strike', { fF: [170, 40], lean: -20 }], -292, null, 1, 'oo'), k(15.3, 'follow', -282, null, 1, 'o'), k(15.5, 'stance', -280),
  k(15.55, 'dash', -200, null, 1, 'i'), k(15.8, 'stance2', 330, null, 1, 'o'), k(15.9, 'punch', 335, null, 1, 'oo'), k(16.0, 'stance2', 333, null, 1, 'o'), k(16.1, 'cross', 338, null, 1, 'oo'), k(16.2, 'stance2', 336, null, 1, 'o'), k(16.3, 'hook', 342, null, 1, 'oo'), k(16.42, 'stance', 340, null, 1, 'o'),
  k(16.55, 'kickHi', 350, null, 1, 'oo'), k(16.7, 'stance2', 340, null, 1, 'o'), k(16.82, 'hurt', 300, null, 1, 'oo'), k(16.95, 'stance2', 305, null, 1, 'o'), k(17.05, 'knee', 330, null, 1, 'oo'), k(17.2, 'stance2', 320, null, 1, 'o'),
  k(17.4, 'stance', 260, null, 1, 'o'), k(17.55, 'runup', 280), k(17.68, 'plant', 296, null, 1, 'o'), k(17.78, ['strike', { fF: [160, 60] }], 306, null, 1, 'oo'), k(18.1, 'follow', 312, null, 1, 'o'), k(18.5, 'stance', 310),
  k(19.6, 'stance', 310), k(19.75, ['stance', { hd: -30, lean: -4 }], 310), k(19.95, ['block', { hd: -20 }], 305, null, 1, 'o'), k(20.05, 'lieB', 300, -30, 1, 'oo'), k(21.4, 'lieB', 300, -30, 1), k(21.9, ['lieB', { hF: [60, 10] }], 300, -30, 1),
  k(23.6, ['kneel', { hd: 22 }], 300), k(24.2, ['kneel', { hd: -6, lean: 10 }], 300), k(24.5, 'rise', 300), k(24.8, 'stance', 300, null, 1), k(25.4, ['stance', { hd: -8 }], 300),
  k(25.6, 'crouch', 300, null, 1, 'o'), k(25.8, ['jump', { hF: [104, -92] }], 300, -420, 1, 'o'), k(25.95, ['jump', { hF: [84, -4], hB: [-10, -30] }], 300, -470, 1, 'l'), k(26.15, 'siu', 300, null, 1, 'i'), k(26.6, ['siu', { lean: -22, hd: -34 }], 300), k(27.2, 'stance', 300),
  k(28.5, 'stance', 300), k(29.4, 'stance2', 110), k(29.62, 'twin', 100, null, 1, 'oo'), k(30.4, ['twin', { lean: 6 }], 100), k(31.0, ['twin', { lean: 18, fF: [110, 140], fB: [-110, 150] }], 60, null, 1), k(31.7, ['twin', { lean: 24, fF: [100, 130], fB: [-120, 140] }], 50, null, 1),
  k(32.2, ['twin', { lean: 30, fF: [120, 150], fB: [-130, 130] }], 130, null, 1, 'oo'), k(33.1, ['twin', { lean: 20 }], 135),
  k(33.25, 'crouch', 150, null, 1, 'o'), k(33.45, 'tuck', 430, -480, 1, 'o'), k(33.65, 'bike', 600, -560, 1, 'c'), k(33.75, 'bike2', 610, -540, 1, 'oo'),
  k(34.0, 'tuck', 680, -400, 1, 'o'), k(34.45, 'land', 700, null, 1, 'i'), k(34.8, 'stance', 700, null, 1, 'o'), k(35.2, 'pant', 700), k(36.9, ['pant', { lean: 30 }], 700), k(37.3, ['stance', { hd: -30 }], 700), k(37.8, ['stance', { hd: -38, lean: -8 }], 700),
]);
// ======================= MUSK =======================
const M = prep([
  k(2.0, 'stance', 1790, -448, -1), k(3.6, 'stance', 790, -448, -1), k(3.8, 'smug', 790, -448, -1), k(3.9, ['smug', { hF: [60, -50] }], 790, -448), k(4.1, ['smug', { hF: [50, -130] }], 790, -448), k(4.35, ['smug', { hF: [60, -50] }], 790, -448), k(4.6, 'smug', 790, -448),
  k(6.5, 'smug', 790, -448), k(6.6, 'hurtAir', 720, -560, -1, 'oo'), k(6.95, 'hurtAir', 610, -300, -1, 'l'), k(7.15, 'lieB', 560, -30, -1, 'i'), k(7.6, 'sitUp', 560, -70, -1), k(8.6, ['sitUp', { hd: -20 }], 560, -70, -1), k(8.85, 'lieB', 560, -30, -1, 'oo'),
  k(10.3, 'lieB', 560, -30, -1), k(10.55, 'sitUp', 560, -70, -1), k(10.8, 'rise', 560, null, -1), k(11.0, 'stance', 560, null, -1), k(11.1, 'shrug', 560), k(11.3, 'snap', 560, null, -1, 'oo'), k(11.55, 'aim', 560, null, -1, 'o'), k(12.5, ['aim', { lean: 6 }], 565), k(13.35, ['aim', { lean: 2 }], 560),
  k(15.3, ['aim', { lean: 4 }], 560), k(15.38, 'hurt', 610, null, -1, 'oo'), k(15.6, 'stance2', 590, null, -1, 'o'),
  k(15.8, 'stance2', 590), k(15.9, 'block', 592, null, -1, 'oo'), k(16.0, 'stance2', 590, null, -1, 'o'), k(16.1, 'duck', 590, null, -1, 'oo'), k(16.2, 'stance2', 590, null, -1, 'o'), k(16.3, 'block', 595, null, -1, 'oo'), k(16.42, 'stance2', 592, null, -1, 'o'),
  k(16.55, 'lean', 625, null, -1, 'oo'), k(16.7, 'stance2', 600, null, -1, 'o'), k(16.82, 'punch', 580, null, -1, 'oo'), k(16.95, 'stance2', 590, null, -1, 'o'), k(17.05, 'hurt', 625, null, -1, 'oo'), k(17.25, 'stance2', 610, null, -1, 'o'),
  k(17.45, 'stance2', 610), k(17.6, ['palm', { lean: 6 }], 610, null, -1, 'oo'), k(18.4, 'palm', 612), k(18.7, 'smug', 610),
  k(19.0, 'smug', 610), k(19.1, ['sign', { hF: [60, -10] }], 610, null, -1, 'o'), k(19.5, ['sign', { hF: [62, -6] }], 610), k(19.62, 'snap', 610, null, -1, 'oo'), k(20.3, ['snap', { hF: [70, -150] }], 610), k(20.6, 'smug', 610),
  k(25.6, 'smug', 610), k(25.9, 'brace', 615, null, -1, 'o'), k(26.15, 'brace', 620), k(26.5, 'skid', 820, null, -1, 'oo'), k(26.9, 'brace', 830, null, -1, 'o'), k(27.4, 'stance', 830),
  k(27.7, 'crouch', 830, null, -1, 'o'), k(28.0, 'float', 840, -300, -1, 'o'), k(28.5, ['raise', { hF: [40, -150] }], 845, -380, -1), k(28.95, ['raise', { hF: [50, -160] }], 845, -385, -1), k(29.55, ['aim', { lean: -6 }], 845, -380, -1, 'oo'),
  k(31.0, ['aim', { lean: -12 }], 845, -385), k(31.7, ['aim', { lean: -14 }], 848, -390), k(32.2, ['aim', { lean: 4, hd: 10 }], 860, -380, -1, 'oo'), k(33.2, ['aim', { lean: 0 }], 855, -380),
  k(33.6, ['hurt', { lean: -10 }], 850, -390), k(33.75, 'hurt', 850, -390, -1), k(33.9, 'hurtAir', 900, -300, -1, 'oo'), k(34.3, 'lieB', 1000, -30, -1, 'i'),
  k(35.9, 'lieB', 1000, -30, -1), k(36.15, ['lieB', { hF: [20, -150] }], 1000, -30, -1, 'o'), k(37.3, ['lieB', { hF: [24, -156] }], 1000, -30, -1),
]);
function muskOverride(S, t) { if (t >= 2.0 && t < T6.WINDOW) { const tr = truckAt(Math.max(T6.TRUCK0, t)); S.x = tr.x + 30; S.y = -448 + (t > T6.TRUCK0 && t < T6.TRUCK1 ? Math.sin((t - 3) * 18) * 4 : 0); } return S; }
// the big bicycle kick: pull Ronaldo's root so the kicking foot meets Musk's chest exactly on contact
let BIGD = null;
function rOverride(S, t) { if (t < 33.3 || t > 34.6) return S; if (!BIGD) { const rs = sampleK(R, T6.BIG), J = solve({ ...rs, P: rs.P }), mj = solve(sampleK(M, T6.BIG)); BIGD = [mj.Sp[0] - 4 - J.fF[0], mj.Sp[1] - J.fF[1]]; }
  const w = sstep(33.3, 33.62, t) * (1 - sstep(33.85, 34.4, t)); S.x += BIGD[0] * w; S.y += BIGD[1] * w; return S; }
// ======================= STATE TRACKS =======================
const RX = { expr: [[0, 'smirk'], [4.5, 'serious'], [5.5, 'shout'], [5.9, 'smirk'], [7.3, 'angry'], [8.3, 'yell'], [9.4, 'smirk'], [11.6, 'shock'], [12.0, 'angry'], [13.85, 'serious'], [14.2, 'smirk'], [15.0, 'shout'], [15.4, 'smirk'], [15.6, 'angry'], [16.82, 'pain'], [17.0, 'yell'], [17.6, 'shout'], [18.1, 'shock'], [18.7, 'serious'],
  [19.7, 'shock'], [19.98, 'pain'], [23.6, 'angry'], [24.2, 'yell'], [25.0, 'angry'], [25.8, 'shout'], [26.6, 'smirk'], [28.5, 'serious'], [29.55, 'yell'], [30.9, 'pain'], [31.9, 'yell'], [33.25, 'yell'], [34.6, 'pant'], [36.95, 'angry'], [37.4, 'shock']],
  glow: [[0, 0], [23.55, 0], [23.7, 1], [33.2, 1], [34.6, 0.2], [36, 0]], dmg: [[0, 0], [16.8, 0], [16.9, 0.3], [19.95, 0.3], [20.05, 0.8], [33.2, 0.8], [34, 1]] };
const MX = { expr: [[0, 'smirk'], [3.0, 'grin'], [5.6, 'smirk'], [6.4, 'shock'], [6.55, 'pain'], [8.6, 'shock'], [8.85, 'pain'], [10.4, 'smirk'], [11.1, 'grin'], [13.4, 'smirk'], [15.3, 'shock'], [15.45, 'angry'], [16.0, 'serious'], [16.82, 'shout'], [17.05, 'pain'], [17.5, 'smirk'], [18.0, 'grin'], [19.0, 'smirk'], [19.6, 'grin'],
  [25.6, 'shock'], [26.2, 'pain'], [27.5, 'angry'], [28.0, 'smirk'], [29.55, 'yell'], [31.4, 'grin'], [32.2, 'shock'], [32.5, 'yell'], [33.6, 'shock'], [33.75, 'pain'], [35.95, 'grin']],
  glow: [[0, 0], [10.2, 0], [10.4, 1], [11.5, 0.15], [27.55, 0.15], [27.75, 1], [33.6, 1], [33.75, 0]], xg: [[0, 0], [10.2, 0], [10.4, 0.8], [11.5, 0], [27.6, 0], [28.0, 1.2], [33.6, 1.2], [33.75, 0]],
  dmg: [[0, 0], [8.8, 0], [8.9, 0.4], [15.3, 0.4], [15.4, 0.5], [33.75, 0.5], [33.8, 1]], hand: [[0, 'fist'], [17.55, 'palm'], [18.6, 'fist'], [19.05, 'palm'], [19.62, 'fist'], [28.4, 'palm'], [29.5, 'fist'], [36.1, 'thumb']] };
const RS = t => ({ who: 'G', ...exprB(RX.expr, t), eyeGlow: track(RX.glow, t), dmg: track(RX.dmg, t), hand: 'fist', sweat: t > 34.6 && t < 37, num7: clamp((raAt(t) - 0.4) * 1.5, 0, 1) });
const MS = t => ({ who: 'E', ...exprB(MX.expr, t), eyeGlow: track(MX.glow, t), xglow: track(MX.xg, t), dmg: track(MX.dmg, t), hand: step(MX.hand, t, 'fist'), cannon: t > 11.4 && t < 15.6, cannonFn: (c, hn, el) => $.armCannon(c, hn, el, 0.85, t, t > T6.GAT0 && t < T6.GAT1 ? 1 : 0, t > T6.CANNON ? 1 : 0) });
const raAt = t => track([[0, 0], [23.65, 0], [24.3, 1.1], [26.6, 1.0], [27.3, 0.55], [29.5, 0.9], [33.2, 1.3], [34.6, 0.4], [36, 0.15]], t);
const maAt = t => track([[0, 0], [27.6, 0], [28.0, 0.9], [33.2, 1.3], [33.75, 0]], t);
const pantAmt = t => track([[0, 0], [34.6, 0], [35.0, 1.4], [36.9, 1.4], [37.3, 0.3]], t);
const fighterR = (t) => memo('R', t, () => { const S = motion(R, t, 1, rOverride, pantAmt(t)); return { S, J: solve(S) }; });
const fighterM = (t) => memo('M', t, () => { const S = motion(M, t, 2, muskOverride, 0); return { S, J: solve(S) }; });

// ======================= CAMERA =======================
const CU = (fn, j, tt, o) => { const p = fn(tt).J[j]; return [p[0] + o[0], p[1] + o[1]]; };
const CAM = [
  C(2.0, -200, -330, 1.3, 's'), C(2.95, -200, -360, 1.38),
  C(3.0, 1250, -420, 0.9, 's'), C(3.32, 720, -430, 0.88, 'o'), C(4.45, 660, -440, 0.92),
  C(4.5, -330, -300, 1.35, 's'), C(5.5, -300, -300, 1.48), C(5.57, -60, -320, 1.2, 's'), C(6.42, 560, -260, 1.3), C(6.62, 640, -300, 1.38),
  C(6.7, 420, -400, 0.85, 's'), C(7.2, 200, -400, 0.85), C(7.9, 300, -600, 0.88), C(8.35, 420, -800, 0.95), C(8.5, 520, -520, 0.74, 's'), C(9.2, 450, -400, 0.8), C(9.95, 400, -400, 0.85),
  C(10.0, 560, -250, 1.35, 's'), C(11.2, 560, -260, 1.5), C(11.25, ...CU(t => fighterM(t), 'hF', 11.32, [0, 0]), 3.4, 's'), C(11.48, ...CU(t => fighterM(t), 'hF', 11.32, [0, 0]), 3.8),
  C(11.5, 300, -400, 0.8, 's'), C(12.55, 200, -400, 0.82), C(12.6, -210, -330, 1.25, 's'), C(13.45, -250, -330, 1.32),
  C(13.5, -300, -290, 1.4, 's'), C(15.0, -290, -300, 1.5), C(15.06, 150, -380, 0.85, 's'), C(15.45, 300, -400, 0.85),
  C(15.5, 220, -400, 0.9, 's'), C(17.45, 460, -400, 0.95),
  C(17.5, 520, -230, 1.2, 's'), C(18.9, 500, -250, 1.28),
  C(19.0, 610, -330, 1.4, 's'), C(19.55, 610, -330, 1.52), C(19.6, 330, -560, 0.8, 's'), C(20.0, 320, -460, 0.82), C(20.45, 330, -450, 0.84),
  C(20.5, 330, -150, 1.2, 's'), C(22.05, 330, -150, 1.42),
  C(23.5, 300, -260, 1.35, 's'), C(25.4, 300, -350, 1.2),
  C(25.5, 450, -560, 0.75, 's'), C(26.15, 420, -450, 0.8), C(27.4, 540, -420, 0.85),
  C(27.5, 830, -300, 1.3, 's'), C(28.95, 830, -480, 1.12),
  C(29.5, 470, -400, 0.85, 's'), C(30.45, 470, -400, 0.88),
  C(30.5, 130, -330, 1.38, 's'), C(31.65, 140, -330, 1.55),
  C(31.7, 840, -560, 1.42, 's'), C(32.45, 840, -560, 1.58),
  C(32.5, 470, -420, 0.86, 's'), C(33.2, 470, -420, 0.86), C(33.75, 640, -460, 0.9), C(34.3, 800, -360, 0.86),
  C(34.5, 760, -360, 0.85, 's'), C(35.95, 730, -380, 0.9),
  C(36.0, 1110, -110, 1.3, 's'), C(36.65, 1110, -120, 1.36), C(36.7, 1165, -70, 2.3, 's'), C(37.25, 1165, -70, 2.5),
  C(37.3, 650, -700, 0.8, 's'), C(38.75, 650, -900, 0.72),
];
const SHAKE = [[3.6, 10, 0.3], [5.56, 8, 0.2], [6.5, 26, 0.5], [7.15, 10, 0.3], [8.8, 55, 1.1], [11.3, 6, 0.2], [12.95, 8, 0.25], [15.3, 20, 0.4], [15.9, 8, 0.15], [16.1, 8, 0.15], [16.3, 10, 0.15], [16.82, 12, 0.2], [17.05, 16, 0.25],
  [17.95, 24, 0.4], [20.0, 70, 1.2], [23.6, 30, 0.6], [24.3, 6, 1.4], [26.15, 65, 1.1], [26.5, 14, 0.3], [29.65, 20, 0.5], [29.7, 6, 3.5], [32.2, 22, 0.4], [33.2, 80, 0.8], [33.75, 50, 0.5], [34.3, 70, 1.2]];
const FLASH = [[5.56, 0.3, 0.15, '255,220,150'], [6.5, 0.5, 0.25, '255,230,180'], [8.8, 0.7, 0.4, '255,210,140'], [15.3, 0.5, 0.25, '255,230,120'], [17.95, 0.5, 0.3, '170,255,160'], [20.0, 0.6, 0.35, '200,255,180'], [23.6, 0.5, 0.35, '255,170,60'],
  [26.15, 0.5, 0.3, '255,210,90'], [29.65, 0.4, 0.3], [33.2, 1, 0.22], [34.3, 0.7, 0.4, '255,220,170']];
const IMPACT = [6.5, 8.8, 15.3, 17.95, 20.0, 26.15, 29.65, 33.2, 33.75, 34.3];
// impact frames sit on the first frames of the hitstop at that story time (output frames)
const IFMAP = { 6.5: ['inv', 6], 20.0: ['green', 6], 26.15: ['bw', 6], 33.75: ['spark', 10] };
const HSAMP = { 6.5: 18, 8.8: 30, 15.3: 16, 15.9: 8, 16.1: 8, 16.3: 8, 16.82: 10, 17.05: 12, 17.95: 18, 20.0: 30, 26.15: 26, 33.75: 34, 34.3: 30 };
const GOLD = '255,170,40', CYAN = '80,220,255', MONEY = '120,255,140';
const DECALS = [{ t: 8.8, x: 560, s: 1.2, seed: 1 }, { t: 20.0, x: 300, s: 1.1, seed: 2 }, { t: 26.15, x: 300, s: 1.6, seed: 3 }, { t: 34.3, x: 1000, s: 1.8, seed: 4 }];
const FISS = [[8.8, 560, 1.0, 1, GOLD], [20.0, 300, 0.9, 2, MONEY, 0.5], [23.6, 300, 1.2, 3, GOLD, 1.1], [26.15, 300, 1.6, 4, GOLD], [29.7, 300, 0.9, 5, GOLD, 1.0], [29.7, 840, 0.9, 6, CYAN, 1.0], [34.3, 1000, 2.0, 7, '255,235,200']];
const ROCKS = [[8.8, 560, 1.0, 1, 16, 'fling', GOLD], [20.0, 300, 0.9, 2, 12, 'fling', MONEY], [23.6, 300, 1.1, 3, 16, 'lift', GOLD, 700, 1.9], [26.15, 300, 1.3, 4, 18, 'fling', GOLD], [29.7, 470, 1.3, 5, 20, 'lift', '255,240,200', 900, 3.4], [34.3, 1000, 1.5, 6, 22, 'fling', '255,230,200']];
const KEY = { R: (t) => fighterR(t), M: (t) => fighterM(t) };
const HITS = [[15.9, 'R', 'hF', 0.45, CYAN], [16.1, 'R', 'hB', 0.35, '255,255,255'], [16.3, 'R', 'hF', 0.5, CYAN], [16.82, 'M', 'hF', 0.6, CYAN], [17.05, 'R', 'kF', 0.8, GOLD]];
const SLAMS = [[8.8, 560, 1.0, '255,210,150'], [20.0, 300, 1.0, '170,255,160'], [26.15, 300, 1.7, '255,200,90'], [34.3, 1000, 1.6, '255,255,255'], [9.1, 150, 0.3, '200,200,255'], [34.45, 700, 0.35, '220,220,255']];
const DUSTS = [[3.6, 760, 1.0, 1], [7.15, 560, 0.6, 2], [8.8, 560, 1.6, 3], [9.1, 150, 0.6, 4], [12.25, -80, 0.5, 5], [12.95, -300, 0.6, 6], [20.0, 300, 1.4, 7], [26.15, 300, 2.0, 8], [26.5, 820, 0.8, 9], [34.3, 1000, 1.2, 10], [34.45, 700, 0.7, 11]];
const CRATERS = [[8.8, 560, 1.0, 1], [20.0, 300, 0.8, 2], [26.15, 300, 1.4, 3], [34.3, 1000, 1.8, 4]];
const TRAILS = [[5.5, 5.62, 'R', 'fF', '255,210,120'], [8.38, 8.5, 'R', 'fF', '255,190,80'], [15.0, 15.12, 'R', 'fF', '255,190,80'], [15.85, 15.95, 'R', 'hF', '255,230,180'], [16.05, 16.15, 'R', 'hB', '255,230,180'], [16.25, 16.35, 'R', 'hF', '255,230,180'],
  [16.5, 16.6, 'R', 'fF', '255,230,180'], [16.77, 16.87, 'M', 'hF', '120,230,255'], [17.0, 17.1, 'R', 'kF', '255,190,80'], [17.72, 17.84, 'R', 'fF', '255,170,60'], [33.6, 33.78, 'R', 'fF', '255,170,60']];
const SMOKES = [[300, 20.0, 21.6, 1, 0.8], [1000, 34.3, 35.6, 1.3, 0.5]];
const GSMOKE = [[20.0, 300, 1.0], [23.6, 300, 1.0], [26.15, 300, 1.6], [33.2, 470, 1.6], [34.3, 1000, 1.1]];
const SPEED = [[3.0, 3.35, 0.8, '160,230,255'], [5.56, 5.9, 0.7, '255,230,180'], [7.2, 7.7, 0.6, '255,255,255'], [8.45, 8.8, 1, '255,220,150'], [11.3, 11.5, 0.8, '160,240,255'], [15.55, 15.8, 0.9, '255,230,180'], [23.6, 25.4, 0.6, '255,200,100'], [26.15, 26.6, 1, '255,240,200'], [29.65, 33.2, 0.45, '255,255,255'], [33.25, 33.75, 1, '255,255,255']];
const FLARES = [[6.5, 'win', 0.9, '255,230,180', 0.5], [8.8, [560, -60], 1.2, '255,200,120', 0.7], [20.0, [300, -150], 1.0, '170,255,160', 0.6], [26.15, [300, -60], 1.6, '255,200,90', 0.8], [33.2, 'cl', 2.0, '255,255,255', 0.8], [34.3, [1000, -60], 1.6, '255,230,200', 0.8]];
const RINGS = [[6.5, 'win', 0.8, 0.45], [8.8, [560, -60], 1.3, 0.6], [15.3, 'can', 0.7, 0.4], [17.95, [460, -160], 0.9, 0.45], [20.0, [300, -60], 1.4, 0.6], [26.15, [300, -60], 2.4, 0.9], [26.25, [300, -60], 1.6, 0.6], [29.68, 'cl', 1.2, 0.5], [33.2, 'cl', 2.4, 0.8], [33.75, 'big', 1.4, 0.5], [34.3, [1000, -60], 2.0, 0.8]];
const DUTCH = { 2.0: -0.04, 4.5: -0.045, 10.0: 0.035, 12.6: 0.04, 13.5: -0.05, 17.5: 0.05, 19.0: -0.04, 20.5: 0.06, 23.5: -0.06, 27.5: 0.05, 30.5: 0.06, 31.7: -0.06, 36.0: 0.05, 36.7: -0.06, 37.3: -0.05 };
const POI = [[5.57, 6.6, -200, -500, 760, 0], [7.6, 8.5, 150, -1100, 600, -400], [8.45, 8.8, 300, -1000, 700, 0], [11.6, 13.4, -400, -500, 650, 0], [29.5, 30.5, 0, -600, 950, 0], [32.5, 34.4, 0, -700, 1100, 0], [37.3, 38.8, 500, -1700, 1300, 0]];
const SPECIAL = [[0, 0.6, 'ff'], [0.6, 2.0, 'hook'], [22.1, 23.5, 'ecu'], [29.0, 29.5, 'split'], [38.8, 99, 'end']];
const CUTS = CAM.filter(c => c[2] === 's').map(c => c[0]);
const BOUNDS = [...CUTS.map(s2o), ...SEG_BOUNDS, ...SPECIAL.map(s => s2o(s[0]))].sort((a, b) => a - b);
export function subT(tf, o) { let t = Math.max(0, tf + o); for (const b of BOUNDS) { if (tf < b && t >= b) t = b - 1e-4; if (t < b && tf >= b) t = b; } return t; }
const shotOf = t => { let s = 2.0; for (const c of CUTS) if (c <= t + 1e-9) s = c; return s; };
function subjects(t) { const o = []; if (t >= 2.0) { o.push(bboxJ(fighterR(t).J)); if (t >= 3.0) o.push(bboxJ(fighterM(t).J)); }
  const tr = truckAt(t); if (tr.show) o.push([tr.x - 360 * TRUCK_S, tr.y - 270, tr.x + 360 * TRUCK_S, tr.y + 10, 0.3]);
  for (const [a, b, x0, y0, x1, y1] of POI) if (t >= a && t <= b) o.push([x0, y0, x1, y1, 0]); return o; }
function camRaw(t) {
  const c = track(CAM, t), z1 = c[2] * 1.8; let x = c[0], y = c[1], z = z1;
  if (c[2] >= 1.157) return { x, y, z: c[2] * 1.34 * 1.12 };
  const vx0 = c[0] - 540 / z1, vx1 = c[0] + 540 / z1, vy0 = c[1] - 1150 / z1, vy1 = c[1] + 770 / z1;
  let U = null; for (const b of subjects(t)) { const ix = Math.max(0, Math.min(b[2], vx1) - Math.max(b[0], vx0)), iy = Math.max(0, Math.min(b[3], vy1) - Math.max(b[1], vy0)); const fr = ix * iy / ((b[2] - b[0]) * (b[3] - b[1]));
    if (fr > (b[4] != null ? b[4] : 0.02)) U = U ? [Math.min(U[0], b[0]), Math.min(U[1], b[1]), Math.max(U[2], b[2]), Math.max(U[3], b[3])] : b.slice(0, 4); }
  if (!U) return { x, y, z: z1 * 1.12 };
  const zf = Math.min((SAFE[2] - SAFE[0]) / (U[2] - U[0]), (SAFE[3] - SAFE[1]) / (U[3] - U[1]));
  z = clamp(Math.min(z1 * 1.45, zf), z1 * 0.75, 3.4);
  const ux = (U[0] + U[2]) / 2, uy = (U[1] + U[3]) / 2; x = lerp(x, ux, 0.55); y = lerp(y, uy + 120 / z, 0.45);
  const xlo = U[2] - (SAFE[2] - 540) / z, xhi = U[0] + (540 - SAFE[0]) / z; x = xlo > xhi ? (xlo + xhi) / 2 : clamp(x, xlo, xhi);
  const ylo = U[3] - (SAFE[3] - 1150) / z, yhi = U[1] + (1150 - SAFE[1]) / z; y = ylo > yhi ? (ylo + yhi) / 2 : clamp(y, ylo, yhi);
  return { x, y, z };
}
let HSK = 0;
function camAt(t) {
  if (CAMTAG === 'ffw') return { x: 470, y: -430, z: 0.86 * 1.55 * 1.12, q: 0, rot: -0.06 };
  if (CAMTAG === 'low' || CAMTAG === 'pov') { const r = fighterR(t), m = fighterM(T6.BIG), c = m.J.Sp, lo = CAMTAG === 'low';
    const z = lo ? 1.9 : 3.6 + (t - 33.6) * 2, rot = lo ? -0.16 : 0.12; const sx = noise1(TOUT * 40) * HSK, sy = noise1(TOUT * 43 + 3) * HSK;
    return { x: (lo ? c[0] - 60 : c[0]) + sx / z, y: (lo ? c[1] + 40 : c[1] - 10) + sy / z, z, q: HSK, rot }; }
  const s0 = shotOf(t), u = (t - s0) / CDT, n = Math.floor(u), f = u - n; const a = camSmooth(s0 + n * CDT), b = shotOf(s0 + (n + 1) * CDT) === s0 ? camSmooth(s0 + (n + 1) * CDT) : a;
  let x = lerp(a.x, b.x, f), y = lerp(a.y, b.y, f), z = Math.exp(lerp(a.lz, b.lz, f));
  let sx = 0, sy = 0; for (const [t0, A, d] of SHAKE) { if (t < t0 || t > t0 + d) continue; const uu = (t - t0) / d, amp = A * (1 - uu) * (1 - uu); sx += noise1(t * 40 + t0) * amp; sy += noise1(t * 43 + t0 * 3) * amp; }
  sx += noise1(TOUT * 47) * HSK; sy += noise1(TOUT * 51 + 7) * HSK * 0.7;
  let push = 0, roll = 0; for (const ti of IMPACT) { const ag = t - ti; if (ag < -0.12 || ag > 1.2) continue; push += ag < 0 ? -0.025 * Math.sin((ag + 0.12) / 0.12 * Math.PI) : 0.09 * Math.exp(-ag * 5) * (1 - Math.exp(-ag * 60)); if (ag > 0) roll += 0.03 * Math.exp(-ag * 4) * Math.sin(ag * 22); }
  if (CAMTAG === 'hs') push += 0.05;
  z *= 1 + push; const rot = (DUTCH[s0] || 0) + roll + noise1(t * 0.7 + 3) * 0.006;
  return { x: x + sx / z, y: y + sy / z + noise1(t * 0.9) * 3, z, q: Math.hypot(sx, sy), rot };
}
// ======================= PROPS / PATHS =======================
const WIN = () => { const tr = truckAt(T6.WINDOW); return [tr.x - 80 * TRUCK_S, -184 * TRUCK_S]; };
let BREST = null; const ballRest = () => BREST || (BREST = (() => { const f = fighterR(T6.KICK).J.fF; return [f[0] + 10, -24]; })());
function jugBall(t) { const foot = tt => { const f = fighterR(tt).J.fF; return [f[0] + 4, f[1] - 30]; }, J = T6.JUG, Hh = 150;
  if (t < J[0]) { const p = foot(J[0]); const u = clamp((t - (J[0] - 0.3)) / 0.3, 0, 1); return [p[0], p[1] - 4 * Hh * u * (1 - u) * 0.5 - (1 - u) * 100]; }
  for (let i = 0; i < J.length - 1; i++) if (t < J[i + 1]) { const a = foot(J[i]), b = foot(J[i + 1]), u = (t - J[i]) / (J[i + 1] - J[i]); return [lerp(a[0], b[0], u), lerp(a[1], b[1], u) - 4 * Hh * u * (1 - u)]; }
  if (t < T6.FLICK) { const a = foot(J[2]), u = (t - J[2]) / (T6.FLICK - J[2]); return [a[0], a[1] - 4 * 60 * u * (1 - u)]; }
  const a = foot(T6.FLICK), u = (t - T6.FLICK); return [a[0] - 40 * u, a[1] - 1400 * u + 900 * u * u]; }
function kickBall(t) { const a = ballRest(), b = WIN(), u = clamp((t - T6.KICK) / (T6.WINDOW - T6.KICK), 0, 1); const p = mix(a, b, u); return [p[0], p[1] - 260 * Math.sin(u * Math.PI) + 26 * Math.sin(u * 30) * Math.sin(u * Math.PI)]; }
function reboundBall(t) { const a = WIN(), f = fighterR(T6.BIKE).J.fF, b = [f[0] + 20, f[1] - 14], u = clamp((t - T6.WINDOW) / (T6.BIKE - T6.WINDOW), 0, 1); const p = mix(a, b, u); return [p[0], p[1] - 600 * Math.sin(u * Math.PI)]; }
const METP = [560, -50];
function trapCoin(t) { const mh = () => { const m = fighterM(T6.TRAP0).J; return add(m.hF, mul(norm(sub(m.hF, m.eF)), 60)); }, ch = fighterR(T6.TRAP).J.Sp;
  if (t < T6.TRAP) { const u = (t - T6.TRAP0) / (T6.TRAP - T6.TRAP0); return mix(mh(), ch, u); }
  const foot = tt => { const f = fighterR(tt).J.fF; return [f[0] + 4, f[1] - 20]; }, TP = T6.TAPS;
  if (t < TP[0]) { const u = (t - T6.TRAP) / (TP[0] - T6.TRAP), a = ch, b = foot(TP[0]); return [lerp(a[0], b[0], u), lerp(a[1], b[1], u * u)]; }
  for (let i = 0; i < 2; i++) if (t < TP[i + 1]) { const a = foot(TP[i]), b = foot(TP[i + 1]), u = (t - TP[i]) / (TP[i + 1] - TP[i]); return [lerp(a[0], b[0], u), lerp(a[1], b[1], u) - 4 * 130 * u * (1 - u)]; }
  const vf = () => { const f = fighterR(T6.VOLLEY).J.fF; return [f[0] + 14, f[1] - 6]; };
  if (t < T6.VOLLEY) { const a = foot(TP[2]), b = vf(), u = (t - TP[2]) / (T6.VOLLEY - TP[2]); return [lerp(a[0], b[0], u), lerp(a[1], b[1], u) - 4 * 120 * u * (1 - u)]; }
  const tgt = canPos(T6.CANNON), u = clamp((t - T6.VOLLEY) / (T6.CANNON - T6.VOLLEY), 0, 1); return mix(vf(), tgt, u); }
const canPos = t => { const m = fighterM(t).J; return mix(m.eF, m.hF, 0.7); };
const muzzle = t => { const m = fighterM(t).J; return add(m.hF, mul(norm(sub(m.hF, m.eF)), 58)); };
const gatTgt = t => fighterR(Math.max(0, t - 0.14)).J.Sp;
const fkick = t => { const f = fighterR(T6.FKICK).J.fF, a = [f[0] + 20, f[1] - 10], b = [455, -150], u = clamp((t - T6.FKICK) / (T6.WALLHIT - T6.FKICK), 0, 1); return mix(a, b, u); };
const signPos = t => { if (t < T6.DROP) return null; const u = clamp((t - T6.DROP) / (T6.SOLD - T6.DROP), 0, 1); return [330, lerp(-1700, 0, EASE.i(u))]; };
const rollBall = t => { const h = fighterR(21.9).J.hF, u = clamp((t - 21.2) / 0.7, 0, 1), e = EASE.o(u); return [lerp(1100, h[0] + 26, e), -24]; };
const beamR0 = t => { const J = fighterR(t).J; return add(handMid(J), [26, 0]); };
const beamM0 = t => { const J = fighterM(t).J; return add(J.hF, mul(norm(sub(J.hF, J.eF)), 18)); };
const CLX = [[29.65, 470], [30.5, 455], [31.0, 335], [31.7, 300], [32.2, 300], [32.42, 505], [32.6, 470], [33.2, 470]];
function clashAt(t) { const x = track(CLX, t), a = beamR0(t), b = beamM0(t), u = clamp((x - a[0]) / (b[0] - a[0]), 0.05, 0.95); return [x, lerp(a[1], b[1], u) + Math.sin(t * 30) * 4]; }
const dogeAt = t => { const u = clamp((t - T6.DOGE) / (T6.END - T6.DOGE), 0, 1); return [lerp(1700, 980, EASE.o(u)), lerp(-2700, -1480, EASE.o(u))]; };
const ptOf = (p, t) => p === 'win' ? WIN() : p === 'cl' ? clashAt(Math.min(t, 33.2)) : p === 'can' ? canPos(T6.CANNON) : p === 'big' ? fighterM(T6.BIG).J.Sp : p;

// ======================= LIGHTS =======================
function lightsAt(t, r, m) {
  const L = []; const A = (p, rgb, I, Rr = 600) => { if (I > 0.01) L.push({ p, rgb, I, R: Rr }); };
  if (t >= T6.KICK && t < T6.WINDOW) A(kickBall(t), GOLD, 1.1, 600);
  if (t >= T6.BIKE && t < T6.METEOR) A(mix(r.J.fF, METP, (t - T6.BIKE) / (T6.METEOR - T6.BIKE)), GOLD, 1.3, 700);
  const ra = raAt(t), ma = maAt(t); A(r.J.Sp, '255,140,40', ra * 0.8, 520); A(m.J.Sp, '70,200,255', ma * 0.7, 520);
  if (t > T6.GAT0 && t < T6.GAT1) A(muzzle(t), '255,220,90', 0.9, 500);
  if (t > 17.55 && t < T6.WALLHIT) A([460, -160], MONEY, 0.9, 600);
  if (t > T6.BEAM && t < T6.DET) { const c = clashAt(t); A(add(c, [-60, 0]), GOLD, 1.5, 900); A(add(c, [60, 0]), MONEY, 1.4, 900); }
  for (const [t0, x, s, , rgb, sp] of FISS) { const ag = t - t0; if (ag > 0) A([x, -10], rgb, 0.5 * s * clamp(1 - (ag - (sp || 0.35)) / 3.5, 0.15, 1) * clamp(ag / 0.2, 0, 1), 520 * s); }
  for (const [t0, p, rgb, s, d] of [[T6.METEOR, METP, '255,200,120', 1.3, 1.0], [T6.DET, 'cl', '255,255,255', 2.0, 0.6], [T6.CRATER, [1000, -60], '255,230,200', 1.8, 1.4], [T6.SIUU, [300, -60], GOLD, 1.6, 1.0], [T6.WALLHIT, [460, -160], MONEY, 1.0, 0.6]]) { const ag = t - t0; if (ag >= 0 && ag < d) A(ptOf(p, t0), rgb, s * 1.6 * Math.pow(1 - ag / d, 2), 700 * s); }
  const tr = truckAt(t); if (tr.show && tr.lights > 0) A([tr.x - 330, -130], '220,240,255', 0.8 * tr.lights, 700);
  if (t > T6.DOGE) A(dogeAt(t), '255,190,60', 1.2 * clamp((t - T6.DOGE) / 0.6, 0, 1), 1400);
  return L;
}
function hitPulse(who, t) { let a = 0; for (const [th, w, key, s] of HITS) { if (w === who) continue; const ag = t - th; if (ag >= 0 && ag < 0.5) a += s * Math.exp(-ag * 9) * Math.cos(ag * 38); } for (const th of IMPACT) { const ag = t - th; if (ag >= 0 && ag < 0.5) a += 0.5 * Math.exp(-ag * 9) * Math.cos(ag * 38); } return clamp(a, -0.6, 0.9); }

// ======================= RENDER =======================
export function render(ctx, tOut) {
  TOUT = tOut; const [t, cam, seg] = o2sx(tOut); CAMTAG = cam; SEGNOW = seg;
  HSK = cam === 'hs' ? (HSAMP[seg.a] || 14) * Math.pow(1 - (tOut - seg.o0) / (seg.o1 - seg.o0), 1.5) : (cam === 'low' || cam === 'pov') ? 10 : 0;
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  if (t < T6.HOOK0) return flashForward(ctx, t);
  if (t < T6.HOOK1) return hook(ctx, (t - T6.HOOK0) * 2.3 / (T6.HOOK1 - T6.HOOK0));
  if (t >= T6.END) return endCard(ctx, 44.45 + (t - T6.END) * 2.2);
  if (t >= T6.ECU0 && t < T6.ECU1) return ecuShot(ctx, t);
  if (t >= T6.SPLIT0 && t < T6.SPLIT1) { splitEyes(ctx, 41.9 + (t - T6.SPLIT0) * 1.1); splitTexts(ctx, t); return; }
  fight(ctx, t);
  if (cam === 'hs' && IFMAP[seg.a]) { const [mode, n] = IFMAP[seg.a], fi = (tOut - seg.o0) * 60; if (fi < n) impactFX(ctx, mode, fi / n, t); }
  texts(ctx, t); grain(ctx, t);
}
function impactFX(ctx, mode, u, t) {
  if (mode === 'spark') { const sp = w2s(CAMNOW, fighterM(T6.BIG).J.Sp); $.sparkGrowth(ctx, sp, u); return; }
  if (mode === 'green') { F.impactFrame(ctx, 'bw'); ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = 'rgb(80,230,110)'; ctx.fillRect(0, 0, W, H); ctx.restore(); return; }
  F.impactFrame(ctx, mode);
}
function fight(ctx, t) {
  const cam = camAt(t), tb = t;
  const S = new DOMMatrix().translate(W / 2, H / 2).rotate(cam.rot * 180 / Math.PI).translate(-W / 2, -H / 2);
  const Mx = S.translate(AX, AY).scale(cam.z, cam.z).translate(-cam.x, -cam.y);
  CAMNOW = { ...cam, S, M: Mx };
  const r = fighterR(tb), m = fighterM(tb);
  const LS = lightsAt(t, r, m);
  const tints = [['255,90,30', track([[23.6, 0], [24.4, 0.75], [27.5, 0.4], [29.6, 0.5], [33.2, 0.6], [34.6, 0.3]], t)], ['60,200,255', track([[27.6, 0], [28.2, 0.5], [33.2, 0.5], [34, 0.1]], t)]];
  const ENV = { decals: DECALS, tints, lights: LS, M: Mx, quake: cam.q * 0.9 + (t > 29.7 && t < 33.2 ? 7 : 0) + (t > 23.6 && t < 25 ? 5 : 0), fires: track([[8.8, 0], [9.4, 0.25], [26.15, 0.3], [26.8, 0.6], [34.3, 0.7], [35, 0.9]], t), dark: t > 37.3 ? 0.08 * clamp((t - 37.3) / 1, 0, 1) : 0, slams: SLAMS }; ENV.blow = blowAt(t);
  skyLayer(ctx, cam, t, S, Mx, ENV, r, m, LS);
  ctx.setTransform(S); ENV.groundOnly = true; drawCity(ctx, cam, t, ENV);
  groundGrade(ctx, Mx, cam, t, r, m);
  ctx.setTransform(Mx);
  const shadow = (x, y, s = 1, a = 1) => { const h = clamp(-(y + 186) / 700, 0, 1); ctx.fillStyle = rg(ctx, x, 12, 0, 120 * s * (1 - h * 0.5), [[0, `rgba(0,0,0,${0.55 * (1 - h) * a})`], [1, 'rgba(0,0,0,0)']]); ctx.save(); ctx.translate(x, 12); ctx.scale(1, 0.16); ctx.translate(-x, -12); ctx.beginPath(); ctx.arc(x, 12, 120 * s * (1 - h * 0.5), 0, TAU); ctx.fill(); ctx.restore(); };
  F.trench(ctx, ballRest()[0], 700, clamp((t - T6.KICK) / 0.9, 0, 1), t - T6.KICK, GOLD, 11);
  if (t > T6.BEAM) { F.trench(ctx, 120, 470, clamp((t - T6.BEAM) / 0.3, 0, 1), t - T6.BEAM, GOLD, 12); }
  for (const [t0, x, s, seed, rgb, sp] of FISS) if (t >= t0) F.fissures(ctx, x, t - t0, s, seed, rgb, 3.5, sp || 0.35, 9);
  for (const [t0, x, s, seed] of CRATERS) if (t >= t0) F.crater(ctx, x, t - t0, s, seed);
  // truck + lightning drift trail
  const tr = truckAt(t); if (tr.show) { shadow(tr.x, 0, 3.2); if (t < 4.0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < 3; i++) F.bolt(ctx, tr.x + 300, -20 - i * 40, tr.x + 1100, -30 - i * 60, i + Math.floor(t * 30) * 3, 4, '80,220,255', '230,255,255', 0.25); ctx.restore(); }
    F.cybertruck(ctx, tr.x, tr.y, TRUCK_S, -1, t, tr); if (t > T6.TRUCK0 && t < T6.TRUCK1 + 0.3) { tireSmoke(ctx, tr, t); for (const wx of [-205, 212]) F.sparks(ctx, tr.x - wx * TRUCK_S, -6, (t - 3) % 0.25, 14, Math.floor(t * 4) + wx, '160,230,255', 900, 900, 0.9); } }
  // auras
  const ra = raAt(t), ma = maAt(t);
  soft(ctx, Mx, (o) => { if (ra > 0) F.aura(o, r.J, t, ra, '255,150,30', 1.15); if (ma > 0) F.aura(o, m.J, t, ma, '70,210,255', 1.15); for (const l of LS) if (l.I > 0.3) glow(o, l.p[0], l.p[1], l.R * 0.6, l.rgb, Math.min(0.5, l.I * 0.18)); });
  if (ra > 0.05) F.flameAura(ctx, r.J, t, ra, 'gold', 1);
  if (ma > 0.05) F.flameAura(ctx, m.J, t, ma * 0.8, 'cyan', 2);
  for (const [t0, x, s, seed, n, mode, rgb, span, dur] of ROCKS) F.rocks(ctx, x, t - t0, s, seed, n, mode, rgb, span || 500, dur || 2.5);
  // cash wall behind/with Musk side
  if (t > T6.WALL0 && t < T6.WALLHIT) $.cashWall(ctx, 460, (t - T6.WALL0) / 0.15, t, 150, 330);
  // ghosts / afterimages: step-over mirage (golden copies), Musk predictive cyan ghosts
  if (t >= 15.55 && t <= 15.85) for (let i = 1; i <= 5; i++) drawGhost(ctx, fighterR(tb - i * 0.035).J, '255,200,80', 0.13 * (1 - i / 6));
  if (t >= 15.8 && t <= 16.7) for (let i = 1; i <= 2; i++) drawGhost(ctx, fighterM(tb + i * 0.08).J, '90,220,255', 0.1);
  if (t >= 33.25 && t <= 33.75) for (let i = 1; i <= 4; i++) drawGhost(ctx, fighterR(tb - i * 0.03).J, '255,150,40', 0.12 * (1 - i / 5));
  for (const [a, b, who, key, rgb] of TRAILS) if (t >= a && t <= b) F.trail(ctx, trailPts(KEY[who], tb, key, 9), 26, rgb);
  // fighters
  shadow(r.S.x, r.S.y); if (t > 3) shadow(m.S.x, m.S.y);
  let rJ = r.J; if (t > 29.65 && t < 33.2) rJ = jitterJ(rJ, t, 2.5); let mJ = m.J; if (t > 29.65 && t < 33.2) mJ = jitterJ(mJ, t + 3, 2.5);
  const hpR = hitPulse('R', t), hpM = hitPulse('M', t), litR = litFor(rJ, LS), litM = litFor(mJ, LS);
  const spinU = clamp((tb - T6.SPIN) / 0.33, 0, 1), rSpin = spinU > 0 && spinU < 1 ? Math.cos(EASE.io(spinU) * TAU) : null;
  const rSt = { ...RS(t), spinX: rSpin, vel: r.S.vel, lag: r.S.lag, ss: r.S.ss, smear: smearOf(fighterR, tb), rim: litR.rim, rimA: litR.rimA, wind: clamp(-r.S.lag[0] * r.S.fc * 0.03, -1, 2.5) + Math.sin(t * 3.1) * 0.12, hsx: 1 + hpR * 0.18, mo: mouthOpen('R', t) };
  const mSt = { ...MS(t), vel: m.S.vel, lag: m.S.lag, ss: m.S.ss, smear: smearOf(fighterM, tb), rim: litM.rim, rimA: litM.rimA, wind: clamp(-m.S.lag[0] * m.S.fc * 0.03, -1, 2.5) + Math.sin(t * 3.3) * 0.12, hsx: 1 + hpM * 0.18, mo: mouthOpen('M', t) };
  const dR = () => litDraw(ctx, Mx, litR, bboxJ(rJ), c => drawFighter(c, rJ, rSt, t)), dM = () => { if (t >= 3.0) litDraw(ctx, Mx, litM, bboxJ(mJ), c => drawFighter(c, mJ, mSt, t)); };
  const mFirst = (t > 8.3 && t < 8.9) || (t > 33.3 && t < 34.0);
  if (mFirst) dM(); dR(); if (!mFirst) dM();
  setShade(MOON.shd); if (window.STOPA) return;
  // ---------- PROPS ----------
  if (t >= 2.0 && t < 3.0) { const b = jugBall(t); F.football(ctx, b[0], b[1], 24, t, 1, 8); }
  if (t >= 4.3 && t < T6.KICK) { const b = ballRest(), g = clamp((t - 5.0) / 0.5, 0, 1); if (g > 0) F.flameBall(ctx, b[0], b[1], 24, t, 0, -1, g); F.football(ctx, b[0], b[1], 24, t, 1, 0); }
  if (t >= T6.KICK && t < T6.WINDOW) { const p = kickBall(t), q = kickBall(t - 0.02); F.fireBall(ctx, p[0], p[1], 34, t, p[0] - q[0], p[1] - q[1]); }
  if (t >= T6.WINDOW && t < T6.BIKE) { const p = reboundBall(t); F.football(ctx, p[0], p[1], 24, t, 1, 14); const ag = t - T6.WINDOW; if (ag < 0.6) { F.glassShards(ctx, WIN()[0], WIN()[1], ag, 21, 26, 0.8); F.impact(ctx, WIN()[0], WIN()[1], ag, 1.0, GOLD, 22); } }
  if (t >= T6.BIKE && t < T6.METEOR + 0.02) { const q = fighterR(T6.BIKE).J.fF, u = clamp((t - T6.BIKE) / (T6.METEOR - T6.BIKE), 0, 1); comet(ctx, mix(q, METP, EASE.i(u)), sub(METP, q), 56, t); }
  if (t > 3.8 && t < 4.4) { const h = m.J.hF, u = (t - 3.85) / 0.5; $.coin(ctx, h[0], h[1] - 18 - 4 * 170 * clamp(u, 0, 1) * (1 - clamp(u, 0, 1)), 12, t * 24); }
  if (t > T6.GAT0 && t < T6.GAT1 + 0.5) { $.coinStream(ctx, muzzle(t), gatTgt(t), t, T6.GAT0, T6.GAT1, 16, 2, 13); $.coinHits(ctx, add(gatTgt(t), [-60, 60]), t, T6.GAT0, T6.GAT1, 16, 2); }
  if (t > T6.TRAP0 && t < T6.CANNON) { const p = trapCoin(t); if (t > T6.VOLLEY) F.fireBall(ctx, p[0], p[1], 22, t, -1, 0); $.coin(ctx, p[0], p[1], 15, t * 20); }
  { const a = t - T6.TRAP; if (a > 0 && a < 0.4) F.impact(ctx, ...fighterR(T6.TRAP).J.Sp, a, 0.35, '255,220,120', 41); }
  { const a = t - T6.CANNON; if (a >= 0 && a < 1.4) { const p = canPos(T6.CANNON); F.impact(ctx, p[0], p[1], a, 1.0, GOLD, 42); F.sparks(ctx, p[0], p[1], a, 30, 43, '255,220,120', 900, 900, 1); $.coinBurst(ctx, p[0], p[1], a, 16, 3, 700, 11); } }
  if (t > 17.6 && t < T6.FKICK) { const f = r.J.fF; F.fireBall(ctx, f[0] + 20, f[1] - 10, 30 * EASE.o(clamp((t - 17.6) / 0.15, 0, 1)), t, 0, 1); }
  if (t >= T6.FKICK && t < T6.WALLHIT) { const p = fkick(t); F.fireBall(ctx, p[0], p[1], 32, t, 1, 0); }
  { const a = t - T6.WALLHIT; if (a >= 0 && a < 2.2) { $.billStorm(ctx, 460, -160, a, 60, 5, 1300, 1.5, 2.2); if (a < 0.8) F.impact(ctx, 460, -160, a, 1.2, MONEY, 44); } }
  if (t > 19.0 && t < T6.DROP) $.contract(ctx, add(m.J.hF, [-24, -10]), 0.9, t, clamp((t - T6.SIGN0) / (T6.SIGN1 - T6.SIGN0), 0, 1));
  { const sp = signPos(t); if (sp && t < 23.62) { const sq = t > T6.SOLD ? 1 + 0.06 * Math.exp(-(t - T6.SOLD) * 12) * Math.cos((t - T6.SOLD) * 50) : 1; $.soldSign(ctx, sp[0] + 60, sp[1], 0.75 * sq, t > T6.SOLD ? -0.06 : 0, t > 23.4 ? 1 : 0, 110); } }
  if (t > T6.SOLD && t < 23.0) $.billsDrift(ctx, t, 330, -400, 1200, 900, 18, 9, 1.2, clamp((t - T6.SOLD) / 0.4, 0, 1) * clamp((23.0 - t) / 0.4, 0, 1));
  $.signBurst(ctx, 390, -200, t - 23.62, 4);
  if (t > 21.2 && t < 23.62) { const b = rollBall(t); F.football(ctx, b[0], b[1], 24, t, 1, 10); }
  if (t > T6.CANDLE0 && t < 29.6) $.candleLine(ctx, add(m.J.hF, [-6, -10]), clamp((t - T6.CANDLE0) / (T6.CANDLE1 - T6.CANDLE0), 0, 1), t, 0.9);
  if (t >= T6.BEAM - 0.1 && t < T6.DET) { const c = clashAt(t), g = EASE.oo(clamp((t - (T6.BEAM - 0.1)) / 0.12, 0, 1)), a = beamR0(t), b = beamM0(t), w = 46 + 6 * Math.sin(t * 18);
    $.toonBeam(ctx, b, mix(b, c, g), w * 0.95, t, '60,220,110', '255,230,90'); $.toonBeam(ctx, a, mix(a, c, g), w, t, '255,120,30', '255,220,90');
    if (g >= 1) { glow(ctx, c[0], c[1], 200, '255,255,255', 0.4); F.rocket(ctx, c[0] + 40, c[1], Math.PI, 0.22, t, 0); F.fireBall(ctx, c[0] - 36, c[1], 40, t, 1, 0); F.football(ctx, c[0] - 36, c[1], 30, t, 1, 20); F.clashWaves(ctx, c[0], c[1], t - T6.BEAM); for (let i = 0; i < 4; i++) F.bolt(ctx, c[0], c[1], c[0] + (hash(i + Math.floor(t * 20)) - 0.5) * 600, c[1] + (hash(i * 5 + Math.floor(t * 20)) - 0.5) * 600, i + Math.floor(t * 30), 4, i % 2 ? '120,255,140' : '255,170,40', '255,255,255');
      F.sparks(ctx, c[0], c[1], (t - T6.BEAM) % 0.5, 30, Math.floor((t - T6.BEAM) * 2) + 90, '255,240,200', 1300, 300, 1.1); } }
  F.bigBoom(ctx, ...clashAt(T6.DET), t - T6.DET, 1.5, '255,240,220', 91, 0.7);
  { const a = t - T6.BIG; if (a >= 0 && a < 1.2) { const p = fighterM(T6.BIG).J.Sp; F.impact(ctx, p[0], p[1], a, 1.8, GOLD, 92); F.sparks(ctx, p[0], p[1], a, 50, 93, '255,220,150', 1500, 700, 1.4); $.billStorm(ctx, p[0], p[1], a, 30, 7, 1100, 1.3, 2); } }
  F.bigBoom(ctx, 1000, -60, t - T6.CRATER, 1.3, '255,230,200', 94, 0.9);
  F.bigBoom(ctx, METP[0], METP[1], t - T6.METEOR, 1.2, '255,200,120', 95, 1.1);
  if (t > 33.25 && t < 33.9) dR();
  if (t > 34.3 && t < 37.4) $.billsDrift(ctx, t, 1000, -350, 900, 800, 12, 11, 1.2, clamp((t - 34.5) / 0.5, 0, 1));
  if (t > 36.2 && t < 36.9) { const a = t - 36.25; if (a > 0 && a < 0.35) { const h = m.J.hF; ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, h[0], h[1] - 20, 60, '255,255,255', 1 - a / 0.35); ctx.restore(); } }
  if (t > 15.6 && t < 16.95) { const h = m.J.Hd; $.hud(ctx, add(h, [-14 * m.S.fc, -2]), 0.55, t, clamp((t - 15.6) / 0.1, 0, 1)); }
  // ---------- HITS ----------
  HITS.forEach(([th, who, key, s, rgb], i) => { const age = t - th; if (age < 0 || age > 1.0) return; const p = KEY[who](th).J[key]; F.impact(ctx, p[0], p[1], age, s, rgb || '255,255,255', i + 1); F.sparks(ctx, p[0], p[1], age, 18, i + 3, rgb || '255,230,200', 900, 600, s); });
  for (const [t0, x, s, rgb] of SLAMS) F.shockwave(ctx, x, 0, t - t0, s, rgb, 0.9);
  if (t > T6.SIUU && t < T6.SIUU + 1.2) { const a = t - T6.SIUU; ctx.save(); ctx.translate(300, -20); ctx.scale(1, 0.3); ctx.strokeStyle = `rgba(255,210,80,${1 - a / 1.2})`; ctx.lineWidth = 40 * (1 - a / 1.2) + 6; ctx.beginPath(); ctx.arc(0, 0, 80 + 2400 * EASE.o(a / 1.2), 0, TAU); ctx.stroke(); ctx.lineWidth = 10; ctx.strokeStyle = `rgba(5,5,10,${0.8 * (1 - a / 1.2)})`; ctx.beginPath(); ctx.arc(0, 0, 60 + 2400 * EASE.o(a / 1.2) + 26, 0, TAU); ctx.stroke(); ctx.restore(); $.billStorm(ctx, 650, -200, a, 30, 13, 1500, 1.3, 1.2); }
  for (const [t0, x, s, seed] of DUSTS) F.dust(ctx, x, 0, t - t0, s, seed);
  for (const [x, t0, t1, s, d] of SMOKES) F.smokeCol(ctx, x, t, t0, t1, s, d);
  F.groundSmoke(ctx, t, GSMOKE, cam);
  if (window.STOPB) return;
  // ---------- SCREEN FX ----------
  ctx.setTransform(S);
  if (t > T6.DOGE) { const p = dogeAt(t), sp = w2s(cam, p); $.dogeMeteor(ctx, sp[0], sp[1], 260 * cam.z, t); }
  if (t > T6.METEOR && t < T6.METEOR + 0.7) fgRocks(ctx, w2s(cam, METP), t - T6.METEOR, 7, '255,180,90');
  if (t > T6.CRATER && t < T6.CRATER + 0.7) fgRocks(ctx, w2s(cam, [1000, -40]), t - T6.CRATER, 17, '255,200,140');
  if (t > 23.6 && t < 25.3) glassRain(ctx, t - 23.6, cam);
  fgRubble(ctx, cam, t);
  for (const [a, b, kk, rgb] of SPEED) if (t >= a && t <= b) F.speedLines(ctx, t, 'radial', kk * (1 - (t - a) / (b - a) * 0.4), rgb);
  for (const [t0, wp, s, rgb, d] of FLARES) { const age = t - t0; if (age < 0 || age > d) continue; const sp = w2s(cam, ptOf(wp, t0)); F.lensFlare(ctx, sp[0], sp[1], s * cam.z, rgb, (1 - age / d)); }
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  for (const [t0, wp, s, d] of RINGS) { const age = t - t0; if (age < 0 || age > d) continue; const sp = w2s(cam, ptOf(wp, t0)); F.distortRing(ctx, sp[0], sp[1], age / d, s * cam.z); }
  if (t > 23.6 && t < 25.4) { const sp = w2s(cam, [300, 0]); F.heatWarp(ctx, sp[1] - 700 * cam.z, sp[1] + 60, 3, t); }
  if (t > T6.BEAM && t < T6.DET) F.heatWarp(ctx, 400, 1500, 2.5, t);
  F.embers(ctx, t, 50, '255,170,60', track([[2, 0.3], [3, 0.1], [8.8, 0.1], [9.2, 0.5], [10.5, 0.15], [23.6, 0.15], [24, 1], [27.5, 0.6], [29.6, 0.8], [33.2, 1], [35, 0.6]], t), 3);
  F.embers(ctx, t, 40, '120,220,255', track([[27.6, 0], [28, 0.7], [33.2, 0.8], [33.8, 0]], t), 7);
  if (window.STOPC) return;
  post(ctx, t, cam, LS, r, m);
}
function post(ctx, t, cam, LS, r, m) {
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  godRays(ctx, cam, LS, t); bloom(ctx, 0.26); grade(ctx, t);
  { let ca = 0; for (const t0 of IMPACT) { const a = t - t0; if (a >= 0 && a < 0.3) ca = Math.max(ca, 1 - a / 0.3); } if (CAMTAG === 'hs') ca = Math.max(ca, 0.6); if (ca > 0.02) chromAb(ctx, 6 * ca); }
  const inIF = CAMTAG === 'hs' && IFMAP[SEGNOW.a] && (TOUT - SEGNOW.o0) * 60 < IFMAP[SEGNOW.a][1];
  for (const [t0, a, d, rgb] of FLASH) { if (t < t0 || t > t0 + d) continue; const u = (t - t0) / d; ctx.fillStyle = `rgba(${rgb || '255,255,255'},${a * (1 - u) * (1 - u) * (inIF ? 0.2 : 1)})`; ctx.fillRect(0, 0, W, H); }
  if (t < 2.2) { ctx.fillStyle = `rgba(255,255,255,${clamp(1 - (t - 2.0) / 0.2, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
  if (t > T6.DOGE) { ctx.fillStyle = `rgba(0,0,10,${0.12 * clamp((t - T6.DOGE) / 0.8, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
  ctx.fillStyle = rg(ctx, W / 2, H / 2, H * 0.38, H * 0.75, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,12,.5)']]); ctx.fillRect(0, 0, W, H);
  if (t > T6.END - 0.12) { ctx.fillStyle = `rgba(0,0,0,${clamp((t - (T6.END - 0.12)) / 0.12, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
}
function texts(ctx, t) {
  const Y = 360, S = (txt, t0, dur, col, gc, size = 120, y = Y) => F.shout(ctx, null, txt, W / 2, y, t - t0, dur, col, gc, size), Cp = (txt, t0, t1, col) => F.caption(ctx, txt, 1500, t - t0, t1 - t0, col);
  Cp('THE GOAT', 2.05, 2.95, '#ffd34a'); Cp('THE BILLIONAIRE', 3.15, 4.45, '#9fe8ff');
  S('KNUCKLEBALL!', 5.3, 1.15, '#fff1b8', 'rgba(255,170,40,1)'); Cp('...not again.', 6.65, 7.2, '#e0f6ff');
  S('BICYCLE METEOR!', 7.85, 1.0, '#ffe6b0', 'rgba(255,150,40,1)');
  S('GOLD-COIN GATLING!', 11.55, 1.25, '#fff4b0', 'rgba(255,200,40,1)'); Cp('CHEST CONTROL.', 13.95, 14.95, '#ffd34a');
  S('CASH SHIELD!', 17.55, 1.0, '#e6ffd8', 'rgba(70,230,110,1)');
  S('SOLD!', 19.92, 1.0, '#ffffff', 'rgba(230,40,50,1)', 230); Cp('PROPERTY OF ELON', 20.25, 21.4, '#b8ffc0');
  S('CR7 MODE', 23.85, 1.4, '#ffffff', 'rgba(255,80,40,1)', 150);
  F.shout(ctx, null, 'SIUUU!!!', W / 2, 340, t - 26.1, 1.0, '#fff4c8', 'rgba(255,170,40,1)', 210);
  Cp('To the moon.', 28.3, 29.0, '#b8ffc0');
  S('STOCK-CHART BEAM', 29.55, 0.95, '#e6ffd8', 'rgba(70,230,110,1)', 100, 330); S('SETE SUPERNOVA', 29.62, 0.88, '#fff1b8', 'rgba(255,120,30,1)', 100, 1440);
}
function splitTexts(ctx, t) { F.shout(ctx, null, 'FINAL CLASH', W / 2, 960, t - 29.05, 0.45, '#ffffff', 'rgba(255,255,255,1)', 130); }
function ecuShot(ctx, t) { // low point -> ECU of Ronaldo's eye opening gold, whisper "Concentra."
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  const u = (t - T6.ECU0) / (T6.ECU1 - T6.ECU0), b = Math.max(Math.exp(-Math.max(0, t - 22.2) * 9), t > 22.6 ? Math.exp(-(t - 22.6) * 9) : 0), z = 4.6 * (1 + u * 0.12 + b * 0.02);
  const open = clamp((t - 22.75) / 0.25, 0, 1), crash = t > 23.2 ? 1 + EASE.oo(clamp((t - 23.2) / 0.1, 0, 1)) * 0.5 : 1;
  ctx.save(); ctx.translate(540 - 42 * z * crash, 980); ctx.scale(z * crash, z * crash); ronaldoHead(ctx, { expr: open > 0.5 ? 'angry' : 'pain', eyeGlow: open, dmg: 0.8, noBlink: true, wind: 0.2 }, t); ctx.restore();
  ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = rg(ctx, 540, 960, 60, 640, [[0, 'rgba(255,255,255,1)'], [0.4, 'rgba(70,45,35,1)'], [1, 'rgba(0,0,0,1)']]); ctx.fillRect(0, 0, W, H); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, 660); ctx.fillRect(0, 1260, W, H); ctx.restore();
  if (open > 0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 540, 975, 300, '255,170,40', 0.5 * open); ctx.restore(); }
  ctx.fillStyle = `rgba(120,0,0,${0.22 * b})`; ctx.fillRect(0, 0, W, H);
  F.caption(ctx, 'Concentra.', 1500, t - 22.6, 0.85, '#ffd34a'); grain(ctx, t);
}
function flashForward(ctx, t) { // 0.6 s cold open: the beam clash, starburst impact frame at 0.3
  CAMTAG = 'ffw'; fight(ctx, 32.25 + t * 0.3); ctx.setTransform(1, 0, 0, 1, 0, 0);
  if (t > 0.28 && t < 0.38) { F.impactFrame(ctx, 'inv'); $.starburst(ctx, [540, 900], t, '0,0,0', 0.8); }
  if (t < 0.03) { ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H); }
  if (t > 0.5) { ctx.fillStyle = `rgba(255,255,255,${clamp((t - 0.5) / 0.1, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
  grain(ctx, t);
}
const GRADE = [[0, [120, 140, 200, 0.0]], [2.0, [90, 120, 200, 0.16]], [5.0, [255, 160, 80, 0.16]], [9.5, [255, 160, 80, 0.16]], [10.0, [40, 170, 220, 0.2]], [17.4, [40, 200, 160, 0.18]], [19.0, [60, 220, 120, 0.2]], [20.5, [120, 130, 160, 0.2]], [23.5, [255, 90, 40, 0.28]], [27.4, [255, 90, 40, 0.24]], [27.6, [40, 200, 255, 0.22]], [29.6, [210, 170, 120, 0.18]], [33.2, [210, 170, 120, 0.18]], [34.5, [140, 140, 170, 0.2]], [37.3, [255, 170, 60, 0.22]]];
const DESAT = [[0, 0], [20.4, 0], [20.6, 0.6], [22.05, 0.6], [22.1, 0], [32.5, 0], [32.55, 0.5], [33.18, 0.5], [33.2, 0]];
const blowAt = t => track([[0, 0], [8.7, 0], [8.85, 0.15], [23.5, 0.15], [23.7, 0.75], [33.2, 0.8], [33.3, 1]], t);
export function init() { initBG(); }
export const DBG = { fighterR, fighterM, truckAt, camAt, clashAt, TL };

