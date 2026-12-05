import { W, H, TAU, clamp, lerp, hash, rng, rg, lg, glow, INK, EASE, noise1, sstep } from './core.js';

export function smoke(ctx, x, y, age, s = 1, seed = 1, col = '230,235,245') {
  if (age < 0 || age > 1.1) return; const u = clamp(age / 1.0, 0, 1);
  for (let i = 0; i < 14; i++) { const a = hash(seed * 13 + i) * TAU, d = (20 + hash(seed + i * 7) * 90) * EASE.o(u) * s, r = (30 + hash(seed * 3 + i) * 40) * s * (0.6 + EASE.o(u) * 0.8);
    const px = x + Math.cos(a) * d, py = y + Math.sin(a) * d * 0.8 - u * 30 * s; const al = (1 - u) * 0.95;
    ctx.fillStyle = rg(ctx, px - r * 0.3, py - r * 0.3, r * 0.1, r, [[0, `rgba(255,255,255,${al})`], [0.6, `rgba(${col},${al * 0.9})`], [1, `rgba(150,155,175,0)`]]); ctx.beginPath(); ctx.arc(px, py, r, 0, TAU); ctx.fill(); }
  if (u < 0.3) { ctx.strokeStyle = `rgba(255,255,255,${1 - u / 0.3})`; ctx.lineWidth = 6 * s; ctx.beginPath(); ctx.arc(x, y, 40 * s + u * 300 * s, 0, TAU); ctx.stroke(); }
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
  const pts = [J.H, J.Sh, J.Hd, J.hF, J.hB, J.fF, J.fB, J.kF, J.kB, J.eF, J.eB, J.Sp];
  for (const p of pts) glow(ctx, p[0], p[1], 130 * scale, rgb, 0.16 * a);
  // soft rising heat plume above the body (breathes)
  const fl = 0.85 + 0.15 * Math.sin(t * 9);
  for (let k = 0; k < 4; k++) { const y = J.Sh[1] - 80 * k * scale - ((t * 140) % 80) * scale; glow(ctx, J.Sh[0] + Math.sin(t * 3 + k) * 20, y, (220 - k * 30) * scale, rgb, 0.12 * a * fl * (1 - k * 0.2)); }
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
// rock chunks levitating / flung. mode 'lift': rise and hover; 'fling': ballistic
// ground shockwave: flattened ring + dome
// big energy beam from (x0,y0) to (x1,y1)
// fiery golden football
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
let IFB = null;
export function impactFrame(ctx, mode = 'inv') {
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0);
  if (mode === 'bw' || mode === 'bwi') { const cv = ctx.canvas; if (!IFB || IFB.width !== cv.width) { IFB = document.createElement('canvas'); IFB.width = cv.width; IFB.height = cv.height; }
    const b = IFB.getContext('2d'); b.globalCompositeOperation = 'copy'; b.filter = 'grayscale(1) brightness(1.6) contrast(6)'; b.drawImage(cv, 0, 0); b.filter = 'none'; ctx.drawImage(IFB, 0, 0, W, H);
    if (mode === 'bwi') { ctx.globalCompositeOperation = 'difference'; ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H); } ctx.restore(); return; }
  ctx.globalCompositeOperation = 'difference'; ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H);
  ctx.globalCompositeOperation = 'saturation'; ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  if (mode === 'cyan') { ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = 'rgb(90,230,255)'; ctx.fillRect(0, 0, W, H); ctx.globalCompositeOperation = 'screen'; ctx.fillStyle = 'rgba(0,40,90,1)'; ctx.fillRect(0, 0, W, H); }
  ctx.globalCompositeOperation = 'source-over'; ctx.restore();
}
// heat distortion: horizontally shift strips of the current canvas
let HB = null;
export function heatWarp(ctx, y0, y1, amp, t) { if (window.NOHW) return;
  if (amp <= 0.2) return; const cw = ctx.canvas.width, ch = ctx.canvas.height, k = cw / W; if (!HB || HB.width !== cw) { HB = document.createElement('canvas'); HB.width = cw; HB.height = ch; }
  const h = HB.getContext('2d'); h.setTransform(1, 0, 0, 1, 0, 0); h.clearRect(0, 0, cw, ch); h.drawImage(ctx.canvas, 0, 0);
  ctx.save(); ctx.setTransform(1 / k, 0, 0, 1 / k, 0, 0); const sh = 6 * k; y0 = Math.max(0, y0 | 0) * k; y1 = Math.min(H, y1 | 0) * k;
  for (let y = y0; y < y1; y += sh) { const kk = Math.sin((y - y0) / (y1 - y0) * Math.PI); const yl = y / k; const dx = (Math.sin(yl * 0.045 + t * 9) + 0.5 * Math.sin(yl * 0.11 - t * 13)) * amp * kk * k; ctx.drawImage(HB, 0, y, cw, sh, dx, y, cw, sh); }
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
  if (age < 0 || age > dur) return; const u = clamp(age / 0.22, 0, 1), out = 1 - sstep(dur - 0.3, dur, age); const s = lerp(2.6, 1, EASE.oo(u)) * (1 + Math.min(age, 3) * 0.01);
  ctx.save(); ctx.globalAlpha = u * out; ctx.translate(x + (age < 0.3 ? (hash(Math.floor(age * 60)) - 0.5) * 18 : 0), y); ctx.rotate(rot); ctx.scale(s, s); ctx.font = `${size}px MB`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; { const mw = ctx.measureText(txt).width + size * 0.2; if (mw > 760) ctx.scale(760 / mw, 760 / mw); }
  ctx.shadowColor = glowc; ctx.shadowBlur = 50; ctx.lineWidth = size * 0.1; ctx.strokeStyle = '#000'; ctx.strokeText(txt, 0, 0); ctx.shadowBlur = 0; ctx.fillStyle = fill; ctx.fillText(txt, 0, 0); ctx.restore();
}

// ================= v2 FX =================
// sparks with air drag + ground bounce (ground y=gy in same space)
export function sparks(ctx, x, y, age, n = 30, seed = 1, rgb = '255,220,160', spd = 900, g = 900, s = 1, gy = 0) {
  if (age < 0 || age > 1.4) return; ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineCap = 'round'; const k = 3.2;
  const pos = (a, v, t) => { const e = (1 - Math.exp(-k * t)) / k; let px = x + Math.cos(a) * v * e, py = y + Math.sin(a) * v * e + g * (t / k - e / k); if (py > gy) { py = gy - (py - gy) * 0.35; } return [px, py]; };
  for (let i = 0; i < n; i++) { const a = hash(seed * 11 + i) * TAU, v = spd * (0.3 + hash(seed + i * 3) * 0.9) * s, life = 0.35 + hash(i + seed * 5) * 0.8; if (age > life) continue;
    const p0 = pos(a, v, age), p1 = pos(a, v, Math.max(0, age - 0.045)), al = Math.pow(1 - age / life, 0.7), w = (1.2 + hash(i) * 2) * s;
    ctx.strokeStyle = `rgba(${rgb},${al * 0.45})`; ctx.lineWidth = w * 2.2; ctx.beginPath(); ctx.moveTo(p1[0], p1[1]); ctx.lineTo(p0[0], p0[1]); ctx.stroke();
    ctx.strokeStyle = `rgba(255,255,240,${al})`; ctx.lineWidth = w; ctx.stroke(); }
  ctx.restore();
}
// impact dust: directional burst that hits a "soft wall" and billows, then settles
export function dust(ctx, x, y, age, s = 1, seed = 1, rgb = '150,140,160') {
  if (age < 0 || age > 2.2) return; const u = age / 2.2;
  for (let i = 0; i < 22; i++) { const sg = i % 2 ? 1 : -1, sp = 0.4 + hash(seed + i) * 0.8, d = (60 + hash(seed * 7 + i) * 300) * s * (1 - Math.exp(-age * 6 * sp)) ;
    const r = (26 + hash(seed * 3 + i) * 50) * s * (0.45 + Math.pow(u, 0.5) * 1.1), px = x + sg * d, py = y - 14 * s - hash(i + seed) * 90 * s * (1 - Math.exp(-age * 3)) + u * u * 40 * s; const al = Math.pow(1 - u, 1.4) * 0.55;
    ctx.fillStyle = rg(ctx, px, py - r * 0.2, 0, r, [[0, `rgba(${rgb},${al})`], [0.6, `rgba(${rgb},${al * 0.6})`], [1, `rgba(${rgb},0)`]]); ctx.beginPath(); ctx.arc(px, py, r, 0, TAU); ctx.fill(); }
}
export function impact(ctx, x, y, age, s = 1, rgb = '255,255,255', seed = 1) {
  if (age < 0 || age > 0.42) return; const u = clamp(age / 0.42, 0, 1); ctx.save(); ctx.globalCompositeOperation = 'lighter';
  glow(ctx, x, y, 260 * s * (0.6 + u), rgb, (1 - u) * 0.95); const R = rng(seed);
  for (let i = 0; i < 14; i++) { const a = i / 14 * TAU + R() * 0.35, L = (80 + R() * 170) * s * (0.4 + EASE.o(u)), w = (7 + R() * 12) * s * (1 - u);
    ctx.fillStyle = `rgba(255,255,255,${1 - u})`; ctx.beginPath(); ctx.moveTo(x + Math.cos(a + 1.57) * w, y + Math.sin(a + 1.57) * w); ctx.lineTo(x + Math.cos(a) * L, y + Math.sin(a) * L); ctx.lineTo(x - Math.cos(a + 1.57) * w, y - Math.sin(a + 1.57) * w); ctx.fill(); }
  ctx.strokeStyle = `rgba(${rgb},${1 - u})`; ctx.lineWidth = 12 * s * (1 - u); ctx.beginPath(); ctx.arc(x, y, (30 + 190 * EASE.o(u)) * s, 0, TAU); ctx.stroke(); ctx.restore();
  if (u < 0.12) { ctx.fillStyle = `rgba(255,255,255,${1 - u / 0.12})`; ctx.beginPath(); ctx.arc(x, y, 46 * s, 0, TAU); ctx.fill(); }
}
export function shockwave(ctx, x, y, age, s = 1, rgb = '255,220,160', dur = 0.9) {
  if (age < 0 || age > dur) return; const u = age / dur, e = EASE.oo(u); ctx.save(); ctx.globalCompositeOperation = 'lighter';
  ctx.strokeStyle = `rgba(${rgb},${(1 - u) * 0.9})`; ctx.lineWidth = 30 * s * (1 - u) + 2; ctx.beginPath(); ctx.ellipse(x, y + 20, 1500 * s * e + 20, 200 * s * e + 6, 0, 0, TAU); ctx.stroke();
  ctx.lineWidth = 9 * s * (1 - u); ctx.strokeStyle = `rgba(255,255,255,${(1 - u) * 0.8})`; ctx.beginPath(); ctx.ellipse(x, y + 20, 1300 * s * e, 170 * s * e, 0, 0, TAU); ctx.stroke();
  ctx.fillStyle = rg(ctx, x, y, 0, 900 * s * e + 1, [[0, `rgba(${rgb},0)`], [0.85, `rgba(${rgb},${0.18 * (1 - u)})`], [1, `rgba(${rgb},0)`]]); ctx.beginPath(); ctx.ellipse(x, y - 10, 900 * s * e + 1, 900 * s * e + 1, 0, Math.PI, TAU); ctx.fill();
  ctx.restore();
}
// ---- ground fissures: jagged polygon cracks on the (perspective-flattened) ground plane y>=0 ----
// opts: {n, len, w, rgb, heat(0..1), grow(0..1), seed, flat}
function crackPaths(x, s, seed, n, Lm, flat, wk = 1) {
  const R = rng(seed * 977 + 13), out = [];
  for (let i = 0; i < n; i++) {
    const side = i % 2 ? 1 : -1; let a = (R() * 0.9 + 0.05) * (R() < 0.35 ? -0.4 : 1); // angle in ground plane: 0 = sideways, + = toward camera
    let px = x + side * R() * 18 * s, pz = 4 + R() * 10; const L = (0.45 + R() * 0.75) * Lm * s, segs = 9 + (R() * 4 | 0), pts = [[px, pz]];
    for (let k = 0; k < segs; k++) { a += (R() - 0.5) * 0.9; const st = L / segs * (0.6 + R() * 0.8); px += side * Math.cos(a) * st; pz = Math.max(3, pz + Math.sin(a) * st * flat); pts.push([px, pz]); }
    out.push({ pts, w: (10 + R() * 12) * s * wk, br: R() });
    if (R() < 0.75) { const j = 2 + (R() * (segs - 4) | 0); let [bx, bz] = pts[j]; let ba = a + (R() - 0.5) * 2; const bp = [[bx, bz]]; const bl = L * (0.2 + R() * 0.3);
      for (let k = 0; k < 6; k++) { ba += (R() - 0.5) * 0.8; bx += side * Math.cos(ba) * bl / 6; bz = Math.max(3, bz + Math.abs(Math.sin(ba)) * bl / 6 * flat + 1); bp.push([bx, bz]); } out.push({ pts: bp, w: out[out.length - 1].w * 0.55, br: R(), j }); }
  }
  return out;
}
function crackPoly(pts, w0, grow, seed) { // returns [left[], right[]] widths taper to 0, jagged
  const R = rng(seed); const n = pts.length, m = Math.max(2, Math.ceil((n - 1) * grow) + 1), P = pts.slice(0, m);
  if (m <= n - 1) { const f = (n - 1) * grow - (m - 2); const a = pts[m - 2], b = pts[m - 1]; P[m - 1] = [lerp(a[0], b[0], clamp(f, 0, 1)), lerp(a[1], b[1], clamp(f, 0, 1))]; }
  const L = [], Rt = [];
  for (let i = 0; i < P.length; i++) { const a = P[Math.max(0, i - 1)], b = P[Math.min(P.length - 1, i + 1)]; let dx = b[0] - a[0], dy = b[1] - a[1]; const l = Math.hypot(dx, dy) || 1; dx /= l; dy /= l;
    const u = i / (P.length - 1), w = w0 * Math.pow(1 - u, 0.85) * (0.55 + R() * 0.9) * (i === 0 ? 1.3 : 1); const nx = -dy, ny = dx; // flatten vertical width (perspective)
    L.push([P[i][0] + nx * w * (0.4 + R() * 0.6), P[i][1] + ny * w * 0.8 * (0.4 + R() * 0.6)]); Rt.push([P[i][0] - nx * w * (0.4 + R() * 0.6), P[i][1] - ny * w * 0.8 * (0.4 + R() * 0.6)]); }
  return [L, Rt, P];
}
const path2 = (ctx, A, B) => { ctx.beginPath(); ctx.moveTo(A[0][0], A[0][1]); for (let i = 1; i < A.length; i++) ctx.lineTo(A[i][0], A[i][1]); for (let i = B.length - 1; i >= 0; i--) ctx.lineTo(B[i][0], B[i][1]); ctx.closePath(); };
export function fissures(ctx, x, age, s = 1, seed = 1, rgb = '255,150,40', cool = 3.5, spread = 0.35, n = 9, o = {}) {
  if (age < 0) return; const grow = EASE.oo(clamp(age / spread, 0, 1)), heat = o.heat != null ? o.heat : clamp(1 - (age - spread) / cool, 0.2, 1);
  const cr = crackPaths(x, s, seed, n, o.len || 620, o.flat || 0.42, o.w || 1), fl = 0.88 + 0.12 * Math.sin(age * 21 + seed);
  ctx.save(); ctx.lineJoin = 'miter';
  const polys = cr.map((c, i) => { const g = c.j != null ? clamp((grow - 0.25) / 0.75, 0, 1) : grow; return g > 0.02 ? crackPoly(c.pts, c.w, g, seed * 31 + i) : null; }).filter(Boolean);
  // 1. broken-lip shadow (ground sinks along the crack)
  for (const [A, B] of polys) { path2(ctx, A.map(p => [p[0], p[1] + 5 * s]), B.map(p => [p[0], p[1] + 7 * s])); ctx.fillStyle = 'rgba(0,0,0,.45)'; ctx.fill(); }
  // 2. dark interior
  for (const [A, B] of polys) { path2(ctx, A, B); ctx.fillStyle = '#050508'; ctx.fill(); ctx.strokeStyle = 'rgba(0,0,0,.9)'; ctx.lineWidth = 3 * s; ctx.stroke(); }
  // 3. glowing seam deep inside + bloom
  ctx.globalCompositeOperation = 'lighter';
  { const Rs = rng(seed * 71 + 9);
  for (const [A, B, P] of polys) { const M = A.map((p, i) => [lerp(p[0], B[i][0], 0.4), lerp(p[1], B[i][1], 0.4) + 3 * s]), N = A.map((p, i) => [lerp(p[0], B[i][0], 0.6), lerp(p[1], B[i][1], 0.6) + 3 * s]);
    ctx.strokeStyle = `rgba(${rgb},${0.07 * heat * fl})`; ctx.lineWidth = 26 * s * heat; ctx.lineCap = 'round'; ctx.beginPath(); P.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke();
    // magma visible only in pockets of the gap: segment-wise, brightness falls off along the crack
    for (let i = 0; i < P.length - 1; i++) { const u = i / (P.length - 1), b = (1 - u * 0.75) * (0.35 + Rs() * 0.65); if (Rs() < 0.25 * (1 + u)) continue;
      ctx.beginPath(); ctx.moveTo(M[i][0], M[i][1]); ctx.lineTo(M[i + 1][0], M[i + 1][1]); ctx.lineTo(N[i + 1][0], N[i + 1][1]); ctx.lineTo(N[i][0], N[i][1]); ctx.closePath(); ctx.fillStyle = `rgba(${rgb},${b * heat * fl})`; ctx.fill();
      if (b > 0.6) { ctx.strokeStyle = `rgba(255,250,225,${0.6 * b * heat})`; ctx.lineWidth = 1.2 * s; ctx.beginPath(); ctx.moveTo(P[i][0], P[i][1] + 3 * s); ctx.lineTo(P[i + 1][0], P[i + 1][1] + 3 * s); ctx.stroke(); } } } }
  // 4. lit far lip (light from inside hits the upper edge) + cool rim on near lip
  for (const [A, B] of polys) { const up = A[0][1] < B[0][1] ? A : B, dn = up === A ? B : A;
    ctx.strokeStyle = `rgba(${rgb},${0.3 * heat})`; ctx.lineWidth = 2 * s; ctx.beginPath(); dn.slice(0, Math.ceil(dn.length * 0.5)).forEach((p, i) => i ? ctx.lineTo(p[0], p[1] - 1) : ctx.moveTo(p[0], p[1] - 1)); ctx.stroke();
    ctx.strokeStyle = 'rgba(170,175,210,.22)'; ctx.lineWidth = 2 * s; ctx.beginPath(); up.forEach((p, i) => i ? ctx.lineTo(p[0], p[1] - 3) : ctx.moveTo(p[0], p[1] - 3)); ctx.stroke(); }
  ctx.globalCompositeOperation = 'source-over';
  // 4b. hairline secondary cracks (unlit), make the slab network read as broken ground
  { const Rh = rng(seed * 13 + 2); ctx.strokeStyle = 'rgba(0,0,0,.75)'; ctx.lineCap = 'round';
    for (const [, , P] of polys) for (let i = 1; i < P.length - 1; i++) { if (Rh() < 0.4) continue; let [hx, hz] = P[i]; let a = (Rh() - 0.5) * 3; ctx.lineWidth = (1 + Rh() * 1.6) * s; ctx.beginPath(); ctx.moveTo(hx, hz);
      for (let k = 0; k < 4; k++) { a += (Rh() - 0.5) * 1.2; hx += Math.cos(a) * 26 * s; hz = Math.max(2, hz + Math.sin(a) * 9 * s); ctx.lineTo(hx, hz); } ctx.stroke(); } }
  // 5. chips / gravel along the cracks
  const R = rng(seed * 5 + 1);
  for (const [A, , P] of polys) for (let i = 1; i < P.length; i += 1) { if (R() < 0.45) continue; const p = P[i], sz = (3 + R() * 7) * s, ox = (R() - 0.5) * 40 * s, oz = (R() - 0.3) * 16 * s;
    ctx.fillStyle = R() < 0.5 ? '#3a3c4c' : '#2a2b38'; ctx.strokeStyle = INK; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(p[0] + ox - sz, p[1] + oz); ctx.lineTo(p[0] + ox - sz * 0.2, p[1] + oz - sz * 0.7); ctx.lineTo(p[0] + ox + sz, p[1] + oz - sz * 0.3); ctx.lineTo(p[0] + ox + sz * 0.6, p[1] + oz + sz * 0.4); ctx.closePath(); ctx.fill(); ctx.stroke();
    if (heat > 0.3) { ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = `rgba(${rgb},${0.35 * heat})`; ctx.fillRect(p[0] + ox - sz * 0.6, p[1] + oz + sz * 0.15, sz * 1.2, sz * 0.25); ctx.globalCompositeOperation = 'source-over'; } }
  // 6. ground glow pool
  ctx.save(); ctx.translate(x, 30 * s); ctx.scale(1, 0.22); glow(ctx, 0, 0, 520 * s * grow, rgb, 0.4 * heat * fl); ctx.restore();
  ctx.restore();
}
// crater: sunken bowl with raised broken slabs around the rim
export function crater(ctx, x, age, s = 1, seed = 1, rgb = null, heat = 0) {
  if (age < 0) return; const g = EASE.oo(clamp(age / 0.18, 0, 1)), R = rng(seed * 53 + 3), rw = 190 * s * g, rh = 46 * s * g; if (rw < 2) return;
  ctx.save(); ctx.translate(x, 16 * s);
  ctx.fillStyle = rg(ctx, 0, 6 * s, 0, rw, [[0, 'rgba(0,0,0,.9)'], [0.7, 'rgba(6,6,10,.85)'], [1, 'rgba(0,0,0,0)']]); ctx.beginPath(); ctx.ellipse(0, 4 * s, rw * 1.15, rh * 1.25, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = '#0a0a10'; ctx.beginPath(); ctx.ellipse(0, 0, rw * 0.8, rh * 0.8, 0, 0, TAU); ctx.fill();
  if (heat > 0 && rgb) { ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = rg(ctx, 0, 4, 0, rw * 0.7, [[0, `rgba(${rgb},${0.9 * heat})`], [1, `rgba(${rgb},0)`]]); ctx.beginPath(); ctx.ellipse(0, 4, rw * 0.7, rh * 0.6, 0, 0, TAU); ctx.fill(); ctx.globalCompositeOperation = 'source-over'; }
  // slabs: back half first (behind), front half after
  const slabs = []; for (let i = 0; i < 14; i++) { const a = i / 14 * TAU + R() * 0.3; slabs.push({ a, w: (40 + R() * 50) * s * g, h: (14 + R() * 26) * s * g, tilt: (R() - 0.5) * 0.5, c: R() }); }
  slabs.sort((p, q) => Math.sin(p.a) - Math.sin(q.a));
  for (const sl of slabs) { const cx = Math.cos(sl.a) * rw * 0.92, cy = Math.sin(sl.a) * rh * 0.92, out = Math.cos(sl.a) >= 0 ? 1 : -1;
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(sl.tilt + out * 0.25);
    const top = [[-sl.w / 2, -sl.h * 0.2], [-sl.w * 0.3, -sl.h], [sl.w * 0.35, -sl.h * 0.85], [sl.w / 2, -sl.h * 0.1]], side = [[-sl.w / 2, -sl.h * 0.2], [sl.w / 2, -sl.h * 0.1], [sl.w * 0.45, sl.h * 0.35], [-sl.w * 0.45, sl.h * 0.3]];
    ctx.lineJoin = 'round'; ctx.strokeStyle = INK; ctx.lineWidth = 2.5;
    ctx.beginPath(); side.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath(); ctx.fillStyle = '#15161f'; ctx.fill(); ctx.stroke();
    ctx.beginPath(); top.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath(); ctx.fillStyle = sl.c < 0.5 ? '#3b3e50' : '#33354a'; ctx.fill(); ctx.stroke();
    if (heat > 0 && rgb) { ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = `rgba(${rgb},${0.6 * heat})`; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(side[2][0], side[2][1]); ctx.lineTo(side[3][0], side[3][1]); ctx.stroke(); ctx.globalCompositeOperation = 'source-over'; }
    ctx.restore(); }
  ctx.restore();
}
// rock chunks: 3 debris scales, lit top, dark side, under-glow from power colour. mode 'lift' (levitate) | 'fling' (ballistic, bounce)
function rockShape(ctx, sz, R) { const n = 6 + (R() * 3 | 0), pts = []; for (let i = 0; i < n; i++) { const a = i / n * TAU + R() * 0.4, r = sz * (0.65 + R() * 0.45); pts.push([Math.cos(a) * r, Math.sin(a) * r * 0.82]); } return pts; }
export function rocks(ctx, x, age, s = 1, seed = 1, n = 14, mode = 'fling', rgb = '255,150,40', span = 500, dur = 2.5, light = null) {
  if (age < 0 || age > dur + 1.2) return; const R = rng(seed * 31 + 7);
  for (let i = 0; i < n; i++) { const big = i < n * 0.25, sz = (big ? 26 + R() * 30 : i < n * 0.6 ? 12 + R() * 14 : 4 + R() * 6) * s, ox = (R() - 0.5) * span * s, rot0 = R() * TAU, vr = (R() - 0.5) * (big ? 1.2 : 5), d0 = R() * 0.25, v1 = R(), v2 = R(), sh = rockShape(ctx, sz, R); const tt = age - d0; if (tt < 0) continue;
    let px, py;
    if (mode === 'lift') { const up = EASE.o(clamp(tt / 1.3, 0, 1)) * (90 + v1 * 420) * s; const fall = tt > dur ? (tt - dur) * (tt - dur) * 1600 : 0; px = x + ox + Math.sin(tt * 1.1 + i) * 10 * s; py = -up + Math.sin(tt * 1.7 + i * 1.3) * 12 * s + fall + v2 * 40 * s; if (py > 0) continue; }
    else { const vx = (ox / (span * s)) * (500 + v1 * 900) * s, vy = -(500 + v2 * 1100) * s; px = x + ox * 0.3 + vx * tt; py = vy * tt + 1500 * tt * tt; if (py > 5) { const tb = -vy / 1500; py = -Math.abs(Math.sin((tt - tb) * 9)) * 40 * s * Math.exp(-(tt - tb) * 4); px = x + ox * 0.3 + vx * (tb + (tt - tb) * 0.3); } }
    const lr = mode === 'lift' ? rot0 + vr * tt * 0.3 : rot0 + vr * tt;
    ctx.save(); ctx.translate(px, py); ctx.rotate(lr);
    const P = () => { ctx.beginPath(); sh.forEach((p, k) => k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath(); };
    P(); ctx.fillStyle = '#1a1b25'; ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = sz > 15 ? 3 : 1.6; ctx.lineJoin = 'round'; ctx.stroke();
    ctx.save(); P(); ctx.clip(); ctx.rotate(-lr);
    ctx.fillStyle = 'rgba(120,125,160,.3)'; ctx.beginPath(); ctx.ellipse(-sz * 0.25, -sz * 0.6, sz * 1.1, sz * 0.75, -0.3, 0, TAU); ctx.fill(); // moon-lit top
    if (rgb) { ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = `rgba(${rgb},.32)`; ctx.beginPath(); ctx.ellipse(0, sz * 0.95, sz * 1.2, sz * 0.6, 0, 0, TAU); ctx.fill(); }
    if (light) { ctx.globalCompositeOperation = 'lighter'; const dx = light[0] - px, dy = light[1] - py, l = Math.hypot(dx, dy) || 1; ctx.fillStyle = `rgba(${light[2]},.16)`; ctx.beginPath(); ctx.ellipse(dx / l * sz, dy / l * sz, sz * 0.9, sz * 0.9, 0, 0, TAU); ctx.fill(); }
    ctx.restore();
    if (big) { ctx.strokeStyle = 'rgba(0,0,0,.45)'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(sh[1][0] * 0.3, sh[1][1] * 0.3); ctx.lineTo(sh[3][0] * 0.5, sh[3][1] * 0.5); ctx.stroke(); }
    ctx.restore();
    if (false) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = `rgba(${rgb},.18)`; ctx.lineWidth = sz * 0.5; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(px, py + sz); ctx.lineTo(px, py + sz + 60 * s); ctx.stroke(); ctx.restore(); }
  }
}
// stylised anime flame/energy aura hugging the body (joint-based tongues). kind 'gold' | 'cyan'
export function flameAura(ctx, J, t, a, kind = 'gold', seed = 1, sc = 1) {
  if (window.NOFA) return;
  if (a <= 0) return; const gold = kind === 'gold' || kind === 'sky' || kind === 'cash' || kind === 'money' || kind === 'super';
  const cols = kind === 'money' ? [['0,90,30', 0.5], ['30,200,80', 0.62], ['120,255,140', 0.75], ['230,255,220', 0.9]] : kind === 'super' ? [['200,120,0', 0.5], ['255,200,30', 0.65], ['255,235,120', 0.78], ['255,255,235', 0.9]] : kind === 'red' ? [['140,0,0', 0.55], ['235,30,20', 0.65], ['255,110,60', 0.75], ['255,235,210', 0.9]] : kind === 'cash' ? [['120,80,0', 0.5], ['235,170,20', 0.62], ['255,220,90', 0.75], ['255,255,225', 0.9]] : kind === 'gold' ? [['200,30,0', 0.55], ['255,110,10', 0.65], ['255,190,60', 0.75], ['255,250,210', 0.9]] : kind === 'sky' ? [['30,110,220', 0.5], ['110,190,255', 0.6], ['210,240,255', 0.75], ['255,225,140', 0.9]] : kind === 'meta' ? [['10,30,160', 0.55], ['24,119,242', 0.65], ['110,170,255', 0.75], ['235,242,255', 0.9]] : [['0,60,200', 0.5], ['20,150,255', 0.6], ['90,220,255', 0.75], ['230,255,255', 0.9]];
  const pts = [J.H, J.Sp, J.Sh, J.Hd, J.Hd, J.eF, J.eB, J.kF, J.kB, J.hF, J.hB, J.fF, J.fB, J.Sp, J.Sh];
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineJoin = 'round';
  for (let L = 0; L < 4; L++) { const [rgb, al] = cols[L], k = 1 - L * 0.22;
    for (let i = 0; i < 26; i++) { const p = pts[i % pts.length], ph = (t * (1.3 + hash(i + seed) * 1.1) + hash(i * 3 + seed)) % 1, h = (110 + hash(i + 7) * 190) * k * sc * (0.6 + 0.4 * a), w = (26 + hash(i + 2) * 26) * k * sc;
      const bx = p[0] + (hash(i + 11 + seed) - 0.5) * 70 * sc, by = p[1] + (hash(i + 13) - 0.5) * 50 * sc + 20 * sc, sway = Math.sin(t * 7 + i * 1.7) * 18 * sc, tipx = bx + sway * 1.6, tipy = by - h * (0.55 + ph * 0.45);
      const al2 = al * a * Math.sin((0.15 + ph * 0.85) * Math.PI) * (gold ? 0.55 : 0.5);
      ctx.fillStyle = lg(ctx, bx, by + w, tipx, tipy, [[0, `rgba(${rgb},${al2})`], [0.6, `rgba(${rgb},${al2 * 0.7})`], [1, `rgba(${rgb},0)`]]);
      ctx.beginPath(); ctx.moveTo(bx - w, by + w * 0.4); ctx.bezierCurveTo(bx - w * 1.1, by - h * 0.3, tipx - w * 0.5 + sway, tipy + h * 0.25, tipx, tipy); ctx.bezierCurveTo(tipx + w * 0.3 - sway * 0.5, tipy + h * 0.35, bx + w * 1.1, by - h * 0.2, bx + w, by + w * 0.4); ctx.closePath(); ctx.fill(); } }
  if (!gold) { for (let i = 0; i < 2; i++) { const p = pts[(i * 4 + Math.floor(t * 12)) % pts.length], an = hash(i + Math.floor(t * 18)) * TAU, L = (60 + hash(i * 7 + Math.floor(t * 18)) * 90) * sc; ctx.globalAlpha = a; bolt(ctx, p[0], p[1], p[0] + Math.cos(an) * L, p[1] + Math.sin(an) * L, i * 13 + Math.floor(t * 30), 2.2 * sc, '80,210,255', '235,255,255', 0.45); } ctx.globalAlpha = 1; }
  ctx.restore();
}
// falling ash / burning cinders (screen space)
export function ash(ctx, t, a, cam, n = 70, seed = 5) {
  if (a <= 0) return; ctx.save();
  for (let i = 0; i < n; i++) { const sp = 0.05 + hash(i + seed) * 0.08, ph = (t * sp + hash(i * 3 + seed)) % 1, x = ((hash(i * 7 + seed) * W * 1.3 + Math.sin(t * 0.8 + i) * 50 - (cam ? cam.x * 0.15 : 0)) % (W * 1.3) + W * 1.3) % (W * 1.3) - W * 0.15, y = -40 + ph * (H + 80), r = 1.5 + hash(i + 3) * 3.5, hot = hash(i + 9) < 0.35;
    ctx.save(); ctx.translate(x, y); ctx.rotate(t * (1 + hash(i)) + i); if (hot) { ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = `rgba(255,${140 + hash(i) * 80 | 0},60,${a * 0.8})`; } else ctx.fillStyle = `rgba(120,115,125,${a * 0.55})`; ctx.fillRect(-r, -r * 0.5, r * 2, r); ctx.restore(); }
  ctx.restore();
}
// low rolling smoke/dust bank on the ground (world space), list: [[t0, x, s], ...]
export function groundSmoke(ctx, t, list, cam, rgb = '70,64,80') {
  for (const [t0, x, s] of list) { const age = t - t0; if (age < 0 || age > 6) continue; const u = age / 6, a = Math.min(1, age / 0.3) * (1 - u) * 0.5;
    for (let i = 0; i < 12; i++) { const sg = hash(i + t0) < 0.5 ? -1 : 1, d = (80 + hash(i * 3 + t0) * 500) * s * (0.3 + EASE.o(Math.min(1, age / 2)) * 0.9), r = (70 + hash(i * 5 + t0) * 90) * s * (0.7 + u), px = x + sg * d + Math.sin(t * 0.5 + i) * 20, py = -r * 0.25 + 10;
      ctx.fillStyle = rg(ctx, px, py, 0, r, [[0, `rgba(${rgb},${a})`], [1, `rgba(${rgb},0)`]]); ctx.save(); ctx.translate(px, py); ctx.scale(1.6, 0.6); ctx.beginPath(); ctx.arc(0, 0, r, 0, TAU); ctx.restore(); ctx.fill(); } }
}
// rising smoke column (world space) from x between t0..t1
export function smokeCol(ctx, x, t, t0, t1, s = 1, d = 1) {
  if (t < t0 || t > t1 + 1.5) return; const a = clamp((t - t0) / 0.4, 0, 1) * clamp((t1 + 1.5 - t) / 1.5, 0, 1) * d;
  for (let i = 0; i < 16; i++) { const ph = (t * (0.18 + hash(i) * 0.1) + hash(i + 3)) % 1, r = (60 + ph * 220) * s, px = x + Math.sin(ph * 4 + i) * 40 * s + ph * 120 * s, py = -20 - ph * 1100 * s;
    ctx.fillStyle = rg(ctx, px, py, 0, r, [[0, `rgba(30,26,34,${0.45 * a * (1 - ph)})`], [1, 'rgba(30,26,34,0)']]); ctx.beginPath(); ctx.arc(px, py, r, 0, TAU); ctx.fill(); }
}

// clean plasma orb: hot white core, cyan shell, two tight orbit rings, short crackle arcs hugging the shell
export function plasmaOrb(ctx, x, y, r, t, a = 1) {
  if (r <= 0 || a <= 0) return; ctx.save(); ctx.globalAlpha = a; ctx.globalCompositeOperation = 'lighter';
  glow(ctx, x, y, r * 3.6, '30,150,255', 0.35); glow(ctx, x, y, r * 2, '120,220,255', 0.4);
  ctx.fillStyle = rg(ctx, x, y, 0, r, [[0, '#ffffff'], [0.5, 'rgba(210,248,255,1)'], [0.82, 'rgba(70,200,255,.85)'], [1, 'rgba(40,150,255,0)']]); ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  ctx.lineCap = 'round';
  for (let k = 0; k < 2; k++) { const ang = 0.5 + k * 1.3 + t * (k ? -2 : 2.6); ctx.strokeStyle = 'rgba(160,235,255,.75)'; ctx.lineWidth = 2.2; ctx.beginPath(); ctx.ellipse(x, y, r * 1.55, r * 0.42, ang, 0, TAU); ctx.stroke();
    const q = t * 7 + k * 3; ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(x + Math.cos(ang) * Math.cos(q) * r * 1.55 - Math.sin(ang) * Math.sin(q) * r * 0.42, y + Math.sin(ang) * Math.cos(q) * r * 1.55 + Math.cos(ang) * Math.sin(q) * r * 0.42, 3.2, 0, TAU); ctx.fill(); }
  const R = rng(Math.floor(t * 24) + 7);
  for (let i = 0; i < 3; i++) { let an = R() * TAU; const span = 0.4 + R() * 0.6, rr = r * (1.02 + R() * 0.2); ctx.strokeStyle = 'rgba(200,245,255,.9)'; ctx.lineWidth = 1.6; ctx.beginPath();
    for (let k = 0; k <= 6; k++) { const aa = an + span * k / 6, r2 = rr + (R() - 0.5) * r * 0.25; k ? ctx.lineTo(x + Math.cos(aa) * r2, y + Math.sin(aa) * r2) : ctx.moveTo(x + Math.cos(aa) * r2, y + Math.sin(aa) * r2); } ctx.stroke(); }
  ctx.restore();
}

// ================= v2 FINISHED FX (Dec 2026) =================
// punch-in title, no box: thick ink outline + offset drop shadow + coloured glow; punches in big, settles, slides out
export function shout(ctx, jp, en, x, y, age, dur, col = '#ffffff', glowc = 'rgba(90,200,255,1)', size = 120) {
  if (age < 0 || age > dur) return; const txt = en || jp; const u = clamp(age / 0.16, 0, 1), out = sstep(dur - 0.22, dur, age);
  ctx.save(); ctx.font = `${size}px MB`; const mw = ctx.measureText(txt).width; const fit = Math.min(1, 860 / (mw + size * 0.4));
  const s0 = Math.max(1.06, Math.min(1.9, 1050 / ((mw + size * 0.4) * fit))); // slam-in never wider than the frame
  const sc = lerp(s0, 1, EASE.oo(u)) * (1 + Math.min(age, 2) * 0.025); ctx.globalAlpha = (u > 0 ? 1 : 0) * (1 - out);
  ctx.translate(x + (age < 0.22 ? (hash(Math.floor(age * 60)) - 0.5) * 18 : 0) - out * 60, y); ctx.rotate(-0.045);
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.scale(sc * fit, sc * fit);
  const gc = glowc.replace(/rgba?\(([^)]*)\)/, (m, a) => a.split(',').slice(0, 3).join(','));
  ctx.lineJoin = 'round';
  // drop shadow (offset, solid ink)
  ctx.fillStyle = 'rgba(0,0,6,.85)'; ctx.strokeStyle = 'rgba(0,0,6,.85)'; ctx.lineWidth = size * 0.2; ctx.strokeText(txt, size * 0.06, size * 0.09); ctx.fillText(txt, size * 0.06, size * 0.09);
  // coloured glow halo
  ctx.shadowColor = `rgba(${gc},1)`; ctx.shadowBlur = size * 0.45; ctx.strokeStyle = `rgba(${gc},.9)`; ctx.lineWidth = size * 0.2; ctx.strokeText(txt, 0, 0); ctx.shadowBlur = 0;
  // thick ink outline + gradient fill
  ctx.strokeStyle = '#05050c'; ctx.lineWidth = size * 0.13; ctx.strokeText(txt, 0, 0);
  ctx.fillStyle = lg(ctx, 0, -size * 0.45, 0, size * 0.45, [[0, '#ffffff'], [0.55, col], [1, `rgba(${gc},1)`]]); ctx.fillText(txt, 0, 0);
  if (age < 0.25) { ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha *= (1 - age / 0.25) * 0.8; ctx.fillStyle = '#fff'; ctx.fillText(txt, 0, 0); }
  ctx.restore();
}
// beam: layered glow, wobbling white core, inner streaks, swirling rings along length
export function beam(ctx, x0, y0, x1, y1, w, t, rgb = '90,220,255', a = 1) {
  if (a <= 0 || w <= 0) return; const dx = x1 - x0, dy = y1 - y0, L = Math.hypot(dx, dy), an = Math.atan2(dy, dx);
  ctx.save(); ctx.translate(x0, y0); ctx.rotate(an); ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = a;
  for (const [k, al] of [[3.2, 0.14], [2.0, 0.26], [1.25, 0.5]]) { ctx.fillStyle = lg(ctx, 0, -w * k, 0, w * k, [[0, `rgba(${rgb},0)`], [0.5, `rgba(${rgb},${al})`], [1, `rgba(${rgb},0)`]]); ctx.fillRect(0, -w * k, L, 2 * w * k); }
  ctx.beginPath(); const n = 48; for (let i = 0; i <= n; i++) { const xx = L * i / n, ww = w * 0.62 * (1 + 0.12 * Math.sin(i * 1.7 - t * 40) + 0.08 * Math.sin(i * 0.6 + t * 23)); i ? ctx.lineTo(xx, -ww) : ctx.moveTo(xx, -ww); }
  for (let i = n; i >= 0; i--) { const xx = L * i / n, ww = w * 0.62 * (1 + 0.12 * Math.sin(i * 1.3 + t * 37) + 0.08 * Math.sin(i * 0.8 - t * 19)); ctx.lineTo(xx, ww); } ctx.closePath();
  ctx.fillStyle = lg(ctx, 0, -w * 0.62, 0, w * 0.62, [[0, `rgba(${rgb},.8)`], [0.3, 'rgba(235,252,255,.95)'], [0.5, 'rgba(255,255,255,1)'], [0.7, 'rgba(235,252,255,.95)'], [1, `rgba(${rgb},.8)`]]); ctx.fill();
  for (let i = 0; i < 22; i++) { const ph = (t * (3 + hash(i) * 3) + hash(i + 2)) % 1, yy = (hash(i + 5) - 0.5) * w * 1.4; ctx.strokeStyle = `rgba(255,255,255,${0.55 * Math.sin(ph * Math.PI)})`; ctx.lineWidth = 2 + hash(i + 3) * 4; ctx.beginPath(); ctx.moveTo(ph * L, yy); ctx.lineTo(ph * L + 120 + hash(i) * 220, yy); ctx.stroke(); }
  ctx.strokeStyle = `rgba(${rgb},.6)`; ctx.lineWidth = 3; for (let i = 0; i < 8; i++) { const xx = ((i / 8 + t * 2.2) % 1) * L; ctx.beginPath(); ctx.ellipse(xx, 0, w * 0.25, w * 1.05, 0, 0, TAU); ctx.stroke(); }
  glow(ctx, 0, 0, w * 2.6, rgb, 0.8); glow(ctx, L, 0, w * 3.2, rgb, 0.8); ctx.restore();
}
export function fireBall(ctx, x, y, r, t, vx = -1, vy = 0, a = 1, spin = 14, rgb = '255,170,40') {
  if (r <= 1 || a <= 0) return; const sp = Math.hypot(vx, vy) || 1, dx = -vx / sp, dy = -vy / sp;
  ctx.save(); ctx.globalAlpha = a; ctx.globalCompositeOperation = 'lighter'; glow(ctx, x, y, r * 4, rgb, 0.85);
  for (let i = 0; i < 26; i++) { const ph = (t * (2.6 + hash(i) * 2) + hash(i + 1)) % 1, len = r * (1.5 + hash(i + 2) * 3.2) * (0.4 + ph), off = (hash(i + 3) - 0.5) * r * 1.5;
    const bx = x + dx * len - dy * off * (1 - ph), by = y + dy * len + dx * off * (1 - ph) - ph * r * 0.6, rr = r * (0.95 - ph * 0.7);
    ctx.fillStyle = rg(ctx, bx, by, 0, rr, [[0, `rgba(255,${200 + hash(i) * 55 | 0},120,${0.55 * (1 - ph)})`], [1, 'rgba(255,60,0,0)']]); ctx.beginPath(); ctx.arc(bx, by, rr, 0, TAU); ctx.fill(); }
  ctx.restore(); football(ctx, x, y, r, t, a, spin);
  ctx.save(); ctx.globalAlpha = a * 0.6; ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = rg(ctx, x, y, 0, r * 1.2, [[0, 'rgba(255,220,120,.5)'], [0.8, 'rgba(255,150,30,.6)'], [1, 'rgba(255,120,0,0)']]); ctx.beginPath(); ctx.arc(x, y, r * 1.2, 0, TAU); ctx.fill(); ctx.restore();
}
// ball catching fire: flames licking upward around a (normal) ball, ig = 0..1
export function flameBall(ctx, x, y, r, t, vx = 0, vy = -1, ig = 1) {
  if (ig <= 0) return; ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, x, y, r * 3.2 * ig, '255,140,30', 0.7 * ig);
  for (let i = 0; i < 16; i++) { const ph = (t * (2.2 + hash(i) * 1.6) + hash(i + 4)) % 1, a0 = hash(i + 7) * TAU, bx = x + Math.cos(a0) * r * 0.8, by = y + Math.sin(a0) * r * 0.6, h = r * (1.4 + hash(i + 2) * 1.8) * ig, tipx = bx + Math.sin(t * 9 + i) * r * 0.3, tipy = by - h * (0.4 + ph * 0.6);
    const al = Math.sin(ph * Math.PI) * 0.6 * ig; ctx.fillStyle = lg(ctx, bx, by, tipx, tipy, [[0, `rgba(255,${160 + hash(i) * 80 | 0},40,${al})`], [1, 'rgba(255,60,0,0)']]);
    ctx.beginPath(); ctx.moveTo(bx - r * 0.35, by); ctx.quadraticCurveTo(bx - r * 0.3, by - h * 0.5, tipx, tipy); ctx.quadraticCurveTo(bx + r * 0.3, by - h * 0.5, bx + r * 0.35, by); ctx.closePath(); ctx.fill(); }
  ctx.restore();
}
// burning fist (world space)
export function fireFist(ctx, p, t, s = 1) {
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, p[0], p[1], 120 * s, '255,140,30', 0.7); glow(ctx, p[0], p[1], 40 * s, '255,250,220', 0.8);
  for (let i = 0; i < 14; i++) { const ph = (t * (3 + hash(i) * 2) + hash(i + 3)) % 1, bx = p[0] + (hash(i + 1) - 0.5) * 40 * s, by = p[1] + (hash(i + 2) - 0.5) * 30 * s, h = (50 + hash(i + 5) * 70) * s, tx = bx - 10 * s + Math.sin(t * 11 + i) * 12 * s, ty = by - h * (0.4 + 0.6 * ph);
    const al = Math.sin(ph * Math.PI) * 0.7; ctx.fillStyle = lg(ctx, bx, by, tx, ty, [[0, `rgba(255,${170 + hash(i) * 70 | 0},60,${al})`], [1, 'rgba(255,40,0,0)']]); ctx.beginPath(); ctx.moveTo(bx - 12 * s, by); ctx.quadraticCurveTo(bx - 10 * s, by - h * 0.5, tx, ty); ctx.quadraticCurveTo(bx + 10 * s, by - h * 0.5, bx + 12 * s, by); ctx.closePath(); ctx.fill(); }
  ctx.restore();
}
// downward jet flame (robot feet)
export function jet(ctx, x, y, t, a = 1) {
  if (a <= 0) return; ctx.save(); ctx.globalCompositeOperation = 'lighter'; const fl = 1 + 0.2 * Math.sin(t * 70);
  for (const [L, w, c] of [[300, 40, '60,160,255'], [210, 26, '140,230,255'], [120, 12, '255,255,255']]) { const l = L * fl * a; ctx.fillStyle = lg(ctx, x, y, x, y + l, [[0, `rgba(${c},.95)`], [1, `rgba(${c},0)`]]); ctx.beginPath(); ctx.moveTo(x - w, y); ctx.quadraticCurveTo(x - w * 0.6, y + l * 0.5, x, y + l); ctx.quadraticCurveTo(x + w * 0.6, y + l * 0.5, x + w, y); ctx.closePath(); ctx.fill(); }
  glow(ctx, x, y + 40, 160 * a, '80,200,255', 0.7); ctx.restore();
}
// charge suction: streaks + small debris pulled into (x,y)
export function suck(ctx, x, y, t, a = 1, rgb = '80,220,255') {
  if (a <= 0) return; ctx.save(); ctx.lineCap = 'round';
  for (let i = 0; i < 46; i++) { const an = hash(i * 3.1) * TAU, sp = 1.1 + hash(i) * 1.4, ph = (t * sp + hash(i + 9)) % 1, d0 = 160 + hash(i + 2) * 560, d = d0 * (1 - EASE.i(ph)), px = x + Math.cos(an) * d, py = y + Math.sin(an) * d * 0.8;
    if (i % 3 === 0) { const sz = 3 + hash(i + 5) * 9; ctx.globalCompositeOperation = 'source-over'; ctx.fillStyle = `rgba(30,32,44,${a})`; ctx.strokeStyle = `rgba(${rgb},${0.6 * a})`; ctx.lineWidth = 1.5; ctx.save(); ctx.translate(px, py); ctx.rotate(t * 8 + i); ctx.beginPath(); ctx.moveTo(-sz, -sz * 0.5); ctx.lineTo(sz * 0.4, -sz); ctx.lineTo(sz, sz * 0.4); ctx.lineTo(-sz * 0.3, sz); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.restore(); }
    else { ctx.globalCompositeOperation = 'lighter'; const L = 30 + 90 * EASE.i(ph); ctx.strokeStyle = `rgba(${rgb},${0.75 * a * Math.sin(ph * Math.PI)})`; ctx.lineWidth = 2 + hash(i + 1) * 2.5; ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(px + Math.cos(an) * L, py + Math.sin(an) * L * 0.8); ctx.stroke(); } }
  ctx.globalCompositeOperation = 'lighter'; for (let k = 0; k < 3; k++) { const ph = (t * 2.4 + k / 3) % 1; ctx.strokeStyle = `rgba(${rgb},${0.5 * a * ph})`; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(x, y, 260 * (1 - ph) + 20, 0, TAU); ctx.stroke(); }
  ctx.restore();
}
// big explosion: flash core -> fireball lobes -> dark smoke cap, shock ring, flying sparks (age in s, dur s)
export function bigBoom(ctx, x, y, age, s = 1, rgb = '255,170,80', seed = 1, dur = 1.4) {
  if (age < 0 || age > dur + 1.2) return; const u = clamp(age / dur, 0, 1), R = rng(seed * 17 + 3);
  // smoke (darker, rises, lingers)
  for (let i = 0; i < 16; i++) { const a = R() * TAU, d = (40 + R() * 200) * s * EASE.o(clamp(age / 0.8, 0, 1)), r = (70 + R() * 110) * s * (0.5 + EASE.o(u) * 0.9), px = x + Math.cos(a) * d * 1.2, py = y + Math.sin(a) * d * 0.7 - age * 90 * s * (0.5 + R());
    const al = clamp(age / 0.25, 0, 1) * clamp((dur + 1.2 - age) / 1.0, 0, 1) * 0.32; ctx.fillStyle = rg(ctx, px, py, 0, r, [[0, `rgba(36,30,38,${al})`], [0.7, `rgba(28,24,32,${al * 0.6})`], [1, 'rgba(20,18,26,0)']]); ctx.beginPath(); ctx.arc(px, py, r, 0, TAU); ctx.fill(); }
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  const fa = Math.pow(1 - u, 1.5); glow(ctx, x, y, 520 * s * (0.5 + u), rgb, 0.9 * fa);
  for (let i = 0; i < 14; i++) { const a = R() * TAU, d = (30 + R() * 170) * s * EASE.oo(clamp(age / 0.35, 0, 1)), r = (60 + R() * 90) * s * (0.6 + u * 0.6), px = x + Math.cos(a) * d, py = y + Math.sin(a) * d * 0.8 - age * 60 * s;
    const hot = clamp(1 - age / (dur * 0.6), 0, 1); ctx.fillStyle = rg(ctx, px, py, 0, r, [[0, `rgba(255,${200 + 55 * hot | 0},${120 + 120 * hot | 0},${0.85 * fa})`], [0.5, `rgba(${rgb},${0.55 * fa})`], [1, `rgba(${rgb},0)`]]); ctx.beginPath(); ctx.arc(px, py, r, 0, TAU); ctx.fill(); }
  if (age < 0.12) { ctx.fillStyle = `rgba(255,255,255,${1 - age / 0.12})`; ctx.beginPath(); ctx.arc(x, y, 130 * s, 0, TAU); ctx.fill(); }
  const ru = clamp(age / 0.5, 0, 1); if (ru < 1) { ctx.strokeStyle = `rgba(255,255,255,${(1 - ru) * 0.8})`; ctx.lineWidth = 16 * s * (1 - ru); ctx.beginPath(); ctx.arc(x, y, 60 * s + 600 * s * EASE.o(ru), 0, TAU); ctx.stroke(); }
  ctx.restore(); sparks(ctx, x, y, age, 40, seed + 5, '255,220,160', 1400 * s, 900, s, 1e9);
}
// curved smoke trail from a0 to p (rocket)
export function smokeTrail(ctx, a0, p, t, s = 1) {
  const n = 22; for (let i = 0; i < n; i++) { const u = i / n, x = lerp(a0[0], p[0], u) + Math.sin(u * 9 + t * 2) * 30 * (1 - u) * s, y = lerp(a0[1], p[1], u) + Math.cos(u * 7) * 20 * s, r = (40 + (1 - u) * 110) * s;
    const al = 0.5 * u; ctx.fillStyle = rg(ctx, x, y, 0, r, [[0, `rgba(190,180,185,${al})`], [0.6, `rgba(120,115,125,${al * 0.6})`], [1, 'rgba(90,90,100,0)']]); ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill(); }
}
// glass shards bursting from (x,y), spinning triangles catching light
export function glassShards(ctx, x, y, age, seed = 1, n = 34, s = 1) {
  if (age < 0 || age > 1.6) return; const R = rng(seed * 7 + 1); ctx.save();
  for (let i = 0; i < n; i++) { const a = -Math.PI * (0.05 + R() * 0.9) + (R() < 0.3 ? Math.PI : 0), v = (500 + R() * 1300) * s, sz = (6 + R() * 22) * s, sp = (R() - 0.5) * 30, slow = R() < 0.5 ? 0.35 : 1;
    const tt = age * slow, px = x + Math.cos(a) * v * tt, py = y + Math.sin(a) * v * tt + 1400 * tt * tt; const al = clamp(1 - age / 1.6, 0, 1);
    ctx.save(); ctx.translate(px, py); ctx.rotate(sp * tt + i); ctx.scale(1, Math.abs(Math.cos(tt * 9 + i))); ctx.beginPath(); ctx.moveTo(-sz, -sz * 0.4); ctx.lineTo(sz * 0.6, -sz); ctx.lineTo(sz * 0.3, sz * 0.7); ctx.closePath();
    ctx.fillStyle = `rgba(190,225,255,${0.35 * al})`; ctx.fill(); ctx.strokeStyle = `rgba(240,250,255,${0.9 * al})`; ctx.lineWidth = 2; ctx.stroke(); if (Math.sin(tt * 9 + i) > 0.85) { ctx.globalCompositeOperation = 'lighter'; glow(ctx, 0, 0, sz * 2, '230,245,255', al); } ctx.restore(); }
  ctx.restore();
}
// clash shock waves: concentric lens-shaped rings pulsing out from the fist contact, gold left, cyan right
export function clashWaves(ctx, x, y, age) {
  if (age < 0) return; ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (let k = 0; k < 6; k++) { const ph = (age * 1.8 + k / 6) % 1, r = 40 + ph * 520; for (const sd of [-1, 1]) { ctx.strokeStyle = `rgba(${sd < 0 ? '255,170,40' : '80,220,255'},${(1 - ph) * 0.7})`; ctx.lineWidth = 10 * (1 - ph) + 1; ctx.beginPath(); ctx.ellipse(x, y, r * 0.42, r, 0, sd < 0 ? Math.PI / 2 : -Math.PI / 2, sd < 0 ? Math.PI * 1.5 : Math.PI / 2); ctx.stroke(); } }
  ctx.restore();
}
// screen-space refraction ring (magnify an annulus of the current frame)
let DRB = null;
export function distortRing(ctx, x, y, u, s = 1) {
  if (u <= 0 || u >= 1) return; if (!DRB) { DRB = document.createElement('canvas'); DRB.width = ctx.canvas.width; DRB.height = ctx.canvas.height; }
  const d = DRB.getContext('2d'); d.setTransform(1, 0, 0, 1, 0, 0); d.drawImage(ctx.canvas, 0, 0);
  const r = (80 + 700 * EASE.o(u)) * s, w = 50 * s * (1 - u) + 6, k = 1 + 0.06 * (1 - u); const sc = ctx.canvas.width / W;
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.beginPath(); ctx.arc(x, y, r + w, 0, TAU); ctx.arc(x, y, Math.max(0, r - w), 0, TAU, true); ctx.clip();
  ctx.translate(x, y); ctx.scale(k, k); ctx.translate(-x, -y); ctx.drawImage(DRB, 0, 0, W, H); ctx.restore();
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = `rgba(255,255,255,${0.25 * (1 - u)})`; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.stroke(); ctx.restore();
}
// glowing trench carved along the ground from x0 to x1 (grow 0..1), cools with age
export function trench(ctx, x0, x1, grow, age, rgb = '255,170,40', seed = 1) {
  if (grow <= 0 || age < 0) return; const R = rng(seed * 19 + 5), n = 40, xe = lerp(x0, x1, grow), heat = clamp(1 - (age - 0.6) / 4, 0.18, 1), dir = Math.sign(x1 - x0) || 1;
  const z = 26; const top = [], bot = [];
  for (let i = 0; i <= n; i++) { const u = i / n, x = lerp(x0, xe, u), w = (10 + 16 * Math.sin(Math.min(1, u * 1.2) * Math.PI * 0.5)) * (0.8 + R() * 0.4); top.push([x, z - w * 0.45]); bot.push([x, z + w * 0.55]); }
  ctx.save();
  ctx.beginPath(); top.forEach((p, i) => i ? ctx.lineTo(p[0], p[1] + 6) : ctx.moveTo(p[0], p[1] + 6)); for (let i = n; i >= 0; i--) ctx.lineTo(bot[i][0], bot[i][1] + 8); ctx.closePath(); ctx.fillStyle = 'rgba(0,0,0,.5)'; ctx.fill();
  ctx.beginPath(); top.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); for (let i = n; i >= 0; i--) ctx.lineTo(bot[i][0], bot[i][1]); ctx.closePath(); ctx.fillStyle = '#050508'; ctx.fill();
  ctx.globalCompositeOperation = 'lighter';
  const mid = top.map((p, i) => [p[0], (p[1] + bot[i][1]) / 2 + 2]);
  ctx.lineCap = 'round'; ctx.strokeStyle = `rgba(${rgb},${0.12 * heat})`; ctx.lineWidth = 60; ctx.beginPath(); mid.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke();
  ctx.strokeStyle = `rgba(${rgb},${0.85 * heat})`; ctx.lineWidth = 9; ctx.stroke(); ctx.strokeStyle = `rgba(255,250,220,${0.8 * heat})`; ctx.lineWidth = 3; ctx.stroke();
  // fire licks along the fresh part
  for (let i = 0; i < 26; i++) { const u = hash(i + seed), p = mid[Math.floor(u * n)], fresh = clamp(1 - (age - u * 0.6) / 1.5, 0, 1); if (fresh <= 0) continue; const ph = (age * (2 + hash(i + 3) * 2) + hash(i + 7)) % 1, h = (40 + hash(i + 2) * 90) * fresh;
    ctx.fillStyle = lg(ctx, p[0], p[1], p[0], p[1] - h, [[0, `rgba(255,190,70,${0.7 * Math.sin(ph * Math.PI)})`], [1, 'rgba(255,60,0,0)']]); ctx.beginPath(); ctx.moveTo(p[0] - 12, p[1]); ctx.quadraticCurveTo(p[0] - 8, p[1] - h * 0.6, p[0] + Math.sin(age * 9 + i) * 10, p[1] - h * (0.5 + ph * 0.5)); ctx.quadraticCurveTo(p[0] + 8, p[1] - h * 0.6, p[0] + 12, p[1]); ctx.closePath(); ctx.fill(); }
  ctx.save(); ctx.translate((x0 + xe) / 2, z); ctx.scale(1, 0.12); glow(ctx, 0, 0, Math.abs(xe - x0) * 0.6 + 100, rgb, 0.35 * heat); ctx.restore();
  ctx.globalCompositeOperation = 'source-over'; ctx.strokeStyle = 'rgba(150,150,180,.25)'; ctx.lineWidth = 2; ctx.beginPath(); bot.forEach((p, i) => i ? ctx.lineTo(p[0], p[1] + 2) : ctx.moveTo(p[0], p[1] + 2)); ctx.stroke();
  ctx.restore();
}
// detailed Cybertruck: faceted stainless body with panel shading, armor glass, light bar + headlight beams, wheel arches, sparks
export function cybertruck(ctx, x, y, s, fc, t, o = {}) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(o.tilt || 0); ctx.scale(fc * s, s); ctx.lineJoin = 'round';
  // headlight beams (behind body, additive)
  if (o.lights) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (const [w, al] of [[260, 0.16], [150, 0.22], [60, 0.3]]) { ctx.fillStyle = lg(ctx, 330, -130, 1700, -100, [[0, `rgba(225,240,255,${al * o.lights})`], [1, 'rgba(225,240,255,0)']]); ctx.beginPath(); ctx.moveTo(325, -138); ctx.lineTo(1700, -130 - w); ctx.lineTo(1700, -130 + w * 0.8); ctx.lineTo(325, -122); ctx.closePath(); ctx.fill(); } ctx.restore(); }
  const body = [[-340, -62], [-340, -146], [-40, -258], [310, -152], [338, -124], [338, -62]];
  ctx.beginPath(); body.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath();
  ctx.fillStyle = lg(ctx, 0, -258, 0, -62, [[0, '#f2f5f8'], [0.42, '#c4cbd4'], [0.5, '#8a929f'], [0.75, '#aeb6c1'], [1, '#d5dbe2']]); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 7; ctx.stroke();
  // brushed steel streaks + facet shading
  ctx.save(); ctx.clip(); ctx.globalAlpha = 0.18; ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 1.5; for (let i = 0; i < 26; i++) { const yy = -250 + i * 7.5; ctx.beginPath(); ctx.moveTo(-340, yy + 3); ctx.lineTo(340, yy - 3); ctx.stroke(); } ctx.globalAlpha = 1;
  ctx.fillStyle = 'rgba(40,46,58,.28)'; ctx.beginPath(); ctx.moveTo(-340, -146); ctx.lineTo(-40, -258); ctx.lineTo(-40, -200); ctx.lineTo(-340, -110); ctx.closePath(); ctx.fill();
  ctx.fillStyle = 'rgba(255,255,255,.25)'; ctx.beginPath(); ctx.moveTo(-40, -258); ctx.lineTo(310, -152); ctx.lineTo(300, -140); ctx.lineTo(-40, -240); ctx.closePath(); ctx.fill(); ctx.restore();
  // windows
  const win = () => { ctx.beginPath(); ctx.moveTo(-34, -240); ctx.lineTo(246, -160); ctx.lineTo(70, -152); ctx.lineTo(-150, -170); ctx.closePath(); };
  win(); ctx.fillStyle = lg(ctx, -30, -240, 200, -150, [[0, '#26304a'], [0.5, '#0b0f18'], [1, '#05070c']]); ctx.fill(); ctx.lineWidth = 5; ctx.stroke();
  ctx.save(); win(); ctx.clip(); ctx.fillStyle = 'rgba(160,200,255,.22)'; ctx.beginPath(); ctx.moveTo(0, -250); ctx.lineTo(60, -250); ctx.lineTo(-20, -150); ctx.lineTo(-80, -150); ctx.closePath(); ctx.fill();
  if (o.crack) { ctx.strokeStyle = 'rgba(235,245,255,.95)'; ctx.lineWidth = 2.2; const R = rng(9); for (let i = 0; i < 14; i++) { let a = i / 14 * TAU, px = 80, py = -184; ctx.beginPath(); ctx.moveTo(px, py); for (let k = 0; k < 5; k++) { a += (R() - 0.5) * 0.5; px += Math.cos(a) * 34 * o.crack; py += Math.sin(a) * 34 * o.crack; ctx.lineTo(px, py); } ctx.stroke(); } for (const r of [14, 30, 52]) { ctx.beginPath(); ctx.arc(80, -184, r * o.crack, 0, TAU); ctx.stroke(); } }
  ctx.restore();
  // panel seams, door handles, wheel arches
  ctx.strokeStyle = 'rgba(50,56,70,.7)'; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(-340, -112); ctx.lineTo(338, -102); ctx.stroke(); for (const sx of [-50, 150]) { ctx.beginPath(); ctx.moveTo(sx, -158); ctx.lineTo(sx, -66); ctx.stroke(); }
  ctx.fillStyle = '#1b1e26'; for (const wx of [-205, 212]) { ctx.beginPath(); ctx.moveTo(wx - 92, -62); ctx.lineTo(wx - 72, -128); ctx.lineTo(wx + 72, -128); ctx.lineTo(wx + 92, -62); ctx.closePath(); ctx.fill(); ctx.stroke(); }
  // light bar front, red bar rear
  ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(255,255,255,.98)'; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(308, -152); ctx.lineTo(338, -128); ctx.stroke(); glow(ctx, 330, -136, 90, '220,240,255', 0.6 + 0.4 * (o.lights || 0));
  ctx.strokeStyle = 'rgba(255,40,40,.95)'; ctx.beginPath(); ctx.moveTo(-340, -140); ctx.lineTo(-340, -72); ctx.stroke(); glow(ctx, -340, -104, 60, '255,40,40', 0.55);
  ctx.globalCompositeOperation = 'source-over';
  for (const wx of [-205, 212]) { const sp = (o.spin || 0); ctx.fillStyle = '#0a0b10'; ctx.beginPath(); ctx.arc(wx, -52, 64, 0, TAU); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 6; ctx.stroke();
    ctx.fillStyle = lg(ctx, wx, -90, wx, -14, [[0, '#59606e'], [1, '#262a33']]); ctx.beginPath(); ctx.arc(wx, -52, 38, 0, TAU); ctx.fill();
    ctx.strokeStyle = '#9aa2b2'; ctx.lineWidth = 5; for (let k = 0; k < 6; k++) { const a = sp + k / 6 * TAU; ctx.beginPath(); ctx.moveTo(wx + Math.cos(a) * 8, -52 + Math.sin(a) * 8); ctx.lineTo(wx + Math.cos(a) * 34, -52 + Math.sin(a) * 34); ctx.stroke(); }
    ctx.fillStyle = '#0d0f14'; ctx.beginPath(); ctx.arc(wx, -52, 9, 0, TAU); ctx.fill(); }
  ctx.restore();
}
