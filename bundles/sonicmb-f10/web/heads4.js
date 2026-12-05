// v4 heads: painted illustrated head sprites (AI-generated in the reference style, aligned variants per expression)
// Drawn in the same head-local space as v3 (facing +x, eyes near (22,-2)/(84,-4), crown y~-150, chin y~+135).
import { TAU, clamp, glow, rg, hash } from './core.js';

const K = 0.30; // head-local units per sprite px
// eye midpoint (sprite px) -> local (53,-3); cut = local y below which the neck is clipped (collar covers it)
const SP = {
  R: { eye: [537, 502], eyes: [[440, 495], [635, 510]], cut: 205, cheek: [600, 700],
       map: { smirk: 'smirk', serious: 'smirk', grin: 'talk', talk: 'talk', angry: 'angry', yell: 'shout', shout: 'shout', pain: 'pain', shock: 'pain', pant: 'talk' } },
  M: { eye: [558, 510], eyes: [[453, 505], [663, 515]], cut: 205, cheek: [610, 720],
       map: { smirk: 'grin', serious: 'angry', grin: 'grin', talk: 'talk', angry: 'angry', yell: 'shout', shout: 'shout', pain: 'pain', shock: 'pain', pant: 'pain' } },
};
const NAMES = ['R_smirk', 'R_angry', 'R_shout', 'R_talk', 'R_pain', 'M_grin', 'M_angry', 'M_shout', 'M_talk', 'M_pain', 'R_bust_smirk', 'M_bust_grin', 'R_bust_angry', 'M_bust_angry'];
export const IMG = {};
const RIM = {};
export function loadHeads() {
  return Promise.all(NAMES.map(n => new Promise((res, rej) => { const im = new Image(); im.onload = () => { IMG[n] = im; res(); }; im.onerror = () => rej(new Error('sprite ' + n)); im.src = 'sprites/' + n + '.png'; })));
}
// rim-light crescent (white) for a sprite: alpha minus alpha shifted toward the light, half res
function rimMask(n) {
  if (RIM[n]) return RIM[n]; const im = IMG[n], s = 0.5, w = Math.ceil(im.width * s), h = Math.ceil(im.height * s);
  const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d');
  x.drawImage(im, 0, 0, w, h); x.globalCompositeOperation = 'destination-out'; x.drawImage(im, 9, 5, w, h);
  x.globalCompositeOperation = 'source-in'; x.fillStyle = '#fff'; x.fillRect(0, 0, w, h);
  RIM[n] = c; return c;
}
const TINT = {};
function tinted(n, rgb) {
  const key = n + rgb; if (TINT[key]) return TINT[key]; const m = rimMask(n); const c = document.createElement('canvas'); c.width = m.width; c.height = m.height;
  const x = c.getContext('2d'); x.drawImage(m, 0, 0); x.globalCompositeOperation = 'source-in'; x.fillStyle = `rgb(${rgb})`; x.fillRect(0, 0, c.width, c.height); TINT[key] = c; return c;
}
export function spriteFor(who, st) {
  const P = SP[who], ex = st.expr || (who === 'R' ? 'smirk' : 'grin'), mo = st.mo || 0;
  let v = P.map[ex] || P.map.smirk;
  if (mo > 0.1) { // lip-sync: closed / talk / shout by amplitude
    if (v === 'shout') v = 'shout';
    else if (mo > 0.5 || v === 'angry' && mo > 0.3) v = 'shout';
    else if (v !== 'pain') v = 'talk';
  }
  return who + '_' + v;
}
function head(ctx, who, st, t) {
  const P = SP[who], n = spriteFor(who, st), im = IMG[n]; if (!im) return;
  const ox = 53 - P.eye[0] * K, oy = -3 - P.eye[1] * K;
  ctx.save();
  ctx.beginPath(); ctx.rect(-400, -420, 800, 420 + P.cut); ctx.clip();
  ctx.drawImage(im, ox, oy, im.width * K, im.height * K);
  // rim light from the opponent / environment colour on the back-left edge
  if (st.rim && (st.rimA == null || st.rimA > 0.05)) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha *= clamp((st.rimA != null ? st.rimA : 0.8) * 0.9, 0, 1); ctx.drawImage(tinted(n, st.rim), ox, oy, im.width * K, im.height * K); ctx.restore(); }
  const L = (p) => [ox + p[0] * K, oy + p[1] * K];
  // damage (pain sprites already carry a bruise)
  const dmg = st.dmg || 0;
  if (dmg > 0.25 && !n.endsWith('pain')) {
    const c = L(P.cheek); ctx.save(); ctx.globalAlpha *= clamp((dmg - 0.25) * 1.2, 0, 0.8);
    ctx.fillStyle = rg(ctx, c[0], c[1], 0, 16, [[0, 'rgba(110,30,60,.55)'], [1, 'rgba(110,30,60,0)']]); ctx.beginPath(); ctx.ellipse(c[0], c[1], 16, 10, 0.3, 0, TAU); ctx.fill();
    ctx.strokeStyle = 'rgba(150,20,20,.8)'; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.moveTo(c[0] - 26, c[1] - 66); ctx.lineTo(c[0] - 18, c[1] - 56); ctx.lineTo(c[0] - 20, c[1] - 48); ctx.stroke();
    if (dmg > 0.6) { ctx.fillStyle = 'rgba(40,30,30,.18)'; for (let i = 0; i < 6; i++) { ctx.beginPath(); ctx.arc(c[0] - 60 + hash(i * 3.1) * 90, c[1] - 120 + hash(i * 5.7) * 120, 3 + hash(i) * 5, 0, TAU); ctx.fill(); } }
    ctx.restore();
  }
  ctx.restore();
  // glowing eyes
  const g = st.eyeGlow || 0;
  if (g > 0.05 && !n.endsWith('pain')) {
    const col = who === 'R' ? '255,190,70' : '110,225,255';
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    P.eyes.forEach((e, i) => { const p = L(e), s = i ? 0.8 : 1; glow(ctx, p[0], p[1], 34 * s * (0.6 + g), col, 0.55 * g); if (g > 0.4) { ctx.fillStyle = `rgba(255,250,230,${(g - 0.4) * 1.2})`; ctx.beginPath(); ctx.ellipse(p[0], p[1], 4.5 * s, 3.5 * s, 0, 0, TAU); ctx.fill(); } });
    ctx.restore();
  }
  if (st.sweat) for (const [x, y, s] of [[-10, -70, 1], [96, -60, 0.8], [30, -100, 0.7]]) { const yy = y + ((t * 40 * s) % 30);
    ctx.fillStyle = 'rgba(215,240,255,.85)'; ctx.strokeStyle = 'rgba(10,20,30,.7)'; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(x, yy - 10 * s); ctx.quadraticCurveTo(x + 6 * s, yy + 2, x, yy + 6 * s); ctx.quadraticCurveTo(x - 6 * s, yy + 2, x, yy - 10 * s); ctx.fill(); ctx.stroke(); }
}
// chest-up portrait sprites (hook / end card): drawn so the eye midpoint sits at local (53,-3) and the face matches head scale
const BUST = { R_bust_smirk: { eye: [577, 540], k: 0.285 }, M_bust_grin: { eye: [562, 532], k: 0.35 }, R_bust_angry: { eye: [584, 485], k: 0.366 }, M_bust_angry: { eye: [566, 527], k: 0.35 } };
export function bustSprite(ctx, name, st, t) {
  const im = IMG[name], B = BUST[name]; if (!im) return; const ox = 53 - B.eye[0] * B.k, oy = -3 - B.eye[1] * B.k;
  ctx.drawImage(im, ox, oy, im.width * B.k, im.height * B.k);
  if (st.rim) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha *= st.rimA != null ? st.rimA : 0.7; ctx.drawImage(tinted(name, st.rim), ox, oy, im.width * B.k, im.height * B.k); ctx.restore(); }
}
export function ronaldoHead(ctx, st, t) { if (st.bust) return bustSprite(ctx, st.expr === 'angry' ? 'R_bust_angry' : 'R_bust_smirk', st, t); head(ctx, 'R', st, t); }
export function muskHead(ctx, st, t) { if (st.bust) return bustSprite(ctx, st.expr === 'angry' ? 'M_bust_angry' : 'M_bust_grin', st, t); head(ctx, 'M', st, t); }
export { SP, K };
