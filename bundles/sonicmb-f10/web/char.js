import { ronaldoHead6 as rHead3, muskHead6 as mHead3, drawFighter6 } from './fig6.js';
import { drawArm as bArm, drawLeg as bLeg, drawShoe as bShoe } from './body4.js';
import { TAU, D2R, clamp, lerp, sub, add, mul, norm, mix, len, ik, rg, lg, glow, poly, INK, noise1, EASE, hermite, hash } from './core.js';

export const SK = { TORSO: 132, NECK: 14, HR: 44, UA: 78, FA: 72, TH: 96, SH: 92 };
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
  siu:     { lean: -18, hd: -30, hF: [96, 104], hB: [-100, 98], fF: [116, 164], fB: [-108, 166] },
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

export { PKEYS, unP };
// ---------- solve skeleton (v2: bendable spine, shoulder/hip twist) ----------
const dirA = (a, fc) => [fc * Math.sin(a), -Math.cos(a)];
export function solve(S, sc = 1) {
  const P = S.P, fc = S.fc, l = P.lean * D2R;
  const tk = S.tk || 1, lk = S.lk || 1;
  const H = [S.x, S.y - (lk - 1) * (P.fF[1] + P.fB[1]) * 0.5 * sc];
  const bend = (P.bend || 0) * D2R;
  const dLo = dirA(l - bend * 0.5, fc), dHi = dirA(l + bend * 0.5, fc), up = dirA(l, fc);
  const Sp = add(H, mul(dLo, SK.TORSO * 0.5 * sc * tk)), Sh = add(Sp, mul(dHi, SK.TORSO * 0.5 * sc * tk));
  const fwd = [fc * Math.cos(l + bend * 0.5), Math.sin(l + bend * 0.5)];
  const twA = P.tw != null ? P.tw : clamp((P.hF[0] - P.hB[0]) / 170, -1, 1);
  const twH = clamp((P.fF[0] - P.fB[0]) / 240, -1, 1) * 0.6 - twA * 0.25;
  const ShF = add(Sh, mul(fwd, 9 * twA * sc)), ShB = sub(Sh, mul(fwd, 9 * twA * sc));
  const fwdH = [fc * Math.cos(l - bend * 0.5), Math.sin(l - bend * 0.5)];
  const HF = add(H, mul(fwdH, 6 * twH * sc)), HB = sub(H, mul(fwdH, 6 * twH * sc));
  const hl = (P.lean + (P.bend || 0) * 0.5 + P.hd) * D2R; const hup = [fc * Math.sin(hl), -Math.cos(hl)];
  const Nk = add(Sh, mul(dHi, SK.NECK * sc));
  const Hd = add(Nk, mul(hup, SK.HR * 0.9 * sc));
  const T = v => [fc * v[0] * sc, v[1] * sc];
  const arm = (S0, rel) => { const tgt = add(Sh, T(rel)); const c1 = ik(S0, tgt, SK.UA * sc, SK.FA * sc, 1), c2 = ik(S0, tgt, SK.UA * sc, SK.FA * sc, -1);
    const s1 = c1[0][1] - fc * c1[0][0] * 0.3, s2 = c2[0][1] - fc * c2[0][0] * 0.3; return s1 > s2 ? c1 : c2; };
  const leg = (H0, rel) => { const tgt = add(H, mul(T(rel), lk)); const c1 = ik(H0, tgt, SK.TH * sc * lk, SK.SH * sc * lk, 1), c2 = ik(H0, tgt, SK.TH * sc * lk, SK.SH * sc * lk, -1);
    return fc * c1[0][0] > fc * c2[0][0] ? c1 : c2; };
  const [eF, hF] = arm(ShF, P.hF), [eB, hB] = arm(ShB, P.hB), [kF, fF] = leg(HF, P.fF), [kB, fB] = leg(HB, P.fB);
  return { H, Sp, Sh, ShF, ShB, HF, HB, Nk, Hd, up, dHi, dLo, fwd, hup, ha: hl * fc, eF, hF, eB, hB, kF, fF, kB, fB, fc, sc, l, twA };
}

// ---------- cel shading ----------
let SHD = norm([0.5, 0.86]); // direction shadows fall toward (away from key light)
export function setShade(v) { SHD = norm(v); }
export const INKW = 4.6;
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
function offLine(pts, k) { return pts.map((p, i) => { const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)]; const d = norm(sub(b, a)); let nn = [-d[1], d[0]]; if (nn[0] * SHD[0] + nn[1] * SHD[1] < 0) nn = [-nn[0], -nn[1]]; return add(p, mul(nn, k)); }); }
function pl(ctx, pts, w, col) { ctx.strokeStyle = col; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]); ctx.stroke(); }
// multi-segment limb: segs = [[pts, ws], ...] -> drawn as separate tubes (no pinching at joints), shared ink pass
function cel(ctx, pts, ws, base, shade, rim, ink = INKW, hi) { celSegs(ctx, [[pts, ws]], base, shade, rim, ink, hi); }
function celSegs(ctx, segs, base, shade, rim, ink = INKW, hi) {
  ctx.fillStyle = INK; for (const [p, w] of segs) { taperPath(ctx, p, w.map(v => v + ink)); ctx.fill(); }
  for (const [pts, ws] of segs) {
    taperPath(ctx, pts, ws); ctx.fillStyle = base; ctx.fill();
    ctx.save(); taperPath(ctx, pts, ws); ctx.clip(); const mw = Math.max(...ws);
    ctx.lineCap = 'round'; pl(ctx, offLine(pts, mw * 0.95), mw * 1.05, shade);
    if (hi) pl(ctx, offLine(pts, -mw * 0.4), mw * 0.22, hi);
    if (rim) { ctx.globalCompositeOperation = 'lighter'; pl(ctx, offLine(pts, -mw * 1.02), mw * 0.42, rim); }
    ctx.restore();
  }
}
const seg3 = (a, b, w0, w1, wm) => [[a, mix(a, b, 0.45), b], [w0, wm, w1]];


// ---------- v2 shaped torso (side profile: chest + lats, narrow waist, shoulder cap) ----------
const TF = [[0, 25], [0.2, 23.5], [0.42, 25], [0.62, 31], [0.79, 34], [0.93, 28], [1.0, 15]], TB = [[1.0, -15], [0.93, -30], [0.76, -31], [0.56, -25.5], [0.36, -22], [0.16, -23], [0, -25.5]];
function torsoPath(J, hem, sc, k = 1) {
  const top = add(J.Sh, mul(J.dHi, 8 * sc)), c = J.Sp, P = u => { const a = 1 - u; return [a * a * hem[0] + 2 * a * u * c[0] + u * u * top[0], a * a * hem[1] + 2 * a * u * c[1] + u * u * top[1]]; };
  const T = u => { const a = 1 - u; return norm([2 * a * (c[0] - hem[0]) + 2 * u * (top[0] - c[0]), 2 * a * (c[1] - hem[1]) + 2 * u * (top[1] - c[1])]); };
  const at = ([u, o]) => { const p = P(u), t = T(u); let n = [-t[1], t[0]]; if (n[0] * J.fwd[0] + n[1] * J.fwd[1] < 0) n = [-n[0], -n[1]]; return add(p, mul(n, o * sc * k)); };
  return [...TF.map(at), ...TB.map(at)];
}
function smoothClosed(ctx, pts, keep) { const n = pts.length; if (!keep) ctx.beginPath(); const m = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; let s0 = m(pts[n - 1], pts[0]); ctx.moveTo(s0[0], s0[1]);
  for (let i = 0; i < n; i++) { const p = pts[i], q = m(pts[i], pts[(i + 1) % n]); ctx.quadraticCurveTo(p[0], p[1], q[0], q[1]); } ctx.closePath(); }
function drawTorso(ctx, tpath, C, rim, sc, TP) {
  tpath(ctx); ctx.lineWidth = (INKW + 0.8) * 2; ctx.strokeStyle = INK; ctx.lineJoin = 'round'; ctx.stroke();
  tpath(ctx); ctx.fillStyle = C.jerS; ctx.fill();
  ctx.save(); tpath(ctx); ctx.clip();
  tpath(ctx, -SHD[0] * 15 * sc, -SHD[1] * 15 * sc); ctx.fillStyle = C.jer; ctx.fill();               // hard cel shadow on the far side
  if (C.jerH) { ctx.save(); tpath(ctx, -SHD[0] * 26 * sc, -SHD[1] * 26 * sc); ctx.clip(); tpath(ctx, -SHD[0] * 33 * sc, -SHD[1] * 33 * sc); ctx.lineWidth = 7 * sc; ctx.strokeStyle = C.jerH; ctx.stroke(); ctx.restore(); }
  if (rim) { // crescent of rim light on the shadow side: inside path minus path shifted toward the shadow
    ctx.globalCompositeOperation = 'lighter'; ctx.beginPath(); ctx.rect(-1e4, -1e4, 2e4, 2e4); smoothClosed(ctx, TP.map(p => [p[0] + SHD[0] * 11 * sc, p[1] + SHD[1] * 11 * sc]), true);
    ctx.fillStyle = rim; ctx.fill('evenodd'); ctx.globalCompositeOperation = 'source-over'; }
  ctx.restore();
}

// ---------- palettes ----------
const PAL = {
  E: { jer: '#1d1e27', jerS: '#0a0a10', jerH: 'rgba(140,160,200,.22)', trim: '#30323e', sh: '#26314a', shS: '#111827', sock: '#26314a', sockS: '#111827',
       skin: '#e8bd98', skinS: '#bb8a68', skinD: '#8a5e45', shoe: '#1c1c22', shoeS: '#0c0c10', acc: '#55565f', num: '', numC: '#fff', pants: true },
  O: { jer: '#eef1f5', jerS: '#98a2b0', jerH: 'rgba(255,255,255,.5)', trim: '#15171d', sh: '#1d2028', shS: '#0b0c10', sock: '#eef1f5', sockS: '#98a2b0',
       skin: '#2a2d36', skinS: '#101116', skinD: '#08080b', shoe: '#1a1c22', shoeS: '#0b0c10', acc: '#38e1ff', num: '', numC: '#fff', pants: true, robot: true },
  G: { jer: '#d3132b', jerS: '#7c0617', jerH: 'rgba(255,170,160,.35)', trim: '#0f8a46', sh: '#0d6235', shS: '#063a1e', trim2: '#c8102e', sock: '#d3132b', sockS: '#7c0617',
       skin: '#e7b48a', skinS: '#b27a52', skinD: '#7d4f33', shoe: '#f4f4f4', shoeS: '#b6b8c0', acc: '#e2b23c', num: '7', numC: '#ffe9a8' },
};

// ---------- hands ----------
function fist(ctx, p, dir, r, C, back) {
  const a = Math.atan2(dir[1], dir[0]);
  ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(a);
  const sh = () => { ctx.beginPath(); ctx.moveTo(-r * 0.9, -r * 0.85); ctx.quadraticCurveTo(r * 0.2, -r * 1.25, r * 1.05, -r * 0.55); ctx.quadraticCurveTo(r * 1.35, 0, r * 1.05, r * 0.6); ctx.quadraticCurveTo(r * 0.2, r * 1.2, -r * 0.9, r * 0.8); ctx.quadraticCurveTo(-r * 1.2, 0, -r * 0.9, -r * 0.85); ctx.closePath(); };
  sh(); ctx.lineWidth = INKW * 1.6; ctx.strokeStyle = INK; ctx.lineJoin = 'round'; ctx.stroke(); ctx.fillStyle = back ? C.skinS : C.skin; ctx.fill();
  ctx.save(); sh(); ctx.clip(); const ld = [SHD[0] * Math.cos(-a) - SHD[1] * Math.sin(-a), SHD[0] * Math.sin(-a) + SHD[1] * Math.cos(-a)];
  ctx.beginPath(); ctx.arc(ld[0] * r * 0.9, ld[1] * r * 0.9, r * 1.05, 0, TAU); ctx.fillStyle = back ? C.skinD : C.skinS; ctx.fill(); ctx.restore();
  ctx.strokeStyle = 'rgba(40,20,20,.6)'; ctx.lineWidth = 1.8; for (let k = -1; k <= 1; k++) { ctx.beginPath(); ctx.moveTo(r * 0.45, k * r * 0.42 - r * 0.1); ctx.lineTo(r * 1.0, k * r * 0.4); ctx.stroke(); }
  ctx.beginPath(); ctx.moveTo(-r * 0.2, r * 0.75); ctx.quadraticCurveTo(r * 0.35, r * 0.55, r * 0.55, r * 0.1); ctx.lineWidth = 2.4; ctx.strokeStyle = INK; ctx.stroke();
  ctx.restore();
}
function finger(ctx, a, b, w, col) { ctx.lineCap = 'round'; pl(ctx, [a, b], w + 5, INK); pl(ctx, [a, b], w, col); }
function openHand(ctx, p, dir, r, C) {
  const d = norm(dir), n = [-d[1], d[0]];
  for (let k = -1.5; k <= 1.5; k++) finger(ctx, add(p, mul(n, k * 5)), add(add(p, mul(d, r * 2.2 - Math.abs(k) * 3)), mul(n, k * 6.8)), 5.5, C.skin);
  finger(ctx, add(p, mul(n, -r * 0.8)), add(add(p, mul(d, r * 0.7)), mul(n, -r * 1.8)), 6, C.skin);
  ctx.beginPath(); ctx.ellipse(p[0], p[1], r * 1.05 + 3.5, r * 1.25 + 3.5, Math.atan2(d[1], d[0]), 0, TAU); ctx.fillStyle = INK; ctx.fill();
  ctx.beginPath(); ctx.ellipse(p[0], p[1], r * 1.05, r * 1.25, Math.atan2(d[1], d[0]), 0, TAU); ctx.fillStyle = C.skin; ctx.fill();
  ctx.beginPath(); ctx.ellipse(p[0] + SHD[0] * r * 0.5, p[1] + SHD[1] * r * 0.5, r * 0.8, r * 0.9, Math.atan2(d[1], d[0]), 0, TAU); ctx.fillStyle = C.skinS; ctx.globalAlpha *= 0.7; ctx.fill(); ctx.globalAlpha /= 0.7;
}

// ---------- hair helpers (head-local units, head radius 118) ----------
function hair2(ctx, cx, cy, r, spikes, pal, cap, wind) {
  for (const s of spikes) {
    const [a, L, w, bend0 = 0.12] = s; const bend = bend0 - wind * 0.14 * (1 + Math.cos(a) * 0.3);
    const b0 = [cx + Math.cos(a - w) * r * 0.78, cy + Math.sin(a - w) * r * 0.78], b1 = [cx + Math.cos(a + w) * r * 0.78, cy + Math.sin(a + w) * r * 0.78];
    const tb = a + bend, tip = [cx + Math.cos(tb) * (r + L), cy + Math.sin(tb) * (r + L)];
    const m0 = [cx + Math.cos(a - w * 0.55 + bend * 0.4) * (r + L * 0.5), cy + Math.sin(a - w * 0.55 + bend * 0.4) * (r + L * 0.5)];
    const m1 = [cx + Math.cos(a + w * 0.25 + bend * 0.7) * (r + L * 0.45), cy + Math.sin(a + w * 0.25 + bend * 0.7) * (r + L * 0.45)];
    const path = () => { ctx.beginPath(); ctx.moveTo(b0[0], b0[1]); ctx.quadraticCurveTo(m0[0], m0[1], tip[0], tip[1]); ctx.quadraticCurveTo(m1[0], m1[1], b1[0], b1[1]); ctx.closePath(); };
    path();
    ctx.fillStyle = lg(ctx, cx + Math.cos(a) * r * 0.8, cy + Math.sin(a) * r * 0.8, tip[0], tip[1], [[0, pal[1]], [0.5, pal[0]], [1, pal[2]]]); ctx.fill();
    ctx.save(); path(); ctx.clip();
    ctx.beginPath(); ctx.moveTo(cx + Math.cos(a) * r * 0.78, cy + Math.sin(a) * r * 0.78); ctx.quadraticCurveTo((m1[0] + tip[0]) / 2, (m1[1] + tip[1]) / 2, tip[0], tip[1]); ctx.lineTo(b1[0], b1[1]); ctx.closePath(); ctx.globalAlpha = 0.6; ctx.fillStyle = pal[2]; ctx.fill(); ctx.globalAlpha = 1;
    ctx.beginPath(); ctx.moveTo(cx + Math.cos(a - w * 0.6) * r * 0.95, cy + Math.sin(a - w * 0.6) * r * 0.95);
    ctx.quadraticCurveTo(cx + Math.cos(a - w * 0.35 + bend * 0.5) * (r + L * 0.45), cy + Math.sin(a - w * 0.35 + bend * 0.5) * (r + L * 0.45), cx + Math.cos(tb - w * 0.08) * (r + L * 0.82), cy + Math.sin(tb - w * 0.08) * (r + L * 0.82));
    ctx.quadraticCurveTo(cx + Math.cos(a - w * 0.2 + bend * 0.5) * (r + L * 0.4), cy + Math.sin(a - w * 0.2 + bend * 0.5) * (r + L * 0.4), cx + Math.cos(a - w * 0.3) * r * 0.95, cy + Math.sin(a - w * 0.3) * r * 0.95); ctx.closePath();
    ctx.fillStyle = pal[3]; ctx.fill(); ctx.restore();
    path(); ctx.strokeStyle = INK; ctx.lineWidth = 5.5; ctx.lineJoin = 'round'; ctx.stroke();
  }
}
function ofill(ctx, path, fill, lw = 5) { path(); ctx.fillStyle = fill; ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = lw; ctx.lineJoin = 'round'; ctx.stroke(); }

// ---------- anime eyes (local units r=118, facing +x). inner corner = x - s*W ----------
function eyesBrows(ctx, st, pos, irisStops, browCol, glowRgb, t = 0) {
  const ex = st.expr || 'serious', g = st.eyeGlow || 0;
  const blink = (() => { const ph = (t * 0.37 + (st.seed || 0) * 0.13) % 1; return ph < 0.035 && ex !== 'shock' && ex !== 'yell' && g < 0.3 ? 1 - Math.abs(ph / 0.0175 - 1) : 0; })();
  for (const [x, y, s, sc] of pos) {
    if (g > 0.05) glow(ctx, x, y, 44 * (0.6 + g), glowRgb, 0.4 * g);
    const W0 = 25 * sc;
    // brow shape per expression: [inner dy, outer dy, thickness]
    const BR = { shock: [-40, -42, 9], grin: [-34, -38, 9], smirk: [-28, -36, 9], serious: [-24, -32, 10], angry: [-14, -36, 11], yell: [-14, -40, 12], shout: [-16, -40, 12], pain: [-30, -24, 10], pant: [-26, -26, 10], talk: [-28, -34, 9] }[ex] || [-24, -32, 10];
    const bi = [x - s * (W0 + 2), y + BR[0]], bo = [x + s * (W0 + 6), y + BR[1]], bm = [(bi[0] + bo[0]) / 2, Math.min(bi[1], bo[1]) - (ex === 'angry' || ex === 'yell' ? 2 : 7)];
    ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(bi[0], bi[1] + BR[2] * 0.5); ctx.quadraticCurveTo(bm[0], bm[1] - BR[2] * 0.3, bo[0], bo[1]); ctx.quadraticCurveTo(bm[0], bm[1] + BR[2] * 0.9, bi[0], bi[1] + BR[2] * 1.2); ctx.closePath(); }, browCol, 2.5);
    if (ex === 'angry' || ex === 'yell' || ex === 'shout') { ctx.strokeStyle = 'rgba(60,30,20,.55)'; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(x - s * (W0 + 8), y - 30); ctx.lineTo(x - s * (W0 + 2), y - 20); ctx.stroke(); }
    if (ex === 'pain' || blink > 0.6) { ctx.strokeStyle = INK; ctx.lineWidth = 6; ctx.lineCap = 'round'; ctx.beginPath();
      if (ex === 'pain') { ctx.moveTo(x - s * 20 * sc, y - 8); ctx.lineTo(x + s * 4, y + 3); ctx.lineTo(x + s * 22 * sc, y - 10); } else { ctx.moveTo(x - s * 22 * sc, y); ctx.quadraticCurveTo(x, y + 8, x + s * 24 * sc, y - 4); } ctx.stroke(); continue; }
    // lid params
    let top = -20 * sc, bot = 14 * sc, slant = 0, irisR = 13.5 * sc, pupil = 5.2 * sc;
    if (ex === 'shock') { top = -24 * sc; bot = 18 * sc; irisR = 8 * sc; pupil = 3 * sc; }
    else if (ex === 'yell' || ex === 'shout') { top = -22 * sc; bot = 16 * sc; irisR = 10.5 * sc; pupil = 4 * sc; slant = 8; }
    else if (ex === 'angry') { top = -15 * sc; slant = 10; }
    else if (ex === 'serious') { top = -16 * sc; slant = 4; }
    else if (ex === 'smirk') { top = -14 * sc; bot = 11 * sc; slant = 3; }
    else if (ex === 'grin') { top = -18 * sc; bot = 8 * sc; }
    else if (ex === 'pant') { top = -8 * sc; bot = 12 * sc; }
    top *= (1 - blink * 0.8);
    const ix0 = x - s * W0, ix1 = x + s * (W0 + 3);
    const shp = () => { ctx.beginPath(); ctx.moveTo(ix0, y + 3); ctx.bezierCurveTo(x - s * W0 * 0.4, y + top + slant, x + s * W0 * 0.5, y + top - 2, ix1, y - 7 * sc);
      ctx.bezierCurveTo(x + s * W0 * 0.6, y + bot, x - s * W0 * 0.3, y + bot + 1, ix0, y + 3); ctx.closePath(); };
    ofill(ctx, shp, '#fdfaf6', 3.2);
    ctx.save(); shp(); ctx.clip();
    ctx.fillStyle = 'rgba(120,130,170,.35)'; ctx.fillRect(x - 40, y + top - 10, 80, 12 * sc);
    const ix = x + s * 3 * sc + (st.look || 0) * 6, iy = y + 1;
    ctx.fillStyle = rg(ctx, ix, iy - irisR * 0.3, 0, irisR * 1.15, g > 0.3 ? [[0, '#ffffff'], [0.35, `rgb(${glowRgb})`], [1, `rgba(${glowRgb},.9)`]] : irisStops);
    ctx.beginPath(); ctx.ellipse(ix, iy, irisR * 0.9, irisR * 1.12, 0, 0, TAU); ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = 'rgba(10,5,5,.8)'; ctx.stroke();
    ctx.fillStyle = 'rgba(0,0,0,.35)'; ctx.fillRect(ix - irisR, y + top - 4, irisR * 2, irisR * 0.9);
    ctx.fillStyle = g > 0.3 ? `rgba(255,255,255,.9)` : '#080403'; ctx.beginPath(); ctx.ellipse(ix, iy, pupil * 0.9, pupil * 1.15, 0, 0, TAU); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(ix - irisR * 0.35, iy - irisR * 0.45, 3.6 * sc, 0, TAU); ctx.fill(); ctx.beginPath(); ctx.arc(ix + irisR * 0.4, iy + irisR * 0.45, 1.8 * sc, 0, TAU); ctx.fill();
    ctx.restore();
    // heavy upper lash line with outer wing + lower lid
    ctx.strokeStyle = INK; ctx.lineCap = 'round'; ctx.lineWidth = 6.5; ctx.beginPath(); ctx.moveTo(ix0 - s * 1, y + 3); ctx.bezierCurveTo(x - s * W0 * 0.4, y + top + slant - 1, x + s * W0 * 0.5, y + top - 3, ix1 + s * 4, y - 9 * sc); ctx.stroke();
    ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(ix1 + s * 3, y - 8 * sc); ctx.lineTo(ix1 + s * 9, y - 12 * sc); ctx.stroke();
    ctx.lineWidth = 2.2; ctx.strokeStyle = 'rgba(60,30,25,.7)'; ctx.beginPath(); ctx.moveTo(x - s * W0 * 0.2, y + bot + 3); ctx.quadraticCurveTo(x + s * W0 * 0.5, y + bot + 2, ix1 - s * 2, y + 2); ctx.stroke();
  }
}
function mouth(ctx, ex, mx, my, mo = 0) {
  ctx.strokeStyle = INK; ctx.lineWidth = 5; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  if (mo > 0.08 && (ex === 'smirk' || ex === 'serious' || ex === 'grin' || ex === 'talk' || ex === 'angry')) { // talking: open mouth by amplitude
    const h = 6 + mo * 26, w = 26 + mo * 6;
    ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(mx - w, my - 2); ctx.quadraticCurveTo(mx, my - 8, mx + w + 4, my - 4); ctx.quadraticCurveTo(mx + w * 0.7, my + h, mx, my + h + 2); ctx.quadraticCurveTo(mx - w * 0.8, my + h * 0.8, mx - w, my - 2); ctx.closePath(); }, '#4a1210', 4.5);
    ctx.fillStyle = '#f6f4f0'; ctx.fillRect(mx - w * 0.7, my - 6, w * 1.5, Math.min(7, h * 0.35)); ctx.fillStyle = '#d45a62'; ctx.beginPath(); ctx.ellipse(mx + 2, my + h * 0.8, w * 0.5, h * 0.22, 0, 0, TAU); ctx.fill(); return; }
  if (ex === 'smirk') { ctx.beginPath(); ctx.moveTo(mx - 30, my + 2); ctx.quadraticCurveTo(mx + 4, my + 14, mx + 38, my - 10); ctx.stroke(); ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(mx + 34, my - 14); ctx.lineTo(mx + 42, my - 6); ctx.stroke(); }
  else if (ex === 'serious') { ctx.beginPath(); ctx.moveTo(mx - 24, my + 4); ctx.quadraticCurveTo(mx, my + 1, mx + 30, my + 3); ctx.stroke(); }
  else if (ex === 'pant') { ofill(ctx, () => { ctx.beginPath(); ctx.ellipse(mx + 2, my + 8, 16 + mo * 4, 11 + mo * 8, 0, 0, TAU); }, '#4a1010', 4.5); ctx.fillStyle = '#f2f0ea'; ctx.fillRect(mx - 12, my - 2, 26, 5); }
  else if (ex === 'grin' || ex === 'angry') {
    ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(mx - 38, my - 8); ctx.quadraticCurveTo(mx, ex === 'grin' ? my - 2 : my - 14, mx + 40, my - 10); ctx.quadraticCurveTo(mx + 30, my + 24, mx, my + 24); ctx.quadraticCurveTo(mx - 30, my + 22, mx - 38, my - 8); ctx.closePath(); }, '#fdfdfd', 4.5);
    ctx.strokeStyle = 'rgba(30,30,40,.75)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(mx - 34, my + 5); ctx.quadraticCurveTo(mx, my + 2, mx + 36, my + 4); ctx.stroke();
    ctx.lineWidth = 1.6; for (let k = -3; k <= 3; k++) { ctx.beginPath(); ctx.moveTo(mx + k * 10, my - 9 + Math.abs(k)); ctx.lineTo(mx + k * 10, my + 20 - Math.abs(k) * 2); ctx.stroke(); }
  } else if (ex === 'shout' || ex === 'yell') {
    const o = ex === 'yell' ? 1.05 : 0.95;
    ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(mx - 34 * o, my - 14); ctx.quadraticCurveTo(mx, my - 22, mx + 36 * o, my - 14); ctx.quadraticCurveTo(mx + 32 * o, my + 38 * o, mx, my + 42 * o); ctx.quadraticCurveTo(mx - 32 * o, my + 38 * o, mx - 34 * o, my - 14); ctx.closePath(); }, '#4a0f0c', 5);
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.moveTo(mx - 28 * o, my - 15); ctx.lineTo(mx + 30 * o, my - 15); ctx.lineTo(mx + 26 * o, my - 6); ctx.lineTo(mx - 25 * o, my - 6); ctx.closePath(); ctx.fill();
    ctx.beginPath(); ctx.moveTo(mx - 20 * o, my + 34 * o); ctx.lineTo(mx + 22 * o, my + 34 * o); ctx.lineTo(mx + 18 * o, my + 28 * o); ctx.lineTo(mx - 16 * o, my + 28 * o); ctx.closePath(); ctx.fill();
    ctx.fillStyle = '#d4545e'; ctx.beginPath(); ctx.ellipse(mx + 2, my + 22 * o, 17 * o, 8, 0, 0, TAU); ctx.fill();
  } else if (ex === 'shock') { ofill(ctx, () => { ctx.beginPath(); ctx.ellipse(mx, my + 8, 13 + mo * 4, 20 + mo * 6, 0, 0, TAU); }, '#4a1010', 4.5); }
  else if (ex === 'pain') { ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(mx - 30, my + 6); ctx.lineTo(mx - 14, my - 4); ctx.lineTo(mx + 2, my + 6); ctx.lineTo(mx + 18, my - 4); ctx.lineTo(mx + 34, my + 6); ctx.lineTo(mx + 24, my + 18); ctx.lineTo(mx - 22, my + 18); ctx.closePath(); }, '#fafafa', 4.5); }
  else { ofill(ctx, () => { ctx.beginPath(); ctx.ellipse(mx, my + 6, 12, 9, 0, 0, TAU); }, '#4a1010', 4.5); }
}
function earNose(ctx, skinS, hx, hy) {
  ofill(ctx, () => { ctx.beginPath(); ctx.ellipse(hx - 46, hy + 8, 17, 25, 0.15, 0, TAU); }, skinS, 4.5);
  ctx.strokeStyle = 'rgba(80,40,25,.6)'; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.arc(hx - 45, hy + 8, 9, -1.2, 1.4); ctx.stroke();
  // nose: shadow wedge + bright ridge
  ctx.fillStyle = 'rgba(120,60,35,.35)'; ctx.beginPath(); ctx.moveTo(hx + 44, hy + 2); ctx.quadraticCurveTo(hx + 60, hy + 34, hx + 46, hy + 42); ctx.lineTo(hx + 36, hy + 38); ctx.closePath(); ctx.fill();
  ctx.strokeStyle = 'rgba(70,35,20,.85)'; ctx.lineWidth = 3.2; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(hx + 50, hy + 14); ctx.quadraticCurveTo(hx + 60, hy + 34, hx + 46, hy + 41); ctx.stroke();
  ctx.fillStyle = 'rgba(255,255,255,.35)'; ctx.beginPath(); ctx.ellipse(hx + 52, hy + 26, 3, 7, -0.3, 0, TAU); ctx.fill();
}
// face cel-shading: hard shadow on the far side, under-hair band, neck/jaw shadow
function faceShade(ctx, face, skinS, dmg = 0, seed = 1) {
  ctx.save(); face(); ctx.clip();
  ctx.fillStyle = skinS; ctx.beginPath(); ctx.moveTo(-140, -140); ctx.lineTo(-58, -140); ctx.bezierCurveTo(-30, -40, -66, 40, -18, 140); ctx.lineTo(-140, 140); ctx.closePath(); ctx.globalAlpha = 0.85; ctx.fill();
  ctx.globalAlpha = 0.55; ctx.beginPath(); ctx.moveTo(-140, -64); ctx.bezierCurveTo(-40, -50, 40, -70, 140, -58); ctx.lineTo(140, -36); ctx.bezierCurveTo(60, -48, -20, -24, -140, -30); ctx.closePath(); ctx.fill();
  ctx.globalAlpha = 0.6; ctx.beginPath(); ctx.ellipse(40, 150, 90, 34, 0, 0, TAU); ctx.fill();
  ctx.globalAlpha = 0.1; ctx.fillStyle = '#ff6a6a'; ctx.beginPath(); ctx.ellipse(92, 40, 18, 9, 0, 0, TAU); ctx.fill(); ctx.beginPath(); ctx.ellipse(10, 42, 14, 8, 0, 0, TAU); ctx.fill();
  ctx.globalAlpha = 1;
  if (dmg > 0) { const R = (i) => hash(i * 7.7 + seed);
    ctx.fillStyle = `rgba(90,40,60,${0.45 * dmg})`; ctx.beginPath(); ctx.ellipse(76, 24, 22, 12, 0.4, 0, TAU); ctx.fill(); ctx.beginPath(); ctx.ellipse(-24, -46, 24, 10, -0.3, 0, TAU); ctx.fill();
    ctx.strokeStyle = `rgba(150,20,20,${0.8 * dmg})`; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(30, -60); ctx.lineTo(44, -40); ctx.lineTo(40, -22); ctx.stroke();
    if (dmg > 0.5) { ctx.fillStyle = `rgba(140,10,10,${dmg})`; ctx.beginPath(); ctx.moveTo(98, 52); ctx.quadraticCurveTo(104, 66, 96, 78); ctx.quadraticCurveTo(92, 64, 98, 52); ctx.fill(); }
    ctx.strokeStyle = `rgba(40,30,30,${0.3 * dmg})`; ctx.lineWidth = 2; for (let i = 0; i < 4; i++) { const x = -60 + R(i) * 140, y = -20 + R(i + 3) * 100; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + 8, y + 6); ctx.stroke(); } }
  ctx.restore();
}
function rimHead(ctx, hr, col, side = 1, face) { if (!col || !face) return; ctx.save(); face(); ctx.clip(); ctx.globalCompositeOperation = 'lighter';
  ctx.translate(-9 * side, 7); face(); ctx.strokeStyle = col; ctx.lineWidth = 15; ctx.stroke(); ctx.restore(); }
function sweat(ctx, t, on) { if (!on) return; for (const [x, y, s] of [[-20, -40, 1], [104, -30, 0.8], [10, -70, 0.7]]) { const yy = y + ((t * 40 * s) % 30); ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(x, yy - 12 * s); ctx.quadraticCurveTo(x + 8 * s, yy, x, yy + 8 * s); ctx.quadraticCurveTo(x - 8 * s, yy, x, yy - 12 * s); ctx.closePath(); }, 'rgba(200,235,255,.9)', 2); } }

// ---------- RONALDO HEAD ----------
const RH = ['#3e2c1f', '#1b120c', '#070504', 'rgba(170,135,105,.75)'];
export const ronaldoHead = rHead3, muskHead = mHead3;
export function ronaldoHeadOld(ctx, st, t) {
  const hr = 112, wind = st.wind || 0, ex = st.expr || 'smirk';
  const face = () => { ctx.beginPath(); ctx.moveTo(-hr, -10); ctx.bezierCurveTo(-hr, -hr * 1.18, hr * 1.02, -hr * 1.18, hr * 1.02, -12); ctx.bezierCurveTo(hr * 1.05, 58, hr * 0.74, 112, 44, 136); ctx.bezierCurveTo(14, 142, -46, 130, -76, 102); ctx.bezierCurveTo(-hr, 78, -hr, 40, -hr, -10); ctx.closePath(); };
  // neck-back hair fade
  face(); ctx.fillStyle = '#e9b78e'; ctx.fill();
  ctx.save(); face(); ctx.clip(); ctx.fillStyle = rg(ctx, 40, -20, 10, hr * 1.3, [[0, 'rgba(255,225,190,.7)'], [1, 'rgba(255,225,190,0)']]); ctx.fillRect(-hr, -hr * 1.2, hr * 2.2, hr * 2.4); ctx.restore();
  faceShade(ctx, face, '#b98058', st.dmg || 0, 1); rimHead(ctx, hr, st.rimC || 'rgba(255,140,110,.6)', st.rimSide || 1, face); face(); ctx.lineWidth = 8; ctx.strokeStyle = INK; ctx.stroke();
  // side fade (short hair texture) + top
  ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(-hr - 4, 14); ctx.bezierCurveTo(-hr - 10, -hr * 1.22, hr * 0.9, -hr * 1.28, hr + 8, -42); ctx.bezierCurveTo(hr * 0.62, -72, 22, -78, -10, -68); ctx.bezierCurveTo(-48, -62, -66, -42, -74, 10); ctx.closePath(); }, lg(ctx, 0, -130, 0, 10, [[0, RH[0]], [0.7, RH[1]], [1, 'rgba(60,45,35,.9)']]), 6);
  ctx.save(); ctx.globalAlpha = 0.22; ctx.fillStyle = '#2a1c12'; for (let i = 0; i < 40; i++) { const a = hash(i) * 1.2 + 2.2, rr = hr * (0.7 + hash(i + 5) * 0.3); ctx.fillRect(Math.cos(a) * rr * 0.9, Math.sin(a) * rr - 10, 3, 3); } ctx.restore();
  hair2(ctx, 0, -42, hr * 0.8, [[-2.3, 36, .34, -.14], [-1.9, 54, .32, 0], [-1.5, 66, .32, .14], [-1.1, 64, .31, .26], [-0.72, 50, .32, .36], [-0.4, 30, .3, .42]], RH, false, wind * 0.45);
  ctx.strokeStyle = 'rgba(230,200,165,.45)'; ctx.lineWidth = 2.4; for (let i = 0; i < 6; i++) { ctx.beginPath(); ctx.moveTo(-64 + i * 22, -88 + i * 3); ctx.quadraticCurveTo(-30 + i * 24, -122 - wind * 4, 12 + i * 22, -108 + i * 4); ctx.stroke(); }
  earNose(ctx, '#c98e62', 0, 0);
  eyesBrows(ctx, { ...st, seed: 1 }, [[20, -2, -1, 0.82], [82, -4, 1, 1]], [[0, '#e0aa70'], [0.5, '#6b3f1d'], [1, '#22100a']], '#20140c', '255,200,80', t);
  mouth(ctx, ex, 50, 78, st.mo || 0);
  ctx.strokeStyle = 'rgba(110,60,35,.6)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(82, 102); ctx.quadraticCurveTo(62, 120, 34, 122); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(50, 118); ctx.lineTo(56, 126); ctx.stroke();
  sweat(ctx, t, st.sweat);
}
// ---------- MUSK HEAD ----------
const MH = ['#4d3829', '#2b1e15', '#0e0906', 'rgba(185,150,120,.7)'];
export function muskHeadOld(ctx, st, t) {
  const hr = 112, wind = st.wind || 0, ex = st.expr || 'smirk', dmg = st.dmg || 0;
  hair2(ctx, -6, -30, hr * 0.86, [[-2.9, 26, .42, -.25], [-2.55, 30, .4, -.22], [-2.2, 24, .38, -.2]], MH, false, wind * 0.3);
  const face = () => { ctx.beginPath(); ctx.moveTo(-hr, -14); ctx.bezierCurveTo(-hr, -hr * 1.16, hr * 1.04, -hr * 1.16, hr * 1.04, -14); ctx.bezierCurveTo(hr * 1.07, 62, hr * 0.84, 122, 28, 132); ctx.bezierCurveTo(-50, 136, -hr, 98, -hr, -14); ctx.closePath(); };
  face(); ctx.fillStyle = '#eabf9c'; ctx.fill();
  ctx.save(); face(); ctx.clip(); ctx.fillStyle = rg(ctx, 40, -20, 10, hr * 1.3, [[0, 'rgba(255,240,225,.7)'], [1, 'rgba(255,240,225,0)']]); ctx.fillRect(-hr, -hr * 1.2, hr * 2.2, hr * 2.4);
  ctx.fillStyle = 'rgba(80,60,50,.14)'; ctx.beginPath(); ctx.ellipse(58, 98, 72, 40, -0.1, 0, TAU); ctx.fill(); ctx.restore();
  faceShade(ctx, face, '#bd8964', dmg, 2); rimHead(ctx, hr, st.rimC || 'rgba(120,220,255,.65)', st.rimSide || 1, face); face(); ctx.lineWidth = 8; ctx.strokeStyle = INK; ctx.stroke();
  ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(-hr - 6, 16); ctx.bezierCurveTo(-hr - 16, -hr * 1.3, hr * 0.7, -hr * 1.44, hr + 16, -60); ctx.bezierCurveTo(hr * 0.92, -40, hr * 0.56, -52, 34, -70); ctx.bezierCurveTo(0, -64, -40, -56, -62, -30); ctx.bezierCurveTo(-74, -16, -78, 2, -80, 16); ctx.closePath(); }, lg(ctx, 0, -150, 0, 0, [[0, MH[0]], [1, MH[2]]]), 6);
  hair2(ctx, 10, -72, hr * 0.62, [[-1.95, 14, .3, -.35], [-1.6, 19, .3, -.4], [-1.25, 18, .3, -.45], [-0.9, 13, .3, -.45]], MH, false, wind * 0.35);
  ctx.strokeStyle = MH[3]; ctx.lineWidth = 2.6; for (let i = 0; i < 5; i++) { ctx.beginPath(); ctx.moveTo(100 - i * 10, -62 - i * 13); ctx.quadraticCurveTo(20 - i * 4, -112 - i * 7 - wind * 3, -86 + i * 6, -52 - i * 14); ctx.stroke(); }
  ofill(ctx, () => { ctx.beginPath(); ctx.moveTo(-62, -30); ctx.lineTo(-50, 30); ctx.lineTo(-40, 28); ctx.lineTo(-44, -26); ctx.closePath(); }, MH[1], 2.5);
  earNose(ctx, '#d0a684', 0, 0);
  eyesBrows(ctx, { ...st, seed: 2 }, [[20, -4, -1, 0.82], [82, -6, 1, 1]], [[0, '#dff2fa'], [0.5, '#4f86a0'], [1, '#14303f']], '#2b1f17', '120,230,255', t);
  mouth(ctx, ex, 52, 82, st.mo || 0);
  ctx.strokeStyle = 'rgba(120,80,55,.6)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(86, 104); ctx.quadraticCurveTo(64, 126, 34, 128); ctx.stroke();
  sweat(ctx, t, st.sweat);
}
// ---------- OPTIMUS-STYLE ROBOT HEAD ----------
export function robotHead(ctx, st, t) {
  const hr = 100; const sh = () => { ctx.beginPath(); ctx.ellipse(0, -6, hr, hr * 1.08, 0, 0, TAU); };
  sh(); ctx.lineWidth = 9; ctx.strokeStyle = INK; ctx.stroke(); ctx.fillStyle = rg(ctx, 30, -50, 10, hr * 1.5, [[0, '#ffffff'], [0.55, '#e3e8ee'], [1, '#8d97a5']]); ctx.fill();
  ctx.save(); sh(); ctx.clip(); ctx.fillStyle = 'rgba(90,100,120,.5)'; ctx.beginPath(); ctx.moveTo(-120, -120); ctx.lineTo(-50, -120); ctx.bezierCurveTo(-30, -20, -60, 40, -10, 120); ctx.lineTo(-120, 120); ctx.closePath(); ctx.fill(); ctx.restore();
  const vs = () => { ctx.beginPath(); ctx.moveTo(-10, -60); ctx.bezierCurveTo(60, -78, 104, -50, 102, 0); ctx.bezierCurveTo(100, 50, 60, 78, -10, 64); ctx.bezierCurveTo(10, 20, 10, -20, -10, -60); ctx.closePath(); };
  vs(); ctx.fillStyle = lg(ctx, 0, -70, 60, 70, [[0, '#2a2e3a'], [0.45, '#07080c'], [1, '#14161e']]); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 6; ctx.stroke();
  ctx.save(); vs(); ctx.clip(); ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = 'rgba(255,255,255,.16)'; ctx.beginPath(); ctx.ellipse(40, -40, 60, 16, -0.3, 0, TAU); ctx.fill();
  const on = st.expr === 'pain' ? 0.3 + 0.7 * (Math.sin(t * 60) > 0 ? 1 : 0) : 1; ctx.strokeStyle = `rgba(80,230,255,${0.95 * on})`; ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(30, -8); ctx.lineTo(92, -10); ctx.stroke(); glow(ctx, 62, -9, 70, '60,220,255', 0.6 * on);
  ctx.fillStyle = `rgba(200,250,255,${on})`; ctx.fillRect(40, -12, 40, 3); ctx.restore();
  ctx.strokeStyle = 'rgba(60,70,90,.7)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(-40, 0, 26, 0, TAU); ctx.stroke(); ctx.beginPath(); ctx.arc(-40, 0, 12, 0, TAU); ctx.stroke(); ctx.beginPath(); ctx.moveTo(-90, -40); ctx.quadraticCurveTo(-60, -100, 0, -104); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(-70, 60); ctx.quadraticCurveTo(-30, 90, 10, 92); ctx.stroke();
  rimHead(ctx, hr, st.rimC || 'rgba(120,240,255,.6)', st.rimSide || 1, sh);
}

// ---------- smear (Alan-Becker style multiples / smear shape along a fast limb path) ----------
function smear(ctx, pts, w, base, rim) {
  if (!pts || pts.length < 3) return; let L = 0; for (let i = 1; i < pts.length; i++) L += len(sub(pts[i], pts[i - 1])); if (L < 46) return;
  const n = pts.length, ws = pts.map((p, i) => w * Math.pow(1 - i / (n - 1), 0.8) + 1.5);
  ctx.save(); ctx.globalAlpha *= clamp((L - 46) / 60, 0, 1) * 0.92; taperPath(ctx, pts, ws.map(v => v + 3)); ctx.fillStyle = INK; ctx.fill(); taperPath(ctx, pts, ws); ctx.fillStyle = base; ctx.fill();
  if (rim) { ctx.globalCompositeOperation = 'lighter'; taperPath(ctx, pts, ws.map(v => v * 0.45)); ctx.fillStyle = rim; ctx.fill(); }
  ctx.restore();
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineCap = 'round'; for (let k = -1; k <= 1; k += 2) { const o = offLine(pts, k * w * 1.6); ctx.globalAlpha = 0.35; pl(ctx, o.slice(1), 2.5, 'rgba(255,255,255,.8)'); } ctx.restore();
}

// ---------- full fighter ----------
export function drawFighter(ctx, J, st, t) {
  const C = PAL[st.who], fc = J.fc, sc = J.sc;
  const isE = st.who === 'E', isO = st.who === 'O', isG = st.who === 'G';
  if (!isO) return drawFighter6(ctx, J, st, t, SHD, SK);
  const rimRGB = st.rim || (isE ? '110,215,255' : isO ? '120,240,255' : '255,150,120');
  const rim = `rgba(${rimRGB},${st.rimA != null ? st.rimA : 0.8})`;
  ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round'; if (st.alpha != null) ctx.globalAlpha = st.alpha;
  if (st.spinX != null) { const sx = Math.sign(st.spinX) * Math.max(0.12, Math.abs(st.spinX)); ctx.translate(J.H[0], 0); ctx.scale(sx, 1); ctx.translate(-J.H[0], 0); }
  if (st.ss) { const s = st.ss; ctx.translate(s.px, s.py); ctx.rotate(s.a); ctx.scale(s.sx, s.sy); ctx.rotate(-s.a); ctx.translate(-s.px, -s.py); }
  const lag = st.lag || [0, 0];
  const SM = st.smear || {};
  const arm = (S, E, Hn, back, hand, key) => {
    if (!isO) { smear(ctx, SM[key], 14 * sc, back ? C.skinS : C.skin, back ? null : rim);
      const sl = isG ? { u: 0.5, base: C.jer, shade: C.jerS, hi: C.jerH, dark: '#4a0410', trim: C.trim, trimS: '#06401f' } : { u: 0.42, base: C.jer, shade: C.jerS, hi: C.jerH, dark: '#050508', back0: 1, prof: [[-0.06, 15.8, 15.4], [0.25, 15.6, 16.0], [0.65, 15.3, 15.6], [1, 16.2, 16.6]] };
      bArm(ctx, S, E, Hn, fc, sc, C, back, SHD, rim, sl, hand, lag); return; }
    const d = norm(sub(Hn, E)); const hp = add(Hn, mul(d, 7 * sc));
    smear(ctx, SM[key], 14 * sc, back ? C.skinS : C.skin, back ? null : rim);
    const sk = back ? C.skinS : C.skin, ss = back ? C.skinD : C.skinS;
    celSegs(ctx, [[[S, mix(S, E, 0.4), mix(S, E, 0.8), E], [14 * sc, 17.5 * sc, 13 * sc, 10.5 * sc]], [[E, mix(E, Hn, 0.25), mix(E, Hn, 0.7), Hn], [11 * sc, 14 * sc, 10.5 * sc, 8.4 * sc]]], sk, ss, back ? null : rim);
    if (!isO) { const fd = norm(sub(Hn, E)), fn = [-fd[1], fd[0]]; ctx.strokeStyle = 'rgba(90,40,25,.45)'; ctx.lineWidth = 2 * sc; ctx.lineCap = 'round'; ctx.beginPath(); const a0 = add(mix(E, Hn, 0.12), mul(fn, 5 * sc)), a1 = add(mix(E, Hn, 0.5), mul(fn, 7 * sc)), a2 = add(mix(E, Hn, 0.72), mul(fn, 3 * sc)); ctx.moveTo(a0[0], a0[1]); ctx.quadraticCurveTo(a1[0], a1[1], a2[0], a2[1]); ctx.stroke(); }
    if (isO) { cel(ctx, [mix(E, Hn, 0.1), mix(E, Hn, 0.85)], [12 * sc, 10 * sc], back ? '#15171d' : '#2a2d36', '#0b0c10', back ? null : rim); ctx.fillStyle = INK; ctx.beginPath(); ctx.arc(E[0], E[1], 9 * sc, 0, TAU); ctx.fill(); ctx.fillStyle = '#5a6070'; ctx.beginPath(); ctx.arc(E[0], E[1], 5.5 * sc, 0, TAU); ctx.fill(); }
    // sleeve with flap (secondary motion)
    const se = mix(S, E, 0.5), dd = norm(sub(E, S)), nn = [-dd[1], dd[0]];
    const flap = add(se, mul(lag, 0.35));
    const flapS = add(mix(S, E, 0.42), mul(lag, 0.3)); cel(ctx, [add(S, mul(dd, -7 * sc)), mix(S, E, 0.2), flapS], [15 * sc, 14.5 * sc, 16 * sc], back ? C.jerS : C.jer, back ? INK : C.jerS, back ? null : rim);
    ctx.lineCap = 'butt'; pl(ctx, [add(flapS, mul(nn, 17 * sc)), sub(flapS, mul(nn, 17 * sc))], 4 * sc, C.trim); ctx.lineCap = 'round';
    if (hand === 'palm') openHand(ctx, hp, d, 13 * sc, C); else fist(ctx, hp, d, 13.5 * sc, C, back);
  };
  const leg = (Hp, K, F, back, key) => {
    smear(ctx, SM[key], 15 * sc, back ? C.shoeS : C.shoe, back ? null : rim);
    if (!isO) { bLeg(ctx, Hp, K, F, fc, sc, C, back, SHD, rim, isG, lag); bShoe(ctx, K, F, fc, sc, C, back, SHD, rim, isG); return; }
    const sk = back ? C.skinS : C.skin, ss = back ? C.skinD : C.skinS;
    if (!C.pants) celSegs(ctx, [seg3(Hp, K, 18 * sc, 14 * sc, 19.5 * sc), seg3(K, F, 13.5 * sc, 10 * sc, 16 * sc)], sk, ss, back ? null : rim);
    if (C.pants) celSegs(ctx, [seg3(Hp, K, 20 * sc, 16 * sc, 19.5 * sc), seg3(K, F, 16 * sc, 13.5 * sc, 15.5 * sc)], back ? C.sockS : C.sock, back ? INK : C.sockS, back ? null : rim);
    else { const ks = mix(K, F, 0.12); cel(ctx, [ks, mix(K, F, 0.6), F], [14.5 * sc, 13.5 * sc, 11.5 * sc], back ? C.sockS : C.sock, back ? INK : C.sockS, back ? null : rim);
      const kd = norm(sub(F, K)), kn = [-kd[1], kd[0]]; ctx.lineCap = 'butt'; pl(ctx, [add(ks, mul(kn, 14 * sc)), sub(ks, mul(kn, 14 * sc))], 4 * sc, '#ffffff'); ctx.lineCap = 'round'; }
    if (isO) { ctx.fillStyle = INK; ctx.beginPath(); ctx.arc(K[0], K[1], 11 * sc, 0, TAU); ctx.fill(); ctx.fillStyle = '#4d5363'; ctx.beginPath(); ctx.arc(K[0], K[1], 7 * sc, 0, TAU); ctx.fill(); ctx.strokeStyle = 'rgba(40,50,70,.6)'; ctx.lineWidth = 2; pl(ctx, [mix(K, F, 0.25), mix(K, F, 0.8)], 2, 'rgba(60,70,90,.6)'); }
    if (!C.pants) { const kd = norm(sub(K, Hp)), kn = [-kd[1], kd[0]], hk = mix(Hp, K, 0.58); cel(ctx, [add(Hp, mul(kd, -12 * sc)), mix(Hp, K, 0.3), hk], [21 * sc, 21.5 * sc, 23.5 * sc], back ? C.shS : C.sh, back ? INK : C.shS, back ? null : rim);
      ctx.lineCap = 'butt'; pl(ctx, [add(add(hk, mul(kd, -3 * sc)), mul(kn, 22 * sc)), add(add(hk, mul(kd, -3 * sc)), mul(kn, -22 * sc))], 3.2 * sc, C.trim2 || 'rgba(0,0,0,.35)'); ctx.lineCap = 'round'; }
    const d = norm(sub(F, K)); let fw = [-d[1], d[0]]; if (fw[0] * fc < 0) fw = [d[1], -d[0]];
    const a = Math.atan2(fw[1], fw[0]); ctx.save(); ctx.translate(F[0], F[1]); ctx.rotate(a);
    const shoe = () => { ctx.beginPath(); ctx.moveTo(-16 * sc, -10 * sc); ctx.quadraticCurveTo(10 * sc, -15 * sc, 26 * sc, -4 * sc); ctx.quadraticCurveTo(38 * sc, 4 * sc, 30 * sc, 11 * sc); ctx.lineTo(-18 * sc, 11 * sc); ctx.quadraticCurveTo(-24 * sc, 0, -16 * sc, -10 * sc); ctx.closePath(); };
    shoe(); ctx.lineWidth = INKW * 1.5; ctx.strokeStyle = INK; ctx.stroke(); ctx.fillStyle = back ? C.shoeS : C.shoe; ctx.fill();
    ctx.fillStyle = back ? 'rgba(0,0,0,.3)' : 'rgba(0,0,0,.18)'; ctx.fillRect(-20 * sc, 5 * sc, 52 * sc, 6 * sc);
    ctx.fillStyle = C.acc; ctx.beginPath(); ctx.moveTo(-6 * sc, -2 * sc); ctx.quadraticCurveTo(12 * sc, -9 * sc, 24 * sc, 2 * sc); ctx.lineTo(18 * sc, 4 * sc); ctx.quadraticCurveTo(8 * sc, -3 * sc, -4 * sc, 2 * sc); ctx.closePath(); ctx.fill();
    if (isG) { ctx.fillStyle = INK; for (const sx of [-10, 2, 14]) ctx.fillRect(sx * sc, 11 * sc, 4 * sc, 5 * sc); }
    ctx.restore();
  };
  const H = J.H, S = J.Sh, Sp = J.Sp, up = J.up, side = [-J.dHi[1], J.dHi[0]];
  arm(J.ShB, J.eB, J.hB, true, st.handB || 'fist', 'hB');
  leg(J.HB, J.kB, J.fB, true, 'fB');
  // shorts / waist
  if (!C.pants) { const b = add(H, mul(J.dLo, -4 * sc)); cel(ctx, [add(b, mul(side, 20 * sc)), sub(b, mul(side, 20 * sc))], [12 * sc, 12 * sc], C.sh, C.shS, null); }
  else cel(ctx, [add(H, mul(side, 20 * sc)), sub(H, mul(side, 20 * sc))], [14 * sc, 14 * sc], C.sh, C.shS, null);
  leg(J.HF, J.kF, J.fF, false, 'fF');
  // torso: bendable spine, chest wider than waist, hem flaps with secondary motion
  const hemC = add(add(H, mul(J.dLo, -16 * sc)), mul(lag, 0.45));
  const tp = [hemC, mix(H, Sp, 0.5), Sp, mix(Sp, S, 0.6), add(S, mul(J.dHi, 5 * sc))];
  const tw = [26 * sc, 22.5 * sc, 27 * sc, 35 * sc, 31 * sc]; // athletic V: narrow waist, broad chest/lats
  const TP = torsoPath(J, hemC, sc, isE ? 1.12 : 1.1); const tpath = (c, dx = 0, dy = 0) => smoothClosed(c, TP.map(p => [p[0] + dx, p[1] + dy]));
  drawTorso(ctx, tpath, C, rim, sc, TP);
  ctx.save(); tpath(ctx); ctx.clip();
  // cloth folds
  ctx.strokeStyle = 'rgba(0,0,0,.28)'; ctx.lineWidth = 2.2 * sc; const fold = (u, k, L) => { const p = mix(H, S, u); ctx.beginPath(); ctx.moveTo(...add(p, mul(side, k * 10 * sc))); ctx.quadraticCurveTo(...add(add(p, mul(side, k * 18 * sc)), mul(J.dHi, 6 * sc)), ...add(add(p, mul(side, k * 24 * sc)), mul(J.dHi, L * sc))); ctx.stroke(); };
  fold(0.15, 1, 14); fold(0.3, -1, 12); fold(0.55, 1, -10);
  if (isG) { ctx.lineCap = 'butt'; pl(ctx, [add(mix(H, S, 0.95), mul(side, 30 * sc)), add(mix(H, S, 0.95), mul(side, -30 * sc))], 5 * sc, C.trim); pl(ctx, [add(hemC, mul(side, 30 * sc)), add(hemC, mul(side, -30 * sc))], 4 * sc, C.trim); ctx.lineCap = 'round'; }
  if (isE) { const p = mix(H, S, 0.62); const xg = st.xglow || 0; ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(J.l * fc); const k = 15 * sc;
    if (xg > 0) glow(ctx, fc * 4 * sc, 0, 80 * sc * (1 + xg), '90,220,255', 0.75 * xg);
    ctx.lineCap = 'butt'; ctx.strokeStyle = xg > 0.3 ? '#dffaff' : '#e8e8ee'; ctx.lineWidth = 6 * sc; ctx.beginPath(); ctx.moveTo(fc * 4 * sc - k, -k); ctx.lineTo(fc * 4 * sc + k, k); ctx.stroke(); ctx.lineWidth = 2.6 * sc; ctx.beginPath(); ctx.moveTo(fc * 4 * sc + k, -k); ctx.lineTo(fc * 4 * sc - k, k); ctx.stroke(); ctx.restore(); }
  if (isO) { const p = mix(H, S, 0.68); ctx.strokeStyle = 'rgba(40,50,70,.55)'; ctx.lineWidth = 2.5; pl(ctx, [add(p, mul(side, 24 * sc)), sub(p, mul(side, 24 * sc))], 2.5, 'rgba(40,50,70,.55)'); pl(ctx, [mix(H, S, 0.3), mix(H, S, 0.95)], 2.5, 'rgba(40,50,70,.4)');
    pl(ctx, [add(mix(H, S, 0.12), mul(side, 30 * sc)), add(mix(H, S, 0.12), mul(side, -30 * sc))], 12 * sc, '#15171d');
    glow(ctx, p[0], p[1], 36 * sc, '60,220,255', 0.7); ctx.fillStyle = '#7ff0ff'; ctx.beginPath(); ctx.arc(p[0], p[1], 6 * sc, 0, TAU); ctx.fill(); }
  if (st.dmg) { const R = (i) => hash(i * 7.3 + (isE ? 3 : 1)); for (let i = 0; i < 5; i++) { const p = add(mix(H, S, 0.15 + R(i) * 0.7), mul(side, (R(i + 9) - 0.5) * 38 * sc)), r = (6 + R(i + 4) * 9) * sc * st.dmg;
      ctx.fillStyle = C.skin; ctx.strokeStyle = INK; ctx.lineWidth = 2.5; ctx.beginPath(); for (let q = 0; q < 7; q++) { const a = q / 7 * TAU, rr = r * (0.5 + R(i * 6 + q) * 0.8); q ? ctx.lineTo(p[0] + Math.cos(a) * rr, p[1] + Math.sin(a) * rr) : ctx.moveTo(p[0] + Math.cos(a) * rr, p[1] + Math.sin(a) * rr); } ctx.closePath(); ctx.fill(); ctx.stroke(); }
    ctx.fillStyle = `rgba(30,25,30,${0.4 * st.dmg})`; ctx.beginPath(); ctx.ellipse(H[0], H[1] - 30 * sc, 28 * sc, 15 * sc, 0.5, 0, TAU); ctx.fill(); }
  if (C.num) { const p = mix(H, S, 0.58); ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(J.l * fc); ctx.font = `${30 * sc}px MB`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineWidth = 4; ctx.strokeStyle = '#5a0010'; ctx.strokeText(C.num, fc * 6 * sc, 0); ctx.fillStyle = C.numC; ctx.fillText(C.num, fc * 6 * sc, 0); ctx.restore(); }
  ctx.restore();
  // collar + neck
  { const n0 = add(S, mul(J.dHi, 4 * sc)), n1 = add(S, mul(J.dHi, 24 * sc)); cel(ctx, [n0, n1], [13 * sc, 11.5 * sc], C.skin, C.skinS, null); ctx.fillStyle = 'rgba(60,25,15,.35)'; ctx.beginPath(); ctx.arc(n1[0], n1[1], 11 * sc, 0, TAU); ctx.fill(); }
  { const cc = add(S, mul(J.dHi, 7 * sc)); ctx.lineCap = 'round'; pl(ctx, [add(cc, mul(side, 21 * sc)), sub(cc, mul(side, 21 * sc))], 15 * sc, INK); pl(ctx, [add(cc, mul(side, 21 * sc)), sub(cc, mul(side, 21 * sc))], 8.5 * sc, C.trim); }
  ctx.save(); const hs = SK.HR * sc / 118 * (st.hsq || 1); ctx.translate(J.Hd[0], J.Hd[1]); ctx.rotate(J.ha + (st.hrot || 0)); ctx.scale(fc * hs * (st.hsx || 1), hs / (st.hsx || 1));
  if (st.wind == null) st.wind = clamp((st.vel || [0, 0])[0] * fc * 0.0015, -1, 2.5) + Math.sin(t * 3.1) * 0.15;
  st.rimSide = 1;
  if (isE) muskHead(ctx, st, t); else if (isO) robotHead(ctx, st, t); else ronaldoHead(ctx, st, t);
  ctx.restore();
  if (!isO) { const cc = add(S, mul(J.dHi, 6 * sc)); ctx.lineCap = 'round'; pl(ctx, [add(cc, mul(side, 22 * sc)), sub(cc, mul(side, 22 * sc))], 13 * sc, INK); pl(ctx, [add(cc, mul(side, 22 * sc)), sub(cc, mul(side, 22 * sc))], 7.5 * sc, C.trim); }
  arm(J.ShF, J.eF, J.hF, false, st.hand || 'fist', 'hF');
  ctx.restore();
}
export function drawGhost(ctx, J, rgb, a) {
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; const c = `rgba(${rgb},${a})`, w = 26 * J.sc;
  pl(ctx, [J.ShB, J.eB, J.hB], w, c); pl(ctx, [J.HB, J.kB, J.fB], w, c); pl(ctx, [J.H, J.Sp, J.Sh], w * 2, c); pl(ctx, [J.HF, J.kF, J.fF], w, c); pl(ctx, [J.ShF, J.eF, J.hF], w, c);
  ctx.beginPath(); ctx.arc(J.Hd[0], J.Hd[1], SK.HR * J.sc * 1.1, 0, TAU); ctx.fillStyle = c; ctx.fill(); ctx.restore();
}
