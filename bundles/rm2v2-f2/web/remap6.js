// v8 edit decision list: story time -> output time. HARD hitstops (whole world freezes; camera shake keeps running in
// output time), SLOW-MO ramps into contacts (speed < 1), and replay segments (repeat cut of the big hit).
// FREEZES: [story t, frames @60]. SLOWS: [a, b, speed] (must not contain a freeze strictly inside). REPEATS: after the freeze at t.
// KEEP IN SYNC WITH remap6.py
export const FREEZES = [[2.7, 5], [2.98, 4], [3.4, 6], [4.6, 6], [5.5, 8], [6.7, 9], [9.35, 12], [11.15, 4], [11.4, 4], [11.65, 6], [13.55, 8], [17.8, 8], [20.0, 12], [24.3, 9], [25.7, 8], [29.7, 6], [30.85, 4], [31.35, 22], [31.9, 8]];
export const SLOWS = [[6.55, 6.7, 0.4], [9.15, 9.35, 0.35], [17.62, 17.8, 0.4], [24.12, 24.3, 0.4], [31.12, 31.35, 0.3]];
export const REPEATS = { 31.35: [[31.1, 31.38, 0.55, 'low'], [31.2, 31.38, 0.45, 'pov']] };
export const STORY_END = 36.8;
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
