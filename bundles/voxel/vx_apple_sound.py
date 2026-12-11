# Soundtrack for "The Last Golden Apple" (90 s, frames @ 24 fps). Wordless: music + effects.
import numpy as np, wave, sys
SR = 44100; D = 180.0; N = int(SR * D); t = np.arange(N) / SR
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

def O(f):  # old 90 s frame -> new 180 s frame
    if f <= 1140: return f + 360
    if f <= 1860: return f + 1080
    return f + 1560
def G(f): return F(O(f))
B = 0.25
happy = [("C5", 1), ("E5", 1), ("G5", 1), ("E5", 1), ("F5", 1), ("A5", 1), ("G5", 2), ("E5", 1), ("D5", 1), ("C5", 1), ("D5", 1), ("E5", 2), ("-", 2)]
def ost(f0, f1, notes, step=0.125, g=0.05, drum=False):
    for k in range(int((F(f1) - F(f0)) / step)):
        put(tone(nf(notes[k % len(notes)]), step * 0.9, "sq", 0.08), F(f0) + k * step, g)
        if drum and k % 4 == 0: put(noise(0.08, 3, 0.03), F(f0) + k * step, 0.12)
def bass(f0, f1, notes, step=0.5, g=0.10):
    for k in range(int((F(f1) - F(f0)) / step)): put(tone(nf(notes[k % len(notes)]), 0.18, "tri", 0.1), F(f0) + k * step, g)
# ---- music
tt = 0.0
while tt < F(150) - 4: tt = melody(happy, tt, B, "sq", 0.05)
for k in range(int(F(150) / (B * 4))): put(tone(nf(["C3", "F3", "G3", "C3"][k % 4]), B * 3.6, "tri", 0.5), k * B * 4, 0.10)
ost(281, 400, ["C4", "E4", "G4", "C5", "G4", "E4", "D4", "F4"], 0.125, 0.05, drum=True)        # race
ost(401, 670, ["A3", "A3", "C4", "A3", "D#4", "A3", "C4", "B3"], 0.125, 0.05)                    # stare-down + tug
melody([("A4", 3), ("G4", 1), ("F4", 3), ("E4", 1), ("D4", 4), ("E4", 2), ("F4", 2), ("E4", 6)], F(695), 0.32, "tri", 0.10, 0.9)
melody([("A2", 8), ("F2", 8), ("D2", 8), ("E2", 8)], F(695), 0.32, "sin", 0.12, 2.0)
tt = F(935)
while tt < F(1060): tt = melody(happy, tt, 0.2, "sq", 0.04)
bass(1121, 2220, ["E2", "G2", "A2", "G2"])                                                       # pranks at night
ost(2551, 3420, ["E3", "E3", "G3", "E3", "A3", "E3", "B3", "A#3"], 0.125, 0.05, drum=True)        # danger + chase
tt = F(3425)
while tt < F(3880): tt = melody(happy, tt, 0.33, "tri", 0.08, 0.5)
ost(3900, 4240, ["C4", "E4", "G4", "C5", "G4", "E4", "D4", "F4"], 0.125, 0.045, drum=True)       # pig chase
melody([("C5", 2), ("E5", 2), ("G5", 4), ("C6", 8)], F(4280), 0.18, "sq", 0.06, 0.4)
# ---- effects
def step(at, g=0.12): put(noise(0.07, 20, 0.03), at, g)
for f in range(5, 92, 23): put(sweep(2400, 3200, 0.12, kind="sin"), F(f), 0.04)                  # birds
for f in range(91, 150, 9): put(tone(2000 + 300 * ((f // 9) % 3), 0.15, "sin", 0.1), F(f), 0.05) # apple shimmer
put(sweep(900, 1800, 0.12), F(166), 0.12); put(sweep(900, 1800, 0.12), F(229), 0.12)
for f in range(281, 400, 5): step(F(f), 0.14)
put(sweep(300, 900, 0.3), F(362), 0.08); put(sweep(300, 900, 0.3), F(378), 0.08)                  # hops
put(noise(0.6, 4, 0.3), F(380), 0.15)                                                              # lava hiss under the jump
put(noise(0.12, 30, 0.05), F(401), 0.4)                                                            # slam on the counter
for f in (450, 486): put(sweep(300, 200, 0.18), F(f), 0.15)                                        # oinks
put(sweep(900, 1800, 0.12), F(492), 0.08)
for f in range(160, 266, 20): put(sweep(220, 160, 0.15, kind="sin"), G(f), 0.25)
put(noise(0.25, 2, 0.1), G(272), 0.4); put(sweep(700, 200, 0.7), G(285), 0.10)
put(noise(1.4, 40, 0.6), G(304), 0.6); put(noise(2.5, 8, 1.2) * 0.3, G(305), 0.5)
for f in range(340, 420, 11): put(tone(120 + rng.random() * 60, 0.1, "sin", 0.05), G(f), 0.25)
for f in range(445, 560, 30): put(sweep(500, 380, 0.4, kind="sin"), G(f), 0.08)
for f in (600, 604, 608, 612): put(noise(0.05, 10, 0.02), G(f), 0.35)
put(sweep(900, 1800, 0.12), G(614), 0.12)
for f in range(600, 640, 6): put(sweep(600, 500, 0.08), G(f), 0.06)
for f in range(646, 700, 12): put(noise(0.09, 30, 0.04), G(f), 0.4)
put(sweep(900, 1800, 0.12), G(856), 0.12); put(sweep(400, 1400, 0.6), G(858), 0.10)
for f in range(879, 900, 5): step(G(f), 0.15)
put(noise(0.5, 50, 0.2), G(920), 0.5)
for f in range(932, 960, 5): put(sweep(800, 650, 0.07), G(f), 0.06)
put(noise(0.4, 6, 0.3), G(1016), 0.25); put(sweep(1500, 500, 0.6, kind="sin"), G(1018), 0.18)
put(sweep(300, 120, 1.2, kind="sin"), G(1024), 0.3); put(sweep(500, 1600, 0.7), G(1024), 0.10)
for f in range(1086, 1126, 6): put(sweep(600, 500, 0.08), G(f), 0.06)
# prank 3
for f in range(1503, 1540, 10): step(F(f), 0.06)
put(sweep(900, 1800, 0.12), F(1618), 0.06)
put(noise(0.04, 2, 0.01), F(1677), 0.5)                                                            # click
for k in range(6): put(noise(0.12, 30, 0.05), F(1690 + k * 2), 0.35)                              # sand thuds
for f in range(1796, 1832, 6): put(sweep(800, 650, 0.07), F(f), 0.06)
for f in range(1834, 1846, 3): put(noise(0.05, 10, 0.02), F(f), 0.25)
# prank 4
put(noise(0.1, 20, 0.04), F(1900), 0.3)
for f in range(1906, 1930, 6): put(sweep(600, 500, 0.08), F(f), 0.06)
for f in range(1958, 2008, 8): put(sweep(500, 900, 0.06, kind="sin"), F(f), 0.05)                  # tosses
put(noise(0.4, 20, 0.2), F(2010), 0.4); put(sweep(1200, 300, 0.4), F(2011), 0.10)                  # drop
put(noise(0.05, 10, 0.02), F(2030), 0.35)                                                          # apple bonk
for f in range(2060, 2098, 6): put(sweep(600, 500, 0.08), G(0) * 0 + F(f), 0.06)
for f in range(2084, 2100, 4): put(noise(0.05, 10, 0.02), F(f), 0.2)
# creeper, boom, army, chase
for f in range(1232, 1258, 8): put(noise(0.05, 10, 0.02), G(f), 0.4)
put(noise(2.5, 1, 1.5) * np.linspace(0.2, 1, int(2.5 * SR)), G(1320), 0.18)
n = int(3.5 * SR); tt2 = np.arange(n) / SR
boom = (0.8 * np.sin(2 * np.pi * 45 * tt2) * np.exp(-tt2 * 1.8) + noise(3.5, 12, 0.7))
put(boom, G(1386), 0.8); put(boom, G(1776), 0.9)
put(sweep(900, 1800, 0.12), G(1500), 0.12)
for f in range(2641, 3420, 6): put(noise(0.03, 4, 0.01), F(f), 0.15)
put(noise(1.0, 2, 0.3) * 0.5, G(1692), 0.12)
put(noise(0.3, 30, 0.1), F(2958), 0.5); put(sweep(900, 1800, 0.12), F(2963), 0.12)
put(noise(2.0, 1, 1.2) * np.linspace(0.2, 1, int(2.0 * SR)), F(2978), 0.15)
put(noise(0.1, 30, 0.04), F(3041), 0.5); put(boom[:int(2 * SR)], F(3071), 0.6)
put(sweep(900, 1800, 0.12), F(3176), 0.12)
put(sweep(200, 600, 2.0, kind="sin"), F(3222), 0.12); put(noise(0.4, 30, 0.2), F(3270), 0.6)
for f in range(3310, 3350, 6): put(sweep(600, 500, 0.08), F(f), 0.06)
# dawn, pig
for f in range(3440, 3600, 40): put(sweep(2400, 3200, 0.12, kind="sin"), F(f), 0.05)
put(tone(1600, 0.15, "sin", 0.1), G(1998), 0.08)
for f in (2050, 2062, 2076): put(sweep(300, 200, 0.18), G(f), 0.15)
put(noise(0.12, 4, 0.05), G(2078), 0.3); put(sweep(600, 900, 0.25), G(2084), 0.08)
for f in range(2114, 2150, 6): put(sweep(650, 520, 0.08), G(f), 0.06)
for f in range(3746, 3792, 6): put(noise(0.08, 6, 0.03), F(f), 0.25)                               # munch
put(sweep(300, 180, 0.3), F(3795), 0.15)
put(noise(0.08, 30, 0.03), F(3961), 0.6); put(tone(1800, 0.3, "sin", 0.2), F(3962), 0.08)           # bonk
for f in range(3968, 4000, 8): put(tone(1400 + 200 * ((f // 8) % 2), 0.1, "sin", 0.06), F(f), 0.05)
for f in (3986, 4000): put(sweep(300, 200, 0.18), F(f), 0.15)
for f in range(4012, 4248, 5): step(F(f), 0.08)
put(sweep(250, 120, 0.6), F(4262), 0.3)                                                            # burp
for f in range(4282, 4318, 6): put(sweep(650, 520, 0.08), F(f), 0.06)
a[int((D - 1.2) * SR):] *= np.linspace(1, 0, N - int((D - 1.2) * SR))
a = np.tanh(a * 1.2); a = a / max(1e-6, np.abs(a).max()) * 0.85
st = (np.stack([a, a], 1) * 32767).astype(np.int16)
w = wave.open(sys.argv[1], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes()); w.close()
