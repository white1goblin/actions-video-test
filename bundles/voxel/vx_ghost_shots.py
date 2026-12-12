# Per-frame direction for "Ghost Run". exec'd inside vx_ghost.py after vx_ghost_world.py.
# apply(f) poses everything for frame f from scratch; overlay(f) returns the HUD/flash spec for the post pass.
# Shot table follows script.md timing (24 fps). Each shot is fully directed around its key beat (the test frame);
# beats between key beats are blocked in but not yet polished (test-frame stage).

SHOTS = [(1, 144), (145, 180), (181, 420), (421, 560), (561, 840), (841, 1560), (1561, 2400), (2401, 2520), (2521, 2760),
         (2761, 3600), (3601, 4080), (4081, 4680), (4681, 4860), (4861, 5040)]
TEST_FRAMES = [96, 300, 500, 690, 1250, 1850, 2470, 2600, 3120, 3800, 4300, 4760, 4920]
def shot_of(f):
    for i, (a, b) in enumerate(SHOTS):
        if a <= f <= b: return i, a, b
    return len(SHOTS) - 1, SHOTS[-1][0], SHOTS[-1][1]

def lerp(a, b, t): return a + (b - a) * t
def smooth(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def tt(f, a, b): return max(0.0, min(1.0, (f - a) / float(max(1, b - a))))
def L3(a, b, t): return tuple(lerp(a[i], b[i], t) for i in range(3))
def heading(a, b): return math.degrees(math.atan2(-(b[0] - a[0]), b[1] - a[1]))

# ---------------- hearts: a shared team bar of 3 (the film's rule: fall = lose one) ----------------
NHEART = 3
LOSS = [1270, 1870]            # carpet fall, ice shortcut fall
GAIN = [4700, 4712]            # finish beacon refills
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
    if i == 1:                      # "TEN MINUTES EARLIER" card
        if f <= 148: ov["white"] = 1.0
        elif f <= 152: ov["white"] = 1.0 - (f - 148) / 4.0
        elif f >= 175: ov["white"] = (f - 174) / 6.0
        return ov
    if i == 0 and f >= 138: ov["white"] = (f - 137) / 7.0
    if i == 2 and f <= 186: ov["white"] = 1.0 - (f - 180) / 6.0
    st, shake = hud_state(f)
    ov["hearts"] = st; ov["shake"] = shake
    if f >= 5028: ov["black"] = min(1.0, (f - 5027) / 6.0)
    return ov

# ---------------- visibility ----------------
def vis(o, show):
    o.hide_render = not show
    for c in o.children_recursive: c.hide_render = not show

# ---------------- characters ----------------
def setp(ch, loc, rz=0, rx=0, ry=0, hip=(0, 0, 0), head=(0, 0, 0), armL=(0, 0, 0), armR=(0, 0, 0), legL=0, legR=0, htop=None, scale=1.0):
    ch["root"].location = loc; ch["root"].rotation_euler = (R(rx), R(ry), R(rz)); ch["root"].scale = (scale, scale, scale)
    ch["hip"].rotation_euler = tuple(R(v) for v in hip); ch["head"].rotation_euler = tuple(R(v) for v in head)
    ch["armL"].rotation_euler = tuple(R(v) for v in armL); ch["armR"].rotation_euler = tuple(R(v) for v in armR)
    ch["legL"].rotation_euler = (R(legL), 0, 0); ch["legR"].rotation_euler = (R(legR), 0, 0)
    ch["on"] = True; ch["loc"] = loc; ch["scale"] = scale
    ch["htop"] = htop if htop is not None else loc[2] + 2.05 * scale

def off(ch):
    ch["root"].location = HIDE; ch["on"] = False

def setface(ch, f, name):
    if name not in ch["faces"]: name = "n"
    for k, o in ch["faces"].items(): o.hide_render = (k != name)
    blink = name in ("n", "ang", "sho", "yell", "smile", "smug", "sad", "grin", "flat") and ((f + ch["seed"]) % 83) < 3
    for o in ch["lids"]: o.hide_render = not blink

def talk(ch, f, a, b, open_, closed):
    if a <= f <= b: setface(ch, f, open_ if ((f - a) // 4) % 2 == 0 else closed); return True
    return False

def walkp(ch, f, f0, f1, a, b, rz=None, run=False, z=0.0, cyc=16, amp=32, extra=None):
    t = tt(f, f0, f1); rz = heading(a, b) if rz is None else rz
    moving = f0 <= f <= f1
    s = math.sin(2 * math.pi * (f - f0) / cyc) if moving else 0.0
    lean = 14 if (run and moving) else 0
    kw = dict(hip=(lean, 0, 0), legL=amp * s, legR=-amp * s, armL=(-amp * (1.3 if run else 0.8) * s, 0, 0), armR=(amp * (1.3 if run else 0.8) * s, 0, 0))
    if extra: kw.update(extra)
    setp(ch, (lerp(a[0], b[0], t), lerp(a[1], b[1], t), z + (0.05 * abs(s) if moving else 0)), rz, **kw)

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
    """world point at camera-space (x right, y up, d forward)"""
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
PHASE_KEYS = [(0, "golden"), (840, "golden"), (2400, "sunset"), (3400, "late"), (4400, "lastsun"), (4700, "twilight")]
def phase_at(f):
    for (fa, pa), (fb, pb) in zip(PHASE_KEYS, PHASE_KEYS[1:]):
        if fa <= f <= fb:
            u = tt(f, fa, fb); A, B = PHASES[pa], PHASES[pb]
            return tuple(L3(A[i], B[i], u) if isinstance(A[i], tuple) else lerp(A[i], B[i], u) for i in range(7))
    return PHASES[PHASE_KEYS[-1][1]]

SUN_HALF = math.degrees(math.atan(SUN_HS / SUN_D))
def sun_elev(f):
    if f <= 840: return lerp(6.5, SUN_HALF, f / 840.0)            # high, then bottom edge touches the reset line at 0:35
    return lerp(SUN_HALF, -SUN_HALF - 0.2, tt(f, 840, 4660))       # fully gone as they hit the finish beacon (3:14)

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

# ---------------- effects ----------------
def crumble_tv(y): return 2856 + 30 * (y - 65)       # frame each bridge block starts to vanish (front sweeps toward the kids)
def crumble(f):
    used = 0
    for (o, y) in CRUMBLE:
        k = f - crumble_tv(y)
        o.location = (2.5, y, 5.5); o.scale = (1, 1, 1); o.rotation_euler = (0, 0, 0); setmat(o, M["crack"])
        if k < -24: continue
        if k < 0:                      # warning: shiver
            o.location = (2.5 + 0.03 * math.sin(f * 2.1 + y), y, 5.5 + 0.02 * math.sin(f * 2.9 + y))
        elif k < 16:                   # flash + shrink
            s = 1.0 - 0.7 * (k / 16.0)
            o.scale = (s, s, s); o.location = (2.5, y, 5.5 + 0.5 * (1 - s))
            if (k // 2) % 2 == 0: setmat(o, M["flash"])
        else:
            o.location = HIDE
        if 0 <= k < 40:
            rr = random.Random(y * 13)
            for j in range(6):
                if used >= len(VDUST): break
                d = (k - rr.uniform(0, 6)) / 24.0
                if d < 0: continue
                vx, vy, vz = rr.uniform(-1.2, 1.2), rr.uniform(-1.2, 1.2), rr.uniform(-0.2, 1.4)
                VDUST[used].location = (2.5 + vx * d * 1.5, y + vy * d * 1.5, 5.6 + vz * d - 2.0 * d * d)
                sc_ = max(0.2, 1.0 - d); VDUST[used].scale = (sc_, sc_, sc_)
                used += 1

def sparks(f, center, spread=0.5, n=14, seed=3, rise=0.6):
    rr = random.Random(seed)
    for k, o in enumerate(SPARK[:n]):
        ph = (f * 0.05 + rr.random()) % 1.0
        o.location = (center[0] + rr.uniform(-spread, spread), center[1] + rr.uniform(-spread, spread), center[2] + rr.uniform(-spread, spread) + ph * rise)
        s = 1.0 - ph; o.scale = (s, s, s)

def ghost_opacity(v):
    M["ghost"].node_tree.nodes["MIX"].inputs["Fac"].default_value = v

# ---------------- props reset ----------------
def reset(f):
    for ch in CHARS: off(ch)
    for o in (slime, slime2): o.location = HIDE; o.scale = (1, 1, 1); o.rotation_euler = (0, 0, 0)
    for o in VDUST + SPARK: o.location = HIDE; o.scale = (1, 1, 1)
    handpose(HAND_R, REST_R[0], REST_R[1], show=False); handpose(HAND_L, REST_L[0], REST_L[1], show=False)
    hand_mat(M["hand"])
    vis(card, False)
    board_state("A" if f < 2400 else ("B" if f < 4690 else "C"))
    M["portal"].node_tree.nodes["MIX"].inputs["Fac"].default_value = 0.35 if 330 <= f or f <= 144 else 0.12
    ghost_opacity(0.55)
    LANT_L.data.energy = 0
    setmat(BCF["beam"], M["beamB"] if f >= 4720 else M["beamG"])
    BCF["light"].data.color = (0.35, 0.65, 1.0) if f >= 4720 else (1.0, 0.75, 0.3)
    BCF["light"].data.energy = 260 if f >= 4720 else 120
    crumble(f)
    PROJ_EXTRA.clear()

# =============================== SHOTS ===============================
def s01(f, a, b):   # HOOK (flash-forward): POV mid-jump over the final gap, 1 heart, ghost leaps into empty air and vanishes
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
    lights(f, key=0, fx=4420)

def s02(f, a, b):   # card
    setcam(f, (0, -12, 2), (0, 0, 2), 50)
    vis(card, True); s_ = 0.9 + 0.1 * smooth(tt(f, 150, 160)); cardtxt.scale = (s_, s_, s_)
    lights(f, mode="golden")

def s03(f, a, b):   # gate wide: record board "FASTEST RUN: ??? - 3:12"; Pip claims it, Nova unimpressed
    c, t = mv((-2.3, -14.2, 2.8), (0.3, 2.0, 6.0), (-2.0, -12.9, 2.7), (0.3, 2.0, 5.9), f, a, b)
    setcam(f, c, t, 20)
    pp, npos = (-1.3, -1.3), (1.4, -1.8)
    pt = 160 + 8 * math.sin(f * 0.3)
    setp(pip, (pp[0], pp[1], 0), heading(pp, (c[0], c[1])) + 20, armR=(pt, 0, -10) if f >= 230 else (0, 0, 0), armL=(0, 0, 20), hip=(-5, 0, 0))
    if not talk(pip, f, 240, 320, "grin", "smug"): setface(pip, f, "smug")
    setp(nova, (npos[0], npos[1], 0), heading(npos, (c[0], c[1])) + 35, head=(0, 0, 15), **CROSS)
    if not talk(nova, f, 330, 380, "flat", "n"): setface(nova, f, "flat")
    PROJ_EXTRA["board"] = (0, BOARD_Y, BOARD_Z); PROJ_EXTRA["boardtop"] = (0, BOARD_Y, BOARD_Z + BH / 2 + 0.3)
    lights(f, key=30)

def s04(f, a, b):   # the Pip-jump: swing around the fence post out over the void; Nova watches
    u = smooth(tt(f, 470, 530)); st = (5.4, -3.4)
    if f < 470:
        setp(pip, (st[0], st[1], 0), heading(st, PJ_POST) + 20, armR=(30, 0, 0), armL=(-30, 0, 0), hip=(10, 0, 0)); setface(pip, f, "smug")
    elif f <= 530:
        ang = R(lerp(-135, 100, u)); r = 1.0
        x, y = PJ_POST[0] + r * math.cos(ang), PJ_POST[1] + r * math.sin(ang)
        z = 0.95 * math.sin(math.pi * u)
        setp(pip, (x, y, z), math.degrees(math.atan2(-math.cos(ang), math.sin(ang))), ry=-10 * math.sin(math.pi * u), hip=(-8, 0, 0), armR=(-80, 0, 0), armL=(150, 0, 25),
             legL=60 * math.sin(math.pi * u), legR=15)
        setface(pip, f, "grin")
    else:
        u2 = smooth(tt(f, 530, 545)); p0 = (PJ_POST[0] + math.cos(R(100)), PJ_POST[1] + math.sin(R(100)))
        setp(pip, (lerp(p0[0], PJ_LAND[0], u2), lerp(p0[1], PJ_LAND[1], u2), 0.5 * math.sin(math.pi * u2)), -140, armR=(165, 0, -20), armL=(165, 0, 20))
        setface(pip, f, "grin")
    np_ = (4.0, -3.7)
    setp(nova, (np_[0], np_[1], 0), heading(np_, (7.6, -2.5)) - 15, head=(0, 0, 10), **CROSS)
    setface(nova, f, "flat" if f < 540 else "sho")
    setcam(f, (12.0, -5.0, 2.7), (6.2, -2.3, 1.45), 26)
    PROJ_EXTRA["post"] = (PJ_POST[0], PJ_POST[1], 1.5)
    lights(f, key=30)

def s05(f, a, b):   # POV: YOU slip a slime block behind Pip -> BOING, upside down into the bush; Nova cracks up
    setcam(f, (1.4, -4.6, 1.62), (-2.1, -1.1, 2.3), 24)
    SL = (-1.6, -0.6, 0.5)
    if f >= 600:
        slime.location = SL
        if 640 <= f < 700:
            k = f - 640; sq = 1 - 0.25 * math.exp(-k / 6.0) * math.cos(k * 0.9); slime.scale = (2 - sq, 2 - sq, sq)
    reach = smooth(tt(f, 570, 596)) * (1 - smooth(tt(f, 604, 625)))
    handpose(HAND_R, (0.44 - 0.12 * reach, -0.36 + 0.02 * reach, -0.95 - 0.3 * reach), (22 + 28 * reach, 14, 0), show=565 <= f <= 760, held=f < 600)
    if f < 636:
        setp(pip, (-1.5, 0.5, 0), 160, armR=(160, 0, -15), armL=(160, 0, 15)); setface(pip, f, "grin")
    elif f < 644:
        setp(pip, (-1.55, lerp(0.5, -0.5, tt(f, 636, 644)), 0.3 * tt(f, 636, 644)), 160, armL=(40, 0, 0), armR=(40, 0, 0)); setface(pip, f, "n")
    elif f < 716:
        u = tt(f, 644, 716)
        x, y = lerp(-1.6, -4.3, u), lerp(-0.6, -3.3, u)
        z = lerp(1.0, 2.05, u) + 2.3 * math.sin(math.pi * u)
        rx = 200 * smooth(u)
        fl = 30 * math.sin(f * 0.9)
        setp(pip, (x, y, z), 64, rx=rx, armL=(150 + fl, 0, -35), armR=(150 - fl, 0, 35), legL=35 * math.sin(f * 0.7), legR=-25,
             htop=z + 2.0 * math.cos(R(rx)))
        setface(pip, f, "sho")
    else:   # stuck head-first in the bush, legs kicking
        setp(pip, (BUSH[0], BUSH[1], 2.55), 64, rx=180, legL=20 * math.sin(f * 0.8), legR=-20 * math.sin(f * 0.8), armL=(10, 0, -30), armR=(10, 0, 30), htop=0.6)
        setface(pip, f, "ang")
    lau = f >= 660
    np_ = (-0.7, 1.3)
    setp(nova, (np_[0], np_[1], 0), heading(np_, (1.4, -4.6)) + (0 if lau else 40), hip=((-8 + 6 * math.sin(f * 0.8)) if lau else 0, 0, 0),
         armR=(60, 0, -20) if lau else (0, 0, 0), armL=(60, 0, 20) if lau else (0, 0, 0))
    if lau: setface(nova, f, "lau")
    else: setface(nova, f, "flat")
    lights(f, key=26)

def s06(f, a, b):   # rainbow single-block jumps; rule of three; the third block is a carpet
    jumps = [((0.0, 8.5, 0), (1.0, 11.5, 0), 1150, 1176), ((1.0, 11.5, 0), (CARPET[0], CARPET[1], 0), 1206, 1232)]
    pos = (0.0, 8.5, 0); rz = 0; face = "smug"; kw = {}
    if f < 1150: pos = (0.0, 8.5, 0)
    for (p0, p1, j0, j1) in jumps:
        if f >= j0:
            u = tt(f, j0, j1); pos = (lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u), lerp(p0[2], p1[2], u) + 1.1 * math.sin(math.pi * u))
            rz = heading(p0, p1); kw = dict(armL=(120, 0, 0), armR=(120, 0, 0), legL=40, legR=-20) if u < 1 else {}
            face = "grin"
    if f >= 1240:   # falls straight through the carpet
        d = (f - 1240) / 24.0; z = -4.9 * 1.3 * d * d
        pos = (CARPET[0], CARPET[1], z); rz = -125
        kw = dict(armL=(172, 0, -18), armR=(172, 0, 18), legL=25, legR=-25)
        face = "sho"
    if f < 1270 or f > 1330:
        if f > 1330: pos = (0.6, 33.0, 2); rz = 180; kw = {}; face = "ang"
        setp(pip, pos, rz, **kw); setface(pip, f, face)
    np_ = (0.0, 8.5)
    setp(nova, (np_[0], np_[1], 0), heading(np_, (CARPET[0], CARPET[1])) - 30, **CROSS)
    if not talk(nova, f, 1290, 1330, "flat", "n"): setface(nova, f, "flat" if f < 1245 else "sho")
    gp = (0.0, 20.5)
    tap = 12 * math.sin(f * 0.6)
    setp(ghost, (gp[0], gp[1], 1), 190, armL=(85, 0, -45), armR=(70 + tap, 0, 35))
    setcam(f, (5.6, 11.0, 0.8), (1.2, 15.4, 0.55), 26)
    PROJ_EXTRA["carpet"] = CARPET
    lights(f, key=22)

def s07(f, a, b):   # ice + ladders: Pip's "shortcut" slides him straight off the end; Nova on the safe route, ghost on the ladder
    if f < 1800:
        setp(pip, (0, 40.0, 2), 0, armR=(90, 0, 0)); setface(pip, f, "smug")
    elif f <= 1872:
        u = tt(f, 1800, 1850)
        y = lerp(40.6, 46.9, u * u); z = 2.0
        if f > 1844: d = (f - 1844) / 24.0; z = 2.0 - 4.9 * d * d
        w = math.sin(f * 1.1)
        setp(pip, (0, y, z), -12, rx=lerp(-8, 30, smooth(tt(f, 1836, 1856))), armL=(150 + 35 * w, 0, -40), armR=(110 - 35 * w, 0, 40), legL=25, legR=-15)
        setface(pip, f, "scared" if f > 1830 else "grin")
    else:
        setp(pip, (0.6, 61.5, 6), 200); setface(pip, f, "ang")
    np_ = (-6.0, 43.6)
    setp(nova, (np_[0], np_[1], 2), heading(np_, (0, 46.5)) + 10, armR=(95, 0, 0) if 1810 <= f <= 1900 else (0, 0, 0), armL=(0, 0, 15))
    if not talk(nova, f, 1760, 1800, "flat", "n"): setface(nova, f, "sho" if f > 1830 else "flat")
    setp(ghost, (-6.0, 45.6, 2), 175, armL=(85, 0, -45), armR=(70 + 12 * math.sin(f * 0.6), 0, 35))
    setcam(f, (1.9, 51.2, 3.4), (-1.7, 44.6, 2.5), 24)
    lights(f, key=24)

def s08(f, a, b):   # CU record board, readable: DATE: TOMORROW
    setcam(f, (-5.4, 48.0, 9.4), (0.0, BOARD_Y, BOARD_Z), lerp(80, 88, tt(f, a, b)))
    PROJ_EXTRA["board"] = (0, BOARD_Y, BOARD_Z); PROJ_EXTRA["bL"] = (-BW / 2, BOARD_Y, BOARD_Z); PROJ_EXTRA["bR"] = (BW / 2, BOARD_Y, BOARD_Z)
    lights(f, key=0)

def s09(f, a, b):   # POV: YOU raise a hand; the ghost raises the same one; Nova clocks it
    setcam(f, (-2.1, 52.75, 7.62), (-2.0, 55.3, 7.4), 24)
    up = smooth(tt(f, 2560, 2580)) * (1 - smooth(tt(f, 2680, 2700)))
    gup = smooth(tt(f, 2566, 2586)) * (1 - smooth(tt(f, 2686, 2706)))   # 6 frames behind: a replay
    handpose(HAND_R, (lerp(0.36, 0.30, up), lerp(-0.42, -0.22, up), lerp(-0.72, -0.9, up)), (lerp(22, 90, up), lerp(14, 0, up), lerp(0, -6, up)), show=True)
    setp(ghost, (-2.0, 55.2, 6), 180, armL=(lerp(0, 168, gup), 0, -6), head=(0, 0, 0))
    np_ = (-3.2, 55.4)
    setp(nova, (np_[0], np_[1], 6), heading(np_, (-2.1, 52.75)) - 25, head=(0, 0, 15), armR=(40, 0, 0))
    if not talk(nova, f, 2640, 2700, "sho", "n"): setface(nova, f, "sho")
    sparks(f, (-2.0, 55.2, 7.0), 0.8, n=10, seed=9)
    lights(f, key=14, fill=20)

def s10(f, a, b):   # crumbling bridge chase; Nova slips, Pip grabs her (first real teamwork)
    by = 76.0
    if f < 3060:
        walkp(pip, f, 2900, 3060, (2.5, 71.0), (2.5, by), run=True, z=6); walkp(nova, f, 2908, 3060, (2.5, 70.0), (2.5, by + 0.8), run=True, z=6)
        setface(pip, f, "yell"); setface(nova, f, "yell")
    else:
        dip = smooth(tt(f, 3060, 3080))
        w = 0.05 * math.sin(f * 0.9)
        setp(pip, (2.45, by + 0.05, 6 - 0.62), -90, hip=(-48, 0, 0), legL=-90, legR=-90, armR=(48, 0, 0), armL=(80, 0, -25), head=(35, 0, 0), htop=6 + 1.45)
        if not talk(pip, f, 3100, 3150, "yell", "ang"): setface(pip, f, "yell")
        nz = lerp(6.0, 3.7, dip)
        setp(nova, (3.22, by, nz + w), -90, armR=(180, 0, 0), armL=(70 + 30 * math.sin(f * 0.7), 0, -45), legL=20 * math.sin(f * 0.6), legR=-15)
        setface(nova, f, "scared")
    setp(ghost, (2.5, 80.6, 6), 180, armR=(40, 0, 0))
    setcam(f, (7.3, 70.0, 7.3), (2.8, 75.4, 6.1), 26, shake=0.012)
    PROJ_EXTRA["front"] = (2.5, 73.5, 6)
    lights(f, key=130, fill=60)

def s11(f, a, b):   # LOW POINT: quiet, high angle, cold dusk, one warm lantern; Pip on the edge of the gap
    setcam(f, (2.0, 96.0 - 0.6 * tt(f, a, b), 12.6), (1.4, 89.5, 6.9), lerp(34, 37, tt(f, a, b)))
    setp(pip, (0.9, 90.05, 6 - 0.75), 0, legL=18, legR=24, head=(-14, 0, 0), armL=(15, 0, 10), armR=(15, 0, -10), htop=6 + 1.3)
    if not talk(pip, f, 3700, 3790, "sad", "n"): setface(pip, f, "sad")
    np_ = (2.4, 89.1)
    setp(nova, (np_[0], np_[1], 6), 25, head=(-10, 0, 20), armL=(10, 0, 0), armR=(10, 0, 0))
    if not talk(nova, f, 3830, 3860, "sad", "n"): setface(nova, f, "sad")
    LANT_L.data.energy = 140
    lights(f, key=6, mode="dusk")

def s12(f, a, b):   # CLIMAX (POV): slime at the very edge of the gap; post and finish beacon ahead; last sliver of sun
    setcam(f, (1.3, 86.4, 7.62), (1.1, 100.0, 6.4), 20)
    SL = (1.3, 89.5, 6.5)
    if f >= 4272:
        d = tt(f, 4272, 4280); slime2.location = (SL[0], SL[1], lerp(7.1, SL[2], d * d))
        if f >= 4280:
            k = f - 4280; sq = 1 - 0.2 * math.exp(-k / 5.0) * math.cos(k * 1.0); slime2.scale = (2 - sq, 2 - sq, sq)
    reach = smooth(tt(f, 4240, 4268)) * (1 - smooth(tt(f, 4278, 4300)))
    handpose(HAND_R, (0.44 - 0.12 * reach, -0.36 - 0.03 * reach, -0.95 - 0.35 * reach), (22 + 38 * reach, 14, 0), show=4230 <= f <= 4330, held=f < 4272)
    pp = (-0.5, 89.4)
    setp(pip, (pp[0], pp[1], 6), heading(pp, (3.2, 89.3)) - 40, hip=(-14, 0, 0), legL=20, legR=-15, armL=(40, 0, 10), armR=(40, 0, -10))
    if not talk(pip, f, 4330, 4380, "sho", "grin"): setface(pip, f, "grin")
    np_ = (3.25, 89.3)
    setp(nova, (np_[0], np_[1], 6), heading(np_, (1.3, 86.4)) - 25, armR=(65, 0, 35), head=(-8, 0, 0))
    if not talk(nova, f, 4180, 4260, "yell", "n"): setface(nova, f, "yell" if (f // 5) % 2 else "sho")
    PROJ_EXTRA["slime"] = SL; PROJ_EXTRA["post"] = (LAST_POST[0], LAST_POST[1], 7.5); PROJ_EXTRA["beacon"] = (1.5, 107.2, 7.2)
    lights(f, key=12, fill=10)

def s13(f, a, b):   # RESOLUTION (POV): the beacon glows blue around YOU's hands; they turn see-through blue like the ghost
    setcam(f, (1.5, 102.9, 7.62), (1.5, 107.0, 7.35), 26)
    hand_mat(M["ghost"] if f >= 4730 else M["hand"])
    sw = 3 * math.sin(f * 0.2)
    handpose(HAND_R, (0.17, -0.33, -0.80), (55 + sw, 10, -5), show=True)
    handpose(HAND_L, (-0.17, -0.33, -0.80), (55 - sw, -10, 5), show=True)
    if f >= 4720:
        c, fw, rt, up = cam_basis()
        sparks(f, cam_pt(0.0, -0.2, 1.0), 0.28, n=16, seed=5, rise=0.2)
        for o in SPARK[:16]: o.scale = tuple(v * 0.35 for v in o.scale)
    pp, np_ = (0.35, 106.0), (2.7, 106.0)
    setp(pip, (pp[0], pp[1], 6), heading(pp, (1.5, 102.9)) + 8, head=(4, 0, 0), armL=(20, 0, 10), armR=(20, 0, -10))
    setp(nova, (np_[0], np_[1], 6), heading(np_, (1.5, 102.9)) - 8, head=(4, 0, 0), armR=(30, 0, 0))
    if not talk(nova, f, 4770, 4820, "smile", "n"): setface(nova, f, "smile")
    setface(pip, f, "sho")
    lights(f, key=10, fill=8)

def s14(f, a, b):   # back at the gate: board "PIP + NOVA + YOU - 3:12"; two tiny ghost kids argue silently
    setcam(f, (0.0, -10.4, 1.3), (0.0, 2.0, 4.35), 18)
    s = math.sin(f * 0.45)
    setp(gpip, (-0.8, -5.2, 0), -55, armR=(150 + 25 * s, 0, -10), armL=(60, 0, 30), hip=(8, 0, 0), scale=0.72)
    setp(gnova, (0.8, -5.2, 0), 55, armL=(90 + 20 * math.sin(f * 0.6 + 1), 0, 0), armR=(75, 0, -50), hip=(6, 0, 0), scale=0.72)
    lights(f, key=12, mode="twilight")
    PROJ_EXTRA["board"] = (0, BOARD_Y, BOARD_Z); PROJ_EXTRA["boardtop"] = (0, BOARD_Y, BOARD_Z + BH / 2 + 0.3)

SHOT_FN = [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14]
def apply(f):
    i, a, b = shot_of(f)
    reset(f)
    CAMSTATE["c"] = (0, -10, 2); CAMSTATE["t"] = (0, 0, 2)
    SHOT_FN[i](f, a, b)
