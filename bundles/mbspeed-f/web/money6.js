// v6 money + misc flat-cartoon FX (bold ink, flat colours, readable at phone size)
import { W, H, TAU, clamp, lerp, hash, rng, rg, lg, glow, INK, EASE, mix, add, sub, mul, norm } from './core.js';
const GOLD = '#ffcc33', GOLDS = '#d18a12', GOLDH = '#fff1a8', BILL = '#7fcf6a', BILLS = '#3f9a45', BILLH = '#c8f2b4';

export function coin(ctx, x, y, r, spin = 0, a = 1, letter = '$') {
  const c = Math.cos(spin), sx = Math.max(0.12, Math.abs(c));
  ctx.save(); ctx.globalAlpha *= a; ctx.translate(x, y); ctx.scale(sx, 1);
  ctx.beginPath(); ctx.arc(0, 0, r, 0, TAU); ctx.fillStyle = INK; ctx.lineWidth = Math.max(2, r * 0.22); ctx.strokeStyle = INK; ctx.stroke();
  ctx.fillStyle = c > 0 ? GOLD : GOLDS; ctx.fill();
  ctx.beginPath(); ctx.arc(0, 0, r * 0.72, 0, TAU); ctx.lineWidth = Math.max(1, r * 0.1); ctx.strokeStyle = GOLDS; ctx.stroke();
  if (r > 7 && sx > 0.35) { ctx.font = `${r * 1.1}px MB`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = GOLDS; ctx.fillText(letter, 0, r * 0.06); }
  ctx.beginPath(); ctx.arc(-r * 0.35, -r * 0.35, r * 0.22, 0, TAU); ctx.fillStyle = GOLDH; ctx.fill();
  ctx.restore();
}
export function bill(ctx, x, y, s, rot = 0, flip = 1, a = 1) {
  ctx.save(); ctx.globalAlpha *= a; ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s * Math.max(0.15, Math.abs(flip)), s);
  const w = 44, h = 22; ctx.lineJoin = 'round';
  ctx.beginPath(); ctx.rect(-w / 2, -h / 2, w, h); ctx.lineWidth = 3.2; ctx.strokeStyle = INK; ctx.stroke(); ctx.fillStyle = flip > 0 ? BILL : BILLS; ctx.fill();
  ctx.strokeStyle = BILLS; ctx.lineWidth = 1.6; ctx.strokeRect(-w / 2 + 4, -h / 2 + 3.5, w - 8, h - 7);
  ctx.beginPath(); ctx.ellipse(0, 0, 7, 7, 0, 0, TAU); ctx.fillStyle = BILLH; ctx.fill(); ctx.stroke();
  ctx.fillStyle = BILLS; ctx.font = '11px MB'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('$', 0, 0.5);
  ctx.restore();
}
// bills bursting outward from a point, fluttering down
export function billStorm(ctx, x, y, age, n = 40, seed = 1, spd = 900, s = 1.4, dur = 2.2) {
  if (age < 0 || age > dur) return; const R = rng(seed * 31 + 7);
  for (let i = 0; i < n; i++) { const an = R() * TAU, v = spd * (0.35 + R() * 0.75), d = R() * 0.08, tt = Math.max(0, age - d), drag = 1 - Math.exp(-tt * 2.6);
    const px = x + Math.cos(an) * v / 2.6 * drag + Math.sin(tt * 4 + i) * 22 * tt, py = y + Math.sin(an) * v / 2.6 * drag * 0.8 + 90 * tt * tt + 40 * tt;
    const fl = Math.cos(tt * (6 + R() * 6) + i), a = clamp((dur - age) / 0.4, 0, 1);
    bill(ctx, px, py, s * (0.7 + R() * 0.6), R() * TAU + tt * (R() - 0.5) * 6, fl, a); }
}
// ambient bills drifting in the air (low point, crater)
export function billsDrift(ctx, t, cx, cy, wdt, hgt, n = 24, seed = 3, s = 1.3, a = 1) {
  if (a <= 0) return; const R = rng(seed);
  for (let i = 0; i < n; i++) { const x0 = R() * wdt, ph = R(), sp = 60 + R() * 70, x = cx - wdt / 2 + ((x0 + Math.sin(t * 1.3 + i) * 40) % wdt), y = cy - hgt / 2 + ((ph * hgt + t * sp) % hgt);
    bill(ctx, x, y, s * (0.7 + R() * 0.5), Math.sin(t * 2 + i) * 0.8, Math.cos(t * 4 + i * 1.7), a); }
}
export function coinBurst(ctx, x, y, age, n = 18, seed = 1, spd = 800, r = 11) {
  if (age < 0 || age > 1.6) return; const R = rng(seed * 13 + 1);
  for (let i = 0; i < n; i++) { const an = -Math.PI / 2 + (R() - 0.5) * 3.4, v = spd * (0.4 + R()), tt = age, px = x + Math.cos(an) * v * tt, py = y + Math.sin(an) * v * tt + 1400 * tt * tt;
    coin(ctx, px, py, r * (0.7 + R() * 0.6), tt * 18 + i, clamp((1.6 - age) / 0.3, 0, 1)); }
}
// gold arm cannon on the hand, pointing along dir
export function armCannon(ctx, hand, elbow, s, t, firing = 0, dent = 0) {
  const d = norm(sub(hand, elbow)), an = Math.atan2(d[1], d[0]);
  ctx.save(); ctx.translate(...mix(elbow, hand, 0.55)); ctx.rotate(an); ctx.scale(s, s); ctx.lineJoin = 'round';
  const body = () => { ctx.beginPath(); ctx.moveTo(-34, -17); ctx.lineTo(40, -14); ctx.lineTo(62, -19); ctx.lineTo(62, 19); ctx.lineTo(40, 14); ctx.lineTo(-34, 17); ctx.quadraticCurveTo(-46, 0, -34, -17); ctx.closePath(); };
  body(); ctx.lineWidth = 7; ctx.strokeStyle = INK; ctx.stroke(); ctx.fillStyle = GOLD; ctx.fill();
  ctx.save(); body(); ctx.clip(); ctx.fillStyle = GOLDS; ctx.fillRect(-50, 4, 120, 20); ctx.fillStyle = GOLDH; ctx.fillRect(-30, -12, 66, 4); ctx.restore();
  ctx.fillStyle = '#20232c'; ctx.beginPath(); ctx.ellipse(62, 0, 6, 15, 0, 0, TAU); ctx.fill(); ctx.lineWidth = 4; ctx.stroke();
  ctx.fillStyle = '#3fd07a'; ctx.beginPath(); ctx.arc(4, 0, 7, 0, TAU); ctx.fill(); ctx.lineWidth = 3; ctx.stroke(); ctx.fillStyle = INK; ctx.font = '11px MB'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('$', 4, 1);
  if (dent > 0) { ctx.strokeStyle = INK; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(30, -15); ctx.lineTo(40, -2); ctx.lineTo(34, 12); ctx.stroke(); ctx.fillStyle = 'rgba(60,40,10,.5)'; ctx.beginPath(); ctx.ellipse(38, 0, 10, 13, 0, 0, TAU); ctx.fill(); }
  if (firing > 0) { ctx.globalCompositeOperation = 'lighter'; const f = 0.7 + 0.3 * Math.sin(t * 90); glow(ctx, 70, 0, 70 * f, '120,255,140', 0.8 * firing); glow(ctx, 70, 0, 30, '255,240,160', firing);
    ctx.globalCompositeOperation = 'source-over'; ctx.fillStyle = '#fff6b0'; ctx.strokeStyle = INK; ctx.lineWidth = 3; ctx.beginPath(); for (let k = 0; k < 10; k++) { const a2 = k / 10 * TAU, rr = (k % 2 ? 14 : 34) * f; ctx.lineTo(70 + Math.cos(a2) * rr * 0.8 + 18, Math.sin(a2) * rr); } ctx.closePath(); ctx.globalAlpha = firing; ctx.fill(); ctx.stroke(); }
  ctx.restore();
}
// stream of coins from a muzzle toward a target (dir), each coin flies 0.35 s
export function coinStream(ctx, from, to, t, t0, t1, rate = 14, seed = 2, r = 12) {
  const R = rng(seed); for (let i = 0; i < Math.ceil((t1 - t0) * rate) + 8; i++) { const ts = t0 + i / rate; const age = t - ts; if (ts > t1 || age < 0 || age > 0.45) continue;
    const jit = [(hash(i * 3 + seed) - 0.5) * 120, (hash(i * 7 + seed) - 0.5) * 90], dst = add(to, jit), u = age / 0.35;
    const p = mix(from, dst, u); if (u > 1) continue;
    // streak behind
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(255,220,90,.55)'; ctx.lineWidth = r * 0.9; ctx.lineCap = 'round'; const q = mix(from, dst, Math.max(0, u - 0.18)); ctx.beginPath(); ctx.moveTo(...q); ctx.lineTo(...p); ctx.stroke(); ctx.restore();
    coin(ctx, p[0], p[1], r, t * 30 + i); }
}
// coins hitting the ground behind the target: little gold sparks + bounce
export function coinHits(ctx, to, t, t0, t1, rate = 14, seed = 2) {
  for (let i = 0; i < Math.ceil((t1 - t0) * rate) + 8; i++) { const ts = t0 + i / rate + 0.35, age = t - ts; if (ts - 0.35 > t1 || age < 0 || age > 0.5) continue;
    const jit = [(hash(i * 3 + seed) - 0.5) * 120, (hash(i * 7 + seed) - 0.5) * 90], p = add(to, jit);
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, p[0], p[1], 50 * (1 - age * 2), '255,210,80', 0.7); ctx.restore();
    coin(ctx, p[0] + age * 160 * (hash(i) - 0.3), p[1] - 300 * age + 1200 * age * age, 9, age * 25 + i, 1 - age * 2); }
}
// glowing green wall of stacked cash bricks
export function cashWall(ctx, x, grow, t, wdt = 150, hgt = 330, a = 1) {
  if (grow <= 0 || a <= 0) return; const h = hgt * EASE.back(clamp(grow, 0, 1)), bw = 50, bh = 22, rows = Math.ceil(h / bh);
  ctx.save(); ctx.globalAlpha *= a;
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, x, -h * 0.5, wdt * 1.6, '90,255,120', 0.35); ctx.restore();
  for (let r = 0; r < rows; r++) { const y = -r * bh - bh, off = (r % 2) * bw / 2; for (let c = -2; c <= 2; c++) { const bx = x + c * bw - off + bw / 2 - wdt * 0.0; if (Math.abs(bx - x) > wdt / 2 + 10) continue; if (y < -h) continue;
      ctx.beginPath(); ctx.rect(bx - bw / 2, y, bw, bh); ctx.fillStyle = (r + c) % 3 ? BILL : '#6cc35c'; ctx.fill(); ctx.lineWidth = 3.5; ctx.strokeStyle = INK; ctx.stroke();
      ctx.fillStyle = '#f2f2e0'; ctx.fillRect(bx - 5, y + 2, 10, bh - 4); ctx.strokeStyle = BILLS; ctx.lineWidth = 1.2; ctx.strokeRect(bx - bw / 2 + 4, y + 4, bw - 8, bh - 8); } }
  // glowing rim
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = `rgba(160,255,150,${0.55 + 0.25 * Math.sin(t * 20)})`; ctx.lineWidth = 6; ctx.strokeRect(x - wdt / 2 - 6, -h - 4, wdt + 12, h + 4); ctx.restore();
  ctx.restore();
}
// giant SOLD! sign on a post (local origin = bottom of post); rot around the bottom
export function soldSign(ctx, x, y, s, rot = 0, crack = 0) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s); ctx.lineJoin = 'round';
  ctx.fillStyle = '#8a5a2b'; ctx.fillRect(-14, -330, 28, 330); ctx.lineWidth = 8; ctx.strokeStyle = INK; ctx.strokeRect(-14, -330, 28, 330);
  ctx.fillStyle = '#5e3b1a'; ctx.fillRect(4, -330, 10, 330);
  const bw = 400, bh = 190, by = -330 - bh + 40;
  ctx.beginPath(); ctx.rect(-bw / 2, by, bw, bh); ctx.fillStyle = '#fbf7ee'; ctx.fill(); ctx.lineWidth = 10; ctx.stroke();
  ctx.fillStyle = '#d6232f'; ctx.fillRect(-bw / 2 + 14, by + 14, bw - 28, 34); ctx.lineWidth = 4; ctx.strokeRect(-bw / 2 + 14, by + 14, bw - 28, 34);
  ctx.font = '22px MB'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = '#fff'; ctx.fillText('PROPERTY FOR SALE', 0, by + 32);
  ctx.font = '108px MB'; ctx.lineWidth = 12; ctx.strokeStyle = INK; ctx.strokeText('SOLD!', 0, by + 118); ctx.fillStyle = '#d6232f'; ctx.fillText('SOLD!', 0, by + 118);
  if (crack > 0) { ctx.strokeStyle = INK; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(-30, by); ctx.lineTo(-10, by + 70); ctx.lineTo(-40, by + 120); ctx.lineTo(-20, by + bh); ctx.stroke(); }
  ctx.restore();
}
// planks of the sign flying apart
export function signBurst(ctx, x, y, age, seed = 4) {
  if (age < 0 || age > 2) return; const R = rng(seed * 9 + 2);
  for (let i = 0; i < 14; i++) { const an = -Math.PI / 2 + (R() - 0.5) * 2.8, v = 700 + R() * 900, px = x + Math.cos(an) * v * age, py = y + Math.sin(an) * v * age + 1300 * age * age, rot = age * (R() - 0.5) * 14, w = 50 + R() * 90, h = 20 + R() * 26;
    ctx.save(); ctx.translate(px, py); ctx.rotate(rot); ctx.beginPath(); ctx.rect(-w / 2, -h / 2, w, h); ctx.fillStyle = i % 3 ? '#fbf7ee' : (i % 2 ? '#d6232f' : '#8a5a2b'); ctx.fill(); ctx.lineWidth = 4; ctx.strokeStyle = INK; ctx.stroke(); ctx.restore(); }
}
// contract paper + pen in hand
export function contract(ctx, p, s, t, sign = 0) {
  ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(-0.2); ctx.scale(s, s);
  ctx.beginPath(); ctx.rect(-26, -34, 52, 68); ctx.fillStyle = '#fbf7ee'; ctx.fill(); ctx.lineWidth = 4; ctx.strokeStyle = INK; ctx.stroke();
  ctx.strokeStyle = '#9aa0ad'; ctx.lineWidth = 2; for (let i = 0; i < 5; i++) { ctx.beginPath(); ctx.moveTo(-18, -24 + i * 9); ctx.lineTo(18, -24 + i * 9); ctx.stroke(); }
  if (sign > 0) { ctx.strokeStyle = '#1b3fa0'; ctx.lineWidth = 2.5; ctx.beginPath(); const n = Math.floor(sign * 12); for (let i = 0; i <= n; i++) { const x = -16 + i * 2.8, y = 22 + Math.sin(i * 1.9) * 5; i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); } ctx.stroke(); }
  const pen = [-14 + sign * 32, 24 + Math.sin(t * 40) * 3 * (sign > 0 && sign < 1 ? 1 : 0)];
  ctx.save(); ctx.translate(pen[0], pen[1]); ctx.rotate(-0.8); ctx.fillStyle = '#20232c'; ctx.fillRect(-3, -34, 6, 34); ctx.fillStyle = GOLD; ctx.fillRect(-3, -34, 6, 8); ctx.lineWidth = 2; ctx.strokeStyle = INK; ctx.strokeRect(-3, -34, 6, 34); ctx.restore();
  ctx.restore();
}
// rising candlestick chart line from p (grow 0..1), ends pointing up "to the moon"
export function candleLine(ctx, p, grow, t, s = 1) {
  if (grow <= 0) return; const pts = [[0, 0], [30, -22], [52, -8], [78, -48], [100, -30], [126, -84], [150, -64], [170, -130], [178, -230], [182, -420]];
  const n = Math.max(2, Math.ceil(pts.length * grow)); const P = pts.slice(0, n).map(q => [p[0] + q[0] * s, p[1] + q[1] * s]);
  ctx.save(); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  for (let i = 1; i < P.length - 2; i++) { const a = P[i], up = i % 2 === 1, h = 26 * s; ctx.fillStyle = up ? '#3fe07a' : '#ff4b5c'; ctx.strokeStyle = INK; ctx.lineWidth = 3; ctx.fillRect(a[0] - 7 * s, a[1] - h / 2, 14 * s, h); ctx.strokeRect(a[0] - 7 * s, a[1] - h / 2, 14 * s, h); }
  ctx.strokeStyle = INK; ctx.lineWidth = 14 * s; ctx.beginPath(); P.forEach((q, i) => i ? ctx.lineTo(...q) : ctx.moveTo(...q)); ctx.stroke();
  ctx.strokeStyle = '#7dff9a'; ctx.lineWidth = 7 * s; ctx.stroke();
  ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(120,255,140,.35)'; ctx.lineWidth = 26 * s; ctx.stroke();
  const e = P[P.length - 1]; glow(ctx, e[0], e[1], 60 * s, '140,255,150', 0.8);
  ctx.restore();
}
// flat-style energy beam with a bold ink core outline (readable), optional tip object
export function toonBeam(ctx, a, b, w, t, rgb, coreRgb, tip, push = 0, wk = 1, ga = 0.35) {
  if (w <= 0) return; const dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy), an = Math.atan2(dy, dx);
  ctx.save(); ctx.translate(a[0], a[1]); ctx.rotate(an);
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = lg(ctx, 0, -w * 2.2, 0, w * 2.2, [[0, `rgba(${rgb},0)`], [0.5, `rgba(${rgb},${ga})`], [1, `rgba(${rgb},0)`]]); ctx.fillRect(0, -w * 2.2, L, w * 4.4); ctx.restore();
  const edge = (sgn) => { const out = []; const n = 40; for (let i = 0; i <= n; i++) { const x = L * i / n, ww = w * (0.55 + 0.45 * Math.min(1, i / 4)) * (1 + 0.1 * Math.sin(i * 1.3 * sgn - t * 45) + 0.06 * Math.sin(i * 0.5 + t * 21)); out.push([x, sgn * ww]); } return out; };
  const A = edge(-1), B = edge(1).reverse(), path = () => { ctx.beginPath(); A.forEach((q, i) => i ? ctx.lineTo(...q) : ctx.moveTo(...q)); B.forEach(q => ctx.lineTo(...q)); ctx.closePath(); };
  path(); ctx.lineWidth = 9; ctx.strokeStyle = INK; ctx.stroke(); ctx.fillStyle = `rgb(${rgb})`; ctx.fill();
  ctx.save(); path(); ctx.clip(); ctx.fillStyle = `rgb(${coreRgb})`; ctx.fillRect(0, -w * 0.45, L, w * 0.9); ctx.fillStyle = '#fff'; ctx.fillRect(0, -w * 0.16 * wk, L, w * 0.32 * wk);
  ctx.strokeStyle = 'rgba(255,255,255,.7)'; ctx.lineWidth = 4; for (let i = 0; i < 10; i++) { const ph = (t * 3.3 + i / 10) % 1, yy = (hash(i) - 0.5) * w * 1.3; ctx.beginPath(); ctx.moveTo(ph * L, yy); ctx.lineTo(ph * L + 80, yy); ctx.stroke(); }
  ctx.restore(); ctx.restore();
}
// doge-style meteor coin (generic gold coin with a big D), entering with flames
export function dogeMeteor(ctx, x, y, r, t, a = 1) {
  ctx.save(); ctx.globalAlpha *= a; ctx.globalCompositeOperation = 'lighter';
  for (const [k, c, al] of [[3.2, '255,120,30', 0.25], [2.2, '255,190,60', 0.4], [1.5, '255,240,180', 0.5]]) { ctx.fillStyle = lg(ctx, x, y, x + r * 2.6, y - r * 4.5, [[0, `rgba(${c},${al})`], [1, `rgba(${c},0)`]]); ctx.beginPath(); ctx.moveTo(x - r * k * 0.5, y + r * 0.2); ctx.lineTo(x + r * 3, y - r * 5); ctx.lineTo(x + r * k * 0.55, y - r * 0.2); ctx.closePath(); ctx.fill(); }
  ctx.restore();
  coin(ctx, x, y, r, 0.15 * Math.sin(t * 2), a, 'Ð');
}
// cyan predictive HUD over an eye
export function hud(ctx, p, s, t, a = 1) {
  if (a <= 0) return; ctx.save(); ctx.globalAlpha *= a; ctx.translate(p[0], p[1]); ctx.scale(s, s); ctx.globalCompositeOperation = 'lighter';
  ctx.strokeStyle = 'rgba(90,230,255,.9)'; ctx.lineWidth = 2.5; ctx.rotate(t * 2); ctx.beginPath(); ctx.arc(0, 0, 26, 0, TAU * 0.7); ctx.stroke(); ctx.rotate(-t * 4); ctx.beginPath(); ctx.arc(0, 0, 38, 0.3, TAU * 0.4); ctx.stroke(); ctx.rotate(t * 2);
  for (let i = 0; i < 4; i++) { ctx.beginPath(); ctx.moveTo(44 + i * 12, -10 + i * 6); ctx.lineTo(80 + i * 16, -10 + i * 6); ctx.stroke(); }
  ctx.font = '12px MB'; ctx.fillStyle = 'rgba(150,240,255,.9)'; ctx.fillText('PREDICT 99%', 48, -22); ctx.restore();
}
// spark-growth impact frame (Black-Flash style 3 parts over n frames): u 0..1
export function sparkGrowth(ctx, sp, u, rgbA = '255,200,60', rgbB = '255,255,255') {
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.fillStyle = u < 0.5 ? '#000' : '#fff'; ctx.globalAlpha = 0.92; ctx.fillRect(0, 0, W, H); ctx.globalAlpha = 1;
  const n = u < 0.25 ? 1 : u < 0.5 ? 3 : 12, R = rng(77);
  for (let i = 0; i < n; i++) { const an = R() * TAU, d = i ? 80 + R() * 400 * u * 2 : 0, x = sp[0] + Math.cos(an) * d, y = sp[1] + Math.sin(an) * d, r = (i ? 60 : 140) * (0.6 + u * 2);
    ctx.fillStyle = u < 0.5 ? `rgb(${rgbA})` : '#000'; ctx.beginPath(); for (let k = 0; k < 16; k++) { const a2 = k / 16 * TAU, rr = (k % 2 ? 0.25 : 1) * r * (0.7 + R() * 0.6); ctx.lineTo(x + Math.cos(a2) * rr, y + Math.sin(a2) * rr); } ctx.closePath(); ctx.fill(); }
  if (u > 0.6) { ctx.strokeStyle = '#000'; ctx.lineWidth = 10; for (let i = 0; i < 5; i++) { let x = sp[0], y = sp[1], an = R() * TAU; ctx.beginPath(); ctx.moveTo(x, y); for (let k = 0; k < 8; k++) { an += (R() - 0.5) * 1.2; x += Math.cos(an) * 160; y += Math.sin(an) * 160; ctx.lineTo(x, y); } ctx.stroke(); } }
  ctx.restore();
}
// single colour flood impact frame (silhouettes in ink on the colour)
export function floodFrame(ctx, rgb) {
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'saturation'; ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  ctx.globalCompositeOperation = 'luminosity'; ctx.globalCompositeOperation = 'multiply'; ctx.filter = 'none';
  ctx.fillStyle = `rgb(${rgb})`; ctx.fillRect(0, 0, W, H); ctx.globalCompositeOperation = 'color-dodge'; ctx.fillStyle = 'rgba(120,120,120,1)'; ctx.fillRect(0, 0, W, H); ctx.restore();
}
// radial starburst lines behind (screen space)
export function starburst(ctx, sp, t, rgb = '255,255,255', a = 1) {
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = a; const R = rng(Math.floor(t * 30));
  for (let i = 0; i < 70; i++) { const an = R() * TAU, r0 = 120 + R() * 200, r1 = 1400, w = 0.004 + R() * 0.012; ctx.fillStyle = `rgba(${rgb},${0.5 + R() * 0.5})`; ctx.beginPath(); ctx.moveTo(sp[0] + Math.cos(an) * r0, sp[1] + Math.sin(an) * r0); ctx.lineTo(sp[0] + Math.cos(an - w) * r1, sp[1] + Math.sin(an - w) * r1); ctx.lineTo(sp[0] + Math.cos(an + w) * r1, sp[1] + Math.sin(an + w) * r1); ctx.closePath(); ctx.fill(); }
  ctx.restore();
}
