# Full-film animation for "JJ and Mikey SWAPPED BODIES?!" (unofficial Maizen fan work, original skins, no Mojang assets):
# shots 6-69 of shotlist_v2 (shots 1-5: anim15.py). Each shot = the storyboard staging (sb_shots.py) + anim_core.py's
# animation layer + the shot's own animation in anim_shots.py. Same keyed-state method and render settings as anim15.py.
# env: SHOT = s<shot>_<first>_<last>[_<step>] (local frames, 1-based), SAMP, RX, RY, RIG_BLEND
# output: OUTDIR/f_<global frame 0001..5023>.png ; log lines RIGLOG FRAME_SECONDS <global frame> <s>
import os, sys, math, time, random
SPEC = os.environ.get("SHOT", "s6_1_3")
_p = SPEC.lstrip("sa").split("_")
ANIM_SHOT, F0, F1 = int(_p[0]), int(_p[1]), int(_p[2]); STEP = int(_p[3]) if len(_p) > 3 else 1
os.environ["SHOT"] = "sb%02d" % ANIM_SHOT
_HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(_HERE, "sb_scene.py")).read().split("# ---------------- run the shot ----------------")[0]
exec(compile(_src, "sb_scene.py[setup]", "exec"), globals())
for ch in (JJ, MK): hide(ch)
exec(compile(open(os.path.join(HERE, "sb_shots.py")).read(), "sb_shots.py", "exec"), globals())
exec(compile(open(os.path.join(HERE, "anim_core.py")).read(), "anim_core.py", "exec"), globals())
exec(compile(open(os.path.join(HERE, "anim_shots.py")).read(), "anim_shots.py", "exec"), globals())
log("ANIM shot", ANIM_SHOT, "frames", F0, F1, "step", STEP, "samples", SAMP, RX, RY)

# shot start (global frame offset) and length, frame-exact: round(start*24), round(end*24) of shotlist_v2
SHOT_START = {}; SHOT_LEN = {}
_T = [(1, 0.0, 3.0), (2, 3.0, 2.0), (3, 5.0, 4.0), (4, 9.0, 3.0), (5, 12.0, 3.0), (6, 15.0, 3.0), (7, 18.0, 4.0), (8, 22.0, 3.0), (9, 25.0, 4.0),
      (10, 29.0, 3.0), (11, 32.0, 3.0), (12, 35.0, 2.5), (13, 37.5, 2.0), (14, 39.5, 4.0), (15, 43.5, 1.5), (16, 45.0, 4.0), (17, 49.0, 4.0),
      (18, 53.0, 4.0), (19, 57.0, 2.0), (20, 59.0, 3.0), (21, 62.0, 3.5), (22, 65.5, 2.5), (23, 68.0, 1.8), (24, 69.8, 2.5), (25, 72.3, 2.0),
      (26, 74.3, 2.0), (27, 76.3, 3.5), (28, 79.8, 3.0), (29, 82.8, 3.0), (30, 85.8, 2.0), (31, 87.8, 3.0), (32, 90.8, 4.5), (33, 95.3, 3.0),
      (34, 98.3, 4.5), (35, 102.8, 3.5), (36, 106.3, 3.5), (37, 109.8, 3.5), (38, 113.3, 2.5), (39, 115.8, 3.0), (40, 118.8, 3.0), (41, 121.8, 2.5),
      (42, 124.3, 3.5), (43, 127.8, 4.0), (44, 131.8, 4.5), (45, 136.3, 4.0), (46, 140.3, 4.5), (47, 144.8, 4.5), (48, 149.3, 3.0), (49, 152.3, 3.5),
      (50, 155.8, 3.5), (51, 159.3, 2.5), (52, 161.8, 2.5), (53, 164.3, 2.5), (54, 166.8, 2.5), (55, 169.3, 2.5), (56, 171.8, 2.5), (57, 174.3, 1.5),
      (58, 175.8, 2.5), (59, 178.3, 4.5), (60, 182.8, 2.5), (61, 185.3, 4.0), (62, 189.3, 3.0), (63, 192.3, 2.5), (64, 194.8, 4.0), (65, 198.8, 3.0),
      (66, 201.8, 2.0), (67, 203.8, 1.8), (68, 205.6, 1.5), (69, 207.1, 2.2)]
for n_, st_, du_ in _T:
    SHOT_START[n_] = round(st_ * 24); SHOT_LEN[n_] = round((st_ + du_) * 24) - round(st_ * 24)
L = SHOT_LEN[ANIM_SHOT]

# ---------------- render settings (same as anim15.py / the approved 15 s test) ----------------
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

# ---------------- phase 0: staging + capture + the shot's own setup ----------------
PIP_S[0] = PIPS.get(ANIM_SHOT, 1.0)
SHOTS[ANIM_SHOT]()
bpy.context.view_layer.update()
capture_cam(); capture_chars()
G = {}
if ANIM_SHOT in A_SETUP: A_SETUP[ANIM_SHOT](G)
bpy.context.view_layer.update()
RFRAMES = list(range(F0, min(F1, L) + 1, STEP))
NFRAMES = sorted(set(sum([[f - 1, f, f + 1] for f in RFRAMES], [])))
log("SETUP_SECONDS", round(time.time() - T0, 1), "shot len", L, "render frames", RFRAMES[:3], "...", RFRAMES[-1:], "chars", list(C.keys()))

# ---------------- phase 1: state per frame ----------------
def channels():
    chs = []
    for o in TRACK_OB: chs += [(o, "location"), (o, "rotation_euler"), (o, "scale")]
    chs += [(cam.data, "lens"), (cam.data.dof, "focus_distance"), (cam.data.dof, "aperture_fstop")]
    for L_ in TRACK_LIGHT: chs.append((L_.data, "energy"))
    for s_ in TRACK_SOCK: chs.append((s_, "default_value"))
    for ch in TRACK_CH:
        a = ch["arm"]
        chs += [(a, "location"), (a, "rotation_euler")]
        chs += [(a, '["%s"]' % k) for k in a.keys() if k.startswith("face_")]
        for pb in a.pose.bones:
            chs += [(pb, "location"), (pb, "scale"), (pb, "rotation_quaternion"), (pb, "rotation_euler")]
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
    ACTED.clear()
    A_STATE[ANIM_SHOT](f, G)
    for tag_, c_ in C.items():
        if tag_ not in ACTED: act(c_["ch"], f)
    life_step(f)
    bpy.context.view_layer.update()
    if CHS is None: CHS = channels()
    SNAP[f] = [rd(s, p) for (s, p) in CHS]
log("STATE_SECONDS", round(time.time() - t1, 1), "channels", len(CHS))
for i, (s, p) in enumerate(CHS):
    prev = None
    for f in NFRAMES:
        v = SNAP[f][i]
        if p == "rotation_euler" and prev is not None:
            e = Euler(v); e.make_compatible(Euler(prev)); v = tuple(e); SNAP[f][i] = v
        elif p == "rotation_quaternion" and prev is not None:
            if sum(a * b for a, b in zip(v, prev)) < 0: v = tuple(-c for c in v); SNAP[f][i] = v
        prev = v

# ---------------- phase 2: keys (only channels that change) ----------------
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
