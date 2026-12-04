// ===== core math / timeline =====
export const W = 1080, H = 1920, FPS = 60, DUR = 53;
export const TAU = Math.PI * 2, D2R = Math.PI / 180;
export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const win = (t, a, b) => t >= a && t < b;
export const hash = n => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
export function noise1(x) { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return lerp(hash(i), hash(i + 1), u) * 2 - 1; }
export function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
export const EASE = {
  l: t => t, io: t => t * t * (3 - 2 * t), o: t => 1 - Math.pow(1 - t, 3), i: t => t * t * t, oo: t => 1 - Math.pow(1 - t, 5),
  s: t => (t < 1 ? 0 : 1), back: t => { const c = 1.9; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); },
  ii: t => t * t,
};
// generic keyed track: [[t, v, ease], ...] v number or array
// Catmull-Rom (non-uniform) hermite helper: values a(prev) b c d(next), times ta tb tc td, u in 0..1 between b..c
export function hermite(a, b, c, d, ta, tb, tc, td, u) {
  const dt = tc - tb; const m1 = (ta == null) ? 0 : (c - a) / (tc - ta) * dt * 0.9, m2 = (td == null) ? 0 : (d - b) / (td - tb) * dt * 0.9;
  const u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * b + (u3 - 2 * u2 + u) * m1 + (-2 * u3 + 3 * u2) * c + (u3 - u2) * m2;
}
// generic keyed track: [[t, v, ease], ...] v number or array; ease 'c' = smooth spline through neighbours
export function track(arr, t, def = 0) {
  if (!arr || !arr.length) return def;
  if (t <= arr[0][0]) return arr[0][1];
  if (t >= arr[arr.length - 1][0]) return arr[arr.length - 1][1];
  let i = 0; while (arr[i + 1][0] <= t) i++;
  const [ta, va] = arr[i], [tb, vb, e] = arr[i + 1]; const r = (t - ta) / (tb - ta);
  if (e === 'c' && typeof va !== 'string') {
    const P = arr[i - 1] && arr[i][2] !== 's' ? arr[i - 1] : null, Nn = arr[i + 2] && arr[i + 2][2] !== 's' ? arr[i + 2] : null;
    const f = (x0, x1, x2, x3) => hermite(P ? x0 : x1, x1, x2, Nn ? x3 : x2, P ? P[0] : null, ta, tb, Nn ? Nn[0] : null, r);
    if (Array.isArray(va)) return va.map((v, k) => f(P ? P[1][k] : v, v, vb[k], Nn ? Nn[1][k] : vb[k]));
    return f(P ? P[1] : va, va, vb, Nn ? Nn[1] : vb);
  }
  const u = EASE[e || 'io'](r);
  if (Array.isArray(va)) return va.map((v, k) => lerp(v, vb[k], u));
  if (typeof va !== 'number') return u < 1 ? va : vb;
  return lerp(va, vb, u);
}
export function step(arr, t, def = 0) { let v = def; for (const a of arr) { if (t >= a[0]) v = a[1]; else break; } return v; }
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1]];
export const add = (a, b) => [a[0] + b[0], a[1] + b[1]];
export const mul = (a, k) => [a[0] * k, a[1] * k];
export const len = a => Math.hypot(a[0], a[1]);
export const norm = a => { const l = Math.hypot(a[0], a[1]) || 1; return [a[0] / l, a[1] / l]; };
export const mix = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t)];
export const rot = (v, a) => [v[0] * Math.cos(a) - v[1] * Math.sin(a), v[0] * Math.sin(a) + v[1] * Math.cos(a)];
// two-bone IK: returns mid joint. bend: +1/-1 picks side
export function ik(a, c, l1, l2, bend) {
  let d = sub(c, a); let dl = len(d); const mx = (l1 + l2) * 0.999, mn = Math.abs(l1 - l2) + 1;
  if (dl > mx) { d = mul(norm(d), mx); dl = mx; c = add(a, d); } if (dl < mn) { d = mul(norm(d), mn); dl = mn; c = add(a, d); }
  const x = (l1 * l1 - l2 * l2 + dl * dl) / (2 * dl); const h = Math.sqrt(Math.max(0, l1 * l1 - x * x));
  const u = norm(d), nrm = [-u[1] * bend, u[0] * bend];
  return [add(add(a, mul(u, x)), mul(nrm, h)), c];
}
export function rg(ctx, x, y, r0, r1, stops) { const g = ctx.createRadialGradient(x, y, r0, x, y, r1); for (const s of stops) g.addColorStop(s[0], s[1]); return g; }
export function lg(ctx, x0, y0, x1, y1, stops) { const g = ctx.createLinearGradient(x0, y0, x1, y1); for (const s of stops) g.addColorStop(s[0], s[1]); return g; }
export function glow(ctx, x, y, r, rgb, a = 1) {
  if (r <= 0 || a <= 0) return; const o = ctx.globalCompositeOperation; ctx.globalCompositeOperation = 'lighter';
  ctx.fillStyle = rg(ctx, x, y, 0, r, [[0, `rgba(${rgb},${a})`], [0.3, `rgba(${rgb},${a * 0.45})`], [1, `rgba(${rgb},0)`]]); ctx.fillRect(x - r, y - r, 2 * r, 2 * r); ctx.globalCompositeOperation = o;
}
export function poly(ctx, pts) { ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]); ctx.closePath(); }
export const INK = '#05060c';
// ===== v2 motion helpers =====
// unsharp-mask a sampled curve: p + a*(p - gaussBlur(p)) -> automatic anticipation + overshoot/follow-through
const GK = [-2, -1.5, -1, -0.5, 0, 0.5, 1, 1.5, 2].map(x => [x, Math.exp(-x * x / 2)]); const GKS = GK.reduce((s, k) => s + k[1], 0);
export function unsharp(fn, t, sigma, a) { // fn(t) -> array of numbers
  const p = fn(t); if (a === 0) return p; const acc = new Array(p.length).fill(0);
  for (const [x, w] of GK) { const q = x === 0 ? p : fn(t + x * sigma); for (let i = 0; i < p.length; i++) acc[i] += q[i] * w; }
  return p.map((v, i) => v + a * (v - acc[i] / GKS));
}
// damped spring follower of a target curve (vector), simulated over a window -> returns [x - target] offset (lag) and velocity
export function springLag(fn, t, w = 14, z = 0.35, T = 0.7, dt = 1 / 240, t0 = -1e9) {
  let s = Math.max(t - T, t0); const p0 = fn(s), p1 = fn(s + dt); let x = p0.slice(), v = p0.map((q, i) => (p1[i] - q) / dt);
  for (let tt = s; tt < t - 1e-9; tt += dt) { const h = Math.min(dt, t - tt), g = fn(tt + h); for (let i = 0; i < x.length; i++) { const a = -w * w * (x[i] - g[i]) - 2 * z * w * v[i]; v[i] += a * h; x[i] += v[i] * h; } }
  const g = fn(t); return { off: x.map((q, i) => q - g[i]), vel: v };
}
// supersampling: make a context's setTransform/resetTransform pre-scale by k (logical coords stay 1080x1920)
export function ssPatch(ctx, k) {
  if (k === 1 || ctx._ss) return ctx; const st = ctx.setTransform.bind(ctx); ctx._ss = k; ctx._rawSet = st;
  ctx.setTransform = function (a, b, c, d, e, f) { if (typeof a === 'object') { const m = a; return st(k * m.a, k * m.b, k * m.c, k * m.d, k * m.e, k * m.f); } return st(k * a, k * b, k * c, k * d, k * e, k * f); };
  ctx.resetTransform = function () { st(k, 0, 0, k, 0, 0); }; ctx.setTransform(1, 0, 0, 1, 0, 0); return ctx;
}
