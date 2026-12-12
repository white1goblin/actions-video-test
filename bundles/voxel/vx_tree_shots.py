# Per-frame direction for all 18 shots of "The Treehouse". exec'd inside vx_tree.py after vx_tree_world.py.
# apply(f) poses everything for frame f from scratch; overlay(f) returns the HUD/flash spec for the post pass.

SHOTS = [(1, 96), (97, 144), (145, 336), (337, 576), (577, 816), (817, 960), (961, 1440), (1441, 1920), (1921, 2160),
         (2161, 2520), (2521, 2760), (2761, 3360), (3361, 3720), (3721, 4080), (4081, 4200), (4201, 4560), (4561, 4800), (4801, 5040)]
def shot_of(f):
    for i, (a, b) in enumerate(SHOTS):
        if a <= f <= b: return i, a, b
    return len(SHOTS) - 1, SHOTS[-1][0], SHOTS[-1][1]

def lerp(a, b, t): return a + (b - a) * t
def smooth(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def tt(f, a, b): return max(0.0, min(1.0, (f - a) / float(max(1, b - a))))
def L3(a, b, t): return tuple(lerp(a[i], b[i], t) for i in range(3))
def heading(a, b): return math.degrees(math.atan2(-(b[0] - a[0]), b[1] - a[1]))

# ---------------- hearts (the film's rule) ----------------
LOSS = [1032, 1152, 1272, 1392, 2280, 2424, 2680, 3000, 3385]
GAIN = [4081, 4140] + [4810 + 3 * i for i in range(7)]
def hearts_at(f):
    if f <= 96: return 1           # hook = flash-forward to 2:20
    return 10 - sum(1 for x in LOSS if x <= f) + sum(1 for x in GAIN if x <= f)

def hud_state(f):
    n = hearts_at(f); st = ["F" if i < n else "E" for i in range(10)]; shake = 0
    for x in LOSS:
        if 0 <= f - x < 12 and f > 96:
            if ((f - x) // 2) % 2 == 0: st[n] = "W"
            if f - x < 8: shake = 1 if (f - x) % 2 == 0 else -1
    for x in GAIN:
        if 0 <= f - x < 6 and n >= 1: st[n - 1] = "W"
    return st, shake

def overlay(f):
    i, a, b = shot_of(f)
    ov = {}
    if i == 1:                      # rewind card: flash in, card, flash out
        if f <= 100: ov["white"] = 1.0
        elif f <= 104: ov["white"] = 1.0 - (f - 100) / 4.0
        elif f >= 139: ov["white"] = (f - 138) / 6.0
        return ov
    if i == 0 and f >= 92: ov["white"] = (f - 91) / 5.0
    if i == 2 and f <= 150: ov["white"] = 1.0 - (f - 144) / 6.0
    st, shake = hud_state(f)
    ov["hearts"] = st; ov["shake"] = shake
    if i == 14: ov["hud_scale"] = 3.0; ov["hud_center"] = True
    if f >= 5011: ov["black"] = min(1.0, (f - 5010) / 6.0)
    return ov

# ---------------- visibility ----------------
def vis(o, show):
    o.hide_render = not show
    for c in o.children_recursive: c.hide_render = not show

# ---------------- characters ----------------
def setp(ch, loc, rz=0, rx=0, ry=0, hip=(0, 0, 0), head=(0, 0, 0), armL=(0, 0, 0), armR=(0, 0, 0), legL=0, legR=0, htop=None):
    ch["root"].location = loc; ch["root"].rotation_euler = (R(rx), R(ry), R(rz))
    ch["hip"].rotation_euler = tuple(R(v) for v in hip); ch["head"].rotation_euler = tuple(R(v) for v in head)
    ch["armL"].rotation_euler = tuple(R(v) for v in armL); ch["armR"].rotation_euler = tuple(R(v) for v in armR)
    ch["legL"].rotation_euler = (R(legL), 0, 0); ch["legR"].rotation_euler = (R(legR), 0, 0)
    ch["on"] = True; ch["loc"] = loc
    ch["htop"] = htop if htop is not None else loc[2] + 2.05

def off(ch):
    ch["root"].location = HIDE; ch["on"] = False

def setface(ch, f, name):
    for k, o in ch["faces"].items(): o.hide_render = (k != name)
    blink = name in ("n", "ang", "sho", "yell", "smile", "smug", "sad", "scared") and ((f + ch["seed"]) % 83) < 3
    for o in ch["lids"]: o.hide_render = not blink

def talk(ch, f, a, b, open_, closed):
    """mouth flap between two expressions while a line is spoken"""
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

def sitp(ch, loc, rz, z_floor, **kw):
    """sitting with legs forward; hip resting at z_floor"""
    kw.setdefault("legL", 90); kw.setdefault("legR", 90)
    setp(ch, (loc[0], loc[1], z_floor - 0.75), rz, htop=z_floor + 1.3, **kw)

def kneelp(ch, loc, rz, **kw):
    kw.setdefault("legL", -90); kw.setdefault("legR", -90)
    setp(ch, (loc[0], loc[1], -0.62), rz, htop=1.43, **kw)

# ---------------- camera ----------------
CAMSTATE = {}
def setcam(f, c, t, lens, shake=0.0):
    if shake:
        c = (c[0] + shake * math.sin(f * 1.7) + shake * 0.5 * math.sin(f * 4.3), c[1] + shake * 0.6 * math.sin(f * 2.3 + 1),
             c[2] + shake * math.sin(f * 3.1 + 2))
    cam.location = c; tgt.location = t; cd.lens = lens; CAMSTATE["lens"] = lens
    CAMSTATE["c"] = c; CAMSTATE["t"] = t

def cd_lens(): return CAMSTATE.get("lens", 28)
def camright():
    c, t = CAMSTATE["c"], CAMSTATE["t"]
    fx, fy = t[0] - c[0], t[1] - c[1]; n = math.hypot(fx, fy) or 1.0
    return (fy / n, -fx / n, 0.0)

def mv(c0, t0, c1, t1, f, a, b):
    u = smooth(tt(f, a, b)) * 0.6 + tt(f, a, b) * 0.4
    return L3(c0, c1, u), L3(t0, t1, u)

# ---------------- light presets ----------------
def lights(mode, key=0.0, near_lantern=None):
    sc.view_settings.exposure = {"day": 0.15, "sunset": 0.35, "mine": 0.9, "low": 0.95, "card": 0.0}[mode]
    if mode in ("day", "card"):
        sky((0.40, 0.66, 1.0), (0.06, 0.26, 0.95), 1.0)
        sun.data.energy = 4.5; sun.data.color = (1.0, 0.96, 0.88); sun.rotation_euler = (R(40), R(12), R(28))
    elif mode == "sunset":
        sky((1.0, 0.40, 0.10), (0.20, 0.16, 0.55), 0.9)
        sun.data.energy = 3.6; sun.data.color = (1.0, 0.55, 0.28); sun.rotation_euler = (R(74), 0, R(-18))
    else:
        sky((0.40, 0.66, 1.0), (0.06, 0.26, 0.95), 0.6)
        sun.data.energy = 3.0; sun.data.color = (1.0, 0.96, 0.88); sun.rotation_euler = (R(40), R(12), R(28))
    for k, lo in enumerate(LANTERNS):
        if mode == "mine": lo.data.energy = 70
        elif mode == "low": lo.data.energy = 110 if (near_lantern is not None and abs(LANTERN_Y[k] - near_lantern) < 1.0) else 10
        else: lo.data.energy = 0
    c = CAMSTATE["c"]
    keyL.location = (c[0], c[1], c[2] + 0.6); keyL.data.energy = key
    keyL.data.color = (0.75, 0.82, 1.0) if mode == "low" else (1.0, 0.85, 0.7)
    if mode in ("mine", "low"):
        fillC.location = (c[0], c[1], min(c[2] + 1.6, 3.6)); fillC.data.energy = 25 if mode == "mine" else 10
    else:
        fillC.location = HIDE; fillC.data.energy = 0

# ---------------- POV hands ----------------
REST_R = ((0.36, -0.30, -0.70), (22, 14, 0)); REST_L = ((-0.36, -0.30, -0.70), (22, -14, 0))
def handpose(hd, loc, rot, show=True, thumb=False, held=False):
    hd["e"].location = loc; hd["e"].rotation_euler = tuple(R(v) for v in rot)
    vis(hd["e"], show)
    hd["thumb"].hide_render = not (show and thumb)
    vis(hd["held"], show and held)

# ---------------- floating hearts ----------------
def floating(f, kids, crack_at=None):
    n = hearts_at(f)
    pop = smooth(tt(f, 2590, 2600)) if f < 2620 else 1.0
    rgt = camright()
    for key, ch in (("boy", boy), ("girl", girl)):
        sprs = FH[key]
        show = ch in kids and ch.get("on")
        for i, o in enumerate(sprs):
            if not show or i >= n or pop <= 0:
                o.location = HIDE; continue
            row, col = divmod(i, 5); cnt = min(5, n - row * 5)
            off_ = (col - (cnt - 1) / 2.0) * 0.23
            lx, ly, _ = ch["loc"]
            bob = 0.04 * math.sin(f * 0.15 + i)
            o.location = (lx + rgt[0] * off_, ly + rgt[1] * off_, ch["htop"] + 0.32 + row * 0.22 + bob)
            o.scale = (pop, pop, pop)
    for j, (key, ch) in enumerate((("boy", boy), ("girl", girl))):
        o = CRACKS[j]
        if crack_at is None or not (0 <= f - crack_at < 60) or not (ch in kids and ch.get("on")):
            o.location = HIDE; continue
        k = f - crack_at; lx, ly, _ = ch["loc"]
        pop = 2.6 * smooth(k / 6.0) * (1.0 + 0.12 * math.exp(-k / 4.0) * math.sin(k * 1.6))
        jit = 0.03 * math.sin(k * 2.7) if 6 <= k < 22 else 0.0
        fall = max(0, k - 34); s_ = pop * max(0.0, 1.0 - fall / 26.0)
        o.location = (lx + rgt[0] * jit, ly + rgt[1] * jit, ch["htop"] + 0.78 - 0.004 * fall * fall)
        o.rotation_euler = (0, 0, 0); o.scale = (s_, s_, s_)

# ---------------- props reset ----------------
def reset(f):
    off(boy); off(girl); hide_centipede()
    for o in TH_HALF: vis(o, f < 1330)
    for o in TH_FALLEN: vis(o, 1330 <= f < 4801)
    for o in TH_FULL: vis(o, f >= 4801)
    for o in FALLING + SPLASH + DUST + [mapL, mapR, FALLPLANK, glowitem]: o.location = HIDE
    glowL.location = HIDE; glowL.data.energy = 0
    for o in (held_planks, flag, kcart, slime, slime2): o.location = HIDE; o.rotation_euler = (0, 0, 0); o.scale = (1, 1, 1)
    for o in GRAVEL: o.hide_render = False
    handpose(HAND_R, REST_R[0], REST_R[1], show=False); handpose(HAND_L, REST_L[0], REST_L[1], show=False)
    vis(card, False)
    bridge_sag(0.0)
    for o in FH["boy"] + FH["girl"] + CRACKS: o.location = HIDE
    if 690 <= f <= 1440: slime.location = SLIME_POS
    water.location = (0, (RIV0 + RIV1) / 2, -0.32 + 0.03 * math.sin(f * 0.1))

def dust(f, f0, center, spread=2.0, fall=3.5, n=16):
    rr = random.Random(f0)
    for k, o in enumerate(DUST[:n]):
        d = (f - f0 - rr.uniform(0, 20))
        if d < 0: o.location = HIDE; continue
        z = 3.9 - (d * 0.08) % fall
        o.location = (center[0] + rr.uniform(-spread, spread), center[1] + rr.uniform(-spread, spread), z)

BOY_Y = GRAV_Y + 0.4   # legs reach under the gravel pile
def boy_pinned(f, face="scared", head=(0, 0, 0), armL=(70, 0, 15), armR=(45, 0, -10)):
    sitp(boy, (XC, BOY_Y), 0, 0.3, hip=(-8, 0, 0), head=head, armL=armL, armR=armR)
    setface(boy, f, face)

HOOK_C = (XC + 1.8, GRAV_Y + 3.6, 1.6); HOOK_T = (XC - 0.5, GRAV_Y - 2.0, 0.8)
def centipede_y(f):  # head position during the chase
    return cart_y(f) - 4.6 + 0.5 * math.sin(f * 0.07)

def CHASE_C(cy): return (XC + 1.9, cy + 2.4, 1.9)
def CHASE_T(cy): return (XC - 1.25, cy - 3.0, 1.45)
def cart_y(f):
    return lerp(-58.5, -2.0, tt(f, 2941, 3360))

def kids_in_cart(f, cy, lean=0.0):
    kcart.location = (XC, cy, 0.05 + 0.02 * math.sin(f * 1.3)); kcart.rotation_euler = (0, R(lean * 0.4), 0)
    sitp(boy, (XC - 0.48, cy - 0.1), 0, 0.62, hip=(0, 0.5 * lean, 0), armL=(30, 0, -15), armR=(110, 0, -25))
    sitp(girl, (XC + 0.48, cy - 0.1), 0, 0.62, hip=(0, 0.5 * lean, 0), armL=(40, 0, 25), armR=(40, 0, -25))

# =============================== SHOTS ===============================
def s01(f, a, b):   # HOOK: boy pinned, 1 heart, headlights roar out of the dark
    boy_pinned(f, "scared", head=(0, 0, -12 + 6 * math.sin(f * 0.3)), armL=(75 + 8 * math.sin(f * 0.9), 0, 15))
    talk(boy, f, 44, 84, "yell", "scared")
    place_centipede(f, lerp(GRAV_Y - 14, GRAV_Y - 7.5, smooth(tt(f, a, b))), roar=1.0)
    dust(f, 1, (XC, GRAV_Y), 1.5)
    setcam(f, HOOK_C, HOOK_T, 28, shake=0.015 + 0.03 * tt(f, a, b))
    lights("mine", key=22)

def s02(f, a, b):   # rewind card
    setcam(f, (0, -12, 2), (0, 0, 2), 50)
    vis(card, True); s_ = 0.9 + 0.1 * smooth(tt(f, 104, 112)); cardtxt.scale = (s_, s_, s_)
    lights("card")

def s03(f, a, b):   # wide crane down over forest, treehouse, sign
    c, t = mv((-7, -19, 15), (2, 5, 5.5), (-5, -14, 4.2), (2.5, 5, 2.8), f, a, b)
    setcam(f, c, t, 22)
    walkp(girl, f, a + 40, b, (-3.5, -1.5), (-0.6, LAD_Y - 1.2), extra={"armL": (160, 0, 0), "armR": (160, 0, 0)})
    held_planks.location = (girl["loc"][0], girl["loc"][1], 2.25); held_planks.rotation_euler = (0, 0, R(heading((-3.5, -1.5), (-0.6, LAD_Y - 1.2))))
    setface(girl, f, "n")
    setp(boy, (STUMP[0], STUMP[1], 0.62), heading(STUMP, (0, LAD_Y)), armR=(90 if f > 260 else 0, 0, 0))
    setface(boy, f, "smug")
    lights("day")

def s04(f, a, b):   # medium two-shot: boy points from stump, girl carries planks up the ladder
    setcam(f, (2.4, -1.6, 2.0), (-1.4, 2.4, 2.3), 26)
    hd = heading(STUMP, (0, LAD_Y))
    pt = 90 + 10 * math.sin(f * 0.4)
    setp(boy, (STUMP[0], STUMP[1], 0.62), hd, hip=(-6, 0, 0), armR=(pt, 0, 0), armL=(0, 0, 25), head=(5, 0, 0))
    if not talk(boy, f, 355, 430, "yell", "smug"): setface(boy, f, "smug")
    if f < 400:
        walkp(girl, f, a, 400, (-1.4, 0.6), (0, LAD_Y - 0.35), extra={"armL": (160, 0, 0), "armR": (160, 0, 0)})
        held_planks.location = (girl["loc"][0], girl["loc"][1], 2.25); held_planks.rotation_euler = (0, 0, R(heading((-1.4, 0.6), (0, LAD_Y))))
    else:
        z = lerp(0, 1.8, tt(f, 400, b)); s = math.sin(f * 0.4)
        turn = 160 * smooth(tt(f, 462, 470)) * (1 - smooth(tt(f, 520, 530)))
        setp(girl, (0, LAD_Y - 0.35, z), 0, armL=(150 + 20 * s, 0, 0), armR=(150 - 20 * s, 0, 0), legL=-25 * s, legR=25 * s, head=(0, 0, turn))
        held_planks.location = (0.35, LAD_Y - 0.45, z + 1.4); held_planks.rotation_euler = (R(70), 0, 0)
    if not talk(girl, f, 472, 500, "smile", "n"): setface(girl, f, "n")
    lights("day")

def s05(f, a, b):   # POV: YOU place a slime block at the ladder foot, thumbs up
    setcam(f, (1.7, -0.4, 1.7), (0, 3.0, 0.7), 24)
    setp(boy, (STUMP[0], STUMP[1], 0.62), heading(STUMP, (0, LAD_Y)), armR=(90, 0, 0)); setface(boy, f, "smug")
    setp(girl, (0, LAD_Y - 0.35, 1.8), 0, armL=(150, 0, 0), armR=(150, 0, 0)); setface(girl, f, "n")
    reach = smooth(tt(f, 620, 680)) * (1 - smooth(tt(f, 695, 720)))
    loc = (0.36 - 0.10 * reach, -0.30 + 0.02 * reach, -0.70 - 0.35 * reach)
    if f < 760:
        handpose(HAND_R, loc, (22 + 25 * reach, 14, 0), show=f >= 600, held=f < 690)
    if f >= 690:
        slime.location = SLIME_POS; sq = 1 - 0.15 * math.exp(-(f - 690) / 6.0) * math.cos((f - 690) * 0.9)
        slime.scale = (2 - sq, 2 - sq, sq)
    if f >= 730:
        up = smooth(tt(f, 730, 745)) * (1 - smooth(tt(f, 790, 805)))
        handpose(HAND_R, (0.30, -0.30 + 0.12 * up, -0.70), (5, 10, 0), show=up > 0.02, thumb=True)
    lights("day")

def s06(f, a, b):   # BOING: boy steps on slime, flies into the river; girl laughs
    slime.location = SLIME_POS
    L0, L1 = 838, 878
    if f < 826:
        walkp(boy, f, a, 826, STUMP, (0, SLIME_POS[1] - 0.9)); setface(boy, f, "smug")
    elif f < L0:
        t = tt(f, 826, 834); z = lerp(0, 0.9, t) + 0.3 * math.sin(math.pi * t)
        setp(boy, (0, lerp(SLIME_POS[1] - 0.9, SLIME_POS[1], t), z), 180 if f < 830 else 0, armL=(30, 0, 0), armR=(30, 0, 0))
        setface(boy, f, "n")
        if f >= 834: sq = 0.6 + 0.4 * tt(f, 834, L0); slime.scale = (1.25, 1.25, sq); slime.location = (SLIME_POS[0], SLIME_POS[1], SLIME_POS[2] - 0.45 * (1 - sq))
    elif f < L1:
        t = tt(f, L0, L1); y = lerp(SLIME_POS[1], -7.0, t); z = lerp(0.9, -0.3, t) + 6.0 * math.sin(math.pi * t)
        fl = math.sin(f * 0.9) * 35
        setp(boy, (0.3 * t, y, z), 180, rx=-25 * math.sin(math.pi * t), armL=(150 + fl, 0, -30), armR=(150 - fl, 0, 30), legL=30 * math.sin(f * 0.8), legR=-30 * math.sin(f * 0.8))
        setface(boy, f, "scared")
        sq = 1 + 0.25 * math.exp(-(f - L0) / 5.0) * math.cos((f - L0) * 1.1); slime.scale = (2 - sq, 2 - sq, sq)
    else:
        setp(boy, (0.3, -7.0, -1.45), 180, armL=(170, 0, -20), armR=(170, 0, 20), htop=0.6); setface(boy, f, "yell" if (f // 4) % 2 else "ang")
        rr = random.Random(5)
        for o in SPLASH:
            vx, vy, vz = rr.uniform(-2, 2), rr.uniform(-2, 2), rr.uniform(3, 6); d = (f - L1) / 24.0
            zz = -0.2 + vz * d - 4.9 * d * d
            o.location = (0.3 + vx * d, -7 + vy * d, zz) if zz > -0.4 else HIDE
    gz = 2.0
    if f <= 900:
        setcam(f, (9, -9.5, 3.2), (0, -1.5, 3.0), 22)
        lau = f >= 845
        setp(girl, (0, LAD_Y - 0.35, gz), 0, armL=(150, 0, 0), armR=(150 if not lau else 60, 0, 0), head=(-15, 0, 165 if lau else 0))
        setface(girl, f, "lau" if lau else "n")
    else:
        setcam(f, (0.7, LAD_Y - 2.7, gz + 1.95), (0, LAD_Y - 0.35, gz + 1.57), 40)
        cover = smooth(tt(f, 925, 932))
        setp(girl, (0, LAD_Y - 0.2, gz), 180, hip=(-8 + 6 * math.sin(f * 0.8), 0, 0), armL=(150, 0, -10), armR=(lerp(20, 165, cover), 0, lerp(0, 35, cover)))
        setface(girl, f, "lau" if cover < 0.5 else "hap")
        off(boy)
    lights("day")

FIGHT = [(1031, 1100, "boy"), (1101, 1220, "girl"), (1221, 1300, "boy"), (1301, 1340, "wide"), (1341, 1400, "girl"), (1401, 1440, "wide")]
def s07(f, a, b):   # the fight: shot / reverse, hearts drop, treehouse collapses, map torn in two
    bp, gp = (-1.3, -0.2), (1.3, -0.2)
    seg = ("two", a, 1030)
    for (x0, x1, who) in FIGHT:
        if x0 <= f <= x1: seg = (who, x0, x1)
    who, x0, x1 = seg
    s = math.sin(f * 0.5)
    bspeak = any(lo - 6 <= f <= lo + 50 for lo in (1032, 1272, 1392)) or (1221 <= f <= 1300)
    gspeak = (1140 <= f <= 1215) or (1345 <= f <= 1390)
    setp(boy, (bp[0], bp[1], 0), -100, hip=(12 if bspeak else 0, 0, 0), armR=(90 + 10 * s if bspeak else 0, 0, 0), armL=(40 if bspeak else 0, 0, -30 if bspeak else 0))
    setp(girl, (gp[0], gp[1], 0), 100, hip=(10 if gspeak else 0, 0, 0), armL=(75, 0, 50) if not gspeak else (60, 0, 20), armR=(75, 0, -50) if not gspeak else (90 + 10 * s, 0, 0))
    if not talk(boy, f, 1026, 1090, "yell", "ang") and not talk(boy, f, 1230, 1300, "yell", "ang") and not talk(boy, f, 1395, 1440, "yell", "ang"):
        setface(boy, f, "ang")
    if not talk(girl, f, 1145, 1210, "yell", "ang") and not talk(girl, f, 1350, 1388, "yell", "ang"):
        setface(girl, f, "ang" if f > 1040 else "n")
    if f >= 1401:  # each grabs half of the map
        pull = smooth(tt(f, 1405, 1425))
        mapL.location = (lerp(-0.18, -0.65, pull), -0.75, 1.05); mapR.location = (lerp(0.18, 0.65, pull), -0.75, 1.05)
        setp(boy, (bp[0], bp[1], 0), -100, armR=(80, 0, -10), armL=(40, 0, -20), hip=(-8 * pull, 0, 0)); setp(girl, (gp[0], gp[1], 0), 100, armL=(80, 0, 10), armR=(40, 0, 20), hip=(-8 * pull, 0, 0))
    if 1305 <= f < 1335:   # treehouse half collapses
        for k, o in enumerate(FALLING):
            d = tt(f, 1305 + k * 2, 1325 + k * 2)
            o.location = (TRX - 2 + k, TRY - 1.5 - k * 0.5, lerp(PLAT_Z + 1, 0.1, d * d)); o.rotation_euler = (R(40 * d), 0, R(30 * k))
    if 1300 < f < 1345: dust(f, 1305, (TRX, TRY - 1, 0), 2.5)
    if who == "two":
        setcam(f, (0, -5.4, 1.9), (0, 0, 1.45), 28)
    elif who == "boy":
        setcam(f, (2.4, -4.2, 2.0), (-0.6, -0.2, 1.3), lerp(30, 34, tt(f, x0, x1)))
    elif who == "girl":
        setcam(f, (-2.4, -4.2, 2.0), (0.6, -0.2, 1.3), lerp(30, 34, tt(f, x0, x1)))
    else:
        setcam(f, (1.5, -9.0, 3.0), (0, 1.5, 3.0), 22, shake=0.05 if f < 1340 else 0)
    lights("day")

def s08(f, a, b):   # ravine: boy's lone attempt (plank drops into the chasm), girl crosses her bridge with no one at the far end
    edge = XB - RW
    if f <= 1600 or 1701 <= f <= 1780:
        wob = math.sin(f * 0.9) * (1 if 1500 <= f <= 1560 else 0)
        lean = 18 * smooth(tt(f, 1500, 1530)) * (1 - smooth(tt(f, 1560, 1580)))
        if f <= 1500:
            setp(boy, (edge - 0.45, 0.0, 0), -100, armL=(90, 0, -10), armR=(90, 0, 10), hip=(8, 0, 0))
            px = lerp(edge + 0.2, edge + 0.9, tt(f, 1441, 1500)); FALLPLANK.location = (px, -0.05, 1.0); FALLPLANK.rotation_euler = (0, 0, R(-10))
        else:
            setp(boy, (edge - 0.45, 0.0, 0), -100, hip=(lean, 0, 0), armL=(150 + 50 * wob, 0, -30), armR=(150 - 50 * wob, 0, 30))
            d = tt(f, 1505, 1600)
            FALLPLANK.location = (edge + 0.9 + 1.2 * d, 0.1, 1.0 - 15.5 * d * d); FALLPLANK.rotation_euler = (R(20 * d), R(-30 - 300 * d), R(-10))
        if f > 1600: FALLPLANK.location = HIDE
        if not talk(boy, f, 1455, 1500, "n", "smug") and not talk(boy, f, 1508, 1545, "scared", "yell"):
            setface(boy, f, "sad" if f > 1700 else ("scared" if f > 1500 else "smug"))
        if f <= 1500:   # medium: boy pushes the plank out over the gap
            setcam(f, (XB + RW + 1.4, -3.4, 1.5), (edge - 0.3, 0.3, 0.1), 24)
        elif f <= 1600:   # high angle down the chasm: the plank tumbles all the way to the water
            setcam(f, (XB + 0.6, 8.0, 3.6), (XB - 1.0, -1.0, -2.6), 18)
        else:   # boy glances back to where the girl was
            setp(boy, (edge - 0.45, 0.0, 0), -100, head=(0, 0, 70 * smooth(tt(f, 1715, 1735)))); setface(boy, f, "sad")
            setcam(f, (edge + 1.5, -2.6, 1.85), (edge - 0.45, 0.0, 1.45), 32)
        lights("day")
        return
    # girl: walks out on her own bridge; the unsupported far end sags under her; she backs off
    if f <= 1700:
        x0, x1, x2 = edge - 0.8, XB + 0.2, XB - 1.0
        if f <= 1640:
            walkp(girl, f, 1601, 1640, (x0, GB_Y), (x1, GB_Y), rz=-90)
            setface(girl, f, "n")
        elif f <= 1676:
            sag = smooth(tt(f, 1640, 1652)); w = math.sin(f * 1.1)
            setp(girl, (x1, GB_Y, -0.16 * sag), -90, hip=(-10, 0, 0), armL=(110 + 40 * w, 0, -40), armR=(110 - 40 * w, 0, 40))
            setface(girl, f, "sho")
        else:
            walkp(girl, f, 1676, 1700, (x1, GB_Y), (x2, GB_Y), rz=-90, extra={"armL": (40, 0, -20), "armR": (40, 0, 20)})
            setface(girl, f, "sad")
        sag = smooth(tt(f, 1640, 1652)) * (1 - 0.6 * smooth(tt(f, 1676, 1700))) + (0.05 * math.sin(f * 1.3) if 1640 <= f <= 1690 else 0)
        bridge_sag(sag)
        setcam(f, (XB + 0.3, GB_Y - 5.0, 6.0), (XB + 0.2, GB_Y, -4.0), lerp(16, 19, tt(f, 1601, 1700)))
    else:
        gx = XB - 1.0
        bridge_sag(0.4)
        setp(girl, (gx, GB_Y, 0), -90, head=(0, 0, 80 * smooth(tt(f, 1790, 1815))))
        if not talk(girl, f, 1830, 1890, "sad", "n"): setface(girl, f, "sad")
        setcam(f, (gx + 1.6, GB_Y - 1.9, 1.85), (gx, GB_Y, 1.42), 34)
    lights("day")

def s09(f, a, b):   # mine mouth wide: both arrive from opposite sides
    y = TY1 + 3.2
    walkp(boy, f, a, a + 80, (XC - 11, y + 1), (XC - 1.4, y)); walkp(girl, f, a + 10, a + 90, (XC + 11, y + 1), (XC + 1.4, y))
    if f > a + 95:
        setp(boy, (XC - 1.4, y, 0), -70); setp(girl, (XC + 1.4, y, 0), 70)
    if not talk(boy, f, 2010, 2050, "n", "smug"): setface(boy, f, "smug" if f > 2000 else "n")
    if not talk(girl, f, 2070, 2100, "n", "ang"): setface(girl, f, "n")
    c, t = mv((XC, TY1 + 17, 2.6), (XC, TY1 + 1.5, 2.2), (XC, TY1 + 12, 2.2), (XC, TY1 + 2.5, 1.7), f, a + 120, b)
    setcam(f, c, t, 26)
    lights("day")

def argue_pos(f):
    return (XC - 0.9, -60.0), (XC + 0.9, -60.0)

def s10(f, a, b):   # inside: they argue, echo, hearts 6 -> 4, distant rumble
    bp, gp = argue_pos(f)
    walkp(boy, f, a, a + 70, (bp[0], bp[1] + 6), bp, extra=None); walkp(girl, f, a, a + 70, (gp[0], gp[1] + 6), gp)
    if f > a + 73:
        gs = 2290 <= f <= 2345; bs = 2395 <= f <= 2465
        setp(boy, (bp[0], bp[1], 0), -70, hip=(12 if bs else 0, 0, 0), armR=(90 if bs else 0, 0, 0))
        setp(girl, (gp[0], gp[1], 0), 70, armR=(150, 0, -10) if gs else (0, 0, 0), head=(0, 0, 10 if gs else 0))
        if not talk(girl, f, 2290, 2345, "sho", "yell"): setface(girl, f, "ang")
        if not talk(boy, f, 2395, 2465, "yell", "ang"): setface(boy, f, "ang" if f < 2470 else "sho")
        if f >= 2470: setface(girl, f, "sho")
    else:
        setface(boy, f, "n"); setface(girl, f, "n")
    shake = 0.04 if f >= 2470 else 0.0
    if f >= 2470: dust(f, 2470, (XC, -60), 2.0)
    setcam(f, (XC + 0.5, -55.4, 1.85), (XC, -60, 1.38), 30, shake=shake)
    lights("mine", key=18)

def s11(f, a, b):   # POV twist: glow item reveals floating hearts; one cracks
    bp, gp = argue_pos(f)
    setcam(f, (XC + 0.25, -55.6, 1.65), (XC, -60.0, 1.35), 24)
    look = f >= 2595
    setp(boy, (bp[0], bp[1], 0), -60, head=(25 if look and f < 2640 else 0, 0, 0), armR=(60, 0, 0) if 2660 <= f <= 2682 else (0, 0, 0))
    setp(girl, (gp[0], gp[1], 0), 60, head=(25 if look and f < 2640 else 0, 0, 0), armR=(140, 0, 10) if 2600 <= f < 2640 else (0, 0, 0))
    if not talk(girl, f, 2600, 2636, "sho", "n") and not talk(girl, f, 2662, 2680, "yell", "ang"):
        setface(girl, f, "sho" if f >= 2680 else "n")
    if not talk(boy, f, 2662, 2680, "yell", "ang") and not talk(boy, f, 2700, 2745, "sho", "sad"):
        setface(boy, f, "sho" if f >= 2595 else "n")
    # throw the glow item
    th = smooth(tt(f, 2535, 2552)) * (1 - smooth(tt(f, 2560, 2580)))
    handpose(HAND_R, (0.36 - 0.05 * th, -0.30 + 0.12 * th - 0.2 * smooth(tt(f, 2725, 2745)), -0.70 - 0.2 * th), (22 + 40 * th, 14, 0), show=2525 <= f < 2745)
    gp_ = None
    if 2552 <= f < 2578:
        d = tt(f, 2552, 2578)
        gp_ = (lerp(XC + 0.4, XC, d), lerp(-56.6, -59.3, d), lerp(1.4, 0.12, d) + 1.2 * math.sin(math.pi * d))
    elif f >= 2578:
        gp_ = (XC, -59.3, 0.12)
    if gp_:
        glowitem.location = gp_; glowL.location = (gp_[0], gp_[1], gp_[2] + 0.3); glowL.data.energy = 40
    floating(f, (boy, girl), crack_at=2680)
    lights("mine", key=10)

def s12(f, a, b):   # centipede bursts out (low angle), both jump in a minecart, chase
    bp, gp = argue_pos(f)
    if f <= 2850:
        place_centipede(f, lerp(-74, -64.5, smooth(tt(f, a, 2820))), roar=1.0 if f > 2790 else 0.0)
        setp(boy, (bp[0], bp[1], 0), -150 if f > 2775 else -60, armL=(150, 0, -20), armR=(150, 0, 20)); setp(girl, (gp[0], gp[1], 0), 150 if f > 2775 else 60, armL=(150, 0, -20), armR=(150, 0, 20))
        setface(boy, f, "scared"); setface(girl, f, "sho")
        dust(f, a, (XC, -64), 2.0)
        setcam(f, (XC + 1.7, -57.6, 0.35), (XC - 0.2, -64.0, 1.9), 20, shake=0.05)
        floating(f, (boy, girl))
        lights("mine", key=14)
        return
    if f <= 2940:
        place_centipede(f, -64.5 + 2 * tt(f, 2851, 2940))
        kcart.location = (XC, -58.5, 0.05)
        jb = tt(f, 2860, 2890); jg = tt(f, 2870, 2900)
        if jb < 1: setp(boy, (lerp(bp[0], XC - 0.42, jb), lerp(bp[1], -58.6, jb), 1.2 * math.sin(math.pi * jb) + lerp(0, -0.28, jb)), 0, armL=(150, 0, 0), armR=(150, 0, 0))
        else: sitp(boy, (XC - 0.42, -58.6), 0, 0.47, armR=(100, 0, -20))
        if jg < 1: setp(girl, (lerp(gp[0], XC + 0.42, jg), lerp(gp[1], -58.6, jg), 1.2 * math.sin(math.pi * jg) + lerp(0, -0.28, jg)), 0, armL=(150, 0, 0), armR=(150, 0, 0))
        else: sitp(girl, (XC + 0.42, -58.6), 0, 0.47)
        setface(boy, f, "scared"); setface(girl, f, "sho")
        setcam(f, (XC + 1.9, -55.0, 2.2), (XC, -59.5, 1.2), 24)
        floating(f, (boy, girl))
        lights("mine", key=14)
        return
    cy = cart_y(f)
    lean = 0.0
    if 3000 <= f <= 3060: lean = -14 * math.sin(math.pi * tt(f, 3000, 3060))
    if 3080 <= f <= 3130: lean = 16 * math.sin(math.pi * tt(f, 3080, 3130))
    kids_in_cart(f, cy, lean)
    place_centipede(f, centipede_y(f), roar=0.5 + 0.5 * math.sin(f * 0.2))
    if not talk(boy, f, 3000, 3060, "yell", "scared"): setface(boy, f, "scared")
    if not talk(girl, f, 3080, 3112, "yell", "ang"): setface(girl, f, "ang")
    if 3101 <= f <= 3200:
        setcam(f, (XC + 2.0, cy + 0.8, 1.3), (XC, cy - 0.6, 1.2), 22, shake=0.02)
    else:
        setcam(f, CHASE_C(cy), CHASE_T(cy), 24, shake=0.025)
    floating(f, (boy, girl))
    lights("mine", key=16)

def s13(f, a, b):   # crash: cart derails, boy pinned (matches hook), 1 heart, music cuts
    if f <= 3400:
        d = tt(f, a, 3385)
        kcart.location = (XC + 0.8 * d, -2.0 + 1.0 * d, 0.05 + 0.6 * math.sin(math.pi * d)); kcart.rotation_euler = (R(-20 * d), R(70 * d), 0)
        for k, o in enumerate(GRAVEL): o.hide_render = f < 3378 + k % 5
        setp(boy, (XC + 0.3 - 0.3 * d, -2 + 2 * d, 1.0 * math.sin(math.pi * d)), 0, rx=-60 * d, armL=(160, 0, 0), armR=(160, 0, 0)); setface(boy, f, "scared")
        setp(girl, (XC + 1.6 * d + 0.4, -2 + 2.6 * d, 0.8 * math.sin(math.pi * d)), 30, rx=40 * d, armL=(160, 0, 0), armR=(160, 0, 0)); setface(girl, f, "sho")
        dust(f, a, (XC, GRAV_Y), 2.5)
        setcam(f, (XC + 1.9, GRAV_Y + 6.5, 2.4), (XC, GRAV_Y, 0.9), 22, shake=0.08 * (1 - tt(f, a, 3400)))
        floating(f, (boy, girl))
        lights("mine", key=12)
        return
    kcart.location = (XC + 1.6, GRAV_Y - 1.4, 0.05); kcart.rotation_euler = (0, R(95), R(20))
    if f <= 3520:
        boy_pinned(f, "scared", head=(0, 0, 10)); setface(boy, f, "sad" if f > 3470 else "scared")
        setcam(f, HOOK_C, HOOK_T, 28)
        floating(f, (boy,))
        lights("low", key=10, near_lantern=-0.35)
        return
    boy_pinned(f, "sad")
    gt = tt(f, 3530, 3700)
    kneelp(girl, (lerp(XC + 2.0, XC - 0.95, gt), lerp(GRAV_Y + 2.5, GRAV_Y + 0.5, gt)), -30, armL=(60, 0, 0), armR=(60, 0, 0)); setface(girl, f, "sad")
    setcam(f, (XC + 1.2, GRAV_Y + 4.4, 2.4), (XC + 0.4, GRAV_Y + 0.4, 1.0), 28)
    floating(f, (boy, girl))
    lights("low", key=8, near_lantern=-0.35)

def s14(f, a, b):   # low point: quiet, high angle slow push-in, girl digs alone
    boy_pinned(f, "sad", head=(0, 0, 8), armL=(20, 0, -10), armR=(40, 0, 10))
    s = math.sin(f * 0.25)
    kneelp(girl, (XC - 0.95, GRAV_Y + 0.5), -30, hip=(25, 0, 0), armL=(60 + 25 * s, 0, 0), armR=(60 - 25 * s, 0, 0))
    if not talk(boy, f, 3790, 3880, "sad", "n"): setface(boy, f, "hap" if f > 3995 else "sad")
    if not talk(girl, f, 3925, 3985, "smile", "n"): setface(girl, f, "smile" if f > 3925 else "sad")
    if f > 3900: kneelp(girl, (XC - 0.95, GRAV_Y + 0.5), -25, hip=(5, 0, 0), armL=(20, 0, 0), armR=(20, 0, 0))
    c, t = mv((XC + 0.7, GRAV_Y + 4.6, 3.4), (XC - 0.3, GRAV_Y + 0.2, 0.85), (XC + 0.6, GRAV_Y + 3.7, 2.95), (XC - 0.3, GRAV_Y + 0.25, 0.95), f, a, b)
    setcam(f, c, t, lerp(28, 33, tt(f, a, b)))
    floating(f, (boy, girl))
    lights("low", key=18, near_lantern=-0.35)

def s15(f, a, b):   # CU HUD: one heart refills, then a second
    boy_pinned(f, "sho" if f > 4085 else "sad", armL=(20, 0, -10), armR=(40, 0, 10))
    kneelp(girl, (XC - 0.95, GRAV_Y + 0.5), -25); setface(girl, f, "hap" if f > 4085 else "smile")
    setcam(f, (XC - 0.3, GRAV_Y + 2.9, 1.6), (XC - 0.3, GRAV_Y + 0.3, 1.15), 30)
    floating(f, (boy, girl))
    lights("low", key=10, near_lantern=-0.35)

def s16(f, a, b):   # climax: centipede returns; girl's plan; girl looks at camera
    boy_pinned(f, "sho", armL=(20, 0, -10), armR=(40, 0, 10))
    hy = lerp(GRAV_Y - 22, GRAV_Y - 9, tt(f, a, b))
    place_centipede(f, hy, roar=0.6 + 0.4 * math.sin(f * 0.25))
    if f <= 4260:
        setcam(f, (XC + 1.2, GRAV_Y - 2.0, 0.4), (XC, hy, 1.4), 22, shake=0.03); off(girl); off(boy)
        lights("mine", key=6); return
    setp(girl, (XC - 0.9, GRAV_Y + 0.6, 0), -30 if f < 4331 else -15, armR=(110, 0, 0) if f >= 4331 else (60, 0, -20))
    if f <= 4330:
        if not talk(girl, f, 4270, 4325, "yell", "n"): setface(girl, f, "n")
        setface(boy, f, "sho")
        setcam(f, (XC - 0.5, GRAV_Y + 3.4, 1.75), (XC - 0.6, GRAV_Y + 0.3, 1.25), 30)
    elif f <= 4390:   # "Hey, you! The bouncy thing!" straight into the lens
        if not talk(girl, f, 4336, 4385, "yell", "sho"): setface(girl, f, "sho")
        setcam(f, (XC - 1.25, GRAV_Y + 2.5, 1.85), (XC - 0.9, GRAV_Y + 0.6, 1.62), 38)
    elif f <= 4450:
        if not talk(boy, f, 4395, 4440, "yell", "ang"): setface(boy, f, "ang")
        setface(girl, f, "n")
        setcam(f, (XC + 0.4, GRAV_Y + 2.2, 1.45), (XC - 0.05, GRAV_Y - 0.3, 1.12), 32)
    else:
        setface(girl, f, "ang"); setface(boy, f, "ang")
        setcam(f, (XC + 1.9, GRAV_Y + 4.8, 2.3), (XC - 0.2, GRAV_Y - 3.0, 1.2), 22, shake=0.04)
    floating(f, (boy, girl))
    lights("mine", key=16)

def s17(f, a, b):   # POV slime drop, kids lever the gravel, centipede BOINGs out into the ravine
    if f <= 4640:
        hy = lerp(GRAV_Y - 9, GRAV_Y - 4.5, tt(f, a, 4640))
        place_centipede(f, hy, roar=1.0)
        boy_pinned(f, "sho"); setp(girl, (XC - 0.9, GRAV_Y + 0.6, 0), -15); setface(girl, f, "sho")
        setcam(f, (XC + 0.3, GRAV_Y + 1.8, 1.65), (XC, GRAV_Y - 4.0, 0.6), 24)
        dr = smooth(tt(f, 4575, 4600))
        handpose(HAND_R, (0.30 - 0.06 * dr, -0.30 + 0.05 * dr, -0.70 - 0.2 * dr), (22 + 30 * dr, 14, 0), show=True, held=f < 4602)
        if f >= 4602:
            d = tt(f, 4602, 4612); slime2.location = (XC, GRAV_Y - 2.6, lerp(1.2, 0.45, d * d))
        floating(f, (boy, girl))
        lights("mine", key=12); return
    if f <= 4700:  # GO GO GO: lever the gravel together
        slime2.location = (XC, GRAV_Y - 2.6, 0.45)
        lev = smooth(tt(f, 4650, 4685))
        for k, o in enumerate(GRAVEL): o.hide_render = lev > 0.5 and (k < 6 or k >= 15)
        sitp(boy, (XC, BOY_Y + 0.1 * lev), 0, 0.3 + 0.45 * lev, legL=90 * (1 - lev), legR=90 * (1 - lev)); setface(boy, f, "yell" if (f // 4) % 2 else "hap")
        setp(girl, (XC - 0.9, GRAV_Y + 0.6, 0), -30, hip=(30 * (1 - lev), 0, 0), armL=(70, 0, 0), armR=(70, 0, 0)); setface(girl, f, "yell" if (f // 4) % 2 else "hap")
        place_centipede(f, GRAV_Y - 4.4 + 0.8 * tt(f, 4641, 4700), roar=1.0)
        setcam(f, (XC + 1.9, GRAV_Y + 3.8, 2.2), (XC, GRAV_Y - 1.2, 1.0), 22, shake=0.04)
        floating(f, (boy, girl))
        lights("mine", key=14); return
    # out of the mine mouth, over the ravine (set B)
    d = tt(f, 4701, 4790)
    pts = []
    for i in range(NSEG):
        di = max(0.0, d - i * 0.06)
        x = lerp(XB - 22, XB + 2, di); z = 2 + 14 * math.sin(math.pi * min(1.0, di * 0.85)) - (18 * max(0, di - 0.7) ** 2) * 10
        pts.append((x, -2.0 + 0.3 * i, z, 30 * math.sin(f * 0.2 + i), -40 + 80 * di, -90 + 25 * math.sin(f * 0.1 + i)))
    place_centipede_path(f, pts)
    setcam(f, (XB - 2, -22, 3.5), (XB - 5, 0, 6.8), 16)   # arc ends in the ravine
    lights("day")

def s18(f, a, b):   # sunset, rebuilt treehouse, LEADER flag, 10 hearts; button: another slime block
    bp, gp = (-0.75, 0.4), (0.75, 0.4)
    give = smooth(tt(f, 4830, 4855))
    setp(boy, (bp[0], bp[1], 0), 215, armR=(lerp(20, 80, give) if f < 4870 else 20, 0, 0))
    setp(girl, (gp[0], gp[1], 0), 145, armL=(lerp(0, 75, give), 0, 0) if f < 4860 else (160, 0, 10))
    if f < 4860:
        flag.location = (lerp(bp[0] + 0.74, 0.0, give), bp[1] - 0.41, 1.1); flag.rotation_euler = (0, 0, R(-90))
    else:
        flag.location = (gp[0] - 0.31, gp[1] + 0.21, 1.95); flag.rotation_euler = (0, 0, R(-90))
    setface(boy, f, "hap"); setface(girl, f, "lau" if 4860 <= f < 4880 else "hap")
    if f <= 4900:
        setcam(f, (1.5, -3.9, 1.0), (1.6, 1.5, 1.0), 17)
        floating(f, (boy, girl))
        lights("sunset", key=6); return
    # CU: both stare into the camera; the hand brings another slime block
    setp(boy, (bp[0] + 0.15, bp[1], 0), 190); setp(girl, (gp[0] - 0.15, gp[1], 0), 170)
    flag.location = (gp[0] - 0.46, gp[1] + 0.21, 1.95); flag.rotation_euler = (0, 0, R(-90))
    if not talk(boy, f, 4950, 4995, "ang", "smug"): setface(boy, f, "smug" if f < 4935 else "ang")
    if not talk(girl, f, 4950, 4995, "ang", "smile"): setface(girl, f, "smile" if f < 4935 else "ang")
    setcam(f, (0.0, -3.2, 1.78), (0.0, 0.4, 1.55), 26)
    up = smooth(tt(f, 4925, 4945))
    handpose(HAND_R, (0.36, -0.42 + 0.12 * up, -0.70), (22, 14, 0), show=f >= 4925, held=True)
    floating(f, (boy, girl))
    lights("sunset", key=8)

SHOT_FN = [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14, s15, s16, s17, s18]
def apply(f):
    i, a, b = shot_of(f)
    reset(f)
    CAMSTATE["c"] = (0, -10, 2); CAMSTATE["t"] = (0, 0, 2)
    SHOT_FN[i](f, a, b)
