import { ssPatch } from './core.js';
import { o2s, s2o, OUT_TOTAL } from './remap.js';
let TOUT = 0;
import { W, H, TAU, clamp, lerp, sstep, hash, rng, EASE, track, step, rg, lg, glow, INK, add, mix, sub, mul, norm, noise1, win, springLag } from './core.js';
import { prep, sampleK, solve, drawFighter, drawGhost, ronaldoHead, muskHead, SK, POSES, PKEYS, unP, groundHip, setShade } from './char.js';
import { initBG, drawCity, AX, AY } from './bg.js';
import * as F from './fx.js';

export const OUT_DUR = OUT_TOTAL;
export const SS = +((typeof location !== 'undefined' && new URLSearchParams(location.search).get('ss')) || 2);
Object.assign(POSES, {
  heelFlick: { lean: 14, hd: 10, hF: [60, 40], hB: [-50, 50], fF: [44, 184], fB: [-96, 92] },
  heroLand: { lean: 36, hd: -14, hF: [86, 150], hB: [-96, 30], fF: [84, 110], fB: [-86, 150] },
  plantCock: { lean: 0, hd: -12, hF: [-80, -10], hB: [96, -36], fF: [-140, 60], fB: [34, 186] },
  mStance: { lean: -2, hd: -6, hF: [44, 30], hB: [-10, 110], fF: [66, 184], fB: [-62, 184] },
});
const k = (t, p, x, y = null, fc, e = 'c', arc) => { const o = { t, p, x, y, e }; if (fc != null) o.fc = fc; if (arc) o.arc = arc; return o; };
// walk cycle keys between x0..x1
function walk(t0, t1, x0, x1, fc, stride = 0.42, base = 'stance') {
  const out = []; const n = Math.max(2, Math.round((t1 - t0) / stride)); for (let i = 1; i <= n; i++) { const u = i / n; const p = i === n ? base : (i % 2 ? ['runup', { lean: 6, hF: [40, 70], hB: [-30, 90], fF: [60, 176], fB: [-50, 168] }] : ['runup2', { lean: 6, hF: [-30, 90], hB: [40, 70], fF: [-40, 176], fB: [50, 168] }]);
    out.push(k(t0 + (t1 - t0) * u, p, lerp(x0, x1, u), null, fc)); } return out; }

// ======================= TRUCK =======================
function truckAt(t) {
  const o = { show: true, x: 1500, y: 0, tilt: 0, crack: 0, lights: 0, spin: 0 };
  if (t < 3.9) { o.show = false; return o; }
  if (t < 4.6) { const u = EASE.o((t - 3.9) / 0.7); o.x = lerp(1750, 820, u); o.tilt = Math.sin(u * Math.PI) * 0.05; o.lights = 1; o.spin = -u * 30; return o; }
  if (t < 9.95) { o.x = 820; o.lights = t < 5.2 ? 1 - (t - 4.6) / 0.6 : 0; if (t > 8.2) { const u = (t - 8.2); o.x += 22 * Math.exp(-u * 6) * Math.sin(u * 30) + 14 * (1 - Math.exp(-u * 8)); o.tilt = -0.05 * Math.exp(-u * 5) * Math.sin(u * 25); } return o; }
  if (t < 10.8) { const u = EASE.o((t - 9.95) / 0.85); o.x = lerp(834, 1600, u); o.tilt = -0.18 * Math.sin(u * Math.PI); o.spin = u * 20; return o; }
  if (t < 34.6) { o.show = false; return o; }
  if (t < 35.35) { const u = (t - 34.6) / 0.75; o.x = lerp(1750, 300, u); o.lights = 1; o.spin = -u * 40; o.tilt = Math.sin(t * 40) * 0.008; return o; }
  if (t < 35.65) { const u = (t - 35.35) / 0.3; o.x = lerp(300, 345, u); o.y = -40 * u * u; o.tilt = -0.25 * u; o.crack = EASE.oo(clamp(u * 3, 0, 1)); o.spin = -40 - u * 2; o.lights = 1; return o; }
  if (t < 36.05) { const u = (t - 35.65) / 0.4; o.x = lerp(345, 1050, EASE.i(u) * 0.4 + u * 0.6); o.y = -40 - 1700 * EASE.i(u); o.tilt = -0.25 - 3.4 * EASE.i(u); o.crack = 1; o.spin = -42 - u * 20; o.sc = 1 + 2.2 * EASE.i(u); o.lights = 1 - u; return o; }
  o.show = false; return o;
}
const TRUCK_S = 1.05;

// ======================= RONALDO =======================
const R = prep([
  k(2.3, 'stance', -215, null, 1), k(2.55, 'juggle', -215), k(2.8, ['stance', { fF: [50, 184] }], -215), k(3.05, 'juggle', -215), k(3.3, ['stance', { fF: [50, 184] }], -215), k(3.45, ['stance', { lean: 10 }], -215), k(3.55, 'heelFlick', -212, null, 1, 'oo'),
  k(3.85, 'stance', -220), k(4.4, ['stance', { hd: 6 }], -225),
  ...walk(4.9, 5.75, -225, -460, 1, 0.42, 'fkStance'), k(6.35, ['fkStance', { lean: 4, hd: -2 }], -460),
  k(6.48, 'runup', -420), k(6.62, 'runup2', -375), k(6.74, 'runup', -340), k(6.82, ['plant', { fF: [-100, 140], fB: [40, 186] }], -316, null, 1, 'o'), k(7.0, ['plantCock', { fF: [-120, 90] }], -312, null, 1, 'c'), k(7.07, 'plantCock', -310, null, 1, 'c'), k(7.12, ['strike', { fF: [150, 156], lean: -8 }], -300, null, 1, 'oo'), k(7.45, 'follow', -285, null, 1, 'o'), k(7.95, 'stance', -280),
  k(8.25, 'dash', -200, null, 1, 'i'), k(8.48, 'stance2', 290, null, 1, 'o'), k(8.6, 'punch', 300, null, 1, 'oo'), k(8.72, 'stance2', 295, null, 1, 'o'), k(8.82, 'cross', 305, null, 1, 'oo'), k(8.95, 'stance', 300, null, 1, 'o'),
  k(9.05, 'kickHi', 320, null, 1, 'oo'), k(9.2, 'crouch', 330, null, 1, 'o'), k(9.45, 'tuck', 400, -850, 1, 'o'), k(9.6, 'bike', 440, -820, 1, 'c'), k(9.72, 'bike2', 450, -800, 1, 'oo'),
  k(9.95, 'tuck', 320, -620, 1, 'o'), k(10.3, 'land', 120, null, 1, 'i'), k(10.6, 'stance', 105, null, 1, 'o'), k(10.85, 'point', 100, null, 1, 'o'), k(11.6, ['point', { hd: -6 }], 100), k(12.1, 'fkStance', 92), k(13.4, ['fkStance', { hd: 8 }], 90),
  k(13.7, 'stance2', 80), k(14.3, 'stance2', 78), k(14.45, 'duck', 70, null, 1, 'oo'), k(14.62, 'upper', 62, null, 1, 'oo'), k(14.8, 'stance', 60, null, 1, 'o'), k(14.95, 'held', 60, null, 1, 'o'), k(15.3, ['held', { lean: 4 }], 64), k(15.62, ['held', { lean: -4 }], 58),
  k(15.85, 'hurtAir', -200, -320, 1, 'oo'), k(16.1, 'hurtAir', -560, -150, 1, 'l'), k(16.3, 'skid', -640, null, 1, 'i'), k(16.7, 'kneel', -660, null, 1, 'o'),
  k(18.6, ['kneel', { hd: 22 }], -660), k(19.4, ['kneel', { hd: -6, lean: 10 }], -660), k(19.9, 'rise', -660), k(20.2, 'stance', -660, null, 1), k(20.4, 'crouch', -660, null, 1, 'o'),
  k(20.6, ['jump', { hF: [104, -92] }], -660, -420, 1, 'o'), k(20.76, ['jump', { hF: [84, -4], hB: [-10, -30] }], -660, -470, 1, 'l'), k(20.95, 'siu', -660, null, 1, 'i'), k(21.28, ['siu', { lean: -22, hd: -34 }], -660),
  k(21.35, 'dash', -600, null, 1, 'i'), k(21.65, 'stance2', 470, null, 1, 'o'), k(21.75, 'punch', 480, null, 1, 'oo'), k(21.85, 'stance2', 478, null, 1, 'o'), k(21.9, 'cross', 482, null, 1, 'oo'), k(21.98, 'stance2', 480, null, 1, 'o'),
  k(22.05, 'hook', 492, null, 1, 'oo'), k(22.13, 'stance', 500, null, 1, 'o'), k(22.2, 'knee', 520, null, 1, 'oo'), k(22.3, 'crouch', 520, null, 1, 'o'), k(22.38, 'upper', 525, null, 1, 'oo'),
  k(22.5, 'crouch', 540, null, 1, 'o'), k(22.85, 'tuck', 590, -1200, 1, 'o'), k(23.0, ['airKick', { lean: 20 }], 575, -1240, 1, 'c'), k(23.08, ['airKick', { lean: 36, fF: [170, 60] }], 580, -1235, 1, 'oo'),
  k(23.4, 'tuck', 540, -900, 1, 'o'), k(23.85, 'land', 440, null, 1, 'i'), k(24.2, 'stance', 440, null, 1, 'o'), k(24.6, 'fkStance', 430), k(26.3, ['fkStance', { hd: 4 }], 430),
  k(26.5, ['stance', { hd: -24 }], 430, null, 1, 'o'), k(26.72, 'runup', 418, null, 1), k(26.9, ['strike', { fF: [150, -20], lean: -30 }], 440, null, 1, 'oo'),
  k(27.1, 'hurtAir', 300, -250, 1, 'oo'), k(27.4, 'hurtAir', -100, -150, 1, 'l'), k(27.6, 'lieB', -250, -30, 1, 'i'), k(28.0, 'sitUp', -250, -70, 1), k(28.4, 'kneel', -250, null, 1),
  k(28.6, ['hurt', { lean: -10 }], -250, null, 1, 'oo'), k(29.0, 'lieB', -250, -30, 1, 'o'), k(32.7, 'lieB', -250, -30, 1), k(33.2, 'sitUp', -250, -70, 1), k(33.8, 'kneel', -250, null, 1), k(34.2, 'rise', -250, null, 1), k(34.5, 'stance', -250, null, 1),
  k(34.6, 'fkStance', -255), k(34.85, 'runup', -230), k(35.0, 'plant', -200, null, 1, 'o'), k(35.12, 'strike', -190, null, 1, 'oo'), k(35.4, 'follow', -180, null, 1, 'o'), k(35.8, 'stance', -180),
  k(36.1, 'windR', -185, null, 1, 'o'), k(36.5, ['windR', { lean: 36 }], -190), k(36.58, 'dash', -150, null, 1, 'i'), k(36.95, ['punch', { hF: [160, 30] }], 145, null, 1, 'oo'), k(37.3, ['punch', { lean: 26, hF: [160, 30] }], 130), k(37.7, ['punch', { lean: 30, hF: [160, 30] }], 165), k(38.1, ['punch', { lean: 24, hF: [160, 30] }], 135), k(38.45, ['punch', { hF: [160, 30] }], 150),
  k(38.7, 'hurtAir', -60, -420, 1, 'oo'), k(39.0, 'lieB', -200, -30, 1, 'i'), k(39.7, 'lieB', -200, -30), k(40.3, 'sitUp', -200, -70), k(40.8, 'pant', -300), k(41.9, ['pant', { lean: 40 }], -300),
  k(42.3, 'rise', -300), k(42.55, 'windR', -220, null, 1, 'o'), k(43.4, ['windR', { lean: 38, hd: -16 }], -330), k(43.55, 'dashF', -180, null, 1, 'i'), k(44.1, 'dashF', 165, null, 1, 'l'), k(44.5, 'dashF', 260, null, 1, 'l'),
]);
// ======================= MUSK =======================
const M = prep([
  k(2.3, 'stance', 1780, -448, -1), k(3.9, 'stance', 1780, -448, -1), k(4.62, ['stance', { lean: -8 }], 850, -448, -1), k(4.75, 'crouch', 845, -404, -1, 'o'),
  k(4.95, 'jump', 560, -640, -1, 'o'), k(5.15, 'heroLand', 330, null, -1, 'i'), k(5.5, 'heroLand', 330, null, -1), k(5.62, 'mStance', 330, null, -1, 'o'), k(5.7, 'wave', 330, null, -1), k(6.0, ['wave', { hF: [80, -140] }], 330), k(6.3, ['wave', { hF: [40, -160] }], 330), k(6.6, 'smug', 330),
  k(7.3, 'smug', 330), k(7.5, 'block', 330, null, -1, 'o'), k(7.72, 'block', 330), k(7.9, 'skid', 470, null, -1, 'oo'), k(8.2, 'hurt', 560, null, -1, 'o'), k(8.45, 'stance2', 560, null, -1, 'o'),
  k(8.55, 'block', 560, null, -1, 'o'), k(8.68, ['block', { hF: [50, -40], hB: [62, -62] }], 565), k(8.82, 'hurt', 575, null, -1, 'oo'), k(8.98, 'stance2', 575, null, -1, 'o'),
  k(9.05, 'hurtAir', 600, -400, -1, 'oo'), k(9.45, 'hurtAir', 620, -860, -1, 'o'), k(9.72, 'hurtAir', 640, -880, -1, 'c'), k(9.95, 'lieB', 660, -30, -1, 'i'),
  k(12.0, 'lieB', 660, -30, -1), k(12.35, 'sitUp', 660, -70, -1), k(12.7, 'rise', 660, null, -1), k(12.95, 'stance', 660, null, -1), k(13.1, 'shrug', 660), k(13.35, ['shrug', { hd: -14 }], 660), k(13.5, 'snap', 660, null, -1, 'oo'),
  k(14.2, ['snap', { hF: [60, -150] }], 660), k(14.6, 'smug', 660), k(14.9, 'aimCh', 660, null, -1, 'o'), k(15.45, ['aimCh', { lean: -8 }], 665), k(15.6, 'aim', 655, null, -1, 'oo'), k(16.2, ['aim', { lean: 4 }], 665), k(16.5, 'stance', 660, null, -1),
  k(16.75, 'shrug', 660), k(17.3, ['shrug', { hd: -10 }], 660), k(17.95, 'smug', 660),
  k(20.85, 'smug', 660), k(20.98, 'brace', 670, null, -1, 'o'), k(21.3, 'brace', 720, null, -1, 'o'), k(21.6, 'block', 720), k(21.75, ['block', { hF: [50, -40], hB: [62, -62] }], 724), k(21.9, 'block', 728), k(22.05, 'hurt', 745, null, -1, 'oo'), k(22.2, 'hurt', 755, null, -1, 'oo'),
  k(22.38, 'hurtAir', 770, -500, -1, 'oo'), k(22.8, 'hurtAir', 800, -950, -1, 'o'), k(23.28, 'hurtAir', 815, -980, -1, 'c'), k(23.5, 'lieB', 860, -30, -1, 'i'),
  k(25.5, 'lieB', 860, -30, -1), k(25.8, 'sitUp', 860, -70, -1), k(26.05, 'rise', 860, null, -1), k(26.2, 'stance', 860, null, -1), k(26.32, 'snap', 860, null, -1, 'oo'), k(26.9, ['snap', { hd: -24 }], 860),
  k(27.1, 'brace', 880, null, -1, 'o'), k(27.5, 'stance', 880), k(27.7, 'snap', 880, null, -1, 'oo'), k(28.5, ['snap', { hF: [80, -150] }], 880), k(29.3, 'point', 880), k(29.9, 'smug', 880), k(30.5, 'smug', 880),
  ...walk(30.5, 32.5, 880, 400, -1, 0.5, 'smug'), k(33.0, 'smug', 395), k(33.3, 'brace', 400, null, -1, 'o'), k(34.3, 'stance', 400), k(34.55, 'snap', 400, null, -1, 'oo'), k(34.75, 'crouch', 400, null, -1, 'o'),
  k(34.95, 'jump', 580, -700, -1, 'o'), k(35.1, 'land', 813, -448, -1, 'i'), k(35.25, 'stance', 523, -448, -1, 'l'), k(35.32, 'jump', 520, -460, -1, 'o'), k(35.55, 'tuck', 760, -700, -1, 'o'), k(35.85, 'land', 800, null, -1, 'i'), k(36.0, 'stance', 800, null, -1),
  k(36.1, 'aimCh', 800, null, -1, 'o'), k(36.5, ['aimCh', { lean: -12 }], 805), k(36.58, 'dash', 760, null, -1, 'i'), k(36.95, ['punch', { hF: [160, 30] }], 465, null, -1, 'oo'), k(37.3, ['punch', { lean: 26, hF: [160, 30] }], 450), k(37.7, ['punch', { lean: 30, hF: [160, 30] }], 485), k(38.1, ['punch', { lean: 24, hF: [160, 30] }], 455), k(38.45, ['punch', { hF: [160, 30] }], 470),
  k(38.7, 'hurtAir', 660, -420, -1, 'oo'), k(39.0, 'lieB', 810, -30, -1, 'i'), k(39.9, 'lieB', 810, -30), k(40.5, 'sitUp', 810, -70), k(41.0, 'pant', 910), k(41.9, ['pant', { lean: 40 }], 910),
  k(42.35, 'rise', 910), k(42.75, 'windR', 830, null, -1, 'o'), k(43.4, ['windR', { lean: 38, hd: -16 }], 932), k(43.55, 'dashF', 780, null, -1, 'i'), k(44.1, 'dashF', 455, null, -1, 'l'), k(44.5, 'dashF', 360, null, -1, 'l'),
]);
// truck riding overrides (x follows truck)
function muskOverride(S, t) {
  if (t >= 2.3 && t < 4.62) { const tr = truckAt(Math.max(3.9, t)); S.x = tr.x + 30; S.y = -448 + (t > 4.0 && t < 4.62 ? Math.sin((t - 3.9) * 18) * 4 : 0); }
  if (t >= 35.1 && t < 35.25) { const tr = truckAt(t); S.x = tr.x + 30; S.y = -448; }
  return S;
}
// ======================= ROBOTS =======================
const ROB = [
  { boom: 14.88, K: prep([k(13.3, 'jump', 360, -1700, -1), k(13.62, 'land', 360, null, -1, 'i'), k(14.0, 'stance', 360), k(14.35, 'dash', 260, null, -1, 'i'), k(14.5, 'punch', 250, null, -1, 'oo'), k(14.62, ['punch', { lean: 10 }], 252), k(14.72, 'hurtAir', 330, -380, -1, 'oo'), k(14.88, 'hurtAir', 430, -470, -1, 'o')]) },
  { boom: 15.95, K: prep([k(13.58, 'jump', -260, -1700, 1), k(13.9, 'land', -260, null, 1, 'i'), k(14.3, 'stance', -260), k(14.55, 'dash', -180, null, 1, 'i'), k(14.85, ['twin', { hF: [120, -10], hB: [116, 10] }], -150, null, 1, 'o'), k(15.6, ['twin', { hF: [124, -14], hB: [118, 6] }], -148), k(15.95, 'hurtAir', -480, -420, 1, 'oo')]) },
  { boom: 16.02, K: prep([k(13.86, 'jump', -600, -1700, 1), k(14.18, 'land', -600, null, 1, 'i'), k(14.45, 'stance', -600), k(14.7, 'stance2', -480), k(15.0, 'block', -470, null, 1, 'o'), k(15.6, 'block', -470), k(16.02, 'hurtAir', -800, -520, 1, 'oo')]) },
];
// ======================= STATE TRACKS =======================
const RX = { expr: [[0, 'smirk'], [2.3, 'smirk'], [4.1, 'serious'], [7.0, 'shout'], [7.5, 'smirk'], [8.25, 'angry'], [9.6, 'yell'], [10.3, 'smirk'], [10.85, 'grin'], [12.0, 'smirk'], [13.6, 'shock'], [14.3, 'angry'], [14.95, 'pain'], [16.7, 'pain'], [18.0, 'angry'], [19.4, 'yell'], [20.2, 'angry'], [20.6, 'shout'], [21.3, 'angry'], [22.38, 'yell'], [23.9, 'smirk'], [26.5, 'shock'], [26.8, 'yell'], [27.1, 'pain'], [33.6, 'angry'], [35.0, 'yell'], [35.6, 'smirk'], [36.1, 'yell'], [38.45, 'pain'], [40.2, 'pant'], [42.4, 'yell']],
  glow: [[0, 0], [17.95, 0], [18.0, 1], [24.5, 0.4], [26.4, 0], [33.4, 0], [34.0, 1], [38.4, 1], [38.6, 0], [42.4, 0], [42.7, 1]],
  dmg: [[0, 0], [15.7, 0], [15.9, 0.3], [27.1, 0.3], [27.3, 0.5], [28.6, 0.5], [29.2, 0.8], [38.45, 0.8], [38.7, 1]] };
const MX = { expr: [[0, 'smirk'], [5.2, 'grin'], [6.6, 'smirk'], [7.4, 'serious'], [7.72, 'shock'], [8.2, 'pain'], [8.45, 'angry'], [8.82, 'pain'], [12.3, 'grin'], [13.5, 'smirk'], [14.9, 'angry'], [15.6, 'yell'], [16.3, 'smirk'], [16.75, 'grin'], [17.9, 'smirk'], [20.9, 'shock'], [21.6, 'angry'], [22.05, 'pain'], [25.6, 'angry'], [26.3, 'yell'], [27.05, 'shock'], [27.5, 'angry'], [27.7, 'yell'], [29.9, 'grin'], [30.5, 'smirk'], [33.3, 'shock'], [34.55, 'yell'], [35.3, 'shock'], [36.1, 'yell'], [38.45, 'pain'], [40.4, 'pant'], [42.75, 'yell']],
  glow: [[0, 0], [14.8, 0], [15.0, 0.8], [16.3, 0.8], [16.6, 0], [25.2, 0], [25.4, 1], [26.6, 1], [26.9, 0.3], [27.6, 0.3], [27.8, 1], [29.9, 1], [30.4, 0.2], [36.0, 0.2], [36.2, 1], [38.4, 1], [38.6, 0], [42.6, 0], [42.9, 1]],
  xg: [[0, 0], [14.8, 0], [15.1, 1], [16.3, 1], [16.6, 0], [25.3, 0], [25.6, 1], [26.8, 0.3], [27.7, 0.3], [28.0, 1], [29.9, 1], [30.4, 0], [36.0, 0], [36.3, 1], [38.45, 1], [38.7, 0], [42.6, 0], [43.0, 1.4]],
  dmg: [[0, 0], [9.95, 0], [10.1, 0.3], [23.3, 0.3], [23.5, 0.6], [38.45, 0.6], [38.7, 1]],
  hand: [[0, 'fist'], [5.6, 'palm'], [6.6, 'fist'], [13.0, 'palm'], [14.6, 'fist'], [14.9, 'palm'], [16.5, 'fist'], [16.75, 'palm'], [17.9, 'fist'], [26.3, 'palm'], [26.95, 'fist'], [27.7, 'palm'], [29.3, 'fist'], [36.1, 'palm'], [36.58, 'fist']] };
// breathing / life overlay: nothing ever freezes
function pantAmt(t) { return track([[0, 0], [16.4, 0], [16.8, 0.8], [18.6, 0.8], [19.0, 0], [39.6, 0], [40.3, 1.6], [41.9, 1.6], [42.4, 0.4], [44.1, 0.4]], t); }
function life(S, t, seed, amp = 1, pant = 0) {
  const P = S.P, n = (a, f) => noise1(t * f + seed * 13.7 + a * 5.1);
  const br = Math.sin(t * (pant > 0.3 ? 7.5 : 2.6) + seed) * (1 + pant * 2.2);
  const Q = { lean: P.lean + n(1, 1.3) * 1.6 * amp + br * 1.2, hd: P.hd + n(2, 1.1) * 2.5 * amp + br * 1.6 * pant,
    hF: [P.hF[0] + n(3, 1.7) * 3 * amp, P.hF[1] + n(4, 1.9) * 3 * amp - br * 2], hB: [P.hB[0] + n(5, 1.6) * 3 * amp, P.hB[1] + n(6, 1.5) * 3 * amp - br * 2], fF: P.fF, fB: P.fB, bend: P.bend };
  S.P = Q; S.y += (S.grounded ? br * 0.9 * (0.5 + pant) : 0); return S;
}
// ---------- v2 motion pipeline: keyed -> unsharp (anticipation + overshoot) -> spring secondary -> life ----------
const AL = [0.28, 0.32, 0.55, 0.5, 0.4, 0.4, 0.35, 0.35, 0.14, 0.14, 0.14, 0.14]; // x, y, lean, hd, hF.., hB.., fF.., fB..
function filt(K, t, ov) {
  const raw = (tt) => { let S = sampleK(K, tt); if (ov) S = ov({ ...S }, tt); return S; };
  const vec = (tt) => { const S = raw(tt); return [S.x, S.y, ...PKEYS(S.P)]; };
  const S0 = raw(t), p = vec(t), acc = new Array(p.length).fill(0); let ws = 0;
  for (const x of [-2, -1.5, -1, -0.5, 0.5, 1, 1.5, 2]) { const q = vec(t + x * 0.05), w = Math.exp(-x * x / 2); ws += w; for (let i = 0; i < p.length; i++) acc[i] += q[i] * w; }
  ws += 1; const v = p.map((q, i) => q + AL[i] * (q - (acc[i] + q) / ws));
  const P = unP(v.slice(2)); let y = v[1]; const gh = groundHip(P);
  if (S0.grounded) y = gh; else if (S0.y <= groundHip(S0.P) + 1) y = Math.min(y, gh);
  return { x: v[0], y, fc: S0.fc, P, grounded: S0.grounded, raw };
}
const CACHE = new Map();
function memo(key, t, fn) { const k = key + (Math.round(t * 1e5)); let v = CACHE.get(k); if (v) return v; if (CACHE.size > 20000) CACHE.clear(); v = fn(); CACHE.set(k, v); return v; }
function motion(K, t, seed, ov, pantF, amp = 1) {
  const S = filt(K, t, ov);
  // spring follower on the root -> body lag (bend, hem/sleeve flaps, hair)
  const rootV = (tt) => { const q = S.raw(tt); return [q.x, q.y]; };
  const sp = springLag(rootV, t, 11, 0.32, 0.6, 1 / 200);
  const lag = [clamp(sp.off[0], -90, 90), clamp(sp.off[1], -90, 90)];
  S.P = { ...S.P, bend: clamp(-lag[0] * S.fc * 0.16, -22, 22) + (S.P.bend || 0) };
  // squash / stretch from filtered root kinematics
  const h = 0.025, a0 = filt(K, t - h, ov), a1 = filt(K, t + h, ov);
  const vx = (a1.x - a0.x) / (2 * h), vy = (a1.y - a0.y) / (2 * h), ay = (a1.y - 2 * S.y + a0.y) / (h * h);
  const L = life(S, t, seed, amp, pantF);
  L.lag = lag; L.vel = [vx, vy];
  const spd = Math.hypot(vx, vy), st = clamp((spd - 900) / 9000, 0, 0.13), sq = clamp(-ay * 5e-6, -0.08, 0.2) * (L.grounded || L.y > -260 ? 1 : 0.3);
  L.ss = { sx: (1 + st) / (1 + sq * 0.6), sy: (1 - sq) / (1 + st * 0.5), a: spd > 50 ? Math.atan2(vy, vx) : 0, px: L.x, py: 0 };
  L.ss.py = L.grounded ? 0 : L.y; if (Math.abs(L.ss.sx - 1) < 0.004 && Math.abs(L.ss.sy - 1) < 0.004) L.ss = null;
  return L;
}
const fighterR = (t) => memo('R', t, () => { const S = motion(R, t, 1, null, pantAmt(t)); return { S, J: solve(S) }; });
const fighterM = (t) => memo('M', t, () => { const S = motion(M, t, 2, muskOverride, pantAmt(t)); return { S, J: solve(S) }; });
const fighterK = (K, t, seed) => memo('K' + seed, t, () => { const S = motion(K, t, seed, null, 0, 0.6); return { S, J: solve(S) }; });
const smearOf = (fn, t) => { const o = {}; for (const k of ['hF', 'hB', 'fF', 'fB']) { o[k] = []; for (let i = 0; i < 6; i++) o[k].push(fn(t - i * 0.009).J[k]); } return o; };
// smooth expression changes: previous expression + blend weight over 0.14 s (heads5 interpolates all face params)
function exprB(arr, t) { let i = -1; for (let k = 0; k < arr.length; k++) { if (t >= arr[k][0]) i = k; else break; } if (i < 0) return { expr: arr[0][1] };
  return { expr: arr[i][1], expr2: i > 0 ? arr[i - 1][1] : arr[i][1], ew: Math.min(1, (t - arr[i][0]) / 0.14) }; }
const RS = t => ({ who: 'G', ...exprB(RX.expr, t), eyeGlow: track(RX.glow, t), dmg: track(RX.dmg, t), hand: 'fist', sweat: t > 39.5 && t < 43.5 });
const MS = t => ({ who: 'E', ...exprB(MX.expr, t), eyeGlow: track(MX.glow, t), xglow: track(MX.xg, t), dmg: track(MX.dmg, t), hand: step(MX.hand, t, 'fist'), sweat: t > 39.5 && t < 43.5 });

// ======================= CAMERA =======================
const C = (t, x, y, z, e = 'c') => [t, [x, y, z], e];
const CU = (j, tt, o) => { const p = fighterR(tt).J[j]; return [p[0] + o[0], p[1] + o[1]]; };
const CAM = [
  C(2.3, -200, -380, 1.25, 's'), C(3.7, -150, -380, 1.15), C(4.3, 560, -450, 0.8), C(5.2, 220, -400, 0.9), C(5.75, -70, -310, 0.86), C(6.35, -70, -310, 0.88),
  C(6.4, -380, -300, 1.35, 's'), C(7.08, -290, -300, 1.48), C(7.14, -20, -420, 0.88, 's'), C(7.7, 210, -400, 1.0), C(8.2, 380, -400, 1.05), C(8.9, 430, -430, 1.0),
  C(9.4, 500, -760, 0.88), C(9.745, 540, -640, 0.9, 's'), C(9.95, 600, -470, 0.86), C(10.05, 460, -430, 0.8), C(10.7, 320, -400, 0.85),
  C(10.85, 120, -330, 1.45, 's'), C(11.95, 135, -330, 1.58), C(12.0, 640, -250, 1.38, 's'), C(12.9, 620, -350, 1.22), C(13.5, 330, -640, 0.78), C(14.05, 240, -420, 0.86), C(14.9, 180, -400, 0.92),
  C(15.0, 620, -330, 1.5, 's'), C(15.58, 600, -330, 1.72), C(15.62, 100, -380, 0.74, 's'), C(16.3, -300, -380, 0.8), C(16.7, -380, -380, 0.84),
  C(16.75, 600, -330, 1.36, 's'), C(17.95, 620, -330, 1.48), C(18.55, ...CU('Hd', 18.65, [20, 24]), 10.0, 's'), C(18.74, ...CU('Hd', 18.65, [20, 24]), 10.8), C(18.75, ...CU('hF', 18.85, [0, 0]), 4.4, 's'), C(18.94, ...CU('hF', 18.85, [0, 0]), 4.8),
  C(18.95, ...CU('fF', 19.05, [10, -20]), 4.0, 's'), C(19.14, ...CU('fF', 19.05, [10, -20]), 4.3), C(19.15, -660, -360, 0.95, 's'), C(19.3, -660, -330, 1.12), C(19.9, -630, -420, 0.82), C(20.6, -650, -420, 1.05), C(20.95, -650, -330, 1.3), C(21.1, -630, -400, 0.8),
  C(21.35, -300, -400, 0.84), C(21.7, 600, -380, 1.08), C(22.38, 630, -430, 1.08), C(22.9, 720, -900, 0.84), C(23.3, 780, -800, 0.85), C(23.6, 700, -430, 0.72), C(24.3, 580, -400, 0.84), C(24.75, 600, -400, 0.85),
  C(24.8, 870, -230, 1.3, 's'), C(26.0, 900, -340, 1.15), C(26.5, 1520, -1760, 0.78, 's'), C(26.78, 1380, -1620, 0.74), C(26.8, 680, -760, 0.66, 's'), C(27.05, 640, -700, 0.68), C(27.4, 320, -460, 0.74), C(27.65, 300, -440, 0.76),
  C(27.7, 860, -330, 1.35, 's'), C(28.0, 520, -1450, 0.72), C(28.45, 320, -1320, 0.7), C(28.5, -230, -520, 0.74, 's'), C(29.8, -220, -450, 0.8),
  C(30.2, 880, -330, 1.4, 's'), C(30.95, 820, -350, 1.22), C(31.0, 420, -400, 0.82, 's'), C(32.6, 180, -400, 0.88),
  C(32.7, -250, -130, 1.75, 's'), C(33.6, -250, -240, 1.42), C(34.4, -100, -380, 1.0), C(34.7, 480, -460, 0.74), C(35.35, 160, -420, 0.8), C(36.05, 420, -400, 0.76),
  C(36.1, -190, -330, 1.42, 's'), C(36.33, -190, -330, 1.5), C(36.35, 800, -330, 1.42, 's'), C(36.56, 800, -330, 1.5), C(36.6, 305, -400, 0.86, 's'), C(36.95, 305, -380, 1.1), C(38.4, 305, -380, 1.32), C(38.6, 305, -400, 0.78), C(39.2, 305, -380, 0.8),
  C(40.2, -200, -230, 1.6, 's'), C(40.95, -200, -240, 1.72), C(41.0, 810, -230, 1.6, 's'), C(41.8, 810, -240, 1.72), C(41.85, 305, -380, 0.72, 's'), C(43.4, 305, -390, 0.76), C(44.1, 305, -360, 1.35, 'i'),
];
const SHAKE = [[5.15, 10, 0.3], [7.72, 26, 0.4], [8.2, 14, 0.3], [8.82, 10, 0.2], [9.05, 12, 0.25], [9.72, 30, 0.4], [9.95, 50, 1.0], [13.95, 12, 0.3], [14.62, 14, 0.25], [15.0, 18, 0.4], [15.65, 40, 0.9], [16.3, 16, 0.3],
  [19.3, 8, 1.6], [20.95, 60, 1.0], [21.75, 8, 0.15], [21.9, 8, 0.15], [22.05, 14, 0.2], [22.2, 14, 0.2], [22.38, 24, 0.3], [23.28, 40, 0.4], [23.5, 70, 1.4],
  [27.05, 70, 1.3], [28.55, 40, 1.4], [35.35, 40, 0.6], [36.0, 30, 0.6], [36.95, 50, 0.5], [37.0, 10, 1.5], [38.45, 80, 1.4], [42.6, 6, 1.6], [44.1, 60, 0.4]];
const FLASH = [[7.72, 0.5, 0.25, '255,220,150'], [9.72, 0.5, 0.2], [9.95, 0.6, 0.35, '255,210,140'], [15.65, 0.7, 0.35, '170,240,255'], [20.95, 0.28, 0.22, '255,200,90'], [23.28, 0.6, 0.2], [23.5, 0.8, 0.4, '255,200,120'],
  [27.05, 1, 0.5, '255,220,170'], [28.55, 0.55, 0.5, '180,240,255'], [35.35, 0.6, 0.3, '255,220,150'], [36.0, 0.5, 0.4, '255,180,120'], [36.95, 0.5, 0.25], [38.45, 1, 0.6]];
const IMPACT = [7.72, 9.72, 15.65, 20.95, 23.28, 27.05, 28.55, 35.35, 36.95, 38.45];
const IFRAMES = [[7.12, 3, 'inv'], [9.72, 3, 'inv'], [15.65, 6, 'cyan'], [20.95, 3, 'inv'], [23.28, 3, 'inv'], [28.55, 1, 'bwi'], [28.5667, 1, 'bw'], [35.35, 3, 'inv'], [38.45, 4, 'inv']];
// hit-freezes [t, hold s]: bodies hold, then catch up over CATCH s (no global shift -> audio stays synced)
const FREEZE = [[5.22, 0.25], [7.12, 0.08], [7.72, 0.1], [8.6, 0.05], [8.82, 0.05], [9.05, 0.06], [9.72, 0.1], [9.95, 0.08], [13.62, 0.1], [13.9, 0.1], [14.18, 0.1], [14.62, 0.07], [15.65, 0.1],
  [20.95, 0.1], [21.75, 0.05], [21.9, 0.05], [22.05, 0.05], [22.2, 0.05], [22.38, 0.08], [23.28, 0.1], [27.05, 0.08], [28.55, 0.08], [35.35, 0.1], [38.45, 0.1], [44.1, 0.05]];
const CATCH = 0.2;
export function BT(t) { let d = 0; for (const [t0, h] of FREEZE) { const a = t - t0; if (a <= 0) continue; if (a < h) d += a; else if (a < h + CATCH) d += h * (1 - EASE.io((a - h) / CATCH)); } return t - d; }
// time-stop at the fist clash: world nearly frozen, then pops back
const TSTOP = [36.97, 37.47];
function worldT(t) { return t >= TSTOP[0] && t < TSTOP[1] ? TSTOP[0] + (t - TSTOP[0]) * 0.03 : t; }
const DECALS = [{ t: 9.95, x: 660, s: 1.2, seed: 1 }, { t: 23.5, x: 860, s: 1.8, seed: 2 }, { t: 28.55, x: -250, s: 1.6, seed: 3 }, { t: 38.45, x: 305, s: 2.0, seed: 4 }, { t: 20.95, x: -660, s: 1.1, seed: 5 }];
const GOLD = '255,170,40', CYAN = '80,220,255';
const FISS = [[5.15, 330, 0.45, 11, '150,200,255', 0.6], [9.95, 660, 1.0, 1, GOLD], [19.3, -660, 1.2, 2, GOLD, 1.1], [20.95, -660, 1.5, 3, GOLD], [23.5, 860, 1.8, 4, GOLD], [28.55, -250, 1.8, 5, CYAN], [36.95, 305, 1.3, 6, GOLD, 1.2, -1], [36.95, 305, 1.3, 7, CYAN, 1.2, 1], [38.45, 305, 2.0, 8, '255,235,200'], [42.5, -220, 0.8, 9, GOLD, 1.0], [42.6, 830, 0.8, 10, CYAN, 1.0]];
const ROCKS = [[9.95, 660, 1.0, 1, 16, 'fling', GOLD], [19.3, -660, 1.1, 2, 16, 'lift', GOLD, 700, 1.65], [20.95, -660, 1.3, 3, 18, 'fling', GOLD], [23.5, 860, 1.5, 4, 22, 'fling', GOLD], [28.55, -250, 1.2, 5, 16, 'lift', CYAN, 600, 1.3],
  [36.95, 305, 1.3, 6, 22, 'lift', '255,255,255', 900, 1.5], [38.45, 305, 1.6, 7, 24, 'fling', '255,230,200'], [42.5, 305, 1.2, 8, 20, 'lift', '255,200,160', 1400, 1.6], [35.35, 260, 1.0, 9, 10, 'fling', GOLD]];
const KEY = { R: fighterR, M: fighterM };
const HITS = [[8.6, 'R', 'hF', 0.45, '255,220,160'], [8.82, 'R', 'hB', 0.75], [9.05, 'R', 'fF', 0.8], [9.72, 'R', 'fF', 1.3, '255,190,80'], [14.62, 'R', 'hF', 0.8], [21.75, 'R', 'hF', 0.45, '255,200,90'], [21.9, 'R', 'hB', 0.45, '255,200,90'], [22.05, 'R', 'hF', 0.7, '255,180,60'], [22.2, 'R', 'kF', 0.7, '255,180,60'], [22.38, 'R', 'hF', 1.1, '255,170,40']];

const SLAMS = [[9.95, 660, 1.0, '255,210,150'], [20.95, -660, 1.2, '255,190,90'], [23.5, 860, 1.4, '255,200,120'], [28.55, -250, 1.3, '150,235,255'], [38.45, 305, 1.8, '255,255,255'], [5.15, 330, 0.35, '200,200,255'], [35.85, 800, 0.3, '200,200,255']];
const DUSTS = [[5.15, 330, 0.8, 1], [9.95, 660, 1.6, 2], [10.3, 120, 0.6, 3], [13.62, 360, 0.7, 4], [13.9, -260, 0.7, 5], [14.18, -600, 0.7, 6], [5.15, 330, 0.9, 20], [16.3, -640, 0.8, 7], [20.95, -660, 1.1, 8], [23.5, 860, 2.2, 9], [23.85, 440, 0.7, 10], [27.6, -250, 0.8, 11], [29.85, -250, 1.6, 12], [35.85, 800, 0.6, 13], [39.0, -200, 0.9, 14], [39.0, 810, 0.9, 15], [4.6, 820, 0.9, 16], [16.1, -560, 0.6, 17], [7.9, 470, 0.5, 18], [16.4, -660, 0.5, 19]];
const CRATERS = [[5.15, 330, 0.42, 9], [9.95, 660, 1.1, 1], [20.95, -660, 1.0, 5], [23.5, 860, 1.6, 2], [28.55, -250, 1.5, 3], [38.45, 305, 1.9, 4]];
const TRAILS = [[7.05, 7.25, fighterR, 'fF', '255,210,120'], [8.52, 8.66, fighterR, 'hF', '255,230,180'], [8.74, 8.88, fighterR, 'hB', '255,230,180'], [8.97, 9.12, fighterR, 'fF', '255,230,180'], [9.62, 9.8, fighterR, 'fF', '255,190,80'], [14.5, 14.68, fighterR, 'hF', '255,230,180'],
  [21.7, 21.8, fighterR, 'hF', '255,170,60'], [21.85, 21.95, fighterR, 'hB', '255,170,60'], [22.0, 22.1, fighterR, 'hF', '255,170,60'], [22.15, 22.25, fighterR, 'kF', '255,170,60'], [22.3, 22.45, fighterR, 'hF', '255,170,60'], [23.02, 23.14, fighterR, 'fF', '255,170,60'], [26.8, 26.96, fighterR, 'fF', '255,170,60'], [35.05, 35.2, fighterR, 'fF', '255,170,60']];
const SMOKES = [[660, 9.95, 12.2, 1, 1], [860, 23.5, 25.6, 1.4, 0.9], [860, 23.6, 25.4, 1.0, 0.7], [-250, 29.85, 32.8, 1.2, 1], [305, 38.45, 40.5, 1.8, 1], [-660, 21.0, 22.0, 1.2, 1], [1250, 36.1, 38.4, 1.3, 1]];
const GSMOKE = [[9.95, 660, 1.2], [15.65, -300, 1.0], [20.95, -660, 1.0], [23.5, 860, 1.6], [27.1, 600, 1.0], [28.55, -250, 1.5], [36.0, 1100, 1.2], [38.45, 305, 2.0]];
const SPEED = [[8.25, 8.5, 0.7, '255,255,255'], [15.62, 16.05, 0.9, '170,240,255'], [19.4, 21.3, 0.6, '255,200,100'], [21.35, 21.65, 0.9, '255,220,150'], [23.28, 23.6, 1, '255,240,200'], [27.05, 27.5, 1, '255,255,255'], [28.55, 29.3, 0.8, '170,240,255'], [36.58, 36.95, 1, '255,255,255'], [36.95, 38.45, 0.5, '255,255,255'], [43.55, 44.1, 1, '255,255,255']];
const FLARES = [[9.72, [600, -920], 1, '255,200,120', 0.5], [15.62, [520, -340], 1.1, '170,240,255', 0.7], [20.95, [-660, -300], 1.3, '255,200,90', 0.7], [27.05, [900, -1000], 1.6, '255,210,150', 0.9], [28.55, [-250, -60], 1.4, '170,240,255', 1.3], [36.95, [305, -300], 0.8, '255,255,255', 0.5], [38.45, [305, -340], 2, '255,255,255', 0.8]];
const RINGS = [[7.72, [430, -330], 0.8, 0.45], [9.72, [600, -920], 0.9, 0.5], [9.95, [660, -60], 1.3, 0.6], [15.65, [300, -320], 1.0, 0.5], [20.95, [-660, -150], 2.2, 0.85], [21.05, [-660, -120], 1.5, 0.55], [23.28, [800, -900], 1.0, 0.5], [23.5, [860, -60], 1.6, 0.7], [27.05, [900, -1000], 1.8, 0.7], [28.55, [-250, -100], 1.5, 0.7], [35.35, [500, -200], 1.0, 0.5], [36.0, [1250, -300], 1.4, 0.6], [36.95, [305, -330], 1.2, 0.5], [38.45, [305, -340], 2.2, 0.8], [14.62, [120, -380], 0.6, 0.35], [22.38, [600, -380], 0.8, 0.4]];
let SOFT = null, CAMNOW = null;
function soft(ctx, M, fn) { if (window.NOSOFT) return; if (!SOFT) { SOFT = document.createElement('canvas'); SOFT.width = W / 4; SOFT.height = H / 4; }
  const o = SOFT.getContext('2d'); o.setTransform(1, 0, 0, 1, 0, 0); o.clearRect(0, 0, SOFT.width, SOFT.height);
  o.setTransform(new DOMMatrix().scale(0.25, 0.25).multiply(M)); fn(o);
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'lighter'; ctx.drawImage(SOFT, 0, 0, W, H); ctx.restore(); }
export function init() { initBG(); }
// ---------- v2 virtual camera: authored keys + tighter framing that keeps subjects in frame + per-shot spring + push-ins + dutch ----------
const CUTS = CAM.filter(k => k[2] === 's').map(k => k[0]);
const SPECIAL = [[0, 0.4, 'ff'], [18.0, 18.55, 'heart'], [29.0, 29.8, 'over'], [41.9, 42.45, 'eyes']];
const BOUNDS = [...CUTS, 0.4, 2.3, 18.0, 18.55, 29.0, 29.8, 41.9, 42.45, 44.45, 37.47, 36.97, 44.1].map(s2o).sort((a, b) => a - b); // output seconds
export function subT(tf, o) { let t = Math.max(0, tf + o); for (const b of BOUNDS) { if (tf < b && t >= b) t = b - 1e-4; if (t < b && tf >= b) t = b; } return t; }
const shotOf = t => { let s = 2.3; for (const c of CUTS) if (c <= t + 1e-9) s = c; return s; };
const DUTCH = { 6.4: -0.045, 10.85: 0.035, 12.0: -0.03, 15.0: 0.06, 16.75: -0.035, 18.0: -0.05, 24.8: 0.05, 27.7: -0.04, 30.2: 0.045, 32.7: -0.06, 36.1: 0.06, 36.35: -0.06, 40.2: 0.045, 41.0: -0.045 };
const POI = [[26.8, 27.1, 450, -1300, 1250, -600], [27.1, 27.7, 560, -1330, 1240, -700], [28.45, 29.95, -470, -1000, -30, 0], [35.3, 36.1, 300, -700, 1500, 0], [36.0, 37.2, 900, -800, 1600, 0], [9.55, 9.8, 380, -1150, 760, -650]];
function bboxJ(J, padH = 1.15) { let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const k of ['H', 'Sh', 'hF', 'hB', 'fF', 'fB', 'kF', 'kB', 'eF', 'eB']) { const p = J[k]; x0 = Math.min(x0, p[0] - 26); x1 = Math.max(x1, p[0] + 26); y0 = Math.min(y0, p[1] - 26); y1 = Math.max(y1, p[1] + 30); }
  const h = J.Hd, r = SK.HR * padH * 1.25; x0 = Math.min(x0, h[0] - r); x1 = Math.max(x1, h[0] + r); y0 = Math.min(y0, h[1] - r * 1.25); y1 = Math.max(y1, h[1] + r); return [x0, y0, x1, y1]; }
function subjects(t) { const o = []; if (t >= 2.3) { o.push(bboxJ(fighterR(t).J)); o.push(bboxJ(fighterM(t).J)); }
  const tr = truckAt(t); if (tr.show) o.push([tr.x - 360 * TRUCK_S, tr.y - 270, tr.x + 360 * TRUCK_S, tr.y + 10, 0.3]);
  ROB.forEach((rb, i) => { if (t >= rb.K[0].t + 0.25 && t <= rb.boom) o.push(bboxJ(fighterK(rb.K, t, 5 + i).J)); });
  for (const [a, b, x0, y0, x1, y1] of POI) if (t >= a && t <= b) o.push([x0, y0, x1, y1, 0]);
  return o; }
const SAFE = [60, 330, 1020, 1560];
function camRaw(t) {
  const c = track(CAM, t), z1 = c[2] * 1.55; let x = c[0], y = c[1], z = z1;
  if (c[2] >= 1.157) return { x, y, z: c[2] * 1.34 * 1.12 };
  if ((t >= 27.95 && t < 28.5) || (t >= 26.5 && t < 26.8)) return { x, y, z: z1 };
  const vx0 = c[0] - 540 / z1, vx1 = c[0] + 540 / z1, vy0 = c[1] - 1150 / z1, vy1 = c[1] + 770 / z1;
  let U = null; for (const b of subjects(t)) { const ix = Math.max(0, Math.min(b[2], vx1) - Math.max(b[0], vx0)), iy = Math.max(0, Math.min(b[3], vy1) - Math.max(b[1], vy0)); const fr = ix * iy / ((b[2] - b[0]) * (b[3] - b[1]));
    if (fr > (b[4] != null ? b[4] : 0.02)) U = U ? [Math.min(U[0], b[0]), Math.min(U[1], b[1]), Math.max(U[2], b[2]), Math.max(U[3], b[3])] : b.slice(0, 4); }
  if (!U) return { x, y, z: z1 * 1.12 };
  const zf = Math.min((SAFE[2] - SAFE[0]) / (U[2] - U[0]), (SAFE[3] - SAFE[1]) / (U[3] - U[1]));
  z = clamp(Math.min(z1 * 1.45, zf), z1 * 0.75, 3.4);
  const ux = (U[0] + U[2]) / 2, uy = (U[1] + U[3]) / 2; x = lerp(x, ux, 0.55); y = lerp(y, uy + 120 / z, 0.45);
  const xlo = U[2] - (SAFE[2] - 540) / z, xhi = U[0] + (540 - SAFE[0]) / z; x = xlo > xhi ? (xlo + xhi) / 2 : clamp(x, xlo, xhi);
  const ylo = U[3] - (SAFE[3] - 1150) / z, yhi = U[1] + (1150 - SAFE[1]) / z; y = ylo > yhi ? (ylo + yhi) / 2 : clamp(y, ylo, yhi);
  return { x, y, z };
}
const CAMC = new Map(), CDT = 1 / 240;
function camSmooth(t) {
  const s0 = shotOf(t), n = Math.floor((t - s0) / CDT + 1e-6), key = s0 + ':' + n;
  if (CAMC.has(key)) return CAMC.get(key);
  let st; if (n <= 0) { const r = camRaw(s0); st = { x: r.x, y: r.y, lz: Math.log(r.z), vx: 0, vy: 0, vz: 0 }; }
  else { let k = n - 1; while (k > 0 && !CAMC.has(s0 + ':' + k)) k--; let p = CAMC.get(s0 + ':' + k) || camSmooth(s0); for (let i = k + 1; i <= n; i++) { const r = camRaw(s0 + i * CDT), w = 10, z = 1, h = CDT;
      const ax = -w * w * (p.x - r.x) - 2 * z * w * p.vx, ay = -w * w * (p.y - r.y) - 2 * z * w * p.vy, az = -w * w * (p.lz - Math.log(r.z)) - 2 * z * w * p.vz;
      const q = { vx: p.vx + ax * h, vy: p.vy + ay * h, vz: p.vz + az * h }; q.x = p.x + q.vx * h; q.y = p.y + q.vy * h; q.lz = p.lz + q.vz * h; CAMC.set(s0 + ':' + i, q); p = q; } st = p; }
  CAMC.set(key, st); return st;
}
function camAt(t) {
  const s0 = shotOf(t), u = (t - s0) / CDT, n = Math.floor(u), f = u - n; const a = camSmooth(s0 + n * CDT), b = shotOf(s0 + (n + 1) * CDT) === s0 ? camSmooth(s0 + (n + 1) * CDT) : a;
  let x = lerp(a.x, b.x, f), y = lerp(a.y, b.y, f), z = Math.exp(lerp(a.lz, b.lz, f));
  let sx = 0, sy = 0; for (const [t0, A, d] of SHAKE) { if (t < t0 || t > t0 + d) continue; const uu = (t - t0) / d, amp = A * (1 - uu) * (1 - uu); sx += noise1(t * 40 + t0) * amp; sy += noise1(t * 43 + t0 * 3) * amp; }
  let push = 0, roll = 0; for (const ti of IMPACT) { const ag = t - ti; if (ag < -0.12 || ag > 1.2) continue; push += ag < 0 ? -0.025 * Math.sin((ag + 0.12) / 0.12 * Math.PI) : 0.09 * Math.exp(-ag * 5) * (1 - Math.exp(-ag * 60)); if (ag > 0) roll += 0.03 * Math.exp(-ag * 4) * Math.sin(ag * 22); }
  z *= 1 + push; let rot = (DUTCH[s0] || 0) + roll + noise1(t * 0.7 + 3) * 0.006; if (t >= 9.42 && t < 9.745) rot += Math.PI * EASE.io((t - 9.42) / 0.325);
  return { x: x + sx / z, y: y + sy / z + noise1(t * 0.9) * 3, z, q: Math.hypot(sx, sy), rot };
}
export function w2s(cam, p) { const x = (p[0] - cam.x) * cam.z + AX - W / 2, y = (p[1] - cam.y) * cam.z + AY - H / 2, c = Math.cos(cam.rot || 0), s = Math.sin(cam.rot || 0); return [x * c - y * s + W / 2, x * s + y * c + H / 2]; }
function vel(fn, t) { const a = fn(t).S, b = fn(t - 1 / 60).S; return [(a.x - b.x) * 60, (a.y - b.y) * 60]; }
function trailPts(fn, t, key, n = 7) { const o = []; for (let i = 0; i < n; i++) o.push(fn(t - i / 120).J[key]); return o; }
function jitterJ(J, t, a) { const dx = noise1(t * 70) * a, dy = noise1(t * 73 + 5) * a; const o = {}; for (const key in J) { const v = J[key]; o[key] = Array.isArray(v) && v.length === 2 && typeof v[0] === 'number' && !['up', 'hup', 'dHi', 'dLo', 'fwd'].includes(key) ? [v[0] + dx, v[1] + dy] : v; } return o; }
const bez = (a, c, b, u) => [lerp(lerp(a[0], c[0], u), lerp(c[0], b[0], u), u), lerp(lerp(a[1], c[1], u), lerp(c[1], b[1], u), u)];

// ======================= LOCAL FX =======================
function plasma(ctx, x, y, r, t, a = 1) {
  if (r <= 0) return; ctx.save(); ctx.globalAlpha = a; ctx.globalCompositeOperation = 'lighter'; glow(ctx, x, y, r * 4.5, CYAN, 0.9);
  for (let i = 0; i < 6; i++) { const an = hash(i + Math.floor(t * 24)) * TAU, L = r * (1.6 + hash(i * 3 + Math.floor(t * 24)) * 1.8); F.bolt(ctx, x, y, x + Math.cos(an) * L, y + Math.sin(an) * L, i + Math.floor(t * 30) * 7, 2.5, '80,220,255', '230,255,255', 0.35); }
  ctx.fillStyle = rg(ctx, x, y, 0, r, [[0, '#ffffff'], [0.4, 'rgba(200,250,255,.95)'], [0.8, 'rgba(60,200,255,.7)'], [1, 'rgba(40,150,255,0)']]); ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  ctx.strokeStyle = 'rgba(220,250,255,.9)'; ctx.lineWidth = 3; for (let k2 = 0; k2 < 2; k2++) { ctx.beginPath(); ctx.ellipse(x, y, r * 1.4, r * 0.4, t * 6 + k2 * 1.6, 0, TAU); ctx.stroke(); } ctx.restore();
}
// ======================= BALL PATHS =======================
const JUG = [2.55, 3.05, 3.55]; const IGN = 3.55;
let BALLREST = null;
function ballRest() { if (!BALLREST) { const f = fighterR(7.12).J.fF; BALLREST = [f[0] + 10, -24]; } return BALLREST; }
function jugBall(t) { // normal football 2.3..7.12
  const foot = tt => { const J = fighterR(tt).J, f = tt === JUG[2] ? J.fB : J.fF; return [f[0] + 4, f[1] - 30]; };
  const H = 150;
  if (t < JUG[0]) { const p = foot(JUG[0]); const u = (t - (JUG[0] - 0.5)) / 0.5; return [p[0], p[1] - 4 * H * u * (1 - u) * 0.5 - (1 - u) * 60]; }
  for (let i = 0; i < JUG.length - 1; i++) if (t < JUG[i + 1]) { const a = foot(JUG[i]), b = foot(JUG[i + 1]), u = (t - JUG[i]) / (JUG[i + 1] - JUG[i]); return [lerp(a[0], b[0], u), lerp(a[1], b[1], u) - 4 * H * u * (1 - u)]; }
  const a = foot(JUG[2]), b = ballRest(); if (t < 3.95) { const u = (t - JUG[2]) / 0.4; return [lerp(a[0], b[0], u), lerp(a[1], b[1], u) - 4 * 260 * u * (1 - u)]; }
  if (t < 4.15) { const u = (t - 3.95) / 0.2; return [b[0], b[1] - 4 * 22 * u * (1 - u)]; } return b;
}
const handMid = (J) => mix(J.hF, J.hB, 0.5);

// ======================= RENDER =======================
export function render(ctx, tOut) {
  TOUT = tOut; const t = o2s(tOut);
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  if (t < 0.4) return flashForward(ctx, t);
  if (t < 2.3) return hook(ctx, (t - 0.4) * 2.3 / 1.9);
  if (t >= 44.45) return endCard(ctx, t);
  if (t >= 18.0 && t < 18.55) return heartShot(ctx, t);
  if (t >= 29.0 && t < 29.8) return overheadShot(ctx, t);
  if (t >= 41.9 && t < 42.45) return splitEyes(ctx, t);
  const tw = worldT(t); fight(ctx, tw, t);
  if (t >= TSTOP[0] && t < TSTOP[1]) timeStop(ctx, tw, t);
  texts(ctx, t); grain(ctx, t);
}
// ---------- projectile paths (shared by drawing + lighting) ----------
const FK = () => ({ tgt: handMid(fighterM(7.72).J), st0: ballRest() });
function fkBall(t, d = 0) { const { tgt, st0 } = FK(), u = clamp((t - 7.12) / 0.6 - d, 0, 1); return bez(st0, [lerp(st0[0], tgt[0], 0.45), -620], tgt, EASE.io(u) * 0.3 + u * 0.7); }
const SHOTS = () => [[23.08, 23.28, add(fighterR(23.08).J.fF, [20, -10]), fighterM(23.28).J.Sh, 50, 62], [26.9, 27.05, add(fighterR(26.9).J.fF, [24, -18]), [900, -1000], 34, 46], [35.12, 35.35, [fighterR(35.12).J.fF[0] + 30, -56], [truckAt(35.35).x - 63, -200], 56, 64]];
function shotPos(sh, t) { const [t0, t1, from, to] = sh, u = clamp((t - t0) / (t1 - t0), 0, 1); return mix(from, to, EASE.i(u) * 0.4 + u * 0.6); }
const raAt = t => track([[18.6, 0], [19.2, 1.1], [21.3, 1.1], [21.6, 0.6], [24.0, 0.5], [24.6, 0], [34.0, 0], [34.4, 0.9], [36.1, 0.9], [36.4, 1.3], [38.45, 1.3], [38.6, 0], [42.45, 0], [42.8, 1.4]], t);
const maAt = t => track([[14.85, 0], [15.1, 0.7], [16.2, 0.7], [16.5, 0], [25.3, 0], [25.6, 0.7], [26.9, 0.3], [27.7, 0.3], [28.0, 0.8], [29.9, 0.8], [30.4, 0], [36.05, 0], [36.4, 1.3], [38.45, 1.3], [38.6, 0], [42.6, 0], [42.95, 1.4]], t);
const BOOMS = () => [...ROB.map((rb, i) => [rb.boom, fighterK(rb.K, rb.boom, 5 + i).S.x, fighterK(rb.K, rb.boom, 5 + i).S.y - 100, '120,220,255', 0.6, 1.4]),
  [23.28, ...fighterM(23.28).J.Sh, GOLD, 0.9, 1.2], [27.05, 900, -1000, '255,170,80', 2.0, 1.3], [36.0, 1250, -300, '255,160,70', 1.6, 1.8], [38.45, 305, -340, '255,240,220', 2.4, 2.2], [9.95, 660, -40, '255,200,120', 1.2, 1.0], [20.95, -660, -60, '255,190,90', 1.2, 1.0], [23.5, 860, -40, '255,190,110', 1.5, 1.4], [28.55, -250, -60, CYAN, 1.4, 1.4], [7.72, ...handMid(fighterM(7.72).J), GOLD, 0.9, 0.6], [35.35, truckAt(35.35).x - 63, -200, GOLD, 1.0, 0.7]];
function lightsAt(t, r, m) {
  const L = []; const A = (p, rgb, I, R = 600) => { if (I > 0.01) L.push({ p, rgb, I, R }); };
  if (t >= 6.4 && t < 7.12) A(jugBall(t), GOLD, clamp((t - 6.4) / 0.6, 0, 1) * 0.6, 350);
  if (t >= 7.12 && t < 7.74) A(fkBall(t), GOLD, 1.1, 650);
  for (const sh of SHOTS()) if (t >= sh[0] - 0.2 && t < sh[1]) A(t < sh[0] ? add(r.J.fF, [24, -14]) : shotPos(sh, t), GOLD, 1.1, 650);
  const ra = raAt(t), ma = maAt(t); A(r.J.Sp, '255,140,40', ra * 0.8, 520); A(m.J.Sp, '70,200,255', ma * 0.7, 520);
  if (t > 14.9 && t < 15.62) A(m.J.hB, CYAN, clamp((t - 14.9) / 0.6, 0, 1) * 1.1, 600);
  if (t >= 15.62 && t < 16.35) { A(m.J.hF, CYAN, 1.6, 800); A([-200, -200], CYAN, 1.2, 900); }
  if (t > 28.5 && t < 29.9) A([-250, -350], '120,230,255', 2.4 * clamp((29.9 - t) / 0.3, 0, 1), 1100);
  for (const [t0, x, y, rgb, s, d] of BOOMS()) { const ag = t - t0; if (ag >= 0 && ag < d) A([x, y], rgb, s * 1.6 * Math.pow(1 - ag / d, 2), 700 * s); }
  for (const [t0, x, s, , rgb, sp] of FISS) { const ag = t - t0; if (ag > 0) A([x, -10], rgb, 0.55 * s * clamp(1 - (ag - (sp || 0.35)) / 3.5, 0.15, 1) * clamp(ag / 0.2, 0, 1), 520 * s); }
  if (t > 36.95 && t < 38.5) { const c = mix(r.J.hF, m.J.hF, 0.5); A(add(c, [-80, 0]), GOLD, 1.4, 800); A(add(c, [80, 0]), CYAN, 1.4, 800); }
  if ((t > 36.1 && t < 38.45) || (t > 42.5 && t < 44.3)) { A(r.J.hF, GOLD, 0.7, 380); A(m.J.hF, CYAN, 0.7, 380); }
  const tr = truckAt(t); if (tr.show && tr.lights > 0) A([tr.x - 330, -130], '220,240,255', 0.8 * tr.lights, 700);
  if (t > 26.35 && t < 27.07) { const u = (t - 26.35) / 0.7; A(mix([1950, -2200], [900, -1000], EASE.i(u) * 0.3 + u * 0.7), '255,160,60', 1.3, 900); }
  if (t > 23.5 && t < 44.4) A([860, 300], '255,120,40', 0.35 * track([[23.5, 0], [24.2, 1], [38.45, 1], [39, 1.6]], t), 1400);
  return L;
}
const MOON = { rim: '150,175,255', rimA: 0.55, shd: [-0.42, 0.9] };
function litFor(J, L) {
  const c = J.Sp; let s = [0, 0, 0], tot = 0, d = [0, 0];
  for (const l of L) { const dd = sub(c, l.p), q = dd[0] * dd[0] + dd[1] * dd[1], w = l.I / (1 + q / (l.R * l.R)); const rgb = l.rgb.split(',').map(Number); s = s.map((v, i) => v + rgb[i] * w); tot += w; d = add(d, mul(norm(dd), w)); }
  if (tot < 0.04) return { ...MOON, tint: 0 };
  const k = clamp(tot, 0, 1), col = s.map(v => Math.round(clamp(v / tot, 0, 255)));
  const mixC = col.map((v, i) => Math.round(lerp([150, 175, 255][i], v, k)));
  return { rim: mixC.join(','), rimA: clamp(0.55 + tot * 0.5, 0.55, 1), shd: norm(mix(MOON.shd, norm(d), k)), tint: clamp(tot * 0.26, 0, 0.3), tintC: col.join(','), lp: sub(c, mul(norm(d), 300)) };
}
let OFF = null;
function litDraw(ctx, M, lit, bb, fn) {
  setShade(lit.shd);
  if (!lit.tint || lit.tint < 0.02) { fn(ctx); return; }
  if (!OFF) { OFF = document.createElement('canvas'); OFF.width = W * SS; OFF.height = H * SS; ssPatch(OFF.getContext('2d'), SS); } const o = OFF.getContext('2d');
  const p0 = M.transformPoint(new DOMPoint(bb[0], bb[1])), p1 = M.transformPoint(new DOMPoint(bb[2], bb[3])), p2 = M.transformPoint(new DOMPoint(bb[0], bb[3])), p3 = M.transformPoint(new DOMPoint(bb[2], bb[1]));
  const sx0 = clamp(Math.floor(Math.min(p0.x, p1.x, p2.x, p3.x)) - 40, 0, W), sx1 = clamp(Math.ceil(Math.max(p0.x, p1.x, p2.x, p3.x)) + 40, 0, W), sy0 = clamp(Math.floor(Math.min(p0.y, p1.y, p2.y, p3.y)) - 40, 0, H), sy1 = clamp(Math.ceil(Math.max(p0.y, p1.y, p2.y, p3.y)) + 40, 0, H);
  if (sx1 <= sx0 || sy1 <= sy0) return;
  o.setTransform(1, 0, 0, 1, 0, 0); o.globalCompositeOperation = 'source-over'; o.globalAlpha = 1; o.clearRect(sx0, sy0, sx1 - sx0, sy1 - sy0);
  o.setTransform(M); fn(o);
  o.globalCompositeOperation = 'source-atop'; const c = mix([(bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2], lit.lp, 0.5), e = add(c, sub(c, lit.lp));
  o.fillStyle = lg(o, lit.lp[0], lit.lp[1], e[0], e[1], [[0, `rgba(${lit.tintC},${lit.tint})`], [0.5, `rgba(${lit.tintC},${lit.tint * 0.55})`], [1, `rgba(${lit.tintC},${lit.tint * 0.1})`]]); o.fillRect(bb[0] - 200, bb[1] - 200, bb[2] - bb[0] + 400, bb[3] - bb[1] + 400);
  o.globalCompositeOperation = 'source-over';
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.drawImage(OFF, sx0 * SS, sy0 * SS, (sx1 - sx0) * SS, (sy1 - sy0) * SS, sx0, sy0, sx1 - sx0, sy1 - sy0); ctx.restore();
}
function hitPulse(who, t) { let a = 0; for (const [th, w, key, s] of HITS) { if (w === who) continue; const ag = t - th; if (ag >= 0 && ag < 0.5) a += s * Math.exp(-ag * 9) * Math.cos(ag * 38); } for (const th of IMPACT) { const ag = t - th; if (ag >= 0 && ag < 0.5) a += 0.6 * Math.exp(-ag * 9) * Math.cos(ag * 38); } return clamp(a, -0.6, 0.9); }
const MOUTH = {};
function mouthOpen(who, t) { const tab = (window.MOUTHS || {})[who]; if (!tab) return 0; let v = 0; for (const [t0, env] of tab) { const i = Math.floor((TOUT - s2o(t0)) * 50); if (i >= 0 && i < env.length) v = Math.max(v, env[i]); } return v; }

function fight(ctx, t, tOut = t) {
  const cam = camAt(t), tb = BT(t);
  const S = new DOMMatrix().translate(W / 2, H / 2).rotate(cam.rot * 180 / Math.PI).translate(-W / 2, -H / 2);
  const M = S.translate(AX, AY).scale(cam.z, cam.z).translate(-cam.x, -cam.y);
  CAMNOW = { ...cam, S, M };
  const r = fighterR(tb), m = fighterM(tb);
  const LS = lightsAt(t, r, m);
  const tints = [['255,90,30', track([[19.2, 0], [20.1, 0.75], [24.5, 0.6], [25.5, 0.15], [36.1, 0.15], [36.5, 0.45], [38.45, 0.45], [39.0, 0.35], [42.4, 0.35], [43.5, 0.6]], t)],
    ['60,200,255', track([[15.55, 0], [15.65, 0.5], [16.4, 0], [27.9, 0], [28.6, 0.85], [30.0, 0.6], [31.2, 0.1], [36.1, 0.1], [36.5, 0.4], [38.45, 0.4], [39.0, 0.14], [42.4, 0.14], [43.5, 0.45]], t)]];
  const ENV = { decals: DECALS, tints, lights: LS, M, quake: cam.q * 0.9 + (t > 19.3 && t < 21 ? 6 : 0) + (t > 36.95 && t < 38.45 ? 10 : 0) + (t > 42.5 && t < 44.1 ? 8 : 0), fires: track([[9.95, 0], [10.6, 0.25], [23.5, 0.3], [24.2, 0.7], [38.45, 0.75], [39.0, 1]], t), dark: t > 39 && t < 42.4 ? 0.12 : 0, slams: SLAMS }; ENV.blow = blowAt(t);
  skyLayer(ctx, cam, t, S, M, ENV, r, m, LS);
  ctx.setTransform(S); ENV.groundOnly = true; drawCity(ctx, cam, t, ENV);
  groundGrade(ctx, M, cam, t, r, m);
  ctx.setTransform(M);
  const shadow = (x, y, s = 1, a = 1) => { const h = clamp(-(y + 186) / 700, 0, 1); ctx.fillStyle = rg(ctx, x, 12, 0, 120 * s * (1 - h * 0.5), [[0, `rgba(0,0,0,${0.55 * (1 - h) * a})`], [1, 'rgba(0,0,0,0)']]); ctx.save(); ctx.translate(x, 12); ctx.scale(1, 0.16); ctx.translate(-x, -12); ctx.beginPath(); ctx.arc(x, 12, 120 * s * (1 - h * 0.5), 0, TAU); ctx.fill(); ctx.restore(); };
  // ground FX
  F.trench(ctx, ballRest()[0], 300, clamp((t - 7.12) / 0.6, 0, 1), t - 7.12, GOLD, 11);
  F.trench(ctx, 520, -1300, clamp((t - 15.62) / 0.15, 0, 1), t - 15.62, CYAN, 12);
  for (const [t0, x, s, seed, rgb, sp] of FISS) if (t >= t0) F.fissures(ctx, x, t - t0, s, seed, rgb, 3.5, sp || 0.35, 9);
  for (const [t0, x, s, seed] of CRATERS) if (t >= t0) F.crater(ctx, x, t - t0, s, seed);
  // truck
  const tr = truckAt(t); if (tr.show) { shadow(tr.x, 0, 3.2); F.cybertruck(ctx, tr.x, tr.y, TRUCK_S * (tr.sc || 1), -1, t, tr); if (t > 3.9 && t < 4.75) { for (const wx of [-205, 212]) { const px = tr.x - wx * TRUCK_S; F.sparks(ctx, px, -6, (t - 3.9) % 0.25, 16, Math.floor(t * 4) + wx, '255,210,140', 900, 900, 0.9); F.sparks(ctx, px, -6, (t - 3.775) % 0.25, 12, Math.floor(t * 4 + 0.5) + wx + 3, '255,180,100', 700, 900, 0.8); }
    tireSmoke(ctx, tr, t); } if (t > 34.6 && t < 35.35) tireSmoke(ctx, tr, t); }
  // auras (soft buffer)
  const ra = raAt(t), ma = maAt(t);
  soft(ctx, M, (o) => { if (ra > 0) F.aura(o, r.J, t, ra, '255,150,30', 1.15); if (ma > 0) F.aura(o, m.J, t, ma, '70,210,255', 1.15); for (const l of LS) if (l.I > 0.3) glow(o, l.p[0], l.p[1], l.R * 0.6, l.rgb, Math.min(0.5, l.I * 0.18)); });
  if (ra > 0.05) F.flameAura(ctx, r.J, t, ra, 'gold', 1);
  if (ma > 0.05) F.flameAura(ctx, m.J, t, ma * 0.8, 'cyan', 2);
  // rocks
  for (const [t0, x, s, seed, n, mode, rgb, span, dur] of ROCKS) F.rocks(ctx, x, t - t0, s, seed, n, mode, rgb, span || 500, dur || 2.5);
  // robots
  ROB.forEach((rb, i) => { if (t < rb.K[0].t || t > rb.boom) return; const f = fighterK(rb.K, tb, 5 + i); shadow(f.S.x, f.S.y); let J = f.J; if (t > 15.62 && t < rb.boom) J = jitterJ(J, t, 4);
    const lit = litFor(J, LS); const sm = smearOf(tt => fighterK(rb.K, tt, 5 + i), tb);
    litDraw(ctx, M, lit, bboxJ(J), (c) => drawFighter(c, J, { who: 'O', expr: t > rb.boom - 0.25 ? 'pain' : 'serious', vel: f.S.vel, lag: f.S.lag, ss: f.S.ss, hand: 'fist', rim: lit.rim, rimA: lit.rimA, smear: sm, hsq: 1.48 }, t + i));
    if (t > rb.K[0].t && t < rb.K[1].t) { const ft = mix(J.fF, J.fB, 0.5); F.jet(ctx, ft[0], ft[1], t, 1); }
    const al = t - rb.K[1].t; if (al >= 0 && al < 0.9) { F.shockwave(ctx, f.S.x, 0, al, 0.32, '120,220,255', 0.6); F.sparks(ctx, f.S.x, -10, al, 24, 40 + i, '160,230,255', 900, 900, 0.9); } });
  // ghosts
  for (const [a, b, fn, rgb] of [[8.25, 8.48, fighterR, '255,200,120'], [21.35, 21.65, fighterR, '255,150,40'], [36.58, 36.95, fighterR, '255,150,40'], [36.58, 36.95, fighterM, '80,220,255'], [43.55, 44.1, fighterR, '255,150,40'], [43.55, 44.1, fighterM, '80,220,255'], [20.6, 20.95, fighterR, '255,200,90']])
    if (t >= a && t <= b) for (let i = 1; i <= 4; i++) drawGhost(ctx, fn(tb - i * 0.03).J, rgb, 0.1 * (1 - i / 5));
  for (const [a, b, fn, key, rgb] of TRAILS) if (t >= a && t <= b) F.trail(ctx, trailPts(fn, tb, key, 9), 30, rgb);
  // fighters
  shadow(r.S.x, r.S.y); if (t > 2.3) shadow(m.S.x, m.S.y);
  let rJ = r.J; if ((t > 14.95 && t < 15.62) || (t > 28.55 && t < 29.85) || (t > 36.95 && t < 38.45)) rJ = jitterJ(rJ, t, t > 28.55 && t < 29.85 ? 6 : 3);
  let mJ = m.J; if (t > 36.95 && t < 38.45) mJ = jitterJ(mJ, t + 3, 3);
  const hpR = hitPulse('R', t), hpM = hitPulse('M', t);
  const litR = litFor(rJ, LS), litM = litFor(mJ, LS);
  const spinU = clamp((tb - 20.6) / 0.33, 0, 1), rSpin = spinU > 0 && spinU < 1 ? Math.cos(EASE.io(spinU) * TAU) : null;
  const rSt = { ...RS(t), spinX: rSpin, vel: r.S.vel, lag: r.S.lag, ss: r.S.ss, smear: smearOf(fighterR, tb), rim: litR.rim, rimA: litR.rimA, rimC: `rgba(${litR.rim},${litR.rimA * 0.8})`, wind: clamp(-r.S.lag[0] * r.S.fc * 0.03, -1, 2.5) + Math.sin(t * 3.1) * 0.12, hsx: 1 + hpR * 0.18, mo: mouthOpen('R', t) };
  const mSt = { ...MS(t), vel: m.S.vel, lag: m.S.lag, ss: m.S.ss, smear: smearOf(fighterM, tb), rim: litM.rim, rimA: litM.rimA, rimC: `rgba(${litM.rim},${litM.rimA * 0.8})`, wind: clamp(-m.S.lag[0] * m.S.fc * 0.03, -1, 2.5) + Math.sin(t * 3.3) * 0.12, hsx: 1 + hpM * 0.18, mo: mouthOpen('M', t) };
  const dR = () => litDraw(ctx, M, litR, bboxJ(rJ), c => drawFighter(c, rJ, rSt, t)), dM = () => litDraw(ctx, M, litM, bboxJ(mJ), c => drawFighter(c, mJ, mSt, t));
  const mFirst = t > 9.5 && t < 10.0;
  if (mFirst) dM(); dR(); if (!mFirst) dM();
  setShade(MOON.shd);
  // ---------- BALLS ----------
  if (t >= 2.3 && t < 7.12) { const b = jugBall(t); const ig = t < IGN ? 0 : 0.55 + 0.45 * Math.exp(-(t - IGN) * 3) + clamp((t - 6.4) / 0.6, 0, 1) * 0.4;
    if (ig > 0) F.flameBall(ctx, b[0], b[1], 25, t, 0, -1, ig); F.football(ctx, b[0], b[1], 25, t, 1, t < 3.95 ? 12 : (t < 4.3 ? 6 : 0)); if (ig > 0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, b[0], b[1], 90, '255,150,40', 0.5 * ig); ctx.restore(); }
    const ag = t - IGN; if (ag >= 0 && ag < 0.6) { F.impact(ctx, b[0], b[1], ag, 0.5, GOLD, 31); F.sparks(ctx, b[0], b[1], ag, 26, 32, '255,200,90', 700, 700, 0.8); } }
  // bicycle meteor: the ball becomes a comet riding Musk into the ground
  if (t >= 9.72 && t < 9.97) { const p = add(m.J.Sp, [-30, -40]), q = fighterR(9.72).J.fF, u = clamp((t - 9.72) / 0.23, 0, 1); comet(ctx, mix(q, p, EASE.oo(clamp(u * 3, 0, 1))), [p[0] - q[0], p[1] - q[1] + 300], 58, t); }
  if (t >= 7.12 && t < 7.74) { const p = fkBall(t), p2 = fkBall(t, 0.03); F.fireBall(ctx, p[0], p[1], lerp(28, 44, (t - 7.12) / 0.6), t, p[0] - p2[0], p[1] - p2[1]); }
  if (t > 22.9 && t < 23.08) { const f = r.J.fF; F.fireBall(ctx, f[0] + 20, f[1] - 10, 50 * EASE.o(clamp((t - 22.9) / 0.15, 0, 1)), t, -1, 1); }
  if (t > 26.55 && t < 26.9) { const f = r.J.fF; F.fireBall(ctx, f[0] + 24, f[1] - 18, 32 * EASE.o(clamp((t - 26.55) / 0.25, 0, 1)), t, 0, 1); }
  if (t > 34.5 && t < 35.12) { const f = fighterR(35.12).J.fF, g = EASE.o(clamp((t - 34.5) / 0.4, 0, 1)); F.fireBall(ctx, f[0] + 30, -56, 56 * g, t, 0, 1, g); }
  for (const sh of SHOTS()) if (t >= sh[0] && t <= sh[1]) { const p = shotPos(sh, t), u = (t - sh[0]) / (sh[1] - sh[0]); F.fireBall(ctx, p[0], p[1], lerp(sh[4], sh[5], u), t, sh[3][0] - sh[2][0], sh[3][1] - sh[2][1]); }
  // ---------- MUSK PLASMA + BEAM ----------
  if (t > 14.9 && t < 15.66) { const h = m.J.hB; plasma(ctx, h[0] - 30, h[1], lerp(8, 50, EASE.o(clamp((t - 14.9) / 0.6, 0, 1))), t); F.suck(ctx, h[0] - 30, h[1], t, clamp((t - 14.9) / 0.3, 0, 1), CYAN); }
  if (t >= 15.62 && t < 16.35) { const h = m.J.hF; const w = 76 * EASE.oo(clamp((t - 15.62) / 0.08, 0, 1)) * (1 + 0.5 * clamp((t - 15.7) / 0.3, 0, 1)) * clamp((16.35 - t) / 0.2, 0, 1);
    F.beam(ctx, h[0] - 20, h[1], -1800, h[1] + 60, w, t, CYAN); plasma(ctx, h[0] - 20, h[1], w * 0.9, t); if (t < 16.0) silhouette(ctx, M, rJ, rSt, t, clamp((16.0 - t) / 0.12, 0, 1)); }
  // robot explosions + booms
  ROB.forEach((rb, i) => { const age = t - rb.boom; if (age < 0 || age > 1.6) return; const p = fighterK(rb.K, rb.boom, 5 + i).S; F.bigBoom(ctx, p.x, p.y - 100, age, 0.6, '120,220,255', 20 + i, 1.4); });
  // ---------- HITS ----------
  HITS.forEach(([th, who, key, s, rgb], i) => { const age = t - th; if (age < 0 || age > 1.2) return; const p = KEY[who](th).J[key]; F.impact(ctx, p[0], p[1], age, s, rgb || '255,255,255', i + 1); F.sparks(ctx, p[0], p[1], age, 22, i + 3, rgb || '255,230,200', 900, 600, s); });
  { const a7 = t - 7.72; if (a7 >= 0 && a7 < 1.2) { const p = handMid(fighterM(7.72).J); F.impact(ctx, p[0], p[1], a7, 1.5, GOLD, 51); F.sparks(ctx, p[0], p[1], a7, 44, 52, '255,210,120', 1200, 700, 1.2); } }
  { const a = t - 23.28; if (a >= 0 && a < 1.6) { const p = fighterM(23.28).J.Sh; F.bigBoom(ctx, p[0], p[1], a, 0.9, GOLD, 61, 1.2); } }
  for (const [t0, x, s, rgb] of SLAMS) F.shockwave(ctx, x, 0, t - t0, s, rgb, 0.9);
  for (const [t0, x, s, seed] of DUSTS) F.dust(ctx, x, 0, t - t0, s, seed);
  if (t > 26.35 && t < 27.07) { const u = (t - 26.35) / 0.7, a0 = [1950, -2200], a1 = [900, -1000], p = mix(a0, a1, EASE.i(u) * 0.3 + u * 0.7), ang = Math.atan2(a1[1] - a0[1], a1[0] - a0[0]); F.smokeTrail(ctx, a0, p, t, 0.9); F.rocket(ctx, p[0], p[1], ang, 0.9, t, 1); }
  clouds(ctx, t);
  F.bigBoom(ctx, 900, -1000, t - 27.05, 2.0, '255,170,80', 71, 1.3);
  if (t > 28.5 && t < 29.9) { const w = 170 * EASE.oo(clamp((t - 28.5) / 0.1, 0, 1)) * clamp((29.9 - t) / 0.3, 0, 1); F.beam(ctx, -250, -4200, -250, 0, w, t, CYAN); glow(ctx, -250, 0, 650, CYAN, 0.8 * w / 170); F.sparks(ctx, -250, -20, (t - 28.5) % 0.6, 34, Math.floor((t - 28.5) / 0.6) + 80, '180,240,255', 1300, 900, 1.2); }
  F.bigBoom(ctx, 1250, -300, t - 36.0, 1.6, '255,160,70', 81, 1.8);
  { const tw = SHOTS()[2][3], a = t - 35.35; if (a >= 0 && a < 1.2) { F.impact(ctx, tw[0], tw[1], a, 1.8, GOLD, 82); F.sparks(ctx, tw[0], tw[1], a, 44, 83, '230,240,255', 1300, 700, 1.3); F.glassShards(ctx, tw[0], tw[1], a < 0.3 ? a * 0.3 : a - 0.21, 84, 46, 1.2); } }
  if (t > 36.95 && t < 38.5) { const c = mix(r.J.hF, m.J.hF, 0.5), u = clamp((t - 36.95) / 0.3, 0, 1), pul = 1 + 0.12 * Math.sin(t * 30);
    glow(ctx, c[0] - 60, c[1], 280 * u * pul, GOLD, 0.45); glow(ctx, c[0] + 60, c[1], 280 * u * pul, CYAN, 0.45); glow(ctx, c[0], c[1], 60 * u * pul, '255,255,255', 0.95);
    F.clashWaves(ctx, c[0], c[1], t - 36.95);
    for (let i = 0; i < 5; i++) F.bolt(ctx, c[0], c[1], c[0] + (hash(i + Math.floor(t * 20)) - 0.3) * 760, c[1] + (hash(i * 5 + Math.floor(t * 20)) - 0.5) * 760, i + Math.floor(t * 30), 4.5, i % 2 ? '80,220,255' : '255,170,40', '255,255,255');
    F.sparks(ctx, c[0], c[1], (t - 36.95) % 0.5, 34, Math.floor((t - 36.95) * 2) + 90, '255,240,200', 1400, 300, 1.2); }
  F.bigBoom(ctx, 305, -340, t - 38.45, 2.4, '255,240,220', 91, 2.2);
  if ((t > 36.1 && t < 38.45) || (t > 42.5 && t < 44.3)) { F.fireFist(ctx, r.J.hF, t, 1.3); plasma(ctx, m.J.hF[0], m.J.hF[1], 26 + 6 * Math.sin(t * 20), t); }
  // lingering smoke over craters / impacts
  for (const [x, t0, t1, s, d] of SMOKES) F.smokeCol(ctx, x, t, t0, t1, s, d);
  F.groundSmoke(ctx, t, GSMOKE, cam);
  if (t > 25.25 && t < 25.9) { const h = m.J.Hd, a = clamp((t - 25.25) / 0.2, 0, 1); for (const dx of [8, 34]) { glow(ctx, h[0] - dx * m.S.fc, h[1] - 6, 30, CYAN, a); glow(ctx, h[0] - dx * m.S.fc, h[1] - 6, 8, '255,255,255', a); } }
  smokeFlatten(ctx, t);
  // ---------- SCREEN FX ----------
  ctx.setTransform(S);
  if (cam.y < -1000 && t > 27.6) satellites(ctx, t, clamp((-cam.y - 1000) / 300, 0, 1), cam);
  if (t > 9.95 && t < 10.7) fgRocks(ctx, w2s(cam, [660, -40]), t - 9.95, 7, '255,180,90');
  if (t > 23.5 && t < 24.2) fgRocks(ctx, w2s(cam, [860, -40]), t - 23.5, 17, '255,170,60');
  if (t > 19.3 && t < 21.0) glassRain(ctx, t - 19.3, cam);
  fgRubble(ctx, cam, t);
  for (const [a, b, kk, rgb] of SPEED) if (t >= a && t <= b) F.speedLines(ctx, t, 'radial', kk * (1 - (t - a) / (b - a) * 0.4), rgb);
  for (const [t0, wp, s, rgb, d] of FLARES) { const age = t - t0; if (age < 0 || age > d) continue; const sp = w2s(cam, wp); F.lensFlare(ctx, sp[0], sp[1], s * cam.z, rgb, (1 - age / d)); }
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  for (const [t0, wp, s, d] of RINGS) { const age = t - t0; if (age < 0 || age > d) continue; const sp = w2s(cam, wp); F.distortRing(ctx, sp[0], sp[1], age / d, s * cam.z); }
  if (t > 19.3 && t < 21.3) { const sp = w2s(cam, [-660, 0]); F.heatWarp(ctx, sp[1] - 700 * cam.z, sp[1] + 60, 7, t); }
  if (t > 36.95 && t < 38.45) F.heatWarp(ctx, 500, 1500, 9, t);
  if (t > 42.5 && t < 44.1) F.heatWarp(ctx, 700, 1600, 6 * clamp((t - 42.5) / 0.6, 0, 1), t);
  if (t > 28.55 && t < 29.9) { const sp = w2s(cam, [-250, 0]); F.heatWarp(ctx, sp[1] - 900 * cam.z, sp[1] + 80, 8, t); }
  if (t > 23.5 && t < 44.4) F.heatWarp(ctx, 1300, 1920, 2.2 * track([[23.5, 0], [24.5, 1], [39, 1.5]], t), t * 0.7);
  F.embers(ctx, t, 50, '255,170,60', track([[9.95, 0], [10.3, 0.4], [12, 0], [19.3, 0], [19.8, 1], [24.5, 0.7], [26, 0.25], [34, 0.25], [34.4, 0.9], [44, 1]], t), 3);
  F.embers(ctx, t, 40, '120,220,255', track([[15.62, 0], [15.8, 0.6], [16.6, 0], [28.5, 0], [28.9, 1], [30.5, 0], [36, 0], [36.4, 0.8], [38.5, 0.6], [42.6, 0.6], [43, 1]], t), 7);
  F.embers(ctx, t, 60, '170,160,170', track([[38.6, 0], [39.2, 0.7], [42.4, 0.7], [43, 0.2]], t), 11, -0.6);
  F.ash(ctx, t, track([[23.5, 0], [24.5, 0.6], [38.45, 0.6], [39, 1], [44, 1]], t), cam);
  post(ctx, t, cam, LS, r, m);
  if (t > 23.28 && t < 24.1) crackedScreen(ctx, w2s(cam, fighterM(23.28).J.Sh), t - 23.28, 5, 1);
}
function satellites(ctx, t, a, cam) { const y0 = 720 + (cam.y + 1450) * 0.4, y1 = 480 + (cam.y + 1450) * 0.4; F.satellites(ctx, t, a, 60, y0, 1020, y1, 11, clamp((t - 28.3) / 0.15, 0, 1) * clamp((28.6 - t) / 0.1, 0, 1));
  const pts = []; for (let i = 0; i < 11; i++) { const u = i / 10, x = lerp(60, 1020, u), y = lerp(y0, y1, u) + Math.sin(u * 3 + t) * 6; pts.push([x, y]); } if (a > 0.3) laserGrid(ctx, t, cam, pts); }
function post(ctx, t, cam, LS, r, m) {
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  godRays(ctx, cam, LS, t);
  bloom(ctx, 0.3);
  grade(ctx, t);
  { let ca = 0; for (const t0 of IMPACT) { const a = t - t0; if (a >= 0 && a < 0.35) ca = Math.max(ca, 1 - a / 0.35); } if (ca > 0.02) chromAb(ctx, 7 * ca); }
  const inIF = IFRAMES.some(([t0, n]) => t >= t0 && t < t0 + n / 60);
  for (const [t0, a, d, rgb] of FLASH) { if (t < t0 || t > t0 + d) continue; const u = (t - t0) / d; ctx.fillStyle = `rgba(${rgb || '255,255,255'},${a * (1 - u) * (1 - u) * (inIF ? 0.25 : 1)})`; ctx.fillRect(0, 0, W, H); }
  for (const [t0, n, mode] of IFRAMES) if (t >= t0 && t < t0 + n / 60) F.impactFrame(ctx, mode);
  // fade in from hook
  if (t < 2.55) { ctx.fillStyle = `rgba(255,255,255,${clamp(1 - (t - 2.3) / 0.25, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
  ctx.fillStyle = rg(ctx, W / 2, H / 2, H * 0.35, H * 0.72, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,12,.6)']]); ctx.fillRect(0, 0, W, H);
  if (t > 43.95) { const u = clamp((t - 43.95) / 0.15, 0, 1); ctx.fillStyle = `rgba(255,255,255,${u})`; ctx.fillRect(0, 0, W, H); }
}
function texts(ctx, t) {
  const Y = 360, S = (txt, t0, dur, col, gc, size = 120) => F.shout(ctx, txt, null, W / 2, Y, t - t0, dur, col, gc, size);
  S('GOLDEN FREE KICK!', 6.85, 1.2, '#fff1b8', 'rgba(255,190,40,1)');
  S('BICYCLE METEOR!', 9.3, 1.0, '#ffe6b0', 'rgba(255,160,40,1)');
  S('OPTIMUS ARMY!', 13.45, 1.1, '#e0fbff', 'rgba(60,210,255,1)');
  S('PLASMA CANNON!', 15.0, 1.1, '#e0fbff', 'rgba(60,210,255,1)');
  S('CR7 MODE', 19.35, 1.4, '#ffffff', 'rgba(255,80,40,1)', 150);
  F.shout(ctx, null, 'SIUUU!', W / 2, 340, t - 20.93, 0.95, '#fff4c8', 'rgba(255,170,40,1)', 210);
  S('METEOR VOLLEY!', 22.85, 1.0, '#fff1b8', 'rgba(255,170,40,1)');
  S('FALCON BOOSTER!', 26.3, 1.1, '#e0fbff', 'rgba(60,210,255,1)');
  S('ORBITAL STRIKE!', 27.72, 1.2, '#e0fbff', 'rgba(60,210,255,1)');
  S('MAX FREE KICK!', 34.8, 1.0, '#fff1b8', 'rgba(255,190,40,1)');
  S('FINAL CLASH', 36.6, 1.2, '#ffffff', 'rgba(255,255,255,1)', 140);
}

// ======================= HOOK =======================
function techBG(ctx, t) {
  ctx.fillStyle = lg(ctx, 0, 900, 0, H, [[0, '#021226'], [0.5, '#053a66'], [1, '#0aa0d8']]); ctx.fillRect(0, 0, W, H);
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(90,220,255,.18)'; ctx.lineWidth = 2;
  for (let i = -10; i <= 10; i++) { ctx.beginPath(); ctx.moveTo(540 + i * 60, 1150); ctx.lineTo(540 + i * 260, H); ctx.stroke(); }
  for (let j = 0; j < 12; j++) { const y = 1150 + Math.pow((j + (t * 2) % 1) / 12, 2) * 800; ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
  for (let i = 0; i < 40; i++) { const x = hash(i) * W, ph = (t * (0.6 + hash(i + 1)) + hash(i + 2)) % 1, y = H - ph * 900; ctx.fillStyle = `rgba(140,240,255,${0.7 * (1 - ph)})`; ctx.fillRect(x, y, 3, 18); } ctx.restore();
}
function hook(ctx, t) {
  const u = EASE.oo(clamp(t / 0.35, 0, 1));
  ctx.save(); ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(W, 0); ctx.lineTo(W, 860); ctx.lineTo(0, 1060); ctx.closePath(); ctx.clip();
  ctx.fillStyle = lg(ctx, 0, 0, 0, 1060, [[0, '#ffb020'], [0.5, '#a23a05'], [1, '#3a0a02']]); ctx.fillRect(0, 0, W, 1060);
  ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < 60; i++) { const x = hash(i) * W, ph = (t * (0.8 + hash(i + 1)) + hash(i + 2)) % 1, y = 1100 - ph * 1100, rr = 40 + hash(i + 3) * 120; ctx.fillStyle = rg(ctx, x, y, 0, rr, [[0, `rgba(255,${150 + hash(i) * 80 | 0},40,${0.5 * (1 - ph)})`], [1, 'rgba(255,60,0,0)']]); ctx.fillRect(x - rr, y - rr, 2 * rr, 2 * rr); } ctx.restore();
  ctx.save(); ctx.beginPath(); ctx.moveTo(0, 1060); ctx.lineTo(W, 860); ctx.lineTo(W, H); ctx.lineTo(0, H); ctx.closePath(); ctx.clip(); techBG(ctx, t); ctx.restore();
  const gx = lerp(-400, 610, u), nx = lerp(1500, 470, u);
  const clipTop = () => { ctx.beginPath(); ctx.moveTo(-50, -50); ctx.lineTo(W + 50, -50); ctx.lineTo(W + 50, 860); ctx.lineTo(-50, 1068); ctx.closePath(); ctx.clip(); };
  const clipBot = () => { ctx.beginPath(); ctx.moveTo(-50, 1068); ctx.lineTo(W + 50, 852); ctx.lineTo(W + 50, H + 50); ctx.lineTo(-50, H + 50); ctx.closePath(); ctx.clip(); };
  ctx.save(); clipTop(); ctx.translate(gx, 420); ctx.rotate(-0.08); ctx.scale(2.05, 2.05); ronaldoHead(ctx, { expr: 'smirk', eyeGlow: 0.35, bust: 1, wind: 0.4 + Math.sin(t * 4) * 0.2 }, t); ctx.restore();
  ctx.save(); clipBot(); ctx.translate(nx, 1430); ctx.rotate(0.06); ctx.scale(-2.1, 2.1); muskHead(ctx, { expr: 'grin', eyeGlow: 0.25, bust: 1, wind: 0.3 }, t); ctx.restore();
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; F.bolt(ctx, -20, 1064, W + 20, 856, Math.floor(t * 20), 8, '200,220,255', '255,255,255', 0.06); ctx.restore();
  F.shout(ctx, null, 'RONALDO', 540, 800, t - 0.35, 1.95, '#fff', 'rgba(255,60,60,1)', 390);
  F.shout(ctx, null, 'ELON MUSK', 540, 1150, t - 0.5, 1.8, '#fff', 'rgba(80,210,255,1)', 400);
  const vu = clamp((t - 0.7) / 0.2, 0, 1); if (vu > 0) { ctx.save(); ctx.translate(W / 2, 962); const s = lerp(3, 1, EASE.oo(vu)); ctx.scale(s, s); ctx.rotate(-0.18); ctx.font = '220px MB'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.shadowColor = 'rgba(255,40,40,1)'; ctx.shadowBlur = 50; ctx.lineWidth = 22; ctx.strokeStyle = '#000'; ctx.strokeText('VS', 0, 0); ctx.fillStyle = lg(ctx, 0, -100, 0, 100, [[0, '#fff'], [0.5, '#ffd34a'], [1, '#ff3a1a']]); ctx.fillText('VS', 0, 0); ctx.restore(); }
  F.shout(ctx, null, 'WHO WINS?', W / 2, 1640, t - 1.3, 1.0, '#fff', 'rgba(255,255,255,1)', 250);
  if (t > 0.03 && t < 0.15) { ctx.fillStyle = `rgba(255,255,255,${0.6 * (1 - (t - 0.03) / 0.12)})`; ctx.fillRect(0, 0, W, H); }
  if (t > 0.7 && t < 0.8) { ctx.fillStyle = `rgba(255,255,255,${0.5 * (1 - (t - 0.7) / 0.1)})`; ctx.fillRect(0, 0, W, H); }
  if (t > 2.15) { ctx.fillStyle = `rgba(255,255,255,${clamp((t - 2.15) / 0.15, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
}
// ======================= END CARD =======================
function endCard(ctx, t) {
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  { const z = 1 + (t - 44.45) * 0.008; ctx.setTransform(z, 0, 0, z, W / 2 * (1 - z), 900 * (1 - z)); }
  const a = clamp((t - 44.75) / 0.6, 0, 1);
  F.embers(ctx, t, 30, '255,170,60', a * 0.5, 3); F.embers(ctx, t, 30, '80,220,255', a * 0.5, 9);
  F.slam(ctx, 'WHO WINS?', W / 2, 330, t - 44.95, 150, '#ffffff', 'rgba(255,255,255,.9)');
  if (t > 45.9) { const u = EASE.oo(clamp((t - 45.9) / 0.5, 0, 1)), b = 1 + 0.02 * Math.sin(t * 2);
    ctx.save(); ctx.globalAlpha = u; ctx.translate(lerp(-200, 255, u), 700); ctx.scale(1.62 * b, 1.62 * b); ronaldoHead(ctx, { expr: 'angry', eyeGlow: 0.5, dmg: 1, bust: 1, wind: 0.3 }, t); ctx.restore(); glow(ctx, 255, 700, 360, GOLD, 0.22 * u);
    ctx.save(); ctx.globalAlpha = u; ctx.translate(lerp(1280, 825, u), 700); ctx.scale(-1.62 * b, 1.62 * b); muskHead(ctx, { expr: 'angry', eyeGlow: 0.2, dmg: 1, bust: 1, wind: 0.3 }, t); ctx.restore(); glow(ctx, 825, 700, 360, CYAN, 0.22 * u);
    ctx.fillStyle = lg(ctx, 0, 1010, 0, 1140, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,0,1)']]); ctx.fillRect(-200, 1010, W + 400, 130); ctx.fillStyle = '#000'; ctx.fillRect(-200, 1139, W + 400, 700);
    F.slam(ctx, '?', W / 2, 690, t - 46.1, 200, '#ffd34a', 'rgba(255,200,60,1)'); }
  F.slam(ctx, 'PART 2 SOON', W / 2, 1290, t - 46.6, 110, '#ffd34a', 'rgba(255,160,40,1)');
  endCrack(ctx, t);
  F.slam(ctx, 'SUBSCRIBE TO FIND OUT', W / 2, 1420, t - 47.9, 64, '#ffffff', 'rgba(80,210,255,1)');
  if (t > 52.2) { ctx.fillStyle = `rgba(0,0,0,${clamp((t - 52.2) / 0.3, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
}
export const DBG = { fighterR, fighterM, ballRest, truckAt, camAt };

// ======================= v2 SHOT HELPERS / POST =======================
const mkCv = (w, h, ss = 1) => { const c = document.createElement('canvas'); c.width = Math.round(w * ss); c.height = Math.round(h * ss); return c; };
let SKYB = null, SKYQ = null, SKYF = null;
function skyLayer(ctx, cam, t, S, M, ENV, r, m, LS) {
  if (!SKYB) { SKYB = mkCv(W / 2, H / 2); SKYQ = mkCv(W / 6, H / 6); SKYF = mkCv(W, H, Math.min(SS, 2)); }
  // close-ups (camera zoom > ~2) render the sky/skyline at full resolution with only a light depth blur, so the city
  // stays crisp instead of upscaled mush; wide shots keep the cheap half-res buffer
  const hi = cam.z > 2.0, BUF = hi ? SKYF : SKYB, rs0 = BUF.width / W;
  const o = BUF.getContext('2d'); o.setTransform(1, 0, 0, 1, 0, 0); o.globalAlpha = 1; o.globalCompositeOperation = 'source-over'; o.fillStyle = '#070a1e'; o.fillRect(0, 0, BUF.width, BUF.height);
  o.setTransform(new DOMMatrix().scale(rs0, rs0).multiply(S));
  drawCity(o, cam, t, { ...ENV, skyOnly: true });
  const gy = (0 - cam.y) * cam.z + AY, ra = raAt(t), ma = maAt(t);
  const rs = M.transformPoint(new DOMPoint(r.J.Sp[0], r.J.Sp[1])), ms = M.transformPoint(new DOMPoint(m.J.Sp[0], m.J.Sp[1]));
  // smoke bank above the skyline (depth + contrast), thickens with destruction
  const dmg = track([[0, 0.25], [9.95, 0.25], [10.5, 0.45], [23.5, 0.5], [24.2, 0.75], [38.45, 0.8], [39, 1]], t);
  for (let i = 0; i < 16; i++) { const x = ((hash(i * 3) * W * 1.6 - cam.x * cam.z * 0.06 + t * 8) % (W * 1.6) + W * 1.6) % (W * 1.6) - W * 0.3, y = gy - 560 - hash(i * 5) * 520, rr = 170 + hash(i) * 230;
    o.fillStyle = rg(o, x, y, 0, rr, [[0, `rgba(10,6,14,${0.42 * dmg})`], [1, 'rgba(10,6,14,0)']]); o.beginPath(); o.arc(x, y, rr, 0, TAU); o.fill(); }
  // split atmosphere: warm on Ronaldo's side, cool on Musk's side (only when the fighters' powers are up)
  o.globalCompositeOperation = 'lighter';
  if (t > 6.3) { glow(o, rs.x, gy - 200, 900, '255,90,20', 0.08 + 0.22 * Math.min(1, ra)); glow(o, ms.x, gy - 200, 900, '20,150,255', 0.07 + 0.22 * Math.min(1, ma)); }
  o.globalCompositeOperation = 'source-over';
  // darken + calm the city behind active auras so windows don't fizz through them
  for (const [p, a] of [[rs, ra], [ms, ma]]) if (a > 0.05) { const R0 = 560 * cam.z; o.fillStyle = rg(o, p.x, p.y, 0, R0, [[0, `rgba(4,3,8,${0.6 * Math.min(1, a)})`], [0.6, `rgba(4,3,8,${0.3 * Math.min(1, a)})`], [1, 'rgba(4,3,8,0)']]); o.fillRect(p.x - R0, p.y - R0, 2 * R0, 2 * R0); }
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over'; ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high'; ctx.drawImage(BUF, 0, 0, W, H);
  const q = SKYQ.getContext('2d'); q.imageSmoothingQuality = 'high'; q.drawImage(BUF, 0, 0, SKYQ.width, SKYQ.height);
  ctx.globalAlpha = hi ? 0.22 : clamp(0.3 + 0.35 * (cam.z - 0.9) / 0.8 + 0.25 * Math.max(Math.min(1, ra), Math.min(1, ma)), 0.25, 0.8); ctx.drawImage(SKYQ, 0, 0, W, H); ctx.restore();
}
function groundGrade(ctx, M, cam, t, r, m) {
  ctx.save(); ctx.setTransform(M); const x0 = cam.x - 1600 / cam.z, w = 3200 / cam.z;
  ctx.fillStyle = lg(ctx, 0, 30, 0, 900, [[0, 'rgba(4,4,10,0)'], [0.35, 'rgba(4,4,10,.3)'], [1, 'rgba(4,4,10,.7)']]); ctx.fillRect(x0, 30, w, 2400);
  ctx.globalCompositeOperation = 'lighter'; ctx.translate(0, 50); ctx.scale(1, 0.2); const ra = raAt(t), ma = maAt(t);
  if (ra > 0.05) glow(ctx, r.S.x, 0, 640, '255,140,30', 0.24 * Math.min(1, ra)); if (ma > 0.05) glow(ctx, m.S.x, 0, 640, '40,170,255', 0.22 * Math.min(1, ma));
  ctx.restore();
}
function tireSmoke(ctx, tr, t) {
  for (const wx of [-205, 212]) for (let i = 0; i < 12; i++) { const ph = (t * 3 + i / 12) % 1, px = tr.x - wx * TRUCK_S + ph * 300 + Math.sin(i * 3 + t) * 20, py = -20 - ph * 140, rr = 30 + ph * 120, al = (1 - ph) * 0.4;
    ctx.fillStyle = rg(ctx, px, py, 0, rr, [[0, `rgba(190,190,205,${al})`], [1, 'rgba(150,150,170,0)']]); ctx.beginPath(); ctx.arc(px, py, rr, 0, TAU); ctx.fill(); }
}
function comet(ctx, p, dir, r, t) {
  const d = norm(dir), n = [-d[1], d[0]], L = 900, tail = sub(p, mul(d, L));
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (const [w, c, a] of [[r * 2.6, '255,110,20', 0.35], [r * 1.5, '255,190,70', 0.55], [r * 0.6, '255,250,220', 0.8]]) { ctx.fillStyle = lg(ctx, p[0], p[1], tail[0], tail[1], [[0, `rgba(${c},${a})`], [1, `rgba(${c},0)`]]);
    ctx.beginPath(); ctx.moveTo(p[0] + n[0] * w, p[1] + n[1] * w); ctx.lineTo(tail[0], tail[1]); ctx.lineTo(p[0] - n[0] * w, p[1] - n[1] * w); ctx.closePath(); ctx.fill(); }
  ctx.restore(); F.fireBall(ctx, p[0], p[1], r, t, d[0], d[1]);
}
let SIL = null;
function silhouette(ctx, M, J, st, t, a) {
  if (a <= 0) return; if (!SIL) { SIL = mkCv(W, H, SS); ssPatch(SIL.getContext('2d'), SS); } const o = SIL.getContext('2d');
  o.setTransform(1, 0, 0, 1, 0, 0); o.globalCompositeOperation = 'source-over'; o.clearRect(0, 0, W, H); o.setTransform(M); drawFighter(o, J, st, t);
  o.setTransform(1, 0, 0, 1, 0, 0); o.globalCompositeOperation = 'source-in'; o.fillStyle = '#03040a'; o.fillRect(0, 0, W, H); o.globalCompositeOperation = 'source-over';
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = a; ctx.drawImage(SIL, 0, 0, W, H); ctx.restore();
}
function fgRocks(ctx, sp, age, seed, rgb) { // rocks thrown toward the camera (screen space, growing)
  const Rn = rng(seed * 41 + 1);
  for (let i = 0; i < 9; i++) { const a = -Math.PI / 2 + (Rn() - 0.5) * 2.6, sp0 = 500 + Rn() * 900, d0 = Rn() * 0.12, sz = 14 + Rn() * 22, spin = (Rn() - 0.5) * 8, sh = []; const nv = 7; for (let k = 0; k < nv; k++) { const q = k / nv * TAU + Rn() * 0.4, rr = 0.7 + Rn() * 0.4; sh.push([Math.cos(q) * rr, Math.sin(q) * rr * 0.85]); }
    const tt = age - d0; if (tt <= 0) continue; const g = Math.exp(tt * 3.2), x = sp[0] + Math.cos(a) * sp0 * tt * g * 0.8, y = sp[1] + Math.sin(a) * sp0 * tt * g * 0.6 + 600 * tt * tt, s = sz * g; if (s > 900) continue;
    ctx.save(); ctx.translate(x, y); ctx.rotate(spin * tt + i); ctx.beginPath(); sh.forEach((p, k) => k ? ctx.lineTo(p[0] * s, p[1] * s) : ctx.moveTo(p[0] * s, p[1] * s)); ctx.closePath();
    ctx.fillStyle = '#0d0d14'; ctx.fill(); ctx.lineWidth = Math.max(2, s * 0.05); ctx.strokeStyle = INK; ctx.stroke(); ctx.clip(); ctx.rotate(-(spin * tt + i)); const dx = sp[0] - x, dy = sp[1] - y, l = Math.hypot(dx, dy) || 1;
    ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = `rgba(${rgb},.45)`; ctx.beginPath(); ctx.arc(dx / l * s * 0.9, dy / l * s * 0.9, s * 0.9, 0, TAU); ctx.fill(); ctx.restore(); }
}
function glassRain(ctx, age, cam) { // windows blown out by the aura blast: glints falling in front of the skyline
  const a = clamp(1 - (age - 1.0) / 0.7, 0, 1); if (a <= 0) return; ctx.save(); ctx.globalCompositeOperation = 'lighter';
  if (age < 0.15) { ctx.fillStyle = `rgba(255,200,140,${0.25 * (1 - age / 0.15)})`; ctx.fillRect(0, 300, W, 900); }
  for (let i = 0; i < 140; i++) { const x0 = hash(i * 1.7) * W, y0 = 380 + hash(i * 2.3) * 800, vx = (hash(i + 4) - 0.5) * 300, tt = Math.max(0, age - hash(i + 9) * 0.15), x = x0 + vx * tt, y = y0 + 220 * tt + 900 * tt * tt * 0.5;
    const tw = 0.4 + 0.6 * Math.abs(Math.sin(age * 18 + i)), sz = 1.5 + hash(i + 2) * 3; ctx.fillStyle = `rgba(${hash(i) < 0.6 ? '255,220,170' : '190,235,255'},${a * tw})`; ctx.fillRect(x - sz, y - sz * 0.3, sz * 2, sz * 0.6); ctx.fillRect(x - sz * 0.3, y - sz, sz * 0.6, sz * 2); }
  ctx.restore();
}
function fgRubble(ctx, cam, t) { // out-of-focus foreground rubble with parallax (depth layer)
  const gy = (0 - cam.y) * cam.z + AY; if (gy > H - 140) return; const n = t < 9.95 ? 4 : t < 23.5 ? 7 : 10, Rn = rng(77);
  for (let i = 0; i < 10; i++) { const bx = Rn() * (W + 600), s = 50 + Rn() * 80, yo = Rn() * 50, warm = Rn() < 0.5; if (i >= n) continue; const x = ((bx - cam.x * cam.z * 1.5) % (W + 600) + (W + 600)) % (W + 600) - 300, y = H - 10 - yo, pts = [];
    for (let k = 0; k <= 6; k++) { const a = Math.PI + k / 6 * Math.PI; pts.push([x + Math.cos(a) * s * (1.2 + hash(i * 7 + k) * 0.5), y + Math.sin(a) * s * (0.5 + hash(i * 3 + k) * 0.4)]); }
    ctx.beginPath(); pts.forEach((p, k) => k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.lineTo(x + s * 1.7, H + 20); ctx.lineTo(x - s * 1.7, H + 20); ctx.closePath(); ctx.fillStyle = '#040407'; ctx.fill();
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = warm ? 'rgba(255,130,40,.35)' : 'rgba(60,180,255,.35)'; ctx.lineWidth = 3; ctx.beginPath(); pts.slice(1, 5).forEach((p, k) => k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke(); ctx.restore(); }
}
function smokeFlatten(ctx, t) { // smoke gathers around Ronaldo during CR7 MODE, then the SIUU landing flattens it outward
  if (t < 19.3 || t > 22.2) return; const blast = t - 20.95;
  for (let i = 0; i < 18; i++) { const sg = i % 2 ? 1 : -1, d0 = 120 + hash(i * 3.3) * 420, rr0 = 80 + hash(i * 1.9) * 90, bill = clamp((t - 19.3) / 1.2, 0, 1);
    let px = -660 + sg * d0, py = -40 - hash(i + 5) * 260 * bill, rr = rr0 * (0.6 + bill * 0.6), sy = 1, a = 0.5 * bill;
    if (blast > 0) { const e = EASE.o(clamp(blast / 0.7, 0, 1)); px += sg * 1300 * e; py = lerp(py, -30, e); sy = lerp(1, 0.32, e); rr *= 1 + e * 0.8; a *= 1 - clamp(blast / 1.25, 0, 1); }
    ctx.save(); ctx.translate(px, py); ctx.scale(1.3, sy); ctx.fillStyle = rg(ctx, 0, 0, 0, rr, [[0, `rgba(48,38,44,${a})`], [1, 'rgba(48,38,44,0)']]); ctx.beginPath(); ctx.arc(0, 0, rr, 0, TAU); ctx.fill(); ctx.restore(); }
}
function crackedScreen(ctx, sp, age, seed, s) {
  const a = clamp(1 - (age - 0.45) / 0.35, 0, 1); if (a <= 0) return; const Rn = rng(seed * 17), g = EASE.oo(clamp(age / 0.08, 0, 1));
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.lineCap = 'round'; ctx.lineJoin = 'miter';
  const lines = []; for (let i = 0; i < 14; i++) { let an = i / 14 * TAU + Rn() * 0.3, x = sp[0], y = sp[1]; const pts = [[x, y]], L = (500 + Rn() * 900) * g; for (let k = 0; k < 7; k++) { an += (Rn() - 0.5) * 0.5; x += Math.cos(an) * L / 7; y += Math.sin(an) * L / 7; pts.push([x, y]); } lines.push(pts); }
  for (const [w, c] of [[7, `rgba(0,0,0,${0.55 * a})`], [2.5, `rgba(255,255,255,${0.9 * a})`]]) { ctx.strokeStyle = c; ctx.lineWidth = w; for (const P of lines) { ctx.beginPath(); P.forEach((p, k) => k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke(); }
    for (const rr of [70, 170]) { ctx.beginPath(); lines.forEach((P, k) => { const q = P[Math.min(P.length - 1, rr === 70 ? 1 : 2)]; k ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]); }); ctx.closePath(); ctx.stroke(); } }
  ctx.fillStyle = `rgba(255,255,255,${0.12 * a})`; ctx.beginPath(); lines.forEach((P, k) => { const q = P[1]; k ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]); }); ctx.closePath(); ctx.fill();
  ctx.restore();
}
const CLOUDP = [1556, -1760];
function clouds(ctx, t) {
  if (t < 24.8 || t > 27.8) return; const pa = t - 26.64;
  ctx.save();
  for (let i = 0; i < 24; i++) { let x = 950 + hash(i * 2.1) * 1300, y = -1760 + (hash(i * 3.7) - 0.5) * 170, rr = 110 + hash(i * 1.3) * 170; let al = 0.55;
    if (pa > 0) { const dx = x - CLOUDP[0], dy = y - CLOUDP[1], d = Math.hypot(dx, dy) || 1, k = Math.max(0, 1 - d / 520); const e = EASE.o(clamp(pa / 0.6, 0, 1)); x += dx / d * 420 * k * e; y += dy / d * 260 * k * e; al *= 1 - 0.7 * k * e; }
    ctx.fillStyle = rg(ctx, x - rr * 0.2, y - rr * 0.35, 0, rr, [[0, `rgba(150,155,190,${al})`], [0.6, `rgba(90,92,130,${al * 0.75})`], [1, 'rgba(60,60,100,0)']]); ctx.beginPath(); ctx.ellipse(x, y, rr * 1.5, rr * 0.7, 0, 0, TAU); ctx.fill(); }
  if (pa > 0 && pa < 0.8) { const u = pa / 0.8; ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = `rgba(255,220,190,${0.8 * (1 - u)})`; ctx.lineWidth = 18 * (1 - u) + 2; ctx.beginPath(); ctx.ellipse(CLOUDP[0], CLOUDP[1], 120 + 600 * EASE.o(u), 40 + 160 * EASE.o(u), -0.3, 0, TAU); ctx.stroke(); glow(ctx, CLOUDP[0], CLOUDP[1], 500, '255,170,90', 0.5 * (1 - u)); }
  if (t > 27.05) { ctx.globalCompositeOperation = 'lighter'; glow(ctx, 900, -1000, 1500, '255,140,60', 0.35 * clamp(1 - (t - 27.05) / 0.7, 0, 1)); }
  ctx.restore();
}
function laserGrid(ctx, t, cam, pts) {
  const a = clamp((t - 27.85) / 0.45, 0, 1) * clamp((28.62 - t) / 0.07, 0, 1); if (a <= 0) return; const tgt = w2s(cam, [-250, 0]);
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineCap = 'round'; const fl = 0.75 + 0.25 * Math.sin(t * 70);
  const ln = (p, q, w, al) => { ctx.strokeStyle = `rgba(80,220,255,${al * 0.4 * a * fl})`; ctx.lineWidth = w * 3; ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(q[0], q[1]); ctx.stroke(); ctx.strokeStyle = `rgba(225,250,255,${al * a * fl})`; ctx.lineWidth = w; ctx.stroke(); };
  for (let i = 0; i < pts.length; i++) { const p = pts[i]; const grow = clamp((t - 27.85 - i * 0.025) / 0.2, 0, 1); ln(p, mix(p, tgt, grow), 2.5, 0.8); if (i + 1 < pts.length) ln(p, pts[i + 1], 2, 0.7); if (i + 2 < pts.length) { ln(p, [mix(p, pts[i + 2], 0.5)[0], p[1] + 160], 1.5, 0.5); ln([mix(p, pts[i + 2], 0.5)[0], p[1] + 160], pts[i + 2], 1.5, 0.5); } }
  glow(ctx, tgt[0], Math.min(tgt[1], H - 100), 400 * a, '80,220,255', 0.4 * a); ctx.restore();
}
function flashForward(ctx, t) { // 0.4 s cold open: the final fist clash, impact frame -> white
  fight(ctx, 38.32 + t * 0.25, 38.32); ctx.setTransform(1, 0, 0, 1, 0, 0);
  if (t < 0.1) F.impactFrame(ctx, 'inv'); else if (t < 0.15) F.impactFrame(ctx, 'bw');
  if (t < 0.03) { ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H); }
  if (t > 0.28) { ctx.fillStyle = `rgba(255,255,255,${clamp((t - 0.28) / 0.1, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
  grain(ctx, t);
}
function heartShot(ctx, t) { // heartbeat: black frame, only Ronaldo's burning eyes
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  const b = Math.max(Math.exp(-Math.max(0, t - 18.02) * 9), Math.exp(-Math.max(0, t - 18.3) * 9) * (t > 18.3 ? 1 : 0)), z = 4.0 * (1 + (t - 18) * 0.06 + b * 0.03);
  ctx.save(); ctx.translate(540 - 51 * z, 930); ctx.scale(z, z); ronaldoHead(ctx, { expr: 'angry', eyeGlow: 1, wind: 0.2 }, t); ctx.restore();
  ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = rg(ctx, 540, 925, 60, 620, [[0, 'rgba(255,255,255,1)'], [0.35, 'rgba(60,40,30,1)'], [1, 'rgba(0,0,0,1)']]); ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, 640); ctx.fillRect(0, 1240, W, H); ctx.restore();
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (const ex of [20, 82]) { const x = 540 - 51 * z + (ex + 3) * z, y = 930 - 2 * z; glow(ctx, x, y, 260 * (0.8 + b * 0.4), '255,170,40', 0.55 + 0.3 * b); glow(ctx, x, y, 70, '255,240,200', 0.7); } ctx.restore();
  ctx.fillStyle = `rgba(120,0,0,${0.25 * b})`; ctx.fillRect(0, 0, W, H); grain(ctx, t);
}
function overheadShot(ctx, t) { // top-down reveal of the Orbital Strike crater
  const u = (t - 29.0) / 0.8, z = lerp(1.25, 1.0, EASE.o(u)); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#12131b'; ctx.fillRect(0, 0, W, H);
  ctx.save(); ctx.translate(540, 900); ctx.scale(z, z); ctx.rotate(0.15 + u * 0.05); const Rn = rng(303);
  for (let i = 0; i < 260; i++) { const x = (Rn() - 0.5) * 1800, y = (Rn() - 0.5) * 2600, v = 20 + Rn() * 30 | 0; ctx.fillStyle = `rgba(${v},${v + 2},${v + 10},.6)`; ctx.fillRect(x, y, 3 + Rn() * 8, 3 + Rn() * 6); }
  ctx.fillStyle = 'rgba(230,210,120,.4)'; for (let y = -1400; y < 1400; y += 260) ctx.fillRect(-430, y, 14, 140);
  // radial cracks glowing cyan
  for (let i = 0; i < 22; i++) { let an = i / 22 * TAU + Rn() * 0.2, x = Math.cos(an) * 330, y = Math.sin(an) * 330; const w = 10 + Rn() * 14; ctx.beginPath(); ctx.moveTo(x, y); const P = [[x, y]]; for (let k = 0; k < 8; k++) { an += (Rn() - 0.5) * 0.6; x += Math.cos(an) * (70 + Rn() * 80); y += Math.sin(an) * (70 + Rn() * 80); P.push([x, y]); }
    ctx.lineCap = 'round'; ctx.strokeStyle = '#030306'; ctx.lineWidth = w; ctx.beginPath(); P.forEach((p, k) => k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke();
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = `rgba(80,220,255,${0.75 * (1 - u * 0.4)})`; ctx.lineWidth = w * 0.35; ctx.stroke(); ctx.restore(); }
  // crater bowl + broken rim slabs
  ctx.fillStyle = rg(ctx, 0, 0, 40, 360, [[0, '#03040a'], [0.75, '#090a12'], [1, 'rgba(0,0,0,.0)']]); ctx.beginPath(); ctx.arc(0, 0, 360, 0, TAU); ctx.fill();
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 0, 0, 300, '80,220,255', 0.55 * (1 - u * 0.5)); if (u < 0.35) glow(ctx, 0, 0, 500, '220,250,255', 1 - u / 0.35); ctx.restore();
  for (let i = 0; i < 26; i++) { const an = i / 26 * TAU + Rn() * 0.15, rr = 330 + Rn() * 40, s = 40 + Rn() * 40; ctx.save(); ctx.translate(Math.cos(an) * rr, Math.sin(an) * rr); ctx.rotate(an + (Rn() - 0.5) * 0.5);
    ctx.beginPath(); ctx.moveTo(-s * 0.4, -s * 0.6); ctx.lineTo(s * 0.5, -s * 0.5); ctx.lineTo(s * 0.4, s * 0.6); ctx.lineTo(-s * 0.5, s * 0.5); ctx.closePath(); ctx.fillStyle = Rn() < 0.5 ? '#3b3e50' : '#2a2c3a'; ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 3; ctx.stroke();
    ctx.fillStyle = 'rgba(80,220,255,.25)'; ctx.fillRect(-s * 0.5, -s * 0.6, s * 0.2, s * 1.1); ctx.restore(); }
  // Ronaldo, tiny, sprawled in the middle
  { const J = fighterR(29.3).J; ctx.save(); ctx.scale(0.62, 0.62); ctx.rotate(-0.4); ctx.translate(-J.Sp[0], -J.Sp[1]); drawFighter(ctx, J, { ...RS(29.3), vel: [0, 0], lag: [0, 0], rim: '120,230,255', rimA: 1 }, t); ctx.restore(); }
  // drifting smoke + embers
  for (let i = 0; i < 12; i++) { const an = hash(i) * TAU, d = 200 + hash(i + 3) * 500 + u * 120, rr = 140 + hash(i + 5) * 160; ctx.fillStyle = rg(ctx, Math.cos(an) * d, Math.sin(an) * d, 0, rr, [[0, 'rgba(40,40,52,.45)'], [1, 'rgba(40,40,52,0)']]); ctx.beginPath(); ctx.arc(Math.cos(an) * d, Math.sin(an) * d, rr, 0, TAU); ctx.fill(); }
  ctx.restore();
  F.embers(ctx, t, 40, '120,220,255', 0.8, 7);
  ctx.fillStyle = rg(ctx, W / 2, H / 2, H * 0.3, H * 0.7, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,12,.7)']]); ctx.fillRect(0, 0, W, H); grade(ctx, t); grain(ctx, t);
}
function splitEyes(ctx, t) { // split screen: both sets of eyes before the last rush
  const u = (t - 41.9) / 0.55, z = 4.0 * (1 + u * 0.08); ctx.setTransform(1, 0, 0, 1, 0, 0);
  const half = (top, draw, bg, glowc) => { ctx.save(); ctx.beginPath(); if (top) { ctx.moveTo(0, 0); ctx.lineTo(W, 0); ctx.lineTo(W, 900); ctx.lineTo(0, 1020); } else { ctx.moveTo(0, 1020); ctx.lineTo(W, 900); ctx.lineTo(W, H); ctx.lineTo(0, H); } ctx.closePath(); ctx.clip();
    ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H); draw(); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = top ? 'rgb(255,214,180)' : 'rgb(240,222,210)'; ctx.fillRect(0, 0, W, H); ctx.restore(); };
  half(true, () => { ctx.save(); ctx.translate(540 - 51 * z + (1 - u) * 40, 470); ctx.scale(z, z); ronaldoHead(ctx, { expr: 'angry', eyeGlow: 0.4 + u * 0.6, dmg: 1, sweat: true, wind: 0.3 }, t); ctx.restore(); }, '#2a0d05');
  half(false, () => { ctx.save(); ctx.translate(540 + 51 * z - (1 - u) * 40, 1400); ctx.scale(-z, z); muskHead(ctx, { expr: 'angry', eyeGlow: 0.3 + u * 0.7, dmg: 1, sweat: true, wind: 0.3 }, t); ctx.restore(); }, '#04182a');
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(255,255,255,.9)'; ctx.lineWidth = 10; ctx.beginPath(); ctx.moveTo(-10, 1022); ctx.lineTo(W + 10, 898); ctx.stroke(); glow(ctx, 540, 960, 300, '255,255,255', 0.25); ctx.restore();
  ctx.fillStyle = rg(ctx, W / 2, H / 2, H * 0.3, H * 0.75, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,0,.6)']]); ctx.fillRect(0, 0, W, H); grade(ctx, t, true); grain(ctx, t);
}
let TSB = null;
function timeStop(ctx, tw, t) { // grey, frozen world; only the clash point keeps its colour
  const cam = camAt(tw), r = fighterR(BT(tw)), m = fighterM(BT(tw)), c = w2s(cam, mix(r.J.hF, m.J.hF, 0.5)), u = (t - TSTOP[0]) / (TSTOP[1] - TSTOP[0]);
  if (!TSB) TSB = mkCv(W, H, SS); const b = TSB.getContext('2d'); b.setTransform(1, 0, 0, 1, 0, 0); b.drawImage(ctx.canvas, 0, 0);
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'saturation'; ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = 'rgb(170,175,190)'; ctx.fillRect(0, 0, W, H); ctx.globalCompositeOperation = 'source-over';
  const rr = 190 + 30 * Math.sin(u * Math.PI); ctx.beginPath(); ctx.arc(c[0], c[1], rr, 0, TAU); ctx.clip(); ctx.drawImage(TSB, 0, 0, W, H); ctx.restore();
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(255,255,255,.55)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(c[0], c[1], rr, 0, TAU); ctx.stroke();
  for (let k = 0; k < 3; k++) { const ph = (u * 1.5 + k / 3) % 1; ctx.strokeStyle = `rgba(255,255,255,${0.25 * (1 - ph)})`; ctx.beginPath(); ctx.arc(c[0], c[1], rr + ph * 500, 0, TAU); ctx.stroke(); } ctx.restore();
}
let GR = null;
function grain(ctx, t) {
  if (!GR) { GR = []; for (let k = 0; k < 4; k++) { const c = mkCv(256, 256), g = c.getContext('2d'), im = g.createImageData(256, 256), Rn = rng(k + 11); for (let i = 0; i < im.data.length; i += 4) { const v = 128 + (Rn() + Rn() + Rn() - 1.5) * 120; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255; } g.putImageData(im, 0, 0); GR.push(c); } }
  const f = Math.max(0, Math.floor(t * 60)), g = GR[f % 4]; ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'overlay'; ctx.globalAlpha = 0.06; const ox = -hash(f) * 256, oy = -hash(f + 7) * 256;
  for (let y = oy; y < H; y += 256) for (let x = ox; x < W; x += 256) ctx.drawImage(g, x, y); ctx.restore();
}
let BL1 = null, BL2 = null;
function bloom(ctx, amt) { if (window.NOBL) return;
  if (!BL1) { BL1 = mkCv(W / 4, H / 4); BL2 = mkCv(W / 8, H / 8); }
  const a = BL1.getContext('2d'), b = BL2.getContext('2d'); a.setTransform(1, 0, 0, 1, 0, 0); a.globalCompositeOperation = 'copy'; a.filter = 'brightness(0.55) contrast(3.0) saturate(1.3)'; a.drawImage(ctx.canvas, 0, 0, BL1.width, BL1.height); a.filter = 'none';
  b.globalCompositeOperation = 'copy'; b.filter = 'blur(6px)'; b.drawImage(BL1, 0, 0, BL2.width, BL2.height); b.filter = 'none';
  a.filter = 'blur(5px)'; a.drawImage(BL2, 0, 0, BL1.width, BL1.height); a.filter = 'none'; a.globalCompositeOperation = 'source-over';
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'screen'; ctx.globalAlpha = amt; ctx.drawImage(BL1, 0, 0, W, H); ctx.globalAlpha = amt * 0.6; ctx.drawImage(BL2, 0, 0, W, H); ctx.restore();
}
const GRADE = [[0, [120, 140, 200, 0.0]], [2.3, [90, 120, 200, 0.2]], [6.2, [90, 120, 200, 0.2]], [6.5, [255, 160, 80, 0.2]], [11.8, [255, 160, 80, 0.2]], [12.2, [40, 170, 220, 0.24]], [17.8, [40, 170, 220, 0.24]], [18.2, [255, 90, 40, 0.3]], [24.6, [255, 90, 40, 0.28]], [25.0, [40, 200, 255, 0.27]], [32.4, [40, 200, 255, 0.24]], [32.8, [210, 160, 140, 0.16]], [38.3, [210, 160, 140, 0.16]], [38.7, [130, 140, 170, 0.22]], [44.45, [130, 140, 170, 0.22]]];
const DESAT = [[0, 0], [6.8, 0], [6.85, 0.35], [7.1, 0.35], [7.13, 0], [35.36, 0], [35.4, 0.35], [35.64, 0.35], [35.68, 0], [38.6, 0], [39.2, 0.45], [42.4, 0.45], [42.9, 0.1], [44.45, 0.1]];
function grade(ctx, t, nod = false) {
  const g = track(GRADE, t), d = nod ? 0 : track(DESAT, t); ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0);
  if (d > 0.01) { ctx.globalCompositeOperation = 'saturation'; ctx.globalAlpha = d; ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H); }
  if (g[3] > 0.01) { ctx.globalCompositeOperation = 'soft-light'; ctx.globalAlpha = g[3]; ctx.fillStyle = `rgb(${g[0] | 0},${g[1] | 0},${g[2] | 0})`; ctx.fillRect(0, 0, W, H); }
  ctx.restore();
}
let CA1 = null, CA2 = null;
function chromAb(ctx, px) {
  if (!CA1) { CA1 = mkCv(W, H, SS); CA2 = mkCv(W, H, SS); } const cw = CA1.width, ch = CA1.height, a = CA1.getContext('2d'), b = CA2.getContext('2d');
  for (const [c, col] of [[a, 'rgb(255,0,0)'], [b, 'rgb(0,0,255)']]) { c.globalCompositeOperation = 'copy'; c.drawImage(ctx.canvas, 0, 0); c.globalCompositeOperation = 'multiply'; c.fillStyle = col; c.fillRect(0, 0, cw, ch); }
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = 'rgb(0,255,0)'; ctx.fillRect(0, 0, W, H); ctx.globalCompositeOperation = 'lighter';
  const k = px / 540; ctx.drawImage(CA1, -W * k / 2, -H * k / 2, W * (1 + k), H * (1 + k)); ctx.drawImage(CA2, W * k / 2, H * k / 2, W * (1 - k), H * (1 - k)); ctx.restore();
}
function godRays(ctx, cam, LS, t) {
  let best = null; for (const l of LS) if (l.I > 1.1 && (!best || l.I > best.I)) best = l; if (!best) return; const sp = w2s(cam, best.p), a = clamp((best.I - 1.1) / 1.5, 0, 1) * 0.09;
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'lighter';
  for (let i = 0; i < 16; i++) { const an = hash(i + 2) * TAU + t * 0.05, L = 1600, w = 0.02 + hash(i) * 0.05; ctx.fillStyle = lg(ctx, sp[0], sp[1], sp[0] + Math.cos(an) * L, sp[1] + Math.sin(an) * L, [[0, `rgba(${best.rgb},${a})`], [1, `rgba(${best.rgb},0)`]]);
    ctx.beginPath(); ctx.moveTo(sp[0], sp[1]); ctx.lineTo(sp[0] + Math.cos(an - w) * L, sp[1] + Math.sin(an - w) * L); ctx.lineTo(sp[0] + Math.cos(an + w) * L, sp[1] + Math.sin(an + w) * L); ctx.closePath(); ctx.fill(); }
  ctx.restore();
}
function endCrack(ctx, t) { // crack across the end card leaking gold and cyan light
  const age = t - 47.25; if (age < 0) return; const g = EASE.oo(clamp(age / 0.25, 0, 1)), Rn = rng(808), P = []; let y = 1140; for (let i = 0; i <= 18; i++) { y += (Rn() - 0.5) * 34; P.push([-20 + i / 18 * (W + 40), y]); }
  const n = Math.max(2, Math.ceil(P.length * g)), Q = P.slice(0, n), pul = 0.85 + 0.15 * Math.sin(t * 6);
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (const [w, al] of [[60, 0.12], [26, 0.3], [9, 0.8], [3, 1]]) { ctx.lineWidth = w; ctx.lineJoin = 'miter'; ctx.lineCap = 'round';
    ctx.strokeStyle = lg(ctx, 0, 0, W, 0, [[0, `rgba(255,170,40,${al * pul})`], [0.45, `rgba(255,220,150,${al * pul})`], [0.55, `rgba(160,235,255,${al * pul})`], [1, `rgba(60,200,255,${al * pul})`]]); ctx.beginPath(); Q.forEach((p, k) => k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke(); }
  for (let i = 0; i < 12; i++) { const p = Q[Math.floor(hash(i) * (Q.length - 1))], up = i % 2 ? -1 : 1, c = p[0] < W / 2 ? '255,170,40' : '80,210,255', L = 260 + hash(i + 3) * 400;
    ctx.fillStyle = lg(ctx, p[0], p[1], p[0], p[1] + up * L, [[0, `rgba(${c},${0.18 * g})`], [1, `rgba(${c},0)`]]); ctx.beginPath(); ctx.moveTo(p[0] - 12, p[1]); ctx.lineTo(p[0] + 12, p[1]); ctx.lineTo(p[0] + 60 + hash(i) * 40, p[1] + up * L); ctx.lineTo(p[0] - 60 - hash(i) * 40, p[1] + up * L); ctx.closePath(); ctx.fill(); }
  if (age < 0.2) { glow(ctx, 540, 1140, 700, '255,255,255', 0.6 * (1 - age / 0.2)); }
  ctx.restore();
}
const blowAt = t => track([[0, 0], [9.9, 0], [10.05, 0.15], [19.3, 0.15], [19.42, 0.75], [23.5, 0.75], [23.6, 0.85], [38.45, 0.85], [38.55, 1]], t);
