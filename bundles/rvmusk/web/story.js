import { W, H, TAU, clamp, lerp, sstep, hash, rng, EASE, track, step, rg, lg, glow, INK, add, mix, sub, mul, norm, noise1, win } from './core.js';
import { prep, sampleK, solve, drawFighter, drawGhost, ronaldoHead, muskHead, SK, POSES } from './char.js';
import { initBG, drawCity, AX, AY } from './bg.js';
import * as F from './fx.js';

export const OUT_DUR = 52.5;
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
  if (t < 36.0) { const u = (t - 35.35) / 0.65; o.x = lerp(300, 1250, u); o.y = -900 * u + 500 * u * u; o.tilt = -2.6 * EASE.o(u); o.crack = 1; o.spin = -40; return o; }
  o.show = false; return o;
}
const TRUCK_S = 1.05;

// ======================= RONALDO =======================
const R = prep([
  k(2.3, 'stance', -215, null, 1), k(2.55, 'juggle', -215), k(2.8, ['stance', { fF: [50, 184] }], -215), k(3.05, 'juggle', -215), k(3.3, ['stance', { fF: [50, 184] }], -215), k(3.55, 'juggle', -215),
  k(3.85, 'stance', -220), k(4.4, ['stance', { hd: 6 }], -225),
  ...walk(4.9, 5.75, -225, -460, 1, 0.42, 'fkStance'), k(6.35, ['fkStance', { lean: 4, hd: -2 }], -460),
  k(6.5, 'runup', -420), k(6.7, 'runup2', -375), k(6.88, 'runup', -335), k(7.0, 'plant', -310, null, 1, 'o'), k(7.12, 'strike', -300, null, 1, 'oo'), k(7.45, 'follow', -285, null, 1, 'o'), k(7.95, 'stance', -280),
  k(8.25, 'dash', -200, null, 1, 'i'), k(8.48, 'stance2', 290, null, 1, 'o'), k(8.6, 'punch', 300, null, 1, 'oo'), k(8.72, 'stance2', 295, null, 1, 'o'), k(8.82, 'cross', 305, null, 1, 'oo'), k(8.95, 'stance', 300, null, 1, 'o'),
  k(9.05, 'kickHi', 320, null, 1, 'oo'), k(9.2, 'crouch', 330, null, 1, 'o'), k(9.45, 'tuck', 400, -850, 1, 'o'), k(9.6, 'bike', 440, -820, 1, 'c'), k(9.72, 'bike2', 450, -800, 1, 'oo'),
  k(9.95, 'tuck', 320, -620, 1, 'o'), k(10.3, 'land', 120, null, 1, 'i'), k(10.6, 'stance', 105, null, 1, 'o'), k(10.85, 'point', 100, null, 1, 'o'), k(11.6, ['point', { hd: -6 }], 100), k(12.1, 'fkStance', 92), k(13.4, ['fkStance', { hd: 8 }], 90),
  k(13.7, 'stance2', 80), k(14.3, 'stance2', 78), k(14.45, 'duck', 70, null, 1, 'oo'), k(14.62, 'upper', 62, null, 1, 'oo'), k(14.8, 'stance', 60, null, 1, 'o'), k(14.95, 'held', 60, null, 1, 'o'), k(15.3, ['held', { lean: 4 }], 64), k(15.62, ['held', { lean: -4 }], 58),
  k(15.85, 'hurtAir', -200, -320, 1, 'oo'), k(16.1, 'hurtAir', -560, -150, 1, 'l'), k(16.3, 'skid', -640, null, 1, 'i'), k(16.7, 'kneel', -660, null, 1, 'o'),
  k(18.6, ['kneel', { hd: 22 }], -660), k(19.4, ['kneel', { hd: -6, lean: 10 }], -660), k(19.9, 'rise', -660), k(20.2, 'stance', -660, null, 1), k(20.4, 'crouch', -660, null, 1, 'o'),
  k(20.6, 'jump', -660, -420, 1, 'o'), k(20.72, ['jump', { hF: [-40, -60], hB: [40, -60] }], -660, -460, -1, 'l'), k(20.84, ['jump', { hF: [40, -60] }], -660, -380, 1, 'l'), k(20.95, 'siu', -660, null, 1, 'i'), k(21.28, ['siu', { lean: -22, hd: -34 }], -660),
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
  k(4.95, 'jump', 560, -640, -1, 'o'), k(5.15, 'land', 330, null, -1, 'i'), k(5.45, 'stance', 330, null, -1, 'o'), k(5.7, 'wave', 330, null, -1), k(6.0, ['wave', { hF: [80, -140] }], 330), k(6.3, ['wave', { hF: [40, -160] }], 330), k(6.6, 'smug', 330),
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
  { boom: 14.88, K: prep([k(13.55, 'jump', 360, -1700, -1), k(13.95, 'land', 360, null, -1, 'i'), k(14.2, 'stance', 360), k(14.35, 'dash', 260, null, -1, 'i'), k(14.5, 'punch', 250, null, -1, 'oo'), k(14.62, ['punch', { lean: 10 }], 252), k(14.72, 'hurtAir', 330, -380, -1, 'oo'), k(14.88, 'hurtAir', 430, -470, -1, 'o')]) },
  { boom: 15.95, K: prep([k(13.62, 'jump', -260, -1700, 1), k(14.0, 'land', -260, null, 1, 'i'), k(14.3, 'stance', -260), k(14.55, 'dash', -180, null, 1, 'i'), k(14.85, ['twin', { hF: [120, -10], hB: [116, 10] }], -150, null, 1, 'o'), k(15.6, ['twin', { hF: [124, -14], hB: [118, 6] }], -148), k(15.95, 'hurtAir', -480, -420, 1, 'oo')]) },
  { boom: 16.02, K: prep([k(13.7, 'jump', -600, -1700, 1), k(14.08, 'land', -600, null, 1, 'i'), k(14.4, 'stance', -600), k(14.7, 'stance2', -480), k(15.0, 'block', -470, null, 1, 'o'), k(15.6, 'block', -470), k(16.02, 'hurtAir', -800, -520, 1, 'oo')]) },
];
// ======================= STATE TRACKS =======================
const RX = { expr: [[0, 'smirk'], [2.3, 'smirk'], [4.1, 'serious'], [7.0, 'shout'], [7.5, 'smirk'], [8.25, 'angry'], [9.6, 'yell'], [10.3, 'smirk'], [10.85, 'grin'], [12.0, 'smirk'], [13.6, 'shock'], [14.3, 'angry'], [14.95, 'pain'], [16.7, 'pain'], [18.7, 'angry'], [19.4, 'yell'], [20.2, 'angry'], [20.6, 'shout'], [21.3, 'angry'], [22.38, 'yell'], [23.9, 'smirk'], [26.5, 'shock'], [26.8, 'yell'], [27.1, 'pain'], [33.6, 'angry'], [35.0, 'yell'], [35.6, 'smirk'], [36.1, 'yell'], [38.45, 'pain'], [40.2, 'pant'], [42.4, 'yell']],
  glow: [[0, 0], [18.3, 0], [18.7, 1], [24.5, 0.4], [26.4, 0], [33.4, 0], [34.0, 1], [38.4, 1], [38.6, 0], [42.4, 0], [42.7, 1]],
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
    hF: [P.hF[0] + n(3, 1.7) * 3 * amp, P.hF[1] + n(4, 1.9) * 3 * amp - br * 2], hB: [P.hB[0] + n(5, 1.6) * 3 * amp, P.hB[1] + n(6, 1.5) * 3 * amp - br * 2], fF: P.fF, fB: P.fB };
  S.P = Q; S.y += (S.grounded ? br * 0.9 * (0.5 + pant) : 0); return S;
}
const fighterR = (t) => { const S = life(sampleK(R, t), t, 1, 1, pantAmt(t)); return { S, J: solve(S) }; };
const fighterM = (t) => { const S = life(muskOverride(sampleK(M, t), t), t, 2, 1, pantAmt(t)); return { S, J: solve(S) }; };
const fighterK = (K, t, seed) => { const S = life(sampleK(K, t), t, seed, 0.6); return { S, J: solve(S) }; };
const RS = t => ({ who: 'G', expr: step(RX.expr, t, 'smirk'), eyeGlow: track(RX.glow, t), dmg: track(RX.dmg, t), hand: 'fist', sweat: t > 39.5 && t < 43.5 });
const MS = t => ({ who: 'E', expr: step(MX.expr, t, 'smirk'), eyeGlow: track(MX.glow, t), xglow: track(MX.xg, t), dmg: track(MX.dmg, t), hand: step(MX.hand, t, 'fist'), sweat: t > 39.5 && t < 43.5 });

// ======================= CAMERA =======================
const C = (t, x, y, z, e = 'c') => [t, [x, y, z], e];
const CAM = [
  C(2.3, -200, -380, 1.25, 's'), C(3.7, -150, -380, 1.15), C(4.3, 560, -450, 0.8), C(5.2, 220, -400, 0.9), C(5.75, -60, -420, 0.76), C(6.35, -80, -420, 0.76),
  C(6.4, -380, -300, 1.35, 's'), C(7.08, -290, -300, 1.48), C(7.14, -20, -420, 0.88, 's'), C(7.7, 210, -400, 1.0), C(8.2, 380, -400, 1.05), C(8.9, 430, -430, 1.0),
  C(9.4, 500, -760, 0.88), C(9.75, 520, -700, 0.98), C(10.05, 460, -430, 0.8), C(10.7, 320, -400, 0.85),
  C(10.85, 120, -330, 1.45, 's'), C(11.95, 135, -330, 1.58), C(12.0, 640, -250, 1.38, 's'), C(12.9, 620, -350, 1.22), C(13.5, 330, -640, 0.78), C(14.05, 240, -420, 0.86), C(14.9, 180, -400, 0.92),
  C(15.0, 620, -330, 1.5, 's'), C(15.58, 600, -330, 1.72), C(15.62, 100, -380, 0.74, 's'), C(16.3, -300, -380, 0.8), C(16.7, -380, -380, 0.84),
  C(16.75, 600, -330, 1.36, 's'), C(17.95, 620, -330, 1.48), C(18.0, -660, -250, 1.52, 's'), C(19.3, -660, -330, 1.12), C(19.9, -630, -420, 0.82), C(20.6, -650, -420, 1.05), C(20.95, -650, -330, 1.3), C(21.1, -630, -400, 0.8),
  C(21.35, -300, -400, 0.84), C(21.7, 600, -380, 1.08), C(22.38, 630, -430, 1.08), C(22.9, 720, -900, 0.84), C(23.3, 780, -800, 0.85), C(23.6, 700, -430, 0.72), C(24.3, 580, -400, 0.84), C(24.75, 600, -400, 0.85),
  C(24.8, 870, -230, 1.3, 's'), C(26.0, 900, -340, 1.15), C(26.45, 680, -820, 0.66), C(27.05, 640, -700, 0.68), C(27.4, 320, -460, 0.74), C(27.65, 300, -440, 0.76),
  C(27.7, 860, -330, 1.35, 's'), C(28.0, 520, -1450, 0.72), C(28.45, 320, -1320, 0.7), C(28.5, -230, -520, 0.74, 's'), C(29.8, -220, -450, 0.8),
  C(30.2, 880, -330, 1.4, 's'), C(30.95, 820, -350, 1.22), C(31.0, 420, -400, 0.82, 's'), C(32.6, 180, -400, 0.88),
  C(32.7, -250, -130, 1.75, 's'), C(33.6, -250, -240, 1.42), C(34.4, -100, -380, 1.0), C(34.7, 480, -460, 0.74), C(35.35, 160, -420, 0.8), C(36.05, 420, -400, 0.76),
  C(36.1, -190, -330, 1.42, 's'), C(36.33, -190, -330, 1.5), C(36.35, 800, -330, 1.42, 's'), C(36.56, 800, -330, 1.5), C(36.6, 305, -400, 0.86, 's'), C(36.95, 305, -380, 1.1), C(38.4, 305, -380, 1.32), C(38.6, 305, -400, 0.78), C(39.2, 305, -380, 0.8),
  C(40.2, -200, -230, 1.6, 's'), C(40.95, -200, -240, 1.72), C(41.0, 810, -230, 1.6, 's'), C(41.8, 810, -240, 1.72), C(41.85, 305, -380, 0.72, 's'), C(43.4, 305, -390, 0.76), C(44.1, 305, -360, 1.35, 'i'),
];
const SHAKE = [[5.15, 10, 0.3], [7.72, 26, 0.4], [8.2, 14, 0.3], [8.82, 10, 0.2], [9.05, 12, 0.25], [9.72, 30, 0.4], [9.95, 50, 1.0], [13.95, 12, 0.3], [14.62, 14, 0.25], [15.0, 18, 0.4], [15.65, 40, 0.9], [16.3, 16, 0.3],
  [19.3, 8, 1.6], [20.95, 60, 1.0], [21.75, 8, 0.15], [21.9, 8, 0.15], [22.05, 14, 0.2], [22.2, 14, 0.2], [22.38, 24, 0.3], [23.28, 40, 0.4], [23.5, 70, 1.4],
  [27.05, 70, 1.3], [28.55, 40, 1.4], [35.35, 40, 0.6], [36.0, 30, 0.6], [36.95, 50, 0.5], [37.0, 10, 1.5], [38.45, 80, 1.4], [42.6, 6, 1.6], [44.1, 60, 0.4]];
const FLASH = [[7.72, 0.5, 0.25, '255,220,150'], [9.72, 0.5, 0.2], [9.95, 0.6, 0.35, '255,210,140'], [15.65, 0.7, 0.35, '170,240,255'], [20.95, 0.45, 0.3, '255,200,90'], [23.28, 0.6, 0.2], [23.5, 0.8, 0.4, '255,200,120'],
  [27.05, 1, 0.5, '255,220,170'], [28.55, 0.9, 0.5, '180,240,255'], [35.35, 0.6, 0.3, '255,220,150'], [36.0, 0.5, 0.4, '255,180,120'], [36.95, 0.5, 0.25], [38.45, 1, 0.6]];
const IMPACT = [7.72, 9.72, 15.65, 20.95, 23.28, 27.05, 28.55, 35.35, 36.95, 38.45];
const DECALS = [{ t: 9.95, x: 660, s: 1.2, seed: 1 }, { t: 23.5, x: 860, s: 1.8, seed: 2 }, { t: 28.55, x: -250, s: 1.6, seed: 3 }, { t: 38.45, x: 305, s: 2.0, seed: 4 }, { t: 20.95, x: -660, s: 1.1, seed: 5 }];
const GOLD = '255,170,40', CYAN = '80,220,255';
const FISS = [[9.95, 660, 1.0, 1, GOLD], [19.3, -660, 1.2, 2, GOLD, 1.1], [20.95, -660, 1.5, 3, GOLD], [23.5, 860, 1.8, 4, GOLD], [28.55, -250, 1.8, 5, CYAN], [36.95, 305, 1.3, 6, GOLD, 1.2, -1], [36.95, 305, 1.3, 7, CYAN, 1.2, 1], [38.45, 305, 2.0, 8, '255,235,200'], [42.5, -220, 0.8, 9, GOLD, 1.0], [42.6, 830, 0.8, 10, CYAN, 1.0]];
const ROCKS = [[9.95, 660, 1.0, 1, 16, 'fling', GOLD], [19.3, -660, 1.1, 2, 16, 'lift', GOLD, 700, 1.65], [20.95, -660, 1.3, 3, 18, 'fling', GOLD], [23.5, 860, 1.5, 4, 22, 'fling', GOLD], [28.55, -250, 1.2, 5, 16, 'lift', CYAN, 600, 1.3],
  [36.95, 305, 1.3, 6, 22, 'lift', '255,255,255', 900, 1.5], [38.45, 305, 1.6, 7, 24, 'fling', '255,230,200'], [42.5, 305, 1.2, 8, 20, 'lift', '255,200,160', 1400, 1.6], [35.35, 260, 1.0, 9, 10, 'fling', GOLD]];
const KEY = { R: fighterR, M: fighterM };
const HITS = [[8.6, 'R', 'hF', 0.45, '255,220,160'], [8.82, 'R', 'hB', 0.75], [9.05, 'R', 'fF', 0.8], [9.72, 'R', 'fF', 1.3, '255,190,80'], [14.62, 'R', 'hF', 0.8], [21.75, 'R', 'hF', 0.45, '255,200,90'], [21.9, 'R', 'hB', 0.45, '255,200,90'], [22.05, 'R', 'hF', 0.7, '255,180,60'], [22.2, 'R', 'kF', 0.7, '255,180,60'], [22.38, 'R', 'hF', 1.1, '255,170,40']];

let SOFT = null;
function soft(ctx, cam, fn) { if (!SOFT) { SOFT = document.createElement('canvas'); SOFT.width = W / 4; SOFT.height = H / 4; }
  const o = SOFT.getContext('2d'); o.setTransform(1, 0, 0, 1, 0, 0); o.clearRect(0, 0, SOFT.width, SOFT.height);
  o.setTransform(0.25 * cam.z, 0, 0, 0.25 * cam.z, 0.25 * (AX - cam.x * cam.z), 0.25 * (AY - cam.y * cam.z)); fn(o);
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'lighter'; ctx.drawImage(SOFT, 0, 0, W, H); ctx.restore(); }
export function init() { initBG(); }
function camAt(t) { const c = track(CAM, t); let sx = 0, sy = 0; for (const [t0, a, d] of SHAKE) { if (t < t0 || t > t0 + d) continue; const u = (t - t0) / d, amp = a * (1 - u) * (1 - u); sx += noise1(t * 40 + t0) * amp; sy += noise1(t * 43 + t0 * 3) * amp; } const z = c[2] * 1.22; return { x: c[0] + sx / z, y: c[1] + sy / z, z, q: Math.hypot(sx, sy) }; }
export function w2s(cam, p) { return [(p[0] - cam.x) * cam.z + AX, (p[1] - cam.y) * cam.z + AY]; }
function vel(fn, t) { const a = fn(t).S, b = fn(t - 1 / 60).S; return [(a.x - b.x) * 60, (a.y - b.y) * 60]; }
function trailPts(fn, t, key, n = 7) { const o = []; for (let i = 0; i < n; i++) o.push(fn(t - i / 120).J[key]); return o; }
function jitterJ(J, t, a) { const dx = noise1(t * 70) * a, dy = noise1(t * 73 + 5) * a; const o = {}; for (const key in J) { const v = J[key]; o[key] = Array.isArray(v) && v.length === 2 && typeof v[0] === 'number' && key !== 'up' && key !== 'hup' ? [v[0] + dx, v[1] + dy] : v; } return o; }
const bez = (a, c, b, u) => [lerp(lerp(a[0], c[0], u), lerp(c[0], b[0], u), u), lerp(lerp(a[1], c[1], u), lerp(c[1], b[1], u), u)];

// ======================= LOCAL FX =======================
function bigBoom(ctx, x, y, age, s = 1, rgb = '255,180,90', seed = 1, dur = 1.6) {
  if (age < 0 || age > dur) return; const u = age / dur, e = EASE.oo(clamp(age / 0.5, 0, 1));
  glow(ctx, x, y, 700 * s * (0.4 + e), rgb, (1 - u) * 1.1); glow(ctx, x, y, 260 * s * (0.5 + e * 0.5), '255,255,240', clamp(1 - age / 0.35, 0, 1));
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < (s < 1 ? 1 : 3); i++) { ctx.strokeStyle = `rgba(${i % 2 ? rgb : '255,255,255'},${(1 - u) * 0.8})`; ctx.lineWidth = 24 * s * (1 - u); ctx.beginPath(); ctx.arc(x, y, (160 + i * 110) * s * EASE.o(clamp(age / 0.8, 0, 1)) * 1.3, 0, TAU); ctx.stroke(); } ctx.restore();
  for (let i = 0; i < 22; i++) { const a = hash(i + seed * 9) * TAU, d = (80 + hash(i + 1 + seed) * 420) * s * EASE.o(clamp(age / 1.2, 0, 1)), r = (70 + hash(i + 2 + seed) * 120) * s * (0.5 + u);
    const px = x + Math.cos(a) * d, py = y + Math.sin(a) * d * 0.7 - age * 80 * s; ctx.fillStyle = rg(ctx, px, py, 0, r, [[0, `rgba(${u < 0.3 ? '255,160,80' : '70,60,70'},${0.7 * (1 - u)})`], [1, 'rgba(40,30,40,0)']]); ctx.beginPath(); ctx.arc(px, py, r, 0, TAU); ctx.fill(); }
  F.sparks(ctx, x, y, age, 60, seed * 7 + 3, '255,220,170', 1500 * s, 600, 1.2 * s);
  // debris shards
  for (let i = 0; i < 18; i++) { const a = hash(i * 3 + seed) * TAU, v = (700 + hash(i + 4 + seed) * 900) * s, px = x + Math.cos(a) * v * age, py = y + Math.sin(a) * v * age + 900 * age * age, sz = (6 + hash(i + 5) * 14) * s;
    ctx.save(); ctx.translate(px, py); ctx.rotate(age * (hash(i) * 10 - 5)); ctx.fillStyle = '#3a3d4a'; ctx.strokeStyle = INK; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(-sz, -sz * 0.4); ctx.lineTo(sz * 0.3, -sz * 0.7); ctx.lineTo(sz, sz * 0.2); ctx.lineTo(-sz * 0.4, sz * 0.6); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.restore(); }
}
function smokeCol(ctx, x, t, t0, t1, s = 1, dark = 1) {
  if (t < t0 || t > t1 + 2) return; const fade = clamp((t - t0) / 0.3, 0, 1) * clamp((t1 + 2 - t) / 2, 0, 1);
  for (let i = 0; i < 16; i++) { const ph = ((t - t0) * (0.22 + hash(i) * 0.15) + hash(i + 3)) % 1, px = x + (hash(i + 5) - 0.5) * 300 * s + ph * 90 * s * (hash(i + 7) - 0.3), py = -40 - ph * 700 * s, r = (90 + ph * 180 + hash(i + 2) * 60) * s;
    ctx.fillStyle = rg(ctx, px, py, 0, r, [[0, `rgba(${50 * dark | 0},${45 * dark | 0},${55 * dark | 0},${0.62 * fade * Math.sin(Math.min(1, ph * 1.4) * Math.PI * 0.5 + 0.0) * (1 - ph * 0.6)})`], [1, 'rgba(30,26,34,0)']]); ctx.beginPath(); ctx.arc(px, py, r, 0, TAU); ctx.fill(); }
}
function trench(ctx, x0, x1, prog, age, rgb, seed) {
  if (age < 0) return; const R = rng(seed), n = 30, heat = clamp(1 - (age - 0.3) / 2.5, 0.15, 1); const pts = []; for (let i = 0; i <= n; i++) { const u = i / n; if (u > prog) break; pts.push([lerp(x0, x1, u), 14 + R() * 12 + Math.sin(u * 20) * 4]); }
  if (pts.length < 2) return; const st = (w, c) => { ctx.strokeStyle = c; ctx.lineWidth = w; ctx.beginPath(); pts.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke(); };
  ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round'; st(22, 'rgba(5,5,10,.9)'); ctx.globalCompositeOperation = 'lighter'; st(40 * heat, `rgba(${rgb},${0.25 * heat})`); st(10, `rgba(${rgb},${0.9 * heat})`); st(3, `rgba(255,255,240,${heat})`); ctx.restore();
}
function plasma(ctx, x, y, r, t, a = 1) {
  if (r <= 0) return; ctx.save(); ctx.globalAlpha = a; ctx.globalCompositeOperation = 'lighter'; glow(ctx, x, y, r * 4.5, CYAN, 0.9);
  for (let i = 0; i < 6; i++) { const an = hash(i + Math.floor(t * 24)) * TAU, L = r * (1.6 + hash(i * 3 + Math.floor(t * 24)) * 1.8); F.bolt(ctx, x, y, x + Math.cos(an) * L, y + Math.sin(an) * L, i + Math.floor(t * 30) * 7, 2.5, '80,220,255', '230,255,255', 0.35); }
  ctx.fillStyle = rg(ctx, x, y, 0, r, [[0, '#ffffff'], [0.4, 'rgba(200,250,255,.95)'], [0.8, 'rgba(60,200,255,.7)'], [1, 'rgba(40,150,255,0)']]); ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  ctx.strokeStyle = 'rgba(220,250,255,.9)'; ctx.lineWidth = 3; for (let k2 = 0; k2 < 2; k2++) { ctx.beginPath(); ctx.ellipse(x, y, r * 1.4, r * 0.4, t * 6 + k2 * 1.6, 0, TAU); ctx.stroke(); } ctx.restore();
}
function fireFist(ctx, p, t, s = 1) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, p[0], p[1], 120 * s, GOLD, 0.9);
  for (let i = 0; i < 10; i++) { const ph = (t * 3 + hash(i)) % 1, bx = p[0] + (hash(i + 1) - 0.5) * 40 * s, by = p[1] - ph * 90 * s, r = (26 - ph * 20) * s; ctx.fillStyle = rg(ctx, bx, by, 0, r, [[0, `rgba(255,230,140,${0.7 * (1 - ph)})`], [1, 'rgba(255,90,0,0)']]); ctx.beginPath(); ctx.arc(bx, by, r, 0, TAU); ctx.fill(); } ctx.restore(); }

// ======================= BALL PATHS =======================
const JUG = [2.55, 3.05, 3.55];
let BALLREST = null;
function ballRest() { if (!BALLREST) { const f = fighterR(7.12).J.fF; BALLREST = [f[0] + 10, -24]; } return BALLREST; }
function jugBall(t) { // normal football 2.3..7.12
  const foot = tt => { const f = fighterR(tt).J.fF; return [f[0] + 4, f[1] - 30]; };
  const H = 150;
  if (t < JUG[0]) { const p = foot(JUG[0]); const u = (t - (JUG[0] - 0.5)) / 0.5; return [p[0], p[1] - 4 * H * u * (1 - u) * 0.5 - (1 - u) * 60]; }
  for (let i = 0; i < JUG.length - 1; i++) if (t < JUG[i + 1]) { const a = foot(JUG[i]), b = foot(JUG[i + 1]), u = (t - JUG[i]) / (JUG[i + 1] - JUG[i]); return [lerp(a[0], b[0], u), lerp(a[1], b[1], u) - 4 * H * u * (1 - u)]; }
  const a = foot(JUG[2]), b = ballRest(); if (t < 3.95) { const u = (t - JUG[2]) / 0.4; return [lerp(a[0], b[0], u), lerp(a[1], b[1], u) - 4 * 110 * u * (1 - u)]; }
  if (t < 4.15) { const u = (t - 3.95) / 0.2; return [b[0], b[1] - 4 * 22 * u * (1 - u)]; } return b;
}
const handMid = (J) => mix(J.hF, J.hB, 0.5);

// ======================= RENDER =======================
export function render(ctx, t) {
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  if (t < 2.3) return hook(ctx, t);
  if (t >= 44.45) return endCard(ctx, t);
  fight(ctx, t);
}
function fight(ctx, t) {
  const cam = camAt(t);
  const tints = [['255,90,30', track([[19.2, 0], [20.1, 0.75], [24.5, 0.6], [25.5, 0.1], [36.1, 0.1], [36.5, 0.45], [38.45, 0.45], [39.0, 0.35], [42.4, 0.35], [43.5, 0.6]], t)],
    ['60,200,255', track([[27.9, 0], [28.6, 0.85], [30.0, 0.6], [31.2, 0.08], [36.1, 0.08], [36.5, 0.4], [38.45, 0.4], [39.0, 0.12], [42.4, 0.12], [43.5, 0.45]], t)]];
  drawCity(ctx, cam, t, { decals: DECALS, tints, quake: cam.q * 0.9 + (t > 19.3 && t < 21 ? 6 : 0) + (t > 36.95 && t < 38.45 ? 10 : 0) + (t > 42.5 && t < 44.1 ? 8 : 0), fires: track([[23.5, 0], [24.2, 0.55], [38.45, 0.55], [39.0, 1]], t), dark: t > 39 && t < 42.4 ? 0.12 : 0 });
  ctx.save(); ctx.translate(AX, AY); ctx.scale(cam.z, cam.z); ctx.translate(-cam.x, -cam.y);
  const r = fighterR(t), m = fighterM(t);
  const shadow = (x, y, s = 1) => { const h = clamp(-(y + 186) / 700, 0, 1); ctx.fillStyle = `rgba(0,0,0,${0.45 * (1 - h)})`; ctx.beginPath(); ctx.ellipse(x, 10, 110 * s * (1 - h * 0.5), 16 * s, 0, 0, TAU); ctx.fill(); };
  // ground FX
  trench(ctx, ballRest()[0], 300, clamp((t - 7.12) / 0.6, 0, 1), t - 7.12, GOLD, 11);
  trench(ctx, 520, -1300, clamp((t - 15.62) / 0.15, 0, 1), t - 15.62, CYAN, 12);
  for (const [t0, x, s, seed, rgb, sp, dir] of FISS) if (t >= t0) F.fissures(ctx, x, t - t0, s, seed, rgb, 3.5, sp || 0.35, 9);
  // truck
  const tr = truckAt(t); if (tr.show) { ctx.fillStyle = 'rgba(0,0,0,.5)'; ctx.beginPath(); ctx.ellipse(tr.x, 8, 360, 26, 0, 0, TAU); ctx.fill(); F.cybertruck(ctx, tr.x, tr.y, TRUCK_S, -1, t, tr); if (t > 3.9 && t < 4.7) F.sparks(ctx, tr.x + 250, -20, (t - 3.9) % 0.4, 12, Math.floor(t * 2.5), '255,210,140', 600, 900, 0.8); }
  // auras
  soft(ctx, cam, (o) => {
    const ra = track([[18.6, 0], [19.2, 1.1], [21.3, 1.1], [21.6, 0.6], [24.0, 0.5], [24.6, 0], [34.0, 0], [34.4, 0.9], [36.1, 0.9], [36.4, 1.3], [38.45, 1.3], [38.6, 0], [42.45, 0], [42.8, 1.4]], t);
    const ma = track([[14.85, 0], [15.1, 0.7], [16.2, 0.7], [16.5, 0], [25.3, 0], [25.6, 0.7], [26.9, 0.3], [27.7, 0.3], [28.0, 0.8], [29.9, 0.8], [30.4, 0], [36.05, 0], [36.4, 1.3], [38.45, 1.3], [38.6, 0], [42.6, 0], [42.95, 1.4]], t);
    if (ra > 0) F.aura(o, r.J, t, ra, '255,150,30', 1.15); if (ma > 0) F.aura(o, m.J, t, ma, '70,210,255', 1.15); });
  // rocks
  for (const [t0, x, s, seed, n, mode, rgb, span, dur] of ROCKS) F.rocks(ctx, x, t - t0, s, seed, n, mode, rgb, span || 500, dur || 2.5);
  // robots
  ROB.forEach((rb, i) => { if (t < rb.K[0].t || t > rb.boom) return; const f = fighterK(rb.K, t, 5 + i); shadow(f.S.x, f.S.y); let J = f.J; if (t > 15.62 && t < rb.boom) J = jitterJ(J, t, 4);
    drawFighter(ctx, J, { who: 'O', expr: t > rb.boom - 0.25 ? 'pain' : 'serious', vel: [0, 0], hand: 'fist' }, t + i);
    if (t > rb.K[0].t && t < rb.K[1].t) { const ft = mix(J.fF, J.fB, 0.5); ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, ft[0], ft[1] + 30, 120, CYAN, 0.9); ctx.fillStyle = lg(ctx, ft[0], ft[1], ft[0], ft[1] + 300, [[0, 'rgba(160,240,255,.9)'], [1, 'rgba(60,200,255,0)']]); ctx.fillRect(ft[0] - 22, ft[1], 44, 300); ctx.restore(); } });
  // ghosts
  for (const [a, b, fn, rgb] of [[8.25, 8.48, fighterR, '255,200,120'], [21.35, 21.65, fighterR, '255,150,40'], [36.58, 36.95, fighterR, '255,150,40'], [36.58, 36.95, fighterM, '80,220,255'], [43.55, 44.1, fighterR, '255,150,40'], [43.55, 44.1, fighterM, '80,220,255'], [20.6, 20.95, fighterR, '255,200,90']])
    if (t >= a && t <= b) for (let i = 1; i <= 4; i++) drawGhost(ctx, fn(t - i * 0.03).J, rgb, 0.1 * (1 - i / 5));
  for (const [a, b, fn, key, rgb] of [[7.05, 7.25, fighterR, 'fF', '255,210,120'], [8.52, 8.66, fighterR, 'hF', '255,230,180'], [8.74, 8.88, fighterR, 'hB', '255,230,180'], [8.97, 9.12, fighterR, 'fF', '255,230,180'], [9.62, 9.8, fighterR, 'fF', '255,190,80'], [14.5, 14.68, fighterR, 'hF', '255,230,180'],
    [21.7, 21.8, fighterR, 'hF', '255,170,60'], [21.85, 21.95, fighterR, 'hB', '255,170,60'], [22.0, 22.1, fighterR, 'hF', '255,170,60'], [22.15, 22.25, fighterR, 'kF', '255,170,60'], [22.3, 22.45, fighterR, 'hF', '255,170,60'], [23.02, 23.14, fighterR, 'fF', '255,170,60'], [26.8, 26.96, fighterR, 'fF', '255,170,60'], [35.05, 35.2, fighterR, 'fF', '255,170,60']])
    if (t >= a && t <= b) F.trail(ctx, trailPts(fn, t, key), 26, rgb);
  // fighters
  shadow(r.S.x, r.S.y); if (t > 2.3) shadow(m.S.x, m.S.y);
  let rJ = r.J; if ((t > 14.95 && t < 15.62) || (t > 28.55 && t < 29.85) || (t > 36.95 && t < 38.45)) rJ = jitterJ(rJ, t, t > 28.55 && t < 29.85 ? 6 : 3);
  let mJ = m.J; if (t > 36.95 && t < 38.45) mJ = jitterJ(mJ, t + 3, 3);
  const mFirst = t > 9.5 && t < 10.0; // depth order
  if (mFirst) drawFighter(ctx, mJ, { ...MS(t), vel: vel(fighterM, t) }, t);
  drawFighter(ctx, rJ, { ...RS(t), vel: vel(fighterR, t) }, t);
  if (!mFirst) drawFighter(ctx, mJ, { ...MS(t), vel: vel(fighterM, t) }, t);
  // Musk eyes glowing in the smoke (drawn later after smoke)
  // ---------- BALLS ----------
  if (t >= 2.3 && t < 7.12) { const b = jugBall(t); F.football(ctx, b[0], b[1], 24, t, 1, t < 3.95 ? 12 : (t < 4.3 ? 6 : 0)); if (t > 6.4) { const ig = clamp((t - 6.4) / 0.6, 0, 1); glow(ctx, b[0], b[1], 90 * ig, GOLD, 0.6 * ig); } }
  if (t >= 7.12 && t < 7.74) { const u = (t - 7.12) / 0.6, tgt = handMid(fighterM(7.72).J), st0 = ballRest(); const p = bez(st0, [lerp(st0[0], tgt[0], 0.45), -620], tgt, EASE.io(u) * 0.3 + u * 0.7); const p2 = bez(st0, [lerp(st0[0], tgt[0], 0.45), -620], tgt, clamp(EASE.io(u - 0.02) * 0.3 + (u - 0.02) * 0.7, 0, 1));
    F.fireBall(ctx, p[0], p[1], lerp(26, 42, u), t, p[0] - p2[0], p[1] - p2[1]); }
  const fireShot = (t0, t1, from, to, r0, r1) => { if (t < t0 || t > t1) return; const u = (t - t0) / (t1 - t0), p = mix(from, to, EASE.i(u) * 0.4 + u * 0.6); F.fireBall(ctx, p[0], p[1], lerp(r0, r1, u), t, to[0] - from[0], to[1] - from[1]); };
  if (t > 22.9 && t < 23.08) { const f = r.J.fF; F.fireBall(ctx, f[0] + 20, f[1] - 10, 50 * EASE.o(clamp((t - 22.9) / 0.15, 0, 1)), t, -1, 1); }
  fireShot(23.08, 23.28, add(fighterR(23.08).J.fF, [20, -10]), fighterM(23.28).J.Sh, 50, 62);
  if (t > 26.55 && t < 26.9) { const f = r.J.fF; F.fireBall(ctx, f[0] + 24, f[1] - 18, 32 * EASE.o(clamp((t - 26.55) / 0.25, 0, 1)), t, 0, 1); }
  fireShot(26.9, 27.05, add(fighterR(26.9).J.fF, [24, -18]), [900, -1000], 34, 46);
  const tw = [truckAt(35.35).x - 63, -200];
  if (t > 34.5 && t < 35.12) { const f = fighterR(35.12).J.fF, g = EASE.o(clamp((t - 34.5) / 0.4, 0, 1)); F.fireBall(ctx, f[0] + 30, -56, 56 * g, t, 0, 1, g); }
  fireShot(35.12, 35.35, [fighterR(35.12).J.fF[0] + 30, -56], tw, 56, 64);
  // ---------- MUSK PLASMA + BEAM ----------
  if (t > 14.9 && t < 15.66) { const h = m.J.hB; plasma(ctx, h[0] - 30, h[1], lerp(8, 46, EASE.o(clamp((t - 14.9) / 0.6, 0, 1))), t); }
  if (t >= 15.62 && t < 16.35) { const h = m.J.hF; const w = 70 * EASE.oo(clamp((t - 15.62) / 0.08, 0, 1)) * (1 + 0.5 * clamp((t - 15.7) / 0.3, 0, 1)) * clamp((16.35 - t) / 0.2, 0, 1);
    F.beam(ctx, h[0] - 20, h[1], -1800, h[1] + 60, w, t, CYAN); plasma(ctx, h[0] - 20, h[1], w * 0.9, t); }
  // robot explosions
  ROB.forEach((rb, i) => { const age = t - rb.boom; if (age < 0 || age > 1.6) return; const p = fighterK(rb.K, rb.boom, 5 + i).S; bigBoom(ctx, p.x, p.y - 100, age, 0.6, '120,220,255', 20 + i, 1.4); });
  // ---------- HITS ----------
  HITS.forEach(([th, who, key, s, rgb], i) => { const age = t - th; if (age < 0 || age > 1.2) return; const p = KEY[who](th).J[key]; F.impact(ctx, p[0], p[1], age, s, rgb || '255,255,255', i + 1); F.sparks(ctx, p[0], p[1], age, 18, i + 3, rgb || '255,230,200', 900, 600, s); });
  { const a7 = t - 7.72; if (a7 >= 0 && a7 < 1.2) { const p = handMid(fighterM(7.72).J); F.impact(ctx, p[0], p[1], a7, 1.5, GOLD, 51); F.sparks(ctx, p[0], p[1], a7, 40, 52, '255,210,120', 1200, 700, 1.2); } }
  { const a = t - 23.28; if (a >= 0 && a < 1.6) { const p = fighterM(23.28).J.Sh; bigBoom(ctx, p[0], p[1], a, 0.9, GOLD, 61, 1.2); } }
  // ground slams
  for (const [t0, x, s, rgb] of [[9.95, 660, 1.0, '255,210,150'], [20.95, -660, 1.2, '255,190,90'], [23.5, 860, 1.4, '255,200,120'], [28.55, -250, 1.3, '150,235,255'], [38.45, 305, 1.8, '255,255,255'], [5.15, 330, 0.35, '200,200,255'], [35.85, 800, 0.3, '200,200,255']]) F.shockwave(ctx, x, 0, t - t0, s, rgb, 0.9);
  for (const [t0, x, s, seed] of [[5.15, 330, 0.8, 1], [9.95, 660, 1.6, 2], [10.3, 120, 0.6, 3], [13.95, 360, 0.6, 4], [14.0, -260, 0.6, 5], [14.08, -600, 0.6, 6], [16.3, -640, 0.8, 7], [20.95, -660, 1.1, 8], [23.5, 860, 2.2, 9], [23.85, 440, 0.7, 10], [27.6, -250, 0.8, 11], [29.85, -250, 1.6, 12], [35.85, 800, 0.6, 13], [39.0, -200, 0.9, 14], [39.0, 810, 0.9, 15], [4.6, 820, 0.9, 16], [16.1, -560, 0.6, 17]]) F.dust(ctx, x, 0, t - t0, s, seed);
  // rocket
  if (t > 26.35 && t < 27.07) { const u = (t - 26.35) / 0.7, a0 = [1950, -2200], a1 = [900, -1000], p = mix(a0, a1, EASE.i(u) * 0.3 + u * 0.7), ang = Math.atan2(a1[1] - a0[1], a1[0] - a0[0]); F.rocket(ctx, p[0], p[1], ang, 0.9, t, 1); }
  bigBoom(ctx, 900, -1000, t - 27.05, 2.0, '255,170,80', 71, 1.3);
  // orbital beam
  if (t > 28.5 && t < 29.9) { const w = 170 * EASE.oo(clamp((t - 28.5) / 0.1, 0, 1)) * clamp((29.9 - t) / 0.3, 0, 1); F.beam(ctx, -250, -4200, -250, 0, w, t, CYAN); glow(ctx, -250, 0, 600, CYAN, 0.8 * w / 170); F.sparks(ctx, -250, -20, (t - 28.5) % 0.6, 30, Math.floor((t - 28.5) / 0.6) + 80, '180,240,255', 1300, 900, 1.2); }
  // truck explosion
  bigBoom(ctx, 1250, -300, t - 36.0, 1.6, '255,160,70', 81, 1.8);
  { const a = t - 35.35; if (a >= 0 && a < 1.2) { F.impact(ctx, tw[0], tw[1], a, 1.8, GOLD, 82); F.sparks(ctx, tw[0], tw[1], a, 40, 83, '230,240,255', 1300, 700, 1.3); } }
  // clash
  if (t > 36.95 && t < 38.5) { const c = mix(r.J.hF, m.J.hF, 0.5), u = clamp((t - 36.95) / 0.3, 0, 1), pul = 1 + 0.12 * Math.sin(t * 30);
    glow(ctx, c[0] - 60, c[1], 260 * u * pul, GOLD, 0.4); glow(ctx, c[0] + 60, c[1], 260 * u * pul, CYAN, 0.4); glow(ctx, c[0], c[1], 55 * u * pul, '255,255,255', 0.9);
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < 3; i++) { const ph = ((t - 36.95) * 2.2 + i / 3) % 1; ctx.strokeStyle = `rgba(255,255,255,${(1 - ph) * 0.7})`; ctx.lineWidth = 14 * (1 - ph); ctx.beginPath(); ctx.arc(c[0], c[1], 60 + ph * 900, 0, TAU); ctx.stroke(); } ctx.restore();
    for (let i = 0; i < 4; i++) F.bolt(ctx, c[0], c[1], c[0] + (hash(i + Math.floor(t * 20)) - 0.3) * 700, c[1] + (hash(i * 5 + Math.floor(t * 20)) - 0.5) * 700, i + Math.floor(t * 30), 4, i % 2 ? '80,220,255' : '255,170,40', '255,255,255');
    F.sparks(ctx, c[0], c[1], (t - 36.95) % 0.5, 30, Math.floor((t - 36.95) * 2) + 90, '255,240,200', 1400, 300, 1.2); }
  bigBoom(ctx, 305, -340, t - 38.45, 2.4, '255,240,220', 91, 2.2);
  // fists glowing
  if ((t > 36.1 && t < 38.45) || (t > 42.5 && t < 44.3)) { fireFist(ctx, r.J.hF, t, 1.3); plasma(ctx, m.J.hF[0], m.J.hF[1], 26 + 6 * Math.sin(t * 20), t); }
  // smoke columns over craters
  smokeCol(ctx, 660, t, 9.95, 12.2, 1, 1); smokeCol(ctx, 860, t, 23.5, 25.6, 1.4, 0.9); smokeCol(ctx, 860, t, 23.6, 25.4, 1.0, 0.7); smokeCol(ctx, -250, t, 29.85, 32.8, 1.2, 1); smokeCol(ctx, 305, t, 38.45, 40.5, 1.8, 1); smokeCol(ctx, -660, t, 21.0, 22.0, 1.2, 1);
  if (t > 25.25 && t < 25.9) { const h = m.J.Hd, a = clamp((t - 25.25) / 0.2, 0, 1); for (const dx of [8, 34]) { glow(ctx, h[0] - dx, h[1] - 6, 26, CYAN, a); glow(ctx, h[0] - dx, h[1] - 6, 7, '255,255,255', a); } }
  ctx.restore();
  // ---------- SCREEN FX ----------
  if (cam.y < -1000) satellites(ctx, t, clamp((-cam.y - 1000) / 300, 0, 1), cam);
  for (const [a, b, kk, rgb] of [[8.25, 8.5, 0.7, '255,255,255'], [15.62, 16.05, 0.9, '170,240,255'], [19.4, 21.3, 0.6, '255,200,100'], [21.35, 21.65, 0.9, '255,220,150'], [23.28, 23.6, 1, '255,240,200'], [27.05, 27.5, 1, '255,255,255'], [28.55, 29.3, 0.8, '170,240,255'], [36.58, 36.95, 1, '255,255,255'], [36.95, 38.45, 0.5, '255,255,255'], [43.55, 44.1, 1, '255,255,255']])
    if (t >= a && t <= b) F.speedLines(ctx, t, 'radial', kk * (1 - (t - a) / (b - a) * 0.4), rgb);
  for (const [t0, wp, s, rgb, d] of [[9.72, [600, -920], 1, '255,200,120', 0.5], [15.62, [520, -340], 1.1, '170,240,255', 0.7], [20.95, [-660, -300], 1.3, '255,200,90', 0.7], [27.05, [900, -1000], 1.6, '255,210,150', 0.9], [28.55, [-250, -60], 1.4, '170,240,255', 1.3], [36.95, [305, -300], 0.8, '255,255,255', 0.5], [38.45, [305, -340], 2, '255,255,255', 0.8]]) {
    const age = t - t0; if (age < 0 || age > d) continue; const sp = w2s(cam, wp); F.lensFlare(ctx, sp[0], sp[1], s * cam.z, rgb, (1 - age / d)); }
  if (t > 19.3 && t < 21.3) { const sp = w2s(cam, [-660, 0]); F.heatWarp(ctx, sp[1] - 700 * cam.z, sp[1] + 60, 7, t); }
  if (t > 36.95 && t < 38.45) F.heatWarp(ctx, 500, 1500, 9, t);
  if (t > 42.5 && t < 44.1) F.heatWarp(ctx, 700, 1600, 6 * clamp((t - 42.5) / 0.6, 0, 1), t);
  if (t > 28.55 && t < 29.9) { const sp = w2s(cam, [-250, 0]); F.heatWarp(ctx, sp[1] - 900 * cam.z, sp[1] + 80, 8, t); }
  F.embers(ctx, t, 40, '255,170,60', track([[19.3, 0], [19.8, 1], [24.5, 0.6], [26, 0], [34, 0], [34.4, 0.8], [44, 1]], t), 3);
  F.embers(ctx, t, 40, '120,220,255', track([[28.5, 0], [28.9, 1], [30.5, 0], [36, 0], [36.4, 0.8], [38.5, 0.6], [42.6, 0.6], [43, 1]], t), 7);
  F.embers(ctx, t, 50, '170,160,170', track([[38.6, 0], [39.2, 0.6], [42.4, 0.6], [43, 0]], t), 11, -0.6);
  post(ctx, t);
  texts(ctx, t);
}
function satellites(ctx, t, a, cam) { F.satellites(ctx, t, a, 60, 720 + (cam.y + 1450) * 0.4, 1020, 480 + (cam.y + 1450) * 0.4, 11, clamp((t - 28.3) / 0.15, 0, 1) * clamp((28.6 - t) / 0.1, 0, 1)); }
function post(ctx, t) {
  for (const [t0, a, d, rgb] of FLASH) { if (t < t0 || t > t0 + d) continue; const u = (t - t0) / d; ctx.fillStyle = `rgba(${rgb || '255,255,255'},${a * (1 - u) * (1 - u)})`; ctx.fillRect(0, 0, W, H); }
  for (const t0 of IMPACT) if (t >= t0 && t < t0 + 0.05) F.impactFrame(ctx);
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
  ctx.save(); ctx.translate(gx, 500); ctx.rotate(-0.08); ctx.scale(2.2, 2.2); ronaldoHead(ctx, { expr: 'smirk', eyeGlow: 0.6, wind: 0.4 + Math.sin(t * 4) * 0.2 }, t); ctx.restore();
  ctx.save(); ctx.translate(nx, 1430); ctx.rotate(0.06); ctx.scale(-2.1, 2.1); muskHead(ctx, { expr: 'smirk', eyeGlow: 0.5, wind: 0.3 }, t); ctx.restore();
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
  F.slam(ctx, 'WHO WINS?', W / 2, 680, t - 44.95, 150, '#ffffff', 'rgba(255,255,255,.9)');
  if (t > 45.9) { const u = EASE.oo(clamp((t - 45.9) / 0.5, 0, 1)), b = 1 + 0.02 * Math.sin(t * 2);
    ctx.save(); ctx.globalAlpha = u; ctx.translate(lerp(-200, 270, u), 1000); ctx.scale(1.25 * b, 1.25 * b); ronaldoHead(ctx, { expr: 'angry', eyeGlow: 0.8, dmg: 1, wind: 0.3 }, t); ctx.restore(); glow(ctx, 270, 1000, 320, GOLD, 0.25 * u);
    ctx.save(); ctx.globalAlpha = u; ctx.translate(lerp(1280, 810, u), 1000); ctx.scale(-1.25 * b, 1.25 * b); muskHead(ctx, { expr: 'angry', eyeGlow: 0.25, dmg: 1, wind: 0.3 }, t); ctx.restore(); glow(ctx, 810, 1000, 320, CYAN, 0.25 * u);
    F.slam(ctx, '?', W / 2, 1000, t - 46.1, 200, '#ffd34a', 'rgba(255,200,60,1)'); }
  F.slam(ctx, 'PART 2 SOON', W / 2, 1300, t - 46.6, 110, '#ffd34a', 'rgba(255,160,40,1)');
  F.slam(ctx, 'SUBSCRIBE TO FIND OUT', W / 2, 1450, t - 47.9, 64, '#ffffff', 'rgba(80,210,255,1)');
  if (t > 52.2) { ctx.fillStyle = `rgba(0,0,0,${clamp((t - 52.2) / 0.3, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
}
export const DBG = { fighterR, fighterM, ballRest, truckAt, camAt };
