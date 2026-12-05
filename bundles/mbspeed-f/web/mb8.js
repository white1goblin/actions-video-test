// MrBeast vs IShowSpeed props (flat cartoon, bold ink) — world-space unless noted
import { W, H, TAU, clamp, lerp, hash, rng, EASE, rg, lg, glow, INK, add, sub, mul, norm, mix, sstep } from './core.js';
import * as F from './fx.js';
import * as $ from './money6.js';
const ink = (ctx, w) => { ctx.lineWidth = w; ctx.strokeStyle = INK; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke(); };
const rr = (ctx, x, y, w, h, r) => { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); };

// ---------- sound-wave bark: red ")))" arcs racing out of the mouth ----------
export function barkWave(ctx, p, ang, age, s = 1, n = 6, dur = 0.7, rgb = '255,40,30') {
  if (age < 0 || age > dur + n * 0.06) return; ctx.save(); ctx.lineCap = 'round';
  for (let i = 0; i < n; i++) { const a = age - i * 0.055; if (a < 0 || a > dur) continue; const u = a / dur, r = (40 + u * 1500) * s, al = (1 - u) * (1 - u), span = 0.62 - u * 0.15, a0 = ang;
    ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = `rgba(${rgb},${0.5 * al})`; ctx.lineWidth = (60 - u * 30) * s; ctx.beginPath(); ctx.arc(p[0], p[1], r, a0 - span, a0 + span); ctx.stroke();
    ctx.globalCompositeOperation = 'source-over'; ctx.strokeStyle = `rgba(20,0,0,${0.8 * al})`; ctx.lineWidth = (22 - u * 10) * s; ctx.beginPath(); ctx.arc(p[0], p[1], r, a0 - span, a0 + span); ctx.stroke();
    ctx.strokeStyle = `rgba(255,${120 + 100 * (1 - u)},${100 * (1 - u)},${al})`; ctx.lineWidth = (13 - u * 6) * s; ctx.beginPath(); ctx.arc(p[0], p[1], r, a0 - span, a0 + span); ctx.stroke();
    ctx.strokeStyle = `rgba(255,255,240,${al})`; ctx.lineWidth = 4 * s; ctx.beginPath(); ctx.arc(p[0], p[1], r, a0 - span * 0.8, a0 + span * 0.8); ctx.stroke(); }
  if (age < 0.25) { ctx.globalCompositeOperation = 'lighter'; glow(ctx, p[0], p[1], 220 * s, rgb, 0.8 * (1 - age / 0.25)); }
  ctx.restore();
}
// ---------- giant robot doll (red light / green light), stands at x, feet at y=0 ----------
// face: 0 = back of the head toward us, 1 = facing us. eye: red glow 0..1. headOff: [dx,dy,rot] after it is blown off (null = attached)
export function robotDoll(ctx, x, s, rise, face, eye, t, headOff = null, broken = 0) {
  ctx.save(); ctx.translate(x, (1 - EASE.oo(clamp(rise, 0, 1))) * 1700 * s); ctx.scale(s, s);
  const skin = '#f2d0b0', skinS = '#d7a98a', dress = '#f08a24', dressS = '#c4621a', shirt = '#f6d33c', shirtS = '#d6a91e', hair = '#151018';
  const shake = broken > 0 ? Math.sin(t * 60) * 6 * broken : 0; ctx.translate(shake, 0); ctx.rotate(broken * 0.25 * clamp(broken * 2 - 1, 0, 1));
  // legs + shoes
  for (const lx of [-70, 70]) { ctx.beginPath(); ctx.roundRect(lx - 26, -330, 52, 300, 24); ctx.fillStyle = skin; ctx.fill(); ink(ctx, 9);
    ctx.beginPath(); ctx.roundRect(lx - 28, -150, 56, 120, 18); ctx.fillStyle = '#ffffff'; ctx.fill(); ink(ctx, 8);
    ctx.beginPath(); ctx.ellipse(lx + 8, -24, 58, 30, 0, 0, TAU); ctx.fillStyle = '#16141c'; ctx.fill(); ink(ctx, 8); }
  // dress (trapezoid) over a yellow shirt
  ctx.beginPath(); ctx.moveTo(-120, -900); ctx.lineTo(120, -900); ctx.lineTo(240, -300); ctx.quadraticCurveTo(0, -270, -240, -300); ctx.closePath(); ctx.fillStyle = dress; ctx.fill(); ink(ctx, 10);
  ctx.save(); ctx.clip(); ctx.fillStyle = dressS; ctx.fillRect(40, -1000, 300, 800); ctx.restore();
  ctx.beginPath(); ctx.moveTo(-130, -1080); ctx.lineTo(130, -1080); ctx.lineTo(150, -900); ctx.lineTo(-150, -900); ctx.closePath(); ctx.fillStyle = shirt; ctx.fill(); ink(ctx, 10);
  for (const sx of [-1, 1]) { ctx.beginPath(); ctx.roundRect(sx * 112 - 24, -1060, 48, 120, 18); ctx.fillStyle = dress; ctx.fill(); ink(ctx, 8); }
  // arms
  for (const sx of [-1, 1]) { ctx.beginPath(); ctx.roundRect(sx * 150 - 26, -1070, 52, 420, 26); ctx.fillStyle = shirt; ctx.fill(); ink(ctx, 9); ctx.fillStyle = shirtS; ctx.fillRect(sx * 150 + (sx > 0 ? 4 : -22), -1060, 18, 380);
    ctx.beginPath(); ctx.ellipse(sx * 150, -630, 34, 40, 0, 0, TAU); ctx.fillStyle = skin; ctx.fill(); ink(ctx, 8); }
  ctx.beginPath(); ctx.ellipse(0, -1085, 70, 26, 0, 0, TAU); ctx.fillStyle = '#ffffff'; ctx.fill(); ink(ctx, 8); // collar
  ctx.restore();
  // head
  ctx.save(); ctx.translate(x, (1 - EASE.oo(clamp(rise, 0, 1))) * 1700 * s); ctx.scale(s, s); ctx.translate(shake, 0);
  let hx = 0, hy = -1270, hr = 0; if (headOff) { hx += headOff[0]; hy += headOff[1]; hr = headOff[2]; }
  ctx.translate(hx, hy); ctx.rotate(hr);
  const fs = Math.cos((1 - clamp(face, 0, 1)) * Math.PI); // -1 back .. 1 front
  const sx = Math.max(0.15, Math.abs(fs));
  // pigtails
  for (const d of [-1, 1]) { ctx.beginPath(); ctx.ellipse(d * 200, 40, 50, 80, d * 0.3, 0, TAU); ctx.fillStyle = hair; ctx.fill(); ink(ctx, 8); }
  ctx.beginPath(); ctx.arc(0, 0, 200, 0, TAU); ctx.fillStyle = fs > 0 ? skin : hair; ctx.fill(); ink(ctx, 11);
  if (fs > 0) { ctx.save(); ctx.scale(sx, 1);
    // bob fringe
    ctx.beginPath(); ctx.moveTo(-205, 30); ctx.bezierCurveTo(-220, -240, 220, -240, 205, 30); ctx.lineTo(170, 20); ctx.quadraticCurveTo(160, -70, 110, -80); ctx.lineTo(-110, -80); ctx.quadraticCurveTo(-160, -70, -170, 20); ctx.closePath(); ctx.fillStyle = hair; ctx.fill(); ink(ctx, 9);
    ctx.fillStyle = skinS; ctx.beginPath(); ctx.ellipse(0, 150, 120, 30, 0, 0, Math.PI); ctx.fill();
    for (const ex of [-70, 70]) { ctx.beginPath(); ctx.ellipse(ex, 10, 30, 26, 0, 0, TAU); ctx.fillStyle = eye > 0.2 ? `rgb(255,${60 - 60 * eye},${40 - 40 * eye})` : '#141018'; ctx.fill(); ink(ctx, 6);
      ctx.fillStyle = '#ffffff'; ctx.beginPath(); ctx.arc(ex - 9, 0, 8, 0, TAU); ctx.fill();
      if (eye > 0.05) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, ex, 10, 120, '255,30,20', 0.9 * eye); ctx.restore(); } }
    ctx.fillStyle = 'rgba(230,110,110,.45)'; for (const ex of [-110, 110]) { ctx.beginPath(); ctx.ellipse(ex, 70, 34, 18, 0, 0, TAU); ctx.fill(); }
    ctx.beginPath(); ctx.moveTo(-28, 100); ctx.quadraticCurveTo(0, 118, 28, 100); ink(ctx, 6);
    ctx.restore(); }
  else { ctx.strokeStyle = 'rgba(80,70,100,.6)'; ctx.lineWidth = 5; for (let i = 0; i < 8; i++) { ctx.beginPath(); ctx.moveTo(-150 + i * 40, -150); ctx.quadraticCurveTo(-140 + i * 40, 0, -150 + i * 42, 170); ctx.stroke(); } }
  if (headOff) { ctx.fillStyle = '#2a2a33'; ctx.beginPath(); ctx.ellipse(0, 200, 60, 20, 0, 0, TAU); ctx.fill(); }
  ctx.restore();
}
export const dollEyes = (x, s, rise) => { const y = (1 - EASE.oo(clamp(rise, 0, 1))) * 1700 * s; return [[x - 70 * s, y - 1260 * s], [x + 70 * s, y - 1260 * s]]; };
// ---------- laser beam ----------
export function laser(ctx, a, b, t, w = 1, al = 1) { if (al <= 0) return; ctx.save(); ctx.lineCap = 'round'; ctx.globalCompositeOperation = 'lighter';
  for (const [lw, c, aa] of [[60, '255,20,20', 0.18], [26, '255,40,30', 0.45], [10, '255,120,100', 0.85], [3.5, '255,255,245', 1]]) { ctx.strokeStyle = `rgba(${c},${aa * al})`; ctx.lineWidth = lw * w * (1 + 0.08 * Math.sin(t * 50)); ctx.beginPath(); ctx.moveTo(...a); ctx.lineTo(...b); ctx.stroke(); }
  glow(ctx, b[0], b[1], 90 * w, '255,40,20', 0.8 * al); glow(ctx, a[0], a[1], 60 * w, '255,40,20', 0.8 * al); ctx.restore(); }
// ---------- briefcase of cash ----------
export function briefcase(ctx, p, s, open, t, rot = 0, a = 1) { if (a <= 0.01) return; ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(rot); ctx.scale(s, s); ctx.globalAlpha *= a;
  const o = clamp(open, 0, 1);
  if (o > 0.05) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 0, -40, 170, '255,220,90', 0.55 * o); ctx.restore(); }
  // lid (opens upward around the back hinge)
  ctx.save(); ctx.translate(0, -30); ctx.scale(1, lerp(1, -0.85, o)); rr(ctx, -80, -50, 160, 50, 10); ctx.fillStyle = '#2b2d36'; ctx.fill(); ink(ctx, 7); ctx.restore();
  // body
  rr(ctx, -80, -30, 160, 70, 10); ctx.fillStyle = '#1c1e26'; ctx.fill(); ink(ctx, 7);
  if (o > 0.05) { ctx.save(); rr(ctx, -72, -26, 144, 34, 6); ctx.clip(); ctx.fillStyle = '#6fd27c'; ctx.fillRect(-80, -30, 160, 40);
      ctx.strokeStyle = 'rgba(10,80,30,.7)'; ctx.lineWidth = 3; for (let i = -3; i <= 3; i++) { ctx.beginPath(); ctx.moveTo(i * 22, -30); ctx.lineTo(i * 22, 10); ctx.stroke(); }
      ctx.fillStyle = 'rgba(255,255,255,.6)'; for (let i = -3; i < 3; i++) ctx.fillRect(i * 22 + 4, -22, 12, 4); ctx.restore(); }
  ctx.fillStyle = '#c9ccd6'; ctx.fillRect(-12, -36, 24, 10); rr(ctx, -30, 40, 60, 12, 6); ctx.fillStyle = '#8d909c'; ctx.fill();
  ctx.restore(); }
// ---------- giant chocolate bar (wrapper bottom, bitten chocolate top) ----------
export function feastBar(ctx, p, s, rot, bites, t, a = 1) { if (a <= 0.01) return; ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(rot); ctx.scale(s, s); ctx.globalAlpha *= a;
  const top = -150 + bites * 34; // eaten from the top
  ctx.beginPath(); ctx.moveTo(-42, 10); ctx.lineTo(-42, top + 8); for (let i = 0; i <= 6; i++) ctx.lineTo(-42 + i * 14, top + (i % 2 ? 10 : -2) * (bites > 0 ? 1 : 0)); ctx.lineTo(42, 10); ctx.closePath(); ctx.fillStyle = '#5a2e18'; ctx.fill(); ink(ctx, 6);
  ctx.save(); ctx.clip(); ctx.strokeStyle = 'rgba(30,12,4,.7)'; ctx.lineWidth = 3; for (let y = -150; y < 10; y += 32) { ctx.beginPath(); ctx.moveTo(-42, y); ctx.lineTo(42, y); ctx.stroke(); } ctx.beginPath(); ctx.moveTo(0, -150); ctx.lineTo(0, 10); ctx.stroke();
  ctx.fillStyle = 'rgba(255,200,160,.25)'; ctx.fillRect(-36, -150, 10, 160); ctx.restore();
  rr(ctx, -48, -10, 96, 130, 8); ctx.fillStyle = '#2f7ff0'; ctx.fill(); ink(ctx, 6);
  ctx.save(); rr(ctx, -48, -10, 96, 130, 8); ctx.clip(); ctx.fillStyle = '#ff9a1f'; ctx.beginPath(); ctx.ellipse(0, 70, 70, 26, -0.3, 0, TAU); ctx.fill(); ctx.fillStyle = 'rgba(0,0,0,.18)'; ctx.fillRect(18, -10, 30, 130); ctx.restore();
  ctx.save(); ctx.translate(0, 40); ctx.rotate(-Math.PI / 2); ctx.font = '22px MB'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineWidth = 5; ctx.strokeStyle = INK; ctx.strokeText('FEASTABLES', 0, 0); ctx.fillStyle = '#ffffff'; ctx.fillText('FEASTABLES', 0, 0); ctx.restore();
  ctx.restore(); }
export function crumbs(ctx, p, age, seed = 3) { if (age < 0 || age > 0.8) return; const Rn = rng(seed); ctx.save(); for (let i = 0; i < 14; i++) { const an = -Math.PI / 2 + (Rn() - 0.5) * 2.4, sp = 200 + Rn() * 400, x = p[0] + Math.cos(an) * sp * age, y = p[1] + Math.sin(an) * sp * age + 900 * age * age, s = 5 + Rn() * 8;
  ctx.globalAlpha = 1 - age / 0.8; ctx.fillStyle = '#4a2410'; ctx.beginPath(); ctx.rect(x - s / 2, y - s / 2, s, s); ctx.fill(); ink(ctx, 2); } ctx.restore(); }
// ---------- lambo (yellow wedge supercar, convertible), x = centre, wheels on y=0, facing fc ----------
export function lambo(ctx, x, s, fc, t, spin, a = 1, glowA = 0) { if (a <= 0.01) return; ctx.save(); ctx.translate(x, 0); ctx.scale(s * fc, s); ctx.globalAlpha *= a;
  if (glowA > 0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 0, -60, 420, '255,210,80', 0.6 * glowA); ctx.restore(); }
  ctx.fillStyle = 'rgba(0,0,0,.35)'; ctx.beginPath(); ctx.ellipse(0, 6, 300, 22, 0, 0, TAU); ctx.fill();
  const body = () => { ctx.beginPath(); ctx.moveTo(-290, -40); ctx.lineTo(-280, -95); ctx.lineTo(-170, -108); ctx.lineTo(-60, -118); ctx.lineTo(60, -112); ctx.lineTo(250, -70); ctx.lineTo(300, -52); ctx.lineTo(298, -26); ctx.lineTo(-290, -22); ctx.closePath(); };
  body(); ctx.fillStyle = '#ffc61a'; ctx.fill(); ink(ctx, 7);
  ctx.save(); body(); ctx.clip(); ctx.fillStyle = '#d99a08'; ctx.fillRect(-320, -62, 640, 50); ctx.fillStyle = 'rgba(255,255,255,.5)'; ctx.beginPath(); ctx.moveTo(-250, -92); ctx.lineTo(240, -66); ctx.lineTo(240, -60); ctx.lineTo(-250, -86); ctx.fill();
  ctx.fillStyle = '#20222c'; ctx.beginPath(); ctx.moveTo(-60, -74); ctx.lineTo(-10, -46); ctx.lineTo(80, -46); ctx.lineTo(60, -74); ctx.fill(); ctx.restore();
  // windshield (convertible frame)
  ctx.beginPath(); ctx.moveTo(30, -112); ctx.lineTo(-10, -170); ctx.lineWidth = 12; ctx.strokeStyle = INK; ctx.stroke(); ctx.lineWidth = 6; ctx.strokeStyle = '#9fd8ff'; ctx.stroke();
  // lights
  ctx.fillStyle = '#fffbe0'; ctx.beginPath(); ctx.moveTo(250, -66); ctx.lineTo(296, -52); ctx.lineTo(290, -44); ctx.lineTo(244, -58); ctx.fill(); ink(ctx, 3);
  ctx.fillStyle = '#ff2a2a'; ctx.fillRect(-292, -80, 14, 24); ink(ctx, 3);
  for (const wx of [-180, 190]) { ctx.save(); ctx.translate(wx, -30); ctx.beginPath(); ctx.arc(0, 0, 46, 0, TAU); ctx.fillStyle = '#121218'; ctx.fill(); ink(ctx, 6); ctx.rotate(spin); ctx.strokeStyle = '#c8ccd8'; ctx.lineWidth = 6; for (let i = 0; i < 5; i++) { ctx.rotate(TAU / 5); ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, 26); ctx.stroke(); } ctx.beginPath(); ctx.arc(0, 0, 28, 0, TAU); ctx.lineWidth = 4; ctx.stroke(); ctx.restore(); }
  ctx.restore(); }
// ---------- shopping cart ----------
export function cart(ctx, x, s, fc, t, spin, fire = 0) { ctx.save(); ctx.translate(x, 0); ctx.scale(s * fc, s);
  if (fire > 0) { for (let i = 0; i < 3; i++) F.fireBall(ctx, -150 - i * 40, -40 - i * 18, 40 - i * 8, t + i, -1, 0, fire * (1 - i * 0.25)); }
  const bask = () => { ctx.beginPath(); ctx.moveTo(-120, -230); ctx.lineTo(120, -230); ctx.lineTo(95, -80); ctx.lineTo(-100, -80); ctx.closePath(); };
  ctx.save(); bask(); ctx.clip(); ctx.fillStyle = 'rgba(180,190,210,.12)'; ctx.fillRect(-130, -240, 260, 170); ctx.strokeStyle = 'rgba(210,220,235,.85)'; ctx.lineWidth = 3;
  for (let i = -120; i <= 120; i += 22) { ctx.beginPath(); ctx.moveTo(i, -240); ctx.lineTo(i * 0.85, -70); ctx.stroke(); } for (let y = -230; y <= -80; y += 22) { ctx.beginPath(); ctx.moveTo(-130, y); ctx.lineTo(130, y); ctx.stroke(); } ctx.restore();
  bask(); ink(ctx, 7); bask(); ctx.lineWidth = 3; ctx.strokeStyle = '#dfe6f2'; ctx.stroke();
  ctx.beginPath(); ctx.moveTo(-120, -230); ctx.lineTo(-168, -262); ctx.lineWidth = 9; ctx.strokeStyle = INK; ctx.stroke(); ctx.lineWidth = 4; ctx.strokeStyle = '#dfe6f2'; ctx.stroke();
  ctx.beginPath(); ctx.moveTo(-176, -268); ctx.lineTo(-160, -256); ctx.lineWidth = 14; ctx.strokeStyle = INK; ctx.stroke(); ctx.lineWidth = 8; ctx.strokeStyle = '#e0182d'; ctx.stroke();
  ctx.beginPath(); ctx.moveTo(-100, -80); ctx.lineTo(-90, -26); ctx.moveTo(95, -80); ctx.lineTo(86, -26); ctx.moveTo(-96, -50); ctx.lineTo(90, -50); ctx.lineWidth = 8; ctx.strokeStyle = INK; ctx.stroke(); ctx.lineWidth = 3.5; ctx.strokeStyle = '#dfe6f2'; ctx.stroke();
  for (const wx of [-90, 86]) { ctx.save(); ctx.translate(wx, -14); ctx.beginPath(); ctx.arc(0, 0, 14, 0, TAU); ctx.fillStyle = '#1a1a22'; ctx.fill(); ink(ctx, 4); ctx.rotate(spin); ctx.fillStyle = '#9aa0ae'; ctx.fillRect(-2, -10, 4, 20); ctx.restore(); }
  ctx.restore(); }
// ---------- giant check ----------
export function bigCheck(ctx, p, s, rot, a = 1) { if (a <= 0.01) return; ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(rot); ctx.scale(s, s); ctx.globalAlpha *= a;
  rr(ctx, -170, -70, 340, 140, 10); ctx.fillStyle = '#f7fbf2'; ctx.fill(); ink(ctx, 7);
  ctx.save(); rr(ctx, -170, -70, 340, 140, 10); ctx.clip(); ctx.fillStyle = '#bfe9c3'; ctx.fillRect(-170, -70, 340, 26); ctx.restore();
  ctx.textBaseline = 'middle'; ctx.textAlign = 'left'; ctx.font = '15px MB'; ctx.fillStyle = '#245c2c'; ctx.fillText('PAY TO: ISHOWSPEED', -156, -57);
  ctx.textAlign = 'center'; ctx.font = '50px MB'; ctx.lineWidth = 6; ctx.strokeStyle = INK; ctx.strokeText('$1,000,000', 0, 6); ctx.fillStyle = '#1f9c3a'; ctx.fillText('$1,000,000', 0, 6);
  ctx.beginPath(); ctx.moveTo(20, 48); ctx.bezierCurveTo(50, 30, 60, 60, 90, 40); ctx.bezierCurveTo(110, 30, 120, 56, 150, 42); ctx.lineWidth = 3; ctx.strokeStyle = '#1b2a6b'; ctx.stroke();
  ctx.font = '13px MB'; ctx.textAlign = 'left'; ctx.fillStyle = '#556'; ctx.fillText('MRBEAST', -156, 50);
  ctx.restore(); }
// ---------- Portugal-style #7 jersey prop ----------
export function jersey(ctx, p, s, rot, a = 1) { if (a <= 0.01) return; ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(rot); ctx.scale(s, s); ctx.globalAlpha *= a;
  const sh = () => { ctx.beginPath(); ctx.moveTo(-40, -70); ctx.lineTo(-90, -46); ctx.lineTo(-118, 0); ctx.lineTo(-84, 22); ctx.lineTo(-64, -6); ctx.lineTo(-62, 80); ctx.lineTo(62, 80); ctx.lineTo(64, -6); ctx.lineTo(84, 22); ctx.lineTo(118, 0); ctx.lineTo(90, -46); ctx.lineTo(40, -70); ctx.quadraticCurveTo(0, -44, -40, -70); ctx.closePath(); };
  sh(); ctx.fillStyle = '#d4162d'; ctx.fill(); ink(ctx, 7);
  ctx.save(); sh(); ctx.clip(); ctx.fillStyle = '#8e0a1c'; ctx.fillRect(20, -80, 120, 170); ctx.restore();
  ctx.beginPath(); ctx.moveTo(-40, -70); ctx.quadraticCurveTo(0, -44, 40, -70); ctx.lineWidth = 8; ctx.strokeStyle = '#0f8a46'; ctx.stroke();
  ctx.font = '70px MB'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineWidth = 7; ctx.strokeStyle = INK; ctx.strokeText('7', 0, 18); ctx.fillStyle = '#ffd96a'; ctx.fillText('7', 0, 18);
  ctx.restore(); }
// ---------- big red button on a pedestal (rises out of the ground) ----------
export function redButton(ctx, x, rise, press, t, a = 1) { if (rise <= 0.01) return; const h = 150 * EASE.oo(clamp(rise, 0, 1)); ctx.save(); ctx.globalAlpha *= a;
  ctx.save(); ctx.beginPath(); ctx.rect(x - 200, -400, 400, 400); ctx.clip();
  rr(ctx, x - 40, -h, 80, h + 10, 8); ctx.fillStyle = '#9aa0ae'; ctx.fill(); ink(ctx, 7); ctx.fillStyle = '#6c7280'; ctx.fillRect(x + 10, -h + 4, 26, h);
  rr(ctx, x - 58, -h - 18, 116, 24, 8); ctx.fillStyle = '#c3c8d2'; ctx.fill(); ink(ctx, 6);
  const py = -h - 18 + press * 14; ctx.beginPath(); ctx.ellipse(x, py, 46, 30, 0, Math.PI, 0); ctx.lineTo(x + 46, py + 4); ctx.lineTo(x - 46, py + 4); ctx.closePath(); ctx.fillStyle = '#e0182d'; ctx.fill(); ink(ctx, 6);
  ctx.fillStyle = 'rgba(255,255,255,.55)'; ctx.beginPath(); ctx.ellipse(x - 16, py - 16, 12, 6, -0.3, 0, TAU); ctx.fill();
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, x, py - 10, 110, '255,40,40', 0.45 + 0.25 * Math.sin(t * 12)); ctx.restore();
  ctx.restore(); ctx.restore(); }
// ---------- trapdoor / chocolate pit on the ground plane at x (centre y = 22) ----------
export const PIT = { rx: 175, ry: 34, cy: 24 };
export function pitClip(ctx, x) { ctx.beginPath(); ctx.rect(x - 4000, -6000, 8000, 6000 + PIT.cy); ctx.ellipse(x, PIT.cy, PIT.rx * 0.96, PIT.ry * 0.96, 0, 0, TAU); }
export function trapdoor(ctx, x, open, t) { if (open <= 0) return; const o = EASE.oo(clamp(open, 0, 1));
  ctx.save(); ctx.beginPath(); ctx.ellipse(x, PIT.cy, PIT.rx * o, PIT.ry * Math.min(1, o * 1.5), 0, 0, TAU); ctx.fillStyle = '#050307'; ctx.fill(); ink(ctx, 6); ctx.restore();
  // two flaps folding down (seen edge-on as thin hazard-striped slabs)
  for (const d of [-1, 1]) { ctx.save(); ctx.translate(x + d * PIT.rx * o, PIT.cy); const ang = d * (1 - o) * 0.0; ctx.rotate(ang); const w = 26, hgt = lerp(10, 120, o);
    ctx.beginPath(); ctx.rect(d > 0 ? 0 : -w, 0, w, hgt); ctx.fillStyle = '#ffd400'; ctx.fill(); ctx.save(); ctx.clip(); ctx.fillStyle = '#111'; for (let k = -2; k < 8; k++) { ctx.beginPath(); ctx.moveTo(-40, k * 30); ctx.lineTo(40, k * 30 - 30); ctx.lineTo(40, k * 30 - 15); ctx.lineTo(-40, k * 30 + 15); ctx.fill(); } ctx.restore(); ink(ctx, 4); ctx.restore(); }
}
export function chocoPit(ctx, x, t, a = 1) { if (a <= 0) return; ctx.save(); ctx.globalAlpha *= a;
  ctx.beginPath(); ctx.ellipse(x, PIT.cy, PIT.rx, PIT.ry, 0, 0, TAU); ctx.fillStyle = lg(ctx, 0, PIT.cy - PIT.ry, 0, PIT.cy + PIT.ry, [[0, '#2a1206'], [0.35, '#6b3416'], [1, '#8a4a22']]); ctx.fill(); ink(ctx, 7);
  ctx.save(); ctx.beginPath(); ctx.ellipse(x, PIT.cy, PIT.rx, PIT.ry, 0, 0, TAU); ctx.clip();
  ctx.strokeStyle = 'rgba(255,200,150,.35)'; ctx.lineWidth = 3; for (let i = 0; i < 4; i++) { const ph = (t * 0.7 + i / 4) % 1; ctx.beginPath(); ctx.ellipse(x, PIT.cy + 2, PIT.rx * (0.2 + ph * 0.9), PIT.ry * (0.2 + ph * 0.9), 0, Math.PI * 1.1, Math.PI * 1.9); ctx.globalAlpha = a * (1 - ph); ctx.stroke(); }
  ctx.restore(); ctx.restore(); }
export function chocoRing(ctx, x, y, t) { ctx.save(); ctx.beginPath(); ctx.ellipse(x, y, 78, 14 + Math.sin(t * 5) * 2, 0, 0, Math.PI); ctx.lineTo(x - 78, y); ctx.fillStyle = '#5c2a12'; ctx.fill(); ink(ctx, 5);
  ctx.beginPath(); ctx.ellipse(x, y, 78, 14 + Math.sin(t * 5) * 2, 0, Math.PI, TAU); ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(255,190,140,.5)'; ctx.stroke(); ctx.restore(); }
export function chocoSplash(ctx, x, y, age, s = 1, seed = 5) { if (age < 0 || age > 1.2) return; const Rn = rng(seed); ctx.save();
  for (let i = 0; i < 34; i++) { const an = -Math.PI / 2 + (Rn() - 0.5) * 1.8, sp = (500 + Rn() * 1100) * s, x1 = x + Math.cos(an) * sp * age, y1 = y + Math.sin(an) * sp * age + 1500 * age * age, r = (8 + Rn() * 16) * s;
    if (y1 > y + 40) continue; ctx.globalAlpha = 1 - age / 1.2; ctx.beginPath(); ctx.ellipse(x1, y1, r * 0.8, r * 1.2, an + Math.PI / 2, 0, TAU); ctx.fillStyle = Rn() < 0.3 ? '#8a4a22' : '#5c2a12'; ctx.fill(); ink(ctx, 3); }
  // central crown
  if (age < 0.6) { const h = Math.sin(age / 0.6 * Math.PI) * 220 * s; ctx.globalAlpha = 1; ctx.beginPath(); ctx.moveTo(x - 120 * s, y); for (let i = 0; i <= 8; i++) ctx.lineTo(x - 120 * s + i * 30 * s, y - h * (i % 2 ? 1 : 0.55) * (1 - Math.abs(i - 4) / 6)); ctx.lineTo(x + 120 * s, y); ctx.closePath(); ctx.fillStyle = '#6b3416'; ctx.fill(); ink(ctx, 5); }
  ctx.restore(); }
// ---------- cartoon bonk stars ----------
export function bonk(ctx, p, t, a = 1) { if (a <= 0) return; ctx.save(); ctx.globalAlpha *= a; for (let i = 0; i < 4; i++) { const an = t * 6 + i * TAU / 4, x = p[0] + Math.cos(an) * 70, y = p[1] + Math.sin(an) * 20;
  ctx.beginPath(); for (let k = 0; k < 10; k++) { const aa = k * Math.PI / 5 - Math.PI / 2, r = k % 2 ? 7 : 16; ctx.lineTo(x + Math.cos(aa) * r, y + Math.sin(aa) * r); } ctx.closePath(); ctx.fillStyle = '#ffe14a'; ctx.fill(); ink(ctx, 3); } ctx.restore(); }
// ---------- $1,000,000 counter (screen space, top-left), lead: -1 = MrBeast .. +1 = Speed ----------
export function counterHUD(ctx, lead, pulse, a, t, final = 0) { if (a <= 0.01) return; ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = a;
  const x = 54, y = 196, sc = 1 + pulse * 0.12; ctx.translate(x, y); ctx.scale(sc, sc); ctx.rotate(-0.03);
  ctx.font = '68px MB'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
  ctx.fillStyle = 'rgba(0,0,6,.85)'; ctx.fillText('$1,000,000', 4, 6); ctx.shadowColor = 'rgba(255,200,40,1)'; ctx.shadowBlur = 26; ctx.lineWidth = 13; ctx.strokeStyle = INK; ctx.strokeText('$1,000,000', 0, 0); ctx.shadowBlur = 0;
  ctx.fillStyle = lg(ctx, 0, -34, 0, 34, [[0, '#fffbe0'], [0.5, '#ffd34a'], [1, '#e09a10']]); ctx.fillText('$1,000,000', 0, 0);
  // tug bar
  const bw = 380, by = 58, mk = clamp((lead + 1) / 2, 0, 1) * bw;
  ctx.lineWidth = 12; ctx.strokeStyle = INK; ctx.beginPath(); ctx.moveTo(0, by); ctx.lineTo(bw, by); ctx.stroke();
  ctx.lineWidth = 7; ctx.strokeStyle = '#2a7de1'; ctx.beginPath(); ctx.moveTo(0, by); ctx.lineTo(mk, by); ctx.stroke(); ctx.strokeStyle = '#e8202f'; ctx.beginPath(); ctx.moveTo(mk, by); ctx.lineTo(bw, by); ctx.stroke();
  ctx.beginPath(); ctx.arc(mk, by, 15 + pulse * 6, 0, TAU); ctx.fillStyle = '#ffd34a'; ctx.fill(); ctx.lineWidth = 6; ctx.strokeStyle = INK; ctx.stroke();
  ctx.font = '13px MB'; ctx.fillStyle = INK; ctx.textAlign = 'center'; ctx.fillText('$', mk, by + 1);
  ctx.font = '28px MB'; ctx.lineWidth = 7;
  const lab = (s, xx, col, al) => { ctx.globalAlpha = a * al; ctx.textAlign = xx < bw / 2 ? 'left' : 'right'; ctx.strokeStyle = INK; ctx.strokeText(s, xx, by + 38); ctx.fillStyle = col; ctx.fillText(s, xx, by + 38); };
  lab('BEAST', 0, '#8fc4ff', lead < -0.05 ? 1 : 0.6); lab('SPEED', bw, '#ff8a8a', lead > 0.05 ? 1 : 0.6);
  ctx.restore(); }
