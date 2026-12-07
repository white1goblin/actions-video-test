# Floor Zero ep1 — shared timeline (pure python/numpy; imported by Blender scenes AND by the audio builder so SFX stay in sync)
import math, numpy as np
FPS = 24; NFR = 1438                       # 59.92 s (< 60 s)
SCENES = [(1, 0, 192), (2, 192, 408), (3, 408, 600), (4, 600, 888), (5, 888, 1176), (6, 1176, NFR)]
CLIP_OFF = 36                              # S1: approved 120-frame clip reused at global frames 36..155 (clip t = g/24 - 1.5)
def scene_of(f):
    for n, a, b in SCENES:
        if a <= f < b: return n
    return 6

def ease(a, b, t):
    if t <= a: return 0.0
    if t >= b: return 1.0
    x = (t - a) / (b - a); return x * x * (3 - 2 * x)

# ---------------------------------------------------------------- voice placement (file start times, s)
VOICE = {1: 8.15, 2: 14.20, 3: 20.00, 4: 49.15, 5: 58.35}
BLACK_END = 58.20                          # picture + all sound cut to black here (S6)
FLICKER_S1 = (5.85, 6.10)                  # music cut
ELEV_DIE = 21.70
DOORS_OPEN_S2 = (11.25, 12.25)
CR_BLACKOUT = (18.15, 18.95)
KNOCKS_S4 = [36.0, 36.42, 36.84]
KNOCKS_S6 = [51.30, 52.20, 53.10]
SLAM = 35.20; LOCK = 35.62
EXIT_OPEN = (53.90, 54.75)

# ---------------------------------------------------------------- run (S3 end + S4): speed profile -> x(t), step phase
_VK = [(22.55, 0.0), (23.3, 2.7), (27.9, 2.9), (28.25, 2.3), (29.35, 2.3), (29.8, 3.5), (33.3, 3.5), (33.95, 1.1), (34.35, 0.0)]
_T = np.arange(22.0, 38.0, 1 / 240.0)
def _vel(t):
    if t <= _VK[0][0] or t >= _VK[-1][0]: return 0.0
    for (a, va), (b, vb) in zip(_VK, _VK[1:]):
        if a <= t <= b: return va + (vb - va) * ease(a, b, t)
    return 0.0
_v = np.array([_vel(t) for t in _T]); _x = np.concatenate([[0], np.cumsum((_v[1:] + _v[:-1]) / 2 / 240.0)])
X0 = 0.05; _scale = (29.55 - X0) / np.interp(33.95, _T, _x)      # reach the door line (x 29.55) at 33.95 s
_x = X0 + _x * _scale; _v = _v * _scale
_cad = np.where(_v > 0.05, 1.25 + 0.48 * _v, 0.0)                # steps per second
_ph = np.concatenate([[0], np.cumsum((_cad[1:] + _cad[:-1]) / 2 / 240.0)])
def run_x(t): return float(np.interp(t, _T, _x))
def run_v(t): return float(np.interp(t, _T, _v))
def run_phase(t): return float(np.interp(t, _T, _ph))
def run_y(t):
    x = run_x(t); return 1.10 + (1.72 - 1.10) * ease(0.05, 2.2, x)
def footsteps():
    """her footstep times (phase crosses integer+0.5 -> foot strike)"""
    out = []; ph = _ph
    for k in range(int(ph.max()) + 1):
        tgt = k + 0.5
        i = np.searchsorted(ph, tgt)
        if 0 < i < len(ph) and _T[i] < 34.4: out.append(float(_T[i]))
    return out

# ---------------------------------------------------------------- corridor: red emergency lights (x, wall 0=y0 / 1=y1, kind)
CX0, CX1 = -19.0, 31.3                     # corridor extent (elevator at x 0, control room door centre x 30)
XD = 30.0
REDS = [(-17.4, 1, 'ok'), (-14.6, 0, 'ok'), (-11.7, 1, 'ok'), (-8.8, 0, 'flick'), (-5.9, 1, 'ok'), (-3.0, 0, 'ok'), (1.6, 1, 'ok'),
        (4.8, 0, 'dead'), (7.9, 1, 'ok'), (11.0, 0, 'ok'), (13.9, 1, 'flick'), (16.8, 0, 'ok'), (19.7, 1, 'ok'), (22.6, 0, 'dead'),
        (25.4, 1, 'ok'), (27.9, 0, 'ok'), (30.6, 1, 'ok')]
def creature_x(t):
    if t < CR_BLACKOUT[0] + 0.3: return -16.0
    if t < 22.0: return -8.8 + 0.4
    t1 = 28.55; x1 = run_x(t1) - 9.5
    if t < t1: return -8.4 + (x1 + 8.4) * ease(22.0, t1, t) if False else -8.4 + (x1 + 8.4) * (t - 22.0) / (t1 - 22.0)
    return x1 + (run_x(t) - run_x(t1)) * 0.92
def red_level(k, t):
    """0..1 brightness of corridor red light k at global time t"""
    x, w, kind = REDS[k]
    if kind == 'dead': return 0.0
    lv = 1.0
    if kind == 'flick':
        r = (math.sin(t * 23.0 + k) + math.sin(t * 7.3 + 2 * k)) * 0.5
        lv = 0.25 if r > 0.55 else (0.05 if r > 0.35 else 0.55)
    if CR_BLACKOUT[0] <= t < CR_BLACKOUT[1]:
        u = t - CR_BLACKOUT[0]
        return lv * (0.4 if u < 0.05 else 0.0)
    if t >= 22.0:      # darkness follows the creature: lights behind it go out one by one (short flicker first)
        toff = light_off_time(k)
        if toff is not None and t >= toff - 0.18:
            if t >= toff: return 0.0
            return lv * (0.15 if int((t - toff) * 40) % 2 else 0.8)
    return lv
_OFF = {}
def light_off_time(k):
    if k in _OFF: return _OFF[k]
    x = REDS[k][0]; res = None
    for t in np.arange(22.0, 49.0, 1 / 48.0):
        if creature_x(t) - 3.2 > x: res = float(t); break
    _OFF[k] = res; return res
def light_off_events():
    return sorted([(light_off_time(k), REDS[k][0]) for k in range(len(REDS)) if REDS[k][2] != 'dead' and light_off_time(k) is not None and light_off_time(k) < 37])

def elev_doors(t):
    """elevator door open fraction"""
    if t < DOORS_OPEN_S2[0]: return 0.0
    if t < DOORS_OPEN_S2[1]: return ease(*DOORS_OPEN_S2, t)
    if t < 19.9: return 1.0
    if t < 22.6: return 1.0 - 0.55 * ease(19.9, 22.6, t)
    return 0.45 * (1 - ease(22.6, 24.2, t))
def elev_light(t):
    if t < ELEV_DIE - 0.12: return 1.0
    if t < ELEV_DIE + 0.15: return (0.3, 1.0, 0.1, 0.6, 0.02, 0.4, 0.0)[int((t - ELEV_DIE + 0.12) * 26) % 7]
    return 0.0
def ctrl_leaf_angle(t):
    """degrees; -58 half open (into the room), 0 closed"""
    if t < 34.85: return -58.0
    return -58.0 * (1 - ease(34.85, SLAM, t) ** 1.6)
def exit_leaf(t):
    return ease(*EXIT_OPEN, t)
def room_red(t):
    """red light over the control-room entrance (blinks in S6)"""
    if t < 49.2: return 1.0
    return 1.0 if (int((t - 49.2) * 2.2) % 2 == 0) else 0.08
