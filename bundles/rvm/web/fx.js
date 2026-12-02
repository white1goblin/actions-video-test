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
  if (age < 0 || age > 0.5) return; const u = clamp(age / 0.5, 0, 1);
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  glow(ctx, x, y, 220 * s * (0.6 + u), rgb, (1 - u) * 0.9);
  // star spikes
  const R = rng(seed); ctx.fillStyle = `rgba(255,255,255,${1 - u})`;
  for (let i = 0; i < 12; i++) { const a = i / 12 * TAU + R() * 0.3, L = (80 + R() * 170) * s * (0.5 + EASE.o(u)), w = (8 + R() * 10) * s * (1 - u);
    ctx.beginPath(); ctx.moveTo(x + Math.cos(a + 1.57) * w, y + Math.sin(a + 1.57) * w); ctx.lineTo(x + Math.cos(a) * L, y + Math.sin(a) * L); ctx.lineTo(x - Math.cos(a + 1.57) * w, y - Math.sin(a + 1.57) * w); ctx.fill(); }
  ctx.strokeStyle = `rgba(${rgb},${1 - u})`; ctx.lineWidth = 10 * s * (1 - u); ctx.beginPath(); ctx.arc(x, y, (30 + 260 * EASE.o(u)) * s, 0, TAU); ctx.stroke();
  ctx.restore();
  // ink burst in front for anime feel (first frames)
  if (u < 0.2) { ctx.fillStyle = `rgba(255,255,255,${1 - u * 5})`; ctx.beginPath(); ctx.arc(x, y, 60 * s, 0, TAU); ctx.fill(); }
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
  if (jp) { ctx.font = `900 ${size}px JP`; ctx.shadowColor = glowc; ctx.shadowBlur = 40; ctx.lineWidth = 14; ctx.strokeStyle = 'rgba(0,0,10,.95)'; ctx.strokeText(jp, 0, 0); ctx.fillStyle = col; ctx.fillText(jp, 0, 0); ctx.shadowBlur = 0; }
  if (en) { ctx.font = `${Math.round(size * 0.42)}px MB`; ctx.lineWidth = Math.max(8, size * 0.05); ctx.strokeStyle = 'rgba(0,0,10,.9)'; const yy = jp ? size * 0.82 : 0; ctx.strokeText(en, 0, yy); ctx.fillStyle = '#fff'; ctx.fillText(en, 0, yy); }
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
