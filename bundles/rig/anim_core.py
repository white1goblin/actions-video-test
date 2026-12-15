# Generic animation layer for shots 6-69 of "JJ and Mikey SWAPPED BODIES?!" (unofficial Maizen fan work, original skins).
# Executed inside anim_full.py's globals (after sb_scene.py setup + sb_shots.py). The storyboard staging function of each
# shot builds the set, props, characters and the key camera; this layer captures that state as the BASE and animates on top:
#   characters: pose keys blended (quaternion lerp) with anticipation + overshoot curves, breathing idle, weight shift,
#               blinks (3 frames), eye darts every 0.5-1 s, head following the eyes 6-12 frames later, mood swaps, mouth flaps,
#               locomotion (walk/run/shuffle cycles), path/yaw/pitch offsets
#   camera:     push / pull / truck / crane / orbit / follow / whip / shake / rack focus, plus a small living drift on every shot
#   fx + life:  pops, fades, drifts of the storyboard's particle meshes and lights; birds, leaves, motes, ripples, underwater life
import math, random, zlib
def H(*a): return zlib.crc32(repr(a).encode()) & 0xffff
from mathutils import Vector, Euler, Quaternion, Matrix

FPS = 24.0
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def sm(x): x = cl(x); return x * x * (3 - 2 * x)
def seg(f, a, b): return sm((f - a) / float(max(1e-6, b - a)))
def lerp(a, b, x): return a + (b - a) * x
def back(x, s=1.70158):
    x = cl(x) - 1.0; return 1 + (s + 1) * x ** 3 + s * x ** 2
def wv(t, hz, ph=0.0): return math.sin(2 * math.pi * hz * t + ph)
def ease(x, kind="ao"):
    """ao: anticipation dip then overshoot and settle | back: overshoot | sm: smooth | lin | snap: very fast with overshoot | in | out"""
    x = cl(x)
    if kind == "lin": return x
    if kind == "sm": return sm(x)
    if kind == "in": return x * x
    if kind == "out": return 1 - (1 - x) ** 2
    if kind == "back": return back(x, 1.5)
    if kind == "snap": return back(cl(x * 1.6), 2.2)
    if x < 0.2: return -0.08 * math.sin(math.pi * x / 0.2)
    return back((x - 0.2) / 0.8, 1.4)
def blink_at(f, starts):
    for b in starts:
        d = f - b
        if d == 0: return 0.6
        if d == 1: return 1.0
        if d == 2: return 0.45
    return 0.0

# ---------------- tracking (what phase 2 keys) ----------------
TRACK_OB, TRACK_LIGHT, TRACK_CH, TRACK_SOCK = [cam], [], [], []
def tob(o):
    if o not in TRACK_OB: TRACK_OB.append(o)
    return o
def tlight(o):
    if o not in TRACK_LIGHT: TRACK_LIGHT.append(o)
    return o
def tsock(s):
    if s not in TRACK_SOCK: TRACK_SOCK.append(s)
    return s
def objs(prefix):
    return [o for o in bpy.data.objects if o.name.split(".")[0] == prefix or o.name.startswith(prefix)]
def ob1(prefix):
    l = objs(prefix); m = [o for o in l if o.type == "MESH"]
    l = m or l; return l[-1] if l else None
def recenter(o, mode="centre"):
    """move the object origin to its geometry centre (or bottom centre) without moving the geometry"""
    if o is None or o.type != "MESH" or o.get("rc"): return o
    me = o.data; n = len(me.vertices)
    if n == 0: return o
    xs = [v.co for v in me.vertices]
    c = Vector((sum(v.x for v in xs) / n, sum(v.y for v in xs) / n, sum(v.z for v in xs) / n))
    if mode == "bottom": c.z = min(v.z for v in xs)
    for v in me.vertices: v.co -= c
    o.location = o.matrix_basis @ c
    o["rc"] = 1
    bpy.context.view_layer.update()
    return o
def mat_emit_sock(m):
    b = m.node_tree.nodes.get("Principled BSDF") if m and m.node_tree else None
    return b.inputs["Emission Strength"] if b else None

# ---------------- character capture ----------------
BODY = ["Chest", "head", "R_Arm", "L_Arm", "R_Arm_Bottom", "L_Arm_Bottom", "R_Leg", "L_Leg", "R_Leg_Bottom", "L_Leg_Bottom"]
def snap_bones(ch, names=None):
    d = {}
    for pb in ch["arm"].pose.bones:
        if names is not None and pb.name not in names: continue
        d[pb.name] = (tuple(pb.rotation_quaternion), tuple(pb.rotation_euler), tuple(pb.location), tuple(pb.scale))
    return d
def write_bones(ch, d):
    pbs = ch["arm"].pose.bones
    for k, (q, e, l, s) in d.items():
        pb = pbs[k]; pb.rotation_quaternion = q; pb.rotation_euler = e; pb.location = l; pb.scale = s
def blend_bones(a, b, x):
    out = {}
    for k in a:
        qa, ea, la, sa = a[k]; qb, eb, lb, sb = b.get(k, a[k])
        if sum(p * q for p, q in zip(qa, qb)) < 0: qb = tuple(-c for c in qb)
        q = Quaternion([lerp(p, q, x) for p, q in zip(qa, qb)]); q.normalize()
        out[k] = (tuple(q), tuple(lerp(p, q_, x) for p, q_ in zip(ea, eb)), tuple(lerp(p, q_, x) for p, q_ in zip(la, lb)), tuple(lerp(p, q_, x) for p, q_ in zip(sa, sb)))
    return out
def snap_props(ch):
    a = ch["arm"]; return {k: float(a[k]) for k in a.keys() if k.startswith("face_")}
def write_props(ch, d):
    a = ch["arm"]
    for k, v in d.items(): a[k] = float(v)
_orig_mind, _orig_put = mind, put
def mind(ch, who, mood="neutral", mouth=None, look=(0, 0)):
    ch["mood"] = mood; ch["mouthk"] = mouth or mood; ch["look0"] = tuple(look)
    _orig_mind(ch, who, mood, mouth=mouth, look=look)
def put(ch, x, y, facing=0.0, floor=0.0, pitch=0.0, roll=0.0, z=None):
    _orig_put(ch, x, y, facing, floor, pitch, roll, z)
    ch["put"] = (x, y, facing, pitch, roll)
C = {}       # tag -> controller dict
ACTED = set()
def capture_chars():
    for tag, ch in CH.items():
        a = ch["arm"]
        if a.location.x > 100: continue
        tch(ch)
        c = dict(ch=ch, tag=tag, who=ch.get("mind", "JJ"), mood=ch.get("mood", "neutral"), mouth=ch.get("mouthk", None),
                 look0=ch.get("look0", (0, 0)), base_all=snap_bones(ch), base_props=snap_props(ch), loc=Vector(a.location),
                 put=ch.get("put", (a.location.x, a.location.y, 0, 0, 0)), cache={}, fcache={}, pcache={}, eye=eye_c(ch), head=head_c(ch))
        c["kind"] = "dotpiece" if (tag == "Mikey" and c["who"] == "MK") else ("dotslab" if c["who"] == "MK" else "rig")
        root = FACE[tag]["root"]
        c["slabs"] = [o for o in bpy.data.objects if o.parent == root and o.name.startswith("doteye")]
        for o in c["slabs"]: recenter(o); tob(o); o["base_loc"] = tuple(o.location)
        c["brows"] = [o for o in bpy.data.objects if o.parent == root and (o.name.startswith("jjbrow") or o.name.startswith("unibrow"))]
        for o in c["brows"]: tob(o); o["base_loc"] = tuple(o.location); o["base_rot"] = tuple(o.rotation_euler)
        rs = random.Random(H(SHOTN, tag))
        c["rs"] = rs; c["ph"] = rs.uniform(0, 6.3)
        C[tag] = c
def tch(ch):
    if ch not in TRACK_CH: TRACK_CH.append(ch)
    return ch
def pose_key(c, spec):
    """spec: 'base' | pose name | (pose name, {kw}) | callable(ch) -> body-bone snapshot"""
    k = repr(spec) if not callable(spec) else id(spec)
    if k in c["cache"]: return c["cache"][k]
    ch = c["ch"]
    if spec == "base": d = {n: c["base_all"][n] for n in BODY}
    else:
        write_bones(ch, c["base_all"])
        if callable(spec): spec(ch)
        elif isinstance(spec, tuple): pose(ch, spec[0], **spec[1])
        else: pose(ch, spec)
        d = snap_bones(ch, BODY)
        write_bones(ch, c["base_all"]); write_props(ch, c["base_props"])
    c["cache"][k] = d; return d
def face_key(c, mood):
    """face-bone snapshot for a mood (rig eyes) + the body's face props for (mood, mouth)"""
    if mood in c["fcache"]: return c["fcache"][mood]
    ch = c["ch"]
    write_bones(ch, c["base_all"]); write_props(ch, c["base_props"])
    if c["kind"] == "rig" and mood != c["mood"]:
        e, lids, tilt, ps, bl = RIGMOOD.get(mood, RIGMOOD["neutral"])
        face(ch, eyes=e, pupil=c["look0"], pupil_scale=ps, lids=lids, lid_tilt=tilt, blink=bl)
        if ch["tag"] == "Mikey": P(ch, "Lip").scale = (0, 1, 0)
    d = snap_bones(ch, None); d = {k: v for k, v in d.items() if k not in BODY}
    write_bones(ch, c["base_all"])
    c["fcache"][mood] = d; return d
def props_key(c, mood, mouth):
    k = (mood, mouth)
    if k in c["pcache"]: return c["pcache"][k]
    ch = c["ch"]; d = dict(c["base_props"])
    if (mood, mouth) != (c["mood"], c["mouth"]):
        for kk, v in rig_face.DEFAULTS["mikey" if ch["tag"] == "Mikey" else "jj"].items(): d[kk] = float(v)
        if c["kind"] == "dotpiece":
            for kk, v in DOTMOOD.get(mood, {}).items(): d["face_" + kk] = float(v)
        if ch["tag"] == "Mikey":
            kw = dict(MKMOUTH.get(mouth, {}))
            if c["who"] != "MK": kw["mouth_y"] = kw.get("mouth_y", 0) - 1.0
            for kk, v in kw.items(): d["face_" + kk] = float(v)
        else:
            kw = JJMOUTH.get(mouth)
            if kw is None: d["face_mouth_width"] = 0.0
            else:
                for kk, v in kw.items(): d["face_" + kk] = float(v)
    c["pcache"][k] = d; return d
BROW_Y = {"scared": 0.7, "shock": 0.9, "scream": 0.9, "angry": -0.3, "sad": 0.2, "soft": 0.2}
UNI_Y = {"scared": 0.6, "shock": 0.7, "sad": 0.3, "soft": 0.35, "happy": 0.3, "angry": -0.3}

def _keyed(keys, f, default):
    """keys: [(frame, value, dur?, curve?)] -> (prev value, cur value, x eased); the first key holds from the start (no ramp)"""
    if not keys: return default, default, 1.0
    prev, cur, x = keys[0][1], keys[0][1], 1.0
    for i in range(1, len(keys)):
        k = keys[i]; fr = k[0]
        if f >= fr:
            prev = keys[i - 1][1]; cur = k[1]; dur = k[2] if len(k) > 2 else 6; cv = k[3] if len(k) > 3 else "ao"
            x = ease((f - fr) / float(max(1, dur)), cv)
    return prev, cur, x
def vkeys(keys, f, n=3):
    """vector keys [(frame, value, dur, curve)]: the first value holds from the start; each later key moves from the value
       reached so far to its own value over dur frames starting at its frame"""
    if not keys: return [0.0] * n
    cur = list(keys[0][1])
    for k in keys[1:]:
        fr, val = k[0], k[1]; dur = k[2] if len(k) > 2 else 12; cv = k[3] if len(k) > 3 else "sm"
        if f < fr: break
        x = ease((f - fr) / float(max(1, dur)), cv)
        cur = [lerp(p, q, x) for p, q in zip(cur, val)]
        if f < fr + dur: break
    return cur

def act(ch, f, keys=None, moods=None, look=None, head=None, path=None, yaw=None, tilt=None, walk=None, talk=None, breath=1.0,
        blinks=None, auto_look=True, look_bias=(0.0, 0.0), extra=None, wink=None, tremble=0.0, dart_amp=1.0, sway=1.0, head_amp=1.0,
        off=None, rotf=None, cross=None):
    """animate one character for frame f.
       keys  [(frame, posespec, dur, curve)]   moods [(frame, mood, mouth?)]   look [(frame, (x, y))] (pupil px)
       head  [(frame, (turn, nod, tilt), dur)] (deg, added)   path [(frame, (dx, dy, dz), dur, curve)] (world m, absolute offsets)
       yaw/tilt [(frame, (dyaw, dpitch, droll), dur, curve)]   walk [(f0, f1, hz, amp, kind)] kind walk|run|shuffle|waddle|swim|flail
       talk  [(f0, f1)] mouth flaps   extra(ch, f) adds bone rotations after the blend   wink [(f0, f1)] right eye shut"""
    c = C[ch["tag"]]; t = (f - 1) / FPS; rs = c["rs"]; ACTED.add(ch["tag"])
    # ---- body pose blend ----
    if keys:
        pv, cu, x = _keyed(keys, f, "base")
        body = blend_bones(pose_key(c, pv), pose_key(c, cu), x)
    else: body = pose_key(c, "base")
    write_bones(ch, c["base_all"])
    # ---- face bones for the mood ----
    mlist = moods or [(1, c["mood"], c["mouth"])]
    m_prev, m_cur, mx = _keyed([(k[0], k, 3, "sm") for k in mlist], f, mlist[0])
    mood_now = m_cur[1]; mouth_now = m_cur[2] if len(m_cur) > 2 and m_cur[2] else mood_now
    if mood_now == c["mood"] and len(m_cur) <= 2: mouth_now = c["mouth"] or mood_now
    mpv = m_prev[1]; mouth_pv = m_prev[2] if len(m_prev) > 2 and m_prev[2] else mpv
    if mpv == c["mood"] and len(m_prev) <= 2: mouth_pv = c["mouth"] or mpv
    if c["kind"] == "rig":
        fb = blend_bones(face_key(c, mpv), face_key(c, mood_now), mx); write_bones(ch, fb)
    write_bones(ch, body)
    # ---- overlays ----
    br = breath * (1.0 + 0.4 * (mood_now in ("sad", "scared", "strain")))
    b = wv(t, 0.27 + 0.05 * (c["ph"] % 1), c["ph"])
    rot(ch, "Chest", "Y", -1.3 * br * b); rot(ch, "Chest", "Z", 0.9 * sway * wv(t, 0.13, c["ph"] + 1))
    rot(ch, "R_Arm", "X", -1.0 * br * b); rot(ch, "L_Arm", "X", 1.0 * br * b)
    if tremble:
        rot(ch, "R_Arm", "Y", tremble * wv(t, 9.0, 0.3)); rot(ch, "L_Arm", "Y", tremble * wv(t, 8.3, 1.1)); rot(ch, "Chest", "Z", tremble * 0.4 * wv(t, 7.0))
    # eye darts (auto every 12-24 frames unless a schedule is given), head follows 8 frames later
    if look is None and auto_look:
        r2 = random.Random(H(SHOTN, ch["tag"], "look")); sch = [(0, (0.0, 0.0))]; fr = r2.randint(4, 14)
        while fr < 400:
            sch.append((fr, (look_bias[0] + dart_amp * r2.uniform(-0.35, 0.35), look_bias[1] + dart_amp * r2.uniform(-0.18, 0.18)))); fr += r2.randint(12, 24)
        look = sch
    lk = (0.0, 0.0)
    if look:
        lk = look[0][1]
        for i in range(1, len(look)):
            fr, tg = look[i]
            if f >= fr:
                xx = cl((f - fr + 1) / 2.0); pr = look[i - 1][1]; lk = (lerp(pr[0], tg[0], xx), lerp(pr[1], tg[1], xx))
        hl = (0.0, 0.0)
        for i in range(1, len(look)):
            fr, tg = look[i]; xx = seg(f, fr + 7, fr + 17); pr = hl
            hl = (lerp(pr[0], tg[0], xx), lerp(pr[1], tg[1], xx))
        rot(ch, "head", "Z", -7.0 * head_amp * hl[0]); rot(ch, "head", "Y", -5.0 * head_amp * hl[1])
    if head:
        h = vkeys(head, f, 3)
        if h[0]: rot(ch, "head", "Z", h[0])
        if h[1]: rot(ch, "head", "Y", h[1])
        if h[2]: rot(ch, "head", "X", h[2])
    rot(ch, "head", "Y", 0.8 * br * b)
    # locomotion cycles
    bob = 0.0; roll_w = 0.0
    for w in (walk or []):
        f0, f1, hz, amp = w[:4]; kind = w[4] if len(w) > 4 else "walk"
        if not (f0 <= f <= f1): continue
        k = seg(f, f0, f0 + 4) * (1 - seg(f, f1 - 4, f1)); ph = 2 * math.pi * hz * (f - f0) / FPS
        s_ = math.sin(ph)
        if kind == "flail":
            rot(ch, "R_Arm", "X", -amp * 0.8 * k * s_); rot(ch, "L_Arm", "X", amp * 0.8 * k * math.sin(ph + 1.7))
            rot(ch, "R_Leg", "Y", -amp * 0.5 * k * math.sin(ph + 0.6)); rot(ch, "L_Leg", "Y", amp * 0.5 * k * math.sin(ph + 0.6))
            continue
        legA = amp * k; armA = amp * (0.25 if kind == "shuffle" else 0.9 if kind == "run" else 0.6) * k
        rot(ch, "L_Leg", "Y", -legA * s_); rot(ch, "R_Leg", "Y", legA * s_)
        if kind not in ("shuffle",):
            rot(ch, "R_Arm", "Y", -armA * s_); rot(ch, "L_Arm", "Y", armA * s_)
        if kind == "run": bend(ch, "L_Leg_Bottom", 0.4 + 0.5 * max(0, s_) * k); bend(ch, "R_Leg_Bottom", 0.4 + 0.5 * max(0, -s_) * k)
        bob += (0.035 if kind == "run" else 0.018) * k * abs(math.cos(ph))
        if kind == "waddle": roll_w += 7.0 * k * s_
        if kind == "shuffle": roll_w += 3.0 * k * s_
    if extra: extra(ch, f)
    # ---- face: blinks, pupils, mouth ----
    if blinks is None:
        r3 = random.Random(H(SHOTN, ch["tag"], "blink")); blinks = []; fr = r3.randint(8, 30)
        while fr < 400: blinks.append(fr); fr += r3.randint(46, 84)
    bl = blink_at(f, blinks)
    pr = props_key(c, mpv, mouth_pv); pc = props_key(c, mood_now, mouth_now)
    props_ = {k: lerp(pr.get(k, v), v, mx) for k, v in pc.items()}
    if talk:
        for (a0, a1) in talk:
            if a0 <= f <= a1:
                fl = 0.35 + 0.65 * abs(math.sin((f - a0) * 0.9)); en = seg(f, a0, a0 + 2) * (1 - seg(f, a1 - 2, a1))
                if props_.get("face_mouth_width", 0) < 1: props_["face_mouth_width"] = lerp(props_.get("face_mouth_width", 0), 3.0, en)
                mo = props_.get("face_mouth_open", 0.3)
                big = 1.6 if ch["tag"] == "Mikey" else 0.9
                props_["face_mouth_open"] = lerp(mo, big * fl, en)
    if c["kind"] == "rig":
        pp = P(ch, "Pupils_Position"); l0 = pp.location
        pp.location = (l0[0] + lk[1], l0[1], l0[2] + lk[0])
        eo = P(ch, "Eye_Open"); eo.location = (max(eo.location[0], bl * 2.0), eo.location[1], eo.location[2])
        if wink:
            for (w0, w1) in wink:
                if w0 <= f <= w1:
                    k = seg(f, w0, w0 + 2) * (1 - seg(f, w1 - 2, w1)); ul = P(ch, "R_Upper_Eyelid"); ul.location = (lerp(ul.location[0], 1.0, k), 0, 0)
        for o in c["brows"]:
            bl0 = o["base_loc"]; tab = UNI_Y if o.name.startswith("unibrow") else BROW_Y
            dy = lerp(tab.get(mpv, 0.0), tab.get(mood_now, 0.0), mx) - tab.get(c["mood"], 0.0)
            o.location = (bl0[0], bl0[1], bl0[2] + dy + 0.05 * wv(t, 0.4, c["ph"]))
    elif c["kind"] == "dotslab":
        w0, h0 = DOTSTATIC.get(c["mood"], (1, 1)); wa, ha = DOTSTATIC.get(mpv, (1, 1)); wb, hb = DOTSTATIC.get(mood_now, (1, 1))
        sw = lerp(wa, wb, mx) / w0; shh = lerp(ha, hb, mx) / h0
        for o in c["slabs"]:
            bx, by, bz = o["base_loc"]; side = 1 if "R_" in o.name or "eyeR" in o.name else -1
            wk = 0.0
            if wink:
                for (w0_, w1_) in wink:
                    if w0_ <= f <= w1_ and side > 0: wk = seg(f, w0_, w0_ + 2) * (1 - seg(f, w1_ - 2, w1_))
            cr = (cross(f) if cross else 0.0) * side
            o.location = (bx + 0.6 * lk[0] + cr, by, bz + 0.6 * lk[1])
            o.scale = (sw, 1, max(0.06, shh * (1 - 0.92 * max(bl, wk))))
    else:   # Mikey's own dot eyes (face piece props)
        props_["face_blink"] = max(props_.get("face_blink", 0.0), bl)
        props_["face_eye_y"] = props_.get("face_eye_y", 0.0) + 0.8 * lk[1]
    write_props(ch, props_)
    # ---- placement ----
    x0, y0, fac0, p0, r0 = c["put"]; a = ch["arm"]
    d = vkeys(path, f, 3) if path else [0, 0, 0]
    yy = vkeys(yaw, f, 3) if yaw else [0, 0, 0]
    if off:
        o_ = off(f); d = [d[0] + o_[0], d[1] + o_[1], d[2] + o_[2]]
    if rotf:
        r_ = rotf(f); yy = [yy[0] + r_[0], yy[1] + r_[1], yy[2] + r_[2]]
    a.location = (c["loc"].x + d[0], c["loc"].y + d[1], c["loc"].z + d[2] + bob)
    a.rotation_euler = Euler((math.radians(r0 + yy[2] + roll_w), math.radians(p0 + yy[1]), math.radians(-90 + fac0 + yy[0])), "XYZ")
    return lk

def idle_all(f, skip=()):
    for tag, c in C.items():
        if tag in skip: continue
        act(c["ch"], f)

# ---------------- camera ----------------
CB = {}
def capture_cam():
    bpy.context.view_layer.update()
    CB["loc"] = Vector(cam.location); CB["q"] = cam.rotation_euler.to_quaternion(); CB["lens"] = cam.data.lens
    CB["dof"] = cam.data.dof.use_dof; CB["focus"] = cam.data.dof.focus_distance if cam.data.dof.use_dof else 6.0
    CB["fstop"] = cam.data.dof.aperture_fstop
    CB["fwd"] = CB["q"] @ Vector((0, 0, -1)); CB["right"] = CB["q"] @ Vector((1, 0, 0)); CB["up"] = CB["q"] @ Vector((0, 1, 0))
    CB["pivot"] = CB["loc"] + CB["fwd"] * CB["focus"]
def camf(f, L, push=0.0, truck=(0.0, 0.0), crane=0.0, world=(0.0, 0.0, 0.0), world0=(0.0, 0.0, 0.0), whip_in=None, orbit=0.0, pivot=None, ease_k="sm", follow=None, follow_k=1.0,
         whip=None, shakes=None, rack=None, live=1.0, roll=0.0, keep_pivot=True, t0=1, t1=None, lens=None, focus_pt=None):
    """push (m along view), truck (right, up m in camera space), crane (world z m), world (dx, dy, dz) all reached at the end (eased);
       orbit deg/s about pivot (world Z); follow: callable -> world point kept where it was on screen (pan/tilt follow);
       whip: (f0, n, target point or (dyaw, dpitch)); shakes [(f0, n, amp_deg)]; rack (f0, f1, d0, d1)"""
    t1 = t1 or L
    x = ease((f - t0) / float(max(1, t1 - t0)), ease_k)
    pv = Vector(pivot) if pivot is not None else CB["pivot"]
    pos = CB["loc"] + CB["fwd"] * (push * x) + CB["right"] * (truck[0] * x) + CB["up"] * (truck[1] * x) + Vector((0, 0, crane * x)) + Vector(world) * x + Vector(world0) * (1 - x)
    q = CB["q"].copy()
    if keep_pivot and (crane or tuple(truck) != (0.0, 0.0) or tuple(world) != (0.0, 0.0, 0.0) or tuple(world0) != (0.0, 0.0, 0.0)):
        d0 = (pv - CB["loc"]).normalized(); d1 = (pv - pos).normalized(); q = d0.rotation_difference(d1) @ q
    if orbit:
        Rz = Quaternion((0, 0, 1), math.radians(orbit * (f - 1) / FPS)); pos = pv + Rz @ (pos - pv); q = Rz @ q
    if follow is not None:
        pt = Vector(follow(f))
        d0 = (Vector(follow(1)) - CB["loc"]).normalized(); d1 = (pt - pos).normalized()
        qd = d0.rotation_difference(d1)
        q = Quaternion().slerp(qd, follow_k) @ q
    # living drift (a few mm / a few tenths of a degree), always on
    tt = (f - 1) / FPS
    pos = pos + CB["right"] * (0.006 * live * wv(tt, 0.23, 0.4)) + CB["up"] * (0.004 * live * wv(tt, 0.17, 1.3))
    q = q @ Quaternion((1, 0, 0), math.radians(0.12 * live * wv(tt, 0.19, 2.0))) @ Quaternion((0, 1, 0), math.radians(0.15 * live * wv(tt, 0.15, 0.7)))
    if whip:
        f0, n, tg = whip
        if isinstance(tg, (tuple, list)) and len(tg) == 2:
            qt = Quaternion((0, 0, 1), math.radians(tg[0])) @ q @ Quaternion((1, 0, 0), math.radians(tg[1]))
        else:
            qt = (Vector(tg) - pos).to_track_quat("-Z", "Y")
        w = cl((f - f0) / float(n)); w = w * w * (3 - 2 * w)
        if f >= f0: q = q.slerp(qt, w)
    if whip_in:
        n, dyaw, dpitch = whip_in
        q_off = Quaternion((0, 0, 1), math.radians(dyaw)) @ q @ Quaternion((1, 0, 0), math.radians(dpitch))
        w = cl((f - 1) / float(n)); w = 1 - (1 - w) ** 3
        q = q_off.slerp(q, w)
    if roll: q = q @ Quaternion((0, 0, 1), math.radians(roll))
    for (s0, n, amp) in (shakes or []):
        if s0 <= f < s0 + n:
            r = random.Random(f * 31 + s0); k = amp * (1 - (f - s0) / float(n)) ** 1.3
            q = q @ Quaternion((1, 0, 0), math.radians(k * r.uniform(-1, 1))) @ Quaternion((0, 1, 0), math.radians(k * r.uniform(-1, 1)))
            pos = pos + CB["right"] * (0.01 * k * r.uniform(-1, 1)) + CB["up"] * (0.01 * k * r.uniform(-1, 1))
    cam.location = pos; cam.rotation_euler = q.to_euler("XYZ")
    if lens: cam.data.lens = lerp(CB["lens"], lens, x)
    if CB["dof"]:
        if rack:
            r0, r1, d0_, d1_ = rack; cam.data.dof.focus_distance = lerp(d0_, d1_, seg(f, r0, r1))
        else:
            fp = focus_pt if focus_pt is not None else follow
            p_ = Vector(fp(f) if callable(fp) else fp) if fp is not None else pv
            cam.data.dof.focus_distance = max(0.2, (p_ - pos).length)

# ---------------- fx helpers ----------------
def popf(f, on, grow=2, hold=None, fade=6):
    """0 before on, pops to 1 over grow frames (overshoot), holds, fades over fade frames after hold"""
    if f < on: return 0.0
    k = back(cl((f - on) / float(max(1, grow))), 2.0)
    if hold is not None and f > on + grow + hold: k *= 1 - cl((f - on - grow - hold) / float(max(1, fade)))
    return k
def vis(o, s):
    s = max(0.001, s); b = o.get("bs", None)
    if b is None: o["bs"] = tuple(o.scale); b = o["bs"]
    o.scale = (b[0] * s, b[1] * s, b[2] * s)
def lpow(L, e):
    b = L.get("be", None)
    if b is None: L["be"] = L.data.energy; b = L["be"]
    L.data.energy = b * e
def base_loc(o):
    if "bl" not in o: o["bl"] = tuple(o.location)
    return Vector(o["bl"])
def base_rot(o):
    if "br" not in o: o["br"] = tuple(o.rotation_euler)
    return Euler(o["br"])
def fx_prep(prefix, mode="centre"):
    l = objs(prefix)
    for o in l: recenter(o, mode); tob(o) if o.type != "LIGHT" else tlight(o); base_loc(o); base_rot(o)
    return l

# ---------------- background life ----------------
LIFE = dict(birds=[], leaves=[], motes=[], rings=[], bubbles=[], sway=[], shafts=[], kelp=[], caust=[])
def bird(name, s=1.0, col="2a2a35"):
    body = boxes(name, [cbox((0, 0, 0), (0.34 * s, 0.13 * s, 0.12 * s), M(col)), cbox((0.2 * s, 0, 0.04 * s), (0.1 * s, 0.1 * s, 0.1 * s), M(col)),
                        cbox((0.27 * s, 0, 0.035 * s), (0.05 * s, 0.03 * s, 0.025 * s), M("e0a020")),
                        cbox((-0.2 * s, 0, 0.0), (0.12 * s, 0.1 * s, 0.025 * s), M(col))], shadow=False)
    wings = []
    for sg in (1, -1):
        w = boxes(name + ("wL" if sg > 0 else "wR"), [cbox((0, sg * 0.2 * s, 0), (0.18 * s, 0.4 * s, 0.02 * s), M(col))], shadow=False)
        w.parent = body; w.location = (0, sg * 0.06 * s, 0.03 * s); w["sg"] = sg; wings.append(tob(w))
    tob(body); return body, wings
def cam_pt(sx, sy, d):
    """world point at screen fraction (sx, sy) and depth d (m) for the base camera"""
    w = 2 * d * 18 / CB["lens"]; h = w * RY / RX
    return CB["loc"] + CB["fwd"] * d + CB["right"] * ((sx - 0.5) * w) + CB["up"] * ((sy - 0.5) * h)
def life_birds(n=3, d=(16, 26), sy=(0.72, 0.92), seed=1, s=1.6, col="2a2a35"):
    rs = random.Random(seed * 7 + SHOTN)
    for i in range(n):
        b, w = bird("lbird%d" % i, s, col)
        dd = rs.uniform(*d); y_ = rs.uniform(*sy); dirn = rs.choice((1, -1))
        b["p0"] = tuple(cam_pt(0.5 - dirn * 0.75, y_, dd)); b["p1"] = tuple(cam_pt(0.5 + dirn * 0.75, y_ + rs.uniform(-0.06, 0.06), dd))
        b["ph"] = rs.uniform(0, 6.3); b["sp"] = rs.uniform(0.8, 1.2); b["off"] = rs.uniform(-0.3, 0.1)
        LIFE["birds"].append((b, w))
def life_leaves(n=6, d=(2.5, 7.0), seed=2, s=0.07, band=True):
    rs = random.Random(seed * 11 + SHOTN)
    for i in range(n):
        o = cube_("lleaf%d" % i, s, M(rs.choice(["3f8f2a", "4a9a30", "6a9a20", "2f7020"])))
        sx = rs.choice((rs.uniform(-0.05, 0.22), rs.uniform(0.78, 1.05))) if band else rs.uniform(0, 1)
        o["p0"] = tuple(cam_pt(sx, rs.uniform(0.9, 1.25), rs.uniform(*d))); o["ph"] = rs.uniform(0, 6.3); o["v"] = rs.uniform(0.35, 0.6)
        LIFE["leaves"].append(o)
def life_motes(n=24, d=(1.5, 6.0), seed=3, col="fff0d8", s=(0.008, 0.016), emit=0.8):
    rs = random.Random(seed * 13 + SHOTN)
    for i in range(n):
        o = cube_("lmote%d" % i, rs.uniform(*s), M(col, emit, 0.7))
        o["p0"] = tuple(cam_pt(rs.uniform(0, 1), rs.uniform(0, 1), rs.uniform(*d))); o["ph"] = rs.uniform(0, 6.3)
        LIFE["motes"].append(o)
def ring(name, col="cfe6f5", emit=0.15, th=0.03, alpha=0.4):
    m = M(col, emit, alpha); it = []
    for (cx_, cy_, sx_, sy_) in ((0, 0.5, 1.0, th), (0, -0.5, 1.0, th), (0.5, 0, th, 1.0), (-0.5, 0, th, 1.0)):
        it.append(cbox((cx_, cy_, 0), (sx_, sy_, 0.006), m))
    return tob(boxes(name, it, shadow=False))
def life_rings(points, period=30, s0=0.5, grow=0.04, life=40, seed=4):
    """ripple rings around points (callables or tuples), spawned every period frames"""
    for i, p in enumerate(points):
        for k in range(3):
            r = ring("lring%d_%d" % (i, k)); r["src"] = i; r["t0"] = k * period // 1 - period + (i * 7) % period; r["per"] = period * 3
            r["s0"] = s0; r["g"] = grow; r["life"] = life; LIFE["rings"].append(r)
    LIFE["ring_src"] = points
def life_sway(prefixes, amp=3.0, hz=0.4):
    for p in prefixes:
        for o in objs(p):
            if o.type != "MESH": continue
            recenter(o, "bottom"); tob(o); base_rot(o); o["ph"] = random.Random(o.name).uniform(0, 6.3); o["amp"] = amp; o["hz"] = hz
            LIFE["sway"].append(o)
def life_bubbles(src, n=16, seed=5, rate=4, s=(0.02, 0.05), spread=0.12, rise=0.9):
    """a bubble stream from src (callable(f) or point)"""
    rs = random.Random(seed + SHOTN); bm = [M("ffffff", 0.5, 0.55), M("dff4ff", 0.5, 0.55)]
    for i in range(n):
        o = cube_("lbub%d_%d" % (seed, i), 1.0, bm[i % 2])
        o["t0"] = -i * rate; o["per"] = n * rate; o["s"] = rs.uniform(*s); o["ph"] = rs.uniform(0, 6.3); o["dx"] = rs.uniform(-spread, spread)
        o["dy"] = rs.uniform(-spread, spread); o["rise"] = rise * rs.uniform(0.8, 1.2); o["src"] = len(LIFE.setdefault("bsrc", []))
        LIFE["bubbles"].append(o)
    LIFE["bsrc"].append(src)
def cube_(name, size, mat, loc=(0, 0, 0)):
    o = boxes(name, [cbox((0, 0, 0), (size, size, size), mat)], loc=loc, shadow=False); return tob(o)
def uw_life(center, warm=True, n_kelp=6, haze_k=0.45):
    """underwater shots less flat: weaker flat haze, warm light shafts, swaying kelp, motes, a rim light and caustic flicker"""
    for m in bpy.data.materials:
        if m.name.startswith("uw") and m.node_tree:
            for nd in m.node_tree.nodes:
                if nd.type == "EMISSION": nd.inputs["Strength"].default_value = haze_k
    cx, cy = center[0], center[1]
    fw = Vector((CB["fwd"].x, CB["fwd"].y, 0)).normalized(); rt = Vector((fw.y, -fw.x, 0))
    sh = flat("shaft_l", (1.0, 0.72, 0.42) if warm else (0.7, 0.9, 1.0), 1.0, 0.07)
    rs = random.Random(SHOTN * 3)
    for i in range(5):
        p_ = Vector((cx, cy, 0)) + rt * rs.uniform(-2.0, 2.0) + fw * rs.uniform(1.2, 3.2); w_ = rs.uniform(0.22, 0.5)
        o = boxes("lshaft%d" % i, [cbox((0, 0, -2.2), (w_, 0.04, 4.4), sh)], loc=(p_.x, p_.y, WATER_Z), shadow=False)
        o.rotation_euler = (math.radians(-12), math.radians(18), 0); base_rot(o); o["ph"] = rs.uniform(0, 6)
        try: o.visible_diffuse = False; o.visible_glossy = False; o.visible_shadow = False
        except Exception: pass
        LIFE["shafts"].append(tob(o))
    for i in range(n_kelp):
        p_ = Vector((cx, cy, 0)) + rt * rs.uniform(-2.6, 2.6) + fw * rs.uniform(1.0, 2.8); x, y = p_.x, p_.y; h = rs.uniform(1.0, 1.7)
        it = [cbox((0, 0, h * (k + 0.5) / 5), (0.09, 0.05, h / 5 * 1.02), M(rs.choice(["2f7a2a", "3a8a30", "28702a"]))) for k in range(5)]
        o = boxes("lkelp%d" % i, it, loc=(x, y, -2.0), shadow=False); o["ph"] = rs.uniform(0, 6.3); LIFE["kelp"].append(tob(o))
    life_motes(28, (1.0, 4.5), 9, "fff0d8" if warm else "e0f4ff", (0.008, 0.018), 0.7)
    rp = Vector((cx, cy, -0.6)) + fw * 1.6 - rt * 0.5
    rl = light(tuple(rp), 120, (1.0, 0.7, 0.4) if warm else (0.6, 0.85, 1.0), 0.6, "uw_rim"); tlight(rl); LIFE["caust"].append(rl)
    for o in (rl,):
        try: o.visible_camera = False; o.visible_glossy = False
        except Exception: pass
    ul = bpy.data.objects.get("uwlight")
    if ul: tlight(ul); LIFE["caust"].append(ul)
def life_step(f):
    t = (f - 1) / FPS
    for b, w in LIFE["birds"]:
        s = cl((f - 1) / 130.0 * b["sp"] + b["off"] + 0.15)
        p = Vector(b["p0"]).lerp(Vector(b["p1"]), s); p.z += 0.25 * math.sin(t * 2 + b["ph"])
        d = Vector(b["p1"]) - Vector(b["p0"])
        b.location = p; b.rotation_euler = Euler((0, 0, math.atan2(d.y, d.x)), "XYZ")
        glide = (int(f // 18) + int(b["ph"])) % 3 == 0; a = 0.15 if glide else 0.75
        for wg in w: wg.rotation_euler = Euler((wg["sg"] * a * math.sin(2 * math.pi * 4.0 * f / FPS + b["ph"]), 0, 0), "XYZ")
    for o in LIFE["leaves"]:
        x, y, z = o["p0"]; a = t * o["v"]
        o.location = (x + 0.5 * a + 0.25 * math.sin(a * 2.4 + o["ph"]), y + 0.15 * math.cos(a * 1.9 + o["ph"]), z - 0.55 * a - 0.08 * math.sin(a * 3.1))
        o.rotation_euler = (a * 3.1 + o["ph"], a * 1.7, a * 2.3)
    for o in LIFE["motes"]:
        x, y, z = o["p0"]
        o.location = (x + 0.05 * wv(t, 0.2, o["ph"]), y + 0.03 * wv(t, 0.17, o["ph"] + 2), z + 0.03 * t + 0.03 * wv(t, 0.3, o["ph"]))
    src = LIFE.get("ring_src", [])
    for r in LIFE["rings"]:
        p = src[r["src"]]; p = Vector(p(f) if callable(p) else p)
        a = (f - r["t0"]) % r["per"]
        fade = cl(1 - a / float(r["life"])); s = r["s0"] + r["g"] * a
        r.location = (p.x, p.y, WATER_Z + 0.02)
        r.scale = ((s * (0.3 + 0.7 * fade), s * (0.3 + 0.7 * fade), 1) if fade > 0 else (0.001, 0.001, 1))
    for o in LIFE["sway"]:
        r0 = base_rot(o); o.rotation_euler = (r0.x + math.radians(o["amp"]) * wv(t, o["hz"], o["ph"]), r0.y + math.radians(o["amp"] * 0.8) * wv(t, o["hz"] * 0.8, o["ph"] + 1), r0.z)
    bsrc = LIFE.get("bsrc", [])
    for o in LIFE["bubbles"]:
        a = (f - o["t0"]) % o["per"]; p = bsrc[o["src"]]; p0 = Vector(p(f - a) if callable(p) else p)
        pz = p0.z + o["rise"] * (0.03 * a + 0.0006 * a * a) / 1.0
        pos = Vector((p0.x + o["dx"] + 0.03 * math.sin(a * 0.4 + o["ph"]), p0.y + o["dy"], min(WATER_Z - 0.02, pz)))
        s = o["s"] * cl(a / 3.0 + 0.2) * (0.001 if pz > WATER_Z - 0.03 else 1)
        o.location = pos; o.scale = (s, s, s * 0.9)
    for o in LIFE["shafts"]:
        r0 = base_rot(o); o.rotation_euler = (r0.x + math.radians(1.5) * wv(t, 0.2, o["ph"]), r0.y + math.radians(2) * wv(t, 0.15, o["ph"] + 1), 0)
    for o in LIFE["kelp"]:
        o.rotation_euler = (math.radians(7) * wv(t, 0.35, o["ph"]), math.radians(5) * wv(t, 0.28, o["ph"] + 1), 0)
    for L_ in LIFE["caust"]:
        lpow(L_, 1.0 + 0.12 * wv(t, 1.3, 0.5) + 0.08 * wv(t, 2.7, 1.7))
