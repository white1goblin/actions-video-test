// Deterministic timeline shared by the renderer (browser) and the audio script (node).
export const FPS = 60;
export const R = [1.7, 1.05, 1.12];          // kiwi ellipsoid radii (x long axis, y up, z depth)
export const NA = [16, 8, 12];               // stage-A grid
export const S0 = [1.05, 0.42, 0.66];        // total spread (sum of gaps) per axis at stage A end
export const BLADE = { L: 5.2, H: 1.25 };

const smooth = x => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x);
export const ease = x => x <= 0 ? 0 : x >= 1 ? 1 : (x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const lerp = (a, b, t) => a + (b - a) * t;

// ---------------- events ----------------
export const EV = [];   // {t, type:'cut', axis, k, n, pos, kind:'A'|'B'|'MEGA', cuts, pieces, dur}
const planePos = (axis, k, n) => -R[axis] + 2 * R[axis] * k / n;

let t = 1.0;
const cutsA = [[], [], []];
const pieceCount = () => cutsA.map(a => a.length + 1).reduce((a, b) => a * b, 1);
let nCuts = 0;
function addA(axis, k, tt) { cutsA[axis].push(k); nCuts++; EV.push({ t: tt, type: 'cut', kind: 'A', axis, k, n: NA[axis], pos: planePos(axis, k, NA[axis]), cuts: nCuts, pieces: pieceCount() }); }
addA(0, 8, t);
// X cuts left -> right, decelerating interval 0.9 -> 0.30
const xs = [1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15];
t = 3.65;
xs.forEach((k, i) => { addA(0, k, t); t += 0.86 * Math.pow(0.27 / 0.86, i / (xs.length - 1)); });
t += 0.25;
// Y cuts (horizontal sweeps), top -> bottom
for (let i = 0, ks = [7, 6, 5, 4, 3, 2, 1]; i < ks.length; i++) { addA(1, ks[i], t); t += lerp(0.36, 0.26, i / 6); }
t += 0.15;
// Z cuts (depth), back -> front
for (let i = 0, ks = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]; i < ks.length; i++) { addA(2, ks[i], t); t += lerp(0.25, 0.17, i / 10); }
export const T_STAGE_B = t + 0.30;       // stage B starts (springs settled)
t = T_STAGE_B + 0.15;

// rapid passes: [axis, from n, to n, chops, interval]
export const LEVELS = [[16, 8, 12]];
const passes = [[0, 32, 10, .085], [1, 16, 8, .08], [2, 24, 10, .072], [0, 64, 12, .062], [1, 32, 10, .056], [2, 48, 12, .05], [0, 100, 14, .045], [1, 64, 12, .042]];
export const PASS_END = [];   // times when level i+1 becomes visible
for (const [axis, to, chops, dt] of passes) {
  const prev = LEVELS[LEVELS.length - 1], next = prev.slice(); next[axis] = to;
  const c0 = prev[0] + prev[1] + prev[2] - 3, c1 = next[0] + next[1] + next[2] - 3;
  for (let j = 1; j <= chops; j++) {
    const nn = prev.slice(); nn[axis] = Math.round(lerp(prev[axis], to, j / chops));
    const frac = (j - 0.5) / chops;   // sweep position across the axis
    EV.push({ t, type: 'cut', kind: 'B', axis, k: frac, pos: -R[axis] + 2 * R[axis] * frac, cuts: Math.round(lerp(c0, c1, j / chops)), pieces: nn[0] * nn[1] * nn[2] });
    if (j < chops) t += dt;
  }
  PASS_END.push(t); LEVELS.push(next); t += dt + 0.12;
}
// mega cut
export const T_MEGA = t + 0.55;
EV.push({ t: T_MEGA, type: 'cut', kind: 'MEGA', axis: 0, k: .5, pos: 0, cuts: 297, pieces: 1000000 });
LEVELS.push([100, 100, 100]); PASS_END.push(T_MEGA);
export const T_COLL0 = T_MEGA + 0.30, T_COLL1 = T_MEGA + 1.75;   // collapse into mush
export const T_REW0 = T_COLL1 + 1.05;                             // rewind starts
export const T = Math.round((T_REW0 + 2.6) * FPS) / FPS;          // total length
export const T_REW_SHAPE = T_REW0 + 1.0;                          // mush back into kiwi shape
export const T_REW_END = T - 0.45;                                // fully whole again (held, knife returns)

// ---------------- counter ----------------
export function counterAt(tt) {
  let cuts = 0, pieces = 1, last = -9;
  for (const e of EV) { if (e.t <= tt) { cuts = e.cuts; pieces = e.pieces; last = e.t; } }
  if (tt >= T_REW0) {                      // roll back down
    const u = smooth((tt - T_REW0) / (T_REW_END - 0.15 - T_REW0));
    pieces = Math.max(1, Math.round(Math.exp(Math.log(1e6) * (1 - u))));
    cuts = Math.round(297 * (1 - u) ** 1.3);
    if (u >= 1 || pieces <= 1) { pieces = 1; cuts = 0; }
    last = -9;
  }
  return { cuts, pieces, since: tt - last };
}

// ---------------- stage A plane separations ----------------
// gap of a plane cut at tc (>= rest), with spring open
export function gapA(axis, k, tc, tt) {
  const tau = tt - tc; if (tau <= 0) return 0;
  const rest = S0[axis] / (NA[axis] - 1);
  let g = rest * (1 - Math.exp(-tau * 13) * Math.cos(tau * 21)) + rest * 0.9 * Math.exp(-tau * 9) * Math.sin(Math.min(tau * 26, Math.PI));
  if (axis === 0 && k === 8) {    // reveal: halves part wide, then close back
    const open = smooth((tt - tc) / 0.45) * (1 - smooth((tt - 3.0) / 0.6));
    g = Math.max(g, rest + (0.95 - rest) * open);
  }
  return g;
}

// ---------------- stage B state ----------------
const RPILE = [2.15, 0.62, 1.85];
export function stageB(tt) {
  let li = 0; for (let i = 0; i < PASS_END.length; i++) if (tt >= PASS_END[i]) li = i + 1;
  let n = LEVELS[li].slice();
  const sinceLv = li > 0 ? tt - PASS_END[li - 1] : 9;
  const bump = x => x <= 0 ? 0 : (x / 0.05) * Math.exp(1 - x / 0.05);
  let pop = (li > 0 ? 0.28 : 0) * bump(sinceLv) * (li === LEVELS.length - 1 ? 1.4 : 1) + 0.06 * Math.exp(-sinceLv * 6) * Math.sin(sinceLv * 30) * (li > 0);
  let sScale = 1 + 0.07 * Math.min(li, LEVELS.length - 2);
  let S = S0.map(s => s * sScale * (1 + pop));
  let Rs = R.slice(), coll = 0, vox = li === LEVELS.length - 1 ? 1 : 0, mush = 0, morph = 0;
  if (tt >= T_COLL0) {
    let c = (tt - T_COLL0) / (T_COLL1 - T_COLL0);
    if (tt >= T_REW0) c = 1 - smooth((tt - T_REW0) / (T_REW_SHAPE - T_REW0));
    coll = c;
  }
  if (coll > 0) {
    // slump: gravity-ish ease with a settle wobble
    let e = coll >= 1 ? 1 : coll * coll * (3 - 2 * coll);
    if (tt < T_REW0) { const tau = tt - T_COLL0 - 0.55 * (T_COLL1 - T_COLL0); if (tau > 0) e = Math.min(1.08, e + 0.09 * Math.exp(-tau * 5) * Math.sin(tau * 16)); }
    morph = Math.min(1, e);
    Rs = [lerp(R[0], RPILE[0], e), lerp(R[1], RPILE[1], e), lerp(R[2], RPILE[2], e)];
    S = S.map(s => s * Math.max(0, 1 - 1.25 * Math.min(e, 1)));
    mush = smooth((coll - 0.25) / 0.75);
  }
  if (vox) S = S.map(s => s * 0.5);
  if (tt >= T_REW_SHAPE) {               // step levels back down to a single whole kiwi
    const u = smooth((tt - T_REW_SHAPE) / (T_REW_END - T_REW_SHAPE));
    const lv = [[100, 100, 100], [64, 64, 48], [32, 32, 24], [16, 16, 12], [8, 8, 6], [4, 4, 3], [2, 2, 2], [1, 1, 1]];
    n = lv[Math.min(lv.length - 1, Math.floor(u * lv.length))];
    S = S0.map(s => s * 0.55 * Math.pow(1 - u, 1.5));
    vox = 0; mush = 0;
  }
  return { n, S, Rs, vox, mush, coll, morph };
}

// ---------------- knife poses ----------------
// pose = {p:[x,y,z] heel-edge point, dl:[..] blade dir (heel->tip), du:[..] edge->spine}
export function spreadAt(tt) {   // current total spread estimate for knife placement
  if (tt < T_STAGE_B) return S0.map((s, a) => s * Math.min(1, cutsA[a].length ? 1 : 0));
  return stageB(tt).S;
}
function downPose(e) {
  const S = S0.map(s => s * 1.25), hx = R[0] + S[0] / 2, hz = R[2] + S[2] / 2;
  if (e.kind === 'MEGA') return { p: [0, 0, -2.55], dl: [0, 0, 1], du: [0, 1, 0] };
  if (e.axis === 0) { const x = e.kind === 'A' ? e.pos * (1 + S[0] / 2 / R[0]) : e.pos * (hx / R[0]); return { p: [x, 0.0, -2.55], dl: [0, 0, 1], du: [0, 1, 0] }; }
  if (e.axis === 2) { const z = e.pos * (hz / R[2]); return { p: [2.6, 0.0, z], dl: [-1, 0, 0], du: [0, 1, 0] }; }
  // horizontal: edge ends left of the kiwi
  const y = (e.pos + R[1]) * (1 + S[1] / (2 * R[1])) + 0.01;
  return { p: [-(hx + 0.25), y, -2.55], dl: [0, 0, 1], du: [1, 0, 0] };
}
function upPose(e) {
  const d = downPose(e), top = 2 * R[1] + S0[1] * 1.3;
  if (e.kind === 'MEGA') return { p: [0, top + 3.2, -2.9], dl: [0, -0.18, 1], du: [0, 1, 0.18] };
  if (e === EV[0]) return { p: [d.p[0], top + 0.2, d.p[2]], dl: d.dl, du: d.du };
  if (e.axis === 1) { const hx = R[0] + S0[0] * 0.62; return { p: [hx + 0.35 + BLADE.H, d.p[1], d.p[2]], dl: d.dl, du: d.du }; }
  return { p: [d.p[0], top + (e.kind === 'A' ? 0.5 : 0.3), d.p[2]], dl: d.dl, du: d.du };
}
export const KNIFE_REST = () => upPose(EV[0]);
const norm = v => { const l = Math.hypot(...v); return v.map(x => x / l); };
function mixPose(a, b, u, arc = 0) {
  const p = a.p.map((x, i) => lerp(x, b.p[i], u)); p[1] += arc * Math.sin(Math.PI * u);
  return { p, dl: norm(a.dl.map((x, i) => lerp(x, b.dl[i], u))), du: norm(a.du.map((x, i) => lerp(x, b.du[i], u))) };
}
// descent duration for each event, also used by audio for slice onset
export function descDur(i) {
  const e = EV[i]; const dt = i > 0 ? e.t - EV[i - 1].t : 0.6;
  if (e.kind === 'MEGA') return 0.11;
  if (e.axis === 1) return Math.min(0.30, Math.max(0.05, 0.42 * dt));
  return Math.min(0.40, Math.max(0.045, 0.42 * dt));
}
export function knifeAt(tt) {
  if (tt < EV[0].t - descDur(0)) return upPose(EV[0]);
  const last = EV.length - 1;
  if (tt >= EV[last].t) {        // after mega: dwell, lift away, then return home for the loop
    const d = downPose(EV[last]);
    const away = { p: [0.6, 13, -4.5], dl: [0, -0.3, 1], du: [0, 1, 0.3] };
    if (tt < EV[last].t + 0.22) return d;
    if (tt < T_REW0) return mixPose(d, away, ease((tt - EV[last].t - 0.22) / 0.9));
    return mixPose(away, upPose(EV[0]), ease((tt - T_REW0 - 0.4) / (T - 0.15 - T_REW0 - 0.4)));
  }
  let i = 0; while (i < last && EV[i + 1].t <= tt) i++;
  if (tt < EV[i].t) i = -1;
  const nxt = EV[i + 1], ni = i + 1;
  const dd = descDur(ni), tDesc = nxt.t - dd;
  if (tt >= tDesc) { const u = (tt - tDesc) / dd; return mixPose(upPose(nxt), downPose(nxt), nxt.kind === 'MEGA' ? u * u * u : u * u * (1.6 - 0.6 * u)); }
  if (i < 0) return upPose(nxt);
  const cur = EV[i]; const dwell = Math.min(0.10, 0.18 * (nxt.t - cur.t));
  if (tt < cur.t + dwell) return downPose(cur);
  let from = downPose(cur);
  const travel = Math.min(tDesc - cur.t - dwell, 0.5 + 0.25 * (tDesc - cur.t - dwell));
  const u = ease((tt - cur.t - dwell) / Math.max(1e-3, travel));
  let target = upPose(nxt);
  if (nxt.kind === 'MEGA') {     // windup: rise, slight tilt-back, hang
    const v = Math.min(1, u * 1.6);
    return mixPose(from, target, ease(v), 0.5);
  }
  const arc = cur.axis === 1 ? 1.3 + (nxt.axis === 1 ? 0 : 0) : 0;
  if (cur.axis === 1) from = { ...from, p: from.p };
  return mixPose(from, target, u, arc);
}

// ---------------- camera ----------------
// keys: [t, az(deg), el(deg), dist, tx, ty, tz]
export function camKeys() {
  return [
    [0, -30, 19, 15.5, 0, 1.05, 0],
    [0.9, -30, 19, 15.1, 0, 1.05, 0],
    [2.1, -40, 17, 12.2, 0.35, 1.05, 0],
    [3.1, -38, 18, 12.7, 0.25, 1.05, 0],
    [4.4, -32, 20, 14.7, 0, 1.1, 0],
    [9.0, -20, 23, 15.5, 0, 1.15, 0],
    [T_STAGE_B, -8, 26, 15.8, 0, 1.2, 0],
    [T_MEGA - 0.5, 14, 27, 14.5, 0, 1.25, 0],
    [T_MEGA + 0.3, 16, 31, 15.2, 0, 1.15, 0],
    [T_COLL1 + 0.4, 22, 36, 13.0, 0, 0.55, 0],
    [T_REW0 + 0.4, 20, 34, 13.4, 0, 0.6, 0],
    [T_REW_END - 0.4, -24, 20, 15.2, 0, 1.0, 0],
    [T, -30, 19, 15.5, 0, 1.05, 0],
  ];
}
// monotone cubic interpolation over keys
export function camAt(tt) {
  const K = camKeys(); const out = [];
  for (let c = 1; c < 7; c++) {
    const xs = K.map(k => k[0]), ys = K.map(k => k[c]), n = xs.length;
    let i = 0; while (i < n - 2 && tt > xs[i + 1]) i++;
    const h = xs[i + 1] - xs[i], s = (tt - xs[i]) / h;
    const d = j => (ys[j + 1] - ys[j]) / (xs[j + 1] - xs[j]);
    const m = j => { if (j === 0 || j === n - 1) return 0; const a = d(j - 1), b = d(j); return a * b <= 0 ? 0 : 3 * (xs[j + 1] - xs[j - 1]) / ((2 * xs[j + 1] - xs[j] - xs[j - 1]) / a + (xs[j + 1] + xs[j] - 2 * xs[j - 1]) / b); };
    const h00 = 2 * s ** 3 - 3 * s * s + 1, h10 = s ** 3 - 2 * s * s + s, h01 = -2 * s ** 3 + 3 * s * s, h11 = s ** 3 - s * s;
    out.push(h00 * ys[i] + h10 * h * m(i) + h01 * ys[i + 1] + h11 * h * m(i + 1));
  }
  return out;
}
export function shakeAt(tt) {   // decaying shake from impacts
  let a = 0;
  for (const e of EV) { const tau = tt - e.t; if (tau >= 0 && tau < 1.2) a += (e.kind === 'MEGA' ? 0.09 : e.kind === 'A' ? 0.012 : 0.006) * Math.exp(-tau * (e.kind === 'MEGA' ? 5 : 14)); }
  return a;
}

// reveal: after the first cut the halves part diagonally so the cut face shows
export function revealAt(tt) {
  const tc = EV[0].t; const sm = x => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x);
  return sm((tt - tc + 0.05) / 0.5) * (1 - sm((tt - 3.0) / 0.55));
}
