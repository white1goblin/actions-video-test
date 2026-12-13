# "Knock Knock" (taq-taq) soundtrack: procedural murmur vocals (formant synthesis), foley, impact kit, music, tape effects.
# One real word: knock_vo/mersi.wav (Gemini TTS, shot 62). Everything else is synthesised here (numpy + scipy), royalty-free by construction.
# usage: python3 vx_knock_sound.py sound.wav      env CUES=cue.md writes the cue list as a markdown table
import numpy as np, wave, os, sys, math
from scipy.signal import butter, sosfilt, lfilter

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100; FPS = 24; NFR = 5040
N = int(NFR / FPS * SR) + SR
rng = np.random.default_rng(11)
DUR = [2, 1.5, 2.5, 3, 3, 3.5, 3, 2, 2, 2.5, 2.5, 2, 2, 2, 2, 2, 3, 2.5, 2.67, 2.67, 2.66, 2, 2.5, 3, 2, 2, 2, 2, 2, 2,
       3, 3, 3.5, 3, 4, 2, 2, 2, 2, 2, 2, 2.33, 2.33, 2.34, 2.67, 2.67, 2.66, 5, 3, 3, 2.5, 2.5, 3, 3, 2.5, 2.33, 2.33, 2.34, 2, 3, 4, 4, 2.5, 4, 3, 4]
_t = sum(DUR); SH = []; _a = 0.0
for d in DUR:
    a = int(round(_a / _t * NFR)) + 1; _a += d; SH.append((a, int(round(_a / _t * NFR))))
def S(n, k=0): return SH[n - 1][0] + k
def E(n): return SH[n - 1][1]

def fr(f): return int((f - 1) / FPS * SR)
def tt_(n): return np.arange(n) / SR
def noise(n): return rng.standard_normal(n)
def lp(x, fc, o=2): return sosfilt(butter(o, min(fc, SR / 2 - 100), 'low', fs=SR, output='sos'), x)
def hp(x, fc, o=2): return sosfilt(butter(o, fc, 'high', fs=SR, output='sos'), x)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, min(hi, SR / 2 - 100)], 'band', fs=SR, output='sos'), x)
def env(n, a=0.005, d=0.2):
    t = tt_(n); return np.minimum(1.0, t / max(a, 1e-4)) * np.exp(-t / max(d, 1e-4))
def fade(x, a=0.01, r=0.05):
    n = len(x); e = np.ones(n); na, nr = min(n, int(a * SR)), min(n, int(r * SR))
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return x * e
def mx(*arrs):
    n = max(len(a) for a in arrs); o = np.zeros(n)
    for a in arrs: o[:len(a)] += a
    return o

BUS = {k: np.zeros((N, 2)) for k in ("vox", "sfx", "amb", "mus")}
CUES = []
def put(bus, x, f, g=1.0, pan=0.0, name="", note=""):
    s = fr(f)
    if s >= N or len(x) == 0: return
    x = x[: N - s]; l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    BUS[bus][s:s + len(x), 0] += x * g * l * 1.414; BUS[bus][s:s + len(x), 1] += x * g * r * 1.414
    if name: CUES.append((f, bus, name, note))

# ---------------- voices: formant synthesis ----------------
FORM = {"a": (800, 1200, 2600), "o": (520, 880, 2450), "u": (340, 760, 2300), "e": (520, 1750, 2550), "i": (320, 2250, 3000),
        "m": (260, 1100, 2400), "h": (700, 1250, 2600)}
def formant(x, fs, scale, bw=(90, 110, 160), gains=(1.0, 0.55, 0.25)):
    out = np.zeros_like(x)
    for F, B, g in zip(fs, bw, gains):
        F = F * scale; B = B * scale
        r = math.exp(-math.pi * B / SR); th = 2 * math.pi * F / SR
        out += g * lfilter([1 - r], [1, -2 * r * math.cos(th), r * r], x)
    return out
def syl(v, dur, f0a, f0b, who, amp=1.0, breath=0.15, vib=0.0, growl=0.0, att=0.02, rel=0.06):
    n = int(SR * dur); t = tt_(n)
    f0 = f0a * (f0b / f0a) ** (t / max(dur, 1e-3))
    f0 = f0 * (1 + vib * np.sin(2 * np.pi * 5.5 * t)) * (1 + 0.006 * np.sin(2 * np.pi * 3.1 * t + 1))
    ph = np.cumsum(f0) / SR
    src = 2 * (ph % 1.0) - 1.0                                     # sawtooth glottal source
    src = lp(src, 3500 if who == "mila" else 2200)
    if growl: src = src * (1 + growl * np.sin(2 * np.pi * 31 * t + 3 * np.sin(2 * np.pi * 7 * t))) + growl * 0.6 * np.sin(np.pi * np.cumsum(f0) / SR)
    src = src + breath * noise(n) * 0.6
    sc = {"mila": 1.22, "groan": 0.82}[who]
    y = formant(src, FORM[v], sc)
    if v == "m": y = lp(y, 900)
    e = np.minimum(1, t / att) * np.minimum(1, (dur - t) / rel)
    return np.clip(e, 0, 1) * y * amp
def chain(parts, gap=0.02):
    out = []
    for p in parts: out.append(p); out.append(np.zeros(int(gap * SR)))
    x = np.concatenate(out); m = np.abs(x).max() or 1; return x / m
# Mila
def m_hum(): return chain([syl("m", 0.28, 330, 392, "mila"), syl("m", 0.22, 392, 370, "mila"), syl("m", 0.42, 370, 330, "mila", vib=0.01)], 0.0)
def m_sigh(): return chain([syl("h", 0.9, 320, 210, "mila", breath=0.9, att=0.12, rel=0.4)])
def m_gasp():
    n = int(SR * 0.35); g = bp(noise(n), 1200, 5000) * np.sin(np.pi * tt_(n) / 0.35) ** 2
    return chain([g * 0.8, syl("a", 0.12, 460, 520, "mila", breath=0.5)], 0.0)
def m_scream(): return chain([syl("a", 0.55, 720, 640, "mila", amp=1.0, breath=0.25, vib=0.03, att=0.01, rel=0.15)])
def m_huh(): return chain([syl("a", 0.28, 280, 430, "mila", breath=0.3)])
def m_hmph(): return chain([syl("m", 0.22, 300, 210, "mila", breath=0.4, att=0.005)])
def m_effort(): return chain([syl("e", 0.14, 330, 300, "mila", breath=0.5, att=0.005)])
def m_hmm_q(): return chain([syl("m", 0.25, 300, 280, "mila"), syl("m", 0.3, 280, 380, "mila")], 0.04)
def m_laugh(n=5): return chain([syl("a", 0.11, 430 - 12 * i, 410 - 12 * i, "mila", breath=0.45, att=0.005, rel=0.03) for i in range(n)], 0.07)
def m_whimper(): return chain([syl("i", 0.35, 520, 470, "mila", breath=0.4, vib=0.04)])
def m_aww(): return chain([syl("o", 0.5, 360, 300, "mila", breath=0.3, vib=0.015)])
# Groan
def g_hrm(): return chain([syl("m", 0.55, 118, 102, "groan", growl=0.35, breath=0.15)])
def g_hrm_q(): return chain([syl("m", 0.25, 105, 100, "groan", growl=0.3), syl("o", 0.3, 100, 150, "groan", growl=0.3)], 0.02)
def g_oof(): return chain([syl("u", 0.22, 150, 92, "groan", growl=0.5, breath=0.3, att=0.004)])
def g_effort(): return chain([syl("a", 0.3, 112, 104, "groan", growl=0.6, breath=0.45, att=0.01)])
def g_happy(): return chain([syl("o", 0.25, 110, 132, "groan", growl=0.25), syl("m", 0.4, 132, 120, "groan", growl=0.2)], 0.0)
def g_sad(): return chain([syl("u", 0.9, 112, 92, "groan", growl=0.2, vib=0.05, breath=0.3, att=0.1, rel=0.3)])
def g_startle(): return chain([syl("a", 0.2, 130, 175, "groan", growl=0.3, att=0.005)])
def g_shy(): return chain([syl("m", 0.3, 125, 140, "groan", growl=0.15), syl("m", 0.25, 140, 128, "groan", growl=0.15)], 0.03)
def g_laugh(): return chain([syl("o", 0.12, 130 - 4 * i, 125 - 4 * i, "groan", growl=0.4, att=0.005) for i in range(4)], 0.06)
# Shadow
def s_hiss(dur=1.2, hi=1.0):
    n = int(SR * dur); t = tt_(n)
    x = bp(noise(n), 2200 * hi, 6500) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t)) + 0.5 * lp(noise(n), 90) * 3
    return fade(x / (np.abs(x).max() or 1), 0.1, 0.3)
def s_growl(dur=1.5):
    n = int(SR * dur); t = tt_(n)
    x = np.sin(2 * np.pi * (42 + 6 * np.sin(2 * np.pi * 3 * t)) * t) * (1 + 0.6 * np.sin(2 * np.pi * 27 * t)) + 0.4 * bp(noise(n), 200, 900)
    return fade(x / np.abs(x).max(), 0.1, 0.4)

# ---------------- foley / sfx ----------------
def knock():   # knuckle on old wood
    n = int(SR * 0.22); t = tt_(n)
    x = (np.sin(2 * np.pi * 190 * t) + 0.6 * np.sin(2 * np.pi * 410 * t) + 0.3 * np.sin(2 * np.pi * 870 * t)) * env(n, 0.0007, 0.04)
    return x + lp(noise(n), 3000) * env(n, 0.0003, 0.006) * 0.8
def thump(f0=70, dur=0.35, click=0.4):
    n = int(SR * dur); t = tt_(n)
    return np.sin(2 * np.pi * (f0 + 50 * np.exp(-t * 35)) * t) * env(n, 0.001, dur * 0.3) + lp(noise(n), 2000) * env(n, 0.0005, 0.02) * click
def bang(): return mx(thump(140, 0.2, 0.8), 0.6 * knock())                     # hammer on board
def slam(): return mx(thump(80, 0.5, 1.0), 0.7 * lp(noise(int(SR * 0.4)), 1500) * env(int(SR * 0.4), 0.001, 0.08))
def clang():   # frying pan: inharmonic metal partials
    n = int(SR * 1.6); t = tt_(n); x = np.zeros(n)
    for p, a_, d in ((523, 1, 0.9), (1187, 0.7, 0.6), (1913, 0.5, 0.45), (2741, 0.35, 0.3), (3610, 0.25, 0.2)): x += a_ * np.sin(2 * np.pi * p * t) * np.exp(-t / d)
    return mx(x * 0.45, 0.7 * thump(110, 0.15, 1.2))
def twinkle(): return mx(*[np.pad(np.sin(2 * np.pi * f_ * tt_(int(SR * 0.4))) * env(int(SR * 0.4), 0.002, 0.08), (int(SR * 0.07 * i), 0)) for i, f_ in enumerate((2093, 2637, 3136, 2637))]) * 0.4
def whoosh(dur=0.35, lo=400, hi=3000):
    n = int(SR * dur); return bp(noise(n), lo, hi) * np.sin(np.pi * tt_(n) / dur) ** 2
def cloth(dur=0.25): return whoosh(dur, 900, 5000) * 0.35
def step_wood(i=0):
    n = int(SR * 0.1); return mx(lp(noise(n), 1500 + 200 * (i % 3)) * env(n, 0.001, 0.02) * 0.6, 0.5 * thump(120, 0.1, 0))
def step_grass(i=0):
    n = int(SR * 0.12); return mx(bp(noise(n), 1500, 7000) * env(n, 0.002, 0.03) * 0.5, 0.2 * thump(90, 0.1, 0))
def scrape(dur):
    n = int(SR * dur); x = bp(noise(n), 300, 1800) * (0.6 + 0.4 * np.sin(2 * np.pi * 11 * tt_(n)) * lp(noise(n), 20) * 5)
    return fade(x * 0.6, 0.05, 0.1)
def swish(): return whoosh(0.3, 1500, 7000) * 0.8 + 0.3 * whoosh(0.3, 300, 900)
def crumble(dur=1.2):
    n = int(SR * dur); x = lp(noise(n), 600) * env(n, 0.003, 0.35)
    for k in range(18):
        s_ = int(rng.uniform(0, dur * 0.7) * SR); m = int(SR * 0.06)
        if s_ + m < n: x[s_:s_ + m] += lp(noise(m), 2500) * env(m, 0.0005, 0.015) * rng.uniform(0.4, 1)
    return mx(x, 0.9 * thump(55, 0.8, 0.5))
def fizzle():   # torch dies
    n = int(SR * 0.7); t = tt_(n); return bp(noise(n), 2000, 8000) * np.exp(-t * 4) * 0.6 + 0.3 * lp(noise(n), 400) * np.exp(-t * 8)
def flame_suck(dur=2.0):
    n = int(SR * dur); t = tt_(n); x = bp(noise(n), 300, 2500) * (0.5 + 0.5 * np.sin(2 * np.pi * 6 * t)); return fade(x * 0.6, 0.2, 0.3)
def crackle(dur):
    n = int(SR * dur); x = np.zeros(n)
    for k in range(int(dur * 14)):
        s_ = int(rng.uniform(0, dur) * SR); m = int(SR * 0.01)
        if s_ + m < n: x[s_:s_ + m] += hp(noise(m), 2000) * env(m, 0.0002, 0.002) * rng.uniform(0.2, 1)
    return x + 0.15 * lp(noise(n), 250)
def creak(dur=0.8):
    n = int(SR * dur); t = tt_(n); f = 180 + 60 * np.sin(2 * np.pi * 1.3 * t); ph = np.cumsum(f) / SR
    pulses = (np.sin(2 * np.pi * ph * 0.5) > 0.97).astype(float); return fade(bp(pulses + 0.05 * noise(n), 300, 2500) * 2, 0.05, 0.2)
def click():
    n = int(SR * 0.08); t = tt_(n); return mx(np.sin(2 * np.pi * 2600 * t) * env(n, 0.0003, 0.01), lp(noise(n), 6000) * env(n, 0.0002, 0.004)) * 0.9
def shimmer(dur=1.5, base=1200):
    n = int(SR * dur); t = tt_(n); x = np.zeros(n)
    for k in range(8): x += np.sin(2 * np.pi * base * (1.5 ** (k % 4)) * (1 + 0.003 * k) * t + k) * (0.5 + 0.5 * np.sin(2 * np.pi * (4 + k) * t))
    return x / 8 * np.sin(np.pi * t / dur) ** 1.5
def sizzle(dur=2.0):
    n = int(SR * dur); return fade(hp(noise(n), 3000) * (0.5 + 0.5 * np.abs(lp(noise(n), 8)) * 4) * 0.4, 0.1, 0.5)
def boom(dur=3.0, f0=40):
    n = int(SR * dur); t = tt_(n)
    return np.sin(2 * np.pi * (f0 + 45 * np.exp(-t * 5)) * t) * env(n, 0.002, 0.9) + lp(noise(n), 500) * env(n, 0.001, 0.35)
def impact(size=1.0):   # impact kit: bass hit + crack
    return mx(boom(1.5 * size, 45) * 0.9, hp(noise(int(SR * 0.15)), 1500) * env(int(SR * 0.15), 0.0005, 0.03) * 0.5)
def blast(): return mx(boom(4.0, 35) * 1.2, fade(lp(noise(int(SR * 3)), 3000) * env(int(SR * 3), 0.002, 0.8), 0.0, 1.0), shimmer(4.0, 900) * 0.8)
def poof(): n = int(SR * 0.4); return lp(noise(n), 1200) * np.sin(np.pi * tt_(n) / 0.4) * 0.6
def wind(dur, lvl=1.0):
    n = int(SR * dur); x = lp(noise(n), 500) * (0.6 + 0.4 * np.clip(lp(noise(n), 0.5) * 20, -1, 1)); return fade(x * lvl, 0.5, 0.5)
def crickets(dur):
    n = int(SR * dur); t = tt_(n); x = np.zeros(n)
    for c, (fq, rate, ph) in enumerate(((4400, 2.1, 0.0), (4900, 1.7, 0.6), (4100, 2.6, 1.3))):
        gate = (np.sin(2 * np.pi * rate * t + ph) > 0.55) * (np.sin(2 * np.pi * 28 * t) > 0)
        x += np.sin(2 * np.pi * fq * t) * gate * 0.25
    return fade(lp(x, 7000), 1.0, 1.0)
def birds(dur):
    n = int(SR * dur); x = np.zeros(n)
    for k in range(int(dur * 1.5)):
        s_ = int(rng.uniform(0, dur - 0.4) * SR); m = int(SR * rng.uniform(0.1, 0.25)); t = tt_(m)
        f = rng.uniform(2500, 4200) * (1 + 0.25 * np.sin(2 * np.pi * rng.uniform(10, 25) * t)); x[s_:s_ + m] += np.sin(2 * np.pi * np.cumsum(f) / SR) * env(m, 0.01, 0.06) * 0.3
    return x
def tape_stop(x_len=1.2):
    n = int(SR * x_len); t = tt_(n); f = 220 * (1 - t / x_len) ** 2 + 20
    return np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.25 * (1 - t / x_len) + lp(noise(n), 300) * 0.2 * (1 - t / x_len)
def rewind(dur):
    n = int(SR * dur); t = tt_(n); x = np.zeros(n)
    for k in range(5):
        f = (600 + 400 * k) * (1 + 0.5 * np.sin(2 * np.pi * (3 + k) * t)) * (1 + 1.5 * t / dur)
        x += np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.12
    x += bp(noise(n), 2000, 9000) * 0.25 * (0.5 + 0.5 * np.sin(2 * np.pi * 13 * t))
    return fade(x, 0.05, 0.3)
def bassdrop(): n = int(SR * 2.5); t = tt_(n); return np.sin(2 * np.pi * (70 * np.exp(-t * 1.3) + 28) * t) * env(n, 0.003, 1.0)

# ---------------- music ----------------
def nhz(m): return 440.0 * 2 ** ((m - 69) / 12.0)
def pluck(m, dur=0.4, br=1.0):
    n = int(SR * dur); t = tt_(n); f = nhz(m)
    return (np.sin(2 * np.pi * f * t) + 0.5 * br * np.sin(4 * np.pi * f * t) * np.exp(-t * 12) + 0.2 * br * np.sin(6 * np.pi * f * t) * np.exp(-t * 20)) * env(n, 0.002, dur * 0.3)
def marimba(m, dur=0.5):
    n = int(SR * dur); t = tt_(n); f = nhz(m); return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 25)) * env(n, 0.001, 0.18)
def pad(ms, dur, att=0.6, rel=0.8, br=0.3):
    n = int(SR * dur); t = tt_(n); x = np.zeros(n)
    for m in ms:
        f = nhz(m)
        for d in (-0.12, 0.0, 0.12): x += np.sin(2 * np.pi * f * (1 + d / 100) * t + d) + br * 0.3 * np.sin(4 * np.pi * f * t + d)
    e = np.clip(np.minimum(1, t / att) * np.minimum(1, (dur - t) / rel), 0, 1); return x / (3 * len(ms)) * e
def drone(m, dur, att=2.0, rel=1.0):
    n = int(SR * dur); t = tt_(n); f = nhz(m)
    x = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.5 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.2 * t)) + 0.3 * lp(noise(n), 120) * 3
    e = np.clip(np.minimum(t / att, 1) * np.minimum(1, (dur - t) / rel), 0, 1) * (0.4 + 0.6 * t / dur); return x * e * 0.5
def hat(): n = int(SR * 0.05); return hp(noise(n), 6000) * env(n, 0.0005, 0.012) * 0.3
def kick(): return thump(55, 0.3, 0.1) * 0.9
def snare(): n = int(SR * 0.18); return mx(bp(noise(n), 1500, 6000) * env(n, 0.001, 0.05) * 0.5, thump(190, 0.1, 0) * 0.3)
def tom(m=45): return thump(nhz(m), 0.35, 0.2)
def sting(ms, lvl=1.0): return pad(ms, 1.6, 0.01, 1.4, 0.9) * lvl
BEAT = 12
D, F_, A_, C_ = 62, 65, 69, 60
def playful(f0, f1, lvl=1.0, seed=1, key=62, drive=False):
    r = np.random.default_rng(seed); prog = [(key - 12, [key, key + 4, key + 7]), (key - 7, [key + 5, key + 9, key + 12]), (key - 5, [key + 7, key + 11, key + 14]), (key - 12, [key, key + 4, key + 7])]
    mel = [key + 16, key + 19, key + 21, key + 19, key + 16, key + 14, key + 12, key + 14, key + 16, key + 16, key + 14, key + 7, key + 12, key + 9, key + 7, None]
    b = 0
    for f in range(f0, f1, BEAT):
        root, ch = prog[(b // 4) % 4]
        if b % 2 == 0: put("mus", pluck(root, 0.45), f, 0.5 * lvl, -0.2)
        if b % 4 in (1, 3): put("mus", mx(*[pluck(m, 0.25, 0.6) for m in ch]) / 3, f, 0.3 * lvl, 0.2)
        m = mel[b % 16]
        if m is not None and r.random() < 0.8: put("mus", marimba(m), f, 0.28 * lvl, 0.35)
        if drive:
            put("mus", hat(), f, 0.5 * lvl); put("mus", hat(), f + BEAT // 2, 0.3 * lvl)
            put("mus", kick() if b % 2 == 0 else snare(), f, 0.5 * lvl)
        b += 1
def pulse(f0, f1, lvl=1.0, bpf=6, root=38):
    for i, f in enumerate(range(f0, f1, bpf)):
        put("mus", pluck(root + (12 if i % 4 == 3 else 0), 0.18, 1.2), f, 0.45 * lvl, -0.1)
        if i % 2 == 0: put("mus", hat(), f, 0.5 * lvl, 0.3)
        if i % 8 == 0: put("mus", kick(), f, 0.6 * lvl)

V = lambda x, f, g=1.0, p=0.0, name="", note="": put("vox", x, f, g, p, name, note)
X = lambda x, f, g=1.0, p=0.0, name="", note="": put("sfx", x, f, g, p, name, note)
A = lambda x, f, g=1.0, p=0.0, name="", note="": put("amb", x, f, g, p, name, note)
Mu = lambda x, f, g=1.0, p=0.0, name="", note="": put("mus", x, f, g, p, name, note)

# ================= HOOK 1-3 (cold blue) =================
A(wind(7.5, 0.5), 1, 0.5, 0, "amb: night wind", "hook bed")
Mu(drone(38, 7.0, 1.5, 0.3), 1, 0.6, 0, "music: low D drone", "builds under the hook")
V(m_whimper(), S(1, 20), 0.35, -0.1, "Mila: tiny frightened breath", "eyes dart to the door")
X(creak(1.2), S(2, 4), 0.5, 0.2, "door knob rattle/creak")
for t in (8, 20, 32): X(knock(), S(3, t), 1.0, 0, "KNOCK", "near-silence before: drone dips")
for t in (8, 20, 32): V(m_gasp() * 0.6, S(3, t + 3), 0.25, -0.1)
Mu(boom(3.5, 36) * 0.9, S(3, 48), 0.9, 0, "music: TITLE bass hit", "title on black")
# ================= ACT 1 sunset =================
A(birds(17.0) + wind(17.0, 0.25), S(4), 0.45, 0, "amb: evening birds + light wind")
playful(S(4), S(8, 16), 0.75, seed=1)
for i, f in enumerate(range(S(4, 4), S(4, 120), 8)): X(step_grass(i), f, 0.4, 0.1)
X(crackle(4.0), S(5), 0.35, -0.3, "torch crackle"); X(thump(160, 0.15, 0.5), S(5, 44), 0.7, -0.2, "torch set on post")
V(m_hum(), S(5, 48), 0.85, 0.0, "Mila: satisfied hum 'mm-hm-mm'")
V(m_sigh(), S(6, 30), 0.85, 0.1, "Mila: sigh at the unfinished lantern")
X(shimmer(2.0, 1400) * 0.3, S(6, 10), 0.25, -0.2, "faint socket shimmer")
Mu(pad([57, 62, 65], 3.5, 0.8, 1.0), S(7, 20), 0.35, 0, "music: question pad", "something green in the trees")
V(m_hmm_q(), S(7, 50), 0.6, 0.1, "Mila: 'hmm?'")
X(swish(), S(8, 12), 1.0, 0.3, "curtain yank"); X(cloth(0.3), S(8, 8), 0.6)
Mu(sting([50, 57, 63], 0.8), S(8, 14), 0.5, 0, "music: sting on the yank", "music out after")
V(m_hmph(), S(8, 30), 0.7, 0, "Mila: suspicious 'hmph'")
# ================= ACT 1 night =================
A(crickets(52.0) + wind(52.0, 0.3), S(9), 0.4, 0, "amb: night crickets + wind (cold blue)")
for t in (14, 24, 34): X(knock(), S(9, t), 1.0, -0.4, "KNOCK x3 (door)")
V(m_huh(), S(9, 40), 0.7, 0, "Mila: 'huh?'")
for i, f in enumerate(range(S(9, 44), E(9), 9)): X(step_wood(i), f, 0.4)
X(creak(0.5), S(10, 0), 0.4, 0, "peephole cover creak"); X(boom(1.2, 60) * 0.5, S(10, 2), 0.7, 0, "music: stinger on Groan's face")
V(g_hrm(), S(10, 10), 0.55, 0, "Groan (muffled through the door): kind 'hrrmm'", "reads scary from her side")
V(m_scream(), S(11, 6), 1.0, 0, "Mila: short scream")
X(cloth(0.3), S(11, 3), 0.6); X(thump(90, 0.3, 0.6), S(11, 10), 0.8, 0, "her back hits the door")
pulse(S(12), E(16), 0.9, 6, 38)
for t in (12, 24, 38, 50): X(bang(), S(12, t), 0.9, 0.1, "hammer bang")
for t in (10, 34): X(slam() * 0.7, S(13, t), 0.8, -0.3, "board slapped on window")
V(m_effort(), S(13, 10), 0.5); V(m_effort(), S(13, 34), 0.5)
X(scrape(1.6), S(14, 8), 0.9, 0.2, "chest dragged"); V(m_effort(), S(14, 12), 0.6); V(m_effort(), S(14, 30), 0.6, 0, "Mila: effort grunts")
for t in (14, 26, 38, 50): X(bang(), S(15, t), 0.8, 0.3)
X(slam() * 0.6, S(16, 14), 0.8, 0.4, "last board"); X(cloth(0.2), S(16, 34), 0.4); X(cloth(0.2), S(16, 40), 0.4, 0, "hands dusted")
V(m_hmph() * 0.8, S(16, 46), 0.6, 0, "Mila: satisfied 'hm!'")
V(m_sigh(), S(17, 14), 0.9, 0, "Mila: long relieved sigh", "SILENCE: music out")
for t in (14, 22, 30): X(thump(55, 0.5, 0.3), S(18, t), 1.0, 0, "THUMP on the ceiling")
X(crumble(0.6) * 0.3, S(18, 15), 0.3, 0, "dust trickle")
V(m_gasp(), S(18, 16), 0.7, 0, "Mila: gasp")
Mu(drone(38, 11.0, 1.0, 1.5), S(19), 0.55, 0, "music: drone build-up", "one sting per shot")
Mu(pluck(74, 0.5) * 0.6, S(19), 0.3); Mu(pluck(75, 0.5) * 0.6, S(20), 0.3); Mu(pluck(77, 0.5) * 0.6, S(21), 0.3)
X(fizzle(), S(19, 40), 0.8, 0.4, "torch dies (fizzle)")
X(fizzle(), S(20, 12), 0.5, 0.5); X(fizzle(), S(20, 40), 0.45, 0.6); X(fizzle(), S(20, 62), 0.5, -0.4)
A(s_hiss(2.5, 0.8), S(20, 10), 0.25, 0.3, "Shadow: faint hiss far away")
X(fizzle(), S(21, 34), 0.9, 0.2, "wall torch dies in front of her")
V(m_hmph(), S(21, 52), 0.8, 0, "Mila: angry 'hmph!' (blames the zombie)")
X(crumble(0.5) * 0.4, S(22, 6), 0.6, -0.5, "wall creaks + cracks")
X(impact(0.6), S(22, 28), 0.9, -0.5, "block pops in"); V(m_scream() * 0.7, S(22, 29), 0.6)
X(cloth(0.3), S(22, 40), 0.5); X(knock() * 0.5, S(22, 44), 0.5, 0, "pan off the hook")
V(g_hrm_q(), S(22, 34), 0.45, -0.6, "Groan (behind the wall): 'hrm?'")
X(whoosh(0.25, 600, 4000), S(23, 10), 0.6, 0.0, "pan swing")
X(clang(), S(23, 16), 1.0, -0.2, "CLANG (frying pan)"); X(twinkle(), S(23, 18), 0.5, -0.3, "stars twinkle")
V(g_oof() * 0.6, S(23, 17), 0.4, -0.6, "Groan muffled 'oof'")
X(twinkle() * 0.4, S(24, 20), 0.25, -0.3, "SILENCE 3 s (only fading twinkle)")
X(crumble(1.5), S(25, 8), 1.0, -0.3, "WALL COLLAPSES"); X(impact(1.0), S(25, 8), 0.9, -0.3, "impact kit")
V(m_scream(), S(25, 14), 0.9, 0.2)
V(g_effort(), S(25, 24), 0.7, -0.4, "Groan: growly 'hrraa' (reads like a roar to her)")
Mu(drone(33, 5.0, 0.05, 1.0) * 1.2, S(26), 0.6, 0, "music: slow-motion low drone")
sl = lp(syl("a", 2.2, 330, 260, "mila", breath=0.3, vib=0.02), 2000)
V(sl / np.abs(sl).max(), S(26, 2), 0.7, 0.1, "Mila: slowed scream")
X(tape_stop(1.4), S(27, 0), 1.0, 0, "TAPE STOP on the freeze", "everything else cut")
X(rewind((E(30) - S(28)) / FPS), S(28), 0.9, 0, "TAPE REWIND (chirps + hiss)", "colour shifts blue -> green-gold")
X(thump(60, 0.4, 0.8), E(30) - 2, 0.8, 0, "tape clunk (play)")
# ================= ACT 2 Groan's version (green-gold) =================
A(birds(22.0) + wind(22.0, 0.2), S(31), 0.4, 0, "amb: afternoon forest")
playful(S(31), E(31), 0.6, seed=4, key=65)
V(g_shy(), S(31, 46), 0.8, 0, "Groan: shy happy hum")
X(cloth(0.2), S(31, 20), 0.3)
A(lp(noise(int(SR * 3.6)), 300) * 0.3, S(32), 0.4, 0, "amb: cave room tone")
X(shimmer(3.0, 1100), S(32, 4), 0.55, 0, "crystal shimmer")
Mu(pad([65, 69, 72, 76], 3.6, 0.4, 1.0, 0.6), S(32), 0.5, 0, "music: wonder chord")
V(g_happy(), S(32, 34), 0.8, 0, "Groan: delighted 'oh-hmm'")
Mu(pad([62, 65, 69], 4.0, 1.0, 1.0), S(33), 0.4)
X(shimmer(1.2, 1600) * 0.6, S(33, 76), 0.5, 0, "realisation ding"); Mu(marimba(81), S(33, 78), 0.4); Mu(marimba(86), S(33, 84), 0.35)
V(g_hrm_q(), S(33, 78), 0.7, 0, "Groan: 'hrm!' (the lantern!)")
X(impact(0.5) * 0.5, S(34, 0), 0.4, 0, "ground tremor before the Shadow"); A(s_growl(3.6), S(34), 0.6, 0.2, "Shadow: low growl")
X(flame_suck(3.6), S(34, 0), 0.7, 0.3, "torch flame sucked in"); A(s_hiss(3.0), S(34, 10), 0.6, 0.3, "Shadow: hiss")
V(g_startle(), S(34, 32), 0.8, -0.3, "Groan: startled 'huh!'")
Mu(drone(41, 5.0, 0.5, 1.0), S(35), 0.6, 0, "music: tension drone")
A(s_hiss(4.5, 0.9), S(35), 0.4, 0.4)
V(g_sad() * 0.6, S(35, 20), 0.5, 0, "Groan: frightened whimper")
Mu(pad([53, 60, 65, 69], 2.0, 0.05, 1.5, 0.6), S(35, 80), 0.55, 0, "music: small heroic chord (decision)"); V(g_effort() * 0.7, S(35, 84), 0.6, 0, "Groan: determined grunt")
A(crickets(31.0) + wind(31.0, 0.25), S(36), 0.4, 0, "amb: night (green tint)")
for i, f in enumerate(range(S(36, 4), E(36), 10)): X(step_grass(i), f, 0.5)
Mu(pad([62, 65, 69], 3.0, 0.8, 1.0), S(36), 0.3, 0, "music: tender pluck bed")
for i, f in enumerate(range(S(36), E(38), 24)): Mu(pluck([74, 77, 81, 77][i % 4], 0.6), f, 0.22, 0.2)
for t in (8, 20, 32): X(knock(), S(37, t), 1.0, 0, "the SAME three knocks, from outside")
V(g_happy(), S(37, 42), 0.8, 0, "Groan: hopeful 'hmm-mm!' crystal up")
V(m_scream() * 0.35, S(38, 24), 0.35, 0.4, "Mila's scream, muffled inside")
V(g_hrm_q(), S(38, 32), 0.8, 0, "Groan: worried 'hrm?'")
for (n, ts) in ((39, (14, 44)), (40, (12,)), (41, (22, 46))):
    for t in ts:
        X(slam() * 0.8, S(n, t), 0.9, 0.2, "BONK: board slams behind the glass"); V(g_oof(), S(n, t + 2), 0.85, 0, "Groan: 'oof'")
        Mu(pluck(43, 0.3, 1.5), S(n, t), 0.4, 0, "music: comic tuba-pluck")
X(thump(70, 0.4, 0.5), S(41, 56), 0.8, 0, "Groan sits down hard")
playful(S(42), E(44), 0.7, seed=7, key=62, drive=True)
for i, f in enumerate(range(S(42), S(42, 40), 7)): X(step_wood(i), f, 0.4)
A(s_hiss(2.8), S(42, 10), 0.4, 0.4)
for t in (14, 22, 30): X(thump(55, 0.5, 0.3), S(43, t), 1.0, 0, "STOMP (= Mila's ceiling thump)")
V(g_effort(), S(43, 8), 0.6); V(g_effort(), S(43, 28), 0.6, 0, "Groan: shooing grunts")
X(whoosh(0.4), S(43, 18), 0.4); X(whoosh(0.4), S(43, 34), 0.4)
A(s_hiss(1.5, 1.1), S(44, 2), 0.6, 0.5, "Shadow retreats, hissing")
V(g_laugh(), S(44, 14), 0.7, 0, "Groan: proud chuckle")
X(scrape(1.0), S(44, 30), 0.8, 0, "slides down the roof"); V(g_startle(), S(44, 30), 0.8); X(thump(90, 0.3, 0.6), S(44, 47), 0.8, 0, "catches the eave")
pulse(S(45), E(46), 0.9, 6, 41)
for i, f in enumerate(range(S(45), S(45, 56), 6)): X(step_grass(i), f, 0.6)
X(flame_suck(2.0), S(45, 0), 0.6, 0.3); X(fizzle(), S(45, 50), 0.8, 0.3, "post torch eaten")
for i, f in enumerate(range(S(46), S(46, 50), 6)): X(step_grass(i), f, 0.6)
X(flame_suck(1.8), S(46, 0), 0.6, -0.3); X(fizzle(), S(46, 44), 0.8, -0.3); X(thump(80, 0.4, 0.7), S(46, 54), 0.9, 0, "Groan dives, lands face-down")
V(g_oof(), S(46, 55), 0.8)
X(flame_suck(1.6), S(47, 0), 0.7, 0.2); X(fizzle(), S(47, 40), 0.9, 0.2, "last torch eaten in front of him")
Mu(pad([57, 60, 64], 2.5, 0.1, 2.0), S(47, 44), 0.35, 0, "music: sad descending, then OUT")
for i, m_ in enumerate((69, 67, 65, 64)): Mu(marimba(m_, 0.8), S(47, 44 + 8 * i), 0.3)
V(g_sad(), S(47, 50), 0.8, 0, "Groan: sad 'hmmm...'")
A(wind(6.5, 0.35), S(48), 0.6, 0, "LOW POINT: music out, only wind + crickets")
V(g_sad() * 0.7, S(48, 60), 0.6, 0, "Groan: tiny sigh-hum")
Mu(pad([62, 69], 3.4, 2.0, 1.0, 0.1), S(49), 0.35, 0, "music: one soft note rising (decision)")
V(g_effort() * 0.6, S(49, 30), 0.6); X(crumble(0.5) * 0.4, S(49, 34), 0.5, 0, "wall cracks (other side)")
X(clang(), S(50, 20), 1.0, 0.2, "CLANG from his side"); X(twinkle(), S(50, 22), 0.6, 0, "stars"); V(g_oof(), S(50, 22), 0.9, 0, "Groan: hurt 'oof'")
Mu(drone(38, 5.5, 0.5, 0.5), S(51), 0.7, 0, "music: drone build"); A(s_growl(3.0), S(51, 6), 0.8, 0.3, "Shadow rises behind Mila")
A(s_hiss(2.5), S(51, 40), 0.7, 0.3)
X(crumble(1.5), S(52, 14), 1.0, -0.4, "wall collapse (again, from her side)"); X(impact(1.0), S(52, 14), 0.9)
V(g_effort(), S(52, 16), 0.8, -0.3, "Groan: heroic 'hrraa!'")
# ================= CLIMAX (crimson) =================
Mu(boom(3.0, 38) * 1.0, S(53), 1.0, 0, "music: FULL SCORE SLAM (after ~2 s of near silence)")
for i, f in enumerate(range(S(53), E(54), 12)):
    Mu(tom(40 + (i % 2) * 3), f, 0.6); Mu(hat(), f + 6, 0.4)
Mu(pad([50, 57, 62, 65], 7.0, 0.05, 1.0, 0.8), S(53), 0.55)
A(s_hiss(3.4, 0.8) + s_growl(3.4), S(53), 0.8, 0.2, "Shadow: hiss + growl")
V(m_gasp(), S(53, 22), 0.9, 0, "Mila: gasp as she turns")
Mu(pad([62, 65, 69, 74], 3.6, 0.6, 0.6, 0.4), S(54), 0.35, 0, "music: suspended (understanding)")
V(m_aww() * 0.6, S(54, 40), 0.45, 0, "Mila: soft 'oh...'")
X(scrape(2.0) * 0.6, S(55, 10), 0.8, 0, "crystal skids across the floorboards"); X(shimmer(2.0, 1300), S(55, 10), 0.4)
V(g_effort(), S(55, 6), 0.8, -0.3, "Groan: shove grunt")
pulse(S(56), E(58), 1.0, 6, 38); playful(S(56), E(58), 0.5, seed=9, key=62, drive=True)
for i, f in enumerate(range(S(56, 4), E(56), 5)): X(step_wood(i), f, 0.6)
A(s_hiss(3.0, 1.2), S(56, 10), 0.7, 0.4)
X(impact(0.7), S(57, 10), 0.9, 0.2, "Groan tackles the Shadow"); V(g_effort(), S(57, 12), 0.9, 0.1, "Groan: straining")
A(s_growl(2.8), S(57), 0.9, 0.3, "Shadow: thrashing growl")
V(m_effort(), S(58, 20), 0.7, 0, "Mila: reaching 'nnh'")
X(click(), S(59, 30), 1.0, 0, "CLICK (crystal seats)", "2 s of near silence around it")
X(shimmer(0.8, 2000) * 0.5, S(59, 31), 0.6)
X(blast(), S(60), 1.0, 0, "WHITE BLAST (impact kit + shimmer)"); Mu(pad([62, 69, 74, 78, 81], 4.0, 0.02, 2.0, 0.9), S(60), 0.8, 0, "music: bright choir hit")
A(s_hiss(1.5, 1.4), S(60, 4), 0.9, 0, "Shadow shrieks apart")
X(sizzle(4.5), S(61), 0.7, -0.2, "Groan's hand smokes in the light"); V(g_oof(), S(61, 6), 0.8, -0.2, "Groan: pained 'hnn'")
V(m_effort(), S(61, 34), 0.7, 0, "Mila: pulling him"); X(scrape(1.2), S(61, 34), 0.6, 0, "dragged across the floor")
Mu(pad([62, 66, 69], 4.5, 1.0, 1.0), S(61), 0.35, 0, "music: warm pad, then OUT for the word")
mersi_p = os.path.join(HERE, "knock_vo", "mersi.wav")
if os.path.exists(mersi_p):
    w = wave.open(mersi_p); a_ = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768.0; sr_ = w.getframerate(); w.close()
    a_ = np.interp(np.arange(int(len(a_) * SR / sr_)) * sr_ / SR, np.arange(len(a_)), a_)
    V(a_, S(62, 20), 1.0, 0.05, "Mila: «مرسی» (the only real word, Gemini TTS)")
V(g_hrm(), S(62, 52), 0.85, -0.1, "Groan: soft kind 'hrrmm' in reply")
Mu(pad([62, 66, 69, 74], 3.0, 1.5, 1.0), S(62, 72), 0.3)
# ================= MORNING =================
A(birds(15.5) + wind(15.5, 0.15), S(63), 0.5, 0, "amb: morning birds")
playful(S(63), S(65), 0.8, seed=12, key=62)
for t in (8, 20, 32): X(mx(knock() * 0.6, np.sin(2 * np.pi * 900 * tt_(int(SR * 0.15))) * env(int(SR * 0.15), 0.001, 0.04) * 0.3), S(64, t), 0.9, 0.2, "polite knocker x3 (gold)")
X(creak(0.8), S(64, 20), 0.6, 0, "new door opens")
V(g_shy(), S(64, 40), 0.8, 0.2, "Groan: shy 'hm-hm' (flower)"); V(m_laugh(3) * 0.7, S(64, 50), 0.7, -0.1, "Mila: little happy laugh")
Mu(pluck(38, 0.6, 1.5), S(65, 6), 0.6, 0, "music: comic low pluck (four more zombies)"); Mu(pluck(37, 0.6, 1.5), S(65, 20), 0.6)
for i, z in enumerate((0, 8, 14, 22)): V(g_hrm_q() * 0.6, S(65, 10 + z), 0.5, -0.4 + 0.25 * i, "zombies: hopeful 'hrm?' chorus" if i == 0 else "")
V(m_aww() * 0.5, S(65, 40), 0.5, 0, "Mila: '...oh.'")
X(slam(), S(66, 8), 1.0, 0, "door SHUT", "music out: deadpan hold")
V(g_hrm_q() * 0.6, S(66, 24), 0.45, 0.3, "zombies murmur to each other"); V(g_hrm_q() * 0.5, S(66, 36), 0.45, -0.3)
X(creak(0.6), S(66, 60), 0.7, 0, "door reopens"); V(m_laugh(6), S(66, 64), 0.9, 0, "Mila: laughs, waves them in")
for i in range(4): V(g_happy() * 0.6, S(66, 68 + 3 * i), 0.5, -0.4 + 0.25 * i)
Mu(sting([62, 66, 69, 74, 78], 1.0), S(66, 66), 0.8, 0, "music: happy button sting")
playful(S(66, 68), E(66), 0.7, seed=13, key=62, drive=True)

# ---------------- mix ----------------
music = BUS["mus"]
# music drops: low point, punchlines, before hits (near-silence), the word
for (f0, f1) in ((S(8, 18), E(8)), (S(17), E(17)), (S(23, 14), E(24)), (S(27), E(30)), (S(48), E(48)), (S(50, 18), E(50)), (E(52) - 46, S(53) - 1), (S(59), E(59)), (S(62), S(62, 70)), (S(66, 8), S(66, 64))):
    a, b = fr(f0), fr(f1); r = int(0.15 * SR)
    g = np.ones(N); g[a:b] = 0.0
    g[max(0, a - r):a] = np.linspace(1, 0, a - max(0, a - r)); music *= g[:, None]
# the freeze stops everything except the tape effects
for nm in ("amb", "vox"):
    a, b = fr(S(27)), fr(E(30)); BUS[nm][a:b] *= 0.0
duck = np.convolve(np.abs(BUS["vox"][:, 0]) > 0.02, np.ones(int(0.2 * SR)) / int(0.2 * SR), mode="same")
music *= (1 - 0.45 * np.clip(duck, 0, 1))[:, None]
mix = BUS["vox"] * 0.9 + BUS["sfx"] * 0.6 + BUS["amb"] * 0.35 + music * 0.38
mix[fr(5030):] *= np.linspace(1, 0, len(mix) - fr(5030))[:, None]
mix = mix[: int(NFR / FPS * SR)]
rms = np.sqrt(np.mean(mix ** 2)); target = 10 ** (float(os.environ.get("RMS_DB", "-22")) / 20)
mix *= target / (rms + 1e-9)
mix = 0.97 * np.tanh(mix / 0.97)                        # soft limiter: peaks never pass -0.3 dBFS
out = sys.argv[1] if len(sys.argv) > 1 else "sound.wav"
w = wave.open(out, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
print("wrote", out, round(len(mix) / SR, 2), "s, rms dBFS", round(20 * np.log10(np.sqrt(np.mean(mix ** 2))), 1), "peak", round(float(np.abs(mix).max()), 3), "cues", len(CUES))
if os.environ.get("CUES"):
    with open(os.environ["CUES"], "w") as fh:
        fh.write("| time | frame | shot | layer | cue | note |\n|---|---|---|---|---|---|\n")
        def shot_n(f): return next((i + 1 for i, (a, b) in enumerate(SH) if a <= f <= b), 66)
        for (f, bus, nm, note) in sorted(CUES):
            s_ = (f - 1) / FPS; fh.write("| %d:%05.2f | %d | %d | %s | %s | %s |\n" % (s_ // 60, s_ % 60, f, shot_n(f), bus, nm, note))
