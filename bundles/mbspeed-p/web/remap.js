// smooth story-time remap: breathing holds. Each hold [a,b] (story s) gets d extra output seconds;
// story speed eases down inside the hold and back to 1x at its edges (cubic hermite, slope continuous).
export const HOLDS = [[5.75, 6.35, 0.3], [7.85, 8.22, 0.35], [10.4, 10.84, 0.3], [21.0, 21.33, 0.45], [23.9, 24.75, 0.4]];
export const STORY_DUR = 52.5;
export const OUT_TOTAL = STORY_DUR + HOLDS.reduce((s, h) => s + h[2], 0);
const g = (u, r) => { const u2 = u * u, u3 = u2 * u; return (-2 * u3 + 3 * u2) + r * ((u3 - 2 * u2 + u) + (u3 - u2)); };
export function o2s(to) {
  let off = 0;
  for (const [a, b, d] of HOLDS) {
    const A = a + off, L = b - a, LO = L + d;
    if (to < A) return to - off;
    if (to < A + LO) { const u = (to - A) / LO; return a + L * g(u, LO / L); }
    off += d;
  }
  return to - off;
}
export function s2o(ts) {
  let off = 0;
  for (const [a, b, d] of HOLDS) {
    const A = a + off, L = b - a, LO = L + d;
    if (ts < a) return ts + off;
    if (ts < b) { let lo = 0, hi = 1; const tgt = (ts - a) / L; for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (g(m, LO / L) < tgt) lo = m; else hi = m; } return A + LO * (lo + hi) / 2; }
    off += d;
  }
  return ts + off;
}
