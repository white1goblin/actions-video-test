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

def s_generic(f, a, b):   # not directed yet: slow establishing drift on the house at sunset
    u = tt(f, a, b)
    setcam(f, (lerp(9, 7, u), -15, 4), (0, -2, 2.5), 28)
    look("sunset")

SHOT_FN = {1: s01, 5: s05, 6: s06, 10: s10, 23: s23, 32: s32, 34: s34, 48: s48, 54: s54, 60: s60, 64: s64}
def apply(f):
    i, a, b = shot_of(f)
    reset(f)
    CAMSTATE["c"] = (0, -10, 2); CAMSTATE["t"] = (0, 0, 2)
    SHOT_FN.get(SHOTS[i][2], s_generic)(f, a, b)
