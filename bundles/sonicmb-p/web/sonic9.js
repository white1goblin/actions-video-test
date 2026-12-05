// Sonic-style blue hedgehog, drawn in code (flat HITSTOP cartoon look). Head local space = fig6 head space:
// face toward +x, skull centre ~(0,-10), chin ~(80,120); scaled by the body code. st.super -> golden form.
import { TAU, clamp, lerp, sub, add, mul, norm, mix, rg, lg, glow, INK, hash } from './core.js';
const LW = 7;
function spline(ctx, P, closed = true, keep = false, ten = 0.5) {
  const n = P.length; if (!keep) ctx.beginPath(); const g = i => closed ? P[(i + n) % n] : P[clamp(i, 0, n - 1)];
  ctx.moveTo(P[0][0], P[0][1]); const m = closed ? n : n - 1;
  for (let i = 0; i < m; i++) { const p0 = g(i - 1), p1 = g(i), p2 = g(i + 1), p3 = g(i + 2);
    ctx.bezierCurveTo(p1[0] + (p2[0] - p0[0]) * ten / 3, p1[1] + (p2[1] - p0[1]) * ten / 3, p2[0] - (p3[0] - p1[0]) * ten / 3, p2[1] - (p3[1] - p1[1]) * ten / 3, p2[0], p2[1]); }
  if (closed) ctx.closePath(); }
const poly = (ctx, P) => { ctx.beginPath(); P.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath(); };
function inkFill(ctx, path, fill, lw = LW) { path(); ctx.fillStyle = fill; ctx.fill(); ctx.lineWidth = lw; ctx.strokeStyle = INK; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke(); }
function line(ctx, P, w, col = INK) { ctx.strokeStyle = col; ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; spline(ctx, P, false); ctx.stroke(); }
export const SPAL = {
  N: { blue: '#1f62e6', blueS: '#123f9e', blueH: '#5d95ff', peach: '#f4cba2', peachS: '#d39c74', iris: '#2fbf4a', irisD: '#0d6a22', glow: '80,200,255', ear: '#f0a8a0' },
  U: { blue: '#ffd640', blueS: '#d9a014', blueH: '#fff2a8', peach: '#f8d6ae', peachS: '#dca878', iris: '#e8202c', irisD: '#7a0710', glow: '255,220,80', ear: '#ffe7a0' },
};
const EXP = { // lid (1 open), sl (angry slant), m mouth
  smirk: { lid: 0.86, sl: 0.25, m: 'smirk' }, serious: { lid: 0.8, sl: 0.4, m: 'flat' }, angry: { lid: 0.82, sl: 0.85, m: 'clench' }, shout: { lid: 1, sl: 0.7, m: 'shout' },
  yell: { lid: 1, sl: 0.8, m: 'yell' }, grin: { lid: 0.8, sl: 0.15, m: 'grin' }, shock: { lid: 1.15, sl: -0.3, m: 'o' }, pain: { lid: 0, sl: 0, m: 'pain' }, talk: { lid: 0.86, sl: 0.2, m: 'flat' },
  pant: { lid: 0.55, sl: 0, m: 'o' }, wink: { lid: 0.86, sl: 0.2, m: 'smirk', wink: 1 } };
const exprOf = st => { const a = EXP[st.expr] || EXP.serious; if (!st.expr2 || st.ew == null || st.ew >= 1) return a; const b = EXP[st.expr2] || a, u = st.ew; return { lid: lerp(b.lid, a.lid, u), sl: lerp(b.sl, a.sl, u), m: u < 0.5 ? b.m : a.m, wink: u < 0.5 ? b.wink : a.wink }; };
// quill polygon (behind the skull). sup lifts the tips up/back (Super form)
function quills(sup, wind) { const up = sup * 1, w = wind * 10;
  const T = (x, y, k = 1) => [x + 70 * up * k - w * k, y - 150 * up * k + Math.abs(x) * 0.25 * up * k];
  return [[34, -126], [-30, -146], T(-150, -206, 0.6), [-86, -118], T(-262, -132, 0.9), [-108, -64], T(-292, -24, 1.1), [-112, -4], T(-262, 84, 1.25), [-92, 44], T(-170, 160, 1.3), [-44, 82], [-4, 96]]; }
const BL = (t, seed) => { const ph = (t * 0.31 + seed * 0.37) % 1; return ph < 0.03 ? 1 - Math.abs(ph / 0.015 - 1) : 0; };
export function sonicHead(ctx, st, t) {
  const sup = st.super || 0, P = sup > 0.5 ? SPAL.U : SPAL.N, E = exprOf(st), wind = st.wind || 0;
  const blink = st.noBlink || (st.eyeGlow || 0) > 0.3 || E.m === 'yell' || E.m === 'o' ? 0 : BL(t, 9);
  ctx.save(); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  // neck
  inkFill(ctx, () => poly(ctx, [[-44, 60], [34, 84], [40, 150], [-40, 150]]), P.blueS);
  // quills + far ear behind the skull
  const Q = quills(sup, wind);
  inkFill(ctx, () => spline(ctx, Q, true, false, 0.12), P.blue, LW + 1);
  ctx.save(); spline(ctx, Q, true, false, 0.12); ctx.clip(); ctx.fillStyle = P.blueS; poly(ctx, [[-60, 10], [-320, 30], [-300, 200], [-30, 200]]); ctx.fill();
  ctx.strokeStyle = P.blueH; ctx.lineWidth = 5; ctx.globalAlpha = 0.55; for (const [a, b] of [[[-60, -110], Q[4]], [[-70, -50], Q[6]], [[-60, -150], Q[2]]]) { ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.quadraticCurveTo(lerp(a[0], b[0], 0.5), lerp(a[1], b[1], 0.5) - 14, lerp(a[0], b[0], 0.8), lerp(a[1], b[1], 0.8)); ctx.stroke(); } ctx.restore();
  const earF = [[44, -112], [86, -96], [74 + 20 * sup, -178 - 20 * sup]];
  inkFill(ctx, () => poly(ctx, earF), P.blue); inkFill(ctx, () => poly(ctx, [[54, -110], [78, -100], [72 + 18 * sup, -156 - 16 * sup]]), P.ear, 3);
  // skull
  const SK = [[-100, -36], [-86, -92], [-40, -128], [20, -132], [74, -112], [110, -74], [124, -30], [128, 10], [116, 56], [80, 92], [30, 102], [-20, 86], [-70, 50], [-96, 8]];
  inkFill(ctx, () => spline(ctx, SK), P.blue, 0);
  ctx.save(); spline(ctx, SK); ctx.clip(); ctx.fillStyle = P.blueS; spline(ctx, [[-140, -140], [-40, -150], [-20, -70], [-34, 20], [0, 90], [80, 130], [-140, 160]]); ctx.fill();
  ctx.fillStyle = P.blueH; ctx.globalAlpha = 0.5; ctx.beginPath(); ctx.ellipse(10, -104, 46, 14, -0.15, 0, TAU); ctx.fill(); ctx.globalAlpha = 1; ctx.restore();
  const rimc = st.rim ? `rgba(${st.rim},${(st.rimA || 0.8) * 0.8})` : null;
  if (rimc) { ctx.save(); spline(ctx, SK); ctx.clip(); ctx.globalCompositeOperation = 'lighter'; ctx.translate(12, 6); spline(ctx, SK); ctx.lineWidth = 14; ctx.strokeStyle = rimc; ctx.stroke(); ctx.restore(); }
  spline(ctx, SK); ctx.lineWidth = LW + 1.5; ctx.strokeStyle = INK; ctx.stroke();
  // near ear (on top, slightly back)
  const earN = [[-46, -112], [10, -130], [-14 + 30 * sup, -206 - 26 * sup]];
  inkFill(ctx, () => poly(ctx, earN), P.blue); inkFill(ctx, () => poly(ctx, [[-30, -118], [0, -126], [-12 + 26 * sup, -180 - 20 * sup]]), P.ear, 3);
  // muzzle (peach) — big, forward, with the chin
  const MZ = [[22, 18], [56, 2], [104, 0], [146, 8], [164, 34], [154, 74], [120, 106], [76, 116], [40, 104], [18, 74], [12, 44]];
  inkFill(ctx, () => spline(ctx, MZ), P.peach, LW);
  ctx.save(); spline(ctx, MZ); ctx.clip(); ctx.fillStyle = P.peachS; spline(ctx, [[-10, 60], [40, 92], [100, 112], [160, 96], [160, 160], [-10, 160]]); ctx.fill(); ctx.restore();
  spline(ctx, MZ); ctx.lineWidth = LW; ctx.strokeStyle = INK; ctx.stroke();
  // eyes: one joined white mask (blue notch between them)
  const op = Math.min(E.lid, 1 - blink), sl = E.sl;
  const EY = [[10, -14], [8, -52], [24, -80], [52, -88], [76, -74], [84, -62], [92, -76], [114, -82], [130, -64], [134, -30], [126, 2], [104, 14], [84, 12], [70, 16], [40, 14], [20, 6]];
  if (op < 0.06) { line(ctx, [[18, -30], [48, -18], [78, -32]], 7); line(ctx, [[94, -36], [114, -24], [130, -38]], 6); }
  else {
    ctx.save(); spline(ctx, EY); ctx.fillStyle = '#fbfaf7'; ctx.fill(); ctx.clip();
    const g = st.eyeGlow || 0, lk = (st.look || 0) * 6;
    for (const [cx, cy, rx, ry] of [[66 + lk, -32, 15, 24], [118 + lk * 0.7, -34, 9, 21]]) {
      ctx.beginPath(); ctx.ellipse(cx, cy, rx, ry, 0, 0, TAU); ctx.fillStyle = g > 0.4 ? `rgb(${P.glow})` : P.iris; ctx.fill();
      ctx.beginPath(); ctx.ellipse(cx, cy + ry * 0.35, rx * 0.7, ry * 0.5, 0, 0, TAU); ctx.fillStyle = 'rgba(255,255,255,.22)'; ctx.fill();
      ctx.beginPath(); ctx.ellipse(cx + 1, cy - 1, rx * 0.5, ry * 0.52, 0, 0, TAU); ctx.fillStyle = g > 0.4 ? '#fff8d8' : '#060a08'; ctx.fill();
      ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.ellipse(cx - rx * 0.32, cy - ry * 0.42, rx * 0.3, ry * 0.2, 0, 0, TAU); ctx.fill(); }
    // lids: top cover by openness + angry slant toward the centre notch
    const top = -88 + (1 - Math.min(op, 1)) * 70;
    ctx.fillStyle = P.blue; ctx.beginPath(); ctx.moveTo(0, -120); ctx.lineTo(140, -120); ctx.lineTo(140, top + 6 - sl * 6); ctx.lineTo(84, top + 16 + sl * 26); ctx.lineTo(0, top + 6 - sl * 10); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = INK; ctx.lineWidth = 7; ctx.beginPath(); ctx.moveTo(0, top + 6 - sl * 10); ctx.lineTo(84, top + 16 + sl * 26); ctx.lineTo(140, top + 6 - sl * 6); ctx.stroke();
    if (E.wink) { ctx.fillStyle = P.blue; ctx.fillRect(88, -120, 60, 160); line(ctx, [[96, -30], [114, -24], [132, -34]], 6); }
    ctx.restore();
    spline(ctx, EY); ctx.lineWidth = 6; ctx.strokeStyle = INK; ctx.stroke();
    if (g > 0.05) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 66, -32, 60, P.glow, 0.5 * g); glow(ctx, 118, -34, 44, P.glow, 0.4 * g); ctx.restore(); }
  }
  // nose
  inkFill(ctx, () => { ctx.beginPath(); ctx.ellipse(164, 10, 17, 13, -0.2, 0, TAU); }, '#14141c', 4);
  ctx.fillStyle = 'rgba(255,255,255,.75)'; ctx.beginPath(); ctx.ellipse(160, 4, 6, 3.5, -0.3, 0, TAU); ctx.fill();
  // mouth on the muzzle
  sonicMouth(ctx, E.m, st);
  if (st.dmg) { const d = st.dmg; ctx.fillStyle = `rgba(80,20,90,${0.4 * d})`; ctx.beginPath(); ctx.ellipse(-30, -60, 22, 12, -0.3, 0, TAU); ctx.fill(); line(ctx, [[-20, -40], [-8, -26], [-12, -12]], 4, `rgba(170,20,20,${0.9 * d})`); }
  if (st.sweat) for (const [x, y, s] of [[-40, -70, 1]]) { const yy = y + ((t * 40 * s) % 30); inkFill(ctx, () => { ctx.beginPath(); ctx.moveTo(x, yy - 14 * s); ctx.quadraticCurveTo(x + 9 * s, yy, x, yy + 9 * s); ctx.quadraticCurveTo(x - 9 * s, yy, x, yy - 14 * s); ctx.closePath(); }, '#cfeeff', 3); }
  ctx.restore();
}
function sonicMouth(ctx, m, st) {
  const mo = st.mo || 0; if (mo > 0.1 && (m === 'flat' || m === 'smirk' || m === 'grin' || m === 'clench')) m = 'talk';
  const mx = 112, my = 70, dark = '#4a0f14', tongue = '#d8606a';
  if (m === 'smirk') { line(ctx, [[78, 72], [104, 76], [128, 66], [140, 50]], 6.5); line(ctx, [[134, 44], [146, 54]], 3.5); return; }
  if (m === 'flat') { line(ctx, [[86, 74], [110, 76], [134, 70]], 6); return; }
  if (m === 'grin' || m === 'clench') { const up = m === 'grin' ? 1 : -0.4;
    const P1 = [[74, 62 - 4 * up], [104, 66], [140, 50 - 10 * up], [146, 58], [136, 84], [108, 96], [82, 84]];
    inkFill(ctx, () => spline(ctx, P1), '#ffffff', 6);
    ctx.save(); spline(ctx, P1); ctx.clip(); if (m === 'grin') { ctx.fillStyle = dark; ctx.beginPath(); ctx.ellipse(110, 96, 40, 14, 0, 0, TAU); ctx.fill(); ctx.fillStyle = tongue; ctx.beginPath(); ctx.ellipse(112, 100, 22, 8, 0, 0, TAU); ctx.fill(); }
    else { ctx.strokeStyle = 'rgba(20,20,30,.8)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(70, 76); ctx.quadraticCurveTo(110, 74, 150, 66); ctx.stroke(); }
    ctx.lineWidth = 2.2; ctx.strokeStyle = 'rgba(20,20,30,.6)'; for (let i = -2; i <= 2; i++) { ctx.beginPath(); ctx.moveTo(110 + i * 11, 50); ctx.lineTo(110 + i * 11, m === 'grin' ? 80 : 100); ctx.stroke(); } ctx.restore();
    spline(ctx, P1); ctx.lineWidth = 6; ctx.strokeStyle = INK; ctx.stroke(); return; }
  if (m === 'pain') { const P1 = [[80, 68], [142, 60], [138, 84], [84, 88]]; poly(ctx, P1); ctx.fillStyle = '#fff'; ctx.fill(); ctx.save(); ctx.clip(); ctx.strokeStyle = INK; ctx.lineWidth = 3; ctx.beginPath(); for (let i = 0; i <= 8; i++) ctx.lineTo(80 + i * 8, 76 + (i % 2 ? -7 : 7)); ctx.stroke(); ctx.restore(); poly(ctx, P1); ctx.lineWidth = 6; ctx.strokeStyle = INK; ctx.stroke(); return; }
  let wd, ht; if (m === 'talk') { wd = 18 + mo * 8; ht = 8 + mo * 26; } else if (m === 'o') { wd = 12; ht = 18; } else { wd = m === 'yell' ? 30 : 26; ht = m === 'yell' ? 46 : 38; }
  const P1 = m === 'o' ? null : [[mx - wd, my - 6], [mx, my - 8], [mx + wd + 6, my - 12], [mx + wd * 0.8, my + ht * 0.7], [mx + 2, my + ht], [mx - wd * 0.8, my + ht * 0.7]];
  const path = () => { if (P1) spline(ctx, P1); else { ctx.beginPath(); ctx.ellipse(mx, my + 6, wd, ht * 0.6, 0, 0, TAU); } };
  path(); ctx.fillStyle = dark; ctx.fill(); ctx.save(); path(); ctx.clip();
  if (m !== 'o') { ctx.fillStyle = '#fff'; ctx.fillRect(mx - wd - 10, my - 20, 2 * wd + 26, 12); ctx.fillStyle = tongue; ctx.beginPath(); ctx.ellipse(mx + 2, my + ht * 0.95, wd * 0.62, ht * 0.32, 0, 0, TAU); ctx.fill(); }
  ctx.restore(); path(); ctx.lineWidth = 6.5; ctx.strokeStyle = INK; ctx.stroke();
}
// chest-up bust for the hook / end card (same local space as fig6 busts: head at origin, shoulders below)
export function sonicBust(ctx, st, t) {
  const sup = st.super || 0, P = sup > 0.5 ? SPAL.U : SPAL.N;
  const sh = [[-190, 420], [-180, 270], [-140, 205], [-60, 176], [40, 180], [126, 204], [186, 262], [200, 420]];
  inkFill(ctx, () => spline(ctx, sh, true), P.blue, 8);
  ctx.save(); spline(ctx, sh); ctx.clip(); ctx.fillStyle = P.blueS; spline(ctx, [[-220, 440], [-210, 240], [-120, 200], [-80, 300], [-60, 440]]); ctx.fill();
  ctx.fillStyle = P.peach; ctx.beginPath(); ctx.ellipse(40, 330, 120, 130, 0, 0, TAU); ctx.fill(); ctx.lineWidth = 6; ctx.strokeStyle = INK; ctx.stroke(); ctx.restore();
  // back quills peeking over the shoulder
  inkFill(ctx, () => poly(ctx, [[-150, 230], [-250, 250], [-170, 300]]), P.blue, 6);
  ctx.save(); ctx.translate(0, 30); sonicHead(ctx, st, t); ctx.restore();
}
// ---------- props ----------
export function ring(ctx, x, y, r, spin, a = 1, glowA = 0.5) { if (a <= 0.01) return; const sx = Math.max(0.12, Math.abs(Math.cos(spin)));
  ctx.save(); ctx.globalAlpha *= a; ctx.translate(x, y);
  if (glowA > 0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 0, 0, r * 2.4, '255,210,70', glowA * 0.5); ctx.restore(); }
  ctx.scale(sx, 1); ctx.lineWidth = r * 0.42 + 6; ctx.strokeStyle = INK; ctx.beginPath(); ctx.arc(0, 0, r, 0, TAU); ctx.stroke();
  ctx.lineWidth = r * 0.42; ctx.strokeStyle = '#ffc41e'; ctx.stroke(); ctx.lineWidth = r * 0.14; ctx.strokeStyle = '#fff6b0'; ctx.beginPath(); ctx.arc(0, 0, r * 0.98, Math.PI * 1.05, Math.PI * 1.7); ctx.stroke();
  ctx.lineWidth = r * 0.12; ctx.strokeStyle = '#b97800'; ctx.beginPath(); ctx.arc(0, 0, r * 1.02, 0.1, Math.PI * 0.8); ctx.stroke(); ctx.restore(); }
// spin-dash / homing ball: blue ball with quill swirl
export function spinBall(ctx, x, y, r, t, sup = 0, a = 1, ang = 0) { if (a <= 0.01) return; const P = sup > 0.5 ? SPAL.U : SPAL.N, sp = t * 40 + ang;
  ctx.save(); ctx.globalAlpha *= a; ctx.translate(x, y);
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 0, 0, r * 2.2, sup > 0.5 ? '255,210,60' : '60,170,255', 0.5); ctx.restore();
  ctx.beginPath(); ctx.arc(0, 0, r + 5, 0, TAU); ctx.fillStyle = INK; ctx.fill(); ctx.beginPath(); ctx.arc(0, 0, r, 0, TAU); ctx.fillStyle = P.blue; ctx.fill();
  ctx.save(); ctx.beginPath(); ctx.arc(0, 0, r, 0, TAU); ctx.clip(); ctx.rotate(sp);
  for (let i = 0; i < 5; i++) { ctx.rotate(TAU / 5); ctx.fillStyle = i % 2 ? P.blueS : P.blueH; ctx.globalAlpha = i % 2 ? 0.9 : 0.55; ctx.beginPath(); ctx.moveTo(0, 0); ctx.quadraticCurveTo(r * 0.8, -r * 0.2, r * 1.1, r * 0.4); ctx.quadraticCurveTo(r * 0.5, r * 0.2, 0, 0); ctx.fill(); }
  ctx.globalAlpha = 1; ctx.restore();
  ctx.strokeStyle = sup > 0.5 ? 'rgba(255,250,200,.9)' : 'rgba(170,230,255,.9)'; ctx.lineWidth = r * 0.12; for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.arc(0, 0, r * (1.15 + i * 0.16), sp * 0.5 + i * 2, sp * 0.5 + i * 2 + 1.6); ctx.stroke(); }
  ctx.restore(); }
export function reticle(ctx, x, y, r, t, a = 1) { if (a <= 0.01) return; ctx.save(); ctx.globalAlpha *= a; ctx.translate(x, y); ctx.rotate(t * 3);
  ctx.lineWidth = 9; ctx.strokeStyle = INK; for (let i = 0; i < 4; i++) { ctx.beginPath(); ctx.arc(0, 0, r, i * TAU / 4 + 0.2, i * TAU / 4 + 1.2); ctx.stroke(); }
  ctx.lineWidth = 5; ctx.strokeStyle = '#ff3a3a'; for (let i = 0; i < 4; i++) { ctx.beginPath(); ctx.arc(0, 0, r, i * TAU / 4 + 0.2, i * TAU / 4 + 1.2); ctx.stroke(); }
  ctx.rotate(-t * 6); ctx.strokeStyle = '#ffe24a'; ctx.lineWidth = 4; ctx.beginPath(); ctx.arc(0, 0, r * 0.55, 0, TAU); ctx.stroke(); ctx.restore(); }
export const EMC = ['#2fd25a', '#2a8cff', '#ff3b3b', '#ffe23a', '#b45cff', '#5ff4ff', '#e8ecf4'];
export function emerald(ctx, x, y, s, col, rot = 0, a = 1, glowA = 0.3) { if (a <= 0.01) return; ctx.save(); ctx.globalAlpha *= a; ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s);
  if (glowA > 0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; const c = hexRgb(col); glow(ctx, 0, 0, 60, c, glowA); ctx.restore(); }
  const O = [[0, -26], [22, -12], [22, 12], [0, 26], [-22, 12], [-22, -12]];
  poly(ctx, O); ctx.fillStyle = col; ctx.fill(); ctx.lineWidth = 4; ctx.strokeStyle = INK; ctx.stroke();
  ctx.fillStyle = 'rgba(255,255,255,.55)'; poly(ctx, [[0, -26], [22, -12], [0, -4], [-22, -12]]); ctx.fill(); ctx.fillStyle = 'rgba(0,0,0,.25)'; poly(ctx, [[0, 26], [22, 12], [0, 4], [-22, 12]]); ctx.fill();
  ctx.strokeStyle = 'rgba(0,0,0,.35)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(-22, -12); ctx.lineTo(0, -4); ctx.lineTo(22, -12); ctx.moveTo(0, -4); ctx.lineTo(0, 4); ctx.moveTo(-22, 12); ctx.lineTo(0, 4); ctx.lineTo(22, 12); ctx.stroke(); ctx.restore(); }
export function hexRgb(h) { const n = parseInt(h.slice(1), 16); return `${n >> 16 & 255},${n >> 8 & 255},${n & 255}`; }
// seven emeralds orbiting a point (ellipse, tilted); front ones drawn larger. a: alpha, r: radius
export function emeraldOrbit(ctx, c, r, t, a = 1, s = 1, spin = 2.2, which = 'all') { const L = [];
  for (let i = 0; i < 7; i++) { const an = t * spin + i * TAU / 7, z = Math.sin(an); L.push([z, i, c[0] + Math.cos(an) * r, c[1] + z * r * 0.28 - 10]); }
  L.sort((p, q) => p[0] - q[0]); for (const [z, i, x, y] of L) { if (which === 'back' && z > 0 || which === 'front' && z <= 0) continue; emerald(ctx, x, y, s * (0.85 + 0.25 * z), EMC[i], Math.sin(t * 3 + i) * 0.3, a); } }
// golden energy boost cone (Super form) from a to b
export function boostBeam(ctx, a, b, w, t, rgb = '255,200,40', core = '255,250,220') { const d = norm(sub(b, a)), n = [-d[1], d[0]], L = Math.hypot(b[0] - a[0], b[1] - a[1]);
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (const [k, c, al] of [[1.5, rgb, 0.22], [1, rgb, 0.45], [0.55, core, 0.75], [0.22, '255,255,255', 0.9]]) { const ww = w * k * (1 + 0.06 * Math.sin(t * 40 + k * 3));
    ctx.fillStyle = `rgba(${c},${al})`; ctx.beginPath(); ctx.moveTo(a[0] + n[0] * ww * 0.35, a[1] + n[1] * ww * 0.35); ctx.lineTo(b[0] + n[0] * ww, b[1] + n[1] * ww); ctx.arc(b[0], b[1], ww, Math.atan2(n[1], n[0]), Math.atan2(n[1], n[0]) - Math.PI, true); ctx.lineTo(a[0] - n[0] * ww * 0.35, a[1] - n[1] * ww * 0.35); ctx.closePath(); ctx.fill(); }
  ctx.strokeStyle = `rgba(${core},.9)`; ctx.lineWidth = 6; for (let i = 0; i < 7; i++) { const ph = ((t * 3 + i / 7) % 1), p = add(a, mul(d, L * ph)), rr = w * (0.5 + ph * 0.8); ctx.globalAlpha = 1 - ph; ctx.beginPath(); ctx.ellipse(p[0], p[1], rr * 0.25, rr, Math.atan2(d[1], d[0]), 0, TAU); ctx.stroke(); }
  ctx.restore(); }
// a mid-rise city block / house that cracks and collapses: built from a grid of chunks
export function tower(ctx, x, w, h, seed, col, age, dir = 1, lit = 1, crackA = 0) {
  const R = (i) => hash(seed * 97 + i), nx = Math.max(3, Math.round(w / 70)), ny = Math.max(3, Math.round(h / 80)), cw = w / nx, ch = h / ny;
  const fall = age > 0 ? age : 0;
  ctx.save(); ctx.lineJoin = 'round';
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const k = j * nx + i, bx = x - w / 2 + i * cw, by = -h + j * ch;
    let dx = 0, dy = 0, rot = 0; if (fall > 0) { const dl = (ny - j) / ny * 0.25 + R(k) * 0.12, f = Math.max(0, fall - dl * 0.6); dy = 1300 * f * f * (0.6 + R(k + 7) * 0.5); dx = dir * (160 + R(k + 3) * 260) * f * (1 - j / ny * 0.5) + (R(k + 9) - 0.5) * 200 * f; rot = (R(k + 5) - 0.5) * 4 * f; dy = Math.min(dy, -by - ch * 0.5 + (R(k + 11) - 0.5) * 30); }
    ctx.save(); ctx.translate(bx + cw / 2 + dx, by + ch / 2 + dy); ctx.rotate(rot);
    ctx.fillStyle = col; ctx.fillRect(-cw / 2 - 1, -ch / 2 - 1, cw + 2, ch + 2);
    ctx.fillStyle = 'rgba(0,0,0,.28)'; ctx.fillRect(cw * 0.15 - cw / 2 + cw * 0.55, -ch / 2, cw * 0.3, ch);
    const on = R(k + 13) < 0.55 * lit; ctx.fillStyle = on ? '#ffd27a' : '#1a2238'; ctx.fillRect(-cw * 0.28, -ch * 0.25, cw * 0.56, ch * 0.42); if (on) { ctx.fillStyle = 'rgba(255,240,200,.6)'; ctx.fillRect(-cw * 0.28, -ch * 0.25, cw * 0.2, ch * 0.42); }
    ctx.strokeStyle = INK; ctx.lineWidth = fall > 0 ? 4 : 2.5; ctx.strokeRect(-cw / 2, -ch / 2, cw, ch); ctx.restore(); }
  if (fall <= 0) { ctx.lineWidth = 6; ctx.strokeStyle = INK; ctx.strokeRect(x - w / 2, -h, w, h); ctx.fillStyle = '#2a2e44'; ctx.fillRect(x - w / 2 - 10, -h - 16, w + 20, 18); ctx.strokeRect(x - w / 2 - 10, -h - 16, w + 20, 18);
    if (crackA > 0) { const Rn = (i) => hash(seed * 31 + i); ctx.strokeStyle = `rgba(5,6,12,${crackA})`; ctx.lineWidth = 6; ctx.beginPath(); let px = x + (Rn(1) - 0.5) * w * 0.4, py = -h * 0.2; ctx.moveTo(px, py); for (let i = 0; i < 9; i++) { px += (Rn(i + 2) - 0.5) * w * 0.35; py -= h * 0.08 * (0.5 + Rn(i + 20)); ctx.lineTo(px, py); } ctx.stroke(); } }
  ctx.restore(); }
// big moon close-up (screen space) with growing crack and split (0..1)
export function bigMoon(ctx, cx, cy, r, crack, split, t, impact = null) {
  const gap = split * r * 0.9, tilt = 0.35;
  const half = (side) => { ctx.save(); const ox = Math.cos(tilt) * gap * side, oy = Math.sin(tilt) * gap * side; ctx.translate(cx + ox, cy + oy); ctx.rotate(split * 0.25 * side);
    ctx.beginPath(); const a0 = tilt + Math.PI / 2; if (split > 0) { ctx.arc(0, 0, r, a0 + (side > 0 ? Math.PI : 0), a0 + (side > 0 ? TAU : Math.PI)); ctx.closePath(); } else ctx.arc(0, 0, r, 0, TAU);
    ctx.save(); ctx.clip(); ctx.fillStyle = rg(ctx, -r * 0.3, -r * 0.3, 0, r * 1.2, [[0, '#ffffff'], [0.6, '#e1e6f4'], [1, '#9aa4c4']]); ctx.fillRect(-r * 1.2, -r * 1.2, r * 2.4, r * 2.4);
    ctx.fillStyle = 'rgba(130,140,180,.45)'; for (let i = 0; i < 14; i++) { const a = hash(i * 3) * TAU, d = Math.sqrt(hash(i * 5)) * r * 0.85, rr = r * (0.05 + hash(i * 7) * 0.14); ctx.beginPath(); ctx.arc(Math.cos(a) * d, Math.sin(a) * d, rr, 0, TAU); ctx.fill(); }
    ctx.fillStyle = 'rgba(20,24,50,.35)'; ctx.beginPath(); ctx.arc(r * 0.35, r * 0.3, r * 1.05, 0, TAU); ctx.arc(r * 0.6, r * 0.5, r * 1.2, 0, TAU, true); ctx.fill('evenodd');
    if (split > 0) { ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = `rgba(255,170,80,${0.6 * split})`; ctx.save(); ctx.rotate(tilt); ctx.fillRect(-r * 1.2, side > 0 ? -r * 0.12 : 0, r * 2.4, r * 0.12); ctx.restore(); }
    ctx.restore(); ctx.beginPath(); if (split > 0) { ctx.arc(0, 0, r, a0 + (side > 0 ? Math.PI : 0), a0 + (side > 0 ? TAU : Math.PI)); ctx.closePath(); } else ctx.arc(0, 0, r, 0, TAU); ctx.lineWidth = Math.max(3, r * 0.03); ctx.strokeStyle = INK; ctx.stroke(); ctx.restore(); };
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, cx, cy, r * 2.2, '200,210,255', 0.35); if (split > 0) glow(ctx, cx, cy, r * 1.6, '255,170,90', 0.8 * split * (1 - split * 0.5)); ctx.restore();
  if (split > 0) { half(-1); half(1); }
  else { half(0); if (crack > 0) { const Rn = (i) => hash(777 + i); ctx.save(); ctx.translate(cx, cy); ctx.rotate(tilt); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
      const main = []; for (let i = -10; i <= 10; i++) main.push([i / 10 * r * 0.98, (Rn(i + 30) - 0.5) * r * 0.16 + (Math.abs(i) > 8 ? 0 : 0)]);
      const segs = [main.slice(10), main.slice(0, 11).reverse()];
      for (let b = 0; b < 8; b++) { const i0 = 2 + Math.floor(Rn(b + 60) * 7) * (b % 2 ? 1 : -1); const st = main[10 + i0]; let p = st, a = (b % 4 < 2 ? -1 : 1) * (0.9 + Rn(b + 70) * 0.7) + (i0 < 0 ? Math.PI : 0) * 0; const pts = [p]; for (let k = 0; k < 4; k++) { a += (Rn(b * 9 + k) - 0.5) * 0.6; p = add(p, [Math.cos(a) * r * 0.11 * Math.sign(i0 || 1), Math.sin(a) * r * 0.11]); pts.push(p); } segs.push(pts); }
      segs.forEach((pts, si) => { const g = si < 2 ? crack : clamp((crack - 0.35) / 0.65, 0, 1); if (g <= 0) return; const m = Math.max(2, Math.ceil(pts.length * g)); ctx.beginPath(); ctx.moveTo(...pts[0]); for (let i = 1; i < m; i++) ctx.lineTo(...pts[i]);
        ctx.strokeStyle = 'rgba(10,8,20,.95)'; ctx.lineWidth = r * (si < 2 ? 0.06 : 0.035); ctx.stroke(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(255,170,70,.85)'; ctx.lineWidth = r * (si < 2 ? 0.022 : 0.012); ctx.stroke(); ctx.strokeStyle = 'rgba(255,120,40,.25)'; ctx.lineWidth = r * 0.09; ctx.stroke(); ctx.globalCompositeOperation = 'source-over'; });
      ctx.restore(); } }
  if (impact) { const [ix, iy, ag] = impact; if (ag >= 0 && ag < 1.2) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, ix, iy, r * (0.4 + ag * 1.4), '255,230,170', 1 - ag / 1.2); ctx.restore(); } }
  if (split > 0) { ctx.save(); for (let i = 0; i < 40; i++) { const a = hash(i * 9) * TAU, sp = (0.3 + hash(i * 4)) * r * 1.6, d = split * sp, s = 6 + hash(i) * 22; ctx.fillStyle = i % 3 ? '#c6cde2' : '#ffb766'; ctx.save(); ctx.translate(cx + Math.cos(a) * d, cy + Math.sin(a) * d); ctx.rotate(split * 6 * (hash(i * 2) - 0.5)); ctx.fillRect(-s / 2, -s / 2, s, s * 0.7); ctx.strokeStyle = INK; ctx.lineWidth = 2.5; ctx.strokeRect(-s / 2, -s / 2, s, s * 0.7); ctx.restore(); } ctx.restore(); }
}
