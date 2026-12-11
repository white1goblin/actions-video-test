# Simple soundtrack for the 30 s voxel clip: low drone, soft steps, glass crack at frame 545, groans, lantern buzz, final hit.
import numpy as np, wave, sys
SR = 44100; D = 30.0; N = int(SR * D); t = np.arange(N) / SR
rng = np.random.default_rng(3)
a = 0.10 * np.sin(2 * np.pi * 43 * t) + 0.06 * np.sin(2 * np.pi * 64.5 * t + 0.4 * np.sin(2 * np.pi * 0.11 * t))
noise = rng.standard_normal(N); lp = np.convolve(noise, np.ones(400) / 400, "same")
a += 0.25 * lp
def env(n, att, dec): e = np.ones(n); k = min(att, n); e[:k] = np.linspace(0, 1, k); e *= np.exp(-np.arange(n) / max(dec, 1)); return e
def put(sig, at):
    i = int(at * SR); j = min(N, i + len(sig)); a[i:j] += sig[:j - i]
def step(at, g=0.25):
    n = int(0.12 * SR); s = rng.standard_normal(n); s = np.convolve(s, np.ones(30) / 30, "same"); put(g * s * env(n, 40, 900), at)
for f in list(range(16, 241, 30)) + list(range(497, 546, 30)): step(f / 24.0)
# glass crack
n = int(0.9 * SR); s = rng.standard_normal(n) * env(n, 10, 2500); tt = np.arange(n) / SR
for fr in (2900, 4100, 5300, 6800): s += 0.4 * np.sin(2 * np.pi * fr * tt) * np.exp(-tt * 9)
put(0.7 * s, 545 / 24.0)
# groans after the heads snap
for k, at in enumerate((565 / 24.0, 572 / 24.0, 581 / 24.0)):
    n = int(1.6 * SR); tt = np.arange(n) / SR; f0 = 85 + 12 * k
    g = np.sin(2 * np.pi * (f0 * tt - 6 * tt ** 2)) * (1 + 0.5 * np.sin(2 * np.pi * 7 * tt))
    g = np.tanh(2.5 * g) * np.minimum(1, tt * 4) * np.exp(-tt * 1.3)
    put(0.22 * g, at)
# lantern buzz/flicker and the final low hit
n = int(2.2 * SR); tt = np.arange(n) / SR
put(0.08 * np.sign(np.sin(2 * np.pi * 120 * tt)) * (rng.random(n) > 0.5) * np.exp(-tt * 0.8), 650 / 24.0)
n = int(2.5 * SR); tt = np.arange(n) / SR
put(0.6 * np.sin(2 * np.pi * 38 * tt) * np.exp(-tt * 1.6), 700 / 24.0)
a[int(29.0 * SR):] *= np.linspace(1, 0, N - int(29.0 * SR))
a = a / max(1e-6, np.abs(a).max()) * 0.85
st = np.stack([a, a], 1); st = (st * 32767).astype(np.int16)
w = wave.open(sys.argv[1], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes()); w.close()
