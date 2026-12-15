# Animation test for "JJ and Mikey SWAPPED BODIES?!" (unofficial Maizen fan work): shots 1-5 (0:00-0:15) of shotlist_v2,
# animated (not key frames): every shot has a moving camera, breathing/fidgeting characters with anticipation and overshoot,
# blinks (3 frames), eye darts every 0.5-1 s, face changes per beat, background life (bubbles, birds, leaves, ripples, motes).
# Re-uses sb_scene.py (set, props, rig, faces, grades) up to its "run the shot" part, and sb_shots.py helpers.
# Method: phase 1 computes the full state (pose bones, face properties, objects, camera, lights) for every needed frame with no
#         animation data present (so settle/aim/head_c read the true pose); phase 2 writes those states as LINEAR keys on every
#         frame (+1 frame each side for motion blur); phase 3 renders the frames (Cycles, motion blur, OIDN, persistent data).
# env: SHOT = a<shot>_<first>_<last>[_<step>] local frames (1-based), e.g. a1_1_18 ; SAMP, RX, RY ; RIG_BLEND
# output: OUTDIR/f_<global frame 0001..0360>.png, log lines RIGLOG FRAME_SECONDS <global> <s>
import os, sys, math, time, random
SPEC = os.environ.get("SHOT", "a1_1_3")
_p = SPEC.lstrip("a").split("_")
ANIM_SHOT, F0, F1 = int(_p[0]), int(_p[1]), int(_p[2]); STEP = int(_p[3]) if len(_p) > 3 else 1
os.environ["SHOT"] = "sb%02d" % ANIM_SHOT
_HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(_HERE, "sb_scene.py")).read().split("# ---------------- run the shot ----------------")[0]
exec(compile(_src, "sb_scene.py[setup]", "exec"), globals())
for ch in (JJ, MK): hide(ch)
exec(compile(open(os.path.join(HERE, "sb_shots.py")).read(), "sb_shots.py", "exec"), globals())
log("ANIM shot", ANIM_SHOT, "frames", F0, F1, "step", STEP, "samples", SAMP, RX, RY)

RFRAMES_ENV = set(range(F0, F1 + 1, STEP))
SHOT_START = {1: 0, 2: 72, 3: 120, 4: 216, 5: 288}      # global frame offset (0:00, 0:03, 0:05, 0:09, 0:12 at 24 fps)
SHOT_LEN = {1: 72, 2: 48, 3: 96, 4: 72, 5: 72}
FPS = 24.0

# ---------------- render settings (clean 1280x720) ----------------
sc.cycles.samples = SAMP
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.025
sc.cycles.adaptive_min_samples = 16
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
try: sc.cycles.denoising_prefilter = "ACCURATE"
except Exception: pass
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transparent_max_bounces = 16
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.5
try: sc.render.use_persistent_data = True
except Exception: pass
try: sc.cycles.use_auto_tile = True
except Exception: pass
try: bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
except Exception as e: log("interp pref", e)

# ---------------- small maths ----------------
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def sm(x): x = cl(x); return x * x * (3 - 2 * x)
def seg(f, a, b): return sm((f - a) / float(b - a))
def lerp(a, b, x): return a + (b - a) * x
def back(x, s=1.70158):           # ease-out with overshoot
    x = cl(x) - 1.0; return 1 + (s + 1) * x ** 3 + s * x ** 2
def segb(f, a, b, s=1.70158): return back((f - a) / float(b - a), s)
def wv(t, hz, ph=0.0): return math.sin(2 * math.pi * hz * t + ph)
def blink_at(f, starts):          # 3-frame blink: half, closed, half
    for b in starts:
        d = f - b
        if d == 0: return 0.6
        if d == 1: return 1.0
        if d == 2: return 0.45
    return 0.0
def dart(f, sched, tr=2.0):       # eye darts: [(frame, (x, y)), ...] -> snappy 2-frame moves
    cur = sched[0][1]
    for i in range(1, len(sched)):
        fr, tgt = sched[i]
        if f >= fr:
            x = cl((f - fr + 1) / tr); prev = sched[i - 1][1]
            cur = (lerp(prev[0], tgt[0], x), lerp(prev[1], tgt[1], x))
    return cur
def follow(f, sched, lag=8, dur=10):   # head follows the eyes 6-12 frames later, smooth
    cur = sched[0][1]
    for i in range(1, len(sched)):
        fr, tgt = sched[i]; x = seg(f, fr + lag, fr + lag + dur); prev = cur
        cur = tuple(lerp(prev[k], tgt[k], x) for k in range(len(tgt)))
    return cur

# ---------------- pose parameters (blendable) ----------------
PZ = dict(rf=0.0, ro=0.0, re=0.0, lf=0.0, lo=0.0, le=0.0, gl=0.0, gr=0.0, kl=0.0, kr=0.0, ol=0.0, orr=0.0,
          cy=0.0, cz=0.0, cx=0.0, ht=0.0, hn=0.0, hl=0.0)
def Pz(**k):
    d = dict(PZ); d.update(k); return d
def pmix(a, b, x): return {k: a[k] + (b[k] - a[k]) * x for k in PZ}
def padd(a, **k):
    d = dict(a)
    for kk, v in k.items(): d[kk] += v
    return d
def apply(ch, p):
    reset(ch)
    armR(ch, p["rf"], p["ro"], p["re"]); armL(ch, p["lf"], p["lo"], p["le"])
    legs(ch, p["gl"], p["gr"], p["kl"], p["kr"], p["ol"], p["orr"])
    if p["cy"]: rot(ch, "Chest", "Y", p["cy"])
    if p["cz"]: rot(ch, "Chest", "Z", p["cz"])
    if p["cx"]: rot(ch, "Chest", "X", p["cx"])
    headrot(ch, p["ht"], p["hn"], p["hl"])
STAND = Pz(rf=4, ro=4, lf=-3, lo=4)
def breathe(p, t, hz=0.28, amp=1.6, ph=0.0):
    """breathing idle: chest and shoulders rise and fall, tiny head counter-motion"""
    b = wv(t, hz, ph)
    return padd(p, cy=-amp * b * 0.6, ro=amp * 0.8 * b, lo=amp * 0.8 * b, hn=amp * 0.4 * b)

# ---------------- faces per frame (no slabs created here) ----------------
def props(ch, **kw):
    a = ch["arm"]
    for k, v in kw.items(): a["face_" + k] = float(v)
def face_rig(ch, who, mood, look=(0, 0), blink=0.0, mouth=None, lid_add=0.0):
    e, lids, tilt, ps, bl = RIGMOOD[mood]
    face(ch, eyes=e, pupil=look, pupil_scale=ps, lids=(min(1.0, lids[0] + lid_add), lids[1]), lid_tilt=tilt, blink=max(bl, blink))
    kw = JJMOUTH.get(mouth or mood)
    if ch["tag"] != "Mikey":
        if kw is None: props(ch, mouth_width=0)
        else: props(ch, **kw)
def face_dot(ch, mood, blink=0.0, mouth=None, eye_y=0.0, extra=None):
    kw = dict(DOTMOOD.get(mood, {}))
    kw["blink"] = max(kw.get("blink", 0.0), blink); kw["eye_y"] = eye_y
    kw.update(MKMOUTH.get(mouth or mood, {}))
    if extra: kw.update(extra)
    props(ch, **kw)
def mk_dots(ch, mood):
    """Mikey's black dot eyes on another body (JJ's): two centred slabs we can scale (blink) and shift (darts)"""
    root, col = FACE[ch["tag"]]["root"], ch["col"]
    w, h = DOTSTATIC.get(mood, (1, 1)); w, h = w * 1.2, h * 1.2
    blk_ = M("070707"); obs = []
    for nm, x0, x1 in (("adotR", 1.0, 1.0 + w), ("adotL", 7.0 - w, 7.0)):
        o = slab(nm + "_" + ch["tag"], x0, x1, -4.6 - h / 2, -4.6 + h / 2, -0.14, -0.03, blk_, root, col, rot=1e-6)
        o["base"] = tuple(o.location); obs.append(o)
    return obs

# ---------------- tracking: what phase 2 keys ----------------
TRACK_OB, TRACK_LIGHT, TRACK_CH = [cam], [], []
def tob(o): TRACK_OB.append(o); return o
def tlight(o): TRACK_LIGHT.append(o); return o
def tch(ch):
    if ch not in TRACK_CH: TRACK_CH.append(ch)
    return ch
def cube(name, size, mat, loc=(0, 0, 0), shadow=False):
    o = boxes(name, [cbox((0, 0, 0), (size, size, size), mat)], loc=loc, shadow=shadow); return tob(o)
def cam_set(pos, tgt, lens, fstop=None, focus=None, roll=0.0):
    shot_cam(pos, tgt, lens, fstop, focus, roll)

def bird(name, s=1.0, col="2a2a35"):
    body = boxes(name, [cbox((0, 0, 0), (0.34 * s, 0.13 * s, 0.12 * s), M(col)), cbox((0.2 * s, 0, 0.04 * s), (0.1 * s, 0.1 * s, 0.1 * s), M(col)),
                        cbox((0.27 * s, 0, 0.035 * s), (0.05 * s, 0.03 * s, 0.025 * s), M("e0a020")),
                        cbox((-0.2 * s, 0, 0.0), (0.12 * s, 0.1 * s, 0.025 * s), M(col))], shadow=False)
    wings = []
    for sg in (1, -1):
        w = boxes(name + ("wL" if sg > 0 else "wR"), [cbox((0, sg * 0.2 * s, 0), (0.18 * s, 0.4 * s, 0.02 * s), M(col))], shadow=False)
        w.parent = body; w.location = (0, sg * 0.06 * s, 0.03 * s); w["sg"] = sg; wings.append(tob(w))
    tob(body); body["wings"] = [w.name for w in wings]
    return body, wings
def fly(body, wings, pos, heading, f, hz=4.0, ph=0.0, glide=False):
    body.location = Vector(pos); body.rotation_euler = Euler((0, 0, heading), "XYZ")
    a = 0.15 if glide else 0.75
    for w in wings: w.rotation_euler = Euler((w["sg"] * a * math.sin(2 * math.pi * hz * f / FPS + ph), 0, 0), "XYZ")
def leaf(name, s=0.09, col=None):
    return cube(name, s, M(col or random.choice(["3f8f2a", "4a9a30", "6a9a20", "2f7020"])), shadow=False)
def ring(name, col="dff4ff", emit=0.5, th=0.05):
    m = M(col, emit, 0.85); it = []
    for (cx_, cy_, sx_, sy_) in ((0, 0.5, 1.0, th), (0, -0.5, 1.0, th), (0.5, 0, th, 1.0), (-0.5, 0, th, 1.0)):
        it.append(cbox((cx_, cy_, 0), (sx_, sy_, 0.012), m))
    return tob(boxes(name, it, shadow=False))

# =====================================================================================================================
# SHOT 1 (72 f): HOOK. Underwater MCU, sunset light. JJ's body sinking with Mikey's huge black dot eyes, slow-motion flail,
# mouth trailing bubbles, 'mmph' + burst. Camera: slow push-in + downward sink drift. Light shafts, kelp, motes.
# =====================================================================================================================
def setup1():
    grade("sunset")
    g = {}
    jx, jy = DEEP
    tch(JJ)
    apply(JJ, flail1(0.0)); put(JJ, jx, jy, 0, floor=-2.55, pitch=-8)
    g["z0"] = JJ["arm"].location.z
    g["hoff"] = head_c(JJ).z - g["z0"]
    for s in ("R", "L"): P(JJ, s + "_Eye").scale = (0, 1, 0)
    g["dots"] = mk_dots(JJ, "scared")
    for o in g["dots"]: tob(o)
    cam_state1(1, g)
    underwater(tint=(0.5, 0.78, 0.76), haze=(0.03, 0.07, 0.065))
    uwl = bpy.data.objects.get("uwlight"); uwl.location = (jx, jy - 0.6, WATER_Z - 0.05)
    # bubbles: a trail from the mouth (one every 3 frames, pre-rolled), a small 'mmph' burst and the big end burst
    rs = random.Random(31); B_ = []
    bm = [M("ffffff", 0.5, 0.55), M("dff4ff", 0.5, 0.55)]
    for i, sp in enumerate(range(-42, 76, 3)): B_.append(dict(t0=sp, s=rs.uniform(0.03, 0.06), ph=rs.uniform(0, 6.3), k=rs.uniform(0.8, 1.2), burst=None))
    for i in range(10): B_.append(dict(t0=35 + rs.randint(0, 2), s=rs.uniform(0.03, 0.07), ph=rs.uniform(0, 6.3), k=rs.uniform(0.9, 1.4),
                                       burst=(rs.uniform(-0.012, 0.012), rs.uniform(-0.02, -0.005), rs.uniform(0.008, 0.02))))
    for i in range(26): B_.append(dict(t0=61 + rs.randint(0, 3), s=rs.uniform(0.05, 0.12), ph=rs.uniform(0, 6.3), k=rs.uniform(1.0, 1.6),
                                       burst=(rs.uniform(-0.03, 0.03), rs.uniform(-0.05, -0.02), rs.uniform(0.01, 0.03))))
    for i, b in enumerate(B_): b["ob"] = cube("bub%d" % i, 1.0, bm[i % 2])
    g["bub"] = B_
    # light shafts from the surface (warm), kelp strands behind, floating motes
    sh = flat("shaft", (1.0, 0.72, 0.42), 1.1, 0.06)
    g["shafts"] = []
    for i, (dx, dy, w_) in enumerate(((-1.3, 1.6, 0.35), (-0.4, 2.2, 0.22), (0.7, 1.4, 0.3), (1.6, 2.4, 0.4), (0.1, 3.2, 0.5))):
        o = boxes("shaft%d" % i, [cbox((0, 0, -2.2), (w_, 0.04, 4.4), sh)], loc=(jx + dx, jy + dy, WATER_Z), shadow=False)
        o.rotation_euler = (math.radians(-12), math.radians(18), 0); o["r0"] = (math.radians(-12), math.radians(18))
        try: o.visible_diffuse = False; o.visible_glossy = False
        except Exception: pass
        g["shafts"].append(tob(o))
    g["kelp"] = []
    rk = random.Random(5)
    for i in range(7):
        x = jx + rk.uniform(-2.2, 2.2); y = jy + rk.uniform(1.2, 2.6); h = rk.uniform(1.0, 1.7)
        it = [cbox((0, 0, h * (k + 0.5) / 5), (0.09, 0.05, h / 5 * 1.02), M(rk.choice(["2f7a2a", "3a8a30", "28702a"]))) for k in range(5)]
        o = boxes("kelp%d" % i, it, loc=(x, y, -1.95), shadow=False); o["ph"] = rk.uniform(0, 6.3); g["kelp"].append(tob(o))
    g["motes"] = []
    rm = random.Random(9)
    for i in range(36):
        o = cube("mote%d" % i, rm.uniform(0.008, 0.018), M("fff0d8", 0.8, 0.7))
        o["p0"] = (jx + rm.uniform(-1.6, 1.6), jy + rm.uniform(-1.6, 1.5), rm.uniform(-1.8, -0.2)); o["ph"] = rm.uniform(0, 6.3)
        g["motes"].append(o)
    return g
def flail1(t, panic=0.0):
    w = 0.45 + 0.35 * panic
    return Pz(rf=20 + 18 * wv(t, w), ro=135 + 22 * wv(t, w, 1.0) + 18 * panic, re=0.6 + 0.35 * wv(t, w, 2.0),
              lf=10 + 18 * wv(t, w, 2.2), lo=125 + 22 * wv(t, w, 3.0) + 18 * panic, le=0.7 + 0.35 * wv(t, w, 0.5),
              gl=28 + 14 * wv(t, 0.6), gr=-18 - 14 * wv(t, 0.6), kl=0.6 + 0.3 * wv(t, 0.6, 1.0), kr=0.3 + 0.3 * wv(t, 0.6, 2.5),
              cy=-6 + 4 * wv(t, 0.3), ht=6 * wv(t, 0.25), hl=4 * wv(t, 0.2, 1.0))
def sink1(f, g):
    t = (f - 1) / FPS
    return g["z0"] + 0.30 - 0.55 * (cl(t / 3.0) ** 1.1) + 0.03 * wv(t, 0.45, 1.5)
def cam_state1(f, g):
    t = (f - 1) / FPS; jx, jy = DEEP
    zc = sink1(f, g) + g["hoff"] - 0.12
    d = 2.45 - 0.55 * sm(t / 3.0)
    pos = (jx + 0.14 - 0.10 * t / 3.0 + 0.015 * wv(t, 0.3), jy - d, zc + 0.05 + 0.02 * wv(t, 0.25, 1.0))
    cam_set(pos, (jx + 0.02, jy, zc + 0.02), 50, 2.8, d, roll=1.5 * wv(t, 0.2))
def state1(f, g):
    t = (f - 1) / FPS; jx, jy = DEEP
    panic = seg(f, 56, 62)
    p = flail1(t, panic)
    p["hn"] += -6 * seg(f, 1, 20)
    apply(JJ, p)
    for s in ("R", "L"): P(JJ, s + "_Eye").scale = (0, 1, 0)
    z = sink1(f, g)
    put(JJ, jx + 0.04 * wv(t, 0.3), jy, 5 * wv(t, 0.2), pitch=-8 + 3 * wv(t, 0.33), roll=3 * wv(t, 0.27, 1.0), z=z)
    # mouth: 'mmph' (closed) f28-34, reopen with a burst, scream at the end
    mo = 0.72 + 0.22 * wv(t, 1.1)
    mo = lerp(mo, 0.12, seg(f, 26, 29) * (1 - seg(f, 33, 35)))
    mo = lerp(mo, 1.0, panic)
    props(JJ, mouth_width=lerp(3, 4, panic), mouth_open=mo, tongue=0.5, mouth_x=0, mouth_y=0, mouth_smile=0)
    # dot eyes: huge, trembling, darting up toward the light, blinking (3 frames)
    look = dart(f, [(0, (0.0, 0.35)), (17, (-0.35, 0.15)), (31, (0.05, 0.45)), (45, (0.35, 0.2)), (58, (0.0, 0.5))])
    bl = blink_at(f, [22, 50])
    squint = seg(f, 26, 29) * (1 - seg(f, 33, 35))          # squeezes the eyes on 'mmph'
    s_ = 1.0 + 0.07 * wv(t, 2.3) + 0.18 * panic
    for o in g["dots"]:
        bx, by, bz = o["base"]
        o.location = (bx + look[0], by, bz + look[1]); o.scale = (s_, 1, max(0.08, s_ * (1 - 0.92 * bl) * (1 - 0.6 * squint)))
    cam_state1(f, g)
    # bubbles
    bpy.context.view_layer.update()
    for b in g["bub"]:
        a = f - b["t0"]; o = b["ob"]
        tz = sink1(max(1, b["t0"]), g) + g["hoff"] - 0.13
        m0 = Vector((jx + 0.10, jy - 0.30, tz - 0.02))      # right mouth corner, in front of the face
        if a < 0: o.location = m0; o.scale = (0.001,) * 3; continue
        if b["burst"]:
            vx, vy, vz = b["burst"]
            p_ = m0 + Vector((vx * a + 0.30 * (1 - math.exp(-a / 4.0)), vy * a, vz * a + 0.0009 * a * a * b["k"]))
        else:
            p_ = m0 + Vector((0.03 * math.sin(a * 0.35 + b["ph"]) + 0.50 * (1 - math.exp(-a / 4.0)), -0.004 * a, (0.008 * a + 0.00030 * a * a) * b["k"]))
        if p_.z > WATER_Z - 0.02: p_.z = WATER_Z - 0.02
        s = b["s"] * cl(a / 2.0 + 0.2) * (1 + 0.08 * math.sin(a * 0.9 + b["ph"]))
        o.location = p_; o.scale = (s, s, s * 0.9); o.rotation_euler = (0.2 * math.sin(a * 0.2 + b["ph"]), 0.1 * a * 0.05, a * 0.03)
    for i, o in enumerate(g["shafts"]):
        r0 = o["r0"]; o.rotation_euler = (r0[0] + math.radians(1.5) * wv(t, 0.2, i), r0[1] + math.radians(2.0) * wv(t, 0.15, i * 1.3), 0)
    for o in g["kelp"]:
        o.rotation_euler = (math.radians(7) * wv(t, 0.35, o["ph"]), math.radians(5) * wv(t, 0.28, o["ph"] + 1), 0)
    for o in g["motes"]:
        x, y, z = o["p0"]; o.location = (x + 0.06 * wv(t, 0.2, o["ph"]), y + 0.03 * wv(t, 0.17, o["ph"] + 2), z + 0.05 * t + 0.03 * wv(t, 0.3, o["ph"]))

# =====================================================================================================================
# SHOT 2 (48 f): HOOK. CU 85 mm, hourglass on the dock post: the last grains fall, faint purple glow pulses, water-sparkle
# bokeh in the foreground twinkles. Camera: slow push + drift. (1-2 frame white flash cover is added in the edit.)
# =====================================================================================================================
def setup2():
    grade("sunset"); g = {}
    hg = hourglass(POST_TOP, level=0.03, running=False)
    lt = bpy.data.objects.get("hg_glow"); g["glow"] = tlight(lt); g["e0"] = lt.data.energy * 2.0
    sand = flat("sand_anim", s2l("e8c070"), 0.0)
    b_ = sand.node_tree.nodes["Principled BSDF"]; b_.inputs["Emission Color"].default_value = (0.75, 0.35, 1.0, 1); b_.inputs["Emission Strength"].default_value = 0.35
    px_, py_, pz_ = POST_TOP
    g["top"] = boxes("topsand", [cbox((0, 0, 0.004), (0.145, 0.145, 0.008), sand)], loc=(px_, py_, pz_ + 0.197), shadow=True); tob(g["top"])
    g["cone"] = boxes("topcone", [cbox((0, 0, 0.004), (0.05, 0.05, 0.008), sand)], loc=(px_, py_, pz_ + 0.205), shadow=False); tob(g["cone"])
    rs = random.Random(12); g["grains"] = []
    for i in range(18):
        o = cube("grain%d" % i, 0.008, sand); o["ph"] = rs.uniform(0, 1); o["dx"] = rs.uniform(-0.004, 0.004); o["dy"] = rs.uniform(-0.004, 0.004)
        g["grains"].append(o)
    g["pile"] = boxes("pile", [cbox((0, 0, 0.006), (0.035, 0.035, 0.012), sand)], loc=(px_, py_, pz_ + 0.036 + 0.97 * 0.115), shadow=False); tob(g["pile"])
    # foreground water sparkle (defocused, twinkling)
    rb = random.Random(4); g["spk"] = []
    cam_state2(1, g)
    cf = cam.matrix_world.to_3x3()
    for i in range(10):
        d = rb.uniform(1.05, 1.35); sx = rb.uniform(-0.48, 0.48); sy = rb.uniform(-0.47, -0.30)
        w = 2 * d * 18 / 85.0; h = w * RY / RX
        p = cam.location + cf @ Vector((sx * w, sy * h, -d))
        o = cube("spark%d" % i, rb.uniform(0.0015, 0.0025), M(rb.choice(["fff2c8", "ffe0a0", "ffd890"]), 3.0))
        o["p0"] = tuple(p); o["ph"] = rb.uniform(0, 6.3); o["hz"] = rb.uniform(0.6, 1.6); g["spk"].append(o)
    return g
def cam_state2(f, g):
    t = (f - 1) / FPS; x = sm(t / 2.0)
    tgt = Vector((POST_TOP[0], POST_TOP[1], 1.165))
    p0 = Vector(HG_CAM); d = (tgt - p0)
    pos = p0 + d * (0.16 * x) + Vector((0.03 * x, -0.02 * x, 0.012 * wv(t, 0.4)))
    cam_set(pos, tgt + Vector((0.004 * wv(t, 0.3), 0, 0)), 85, 2.8, (tgt - pos).length)
def state2(f, g):
    t = (f - 1) / FPS
    cam_state2(f, g)
    px_, py_, pz_ = POST_TOP
    k = 1.0 - 0.75 * (f - 1) / 47.0
    g["top"].scale = (1.0, 1.0, max(0.05, k)); g["cone"].scale = (k, k, max(0.05, k))
    g["cone"].location = (px_, py_, pz_ + 0.197 + 0.008 * k)
    for o in g["grains"]:
        ph = (t * 3.2 + o["ph"]) % 1.0
        live = f < 44 or o["ph"] < 0.35            # the stream thins to a few grains at the end
        z = pz_ + 0.19 - ph * 0.045
        o.location = (px_ + o["dx"], py_ + o["dy"], z); s = 1.0 if live else 0.001
        o.scale = (s, s, s * (1.6 if ph < 0.8 else 1.0))
    g["pile"].scale = (1 + 0.15 * wv(t, 3.0), 1 + 0.15 * wv(t, 3.0, 1), 1 + 0.4 * wv(t, 2.3))
    g["glow"].data.energy = g["e0"] * (0.75 + 0.35 * wv(t, 1.2) + 0.12 * wv(t, 3.1, 1.0))
    for o in g["spk"]:
        x, y, z = o["p0"]; tw = max(0.0, wv(t, o["hz"], o["ph"])) ** 3
        s = 0.1 + 1.0 * tw; o.location = (x + 0.004 * wv(t, 0.5, o["ph"]), y, z); o.scale = (s, s, s)

# =====================================================================================================================
# SHOT 3 (96 f): AERIAL establishing reveal. Crane down + forward: forest -> pond (island, lily pads) -> JJ's house.
# Birds cross frame, leaves drift, a fish jumps and ripples spread, clouds drift; JJ on the dock and Mikey floating move.
# =====================================================================================================================
def bez(a, b, c, x): return a * (1 - x) ** 2 + b * 2 * x * (1 - x) + c * x * x
def setup3():
    grade("day"); g = {}
    tch(JJ); tch(MK)
    apply(JJ, Pz(lf=30, lo=6, le=0.3, rf=6, ro=4, re=0.2)); mind(JJ, "JJ", "happy"); put(JJ, JJ_DOCK[0], JJ_DOCK[1], -90)
    bow(JJ, side="L", arrow=False)
    pose(MK, "float_back"); mind(MK, "MK", "sleepy"); put(MK, -12.7, -3.3, 90, floor=WATER_Z - 0.25, pitch=-90)
    g["mkz"] = MK["arm"].location.z
    uvbox("target", (B, B, B), (ISLAND_C[0] - 0.9, ISLAND_C[1], 0), MAT["target"])
    g["birds"] = []
    rs = random.Random(8)
    for i in range(6):
        b, w = bird("bird%d" % i, 2.2); b["off"] = (rs.uniform(-2.5, 2.5), rs.uniform(-2.5, 2.5), rs.uniform(-1.0, 1.0)); b["ph"] = rs.uniform(0, 6.3)
        g["birds"].append((b, w))
    g["leaves"] = []
    for i in range(30):
        o = leaf("leaf%d" % i, 0.32); src = random.Random(100 + i)
        tx, ty = src.choice([(-3.4, -2.4), (-1.5, 6.6), (-12.0, 8.5), (-17.0, 7.0), (-8.0, 9.0)])
        o["p0"] = (tx + src.uniform(-2, 2), ty + src.uniform(-2, 2), src.uniform(4.0, 7.0)); o["ph"] = src.uniform(0, 6.3); o["v"] = src.uniform(0.6, 1.0)
        g["leaves"].append(o)
    g["rings"] = []
    for i, (cx_, cy_, t0) in enumerate(((-11.0, -10.5, 40), (-11.0, -10.5, 52), (-12.4, -3.6, 8), (-12.4, -3.6, 44), (-16.8, -6.0, 20))):
        r = ring("ring%d" % i, th=0.09); r["c"] = (cx_, cy_); r["t0"] = t0; g["rings"].append(r)
    g["fish"] = tob(fish((-11.0, -10.5, WATER_Z - 0.3), 30)); g["fish"].scale = (2.2, 2.2, 2.2)
    for c in CLOUDS: tob(c); c["p0"] = tuple(c.location)
    g["clouds"] = CLOUDS
    return g
def cam_state3(f, g):
    x = (f - 1) / 95.0; e = 0.5 - 0.5 * math.cos(math.pi * x)
    pos = bez(Vector((-24.0, -38.0, 31.0)), Vector((-14.0, -38.0, 23.0)), Vector((-2.5, -29.0, 15.5)), e)
    tgt = bez(Vector((-17.0, 17.0, 2.0)), Vector((-15.0, -6.0, 0.0)), Vector((-5.0, 1.0, 0.0)), e)
    cam_set(pos, tgt, 24)
def state3(f, g):
    t = (f - 1) / FPS
    cam_state3(f, g)
    # JJ: little bow draws on the dock (anticipation, draw, hold, release), breathing
    cyc = (f % 48) / 48.0
    d = seg(cyc, 0.15, 0.35) * (1 - seg(cyc, 0.7, 0.78))
    p = pmix(Pz(lf=30, lo=6, le=0.3, rf=6, ro=4, re=0.2), Pz(lf=90, le=0.0, rf=88, ro=-8, re=1.9, cz=6), d)
    apply(JJ, breathe(p, t)); face_rig(JJ, "JJ", "happy", blink=blink_at(f, [30, 80]))
    put(JJ, JJ_DOCK[0], JJ_DOCK[1], -90 + 4 * wv(t, 0.2))
    # Mikey: lazy float, bob and slow spin, lazy paddle
    pm = Pz(rf=0, ro=70 + 8 * wv(t, 0.4), re=0.2, lf=0, lo=70 + 8 * wv(t, 0.4, 1.0), le=0.2, gl=10 + 6 * wv(t, 0.5), gr=10 - 6 * wv(t, 0.5), kl=0.1, kr=0.1, ol=6, orr=6)
    apply(MK, pm); face_dot(MK, "sleepy", blink=blink_at(f, [50]))
    put(MK, -12.7 + 0.05 * t, -3.3, 90 + 3 * t, pitch=-90, z=g["mkz"] + 0.025 * wv(t, 0.5))
    # birds: a loose flock crossing the pond toward the house
    for i, (b, w) in enumerate(g["birds"]):
        ox, oy, oz = b["off"]; s = (f - 1) / 95.0
        pos = Vector((-28.0 + 34.0 * s + ox, -18.0 + 14.0 * s + oy, 9.0 + oz + 0.3 * math.sin(t * 2 + b["ph"])))
        fly(b, w, pos, math.atan2(14.0, 34.0), f, 3.5 + 0.3 * i, b["ph"], glide=((f // 20 + i) % 3 == 0))
    for o in g["leaves"]:
        x, y, z = o["p0"]; a = t * o["v"]
        o.location = (x + 1.8 * a + 0.4 * math.sin(a * 2.0 + o["ph"]), y - 0.8 * a + 0.3 * math.cos(a * 1.7 + o["ph"]), max(0.1, z - 0.9 * a))
        o.rotation_euler = (a * 3.0 + o["ph"], a * 2.0, a * 1.3)
    for r in g["rings"]:
        a = f - r["t0"]; cx_, cy_ = r["c"]; r.location = (cx_, cy_, WATER_Z + 0.02)
        if a < 0: r.scale = (0.001, 0.001, 1); continue
        s = 0.4 + 0.07 * a; fade = cl(1 - a / 40.0); r.scale = (s * (0.2 + 0.8 * fade) if fade > 0 else 0.001,) * 2 + (1,)
        if fade <= 0: r.scale = (0.001, 0.001, 1)
    # fish jump: f38-52 arc out of the water
    fj = cl((f - 38) / 14.0); fo = g["fish"]
    fo.location = (-11.0 - 0.9 * fj, -10.5 + 0.5 * fj, WATER_Z - 0.3 + (1.6 * math.sin(math.pi * fj) if 0 < fj < 1 else 0) + (0.0 if 0 < fj < 1 else -0.3))
    fo.rotation_euler = (0, math.radians(-60 + 120 * fj), math.radians(150))
    for c in g["clouds"]:
        x, y, z = c["p0"]; c.location = (x + 1.2 * t, y, z)

# =====================================================================================================================
# SHOT 4 (72 f): WS from the bank, 35 mm, reeds in the foreground, slow orbit ~8 deg/s. JJ on the dock: idle glance,
# anticipation, big stretch (overshoot), flex the bow arm 'HAH!', wince, rubs the arm and checks nobody saw.
# Mikey floats on his back among lily pads in the background. Birds, ripples, a drifting leaf.
# =====================================================================================================================
J4 = (-8.9, -7.75)
def setup4():
    grade("day"); g = {}
    tch(JJ); tch(MK)
    cam0 = (-3.6, -10.4, 1.62)
    g["face_dir"] = fac(J4, cam0[:2])
    apply(JJ, STAND); mind(JJ, "JJ", "happy"); put(JJ, J4[0], J4[1], g["face_dir"])
    g["eye0"] = eye_c(JJ).copy()
    g["cam0"] = Vector(cam0)
    pose(JJ, "stand")
    apply(JJ, Pz(rf=4, ro=4, lf=20, lo=8, le=0.3)); put(JJ, J4[0], J4[1], g["face_dir"])
    bow(JJ, side="L", arrow=False)
    pose(MK, "float_back"); mind(MK, "MK", "sleepy"); put(MK, -12.7, -3.3, 70, floor=WATER_Z - 0.25, pitch=-90)
    g["mkz"] = MK["arm"].location.z
    uvbox("target", (B, B, B), (ISLAND_C[0] - 0.9, ISLAND_C[1], 0), MAT["target"], math.radians(90))
    lily_pads([(-11.9, -2.6), (-13.4, -4.1), (-11.6, -4.6)], seed=41)
    # foreground reeds: candidates along the camera's arc, kept only if they stay in the outer screen bands (corners) or
    # off-screen for the whole orbit, so they never cross JJ or the middle of the frame (checked with the real camera)
    g["reeds"] = []
    c0 = g["cam0"]; R0 = (Vector((c0.x, c0.y, 0)) - Vector((J4[0], J4[1], 0))).length
    a0 = math.atan2(c0.y - J4[1], c0.x - J4[0])
    rr_ = random.Random(77); cand = []
    for i in range(90):
        a = a0 + math.radians(rr_.uniform(-40, 40)); rad = R0 - rr_.uniform(1.6, 2.8)
        x = J4[0] + math.cos(a) * rad; y = J4[1] + math.sin(a) * rad
        cand.append((x, y, rr_.uniform(0.6, 0.95)))
    ok = [True] * len(cand)
    for fs in (1, 10, 20, 30, 40, 50, 60, 72):
        cam_state4(fs, g)
        for i, (x, y, hh) in enumerate(cand):
            if not ok[i]: continue
            for zz in (0.0, hh):
                v = scr((x, y, zz))
                if v.z > 0 and 0.22 < v.x < 0.80 and v.y > -0.05: ok[i] = False
    keep = [c for c, k in zip(cand, ok) if k][:9]
    log("REEDS kept", len(keep), "of", len(cand))
    for i, (x, y, hmax) in enumerate(keep):
        it = []
        for k in range(4):
            dx, dy = rr_.uniform(-0.12, 0.12), rr_.uniform(-0.12, 0.12); hh = rr_.uniform(0.7, 1.0) * hmax
            it.append(cbox((dx, dy, hh / 2), (0.025, 0.025, hh), M(rr_.choice(["4a8a2a", "5a9a30", "3a7a22"]))))
            if rr_.random() < 0.5: it.append(cbox((dx, dy, hh + 0.05), (0.045, 0.045, 0.11), M("6b4423")))
        o = boxes("fgreed%d" % i, it, loc=(x, y, 0), shadow=False); o["ph"] = rr_.uniform(0, 6.3); g["reeds"].append(tob(o))
    g["birds"] = []
    for i in range(3):
        b, w = bird("bird%d" % i, 1.0); b["ph"] = i * 1.7; g["birds"].append((b, w))
    g["rings"] = []
    for i, t0 in enumerate((-20, 4, 28, 52)):
        r = ring("ring%d" % i, th=0.05); r["t0"] = t0; g["rings"].append(r)
    g["leaf"] = leaf("leafA", 0.1)
    return g
def cam_state4(f, g):
    t = (f - 1) / FPS
    ang = math.radians(-12 + 8.0 * t)
    c0 = g["cam0"]; v = c0 - Vector((J4[0], J4[1], c0.z))
    v2 = Vector((v.x * math.cos(ang) - v.y * math.sin(ang), v.x * math.sin(ang) + v.y * math.cos(ang), 0))
    pos = Vector((J4[0], J4[1], c0.z + 0.03 * wv(t, 0.3))) + v2 * (1.0 - 0.03 * t / 3.0)
    tgt = g["eye0"] + Vector((0, 0, -0.1))
    aim(pos, tgt, 35, 0.40 - 0.02 * t / 3.0, 0.62, 4.0, (tgt - pos).length)
def state4(f, g):
    t = (f - 1) / FPS
    cam_state4(f, g)
    idle = Pz(rf=4, ro=6, re=0.1, lf=20, lo=8, le=0.3)
    antic = Pz(rf=-28, ro=12, re=0.3, lf=-10, lo=10, le=0.3, kl=0.55, kr=0.55, gl=18, gr=18, cy=12, hn=8)
    stretch = Pz(rf=168, ro=10, re=0.1, lf=150, lo=10, le=0.2, cy=-10, hn=-12)
    flex = Pz(rf=0, ro=88, re=1.9, lf=20, lo=10, le=0.3, cz=-12, ht=-14, cy=-3)
    wince = Pz(rf=8, ro=58, re=2.0, lf=14, lo=10, le=0.3, cz=-4, cx=8, ht=-6, hl=10, cy=6)
    rub = Pz(rf=48, ro=-30, re=1.7, lf=14, lo=12, le=0.4, cy=4, cz=10, ht=16, hl=-4)
    if f < 12: p = idle
    elif f < 18: p = pmix(idle, antic, seg(f, 12, 18))
    elif f < 28: p = pmix(antic, stretch, segb(f, 18, 26, 1.4))
    elif f < 36: p = pmix(stretch, flex, segb(f, 28, 36, 1.8))
    elif f < 49: p = padd(flex, ro=6 * max(0, math.sin((f - 36) / 13.0 * 2 * math.pi * 2)), re=0.08 * math.sin((f - 36) / 13.0 * 2 * math.pi * 2))
    elif f < 53: p = pmix(flex, wince, segb(f, 49, 53, 2.2))
    elif f < 58: p = pmix(wince, rub, seg(f, 53, 58))
    else: p = padd(rub, ro=7 * math.sin((f - 58) / 24.0 * 2 * math.pi * 3), rf=4 * math.sin((f - 58) / 24.0 * 2 * math.pi * 3 + 1))
    # eyes first, head follows: Mikey (left) -> camera -> up (stretch) -> camera -> squeeze -> Mikey (did he see?) -> camera
    looks = [(0, (0.0, 0.0)), (6, (-0.5, -0.1)), (12, (0.0, 0.0)), (40, (0.35, 0.1)), (46, (0.0, 0.0)), (60, (-0.55, 0.0)), (68, (0.0, 0.0))]
    look = dart(f, looks)
    hturn = follow(f, [(0, (0.0,)), (6, (-14.0,)), (12, (0.0,)), (60, (-18.0,)), (68, (-4.0,))], lag=7, dur=8)[0]
    p = padd(p, ht=hturn)
    apply(JJ, breathe(p, t, 0.3, 1.4))
    if f < 12: mood, mouth = "happy", "happy"
    elif f < 18: mood, mouth = "determined", "neutral"
    elif f < 28: mood, mouth = "happy", "yawn"
    elif f < 38: mood, mouth = "laugh" if 30 <= f < 36 else "happy", "laugh" if 30 <= f < 36 else "happy"
    elif f < 49: mood, mouth = "happy", "happy"
    elif f < 58: mood, mouth = "strain", "strain"
    else: mood, mouth = "envy" if f < 64 else "soft", "envy" if f < 64 else "soft"
    face_rig(JJ, "JJ", mood, look=look, blink=blink_at(f, [10, 44, 63]), mouth=mouth)
    put(JJ, J4[0], J4[1], g["face_dir"])
    # Mikey floating
    pm = Pz(rf=0, ro=70 + 6 * wv(t, 0.4), re=0.2, lf=0, lo=70 + 6 * wv(t, 0.4, 1.0), le=0.2, gl=10 + 5 * wv(t, 0.5), gr=10 - 5 * wv(t, 0.5), kl=0.1, kr=0.1, ol=6, orr=6,
             ht=-10 + 10 * seg(f, 30, 40))
    apply(MK, pm); face_dot(MK, "sleepy", blink=blink_at(f, [26, 58]), mouth="yawn" if 34 <= f < 50 else "sleepy")
    put(MK, -12.7 + 0.03 * t, -3.3, 70 + 2.0 * t, pitch=-90, z=g["mkz"] + 0.025 * wv(t, 0.5))
    for i, (b, w) in enumerate(g["birds"]):
        s = (f - 1) / 71.0
        pos = Vector((-22.0 + 16.0 * s + i * 1.3, 2.0 + 3.0 * s - i * 0.9, 7.5 + i * 0.6 + 0.3 * math.sin(t * 2 + b["ph"])))
        fly(b, w, pos, math.atan2(3.0, 16.0), f, 4.0, b["ph"])
    for r in g["rings"]:
        a = f - r["t0"]; r.location = (-12.7 + 0.03 * t, -3.3, WATER_Z + 0.02)
        s = 0.9 + 0.05 * a; fade = cl(1 - a / 46.0)
        r.scale = ((s * (0.3 + 0.7 * fade),) * 2 + (1,)) if (a >= 0 and fade > 0) else (0.001, 0.001, 1)
    for o in g["reeds"]:
        o.rotation_euler = (math.radians(3.5) * wv(t, 0.45, o["ph"]), math.radians(3.0) * wv(t, 0.37, o["ph"] + 1.2), 0)
    lf_ = g["leaf"]; a = t
    lf_.location = (-6.6 - 0.6 * a + 0.25 * math.sin(a * 2.4), -8.9 + 0.2 * a, 2.6 - 0.75 * a + 0.1 * math.sin(a * 3.1))
    lf_.rotation_euler = (a * 3.1, a * 1.7, a * 2.3)

# =====================================================================================================================
# SHOT 5 (72 f): THREAT. MS at ground level by the tree, 50 mm f2: rack focus from JJ (background, on the dock) to the
# zombie's green hand on the bark (villager robe scrap on the wrist), slow push. The zombie leans out: a villager's soft
# GREEN eye + unibrow in a zombie face (villager mind). Longing, not menace: sighs, blinks, eye darts, brows rise.
# =====================================================================================================================
C5 = Vector((-3.70, 0.90, 1.45))           # west of the old spot: more parallax, JJ clears the zombie (screen right)
T5 = Vector((-3.416, -2.44, 1.35))           # trunk centre of the tree at block (-4, -3)
JJ5_H = 125.0                                # JJ 3/4 toward camera so his face reads in the background
def setup5():
    grade("day"); g = {}
    z = ZB(); tch(z); tch(JJ)
    g["zb"] = z
    # JJ in the background on the dock, bow ready
    apply(JJ, Pz(lf=30, lo=6, le=0.3, rf=6, ro=4, re=0.2)); mind(JJ, "JJ", "happy"); put(JJ, -9.0, -7.7, JJ5_H)
    bow(JJ, side="L", arrow=False)
    # zombie just right of the trunk (screen), face cheated 3/4 to camera and turned toward JJ (screen right); villager
    # mind (green eyes, unibrow); right hand on the bark
    pose(z, "touch"); mind(z, "VIL", "soft", look=(0.3, 0.3))
    g["unibrow"] = tob(bpy.data.objects.get("unibrow_x")); g["ub0"] = tuple(g["unibrow"].location)
    azT = math.atan2(T5.y - C5.y, T5.x - C5.x) - math.radians(13)
    Z0 = Vector((C5.x + 3.9 * math.cos(azT), C5.y + 3.9 * math.sin(azT)))
    g["fz"] = fac(tuple(Z0), (C5.x, C5.y)) - 25.0      # body leans toward the trunk; the head turns out toward JJ
    apply(z, zpose5(22)); put(z, Z0.x, Z0.y, g["fz"])
    grip = Vector((-3.916 + 0.11, -1.94 + 0.12, 1.35))     # fist over the trunk's camera-side NW corner, pressed on the front bark (overlaps the edge on screen)
    hnd = hand(z, "R")
    g["zpos"] = (Z0.x + grip.x - hnd.x, Z0.y + grip.y - hnd.y)
    put(z, g["zpos"][0], g["zpos"][1], g["fz"]); log("ZB grip", tuple(round(c, 3) for c in hand(z, "R")), "target", tuple(round(c, 3) for c in grip), "pos", g["zpos"])
    apply(z, zpose5(40)); put(z, g["zpos"][0], g["zpos"][1], g["fz"]); g["eye5"] = head_c(z) + Vector((0, 0, -0.04))
    apply(z, zpose5(22)); put(z, g["zpos"][0], g["zpos"][1], g["fz"])
    # robe scrap flap on the wrist (cloth swings)
    flap = boxes("robeflap", [cbox((0, 0, -0.09), (0.05, 0.13, 0.18), M("3f9a3a")), cbox((0, 0, -0.17), (0.052, 0.135, 0.025), M("e0b040"))], shadow=True)
    h = hand(z, "R"); flap.location = h + Vector((0, 0, 0.12)); attach(flap, z, "R_Arm_Item"); g["flap"] = tob(flap); g["flap_r0"] = tuple(flap.rotation_euler)
    # soft fill so the face (turned away from the sun) reads
    light((C5.x + 0.4, C5.y - 0.3, 2.0), 70, (1.0, 0.95, 0.88), 0.6, "face_fill")
    g["leaves"] = []
    for i in range(9):
        o = leaf("leaf%d" % i, 0.08); r_ = random.Random(300 + i)
        k = r_.uniform(4.6, 7.5); a_ = azT + math.radians(r_.uniform(-12, 22))      # behind the zombie: never over its face
        o["p0"] = (C5.x + k * math.cos(a_), C5.y + k * math.sin(a_), r_.uniform(2.0, 3.2)); o["ph"] = r_.uniform(0, 6.3); o["t0"] = r_.uniform(-1.5, 2.0)
        g["leaves"].append(o)
    g["birds"] = []
    for i in range(2):
        b, w = bird("bird%d" % i, 0.9); b["ph"] = i * 2.1; g["birds"].append((b, w))
    return g
def zpose5(f):
    hide_ = 1 - segb(f, 14, 26, 1.3)            # head turns out from the trunk toward JJ (overshoot), small pull back first
    # head turn sign: +ht turns the head toward screen right (toward JJ) in this camera
    pull = seg(f, 10, 14) * (1 - seg(f, 14, 18))
    p = Pz(rf=78, ro=22, re=0.35, lf=12, lo=8, le=0.3, cy=4, ht=-6, hn=4)
    return padd(p, ht=30 - 48 * hide_ - 6 * pull, hl=-10 * hide_, cx=-4 * hide_)
def cam_state5(f, g):
    t = (f - 1) / FPS
    z = g["zb"]
    eye = g["eye5"]
    push = 0.28 * sm(t / 3.0)
    d = (eye - C5); d.z = 0; d.normalize()
    pos = C5 + d * push + Vector((0.01 * wv(t, 0.35), 0, 0.008 * wv(t, 0.27)))
    jj = Vector((-9.0, -7.7, 1.55)); hand_ = g.get("grip") or eye
    rack = sm((f - 20) / 26.0)
    fd = lerp((jj - pos).length, (hand_ - pos).length, rack)
    aim(pos, eye, 50, 0.42, 0.60, 2.0, fd)
def state5(f, g):
    t = (f - 1) / FPS; z = g["zb"]
    # JJ (background): breathing, little bow lift
    pj = Pz(lf=30 + 25 * seg(f, 30, 44), lo=6, le=0.3, rf=6 + 30 * seg(f, 34, 46), ro=4, re=0.2 + 1.2 * seg(f, 34, 46))
    apply(JJ, breathe(pj, t)); face_rig(JJ, "JJ", "happy", blink=blink_at(f, [20, 58])); put(JJ, -9.0, -7.7, JJ5_H + 3 * wv(t, 0.2))
    # zombie
    p = zpose5(f)
    sigh = seg(f, 46, 56) * (1 - seg(f, 58, 68))
    p = padd(p, cy=3 * sigh, hn=5 * sigh, hl=5 * seg(f, 34, 44))
    sq = 0.25 * math.sin(max(0, f - 54) / 6.0 * math.pi) if 54 <= f < 60 else 0.0      # squeezes the bark
    p = padd(p, re=sq)
    apply(z, breathe(p, t, 0.22, 2.0))
    # pupils: negative x = screen right (toward JJ)
    looks = [(0, (0.3, 0.0)), (24, (-0.55, 0.2)), (38, (-0.35, 0.0)), (50, (-0.55, 0.25)), (62, (-0.1, -0.2)), (68, (-0.5, 0.2))]
    look = dart(f, looks)
    mood = "soft" if f < 46 else "sad"
    face_rig(z, "VIL", mood, look=look, blink=blink_at(f, [32, 61]), mouth="groan" if 48 <= f < 62 else "sad")
    if 48 <= f < 62: props(z, mouth_open=0.35 + 0.25 * seg(f, 48, 52) - 0.25 * seg(f, 58, 62), mouth_width=2)
    ub = g["unibrow"]; ub.location = (g["ub0"][0], g["ub0"][1], g["ub0"][2] + 0.35 * seg(f, 44, 50) + 0.08 * wv(t, 0.5))
    put(z, g["zpos"][0], g["zpos"][1], g["fz"])
    bpy.context.view_layer.update()
    g["grip"] = hand(z, "R")
    cam_state5(f, g)
    if f in RFRAMES_ENV:
        for nm, pt in (("zb_head", head_c(z)), ("zb_hand", g["grip"]), ("jj_head", head_c(JJ)), ("jj_feet", Vector((-9.0, -7.7, JJ["arm"].location.z))),
                       ("trunk_NW", Vector((-3.916, -1.94, 1.35))), ("trunk_NE", Vector((-2.916, -1.94, 1.35)))):
            v = scr(pt); log("PROJ5", f, nm, round(v.x, 3), round(v.y, 3), round(v.z, 2))
    fr0 = g["flap_r0"]; g["flap"].rotation_euler = (fr0[0] + math.radians(12) * wv(t, 0.9), fr0[1] + math.radians(6) * wv(t, 0.6, 1), fr0[2])
    for o in g["leaves"]:
        a = t - o["t0"]; x, y, z_ = o["p0"]
        if a < 0: o.location = (x, y, z_); o.scale = (0.001,) * 3; continue
        o.scale = (1, 1, 1)
        o.location = (x - 0.25 * a + 0.22 * math.sin(a * 2.6 + o["ph"]), y - 0.1 * a + 0.12 * math.cos(a * 2.1 + o["ph"]), max(0.02, z_ - 0.55 * a))
        o.rotation_euler = (a * 4.0 + o["ph"], a * 2.2, a * 3.0)
    for i, (b, w) in enumerate(g["birds"]):
        s = (f - 1) / 71.0
        pos = Vector((-6.0 - 14.0 * s - i * 1.2, -14.0 + 2.0 * s, 6.5 + i * 0.5))
        fly(b, w, pos, math.pi + math.atan2(-2.0, 14.0), f, 4.2, b["ph"])

SETUP = {1: setup1, 2: setup2, 3: setup3, 4: setup4, 5: setup5}
STATE = {1: state1, 2: state2, 3: state3, 4: state4, 5: state5}

# ---------------- phase 0: setup ----------------
G = SETUP[ANIM_SHOT]()
bpy.context.view_layer.update()
RFRAMES = list(range(F0, F1 + 1, STEP))
NFRAMES = sorted(set(sum([[f - 1, f, f + 1] for f in RFRAMES], [])))
log("SETUP_SECONDS", round(time.time() - T0, 1), "render frames", RFRAMES)

# ---------------- phase 1: compute state per frame (no animation data yet) ----------------
def channels():
    chs = []
    for o in TRACK_OB:
        chs += [(o, "location"), (o, "rotation_euler"), (o, "scale")]
    chs += [(cam.data, "lens"), (cam.data.dof, "focus_distance"), (cam.data.dof, "aperture_fstop")]
    for L_ in TRACK_LIGHT: chs.append((L_.data, "energy"))
    for ch in TRACK_CH:
        a = ch["arm"]
        chs += [(a, "location"), (a, "rotation_euler")]
        chs += [(a, '["%s"]' % k) for k in a.keys() if k.startswith("face_")]
        for pb in a.pose.bones:
            chs += [(pb, "location"), (pb, "scale"), (pb, "rotation_quaternion" if pb.rotation_mode == "QUATERNION" else "rotation_euler")]
    return chs
def rd(s, p):
    if p.startswith('["'): return float(s[p[2:-2]])
    v = getattr(s, p)
    return tuple(v) if hasattr(v, "__len__") else float(v)
def wr(s, p, v):
    if p.startswith('["'): s[p[2:-2]] = v
    else: setattr(s, p, v)
CHS = None; SNAP = {}
t1 = time.time()
for f in NFRAMES:
    sc.frame_current = f
    STATE[ANIM_SHOT](f, G)
    bpy.context.view_layer.update()
    if CHS is None: CHS = channels()
    SNAP[f] = [rd(s, p) for (s, p) in CHS]
log("STATE_SECONDS", round(time.time() - t1, 1), "channels", len(CHS))
# continuity: compatible eulers, quaternion hemisphere
for i, (s, p) in enumerate(CHS):
    prev = None
    for f in NFRAMES:
        v = SNAP[f][i]
        if p == "rotation_euler" and prev is not None:
            e = Euler(v); e.make_compatible(Euler(prev)); v = tuple(e); SNAP[f][i] = v
        elif p == "rotation_quaternion" and prev is not None:
            if sum(a * b for a, b in zip(v, prev)) < 0: v = tuple(-c for c in v); SNAP[f][i] = v
        prev = v

# ---------------- phase 2: write keys (only channels that change) ----------------
t2 = time.time(); nk = 0
def same(a, b):
    if isinstance(a, tuple): return all(abs(x - y) < 1e-6 for x, y in zip(a, b))
    return abs(a - b) < 1e-6
for i, (s, p) in enumerate(CHS):
    vals = [SNAP[f][i] for f in NFRAMES]
    if all(same(v, vals[0]) for v in vals):
        wr(s, p, vals[0]); continue
    for f, v in zip(NFRAMES, vals):
        wr(s, p, v)
        try: s.keyframe_insert(p, frame=f); nk += 1
        except Exception as e: log("key fail", getattr(s, "name", s), p, e); break
log("KEY_SECONDS", round(time.time() - t2, 1), "keys", nk)

# ---------------- phase 3: render ----------------
T_R = []
for f in RFRAMES:
    sc.frame_set(f)
    gf = SHOT_START[ANIM_SHOT] + f
    sc.render.filepath = os.path.join(OUT, "f_%04d.png" % gf)
    tt = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - tt
    T_R.append(dt); log("FRAME_SECONDS", gf, round(dt, 1))
if T_R: log("RENDER_SECONDS", "avg", round(sum(T_R) / len(T_R), 1), "n", len(T_R), "first", round(T_R[0], 1))
log("TOTAL_SECONDS", round(time.time() - T0, 1))
