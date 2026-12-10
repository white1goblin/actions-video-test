# "Only Sound" soundtrack. Everything is synthesised here (numpy/scipy, seeded) except the helicopter:
# Freesound 826127 "Helicopter Circling and Flyby (stereo)" by RealSquink, CC0 (see CREDITS.txt).
# usage: python3 sound.py heli.(wav|mp3) out.wav
import sys, os, math, subprocess, numpy as np
from scipy import signal
from scipy.io import wavfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import stable as ST
SR = 48000; FPS = 24
DUR = ST.TOTAL / FPS
N = int(DUR * SR)
OUT = np.zeros((N, 2), np.float64)
rng = np.random.RandomState(7)
def db(x): return 10 ** (x / 20.0)
def t0(sid, T=0.0): return ST.START[sid] / FPS + T
def shot_len(sid): return ST.shot_info(sid)[2] / FPS
def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'); return signal.sosfilt(sos, x, axis=0)
def lp(x, f, order=2):
    sos = signal.butter(order, f, 'lowpass', fs=SR, output='sos'); return signal.sosfilt(sos, x, axis=0)
def hp(x, f, order=2):
    sos = signal.butter(order, f, 'highpass', fs=SR, output='sos'); return signal.sosfilt(sos, x, axis=0)
def noise(n, seed=None):
    r = np.random.RandomState(seed) if seed is not None else rng; return r.normal(0, 1, n)
def brown(n, seed=None):
    x = np.cumsum(noise(n, seed)); x = hp(x, 15); return x / (np.abs(x).max() + 1e-9)
def env_ad(n, a, d):
    t = np.arange(n) / SR; return (1 - np.exp(-t / max(a, 1e-4))) * np.exp(-t / max(d, 1e-4))
def put(sig, at, gain_db=0.0, pan=0.0):
    """mono or stereo sig placed at time 'at' seconds; pan -1..1 (equal power)"""
    i = int(at * SR)
    if i >= N: return
    s = np.asarray(sig, np.float64)
    if s.ndim == 1:
        a = (pan + 1) * math.pi / 4; s = np.stack([s * math.cos(a), s * math.sin(a)], 1)
    j = min(N, i + len(s)); i0 = max(0, i)
    OUT[i0:j] += s[i0 - i:j - i] * db(gain_db)
def seg(a, b):
    return int(max(0.0, a) * SR), int(min(DUR, b) * SR)
def fade(n, fi=0.3, fo=0.3):
    e = np.ones(n); a = int(fi * SR); b = int(fo * SR)
    if a: e[:a] = np.linspace(0, 1, a)
    if b: e[-b:] = np.minimum(e[-b:], np.linspace(1, 0, b))
    return e

# ------------------------------------------------------------------ sound sources
def roomtone(a, b, kind, gain):
    i, j = seg(a, b); n = j - i
    if n <= 0: return
    x = brown(n, int(a * 10) + 1) * 0.6 + lp(noise(n, int(a * 10) + 2), 1200) * 0.15
    if kind == 'stairs': x = x + bp(noise(n, int(a) + 5), 180, 700) * 0.25          # hollow shaft air
    if kind == 'service': x = x + bp(noise(n, int(a) + 6), 90, 300) * 0.4
    if kind == 'roof':
        t = np.arange(n) / SR; g = 0.55 + 0.45 * np.sin(2 * math.pi * 0.11 * t + 1.0) * np.sin(2 * math.pi * 0.037 * t)
        x = bp(noise(n, int(a) + 9), 150, 2500) * g * 0.9 + brown(n, int(a) + 11) * 0.5
    x = x / (np.sqrt((x ** 2).mean()) + 1e-9)
    st = np.stack([x, np.roll(x, 337)], 1) * fade(n, 0.25, 0.25)[:, None]
    OUT[i:j] += st * db(gain)
def drip(at, gain=-20, pan=-0.3, wet=True):
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 1150 + 900 * np.exp(-t / 0.02)
    s = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t / 0.045)
    s += 0.3 * np.sin(2 * math.pi * 2600 * t) * np.exp(-t / 0.012)
    s += 0.2 * bp(noise(n, int(at * 100)), 2000, 6000) * np.exp(-t / 0.004)
    put(s, at, gain, pan)
    if wet: put(lp(s, 1800) * 0.5, at + 0.07, gain - 8, -pan)
def sock_step(at, gain=-30, pan=0.0, heavy=1.0):
    n = int(0.16 * SR); t = np.arange(n) / SR
    s = lp(noise(n, int(at * 1000) % 99991), 380) * np.exp(-t / (0.03 * heavy)) * 3.0
    s += 0.5 * bp(noise(n, int(at * 977) % 99991), 900, 3500) * np.exp(-t / 0.02) * 0.3     # fabric
    s += 0.4 * np.sin(2 * math.pi * 70 * t) * np.exp(-t / 0.025) * heavy
    put(s, at, gain, pan)
def bare_slap(at, gain=-24, pan=0.0):
    n = int(0.2 * SR); t = np.arange(n) / SR
    s = bp(noise(n, int(at * 1001) % 99991), 500, 4000) * np.exp(-t / 0.012) * 1.5
    s += lp(noise(n, int(at * 503) % 99991), 250) * np.exp(-t / 0.05) * 2.5
    s += 0.5 * np.sin(2 * math.pi * 60 * t) * np.exp(-t / 0.04)
    put(s, at, gain, pan)
def zbreath(a, b, gain=-26, pan=0.0, rate=0.45, seed=1, growl=0.3):
    """wet, rattling zombie breathing (in/out rasp + irregular low glottal pulses)"""
    i, j = seg(a, b); n = j - i
    if n <= 0: return
    t = np.arange(n) / SR; r = np.random.RandomState(seed)
    ph = 2 * math.pi * rate * t + 0.6 * np.sin(2 * math.pi * 0.13 * t + seed)
    envb = np.clip(np.sin(ph), 0, 1) ** 1.5 + 0.6 * np.clip(-np.sin(ph), 0, 1) ** 2
    rasp = bp(noise(n, seed), 250, 1800) * (1 + 0.8 * np.sin(2 * math.pi * 23 * t + r.uniform(0, 6)))
    f0 = 62 + 18 * np.sin(2 * math.pi * 0.3 * t + seed) + 6 * lp(noise(n, seed + 3), 6) * 30
    pulses = signal.sawtooth(2 * math.pi * np.cumsum(f0) / SR) * (0.5 + 0.5 * (lp(noise(n, seed + 4), 9) * 20).clip(-1, 1))
    voice = bp(pulses, 120, 900) * growl
    s = (rasp * 0.7 + voice) * envb
    s = s / (np.sqrt((s ** 2).mean()) + 1e-9) * fade(n, 0.4, 0.4)
    put(s, a, gain, pan)
def groan(at, dur=1.2, gain=-20, pan=0.0, seed=3, f=85):
    n = int(dur * SR); t = np.arange(n) / SR
    f0 = f * (1 + 0.25 * np.sin(math.pi * t / dur)) + 8 * lp(noise(n, seed), 8) * 40
    x = signal.sawtooth(2 * math.pi * np.cumsum(f0) / SR)
    x = x * (1 + 0.5 * bp(noise(n, seed + 1), 20, 60) * 8).clip(0, 2)
    y = sum(bp(x, fc * 0.8, fc * 1.25) * g for fc, g in ((420, 1.0), (900, 0.6), (2300, 0.25)))
    y += bp(noise(n, seed + 2), 300, 2500) * 0.25
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.8
    y = y * e; y /= (np.sqrt((y ** 2).mean()) + 1e-9)
    put(y, at, gain, pan)
def sniff(at, gain=-24, pan=0.0, k=3):
    for m in range(k):
        n = int(0.09 * SR); t = np.arange(n) / SR
        put(bp(noise(n, int(at * 100) + m), 1500, 6000) * np.sin(np.pi * t / 0.09), at + m * 0.14, gain, pan)
def her_breath(a, b, gain=-36, rate=0.27, hold=None, seed=21, shaky=0.3):
    """her own breathing, close and centred. hold = list of (t0, t1) absolute times where she holds it"""
    i, j = seg(a, b); n = j - i
    if n <= 0: return
    t = np.arange(n) / SR
    ph = 2 * math.pi * rate * t + 0.4 * np.sin(2 * math.pi * 0.07 * t)
    e = np.clip(np.sin(ph), 0, 1) ** 2 * 0.8 + np.clip(-np.sin(ph), 0, 1) ** 2
    e *= 1 + shaky * np.sin(2 * math.pi * 9 * t) * (np.sin(ph) > 0)
    x = bp(noise(n, seed), 400, 3200) * 0.7 + bp(noise(n, seed + 1), 1500, 6000) * 0.3
    s = x * e
    if hold:
        h = np.ones(n)
        for h0, h1 in hold:
            k0, k1 = int((h0 - a) * SR), int((h1 - a) * SR); k0 = max(0, k0); k1 = min(n, k1)
            if k1 > k0:
                r = min(int(0.15 * SR), (k1 - k0) // 2)
                h[k0:k1] = 0; h[k0:k0 + r] = np.linspace(1, 0, r); h[k1 - r:k1] = np.linspace(0, 1, r)
        s *= h
    s = s / (np.sqrt((s ** 2).mean()) + 1e-9) * fade(n, 0.3, 0.3)
    put(s, a, gain, 0.0)
def heartbeat(a, b, bpm=88, gain=-26):
    tt = a
    while tt < b:
        for k, g in ((0, 0), (0.28, -4)):
            n = int(0.25 * SR); t = np.arange(n) / SR
            s = np.sin(2 * math.pi * (48 + 20 * np.exp(-t / 0.03)) * t) * np.exp(-t / 0.07)
            put(lp(s, 160), tt + k, gain + g)
        tt += 60.0 / bpm
def buzz(a, b, gain=-22, pan=0.0, surface='pocket'):
    i, j = seg(a, b); n = j - i
    if n <= 0: return
    t = np.arange(n) / SR
    x = signal.square(2 * math.pi * 172 * t, 0.35) * 0.6 + np.sin(2 * math.pi * 172 * t)
    x *= 1 + 0.3 * np.sin(2 * math.pi * 31 * t)
    if surface == 'pocket': x = lp(x, 450) * 1.6
    elif surface == 'wood': x = x + 0.6 * bp(signal.square(2 * math.pi * 344 * t) * (np.sin(2 * math.pi * 5 * t) > -0.2), 600, 3000)
    else: x = lp(x, 1500)
    x *= fade(n, 0.015, 0.03)
    put(x / (np.abs(x).max() + 1e-9), a, gain, pan)
RING_NOTES = [76, 79, 83, 81, 79, 76, 74, 76]     # self-written marimba-ish ringtone (MIDI notes)
def ringtone(a, b, gain=-18, pan=0.0, muffle=None, dist=None):
    """muffle: Hz lowpass or None; dist: function(t_abs)->gain dB added"""
    i, j = seg(a, b); n = j - i
    if n <= 0: return
    x = np.zeros(n); t_ = 0.0; k = 0
    while t_ < (j - i) / SR:
        m = RING_NOTES[k % len(RING_NOTES)]; f = 440 * 2 ** ((m - 69) / 12)
        nn = int(0.32 * SR); tt = np.arange(nn) / SR
        note = (np.sin(2 * math.pi * f * tt) + 0.35 * np.sin(2 * math.pi * 4 * f * tt) * np.exp(-tt / 0.02) + 0.2 * np.sin(2 * math.pi * 2 * f * tt)) * np.exp(-tt / 0.12)
        s0 = int(t_ * SR); s1 = min(n, s0 + nn); x[s0:s1] += note[:s1 - s0]
        t_ += 0.16 if (k % 8) != 7 else 0.8; k += 1
    x = hp(x, 500) * 0.8           # tiny phone speaker
    if muffle: x = lp(x, muffle, 4)
    if dist is not None:
        ta = a + np.arange(n) / SR; x = x * db(np.array([dist(v) for v in ta[::480]]).repeat(480)[:n])
    x *= fade(n, 0.01, 0.05)
    put(x, a, gain, pan)
def click(at, gain=-18, pan=0.25):
    n = int(0.05 * SR); t = np.arange(n) / SR
    s = bp(noise(n, 5), 1500, 7000) * np.exp(-t / 0.003) + 0.5 * np.sin(2 * math.pi * 1800 * t) * np.exp(-t / 0.006)
    put(s, at, gain, pan)
def tick(at, gain=-26):
    n = int(0.04 * SR); t = np.arange(n) / SR
    put(np.sin(2 * math.pi * 172 * t) * np.exp(-t / 0.01), at, gain)
def creak(at, dur=0.9, gain=-18, pan=0.0, seed=4):
    """stick-slip door hinge: pulse train with wandering rate through resonances"""
    n = int(dur * SR); t = np.arange(n) / SR; r = np.random.RandomState(seed)
    rate = 140 + 90 * np.sin(math.pi * t / dur) + 40 * lp(r.normal(0, 1, n), 4) * 30
    ph = np.cumsum(rate) / SR; pulses = (np.diff(np.floor(ph), prepend=0) > 0).astype(float)
    pulses *= 0.6 + 0.4 * r.uniform(0, 1, n)
    y = sum(bp(pulses, fc * 0.9, fc * 1.1) * g for fc, g in ((380, 1.0), (760, 0.7), (1450, 0.5), (2900, 0.25)))
    y *= np.sin(np.pi * t / dur) ** 0.5; y /= (np.abs(y).max() + 1e-9)
    put(y, at, gain, pan)
def chain_clink(at, gain=-22, pan=0.0, seed=0):
    r = np.random.RandomState(seed); n = int(0.25 * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for f in r.uniform(2200, 6500, 4): s += np.sin(2 * math.pi * f * t + r.uniform(0, 6)) * np.exp(-t / r.uniform(0.03, 0.09))
    s += bp(noise(n, seed + 7), 3000, 9000) * np.exp(-t / 0.004)
    put(s / 4, at, gain, pan)
def chain_rattle(a, b, gain=-22, pan=0.1, rate=14.0, seed=3):
    r = np.random.RandomState(seed); tt = a
    while tt < b:
        chain_clink(tt, gain + r.uniform(-6, 0), pan + r.uniform(-0.1, 0.1), seed=int(tt * 1000) % 9973)
        tt += r.exponential(1.0 / rate)
def crunch(at, gain=-12, pan=0.0):
    r = np.random.RandomState(11)
    n = int(0.5 * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for k in range(60):
        p = int(r.exponential(0.06) * SR)
        if p >= n - 2000: continue
        m = int(r.uniform(0.002, 0.012) * SR)
        s[p:p + m] += bp(r.normal(0, 1, m), 2500, 9000) * r.uniform(0.3, 1.0) * np.exp(-np.arange(m) / (m / 3))
        for f in r.uniform(3000, 8000, 2): s[p:p + 1500] += 0.25 * np.sin(2 * math.pi * f * np.arange(1500) / SR) * np.exp(-np.arange(1500) / 300)
    s += lp(noise(n, 13), 300) * np.exp(-t / 0.06) * 1.5
    put(s / (np.abs(s).max() + 1e-9), at, gain, pan)
def thud(at, gain=-16, pan=0.0, f=55):
    n = int(0.4 * SR); t = np.arange(n) / SR
    s = np.sin(2 * math.pi * f * t) * np.exp(-t / 0.09) + lp(noise(n, int(at)), 300) * np.exp(-t / 0.04) * 0.8
    put(s, at, gain, pan)
def card_hit(at, gain=-10):
    n = int(4.0 * SR); t = np.arange(n) / SR
    s = np.sin(2 * math.pi * (34 + 30 * np.exp(-t / 0.08)) * t) * np.exp(-t / 1.1)
    s += lp(noise(n, 17), 900) * np.exp(-t / 0.15) * 0.5
    s += bp(noise(n, 18), 80, 400) * np.exp(-t / 1.6) * 0.25          # long low tail
    put(np.stack([s, np.roll(s, 240)], 1), at, gain)
def whoosh(at, dur=0.8, gain=-24, pan=0.0):
    n = int(dur * SR); t = np.arange(n) / SR
    x = noise(n, int(at * 10)); fc = 300 + 2500 * np.sin(np.pi * t / dur)
    y = np.zeros(n)
    for k in range(0, n, 2400):
        sl = slice(k, min(n, k + 2400)); f = float(fc[k]); y[sl] = bp(x[sl], f * 0.7, f * 1.3)
    put(y * np.sin(np.pi * t / dur), at, gain, pan)
def fabric(at, dur=0.4, gain=-32, pan=0.0):
    n = int(dur * SR); t = np.arange(n) / SR
    put(bp(noise(n, int(at * 33) % 9973), 1200, 6000) * np.sin(np.pi * t / dur) ** 2, at, gain, pan)

# ------------------------------------------------------------------ helicopter (Freesound 826127, CC0)
def load_heli(path):
    if not path.endswith('.wav'):
        w = '/tmp/heli48.wav'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-ac', '2', '-ar', str(SR), w], check=True); path = w
    sr, a = wavfile.read(path); a = a.astype(np.float64) / 32768.0
    assert sr == SR
    return a
def heli(path):
    a = load_heli(path)
    # the recording's loudest flyby peaks at ~275 s; place it at the searchlight flash (s28 T=3.35)
    t_peak = t0('s28', 3.35); src_peak = 275.0
    A = t0('s24'); B = min(DUR, t0('s30', 2.5))
    s0 = int((src_peak - (t_peak - A)) * SR); n = int((B - A) * SR)
    x = a[s0:s0 + n].copy()
    # normalise: loudest 400 ms RMS of the used span -> -14 dBFS
    w = int(0.4 * SR); r = np.sqrt(signal.convolve((x ** 2).mean(1), np.ones(w) / w, 'same'))
    x *= db(-14) / (r.max() + 1e-9)
    ta = A + np.arange(n) / SR
    # scene 8: through the roof door -> low-passed, quieter; opens up as the doors crack (s26 T>5.4)
    door_open = np.clip((ta - t0('s26', 5.4)) / 0.6, 0, 1) * 0.35 + np.clip((ta - t0('s27')) / 0.25, 0, 1) * 0.65
    muff = lp(x, 320, 4) * 1.8; muff2 = lp(x, 1400, 2)
    y = muff * (1 - door_open[:, None]) + (muff2 * (1 - np.clip(door_open * 2.5 - 1.5, 0, 1))[:, None] + x * np.clip(door_open * 2.5 - 1.5, 0, 1)[:, None]) * door_open[:, None]
    g = np.ones(n)
    s8 = ta < t0('s27')
    g[s8] = db(-8)                                  # muffled level in the stairwell
    pk = np.exp(-((ta - t0('s26', 2.6)) / 1.0) ** 2)   # beam/rotor pass in s26
    g *= 1 + 0.8 * pk * s8
    g *= np.clip((ta - A) / 2.0, 0, 1)                # fades in under s24
    # scene 9: open and loud; leaves during s29 -> fade out by s30 2.5 s
    lv = np.clip(1 - (ta - t0('s29', 1.0)) / (t0('s30', 2.5) - t0('s29', 1.0)), 0, 1) ** 1.6
    g *= np.where(ta > t0('s29', 1.0), lv, 1.0)
    y *= g[:, None]
    i = int(A * SR); OUT[i:i + n] += y

# ------------------------------------------------------------------ the score, shot by shot
def build(heli_path):
    # room tones per set
    sets = {'L': ('room', -52), 'B': ('room', -54), 'E': ('room', -52), 'S': ('stairs', -48), 'V': ('service', -46), 'R': ('roof', -40)}
    for sid, scn, nfr, st in ST.SHOTS:
        if st: k, g = sets[st]; roomtone(t0(sid) - 0.05, t0(sid) + nfr / FPS + 0.05, k, g)
    # SCENE 1: laundry, hand over her mouth, a barefoot zombie crosses, the phone buzzes in her pocket
    her_breath(t0('s01'), t0('card1'), -44, rate=0.3, hold=[(t0('s02', 1.2), t0('s02', 6.2))], seed=31, shaky=0.6)
    zb = t0('s02', 0.6)
    for k in range(9): bare_slap(zb + 0.62 * k, -30 + min(10, 3 * k) - max(0, k - 5) * 3, pan=-0.6 + 0.17 * k)
    zbreath(t0('s02', 0.4), t0('s03', 1.5), -30, pan=0.0, rate=0.5, seed=2)
    heartbeat(t0('s02', 1.0), t0('s03', 3.5), 96, -30)
    for a, b in ((0.25, 0.85), (1.25, 1.85), (2.25, 2.6)): buzz(t0('s03', a), t0('s03', b), -22, 0.15, 'pocket')
    groan(t0('s03', 1.0), 1.4, -26, pan=0.5, seed=5)
    # card 1 "15 minutes earlier"
    card_hit(t0('card1', 0.25), -19)
    # SCENE 2: bedroom; phone vibrates on the nightstand (alert), she reads it, power is out (switch does nothing)
    buzz(t0('s04', 0.35), t0('s04', 1.4), -20, 0.3, 'wood')
    her_breath(t0('s04'), t0('s07'), -42, rate=0.26, seed=41, shaky=0.2)
    fabric(t0('s04', 0.6), 0.5, -34)
    tick(t0('s05', 5.7), -30)                                     # screen off
    click(t0('s06', 1.0), -16, 0.3); click(t0('s06', 1.6), -19, 0.3)   # flicks the switch: nothing
    for k in range(3): bare_slap(t0('s06', 2.9 + 0.55 * k), -40, pan=0.6)   # something moves outside the door
    groan(t0('s06', 4.3), 1.0, -36, pan=0.6, seed=8, f=75)
    # SCENE 3: peephole, the neighbour in the hall; a drop from the tap makes it jerk round
    zbreath(t0('s07'), t0('s09', 2.6), -38, pan=0.0, rate=0.42, seed=4, growl=0.4)
    her_breath(t0('s07'), t0('s10'), -44, hold=[(t0('s08', 2.3), t0('s09', 1.0))], seed=51)
    heartbeat(t0('s08', 2.4), t0('s09', 2.6), 104, -28)
    for k in range(3): drip(t0('s08', 2.4 + 1.1 * k), -18 if k == 0 else -22, -0.4)
    sniff(t0('s08', 3.1), -34); groan(t0('s08', 2.75), 0.6, -32, seed=9, f=95)
    for k in range(6): drip(t0('s09', 1.1 * k + 1.1), -22, -0.4)
    for k in range(4): bare_slap(t0('s09', 0.9 + 0.7 * k), -38 - 3 * k, pan=0.4 + 0.1 * k)     # it shuffles off
    for k in range(4): sock_step(t0('s09', 3.0 + 0.5 * k), -36)
    fabric(t0('s09', 5.2), 0.8, -32, 0.2)                          # towel
    # SCENE 4: sock off, phone to silent, braids tucked, the door creaks
    fabric(t0('s10', 0.8), 1.2, -34); fabric(t0('s10', 2.0), 0.6, -36)
    her_breath(t0('s10'), t0('s14'), -45, seed=61, hold=[(t0('s13', 1.2), t0('s13', 4.2))])
    tick(t0('s11', 0.6), -22)
    fabric(t0('s12', 0.4), 0.9, -34, -0.2); fabric(t0('s12', 1.8), 1.2, -34, 0.2)
    creak(t0('s13', 1.3), 0.9, -20, 0.2, seed=4); creak(t0('s13', 3.8), 1.2, -19, 0.2, seed=6)
    heartbeat(t0('s13', 1.3), t0('s14', 0.5), 100, -30)
    # SCENE 5: stairwell, zombies sitting on the steps; the braid slips
    zbreath(t0('s14'), t0('s17'), -34, pan=-0.3, rate=0.33, seed=12, growl=0.2)
    zbreath(t0('s14'), t0('s17'), -38, pan=0.4, rate=0.29, seed=13, growl=0.2)
    zbreath(t0('s15', 2.0), t0('s17'), -32, pan=-0.1, rate=0.37, seed=14, growl=0.3)
    for k in range(7): sock_step(t0('s14', 3.2 + 0.45 * k), -34, pan=0.05 * (-1) ** k)
    for k in range(10): sock_step(t0('s15', 0.5 + 0.6 * k), -35, pan=0.05 * (-1) ** k)
    her_breath(t0('s14'), t0('s17'), -44, seed=71, hold=[(t0('s16', 1.4), t0('s16', 4.6))], shaky=0.5)
    heartbeat(t0('s16', 0.5), t0('s17', 0.5), 112, -26)
    fabric(t0('s16', 1.15), 0.6, -30, 0.3)                         # braid slides off the jacket
    fabric(t0('s16', 1.65), 0.3, -34, 0.35)                        # the tip brushes the rail
    sniff(t0('s16', 2.4), -30, 0.35); groan(t0('s16', 3.0), 0.7, -36, 0.35, seed=15, f=70)
    for k in range(3): sock_step(t0('s16', 4.8 + 0.45 * k), -36)
    # SCENE 6: floor 5 corridor; she steps on a photo frame, glass crunches, they rise, she runs
    for k in range(5): sock_step(t0('s17', 0.4 + 0.6 * k), -36)
    crunch(t0('s18', 1.45), -10)
    groan(t0('s18', 2.0), 1.6, -22, -0.3, seed=21, f=80); groan(t0('s18', 2.4), 1.4, -26, 0.3, seed=22, f=92)
    heartbeat(t0('s18', 1.6), t0('s20'), 128, -24)
    groan(t0('s19', 0.6), 1.5, -20, -0.2, seed=23, f=78)
    for k in range(12): bare_slap(t0('s19', 1.3 + 0.37 * k), -28 + (k % 2) * 2, pan=-0.4 + 0.07 * k)
    for k in range(int((shot_len('s19') - 1.0) * 2.6)): sock_step(t0('s19', 1.0 + k / 2.6), -26, heavy=1.4)
    her_breath(t0('s18', 1.6), t0('s20'), -32, rate=1.1, seed=81, shaky=0.8)
    zbreath(t0('s19', 1.0), t0('s20'), -28, pan=-0.3, rate=0.7, seed=24, growl=0.6)
    # SCENE 7: laundry again; Mom calls (emergency bypass); she slides the ringing phone out of the door, they follow it
    her_breath(t0('s20'), t0('s24'), -40, rate=0.45, seed=91, shaky=0.6, hold=[(t0('s21', 0.4), t0('s22', 3.0))])
    zbreath(t0('s21'), t0('s22', 2.0), -30, pan=-0.4, rate=0.4, seed=31, growl=0.3)
    zbreath(t0('s21'), t0('s22', 2.0), -33, pan=0.4, rate=0.35, seed=32, growl=0.3)
    for a, b in ((0.4, 1.3), (2.0, 2.9), (3.6, 4.5), (5.2, 6.0)): buzz(t0('s21', a), t0('s21', b), -28, -0.2, 'hand')
    ringtone(t0('s21', 0.4), t0('s22', 1.55), -20, -0.15)
    def away(ta):
        u = max(0.0, ta - t0('s22', 1.55))
        return -min(30.0, 7.0 * u) if ta < t0('s23') else -40
    ringtone(t0('s22', 1.55), t0('s23', 2.0), -20, -0.3, muffle=None, dist=away)
    for k in range(6): chain_clink(t0('s22', 1.55 + 0.17 * k), -36, -0.3, seed=k)     # the phone skids on tiles
    heartbeat(t0('s21', 0.5), t0('s23'), 116, -26)
    groan(t0('s22', 2.0), 1.2, -18, -0.3, seed=33, f=88); groan(t0('s22', 2.2), 1.1, -21, 0.3, seed=34, f=74)
    for k in range(10): bare_slap(t0('s22', 2.1 + 0.36 * k), -24 - 2.2 * k, pan=-0.2 - 0.07 * k)
    for k in range(9): bare_slap(t0('s22', 2.3 + 0.4 * k), -26 - 2.2 * k, pan=0.3 - 0.09 * k)
    for k in range(int(shot_len('s23') * 2.2)):                         # palms on the tiles while crawling
        sock_step(t0('s23', k / 2.2 + 0.1), -38, pan=0.15 * (-1) ** k, heavy=0.6)
    # SCENE 8: service stairs to the roof, limping; the chain; the rotor beyond the door
    for k in range(9): sock_step(t0('s24', 0.3 + 0.55 * k), -32 if k % 2 else -28, heavy=1.4 if k % 2 == 0 else 0.8)
    her_breath(t0('s24'), t0('s27'), -38, rate=0.5, seed=101, shaky=0.6)
    fabric(t0('s24', 0.5), 4.0, -38, 0.4)                          # hand sliding on the rail
    chain_clink(t0('s25', 2.5), -26, 0.1, seed=55); chain_clink(t0('s25', 2.62), -29, 0.1, seed=56)
    chain_rattle(t0('s26', 2.6), t0('s26', 5.1), -24, 0.1, rate=11)
    chain_clink(t0('s26', 5.2), -18, 0.15, seed=77); thud(t0('s26', 5.25), -26, 0.15, 110)     # lock drops
    creak(t0('s26', 5.4), 0.8, -24, 0.0, seed=8)
    # SCENE 9: the roof, waving at the helicopter, the searchlight, it leaves
    for k in range(5): sock_step(t0('s27', 0.2 + 0.5 * k), -32)
    for k in range(int(5.0 * 2.8)): sock_step(t0('s28', k / 2.8), -26, heavy=1.3)
    her_breath(t0('s27'), t0('s30'), -30, rate=0.9, seed=111, shaky=0.9)
    whoosh(t0('s28', 3.0), 0.9, -26)
    thud(t0('s29', 1.6), -16, 0.0, 60)                             # drops to her knees
    # SCENE 10: silence after the rotor; a phone ringing somewhere, getting closer
    her_breath(t0('s30'), t0('card2'), -40, rate=0.35, seed=121, shaky=0.7, hold=[(t0('s30', 3.0), t0('card2'))])
    ringtone(t0('s30', 1.0), t0('s31'), -22, 0.4, muffle=900, dist=lambda ta: -30 + 18 * min(1.0, (ta - t0('s30', 1.0)) / 5.0))
    ringtone(t0('s31'), t0('s31', 3.75), -20, 0.2, muffle=2600, dist=lambda ta: -12 + 8 * min(1.0, (ta - t0('s31')) / 3.5))
    for k in range(5): bare_slap(t0('s30', 3.6 + 0.55 * k), -40 + 2.5 * k, pan=0.5)
    heartbeat(t0('s30', 2.0), t0('s31', 3.75), 120, -24)
    # card 2
    card_hit(t0('card2', 0.4), -17); card_hit(t0('card2', 2.4), -23)
    heli(heli_path)

if __name__ == '__main__':
    hp_ = sys.argv[1]; out = sys.argv[2]
    build(hp_)
    # hard cut to silence where the picture fades to black at the end of s31 (fadeout 3.5-4.0) is kept by the cues;
    # master: gentle soft-limit, peak -1 dBFS
    x = OUT
    pk = np.abs(x).max(); print('pre-limit peak %.2f dBFS' % (20 * math.log10(pk + 1e-12)))
    x = np.tanh(x / db(-3)) * db(-3)
    x *= db(-1) / (np.abs(x).max() + 1e-12)
    wavfile.write(out, SR, (x * 32767).astype(np.int16))
    print('wrote', out, x.shape[0] / SR, 's')
