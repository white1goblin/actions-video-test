// v6 edit decision list: story time -> output time with HARD hitstops (whole world freezes; camera shake keeps
// running in output time) and replay segments (repeat cut of the big hit from other angles).
// FREEZES: [story t, frames @60]. REPEATS: after the freeze at t: [[a, b, speed, camTag], ...]
export const FREEZES = [[5.5, 6], [10.0, 4], [10.25, 4], [10.5, 6], [12.6, 9], [14.0, 12], [19.5, 7], [21.9, 8], [22.9, 9], [23.6, 4], [23.85, 4], [24.5, 5], [29.85, 4], [30.35, 22], [31.0, 8]];
export const REPEATS = { 30.35: [[30.1, 30.38, 0.55, 'low'], [30.2, 30.38, 0.45, 'pov']] };
export const STORY_END = 37.0;
export const SEGS = (() => { const S = []; let cur = 0, o = 0; const push = (a, b, sp, dur, cam, rep) => { S.push({ a, b, sp, o0: o, o1: o + dur, cam, rep }); o += dur; };
  for (const [t, f] of FREEZES) { push(cur, t, 1, t - cur, null, false); push(t, t, 0, f / 60, 'hs', false);
    for (const [a, b, sp, cam] of (REPEATS[t] || [])) push(a, b, sp, (b - a) / sp, cam, true); cur = t; }
  push(cur, STORY_END, 1, STORY_END - cur, null, false); return S; })();
export const OUT_TOTAL = SEGS[SEGS.length - 1].o1;
export function o2sx(to) { for (const s of SEGS) if (to < s.o1) { const u = Math.max(0, to - s.o0); return [s.sp ? s.a + u * s.sp : s.a, s.cam, s]; } const L = SEGS[SEGS.length - 1]; return [L.b, null, L]; }
export const o2s = to => o2sx(to)[0];
export function s2o(ts) { for (const s of SEGS) { if (s.rep || !s.sp) continue; if (ts >= s.a && ts <= s.b) return s.o0 + (ts - s.a) / s.sp; } return OUT_TOTAL - (STORY_END - ts); }
export const SEG_BOUNDS = SEGS.map(s => s.o0).concat([OUT_TOTAL]);
