// v5 heads: fully code-drawn. Static planes (silhouette, hair masses, cel tone planes, ink contours) are vector
// point lists traced over the v4 reference art (heads5_data.js); eyes, brows, mouth, creases, glow, bruises, sweat
// are parametric Canvas2D paths, animated by expression parameters + lip-sync. A warp field (jaw rotation about the
// TMJ, hair wind) deforms the traced planes so the face moves with the features.
// Same head-local space as heads4: we draw in "sprite px" and map eye midpoint -> local (53,-3) at K=0.30.
import { TAU, clamp, lerp, glow, rg, hash } from './core.js';
import { HD } from './heads5_data.js';

const K = 0.30;
const ss = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const L2 = (a, b, u) => [lerp(a[0], b[0], u), lerp(a[1], b[1], u)];

// ---------------- per-person anatomy (sprite px) ----------------
const FACE = {
  R: {
    eye: [537, 502], cut: 1195,
    eyes: [
      { O: [380, 503], I: [499, 513], top: 27, bot: 10, apex: 0.5, c: [452, 500], r: 24, lash: 12, near: 1, nl: 0 },
      { O: [687, 500], I: [598, 515], top: 20, bot: 8, apex: 0.45, c: [643, 508], r: 19, lash: 10, near: 0, nl: 0 }],
    socket: 'rgba(110,50,30,.75)', teethH: 20,
    iris: ['#2a1408', '#6b3a18', '#a8692c'], sclera: '#f4ede3',
    brows: [
      { pts: [[316, 463], [365, 438], [425, 425], [488, 432], [528, 446], [550, 466]], th: [6, 20, 27, 30, 32, 26], tilt: [0, 0, 0, 2, 4, 4], dir: -1 },
      { pts: [[604, 466], [618, 452], [650, 438], [685, 428], [714, 428]], th: [22, 26, 24, 18, 10], tilt: [4, 4, 2, 0, 0], dir: 1 }],
    browC: ['#0e0806', '#1c120c'],
    mouth: { cL: [440, 778], cR: [637, 771], top: [[478, 757], [525, 745], [558, 752], [602, 743]], seam: [[490, 781], [545, 775], [600, 777]],
      bot: [[482, 812], [540, 830], [602, 818]], lipU: '#8c4a36', lipL: '#b56a50', lipH: '#e0a084', skin: '#c97a4c' },
    tmj: [225, 640], jawLine: [[200, 830], [540, 1005]], chinY: 1000,
    skin: '#d08a56', skinS: '#9a5634', skinD: '#6e3820', crease: 'rgba(90,40,20,.75)', cheek: [600, 700], hairY: [270, 110], nlab: [[505, 700], [460, 740], [440, 776]], nlabF: [[508, 698], [466, 748], [430, 806]],
    glowC: '255,190,70', rimShift: [16, 9], dropHL: 430, dropC: '#cb825c',
  },
  M: {
    eye: [558, 510], cut: 1195,
    eyes: [
      { O: [397, 510], I: [509, 523], top: 26, bot: 11, apex: 0.5, c: [459, 507], r: 21, lash: 8, near: 1, nl: 3 },
      { O: [702, 505], I: [621, 521], top: 21, bot: 9, apex: 0.42, c: [657, 510], r: 17, lash: 6, near: 0, nl: 2 }],
    socket: 'rgba(170,100,85,.6)', teethH: 30, exo: { grin: { jaw: 0.36, lidT: 0.78, lidB: 0.55, bite: 1 }, smirk: { jaw: 0.32, smile: 0.9, teeth: 1, bite: 1 }, talk: { bite: 0.3 }, angry: { jaw: 0, teeth: 0, snarl: 0, smile: -1, bite: 1, nl: 0.9, press: 0.55, wide: -0.1, lidB: 0.45, lidT: 0.9, ang: 0.7 }, shout: { smile: -0.8 }, serious: { jaw: 0 } },
    iris: ['#1d2c38', '#4f6d82', '#9db6c4'], sclera: '#f6f1ea',
    brows: [
      { pts: [[346, 462], [385, 438], [440, 426], [495, 430], [535, 450]], th: [7, 22, 30, 33, 30], tilt: [0, 0, 0, 2, 6], dir: -1 },
      { pts: [[630, 466], [665, 447], [700, 437], [730, 442]], th: [26, 28, 22, 11], tilt: [4, 1, 0, 0], dir: 1 }],
    browC: ['#4a2c18', '#7a5232'],
    mouth: { cL: [424, 773], cR: [668, 765], top: [[470, 757], [530, 746], [575, 748], [628, 744]], seam: [[480, 777], [550, 776], [620, 772]],
      bot: [[480, 812], [560, 836], [630, 818]], lipU: '#b97a6c', lipL: '#d89586', lipH: '#f6c6b4', skin: '#f2c3a2' },
    tmj: [235, 650], jawLine: [[215, 860], [560, 1025]], chinY: 1020,
    skin: '#f6cdb0', skinS: '#d39c84', skinD: '#a8705c', crease: 'rgba(120,60,45,.7)', cheek: [610, 715], hairY: [250, 60], nlab: [[520, 700], [450, 718], [422, 772]], nlabF: [[528, 694], [478, 742], [438, 812]],
    glowC: '110,225,255', rimShift: [16, 9],
    smileZ: [[432, 732, 50, 58], [350, 792, 28, 58], [683, 733, 22, 40]], cheekDrop: [[455, 660, 150, -6, 24], [660, 675, 95, 5, 15]],
  },
};

// ---------------- expressions ----------------
// bIn/bOut: brow inner/outer vertical shift (+ down), knit: inner end toward nose, lidT upper lid openness,
// lidB lower-lid raise, ang: angry slant of upper lid, jaw 0..1, smile -1..1, snarl (upper lip raise), wide (mouth width), teeth: clenched-teeth show,
// fore: forehead creases, glab: frown lines, nl: nasolabial depth, squint: eyes shut (pain), iris: iris scale, lookX
const EX = {
  smirk:   { bIn: 0, bOut: 0, knit: 0, lidT: 0.92, lidB: 0.1, ang: 0, jaw: 0, smile: 0.35, asym: 0.6, snarl: 0, wide: 0, teeth: 0, fore: 0, glab: 0, nl: 0.3, squint: 0, iris: 1 },
  serious: { bIn: 4, bOut: 0, knit: 3, lidT: 0.85, lidB: 0.15, ang: 0.25, jaw: 0, smile: 0, asym: 0, snarl: 0, wide: 0, teeth: 0, fore: 0, glab: 0.3, nl: 0.3, squint: 0, iris: 1 },
  grin:    { bIn: -3, bOut: -4, knit: 0, lidT: 0.82, lidB: 0.45, ang: 0, jaw: 0.28, smile: 1, asym: 0.2, snarl: 0.25, wide: 0.12, teeth: 1, fore: 0, glab: 0, nl: 1, squint: 0, iris: 1 },
  talk:    { bIn: -2, bOut: 0, knit: 0, lidT: 0.95, lidB: 0.15, ang: 0, jaw: 0.25, smile: 0.25, asym: 0.2, snarl: 0.1, wide: 0, teeth: 0.6, fore: 0.2, glab: 0, nl: 0.5, squint: 0, iris: 1 },
  angry:   { bIn: 21, bOut: -7, knit: 12, lidT: 1.0, lidB: 0.38, ang: 0.62, jaw: 0.12, smile: -0.45, asym: 0, snarl: 0.6, wide: 0.02, teeth: 1, fore: 0, glab: 1.4, nl: 1, squint: 0, iris: 0.88 },
  shout:   { bIn: 22, bOut: -8, knit: 13, lidT: 1.12, lidB: 0.3, ang: 0.55, jaw: 1.3, smile: -0.45, asym: 0, snarl: 0.95, wide: -0.08, teeth: 1, fore: 0.7, glab: 1.4, nl: 1.2, squint: 0, iris: 0.8 },
  yell:    { bIn: 22, bOut: -9, knit: 13, lidT: 1.1, lidB: 0.25, ang: 0.6, jaw: 1.2, smile: -0.35, asym: 0, snarl: 1, wide: -0.04, teeth: 1, fore: 0.8, glab: 1.4, nl: 1.2, squint: 0, iris: 0.8 },
  pain:    { bIn: -8, bOut: 8, knit: 6, lidT: 0.3, lidB: 0.6, ang: 0, jaw: 0.22, smile: -0.2, asym: -0.3, snarl: 0.9, wide: 0.15, teeth: 1, fore: 0.8, glab: 0.8, nl: 1, squint: 1, iris: 1 },
  shock:   { bIn: -14, bOut: -12, knit: 0, lidT: 1.15, lidB: 0, ang: 0, jaw: 0.65, smile: -0.4, asym: 0, snarl: 0.2, wide: -0.25, teeth: 0.6, fore: 1, glab: 0, nl: 0.4, squint: 0, iris: 0.75 },
  pant:    { bIn: -4, bOut: 6, knit: 2, lidT: 0.6, lidB: 0.2, ang: 0, jaw: 0.42, smile: -0.2, asym: 0, snarl: 0.2, wide: -0.05, teeth: 0.7, fore: 0.3, glab: 0.4, nl: 0.6, squint: 0, iris: 1 },
};
for (const k in EX) { if (EX[k].bite == null) EX[k].bite = 0; if (EX[k].press == null) EX[k].press = 0; } EX.angry.bite = 1; EX.pain.bite = 1;
EX.R_default = 'smirk'; EX.M_default = 'grin';
function exParams(who, st, t) {
  const name = st.expr || (who === 'R' ? 'smirk' : 'grin');
  const F = FACE[who], X = (n) => ({ ...(EX[n] || EX.smirk), ...((F.exo || {})[n] || {}) });
  let p = X(name);
  if (st.expr2 && st.ew != null && st.ew < 1) { const q = X(st.expr2), w = ss(0, 1, st.ew); for (const k in p) p[k] = lerp(q[k], p[k], w); }
  // lip-sync: voice level drives the jaw / lips on top of the expression
  const mo = clamp(st.mo || 0, 0, 1);
  if (mo > 0.02) { const open = 0.15 + mo * 1.1; p.jaw = Math.max(p.jaw, open * (name === 'pain' ? 0.6 : 1)); p.teeth = Math.max(p.teeth, 0.8); p.snarl = Math.max(p.snarl, 0.35 + 0.3 * mo); p.squint *= 1 - mo * 0.5;
    if (mo > 0.45 && name !== 'pain') { p.bIn = lerp(p.bIn, Math.max(p.bIn, 10), mo); p.fore = Math.max(p.fore, mo * 0.6); } }
  // procedural blink (deterministic in t)
  const seed = who === 'R' ? 0.13 : 0.71, ph = (t * 0.31 + seed) % 1;
  let blink = 0; if (ph < 0.03 && !st.bust && !st.noBlink && p.lidT > 0.5 && (st.eyeGlow || 0) < 0.4 && name !== 'shock') blink = 1 - Math.abs(ph / 0.015 - 1);
  p.blink = clamp(blink * 1.4, 0, 1);
  // micro saccades
  p.look = [Math.round(Math.sin(Math.floor(t * 1.3 + seed * 7) * 12.9) * 2) * 1.2, 0];
  return p;
}

// ---------------- warp field: jaw rotation about the TMJ + hair wind ----------------
function makeWarp(F, p, wind, t) {
  const th = p.jaw * 0.2, c = Math.cos(th), s = Math.sin(th);
  const m = F.mouth, A = F.tmj, A2 = [m.cL[0], m.cL[1] + 2], B = [m.cR[0], m.cR[1] + 2];
  const dx = B[0] - A2[0], dy = B[1] - A2[1], dl = Math.hypot(dx, dy), nx = -dy / dl, ny = dx / dl; // normal pointing down
  const J0 = F.jawLine[0], J1 = F.jawLine[1], jx = J1[0] - J0[0], jy = J1[1] - J0[1], jl = Math.hypot(jx, jy), jnx = -jy / jl, jny = jx / jl;
  const wob = wind * 9 + Math.sin(t * 7.3) * wind * 3, hy = F.hairY;
  const wide = p.wide * 0.06 + p.smile * 0.02, us = F.cheekDrop ? ss(0.3, -0.7, p.smile) : 0;
  return (x, y) => {
    let X = x, Y = y;
    if (us > 0) for (const [cx, cy, r, dx, dy] of F.cheekDrop) { const q = ((x - cx) ** 2 + (y - cy) ** 2) / (r * r); if (q < 1) { const w = (1 - q) ** 2 * us; X += dx * w; Y += dy * w; } }
    if (th > 0.001) {
      // below the jaw underside (neck) the point takes the displacement of its projection on the jaw line, decaying
      // slowly downward: the throat stretches instead of the chin folding over it (no self-intersecting outline)
      let dj = (x - J0[0]) * jnx + (y - J0[1]) * jny; const neck = dj > 0 ? 1 - ss(0, 240, dj) : 1;
      const px = dj > 0 ? x - jnx * dj : x, py = dj > 0 ? y - jny * dj : y;
      const d = (px - A2[0]) * nx + (py - A2[1]) * ny; // below the mouth-corner line
      const w = ss(-6, 22, d) * ss(A[0] - 30, A[0] + 120, px);
      if (w > 0 && neck > 0) { const rx = px - A[0], ry = py - A[1]; X += (A[0] + rx * c - ry * s - px) * w * neck; Y += ((A[1] + rx * s + ry * c - py) * w + w * p.jaw * 6) * neck; }
    }
    if (wob && y < hy[0]) { const w = ss(hy[0], hy[1], y); X += wob * w; Y -= Math.abs(wob) * 0.25 * w; }
    return [X, Y];
  };
}

// ---------------- traced planes ----------------
function tracedPath(ctx, poly, wf) {
  for (let i = 0; i < poly.length; i += 2) { const q = wf ? wf(poly[i] * 0.5, poly[i + 1] * 0.5) : [poly[i] * 0.5, poly[i + 1] * 0.5]; i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]); }
  ctx.closePath();
}
// tone planes: painted with feathered edges (blurred copy via an offset shadow) so cel planes read soft/painterly;
// layer 0 (silhouette) and the ink layer stay razor sharp
function prepZones(who) { // per-poly tags: z = inside a baked-smile zone (fades when not smiling), drop = removed highlight spot
  const Ls = HD[who], F = FACE[who];
  for (const L of Ls) { L.z = L.p.map(pl => { let sx = 0, sy = 0, n = pl.length / 2; for (let i = 0; i < pl.length; i += 2) { sx += pl[i]; sy += pl[i + 1]; } sx /= 2 * n; sy /= 2 * n;
    if (F.dropHL && L.t === 'tone' && L.c === '#dfaf72' && sy < F.dropHL) return 2;
    if (L.t !== 'tone' && F.smileZ) for (const [cx, cy, rx, ry] of F.smileZ) if (((sx - cx) / rx) ** 2 + ((sy - cy) / ry) ** 2 < 1) return 1;
    return 0; }); }
  // translucent detail polys sitting on a removed highlight spot go too (they outline the spot)
  const bb = []; Ls.forEach(L => L.p.forEach((pl, j) => { if (L.z[j] !== 2) return; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (let i = 0; i < pl.length; i += 2) { x0 = Math.min(x0, pl[i]); x1 = Math.max(x1, pl[i]); y0 = Math.min(y0, pl[i + 1]); y1 = Math.max(y1, pl[i + 1]); } bb.push([x0 / 2 - 12, y0 / 2 - 12, x1 / 2 + 12, y1 / 2 + 12]); }));
  if (bb.length) for (const L of Ls) if (L.t === 'light' || L.t === 'dark') L.z = L.z.map((z, j) => { const pl = L.p[j]; let sx = 0, sy = 0, n = pl.length / 2; for (let i = 0; i < pl.length; i += 2) { sx += pl[i]; sy += pl[i + 1]; } sx /= 2 * n; sy /= 2 * n; return bb.some(b => sx > b[0] && sx < b[2] && sy > b[1] && sy < b[3]) ? 3 : z; });
  Ls.zoned = true;
}
function drawPlanes(ctx, who, wf, soft, p) {
  const Ls = HD[who], m = ctx.getTransform(), sc = Math.hypot(m.a, m.b), FAR = 20000;
  if (!Ls.zoned) prepZones(who);
  const us = FACE[who].smileZ ? ss(0.3, -0.7, p.smile) : 0;
  const blur = soft * sc; // soft in sprite px -> device px
  if (!Ls.hl) { const lum = (c) => { const n = parseInt(c.slice(1), 16); return 0.3 * (n >> 16) + 0.59 * ((n >> 8) & 255) + 0.11 * (n & 255); };
    const tl = Ls.filter(l => l.t === 'tone').map(l => lum(l.c)).sort((a, b) => a - b), med = tl[Math.floor(tl.length * 0.6)];
    Ls.hl = Ls.map(l => l.t === 'tone' && lum(l.c) > med * 1.1);
    // pull highlight planes toward the median skin tone (reference highlights are too yellow / sticker-like as flat fills)
    const mt = Ls.find(l => l.t === 'tone' && Math.abs(lum(l.c) - med) < 1e-6) || Ls[1], mn = parseInt(mt.c.slice(1), 16);
    Ls.forEach((l, i) => { if (!Ls.hl[i]) return; const n = parseInt(l.c.slice(1), 16), mix = (a, b) => Math.round(a * 0.55 + b * 0.45);
      l.c = '#' + [mix(n >> 16, mn >> 16), mix((n >> 8) & 255, (mn >> 8) & 255), mix(n & 255, mn & 255)].map(v => v.toString(16).padStart(2, '0')).join(''); }); }
  for (let li = 0; li < Ls.length; li++) {
    const Ly = Ls[li], ink = Ly.t !== 'tone'; if (window.NODET && (Ly.t === 'dark' || Ly.t === 'light')) continue;
    const build = (sel = 0) => { ctx.beginPath(); Ly.p.forEach((poly, j) => { const z = Ly.z[j]; if (z === 3 || (sel !== 2 && z === 2) || (sel === 2 && z !== 2) || (sel === 0 && z === 1 && us > 0) || (sel === 1 && z !== 1)) return; tracedPath(ctx, poly, wf); }); };
    if (Ly.z.includes(2)) { ctx.save(); ctx.fillStyle = FACE[who].dropC; build(2); ctx.fill('evenodd'); ctx.lineWidth = 3; ctx.strokeStyle = FACE[who].dropC; ctx.stroke(); ctx.restore(); }
    ctx.fillStyle = Ly.c;
    if (ink && us > 0 && us < 1) { ctx.save(); ctx.globalAlpha *= 1 - us; build(1); ctx.fill('evenodd'); ctx.restore(); }
    const hb = Ls.hl[li] ? 9 * sc : blur;
    if (li > 0 && !ink && hb > 0.6) {
      ctx.save(); ctx.clip(SIL); ctx.shadowColor = Ly.c; ctx.shadowBlur = hb; ctx.shadowOffsetX = -m.c * FAR; ctx.shadowOffsetY = -m.d * FAR;
      ctx.translate(0, FAR); build(); ctx.fill('evenodd'); ctx.restore();
      // keep a faint sharp core so shapes do not wash out completely
      if (Ls.hl[li]) { ctx.save(); ctx.globalAlpha *= 0.45 * clamp(1.6 - sc * 0.35, 0, 1); build(); ctx.fill('evenodd'); ctx.restore(); }
    } else { build(); ctx.fill('evenodd'); }
  }
}
let SIL = null, SHARP = 0;
function silPath(ctx, who, wf) { ctx.beginPath(); for (const poly of HD[who][0].p) tracedPath(ctx, poly, wf); }

// ---------------- helpers ----------------
function quadPts(a, c, b, n = 14) { const o = []; for (let i = 0; i <= n; i++) { const u = i / n, v = 1 - u; o.push([v * v * a[0] + 2 * u * v * c[0] + u * u * b[0], v * v * a[1] + 2 * u * v * c[1] + u * u * b[1]]); } return o; }
function cr(pts, n = 8, closed = false) { // Catmull-Rom sample
  const o = [], N = pts.length; const g = (i) => closed ? pts[(i + N) % N] : pts[clamp(i, 0, N - 1)];
  const segs = closed ? N : N - 1;
  for (let i = 0; i < segs; i++) { const p0 = g(i - 1), p1 = g(i), p2 = g(i + 1), p3 = g(i + 2);
    for (let k = 0; k < n; k++) { const u = k / n, u2 = u * u, u3 = u2 * u;
      o.push([0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * u + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * u2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * u3),
        0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * u + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * u2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * u3)]); } }
  if (!closed) o.push(pts[N - 1]); return o;
}
const poly = (ctx, P, close) => { ctx.beginPath(); P.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); if (close) ctx.closePath(); };
function ribbon(ctx, P, wfn, fill) { // filled tapered stroke along P with width function wfn(u)
  const L = [], R = [], n = P.length;
  for (let i = 0; i < n; i++) { const a = P[Math.max(0, i - 1)], b = P[Math.min(n - 1, i + 1)]; let dx = b[0] - a[0], dy = b[1] - a[1]; const l = Math.hypot(dx, dy) || 1; dx /= l; dy /= l; const w = wfn(i / (n - 1)) / 2;
    L.push([P[i][0] - dy * w, P[i][1] + dx * w]); R.push([P[i][0] + dy * w, P[i][1] - dx * w]); }
  ctx.beginPath(); L.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); for (let i = n - 1; i >= 0; i--) ctx.lineTo(R[i][0], R[i][1]); ctx.closePath(); if (fill) { ctx.fillStyle = fill; ctx.fill(); }
}
const stroke = (ctx, P, w, c) => { poly(ctx, P); ctx.strokeStyle = c; ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.stroke(); };

// ---------------- eyes ----------------
function drawEye(ctx, F, E, p, st, t) {
  const g = st.eyeGlow || 0, open = clamp(p.lidT * (1 - p.blink), 0, 1.2), sq = p.squint;
  const O = E.O, I = E.I, dir = Math.sign(I[0] - O[0]); // dir: +1 when inner corner is to the right
  const mid = L2(O, I, E.apex), len = Math.hypot(I[0] - O[0], I[1] - O[1]);
  // socket shading (soft, multiplied)
  ctx.save(); ctx.globalCompositeOperation = 'multiply';
  ctx.fillStyle = rg(ctx, mid[0], mid[1] - 14, 0, len * 0.8, [[0, F.socket], [0.55, F.socket.replace(/[\d.]+\)$/, '0.3)')], [1, 'rgba(255,255,255,0)']]);
  ctx.beginPath(); ctx.ellipse(mid[0], mid[1] - 12, len * 0.8, len * 0.5, 0, 0, TAU); ctx.fill(); ctx.restore();
  if (sq > 0.5 || open < 0.08) { // closed / squeezed eye: curved lash line + crinkles
    const c = [mid[0], mid[1] + (sq > 0.5 ? -6 : 6) * (sq > 0.5 ? 1 : -1) + 4];
    const P = quadPts(O, [mid[0], mid[1] + (sq > 0.5 ? -8 : 7)], I, 16);
    ribbon(ctx, P, u => (E.lash * 0.9) * (0.35 + Math.sin(u * Math.PI) * 0.8), '#0d0806');
    if (sq > 0.5) for (let k = 0; k < 3; k++) { const o = [O[0] - dir * (6 + k * 3), O[1] - 6 + k * 9]; stroke(ctx, [o, [o[0] - dir * 16, o[1] + (k - 1) * 6]], 2.2, F.crease); }
    stroke(ctx, quadPts([O[0] + dir * len * 0.15, O[1] + 12], [mid[0], mid[1] + 20], [I[0] - dir * len * 0.1, I[1] + 8], 10), 2, F.crease);
    return;
  }
  const ang = p.ang;
  // upper lid control (apex), angry lowers the inner part, lower lid raises with lidB
  const topH = E.top * open, botH = E.bot * (1 - p.lidB * 0.6);
  const up = [L2(O, I, 0.12), [lerp(O[0], I[0], E.apex - 0.08), mid[1] - topH * (1 - ang * 0.2)], [lerp(O[0], I[0], E.apex + 0.22), mid[1] - topH * (0.86 - ang * 0.62)], I];
  const U = cr([O, up[1], up[2], I], 8);
  const D = cr([I, [lerp(O[0], I[0], 0.62), mid[1] + botH], [lerp(O[0], I[0], 0.28), mid[1] + botH * 0.9], O], 8);
  const shape = U.concat(D.slice(1));
  // sclera
  ctx.save(); poly(ctx, shape, true); ctx.clip();
  ctx.fillStyle = F.sclera; ctx.fill();
  ctx.fillStyle = rg(ctx, mid[0], mid[1] + 8, 2, len * 0.6, [[0, 'rgba(255,255,255,0)'], [1, 'rgba(120,90,90,.45)']]); ctx.fillRect(mid[0] - len, mid[1] - len, len * 2, len * 2);
  // iris
  const ir = E.r * p.iris, c = [E.c[0] + p.look[0], E.c[1] + p.look[1]];
  if (g > 0.05) { ctx.fillStyle = `rgba(${F.glowC},${0.5 * g})`; ctx.fillRect(mid[0] - len, mid[1] - len, len * 2, len * 2); }
  ctx.fillStyle = rg(ctx, c[0], c[1] + ir * 0.25, ir * 0.1, ir, [[0, F.iris[2]], [0.55, F.iris[1]], [0.88, F.iris[0]], [1, '#0a0605']]);
  ctx.beginPath(); ctx.arc(c[0], c[1], ir, 0, TAU); ctx.fill();
  ctx.strokeStyle = 'rgba(0,0,0,.35)'; ctx.lineWidth = 1.1; for (let k = 0; k < 22; k++) { const a = k / 22 * TAU + hash(k) * 0.2, r0 = ir * 0.38, r1 = ir * (0.7 + hash(k + 3) * 0.2); ctx.beginPath(); ctx.moveTo(c[0] + Math.cos(a) * r0, c[1] + Math.sin(a) * r0); ctx.lineTo(c[0] + Math.cos(a) * r1, c[1] + Math.sin(a) * r1); ctx.stroke(); }
  ctx.strokeStyle = 'rgba(255,240,210,.25)'; for (let k = 0; k < 10; k++) { const a = 0.4 + k / 10 * 2.2, r0 = ir * 0.45, r1 = ir * 0.8; ctx.beginPath(); ctx.moveTo(c[0] + Math.cos(a) * r0, c[1] + Math.sin(a) * r0); ctx.lineTo(c[0] + Math.cos(a) * r1, c[1] + Math.sin(a) * r1); ctx.stroke(); }
  ctx.fillStyle = '#050302'; ctx.beginPath(); ctx.arc(c[0], c[1], ir * (0.4 - g * 0.1), 0, TAU); ctx.fill();
  if (g > 0.05) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = rg(ctx, c[0], c[1], 0, ir * 1.3, [[0, `rgba(255,255,240,${0.9 * g})`], [0.4, `rgba(${F.glowC},${0.8 * g})`], [1, `rgba(${F.glowC},0)`]]); ctx.beginPath(); ctx.arc(c[0], c[1], ir * 1.3, 0, TAU); ctx.fill(); ctx.restore(); }
  // upper-lid cast shadow over the eyeball
  const sh = U.map(q => [q[0], q[1] + 9 + ir * 0.15]); ctx.beginPath(); U.forEach((q, i) => i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); for (let i = sh.length - 1; i >= 0; i--) ctx.lineTo(sh[i][0], sh[i][1]); ctx.closePath(); ctx.fillStyle = 'rgba(60,30,25,.35)'; ctx.fill();
  // catchlights
  ctx.fillStyle = 'rgba(255,255,255,.96)'; ctx.beginPath(); ctx.ellipse(c[0] - ir * 0.42, c[1] - ir * 0.42, ir * 0.26, ir * 0.18, -0.3, 0, TAU); ctx.fill();
  ctx.fillStyle = 'rgba(255,255,255,.7)'; ctx.beginPath(); ctx.arc(c[0] + ir * 0.42, c[1] + ir * 0.35, ir * 0.09, 0, TAU); ctx.fill();
  ctx.restore();
  // inner corner caruncle
  ctx.fillStyle = 'rgba(200,110,100,.8)'; ctx.beginPath(); ctx.ellipse(I[0] - dir * 4, I[1] - 1, 4.5, 3.2, 0, 0, TAU); ctx.fill();
  // upper lash line: thick tapered ink, heavier toward the outer corner + wing
  const UL = U.slice(); ribbon(ctx, UL, u => E.lash * (0.35 + 1.0 * Math.sin(Math.min(1, u * 1.15) * Math.PI * 0.92) ** 0.6) * (dir > 0 ? (1.25 - u * 0.5) : (0.75 + u * 0.5)), '#0b0705');
  { const o = U[0], o2 = U[3], wd = [o[0] - o2[0], o[1] - o2[1]], wl = Math.hypot(...wd); const tip = [o[0] + wd[0] / wl * E.lash * 2.2, o[1] + wd[1] / wl * E.lash * 2.2 + 2];
    ctx.beginPath(); ctx.moveTo(o2[0], o2[1] - E.lash * 0.6); ctx.lineTo(tip[0], tip[1]); ctx.lineTo(o2[0], o2[1] + E.lash * 0.6); ctx.closePath(); ctx.fillStyle = '#0b0705'; ctx.fill(); }
  // lid fold: skin band between crease and lash line, shaded
  { const top2 = U.map((q, i, a) => [q[0] - dir * 1, q[1] - 12 - Math.sin(i / (a.length - 1) * Math.PI) * 5 * open]);
    ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.beginPath(); U.forEach((q, i) => i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); for (let i = top2.length - 1; i >= 0; i--) ctx.lineTo(top2[i][0], top2[i][1]); ctx.closePath(); ctx.fillStyle = F.socket; ctx.fill(); ctx.restore(); }
  // lashes
  ctx.strokeStyle = '#0b0705'; ctx.lineCap = 'round';
  for (let k = 0; k < (E.nl || 4); k++) { const u = 0.08 + k * 0.08, q = U[Math.floor(u * (U.length - 1))]; ctx.lineWidth = 1.8 - k * 0.15; ctx.beginPath(); ctx.moveTo(q[0], q[1] - 2); ctx.quadraticCurveTo(q[0] - dir * 6, q[1] - 9, q[0] - dir * (12 - k), q[1] - 9 - k * 0.5); ctx.stroke(); }
  // lid crease (fold) above
  const cre = U.slice(2, U.length - 4).map((q, i, a) => [q[0] - dir * 2, q[1] - 11 - Math.sin(i / (a.length - 1) * Math.PI) * 4 * open + (1 - open) * 4]);
  stroke(ctx, cre, 2.4, F.crease);
  // lower lid
  const LD = D.slice(2, D.length - 1); ribbon(ctx, LD, u => 0.6 + Math.sin(u * Math.PI) * 2.4, 'rgba(40,20,14,.85)');
  stroke(ctx, LD.map(q => [q[0], q[1] + 6 + p.lidB * 4]), 1.6, F.crease.replace(/[\d.]+\)$/, '0.35)'));
}

// ---------------- brows ----------------
function drawBrow(ctx, F, B, p, i, t) {
  const n = B.pts.length, inner = B.dir < 0 ? n - 1 : 0; // index of the inner (nose-side) end
  const P0 = B.pts.map((q, k) => { const w = B.dir < 0 ? k / (n - 1) : 1 - k / (n - 1); // w=1 inner
    return [q[0] + (B.dir < 0 ? 1 : -1) * p.knit * w * 1.6, q[1] + lerp(p.bOut, p.bIn, w) * (i ? 1.8 : 2.2)]; });
  const fl = clamp(p.ang, 0, 1) * 0.8, a0 = P0[0], a1 = P0[n - 1];
  const P1 = P0.map((q, k) => { const u = k / (n - 1), c = L2(a0, a1, u); return [lerp(q[0], c[0], fl), lerp(q[1], c[1] - Math.sin(u * Math.PI) * 6, fl)]; });
  const S = cr(P1, 6), th = cr(B.th.map((v, k) => [v * (1 + p.ang * 0.15), B.tilt[k]]), 6);
  const TW = (u) => th[Math.round(u * (th.length - 1))][0] * (B.dir < 0 ? Math.min(1, 0.25 + u * 3) : Math.min(1, 0.25 + (1 - u) * 3));
  const SP = S.map((q, k) => [q[0], q[1] + th[k][1] * 0.5]);
  // base mass (lighter tone), slightly inset
  ribbon(ctx, SP, u => TW(u) * 0.9, F.browC[1]);
  // dark underside band
  ribbon(ctx, SP.map((q, k) => [q[0], q[1] + TW(k / (SP.length - 1)) * 0.15]), u => TW(u) * 0.66, F.browC[0]);
  // individual hairs: rooted along the lower half, sweeping toward the tail and up; un-clipped -> ragged organic edge
  ctx.lineCap = 'round';
  const N = 150;
  for (let k = 0; k < N; k++) {
    const u = (k + hash(k * 7.7 + i) * 0.8) / N, idx = Math.min(SP.length - 2, Math.floor(u * (SP.length - 1))), q = SP[idx], q2 = SP[idx + 1], w = TW(u);
    let tx = q2[0] - q[0], ty = q2[1] - q[1]; const tl = Math.hypot(tx, ty) || 1; tx /= tl; ty /= tl; if (B.dir < 0) { tx = -tx; ty = -ty; } // toward the tail
    const nx = ty, ny = -tx; const up = ny < 0 ? 1 : -1; // normal pointing up
    const off = (hash(k * 3.3 + i) - 0.55) * w * 0.85, root = [q[0] + nx * up * off, q[1] + ny * up * off];
    const L = (0.55 + hash(k * 1.3) * 0.6) * Math.max(10, w * 0.9), lift = 0.25 + hash(k * 9.1) * 0.35 + (B.dir < 0 ? (1 - u) : u) * 0.0;
    const dx = tx + nx * up * lift, dy = ty + ny * up * lift, dl = Math.hypot(dx, dy);
    ctx.strokeStyle = k % 4 === 0 ? F.browC[1] : F.browC[0]; ctx.lineWidth = 1.6 + hash(k * 2.2) * 1.6;
    ctx.beginPath(); ctx.moveTo(root[0], root[1]); ctx.quadraticCurveTo(root[0] + dx / dl * L * 0.6, root[1] + dy / dl * L * 0.5, root[0] + dx / dl * L, root[1] + dy / dl * L + 2); ctx.stroke();
  }
  return S;
}

// ---------------- mouth ----------------
function drawMouth(ctx, F, p, wf, st, t) {
  const m = F.mouth; const sm = p.smile, wide = p.wide, asym = p.asym;
  const cx = (m.cL[0] + m.cR[0]) / 2, half = (m.cR[0] - m.cL[0]) / 2;
  // corners move: smile up/out, frown down, wide stretches
  const cL = [m.cL[0] - half * (wide * 0.6 + Math.max(0, sm) * 0.05), m.cL[1] - Math.max(0, sm) * (10 + asym * 6) + Math.max(0, -sm) * (22 + p.press * 14) + p.snarl * 2];
  const cR = [m.cR[0] + half * (wide * 0.3 + Math.max(0, sm) * 0.03), m.cR[1] - Math.max(0, sm) * (10 - asym * 4) + Math.max(0, -sm) * (16 + p.press * 12) + p.snarl * 2];
  const sx = (q) => [cx + (q[0] - cx) * (1 + wide * 0.5), q[1]];
  const open = p.jaw;
  // seam (rest), upper inner edge, lower inner edge
  const seam = [cL, ...m.seam.map(sx).map((q, k) => [q[0], q[1] - sm * (k === 1 ? 3 : 6) - p.press * (k === 1 ? 8 : 4)]), cR];
  const upIn = seam.map((q, k) => k === 0 || k === seam.length - 1 ? q : [q[0], q[1] - (p.snarl * (p.bite ? 14 : 10) + open * 8) * (k === 2 ? 1 : 0.85)]);
  const loIn = seam.map((q, k) => k === 0 || k === seam.length - 1 ? q : [q[0], q[1] + open * (k === 2 ? 30 : 22) + p.snarl * p.bite * p.teeth * 10]);
  const top = [cL, ...m.top.map(sx).map(q => [q[0], q[1] - p.snarl * 7 - sm * 4 - open * 3 + p.press * 9]), cR];
  const bot = [cR, ...m.bot.slice().reverse().map(sx).map((q, k) => [q[0], q[1] + open * (k === 1 ? 26 : 20) - sm * 4 - p.press * 13]), cL];
  const W = (P) => P.map((q, k) => k === 0 || k === P.length - 1 ? q : wf(q[0], q[1]));
  const jawOnly = (P) => P.map(q => { const a = wf(q[0], q[1] - 1000), b = [q[0], q[1] - 1000]; return [q[0] + (a[0] - b[0]), q[1] + (a[1] - b[1])]; });
  const UI = cr(upIn, 6), LI = cr(W(loIn), 6), TO = cr(top, 6), BO = cr(W(bot), 6);
  // lower lip
  ctx.beginPath(); [...cr(W(loIn), 6), ...BO.slice(1)].forEach((q, i) => i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); ctx.closePath();
  ctx.fillStyle = m.lipL; ctx.fill();
  ctx.save(); ctx.clip(); const lm = BO[Math.floor(BO.length * 0.45)];
  ctx.fillStyle = rg(ctx, lm[0] - 8, lm[1] - 14, 2, 34, [[0, m.lipH], [1, 'rgba(255,255,255,0)']]); ctx.globalAlpha *= 0.55; ctx.beginPath(); ctx.ellipse(lm[0] - 8, lm[1] - 12, 30, 6, -0.05, 0, TAU); ctx.fill(); ctx.globalAlpha /= 0.55;
  ctx.fillStyle = 'rgba(80,20,20,.25)'; ctx.beginPath(); LI.forEach((q, i) => i ? ctx.lineTo(q[0], q[1] + 5) : ctx.moveTo(q[0], q[1] + 5)); ctx.lineTo(LI[LI.length - 1][0], LI[LI.length - 1][1] - 5); ctx.fill();
  ctx.restore();
  // mouth interior
  const gap = open > 0.03 || p.snarl * p.teeth > 0.2;
  if (gap) {
    ctx.beginPath(); [...UI, ...LI.slice().reverse()].forEach((q, i) => i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); ctx.closePath();
    ctx.save(); ctx.fillStyle = '#2a0808'; ctx.fill(); ctx.clip();
    const lowMid = LI[Math.floor(LI.length / 2)];
    const gapM = LI[Math.floor(LI.length / 2)][1] - UI[Math.floor(UI.length / 2)][1], bite = p.bite || 0;
    // tongue
    if (open > 0.3 && bite < 0.5) { ctx.fillStyle = rg(ctx, lowMid[0] - 6, lowMid[1] - 6, 2, 46, [[0, '#d0606a'], [1, '#7a1f2a']]); ctx.beginPath(); ctx.ellipse(lowMid[0] - 8, lowMid[1] - 4, 46, 14 + open * 10, -0.04, 0, TAU); ctx.fill(); }
    // upper teeth row hanging from the upper inner edge
    const th = lerp(Math.min(gapM * 0.4, (F.teethH || 15) * (0.8 + 0.5 * open)), gapM * 0.56, bite);
    if (p.teeth > 0.05) {
      ctx.beginPath(); UI.forEach((q, i) => i ? ctx.lineTo(q[0], q[1] - 3) : ctx.moveTo(q[0], q[1] - 3)); for (let i = UI.length - 1; i >= 0; i--) { const u = i / (UI.length - 1), d = Math.sin(u * Math.PI) ** 0.5; ctx.lineTo(UI[i][0], UI[i][1] + th * d); } ctx.closePath();
      ctx.fillStyle = lg2(ctx, UI, '#fbf7ee', '#d8d0c0'); ctx.fill();
      ctx.strokeStyle = 'rgba(120,100,90,.55)'; ctx.lineWidth = 1.4; const nT = 9;
      for (let k = 1; k < nT; k++) { const u = k / nT, q = UI[Math.round(u * (UI.length - 1))], d = Math.sin(u * Math.PI) ** 0.5; ctx.beginPath(); ctx.moveTo(q[0], q[1] - 2); ctx.lineTo(q[0] + 1, q[1] + th * d - 1); ctx.stroke(); }
      // lower teeth
      if (open > 0.12 || p.teeth > 0.5) { const lth = lerp(Math.min(gapM * 0.25, 14), gapM * 0.5, bite);
        ctx.beginPath(); LI.forEach((q, i) => i ? ctx.lineTo(q[0], q[1] + 3) : ctx.moveTo(q[0], q[1] + 3)); for (let i = LI.length - 1; i >= 0; i--) { const u = i / (LI.length - 1), d = Math.sin(u * Math.PI) ** 0.6; ctx.lineTo(LI[i][0], LI[i][1] - lth * d); } ctx.closePath();
        ctx.fillStyle = '#e8e0d2'; ctx.fill(); ctx.strokeStyle = 'rgba(120,100,90,.45)';
        for (let k = 2; k < 9; k++) { const u = k / 10, q = LI[Math.round(u * (LI.length - 1))]; ctx.beginPath(); ctx.moveTo(q[0], q[1] + 2); ctx.lineTo(q[0], q[1] - lth * 0.9); ctx.stroke(); } }
      // inner mouth shadow at corners/top
      { const mx = (cL[0] + cR[0]) / 2, my = (UI[Math.floor(UI.length / 2)][1] + lowMid[1]) / 2, ry = Math.max(8, gapM / 2) / half; ctx.save(); ctx.translate(mx, my); ctx.scale(1, ry);
        ctx.restore(); const gq = ctx.createLinearGradient(cL[0], 0, cR[0], 0); gq.addColorStop(0, 'rgba(30,5,5,.9)'); gq.addColorStop(0.2, 'rgba(30,5,5,0)'); gq.addColorStop(0.82, 'rgba(30,5,5,0)'); gq.addColorStop(1, 'rgba(30,5,5,.9)'); ctx.fillStyle = gq; ctx.fillRect(cL[0] - 20, my - 200, half * 2 + 40, 400); }
    }
    ctx.restore();
  }
  // upper lip
  ctx.beginPath(); [...TO, ...UI.slice().reverse().slice(1)].forEach((q, i) => i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); ctx.closePath();
  ctx.fillStyle = m.lipU; ctx.fill();
  ctx.save(); ctx.clip(); ctx.fillStyle = 'rgba(255,220,200,.22)'; const tm = TO[Math.floor(TO.length * 0.62)]; ctx.beginPath(); ctx.ellipse(tm[0], tm[1] + 3, 24, 4, -0.1, 0, TAU); ctx.fill(); ctx.restore();
  // ink: seam/upper inner edge (bold), lower lip underline shadow, upper lip top soft, corners
  ribbon(ctx, UI, u => 2 + Math.sin(u * Math.PI) * (gap ? 4.5 : 5.5) + (u > 0.85 || u < 0.08 ? 2 : 0), '#140605');
  if (gap) ribbon(ctx, LI, u => 1 + Math.sin(u * Math.PI) * 2.5, 'rgba(20,6,5,.8)');
  stroke(ctx, TO.slice(3, TO.length - 3), 1.6, 'rgba(70,25,15,.45)');
  { const q = BO.slice(Math.floor(BO.length * 0.2), Math.floor(BO.length * 0.75)).map(v => [v[0], v[1] + 3]); ribbon(ctx, q, u => Math.sin(u * Math.PI) * 6, 'rgba(60,20,10,.35)'); }
  // corner tucks
  for (const [c, s] of [[cL, -1], [cR, 1]]) { const q = wf(c[0], c[1]); stroke(ctx, [[c[0] + s * 2, c[1] - 1], [c[0] + s * 9, c[1] + (sm > 0 ? -7 : 6)]], 3, '#1a0806'); }
  return { cL, cR };
}
function lg2(ctx, P, a, b) { const y0 = Math.min(...P.map(q => q[1])), g = ctx.createLinearGradient(0, y0, 0, y0 + 18); g.addColorStop(0, b); g.addColorStop(0.4, a); g.addColorStop(1, a); return g; }

// ---------------- creases / wrinkles ----------------
function drawCreases(ctx, F, p, who, wf) {
  const c = F.crease;
  // nasolabial fold: grows with smile/snarl/jaw
  const nl = clamp(p.nl, 0, 1), nlw = 1 + clamp(p.nl - 1, 0, 0.5) + clamp(p.snarl - 0.5, 0, 0.5) * 0.6, fr = clamp(-p.smile, 0, 1);
  if (nl > 0.05) { const N = F.nlab.map((q, k) => { const f = F.nlabF[k], a = [q[0] - (k === 2 ? p.smile * 6 : 0), q[1] - (k === 2 ? p.smile * 8 : 0)], b = L2(a, f, ss(0, 0.8, fr)); return wf(b[0], b[1]); });
    ctx.save(); ctx.globalAlpha *= nl; ribbon(ctx, cr(N, 8), u => Math.sin(u * Math.PI) ** 0.7 * (who === 'M' ? 4.5 : 3.6) * nlw, '#170806'); ctx.restore();
    ctx.save(); ctx.globalAlpha *= nl * 0.5; ctx.globalCompositeOperation = 'multiply'; ribbon(ctx, cr(N.map(q => [q[0] - 9, q[1] + 2]), 8), u => Math.sin(u * Math.PI) * 16, F.skinS); ctx.restore(); }
  // glabella (frown) lines between the brows
  if (p.glab > 0.05) { const e0 = F.eyes[0].I, e1 = F.eyes[1].I, gx = (e0[0] + e1[0]) / 2, gy = Math.min(e0[1], e1[1]) - 52;
    const gs = 1 + clamp(p.glab - 1, 0, 0.6), ga = clamp(p.glab, 0, 1);
    ctx.save(); ctx.globalAlpha *= ga; for (const [ox, l] of [[-12, 30], [4, 26], [-24, 18]]) stroke(ctx, cr([[gx + ox, gy + l * 0.5 * gs], [gx + ox - 2, gy], [gx + ox + 3, gy - l * 0.5 * gs]], 5), 2.6 * gs, c);
    // soft furrow shadow between the brows + horizontal procerus crease on the bridge when knitting hard
    ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = rg(ctx, gx - 8, gy + 4, 0, 34 * gs, [[0, F.skinS], [1, 'rgba(255,255,255,0)']]); ctx.globalAlpha *= 0.55; ctx.beginPath(); ctx.ellipse(gx - 8, gy + 4, 26 * gs, 34 * gs, 0, 0, TAU); ctx.fill(); ctx.globalAlpha /= 0.55;
    ctx.globalCompositeOperation = 'source-over';
    if (p.knit > 6) { ctx.globalAlpha *= clamp((p.knit - 6) / 6, 0, 1); for (const [oy, l] of [[30, 26], [42, 18]]) stroke(ctx, cr([[gx - l, gy + oy + 2], [gx - 6, gy + oy - 2], [gx + l * 0.7, gy + oy + 1]], 5), 2.2, c); }
    ctx.restore(); }
  // frown: marionette lines from the mouth corners + chin (mentalis) crease + clench bulge at the jaw corner
  if (fr > 0.2) { const m = F.mouth; ctx.save(); ctx.globalAlpha *= clamp((fr - 0.2) * 1.6, 0, 1);
    const L0 = wf(m.cL[0] - 4, m.cL[1] + 26 * fr), L1 = wf(m.cL[0] - 14, m.cL[1] + 60), L2_ = wf(m.cL[0] - 8, m.cL[1] + 96);
    ribbon(ctx, cr([L0, L1, L2_], 6), u => Math.sin(u * Math.PI) * 3.2, F.crease);
    ctx.globalCompositeOperation = 'multiply'; ribbon(ctx, cr([L0, L1, L2_].map(q => [q[0] - 7, q[1]]), 6), u => Math.sin(u * Math.PI) * 9, 'rgba(150,95,85,.45)'); ctx.globalCompositeOperation = 'source-over';
    const cx = (m.cL[0] + m.cR[0]) / 2, cyy = Math.max(...m.bot.map(q => q[1])) + 30;
    const C0 = wf(cx - 50, cyy + 6), C1 = wf(cx, cyy - 2), C2 = wf(cx + 50, cyy + 4); ribbon(ctx, cr([C0, C1, C2], 6), u => Math.sin(u * Math.PI) * 2.6, F.crease);
    ctx.restore(); }
  // forehead
  if (p.fore > 0.05) { ctx.save(); ctx.globalAlpha *= p.fore; const by = F.brows[0].pts[2][1];
    for (let k = 0; k < 3; k++) { const y = by - 48 - k * 24; const P = [[400 + k * 6, y + 10], [470, y - 2], [540, y], [600 - k * 10, y + 8]]; ribbon(ctx, cr(P, 6), u => Math.sin(u * Math.PI) * 3.4, c); } ctx.restore(); }
  // squint crinkles under the near eye when smiling (Musk's grin signature)
  const ck = Math.max(0, p.lidB - 0.25) * (who === 'M' ? 1.5 : 0.8);
  if (ck > 0.02) { ctx.save(); ctx.globalAlpha *= clamp(ck, 0, 1); const E = F.eyes[0];
    for (let k = 0; k < 3; k++) stroke(ctx, cr([[E.O[0] - 4, E.O[1] + 6 + k * 9], [E.O[0] - 22, E.O[1] + 4 + k * 13], [E.O[0] - 42, E.O[1] + 8 + k * 16]], 5), 1.8, c);
    stroke(ctx, cr([[E.O[0] + 20, E.O[1] + 30], [E.c[0], E.c[1] + 40], [E.I[0], E.I[1] + 26]], 6), 2, c); ctx.restore(); }
}

// ---------------- head ----------------
function head(ctx, who, st, t) {
  const F = FACE[who], p = exParams(who, st, t);
  const wind = st.wind || 0;
  const still = p.jaw < 0.002 && Math.abs(wind) < 0.01;
  const wf = makeWarp(F, p, clamp(wind, -1, 2.5), t);
  ctx.save();
  ctx.translate(53 - F.eye[0] * K, -3 - F.eye[1] * K); ctx.scale(K, K);
  ctx.beginPath(); ctx.rect(-400, -400, 2000, F.cut + 400); ctx.clip();
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  SIL = new Path2D(); for (const poly of HD[who][0].p) { for (let i = 0; i < poly.length; i += 2) { const q = wf(poly[i] * 0.5, poly[i + 1] * 0.5); i ? SIL.lineTo(q[0], q[1]) : SIL.moveTo(q[0], q[1]); } SIL.closePath(); }
  drawPlanes(ctx, who, wf, st.soft != null ? st.soft : 0, p);
  // soft key light + ambient occlusion over the planes (clipped to silhouette)
  ctx.save(); silPath(ctx, who, wf); ctx.clip('evenodd');
  ctx.globalCompositeOperation = 'soft-light'; ctx.fillStyle = rg(ctx, 600, 420, 40, 700, [[0, 'rgba(255,240,220,.55)'], [1, 'rgba(0,0,30,.5)']]); ctx.fillRect(-100, -100, 1000, 1500);
  ctx.globalCompositeOperation = 'source-over';
  ctx.restore();
  // silhouette contour ink (consistent outline weight all round)
  silPath(ctx, who, wf); ctx.strokeStyle = '#0c0706'; ctx.lineWidth = 6; ctx.stroke();
  drawCreases(ctx, F, p, who, wf);
  F.brows.forEach((B, i) => drawBrow(ctx, F, B, p, i, t));
  F.eyes.forEach((E) => drawEye(ctx, F, E, p, st, t));
  drawMouth(ctx, F, p, wf, st, t);
  // damage: bruise + cut + grime
  const dmg = st.dmg || 0;
  if (dmg > 0.2) { const c = F.cheek; ctx.save(); ctx.globalAlpha *= clamp((dmg - 0.2) * 1.3, 0, 0.9);
    ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = rg(ctx, c[0] - 20, c[1] - 120, 0, 50, [[0, 'rgba(110,40,120,.9)'], [0.5, 'rgba(150,50,90,.5)'], [1, 'rgba(150,60,90,0)']]); ctx.beginPath(); ctx.ellipse(c[0] - 20, c[1] - 120, 50, 32, 0.3, 0, TAU); ctx.fill();
    ctx.globalCompositeOperation = 'source-over'; stroke(ctx, [[c[0] - 62, c[1] - 175], [c[0] - 50, c[1] - 160], [c[0] - 54, c[1] - 146]], 3.2, 'rgba(150,15,20,.9)');
    if (dmg > 0.6) { ctx.save(); silPath(ctx, who, wf); ctx.clip('evenodd'); ctx.globalCompositeOperation = 'multiply'; for (let i = 0; i < 9; i++) { const x = 250 + hash(i * 3.1) * 420, y = 300 + hash(i * 5.7) * 560, r = 30 + hash(i) * 45; ctx.fillStyle = rg(ctx, x, y, 0, r, [[0, `rgba(120,95,85,${0.22 + hash(i) * 0.15})`], [1, 'rgba(255,255,255,0)']]); ctx.beginPath(); ctx.ellipse(x, y, r, r * 0.6, hash(i + 2) * 3, 0, TAU); ctx.fill(); } ctx.restore(); }
    ctx.restore(); }
  // rim light: silhouette minus silhouette shifted toward the light
  if (st.rim && (st.rimA == null || st.rimA > 0.05)) {
    ctx.save(); silPath(ctx, who, wf); ctx.clip('evenodd'); ctx.beginPath(); ctx.rect(-500, -500, 2000, 2500);
    const sh = F.rimShift; for (const poly of HD[who][0].p) tracedPath(ctx, poly, (x, y) => { const q = wf(x, y); return [q[0] + sh[0], q[1] + sh[1]]; });
    ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha *= clamp((st.rimA != null ? st.rimA : 0.8) * 0.9, 0, 1); ctx.fillStyle = `rgb(${st.rim})`; ctx.fill('evenodd'); ctx.restore(); }
  // eye glow halo
  const g = st.eyeGlow || 0;
  if (g > 0.05 && p.squint < 0.5) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; F.eyes.forEach((E, i) => { const s = i ? 0.8 : 1; glow(ctx, E.c[0], E.c[1], 110 * s * (0.6 + g), F.glowC, 0.5 * g); }); ctx.restore(); }
  // sweat drops
  if (st.sweat) for (const [x, y, s] of [[340, 330, 1.3], [700, 380, 1.0], [520, 240, 0.9], [300, 560, 1.1]]) { const yy = y + ((t * 120 * s + x) % 90);
    ctx.fillStyle = 'rgba(225,245,255,.9)'; ctx.strokeStyle = 'rgba(10,20,30,.7)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(x, yy - 26 * s); ctx.quadraticCurveTo(x + 15 * s, yy + 4, x, yy + 15 * s); ctx.quadraticCurveTo(x - 15 * s, yy + 4, x, yy - 26 * s); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(x - 4 * s, yy, 3 * s, 0, TAU); ctx.fill(); }
  ctx.restore();
}

// ---------------- chest-up portraits (hook / end card): code-drawn shirt + the head ----------------
function bust(ctx, who, st, t) {
  const R = who === 'R', torn = (st.dmg || 0) > 0.5;
  const C = R ? { b: '#c0141f', s: '#7a0812', h: 'rgba(255,140,120,.35)', trim: '#0f6a38', trim2: '#e8c25a' } : { b: '#17181d', s: '#08080a', h: 'rgba(150,165,190,.22)', trim: '#26282f', trim2: null };
  ctx.save(); ctx.translate(-72, 0);
  const body = new Path2D(); body.moveTo(-250, 560); body.bezierCurveTo(-240, 330, -180, 238, -60, 205); body.quadraticCurveTo(10, 196, 70, 196); body.bezierCurveTo(190, 214, 290, 300, 310, 560); body.closePath();
  ctx.fillStyle = C.b; ctx.fill(body);
  ctx.save(); ctx.clip(body);
  ctx.fillStyle = C.s; ctx.beginPath(); ctx.moveTo(-250, 560); ctx.bezierCurveTo(-235, 350, -170, 262, -70, 232); ctx.bezierCurveTo(-110, 320, -120, 440, -95, 560); ctx.closePath(); ctx.fill();
  ctx.fillStyle = C.s; ctx.globalAlpha = 0.55; ctx.beginPath(); ctx.moveTo(-40, 240); ctx.quadraticCurveTo(10, 300, 70, 245); ctx.quadraticCurveTo(10, 340, -40, 240); ctx.fill(); ctx.globalAlpha = 1;
  ctx.fillStyle = rg(ctx, 170, 270, 10, 230, [[0, C.h], [1, 'rgba(0,0,0,0)']]); ctx.fillRect(-300, 150, 700, 450);
  ctx.strokeStyle = R ? 'rgba(80,0,10,.55)' : 'rgba(90,100,120,.45)'; ctx.lineWidth = 3; ctx.lineCap = 'round';
  for (const [a, b2, c2] of [[[40, 330], [70, 400], [50, 520]], [[190, 300], [215, 380], [200, 500]], [[-60, 360], [-40, 440], [-55, 540]], [[120, 420], [140, 470], [125, 540]]]) { ctx.beginPath(); ctx.moveTo(...a); ctx.quadraticCurveTo(...b2, ...c2); ctx.stroke(); }
  if (R) { ctx.strokeStyle = C.trim2; ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(-210, 330); ctx.quadraticCurveTo(-150, 260, -80, 232); ctx.stroke(); ctx.beginPath(); ctx.moveTo(250, 330); ctx.quadraticCurveTo(200, 255, 120, 222); ctx.stroke(); }
  if (torn) { for (let i = 0; i < 26; i++) { ctx.fillStyle = `rgba(55,45,40,${0.2 + hash(i) * 0.25})`; ctx.beginPath(); ctx.ellipse(-220 + hash(i * 3.3) * 500, 250 + hash(i * 7.1) * 280, 10 + hash(i) * 30, 6 + hash(i + 2) * 14, hash(i) * 3, 0, TAU); ctx.fill(); }
    ctx.fillStyle = R ? '#b0653a' : '#e6b498'; ctx.strokeStyle = '#000'; ctx.lineWidth = 3; for (const [x, y] of [[-150, 350], [200, 320], [60, 450]]) { ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + 26, y + 8); ctx.lineTo(x + 10, y + 30); ctx.lineTo(x - 16, y + 16); ctx.closePath(); ctx.fill(); ctx.stroke(); } }
  if (st.rim) { ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = `rgba(${st.rim},${0.7 * (st.rimA != null ? st.rimA : 0.8)})`; ctx.lineWidth = 14; ctx.stroke(body); ctx.globalCompositeOperation = 'source-over'; }
  ctx.restore();
  ctx.strokeStyle = '#000'; ctx.lineWidth = 6; ctx.stroke(body);
  ctx.restore();
  head(ctx, who, st, t);
  // collar band over the neck cut
  ctx.save(); ctx.translate(-72, 0); ctx.lineCap = 'round';
  const col = () => { ctx.beginPath(); ctx.moveTo(-62, 202); ctx.quadraticCurveTo(10, 252, 78, 198); };
  col(); ctx.strokeStyle = '#000'; ctx.lineWidth = 28; ctx.stroke(); col(); ctx.strokeStyle = C.trim; ctx.lineWidth = 18; ctx.stroke();
  if (R) { col(); ctx.strokeStyle = 'rgba(255,255,255,.18)'; ctx.lineWidth = 4; ctx.stroke(); }
  ctx.restore();
}

export function loadHeads() { return Promise.resolve(); }
export function ronaldoHead(ctx, st, t) { if (st.bust) return bust(ctx, 'R', st, t); head(ctx, 'R', st, t); }
export function muskHead(ctx, st, t) { if (st.bust) return bust(ctx, 'M', st, t); head(ctx, 'M', st, t); }
export const SP = { R: { eye: FACE.R.eye, eyes: FACE.R.eyes.map(e => e.c) }, M: { eye: FACE.M.eye, eyes: FACE.M.eyes.map(e => e.c) } };
export { K, FACE, EX };
