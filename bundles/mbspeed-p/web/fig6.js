// v6: HITSTOP-style flat anime-cartoon characters (bold uniform ink, flat cel + one hard shadow tone,
// big clean anime eyes, cartoon mouths, slim capsule-limb stickman bodies). Head local space: face toward +x,
// skull centre ~ (0,-10), radius ~110 units, chin ~ (80,120). Scaled by SK.HR/118 in drawFighter6.
import { TAU, clamp, lerp, sub, add, mul, norm, mix, len, rg, lg, glow, INK, hash, noise1 } from './core.js';

export const LW = 7; // head ink width (local units)
// ---------- spline helpers ----------
export function spline(ctx, P, closed = true, keep = false, ten = 0.5) {
  const n = P.length; if (!keep) ctx.beginPath();
  const g = i => closed ? P[(i + n) % n] : P[clamp(i, 0, n - 1)];
  ctx.moveTo(P[0][0], P[0][1]);
  const m = closed ? n : n - 1;
  for (let i = 0; i < m; i++) { const p0 = g(i - 1), p1 = g(i), p2 = g(i + 1), p3 = g(i + 2);
    ctx.bezierCurveTo(p1[0] + (p2[0] - p0[0]) * ten / 3, p1[1] + (p2[1] - p0[1]) * ten / 3, p2[0] - (p3[0] - p1[0]) * ten / 3, p2[1] - (p3[1] - p1[1]) * ten / 3, p2[0], p2[1]); }
  if (closed) ctx.closePath();
}
const T = (P, dx, dy, s = 1) => P.map(p => [p[0] * s + dx, p[1] * s + dy]);
function inkFill(ctx, path, fill, lw = LW) { path(); ctx.fillStyle = fill; ctx.fill(); ctx.lineWidth = lw; ctx.strokeStyle = INK; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke(); }
function line(ctx, P, w, col = INK, closed = false) { ctx.strokeStyle = col; ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; spline(ctx, P, closed); ctx.stroke(); }

// ---------- people ----------
const PEOPLE = {
  R: { skin: '#d9a172', skinS: '#a86e47', skinD: '#7b4a2c', blush: 'rgba(210,90,70,.18)',
    hair: '#17100b', hairH: '#3b2a1f', fade: 'rgba(40,28,22,.55)', brow: '#140d08', iris: ['#c58a4a', '#6a3b16', '#2a1508'], glow: '255,190,60',
    head: [[-96, -6], [-92, -64], [-58, -112], [0, -128], [58, -116], [98, -80], [112, -36], [113, -4], [108, 20], [114, 50], [108, 84], [94, 110], [70, 124], [34, 124], [2, 108], [-26, 84], [-62, 62], [-90, 34]],
    eyeN: [42, -2], eyeF: [96, -4], eyeW: 27, eyeH: 21, browY: -32, nose: [116, 36], mouth: [78, 76], mw: 1, ear: [-24, 10] },
  M: { skin: '#f1c7a5', skinS: '#cf9776', skinD: '#9d6a50', blush: 'rgba(220,110,90,.16)',
    hair: '#6a4630', hairH: '#9c7152', hairD: '#3e2819', brow: '#4a3122', iris: ['#a9d3e0', '#4d8199', '#1b3a4a'], glow: '90,220,255',
    head: [[-98, -2], [-94, -62], [-60, -110], [0, -126], [56, -116], [96, -82], [110, -40], [112, -6], [108, 18], [116, 50], [114, 90], [100, 118], [72, 134], [30, 134], [-6, 118], [-34, 96], [-66, 68], [-92, 34]],
    eyeN: [44, 0], eyeF: [96, -2], eyeW: 25, eyeH: 17, browY: -22, nose: [118, 40], mouth: [76, 84], mw: 1.1, ear: [-26, 14] },
  L: { skin: '#e8b48e', skinS: '#bd8461', skinD: '#8a5a3e', blush: 'rgba(220,110,90,.16)',
    hair: '#4a2c19', hairH: '#7a4f30', hairD: '#2c190d', brow: '#3a2314', iris: ['#b08a5a', '#5a3a1c', '#22140a'], glow: '120,200,255', beard: '#3d2414', beardH: '#5e3a22',
    head: [[-96, -6], [-92, -64], [-58, -112], [0, -128], [58, -116], [98, -80], [110, -36], [111, -4], [106, 20], [112, 50], [106, 84], [92, 110], [68, 124], [34, 124], [2, 108], [-26, 84], [-62, 62], [-90, 34]],
    eyeN: [44, -4], eyeF: [96, -6], eyeW: 26, eyeH: 21, browY: -28, nose: [114, 36], mouth: [78, 80], mw: 0.95, ear: [-24, 10] },
  Z: { skin: '#f6dccb', skinS: '#d9b09a', skinD: '#a8806c', blush: 'rgba(230,140,120,.14)',
    hair: '#5a3a24', hairH: '#8a6040', hairD: '#3a2414', brow: '#4a3020', iris: ['#a8c8d8', '#4a7a90', '#1a3040'], glow: '90,160,255',
    head: [[-96, -4], [-92, -66], [-56, -114], [0, -130], [58, -118], [98, -82], [112, -38], [114, -4], [110, 22], [116, 52], [110, 88], [96, 114], [70, 128], [32, 128], [0, 110], [-28, 86], [-64, 62], [-90, 32]],
    eyeN: [44, -4], eyeF: [97, -6], eyeW: 28, eyeH: 23, browY: -30, nose: [118, 38], mouth: [80, 84], mw: 0.95, ear: [-24, 10] },
  B: { skin: '#f2c6a2', skinS: '#d29a76', skinD: '#a06c50', blush: 'rgba(225,110,90,.2)',
    hair: '#6e4529', hairH: '#9a6a44', hairD: '#43281a', brow: '#4e301d', iris: ['#b9d6e8', '#5a86a8', '#1d3448'], glow: '255,200,60', beard: '#7a4e31', beardH: '#a0704a',
    head: [[-98, -2], [-94, -62], [-60, -112], [0, -128], [56, -118], [96, -84], [110, -40], [112, -6], [108, 18], [116, 50], [116, 90], [104, 120], [76, 138], [32, 138], [-6, 120], [-34, 98], [-66, 68], [-92, 34]],
    eyeN: [44, -4], eyeF: [97, -6], eyeW: 26, eyeH: 20, browY: -28, nose: [118, 38], mouth: [80, 84], mw: 1.12, ear: [-26, 12] },
  S: { skin: '#7c4b2e', skinS: '#5a3220', skinD: '#3e2114', blush: 'rgba(150,50,40,.16)',
    hair: '#100b08', hairH: '#3a2a20', brow: '#0e0806', iris: ['#8a5a32', '#3c220e', '#140a04'], glow: '255,40,40',
    head: [[-96, -6], [-92, -64], [-58, -114], [0, -130], [58, -118], [98, -82], [112, -38], [114, -4], [110, 20], [118, 52], [112, 88], [96, 114], [70, 128], [34, 128], [0, 110], [-28, 86], [-62, 62], [-90, 34]],
    eyeN: [44, -4], eyeF: [97, -6], eyeW: 28, eyeH: 23, browY: -30, nose: [118, 40], mouth: [80, 82], mw: 1.15, ear: [-24, 10] },
};
const HL = { G: 'R', E: 'M', L: 'L', Z: 'Z', B: 'B', S: 'S' };
// text that never mirrors: if the current transform flips, flip back around x
export function txt(ctx, s, x, y, stroke) { const m = ctx.getTransform(), neg = m.a * m.d - m.b * m.c < 0; ctx.save(); if (neg) { ctx.translate(x, y); ctx.scale(-1, 1); ctx.translate(-x, -y); }
  if (stroke) ctx.strokeText(s, x, y); ctx.fillText(s, x, y); ctx.restore(); }
// expression params: brow inner dy / outer dy, lid (1 open), slant (angry lid), pupil scale, mouth
const EXP = {
  smirk: { bi: 0, bo: -4, lid: 0.82, sl: 0.15, pu: 1, m: 'smirk' }, serious: { bi: 4, bo: -2, lid: 0.78, sl: 0.3, pu: 1, m: 'flat' },
  angry: { bi: 14, bo: -8, lid: 0.8, sl: 0.75, pu: 0.85, m: 'clench' }, shout: { bi: 10, bo: -10, lid: 1, sl: 0.6, pu: 0.75, m: 'shout' },
  yell: { bi: 14, bo: -12, lid: 1, sl: 0.7, pu: 0.65, m: 'yell' }, grin: { bi: -4, bo: -8, lid: 0.7, sl: 0.1, pu: 1, m: 'grin' },
  shock: { bi: -14, bo: -12, lid: 1.1, sl: 0, pu: 0.45, m: 'o' }, pain: { bi: -6, bo: 6, lid: 0, sl: 0, pu: 1, m: 'pain' },
  pant: { bi: -4, bo: 4, lid: 0.5, sl: 0, pu: 0.9, m: 'pant' }, talk: { bi: 0, bo: -4, lid: 0.85, sl: 0.1, pu: 1, m: 'flat' },
};
function exprOf(st) { const a = EXP[st.expr] || EXP.serious; if (!st.expr2 || st.ew == null || st.ew >= 1) return a; const b = EXP[st.expr2] || a, u = st.ew;
  const o = {}; for (const k in a) o[k] = typeof a[k] === 'number' ? lerp(b[k], a[k], u) : (u < 0.5 ? b[k] : a[k]); return o; }

// ---------- eye ----------
function eye(ctx, P, c, sx, E, st, t, blink, near) {
  const [x, y] = c, w = P.eyeW * sx, h0 = P.eyeH, g = st.eyeGlow || 0;
  if (E.lid < 0.05 || blink > 0.7) { // closed / pain: >< style arc
    if (E.m === 'pain') line(ctx, [[x - w, y - 10], [x, y + 2], [x + w, y - 12]], 7); else line(ctx, [[x - w, y], [x, y + 7], [x + w, y - 2]], 7);
    return; }
  const op = Math.min(E.lid, 1 - blink), top = -h0 * op, bot = h0 * 0.62 * Math.min(1, 0.6 + op * 0.5);
  const sl = E.sl * 12; // angry: inner (left/back for the near eye... both: inner = toward nose = +x side? inner corner is toward the nose; for 3/4 face the nose is +x of both eyes? no: between them)
  const inner = near ? 1 : -1; // inner corner side (x sign) — between the eyes
  const pin = [x + inner * w, y + 2], pout = [x - inner * w, y - 3];
  const topP = [[pout[0], pout[1]], [x - inner * w * 0.35, y + top - 2 + (near ? 0 : 0)], [x + inner * w * 0.45, y + top + sl * 0.9], [pin[0], pin[1] + sl * 0.2]];
  const botP = [[pin[0], pin[1]], [x + inner * w * 0.2, y + bot], [x - inner * w * 0.5, y + bot * 0.85], [pout[0], pout[1]]];
  const shape = () => { ctx.beginPath(); spline(ctx, topP, false, true); spline(ctx, botP, false, true); ctx.closePath(); };
  // sclera
  shape(); ctx.fillStyle = '#fbfaf7'; ctx.fill();
  ctx.save(); shape(); ctx.clip();
  const lk = (st.look || 0) * 5, ir = h0 * 0.78 * (near ? 1 : 0.92), ix = x + inner * 3 + lk, iy = y + 1;
  if (g > 0.05) { ctx.fillStyle = `rgba(${P.glow},${0.35 * g})`; ctx.fillRect(x - w, y - h0, 2 * w, 2 * h0); }
  ctx.beginPath(); ctx.ellipse(ix, iy, ir * 0.82 * sx, ir, 0, 0, TAU); ctx.fillStyle = g > 0.35 ? `rgb(${P.glow})` : P.iris[1]; ctx.fill();
  ctx.beginPath(); ctx.ellipse(ix, iy + ir * 0.35, ir * 0.6 * sx, ir * 0.55, 0, 0, TAU); ctx.fillStyle = g > 0.35 ? '#fff6d8' : P.iris[0]; ctx.globalAlpha = 0.75; ctx.fill(); ctx.globalAlpha = 1;
  ctx.fillStyle = g > 0.35 ? 'rgba(255,255,255,.95)' : P.iris[2]; ctx.beginPath(); ctx.ellipse(ix, iy, ir * 0.36 * E.pu * sx, ir * 0.44 * E.pu, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = 'rgba(30,20,40,.28)'; ctx.fillRect(x - w - 4, y + top - 6, 2 * w + 8, h0 * 0.42); // lid shadow
  ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.ellipse(ix - ir * 0.32 * sx, iy - ir * 0.38, ir * 0.24 * sx, ir * 0.22, 0, 0, TAU); ctx.fill();
  ctx.beginPath(); ctx.arc(ix + ir * 0.34 * sx, iy + ir * 0.4, ir * 0.11, 0, TAU); ctx.fill();
  ctx.restore();
  // outline: thick lash line on top + wing, thin lower lid
  ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.strokeStyle = INK;
  ctx.lineWidth = 7.5; spline(ctx, [[pout[0] - inner * 3, pout[1] + 1], ...topP.slice(1)], false); ctx.stroke();
  ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(pout[0] - inner * 1, pout[1]); ctx.lineTo(pout[0] - inner * 9, pout[1] - 6); ctx.stroke();
  ctx.lineWidth = 3.2; spline(ctx, [[x + inner * w * 0.3, y + bot + 1], [x - inner * w * 0.5, y + bot * 0.85 + 1], [pout[0] + inner * 2, pout[1] + 3]], false); ctx.stroke();
}
function brow(ctx, P, c, sx, E, near, thick) {
  const [x] = c, y = c[1] + P.browY, w = P.eyeW * sx * 1.12, inner = near ? 1 : -1;
  const pi = [x + inner * w, y + E.bi], po = [x - inner * w * 1.05, y + E.bo + 2], pm = [x - inner * w * 0.1, Math.min(pi[1], po[1]) - (E.sl > 0.5 ? 1 : 5)];
  const th = thick;
  inkFill(ctx, () => { ctx.beginPath(); ctx.moveTo(po[0], po[1]); ctx.quadraticCurveTo(pm[0], pm[1] - th * 0.4, pi[0], pi[1] - th * 0.3); ctx.lineTo(pi[0] + inner * 1, pi[1] + th * 0.8); ctx.quadraticCurveTo(pm[0], pm[1] + th * 0.9, po[0], po[1] + th * 0.45); ctx.closePath(); }, P.browC, 3);
}

// ---------- mouth ----------
function mouthD(ctx, P, E, st, who) {
  const [mx, my] = P.mouth, k = P.mw, mo = st.mo || 0; let m = E.m;
  if (mo > 0.1 && (m === 'flat' || m === 'smirk' || m === 'grin' || m === 'clench')) m = 'talk';
  const dark = '#5a1414', tongue = '#d8606a';
  ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  const teeth = (pts, fill = '#fff') => inkFill(ctx, () => spline(ctx, pts), fill, 6);
  if (m === 'smirk') { line(ctx, [[mx - 26 * k, my + 2], [mx, my + 8], [mx + 22 * k, my - 2], [mx + 32 * k, my - 14]], 6.5); line(ctx, [[mx + 28 * k, my - 18], [mx + 36 * k, my - 9]], 3.5); }
  else if (m === 'flat') line(ctx, [[mx - 22 * k, my + 4], [mx + 4, my + 3], [mx + 26 * k, my + 1]], 6);
  else if (m === 'grin' || m === 'clench') {
    const up = m === 'grin' ? 1 : -0.6, P1 = [[mx - 36 * k, my - 6 - 8 * up], [mx - 6, my - 4], [mx + 30 * k, my - 12 - 8 * up], [mx + 38 * k, my - 16 * up], [mx + 26 * k, my + 18], [mx, my + 24], [mx - 28 * k, my + 16]];
    teeth(P1);
    ctx.save(); spline(ctx, P1); ctx.clip(); ctx.strokeStyle = 'rgba(20,20,30,.8)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(mx - 40, my + 6); ctx.quadraticCurveTo(mx, my + 3, mx + 42, my + 2 - 4 * up); ctx.stroke();
    ctx.lineWidth = 2.4; for (let i = -3; i <= 3; i++) { ctx.beginPath(); ctx.moveTo(mx + i * 11 * k, my - 20); ctx.lineTo(mx + i * 11 * k + 1, my + 30); ctx.stroke(); }
    ctx.fillStyle = 'rgba(80,90,120,.25)'; ctx.fillRect(mx - 50, my + 10, 100, 20); ctx.restore();
    spline(ctx, P1); ctx.lineWidth = 6; ctx.strokeStyle = INK; ctx.stroke();
    if (m === 'grin') line(ctx, [[mx + 34 * k, my - 24], [mx + 44 * k, my - 10], [mx + 40 * k, my + 2]], 3.5, 'rgba(40,20,10,.7)');
  } else if (m === 'shout' || m === 'yell' || m === 'talk' || m === 'pant' || m === 'o') {
    let wd, ht; if (m === 'talk') { wd = 20 + mo * 10; ht = 6 + mo * 30; } else if (m === 'pant') { wd = 18; ht = 20 + 6 * Math.sin((st.t || 0) * 14); } else if (m === 'o') { wd = 13; ht = 20; } else { wd = m === 'yell' ? 36 : 32; ht = m === 'yell' ? 54 : 44; }
    wd *= k; const P1 = m === 'o' ? null : [[mx - wd, my - 6], [mx, my - 10], [mx + wd + 4, my - 8], [mx + wd * 0.8, my + ht * 0.7], [mx + 2, my + ht], [mx - wd * 0.8, my + ht * 0.7]];
    const path = () => { if (P1) spline(ctx, P1); else { ctx.beginPath(); ctx.ellipse(mx, my + 8, wd, ht * 0.6, 0, 0, TAU); } };
    path(); ctx.fillStyle = dark; ctx.fill();
    ctx.save(); path(); ctx.clip();
    if (m !== 'o') { ctx.fillStyle = '#fff'; ctx.fillRect(mx - wd - 10, my - 20, 2 * wd + 20, 12 + (m === 'talk' ? 0 : 3)); if (ht > 30) { ctx.beginPath(); ctx.ellipse(mx, my + ht + 6, wd * 0.7, 10, 0, 0, TAU); ctx.fill(); }
      ctx.fillStyle = tongue; ctx.beginPath(); ctx.ellipse(mx + 2, my + ht * 0.95, wd * 0.62, ht * 0.32, 0, 0, TAU); ctx.fill(); }
    ctx.restore(); path(); ctx.lineWidth = 6.5; ctx.strokeStyle = INK; ctx.stroke();
  } else if (m === 'pain') {
    const P1 = [[mx - 30 * k, my + 2], [mx + 34 * k, my - 4], [mx + 28 * k, my + 18], [mx - 24 * k, my + 20]];
    ctx.beginPath(); P1.forEach((p, i) => i ? ctx.lineTo(...p) : ctx.moveTo(...p)); ctx.closePath(); ctx.fillStyle = '#fff'; ctx.fill();
    ctx.save(); ctx.clip(); ctx.strokeStyle = INK; ctx.lineWidth = 3; ctx.beginPath(); for (let i = 0; i <= 8; i++) { const xx = mx - 30 * k + i * 8 * k; ctx.lineTo(xx, my + 9 + (i % 2 ? -7 : 7)); } ctx.stroke(); ctx.restore();
    ctx.beginPath(); P1.forEach((p, i) => i ? ctx.lineTo(...p) : ctx.moveTo(...p)); ctx.closePath(); ctx.lineWidth = 6; ctx.strokeStyle = INK; ctx.stroke();
  }
}

// ---------- hair ----------
function hairR(ctx, P, st, t, H) {
  const w = st.wind || 0;
  // skin fade on the sides (soft dark wash between hairline and ear) + line-up
  ctx.save(); spline(ctx, H); ctx.clip();
  const fadeP = [[-104, -40], [-80, -96], [-20, -122], [52, -110], [72, -62], [44, -50], [20, -46], [6, -30], [-4, 0], [-30, -6], [-70, 14], [-104, 20]];
  ctx.fillStyle = lg(ctx, 0, -70, 0, 14, [[0, 'rgba(36,26,20,.8)'], [0.55, 'rgba(36,26,20,.42)'], [1, 'rgba(36,26,20,0)']]); spline(ctx, fadeP); ctx.fill();
  ctx.restore();
  // top: short textured hair with sharp line-up at the temple/forehead
  const top = [[-100, -40], [-98, -84], [-70, -126], [-24, -146], [30, -148], [76, -128], [104, -98], [112, -72], [96, -70], [72, -64], [62, -52], [36, -60], [-10, -64], [-50, -60], [-80, -48]];
  const bumps = top.map((p, i) => i > 1 && i < 8 ? [p[0] + Math.sin(i * 2.1) * 3, p[1] - 4 - Math.abs(Math.sin(i * 1.7 + w * 0.3)) * 6] : p);
  inkFill(ctx, () => spline(ctx, bumps), P.hair);
  ctx.save(); spline(ctx, bumps); ctx.clip();
  ctx.fillStyle = P.hairH; spline(ctx, [[-50, -118], [0, -140], [58, -132], [86, -108], [40, -116], [-10, -120]]); ctx.fill();
  ctx.strokeStyle = 'rgba(120,95,80,.55)'; ctx.lineWidth = 3; for (let i = 0; i < 9; i++) { const x0 = -70 + i * 20, y0 = -90 - Math.sin(i * 0.6) * 30; ctx.beginPath(); ctx.arc(x0, y0, 7, Math.PI * 1.1, Math.PI * 1.9); ctx.stroke(); }
  ctx.restore();
  // crisp line-up edge highlight
  line(ctx, [[112, -72], [96, -70], [72, -64], [62, -52]], 3, 'rgba(255,230,200,.35)');
}
function hairM(ctx, P, st, t) {
  const w = st.wind || 0, b = w * 6;
  // swept-back volume; receding M hairline: high forehead, temple notch
  const sh = [[-110, -18], [-118, -70], [-96, -122], [-46, -152 - b * 0.3], [14, -164], [64, -152], [96, -124], [104, -104], [86, -102], [64, -92], [52, -72], [36, -82], [6, -86], [-26, -74], [-56, -54], [-76, -30], [-86, 0]];
  // flowing clumps off the back
  const clumps = [[[-104, -60], [-136 - b, -76], [-114, -40]], [[-110, -100], [-146 - b, -104], [-112, -74]], [[-80, -132], [-124 - b, -146], [-100, -112]]];
  for (const c of clumps) inkFill(ctx, () => spline(ctx, c), P.hairD, 6);
  inkFill(ctx, () => spline(ctx, sh), P.hair);
  ctx.save(); spline(ctx, sh); ctx.clip();
  ctx.fillStyle = P.hairD; spline(ctx, [[-120, -10], [-120, -70], [-80, -60], [-60, -30], [-70, 10]]); ctx.fill();
  ctx.fillStyle = P.hairH; spline(ctx, [[-60, -136], [10, -156], [70, -140], [90, -118], [30, -126], [-30, -116]]); ctx.fill();
  ctx.strokeStyle = 'rgba(40,24,14,.55)'; ctx.lineWidth = 3; for (let i = 0; i < 6; i++) { ctx.beginPath(); ctx.moveTo(90 - i * 8, -110 + i * 4); ctx.quadraticCurveTo(10 - i * 6, -150 + i * 10 - b, -100 + i * 4, -80 + i * 12); ctx.stroke(); }
  ctx.restore();
}

function hairL(ctx, P, st, t, H) { // Messi: longish brown hair, swept back/side, covering the nape
  const w = st.wind || 0, b = w * 8;
  const back = [[-56, 40], [-78 - b, 62], [-92 - b, 34], [-112 - b, 46], [-118 - b, 6], [-130 - b, -20], [-118 - b * 0.6, -86], [-82, -128], [-30, -142], [20, -146], [62, -136], [96, -110], [112, -84], [100, -78], [92, -64], [76, -74], [58, -60], [40, -76], [14, -66], [-8, -72], [-28, -54], [-44, -20], [-40, 20]];
  inkFill(ctx, () => spline(ctx, back), P.hair);
  ctx.save(); spline(ctx, back); ctx.clip();
  ctx.fillStyle = P.hairD; spline(ctx, [[-130, 60], [-130, -40], [-80, -40], [-50, 0], [-50, 60]]); ctx.fill();
  ctx.fillStyle = P.hairH; spline(ctx, [[-60, -130], [0, -148], [60, -136], [90, -110], [30, -118], [-30, -110]]); ctx.fill();
  ctx.strokeStyle = 'rgba(30,16,8,.6)'; ctx.lineWidth = 3; for (let i = 0; i < 7; i++) { ctx.beginPath(); ctx.moveTo(96 - i * 10, -100 + i * 3); ctx.quadraticCurveTo(0 - i * 8, -150 + i * 12 - b, -110 - b + i * 3, -40 + i * 12); ctx.stroke(); }
  ctx.restore();
  // fringe lock falling over the temple
  inkFill(ctx, () => spline(ctx, [[96, -110], [114, -70], [108, -44], [94, -66], [70, -78]]), P.hair, 5);
  inkFill(ctx, () => spline(ctx, [[40, -120], [66, -92], [58, -60], [46, -82], [20, -100]]), P.hair, 5);
  ctx.strokeStyle = P.hairD; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(-20, -140); ctx.quadraticCurveTo(10, -120, 30, -96); ctx.stroke(); // side parting
}
function hairZ(ctx, P, st, t, H) { // Zuck: short cropped curly cap, slight forward fringe
  const cap = [[-100, -20], [-104, -78], [-72, -126], [-20, -146], [40, -146], [86, -126], [110, -94], [116, -66], [100, -64], [84, -70], [60, -64], [30, -70], [0, -68], [-36, -56], [-66, -40], [-82, -14]];
  const bumpy = cap.map((p, i) => i > 0 && i < 8 ? [p[0], p[1] - 4 - Math.abs(Math.sin(i * 2.3)) * 7] : p);
  inkFill(ctx, () => spline(ctx, bumpy), P.hair);
  ctx.save(); spline(ctx, bumpy); ctx.clip();
  ctx.fillStyle = P.hairD; spline(ctx, [[-120, 0], [-116, -70], [-70, -60], [-56, -20], [-70, 10]]); ctx.fill();
  ctx.strokeStyle = P.hairH; ctx.lineWidth = 3.2; for (let i = 0; i < 22; i++) { const x0 = -86 + (i % 11) * 18, y0 = -120 + Math.floor(i / 11) * 30 + Math.sin(i) * 6; ctx.beginPath(); ctx.arc(x0, y0, 7, Math.PI * 0.9, Math.PI * 2.1); ctx.stroke(); }
  ctx.strokeStyle = 'rgba(30,16,8,.5)'; ctx.lineWidth = 2.4; for (let i = 0; i < 14; i++) { const x0 = -80 + i * 13, y0 = -96 - Math.sin(i * 0.4) * 26; ctx.beginPath(); ctx.arc(x0, y0, 6, 0.1, Math.PI * 0.9); ctx.stroke(); }
  ctx.restore();
}
function hairB(ctx, P, st, t, H) { // MrBeast: short brown hair, textured top with a forward-up quiff, short sides
  const w = st.wind || 0, b = w * 5;
  ctx.save(); spline(ctx, H); ctx.clip(); ctx.fillStyle = 'rgba(70,44,26,.5)'; spline(ctx, [[-106, -40], [-80, -100], [-20, -124], [40, -112], [50, -70], [10, -50], [-10, -20], [-40, -2], [-80, 14], [-106, 16]]); ctx.fill(); ctx.restore();
  const cap = [[-100, -30], [-106, -84], [-80, -128], [-30, -152], [26, -160 - b * 0.3], [72, -152], [104, -128], [122, -104], [112, -92], [96, -86], [78, -76], [60, -82], [34, -78], [4, -74], [-30, -62], [-62, -44], [-84, -20]];
  const bumpy = cap.map((p, i) => i > 1 && i < 8 ? [p[0] + Math.sin(i * 1.7) * 3, p[1] - 3 - Math.abs(Math.sin(i * 2.1 + w * 0.4)) * 6] : p);
  inkFill(ctx, () => spline(ctx, bumpy), P.hair);
  ctx.save(); spline(ctx, bumpy); ctx.clip();
  ctx.fillStyle = P.hairD; spline(ctx, [[-120, 0], [-118, -80], [-70, -70], [-52, -30], [-66, 10]]); ctx.fill();
  ctx.fillStyle = P.hairH; spline(ctx, [[-40, -134], [20, -156], [80, -142], [110, -114], [50, -122], [-10, -120]]); ctx.fill();
  ctx.strokeStyle = 'rgba(40,22,12,.6)'; ctx.lineWidth = 3; for (let i = 0; i < 9; i++) { ctx.beginPath(); ctx.moveTo(-70 + i * 20, -70 - i * 2); ctx.quadraticCurveTo(-60 + i * 22, -130 - Math.sin(i) * 8, -40 + i * 24 + b, -150 + i * 2); ctx.stroke(); }
  ctx.restore();
}
function hairS(ctx, P, st, t, H) { // Speed: skin fade + line-up, short dense twists on top
  ctx.save(); spline(ctx, H); ctx.clip();
  ctx.fillStyle = lg(ctx, 0, -80, 0, 16, [[0, 'rgba(14,9,7,.85)'], [0.55, 'rgba(14,9,7,.45)'], [1, 'rgba(14,9,7,0)']]); spline(ctx, [[-106, -40], [-80, -100], [-20, -124], [52, -112], [70, -66], [40, -54], [14, -48], [0, -26], [-10, 2], [-34, -2], [-72, 16], [-106, 22]]); ctx.fill();
  ctx.restore();
  const top = [[-100, -44], [-100, -92], [-70, -132], [-20, -150], [36, -152], [80, -134], [106, -104], [114, -76], [98, -72], [74, -66], [62, -56], [36, -62], [-10, -66], [-50, -62], [-80, -52]];
  inkFill(ctx, () => spline(ctx, top), P.hair);
  // twists: little coils poking out of the top edge + texture inside
  const tw = (x, y, r, a) => { ctx.save(); ctx.translate(x, y); ctx.rotate(a); ctx.beginPath(); ctx.ellipse(0, 0, r * 0.62, r, 0, 0, TAU); ctx.fillStyle = P.hair; ctx.fill(); ctx.lineWidth = 3.2; ctx.strokeStyle = INK; ctx.stroke();
    ctx.strokeStyle = 'rgba(120,96,80,.65)'; ctx.lineWidth = 1.8; for (const k of [-0.4, 0.15]) { ctx.beginPath(); ctx.moveTo(-r * 0.4, k * r); ctx.quadraticCurveTo(0, k * r - r * 0.35, r * 0.42, k * r + r * 0.1); ctx.stroke(); } ctx.restore(); };
  for (let i = 0; i < 13; i++) { const u = i / 12, an = Math.PI * (1.02 + u * 0.78), x = 4 + Math.cos(an) * 112, y = -88 + Math.sin(an) * 62 - 4; tw(x, y, 13 + (i % 3) * 2, an + Math.PI / 2 + Math.sin(i) * 0.2); }
  ctx.save(); spline(ctx, top); ctx.clip();
  for (let i = 0; i < 26; i++) { const x = -84 + (i % 9) * 22 + (Math.floor(i / 9) % 2) * 10, y = -128 + Math.floor(i / 9) * 22; tw(x, y, 10, 0.2 * Math.sin(i * 1.3)); }
  ctx.restore();
  line(ctx, [[114, -76], [98, -72], [74, -66], [62, -56]], 3, 'rgba(255,220,190,.3)');
}
function beardL(ctx, P, H) { // full short beard + moustache (drawn before the mouth)
  ctx.save(); spline(ctx, H); ctx.clip();
  const bd = [[-40, 0], [-20, 40], [10, 66], [40, 58], [60, 54], [78, 60], [96, 56], [116, 50], [130, 70], [130, 160], [-60, 160]];
  ctx.fillStyle = P.beard; spline(ctx, bd); ctx.fill();
  ctx.fillStyle = P.beardH; for (let i = 0; i < 90; i++) { const x = -20 + (i * 37 % 140), y = 60 + (i * 53 % 70); ctx.fillRect(x, y, 2.4, 5); }
  ctx.restore();
  spline(ctx, bd.slice(0, 8), false); ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(20,10,5,.7)'; ctx.stroke();
  inkFill(ctx, () => spline(ctx, [[56, 66], [78, 58], [104, 60], [112, 70], [96, 70], [78, 68], [60, 74]]), P.beard, 3); // moustache
}
// ---------- head ----------
const BL = (t, seed) => { const ph = (t * 0.31 + seed * 0.37) % 1; return ph < 0.03 ? 1 - Math.abs(ph / 0.015 - 1) : 0; };
export function head6(ctx, who, st, t) {
  const P = PEOPLE[who], E = exprOf(st), H = P.head; P.browC = P.brow;
  const blink = st.noBlink || st.eyeGlow > 0.3 || E.m === 'yell' || E.m === 'o' ? 0 : BL(t, { R: 1, M: 2, L: 3, Z: 4, B: 5, S: 6 }[who]);
  ctx.save(); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  // neck
  const nk = who !== 'M' ? [[-34, 60], [30, 92], [34, 160], [-30, 160]] : [[-38, 70], [30, 104], [36, 160], [-32, 160]];
  inkFill(ctx, () => { ctx.beginPath(); nk.forEach((p, i) => i ? ctx.lineTo(...p) : ctx.moveTo(...p)); ctx.closePath(); }, P.skinS);
  // face
  inkFill(ctx, () => spline(ctx, H), P.skin, 0);
  ctx.save(); spline(ctx, H); ctx.clip();
  // one hard shadow tone: back of head + under the jaw
  ctx.fillStyle = P.skinS; spline(ctx, [[-130, -140], [-30, -140], [-6, -60], [-14, 10], [10, 70], [60, 104], [120, 104], [120, 200], [-130, 200]]); ctx.fill();
  ctx.fillStyle = P.blush; ctx.beginPath(); ctx.ellipse(P.eyeN[0] - 4, P.eyeN[1] + 32, 18, 9, 0, 0, TAU); ctx.fill(); ctx.beginPath(); ctx.ellipse(P.eyeF[0] + 6, P.eyeF[1] + 32, 10, 7, 0, 0, TAU); ctx.fill();
  if (st.dmg) { const d = st.dmg; ctx.fillStyle = `rgba(120,50,110,${0.5 * d})`; ctx.beginPath(); ctx.ellipse(P.eyeF[0] + 4, P.eyeF[1] + 30, 16, 10, 0.3, 0, TAU); ctx.fill(); ctx.beginPath(); ctx.ellipse(10, -60, 22, 10, -0.3, 0, TAU); ctx.fill();
    line(ctx, [[60, -76], [72, -60], [68, -46]], 4, `rgba(170,20,20,${0.9 * d})`); }
  ctx.restore();
  // rim light inside the back edge
  const rimc = st.rimC || (st.rim ? `rgba(${st.rim},${(st.rimA || 0.8) * 0.8})` : null);
  if (rimc) { ctx.save(); spline(ctx, H); ctx.clip(); ctx.globalCompositeOperation = 'lighter'; ctx.translate(12, 6); spline(ctx, H); ctx.lineWidth = 14; ctx.strokeStyle = rimc; ctx.stroke(); ctx.restore(); }
  spline(ctx, H); ctx.lineWidth = LW + 1.5; ctx.strokeStyle = INK; ctx.stroke();
  // ear
  const [ex, ey] = P.ear; inkFill(ctx, () => { ctx.beginPath(); ctx.ellipse(ex, ey, 15, 23, 0.12, 0, TAU); }, P.skinS, 6);
  line(ctx, [[ex + 2, ey - 12], [ex - 6, ey - 2], [ex + 1, ey + 12]], 3.5, 'rgba(60,30,20,.8)');
  if (who === 'L' || who === 'B') beardL(ctx, P, H);
  if (who === 'S') { line(ctx, [[62, 66], [84, 60], [104, 64]], 3.5, 'rgba(14,8,6,.75)'); }
  if (who === 'R') hairR(ctx, P, st, t, H); else if (who === 'L') hairL(ctx, P, st, t, H); else if (who === 'Z') hairZ(ctx, P, st, t, H); else if (who === 'B') hairB(ctx, P, st, t, H); else if (who === 'S') hairS(ctx, P, st, t, H); else { // Musk front hair over the scalp
    const P2 = { ...P }; ctx.save(); hairMFront(ctx, P2, st); ctx.restore(); }
  // brows (heavy for Musk), eyes, nose, mouth
  eye(ctx, P, P.eyeN, 1, E, st, t, blink, true); eye(ctx, P, P.eyeF, 0.72, E, st, t, blink, false);
  const bt = who === 'M' ? 13 : who === 'S' ? 13 : 11; brow(ctx, P, P.eyeN, 1, E, true, bt); brow(ctx, P, P.eyeF, 0.72, E, false, bt * 0.9);
  if (E.sl > 0.5) line(ctx, [[P.eyeN[0] + 30, P.browY + P.eyeN[1] - 4], [P.eyeN[0] + 36, P.browY + P.eyeN[1] + 10]], 3, 'rgba(60,30,20,.6)');
  const [nx, ny] = P.nose; ctx.fillStyle = P.skinS; ctx.beginPath(); ctx.moveTo(nx - 8, ny - 24); ctx.quadraticCurveTo(nx + 6, ny - 6, nx, ny + 2); ctx.lineTo(nx - 12, ny + 4); ctx.closePath(); ctx.fill();
  line(ctx, [[nx - 4, ny - 20], [nx + 5, ny - 3], [nx - 2, ny + 3], [nx - 12, ny + 2]], 4.5);
  mouthD(ctx, P, E, { ...st, t }, who);
  if (who === 'M') { line(ctx, [[P.mouth[0] + 50, P.mouth[1] - 24], [P.mouth[0] + 44, P.mouth[1] + 2]], 3, 'rgba(120,70,50,.5)'); }
  if (who === 'R') line(ctx, [[70, 118], [84, 122]], 3, 'rgba(90,50,30,.6)');
  if (st.sweat) for (const [x, y, s] of [[-30, -50, 1], [110, -40, 0.8]]) { const yy = y + ((t * 40 * s) % 30); inkFill(ctx, () => { ctx.beginPath(); ctx.moveTo(x, yy - 14 * s); ctx.quadraticCurveTo(x + 9 * s, yy, x, yy + 9 * s); ctx.quadraticCurveTo(x - 9 * s, yy, x, yy - 14 * s); ctx.closePath(); }, '#cfeeff', 3); }
  if ((st.eyeGlow || 0) > 0.05) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, P.eyeN[0], P.eyeN[1], 60, P.glow, 0.5 * st.eyeGlow); glow(ctx, P.eyeF[0], P.eyeF[1], 45, P.glow, 0.4 * st.eyeGlow); ctx.restore(); }
  ctx.restore();
}
function hairMFront(ctx, P, st) {
  const b = (st.wind || 0) * 6;
  const sh = [[-90, -4], [-112 - b, -40], [-118 - b, -84], [-92, -124], [-44, -152 - b * 0.3], [14, -162], [62, -150], [92, -126], [98, -110], [80, -108], [60, -98], [50, -80], [34, -90], [4, -92], [-28, -80], [-52, -56], [-62, -26], [-60, -2]];
  inkFill(ctx, () => spline(ctx, sh), P.hair);
  ctx.save(); spline(ctx, sh); ctx.clip();
  ctx.fillStyle = P.hairD; spline(ctx, [[-110, -20], [-100, -80], [-70, -64], [-50, -30], [-60, 10]]); ctx.fill();
  ctx.fillStyle = P.hairH; spline(ctx, [[-56, -132], [10, -152], [66, -138], [88, -116], [30, -124], [-30, -112]]); ctx.fill();
  ctx.strokeStyle = 'rgba(40,24,14,.55)'; ctx.lineWidth = 3; for (let i = 0; i < 6; i++) { ctx.beginPath(); ctx.moveTo(88 - i * 9, -108 + i * 4); ctx.quadraticCurveTo(10 - i * 6, -146 + i * 10 - b, -96 + i * 4, -70 + i * 12); ctx.stroke(); }
  ctx.restore();
}

// ---------- busts (hook / end card) ----------
export function bust6(ctx, who, st, t) {
  const JC = { B: ['#2a7de1', '#174f9e'], S: ['#d4162d', '#8e0a1c'], R: ['#d4162d', '#8e0a1c'], M: ['#17181f', '#07070b'], L: ['#9fd6f6', '#5f9fcc'], Z: ['#8d929c', '#5f636c'] }[who], jer = JC[0], jerS = JC[1];
  const sh = [[-200, 420], [-190, 270], [-150, 200], [-60, 172], [40, 176], [130, 200], [196, 262], [210, 420]];
  inkFill(ctx, () => spline(ctx, sh, true), jer, 8);
  ctx.save(); spline(ctx, sh); ctx.clip();
  if (who === 'L') { ctx.fillStyle = '#ffffff'; for (const x of [-150, -50, 50, 150]) ctx.fillRect(x - 22, 150, 44, 300); }
  ctx.fillStyle = jerS; ctx.globalAlpha = who === 'L' ? 0.45 : 1; spline(ctx, [[-220, 440], [-210, 240], [-120, 200], [-80, 300], [-60, 440]]); ctx.fill(); ctx.globalAlpha = 1;
  ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
  if (who === 'B') { inkFill(ctx, () => spline(ctx, [[-150, 190], [-110, 150], [-20, 150], [60, 160], [40, 210], [-60, 220], [-130, 220]]), '#1f63bd', 6);
    line(ctx, [[-10, 214], [-16, 300]], 7, INK); line(ctx, [[30, 212], [38, 296]], 7, INK); line(ctx, [[-10, 214], [-16, 300]], 3.5, '#eef2ff'); line(ctx, [[30, 212], [38, 296]], 3.5, '#eef2ff');
    ctx.font = '62px MB'; ctx.lineWidth = 8; ctx.strokeStyle = INK; ctx.fillStyle = '#ffffff'; txt(ctx, 'BEAST', 60, 370, true); }
  else if (who === 'S') { line(ctx, [[-70, 178], [0, 236], [60, 182]], 16, INK); line(ctx, [[-70, 178], [0, 236], [60, 182]], 9, '#0f8a46');
    ctx.font = '120px MB'; ctx.lineWidth = 10; ctx.strokeStyle = INK; ctx.fillStyle = '#ffd96a'; txt(ctx, '7', 110, 380, true); }
  else if (who === 'R') { line(ctx, [[-70, 178], [0, 236], [60, 182]], 16, INK); line(ctx, [[-70, 178], [0, 236], [60, 182]], 9, '#0f8a46');
    ctx.font = '120px MB'; ctx.lineWidth = 10; ctx.strokeStyle = INK; ctx.fillStyle = '#ffd96a'; txt(ctx, '7', 110, 380, true); }
  else if (who === 'L') { line(ctx, [[-60, 176], [0, 214], [56, 180]], 14, INK); line(ctx, [[-60, 176], [0, 214], [56, 180]], 7, '#1b2a44');
    ctx.font = '104px MB'; ctx.lineWidth = 9; ctx.strokeStyle = '#ffffff'; ctx.fillStyle = '#111827'; txt(ctx, '10', 100, 370, true); }
  else if (who === 'Z') { line(ctx, [[-60, 176], [0, 206], [56, 180]], 14, INK); line(ctx, [[-60, 176], [0, 206], [56, 180]], 7, '#6f737c'); metaLogo(ctx, 100, 320, 1.6, st.xglow || 0); }
  else { line(ctx, [[-60, 176], [0, 206], [56, 180]], 14, INK); line(ctx, [[-60, 176], [0, 206], [56, 180]], 7, '#2a2b35');
    const xg = st.xglow || 0; ctx.save(); ctx.translate(100, 320); ctx.strokeStyle = xg > 0.2 ? '#dffaff' : '#d8d8e0'; ctx.lineWidth = 12; ctx.beginPath(); ctx.moveTo(-28, -28); ctx.lineTo(28, 28); ctx.stroke(); ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(28, -28); ctx.lineTo(-28, 28); ctx.stroke(); ctx.restore(); }
  ctx.restore();
  ctx.save(); ctx.translate(0, 30); head6(ctx, who, st, t); ctx.restore();
}
export function metaLogo(ctx, x, y, s, g = 0) { // infinity-loop mark (stylised)
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s); if (g > 0) glow(ctx, 0, 0, 50, '60,140,255', 0.7 * g);
  const P = () => { ctx.beginPath(); ctx.moveTo(0, 0); ctx.bezierCurveTo(10, -16, 26, -16, 26, 0); ctx.bezierCurveTo(26, 16, 10, 16, 0, 0); ctx.bezierCurveTo(-10, -16, -26, -16, -26, 0); ctx.bezierCurveTo(-26, 16, -10, 16, 0, 0); };
  P(); ctx.lineWidth = 10; ctx.strokeStyle = INK; ctx.stroke(); P(); ctx.lineWidth = 5.5; ctx.strokeStyle = g > 0.3 ? '#cfe4ff' : '#1877f2'; ctx.stroke(); ctx.restore();
}
export function ronaldoHead6(ctx, st, t) { if (st.bust) return bust6(ctx, 'R', st, t); head6(ctx, 'R', st, t); }
export function muskHead6(ctx, st, t) { if (st.bust) return bust6(ctx, 'M', st, t); head6(ctx, 'M', st, t); }
export function anyHead6(ctx, who, st, t) { if (st.bust) return bust6(ctx, who, st, t); head6(ctx, who, st, t); }

// =================== BODY (capsule limbs) ===================
export const BINK = 4.2;
function capsule(ctx, a, b, r) { const d = norm(sub(b, a)), an = Math.atan2(d[1], d[0]); ctx.beginPath(); ctx.arc(a[0], a[1], r, an + Math.PI / 2, an + Math.PI * 1.5); ctx.arc(b[0], b[1], r, an - Math.PI / 2, an + Math.PI / 2); ctx.closePath(); }
function capsuleT(ctx, a, b, ra, rb) { const d = norm(sub(b, a)), an = Math.atan2(d[1], d[0]), n = [-d[1], d[0]]; ctx.beginPath(); ctx.arc(a[0], a[1], ra, an + Math.PI / 2, an + Math.PI * 1.5); ctx.lineTo(b[0] - n[0] * rb, b[1] - n[1] * rb); ctx.arc(b[0], b[1], rb, an - Math.PI / 2, an + Math.PI / 2); ctx.lineTo(a[0] + n[0] * ra, a[1] + n[1] * ra); ctx.closePath(); }
// flat tube: ink, base, hard shadow band on the SHD side, thin highlight, rim on the shadow side
function tube(ctx, a, b, ra, rb, base, shade, SHD, rim, hi = 'rgba(255,255,255,.22)') {
  capsuleT(ctx, a, b, ra + BINK, rb + BINK); ctx.fillStyle = INK; ctx.fill();
  capsuleT(ctx, a, b, ra, rb); ctx.fillStyle = base; ctx.fill();
  ctx.save(); capsuleT(ctx, a, b, ra, rb); ctx.clip();
  const d = norm(sub(b, a)); let n = [-d[1], d[0]]; if (n[0] * SHD[0] + n[1] * SHD[1] < 0) n = [-n[0], -n[1]]; const r = Math.max(ra, rb);
  capsuleT(ctx, add(a, mul(n, r * 0.95)), add(b, mul(n, r * 0.95)), ra, rb); ctx.fillStyle = shade; ctx.fill();
  if (hi) { ctx.strokeStyle = hi; ctx.lineWidth = r * 0.28; ctx.beginPath(); const h0 = add(mix(a, b, 0.15), mul(n, -r * 0.5)), h1 = add(mix(a, b, 0.8), mul(n, -r * 0.5)); ctx.moveTo(h0[0], h0[1]); ctx.lineTo(h1[0], h1[1]); ctx.stroke(); }
  if (rim) { ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = rim; ctx.lineWidth = r * 0.45; ctx.beginPath(); const h0 = add(a, mul(n, r * 0.92)), h1 = add(b, mul(n, r * 0.92)); ctx.moveTo(h0[0], h0[1]); ctx.lineTo(h1[0], h1[1]); ctx.stroke(); }
  ctx.restore();
}
const PALB = {
  S: { skin: '#7c4b2e', skinS: '#5a3220', top: '#d4162d', topS: '#8e0a1c', trim: '#0f8a46', low: '#0f7a3e', lowS: '#064a24', sock: '#d4162d', sockS: '#8e0a1c', shoe: '#f4f4f6', shoeS: '#b0b4c0', acc: '#e7b23a', num: '7' },
  B: { skin: '#f2c6a2', skinS: '#d29a76', top: '#2a7de1', topS: '#174f9e', trim: '#0f3a7a', low: '#262b38', lowS: '#12151d', sock: '#262b38', sockS: '#12151d', shoe: '#f4f4f6', shoeS: '#a8adb8', acc: '#2a7de1', pants: true, hoodie: 1 },
  G: { skin: '#d9a172', skinS: '#a86e47', top: '#d4162d', topS: '#8e0a1c', trim: '#0f8a46', low: '#0f7a3e', lowS: '#064a24', sock: '#d4162d', sockS: '#8e0a1c', shoe: '#f4f4f6', shoeS: '#b0b4c0', acc: '#e7b23a', num: '7' },
  L: { skin: '#e8b48e', skinS: '#bd8461', top: '#a6dbf8', topS: '#6aa6d2', trim: '#1b2a44', low: '#16182a', lowS: '#07080f', sock: '#f2f4f8', sockS: '#a9b0c0', shoe: '#e9c341', shoeS: '#a5841c', acc: '#ffffff', num: '10', numC: '#111827', numS: '#ffffff', stripes: 1 },
  Z: { skin: '#f6dccb', skinS: '#d9b09a', top: '#8d929c', topS: '#5f636c', trim: '#6f737c', low: '#2b3550', lowS: '#161c2e', sock: '#2b3550', sockS: '#161c2e', shoe: '#d9dbe2', shoeS: '#8b8f9c', acc: '#1877f2', pants: true, meta: 1 },
  E: { skin: '#f1c7a5', skinS: '#cf9776', top: '#1b1c24', topS: '#08080c', trim: '#30323e', low: '#2c3448', lowS: '#171c2a', sock: '#2c3448', sockS: '#171c2a', shoe: '#1a1a20', shoeS: '#08080b', acc: '#55565f', pants: true },
};
const LR = { ua: 9.4, fa: 8.0, th: 11.2, sh: 9.4, tor: 18, sleeve: 10.8, shorts: 13 };
function fist6(ctx, p, d, r, C, back, palm, thumb) {
  const a = Math.atan2(d[1], d[0]); ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(a);
  if (thumb) { ctx.save(); ctx.rotate(-a); ctx.beginPath(); ctx.ellipse(0, -r * 1.2, r * 0.38, r * 0.75, 0, 0, TAU); ctx.lineWidth = BINK * 2; ctx.strokeStyle = INK; ctx.stroke(); ctx.fillStyle = C.skin; ctx.fill(); ctx.restore(); }
  if (palm) { ctx.beginPath(); ctx.ellipse(r * 0.4, 0, r * 1.25, r * 0.95, 0, 0, TAU); ctx.lineWidth = BINK * 2; ctx.strokeStyle = INK; ctx.stroke(); ctx.fillStyle = back ? C.skinS : C.skin; ctx.fill();
    ctx.beginPath(); ctx.ellipse(r * 0.2, -r * 0.95, r * 0.55, r * 0.32, -0.7, 0, TAU); ctx.stroke(); ctx.fill();
    ctx.strokeStyle = 'rgba(60,30,20,.6)'; ctx.lineWidth = 1.6; for (const k of [-0.35, 0.05, 0.45]) { ctx.beginPath(); ctx.moveTo(r * 0.9, k * r); ctx.lineTo(r * 1.55, k * r * 1.1); ctx.stroke(); } ctx.restore(); return; }
  ctx.beginPath(); ctx.arc(0, 0, r, 0, TAU); ctx.lineWidth = BINK * 2; ctx.strokeStyle = INK; ctx.stroke(); ctx.fillStyle = back ? C.skinS : C.skin; ctx.fill();
  ctx.save(); ctx.beginPath(); ctx.arc(0, 0, r, 0, TAU); ctx.clip(); ctx.fillStyle = C.skinS; ctx.beginPath(); ctx.arc(-r * 0.2, r * 0.75, r * 0.9, 0, TAU); ctx.fill(); ctx.restore();
  ctx.strokeStyle = 'rgba(40,20,15,.7)'; ctx.lineWidth = 1.8; ctx.beginPath(); ctx.arc(r * 0.15, -r * 0.05, r * 0.55, -0.9, 0.9); ctx.stroke();
  ctx.restore();
}
function smear6(ctx, pts, w, base) {
  if (!pts || pts.length < 3) return; let L = 0; for (let i = 1; i < pts.length; i++) L += len(sub(pts[i], pts[i - 1])); if (L < 50) return;
  ctx.save(); ctx.globalAlpha *= clamp((L - 50) / 70, 0, 1) * 0.75; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  for (let i = 0; i < pts.length - 1; i++) { const u = i / (pts.length - 1); ctx.strokeStyle = INK; ctx.lineWidth = w * 2 * (1 - u) + 4; ctx.beginPath(); ctx.moveTo(...pts[i]); ctx.lineTo(...pts[i + 1]); ctx.stroke(); }
  for (let i = 0; i < pts.length - 1; i++) { const u = i / (pts.length - 1); ctx.strokeStyle = base; ctx.lineWidth = w * 2 * (1 - u); ctx.beginPath(); ctx.moveTo(...pts[i]); ctx.lineTo(...pts[i + 1]); ctx.stroke(); }
  ctx.restore();
}
export function drawFighter6(ctx, J, st, t, SHD, SK) {
  const isG = st.who === 'G' || st.who === 'L' || st.who === 'S', isE = st.who === 'E', C = PALB[st.who], fc = J.fc, sc = J.sc;
  const rimRGB = st.rim || (st.who === 'G' || st.who === 'S' ? '255,150,120' : '110,215,255'), rim = `rgba(${rimRGB},${(st.rimA != null ? st.rimA : 0.8) * 0.85})`;
  ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round'; if (st.alpha != null) ctx.globalAlpha = st.alpha;
  if (st.rot) { const pv = J.Sp; ctx.translate(pv[0], pv[1]); ctx.rotate(st.rot); ctx.translate(-pv[0], -pv[1]); }
  if (st.spinX != null) { const sx = Math.sign(st.spinX) * Math.max(0.12, Math.abs(st.spinX)); ctx.translate(J.H[0], 0); ctx.scale(sx, 1); ctx.translate(-J.H[0], 0); }
  if (st.ss) { const s = st.ss; ctx.translate(s.px, s.py); ctx.rotate(s.a); ctx.scale(s.sx, s.sy); ctx.rotate(-s.a); ctx.translate(-s.px, -s.py); }
  const lag = st.lag || [0, 0], SM = st.smear || {};
  const dim = (back, a, b) => back ? b : a;
  const arm = (S, E, Hn, back, hand, key) => {
    smear6(ctx, SM[key], LR.fa * sc, back ? C.skinS : C.skin);
    const d = norm(sub(Hn, E));
    tube(ctx, S, E, LR.ua * sc, LR.ua * sc * 0.78, dim(back, C.skin, C.skinS), dim(back, C.skinS, '#5a3826'), SHD, back ? null : rim);
    tube(ctx, E, Hn, LR.fa * sc * 0.95, LR.fa * sc * 0.62, dim(back, C.skin, C.skinS), dim(back, C.skinS, '#5a3826'), SHD, back ? null : rim);
    // sleeve with flap
    const se = add(mix(S, E, 0.62), mul(lag, 0.25));
    tube(ctx, add(S, mul(norm(sub(E, S)), -4 * sc)), se, LR.sleeve * sc, LR.sleeve * sc * 1.04, dim(back, C.top, C.topS), dim(back, C.topS, '#000'), SHD, back ? null : rim);
    if (st.who === 'G' || st.who === 'S') { const dd = norm(sub(E, S)), nn = [-dd[1], dd[0]]; ctx.strokeStyle = C.trim; ctx.lineWidth = 3.2 * sc; ctx.beginPath(); ctx.moveTo(...add(se, mul(nn, LR.sleeve * sc))); ctx.lineTo(...sub(se, mul(nn, LR.sleeve * sc))); ctx.stroke(); }
    fist6(ctx, add(Hn, mul(d, 7 * sc)), d, 11.2 * sc, C, back, hand === 'palm', hand === 'thumb');
    if (st.cannon && !back && st.cannonFn) st.cannonFn(ctx, Hn, E);
  };
  const leg = (Hp, K, F, back, key) => {
    smear6(ctx, SM[key], LR.sh * sc, back ? C.shoeS : C.shoe);
    if (C.pants) { tube(ctx, Hp, K, LR.th * sc * 1.08, LR.th * sc, dim(back, C.low, C.lowS), dim(back, C.lowS, '#0a0c12'), SHD, back ? null : rim); tube(ctx, K, F, LR.sh * sc * 1.12, LR.sh * sc * 1.05, dim(back, C.low, C.lowS), dim(back, C.lowS, '#0a0c12'), SHD, back ? null : rim); }
    else { tube(ctx, Hp, K, LR.th * sc, LR.th * sc * 0.8, dim(back, C.skin, C.skinS), dim(back, C.skinS, '#5a3826'), SHD, back ? null : rim);
      const ks = mix(K, F, 0.08); tube(ctx, ks, F, LR.sh * sc * 1.0, LR.sh * sc * 0.68, dim(back, C.sock, C.sockS), dim(back, C.sockS, '#3a0008'), SHD, back ? null : rim);
      const kd = norm(sub(F, K)), kn = [-kd[1], kd[0]], b0 = mix(K, F, 0.14); ctx.strokeStyle = '#fff'; ctx.lineWidth = 3 * sc; ctx.beginPath(); ctx.moveTo(...add(b0, mul(kn, LR.sh * sc))); ctx.lineTo(...sub(b0, mul(kn, LR.sh * sc))); ctx.stroke();
      const hk = add(mix(Hp, K, 0.55), mul(lag, 0.2)); tube(ctx, add(Hp, mul(norm(sub(K, Hp)), -8 * sc)), hk, LR.shorts * sc, LR.shorts * sc * 1.05, dim(back, C.low, C.lowS), dim(back, C.lowS, '#02200f'), SHD, back ? null : rim); }
    // shoe: rounded blob pointing forward
    const d = norm(sub(F, K)); let fw = [-d[1], d[0]]; if (fw[0] * fc < 0) fw = [d[1], -d[0]]; const a = Math.atan2(fw[1], fw[0]);
    ctx.save(); ctx.translate(F[0], F[1]); ctx.rotate(a); const shoe = () => { ctx.beginPath(); ctx.moveTo(-12 * sc, -9 * sc); ctx.quadraticCurveTo(10 * sc, -13 * sc, 22 * sc, -2 * sc); ctx.quadraticCurveTo(30 * sc, 6 * sc, 22 * sc, 10 * sc); ctx.lineTo(-12 * sc, 10 * sc); ctx.quadraticCurveTo(-18 * sc, 0, -12 * sc, -9 * sc); ctx.closePath(); };
    shoe(); ctx.lineWidth = BINK * 2; ctx.strokeStyle = INK; ctx.stroke(); ctx.fillStyle = back ? C.shoeS : C.shoe; ctx.fill();
    ctx.save(); shoe(); ctx.clip(); ctx.fillStyle = back ? 'rgba(0,0,0,.25)' : 'rgba(0,0,0,.15)'; ctx.fillRect(-20 * sc, 4 * sc, 50 * sc, 8 * sc); if (isG) { ctx.fillStyle = C.acc; ctx.fillRect(-4 * sc, -8 * sc, 10 * sc, 12 * sc); } if (st.who === 'Z') { ctx.fillStyle = C.acc; ctx.fillRect(-10 * sc, 2 * sc, 26 * sc, 4 * sc); } ctx.restore();
    ctx.restore();
  };
  const H = J.H, S = J.Sh, side = [-J.dHi[1], J.dHi[0]];
  arm(J.ShB, J.eB, J.hB, true, st.handB || 'fist', 'hB');
  leg(J.HB, J.kB, J.fB, true, 'fB');
  leg(J.HF, J.kF, J.fF, false, 'fF');
  // torso: capsule from hem to shoulders, slightly wider at the chest; hem flaps with lag
  const hem = add(add(H, mul(J.dLo, -10 * sc)), mul(lag, 0.35)), top = add(S, mul(J.dHi, 2 * sc));
  const tr0 = LR.tor * 0.92 * sc, tr1 = LR.tor * 1.08 * sc;
  const tp = (keep, dx = 0, dy = 0) => { const mid = add(J.Sp, mul(lag, 0.12)); if (!keep) ctx.beginPath(); const d1 = norm(sub(mid, hem)), d2 = norm(sub(top, mid)); const n1 = [-d1[1], d1[0]], n2 = [-d2[1], d2[0]], nm = norm(add(n1, n2));
    const a0 = Math.atan2(d1[1], d1[0]), a1 = Math.atan2(d2[1], d2[0]), sh = p => [p[0] + dx, p[1] + dy], h = sh(hem), tt = sh(top), m = sh(mid);
    ctx.moveTo(h[0] + Math.cos(a0 + Math.PI / 2) * tr0, h[1] + Math.sin(a0 + Math.PI / 2) * tr0);
    ctx.arc(h[0], h[1], tr0, a0 + Math.PI / 2, a0 + Math.PI * 1.5); ctx.lineTo(...sub(m, mul(nm, (tr0 + tr1) / 2))); ctx.arc(tt[0], tt[1], tr1, a1 - Math.PI / 2, a1 + Math.PI / 2); ctx.lineTo(...add(m, mul(nm, (tr0 + tr1) / 2))); ctx.closePath(); };
  tp(); ctx.lineWidth = BINK * 2; ctx.strokeStyle = INK; ctx.stroke(); ctx.fillStyle = C.top; ctx.fill();
  ctx.save(); tp(); ctx.clip();
  if (C.stripes) { const dd = norm(sub(top, hem)), nn = [-dd[1], dd[0]]; ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 8 * sc; for (const o of [-16, 0, 16]) { ctx.beginPath(); ctx.moveTo(...add(add(hem, mul(nn, o * sc)), mul(dd, -30))); ctx.lineTo(...add(add(top, mul(nn, o * sc)), mul(dd, 30))); ctx.stroke(); } }
  ctx.beginPath(); ctx.rect(-1e4, -1e4, 2e4, 2e4); tp(true, -SHD[0] * tr1 * 0.8, -SHD[1] * tr1 * 0.8); ctx.fillStyle = C.topS; ctx.fill('evenodd');
  if (rim) { ctx.beginPath(); ctx.rect(-1e4, -1e4, 2e4, 2e4); tp(true, -SHD[0] * 5 * sc, -SHD[1] * 5 * sc); ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = rim; ctx.fill('evenodd'); ctx.globalCompositeOperation = 'source-over'; }
  ctx.strokeStyle = 'rgba(0,0,0,.25)'; ctx.lineWidth = 2 * sc; const p0 = mix(H, S, 0.3); ctx.beginPath(); ctx.moveTo(...add(p0, mul(side, 6 * sc))); ctx.quadraticCurveTo(...add(p0, mul(side, 14 * sc)), ...add(add(p0, mul(side, 18 * sc)), mul(J.dHi, 10 * sc))); ctx.stroke();
  if (st.who === 'G' || st.who === 'S') { ctx.strokeStyle = C.trim; ctx.lineWidth = 4 * sc; ctx.beginPath(); ctx.moveTo(...add(hem, mul(side, 30 * sc))); ctx.lineTo(...add(hem, mul(side, -30 * sc))); ctx.stroke(); }
  if (C.num) { const p = mix(H, S, 0.56); ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(J.l * fc); ctx.font = `${24 * sc}px MB`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineWidth = 4 * sc; ctx.strokeStyle = C.numS || INK; ctx.strokeText(C.num, fc * 4 * sc, 0); ctx.fillStyle = C.numC || '#ffd96a'; if (st.num7 > 0) { ctx.shadowColor = 'rgba(255,120,20,1)'; ctx.shadowBlur = 30 * st.num7 * sc; ctx.fillStyle = '#fff4c0'; } ctx.fillText(C.num, fc * 4 * sc, 0); ctx.restore(); }
  if (C.hoodie) { const p = mix(H, S, 0.55); ctx.save(); ctx.translate(p[0] + fc * 4 * sc, p[1]); ctx.rotate(J.l * fc); ctx.font = `${11 * sc}px MB`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineWidth = 3 * sc; ctx.strokeStyle = INK; ctx.fillStyle = '#ffffff'; txt(ctx, 'BEAST', 0, 0, true); ctx.restore();
    const cc = add(S, mul(J.dHi, -6 * sc)); for (const o of [-5, 6]) { const a0 = add(cc, mul(side, o * sc)); ctx.strokeStyle = '#eef2ff'; ctx.lineWidth = 2.2 * sc; ctx.beginPath(); ctx.moveTo(...a0); ctx.lineTo(...add(a0, mul(J.dLo, 26 * sc))); ctx.stroke(); } }
  if (C.meta) { const p = mix(H, S, 0.6); ctx.save(); ctx.translate(p[0] + fc * 5 * sc, p[1]); ctx.rotate(J.l * fc); metaLogo(ctx, 0, 0, 0.32 * sc, st.xglow || 0); ctx.restore(); }
  if (isE) { const p = mix(H, S, 0.6), xg = st.xglow || 0; ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(J.l * fc); const k = 7 * sc; if (xg > 0) glow(ctx, fc * 5 * sc, 0, 60 * sc * (1 + xg), '90,220,255', 0.75 * xg);
    ctx.strokeStyle = xg > 0.3 ? '#dffaff' : '#d8d8e2'; ctx.lineWidth = 3.6 * sc; ctx.beginPath(); ctx.moveTo(fc * 5 * sc - k, -k); ctx.lineTo(fc * 5 * sc + k, k); ctx.stroke(); ctx.lineWidth = 1.8 * sc; ctx.beginPath(); ctx.moveTo(fc * 5 * sc + k, -k); ctx.lineTo(fc * 5 * sc - k, k); ctx.stroke(); ctx.restore(); }
  if (st.dmg > 0.3) { for (let i = 0; i < 3; i++) { const q = add(mix(H, S, 0.2 + hash(i + (isG ? 1 : 5)) * 0.6), mul(side, (hash(i * 3 + 2) - 0.5) * 22 * sc)); ctx.fillStyle = C.skin; ctx.strokeStyle = INK; ctx.lineWidth = 2; ctx.beginPath(); for (let k2 = 0; k2 < 6; k2++) { const an = k2 / 6 * TAU, rr = (4 + hash(i * 6 + k2) * 4) * sc * st.dmg; ctx.lineTo(q[0] + Math.cos(an) * rr, q[1] + Math.sin(an) * rr); } ctx.closePath(); ctx.fill(); ctx.stroke(); } }
  ctx.restore();
  if (C.hoodie) { const hb = add(S, add(mul(J.dHi, 8 * sc), mul([fc, 0], -12 * sc))); tube(ctx, add(hb, [-10 * fc * sc, 0]), add(hb, [8 * fc * sc, -4 * sc]), 15 * sc, 13 * sc, C.topS, '#0d2f6e', SHD, null, null); }
  // head (draws its own neck)
  ctx.save(); const hs = SK.HR * sc / 118 * (st.hsq || 1); ctx.translate(J.Hd[0], J.Hd[1]); ctx.rotate(J.ha + (st.hrot || 0)); ctx.scale(fc * hs * (st.hsx || 1), hs / (st.hsx || 1));
  if (st.wind == null) st.wind = clamp((st.vel || [0, 0])[0] * fc * 0.0015, -1, 2.5) + Math.sin(t * 3.1) * 0.15;
  head6(ctx, HL[st.who], st, t);
  ctx.restore();
  // collar over the neck base
  { const cc = add(S, mul(J.dHi, 3 * sc)); ctx.strokeStyle = INK; ctx.lineWidth = 11 * sc; ctx.beginPath(); ctx.moveTo(...add(cc, mul(side, 13 * sc))); ctx.lineTo(...sub(cc, mul(side, 13 * sc))); ctx.stroke();
    ctx.strokeStyle = C.trim; ctx.lineWidth = 5 * sc; ctx.stroke(); }
  arm(J.ShF, J.eF, J.hF, false, st.hand || 'fist', 'hF');
  ctx.restore();
}
