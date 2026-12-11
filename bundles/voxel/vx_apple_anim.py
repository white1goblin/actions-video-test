# Animation for "The Last Golden Apple" (2160 frames @ 24 fps). exec'd inside vx_apple.py.
from mathutils import Vector
sc.render.fps = 24; sc.frame_start = 1; sc.frame_end = 2160
rnd = random.Random(5)

def K(ob, path, f, val):
    setattr(ob, path, val); ob.keyframe_insert(data_path=path, frame=f)
def LK(ob, f, x, y, z): K(ob, "location", f, Vector((x, y, z)))
def RK(ob, f, x, y, z): K(ob, "rotation_euler", f, (R(x), R(y), R(z)))
def SK(ob, f, s): K(ob, "scale", f, (s, s, s))
def HK(ob, f, h):
    ob.hide_render = h; ob.keyframe_insert("hide_render", frame=f)

def lerp(a, b, t): return a + (b - a) * t
def smooth(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

# ---------- character helpers ----------
def tree_objs(ch):
    fs = set(ch.get("faces", {}).values())
    return [o for o in [ch["root"]] + list(ch["root"].children_recursive) if o not in fs and o.type == "MESH"]

CUR_FACE = {}
def face(ch, f, name):
    for k, o in ch["faces"].items(): HK(o, f, k != name)
    CUR_FACE[id(ch)] = name

def hide_char(ch, f, h, keep=()):
    for o in tree_objs(ch):
        if o in keep: continue
        HK(o, f, h)
    if "faces" in ch:
        if h:
            for o in ch["faces"].values(): HK(o, f, True)
        else:
            face(ch, f, CUR_FACE.get(id(ch), "n"))

def pose(ch, f, loc=None, rz=None, rx=0, hip=None, head=None, armL=None, armR=None, legL=None, legR=None):
    if loc is not None: LK(ch["root"], f, *loc)
    if rz is not None: RK(ch["root"], f, rx, 0, rz)
    if hip is not None: RK(ch["hip"], f, *hip)
    if head is not None: RK(ch["head"], f, *head)
    if armL is not None: RK(ch["armL"], f, *armL)
    if armR is not None: RK(ch["armR"], f, *armR)
    if legL is not None: RK(ch["legL"], f, legL, 0, 0)
    if legR is not None: RK(ch["legR"], f, legR, 0, 0)

def heading(a, b): return math.degrees(math.atan2(-(b[0] - a[0]), b[1] - a[1]))

def walk(ch, f0, f1, a, b, cyc=16, amp=32, bob=0.05, run=False, rz=None, z=0.0, settle=True):
    rz = heading(a, b) if rz is None else rz
    lean = 14 if run else 0
    for f in range(f0, f1 + 1, 2):
        t = (f - f0) / max(1, f1 - f0); s = math.sin(2 * math.pi * (f - f0) / cyc)
        pose(ch, f, loc=(lerp(a[0], b[0], t), lerp(a[1], b[1], t), z + bob * abs(s)), rz=rz,
             hip=(lean, 0, 0), legL=amp * s, legR=-amp * s,
             armL=(-amp * (1.3 if run else 0.8) * s, 0, 0), armR=(amp * (1.3 if run else 0.8) * s, 0, 0))
    if settle: pose(ch, f1 + 3, loc=(b[0], b[1], z), hip=(0, 0, 0), legL=0, legR=0, armL=(0, 0, 0), armR=(0, 0, 0))

def mob_walk(ch, f0, f1, a, b, cyc=12, amp=28, z=0.0):
    rz = heading(a, b)
    for f in range(f0, f1 + 1, 2):
        t = (f - f0) / max(1, f1 - f0); s = math.sin(2 * math.pi * (f - f0) / cyc)
        LK(ch["root"], f, lerp(a[0], b[0], t), lerp(a[1], b[1], t), z); RK(ch["root"], f, 0, 0, rz)
        for i in range(4):
            if "leg%d" % i in ch: RK(ch["leg%d" % i], f, amp * s * (1 if i in (0, 3) else -1), 0, 0)

EMOS = {}
def emote(ch, icon, f0, f1, z=2.45):
    key = (ch["root"].name, icon)
    if key not in EMOS:
        e = face_plane("emote_%s_%s" % key, 0.46, (0, 0, z), EMO[icon], ch["root"])
        cc = e.constraints.new("TRACK_TO"); cc.target = cam; cc.track_axis = "TRACK_Y"; cc.up_axis = "UP_Z"
        SK(e, 1, 0.0); EMOS[key] = e
    e = EMOS[key]
    SK(e, f0 - 1, 0.0); SK(e, f0 + 3, 1.3); SK(e, f0 + 6, 1.0); SK(e, f1 - 3, 1.0); SK(e, f1, 0.0)

# ---------- camera ----------
def shot(f0, f1, c0, t0, c1=None, t1=None, lens0=28, lens1=None, shake=None):
    c1 = c1 or c0; t1 = t1 or t0; lens1 = lens1 or lens0
    fs = list(range(f0, f1 + 1, 2)) if shake or callable(c0) else [f0, f1]
    if fs[-1] != f1: fs.append(f1)
    for f in fs:
        t = (f - f0) / max(1, f1 - f0)
        if callable(c0): cp, tp = c0(f), t0(f)
        else:
            u = smooth(t) * 0.6 + t * 0.4
            cp = [lerp(c0[i], c1[i], u) for i in range(3)]; tp = [lerp(t0[i], t1[i], u) for i in range(3)]
        if shake and shake[0] <= f <= shake[1]:
            k = shake[2] * (1 - (f - shake[0]) / max(1, shake[1] - shake[0]))
            cp = [cp[i] + rnd.uniform(-k, k) for i in range(3)]
        LK(cam, f, *cp); LK(tgt, f, *tp)
        cd.lens = lerp(lens0, lens1, t); cd.keyframe_insert("lens", frame=f)

# ---------- time of day ----------
DAY = ((0.42, 0.62, 1.0), 1.0, 3.5, (1.0, 0.95, 0.85), (40, 15, 30), 0, 0)
DUSK = ((0.95, 0.45, 0.25), 0.55, 2.2, (1.0, 0.5, 0.25), (75, 0, 120), 15, 0.8)
NIGHT = ((0.010, 0.016, 0.040), 1.0, 0.45, (0.55, 0.65, 1.0), (35, -20, 200), 45, 2.0)
DAWN = ((0.95, 0.58, 0.38), 0.75, 2.8, (1.0, 0.62, 0.38), (80, 0, 0), 0, 0)
torch_bsdf = M["torch"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
win_bsdf = M["window"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
fillN = light("fillN", "POINT", (-3.5, -3.0, 6.5), 0, (0.6, 0.7, 1.0), 1.5)
def tod(f, st):
    col, s, se, sc_, sr, te, we = st
    BG.inputs["Color"].default_value = (*col, 1); BG.inputs["Color"].keyframe_insert("default_value", frame=f)
    BG.inputs["Strength"].default_value = s; BG.inputs["Strength"].keyframe_insert("default_value", frame=f)
    sun.data.energy = se; sun.data.keyframe_insert("energy", frame=f)
    sun.data.color = sc_; sun.data.keyframe_insert("color", frame=f)
    RK(sun, f, *sr)
    for tl in TORCH_LIGHTS: tl.data.energy = te; tl.data.keyframe_insert("energy", frame=f)
    torch_bsdf.default_value = te / 6.0; torch_bsdf.keyframe_insert("default_value", frame=f)
    win_bsdf.default_value = we; win_bsdf.keyframe_insert("default_value", frame=f)
    fillN.data.energy = 60 if st is NIGHT else 0; fillN.data.keyframe_insert("energy", frame=f)
tod(1, DAY); tod(700, DAY); tod(735, DUSK); tod(760, NIGHT); tod(1860, NIGHT); tod(1861, DAWN); tod(2160, DAWN)
for f, e in ((760, 0), (1080, 0), (1081, 60), (1140, 60), (1141, 0), (1860, 0)):
    fillN.data.energy = e; fillN.data.keyframe_insert("energy", frame=f)

# lava flow
lmap = M["lava"].node_tree.nodes["MAP"]
lmap.inputs["Location"].default_value = (0, 0, 0); lmap.inputs["Location"].keyframe_insert("default_value", frame=1)
lmap.inputs["Location"].default_value = (1.5, 0.8, 0); lmap.inputs["Location"].keyframe_insert("default_value", frame=2160)

# ---------- props hidden until needed ----------
HID = -30.0
LK(lcap, 1, 3.3, 0.2, HID)
LK(ghast, 1, -6, -4.5, HID); LK(stringO, 1, -6, -4.5, HID)
for p in splash + smoke + debris: LK(p, 1, 0, 0, HID)
for o in tears + aura: HK(o, 1, True)
for o in [bottle] + list(bottle.children): HK(o, 1, True)
HK(rod, 1, True)
LK(scorch, 1, 0, 0, HID); LK(blast, 1, 0, 0, HID)
blastL.data.energy = 0; blastL.data.keyframe_insert("energy", frame=1)
face(girl, 1, "n"); face(boy, 1, "n")

def burst(objs, f0, origin, vel=(2.0, 4.0), up=(3.0, 6.0), dur=26, g=9.8, floor=0.0, spin=True):
    for o in objs:
        a = rnd.uniform(0, 2 * math.pi); v = rnd.uniform(*vel); vz = rnd.uniform(*up)
        vx, vy = math.cos(a) * v, math.sin(a) * v
        LK(o, f0 - 1, o.location.x, o.location.y, HID)
        for k in range(0, dur + 1, 2):
            t = k / 24.0; z = origin[2] + vz * t - 0.5 * g * t * t
            LK(o, f0 + k, origin[0] + vx * t, origin[1] + vy * t, max(floor, z))
            if spin: RK(o, f0 + k, k * 17, k * 11, k * 7)
        LK(o, f0 + dur + 1, 0, 0, HID)

def puffs(objs, f0, f1, origin, spread=0.4):
    n = len(objs)
    for i, o in enumerate(objs):
        s0 = f0 + int(i * (f1 - f0) / max(1, n) * 0.6)
        x, y = origin[0] + rnd.uniform(-spread, spread), origin[1] + rnd.uniform(-spread, spread)
        LK(o, s0 - 1, x, y, HID)
        LK(o, s0, x, y, origin[2]); SK(o, s0, 0.4)
        LK(o, min(f1, s0 + 40), x + rnd.uniform(-0.3, 0.3), y, origin[2] + 1.8); SK(o, min(f1, s0 + 40), 1.6)
        LK(o, min(f1, s0 + 40) + 1, 0, 0, HID)

# ==================== S1: arrival (1-150) ====================
shot(1, 90, (1.0, -9.0, 5.0), (0, 0.8, 1.2), (0.6, -6.5, 3.0), (0, 0.9, 1.3), 24, 26)
shot(91, 150, (0.0, -3.3, 1.75), (0, 1.0, 1.5), (0.0, -2.9, 1.7), (0, 1.0, 1.5), 30, 32)
for f in range(1, 151, 10):
    LK(apple, f, 0, 1.55, 1.18 + 0.03 * math.sin(f / 8.0)); RK(apple, f, 0, 0, f * 3)
walk(girl, 1, 94, (-7, 0.6), (-0.6, 0.6))
walk(boy, 12, 98, (5.5, 5.0), (0.6, 0.6))
emote(boy, "note", 20, 78)
pose(girl, 100, rz=0, head=(0, 0, 0)); pose(boy, 104, rz=0, head=(0, 0, 0))
pose(girl, 106, armL=(0, 0, 0)); pose(boy, 106, armR=(0, 0, 0))
pose(girl, 113, armL=(92, 0, -18), head=(-8, 0, 0)); pose(boy, 113, armR=(92, 0, 18), head=(-8, 0, 0))
pose(girl, 117, head=(-4, 0, -55)); pose(boy, 117, head=(-4, 0, 55))
face(girl, 118, "sho"); face(boy, 118, "sho"); emote(girl, "exc", 118, 136); emote(boy, "exc", 119, 136)
face(girl, 134, "ang"); face(boy, 135, "ang"); emote(girl, "anger", 138, 175); emote(boy, "anger", 140, 175)
pose(girl, 150, head=(-4, 0, -55), armL=(92, 0, -18)); pose(boy, 150, head=(-4, 0, 55), armR=(92, 0, 18))

# ==================== S2: tug of war, the fall (151-330) ====================
shot(151, 330, (1.4, -4.5, 1.6), (1.4, 0.6, 1.0), (1.7, -4.1, 1.5), (1.6, 0.6, 0.9), 26, 27, shake=(266, 300, 0.05))
for f in range(151, 268, 3):
    o = 0.18 * math.sin(2 * math.pi * (f - 155) / 40.0) if f > 155 else 0
    pose(girl, f, loc=(-0.72 + o, 0.6, 0), rz=-90, hip=(-14 - 8 * max(0, -math.sin(2 * math.pi * (f - 155) / 40.0)), 0, 0),
         head=(-6, 0, 0), armL=(72, 0, -12), armR=(72, 0, 12), legL=18, legR=-12)
    pose(boy, f, loc=(0.72 + o, 0.6, 0), rz=90, hip=(-14 - 8 * max(0, math.sin(2 * math.pi * (f - 155) / 40.0)), 0, 0),
         head=(-6, 0, 0), armL=(72, 0, -12), armR=(72, 0, 12), legL=18, legR=-12)
    LK(apple, f, o, 0.6, 1.24); RK(apple, f, 0, 0, 0)
emote(girl, "anger", 190, 230); emote(boy, "anger", 205, 245)
# the big yank and the slip
pose(girl, 270, loc=(-1.0, 0.6, 0), hip=(-28, 0, 0)); LK(apple, 270, -0.28, 0.6, 1.2)
pose(boy, 270, loc=(0.45, 0.6, 0), hip=(-5, 0, 0))
pose(girl, 280, loc=(-1.55, 0.6, -0.625), hip=(-25, 0, 0), legL=90, legR=90, armL=(55, 0, -10), armR=(55, 0, 10))
LK(apple, 280, -1.05, 0.6, 0.62)
face(girl, 283, "sho"); emote(girl, "exc", 290, 318)
pose(girl, 330, loc=(-1.55, 0.6, -0.625), hip=(-10, 0, 0), legL=90, legR=90, armL=(55, 0, -10), armR=(55, 0, 10), head=(-2, 0, 0))
LK(apple, 330, -1.05, 0.6, 0.62)
face(boy, 272, "sho"); emote(boy, "exc", 276, 300)
for k, f in enumerate(range(272, 292, 3)):
    x = lerp(0.72, 1.85, (f - 272) / 20.0)
    pose(boy, f, loc=(x, 0.6, 0.06 * (k % 2)), rz=90, hip=(-18, 0, 0), legL=25 * (-1) ** k, legR=-25 * (-1) ** k,
         armL=(160 if k % 2 else -10, 0, -20), armR=(-10 if k % 2 else 160, 0, 20))
pose(boy, 292, loc=(1.9, 0.6, 0), rz=90, rx=-20)
pose(boy, 300, loc=(2.5, 0.5, -0.5), rz=90, rx=-65, armL=(170, 0, -30), armR=(170, 0, 30), legL=40, legR=10)
pose(boy, 306, loc=(2.9, 0.4, -1.6), rz=90, rx=-80)
hide_char(boy, 307, True); HK(boy["cap"], 307, True)
for o in boy["cap"].children: HK(o, 307, True)
LK(lcap, 306, 3.3, 0.2, HID); LK(lcap, 307, 3.3, 0.2, -0.47)
burst(splash, 304, (2.95, 0.4, -0.5), vel=(0.6, 2.2), up=(3.0, 5.5), dur=24, floor=-0.55)

# ==================== S3: only the cap is left (331-420) ====================
shot(331, 420, (2.1, -1.8, 0.95), (3.3, 0.2, -0.45), (2.3, -1.4, 0.8), (3.3, 0.2, -0.47), 40, 46)
for f in range(331, 421, 6):
    LK(lcap, f, 3.3 + 0.03 * math.sin(f / 9.0), 0.2, -0.47 - 0.12 * smooth((f - 380) / 40.0) + 0.015 * math.sin(f / 5.0))
    RK(lcap, f, 8 + 3 * math.sin(f / 7.0), -6, 30 + (f - 331) * 0.3)
puffs(smoke, 333, 420, (3.3, 0.2, -0.35), spread=0.15)

# ==================== S4: she cries at the edge (421-570) ====================
shot(421, 570, (3.45, 0.6, 1.25), (1.55, 0.3, 1.0), (3.2, 0.5, 1.15), (1.55, 0.3, 1.05), 35, 40)
LK(lcap, 421, 3.3, 0.2, -0.62); LK(lcap, 570, 3.3, 0.2, HID)
LK(apple, 420, -1.05, 0.6, 0.62); LK(apple, 421, 1.05, -0.25, 0.14); RK(apple, 421, 0, R(0), 25); LK(apple, 700, 1.05, -0.25, 0.14)
face(girl, 421, "cry"); emote(girl, "broken", 445, 525)
for f in range(421, 571, 4):
    sh = 3 * math.sin(f / 2.2)
    pose(girl, f, loc=(1.55, 0.3, -0.625), rz=-90, hip=(22 + sh, 0, 0), head=(26, 0, 0), legL=-88, legR=-88,
         armL=(20, 0, -8), armR=(20, 0, 8))
for i, t in enumerate(tears):
    sx = 2.5 if i % 2 else -2.5
    HK(t, 420, True); HK(t, 421, False); HK(t, 571, True)
    for s0 in range(421 + i * 5, 566, 30):
        LK(t, s0, sx * P, 4.1 * P, 3.5 * P); LK(t, s0 + 14, sx * P, 4.6 * P, -1.5 * P); LK(t, s0 + 15, sx * P, 4.1 * P, 3.5 * P)

# ==================== S5: he is alive (571-700) ====================
shot(571, 700, (3.65, -0.95, 1.6), (1.1, 0.3, 1.25), (3.5, -0.65, 1.55), (1.25, 0.3, 1.3), 30, 31)
hide_char(boy, 571, False, keep=[boy["cap"], rod] + list(boy["cap"].children) + list(bottle.children))
face(boy, 571, "lau")
walk(boy, 571, 596, (0.3, 0.25), (0.92, 0.25))
for k, o in enumerate(aura):
    HK(o, 570, True); HK(o, 571, False); HK(o, 701, True)
    for f in range(571, 701, 4):
        a = k * 0.785 + f * 0.12
        LK(o, f, 0.55 * math.cos(a), 0.55 * math.sin(a), (k % 4) * 6 * P - 4 * P + 0.1 * math.sin(f / 5.0 + k))
for f, v in ((600, 60), (604, 95), (608, 60), (612, 95), (616, 30)):
    pose(boy, f, armL=(v, 0, 0))
emote(boy, "laugh", 600, 640)
for f in range(618, 640, 4): pose(boy, f, hip=(-10 + 6 * ((f // 4) % 2), 0, 0))
for f in range(571, 612, 4):
    pose(girl, f, loc=(1.55, 0.3, -0.625), rz=-90, hip=(20 + 3 * math.sin(f / 2.2), 0, 0), head=(24, 0, 0), legL=-88, legR=-88,
         armL=(20, 0, -8), armR=(20, 0, 8))
for i, t in enumerate(tears):
    HK(t, 571, False); HK(t, 612, True)
pose(girl, 614, head=(0, 0, 95), hip=(5, 0, 0)); face(girl, 614, "sho"); emote(girl, "exc", 614, 636)
pose(girl, 620, loc=(1.55, 0.3, 0.35), rz=-10, legL=0, legR=0, armL=(30, 0, -40), armR=(30, 0, 40), head=(0, 0, 40))
pose(girl, 630, loc=(1.55, 0.3, 0), rz=90, hip=(0, 0, 0), head=(0, 0, 0), armL=(0, 0, -8), armR=(0, 0, 8))
face(girl, 640, "ang"); emote(girl, "anger", 642, 692)
for f in range(646, 700, 6):
    up = (f // 6) % 2
    pose(girl, f, loc=(1.55, 0.3, 0.06 * up), legL=-20 * up, legR=0, armL=(10, 0, -25), armR=(10, 0, 25))
for o in [bottle] + list(bottle.children): HK(o, 644, False); HK(o, 701, True)
pose(boy, 640, armL=(20, 0, 0), hip=(0, 0, 0))
pose(boy, 650, armL=(160, 0, 0)); pose(boy, 690, armL=(160, 0, 0)); pose(boy, 700, armL=(150, 0, 0))

# ==================== S6: sunset (701-760) ====================
shot(701, 760, (9.0, -13.0, 8.0), (0, 1, 0.5), (6.0, -14.0, 7.2), (0, 1.5, 0.5), 24, 26)
face(girl, 701, "ang"); face(boy, 701, "n")
walk(girl, 704, 760, (1.45, 0.2), (-3.5, -3.0), settle=False)
walk(boy, 706, 760, (0.9, 0.3), (-0.5, 5.5), settle=False)

# ==================== S7: prank 1, the fake creeper (761-960) ====================
pose(girl, 761, loc=(8.5, 9.5, 0), rz=120, hip=(15, 0, 0), legL=0, legR=0, armL=(0, 0, 0), armR=(0, 0, 0))
face(girl, 761, "hap")
shot(761, 850, (-5.0, 3.0, 1.5), (-3.0, 7.0, 1.3), (3.5, 3.0, 1.5), (5.5, 7.0, 1.3), 30, 30)
face(boy, 761, "hap"); walk(boy, 761, 850, (-5.0, 7.0), (3.5, 7.0), cyc=18)
emote(boy, "note", 766, 826)
shot(851, 900, (5.0, 6.35, 1.75), (3.5, 7.0, 1.7), (4.8, 6.4, 1.72), (3.0, 7.0, 1.6), 32, 36)
face(boy, 856, "sho"); emote(boy, "exc", 856, 888)
pose(boy, 856, loc=(3.5, 7.0, 0), rz=-90, armL=(0, 0, 0), armR=(0, 0, 0))
pose(boy, 862, loc=(3.5, 7.0, 0.45), armL=(170, 0, -20), armR=(170, 0, 20), legL=20, legR=-20)
pose(boy, 869, loc=(3.5, 7.0, 0), legL=0, legR=0)
pose(boy, 874, rz=-90); pose(boy, 878, rz=90)
walk(boy, 879, 900, (3.5, 7.0), (-0.5, 7.0), cyc=10, amp=45, run=True)
shot(901, 960, (3.0, 2.4, 2.6), (6.6, 8.2, 1.0), (3.4, 2.8, 2.4), (6.9, 8.4, 1.1), 28, 30)
LK(fakec["root"], 904, 6.0, 7.8, 0); RK(fakec["root"], 904, 0, 0, 90); RK(fakec["root"], 916, -40, 0, 90); RK(fakec["root"], 922, -90, 0, 90)
LK(fakec["root"], 922, 6.0, 7.8, 0.12)
LK(fakec["head"], 921, 0, 0, 24 * P); LK(fakec["head"], 934, 0, -1.2, 0.25 + 0.0); RK(fakec["head"], 934, 0, 0, 0)
walk(girl, 914, 930, (8.5, 9.5), (7.6, 7.9))
pose(girl, 934, rz=150)
face(girl, 930, "hap"); emote(girl, "laugh", 932, 960)
for f in range(934, 961, 4):
    b = (f // 4) % 2
    pose(girl, f, hip=(25 + 10 * b, 0, 0), armL=(40, 0, -25), armR=(40, 0, 25), head=(-10, 0, 0), loc=(7.6, 7.9, 0.03 * b))

# ==================== S8: prank 2, the falling ghast (961-1140) ====================
# boy on the pillar with the rod; read the rod tip after posing him
pose(boy, 960, loc=(-0.5, 7.0, 0), rz=90)
pose(boy, 961, loc=(-6.0, -6.0, 3.0), rz=0, hip=(0, 0, 0), legL=0, legR=0, armL=(0, 0, 0), armR=(120, 0, 0), head=(20, 0, 0))
rod.rotation_euler = (R(180), 0, 0)
HK(rod, 960, True); HK(rod, 961, False); HK(rod, 1141, True)
face(boy, 961, "lau")
sc.frame_set(1000)
tip = rod.matrix_world @ Vector((0, 0, 2.2))
TX, TY, TZ = tip.x, tip.y, tip.z
def ghast_at(f, z):
    LK(ghast, f, TX, TY, z); LK(stringO, f, TX, TY, TZ)
    K(stringO, "scale", f, (1, 1, max(0.05, TZ - (z + 0.7))))
LK(ghast, 960, TX, TY, HID); LK(stringO, 960, TX, TY, HID)
LK(ghast, 1015, TX, TY, HID); LK(stringO, 1015, TX, TY, HID); ghast_at(1016, TZ - 0.8); ghast_at(1024, 1.9); ghast_at(1028, 2.15); ghast_at(1033, 1.9)
for f in range(1040, 1081, 8): ghast_at(f, 1.9 + 0.08 * math.sin(f / 3.0))
for f in range(1084, 1141, 6): ghast_at(f, 2.0 + 0.35 * ((f // 6) % 2))
LK(ghast, 1141, TX, TY, HID); LK(stringO, 1141, TX, TY, HID)
GX = TX + 1.5
face(girl, 961, "ang")
walk(girl, 961, 1016, (TX + 5.5, TY), (GX, TY), cyc=18)
pose(girl, 1020, rz=90)
face(girl, 1023, "sho"); emote(girl, "exc", 1023, 1048)
pose(girl, 1026, loc=(GX, TY, 0.2), hip=(-10, 0, 0), armL=(150, 0, -20), armR=(150, 0, 20))
pose(girl, 1036, loc=(GX + 0.3, TY, -0.625), hip=(-25, 0, 0), legL=90, legR=90, armL=(120, 0, -25), armR=(120, 0, 25), head=(-10, 0, 0))
for f in range(1040, 1110, 4):
    j = 3 * math.sin(f * 1.7)
    pose(girl, f, loc=(GX + 0.3, TY, -0.625), hip=(-25 + j, 0, 0), armL=(120, 0, -25 + j), armR=(120, 0, 25 - j))
shot(961, 1035, (TX + 6.8, TY + 2.0, 1.3), (TX, TY, 2.4), (TX + 5.0, TY + 2.2, 1.25), (TX + 0.5, TY, 2.0), 26, 26)
shot(1036, 1080, (TX + 0.35, TY + 0.05, 1.15), (GX + 0.3, TY, 0.95), (TX + 0.5, TY + 0.05, 1.1), (GX + 0.3, TY, 0.9), 32, 38)
shot(1081, 1140, (TX + 4.2, TY + 2.6, 0.6), (TX - 0.2, TY - 1.2, 3.5), (TX + 4.6, TY + 2.9, 0.65), (TX - 0.2, TY - 1.2, 3.4), 22, 22)
emote(boy, "laugh", 1086, 1126, z=2.6)
for f in range(1084, 1141, 6): pose(boy, f, hip=(-8 + 8 * ((f // 6) % 2), 0, 0), armR=(115 + 10 * ((f // 6) % 2), 0, 0))
face(girl, 1110, "ang"); emote(girl, "anger", 1112, 1140)
pose(girl, 1112, loc=(GX + 0.3, TY, -0.625)); pose(girl, 1124, loc=(GX + 0.3, TY, 0), hip=(0, 0, 0), legL=0, legR=0,
                                                armL=(10, 0, -25), armR=(10, 0, 25), head=(-25, 0, 0))
pose(girl, 1140, rz=90, head=(-25, 0, 0))

# ==================== S9: the real creeper (1141-1380) ====================
creepM = M["creep"].copy(); creepM.name = "creepReal"
for o in tree_objs(realc):
    if o.data.materials and o.data.materials[0] == M["creep"]: o.data.materials[0] = creepM
cflash = creepM.node_tree.nodes["Principled BSDF"]
cflash.inputs["Emission Strength"].default_value = 0; cflash.inputs["Emission Strength"].keyframe_insert("default_value", frame=1)
pose(boy, 1141, loc=(5.6, 6.6, 0), rz=heading((5.6, 6.6), (-1.0, 1.6)), hip=(0, 0, 0), armR=(0, 0, 0), armL=(0, 0, 0), head=(0, 0, 0))
face(boy, 1141, "n")
face(girl, 1141, "ang")
walk(girl, 1141, 1190, (-2.4, -1.6), (-0.95, 1.5), cyc=18)
mob_walk(realc, 1141, 1216, (-4.2, 6.8), (-1.25, 3.0))
LK(realc["root"], 1140, -4.2, 6.8, HID); LK(realc["root"], 1141, -4.2, 6.8, 0)
pose(girl, 1196, rz=heading((-0.95, 1.5), (-1.25, 3.0)), head=(0, 0, 0))
face(girl, 1204, "hap")
pose(girl, 1208, armL=(-15, 0, 35), armR=(-15, 0, -35), hip=(-5, 0, 0))
shot(1141, 1230, (0.7, -1.9, 1.9), (-1.3, 3.0, 1.2), (0.45, -1.1, 1.8), (-1.2, 2.9, 1.25), 30, 32)
shot(1231, 1260, (1.7, 2.4, 1.5), (-1.1, 2.25, 1.35), (1.65, 2.35, 1.45), (-1.1, 2.25, 1.35), 32, 33)
for k, f in enumerate(range(1232, 1258, 4)):
    pose(girl, f, armR=(150 if k % 2 else 118, 0, -10), armL=(-15, 0, 35))
    LK(realc["head"], f, 0, 0, 24 * P - (0.03 if k % 2 else 0))
shot(1261, 1300, (3.5, 4.1, 1.7), (5.6, 6.6, 1.6), (3.6, 4.2, 1.7), (5.6, 6.6, 1.6), 35, 38)
face(boy, 1262, "sho"); emote(boy, "exc", 1262, 1300)
for k, f in enumerate(range(1262, 1301, 4)):
    pose(boy, f, loc=(5.6, 6.6, 0.25 * (k % 2)), armL=(170, 0, -30 if k % 2 else 10), armR=(170, 0, 30 if k % 2 else -10))
shot(1301, 1380, (1.9, 2.3, 1.6), (-1.15, 2.25, 1.3), (2.1, 2.2, 1.7), (-1.1, 2.3, 1.3), 30, 30)
for f in range(1300, 1384, 3):
    on = (f // 3) % 2 if f > 1330 else (f // 6) % 2
    cflash.inputs["Emission Strength"].default_value = 3.0 * on
    cflash.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
SK(realc["root"], 1338, 1.0); SK(realc["root"], 1384, 1.2)
face(girl, 1318, "sho"); emote(girl, "exc", 1318, 1344); pose(girl, 1318, armL=(0, 0, 0), armR=(0, 0, 0), hip=(-12, 0, 0))
pose(girl, 1342, rz=heading((-0.95, 1.5), (2.0, 4.2)))
walk(girl, 1344, 1384, (-0.95, 1.5), (1.4, 3.4), cyc=10, amp=45, run=True, settle=False)

# ==================== S10: boom (1381-1470) ====================
shot(1381, 1470, (5.5, -5.0, 3.8), (-0.5, 3.0, 1.0), (5.8, -5.4, 4.0), (0.5, 3.6, 1.0), 24, 24, shake=(1385, 1430, 0.18))
CX, CY = -1.25, 3.0
LK(realc["root"], 1385, CX, CY, 0); LK(realc["root"], 1386, CX, CY, HID)
LK(blast, 1385, CX, CY, HID); LK(blast, 1386, CX, CY, 0.8); SK(blast, 1386, 0.3); SK(blast, 1394, 4.5); SK(blast, 1402, 5.5)
LK(blast, 1402, CX, CY, 0.8); LK(blast, 1403, CX, CY, HID)
LK(blastL, 1386, CX, CY, 1.5)
for f, e in ((1385, 0), (1386, 25000), (1394, 9000), (1406, 0)):
    blastL.data.energy = e; blastL.data.keyframe_insert("energy", frame=f)
LK(scorch, 1385, CX, CY, HID); LK(scorch, 1386, CX, CY, 0.005); LK(scorch, 1860, CX, CY, 0.005); LK(scorch, 1861, CX, CY, HID)
for i, d in enumerate(debris): d.location = (CX, CY, 0.3)
burst(debris, 1387, (CX, CY, 0.4), vel=(2.5, 6.0), up=(4.0, 8.0), dur=40, floor=0.15)
puffs(smoke, 1396, 1470, (CX, CY, 0.6), spread=0.8)
for k, f in enumerate(range(1386, 1404, 2)):
    t = k / 8.0
    pose(girl, f, loc=(lerp(1.4, 3.7, t), lerp(3.4, 5.1, t), 2.2 * math.sin(math.pi * t)), rz=-60, rx=-90 * t,
         armL=(170, 0, -30), armR=(170, 0, 30), legL=30, legR=-30)
pose(girl, 1406, loc=(3.7, 5.1, -0.625), rx=0, rz=-120, hip=(-15, 0, 0), legL=90, legR=90, armL=(30, 0, -20), armR=(30, 0, 20))
face(girl, 1404, "sho")
walk(boy, 1388, 1420, (5.6, 6.6), (4.5, 5.6), cyc=10, amp=40, run=True)
face(boy, 1388, "sho")
pose(boy, 1426, rz=heading((4.5, 5.6), (3.7, 5.1)), armL=(70, 0, 0), armR=(70, 0, 0))

# ==================== S11: the army (1471-1560) ====================
shot(1471, 1560, (6.3, 2.5, 1.45), (-2.0, 13.0, 1.6), (6.5, 2.3, 1.5), (-2.0, 12.5, 1.5), 28, 30)
pose(girl, 1471, loc=(3.6, 5.0, 0), rx=0, rz=30, hip=(0, 0, 0), legL=0, legR=0, armL=(0, 0, 0), armR=(0, 0, 0), head=(0, 0, 0))
pose(boy, 1471, loc=(4.5, 5.4, 0), rz=30, armL=(0, 0, 0), armR=(0, 0, 0), head=(0, 0, 0), hip=(0, 0, 0))
face(girl, 1471, "sho"); face(boy, 1471, "sho")
for i, c in enumerate(army):
    x0, y0 = c["root"].location.x, 16 + rnd.uniform(-1.5, 1.5)
    LK(c["root"], 1470, x0, y0, HID)
    mob_walk(c, 1471, 1560, (x0, y0), (x0 + 0.8, y0 - 5.5), cyc=14)
pose(girl, 1496, head=(0, 0, -60)); pose(boy, 1497, head=(0, 0, 60))
emote(girl, "exc", 1500, 1524); emote(boy, "exc", 1501, 1524)
pose(girl, 1526, head=(0, 0, 0)); pose(boy, 1526, head=(0, 0, 0))
walk(girl, 1528, 1560, (3.6, 5.0), (7.6, 2.8), cyc=10, amp=45, run=True, settle=False)
walk(boy, 1530, 1560, (4.5, 5.4), (8.4, 3.3), cyc=10, amp=45, run=True, settle=False)

# ==================== S12: minecart chase (1561-1860) ====================
def cart_y(f):
    if f <= 1561: return 4.0
    t = min(f, 1760) - 1561; v0, v1 = 0.03, 0.20
    y = 4.0 - (v0 * t + 0.5 * (v1 - v0) / 199.0 * t * t)
    if f > 1760: y -= v1 * (f - 1760)
    return y
for f in range(1561, 1861, 2): LK(cart, f, 12, cart_y(f), 0.12)
LK(cart, 1860, 12, cart_y(1860), 0.12)
LK(cart, 1861, 12, -61.3, 0.12); LK(cart, 2160, 12, -61.3, 0.12)
SEAT = 0.28 - 0.625 + 0.12 - 0.12
for f in range(1561, 1861, 2):
    cy = cart_y(f); jig = 0.015 * math.sin(f * 1.9)
    LK(girl["root"], f, 12.0, cy - 0.35, SEAT + jig); LK(boy["root"], f, 12.0, cy + 0.3, SEAT - jig)
pose(girl, 1561, rz=180, rx=0, hip=(-5, 0, 0), legL=75, legR=75, armL=(40, 0, -20), armR=(40, 0, 20), head=(0, 0, 0))
pose(boy, 1561, rz=180, hip=(-5, 0, 0), legL=90, legR=90, armL=(40, 0, -20), armR=(40, 0, 20), head=(0, 0, 0))
face(girl, 1561, "sho"); face(boy, 1561, "sho")
for i, c in enumerate(army):
    x0 = 11.0 + (i % 4) * 0.7
    y0 = 11.0 + i * 1.1
    LK(c["root"], 1560, x0, y0, HID)
    mob_walk(c, 1561, 1772, (x0, y0), (x0 + rnd.uniform(-0.2, 0.2), y0 - 0.10 * 211), cyc=10, amp=35)
shot(1561, 1660, lambda f: (12.35, cart_y(f) - 3.3, 1.45), lambda f: (12.0, cart_y(f) + 3.0, 0.95), lens0=28)
pose(girl, 1600, head=(0, 0, 0)); pose(girl, 1610, armR=(120, 0, 0), head=(0, 0, 20)); emote(girl, "exc", 1606, 1630)
pose(boy, 1630, head=(0, 0, 0)); pose(boy, 1640, head=(0, 0, -30), armR=(30, 0, 0))
face(boy, 1644, "hap")
shot(1661, 1760, lambda f: (16.2, cart_y(f) + 0.4, 1.8), lambda f: (12.0, cart_y(f) + 1.4, 1.0), lens0=28)
pose(boy, 1664, rz=180); pose(boy, 1672, rz=0, legL=90, legR=90)
pose(boy, 1676, armL=(40, 0, -20), armR=(40, 0, 20)); pose(boy, 1688, armL=(165, 0, -10), armR=(165, 0, 10))
TNTY = cart_y(1700) + 1.0
tntO.parent = None
for f in range(1561, 1676, 2): LK(tntO, f, 12.25, cart_y(f) + 0.5, 0.12 + 0.45)
for f in range(1676, 1701, 2):
    t = (f - 1676) / 24.0
    LK(tntO, f, 12.0, cart_y(f) + 0.3 + 0.5 * t, lerp(0.57, 2.3, smooth(t * 2)) if t < 0.5 else lerp(2.3, 0.33, (t - 0.5) * 2))
LK(tntO, 1702, 12.0, TNTY, 0.33); LK(tntO, 1774, 12.0, TNTY, 0.33); LK(tntO, 1775, 12.0, TNTY, HID)
pose(boy, 1700, armL=(110, 0, -10), armR=(110, 0, 10)); pose(boy, 1706, armL=(40, 0, -20), armR=(40, 0, 20))
face(boy, 1704, "lau"); emote(boy, "laugh", 1706, 1736)
face(girl, 1706, "hap"); pose(girl, 1708, rz=180, head=(0, 0, 130))
tntM.default_value = 0; tntM.keyframe_insert("default_value", frame=1690)
for f in range(1692, 1776, 4):
    tntM.default_value = 4.0 * ((f // 4) % 2); tntM.keyframe_insert("default_value", frame=f)
shot(1761, 1860, (17.0, TNTY - 5.0, 3.2), (12.0, TNTY + 1.5, 0.8), (17.6, TNTY - 5.6, 3.5), (12.0, TNTY + 1.5, 0.9), 26, 25,
     shake=(1776, 1815, 0.22))
LK(blast, 1775, 12, TNTY, HID); LK(blast, 1776, 12, TNTY, 0.6); SK(blast, 1776, 0.4); SK(blast, 1786, 6.0); SK(blast, 1794, 7.0)
LK(blast, 1794, 12, TNTY, 0.6); LK(blast, 1795, 12, TNTY, HID)
LK(blastL, 1775, 12, TNTY, 1.5)
for f, e in ((1775, 0), (1776, 40000), (1786, 12000), (1800, 0)):
    blastL.data.energy = e; blastL.data.keyframe_insert("energy", frame=f)
for d in debris: d.location = (12, TNTY, 0.3)
burst(debris, 1777, (12, TNTY, 0.4), vel=(3.0, 7.0), up=(5.0, 9.0), dur=44, floor=0.15)
puffs(smoke, 1786, 1860, (12, TNTY, 0.6), spread=1.0)
for i, c in enumerate(army):
    r = c["root"]; x0 = 11.0 + (i % 4) * 0.7; y0 = 11.0 + i * 1.1 - 0.10 * 211
    if i == 3: continue
    a = rnd.uniform(0, 2 * math.pi); v = rnd.uniform(3, 6); vz = rnd.uniform(6, 10)
    for k in range(0, 41, 2):
        t = k / 24.0
        LK(r, 1776 + k, x0 + math.cos(a) * v * t, y0 + abs(math.sin(a)) * v * t, max(0, vz * t - 4.9 * t * t))
        RK(r, 1776 + k, k * 13, k * 9, 0)
    LK(r, 1817, 0, 0, HID)
dz = army[3]
y3 = 11.0 + 3 * 1.1 - 0.10 * 211
for k in range(0, 31, 2):
    t = k / 24.0
    LK(dz["root"], 1776 + k, 13.1 + 2.0 * t, y3 + 0.5, max(0, 5 * t - 4.9 * t * t)); RK(dz["root"], 1776 + k, 0, 0, -150 + k * 12)
LK(dz["root"], 1820, 15.2, y3 + 0.5, 0); RK(dz["root"], 1820, 0, 0, 160)
for f in range(1822, 1861, 6): RK(dz["head"], f, 0, 15 * ((f // 6) % 2 * 2 - 1), 0)
emote(dz, "que", 1822, 1858, z=2.0)

# ==================== S13: dawn, sharing the apple (1861-2040) ====================
GXY, BXY = (10.55, -63.0), (9.55, -63.0)
for ch, p in ((girl, GXY), (boy, BXY)):
    pose(ch, 1861, loc=(p[0], p[1], -0.625), rz=180, rx=0, hip=(5, 0, 0), legL=90, legR=90, armL=(45, 0, -15), armR=(45, 0, 15), head=(0, 0, 0))
face(girl, 1861, "n"); face(boy, 1861, "n")
for c in army: LK(c["root"], 1861, 0, 0, HID)
LK(apple, 1860, 0, 0, HID); LK(apple, 1861, GXY[0], GXY[1] - 0.55, 0.62); RK(apple, 1861, 0, 0, 0)
LK(apple, 1950, GXY[0], GXY[1] - 0.55, 0.62)
shot(1861, 1940, (10.05, -59.5, 1.45), (10.05, -80, 3.2), (10.05, -60.2, 1.4), (10.05, -80, 3.0), 30, 32)
pose(girl, 1900, head=(15, 0, 0)); pose(girl, 1915, head=(15, 0, 0)); pose(girl, 1925, head=(0, 0, -45))
pose(boy, 1918, head=(0, 0, 0)); pose(boy, 1928, head=(0, 0, 40))
shot(1941, 2040, (10.05, -66.1, 1.05), (10.05, -63.0, 0.95), (10.05, -65.6, 1.0), (10.05, -63.0, 0.95), 34, 36)
pose(girl, 1950, armL=(45, 0, -15), armR=(45, 0, 15), head=(10, 0, -20))
pose(girl, 1960, armL=(70, 0, -10), armR=(70, 0, 10)); LK(apple, 1960, GXY[0], GXY[1] - 0.6, 0.95)
LK(apple, 1964, GXY[0], GXY[1] - 0.6, 0.95); LK(apple, 1965, 0, 0, HID)
H0, H1 = halves
LK(H0, 1964, 0, 0, HID); LK(H1, 1964, 0, 0, HID)
LK(H0, 1965, GXY[0] - 0.08, GXY[1] - 0.6, 0.95); LK(H1, 1965, GXY[0] + 0.08, GXY[1] - 0.6, 0.95)
pose(girl, 1966, armL=(70, 0, -10), armR=(70, 0, 10))
pose(girl, 1974, armL=(70, 0, -25), armR=(70, 0, 25))
LK(H0, 1974, GXY[0] + 0.25, GXY[1] - 0.6, 0.95); LK(H1, 1974, GXY[0] - 0.25, GXY[1] - 0.6, 0.95)
pose(girl, 1990, armL=(75, 0, 45))
LK(H1, 1990, BXY[0] + 0.35, GXY[1] - 0.6, 1.0)
pose(boy, 1988, armR=(45, 0, 15)); pose(boy, 1996, armR=(72, 0, -25))
LK(H1, 1998, BXY[0] + 0.2, BXY[1] - 0.6, 0.95)
pose(girl, 2000, armL=(45, 0, -15))
face(boy, 1984, "sho"); face(boy, 1998, "hap"); face(girl, 1992, "hap")
emote(girl, "heart", 1998, 2036); emote(boy, "heart", 2002, 2036)
pose(boy, 2010, head=(0, 0, 25)); pose(girl, 2010, head=(0, 0, -25))

# ==================== S14: the pig (2041-2160) ====================
shot(2041, 2160, (10.4, -66.8, 1.35), (10.3, -63.0, 0.85), (10.4, -66.4, 1.3), (10.2, -63.0, 0.85), 28, 30)
LK(piggy["root"], 2040, 14.5, -63.8, 0)
mob_walk(piggy, 2041, 2074, (14.5, -63.8), (10.95, -63.7), cyc=10, amp=30)
pose(girl, 2058, armR=(45, 0, 15), head=(0, 0, -15)); pose(girl, 2070, armR=(120, 0, -10), head=(-5, 0, 0))
pose(boy, 2058, armR=(72, 0, -25)); pose(boy, 2070, armR=(120, 0, 10))
LK(H0, 2058, GXY[0] + 0.25, GXY[1] - 0.6, 0.95); LK(H0, 2070, GXY[0] - 0.35, GXY[1] - 0.45, 1.35)
LK(H1, 2058, BXY[0] + 0.2, BXY[1] - 0.6, 0.95); LK(H1, 2070, BXY[0] + 0.35, BXY[1] - 0.45, 1.35)
LK(piggy["root"], 2075, 10.95, -63.7, 0); LK(piggy["root"], 2079, 10.6, -63.75, 0.55)
LK(H0, 2078, GXY[0] - 0.35, GXY[1] - 0.45, 1.35)
for f in range(2080, 2131, 2):
    t = (f - 2080) / 50.0
    px = lerp(10.4, 4.5, t); pz = 0.55 if f < 2084 else 0
    LK(piggy["root"], f, px, -63.75, pz); RK(piggy["root"], f, 0, 0, 90)
    LK(H0, f, px - 0.85, -63.75, pz + 0.68)
    s = math.sin(2 * math.pi * (f - 2080) / 8.0)
    for i in range(4): RK(piggy["leg%d" % i], f, 40 * s * (1 if i in (0, 3) else -1), 0, 0)
face(girl, 2080, "sho"); emote(girl, "que", 2084, 2108); pose(girl, 2082, armR=(90, 0, -10), head=(0, 0, 60))
face(boy, 2082, "sho"); emote(boy, "que", 2086, 2108); pose(boy, 2086, head=(0, 0, 60))
pose(girl, 2108, head=(0, 0, -45), armR=(30, 0, 15)); pose(boy, 2108, head=(0, 0, 45), armR=(60, 0, 0))
face(girl, 2112, "hap"); face(boy, 2112, "lau")
emote(girl, "laugh", 2114, 2150); emote(boy, "laugh", 2116, 2150)
for f in range(2114, 2150, 4):
    b = (f // 4) % 2
    pose(girl, f, hip=(10 + 12 * b, 0, 0)); pose(boy, f, hip=(-8 + 14 * b, 0, 0))
sc.view_settings.exposure = 0.3; sc.keyframe_insert("view_settings.exposure", frame=2138)
sc.view_settings.exposure = -9.0; sc.keyframe_insert("view_settings.exposure", frame=2160)

# ---------- interpolation pass: constant for visibility, linear for the camera ----------
def each_fc():
    for idb in list(bpy.data.objects) + list(bpy.data.cameras) + list(bpy.data.lights):
        ad = idb.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves: yield idb, fc
for idb, fc in each_fc():
    if fc.data_path == "hide_render":
        for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
    elif idb in (cam, tgt, cd, cart) or idb.name.startswith(("lcap", "splash", "smoke", "debris", "blast", "scorch", "ghast", "string", "tnt", "half", "apple")):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
SKIP = (cam, tgt, sun, blastL)
for ob in bpy.data.objects:
    if ob in SKIP or not (ob.animation_data and ob.animation_data.action): continue
    for fc in ob.animation_data.action.fcurves:
        if fc.data_path not in ("location", "rotation_euler"): continue
        kps = fc.keyframe_points
        for i in range(len(kps) - 1):
            if kps[i + 1].co.x - kps[i].co.x > 20: kps[i].interpolation = "CONSTANT"
