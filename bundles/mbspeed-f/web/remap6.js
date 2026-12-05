// v8 edit decision list: story time -> output time. HARD hitstops (whole world freezes; camera shake keeps running in
// output time), SLOW-MO ramps into contacts (speed < 1), and replay segments (repeat cut of the big hit).
// FREEZES: [story t, frames @60]. SLOWS: [a, b, speed] (must not contain a freeze strictly inside). REPEATS: after the freeze at t.
// KEEP IN SYNC WITH remap6.py
export const FREEZES = [[0.55, 9], [3.12, 4], [3.55, 6], [3.8, 4], [4.28, 10], [7.72, 8], [11.62, 5], [13.68, 8], [15.7, 10], [17.88, 6], [19.75, 12], [23.6, 10], [27.5, 4], [27.68, 4], [27.85, 7], [30.35, 8], [31.9, 22], [32.4, 6], [35.15, 5]];
export const SLOWS = [[4.18, 4.28, 0.4], [19.6, 19.75, 0.4], [23.45, 23.6, 0.4], [31.42, 31.6, 0.3]];
export const REPEATS = { 31.9: [[31.62, 31.92, 0.55, 'low']] };
export const STORY_END = 40.8;
export const SEGS = (() => { const S = []; let cur = 0, o = 0; const push = (a, b, sp, dur, cam, rep) => { if (dur <= 0 && sp) return; S.push({ a, b, sp, o0: o, o1: o + dur, cam, rep }); o += dur; };
  const EV = [...FREEZES.map(([t, f]) => ({ t, f })), ...SLOWS.map(([a, b, sp]) => ({ t: a, b, sp }))].sort((p, q) => p.t - q.t || (p.f ? 1 : -1));
  for (const e of EV) { if (e.f != null) { push(cur, e.t, 1, e.t - cur, null, false); push(e.t, e.t, 0, e.f / 60, 'hs', false);
      for (const [a, b, sp, cam] of (REPEATS[e.t] || [])) push(a, b, sp, (b - a) / sp, cam, true); cur = e.t; }
    else { push(cur, e.t, 1, e.t - cur, null, false); push(e.t, e.b, e.sp, (e.b - e.t) / e.sp, null, false); cur = e.b; } }
  push(cur, STORY_END, 1, STORY_END - cur, null, false); return S; })();
export const OUT_TOTAL = SEGS[SEGS.length - 1].o1;
export function o2sx(to) { for (const s of SEGS) if (to < s.o1) { const u = Math.max(0, to - s.o0); return [s.sp ? s.a + u * s.sp : s.a, s.cam, s]; } const L = SEGS[SEGS.length - 1]; return [L.b, null, L]; }
export const o2s = to => o2sx(to)[0];
export function s2o(ts) { for (const s of SEGS) { if (s.rep || !s.sp) continue; if (ts >= s.a && ts <= s.b) return s.o0 + (ts - s.a) / s.sp; } return OUT_TOTAL - (STORY_END - ts); }
export const SEG_BOUNDS = SEGS.map(s => s.o0).concat([OUT_TOTAL]);
