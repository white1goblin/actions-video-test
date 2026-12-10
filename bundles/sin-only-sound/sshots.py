# sshots.py — shot table + per-shot animation for "Only Sound" (31 shots + cards, 4320 frames @24 fps)
import bpy, math, os, json
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from sbase import *
import sbase as SB
import ssets as SS
from ssets import S
import schars as C
import zpose as P
from zpose import X, Y, Z
import zmocap as ZM

from stable import SHOTS, START, TOTAL, CLOCK, shot_of, shot_info
LENS = 24.0

# ------------------------------------------------------------------ camera / body helpers
STATE = {}
def cam_pose(T, pos, look, amp=1.0, run=0.0, bob=None, roll=0.0, lens=LENS, hold=0.0):
    """pos: Vector; look: (yaw, pitch) ; hold: breath-hold freeze 0..1 (kills the breathing / drift)"""
    yaw, pitch = look
    dy, dp, dr, dpos = micro(T, amp * (1 - 0.8 * hold))
    dp += (1 - hold) * 0.25 * breath(T, 0.27, amp)
    if run:
        a, b, c, d = run_shake(T, run); dy += a; dp += b; dr += c; dpos = dpos + d
    p = Vector(pos) + dpos
    if bob is not None:
        bx, by, bz, bp_, br_ = bob
        R = Matrix.Rotation(math.radians(yaw), 3, 'Z')
        p = p + R @ Vector((bx, by, bz)); dp += bp_; dr += br_
    CAM.matrix_world = yaw_pitch_matrix(p, yaw + dy, pitch + dp, roll + dr); CAM_D.lens = lens
    return CAM.matrix_world.copy()
def cam_dir():
    return (CAM.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
def body_at(pos, yaw, pitch=0.0):
    return body_matrix(pos, yaw, pitch)
def hide_arms():
    for s in 'RL': hide_arm(s, True)

# mocap head bob (CMU clips): residual head motion after removing the gait-cycle mean travel
BOB = {}
def bob_rig():
    if 'bobrig' not in C.CH:
        d = C.load_char('girl', 'bobrig')
        for o in d['objs']:
            if o.type == 'MESH': o.hide_render = True
    return C.CH['bobrig']['rig']
def bob_table(clip):
    if clip in BOB: return BOB[clip]
    cache = '/tmp/sos_bob_%s.npy' % clip
    if os.path.exists(cache):
        BOB[clip] = np.load(cache); return BOB[clip]
    rig = bob_rig(); c = ZM.load(clip); fps = c['fps']
    a, Pp = ZM.loopinfo(c, clip + '_bob')
    n = int(Pp * 3); H = []
    for i in range(n):
        ZM.pose_loop(rig, c, clip + '_bob', i / fps); bpy.context.view_layer.update()
        hb = rig.pose.bones['head']; Mh = hb.matrix
        fw = (Mh.to_3x3() @ Vector((0, 0, 1))).normalized(); up = (Mh.to_3x3() @ Vector((0, 1, 0))).normalized()
        H.append([Mh.translation.x, Mh.translation.y, Mh.translation.z, math.degrees(math.asin(max(-1, min(1, up.x)))), math.degrees(math.atan2(fw.z, -fw.y))])
    H = np.array(H)
    k = int(Pp)
    ker = np.ones(k) / k
    out = np.zeros_like(H)
    for j in range(H.shape[1]):
        pad = np.r_[H[:k, j][::-1], H[:, j], H[-k:, j][::-1]]
        out[:, j] = H[:, j] - np.convolve(pad, ker, 'same')[k:-k]
    out = out[k:2 * k]                     # one clean cycle
    out = np.r_[out, out[:1]]
    np.save(cache, out); BOB[clip] = out; print('BOB', clip, out.shape, np.round(out.std(0), 4), flush=True)
    return out
def bob(clip, t, scale=1.0, speed=1.0, rot=1.0):
    tb = bob_table(clip); c = ZM.load(clip); n = len(tb) - 1
    u = (t * speed * c['fps']) % n; i = int(u); w = u - i
    v = tb[i] * (1 - w) + tb[i + 1] * w
    # armature space: +X = character's left, -Y forward
    return (-v[0] * scale, -v[1] * scale * 0.5, v[2] * scale, v[4] * 0.5 * rot * scale, v[3] * 0.6 * rot * scale)

# ------------------------------------------------------------------ hand solving helpers (keyposes solved at shot setup)
def to_body(Bm, s, world_delta):
    d = Bm.to_3x3().inverted() @ Vector(world_delta)
    return Vector((d.x * (1 if s == 'R' else -1), d.y, d.z))
def score_axes(s, axes):
    Mh = hand_m(s).to_3x3(); tot = 0.0
    for la, wd, w in axes: tot += w * (Mh @ Vector(la)).normalized().dot(Vector(wd).normalized())
    return tot
def solve_pose(s, Bm, palm_w, axes, base=None, palm_off=(0.0, 0.05, -0.022), iters=4):
    """find arm params whose palm point lands on palm_w with hand axes aligned (list of (local_axis, world_dir, weight))"""
    p = dict(DEF_P); p.update(base or {})
    import itertools
    for it in range(iters):
        best = None
        rngs = ((-100, 110), (-60, 70), (-30, 30)) if it == 0 else ((p['tw'] - 25, p['tw'] + 25), (p['fl'] - 18, p['fl'] + 18), (p['dv'] - 10, p['dv'] + 10))
        steps = (12, 9, 5) if it == 0 else (7, 7, 5)
        for tw, fl, dv in itertools.product(*[np.linspace(a, b, n) for (a, b), n in zip(rngs, steps)]):
            q = dict(p); q.update(tw=tw, fl=fl, dv=dv); pose_arm(s, q, Bm); sc_ = score_axes(s, axes)
            if best is None or sc_ > best[0]: best = (sc_, q)
        p = best[1]; pose_arm(s, p, Bm)
        err = Vector(palm_w) - palm_point(s, palm_off)
        d = to_body(Bm, s, err)
        p['wx'] += d.x; p['wy'] += d.y; p['wz'] += d.z
        clamp_reach(p)
    pose_arm(s, p, Bm)
    err = (Vector(palm_w) - palm_point(s, palm_off)).length
    print('SCENE SOLVE', s, 'err %.3f' % err, 'score %.2f' % best[0], {k: round(v, 3) for k, v in p.items() if k in ('wx', 'wy', 'wz', 'tw', 'fl', 'dv')}, flush=True)
    return p
SHOULDER_B = Vector((0.175, -0.01, -0.05))
def clamp_reach(p, r=0.52):
    w = Vector((p['wx'], p['wy'], p['wz'])) - SHOULDER_B
    if w.length > r: w = w.normalized() * r
    if w.y < -0.05: w.y = -0.05
    p['wx'], p['wy'], p['wz'] = (SHOULDER_B + w)[:]
def keys_from(solved, curls):
    """solved: list of (t, params); curls: dict overrides per key index or for all"""
    out = []
    for i, (t, p) in enumerate(solved):
        q = dict(p); q.update(curls.get(i, curls.get('all', {}))); out.append((t, q))
    return out
FIST = dict(ci=0.95, cm=1.0, cr=1.0, cp=1.0, th=0.9, tha=0.25, sp=0.0)
RELAX = dict(ci=0.28, cm=0.32, cr=0.38, cp=0.45, th=0.25, tha=0.45, sp=0.15)
FLAT = dict(ci=0.04, cm=0.05, cr=0.07, cp=0.1, th=0.05, tha=0.6, sp=0.25)
GRIP = dict(ci=0.55, cm=0.62, cr=0.66, cp=0.7, th=0.55, tha=0.5, sp=0.05)
HOLDPH = dict(ci=0.30, cm=0.34, cr=0.38, cp=0.43, th=0.25, tha=0.7, sp=0.0)   # fingertips stay behind the phone (curled tips facing the eye glowed)
PINCH = dict(ci=0.6, cm=0.75, cr=0.85, cp=0.9, th=0.6, tha=0.3, sp=0.0)
def cam_space(Cm, x, y, z):
    """point in camera space (x right, y up, z = distance forward)"""
    return Cm @ Vector((x, y, -z))
def cam_axis(Cm, v):
    return (Cm.to_3x3() @ Vector(v)).normalized()

def meta_base(sid, T):
    scn = shot_info(sid)[1]
    m = dict(shot=sid, scene=scn, T=round(T, 3))
    if scn in CLOCK: m['clock'] = CLOCK[scn]
    return m

# ================================================================== per-shot setup + frame functions
SETUP = {}
EXPO_SET = {'L': 1.3, 'B': 1.5, 'E': 1.7, 'S': 1.9, 'V': 0.9, 'R': 1.4}
def setup(sid):
    if sid in STATE: return
    STATE[sid] = {}
    st = shot_info(sid)[3]
    if st == 'L': SS.build_laundry()
    elif st == 'B': SS.build_bedroom()
    elif st == 'E': SS.build_entry()
    elif st == 'S': SS.build_stairs(); SS.barricade(3.0); SS.photo_frame((0.8, 0.55, 3.002), 25)
    elif st == 'V': SS.build_service()
    elif st == 'R': SS.build_roof()
    sc.view_settings.exposure = EXPO_SET.get(st, 1.0) + float(os.environ.get('EXPO', '0'))
    fn = SETUP.get(sid)
    if fn: fn(STATE[sid])
    print('SCENE SETUP', sid, flush=True)
def reg_setup(sid):
    def deco(fn): SETUP[sid] = fn; return fn
    return deco
FRAME = {}
def reg_frame(*sids):
    def deco(fn):
        for s in sids: FRAME[s] = fn
        return fn
    return deco
def frame(sid, f):
    T = (f - START[sid]) / 24.0
    m = meta_base(sid, T)
    m.update(FRAME[sid](sid, T, STATE[sid]) or {})
    return m

# ------------------------------------------------------------------ LAUNDRY: scene 1 (shots 1-3) and scene 7 (20-23)
L_EYE = Vector((0.1, -0.74, 0.82))
def laundry_lights(dark=False):
    S['L_moon'].data.energy = 0.0 if dark else 45.0
    S['L_emerg'].data.energy = 0.0 if dark else 30.0
    S['L_fill'].data.energy = 0.0 if dark else 6.0
    MAT['emerg_lamp'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 0.0 if dark else 6.0
    MAT['moonwin'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 0.0 if dark else 1.2
def girl_sitting(st, blood=False):
    if 'girl' not in C.CH:
        C.load_char('girl', 'girl'); C.girl_materials('girl', blood_sock=blood)
    h = C.pov_eye_height('girl', sit_knees_up())
    L_EYE.z = h
    print('SCENE L_EYE', tuple(round(v, 3) for v in L_EYE), flush=True)
    return sit_knees_up()
def sit_knees_up():
    e = [('upperleg01.L', X, -128), ('upperleg01.R', X, -126), ('lowerleg01.L', X, 112), ('lowerleg01.R', X, 110),
         ('upperleg01.L', Z, 8), ('upperleg01.R', Z, -12), ('foot.L', X, -12), ('foot.R', X, -12),
         ('spine04', X, 6), ('spine03', X, 8), ('spine02', X, 6)]
    return e
def hand_over_mouth(st, Bm, Cm, s='R'):
    """palm over mouth + nose: palm faces her face, fingers point across to the left"""
    fwd = cam_axis(Cm, (0, 0, -1)); right = cam_axis(Cm, (1, 0, 0)); up = cam_axis(Cm, (0, 1, 0))
    palm = Cm.translation + fwd * 0.07 - up * 0.075 + right * 0.01
    axes = [((0, 0, -1), -fwd + up * 0.1, 1.0), ((0, 1, 0), -right * (1 if s == 'R' else -1) + up * 0.25, 0.7)]
    return solve_pose(s, Bm, palm, axes, base=dict(wx=0.05, wy=0.18, wz=0.0, **FLAT), palm_off=(0.0, 0.045, -0.02))

@reg_setup('s01')
def _s01(st):
    girl_sitting(st)
    Cm = yaw_pitch_matrix(L_EYE, -8.0, 0.0); Bm = body_at(L_EYE, -6.0, 8)
    st['p_mouth'] = hand_over_mouth(st, Bm, Cm)
    st['arm'] = ArmTrack([(0.0, dict(st['p_mouth'], **dict(FLAT, ci=0.08, cm=0.06)))], 'R', tremor=1.6)
@reg_frame('s01')
def _f01(sid, T, st):
    laundry_lights()
    look = Look([(0.0, -8.0, 6.0), (4.6, -12.0, 5.0, 0.9)])
    Cm = cam_pose(T, L_EYE, look(T), amp=0.6, hold=1.0, lens=20.0)
    Bm = body_at(L_EYE, -6.0, 8)
    pose_arm('R', st['arm'](T), Bm); hide_arm('L')
    C.girl_pov_body(sit_knees_up(), Cm, -6.0)
    focus((palm_point('R') - Cm.translation).length, 5.6)
    return {}

@reg_setup('s02')
def _s02(st):
    girl_sitting(st); C.zombify('Z1')
    Cm = yaw_pitch_matrix(L_EYE, -8.0, 0.0); Bm = body_at(L_EYE, -6.0, 8)
    st['arm'] = ArmTrack([(0.0, dict(hand_over_mouth(st, Bm, Cm), **dict(FLAT, ci=0.08, cm=0.06)))], 'R', tremor=2.0)
@reg_frame('s02')
def _f02(sid, T, st):
    laundry_lights()
    # zombie (barefoot) comes in through the hallway door and crosses in front of the table, ~1.2 m from her eyes
    tw = max(0.0, T - 0.6)
    path = [(-0.9, 3.0), (-0.75, 1.6), (-0.2, 0.55), (1.6, 0.45)]
    walk_path('Z1', path, tw, 0.62)
    fp = foot_pos('Z1')
    gaze_y = yaw_of(fp - L_EYE); gaze_p = pitch_of(fp - L_EYE)
    look = Look([(0.0, -8.0, 0.0), (1.5, 8.0, -14.0, 0.7), (3.2, -18.0, -24.0, 0.9), (4.8, -38.0, -18.0, 1.0)])
    Cm = cam_pose(T, L_EYE, look(T), amp=0.6, hold=1.0, lens=20.0)
    Bm = body_at(L_EYE, -6.0, 8)
    pose_arm('R', st['arm'](T), Bm); hide_arm('L')
    C.girl_pov_body(sit_knees_up(), Cm, -6.0)
    d_foot = (fp - Cm.translation).length
    w = M.ss(1.7, 2.7, T)
    focus(0.085 * (1 - w) + d_foot * w, 2.8)
    return {}
def walk_path(tag, path, t, speed):
    """mocap walk along a polyline at ~speed m/s (root travel replaced by the path, loop of the clip in place)"""
    rig = C.CH[tag]['rig']; base = C.CH[tag]['base']; clip = ZM.load(C.ZCLIP[base])
    pts = [Vector((x, y, 0)) for x, y in path]; seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    s = min(t * speed, sum(seg) - 1e-4); i = 0
    while i < len(seg) - 1 and s > seg[i]: s -= seg[i]; i += 1
    p = pts[i] + (pts[i + 1] - pts[i]) * (s / seg[i]); d = (pts[i + 1] - pts[i]).normalized()
    # in-place loop: pose, then cancel the clip's root travel
    q, r = ZM.loop_sample(clip, C.ZCLIP[base] + tag, t * speed / 1.1)
    r0 = np.array(r); r0[0] = 0.0; r0[1] = 0.0
    ZM.apply_q(rig, clip, q, r0)
    a = math.atan2(d.x, -d.y) - ZM.heading(clip)
    lowest = float(clip['feet'][:, :, 2].min())
    rig.matrix_world = Matrix.Translation((p.x, p.y, -lowest + 0.004)) @ Matrix.Rotation(a, 4, 'Z')
    bpy.context.view_layer.update()
def foot_pos(tag):
    rig = C.CH[tag]['rig']; pb = rig.pose.bones['foot.R']
    return rig.matrix_world @ pb.head

@reg_setup('s03')
def _s03(st):
    girl_sitting(st)
    Cm0 = yaw_pitch_matrix(L_EYE, -6.0, -9.0); Bm = body_at(L_EYE, -6.0, 8)
    pm = hand_over_mouth(st, Bm, yaw_pitch_matrix(L_EYE, -8.0, 0.0))
    # the pocket: right thigh, near the hip (computed from the posed girl)
    C.girl_pov_body(sit_knees_up(), Cm0, -6.0)
    rig = C.CH['girl']['rig']; ul = rig.pose.bones['upperleg01.R']
    hip = rig.matrix_world @ ul.head; knee = rig.matrix_world @ ul.tail
    pk = hip + (knee - hip) * 0.72 + Vector((0, 0, 0.07))
    st['pocket'] = pk
    ph = boxc('pocket_phone', (0, 0, 0), (0.075, 0.14, 0.018), MAT['knit'] if False else pbr('pocketbulge', base=lin('#141416'), rough=0.9, sheen=0.4), 0.008)
    ph.rotation_mode = 'QUATERNION'; ph.rotation_quaternion = (knee - hip).to_track_quat('Y', 'Z'); ph.location = pk; st['bulge'] = ph
    gl = boxc('pocket_glow', (0, 0, 0), (0.06, 0.004, 0.004), emit_mat('pglow', (0.6, 0.7, 1.0), 0.0), 0); gl.parent = ph; gl.location = (0, 0.07, 0.0)
    st['glow'] = gl
    Cm1 = yaw_pitch_matrix(L_EYE, -20.0, -58.0)
    pp = solve_pose('R', Bm, pk + Vector((0, 0, 0.02)), [((0, 0, -1), Vector((0, 0, -1)), 1.0), ((0, 1, 0), knee - hip, 0.5)], base=dict(wx=0.15, wy=0.25, wz=-0.35, **FLAT))
    st['arm'] = ArmTrack([(0.0, dict(pm, **FLAT)), (1.0, dict(pm, **FLAT)), (1.7, dict(pp, **dict(FLAT, ci=0.2, cm=0.2))), (4.0, dict(pp, **dict(FLAT, ci=0.25, cm=0.25)))], 'R', tremor=1.8)
@reg_frame('s03')
def _f03(sid, T, st):
    laundry_lights()
    buzz = 1.0 if (0.25 < T < 0.85 or 1.25 < T < 1.85 or 2.25 < T < 2.6) else 0.0
    look = Look([(0.0, -8.0, 0.0), (0.55, -10.0, -68.0, 0.6)])
    Cm = cam_pose(T, L_EYE, look(T), amp=0.7, hold=0.6, lens=20.0)
    Bm = body_at(L_EYE, -6.0, 8)
    pose_arm('R', st['arm'](T), Bm); hide_arm('L')
    C.girl_pov_body(sit_knees_up(), Cm, -6.0)
    b = st['bulge']; b.location = st['pocket'] + Vector((0.0015 * math.sin(T * 260), 0.0012 * math.cos(T * 310), 0)) * buzz
    MAT['pglow'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 1.2 * buzz * (1 - M.ss(1.7, 2.0, T) * 0.7)
    focus((st['pocket'] - Cm.translation).length if T > 0.7 else 0.09 + 0.4 * M.ss(0.5, 0.8, T), 2.8)
    return {'buzz': buzz}

# scene 7 — same room, 15 minutes later
@reg_setup('s20')
def _s20(st):
    girl_sitting(st, blood=True)
    Cm = yaw_pitch_matrix(L_EYE, -8.0, 0.0); Bm = body_at(L_EYE, -6.0, 8)
    pm = hand_over_mouth(st, Bm, Cm)
    st['arm'] = ArmTrack([(0.0, dict(pm, **FLAT)), (2.2, dict(pm, **FLAT)), (3.0, dict(pm, wz=pm['wz'] - 0.12, wy=pm['wy'] + 0.02, **RELAX)), (5.0, dict(pm, wz=pm['wz'] - 0.14, **RELAX))], 'R', tremor=2.2)
@reg_frame('s20')
def _f20(sid, T, st):
    laundry_lights()
    look = Look([(0.0, -8.0, 0.0), (2.4, -8.0, -70.0, 0.8)])
    Cm = cam_pose(T, L_EYE, look(T), amp=1.2, hold=0.4, lens=20.0)
    Bm = body_at(L_EYE, -6.0, 8)
    pose_arm('R', st['arm'](T), Bm); hide_arm('L')
    C.girl_pov_body(sit_knees_up(), Cm, -6.0)
    rig = C.CH['girl']['rig']; ft = rig.matrix_world @ rig.pose.bones['foot.R'].tail
    focus(0.085 if T < 2.4 else (ft - Cm.translation).length, 2.8)
    return {}

def phone_in_hand_setup(st, s, Bm, Cm, dist=0.3, dx=0.0, dy=-0.05, tilt=8.0, keyname='p_phone'):
    """phone held in front of the eyes (screen to the eye). Solves the hand; returns (params, hand->phone offset)"""
    build_phone() if SB.PHONE is None else None
    fwd = cam_axis(Cm, (0, 0, -1)); up = cam_axis(Cm, (0, 1, 0)); right = cam_axis(Cm, (1, 0, 0))
    c = Cm.translation + fwd * dist + up * dy + right * dx
    n = (-fwd).normalized(); n = (Matrix.Rotation(math.radians(tilt), 3, right) @ n).normalized()
    yax = (up - n * up.dot(n)).normalized(); xax = yax.cross(n)
    Pm = Matrix((xax, yax, n)).transposed().to_4x4(); Pm.translation = c
    across = -xax if s == 'R' else xax
    palm = c - n * 0.028 - across * 0.03 - yax * 0.025
    p = solve_pose(s, Bm, palm, [((0, 0, -1), n, 1.0), ((0, 1, 0), across + yax * 0.35, 0.8)], base=dict(wx=0.08, wy=0.28, wz=-0.1, **HOLDPH))
    off = hand_m(s).inverted() @ Pm
    st[keyname] = p; st[keyname + '_off'] = off
    return p, off
def phone_follow(s, off):
    SB.PHONE.matrix_world = hand_m(s) @ off
    bpy.context.view_layer.update()

@reg_setup('s21')
def _s21(st):
    girl_sitting(st, blood=True); C.zombify('Z1'); C.zombify('Z2')
    Cm = yaw_pitch_matrix(L_EYE, -4.0, -30.0); Bm = body_at(L_EYE, -6.0, 8)
    p, off = phone_in_hand_setup(st, 'L', Bm, Cm, dist=0.3, dx=-0.02, dy=-0.02)
    st['arm'] = ArmTrack([(0.0, dict(p, **HOLDPH))], 'L', tremor=2.4)
    phone_image('tex/phone_mom.png')
@reg_frame('s21')
def _f21(sid, T, st):
    laundry_lights()
    # zombie feet standing in the room (they followed her in): Z1 near the hall door, Z2 by the washers
    C.place('Z1', -0.55, 0.55, (0.3, -1), C.ztremor(T, 21, 1.0, jerk=[(2.7, 18, 0, 0.15)]) + P.hunch(1.1) + [('head', Y, 14)])
    C.place('Z2', 0.9, 1.1, (-0.5, -0.9), C.ztremor(T, 41, 1.0) + P.hunch(1.2) + [('head', Y, -12)])
    look = Look([(0.0, -4.0, -30.0), (1.8, -24.0, -2.0, 0.55), (3.6, 8.0, -10.0, 0.6), (5.1, -4.0, -30.0, 0.5)])
    Cm = cam_pose(T, L_EYE, look(T), amp=1.0, hold=0.8, lens=20.0)
    Bm = body_at(L_EYE, -6.0, 8)
    pose_arm('L', st['arm'](T), Bm); hide_arm('R')
    vib = 1.0 if (0.4 < T < 1.3 or 2.0 < T < 2.9 or 3.6 < T < 4.5 or 5.2 < T < 6.0) else 0.0
    phone_follow('L', st['p_phone_off'] @ Matrix.Translation((0.0008 * math.sin(T * 300) * vib, 0.0008 * math.cos(T * 340) * vib, 0)))
    phone_on(1.0 if T > 0.4 else 0.0); phone_light(0.25 if T > 0.4 else 0.0)
    C.girl_pov_body(sit_knees_up(), Cm, -6.0)
    y, p = look(T)
    if p < -20: focus((SB.PHONE.matrix_world.translation - Cm.translation).length, 2.8)
    elif y < -15: focus(4.0, 2.8)
    else: focus((foot_pos('Z1') - Cm.translation).length, 2.8)
    return {'ring': vib}

@reg_setup('s22')
def _s22(st):
    girl_sitting(st, blood=True); C.zombify('Z1'); C.zombify('Z2')
    Cm = yaw_pitch_matrix(L_EYE, -4.0, -30.0); Bm = body_at(L_EYE, -6.0, 8)
    p, off = phone_in_hand_setup(st, 'L', Bm, Cm, dist=0.3, dx=-0.02, dy=-0.02)
    # phone set down on the tiles in front of her, then pushed toward the hallway door
    Cm2 = yaw_pitch_matrix(L_EYE + Vector((0, 0.15, -0.12)), -10.0, -48.0); Bm2 = body_at(L_EYE + Vector((0, 0.15, -0.12)), -10.0, 35)
    floor_pt = Vector((-0.05, -0.55, 0.012))
    pd = solve_pose('L', Bm2, floor_pt + Vector((0, 0, 0.02)), [((0, 0, -1), Vector((0, 0, -1)), 1.0), ((0, 1, 0), Vector((-0.25, 1, 0)), 0.6)], base=dict(wx=0.1, wy=0.4, wz=-0.4, **FLAT))
    st['arm'] = ArmTrack([(0.0, dict(p, **HOLDPH)), (0.9, dict(p, **HOLDPH)), (1.5, dict(pd, **FLAT)), (1.75, dict(pd, wy=pd['wy'] + 0.07, **FLAT)), (2.6, dict(pd, wz=pd['wz'] + 0.15, wy=pd['wy'] - 0.05, **RELAX))], 'L', tremor=2.6)
    st['floor_pt'] = floor_pt
    phone_image('tex/phone_mom.png')
@reg_frame('s22')
def _f22(sid, T, st):
    laundry_lights()
    lean = M.ss(0.9, 1.5, T) * (1 - M.ss(2.4, 3.2, T))
    eye = L_EYE + Vector((0, 0.15, -0.12)) * lean
    look = Look([(0.0, -4.0, -30.0), (0.9, -10.0, -48.0, 0.4), (1.9, 30.0, -12.0, 0.35), (2.6, 32.0, -8.0, 0.4), (4.8, 15.0, -6.0, 1.0)])
    Cm = cam_pose(T, eye, look(T), amp=1.2, hold=0.3, lens=20.0)
    Bm = body_at(eye, -6.0 - 4 * lean, 8 + 27 * lean)
    pose_arm('L', st['arm'](T), Bm); hide_arm('R')
    ring = 1.0 if int(T * 2.2) % 2 == 0 else 0.6
    if T < 1.5:
        phone_follow('L', st['p_phone_off'])
    else:   # sliding across the tiles, out the open door into the hall
        u = M.ss(1.55, 2.6, T) ** 0.8
        a = st['floor_pt']; b = Vector((-0.95, 3.6, 0.006))
        pos = a + (b - a) * u
        SB.PHONE.matrix_world = Matrix.Translation(pos + Vector((0, 0, PH_D / 2))) @ Matrix.Rotation(math.radians(-15 + 520 * u), 4, 'Z')
    phone_on(1.0); phone_light(0.35)
    # zombies snap toward the sound and lurch after it
    tz = max(0.0, T - 2.0)
    if T < 2.0:
        C.place('Z1', -0.55, 0.55, (0.3, -1), C.ztremor(T, 21, 1.0) + P.hunch(1.1) + [('head', Y, 14)])
        C.place('Z2', 0.9, 1.1, (-0.5, -0.9), C.ztremor(T, 41, 1.0) + P.hunch(1.2) + [('head', Y, -12)])
    else:
        walk_path('Z1', [(-0.55, 0.55), (-0.85, 2.4), (-1.6, 4.0)], tz, 1.25)
        walk_path('Z2', [(0.9, 1.1), (-0.6, 2.2), (-1.0, 4.0)], max(0.0, tz - 0.35), 1.3)
    C.girl_pov_body(sit_knees_up(), Cm, -6.0)
    focus(0.32 if T < 1.0 else ((SB.PHONE.matrix_world.translation - Cm.translation).length if T < 3.0 else 2.5), 2.8)
    return {'ring': ring if T < 5.5 else 0.6 * (1 - M.ss(5.0, 7.0, T))}

@reg_setup('s23')
def _s23(st):
    pass
@reg_frame('s23')
def _f23(sid, T, st):
    laundry_lights(dark=True)
    # crawling out from under the table toward the red EXIT glow; palms planted on the tiles, alternating
    path = [Vector((0.1, -0.85, 0.56)), Vector((0.45, 0.4, 0.56)), Vector((1.05, 1.5, 0.56))]
    u = M.ss(0.0, 5.0, T) * 0.92
    pos = path[0] + (path[1] - path[0]) * min(1, u * 2) + (path[2] - path[1]) * max(0, u * 2 - 1)
    tgt = Vector((1.4, 2.6, 1.4)); yw = yaw_of(tgt - pos); pt = pitch_of(tgt - pos) * 0.4 - 33
    cyc = T * 1.1
    bobv = (0.0, 0.0, 0.015 * math.sin(cyc * 2 * math.pi * 2), 1.0 * math.sin(cyc * 2 * math.pi * 2 + 0.6), 2.0 * math.sin(cyc * 2 * math.pi))
    Cm = cam_pose(T, pos, (yw, pt), amp=1.0, bob=bobv, lens=20.0)
    Bm = body_at(pos, yw, 55)
    fh = look_dir(yw, 0); side = fh.cross(Vector((0, 0, 1)))
    if 'p0' not in st:
        st['p0'] = {}
        for s_, sg in (('R', 1), ('L', -1)):
            palm = pos + fh * 0.5 + side * sg * 0.17; palm.z = 0.02
            st['p0'][s_] = solve_pose(s_, Bm, palm, [((0, 0, -1), Vector((0, 0, -1)), 1.0), ((0, 1, 0), fh, 0.7)], base=dict(wx=0.18, wy=0.35, wz=-0.4, **FLAT))
    for s_, sg, ph in (('R', 1, 0.0), ('L', -1, 0.5)):
        c = (cyc + ph) % 1.0
        # stance (palm planted, body slides over it) for 70 %, swing forward for 30 %
        if c < 0.7: fwd = 0.5 - c / 0.7; lift = 0.0
        else: w = (c - 0.7) / 0.3; fwd = -0.5 + w; lift = math.sin(w * math.pi)
        palm = pos + fh * (0.5 + 0.16 * fwd) + side * sg * 0.17; palm.z = 0.02 + 0.06 * lift
        p = dict(st['p0'][s_]); p.update(FLAT)
        for it in range(2):
            pose_arm(s_, p, Bm); d = to_body(Bm, s_, palm - palm_point(s_)); p['wx'] += d.x; p['wy'] += d.y; p['wz'] += d.z
        pose_arm(s_, p, Bm)
    focus(2.6, 2.0)
    return {}

# ------------------------------------------------------------------ BEDROOM: scene 2
B_EYE4 = Vector((-0.45, 1.08, 1.0))
@reg_setup('s04')
def _s04(st):
    build_phone(); phone_image('tex/phone_alert.png')
    SB.PHONE.matrix_world = S['PHONE_REST'] @ Matrix.Translation((0, 0, PH_D / 2))
    d = (S['PHONE_REST'].translation - B_EYE4); yw = yaw_of(d); pt = pitch_of(d)
    st['yaw'] = yw; st['pitch'] = pt
    Bm = body_at(B_EYE4, yw, 25)
    ph = S['PHONE_REST'].translation + Vector((0, 0, 0.035))
    pr = solve_pose('R', Bm, ph, [((0, 0, -1), Vector((0, 0, -1)), 1.0), ((0, 1, 0), d.normalized(), 0.6)], base=dict(wx=0.25, wy=0.45, wz=-0.3, **RELAX))
    p0 = dict(pr); p0.update(wx=0.2, wy=0.18, wz=-0.42)
    st['arm'] = ArmTrack([(0.0, dict(p0, **RELAX)), (1.6, dict(p0, **RELAX)), (3.6, dict(pr, wz=pr['wz'] + 0.05, **dict(RELAX, sp=0.3))), (4.6, dict(pr, **GRIP)), (5.0, dict(pr, wz=pr['wz'] + 0.03, **GRIP))], 'R', tremor=1.4)
@reg_frame('s04')
def _f04(sid, T, st):
    SS.S['L_moon'].data.energy = 55.0
    look = Look([(0.0, st['yaw'] + 25, st['pitch'] + 18), (0.9, st['yaw'], st['pitch'], 0.6)])
    Cm = cam_pose(T, B_EYE4, look(T), amp=0.9, lens=24.0)
    Bm = body_at(B_EYE4, st['yaw'], 25)
    pose_arm('R', st['arm'](T), Bm); hide_arm('L')
    on = 1.0 if T > 0.35 else 0.0
    phone_on(on * 0.8); phone_light(on * 0.6)
    vib = 1.0 if 0.35 < T < 1.4 else 0.0
    SB.PHONE.matrix_world = S['PHONE_REST'] @ Matrix.Translation((0.001 * math.sin(T * 280) * vib, 0.001 * math.cos(T * 330) * vib, PH_D / 2))
    focus((S['PHONE_REST'].translation - Cm.translation).length, 2.4)
    return {'buzz': vib}

B_EYE5 = Vector((-0.62, 1.0, 1.04))
@reg_setup('s05')
def _s05(st):
    build_phone(); phone_image('tex/phone_alert.png')
    yw, pt = -55.0, -26.0
    st['yaw'] = yw; st['pitch'] = pt
    Cm = yaw_pitch_matrix(B_EYE5, yw, pt); Bm = body_at(B_EYE5, yw, 5)
    phone_in_hand_setup(st, 'R', Bm, Cm, dist=0.2, dx=0.0, dy=-0.005, tilt=12.0)
    st['arm'] = ArmTrack([(0.0, dict(st['p_phone'], **HOLDPH))], 'R', tremor=1.2)
    # her face, only for the reflection in the black glass (eyes at the camera)
    rig, braids = C.girl_reflection_head('girlR', Cm, yaw=yw, pitch=pt)
    col = bpy.data.collections.new('rx_face')
    for o in C.CH['girlR']['objs'] + braids:
        if o.type in ('MESH', 'CURVES'): col.objects.link(o)
    L = light('facefill', 'AREA', (0.55, 0.65, 0.95), 0.35, loc=tuple(Cm @ Vector((0.25, 0.3, 0.15)))); L.data.size = 0.6
    aim_at(L, Cm.translation); L.light_linking.receiver_collection = col; st['facefill'] = L
@reg_frame('s05')
def _f05(sid, T, st):
    SS.S['L_moon'].data.energy = 55.0
    Cm = cam_pose(T, B_EYE5, (st['yaw'] + 0.6 * math.sin(T * 0.35), st['pitch'] - 0.8 * M.ss(1.0, 5.0, T)), amp=0.6, lens=24.0)
    Bm = body_at(B_EYE5, st['yaw'], 5)
    pose_arm('R', st['arm'](T), Bm); hide_arm('L')
    phone_follow('R', st['p_phone_off'])
    off = M.ss(5.7, 5.95, T)
    phone_on(1.0 - off); phone_light(0.55 * (1 - off))
    st['facefill'].data.energy = 0.35 + 0.25 * off
    focus((SB.PHONE.matrix_world.translation - Cm.translation).length if T < 5.95 else (SB.PHONE.matrix_world.translation - Cm.translation).length * 2.0, 2.4)
    return {}

B_EYE6 = Vector((1.42, -0.33, 1.6))
@reg_setup('s06')
def _s06(st):
    d = S['SWITCH'] - B_EYE6; st['yaw'] = yaw_of(d); st['pitch'] = pitch_of(d)
    Bm = body_at(B_EYE6, st['yaw'], 0)
    sw = S['SWITCH'] + Vector((-0.012, 0, 0.012))
    pp = solve_pose('R', Bm, sw, [((0, 1, 0), d.normalized(), 0.6), ((0, 0, -1), Vector((1, 0, 0)), 1.0)], base=dict(wx=0.2, wy=0.4, wz=-0.1, ci=0.85, cm=0.95, cr=1.0, cp=1.0, th=0.7, tha=0.3, sp=0.0),
                    palm_off=(0.0, 0.09, -0.01))
    pr = dict(pp); pr.update(wx=0.22, wy=0.18, wz=-0.42)
    st['arm'] = ArmTrack([(0.0, dict(pr, **RELAX)), (0.2, dict(pp, wy=pp['wy'] - 0.06, ci=0.1, cm=0.9, cr=1.0, cp=1.0, th=0.7)), (0.8, dict(pp, ci=0.05, cm=0.9, cr=1.0, cp=1.0, th=0.7)),
                          (1.05, dict(pp, wz=pp['wz'] - 0.012, ci=0.05, cm=0.9, cr=1.0, cp=1.0, th=0.7)), (2.0, dict(pp, ci=0.05, cm=0.9, cr=1.0, cp=1.0, th=0.7)),
                          (2.9, dict(pp, ci=0.05, cm=0.9, cr=1.0, cp=1.0, th=0.7)), (3.6, dict(pr, **RELAX))], 'R', tremor=1.4)
@reg_frame('s06')
def _f06(sid, T, st):
    SS.S['L_moon'].data.energy = 55.0
    door = Vector((1.85, -0.75, 1.3)); dd = door - B_EYE6
    look = Look([(0.0, st['yaw'], st['pitch']), (2.95, st['yaw'], st['pitch'] + 2), (3.2, yaw_of(dd), pitch_of(dd), 0.55)])
    Cm = cam_pose(T, B_EYE6, look(T), amp=0.9, hold=M.ss(2.9, 3.0, T), lens=24.0)
    Bm = body_at(B_EYE6, st['yaw'] - 18 * M.ss(3.2, 4.0, T), 0)
    pose_arm('R', st['arm'](T), Bm); hide_arm('L')
    S['rocker'].rotation_euler = (0, math.radians(-14 if T < 1.0 else 14), 0)
    glow = MAT['gap'].node_tree.nodes['Emission'].inputs['Strength']
    glow.default_value = 0.6 + 0.4 * math.sin(T * 7) * (T > 2.8)
    focus((S['SWITCH'] - Cm.translation).length if T < 3.1 else (door - Cm.translation).length, 2.4)
    return {'click': 1 if 1.0 <= T < 1.05 else 0}

# ------------------------------------------------------------------ ENTRY / PEEPHOLE: scenes 3 + 4
PEEP_CAM = Vector((0.0, 0.10, 1.55))
def fisheye(on):
    if on:
        CAM_D.type = 'PANO'
        try: CAM_D.panorama_type = 'FISHEYE_EQUISOLID'
        except Exception: sc.cycles.panorama_type = 'FISHEYE_EQUISOLID'
        try: CAM_D.fisheye_lens = 4.5; CAM_D.fisheye_fov = math.radians(175)
        except Exception: pass
        CAM_D.sensor_fit = 'VERTICAL'; CAM_D.sensor_height = 13.0
        CAM_D.dof.use_dof = False
    else:
        CAM_D.type = 'PERSP'; CAM_D.sensor_fit = 'AUTO'; CAM_D.dof.use_dof = True
def neighbor_setup(st):
    C.zombify('Z4')
def neighbor_idle(T, jerk=None, lean=0.0):
    e = C.ztremor(T, 77, 1.0, jerk=jerk) + P.hunch(0.7) + [('spine03', X, 6 * lean), ('head', X, 4 * lean)]
    C.place('Z4', 0.35, 1.05 - 0.12 * lean, (-0.25, -1), e)
def corridor_emerg(T, flick=True):
    for k in ('c_emL0', 'c_emL1'):
        if k in S:
            v = 1.0
            if flick and k == 'c_emL0':
                r = np.random.RandomState(int(T * 24) // 3); v = 0.85 + 0.15 * r.rand()
            S[k].data.energy = 110.0 * v
@reg_setup('s07')
def _s07(st): neighbor_setup(st)
@reg_frame('s07')
def _f07(sid, T, st):
    fisheye(True); corridor_emerg(T)
    neighbor_idle(T)
    CAM.matrix_world = yaw_pitch_matrix(PEEP_CAM + Vector((0.002 * math.sin(T * 0.9), 0, 0.0015 * math.sin(T * 1.3))), 0.0, -4.0)
    return {'peep': 1}
@reg_setup('s08')
def _s08(st): neighbor_setup(st)
@reg_frame('s08')
def _f08(sid, T, st):
    fisheye(True); corridor_emerg(T)
    # the tap drips behind her at 2.4 s -> head jerk toward the door 2.65 s, then it leans in, listening
    neighbor_idle(T + 6.0, jerk=[(2.65, 32, 14, 0.12)], lean=M.ss(3.0, 5.0, T))
    CAM.matrix_world = yaw_pitch_matrix(PEEP_CAM + Vector((0.0015 * math.sin(T * 0.9), 0, 0.001 * math.sin(T * 1.3))), 0.0, -4.0)
    return {'peep': 1, 'drip': 1 if abs(T - 2.4) < 0.03 else 0}
E_EYE = Vector((0.05, -0.32, 1.58))
@reg_setup('s09')
def _s09(st):
    neighbor_setup(st); build_phone() if False else None
    sink = S['SINK_BOTTOM']; st['towel0'] = S['towel_hang'].matrix_world.copy()
    eye2 = Vector((1.45, -1.15, 1.56))
    d = sink - eye2; st['yaw2'] = yaw_of(d); st['pitch2'] = pitch_of(d)
    Bm2 = body_at(eye2, st['yaw2'], 12)
    grab = S['towel_hang'].matrix_world.translation + Vector((0, 0, -0.02))
    pg = solve_pose('R', Bm2, grab, [((0, 0, -1), Vector((1, 0, -0.3)), 1.0), ((0, 1, 0), Vector((0, 0, -1)), 0.5)], base=dict(wx=0.2, wy=0.35, wz=-0.4, **RELAX))
    pd = solve_pose('R', Bm2, sink + Vector((0, 0, 0.05)), [((0, 0, -1), Vector((0, 0, -1)), 1.0), ((0, 1, 0), d.normalized(), 0.5)], base=dict(wx=0.2, wy=0.45, wz=-0.3, **RELAX))
    pr = dict(pg); pr.update(wx=0.22, wy=0.15, wz=-0.45)
    st['arm'] = ArmTrack([(0.0, dict(pr, **RELAX)), (4.6, dict(pr, **RELAX)), (5.0, dict(pg, **RELAX)), (5.3, dict(pg, **PINCH)), (6.0, dict(pd, **PINCH)), (6.4, dict(pd, **RELAX)), (7.0, dict(pd, wz=pd['wz'] + 0.1, **RELAX))], 'R', tremor=1.2)
    st['eye2'] = eye2
@reg_frame('s09')
def _f09(sid, T, st):
    corridor_emerg(T)
    if T < 2.6:
        fisheye(True)
        if T < 0.9: neighbor_idle(T + 11.0)
        else:
            walk_path('Z4', [(0.35, 1.05), (1.2, 1.05), (6.0, 1.0)], T - 0.9, 0.7)
        CAM.matrix_world = yaw_pitch_matrix(PEEP_CAM + Vector((0.0015 * math.sin(T * 0.9), 0, 0.001 * math.sin(T * 1.3))), 0.0, -4.0)
        hide_arms()
        return {'peep': 1}
    fisheye(False)
    C.CH['Z4']['rig'].location = (40, 0, 0)
    t = T - 2.6
    # step back from the door, turn to the kitchen, tiptoe to the sink
    u = M.ss(0.4, 2.4, t)
    pos = E_EYE + (st['eye2'] - E_EYE) * u
    bb = bob('zB_walk', t, 0.45 * M.ss(0.4, 0.8, t) * (1 - M.ss(2.1, 2.4, t)), 0.8)
    look = Look([(0.0, 0.0, -6.0), (0.15, -95.0, -15.0, 0.5), (1.6, st['yaw2'], st['pitch2'], 0.6)])
    Cm = cam_pose(t, pos, look(t), amp=0.9, bob=bb, lens=24.0)
    yawb = look(t)[0]
    Bm = body_at(pos, yawb, 10)
    pose_arm('R', st['arm'](T), Bm); hide_arm('L')
    tw = S['towel']; th = S['towel_hang']
    if T < 5.2: th.hide_render = False; tw.hide_render = True
    elif T < 6.25:
        th.hide_render = True; tw.hide_render = False
        tw.matrix_world = hand_m('R') @ Matrix.Translation((0, 0.08, -0.035)) @ Matrix.Rotation(math.radians(90), 4, 'X')
    else:
        th.hide_render = True; tw.hide_render = False
        tw.matrix_world = Matrix.Translation(S['SINK_BOTTOM'] + Vector((0, 0, 0.012))) @ Matrix.Rotation(math.radians(12), 4, 'Z')
    # dripping tap (one drop every 1.1 s; after the towel the drops land silently)
    ph = (T % 1.1) / 1.1
    S['drop'].location = S['TAP_TIP'] - Vector((0, 0, 0.4 * ph ** 2))
    S['drop'].hide_render = ph > 0.96
    focus((S['SINK_BOTTOM'] - Cm.translation).length if t > 1.6 else 1.5, 2.6)
    return {'drip': 1 if ph < 0.04 else 0}

@reg_setup('s10')
def _s10(st):
    C.load_char('girl', 'girl'); C.girl_materials('girl')
    # sneakers she took off: a rest-pose copy of her shoes, set aside on the floor
    sh = C.obj('girl', 'Cloth_shoes06')
    cp = sh.copy(); cp.data = sh.data.copy(); sc.collection.objects.link(cp)
    for m in list(cp.modifiers): cp.modifiers.remove(m)
    cp.parent = None; cp.hide_render = False; cp.matrix_world = Matrix.Translation((0.05, -1.55, 0.0)) @ Matrix.Rotation(math.radians(70), 4, 'Z'); st['shoes'] = cp
    h = C.pov_eye_height('girl', sit_bench(), seat=0.45)
    st['eye'] = Vector((-0.39, -2.05, h))
@reg_frame('s10')
def _f10(sid, T, st):
    corridor_emerg(T); fisheye(False)
    eye = st['eye']
    look = Look([(0.0, -88.0, -60.0), (2.6, -80.0, -66.0, 0.8)])
    Cm = cam_pose(T, eye, look(T), amp=0.8, lens=24.0)
    e = sit_bench()
    # wiggle toes / flex the right foot once the sock is pulled
    e += [('foot.R', X, -10 * M.ss(2.0, 2.6, T) * (1 - M.ss(3.4, 4.0, T)))]
    C.girl_pov_body(e, Cm, -88.0)
    Bm = body_at(eye, -88.0, 35)
    rig = C.CH['girl']['rig']; ank = rig.matrix_world @ rig.pose.bones['lowerleg01.R'].tail
    if 'arm' not in st:
        pa = solve_pose('R', Bm, ank + Vector((0, 0, 0.06)), [((0, 0, -1), Vector((0, 0, -1)) + (ank - eye).normalized() * 0.2, 1.0), ((0, 1, 0), Vector((0, 0, -1)), 0.4)], base=dict(wx=0.15, wy=0.45, wz=-0.45, **PINCH))
        pk = dict(pa); pk.update(wz=pa['wz'] + 0.18, wy=pa['wy'] - 0.1)
        st['arm'] = ArmTrack([(0.0, dict(pa, **PINCH)), (0.6, dict(pa, wz=pa['wz'] + 0.03, **PINCH)), (1.4, dict(pa, wz=pa['wz'] + 0.06, **PINCH)), (2.0, dict(pk, **RELAX)), (5.0, dict(pk, **RELAX))], 'R', tremor=1.2)
    pose_arm('R', st['arm'](T), Bm); hide_arm('L')
    focus((ank - Cm.translation).length, 3.2)
    return {}
def sit_bench():
    return [('upperleg01.L', X, -88), ('upperleg01.R', X, -88), ('lowerleg01.L', X, 66), ('lowerleg01.R', X, 72), ('upperleg01.L', Z, 6), ('upperleg01.R', Z, -6),
            ('spine03', X, 4), ('spine02', X, 3)]

@reg_setup('s11')
def _s11(st):
    build_phone(); phone_image('tex/phone_silent.png')
    st['eye'] = Vector((0.1, -0.9, 1.57)); yw, pt = 175.0, -30.0; st['yaw'] = yw; st['pitch'] = pt
    Cm = yaw_pitch_matrix(st['eye'], yw, pt); Bm = body_at(st['eye'], yw, 6)
    phone_in_hand_setup(st, 'L', Bm, Cm, dist=0.21, dx=-0.005, dy=0.0, tilt=5.0)
    st['arm'] = ArmTrack([(0.0, dict(st['p_phone'], **HOLDPH))], 'L', tremor=1.2)
@reg_frame('s11')
def _f11(sid, T, st):
    corridor_emerg(T); fisheye(False)
    Cm = cam_pose(T, st['eye'], (st['yaw'], st['pitch']), amp=0.6, lens=24.0)
    Bm = body_at(st['eye'], st['yaw'], 6)
    pose_arm('L', st['arm'](T), Bm); hide_arm('R')
    phone_follow('L', st['p_phone_off'])
    on = M.ss(0.3, 0.5, T); phone_on(on * (0.8 if T > 2.4 else 1.0)); phone_light(0.5 * on)
    focus((SB.PHONE.matrix_world.translation - Cm.translation).length, 2.6)
    return {'vibrate_off': 1 if abs(T - 0.6) < 0.03 else 0}

@reg_setup('s12')
def _s12(st):
    st['eye'] = Vector((0.1, -0.9, 1.57)); st['yaw'] = 175.0; st['pitch'] = -62.0
@reg_frame('s12')
def _f12(sid, T, st):
    corridor_emerg(T); fisheye(False)
    Cm = cam_pose(T, st['eye'], (st['yaw'], st['pitch'] + 30 * M.ss(2.2, 3.6, T)), amp=0.7, lens=24.0)
    Bm = body_at(st['eye'], st['yaw'], 4)
    # two braids hang over her shoulders; both hands take them up and tuck them behind the collar
    for k in list(st.get('braids', [])):
        for ch in list(k.children): bpy.data.objects.remove(ch)
        bpy.data.objects.remove(k)
    st['braids'] = []
    fwd = look_dir(st['yaw'], 0); right = fwd.cross(Vector((0, 0, 1))).normalized()
    eye = Cm.translation
    u = M.ss(1.6, 3.4, T)
    for s, sg in (('R', 1), ('L', -1)):
        root = eye - fwd * 0.07 + right * sg * 0.08 - Vector((0, 0, 0.11))
        hang_mid = root + fwd * 0.21 + right * sg * 0.02 - Vector((0, 0, 0.2)); hang_tip = root + fwd * 0.24 + right * sg * 0.01 - Vector((0, 0, 0.44))
        grab = M.ss(0.4, 0.9, T)
        hand_t = hang_mid + (Vector(root) - fwd * 0.06 + Vector((0, 0, 0.05)) - hang_mid) * u
        tip = hang_tip + (root - fwd * 0.12 - Vector((0, 0, 0.12)) - hang_tip) * u
        mid = hang_mid * (1 - grab) + hand_t * grab
        pts = C.smooth_path([tuple(root), tuple(root + (mid - root) * 0.5 + fwd * 0.03), tuple(mid), tuple(mid + (tip - mid) * 0.5), tuple(tip)], 36)
        cv, rad = braid_curves(pts, width=0.024, seed=5 + sg)
        st['braids'].append(hair_obj('braid%s' % s, cv, rad))
        p = dict(DEF_P); p.update(PINCH)
        d = to_body(Bm, s, (hand_t - Bm.translation)) if False else None
        if 'k' + s not in st:
            st['k' + s] = [solve_pose(s, Bm, hang_mid + fwd * 0.01, [((0, 0, -1), right * -sg, 1.0), ((0, 1, 0), Vector((0, 0, 1)), 0.4)], base=dict(wx=0.12, wy=0.25, wz=-0.25, **PINCH)),
                           solve_pose(s, Bm, root - fwd * 0.04 + Vector((0, 0, 0.06)), [((0, 0, -1), -fwd, 1.0), ((0, 1, 0), -fwd + Vector((0, 0, 0.3)), 0.4)], base=dict(wx=0.12, wy=0.05, wz=0.05, **PINCH))]
            a, b = st['k' + s]; r0 = dict(a); r0.update(wx=0.2, wy=0.18, wz=-0.42)
            st['arm' + s] = ArmTrack([(0.0, dict(r0, **RELAX)), (0.6, dict(a, **RELAX)), (1.0, dict(a, **PINCH)), (1.6, dict(a, **PINCH)), (3.4, dict(b, **PINCH)), (3.8, dict(b, **RELAX)), (4.0, dict(b, **RELAX))], s, tremor=1.0)
        pose_arm(s, st['arm' + s](T), Bm)
        if T > 3.6: st['braids'][-1].hide_render = True
    focus(0.38, 2.6)
    return {}

@reg_setup('s13')
def _s13(st):
    st['eye'] = Vector((0.24, -0.64, 1.58))
    lever = Vector((0.37, -0.0, 1.02))
    st['lever'] = lever
    d = lever - st['eye']; st['yaw'] = -8.0
    Bm = body_at(st['eye'], -8.0, 4)
    pl = solve_pose('R', Bm, lever + Vector((0.0, -0.03, 0.012)), [((0, 0, -1), Vector((0, 0, -1)), 1.0), ((0, 1, 0), Vector((-1, 0, 0)), 0.6)], base=dict(wx=0.12, wy=0.4, wz=-0.35, **GRIP))
    st['pl'] = pl
@reg_frame('s13')
def _f13(sid, T, st):
    corridor_emerg(T); fisheye(False)
    door = S['door']
    ang = -14 * M.ss(1.3, 2.2, T) - 16 * M.ss(3.8, 5.0, T)
    door.rotation_euler = (0, 0, math.radians(ang))
    eye = st['eye'] + Vector((0.08, 0.06, 0)) * M.ss(4.6, 5.8, T)
    look = Look([(0.0, -4.0, -38.0), (2.4, -6.0, -38.0, 0.6), (4.8, -14.0, -10.0, 0.7)])
    Cm = cam_pose(T, eye, look(T), amp=0.8, hold=M.ss(2.2, 2.3, T) * (1 - M.ss(3.6, 3.7, T)), lens=24.0)
    Bm = body_at(eye, -8.0, 4)
    bpy.context.view_layer.update()
    # the hand rides the lever as the door swings
    lev = door.matrix_world @ Vector((0.82, -0.06, 1.02))
    pl = dict(st['pl'])
    off = lev - st['lever']
    d = to_body(Bm, 'R', off)
    pl.update(wx=pl['wx'] + d.x, wy=pl['wy'] + d.y, wz=pl['wz'] + d.z - 0.012 * M.ss(0.9, 1.2, T))
    r0 = dict(pl); r0.update(wx=0.22, wy=0.18, wz=-0.42)
    w = M.ss(0.2, 0.9, T)
    p = {k: r0.get(k, 0) * (1 - w) + pl.get(k, 0) * w for k in pl}
    p.update({k: RELAX[k] * (1 - w) + GRIP[k] * w for k in GRIP})
    tr = ArmTrack([(0.0, p)], 'R', tremor=1.4)
    pose_arm('R', tr(T), Bm); hide_arm('L')
    focus(1.8 if T > 2.0 else 0.6, 2.6)
    return {'creak': 1 if 1.3 <= T < 1.35 or 3.8 <= T < 3.85 else 0}

# ------------------------------------------------------------------ STAIRWELL: scenes 5 + 6
SEAT = {   # zombie, (x, y, z_seat, face_dir)
    'Z2': (0.33, 1.72, 0.5, (0.15, -1)),     # flight A, wall side, step 3 seat
    'Z3': (0.42, 4.0, 1.5, (0.5, -1)),       # mid landing corner, back to the wall
    'Z5': (2.38, 2.45, 2.17, (-0.15, 1)),    # flight B, wall side
}
def seat_zombie(tag, T, seed, jerk=None, rise=0.0, look_at=None, extra=()):
    x, y, zs, fd = SEAT[tag]
    e = [(b, a, d * (1 - rise)) for (b, a, d) in sit_pose_step()] + P.hunch(0.7 + 0.3 * rise) + C.ztremor(T, seed, 1.0, jerk=jerk)
    C.place_seat(tag, x, y, fd, e + list(extra), zs + 0.45 * rise)
def sit_pose_step():
    return [('upperleg01.L', X, -78), ('upperleg01.R', X, -84), ('lowerleg01.L', X, 70), ('lowerleg01.R', X, 82),
            ('upperleg01.L', Z, 9), ('upperleg01.R', Z, -7), ('spine03', X, 14), ('spine02', X, 10),
            ('upperarm01.L', X, 20), ('upperarm01.R', X, 26), ('lowerarm01.L', X, -48), ('lowerarm01.R', X, -40)]
def stairs_setup(st, which=('Z2', 'Z3', 'Z5')):
    for z in which: C.zombify(z)
@reg_setup('s14')
def _s14(st): stairs_setup(st)
@reg_frame('s14')
def _f14(sid, T, st):
    seat_zombie('Z2', T, 11); seat_zombie('Z3', T, 31, jerk=[(4.2, -10, 6, 0.5)]); seat_zombie('Z5', T, 51)
    u = M.ss(3.2, 6.0, T)
    pos = Vector((0.75, 0.45 + 0.5 * u, 1.58 + 0.15 * u))
    bb = bob('zB_walk', T, 0.35 * M.ss(3.0, 3.6, T), 0.6)
    look = Look([(0.0, 20.0, -4.0), (1.4, 12.0, 10.0, 0.9), (2.6, -6.0, 22.0, 0.9), (3.8, 14.0, 4.0, 0.9)])
    Cm = cam_pose(T, pos, look(T), amp=0.7, hold=1.0 - u * 0.6, bob=bb, lens=24.0)
    hide_arms()
    focus((C.head_pos('Z2') - Cm.translation).length, 2.8)
    return {}
@reg_setup('s15')
def _s15(st):
    stairs_setup(st)
@reg_frame('s15')
def _f15(sid, T, st):
    seat_zombie('Z2', T + 6, 11); seat_zombie('Z3', T + 6, 31); seat_zombie('Z5', T + 6, 51)
    u = M.ss(0.3, 6.6, T)
    y = 1.0 + 2.2 * u; x = 0.88 - 0.08 * math.sin(u * math.pi)
    z = SS.step_z(x, y, 0.0) + 1.55
    pos = Vector((x, y, z))
    bb = bob('zB_walk', T, 0.4, 0.55)
    hz = C.head_pos('Z2')
    look = Look([(0.0, 6.0, 12.0), (1.3, yaw_of(hz - Vector((0.85, 1.4, 2.0))), -42.0, 0.9), (4.6, 4.0, 14.0, 0.9)])
    Cm = cam_pose(T, pos, look(T), amp=0.8, hold=0.7, bob=bb, lens=24.0)
    Bm = body_at(pos, 4.0, 8)
    hide_arms()
    focus((hz - Cm.translation).length if 1.2 < T < 4.8 else 2.5, 2.8)
    return {}
@reg_setup('s16')
def _s16(st): stairs_setup(st)
@reg_frame('s16')
def _f16(sid, T, st):
    # strict POV (fix 2026-12-10): she stands on the mid landing ~1.2 m from Z3 (face visible, head only slightly bowed);
    # the right braid slips forward off her shoulder INTO frame from the lower right, swings toward Z3 and her right hand
    # catches it close to her face (no long reach -> no sleeve tube, nothing of her head/back in frame)
    seat_zombie('Z2', T + 13, 11); seat_zombie('Z3', T + 13, 31, extra=[('neck01', X, -8), ('head', X, -10), ('head', Z, 14)]); seat_zombie('Z5', T + 13, 51)
    u = M.ss(4.6, 6.0, T)
    pos = Vector((1.42 + 0.3 * u, 3.86 - 0.12 * u, 1.5 + 1.50))
    fz = C.eye_center('Z3')
    d = fz - pos; yz, pz = yaw_of(d), pitch_of(d)
    if 'tipC' not in st:
        Cm0 = cam_pose(0.0, pos, (yz, pz), amp=0.0, lens=24.0)
        st['fh'] = look_dir(yz, 0); st['right'] = cam_axis(Cm0, (1, 0, 0))
    fh = st['fh']; right = st['right']; up = Vector((0, 0, 1))
    root = pos + right * 0.085 - up * 0.10 - fh * 0.02
    tipC = root + fh * 0.30 - up * 0.17 - right * 0.02          # where the hand catches it (in frame, lower right)
    st['tipC'] = tipC
    cd = tipC - pos
    look = Look([(0.0, yz + 4, pz + 6), (1.0, yz, pz, 0.5), (1.75, yaw_of(cd) * 0.5 + yz * 0.5, pitch_of(cd) * 0.6 + pz * 0.4, 0.25),
                 (3.4, yz, pz, 0.6), (4.8, yz - 40, pz + 22, 0.9)])
    Cm = cam_pose(T, pos, look(T), amp=0.6, hold=M.ss(1.4, 1.5, T) * (1 - M.ss(4.4, 4.6, T)), lens=24.0)
    Bm = body_at(pos, yz, 12)
    for k in list(st.get('braids', [])):
        for ch in list(k.children): bpy.data.objects.remove(ch)
        bpy.data.objects.remove(k)
    swing = M.ss(1.15, 1.75, T); over = math.sin(math.pi * M.ss(1.6, 2.05, T)); catch = M.ss(1.95, 2.1, T); back = M.ss(3.6, 4.6, T)
    tip0 = root - up * 0.34 + fh * 0.03                         # hanging behind her shoulder, out of frame
    tipS = tipC + (fz - tipC).normalized() * 0.10 * over        # swings past the catch point toward Z3
    tip = tip0 + (tipS - tip0) * swing
    tip = tip + (tipC - tip) * catch
    tip = tip + (root - up * 0.30 - fh * 0.06 - tip) * back     # tucked back over the shoulder
    mid = root + (tip - root) * 0.5 + fh * 0.03 + up * 0.02
    pts = C.smooth_path([tuple(root), tuple(mid), tuple(tip)], 36)
    cv, rad = braid_curves(pts, width=0.024, seed=9)
    st['braids'] = [hair_obj('braidR', cv, rad)]
    if 'pc' not in st:
        pc = solve_pose('R', Bm, tipC + Vector((0, 0, 0.01)), [((0, 0, -1), (tipC - pos).normalized(), 1.0), ((0, 1, 0), right * -1, 0.5)], base=dict(wx=0.1, wy=0.45, wz=-0.35, **PINCH))
        r0 = dict(pc); r0.update(wx=0.22, wy=0.2, wz=-0.5)
        st['pc'] = pc
        st['arm'] = ArmTrack([(0.0, dict(r0, **RELAX)), (1.7, dict(r0, **RELAX)), (1.98, dict(pc, **RELAX)), (2.1, dict(pc, **PINCH)), (3.6, dict(pc, **PINCH)), (4.6, dict(r0, wz=-0.2, wy=0.1, **PINCH)), (6.0, dict(r0, **RELAX))], 'R', tremor=2.2)
    pose_arm('R', st['arm'](T), Bm); hide_arm('L')
    near_t = 1.75 < T < 3.5
    focus((tipC - Cm.translation).length if near_t else (fz - Cm.translation).length, 2.8)
    return {}

F5 = 3.0
@reg_setup('s17')
def _s17(st): pass
@reg_frame('s17')
def _f17(sid, T, st):
    pos = Vector((0.85, 0.22, F5 + 1.5))
    look = Look([(0.0, 4.0, 10.0), (1.6, -6.0, 18.0, 0.9), (3.2, 12.0, 6.0, 0.9), (4.4, 2.0, 10.0, 0.6)])
    Cm = cam_pose(T, pos, look(T), amp=0.9, lens=24.0)
    hide_arms()
    focus(1.8, 2.8)
    return {}
@reg_setup('s18')
def _s18(st):
    C.load_char('girl', 'girl'); C.girl_materials('girl')
    st['h'] = C.pov_eye_height('girl', [('spine03', X, 10)])
@reg_frame('s18')
def _f18(sid, T, st):
    pos = Vector((0.7, 0.32, F5 + st['h']))
    tp = Vector(st.get('photo_at', (0.8, 0.55, F5))) - pos
    look = Look([(0.0, 6.0, -45.0), (0.25, yaw_of(tp), pitch_of(tp) + 8, 0.5)])
    Cm = cam_pose(T, pos, look(T), amp=0.9, lens=24.0)
    step = M.ss(0.4, 1.45, T); lift = math.sin(step * math.pi)
    e = [('upperleg01.R', X, -26 * step - 22 * lift), ('lowerleg01.R', X, 22 * step + 38 * lift), ('foot.R', X, -6 * step), ('upperleg01.L', X, 6 * step), ('spine03', X, 4)]
    rig = C.girl_pov_body(e, Cm, 6.0, fwd=0.13)
    if 'photo_at' not in st:   # the frame lies exactly where this step lands
        e2 = [('upperleg01.R', X, -26), ('lowerleg01.R', X, 22), ('foot.R', X, -6), ('upperleg01.L', X, 6), ('spine03', X, 4)]
        C.girl_pov_body(e2, Cm, 6.0, fwd=0.13); ft = rig.matrix_world @ rig.pose.bones['foot.R'].tail
        st['photo_at'] = (ft.x, ft.y - 0.02, F5 + 0.002); C.girl_pov_body(e, Cm, 6.0, fwd=0.13)
    S['photo'].location = st['photo_at']
    crunch = T >= 1.5
    set_value('CRACK', 1.0 if crunch else 0.0)
    for sh in S['shards']: sh.hide_render = not crunch
    hide_arms()
    focus((S['photo'].location - Cm.translation).length, 3.2)
    return {'crunch': 1 if abs(T - 1.5) < 0.03 else 0}
@reg_setup('s19')
def _s19(st):
    stairs_setup(st)
    # floor-5 corridor beyond the open stair door (x < 0), the laundry door open at its end
    box('k5_floor', -12, 0, -0.2, 1.5, F5 - 0.05, F5, MAT['floortile'], 0); box('k5_ceil', -12, 0, -0.2, 1.5, F5 + 2.6, F5 + 2.65, MAT['ceiling'], 0)
    box('k5_wS', -12, -0.2, -0.3, -0.2, F5, F5 + 2.6, MAT['wallpaint_d'], 0)
    box('k5_wN1', -12, -9.4, 1.5, 1.6, F5, F5 + 2.6, MAT['wallpaint_d'], 0); box('k5_wN2', -8.5, -0.2, 1.5, 1.6, F5, F5 + 2.6, MAT['wallpaint_d'], 0)
    box('k5_wN3', -9.4, -8.5, 1.5, 1.6, F5 + 2.1, F5 + 2.6, MAT['wallpaint_d'], 0)
    box('k5_end', -12.1, -12, -0.3, 1.6, F5, F5 + 2.6, MAT['wallpaint_d'], 0)
    for k, x in enumerate((-2.5, -5.5)):
        for yy, rot in ((1.47, 0), (-0.17, 0)):
            dd = SS.door_leaf('k5_d%d%.0f' % (k, yy), 0.9, 2.06, 0.045, MAT['wooddoor'], 'lever', 1); dd.location = (x, yy, F5)
    box('k5_lroom', -9.6, -8.3, 1.6, 4.5, F5 - 0.05, F5, MAT['floortile'], 0)
    L = light('k5_red', 'POINT', (1.0, 0.05, 0.02), 40.0, 0.1, loc=(-8.9, 2.4, F5 + 2.2))
    L2 = light('k5_em', 'SPOT', (1.0, 0.8, 0.58), 30.0, 0.05, loc=(-4.0, 1.4, F5 + 2.3), spot=(120, 0.6)); aim(L2, (0, -0.5, -1))
@reg_frame('s19')
def _f19(sid, T, st):
    snap = [(0.8, 0, -38, 0.1)]
    rise = M.ss(1.3, 2.3, T)
    seat_zombie('Z2', T + 20, 11, jerk=snap, rise=rise); seat_zombie('Z3', T + 20, 31, jerk=[(0.85, -20, -34, 0.1)], rise=rise * 0.8); seat_zombie('Z5', T + 20, 51, jerk=[(0.9, 15, -30, 0.1)], rise=rise * 0.9)
    if T < 2.0:
        pos = Vector((1.15, 0.7, F5 + 1.56))
        look = Look([(0.0, 6.0, -55.0), (0.15, -20.0, -62.0, 0.35), (1.7, 70.0, -10.0, 0.25)])
        Cm = cam_pose(T, pos, look(T), amp=1.0, hold=1 - M.ss(0.9, 1.2, T), lens=24.0)
        focus((C.head_pos('Z2') - Cm.translation).length, 2.8)
    else:
        t = T - 2.0
        # run: through the stair door (x=0, y~0.5) then west along the corridor to the open laundry door
        path = [Vector((1.0, 0.6, F5 + 1.6)), Vector((-0.6, 0.55, F5 + 1.6)), Vector((-8.95, 0.7, F5 + 1.6))]
        sp = 4.0; s = t * sp
        l1 = (path[1] - path[0]).length
        if s < l1: pos = path[0] + (path[1] - path[0]) * (s / l1)
        else: pos = path[1] + (path[2] - path[1]).normalized() * min(s - l1, (path[2] - path[1]).length)
        yw = 90.0 + 8 * math.sin(t * 2) * (1 - M.ss(2.6, 3.4, t)) - 90.0 * M.ss(2.6, 3.4, t)
        bb = bob('girl_run', t, 1.0, 1.0, rot=1.2)
        Cm = cam_pose(T, pos, (yw, -4.0), amp=1.6, run=1.0, bob=bb, lens=22.0)
        focus(4.0, 3.5)
    hide_arms()
    return {}

# ------------------------------------------------------------------ SERVICE STAIRS + ROOF DOOR: scene 8
@reg_setup('s24')
def _s24(st): pass
@reg_frame('s24')
def _f24(sid, T, st):
    u = M.ss(0.0, 5.0, T)
    y = 0.3 + 2.4 * u; z = y / 4.2 * 2.7 + 1.55
    ph = T * 0.9
    limp = 0.035 * max(0.0, math.sin(ph * 2 * math.pi)) ** 3      # heavy dip on the hurt (right) foot
    bb = bob('zB_walk', T, 0.5, 0.7)
    bb = (bb[0], bb[1], bb[2] - limp, bb[3] - 3.0 * limp / 0.035 * 0.4, bb[4] + 3.5 * limp / 0.035)
    pos = Vector((0.24, y, z))
    Cm = cam_pose(T, pos, (-10.0, -16.0 + 6 * M.ss(3.5, 5.0, T)), amp=1.1, bob=bb, lens=24.0)
    Bm = body_at(pos, 0.0, 12)
    # right hand slides on the rail just ahead of the shoulder
    rail = Vector((0.47, y + 0.4, (y + 0.4) / 4.2 * 2.7 + 0.9 + 0.025))
    if 'base' not in st:
        st['base'] = solve_pose('R', Bm, rail, [((0, 0, -1), Vector((0, 0, -1)), 1.0), ((0, 1, 0), Vector((0, 1, 0.6)), 0.6)], base=dict(wx=0.35, wy=0.35, wz=-0.3, **GRIP))
        st['rail0'] = rail.copy(); st['B0'] = Bm.copy()
    p = dict(st['base']); p.update(GRIP)
    pose_arm('R', ArmTrack([(0.0, p)], 'R', tremor=1.6)(T), Bm); hide_arm('L')
    focus(2.4, 2.8)
    S['L_leak'].data.energy = 0.0
    return {'limp': 1 if math.sin(ph * 2 * math.pi) > 0.99 else 0}
V_EYE = Vector((0.02, 4.75, 2.7 + 1.57))
def chain_paths(u):
    """u 0 = wrapped through both pull handles, 1 = pulled free and hanging from her hand"""
    hl, hr = S['HANDLE_L'], S['HANDLE_R']
    wrapped = []
    for k in range(3):   # three loops through the two handles
        z = hl.z - 0.06 + k * 0.05
        wrapped += [(hl.x - 0.02, hl.y + 0.03, z), (hl.x - 0.02, hl.y - 0.04, z + 0.01), (hr.x + 0.02, hr.y - 0.04, z + 0.02), (hr.x + 0.02, hr.y + 0.03, z + 0.03)]
    wrapped += [(hr.x - 0.03, hr.y - 0.05, hr.z - 0.1), (hr.x - 0.03, hr.y - 0.06, hr.z - 0.22)]
    return np.array(wrapped)
@reg_setup('s25')
def _s25(st):
    st['chain'] = SS.chain('chain', chain_paths(0)); st['lock'] = SS.padlock('lock', tuple(Vector(chain_paths(0)[-1]) + Vector((0, 0, -0.03))))
    d = (S['HANDLE_L'] + S['HANDLE_R']) / 2 - V_EYE; st['yaw'] = yaw_of(d); st['pitch'] = pitch_of(d)
    Bm = body_at(V_EYE, st['yaw'], 6)
    tgt = (S['HANDLE_L'] + S['HANDLE_R']) / 2 + Vector((0, -0.05, -0.02))
    pc = solve_pose('L', Bm, tgt, [((0, 0, -1), Vector((0, 1, 0)), 1.0), ((0, 1, 0), Vector((0, 0, 1)), 0.5)], base=dict(wx=0.1, wy=0.45, wz=-0.25, **RELAX))
    r0 = dict(pc); r0.update(wx=0.22, wy=0.18, wz=-0.42)
    st['arm'] = ArmTrack([(0.0, dict(r0, **RELAX)), (2.6, dict(r0, **RELAX)), (3.4, dict(pc, **RELAX)), (5.0, dict(pc, **dict(RELAX, ci=0.4, cm=0.45)))], 'L', tremor=1.8)
@reg_frame('s25')
def _f25(sid, T, st):
    look = Look([(0.0, st['yaw'], st['pitch'] + 25), (0.8, st['yaw'], st['pitch'], 0.7), (2.0, st['yaw'] + 4, st['pitch'] - 4, 0.5)])
    Cm = cam_pose(T, V_EYE, look(T), amp=0.8, lens=24.0)
    Bm = body_at(V_EYE, st['yaw'], 6)
    pose_arm('L', st['arm'](T), Bm); hide_arm('R')
    rot = 0.4 + 0.25 * math.sin(T * 1.7)          # rotor wash: searchlight leaking around the doors
    S['L_leak'].data.energy = 60.0 * rot; MAT['leak'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 0.6 * rot
    focus(((S['HANDLE_L'] + S['HANDLE_R']) / 2 - Cm.translation).length, 2.6)
    return {'rotor': rot}
@reg_setup('s26')
def _s26(st):
    _s25(st)
    Bm = body_at(V_EYE, st['yaw'], 6)
    tgt = S['HANDLE_R'] + Vector((-0.02, -0.06, -0.06))
    pr = solve_pose('R', Bm, tgt, [((0, 0, -1), Vector((0.3, 1, 0)), 1.0), ((0, 1, 0), Vector((0, 0, 1)), 0.5)], base=dict(wx=0.1, wy=0.45, wz=-0.25, **GRIP))
    pout = dict(pr); pout.update(wx=pr['wx'] + 0.12, wy=pr['wy'] - 0.18, wz=pr['wz'] - 0.05)
    r0 = dict(pr); r0.update(wx=0.22, wy=0.18, wz=-0.42)
    st['armR'] = ArmTrack([(0.0, dict(r0, **RELAX)), (1.9, dict(r0, **RELAX)), (2.5, dict(pr, **GRIP)), (3.4, dict(pr, wz=pr['wz'] + 0.08, **GRIP)), (4.2, dict(pr, wz=pr['wz'] + 0.02, **GRIP)), (5.2, dict(pout, **GRIP)), (6.0, dict(pout, **GRIP))], 'R', tremor=2.0)
@reg_frame('s26')
def _f26(sid, T, st):
    peak = math.exp(-((T - 2.6) / 1.0) ** 2)
    look = Look([(0.0, st['yaw'], st['pitch'] + 6), (2.3, st['yaw'] - 3, st['pitch'] - 3, 0.5)])
    Cm = cam_pose(T, V_EYE, look(T), amp=0.8 + 0.8 * peak, lens=24.0)
    Bm = body_at(V_EYE, st['yaw'], 6)
    pose_arm('L', st['arm'](T + 2.0), Bm); pose_arm('R', st['armR'](T), Bm)
    u = M.ss(2.6, 5.2, T)
    for o in st['chain']: bpy.data.objects.remove(o)
    base = chain_paths(0); hand = np.array(palm_point('R'))
    n = len(base); keep = int(round(n * (1 - u)))
    pts = list(base[:max(2, keep)]) + [hand]
    if u > 0.98: pts = [hand, hand + np.array([0, 0, -0.25]), hand + np.array([0.02, 0.02, -0.45])]
    st['chain'] = SS.chain('chain', np.array(pts))
    st['lock'].location = Vector(pts[-1]) + Vector((0, 0, -0.04)) if u < 0.98 else Vector(hand) + Vector((0.02, 0.02, -0.5))
    S['L_leak'].data.energy = 60.0 * (0.4 + 1.6 * peak); MAT['leak'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 0.6 * (0.4 + 1.6 * peak)
    if T > 5.4:   # doors pushed a crack: cold light spills in
        a = 6 * M.ss(5.4, 6.0, T); S['doorL'].rotation_euler = (0, 0, math.radians(-a)); S['doorR'].rotation_euler = (0, 0, math.radians(a))
    focus(((S['HANDLE_L'] + S['HANDLE_R']) / 2 - Cm.translation).length, 2.6)
    return {'rotor': 0.4 + 1.6 * peak}

# ------------------------------------------------------------------ ROOFTOP: scenes 9 + 10
def heli_at(T0, T, start, vel, climb, yaw=0.0, tilt=-8.0):
    h = S['heli']; t = max(0.0, T - T0)
    h.location = Vector(start) + Vector(vel) * t + Vector((0, 0, climb * t))
    h.rotation_euler = (math.radians(tilt), math.radians(3 * math.sin(T * 0.8)), math.radians(yaw))
    set_value('ROTOR', T * 40.0)
    MAT['strobe'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 400.0 if (T % 1.1) < 0.06 else 0.0
def search_aim(target, length=None):
    sl = S['search']; bpy.context.view_layer.update()
    wp = sl.matrix_world.translation; d = (Vector(target) - wp)
    q = d.normalized().to_track_quat('-Z', 'Y')
    sl.matrix_world = Matrix.Translation(wp) @ q.to_matrix().to_4x4()
    SS.set_beam(length or d.length * 1.2)
def roof_common(T):
    set_value('BEAMD', 0.02)
@reg_setup('s27')
def _s27(st): pass
@reg_frame('s27')
def _f27(sid, T, st):
    roof_common(T)
    heli_at(0.0, T, (0.0, 24.0, 9.0), (1.2, 4.5, 0), 1.6, yaw=-15.0, tilt=-9.0)
    tx = 2.5 * math.sin(T * 0.9) + 1.0; ty = 6.0 + 3 * math.cos(T * 0.6)
    search_aim((tx, ty, 0.0))
    pos = Vector((0.0, 0.7 + 0.5 * M.ss(0.0, 1.5, T), 1.6))
    hp = S['heli'].location
    look = Look([(0.0, 0.0, 6.0), (0.6, yaw_of(hp - pos), pitch_of(hp - pos) - 3, 0.6)])
    bb = bob('zB_walk', T, 0.4 * (1 - M.ss(1.2, 1.8, T)), 0.9)
    Cm = cam_pose(T, pos, look(T), amp=1.4, run=0.15, bob=bb, lens=24.0)
    hide_arms()
    focus((hp - Cm.translation).length, 4.0)
    return {'rotor': 1.0}
@reg_setup('s28')
def _s28(st): pass
@reg_frame('s28')
def _f28(sid, T, st):
    roof_common(T)
    heli_at(-5.0, T, (0.0, 24.0, 9.0), (1.2, 4.5, 0), 1.6, yaw=-15.0, tilt=-9.0)
    pos = Vector((0.0, 1.2 + 4.3 * M.ss(0.0, 5.2, T), 1.62))
    hp = S['heli'].location
    # the searchlight sweeps across the roof and over her for a moment (3.0-3.7 s)
    sweep = M.ss(2.2, 4.6, T)
    tgt = Vector((-6 + 12 * sweep, pos.y + 2.0 - 2.0 * math.exp(-((T - 3.35) / 0.35) ** 2), 0.0))
    if abs(T - 3.35) < 0.45: tgt = pos + Vector((0, 0, -0.2))
    search_aim(tgt)
    bb = bob('girl_run', T, 0.9 * (1 - M.ss(4.6, 5.2, T)), 1.0, rot=1.0)
    Cm = cam_pose(T, pos, (yaw_of(hp - pos) * 0.6, min(32.0, pitch_of(hp - pos)) - 2), amp=1.5, run=0.9 * (1 - M.ss(4.6, 5.2, T)), bob=bb, lens=22.0)
    Bm = body_at(pos, 0.0, -5)
    # right arm up, waving over her head
    wv = math.sin(T * 2 * math.pi * 1.6)
    p = dict(DEF_P); p.update(FLAT); p.update(wx=0.17 + 0.06 * wv, wy=0.4, wz=0.3, tw=70 + 25 * wv, fl=-10, dv=12 * wv)
    pose_arm('R', ArmTrack([(0.0, p)], 'R', tremor=2.5)(T), Bm)
    p2 = dict(DEF_P); p2.update(RELAX); p2.update(wx=0.3, wy=0.3, wz=0.25, tw=60, fl=-5)
    pose_arm('L', ArmTrack([(0.0, p2)], 'L', tremor=2.5)(T), Bm) if T > 1.5 else hide_arm('L')
    focus(30.0, 4.0)
    return {'rotor': 1.0, 'flash': float(math.exp(-((T - 3.35) / 0.25) ** 2))}
KNEEL = [('upperleg01.L', X, -32), ('upperleg01.R', X, -36), ('lowerleg01.L', X, 120), ('lowerleg01.R', X, 118), ('foot.L', X, 40), ('foot.R', X, 40)]
@reg_setup('s29')
def _s29(st):
    C.load_char('girl', 'girl'); C.girl_materials('girl')
    st['hk'] = C.pov_eye_height('girl', KNEEL); st['hs'] = C.pov_eye_height('girl', [('spine03', X, 4)])
@reg_frame('s29')
def _f29(sid, T, st):
    roof_common(T)
    heli_at(-11.0, T, (0.0, 24.0, 9.0), (1.2, 4.5, 0), 1.6, yaw=-15.0, tilt=-9.0)
    search_aim(S['heli'].location + Vector((0, 25, -30)))
    drop = M.ss(1.0, 1.6, T)
    pos = Vector((0.0, 5.5, st['hs'] + (st['hk'] - st['hs']) * drop))
    hp = S['heli'].location
    look = Look([(0.0, yaw_of(hp - pos), pitch_of(hp - pos)), (1.65, 0.0, -72.0, 0.5), (3.6, yaw_of(hp - pos), pitch_of(hp - pos) - 4, 0.9)])
    Cm = cam_pose(T, pos, look(T), amp=1.3, run=0.3 * math.exp(-((T - 1.6) / 0.12) ** 2), lens=24.0)
    e = KNEEL if drop > 0.5 else [('spine03', X, 4)]
    C.girl_pov_body(e, Cm, 0.0, fwd=0.0)
    Bm = body_at(pos, 0.0, 10)
    p = dict(DEF_P); p.update(FLAT); p.update(wx=0.2, wy=0.28, wz=-0.55, tw=20, fl=30)
    if drop > 0.5:
        pose_arm('R', ArmTrack([(0.0, p)], 'R', tremor=3.0)(T), Bm); hide_arm('L')
    else: hide_arms()
    focus(0.75 if 1.6 < T < 3.6 else 40.0, 3.2)
    return {'rotor': max(0.0, 0.8 - 0.15 * T)}
@reg_setup('s30')
def _s30(st): pass
@reg_frame('s30')
def _f30(sid, T, st):
    roof_common(T)
    S['heli'].location = (0, 400, 50); S['search'].data.energy = 0.0
    pos = Vector((0.15, 2.6, 0.95))
    door = Vector((0.0, 0.05, 1.2)); d = door - pos
    look = Look([(0.0, 160.0, 2.0), (1.8, 175.0, 0.0, 1.2), (3.2, yaw_of(d), pitch_of(d), 0.9)])
    Cm = cam_pose(T, pos, look(T), amp=0.8, hold=M.ss(3.0, 3.5, T), lens=24.0)
    glow = M.ss(1.0, 6.0, T)
    k = glow * (0.85 + 0.15 * math.sin(T * 9.0))
    S['L_inside'].data.energy = 1.5 * k; set_value('DOORGLOW', 1.2 * k)
    hide_arms()
    focus(d.length, 2.8)
    return {'ring_far': glow}
@reg_setup('s31')
def _s31(st): pass
@reg_frame('s31')
def _f31(sid, T, st):
    roof_common(T)
    S['heli'].location = (0, 400, 50); S['search'].data.energy = 0.0
    pos = Vector((0.15, 2.6 - 0.12 * M.ss(0.0, 4.0, T), 0.95))
    door = Vector((0.0, 0.05, 1.25)); d = door - pos
    Cm = cam_pose(T, pos, (yaw_of(d), pitch_of(d)), amp=0.5, hold=1.0, lens=24.0 + 6 * M.ss(0.0, 4.0, T))
    k = 1.0 * (0.9 + 0.1 * math.sin(T * 9.0)); S['L_inside'].data.energy = 1.5 * k; set_value('DOORGLOW', 1.2 * k)
    hide_arms()
    focus(d.length, 2.8)
    return {'ring_near': 1.0, 'fadeout': float(M.ss(3.5, 4.0, T))}
