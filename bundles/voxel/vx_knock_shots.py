# Per-frame direction for "Knock Knock". exec'd inside vx_knock.py after vx_knock_world.py.
# apply(f) poses everything for frame f from scratch (f may be fractional: motion-blur sub-frames).
# Timeline = scenario_v1_knock.md (66 shots, durations in seconds, scaled to 5040 frames). Test round: only the key beats below are directed.

DUR = [2, 1.5, 2.5,                                   # hook 1-3
       3, 3, 3.5, 3, 2,                               # sunset 4-8
       2, 2.5, 2.5, 2, 2, 2, 2, 2, 3, 2.5, 2.67, 2.67, 2.66, 2, 2.5, 3, 2, 2, 2,   # night 9-27
       2, 2, 2,                                       # rewind 28-30
       3, 3, 3.5, 3, 4, 2, 2, 2, 2, 2, 2, 2.33, 2.33, 2.34, 2.67, 2.67, 2.66, 5, 3, 3, 2.5, 2.5,   # Groan's version 31-52
       3, 3, 2.5, 2.33, 2.33, 2.34, 2, 3, 4, 4,      # climax 53-62
       2.5, 4, 3, 4]                                  # morning 63-66
assert len(DUR) == 66, len(DUR)
_tot = sum(DUR); SHOTS = []; _acc = 0.0
for i, d in enumerate(DUR):
    a = int(round(_acc / _tot * NFRAMES)) + 1; _acc += d; b = int(round(_acc / _tot * NFRAMES))
    SHOTS.append((a, b, i + 1))
def S(n): return SHOTS[n - 1]
def shot_of(f):
    for i, (a, b, _) in enumerate(SHOTS):
        if a <= f <= b + 0.99: return i, a, b
    return len(SHOTS) - 1, SHOTS[-1][0], SHOTS[-1][1]
# key beat of each test shot (frame offset from the shot start)
TEST_AT = {1: 30, 5: 50, 6: 52, 10: 34, 23: 18, 32: 46, 34: 48, 48: 70, 54: 48, 60: 30, 64: 66}
TEST_FRAMES = [S(n)[0] + k for n, k in sorted(TEST_AT.items())]

def lerp(a, b, t): return a + (b - a) * t
def smooth(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def tt(f, a, b): return max(0.0, min(1.0, (f - a) / float(max(1, b - a))))
def L3(a, b, t): return tuple(lerp(a[i], b[i], t) for i in range(3))
def heading(a, b): return math.degrees(math.atan2(-(b[0] - a[0]), b[1] - a[1]))
def norm(v): n = math.sqrt(sum(x * x for x in v)) or 1.0; return [x / n for x in v]
def angblend(a, b, t):
    d = (b - a + 180) % 360 - 180; return a + d * t
# shots whose action is fast enough to need motion blur (speed profile "fast" keys sub-frames only for these)
MB_SHOTS = {23, 60}
# shots whose look depends on real volumetric fog (sun shafts, glow halos, silhouettes against lit fog); the rest get composited mist fog
FOG_VOL_SHOTS = {6, 32, 34, 60}

# ---------------- rotation maths ----------------
def _m_euler(rx, ry, rz):
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    Rx = ((1, 0, 0), (0, cx, -sx), (0, sx, cx)); Ry = ((cy, 0, sy), (0, 1, 0), (-sy, 0, cy)); Rz = ((cz, -sz, 0), (sz, cz, 0), (0, 0, 1))
    return _mm(Rz, _mm(Ry, Rx))
def _mm(A, B): return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)) for i in range(3))
def _mv(A, v): return tuple(sum(A[i][k] * v[k] for k in range(3)) for i in range(3))
def _mt(A): return tuple(tuple(A[j][i] for j in range(3)) for i in range(3))

def basis_euler(X, Y, Z):
    Mx = [[X[0], Y[0], Z[0]], [X[1], Y[1], Z[1]], [X[2], Y[2], Z[2]]]
    return (math.atan2(Mx[2][1], Mx[2][2]), math.asin(max(-1, min(1, -Mx[2][0]))), math.atan2(Mx[1][0], Mx[0][0]))
def cross(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]

def look_euler(c, t, roll=0.0):
    """euler XYZ that points an object's -Z from c to t with +Y up (camera / area light), optional roll (deg)"""
    fw = norm([t[i] - c[i] for i in range(3)])
    rt = norm([fw[1], -fw[0], 0.0]) if abs(fw[2]) < 0.999 else [1.0, 0.0, 0.0]
    up = [rt[1] * fw[2] - rt[2] * fw[1], rt[2] * fw[0] - rt[0] * fw[2], rt[0] * fw[1] - rt[1] * fw[0]]
    r = R(roll); cr, sr = math.cos(r), math.sin(r)
    rt2 = [rt[i] * cr + up[i] * sr for i in range(3)]; up2 = [-rt[i] * sr + up[i] * cr for i in range(3)]
    Mx = [[rt2[0], up2[0], -fw[0]], [rt2[1], up2[1], -fw[1]], [rt2[2], up2[2], -fw[2]]]
    ry = math.asin(max(-1, min(1, -Mx[2][0]))); rx = math.atan2(Mx[2][1], Mx[2][2]); rz = math.atan2(Mx[1][0], Mx[0][0])
    return (rx, ry, rz)

def fk(ch, p_head):
    """world position of a point given in head-local coords (origin = bottom centre of the head)"""
    Mr = _m_euler(*[R(v) for v in ch["_rot"]]); Mh = _m_euler(*[R(v) for v in ch["_hip"]]); Md = _m_euler(*[R(v) for v in ch["_head"]])
    s = ch.get("scale", 1.0); sq = ch.get("_sq", 1.0)
    v = _mv(Md, p_head); v = (v[0], v[1], v[2] + 12 * P); v = _mv(Mh, v); v = (v[0], v[1], v[2] + 12 * P)
    v = (v[0] * s * (2 - sq) ** 0.5, v[1] * s * (2 - sq) ** 0.5, v[2] * s * sq)
    v = _mv(Mr, v)
    return tuple(ch["loc"][i] + v[i] for i in range(3))
def eyes_of(ch): return fk(ch, (0, 4 * P, 4.6 * P))

def aim(ch, side, target):
    """arm euler (deg) so that arm `side` of ch (already posed with setp) points at world `target`"""
    Mr = _m_euler(*[R(v) for v in ch["_rot"]]); Mh = _m_euler(*[R(v) for v in ch["_hip"]]); s = ch.get("scale", 1.0)
    sh_local = ((6 if side == "L" else -6) * P, 0, 12 * P)
    hip_off = (0, 0, 12 * P)
    p = _mv(Mr, tuple(s * (hip_off[i] + _mv(Mh, sh_local)[i]) for i in range(3)))
    sh = tuple(ch["loc"][i] + p[i] for i in range(3))
    d = norm([target[i] - sh[i] for i in range(3)])
    dl = _mv(_mt(_mm(Mr, Mh)), d)
    a = math.asin(max(-1, min(1, dl[1]))); b = math.atan2(-dl[0], -dl[2])
    return (math.degrees(a), math.degrees(b), 0)
def setarm(ch, side, rot):
    ch["arm" + side].rotation_euler = tuple(R(v) for v in rot); ch["_arm" + side] = tuple(rot)
def hold_pt(ch, side):
    """world position of the hand-hold point (end of the arm) after posing (approx, uses arm rotation)"""
    Mr = _m_euler(*[R(v) for v in ch["_rot"]]); Mh = _m_euler(*[R(v) for v in ch["_hip"]]); Ma = _m_euler(*[R(v) for v in ch["_arm" + side]])
    s = ch.get("scale", 1.0); al = ch.get("_armlen" + side, 1.0)
    v = _mv(Ma, (0, 1.2 * P, -12.5 * P * al)); v = (v[0] + (6 if side == "L" else -6) * P, v[1], v[2] + 12 * P)
    v = _mv(Mh, v); v = (v[0], v[1], v[2] + 12 * P); v = tuple(x * s for x in v); v = _mv(Mr, v)
    return tuple(ch["loc"][i] + v[i] for i in range(3))

# ---------------- characters ----------------
def setp(ch, loc, rz=0, rx=0, ry=0, hip=(0, 0, 0), head=(0, 0, 0), armL=(0, 0, 0), armR=(0, 0, 0), legL=0, legR=0, scale=1.0, sq=1.0):
    ch["root"].location = loc; ch["root"].rotation_euler = (R(rx), R(ry), R(rz))
    ch["root"].scale = (scale * (2 - sq) ** 0.5, scale * (2 - sq) ** 0.5, scale * sq)
    ch["hip"].rotation_euler = tuple(R(v) for v in hip); ch["head"].rotation_euler = tuple(R(v) for v in head)
    setarm(ch, "L", armL); setarm(ch, "R", armR)
    ch["armL"].scale = (1, 1, 1); ch["armR"].scale = (1, 1, 1); ch["_armlenL"] = ch["_armlenR"] = 1.0
    ch["legL"].rotation_euler = (R(legL), 0, 0); ch["legR"].rotation_euler = (R(legR), 0, 0)
    ch["on"] = True; ch["loc"] = loc; ch["scale"] = scale; ch["_rot"] = (rx, ry, rz); ch["_hip"] = hip; ch["_head"] = head; ch["_sq"] = sq

def off(ch):
    ch["root"].location = HIDE; ch["on"] = False

def breathe(f, ch, amp=1.0):
    """idle: tiny hip sway + head drift so nobody is ever frozen"""
    s = ch["seed"]
    return (amp * 1.5 * math.sin(f * 0.13 + s), amp * 1.2 * math.sin(f * 0.09 + s * 0.7), amp * 2.0 * math.sin(f * 0.07 + s * 1.3))

def face(ch, f, look=(0.0, 0.0), open_=1.0, brow=(0.0, 0.0), mouth="n", blink=True, blush=False, browin=0.0, ps=1.0):
    """look: pupil offset -1..1 (x: +1 = toward the character's +x side, i.e. viewer's LEFT when facing the camera; y: +1 up)
    brow: (raise in face pixels, tilt deg: + = inner ends up = worried/kind, - = angry)"""
    F = ch["F"]; ew, eh, ex, ez, pw, ph = F["ew"], F["eh"], F["ex"], F["ez"], F["pw"], F["ph"]
    if blink and ((f + ch["seed"]) % 79) < 2.5: open_ = 0.0
    fy = 4 * P + 0.004
    for i, sx in enumerate((1, -1)):
        lx = max(-1, min(1, look[0])); ly = max(-1, min(1, look[1]))
        F["pup"][i].scale = (ps, 1, ps)
        F["pup"][i].location = (sx * ex + lx * (ew - pw) / 2 * 0.9, fy + 0.003, ez + eh / 2 + ly * (eh - ph) / 2 * 0.9)
        F["gl"][i].location = (0.28 * pw, 0.002, 0.28 * ph); F["gl2"][i].location = (-0.28 * pw, 0.002, -0.26 * ph)
        c = 1.0 - max(0.0, min(1.0, open_))
        F["lid"][i].scale = (1, 1, max(0.001, c)); F["lid"][i].hide_render = c < 0.02
        F["pup"][i].hide_render = open_ < 0.12
        for g in (F["gl"][i], F["gl2"][i]): g.hide_render = open_ < 0.3
        F["brow"][i].location = (sx * (ex - browin * P), fy + 0.01, F["bz"] + brow[0] * P)
        F["brow"][i].rotation_euler = (0, R(sx * brow[1]), 0)
    mw, mz = F["mw"], F["mz"]
    mo, mc, th = F["mouth"], F["mc"], F["teeth"]
    def M_(w, h, z=0.0): mo.scale = (w / mw, 1, h / (0.5 * P)); mo.location = (0, fy, mz + z)
    for o in mc + th: o.hide_render = True
    if mouth == "n": M_(mw * 0.8, 0.5 * P)
    elif mouth in ("smile", "bigsmile", "frown"):
        up = {"smile": 0.5, "bigsmile": 0.75, "frown": -0.5}[mouth] * P
        w = mw * (0.75 if mouth != "bigsmile" else 0.85); M_(w, (0.5 if mouth != "bigsmile" else 1.0) * P, (0.25 * P if mouth == "bigsmile" else 0))
        for k, sx in enumerate((1, -1)):
            mc[k].hide_render = False; mc[k].location = (sx * (w / 2 + 0.25 * P), fy, mz + up)
        if mouth == "bigsmile" and ch["kind"] == "groan":
            th[0].hide_render = False; th[0].location = (0.6 * P, fy + 0.001, mz + 0.5 * P)
    elif mouth == "o": M_(1.0 * P, 1.2 * P)
    elif mouth == "sigh": M_(0.9 * P, 0.7 * P, -0.1 * P)
    elif mouth == "scream": M_(1.8 * P, 2.0 * P, -0.4 * P)
    elif mouth == "grit":
        M_(mw * 0.9, 0.9 * P)
        for k, sx in enumerate((1, -1)): th[k].hide_render = False; th[k].location = (sx * 0.5 * P, fy + 0.001, mz)
    elif mouth == "open":
        M_(mw * 0.95, 1.7 * P, -0.4 * P)
        for k, sx in enumerate((1, -1)): th[k].hide_render = False; th[k].location = (sx * 0.65 * P, fy + 0.001, mz + 0.1 * P)
    elif mouth == "wobble":
        M_(mw * 0.55, 0.45 * P, -0.1 * P)
        for k, sx in enumerate((1, -1)): mc[k].hide_render = False; mc[k].location = (sx * (mw * 0.3 + 0.25 * P), fy, mz - 0.45 * P)
    if "blush" in F:
        for o in F["blush"]: o.hide_render = not blush

# ---------------- camera + lights ----------------
CAMSTATE = {}
def setcam(f, c, t, lens, roll=0.0, focus=None, fstop=None, shake=0.0):
    if shake:
        c = (c[0] + shake * math.sin(f * 1.7) + shake * 0.5 * math.sin(f * 4.3), c[1] + shake * 0.6 * math.sin(f * 2.3 + 1), c[2] + shake * math.sin(f * 3.1 + 2))
    cam.location = c; cam.rotation_euler = look_euler(c, t, roll); cd.lens = lens
    CAMSTATE.update(c=c, t=t, lens=lens, roll=roll)
    if focus is not None and fstop:
        cd.dof.use_dof = True
        fw = norm([t[i] - c[i] for i in range(3)])
        dist = sum((focus[i] - c[i]) * fw[i] for i in range(3))
        cd.dof.focus_distance = max(0.1, dist); cd.dof.aperture_fstop = fstop; CAMSTATE["focus"] = dist
    else:
        cd.dof.use_dof = False; CAMSTATE["focus"] = 0
def cd_lens(): return CAMSTATE.get("lens", 35)

def area(l, pos, target, energy, col, size=1.0):
    l.location = pos; l.rotation_euler = look_euler(pos, target); l.data.energy = energy; l.data.color = col; l.data.size = size

GRADE = {}
LOOKS = {
    #           sky: ground, horizon, glow, mid, zenith | strength | sun az, elev, energy, colour | fog colour, density | exposure | grade
    "sunset":  (((0.05, 0.02, 0.01), (1.0, 0.36, 0.06), (1.0, 0.46, 0.12), (0.95, 0.45, 0.16), (0.42, 0.20, 0.20)), 1.2, (305, 6, 4.0, (1.0, 0.50, 0.18)),
                ((1.0, 0.72, 0.48), 0.010), 0.25, dict(lift=(0.035, 0.012, 0.0), gain=(1.05, 0.98, 0.88), sat=1.12, vig=0.32)),
    "night":   (((0.002, 0.003, 0.008), (0.03, 0.05, 0.12), (0.03, 0.05, 0.12), (0.015, 0.025, 0.07), (0.005, 0.01, 0.035)), 1.0, (200, 38, 0.45, (0.45, 0.6, 1.0)),
                ((0.45, 0.6, 1.0), 0.016), 0.85, dict(lift=(0.0, 0.012, 0.045), gain=(0.9, 0.97, 1.12), sat=0.9, vig=0.38)),
    "act2":    (((0.04, 0.04, 0.01), (0.98, 0.72, 0.28), (0.85, 0.78, 0.36), (0.45, 0.50, 0.30), (0.15, 0.25, 0.22)), 1.0, (250, 9, 3.2, (1.0, 0.80, 0.38)),
                ((0.80, 0.88, 0.48), 0.018), 0.35, dict(lift=(0.0, 0.035, 0.0), gain=(1.06, 1.03, 0.80), sat=1.05, vig=0.32)),
    "act2dusk":(((0.02, 0.03, 0.01), (0.55, 0.45, 0.18), (0.40, 0.42, 0.20), (0.15, 0.22, 0.14), (0.04, 0.08, 0.08)), 1.0, (250, 3, 1.4, (1.0, 0.72, 0.35)),
                ((0.60, 0.75, 0.40), 0.030), 0.7, dict(lift=(0.0, 0.035, 0.008), gain=(1.02, 1.03, 0.82), sat=1.0, vig=0.38)),
    "act2night":(((0.002, 0.004, 0.003), (0.03, 0.07, 0.06), (0.03, 0.06, 0.05), (0.015, 0.03, 0.03), (0.005, 0.012, 0.015)), 1.0, (200, 40, 0.45, (0.55, 0.78, 0.7)),
                ((0.45, 0.70, 0.55), 0.016), 0.95, dict(lift=(0.0, 0.03, 0.02), gain=(0.95, 1.02, 0.92), sat=0.85, vig=0.42)),
    "crimson": (((0.002, 0.0, 0.0), (0.05, 0.004, 0.004), (0.06, 0.006, 0.006), (0.02, 0.002, 0.002), (0.006, 0.0, 0.002)), 1.0, (200, 30, 0.15, (1.0, 0.3, 0.3)),
                ((1.0, 0.12, 0.08), 0.06), 0.9, dict(lift=(0.045, 0.0, 0.0), gain=(1.12, 0.86, 0.86), sat=1.1, vig=0.42)),
    "blast":   (((0.01, 0.0, 0.0), (0.25, 0.02, 0.02), (0.30, 0.03, 0.03), (0.10, 0.01, 0.01), (0.03, 0.0, 0.01)), 1.0, (200, 30, 0.15, (1.0, 0.3, 0.3)),
                ((1.0, 0.95, 0.9), 0.07), 0.5, dict(lift=(0.03, 0.03, 0.04), gain=(1.0, 1.0, 1.02), sat=0.9, vig=0.2, white=0.12)),
    "morning": (((0.05, 0.04, 0.03), (1.0, 0.82, 0.62), (0.95, 0.86, 0.75), (0.55, 0.70, 0.92), (0.28, 0.48, 0.88)), 1.0, (100, 16, 4.2, (1.0, 0.84, 0.62)),
                ((1.0, 0.93, 0.82), 0.012), 0.3, dict(lift=(0.02, 0.016, 0.0), gain=(1.04, 1.0, 0.93), sat=1.12, vig=0.25)),
}
def look(name, fogd=None, expo=None, sun_e=None):
    skyc, st, (az, el, se, scol), (fc, fd), ex, gr = LOOKS[name]
    sky(skyc, st); sun_dir(az, el); sun.data.energy = se if sun_e is None else sun_e; sun.data.color = scol
    fog(fc, fd if fogd is None else fogd)
    sc.view_settings.exposure = ex if expo is None else expo
    GRADE["g"] = dict(gr)

# ---------------- effects ----------------
def motes(f, center, spread=(3, 3, 1.5), n=40, seed=1, drift=0.004, mat=None, size=1.0):
    rr = random.Random(seed)
    for k, o in enumerate(MOTES[:n]):
        ph = rr.random() * 6.28
        x = center[0] + rr.uniform(-1, 1) * spread[0] + 0.15 * math.sin(f * 0.03 + ph)
        y = center[1] + rr.uniform(-1, 1) * spread[1] + 0.15 * math.cos(f * 0.025 + ph)
        z = center[2] + rr.uniform(-1, 1) * spread[2] + ((f * drift + rr.random()) % 1.0 - 0.5) * 0.6
        o.location = (x, y, z); s = size * (0.6 + 0.8 * rr.random()) * (0.6 + 0.4 * math.sin(f * 0.2 + ph)); o.scale = (s, s, s)
        if mat: setmat(o, mat)

def shadow(f, loc, rz=0.0, scale=1.0, lean=0.0, eyes=1.0, mouth=0.0, burst=0.0, burst_c=None):
    """black smoke creature. lean: wisps trail behind. mouth: front cubes part (eating). burst 0..1: torn apart by light"""
    SH.location = loc; SH.rotation_euler = (0, 0, R(rz)); SH.scale = (scale, scale, scale)
    for i, c in enumerate(SH_CUBES):
        a = c["a"] + f * 0.035 * c["w"]; r = c["r"] * (1 + 0.18 * math.sin(f * 0.11 * c["w"] + c["ph"]))
        x, y, z = r * math.cos(a), r * math.sin(a), c["h"] + 0.06 * math.sin(f * 0.15 + c["ph"])
        y -= lean * (max(0.0, z) / 2.1) ** 1.5 * 0.8 + lean * 0.25 * (1 - r / 0.6)
        if mouth and y > 0.15 and 1.0 < z < 1.5: x *= 1 + mouth * 1.2
        if burst > 0:
            rr = random.Random(i * 3); d = burst * rr.uniform(1.5, 4.0)
            x += x / (abs(x) + 0.1) * d * rr.uniform(0.3, 1.0); y += -d * rr.uniform(0.6, 1.4); z += d * rr.uniform(-0.3, 0.8)
        o = c["o"]; o.location = (x, y, z); o.rotation_euler = (f * 0.02 * c["w"] + c["ph"], f * 0.03 * c["w"], c["ph"])
        s_ = (1.0 - 0.8 * burst) if burst else 1.0; o.scale = (s_, s_, s_)
    for e in SH_EYES:
        e.scale = (1, 1, max(0.05, eyes)); e.hide_render = eyes < 0.05
    SH_EYEL.data.energy = 1.2 * eyes

def stream(f, a, b, n=16, phase_speed=0.06, curve=0.5):
    """flame fragments sucked from point a into point b (the Shadow eating a torch)"""
    for k, o in enumerate(STREAM[:n]):
        u = (k / float(n) + f * phase_speed) % 1.0
        p = L3(a, b, u); p = (p[0], p[1], p[2] + curve * math.sin(math.pi * u) + 0.06 * math.sin(f * 0.7 + k))
        o.location = p; s = 1.0 - 0.7 * u; o.scale = (s, s, s)
        setmat(o, M["flamecore"] if u < 0.25 else (M["flame"] if u < 0.65 else M["ember"]))

def stars(f, center, r=0.32, k=0):
    for i, o in enumerate(STARS):
        a = i * 2 * math.pi / len(STARS) + f * 0.35
        o.location = (center[0] + r * math.cos(a), center[1] + r * 0.6 * math.sin(a), center[2] + 0.12 * math.sin(a * 2) + 0.05 * k)
        o.rotation_euler = (0, a, 0); s = 1.0 + 0.3 * math.sin(f + i); o.scale = (s, s, s)

def debris(f, f0, center, n=20, seed=2, speed=2.2, mat=None, dirv=(1, 0, 0)):
    k = f - f0
    if k < 0: return
    rr = random.Random(seed)
    for j, o in enumerate(DEBRIS[:n]):
        d = k / 24.0
        v = (dirv[0] * speed + rr.uniform(-1, 1), dirv[1] * speed + rr.uniform(-1, 1), rr.uniform(0.3, 2.0))
        o.location = (center[0] + v[0] * d, center[1] + v[1] * d, max(0.1, center[2] + v[2] * d - 4.9 * d * d))
        o.rotation_euler = (d * 9 + j, d * 6, j); s = rr.uniform(0.4, 1.0); o.scale = (s, s, s)
        if mat: setmat(o, mat)

def clear_line(c, tgt, rad):
    """push Shadow cubes off the sight line camera->tgt (keeps a face readable through flying debris)"""
    for cb in SH_CUBES:
        o = cb["o"]; sc_ = SH.scale[0]; rz = SH.rotation_euler[2]
        lx, ly, lz = o.location
        w = (SH.location[0] + sc_ * (lx * math.cos(rz) - ly * math.sin(rz)), SH.location[1] + sc_ * (lx * math.sin(rz) + ly * math.cos(rz)), SH.location[2] + sc_ * lz)
        d = [tgt[i] - c[i] for i in range(3)]; L2 = sum(v * v for v in d)
        t = max(0.0, min(1.0, sum((w[i] - c[i]) * d[i] for i in range(3)) / L2))
        q = [c[i] + d[i] * t for i in range(3)]; off_ = [w[i] - q[i] for i in range(3)]; dist = math.sqrt(sum(v * v for v in off_))
        if dist < rad and t > 0.1:
            n_ = norm(off_) if dist > 1e-4 else [0, 0, 1]; push = rad - dist + 0.05
            wn = [w[i] + n_[i] * push for i in range(3)]
            dx, dy, dz = (wn[0] - SH.location[0]) / sc_, (wn[1] - SH.location[1]) / sc_, (wn[2] - SH.location[2]) / sc_
            o.location = (dx * math.cos(-rz) - dy * math.sin(-rz), dx * math.sin(-rz) + dy * math.cos(-rz), dz)

def vis(o, show):
    o.hide_render = not show
    for c in o.children_recursive: c.hide_render = not show

# ---------------- reset ----------------
def reset(f):
    for ch in CHARS:
        off(ch); face(ch, f)
    for o in MOTES + STARS + DEBRIS + SHARDS + STREAM: o.location = HIDE; o.scale = (1, 1, 1); o.rotation_euler = (0, 0, 0)
    SH.location = HIDE
    CRY["e"].location = HIDE; CRY["L"].data.energy = 0
    PAN.location = HIDE; PAN.scale = (1, 1, 1); PAN_WALL.location = (-2.44, 1.0, 1.9)
    FLOWER.location = HIDE; T_HAND.location = HIDE
    BLAST.location = HIDE; BLAST_L.location = HIDE; BLAST_L.data.energy = 0
    DOOR.location = (0, -2.5, 0); NEWDOOR.location = HIDE
    for b in BOARDS: b.location = HIDE
    for side in WALL.values():
        for o in side: o.hide_render = False
    for o in ROOF + [CEIL] + CHIMNEY: o.hide_render = False
    for td in TORCHES: flicker(f, td, on=True)
    flicker(f, T_HANDD, on=False)
    LAN_L.data.energy = 0; CAVE_L.data.energy = 0
    keyL.location = HIDE; keyL.data.energy = 0; rimL.location = HIDE; rimL.data.energy = 0
    for o in (OCC_A, OCC_B): o.location = HIDE
    for o in CRACKS + CHUNKS: o.location = HIDE; o.scale = (1, 1, 1); o.rotation_euler = (0, 0, 0)
    for o in TABLE + BUSH_OBJ: o.hide_render = False
    LRING.hide_render = True
    _gn = M["glass"].node_tree.nodes; _gn["EM"].inputs["Color"].default_value = (0.6, 0.8, 1.0, 1); _gn["EM"].inputs["Strength"].default_value = 0.05
    _gn["MIX"].inputs["Fac"].default_value = 0.08
    SPOT.location = HIDE; SPOT.data.energy = 0; SPOTA.location = HIDE; SPOTA.data.energy = 0
    GRADE.clear(); PROJ_EXTRA.clear()

# occluders + spot for the light slit across Mila's eyes (hook / climax eyes)
OCC_A = box("occA", (0.02, 0.8, 1.0), HIDE, M["black"]); OCC_B = box("occB", (0.02, 0.8, 1.0), HIDE, M["black"])
for _o in (OCC_A, OCC_B): _o.visible_camera = False
SPOT = light("spot", "SPOT", HIDE, 0, (0.55, 0.7, 1.0), 0.02); SPOT.data.spot_size = R(25); SPOT.data.spot_blend = 0.2
SPOT["dyn"] = 1
SPOTA = light("spotA", "AREA", HIDE, 0, (1.0, 0.7, 0.4), 0.6); SPOTA["dyn"] = 1

def all_torches(on, keep=()):
    for td in TORCHES:
        if td is T_HANDD: continue
        flicker(0, td, on=on or td in keep)

# =============================== TEST SHOTS ===============================
MILA_S, GROAN_S = 0.86, 1.08

def s01(f, a, b):   # HOOK: Mila's eyes in the dark, a slit of cold moonlight across them through the boards; eyes dart to the door
    k = f - a
    pos = (0.6, -0.4, 0)
    setp(mila, pos, 180, head=(0, 0, 0), scale=MILA_S, hip=breathe(f, mila, 0.4))
    dart = smooth(tt(k, 18, 21))       # eyes dart first...
    face(mila, f, look=(lerp(0.0, 0.85, dart), 0.1), open_=1.0, brow=(0.7, 14), mouth="n", blink=False)
    e = eyes_of(mila)
    push = tt(k, 0, 48)
    setcam(f, (e[0] + 0.02, e[1] - lerp(1.05, 0.95, push), e[2] + 0.01), (e[0], e[1], e[2] + 0.005), 85, focus=e, fstop=1.8)
    # spot from camera-left-front, slats leave a 0.14 m band at eye height
    sp = (e[0] - 1.1, e[1] - 1.2, e[2] + 0.05)
    SPOT.location = sp; SPOT.rotation_euler = look_euler(sp, e); SPOT.data.energy = 60; SPOT.data.color = (0.5, 0.68, 1.0)
    mid = L3(sp, e, 0.82)
    OCC_A.location = (mid[0], mid[1], mid[2] + 0.024 + 0.5); OCC_B.location = (mid[0], mid[1], mid[2] - 0.024 - 0.5)
    for o in (OCC_A, OCC_B): o.rotation_euler = (0, 0, math.atan2(e[1] - sp[1], e[0] - sp[0]))
    area(rimL, (e[0] + 0.9, e[1] + 0.8, e[2] + 0.4), e, 1.2, (0.35, 0.5, 1.0), 0.6)
    all_torches(False)
    look("night", fogd=0.004, expo=0.6)
    motes(f, (e[0], e[1] - 0.5, e[2]), (0.5, 0.3, 0.3), n=14, seed=3, mat=M["mote"], size=0.5)
    PROJ_EXTRA["eyeL"] = fk(mila, (2 * P, 4 * P, 4.6 * P)); PROJ_EXTRA["eyeR"] = fk(mila, (-2 * P, 4 * P, 4.6 * P))

def s05(f, a, b):   # SUNSET: Mila sets the last torch on its post and smiles at it. Medium from the house side: her face in the low sun,
    k = f - a; u = tt(k, 0, b - a)      # orange sky + meadow behind, the new flame beside her (not over her face). Slow push in.
    post = POSTS[1]; top = (post[0], post[1], 1.17)
    mp = (post[0] - 0.55, post[1] - 0.05, 0)
    c = (lerp(1.62, 1.6, u), lerp(-3.95, -4.1, u), 1.38)
    setp(mila, mp, angblend(heading(mp, c), heading(mp, post), 0.3), scale=MILA_S, hip=breathe(f, mila))
    place = smooth(tt(k, 30, 44))
    tgt_ = (top[0], top[1], lerp(1.75, 1.32, place))
    back = smooth(tt(k, 44, 52))
    ar = aim(mila, "R", tgt_); setarm(mila, "R", tuple(lerp(ar[i], (14, 0, -10)[i], back) for i in range(3))); setarm(mila, "L", (12, 0, 8))
    T_HAND.location = (top[0], top[1], lerp(1.75, 1.17, place)); flicker(f, T_HANDD, on=True)
    flicker(f, T_POSTS[1], on=False)
    hum = k > 46
    face(mila, f, look=(-0.55, 0.25) if not hum else (-0.35, 0.15), open_=1.0 if not hum else 0.8, brow=(0.4, 8), mouth="smile" if hum else "n", blush=hum)
    mila["head"].rotation_euler = (R(6), 0, R(-10 if not hum else -4 + 4 * math.sin(f * 0.15)))
    e = eyes_of(mila)
    setcam(f, c, (e[0] + 0.14, e[1], e[2] - 0.1), 38, focus=e, fstop=2.8)
    area(keyL, (0.6, -4.3, 2.2), e, 35, (1.0, 0.72, 0.5), 1.5)
    area(rimL, (2.6, -7.6, 2.4), e, 25, (1.0, 0.55, 0.25), 1.5)
    look("sunset")
    sun_dir(282, 7)
    motes(f, (1.2, -6.5, 1.5), (2.0, 1.5, 0.8), n=30, seed=5, mat=M["mote"], size=0.6)
    PROJ_EXTRA["flame"] = (top[0], top[1], 1.75); PROJ_EXTRA["farpost"] = (1.7, -9.5, 1.75)

def s06(f, a, b):   # INSIDE: Mila has turned her back on the unfinished lantern and sighs; behind her, soft, its empty socket glows faintly cool.
    k = f - a; u = tt(k, 0, b - a)      # Warm low sun from the west window on her, cool twilight rim from the east window (breaks the all-orange r2).
    mp = (1.15, 0.05, 0)
    c = (lerp(0.3, 0.26, u), lerp(-1.8, -1.72, u), 1.62)
    sigh = math.sin(math.pi * tt(k, 30, 66))
    setp(mila, mp, angblend(heading(mp, c), heading(mp, LAN), 0.2) - 8, scale=MILA_S, hip=(-4 * sigh, 0, 0), head=(-12 * sigh - 6, 0, -6),
         armL=(8, 0, 4 + 6 * sigh), armR=(8, 0, -4 - 6 * sigh))
    face(mila, f, look=(0.35, -0.2 - 0.3 * sigh), open_=1.0 - 0.45 * sigh, brow=(0.2, 14 + 6 * sigh), mouth="sigh" if sigh > 0.4 else "n")
    e = eyes_of(mila)
    setcam(f, c, L3((e[0], e[1], e[2] - 0.32), SOCKET, 0.4), 26, focus=e, fstop=2.8)
    flicker(f, T_IN, scale=0.6)
    LRING.hide_render = False
    LAN_L.data.energy = 3.0; LAN_L.data.color = (0.45, 0.8, 1.0)
    area(keyL, (-1.6, -1.3, 2.2), e, 30, (1.0, 0.7, 0.45), 1.2)
    area(rimL, (2.3, 0.6, 2.0), e, 60, (0.45, 0.62, 1.0), 1.2)          # cool twilight from the east side
    look("sunset", fogd=0.05, expo=0.7)
    sun_dir(262, 9)
    motes(f, (-0.2, 0.3, 1.5), (1.4, 1.2, 0.7), n=35, seed=6, mat=M["mote"], size=0.5, drift=0.002)
    PROJ_EXTRA["socket"] = SOCKET; PROJ_EXTRA["lantop"] = (LAN[0], LAN[1], 2.95)

def s10(f, a, b):   # PEEPHOLE POV: Groan's green face right up against the lens, fish-eyed, underlit -> scary from her side
    k = f - a
    gp = (0.0, -3.98, 0)
    lean = smooth(tt(k, 0, 20))
    setp(groan, gp, 0, scale=GROAN_S, hip=(-24 - 6 * lean, 0, 3 * math.sin(f * 0.1)), head=(12, 0, -6 + 4 * math.sin(f * 0.13)),
         armL=(40, 0, 10), armR=(32, 0, -12))
    face(groan, f, look=(0.0, 0.25), open_=1.0, brow=(-0.6, -20), mouth="open", blink=False, ps=0.55)
    CRY["e"].location = hold_pt(groan, "R"); CRY["L"].data.energy = 45
    e = eyes_of(groan)
    c = (0.0, -2.66, 1.52)
    setcam(f, c, (e[0], e[1], e[2] - 0.04), 15)
    area(rimL, (1.2, -5.0, 3.2), e, 30, (0.4, 0.55, 1.0), 2.0)
    area(keyL, (0.0, -3.0, 0.7), e, 6, (0.4, 1.0, 0.8), 0.4)
    look("night", expo=1.0)
    GRADE["g"]["peep"] = True
    PROJ_EXTRA["crystal"] = tuple(CRY["e"].location)

def s23(f, a, b):   # FRYING PAN: Groan's green hand has broken through the left wall; Mila slams the pan on it -> CLANG, yellow stars.
    k = f - a        # Camera inside by the front wall, facing the broken hole (wall face visible), Mila 3/4 to camera, comic dutch tilt.
    hole = (-3.0, -1.5, 1.5)
    for o in WALL["left"]:
        if abs(o.location[1] - hole[1]) < 0.1 and abs(o.location[2] - hole[2]) < 0.1: o.hide_render = True
    for o in TABLE: o.hide_render = True
    PAN_WALL.location = HIDE
    hit = 16
    gp = (-3.8, -1.9, 0)
    setp(groan, gp, -90, scale=GROAN_S, hip=(-8, 0, 0), head=(-4, 0, 8))
    droop = smooth(tt(k, hit, hit + 8))
    setarm(groan, "R", (lerp(87, 80, droop), 0, lerp(0, -6, droop)))
    groan["armR"].scale = (1, 1, 1.9); groan["_armlenR"] = 1.9
    setarm(groan, "L", (10, 0, 0))
    face(groan, f, look=(0.3, 0.0), open_=1.0, brow=(0.9, 18), mouth="o" if k >= hit else "n")
    hand = hold_pt(groan, "R")
    if k >= hit:
        sq = 1.0 - 0.35 * math.exp(-max(0, k - hit) / 4.0)
        groan["armR"].scale = (1.0 + 0.3 * (1 - sq), 1.0, 1.9 * (0.97 + 0.03 * sq))
    c = (0.42, -1.86, 1.28)
    mp = (-1.5, -0.5, 0)
    sw = smooth(tt(k, hit - 6, hit)); rec = 0.06 * math.exp(-max(0, k - hit) / 3.0) if k >= hit else 0.0
    setp(mila, mp, angblend(heading(mp, c), heading(mp, hand), 0.4), scale=MILA_S, hip=(lerp(4, -8, sw), 0, lerp(8, -10, sw)), head=(-4, 0, -18))
    pc = (hand[0] + 0.06, hand[1] + 0.03, hand[2] + lerp(0.9, 0.3, sw) + rec)
    sh = fk(mila, (0, 0, -3 * P))
    hdir = norm([pc[i] - sh[i] for i in range(3)])
    cdir = norm([c[i] - pc[i] for i in range(3)])
    nz = norm([0.65 * cdir[i] + (-0.75 if i == 2 else 0.0) for i in range(3)])      # steel bottom (local -Z) faces the lens and down onto the hand
    Zw = [-v for v in nz]; dn = sum(Zw[i] * hdir[i] for i in range(3))
    Z = norm([Zw[i] - dn * hdir[i] for i in range(3)]); Y = hdir; X = cross(Y, Z)
    PAN.location = pc; PAN.rotation_euler = basis_euler(X, Y, Z); PAN.scale = (1.25, 1.25, 1.25)
    grip = tuple(pc[i] - hdir[i] * 0.85 for i in range(3))
    setarm(mila, "R", aim(mila, "R", grip)); setarm(mila, "L", (-25, 0, 55))       # one-handed whack, other arm out for balance (r4: both arms crossed her face)
    face(mila, f, look=(-0.75, -0.3), open_=0.6, brow=(-0.3, -20), mouth="grit", blink=False)
    if k >= hit:
        stars(f, (hand[0] + 0.15, hand[1] + 0.05, hand[2] + 0.12), r=0.42)
    debris(f, hit - 12, (-2.55, -1.5, 1.5), n=6, seed=4, speed=1.6, mat=M["oak"], dirv=(1, 0.2, 0))
    for o in DEBRIS[:6]: o.scale = tuple(v * 0.6 for v in o.scale)
    # broken hole: jagged chunks on its rim + crack lines on the inner wall face
    hr = random.Random(23)
    for i, o in enumerate(CHUNKS):
        side = i % 4; t = hr.uniform(-0.4, 0.4)
        y_, z_ = [(hole[1] + t, 2.0), (hole[1] + t, 1.0), (-2.0, 1.5 + t), (-1.0, 1.5 + t)][side]
        o.location = (-2.47, y_, z_); o.rotation_euler = (hr.uniform(0, 1.5), hr.uniform(0, 1.5), hr.uniform(0, 1.5)); s_ = hr.uniform(0.6, 1.0); o.scale = (s_, s_, s_)
    for i, o in enumerate(CRACKS):
        ang = hr.uniform(0, 2 * math.pi); L_ = hr.uniform(0.25, 0.6)
        cy_, cz_ = hole[1] + 0.5 * math.cos(ang) / max(abs(math.cos(ang)), abs(math.sin(ang))), hole[2] + 0.5 * math.sin(ang) / max(abs(math.cos(ang)), abs(math.sin(ang)))
        o.location = (-2.49, cy_ + 0.5 * L_ * math.cos(ang), cz_ + 0.5 * L_ * math.sin(ang)); o.rotation_euler = (ang, 0, 0); o.scale = (1, L_ / 0.03, 1)
    setcam(f, c, (-2.0, -0.95, 1.4), 24, roll=-12, focus=eyes_of(mila), fstop=4.5, shake=0.02 * math.exp(-max(0, k - hit) / 5.0) if k >= hit else 0)
    flicker(f, T_IN)
    area(keyL, (0.1, -0.6, 2.5), eyes_of(mila), 40, (1.0, 0.82, 0.62), 1.0)
    area(rimL, (-5.3, -1.7, 2.5), (-3.0, -1.5, 1.5), 90, (0.5, 0.65, 1.0), 1.5)     # moonlight outside: lights the hole + the arm from behind
    look("night", fogd=0.02, expo=1.0)
    PROJ_EXTRA["hand"] = hand; PROJ_EXTRA["pan"] = pc; PROJ_EXTRA["hole_top"] = (-2.5, hole[1], 2.0); PROJ_EXTRA["hole_bot"] = (-2.5, hole[1], 1.0)

GP_CAVE = (CAVE[0] + 0.1, CAVE[1] + 1.55)
def s32(f, a, b):   # GROAN FINDS THE CRYSTAL (cave): lifts it, its light fills his face, eyes sparkle (kind). Gold rim from the cave mouth.
    k = f - a; u = tt(k, 0, b - a)
    lift = smooth(tt(k, 4, 30))
    setp(groan, (GP_CAVE[0], GP_CAVE[1], 0), 0, scale=GROAN_S, hip=(lerp(-34, -10, lift), 0, 0), head=(lerp(-10, 6, lift), 0, 4 * math.sin(f * 0.1)))
    cp = (GP_CAVE[0], GP_CAVE[1] + lerp(0.95, 0.5, lift), lerp(0.55, 1.32, lift))
    for sd in ("L", "R"): setarm(groan, sd, aim(groan, sd, (cp[0] + (0.08 if sd == "L" else -0.08), cp[1], cp[2] - 0.05)))
    CRY["e"].location = cp; CRY["e"].rotation_euler = (0, 0, f * 0.03); CRY["L"].data.energy = 5
    wonder = smooth(tt(k, 30, 40))
    face(groan, f, look=(0.0, lerp(-0.6, -0.35, lift)), open_=1.0, brow=(lerp(0.0, 0.8, wonder), lerp(4, 14, wonder)), mouth="bigsmile" if wonder > 0.5 else "o")
    e = eyes_of(groan)
    c = (GP_CAVE[0] - 0.3 + 0.1 * u, GP_CAVE[1] + 2.4 - 0.15 * u, 1.45)
    setcam(f, c, (e[0], e[1], e[2] - 0.2), 28, focus=e, fstop=2.0)
    CAVE_L.data.energy = 15
    area(rimL, (GP_CAVE[0] + 0.6, GP_CAVE[1] - 2.4, 2.2), e, 60, (1.0, 0.75, 0.35), 1.5)
    look("act2", fogd=0.03, expo=0.55)
    motes(f, cp, (0.7, 0.5, 0.5), n=24, seed=8, mat=M["firefly"], size=0.5, drift=0.006)
    PROJ_EXTRA["crystal"] = cp

def s34(f, a, b):   # The Shadow swallows the forest torch (flame stream into its mouth). Low angle, the Shadow silhouetted against the bright
    k = f - a       # dusk horizon + a gold rim/fog glow behind it, amber eyes lit; Groan smaller, mid-ground left, turns and sees it.
    tp = T_FOREST["top"]
    sp = (-9.75, 5.75, 0)
    lookd = norm([-0.94, -0.34, 0.0])
    c = (sp[0] - lookd[0] * 4.4 + 0.6, sp[1] - lookd[1] * 4.4 + 0.9, 0.5)
    gp = (-9.7, 2.1, 0)
    turn = smooth(tt(k, 30, 40))
    setp(groan, gp, angblend(heading(gp, c), heading(gp, sp), 0.25 + 0.55 * turn), scale=GROAN_S, hip=(-12, 0, 0), head=(4, 0, lerp(0, 30, turn)),
         armL=(25 * turn + 15, 0, 10), armR=(35 * turn + 15, 0, -10))
    face(groan, f, look=(lerp(0, 0.9, smooth(tt(k, 26, 30))), 0.1), open_=1.0, brow=(0.9 * turn, 16 * turn), mouth="o" if turn > 0.5 else "n", ps=0.8)
    CRY["e"].location = hold_pt(groan, "R"); CRY["L"].data.energy = 3
    shadow(f, sp, angblend(heading(sp, tp), heading(sp, c), 0.55), scale=1.15, lean=0.2, eyes=1.0, mouth=0.7)
    SH_EYEL.data.energy = 6
    for o in BUSH_OBJ[2:]: o.hide_render = True          # the two forest-edge bushes sat in front of both of them in r4
    eat = tt(k, 0, b - a)
    flicker(f, T_FOREST, scale=lerp(0.9, 0.35, eat))
    mouthp = (sp[0] + (tp[0] - sp[0]) * 0.22, sp[1] + (tp[1] - sp[1]) * 0.22, 1.55 * 1.15)
    stream(f, (tp[0], tp[1], tp[2] + 0.1), mouthp, n=16, phase_speed=0.05, curve=0.15)
    all_torches(True)
    tgt = (sp[0] + 1.3, sp[1] + 0.2, 1.55)
    setcam(f, c, tgt, 30, focus=(sp[0], sp[1], 1.3), fstop=4.0)
    area(rimL, (sp[0] - 2.2, sp[1] - 0.5, 2.6), (sp[0], sp[1], 1.3), 220, (1.0, 0.78, 0.4), 2.5)     # behind it: rims the cubes + lights the fog
    area(keyL, (gp[0] + 1.6, gp[1] + 1.2, 2.2), eyes_of(groan), 30, (0.8, 0.85, 0.6), 1.0)
    look("act2dusk", fogd=0.035)
    motes(f, (-8.5, 5.5, 1.0), (2.5, 2.0, 1.0), n=30, seed=9, mat=M["firefly"], size=0.7)
    PROJ_EXTRA["shadow_eyes"] = (sp[0], sp[1], 1.55 * 1.15); PROJ_EXTRA["shadow_top"] = (sp[0], sp[1], 2.4); PROJ_EXTRA["shadow_foot"] = (sp[0], sp[1], 0.1)
    PROJ_EXTRA["torch"] = tp

def s48(f, a, b):   # LOW POINT: Groan sits alone against the outside wall under her warm window, crystal in his lap. High angle, slow pull back.
    k = f - a; u = tt(k, 0, b - a)
    s = GROAN_S
    gp = (-3.95, -1.0, -10 * P * s + 0.02)
    setp(groan, gp, 90, scale=s, hip=(-12, 0, 0), head=(-8 + 2 * math.sin(f * 0.05), 0, -8), legL=86, legR=82, armL=(52, 0, 18), armR=(52, 0, -18))
    face(groan, f, look=(0.0, -0.8), open_=0.55, brow=(0.2, 20), mouth="wobble")
    lap = fk(groan, (0, 0, 0))
    CRY["e"].location = (gp[0] - 0.45 * s, gp[1], 0.42); CRY["L"].data.energy = 2
    for sd in ("L", "R"): setarm(groan, sd, aim(groan, sd, (CRY["e"].location[0], CRY["e"].location[1] + (0.06 if sd == "L" else -0.06), 0.45)))
    all_torches(False)
    flicker(f, T_IN, scale=1.6)
    _gn = M["glass"].node_tree.nodes; _gn["EM"].inputs["Color"].default_value = (1.0, 0.42, 0.1, 1); _gn["EM"].inputs["Strength"].default_value = 2.5
    _gn["MIX"].inputs["Fac"].default_value = 0.7            # her window glows warm above him
    c = (lerp(-6.5, -7.0, u), lerp(-2.6, -2.9, u), lerp(2.5, 2.9, u))
    setcam(f, c, (-3.9, -0.95, 0.8), 35, focus=eyes_of(groan), fstop=4.0)
    area(rimL, (-2.6, 1.8, 5.0), (-4.0, -1.0, 0.6), 45, (0.45, 0.65, 0.9), 2.5)
    area(keyL, (-3.15, -0.5, 1.6), (-4.6, -0.95, 0.4), 170, (1.0, 0.5, 0.18), 1.0)        # window spill: down over his head and lap
    area(SPOTA, (-5.0, -0.8, 1.9), eyes_of(groan), 55, (1.0, 0.55, 0.25), 0.6)            # warm bounce on his face
    look("act2night", expo=1.7)
    GRADE["g"].update(gain=(1.06, 1.0, 0.9), lift=(0.0, 0.02, 0.03))
    motes(f, (-4.6, -1.0, 1.2), (2.0, 2.0, 1.0), n=16, seed=10, mat=M["firefly"], size=0.6)
    PROJ_EXTRA["window"] = (-3.0, -0.5, 1.5)

def s54(f, a, b):   # CLIMAX: Mila's eyes only, crimson fog: she sees the Shadow behind... and understands. Eyes widen, then soften.
    k = f - a
    mp = (0.2, -0.6, 0)
    setp(mila, mp, 180, scale=MILA_S, hip=breathe(f, mila, 0.3), head=(4, 0, 0))
    real = smooth(tt(k, 30, 40))
    face(mila, f, look=(lerp(-0.7, 0.0, smooth(tt(k, 10, 14))), lerp(0.0, 0.15, real)), open_=1.0, brow=(lerp(0.9, 0.4, real), lerp(4, 16, real)),
         mouth="n", blink=False)
    e = eyes_of(mila)
    c = (e[0] - 0.02, e[1] - lerp(1.05, 0.98, tt(k, 0, b - a)), e[2] + 0.005)
    setcam(f, c, e, 85, focus=e, fstop=1.8)
    sp = (e[0] + 1.0, e[1] - 1.1, e[2] + 0.1)
    SPOT.location = sp; SPOT.rotation_euler = look_euler(sp, e); SPOT.data.energy = 40; SPOT.data.color = (1.0, 0.3, 0.22)
    mid = L3(sp, e, 0.82)
    OCC_A.location = (mid[0], mid[1], mid[2] + 0.03 + 0.5); OCC_B.location = (mid[0], mid[1], mid[2] - 0.03 - 0.5)
    for o in (OCC_A, OCC_B): o.rotation_euler = (0, 0, math.atan2(e[1] - sp[1], e[0] - sp[0]))
    area(rimL, (e[0] - 1.6, e[1] + 2.5, e[2] + 0.3), (e[0], e[1] + 4, e[2]), 120, (1.0, 0.12, 0.06), 2.0)
    area(keyL, (e[0], e[1] - 1.2, e[2] - 0.6), e, 0.8, (1.0, 0.45, 0.4), 0.8)
    all_torches(False)
    look("crimson", fogd=0.035, expo=0.7)
    motes(f, (e[0], e[1] - 0.4, e[2]), (0.4, 0.2, 0.25), n=16, seed=11, mat=M["ember"], size=0.5)

def s60(f, a, b):   # WHITE LIGHT BLAST: the crystal clicks in, the lantern detonates with hard white light, the Shadow is torn into cubes that fly
    k = f - a       # at the lens. Mila (front right) turns her face away from the glare toward camera, arm up against the light. Hard contrast.
    CRY["e"].location = SOCKET; CRY["L"].data.energy = 0
    g = smooth(tt(k, 0, 10))
    BLAST.location = SOCKET; s_ = lerp(0.2, 0.8, g); BLAST.scale = (s_, s_, s_)
    BLAST_L.location = (SOCKET[0], SOCKET[1] - 0.3, SOCKET[2]); BLAST_L.data.energy = lerp(400, 2500, g); BLAST_L.data.shadow_soft_size = 0.05
    c = (-1.95, -1.75, 1.3)
    sp = (-0.45, 0.0, 0)
    shadow(f, sp, heading(sp, LAN), scale=1.1, lean=-0.4, eyes=lerp(1, 0, tt(k, 6, 24)), burst=tt(k, 4, 40) ** 0.7)
    mp = (0.05, -1.45, 0)
    hl = heading(mp, LAN)
    setp(mila, mp, hl - 10, scale=MILA_S, hip=(10, 0, -8), head=(-6, 0, max(-45, min(45, angblend(0, heading(mp, c) - hl + 10, 0.75)))),
         armL=(120, 0, -35), armR=(30, 0, 10))
    face(mila, f, look=(-0.4, -0.2), open_=0.25, brow=(-0.4, -10), mouth="grit", blink=False)
    clear_line(c, eyes_of(mila), 0.32)
    gp = (1.25, 1.45, 0)
    setp(groan, gp, heading(gp, LAN) + 160, scale=GROAN_S, hip=(-25, 0, 0), head=(-10, 0, 0), armL=(110, 0, -40), armR=(110, 0, 40))
    face(groan, f, open_=0.1, brow=(0, 10), mouth="grit")
    all_torches(False)
    setcam(f, c, (0.15, -0.1, 1.45), 20, roll=-4, shake=0.03)
    area(keyL, (-1.2, -1.9, 1.6), eyes_of(mila), 12, (0.9, 0.93, 1.0), 0.8)
    look("blast", fogd=0.006, expo=0.0)
    GRADE["g"].update(white=0.0, contrast=1.45, pivot=0.35, lift=(0, 0, 0), sat=0.75, vig=0.3, glow=(*(proj_pt(SOCKET) or (0.5, 0.5)), 0.3, 0.5))
    PROJ_EXTRA["socket"] = SOCKET; PROJ_EXTRA["shadow"] = (sp[0], sp[1], 1.4)

def s64(f, a, b):   # MORNING: the new door with a knocker; Groan knocked three times and holds out a flower; Mila opens, smiling
    k = f - a
    DOOR.location = HIDE
    op = smooth(tt(k, 20, 38))
    NEWDOOR.location = (-0.5, -2.5, 0); NEWDOOR.rotation_euler = (0, 0, R(lerp(0, 105, op)))
    mp = (0.05, -2.62, 0)
    setp(mila, mp, 160, scale=MILA_S, hip=breathe(f, mila), head=(4, 0, -6), armR=(lerp(60, 30, op), 0, 0), armL=(10, 0, 6))
    face(mila, f, look=(-0.3, 0.1), open_=1.0, brow=(0.4, 6), mouth="bigsmile" if k > 44 else "o", blush=k > 44)
    gp = (1.05, -3.7, 0)
    setp(groan, gp, 100, scale=GROAN_S, hip=(-10, 0, 0), head=(6, 0, -14 + 3 * math.sin(f * 0.12)), armL=(15, 0, 12))
    fl = (0.5, -3.15, 1.3)
    setarm(groan, "R", aim(groan, "R", fl))
    FLOWER.location = (fl[0], fl[1] + 0.02, fl[2] - 0.25); FLOWER.rotation_euler = (R(-10), 0, R(10))
    face(groan, f, look=(-0.5, 0.3), open_=0.95, brow=(0.5, 14), mouth="bigsmile" if k > 50 else "smile")
    all_torches(False)
    c = (-1.0, -6.7, 1.55)
    setcam(f, c, (0.45, -3.2, 1.55), 35, focus=eyes_of(mila), fstop=3.2)
    area(keyL, (-1.5, -5.5, 2.6), (0.4, -3.2, 1.5), 50, (1.0, 0.88, 0.7), 2.0)
    look("morning")
    motes(f, (1.0, -4.0, 1.6), (3.0, 2.0, 1.2), n=40, seed=12, mat=M["mote"], size=0.6)
    PROJ_EXTRA["knocker"] = (0, -2.62, 1.42); PROJ_EXTRA["flower"] = (fl[0], fl[1], fl[2] + 0.3)

# =============================== PRODUCTION: shared state + helpers ===============================
A1_END = S(27)[1]          # last frame of Mila's version (act 1); 28-30 = rewind; act 2 from S(31)
MORNING = S(63)[0]
CHEST_DOOR = (-0.05, -1.62)         # shoved against the door (the low board hides behind it)
WALL_HOME = {id(o): tuple(o.location) for side in WALL.values() for o in side}
LWIN = [w for w in WINDOWS if w.name.startswith("wins") and w.location[0] < 0]
HOLE_BLK = [o for o in WALL["left"] if abs(o.location[1] + 1.5) < 0.1 and abs(o.location[2] - 1.5) < 0.1]
COLL_BLK = [o for o in WALL["left"] if (abs(o.location[1] + 1.5) < 0.1 and 1.0 < o.location[2] < 3.0) or (abs(o.location[1] + 0.5) < 0.1 and abs(o.location[2] - 2.5) < 0.1)]
BOARD_SPOT = [((0, -2.34, 1.28), (0, R(-4), 0)), ((0, -2.34, 0.62), (0, R(7), 0)),
              ((-2, -1.95, 1.5), (0, R(32), 0)), ((-2, -1.92, 1.5), (0, R(-32), 0)),
              ((1, 1.86, 1.72), (0, R(5), 0)), ((1, 1.86, 2.42), (0, R(-6), 0)), ((2, -1.95, 1.84), (0, R(3), 0))]
def _acts(n, k1, n2, k2): return (S(n)[0] + k1, S(n2)[0] + k2)
BOARD_T = [_acts(12, 6, 38, 40), _acts(12, 32, 38, 52), _acts(13, 10, 39, 14), _acts(13, 34, 39, 44), _acts(15, 12, 41, 22), _acts(15, 36, 41, 46), _acts(16, 14, 40, 12)]
def board_on(i, f): t1, t2 = BOARD_T[i]; return t1 <= f < A1_END + 1 or t2 <= f < MORNING
# torches going out: act-1 times (Mila sees them die) and act-2 times (Groan sees the Shadow eat them)
TOFF = {id(T_POSTS[1]): (S(19)[0] + 40, S(45)[0] + 50), id(T_POSTS[2]): (S(20)[0] + 12, S(45)[0]), id(T_POSTS[3]): (S(20)[0] + 40, S(45)[0]),
        id(T_POSTS[0]): (S(20)[0] + 62, S(46)[0] + 44), id(T_WALL_R): (S(21)[0] + 34, S(47)[0] + 40), id(T_WALL_L): (S(21)[0] + 52, S(47)[0] + 62),
        id(T_FOREST): (S(9)[0], S(34)[1])}
HOLE_T = (S(22)[0] + 28, S(49)[0] + 40)
COLL_T = (S(25)[0] + 8, S(52)[0] + 14)
PANHELD = (S(22)[0] + 44, S(50)[0])
def in_win(f, t1, t2): return t1 <= f < A1_END + 1 or t2 <= f < MORNING

def puff(f, f0, pos, n=7, base=0):
    k = f - f0
    if not (0 <= k < 40): return
    rr = random.Random(int(f0))
    for j in range(n):
        o = SMOKE[(base + j) % len(SMOKE)]; d = k / 40.0
        o.location = (pos[0] + rr.uniform(-0.1, 0.1) + 0.1 * d * rr.uniform(-1, 1), pos[1] + rr.uniform(-0.1, 0.1), pos[2] + 0.05 + d * rr.uniform(0.4, 0.9))
        s_ = (0.6 + 1.4 * d) * (1 - d ** 3); o.scale = (s_, s_, s_); o.rotation_euler = (d * 3 + j, j, d * 2)

def world_state(f):
    for o, h0 in zip(CHEST, CHEST_HOME0): o.location = h0
    c1 = S(14)[0]
    mv_ = smooth(tt(f, c1 + 8, c1 + 44)) if f <= A1_END else (1.0 if S(39)[0] <= f < S(52)[0] else 0.0)
    if f < c1 + 8 and f <= A1_END: mv_ = 0.0
    if mv_ > 0:
        h = CHEST_HOME0[0]
        for o, o0 in zip(CHEST, CHEST_HOME0):
            o.location = (o0[0] + lerp(0, CHEST_DOOR[0] - h[0], mv_), o0[1] + lerp(0, CHEST_DOOR[1] - h[1], mv_), o0[2])
    for i, b_ in enumerate(BOARDS[:len(BOARD_SPOT)]):
        if board_on(i, f): b_.location, b_.rotation_euler = BOARD_SPOT[i][0], BOARD_SPOT[i][1]
    for td in TORCHES:
        if td is T_HANDD or td is T_IN: continue
        if f >= MORNING: flicker(f, td, on=False); continue
        t = TOFF.get(id(td))
        if t and (t[0] <= f < A1_END + 1 or f >= t[1]):
            flicker(f, td, on=False)
            for f0 in t: puff(f, f0, td["top"], base=3 * (TORCHES.index(td) % 4))
    for side in WALL.values():
        for o in side: o.location = WALL_HOME[id(o)]; o.rotation_euler = (0, 0, 0)
    for w in LWIN: w.hide_render = False
    if in_win(f, *HOLE_T):
        for o in HOLE_BLK: o.hide_render = True
    for t0 in COLL_T:
        if t0 <= f < (A1_END + 1 if t0 < A1_END else MORNING): collapse(f - t0)
    PAN_WALL.location = HIDE if in_win(f, *PANHELD) else (-2.44, 1.0, 1.9)
    CURTAIN.location = CURT_SHUT if in_win(f, S(8)[0] + 20, S(33)[1]) else CURT_OPEN
    CURTAIN.scale = (1, 1, 1) if CURTAIN.location == CURT_SHUT else (0.3, 1, 1)
    for o in [HAMMER] + GIFTS: o.location = HIDE
    if f >= MORNING:
        DOOR.location = HIDE; NEWDOOR.location = (-0.5, -2.5, 0); NEWDOOR.rotation_euler = (0, 0, 0)

def collapse(k):
    """the left wall around the hole falls inward: blocks tumble then lie as rubble"""
    rr = random.Random(77)
    for w in LWIN: w.hide_render = True
    for j, o in enumerate(COLL_BLK):
        h = WALL_HOME[id(o)]; o.hide_render = False
        d = max(0.0, k) / 24.0; vx = rr.uniform(1.2, 2.4); vy = rr.uniform(-0.6, 0.6)
        z = max(0.5, h[2] + rr.uniform(0.2, 0.8) * d - 4.9 * d * d)
        o.location = (h[0] + vx * min(d, 0.55), h[1] + vy * min(d, 0.55), z)
        o.rotation_euler = (rr.uniform(-1, 1) * min(d, 0.5) * 3, rr.uniform(-1, 1) * min(d, 0.5) * 3, 0)
    if 0 <= k < 30: debris(k, 0, (-2.6, -1.0, 1.6), n=16, seed=6, speed=2.0, mat=M["oak"], dirv=(1, 0.1, 0))
    if 0 <= k < 30: puff(k, 0, (-2.4, -1.0, 0.6), n=10)

def track(k, keys, lag=8, hgain=26, pgain=14):
    """eyes snap (2 frames) to each key look; the head follows `lag` frames later over 8 frames. returns eye look, head (pitch, yaw) deg"""
    def val(t, d):
        v = keys[0][1]
        for (t0, w) in keys[1:]:
            u = smooth((t - t0) / d); v = (lerp(v[0], w[0], u), lerp(v[1], w[1], u))
        return v
    e = val(k, 2.0); h = val(k - lag, 8.0)
    return (max(-1, min(1, e[0] - 0.55 * h[0])), max(-1, min(1, e[1] - 0.5 * h[1]))), (h[1] * pgain, -h[0] * hgain)

def jit(f, ch, amp=0.12, per=17):
    """idle eye darts every ~0.5-1 s (small)"""
    s = ch["seed"]; i = int((f + s * 5) // per)
    r0 = random.Random(i * 97 + s); r1 = random.Random((i - 1) * 97 + s)
    u = smooth((f + s * 5 - i * per) / 2.0)
    return (lerp(r1.uniform(-amp, amp), r0.uniform(-amp, amp), u), lerp(r1.uniform(-amp, amp) * 0.5, r0.uniform(-amp, amp) * 0.5, u))
def addv(a, b): return (a[0] + b[0], a[1] + b[1])

def walk(k, spd=0.38, amp=30, arm=26):
    ph = k * spd
    return dict(legL=amp * math.sin(ph), legR=-amp * math.sin(ph), armL=(-arm * math.sin(ph), 0, 4), armR=(arm * math.sin(ph), 0, -4)), 0.025 * abs(math.sin(ph))
def runp(k): return walk(k, 0.62, 48, 50)
def along(pts, u):
    """point along a polyline at fraction u (by length) + heading"""
    segs = [math.dist(pts[i][:2], pts[i + 1][:2]) for i in range(len(pts) - 1)]; L = sum(segs) or 1; d = max(0.0, min(1.0, u)) * L
    for i, sl in enumerate(segs):
        if d <= sl or i == len(segs) - 1:
            t = d / sl if sl else 0; p = L3(pts[i], pts[i + 1], min(1, t)); return p, heading(pts[i], pts[i + 1])
        d -= sl
def orbit(center, r, ang, z): return (center[0] + r * math.sin(R(ang)), center[1] - r * math.cos(R(ang)), z)
def grip(ch, side, obj, off=(0, 0, 0)):
    p = hold_pt(ch, side); obj.location = (p[0] + off[0], p[1] + off[1], p[2] + off[2]); return p

# lighting presets
def L_int_night(f, focus, key=40, expo=1.0, fogd=0.02, rim=(-1.5, 1.6, 3.2)):
    flicker(f, T_IN)
    area(keyL, (0.4, -0.9, 2.6), focus, key, (1.0, 0.8, 0.58), 1.0)
    area(rimL, rim, focus, 35, (0.5, 0.65, 1.0), 1.5)
    look("night", fogd=fogd, expo=expo)
def L_ext_night(f, focus, key=25, expo=0.9, kind="night"):
    area(keyL, (focus[0] + 2.5, focus[1] - 3.0, focus[2] + 3.5), focus, key * 2.6, (0.6, 0.72, 1.0), 3.0)      # moonlight key (r7: x2.6, faces were lost)
    area(rimL, (focus[0] - 2.0, focus[1] + 2.5, focus[2] + 2.0), focus, 45, (0.5, 0.65, 1.0), 2.0)
    look(kind, expo=expo + 0.2)
def L_crimson(f, focus, key=30, expo=1.0, fogd=0.03):
    flicker(f, T_IN, scale=0.7)
    area(keyL, (focus[0] + 0.9, focus[1] - 1.3, focus[2] + 1.0), focus, key * 2.2, (1.0, 0.72, 0.62), 1.2)    # r7: faces must read through the red
    area(rimL, (-2.2, 1.4, 2.8), focus, 90, (1.0, 0.15, 0.08), 1.6)
    look("crimson", fogd=fogd * 0.5, expo=expo + 0.4)

# =============================== HOOK ===============================
def s02(f, a, b):   # the door knob trembles in cold slit light. silence.
    k = f - a; u = tt(k, 0, b - a)
    tr = 0.5 + 0.5 * math.sin(k * 0.21)
    KNOB.rotation_euler = (0, R(5 * math.sin(k * 2.3) * tr), 0)
    DOOR.location = (0.004 * math.sin(k * 3.1) * tr, -2.5, 0)
    kn = (0.36, -2.36, 1.0)
    setcam(f, (lerp(0.02, 0.06, u), lerp(-1.62, -1.75, u), 1.12), (0.36, -2.4, 0.99), 50, focus=kn, fstop=2.0)
    sp = (0.15, -1.25, 1.65); SPOT.location = sp; SPOT.rotation_euler = look_euler(sp, kn); SPOT.data.energy = 30; SPOT.data.color = (0.5, 0.68, 1.0)
    area(rimL, (-0.6, -1.4, 2.0), kn, 10, (0.4, 0.55, 1.0), 0.8)
    look("night", fogd=0.01, expo=1.2)
    if int(k) % 22 < 12: debris(f, a + 22 * (int(k) // 22), (0.0, -2.3, 2.05), n=4, seed=int(k) // 22, speed=0.1, mat=M["dark"], dirv=(0, 1, 0))
    for o in DEBRIS[:4]: o.scale = tuple(v * 0.12 for v in o.scale)
    motes(f, kn, (0.4, 0.3, 0.4), n=12, seed=2, mat=M["mote"], size=0.35, drift=0.002)
    PROJ_EXTRA["knob"] = kn

KNOCKS3 = (8, 20, 32)
def s03(f, a, b):   # TOK. TOK. TOK. the door jumps in its frame, Mila (soft, foreground) flinches on each, black, title.
    k = f - a
    hit = max([math.exp(-max(0, k - t) / 3.0) if k >= t else 0 for t in KNOCKS3])
    DOOR.location = (0, -2.5 + 0.025 * hit, 0)
    mp = (0.35, -0.9, 0)
    setp(mila, mp, 180 + 8, scale=MILA_S, hip=(4 * hit, 0, 0), head=(-6 * hit, 0, 4), armL=(20 + 30 * hit, 0, 12), armR=(20 + 30 * hit, 0, -12))
    face(mila, f, look=(0, 0), open_=1.0 - 0.5 * hit, brow=(0.8, 14), mouth="o", blink=False)
    c = (0.62, 0.15, 1.42)
    setcam(f, c, (0.0, -2.4, 1.2), 32, focus=(0, -2.4, 1.2), fstop=2.8, shake=0.025 * hit)
    flicker(f, T_IN, scale=0.5)
    sp = (1.3, -1.0, 1.6); SPOT.location = sp; SPOT.rotation_euler = look_euler(sp, (0, -2.4, 1.2)); SPOT.data.energy = 40; SPOT.data.color = (0.5, 0.68, 1.0)
    area(rimL, (-1.0, -0.4, 2.6), eyes_of(mila), 6, (0.45, 0.6, 1.0), 1.0)
    look("night", fogd=0.012, expo=0.85)
    for t in KNOCKS3:
        if t <= k < t + 20: debris(f, a + t, (0.0, -2.3, 2.05), n=5, seed=t, speed=0.2, mat=M["dark"], dirv=(0, 1, 0))
    for o in DEBRIS[:5]: o.scale = tuple(v * 0.15 for v in o.scale)
    GRADE["g"]["fade"] = smooth(tt(k, 40, 46)); GRADE["g"]["title"] = smooth(tt(k, 48, 54))

# =============================== ACT 1: Mila's version (sunset) ===============================
def s04(f, a, b):   # aerial crane down onto the little house at the forest edge; Mila walks up the path with the last torch
    k = f - a; u = smooth(tt(k, 0, b - a))
    c = (lerp(15, 9.5, u), lerp(-24, -15.5, u), lerp(17, 7.5, u))
    setcam(f, c, (0, lerp(-1, -4, u), lerp(2.5, 1.8, u)), 30)
    w, bz = walk(k, 0.34, 26, 22)
    mp, hd = along([(0.0, -13.0, 0), (0.0, -7.2, 0), (1.1, -6.1, 0)], tt(k, 0, 120))
    setp(mila, (mp[0], mp[1], bz), hd, scale=MILA_S, hip=breathe(f, mila), **w)
    setarm(mila, "R", (50, 0, -8)); grip(mila, "R", T_HAND, (0, 0, -0.05)); flicker(f, T_HANDD, on=True)
    flicker(f, T_POSTS[1], on=False)
    face(mila, f, look=jit(f, mila), mouth="smile")
    look("sunset"); sun_dir(285, 7)
    motes(f, (1.0, -8.0, 2.5), (8, 6, 2.0), n=40, seed=4, mat=M["mote"], size=1.2)

def s07(f, a, b):   # CU of the empty socket; focus racks to the back window: something green moves between the trees
    k = f - a; u = tt(k, 0, b - a)
    c = (lerp(0.34, 0.3, u), lerp(1.8, 1.76, u), 1.86)
    gp, hd = along([(-8.2, -5.6, 0), (-7.6, -3.6, 0)], tt(k, 10, 88))
    w, bz = walk(k, 0.3, 20, 16)
    setp(groan, (gp[0], gp[1], bz), hd - 50, scale=GROAN_S, hip=(-30, 0, 0), head=(16, 0, 35), **w)
    face(groan, f, look=(0.4, 0), mouth="n")
    rack = smooth(tt(k, 26, 44))
    far = eyes_of(groan)
    fd = L3(SOCKET, far, rack)
    setcam(f, c, L3(SOCKET, (-3.0, -0.55, 1.55), 0.3), 40, focus=fd, fstop=2.0)
    LRING.hide_render = False; LAN_L.data.energy = 2.0; LAN_L.data.color = (0.45, 0.8, 1.0)
    flicker(f, T_IN, scale=0.6)
    area(keyL, (-1.6, -0.6, 2.4), SOCKET, 20, (1.0, 0.7, 0.45), 1.2)
    look("sunset", fogd=0.03, expo=0.6); sun_dir(250, 8)
    motes(f, (-0.3, 1.2, 1.8), (0.8, 0.8, 0.5), n=20, seed=7, mat=M["mote"], size=0.4, drift=0.002)
    PROJ_EXTRA["groan_far"] = far; PROJ_EXTRA["socket"] = SOCKET

def s08(f, a, b):   # Mila yanks the curtain shut, fast, then squints back over her shoulder
    k = f - a; u = tt(k, 0, b - a)
    mp = (0.75, 1.3, 0)
    yank = smooth(tt(k, 12, 18))
    lk, hd = track(k, [(0, (0.0, 0.1)), (4, (0.6, 0.0)), (30, (-0.5, -0.1))], lag=7)
    setp(mila, mp, lerp(10, -10, yank) + hd[1] * 0.5, scale=MILA_S, hip=(lerp(-6, 8, yank), 0, lerp(-10, 12, yank)), head=(hd[0], 0, hd[1] * 0.6),
         armR=(lerp(95, 70, yank), 0, lerp(-20, 30, yank)), armL=(10, 0, 8))
    CURTAIN.location = L3(CURT_OPEN, CURT_SHUT, yank); CURTAIN.scale = (lerp(0.3, 1, yank), 1, 1)
    face(mila, f, look=lk, open_=0.65 if k > 26 else 1.0, brow=(-0.3, -12) if k > 26 else (0.5, 6), mouth="grit" if k > 26 else "n")
    c = (lerp(1.98, 1.92, u), lerp(1.8, 1.75, u), 1.5)
    setcam(f, c, (0.75, 1.45, 1.5), 30, focus=eyes_of(mila), fstop=2.8, shake=0.015 * math.exp(-max(0, k - 18) / 4.0) if k > 18 else 0)
    flicker(f, T_IN, scale=0.6)
    area(keyL, (-0.5, 0.0, 2.4), eyes_of(mila), 28, (1.0, 0.72, 0.5), 1.2)
    area(rimL, (1.2, 2.3, 2.2), eyes_of(mila), 40 * (1 - yank) + 8, (1.0, 0.55, 0.25), 1.0)
    look("sunset", fogd=0.03, expo=0.75); sun_dir(250, 6)

# =============================== ACT 1: night (cold blue) ===============================
KN9 = (14, 24, 34)
def s09(f, a, b):   # night inside: Mila tinkers at the lantern; TOK TOK TOK; her eyes go to the door first, head follows, then she freezes
    k = f - a; u = tt(k, 0, b - a)
    mp = (0.22, 1.0, 0)
    lk, hd = track(k, [(0, (0.1, 0.4)), (16, (-0.85, -0.1))], lag=9, hgain=40)
    tinker = 1.0 - smooth(tt(k, 14, 20))
    setp(mila, mp, 90 + hd[1] * 0.4, scale=MILA_S, hip=breathe(f, mila, 0.6), head=(hd[0] + 10 * tinker, 0, hd[1] * 0.7),
         armR=(70 + 8 * math.sin(k * 0.9) * tinker, 0, -12), armL=(55, 0, 10))
    face(mila, f, look=lk, open_=1.0, brow=(0.9 * (1 - tinker), 12 * (1 - tinker)), mouth="o" if k > 22 else "n")
    c = (lerp(-0.55, -0.42, u), lerp(-0.85, -0.72, u), 1.35)
    setcam(f, c, L3(eyes_of(mila), (0.0, -2.4, 1.3), 0.12), 30, focus=eyes_of(mila), fstop=2.8)
    LRING.hide_render = False; LAN_L.data.energy = 1.5; LAN_L.data.color = (0.45, 0.8, 1.0)
    L_int_night(f, eyes_of(mila), key=35, expo=1.0)
    motes(f, (0, 0, 1.6), (1.5, 1.2, 0.6), n=16, seed=9, mat=M["mote"], size=0.35)

def s11(f, a, b):   # she spins away from the peephole, short scream, back flat against the door
    k = f - a; u = tt(k, 0, b - a)
    spin = smooth(tt(k, 2, 9))
    mp = (0.0, -2.05, 0)
    setp(mila, mp, lerp(180, 0, spin), scale=MILA_S, hip=(lerp(-6, 10, spin), 0, 0), head=(lerp(4, 10, spin), 0, 6 * math.sin(k * 0.7) * spin * math.exp(-k / 30)),
         armL=(lerp(20, -10, spin), 0, lerp(10, 50, spin)), armR=(lerp(20, -10, spin), 0, lerp(-10, -50, spin)))
    scr = 6 <= k <= 26
    face(mila, f, look=addv((0.0, 0.15), jit(f, mila, 0.3, 6)), open_=1.0, brow=(1.2, 18), mouth="scream" if scr else "wobble", blink=False)
    e = eyes_of(mila)
    setcam(f, (lerp(0.3, 0.2, u), lerp(-0.55, -0.85, u), 1.4), (e[0], e[1], e[2] - 0.1), 35, focus=e, fstop=2.8,
           shake=0.035 * math.exp(-max(0, k - 6) / 6.0) if k > 6 else 0)
    L_int_night(f, e, key=45)

def board_swing(k, hits, up=150, down=60):
    """hammer arm angle: wind up then strike on each hit frame"""
    v = up
    for t in hits:
        if t - 7 <= k < t: v = lerp(up, down, smooth(tt(k, t - 3, t)))
        elif t <= k < t + 4: v = down + 15 * (k - t) / 4.0
    return v

def s12(f, a, b):   # montage 1: CU, hammer on the door boards (4 bangs), dust
    k = f - a; u = tt(k, 0, b - a)
    mp = (0.38, -1.75, 0)
    hits = (12, 24, 38, 50)
    arm = board_swing(k, hits)
    setp(mila, mp, 200, scale=MILA_S, hip=(8, 0, 0), head=(6, 0, 0), armR=(arm, 0, 10), armL=(70, 0, -20))
    grip(mila, "R", HAMMER); HAMMER.rotation_euler = (R(arm - 180), 0, R(200))
    face(mila, f, look=(0.2, -0.2), open_=0.7, brow=(-0.5, -18), mouth="grit")
    sh = max([math.exp(-(k - t) / 2.5) if k >= t else 0 for t in hits])
    setcam(f, (lerp(1.6, 1.5, u), lerp(-1.6, -1.7, u), 1.5), (0.15, -2.1, 1.38), 26, focus=eyes_of(mila), fstop=3.2, shake=0.02 * sh)
    L_int_night(f, (0, -2.3, 1.2), key=45)
    for t in hits:
        if t <= k < t + 14: debris(f, a + t, (0.0, -2.3, 1.0), n=4, seed=t, speed=0.6, mat=M["oak"], dirv=(0, 1, 0))
    for o in DEBRIS[:4]: o.scale = tuple(v * 0.2 for v in o.scale)

def s13(f, a, b):   # montage 2: boards slapped across the front window, X; she glances back over her shoulder
    k = f - a; u = tt(k, 0, b - a)
    mp = (-1.75, -1.35, 0)
    lk, hd = track(k, [(0, (0.0, 0.2)), (42, (-0.9, 0.0))], lag=6, hgain=45)
    reach = max(math.sin(math.pi * tt(k, 4, 16)), math.sin(math.pi * tt(k, 28, 40)))
    setp(mila, mp, 175 + hd[1] * 0.3, scale=MILA_S, hip=(4, 0, 0), head=(hd[0], 0, hd[1]), armL=(80 + 40 * reach, 0, 5), armR=(80 + 40 * reach, 0, -5))
    face(mila, f, look=lk, open_=0.8, brow=(-0.2, -14), mouth="grit")
    c = (lerp(-0.95, -1.0, u), lerp(-1.85, -1.82, u), 1.6)
    setcam(f, c, (-1.85, -1.25, 1.45), 26, focus=eyes_of(mila), fstop=3.2)
    L_int_night(f, eyes_of(mila), key=40)

def s14(f, a, b):   # montage 3: she shoves the heavy chest against the door
    k = f - a; u = tt(k, 0, b - a)
    h = CHEST_HOME0[0]; mv_ = smooth(tt(k, 8, 44))
    cpos = (lerp(h[0], CHEST_DOOR[0], mv_), lerp(h[1], CHEST_DOOR[1], mv_))
    d = norm([CHEST_DOOR[0] - h[0], CHEST_DOOR[1] - h[1], 0])
    mp = (cpos[0] - d[0] * 0.75, cpos[1] - d[1] * 0.75, 0)
    w, bz = walk(k, 0.3, 22 * (1 if 8 < k < 44 else 0), 0)
    setp(mila, (mp[0], mp[1], bz), heading(h, CHEST_DOOR), scale=MILA_S, hip=(28, 0, 0), head=(-18, 0, 0), armL=(80, 0, 0), armR=(80, 0, 0), legL=w["legL"], legR=w["legR"])
    face(mila, f, look=(0, 0.3), open_=0.5, brow=(-0.4, -10), mouth="grit" if k < 46 else "sigh")
    c = (lerp(2.25, 2.15, u), lerp(-1.75, -1.7, u), 0.8)
    setcam(f, c, L3((cpos[0], cpos[1], 0.6), eyes_of(mila), 0.6), 22, focus=eyes_of(mila), fstop=4.0, shake=0.008 if 8 < k < 44 else 0)
    L_int_night(f, eyes_of(mila), key=45)
    if 8 < k < 44: debris(f, a + 8 + 6 * ((k - 8) // 6), (cpos[0], cpos[1] + 0.3, 0.05), n=3, seed=int(k) // 6, speed=0.4, mat=M["oak"], dirv=(0, 0, 0))
    for o in DEBRIS[:3]: o.scale = tuple(v * 0.12 for v in o.scale)

def s15(f, a, b):   # montage 4: low angle, on tiptoe, hammering boards over the back window
    k = f - a; u = tt(k, 0, b - a)
    mp = (1.0, 1.35, 0)
    hits = (14, 26, 38, 50)
    arm = board_swing(k, hits, 170, 120)
    tip = 0.04 * (1 + math.sin(k * 0.3))
    setp(mila, (mp[0], mp[1], tip), 0, scale=MILA_S, hip=(-6, 0, 0), head=(-14, 0, 0), armR=(arm, 0, -10), armL=(130, 0, 10))
    grip(mila, "R", HAMMER); HAMMER.rotation_euler = (R(arm), 0, 0)
    face(mila, f, look=(0, 0.6), open_=0.8, brow=(-0.3, -16), mouth="grit")
    sh = max([math.exp(-(k - t) / 2.5) if k >= t else 0 for t in hits])
    c = (lerp(-0.35, -0.15, u), 1.72, 0.4)
    setcam(f, c, (1.0, 1.9, 1.85), 22, focus=eyes_of(mila), fstop=4.0, shake=0.015 * sh)
    L_int_night(f, eyes_of(mila), key=40)

def s16(f, a, b):   # montage 5: last board on the right window, dutch; she steps back, dusts her hands, nods
    k = f - a; u = tt(k, 0, b - a)
    step = smooth(tt(k, 20, 30))
    mp = (2.0, lerp(-1.4, -0.9, step), 0)
    dust = math.sin(k * 1.4) * (1 if 30 < k < 46 else 0)
    setp(mila, mp, 180, scale=MILA_S, hip=breathe(f, mila), head=(lerp(0, 8, step) + (6 * math.sin(math.pi * tt(k, 46, 56))), 0, 0),
         armL=(lerp(100, 40, step) + 10 * dust, 0, 20), armR=(lerp(100, 40, step) - 10 * dust, 0, -20))
    face(mila, f, look=(0.0, 0.1), open_=1.0, brow=(0.3, 4), mouth="smile" if k > 40 else "grit")
    c = (lerp(1.05, 1.15, u), lerp(-1.85, -1.82, u), 1.45)
    setcam(f, c, (2.0, -1.0, 1.45), 26, roll=10, focus=eyes_of(mila), fstop=3.2)
    L_int_night(f, eyes_of(mila), key=40)

def s17(f, a, b):   # silence. back against the boarded door, a long relieved sigh; slow push-in
    k = f - a; u = tt(k, 0, b - a)
    mp = (0.8, -1.82, 0)
    sigh = math.sin(math.pi * tt(k, 14, 62))
    setp(mila, mp, 0, scale=MILA_S, hip=(lerp(4, -8, sigh), 0, 0), head=(-10 * sigh + 6, 0, 3), armL=(-8, 0, 14 + 5 * sigh), armR=(-8, 0, -14 - 5 * sigh))
    face(mila, f, look=addv((0, 0.2 - 0.4 * sigh), jit(f, mila, 0.1)), open_=1.0 - 0.9 * sigh, brow=(0.3, 12), mouth="sigh" if sigh > 0.3 else "smile")
    e = eyes_of(mila)
    setcam(f, (e[0] + 0.15, e[1] + lerp(1.9, 1.5, u), e[2] - 0.05), (e[0], e[1], e[2] - 0.12), 45, focus=e, fstop=2.2)
    L_int_night(f, e, key=30, expo=0.95)

KN18 = (14, 22, 30)
def s18(f, a, b):   # THUMP from the ceiling; dust; eyes snap up first, head follows. low-angle CU
    k = f - a; u = tt(k, 0, b - a)
    mp = (0.8, -1.8, 0)
    lk, hd = track(k, [(0, (0.0, 0.0)), (16, (0.0, 1.0)), (44, (0.5, 0.9)), (54, (-0.5, 0.9))], lag=10, hgain=30, pgain=26)
    hit = max([math.exp(-(k - t) / 3.0) if k >= t else 0 for t in KN18])
    setp(mila, mp, 0, scale=MILA_S, hip=(-4 - 3 * hit, 0, 0), head=(hd[0], 0, hd[1]), armL=(20, 0, 30 + 10 * hit), armR=(20, 0, -30 - 10 * hit))
    face(mila, f, look=lk, open_=1.0, brow=(1.0, 16), mouth="o", blink=False)
    e = eyes_of(mila)
    setcam(f, (e[0] - 0.15, e[1] + lerp(0.75, 0.62, u), e[2] - 0.42), (e[0], e[1], e[2] + 0.05), 40, focus=e, fstop=2.4, shake=0.012 * hit)
    for t in KN18:
        if t <= k < t + 30: debris(f, a + t, (e[0] + 0.3 * (t % 3 - 1), e[1] + 0.3, 3.85), n=5, seed=t, speed=0.15, mat=M["dark"], dirv=(0, 0, 0))
    for o in DEBRIS[:5]: o.scale = tuple(v * 0.12 for v in o.scale)
    L_int_night(f, e, key=38)

def s19(f, a, b):   # over her shoulder through the window: the near torch outside dies in a puff of smoke
    k = f - a; u = tt(k, 0, b - a)
    mp = (2.15, -1.5, 0)
    lk, hd = track(k, [(0, (0.0, 0.0)), (42, (0.2, -0.1)), (60, (-0.3, 0.0))], lag=8)
    setp(mila, mp, 200 + hd[1] * 0.5, scale=MILA_S, hip=breathe(f, mila), head=(hd[0], 0, hd[1] * 0.5), armL=(50, 0, 10), armR=(50, 0, -10))
    face(mila, f, look=lk, open_=0.8 if k > 44 else 1.0, brow=(-0.4, -10) if k > 44 else (0.6, 10), mouth="n")
    c = (lerp(1.4, 1.48, u), lerp(-0.45, -0.55, u), 1.72)
    setcam(f, c, (2.0, -6.0, 1.2), 24, focus=T_POSTS[1]["top"] if k < 50 else eyes_of(mila), fstop=2.8)
    L_int_night(f, eyes_of(mila), key=18, expo=1.0)
    motes(f, (1.7, -6.0, 1.6), (0.6, 0.6, 0.4), n=8, seed=19, mat=M["ember"], size=0.3)

def s20(f, a, b):   # exterior wide: one by one the far torches go dark; something darker than the night slides between them
    k = f - a; u = tt(k, 0, b - a)
    c = (lerp(-7.5, -6.6, u), lerp(-13.0, -12.2, u), lerp(4.2, 3.8, u))
    setcam(f, c, (0.5, -5.5, 1.0), 26)
    sp, hd = along([(2.6, -10.5, 0), (-2.6, -9.0, 0), (-2.8, -6.2, 0)], tt(k, 0, b - a))
    shadow(f, sp, hd, scale=0.9, lean=0.4, eyes=0.35)
    L_ext_night(f, (0, -6, 1), key=20, expo=1.05)
    motes(f, (0, -8, 1.2), (4, 3, 0.8), n=20, seed=20, mat=M["firefly"], size=0.5)

def s21(f, a, b):   # her face at the window lit by the last torch; it dies; in the dark she scowls: "the zombie did this"
    k = f - a; u = tt(k, 0, b - a)
    mp = (2.0, -1.72, 0)
    dark = k >= 34
    lk, hd = track(k, [(0, (0.3, -0.1)), (26, (-0.4, -0.2)), (40, (0.0, 0.0))], lag=8)
    setp(mila, mp, 180 + hd[1] * 0.5, scale=MILA_S, hip=breathe(f, mila), head=(hd[0] + (4 if dark else 0), 0, hd[1] * 0.5), armL=(60, 0, 10), armR=(60, 0, -10))
    face(mila, f, look=lk, open_=0.55 if k > 44 else 1.0, brow=(-0.6, -22) if k > 44 else (0.7, 12), mouth="grit" if k > 50 else ("o" if dark else "n"))
    e = eyes_of(mila)
    c = (lerp(2.25, 2.18, u), lerp(-3.85, -3.65, u), 1.45)
    setcam(f, c, (e[0], e[1], e[2] - 0.05), 50, focus=e, fstop=2.0)
    area(keyL, (1.3, -2.9, 1.7), e, 0 if dark else 30, (1.0, 0.55, 0.22), 0.4)
    area(rimL, (2.9, -3.6, 2.6), e, 22 if not dark else 40, (0.45, 0.6, 1.0), 1.2)
    flicker(f, T_IN, scale=0.5)
    look("night", expo=1.1)

def s22(f, a, b):   # CRACK: the wall bulges, a block pops in, a green hand gropes through; Mila snatches the frying pan off the wall
    k = f - a; u = tt(k, 0, b - a)
    hole = (-3.0, -1.5, 1.5)
    bulge = smooth(tt(k, 4, 26))
    for o in HOLE_BLK:
        if k < 28: o.hide_render = False; o.location = (hole[0] + 0.04 * bulge + 0.02 * math.sin(k * 2.7) * bulge, hole[1], hole[2])
    if k >= 28: debris(f, a + 28, (-2.5, -1.5, 1.5), n=8, seed=22, speed=1.8, mat=M["oak"], dirv=(1, 0.1, 0))
    gp = (-3.8, -1.9, 0)
    setp(groan, gp, -90, scale=GROAN_S, hip=(-8, 0, 0), head=(-4, 0, 8))
    reach = smooth(tt(k, 28, 36))
    setarm(groan, "R", (87, 0, 10 * math.sin(k * 0.35) * reach)); setarm(groan, "L", (10, 0, 0))
    groan["armR"].scale = (1, 1, lerp(0.8, 1.9, reach)); groan["_armlenR"] = lerp(0.8, 1.9, reach)
    face(groan, f, look=(0.3, 0), mouth="n")
    grab = smooth(tt(k, 42, 50))
    mp = (lerp(0.2, -1.1, smooth(tt(k, 30, 46))), lerp(-0.5, -0.1, smooth(tt(k, 30, 46))), 0)
    lk, hd = track(k, [(0, (0.0, 0.0)), (8, (0.9, 0.0)), (40, (-0.5, 0.3))], lag=8, hgain=40)
    w, bz = walk(k, 0.6, 30 if 30 < k < 46 else 0, 20)
    setp(mila, (mp[0], mp[1], bz), heading(mp, (-2.4, -1.5)) + 30 * (1 - grab) + hd[1] * 0.4, scale=MILA_S, hip=(lerp(-8, 6, grab), 0, 0), head=(hd[0], 0, hd[1] * 0.6),
         armL=(30, 0, 20), legL=w["legL"], legR=w["legR"])
    if k < 44: setarm(mila, "R", aim(mila, "R", (-2.4, 1.0, 1.85)) if k > 36 else (20, 0, -10))
    else:
        setarm(mila, "R", (70, 0, -20)); p = grip(mila, "R", PAN, (0, 0, 0.3)); PAN.rotation_euler = (R(-20), 0, R(70)); PAN_WALL.location = HIDE
    face(mila, f, look=lk, open_=1.0, brow=(1.0, 18) if k < 40 else (-0.5, -18), mouth="scream" if 28 < k < 40 else ("grit" if k >= 40 else "o"), blink=False)
    if 0 < k < 28: CRACKS_ON(k / 28.0)
    c = (lerp(-2.15, -2.05, u), lerp(1.0, 0.9, u), 1.55)
    setcam(f, c, (-1.0, -1.15, 1.35), 26, focus=eyes_of(mila), fstop=4.0, shake=0.03 * math.exp(-max(0, k - 28) / 4) if k >= 28 else 0.004 * bulge)
    area(rimL, (-5.3, -1.7, 2.5), (-3.0, -1.5, 1.5), 90 * reach, (0.5, 0.65, 1.0), 1.5)
    L_int_night(f, eyes_of(mila), key=40)

def CRACKS_ON(p, hole=(-3.0, -1.5, 1.5)):
    hr = random.Random(23)
    for i, o in enumerate(CRACKS):
        ang = hr.uniform(0, 2 * math.pi); L_ = hr.uniform(0.25, 0.6) * p
        cy_, cz_ = hole[1] + 0.5 * math.cos(ang) / max(abs(math.cos(ang)), abs(math.sin(ang))), hole[2] + 0.5 * math.sin(ang) / max(abs(math.cos(ang)), abs(math.sin(ang)))
        o.location = (-2.49, cy_ + 0.5 * L_ * math.cos(ang), cz_ + 0.5 * L_ * math.sin(ang)); o.rotation_euler = (ang, 0, 0); o.scale = (1, max(0.01, L_) / 0.03, 1)

def s23(f, a, b):   # FRYING PAN (fix r7): camera low and close by the hole; pan tilted 3/4 above the green hand; Mila's face in 3/4; CLANG, yellow stars
    k = f - a
    hole = (-3.0, -1.5, 1.5)
    for o in TABLE: o.hide_render = True
    hit = 16
    gp = (-3.8, -1.9, 0)
    setp(groan, gp, -90, scale=GROAN_S, hip=(-8, 0, 0), head=(-4, 0, 8))
    droop = smooth(tt(k, hit, hit + 8))
    setarm(groan, "R", (lerp(87, 78, droop), 0, lerp(0, -6, droop) + (3 * math.sin(k * 0.8) if k < hit else 0)))
    groan["armR"].scale = (1, 1, 1.9); groan["_armlenR"] = 1.9
    setarm(groan, "L", (10, 0, 0))
    face(groan, f, look=(0.3, 0.0), open_=1.0, brow=(0.9, 18), mouth="o" if k >= hit else "n")
    hand = hold_pt(groan, "R")
    if k >= hit:
        sq = 1.0 - 0.35 * math.exp(-max(0, k - hit) / 4.0)
        groan["armR"].scale = (1.0 + 0.3 * (1 - sq), 1.0, 1.9 * (0.97 + 0.03 * sq))
    c = (-1.15, -1.9, 0.98)
    mp = (-1.55, -0.45, 0)
    sw = smooth(tt(k, hit - 6, hit)); rec = 0.08 * math.exp(-max(0, k - hit) / 3.0) if k >= hit else 0.0
    setp(mila, mp, angblend(heading(mp, hand), heading(mp, c), 0.25), scale=MILA_S, hip=(lerp(2, -10, sw), 0, lerp(6, -6, sw)), head=(2, 0, 14))
    pc = (hand[0] + 0.04, hand[1] + 0.02, hand[2] + lerp(0.75, 0.2, sw) + rec)
    sh = fk(mila, (0, 0, -3 * P))
    hdir = norm([pc[i] - sh[i] for i in range(3)])
    cdir = norm([c[i] - pc[i] for i in range(3)])
    nz = norm([0.55 * cdir[i] + (-0.85 if i == 2 else 0.0) for i in range(3)])      # steel bottom faces down onto the hand, tilted 3/4 to the lens
    Zw = [-v for v in nz]; dn = sum(Zw[i] * hdir[i] for i in range(3))
    Z = norm([Zw[i] - dn * hdir[i] for i in range(3)]); Y = hdir; X = cross(Y, Z)
    PAN.location = pc; PAN.rotation_euler = basis_euler(X, Y, Z); PAN.scale = (1.15, 1.15, 1.15)
    grip_ = tuple(pc[i] - hdir[i] * 0.8 for i in range(3))
    setarm(mila, "R", aim(mila, "R", grip_)); setarm(mila, "L", (-20, 0, 50))
    face(mila, f, look=(0.55, -0.45), open_=0.65, brow=(-0.3, -20), mouth="grit", blink=False)
    if k >= hit: stars(f, (hand[0] - 0.05, hand[1] - 0.05, hand[2] + 0.55), r=0.32)
    debris(f, hit - 12, (-2.55, -1.5, 1.5), n=6, seed=4, speed=1.6, mat=M["oak"], dirv=(1, 0.2, 0))
    for o in DEBRIS[:6]: o.scale = tuple(v * 0.6 for v in o.scale)
    CRACKS_ON(1.0)
    tgt = L3(hand, eyes_of(mila), 0.45)
    setcam(f, c, (tgt[0], tgt[1], tgt[2] + 0.1), 22, roll=-12, focus=L3(hand, eyes_of(mila), 0.4), fstop=5.6,
           shake=0.02 * math.exp(-max(0, k - hit) / 5.0) if k >= hit else 0)
    flicker(f, T_IN)
    area(keyL, (-0.4, -1.6, 2.1), eyes_of(mila), 45, (1.0, 0.82, 0.62), 1.0)
    area(SPOTA, (-1.2, -2.0, 1.9), pc, 30, (0.9, 0.92, 1.0), 0.5)                       # catch light on the steel pan face
    area(rimL, (-5.3, -1.7, 2.5), (-3.0, -1.5, 1.5), 90, (0.5, 0.65, 1.0), 1.5)
    look("night", fogd=0.02, expo=1.05)
    PROJ_EXTRA["hand"] = hand; PROJ_EXTRA["pan"] = pc

def s24(f, a, b):   # three seconds of nothing: pan up, limp hand, stars circling; she blinks twice; deadpan lock-off
    k = f - a; u = tt(k, 0, b - a)
    for o in TABLE: o.hide_render = True
    gp = (-3.8, -1.9, 0)
    setp(groan, gp, -90, scale=GROAN_S, hip=(-8, 0, 0), head=(-4, 0, 8))
    setarm(groan, "R", (76 + 2 * math.sin(k * 0.4) * (1 if k > 50 else 0), 0, -6)); groan["armR"].scale = (1, 1, 1.9); groan["_armlenR"] = 1.9
    setarm(groan, "L", (10, 0, 0)); face(groan, f, look=(0.3, 0), mouth="o")
    hand = hold_pt(groan, "R")
    mp = (-1.5, -0.45, 0)
    setp(mila, mp, heading(mp, hand) + 15, scale=MILA_S, hip=breathe(f, mila, 0.3), head=(4, 0, 0))
    setarm(mila, "R", (120, 0, -15)); grip(mila, "R", PAN, (0, 0, 0.32)); PAN.rotation_euler = (R(10), 0, R(80))
    setarm(mila, "L", (10, 0, 15))
    lk = (0.5, -0.4) if k < 60 else (lerp(0.5, -0.3, smooth(tt(k, 60, 64))), 0.0)
    bl = 1 if (30 <= k < 33 or 52 <= k < 55) else 0
    face(mila, f, look=lk, open_=0.0 if bl else 0.75, brow=(0.2, 0), mouth="n", blink=False)
    stars(f * 0.5, (hand[0], hand[1], hand[2] + 0.14), r=0.28 * (1 - 0.6 * u))
    CRACKS_ON(1.0)
    setcam(f, (lerp(0.95, 0.85, u), -1.25, 1.35), (-1.8, -1.05, 1.35), 30, focus=eyes_of(mila), fstop=5.6)
    area(rimL, (-5.3, -1.7, 2.5), (-3.0, -1.5, 1.5), 80, (0.5, 0.65, 1.0), 1.5)
    L_int_night(f, eyes_of(mila), key=38, rim=(-1.5, 1.6, 3.2))
    area(rimL, (-5.3, -1.7, 2.5), (-3.0, -1.5, 1.5), 80, (0.5, 0.65, 1.0), 1.5)

def leaper(f, k, p, act=1):
    """Groan mid-leap from the broken wall toward Mila, p 0..1"""
    x = lerp(-3.4, -1.0, p); z = 0.35 * math.sin(math.pi * min(1, p))
    setp(groan, (x, lerp(-1.0, -0.7, p), z), -90, scale=GROAN_S, hip=(lerp(-10, -35, smooth(p * 2)), 0, 0), head=(20, 0, 0),
         armL=(105, 0, -12), armR=(105, 0, 12), legL=55, legR=-25)
    if act == 1: face(groan, f, look=(0, 0), open_=1.0, brow=(-0.4, -14), mouth="open", blink=False)
    else: face(groan, f, look=(0.4, 0.2), open_=1.0, brow=(1.0, 20), mouth="open", blink=False)

def s25(f, a, b):   # the wall caves in: blocks tumble, moonlit dust; Groan stands in the gap, arms out; Mila stumbles back
    k = f - a; u = tt(k, 0, b - a)
    for o in TABLE: o.hide_render = True
    rise = smooth(tt(k, 14, 30))
    setp(groan, (-3.55, -1.0, 0), -90, scale=GROAN_S, hip=(-14, 0, 3 * math.sin(k * 0.2)), head=(6, 0, 0), armL=(lerp(20, 95, rise), 0, -10), armR=(lerp(20, 95, rise), 0, 10))
    face(groan, f, look=(0, 0), brow=(-0.3, -10), mouth="open" if k > 24 else "n", ps=0.7)
    back = smooth(tt(k, 10, 30))
    mp = (lerp(-1.0, -0.5, back), lerp(0.25, 0.4, back), 0)
    setp(mila, mp, heading(mp, (-3.5, -1.0)), scale=MILA_S, hip=(lerp(0, 14, back), 0, 0), head=(8, 0, 0), armL=(lerp(30, 80, back), 0, 20))
    setarm(mila, "R", (140, 0, -10)); grip(mila, "R", PAN, (0, 0, 0.3)); PAN.rotation_euler = (R(20), 0, R(80))
    face(mila, f, look=(0, 0.1), open_=1.0, brow=(1.2, 20), mouth="scream" if k > 12 else "o", blink=False)
    setcam(f, (lerp(0.8, 0.7, u), -1.75, 0.98), L3((-3.4, -1.0, 1.7), eyes_of(mila), 0.45), 20, focus=(-3.4, -1.0, 1.6), fstop=4.0,
           shake=0.035 * math.exp(-max(0, k - 8) / 6.0) if k >= 8 else 0)
    area(rimL, (-6.0, -1.0, 2.8), (-3.4, -1.0, 1.4), 220, (0.5, 0.65, 1.0), 2.5)
    L_int_night(f, eyes_of(mila), key=35, expo=1.0, fogd=0.03)
    area(rimL, (-6.0, -1.0, 2.8), (-3.4, -1.0, 1.4), 220, (0.5, 0.65, 1.0), 2.5)

def s26(f, a, b):   # SLOW MOTION: the leap. Groan flies at her out of the dust, mouth open; she screams, pan up
    k = f - a; u = tt(k, 0, b - a)
    for o in TABLE: o.hide_render = True
    leaper(f, k, 0.15 + 0.7 * u, act=1)
    mp = (-0.45, -0.3, 0)
    setp(mila, mp, heading(mp, (-3.0, -1.0)), scale=MILA_S, hip=(14, 0, 0), head=(10, 0, 0), armL=(80, 0, 25))
    setarm(mila, "R", (150, 0, -10)); grip(mila, "R", PAN, (0, 0, 0.3)); PAN.rotation_euler = (R(20), 0, R(80))
    face(mila, f, look=(0, 0.2), open_=1.0, brow=(1.2, 20), mouth="scream", blink=False)
    debris(a + 12 + k * 0.35, a, (-2.6, -1.0, 1.6), n=14, seed=26, speed=2.0, mat=M["oak"], dirv=(1, 0.1, 0))
    mid = L3(eyes_of(groan), eyes_of(mila), 0.5)
    c = (mid[0] + lerp(0.45, 0.38, u), -1.85, 0.95)
    setcam(f, c, (mid[0], mid[1], mid[2] - 0.05), 18, focus=eyes_of(groan), fstop=4.0)
    L_int_night(f, eyes_of(groan), key=35, fogd=0.03)
    area(rimL, (-6.0, -1.0, 2.8), (-2.4, -1.0, 1.4), 200, (0.5, 0.65, 1.0), 2.5)
    motes(a + k * 0.35, (-1.8, -0.8, 1.4), (1.2, 0.8, 0.8), n=30, seed=26, mat=M["mote"], size=0.5)

# =============================== ACT 2: Groan's version (green-gold) ===============================
def L_act2(f, focus, kind="act2", key=30, expo=None, fogd=None):
    area(keyL, (focus[0] + 1.8, focus[1] - 2.4, focus[2] + 1.6), focus, key, (1.0, 0.85, 0.55), 1.5)
    look(kind, expo=expo, fogd=fogd)

def s31(f, a, b):   # forest, golden afternoon: crane down to Groan fiddling shyly with a flower; peeks up, tiny smile
    k = f - a; u = smooth(tt(k, 0, 40)); v = tt(k, 0, b - a)
    gp = (-7.4, 1.0, 0)
    lk, hd = track(k, [(0, (0.0, -0.8)), (40, (0.5, 0.3)), (56, (0.0, -0.7))], lag=8)
    tw = math.sin(k * 0.25)
    setp(groan, gp, 195 + 6 * math.sin(k * 0.05), scale=GROAN_S, hip=(-12 + breathe(f, groan)[0], 0, 0), head=(hd[0] - 8, 0, hd[1] * 0.6 + 4 * math.sin(k * 0.1)),
         armL=(55 + 4 * tw, 0, -18), armR=(55 - 4 * tw, 0, 18))
    fl = L3(hold_pt(groan, "L"), hold_pt(groan, "R"), 0.5)
    FLOWER.location = (fl[0], fl[1] + 0.05, fl[2] - 0.2); FLOWER.rotation_euler = (R(-15), R(10 * tw), R(40 * tw))
    face(groan, f, look=lk, open_=0.9, brow=(0.6, 18), mouth="smile" if 44 < k < 60 else "n")
    e = eyes_of(groan)
    c = (lerp(-4.6, -6.6, u) + 0.1 * v, lerp(-3.8, -1.0, u), lerp(5.0, 1.85, u))
    setcam(f, c, (e[0], e[1], e[2] - lerp(1.0, 0.25, u)), lerp(24, 40, u), focus=e, fstop=2.8)
    L_act2(f, e)
    motes(f, (-7.0, 1.0, 1.6), (3, 3, 1.2), n=36, seed=31, mat=M["mote"], size=0.6)

def s33(f, a, b):   # forest edge: he looks from the crystal to Mila's glowing window -- the lantern! -- and understands. slow orbit to his face
    k = f - a; u = tt(k, 0, b - a)
    gp = (-5.2, 7.2, 0)
    win = (1.0, 2.5, 2.0)
    hw = heading(gp, win)
    lk, hd = track(k, [(0, (0.0, -0.6)), (30, (0.0, 0.2)), (62, (0.0, -0.6)), (74, (0.0, 0.2))], lag=8)
    setp(groan, gp, hw, scale=GROAN_S, hip=(-12, 0, 0), head=(hd[0], 0, 0), armL=(50, 0, -10), armR=(50, 0, 10))
    CRY["e"].location = L3(hold_pt(groan, "L"), hold_pt(groan, "R"), 0.5); CRY["L"].data.energy = 4
    real = smooth(tt(k, 76, 86))
    face(groan, f, look=lk, open_=1.0, brow=(lerp(0.3, 1.2, real), lerp(10, 20, real)), mouth="bigsmile" if real > 0.5 else "n", ps=lerp(1.0, 1.15, real))
    e = eyes_of(groan)
    ang = lerp(hw + 20, hw + 150, smooth(min(1.0, u * 1.5)))
    c = orbit((gp[0], gp[1]), 1.9, ang, 1.95)
    dw = norm([win[i] - e[i] for i in range(3)]); ww = smooth(min(1.0, u * 1.5))
    tgt = tuple(e[i] + dw[i] * 1.2 * (1 - ww) + (0, 0, -0.05)[i] for i in range(3))
    setcam(f, c, tgt, lerp(30, 40, u), focus=e, fstop=4.0)
    _gn = M["glass"].node_tree.nodes; _gn["EM"].inputs["Color"].default_value = (1.0, 0.62, 0.2, 1); _gn["EM"].inputs["Strength"].default_value = 2.0
    _gn["MIX"].inputs["Fac"].default_value = 0.6
    L_act2(f, e, kind="act2dusk", key=25)
    motes(f, (-4.0, 6.0, 1.4), (3, 3, 1.0), n=30, seed=33, mat=M["firefly"], size=0.6)
    PROJ_EXTRA["window"] = win

def s35(f, a, b):   # the Shadow slides toward Mila's house; Groan behind the bush trembles... then sets his brows, fists, and steps out
    k = f - a; u = tt(k, 0, b - a)
    sp, hd = along([(-6.4, 4.0, 0), (-4.6, 0.6, 0), (-3.6, -1.4, 0)], tt(k, 0, b - a))
    shadow(f, sp, hd, scale=1.0, lean=0.5, eyes=1.0)
    gp0 = (-7.7, 3.9, 0)
    dec = smooth(tt(k, 74, 90)); step = smooth(tt(k, 92, 112))
    gp = (lerp(gp0[0], -7.1, step), lerp(gp0[1], 3.2, step), 0)
    tr = 3 * math.sin(k * 2.1) * (1 - dec)
    lk, hd2 = track(k, [(0, (0.7, 0.0)), (60, (-0.6, 0.0)), (78, (0.6, 0.0))], lag=8, hgain=35)
    setp(groan, gp, heading(gp, sp) + 10 + hd2[1] * 0.3, scale=GROAN_S, hip=(lerp(-24, -8, dec), 0, tr), head=(hd2[0] + lerp(-8, 6, dec), 0, hd2[1] * 0.6),
         armL=(lerp(70, 20, dec), 0, lerp(-35, 8, dec)), armR=(lerp(70, 20, dec), 0, lerp(35, -8, dec)))
    CRY["e"].location = hold_pt(groan, "R"); CRY["L"].data.energy = 2.5
    face(groan, f, look=addv(lk, jit(f, groan, 0.25 * (1 - dec), 6)), open_=1.0, brow=(lerp(1.2, -0.3, dec), lerp(22, -12, dec)), mouth="wobble" if dec < 0.5 else "grit")
    e = eyes_of(groan)
    c0 = (-9.4, 5.9, 1.75); c1 = (e[0] - 0.9, e[1] - 1.5, e[2] - 0.1)
    pin = smooth(tt(k, 56, 80))
    setcam(f, L3(c0, c1, pin), L3((-4.5, 0.5, 1.2), e, pin), lerp(28, 42, pin), focus=L3(sp, e, pin), fstop=3.2)
    L_act2(f, e, kind="act2dusk", key=22)
    motes(f, (-6.0, 3.0, 1.2), (3, 3, 1.0), n=26, seed=35, mat=M["firefly"], size=0.6)
    PROJ_EXTRA["shadow"] = (sp[0], sp[1], 1.5)

def s36(f, a, b):   # night: he walks up the torch-lit path to her door, crystal in hand; tracking from behind, low
    k = f - a; u = tt(k, 0, b - a)
    gp, hd = along([(1.2, -11.0, 0), (0.0, -7.0, 0), (0.0, -4.4, 0)], u)
    w, bz = walk(k, 0.36, 26, 20)
    setp(groan, (gp[0], gp[1], bz), hd, scale=GROAN_S, hip=(-12, 0, 0), head=(4, 0, 4 * math.sin(k * 0.1)), legL=w["legL"], legR=w["legR"], armL=w["armL"], armR=(60, 0, 0))
    CRY["e"].location = hold_pt(groan, "R"); CRY["L"].data.energy = 4
    face(groan, f, look=jit(f, groan), mouth="smile")
    c = (gp[0] + 0.9, gp[1] - 2.6, 0.7)
    setcam(f, c, (gp[0] * 0.5, gp[1] + 3.0, 1.6), 26, focus=eyes_of(groan), fstop=4.0)
    L_ext_night(f, eyes_of(groan), key=18, expo=1.0, kind="act2night")
    motes(f, (0, -6, 1.2), (3, 3, 1.0), n=24, seed=36, mat=M["firefly"], size=0.5)

KN37 = (8, 20, 32)
def s37(f, a, b):   # CU profile: tok, tok, tok -- then he lifts the crystal up beside his face for her, beaming
    k = f - a; u = tt(k, 0, b - a)
    gp = (0.05, -3.55, 0)
    kn = max([math.sin(math.pi * tt(k, t - 4, t + 2)) for t in KN37])
    lift = smooth(tt(k, 38, 48))
    setp(groan, gp, 0, scale=GROAN_S, hip=(-14, 0, 0), head=(4, 0, 0), armL=(lerp(70 + 25 * kn, 20, lift), 0, -8), armR=(lerp(30, 115, lift), 0, lerp(0, 20, lift)))
    CRY["e"].location = hold_pt(groan, "R"); CRY["L"].data.energy = 6
    face(groan, f, look=(0.0, 0.1), open_=1.0, brow=(0.8, 16), mouth="bigsmile" if lift > 0.5 else "smile")
    e = eyes_of(groan)
    setcam(f, (lerp(1.05, 0.95, u), -3.15, 1.75), (0.02, -3.42, 1.82), 24, focus=e, fstop=2.8)
    L_ext_night(f, e, key=16, expo=1.0, kind="act2night")

def s38(f, a, b):   # side view: he holds the crystal up -- just below the little peephole. inside, the scream; he flinches, worried
    k = f - a; u = tt(k, 0, b - a)
    gp = (0.0, -3.98, 0)
    flinch = smooth(tt(k, 24, 30))
    setp(groan, gp, 0, scale=GROAN_S, hip=(lerp(-28, -12, flinch), 0, 0), head=(lerp(12, 0, flinch), 0, 0), armL=(30, 0, 10), armR=(lerp(115, 70, flinch), 0, 10))
    CRY["e"].location = hold_pt(groan, "R"); CRY["L"].data.energy = 8
    face(groan, f, look=(0.0, 0.2) if k < 24 else jit(f, groan, 0.4, 7), open_=1.0, brow=(lerp(0.5, 1.3, flinch), lerp(10, 24, flinch)), mouth="smile" if k < 24 else "wobble")
    setcam(f, (lerp(-2.3, -2.1, u), lerp(-4.6, -4.4, u), 1.35), (0.0, -3.2, 1.45), 32, focus=eyes_of(groan), fstop=3.2)
    L_ext_night(f, eyes_of(groan), key=16, expo=1.0, kind="act2night")
    PROJ_EXTRA["peep"] = (0, -2.58, 1.52); PROJ_EXTRA["crystal"] = tuple(CRY["e"].location)

def bonk_shot(f, a, b, gp, win, boards, t_hit, c, lens=38, roll=0.0, fall=False):
    k = f - a; u = tt(k, 0, b - a)
    jerk = max([math.exp(-(k - t) / 4.0) if k >= t else 0 for t in t_hit])
    hw = heading(gp, win)
    sit = smooth(tt(k, t_hit[-1] + 4, t_hit[-1] + 12)) if fall else 0
    setp(groan, (gp[0], gp[1] - 0.25 * sit, -0.55 * sit * GROAN_S), hw, scale=GROAN_S, hip=(-16 + 25 * jerk + 20 * sit, 0, 0), head=(10 + 15 * jerk, 0, 0),
         armL=(30 + 40 * sit, 0, 10), armR=(lerp(110, 60, jerk), 0, 10), legL=80 * sit, legR=75 * sit)
    CRY["e"].location = hold_pt(groan, "R"); CRY["L"].data.energy = 6
    face(groan, f, look=(0, 0.1), open_=0.15 if jerk > 0.5 else 1.0, brow=(0.9, 18), mouth="grit" if jerk > 0.3 else "smile")
    if jerk > 0.2: stars(f, fk(groan, (0, 0, 9 * P)), r=0.25)
    for i in boards: BOARDS[i].location, BOARDS[i].rotation_euler = BOARD_SPOT[i][0], BOARD_SPOT[i][1]
    setcam(f, c(u), (L3(win, eyes_of(groan), 0.5)), lens, roll=roll, focus=eyes_of(groan), fstop=3.2, shake=0.015 * jerk)
    L_ext_night(f, eyes_of(groan), key=45, expo=1.45, kind="act2night")
    area(SPOTA, L3(c(u), eyes_of(groan), 0.4), eyes_of(groan), 25, (0.8, 1.0, 0.85), 0.6)
    flicker(f, T_IN, scale=0.6)

def s39(f, a, b):
    bonk_shot(f, a, b, (-1.75, -3.5, 0), (-1.75, -2.5, 1.5), [i for i, t in ((2, a + 14), (3, a + 44)) if f >= t], (14, 44),
              lambda u: (lerp(-1.35, -1.45, u), lerp(-1.25, -1.35, u), 1.8), 30)
def s40(f, a, b):
    bonk_shot(f, a, b, (1.75, -3.5, 0), (1.75, -2.5, 1.5), [6] if f >= a + 12 else [], (12,),
              lambda u: (lerp(1.3, 1.4, u), lerp(-1.25, -1.35, u), 1.8), 30, roll=-9)
def s41(f, a, b):
    bonk_shot(f, a, b, (1.0, 3.4, 0), (1.0, 2.5, 2.0), [i for i, t in ((4, a + 22), (5, a + 46)) if f >= t], (22, 46),
              lambda u: (lerp(0.6, 0.7, u), lerp(1.2, 1.3, u), 1.7), 28, fall=True)

CHIM_TOP = (2.0, 1.5, 9.0)
def s42(f, a, b):   # crane up the back wall: Groan clambers onto the roof; the Shadow coils round the chimney top
    k = f - a; u = smooth(tt(k, 0, b - a))
    climb = smooth(tt(k, 0, 40))
    gp = (0.6, lerp(3.4, 2.4, climb), lerp(0.0, 6.0, climb))
    w, bz = walk(k, 0.5, 30, 40)
    setp(groan, (gp[0], gp[1], gp[2] + bz), 180, scale=GROAN_S, hip=(-20, 0, 0), head=(-10 + 20 * climb, 0, 0), armL=(lerp(150, 30, climb), 0, 0), armR=(lerp(150, 30, climb), 0, 0),
         legL=w["legL"], legR=w["legR"])
    CRY["e"].location = HIDE
    face(groan, f, look=(0, 0.6), mouth="grit")
    shadow(f, (CHIM_TOP[0], CHIM_TOP[1], CHIM_TOP[2] - 1.0), heading(CHIM_TOP, gp), scale=0.8, lean=0.3, eyes=1.0)
    c = (lerp(-3.5, -4.2, u), lerp(7.0, 8.5, u), lerp(2.0, 7.5, u))
    setcam(f, c, (1.0, 2.0, lerp(3.5, 7.0, u)), 26)
    L_ext_night(f, (1.0, 2.0, 6.5), key=60, expo=1.5, kind="act2night")

ST43 = (14, 22, 30)
def s43(f, a, b):   # on the roof: STOMP STOMP STOMP (= the knock Mila heard in the ceiling) as he swats at the Shadow
    k = f - a; u = tt(k, 0, b - a)
    st = max([math.sin(math.pi * tt(k, t - 6, t)) for t in ST43])
    gp = (lerp(0.2, 0.9, u), 2.2, 6.0)
    setp(groan, gp, -90 + 20 * math.sin(k * 0.3), scale=GROAN_S, hip=(-10, 0, 0), head=(-12, 0, 0), legL=60 * st, legR=0,
         armL=(140 + 30 * math.sin(k * 0.7), 0, -30), armR=(140 - 30 * math.sin(k * 0.7), 0, 30))
    face(groan, f, look=(0.3, 0.7), open_=1.0, brow=(-0.3, -14), mouth="grit")
    shadow(f, (CHIM_TOP[0], CHIM_TOP[1], CHIM_TOP[2] - 0.7), -90, scale=0.75, lean=0.6 * math.sin(k * 0.2), eyes=1.0)
    hitk = max([math.exp(-(k - t) / 3.0) if k >= t else 0 for t in ST43])
    c = (lerp(3.7, 3.5, u), lerp(3.7, 3.5, u), 6.9)
    setcam(f, c, (1.2, 2.0, 7.2), 24, focus=eyes_of(groan), fstop=4.0, shake=0.02 * hitk)
    L_ext_night(f, eyes_of(groan), key=55, expo=1.5, kind="act2night")

def s44(f, a, b):   # the Shadow lets go of the chimney; he grins -- then slips, slides down the roof steps and hangs off the eave
    k = f - a; u = tt(k, 0, b - a)
    sl = smooth(tt(k, 30, 46))
    gp = (1.0, lerp(2.2, 3.55, sl), lerp(6.0, 3.0, sl))
    hang = sl > 0.95
    setp(groan, gp, 0 if not hang else 180, scale=GROAN_S, hip=(lerp(-8, 30, sl), 0, 0), head=(0, 0, 0),
         armL=(lerp(30, 170, sl), 0, -10), armR=(lerp(30, 170, sl), 0, 10), legL=lerp(0, 40, sl), legR=lerp(0, -20, sl))
    face(groan, f, look=(0, 0), open_=1.0, brow=(1.2, 20) if k > 30 else (0.3, 8), mouth="open" if k > 30 else "bigsmile")
    shadow(f, (lerp(2.0, 5.0, tt(k, 0, 40)), lerp(1.5, 0.5, tt(k, 0, 40)), lerp(8.2, 6.0, tt(k, 0, 40))), -60, scale=0.7, lean=0.8, eyes=1.0)
    c = (lerp(-2.2, -2.6, u), lerp(8.6, 9.2, u), lerp(5.0, 4.3, u))
    setcam(f, c, (1.0, 3.0, lerp(5.6, 4.2, sl)), 30, focus=eyes_of(groan), fstop=4.0, shake=0.02 if 30 < k < 50 else 0)
    L_ext_night(f, eyes_of(groan), key=55, expo=1.5, kind="act2night")

def torch_chase(f, a, b, td, path, t_eat, c, lens, shadow_at, dive=False):
    k = f - a; u = tt(k, 0, b - a)
    gp, hd = along(path, tt(k, 0, t_eat + 6))
    run = k < t_eat + 6
    w, bz = runp(k)
    late = smooth(tt(k, t_eat + 6, t_eat + 16))
    if run: setp(groan, (gp[0], gp[1], bz), hd, scale=GROAN_S, hip=(-25, 0, 0), head=(10, 0, 0), **w)
    else: setp(groan, (gp[0], gp[1], (-0.9 * late * GROAN_S) if dive else 0), hd, scale=GROAN_S, hip=(lerp(-25, -80 if dive else -30, late), 0, 0),
               head=(20, 0, 0), armL=(lerp(120, 170 if dive else 40, late), 0, 0), armR=(lerp(120, 170 if dive else 40, late), 0, 0))
    face(groan, f, look=(0, 0.2), open_=1.0, brow=(1.0, 20) if not run else (-0.2, -8), mouth="open" if run else "wobble")
    tp = td["top"]
    sp = shadow_at
    shadow(f, sp, heading(sp, tp), scale=1.0, lean=0.2, eyes=1.0, mouth=0.7 if k < t_eat else 0.0)
    if k < t_eat:
        mouthp = L3(sp, tp, 0.22); mouthp = (mouthp[0], mouthp[1], 1.55)
        stream(f, (tp[0], tp[1], tp[2] + 0.1), mouthp, n=12, phase_speed=0.06, curve=0.15)
        flicker(f, td, scale=lerp(1.0, 0.3, tt(k, 0, t_eat)))
    setcam(f, c(u, gp), (L3(gp, sp, 0.5)[0], L3(gp, sp, 0.5)[1], 1.2), lens, focus=eyes_of(groan), fstop=4.0)
    L_ext_night(f, eyes_of(groan), key=20, expo=1.05, kind="act2night")

def s45(f, a, b):
    torch_chase(f, a, b, T_POSTS[1], [(-2.8, -2.0, 0), (-0.6, -4.4, 0), (1.0, -5.5, 0)], 50,
                lambda u, gp: (lerp(-3.2, -1.0, u), lerp(-7.6, -8.6, u), 1.3), 26, (2.25, -6.45, 0))
def s46(f, a, b):
    torch_chase(f, a, b, T_POSTS[0], [(1.0, -5.5, 0), (-0.8, -6.3, 0)], 44,
                lambda u, gp: (gp[0] + 1.6, gp[1] - 2.6, 0.45), 22, (-2.2, -6.5, 0), dive=True)
def s47(f, a, b):   # the wall torch at her window: it goes out right in front of his face; dark; he sags
    k = f - a; u = tt(k, 0, b - a)
    td = T_WALL_R; tp = td["top"]
    gp = (2.0, -4.1, 0)
    sag = smooth(tt(k, 46, 66))
    setp(groan, gp, heading(gp, tp), scale=GROAN_S, hip=(lerp(-14, 10, sag), 0, 0), head=(lerp(8, -14, sag), 0, 0), armL=(lerp(110, 10, sag), 0, -10), armR=(lerp(110, 10, sag), 0, 10))
    face(groan, f, look=(0.0, 0.3) if k < 46 else (0, -0.6), open_=1.0 - 0.4 * sag, brow=(1.0, 20), mouth="o" if k < 46 else "wobble")
    sp = (1.15, -4.0, 0)
    shadow(f, sp, heading(sp, tp), scale=0.9, lean=0.2, eyes=1.0, mouth=0.7 if k < 40 else 0)
    if k < 40:
        stream(f, (tp[0], tp[1], tp[2] + 0.05), (sp[0], sp[1], 1.45), n=10, phase_speed=0.07, curve=0.1); flicker(f, td, scale=lerp(1, 0.3, tt(k, 0, 40)))
    e = eyes_of(groan)
    setcam(f, (lerp(0.25, 0.35, u), lerp(-4.75, -4.65, u), 1.75), (lerp(tp[0], e[0], 0.6), lerp(tp[1], e[1], 0.6), e[2] - 0.1), 34, focus=e, fstop=2.8)
    L_ext_night(f, e, key=12, expo=1.05, kind="act2night")

def s49(f, a, b):   # decision: he stands, looks at the crystal, and pushes his hand through her wall to give it to her
    k = f - a; u = tt(k, 0, b - a)
    gp = (-3.8, -1.9, 0)
    st = smooth(tt(k, 0, 16)); push = smooth(tt(k, 30, 46))
    setp(groan, gp, -90, scale=GROAN_S, hip=(lerp(-30, -8, st), 0, 0), head=(lerp(-14, 0, st), 0, 8))
    setarm(groan, "R", (lerp(60, 87, push), 0, 0)); groan["armR"].scale = (1, 1, lerp(1.0, 1.9, push)); groan["_armlenR"] = lerp(1.0, 1.9, push)
    setarm(groan, "L", (20, 0, 0))
    CRY["e"].location = hold_pt(groan, "R"); CRY["L"].data.energy = 5
    lk, hd = track(k, [(0, (0.0, -0.6)), (16, (0.0, 0.0))], lag=6)
    face(groan, f, look=lk, open_=1.0, brow=(0.2, 6) if k > 20 else (0.8, 20), mouth="grit" if 24 < k < 50 else "n")
    hole = (-3.0, -1.5, 1.5)
    for o in HOLE_BLK:
        if k < 40: o.hide_render = False; o.location = (hole[0] + 0.03 * push, hole[1], hole[2])
    c = (lerp(-4.2, -4.05, u), lerp(1.0, 0.8, u), 1.9)
    setcam(f, c, (-3.5, -1.7, 1.5), 30, focus=eyes_of(groan), fstop=3.2)
    L_ext_night(f, eyes_of(groan), key=14, expo=1.1, kind="act2night")

def s50(f, a, b):   # from outside: CLANG -- his head snaps, eyes cross, yellow stars circle; a hurt little grunt
    k = f - a; u = tt(k, 0, b - a)
    gp = (-3.8, -1.9, 0); hit = 20
    j = math.exp(-max(0, k - hit) / 5.0) if k >= hit else 0
    setp(groan, gp, -90, scale=GROAN_S, hip=(-8 + 10 * j, 0, 0), head=(-4 + 14 * j, 0, 8 + 10 * math.sin(k * 0.5) * (1 if k > hit else 0)))
    setarm(groan, "R", (87, 0, 0)); groan["armR"].scale = (1, 1, 1.9); groan["_armlenR"] = 1.9; setarm(groan, "L", (20 + 40 * j, 0, 0))
    cross_ = k > hit
    face(groan, f, look=(0.3, 0) if not cross_ else (0.0, 0.0), open_=1.0, brow=(0.9, 20), mouth="o" if cross_ else "smile", ps=0.7 if cross_ else 1.0)
    if cross_:
        F = groan["F"]
        for i_, sx in enumerate((1, -1)): F["pup"][i_].location = (sx * F["ex"] - sx * 0.9 * (F["ew"] - F["pw"]) / 2, F["pup"][i_].location[1], F["pup"][i_].location[2])
        stars(f, fk(groan, (0, 0, 9 * P)), r=0.32)
    c = (lerp(-3.78, -3.72, u), lerp(0.35, 0.25, u), 1.95)
    setcam(f, c, eyes_of(groan), 40, roll=-10, focus=eyes_of(groan), fstop=2.8, shake=0.02 * j)
    L_ext_night(f, eyes_of(groan), key=14, expo=1.1, kind="act2night")

def s51(f, a, b):   # through the hole (his view): Mila stands with the pan -- and behind her the Shadow rises, eyes igniting. she doesn't see it
    k = f - a; u = tt(k, 0, b - a)
    mp = (-1.3, -0.95, 0)
    setp(mila, mp, heading(mp, (-3, -1.5)), scale=MILA_S, hip=breathe(f, mila), head=(0, 0, 0), armL=(10, 0, 15))
    setarm(mila, "R", (100, 0, -10)); grip(mila, "R", PAN, (0, 0, 0.3)); PAN.rotation_euler = (R(10), 0, R(80))
    face(mila, f, look=jit(f, mila, 0.2), open_=0.8, brow=(-0.3, -12), mouth="grit")
    rise = smooth(tt(k, 6, 50))
    shadow(f, (0.2, 0.0, lerp(-1.6, 0.0, rise)), heading((0.2, 0.0), mp), scale=1.25, lean=-0.2, eyes=smooth(tt(k, 40, 46)))
    SH_EYEL.data.energy = 5
    c = (lerp(-3.55, -3.4, u), -1.55, 1.52)
    setcam(f, c, (-1.0, -0.6, 1.5), 22, focus=eyes_of(mila), fstop=4.0)
    L_int_night(f, eyes_of(mila), key=30)
    PROJ_EXTRA["shadow"] = (0.2, 0.0, 1.8)

def s52(f, a, b):   # the same leap, seen from her other side: he is diving for the Shadow behind her, arms wide to shove her clear
    k = f - a; u = tt(k, 0, b - a)
    for o in TABLE: o.hide_render = True
    leaper(f, k, 0.1 + 0.65 * u, act=2)
    mp = (-0.45, -0.3, 0)
    setp(mila, mp, heading(mp, (-3.0, -1.0)), scale=MILA_S, hip=(14, 0, 0), head=(10, 0, 0), armL=(80, 0, 25))
    setarm(mila, "R", (150, 0, -10)); grip(mila, "R", PAN, (0, 0, 0.3)); PAN.rotation_euler = (R(20), 0, R(80))
    face(mila, f, look=(0, 0.2), open_=1.0, brow=(1.2, 20), mouth="scream", blink=False)
    shadow(f, (0.5, 0.2, 0), heading((0.5, 0.2), mp), scale=1.3, lean=-0.3, eyes=1.0, mouth=0.5)
    SH_EYEL.data.energy = 6
    c = (lerp(0.9, 1.1, u), lerp(-1.75, -1.8, u), 0.7)
    setcam(f, c, (-1.2, -0.3, 1.5), 20, focus=eyes_of(mila), fstop=4.0)
    L_crimson(f, eyes_of(mila), key=25, fogd=0.02)
    area(rimL, (-6.0, -1.0, 2.8), (-2.4, -1.0, 1.4), 160, (0.5, 0.65, 1.0), 2.5)

# =============================== CLIMAX (crimson fog) ===============================
SH_POS = (0.35, 0.25, 0)
def s53(f, a, b):   # both versions meet: Mila turns -- eyes first, then head, then body -- and sees the Shadow towering over her
    k = f - a; u = tt(k, 0, b - a)
    for o in TABLE: o.hide_render = True
    mp = (-1.0, -0.75, 0)
    lk, hd = track(k, [(0, (0.0, 0.0)), (10, (-0.9, 0.0)), (34, (0.0, 0.8))], lag=8, hgain=40)
    turn = smooth(tt(k, 18, 32))
    setp(mila, mp, lerp(heading(mp, (-3, -1)), heading(mp, SH_POS), turn) + hd[1] * 0.3 * (1 - turn), scale=MILA_S, hip=(lerp(0, 12, turn), 0, 0), head=(hd[0], 0, hd[1] * (1 - turn)),
         armL=(lerp(10, 60, turn), 0, 20), armR=(lerp(10, 60, turn), 0, -20))
    face(mila, f, look=lk, open_=1.0, brow=(lerp(0, 1.3, turn), lerp(0, 22, turn)), mouth="o" if turn > 0.5 else "n", blink=False)
    grow = smooth(tt(k, 30, 60))
    shadow(f, SH_POS, heading(SH_POS, mp), scale=lerp(1.25, 1.55, grow), lean=-0.3, eyes=1.0, mouth=0.4 * grow)
    SH_EYEL.data.energy = 8
    setp(groan, (-2.4, -1.0, -10 * P * GROAN_S + 0.02), -70, scale=GROAN_S, hip=(-20, 0, 0), head=(20, 0, 0), legL=80, legR=80, armL=(80, 0, 0), armR=(80, 0, 0))
    face(groan, f, look=jit(f, groan), brow=(1.0, 20), mouth="o")
    c = (lerp(0.8, 0.7, u), lerp(-1.8, -1.85, u), 0.6)
    setcam(f, c, (-0.35, -0.3, lerp(1.5, 1.8, u)), 20, focus=eyes_of(mila), fstop=4.0)
    L_crimson(f, eyes_of(mila), key=30)

def s55(f, a, b):   # ground level: Groan shoves the crystal across the floorboards; it skids, spinning, to her feet
    k = f - a; u = tt(k, 0, b - a)
    for o in TABLE: o.hide_render = True
    gp = (-2.3, -1.1, -10 * P * GROAN_S + 0.02)
    shove = smooth(tt(k, 4, 12))
    setp(groan, gp, heading(gp, (1.2, -0.7)), scale=GROAN_S, hip=(-60, 0, 0), head=(40, 0, 0), legL=85, legR=85, armL=(lerp(60, 95, shove), 0, 0), armR=(lerp(60, 95, shove), 0, 0))
    face(groan, f, look=(0, 0.2), open_=1.0, brow=(0.6, 14), mouth="grit")
    sl = 1 - (1 - tt(k, 10, 50)) ** 2
    cp = L3((-1.75, -1.0, 0.14), (1.0, -0.82, 0.14), sl)
    CRY["e"].location = cp; CRY["e"].rotation_euler = (R(90), 0, R(sl * 900)); CRY["L"].data.energy = 6
    mp = (1.25, -0.62, 0)
    reach = smooth(tt(k, 46, 62))
    setp(mila, mp, heading(mp, gp), scale=MILA_S, hip=(lerp(0, 40, reach), 0, 0), head=(lerp(0, -20, reach), 0, 0), armL=(lerp(30, 70, reach), 0, 0), armR=(lerp(30, 70, reach), 0, 0),
         legL=lerp(0, 30, reach), legR=lerp(0, 30, reach))
    face(mila, f, look=(0, -0.6), brow=(0.9, 16), mouth="o")
    shadow(f, SH_POS, heading(SH_POS, mp), scale=1.5, lean=-0.2, eyes=1.0)
    c = (lerp(1.65, 1.6, u), lerp(-1.4, -1.35, u), 0.16)
    setcam(f, c, (-1.5, -1.0, 0.45), 30, focus=cp, fstop=2.2)
    L_crimson(f, cp, key=30)

def s56(f, a, b):   # she snatches it and RUNS for the lantern; fast follow; the Shadow swings after her
    k = f - a; u = tt(k, 0, b - a)
    for o in TABLE: o.hide_render = True
    path = [(1.25, -0.62, 0), (1.6, 0.3, 0), (0.7, 1.35, 0), (-0.1, 0.9, 0)]
    mp, hd = along(path, smooth(tt(k, 6, b - a + 30)))
    w, bz = runp(k)
    setp(mila, (mp[0], mp[1], bz), hd, scale=MILA_S, hip=(18, 0, 0), head=(-6, 0, 0), legL=w["legL"], legR=w["legR"], armL=w["armL"], armR=(70, 0, -10))
    CRY["e"].location = hold_pt(mila, "R"); CRY["L"].data.energy = 5
    face(mila, f, look=(0, 0), open_=1.0, brow=(0.2, -6), mouth="grit")
    shadow(f, (lerp(0.35, 0.9, u), lerp(0.25, -0.2, u), 0), heading(SH_POS, mp), scale=1.5, lean=0.5, eyes=1.0, mouth=0.4)
    c = (mp[0] + 1.3, mp[1] - 0.9, 1.35)
    setcam(f, (min(2.3, c[0]), max(-1.85, min(1.8, c[1])), c[2]), (mp[0], mp[1], 1.3), 24, focus=eyes_of(mila), fstop=4.0)
    L_crimson(f, eyes_of(mila), key=30)

def s57(f, a, b):   # the Shadow lunges -- Groan throws himself on it and holds it with his whole body. low angle, shake
    k = f - a; u = tt(k, 0, b - a)
    for o in TABLE: o.hide_render = True
    sp = (0.6, -0.1, 0)
    grab = smooth(tt(k, 8, 16))
    gp = (lerp(-0.8, 0.0, grab), lerp(-0.9, -0.55, grab), 0)
    setp(groan, gp, heading(gp, sp), scale=GROAN_S, hip=(-24, 0, 4 * math.sin(k * 1.1)), head=(10, 0, 10 * math.sin(k * 0.6)), armL=(95, 0, -45), armR=(95, 0, 45), legL=-25, legR=20)
    face(groan, f, look=(0, 0.3), open_=0.4, brow=(-0.4, -14), mouth="grit", blink=False)
    shadow(f, sp, heading(sp, (-0.1, 0.9)) + 20 * math.sin(k * 0.4), scale=1.5, lean=0.8 * math.sin(k * 0.3), eyes=1.0, mouth=0.6)
    c = (lerp(1.55, 1.45, u), lerp(-1.65, -1.75, u), 0.45)
    setcam(f, c, (0.3, -0.3, 1.5), 22, focus=eyes_of(groan), fstop=4.0, shake=0.02 + 0.02 * grab)
    L_crimson(f, eyes_of(groan), key=35)
    puff(f, a + 10, fk(groan, (0, 0, 0)), n=8)

def s58(f, a, b):   # at the lantern: on tiptoe, crystal up toward the socket; the struggle a red blur in the foreground
    k = f - a; u = tt(k, 0, b - a)
    for o in TABLE: o.hide_render = True
    mp = (-0.6, 0.45, 0.04 * (1 + math.sin(k * 0.4)))
    reach = smooth(tt(k, 6, 40))
    setp(mila, mp, 0, scale=MILA_S, hip=(-8, 0, 0), head=(-20, 0, 0), armL=(30, 0, 10))
    setarm(mila, "R", aim(mila, "R", L3((-0.5, 0.6, 1.2), (SOCKET[0], SOCKET[1] - 0.05, SOCKET[2] + 0.05), reach)))
    CRY["e"].location = hold_pt(mila, "R"); CRY["L"].data.energy = 5
    face(mila, f, look=(0, 0.8), open_=1.0, brow=(0.5, 8), mouth="grit")
    sp = (0.6, -0.1, 0)
    shadow(f, sp, 0, scale=1.5, lean=0.5 * math.sin(k * 0.3), eyes=1.0, mouth=0.6)
    setp(groan, (0.0, -0.55, 0), heading((0.0, -0.55), sp), scale=GROAN_S, hip=(-24, 0, 4 * math.sin(k * 1.1)), head=(10, 0, 0), armL=(95, 0, -45), armR=(95, 0, 45))
    face(groan, f, look=(0, 0.3), open_=0.4, brow=(-0.4, -14), mouth="grit")
    c = (lerp(0.9, 0.7, u), lerp(-1.6, -1.5, u), 1.15)
    setcam(f, c, (SOCKET[0], SOCKET[1], 1.45), 40, focus=eyes_of(mila), fstop=2.4, shake=0.008)
    L_crimson(f, eyes_of(mila), key=30)

def s59(f, a, b):   # silence. ECU: the crystal slides into the socket -- click -- a first pulse of light
    k = f - a; u = tt(k, 0, b - a)
    mp = (-0.6, 0.45, 0.06)
    ins = smooth(tt(k, 10, 30))
    setp(mila, mp, 0, scale=MILA_S, hip=(-8, 0, 0), head=(-20, 0, 0))
    cp = L3((SOCKET[0], SOCKET[1] - 0.12, SOCKET[2] + 0.22), SOCKET, ins)
    setarm(mila, "R", aim(mila, "R", (cp[0], cp[1] - 0.02, cp[2] - 0.05)))
    CRY["e"].location = cp; CRY["e"].rotation_euler = (0, 0, R(45)); CRY["L"].data.energy = 3 + (25 * math.exp(-(k - 30) / 6) if k >= 30 else 0)
    LRING.hide_render = False
    face(mila, f, look=(0, 0.8), mouth="o")
    c = (SOCKET[0] + lerp(0.95, 0.88, u), SOCKET[1] - lerp(0.5, 0.45, u), SOCKET[2] + 0.3)
    setcam(f, c, SOCKET, 70, focus=SOCKET, fstop=2.8)
    L_crimson(f, SOCKET, key=30, fogd=0.02); area(SPOTA, (SOCKET[0] + 0.6, SOCKET[1] - 0.9, SOCKET[2] + 0.5), SOCKET, 20, (0.6, 0.9, 1.0), 0.5)
    if k >= 30: motes(f, SOCKET, (0.12, 0.12, 0.15), n=12, seed=59, mat=M["crystalc"], size=0.4, drift=0.02)

def s60(f, a, b):   # WHITE LIGHT BLAST (fix r7): Mila between camera and lantern, rim-lit, face in soft fill (not washed); cubes fly; no cube on her face
    k = f - a
    CRY["e"].location = SOCKET; CRY["L"].data.energy = 0
    g = smooth(tt(k, 0, 10))
    BLAST.location = SOCKET; s_ = lerp(0.2, 0.8, g); BLAST.scale = (s_, s_, s_)
    BLAST_L.location = (SOCKET[0], SOCKET[1] + 0.2, SOCKET[2]); BLAST_L.data.energy = lerp(400, 2200, g); BLAST_L.data.shadow_soft_size = 0.05
    c = (-1.95, -1.75, 1.3)
    sp = (0.45, 0.2, 0)
    shadow(f, sp, heading(sp, LAN), scale=1.1, lean=-0.4, eyes=lerp(1, 0, tt(k, 6, 24)), burst=tt(k, 4, 40) ** 0.7)
    mp = (-1.15, -0.85, 0)
    setp(mila, mp, heading(mp, c) - 25, scale=MILA_S, hip=(10, 0, -6), head=(-4, 0, 18), armL=(115, 0, -50), armR=(25, 0, 10))
    face(mila, f, look=(0.5, -0.1), open_=0.35, brow=(-0.3, -8), mouth="grit", blink=False)
    clear_line(c, eyes_of(mila), 0.5)
    gp = (1.35, 1.25, 0)
    setp(groan, gp, heading(gp, LAN) + 160, scale=GROAN_S, hip=(-25, 0, 0), head=(-10, 0, 0), armL=(110, 0, -40), armR=(110, 0, 40))
    face(groan, f, open_=0.1, brow=(0, 10), mouth="grit")
    setcam(f, c, (-0.4, 0.1, 1.45), 22, roll=-4, focus=eyes_of(mila), fstop=4.0, shake=0.03)
    area(keyL, (-2.3, -2.0, 1.5), eyes_of(mila), 22, (0.95, 0.95, 1.0), 1.2)       # soft fill from the camera side: her face reads
    look("blast", fogd=0.006, expo=-0.2)
    GRADE["g"].update(white=0.0, contrast=1.4, pivot=0.35, lift=(0, 0, 0), sat=0.75, vig=0.3, glow=(*(proj_pt(SOCKET) or (0.5, 0.5)), 0.22, 0.45))
    PROJ_EXTRA["socket"] = SOCKET; PROJ_EXTRA["shadow"] = (sp[0], sp[1], 1.4)

def L_after(f, focus, key=30):
    LAN_L.data.energy = 60; LAN_L.data.color = (0.85, 0.95, 1.0)
    CRY["e"].location = SOCKET; CRY["L"].data.energy = 20
    flicker(f, T_IN, scale=0.8)
    area(keyL, (-0.4, -0.6, 2.4), focus, key, (1.0, 0.86, 0.7), 1.2)
    look("night", fogd=0.02, expo=1.0)
    GRADE["g"].update(lift=(0.02, 0.015, 0.01), gain=(1.04, 1.0, 0.95), sat=1.0)

def s61(f, a, b):   # his hand smokes in the light; she grabs his arm and hauls him into the table's shadow -- her change
    k = f - a; u = tt(k, 0, b - a)
    pull = smooth(tt(k, 30, 70))
    gp = (lerp(-1.1, -2.05, pull), lerp(0.1, 0.55, pull), -10 * P * GROAN_S + 0.02)
    setp(groan, gp, heading(gp, (-1.1, -1.5)), scale=GROAN_S, hip=(-15, 0, 0), head=(lerp(0, 20, pull), 0, 0), legL=80, legR=80, armL=(lerp(60, 110, pull), 0, 0), armR=(30, 0, 10))
    face(groan, f, look=(0, -0.3) if k < 30 else (0.4, 0.3), open_=0.6, brow=(1.0, 22), mouth="grit" if k < 40 else "o")
    hand = hold_pt(groan, "L")
    for j in range(2): puff(f, a + (k // 14) * 14 - 14 * j, hand, n=6, base=6 * j)
    mp = (lerp(-0.6, -1.35, pull), lerp(-0.5, 0.3, pull), 0)
    setp(mila, mp, angblend(heading(mp, gp), heading(mp, (-1.1, -1.5)), 0.35), scale=MILA_S, hip=(lerp(0, -20, pull), 0, 0), head=(6, 0, 0))
    setarm(mila, "R", aim(mila, "R", hand)); setarm(mila, "L", aim(mila, "L", hand))
    face(mila, f, look=(0.2, -0.2), open_=1.0, brow=(0.8, 20), mouth="grit" if k < 70 else "o")
    c = (lerp(-1.0, -1.2, u), lerp(-1.6, -1.45, u), 1.1)
    setcam(f, c, L3(eyes_of(mila), eyes_of(groan), 0.5), 28, focus=eyes_of(mila), fstop=3.2)
    L_after(f, eyes_of(mila))
    motes(f, (-1.2, 0.5, 1.3), (1.2, 1.0, 0.8), n=30, seed=61, mat=M["mote"], size=0.4)

def s62(f, a, b):   # in the table's shadow, close: "merci." he answers with a soft, kind "hrrm"; both smile
    k = f - a; u = tt(k, 0, b - a)
    gp = (-2.05, 0.55, -10 * P * GROAN_S + 0.02); C62 = (-1.6, -1.0)
    setp(groan, gp, angblend(heading(gp, (-1.35, 0.3)), heading(gp, C62), 0.45), scale=GROAN_S, hip=(-8, 0, 0), head=(20, 0, -8), legL=80, legR=80, armL=(40, 0, 0), armR=(30, 0, 10))
    hr = 52 <= k < 70
    face(groan, f, look=(0.3, 0.1), open_=1.0, brow=(0.9, 22), mouth=("o" if (k // 4) % 2 else "smile") if hr else ("bigsmile" if k >= 70 else "n"))
    mp = (-1.35, 0.3, -10 * P * MILA_S + 0.02)
    setp(mila, mp, angblend(heading(mp, gp), heading(mp, C62), 0.45), scale=MILA_S, hip=(-6, 0, 0), head=(-4, 0, 6), legL=85, legR=85, armL=(30, 0, 0), armR=(40, 0, -10))
    sp_ = 20 <= k < 38
    mo = "n"
    if sp_: mo = "open" if k < 26 else ("o" if k < 31 else "smile")
    elif k >= 76: mo = "bigsmile"
    face(mila, f, look=(-0.3, 0.2), open_=1.0, brow=(0.6, 14), mouth=mo, blush=k >= 76)
    mid = L3(eyes_of(mila), eyes_of(groan), 0.5)
    c = (lerp(-1.55, -1.62, u), lerp(-0.75, -0.55, u), 1.0)
    focus = eyes_of(mila) if k < 46 else eyes_of(groan)
    setcam(f, c, (mid[0], mid[1], mid[2] - 0.05), 26, focus=focus, fstop=2.4)
    L_after(f, mid, key=22)
    area(SPOTA, (-1.0, 0.0, 1.1), mid, 12, (1.0, 0.7, 0.45), 0.6)

# =============================== MORNING ===============================
def s63(f, a, b):   # morning: crane down past a tree onto the house -- a brand new door with a gold knocker
    k = f - a; u = smooth(tt(k, 0, b - a))
    c = (lerp(-4.0, -2.2, u), lerp(-11.0, -8.0, u), lerp(5.5, 2.0, u))
    setcam(f, c, (0, -2.6, lerp(2.4, 1.4, u)), 30, focus=(0, -2.6, 1.4), fstop=5.6)
    look("morning")
    motes(f, (0, -5, 2.0), (6, 4, 2.0), n=40, seed=63, mat=M["mote"], size=0.8)

def s65(f, a, b):   # over her shoulder: behind Groan, four more zombies, each with a gift, grinning. her smile freezes
    k = f - a; u = tt(k, 0, b - a)
    NEWDOOR.rotation_euler = (0, 0, R(105))
    mp = (0.2, -2.72, 0)
    setp(mila, mp, 175, scale=MILA_S, hip=breathe(f, mila), head=(4, 0, 0), armR=(30, 0, 0))
    face(mila, f, look=(0, 0), mouth="bigsmile" if k < 30 else "n")
    gp = (1.05, -3.75, 0)
    step = smooth(tt(k, 10, 24))
    setp(groan, (lerp(gp[0], 0.85, step), lerp(gp[1], -3.95, step), 0), 15, scale=GROAN_S, hip=(-10, 0, 0), head=(0, 0, 10))
    face(groan, f, look=(-0.5, 0.2), mouth="bigsmile")
    ZP = [(-1.0, -5.1), (-0.2, -5.5), (0.6, -5.6), (1.45, -5.3)]
    for i, (z_, p) in enumerate(zip(ZOMBIES, ZP)):
        sway = math.sin(k * 0.15 + i)
        setp(z_, (p[0], p[1], 0), heading(p, (0.0, -2.6)), scale=GROAN_S * (0.92 + 0.05 * i), hip=(-12, 0, 3 * sway), head=(4, 0, 6 * sway),
             armL=(70, 0, -15), armR=(70, 0, 15) if i != 2 else (150 + 15 * math.sin(k * 0.6), 0, 20))
        face(z_, f, look=jit(f, z_, 0.3), brow=(0.6, 14), mouth="bigsmile")
        GIFTS[i].location = L3(hold_pt(z_, "L"), hold_pt(z_, "R") if i != 2 else hold_pt(z_, "L"), 0.5); GIFTS[i].rotation_euler = (0, 0, R(20 * i))
    c = (lerp(0.05, -0.05, u), lerp(-3.15, -3.1, u), 1.45)
    rack = smooth(tt(k, 18, 34))
    setcam(f, c, (0.2, -5.0, 1.55), 22, focus=L3(eyes_of(groan), eyes_of(ZOMBIES[1]), rack), fstop=3.2)
    area(keyL, (-1.5, -7.5, 3.0), (0.6, -5, 1.5), 60, (1.0, 0.88, 0.7), 3.0)
    look("morning")

def s66(f, a, b):   # she shuts the door. hold. ...it opens again: she laughs and waves them all in. black.
    k = f - a; u = tt(k, 0, b - a)
    shut = smooth(tt(k, 4, 10)); reopen = smooth(tt(k, 60, 68))
    NEWDOOR.rotation_euler = (0, 0, R(lerp(105, 0, shut) + 105 * reopen))
    if reopen > 0.3:
        mp = (0.1, -2.7, 0)
        wave = math.sin(k * 0.5)
        setp(mila, mp, 180, scale=MILA_S, hip=(4 * math.sin(k * 0.9), 0, 0), head=(6 + 4 * math.sin(k * 0.9), 0, 0), armL=(120, 0, -20 + 20 * wave), armR=(30, 0, 0))
        face(mila, f, look=(0, 0.1), open_=0.3, mouth="bigsmile", blush=True)
    ZP = [(-1.0, -5.1), (-0.2, -5.5), (0.6, -5.6), (1.45, -5.3)]
    look_each = smooth(tt(k, 16, 22)) * (1 - smooth(tt(k, 50, 56)))
    go = smooth(tt(k, 76, 117))
    for i, (z_, p) in enumerate(zip(ZOMBIES, ZP)):
        cheer = smooth(tt(k, 66 + 2 * i, 72 + 2 * i))
        pp = (lerp(p[0], 0.0, go), lerp(p[1], -3.4, go), 0)
        setp(z_, pp, heading(pp, (0.0, -2.6)) + 40 * look_each * (1 if i % 2 else -1), scale=GROAN_S * (0.92 + 0.05 * i), hip=(-12, 0, 0),
             armL=(lerp(70, 160, cheer), 0, -15), armR=(lerp(70, 160, cheer), 0, 15))
        face(z_, f, look=(0.6 * look_each * (1 if i % 2 else -1), 0), brow=(0.6, 14), mouth="o" if 10 < k < 60 else "bigsmile")
        GIFTS[i].location = L3(hold_pt(z_, "L"), hold_pt(z_, "R"), 0.5)
    setp(groan, (1.6, -3.75, 0), 20 - 30 * look_each, scale=GROAN_S, hip=(-10, 0, 0), head=(0, 0, 0), armL=(lerp(15, 150, smooth(tt(k, 66, 72))), 0, -10))
    face(groan, f, look=(0.5 * look_each, 0), brow=(0.9, 20), mouth="wobble" if 10 < k < 60 else "bigsmile")
    FLOWER.location = hold_pt(groan, "R")
    c = (lerp(0.7, 0.6, u), lerp(-9.0, -8.6, u), 1.95)
    setcam(f, c, (0.3, -3.0, 1.4), 30)
    look("morning")
    GRADE["g"]["fade"] = smooth(tt(k, 100, 114))
    motes(f, (0, -5, 2.0), (5, 3, 2.0), n=30, seed=66, mat=M["mote"], size=0.7)

# =============================== transitions, rewind, dispatch ===============================
WHIP_OUT = {8: 1, 12: -1, 13: 1, 14: -1, 15: 1, 21: -1, 35: 1, 41: -1, 44: 1, 55: -1, 56: 1, 57: -1}
WHIP_N = 5
def whip_amt(f):
    i, a, b = shot_of(f); n = SHOTS[i][2]
    if n in WHIP_OUT and f > b - WHIP_N: return 80.0 * WHIP_OUT[n] * smooth((f - (b - WHIP_N)) / WHIP_N)
    if (n - 1) in WHIP_OUT and f < a + WHIP_N: return -80.0 * WHIP_OUT[n - 1] * (1 - smooth((f - a) / WHIP_N))
    return 0.0

FREEZE_AT = S(26)[0] + 40
RW_A, RW_B = S(28)[0], S(30)[1]
RW_SRC0, RW_SRC1 = S(26)[0] + 40, S(5)[0] + 60
def src_frame(f):
    """frame whose picture is shown at f: shot 27 = freeze-frame of the leap; 28-30 = everything rewinds to sunset (accelerating)"""
    if S(27)[0] <= f <= S(27)[1] + 0.99: return FREEZE_AT
    if RW_A <= f <= RW_B + 0.99:
        u = (f - RW_A) / float(RW_B - RW_A)
        return int(round(lerp(RW_SRC0, RW_SRC1, u ** 1.7)))
    return f

MB_SHOTS = {8, 11, 12, 15, 22, 23, 25, 26, 45, 46, 52, 56, 57, 60}
FOG_VOL_SHOTS = {6, 32, 34, 60}

SHOT_FN = {1: s01, 2: s02, 3: s03, 4: s04, 5: s05, 6: s06, 7: s07, 8: s08, 9: s09, 10: s10, 11: s11, 12: s12, 13: s13, 14: s14, 15: s15, 16: s16,
           17: s17, 18: s18, 19: s19, 20: s20, 21: s21, 22: s22, 23: s23, 24: s24, 25: s25, 26: s26,
           31: s31, 32: s32, 33: s33, 34: s34, 35: s35, 36: s36, 37: s37, 38: s38, 39: s39, 40: s40, 41: s41, 42: s42, 43: s43, 44: s44,
           45: s45, 46: s46, 47: s47, 48: s48, 49: s49, 50: s50, 51: s51, 52: s52,
           53: s53, 54: s54, 55: s55, 56: s56, 57: s57, 58: s58, 59: s59, 60: s60, 61: s61, 62: s62, 63: s63, 64: s64, 65: s65, 66: s66}

def apply(f):
    sf = src_frame(f)
    i, a, b = shot_of(sf)
    reset(sf)
    KNOB.rotation_euler = (0, 0, 0)
    world_state(sf)
    CAMSTATE["c"] = (0, -10, 2); CAMSTATE["t"] = (0, 0, 2)
    SHOT_FN[SHOTS[i][2]](sf, a, b)
    w = whip_amt(f)
    if w:
        r = cam.rotation_euler; cam.rotation_euler = (r[0], r[1], r[2] + R(w))
    g = GRADE.setdefault("g", {})
    if S(27)[0] <= f <= RW_B + 0.99:
        if f < RW_A:
            k = f - S(27)[0]; g["vhs"] = 0.15 + 0.45 * smooth(k / 50.0); g["vhs_f"] = int(f); g["sat"] = g.get("sat", 1.0) * lerp(1.0, 0.5, smooth(k / 20.0))
        else:
            u = (f - RW_A) / float(RW_B - RW_A)
            g["vhs"] = 0.75 if u < 0.85 else lerp(0.75, 0.0, smooth((u - 0.85) / 0.15)); g["vhs_f"] = int(f)
            g["tint"] = ((1.02, 1.08, 0.62), 0.6 * smooth((u - 0.45) / 0.4))
