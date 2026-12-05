// v8 edit decision list: story time -> output time. HARD hitstops (whole world freezes; camera shake keeps running in
// output time), SLOW-MO ramps into contacts (speed < 1), and replay segments (repeat cut of the big hit).
// FREEZES: [story t, frames @60]. SLOWS: [a, b, speed] (must not contain a freeze strictly inside). REPEATS: after the freeze at t.
// KEEP IN SYNC WITH remap6.py
export const FREEZES = [[5.4, 9], [6.45, 4], [6.75, 4], [7.05, 4], [7.35, 7], [9.15, 6], [11.05, 8], [12.3, 7], [12.55, 5], [15.6, 10], [17.0, 5], [17.65, 6], [18.9, 9], [24.6, 10], [26.6, 6], [30.85, 22], [32.2, 6]];
export const SLOWS = [[5.3, 5.4, 0.4], [30.6, 30.85, 0.3]];
export const REPEATS = { 30.85: [[30.62, 30.87, 0.5, 'low']] };
export const STORY_END = 39.0;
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
