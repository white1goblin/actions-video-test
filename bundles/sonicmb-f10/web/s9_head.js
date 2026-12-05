// ===== sonicmb story: MrBeast vs Sonic =====
import { ssPatch } from './core.js';
import { o2sx, s2o, OUT_TOTAL, SEG_BOUNDS, SEGS } from './remap6.js';
let TOUT = 0, CAMTAG = null, SEGNOW = null;
import { W, H, TAU, clamp, lerp, sstep, hash, rng, EASE, track, step, rg, lg, glow, INK, add, mix, sub, mul, norm, noise1, win, springLag } from './core.js';
import { prep, sampleK, solve, drawFighter, drawGhost, ronaldoHead, muskHead, SK, POSES, PKEYS, unP, groundHip, setShade } from './char.js';
import { initBG, drawCity, AX, AY } from './bg.js';
import * as F from './fx.js';
import * as $ from './money6.js';
import * as Q from './mb8.js';
export const OUT_DUR = OUT_TOTAL;
export const SS = +((typeof location !== 'undefined' && new URLSearchParams(location.search).get('ss')) || 2);
import { anyHead6, metaLogo } from './fig6.js';
import * as SN from './sonic9.js';
