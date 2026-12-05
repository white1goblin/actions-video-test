
// ======================= v6 TIMELINE (story seconds; hitstops/replays live in remap6.js) =======================
export const TL = { HOOK0: 0.6, HOOK1: 2.0, JUG: [2.2, 2.5, 2.8], FLICK: 2.92, TRUCK0: 3.0, TRUCK1: 3.6, KICK: 5.56, WINDOW: 6.5, BIKE: 8.45, METEOR: 8.8,
  SNAP: 11.3, GAT0: 11.7, GAT1: 13.35, TRAP0: 13.55, TRAP: 13.88, TAPS: [14.2, 14.5, 14.8], VOLLEY: 15.05, CANNON: 15.3, EX: [15.9, 16.1, 16.3, 16.55, 16.82, 17.05],
  WALL0: 17.6, FKICK: 17.78, WALLHIT: 17.95, SIGN0: 19.15, SIGN1: 19.45, DROP: 19.6, SOLD: 20.0, LOW0: 20.5, ECU0: 22.1, ECU1: 23.5, CR7: 23.6, SPIN: 25.8, SIUU: 26.15,
  MRISE: 27.7, CANDLE0: 28.2, CANDLE1: 28.9, SPLIT0: 29.0, SPLIT1: 29.5, BEAM: 29.65, CUR: 30.5, CUM: 31.7, SIL: 32.5, DET: 33.2, BIG: 33.75, CRATER: 34.3, AFTER: 34.5,
  THUMB: 36.0, DOGE: 37.3, END: 38.8 };
const T6 = TL;
const TRUCK_X = 760;
function truckAt(t) {
  const o = { show: true, x: TRUCK_X, y: 0, tilt: 0, crack: 0, lights: 0, spin: 0 };
  if (t < T6.TRUCK0 || t > 9.7) { o.show = false; return o; }
  if (t < T6.TRUCK1) { const u = EASE.o((t - T6.TRUCK0) / (T6.TRUCK1 - T6.TRUCK0)); o.x = lerp(1750, TRUCK_X, u); o.tilt = Math.sin(u * Math.PI) * 0.06; o.lights = 1; o.spin = -u * 30; return o; }
  o.lights = clamp(1 - (t - T6.TRUCK1) / 0.6, 0, 1);
  if (t >= T6.WINDOW) { o.crack = EASE.oo(clamp((t - T6.WINDOW) / 0.08, 0, 1)); const u = t - T6.WINDOW; if (t < T6.METEOR) { o.x += 16 * Math.exp(-u * 6) * Math.sin(u * 30); o.tilt = -0.04 * Math.exp(-u * 5) * Math.sin(u * 25); } }
  if (t >= T6.METEOR) { const u = EASE.o((t - T6.METEOR) / 0.9); o.x = lerp(TRUCK_X, 1700, u); o.y = -500 * Math.sin(u * Math.PI); o.tilt = -2.4 * u; o.spin = u * 20; }
  return o;
}
// ======================= RONALDO =======================
const R = prep([
  k(2.0, 'juggle', -200, null, 1), k(2.2, ['stance', { fF: [50, 184] }], -200), k(2.35, 'juggle', -200), k(2.5, ['stance', { fF: [50, 184] }], -200), k(2.65, 'juggle', -200), k(2.8, ['stance', { lean: 10 }], -200), k(2.92, 'heelFlick', -198, null, 1, 'oo'), k(3.15, 'stance', -205),
  ...walk(3.3, 4.2, -205, -330, 1, 0.45, 'fkStance'), k(4.4, 'fkStance', -330), k(4.95, ['fkStance', { lean: 4, hd: -2 }], -330),
  k(5.08, 'runup', -300), k(5.2, 'runup2', -262), k(5.3, 'runup', -232), k(5.38, ['plant', { fF: [-100, 140], fB: [40, 186] }], -212, null, 1, 'o'), k(5.5, ['plantCock', { fF: [-120, 90] }], -208), k(5.53, 'plantCock', -206), k(5.56, ['strike', { fF: [150, 156], lean: -8 }], -196, null, 1, 'oo'), k(5.85, 'follow', -185, null, 1, 'o'), k(6.3, 'stance', -180),
  k(7.2, 'stance', -180), k(7.32, 'runup', -70), k(7.45, 'runup2', 60), k(7.58, 'runup', 170), k(7.7, 'crouch', 215, null, 1, 'o'), k(7.98, 'tuck', 330, -700, 1, 'o'), k(8.28, 'bike', 395, -860, 1, 'c'), k(8.45, 'bike2', 405, -850, 1, 'oo'),
  k(8.7, 'tuck', 300, -600, 1, 'o'), k(9.1, 'land', 150, null, 1, 'i'), k(9.4, 'stance', 150, null, 1, 'o'), k(10.4, ['stance', { hd: 6 }], 150), k(11.2, 'stance2', 150),
  k(11.6, 'stance2', 150), k(11.75, 'crouch', 140, null, 1, 'o'), k(12.0, 'jump', 10, -330, 1, 'o'), k(12.25, 'land', -80, null, 1, 'i'), k(12.45, 'duck', -100, null, 1, 'oo'), k(12.7, 'dash', -160, null, 1, 'i'), k(12.95, 'skid', -300, null, 1, 'o'), k(13.2, 'block', -300, null, 1, 'o'), k(13.5, 'stance', -300),
  k(13.75, 'stance', -300), k(13.88, ['held', { lean: -24, hd: -12, hF: [-60, 40], hB: [-80, 30] }], -302, null, 1, 'oo'), k(14.05, 'stance', -300, null, 1, 'o'),
  k(14.2, 'juggle', -300), k(14.35, ['stance', { fF: [50, 184] }], -300), k(14.5, 'juggle', -300), k(14.65, ['stance', { fF: [50, 184] }], -300), k(14.8, 'juggle', -300), k(14.95, ['plantCock', { fF: [-110, 70] }], -302), k(15.05, ['strike', { fF: [170, 40], lean: -20 }], -292, null, 1, 'oo'), k(15.3, 'follow', -282, null, 1, 'o'), k(15.5, 'stance', -280),
  k(15.55, 'dash', -200, null, 1, 'i'), k(15.8, 'stance2', 330, null, 1, 'o'), k(15.9, 'punch', 335, null, 1, 'oo'), k(16.0, 'stance2', 333, null, 1, 'o'), k(16.1, 'cross', 338, null, 1, 'oo'), k(16.2, 'stance2', 336, null, 1, 'o'), k(16.3, 'hook', 342, null, 1, 'oo'), k(16.42, 'stance', 340, null, 1, 'o'),
  k(16.55, 'kickHi', 350, null, 1, 'oo'), k(16.7, 'stance2', 340, null, 1, 'o'), k(16.82, 'hurt', 300, null, 1, 'oo'), k(16.95, 'stance2', 305, null, 1, 'o'), k(17.05, 'knee', 330, null, 1, 'oo'), k(17.2, 'stance2', 320, null, 1, 'o'),
  k(17.4, 'stance', 260, null, 1, 'o'), k(17.55, 'runup', 280), k(17.68, 'plant', 296, null, 1, 'o'), k(17.78, ['strike', { fF: [160, 60] }], 306, null, 1, 'oo'), k(18.1, 'follow', 312, null, 1, 'o'), k(18.5, 'stance', 310),
  k(19.6, 'stance', 310), k(19.75, ['stance', { hd: -30, lean: -4 }], 310), k(19.95, ['block', { hd: -20 }], 305, null, 1, 'o'), k(20.05, 'lieB', 300, -30, 1, 'oo'), k(21.4, 'lieB', 300, -30, 1), k(21.9, ['lieB', { hF: [60, 10] }], 300, -30, 1),
  k(23.6, ['kneel', { hd: 22 }], 300), k(24.2, ['kneel', { hd: -6, lean: 10 }], 300), k(24.5, 'rise', 300), k(24.8, 'stance', 300, null, 1), k(25.4, ['stance', { hd: -8 }], 300),
  k(25.6, 'crouch', 300, null, 1, 'o'), k(25.8, ['jump', { hF: [104, -92] }], 300, -420, 1, 'o'), k(25.95, ['jump', { hF: [84, -4], hB: [-10, -30] }], 300, -470, 1, 'l'), k(26.15, 'siu', 300, null, 1, 'i'), k(26.6, ['siu', { lean: -22, hd: -34 }], 300), k(27.2, 'stance', 300),
  k(28.5, 'stance', 300), k(29.4, 'stance2', 110), k(29.62, 'twin', 100, null, 1, 'oo'), k(30.4, ['twin', { lean: 6 }], 100), k(31.0, ['twin', { lean: 18, fF: [110, 140], fB: [-110, 150] }], 60, null, 1), k(31.7, ['twin', { lean: 24, fF: [100, 130], fB: [-120, 140] }], 50, null, 1),
  k(32.2, ['twin', { lean: 30, fF: [120, 150], fB: [-130, 130] }], 130, null, 1, 'oo'), k(33.1, ['twin', { lean: 20 }], 135),
  k(33.25, 'crouch', 150, null, 1, 'o'), k(33.45, 'tuck', 430, -480, 1, 'o'), k(33.65, 'bike', 600, -560, 1, 'c'), k(33.75, 'bike2', 610, -540, 1, 'oo'),
  k(34.0, 'tuck', 680, -400, 1, 'o'), k(34.45, 'land', 700, null, 1, 'i'), k(34.8, 'stance', 700, null, 1, 'o'), k(35.2, 'pant', 700), k(36.9, ['pant', { lean: 30 }], 700), k(37.3, ['stance', { hd: -30 }], 700), k(37.8, ['stance', { hd: -38, lean: -8 }], 700),
]);
// ======================= MUSK =======================
const M = prep([
  k(2.0, 'stance', 1790, -448, -1), k(3.6, 'stance', 790, -448, -1), k(3.8, 'smug', 790, -448, -1), k(3.9, ['smug', { hF: [60, -50] }], 790, -448), k(4.1, ['smug', { hF: [50, -130] }], 790, -448), k(4.35, ['smug', { hF: [60, -50] }], 790, -448), k(4.6, 'smug', 790, -448),
  k(6.5, 'smug', 790, -448), k(6.6, 'hurtAir', 720, -560, -1, 'oo'), k(6.95, 'hurtAir', 610, -300, -1, 'l'), k(7.15, 'lieB', 560, -30, -1, 'i'), k(7.6, 'sitUp', 560, -70, -1), k(8.6, ['sitUp', { hd: -20 }], 560, -70, -1), k(8.85, 'lieB', 560, -30, -1, 'oo'),
  k(10.3, 'lieB', 560, -30, -1), k(10.55, 'sitUp', 560, -70, -1), k(10.8, 'rise', 560, null, -1), k(11.0, 'stance', 560, null, -1), k(11.1, 'shrug', 560), k(11.3, 'snap', 560, null, -1, 'oo'), k(11.55, 'aim', 560, null, -1, 'o'), k(12.5, ['aim', { lean: 6 }], 565), k(13.35, ['aim', { lean: 2 }], 560),
  k(15.3, ['aim', { lean: 4 }], 560), k(15.38, 'hurt', 610, null, -1, 'oo'), k(15.6, 'stance2', 590, null, -1, 'o'),
  k(15.8, 'stance2', 590), k(15.9, 'block', 592, null, -1, 'oo'), k(16.0, 'stance2', 590, null, -1, 'o'), k(16.1, 'duck', 590, null, -1, 'oo'), k(16.2, 'stance2', 590, null, -1, 'o'), k(16.3, 'block', 595, null, -1, 'oo'), k(16.42, 'stance2', 592, null, -1, 'o'),
  k(16.55, 'lean', 625, null, -1, 'oo'), k(16.7, 'stance2', 600, null, -1, 'o'), k(16.82, 'punch', 580, null, -1, 'oo'), k(16.95, 'stance2', 590, null, -1, 'o'), k(17.05, 'hurt', 625, null, -1, 'oo'), k(17.25, 'stance2', 610, null, -1, 'o'),
  k(17.45, 'stance2', 610), k(17.6, ['palm', { lean: 6 }], 610, null, -1, 'oo'), k(18.4, 'palm', 612), k(18.7, 'smug', 610),
  k(19.0, 'smug', 610), k(19.1, ['sign', { hF: [60, -10] }], 610, null, -1, 'o'), k(19.5, ['sign', { hF: [62, -6] }], 610), k(19.62, 'snap', 610, null, -1, 'oo'), k(20.3, ['snap', { hF: [70, -150] }], 610), k(20.6, 'smug', 610),
  k(25.6, 'smug', 610), k(25.9, 'brace', 615, null, -1, 'o'), k(26.15, 'brace', 620), k(26.5, 'skid', 820, null, -1, 'oo'), k(26.9, 'brace', 830, null, -1, 'o'), k(27.4, 'stance', 830),
  k(27.7, 'crouch', 830, null, -1, 'o'), k(28.0, 'float', 840, -300, -1, 'o'), k(28.5, ['raise', { hF: [40, -150] }], 845, -380, -1), k(28.95, ['raise', { hF: [50, -160] }], 845, -385, -1), k(29.55, ['aim', { lean: -6 }], 845, -380, -1, 'oo'),
  k(31.0, ['aim', { lean: -12 }], 845, -385), k(31.7, ['aim', { lean: -14 }], 848, -390), k(32.2, ['aim', { lean: 4, hd: 10 }], 860, -380, -1, 'oo'), k(33.2, ['aim', { lean: 0 }], 855, -380),
  k(33.6, ['hurt', { lean: -10 }], 850, -390), k(33.75, 'hurt', 850, -390, -1), k(33.9, 'hurtAir', 900, -300, -1, 'oo'), k(34.3, 'lieB', 1000, -30, -1, 'i'),
  k(35.9, 'lieB', 1000, -30, -1), k(36.15, ['lieB', { hF: [20, -150] }], 1000, -30, -1, 'o'), k(37.3, ['lieB', { hF: [24, -156] }], 1000, -30, -1),
]);
function muskOverride(S, t) { if (t >= 2.0 && t < T6.WINDOW) { const tr = truckAt(Math.max(T6.TRUCK0, t)); S.x = tr.x + 30; S.y = -448 + (t > T6.TRUCK0 && t < T6.TRUCK1 ? Math.sin((t - 3) * 18) * 4 : 0); } return S; }
// the big bicycle kick: pull Ronaldo's root so the kicking foot meets Musk's chest exactly on contact
let BIGD = null;
function rOverride(S, t) { if (t < 33.3 || t > 34.6) return S; if (!BIGD) { const rs = sampleK(R, T6.BIG), J = solve({ ...rs, P: rs.P }), mj = solve(sampleK(M, T6.BIG)); BIGD = [mj.Sp[0] - 4 - J.fF[0], mj.Sp[1] - J.fF[1]]; }
  const w = sstep(33.3, 33.62, t) * (1 - sstep(33.85, 34.4, t)); S.x += BIGD[0] * w; S.y += BIGD[1] * w; return S; }
// ======================= STATE TRACKS =======================
const RX = { expr: [[0, 'smirk'], [4.5, 'serious'], [5.5, 'shout'], [5.9, 'smirk'], [7.3, 'angry'], [8.3, 'yell'], [9.4, 'smirk'], [11.6, 'shock'], [12.0, 'angry'], [13.85, 'serious'], [14.2, 'smirk'], [15.0, 'shout'], [15.4, 'smirk'], [15.6, 'angry'], [16.82, 'pain'], [17.0, 'yell'], [17.6, 'shout'], [18.1, 'shock'], [18.7, 'serious'],
  [19.7, 'shock'], [19.98, 'pain'], [23.6, 'angry'], [24.2, 'yell'], [25.0, 'angry'], [25.8, 'shout'], [26.6, 'smirk'], [28.5, 'serious'], [29.55, 'yell'], [30.9, 'pain'], [31.9, 'yell'], [33.25, 'yell'], [34.6, 'pant'], [36.95, 'angry'], [37.4, 'shock']],
  glow: [[0, 0], [23.55, 0], [23.7, 1], [33.2, 1], [34.6, 0.2], [36, 0]], dmg: [[0, 0], [16.8, 0], [16.9, 0.3], [19.95, 0.3], [20.05, 0.8], [33.2, 0.8], [34, 1]] };
const MX = { expr: [[0, 'smirk'], [3.0, 'grin'], [5.6, 'smirk'], [6.4, 'shock'], [6.55, 'pain'], [8.6, 'shock'], [8.85, 'pain'], [10.4, 'smirk'], [11.1, 'grin'], [13.4, 'smirk'], [15.3, 'shock'], [15.45, 'angry'], [16.0, 'serious'], [16.82, 'shout'], [17.05, 'pain'], [17.5, 'smirk'], [18.0, 'grin'], [19.0, 'smirk'], [19.6, 'grin'],
  [25.6, 'shock'], [26.2, 'pain'], [27.5, 'angry'], [28.0, 'smirk'], [29.55, 'yell'], [31.4, 'grin'], [32.2, 'shock'], [32.5, 'yell'], [33.6, 'shock'], [33.75, 'pain'], [35.95, 'grin']],
  glow: [[0, 0], [10.2, 0], [10.4, 1], [11.5, 0.15], [27.55, 0.15], [27.75, 1], [33.6, 1], [33.75, 0]], xg: [[0, 0], [10.2, 0], [10.4, 0.8], [11.5, 0], [27.6, 0], [28.0, 1.2], [33.6, 1.2], [33.75, 0]],
  dmg: [[0, 0], [8.8, 0], [8.9, 0.4], [15.3, 0.4], [15.4, 0.5], [33.75, 0.5], [33.8, 1]], hand: [[0, 'fist'], [17.55, 'palm'], [18.6, 'fist'], [19.05, 'palm'], [19.62, 'fist'], [28.4, 'palm'], [29.5, 'fist'], [36.1, 'thumb']] };
const RS = t => ({ who: 'G', ...exprB(RX.expr, t), eyeGlow: track(RX.glow, t), dmg: track(RX.dmg, t), hand: 'fist', sweat: t > 34.6 && t < 37, num7: clamp((raAt(t) - 0.4) * 1.5, 0, 1) });
const MS = t => ({ who: 'E', ...exprB(MX.expr, t), eyeGlow: track(MX.glow, t), xglow: track(MX.xg, t), dmg: track(MX.dmg, t), hand: step(MX.hand, t, 'fist'), cannon: t > 11.4 && t < 15.6, cannonFn: (c, hn, el) => $.armCannon(c, hn, el, 0.85, t, t > T6.GAT0 && t < T6.GAT1 ? 1 : 0, t > T6.CANNON ? 1 : 0) });
const raAt = t => track([[0, 0], [23.65, 0], [24.3, 1.1], [26.6, 1.0], [27.3, 0.55], [29.5, 0.9], [33.2, 1.3], [34.6, 0.4], [36, 0.15]], t);
const maAt = t => track([[0, 0], [27.6, 0], [28.0, 0.9], [33.2, 1.3], [33.75, 0]], t);
const pantAmt = t => track([[0, 0], [34.6, 0], [35.0, 1.4], [36.9, 1.4], [37.3, 0.3]], t);
const fighterR = (t) => memo('R', t, () => { const S = motion(R, t, 1, rOverride, pantAmt(t)); return { S, J: solve(S) }; });
const fighterM = (t) => memo('M', t, () => { const S = motion(M, t, 2, muskOverride, 0); return { S, J: solve(S) }; });

// ======================= CAMERA =======================
const CU = (fn, j, tt, o) => { const p = fn(tt).J[j]; return [p[0] + o[0], p[1] + o[1]]; };
const CAM = [
  C(2.0, -200, -330, 1.3, 's'), C(2.95, -200, -360, 1.38),
  C(3.0, 1250, -420, 0.9, 's'), C(3.32, 720, -430, 0.88, 'o'), C(4.45, 660, -440, 0.92),
  C(4.5, -330, -300, 1.35, 's'), C(5.5, -300, -300, 1.48), C(5.57, -60, -320, 1.2, 's'), C(6.42, 560, -260, 1.3), C(6.62, 640, -300, 1.38),
  C(6.7, 420, -400, 0.85, 's'), C(7.2, 200, -400, 0.85), C(7.9, 300, -600, 0.88), C(8.35, 420, -800, 0.95), C(8.5, 520, -520, 0.74, 's'), C(9.2, 450, -400, 0.8), C(9.95, 400, -400, 0.85),
  C(10.0, 560, -250, 1.35, 's'), C(11.2, 560, -260, 1.5), C(11.25, ...CU(t => fighterM(t), 'hF', 11.32, [0, 0]), 3.4, 's'), C(11.48, ...CU(t => fighterM(t), 'hF', 11.32, [0, 0]), 3.8),
  C(11.5, 300, -400, 0.8, 's'), C(12.55, 200, -400, 0.82), C(12.6, -210, -330, 1.25, 's'), C(13.45, -250, -330, 1.32),
  C(13.5, -300, -290, 1.4, 's'), C(15.0, -290, -300, 1.5), C(15.06, 150, -380, 0.85, 's'), C(15.45, 300, -400, 0.85),
  C(15.5, 220, -400, 0.9, 's'), C(17.45, 460, -400, 0.95),
  C(17.5, 520, -230, 1.2, 's'), C(18.9, 500, -250, 1.28),
  C(19.0, 610, -330, 1.4, 's'), C(19.55, 610, -330, 1.52), C(19.6, 330, -560, 0.8, 's'), C(20.0, 320, -460, 0.82), C(20.45, 330, -450, 0.84),
  C(20.5, 330, -150, 1.2, 's'), C(22.05, 330, -150, 1.42),
  C(23.5, 300, -260, 1.35, 's'), C(25.4, 300, -350, 1.2),
  C(25.5, 450, -560, 0.75, 's'), C(26.15, 420, -450, 0.8), C(27.4, 540, -420, 0.85),
  C(27.5, 830, -300, 1.3, 's'), C(28.95, 830, -480, 1.12),
  C(29.5, 470, -400, 0.85, 's'), C(30.45, 470, -400, 0.88),
  C(30.5, 130, -330, 1.38, 's'), C(31.65, 140, -330, 1.55),
  C(31.7, 840, -560, 1.42, 's'), C(32.45, 840, -560, 1.58),
  C(32.5, 470, -420, 0.86, 's'), C(33.2, 470, -420, 0.86), C(33.75, 640, -460, 0.9), C(34.3, 800, -360, 0.86),
  C(34.5, 760, -360, 0.85, 's'), C(35.95, 730, -380, 0.9),
  C(36.0, 1110, -110, 1.3, 's'), C(36.65, 1110, -120, 1.36), C(36.7, 1165, -70, 2.3, 's'), C(37.25, 1165, -70, 2.5),
  C(37.3, 650, -700, 0.8, 's'), C(38.75, 650, -900, 0.72),
];
const SHAKE = [[3.6, 10, 0.3], [5.56, 8, 0.2], [6.5, 26, 0.5], [7.15, 10, 0.3], [8.8, 55, 1.1], [11.3, 6, 0.2], [12.95, 8, 0.25], [15.3, 20, 0.4], [15.9, 8, 0.15], [16.1, 8, 0.15], [16.3, 10, 0.15], [16.82, 12, 0.2], [17.05, 16, 0.25],
  [17.95, 24, 0.4], [20.0, 70, 1.2], [23.6, 30, 0.6], [24.3, 6, 1.4], [26.15, 65, 1.1], [26.5, 14, 0.3], [29.65, 20, 0.5], [29.7, 6, 3.5], [32.2, 22, 0.4], [33.2, 80, 0.8], [33.75, 50, 0.5], [34.3, 70, 1.2]];
const FLASH = [[5.56, 0.3, 0.15, '255,220,150'], [6.5, 0.5, 0.25, '255,230,180'], [8.8, 0.7, 0.4, '255,210,140'], [15.3, 0.5, 0.25, '255,230,120'], [17.95, 0.5, 0.3, '170,255,160'], [20.0, 0.6, 0.35, '200,255,180'], [23.6, 0.5, 0.35, '255,170,60'],
  [26.15, 0.5, 0.3, '255,210,90'], [29.65, 0.4, 0.3], [33.2, 1, 0.22], [34.3, 0.7, 0.4, '255,220,170']];
const IMPACT = [6.5, 8.8, 15.3, 17.95, 20.0, 26.15, 29.65, 33.2, 33.75, 34.3];
// impact frames sit on the first frames of the hitstop at that story time (output frames)
const IFMAP = { 6.5: ['inv', 6], 20.0: ['green', 6], 26.15: ['bw', 6], 33.75: ['spark', 10] };
const HSAMP = { 6.5: 18, 8.8: 30, 15.3: 16, 15.9: 8, 16.1: 8, 16.3: 8, 16.82: 10, 17.05: 12, 17.95: 18, 20.0: 30, 26.15: 26, 33.75: 34, 34.3: 30 };
const GOLD = '255,170,40', CYAN = '80,220,255', MONEY = '120,255,140';
const DECALS = [{ t: 8.8, x: 560, s: 1.2, seed: 1 }, { t: 20.0, x: 300, s: 1.1, seed: 2 }, { t: 26.15, x: 300, s: 1.6, seed: 3 }, { t: 34.3, x: 1000, s: 1.8, seed: 4 }];
const FISS = [[8.8, 560, 1.0, 1, GOLD], [20.0, 300, 0.9, 2, MONEY, 0.5], [23.6, 300, 1.2, 3, GOLD, 1.1], [26.15, 300, 1.6, 4, GOLD], [29.7, 300, 0.9, 5, GOLD, 1.0], [29.7, 840, 0.9, 6, CYAN, 1.0], [34.3, 1000, 2.0, 7, '255,235,200']];
const ROCKS = [[8.8, 560, 1.0, 1, 16, 'fling', GOLD], [20.0, 300, 0.9, 2, 12, 'fling', MONEY], [23.6, 300, 1.1, 3, 16, 'lift', GOLD, 700, 1.9], [26.15, 300, 1.3, 4, 18, 'fling', GOLD], [29.7, 470, 1.3, 5, 20, 'lift', '255,240,200', 900, 3.4], [34.3, 1000, 1.5, 6, 22, 'fling', '255,230,200']];
const KEY = { R: (t) => fighterR(t), M: (t) => fighterM(t) };
const HITS = [[15.9, 'R', 'hF', 0.45, CYAN], [16.1, 'R', 'hB', 0.35, '255,255,255'], [16.3, 'R', 'hF', 0.5, CYAN], [16.82, 'M', 'hF', 0.6, CYAN], [17.05, 'R', 'kF', 0.8, GOLD]];
const SLAMS = [[8.8, 560, 1.0, '255,210,150'], [20.0, 300, 1.0, '170,255,160'], [26.15, 300, 1.7, '255,200,90'], [34.3, 1000, 1.6, '255,255,255'], [9.1, 150, 0.3, '200,200,255'], [34.45, 700, 0.35, '220,220,255']];
const DUSTS = [[3.6, 760, 1.0, 1], [7.15, 560, 0.6, 2], [8.8, 560, 1.6, 3], [9.1, 150, 0.6, 4], [12.25, -80, 0.5, 5], [12.95, -300, 0.6, 6], [20.0, 300, 1.4, 7], [26.15, 300, 2.0, 8], [26.5, 820, 0.8, 9], [34.3, 1000, 1.2, 10], [34.45, 700, 0.7, 11]];
const CRATERS = [[8.8, 560, 1.0, 1], [20.0, 300, 0.8, 2], [26.15, 300, 1.4, 3], [34.3, 1000, 1.8, 4]];
const TRAILS = [[5.5, 5.62, 'R', 'fF', '255,210,120'], [8.38, 8.5, 'R', 'fF', '255,190,80'], [15.0, 15.12, 'R', 'fF', '255,190,80'], [15.85, 15.95, 'R', 'hF', '255,230,180'], [16.05, 16.15, 'R', 'hB', '255,230,180'], [16.25, 16.35, 'R', 'hF', '255,230,180'],
  [16.5, 16.6, 'R', 'fF', '255,230,180'], [16.77, 16.87, 'M', 'hF', '120,230,255'], [17.0, 17.1, 'R', 'kF', '255,190,80'], [17.72, 17.84, 'R', 'fF', '255,170,60'], [33.6, 33.78, 'R', 'fF', '255,170,60']];
const SMOKES = [[300, 20.0, 21.6, 1, 0.8], [1000, 34.3, 35.6, 1.3, 0.5]];
const GSMOKE = [[20.0, 300, 1.0], [23.6, 300, 1.0], [26.15, 300, 1.6], [33.2, 470, 1.6], [34.3, 1000, 1.1]];
const SPEED = [[3.0, 3.35, 0.8, '160,230,255'], [5.56, 5.9, 0.7, '255,230,180'], [7.2, 7.7, 0.6, '255,255,255'], [8.45, 8.8, 1, '255,220,150'], [11.3, 11.5, 0.8, '160,240,255'], [15.55, 15.8, 0.9, '255,230,180'], [23.6, 25.4, 0.6, '255,200,100'], [26.15, 26.6, 1, '255,240,200'], [29.65, 33.2, 0.45, '255,255,255'], [33.25, 33.75, 1, '255,255,255']];
const FLARES = [[6.5, 'win', 0.9, '255,230,180', 0.5], [8.8, [560, -60], 1.2, '255,200,120', 0.7], [20.0, [300, -150], 1.0, '170,255,160', 0.6], [26.15, [300, -60], 1.6, '255,200,90', 0.8], [33.2, 'cl', 2.0, '255,255,255', 0.8], [34.3, [1000, -60], 1.6, '255,230,200', 0.8]];
const RINGS = [[6.5, 'win', 0.8, 0.45], [8.8, [560, -60], 1.3, 0.6], [15.3, 'can', 0.7, 0.4], [17.95, [460, -160], 0.9, 0.45], [20.0, [300, -60], 1.4, 0.6], [26.15, [300, -60], 2.4, 0.9], [26.25, [300, -60], 1.6, 0.6], [29.68, 'cl', 1.2, 0.5], [33.2, 'cl', 2.4, 0.8], [33.75, 'big', 1.4, 0.5], [34.3, [1000, -60], 2.0, 0.8]];
const DUTCH = { 2.0: -0.04, 4.5: -0.045, 10.0: 0.035, 12.6: 0.04, 13.5: -0.05, 17.5: 0.05, 19.0: -0.04, 20.5: 0.06, 23.5: -0.06, 27.5: 0.05, 30.5: 0.06, 31.7: -0.06, 36.0: 0.05, 36.7: -0.06, 37.3: -0.05 };
const POI = [[5.57, 6.6, -200, -500, 760, 0], [7.6, 8.5, 150, -1100, 600, -400], [8.45, 8.8, 300, -1000, 700, 0], [11.6, 13.4, -400, -500, 650, 0], [29.5, 30.5, 0, -600, 950, 0], [32.5, 34.4, 0, -700, 1100, 0], [37.3, 38.8, 500, -1700, 1300, 0]];
const SPECIAL = [[0, 0.6, 'ff'], [0.6, 2.0, 'hook'], [22.1, 23.5, 'ecu'], [29.0, 29.5, 'split'], [38.8, 99, 'end']];
const CUTS = CAM.filter(c => c[2] === 's').map(c => c[0]);
const BOUNDS = [...CUTS.map(s2o), ...SEG_BOUNDS, ...SPECIAL.map(s => s2o(s[0]))].sort((a, b) => a - b);
export function subT(tf, o) { let t = Math.max(0, tf + o); for (const b of BOUNDS) { if (tf < b && t >= b) t = b - 1e-4; if (t < b && tf >= b) t = b; } return t; }
const shotOf = t => { let s = 2.0; for (const c of CUTS) if (c <= t + 1e-9) s = c; return s; };
function subjects(t) { const o = []; if (t >= 2.0) { o.push(bboxJ(fighterR(t).J)); if (t >= 3.0) o.push(bboxJ(fighterM(t).J)); }
  const tr = truckAt(t); if (tr.show) o.push([tr.x - 360 * TRUCK_S, tr.y - 270, tr.x + 360 * TRUCK_S, tr.y + 10, 0.3]);
  for (const [a, b, x0, y0, x1, y1] of POI) if (t >= a && t <= b) o.push([x0, y0, x1, y1, 0]); return o; }
function camRaw(t) {
  const c = track(CAM, t), z1 = c[2] * 1.8; let x = c[0], y = c[1], z = z1;
  if (c[2] >= 1.157) return { x, y, z: c[2] * 1.34 * 1.12 };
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
let HSK = 0;
function camAt(t) {
  if (CAMTAG === 'ffw') return { x: 470, y: -430, z: 0.86 * 1.55 * 1.12, q: 0, rot: -0.06 };
  if (CAMTAG === 'low' || CAMTAG === 'pov') { const r = fighterR(t), m = fighterM(T6.BIG), c = m.J.Sp, lo = CAMTAG === 'low';
    const z = lo ? 1.9 : 3.6 + (t - 33.6) * 2, rot = lo ? -0.16 : 0.12; const sx = noise1(TOUT * 40) * HSK, sy = noise1(TOUT * 43 + 3) * HSK;
    return { x: (lo ? c[0] - 60 : c[0]) + sx / z, y: (lo ? c[1] + 40 : c[1] - 10) + sy / z, z, q: HSK, rot }; }
  const s0 = shotOf(t), u = (t - s0) / CDT, n = Math.floor(u), f = u - n; const a = camSmooth(s0 + n * CDT), b = shotOf(s0 + (n + 1) * CDT) === s0 ? camSmooth(s0 + (n + 1) * CDT) : a;
  let x = lerp(a.x, b.x, f), y = lerp(a.y, b.y, f), z = Math.exp(lerp(a.lz, b.lz, f));
  let sx = 0, sy = 0; for (const [t0, A, d] of SHAKE) { if (t < t0 || t > t0 + d) continue; const uu = (t - t0) / d, amp = A * (1 - uu) * (1 - uu); sx += noise1(t * 40 + t0) * amp; sy += noise1(t * 43 + t0 * 3) * amp; }
  sx += noise1(TOUT * 47) * HSK; sy += noise1(TOUT * 51 + 7) * HSK * 0.7;
  let push = 0, roll = 0; for (const ti of IMPACT) { const ag = t - ti; if (ag < -0.12 || ag > 1.2) continue; push += ag < 0 ? -0.025 * Math.sin((ag + 0.12) / 0.12 * Math.PI) : 0.09 * Math.exp(-ag * 5) * (1 - Math.exp(-ag * 60)); if (ag > 0) roll += 0.03 * Math.exp(-ag * 4) * Math.sin(ag * 22); }
  if (CAMTAG === 'hs') push += 0.05;
  z *= 1 + push; const rot = (DUTCH[s0] || 0) + roll + noise1(t * 0.7 + 3) * 0.006;
  return { x: x + sx / z, y: y + sy / z + noise1(t * 0.9) * 3, z, q: Math.hypot(sx, sy), rot };
}
// ======================= PROPS / PATHS =======================
const WIN = () => { const tr = truckAt(T6.WINDOW); return [tr.x - 80 * TRUCK_S, -184 * TRUCK_S]; };
let BREST = null; const ballRest = () => BREST || (BREST = (() => { const f = fighterR(T6.KICK).J.fF; return [f[0] + 10, -24]; })());
function jugBall(t) { const foot = tt => { const f = fighterR(tt).J.fF; return [f[0] + 4, f[1] - 30]; }, J = T6.JUG, Hh = 150;
  if (t < J[0]) { const p = foot(J[0]); const u = clamp((t - (J[0] - 0.3)) / 0.3, 0, 1); return [p[0], p[1] - 4 * Hh * u * (1 - u) * 0.5 - (1 - u) * 100]; }
  for (let i = 0; i < J.length - 1; i++) if (t < J[i + 1]) { const a = foot(J[i]), b = foot(J[i + 1]), u = (t - J[i]) / (J[i + 1] - J[i]); return [lerp(a[0], b[0], u), lerp(a[1], b[1], u) - 4 * Hh * u * (1 - u)]; }
  if (t < T6.FLICK) { const a = foot(J[2]), u = (t - J[2]) / (T6.FLICK - J[2]); return [a[0], a[1] - 4 * 60 * u * (1 - u)]; }
  const a = foot(T6.FLICK), u = (t - T6.FLICK); return [a[0] - 40 * u, a[1] - 1400 * u + 900 * u * u]; }
function kickBall(t) { const a = ballRest(), b = WIN(), u = clamp((t - T6.KICK) / (T6.WINDOW - T6.KICK), 0, 1); const p = mix(a, b, u); return [p[0], p[1] - 260 * Math.sin(u * Math.PI) + 26 * Math.sin(u * 30) * Math.sin(u * Math.PI)]; }
function reboundBall(t) { const a = WIN(), f = fighterR(T6.BIKE).J.fF, b = [f[0] + 20, f[1] - 14], u = clamp((t - T6.WINDOW) / (T6.BIKE - T6.WINDOW), 0, 1); const p = mix(a, b, u); return [p[0], p[1] - 600 * Math.sin(u * Math.PI)]; }
const METP = [560, -50];
function trapCoin(t) { const mh = () => { const m = fighterM(T6.TRAP0).J; return add(m.hF, mul(norm(sub(m.hF, m.eF)), 60)); }, ch = fighterR(T6.TRAP).J.Sp;
  if (t < T6.TRAP) { const u = (t - T6.TRAP0) / (T6.TRAP - T6.TRAP0); return mix(mh(), ch, u); }
  const foot = tt => { const f = fighterR(tt).J.fF; return [f[0] + 4, f[1] - 20]; }, TP = T6.TAPS;
  if (t < TP[0]) { const u = (t - T6.TRAP) / (TP[0] - T6.TRAP), a = ch, b = foot(TP[0]); return [lerp(a[0], b[0], u), lerp(a[1], b[1], u * u)]; }
  for (let i = 0; i < 2; i++) if (t < TP[i + 1]) { const a = foot(TP[i]), b = foot(TP[i + 1]), u = (t - TP[i]) / (TP[i + 1] - TP[i]); return [lerp(a[0], b[0], u), lerp(a[1], b[1], u) - 4 * 130 * u * (1 - u)]; }
  const vf = () => { const f = fighterR(T6.VOLLEY).J.fF; return [f[0] + 14, f[1] - 6]; };
  if (t < T6.VOLLEY) { const a = foot(TP[2]), b = vf(), u = (t - TP[2]) / (T6.VOLLEY - TP[2]); return [lerp(a[0], b[0], u), lerp(a[1], b[1], u) - 4 * 120 * u * (1 - u)]; }
  const tgt = canPos(T6.CANNON), u = clamp((t - T6.VOLLEY) / (T6.CANNON - T6.VOLLEY), 0, 1); return mix(vf(), tgt, u); }
const canPos = t => { const m = fighterM(t).J; return mix(m.eF, m.hF, 0.7); };
const muzzle = t => { const m = fighterM(t).J; return add(m.hF, mul(norm(sub(m.hF, m.eF)), 58)); };
const gatTgt = t => fighterR(Math.max(0, t - 0.14)).J.Sp;
const fkick = t => { const f = fighterR(T6.FKICK).J.fF, a = [f[0] + 20, f[1] - 10], b = [455, -150], u = clamp((t - T6.FKICK) / (T6.WALLHIT - T6.FKICK), 0, 1); return mix(a, b, u); };
const signPos = t => { if (t < T6.DROP) return null; const u = clamp((t - T6.DROP) / (T6.SOLD - T6.DROP), 0, 1); return [330, lerp(-1700, 0, EASE.i(u))]; };
const rollBall = t => { const h = fighterR(21.9).J.hF, u = clamp((t - 21.2) / 0.7, 0, 1), e = EASE.o(u); return [lerp(1100, h[0] + 26, e), -24]; };
const beamR0 = t => { const J = fighterR(t).J; return add(handMid(J), [26, 0]); };
const beamM0 = t => { const J = fighterM(t).J; return add(J.hF, mul(norm(sub(J.hF, J.eF)), 18)); };
const CLX = [[29.65, 470], [30.5, 455], [31.0, 335], [31.7, 300], [32.2, 300], [32.42, 505], [32.6, 470], [33.2, 470]];
function clashAt(t) { const x = track(CLX, t), a = beamR0(t), b = beamM0(t), u = clamp((x - a[0]) / (b[0] - a[0]), 0.05, 0.95); return [x, lerp(a[1], b[1], u) + Math.sin(t * 30) * 4]; }
const dogeAt = t => { const u = clamp((t - T6.DOGE) / (T6.END - T6.DOGE), 0, 1); return [lerp(1700, 980, EASE.o(u)), lerp(-2700, -1480, EASE.o(u))]; };
const ptOf = (p, t) => p === 'win' ? WIN() : p === 'cl' ? clashAt(Math.min(t, 33.2)) : p === 'can' ? canPos(T6.CANNON) : p === 'big' ? fighterM(T6.BIG).J.Sp : p;

// ======================= LIGHTS =======================
function lightsAt(t, r, m) {
  const L = []; const A = (p, rgb, I, Rr = 600) => { if (I > 0.01) L.push({ p, rgb, I, R: Rr }); };
  if (t >= T6.KICK && t < T6.WINDOW) A(kickBall(t), GOLD, 1.1, 600);
  if (t >= T6.BIKE && t < T6.METEOR) A(mix(r.J.fF, METP, (t - T6.BIKE) / (T6.METEOR - T6.BIKE)), GOLD, 1.3, 700);
  const ra = raAt(t), ma = maAt(t); A(r.J.Sp, '255,140,40', ra * 0.8, 520); A(m.J.Sp, '70,200,255', ma * 0.7, 520);
  if (t > T6.GAT0 && t < T6.GAT1) A(muzzle(t), '255,220,90', 0.9, 500);
  if (t > 17.55 && t < T6.WALLHIT) A([460, -160], MONEY, 0.9, 600);
  if (t > T6.BEAM && t < T6.DET) { const c = clashAt(t); A(add(c, [-60, 0]), GOLD, 1.5, 900); A(add(c, [60, 0]), MONEY, 1.4, 900); }
  for (const [t0, x, s, , rgb, sp] of FISS) { const ag = t - t0; if (ag > 0) A([x, -10], rgb, 0.5 * s * clamp(1 - (ag - (sp || 0.35)) / 3.5, 0.15, 1) * clamp(ag / 0.2, 0, 1), 520 * s); }
  for (const [t0, p, rgb, s, d] of [[T6.METEOR, METP, '255,200,120', 1.3, 1.0], [T6.DET, 'cl', '255,255,255', 2.0, 0.6], [T6.CRATER, [1000, -60], '255,230,200', 1.8, 1.4], [T6.SIUU, [300, -60], GOLD, 1.6, 1.0], [T6.WALLHIT, [460, -160], MONEY, 1.0, 0.6]]) { const ag = t - t0; if (ag >= 0 && ag < d) A(ptOf(p, t0), rgb, s * 1.6 * Math.pow(1 - ag / d, 2), 700 * s); }
  const tr = truckAt(t); if (tr.show && tr.lights > 0) A([tr.x - 330, -130], '220,240,255', 0.8 * tr.lights, 700);
  if (t > T6.DOGE) A(dogeAt(t), '255,190,60', 1.2 * clamp((t - T6.DOGE) / 0.6, 0, 1), 1400);
  return L;
}
function hitPulse(who, t) { let a = 0; for (const [th, w, key, s] of HITS) { if (w === who) continue; const ag = t - th; if (ag >= 0 && ag < 0.5) a += s * Math.exp(-ag * 9) * Math.cos(ag * 38); } for (const th of IMPACT) { const ag = t - th; if (ag >= 0 && ag < 0.5) a += 0.5 * Math.exp(-ag * 9) * Math.cos(ag * 38); } return clamp(a, -0.6, 0.9); }

// ======================= RENDER =======================
export function render(ctx, tOut) {
  TOUT = tOut; const [t, cam, seg] = o2sx(tOut); CAMTAG = cam; SEGNOW = seg;
  HSK = cam === 'hs' ? (HSAMP[seg.a] || 14) * Math.pow(1 - (tOut - seg.o0) / (seg.o1 - seg.o0), 1.5) : (cam === 'low' || cam === 'pov') ? 10 : 0;
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  if (t < T6.HOOK0) return flashForward(ctx, t);
  if (t < T6.HOOK1) return hook(ctx, (t - T6.HOOK0) * 2.3 / (T6.HOOK1 - T6.HOOK0));
  if (t >= T6.END) return endCard(ctx, 44.45 + (t - T6.END) * 2.2);
  if (t >= T6.ECU0 && t < T6.ECU1) return ecuShot(ctx, t);
  if (t >= T6.SPLIT0 && t < T6.SPLIT1) { splitEyes(ctx, 41.9 + (t - T6.SPLIT0) * 1.1); splitTexts(ctx, t); return; }
  fight(ctx, t);
  if (cam === 'hs' && IFMAP[seg.a]) { const [mode, n] = IFMAP[seg.a], fi = (tOut - seg.o0) * 60; if (fi < n) impactFX(ctx, mode, fi / n, t); }
  texts(ctx, t); grain(ctx, t);
}
function impactFX(ctx, mode, u, t) {
  if (mode === 'spark') { const sp = w2s(CAMNOW, fighterM(T6.BIG).J.Sp); $.sparkGrowth(ctx, sp, u); return; }
  if (mode === 'green') { F.impactFrame(ctx, 'bw'); ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = 'rgb(80,230,110)'; ctx.fillRect(0, 0, W, H); ctx.restore(); return; }
  F.impactFrame(ctx, mode);
}
function fight(ctx, t) {
  const cam = camAt(t), tb = t;
  const S = new DOMMatrix().translate(W / 2, H / 2).rotate(cam.rot * 180 / Math.PI).translate(-W / 2, -H / 2);
  const Mx = S.translate(AX, AY).scale(cam.z, cam.z).translate(-cam.x, -cam.y);
  CAMNOW = { ...cam, S, M: Mx };
  const r = fighterR(tb), m = fighterM(tb);
  const LS = lightsAt(t, r, m);
  const tints = [['255,90,30', track([[23.6, 0], [24.4, 0.75], [27.5, 0.4], [29.6, 0.5], [33.2, 0.6], [34.6, 0.3]], t)], ['60,200,255', track([[27.6, 0], [28.2, 0.5], [33.2, 0.5], [34, 0.1]], t)]];
  const ENV = { decals: DECALS, tints, lights: LS, M: Mx, quake: cam.q * 0.9 + (t > 29.7 && t < 33.2 ? 7 : 0) + (t > 23.6 && t < 25 ? 5 : 0), fires: track([[8.8, 0], [9.4, 0.25], [26.15, 0.3], [26.8, 0.6], [34.3, 0.7], [35, 0.9]], t), dark: t > 37.3 ? 0.08 * clamp((t - 37.3) / 1, 0, 1) : 0, slams: SLAMS }; ENV.blow = blowAt(t);
  skyLayer(ctx, cam, t, S, Mx, ENV, r, m, LS);
  ctx.setTransform(S); ENV.groundOnly = true; drawCity(ctx, cam, t, ENV);
  groundGrade(ctx, Mx, cam, t, r, m);
  ctx.setTransform(Mx);
  const shadow = (x, y, s = 1, a = 1) => { const h = clamp(-(y + 186) / 700, 0, 1); ctx.fillStyle = rg(ctx, x, 12, 0, 120 * s * (1 - h * 0.5), [[0, `rgba(0,0,0,${0.55 * (1 - h) * a})`], [1, 'rgba(0,0,0,0)']]); ctx.save(); ctx.translate(x, 12); ctx.scale(1, 0.16); ctx.translate(-x, -12); ctx.beginPath(); ctx.arc(x, 12, 120 * s * (1 - h * 0.5), 0, TAU); ctx.fill(); ctx.restore(); };
  F.trench(ctx, ballRest()[0], 700, clamp((t - T6.KICK) / 0.9, 0, 1), t - T6.KICK, GOLD, 11);
  if (t > T6.BEAM) { F.trench(ctx, 120, 470, clamp((t - T6.BEAM) / 0.3, 0, 1), t - T6.BEAM, GOLD, 12); }
  for (const [t0, x, s, seed, rgb, sp] of FISS) if (t >= t0) F.fissures(ctx, x, t - t0, s, seed, rgb, 3.5, sp || 0.35, 9);
  for (const [t0, x, s, seed] of CRATERS) if (t >= t0) F.crater(ctx, x, t - t0, s, seed);
  // truck + lightning drift trail
  const tr = truckAt(t); if (tr.show) { shadow(tr.x, 0, 3.2); if (t < 4.0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < 3; i++) F.bolt(ctx, tr.x + 300, -20 - i * 40, tr.x + 1100, -30 - i * 60, i + Math.floor(t * 30) * 3, 4, '80,220,255', '230,255,255', 0.25); ctx.restore(); }
    F.cybertruck(ctx, tr.x, tr.y, TRUCK_S, -1, t, tr); if (t > T6.TRUCK0 && t < T6.TRUCK1 + 0.3) { tireSmoke(ctx, tr, t); for (const wx of [-205, 212]) F.sparks(ctx, tr.x - wx * TRUCK_S, -6, (t - 3) % 0.25, 14, Math.floor(t * 4) + wx, '160,230,255', 900, 900, 0.9); } }
  // auras
  const ra = raAt(t), ma = maAt(t);
  soft(ctx, Mx, (o) => { if (ra > 0) F.aura(o, r.J, t, ra, '255,150,30', 1.15); if (ma > 0) F.aura(o, m.J, t, ma, '70,210,255', 1.15); for (const l of LS) if (l.I > 0.3) glow(o, l.p[0], l.p[1], l.R * 0.6, l.rgb, Math.min(0.5, l.I * 0.18)); });
  if (ra > 0.05) F.flameAura(ctx, r.J, t, ra, 'gold', 1);
  if (ma > 0.05) F.flameAura(ctx, m.J, t, ma * 0.8, 'cyan', 2);
  for (const [t0, x, s, seed, n, mode, rgb, span, dur] of ROCKS) F.rocks(ctx, x, t - t0, s, seed, n, mode, rgb, span || 500, dur || 2.5);
  // cash wall behind/with Musk side
  if (t > T6.WALL0 && t < T6.WALLHIT) $.cashWall(ctx, 460, (t - T6.WALL0) / 0.15, t, 150, 330);
  // ghosts / afterimages: step-over mirage (golden copies), Musk predictive cyan ghosts
  if (t >= 15.55 && t <= 15.85) for (let i = 1; i <= 5; i++) drawGhost(ctx, fighterR(tb - i * 0.035).J, '255,200,80', 0.13 * (1 - i / 6));
  if (t >= 15.8 && t <= 16.7) for (let i = 1; i <= 2; i++) drawGhost(ctx, fighterM(tb + i * 0.08).J, '90,220,255', 0.1);
  if (t >= 33.25 && t <= 33.75) for (let i = 1; i <= 4; i++) drawGhost(ctx, fighterR(tb - i * 0.03).J, '255,150,40', 0.12 * (1 - i / 5));
  for (const [a, b, who, key, rgb] of TRAILS) if (t >= a && t <= b) F.trail(ctx, trailPts(KEY[who], tb, key, 9), 26, rgb);
  // fighters
  shadow(r.S.x, r.S.y); if (t > 3) shadow(m.S.x, m.S.y);
  let rJ = r.J; if (t > 29.65 && t < 33.2) rJ = jitterJ(rJ, t, 2.5); let mJ = m.J; if (t > 29.65 && t < 33.2) mJ = jitterJ(mJ, t + 3, 2.5);
  const hpR = hitPulse('R', t), hpM = hitPulse('M', t), litR = litFor(rJ, LS), litM = litFor(mJ, LS);
  const spinU = clamp((tb - T6.SPIN) / 0.33, 0, 1), rSpin = spinU > 0 && spinU < 1 ? Math.cos(EASE.io(spinU) * TAU) : null;
  const rSt = { ...RS(t), spinX: rSpin, vel: r.S.vel, lag: r.S.lag, ss: r.S.ss, smear: smearOf(fighterR, tb), rim: litR.rim, rimA: litR.rimA, wind: clamp(-r.S.lag[0] * r.S.fc * 0.03, -1, 2.5) + Math.sin(t * 3.1) * 0.12, hsx: 1 + hpR * 0.18, mo: mouthOpen('R', t) };
  const mSt = { ...MS(t), vel: m.S.vel, lag: m.S.lag, ss: m.S.ss, smear: smearOf(fighterM, tb), rim: litM.rim, rimA: litM.rimA, wind: clamp(-m.S.lag[0] * m.S.fc * 0.03, -1, 2.5) + Math.sin(t * 3.3) * 0.12, hsx: 1 + hpM * 0.18, mo: mouthOpen('M', t) };
  const dR = () => litDraw(ctx, Mx, litR, bboxJ(rJ), c => drawFighter(c, rJ, rSt, t)), dM = () => { if (t >= 3.0) litDraw(ctx, Mx, litM, bboxJ(mJ), c => drawFighter(c, mJ, mSt, t)); };
  const mFirst = (t > 8.3 && t < 8.9) || (t > 33.3 && t < 34.0);
  if (mFirst) dM(); dR(); if (!mFirst) dM();
  setShade(MOON.shd); if (window.STOPA) return;
  // ---------- PROPS ----------
  if (t >= 2.0 && t < 3.0) { const b = jugBall(t); F.football(ctx, b[0], b[1], 24, t, 1, 8); }
  if (t >= 4.3 && t < T6.KICK) { const b = ballRest(), g = clamp((t - 5.0) / 0.5, 0, 1); if (g > 0) F.flameBall(ctx, b[0], b[1], 24, t, 0, -1, g); F.football(ctx, b[0], b[1], 24, t, 1, 0); }
  if (t >= T6.KICK && t < T6.WINDOW) { const p = kickBall(t), q = kickBall(t - 0.02); F.fireBall(ctx, p[0], p[1], 34, t, p[0] - q[0], p[1] - q[1]); }
  if (t >= T6.WINDOW && t < T6.BIKE) { const p = reboundBall(t); F.football(ctx, p[0], p[1], 24, t, 1, 14); const ag = t - T6.WINDOW; if (ag < 0.6) { F.glassShards(ctx, WIN()[0], WIN()[1], ag, 21, 26, 0.8); F.impact(ctx, WIN()[0], WIN()[1], ag, 1.0, GOLD, 22); } }
  if (t >= T6.BIKE && t < T6.METEOR + 0.02) { const q = fighterR(T6.BIKE).J.fF, u = clamp((t - T6.BIKE) / (T6.METEOR - T6.BIKE), 0, 1); comet(ctx, mix(q, METP, EASE.i(u)), sub(METP, q), 56, t); }
  if (t > 3.8 && t < 4.4) { const h = m.J.hF, u = (t - 3.85) / 0.5; $.coin(ctx, h[0], h[1] - 18 - 4 * 170 * clamp(u, 0, 1) * (1 - clamp(u, 0, 1)), 12, t * 24); }
  if (t > T6.GAT0 && t < T6.GAT1 + 0.5) { $.coinStream(ctx, muzzle(t), gatTgt(t), t, T6.GAT0, T6.GAT1, 16, 2, 13); $.coinHits(ctx, add(gatTgt(t), [-60, 60]), t, T6.GAT0, T6.GAT1, 16, 2); }
  if (t > T6.TRAP0 && t < T6.CANNON) { const p = trapCoin(t); if (t > T6.VOLLEY) F.fireBall(ctx, p[0], p[1], 22, t, -1, 0); $.coin(ctx, p[0], p[1], 15, t * 20); }
  { const a = t - T6.TRAP; if (a > 0 && a < 0.4) F.impact(ctx, ...fighterR(T6.TRAP).J.Sp, a, 0.35, '255,220,120', 41); }
  { const a = t - T6.CANNON; if (a >= 0 && a < 1.4) { const p = canPos(T6.CANNON); F.impact(ctx, p[0], p[1], a, 1.0, GOLD, 42); F.sparks(ctx, p[0], p[1], a, 30, 43, '255,220,120', 900, 900, 1); $.coinBurst(ctx, p[0], p[1], a, 16, 3, 700, 11); } }
  if (t > 17.6 && t < T6.FKICK) { const f = r.J.fF; F.fireBall(ctx, f[0] + 20, f[1] - 10, 30 * EASE.o(clamp((t - 17.6) / 0.15, 0, 1)), t, 0, 1); }
  if (t >= T6.FKICK && t < T6.WALLHIT) { const p = fkick(t); F.fireBall(ctx, p[0], p[1], 32, t, 1, 0); }
  { const a = t - T6.WALLHIT; if (a >= 0 && a < 2.2) { $.billStorm(ctx, 460, -160, a, 60, 5, 1300, 1.5, 2.2); if (a < 0.8) F.impact(ctx, 460, -160, a, 1.2, MONEY, 44); } }
  if (t > 19.0 && t < T6.DROP) $.contract(ctx, add(m.J.hF, [-24, -10]), 0.9, t, clamp((t - T6.SIGN0) / (T6.SIGN1 - T6.SIGN0), 0, 1));
  { const sp = signPos(t); if (sp && t < 23.62) { const sq = t > T6.SOLD ? 1 + 0.06 * Math.exp(-(t - T6.SOLD) * 12) * Math.cos((t - T6.SOLD) * 50) : 1; $.soldSign(ctx, sp[0] + 60, sp[1], 0.75 * sq, t > T6.SOLD ? -0.06 : 0, t > 23.4 ? 1 : 0, 110); } }
  if (t > T6.SOLD && t < 23.0) $.billsDrift(ctx, t, 330, -400, 1200, 900, 18, 9, 1.2, clamp((t - T6.SOLD) / 0.4, 0, 1) * clamp((23.0 - t) / 0.4, 0, 1));
  $.signBurst(ctx, 390, -200, t - 23.62, 4);
  if (t > 21.2 && t < 23.62) { const b = rollBall(t); F.football(ctx, b[0], b[1], 24, t, 1, 10); }
  if (t > T6.CANDLE0 && t < 29.6) $.candleLine(ctx, add(m.J.hF, [-6, -10]), clamp((t - T6.CANDLE0) / (T6.CANDLE1 - T6.CANDLE0), 0, 1), t, 0.9);
  if (t >= T6.BEAM - 0.1 && t < T6.DET) { const c = clashAt(t), g = EASE.oo(clamp((t - (T6.BEAM - 0.1)) / 0.12, 0, 1)), a = beamR0(t), b = beamM0(t), w = 46 + 6 * Math.sin(t * 18);
    $.toonBeam(ctx, b, mix(b, c, g), w * 0.95, t, '60,220,110', '255,230,90'); $.toonBeam(ctx, a, mix(a, c, g), w, t, '255,120,30', '255,220,90');
    if (g >= 1) { glow(ctx, c[0], c[1], 200, '255,255,255', 0.4); F.rocket(ctx, c[0] + 40, c[1], Math.PI, 0.22, t, 0); F.fireBall(ctx, c[0] - 36, c[1], 40, t, 1, 0); F.football(ctx, c[0] - 36, c[1], 30, t, 1, 20); F.clashWaves(ctx, c[0], c[1], t - T6.BEAM); for (let i = 0; i < 4; i++) F.bolt(ctx, c[0], c[1], c[0] + (hash(i + Math.floor(t * 20)) - 0.5) * 600, c[1] + (hash(i * 5 + Math.floor(t * 20)) - 0.5) * 600, i + Math.floor(t * 30), 4, i % 2 ? '120,255,140' : '255,170,40', '255,255,255');
      F.sparks(ctx, c[0], c[1], (t - T6.BEAM) % 0.5, 30, Math.floor((t - T6.BEAM) * 2) + 90, '255,240,200', 1300, 300, 1.1); } }
  F.bigBoom(ctx, ...clashAt(T6.DET), t - T6.DET, 1.5, '255,240,220', 91, 0.7);
  { const a = t - T6.BIG; if (a >= 0 && a < 1.2) { const p = fighterM(T6.BIG).J.Sp; F.impact(ctx, p[0], p[1], a, 1.8, GOLD, 92); F.sparks(ctx, p[0], p[1], a, 50, 93, '255,220,150', 1500, 700, 1.4); $.billStorm(ctx, p[0], p[1], a, 30, 7, 1100, 1.3, 2); } }
  F.bigBoom(ctx, 1000, -60, t - T6.CRATER, 1.3, '255,230,200', 94, 0.9);
  F.bigBoom(ctx, METP[0], METP[1], t - T6.METEOR, 1.2, '255,200,120', 95, 1.1);
  if (t > 33.25 && t < 33.9) dR();
  if (t > 34.3 && t < 37.4) $.billsDrift(ctx, t, 1000, -350, 900, 800, 12, 11, 1.2, clamp((t - 34.5) / 0.5, 0, 1));
  if (t > 36.2 && t < 36.9) { const a = t - 36.25; if (a > 0 && a < 0.35) { const h = m.J.hF; ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, h[0], h[1] - 20, 60, '255,255,255', 1 - a / 0.35); ctx.restore(); } }
  if (t > 15.6 && t < 16.95) { const h = m.J.Hd; $.hud(ctx, add(h, [-14 * m.S.fc, -2]), 0.55, t, clamp((t - 15.6) / 0.1, 0, 1)); }
  // ---------- HITS ----------
  HITS.forEach(([th, who, key, s, rgb], i) => { const age = t - th; if (age < 0 || age > 1.0) return; const p = KEY[who](th).J[key]; F.impact(ctx, p[0], p[1], age, s, rgb || '255,255,255', i + 1); F.sparks(ctx, p[0], p[1], age, 18, i + 3, rgb || '255,230,200', 900, 600, s); });
  for (const [t0, x, s, rgb] of SLAMS) F.shockwave(ctx, x, 0, t - t0, s, rgb, 0.9);
  if (t > T6.SIUU && t < T6.SIUU + 1.2) { const a = t - T6.SIUU; ctx.save(); ctx.translate(300, -20); ctx.scale(1, 0.3); ctx.strokeStyle = `rgba(255,210,80,${1 - a / 1.2})`; ctx.lineWidth = 40 * (1 - a / 1.2) + 6; ctx.beginPath(); ctx.arc(0, 0, 80 + 2400 * EASE.o(a / 1.2), 0, TAU); ctx.stroke(); ctx.lineWidth = 10; ctx.strokeStyle = `rgba(5,5,10,${0.8 * (1 - a / 1.2)})`; ctx.beginPath(); ctx.arc(0, 0, 60 + 2400 * EASE.o(a / 1.2) + 26, 0, TAU); ctx.stroke(); ctx.restore(); $.billStorm(ctx, 650, -200, a, 30, 13, 1500, 1.3, 1.2); }
  for (const [t0, x, s, seed] of DUSTS) F.dust(ctx, x, 0, t - t0, s, seed);
  for (const [x, t0, t1, s, d] of SMOKES) F.smokeCol(ctx, x, t, t0, t1, s, d);
  F.groundSmoke(ctx, t, GSMOKE, cam);
  if (window.STOPB) return;
  // ---------- SCREEN FX ----------
  ctx.setTransform(S);
  if (t > T6.DOGE) { const p = dogeAt(t), sp = w2s(cam, p); $.dogeMeteor(ctx, sp[0], sp[1], 260 * cam.z, t); }
  if (t > T6.METEOR && t < T6.METEOR + 0.7) fgRocks(ctx, w2s(cam, METP), t - T6.METEOR, 7, '255,180,90');
  if (t > T6.CRATER && t < T6.CRATER + 0.7) fgRocks(ctx, w2s(cam, [1000, -40]), t - T6.CRATER, 17, '255,200,140');
  if (t > 23.6 && t < 25.3) glassRain(ctx, t - 23.6, cam);
  fgRubble(ctx, cam, t);
  for (const [a, b, kk, rgb] of SPEED) if (t >= a && t <= b) F.speedLines(ctx, t, 'radial', kk * (1 - (t - a) / (b - a) * 0.4), rgb);
  for (const [t0, wp, s, rgb, d] of FLARES) { const age = t - t0; if (age < 0 || age > d) continue; const sp = w2s(cam, ptOf(wp, t0)); F.lensFlare(ctx, sp[0], sp[1], s * cam.z, rgb, (1 - age / d)); }
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  for (const [t0, wp, s, d] of RINGS) { const age = t - t0; if (age < 0 || age > d) continue; const sp = w2s(cam, ptOf(wp, t0)); F.distortRing(ctx, sp[0], sp[1], age / d, s * cam.z); }
  if (t > 23.6 && t < 25.4) { const sp = w2s(cam, [300, 0]); F.heatWarp(ctx, sp[1] - 700 * cam.z, sp[1] + 60, 3, t); }
  if (t > T6.BEAM && t < T6.DET) F.heatWarp(ctx, 400, 1500, 2.5, t);
  F.embers(ctx, t, 50, '255,170,60', track([[2, 0.3], [3, 0.1], [8.8, 0.1], [9.2, 0.5], [10.5, 0.15], [23.6, 0.15], [24, 1], [27.5, 0.6], [29.6, 0.8], [33.2, 1], [35, 0.6]], t), 3);
  F.embers(ctx, t, 40, '120,220,255', track([[27.6, 0], [28, 0.7], [33.2, 0.8], [33.8, 0]], t), 7);
  if (window.STOPC) return;
  post(ctx, t, cam, LS, r, m);
}
function post(ctx, t, cam, LS, r, m) {
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  godRays(ctx, cam, LS, t); bloom(ctx, 0.26); grade(ctx, t);
  { let ca = 0; for (const t0 of IMPACT) { const a = t - t0; if (a >= 0 && a < 0.3) ca = Math.max(ca, 1 - a / 0.3); } if (CAMTAG === 'hs') ca = Math.max(ca, 0.6); if (ca > 0.02) chromAb(ctx, 6 * ca); }
  const inIF = CAMTAG === 'hs' && IFMAP[SEGNOW.a] && (TOUT - SEGNOW.o0) * 60 < IFMAP[SEGNOW.a][1];
  for (const [t0, a, d, rgb] of FLASH) { if (t < t0 || t > t0 + d) continue; const u = (t - t0) / d; ctx.fillStyle = `rgba(${rgb || '255,255,255'},${a * (1 - u) * (1 - u) * (inIF ? 0.2 : 1)})`; ctx.fillRect(0, 0, W, H); }
  if (t < 2.2) { ctx.fillStyle = `rgba(255,255,255,${clamp(1 - (t - 2.0) / 0.2, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
  if (t > T6.DOGE) { ctx.fillStyle = `rgba(0,0,10,${0.12 * clamp((t - T6.DOGE) / 0.8, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
  ctx.fillStyle = rg(ctx, W / 2, H / 2, H * 0.38, H * 0.75, [[0, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,12,.5)']]); ctx.fillRect(0, 0, W, H);
  if (t > T6.END - 0.12) { ctx.fillStyle = `rgba(0,0,0,${clamp((t - (T6.END - 0.12)) / 0.12, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
}
function texts(ctx, t) {
  const Y = 360, S = (txt, t0, dur, col, gc, size = 120, y = Y) => F.shout(ctx, null, txt, W / 2, y, t - t0, dur, col, gc, size), Cp = (txt, t0, t1, col) => F.caption(ctx, txt, 1500, t - t0, t1 - t0, col);
  Cp('THE GOAT', 2.05, 2.95, '#ffd34a'); Cp('THE BILLIONAIRE', 3.15, 4.45, '#9fe8ff');
  S('KNUCKLEBALL!', 5.3, 1.15, '#fff1b8', 'rgba(255,170,40,1)'); Cp('...not again.', 6.65, 7.2, '#e0f6ff');
  S('BICYCLE METEOR!', 7.85, 1.0, '#ffe6b0', 'rgba(255,150,40,1)');
  S('GOLD-COIN GATLING!', 11.55, 1.25, '#fff4b0', 'rgba(255,200,40,1)'); Cp('CHEST CONTROL.', 13.95, 14.95, '#ffd34a');
  S('CASH SHIELD!', 17.55, 1.0, '#e6ffd8', 'rgba(70,230,110,1)');
  S('SOLD!', 19.92, 1.0, '#ffffff', 'rgba(230,40,50,1)', 230); Cp('PROPERTY OF ELON', 20.25, 21.4, '#b8ffc0');
  S('CR7 MODE', 23.85, 1.4, '#ffffff', 'rgba(255,80,40,1)', 150);
  F.shout(ctx, null, 'SIUUU!!!', W / 2, 340, t - 26.1, 1.0, '#fff4c8', 'rgba(255,170,40,1)', 210);
  Cp('To the moon.', 28.3, 29.0, '#b8ffc0');
  S('STOCK-CHART BEAM', 29.55, 0.95, '#e6ffd8', 'rgba(70,230,110,1)', 100, 330); S('SETE SUPERNOVA', 29.62, 0.88, '#fff1b8', 'rgba(255,120,30,1)', 100, 1440);
}
function splitTexts(ctx, t) { F.shout(ctx, null, 'FINAL CLASH', W / 2, 960, t - 29.05, 0.45, '#ffffff', 'rgba(255,255,255,1)', 130); }
function ecuShot(ctx, t) { // low point -> ECU of Ronaldo's eye opening gold, whisper "Concentra."
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  const u = (t - T6.ECU0) / (T6.ECU1 - T6.ECU0), b = Math.max(Math.exp(-Math.max(0, t - 22.2) * 9), t > 22.6 ? Math.exp(-(t - 22.6) * 9) : 0), z = 4.6 * (1 + u * 0.12 + b * 0.02);
  const open = clamp((t - 22.75) / 0.25, 0, 1), crash = t > 23.2 ? 1 + EASE.oo(clamp((t - 23.2) / 0.1, 0, 1)) * 0.5 : 1;
  ctx.save(); ctx.translate(540 - 42 * z * crash, 980); ctx.scale(z * crash, z * crash); ronaldoHead(ctx, { expr: open > 0.5 ? 'angry' : 'pain', eyeGlow: open, dmg: 0.8, noBlink: true, wind: 0.2 }, t); ctx.restore();
  ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = rg(ctx, 540, 960, 60, 640, [[0, 'rgba(255,255,255,1)'], [0.4, 'rgba(70,45,35,1)'], [1, 'rgba(0,0,0,1)']]); ctx.fillRect(0, 0, W, H); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, 660); ctx.fillRect(0, 1260, W, H); ctx.restore();
  if (open > 0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; glow(ctx, 540, 975, 300, '255,170,40', 0.5 * open); ctx.restore(); }
  ctx.fillStyle = `rgba(120,0,0,${0.22 * b})`; ctx.fillRect(0, 0, W, H);
  F.caption(ctx, 'Concentra.', 1500, t - 22.6, 0.85, '#ffd34a'); grain(ctx, t);
}
function flashForward(ctx, t) { // 0.6 s cold open: the beam clash, starburst impact frame at 0.3
  CAMTAG = 'ffw'; fight(ctx, 32.25 + t * 0.3); ctx.setTransform(1, 0, 0, 1, 0, 0);
  if (t > 0.28 && t < 0.38) { F.impactFrame(ctx, 'inv'); $.starburst(ctx, [540, 900], t, '0,0,0', 0.8); }
  if (t < 0.03) { ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H); }
  if (t > 0.5) { ctx.fillStyle = `rgba(255,255,255,${clamp((t - 0.5) / 0.1, 0, 1)})`; ctx.fillRect(0, 0, W, H); }
  grain(ctx, t);
}
const GRADE = [[0, [120, 140, 200, 0.0]], [2.0, [90, 120, 200, 0.16]], [5.0, [255, 160, 80, 0.16]], [9.5, [255, 160, 80, 0.16]], [10.0, [40, 170, 220, 0.2]], [17.4, [40, 200, 160, 0.18]], [19.0, [60, 220, 120, 0.2]], [20.5, [120, 130, 160, 0.2]], [23.5, [255, 90, 40, 0.28]], [27.4, [255, 90, 40, 0.24]], [27.6, [40, 200, 255, 0.22]], [29.6, [210, 170, 120, 0.18]], [33.2, [210, 170, 120, 0.18]], [34.5, [140, 140, 170, 0.2]], [37.3, [255, 170, 60, 0.22]]];
const DESAT = [[0, 0], [20.4, 0], [20.6, 0.6], [22.05, 0.6], [22.1, 0], [32.5, 0], [32.55, 0.5], [33.18, 0.5], [33.2, 0]];
const blowAt = t => track([[0, 0], [8.7, 0], [8.85, 0.15], [23.5, 0.15], [23.7, 0.75], [33.2, 0.8], [33.3, 1]], t);
export function init() { initBG(); }
export const DBG = { fighterR, fighterM, truckAt, camAt, clashAt, TL };
