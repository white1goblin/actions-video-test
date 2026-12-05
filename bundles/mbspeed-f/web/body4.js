// v4 anatomical limbs: muscle-profile arm/leg silhouettes, cloth sleeves/shorts/socks/jeans, real fists & open hands, boots.
import { TAU, clamp, lerp, add, sub, mul, norm, len, INK } from './core.js';

const Pm = (a, b, u) => [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u];
// closed / open Catmull-Rom path
export function spl(ctx, P, closed = true, keep = false, dx = 0, dy = 0) {
  const n = P.length; if (!keep) ctx.beginPath(); const g = i => closed ? P[(i + n) % n] : P[clamp(i, 0, n - 1)], k = 1 / 6;
  ctx.moveTo(P[0][0] + dx, P[0][1] + dy); const m = closed ? n : n - 1;
  for (let i = 0; i < m; i++) { const p0 = g(i - 1), p1 = g(i), p2 = g(i + 1), p3 = g(i + 2);
    ctx.bezierCurveTo(p1[0] + (p2[0] - p0[0]) * k + dx, p1[1] + (p2[1] - p0[1]) * k + dy, p2[0] - (p3[0] - p1[0]) * k + dx, p2[1] - (p3[1] - p1[1]) * k + dy, p2[0] + dx, p2[1] + dy); }
  if (closed) ctx.closePath();
}
// "front" normal of a bone (anterior side: biceps / quad / shin), continuous in direction -> no flipping
export const frontN = (a, b, fc) => { const d = norm(sub(b, a)); return [fc * d[1], -fc * d[0]]; };
// outline of one bone segment from a width profile [[u, wFront, wBack], ...] with rounded caps
export function segPts(A, B, nf, prof, sc, ext0 = 0, ext1 = 0) {
  const d = norm(sub(B, A)), L = len(sub(B, A)); const F = [], Bk = [];
  const at = (u) => add(A, mul(d, u * L));
  for (const [u, wf, wb] of prof) { const p = at(u); F.push(add(p, mul(nf, wf * sc))); Bk.push(sub(p, mul(nf, wb * sc))); }
  const cap = (pr, dir, from) => { const [u, wf, wb] = pr, r = (wf + wb) / 2 * sc, c = add(at(u), mul(nf, (wf - wb) / 2 * sc)), o = [];
    for (const th of [0.4, 0.9, 1.5708, 2.24, 2.74]) { const a = from ? th : Math.PI - th; o.push(add(c, add(mul(nf, Math.cos(a) * r), mul(dir, Math.sin(a) * r * 0.85)))); } return o; };
  const capB = cap(prof[prof.length - 1], d, true), capA = cap(prof[0], mul(d, -1), false);
  return [...F, ...capB, ...Bk.reverse(), ...capA];
}
const unionPath = (ctx, shapes, dx = 0, dy = 0) => { ctx.beginPath(); for (const s of shapes) spl(ctx, s, true, true, dx, dy); };
// cel-shade a union of shapes: ink outline, base, hard shadow crescent on the SHD side, light-side sheen, coloured rim
export function celUnion(ctx, shapes, C, SHD, w, sc, opt = {}) {
  const ink = opt.ink != null ? opt.ink : 4.4;
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  if (ink > 0) { unionPath(ctx, shapes); ctx.strokeStyle = INK; ctx.lineWidth = ink * 2 * Math.max(0.6, Math.min(1.3, sc)); ctx.stroke(); }
  unionPath(ctx, shapes); ctx.fillStyle = C.shade; ctx.fill();
  ctx.save(); unionPath(ctx, shapes); ctx.clip();
  const k = w * sc * (opt.sk || 0.62); unionPath(ctx, shapes, -SHD[0] * k, -SHD[1] * k); ctx.fillStyle = C.base; ctx.fill();
  if (C.deep) { const k2 = w * sc * 0.18; ctx.save(); for (const s of shapes) { ctx.beginPath(); ctx.rect(-1e4, -1e4, 2e4, 2e4); spl(ctx, s, true, true, -SHD[0] * k2, -SHD[1] * k2); ctx.clip('evenodd'); } ctx.fillStyle = C.deep; ctx.globalAlpha *= 0.35; ctx.fillRect(-1e4, -1e4, 2e4, 2e4); ctx.restore(); }
  if (C.hi) { const k3 = w * sc * 0.32; ctx.save(); for (const s of shapes) { ctx.beginPath(); ctx.rect(-1e4, -1e4, 2e4, 2e4); spl(ctx, s, true, true, SHD[0] * k3, SHD[1] * k3); ctx.clip('evenodd'); } ctx.fillStyle = C.hi; ctx.fillRect(-1e4, -1e4, 2e4, 2e4); ctx.restore(); }
  if (opt.detail) opt.detail();
  if (opt.rim) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; const r = (opt.rimW || 3.2) * sc;
    for (const s of shapes) { ctx.beginPath(); ctx.rect(-1e4, -1e4, 2e4, 2e4); spl(ctx, s, true, true, SHD[0] * r, SHD[1] * r); ctx.clip('evenodd'); } ctx.fillStyle = opt.rim; ctx.fillRect(-1e4, -1e4, 2e4, 2e4); ctx.restore(); }
  ctx.restore();
}
const line = (ctx, P, w, col) => { spl(ctx, P, false); ctx.strokeStyle = col; ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.stroke(); };
const along = (A, B, nf, u, o, sc) => add(Pm(A, B, u), mul(nf, o * sc));

// ---------------- profiles (half widths, body units) ----------------
const UA0 = [[0, 11.5, 11.5], [0.22, 10.8, 11.2], [0.45, 11.2, 10.4], [0.62, 10.6, 9.4], [0.82, 8.6, 8.4], [1, 7.4, 7.6]];   // deltoid -> biceps(front)/triceps(back) -> elbow
const FA0 = [[0, 7.6, 7.8], [0.16, 8.6, 9.2], [0.36, 8.2, 8.2], [0.62, 6.6, 6.8], [0.86, 5.4, 5.4], [1, 5.0, 5.0]];           // forearm bulge near elbow -> wrist
const TH0 = [[0, 15.5, 14.5], [0.3, 14.4, 13.6], [0.6, 12.2, 11.6], [0.85, 9.6, 9.4], [1, 8.8, 8.8]];                         // quad / hamstring -> knee
const SH0 = [[0, 8.6, 8.8], [0.22, 8.4, 11.6], [0.42, 7.8, 10.6], [0.7, 6.2, 7.2], [0.92, 5.4, 5.6], [1, 5.4, 5.4]];            // shin (front) / calf (back) -> ankle
const SCP = (P, k) => P.map(([u, a, b]) => [u, a * k, b * k]);
const UA = SCP(UA0, 1.32), FA = SCP(FA0, 1.25), TH = SCP(TH0, 1.15), SH = SCP(SH0, 1.18);
const PANT_T = [[-0.04, 16.8, 16.2], [0.4, 15.4, 14.8], [0.8, 12.6, 12.4], [1, 12.2, 12.2]];
const PANT_S = [[0, 12.2, 12.4], [0.4, 11.4, 12.4], [0.8, 11.2, 11.6], [1.04, 12.6, 12.4]];
const widen = (prof, a, b = a, u0 = -1, u1 = 2, flare = 0) => prof.filter(p => p[0] >= u0 && p[0] <= u1).map(([u, f, k]) => [u, f + a + flare * Math.max(0, (u - u0) / (u1 - u0)) ** 3, k + b + flare * Math.max(0, (u - u0) / (u1 - u0)) ** 3]);
const clipProf = (prof, u0, u1) => { const o = []; const s = (u) => { let i = 0; while (i < prof.length - 2 && prof[i + 1][0] < u) i++; const a = prof[i], b = prof[i + 1], r = clamp((u - a[0]) / (b[0] - a[0]), 0, 1); return [u, lerp(a[1], b[1], r), lerp(a[2], b[2], r)]; };
  o.push(s(u0)); for (const p of prof) if (p[0] > u0 && p[0] < u1) o.push(p); o.push(s(u1)); return o; };

// ---------------- hands ----------------
// local frame: origin wrist, +x along the forearm, -y = back of the hand
function handFrame(ctx, p, d, nb, s) { ctx.transform(d[0] * s, d[1] * s, -nb[0] * s, -nb[1] * s, p[0], p[1]); }
const FIST = [[0, -5.6], [7, -8.6], [15, -10.2], [21.5, -10.4], [25.2, -8.2], [26.6, -3.4], [26.4, 1.6], [25.4, 6.2], [22.6, 9.6], [16, 10.6], [8.5, 10.2], [3, 8], [0, 5.4]];
export function drawFist(ctx, p, d, nb, sc, C, back, SHD, rim, ink = 4.4) {
  const s = sc * 1.14; ctx.save(); handFrame(ctx, p, d, nb, s);
  const lw = ink / 1.05;
  const skin = back ? C.skinS : C.skin, shade = back ? C.skinD : C.skinS, dark = C.skinD;
  // local light dir
  const det = d[0] * (-nb[1]) - d[1] * (-nb[0]); const ldx = (SHD[0] * (-nb[1]) - SHD[1] * (-nb[0])) / det, ldy = (d[0] * SHD[1] - d[1] * SHD[0]) / det;
  spl(ctx, FIST); ctx.lineWidth = lw * 2; ctx.strokeStyle = INK; ctx.lineJoin = 'round'; ctx.stroke(); ctx.fillStyle = shade; ctx.fill();
  ctx.save(); spl(ctx, FIST); ctx.clip(); spl(ctx, FIST, true, false, -ldx * 5.5, -ldy * 5.5); ctx.fillStyle = skin; ctx.fill();
  // finger segments seen from the side: 4 stacked rounded fronts with creases
  ctx.strokeStyle = 'rgba(70,30,18,.75)'; ctx.lineWidth = 1.5;
  for (const y of [-4.6, 0.2, 4.6]) { ctx.beginPath(); ctx.moveTo(26.6, y); ctx.quadraticCurveTo(22, y + 0.9, 17.5, y + 0.2); ctx.stroke(); }
  ctx.fillStyle = 'rgba(80,35,20,.28)'; ctx.beginPath(); ctx.moveTo(17, -9.8); ctx.quadraticCurveTo(15.6, 0, 17.2, 10.4); ctx.lineTo(13.5, 10.4); ctx.quadraticCurveTo(12, 0, 13.6, -9.8); ctx.fill(); // fold between back of hand and fingers
  // knuckle highlights
  ctx.fillStyle = 'rgba(255,240,220,.35)'; for (const [x, y] of [[22, -8.6], [24.4, -5.2]]) { ctx.beginPath(); ctx.ellipse(x, y, 2.4, 1.3, -0.5, 0, TAU); ctx.fill(); }
  // tendon line on the back of the hand
  ctx.strokeStyle = 'rgba(80,35,20,.35)'; ctx.lineWidth = 1.1; ctx.beginPath(); ctx.moveTo(3, -5.2); ctx.quadraticCurveTo(10, -7.6, 18, -8.6); ctx.stroke();
  if (rim) { ctx.globalCompositeOperation = 'lighter'; ctx.beginPath(); ctx.rect(-100, -100, 200, 200); spl(ctx, FIST, true, true, ldx * 2.6, ldy * 2.6); ctx.fillStyle = rim; ctx.fill('evenodd'); ctx.globalCompositeOperation = 'source-over'; }
  ctx.restore();
  // thumb wrapped across the folded fingers
  const THB = [[6, 7.2], [11, 5.4], [17.5, 3.6], [22.4, 3.2], [24.2, 5.4], [22.6, 8.4], [16.5, 9.8], [9.5, 10.6]];
  spl(ctx, THB); ctx.lineWidth = lw * 1.3; ctx.strokeStyle = INK; ctx.stroke(); ctx.fillStyle = skin; ctx.fill();
  ctx.save(); spl(ctx, THB); ctx.clip(); ctx.fillStyle = shade; ctx.globalAlpha = 0.8; ctx.fillRect(0, 7.4, 30, 6); ctx.globalAlpha = 1;
  ctx.fillStyle = 'rgba(255,230,215,.6)'; ctx.beginPath(); ctx.ellipse(21.4, 4.9, 2.2, 1.3, -0.1, 0, TAU); ctx.fill(); ctx.restore();
  ctx.strokeStyle = 'rgba(60,25,15,.7)'; ctx.lineWidth = 1; ctx.beginPath(); ctx.ellipse(21.4, 4.9, 2.3, 1.4, -0.1, 0, TAU); ctx.stroke();
  ctx.restore();
}
const PALM = [[0, -5.4], [6, -7.4], [13.5, -8], [15.6, -2], [15.4, 4.6], [12.5, 8.4], [6, 8.6], [0, 5.6]];
export function drawOpenHand(ctx, p, d, nb, sc, C, back, SHD, rim, ink = 4.4) {
  const s = sc * 1.14; ctx.save(); handFrame(ctx, p, d, nb, s);
  const lw = ink / 1.05, skin = back ? C.skinS : C.skin, shade = back ? C.skinD : C.skinS;
  const F = [[13.5, -6.2, 12.5, -0.12], [15.2, -2.2, 14, -0.02], [15.4, 1.9, 13.2, 0.08], [14.4, 5.6, 10.6, 0.2]], fp = [];
  for (const [x, y, L, a] of F) { const c = Math.cos(a), si = Math.sin(a), q = (u, o) => [x + c * L * u - si * o, y + si * L * u + c * o];
    fp.push([q(-0.1, -2.5), q(0.45, -2.45), q(0.85, -2.1), q(1, -1.1), q(1.03, 0.3), q(0.92, 1.9), q(0.45, 2.3), q(-0.1, 2.4)]); }
  const th = (() => { const x = 4, y = 6.2, a = 0.95, L = 12, c = Math.cos(a), si = Math.sin(a), q = (u, o) => [x + c * L * u - si * o, y + si * L * u + c * o]; return [q(-0.1, -3.2), q(0.5, -2.8), q(0.95, -1.8), q(1.05, 0.4), q(0.9, 2.4), q(0.4, 3.2), q(-0.1, 3.4)]; })();
  const all = [PALM, ...fp, th];
  ctx.beginPath(); for (const a of all) spl(ctx, a, true, true); ctx.lineWidth = lw * 2; ctx.strokeStyle = INK; ctx.lineJoin = 'round'; ctx.stroke();
  ctx.beginPath(); for (const a of all) spl(ctx, a, true, true); ctx.fillStyle = skin; ctx.fill();
  // separations between fingers + palm shading
  ctx.save(); ctx.beginPath(); for (const a of all) spl(ctx, a, true, true); ctx.clip();
  ctx.fillStyle = shade; ctx.globalAlpha = 0.75; ctx.beginPath(); ctx.ellipse(8, 5.5, 8, 4, 0.2, 0, TAU); ctx.fill(); ctx.globalAlpha = 1;
  ctx.strokeStyle = 'rgba(70,30,18,.8)'; ctx.lineWidth = 1.3; for (let i = 0; i < fp.length - 1; i++) { const a = F[i], b = F[i + 1]; ctx.beginPath(); ctx.moveTo(14.2, (a[1] + b[1]) / 2); ctx.lineTo(14.2 + Math.min(a[2], b[2]) * 0.82, (a[1] + b[1]) / 2 + (a[3] + b[3]) * 4); ctx.stroke(); }
  ctx.strokeStyle = 'rgba(80,35,20,.45)'; ctx.lineWidth = 1; for (const [x, y, L, a] of F) { ctx.beginPath(); ctx.moveTo(x + L * 0.55, y - 2 + a * 6); ctx.lineTo(x + L * 0.55, y + 2 + a * 6); ctx.stroke(); }
  if (rim) { ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = rim; ctx.globalAlpha = 0.6; ctx.fillRect(0, -9, 30, 2.4); ctx.globalCompositeOperation = 'source-over'; }
  ctx.restore(); ctx.restore();
}

// ---------------- arm ----------------
// S shoulder, E elbow, Hn wrist. sleeve: {u, base, shade, trim, hi}
export function drawArm(ctx, S, E, Hn, fc, sc, C, back, SHD, rim, sleeve, hand, lag = [0, 0]) {
  const n1 = frontN(S, E, fc), n2 = frontN(E, Hn, fc);
  const skin = back ? { base: C.skinS, shade: C.skinD, hi: null } : { base: C.skin, shade: C.skinS, hi: 'rgba(255,235,210,.28)', deep: C.skinD };
  const up = segPts(S, E, n1, UA, sc), fo = segPts(E, Hn, n2, FA, sc);
  celUnion(ctx, [up, fo], skin, SHD, 11, sc, { rim: back ? null : rim, detail: () => {
    const lc = back ? 'rgba(40,15,8,.35)' : 'rgba(90,40,22,.5)';
    line(ctx, [along(S, E, n1, 0.42, 6.5, sc), along(S, E, n1, 0.62, 8.4, sc), along(S, E, n1, 0.84, 5.2, sc)], 1.6 * sc, lc);   // biceps edge
    line(ctx, [along(S, E, n1, 0.5, -6.8, sc), along(S, E, n1, 0.78, -5.6, sc)], 1.4 * sc, lc);                                  // triceps
    line(ctx, [along(E, Hn, n2, 0.06, -6, sc), along(E, Hn, n2, 0.3, -5.4, sc), along(E, Hn, n2, 0.62, -2.2, sc)], 1.5 * sc, lc); // forearm muscle
    line(ctx, [along(E, Hn, n2, 0.12, 5, sc), along(E, Hn, n2, 0.4, 4.2, sc)], 1.2 * sc, lc);
    line(ctx, [along(S, E, n1, 0.97, -4, sc), along(E, Hn, n2, 0.04, -5, sc)], 1.3 * sc, lc);                                   // elbow point
  } });
  // hand
  const d = norm(sub(Hn, E)), nb = mul(n2, -1);
  if (hand === 'palm') drawOpenHand(ctx, add(Hn, mul(d, -1.5 * sc)), d, nb, sc, C, back, SHD, back ? null : rim);
  else drawFist(ctx, add(Hn, mul(d, -2.5 * sc)), d, nb, sc, C, back, SHD, back ? null : rim);
  // sleeve over the upper arm: drapes, slightly flared hem, flap with secondary motion
  if (sleeve) {
    const u1 = sleeve.u, flap = mul(lag, 0.08 * sc), Ep = add(Pm(S, E, u1), flap);
    const prof = sleeve.prof || [[-0.16, 18, 18], [0.2, 17.2, 17.8], [0.6, 16.8, 17.2], [1, 17.6, 18.2]];
    const sh = segPts(add(S, mul(norm(sub(E, S)), (sleeve.back0 != null ? sleeve.back0 : -2) * sc)), Ep, n1, prof.map(([u, a, b]) => [u, a, b]), sc);
    const col = back ? { base: sleeve.shade, shade: sleeve.dark || INK, hi: null } : { base: sleeve.base, shade: sleeve.shade, hi: sleeve.hi, deep: sleeve.dark };
    celUnion(ctx, [sh], col, SHD, 14, sc, { rim: back ? null : rim, detail: () => {
      const fl = back ? 'rgba(0,0,0,.35)' : 'rgba(0,0,0,.3)';
      line(ctx, [along(S, Ep, n1, 0.25, -11, sc), along(S, Ep, n1, 0.55, -6, sc), along(S, Ep, n1, 0.8, -9, sc)], 1.6 * sc, fl);  // fold from the armpit
      line(ctx, [along(S, Ep, n1, 0.45, 9, sc), along(S, Ep, n1, 0.75, 5, sc)], 1.4 * sc, fl);
      if (sleeve.trim) { const hd = norm(sub(Ep, S)); ctx.lineCap = 'butt'; const tw = sleeve.prof ? sleeve.prof[sleeve.prof.length - 1][1] + 0.5 : 18.5; const a = add(add(Ep, mul(hd, -3.4 * sc)), mul(n1, tw * sc)), b = add(add(Ep, mul(hd, -3.4 * sc)), mul(n1, -(tw + 0.5) * sc)); line(ctx, [a, b], 4.2 * sc, back ? sleeve.trimS || sleeve.trim : sleeve.trim); }
    } });
  }
}
// ---------------- leg ----------------
export function drawLeg(ctx, Hp, K, F, fc, sc, C, back, SHD, rim, isG, lag = [0, 0]) {
  const n1 = frontN(Hp, K, fc), n2 = frontN(K, F, fc);
  const rimL = back ? null : rim;
  if (isG) {
    const skin = back ? { base: C.skinS, shade: C.skinD } : { base: C.skin, shade: C.skinS, hi: 'rgba(255,235,210,.25)', deep: C.skinD };
    const th = segPts(Hp, K, n1, TH, sc), sh = segPts(K, F, n2, SH, sc);
    celUnion(ctx, [th, sh], skin, SHD, 14, sc, { rim: rimL, detail: () => { const lc = back ? 'rgba(40,15,8,.35)' : 'rgba(90,40,22,.5)';
      line(ctx, [along(Hp, K, n1, 0.86, 7, sc), along(Hp, K, n1, 1.0, 9.6, sc), along(K, F, n2, 0.1, 8.4, sc)], 1.5 * sc, lc); // kneecap
      line(ctx, [along(Hp, K, n1, 0.7, 4, sc), along(Hp, K, n1, 0.9, 2, sc)], 1.2 * sc, lc); } });
    // socks (shin), green top band
    const sk = segPts(add(K, mul(norm(sub(F, K)), 6 * sc)), F, n2, widen(clipProf(SH, 0.06, 1), 1.4).map(([u, a, b]) => [(u - 0.06) / 0.94, a, b]), sc);
    celUnion(ctx, [sk], back ? { base: C.sockS, shade: INK } : { base: C.sock, shade: C.sockS, hi: 'rgba(255,190,180,.3)', deep: '#4a0410' }, SHD, 12, sc, { rim: rimL, detail: () => {
      const a = Pm(K, F, 0.16), b = Pm(K, F, 0.24); ctx.lineCap = 'butt';
      ctx.strokeStyle = back ? C.shS : C.trim; ctx.lineWidth = 4.8 * sc; ctx.beginPath(); ctx.moveTo(...add(a, mul(n2, 14 * sc))); ctx.lineTo(...add(a, mul(n2, -16 * sc))); ctx.stroke();
      ctx.strokeStyle = back ? 'rgba(0,0,0,.4)' : 'rgba(0,0,0,.28)'; ctx.lineWidth = 1.4 * sc; line(ctx, [along(K, F, n2, 0.45, -9, sc), along(K, F, n2, 0.6, -5, sc)], 1.3 * sc, 'rgba(0,0,0,.3)');
      line(ctx, [along(K, F, n2, 0.82, 4, sc), along(K, F, n2, 0.9, -2, sc), along(K, F, n2, 0.86, -5, sc)], 1.2 * sc, 'rgba(0,0,0,.3)');
      void b; } });
    // shorts over the thigh: flared hem with trim, flap
    const flap = mul(lag, 0.06 * sc), Hm = add(Pm(Hp, K, 0.6), flap);
    const shp = segPts(add(Hp, mul(norm(sub(K, Hp)), -14 * sc)), Hm, n1, [[0, 18.5, 17.5], [0.5, 18, 17], [1, 19.6, 18.8]], sc);
    celUnion(ctx, [shp], back ? { base: C.shS, shade: INK } : { base: C.sh, shade: C.shS, hi: 'rgba(160,255,190,.22)', deep: '#032412' }, SHD, 16, sc, { rim: rimL, detail: () => {
      const hd = norm(sub(Hm, Hp)); ctx.lineCap = 'butt'; const a = add(add(Hm, mul(hd, -3 * sc)), mul(n1, 19 * sc)), b = add(add(Hm, mul(hd, -3 * sc)), mul(n1, -19 * sc));
      line(ctx, [a, b], 3.4 * sc, back ? '#6e0a18' : (C.trim2 || '#c8102e'));
      line(ctx, [along(Hp, Hm, n1, 0.3, 10, sc), along(Hp, Hm, n1, 0.62, 5, sc), along(Hp, Hm, n1, 0.85, 9, sc)], 1.5 * sc, 'rgba(0,0,0,.3)');
      line(ctx, [along(Hp, Hm, n1, 0.5, -12, sc), along(Hp, Hm, n1, 0.9, -15, sc)], 1.4 * sc, 'rgba(0,0,0,.28)'); } });
  } else {
    // jeans: straight cut, knee + ankle wrinkles, hem breaking over the shoe
    const th = segPts(Hp, K, n1, PANT_T, sc), sh = segPts(K, F, n2, PANT_S, sc);
    celUnion(ctx, [th, sh], back ? { base: C.sockS, shade: '#06080f' } : { base: C.sock, shade: C.sockS, hi: 'rgba(150,170,220,.18)', deep: '#05070d' }, SHD, 14, sc, { rim: rimL, detail: () => {
      const lc = 'rgba(0,0,0,.45)', lh = back ? 'rgba(120,140,190,.08)' : 'rgba(140,160,210,.22)';
      for (const [u, o] of [[0.84, -10], [0.93, -12], [0.98, -8]]) line(ctx, [along(Hp, K, n1, u, o, sc), along(Hp, K, n1, u + 0.06, o + 7, sc), along(K, F, n2, 0.05, o + 12, sc)], 1.5 * sc, lc);
      line(ctx, [along(Hp, K, n1, 0.85, 8, sc), along(K, F, n2, 0.08, 9, sc)], 1.4 * sc, lc);
      for (const v of [0.84, 0.92]) line(ctx, [along(K, F, n2, v, -11, sc), along(K, F, n2, v + 0.03, 0, sc), along(K, F, n2, v - 0.01, 10, sc)], 1.3 * sc, lc);
      line(ctx, [along(Hp, K, n1, 0.1, 6, sc), along(Hp, K, n1, 0.6, 9, sc)], 2 * sc, lh);
      line(ctx, [along(Hp, K, n1, 0.05, -3, sc), along(Hp, K, n1, 0.95, -1, sc), along(K, F, n2, 0.95, 1, sc)], 1.1 * sc, back ? 'rgba(0,0,0,.25)' : 'rgba(180,150,90,.25)'); // seam
    } });
  }
}
// ---------------- shoes ----------------
export function drawShoe(ctx, K, F, fc, sc, C, back, SHD, rim, isG) {
  const d = norm(sub(F, K)); let fw = [-d[1], d[0]]; if (fw[0] * fc < 0) fw = [d[1], -d[0]];
  ctx.save(); ctx.translate(F[0], F[1]); ctx.transform(fw[0] * sc, fw[1] * sc, d[0] * sc, d[1] * sc, 0, 0);
  const shp = isG ? [[-13, -11], [-4, -12], [6, -10.5], [16, -6.5], [27, -3], [33, 1.5], [32, 7], [20, 9.4], [0, 9.6], [-14, 9], [-17, 2], [-16, -6]]
                  : [[-13, -12], [-2, -13], [8, -11], [18, -6.5], [28, -3.6], [34, 1.8], [33, 9], [18, 11], [0, 11.2], [-15, 10.6], [-18, 3], [-17, -7]];
  const base = back ? C.shoeS : C.shoe, shade = back ? (isG ? '#7b7e88' : '#050507') : C.shoeS;
  spl(ctx, shp); ctx.lineWidth = 8.4; ctx.strokeStyle = INK; ctx.lineJoin = 'round'; ctx.stroke(); ctx.fillStyle = shade; ctx.fill();
  ctx.save(); spl(ctx, shp); ctx.clip();
  spl(ctx, shp, true, false, 0, -3.6); ctx.fillStyle = base; ctx.fill();
  // sole + heel
  ctx.fillStyle = isG ? (back ? '#8a6a20' : C.acc) : (back ? '#2a2a30' : '#d9d6cf'); ctx.fillRect(-20, isG ? 6.2 : 7.4, 60, 6);
  ctx.strokeStyle = 'rgba(0,0,0,.6)'; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(-20, isG ? 6.2 : 7.4); ctx.lineTo(40, isG ? 6.2 : 7.4); ctx.stroke();
  if (isG) { // swoosh-like stripe + toe sheen
    ctx.fillStyle = back ? 'rgba(140,110,40,.8)' : C.acc; ctx.beginPath(); ctx.moveTo(-10, 2); ctx.quadraticCurveTo(8, 4, 26, -3.5); ctx.quadraticCurveTo(12, 1, -6, -1); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = 'rgba(0,0,0,.35)'; ctx.lineWidth = 1; for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.moveTo(-2 + i * 4, -11 + i * 0.6); ctx.lineTo(2 + i * 4, -8 + i * 0.6); ctx.stroke(); }
  } else { // laces + toe cap
    ctx.strokeStyle = back ? 'rgba(80,80,90,.4)' : 'rgba(170,170,185,.55)'; ctx.lineWidth = 1.4; for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.moveTo(-1 + i * 5, -11 + i * 1.4); ctx.lineTo(4 + i * 5, -9 + i * 1.4); ctx.stroke(); }
    ctx.strokeStyle = 'rgba(0,0,0,.6)'; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(20, -5.6); ctx.quadraticCurveTo(22, 2, 21, 7.4); ctx.stroke(); }
  if (!back) { ctx.fillStyle = 'rgba(255,255,255,.35)'; ctx.beginPath(); ctx.ellipse(24, -3, 5, 1.6, 0.35, 0, TAU); ctx.fill(); }
  if (rim && !back) { ctx.globalCompositeOperation = 'lighter'; ctx.beginPath(); ctx.rect(-60, -60, 120, 120); spl(ctx, shp, true, true, 0, 2.5); ctx.fillStyle = rim; ctx.fill('evenodd'); }
  ctx.restore();
  if (isG) { ctx.fillStyle = INK; for (const sx of [-10, 3, 16, 26]) { ctx.beginPath(); ctx.moveTo(sx - 2, 11.5); ctx.lineTo(sx + 2, 11.5); ctx.lineTo(sx + 1.2, 15); ctx.lineTo(sx - 1.2, 15); ctx.closePath(); ctx.fill(); } }
  ctx.restore();
}
