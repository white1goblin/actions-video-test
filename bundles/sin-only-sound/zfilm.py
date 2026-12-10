# zfilm.py — round-3 look + motion helpers for zombie-3am (imported by pov_render.py after zenv).
#  * girl_look(objs): realistic skin (photo texture, low SSS, pores, roughness breakup), chestnut hair, white tee /
#    olive jacket / indigo jeans texture (tex/girl_suit05_tee.jpg), forehead plaster
#  * flicker(kind, f, seed): film-style fluorescent behaviour (dead / dying-sputter / dropout / steady-hum)
#  * handheld(t, ...): human-eye handheld camera (pov2 Noise fbm layers + breathing bob), no arms in frame
import bpy, math, os
import numpy as np
from mathutils import Vector, Matrix, Quaternion
import pov_motion as M
HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ girl materials
def _clear(nt):
    for n in list(nt.nodes): nt.nodes.remove(n)
def _n(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n
def skin_mat(mat, img, sss_img=None):
    nt = mat.node_tree; _clear(nt)
    out = _n(nt, 'ShaderNodeOutputMaterial'); bs = _n(nt, 'ShaderNodeBsdfPrincipled')
    nt.links.new(bs.outputs[0], out.inputs[0])
    uv = _n(nt, 'ShaderNodeTexCoord')
    tx = _n(nt, 'ShaderNodeTexImage'); tx.image = img; nt.links.new(uv.outputs['UV'], tx.inputs[0])
    hsv = _n(nt, 'ShaderNodeHueSaturation'); hsv.inputs['Saturation'].default_value = 1.18; hsv.inputs['Value'].default_value = 0.86
    hsv.inputs['Hue'].default_value = 0.497
    nt.links.new(tx.outputs['Color'], hsv.inputs['Color'])
    # subtle blotchy redness / tone variation (real skin is never one flat colour)
    nz = _n(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 26.0; nz.inputs['Detail'].default_value = 6.0
    nt.links.new(uv.outputs['Object'], nz.inputs['Vector'])
    rp = _n(nt, 'ShaderNodeValToRGB'); el = rp.color_ramp.elements
    el[0].position = 0.35; el[0].color = (1.0, 1.0, 1.0, 1); el[1].position = 0.72; el[1].color = (0.93, 0.80, 0.78, 1)
    nt.links.new(nz.outputs['Fac'], rp.inputs[0])
    mx = _n(nt, 'ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    nt.links.new(hsv.outputs[0], mx.inputs[6]); nt.links.new(rp.outputs[0], mx.inputs[7])
    # warm it slightly (MakeHuman 'lightskinned' map is pale/pink)
    w = _n(nt, 'ShaderNodeMix'); w.data_type = 'RGBA'; w.blend_type = 'MULTIPLY'; w.inputs[0].default_value = 1.0
    w.inputs[7].default_value = (1.0, 0.86, 0.74, 1); nt.links.new(mx.outputs[2], w.inputs[6])
    nt.links.new(w.outputs[2], bs.inputs['Base Color'])
    nt.links.new(tx.outputs['Alpha'], bs.inputs['Alpha'])
    bs.inputs['Subsurface Weight'].default_value = 0.14
    bs.inputs['Subsurface Radius'].default_value = (1.0, 0.38, 0.2)
    bs.inputs['Subsurface Scale'].default_value = 0.004
    try: bs.subsurface_method = 'RANDOM_WALK_SKIN'
    except Exception: pass
    # roughness breakup (T-zone a bit shinier than cheeks) + pores/micro bump
    nr = _n(nt, 'ShaderNodeTexNoise'); nr.inputs['Scale'].default_value = 60.0; nr.inputs['Detail'].default_value = 3.0
    nt.links.new(uv.outputs['Object'], nr.inputs['Vector'])
    mr = _n(nt, 'ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.40; mr.inputs['To Max'].default_value = 0.58
    nt.links.new(nr.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], bs.inputs['Roughness'])
    bs.inputs['Specular IOR Level'].default_value = 0.42
    bs.inputs['Coat Weight'].default_value = 0.0
    pz = _n(nt, 'ShaderNodeTexNoise'); pz.inputs['Scale'].default_value = 2600.0; pz.inputs['Detail'].default_value = 2.0
    nt.links.new(uv.outputs['UV'], pz.inputs['Vector'])
    fz = _n(nt, 'ShaderNodeTexNoise'); fz.inputs['Scale'].default_value = 140.0; fz.inputs['Detail'].default_value = 4.0
    nt.links.new(uv.outputs['UV'], fz.inputs['Vector'])
    ad = _n(nt, 'ShaderNodeMath', operation='ADD'); nt.links.new(pz.outputs['Fac'], ad.inputs[0]); nt.links.new(fz.outputs['Fac'], ad.inputs[1])
    bp = _n(nt, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.06; bp.inputs['Distance'].default_value = 0.0006
    nt.links.new(ad.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])
def hair_mat(mat, img, dark=False):
    nt = mat.node_tree; _clear(nt)
    out = _n(nt, 'ShaderNodeOutputMaterial'); bs = _n(nt, 'ShaderNodeBsdfPrincipled'); nt.links.new(bs.outputs[0], out.inputs[0])
    tx = _n(nt, 'ShaderNodeTexImage'); tx.image = img
    hsv = _n(nt, 'ShaderNodeHueSaturation'); hsv.inputs['Saturation'].default_value = 1.15; hsv.inputs['Value'].default_value = 0.42 if dark else 0.62
    nt.links.new(tx.outputs['Color'], hsv.inputs['Color'])
    w = _n(nt, 'ShaderNodeMix'); w.data_type = 'RGBA'; w.blend_type = 'MULTIPLY'; w.inputs[0].default_value = 1.0
    w.inputs[7].default_value = (0.78, 0.48, 0.30, 1)          # chestnut
    nt.links.new(hsv.outputs[0], w.inputs[6]); nt.links.new(w.outputs[2], bs.inputs['Base Color'])
    nt.links.new(tx.outputs['Alpha'], bs.inputs['Alpha'])
    bs.inputs['Roughness'].default_value = 0.4; bs.inputs['Specular IOR Level'].default_value = 0.32
    bs.inputs['Coat Weight'].default_value = 0.0
    try: bs.inputs['Anisotropic'].default_value = 0.6
    except Exception: pass
def cloth_fix(mat, img):
    nt = mat.node_tree
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE' and n.image and 'diffuse' in n.image.name.lower(): n.image = img
        if n.type == 'HUE_SAT': n.inputs['Saturation'].default_value = 1.0
        if n.type == 'MIX' and getattr(n, 'data_type', '') == 'RGBA': n.inputs[7].default_value = (1, 1, 1, 1)
        if n.type == 'BSDF_PRINCIPLED':
            n.inputs['Roughness'].default_value = 0.82
            if 'Sheen Weight' in n.inputs: n.inputs['Sheen Weight'].default_value = 0.25
def find_img(nt, key):
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE' and n.image and key in n.image.name.lower(): return n.image
        if n.type == 'GROUP':
            r = find_img(n.node_tree, key)
            if r: return r
    return None
def strand_hair(rig, npz=os.path.join(HERE, 'hair', 'girl_pony.npz'), radius=0.000055):
    """procedural ponytail strands (build/ponyhair.py), armature space rest pose, bone-parented to the head"""
    d = np.load(npz); P = d['p'].astype(np.float32) + d['head'][None, None, :]
    NC, npts, _ = P.shape
    hc = bpy.data.hair_curves.new('girl_strands'); hc.add_curves([npts] * NC)
    W = np.array(rig.matrix_world); Pw = P.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
    hc.position_data.foreach_set('vector', Pw.reshape(-1).astype(np.float32))
    t = np.linspace(0, 1, npts); rad = radius * (1 - 0.7 * np.clip((t - 0.65) / 0.35, 0, 1))
    ra = hc.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', np.tile(rad, NC).astype(np.float32))
    ob = bpy.data.objects.new('girl_strands', hc); bpy.context.scene.collection.objects.link(ob)
    m = bpy.data.materials.new('girl_strands'); m.use_nodes = True; nt = m.node_tree; _clear(nt)
    out = _n(nt, 'ShaderNodeOutputMaterial'); h = _n(nt, 'ShaderNodeBsdfHairPrincipled'); h.parametrization = 'MELANIN'
    try: h.model = 'CHIANG'
    except Exception: pass
    h.inputs['Melanin'].default_value = 0.62; h.inputs['Melanin Redness'].default_value = 0.62
    h.inputs['Roughness'].default_value = 0.26; h.inputs['Radial Roughness'].default_value = 0.4; h.inputs['Coat'].default_value = 0.05
    h.inputs['Random Color'].default_value = 0.12; h.inputs['Random Roughness'].default_value = 0.15
    nt.links.new(h.outputs[0], out.inputs['Surface']); hc.materials.append(m)
    mw = ob.matrix_world.copy()
    ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = 'head'
    bpy.context.view_layer.update(); ob.matrix_world = mw
    print('STRANDS', NC, flush=True)
    return ob
def girl_look(objs):
    tee = bpy.data.images.load(os.path.join(HERE, 'tex', 'girl_suit05_tee.jpg'))
    for o in objs:
        if o.type != 'MESH': continue
        for sl in o.material_slots:
            m = sl.material
            if not m or not m.node_tree: continue
            if o.name == 'girl_Body':
                img = find_img(m.node_tree, 'diffuse')
                if img: skin_mat(m, img)
            elif o.name == 'girl_Hair':
                img = find_img(m.node_tree, 'diffuse')
                if img: hair_mat(m, img, dark=True)
                if os.path.exists(os.path.join(HERE, 'hair', 'girl_pony.npz')) and not o.get('cut'):
                    # card hair stays only as a dark scalp under-layer: its own ponytail card is removed (strands replace it)
                    import bmesh
                    bm = bmesh.new(); bm.from_mesh(o.data)
                    kill = [v for v in bm.verts if (v.co.z < 1.47 and v.co.y > 0.03) or v.co.z < 1.40]
                    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free(); o['cut'] = 1
            elif 'casualsuit05' in o.name: cloth_fix(m, tee)
    rig = [o for o in objs if o.type == 'ARMATURE'][0]
    if os.path.exists(os.path.join(HERE, 'hair', 'girl_pony.npz')): strand_hair(rig)
    print('GIRL LOOK fixed', flush=True)

def plaster(rig, body):
    """small fabric plaster on her forehead (her right side, as in the concept), bone-parented to the head"""
    bpy.context.view_layer.update()
    hb = rig.pose.bones['head']
    D = rig.matrix_world @ hb.matrix @ hb.bone.matrix_local.inverted()      # rest armature space -> posed world (head)
    org = D @ Vector((-0.026, -0.25, 1.570)); tgt = D @ Vector((-0.026, 0.0, 1.570))
    fwd = (org - tgt).normalized(); right_char = (D.to_3x3() @ Vector((-1, 0, 0))).normalized()
    dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg)
    mi = ev.matrix_world.inverted()
    ok, loc, nrm, _ = ev.ray_cast(mi @ org, (mi.to_3x3() @ -fwd).normalized())
    if not ok: print('PLASTER no hit', flush=True); return None
    P = ev.matrix_world @ loc; N = (ev.matrix_world.to_3x3() @ nrm).normalized()
    me = bpy.data.meshes.new('plaster'); W, Hh, nu = 0.032, 0.011, 8
    V = []; F = []
    for j in range(2):
        for i in range(nu + 1):
            u = i / nu - 0.5; V.append((u * W, (j - 0.5) * Hh, -0.06 * (u * W / 0.02) ** 2 * 0.004))
    for i in range(nu): F.append((i, i + 1, nu + 2 + i, nu + 1 + i))
    me.from_pydata(V, [], F); me.update()
    uvl = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co; uvl.data[li].uv = (v.x / W + 0.5, v.y / Hh + 0.5)
    o = bpy.data.objects.new('plaster', me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new('plaster'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    uv = nt.nodes.new('ShaderNodeTexCoord'); g = nt.nodes.new('ShaderNodeTexGradient'); g.gradient_type = 'QUADRATIC_SPHERE'
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (-0.5, -0.5, 0); mp.inputs['Scale'].default_value = (2.4, 6.0, 1)
    nt.links.new(uv.outputs['UV'], mp.inputs[0]); nt.links.new(mp.outputs[0], g.inputs[0])
    rp = nt.nodes.new('ShaderNodeValToRGB'); el = rp.color_ramp.elements
    el[0].position = 0.0; el[0].color = (0.72, 0.52, 0.38, 1); el[1].position = 0.18; el[1].color = (0.80, 0.66, 0.52, 1)
    nt.links.new(g.outputs['Fac'], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.7; b.inputs['Subsurface Weight'].default_value = 0.0
    o.data.materials.append(m)
    zax = N; xax = (right_char - zax * right_char.dot(zax)).normalized(); yax = zax.cross(xax)
    R = Matrix((xax, yax, zax)).transposed().to_4x4() @ Matrix.Rotation(math.radians(-18), 4, 'Z')
    o.matrix_world = Matrix.Translation(P + N * 0.0012) @ R
    mw = o.matrix_world.copy()
    o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = 'head'
    bpy.context.view_layer.update()
    o.matrix_world = mw
    print('PLASTER at', tuple(round(v, 3) for v in P), flush=True)
    return o

# ------------------------------------------------------------------ fluorescent flicker (film behaviour, deterministic per frame)
def _segments(seed, n, on_rng, off_rng, lvl=(1.0, 1.0), start_on=True):
    r = np.random.RandomState(seed); out = np.zeros(n); i = 0; on = start_on
    while i < n:
        d = int(r.randint(*(on_rng if on else off_rng)))
        out[i:i + d] = r.uniform(*lvl) if on else 0.0
        i += d; on = not on
    return out
def flicker_track(kind, n, seed):
    """per-frame 0..1 light level. kinds: dead, steady, hum (steady + tiny 2-3% ripple), dropout (on, brief buzz-dropouts),
    stutter (irregular on/off with long dark gaps), dying (mostly dark, sputtering bursts of fast flicker, glowing ends)"""
    r = np.random.RandomState(seed)
    if kind == 'dead': return np.zeros(n)
    if kind == 'steady': return np.ones(n)
    if kind == 'hum': return 0.97 + 0.03 * r.rand(n)
    if kind == 'dropout':
        a = _segments(seed, n, (14, 40), (1, 4), (0.92, 1.0))
        for k in r.randint(0, n, max(1, n // 40)): a[k:k + 1] *= 0.35          # half-dim stutter frame
        return a
    if kind == 'stutter':
        return _segments(seed, n, (2, 9), (4, 22), (0.55, 1.0), start_on=False)
    if kind == 'dying':
        a = np.zeros(n); i = int(r.randint(3, 10))
        while i < n:
            L = int(r.randint(4, 12))     # a sputter burst: rapid on/off, uneven brightness
            for k in range(i, min(n, i + L)): a[k] = r.uniform(0.3, 1.0) if r.rand() < 0.55 else 0.0
            i += L + int(r.randint(8, 26))
        return a
    raise ValueError(kind)

# ------------------------------------------------------------------ handheld human-eye camera (pov2 Noise)
_nz = [M.Noise(901 + k) for k in range(6)]
def handheld(t, pos, yaw, pitch, amp=1.0, roll0=0.0):
    """camera world matrix (Blender camera: looks -Z, up +Y). Slow drift + small 0.4-1.5 Hz wobble + breathing bob."""
    yw = yaw + amp * (0.9 * M.fbm(_nz[0], t, 0.22) + 0.25 * M.fbm(_nz[1], t, 1.1))
    pt = pitch + amp * (0.7 * M.fbm(_nz[2], t, 0.2) + 0.2 * M.fbm(_nz[3], t, 1.3) + 0.25 * math.sin(2 * math.pi * 0.27 * t))
    rl = roll0 + amp * (0.5 * M.fbm(_nz[4], t, 0.15) + 0.12 * M.fbm(_nz[5], t, 0.9))
    p = Vector(pos) + Vector((0.004 * amp * M.fbm(_nz[1], t + 9, 0.3), 0.004 * amp * M.fbm(_nz[3], t + 5, 0.3), 0.006 * amp * math.sin(2 * math.pi * 0.27 * t)))
    # yaw convention as W_for: yaw = atan2(-fx, fy) in degrees, pitch up positive
    R = Matrix.Rotation(math.radians(yw), 4, 'Z') @ Matrix.Rotation(math.radians(90 + pt), 4, 'X') @ Matrix.Rotation(math.radians(rl), 4, 'Z')
    return Matrix.Translation(p) @ R
