import { W, H, TAU, clamp, lerp, hash, rng, rg, lg, glow, poly, INK, noise1, sstep } from './core.js';

const mk = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
let LAYD = null, LAY = null, STARS = null, GTILE = null, EARTH = null, VOID = null;

function makeSkyline(w, h, seed, cfg, dark = false, res = 1) {
  const c = mk(w * res, h * res), x = c.getContext('2d'), R = rng(seed), R2 = rng(seed + 999); c.lw = w; c.lh = h; x.scale(res, res);
  let px = 0;
  while (px < w) {
    const bw = cfg.bw[0] + R() * (cfg.bw[1] - cfg.bw[0]), bh = cfg.bh[0] + R() * (cfg.bh[1] - cfg.bh[0]);
    const top = h - bh;
    // body
    x.fillStyle = lg(x, 0, top, 0, h, [[0, cfg.top], [1, cfg.bot]]); x.fillRect(px, top, bw, bh);
    // side shade
    x.fillStyle = 'rgba(0,0,0,.25)'; x.fillRect(px + bw * 0.72, top, bw * 0.28, bh);
    // roof details
    const kind = R();
    if (kind < 0.25) { x.fillStyle = cfg.top; x.fillRect(px + bw * 0.3, top - 30, bw * 0.4, 30); x.fillRect(px + bw * 0.48, top - 90, 4, 60); x.fillStyle = 'rgba(255,60,60,.9)'; x.beginPath(); x.arc(px + bw * 0.48 + 2, top - 92, 4, 0, TAU); x.fill(); }
    else if (kind < 0.45) { x.fillStyle = cfg.top; x.beginPath(); x.moveTo(px, top); x.lineTo(px + bw / 2, top - bw * 0.5); x.lineTo(px + bw, top); x.fill(); }
    else if (kind < 0.6) { x.fillStyle = cfg.top; x.fillRect(px + 8, top - 20, 30, 20); x.fillRect(px + 14, top - 34, 18, 14); }
    // windows
    const ww = cfg.win, gapx = ww * 2.1, gapy = ww * 2.6;
    for (let wy = top + 14; wy < h - 10; wy += gapy) for (let wx = px + 8; wx < px + bw - ww - 6; wx += gapx) {
      const r = R(); if (r < cfg.lit) { const warm = R() < 0.8; x.fillStyle = warm ? `rgba(255,${190 + R() * 50 | 0},${110 + R() * 60 | 0},${0.5 + R() * 0.5})` : `rgba(150,210,255,${0.5 + R() * 0.4})`; if (dark) x.fillStyle = R2() < 0.12 ? 'rgba(255,120,40,.55)' : 'rgba(8,8,16,.95)'; x.fillRect(wx, wy, ww, ww * 1.35); }
      else if (r < cfg.lit + 0.25) { x.fillStyle = 'rgba(40,50,90,.6)'; x.fillRect(wx, wy, ww, ww * 1.35); }
    }
    // neon sign
    if (cfg.neon && R() < 0.22) { const ny = top + 40 + R() * Math.min(300, bh - 80), col = ['255,60,160', '60,220,255', '255,180,40'][R() * 3 | 0];
      x.shadowColor = `rgb(${col})`; x.shadowBlur = 18 * res; x.fillStyle = `rgba(${col},.95)`; x.fillRect(px + bw * 0.2, ny, bw * 0.12, 90); x.shadowBlur = 0; }
    if (res > 1) { const hs = hash(px * 0.37 + seed);
      x.fillStyle = 'rgba(0,0,0,.28)'; for (let fy = top + 10 + (cfg.win * 2.6) * 2; fy < h - 10; fy += cfg.win * 2.6 * (2 + (hs * 3 | 0))) x.fillRect(px, fy, bw * 0.72, 1.4);
      x.fillStyle = 'rgba(150,160,230,.16)'; x.fillRect(px, top, 1.6, bh); x.fillRect(px, top, bw * 0.72, 1.4);
      x.fillStyle = 'rgba(0,0,0,.22)'; for (let vx = px + bw * 0.24; vx < px + bw * 0.7; vx += bw * 0.24) x.fillRect(vx, top + 6, 1.2, bh - 6); }
    px += bw + (R() < 0.3 ? 4 + R() * 30 : 0);
  }
  // fog toward bottom
  x.fillStyle = lg(x, 0, 0, 0, h, [[0, 'rgba(0,0,0,0)'], [0.75, cfg.fog.replace('A', '0.0')], [1, cfg.fog.replace('A', '0.55')]]); x.fillRect(0, 0, w, h);
  return c;
}
function makeStars(w, h, n, seed) { const c = mk(w, h), x = c.getContext('2d'), R = rng(seed);
  for (let i = 0; i < n; i++) { const s = Math.pow(R(), 5) * 2.6 + 0.4; x.fillStyle = `rgba(${200 + R() * 55 | 0},${215 + R() * 40 | 0},255,${0.3 + R() * 0.7})`; x.beginPath(); x.arc(R() * w, R() * h, s, 0, TAU); x.fill();
    if (s > 2.4) { const px = R() * w, py = R() * h; glow(x, px, py, 14, '180,210,255', 0.5); } }
  for (let i = 0; i < 26; i++) { const px = R() * w, py = R() * h, r = 120 + R() * 380; x.fillStyle = rg(x, px, py, 0, r, [[0, `rgba(${60 + R() * 80 | 0},${60 + R() * 60 | 0},${160 + R() * 95 | 0},${0.05 + R() * 0.07})`], [1, 'rgba(0,0,0,0)']]); x.fillRect(px - r, py - r, 2 * r, 2 * r); }
  return c; }
function makeGround() { const c = mk(1024, 512), x = c.getContext('2d'), R = rng(91);
  x.fillStyle = '#1a1c26'; x.fillRect(0, 0, 1024, 512);
  for (let i = 0; i < 9000; i++) { const v = 20 + R() * 40 | 0; x.fillStyle = `rgba(${v},${v + 2},${v + 12},${0.25 + R() * 0.4})`; x.fillRect(R() * 1024, R() * 512, 1 + R() * 2.5, 1 + R() * 2); }
  for (let i = 0; i < 40; i++) { x.strokeStyle = 'rgba(0,0,0,.35)'; x.lineWidth = 1 + R() * 1.5; x.beginPath(); let px = R() * 1024, py = R() * 512; x.moveTo(px, py); for (let k = 0; k < 6; k++) { px += (R() - 0.5) * 60; py += (R() - 0.5) * 30; x.lineTo(px, py); } x.stroke(); }
  return c; }
// ---- 3D value noise fbm for earth ----
function h3(x, y, z) { const s = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return s - Math.floor(s); }
function vn3(x, y, z) { const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z), xf = x - xi, yf = y - yi, zf = z - zi;
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf), w = zf * zf * (3 - 2 * zf);
  const a = lerp(lerp(h3(xi, yi, zi), h3(xi + 1, yi, zi), u), lerp(h3(xi, yi + 1, zi), h3(xi + 1, yi + 1, zi), u), v);
  const b = lerp(lerp(h3(xi, yi, zi + 1), h3(xi + 1, yi, zi + 1), u), lerp(h3(xi, yi + 1, zi + 1), h3(xi + 1, yi + 1, zi + 1), u), v); return lerp(a, b, w); }
function fb3(x, y, z, o = 6) { let a = 0.5, f = 1, t = 0, n = 0; for (let i = 0; i < o; i++) { t += a * vn3(x * f + i * 17, y * f, z * f); n += a; f *= 2.07; a *= 0.5; } return t / n; }
function makeEarth(N = 1500) {
  const c = mk(N, N), x = c.getContext('2d'), img = x.createImageData(N, N), d = img.data, r = N / 2 - 2;
  const L = [-0.5, -0.55, 0.67]; const ll = Math.hypot(...L); L[0] /= ll; L[1] /= ll; L[2] /= ll;
  const ry = 0.9, cy = Math.cos(ry), sy = Math.sin(ry), rx = 0.35, cx = Math.cos(rx), sx = Math.sin(rx);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const nx = (i - N / 2) / r, ny = (j - N / 2) / r, q = nx * nx + ny * ny; const k = (j * N + i) * 4; if (q > 1) { d[k + 3] = 0; continue; }
    const nz = Math.sqrt(1 - q);
    // rotate to globe coords
    let px = nx * cy + nz * sy, pz = -nx * sy + nz * cy, py = ny * cx - pz * sx; pz = ny * sx + pz * cx;
    const wx = fb3(px * 1.5 + 3, py * 1.5, pz * 1.5, 3) - 0.5, wy = fb3(px * 1.5, py * 1.5 + 7, pz * 1.5, 3) - 0.5;
    const hgt = fb3(px * 1.7 + wx * 1.2, py * 1.7 + wy * 1.2, pz * 1.7, 7);
    const lat = Math.asin(clamp(-py, -1, 1));
    const land = hgt > 0.53, pole = Math.abs(lat) > 1.22 - (fb3(px * 4, py * 4, pz * 4, 3) - 0.5) * 0.4;
    let col;
    if (pole) col = [236, 243, 250];
    else if (land) { const m = fb3(px * 5 + 9, py * 5, pz * 5, 4); const dry = clamp((Math.abs(lat) < 0.45 ? 0.55 : 0.15) + (m - 0.5) * 2.2, 0, 1); const e2 = clamp((hgt - 0.53) * 6, 0, 1);
      col = [lerp(lerp(46, 190, dry), 140, e2 * 0.5), lerp(lerp(104, 160, dry), 125, e2 * 0.5), lerp(lerp(44, 96, dry), 105, e2 * 0.5)]; }
    else { const dp = clamp((0.53 - hgt) * 7, 0, 1); col = [lerp(40, 6, dp), lerp(130, 38, dp), lerp(180, 110, dp)]; }
    const cw = fb3(px * 2.2 + 5, py * 5.5, pz * 2.2 + 2, 3) - 0.5; const cl = fb3(px * 3 + cw * 2, py * 3 + cw, pz * 3, 6); const ca = clamp((cl - 0.52) * 3.4, 0, 0.9);
    col = col.map(v => lerp(v, 250, ca));
    const dif = Math.max(0, nx * L[0] + ny * L[1] + nz * L[2]); const lit = 0.06 + Math.pow(dif, 0.8) * 1.05;
    let cityL = 0; if (land && !pole && dif < 0.1) { const cn = fb3(px * 30, py * 30, pz * 30, 2); if (cn > 0.6) cityL = (cn - 0.6) * 3.5 * (1 - dif / 0.1) * (1 - ca); }
    // ocean specular
    const hx = L[0], hy = L[1], hz = L[2] + 1, hl = Math.hypot(hx, hy, hz); const spec = !land && !pole ? Math.pow(Math.max(0, (nx * hx + ny * hy + nz * hz) / hl), 60) * 0.8 * (1 - ca) : 0;
    const rim = Math.pow(1 - nz, 2.5);
    d[k] = clamp(col[0] * lit + 255 * cityL + 255 * spec + rim * 70 * (dif + 0.08), 0, 255); d[k + 1] = clamp(col[1] * lit + 190 * cityL + 245 * spec + rim * 140 * (dif + 0.08), 0, 255); d[k + 2] = clamp(col[2] * lit + 90 * cityL + 230 * spec + rim * 255 * (dif + 0.12), 0, 255); d[k + 3] = 255;
    if (q > 0.99) d[k + 3] = 255 * clamp((1 - q) / 0.01, 0, 1);
  }
  x.putImageData(img, 0, 0); return c;
}
export function initBG() {
  LAY = [
    makeSkyline(4200, 1300, 11, { bw: [90, 200], bh: [380, 900], top: '#151a36', bot: '#1c1f3e', win: 5, lit: 0.13, fog: 'rgba(60,50,110,A)', neon: false }),
    makeSkyline(4200, 1300, 23, { bw: [120, 260], bh: [300, 760], top: '#0f1229', bot: '#14172f', win: 7, lit: 0.16, fog: 'rgba(70,40,90,A)', neon: true }, false, 1.5),
    makeSkyline(4200, 1300, 37, { bw: [180, 360], bh: [220, 600], top: '#0a0b1a', bot: '#0d0e1f', win: 10, lit: 0.2, fog: 'rgba(90,40,70,A)', neon: true }, false, 2),
  ];
  LAYD = [
    makeSkyline(4200, 1300, 11, { bw: [90, 200], bh: [380, 900], top: '#151a36', bot: '#1c1f3e', win: 5, lit: 0.13, fog: 'rgba(60,50,110,A)', neon: false }, true),
    makeSkyline(4200, 1300, 23, { bw: [120, 260], bh: [300, 760], top: '#0f1229', bot: '#14172f', win: 7, lit: 0.16, fog: 'rgba(70,40,90,A)', neon: true }, true, 1.5),
    makeSkyline(4200, 1300, 37, { bw: [180, 360], bh: [220, 600], top: '#0a0b1a', bot: '#0d0e1f', win: 10, lit: 0.2, fog: 'rgba(90,40,70,A)', neon: true }, true, 2),
  ];
  STARS = makeStars(2200, 2600, 1500, 5); GTILE = makeGround(); EARTH = makeEarth(1500);
}
// camera: {x,y,z,r} world point at screen anchor (540, 1150)
export const AX = 540, AY = 1150;
export function w2s(cam, p) { return [(p[0] - cam.x) * cam.z + AX, (p[1] - cam.y) * cam.z + AY]; }

// ---------- CITY ----------
export function drawCity(ctx, cam, t, env) {
  const gy = (0 - cam.y) * cam.z + AY; // ground line in screen
  const dark = env.dark || 0;
  if (env.groundOnly) { drawGround(ctx, cam, t, env, dark); return; }
  ctx.fillStyle = lg(ctx, 0, 0, 0, H, [[0, "#050818"], [0.45, '#141a44'], [0.75, '#3a2550'], [1, '#5a2a40']]); ctx.fillRect(-W, -H, 3 * W, 3 * H);
  for (const [rgb, a] of env.tints || []) { if (a <= 0) continue; ctx.fillStyle = lg(ctx, 0, 0, 0, gy, [[0, `rgba(${rgb},${a * 0.25})`], [0.7, `rgba(${rgb},${a * 0.55})`], [1, `rgba(${rgb},${a * 0.8})`]]); ctx.fillRect(0, 0, W, Math.max(0, gy)); }
  ctx.drawImage(STARS, -((cam.x * 0.03) % 1000) - 400, -200 - cam.y * 0.02);
  // moon
  const mx = 760 - cam.x * 0.04, my = 380 + (gy - 1150) * 0.06; if (env.moonFn) env.moonFn(ctx, mx, my); else { glow(ctx, mx, my, 360, '200,210,255', 0.35);
  ctx.fillStyle = rg(ctx, mx - 20, my - 20, 0, 120, [[0, '#ffffff'], [0.7, '#e3e8f5'], [1, '#b9c2dc']]); ctx.beginPath(); ctx.arc(mx, my, 110, 0, TAU); ctx.fill();
  ctx.fillStyle = 'rgba(140,150,185,.4)'; for (const c of [[-30, -20, 24], [28, 14, 18], [-8, 40, 13], [44, -36, 10], [-52, 24, 8]]) { ctx.beginPath(); ctx.arc(mx + c[0], my + c[1], c[2], 0, TAU); ctx.fill(); } }
  // clouds
  for (let i = 0; i < 7; i++) { const cx = ((i * 420 - cam.x * 0.08 + t * 12) % 2400 + 2400) % 2400 - 600, cy = 520 + i * 70 + (gy - 1150) * 0.1; ctx.fillStyle = rg(ctx, cx, cy, 0, 300, [[0, 'rgba(70,60,120,.28)'], [1, 'rgba(40,30,80,0)']]); ctx.save(); ctx.translate(cx, cy); ctx.scale(2.4, 0.5); ctx.beginPath(); ctx.arc(0, 0, 300, 0, TAU); ctx.restore(); ctx.fill(); }
  // skylines
  const pars = [0.12, 0.25, 0.42];
  for (let k = 0; k < 3; k++) { const p = pars[k], s = 1 + (cam.z - 1) * p * 0.6; const im0 = LAY[k], img = { width: im0.lw || im0.width, height: im0.lh || im0.height };
    const by = lerp(gy - 200, gy, p * 1.6) + 40 + (k - 1) * 30; const ox = (((-cam.x * p * cam.z) % (img.width * s)) - img.width * s) - 300;
    const q = env.quake || 0, qx = noise1(t * 31 + k * 7) * q * (0.5 + k * 0.4), qy = Math.abs(noise1(t * 37 + k * 3)) * q * 0.6;
    for (let r = 0; r < 3; r++) ctx.drawImage(im0, ox + r * img.width * s + qx, by - img.height * s + qy, img.width * s, img.height * s);
    const bo = (env.blow || 0) * (k === 2 ? 1 : k === 1 ? 0.85 : 0.6); if (bo > 0) { ctx.globalAlpha = Math.min(1, bo); for (let r = 0; r < 3; r++) ctx.drawImage(LAYD[k], ox + r * img.width * s + qx, by - img.height * s + qy, img.width * s, img.height * s); ctx.globalAlpha = 1; }
    if (env.lights && env.lights.length) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (const L of env.lights) { if (L.I < 0.15 || !env.M) continue; const sp = env.M.transformPoint(new DOMPoint(L.p[0], L.p[1])); glow(ctx, sp.x, Math.min(sp.y, gy), L.R * cam.z * (0.8 + k * 0.3), L.rgb, Math.min(0.35, L.I * 0.12) * (0.5 + k * 0.25)); } ctx.restore(); }
    if (env.fires && k === 2) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < 7; i++) { const fx = ((i * 330 + 90 - cam.x * p * cam.z) % 2300 + 2300) % 2300 - 400, fy = by - (180 + hash(i) * 380) * s, fl = 0.75 + 0.25 * Math.sin(t * 9 + i * 2);
      glow(ctx, fx, fy, 160 * s * fl, '255,120,40', 0.55 * env.fires); ctx.fillStyle = rg(ctx, fx, fy - 140 * s, 0, 200 * s, [[0, `rgba(40,30,40,${0.0})`], [1, 'rgba(0,0,0,0)']]); }
      ctx.restore(); for (let i = 0; i < 7; i++) { const fx = ((i * 330 + 90 - cam.x * p * cam.z) % 2300 + 2300) % 2300 - 400, fy = by - (180 + hash(i) * 380) * s; for (let j = 0; j < 5; j++) { const ph = (t * 0.25 + j / 5 + hash(i)) % 1, r = (60 + ph * 220) * s; ctx.fillStyle = `rgba(25,20,30,${0.35 * env.fires * (1 - ph)})`; ctx.beginPath(); ctx.arc(fx + ph * 120 * s + Math.sin(t + j) * 20, fy - ph * 900 * s, r, 0, TAU); ctx.fill(); } } } }
  // horizon haze
  ctx.fillStyle = lg(ctx, 0, gy - 420, 0, gy, [[0, 'rgba(120,60,110,0)'], [1, 'rgba(140,70,120,.35)']]); ctx.fillRect(0, gy - 420, W, 420);
  if (env.skyOnly) { if (dark > 0) { ctx.fillStyle = `rgba(0,0,10,${dark})`; ctx.fillRect(0, 0, W, H); } return; }
  drawGround(ctx, cam, t, env, dark);
}
function drawGround(ctx, cam, t, env, dark) {
  ctx.save(); ctx.translate(AX, AY); ctx.scale(cam.z, cam.z); ctx.translate(-cam.x, -cam.y);
  const x0 = cam.x - W / cam.z, x1 = cam.x + W / cam.z;
  ctx.fillStyle = '#1b1d28'; ctx.fillRect(x0, 0, x1 - x0, 3000);
  ctx.save(); ctx.beginPath(); ctx.rect(x0, 0, x1 - x0, 3000); ctx.clip(); const pat = ctx.createPattern(GTILE, 'repeat'); ctx.fillStyle = pat; ctx.globalAlpha = 0.9; ctx.fillRect(x0 - 1024, 0, x1 - x0 + 2048, 3000); ctx.restore();
  // sidewalk edge + lane dashes
  ctx.fillStyle = '#2c2f40'; ctx.fillRect(x0, 0, x1 - x0, 26); ctx.fillStyle = 'rgba(180,170,220,.35)'; ctx.fillRect(x0, 0, x1 - x0, 3);
  ctx.fillStyle = 'rgba(0,0,0,.5)'; ctx.fillRect(x0, 26, x1 - x0, 6);
  ctx.fillStyle = 'rgba(230,210,120,.55)'; for (let lx = Math.floor(x0 / 260) * 260; lx < x1; lx += 260) ctx.fillRect(lx, 150, 140, 10);
  // reflections of skyline glow
  ctx.fillStyle = lg(ctx, 0, 0, 0, 500, [[0, 'rgba(160,90,160,.22)'], [1, 'rgba(0,0,0,0)']]); ctx.fillRect(x0, 30, x1 - x0, 500);
  // cracks / craters decals
  for (const d of env.decals || []) { if (t < d.t) continue; const u = clamp((t - d.t) / 0.25, 0, 1); drawCrater(ctx, d.x, d.s * u, d.seed); }
  ctx.restore();
  if (dark > 0) { ctx.fillStyle = `rgba(0,0,10,${dark})`; ctx.fillRect(0, 0, W, H); }
}
function drawCrater(ctx, x, s, seed) {
  const R = rng(seed); ctx.save(); ctx.translate(x, 2);
  ctx.fillStyle = 'rgba(0,0,0,.55)'; ctx.beginPath(); ctx.ellipse(0, 6, 140 * s, 22 * s, 0, 0, TAU); ctx.fill();
  ctx.strokeStyle = 'rgba(10,10,15,.9)'; ctx.lineWidth = 3;
  for (let i = 0; i < 9; i++) { let a = (R() - 0.5) * Math.PI * 0.9 + (R() < 0.5 ? 0 : Math.PI), px = 0, py = 4; ctx.beginPath(); ctx.moveTo(px, py); const L = (90 + R() * 200) * s;
    for (let k = 0; k < 6; k++) { px += Math.cos(a) * L / 6; py += Math.abs(Math.sin(a)) * L / 6 * 0.35 + 1; a += (R() - 0.5) * 0.6; ctx.lineTo(px, py); } ctx.stroke(); }
  // chunks
  for (let i = 0; i < 10; i++) { const px = (R() - 0.5) * 260 * s, sz = (6 + R() * 14) * s; ctx.fillStyle = '#2a2d3c'; ctx.beginPath(); ctx.moveTo(px, -sz * 0.5); ctx.lineTo(px + sz, 0); ctx.lineTo(px + sz * 0.6, sz * 0.4); ctx.lineTo(px - sz * 0.7, sz * 0.3); ctx.closePath(); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 1.5; ctx.stroke(); }
  ctx.restore();
}

// ---------- VOID (domain) ----------
export function drawVoid(ctx, t, u, cx = 540, cy = 760) {
  // u: 0..1 intensity (opening)
  ctx.fillStyle = rg(ctx, cx, cy, 0, 1700, [[0, '#2b5fb8'], [0.18, '#163a86'], [0.45, '#0b1d4f'], [0.8, '#060d2a'], [1, '#03061a']]); ctx.fillRect(0, 0, W, H);
  ctx.drawImage(STARS, -500 + Math.sin(t * 0.1) * 20, -300);
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (let i = 0; i < 420; i++) { const a = hash(i) * TAU, sp = 0.3 + hash(i + 7) * 0.7, ph = (t * sp * 0.6 + hash(i + 3)) % 1; const d0 = 120 + ph * 1400, L = (20 + hash(i + 9) * 150) * (d0 / 600);
    const x0 = cx + Math.cos(a) * d0, y0 = cy + Math.sin(a) * d0; ctx.strokeStyle = `rgba(190,225,255,${(0.2 + hash(i + 2) * 0.6) * Math.sin(ph * Math.PI)})`; ctx.lineWidth = 0.6 + hash(i + 5) * 2;
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x0 + Math.cos(a) * L, y0 + Math.sin(a) * L); ctx.stroke(); }
  for (let k = 0; k < 8; k++) { ctx.strokeStyle = `rgba(140,200,255,${0.45 - k * 0.05})`; ctx.lineWidth = k == 1 ? 3 : 1.2; ctx.beginPath(); ctx.ellipse(cx, cy, (160 + k * 90) * (0.9 + 0.1 * Math.sin(t + k)), (40 + k * 22), -0.05 + t * 0.02, 0, TAU); ctx.stroke(); }
  ctx.fillStyle = rg(ctx, cx, cy, 0, 480, [[0, 'rgba(255,255,255,1)'], [0.1, 'rgba(230,245,255,.95)'], [0.25, 'rgba(140,200,255,.5)'], [0.6, 'rgba(60,120,255,.15)'], [1, 'rgba(0,0,0,0)']]); ctx.fillRect(cx - 480, cy - 480, 960, 960);
  ctx.save(); ctx.translate(cx, cy); ctx.scale(8, 0.3); ctx.fillStyle = rg(ctx, 0, 0, 0, 90, [[0, 'rgba(220,240,255,.85)'], [1, 'rgba(80,150,255,0)']]); ctx.beginPath(); ctx.arc(0, 0, 90, 0, TAU); ctx.fill(); ctx.restore();
  ctx.restore();
}

// ---------- SPACE + EARTH ----------
export function earthPieces() {
  const R = rng(404), P = []; const S = 12;
  const jag = (a0, a1, r0, r1, n) => { const pts = []; for (let i = 0; i <= n; i++) { const a = lerp(a0, a1, i / n); pts.push([a, lerp(r0, r1, i / n)]); } return pts; };
  const angs = []; for (let i = 0; i < S; i++) angs.push(i / S * TAU + (R() - 0.5) * 0.35);
  const rings = [0, 0.3, 0.62, 1.02];
  for (let ri = 0; ri < 3; ri++) for (let i = 0; i < S; i++) {
    const a0 = angs[i], a1 = angs[(i + 1) % S] + (i === S - 1 ? TAU : 0), r0 = rings[ri], r1 = rings[ri + 1];
    const pts = []; const sp = (a, r) => [Math.cos(a) * r, Math.sin(a) * r];
    const n = 6; for (let k = 0; k <= n; k++) { const a = lerp(a0, a1, k / n); pts.push(sp(a + (k > 0 && k < n ? (hash(i * 7 + k + ri * 50) - 0.5) * 0.08 : 0), r1 * (ri == 2 ? 1.02 : 1) + (ri < 2 ? (hash(i * 31 + k + ri * 13) - 0.5) * 0.07 : 0))); }
    for (let k = n; k >= 0; k--) { const a = lerp(a0, a1, k / n); pts.push(sp(a, Math.max(0, r0 + (ri ? (hash(i * 31 + k + (ri - 1) * 13) - 0.5) * 0.07 : 0)))); }
    const am = (a0 + a1) / 2, rm = (r0 + r1) / 2; P.push({ pts, c: sp(am, rm), dir: [Math.cos(am), Math.sin(am)], spd: [0.35, 0.7, 1.05][ri] * (0.7 + R() * 0.6), rot: (R() - 0.5) * 1.6 });
  }
  return P;
}
const PIECES = earthPieces();
export function drawSpace(ctx, t, cam) { ctx.fillStyle = '#01020a'; ctx.fillRect(0, 0, W, H); ctx.drawImage(STARS, -500 - (cam?.x || 0) * 0.02, -300 - (cam?.y || 0) * 0.02); ctx.drawImage(STARS, 1500, 1800, -2400, -2700); }
// earth at screen (ex,ey) radius er; boom: 0 none, crack 0..1 , exp time since explosion (s)
export function drawEarth(ctx, ex, ey, er, crack, exp, t) {
  if (exp <= 0) {
    glow(ctx, ex, ey, er * 1.35, '90,160,255', 0.45);
    ctx.drawImage(EARTH, ex - er, ey - er, er * 2, er * 2);
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(120,190,255,.55)'; ctx.lineWidth = er * 0.03; ctx.beginPath(); ctx.arc(ex, ey, er * 1.01, 0, TAU); ctx.stroke(); ctx.restore();
    if (crack > 0) { // glowing fractures spreading from impact (top)
      ctx.save(); ctx.beginPath(); ctx.arc(ex, ey, er, 0, TAU); ctx.clip(); ctx.globalCompositeOperation = 'lighter';
      const R = rng(77); for (let i = 0; i < 26; i++) { let a = R() * TAU, px = ex + Math.cos(a) * er * 0.1 * R(), py = ey - er * 0.2 + Math.sin(a) * er * 0.1; const L = er * (0.4 + R() * 1.0) * crack;
        ctx.beginPath(); ctx.moveTo(px, py); for (let k = 0; k < 10; k++) { a += (R() - 0.5) * 0.7; px += Math.cos(a) * L / 10; py += Math.sin(a) * L / 10; ctx.lineTo(px, py); }
        ctx.strokeStyle = `rgba(255,${120 + R() * 100 | 0},60,${0.9})`; ctx.lineWidth = er * 0.012 * (1 + crack); ctx.shadowColor = 'rgb(255,120,40)'; ctx.shadowBlur = 20; ctx.stroke(); }
      ctx.shadowBlur = 0; ctx.fillStyle = `rgba(255,100,40,${crack * 0.35})`; ctx.fillRect(ex - er, ey - er, er * 2, er * 2); ctx.restore();
      glow(ctx, ex, ey - er * 0.2, er * 0.9 * crack, '255,160,90', 0.7 * crack);
    }
    return;
  }
  const e = exp;
  // core fireball
  const fr = er * (0.6 + e * 0.9); glow(ctx, ex, ey, fr * 1.4, '255,150,70', clamp(0.9 - e * 0.15, 0, 1));
  glow(ctx, ex, ey, fr * 0.55, '255,250,230', clamp(1.2 - e * 0.45, 0, 1));
  for (let i = 0; i < 14; i++) { const a = hash(i + 40) * TAU, dd = er * (0.4 + e * (0.2 + hash(i + 41) * 0.5)), rr = er * (0.5 + hash(i + 42) * 0.6) * (0.6 + e * 0.25); const x = ex + Math.cos(a) * dd, y = ey + Math.sin(a) * dd;
    ctx.fillStyle = rg(ctx, x, y, 0, rr, [[0, `rgba(${180 + hash(i) * 60 | 0},${60 + hash(i + 1) * 70 | 0},${40 + hash(i + 2) * 120 | 0},${0.22 * clamp(e, 0, 1) * clamp(2 - e * 0.15, 0, 1)})`], [1, 'rgba(0,0,0,0)']]); ctx.fillRect(x - rr, y - rr, rr * 2, rr * 2); }
  // shockwave ring (flattened)
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; const rr = er * (1 + e * 3.2); ctx.lineWidth = er * 0.07 * clamp(1.4 - e * 0.25, 0, 1); ctx.strokeStyle = `rgba(255,200,140,${clamp(1 - e * 0.22, 0, 1)})`;
  ctx.beginPath(); ctx.ellipse(ex, ey, rr, rr * 0.28, -0.12, 0, TAU); ctx.stroke(); ctx.lineWidth *= 0.4; ctx.strokeStyle = `rgba(160,200,255,${clamp(0.8 - e * 0.2, 0, 1)})`; ctx.beginPath(); ctx.ellipse(ex, ey, rr * 0.8, rr * 0.8, 0, 0, TAU); ctx.stroke(); ctx.restore();
  // pieces
  for (const p of PIECES) { const d = er * e * p.spd * 0.55 * (1 + e * 0.15), a = p.rot * e * 0.4; const cx = ex + p.c[0] * er + p.dir[0] * d, cy = ey + p.c[1] * er + p.dir[1] * d;
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(a); ctx.translate(-p.c[0] * er, -p.c[1] * er);
    ctx.beginPath(); p.pts.forEach((q, i) => i ? ctx.lineTo(q[0] * er, q[1] * er) : ctx.moveTo(q[0] * er, q[1] * er)); ctx.closePath();
    ctx.save(); ctx.clip(); ctx.drawImage(EARTH, -er, -er, er * 2, er * 2); ctx.fillStyle = `rgba(255,90,30,${clamp(0.3 - e * 0.05, 0.08, 0.3)})`; ctx.fillRect(-er, -er, er * 2, er * 2); ctx.restore();
    ctx.strokeStyle = `rgba(255,${150 + 60 * Math.sin(t * 9) | 0},60,${clamp(1 - e * 0.15, 0.3, 1)})`; ctx.lineWidth = er * 0.018; ctx.shadowColor = 'rgb(255,120,40)'; ctx.shadowBlur = 16; ctx.stroke(); ctx.restore(); }
  // debris specks
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < 260; i++) { const a = hash(i) * TAU, sp = 0.4 + hash(i + 1) * 2.2, d = er * (0.3 + e * sp * 1.2); const x = ex + Math.cos(a) * d, y = ey + Math.sin(a) * d * 0.9;
    const s = (1 + hash(i + 3) * 4) * er / 300; ctx.fillStyle = `rgba(255,${140 + hash(i + 4) * 110 | 0},80,${clamp(1 - e * 0.1, 0.15, 1)})`; ctx.fillRect(x, y, s * 2, s * 2); } ctx.restore();
}
