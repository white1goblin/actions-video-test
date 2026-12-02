#!/usr/bin/env python3
"""Stickman fight: RONALDO vs MESSI. 1080x1920 (9:16), 30 fps.
usage:
  python fight.py frames START END OUT.mp4   (renders frames [START, END) to a video segment)
  python fight.py still FRAME OUT.png
  python fight.py audio OUT.wav
  python fight.py info
"""
import math, os, sys, random, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import city
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

W, H = 1080, 1920
SS = 2                      # supersampling for the main layer
FPS = 60
MB = 3   # motion-blur subframes per frame
GROUND = 1490
BODY = 1.2
MARGIN = 150
HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- time
# video time -> animation time (slow motion around the final clash)
TMAP = [(0.0, 0.0), (11.6, 11.6), (13.6, 12.0), (22.0, 20.4)]
DURATION = TMAP[-1][0]
NFRAMES = int(round(DURATION * FPS))

def v2a(v):
    for (v0, a0), (v1, a1) in zip(TMAP, TMAP[1:]):
        if v <= v1:
            return a0 + (a1 - a0) * (v - v0) / (v1 - v0)
    return TMAP[-1][1]

def a2v(a):
    for (v0, a0), (v1, a1) in zip(TMAP, TMAP[1:]):
        if a <= a1:
            return v0 + (v1 - v0) * (a - a0) / (a1 - a0)
    return TMAP[-1][0]

# ---------------------------------------------------------------- utils
def clamp(x, a, b): return max(a, min(b, x))
def lerp(a, b, u): return a + (b - a) * u
def smooth(u): return u * u * (3 - 2 * u)
def ease_out(u): return 1 - (1 - u) ** 3
def ease_in(u): return u ** 3
def ease_back(u):
    c = 1.70158; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2
EASES = {'io': smooth, 'lin': lambda u: u, 'out': ease_out, 'in': ease_in,
         'quad_out': lambda u: 1 - (1 - u) ** 2, 'quad_in': lambda u: u * u}

def font(name, size):
    key = (name, int(size))
    if key not in _FONTS:
        p = os.path.join(HERE, 'fonts', name)
        try:
            _FONTS[key] = ImageFont.truetype(p, int(size))
        except Exception:
            _FONTS[key] = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(size))
    return _FONTS[key]
_FONTS = {}

def hexc(h, a=255):
    h = h.lstrip('#'); return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)

def mix(c1, c2, u):
    return tuple(int(lerp(a, b, u)) for a, b in zip(c1, c2))

# ---------------------------------------------------------------- poses
P = {
 'idle':    dict(lean=6,  aF=55,  eF=95,  aB=35,  eB=110, hF=18,  kF=14,  hB=-16, kB=10),
 'idle2':   dict(lean=10, aF=60,  eF=102, aB=40,  eB=116, hF=24,  kF=30,  hB=-20, kB=26),
 'crouch':  dict(lean=22, aF=50,  eF=110, aB=30,  eB=120, hF=50,  kF=95,  hB=-10, kB=85),
 'run_a':   dict(lean=24, aF=-45, eF=85,  aB=65,  eB=95,  hF=55,  kF=35,  hB=-38, kB=80),
 'run_b':   dict(lean=24, aF=65,  eF=95,  aB=-45, eB=85,  hF=-38, kF=80,  hB=55,  kB=35),
 'punch':   dict(lean=20, aF=92,  eF=0,   aB=40,  eB=125, hF=32,  kF=18,  hB=-32, kB=4),
 'punch2':  dict(lean=26, aF=45,  eF=115, aB=94,  eB=0,   hF=34,  kF=22,  hB=-30, kB=4),
 'chamber': dict(lean=-8, aF=60,  eF=95,  aB=15,  eB=100, hF=85,  kF=110, hB=-4,  kB=6),
 'hikick':  dict(lean=-34, aF=35, eF=50,  aB=-35, eB=35,  hF=122, kF=0,   hB=2,   kB=0),
 'block':   dict(lean=-6, aF=105, eF=125, aB=115, eB=120, hF=22,  kF=24,  hB=-26, kB=16),
 'hit':     dict(lean=-32, aF=-25, eF=35, aB=-55, eB=25,  hF=32,  kF=34,  hB=-12, kB=10),
 'sweep':   dict(lean=38, aF=30,  eF=70,  aB=-40, eB=50,  hF=86,  kF=0,   hB=8,   kB=100),
 'upper':   dict(lean=4,  aF=172, eF=12,  aB=30,  eB=115, hF=12,  kF=6,   hB=-38, kB=22),
 'tumble':  dict(lean=-12, aF=150, eF=25, aB=-140, eB=30, hF=45,  kF=70,  hB=-25, kB=85),
 'tuck':    dict(lean=40, aF=70,  eF=120, aB=60,  eB=125, hF=115, kF=145, hB=105, kB=140),
 'bicycle': dict(lean=-6, aF=-70, eF=10,  aB=110, eB=15,  hF=165, kF=5,   hB=40,  kB=95),
 'volley':  dict(lean=-22, aF=40, eF=40,  aB=-40, eB=30,  hF=98,  kF=4,   hB=-4,  kB=4),
 'charge':  dict(lean=42, aF=-70, eF=15,  aB=-78, eB=15,  hF=55,  kF=40,  hB=-45, kB=85),
 'charge2': dict(lean=42, aF=-70, eF=15,  aB=-78, eB=15,  hF=-40, kF=85,  hB=55,  kB=40),
 'power':   dict(lean=-4, aF=40,  eF=135, aB=25,  eB=140, hF=34,  kF=40,  hB=-34, kB=36),
 'fallen':  dict(lean=0,  aF=160, eF=12,  aB=135, eB=25,  hF=18,  kF=30,  hB=-6,  kB=12),
 'armsup':  dict(lean=0,  aF=165, eF=0,   aB=160, eB=0,   hF=30,  kF=60,  hB=-10, kB=70),
 'siuu':    dict(lean=-20, aF=-38, eF=8,  aB=-52, eB=8,   hF=36,  kF=4,   hB=-36, kB=4),
 'hop':     dict(lean=-6, aF=50,  eF=95,  aB=30,  eB=110, hF=30,  kF=50,  hB=-10, kB=40),
}

# ---------------------------------------------------------------- fighters
class Kit:
    def __init__(self, **kw): self.__dict__.update(kw)

RONALDO = Kit(name='RONALDO', jersey=[hexc('#C8102E')], trim=hexc('#0E7A3A'), shorts=hexc('#0E7A3A'),
              socks=hexc('#C8102E'), boots=hexc('#F5C542'), number='7', numcol=hexc('#F5C542'),
              hair=hexc('#17100a'), beard=None, glow=(255, 60, 50), style='quiff')
MESSI = Kit(name='MESSI', jersey=[hexc('#7DB8E8'), hexc('#FFFFFF')], trim=hexc('#1b2a52'), shorts=hexc('#111318'),
            socks=hexc('#FFFFFF'), boots=hexc('#FF4FA3'), number='10', numcol=hexc('#111318'),
            hair=hexc('#4a2c17'), beard=hexc('#3e2412'), glow=(70, 170, 255), style='messi')

def K(t, pose, x, air=0, rot=0, face=None, ease='io'):
    return dict(t=t, pose=pose, x=x, air=air, rot=rot, face=face, ease=ease)

def build_keys():
    R, M = [], []
    # --- intro idle bob
    for i in range(6):
        t = i * 0.4
        R.append(K(t, 'idle' if i % 2 == 0 else 'idle2', 230, face=1))
        M.append(K(t, 'idle' if i % 2 == 0 else 'idle2', 850, face=-1))
    # --- run in 2.2 -> 3.05
    for i, t in enumerate([2.25, 2.4, 2.55, 2.7, 2.85]):
        u = (t - 2.2) / 0.85
        R.append(K(t, 'run_a' if i % 2 == 0 else 'run_b', lerp(230, 285, u), face=1, ease='lin'))
        M.append(K(t, 'run_a' if i % 2 == 0 else 'run_b', lerp(850, 795, u), face=-1, ease='lin'))
    R += [K(3.0, 'idle2', 285, face=1), K(3.2, 'punch', 285, face=1, ease='out'),
          K(3.45, 'hit', 262, air=10, face=1, ease='out'), K(3.6, 'idle', 268, face=1)]
    M += [K(3.0, 'idle2', 795, face=-1), K(3.2, 'punch', 795, face=-1, ease='out'),
          K(3.45, 'hit', 840, air=10, face=-1, ease='out'), K(3.6, 'idle', 830, face=-1)]
    # --- Ronaldo combo
    R += [K(3.8, 'charge', 420, face=1, ease='lin'), K(3.92, 'idle2', 515, face=1),
          K(4.0, 'punch', 520, face=1, ease='out'), K(4.14, 'idle2', 530, face=1),
          K(4.25, 'punch2', 545, face=1, ease='out'), K(4.42, 'chamber', 570, face=1),
          K(4.6, 'hikick', 590, face=1, ease='out'), K(4.85, 'chamber', 575, face=1),
          K(5.05, 'idle', 560, face=1), K(5.45, 'idle2', 560, face=1), K(5.85, 'idle', 560, face=1)]
    M += [K(3.85, 'block', 830, face=-1), K(4.0, 'block', 838, face=-1), K(4.12, 'block', 832, face=-1),
          K(4.25, 'block', 842, face=-1), K(4.45, 'block', 840, face=-1),
          K(4.6, 'block', 842, face=-1),
          K(4.78, 'hit', 880, air=45, rot=-18, face=-1, ease='out'), K(5.0, 'idle2', 880, face=-1, ease='in'),
          K(5.35, 'idle', 880, face=-1)]
    # --- Messi dash + sweep + uppercut
    M += [K(5.5, 'charge', 880, face=-1, ease='lin'), K(5.65, 'charge2', 840, face=-1, ease='lin'),
          K(5.8, 'charge', 810, face=-1, ease='lin'), K(6.0, 'sweep', 800, face=-1, ease='out'),
          K(6.2, 'crouch', 760, face=-1), K(6.4, 'upper', 640, air=60, face=-1, ease='out'),
          K(6.6, 'upper', 650, air=20, face=-1), K(6.85, 'idle2', 680, face=-1),
          K(7.3, 'idle', 760, face=-1), K(7.7, 'idle', 800, face=-1)]
    R += [K(5.98, 'idle', 560, face=1), K(6.25, 'tumble', 545, air=150, rot=-45, face=1, ease='out'),
          K(6.4, 'tumble', 560, air=165, rot=-50, face=1),
          K(6.6, 'tumble', 470, air=330, rot=-150, face=1, ease='lin'),
          K(6.9, 'tuck', 330, air=440, rot=-330, face=1, ease='lin'),
          K(7.25, 'tuck', 335, air=330, rot=-560, face=1, ease='lin'),
          K(7.6, 'hop', 340, air=40, rot=-700, face=1, ease='lin'),
          K(7.75, 'crouch', 340, air=0, rot=-720, face=1, ease='out'),
          K(8.1, 'idle2', 340, rot=-720, face=1), K(8.35, 'crouch', 340, rot=-720, face=1)]
    # --- bicycle kick
    R += [K(8.55, 'tuck', 340, air=170, rot=-800, face=1, ease='out'),
          K(8.75, 'bicycle', 345, air=230, rot=-890, face=1, ease='out'),
          K(8.92, 'bicycle', 345, air=200, rot=-960, face=1),
          K(9.15, 'hop', 345, air=40, rot=-1080, face=1, ease='in'),
          K(9.25, 'crouch', 340, rot=-1080, face=1, ease='out'),
          K(9.45, 'idle', 340, rot=-1080, face=1),
          K(9.6, 'hit', 300, air=25, rot=-1100, face=1, ease='out'),
          K(9.9, 'idle2', 295, rot=-1080, face=1), K(10.3, 'idle', 300, rot=-1080, face=1)]
    M += [K(8.6, 'idle2', 800, face=-1), K(8.95, 'idle', 805, face=-1), K(9.05, 'chamber', 805, face=-1),
          K(9.15, 'volley', 800, face=-1, ease='out'), K(9.35, 'chamber', 805, face=-1),
          K(9.6, 'idle', 810, face=-1), K(10.2, 'idle2', 820, face=-1)]
    # --- power up 10.4 -> 11.3, charge, clash at 11.8
    R += [K(10.6, 'power', 290, rot=-1080, face=1), K(10.9, 'power', 290, air=0, rot=-1080, face=1),
          K(11.25, 'power', 285, rot=-1080, face=1),
          K(11.4, 'charge', 292, rot=-1080, face=1, ease='lin'), K(11.55, 'charge2', 298, rot=-1080, face=1, ease='lin'),
          K(11.68, 'chamber', 302, air=30, rot=-1080, face=1, ease='lin'),
          K(11.8, 'hikick', 308, air=40, rot=-1080, face=1, ease='out'),
          K(11.98, 'hit', 262, air=30, rot=-1090, face=1, ease='out'),
          K(12.12, 'charge', 360, rot=-1080, face=1, ease='lin')]
    M += [K(10.6, 'power', 820, face=-1), K(10.9, 'power', 820, face=-1), K(11.25, 'power', 815, face=-1),
          K(11.4, 'charge', 790, face=-1, ease='lin'), K(11.55, 'charge2', 770, face=-1, ease='lin'),
          K(11.68, 'idle2', 755, face=-1, ease='lin'),
          K(11.8, 'punch', 755, face=-1, ease='out'),
          K(11.98, 'hit', 800, air=30, rot=-10, face=-1, ease='out'),
          K(12.2, 'idle2', 790, face=-1)]
    # --- spin kick KO at 12.4
    R += [K(12.25, 'chamber', 500, air=60, rot=-1080, face=-1, ease='lin'),
          K(12.4, 'hikick', 545, air=70, rot=-1080, face=1, ease='out'),
          K(12.6, 'chamber', 540, air=20, rot=-1080, face=1),
          K(12.8, 'idle2', 520, rot=-1080, face=1),
          K(13.0, 'hop', 470, air=50, rot=-1080, face=1, ease='lin'), K(13.15, 'idle2', 430, rot=-1080, face=1),
          K(13.35, 'hop', 380, air=50, rot=-1080, face=1, ease='lin'), K(13.5, 'idle2', 340, rot=-1080, face=1),
          K(13.9, 'idle', 330, rot=-1080, face=1),
          K(14.3, 'crouch', 330, rot=-1080, face=1),
          K(14.5, 'armsup', 330, air=150, rot=-1080, face=-0.2, ease='out'),
          K(14.75, 'armsup', 330, air=250, rot=-1080, face=-1, ease='lin'),
          K(14.95, 'armsup', 330, air=150, rot=-1080, face=0.3, ease='in'),
          K(15.08, 'siuu', 330, air=0, rot=-1080, face=1, ease='in'),
          K(15.4, 'siuu', 330, rot=-1080, face=1),
          K(20.4, 'siuu', 330, rot=-1080, face=1)]
    M += [K(12.4, 'idle2', 780, face=-1),
          K(12.6, 'hit', 830, air=210, rot=-110, face=-1, ease='out'),
          K(12.85, 'tumble', 860, air=160, rot=-220, face=-1, ease='lin'),
          K(13.05, 'fallen', 870, air=0, rot=-270, face=-1, ease='in'),
          K(13.2, 'fallen', 872, air=35, rot=-268, face=-1, ease='out'),
          K(13.35, 'fallen', 875, air=0, rot=-270, face=-1, ease='in'),
          K(20.4, 'fallen', 875, air=0, rot=-270, face=-1)]
    return sorted(R, key=lambda k: k['t']), sorted(M, key=lambda k: k['t'])

KEYS_R, KEYS_M = build_keys()

def sample(keys, t):
    if t <= keys[0]['t']:
        a = b = keys[0]; u = 0
    elif t >= keys[-1]['t']:
        a = b = keys[-1]; u = 0
    else:
        for i in range(len(keys) - 1):
            if keys[i]['t'] <= t < keys[i + 1]['t']:
                a, b = keys[i], keys[i + 1]; break
        u = (t - a['t']) / (b['t'] - a['t'])
        u = EASES[b['ease']](u)
    pa, pb = P[a['pose']], P[b['pose']]
    pose = {k: lerp(pa[k], pb[k], u) for k in pa}
    fa = a['face'] if a['face'] is not None else 1
    fb = b['face'] if b['face'] is not None else fa
    return dict(pose=pose, x=lerp(a['x'], b['x'], u), air=lerp(a['air'], b['air'], u),
                rot=lerp(a['rot'], b['rot'], u), face=lerp(fa, fb, u))

# bone lengths (world px)
LT, LU, LF, LTH, LSH, HR = 165, 100, 98, 118, 118, 40

def skeleton(st, t=0.0, breathe=True):
    p = st['pose']; f = st['face']
    lean = math.radians(p['lean'])
    b = 0.0
    if breathe:
        b = math.sin(t * 7.0) * 1.5
    def d(a):  # 'down'-based direction, degrees
        r = math.radians(a); return (math.sin(r), math.cos(r))
    J = {}
    J['hip'] = (0.0, 0.0)
    J['neck'] = (LT * math.sin(lean), -LT * math.cos(lean) + b)
    J['sh'] = (J['neck'][0] * 0.93, J['neck'][1] * 0.93)
    J['head'] = (J['neck'][0] + (HR + 6) * math.sin(lean * 0.6), J['neck'][1] - (HR + 6) * math.cos(lean * 0.6))
    for s in 'FB':
        ua = d(p['a' + s]); fa = d(p['a' + s] + p['e' + s])
        e = (J['sh'][0] + LU * ua[0], J['sh'][1] + LU * ua[1])
        h = (e[0] + LF * fa[0], e[1] + LF * fa[1])
        J['elbow' + s], J['hand' + s] = e, h
        ta = d(p['h' + s]); sa = d(p['h' + s] - p['k' + s])
        k = (LTH * ta[0], LTH * ta[1])
        ft = (k[0] + LSH * sa[0], k[1] + LSH * sa[1])
        toe = (ft[0] + 24 * math.sin(math.radians(p['h' + s] - p['k' + s] + 90)),
               ft[1] + 24 * math.cos(math.radians(p['h' + s] - p['k' + s] + 90)))
        J['knee' + s], J['foot' + s], J['toe' + s] = k, ft, toe
    # whole-body rotation (forward positive)
    r = math.radians(st['rot']); c, s_ = math.cos(r), math.sin(r)
    out = {}
    for k, (x, y) in J.items():
        x, y = x * BODY, y * BODY
        out[k] = (x * c - y * s_, x * s_ + y * c)
    # grounding
    low = max(v[1] for k, v in out.items() if k != 'head')
    low = max(low, out['head'][1] + HR * BODY)
    rooty = GROUND - low - 6 - st['air']
    W_ = {}
    bx = clamp(540 + (st['x'] - 540) * BODY, 175, 905)
    for k, (x, y) in out.items():
        W_[k] = (bx + f * x, rooty + y)
    W_['_face'] = f
    W_['_lean'] = math.atan2(W_['neck'][0] - W_['hip'][0], -(W_['neck'][1] - W_['hip'][1]))
    W_['_air'] = st['air']
    return W_

def state(who, t):
    return sample(KEYS_R if who == 'R' else KEYS_M, t)

def joints(who, t):
    return skeleton(state(who, t), t)

# ---------------------------------------------------------------- events
# impacts: (anim t, attacker, joint, power, color)
IMPACTS = [
    (3.2, 'R', 'handF', 2, (255, 230, 120)),
    (4.0, 'R', 'handF', 1, (120, 200, 255)),
    (4.25, 'R', 'handB', 1, (120, 200, 255)),
    (4.6, 'R', 'toeF', 3, (255, 90, 60)),
    (6.0, 'M', 'toeF', 2, (90, 180, 255)),
    (6.4, 'M', 'handF', 3, (90, 180, 255)),
    (8.75, 'R', 'toeF', 2, (255, 150, 40)),
    (9.15, 'M', 'toeF', 2, (90, 200, 255)),
    (9.6, 'R', 'sh', 2, (120, 200, 255)),
    (11.8, 'R', 'toeF', 5, (255, 255, 255)),
    (12.4, 'R', 'toeF', 4, (255, 90, 60)),
    (13.05, 'M', 'hip', 1, (200, 200, 200)),
]
WORDS = {3.2: 'POW!', 4.6: 'BAM!', 6.4: 'WHAM!', 9.6: 'BOOM!', 12.4: 'K.O.!!'}
LANDINGS = [(7.75, 'R'), (9.25, 'R'), (13.05, 'M'), (13.35, 'M'), (15.08, 'R'), (4.98, 'M')]
# trails: (t0, t1, who, joint, color)
TRAILS = [
    (3.05, 3.25, 'R', 'handF'), (3.05, 3.25, 'M', 'handF'),
    (3.9, 4.05, 'R', 'handF'), (4.15, 4.3, 'R', 'handB'), (4.4, 4.72, 'R', 'toeF'),
    (5.85, 6.08, 'M', 'toeF'), (6.2, 6.5, 'M', 'handF'),
    (8.55, 8.85, 'R', 'toeF'), (9.0, 9.2, 'M', 'toeF'),
    (11.6, 11.85, 'R', 'toeF'), (11.62, 11.85, 'M', 'handF'),
    (12.15, 12.48, 'R', 'toeF'), (12.15, 12.48, 'R', 'toeB'),
]
DAMAGE = {'R': [(6.4, 25), (9.6, 18)], 'M': [(4.0, 4), (4.25, 4), (4.6, 22), (12.4, 100)]}
SPEED = [(2.2, 3.1), (3.75, 3.95), (5.45, 5.95), (11.3, 11.75), (12.1, 12.35)]
AURA = (10.4, 11.85)
STRIKES = [(0.5, 260), (11.75, 820), (12.42, 330), (15.1, 760)]
SLOWMO = (11.6, 12.0)
IMPACT_FRAME = (11.8, 11.835)

def health(who, t):
    hp = 100.0
    for tt, d in DAMAGE[who]:
        if t >= tt: hp -= d
    return max(0.0, hp)

def health_lag(who, t):
    # the white "recent damage" chunk drains after 0.5s
    hp = 100.0
    for tt, d in DAMAGE[who]:
        if t >= tt + 0.45:
            hp -= d * clamp((t - tt - 0.45) / 0.35, 0, 1)
    return max(0.0, hp)

def impact_pos(i):
    t, who, j, pw, col = IMPACTS[i]
    return joints(who, t)[j]

# ---------------------------------------------------------------- ball
def ball_state(t):
    if t < 8.0 or t > 10.4:
        return None
    hit1 = impact_pos(6)    # bicycle kick contact
    hit2 = impact_pos(7)    # Messi volley contact
    rch = joints('R', 9.6)['sh']
    if t < 8.75:
        u = (t - 8.0) / 0.75
        x = lerp(hit1[0] - 120, hit1[0] + 8, u)
        y = lerp(-80, hit1[1] - 10, u * u)
        return (x, y, t * 900, 0)
    if t < 9.15:
        u = (t - 8.75) / 0.4
        x = lerp(hit1[0], hit2[0] - 10, u); y = lerp(hit1[1] - 10, hit2[1] - 10, u) - 60 * math.sin(math.pi * u)
        return (x, y, t * 1800, 1)
    if t < 9.6:
        u = (t - 9.15) / 0.45
        x = lerp(hit2[0], rch[0] + 30, u); y = lerp(hit2[1] - 10, rch[1] + 10, u) - 50 * math.sin(math.pi * u)
        return (x, y, -t * 1800, 2)
    u = (t - 9.6) / 0.8
    return (lerp(rch[0] + 30, rch[0] + 520, u), lerp(rch[1], -200, ease_out(u)) - 0, t * 1200, 3)

# ---------------------------------------------------------------- camera
CAM = [  # (t, cx, cy, zoom)
    (0.0, 540, 1080, 1.22), (2.0, 540, 960, 1.0), (10.3, 540, 960, 1.0),
    (11.2, 500, 1060, 1.14), (11.6, 500, 1100, 1.2), (11.8, 520, 1100, 1.34), (12.0, 520, 1080, 1.2),
    (12.3, 560, 1000, 1.06), (13.5, 560, 980, 1.04), (14.6, 430, 1080, 1.18), (15.2, 400, 1110, 1.28),
    (20.4, 400, 1120, 1.36),
]

def camera(t):
    for a, b in zip(CAM, CAM[1:]):
        if a[0] <= t <= b[0]:
            u = smooth((t - a[0]) / (b[0] - a[0]))
            cx, cy, z = lerp(a[1], b[1], u), lerp(a[2], b[2], u), lerp(a[3], b[3], u)
            break
    else:
        cx, cy, z = CAM[-1][1:]
    # shake
    sx = sy = 0.0
    for i, (ti, who, j, pw, col) in enumerate(IMPACTS):
        dt = t - ti
        if 0 <= dt < 0.45:
            amp = pw * 7 * (1 - dt / 0.45) ** 2
            sx += amp * math.sin(dt * 95 + i); sy += amp * math.cos(dt * 120 + 2 * i)
    if AURA[0] < t < AURA[1]:
        sx += 2.5 * math.sin(t * 80); sy += 2.5 * math.cos(t * 97)
    hw, hh = W / 2 / z, H / 2 / z
    cx = clamp(cx, hw - MARGIN + 20, W - hw + MARGIN - 20)
    cy = clamp(cy, hh - MARGIN + 20, H - hh + MARGIN - 20)
    return cx + sx, cy + sy, z

# ---------------------------------------------------------------- background
def make_background():
    BS = SS
    bw, bh = (W + 2 * MARGIN) * BS, (H + 2 * MARGIN) * BS
    img = Image.new('RGB', (bw, bh))
    d = ImageDraw.Draw(img, 'RGBA')
    T = lambda x, y: ((x + MARGIN) * BS, (y + MARGIN) * BS)
    rnd = random.Random(7)
    # sky gradient
    for y in range(-MARGIN, 420):
        u = (y + MARGIN) / (420 + MARGIN)
        c = mix((6, 8, 22), (28, 22, 60), u)
        d.line([T(-MARGIN, y), T(W + MARGIN, y)], fill=c, width=BS + 1)
    for _ in range(160):
        x, y = rnd.uniform(-MARGIN, W + MARGIN), rnd.uniform(-MARGIN, 300)
        r = rnd.uniform(0.6, 1.8) * BS; a = rnd.randint(80, 230)
        X, Y = T(x, y); d.ellipse([X - r, Y - r, X + r, Y + r], fill=(255, 255, 255, a))
    # stadium roof
    d.polygon([T(-MARGIN, 300), T(W + MARGIN, 300), T(W + MARGIN, 395), T(-MARGIN, 395)], fill=(14, 14, 24))
    for x in range(-MARGIN, W + MARGIN, 36):
        d.line([T(x, 300), T(x + 18, 395)], fill=(30, 30, 46), width=2 * BS)
    d.line([T(-MARGIN, 395), T(W + MARGIN, 395)], fill=(60, 60, 80), width=3 * BS)
    # stands: tiers
    def tier(y0, y1, rows, dark):
        d.rectangle([T(-MARGIN, y0), T(W + MARGIN, y1)], fill=dark)
        for r in range(rows):
            u = r / max(1, rows - 1)
            y = lerp(y0 + 10, y1 - 8, u)
            rad = lerp(5.5, 8.5, (y - 400) / 600)
            x = -MARGIN + rnd.uniform(0, rad * 2)
            while x < W + MARGIN:
                col = rnd.choice([(200, 30, 45), (20, 120, 60), (120, 180, 230), (235, 235, 235),
                                  (40, 40, 52), (40, 40, 52), (70, 60, 50), (230, 200, 60)])
                shade = rnd.uniform(0.35, 0.7) * lerp(0.75, 1.0, (y - 400) / 600)
                col = tuple(int(c * shade) for c in col)
                X, Y = T(x, y + rnd.uniform(-1.5, 1.5)); R_ = rad * BS
                d.rectangle([X - R_ * 1.1, Y + R_ * 0.7, X + R_ * 1.1, Y + R_ * 2.6], fill=col)
                sk = rnd.choice([(150, 110, 85), (110, 80, 60), (190, 150, 120), (70, 50, 40)])
                sk = tuple(int(c * shade * 1.1) for c in sk)
                d.ellipse([X - R_ * 0.75, Y - R_ * 0.75, X + R_ * 0.75, Y + R_ * 0.75], fill=sk)
                if rnd.random() < 0.06:  # raised arms / scarves
                    d.line([(X - R_, Y), (X - R_ * 1.6, Y - R_ * 2.2)], fill=col, width=int(R_ * 0.5))
                x += rad * 2.35 + rnd.uniform(-0.5, 1.5)
        # aisles
        for ax in range(60, W, 260):
            d.polygon([T(ax, y0), T(ax + 14, y0), T(ax + 22, y1), T(ax - 8, y1)], fill=(18, 18, 26, 230))
    tier(400, 625, 13, (22, 20, 30))
    d.rectangle([T(-MARGIN, 625), T(W + MARGIN, 668)], fill=(10, 10, 16))   # LED ribbon (drawn live)
    tier(668, 960, 16, (26, 24, 34))
    # haze at the bottom of the stands
    for y in range(820, 975):
        a = int(90 * ((y - 820) / 155) ** 2)
        d.line([T(-MARGIN, y), T(W + MARGIN, y)], fill=(60, 70, 110, a), width=BS + 1)
    d.rectangle([T(-MARGIN, 960), T(W + MARGIN, 1040)], fill=(8, 8, 12))      # pitch boards (drawn live)
    # pitch
    y0 = 1040
    for y in range(y0, H + MARGIN):
        u = (y - y0) / (H + MARGIN - y0)
        base = mix((22, 92, 44), (46, 150, 62), u ** 0.8)
        # mowing stripes (perspective)
        k = math.log(1 + (y - y0) / 40.0) * 3.2
        if int(k) % 2 == 0:
            base = tuple(int(c * 1.09) for c in base)
        d.line([T(-MARGIN, y), T(W + MARGIN, y)], fill=base, width=BS + 1)
    lw = 5 * BS
    d.line([T(-MARGIN, 1062), T(W + MARGIN, 1062)], fill=(235, 240, 235, 200), width=4 * BS)
    d.line([T(540, 1062), T(540, H + MARGIN)], fill=(235, 240, 235, 210), width=lw)
    cx, cy = T(540, GROUND)
    for wdt in (0,):
        d.ellipse([cx - 360 * BS, cy - 115 * BS, cx + 360 * BS, cy + 115 * BS], outline=(235, 240, 235, 210), width=lw)
    d.ellipse([cx - 9 * BS, cy - 4 * BS, cx + 9 * BS, cy + 4 * BS], fill=(240, 240, 240, 230))
    # far penalty-box hint
    img = img.convert('RGB')
    # floodlights + beams (additive)
    glow = Image.new('RGB', (bw // 4, bh // 4))
    g = ImageDraw.Draw(glow)
    G = lambda x, y: ((x + MARGIN) * BS / 4, (y + MARGIN) * BS / 4)
    lights = [(70, 245), (300, 255), (780, 255), (1010, 245)]
    for lx, ly in lights:
        X, Y = G(lx, ly)
        g.ellipse([X - 40, Y - 28, X + 40, Y + 28], fill=(140, 150, 190))
        g.ellipse([X - 16, Y - 10, X + 16, Y + 10], fill=(255, 255, 255))
    glow = glow.filter(ImageFilter.GaussianBlur(14))
    beams = Image.new('RGB', (bw // 4, bh // 4))
    bd = ImageDraw.Draw(beams)
    for lx, ly in lights:
        X, Y = G(lx, ly)
        tx = 540 + (540 - lx) * 0.25
        bd.polygon([G(lx - 10, ly), G(lx + 10, ly), G(tx + 260, 1700), G(tx - 260, 1700)], fill=(22, 24, 34))
    beams = beams.filter(ImageFilter.GaussianBlur(10))
    big = ImageChops.add(glow, beams).resize((bw, bh), Image.BILINEAR)
    img = ImageChops.add(img, big)
    d = ImageDraw.Draw(img, 'RGBA')
    for lx, ly in lights:   # light towers' panels (crisp)
        X, Y = T(lx, ly)
        for i in range(4):
            for j in range(2):
                px, py = X - 30 * BS + i * 16 * BS, Y - 10 * BS + j * 12 * BS
                d.rectangle([px, py, px + 12 * BS, py + 9 * BS], fill=(255, 255, 245))
    return img

# ---------------------------------------------------------------- drawing helpers
class Canvas:
    def __init__(self, t):
        self.t = t
        self.cx, self.cy, self.z = camera(t)
        self.x0 = self.cx - W / 2 / self.z
        self.y0 = self.cy - H / 2 / self.z

    def P(self, p):
        return ((p[0] - self.x0) * self.z * SS, (p[1] - self.y0) * self.z * SS)

    def G(self, p):  # glow layer, half final res
        return ((p[0] - self.x0) * self.z * 0.5, (p[1] - self.y0) * self.z * 0.5)

    def s(self, v): return v * self.z * SS
    def gs(self, v): return v * self.z * 0.5

def seg(d, a, b, w, col):
    d.line([a, b], fill=col, width=max(1, int(w)))
    r = w / 2
    for p in (a, b):
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col)

def lerp2(a, b, u): return (lerp(a[0], b[0], u), lerp(a[1], b[1], u))

def draw_fighter(C, d, J, kit, mono=None):
    """Draw a stickman with a football kit. J: world-space joints."""
    P = C.P; s = lambda v: C.s(v * BODY)
    OUT = (10, 10, 14) if mono is None else mono
    LIMB = (244, 240, 232) if mono is None else mono
    def col(c): return c if mono is None else mono
    lw = s(17); ow = s(17 + 9)
    f = J['_face']
    order = [('B', 0.80), ('F', 1.0)]
    def limb_chain(side, shade, outline):
        sh = lambda c: tuple(int(v * shade) for v in c[:3])
        w_ = ow if outline else lw
        c_ = OUT if outline else sh(LIMB)
        # leg
        seg(d, P(J['hip']), P(J['knee' + side]), w_, c_)
        seg(d, P(J['knee' + side]), P(J['foot' + side]), w_, c_)
        # arm
        seg(d, P(J['sh']), P(J['elbow' + side]), w_, c_)
        seg(d, P(J['elbow' + side]), P(J['hand' + side]), w_, c_)
    def kit_chain(side, shade):
        sh = lambda c: tuple(int(v * shade) for v in col(c)[:3])
        # shorts
        seg(d, P(J['hip']), P(lerp2(J['hip'], J['knee' + side], 0.55)), s(36), sh(kit.shorts))
        # socks
        seg(d, P(lerp2(J['knee' + side], J['foot' + side], 0.35)), P(J['foot' + side]), s(19), sh(kit.socks))
        # boot
        seg(d, P(J['foot' + side]), P(J['toe' + side]), s(20), sh(kit.boots))
        seg(d, P(J['foot' + side]), P(J['toe' + side]), s(8), (20, 20, 20) if mono is None else mono)
        # sleeve
        seg(d, P(J['sh']), P(lerp2(J['sh'], J['elbow' + side], 0.45)), s(30), sh(kit.jersey[0]))
        # fist
        hx, hy = P(J['hand' + side]); r = s(12)
        d.ellipse([hx - r - s(4), hy - r - s(4), hx + r + s(4), hy + r + s(4)], fill=OUT)
        d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=sh(LIMB))
    # outlines first (both sides), then fills: back side darker
    for side, shade in order:
        limb_chain(side, shade, True)
    limb_chain('B', 0.80, False); kit_chain('B', 0.80)
    # torso / jersey
    hip, neck = J['hip'], J['neck']
    ux, uy = neck[0] - hip[0], neck[1] - hip[1]
    L = math.hypot(ux, uy) or 1
    vx, vy = -uy / L, ux / L
    wf = max(0.35, abs(f))
    hw0, hw1 = 30 * wf * BODY, 40 * wf * BODY
    bot = (hip[0] - ux / L * 14 * BODY, hip[1] - uy / L * 14 * BODY)
    top = (neck[0] - ux / L * 2, neck[1] - uy / L * 2)
    quad = [(bot[0] - vx * hw0, bot[1] - vy * hw0), (bot[0] + vx * hw0, bot[1] + vy * hw0),
            (top[0] + vx * hw1, top[1] + vy * hw1), (top[0] - vx * hw1, top[1] - vy * hw1)]
    # outline
    ow2 = s(5)
    d.polygon([P(q) for q in quad], fill=OUT)
    seg(d, P(bot), P(top), C.s(2 * hw0) + ow2 * 2, OUT)
    stripes = len(kit.jersey) > 1 and mono is None
    n = 5 if stripes else 1
    for i in range(n):
        a0, a1 = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
        q = [(bot[0] + vx * hw0 * a0, bot[1] + vy * hw0 * a0), (bot[0] + vx * hw0 * a1, bot[1] + vy * hw0 * a1),
             (top[0] + vx * hw1 * a1, top[1] + vy * hw1 * a1), (top[0] + vx * hw1 * a0, top[1] + vy * hw1 * a0)]
        c = col(kit.jersey[i % len(kit.jersey)])
        d.polygon([P(p) for p in q], fill=c[:3])
    # collar & hem trim
    seg(d, P((top[0] - vx * hw1 * 0.45, top[1] - vy * hw1 * 0.45)), P((top[0] + vx * hw1 * 0.45, top[1] + vy * hw1 * 0.45)), s(7), col(kit.trim)[:3])
    seg(d, P((bot[0] - vx * hw0 * 0.95, bot[1] - vy * hw0 * 0.95)), P((bot[0] + vx * hw0 * 0.95, bot[1] + vy * hw0 * 0.95)), s(5), col(kit.trim)[:3])
    # number
    if mono is None and abs(f) > 0.15:
        mid = lerp2(bot, top, 0.5)
        ang = -math.degrees(math.atan2(ux, -uy))
        draw_number(C, d, kit, mid, ang, wf)
    # front side limbs
    limb_chain('F', 1.0, False); kit_chain('F', 1.0)
    # head
    hx, hy = P(J['head']); r = s(HR)
    d.ellipse([hx - r - s(5), hy - r - s(5), hx + r + s(5), hy + r + s(5)], fill=OUT)
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=LIMB[:3])
    if mono is None:
        draw_face(C, d, J, kit, (hx, hy), r, f)

_NUMCACHE = {}
def draw_number(C, d, kit, mid, ang, wf):
    size = int(C.s(46 * BODY))
    key = (kit.number, size)
    if key not in _NUMCACHE:
        fnt = font('Anton-Regular.ttf', size)
        bb = fnt.getbbox(kit.number)
        im = Image.new('RGBA', (bb[2] - bb[0] + 16, bb[3] - bb[1] + 16), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        sc = (255, 255, 255) if kit.numcol[0] < 128 else (30, 10, 10)
        dd.text((8 - bb[0], 8 - bb[1]), kit.number, font=fnt, fill=kit.numcol, stroke_width=max(1, size // 18), stroke_fill=sc)
        _NUMCACHE[key] = im
    im = _NUMCACHE[key]
    if wf < 0.98:
        im = im.resize((max(2, int(im.width * wf)), im.height), Image.BILINEAR)
    im = im.rotate(ang, resample=Image.BICUBIC, expand=True)
    X, Y = C.P(mid)
    d._image.paste(im, (int(X - im.width / 2), int(Y - im.height / 2)), im)

def draw_face(C, d, J, kit, c, r, f):
    hx, hy = c
    s = lambda v: C.s(v * BODY)
    lean = J['_lean']
    # head 'up' vector
    ux, uy = math.sin(lean), -math.cos(lean)
    fx = f  # facing (sign and squish)
    fwd = (uy * -1 * 0 + fx, 0)
    def at(a, b):  # a: along forward, b: along up (in units of r)
        return (hx + a * r * fx * math.cos(lean) + b * r * ux * 1.0, hy + a * r * fx * math.sin(lean) * 1 + b * r * uy)
    # hair
    hc = kit.hair[:3]
    if kit.style == 'quiff':
        pts = [at(-0.95, 0.15), at(-0.9, 0.6), at(-0.5, 0.98), at(0.1, 1.12), at(0.55, 1.18), at(0.95, 0.95),
               at(0.85, 0.7), at(0.5, 0.78), at(0.0, 0.72), at(-0.5, 0.45), at(-0.7, 0.1)]
        d.polygon(pts, fill=hc)
        # fade on the side
        d.polygon([at(-0.98, 0.1), at(-0.8, 0.35), at(-0.75, -0.1), at(-0.95, -0.2)], fill=(60, 50, 45))
    else:
        pts = [at(-1.02, -0.25), at(-1.0, 0.55), at(-0.55, 1.02), at(0.2, 1.08), at(0.8, 0.85), at(1.0, 0.45),
               at(0.75, 0.55), at(0.3, 0.62), at(-0.3, 0.5), at(-0.55, 0.1), at(-0.75, -0.3)]
        d.polygon(pts, fill=hc)
    if kit.beard is not None:
        bc = kit.beard[:3]
        pts = [at(-0.55, -0.15), at(-0.3, -0.75), at(0.15, -1.0), at(0.62, -0.82), at(0.95, -0.3), at(0.92, 0.0),
               at(0.6, -0.35), at(0.2, -0.45), at(0.0, -0.2)]
        d.polygon(pts, fill=bc)
        d.line([at(0.45, -0.18), at(0.85, -0.2)], fill=bc, width=int(s(5)))  # moustache
    if abs(f) > 0.3:
        ex, ey = at(0.55, 0.18)
        er = s(5.5)
        d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=(15, 15, 18))
        # angry brow
        d.line([at(0.3, 0.42), at(0.78, 0.3)], fill=(15, 15, 18), width=int(s(5)))
    else:  # facing camera: two eyes
        for a in (-0.35, 0.35):
            ex, ey = hx + a * r, hy - 0.1 * r
            er = s(5)
            d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=(15, 15, 18))
        d.arc([hx - 0.45 * r, hy - 0.1 * r, hx + 0.45 * r, hy + 0.55 * r], 20, 160, fill=(15, 15, 18), width=int(s(4)))

def draw_glow_fighter(C, g, J, color, k=1.0):
    G = C.G; gs = lambda v: C.gs(v * BODY)
    w = gs(30) * k
    c = tuple(int(v * min(1, k)) for v in color)
    for a, b in [('hip', 'neck'), ('hip', 'kneeF'), ('kneeF', 'footF'), ('hip', 'kneeB'), ('kneeB', 'footB'),
                 ('sh', 'elbowF'), ('elbowF', 'handF'), ('sh', 'elbowB'), ('elbowB', 'handB')]:
        seg(g, G(J[a]), G(J[b]), w, c)
    hx, hy = G(J['head']); r = gs(HR + 10) * k
    g.ellipse([hx - r, hy - r, hx + r, hy + r], fill=c)

# ---------------------------------------------------------------- effects
def rng_for(*k):
    return random.Random(hash(k) & 0xffffffff)

def draw_impacts(C, d, g, t):
    for i, (ti, who, j, pw, col) in enumerate(IMPACTS):
        dt = t - ti
        life = 0.32 + 0.06 * pw
        if not (0 <= dt < life):
            continue
        u = dt / life
        x, y = impact_pos(i)
        X, Y = C.P((x, y)); GX, GY = C.G((x, y))
        R0 = C.s(30 + 55 * pw)
        # star burst
        rnd = random.Random(1000 + i)
        n = 10 + 3 * pw
        a_ = int(255 * (1 - u))
        if u < 0.5:
            pts = []
            for k in range(n * 2):
                ang = k * math.pi / n + rnd.uniform(-0.1, 0.1)
                rr = R0 * (1.0 if k % 2 == 0 else 0.38) * (0.5 + u * 1.3) * rnd.uniform(0.75, 1.25)
                pts.append((X + math.cos(ang) * rr, Y + math.sin(ang) * rr))
            d.polygon(pts, fill=col + (int(220 * (1 - 2 * u)),))
            pts2 = [(X + (px - X) * 0.55, Y + (py - Y) * 0.55) for px, py in pts]
            d.polygon(pts2, fill=(255, 255, 255, int(255 * (1 - 2 * u))))
        # ring
        rr = R0 * (0.4 + 1.6 * ease_out(u))
        d.ellipse([X - rr, Y - rr, X + rr, Y + rr], outline=(255, 255, 255, a_), width=max(1, int(C.s(8) * (1 - u))))
        # sparks
        for k in range(8 + 5 * pw):
            ang = rnd.uniform(0, 2 * math.pi); sp = rnd.uniform(400, 1100) * (0.6 + 0.2 * pw)
            px = x + math.cos(ang) * sp * dt; py = y + math.sin(ang) * sp * dt + 900 * dt * dt
            tx = px - math.cos(ang) * sp * 0.03; ty = py - (math.sin(ang) * sp + 1800 * dt) * 0.03
            d.line([C.P((tx, ty)), C.P((px, py))], fill=col + (a_,), width=max(1, int(C.s(5))))
            gx, gy = C.G((px, py)); gr = C.gs(9)
            g.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=tuple(int(c * (1 - u)) for c in col))
        gr = C.gs(60 + 50 * pw) * (1 - u)
        g.ellipse([GX - gr, GY - gr, GX + gr, GY + gr], fill=tuple(int(c * (1 - u)) for c in col))
    # landing dust
    for ti, who in LANDINGS:
        dt = t - ti
        if 0 <= dt < 0.6:
            J = joints(who, ti)
            u = dt / 0.6
            rnd = random.Random(int(ti * 100))
            for k in range(14):
                side = -1 if k % 2 else 1
                px = J['hip'][0] + side * (30 + rnd.uniform(0, 160) * ease_out(u))
                py = GROUND - rnd.uniform(0, 50) * ease_out(u)
                r = C.s(rnd.uniform(12, 26) * (0.6 + u))
                X, Y = C.P((px, py))
                d.ellipse([X - r, Y - r * 0.7, X + r, Y + r * 0.7], fill=(200, 210, 190, int(120 * (1 - u))))

def draw_trails(C, d, g, t):
    for t0, t1, who, j in TRAILS:
        if not (t0 <= t <= t1 + 0.12):
            continue
        kit = RONALDO if who == 'R' else MESSI
        pts = []
        steps = 12
        for k in range(steps + 1):
            tt = t - 0.14 * (1 - k / steps)
            if tt < t0 or tt > t1: continue
            pts.append(joints(who, tt)[j])
        fade = 1.0 if t <= t1 else 1 - (t - t1) / 0.12
        for k in range(1, len(pts)):
            u = k / len(pts)
            w = C.s(4 + 30 * u)
            c = kit.glow + (int(200 * u * fade),)
            seg(d, C.P(pts[k - 1]), C.P(pts[k]), w, c)
            seg(d, C.P(pts[k - 1]), C.P(pts[k]), w * 0.4, (255, 255, 255, int(220 * u * fade)))
            seg(g, C.G(pts[k - 1]), C.G(pts[k]), C.gs(30 * u), tuple(int(v * u * fade) for v in kit.glow))

def draw_ball(C, d, g, t):
    b = ball_state(t)
    if b is None: return
    x, y, spin, phase = b
    # fire trail
    if phase in (1, 2, 3):
        colA, colB = ((255, 120, 20), (255, 230, 90)) if phase == 1 else ((40, 140, 255), (170, 230, 255))
        if phase == 3: colA, colB = (180, 180, 180), (255, 255, 255)
        for k in range(16, 0, -1):
            tt = t - k * 0.012
            bb = ball_state(tt)
            if bb is None or bb[3] != phase: continue
            u = 1 - k / 16
            r = C.s(26 * (0.35 + 0.75 * u))
            jit = math.sin(tt * 90 + k) * C.s(5)
            X, Y = C.P((bb[0], bb[1]))
            d.ellipse([X - r, Y - r + jit, X + r, Y + r + jit], fill=mix(colA, colB, u) + (int(200 * u),))
            GX, GY = C.G((bb[0], bb[1])); gr = C.gs(40 * u + 10)
            g.ellipse([GX - gr, GY - gr, GX + gr, GY + gr], fill=tuple(int(c * u) for c in colA))
    X, Y = C.P((x, y)); r = C.s(27)
    d.ellipse([X - r - C.s(3), Y - r - C.s(3), X + r + C.s(3), Y + r + C.s(3)], fill=(15, 15, 15))
    d.ellipse([X - r, Y - r, X + r, Y + r], fill=(250, 250, 250))
    a = math.radians(spin)
    for k in range(5):
        ang = a + k * 2 * math.pi / 5
        px, py = X + math.cos(ang) * r * 0.62, Y + math.sin(ang) * r * 0.62
        pr = r * 0.27
        d.regular_polygon((px, py, pr), 5, rotation=math.degrees(ang), fill=(25, 25, 25))
    d.regular_polygon((X, Y, r * 0.3), 5, rotation=math.degrees(a), fill=(25, 25, 25))

def draw_boards(C, d, t):
    # mid-tier LED ribbon and pitch-side LED boards with scrolling text
    msgs = [('RONALDO  vs  MESSI   •   THE GOAT FIGHT   •   SIUUU   •   ', (255, 70, 60)),
            ('   CR7   •   LEO   •   FINAL ROUND   •   ', (110, 200, 255))]
    for (y0, y1, speed, mi) in [(628, 665, 140, 0), (964, 1036, -220, 1)]:
        txt, col = msgs[mi]
        a = C.P((-MARGIN, y0)); b = C.P((W + MARGIN, y1))
        d.rectangle([a, b], fill=(10, 10, 18))
        size = (y1 - y0) * 0.78
        fnt = font('Anton-Regular.ttf', C.s(size))
        tw = fnt.getlength(txt) / (C.z * SS)
        off = (t * speed) % tw
        x = -MARGIN - off
        flash = 0.75 + 0.25 * math.sin(t * 6)
        cc = tuple(int(c * flash) for c in col)
        while x < W + MARGIN:
            X, Y = C.P((x, y0 + (y1 - y0) * 0.1))
            d.text((X, Y), txt, font=fnt, fill=cc)
            x += tw
        d.rectangle([C.P((-MARGIN, y0)), C.P((W + MARGIN, y0 + 3))], fill=(60, 60, 80))

def draw_crowd_flashes(C, d, g, t, boost=1.0):
    fr = int(t * 30)
    rnd = random.Random(fr * 7919)
    n = int(6 * boost)
    for _ in range(n):
        x = rnd.uniform(-MARGIN, W + MARGIN); y = rnd.uniform(410, 950)
        X, Y = C.P((x, y)); r = C.s(rnd.uniform(3, 6))
        d.ellipse([X - r, Y - r, X + r, Y + r], fill=(255, 255, 255))
        GX, GY = C.G((x, y)); gr = C.gs(22)
        g.ellipse([GX - gr, GY - gr, GX + gr, GY + gr], fill=(200, 200, 220))

def draw_shadow(C, d, J):
    x = J['hip'][0]
    k = clamp(1 - J['_air'] / 500, 0.25, 1)
    rx, ry = C.s(150 * k), C.s(26 * k)
    X, Y = C.P((x, GROUND + 4))
    d.ellipse([X - rx, Y - ry, X + rx, Y + ry], fill=(0, 0, 0, int(110 * k)))

def draw_speedlines(C, d, t):
    for t0, t1 in SPEED:
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0)
            a = int(120 * math.sin(math.pi * u))
            rnd = random.Random(int(t * 30))
            for _ in range(22):
                y = rnd.uniform(500, 1500); x = rnd.uniform(-100, 1100); ln = rnd.uniform(120, 380)
                d.line([C.P((x, y)), C.P((x + ln, y))], fill=(255, 255, 255, a), width=max(1, int(C.s(rnd.uniform(2, 5)))))

def draw_aura(C, d, g, t, J, kit):
    if not (AURA[0] < t < AURA[1]):
        return 0.0
    u = (t - AURA[0]) / (AURA[1] - AURA[0])
    k = smooth(clamp(u * 2.5, 0, 1)) * (1 if u < 0.92 else (1 - u) / 0.08)
    puls = 0.8 + 0.2 * math.sin(t * 40)
    draw_glow_fighter(C, g, J, kit.glow, 1.0 + 1.4 * k * puls)
    rnd = random.Random(int(t * 30) * 31 + (1 if kit is MESSI else 0))
    hip = J['hip']
    for _ in range(int(26 * k)):
        x = hip[0] + rnd.uniform(-140, 140); y = GROUND - rnd.uniform(0, 620)
        ln = rnd.uniform(25, 70)
        d.line([C.P((x, y)), C.P((x, y - ln))], fill=kit.glow + (int(200 * k),), width=max(1, int(C.s(4))))
    # ground cracks / rocks
    for i in range(int(8 * k)):
        rr = random.Random(i * 13 + (7 if kit is MESSI else 0))
        x = hip[0] + rr.uniform(-140, 140); y = GROUND - ((t * 220 + rr.uniform(0, 300)) % 380)
        r = C.s(rr.uniform(5, 11))
        X, Y = C.P((x, y))
        d.ellipse([X - r, Y - r, X + r, Y + r], fill=(70, 80, 60))
    return k

def draw_confetti(C, d, t):
    if t < 15.05: return
    rnd = random.Random(42)
    for i in range(240):
        t0 = 15.05 + rnd.uniform(0, 3.5)
        if t < t0: continue
        x0 = rnd.uniform(-150, 1230); sp = rnd.uniform(160, 320)
        y = -60 + (t - t0) * sp
        if y > 1960: continue
        x = x0 + math.sin((t - t0) * rnd.uniform(2, 5) + i) * 40
        col = rnd.choice([(230, 30, 50), (20, 140, 70), (250, 210, 60), (255, 255, 255)])
        a = (t - t0) * rnd.uniform(5, 12)
        w, h = C.s(14), C.s(7) * abs(math.cos(a))
        X, Y = C.P((x, y))
        ca, sa = math.cos(a * 0.7), math.sin(a * 0.7)
        pts = [(X + ca * w - sa * h, Y + sa * w + ca * h), (X - ca * w - sa * h, Y - sa * w + ca * h),
               (X - ca * w + sa * h, Y - sa * w - ca * h), (X + ca * w + sa * h, Y + sa * w - ca * h)]
        d.polygon(pts, fill=col)


# ---------------------------------------------------------------- super powers
def power_level(who, t):
    k = 0.0
    if AURA[0] < t < AURA[1]:
        u = (t - AURA[0]) / (AURA[1] - AURA[0])
        k = smooth(clamp(u * 2.5, 0, 1)) * (1 if u < 0.92 else (1 - u) / 0.08)
    for ti, w, j, pw, col in IMPACTS:
        if w == who and pw >= 3:
            dt = ti - t
            if -0.15 < dt < 0.5:
                k = max(k, 0.75 * (1 - abs(dt - 0.15) / 0.35) if dt > -0.15 else 0)
    if who == 'R' and 15.1 < t < 20.4:   # victory flame
        k = max(k, 0.55 * smooth(clamp((t - 15.1) / 0.6, 0, 1)))
    return clamp(k, 0, 1)

def draw_flames(C, d, g, t, J, kit, k):
    fr = int(t * 60)
    rnd = random.Random(fr * 13 + (1 if kit is MESSI else 0))
    pts = ['hip', 'neck', 'head', 'handF', 'handB', 'footF', 'footB', 'kneeF', 'kneeB', 'sh', 'elbowF', 'elbowB']
    hot = tuple(min(255, int(c * 0.6 + 120)) for c in kit.glow)
    for n in range(int(34 * k)):
        p = J[rnd.choice(pts)]
        x = p[0] + rnd.uniform(-30, 30); y = p[1] + rnd.uniform(-20, 30)
        hgt = rnd.uniform(60, 170) * (0.6 + 0.6 * k) * BODY
        wid = rnd.uniform(14, 30) * BODY
        sway = math.sin(t * 18 + n) * 22
        base_l, base_r = (x - wid, y), (x + wid, y)
        tip = (x + sway, y - hgt)
        mid_l = (x - wid * 0.8 + sway * 0.3, y - hgt * 0.45); mid_r = (x + wid * 0.8 + sway * 0.3, y - hgt * 0.45)
        poly = [C.P(base_l), C.P(mid_l), C.P(tip), C.P(mid_r), C.P(base_r), C.P((x, y + wid * 0.6))]
        d.polygon(poly, fill=kit.glow + (int(110 * k),))
        core = [C.P((x - wid * 0.4, y)), C.P((x + sway * 0.6, y - hgt * 0.6)), C.P((x + wid * 0.4, y))]
        d.polygon(core, fill=hot + (int(170 * k),))
        gx, gy = C.G((x, y - hgt * 0.3)); gr = C.gs(wid * 2.2)
        g.ellipse([gx - gr, gy - gr * 1.6, gx + gr, gy + gr], fill=tuple(int(c * 0.35 * k) for c in kit.glow))
    # embers rising
    for n in range(int(30 * k)):
        rr = random.Random(n * 977 + (5 if kit is MESSI else 0))
        ph = rr.uniform(0, 1); sp = rr.uniform(0.6, 1.4)
        u = (t * sp + ph) % 1.0
        x = J['hip'][0] + rr.uniform(-160, 160) + math.sin(t * 4 + n) * 20
        y = GROUND - u * 750
        r = C.s(rr.uniform(3, 6) * (1 - u))
        X, Y = C.P((x, y))
        d.ellipse([X - r, Y - r, X + r, Y + r], fill=hot + (int(255 * k * (1 - u)),))
        gx, gy = C.G((x, y)); gr = C.gs(10)
        g.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=tuple(int(c * k * (1 - u)) for c in kit.glow))

def draw_arcs(C, d, g, t, J, kit, k):
    fr = int(t * 60)
    rnd = random.Random(fr * 31 + (9 if kit is MESSI else 3))
    names = ['head', 'handF', 'handB', 'footF', 'footB', 'hip', 'neck']
    for n in range(int(7 * k) + 1):
        a = J[rnd.choice(names)]
        ang = rnd.uniform(0, 2 * math.pi); ln = rnd.uniform(90, 240) * BODY
        b = (a[0] + math.cos(ang) * ln, a[1] + math.sin(ang) * ln * 0.8)
        pts = [a]
        for s_ in range(1, 7):
            u = s_ / 7
            pts.append((lerp(a[0], b[0], u) + rnd.uniform(-22, 22), lerp(a[1], b[1], u) + rnd.uniform(-22, 22)))
        pts.append(b)
        sp = [C.P(p) for p in pts]
        d.line(sp, fill=kit.glow + (int(230 * k),), width=max(1, int(C.s(7))), joint='curve')
        d.line(sp, fill=(255, 255, 255, int(255 * k)), width=max(1, int(C.s(2.5))), joint='curve')
        g.line([C.G(p) for p in pts], fill=tuple(int(c * k) for c in kit.glow), width=max(1, int(C.gs(26))))

def draw_power_ring(C, d, g, t, J, kit, k):
    x = J['hip'][0]
    for n in range(3):
        u = ((t * 2.2) + n / 3) % 1.0
        rx = (90 + 330 * u) * BODY; ry = rx * 0.26
        X, Y = C.P((x, GROUND + 4)); RX, RY = C.s(rx), C.s(ry)
        a = int(230 * k * (1 - u))
        d.ellipse([X - RX, Y - RY, X + RX, Y + RY], outline=kit.glow + (a,), width=max(1, int(C.s(6 * (1 - u) + 1))))
        gx, gy = C.G((x, GROUND + 4))
        g.ellipse([gx - C.gs(rx), gy - C.gs(ry), gx + C.gs(rx), gy + C.gs(ry)], outline=tuple(int(c * k * (1 - u)) for c in kit.glow), width=max(1, int(C.gs(18))))
    # light pillar
    X0, Y0 = C.P((x - 120, GROUND)); X1, Y1 = C.P((x + 120, -200))
    pil = [(X0 + (X1 - X0) * 0.3, Y0), ((X0 + X1) / 2 - C.s(30), Y1), ((X0 + X1) / 2 + C.s(30), Y1), (X1 - (X1 - X0) * 0.3, Y0)]
    gx0, gy0 = C.G((x, GROUND)); gx1, gy1 = C.G((x, -200))
    g.polygon([(gx0 - C.gs(70), gy0), (gx1 - C.gs(18), gy1), (gx1 + C.gs(18), gy1), (gx0 + C.gs(70), gy0)], fill=tuple(int(c * 0.35 * k) for c in kit.glow))

def draw_shockwaves(C, d, g, t):
    for i, (ti, who, j, pw, col) in enumerate(IMPACTS):
        dt = t - ti
        if pw < 2 or not (0 <= dt < 0.7): continue
        u = dt / 0.7
        x, y = impact_pos(i)
        # floor shockwave
        rx = (80 + (260 + 120 * pw) * ease_out(u)); ry = rx * 0.27
        X, Y = C.P((x, GROUND + 4))
        a = int(255 * (1 - u))
        d.ellipse([X - C.s(rx), Y - C.s(ry), X + C.s(rx), Y + C.s(ry)], outline=col + (a,), width=max(1, int(C.s(10 * (1 - u) + 1))))
        # air ring (distortion look)
        r = C.s((60 + 140 * pw) * ease_out(u))
        X, Y = C.P((x, y))
        d.ellipse([X - r, Y - r * 0.9, X + r, Y + r * 0.9], outline=(255, 255, 255, int(120 * (1 - u))), width=max(1, int(C.s(18 * (1 - u) + 1))))
    # ground cracks with glowing lava/energy that cool down
    for i, (ti, who, j, pw, col) in enumerate(IMPACTS):
        dt = t - ti
        if pw < 3 or not (0 <= dt < 2.2): continue
        k = 1 - dt / 2.2
        grow = ease_out(clamp(dt / 0.25, 0, 1))
        x = impact_pos(i)[0]
        rnd = random.Random(i * 7 + 1)
        for n in range(7 + pw):
            ang = rnd.uniform(0, 2 * math.pi)
            px, py = x, GROUND + 6
            pts = [(px, py)]
            L = rnd.uniform(110, 240) * (0.6 + 0.15 * pw) * grow
            for s_ in range(5):
                ang += rnd.uniform(-0.5, 0.5)
                px += math.cos(ang) * L / 5; py += math.sin(ang) * L / 5 * 0.28
                pts.append((px, py))
            sp = [C.P(p) for p in pts]
            d.line(sp, fill=(10, 8, 14, int(255 * min(1, k * 2))), width=max(1, int(C.s(7))), joint='curve')
            hotc = tuple(min(255, int(c * 0.7 + 90)) for c in col)
            d.line(sp, fill=hotc + (int(255 * k),), width=max(1, int(C.s(3))), joint='curve')
            g.line([C.G(p) for p in pts], fill=tuple(int(c * k) for c in col), width=max(1, int(C.gs(14))))
        # debris chunks
        for n in range(6 + 2 * pw):
            vx = rnd.uniform(-380, 380); vy = rnd.uniform(-900, -500)
            px = x + vx * dt; py = GROUND + vy * dt + 1600 * dt * dt
            if py > GROUND + 10: continue
            X, Y = C.P((px, py)); r = C.s(rnd.uniform(6, 14))
            rot = dt * rnd.uniform(5, 15)
            d.regular_polygon((X, Y, r), 4, rotation=math.degrees(rot), fill=(60, 54, 76))

def draw_afterimages(C, d, t):
    for t0, t1, who, j in TRAILS:
        if not (t0 <= t <= t1 + 0.06): continue
        kit = RONALDO if who == 'R' else MESSI
        for n, lag in enumerate((0.12, 0.08, 0.04)):
            tt = t - lag
            if tt < t0 - 0.05: continue
            Jg = joints(who, tt)
            draw_fighter(C, d, Jg, kit, mono=kit.glow + (22 + 18 * n,))

# ---------------------------------------------------------------- UI (final res)
def text_img(txt, fname, size, fill, stroke, sw, shadow=True):
    fnt = font(fname, size)
    bb = fnt.getbbox(txt, stroke_width=sw)
    pad = sw + 14
    im = Image.new('RGBA', (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    if shadow:
        dd.text((pad - bb[0] + 8, pad - bb[1] + 10), txt, font=fnt, fill=(0, 0, 0, 170), stroke_width=sw, stroke_fill=(0, 0, 0, 170))
    dd.text((pad - bb[0], pad - bb[1]), txt, font=fnt, fill=fill, stroke_width=sw, stroke_fill=stroke)
    return im

def paste_center(img, im, cx, cy, scale=1.0, rot=0.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01: return
    if abs(scale - 1) > 1e-3:
        im = im.resize((max(2, int(im.width * scale)), max(2, int(im.height * scale))), Image.BICUBIC)
    if abs(rot) > 0.01:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        a = im.getchannel('A').point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    img.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im)

def pop(u):  # overshoot pop-in
    if u <= 0: return 0
    if u >= 1: return 1
    return ease_back(u)

def draw_ui(img, t):
    d = ImageDraw.Draw(img, 'RGBA')
    # health bars
    top = 250
    if t > 1.6:
        k = clamp((t - 1.6) / 0.4, 0, 1)
        off = (1 - ease_out(k)) * -300
        for who, kit, left in (('R', RONALDO, True), ('M', MESSI, False)):
            hp, lag = health(who, t) / 100, health_lag(who, t) / 100
            bw, bh = 400, 40
            x0 = 40 if left else W - 40 - bw
            y0 = top + off
            d.polygon([(x0 - 6, y0 - 6), (x0 + bw + 6, y0 - 6), (x0 + bw + 6, y0 + bh + 6), (x0 - 6, y0 + bh + 6)], fill=(10, 10, 16, 230))
            d.rectangle([x0, y0, x0 + bw, y0 + bh], fill=(60, 10, 14))
            def span(v):
                return (x0 + bw * (1 - v), x0 + bw) if not left else (x0, x0 + bw * v)
            a, b = span(max(hp, lag)); d.rectangle([a, y0, b, y0 + bh], fill=(255, 255, 255))
            a, b = span(hp)
            c1 = (255, 210, 60) if hp > 0.5 else ((255, 120, 40) if hp > 0.25 else (230, 40, 40))
            if b > a:
                d.rectangle([a, y0, b, y0 + bh], fill=c1)
                d.rectangle([a, y0, b, y0 + bh * 0.35], fill=tuple(min(255, c + 50) for c in c1))
            # name plate
            nm = text_img(kit.name, 'Bangers-Regular.ttf', 64, kit.glow + (255,), (10, 10, 16), 5, shadow=False)
            nx = x0 + nm.width / 2 - 10 if left else x0 + bw - nm.width / 2 + 10
            paste_center(img, nm, nx, y0 + bh + 48)
        vs = text_img('VS', 'Bangers-Regular.ttf', 84, (255, 255, 255), (200, 30, 30), 6)
        paste_center(img, vs, W / 2, top + 20 + off)
    # intro title
    if t < 2.4:
        u = t / 2.2
        a1 = text_img('RONALDO', 'Bangers-Regular.ttf', 190, (255, 80, 70), (15, 5, 5), 10)
        a2 = text_img('MESSI', 'Bangers-Regular.ttf', 190, (120, 200, 255), (5, 10, 20), 10)
        vs = text_img('VS', 'Bangers-Regular.ttf', 150, (255, 230, 90), (20, 10, 0), 9)
        fade = 1 if t < 1.6 else clamp(1 - (t - 1.6) / 0.35, 0, 1)
        x1 = lerp(-400, W / 2, ease_out(clamp(t / 0.6, 0, 1)))
        x2 = lerp(W + 400, W / 2, ease_out(clamp((t - 0.25) / 0.6, 0, 1)))
        paste_center(img, a1, x1, 700, rot=6, alpha=fade)
        paste_center(img, vs, W / 2, 860, scale=pop(clamp((t - 0.6) / 0.35, 0, 1)), alpha=fade)
        paste_center(img, a2, x2, 1020, rot=6, alpha=fade)
    # FIGHT!
    if 1.85 < t < 2.9:
        u = (t - 1.85) / 1.05
        im = text_img('FIGHT!', 'Bangers-Regular.ttf', 260, (255, 235, 80), (120, 20, 0), 14)
        sc = pop(clamp(u / 0.25, 0, 1)) * (1 + 0.15 * u)
        paste_center(img, im, W / 2, 860, scale=sc, rot=-4, alpha=clamp((1 - u) / 0.3, 0, 1))
    # comic words
    for tt, wd in WORDS.items():
        dt = t - tt
        if 0 <= dt < 0.6 and wd != 'K.O.!!':
            i = [k[0] for k in IMPACTS].index(tt)
            x, y = impact_pos(i)
            C = Canvas(t)
            X, Y = (x - C.x0) * C.z, (y - C.y0) * C.z
            col = IMPACTS[i][4]
            im = text_img(wd, 'Bangers-Regular.ttf', 130, (255, 255, 255), col, 10)
            u = dt / 0.6
            paste_center(img, im, clamp(X, 200, W - 200), clamp(Y - 170 - 60 * u, 420, 1700),
                         scale=pop(clamp(u / 0.2, 0, 1)), rot=-10 + 20 * ((i * 37) % 2), alpha=clamp((1 - u) / 0.3, 0, 1))
    # K.O.
    if 12.45 < t < 14.4:
        u = (t - 12.45)
        im = text_img('K.O.', 'Bangers-Regular.ttf', 330, (255, 40, 40), (255, 240, 200), 14)
        sc = pop(clamp(u / 0.2, 0, 1)) * (1 + 0.04 * math.sin(u * 30) * (1 - clamp(u, 0, 1)))
        paste_center(img, im, W / 2, 760, scale=sc, rot=-6, alpha=clamp((14.4 - t) / 0.35, 0, 1))
    # SIUUU!
    if t > 15.08:
        u = t - 15.08
        im = text_img('SIUUU!', 'Bangers-Regular.ttf', 250, (255, 215, 60), (150, 10, 20), 14)
        shake = 6 * math.sin(u * 50) * max(0, 1 - u)
        paste_center(img, im, W / 2 + shake, 545, scale=pop(clamp(u / 0.25, 0, 1)) * (1 + 0.03 * math.sin(u * 6)), rot=-5)
    if t > 17.0:
        u = t - 17.0
        im = text_img('WINNER', 'Anton-Regular.ttf', 74, (255, 255, 255), (10, 10, 10), 5)
        im2 = text_img('CRISTIANO RONALDO', 'Bangers-Regular.ttf', 108, (255, 80, 70), (10, 5, 5), 8)
        a = clamp(u / 0.4, 0, 1)
        y = lerp(1820, 1640, ease_out(a))
        d.rectangle([0, y - 120, W, y + 90], fill=(0, 0, 0, int(150 * a)))
        paste_center(img, im, W / 2, y - 62, alpha=a)
        paste_center(img, im2, W / 2, y + 20, alpha=a)

# ---------------------------------------------------------------- frame
_BG = None
_VIG = None

def vignette():
    global _VIG
    if _VIG is None:
        v = Image.new('L', (W // 8, H // 8), 0)
        px = v.load()
        for y in range(v.height):
            for x in range(v.width):
                dx = (x / v.width - 0.5) * 2; dy = (y / v.height - 0.5) * 2
                r = math.sqrt(dx * dx * 1.1 + dy * dy * 0.75)
                px[x, y] = int(255 * clamp(1 - 0.55 * max(0, r - 0.55) ** 1.4, 0, 1))
        _VIG = Image.merge('RGB', [v.resize((W, H), Image.BILINEAR)] * 3)
    return _VIG

def render(t):
    global _BG
    if _BG is None:
        _BG = make_background()
    C = Canvas(t)
    img = city.compose(C, font, t)
    glow = Image.new('RGB', (W // 2, H // 2))
    g = ImageDraw.Draw(glow)
    d = ImageDraw.Draw(img, 'RGBA')
    JR, JM = joints('R', t), joints('M', t)
    impact_frame = IMPACT_FRAME[0] <= t <= IMPACT_FRAME[1]
    if impact_frame:
        img = Image.new('RGB', (W * SS, H * SS), (250, 250, 245))
        d = ImageDraw.Draw(img, 'RGBA')
        draw_fighter(C, d, JM, MESSI, mono=(8, 8, 8))
        draw_fighter(C, d, JR, RONALDO, mono=(8, 8, 8))
        X, Y = C.P(impact_pos(9))
        for k in range(40):
            a = k * math.pi / 20
            d.line([(X, Y), (X + math.cos(a) * C.s(1600), Y + math.sin(a) * C.s(1600))], fill=(8, 8, 8), width=int(C.s(3 + (k % 3) * 3)))
        out = img.resize((W, H), Image.LANCZOS)
        return out
    city.lightning(C, d, g, t, STRIKES)
    draw_speedlines(C, d, t)
    draw_shadow(C, d, JR); draw_shadow(C, d, JM)
    # rim glow + super powers
    kR = draw_aura(C, d, g, t, JR, RONALDO)
    kM = draw_aura(C, d, g, t, JM, MESSI)
    if kR == 0: draw_glow_fighter(C, g, JR, tuple(int(c * 0.45) for c in RONALDO.glow))
    if kM == 0: draw_glow_fighter(C, g, JM, tuple(int(c * 0.45) for c in MESSI.glow))
    pR, pM = power_level('R', t), power_level('M', t)
    if pR > 0.02: draw_power_ring(C, d, g, t, JR, RONALDO, pR); draw_flames(C, d, g, t, JR, RONALDO, pR)
    if pM > 0.02: draw_power_ring(C, d, g, t, JM, MESSI, pM); draw_arcs(C, d, g, t, JM, MESSI, pM)
    if AURA[0] < t < AURA[1]:
        draw_arcs(C, d, g, t, JR, RONALDO, pR * 0.6); draw_flames(C, d, g, t, JM, MESSI, pM * 0.5)
    draw_shockwaves(C, d, g, t)
    draw_afterimages(C, d, t)
    draw_trails(C, d, g, t)
    attacker_front = 'R'
    for t0, t1, who, j in TRAILS:
        if t0 <= t <= t1 + 0.1: attacker_front = who
    if attacker_front == 'R':
        draw_fighter(C, d, JM, MESSI); draw_fighter(C, d, JR, RONALDO)
    else:
        draw_fighter(C, d, JR, RONALDO); draw_fighter(C, d, JM, MESSI)
    draw_ball(C, d, g, t)
    draw_impacts(C, d, g, t)
    draw_confetti(C, d, t)
    city.draw_rain(C, d, t, C.P)
    out = img.resize((W, H), Image.LANCZOS)
    glow = glow.filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.BILINEAR)
    out = ImageChops.add(out, glow)
    # slow-mo tint & flash
    if SLOWMO[0] <= t <= SLOWMO[1] + 0.05:
        out = Image.blend(out, ImageChops.multiply(out, Image.new('RGB', (W, H), (190, 205, 255))), 0.5)
    fl = 0.0
    for ti, who, j, pw, col in IMPACTS:
        dt = t - ti
        if pw >= 3 and 0 <= dt < 0.12:
            fl = max(fl, (1 - dt / 0.12) * 0.45 * (pw / 5))
    if fl > 0:
        out = Image.blend(out, Image.new('RGB', (W, H), (255, 255, 255)), fl)
    out = ImageChops.multiply(out, vignette())
    draw_ui(out, t)
    # fade in / out
    if t < 0.25:
        out = Image.blend(Image.new('RGB', (W, H)), out, t / 0.25)
    if t > TMAP[-1][1] - 0.5:
        out = Image.blend(out, Image.new('RGB', (W, H)), clamp((t - (TMAP[-1][1] - 0.5)) / 0.5, 0, 1))
    return out

# ---------------------------------------------------------------- audio
def audio(path):
    import numpy as np, wave
    sr = 44100; n = int(DURATION * sr) + sr
    rng = np.random.default_rng(3)
    L = np.zeros(n); Rr = np.zeros(n)
    def band_noise(m, lo, hi):
        x = rng.standard_normal(m); X = np.fft.rfft(x); fr = np.fft.rfftfreq(m, 1 / sr)
        X[(fr < lo) | (fr > hi)] = 0; y = np.fft.irfft(X, m); return y / (np.abs(y).max() + 1e-9)
    # crowd bed
    crowd = band_noise(n, 300, 2500) * 0.10 + band_noise(n, 80, 600) * 0.08
    env = np.ones(n) * 0.7
    tt = np.arange(n) / sr
    for v, k in [(a2v(12.4), 1.0), (a2v(15.08), 1.3)]:
        env += k * np.clip((tt - v), 0, None) * np.exp(-np.clip(tt - v, 0, None) / 2.5) * 1.6
    L += crowd * env; Rr += np.roll(crowd, 900) * env
    # beat: 120 bpm, starts at FIGHT
    bpm = 128; beat = 60 / bpm
    kick = lambda m: np.sin(2 * np.pi * np.cumsum(np.linspace(140, 45, m)) / sr) * np.exp(-np.linspace(0, 9, m))
    hat = band_noise(int(0.05 * sr), 6000, 14000) * np.exp(-np.linspace(0, 8, int(0.05 * sr)))
    t0 = 1.9
    k_ = kick(int(0.25 * sr))
    bass_notes = [55, 55, 65.4, 49]
    v = t0; i = 0
    while v < DURATION - 1.0:
        a = v2a(v)
        if not (SLOWMO[0] < a < SLOWMO[1] + 0.02):
            s = int(v * sr)
            L[s:s + len(k_)] += k_ * 0.55; Rr[s:s + len(k_)] += k_ * 0.55
            hs = int((v + beat / 2) * sr)
            L[hs:hs + len(hat)] += hat * 0.07; Rr[hs:hs + len(hat)] += hat * 0.09
            m = int(beat * sr); f = bass_notes[(i // 4) % 4]
            tb = np.arange(m) / sr
            bass = np.sign(np.sin(2 * np.pi * f * tb)) * 0.06 * np.exp(-tb * 3)
            L[s:s + m] += bass; Rr[s:s + m] += bass
        v += beat; i += 1
    # impacts
    for ti, who, j, pw, col in IMPACTS:
        v = a2v(ti); s = int(v * sr); m = int(0.6 * sr)
        tb = np.arange(m) / sr
        thump = np.sin(2 * np.pi * np.cumsum(np.linspace(120 + 20 * pw, 35, m)) / sr) * np.exp(-tb * 7)
        crack = band_noise(m, 800, 9000) * np.exp(-tb * 30)
        x = (thump * 0.6 + crack * 0.45) * (0.45 + 0.15 * pw)
        if ti == 11.8:  # slow-mo boom
            m2 = int(2.0 * sr); tb2 = np.arange(m2) / sr
            x = np.sin(2 * np.pi * np.cumsum(np.linspace(70, 22, m2)) / sr) * np.exp(-tb2 * 1.6) * 1.1 + band_noise(m2, 40, 900) * np.exp(-tb2 * 2) * 0.5
        pan = 0.5
        L[s:s + len(x)] += x * (1.2 - pan); Rr[s:s + len(x)] += x * (0.8 + pan * 0.4)
    # whooshes for trails
    for t0_, t1_, who, j in TRAILS:
        v0, v1 = a2v(t0_), a2v(t1_)
        m = max(int((v1 - v0 + 0.1) * sr), 100)
        x = band_noise(m, 400, 3000) * np.sin(np.linspace(0, np.pi, m)) ** 2 * 0.16
        s = int(v0 * sr); L[s:s + m] += x; Rr[s:s + m] += x
    # power-up drone
    v0, v1 = a2v(AURA[0]), a2v(AURA[1]); s = int(v0 * sr); m = int((v1 - v0) * sr)
    tb = np.arange(m) / sr
    dr = (np.sin(2 * np.pi * (55 + 40 * tb / tb[-1]) * tb) + 0.5 * np.sin(2 * np.pi * (110 + 80 * tb / tb[-1]) * tb)) * 0.12 * (tb / tb[-1])
    dr += band_noise(m, 100, 1200) * 0.08 * (tb / tb[-1])
    L[s:s + m] += dr; Rr[s:s + m] += dr
    # fade out
    fo = int(0.8 * sr); e = int(DURATION * sr)
    for ch in (L, Rr):
        ch[e - fo:e] *= np.linspace(1, 0, fo); ch[e:] = 0
    mx = max(np.abs(L).max(), np.abs(Rr).max()) + 1e-9
    data = np.stack([L[:e], Rr[:e]], 1) / mx * 0.89
    data = (data * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(data.tobytes())

# ---------------------------------------------------------------- main
def frame_time(i):
    return v2a(i / FPS)

def render_frame(i):
    import numpy as np
    t = frame_time(i)
    if MB <= 1 or IMPACT_FRAME[0] - 0.05 <= t <= IMPACT_FRAME[1] + 0.05:
        return render(t)
    acc = None
    for k in range(MB):
        v = (i + (k / MB - 0.5) * 0.5) / FPS   # 180-degree shutter centred on the frame
        a = np.asarray(render(v2a(max(0.0, v))), dtype=np.float32)
        acc = a if acc is None else acc + a
    return Image.fromarray((acc / MB + 0.5).astype(np.uint8))

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'info':
        print(json.dumps({'frames': NFRAMES, 'duration': DURATION}))
    elif mode == 'still':
        i = int(sys.argv[2]); render_frame(i).save(sys.argv[3])
    elif mode == 'atime':  # render at an animation time
        render(float(sys.argv[2])).save(sys.argv[3])
    elif mode == 'frames':
        a, b, out = int(sys.argv[2]), min(int(sys.argv[3]), NFRAMES), sys.argv[4]
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                              '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow',
                              '-crf', '15', '-pix_fmt', 'yuv420p', '-profile:v', 'high', out], stdin=subprocess.PIPE)
        import time
        st = time.time()
        for i in range(a, b):
            p.stdin.write(render_frame(i).tobytes())
            if (i - a) % 10 == 0:
                print(f'frame {i} ({time.time() - st:.1f}s)', flush=True)
        p.stdin.close(); p.wait()
    elif mode == 'audio':
        audio(sys.argv[2])
