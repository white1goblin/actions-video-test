# Per-frame direction for "Ghost Run" (final). exec'd inside vx_ghost.py after vx_ghost_world.py, vx_ghost_lines.py, vx_ghost_vo_len.py.
# apply(f) poses everything for frame f from scratch; overlay(f) returns the HUD/flash spec for the post pass.
# Timeline = script.md, retimed to the measured Gemini TTS lines (LINES / VO_LEN). Mouths follow the VO envelope (VO_MOUTH).

SHOTS = [
    (1, 144, "hook"), (145, 180, "card"), (181, 372, "gate"), (373, 516, "sign"), (517, 664, "pipjump"), (665, 880, "slime"),
    (881, 1010, "gateghost"), (1011, 1160, "sun"), (1161, 1440, "rainbow"), (1441, 1640, "respawn"), (1641, 1960, "ice"),
    (1961, 2240, "ladder"), (2241, 2340, "points"), (2341, 2470, "boardcu"), (2471, 2680, "samehand"), (2681, 2860, "twoshot"),
    (2861, 3200, "crumble"), (3201, 3420, "leap"), (3421, 3520, "lowwide"), (3521, 3760, "lowpip"), (3761, 3940, "lowtwo"),
    (3941, 4200, "realise"), (4201, 4490, "slimepov"), (4491, 4590, "runpov"), (4591, 4700, "swing"), (4701, 4860, "bluehands"),
    (4861, 4965, "ghostkids"), (4966, 5040, "button"),
]
# key frames for checks (fixes + in-between beats)
TEST_FRAMES = [96, 300, 450, 612, 793, 822, 951, 1080, 1250, 1400, 1460, 1850, 2100, 2290, 2400, 2520, 2830, 3120, 3330, 3470, 3650, 3850,
               4020, 4300, 4560, 4610, 4660, 4760, 4920, 5010]
def shot_of(f):
    for i, (a, b, _) in enumerate(SHOTS):
        if a <= f <= b: return i, a, b
    return len(SHOTS) - 1, SHOTS[-1][0], SHOTS[-1][1]

def lerp(a, b, t): return a + (b - a) * t
def smooth(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def tt(f, a, b): return max(0.0, min(1.0, (f - a) / float(max(1, b - a))))
def L3(a, b, t): return tuple(lerp(a[i], b[i], t) for i in range(3))
def heading(a, b): return math.degrees(math.atan2(-(b[0] - a[0]), b[1] - a[1]))
def hop(p0, p1, u, h=1.0): return (lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u), lerp(p0[2], p1[2], u) + h * math.sin(math.pi * u))
def ease_out_back(t):
    t = max(0.0, min(1.0, t)); c = 1.7; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

# ---------------- hearts: a shared team bar of 3 (fall = lose one) ----------------
NHEART = 3
LOSS = [1426, 1900]            # carpet fall, ice shortcut fall
GAIN = [4680, 4692]            # finish beacon refills
def hearts_at(f):
    if f <= 144: return 1      # hook = flash-forward to the final gap
    return NHEART - sum(1 for x in LOSS if x <= f) + sum(1 for x in GAIN if x <= f)

def hud_state(f):
    n = max(0, min(NHEART, hearts_at(f))); st = ["F" if i < n else "E" for i in range(NHEART)]; shake = 0
    for x in LOSS:
        if 0 <= f - x < 12 and f > 144:
            if ((f - x) // 2) % 2 == 0 and n < NHEART: st[n] = "W"
            if f - x < 8: shake = 1 if (f - x) % 2 == 0 else -1
    for x in GAIN:
        if 0 <= f - x < 6 and n >= 1: st[n - 1] = "W"
    return st, shake

def overlay(f):
    i, a, b = shot_of(f)
    ov = {}
    if SHOTS[i][2] == "card":                      # "TEN MINUTES EARLIER" card
        if f <= 148: ov["white"] = 1.0
        elif f <= 152: ov["white"] = 1.0 - (f - 148) / 4.0
        elif f >= 175: ov["white"] = (f - 174) / 6.0
        return ov
    if i == 0 and f >= 138: ov["white"] = (f - 137) / 7.0
    if SHOTS[i][2] == "gate" and f <= 186: ov["white"] = 1.0 - (f - 180) / 6.0
    if 4672 <= f < 4680: ov["white"] = 0.55 * (1 - (f - 4672) / 8.0)        # beacon slam flash
    st, shake = hud_state(f)
    ov["hearts"] = st; ov["shake"] = shake
    if f >= 5032: ov["black"] = min(1.0, (f - 5031) / 5.0)
    return ov

# ---------------- visibility ----------------
def vis(o, show):
    o.hide_render = not show
    for c in o.children_recursive: c.hide_render = not show

# ---------------- small rotation maths (for aiming arms at a point) ----------------
def _m_euler(rx, ry, rz):
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    Rx = ((1, 0, 0), (0, cx, -sx), (0, sx, cx)); Ry = ((cy, 0, sy), (0, 1, 0), (-sy, 0, cy)); Rz = ((cz, -sz, 0), (sz, cz, 0), (0, 0, 1))
    return _mm(Rz, _mm(Ry, Rx))
def _mm(A, B): return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)) for i in range(3))
def _mv(A, v): return tuple(sum(A[i][k] * v[k] for k in range(3)) for i in range(3))
def _mt(A): return tuple(tuple(A[j][i] for j in range(3)) for i in range(3))

def aim(ch, side, target):
    """arm euler (deg) so that arm `side` ('L'/'R') of ch (already posed with setp) points at world `target`"""
    Mr = _m_euler(*[R(v) for v in ch["_rot"]]); Mh = _m_euler(*[R(v) for v in ch["_hip"]]); s = ch.get("scale", 1.0)
    sh_local = ((6 if side == "L" else -6) * P, 0, 12 * P)
    hip_off = (0, 0, 12 * P)
    p = _mv(Mr, tuple(s * (hip_off[i] + _mv(Mh, sh_local)[i]) for i in range(3)))
    sh = tuple(ch["loc"][i] + p[i] for i in range(3))
    d = tuple(target[i] - sh[i] for i in range(3)); n = math.sqrt(sum(v * v for v in d)) or 1; d = tuple(v / n for v in d)
    dl = _mv(_mt(_mm(Mr, Mh)), d)
    a = math.asin(max(-1, min(1, dl[1]))); b = math.atan2(-dl[0], -dl[2])
    return (math.degrees(a), math.degrees(b), 0)

def setarm(ch, side, rot):
    ch["arm" + side].rotation_euler = tuple(R(v) for v in rot)

# ---------------- characters ----------------
def setp(ch, loc, rz=0, rx=0, ry=0, hip=(0, 0, 0), head=(0, 0, 0), armL=(0, 0, 0), armR=(0, 0, 0), legL=0, legR=0, htop=None, scale=1.0, sq=1.0):
    ch["root"].location = loc; ch["root"].rotation_euler = (R(rx), R(ry), R(rz))
    ch["root"].scale = (scale * (2 - sq) ** 0.5, scale * (2 - sq) ** 0.5, scale * sq)
    ch["hip"].rotation_euler = tuple(R(v) for v in hip); ch["head"].rotation_euler = tuple(R(v) for v in head)
    ch["armL"].rotation_euler = tuple(R(v) for v in armL); ch["armR"].rotation_euler = tuple(R(v) for v in armR)
    ch["legL"].rotation_euler = (R(legL), 0, 0); ch["legR"].rotation_euler = (R(legR), 0, 0)
    ch["on"] = True; ch["loc"] = loc; ch["scale"] = scale; ch["_rot"] = (rx, ry, rz); ch["_hip"] = hip
    ch["htop"] = htop if htop is not None else loc[2] + 2.05 * scale

def off(ch):
    ch["root"].location = HIDE; ch["on"] = False

def setface(ch, f, name):
    if name not in ch["faces"]: name = "n"
    ch["face"] = name
    for k, o in ch["faces"].items(): o.hide_render = (k != name)
    blink = name in ("n", "ang", "sho", "yell", "smile", "smug", "sad", "grin", "flat") and ((f + ch["seed"]) % 83) < 3
    for o in ch["lids"]: o.hide_render = not blink

# mouth shapes per line while speaking (open face); the closed face is whatever the shot set
OPEN_PIP = {"yell": "L02 L07 L10 L14 L16 L18 L20 L21 L22 L29 L31 L33 L48 L49 L55", "grin": "L03 L05 L08 L12 L13 L26 L46 L50",
            "sho": "L17 L28 L36 L37 L40 L42 L53"}
OPEN_NOVA = {"yell": "L01 L19 L23 L30 L32 L44 L48 L55 L43", "lau": "L09 L39 L51", "sho": "L04 L06 L11 L15 L24 L25 L27 L34 L35 L38 L41 L45 L47 L52 L54"}
def _openmap(d):
    out = {}
    for k, v in d.items():
        for i in v.split(): out[i] = k
    return out
OPENF = {"PIP": _openmap(OPEN_PIP), "NOVA": _openmap(OPEN_NOVA)}
def speaking(who, f):
    """(line id, mouth open?) if `who` is speaking at frame f"""
    for (i, w, t, d, st) in LINES:
        if w != who and w != "BOTH": continue
        key = "%s_%s.wav" % (i, who)
        m = VO_MOUTH.get(key)
        if m is None: continue
        k = f - st
        if 0 <= k < len(m): return i, m[k] == "1"
    return None, False

def autotalk(f):
    for ch, who in ((pip, "PIP"), (nova, "NOVA")):
        if not ch.get("on") or ch.get("mute"): continue
        i, op = speaking(who, f)
        if i is None: continue
        base = ch.get("face", "n")
        if op:
            for o in ch["faces"].values(): o.hide_render = True
            ch["faces"][OPENF[who].get(i, "sho")].hide_render = False
            for o in ch["lids"]: o.hide_render = True
        else:
            setface(ch, f, base)

def walkp(ch, f, f0, f1, a, b, rz=None, run=False, z=0.0, cyc=16, amp=32, extra=None):
    t = tt(f, f0, f1); rz = heading(a, b) if rz is None else rz
    moving = f0 <= f <= f1
    s = math.sin(2 * math.pi * (f - f0) / cyc) if moving else 0.0
    lean = -14 if (run and moving) else 0          # hip + = lean back, so a run leans forward with a minus
    kw = dict(hip=(lean, 0, 0), legL=amp * s, legR=-amp * s, armL=(-amp * (1.3 if run else 0.8) * s, 0, 0), armR=(amp * (1.3 if run else 0.8) * s, 0, 0))
    if extra: kw.update(extra)
    setp(ch, (lerp(a[0], b[0], t), lerp(a[1], b[1], t), z + (0.05 * abs(s) if moving else 0)), rz, **kw)

def climb(ch, f, f0, f1, x, y, z0, z1, rz=0, head=(0, 0, 0)):
    """ladder climb: alternating arms/legs, body on the ladder face"""
    t = tt(f, f0, f1); s = math.sin(2 * math.pi * (f - f0) / 14) if f0 <= f <= f1 else 0
    setp(ch, (x, y, lerp(z0, z1, t)), rz, armL=(150 + 22 * s, 0, 6), armR=(150 - 22 * s, 0, -6), legL=25 * s + 10, legR=-25 * s + 10, head=head)

def respawn_scale(f, f0):
    """pop-in at the checkpoint: 0 -> overshoot -> 1"""
    if f < f0: return 0.0
    return max(0.02, ease_out_back(tt(f, f0, f0 + 12)))

CROSS = dict(armL=(75, 0, 50), armR=(75, 0, -50))     # arms folded

# ---------------- camera ----------------
CAMSTATE = {}
def setcam(f, c, t, lens, shake=0.0):
    if shake:
        c = (c[0] + shake * math.sin(f * 1.7) + shake * 0.5 * math.sin(f * 4.3), c[1] + shake * 0.6 * math.sin(f * 2.3 + 1),
             c[2] + shake * math.sin(f * 3.1 + 2))
    cam.location = c; tgt.location = t; cd.lens = lens; CAMSTATE["lens"] = lens
    CAMSTATE["c"] = c; CAMSTATE["t"] = t

def cd_lens(): return CAMSTATE.get("lens", 24)
def cam_basis():
    c, t = CAMSTATE["c"], CAMSTATE["t"]
    fw = [t[i] - c[i] for i in range(3)]; n = math.sqrt(sum(v * v for v in fw)); fw = [v / n for v in fw]
    rt = [fw[1], -fw[0], 0.0]; n = math.hypot(rt[0], rt[1]) or 1; rt = [v / n for v in rt]
    up = [rt[1] * fw[2] - rt[2] * fw[1], rt[2] * fw[0] - rt[0] * fw[2], rt[0] * fw[1] - rt[1] * fw[0]]
    return c, fw, rt, up
def cam_pt(x, y, d):
    c, fw, rt, up = cam_basis()
    return tuple(c[i] + rt[i] * x + up[i] * y + fw[i] * d for i in range(3))

def mv(c0, t0, c1, t1, f, a, b):
    u = smooth(tt(f, a, b)) * 0.6 + tt(f, a, b) * 0.4
    return L3(c0, c1, u), L3(t0, t1, u)

# ---------------- light: sky phase follows the sunset timer ----------------
V0, V1 = (0.004, 0.002, 0.012), (0.05, 0.025, 0.09)
PHASES = {  # horizon, glow, zenith, bg strength, sun energy, sun colour, exposure
    "golden":   ((1.00, 0.50, 0.16), (1.00, 0.66, 0.40), (0.20, 0.38, 0.85), 1.00, 3.8, (1.0, 0.74, 0.48), 0.20),
    "sunset":   ((1.00, 0.34, 0.08), (0.95, 0.42, 0.30), (0.18, 0.16, 0.52), 0.95, 3.2, (1.0, 0.58, 0.30), 0.32),
    "late":     ((0.95, 0.22, 0.06), (0.62, 0.24, 0.34), (0.10, 0.08, 0.32), 0.90, 2.4, (1.0, 0.48, 0.24), 0.50),
    "dusk":     ((0.42, 0.16, 0.24), (0.20, 0.11, 0.30), (0.04, 0.05, 0.18), 0.80, 0.7, (0.55, 0.65, 1.0), 0.45),
    "lastsun":  ((1.00, 0.24, 0.05), (0.55, 0.18, 0.30), (0.06, 0.05, 0.22), 0.90, 1.8, (1.0, 0.45, 0.22), 0.62),
    "twilight": ((0.40, 0.16, 0.36), (0.18, 0.10, 0.32), (0.03, 0.03, 0.15), 0.90, 0.5, (0.60, 0.66, 1.0), 1.05),
}
PHASE_KEYS = [(0, "golden"), (1030, "golden"), (2400, "sunset"), (3300, "late"), (4400, "lastsun"), (4690, "twilight")]
def phase_at(f):
    for (fa, pa), (fb, pb) in zip(PHASE_KEYS, PHASE_KEYS[1:]):
        if fa <= f <= fb:
            u = tt(f, fa, fb); A, B = PHASES[pa], PHASES[pb]
            return tuple(L3(A[i], B[i], u) if isinstance(A[i], tuple) else lerp(A[i], B[i], u) for i in range(7))
    return PHASES[PHASE_KEYS[-1][1]]

# Sun timer. It touches the red reset line at 1030 (Nova: "Sunset reset"), sinks slowly (still ~45% up through the climax),
# then plunges in the last seconds and is gone exactly as the kids slam the finish beacon (4672 = 3:14.7).
SUN_TOUCH, SUN_SLOW, SUN_GONE = 1030, 4560, 4672
def sun_visible(f):
    if f <= SUN_TOUCH: return 1.0
    if f <= SUN_SLOW: return lerp(1.0, 0.40, tt(f, SUN_TOUCH, SUN_SLOW))
    return lerp(0.40, 0.0, tt(f, SUN_SLOW, SUN_GONE) ** 1.3)
def sun_elev(f):
    base = LINE_Z + 0.8
    if f <= SUN_TOUCH:   # still above the line, sliding down onto it
        zc = base + SUN_HS + 70.0 * (1 - smooth(tt(f, 0, SUN_TOUCH))) ** 1.5
    else:
        v = sun_visible(f); zc = base + 2 * SUN_HS * v - SUN_HS - (0.6 if v <= 0 else 0)
    return math.degrees(math.atan(zc / SUN_D))

def lights(f, key=0.0, mode=None, fill=0.0, fx=None):
    fe = f if fx is None else fx
    hor, glow, zen, bgs, se, scol, expo = PHASES[mode] if mode else phase_at(fe)
    sky((V0, V1, hor, glow, zen), bgs)
    sc.view_settings.exposure = expo
    sun.data.energy = se; sun.data.color = scol
    place_sun(sun_elev(fe))
    c = CAMSTATE["c"]
    keyL.location = (c[0], c[1], c[2] + 0.6); keyL.data.energy = key
    keyL.data.color = (0.75, 0.82, 1.0) if mode in ("dusk", "twilight") else (1.0, 0.82, 0.66)
    if fill:
        _, fw, rt, up = cam_basis()
        fillL.location = (c[0] - rt[0] * 3, c[1] - rt[1] * 3, c[2] + 1.5); fillL.data.energy = fill
    else:
        fillL.location = HIDE; fillL.data.energy = 0

# ---------------- POV hands ----------------
REST_R = ((0.44, -0.36, -0.95), (22, 14, 0)); REST_L = ((-0.44, -0.36, -0.95), (22, -14, 0))
def handpose(hd, loc, rot, show=True, thumb=False, held=False):
    hd["e"].location = loc; hd["e"].rotation_euler = tuple(R(v) for v in rot)
    vis(hd["e"], show)
    hd["thumb"].hide_render = not (show and thumb)
    vis(hd["held"], show and held)

def hand_mat(mat):
    for hd in (HAND_R, HAND_L):
        setmat(hd["arm"], mat); setmat(hd["thumb"], mat)
        setmat(hd["sleeve"], M["sleeve"] if mat is M["hand"] else mat); setmat(hd["cuff"], M["cuff"] if mat is M["hand"] else mat)

def hand_drop(f, f0, f1):
    """0 -> 1: the hand sinks out of the bottom of frame"""
    return smooth(tt(f, f0, f1))

# ---------------- effects ----------------
def crumble_tv(y): return 2856 + 30 * (y - 65)       # frame each bridge block starts to vanish (front sweeps toward the kids)
def crumble(f):
    used = 0
    for (o, y) in CRUMBLE:
        k = f - crumble_tv(y)
        o.location = (2.5, y, 5.5); o.scale = (1, 1, 1); o.rotation_euler = (0, 0, 0); setmat(o, M["crack"])
        if k < -30: continue
        if k < 0:                      # warning: shiver, harder as it gets close; last frames blink orange
            a = 0.02 + 0.05 * tt(k, -30, 0)
            o.location = (2.5 + a * math.sin(f * 2.1 + y), y, 5.5 + a * 0.7 * math.sin(f * 2.9 + y))
            if k > -10 and (k // 2) % 2 == 0: setmat(o, M["flash"])
        elif k < 6:                    # big orange flash, swells
            s = 1.0 + 0.12 * math.sin(math.pi * k / 6.0); o.scale = (s, s, s); setmat(o, M["flash"])
        elif k < 70:                   # breaks loose and tumbles into the void, still glowing for a moment
            d = (k - 6) / 24.0
            rr = random.Random(y * 7)
            o.location = (2.5 + rr.uniform(-0.6, 0.6) * d, y + rr.uniform(-0.3, 0.3) * d, 5.5 - 0.6 * d - 4.9 * d * d)
            o.rotation_euler = (d * rr.uniform(2, 5), d * rr.uniform(-3, 3), d * rr.uniform(-2, 2))
            s = max(0.35, 1.0 - 0.45 * d); o.scale = (s, s, s)
            if k < 22 and (k // 3) % 2 == 0: setmat(o, M["flash"])
        else:
            o.location = HIDE
        if 0 <= k < 46:                # debris burst: chunks of the block + embers
            rr = random.Random(y * 13)
            for j in range(9):
                if used >= len(VDUST): break
                d = (k - rr.uniform(0, 4)) / 24.0
                if d < 0: continue
                vx, vy, vz = rr.uniform(-1.6, 1.6), rr.uniform(-1.3, 1.3), rr.uniform(0.4, 2.2)
                VDUST[used].location = (2.5 + vx * d * 1.6, y + vy * d * 1.6, 5.6 + vz * d - 4.9 * d * d)
                sc_ = max(0.25, 1.3 - d); VDUST[used].scale = (sc_, sc_, sc_)
                VDUST[used].rotation_euler = (d * 6 + j, d * 4, 0)
                used += 1

def sparks(f, center, spread=0.5, n=14, seed=3, rise=0.6, size=1.0):
    rr = random.Random(seed)
    for k, o in enumerate(SPARK[:n]):
        ph = (f * 0.05 + rr.random()) % 1.0
        o.location = (center[0] + rr.uniform(-spread, spread), center[1] + rr.uniform(-spread, spread), center[2] + rr.uniform(-spread, spread) + ph * rise)
        s = (1.0 - ph) * size; o.scale = (s, s, s)

def burst(f, f0, center, n=24, seed=4, speed=1.6, size=1.4):
    """respawn / beacon burst: sparks fly out from a point, then fade"""
    k = f - f0
    if k < 0 or k > 30: return
    rr = random.Random(seed)
    for j, o in enumerate(SPARK[:n]):
        a = rr.uniform(0, 2 * math.pi); e = rr.uniform(-0.3, 1.0); v = speed * rr.uniform(0.6, 1.2)
        d = k / 24.0
        o.location = (center[0] + math.cos(a) * v * d, center[1] + math.sin(a) * v * d, center[2] + e * v * d + 0.4 * d)
        s = size * max(0.0, 1.0 - k / 30.0); o.scale = (s, s, s)

def ghost_opacity(v):
    M["ghost"].node_tree.nodes["MIX"].inputs["Fac"].default_value = v

def portal(v):
    M["portal"].node_tree.nodes["MIX"].inputs["Fac"].default_value = v

def slime_sq(o, k, amp=0.25, decay=6.0):
    sq = 1 - amp * math.exp(-k / decay) * math.cos(k * 0.9); o.scale = (2 - sq, 2 - sq, sq)

# ---------------- props reset ----------------
def reset(f):
    for ch in CHARS:
        off(ch); ch["mute"] = False
        ch["root"].scale = (1, 1, 1)
    ghost["thumb"].hide_render = True
    for o in (slime, slime2): o.location = HIDE; o.scale = (1, 1, 1); o.rotation_euler = (0, 0, 0)
    for o in VDUST + SPARK: o.location = HIDE; o.scale = (1, 1, 1); o.rotation_euler = (0, 0, 0)
    for o, p in zip(BUSHO, BUSH0): o.location = p; o.scale = (1, 1, 1)
    handpose(HAND_R, REST_R[0], REST_R[1], show=False); handpose(HAND_L, REST_L[0], REST_L[1], show=False)
    hand_mat(M["hand"] if f < 4740 else M["ghost"])
    vis(card, False)
    board_state("A" if f < 2241 else ("B" if f < 4690 else "C"))
    portal(0.35 if (f <= 144 or f >= 905) else (0.12 if f < 885 else lerp(0.12, 0.5, tt(f, 885, 905))))
    ghost_opacity(0.55)
    LANT_L.data.energy = 0
    setmat(BCF["beam"], M["beamB"] if f >= 4716 else M["beamG"])
    BCF["light"].data.color = (0.35, 0.65, 1.0) if f >= 4716 else (1.0, 0.75, 0.3)
    BCF["light"].data.energy = 260 if f >= 4716 else 120
    if 4672 <= f < 4700: BCF["light"].data.energy = 120 + 900 * (1 - tt(f, 4672, 4700))
    crumble(f)
    PROJ_EXTRA.clear()

# =============================== SHOTS ===============================
def s_hook(f, a, b):   # HOOK (flash-forward): POV mid-jump over the final gap, 1 heart, ghost leaps into empty air and vanishes
    t = tt(f, a, b)
    setcam(f, (1.1, lerp(91.4, 93.2, t), 8.5 - 0.5 * t * t), (1.3, 104.0, 7.9 - 0.6 * t), 22, shake=0.01)
    gt = tt(f, 30, 130)
    gy = lerp(94.5, 101.5, gt); gz = 6.6 + 1.2 * math.sin(math.pi * min(1.0, gt * 1.1))
    setp(ghost, (0.2, gy, gz), 8, hip=(-22, 0, 0), legL=55, legR=-40, armL=(150, 0, 10), armR=(115, 0, -10))
    ghost_opacity(0.55 * (1 - smooth(tt(f, 112, 132))))
    if f < 132: sparks(f, (0.2, gy - 0.6, gz + 1.0), 0.6, n=18, seed=1, rise=-0.8)
    sw = 4 * math.sin(f * 0.5)
    handpose(HAND_R, (0.50, -0.36, -1.0), (48 + sw, 18, -10), show=True)
    handpose(HAND_L, (-0.50, -0.36, -1.0), (48 - sw, -18, 10), show=True)
    PROJ_EXTRA["finishbeacon"] = (1.5, 107.2, 7.2); PROJ_EXTRA["post"] = (LAST_POST[0], LAST_POST[1], 7.5)
    lights(f, key=0, fx=4530)

def s_card(f, a, b):
    setcam(f, (0, -12, 2), (0, 0, 2), 50)
    vis(card, True); s_ = 0.9 + 0.1 * smooth(tt(f, 150, 160)); cardtxt.scale = (s_, s_, s_)
    lights(f, mode="golden")

def s_gate(f, a, b):   # gate wide: record board "FASTEST RUN: ??? - 3:12"; Pip claims it, Nova unimpressed
    c, t = mv((-2.3, -14.2, 2.8), (0.3, 2.0, 6.0), (-2.0, -12.9, 2.7), (0.3, 2.0, 5.9), f, a, b)
    setcam(f, c, t, 20)
    pp, npos = (-1.3, -1.3), (1.4, -1.8)
    point = smooth(tt(f, 190, 204)) * (1 - smooth(tt(f, 300, 314)))
    pt = 160 + 8 * math.sin(f * 0.3)
    shrug = smooth(tt(f, 322, 330)) * (1 - smooth(tt(f, 348, 360)))
    setp(pip, (pp[0], pp[1], 0), heading(pp, (c[0], c[1])) + 20, armR=(lerp(0, pt, point) + 30 * shrug, -40 * shrug, 0), armL=(30 * shrug, 40 * shrug + 0, 20 * (1 - shrug)),
         hip=(-5 + 8 * shrug, 0, 0), head=(0, 0, -25 * point))
    setface(pip, f, "grin" if f < 320 else "smug")
    setp(nova, (npos[0], npos[1], 0), heading(npos, (c[0], c[1])) + 35, head=(0, 0, 15 if f < 250 else 30), **CROSS)
    setface(nova, f, "flat")
    PROJ_EXTRA["board"] = (0, BOARD_Y, BOARD_Z); PROJ_EXTRA["boardtop"] = (0, BOARD_Y, BOARD_Z + BH / 2 + 0.3)
    lights(f, key=30)

def s_sign(f, a, b):   # insert: Nova reads the Ghost Gate sign aloud (the rule the climax pays off); Pip bored behind
    setcam(f, (-3.75, -1.55, 1.85), (-3.85, 2.4, 1.62), lerp(28, 31, tt(f, a, b)))
    np_ = (-2.75, 1.85)
    pointing = smooth(tt(f, 384, 396))
    setp(nova, (np_[0], np_[1], 0), heading(np_, (-4.3, 2.4)) - 35, head=(0, 0, -25 if f < 470 else 20),
         armL=(lerp(0, 80, pointing) + 6 * math.sin(f * 0.15), lerp(0, -40, pointing), 0), armR=(10, 0, 0))
    setface(nova, f, "n")
    pp = (-6.05, 3.55)
    yawn = smooth(tt(f, 440, 452)) * (1 - smooth(tt(f, 476, 488)))
    setp(pip, (pp[0], pp[1], 0), heading(pp, (-3.75, -1.55)) + 10, armR=(lerp(0, 165, yawn), 0, 0), armL=(lerp(75, 165, yawn), 0, lerp(50, 0, yawn)), hip=(6, 0, 0))
    setface(pip, f, "sho" if yawn > 0.5 else "smug")
    PROJ_EXTRA["sign"] = (SIGNP[0], SIGNP[1], 1.75)
    lights(f, key=24, fill=12)

PJ_CAM = (10.6, -8.6)
def s_pipjump(f, a, b):   # the Pip-jump: swing around the fence post with one hand on it; Nova watches
    j0, j1 = 586, 640
    u = smooth(tt(f, j0, j1)); st = (5.4, -3.4)
    cap = (PJ_POST[0], PJ_POST[1], 1.42)
    if f < j0:
        crouch = smooth(tt(f, 572, 586))
        setp(pip, (st[0], st[1], 0), heading(st, PJ_POST) + 20, armR=(30 - 70 * crouch, 0, 0), armL=(-30 - 50 * crouch, 0, 0), hip=(10 - 30 * crouch, 0, 0),
             legL=-10 * crouch, legR=-10 * crouch)
        setface(pip, f, "smug")
    elif f <= j1:
        ang = R(lerp(-135, 100, u)); r = 1.15
        x, y = PJ_POST[0] + r * math.cos(ang), PJ_POST[1] + r * math.sin(ang)
        z = 0.85 * math.sin(math.pi * u)
        rz = 0.6 * heading((x, y), PJ_CAM) + 0.4 * (math.degrees(ang) - 90)     # mostly turned to the lens
        kw = dict(ry=6 * math.sin(math.pi * u), legL=55 * math.sin(math.pi * u), legR=20 * math.sin(math.pi * u), head=(5, 0, 0))
        setp(pip, (x, y, z), rz, **kw)
        # which shoulder is nearer the post? that hand grabs the cap, the other swings out for balance
        lx = -math.sin(R(rz)) * 0; Mr = _m_euler(0, 0, R(rz)); rel = (PJ_POST[0] - x, PJ_POST[1] - y, 0)
        side = "L" if _mv(_mt(Mr), rel)[0] > 0 else "R"
        setarm(pip, side, aim(pip, side, cap)); setarm(pip, "R" if side == "L" else "L", (35, 75 if side == "L" else -75, 0))
        setface(pip, f, "grin")
    else:
        u2 = smooth(tt(f, j1, j1 + 15)); p0 = (PJ_POST[0] + 0.95 * math.cos(R(100)), PJ_POST[1] + 0.95 * math.sin(R(100)))
        land = f >= j1 + 15
        sq = 1 - 0.18 * math.exp(-(f - j1 - 15) / 3.0) if land else 1.0
        setp(pip, (lerp(p0[0], PJ_LAND[0], u2), lerp(p0[1], PJ_LAND[1], u2), 0.5 * math.sin(math.pi * u2)), -140,
             armR=(165, 0, -20) if land else (60, 0, 0), armL=(165, 0, 20) if land else (60, 0, 0), sq=sq)
        setface(pip, f, "grin")
    np_ = (4.0, -3.7)
    setp(nova, (np_[0], np_[1], 0), heading(np_, (7.6, -2.5)) - 15 + (25 if f > 650 else 0), head=(0, 0, 10), **CROSS)
    setface(nova, f, "flat" if f < 652 else "sho")
    setcam(f, PJ_CAM + (2.6,), (6.3, -2.0, 1.4), 26)
    PROJ_EXTRA["post"] = (PJ_POST[0], PJ_POST[1], 1.5)
    lights(f, key=30)

def s_slime(f, a, b):   # POV: YOU slip a slime block behind Pip -> BOING, upside down into the bush; Nova cracks up
    flight = tt(f, 748, 820)
    tgt_ = L3((-2.1, -1.1, 2.3), (-2.4, -1.4, 2.2), smooth(tt(f, 760, 820)))
    setcam(f, (1.4, -4.6, 1.62), tgt_, 24)
    SL = (-1.6, -0.6, 0.5)
    if f >= 704:
        slime.location = SL
        if 740 <= f < 800: slime_sq(slime, f - 744)
    reach = smooth(tt(f, 672, 700)) * (1 - smooth(tt(f, 706, 718)))
    drop = hand_drop(f, 712, 732)
    handpose(HAND_R, (0.44 - 0.12 * reach, -0.36 + 0.02 * reach - 0.45 * drop, -0.95 - 0.3 * reach), (22 + 28 * reach - 20 * drop, 14, 0),
             show=668 <= f <= 732, held=f < 704)
    if f < 740:
        setp(pip, (-1.5, 0.5, 0), 160, armR=(160, 0, -15), armL=(160, 0, 15)); setface(pip, f, "grin")
    elif f < 748:
        setp(pip, (-1.55, lerp(0.5, -0.5, tt(f, 740, 748)), 0.3 * tt(f, 740, 748)), 160, armL=(40, 0, 0), armR=(40, 0, 0)); setface(pip, f, "n")
    elif f < 820:
        u = flight
        x, y = lerp(-1.6, -4.3, u), lerp(-0.6, -3.3, u)
        z = lerp(1.0, 2.05, u) + 2.3 * math.sin(math.pi * u)
        rx = 200 * smooth(u)
        fl = 30 * math.sin(f * 0.9)
        setp(pip, (x, y, z), 64, rx=rx, armL=(150 + fl, 0, -35), armR=(150 - fl, 0, 35), legL=35 * math.sin(f * 0.7), legR=-25,
             htop=z + 2.0 * math.cos(R(rx)))
        setface(pip, f, "sho")
    else:   # crashes head-first into the bush: sinks in with a bounce, bush wobbles, legs kick
        k = f - 820
        dz = 0.35 * math.exp(-k / 5.0) * math.cos(k * 0.8)
        setp(pip, (BUSH[0], BUSH[1], 2.55 - dz), 64, rx=180, legL=20 * math.sin(f * 0.8), legR=-20 * math.sin(f * 0.8), armL=(10, 0, -30), armR=(10, 0, 30), htop=0.6)
        w = 0.12 * math.exp(-k / 8.0) * math.sin(k * 1.1)
        for o, p in zip(BUSHO, BUSH0): o.scale = (1 + w, 1 + w, 1 - w)
        if k < 24: burst(f, 820, (BUSH[0], BUSH[1], 1.3), n=10, seed=11, speed=1.0, size=0.9)
        setface(pip, f, "ang")
    lau = f >= 754
    np_ = (-2.2, 1.95)
    setp(nova, (np_[0], np_[1], 0), heading(np_, (1.4, -4.6)) + (0 if lau else 40), hip=((-8 + 6 * math.sin(f * 0.8)) if lau else 0, 0, 0),
         armR=(60, 0, -20) if lau else (0, 0, 0), armL=(60, 0, 20) if lau else (0, 0, 0))
    setface(nova, f, "lau" if lau else "flat")
    lights(f, key=26)

def s_gateghost(f, a, b):   # POV at the gate: portal wakes, the blue ghost steps out; YOU thumbs-up, it copies 6 frames later
    setcam(f, (0.0, -3.4, 1.62), (0.0, 3.0, 2.0), 24)
    k = tt(f, 896, 930)
    gy = lerp(3.0, 1.3, smooth(k))
    s = math.sin(2 * math.pi * (f - 896) / 16) if 896 <= f <= 930 else 0
    gup = smooth(tt(f, 951, 963)) * (1 - smooth(tt(f, 993, 1003)))
    setp(ghost, (0.0, gy, 0), 180, legL=30 * s, legR=-30 * s, armR=(-25 * s, 0, 0), armL=(lerp(25 * s, 88, gup), 0, 0))
    ghost["thumb"].hide_render = gup < 0.6
    ghost_opacity(0.55 * smooth(tt(f, 890, 912)))
    if f < 935: sparks(f, (0.0, gy, 1.2), 0.9, n=16, seed=7, rise=1.0)
    up = smooth(tt(f, 945, 957)) * (1 - smooth(tt(f, 987, 997)))
    handpose(HAND_R, (lerp(0.44, 0.24, up), lerp(-0.36, -0.20, up), lerp(-0.95, -0.85, up)), (lerp(22, 80, up), lerp(14, 0, up), 0),
             show=True, thumb=up > 0.6)
    pp, np_ = (-1.75, 0.3), (1.8, 0.5)
    setp(pip, (pp[0], pp[1], 0), heading(pp, (0, gy)) + (0 if f < 958 else -40), **(CROSS if f > 958 else {}))
    setface(pip, f, "sho" if f < 958 else "ang")
    setp(nova, (np_[0], np_[1], 0), heading(np_, (0, gy)) + (0 if f < 970 else 25), armL=(20, 0, 0))
    setface(nova, f, "sho")
    lights(f, key=20, fill=10)

def s_sun(f, a, b):   # over the kids' shoulders: the big square sun lands on the red reset line -> the countdown starts
    setcam(f, (2.2, -3.6, 1.95), (2.2 + 0.38 * 30, -3.6 + 0.925 * 30, 1.2), 32)
    pp, np_ = (2.45, -1.5), (4.05, -1.6)
    setp(pip, (pp[0], pp[1], 0), heading(pp, (pp[0] + 0.38, pp[1] + 0.925)), head=(8, 0, 0)); setface(pip, f, "sho")
    turn = smooth(tt(f, 1030, 1042))
    setp(nova, (np_[0], np_[1], 0), heading(np_, (np_[0] + 0.38, np_[1] + 0.925)) + 55 * turn, head=(0, 0, 20 * turn), armL=(lerp(0, 120, smooth(tt(f, 1100, 1112))), 0, 0))
    setface(nova, f, "n")
    PROJ_EXTRA["sun"] = (SUN_AZ[0] * SUN_D, SUN_AZ[1] * SUN_D, SUN_D * math.tan(R(sun_elev(f))))
    lights(f, key=18, fill=8)

RB_PATH = [(0.0, 5.2, 0)] + [(x, y, z) for (x, y, z, c) in RAINBOW] + [(0.6, 33.0, 2)]
def ghost_hops(f, f0, per=14):
    """ghost hops block to block ahead of the kids (safe route, skips the carpet)"""
    k = (f - f0) / float(per)
    if k <= 0: return RB_PATH[0], 0
    n = int(k)
    if n >= len(RB_PATH) - 1: return RB_PATH[-1], len(RB_PATH)
    return hop(RB_PATH[n], RB_PATH[n + 1], k - n, 0.9), n

def s_rainbow(f, a, b):   # rainbow single-block jumps; rule of three; the third block is a sneaky carpet
    c, t = mv((6.4, 1.2, 2.8), (0.2, 11.0, 0.7), (5.6, 11.0, 0.8), (1.2, 15.4, 0.55), f, 1340, 1390)
    setcam(f, c, t, lerp(22, 26, smooth(tt(f, 1340, 1390))))
    jumps = [((0.0, 5.0, 0), (0.0, 8.5, 0), 1250, 1276), ((0.0, 8.5, 0), (1.0, 11.5, 0), 1300, 1326), ((1.0, 11.5, 0), (CARPET[0], CARPET[1], 0), 1372, 1398)]
    pos = (0.0, 5.0, 0); rz = 0; face = "smug"; kw = {}
    for (p0, p1, j0, j1) in jumps:
        if f >= j0:
            u = tt(f, j0, j1); pos = hop(p0, p1, u, 1.1)
            rz = heading(p0, p1); face = "grin"
            if u < 1: kw = dict(armL=(120, 0, 0), armR=(120, 0, 0), legL=40, legR=-20)
            else:
                k = f - j1; kw = dict(sq=1 - 0.15 * math.exp(-k / 3.0), armL=(20, 0, 20), armR=(20, 0, -20))
    if 1340 <= f < 1372: kw = dict(armR=(150, 0, -20), armL=(20, 0, 20)); face = "grin"
    if f >= 1398:   # falls straight through the carpet
        d = (f - 1398) / 24.0; z = -4.9 * 1.3 * d * d
        pos = (CARPET[0], CARPET[1], z); rz = -125
        kw = dict(armL=(172, 0, -18), armR=(172, 0, 18), legL=25, legR=-25)
        face = "sho"
    if pos[2] > -12: setp(pip, pos, rz, **kw); setface(pip, f, face)
    np_ = (0.9, 4.6)
    setp(nova, (np_[0], np_[1], 0), heading(np_, (1.0, 11.5)) - 10, **CROSS)
    setface(nova, f, "flat" if f < 1400 else "sho")
    gp, n = ghost_hops(f, 1170)
    if n >= 5: gp = RAINBOW[4][:3]; gp = (gp[0], gp[1], gp[2])     # waits on the cyan block, tapping its wrist
    if n >= 5:
        setp(ghost, gp, 190, armL=(85, 0, -45), armR=(70 + 12 * math.sin(f * 0.6), 0, 35))
    else:
        prev = RB_PATH[max(0, n)]; nxt = RB_PATH[min(len(RB_PATH) - 1, n + 1)]
        setp(ghost, gp, heading(prev, nxt), armL=(110, 0, 0), armR=(110, 0, 0), legL=35, legR=-20)
    PROJ_EXTRA["carpet"] = CARPET
    lights(f, key=22)

def s_respawn(f, a, b):   # checkpoint: Pip pops back in (heart gone); the ghost is already there, tapping its wrist
    setcam(f, (-3.3, 29.2, 3.75), (0.5, 33.9, 2.95), 28)
    RP = (0.4, 33.4, 2)
    s = respawn_scale(f, 1448)
    if s > 0:
        wave_ = 25 * math.sin(f * 0.7) if 1506 <= f <= 1546 else 0
        lean = smooth(tt(f, 1566, 1580))
        setp(pip, RP, heading(RP, (-1.2, 34.5)) + (0 if f > 1560 else -45), scale=s,
             armL=(60 + wave_, 0, 20) if f < 1560 else (30, 0, 15), armR=(60 - wave_, 0, -20) if f < 1560 else (40, 0, -10),
             hip=(-12 * lean, 0, 0), head=(0, 0, 10 * lean))
        setface(pip, f, "sho" if f < 1470 else ("ang" if f < 1560 else "flat"))
    burst(f, 1446, (RP[0], RP[1], 3.0), n=26, seed=4, speed=1.8, size=1.6)
    gp = (-1.2, 34.6, 2)
    tap = smooth(tt(f, 1548, 1556))
    setp(ghost, gp, heading(gp, RP) + (0 if f > 1548 else 30), armL=(lerp(0, 85, tap), 0, lerp(0, -45, tap)),
         armR=(lerp(0, 70 + 12 * math.sin(f * 0.6), tap), 0, lerp(0, 35, tap)), head=(0, 0, -15 * tap))
    if f >= 1592:   # Nova hops in from the last rainbow block
        u = tt(f, 1592, 1614)
        np_ = hop((-1.0, 29.5, 2), (-1.4, 32.3, 2), u, 1.0)
        setp(nova, np_, heading((-1.0, 29.5), (-1.4, 32.3)) if u < 1 else heading((-1.4, 32.3), RP), armL=(110 if u < 1 else 10, 0, 0), armR=(110 if u < 1 else 10, 0, 0),
             sq=1 - 0.15 * math.exp(-(f - 1614) / 3.0) if u >= 1 else 1)
        setface(nova, f, "flat")
    lights(f, key=22, fill=10)

def s_ice(f, a, b):   # ice + ladders: Pip's "shortcut" slides him straight off the end; Nova on the safe route, ghost at the ladder
    if f < 1800:
        point = smooth(tt(f, 1652, 1664)) * (1 - smooth(tt(f, 1712, 1724)))
        setp(pip, (0, 40.0, 2), 0 - 30 * point, armR=(90 * point + 10, 0, 0), armL=(0, 0, 10)); setface(pip, f, "smug")
    elif f <= 1902:
        u = tt(f, 1830, 1880)
        y = lerp(40.0, 40.6, tt(f, 1800, 1830)) if f < 1830 else lerp(40.6, 46.9, u * u)
        z = 2.0
        if f > 1874: d = (f - 1874) / 24.0; z = 2.0 - 4.9 * d * d
        w = math.sin(f * 1.1) if f >= 1830 else 0
        setp(pip, (0, y, z), -12, rx=lerp(-8, 30, smooth(tt(f, 1866, 1886))), armL=(150 + 35 * w, 0, -40) if f >= 1830 else (0, 0, 0),
             armR=(110 - 35 * w, 0, 40) if f >= 1830 else (0, 0, 0), legL=25 if f >= 1830 else 0, legR=-15 if f >= 1830 else 0)
        setface(pip, f, "scared" if f > 1860 else "grin")
    np_ = (-6.0, 43.6)
    setp(nova, (np_[0], np_[1], 2), heading(np_, (0, 46.5)) + 10, armR=(95, 0, 0) if 1726 <= f <= 1930 else (0, 0, 0), armL=(0, 0, 15))
    setface(nova, f, "sho" if f > 1860 else "flat")
    setp(ghost, (-6.0, 45.6, 2), 175, armL=(85, 0, -45), armR=(70 + 12 * math.sin(f * 0.6), 0, 35))
    setcam(f, (1.9, 51.2, 3.4), L3((-1.7, 44.6, 2.5), (-1.2, 45.6, 2.2), smooth(tt(f, 1840, 1880))), 24)
    lights(f, key=24)

LAD = (-6.0, 46.05)
def s_ladder(f, a, b):   # respawn at the ladder foot, then the climb: they argue the whole way up; the ghost waits on top, then points
    setcam(f, (-2.6, 43.4, 3.4), L3((-6.0, 46.9, 4.9), (-6.0, 47.6, 5.9), smooth(tt(f, 2060, 2200))), 20)
    # Nova climbs first
    if f < 2000: setp(nova, (LAD[0] + 0.1, LAD[1] - 0.7, 2), 0, head=(20, 0, -30)); setface(nova, f, "flat")
    elif f < 2140: climb(nova, f, 2000, 2140, LAD[0], LAD[1], 2.0, 5.95, head=(-25 if 2076 <= f <= 2130 else 0, 0, -55 if 2076 <= f <= 2130 else 0)); setface(nova, f, "ang")
    else:
        u = tt(f, 2140, 2156); setp(nova, (LAD[0] + 0.25, lerp(LAD[1], 47.4, u), 6.0), 0, head=(0, 0, 0) if f < 2200 else (0, 0, 40)); setface(nova, f, "n")
    s = respawn_scale(f, 1972)
    if s > 0:
        if f < 2030: setp(pip, (LAD[0] + 0.9, LAD[1] - 1.4, 2), 30, scale=s, armL=(20, 0, 10), armR=(20, 0, -10)); setface(pip, f, "ang")
        elif f < 2200: climb(pip, f, 2040, 2200, LAD[0], LAD[1], 2.0, 5.6, head=(35 if f < 2075 else 10, 0, -50 if f < 2075 else -20)); setface(pip, f, "ang")
        else: setp(pip, (LAD[0], LAD[1], 5.6), 0, armL=(150, 0, 6), armR=(150, 0, -6), head=(25, 0, 0)); setface(pip, f, "sho")
        if 2030 <= f < 2040: setp(pip, (lerp(LAD[0] + 0.9, LAD[0], tt(f, 2030, 2040)), lerp(LAD[1] - 1.4, LAD[1], tt(f, 2030, 2040)), 2), 0)
    burst(f, 1970, (LAD[0] + 0.9, LAD[1] - 1.4, 3.0), n=24, seed=8, speed=1.6, size=1.4)
    turn = smooth(tt(f, 2176, 2196)); pnt = smooth(tt(f, 2196, 2210))
    gp = (-6.4, 48.6, 6)
    setp(ghost, gp, lerp(180, 0, 0) if f < 2176 else lerp(170, 175, turn), armL=(lerp(0, 100, pnt), 0, 0), head=(lerp(0, 10, pnt), 0, 0))
    if f < 2176: setp(ghost, gp, 175, armL=(85, 0, -45), armR=(70 + 12 * math.sin(f * 0.6), 0, 35))
    else: setp(ghost, gp, lerp(175, 0, turn), armL=(lerp(0, 100, pnt), 0, 0))
    lights(f, key=26, fill=12)

def s_points(f, a, b):   # on the pillar top: the ghost points back at the record board, far away; the kids turn to look
    setcam(f, (-6.1, 51.9, 7.75), (-2.4, 4.4, 8.4), lerp(30, 35, tt(f, a, b)))
    setp(ghost, (-6.15, 48.7, 6), 0 + 180, armL=(100, 0, 0))
    look = smooth(tt(f, 2252, 2272))
    setp(pip, (-7.0, 49.1, 6), lerp(30, 180, look), head=(8, 0, 0)); setface(pip, f, "sho")
    setp(nova, (-5.2, 49.3, 6), lerp(-30, -175, look), head=(8, 0, 0)); setface(nova, f, "sho")
    PROJ_EXTRA["board"] = (0, BOARD_Y, BOARD_Z)
    lights(f, key=10, fill=12)

def s_boardcu(f, a, b):   # CU record board, readable: DATE: TOMORROW
    setcam(f, (-5.4, 48.0, 9.4), (0.0, BOARD_Y, BOARD_Z), lerp(80, 88, tt(f, a, b)))
    PROJ_EXTRA["board"] = (0, BOARD_Y, BOARD_Z); PROJ_EXTRA["bL"] = (-BW / 2, BOARD_Y, BOARD_Z); PROJ_EXTRA["bR"] = (BW / 2, BOARD_Y, BOARD_Z)
    lights(f, key=0)

def s_samehand(f, a, b):   # POV: YOU raise a hand; the ghost raises the same one; thumbs-up, same; Nova clocks it
    setcam(f, (-2.1, 52.75, 7.62), (-2.0, 55.3, 7.4), 24)
    up = smooth(tt(f, 2500, 2520)) * (1 - smooth(tt(f, 2630, 2650)))
    gup = smooth(tt(f, 2506, 2526)) * (1 - smooth(tt(f, 2636, 2656)))   # 6 frames behind: a replay
    th = 2578 <= f <= 2628; gth = 2584 <= f <= 2634
    handpose(HAND_R, (lerp(0.36, 0.30, up), lerp(-0.42, -0.22, up), lerp(-0.72, -0.9, up)), (lerp(22, 90, up), lerp(14, 0, up), lerp(0, -6, up)), show=True, thumb=th)
    setp(ghost, (-2.0, 55.2, 6), 180, armL=(lerp(0, 168 if not gth else 95, gup), 0, -6), head=(0, 0, 0))
    ghost["thumb"].hide_render = not gth
    np_ = (-3.2, 55.4)
    setp(nova, (np_[0], np_[1], 6), heading(np_, (-2.1, 52.75)) - 25 + (25 if f > 2560 else 0), head=(0, 0, 15), armR=(40, 0, 0))
    setface(nova, f, "sho")
    sparks(f, (-2.0, 55.2, 7.0), 0.8, n=10, seed=9)
    lights(f, key=14, fill=20)

def s_twoshot(f, a, b):   # Pip and Nova: "So it already knows the way!" ... "And I kept ignoring it." (push in on Pip)
    k = smooth(tt(f, 2826, 2860))
    setcam(f, L3((0.55, 51.9, 7.35), (-0.4, 52.6, 7.3), k), L3((-2.0, 54.5, 7.25), (-2.45, 54.4, 7.35), k), lerp(30, 40, k))
    pp, np_ = (-2.65, 54.25), (-1.35, 54.75)
    ex = smooth(tt(f, 2688, 2698)) * (1 - smooth(tt(f, 2740, 2752)))
    small = smooth(tt(f, 2822, 2834))
    setp(pip, (pp[0], pp[1], 6), heading(pp, (0.55, 51.9)) - 25 + 25 * small, armL=(lerp(10, 150, ex), 0, 15), armR=(lerp(10, 150, ex), 0, -15),
         head=(-18 * small, 0, 0), hip=(-6 * small, 0, 0))
    setface(pip, f, "grin" if f < 2760 else ("n" if f < 2822 else "sad"))
    setp(nova, (np_[0], np_[1], 6), heading(np_, pp) + 20, armR=(lerp(0, 70, smooth(tt(f, 2752, 2762))) * (1 - small), 0, 0), head=(0, 0, 10))
    setface(nova, f, "n" if f < 2822 else "smile")
    lights(f, key=16, fill=14)

def s_crumble(f, a, b):   # crumbling bridge chase; Nova slips, Pip grabs her (first real teamwork), pulls her up
    by = 76.0
    if f < 3060:
        walkp(pip, f, 2900, 3060, (2.5, 71.0), (2.5, by), run=True, z=6); walkp(nova, f, 2908, 3060, (2.5, 70.0), (2.5, by + 0.8), run=True, z=6)
        setface(pip, f, "yell"); setface(nova, f, "yell")
    elif f < 3150:
        w = 0.05 * math.sin(f * 0.9)
        dip = smooth(tt(f, 3060, 3080))
        nz = lerp(6.0, 3.7, dip)
        # Pip kneels on the edge: shins sunk into the block, thighs angled back, torso over the edge, hand locked on Nova's
        setp(pip, (2.45, by + 0.05, 5.55), -90, hip=(-38, 0, 0), legL=-62, legR=-58, armL=(70, 0, -20), head=(28, 0, 0), htop=6 + 1.6)
        nhand = (3.22 - 0.1, by - 0.375 * 0, nz + w + 2.2)
        setp(nova, (3.22, by, nz + w), -90, armR=(180, 0, 0), armL=(70 + 30 * math.sin(f * 0.7), 0, -45), legL=20 * math.sin(f * 0.6), legR=-15)
        setarm(pip, "R", aim(pip, "R", (3.15, by - 0.36, nz + w + 2.15)))
        setface(pip, f, "yell"); setface(nova, f, "scared")
    else:   # pull up, both back on their feet
        u = smooth(tt(f, 3150, 3176))
        setp(nova, (lerp(3.22, 2.55, u), lerp(by, by + 0.8, u), lerp(3.7, 6.0, u)), lerp(-90, 0, u), armR=(lerp(180, 30, u), 0, 0), legL=-20 * (1 - u))
        setp(pip, (2.45, by + 0.05, lerp(5.55, 6.0, u)), lerp(-90, 0, u), hip=(lerp(-38, 0, u), 0, 0), legL=lerp(-62, 0, u), legR=lerp(-58, 0, u),
             armR=(lerp(70, 20, u), 0, 0))
        if f >= 3186:
            walkp(pip, f, 3186, 3200, (2.45, by + 0.05), (2.5, by + 1.2), run=True, z=6); walkp(nova, f, 3186, 3200, (2.55, by + 0.8), (2.5, by + 2.0), run=True, z=6)
        setface(pip, f, "grin"); setface(nova, f, "smile")
    setp(ghost, (2.5, 80.6, 6), 180, armR=(40, 0, 0))
    setcam(f, (7.3, 70.0, 7.3), (2.8, 75.4, 6.1), 26, shake=0.012)
    PROJ_EXTRA["front"] = (2.5, 73.5, 6)
    lights(f, key=130, fill=60)

def s_leap(f, a, b):   # last checkpoint: the kids arrive; ahead the huge gap; the ghost runs, leaps into empty air and vanishes
    setcam(f, (5.4, 83.6, 8.2), (0.4, 93.0, 6.9), 24)
    walkp(pip, f, 3201, 3250, (2.5, 81.5), (0.4, 88.0), run=True, z=6); walkp(nova, f, 3205, 3256, (2.5, 80.5), (1.9, 87.6), run=True, z=6)
    if f > 3250: setp(pip, (0.4, 88.0, 6), heading((0.4, 88.0), (0.4, 96)), head=(10, 0, 0), armL=(0, 0, 10), armR=(0, 0, -10))
    if f > 3256: setp(nova, (1.9, 87.6, 6), heading((1.9, 87.6), (0.6, 96)), head=(10, 0, 0), armR=(lerp(0, 120, smooth(tt(f, 3340, 3350))), 0, 0))
    setface(pip, f, "yell" if f < 3256 else ("sho" if f < 3340 else "scared")); setface(nova, f, "yell" if f < 3256 else ("sho" if f < 3340 else "scared"))
    if f < 3270: setp(ghost, (1.0, 89.4, 6), 180 + 40 * math.sin(f * 0.05))
    elif f < 3290: walkp(ghost, f, 3270, 3290, (1.0, 88.6), (0.9, 89.9), run=True, z=6)
    else:
        u = tt(f, 3290, 3350); gp = hop((0.9, 89.9, 6), (0.6, 96.5, 6.6), u, 1.6)
        setp(ghost, gp, 3, hip=(-22, 0, 0), legL=55, legR=-40, armL=(150, 0, 10), armR=(115, 0, -10))
        ghost_opacity(0.55 * (1 - smooth(tt(f, 3326, 3350))))
        if f < 3350: sparks(f, (gp[0], gp[1] - 0.4, gp[2] + 1.0), 0.6, n=18, seed=1, rise=-0.8)
        if f >= 3350: off(ghost)
    lights(f, key=40, fill=20)

# LOW POINT: quiet; seated on the edge, legs over the void, cold dusk, one warm lantern
PIPSIT = (0.95, 89.78, 5.25)
def sitpose(ch, loc, f, head=(-14, 0, 0), rz=0, arms=((12, 0, 10), (12, 0, -10)), ph=0.0):
    sw = 7 * math.sin(f * 0.06 + ph)
    setp(ch, loc, rz, legL=72 + sw, legR=68 - sw, head=head, armL=arms[0], armR=arms[1], htop=loc[2] + 2.05)

def s_lowwide(f, a, b):   # high wide: Pip alone on the edge, small against the gap; Nova behind him (pull back)
    k = tt(f, a, b)
    setcam(f, (2.6, 95.2 + 0.8 * k, 12.2 + 0.6 * k), (1.3, 89.7, 6.4), lerp(33, 30, k))
    sitpose(pip, PIPSIT, f); setface(pip, f, "sad")
    np_ = (2.6, 88.6)
    setp(nova, (np_[0], np_[1], 6), 25, head=(-10, 0, 20), armL=(10, 0, 0), armR=(10, 0, 0)); setface(nova, f, "sad")
    LANT_L.data.energy = 140
    lights(f, key=6, mode="dusk")

def s_lowpip(f, a, b):   # 3/4 lower angle: Pip sits on the edge, legs dangling, and admits it (slow push in)
    k = smooth(tt(f, a, b))
    setcam(f, L3((4.3, 92.9, 7.35), (3.7, 92.3, 7.25), k), (1.05, 89.95, 6.55), lerp(30, 34, k))
    sitpose(pip, PIPSIT, f, head=(-12 if f < 3630 else -4, 0, 0 if f < 3630 else -18)); setface(pip, f, "sad")
    np_ = (2.55, 88.4)
    setp(nova, (np_[0], np_[1], 6), heading(np_, PIPSIT), head=(-10, 0, 0), armL=(10, 0, 0), armR=(10, 0, 0)); setface(nova, f, "sad")
    LANT_L.data.energy = 140
    lights(f, key=8, mode="dusk", fill=6)

NOVASIT = (2.15, 89.78, 5.25)
def s_lowtwo(f, a, b):   # Nova sits down beside him: "I know." ... "Your Pip-jump is still kind of amazing." "...Thanks."
    setcam(f, (1.75, 94.6, 6.55), (1.6, 89.8, 6.75), 30)
    sitpose(pip, PIPSIT, f, head=(-10 if f < 3895 else 0, 0, 0 if f < 3800 else -25)); setface(pip, f, "sad" if f < 3895 else "hap")
    if f < 3768:
        walkp(nova, f, 3761, 3768, (2.6, 88.6), (2.2, 89.3), z=6); setface(nova, f, "sad")
    else:
        u = smooth(tt(f, 3768, 3780))
        setp(nova, (NOVASIT[0], lerp(89.4, NOVASIT[1], u), lerp(6.0, NOVASIT[2], u)), 0 + 20 * (1 - u), legL=lerp(0, 70, u), legR=lerp(0, 70, u),
             head=(0, 0, lerp(0, 25, u)), armL=(10, 0, 10), armR=(10, 0, -10))
        if u >= 1: sitpose(nova, NOVASIT, f, head=(-4, 0, 25), ph=1.7)
        setface(nova, f, "sad" if f < 3800 else "smile")
    LANT_L.data.energy = 140
    lights(f, key=8, mode="dusk", fill=8)

def s_realise(f, a, b):   # CLIMAX: Nova jumps up - the sign! the ghost didn't jump into nothing (low angle)
    setcam(f, (1.6, 93.2, 6.35), (1.55, 89.4, 7.45), 28)
    up = smooth(tt(f, 3945, 3962))
    setp(nova, (NOVASIT[0], lerp(NOVASIT[1], 89.3, up), lerp(NOVASIT[2], 6.0, up)), heading((2.15, 89.3), (1.6, 93.2)) * up,
         legL=lerp(70, 0, up), legR=lerp(70, 0, up), armR=(lerp(10, 160, smooth(tt(f, 3990, 4002))) if f < 4096 else 60 + 40 * math.sin(f * 0.5), 0, 0),
         armL=(10, 0, 0) if f < 4096 else (60 - 40 * math.sin(f * 0.5), 0, 0), head=(5, 0, -20 if f < 4096 else 0))
    setface(nova, f, "sho" if f < 3990 else "hap")
    pu = smooth(tt(f, 4084, 4100))
    if pu <= 0: sitpose(pip, PIPSIT, f, head=(0, 0, -30)); setface(pip, f, "sad")
    else:
        setp(pip, (PIPSIT[0], lerp(PIPSIT[1], 89.25, pu), lerp(PIPSIT[2], 6.0, pu)), lerp(0, heading((0.95, 89.25), (2.15, 89.3)), pu), legL=lerp(70, 0, pu), legR=lerp(70, 0, pu))
        setface(pip, f, "sho" if f < 4150 else "grin")
    LANT_L.data.energy = 80
    lights(f, key=14, fill=10)

def s_slimepov(f, a, b):   # CLIMAX (POV): "Hey, you! The bouncy block!" slime at the very edge; post and finish beacon ahead; sun still up
    setcam(f, (1.3, 86.4, 7.62), (1.1, 100.0, 6.4), 20)
    SL = (1.3, 89.5, 6.5)
    if f >= 4292:
        d = tt(f, 4292, 4300); slime2.location = (SL[0], SL[1], lerp(7.1, SL[2], d * d))
        if f >= 4300: slime_sq(slime2, f - 4300, 0.2, 5.0)
    reach = smooth(tt(f, 4262, 4290)) * (1 - smooth(tt(f, 4296, 4312)))
    drop = hand_drop(f, 4306, 4326)
    handpose(HAND_R, (0.44 - 0.12 * reach, -0.36 - 0.03 * reach - 0.45 * drop, -0.95 - 0.35 * reach), (22 + 38 * reach - 20 * drop, 14, 0),
             show=4250 <= f <= 4326, held=f < 4292)
    pp = (-0.5, 89.4)
    setp(pip, (pp[0], pp[1], 6), heading(pp, (3.2, 89.3)) - 40 + (30 if f > 4390 else 0), hip=(-14, 0, 0), legL=20, legR=-15,
         armL=(40, 0, 10) if f < 4390 else (120, 0, 10), armR=(40, 0, -10) if f < 4390 else (120, 0, -10))
    setface(pip, f, "grin" if f < 4390 else "hap")
    np_ = (3.25, 89.3)
    pointpost = 4300 <= f <= 4384
    setp(nova, (np_[0], np_[1], 6), heading(np_, (1.3, 86.4)) - 25 + (60 if pointpost else 0), armR=(65, 0, 35) if not pointpost else (95, 0, 0), head=(-8, 0, 0))
    setface(nova, f, "yell" if f < 4300 else ("n" if f < 4462 else "flat"))
    PROJ_EXTRA["slime"] = SL; PROJ_EXTRA["post"] = (LAST_POST[0], LAST_POST[1], 7.5); PROJ_EXTRA["beacon"] = (1.5, 107.2, 7.2)
    lights(f, key=12, fill=10)

def s_runpov(f, a, b):   # POV: GO GO GO - run, BOING off the slime, fly over the gap; Pip and Nova bounce first, ahead of us
    SL = (1.3, 89.5, 6.5)
    slime2.location = SL
    for b0 in (4508, 4516, 4528):
        if b0 <= f < b0 + 24: slime_sq(slime2, f - b0, 0.32, 4.0)
    if f < 4528:
        u = tt(f, 4496, 4528); y = lerp(86.4, 89.3, u * u); z = 7.62 + 0.06 * math.sin(f * 1.4) - (0.35 * tt(f, 4522, 4528))
        setcam(f, (1.3, y, z), (1.2, y + 14, 6.4 - 0.3 * u), 20)
    else:
        u = tt(f, 4528, 4590); y = lerp(89.3, 96.8, u); z = 7.3 + 2.4 * math.sin(math.pi * min(1.0, u * 0.62))
        setcam(f, (1.3, y, z), (lerp(1.0, -1.4, smooth(u)), y + 12, z - 0.5 - 1.2 * u), 20, shake=0.02)
    sw = 10 * math.sin(f * 0.9)
    handpose(HAND_R, (0.50, -0.36, -1.0), (48 + sw, 18, -10), show=True)
    handpose(HAND_L, (-0.50, -0.36, -1.0), (48 - sw, -18, 10), show=True)
    # kids: run to the slime, bounce, arc toward the last post (Pip first, Nova grabbing for his hand)
    for ch, b0, start, end, face in ((pip, 4508, (0.2, 88.9), (-1.15, 99.7, 7.0), "yell"), (nova, 4516, (2.3, 88.9), (-0.45, 99.0, 6.9), "yell")):
        if f < b0:
            walkp(ch, f, 4494, b0, start, (SL[0], SL[1] - 0.2), run=True, z=6)
        else:
            u = tt(f, b0, 4590)
            p = hop((SL[0], SL[1], 7.0), end, u, 2.0)
            setp(ch, p, heading((SL[0], SL[1]), end), hip=(-15, 0, 0), armL=(150, 0, 15), armR=(150 if ch is pip else 95, 0, -15), legL=40, legR=-25)
        setface(ch, f, face)
    PROJ_EXTRA["post"] = (LAST_POST[0], LAST_POST[1], 7.5)
    lights(f, key=12, fill=10)

def s_swing(f, a, b):   # wide: Pip swings round the last post and slings Nova to the finish; they slam the beacon as the sun goes out
    setcam(f, (6.6, 93.4, 9.4), L3((-0.6, 101.0, 7.0), (1.2, 105.5, 7.0), smooth(tt(f, 4612, 4668))), 24)
    C = (LAST_POST[0], LAST_POST[1])
    cap = (C[0], C[1], 7.42)
    if f < 4618:   # swing: Pip on r=0.85 around the post, Nova on r=1.9 holding his hand
        u = smooth(tt(f, 4591, 4618)); ang = R(lerp(-60, 75, u))
        pz = 6.9 + 0.3 * math.sin(math.pi * u)
        pp = (C[0] + 0.85 * math.cos(ang), C[1] + 0.85 * math.sin(ang), pz)
        setp(pip, pp, math.degrees(ang) - 90 + 180 - 40, legL=40, legR=10, armL=(10, 80, 0))
        setarm(pip, "R", aim(pip, "R", cap))
        np_ = (C[0] + 1.95 * math.cos(ang - 0.35), C[1] + 1.95 * math.sin(ang - 0.35), 6.6 + 0.2 * math.sin(math.pi * u))
        setp(nova, np_, math.degrees(ang - 0.35) - 90 + 180, armR=(0, 0, 0), legL=30, legR=-30, hip=(10, 0, 0))
        setarm(nova, "L", aim(nova, "L", pp[:2] + (pz + 1.0,)))
        setface(pip, f, "grin"); setface(nova, f, "yell")
    elif f < 4640:   # release: both fly onto the finish platform
        u = tt(f, 4618, 4640)
        a75 = R(75)
        p0 = (C[0] + 0.85 * math.cos(a75), C[1] + 0.85 * math.sin(a75), 6.9); n0 = (C[0] + 1.95 * math.cos(a75 - 0.35), C[1] + 1.95 * math.sin(a75 - 0.35), 6.6)
        setp(pip, hop(p0, (0.6, 103.6, 6.0), u, 0.9), heading(p0, (0.6, 103.6)), armL=(150, 0, 15), armR=(150, 0, -15), legL=35, legR=-20)
        setp(nova, hop(n0, (1.9, 103.3, 6.0), u, 0.7), heading(n0, (1.9, 103.3)), armL=(150, 0, 15), armR=(150, 0, -15), legL=35, legR=-20)
        setface(pip, f, "grin"); setface(nova, f, "hap")
    else:   # run to the beacon and slam it
        walkp(pip, f, 4640, 4668, (0.6, 103.6), (1.05, 106.35), run=True, z=6); walkp(nova, f, 4642, 4668, (1.9, 103.3), (1.95, 106.35), run=True, z=6)
        if f >= 4668:
            slam = smooth(tt(f, 4668, 4673))
            setp(pip, (1.05, 106.35, 6), heading((1.05, 106.35), (1.5, 107.2)), armR=(lerp(40, 95, slam), 0, 0), armL=(lerp(40, 95, slam), 0, 0), hip=(-10 * slam, 0, 0))
            setp(nova, (1.95, 106.35, 6), heading((1.95, 106.35), (1.5, 107.2)), armR=(lerp(40, 95, slam), 0, 0), armL=(lerp(40, 95, slam), 0, 0), hip=(-10 * slam, 0, 0))
        setface(pip, f, "yell" if f < 4672 else "lau"); setface(nova, f, "yell" if f < 4672 else "lau")
        if f >= 4672: burst(f, 4672, (1.5, 107.2, 7.4), n=28, seed=12, speed=2.6, size=1.8)
    lights(f, key=12, fill=10)

def s_bluehands(f, a, b):   # RESOLUTION (POV): the beacon glows blue around YOU's hands; they turn see-through blue like the ghost
    setcam(f, (1.5, 102.9, 7.62), (1.5, 107.0, 7.35), 26)
    sw = 3 * math.sin(f * 0.2)
    handpose(HAND_R, (0.17, -0.33, -0.80), (55 + sw, 10, -5), show=True)
    handpose(HAND_L, (-0.17, -0.33, -0.80), (55 - sw, -10, 5), show=True)
    if f >= 4716:
        sparks(f, cam_pt(0.0, -0.2, 1.0), 0.28, n=16, seed=5, rise=0.2)
        for o in SPARK[:16]: o.scale = tuple(v * 0.35 for v in o.scale)
    pp, np_ = (0.35, 106.0), (2.7, 106.0)
    setp(pip, (pp[0], pp[1], 6), heading(pp, (1.5, 102.9)) + 8, head=(4, 0, 0), armL=(20, 0, 10), armR=(20, 0, -10))
    setp(nova, (np_[0], np_[1], 6), heading(np_, (1.5, 102.9)) - 8, head=(4, 0, 0), armR=(30, 0, 0))
    setface(nova, f, "smile" if f < 4740 else "sho")
    setface(pip, f, "hap" if f < 4740 else "sho")
    lights(f, key=10, fill=8)

def s_ghostkids(f, a, b):   # back at the gate: board "PIP + NOVA + YOU - 3:12"; two tiny ghost kids argue in front of the dark gate pillars
    setcam(f, (0.0, -7.9, 1.5), (0.0, 2.0, 4.2), 16)
    portal(0.05)
    s = math.sin(f * 0.45)
    setp(gpip, (-1.25, -2.1, 0), -38, armR=(150 + 25 * s, 0, -10), armL=(60 + 20 * math.sin(f * 0.3), 0, 30), hip=(8, 0, 0), head=(0, 0, 8 * s), scale=0.72)
    setp(gnova, (1.25, -2.1, 0), 38, armL=(90 + 25 * math.sin(f * 0.6 + 1), 0, 0), armR=(75, 0, -50), hip=(6, 0, 0), head=(0, 0, -8 * math.sin(f * 0.5)), scale=0.72)
    lights(f, key=12, mode="twilight")
    PROJ_EXTRA["board"] = (0, BOARD_Y, BOARD_Z); PROJ_EXTRA["boardtop"] = (0, BOARD_Y, BOARD_Z + BH / 2 + 0.3)

def s_button(f, a, b):   # POV at the finish: YOU's (blue) hand shows a slime block; "Don't. You. Dare." - slime behind Pip - BOING. Black.
    setcam(f, (1.5, 102.9, 7.62), (1.5, 106.6, 7.3), 26)
    raise_ = smooth(tt(f, 4966, 4976)); place = smooth(tt(f, 5012, 5020))
    handpose(HAND_R, (0.30 - 0.18 * place, -0.36 + 0.10 * raise_, -0.85 - 0.25 * place), (22 + 30 * raise_ + 10 * place, 14, -10 * place), show=True, held=f < 5020)
    SB = (0.75, 106.9, 6.5)
    if f >= 5020:
        slime.location = SB
        if f >= 5026: slime_sq(slime, f - 5026, 0.3, 4.0)
    pp, np_ = (0.75, 105.6), (2.35, 105.6)
    if f < 5026:
        back = smooth(tt(f, 5022, 5026))
        setp(pip, (pp[0], lerp(pp[1], 106.3, back), 6), heading(pp, (1.5, 102.9)), head=(-8, 0, 0), **CROSS)
        setface(pip, f, "ang" if f < 5020 else "sho")
    else:
        u = tt(f, 5026, 5040)
        setp(pip, (pp[0] + 0.3 * u, 106.6 - 1.2 * u, 6.6 + 4.5 * u - 2.0 * u * u), heading(pp, (1.5, 102.9)), rx=-40 * u, armL=(170, 0, 20), armR=(170, 0, -20), legL=30, legR=-30)
        setface(pip, f, "scared")
    setp(nova, (np_[0], np_[1], 6), heading(np_, (1.5, 102.9)), head=(-8, 0, 0), **(CROSS if f < 5026 else dict(armL=(60, 0, 20), armR=(60, 0, -20))))
    setface(nova, f, "ang" if f < 5026 else "lau")
    lights(f, key=10, fill=8)

SHOT_FN = {"hook": s_hook, "card": s_card, "gate": s_gate, "sign": s_sign, "pipjump": s_pipjump, "slime": s_slime, "gateghost": s_gateghost,
           "sun": s_sun, "rainbow": s_rainbow, "respawn": s_respawn, "ice": s_ice, "ladder": s_ladder, "points": s_points, "boardcu": s_boardcu,
           "samehand": s_samehand, "twoshot": s_twoshot, "crumble": s_crumble, "leap": s_leap, "lowwide": s_lowwide, "lowpip": s_lowpip,
           "lowtwo": s_lowtwo, "realise": s_realise, "slimepov": s_slimepov, "runpov": s_runpov, "swing": s_swing, "bluehands": s_bluehands,
           "ghostkids": s_ghostkids, "button": s_button}
def apply(f):
    i, a, b = shot_of(f)
    reset(f)
    CAMSTATE["c"] = (0, -10, 2); CAMSTATE["t"] = (0, 0, 2)
    SHOT_FN[SHOTS[i][2]](f, a, b)
    autotalk(f)
