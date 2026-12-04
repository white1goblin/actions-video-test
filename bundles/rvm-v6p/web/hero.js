// Hero still: Ronaldo vs Elon Musk standoff
import { W, H, TAU, clamp, lerp, hash, rng, rg, lg, glow, INK, mix, add, sub, mul, norm, EASE } from './core.js';
import { solve, drawFighter, setShade, groundHip, poseOf, ronaldoHead, muskHead } from './char.js';
import { initBG, drawCity, AX, AY } from './bg.js';
import * as F from './fx.js';
import * as H3 from './heads3.js';
export function heroInit() { initBG(); }
const GOLD = '255,150,30', CYAN = '60,200,255';
const mkC = () => { const c = document.createElement('canvas'); c.width = W; c.height = H; return c; };
let OFF, SOFT, BL1, BL2;
function soft(ctx, M, fn, k = 4) { if (!SOFT) { SOFT = document.createElement('canvas'); SOFT.width = W / k; SOFT.height = H / k; }
  const o = SOFT.getContext('2d'); o.setTransform(1, 0, 0, 1, 0, 0); o.clearRect(0, 0, SOFT.width, SOFT.height); o.setTransform(new DOMMatrix().scale(1 / k, 1 / k).multiply(M)); fn(o);
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'lighter'; ctx.drawImage(SOFT, 0, 0, W, H); ctx.restore(); }
function bloom(ctx, amt = 0.55) {
  if (!BL1) { BL1 = document.createElement('canvas'); BL1.width = W / 4; BL1.height = H / 4; BL2 = document.createElement('canvas'); BL2.width = W / 8; BL2.height = H / 8; }
  const a = BL1.getContext('2d'), b = BL2.getContext('2d'); a.setTransform(1, 0, 0, 1, 0, 0); a.filter = 'brightness(0.5) contrast(3.2) saturate(1.4)'; a.clearRect(0, 0, BL1.width, BL1.height); a.drawImage(ctx.canvas, 0, 0, BL1.width, BL1.height); a.filter = 'none';
  b.filter = 'blur(6px)'; b.clearRect(0, 0, BL2.width, BL2.height); b.drawImage(BL1, 0, 0, BL2.width, BL2.height); b.filter = 'none';
  a.filter = 'blur(5px)'; a.clearRect(0, 0, BL1.width, BL1.height); a.drawImage(BL2, 0, 0, BL1.width, BL1.height); a.filter = 'none';
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'screen'; ctx.globalAlpha = amt; ctx.drawImage(BL1, 0, 0, W, H); ctx.globalAlpha = amt * 0.6; ctx.drawImage(BL2, 0, 0, W, H); ctx.restore(); }
// draw a fighter lit by coloured sources: key from own power (below/behind), rim + front fill from the opponent
let MASK;
function litFighter(ctx, M, J, st, t, lights, dark = 0.3) {
  if (!OFF) { OFF = mkC(); MASK = mkC(); } const o = OFF.getContext('2d'), m = MASK.getContext('2d'); o.setTransform(1, 0, 0, 1, 0, 0); o.globalCompositeOperation = 'source-over'; o.clearRect(0, 0, W, H);
  o.setTransform(M); drawFighter(o, J, st, t); o.setTransform(1, 0, 0, 1, 0, 0);
  m.setTransform(1, 0, 0, 1, 0, 0); m.clearRect(0, 0, W, H); m.drawImage(OFF, 0, 0);
  // night ambient: darken everything a little toward deep blue (keeps ink lines black)
  o.globalCompositeOperation = 'multiply'; o.fillStyle = `rgb(${255 - 150 * dark | 0},${255 - 140 * dark | 0},${255 - 70 * dark | 0})`; o.fillRect(0, 0, W, H);
  // coloured light: additive, from each source
  o.globalCompositeOperation = 'lighter'; o.setTransform(M);
  for (const L of lights) { o.fillStyle = rg(o, L.p[0], L.p[1], 0, L.r, [[0, `rgba(${L.rgb},${L.a})`], [0.45, `rgba(${L.rgb},${L.a * 0.4})`], [1, `rgba(${L.rgb},0)`]]); o.fillRect(J.H[0] - 700, J.H[1] - 900, 1400, 1500); }
  o.setTransform(1, 0, 0, 1, 0, 0); o.globalCompositeOperation = 'destination-in'; o.drawImage(MASK, 0, 0); o.globalCompositeOperation = 'source-over';
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(OFF, 0, 0); ctx.restore();
}
export function heroRender(ctx, opt) {
  if (opt.big) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#26283a'; ctx.fillRect(0, 0, W, H);
    ctx.save(); ctx.translate(430, 520); ctx.scale(2.6, 2.6); H3.ronaldoHead(ctx, { expr: opt.ex || 'smirk', wind: 0.3, rimC: 'rgba(110,200,255,.5)' }, 1); ctx.restore();
    ctx.save(); ctx.translate(650, 1430); ctx.scale(-2.6, 2.6); H3.muskHead(ctx, { expr: opt.ex2 || 'grin', wind: 0.3, rimC: 'rgba(255,160,80,.5)' }, 1); ctx.restore(); return; }
  if (opt.heads3) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#26283a'; ctx.fillRect(0, 0, W, H); const ex = ['smirk', 'serious', 'angry', 'shout', 'yell', 'pain', 'shock', 'grin', 'pant'];
    ex.forEach((e, i) => { const x = (i % 3), y = Math.floor(i / 3); ctx.save(); ctx.translate(110 + x * 180, 190 + y * 330); ctx.scale(0.62, 0.62); H3.ronaldoHead(ctx, { expr: e, wind: 0.5, dmg: i === 5 ? 1 : 0 }, 1); ctx.restore();
      ctx.save(); ctx.translate(620 + x * 180, 190 + y * 330); ctx.scale(-0.62, 0.62); H3.muskHead(ctx, { expr: e, wind: 0.5, dmg: i === 5 ? 1 : 0, mo: e === 'serious' ? 0.6 : 0 }, 1); ctx.restore(); }); return; }
  if (opt.faces6) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = lg(ctx, 0, 0, 0, H, [[0, '#1a1f4a'], [1, '#3a1d4a']]); ctx.fillRect(0, 0, W, H);
    ctx.save(); ctx.translate(290, 300); ctx.scale(1.25, 1.25); ronaldoHead(ctx, { expr: 'smirk', wind: 0.3, rimC: 'rgba(110,200,255,.5)', bust: 1 }, 1); ctx.restore();
    ctx.save(); ctx.translate(800, 300); ctx.scale(-1.25, 1.25); muskHead(ctx, { expr: 'grin', wind: 0.3, rimC: 'rgba(255,160,80,.5)', bust: 1 }, 1); ctx.restore();
    const ex = ['serious', 'angry', 'shout', 'yell', 'pain', 'shock', 'pant', 'grin'];
    ex.forEach((e, i) => { const x = i % 4, y = Math.floor(i / 4); ctx.save(); ctx.translate(140 + x * 260, 1060 + y * 230); ctx.scale(0.7, 0.7); ronaldoHead(ctx, { expr: e, wind: 0.4, dmg: e === 'pain' ? 1 : 0, eyeGlow: e === 'yell' ? 0.8 : 0 }, 1); ctx.restore();
      ctx.save(); ctx.translate(140 + x * 260, 1530 + y * 230); ctx.scale(-0.7, 0.7); ctx.translate(-60, 0); muskHead(ctx, { expr: e, wind: 0.4, dmg: e === 'pain' ? 1 : 0, eyeGlow: e === 'yell' ? 0.8 : 0 }, 1); ctx.restore(); }); return; }
  if (opt.heads) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#1b1d2e'; ctx.fillRect(0, 0, W, H); const ex = ['serious', 'angry', 'yell', 'smirk', 'pain', 'shock'];
    ex.forEach((e, i) => { ctx.save(); ctx.translate(270, 170 + i * 310); ctx.scale(1.15, 1.15); ronaldoHead(ctx, { expr: e, eyeGlow: i == 0 ? 0.6 : 0, wind: 0.5 }, 1); ctx.restore();
      ctx.save(); ctx.translate(800, 170 + i * 310); ctx.scale(-1.15, 1.15); muskHead(ctx, { expr: e, eyeGlow: i == 0 ? 0.4 : 0, wind: 0.5 }, 1); ctx.restore(); }); return; }
  const t = opt.t || 31.37;
  const z = opt.z || 1.85, cam = { x: opt.cx || 0, y: opt.cy || -230, z, rot: 0, q: 0 };
  const M = new DOMMatrix().translate(AX, AY).scale(z, z).translate(-cam.x, -cam.y);
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  // ---------- sky & city ----------
  drawCity(ctx, cam, t, { decals: [], tints: [['255,80,30', 0.25], ['40,150,255', 0.2]], fires: 0.8, quake: 0 });
  const gy = (0 - cam.y) * z + AY;
  // split-colour atmosphere: fire from the left, cyan tech glow from the right
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  ctx.fillStyle = lg(ctx, 0, 0, W, 0, [[0, 'rgba(255,90,20,.42)'], [0.42, 'rgba(255,70,20,.08)'], [0.58, 'rgba(30,140,255,.08)'], [1, 'rgba(30,170,255,.40)']]); ctx.fillRect(0, 0, W, gy);
  glow(ctx, -60, gy - 200, 900, '255,90,20', 0.35); glow(ctx, W + 60, gy - 200, 900, '20,150,255', 0.32);
  ctx.restore();
  // dark smoke bank above the skyline for depth/contrast
  for (let i = 0; i < 18; i++) { const x = hash(i * 3) * W * 1.2 - 60, y = 180 + hash(i * 5) * 420, r = 160 + hash(i) * 200; ctx.fillStyle = rg(ctx, x, y, 0, r, [[0, 'rgba(10,6,14,.42)'], [1, 'rgba(10,6,14,0)']]); ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill(); }
  // god rays from the clash point
  const clash = [0, opt.clashY || -300], cs = [AX + (clash[0] - cam.x) * z, AY + (clash[1] - cam.y) * z];
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (let i = 0; i < 16; i++) { const a = -Math.PI / 2 + (hash(i + 2) - 0.5) * 2.6, L = 1400, w = 0.02 + hash(i) * 0.05; const c = Math.cos(a) < 0 ? '255,140,60' : '90,200,255';
    ctx.fillStyle = lg(ctx, cs[0], cs[1], cs[0] + Math.cos(a) * L, cs[1] + Math.sin(a) * L, [[0, `rgba(${c},.07)`], [1, `rgba(${c},0)`]]); ctx.beginPath(); ctx.moveTo(cs[0], cs[1]); ctx.lineTo(cs[0] + Math.cos(a - w) * L, cs[1] + Math.sin(a - w) * L); ctx.lineTo(cs[0] + Math.cos(a + w) * L, cs[1] + Math.sin(a + w) * L); ctx.closePath(); ctx.fill(); }
  ctx.restore();
  // ---------- world ----------
  ctx.setTransform(M);
  const rP = Object.assign({ lean: 2, hd: -6, hF: [58, 46], hB: [66, 36], fF: [118, 124], fB: [-88, 184], bend: -8, tw: 0 }, opt.rP || {});
  const mP = Object.assign({ lean: -5, hd: -8, hF: [112, 40], hB: [-14, 104], fF: [70, 182], fB: [-64, 184], bend: -5 }, opt.mP || {});
  const rx = -(opt.sep || 185), mx = opt.sep || 185;
  const rJ = solve({ x: rx, y: -184, fc: 1, P: rP }), mJ = solve({ x: mx, y: groundHip(mP), fc: -1, P: mP });
  // ground light pools
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.translate(0, 60); ctx.scale(1, 0.2);
  glow(ctx, rx, 0, 560, GOLD, 0.2); glow(ctx, mx, 0, 560, CYAN, 0.18); glow(ctx, 0, 0, 200, '255,255,240', 0.15); ctx.restore();
  // darken the near ground so the glowing cracks carry the light
  ctx.fillStyle = lg(ctx, 0, 30, 0, 700, [[0, 'rgba(4,4,10,0)'], [0.35, 'rgba(4,4,10,.35)'], [1, 'rgba(4,4,10,.75)']]); ctx.fillRect(cam.x - 1200, 30, 2400, 900);
  // craters + fissures
  F.crater(ctx, rx, 1, 0.8, 3, GOLD, 0.9); F.crater(ctx, mx, 1, 0.8, 4, CYAN, 0.9);
  F.fissures(ctx, rx, 2, 1.25, 11, GOLD, 9, 0.35, 4, { heat: 1, len: 560, w: 2.2, flat: 0.6 });
  F.fissures(ctx, mx, 2, 1.25, 23, CYAN, 9, 0.35, 4, { heat: 1, len: 560, w: 2.2, flat: 0.6 });
  
  // levitating rocks
  F.rocks(ctx, rx - 60, 1.6, 1.0, 5, 16, 'lift', GOLD, 700, 9, [0, -300, '120,210,255']);
  F.rocks(ctx, mx + 60, 1.6, 1.0, 8, 16, 'lift', CYAN, 700, 9, [0, -300, '255,170,80']);
  // contact shadows
  for (const J of [rJ, mJ]) for (const f of [J.fF, J.fB]) { ctx.fillStyle = rg(ctx, f[0], 14, 0, 70, [[0, 'rgba(0,0,0,.75)'], [1, 'rgba(0,0,0,0)']]); ctx.save(); ctx.translate(f[0], 14); ctx.scale(1, 0.25); ctx.beginPath(); ctx.arc(0, 0, 70, 0, TAU); ctx.restore(); ctx.fill(); }
  // auras (blurred) + flame tongues behind bodies
  soft(ctx, M, (o) => { F.aura(o, rJ, t, 0.7, '255,120,20', 1.2); F.aura(o, mJ, t, 0.7, '40,160,255', 1.2); glow(o, rJ.Sp[0], rJ.Sp[1], 380, '255,120,20', 0.3); glow(o, mJ.Sp[0], mJ.Sp[1], 380, '30,160,255', 0.3); glow(o, clash[0], clash[1], 300, '255,255,255', 0.2); });
  F.flameAura(ctx, rJ, t, 0.8, 'gold', 1, 1.0); F.flameAura(ctx, mJ, t, 0.75, 'cyan', 2, 1.0);
  // Ronaldo's burning ball at his feet
  F.football(ctx, rx + 124, -26, 26, 1.1, 1, 0);
  { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, rx + 124, -30, 140, '255,150,40', 0.8); ctx.restore(); F.flameAura(ctx, { H: [rx + 124, -20], Sp: [rx + 124, -26], Sh: [rx + 124, -30], Hd: [rx + 124, -26], eF: [rx + 140, -20], eB: [rx + 160, -20], kF: [rx + 124, -20], kB: [rx + 124, -20], hF: [rx + 124, -20], hB: [rx + 124, -20], fF: [rx + 124, -20], fB: [rx + 124, -20] }, t, 0.7, 'gold', 4, 0.3); }
  // fighters
  setShade([0.15, 1]);
  const rSt = { who: 'G', expr: opt.rex || 'serious', eyeGlow: opt.rg != null ? opt.rg : 0.6, hand: 'fist', rim: '120,215,255', rimA: 1, rimC: 'rgba(110,210,255,.9)', wind: 1.3, vel: [0, 0], lag: [0, 0] };
  const mSt = { who: 'E', expr: opt.mex || 'smirk', eyeGlow: opt.mg != null ? opt.mg : 0.3, xglow: 0.9, hand: 'palm', rim: '255,160,70', rimA: 1, rimC: 'rgba(255,160,70,.9)', wind: 1.0, vel: [0, 0], lag: [0, 0] };
  litFighter(ctx, M, rJ, rSt, t, [{ p: [clash[0], clash[1]], r: 560, rgb: '255,235,210', a: 0.18 }, { p: [mx + 100, -300], r: 700, rgb: '40,160,255', a: 0.16 }, { p: [rx - 60, 40], r: 380, rgb: '255,110,20', a: 0.28 }], 0.32);
  litFighter(ctx, M, mJ, mSt, t, [{ p: [clash[0], clash[1]], r: 520, rgb: '200,230,255', a: 0.05 }, { p: [rx - 100, -300], r: 700, rgb: '255,110,20', a: 0.16 }, { p: [mx + 60, 40], r: 380, rgb: '30,150,255', a: 0.28 }], 0.32);
  // Musk's plasma orb hovering over the open palm
  F.plasmaOrb(ctx, mJ.hF[0] - 18, mJ.hF[1] - 44, 32, t, 1);
  // clash seam: the two energies meet in the middle -> thin hot vertical seam + ring + sparks
  { const c = clash; ctx.save(); ctx.globalCompositeOperation = 'lighter';
    glow(ctx, c[0] - 40, c[1], 220, '255,140,40', 0.4); glow(ctx, c[0] + 40, c[1], 220, '40,170,255', 0.4); glow(ctx, c[0], c[1], 46, '255,255,255', 0.8);
    ctx.restore(); F.sparks(ctx, c[0], c[1], 0.11, 22, 9, '255,230,190', 1000, 500, 0.9, 0); }
  // low drifting smoke on the ground
  F.groundSmoke(ctx, 3, [[0, rx - 420, 1.0], [0, mx + 420, 1.0]], cam, '22,18,30');
  // ---------- screen space ----------
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  { ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < 22; i++) { const u = i / 21, x = lerp(520, 1060, u), y = lerp(300, 150, u) + Math.sin(u * 3) * 8; glow(ctx, x, y, 10, '170,230,255', 0.5); ctx.fillStyle = 'rgba(230,248,255,.9)'; ctx.fillRect(x - 1.5, y - 1.5, 3, 3); } ctx.restore(); }
  F.embers(ctx, t, 70, '255,160,50', 0.9, 3); F.embers(ctx, t + 4, 50, '110,220,255', 0.8, 9);
  F.ash(ctx, t, 0.7, cam, 80);
  bloom(ctx, 0.32);
  // foreground rubble (depth layer, out of focus dark lumps with a warm/cool rim)
  { const R = rng(77); for (let i = 0; i < 9; i++) { const x = (i + R() * 0.6) / 9 * W * 1.1 - 40, s = 40 + R() * 70, y = H - 10 - R() * 50; const pts = []; for (let k = 0; k <= 6; k++) { const a = Math.PI + k / 6 * Math.PI; pts.push([x + Math.cos(a) * s * (1.2 + R() * 0.5), y + Math.sin(a) * s * (0.5 + R() * 0.4)]); }
    ctx.beginPath(); pts.forEach((p, k) => k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.lineTo(x + s * 1.6, H + 20); ctx.lineTo(x - s * 1.6, H + 20); ctx.closePath(); ctx.fillStyle = '#050508'; ctx.fill();
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = x < W / 2 ? 'rgba(255,130,40,.45)' : 'rgba(60,180,255,.45)'; ctx.lineWidth = 2.5; ctx.beginPath(); pts.slice(1, 5).forEach((p, k) => k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke(); ctx.restore(); } }
  // grade: vignette + slight teal/orange split + grain
  ctx.fillStyle = rg(ctx, W / 2, H * 0.55, H * 0.3, H * 0.75, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,10,.72)']]); ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = lg(ctx, 0, 0, 0, H, [[0, 'rgba(0,0,0,.35)'], [0.18, 'rgba(0,0,0,0)'], [0.85, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,0,.5)']]); ctx.fillRect(0, 0, W, H);
  { const R = rng(5); ctx.globalAlpha = 0.05; for (let i = 0; i < 9000; i++) { ctx.fillStyle = R() < 0.5 ? '#fff' : '#000'; ctx.fillRect(R() * W, R() * H, 2, 2); } ctx.globalAlpha = 1; }
}
