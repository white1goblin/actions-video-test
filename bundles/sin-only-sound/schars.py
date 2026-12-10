# schars.py — characters for "Only Sound": MPFB blends (stored as parts), girl POV body / reflection head, five zombie looks.
import bpy, os, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from sbase import *
from sbase import _in
import zpose as P
from zpose import X, Y, Z
import zmocap as ZM

CH = {}      # tag -> dict(rig=, objs=, base=)
def _blend(name):
    path = '/tmp/sos_%s.blend' % name
    if not os.path.exists(path):
        parts = sorted(p for p in os.listdir(os.path.join(HERE, 'chars')) if p.startswith(name + '.blend.part'))
        with open(path, 'wb') as fo:
            for p in parts: fo.write(open(os.path.join(HERE, 'chars', p), 'rb').read())
    return path
def load_char(base, tag=None):
    """append collection <base> from its blend; every object renamed '<tag>_<suffix>'. returns dict"""
    tag = tag or base
    if tag in CH: return CH[tag]
    before = set(bpy.data.collections.keys())
    with bpy.data.libraries.load(_blend(base)) as (src, dst): dst.collections = [base]
    new = [c for c in bpy.data.collections if c.name not in before and c.name.startswith(base)]
    col = new[0]; col.name = 'C_' + tag; sc.collection.children.link(col)
    objs = list(col.objects)
    for o in objs:
        suf = o.name.split('_', 1)[1] if '_' in o.name else o.name
        suf = suf.split('.')[0]
        o.name = tag + '_' + suf
    rig = [o for o in objs if o.type == 'ARMATURE'][0]; P.reset(rig)
    for o in objs:
        if o.type == 'MESH':
            for m in o.modifiers:
                if m.type == 'SUBSURF': m.render_levels = 1; m.levels = 0
    d = dict(rig=rig, objs=objs, base=base, tag=tag, col=col)
    CH[tag] = d
    print('SCENE CHAR', base, tag, [o.name for o in objs], flush=True)
    return d
def obj(tag, suf):
    return bpy.data.objects.get(tag + '_' + suf)
def cloth(tag):
    return [o for o in CH[tag]['objs'] if '_Cloth_' in o.name or o.name.startswith(tag + '_Cloth')]
def body(tag): return obj(tag, 'Body')
def head_pos(tag):
    r = CH[tag]['rig']; return r.matrix_world @ r.pose.bones['head'].head
def eye_center(tag):
    e = obj(tag, 'Eyes'); dg = bpy.context.evaluated_depsgraph_get(); ev = e.evaluated_get(dg); me = ev.to_mesh()
    c = sum((e.matrix_world @ v.co for v in me.vertices), Vector()) / max(1, len(me.vertices)); ev.to_mesh_clear(); return c
def rest_V(o):
    return np.array([v.co[:] for v in o.data.vertices])
def set_vcol(o, name, vals):
    a = o.data.color_attributes.get(name) or o.data.color_attributes.new(name, 'FLOAT_COLOR', 'POINT')
    arr = np.zeros((len(o.data.vertices), 4), np.float32); arr[:, 0] = vals; arr[:, 1] = vals; arr[:, 2] = vals; arr[:, 3] = 1
    a.data.foreach_set('color', arr.reshape(-1))
def vnoise(V, seed, s):
    r = np.random.RandomState(seed); acc = np.zeros(len(V))
    for k in range(6):
        d = r.normal(size=3); d /= np.linalg.norm(d); acc += np.sin(V @ d * s * (1 + k * 0.7) + r.uniform(0, 6.28)) / (1 + k * 0.5)
    return acc / 2.5
def restco(nt, o):
    """undeformed (rest pose) coordinates in metres: Generated coords mapped back to the mesh bbox (no texture swimming when characters move)"""
    V = rest_V(o); mn = V.min(0); mx = V.max(0)
    mp = node(nt, 'ShaderNodeMapping'); mp.vector_type = 'POINT'
    mp.inputs['Scale'].default_value = tuple((mx - mn).tolist()); mp.inputs['Location'].default_value = tuple(mn.tolist())
    link(nt, texco(nt, 'Generated'), mp.inputs['Vector']); return mp.outputs['Vector']
def attr(nt, name):
    return node(nt, 'ShaderNodeAttribute', attribute_name=name).outputs['Fac']
def first_bsdf(nt):
    return next((x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'), None)
def find_img(nt, key):
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE' and n.image and key in n.image.name.lower(): return n.image
        if n.type == 'GROUP':
            r = find_img(n.node_tree, key)
            if r: return r
    return None
def mask_groups(o, prefixes, name='zmask', thr=0.3):
    """hide every vertex weighted to a group starting with one of prefixes (MASK modifier, inverted)"""
    names = [g.name for g in o.vertex_groups if g.name.startswith(tuple(prefixes))]
    if not names: return
    vg = o.vertex_groups.get(name) or o.vertex_groups.new(name=name)
    idx = {o.vertex_groups[n].index for n in names}
    ids = [v.index for v in o.data.vertices if any(gr.group in idx and gr.weight > thr for gr in v.groups)]
    vg.add(ids, 1.0, 'REPLACE')
    mk = o.modifiers.new(name, 'MASK'); mk.vertex_group = name; mk.invert_vertex_group = True
    bpy.context.view_layer.objects.active = o
    while o.modifiers.find(name) > 1:   # right after the armature modifier
        try: bpy.ops.object.modifier_move_up(modifier=name)
        except Exception: break

# ------------------------------------------------------------------ placement / posing
def place(tag, x, y, face_dir, entries=(), z=0.0, plant=True):
    rig = CH[tag]['rig']; P.reset(rig); P.apply(rig, list(entries))
    a = math.atan2(face_dir[0], -face_dir[1])
    rig.location = (0, 0, 0); rig.rotation_euler = (0, 0, a); bpy.context.view_layer.update()
    dz = P.foot_drop(rig) if plant else 0.0
    rig.location = (x, y, z - dz + 0.015); bpy.context.view_layer.update()
def place_seat(tag, x, y, face_dir, entries, seat_z):
    """seated: pelvis centre lands on (x, y, seat_z + 0.09)"""
    rig = CH[tag]['rig']; P.reset(rig); P.apply(rig, list(entries))
    a = math.atan2(face_dir[0], -face_dir[1])
    rig.location = (0, 0, 0); rig.rotation_euler = (0, 0, a); bpy.context.view_layer.update()
    pc = (rig.matrix_world @ rig.pose.bones['pelvis.L'].head + rig.matrix_world @ rig.pose.bones['pelvis.R'].head) / 2
    rig.location = (x - pc.x, y - pc.y, seat_z + 0.09 - pc.z); bpy.context.view_layer.update()
    if not CH[tag].get('dbg'):
        CH[tag]['dbg'] = 1; b = body(tag); dg = bpy.context.evaluated_depsgraph_get(); ev = b.evaluated_get(dg); me = ev.to_mesh()
        V = np.array([(b.matrix_world @ v.co)[:] for v in me.vertices]); ev.to_mesh_clear()
        print('SCENE ZSEAT', tag, b.name, 'rig', tuple(round(v, 2) for v in rig.location), 'n', len(V), 'bbox', np.round(V.min(0), 2).tolist() if len(V) else None, np.round(V.max(0), 2).tolist() if len(V) else None,
              'hidden', [o.name for o in CH[tag]['objs'] if o.hide_render], flush=True)
def sit_pose(k_knee=1.0, lean=8, spread=8):
    """seated (on a step / floor), knees bent; MPFB default rig, character faces -Y"""
    e = [('upperleg01.L', X, -84), ('upperleg01.R', X, -84), ('lowerleg01.L', X, 92 * k_knee), ('lowerleg01.R', X, 92 * k_knee),
         ('upperleg01.L', Z, spread), ('upperleg01.R', Z, -spread), ('foot.L', X, -8), ('foot.R', X, -8),
         ('spine03', X, lean * 0.5), ('spine02', X, lean * 0.5)]
    return e
def ztremor(T, seed, k=1.0, jerk=None):
    """slow idle tremor + optional head jerk (t0, yaw_deg, pitch_deg, dur)"""
    n = [M.Noise(seed + i) for i in range(6)]
    e = [('head', Z, k * (5 * M.fbm(n[0], T, 0.3) + 1.2 * n[1](T, 7.0))), ('head', X, k * (4 * M.fbm(n[2], T, 0.25) + 1.0 * n[3](T, 6.0))),
         ('neck01', Y, k * 3 * M.fbm(n[4], T, 0.2)), ('spine03', Y, k * 1.5 * M.fbm(n[5], T, 0.15))]
    for f, sd in (('finger2-1', 0), ('finger3-1', 1), ('finger4-1', 2)):
        for s in 'LR': e.append(('%s.%s' % (f, s), X, k * 6 * n[sd](T + (3 if s == 'L' else 0), 5.0)))
    if jerk:
        for (t0, yw, pt, dur) in jerk:
            w = M.ss(t0, t0 + dur, T)
            e += [('head', Z, yw * w), ('head', X, pt * w), ('neck01', Z, yw * 0.35 * w)]
    return e

# ------------------------------------------------------------------ girl (POV body: lower body / torso only; reflection head)
def girl_materials(tag='girl', blood_sock=False):
    """dark grey knit sweater, black trousers, dark socks (feet revealed), pale skin"""
    d = CH[tag]; b = body(tag)
    # reveal feet: drop the 'Delete.shoes' mask, hide shoes
    for m in list(b.modifiers):
        if m.type == 'MASK' and 'shoes' in m.name.lower(): b.modifiers.remove(m)
    for o in d['objs']:
        if 'shoes' in o.name.lower(): o.hide_render = True
    # socks: second material on the foot faces
    V = rest_V(b); gi = {g.name: g.index for g in b.vertex_groups}
    footg = {gi[n] for n in gi if n.startswith(('foot.', 'toe'))}
    infoot = np.zeros(len(V), bool)
    for v in b.data.vertices:
        if any(g.group in footg and g.weight > 0.2 for g in v.groups) or V[v.index, 2] < 0.11: infoot[v.index] = True
    sock = pbr('sock_' + tag, base_fn=grime(lin('#1f1f22'), lin('#2a2a2e'), 70.0, 0.3, 0.8, kind='UV'), rough=0.95, spec=0.15, sheen=0.3,
               bump_fn=knit_flat_bump(1600, kind='UV'), bump=0.3, bump_dist=0.0008)
    if blood_sock:   # dark blood soaked into the sole / toe of the right sock (shot 20 on)
        nt = sock.node_tree; pb = first_bsdf(nt); src = pb.inputs['Base Color'].links[0].from_socket
        bm = attr(nt, 'sockblood'); n2 = noise(nt, texco(nt, 'UV'), 160.0, 6)
        k = mth(nt, 'MULTIPLY', bm, ramp_scalar(nt, n2, 0.35, 0.6), clamp=True)
        link(nt, mixc(nt, k, src, lin('#2a0504')), pb.inputs['Base Color'])
        rr = node(nt, 'ShaderNodeMapRange'); link(nt, k, rr.inputs[0]); rr.inputs[3].default_value = 0.95; rr.inputs[4].default_value = 0.45
        link(nt, rr.outputs[0], pb.inputs['Roughness'])
        sb = np.clip(1 - np.sqrt(((V[:, 0] + 0.1) / 0.05) ** 2 + ((V[:, 1] + 0.1) / 0.07) ** 2 + ((V[:, 2] - 0.06) / 0.05) ** 2), 0, 1) * (V[:, 0] < 0)
        set_vcol(b, 'sockblood', np.clip(sb * 2.5, 0, 1))
    # socks: the real foot faces are masked out and replaced by smooth closed sock shells (convex hull of each foot in
    # rest pose, subdivided) skinned rigidly to the foot bones. Laplacian smoothing of the toes gave spiky black 'crowns'.
    vg = b.vertex_groups.new(name='sockvg'); vg.add([int(i) for i in np.nonzero(infoot)[0]], 1.0, 'REPLACE')
    mk = b.modifiers.new('sockmask', 'MASK'); mk.vertex_group = 'sockvg'; mk.invert_vertex_group = True
    amod = next((m for m in b.modifiers if m.type == 'ARMATURE'), None)
    import bmesh
    gname = {g.index: g.name for g in b.vertex_groups}
    side = np.zeros(len(V))
    for v in b.data.vertices:
        for g in v.groups:
            n = gname.get(g.group, '')
            if n.endswith('.L'): side[v.index] += g.weight
            elif n.endswith('.R'): side[v.index] -= g.weight
    d.setdefault('socks', [])
    for sd, sel in (('L', infoot & (side > 0)), ('R', infoot & (side < 0))):
        P_ = V[sel]
        if len(P_) < 8: continue
        bm = bmesh.new()
        for q in P_: bm.verts.new(tuple(q))
        res = bmesh.ops.convex_hull(bm, input=list(bm.verts))
        junk = [e for e in res.get('geom_interior', []) + res.get('geom_unused', []) if isinstance(e, bmesh.types.BMVert)]
        if junk: bmesh.ops.delete(bm, geom=junk, context='VERTS')
        me = bpy.data.meshes.new('%s_sock%s' % (tag, sd)); bm.to_mesh(me); bm.free()
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        so = bpy.data.objects.new('%s_sock%s' % (tag, sd), me); (d['col'] if d.get('col') else sc.collection).objects.link(so)
        so.parent = b.parent; so.matrix_parent_inverse = b.matrix_parent_inverse.copy(); so.matrix_basis = b.matrix_basis.copy()
        g = so.vertex_groups.new(name='foot.' + sd); g.add(list(range(len(me.vertices))), 1.0, 'REPLACE')
        if amod is not None:
            am = so.modifiers.new('arm', 'ARMATURE'); am.object = amod.object
        sub = so.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
        me.materials.append(sock)
        if blood_sock:
            Vs = rest_V(so)
            sbs = np.clip(1 - np.sqrt(((Vs[:, 0] + 0.1) / 0.05) ** 2 + ((Vs[:, 1] + 0.1) / 0.07) ** 2 + ((Vs[:, 2] - 0.06) / 0.05) ** 2), 0, 1) * (Vs[:, 0] < 0)
            set_vcol(so, 'sockblood', np.clip(sbs * 2.5, 0, 1))
        d['socks'].append(so)
    b.data.materials.append(sock); si = len(b.data.materials) - 1
    for p in b.data.polygons:
        if all(infoot[i] for i in p.vertices): p.material_index = si
    # body skin: realistic pale
    for sl in b.material_slots:
        m = sl.material
        if m and m.node_tree and 'sock' not in m.name:
            img = find_img(m.node_tree, 'diffuse')
            if img: girl_skin(m, img)
    # clothes: sweater top (rest z > waist) + black trousers
    for o in cloth(tag):
        if 'casualsuit' not in o.name: continue
        Vc = rest_V(o); top = (Vc[:, 2] > 0.93).astype(float)
        set_vcol(o, 'top', top)
        m = o.material_slots[0].material; nt = m.node_tree; nt.nodes.clear()
        pb = node(nt, 'ShaderNodeBsdfPrincipled'); out = node(nt, 'ShaderNodeOutputMaterial'); link(nt, pb.outputs[0], out.inputs[0])
        tpm = attr(nt, 'top'); rco = restco(nt, o)
        sweater = ramp(nt, noise(nt, rco, 6.0, 6), [(0.3, lin('#262629')), (0.8, lin('#202023'))])
        trou = ramp(nt, noise(nt, rco, 4.0, 6), [(0.3, lin('#121214')), (0.8, lin('#1b1b1e'))])
        link(nt, mixc(nt, tpm, trou, sweater), pb.inputs['Base Color'])
        link(nt, mixc(nt, tpm, (0.55, 0.55, 0.55), (0.93, 0.93, 0.93)), pb.inputs['Roughness'])
        pb.inputs['Sheen Weight'].default_value = 0.2; pb.inputs['Specular IOR Level'].default_value = 0.2
        sp_ = node(nt, 'ShaderNodeSeparateXYZ'); link(nt, rco, sp_.inputs[0])
        vs = mth(nt, 'ADD', mth(nt, 'MULTIPLY', sp_.outputs['Z'], 300.0), mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', mth(nt, 'FRACT', mth(nt, 'MULTIPLY', sp_.outputs['X'], 420.0)), 0.5)))
        kb = mth(nt, 'ABSOLUTE', mth(nt, 'SINE', mth(nt, 'MULTIPLY', vs, 6.283))); wb = noise(nt, rco, 400.0, 2)
        bp = node(nt, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.0015
        link(nt, mixc(nt, tpm, (0.5, 0.5, 0.5), (1, 1, 1)), bp.inputs['Strength']) if False else None
        link(nt, node_sep_r(nt, mixc(nt, tpm, wb, kb)), bp.inputs['Height']); link(nt, bp.outputs['Normal'], pb.inputs['Normal'])
def ramp_scalar(nt, x, lo, hi):
    r = node(nt, 'ShaderNodeMapRange'); link(nt, x, r.inputs[0]); r.inputs[1].default_value = lo; r.inputs[2].default_value = hi; return r.outputs[0]
def girl_skin(m, img, moles=None):
    nt = m.node_tree; nt.nodes.clear()
    out = node(nt, 'ShaderNodeOutputMaterial'); bs = node(nt, 'ShaderNodeBsdfPrincipled'); link(nt, bs.outputs[0], out.inputs[0])
    uv = texco(nt, 'UV'); tx = node(nt, 'ShaderNodeTexImage'); tx.image = img; link(nt, uv, tx.inputs[0])
    hs = node(nt, 'ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.8; hs.inputs['Value'].default_value = 1.08
    link(nt, tx.outputs['Color'], hs.inputs['Color'])
    col = mixc(nt, 1.0, hs.outputs[0], lin('#fde9e2'), 'MULTIPLY')
    blot = noise(nt, uv, 40.0, 6)
    col = mixc(nt, mth(nt, 'MULTIPLY', ramp_scalar(nt, blot, 0.45, 0.8), 0.25), col, lin('#d99b8e'))
    if moles:
        g = texco(nt, 'Generated'); acc = None
        for (p, r) in moles:
            dv = node(nt, 'ShaderNodeVectorMath'); dv.operation = 'DISTANCE'; link(nt, g, dv.inputs[0]); dv.inputs[1].default_value = p
            k = mth(nt, 'LESS_THAN', dv.outputs['Value'], r)
            acc = k if acc is None else mth(nt, 'MAXIMUM', acc, k)
        col = mixc(nt, mth(nt, 'MULTIPLY', acc, 0.8), col, lin('#4a2a20'))
    link(nt, col, bs.inputs['Base Color']); link(nt, tx.outputs['Alpha'], bs.inputs['Alpha'])
    bs.inputs['Subsurface Weight'].default_value = 0.3; bs.inputs['Subsurface Radius'].default_value = (1.0, 0.36, 0.2); bs.inputs['Subsurface Scale'].default_value = 0.0045
    try: bs.subsurface_method = 'RANDOM_WALK_SKIN'
    except Exception: pass
    rr = node(nt, 'ShaderNodeMapRange'); link(nt, noise(nt, uv, 90.0, 3), rr.inputs[0]); rr.inputs[3].default_value = 0.4; rr.inputs[4].default_value = 0.56
    link(nt, rr.outputs[0], bs.inputs['Roughness']); bs.inputs['Specular IOR Level'].default_value = 0.42
    pz = noise(nt, uv, 2600.0, 2); bp = node(nt, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.05; bp.inputs['Distance'].default_value = 0.0005
    link(nt, pz, bp.inputs['Height']); link(nt, bp.outputs['Normal'], bs.inputs['Normal'])
def girl_pov_body(entries, cam_m, yaw, tag='girl', fwd=0.03):
    """pose the girl (head/neck/arms masked) so her eyes sit at the camera; she faces yaw (deg, same convention as the camera)"""
    d = CH[tag]; rig = d['rig']
    if not d.get('povmask'):
        for o in d['objs']:
            if o.type != 'MESH': continue
            if o.name.endswith(('_Eyes', '_Brows', '_Lashes', '_Teeth', '_Tongue', '_Hair')): o.hide_render = True; continue
            mask_groups(o, ('head', 'neck', 'jaw', 'special', 'oris', 'tongue', 'levator', 'eye', 'orbicularis', 'temporalis', 'oculi', 'risorius',
                            'upperarm', 'lowerarm', 'wrist', 'finger', 'metacarpal', 'shoulder01'))
        d['povmask'] = True
    P.reset(rig); P.apply(rig, list(entries))
    a = math.radians(yaw)   # character faces -Y at rot 0; camera yaw 0 looks +Y -> rotate by yaw+180
    rig.location = (0, 0, 0); rig.rotation_euler = (0, 0, a + math.pi); bpy.context.view_layer.update()
    eye = eye_center(tag)
    fdir = Vector((-math.sin(a), math.cos(a), 0))
    target = cam_m.translation - fdir * fwd
    rig.location = target - eye; bpy.context.view_layer.update()
    if not d.get('dbg'):
        b = body(tag); dg = bpy.context.evaluated_depsgraph_get(); ev = b.evaluated_get(dg); me = ev.to_mesh()
        V = np.array([(b.matrix_world @ v.co)[:] for v in me.vertices]); ev.to_mesh_clear()
        print('SCENE GIRLPOV rig', tuple(round(x, 2) for x in rig.location), 'eye', tuple(round(x, 2) for x in target), 'nverts', len(V),
              'bbox', np.round(V.min(0), 2).tolist() if len(V) else None, np.round(V.max(0), 2).tolist() if len(V) else None, 'hidden', b.hide_render, flush=True)
        for bn in ('pelvis.R', 'lowerleg01.R', 'foot.R'):
            print('SCENE GIRLBONE', bn, tuple(round(x, 2) for x in (rig.matrix_world @ rig.pose.bones[bn].head)), 'fwd', tuple(round(x, 2) for x in fdir), flush=True)
        d['dbg'] = 1
    return rig
def pov_eye_height(tag, entries, seat=0.0):
    """eye height above the floor for a pose (lowest point of the evaluated body = floor, or a seat height)"""
    rig = CH[tag]['rig']; P.reset(rig); P.apply(rig, list(entries)); rig.location = (0, 0, 0); rig.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    b = body(tag); dg = bpy.context.evaluated_depsgraph_get(); ev = b.evaluated_get(dg); me = ev.to_mesh()
    zs = np.array([(b.matrix_world @ v.co).z for v in me.vertices]); ev.to_mesh_clear()
    ez = eye_center(tag).z
    if seat:   # buttocks on a seat: lowest point of the pelvis region
        low = np.percentile(zs, 0.5) if False else zs.min()
        V = rest_V(b)
        pel = np.array([(b.matrix_world @ v.co).z for v in me.vertices]) if False else None
    h = ez - zs.min() if not seat else ez - _hip_low(tag) + seat
    print('SCENE EYEH', tag, round(h, 3), flush=True)
    return h
def _hip_low(tag):
    rig = CH[tag]['rig']; pb = rig.pose.bones['pelvis.L']
    return (rig.matrix_world @ pb.head).z - 0.11
def girl_reflection_head(tag='girlR', cam_m=None, yaw=0.0, pitch=0.0):
    """full girl, visible only to glossy rays (phone-screen reflection); eyes at the camera; black centre-part hair + two braids"""
    d = load_char('girl', tag); rig = d['rig']; b = body(tag)
    for m in list(b.modifiers):
        if m.type == 'MASK' and 'shoes' in m.name.lower(): b.modifiers.remove(m)
    V = rest_V(b); mn = V.min(0); mx = V.max(0)
    eyes0 = rest_V(obj(tag, 'Eyes')).mean(0)
    def gen(p): return tuple(((np.array(p) - mn) / (mx - mn)).tolist())
    moles = [(gen(eyes0 + np.array([0.038, -0.055, -0.045])), 0.0016), (gen(eyes0 + np.array([-0.05, -0.03, -0.07])), 0.0013),
             (gen(eyes0 + np.array([0.012, -0.075, -0.075])), 0.0011)]
    girl_materials(tag)
    for sl in b.material_slots:
        if 'sock' in sl.material.name: continue
        img = find_img(sl.material.node_tree, 'diffuse')
        if img: girl_skin(sl.material, img, moles)
    for o in d['objs']:
        if o.type != 'MESH': continue
        if o.name.endswith('_Eyes'):   # brown iris
            nt = o.material_slots[0].material.node_tree; pb = first_bsdf(nt)
            if pb and pb.inputs['Base Color'].is_linked:
                src = pb.inputs['Base Color'].links[0].from_socket
                hs = node(nt, 'ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value = 0.47; hs.inputs['Saturation'].default_value = 1.2; hs.inputs['Value'].default_value = 0.7
                link(nt, src, hs.inputs['Color']); link(nt, hs.outputs[0], pb.inputs['Base Color'])
        if o.name.endswith('_Hair'):
            import bmesh
            bm = bmesh.new(); bm.from_mesh(o.data)
            kill = [v for v in bm.verts if (v.co.z < 1.47 and v.co.y > 0.03) or v.co.z < 1.40]
            bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free()
            m = o.material_slots[0].material; nt = m.node_tree; pb = first_bsdf(nt)
            img = find_img(nt, 'diffuse')
            nt.nodes.clear(); out = node(nt, 'ShaderNodeOutputMaterial'); pb = node(nt, 'ShaderNodeBsdfPrincipled'); link(nt, pb.outputs[0], out.inputs[0])
            tx = node(nt, 'ShaderNodeTexImage'); tx.image = img; link(nt, tx.outputs['Alpha'], pb.inputs['Alpha'])
            pb.inputs['Base Color'].default_value = (0.012, 0.010, 0.010, 1); pb.inputs['Roughness'].default_value = 0.35; pb.inputs['Coat Weight'].default_value = 0.1
            try: pb.inputs['Anisotropic'].default_value = 0.6
            except Exception: pass
        if o.name.endswith('_Brows'):
            for sl in o.material_slots:
                pb = first_bsdf(sl.material.node_tree)
                if pb: pb.inputs['Base Color'].default_value = (0.01, 0.008, 0.008, 1)
                if pb and pb.inputs['Base Color'].is_linked:
                    nt = sl.material.node_tree; mm = mixc(nt, 1.0, pb.inputs['Base Color'].links[0].from_socket, (0.15, 0.13, 0.13), 'MULTIPLY'); link(nt, mm, pb.inputs['Base Color'])
    P.reset(rig); rig.rotation_euler = (0, 0, math.radians(yaw) + math.pi); rig.location = (0, 0, 0)
    P.apply(rig, [('head', X, -pitch * 0.6), ('neck01', X, -pitch * 0.4)])
    bpy.context.view_layer.update()
    ec = eye_center(tag)
    rig.location = cam_m.translation - ec; bpy.context.view_layer.update()
    # braids: from behind the ears, over the shoulders, down the front
    hb = rig.pose.bones['head']; Hm = rig.matrix_world @ hb.matrix
    ec = eye_center(tag); fdir = Vector((-math.sin(math.radians(yaw)), math.cos(math.radians(yaw)), 0)); side = fdir.cross(Vector((0, 0, 1))).normalized()
    braids = []
    for sgn in (1, -1):
        p0 = ec - fdir * 0.075 + side * sgn * 0.072 - Vector((0, 0, 0.05))
        pts = [p0, p0 - fdir * 0.01 + side * sgn * 0.02 - Vector((0, 0, 0.09)), p0 + fdir * 0.05 + side * sgn * 0.045 - Vector((0, 0, 0.2)),
               p0 + fdir * 0.09 + side * sgn * 0.04 - Vector((0, 0, 0.34)), p0 + fdir * 0.10 + side * sgn * 0.035 - Vector((0, 0, 0.47))]
        pts = smooth_path([tuple(p) for p in pts], 40)
        cv, rad = braid_curves(pts, width=0.024, seed=3 + sgn)
        braids.append(hair_obj('braid_refl%d' % sgn, cv, rad))
    for o in d['objs'] + braids + [ch for b_ in braids for ch in b_.children]:
        if o.type in ('MESH', 'CURVES'): vis(o, camera=False, diffuse=False, glossy=True, transmission=False, shadow=False)
    return rig, braids
def smooth_path(pts, n=40):
    pts = np.array(pts, float); t = np.linspace(0, 1, len(pts)); tt = np.linspace(0, 1, n)
    tr = [M.Track(list(zip(t, pts[:, k]))) for k in range(3)]
    return np.array([[tr[k](x) for k in range(3)] for x in tt])

# ------------------------------------------------------------------ zombies: five looks
ZV = {
    'Z1': dict(base='boy', skin=(0.66, 0.68, 0.64), top='tee', top_c=('#7d8790', '#6a737c'), bot='plaid', bot_c=('#5a1e22', '#1f1d22', '#8a7a62'), split=0.98, bite=[(0.17, 0.02, 1.30)], age=0),
    'Z2': dict(base='zA', skin=(0.62, 0.66, 0.60), top='stripes', top_c=('#9fb4c8', '#2e4a6e'), bot='stripes', bot_c=('#9fb4c8', '#2e4a6e'), split=0.95, bite=[(-0.10, 0.0, 1.45)], age=0),
    'Z3': dict(base='zB', skin=(0.70, 0.70, 0.67), top='solid', top_c=('#6d7466', '#5b6155'), bot='solid', bot_c=('#3d3f43', '#2f3135'), split=0.95, bite=[(0.0, 0.05, 1.33)], age=0),
    'Z4': dict(base='zC', skin=(0.58, 0.62, 0.55), top='keep', top_c=None, bot='keep', bot_c=None, split=1.0, bite=[(0.2, 0.0, 1.42)], age=0),
    'Z5': dict(base='zA', skin=(0.66, 0.64, 0.56), top='plaid', top_c=('#4a1218', '#161518', '#6d5f4c'), bot='plaid', bot_c=('#4a1218', '#161518', '#6d5f4c'), split=0.95, bite=[(-0.17, -0.02, 1.25), (0.06, -0.04, 1.5)], age=1),
}
def pattern(nt, kind, cols, rc):
    sp = node(nt, 'ShaderNodeSeparateXYZ'); link(nt, rc, sp.inputs[0])
    arm = mth(nt, 'GREATER_THAN', mth(nt, 'ABSOLUTE', sp.outputs['X']), 0.21)           # sleeves (arms are out to the sides in rest pose)
    if kind == 'stripes':
        s1 = mth(nt, 'SINE', mth(nt, 'MULTIPLY', sp.outputs['X'], 125.0)); s2 = mth(nt, 'SINE', mth(nt, 'MULTIPLY', mth(nt, 'ADD', sp.outputs['Z'], sp.outputs['Y']), 125.0))
        s = mth(nt, 'GREATER_THAN', mixs(nt, arm, s1, s2), 0.35)
        return mixc(nt, s, lin(cols[0]), lin(cols[1]))
    if kind == 'plaid':
        u = mth(nt, 'SINE', mth(nt, 'MULTIPLY', sp.outputs['X'], 70.0)); w = mth(nt, 'SINE', mth(nt, 'MULTIPLY', sp.outputs['Z'], 70.0))
        u2 = mth(nt, 'SINE', mth(nt, 'MULTIPLY', sp.outputs['Y'], 70.0))
        u = mixs(nt, arm, u, u2)
        b1 = mth(nt, 'GREATER_THAN', u, 0.3); b2 = mth(nt, 'GREATER_THAN', w, 0.3)
        thin = mth(nt, 'GREATER_THAN', mth(nt, 'SINE', mth(nt, 'MULTIPLY', sp.outputs['X'], 280.0)), 0.93)
        cc = mixc(nt, mth(nt, 'MULTIPLY', mth(nt, 'ADD', b1, b2), 0.5), lin(cols[0]), lin(cols[1]))
        return mixc(nt, mth(nt, 'MULTIPLY', thin, 0.6), cc, lin(cols[2]))
    if kind == 'tee' or kind == 'solid':
        return ramp(nt, noise(nt, rc, 6.0, 6), [(0.3, lin(cols[0])), (0.8, lin(cols[1]))])
    return None
def mixs(nt, fac, a, b):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'FLOAT'; _in(nt, n, 0, fac); _in(nt, n, 2, a); _in(nt, n, 3, b); return n.outputs[0]
def zombify(vid, tag=None):
    cfg = ZV[vid]; tag = tag or vid
    d = load_char(cfg['base'], tag); b = body(tag)
    V = rest_V(b); eyes = obj(tag, 'Eyes'); ec = rest_V(eyes).mean(0)
    mouth = np.array((ec[0], ec[1] - 0.012, ec[2] - 0.072))
    dm = V - mouth; dz = np.where(dm[:, 2] > 0, dm[:, 2] / 0.025, dm[:, 2] / 0.2)
    bl = np.exp(-((dm[:, 0] / (0.036 + 0.02 * np.clip(-dm[:, 2] / 0.2, 0, 1))) ** 2 + dz ** 2)) * (V[:, 1] < ec[1] + 0.06)
    bl = np.clip(bl * (0.75 + 0.5 * vnoise(V, 3, 60)), 0, 1)
    bl = np.maximum(bl, np.clip(vnoise(V, 9 + len(tag), 14) - 0.5, 0, 1) * 1.6 * (V[:, 2] < 1.05))   # smears on hands / forearms
    wound = np.zeros(len(V))
    for (bx, by, bz) in cfg['bite']:
        r = np.sqrt((V[:, 0] - bx) ** 2 + ((V[:, 1] - by) * 0.8) ** 2 + ((V[:, 2] - bz) / 1.3) ** 2)
        w = np.clip(1 - r / 0.045, 0, 1) * (0.7 + 0.6 * np.clip(vnoise(V, 41, 160), -0.5, 1)); wound = np.maximum(wound, w)
        bl = np.maximum(bl, np.clip(1 - r / 0.09, 0, 1) * 0.9 * np.clip(0.6 + vnoise(V, 7, 50), 0, 1) * (V[:, 2] < bz + 0.02))   # runs down
    set_vcol(b, 'blood', np.clip(bl, 0, 1)); set_vcol(b, 'wound', np.clip(wound, 0, 1))
    set_vcol(b, 'fdirt', np.clip((0.13 - V[:, 2]) / 0.1, 0, 1) * np.clip(0.6 + vnoise(V, 17, 80), 0, 1))
    for sl in b.material_slots:
        m = sl.material; nt = m.node_tree
        img = find_img(nt, 'diffuse'); nt.nodes.clear()
        out = node(nt, 'ShaderNodeOutputMaterial'); bs = node(nt, 'ShaderNodeBsdfPrincipled'); link(nt, bs.outputs[0], out.inputs[0])
        uv = texco(nt, 'UV'); ob = restco(nt, b)
        if img:
            tx = node(nt, 'ShaderNodeTexImage'); tx.image = img; link(nt, uv, tx.inputs[0]); src = tx.outputs['Color']; link(nt, tx.outputs['Alpha'], bs.inputs['Alpha'])
        else: src = (0.7, 0.6, 0.55, 1)
        hs = node(nt, 'ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.2; hs.inputs['Value'].default_value = 0.78
        link(nt, src, hs.inputs['Color'])
        c = mixc(nt, 1.0, hs.outputs[0], cfg['skin'], 'MULTIPLY')
        mot = noise(nt, ob, 14.0, 8, 0.65)
        c = mixc(nt, mth(nt, 'MULTIPLY', ramp_scalar(nt, mot, 0.4, 0.75), 0.7), c, lin('#5d5a63'))          # grey-violet mottling
        c = mixc(nt, mth(nt, 'MULTIPLY', ramp_scalar(nt, noise(nt, ob, 5.0, 4), 0.55, 0.8), 0.35), c, lin('#7f7a52'))   # sallow patches
        vo = node(nt, 'ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 9.0
        vd = node(nt, 'ShaderNodeVectorMath'); vd.operation = 'ADD'; link(nt, ob, vd.inputs[0]); link(nt, noise(nt, ob, 6.0, 3, out='Color'), vd.inputs[1]); link(nt, vd.outputs[0], vo.inputs['Vector'])
        vein = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', vo.outputs['Distance'], 32.0), clamp=True), 0.7)
        c = mixc(nt, vein, c, lin('#3e3a52'))
        # dark sunken eye sockets
        dv = node(nt, 'ShaderNodeVectorMath'); dv.operation = 'DISTANCE'; link(nt, ob, dv.inputs[0]); dv.inputs[1].default_value = tuple(ec)
        sock = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'DIVIDE', dv.outputs['Value'], 0.05), clamp=True), 0.65)
        c = mixc(nt, sock, c, lin('#3b2e33'))
        wd = attr(nt, 'wound'); bd = attr(nt, 'blood')
        c = mixc(nt, mth(nt, 'MULTIPLY', attr(nt, 'fdirt'), 0.85), c, lin('#2b241d'))
        c = mixc(nt, mth(nt, 'MULTIPLY', bd, ramp_scalar(nt, noise(nt, ob, 40.0, 6), 0.3, 0.55)), c, lin('#3a0605'))
        c = mixc(nt, ramp_scalar(wd, 0.15, 0.5) if False else mth(nt, 'MULTIPLY', wd, 1.6, clamp=True), c, lin('#1d0403'))
        link(nt, c, bs.inputs['Base Color'])
        bs.inputs['Subsurface Weight'].default_value = 0.06; bs.inputs['Subsurface Radius'].default_value = (0.8, 0.5, 0.4); bs.inputs['Subsurface Scale'].default_value = 0.003
        rr = node(nt, 'ShaderNodeMapRange'); link(nt, bd, rr.inputs[0]); rr.inputs[3].default_value = 0.5; rr.inputs[4].default_value = 0.2
        link(nt, rr.outputs[0], bs.inputs['Roughness']); bs.inputs['Specular IOR Level'].default_value = 0.45
        h = mth(nt, 'ADD', mth(nt, 'MULTIPLY', noise(nt, uv, 1800.0, 2), 0.3), mth(nt, 'MULTIPLY', wd, -2.0))
        bp = node(nt, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25; bp.inputs['Distance'].default_value = 0.002
        link(nt, h, bp.inputs['Height']); link(nt, bp.outputs['Normal'], bs.inputs['Normal'])
    # eyes: milky, clouded (no glow)
    for sl in eyes.material_slots:
        nt = sl.material.node_tree; pb = first_bsdf(nt)
        if not pb: continue
        src = pb.inputs['Base Color'].links[0].from_socket if pb.inputs['Base Color'].is_linked else pb.inputs['Base Color'].default_value
        link(nt, mixc(nt, 0.88, src, (0.80, 0.82, 0.80)), pb.inputs['Base Color'])
        pb.inputs['Roughness'].default_value = 0.08; pb.inputs['Coat Weight'].default_value = 0.4
    # hair: older look for Z5 (grey)
    hair = obj(tag, 'Hair')
    if hair and cfg['age']:
        for sl in hair.material_slots:
            nt = sl.material.node_tree; pb = first_bsdf(nt)
            if pb and pb.inputs['Base Color'].is_linked:
                link(nt, mixc(nt, 0.75, pb.inputs['Base Color'].links[0].from_socket, (0.42, 0.41, 0.40)), pb.inputs['Base Color'])
    # clothes: household / pajama recolour + dirt + blood + tears
    for o in cloth(tag):
        Vc = rest_V(o)
        if 'shoes' in o.name.lower():
            if cfg['base'] in ('zA', 'zB'): o.hide_render = True   # barefoot / house socks -> reveal feet
            continue
        dirt = np.clip(vnoise(Vc, 21 + len(tag), 9) * 0.9 + 0.1, 0, 1)
        tear = (np.clip(vnoise(Vc, 5 + len(tag) * 3, 26) - 0.6, 0, 1) * 6).clip(0, 1)
        chest = np.exp(-(((Vc[:, 2] - (ec[2] - 0.3)) / 0.18) ** 2 + (Vc[:, 0] / 0.13) ** 2)) * (Vc[:, 1] < 0.05)
        blood = np.clip(chest * (0.6 + 0.6 * vnoise(Vc, 7, 30)) + np.clip(vnoise(Vc, 13 + len(tag), 11) - 0.55, 0, 1) * 1.3, 0, 1)
        set_vcol(o, 'dirt', dirt); set_vcol(o, 'tear', tear); set_vcol(o, 'cblood', blood); set_vcol(o, 'top', (Vc[:, 2] > cfg['split']).astype(float))
        for sl in o.material_slots:
            nt = sl.material.node_tree; pb = first_bsdf(nt)
            if not pb: continue
            src = pb.inputs['Base Color'].links[0].from_socket if pb.inputs['Base Color'].is_linked else None
            rco = restco(nt, o)
            ct = pattern(nt, cfg['top'], cfg['top_c'], rco) if cfg['top'] != 'keep' else None
            cb = pattern(nt, cfg['bot'], cfg['bot_c'], rco) if cfg['bot'] != 'keep' else None
            if ct is None: ct = src
            if cb is None: cb = src
            if cfg['top'] != 'keep' and src is not None:   # keep the garment's own folds / shading from its texture
                lum = node(nt, 'ShaderNodeRGBToBW'); link(nt, src, lum.inputs[0])
                sh = ramp_scalar(nt, lum.outputs[0], 0.0, 0.6)
                cc = mixc(nt, attr(nt, 'top'), cb, ct); cc = mixc(nt, 0.6, cc, mixc(nt, 1.0, cc, (1, 1, 1), 'MULTIPLY'))
                c = mixc(nt, 1.0, cc, mixc(nt, sh, (0.55, 0.55, 0.55), (1.0, 1.0, 1.0)), 'MULTIPLY')
            else: c = src
            c = mixc(nt, mth(nt, 'MULTIPLY', attr(nt, 'dirt'), 0.7), c, mixc(nt, 1.0, c, (0.35, 0.29, 0.21), 'MULTIPLY'))
            c = mixc(nt, mth(nt, 'MULTIPLY', attr(nt, 'cblood'), ramp_scalar(nt, noise(nt, rco, 25.0, 6), 0.25, 0.5)), c, lin('#3b0706'))
            c = mixc(nt, attr(nt, 'tear'), c, (0.012, 0.010, 0.009))
            link(nt, c, pb.inputs['Base Color'])
            if 'Sheen Weight' in pb.inputs: pb.inputs['Sheen Weight'].default_value = 0.3
            rr = node(nt, 'ShaderNodeMapRange'); link(nt, attr(nt, 'cblood'), rr.inputs[0]); rr.inputs[3].default_value = 0.85; rr.inputs[4].default_value = 0.35
            link(nt, rr.outputs[0], pb.inputs['Roughness'])
    # zombies' bodies under removed shoes: show feet (dirty soles)
    if cfg['base'] in ('zA', 'zB'):
        for m in list(b.modifiers):
            if m.type == 'MASK' and 'shoes' in m.name.lower(): b.modifiers.remove(m)
    print('SCENE ZOMBIE', vid, tag, flush=True)
    return d
ZCLIP = {'zA': 'zA_walk', 'zB': 'zB_walk', 'zC': 'zC_walk', 'boy': 'zA_walk'}
def zwalk(tag, start, dirv, t, speed=1.0, extra=None):
    base = CH[tag]['base']; c = ZM.load(ZCLIP[base]); rig = CH[tag]['rig']
    ZM.place(rig, c, start, dirv)
    ZM.pose_loop(rig, c, ZCLIP[base] + tag, max(0.0, t) * speed, extra=extra or [])
