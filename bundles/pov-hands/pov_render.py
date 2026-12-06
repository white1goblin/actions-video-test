# v2 per-frame driver. run: blender -b -noaudio -P pov_render.py   (env: FRAMES, SAMP, RX, RY, OUTDIR, MBLUR, EXPO)
# FRAMES accepts "10,11,12" or ranges "34-106,384-432".
import bpy, os, sys, math, json, time
import numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pov_motion as M
from pov_scene import *          # builds the scene (sc, CAM, ARM_*, MAT, LT, ...)

def parse_frames(s):
    out = []
    for part in s.split(','):
        part = part.strip()
        if not part: continue
        if '-' in part:
            a, b = part.split('-'); out += list(range(int(a), int(b) + 1))
        else: out.append(int(part))
    return out
FRAMES = parse_frames(os.environ.get('FRAMES', '150'))
OUT = os.environ.get('OUTDIR', os.path.join(os.getcwd(), 'frames'))
os.makedirs(OUT, exist_ok=True)

def mat4(a): return Matrix([list(r) for r in a])
def fingertip(arm, n): return arm.matrix_world @ arm.pose.bones[n].tail

MOVERS = [CAM, ARM_R, ARM_L, cup, phone] + [o for s in 'RL' for o in SLV[s]] + [b[0] for b in BOOKS] + [h for b in BOOKS for h in b[1]] \
    + [p for b in BOOKS for p in b[2]] + [s[0] for s in SHARDS]

def pose(t):
    """sets every transform that moves at time t; returns palm positions and the camera matrix"""
    Cm = mat4(M.camera_matrix(t)); CAM.matrix_world = Cm
    Bm = M.body_matrix(t)
    palms = {}
    for s, arm in (('R', ARM_R), ('L', ARM_L)):
        p = M.arm_params(s, t)
        A, El, Sh, Wr = M.arm_object_matrix(s, t, p)
        arm.matrix_world = mat4(Bm @ A)
        q = M.bone_rotations(p)
        for pb in arm.pose.bones: pb.rotation_quaternion = q.get(pb.name, (1, 0, 0, 0))
        Ew = Bm @ np.r_[El, 1]; Sw = Bm @ np.r_[Sh, 1]; Ww = Bm @ np.r_[Wr, 1]
        dvec = (Ww[:3] - Ew[:3]); dvec /= np.linalg.norm(dvec)
        up, cuff = SLV[s]
        place_cyl(up, Sw[:3], Ew[:3] + dvec * 0.01, 0.050)
        place_cyl(cuff, Ew[:3] - dvec * 0.03, Ew[:3] + dvec * 0.075, 0.045)
    bpy.context.view_layer.update()
    for s, arm in (('R', ARM_R), ('L', ARM_L)):
        Mh = arm.matrix_world @ arm.pose.bones['hand'].matrix
        palms[s] = Mh @ Vector((0.0, 0.05, -0.03))
    e = M.fx(t)
    # phone buzz
    ph = PHONE_C.copy()
    if e['phone_buzz'] > 0 and (t % 1.0) < 0.55:
        ph = ph + Vector((0.0015 * math.sin(t * 190), 0.0015 * math.cos(t * 170), 0))
    phone.matrix_world = Matrix.Translation(ph) @ PHONE_ROT.to_4x4()
    cs, _ = M.cup_state(t)
    cup.location = (cs['x'], cs['y'], cs['z']); cup.rotation_euler = (math.radians(cs['rx']), math.radians(cs['ry']), math.radians(cs['rz']))
    for i, (piv, halves, pages) in enumerate(BOOKS):
        pos, rot, flap = M.book_state(i, t)
        piv.location = Vector(pos); piv.rotation_euler = tuple(math.radians(r) for r in rot)
        a = math.radians(min(flap, 85))
        halves[0].rotation_euler = (0, a * 0.5, 0); halves[1].rotation_euler = (0, -a * 0.5, 0)
        for k, pg in enumerate(pages):
            ang = -a * 0.5 + a * ((k + 1) / 4) + math.radians(8 * math.sin(t * (17 + 5 * k) + i))
            pg.rotation_euler = (0, -ang, 0); pg.location = (0, 0, 0.016)
            pg.hide_render = flap < 12
    for k, (o, p0, v0, w0) in enumerate(SHARDS):
        st = shard_state(k, t)
        if st is None: o.hide_render = True; o.location = p0; continue
        o.hide_render = False; o.location = tuple(st[0]); o.rotation_euler = tuple(st[1])
    return palms, Cm, e

def key_all(fr):
    for o in MOVERS:
        o.keyframe_insert('location', frame=fr)
        o.keyframe_insert('rotation_quaternion' if o.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=fr)
        o.keyframe_insert('scale', frame=fr)
    for arm in (ARM_R, ARM_L):
        for pb in arm.pose.bones: pb.keyframe_insert('rotation_quaternion', frame=fr)

def set_frame(f):
    t = f / M.FPS
    for o in FXOBJ:
        cu = o.data; bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
    FXOBJ.clear()
    # ---- real motion blur: key the poses at the shutter edges, then the centre
    for o in MOVERS + [ARM_R, ARM_L]: o.animation_data_clear()
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    mb_on = CFG['MBLUR'] == '1' or (CFG['MBLUR'] == 'auto' and 22.8 <= t <= 26.5)
    sc.render.use_motion_blur = mb_on
    if mb_on:
        for d in (-0.5, 0.5, 0.0):
            pose((f + d) / M.FPS); key_all(f + d)
        sc.frame_set(f)
    palms, Cm, e = pose(t)
    if mb_on: sc.frame_set(f)
    camR = Cm.to_3x3(); cpos = Cm.translation; fwd = camR @ Vector((0, 0, -1))
    # ---- DOF (same logic as v1)
    dh = min((palms['R'] - cpos).length, (palms['L'] - cpos).length)
    cs0, _ = M.cup_state(t); dc = (Vector((cs0['x'], cs0['y'], cs0['z'] + 0.05)) - cpos).length
    wf = M.ss(3.2, 4.4, t); wc = M.ss(9.8, 10.8, t) * (1 - M.ss(14.6, 15.8, t))
    CAM_D.dof.focus_distance = (1 - wf) * e['focus'] + wf * ((1 - wc) * dh + wc * (0.5 * dh + 0.5 * dc))
    CAM_D.dof.aperture_fstop = e['fstop']
    mid = (palms['R'] + palms['L']) / 2
    burst_pos = mid + camR @ Vector((0, 0, -0.15))
    # ---- lights
    g = min(e['glow'], 2.0); flash = min(e['flash'], 1.0)
    for s in 'RL':
        LT['glow' + s].location = palms[s]; LT['glow' + s + 's'].location = palms[s] + camR @ Vector((0, 0, 0.02))
        LT['glow' + s].data.energy = 9.0 * g + 12.0 * flash
        LT['glow' + s + 's'].data.energy = 0.6 * min(g, 1.0) + 0.6 * flash
    LT['burst'].location = burst_pos; LT['burst'].data.energy = min(30.0 * flash + 6.0 * g * (t > M.TB), 26.0)
    LT['lamp'].data.energy = 14.0 * e['lamp']
    LT['phone'].data.energy = 0.25 + 1.1 * e['phone']
    lf = e['outside_lightning']
    LT['moon'].data.energy = 1.6 + 5.0 * lf; LT['window'].data.energy = 45.0 + 160.0 * lf
    # warm skin key follows the camera (left-above), bounce from the blanket below
    LT['skinfill'].location = cpos + camR @ Vector((-0.35, 0.25, 0.05)); aim(LT['skinfill'], tuple(mid - LT['skinfill'].location))
    LT['skinbounce'].location = cpos + camR @ Vector((0.1, -0.55, -0.35)); aim(LT['skinbounce'], tuple(mid - LT['skinbounce'].location))
    LT['skinfill'].data.energy = 2.4; LT['skinbounce'].data.energy = 1.1
    # ---- material values
    set_all_value('T', t)
    set_all_value('VEIN', e['vein']); set_all_value('GROW', e['grow']); set_all_value('GLOWSKIN', min(e['glow'], 1.0))
    set_all_value('RIM', 0.06 + 0.22 * min(g, 1.5))
    set_all_value('CRACK', e['crack']); set_all_value('LFLASH', lf)
    set_all_value('HOLE', M.ss(M.TB + 0.06, M.TB + 0.32, t))
    MAT['shard'].node_tree.nodes['E'].outputs[0].default_value = 0.6 * math.exp(-max(t - M.TB, 0) * 3.0)
    MAT['bulb'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 0.05 + 6.0 * e['lamp']
    MAT['screen'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 0.5 + 1.5 * e['phone']
    MAT['digits'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 1.2 + 2.2 * e['phone']
    # ---- orbs at palms
    orb_size = 0.014 + 0.016 * g + 0.035 * flash
    MAT['orb'].node_tree.nodes['A'].outputs[0].default_value = min(0.08 + 0.16 * e['glow'], 0.5) if e['glow'] > 0.12 else 0.0
    MAT['orb'].node_tree.nodes['S'].outputs[0].default_value = 1.0 + 1.2 * min(e['glow'], 3)
    for s in 'RL': billboard(ORB[s], palms[s] + camR @ Vector((0, 0, 0.02)), orb_size, Cm)
    # ---- shockwave rings (subtle)
    for k, rg in enumerate(RING):
        u = e['shock'] - 0.07 * k
        if u < 0 or u > 1.0: rg.hide_render = True; continue
        rg.hide_render = False
        R = 0.05 + 2.4 * (1 - math.exp(-u * 4.5))
        billboard(rg, burst_pos + camR @ Vector((0, 0, -0.1 - 0.5 * u)), R, Cm)
        MAT['ring'].node_tree.nodes['A'].outputs[0].default_value = 0.25 * max(0.0, 1.0 - u / 0.8)
        MAT['ring'].node_tree.nodes['S'].outputs[0].default_value = 1.0 * max(0.0, 1.0 - u / 0.8) + 0.2
    # ---- sparks: few, short, clean
    rng = np.random.RandomState(1234); lines = []
    for i in range(e['spark_n']):
        s = 'R' if i % 2 == 0 else 'L'; c = np.array(palms[s])
        ph0 = rng.uniform(0, 1); spd = rng.uniform(0.3, 1.0); rad0 = rng.uniform(0.04, 0.14)
        life = (t * spd * 0.6 + ph0) % 1.0
        ang = rng.uniform(0, 2 * np.pi) + t * rng.uniform(-2, 2)
        h = rng.uniform(-0.05, 0.05) + life * 0.12; r_ = rad0 * (0.6 + 0.6 * life)
        if t >= M.TB:
            u = t - M.TB; r_ = r_ + u * rng.uniform(0.4, 1.4); h = h - 0.25 * u * u
        pnt = c + np.array([np.cos(ang) * r_, np.sin(ang) * r_ * 0.6, h])
        tang = np.array([-np.sin(ang), np.cos(ang) * 0.6, 0.6]) * 0.01 * (1 + 1.5 * (t >= M.TB))
        if (1 - life) < 0.05: continue
        lines.append((np.array([pnt, pnt - tang]), np.array([1.0, 0.3]) * (1 - life)))
    if lines: curve_obj('sparks', lines, MAT['spark'], 0.0006)
    # ---- arcs between fingertips (thicker, with halo)
    rb = np.random.RandomState(int(f // 2) * 7 + 1)
    if e['arcs'] > 0 and e['arc_on'] and t < M.TB:
        arcs = []
        for k in range(min(e['arcs'], 4)):
            s = 'R' if rb.rand() < 0.5 else 'L'; arm = ARM_R if s == 'R' else ARM_L
            fa, fb = [str(x) for x in rb.choice(['index_3', 'middle_3', 'ring_3', 'pinky_3', 'thumb_2'], 2, replace=False)]
            a = np.array(fingertip(arm, fa)); b = np.array(fingertip(arm, fb))
            if rb.rand() < 0.35 and t > 17:
                b = np.array(fingertip(ARM_L if s == 'R' else ARM_R, str(rb.choice(['index_3', 'middle_3']))))
            arcs += bolt(a, b, rb, 0.26, 5, 1 if rb.rand() < 0.4 else 0, 1.0)
        curve_obj('arcs', arcs, MAT['bolt'], 0.0010)
        curve_obj('arcs_h', arcs, MAT['bolt_halo'], 0.0042)
    # ---- the blast: a few thick, branching bolts thrown forward toward the window
    if e['bolts']:
        amt = e['bolt_amt']; bl_ = []
        nb = int(2 + 3 * amt)
        for k in range(nb):
            th = rb.uniform(-1.0, 1.0); el = rb.uniform(-0.35, 0.55)
            dloc = Vector((math.sin(th) * 0.9, el, -1.0)).normalized()     # camera space, mostly forward
            dvec = np.array(camR @ dloc)
            src = np.array(palms['R'] if k % 2 == 0 else palms['L'])
            bl_ += bolt(src, src + dvec * rb.uniform(1.2, 2.6), rb, 0.15, 6, 2, (0.5 + 0.5 * amt))
        if t < M.TB + 0.5:
            for k in range(2):
                bl_ += bolt(np.array(palms['R']), np.array(palms['L']), rb, 0.28, 5, 1, 0.8)
        curve_obj('bolts', bl_, MAT['bolt'], 0.0040)
        curve_obj('bolts_h', bl_, MAT['bolt_halo'], 0.016)
        MAT['bolt_halo'].node_tree.nodes['A'].outputs[0].default_value = 0.55
    # ---- lens
    LD.inputs[2].default_value = 0.003 + 0.012 * flash + 0.01 * min(e['shake'], 1)
    LD.inputs[1].default_value = -0.02 - 0.03 * flash
    # ---- burst screen position for the post motion blur
    from bpy_extras.object_utils import world_to_camera_view
    p2 = world_to_camera_view(sc, CAM, burst_pos)
    return dict(bx=float(p2.x), by=float(1 - p2.y), mblur=e['mblur'], t=t)

t0 = time.time()
for f in FRAMES:
    t1 = time.time()
    meta = set_frame(f)
    t2 = time.time(); meta['setup_s'] = round(t2 - t1, 1)
    sc.render.filepath = os.path.join(OUT, '%04d.png' % f)
    bpy.ops.render.render(write_still=True)
    meta['render_s'] = round(time.time() - t1, 1)
    json.dump(meta, open(os.path.join(OUT, '%04d.json' % f), 'w'))
    print('FRAME', f, 'took %.1fs' % (time.time() - t1), 'total %.1fs' % (time.time() - t0), flush=True)
print('DONE')
