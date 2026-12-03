// v3 semi-realistic illustrated heads (3/4 view facing +x, head-local units: crown y≈-150, chin y≈+140)
// Eyes stay near (22,-2) and (84,-4) so close-up shots (heartbeat / split eyes) keep working.
import { TAU, clamp, lerp, hash, rg, lg, glow, INK } from './core.js';

// ---------- path helpers ----------
export function spline(ctx, P, closed = true, tension = 0.5, keep = false) {
  const n = P.length; if (!keep) ctx.beginPath(); const g = i => closed ? P[(i + n) % n] : P[clamp(i, 0, n - 1)];
  ctx.moveTo(P[0][0], P[0][1]); const m = closed ? n : n - 1;
  for (let i = 0; i < m; i++) { const p0 = g(i - 1), p1 = g(i), p2 = g(i + 1), p3 = g(i + 2), k = tension / 3;
    ctx.bezierCurveTo(p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k, p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k, p2[0], p2[1]); }
  if (closed) ctx.closePath();
}
const S = (ctx, P, closed) => () => spline(ctx, P, closed);
function fillP(ctx, P, fill, ink = 0, a = 1) { spline(ctx, P); if (fill) { const ga = ctx.globalAlpha; ctx.globalAlpha = ga * a; ctx.fillStyle = fill; ctx.fill(); ctx.globalAlpha = ga; } if (ink) { ctx.strokeStyle = INK; ctx.lineWidth = ink; ctx.lineJoin = 'round'; ctx.stroke(); } }
function line(ctx, P, w, col, closed = false) { spline(ctx, P, closed); ctx.strokeStyle = col; ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.stroke(); }
function soft(ctx, x, y, rx, ry, rgba0, a = 1, rot = 0) { ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(rx, ry); ctx.globalAlpha *= a; ctx.fillStyle = rg(ctx, 0, 0, 0, 1, [[0, rgba0], [1, rgba0.replace(/[\d.]+\)$/, '0)')]]); ctx.beginPath(); ctx.arc(0, 0, 1, 0, TAU); ctx.fill(); ctx.restore(); }
const shift = (P, dx, dy) => P.map(p => [p[0] + dx, p[1] + dy]);

// ---------- people ----------
export const PPL = {
  R: { // Cristiano Ronaldo: sharp V jaw, high cheekbones, tanned, defined brows, skin-fade + textured dark top
    skin: '#d39a6c', skinL: '#efc296', skinS: '#a8683f', skinD: '#6e3c20', lip: '#a65a48', lipD: '#6a2c22', iris: ['#c99a5e', '#5a3417', '#1d0d05'], glow: '255,200,80',
    brow: '#1a110b', lash: '#0b0705',
    head: [[78, 128], [60, 141], [28, 134], [-8, 116], [-30, 94], [-46, 76], [-70, 60], [-96, 30], [-114, -24], [-104, -86], [-68, -134], [-8, -156], [52, -146], [90, -112], [104, -64], [108, -36], [101, -16], [110, 8], [109, 32], [101, 62], [96, 92], [90, 112]],
    jawLine: [[-30, 94], [-8, 116], [28, 134], [60, 141]],
    ear: [-50, 16, 1],
    eyes: [[22, -2, 40, 1], [84, -4, 25, 0.78]], // x, y, width, scale
    browY: -27, browK: 1.15,
    nose: { top: [54, -12], tip: [100, 46], ala: [78, 53], wid: 1 },
    mouth: [62, 84, 54], lidK: 0.88,
    chin: [70, 128],
    cheek: 1.0, // cheekbone hollow strength
  },
  E: { // Elon Musk: broad face, wide rounded jaw, light skin, heavy low brow, small eyes, receding swept-back brown hair
    skin: '#ecc3a2', skinL: '#fbe0c8', skinS: '#c69373', skinD: '#8f5f44', lip: '#c27f74', lipD: '#7a3a33', iris: ['#d9eef5', '#5f8fa6', '#1c3442'], glow: '120,230,255',
    brow: '#3a2618', lash: '#1e140e',
    head: [[88, 138], [62, 152], [22, 150], [-14, 138], [-42, 118], [-58, 92], [-80, 66], [-106, 30], [-122, -26], [-110, -92], [-70, -140], [-4, -160], [58, -150], [96, -112], [108, -64], [110, -38], [105, -18], [115, 8], [117, 40], [114, 74], [110, 104], [102, 126]],
    jawLine: [[-42, 118], [-14, 138], [22, 150], [62, 152]],
    ear: [-56, 18, 1.05],
    eyes: [[22, 0, 33, 0.95], [84, -2, 21, 0.72]],
    browY: -19, browK: 1.25,
    nose: { top: [54, -10], tip: [103, 52], ala: [79, 59], wid: 1.2 },
    mouth: [64, 92, 58], lidK: 0.8,
    chin: [74, 136],
    cheek: 0.45,
  },
};

// ---------- eyes + brows ----------
const BROW = { // [inner dy, mid dy, outer dy, thickness]
  serious: [4, 0, 2, 1], smirk: [2, -2, 0, 1], grin: [-2, -5, -2, 1], talk: [0, -3, 0, 1], angry: [10, -2, -6, 1.12], yell: [9, -4, -8, 1.15], shout: [8, -4, -7, 1.12],
  pain: [-8, -4, 4, 1.05], shock: [-12, -14, -8, 0.95], pant: [-4, -5, 2, 1],
};
const LID = { // [upper open, lower, squint]
  serious: [0.78, 1, 0.1], smirk: [0.66, 0.95, 0.2], grin: [0.6, 0.8, 0.35], talk: [0.8, 1, 0.1], angry: [0.6, 1, 0.3], yell: [0.92, 1, 0.1], shout: [0.9, 1, 0.1], pain: [0.12, 0.7, 0.9], shock: [1.08, 1.05, 0], pant: [0.42, 0.9, 0.3],
};
function eyes(ctx, Pp, st, t) {
  const ex = st.expr || 'serious', g = st.eyeGlow || 0, B = BROW[ex] || BROW.serious, L = LID[ex] || LID.serious;
  const blink = (() => { const ph = (t * 0.37 + (st.seed || 0) * 0.13) % 1; return ph < 0.03 && ex !== 'shock' && ex !== 'yell' && g < 0.3 ? 1 - Math.abs(ph / 0.015 - 1) : 0; })();
  for (let k = 0; k < 2; k++) {
    const [x, y, w, s] = Pp.eyes[k], far = k === 1, hw = w / 2, x0 = x - hw, x1 = x + hw;
    // socket shadow
    soft(ctx, x + 2, y - 4, w * 0.75, 20 * s, `rgba(${far ? '90,45,25' : '90,45,25'},.30)`);
    if (g > 0.05) glow(ctx, x, y, 46 * (0.5 + g) * s, Pp.glow, 0.45 * g);
    // brow
    const by = Pp.browY - 2 + (far ? -2 : 0), bt = 9 * Pp.browK * B[3] * s;
    const bi = far ? [x0 - 3, y + by + 4 + B[0] * 0.7] : [x0 - 7, y + by + 4 + B[0]], bm = [x + (far ? 2 : w * 0.12), y + by + B[1] - 2], bo = [x1 + (far ? 3 : 7), y + by + 6 + B[2]];
    const bp = far ? [bi, bm, bo, [bo[0] - 3, bo[1] + bt * 0.55], [bm[0], bm[1] + bt * 0.9], [bi[0] + 2, bi[1] + bt]] : [[bi[0], bi[1] + 1], bm, bo, [bo[0] - 4, bo[1] + bt * 0.5], [bm[0], bm[1] + bt], [bi[0] + 3, bi[1] + bt * 1.15]];
    fillP(ctx, bp, Pp.brow); ctx.save(); spline(ctx, bp); ctx.clip(); ctx.strokeStyle = 'rgba(120,90,70,.35)'; ctx.lineWidth = 1.4;
    for (let i = 0; i < 9; i++) { const u = i / 8, p = [lerp(bi[0], bo[0], u), lerp(bi[1], bo[1], u) + bt * 0.6]; ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(p[0] + 7, p[1] - 6); ctx.stroke(); } ctx.restore();
    if (B[0] > 5 && !far) { line(ctx, [[x0 - 12, y + by - 4], [x0 - 9, y + by + 6]], 2, 'rgba(80,40,25,.5)'); line(ctx, [[x0 - 18, y + by - 2], [x0 - 15, y + by + 8]], 1.6, 'rgba(80,40,25,.35)'); }
    // eye opening
    let up = 13 * s * (Pp.lidK || 1) * L[0] * (1 - blink * 0.95), lo = 8 * s * L[1] * (1 - blink * 0.6); if (ex === 'pain') { up = 2; lo = 3; }
    const sl = L[2] * 4;
    const top = [[x0, y + 2], [x0 + w * 0.3, y - up + sl * 0.3], [x0 + w * 0.68, y - up + 1 + sl], [x1, y - 1 + sl * 0.5]];
    const bot = [[x1, y - 1 + sl * 0.5], [x0 + w * 0.6, y + lo], [x0 + w * 0.25, y + lo * 0.8], [x0, y + 2]];
    const shape = [...top, ...bot.slice(1, 3)];
    // upper lid crease + lid fold
    if (ex !== 'pain') line(ctx, [[x0 + 2, y - up * 0.6], [x0 + w * 0.45, y - up - 7 * s], [x1 + 2, y - up * 0.25 - 4]], 2.2 * s, 'rgba(70,35,20,.55)');
    if (up > 3) {
      fillP(ctx, shape, '#f4ece4');
      ctx.save(); spline(ctx, shape); ctx.clip();
      ctx.fillStyle = 'rgba(150,110,100,.45)'; ctx.fillRect(x0 - 5, y - up - 6, w + 10, up * 0.55 + 3);
      const ir = (ex === 'shock' ? 6.5 : 9.5) * s, ix = x + (far ? 3 : 4) * s + (st.look || 0) * 4, iy = y + 1;
      ctx.fillStyle = rg(ctx, ix, iy - ir * 0.2, 0, ir, g > 0.3 ? [[0, '#ffffff'], [0.35, `rgb(${Pp.glow})`], [1, `rgba(${Pp.glow},.9)`]] : [[0, Pp.iris[0]], [0.55, Pp.iris[1]], [1, Pp.iris[2]]]);
      ctx.beginPath(); ctx.ellipse(ix, iy, ir * (far ? 0.75 : 0.92), ir, 0, 0, TAU); ctx.fill(); ctx.strokeStyle = 'rgba(10,5,5,.75)'; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.fillStyle = g > 0.3 ? 'rgba(255,255,240,.95)' : '#070302'; ctx.beginPath(); ctx.ellipse(ix, iy, ir * 0.38 * (far ? 0.75 : 1), ir * 0.42, 0, 0, TAU); ctx.fill();
      ctx.fillStyle = 'rgba(0,0,0,.4)'; ctx.fillRect(x0 - 4, y - up - 4, w + 8, up * 0.5 + 2); // lid shadow on eyeball
      ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(ix + ir * 0.3, iy - ir * 0.35, 2.6 * s, 0, TAU); ctx.fill();
      ctx.restore();
      // upper lash line (thick), lower lid (thin)
      line(ctx, top, (far ? 3.6 : 4.4) * s, Pp.lash); line(ctx, [[x1 - 1, y + sl * 0.5], [x1 + 4 * s, y - 3 * s]], 2.2 * s, Pp.lash);
      line(ctx, [bot[0], bot[1], bot[2]], 1.6 * s, 'rgba(70,35,25,.65)');
    } else { line(ctx, [[x0, y + 1], [x, y + 3 + lo * 0.3], [x1, y - 1]], 4 * s, Pp.lash); line(ctx, [[x0 + 3, y + 7], [x1 - 3, y + 5]], 1.5, 'rgba(70,35,25,.5)'); }
    // under-eye bag
    line(ctx, [[x0 + 5, y + lo + 6 * s], [x, y + lo + 9 * s], [x1 - 2, y + lo + 4 * s]], 1.6 * s, `rgba(110,60,40,${ex === 'pant' || ex === 'pain' ? 0.6 : 0.3})`);
  }
}

// ---------- nose ----------
function nose(ctx, Pp, st) {
  const N = Pp.nose, [tx, ty] = N.tip, w = N.wid, top = N.top, mid = [lerp(top[0], tx, 0.5) + 3, lerp(top[1], ty, 0.5)];
  // near side-plane of the nose: soft shadow wedge from the inner eye corner down to the wing
  ctx.save(); spline(ctx, [[top[0] - 1, top[1] + 6], [mid[0] - 3, mid[1]], [tx - 8, ty - 4], [N.ala[0] + 2, N.ala[1] - 10], [top[0] - 6, top[1] + 30]]); ctx.fillStyle = 'rgba(130,60,30,.22)'; ctx.fill(); ctx.restore();
  soft(ctx, N.ala[0] - 4, N.ala[1] + 10, 22 * w, 7, 'rgba(100,45,25,.45)'); // cast shadow under the nose
  // wing + nostril
  fillP(ctx, [[N.ala[0] - 11 * w, N.ala[1] - 4], [N.ala[0] - 3, N.ala[1] - 14 * w], [N.ala[0] + 10, N.ala[1] - 9], [N.ala[0] + 9, N.ala[1] + 4], [N.ala[0] - 3, N.ala[1] + 5]], Pp.skin);
  line(ctx, [[N.ala[0] - 1, N.ala[1] - 13 * w], [N.ala[0] - 12 * w, N.ala[1] - 5], [N.ala[0] - 7, N.ala[1] + 5], [N.ala[0] + 4, N.ala[1] + 5]], 2.6, 'rgba(60,25,12,.85)');
  fillP(ctx, [[N.ala[0] + 5, N.ala[1] + 1], [N.ala[0] + 14, N.ala[1] - 2], [N.ala[0] + 18, N.ala[1] + 2], [N.ala[0] + 9, N.ala[1] + 4]], '#3a160c');
  // profile line of the bridge (faint at the top, inked toward the tip) + tip underside
  const m2 = [lerp(top[0], tx, 0.62) + 3, lerp(top[1], ty, 0.62)];
  line(ctx, [m2, [tx - 2, ty - 8], [tx + 1, ty]], 2.6, 'rgba(20,10,8,.9)');
  line(ctx, [[tx + 1, ty], [tx - 3, ty + 7], [tx - 12, ty + 8], [N.ala[0] + 16, N.ala[1] + 2]], 2.6, INK);
  ctx.save(); ctx.globalCompositeOperation = 'screen'; line(ctx, [[top[0] + 6, top[1] + 12], [tx - 7, ty - 12]], 3.5, 'rgba(255,235,210,.4)'); soft(ctx, tx - 6, ty - 3, 6, 5, 'rgba(255,240,220,.8)'); ctx.restore();
}

// ---------- mouth ----------
function mouth(ctx, Pp, st) {
  const ex = st.expr || 'serious', mo = st.mo || 0, [mx, my, mw] = Pp.mouth, a = mx - mw * 0.55, b = mx + mw * 0.45; // near corner a, far corner b
  const lipLine = (P, w = 3) => line(ctx, P, w, Pp.lipD);
  const philtrum = () => line(ctx, [[mx + 4, my - 22], [mx + 2, my - 9]], 1.8, 'rgba(110,55,35,.4)');
  const lowerLip = (y0, k = 1) => { soft(ctx, mx, y0 + 10 * k, mw * 0.38, 6 * k, 'rgba(110,50,35,.35)'); soft(ctx, mx + 2, y0 + 4 * k, mw * 0.25, 3, 'rgba(255,220,200,.35)'); soft(ctx, mx, y0 + 22 * k, mw * 0.3, 6, 'rgba(90,40,25,.35)'); };
  const open = (h, wid, teethTop, teethBot, tongue = 0.6, cornerUp = 0) => {
    const A = [a - (wid - 1) * 10, my - cornerUp], Bc = [b + (wid - 1) * 6, my - 2 - cornerUp];
    const O = [A, [mx - mw * 0.15, my - 6 - h * 0.08], [mx + mw * 0.2, my - 6 - h * 0.08], Bc, [mx + mw * 0.25, my + h * 0.85], [mx - mw * 0.2, my + h * 0.9]];
    fillP(ctx, O, '#2b0907', 3.2);
    ctx.save(); spline(ctx, O); ctx.clip();
    if (tongue) soft(ctx, mx, my + h * 0.85, mw * 0.4, h * 0.35, 'rgba(200,80,90,.95)');
    if (teethTop) { ctx.fillStyle = '#f3eee6'; ctx.beginPath(); ctx.rect(a - 10, my - 20, mw * 1.3, 6 + teethTop * h); ctx.fill(); ctx.strokeStyle = 'rgba(120,100,90,.5)'; ctx.lineWidth = 1.2; for (let i = 1; i < 6; i++) { const x = lerp(a, b, i / 6); ctx.beginPath(); ctx.moveTo(x, my - 12); ctx.lineTo(x + 1, my - 4 + teethTop * h); ctx.stroke(); } }
    if (teethBot) { ctx.fillStyle = '#e6dfd4'; ctx.fillRect(a - 10, my + h * (1 - teethBot) - 2, mw * 1.3, h * teethBot + 20); }
    ctx.restore();
    // lips
    line(ctx, [[A[0] + 2, A[1] - 2], [mx - 10, my - 11 - h * 0.08], [mx + 4, my - 9 - h * 0.08], [mx + 14, my - 11 - h * 0.08], [Bc[0] - 2, Bc[1] - 2]], 3.5, Pp.lip);
    lowerLip(my + h * 0.9 - 6, 0.8); philtrum();
  };
  if (mo > 0.08 && ['smirk', 'serious', 'grin', 'talk', 'angry'].includes(ex)) return open(8 + mo * 34, 1, 0.25, 0.1, 0.5);
  switch (ex) {
    case 'smirk': { // one corner (far/right) pulled up, slight dimple
      fillP(ctx, [[a, my + 2], [mx - 6, my - 9], [mx + 8, my - 8], [b + 2, my - 12], [mx + 6, my - 2], [mx - 10, my - 1]], Pp.lip, 0, 0.6);
      lipLine([[a, my + 2], [mx - 8, my + 1], [mx + 12, my - 1], [b + 4, my - 12]]); line(ctx, [[b + 2, my - 15], [b + 7, my - 6]], 2, 'rgba(90,40,25,.6)');
      line(ctx, [[a - 4, my - 2], [a - 1, my + 5]], 1.8, 'rgba(90,40,25,.45)');
      lowerLip(my); philtrum(); break; }
    case 'serious': case 'talk':
      fillP(ctx, [[a, my], [mx - 6, my - 8], [mx + 8, my - 7], [b, my - 2], [mx + 6, my + 1], [mx - 10, my + 1]], Pp.lip, 0, 0.6);
      lipLine([[a, my + 1], [mx - 6, my + 2], [mx + 10, my + 1], [b, my - 1]]); lowerLip(my); philtrum(); break;
    case 'grin': // closed-teeth confident grin (Musk) / open smile
      open(16, 1.05, 0.9, 0, 0, 8); line(ctx, [[a - 8, my - 22], [a - 12, my - 4], [a - 6, my + 10]], 2, 'rgba(110,55,35,.45)'); break;
    case 'angry': open(14, 1.0, 0.55, 0.45, 0, -2); break;
    case 'pain': open(14, 1.08, 0.5, 0.5, 0, -4); line(ctx, [[a - 10, my - 18], [a - 6, my + 8]], 2, 'rgba(110,55,35,.5)'); break;
    case 'shout': open(42, 1.05, 0.22, 0.15, 0.7, 2); break;
    case 'yell': open(52, 1.12, 0.2, 0.14, 0.75, 3); break;
    case 'shock': { const h = 30 + mo * 10; const O = [[mx - 18, my - 4], [mx + 10, my - 8], [mx + 22, my + 6], [mx + 12, my + h], [mx - 14, my + h - 2], [mx - 22, my + 10]]; fillP(ctx, O, '#2b0907', 3); lowerLip(my + h - 10, 0.7); philtrum(); break; }
    case 'pant': open(22 + mo * 12, 1.0, 0.25, 0.1, 0.7); break;
    default: lipLine([[a, my], [b, my]]);
  }
}

// ---------- shared head ----------
function bust(ctx, who) {
  const P = [[-210, 420], [-190, 270], [-120, 212], [-46, 186], [10, 180], [70, 190], [150, 214], [220, 290], [240, 420]];
  if (who === 'R') { fillP(ctx, P, lg(ctx, 0, 180, 0, 420, [[0, '#d3132b'], [1, '#7c0617']]), 7); line(ctx, [[-70, 188], [0, 226], [64, 194]], 16, '#0f8a46'); line(ctx, [[-70, 188], [0, 226], [64, 194]], 4, '#c8102e');
    ctx.save(); spline(ctx, P); ctx.clip(); soft(ctx, -150, 330, 90, 120, 'rgba(60,0,10,.5)'); soft(ctx, 120, 260, 70, 40, 'rgba(255,170,160,.25)'); ctx.restore(); }
  else { fillP(ctx, P, lg(ctx, 0, 180, 0, 420, [[0, '#24252e'], [1, '#0a0a10']]), 7); line(ctx, [[-60, 190], [0, 214], [60, 194]], 10, '#30323e');
    ctx.save(); spline(ctx, P); ctx.clip(); soft(ctx, 120, 260, 70, 40, 'rgba(160,180,220,.18)'); ctx.restore(); }
}
function headCore(ctx, Pp, st, t, hairBack, hairFront) {
  const dmg = st.dmg || 0; if (st.bust) bust(ctx, Pp === PPL.R ? 'R' : 'E');
  // neck (only the visible part above the collar)
  const nk = [[-48, 60], [-58, 160], [-50, 200], [44, 200], [50, 150], [56, 118]];
  fillP(ctx, nk, Pp.skin, 7);
  ctx.save(); spline(ctx, nk); ctx.clip(); soft(ctx, 20, 130, 110, 40, 'rgba(60,25,10,.75)'); ctx.fillStyle = 'rgba(80,35,15,.25)'; ctx.fillRect(-80, 60, 50, 200);
  line(ctx, [[-6, 150], [20, 200]], 3, 'rgba(80,35,15,.35)'); ctx.restore(); // sternocleidomastoid
  if (hairBack) hairBack();
  const head = S(ctx, Pp.head);
  // base + light
  head(); ctx.fillStyle = Pp.skin; ctx.fill();
  ctx.save(); head(); ctx.clip();
  ctx.fillStyle = rg(ctx, 70, -40, 10, 190, [[0, Pp.skinL], [0.55, Pp.skinL + '00'], [1, Pp.skin + '00']]); ctx.fillRect(-160, -200, 320, 380);
  // side plane of the head (behind the cheek turn line) a step darker
  ctx.fillStyle = lg(ctx, -60, 0, 6, 0, [[0, Pp.skinS + 'b0'], [0.7, Pp.skinS + '60'], [1, Pp.skinS + '00']]); ctx.fillRect(-160, -200, 170, 380);
  soft(ctx, -60, 20, 70, 90, `rgba(70,30,10,.25)`);
  // cheekbone hollow (diagonal soft shadow under the zygomatic)
  soft(ctx, 24, 52, 44, 12, 'rgba(120,60,35,.42)', Pp.cheek, -0.5); soft(ctx, 92, 56, 14, 22, 'rgba(110,55,30,.4)', Pp.cheek, 0);
  // cheekbone highlights
  soft(ctx, 40, 22, 30, 12, 'rgba(255,230,200,.5)', 1, -0.3); soft(ctx, 98, 18, 9, 16, 'rgba(255,230,200,.45)');
  // forehead highlight, temple shadow
  soft(ctx, 60, -88, 46, 26, 'rgba(255,238,215,.45)'); soft(ctx, 2, -60, 26, 40, 'rgba(90,40,20,.25)');
  // jaw underside shadow + chin highlight
  ctx.save(); spline(ctx, [...Pp.jawLine.map(p => [p[0], p[1] - 16]), [100, 160], [-60, 160]]); ctx.globalAlpha = 0.45; ctx.fillStyle = Pp.skinD; ctx.fill(); ctx.restore();
  soft(ctx, Pp.chin[0], Pp.chin[1] - 10, 18, 10, 'rgba(255,230,205,.5)');
  // nasolabial folds
  line(ctx, [[Pp.nose.ala[0] - 14, Pp.nose.ala[1] + 2], [Pp.mouth[0] - Pp.mouth[2] * 0.6, Pp.mouth[1] - 4], [Pp.mouth[0] - Pp.mouth[2] * 0.62, Pp.mouth[1] + 12]], 2.2, 'rgba(110,55,30,.38)');
  if (Pp === PPL.E) { soft(ctx, 10, 104, 40, 26, 'rgba(150,90,60,.25)'); line(ctx, [[Pp.chin[0] + 2, Pp.chin[1] - 2], [Pp.chin[0] + 4, Pp.chin[1] + 8]], 1.8, 'rgba(120,60,40,.45)'); soft(ctx, 96, 104, 12, 22, 'rgba(150,90,60,.3)'); }
  if (Pp === PPL.R) { line(ctx, [[-26, 92], [0, 112], [30, 126]], 2.2, 'rgba(90,40,20,.45)'); soft(ctx, 0, 100, 34, 10, 'rgba(255,215,180,.25)', 1, 0.6); }
  // damage
  if (dmg > 0) { soft(ctx, 34, 40, 26, 16, `rgba(110,40,70,${0.6 * dmg})`); soft(ctx, 70, -54, 20, 10, `rgba(110,40,70,${0.5 * dmg})`);
    line(ctx, [[48, -74], [58, -60], [56, -46]], 2.6, `rgba(150,20,20,${0.85 * dmg})`);
    if (dmg > 0.5) { fillP(ctx, [[96, 64], [101, 74], [98, 92], [94, 76]], `rgba(150,10,10,${dmg})`); line(ctx, [[Pp.mouth[0] + 24, Pp.mouth[1] + 4], [Pp.mouth[0] + 26, Pp.mouth[1] + 22]], 2.6, `rgba(150,10,10,${dmg})`); }
    ctx.fillStyle = `rgba(40,30,25,${0.18 * dmg})`; for (let i = 0; i < 26; i++) ctx.fillRect(-60 + hash(i * 3.1) * 160, -100 + hash(i * 5.3) * 220, 2.5, 2.5); }
  ctx.restore();
  // ear (near side)
  { const [ex0, ey0, es] = Pp.ear, E = [[ex0 + 12, ey0 - 26], [ex0 - 6, ey0 - 34], [ex0 - 20, ey0 - 18], [ex0 - 18, ey0 + 14], [ex0 - 10, ey0 + 36], [ex0 + 2, ey0 + 40], [ex0 + 8, ey0 + 28], [ex0 + 10, ey0]].map(p => [ex0 + (p[0] - ex0) * es, ey0 + (p[1] - ey0) * es]);
    fillP(ctx, E, Pp.skin, 4); ctx.save(); spline(ctx, E); ctx.clip(); soft(ctx, ex0 - 4, ey0, 14, 26, 'rgba(120,50,30,.55)'); ctx.restore();
    line(ctx, [[ex0 + 4, ey0 - 22], [ex0 - 10, ey0 - 22], [ex0 - 12, ey0 + 4], [ex0 - 4, ey0 + 24]], 2.4, 'rgba(70,30,15,.7)'); line(ctx, [[ex0 + 2, ey0 - 4], [ex0 - 3, ey0 + 8], [ex0 + 4, ey0 + 12]], 2, 'rgba(70,30,15,.6)'); }
  // rim light (opponent / environment colour) on the back edge
  if (st.rimC) { ctx.save(); head(); ctx.clip(); ctx.globalCompositeOperation = 'lighter'; ctx.translate(14, 6); head(); ctx.translate(-14, -6); ctx.strokeStyle = st.rimC; ctx.lineWidth = 12; ctx.stroke(); ctx.restore();
    ctx.save(); head(); ctx.clip(); ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = 0.5; ctx.translate(-12, 4); head(); ctx.translate(12, -4); ctx.strokeStyle = st.rimC; ctx.lineWidth = 7; ctx.stroke(); ctx.restore(); }
  // contour ink
  head(); ctx.strokeStyle = INK; ctx.lineWidth = 6; ctx.lineJoin = 'round'; ctx.stroke();
  line(ctx, Pp.jawLine.slice(0, 2), 3, 'rgba(5,6,12,.55)');
  eyes(ctx, Pp, st, t);
  nose(ctx, Pp, st);
  mouth(ctx, Pp, st);
  if (hairFront) hairFront();
  if (st.sweat) for (const [x, y, s] of [[-14, -60, 1], [100, -40, 0.8], [30, -96, 0.7]]) { const yy = y + ((t * 40 * s) % 30); fillP(ctx, [[x, yy - 12 * s], [x + 7 * s, yy + 2], [x, yy + 8 * s], [x - 7 * s, yy + 2]], 'rgba(210,240,255,.9)', 1.5); }
}

// ---------- hair: Ronaldo (skin fade sides + textured short curly top with sharp line-up) ----------
function ronaldoHair(ctx, st, t) {
  const wind = st.wind || 0;
  // fade on the side of the head: dark at top, fading to skin above the ear
  const side = [[-112, -30], [-104, -92], [-66, -136], [-10, -150], [40, -138], [62, -112], [40, -98], [16, -84], [-4, -70], [-14, -40], [-26, -6], [-60, -4], [-92, 4]];
  ctx.save(); spline(ctx, side); ctx.clip();
  ctx.fillStyle = lg(ctx, 0, -110, 0, 4, [[0, 'rgba(22,15,10,.98)'], [0.45, 'rgba(40,28,20,.85)'], [1, 'rgba(60,42,30,0)']]); ctx.fillRect(-140, -170, 230, 190);
  ctx.fillStyle = 'rgba(15,10,6,.28)'; for (let i = 0; i < 700; i++) { const x = -120 + hash(i * 1.3) * 180, y = -120 + hash(i * 2.7) * 120; ctx.fillRect(x, y, 1.2, 1.2); }
  ctx.restore();
  // crisp line-up at the temple / sideburn
  line(ctx, [[40, -98], [16, -84], [-2, -72]], 1.6, 'rgba(10,6,4,.6)'); line(ctx, [[-2, -72], [-8, -40], [-16, -6]], 1.4, 'rgba(10,6,4,.35)');
  fillP(ctx, [[-10, -50], [-4, -48], [-12, 4], [-20, 2]], 'rgba(25,16,10,.35)');
  // textured top: short dense curls, a little volume, swept slightly up/forward
  const top = []; const n = 26;
  for (let i = 0; i <= n; i++) { const u = i / n, a = lerp(-2.8, -0.45, u), r = 112 + Math.sin(u * Math.PI) * 14 + (hash(i * 9.1) - 0.5) * 7, cx = -6, cy = -52;
    top.push([cx + Math.cos(a) * r * 1.02 + wind * 5 * u, cy + Math.sin(a) * r * 0.93 - wind * 3 * Math.sin(u * Math.PI)]); }
  const base = [[80, -110], [60, -108], [36, -114], [6, -112], [-30, -106], [-70, -94], [-100, -76]];
  const P = [...top, ...base];
  fillP(ctx, P, lg(ctx, 0, -190, 0, -100, [[0, '#2a1c12'], [0.6, '#140d08'], [1, '#0a0604']]), 4.5);
  ctx.save(); spline(ctx, P); ctx.clip();
  for (let i = 0; i < 230; i++) { const u = hash(i * 1.71), v = hash(i * 3.13), a = lerp(-2.8, -0.45, u), r = 40 + v * 92, x = -6 + Math.cos(a) * r, y = -52 + Math.sin(a) * r * 0.93;
    const s2 = 3.5 + hash(i) * 3.5, rot = hash(i * 7) * TAU, li = hash(i + 4);
    ctx.strokeStyle = li < 0.55 ? 'rgba(0,0,0,.55)' : `rgba(${140 + li * 60 | 0},${100 + li * 40 | 0},${70 + li * 20 | 0},${0.25 + 0.4 * li * (y < -130 ? 1 : 0.6)})`; ctx.lineWidth = li < 0.55 ? 2.2 : 1.6;
    ctx.beginPath(); ctx.arc(x, y, s2, rot, rot + 2.8); ctx.stroke(); }
  soft(ctx, 30, -160, 70, 22, 'rgba(255,220,180,.18)');
  if (st.rimC) { ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = 0.6; ctx.translate(10, 6); spline(ctx, P); ctx.translate(-10, -6); ctx.strokeStyle = st.rimC; ctx.lineWidth = 6; ctx.stroke(); }
  ctx.restore();
}
// ---------- hair: Musk (receding M hairline, mid-brown, swept back with volume) ----------
function muskHair(ctx, st, t) {
  const wind = st.wind || 0, wv = wind * 4;
  const side = [[-122, -26], [-110, -92], [-70, -138], [-20, -146], [-6, -104], [-18, -70], [-28, -30], [-42, -4], [-80, 0], [-104, 10]];
  ctx.save(); spline(ctx, side); ctx.clip(); ctx.fillStyle = lg(ctx, 0, -120, 0, 10, [[0, 'rgba(78,52,34,.98)'], [0.6, 'rgba(92,64,44,.8)'], [1, 'rgba(96,66,46,0)']]); ctx.fillRect(-140, -170, 160, 190);
  ctx.strokeStyle = 'rgba(40,25,15,.35)'; ctx.lineWidth = 1.5; for (let i = 0; i < 40; i++) { const y = -120 + hash(i) * 110, x = -20 - hash(i * 3) * 30; ctx.beginPath(); ctx.moveTo(x, y); ctx.quadraticCurveTo(x - 40, y - 10, x - 80 - hash(i * 5) * 20, y - 2); ctx.stroke(); } ctx.restore();
  // top mass: hairline recedes at the temple, front rises in a swept-back quiff
  const P = [[-8, -96], [6, -112], [22, -128], [44, -130], [66, -128], [86, -134], [102, -148], [100, -166 - wv * 0.4], [78, -182 - wv * 0.7], [30, -184 - wv], [-30, -176 - wv * 0.8], [-80, -156 - wv * 0.5], [-112, -120], [-124, -80], [-118, -44], [-100, -58], [-70, -92], [-36, -100]];
  fillP(ctx, P, lg(ctx, 40, -190, -40, -90, [[0, '#7a5638'], [0.45, '#5d3f28'], [1, '#33221545']]), 3);
  ctx.save(); spline(ctx, P); ctx.clip();
  // clumps (darker sections) flowing back
  for (let i = 0; i < 7; i++) { const u = i / 6, x0 = lerp(98, -6, u), y0 = lerp(-146, -112, u);
    fillP(ctx, [[x0, y0], [x0 - 30, y0 - 40 - (1 - u) * 20 - wv], [x0 - 110, y0 - 30 - (1 - u) * 30 - wv], [x0 - 150, y0 + 10], [x0 - 80, y0 - 6], [x0 - 20, y0 + 2]], 'rgba(40,25,14,.35)'); }
  for (let i = 0; i < 60; i++) { const u = hash(i * 2.3), x0 = lerp(96, -10, u) + (hash(i) - 0.5) * 10, y0 = lerp(-150, -106, u) - hash(i + 3) * 14, L = 90 + hash(i * 5) * 90;
    const x1 = x0 - L, y1 = y0 - 6 + L * 0.25 * (1 - u) + (hash(i * 7) - 0.3) * 30, cx = x0 - L * 0.35, cy = y0 - 34 - (1 - u) * 18 - wv;
    const li = hash(i + 9); ctx.strokeStyle = li > 0.62 ? `rgba(215,170,125,${0.3 + li * 0.3})` : 'rgba(30,18,10,.45)'; ctx.lineWidth = li > 0.62 ? 1.8 : 2.2; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.quadraticCurveTo(cx, cy, x1, y1); ctx.stroke(); }
  soft(ctx, 30, -172, 56, 14, 'rgba(255,225,185,.3)', 1, -0.2);
  if (st.rimC) { ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = 0.6; ctx.translate(10, 6); spline(ctx, P); ctx.translate(-10, -6); ctx.strokeStyle = st.rimC; ctx.lineWidth = 6; ctx.stroke(); }
  ctx.restore();
  // fine hairline edge (front)
  for (let i = 0; i < 16; i++) { const u = i / 15, x = lerp(-4, 100, u), y = lerp(-100, -146, u) + (u > 0.15 && u < 0.5 ? -24 * Math.sin((u - 0.15) / 0.35 * Math.PI) : 0); line(ctx, [[x, y + 4], [x - 4, y - 6], [x - 14, y - 14]], 1.6, 'rgba(70,46,30,.75)'); }
}

export function ronaldoHead(ctx, st, t) { ctx.save(); ctx.translate(0, 6); headCore(ctx, PPL.R, { ...st, seed: 1 }, t, null, () => ronaldoHair(ctx, st, t)); ctx.restore(); }
export function muskHead(ctx, st, t) { ctx.save(); ctx.translate(0, 4); headCore(ctx, PPL.E, { ...st, seed: 2 }, t, null, () => muskHair(ctx, st, t)); ctx.restore(); }
