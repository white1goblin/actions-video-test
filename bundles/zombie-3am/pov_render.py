# zombie-3am driver (look-approval stills + motion checks). Entry name kept as pov_render.py so pov-hands.yml / gt-render.yml run it.
# FRAMES ids:  1..7 = approval stills (1920x1080, SAMP from env)   1000..1047 = zombie walk clip   1100..1147 = girl talk clip (960x540, 16 spp)
# Frames of different shots are rendered in separate Blender processes (each shot builds its own scene).
import bpy, os, sys, json, time, math, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

def parse_frames(s):
    out = []
    for part in s.split(','):
        part = part.strip()
        if not part: continue
        if '-' in part: a, b = part.split('-'); out += list(range(int(a), int(b) + 1))
        else: out.append(int(part))
    return out
from zshots import fshot_of as _fshot_of
def shot_of(f):
    if f >= 10000: return _fshot_of(f - 10000) or 'FNONE'
    if f == 8: return 'GSTILL'
    if 2000 <= f < 2100: return 'ZW3'
    if 2100 <= f < 2200: return 'GRUN'
    if 2200 <= f < 2300: return 'GTALK3'
    if f < 100: return 'S%d' % f
    if 1000 <= f < 1100: return 'ZWALK'
    if 1100 <= f < 1200: return 'GTALK'
    return 'S1'
FR = parse_frames(os.environ.get('FRAMES', '1'))
groups = {}
for f in FR: groups.setdefault(shot_of(f), []).append(f)
if len(groups) > 1 and not os.environ.get('ZGROUP'):
    for g, fl in groups.items():
        env = dict(os.environ); env['ZGROUP'] = g; env['FRAMES'] = ','.join(map(str, fl))
        print('SUBPROCESS', g, fl, flush=True)
        subprocess.run([bpy.app.binary_path, '-b', '-noaudio', '-P', os.path.abspath(__file__)], env=env)
    print('DONE'); sys.exit(0)
SHOT = list(groups.keys())[0]
FULL = SHOT.startswith('F')
CLIP = SHOT in ('ZWALK', 'GTALK')
if CLIP:
    os.environ['RX'] = '960'; os.environ['RY'] = '540'; os.environ['SAMP'] = os.environ.get('CLIPSAMP', '16')
if SHOT in ('ZW3', 'GRUN', 'GTALK3'):   # round-3 motion test clips: 960x540, more samples (denoised)
    os.environ['RX'] = os.environ.get('CRX', '960'); os.environ['RY'] = os.environ.get('CRY', '540'); os.environ['SAMP'] = os.environ.get('CLIPSAMP3', '40')
os.environ.setdefault('MBLUR', '0')

import numpy as np
from mathutils import Matrix, Vector, Quaternion
import pov_motion as M
from zenv import *
import zpose as P
from zpose import X, Y, Z
import zmocap as ZM
import zfilm as ZF
sc.cycles.use_denoising = os.environ.get('DENOISE', '1') == '1'
OUT = os.environ.get('OUTDIR', os.path.join(os.getcwd(), 'frames')); os.makedirs(OUT, exist_ok=True)
T0 = time.time()

# ------------------------------------------------------------------ characters (MPFB blends, stored as parts)
def load_char(name):
    path = '/tmp/z3_%s.blend' % name
    if not os.path.exists(path):
        parts = sorted(p for p in os.listdir(os.path.join(HERE, 'chars')) if p.startswith(name + '.blend.part'))
        with open(path, 'wb') as fo:
            for p in parts: fo.write(open(os.path.join(HERE, 'chars', p), 'rb').read())
    with bpy.data.libraries.load(path) as (src, dst): dst.collections = [name]
    col = bpy.data.collections[name]; sc.collection.children.link(col)
    rig = bpy.data.objects[name + '_Rig']; P.reset(rig)
    objs = [o for o in col.objects]
    for o in objs:   # hair: MakeHuman 'diffuseIntensity' mix washed the tint out to grey -> feed the tinted texture straight in
        if o.name.endswith('_Hair'):
            for sl in o.material_slots:
                nt = sl.material.node_tree; mx = nt.nodes.get('Mix'); pb = nt.nodes.get('Principled BSDF')
                if mx and pb:
                    nt.links.new(mx.outputs[2], pb.inputs['Base Color']); pb.inputs['Roughness'].default_value = 0.62
                    if 'Specular IOR Level' in pb.inputs: pb.inputs['Specular IOR Level'].default_value = 0.18
                    if 'Coat Weight' in pb.inputs: pb.inputs['Coat Weight'].default_value = 0.0
    for o in objs:
        if o.type == 'MESH':
            for m in o.modifiers:
                if m.type == 'SUBSURF': m.render_levels = 1
    if name == 'girl': ZF.girl_look(objs)
    if name in ('zA', 'zB', 'zC') and FULL: zlook(name, objs)
    return rig, objs
def place(rig, x, y, face_dir, pose_entries, z=0.0):
    P.reset(rig); P.apply(rig, pose_entries)
    a = math.atan2(face_dir[0], -face_dir[1])
    rig.location = (0, 0, 0); rig.rotation_euler = (0, 0, a); bpy.context.view_layer.update()
    dz = P.foot_drop(rig)
    rig.location = (x, y, z - dz + 0.02); bpy.context.view_layer.update()
    print('PLACE', rig.name, tuple(round(v, 2) for v in rig.location), 'head', tuple(round(v, 2) for v in head_pos(rig)), flush=True)
def sk(name, key, v):
    b = bpy.data.objects.get(name + '_Body')
    if b and b.data.shape_keys and key in b.data.shape_keys.key_blocks: b.data.shape_keys.key_blocks[key].value = v
def head_pos(rig):
    return rig.matrix_world @ rig.pose.bones['head'].head

# ------------------------------------------------------------------ POV rig (pov2 arms + camera), moved rigidly into each set
def W_for(t, pos, yaw, pitch):
    C = M.camera_matrix(t); f = -C[:3, 2]; p = C[:3, 3]
    y0 = math.degrees(math.atan2(-f[0], f[1])); p0 = math.degrees(math.asin(max(-1, min(1, f[2]))))
    r = Vector((math.cos(math.radians(y0)), math.sin(math.radians(y0)), 0))
    Rp = Matrix.Rotation(math.radians(pitch - p0), 4, r)
    Ry = Matrix.Rotation(math.radians(yaw - y0), 4, 'Z')
    W = Matrix.Translation(Vector(pos)) @ Ry @ Rp @ Matrix.Translation(-Vector(p))
    # level the horizon (remove the reference head roll), rotating eyes + arms together about the view axis
    Cm = W @ mat4(C); R3 = Cm.to_3x3(); fwd = (R3 @ Vector((0, 0, -1))).normalized(); right = (R3 @ Vector((1, 0, 0))).normalized()
    want = fwd.cross(Vector((0, 0, 1))).normalized()
    ang = math.atan2(right.cross(want).dot(fwd), right.dot(want)) * LEVEL
    cp = Cm.translation
    return Matrix.Translation(cp) @ Matrix.Rotation(ang, 4, fwd) @ Matrix.Translation(-cp) @ W
LEVEL = 1.0
def mat4(a): return Matrix([list(r) for r in a])
def pose_pov(t, W, arms=('R', 'L'), drop=0.0, yaw_off=0.0):
    Cm = W @ mat4(M.camera_matrix(t)); CAM.matrix_world = Cm
    Bm = W @ mat4(M.body_matrix(t))
    if drop or yaw_off:   # swing the arms (not the eyes) down / sideways about the camera: hands sit lower in frame, same pose
        cp = Cm.translation; right = Cm.to_3x3() @ Vector((1, 0, 0))
        R = Matrix.Rotation(math.radians(-drop), 4, right) @ Matrix.Rotation(math.radians(yaw_off), 4, 'Z')
        Bm = Matrix.Translation(cp) @ R @ Matrix.Translation(-cp) @ Bm
    palms = {}
    for s, arm in (('R', ARM_R), ('L', ARM_L)):
        on = s in arms
        for o in (arm, MESH_R if s == 'R' else MESH_L) + SLV[s]: o.hide_render = not on
        for h in HULLS:
            if h.parent in ((MESH_R,) if s == 'R' else (MESH_L,)): h.hide_render = not on
        p = M.arm_params(s, t)
        A, El, Sh, Wr = M.arm_object_matrix(s, t, p)
        arm.matrix_world = Bm @ mat4(A)
        q = M.bone_rotations(p)
        for pb in arm.pose.bones: pb.rotation_quaternion = q.get(pb.name, (1, 0, 0, 0))
        Bn = np.array(Bm)
        Ew = Bn @ np.r_[El, 1]; Sw = Bn @ np.r_[Sh, 1]; Ww = Bn @ np.r_[Wr, 1]
        dvec = (Ww[:3] - Ew[:3]); dvec /= np.linalg.norm(dvec)
        up, cuff = SLV[s]
        place_cyl(up, Sw[:3], Ew[:3] + dvec * 0.01, 0.050)
        place_cyl(cuff, Ew[:3] - dvec * 0.03, Ew[:3] + dvec * 0.075, 0.045)
    bpy.context.view_layer.update()
    for s, arm in (('R', ARM_R), ('L', ARM_L)):
        Mh = arm.matrix_world @ arm.pose.bones['hand'].matrix
        palms[s] = Mh @ Vector((0.0, 0.05, -0.03))
    return palms, Cm

def fingertip(arm, n): return arm.matrix_world @ arm.pose.bones[n].tail
def apply_fx(t, e, palms, Cm, arms, f, seed=0):
    """pov2 set_frame() hand FX (veins, glow lights, orbs, sparks, arcs, bolts, rings), driven by dict e"""
    for o in FXOBJ:
        cu = o.data; bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
    FXOBJ.clear()
    camR = Cm.to_3x3(); cpos = Cm.translation
    act = [s for s in 'RL' if s in arms] or ['R']
    mid = sum((palms[s] for s in act), Vector()) / len(act)
    burst_pos = mid + camR @ Vector((0, 0, -0.15))
    g = min(e['glow'], 2.0); flash = min(e['flash'], 1.0)
    for s in 'RL':
        on = s in arms
        LT['glow' + s].location = palms[s]; LT['glow' + s + 's'].location = palms[s] + camR @ Vector((0, 0, 0.02))
        LT['glow' + s].data.energy = (9.0 * g + 12.0 * flash) * e.get('glow_room', 1.0) if on else 0.0
        LT['glow' + s + 's'].data.energy = (0.6 * min(g, 1.0) + 0.6 * flash) if on else 0.0
    LT['burst'].location = burst_pos; LT['burst'].data.energy = min(30.0 * flash + 6.0 * g * e.get('burst_g', 0.0), 26.0)
    LT['lamp'].data.energy = 14.0 * e['lamp']; LT['phone'].data.energy = 0.25 + 1.1 * e['phone']
    LT['skinfill'].location = cpos + camR @ Vector((-0.35, 0.25, 0.05)); aim(LT['skinfill'], tuple(mid - LT['skinfill'].location))
    LT['skinbounce'].location = cpos + camR @ Vector((0.1, -0.55, -0.35)); aim(LT['skinbounce'], tuple(mid - LT['skinbounce'].location))
    LT['skinfill'].data.energy = 2.4 * e.get('skin_k', 1.0); LT['skinbounce'].data.energy = 1.1 * e.get('skin_k', 1.0)
    LT['skinfill'].data.color = e.get('skin_col', (1.0, 0.74, 0.56)); LT['skinbounce'].data.color = e.get('skin_col2', (1.0, 0.66, 0.48))
    set_all_value('T', t); set_all_value('VEIN', e['vein']); set_all_value('GROW', e['grow']); set_all_value('GLOWSKIN', min(e['glow'], 1.0))
    set_all_value('RIM', 0.06 + 0.22 * min(g, 1.5)); set_all_value('CRACK', 0.0); set_all_value('LFLASH', 0.0); set_all_value('HOLE', 0.0)
    MAT['bulb'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 0.05 + 6.0 * e['lamp']
    orb_size = 0.014 + 0.016 * g + 0.035 * flash
    MAT['orb'].node_tree.nodes['A'].outputs[0].default_value = min(0.08 + 0.16 * e['glow'], 0.5) if e['glow'] > 0.12 else 0.0
    MAT['orb'].node_tree.nodes['S'].outputs[0].default_value = 1.0 + 1.2 * min(e['glow'], 3)
    for s in 'RL':
        ORB[s].hide_render = s not in arms or SHOT == 'S7'
        billboard(ORB[s], palms[s] + camR @ Vector((0, 0, 0.02)), orb_size, Cm)
    for k, rg in enumerate(RING):
        u = e.get('shock', -1) - 0.07 * k
        if u < 0 or u > 1.0: rg.hide_render = True; continue
        rg.hide_render = False; R = 0.05 + 2.4 * (1 - math.exp(-u * 4.5))
        billboard(rg, burst_pos + camR @ Vector((0, 0, -0.1 - 0.5 * u)), R, Cm)
        MAT['ring'].node_tree.nodes['A'].outputs[0].default_value = 0.25 * max(0.0, 1.0 - u / 0.8)
        MAT['ring'].node_tree.nodes['S'].outputs[0].default_value = 1.0 * max(0.0, 1.0 - u / 0.8) + 0.2
    rng = np.random.RandomState(1234 + seed); lines = []
    for i in range(e['spark_n']):
        s = act[i % len(act)]; c = np.array(palms[s])
        ph0 = rng.uniform(0, 1); spd = rng.uniform(0.3, 1.0); rad0 = rng.uniform(0.04, 0.14)
        life = (t * spd * 0.6 + ph0) % 1.0
        ang = rng.uniform(0, 2 * np.pi) + t * rng.uniform(-2, 2)
        h = rng.uniform(-0.05, 0.05) + life * 0.12; r_ = rad0 * (0.6 + 0.6 * life)
        pnt = c + np.array([np.cos(ang) * r_, np.sin(ang) * r_ * 0.6, h])
        tang = np.array([-np.sin(ang), np.cos(ang) * 0.6, 0.6]) * 0.01
        if (1 - life) < 0.05: continue
        lines.append((np.array([pnt, pnt - tang]), np.array([1.0, 0.3]) * (1 - life)))
    if lines: curve_obj('sparks', lines, MAT['spark'], 0.0006)
    rb = np.random.RandomState(int(f // 2) * 7 + 1 + seed)
    if e['arcs'] > 0:
        arcs = []
        for k in range(min(e['arcs'], 4)):
            s = act[int(rb.rand() * len(act)) % len(act)]; arm = ARM_R if s == 'R' else ARM_L
            fa, fb = [str(x) for x in rb.choice(['index_3', 'middle_3', 'ring_3', 'pinky_3', 'thumb_2'], 2, replace=False)]
            arcs += bolt(np.array(fingertip(arm, fa)), np.array(fingertip(arm, fb)), rb, 0.26, 5, 1 if rb.rand() < 0.4 else 0, 1.0)
        if 'arc_to' in e:   # arcs from fingertips to a target point (lock panel)
            for k in range(e.get('arc_to_n', 2)):
                arm = ARM_R if 'R' in arms else ARM_L
                a = np.array(fingertip(arm, str(rb.choice(['index_3', 'middle_3', 'ring_3']))))
                arcs += bolt(a, np.array(e['arc_to']) + rb.normal(0, 0.01, 3), rb, 0.10, 4, 0, 0.8)
        curve_obj('arcs', arcs, MAT['bolt'], 0.0006); curve_obj('arcs_h', arcs, MAT['bolt_halo'], 0.0024)
    if e.get('bolts'):
        amt = e['bolt_amt']; bl_ = []
        for k in range(int(2 + 3 * amt)):
            th = rb.uniform(-1.0, 1.0); el = rb.uniform(-0.35, 0.55)
            dvec = np.array(camR @ Vector((math.sin(th) * 0.9, el, -1.0)).normalized())
            src = np.array(palms[act[k % len(act)]])
            bl_ += bolt(src, src + dvec * rb.uniform(1.2, 2.6), rb, 0.15, 6, 2, (0.5 + 0.5 * amt))
        curve_obj('bolts', bl_, MAT['bolt'], 0.0024); curve_obj('bolts_h', bl_, MAT['bolt_halo'], 0.009)
        MAT['bolt_halo'].node_tree.nodes['A'].outputs[0].default_value = 0.8
    LD.inputs[2].default_value = 0.003 + 0.012 * flash; LD.inputs[1].default_value = -0.02 - 0.03 * flash
    from bpy_extras.object_utils import world_to_camera_view
    p2 = world_to_camera_view(sc, CAM, burst_pos)
    return dict(bx=float(p2.x), by=float(1 - p2.y))

def fxd(tref, **over):
    e = dict(M.fx(tref)); e.update(lamp=0.0, phone=0.0, flash=0.0, shock=-1.0, bolts=False, mblur=0.0, lids=0.0, fade=1.0, shake=0.0, outside_lightning=0.0)
    e.update(over); return e
def hide_bedroom_props(h=True):
    for n in ('cup', 'phone'):
        o = bpy.data.objects.get(n)
        if o: o.hide_render = h
def hide_city(h=True):
    for o in CITY: o.hide_render = h
    for o in bpy.data.objects:
        if o.name.startswith('rain'): o.hide_render = h
def focus(d, fstop=4.0):
    CAM_D.dof.focus_distance = d; CAM_D.dof.aperture_fstop = fstop

# ------------------------------------------------------------------ eye light for the S06 reflection (only seen in the glass)
def glossy_only(o):
    for a, v in (('visible_camera', False), ('visible_diffuse', False), ('visible_glossy', True), ('visible_transmission', False), ('visible_shadow', False)):
        try: setattr(o, a, v)
        except Exception: pass
def eye_wisps(eyeL, eyeR, out_dir, side, seed=3):
    rng = np.random.RandomState(seed); smoke = []; threads = []
    for c, sgn in ((eyeL, 1), (eyeR, -1)):
        c = np.array(c)
        for k in range(6):   # smoky wisps: curling ribbons drifting out and to the side
            pts = []; rad = []
            ph = rng.uniform(0, 6.28); L = rng.uniform(0.05, 0.12)
            for i in range(24):
                u = i / 23.0
                d = np.array(out_dir) * (0.012 + 0.05 * u) + np.array(side) * sgn * L * u ** 1.2 + np.array((0, 0, 1)) * (0.06 * u * u + 0.01 * math.sin(ph + u * 9))
                d += np.array(side) * 0.012 * math.sin(ph * 1.7 + u * 11) + np.array(out_dir) * 0.01 * math.cos(ph + u * 7)
                pts.append(c + d); rad.append((1 - u) ** 1.3)
            smoke.append((np.array(pts), np.array(rad)))
        for k in range(2):   # thin crackling threads
            tgt = c + np.array(side) * sgn * rng.uniform(0.04, 0.09) + np.array((0, 0, 1)) * rng.uniform(-0.015, 0.04) + np.array(out_dir) * 0.03
            threads += bolt(c + np.array(out_dir) * 0.01, tgt, rng, 0.25, 4, 0, 0.8)
    a = curve_obj('eye_smoke', smoke, MAT['bolt_halo'], 0.0035); b = curve_obj('eye_threads', threads, MAT['bolt'], 0.0006)
    c2 = curve_obj('eye_threads_h', threads, MAT['bolt_halo'], 0.0025)
    for o in (a, b, c2):
        glossy_only(o)
        if o in FXOBJ: FXOBJ.remove(o)
    return [a, b, c2]

# ------------------------------------------------------------------ shots
STILL_NAMES = {8: 'girl_fixed', 1: 'girl_glass', 2: 'zombie_doorway', 3: 'three_zombies', 4: 'corridor_lights_dying', 5: 'lock_panel_hand', 6: 'window_street', 7: 'stairwell_reflection'}
CH = {}
def need(*names):
    for n in names:
        if n not in CH: CH[n] = load_char(n)
def girl_face(t, talk=0.0, scared=0.7):
    sk('girl', 'X_eyebrows-left-inner-up', 0.55 * scared); sk('girl', 'X_eyebrows-right-inner-up', 0.55 * scared)
    sk('girl', 'X_mouth-open', 0.15 + 0.5 * talk); sk('girl', 'X_mouth-parling', 0.25 + 0.3 * talk)
    bl = max(0.0, 1.0 - abs((t % 3.1) - 0.8) / 0.07) if t >= 0 else 0.0
    sk('girl', 'X_eye-left-closure', bl); sk('girl', 'X_eye-right-closure', bl)
def girl_pose(t, talk=0.0):
    e = P.idle(t)
    e += [('head', X, -3 + 2.5 * talk * math.sin(t * 9)), ('head', Z, 4 * math.sin(t * 0.7)), ('head', Y, 3 + 2 * math.sin(t * 0.5)), ('neck01', X, 2)]
    e += [('upperarm01.L', X, -35), ('lowerarm01.L', X, -95), ('upperarm01.L', Y, -22), ('wrist.L', X, 25)]   # left hand up near the glass
    return e
def env_bedroom():
    set_fluo(0.0); set_red(0.0); set_led(1, 0); set_bedroom_lights(True); set_street(True); hide_bedroom_props(False)
def env_corridor(fluo=1.0, red=0.0):
    set_fluo(fluo); set_red(red); set_bedroom_lights(False); set_street(False); hide_bedroom_props(True)

def setup(shot, f):
    """returns (e, arms, tref, seed) after placing camera + characters for frame f"""
    t = f / 24.0
    if shot == 'S1' or shot == 'GTALK':
        tl = (f - 1100) / 24.0 if shot == 'GTALK' else 0.55
        if 'girl' not in CH: need('girl')
        env_corridor(fluo=[0.0] * len(FLUO), red=1.0)
        LT['sec_mon'].data.energy = 10.0; LT['sec_lamp'].data.energy = 3.5; LT['sec_lamp'].location = (7.5, -10.16, 2.15)
        LT['sec_key'] = light('sec_key', 'AREA', (1.0, 0.93, 0.86), 17.0, loc=(7.2, -10.13, 1.95)); LT['sec_key'].data.size = 0.45; aim(LT['sec_key'], (0.35, -0.15, -0.35))
        MAT['monitor'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 0.12
        talk = 0.0
        if shot == 'GTALK':   # "Hey! Hey! Over here!"
            for c in (0.15, 0.55, 1.05, 1.25, 1.45): talk = max(talk, math.exp(-((tl - c) / 0.07) ** 2))
        else: talk = 0.6
        place(CH['girl'][0], 7.55, -10.33, (0, 1), girl_pose(tl, talk)); girl_face(tl, talk)
        W = W_for(20.2, (7.5, -9.72, 1.56), 180.0, -1.0)
        palms, Cm = pose_pov(20.2, W, arms=())
        focus((head_pos(CH['girl'][0]) - Cm.translation).length + 0.05, 2.8)
        return fxd(20.2, glow=0.0, spark_n=0, arcs=0), (), 20.2, 0
    if shot == 'S2':
        need('zA'); env_bedroom(); set_door(-100); set_fluo([0.25 if i in (0, 1) else 0.8 for i in range(len(FLUO))])
        place(CH['zA'][0], 1.72, 1.38, (-0.7, -0.8), P.hunch(1.0) + [('upperarm01.L', X, 25), ('upperarm01.R', X, 35), ('head', X, -10)])
        W = W_for(18.5, (0.19, -0.18, 1.25), -38.0, 3.0)
        palms, Cm = pose_pov(18.5, W, drop=24.0, yaw_off=-4.0)
        focus((head_pos(CH['zA'][0]) - Cm.translation).length, 4.0)
        return fxd(18.5, glow_room=1.0), ('R', 'L'), 18.5, 0
    if shot == 'S3':
        need('zA', 'zB', 'zC'); env_corridor(fluo=[1.0 if i != 3 else 0.35 for i in range(len(FLUO))], red=0.0)
        place(CH['zA'][0], 2.0, -6.4, (0.05, 1), P.shamble(0.3)[0]); place(CH['zB'][0], 2.8, -7.3, (-0.1, 1), P.shamble(1.1, 0.8)[0])
        place(CH['zC'][0], 2.4, -8.4, (0.0, 1), P.shamble(0.7)[0] + [('head', Z, 25), ('head', Y, -5)])   # one turns its head toward camera
        W = W_for(28.2, (2.05, 1.25, 1.62), 180.0, -3.0)
        palms, Cm = pose_pov(28.2, W, drop=14.0)
        focus(10.5, 5.6)
        return fxd(28.2, glow=0.35, vein=1.0, spark_n=4, arcs=0), ('R', 'L'), 28.2, 0
    if shot == 'S4':
        need('zC'); env_corridor(fluo=[0.0 if -6.0 < FLUO[i][1].location.y else (0.12 if i == 4 else 1.0) for i in range(len(FLUO))], red=1.0)
        e_, _ = P.shamble(0.2, 1.0, 1.1)
        place(CH['zC'][0], 2.3, -6.9, (0, 1), e_ + [('upperarm01.L', X, 55), ('upperarm01.R', X, 60), ('spine04', X, 8), ('head', X, -18)])
        W = W_for(23.6, (2.45, -2.4, 1.62), 180.0, 7.0)
        palms, Cm = pose_pov(23.6, W, drop=26.0)
        focus(3.6, 4.0)
        return fxd(23.6, glow=2.0, flash=0.25, shock=0.35, spark_n=40, arcs=3, bolts=True, bolt_amt=0.7, burst_g=1.0), ('R', 'L'), 23.6, 0
    if shot == 'S5':
        env_corridor(fluo=0.0, red=1.0); set_led(1.0, 0.0)
        W = W_for(23.6, (10.02, -9.42, 1.55), 188.0, -12.0)
        palms, Cm = pose_pov(23.6, W, arms=('R',))
        focus((PANEL - Cm.translation).length, 4.0)
        return fxd(23.6, glow=1.3, spark_n=24, arcs=3, arc_to=tuple(PANEL + Vector((0, 0.04, 0))), arc_to_n=2), ('R',), 23.6, 0
    if shot == 'S6':
        need('zA', 'zB', 'zC'); env_bedroom(); hide_city(True); set_door(0)
        for n, (x, y, d, ph) in zip(('zA', 'zB', 'zC'), ((-6.0, 17.5, (0.3, -1), 0.2), (3.5, 19.0, (-0.6, -0.8), 1.0), (9.5, 15.5, (-1, -0.2), 0.6))):
            place(CH[n][0], x, y, d, P.shamble(ph)[0], z=ZS)
        W = W_for(28.2, (0.0, 1.62, 1.6), 2.0, -24.0)
        palms, Cm = pose_pov(28.2, W, arms=())
        bpy.data.objects['glass'].hide_render = True
        focus(18.0, 8.0)
        LT['window'].data.energy = 12.0; LT['city'].data.energy = 4.0; LT['moon'].data.energy = 3.5
        for L_ in LAMPS: L_.data.energy *= 7.0
        LT['fire'].data.energy = 900.0
        for s_ in SMOKE: s_.scale = (1.6, 1.6, 1.6)
        sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.03, 0.04, 0.07, 1)
        m2 = light('moon2', 'SUN', (0.55, 0.66, 0.95), 1.2, 2.0); aim(m2, (0.25, 0.7, -0.65))
        return fxd(28.2, glow=0.0, spark_n=0, arcs=0), (), 28.2, 0
    if shot == 'S7':
        need('boy'); env_corridor(fluo=0.0, red=0.0); set_led(0, 0)
        LT['stair'].data.energy = 9.0; LT['stair'].location = (14.0, -8.7, 3.0); LT['stair_dn'].data.energy = 3.0
        W = W_for(28.2, (13.02, -9.10, 1.63), 90.0, -2.0)
        palms, Cm = pose_pov(28.2, W, drop=20.0)
        rig, objs = CH['boy']
        # mask the boy's own arms (the pov2 arms are his arms, also seen in the glass)
        armgrp = [n for n in ('upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist')]
        for o in objs:
            if o.type != 'MESH': continue
            names = [g.name for g in o.vertex_groups if any(g.name.startswith(a) for a in armgrp) or g.name.startswith(('finger', 'metacarpal'))]
            if names:
                vg = o.vertex_groups.new(name='z_arms')
                idx = {o.vertex_groups[n].index for n in names}
                for v in o.data.vertices:
                    if any(gr.group in idx and gr.weight > 0.3 for gr in v.groups): vg.add([v.index], 1.0, 'REPLACE')
                mk = o.modifiers.new('zmask', 'MASK'); mk.vertex_group = 'z_arms'; mk.invert_vertex_group = True
                bpy.context.view_layer.objects.active = o
                while o.modifiers.find('zmask') > 0:
                    try: bpy.ops.object.modifier_move_up(modifier='zmask')
                    except Exception: break
            glossy_only(o)
        place(rig, 0, 0, (-1, 0), P.idle(0.2) + [('head', X, 4)])
        eyes = bpy.data.objects['boy_Eyes']; bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get(); ev = eyes.evaluated_get(dg); me = ev.to_mesh()
        V = np.array([eyes.matrix_world @ v.co for v in me.vertices]); ev.to_mesh_clear()
        xs = V[:, 1]; Lc = Vector(V[xs < np.median(xs)].mean(0)); Rc = Vector(V[xs >= np.median(xs)].mean(0)); mid = (Lc + Rc) / 2
        off = Cm.translation - mid
        rig.location = rig.location + off; bpy.context.view_layer.update()
        Lc += off; Rc += off
        # eyes burn: emissive cyan on the eye mesh + a tiny light that grazes the cheeks (glossy-only light: reflected face glow)
        for s in eyes.material_slots:
            nt = s.material.node_tree
            for n in nt.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    n.inputs['Emission Color'].default_value = (0.35, 0.9, 1.0, 1); n.inputs['Emission Strength'].default_value = 60.0
        for k, c in enumerate((Lc, Rc)):
            L_ = light('eyeL%d' % k, 'POINT', (0.35, 0.85, 1.0), 0.12, 0.004, loc=tuple(c + Vector((-0.03, 0, 0)))); L_.data.use_shadow = False
            L_.light_linking.receiver_collection = bpy.data.collections['boy']
        eye_wisps(Lc, Rc, (-1, 0, 0), (0, 1, 0))
        for k, c in enumerate((Lc, Rc)):   # soft light bloom pouring out of each eye (reflection only)
            gc = card('eyeglow%d' % k, MAT['orb']); glossy_only(gc); billboard(gc, c + Vector((-0.012, 0, 0)), 0.05, Cm)
        LT['stair'].data.energy = 5.0
        focus(0.85, 2.8)    # focus on the virtual image (2 x distance to the glass)
        return fxd(28.2, glow=0.45, vein=1.0, spark_n=10, arcs=1), ('R', 'L'), 28.2, 0
    if shot == 'ZWALK':
        if 'zA' not in CH: need('zA')
        env_corridor(fluo=[1.0 if i != 2 else 0.5 for i in range(len(FLUO))], red=0.0)
        tl = (f - 1000) / 24.0
        e_, bob = P.shamble(tl, 1.0, 0.55)
        place(CH['zA'][0], 2.35, -4.2 + 0.62 * tl, (0, 1), e_, z=0.012 * bob)
        W = W_for(10.4, (2.1, 1.2, 1.62), 180.0, -3.0)
        palms, Cm = pose_pov(10.4, W, arms=())
        focus((head_pos(CH['zA'][0]) - Cm.translation).length, 5.0)
        return fxd(10.4, glow=0.0, spark_n=0, arcs=0), (), 10.4, 0
    if shot in ('ZW3', 'GRUN', 'GTALK3', 'GSTILL'):
        return setup3(shot, f)
    if shot.startswith('F'):
        return fsetup(shot, f)
    raise ValueError(shot)

# ------------------------------------------------------------------ round 3: mocap motion + film lighting
# Fixture order in FLUO: main corridor cf0..cf6 at y = 2.2, -0.2, -2.6, -5.0, -7.4, -9.8, -12.2 ; side corridor sf0..sf3 at x = 4.6, 7.0, 9.4, 11.6
FLICK = {}
def fl_levels(plan, f0, f, nfr=120):
    out = []
    for i, (kind, lvl, seed) in enumerate(plan):
        key = (i, kind, seed)
        if key not in FLICK: FLICK[key] = ZF.flicker_track(kind, nfr, seed)
        out.append(lvl * float(FLICK[key][max(0, min(nfr - 1, f - f0))]))
    return out
FLUO_COL = (0.80, 0.93, 1.0)        # cold tube colour (teal-leaning)
def film_corridor(levels, red):
    set_fluo(levels); set_red(red); set_bedroom_lights(False); set_street(False); hide_bedroom_props(True)
    for (e, L_, E) in FLUO: L_.data.color = FLUO_COL
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.004, 0.006, 0.009, 1)
def mouth(tl, t0, t1, seed=4):
    if tl < t0 or tl > t1: return 0.0
    n = M.Noise(seed); env = min(1.0, (tl - t0) / 0.08, (t1 - tl) / 0.1)
    v = 0.5 + 0.5 * math.sin(2 * math.pi * 4.6 * tl + 2.0 * n(tl, 1.3))
    return max(0.0, env * (0.35 + 0.65 * v) * (0.7 + 0.3 * n(tl + 3, 2.0)))
ZFING = {'zA': P.fingers('L', 30) + P.fingers('R', 26), 'zB': P.fingers('L', 22) + P.fingers('R', 34), 'zC': P.fingers('L', 38) + P.fingers('R', 18)}
GFING = P.fingers('L', 14) + P.fingers('R', 16)
PLAST = {}
def eye_center(n):
    e = bpy.data.objects[n + '_Eyes']; dg = bpy.context.evaluated_depsgraph_get(); ev = e.evaluated_get(dg); me = ev.to_mesh()
    c = sum((e.matrix_world @ v.co for v in me.vertices), Vector()) / max(1, len(me.vertices)); ev.to_mesh_clear(); return c
def level_head(rig, keep=0.2):
    """talk mocap leans/tilts the head sideways; take out most of that roll (spine01 / neck / head share it)"""
    for b, share in (('spine01', 0.35), ('neck01', 0.5), ('head', 1.0)):
        bpy.context.view_layer.update()
        hb = rig.pose.bones['head']; up = (rig.matrix_world.to_3x3() @ (hb.matrix.to_3x3() @ Vector((0, 1, 0)))).normalized()
        side = (rig.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
        roll = math.degrees(math.asin(max(-1, min(1, up.dot(side)))))
        if b == 'spine01': print('HEADROLL before', round(roll, 1), flush=True)
        P.rot(rig, b, Y, ROLL_SIGN * roll * (1 - keep) * share)
    bpy.context.view_layer.update()
    hb = rig.pose.bones['head']; up = (rig.matrix_world.to_3x3() @ (hb.matrix.to_3x3() @ Vector((0, 1, 0)))).normalized()
    print('HEADROLL after', round(math.degrees(math.asin(up.dot((rig.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()))), 1), flush=True)
ROLL_SIGN = float(os.environ.get('ROLL_SIGN', '1'))
def setup3(shot, f):
    if shot == 'ZW3':
        tl = (f - 2000) / 24.0
        need('zA', 'zB', 'zC')
        plan = [('dead', 0, 1), ('hum', 0.3, 2), ('dying', 0.8, 4), ('dropout', 1.0, 3), ('stutter', 0.9, 5), ('hum', 0.45, 6), ('dead', 0, 7),
                ('dead', 0, 8), ('dead', 0, 9), ('dead', 0, 10), ('dead', 0, 11)]
        film_corridor(fl_levels(plan, 2000, f), 0.55)
        for n, clip, x, y, toff in (('zA', 'zA_walk', 2.78, -4.7, 0.0), ('zB', 'zB_walk', 1.92, -5.2, 0.35), ('zC', 'zC_walk', 2.35, -8.6, 0.2)):
            c = ZM.load(clip); rig = CH[n][0]
            ZM.place(rig, c, (x, y), (0, 1)); ZM.pose(rig, c, tl + toff, extra=ZFING[n])
        bpy.context.view_layer.update()
        W = W_for(10.4, (2.3, 0.6, 1.63), 180.0, -3.0); pose_pov(10.4, W, arms=())
        CAM.matrix_world = ZF.handheld(tl + 3.0, (2.32, 0.55, 1.63), 180.0, -2.5, amp=1.0)
        CAM_D.lens = 30.0
        focus((head_pos(CH['zA'][0]) - CAM.matrix_world.translation).length, 2.4)
        return fxd(10.4, glow=0.0, spark_n=0, arcs=0), (), 10.4, 0
    if shot == 'GRUN':
        tl = (f - 2100) / 24.0
        need('girl')
        plan = [('dead', 0, 1)] * 7 + [('hum', 0.45, 21), ('dropout', 1.0, 22), ('stutter', 1.0, 23), ('dead', 0, 24)]
        film_corridor(fl_levels(plan, 2100, f), 0.6)
        LT['sec_mon'].data.energy = 10.0; LT['sec_lamp'].data.energy = 3.0
        c = ZM.load('girl_run'); rig = CH['girl'][0]
        ZM.place(rig, c, (8.75, -9.12), (-1, 0)); ZM.pose(rig, c, tl, extra=GFING)
        sk('girl', 'X_mouth-open', 0.25); sk('girl', 'X_mouth-parling', 0.35)
        sk('girl', 'X_eyebrows-left-inner-up', 0.4); sk('girl', 'X_eyebrows-right-inner-up', 0.4)
        bpy.context.view_layer.update()
        if 'p' not in PLAST: PLAST['p'] = ZF.plaster(rig, bpy.data.objects['girl_Body'])
        W = W_for(10.4, (4.3, -9.05, 1.62), -90.0, -2.0); pose_pov(10.4, W, arms=())
        CAM.matrix_world = ZF.handheld(tl + 7.0, (4.25, -9.02, 1.62), -90.0, -3.0, amp=1.1)
        CAM_D.lens = 32.0
        focus((head_pos(rig) - CAM.matrix_world.translation).length, 2.4)
        return fxd(10.4, glow=0.0, spark_n=0, arcs=0), (), 10.4, 0
    if shot in ('GTALK3', 'GSTILL'):
        tl = (f - 2200) / 24.0 if shot == 'GTALK3' else 0.95
        need('girl')
        plan = [('dead', 0, 1)] * 7 + [('hum', 0.5, 31), ('dropout', 1.0, 32), ('stutter', 0.8, 33), ('dead', 0, 34)]
        lv = fl_levels(plan, 2200, f)
        if shot == 'GSTILL': lv = [x if i != 8 else 1.0 for i, x in enumerate(lv)]
        film_corridor(lv, 0.6)
        LT['sec_mon'].data.energy = 9.0; LT['sec_lamp'].data.energy = 4.0; LT['sec_lamp'].location = (8.3, -11.2, 1.75)
        MAT['monitor'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 0.35
        if 'gkey' not in LT:
            LT['gkey'] = light('gkey', 'AREA', FLUO_COL, 9.0, loc=(7.3, -9.7, 2.1)); LT['gkey'].data.size = 0.5
            LT['gred'] = light('gred', 'AREA', (1.0, 0.08, 0.04), 2.2, loc=(6.55, -9.75, 1.85)); LT['gred'].data.size = 0.3
        k = lv[8]; LT['gkey'].data.energy = 9.0 * (0.25 + 0.75 * k)
        c = ZM.load('girl_talk'); rig = CH['girl'][0]
        ZM.place(rig, c, (7.55, -10.42), (0, 1), align='face', yaw_off=float(os.environ.get('GYAW', '0'))); ZM.pose(rig, c, tl, extra=GFING + [('neck01', X, -4), ('head', X, -10)])
        level_head(rig)
        bpy.context.view_layer.update()
        hp = head_pos(rig); eye = eye_center('girl'); aim(LT['gkey'], eye + Vector((0, 0, 0.05)) - LT['gkey'].location); aim(LT['gred'], eye - LT['gred'].location)
        talk = mouth(tl, 0.15, 1.85)
        sk('girl', 'X_mouth-open', 0.05 + 0.28 * talk); sk('girl', 'X_mouth-parling', 0.22 + 0.35 * talk)
        sk('girl', 'X_eyebrows-left-inner-up', 0.6); sk('girl', 'X_eyebrows-right-inner-up', 0.6)
        bl = max(0.0, 1.0 - abs(tl - 1.25) / 0.07); sk('girl', 'X_eye-left-closure', bl); sk('girl', 'X_eye-right-closure', bl)
        if 'p' not in PLAST: PLAST['p'] = ZF.plaster(rig, bpy.data.objects['girl_Body'])
        W = W_for(20.2, (7.5, -9.6, 1.56), 180.0, -1.0); pose_pov(20.2, W, arms=())
        CAM.matrix_world = ZF.handheld(tl + 12.0, (7.5 + 0.75 * (eye.x - 7.5), -9.48, eye.z + 0.01), 180.0, -2.5, amp=0.55)
        CAM_D.lens = 50.0
        focus((eye - CAM.matrix_world.translation).length, 2.2)
        return fxd(20.2, glow=0.0, spark_n=0, arcs=0), (), 20.2, 0
    raise ValueError(shot)

exec(open(os.path.join(HERE, 'zfull.py')).read())
# ------------------------------------------------------------------ render loop
for o in SHARDS: o[0].hide_render = True
link_glow([o for c in bpy.data.collections for o in c.objects if c.name in ('girl', 'zA', 'zB', 'zC')])
built = False
for f in FR:
    t1 = time.time()
    e, arms, tref, seed = setup(SHOT, f)
    if not built:
        link_glow([o for n in CH if n != 'boy' for o in CH[n][1]]); built = True   # palm glow must not light the boy's face (reflection stays a silhouette)
    palms = {s: (ARM_R if s == 'R' else ARM_L).matrix_world @ (ARM_R if s == 'R' else ARM_L).pose.bones['hand'].matrix @ Vector((0.0, 0.05, -0.03)) for s in 'RL'}
    meta = apply_fx(tref, e, palms, CAM.matrix_world.copy(), arms, f, seed)
    meta.update(shot=SHOT, f=f, flash=float(e['flash']), still=STILL_NAMES.get(f, ''), grade='film' if (SHOT in ('ZW3', 'GRUN', 'GTALK3', 'GSTILL') or FULL) else '')
    meta['setup_s'] = round(time.time() - t1, 1)
    sc.render.filepath = os.path.join(OUT, '%04d.png' % f)
    bpy.ops.render.render(write_still=True)
    meta['render_s'] = round(time.time() - t1, 1)
    json.dump(meta, open(os.path.join(OUT, '%04d.json' % f), 'w'))
    print('FRAME', f, SHOT, 'took %.1fs' % (time.time() - t1), 'total %.1fs' % (time.time() - T0), flush=True)
print('DONE')
