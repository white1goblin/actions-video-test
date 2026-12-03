import { W, H, TAU, clamp, lerp, hash, rng, rg, lg, glow, INK, EASE, noise1, sstep } from './core.js';

export function smoke(ctx, x, y, age, s = 1, seed = 1, col = '230,235,245') {
  if (age < 0 || age > 1.1) return; const u = clamp(age / 1.0, 0, 1);
  for (let i = 0; i < 14; i++) { const a = hash(seed * 13 + i) * TAU, d = (20 + hash(seed + i * 7) * 90) * EASE.o(u) * s, r = (30 + hash(seed * 3 + i) * 40) * s * (0.6 + EASE.o(u) * 0.8);
    const px = x + Math.cos(a) * d, py = y + Math.sin(a) * d * 0.8 - u * 30 * s; const al = (1 - u) * 0.95;
    ctx.fillStyle = rg(ctx, px - r * 0.3, py - r * 0.3, r * 0.1, r, [[0, `rgba(255,255,255,${al})`], [0.6, `rgba(${col},${al * 0.9})`], [1, `rgba(150,155,175,0)`]]); ctx.beginPath(); ctx.arc(px, py, r, 0, TAU); ctx.fill(); }
  if (u < 0.3) { ctx.strokeStyle = `rgba(255,255,255,${1 - u / 0.3})`; ctx.lineWidth = 6 * s; ctx.beginPath(); ctx.arc(x, y, 40 * s + u * 300 * s, 0, TAU); ctx.stroke(); }
}
export function dust(ctx, x, y, age, s = 1, seed = 1) {
  if (age < 0 || age > 1.4) return; const u = clamp(age / 1.4, 0, 1);
  for (let i = 0; i < 18; i++) { const sgn = i % 2 ? 1 : -1, d = (40 + hash(seed + i) * 260) * EASE.o(u) * s, r = (24 + hash(seed * 7 + i) * 46) * s * (0.5 + u);
    const px = x + sgn * d, py = y - 10 * s - hash(i + seed) * 60 * s * u; const al = (1 - u) * 0.6;
    ctx.fillStyle = rg(ctx, px, py, 0, r, [[0, `rgba(170,160,180,${al})`], [1, 'rgba(120,110,130,0)']]); ctx.beginPath(); ctx.arc(px, py, r, 0, TAU); ctx.fill(); }
  for (let i = 0; i < 16; i++) { const sgn = hash(i * 9 + seed) < 0.5 ? -1 : 1, vx = sgn * (200 + hash(i + seed * 3) * 500) * s, vy = -(300 + hash(i * 5 + seed) * 600) * s; const tt = age;
    const px = x + vx * tt, py = y + vy * tt + 1400 * tt * tt * s; if (py > y + 5) continue; const sz = (4 + hash(i) * 8) * s;
    ctx.fillStyle = '#2b2d3a'; ctx.strokeStyle = INK; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(px, py - sz); ctx.lineTo(px + sz, py); ctx.lineTo(px, py + sz * 0.7); ctx.lineTo(px - sz, py); ctx.closePath(); ctx.fill(); ctx.stroke(); }
}
export function impact(ctx, x, y, age, s = 1, rgb = '255,255,255', seed = 1) {
  if (age < 0 || age > 0.38) return; const u = clamp(age / 0.38, 0, 1);
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  glow(ctx, x, y, 220 * s * (0.6 + u), rgb, (1 - u) * 0.9);
  // star spikes
  const R = rng(seed); ctx.fillStyle = `rgba(255,255,255,${1 - u})`;
  for (let i = 0; i < 12; i++) { const a = i / 12 * TAU + R() * 0.3, L = (80 + R() * 170) * s * (0.5 + EASE.o(u)), w = (8 + R() * 10) * s * (1 - u);
    ctx.beginPath(); ctx.moveTo(x + Math.cos(a + 1.57) * w, y + Math.sin(a + 1.57) * w); ctx.lineTo(x + Math.cos(a) * L, y + Math.sin(a) * L); ctx.lineTo(x - Math.cos(a + 1.57) * w, y - Math.sin(a + 1.57) * w); ctx.fill(); }
  ctx.strokeStyle = `rgba(${rgb},${1 - u})`; ctx.lineWidth = 10 * s * (1 - u); ctx.beginPath(); ctx.arc(x, y, (30 + 260 * EASE.o(u)) * s, 0, TAU); ctx.stroke();
  ctx.restore();
  // ink burst in front for anime feel (first frames)
  if (u < 0.14) { ctx.fillStyle = `rgba(255,255,255,${1 - u / 0.14})`; ctx.beginPath(); ctx.arc(x, y, 40 * s, 0, TAU); ctx.fill(); }
}
export function sparks(ctx, x, y, age, n = 30, seed = 1, rgb = '255,220,160', spd = 900, g = 900, s = 1) {
  if (age < 0 || age > 1.2) return; ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineCap = 'round';
  for (let i = 0; i < n; i++) { const a = hash(seed * 11 + i) * TAU, v = spd * (0.3 + hash(seed + i * 3) * 0.9) * s, life = 0.4 + hash(i + seed * 5) * 0.7; if (age > life) continue;
    const t = age, px = x + Math.cos(a) * v * t, py = y + Math.sin(a) * v * t + g * t * t, al = 1 - t / life;
    ctx.strokeStyle = `rgba(${rgb},${al})`; ctx.lineWidth = (2 + hash(i) * 3) * s; ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(px - Math.cos(a) * v * 0.03, py - (Math.sin(a) * v + g * t * 2) * 0.03); ctx.stroke(); }
  ctx.restore();
}
export function speedLines(ctx, t, mode, k = 1, rgb = '255,255,255', cx = W / 2, cy = H / 2) {
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  if (mode === 'radial') { for (let i = 0; i < 90; i++) { const a = hash(i + Math.floor(t * 30) * 0.13) * TAU, r0 = 380 + hash(i * 3 + Math.floor(t * 30)) * 400, r1 = r0 + 300 + hash(i * 7) * 900;
      ctx.strokeStyle = `rgba(${rgb},${0.25 * k + hash(i) * 0.4 * k})`; ctx.lineWidth = 1 + hash(i * 5) * 5; ctx.beginPath(); ctx.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0); ctx.lineTo(cx + Math.cos(a) * r1, cy + Math.sin(a) * r1); ctx.stroke(); } }
  else { const dir = mode === 'left' ? -1 : 1; for (let i = 0; i < 60; i++) { const y = hash(i * 3 + Math.floor(t * 20)) * H, L = 200 + hash(i) * 600, x = ((hash(i * 7) * W * 2 + t * 4000 * dir) % (W * 1.6) + W * 1.6) % (W * 1.6) - W * 0.3;
      ctx.strokeStyle = `rgba(${rgb},${(0.15 + hash(i + 1) * 0.35) * k})`; ctx.lineWidth = 1 + hash(i + 2) * 4; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - L * dir, y); ctx.stroke(); } }
  ctx.restore();
}
export function rasengan(ctx, x, y, r, t, a = 1) {
  if (r <= 0) return; ctx.save(); ctx.globalAlpha = a; ctx.globalCompositeOperation = 'lighter';
  glow(ctx, x, y, r * 3.2, '90,170,255', 0.7);
  ctx.fillStyle = rg(ctx, x, y, 0, r, [[0, 'rgba(255,255,255,1)'], [0.45, 'rgba(170,225,255,.9)'], [0.85, 'rgba(60,140,255,.65)'], [1, 'rgba(40,100,255,0)']]); ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  ctx.lineCap = 'round';
  for (let i = 0; i < 16; i++) { const rr = r * (0.3 + hash(i) * 0.7), a0 = t * (14 + hash(i + 3) * 10) * (i % 2 ? 1 : -1) + hash(i + 9) * TAU, ty = 0.3 + hash(i + 5) * 0.7, tilt = hash(i + 6) * TAU;
    ctx.strokeStyle = `rgba(230,248,255,${0.5 + hash(i + 2) * 0.5})`; ctx.lineWidth = 1.5 + hash(i + 4) * 2.5; ctx.beginPath(); ctx.ellipse(x, y, rr, rr * ty, tilt, a0, a0 + 1.6 + hash(i + 7) * 1.5); ctx.stroke(); }
  ctx.strokeStyle = 'rgba(200,240,255,.8)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(x, y, r * 1.05, 0, TAU); ctx.stroke();
  ctx.restore();
}
export function rasenshuriken(ctx, cx, cy, S, t, a = 1) {
  if (S <= 0) return; ctx.save(); ctx.globalAlpha = a; ctx.globalCompositeOperation = 'lighter'; const sp = t * 18;
  glow(ctx, cx, cy, 260 * S, '120,190,255', 0.85);
  for (let b = 0; b < 4; b++) { const a0 = b * TAU / 4 + sp;
    for (let l = 0; l < 6; l++) { ctx.beginPath(); const w = 0.55 - l * 0.05;
      for (let q = 0; q <= 1.001; q += 0.05) { const r = (40 + q * 210) * S, aa = a0 + q * 1.25 + l * 0.03; const x = cx + Math.cos(aa) * r, y = cy + Math.sin(aa) * r * 0.82; q == 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y); }
      for (let q = 1; q >= 0; q -= 0.05) { const r = (40 + q * (210 - 40 * (1 - q))) * S, aa = a0 + q * 1.25 + w * (1 - q) * 0.9 + l * 0.03; ctx.lineTo(cx + Math.cos(aa) * r * 0.92, cy + Math.sin(aa) * r * 0.82 * 0.92); }
      ctx.closePath(); ctx.fillStyle = `rgba(${170 + l * 12},${220 + l * 5},255,${0.18 - l * 0.012})`; ctx.fill(); }
    ctx.strokeStyle = 'rgba(235,250,255,.9)'; ctx.lineWidth = 3 * S; ctx.beginPath(); for (let q = 0; q <= 1.001; q += 0.04) { const r = (40 + q * 210) * S, aa = a0 + q * 1.25; const x = cx + Math.cos(aa) * r, y = cy + Math.sin(aa) * r * 0.82; q == 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y); } ctx.stroke(); }
  for (let k = 0; k < 24; k++) { const r0 = (70 + hash(k) * 170) * S, a0 = hash(k + 3) * TAU + sp * (0.5 + hash(k + 1)); ctx.strokeStyle = `rgba(210,240,255,${0.2 + hash(k + 2) * 0.4})`; ctx.lineWidth = 1 + hash(k + 5) * 1.5; ctx.beginPath(); ctx.ellipse(cx, cy, r0, r0 * 0.8, 0, a0, a0 + 0.4 + hash(k + 9)); ctx.stroke(); }
  ctx.restore(); rasengan(ctx, cx, cy, 58 * S, t, a);
  ctx.save(); ctx.globalAlpha = a; ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(220,245,255,.85)'; ctx.lineWidth = 3 * S; ctx.beginPath(); ctx.ellipse(cx, cy, 92 * S, 74 * S, 0.2 + sp * 0.3, 0, TAU); ctx.stroke(); ctx.restore();
}
export function ripple(ctx, x, y, age, s = 1, rgb = '150,220,255') { // infinity contact
  if (age < 0) return; ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (let k = 0; k < 5; k++) { const ph = ((age * 1.6 + k / 5) % 1), r = (20 + ph * 150) * s; ctx.strokeStyle = `rgba(${rgb},${(1 - ph) * 0.8})`; ctx.lineWidth = 3 * s * (1 - ph) + 0.5;
    ctx.beginPath(); for (let i = 0; i <= 60; i++) { const a = i / 60 * TAU, rr = r * (1 + 0.06 * Math.sin(a * 8 + age * 20)); const px = x + Math.cos(a) * rr * 0.55, py = y + Math.sin(a) * rr; i ? ctx.lineTo(px, py) : ctx.moveTo(px, py); } ctx.stroke(); }
  glow(ctx, x, y, 90 * s, rgb, 0.4); ctx.restore();
}
export function blueOrb(ctx, x, y, r, t, a = 1) {
  if (r <= 0) return; ctx.save(); ctx.globalAlpha = a;
  ctx.globalCompositeOperation = 'lighter'; glow(ctx, x, y, r * 4, '40,110,255', 0.8);
  for (let i = 0; i < 40; i++) { const an = hash(i) * TAU + t * 0.5, ph = (t * 1.4 + hash(i + 3)) % 1, d = r * (4 - ph * 3.2); ctx.strokeStyle = `rgba(140,200,255,${ph * 0.8})`; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(x + Math.cos(an) * d, y + Math.sin(an) * d); ctx.lineTo(x + Math.cos(an + 0.3) * (d - r * 0.6), y + Math.sin(an + 0.3) * (d - r * 0.6)); ctx.stroke(); }
  ctx.globalCompositeOperation = 'source-over';
  ctx.fillStyle = rg(ctx, x, y, 0, r, [[0, '#000418'], [0.55, '#06185a'], [0.85, '#2f7dff'], [1, 'rgba(160,220,255,1)']]); ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(190,230,255,.9)'; ctx.lineWidth = 3; for (let k = 0; k < 3; k++) { ctx.beginPath(); ctx.ellipse(x, y, r * 1.25, r * 0.35, t * 3 + k * 1.05, 0, TAU); ctx.stroke(); }
  ctx.restore();
}
export function redOrb(ctx, x, y, r, t, a = 1) {
  if (r <= 0) return; ctx.save(); ctx.globalAlpha = a; ctx.globalCompositeOperation = 'lighter';
  glow(ctx, x, y, r * 4.5, '255,40,30', 0.85);
  const R = rng(Math.floor(t * 30)); ctx.lineCap = 'round';
  for (let i = 0; i < 9; i++) { let an = R() * TAU, px = x, py = y; ctx.beginPath(); ctx.moveTo(px, py); const L = r * (1.5 + R() * 2.5); for (let k = 0; k < 7; k++) { an += (R() - 0.5) * 0.9; px += Math.cos(an) * L / 7; py += Math.sin(an) * L / 7; ctx.lineTo(px, py); } ctx.strokeStyle = 'rgba(255,90,70,.9)'; ctx.lineWidth = 3; ctx.stroke(); ctx.strokeStyle = 'rgba(255,230,220,.8)'; ctx.lineWidth = 1; ctx.stroke(); }
  ctx.fillStyle = rg(ctx, x, y, 0, r, [[0, '#ffffff'], [0.35, '#ffb0a0'], [0.7, '#ff2a1a'], [1, 'rgba(200,0,0,0)']]); ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  ctx.restore();
}
export function purple(ctx, x, y, r, t, a = 1) {
  if (r <= 0) return; ctx.save(); ctx.globalAlpha = a; ctx.globalCompositeOperation = 'lighter';
  glow(ctx, x, y, r * 3.2, '170,60,255', 0.9);
  for (let i = 0; i < 26; i++) { const rr = r * (0.5 + hash(i) * 0.75), a0 = t * (5 + hash(i + 3) * 6) * (i % 2 ? 1 : -1) + hash(i + 9) * TAU; ctx.strokeStyle = `rgba(${200 + hash(i) * 55 | 0},${120 + hash(i + 1) * 100 | 0},255,${0.4 + hash(i + 2) * 0.5})`; ctx.lineWidth = 2 + hash(i + 4) * 5;
    ctx.beginPath(); ctx.ellipse(x, y, rr, rr * (0.3 + hash(i + 5) * 0.7), hash(i + 6) * TAU, a0, a0 + 1.4 + hash(i + 7) * 2); ctx.stroke(); }
  ctx.globalCompositeOperation = 'source-over';
  ctx.fillStyle = rg(ctx, x, y, 0, r * 0.95, [[0, 'rgba(10,0,30,.95)'], [0.6, 'rgba(70,0,140,.85)'], [0.92, 'rgba(190,90,255,.9)'], [1, 'rgba(240,200,255,0)']]); ctx.beginPath(); ctx.arc(x, y, r * 0.95, 0, TAU); ctx.fill();
  ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(240,210,255,.9)'; ctx.lineWidth = 4; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.stroke();
  ctx.restore();
}
export function bolt(ctx, x0, y0, x1, y1, seed, w = 4, col = '255,40,40', inner = '255,240,240', jag = 0.25) {
  const R = rng(seed), n = 10, pts = [[x0, y0]]; const dx = x1 - x0, dy = y1 - y0, L = Math.hypot(dx, dy), nx = -dy / L, ny = dx / L;
  for (let i = 1; i < n; i++) { const u = i / n, o = (R() - 0.5) * L * jag; pts.push([x0 + dx * u + nx * o, y0 + dy * u + ny * o]); } pts.push([x1, y1]);
  ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  for (const [lw, c] of [[w * 3, `rgba(${col},.35)`], [w, `rgba(${col},1)`], [w * 0.35, `rgba(${inner},1)`]]) { ctx.strokeStyle = c; ctx.lineWidth = lw; ctx.beginPath(); pts.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke(); }
  ctx.restore(); return pts;
}
export function blackFlash(ctx, x, y, age, s = 1) {
  if (age < 0 || age > 0.7) return; const u = age / 0.7;
  for (let i = 0; i < 10; i++) { const a = hash(i * 7 + 3) * TAU, L = (160 + hash(i) * 380) * s * (0.4 + EASE.o(u)); const ex = x + Math.cos(a) * L, ey = y + Math.sin(a) * L;
    ctx.globalAlpha = 1 - u; bolt(ctx, x, y, ex, ey, i * 13 + Math.floor(age * 40), 7 * s, '10,0,0', '255,30,30', 0.35);
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; bolt(ctx, x, y, ex, ey, i * 13 + Math.floor(age * 40), 2.5 * s, '255,30,20', '255,200,200', 0.35); ctx.restore(); }
  ctx.globalAlpha = 1; glow(ctx, x, y, 200 * s, '255,20,20', (1 - u) * 0.8);
}
export function aura(ctx, J, t, a, rgb = '255,180,40', scale = 1) {
  if (a <= 0) return; ctx.save(); ctx.globalCompositeOperation = 'lighter';
  const pts = [J.H, J.Sh, J.Hd, J.hF, J.hB, J.fF, J.fB, J.kF, J.kB, J.eF, J.eB];
  for (const p of pts) glow(ctx, p[0], p[1], 120 * scale, rgb, 0.18 * a);
  for (let i = 0; i < 46; i++) { const p = pts[i % pts.length], ph = (t * (1.6 + hash(i) * 1.4) + hash(i + 5)) % 1; const bx = p[0] + (hash(i + 1) - 0.5) * 90 * scale, by = p[1] + (hash(i + 2) - 0.5) * 60 * scale;
    const h = (60 + hash(i + 3) * 120) * scale, w = (14 + hash(i + 4) * 20) * scale, yy = by - ph * h * 0.8, al = Math.sin(ph * Math.PI) * a * 0.55;
    ctx.fillStyle = lg(ctx, bx, yy + w, bx, yy - h, [[0, `rgba(${rgb},${al})`], [1, `rgba(${rgb},0)`]]); ctx.beginPath(); ctx.moveTo(bx - w, yy + w); ctx.quadraticCurveTo(bx - w * 0.8 + Math.sin(t * 8 + i) * 10, yy - h * 0.5, bx + Math.sin(t * 6 + i) * 14, yy - h); ctx.quadraticCurveTo(bx + w * 0.8, yy - h * 0.4, bx + w, yy + w); ctx.closePath(); ctx.fill(); }
  ctx.restore();
}
export function trail(ctx, pts, w, rgb, a = 1) { // fading smear through recent positions
  if (pts.length < 2) return; ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineCap = 'round';
  for (let i = 1; i < pts.length; i++) { const u = i / pts.length; ctx.strokeStyle = `rgba(${rgb},${(1 - u) * 0.55 * a})`; ctx.lineWidth = w * (1 - u * 0.7); ctx.beginPath(); ctx.moveTo(pts[i - 1][0], pts[i - 1][1]); ctx.lineTo(pts[i][0], pts[i][1]); ctx.stroke(); }
  ctx.restore();
}
export function disintegrate(ctx, J, u, t) { // purple-lit ash particles flying from body
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; const pts = [J.H, J.Sh, J.Hd, J.hF, J.hB, J.fF, J.fB, J.kF, J.kB];
  for (let i = 0; i < 220; i++) { const p = pts[i % pts.length], st = hash(i) * 0.6; const k = clamp((u - st) / 0.4, 0, 1); if (k <= 0 || k >= 1) continue;
    const x = p[0] + (hash(i + 1) - 0.5) * 80 + k * (200 + hash(i + 2) * 500), y = p[1] + (hash(i + 3) - 0.5) * 80 - k * (100 + hash(i + 4) * 300);
    ctx.fillStyle = `rgba(${200 + hash(i) * 55 | 0},${120 + hash(i + 6) * 100 | 0},255,${1 - k})`; ctx.fillRect(x, y, 3 + hash(i + 7) * 6, 3 + hash(i + 8) * 6); }
  ctx.restore();
}
// ---------- text ----------
export function shout(ctx, jp, en, x, y, age, dur, col = '#ffffff', glowc = 'rgba(90,200,255,1)', size = 120) {
  if (age < 0 || age > dur) return; const u = clamp(age / 0.18, 0, 1), out = 1 - sstep(dur - 0.25, dur, age);
  const sc = lerp(2.2, 1, EASE.oo(u)) * (1 + age * 0.03); ctx.save(); ctx.globalAlpha = u * out; ctx.translate(x + (age < 0.25 ? (hash(Math.floor(age * 60)) - 0.5) * 16 : 0), y); ctx.scale(sc, sc);
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  if (jp) { ctx.font = `900 ${size}px JP`; { const mw = ctx.measureText(jp).width; if (mw > 960) ctx.scale(960 / mw, 960 / mw); } ctx.shadowColor = glowc; ctx.shadowBlur = 40; ctx.lineWidth = 14; ctx.strokeStyle = 'rgba(0,0,10,.95)'; ctx.strokeText(jp, 0, 0); ctx.fillStyle = col; ctx.fillText(jp, 0, 0); ctx.shadowBlur = 0; }
  if (en) { ctx.font = `${Math.round(size * 0.42)}px MB`; if (!jp) { const mw = ctx.measureText(en).width; if (mw > 1000) ctx.scale(1000 / mw, 1000 / mw); } ctx.lineWidth = Math.max(8, size * 0.05); ctx.strokeStyle = 'rgba(0,0,10,.9)'; const yy = jp ? size * 0.82 : 0; ctx.strokeText(en, 0, yy); ctx.fillStyle = '#fff'; ctx.fillText(en, 0, yy); }
  ctx.restore();
}
export function caption(ctx, txt, y, age, dur, col = '#fff') { // subtitle style
  if (age < 0 || age > dur) return; const a = Math.min(1, age / 0.1, (dur - age) / 0.15); ctx.save(); ctx.globalAlpha = a; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.font = '54px MB, JP';
  ctx.lineWidth = 10; ctx.strokeStyle = 'rgba(0,0,0,.9)'; ctx.strokeText(txt, W / 2, y); ctx.fillStyle = col; ctx.fillText(txt, W / 2, y); ctx.restore();
}
// soccer ball: white with dark pentagons, spins
export function football(ctx, x, y, r, t, a = 1, spin = 6) {
  if (r <= 1 || a <= 0) return; ctx.save(); ctx.globalAlpha *= a; ctx.translate(x, y);
  ctx.beginPath(); ctx.arc(0, 0, r + 3, 0, Math.PI * 2); ctx.fillStyle = '#05060c'; ctx.fill();
  const g = ctx.createRadialGradient(-r * 0.35, -r * 0.35, r * 0.1, 0, 0, r); g.addColorStop(0, '#ffffff'); g.addColorStop(0.7, '#e8ecf2'); g.addColorStop(1, '#9aa3b2');
  ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.fillStyle = g; ctx.fill();
  ctx.save(); ctx.clip(); ctx.rotate(t * spin);
  const pent = (cx, cy, s) => { ctx.beginPath(); for (let i = 0; i < 5; i++) { const q = i / 5 * Math.PI * 2 - Math.PI / 2; ctx.lineTo(cx + Math.cos(q) * s, cy + Math.sin(q) * s); } ctx.closePath(); ctx.fillStyle = '#14161f'; ctx.fill(); };
  const ph = (t * spin * 0.15) % 1;
  pent(0, 0, r * 0.32);
  for (let i = 0; i < 5; i++) { const q = i / 5 * Math.PI * 2 - Math.PI / 2 + Math.PI / 5; const d = r * 0.78; pent(Math.cos(q) * d, Math.sin(q) * d, r * 0.26);
    ctx.strokeStyle = '#14161f'; ctx.lineWidth = Math.max(1, r * 0.04); ctx.beginPath(); ctx.moveTo(Math.cos(q) * r * 0.3, Math.sin(q) * r * 0.3); ctx.lineTo(Math.cos(q) * r * 0.55, Math.sin(q) * r * 0.55); ctx.stroke(); }
  ctx.restore();
  ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(255,255,255,.5)'; ctx.lineWidth = r * 0.08; ctx.beginPath(); ctx.arc(0, 0, r * 0.85, -2.6, -1.6); ctx.stroke();
  ctx.restore();
}

// ================= v-MUSK additions =================
// glowing ground fissures (world space, ground plane y>=0 is the road in front; perspective-flattened)
export function fissures(ctx, x, age, s = 1, seed = 1, rgb = '255,150,40', cool = 3.5, spread = 0.35, n = 9) {
  if (age < 0) return; const grow = EASE.oo(clamp(age / spread, 0, 1)), heat = clamp(1 - (age - spread) / cool, 0.18, 1);
  const R = rng(seed * 97 + 5); ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  const paths = [];
  for (let i = 0; i < n; i++) { const dir = i % 2 ? 1 : -1; let a = (R() * 0.5 + 0.02) * (R() < 0.5 ? 1 : -1), px = x, py = 6 + R() * 10; const L = (260 + R() * 520) * s * grow, seg = 12; const pts = [[px, py]];
    for (let k = 0; k < seg; k++) { a += (R() - 0.5) * 0.7; px += dir * Math.cos(a) * L / seg; py = Math.max(4, py + Math.sin(a) * L / seg * 0.32 + (R() - 0.35) * 6 * s); pts.push([px, py]); }
    paths.push(pts);
    if (R() < 0.6) { const b0 = pts[4 + (R() * 5 | 0)]; let bx = b0[0], by = b0[1], ba = (R() - 0.5) * 2; const bp = [[bx, by]]; for (let k = 0; k < 5; k++) { ba += (R() - 0.5) * 0.8; bx += dir * Math.cos(ba) * L * 0.05; by = Math.max(4, by + Math.abs(Math.sin(ba)) * L * 0.02 + 2); bp.push([bx, by]); } paths.push(bp); } }
  const stroke = (pts, w, col) => { ctx.strokeStyle = col; ctx.lineWidth = w; ctx.beginPath(); pts.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke(); };
  for (const p of paths) stroke(p, 14 * s, 'rgba(5,5,10,.95)');
  ctx.globalCompositeOperation = 'lighter';
  const fl = 0.85 + 0.15 * Math.sin(age * 23 + seed);
  for (const p of paths) { stroke(p, 26 * s * heat, `rgba(${rgb},${0.22 * heat * fl})`); stroke(p, 8 * s, `rgba(${rgb},${0.9 * heat * fl})`); stroke(p, 3 * s, `rgba(255,250,230,${0.9 * heat * heat})`); }
  glow(ctx, x, 20, 260 * s, rgb, 0.5 * heat * fl);
  ctx.restore();
}
// rock chunks levitating / flung. mode 'lift': rise and hover; 'fling': ballistic
export function rocks(ctx, x, age, s = 1, seed = 1, n = 14, mode = 'fling', rgb = '255,150,40', span = 500, dur = 2.5) {
  if (age < 0 || age > dur + 1) return; const R = rng(seed * 31 + 7);
  for (let i = 0; i < n; i++) { const ox = (R() - 0.5) * span * s, sz = (10 + R() * 30) * s, rot0 = R() * TAU, vr = (R() - 0.5) * 4, d0 = R() * 0.3; const tt = age - d0; if (tt < 0) { R(); R(); continue; }
    let px, py; const v1 = R(), v2 = R();
    if (mode === 'lift') { const up = EASE.o(clamp(tt / 1.2, 0, 1)) * (120 + v1 * 380) * s; const fall = tt > dur ? (tt - dur) * (tt - dur) * 1600 : 0; px = x + ox + Math.sin(tt * 1.3 + i) * 8; py = -up + Math.sin(tt * 2 + i) * 10 * s + fall; if (py > 0) continue; }
    else { const vx = (ox / (span * s)) * (500 + v1 * 900) * s, vy = -(500 + v2 * 1100) * s; px = x + ox * 0.3 + vx * tt; py = vy * tt + 1500 * tt * tt; if (py > 5) continue; }
    ctx.save(); ctx.translate(px, py); ctx.rotate(rot0 + vr * tt);
    ctx.beginPath(); ctx.moveTo(-sz, -sz * 0.3); ctx.lineTo(-sz * 0.3, -sz * 0.85); ctx.lineTo(sz * 0.7, -sz * 0.6); ctx.lineTo(sz, sz * 0.15); ctx.lineTo(sz * 0.2, sz * 0.75); ctx.lineTo(-sz * 0.75, sz * 0.5); ctx.closePath();
    ctx.fillStyle = '#2c2f3d'; ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 2.5; ctx.stroke();
    ctx.fillStyle = 'rgba(120,125,150,.5)'; ctx.beginPath(); ctx.moveTo(-sz * 0.9, -sz * 0.3); ctx.lineTo(-sz * 0.3, -sz * 0.8); ctx.lineTo(sz * 0.6, -sz * 0.55); ctx.lineTo(0, -sz * 0.1); ctx.closePath(); ctx.fill();
    if (rgb) { ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = `rgba(${rgb},.7)`; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(sz, sz * 0.15); ctx.lineTo(sz * 0.2, sz * 0.75); ctx.lineTo(-sz * 0.75, sz * 0.5); ctx.stroke(); }
    ctx.restore(); }
}
// ground shockwave: flattened ring + dome
export function shockwave(ctx, x, y, age, s = 1, rgb = '255,220,160', dur = 0.9) {
  if (age < 0 || age > dur) return; const u = age / dur, e = EASE.oo(u); ctx.save(); ctx.globalCompositeOperation = 'lighter';
  ctx.strokeStyle = `rgba(${rgb},${(1 - u) * 0.9})`; ctx.lineWidth = 30 * s * (1 - u) + 2; ctx.beginPath(); ctx.ellipse(x, y, 1500 * s * e + 20, 170 * s * e + 6, 0, 0, TAU); ctx.stroke();
  ctx.lineWidth = 10 * s * (1 - u); ctx.strokeStyle = `rgba(255,255,255,${(1 - u) * 0.8})`; ctx.beginPath(); ctx.ellipse(x, y, 1300 * s * e, 140 * s * e, 0, 0, TAU); ctx.stroke();
  ctx.strokeStyle = `rgba(${rgb},${(1 - u) * 0.45})`; ctx.lineWidth = 50 * s * (1 - u); ctx.beginPath(); ctx.ellipse(x, y - 10, 900 * s * e, 900 * s * e, 0, Math.PI, TAU); ctx.stroke();
  ctx.restore();
}
// big energy beam from (x0,y0) to (x1,y1)
export function beam(ctx, x0, y0, x1, y1, w, t, rgb = '90,220,255', a = 1) {
  if (a <= 0 || w <= 0) return; const dx = x1 - x0, dy = y1 - y0, L = Math.hypot(dx, dy), an = Math.atan2(dy, dx);
  ctx.save(); ctx.translate(x0, y0); ctx.rotate(an); ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = a;
  for (const [k, al] of [[2.6, 0.18], [1.7, 0.3], [1.15, 0.55]]) { ctx.fillStyle = lg(ctx, 0, -w * k, 0, w * k, [[0, `rgba(${rgb},0)`], [0.5, `rgba(${rgb},${al})`], [1, `rgba(${rgb},0)`]]); ctx.fillRect(0, -w * k, L, 2 * w * k); }
  // wobbling body
  ctx.beginPath(); const n = 40; for (let i = 0; i <= n; i++) { const xx = L * i / n, ww = w * 0.62 * (1 + 0.12 * Math.sin(i * 1.7 - t * 40) + 0.08 * Math.sin(i * 0.6 + t * 23)); i ? ctx.lineTo(xx, -ww) : ctx.moveTo(xx, -ww); }
  for (let i = n; i >= 0; i--) { const xx = L * i / n, ww = w * 0.62 * (1 + 0.12 * Math.sin(i * 1.3 + t * 37) + 0.08 * Math.sin(i * 0.8 - t * 19)); ctx.lineTo(xx, ww); } ctx.closePath();
  ctx.fillStyle = lg(ctx, 0, -w * 0.62, 0, w * 0.62, [[0, `rgba(${rgb},.75)`], [0.3, 'rgba(235,252,255,.95)'], [0.5, 'rgba(255,255,255,1)'], [0.7, 'rgba(235,252,255,.95)'], [1, `rgba(${rgb},.75)`]]); ctx.fill();
  // streaks
  for (let i = 0; i < 18; i++) { const ph = (t * (3 + hash(i) * 3) + hash(i + 2)) % 1, yy = (hash(i + 5) - 0.5) * w * 1.3; ctx.strokeStyle = `rgba(255,255,255,${0.5 * Math.sin(ph * Math.PI)})`; ctx.lineWidth = 2 + hash(i + 3) * 4; ctx.beginPath(); ctx.moveTo(ph * L, yy); ctx.lineTo(ph * L + 120 + hash(i) * 200, yy); ctx.stroke(); }
  glow(ctx, 0, 0, w * 2.6, rgb, 0.8); glow(ctx, L, 0, w * 3.2, rgb, 0.8); ctx.restore();
}
// fiery golden football
export function fireBall(ctx, x, y, r, t, vx = -1, vy = 0, a = 1, spin = 14, rgb = '255,170,40') {
  if (r <= 1 || a <= 0) return; const sp = Math.hypot(vx, vy) || 1, dx = -vx / sp, dy = -vy / sp;
  ctx.save(); ctx.globalAlpha = a; ctx.globalCompositeOperation = 'lighter'; glow(ctx, x, y, r * 4, rgb, 0.85);
  // flame tongues streaming opposite velocity + upward
  for (let i = 0; i < 22; i++) { const ph = (t * (2.6 + hash(i) * 2) + hash(i + 1)) % 1, len = r * (1.5 + hash(i + 2) * 2.8) * (0.4 + ph), off = (hash(i + 3) - 0.5) * r * 1.5;
    const bx = x + dx * len - dy * off * (1 - ph) + 0, by = y + dy * len + dx * off * (1 - ph) - ph * r * 0.6, rr = r * (0.9 - ph * 0.7);
    ctx.fillStyle = rg(ctx, bx, by, 0, rr, [[0, `rgba(255,${200 + hash(i) * 55 | 0},120,${0.5 * (1 - ph)})`], [1, 'rgba(255,60,0,0)']]); ctx.beginPath(); ctx.arc(bx, by, rr, 0, TAU); ctx.fill(); }
  ctx.restore(); football(ctx, x, y, r, t, a, spin);
  ctx.save(); ctx.globalAlpha = a * 0.55; ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = rg(ctx, x, y, 0, r * 1.15, [[0, 'rgba(255,220,120,.5)'], [0.8, 'rgba(255,150,30,.6)'], [1, 'rgba(255,120,0,0)']]); ctx.beginPath(); ctx.arc(x, y, r * 1.15, 0, TAU); ctx.fill(); ctx.restore();
}
// screen-space lens flare
export function lensFlare(ctx, x, y, s, rgb = '255,220,160', a = 1) {
  if (a <= 0) return; ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = a;
  glow(ctx, x, y, 260 * s, rgb, 0.8); glow(ctx, x, y, 70 * s, '255,255,255', 1);
  ctx.fillStyle = lg(ctx, x - 900 * s, y, x + 900 * s, y, [[0, `rgba(${rgb},0)`], [0.5, 'rgba(255,255,255,.9)'], [1, `rgba(${rgb},0)`]]); ctx.fillRect(x - 900 * s, y - 4 * s, 1800 * s, 8 * s);
  ctx.fillStyle = lg(ctx, x, y - 300 * s, x, y + 300 * s, [[0, `rgba(${rgb},0)`], [0.5, 'rgba(255,255,255,.6)'], [1, `rgba(${rgb},0)`]]); ctx.fillRect(x - 2 * s, y - 300 * s, 4 * s, 600 * s);
  const cx = W / 2, cy = H / 2; for (const [k, r, c] of [[0.5, 40, '120,200,255'], [-0.3, 70, '255,160,90'], [-0.8, 26, '180,255,200'], [1.3, 90, '200,140,255']]) { const px = cx + (x - cx) * k, py = cy + (y - cy) * k; ctx.fillStyle = `rgba(${c},.12)`; ctx.beginPath(); ctx.arc(px, py, r * s, 0, TAU); ctx.fill(); }
  ctx.restore();
}
// Cybertruck (side view), x center, ground at y=0, facing fc, scale s
export function cybertruck(ctx, x, y, s, fc, t, o = {}) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(o.tilt || 0); ctx.scale(fc * s, s); ctx.lineJoin = 'round';
  const body = [[-330, -60], [-330, -140], [-40, -250], [300, -150], [330, -120], [330, -60]];
  ctx.beginPath(); body.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath();
  ctx.fillStyle = lg(ctx, 0, -250, 0, -60, [[0, '#e7ebf0'], [0.45, '#b7bec8'], [0.5, '#8e96a3'], [1, '#c9cfd8']]); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 6; ctx.stroke();
  // window
  ctx.beginPath(); ctx.moveTo(-30, -236); ctx.lineTo(240, -160); ctx.lineTo(60, -150); ctx.lineTo(-120, -168); ctx.closePath(); ctx.fillStyle = lg(ctx, -30, -236, 200, -150, [[0, '#1a2030'], [1, '#05070c']]); ctx.fill(); ctx.stroke();
  if (o.crack) { ctx.save(); ctx.clip(); ctx.strokeStyle = 'rgba(230,240,255,.9)'; ctx.lineWidth = 2; const R = rng(9); for (let i = 0; i < 12; i++) { let a = i / 12 * TAU, px = 70, py = -180; ctx.beginPath(); ctx.moveTo(px, py); for (let k = 0; k < 4; k++) { a += (R() - 0.5) * 0.5; px += Math.cos(a) * 30 * o.crack; py += Math.sin(a) * 30 * o.crack; ctx.lineTo(px, py); } ctx.stroke(); } for (const r of [14, 30]) { ctx.beginPath(); ctx.arc(70, -180, r * o.crack, 0, TAU); ctx.stroke(); } ctx.restore(); }
  ctx.strokeStyle = 'rgba(60,66,80,.6)'; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(-330, -110); ctx.lineTo(330, -100); ctx.stroke(); ctx.beginPath(); ctx.moveTo(-40, -150); ctx.lineTo(-40, -60); ctx.stroke(); ctx.beginPath(); ctx.moveTo(150, -150); ctx.lineTo(150, -60); ctx.stroke();
  // light bar
  ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(255,255,255,.95)'; ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(300, -148); ctx.lineTo(330, -126); ctx.stroke(); if (o.lights) { glow(ctx, 330, -130, 200, '220,240,255', 0.7 * o.lights); ctx.fillStyle = lg(ctx, 330, -130, 1400, -60, [[0, `rgba(220,240,255,${0.35 * o.lights})`], [1, 'rgba(220,240,255,0)']]); ctx.beginPath(); ctx.moveTo(330, -140); ctx.lineTo(1400, -260); ctx.lineTo(1400, 40); ctx.closePath(); ctx.fill(); }
  ctx.strokeStyle = 'rgba(255,40,40,.9)'; ctx.beginPath(); ctx.moveTo(-330, -136); ctx.lineTo(-330, -70); ctx.stroke(); glow(ctx, -330, -100, 50, '255,40,40', 0.5);
  ctx.globalCompositeOperation = 'source-over';
  // wheels
  for (const wx of [-200, 210]) { const sp = (o.spin || 0); ctx.fillStyle = '#0a0b10'; ctx.beginPath(); ctx.arc(wx, -50, 62, 0, TAU); ctx.fill(); ctx.strokeStyle = INK; ctx.stroke(); ctx.fillStyle = '#3a3f4c'; ctx.beginPath(); ctx.arc(wx, -50, 34, 0, TAU); ctx.fill();
    ctx.strokeStyle = '#8a92a2'; ctx.lineWidth = 4; for (let k = 0; k < 5; k++) { const a = sp + k / 5 * TAU; ctx.beginPath(); ctx.moveTo(wx, -50); ctx.lineTo(wx + Math.cos(a) * 30, -50 + Math.sin(a) * 30); ctx.stroke(); } }
  ctx.restore();
}
// rocket booster: nose at (x,y) pointing angle ang (radians, 0 = right), length Lh
export function rocket(ctx, x, y, ang, s, t, flame = 1) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.scale(s, s); ctx.lineJoin = 'round';
  // flame behind (negative x)
  if (flame > 0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; const fl = 1 + 0.15 * Math.sin(t * 60);
    for (const [len, w, c] of [[900, 110, '255,120,30'], [620, 70, '255,200,90'], [380, 36, '255,255,230']]) { const L = len * flame * fl; ctx.fillStyle = lg(ctx, -560, 0, -560 - L, 0, [[0, `rgba(${c},.95)`], [1, `rgba(${c},0)`]]); ctx.beginPath(); ctx.moveTo(-560, -w); ctx.quadraticCurveTo(-560 - L * 0.5, -w * 0.8, -560 - L, 0); ctx.quadraticCurveTo(-560 - L * 0.5, w * 0.8, -560, w); ctx.closePath(); ctx.fill(); }
    glow(ctx, -580, 0, 380 * flame, '255,170,60', 0.9); ctx.restore(); }
  // body
  ctx.beginPath(); ctx.moveTo(0, 0); ctx.quadraticCurveTo(-20, -52, -110, -56); ctx.lineTo(-540, -56); ctx.lineTo(-560, -64); ctx.lineTo(-560, 64); ctx.lineTo(-540, 56); ctx.lineTo(-110, 56); ctx.quadraticCurveTo(-20, 52, 0, 0); ctx.closePath();
  ctx.fillStyle = lg(ctx, 0, -56, 0, 56, [[0, '#ffffff'], [0.4, '#e4e8ee'], [1, '#7c8594']]); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 6; ctx.stroke();
  ctx.fillStyle = '#16181f'; ctx.fillRect(-180, -56, 40, 112); ctx.strokeRect(-180, -56, 40, 112);
  ctx.fillStyle = 'rgba(40,40,50,.8)'; ctx.font = '900 40px MB'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('SPACE', -330, 0);
  // grid fins + legs
  ctx.fillStyle = '#2b2f3a'; for (const sy of [-1, 1]) { ctx.fillRect(-210, sy * 56 - (sy > 0 ? 0 : 26), 50, 26); ctx.beginPath(); ctx.moveTo(-520, sy * 56); ctx.lineTo(-600, sy * 110); ctx.lineTo(-580, sy * 116); ctx.lineTo(-500, sy * 60); ctx.closePath(); ctx.fill(); ctx.stroke(); }
  // soot gradient near engine
  ctx.fillStyle = lg(ctx, -560, 0, -380, 0, [[0, 'rgba(20,20,25,.7)'], [1, 'rgba(20,20,25,0)']]); ctx.fillRect(-560, -56, 180, 112);
  ctx.restore();
}
// starlink satellite train in screen space
export function satellites(ctx, t, a, x0 = 120, y0 = 260, x1 = 980, y1 = 120, n = 12, flash = 0) {
  if (a <= 0) return; ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (let i = 0; i < n; i++) { const u = i / (n - 1), x = lerp(x0, x1, u), y = lerp(y0, y1, u) + Math.sin(u * 3 + t) * 6; const tw = 0.7 + 0.3 * Math.sin(t * 9 + i);
    glow(ctx, x, y, 50 + flash * 120, '160,230,255', a * tw * (0.6 + flash)); ctx.globalCompositeOperation = 'source-over'; ctx.fillStyle = `rgba(20,30,60,${a})`; ctx.strokeStyle = `rgba(200,240,255,${a})`; ctx.lineWidth = 2; ctx.fillRect(x - 34, y - 7, 26, 14); ctx.strokeRect(x - 34, y - 7, 26, 14); ctx.fillRect(x + 8, y - 7, 26, 14); ctx.strokeRect(x + 8, y - 7, 26, 14); ctx.fillStyle = `rgba(230,240,250,${a})`; ctx.fillRect(x - 8, y - 6, 16, 12); ctx.globalCompositeOperation = 'lighter'; }
  ctx.restore();
}
// screen-space impact frame: high-contrast inverted manga flash
export function impactFrame(ctx, mode = 0) {
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'difference'; ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H);
  ctx.globalCompositeOperation = 'saturation'; ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  ctx.globalCompositeOperation = 'source-over'; ctx.restore();
}
// heat distortion: horizontally shift strips of the current canvas
let HB = null;
export function heatWarp(ctx, y0, y1, amp, t) {
  if (amp <= 0.2) return; if (!HB) { HB = document.createElement('canvas'); HB.width = W; HB.height = H; }
  const h = HB.getContext('2d'); h.setTransform(1, 0, 0, 1, 0, 0); h.clearRect(0, 0, W, H); h.drawImage(ctx.canvas, 0, 0);
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); const sh = 6; y0 = Math.max(0, y0 | 0); y1 = Math.min(H, y1 | 0);
  for (let y = y0; y < y1; y += sh) { const k = Math.sin((y - y0) / (y1 - y0) * Math.PI); const dx = (Math.sin(y * 0.045 + t * 9) + 0.5 * Math.sin(y * 0.11 - t * 13)) * amp * k; ctx.drawImage(HB, 0, y, W, sh, dx, y, W, sh); }
  ctx.restore();
}
// floating embers (screen space)
export function embers(ctx, t, n, rgb = '255,170,60', a = 1, seed = 1, rise = 1) {
  if (a <= 0) return; ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (let i = 0; i < n; i++) { const sp = 0.08 + hash(i + seed) * 0.15, ph = (t * sp * rise + hash(i * 3 + seed)) % 1, x = hash(i * 7 + seed) * W + Math.sin(t * (1 + hash(i)) + i) * 40, y = H * (1.05 - ph * 1.1), r = 2 + hash(i + 11) * 4;
    ctx.fillStyle = `rgba(${rgb},${a * Math.sin(ph * Math.PI) * 0.9})`; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill(); }
  ctx.restore();
}
// big title card text
export function slam(ctx, txt, x, y, age, size, fill, glowc, dur = 99, rot = 0) {
  if (age < 0 || age > dur) return; const u = clamp(age / 0.22, 0, 1), out = 1 - sstep(dur - 0.3, dur, age); const s = lerp(2.6, 1, EASE.oo(u)) * (1 + age * 0.02);
  ctx.save(); ctx.globalAlpha = u * out; ctx.translate(x + (age < 0.3 ? (hash(Math.floor(age * 60)) - 0.5) * 18 : 0), y); ctx.rotate(rot); ctx.scale(s, s); ctx.font = `${size}px MB`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; { const mw = ctx.measureText(txt).width; if (mw > 980) ctx.scale(980 / mw, 980 / mw); }
  ctx.shadowColor = glowc; ctx.shadowBlur = 50; ctx.lineWidth = size * 0.1; ctx.strokeStyle = '#000'; ctx.strokeText(txt, 0, 0); ctx.shadowBlur = 0; ctx.fillStyle = fill; ctx.fillText(txt, 0, 0); ctx.restore();
}
