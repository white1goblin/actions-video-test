# Ghost Run soundtrack: Gemini TTS dialogue (ghost_vo/*.wav, timed by vx_ghost_lines.py) + procedural SFX + procedural music.
# Everything except the voices is synthesised here with numpy (no samples, no third-party music): royalty-free by construction.
# usage: python3 vx_ghost_sound.py sound.wav      (needs numpy only)
import numpy as np, wave, os, sys, math

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100; FPS = 24; NFR = 5040
N = int(NFR / FPS * SR) + SR // 2
exec(open(os.path.join(HERE, "vx_ghost_lines.py")).read())
rng = np.random.default_rng(7)

def fr(f): return int((f - 1) / FPS * SR)          # frame (1-based) -> sample
def t_(n): return np.arange(n) / SR

music = np.zeros((N, 2)); sfx = np.zeros((N, 2)); vo = np.zeros((N, 2))

def add(buf, x, f, gain=1.0, pan=0.0, at_sample=None):
    s = fr(f) if at_sample is None else at_sample
    if s >= N: return
    x = x[: N - s]
    l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    buf[s:s + len(x), 0] += x * gain * l * 1.414
    buf[s:s + len(x), 1] += x * gain * r * 1.414

def env(n, a=0.005, d=0.2, curve=1.0):
    t = t_(n); e = np.minimum(1.0, t / max(a, 1e-4)) * np.exp(-t / max(d, 1e-4) * curve)
    return e

def lowpass(x, cut):
    a = math.exp(-2 * math.pi * cut / SR); y = np.empty_like(x); acc = 0.0
    # vectorised one-pole via lfilter-like recursion in chunks
    from itertools import accumulate
    y = np.array(list(accumulate(x * (1 - a), lambda p, v: p * a + v)))
    return y

def noise(n): return rng.standard_normal(n)

def mx(*arrs):
    n = max(len(a) for a in arrs); out = np.zeros(n)
    for a in arrs: out[:len(a)] += a
    return out

# ---------------- SFX bank ----------------
def s_boing(big=1.0, dur=0.55):
    n = int(SR * dur); t = t_(n)
    f = (95 + 260 * np.exp(-t * 7)) * (1 + 0.12 * np.sin(2 * np.pi * 14 * t) * np.exp(-t * 3))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3.01 * ph)) * env(n, 0.003, dur * 0.45)
    thud = np.sin(2 * np.pi * 60 * t) * env(n, 0.001, 0.06)
    return mx(0.8 * x, 0.6 * thud) * big

def s_whoosh(dur=0.6, lo=300, hi=1800):
    n = int(SR * dur); t = t_(n); x = noise(n)
    k = np.sin(np.pi * t / dur) ** 2
    y = lowpass(x, hi) - lowpass(x, lo)
    return y * k * 0.9

def s_thud(f0=80, dur=0.18, click=0.3):
    n = int(SR * dur); t = t_(n)
    x = np.sin(2 * np.pi * (f0 + 40 * np.exp(-t * 40)) * t) * env(n, 0.001, dur * 0.35)
    c = lowpass(noise(n), 2500) * env(n, 0.0005, 0.015) * click
    return x + c

def s_place():   # MC-ish block place: woody thump
    return mx(s_thud(110, 0.16, 0.6), 0.4 * s_thud(220, 0.08, 0.2))

def s_tock():    # hand on wooden post
    n = int(SR * 0.12); t = t_(n)
    return mx((np.sin(2 * np.pi * 520 * t) * 0.6 + np.sin(2 * np.pi * 1210 * t) * 0.3) * env(n, 0.0005, 0.03), 0.3 * s_thud(140, 0.1, 0.4))

def s_rustle(dur=0.7):
    n = int(SR * dur); x = noise(n)
    am = (np.abs(lowpass(noise(n), 30)) * 3 + 0.2)
    return (x - lowpass(x, 900)) * am * env(n, 0.002, dur * 0.4) * 0.6

def s_chime(freqs=(1318.5, 1975.5, 2637.0), dur=1.2, gap=0.06):
    n = int(SR * (dur + gap * len(freqs))); out = np.zeros(n)
    for i, f in enumerate(freqs):
        m = int(SR * dur); t = t_(m)
        x = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6)) * env(m, 0.002, dur * 0.35)
        s = int(SR * gap * i); out[s:s + m] += x
    return out * 0.5

def s_shimmer(dur=1.2, base=900):
    n = int(SR * dur); t = t_(n); x = np.zeros(n)
    for k in range(7):
        f = base * (1.5 ** (k % 4)) * (1 + 0.004 * k)
        x += np.sin(2 * np.pi * f * t + k) * (0.5 + 0.5 * np.sin(2 * np.pi * (5 + k) * t))
    return x / 7 * np.sin(np.pi * t / dur) ** 1.5

def s_fallwhistle(dur=1.4):
    n = int(SR * dur); t = t_(n); f = 1500 * np.exp(-t * 1.4) + 250
    return mx(np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.02, dur * 0.7) * 0.35, 0.3 * s_whoosh(dur, 200, 1200))

def s_hurt():   # 8-bit "oof"
    n = int(SR * 0.28); t = t_(n); f = 420 * np.exp(-t * 5) + 110
    sq = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR))
    return sq * env(n, 0.002, 0.12) * 0.35

def s_pop():    # respawn pop
    n = int(SR * 0.25); t = t_(n); f = 300 + 1400 * t / 0.25
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.08) * 0.6

def s_step(i):
    n = int(SR * 0.09); return mx(lowpass(noise(n), 1400 + 300 * (i % 3)) * env(n, 0.001, 0.025) * 0.7, 0.4 * s_thud(90, 0.09, 0.0))

def s_scrape(dur):
    n = int(SR * dur); x = noise(n)
    return (lowpass(x, 5000) - lowpass(x, 1800)) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * t_(n))) * np.minimum(1, t_(n) / 0.05) * 0.5

def s_crumble():
    n = int(SR * 0.9); x = lowpass(noise(n), 700) * env(n, 0.003, 0.25)
    cr = np.zeros(n)
    for k in range(9):
        s = int(rng.uniform(0, 0.35) * SR); m = int(SR * 0.05); cr[s:s + m] += lowpass(noise(m), 3000) * env(m, 0.0005, 0.012) * rng.uniform(0.4, 1)
    return x * 0.9 + cr

def s_boom(dur=2.5, f0=48):
    n = int(SR * dur); t = t_(n)
    x = np.sin(2 * np.pi * (f0 + 30 * np.exp(-t * 6)) * t) * env(n, 0.002, 0.7) + lowpass(noise(n), 400) * env(n, 0.001, 0.25) * 0.8
    return x

def s_click():
    n = int(SR * 0.05); return lowpass(noise(n), 2500) * env(n, 0.0005, 0.01) * 0.6

def s_tick():
    n = int(SR * 0.04); t = t_(n); return np.sin(2 * np.pi * 2200 * t) * env(n, 0.0003, 0.008) * 0.5

def s_wind(dur, amt=1.0):
    n = int(SR * dur); x = noise(n); y = lowpass(x, 600) * (0.6 + 0.4 * lowpass(noise(n), 0.7) * 8)
    return y * amt * np.minimum(1, t_(n) / 0.3) * np.minimum(1, (dur - t_(n)) / 0.3)

# ---------------- place SFX on impact frames ----------------
S = lambda x, f, g=1.0, p=0.0: add(sfx, x, f, g, p)
# hook: wind, ghost leap + vanish
S(s_wind(6.0, 0.6), 1, 0.5); S(s_whoosh(0.9, 400, 2500), 30, 0.5, 0.2); S(s_shimmer(1.0, 1200), 112, 0.35)
for k in range(12): S(s_tick(), 6 + 12 * k, 0.5, 0.4)            # countdown ticking in the hook
S(s_whoosh(0.4, 800, 5000), 137, 0.6)                            # smash to white
S(s_whoosh(0.4, 800, 5000), 174, 0.4)
# Pip-jump
S(s_whoosh(0.5), 586, 0.45, 0.3); S(s_tock(), 590, 0.9, 0.2); S(s_whoosh(0.6), 610, 0.4, 0.4); S(s_thud(85, 0.2), 655, 0.8, 0.3)
# slime prank
S(s_place(), 704, 0.9, -0.3); S(s_boing(1.0), 748, 0.95, -0.2); S(s_whoosh(0.9, 300, 2000), 752, 0.4, -0.4)
S(s_rustle(0.9), 820, 0.9, -0.5); S(s_thud(70, 0.25), 820, 0.6, -0.5)
# gate ghost
S(s_shimmer(1.6, 600), 886, 0.4); S(s_chime((1568, 2093)), 951, 0.35, -0.2)
# sun timer starts: deep bong + tick
S(s_boom(3.0, 55), 1030, 0.6); S(s_chime((392, 587, 784), 2.5, 0.0), 1030, 0.25)
for k in range(10): S(s_tick(), 1040 + 12 * k, 0.35, 0.3)
# rainbow
for f0 in (1250, 1300, 1372): S(s_whoosh(0.35, 500, 2500), f0, 0.3)
for f0 in (1276, 1326): S(s_thud(120, 0.15, 0.2), f0, 0.7)
S(s_rustle(0.3), 1398, 0.5); S(s_fallwhistle(1.4), 1400, 0.7); S(s_hurt(), 1426, 0.8)
# respawn
S(s_pop(), 1446, 0.7); S(s_shimmer(0.7, 1400), 1446, 0.35); S(s_thud(110, 0.15, 0.2), 1614, 0.6, -0.4)
# ice
S(s_scrape(1.8), 1830, 0.45); S(s_fallwhistle(1.3), 1874, 0.6); S(s_hurt(), 1900, 0.8)
S(s_pop(), 1970, 0.6, 0.3); S(s_shimmer(0.7, 1400), 1970, 0.3, 0.3)
for f0 in range(2000, 2140, 7): S(s_click(), f0, 0.5, -0.2)
for f0 in range(2040, 2200, 7): S(s_click(), f0, 0.45, 0.2)
# midpoint: board sting, same-hand shimmer
S(s_boom(2.0, 62), 2341, 0.55); S(s_chime((587, 698, 880), 2.0, 0.0), 2341, 0.3)
S(s_shimmer(0.9, 1100), 2506, 0.35); S(s_shimmer(0.9, 1300), 2584, 0.35)
# crumble: each block that breaks while we're on the bridge or at the last checkpoint
for y in range(65, 85):
    if y in (69, 79): continue
    f0 = 2856 + 30 * (y - 65)
    if 2861 <= f0 <= 3420: S(s_crumble(), f0, 0.55, 0.4 if y % 2 else -0.1)
for i, f0 in enumerate(range(2900, 3060, 8)): S(s_step(i), f0, 0.55, -0.1)
for i, f0 in enumerate(range(2908, 3060, 8)): S(s_step(i + 1), f0 + 3, 0.5, 0.1)
S(s_thud(70, 0.3, 0.5), 3062, 0.8); S(s_thud(90, 0.2, 0.3), 3176, 0.5)
for i, f0 in enumerate(range(3201, 3256, 7)): S(s_step(i), f0, 0.5)
S(s_whoosh(0.9, 400, 2500), 3290, 0.45, 0.1); S(s_shimmer(1.0, 1200), 3326, 0.35)
# low point: just a soft wind bed + lantern crackle
S(s_wind(21.0, 0.25), 3421, 0.5)
for k in range(30): S(s_click(), 3430 + int(rng.uniform(0, 500)), 0.08, -0.5)
# realisation ding
S(s_chime((1046.5, 1568, 2093)), 3992, 0.4)
# slime placed at the edge
S(s_place(), 4300, 0.9); S(s_boing(0.45, 0.4), 4300, 0.5)
# GO: run, three boings, flight
for i, f0 in enumerate(range(4496, 4528, 6)): S(s_step(i), f0, 0.6)
S(s_boing(0.9), 4508, 0.8, -0.3); S(s_boing(0.9), 4516, 0.8, 0.3); S(s_boing(1.3, 0.7), 4528, 1.0)
S(s_wind(2.6, 1.0), 4528, 0.6); S(s_whoosh(1.2, 300, 2400), 4530, 0.5)
# swing: hand on post, release, landing, run, BEACON
S(s_tock(), 4591, 0.9, -0.3); S(s_whoosh(0.8), 4600, 0.5); S(s_thud(80, 0.25), 4640, 0.8)
for i, f0 in enumerate(range(4642, 4668, 6)): S(s_step(i), f0, 0.55)
S(s_boom(3.5, 45), 4672, 1.0); S(s_shimmer(3.0, 700), 4672, 0.5); S(s_chime((523, 659, 784, 1046.5), 3.0, 0.05), 4672, 0.5)
S(s_chime((1568,), 0.5), 4680, 0.35); S(s_chime((1760,), 0.5), 4692, 0.35)      # hearts refill
S(s_chime((784, 988, 1175, 1568), 1.6, 0.09), 4690, 0.35)                        # record board updates
S(s_shimmer(2.5, 800), 4716, 0.45)                                                # hands turn ghost-blue
S(s_chime((1175, 1568), 1.0), 4861, 0.25)                                         # board seen at the gate
# button
S(s_place(), 5020, 0.8, -0.2); S(s_boing(1.5, 0.6), 5026, 1.0, -0.2)

# ---------------- music (procedural; light, under the dialogue) ----------------
def note_hz(m): return 440.0 * 2 ** ((m - 69) / 12.0)
def pluck(m, dur=0.35, bright=1.0):
    n = int(SR * dur); t = t_(n); f = note_hz(m)
    x = np.sin(2 * np.pi * f * t) + 0.5 * bright * np.sin(4 * np.pi * f * t) * np.exp(-t * 12) + 0.25 * bright * np.sin(6 * np.pi * f * t) * np.exp(-t * 18)
    return x * env(n, 0.002, dur * 0.3)
def marimba(m, dur=0.5):
    n = int(SR * dur); t = t_(n); f = note_hz(m)
    return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 25)) * env(n, 0.001, 0.18)
def pad(ms, dur, att=0.6, rel=0.8, bright=0.3):
    n = int(SR * dur); t = t_(n); x = np.zeros(n)
    for m in ms:
        f = note_hz(m)
        for d in (-0.15, 0.0, 0.15):
            x += np.sin(2 * np.pi * f * (1 + d / 100) * t + d) + bright * np.sin(4 * np.pi * f * t + d) * 0.3
    e = np.minimum(1, t / att) * np.minimum(1, (dur - t) / rel)
    return x / (3 * len(ms)) * np.clip(e, 0, 1)
def hat(): n = int(SR * 0.05); x = noise(n); return (x - lowpass(x, 6000)) * env(n, 0.0005, 0.012) * 0.3
def kick(): return s_thud(55, 0.25, 0.1) * 0.9
def snare(): n = int(SR * 0.18); return mx(lowpass(noise(n), 4000) * env(n, 0.001, 0.05) * 0.5, s_thud(180, 0.1, 0) * 0.3)

M_ = lambda x, f, g=1.0, p=0.0: add(music, x, f, g, p)
BEAT = 12  # frames per beat at 120 bpm
C, D, E, G, A = 60, 62, 64, 67, 69
PROG = [(48, [60, 64, 67]), (53, [60, 65, 69]), (55, [59, 62, 67]), (48, [60, 64, 67])]   # C F G C
MEL = [E + 12, G + 12, A + 12, G + 12, E + 12, D + 12, C + 12, D + 12, E + 12, E + 12, D + 12, G, C + 12, A, G, None]

def playful(f0, f1, level=1.0, drive=False, seed=1):
    r = np.random.default_rng(seed); b = 0
    for f in range(f0, f1, BEAT):
        bar = (b // 4) % 4; root, chord = PROG[bar]
        if b % 2 == 0: M_(pluck(root - 12 + (7 if b % 4 == 2 else 0), 0.4), f, 0.55 * level, -0.2)
        if b % 4 in (1, 3): M_(mx(*[pluck(m, 0.25, 0.6) for m in chord]) / 3, f, 0.35 * level, 0.2)
        m = MEL[b % 16]
        if m is not None and r.random() < 0.8: M_(marimba(m), f, 0.30 * level, 0.35)
        if drive:
            M_(hat(), f, 0.5 * level); M_(hat(), f + BEAT // 2, 0.35 * level)
            if b % 2 == 0: M_(kick(), f, 0.55 * level)
            else: M_(snare(), f, 0.4 * level)
        b += 1

def tension(f0, f1, level=1.0, bpf=6, root=45):
    for i, f in enumerate(range(f0, f1, bpf)):
        M_(pluck(root + (12 if i % 4 == 3 else 0), 0.18, 1.2), f, 0.5 * level, -0.1)
        if i % 2 == 0: M_(hat(), f, 0.6 * level, 0.3)
        if i % 8 == 0: M_(kick(), f, 0.6 * level)

M_(pad([45, 52, 57], 6.0, 0.3, 0.4, 0.5), 1, 0.35); tension(1, 138, 0.8, 6, 45)                  # hook
playful(181, 1010, 0.8, seed=1)                                                                   # setup, light
M_(pad([48, 55, 60, 64], 6.5, 0.5, 1.5), 1011, 0.35); playful(1022, 1160, 0.5, seed=2)            # sun timer
playful(1161, 1640, 0.9, drive=True, seed=3)                                                      # rainbow
playful(1641, 2240, 0.85, drive=True, seed=4)                                                     # ice + ladders
M_(pad([50, 57, 62, 65], 4.6, 0.8, 1.0), 2241, 0.4)                                               # midpoint mystery
M_(pad([50, 57, 62, 65, 69], 5.6, 0.4, 1.5, 0.5), 2341, 0.45)
for i, f in enumerate(range(2471, 2680, 6)): M_(marimba([74, 77, 81, 86][i % 4], 0.4), f, 0.18, 0.3 if i % 2 else -0.3)
M_(pad([48, 55, 60, 64], 8.0, 1.0, 2.0), 2681, 0.3)
tension(2861, 3420, 0.9, 6, 45); M_(pad([45, 52, 57, 60], 23.5, 1.0, 1.5, 0.4), 2861, 0.3)       # crumble chase
M_(pad([57, 64, 69], 21.5, 3.0, 4.0, 0.1), 3421, 0.14)                                            # low point: one soft pad
M_(pad([48, 55, 64], 11.0, 3.0, 1.0, 0.2), 3941, 0.25)                                            # realisation: building
for i, f in enumerate(range(4096, 4200, 12)): M_(pluck(48, 0.3), f, 0.3)
tension(4201, 4490, 0.7, 12, 48); tension(4380, 4490, 0.6, 6, 48)
M_(pad([48, 55, 60, 64, 67], 4.4, 0.2, 0.3, 0.6), 4491, 0.5)                                      # swell
playful(4491, 4672, 1.0, drive=True, seed=5)
M_(pad([48, 55, 60, 64, 67, 72], 7.0, 0.05, 3.0, 0.7), 4672, 0.75)                                # climax hit
M_(pad([53, 60, 65, 69], 6.0, 1.0, 2.0, 0.3), 4740, 0.35)                                         # resolution warmth
for i, f in enumerate(range(4740, 4960, 12)): M_(marimba([72, 76, 79, 84, 79, 76][i % 6], 0.6), f, 0.2, 0.2)
playful(4861, 4966, 0.5, seed=6)
# button: tiny suspense, then the sting on the final BOING
for i, f in enumerate(range(4978, 5020, 6)): M_(pluck(55 + (i % 2), 0.15), f, 0.3)
M_(pad([48, 55, 60, 64, 70], 1.2, 0.01, 0.9, 0.9), 5026, 0.8)
M_(kick(), 5026, 0.9); M_(snare(), 5026, 0.8)

# ---------------- dialogue ----------------
def load_wav(p):
    w = wave.open(p); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768.0; sr = w.getframerate(); w.close()
    if sr != SR:
        n2 = int(len(a) * SR / sr); a = np.interp(np.arange(n2) * sr / SR, np.arange(len(a)), a)
    return a
duck = np.zeros(N)
PAN = {"PIP": -0.15, "NOVA": 0.15}
for (i, who, text, dlv, st) in LINES:
    for w in (["PIP", "NOVA"] if who == "BOTH" else [who]):
        p = os.path.join(HERE, "ghost_vo", "%s_%s.wav" % (i, w))
        if not os.path.exists(p): print("missing", p); continue
        a = load_wav(p)
        # hook lines are off-screen and shouted over wind: a touch of distance
        g = 0.95 if who != "BOTH" else 0.75
        add(vo, a, st, g, PAN[w])
        s = fr(st); duck[s:s + len(a)] = 1.0

# duck the music under dialogue (smoothed)
k = int(0.15 * SR); ker = np.ones(k) / k
d = np.convolve(duck, ker, mode="same")
mgain = 1.0 - 0.55 * np.clip(d, 0, 1)
music *= mgain[:, None]

mix = vo * 1.0 + sfx * 0.55 + music * 0.42
if os.environ.get("STEMS"):
    def db(x): return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
    for f0 in range(1, NFR, 240):
        a, b = fr(f0), fr(min(NFR, f0 + 240))
        print("f%4d-%4d  vo %6.1f  sfx %6.1f  music %6.1f" % (f0, f0 + 239, db(vo[a:b]), db(sfx[a:b] * 0.55), db(music[a:b] * 0.42)))
# end in silence after the final black
mix[fr(5036):] *= np.linspace(1, 0, len(mix) - fr(5036))[:, None]
peak = np.abs(mix).max()
if peak > 0.98: mix *= 0.98 / peak
# soft limiter
mix = np.tanh(mix * 1.1) / np.tanh(1.1)
out = sys.argv[1] if len(sys.argv) > 1 else "sound.wav"
w = wave.open(out, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
print("wrote", out, round(len(mix) / SR, 2), "s, peak", round(float(peak), 3))
