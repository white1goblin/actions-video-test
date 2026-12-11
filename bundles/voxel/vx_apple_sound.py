# Soundtrack for "The Last Golden Apple" (90 s, frames @ 24 fps). Wordless: music + effects.
import numpy as np, wave, sys
SR = 44100; D = 90.0; N = int(SR * D); t = np.arange(N) / SR
rng = np.random.default_rng(9)
a = np.zeros(N)
def F(f): return f / 24.0
def env(n, att, dec):
    e = np.ones(n); k = min(att, n); e[:k] = np.linspace(0, 1, k); return e * np.exp(-np.arange(n) / max(dec, 1))
def put(sig, at, g=1.0):
    i = int(at * SR); j = min(N, i + len(sig))
    if i < N: a[i:j] += g * sig[:j - i]
def tone(freq, dur, kind="sq", dec=0.25):
    n = int(dur * SR); tt = np.arange(n) / SR
    ph = 2 * np.pi * freq * tt
    s = np.sign(np.sin(ph)) * 0.5 if kind == "sq" else (2 * np.abs(2 * (freq * tt % 1) - 1) - 1 if kind == "tri" else np.sin(ph))
    return s * env(n, 60, dec * SR)
def noise(dur, smooth=1, dec=0.2):
    n = int(dur * SR); s = rng.standard_normal(n)
    if smooth > 1: s = np.convolve(s, np.ones(smooth) / smooth, "same")
    return s * env(n, 30, dec * SR)
def sweep(f0, f1, dur, g=1.0, kind="sq"):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = np.linspace(f0, f1, n); ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sign(np.sin(ph)) * 0.5 if kind == "sq" else np.sin(ph)
    return g * s * env(n, 100, dur * SR * 0.6)
NOTE = {n: 440 * 2 ** ((i - 9) / 12) for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}
def nf(s):
    o = int(s[-1]); return NOTE[s[:-1]] * 2 ** (o - 4)
def melody(seq, start, beat, kind="sq", g=0.08, dec=0.25):
    tt = start
    for n, d in seq:
        if n != "-": put(tone(nf(n), d * beat + 0.05, kind, dec), tt, g)
        tt += d * beat
    return tt

# --- music beds
B = 0.25  # 120 bpm eighths
happy = [("C5", 1), ("E5", 1), ("G5", 1), ("E5", 1), ("F5", 1), ("A5", 1), ("G5", 2), ("E5", 1), ("D5", 1), ("C5", 1), ("D5", 1), ("E5", 2), ("-", 2)]
tt = 0.0
while tt < F(150) - 4: tt = melody(happy, tt, B, "sq", 0.05)
for k in range(int(F(150) / (B * 4))):
    put(tone(nf(["C3", "F3", "G3", "C3"][k % 4]), B * 3.6, "tri", 0.5), k * B * 4, 0.10)
# tug: fast tense ostinato
for k in range(int((F(300) - F(151)) / 0.125)):
    put(tone(nf(["A3", "A3", "C4", "A3", "D#4", "A3", "C4", "B3"][k % 8]), 0.12, "sq", 0.08), F(151) + k * 0.125, 0.05)
# sad: slow minor
sad = [("A4", 3), ("G4", 1), ("F4", 3), ("E4", 1), ("D4", 4), ("E4", 2), ("F4", 2), ("E4", 6)]
melody(sad, F(335), 0.32, "tri", 0.10, 0.9)
melody([("A2", 8), ("F2", 8), ("D2", 8), ("E2", 8)], F(335), 0.32, "sin", 0.12, 2.0)
# night sneaky bass (prank sections)
for k in range(int((F(1140) - F(761)) / 0.5)):
    put(tone(nf(["E2", "G2", "A2", "G2"][k % 4]), 0.18, "tri", 0.1), F(761) + k * 0.5, 0.10)
# danger + chase: driving minor
for k in range(int((F(1860) - F(1471)) / 0.125)):
    put(tone(nf(["E3", "E3", "G3", "E3", "A3", "E3", "B3", "A#3"][k % 8]), 0.11, "sq", 0.06), F(1471) + k * 0.125, 0.05)
    if k % 4 == 0: put(noise(0.08, 3, 0.03), F(1471) + k * 0.125, 0.12)
# dawn: warm, same theme slower
tt = F(1865)
while tt < F(2135): tt = melody(happy, tt, 0.33, "tri", 0.08, 0.5)

# --- effects
def step(at, g=0.12): put(noise(0.07, 20, 0.03), at, g)
for f in range(4, 95, 8): step(F(f))
for f in range(16, 99, 8): step(F(f))
put(sweep(900, 1800, 0.12), F(118), 0.10); put(sweep(900, 1800, 0.12), F(119), 0.08)       # "!" pops
for f in range(160, 266, 20): put(sweep(220, 160, 0.15, kind="sin"), F(f), 0.25)           # strain grunts
put(noise(0.25, 2, 0.1), F(272), 0.4)                                                        # slip
put(sweep(700, 200, 0.7), F(285), 0.10)                                                      # falling yelp
put(noise(1.4, 40, 0.6), F(304), 0.6); put(noise(2.5, 8, 1.2) * 0.3, F(305), 0.5)            # splash + sizzle
for f in range(340, 420, 11): put(tone(120 + rng.random() * 60, 0.1, "sin", 0.05), F(f), 0.25)  # bubbles
for f in range(445, 560, 30): put(sweep(500, 380, 0.4, kind="sin"), F(f), 0.08)              # sobs
for f in (600, 604, 608, 612): put(noise(0.05, 10, 0.02), F(f), 0.35)                        # taps
put(sweep(900, 1800, 0.12), F(614), 0.12)
for f in range(600, 640, 6): put(sweep(600, 500, 0.08), F(f), 0.06)                          # laugh
for f in range(646, 700, 12): put(noise(0.09, 30, 0.04), F(f), 0.4)                         # stomps
put(sweep(900, 1800, 0.12), F(856), 0.12); put(sweep(400, 1400, 0.6), F(858), 0.10)          # boy scream
for f in range(879, 900, 5): step(F(f), 0.15)
put(noise(0.5, 50, 0.2), F(920), 0.5)                                                        # fake creeper thud
for f in range(932, 960, 5): put(sweep(800, 650, 0.07), F(f), 0.06)
put(noise(0.4, 6, 0.3), F(1016), 0.25); put(sweep(1500, 500, 0.6, kind="sin"), F(1018), 0.18)   # drop whoosh
put(sweep(300, 120, 1.2, kind="sin"), F(1024), 0.3)                                             # ghast moan
put(sweep(500, 1600, 0.7), F(1024), 0.10)                                                       # girl scream
for f in range(1086, 1126, 6): put(sweep(600, 500, 0.08), F(f), 0.06)
for f in range(1232, 1258, 8): put(noise(0.05, 10, 0.02), F(f), 0.4)                            # knocks
put(noise(2.5, 1, 1.5) * np.linspace(0.2, 1, int(2.5 * SR)), F(1320), 0.18)                      # hiss
n = int(3.5 * SR); tt2 = np.arange(n) / SR
boom = (0.8 * np.sin(2 * np.pi * 45 * tt2) * np.exp(-tt2 * 1.8) + noise(3.5, 12, 0.7))
put(boom, F(1386), 0.8); put(boom, F(1776), 0.9)
put(sweep(900, 1800, 0.12), F(1500), 0.12)
for f in range(1561, 1860, 6): put(noise(0.03, 4, 0.01), F(f), 0.15)                           # rails
put(noise(1.0, 2, 0.3) * 0.5, F(1692), 0.12)                                                    # fuse
for f in range(1880, 2040, 40): put(sweep(2400, 3200, 0.12, kind="sin"), F(f), 0.05)           # birds
put(tone(1600, 0.15, "sin", 0.1), F(1998), 0.08)
for f in (2050, 2062, 2076): put(sweep(300, 200, 0.18), F(f), 0.15)                            # oinks
put(noise(0.12, 4, 0.05), F(2078), 0.3)                                                         # chomp
put(sweep(600, 900, 0.25), F(2084), 0.08)
for f in range(2114, 2150, 6): put(sweep(650, 520, 0.08), F(f), 0.06); put(sweep(500, 420, 0.08), F(f + 3), 0.05)

a[int(88.5 * SR):] *= np.linspace(1, 0, N - int(88.5 * SR))
a = np.tanh(a * 1.2); a = a / max(1e-6, np.abs(a).max()) * 0.85
st = (np.stack([a, a], 1) * 32767).astype(np.int16)
w = wave.open(sys.argv[1], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes()); w.close()
