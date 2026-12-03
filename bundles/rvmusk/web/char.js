import { TAU, D2R, clamp, lerp, sub, add, mul, norm, mix, len, ik, rg, lg, glow, poly, INK, noise1, EASE, hermite, hash } from './core.js';

export const SK = { TORSO: 132, NECK: 14, HR: 62, UA: 78, FA: 72, TH: 96, SH: 92 };
// poses: hands rel. shoulder, feet rel. hip (facing right, y down)
export const POSES = {
  stance:  { lean: 8, hd: 0, hF: [78, -22], hB: [48, 0], fF: [62, 182], fB: [-58, 180] },
  stance2: { lean: 12, hd: 4, hF: [70, -10], hB: [55, -25], fF: [66, 180], fB: [-62, 181] },
  pockets: { lean: -3, hd: 4, hF: [16, 118], hB: [-12, 120], fF: [24, 186], fB: [-26, 186] },
  punch:   { lean: 20, hd: -4, hF: [150, -18], hB: [28, 12], fF: [92, 172], fB: [-80, 168] },
  cross:   { lean: 24, hd: -4, hF: [30, 8], hB: [150, -12], fF: [92, 172], fB: [-80, 168] },
  upper:   { lean: -6, hd: -14, hF: [62, -140], hB: [26, 14], fF: [56, 180], fB: [-62, 176] },
  elbow:   { lean: 22, hd: 0, hF: [70, -30], hB: [30, 10], fF: [80, 174], fB: [-76, 170] },
  hook:    { lean: 14, hd: 0, hF: [120, -50], hB: [20, 20], fF: [84, 176], fB: [-74, 172] },
  kickHi:  { lean: -28, hd: 10, hF: [40, -30], hB: [-60, 30], fF: [170, -70], fB: [-12, 186] },
  kickMid: { lean: -18, hd: 6, hF: [50, -14], hB: [-44, 30], fF: [184, 10], fB: [-16, 186] },
  knee:    { lean: 18, hd: 0, hF: [80, 20], hB: [70, 10], fF: [80, 40], fB: [-30, 186] },
  block:   { lean: 2, hd: 6, hF: [56, -62], hB: [50, -34], fF: [48, 182], fB: [-62, 180] },
  duck:    { lean: 38, hd: -8, hF: [60, 0], hB: [40, 20], fF: [96, 140], fB: [-92, 132] },
  lean:    { lean: -34, hd: 14, hF: [-20, 40], hB: [-40, 50], fF: [70, 180], fB: [-50, 182] },
  hurt:    { lean: -30, hd: 24, hF: [-60, -110], hB: [-90, -50], fF: [62, 180], fB: [-44, 182] },
  hurtAir: { lean: -50, hd: 30, hF: [-90, -100], hB: [-110, -30], fF: [90, 120], fB: [10, 170] },
  dash:    { lean: 52, hd: -12, hF: [-110, 50], hB: [-120, 20], fF: [110, 150], fB: [-124, 118] },
  crouch:  { lean: 30, hd: -4, hF: [60, 46], hB: [24, 64], fF: [92, 138], fB: [-90, 136] },
  land:    { lean: 34, hd: -10, hF: [90, 90], hB: [-60, 60], fF: [96, 120], fB: [-100, 128] },
  jump:    { lean: 10, hd: -8, hF: [60, -120], hB: [-50, 40], fF: [60, 110], fB: [-40, 150] },
  tuck:    { lean: 40, hd: 0, hF: [60, 60], hB: [40, 70], fF: [70, 70], fB: [20, 90] },
  airKick: { lean: -32, hd: 12, hF: [30, -40], hB: [-80, 0], fF: [182, -14], fB: [-40, 120] },
  sweep:   { lean: 40, hd: -6, hF: [30, 110], hB: [-70, 90], fF: [186, 60], fB: [-20, 100] },
  skid:    { lean: 38, hd: -8, hF: [30, 60], hB: [-80, 70], fF: [96, 150], fB: [-110, 130] },
  sign:    { lean: 2, hd: -2, hF: [52, -78], hB: [-6, 124], fF: [32, 186], fB: [-36, 185] },
  signN:   { lean: 4, hd: 0, hF: [60, 0], hB: [56, -6], fF: [56, 182], fB: [-56, 182] },
  palm:    { lean: 4, hd: 0, hF: [146, -8], hB: [-6, 124], fF: [44, 185], fB: [-42, 184] },
  raise:   { lean: -6, hd: -12, hF: [20, -150], hB: [-6, 124], fF: [30, 186], fB: [-32, 186] },
  twin:    { lean: 0, hd: -4, hF: [130, -40], hB: [130, 30], fF: [46, 184], fB: [-46, 184] },
  orb:     { lean: 14, hd: 2, hF: [104, 30], hB: [92, 4], fF: [70, 178], fB: [-70, 176] },
  orbRun:  { lean: 46, hd: -10, hF: [120, 20], hB: [-110, 30], fF: [110, 150], fB: [-124, 118] },
  orbUp:   { lean: -4, hd: -16, hF: [30, -150], hB: [-40, 40], fF: [56, 182], fB: [-56, 182] },
  throw:   { lean: 32, hd: -6, hF: [148, -60], hB: [-70, 40], fF: [92, 172], fB: [-94, 164] },
  roar:    { lean: -14, hd: -26, hF: [-40, 70], hB: [-60, 60], fF: [70, 180], fB: [-64, 180] },
  power:   { lean: 18, hd: -6, hF: [70, 90], hB: [30, 100], fF: [90, 170], fB: [-90, 170] },
  float:   { lean: 0, hd: 0, hF: [20, 118], hB: [-14, 120], fF: [14, 182], fB: [-18, 176] },
  floatSign:{ lean: 0, hd: -4, hF: [54, -76], hB: [-10, 120], fF: [16, 180], fB: [-16, 174] },
  frozen:  { lean: -6, hd: -16, hF: [26, 112], hB: [-14, 118], fF: [20, 184], fB: [-20, 184] },
  point:   { lean: 2, hd: 0, hF: [150, -30], hB: [-8, 120], fF: [40, 184], fB: [-40, 184] },
  siu:     { lean: -16, hd: -30, hF: [44, 140], hB: [-58, 132], fF: [112, 166], fB: [-104, 168] },
  wipe:    { lean: 8, hd: 8, hF: [70, -140], hB: [-10, 120], fF: [30, 186], fB: [-30, 186] },
  fkStance:{ lean: 2, hd: -6, hF: [34, 118], hB: [-30, 116], fF: [74, 184], fB: [-74, 184] },
  runup:   { lean: 26, hd: -8, hF: [-60, 60], hB: [70, 20], fF: [90, 160], fB: [-90, 150] },
  runup2:  { lean: 26, hd: -8, hF: [70, 20], hB: [-60, 60], fF: [-40, 176], fB: [60, 150] },
  plant:   { lean: 10, hd: -10, hF: [-70, 20], hB: [80, -20], fF: [40, 186], fB: [-120, 120] },
  strike:  { lean: -16, hd: 6, hF: [-90, -10], hB: [90, -40], fF: [170, 60], fB: [-20, 186] },
  follow:  { lean: -26, hd: 10, hF: [-100, -30], hB: [100, -60], fF: [150, -60], fB: [-10, 186] },
  bike:    { lean: -150, hd: -10, hF: [-80, -60], hB: [-40, -100], fF: [40, -190], fB: [-70, -110] },
  bike2:   { lean: -175, hd: -14, hF: [-90, -20], hB: [-60, -80], fF: [150, -120], fB: [-40, -150] },
  held:    { lean: -6, hd: 10, hF: [-70, 40], hB: [-90, 30], fF: [50, 184], fB: [-50, 184] },
  kneel:   { lean: 20, hd: 16, hF: [70, 100], hB: [-30, 120], fF: [64, 120], fB: [-96, 112] },
  pant:    { lean: 34, hd: 14, hF: [76, 96], hB: [30, 130], fF: [64, 118], fB: [-96, 110] },
  rise:    { lean: 22, hd: 6, hF: [70, 90], hB: [20, 110], fF: [60, 160], fB: [-70, 172] },
  windR:   { lean: 30, hd: -12, hF: [-110, 30], hB: [80, -10], fF: [96, 160], fB: [-110, 150] },
  dashF:   { lean: 48, hd: -14, hF: [150, -40], hB: [-120, 40], fF: [110, 150], fB: [-124, 118] },
  smug:    { lean: -6, hd: -8, hF: [50, 40], hB: [40, 50], fF: [36, 186], fB: [-36, 186] },
  shrug:   { lean: -4, hd: 6, hF: [100, -40], hB: [-60, -30], fF: [36, 186], fB: [-36, 186] },
  snap:    { lean: -4, hd: -16, hF: [50, -160], hB: [-20, 120], fF: [36, 186], fB: [-36, 186] },
  aim:     { lean: 10, hd: -2, hF: [156, -20], hB: [110, -6], fF: [80, 180], fB: [-76, 180] },
  aimCh:   { lean: -4, hd: 4, hF: [-60, 40], hB: [110, -6], fF: [70, 182], fB: [-72, 182] },
  juggle:  { lean: 4, hd: 14, hF: [50, 90], hB: [-50, 90], fF: [70, 110], fB: [-20, 186] },
  wave:    { lean: -4, hd: -6, hF: [60, -150], hB: [-14, 118], fF: [34, 186], fB: [-34, 186] },
  lieB:    { lean: -84, hd: -6, hF: [-40, -90], hB: [-120, 30], fF: [160, 40], fB: [140, 70] },
  sitUp:   { lean: -30, hd: 10, hF: [-70, 120], hB: [40, 110], fF: [150, 120], fB: [120, 130] },
  brace:   { lean: 24, hd: 0, hF: [70, -50], hB: [60, -30], fF: [96, 170], fB: [-104, 160] },
};
const PF = ['lean', 'hd']; const PV = ['hF', 'hB', 'fF', 'fB'];
export function poseOf(p) { if (typeof p === 'string') return POSES[p]; if (Array.isArray(p)) return Object.assign({}, POSES[p[0]], p[1]); return p; }
export function blendPose(a, b, u) { const o = {}; for (const k of PF) o[k] = lerp(a[k], b[k], u); for (const k of PV) o[k] = mix(a[k], b[k], u); return o; }
// keys: {t, p, x, y(null=ground), fc, e}
export function prep(keys) { let last = { x: 0, y: null, fc: 1, p: 'stance' }; return keys.map(k => { const o = Object.assign({}, last, k); o.P = poseOf(o.p); last = o; return o; }); }
const PKEYS = (P) => [P.lean, P.hd, P.hF[0], P.hF[1], P.hB[0], P.hB[1], P.fF[0], P.fF[1], P.fB[0], P.fB[1]];
const unP = (v) => ({ lean: v[0], hd: v[1], hF: [v[2], v[3]], hB: [v[4], v[5]], fF: [v[6], v[7]], fB: [v[8], v[9]] });
const yOf = k => k.y == null ? groundHip(k.P) : k.y;
export function sampleK(K, t) {
  if (t <= K[0].t) { const o = { ...K[0] }; o.y = yOf(K[0]); o.grounded = K[0].y == null; return o; }
  if (t >= K[K.length - 1].t) { const L = K[K.length - 1]; const o = { ...L }; o.y = yOf(L); o.grounded = L.y == null; return o; }
  let i = 0; while (K[i + 1].t <= t) i++;
  const a = K[i], b = K[i + 1]; const r = (t - a.t) / (b.t - a.t);
  const ag = a.y == null, bg = b.y == null; let P, x, y;
  if (b.e === 'c') {
    const pv = i > 0 && a.e !== 's' ? K[i - 1] : null, nx = K[i + 2] && K[i + 2].e !== 's' ? K[i + 2] : null;
    const H = (fa, fb, fp, fn) => hermite(pv ? fp : fa, fa, fb, nx ? fn : fb, pv ? pv.t : null, a.t, b.t, nx ? nx.t : null, r);
    const A = PKEYS(a.P), B = PKEYS(b.P), Pp = pv ? PKEYS(pv.P) : A, Nn = nx ? PKEYS(nx.P) : B;
    P = unP(A.map((v, k) => H(v, B[k], Pp[k], Nn[k])));
    x = H(a.x, b.x, pv ? pv.x : a.x, nx ? nx.x : b.x);
    y = H(yOf(a), yOf(b), pv ? yOf(pv) : yOf(a), nx ? yOf(nx) : yOf(b));
    if (ag && bg) y = groundHip(P);
    if (b.arc) y -= Math.sin(r * Math.PI) * b.arc;
  } else {
    const u = EASE[b.e || 'io'](r);
    P = blendPose(a.P, b.P, u); x = lerp(a.x, b.x, u);
    y = lerp(yOf(a), yOf(b), u); if (ag && bg) y = groundHip(P);
    if (b.arc) y -= Math.sin(u * Math.PI) * b.arc;
  }
  return { x, y, fc: r < 0.5 ? a.fc : b.fc, P, grounded: ag && bg };
}
export function groundHip(P) { const s = [P.fF[1], P.fB[1]].map(v => Math.min(v, SK.TH + SK.SH - 2)); return -Math.max(...s); }

// ---------- solve skeleton ----------
export function solve(S, sc = 1) {
  const P = S.P, fc = S.fc, l = P.lean * D2R;
  const H = [S.x, S.y];
  const up = [fc * Math.sin(l), -Math.cos(l)];
  const Sh = add(H, mul(up, SK.TORSO * sc));
  const hl = (P.lean + P.hd) * D2R; const hup = [fc * Math.sin(hl), -Math.cos(hl)];
  const Nk = add(Sh, mul(up, SK.NECK * sc));
  const Hd = add(Nk, mul(hup, SK.HR * 0.9 * sc));
  const T = v => [fc * v[0] * sc, v[1] * sc];
  const arm = (rel) => { const tgt = add(Sh, T(rel)); const c1 = ik(Sh, tgt, SK.UA * sc, SK.FA * sc, 1), c2 = ik(Sh, tgt, SK.UA * sc, SK.FA * sc, -1);
    // elbow: prefer lower & slightly behind
    const s1 = c1[0][1] - fc * c1[0][0] * 0.3, s2 = c2[0][1] - fc * c2[0][0] * 0.3; return s1 > s2 ? c1 : c2; };
  const leg = (rel) => { const tgt = add(H, T(rel)); const c1 = ik(H, tgt, SK.TH * sc, SK.SH * sc, 1), c2 = ik(H, tgt, SK.TH * sc, SK.SH * sc, -1);
    return fc * c1[0][0] > fc * c2[0][0] ? c1 : c2; };
  const [eF, hF] = arm(P.hF), [eB, hB] = arm(P.hB), [kF, fF] = leg(P.fF), [kB, fB] = leg(P.fB);
  return { H, Sh, Nk, Hd, up, hup, ha: hl * fc, eF, hF, eB, hB, kF, fF, kB, fB, fc, sc, l };
}

// ---------- tapered cel limb ----------
const LIGHT = norm([0.5, 0.86]);
function taperPath(ctx, pts, ws) {
  const n = pts.length, A = [], B = [];
  for (let i = 0; i < n; i++) {
    let d; if (i === 0) d = norm(sub(pts[1], pts[0])); else if (i === n - 1) d = norm(sub(pts[i], pts[i - 1]));
    else { const a = norm(sub(pts[i], pts[i - 1])), b = norm(sub(pts[i + 1], pts[i])); const s = add(a, b); d = len(s) < 0.2 ? a : norm(s); }
    const nn = [-d[1], d[0]]; A.push(add(pts[i], mul(nn, ws[i]))); B.push(sub(pts[i], mul(nn, ws[i])));
  }
  ctx.beginPath(); ctx.moveTo(A[0][0], A[0][1]); for (let i = 1; i < n; i++) ctx.lineTo(A[i][0], A[i][1]);
  const de = norm(sub(pts[n - 1], pts[n - 2])), ae = Math.atan2(de[1], de[0]); ctx.arc(pts[n - 1][0], pts[n - 1][1], ws[n - 1], ae - Math.PI / 2, ae + Math.PI / 2);
  for (let i = n - 1; i >= 0; i--) ctx.lineTo(B[i][0], B[i][1]);
  const ds = norm(sub(pts[1], pts[0])), as = Math.atan2(ds[1], ds[0]); ctx.arc(pts[0][0], pts[0][1], ws[0], as + Math.PI / 2, as + Math.PI * 1.5); ctx.closePath();
}
function offLine(pts, k) { return pts.map((p, i) => { const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)]; const d = norm(sub(b, a)); let nn = [-d[1], d[0]]; if (nn[0] * LIGHT[0] + nn[1] * LIGHT[1] < 0) nn = [-nn[0], -nn[1]]; return add(p, mul(nn, k)); }); }
function pl(ctx, pts, w, col) { ctx.strokeStyle = col; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]); ctx.stroke(); }
function cel(ctx, pts, ws, base, shade, rim, ink = 3.2, hi) {
  taperPath(ctx, pts, ws.map(w => w + ink)); ctx.fillStyle = INK; ctx.fill();
  taperPath(ctx, pts, ws); ctx.fillStyle = base; ctx.fill();
  ctx.save(); taperPath(ctx, pts, ws); ctx.clip(); const mw = Math.max(...ws);
  pl(ctx, offLine(pts, mw * 0.9), mw * 1.1, shade);
  if (hi) pl(ctx, offLine(pts, -mw * 0.35), mw * 0.25, hi);
  if (rim) { ctx.globalCompositeOperation = 'lighter'; pl(ctx, offLine(pts, -mw * 1.0), mw * 0.38, rim); }
  ctx.restore();
}

// ---------- palettes ----------
const PAL = {
  E: { jer: '#1b1c24', jerS: '#08090d', trim: '#30323e', sh: '#2a3550', shS: '#121a2b', sock: '#2a3550', sockS: '#121a2b',
       skin: '#f1cfb0', skinS: '#c39a78', shoe: '#1c1c22', shoeS: '#0c0c10', acc: '#45464f', hi: 'rgba(255,255,255,.2)', num: '', numC: '#fff', pants: true },
  O: { jer: '#eef1f5', jerS: '#9aa4b2', trim: '#15171d', sh: '#23262f', shS: '#0d0e13', sock: '#eef1f5', sockS: '#97a1ae',
       skin: '#dfe4ea', skinS: '#8f99a6', shoe: '#1a1c22', shoeS: '#0b0c10', acc: '#38e1ff', hi: 'rgba(255,255,255,.4)', num: '', numC: '#fff', pants: true, robot: true },
  G: { jer: '#d0142c', jerS: '#7a0716', trim: '#0d7a3e', sh: '#0c5e32', shS: '#063a1e', sock: '#d0142c', sockS: '#7a0716',
       skin: '#e7b48a', skinS: '#b07a52', shoe: '#f4f4f4', shoeS: '#b8b8b8', acc: '#e2b23c', hi: 'rgba(255,200,180,.35)', num: '7', numC: '#ffffff' },
  N: { jer: '#8fd0f5', jerS: '#4f97c4', stripe: '#ffffff', trim: '#1b2a5a', sh: '#14161f', shS: '#05060a', sock: '#f2f2f2', sockS: '#a9b0bb',
       skin: '#f0caa6', skinS: '#c08f66', shoe: '#f7c948', shoeS: '#b08720', acc: '#ff5aa8', hi: 'rgba(255,255,255,.35)', num: '10', numC: '#1b2a5a' },
};

// ---------- hands ----------
function fist(ctx, p, dir, r, C, back) {
  ctx.beginPath(); ctx.arc(p[0], p[1], r + 3, 0, TAU); ctx.fillStyle = INK; ctx.fill();
  ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, TAU); ctx.fillStyle = back ? C.skinS : C.skin; ctx.fill();
  ctx.save(); ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, TAU); ctx.clip(); ctx.beginPath(); ctx.arc(p[0] + LIGHT[0] * r, p[1] + LIGHT[1] * r, r, 0, TAU); ctx.fillStyle = C.skinS; ctx.fill(); ctx.restore();
  const a = Math.atan2(dir[1], dir[0]); ctx.strokeStyle = 'rgba(70,40,40,.55)'; ctx.lineWidth = 1.6;
  for (let k = -1; k <= 1; k++) { ctx.beginPath(); ctx.arc(p[0], p[1], r * 0.62, a + k * 0.5 - 0.18, a + k * 0.5 + 0.18); ctx.stroke(); }
}
function finger(ctx, a, b, w, col) { ctx.lineCap = 'round'; pl(ctx, [a, b], w + 5, INK); pl(ctx, [a, b], w, col); }
function signHand(ctx, p, dir, r, C, fc) { // gojo crossed fingers, fingers point along 'up' of forearm
  fist(ctx, p, dir, r, C);
  const d = norm(dir), n = [-d[1], d[0]];
  const b1 = add(p, mul(n, -3)), b2 = add(p, mul(n, 4));
  finger(ctx, b1, add(add(p, mul(d, r * 2.9)), mul(n, 5)), 7, C.skin);
  finger(ctx, b2, add(add(p, mul(d, r * 2.6)), mul(n, -5)), 7, '#e9e6ef');
}
function openHand(ctx, p, dir, r, C) {
  const d = norm(dir), n = [-d[1], d[0]];
  ctx.beginPath(); ctx.ellipse(p[0], p[1], r * 1.05 + 3, r * 1.25 + 3, Math.atan2(d[1], d[0]), 0, TAU); ctx.fillStyle = INK; ctx.fill();
  ctx.beginPath(); ctx.ellipse(p[0], p[1], r * 1.05, r * 1.25, Math.atan2(d[1], d[0]), 0, TAU); ctx.fillStyle = C.skin; ctx.fill();
  for (let k = -1.5; k <= 1.5; k++) finger(ctx, add(p, mul(n, k * 5)), add(add(p, mul(d, r * 2.1 - Math.abs(k) * 3)), mul(n, k * 6.5)), 5, C.skin);
  finger(ctx, add(p, mul(n, -r * 0.8)), add(add(p, mul(d, r * 0.6)), mul(n, -r * 1.7)), 5.5, C.skin);
}

// ---------- hair helpers (head-local units, head radius 118) ----------
function hair2(ctx, cx, cy, r, spikes, pal, cap, wind) {
  if (cap) { ctx.beginPath(); ctx.ellipse(cx, cy, r * 1.02, r * 0.95, 0, Math.PI * 0.98, Math.PI * 2.02); ctx.quadraticCurveTo(cx, cy - r * 0.25, cx - r * 1.02, cy); ctx.closePath();
    ctx.fillStyle = lg(ctx, cx, cy - r, cx, cy, [[0, pal[0]], [1, pal[1]]]); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 5; ctx.stroke(); }
  for (const s of spikes) {
    const [a, L, w, bend0 = 0.12] = s; const bend = bend0 - wind * 0.12 * (1 + Math.cos(a) * 0.3);
    const b0 = [cx + Math.cos(a - w) * r * 0.78, cy + Math.sin(a - w) * r * 0.78], b1 = [cx + Math.cos(a + w) * r * 0.78, cy + Math.sin(a + w) * r * 0.78];
    const tb = a + bend, tip = [cx + Math.cos(tb) * (r + L), cy + Math.sin(tb) * (r + L)];
    const m0 = [cx + Math.cos(a - w * 0.55 + bend * 0.4) * (r + L * 0.5), cy + Math.sin(a - w * 0.55 + bend * 0.4) * (r + L * 0.5)];
    const m1 = [cx + Math.cos(a + w * 0.25 + bend * 0.7) * (r + L * 0.45), cy + Math.sin(a + w * 0.25 + bend * 0.7) * (r + L * 0.45)];
    const path = () => { ctx.beginPath(); ctx.moveTo(b0[0], b0[1]); ctx.quadraticCurveTo(m0[0], m0[1], tip[0], tip[1]); ctx.quadraticCurveTo(m1[0], m1[1], b1[0], b1[1]); ctx.closePath(); };
    path(); ctx.fillStyle = lg(ctx, cx + Math.cos(a) * r * 0.8, cy + Math.sin(a) * r * 0.8, tip[0], tip[1], [[0, pal[1]], [0.5, pal[0]], [1, pal[2]]]); ctx.fill();
    ctx.save(); path(); ctx.clip();
    ctx.beginPath(); ctx.moveTo(cx + Math.cos(a) * r * 0.78, cy + Math.sin(a) * r * 0.78); ctx.quadraticCurveTo((m1[0] + tip[0]) / 2, (m1[1] + tip[1]) / 2, tip[0], tip[1]); ctx.lineTo(b1[0], b1[1]); ctx.closePath(); ctx.globalAlpha = 0.55; ctx.fillStyle = pal[2]; ctx.fill(); ctx.globalAlpha = 1;
    ctx.beginPath(); ctx.moveTo(cx + Math.cos(a - w * 0.6) * r * 0.95, cy + Math.sin(a - w * 0.6) * r * 0.95);
    ctx.quadraticCurveTo(cx + Math.cos(a - w * 0.35 + bend * 0.5) * (r + L * 0.45), cy + Math.sin(a - w * 0.35 + bend * 0.5) * (r + L * 0.45), cx + Math.cos(tb - w * 0.08) * (r + L * 0.82), cy + Math.sin(tb - w * 0.08) * (r + L * 0.82));
    ctx.quadraticCurveTo(cx + Math.cos(a - w * 0.2 + bend * 0.5) * (r + L * 0.4), cy + Math.sin(a - w * 0.2 + bend * 0.5) * (r + L * 0.4), cx + Math.cos(a - w * 0.3) * r * 0.95, cy + Math.sin(a - w * 0.3) * r * 0.95); ctx.closePath();
    ctx.fillStyle = pal[3]; ctx.fill(); ctx.restore();
    path(); ctx.strokeStyle = INK; ctx.lineWidth = 4.5; ctx.lineJoin = 'round'; ctx.stroke();
  }
}
function ofill(ctx, path, fill, lw = 4.5) { path(); ctx.fillStyle = fill; ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = lw; ctx.lineJoin = 'round'; ctx.stroke(); }

// ---------- shared face pieces (local units r=118, facing +x) ----------
function eyesBrows(ctx, st, pos, irisStops, browCol, glowRgb) {
  const ex = st.expr || 'serious', g = st.eyeGlow || 0;
  for (const [x, y, s, sc] of pos) {
    if (g > 0.05) glow(ctx, x, y, 70 * (0.6 + g), glowRgb, 0.5 * g);
    if (ex === 'pain') { ctx.strokeStyle = INK; ctx.lineWidth = 5; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x - 18 * sc, y - 6); ctx.lineTo(x + 2 * s, y + 2); ctx.lineTo(x + 18 * sc, y - 8); ctx.stroke(); continue; }
    const shock = ex === 'shock';
    const shp = () => { ctx.beginPath(); if (shock) ctx.ellipse(x, y, 17 * sc, 19 * sc, 0, 0, TAU); else { ctx.moveTo(x - s * 20 * sc, y + 2); ctx.quadraticCurveTo(x + s * 2, y - 15 * sc, x + s * 23 * sc, y - 9 * sc); ctx.quadraticCurveTo(x + s * 10, y + 13 * sc, x - s * 20 * sc, y + 2); } ctx.closePath(); };
    ofill(ctx, shp, '#fbf7f2', 3.5);
    ctx.save(); shp(); ctx.clip(); const ix = x + s * 3, iy = y;
    ctx.fillStyle = rg(ctx, ix, iy, 0, 13 * sc, irisStops); ctx.beginPath(); ctx.arc(ix, iy, (shock ? 8 : 12) * sc, 0, TAU); ctx.fill();
    ctx.fillStyle = '#0a0503'; ctx.beginPath(); ctx.arc(ix, iy, 4.5 * sc, 0, TAU); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(ix - 4, iy - 4, 3, 0, TAU); ctx.fill(); ctx.restore();
    // upper lid
    ctx.strokeStyle = INK; ctx.lineWidth = 5; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x - s * 21 * sc, y + 2); ctx.quadraticCurveTo(x + s * 2, y - 17 * sc, x + s * 24 * sc, y - 10 * sc); ctx.stroke();
    // brow
    ctx.fillStyle = browCol; ctx.strokeStyle = INK; ctx.lineWidth = 2.5; ctx.beginPath();
    let b0, b1; if (ex === 'shock' || ex === 'grin') { b0 = [x - s * 20 * sc, y - 30]; b1 = [x + s * 24 * sc, y - 34]; }
    else if (ex === 'smirk' || ex === 'serious') { b0 = [x - s * 22 * sc, y - 22]; b1 = [x + s * 24 * sc, y - 28]; }
    else { b0 = [x - s * 20 * sc, y - 14]; b1 = [x + s * 26 * sc, y - 30]; }
    ctx.moveTo(b0[0], b0[1]); ctx.quadraticCurveTo((b0[0] + b1[0]) / 2, Math.min(b0[1], b1[1]) - 8, b1[0], b1[1]); ctx.lineTo(b1[0] - s * 2, b1[1] + 8); ctx.quadraticCurveTo((b0[0] + b1[0]) / 2, Math.min(b0[1], b1[1]) + 2, b0[0], b0[1] + 7); ctx.closePath(); ctx.fill(); ctx.stroke();
  }
}
function mouth(ctx, ex, mx, my, lip) {
  ctx.strokeStyle = INK; ctx.lineWidth = 4.5; ctx.lineCap = 'round';
  if (ex === 'smirk') { ctx.beginPath(); ctx.moveTo(mx - 30, my); ctx.quadraticCurveTo(mx + 4, my + 14, mx + 36, my - 8); ctx.stroke(); }
  else if (ex === 'serious') { ctx.beginPath(); ctx.moveTo(mx - 22, my + 4); ctx.lineTo(mx + 30, my + 2); ctx.stroke(); }
  else if (ex === 'grin' || ex === 'angry') {
    ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(mx - 36, my - 6); ctx.quadraticCurveTo(mx, ex === 'grin' ? my - 2 : my - 12, mx + 38, my - 8); ctx.quadraticCurveTo(mx + 28, my + 22, mx, my + 22); ctx.quadraticCurveTo(mx - 28, my + 20, mx - 36, my - 6); ctx.closePath(); }, '#fdfdfd', 4);
    ctx.strokeStyle = 'rgba(30,30,40,.7)'; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.moveTo(mx - 32, my + 5); ctx.quadraticCurveTo(mx, my + 2, mx + 34, my + 4); ctx.stroke();
    for (let k = -3; k <= 3; k++) { ctx.beginPath(); ctx.moveTo(mx + k * 10, my - 8 + Math.abs(k)); ctx.lineTo(mx + k * 10, my + 19 - Math.abs(k) * 2); ctx.stroke(); }
  } else if (ex === 'shout' || ex === 'yell') {
    ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(mx - 32, my - 12); ctx.quadraticCurveTo(mx, my - 20, mx + 34, my - 12); ctx.quadraticCurveTo(mx + 30, my + 34, mx, my + 36); ctx.quadraticCurveTo(mx - 30, my + 34, mx - 32, my - 12); ctx.closePath(); }, '#5a1410', 4);
    ctx.fillStyle = '#fff'; ctx.fillRect(mx - 26, my - 14, 52, 7); ctx.fillStyle = '#e0626a'; ctx.beginPath(); ctx.ellipse(mx, my + 24, 17, 8, 0, 0, TAU); ctx.fill();
  } else if (ex === 'shock') { ofill(ctx, () => { ctx.beginPath(); ctx.ellipse(mx, my + 6, 13, 19, 0, 0, TAU); }, '#4a1010', 4); }
  else { ofill(ctx, () => { ctx.beginPath(); ctx.ellipse(mx, my + 6, 12, 9, 0, 0, TAU); }, '#4a1010', 4); }
}
function earNose(ctx, skinS, hx, hy) {
  ofill(ctx, () => { ctx.beginPath(); ctx.ellipse(hx - 46, hy + 8, 16, 24, 0.15, 0, TAU); }, skinS, 3.5);
  ctx.strokeStyle = 'rgba(90,50,30,.75)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(hx + 40, hy + 6); ctx.quadraticCurveTo(hx + 56, hy + 34, hx + 42, hy + 40); ctx.stroke();
}
function rimHead(ctx, hr, col) { ctx.save(); ctx.beginPath(); ctx.ellipse(0, 0, hr - 2, hr * 1.04 - 2, 0, 0, TAU); ctx.clip(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = col; ctx.lineWidth = 10; ctx.beginPath(); ctx.ellipse(0, 0, hr, hr * 1.04, 0, -0.2, 1.2); ctx.stroke(); ctx.restore(); }

// ---------- RONALDO HEAD ----------
const RH = ['#3b2a1e', '#1a120c', '#070504', 'rgba(150,120,95,.7)'];
export function ronaldoHead(ctx, st, t) {
  const hr = 112, wind = st.wind || 0, ex = st.expr || 'smirk';
  // face shape: slightly long jaw
  const face = () => { ctx.beginPath(); ctx.moveTo(-hr, -10); ctx.bezierCurveTo(-hr, -hr * 1.15, hr, -hr * 1.15, hr, -10); ctx.bezierCurveTo(hr, 70, hr * 0.55, 128, 10, 132); ctx.bezierCurveTo(-60, 130, -hr, 90, -hr, -10); ctx.closePath(); };
  face(); ctx.fillStyle = rg(ctx, 20, -30, 10, hr * 1.4, [[0, '#f8d2ae'], [0.6, '#e7b48a'], [1, '#b07a52']]); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 6; ctx.stroke();
  ctx.save(); face(); ctx.clip(); ctx.fillStyle = 'rgba(120,60,30,.22)'; ctx.beginPath(); ctx.ellipse(-80, 30, 70, 140, 0, 0, TAU); ctx.fill(); ctx.restore();
  // short faded hair + styled quiff
  ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(-hr - 4, 10); ctx.bezierCurveTo(-hr - 10, -hr * 1.2, hr * 0.9, -hr * 1.25, hr + 6, -40); ctx.bezierCurveTo(hr * 0.6, -70, 20, -74, -10, -66); ctx.bezierCurveTo(-50, -60, -70, -40, -78, 6); ctx.closePath(); }, lg(ctx, 0, -130, 0, 0, [[0, RH[0]], [1, RH[2]]]), 5);
  hair2(ctx, 0, -40, hr * 0.78, [[-2.2, 40, .36, -.1], [-1.75, 58, .34, .05], [-1.3, 66, .32, .18], [-0.9, 60, .32, .3], [-0.5, 44, .34, .38]], RH, false, wind * 0.4);
  ctx.strokeStyle = 'rgba(200,170,140,.35)'; ctx.lineWidth = 2; for (let i = 0; i < 5; i++) { ctx.beginPath(); ctx.moveTo(-60 + i * 22, -90 + i * 3); ctx.quadraticCurveTo(-30 + i * 24, -118, 10 + i * 22, -104 + i * 4); ctx.stroke(); }
  earNose(ctx, '#c98e62', 0, 0);
  eyesBrows(ctx, st, [[22, -4, -1, 0.85], [82, -6, 1, 1]], [[0, '#d9a36a'], [0.5, '#6b3f1d'], [1, '#2a1406']], '#22160e', '255,210,90');
  mouth(ctx, ex, 58, 74, true);
  // jaw definition
  ctx.strokeStyle = 'rgba(120,70,40,.5)'; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(78, 100); ctx.quadraticCurveTo(60, 116, 34, 118); ctx.stroke();
  rimHead(ctx, hr, st.rimC || 'rgba(255,120,110,.7)');
}
// ---------- MESSI HEAD ----------
export function messiHead(ctx, st, t) {
  const hr = 112, wind = st.wind || 0, ex = st.expr || 'angry', gm = st.kurama || 0;
  const HP = gm > 0.5 ? ['#f7d77a', '#c9962e', '#7a5410', 'rgba(255,245,200,.8)'] : ['#7a5232', '#4b301a', '#24150a', 'rgba(200,160,120,.6)'];
  // back hair
  hair2(ctx, 0, -8, hr, [[-3.1, 26, .45, -.2], [-2.75, 34, .42, -.2], [-2.4, 26, .4, -.15]], HP, false, wind * 0.3);
  const face = () => { ctx.beginPath(); ctx.ellipse(0, 0, hr, hr * 1.04, 0, 0, TAU); };
  face(); ctx.fillStyle = rg(ctx, 20, -30, 10, hr * 1.35, [[0, '#ffe3c6'], [0.6, '#f0caa6'], [1, '#c08f66']]); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 6; ctx.stroke();
  ctx.save(); face(); ctx.clip(); ctx.fillStyle = 'rgba(150,80,40,.2)'; ctx.beginPath(); ctx.ellipse(-80, 30, 64, 130, 0, 0, TAU); ctx.fill(); ctx.restore();
  // beard
  ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(-60, 0); ctx.quadraticCurveTo(-58, 70, -20, 110); ctx.quadraticCurveTo(20, 140, 70, 116); ctx.quadraticCurveTo(110, 92, 112, 20); ctx.quadraticCurveTo(100, 60, 82, 50); ctx.quadraticCurveTo(56, 40, 30, 52); ctx.quadraticCurveTo(10, 60, -4, 40); ctx.quadraticCurveTo(-30, 30, -60, 0); ctx.closePath(); },
    lg(ctx, 0, 0, 0, 130, [[0, HP[1]], [1, HP[2]]]), 4);
  ctx.strokeStyle = 'rgba(0,0,0,.25)'; ctx.lineWidth = 1.5; for (let i = 0; i < 14; i++) { const x = -40 + i * 10; ctx.beginPath(); ctx.moveTo(x, 70 + Math.sin(i) * 8); ctx.lineTo(x + 3, 90 + Math.cos(i) * 8); ctx.stroke(); }
  // moustache
  ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(26, 56); ctx.quadraticCurveTo(58, 44, 94, 58); ctx.quadraticCurveTo(60, 54, 26, 62); ctx.closePath(); }, HP[1], 3);
  // front hair: swept back
  ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(-hr - 6, 20); ctx.bezierCurveTo(-hr - 12, -hr * 1.25, hr * 0.8, -hr * 1.3, hr + 8, -34); ctx.bezierCurveTo(hr * 0.7, -60, 40, -66, 10, -62); ctx.bezierCurveTo(-30, -58, -64, -30, -70, 20); ctx.closePath(); }, lg(ctx, 0, -140, 0, 0, [[0, HP[0]], [1, HP[2]]]), 5);
  ctx.strokeStyle = HP[3]; ctx.lineWidth = 2.5; for (let i = 0; i < 6; i++) { ctx.beginPath(); ctx.moveTo(-70 + i * 26, -60 - i * 4); ctx.quadraticCurveTo(-40 + i * 28, -120 + i * 2, 20 + i * 20, -100 + i * 8); ctx.stroke(); }
  earNose(ctx, '#c79a74', 0, 0);
  eyesBrows(ctx, st, [[22, -2, -1, 0.85], [82, -4, 1, 1]], gm > 0.5 ? [[0, '#fff1a0'], [0.45, '#ffb020'], [1, '#7a3a00']] : [[0, '#cfa77a'], [0.5, '#6a4322'], [1, '#2a1406']], HP[2], '255,200,80');
  mouth(ctx, ex, 60, 76, false);
  if (gm > 0.5) glow(ctx, 60, -10, 90, '255,210,90', 0.25);
  rimHead(ctx, hr, st.rimC || (gm > 0.5 ? 'rgba(255,220,120,.85)' : 'rgba(150,220,255,.7)'));
}
// ---------- MUSK HEAD ----------
const MH = ['#4a3628', '#2a1d14', '#0e0906', 'rgba(170,140,115,.65)'];
export function muskHead(ctx, st, t) {
  const hr = 112, wind = st.wind || 0, ex = st.expr || 'smirk', dmg = st.dmg || 0;
  // back hair volume
  hair2(ctx, -6, -30, hr * 0.86, [[-2.9, 26, .42, -.25], [-2.55, 30, .4, -.22], [-2.2, 24, .38, -.2]], MH, false, wind * 0.3);
  const face = () => { ctx.beginPath(); ctx.moveTo(-hr, -14); ctx.bezierCurveTo(-hr, -hr * 1.16, hr * 1.02, -hr * 1.16, hr * 1.02, -14); ctx.bezierCurveTo(hr * 1.04, 64, hr * 0.78, 122, 26, 130); ctx.bezierCurveTo(-50, 134, -hr, 96, -hr, -14); ctx.closePath(); };
  face(); ctx.fillStyle = rg(ctx, 20, -30, 10, hr * 1.4, [[0, '#ffe6cf'], [0.6, '#f1cfb0'], [1, '#c39a78']]); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 6; ctx.stroke();
  ctx.save(); face(); ctx.clip(); ctx.fillStyle = 'rgba(130,80,50,.2)'; ctx.beginPath(); ctx.ellipse(-80, 30, 70, 140, 0, 0, TAU); ctx.fill();
  // light stubble on jaw
  ctx.fillStyle = 'rgba(70,50,40,.13)'; ctx.beginPath(); ctx.ellipse(56, 92, 70, 40, -0.1, 0, TAU); ctx.fill();
  if (dmg > 0) { ctx.fillStyle = `rgba(40,30,35,${0.35 * dmg})`; ctx.beginPath(); ctx.ellipse(70, 30, 26, 14, 0.4, 0, TAU); ctx.fill(); ctx.beginPath(); ctx.ellipse(-30, -50, 30, 12, -0.3, 0, TAU); ctx.fill(); }
  ctx.restore();
  // hair: short, combed up and back with a soft front lift
  ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(-hr - 6, 16); ctx.bezierCurveTo(-hr - 16, -hr * 1.28, hr * 0.7, -hr * 1.42, hr + 14, -58); ctx.bezierCurveTo(hr * 0.9, -40, hr * 0.55, -52, 34, -70); ctx.bezierCurveTo(0, -64, -40, -56, -62, -30); ctx.bezierCurveTo(-74, -16, -78, 2, -80, 16); ctx.closePath(); }, lg(ctx, 0, -150, 0, 0, [[0, MH[0]], [1, MH[2]]]), 5);
  hair2(ctx, 10, -70, hr * 0.62, [[-1.95, 13, .3, -.35], [-1.6, 17, .3, -.4], [-1.25, 16, .3, -.45], [-0.9, 11, .3, -.45]], MH, false, wind * 0.3);
  ctx.strokeStyle = MH[3]; ctx.lineWidth = 2.4; for (let i = 0; i < 5; i++) { ctx.beginPath(); ctx.moveTo(100 - i * 10, -62 - i * 13); ctx.quadraticCurveTo(20 - i * 4, -112 - i * 7, -86 + i * 6, -52 - i * 14); ctx.stroke(); }
  // sideburn
  ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(-62, -30); ctx.lineTo(-50, 30); ctx.lineTo(-40, 28); ctx.lineTo(-44, -26); ctx.closePath(); }, MH[1], 2.5);
  earNose(ctx, '#d0a684', 0, 0);
  eyesBrows(ctx, st, [[22, -4, -1, 0.85], [82, -6, 1, 1]], [[0, '#d6eef7'], [0.5, '#4f86a0'], [1, '#183444']], '#2b1f17', '120,230,255');
  mouth(ctx, ex, 60, 78, false);
  // chin cleft + jaw line
  ctx.strokeStyle = 'rgba(120,80,55,.55)'; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(84, 104); ctx.quadraticCurveTo(64, 124, 34, 126); ctx.stroke();
  if (st.sweat) { for (const [x, y, s] of [[-20, -40, 1], [104, -30, 0.8]]) { const yy = y + ((t * 40 * s) % 30); ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(x, yy - 12 * s); ctx.quadraticCurveTo(x + 8 * s, yy, x, yy + 8 * s); ctx.quadraticCurveTo(x - 8 * s, yy, x, yy - 12 * s); ctx.closePath(); }, 'rgba(200,235,255,.9)', 2); } }
  rimHead(ctx, hr, st.rimC || 'rgba(120,220,255,.75)');
}
// ---------- OPTIMUS-STYLE ROBOT HEAD ----------
export function robotHead(ctx, st, t) {
  const hr = 100; const sh = () => { ctx.beginPath(); ctx.ellipse(0, -6, hr, hr * 1.08, 0, 0, TAU); };
  sh(); ctx.fillStyle = rg(ctx, 30, -50, 10, hr * 1.5, [[0, '#ffffff'], [0.55, '#e3e8ee'], [1, '#8d97a5']]); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 6; ctx.stroke();
  // visor
  const vs = () => { ctx.beginPath(); ctx.moveTo(-10, -60); ctx.bezierCurveTo(60, -78, 104, -50, 102, 0); ctx.bezierCurveTo(100, 50, 60, 78, -10, 64); ctx.bezierCurveTo(10, 20, 10, -20, -10, -60); ctx.closePath(); };
  vs(); ctx.fillStyle = lg(ctx, 0, -70, 60, 70, [[0, '#2a2e3a'], [0.45, '#07080c'], [1, '#14161e']]); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 5; ctx.stroke();
  ctx.save(); vs(); ctx.clip(); ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = 'rgba(255,255,255,.14)'; ctx.beginPath(); ctx.ellipse(40, -40, 60, 18, -0.3, 0, TAU); ctx.fill();
  const on = st.expr === 'pain' ? 0.3 + 0.7 * (Math.sin(t * 60) > 0 ? 1 : 0) : 1; ctx.strokeStyle = `rgba(80,230,255,${0.9 * on})`; ctx.lineWidth = 7; ctx.beginPath(); ctx.moveTo(30, -8); ctx.lineTo(92, -10); ctx.stroke(); glow(ctx, 62, -9, 60, '60,220,255', 0.5 * on); ctx.restore();
  ctx.strokeStyle = 'rgba(60,70,90,.6)'; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.arc(-40, 0, 26, 0, TAU); ctx.stroke(); ctx.beginPath(); ctx.moveTo(-90, -40); ctx.quadraticCurveTo(-60, -100, 0, -104); ctx.stroke();
  rimHead(ctx, hr, 'rgba(120,240,255,.6)');
}
export const gojoHead = ronaldoHead, narutoHead = messiHead;

// ---------- full fighter ----------
export function drawFighter(ctx, J, st, t) {
  const C = PAL[st.who], isN = st.who === 'N', fc = J.fc, sc = J.sc;
  const isE = st.who === 'E', isO = st.who === 'O';
  const rim = st.rim ? `rgba(${st.rim},.9)` : (isN ? 'rgba(170,225,255,.75)' : isE ? 'rgba(110,215,255,.7)' : isO ? 'rgba(120,240,255,.55)' : 'rgba(255,150,120,.75)');
  ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round'; if (st.alpha != null) ctx.globalAlpha = st.alpha;
  const sh = (c, k = 0.72) => c; // placeholder
  const arm = (S, E, Hn, back, hand) => {
    cel(ctx, [S, E, Hn], [12 * sc, 10.5 * sc, 9 * sc], back ? C.skinS : C.skin, back ? '#7a4a2a' : C.skinS, back ? null : rim, 3.2, null);
    const se = mix(S, E, 0.62);
    cel(ctx, [add(S, mul(norm(sub(E, S)), -6 * sc)), se], [17 * sc, 15 * sc], back ? C.jerS : C.jer, back ? INK : C.jerS, back ? null : rim, 3.2);
    { const d = norm(sub(E, S)), n = [-d[1], d[0]]; ctx.lineCap = 'butt'; pl(ctx, [add(se, mul(n, 15 * sc)), sub(se, mul(n, 15 * sc))], 4 * sc, C.trim); ctx.lineCap = 'round'; }
    if (isN && back) { const d = norm(sub(E, S)), n = [-d[1], d[0]], c = mix(S, E, 0.4); ctx.lineCap = 'butt'; pl(ctx, [add(c, mul(n, 16 * sc)), sub(c, mul(n, 16 * sc))], 9 * sc, '#ffcf3a'); ctx.lineCap = 'round'; }
    const d = norm(sub(Hn, E)); const hp = add(Hn, mul(d, 6 * sc));
    if (hand === 'sign') signHand(ctx, hp, d, 12 * sc, C, fc); else if (hand === 'palm') openHand(ctx, hp, d, 12 * sc, C); else fist(ctx, hp, d, 12.5 * sc, C, back);
  };
  const leg = (Hp, K, F, back) => {
    cel(ctx, [Hp, K, F], [16 * sc, 13 * sc, 11 * sc], back ? C.skinS : C.skin, back ? '#7a4a2a' : C.skinS, back ? null : rim, 3.2);
    const ks = C.pants ? mix(Hp, K, 0.5) : mix(K, F, 0.16); cel(ctx, C.pants ? [ks, K, F] : [ks, F], C.pants ? [19 * sc, 15 * sc, 13 * sc] : [14 * sc, 11.5 * sc], back ? C.sockS : C.sock, back ? INK : C.sockS, back ? null : rim, 3);
    const hk = mix(Hp, K, 0.62); cel(ctx, [add(Hp, mul(norm(sub(K, Hp)), -8 * sc)), hk], [22 * sc, 21 * sc], back ? C.shS : C.sh, back ? INK : C.shS, back ? null : rim, 3.2);
    const d = norm(sub(F, K));
    let fw = [-d[1], d[0]]; if (fw[0] * fc < 0) fw = [d[1], -d[0]];
    const a = Math.atan2(fw[1], fw[0]); ctx.save(); ctx.translate(F[0], F[1]); ctx.rotate(a);
    ctx.beginPath(); ctx.ellipse(8 * sc, 2 * sc, 25 * sc + 3, 10 * sc + 3, 0, 0, TAU); ctx.fillStyle = INK; ctx.fill();
    ctx.beginPath(); ctx.ellipse(8 * sc, 2 * sc, 25 * sc, 10 * sc, 0, 0, TAU); ctx.fillStyle = back ? C.shoeS : C.shoe; ctx.fill();
    ctx.fillStyle = C.acc; ctx.beginPath(); ctx.ellipse(12 * sc, -2 * sc, 13 * sc, 3 * sc, 0, 0, TAU); ctx.fill();
    if (!C.pants) { ctx.fillStyle = INK; for (const sx of [-8, 4, 16]) { ctx.fillRect(sx * sc, 10 * sc, 4 * sc, 4 * sc); } }
    ctx.restore();
  };
  const H = J.H, S = J.Sh, up = J.up, side = [-up[1], up[0]];
  arm(S, J.eB, J.hB, true, st.handB || 'fist');
  leg(H, J.kB, J.fB, true);
  // torso (jersey)
  const tp = [add(H, mul(up, -8 * sc)), mix(H, S, 0.5), add(S, mul(up, 6 * sc))];
  cel(ctx, tp, [25 * sc, 27 * sc, 30 * sc], C.jer, C.jerS, rim, 3.4);
  ctx.save(); taperPath(ctx, tp, [25 * sc, 27 * sc, 30 * sc]); ctx.clip();
  if (isN) { ctx.lineCap = 'butt'; for (let k = -3; k <= 3; k += 2) pl(ctx, [add(add(H, mul(up, -20 * sc)), mul(side, k * 9 * sc)), add(add(S, mul(up, 20 * sc)), mul(side, k * 9 * sc))], 8 * sc, C.stripe);
    pl(ctx, offLine([mix(H, S, -0.1), mix(H, S, 1.1)], 22 * sc), 22 * sc, 'rgba(40,80,130,.35)'); ctx.lineCap = 'round'; }
  else if (st.who === 'G') { pl(ctx, [add(mix(H, S, 0.25), mul(side, 30 * sc)), add(mix(H, S, 0.25), mul(side, -30 * sc))], 3 * sc, 'rgba(255,220,120,.6)'); }
  if (isE) { // X emblem
    const p = mix(H, S, 0.62); const xg = st.xglow || 0; ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(J.l * fc); const k = 15 * sc;
    if (xg > 0) glow(ctx, fc * 4 * sc, 0, 70 * sc * (1 + xg), '90,220,255', 0.7 * xg);
    ctx.lineCap = 'butt'; ctx.strokeStyle = xg > 0.3 ? '#dffaff' : '#e8e8ee'; ctx.lineWidth = 5.5 * sc; ctx.beginPath(); ctx.moveTo(fc * 4 * sc - k, -k); ctx.lineTo(fc * 4 * sc + k, k); ctx.stroke(); ctx.lineWidth = 2.4 * sc; ctx.beginPath(); ctx.moveTo(fc * 4 * sc + k, -k); ctx.lineTo(fc * 4 * sc - k, k); ctx.stroke(); ctx.restore(); }
  if (isO) { const p = mix(H, S, 0.66); ctx.strokeStyle = 'rgba(40,50,70,.5)'; ctx.lineWidth = 2; pl(ctx, [add(p, mul(side, 22 * sc)), sub(p, mul(side, 22 * sc))], 2, 'rgba(40,50,70,.5)'); glow(ctx, p[0], p[1], 30 * sc, '60,220,255', 0.6); ctx.fillStyle = '#7ff0ff'; ctx.beginPath(); ctx.arc(p[0], p[1], 5 * sc, 0, TAU); ctx.fill(); }
  if (st.dmg) { const R = (i) => hash(i * 7.3 + (isE ? 3 : 1)); for (let i = 0; i < 4; i++) { const p = add(mix(H, S, 0.2 + R(i) * 0.65), mul(side, (R(i + 9) - 0.5) * 36 * sc)), r = (6 + R(i + 4) * 8) * sc * st.dmg;
      ctx.fillStyle = C.skin; ctx.strokeStyle = INK; ctx.lineWidth = 2; ctx.beginPath(); for (let q = 0; q < 6; q++) { const a = q / 6 * TAU, rr = r * (0.6 + R(i * 6 + q) * 0.7); q ? ctx.lineTo(p[0] + Math.cos(a) * rr, p[1] + Math.sin(a) * rr) : ctx.moveTo(p[0] + Math.cos(a) * rr, p[1] + Math.sin(a) * rr); } ctx.closePath(); ctx.fill(); ctx.stroke(); }
    ctx.fillStyle = `rgba(30,25,30,${0.35 * st.dmg})`; ctx.beginPath(); ctx.ellipse(H[0], H[1] - 30 * sc, 26 * sc, 14 * sc, 0.5, 0, TAU); ctx.fill(); }
  // number
  if (C.num) { const p = mix(H, S, 0.6); ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(J.l * fc); ctx.font = `${26 * sc}px MB`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineWidth = 3; ctx.strokeStyle = isN ? '#fff' : '#5a0010'; ctx.strokeText(C.num, fc * 6 * sc, 0); ctx.fillStyle = C.numC; ctx.fillText(C.num, fc * 6 * sc, 0); ctx.restore(); }
  ctx.restore();
  // collar
  { const cc = add(S, mul(up, 8 * sc)); ctx.lineCap = 'round'; pl(ctx, [add(cc, mul(side, 20 * sc)), sub(cc, mul(side, 20 * sc))], 13 * sc, INK); pl(ctx, [add(cc, mul(side, 20 * sc)), sub(cc, mul(side, 20 * sc))], 8 * sc, C.trim); }
  // neck
  { const n0 = add(S, mul(up, 6 * sc)), n1 = add(S, mul(up, 22 * sc)); cel(ctx, [n0, n1], [10 * sc, 10 * sc], C.skin, C.skinS, null, 3); }
  // shorts waist
  { const b = mix(H, S, 0.02); cel(ctx, [add(b, mul(side, 22 * sc)), sub(b, mul(side, 22 * sc))], [12 * sc, 12 * sc], C.sh, C.shS, null, 3); }
  leg(H, J.kF, J.fF, false);
  ctx.save(); const hs = SK.HR * sc / 118; ctx.translate(J.Hd[0], J.Hd[1]); ctx.rotate(J.ha); ctx.scale(fc * hs, hs);
  st.wind = clamp(vel0(st) * fc * 0.0015, -1, 2.5) + Math.sin(t * 3.1) * 0.15;
  if (isN) messiHead(ctx, st, t); else if (isE) muskHead(ctx, st, t); else if (isO) robotHead(ctx, st, t); else ronaldoHead(ctx, st, t);
  ctx.restore();
  arm(S, J.eF, J.hF, false, st.hand || 'fist');
  ctx.restore();
}
function vel0(st) { return (st.vel || [0, 0])[0]; }
export function drawGhost(ctx, J, rgb, a) {
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; const c = `rgba(${rgb},${a})`, w = 26 * J.sc;
  pl(ctx, [J.Sh, J.eB, J.hB], w, c); pl(ctx, [J.H, J.kB, J.fB], w, c); pl(ctx, [J.H, J.Sh], w * 2, c); pl(ctx, [J.H, J.kF, J.fF], w, c); pl(ctx, [J.Sh, J.eF, J.hF], w, c);
  ctx.beginPath(); ctx.arc(J.Hd[0], J.Hd[1], SK.HR * J.sc * 1.1, 0, TAU); ctx.fillStyle = c; ctx.fill(); ctx.restore();
}
