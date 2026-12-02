import { W, H, TAU, clamp, lerp, sstep, hash, rng, EASE, track, step, rg, lg, glow, INK, add, mix, sub, norm, noise1, win } from './core.js';
import { prep, sampleK, solve, drawFighter, drawGhost, gojoHead, narutoHead, SK } from './char.js';
import { initBG, drawCity, drawVoid, drawSpace, drawEarth, AX, AY } from './bg.js';
import * as F from './fx.js';

const k = (t, p, x, y = null, fc, e, arc) => { const o = { t, p, x, y }; if (fc != null) o.fc = fc; if (e) o.e = e; if (arc) o.arc = arc; return o; };
// ================= CHARACTER TRACKS =================
const G = prep([
  k(0, 'pockets', -260, null, 1), k(6.7, 'pockets', -260), k(6.95, 'lean', -262, null, 1, 'o'), k(7.15, 'punch', -248, null, 1, 'oo'), k(7.4, 'stance', -258),
  k(7.65, 'block', -260, null, 1, 'o'), k(7.95, 'kickHi', -255, null, 1, 'oo'), k(8.2, 'stance', -260), k(8.4, 'duck', -262, null, 1, 'oo'), k(8.75, 'duck', -262),
  k(9.0, 'stance', -260), k(9.3, 'pockets', -250),
  k(9.6, 'stance', -230), k(9.95, 'block', -236, null, 1, 'o'), k(10.15, ['block', { hF: [50, -40], hB: [62, -62] }], -242, null, 1, 'o'), k(10.35, ['block', { fF: [72, 110] }], -244, null, 1, 'o'),
  k(10.6, 'punch', -205, null, 1, 'oo'), k(10.8, 'hook', -195, null, 1, 'oo'), k(11.0, 'lean', -212, null, 1, 'o'), k(11.2, 'kickMid', -200, null, 1, 'oo'), k(11.42, 'stance', -210),
  k(11.55, 'crouch', -210), k(11.75, 'tuck', -150, -360, 1, 'o'), k(11.95, 'airKick', -70, -250, 1, 'io'), k(12.1, 'airKick', -46, -215, 1, 'o'), k(12.3, 'land', -70, null, 1, 'i'), k(12.5, 'pockets', -120),
  k(12.75, 'pockets', -120), k(13.8, 'pockets', -120), k(13.9, 'palm', -112, null, 1, 'oo'), k(14.4, 'pockets', -120),
  k(16.4, 'pockets', -120), k(16.65, 'palm', -118, null, 1, 'o'), k(16.95, 'palm', -118), k(17.08, 'knee', -100, null, 1, 'oo'), k(17.4, 'stance', -110), k(18.4, 'pockets', -120),
  k(21.5, 'pockets', -125), k(21.65, 'stance', -140, null, 1, 'o'), k(21.8, 'block', -150, null, 1, 'o'), k(22.0, ['block', { hF: [50, -40], hB: [62, -62] }], -152, null, 1, 'o'), k(22.15, 'block', -154, null, 1, 'o'),
  k(22.3, ['block', { hF: [50, -40], hB: [62, -62] }], -156, null, 1, 'o'), k(22.5, 'hook', -112, null, 1, 'oo'), k(22.7, 'duck', -120, null, 1, 'oo'), k(22.9, 'upper', -96, null, 1, 'oo'), k(23.1, 'stance', -100),
  k(23.24, 'stance', -100), k(23.26, 'tuck', -120, -860, 1, 's'), k(23.5, 'airKick', -30, -670, 1, 'o'), k(23.62, 'airKick', -10, -640, 1, 'o'), k(23.95, 'land', -40, null, 1, 'i'),
  k(24.15, 'crouch', -20), k(24.36, ['punch', { fF: [70, 120], fB: [-80, 150] }], 140, -280, 1, 'o'), k(24.45, ['punch', { fF: [70, 120], fB: [-80, 150] }], 120, -290, 1, 'o'), k(24.75, 'land', -80, null, 1, 'i'),
  k(25.0, 'stance', -80), k(25.25, 'stance2', -90, null, 1, 'o'), k(25.48, 'punch', 225, null, 1, 'oo'), k(25.85, 'punch', 235), k(26.2, 'stance', 220),
  k(26.5, 'pockets', 200), k(27.6, 'stance', 200), k(28.0, ['palm', { hF: [140, -30] }], 200, null, 1, 'o'), k(28.6, ['palm', { hF: [150, -30] }], 198, null, 1, 'oo'), k(29.4, 'palm', 195), k(29.9, 'pockets', 200),
  k(31.0, 'pockets', 200), k(31.25, 'wipe', 200, null, 1, 'o'), k(31.6, ['wipe', { hF: [-20, -60] }], 200, null, 1, 'o'), k(31.8, 'pockets', 200), k(32.0, 'sign', 200, null, 1, 'o'),
  k(34.8, 'sign', 200), k(35.2, 'pockets', 210, -30), k(37.6, 'pockets', 520, -40, 1, 'io'), k(38.1, 'pockets', 520, -40),
]);
const SPACE_G = prep([
  k(38.2, 'float', 0, -320, 1), k(38.9, 'float', 0, -330), k(39.3, 'twin', 0, -330, 1, 'o'), k(41.0, 'twin', 0, -330), k(41.8, ['twin', { hF: [100, 10], hB: [100, 20] }], 0, -330, 1, 'io'),
  k(42.4, ['palm', { hF: [120, 40], hB: [-10, 110] }], 0, -330, 1, 'o'), k(43.4, ['palm', { hF: [120, 40], hB: [-10, 110] }], 0, -330), k(43.6, ['palm', { hF: [80, 150], hB: [-10, 110] }], 0, -330, 1, 'oo'),
  k(45, 'float', 0, -330), k(54.9, 'float', 0, -330), k(55.25, ['jump', { hF: [40, -60], hB: [-40, -60] }], 0, -420, 1, 'o'), k(55.4, ['jump', { hF: [-40, -60], hB: [40, -60] }], 0, -440, -1, 'o'), k(55.55, 'siu', 0, -330, 1, 'i'), k(55.7, 'siu', 0, -320, 1, 'oo'), k(60, 'siu', 0, -320),
]);
const N = prep([
  k(0, 'jump', 300, -1500, -1), k(2.5, 'jump', 300, -1500, -1), k(2.9, 'land', 260, null, -1, 'i'), k(3.3, 'stance', 260), k(3.55, 'point', 260, null, -1, 'o'), k(4.5, 'point', 260), k(4.8, 'stance', 260),
  k(5.0, 'signN', 260, null, -1, 'o'), k(6.3, 'signN', 260), k(6.6, 'stance', 320), k(9.4, 'stance', 320),
  k(9.6, 'dash', 200, null, -1, 'i'), k(9.9, 'punch', -40, null, -1, 'oo'), k(10.1, 'cross', -45, null, -1, 'oo'), k(10.3, 'kickMid', -40, null, -1, 'oo'), k(10.55, 'block', -40, null, -1, 'o'),
  k(10.75, 'duck', -30, null, -1, 'oo'), k(10.95, 'upper', -42, null, -1, 'oo'), k(11.2, 'hurt', 50, null, -1, 'oo'), k(11.45, 'skid', 140, null, -1, 'o'), k(11.6, 'sweep', 70, null, -1, 'oo'),
  k(11.9, 'stance', 70), k(12.05, 'block', 74, null, -1, 'o'), k(12.3, 'skid', 260, null, -1, 'o'), k(12.45, 'stance', 300), k(12.55, 'dash', 160, null, -1, 'i'), k(12.75, 'punch', 64, null, -1, 'oo'),
  k(13.8, 'punch', 66), k(14.0, 'hurtAir', 300, -260, -1, 'oo'), k(14.25, 'hurtAir', 520, -120, -1, 'l'), k(14.4, 'skid', 600, null, -1, 'i'), k(14.6, 'stance', 600),
  k(14.75, 'orb', 600, null, -1, 'o'), k(15.3, 'orb', 600), k(15.45, 'orbRun', 470, null, -1, 'i'), k(15.85, 'orbRun', 75, null, -1, 'l'), k(16.75, 'orbRun', 70),
  k(16.95, ['orbRun', { lean: 30 }], 10, null, -1, 'i'), k(17.08, 'hurtAir', 20, -120, -1, 'oo'), k(17.5, 'hurtAir', 330, -420, -1, 'o'), k(17.95, 'skid', 560, null, -1, 'i'), k(18.3, 'crouch', 560),
  k(18.9, 'power', 560), k(19.05, 'roar', 560, null, -1, 'o'), k(21.3, 'roar', 560), k(21.5, 'stance2', 560),
  k(21.6, 'dash', 320, null, -1, 'i'), k(21.8, 'punch', 22, null, -1, 'oo'), k(22.0, 'cross', 22, null, -1, 'oo'), k(22.15, 'punch', 22, null, -1, 'oo'), k(22.3, 'cross', 22, null, -1, 'oo'),
  k(22.5, 'block', 32, null, -1, 'o'), k(22.7, 'kickHi', 30, null, -1, 'oo'), k(22.9, 'hurtAir', 70, -280, -1, 'oo'), k(23.25, 'hurtAir', 160, -560, -1, 'o'), k(23.6, 'hurtAir', 200, -470, -1, 'l'),
  k(23.85, 'land', 210, null, -1, 'i'), k(24.05, 'crouch', 210), k(24.36, ['punch', { fF: [70, 120], fB: [-80, 150] }], 250, -280, -1, 'o'), k(24.45, ['punch', { fF: [70, 120], fB: [-80, 150] }], 270, -290, -1, 'o'),
  k(24.75, 'land', 410, null, -1, 'i'), k(25.0, 'stance2', 400), k(25.45, 'stance2', 400), k(25.52, 'hurt', 395, null, -1, 'oo'), k(25.6, 'hurtAir', 520, -180, -1, 'oo'), k(26.0, 'skid', 760, null, -1, 'i'),
  k(26.3, 'crouch', 760), k(26.6, 'orbUp', 760, null, -1, 'o'), k(27.95, 'orbUp', 760), k(28.1, 'throw', 760, null, -1, 'oo'), k(28.7, 'throw', 760), k(28.95, 'hurt', 800, null, -1, 'oo'), k(29.5, 'crouch', 820, null, -1, 'o'),
  k(31.0, 'crouch', 820), k(31.6, 'stance2', 800), k(33.4, 'stance2', 800), k(33.8, 'frozen', 780, null, -1, 'o'), k(38.1, 'frozen', 780),
]);
function shiftX(K, a, b, dx) { for (const q of K) if (q.t >= a && q.t <= b) q.x += dx; }
shiftX(N, 9.85, 11.1, 110); shiftX(N, 12.7, 13.85, 90); shiftX(N, 15.8, 16.96, 70); shiftX(N, 21.75, 22.75, 110); shiftX(N, 11.55, 11.65, 40); shiftX(N, 9.55, 12.7, 45);
const SPACE_N = prep([k(38.2, ['frozen', { lean: -10 }], 40, 250, -1), k(43.0, ['frozen', { lean: -20, hd: -24 }], 30, 280), k(60, 'frozen', 30, 280)]);
const CL = [
  { ap: 5.95, poof: 7.25, K: prep([k(0, 'stance', 120, null, -1), k(6.6, 'stance', 120), k(6.8, 'dash', 0, null, -1, 'i'), k(6.97, 'punch', -60, null, -1, 'oo'), k(7.15, 'hurt', -40, null, -1, 'oo')]) },
  { ap: 5.95, poof: 8.05, K: prep([k(0, 'stance', 430, null, -1), k(7.3, 'crouch', 430), k(7.5, 'jump', 230, -480, -1, 'o'), k(7.72, 'airKick', -20, -330, -1, 'io'), k(7.95, 'hurtAir', -40, -380, -1, 'oo')]) },
  { ap: 5.95, poof: 8.6, K: prep([k(0, 'stance', 560, null, -1), k(8.05, 'stance', 560), k(8.2, 'dash', 200, null, -1, 'i'), k(8.45, 'punch', -110, null, -1, 'oo'), k(8.6, 'hurt', -100, null, -1, 'o')]) },
  { ap: 5.95, poof: 8.6, K: prep([k(0, 'stance', 700, null, -1), k(7.85, 'crouch', 700), k(8.2, 'tuck', -560, -200, 1, 'io', 300), k(8.3, 'land', -560, null, 1, 'i'), k(8.45, 'punch', -410, null, 1, 'oo'), k(8.6, 'hurt', -420, null, 1, 'o')]) },
];
// expression / state tracks
const GX = { expr: [[0, 'smirk'], [12.75, 'grin'], [14.0, 'smirk'], [20.0, 'serious'], [23.0, 'smirk'], [25.2, 'shout'], [25.9, 'smirk'], [28.0, 'serious'], [29.6, 'smirk'], [31.8, 'grin'], [33.0, 'smirk'], [38.2, 'smirk'], [41.8, 'shout'], [43.0, 'serious'], [45, 'smirk'], [55.4, 'shout']],
  blind: [[0, 'full'], [31.5, 'off']], glow: [[0, 0], [12.7, 0.3], [14.2, 0], [16.5, 0.6], [17.5, 0], [25.0, 0.8], [26.0, 0], [27.8, 0.7], [29.6, 0], [31.5, 1]],
  hand: [[0, 'fist'], [13.85, 'palm'], [14.4, 'fist'], [16.6, 'palm'], [17.0, 'fist'], [28.0, 'palm'], [29.9, 'fist'], [32.0, 'sign'], [35.2, 'fist'], [42.4, 'palm'], [45, 'fist']] };
const NX = { expr: [[0, 'yell'], [2.9, 'angry'], [3.5, 'grin'], [4.7, 'angry'], [5.0, 'yell'], [6.2, 'angry'], [8.6, 'shock'], [9.2, 'angry'], [9.6, 'yell'], [11.2, 'pain'], [11.5, 'angry'], [12.75, 'yell'], [13.1, 'shock'], [13.9, 'pain'], [14.6, 'angry'], [15.25, 'yell'], [16.1, 'angry'], [16.8, 'shock'], [17.08, 'pain'], [18.6, 'angry'], [19.05, 'yell'], [21.4, 'angry'], [21.8, 'yell'], [22.9, 'pain'], [24.1, 'yell'], [24.6, 'angry'], [25.5, 'pain'], [26.4, 'angry'], [27.0, 'yell'], [28.9, 'pain'], [31.6, 'angry'], [33.8, 'shock']],
  kurama: [[0, 0], [19.6, 1]], hand: [[0, 'fist'], [14.75, 'palm'], [17.0, 'fist'], [26.6, 'palm'], [28.7, 'fist']] };

// ================= CAMERA =================
const C = (t, x, y, z, e = 'io') => [t, [x, y, z], e];
const CAM = [
  C(0, 0, -400, 0.8), C(2.4, 0, -500, 0.72, 's'), C(2.95, 120, -420, 0.8, 'o'), C(3.45, 200, -380, 1.15, 'io'), C(4.9, 160, -380, 1.05, 'l'),
  C(4.95, 240, -330, 1.45, 's'), C(5.85, 250, -330, 1.6, 'l'), C(5.9, 180, -430, 0.78, 's'), C(6.55, 160, -430, 0.8, 'l'),
  C(6.6, -120, -380, 1.05, 's'), C(7.2, -170, -360, 1.25, 'io'), C(7.3, -120, -430, 0.95, 's'), C(8.05, -160, -400, 1.05, 'io'), C(8.1, -250, -360, 0.9, 's'), C(8.7, -260, -340, 1.0, 'l'), C(9.5, -200, -360, 0.95, 'io'),
  C(9.9, -130, -350, 1.25, 'o'), C(11.2, -120, -350, 1.3, 'l'), C(11.6, -100, -420, 1.0, 'io'), C(12.2, -40, -360, 1.15, 'o'), C(12.7, -40, -360, 1.0, 'io'),
  C(12.78, -60, -420, 1.9, 's'), C(13.8, -50, -420, 2.2, 'l'), C(13.85, 150, -360, 0.9, 's'), C(14.6, 380, -360, 1.1, 'io'),
  C(14.75, 560, -380, 1.5, 's'), C(15.35, 560, -380, 1.75, 'l'), C(15.45, 300, -380, 1.0, 's'), C(15.85, -20, -380, 1.35, 'o'), C(16.6, -20, -380, 1.55, 'l'), C(16.65, -60, -380, 1.1, 's'), C(17.1, 0, -380, 0.95, 'o'), C(17.9, 300, -380, 0.9, 'io'), C(18.8, 480, -360, 1.15, 'io'),
  C(19.0, 560, -380, 1.6, 's'), C(19.6, 560, -400, 1.0, 'o'), C(21.4, 540, -400, 1.1, 'l'),
  C(21.55, 100, -400, 0.85, 's'), C(21.85, -60, -360, 1.2, 'o'), C(22.9, -40, -380, 1.25, 'l'), C(23.25, 60, -620, 0.85, 'o'), C(23.7, 160, -400, 0.95, 'io'), C(24.0, 150, -380, 0.9, 'io'), C(24.4, 190, -420, 1.15, 'o'), C(24.9, 160, -380, 0.9, 'io'),
  C(25.1, -60, -380, 1.5, 's'), C(25.42, -40, -380, 1.6, 'l'), C(25.5, 250, -360, 1.05, 's'), C(26.1, 450, -380, 0.8, 'o'),
  C(26.35, 740, -420, 1.25, 's'), C(27.9, 740, -460, 1.1, 'l'), C(28.0, 450, -420, 0.62, 's'), C(29.5, 470, -420, 0.6, 'l'), C(30.4, 480, -400, 0.66, 'io'),
  C(31.0, 200, -480, 1.9, 's'), C(31.9, 200, -480, 2.2, 'l'), C(32.0, 230, -420, 1.25, 's'), C(33.2, 300, -420, 0.95, 'io'), C(35.0, 500, -400, 0.85, 'io'), C(38.1, 650, -420, 1.15, 'io'),
  C(38.2, 0, 0, 0.5, 's'), C(39.2, 0, -100, 0.6, 'io'), C(41.6, 0, -220, 1.0, 'io'), C(43.4, 0, -100, 0.62, 'io'), C(43.75, 30, 120, 0.95, 'io'), C(44.25, 30, 180, 1.0, 'l'), C(44.7, 0, 400, 0.45, 'o'), C(46.0, 0, 1700, 0.2, 'io'), C(50.8, 0, 1700, 0.18, 'l'),
  C(51.0, 0, -420, 1.15, 's'), C(60, 0, -400, 1.35, 'l'),
];
const SHAKE = [[2.9, 22, 0.4], [7.15, 6, 0.15], [7.95, 8, 0.2], [8.55, 8, 0.2], [9.95, 6, 0.12], [10.15, 6, 0.12], [11.2, 10, 0.2], [12.1, 14, 0.25], [12.75, 4, 1.0], [13.9, 18, 0.3], [14.35, 8, 0.2],
  [15.85, 6, 1.0], [17.08, 26, 0.35], [17.95, 18, 0.3], [19.6, 30, 1.6], [21.8, 14, 0.2], [22.0, 8, 0.12], [22.15, 8, 0.12], [22.3, 8, 0.12], [22.9, 18, 0.25], [23.6, 22, 0.3], [23.85, 26, 0.4],
  [24.4, 34, 0.45], [25.5, 40, 0.6], [26.0, 20, 0.3], [27.0, 4, 1.1], [28.8, 60, 1.4], [33.2, 14, 0.8], [43.6, 20, 0.6], [44.3, 30, 1.6], [46.0, 60, 2.5]];
const FLASH = [[2.9, 0.4, 0.2], [12.1, 0.3, 0.15], [13.9, 0.5, 0.2], [17.08, 0.6, 0.25], [19.6, 0.8, 0.35, '255,200,90'], [24.4, 0.9, 0.3], [25.5, 1, 0.35, '255,40,40'], [28.8, 1, 0.6], [33.2, 0.35, 0.4, '180,230,255'], [38.2, 1, 0.4, '200,230,255'], [44.3, 0.7, 0.5, '220,160,255'], [46.0, 0.85, 0.5, '255,240,220']];
const DECALS = [{ t: 2.9, x: 260, s: 1, seed: 1 }, { t: 17.95, x: 560, s: 0.9, seed: 2 }, { t: 19.6, x: 560, s: 1.6, seed: 3 }, { t: 23.85, x: 210, s: 1.3, seed: 4 }, { t: 26.0, x: 760, s: 1.0, seed: 5 }, { t: 28.8, x: 470, s: 2.2, seed: 6 }];
// hits: [t, who-hand-key, x, y, scale, rgb]
const HITS = [[7.15, -110, -330, 0.8], [7.72, -230, -420, 0.8], [7.95, -110, -440, 0.9], [8.5, -260, -420, 0.9], [9.95, -135, -400, 0.7, '255,200,120'], [10.15, -135, -390, 0.7, '255,200,120'], [10.35, -115, -260, 0.7],
  [10.6, -25, -380, 0.7], [11.2, -5, -300, 1.0], [12.1, 0, -360, 1.1], [17.08, -20, -300, 1.2], [21.8, -95, -400, 1.0, '255,190,80'], [22.0, -95, -390, 0.8, '255,190,80'], [22.15, -95, -400, 0.8, '255,190,80'], [22.3, -95, -390, 0.8, '255,190,80'],
  [22.5, 25, -420, 0.8], [22.9, 35, -470, 1.2], [23.6, 170, -650, 1.3], [24.4, 195, -500, 2.0, '255,230,160']];

let ready = false; let SOFT = null;
function soft(ctx, cam, fn) { // draw fn in world coords onto quarter-res buffer, composite additively (cheap blur)
  if (!SOFT) { SOFT = document.createElement('canvas'); SOFT.width = W / 4; SOFT.height = H / 4; }
  const o = SOFT.getContext('2d'); o.setTransform(1, 0, 0, 1, 0, 0); o.clearRect(0, 0, SOFT.width, SOFT.height);
  o.setTransform(0.25 * cam.z, 0, 0, 0.25 * cam.z, 0.25 * (AX - cam.x * cam.z), 0.25 * (AY - cam.y * cam.z)); fn(o);
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'lighter'; ctx.imageSmoothingQuality = 'high'; ctx.drawImage(SOFT, 0, 0, W, H); ctx.restore(); }
export function init() { initBG(); ready = true; }

function camAt(t) {
  const c = track(CAM, t); let sx = 0, sy = 0;
  for (const [t0, a, d] of SHAKE) { if (t < t0 || t > t0 + d) continue; const u = (t - t0) / d, amp = a * (1 - u) * (1 - u); sx += noise1(t * 40 + t0) * amp; sy += noise1(t * 43 + t0 * 3) * amp; }
  return { x: c[0] + sx / c[2], y: c[1] + sy / c[2], z: c[2] };
}
const NSTATE = (t) => ({ who: 'N', expr: step(NX.expr, t, 'angry'), kurama: step(NX.kurama, t), hand: step(NX.hand, t, 'fist') });
const GSTATE = (t) => ({ who: 'G', expr: step(GX.expr, t, 'smirk'), blind: step(GX.blind, t, 'full'), eyeGlow: track(GX.glow, t), hand: step(GX.hand, t, 'fist') });
function jitter(t, K, a0, a1, amp) { if (t < a0 || t > a1) return 0; return noise1(t * 60) * amp; }
function fighterAt(K, t, sc = 1) { const S = sampleK(K, t); return { S, J: solve(S, sc) }; }
function vel(K, t) { const a = sampleK(K, t), b = sampleK(K, t - 1 / 60); return [(a.x - b.x) * 60, (a.y - b.y) * 60]; }
function handTrail(K, t, key, n = 6) { const out = []; for (let i = 0; i < n; i++) { const tt = t - i / 120; out.push(solve(sampleK(K, tt))[key]); } return out; }

// ================= RENDER =================
export const SEGS = [[0,2.4],[2.4,6.6],[6.6,13.25],[13.6,16.0],[16.5,18.0],[19.0,26.2],[26.5,31.5],[31.9,35.8],[42.0,47.0],[52.0,59.2]];
export const OUT_DUR = SEGS.reduce((a, s) => a + s[1] - s[0], 0);
export function mapT(to) { let acc = 0; for (const [a, b] of SEGS) { if (to < acc + b - a) return a + (to - acc); acc += b - a; } return SEGS[SEGS.length - 1][1]; }
export function render(ctx, to) { renderStory(ctx, mapT(to)); if (to > OUT_DUR - 0.35) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.fillStyle = `rgba(0,0,0,${clamp((to - (OUT_DUR - 0.35)) / 0.3, 0, 1)})`; ctx.fillRect(0, 0, W, H); } }
function renderStory(ctx, t) {
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  if (t < 2.4) return hook(ctx, t);
  if (t >= 38.2) return space(ctx, t);
  const cam = camAt(t);
  // ---- background
  const inVoid = t >= 33.2 && t < 38.2;
  drawCity(ctx, cam, t, { decals: DECALS, dark: t > 19.0 && t < 21.6 ? 0.25 * Math.sin(clamp((t - 19) / 2.6, 0, 1) * Math.PI) : 0 });
  if (inVoid) { const u = clamp((t - 33.2) / 0.6, 0, 1); const gs = w2s(cam, [200, -300]); ctx.save(); ctx.beginPath(); ctx.arc(gs[0], gs[1], EASE.i(u) * 2400 + 1, 0, TAU); ctx.clip(); drawVoid(ctx, t, 1, W / 2, 700); ctx.restore();
    if (u < 1) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(200,240,255,.9)'; ctx.lineWidth = 18; ctx.beginPath(); ctx.arc(gs[0], gs[1], EASE.i(u) * 2400, 0, TAU); ctx.stroke(); ctx.restore(); } }
  // ---- world layer
  ctx.save(); ctx.translate(AX, AY); ctx.scale(cam.z, cam.z); ctx.translate(-cam.x, -cam.y);
  // shadows
  const shadow = (x, y) => { const h = clamp(-y / 600, 0, 1); ctx.fillStyle = `rgba(0,0,0,${0.45 * (1 - h)})`; ctx.beginPath(); ctx.ellipse(x, 8, 110 * (1 - h * 0.5), 16, 0, 0, TAU); ctx.fill(); };
  const g = fighterAt(G, t), n = fighterAt(N, t);
  if (!inVoid) { shadow(g.S.x, g.S.y + groundY(g.S)); if (t >= 2.5) shadow(n.S.x, n.S.y + groundY(n.S)); }
  // back FX
  if (t > 12.7) soft(ctx, cam, (o) => {
    if (t > 19.2) F.aura(o, n.J, t, clamp((t - 19.2) / 0.6, 0, 1) * (t > 33.8 ? 0.3 : 1), '255,170,40', 1.1);
    if (t > 12.7 && t < 14.0) F.aura(o, g.J, t, 0.35, '255,90,70');
    if (t > 27.6 && t < 29.6) F.aura(o, g.J, t, 0.5, '255,70,60');
    if (t > 31.4 && t < 38.2) F.aura(o, g.J, t, 0.45, '255,90,70'); });
  // clones
  CL.forEach((c, i) => { if (t < c.ap || t > c.poof + 0.02) return; const s = fighterAt(c.K, t); shadow(s.S.x, s.S.y + groundY(s.S)); drawFighter(ctx, s.J, { ...NSTATE(t), expr: t > c.poof - 0.15 ? 'pain' : (i % 2 ? 'yell' : 'angry'), vel: vel(c.K, t), hand: 'fist' }, t + i); });
  // trails
  const tw = [[6.9, 7.2, CL[0].K, 'hF'], [7.05, 7.2, G, 'hF'], [7.85, 8.0, G, 'fF'], [9.8, 10.4, N, 'hF'], [9.95, 10.2, N, 'hB'], [10.5, 10.9, G, 'hF'], [10.9, 11.0, N, 'hF'], [11.1, 11.25, G, 'fF'], [11.5, 11.65, N, 'fF'], [11.95, 12.12, G, 'fF'],
    [12.6, 12.78, N, 'hF'], [21.7, 22.35, N, 'hF'], [21.9, 22.35, N, 'hB'], [22.4, 22.55, G, 'hF'], [22.6, 22.75, N, 'fF'], [22.8, 22.95, G, 'hF'], [23.45, 23.65, G, 'fF'], [24.25, 24.45, G, 'hF'], [24.25, 24.45, N, 'hF'], [25.3, 25.52, G, 'hF'], [16.95, 17.1, G, 'kF']];
  for (const [a, b, K, key] of tw) if (t >= a && t <= b) F.trail(ctx, handTrail(K, t, key, 7), 26, K === G ? '160,220,255' : '255,200,120');
  // ghost afterimages for dashes
  for (const [a, b, K, rgb] of [[9.6, 9.9, N, '255,170,60'], [15.45, 15.85, N, '120,190,255'], [21.55, 21.8, N, '255,180,60'], [25.3, 25.5, G, '255,40,40'], [23.24, 23.3, G, '140,210,255']]) if (t >= a && t <= b) for (let i = 1; i <= 4; i++) drawGhost(ctx, solve(sampleK(K, t - i * 0.03)), rgb, 0.09 * (1 - i / 5));
  // fighters
  const gst = { ...GSTATE(t), vel: vel(G, t) };
  if (!(t > 23.24 && t < 23.27)) drawFighter(ctx, g.J, gst, t);
  if (t >= 2.5) { const nj = t > 12.75 && t < 13.8 ? jitterJ(n.J, t, 3) : (t > 15.85 && t < 16.95 ? jitterJ(n.J, t, 4) : (t > 33.8 && t < 38.2 ? jitterJ(n.J, t, 1.5) : n.J)); drawFighter(ctx, nj, { ...NSTATE(t), vel: vel(N, t) }, t); }
  // ---------- world FX ----------
  // landing dust
  F.dust(ctx, 260, 0, t - 2.9, 1.3, 3); F.dust(ctx, 560, 0, t - 17.95, 1, 5); F.dust(ctx, 600, 0, t - 14.35, 0.7, 6); F.dust(ctx, 210, 0, t - 23.85, 1.4, 7); F.dust(ctx, 760, 0, t - 26.0, 1, 8); F.dust(ctx, -40, 0, t - 23.95, 0.6, 9);
  F.dust(ctx, 140, 0, t - 11.45, 0.5, 10); F.dust(ctx, 260, 0, t - 12.3, 0.6, 11); F.dust(ctx, -70, 0, t - 12.3, 0.5, 12); F.dust(ctx, -80, 0, t - 24.75, 0.6, 13); F.dust(ctx, 410, 0, t - 24.75, 0.6, 14); F.dust(ctx, -560, 0, t - 8.3, 0.4, 15);
  // clone poofs
  CL.forEach((c, i) => { const s = sampleK(c.K, c.poof); F.smoke(ctx, s.x, s.y - 160, t - c.poof, 1.3, i + 2); F.smoke(ctx, sampleK(c.K, c.ap).x, -200, t - (c.ap - 0.05), 1.4, i + 9); });
  // hits
  HITS.forEach(([th, x, y, s, rgb], i) => { F.impact(ctx, x, y, t - th, s, rgb || '255,255,255', i + 1); F.sparks(ctx, x, y, t - th, 18, i + 3, rgb || '255,230,200', 900, 600, s); });
  // infinity stop
  if (t > 12.75 && t < 13.9) F.ripple(ctx, n.J.hF[0] - 22, n.J.hF[1], t - 12.75, 1.2);
  // rasengan
  if (t > 14.75 && t < 16.95) { const r = 34 * EASE.o(clamp((t - 14.75) / 0.6, 0, 1)) * (t > 16.7 ? clamp((16.95 - t) / 0.25, 0, 1) : 1); const hp = n.J.hF; glow(ctx, hp[0] - 34, hp[1] - 4, r * 3.2, '255,210,90', 0.9); F.football(ctx, hp[0] - 34, hp[1] - 4, r * 1.15, t, 1, 14); if (t > 15.85) { F.ripple(ctx, hp[0] - 70, hp[1], t - 15.85, 1.6); F.sparks(ctx, hp[0] - 60, hp[1], (t - 15.85) % 0.5, 14, Math.floor((t - 15.85) * 2), '170,220,255', 700, 400); } }
  // blue
  if (t > 16.6 && t < 17.15) { const hp = g.J.hF; F.blueOrb(ctx, hp[0] + 40, hp[1], 26 + 16 * Math.sin((t - 16.6) * 12), t, clamp((17.15 - t) / 0.1, 0, 1)); }
  // kurama burst
  if (t > 19.55 && t < 21.0) { const u = (t - 19.55) / 1.45; ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = `rgba(255,190,80,${1 - u})`; ctx.lineWidth = 30 * (1 - u); ctx.beginPath(); ctx.ellipse(560, -10, 100 + u * 1300, 30 + u * 260, 0, 0, TAU); ctx.stroke(); ctx.restore(); F.sparks(ctx, 560, -200, t - 19.6, 60, 44, '255,200,90', 1200, 300, 1.3); }
  if (t > 19.6) F.dust(ctx, 560, 0, t - 19.6, 2.0, 21);
  // black flash
  if (t > 25.2 && t < 25.5) { const hp = g.J.hF; for (let i = 0; i < 3; i++) F.bolt(ctx, hp[0], hp[1], hp[0] + (hash(i + Math.floor(t * 30)) - 0.5) * 120, hp[1] + (hash(i * 3 + Math.floor(t * 30)) - 0.5) * 120, i + Math.floor(t * 60), 4, '20,0,0', '255,40,40'); }
  F.blackFlash(ctx, 380, -400, t - 25.5, 1.4);
  // rasenshuriken
  let rsX = null, rsY = null; if (t > 26.6 && t < 28.82) { const hp = n.J.hF; let x = hp[0], y = hp[1] - 150; const s = 0.95 * EASE.o(clamp((t - 26.6) / 1.0, 0, 1));
    if (t > 28.05) { const u = EASE.ii(clamp((t - 28.05) / 0.75, 0, 1)); x = lerp(760 - 90, 470, u); y = lerp(-500, -400, u); } rsX = x; rsY = y; glow(ctx, x, y, 260 * s, '255,200,70', 0.9); ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < 3; i++) { ctx.strokeStyle = `rgba(255,${190 + i * 20},80,.85)`; ctx.lineWidth = 7 - i * 1.5; ctx.beginPath(); ctx.ellipse(x, y, 150 * s, 46 * s, t * (3 + i) + i * 1.05, 0, TAU); ctx.stroke(); } ctx.restore(); F.sparks(ctx, x, y, (t * 2) % 0.5, 10, Math.floor(t * 4), '255,220,120', 500, 200, 0.8 * s); F.football(ctx, x, y, 78 * s, t, 1, 22); }
  // red
  if (t > 27.6 && t < 28.82) { const hp = g.J.hF; let x = hp[0] + 40, y = hp[1]; if (t > 28.55) { const u = EASE.i(clamp((t - 28.55) / 0.27, 0, 1)); x = lerp(x, 470, u); y = lerp(y, -400, u); } F.redOrb(ctx, x, y, 22 + 10 * Math.sin(t * 20), t); F.football(ctx, x, y, 20, t, 1, 18); }
  // collision explosion
  if (t > 28.8 && t < 31.0) { const u = (t - 28.8) / 2.2; glow(ctx, 470, -400, 900 * EASE.o(u) + 100, '255,200,170', (1 - u) * 1.2); F.purple; ctx.save(); ctx.globalCompositeOperation = 'lighter';
    for (let i = 0; i < 4; i++) { ctx.strokeStyle = `rgba(${i % 2 ? '255,120,100' : '160,220,255'},${(1 - u)})`; ctx.lineWidth = 20 * (1 - u); ctx.beginPath(); ctx.arc(470, -400, (200 + i * 160) * EASE.o(u) * 2.2, 0, TAU); ctx.stroke(); } ctx.restore();
    F.sparks(ctx, 470, -400, t - 28.8, 90, 71, '255,220,200', 1600, 500, 1.5);
    for (let i = 0; i < 26; i++) { const a = hash(i) * TAU, d = (200 + hash(i + 1) * 900) * EASE.o(u), r = (90 + hash(i + 2) * 160) * (0.5 + u); ctx.fillStyle = rg(ctx, 470 + Math.cos(a) * d, -400 + Math.sin(a) * d * 0.6, 0, r, [[0, `rgba(80,70,90,${0.75 * (1 - u)})`], [1, 'rgba(40,30,50,0)']]); ctx.beginPath(); ctx.arc(470 + Math.cos(a) * d, -400 + Math.sin(a) * d * 0.6, r, 0, TAU); ctx.fill(); } }
  // domain: info streams into naruto
  if (t > 34.0 && t < 38.2) { const h = n.J.Hd; ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < 70; i++) { const a = hash(i + 3) * TAU, d0 = 300 + hash(i + 8) * 1000, ph = (t * (0.6 + hash(i) * 0.8) + hash(i + 1)) % 1, d = d0 * (1 - ph), d2 = Math.max(0, d - 80 - hash(i + 2) * 160);
      ctx.strokeStyle = `rgba(${i % 3 ? '170,230,255' : '255,255,255'},${0.75 * Math.sin(ph * Math.PI)})`; ctx.lineWidth = 1 + hash(i + 5) * 3; ctx.beginPath(); ctx.moveTo(h[0] + Math.cos(a) * d, h[1] + Math.sin(a) * d); ctx.lineTo(h[0] + Math.cos(a) * d2, h[1] + Math.sin(a) * d2); ctx.stroke(); }
    glow(ctx, h[0], h[1], 160, '170,230,255', 0.4); ctx.restore(); }
  ctx.restore();
  // ---------- screen FX ----------
  for (const [a, b, mode, kk, rgb] of [[9.6, 9.95, 'radial', 0.8, '255,255,255'], [12.75, 13.8, 'radial', 0.5, '160,220,255'], [15.45, 15.85, 'radial', 0.8, '170,220,255'], [19.6, 21.0, 'radial', 0.9, '255,200,100'], [21.55, 22.4, 'radial', 0.7, '255,220,150'], [25.48, 26.0, 'radial', 1, '255,80,80'], [28.8, 29.5, 'radial', 1, '255,255,255'], [33.2, 34.5, 'radial', 0.9, '170,230,255']])
    if (t >= a && t <= b) F.speedLines(ctx, t, mode, kk * (1 - (t - a) / (b - a) * 0.5), rgb);
  post(ctx, t);
  texts(ctx, t);
}
function groundY(S) { return 0; }
function jitterJ(J, t, a) { const dx = noise1(t * 70) * a, dy = noise1(t * 73 + 5) * a; const o = {}; for (const key in J) { const v = J[key]; o[key] = Array.isArray(v) && v.length === 2 && typeof v[0] === 'number' && key !== 'up' && key !== 'hup' ? [v[0] + dx, v[1] + dy] : v; } return o; }
export function w2s(cam, p) { return [(p[0] - cam.x) * cam.z + AX, (p[1] - cam.y) * cam.z + AY]; }

function post(ctx, t) {
  // flashes
  for (const [t0, a, d, rgb] of FLASH) { if (t < t0 || t > t0 + d) continue; const u = (t - t0) / d; ctx.fillStyle = `rgba(${rgb || '255,255,255'},${a * (1 - u) * (1 - u)})`; ctx.fillRect(0, 0, W, H); }
  // black flash invert frames
  if (t > 25.5 && t < 25.58) { ctx.save(); ctx.globalCompositeOperation = 'difference'; ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H); ctx.restore(); ctx.fillStyle = 'rgba(255,0,0,.25)'; ctx.fillRect(0, 0, W, H); }
  if (t > 28.8 && t < 28.86) { ctx.save(); ctx.globalCompositeOperation = 'difference'; ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H); ctx.restore(); }
  // vignette
  ctx.fillStyle = rg(ctx, W / 2, H / 2, H * 0.35, H * 0.72, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,12,.6)']]); ctx.fillRect(0, 0, W, H);
}
function texts(ctx, t) {
  const Y = 360;
//  F.caption(ctx, '"What are you looking at, fool?"', 1500, t - 3.4, 1.9, '#bfe6ff');
//  F.shout(ctx, 'DRIBBLE', 'CLONE DRIBBLE!', W / 2, Y, t - 5.05, 1.6, '#e8f6ff', 'rgba(110,200,255,1)', 130);
//  F.shout(ctx, 'UNTOUCHABLE', 'CR7 DEFENSE', W / 2, Y, t - 12.85, 1.0, '#ffe6e0', 'rgba(255,70,60,1)', 104);
//  F.shout(ctx, 'GOLDEN BALL', 'LA PULGA SPECIAL', W / 2, Y, t - 15.2, 1.0, '#fff3c0', 'rgba(255,200,60,1)', 104);
//  F.shout(ctx, 'POWER SHOT', null, W / 2, Y, t - 16.55, 0.9, '#ffd8d0', 'rgba(255,50,40,1)', 110);
//  F.shout(ctx, 'GOAT MODE', 'ARGENTINA AWAKENS', W / 2, Y, t - 19.7, 1.6, '#ffe08a', 'rgba(255,180,40,1)', 120);
//  F.shout(ctx, 'KNUCKLEBALL', 'FREE-KICK FIST', W / 2, Y, t - 25.5, 1.1, '#ff3030', 'rgba(0,0,0,1)', 108);
//  F.shout(ctx, "BALLON D'OR", 'GOLDEN STRIKE!', W / 2, Y, t - 27.0, 1.1, '#fff1b8', 'rgba(255,200,60,1)', 104);
//  F.shout(ctx, 'CR7 FIREBALL', null, W / 2, Y, t - 28.2, 1.0, '#ffd0c8', 'rgba(255,40,30,1)', 100);
//  F.shout(ctx, 'CR7', 'FULL POWER', W / 2, Y, t - 32.0, 1.6, '#ffffff', 'rgba(255,60,60,1)', 150);
//  F.shout(ctx, 'SIUUU', 'INFINITE STADIUM', W / 2, Y, t - 34.2, 1.8, '#ffffff', 'rgba(255,80,60,1)', 170);
//  F.caption(ctx, '"I am the best."', 1500, t - 36.3, 1.9, '#ffd0c8');
//  F.caption(ctx, '"Go away, fool!"', 1500, t - 20.9, 1.3, '#bfe6ff');
}

// ================= HOOK =================
function hook(ctx, t) {
  const u = EASE.oo(clamp(t / 0.35, 0, 1));
  // top half: void blue, bottom: fire
  ctx.save(); ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(W, 0); ctx.lineTo(W, 860); ctx.lineTo(0, 1060); ctx.closePath(); ctx.clip(); drawVoid(ctx, t + 3, 1, 540, 480); ctx.restore();
  ctx.save(); ctx.beginPath(); ctx.moveTo(0, 1060); ctx.lineTo(W, 860); ctx.lineTo(W, H); ctx.lineTo(0, H); ctx.closePath(); ctx.clip();
  ctx.fillStyle = lg(ctx, 0, 900, 0, H, [[0, '#3a0a02'], [0.5, '#a23a05'], [1, '#ffb020']]); ctx.fillRect(0, 0, W, H);
  ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < 60; i++) { const x = hash(i) * W, ph = (t * (0.8 + hash(i + 1)) + hash(i + 2)) % 1, y = H - ph * 1100, r = 40 + hash(i + 3) * 120; ctx.fillStyle = rg(ctx, x, y, 0, r, [[0, `rgba(255,${150 + hash(i) * 80 | 0},40,${0.5 * (1 - ph)})`], [1, 'rgba(255,60,0,0)']]); ctx.fillRect(x - r, y - r, 2 * r, 2 * r); } ctx.restore();
  // heads
  const gx = lerp(-400, 600, u), nx = lerp(1500, 470, u);
  ctx.save(); ctx.translate(gx, 520); ctx.rotate(-0.08); ctx.scale(2.2, 2.2); gojoHead(ctx, { expr: 'smirk', eyeGlow: 0.6, wind: 0.4 + Math.sin(t * 4) * 0.2 }, t); ctx.restore();
  ctx.save(); ctx.translate(nx, 1420); ctx.rotate(0.06); ctx.scale(-2.0, 2.0); F.aura; narutoHead(ctx, { expr: 'angry', kurama: 0, wind: 0.5 }, t); ctx.restore();
  // diagonal lightning seam
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; F.bolt(ctx, -20, 1064, W + 20, 856, Math.floor(t * 20), 8, '200,220,255', '255,255,255', 0.06); ctx.restore();
  // names + VS
  F.shout(ctx, null, 'RONALDO', 540, 800, t - 0.35, 2.1, '#fff', 'rgba(255,60,60,1)', 390);
  F.shout(ctx, null, 'MESSI', 540, 1150, t - 0.5, 1.95, '#fff', 'rgba(110,200,255,1)', 470);
  const vu = clamp((t - 0.7) / 0.2, 0, 1); if (vu > 0) { ctx.save(); ctx.translate(W / 2, 962); const s = lerp(3, 1, EASE.oo(vu)); ctx.scale(s, s); ctx.rotate(-0.18); ctx.font = '220px MB'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.shadowColor = 'rgba(255,40,40,1)'; ctx.shadowBlur = 50; ctx.lineWidth = 22; ctx.strokeStyle = '#000'; ctx.strokeText('VS', 0, 0); ctx.fillStyle = lg(ctx, 0, -100, 0, 100, [[0, '#fff'], [0.5, '#ffd34a'], [1, '#ff3a1a']]); ctx.fillText('VS', 0, 0); ctx.restore(); }
  F.shout(ctx, null, 'WHO WINS?', W / 2, 1640, t - 1.3, 1.1, '#fff', 'rgba(255,255,255,1)', 250);
  if (t > 0.03 && t < 0.15) { ctx.fillStyle = `rgba(255,255,255,${0.6 * (1 - (t - 0.03) / 0.12)})`; ctx.fillRect(0, 0, W, H); }
  if (t > 2.25) { ctx.fillStyle = `rgba(255,255,255,${(t - 2.25) / 0.15})`; ctx.fillRect(0, 0, W, H); }
}

// ================= SPACE =================
function space(ctx, t) {
  const cam = camAt(t);
  drawSpace(ctx, t, cam);
  const toS = p => w2s(cam, p);
  // earth (world center 0,1900 r 1300) until explosion; after 51 the remnants far behind
  if (t < 51) {
    const ec = toS([0, 2200]), er = 1250 * cam.z; const crack = clamp((t - 44.3) / 1.6, 0, 1), exp = t >= 46 ? (t - 46) : 0;
    drawEarth(ctx, ec[0], ec[1], er, t > 44.3 ? crack : 0, exp, t);
  } else { drawEarth(ctx, 540 + Math.sin(t * 0.1) * 30, 1450, 200, 0, 5 + (t - 51) * 0.6, t); }
  ctx.save(); ctx.translate(AX, AY); ctx.scale(cam.z, cam.z); ctx.translate(-cam.x, -cam.y);
  const gS = sampleK(SPACE_G, t); gS.y += Math.sin(t * 1.6) * 8; const gJ = solve(gS);
  // naruto
  if (t < 44.9) { const nS = sampleK(SPACE_N, t); nS.y += Math.sin(t * 1.3 + 1) * 6; const nJ = jitterJ(solve(nS), t, 2); const al = t > 43.9 ? clamp(1 - (t - 43.9) / 0.9, 0, 1) : 1;
    soft(ctx, cam, o => F.aura(o, nJ, t, 0.35 * al, '255,170,40')); drawFighter(ctx, nJ, { who: 'N', expr: t > 43.7 ? 'pain' : 'shock', kurama: 1, alpha: al, vel: [0, 0] }, t); if (t > 43.9) F.disintegrate(ctx, nJ, (t - 43.9) / 0.9, t); }
  // gojo aura
  soft(ctx, cam, o => F.aura(o, gJ, t, 0.5, t > 41.8 && t < 45 ? '255,80,160' : '255,90,70'));
  // debris after explosion (in front)
  if (t >= 51) { for (let i = 0; i < 40; i++) { const x = (hash(i) - 0.5) * 2200 + Math.sin(t * 0.3 + i) * 30 - (t - 51) * (20 + hash(i + 1) * 40) * (hash(i + 4) - 0.5) * 4, y = (hash(i + 2) - 0.5) * 3000 - 400 + (t - 51) * 10, s = 8 + hash(i + 3) * 40;
      ctx.save(); ctx.translate(x, y); ctx.rotate(t * (hash(i + 5) - 0.5)); ctx.fillStyle = hash(i + 6) < 0.5 ? '#4a3a32' : '#2e5a3a'; ctx.strokeStyle = 'rgba(255,140,60,.8)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(-s, -s * 0.4); ctx.lineTo(s * 0.2, -s * 0.8); ctx.lineTo(s, 0); ctx.lineTo(s * 0.1, s * 0.7); ctx.lineTo(-s * 0.7, s * 0.4); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.restore(); } }
  drawFighter(ctx, gJ, { who: 'G', expr: step(GX.expr, t, 'smirk'), blind: 'off', eyeGlow: 1, hand: step(GX.hand, t, 'fist'), vel: [0, 0], rim: t > 41.8 && t < 45 ? '200,140,255' : null }, t);
  // orbs + purple
  if (t > 39.2 && t < 42.4) { const u = clamp((t - 39.2) / 0.6, 0, 1), m = EASE.io(clamp((t - 41.0) / 1.2, 0, 1)); const c = mix(gJ.hF, gJ.hB, 0.5);
    const b = mix(add(gJ.hB, [60, 0]), add(c, [70, 0]), m), r = mix(add(gJ.hF, [60, 0]), add(c, [70, 0]), m);
    F.blueOrb(ctx, b[0], b[1], 34 * u, t, 1 - sstep(0.85, 1, m)); F.redOrb(ctx, r[0], r[1], 30 * u, t, 1 - sstep(0.85, 1, m));
    if (m > 0.6) F.purple(ctx, c[0] + 70, c[1], 60 * (m - 0.6) / 0.4, t); }
  if (t >= 42.4) { let p = add(gJ.hF, [90, 0]), r = lerp(60, 230, EASE.o(clamp((t - 42.4) / 1.0, 0, 1)));
    if (t > 43.6) { const u = EASE.i(clamp((t - 43.6) / 0.75, 0, 1)); p = [lerp(p[0], 0, u), lerp(p[1], 950, u)]; r = lerp(r, 420, u); }
    if (t < 44.35) { // trail of erasure
      if (t > 43.6) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(150,70,255,.18)'; ctx.lineWidth = r * 1.2; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(gJ.hF[0] + 60, gJ.hF[1]); ctx.lineTo(p[0], p[1]); ctx.stroke(); ctx.restore(); }
      F.purple(ctx, p[0], p[1], r, t); F.football(ctx, p[0], p[1], r * 0.62, t, 1, 5); } }
  if (t > 55.55 && t < 56.6) { const u = (t - 55.55) / 1.05; ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < 3; i++) { ctx.strokeStyle = `rgba(255,${120 + i * 50},90,${1 - u})`; ctx.lineWidth = 26 * (1 - u); ctx.beginPath(); ctx.ellipse(gJ.hip ? gJ.hip[0] : 0, -150, (120 + i * 140) * EASE.o(u) * 2.4, (40 + i * 50) * EASE.o(u) * 2.4, 0, 0, TAU); ctx.stroke(); } ctx.restore(); F.sparks(ctx, 0, -200, t - 55.55, 50, 91, '255,200,140', 1300, 300, 1.2); }
  ctx.restore();
  // purple impact on earth glow
  if (t > 44.3 && t < 46.2) { const ec = toS([0, 2200 - 1250]); glow(ctx, ec[0], ec[1], 500 * cam.z / 0.4, '200,120,255', 0.8 * (1 - (t - 44.3) / 1.9)); }
  post(ctx, t);
//  F.shout(ctx, 'SUPERNOVA', 'FREE KICK OF THE GODS', W / 2, 330, t - 42.2, 1.9, '#ffe0f0', 'rgba(255,60,120,1)', 140);
//  F.caption(ctx, 'POWER SHOT  +  CR7 FIREBALL', 1500, t - 39.4, 2.0, '#ffe0e0');
//  F.shout(ctx, 'GOOOAL!', 'MESSI IS FINISHED', W / 2, 330, t - 44.3, 1.6, '#ffffff', 'rgba(255,60,60,1)', 150);
  
//  F.caption(ctx, 'Throughout heaven and earth,', 1460, t - 52.0, 3.6, '#e6f4ff'); F.caption(ctx, 'I alone am the GOAT.', 1530, t - 52.0, 3.6, '#e6f4ff');
//  F.shout(ctx, 'SIUUUUU!', null, W / 2, 330, t - 55.6, 1.6, '#ffffff', 'rgba(255,60,60,1)', 150);
//  if (t > 57.2) { const u = EASE.oo(clamp((t - 57.2) / 0.4, 0, 1)); ctx.save(); ctx.translate(W / 2, 420); ctx.scale(lerp(2.4, 1, u), lerp(2.4, 1, u)); ctx.globalAlpha = u; ctx.font = '150px MB'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
//    ctx.shadowColor = 'rgba(255,60,60,1)'; ctx.shadowBlur = 50; ctx.lineWidth = 16; ctx.strokeStyle = '#000'; ctx.strokeText('RONALDO', 0, -80); ctx.strokeText('WINS', 0, 80); ctx.fillStyle = lg(ctx, 0, -160, 0, 160, [[0, '#ffffff'], [1, '#ff8f8f']]); ctx.fillText('RONALDO', 0, -80); ctx.fillText('WINS', 0, 80); ctx.restore();
//    F.caption(ctx, 'Who should Ronaldo face next?', 1500, t - 57.8, 2.3, '#ffffff'); }
  if (t > 59.75) { ctx.fillStyle = `rgba(0,0,0,${(t - 59.75) / 0.25})`; ctx.fillRect(0, 0, W, H); }
}
