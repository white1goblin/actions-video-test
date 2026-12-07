# rain_mod.py — restyle Blender Studio's "Rain" rig (CC BY 4.0) into the concept girl and animate a 4 s test.
# Run:  blender -b -y "rain_v3.2.blend" -P rain_mod.py
# env:  ITEMS=still_front,still_mid,1-96,calib   OUTDIR=dir  SAMP=48  RX=720 RY=1280  DENOISE=1  SAVE=path.blend
# Rain Rig (CC) Blender Foundation | studio.blender.org — CC BY 4.0, modified
import bpy, os, sys, math, random, time
from mathutils import Vector, Matrix, Euler, Quaternion
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
E = os.environ.get
SC = bpy.context.scene
R = bpy.data.objects['RIG-rain']
def PB(n): return R.pose.bones[n]
def upd(): bpy.context.view_layer.update()
def O(n): return bpy.data.objects[n]
random.seed(7)
LOG = []
def log(*a):
    s = ' '.join(str(x) for x in a); print('LOG', s, flush=True)

# ------------------------------------------------------------------ rig properties / visibility
def setup_props():
    P = PB('Properties_Character_Rain')
    P['Scarf'] = False
    P['Eye_Dots'] = E('EYEDOTS', '0') == '1'
    P['Mask_Arms'] = False
    IK = PB('Properties_IKFK'); IK['ik_stretch_arms'] = 0.0
    for n in ['GEO-rain-hair_ponytail', 'GEO-rain-hairband', 'GEO-rain-hair_strand', 'GEO-rain-scarf']:
        o = O(n); o.hide_render = True; o.hide_viewport = True
    upd()

# ------------------------------------------------------------------ rest-position attributes (for scar / tattoo decals)
def store_rest(obj_name, attr):
    o = O(obj_name); me = o.data
    if attr in me.attributes: me.attributes.remove(me.attributes[attr])
    a = me.attributes.new(attr, 'FLOAT_VECTOR', 'POINT')
    mw = o.matrix_world
    a.data.foreach_set('vector', [c for v in me.vertices for c in (mw @ v.co)])

def apply_mirror(obj_name):
    o = O(obj_name)
    m = [x for x in o.modifiers if x.type == 'MIRROR']
    if not m: return
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
        bpy.ops.object.modifier_apply(modifier=m[0].name)

# ------------------------------------------------------------------ shader helpers
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k.startswith('i_'):
            key = k[2:]
            try: n.inputs[int(key)].default_value = v
            except ValueError: n.inputs[key.replace('_', ' ')].default_value = v
        else: setattr(n, k, v)
    return n
def L(nt, a, b): nt.links.new(a, b)
def mth(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
    for i, x in enumerate([a, b]):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        else: L(nt, x, n.inputs[i])
    return n.outputs[0]
def vmth(nt, op, a, b=None):
    n = nt.nodes.new('ShaderNodeVectorMath'); n.operation = op
    for i, x in enumerate([a, b]):
        if x is None: continue
        if isinstance(x, (tuple, list, Vector)): n.inputs[i].default_value = tuple(x)
        else: L(nt, x, n.inputs[i])
    return n.outputs['Value'] if op in ('LENGTH', 'DOT_PRODUCT', 'DISTANCE') else n.outputs['Vector']
def mixrgb(nt, fac, a, b, blend='MIX'):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = blend
    for sock, x in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
        if isinstance(x, (int, float)): sock.default_value = x
        elif isinstance(x, tuple): sock.default_value = x
        else: L(nt, x, sock)
    return n.outputs[2]

def seg_mask(nt, attr, p1, p2, w_in, w_out):
    """1 inside a soft line segment p1-p2 (x,z plane of rest coords), 0 outside; also returns t along the segment"""
    at = N(nt, 'ShaderNodeAttribute', attribute_name=attr)
    q = vmth(nt, 'MULTIPLY', at.outputs['Vector'], (1, 0, 1))
    P1 = Vector((p1[0], 0, p1[1])); D = Vector((p2[0] - p1[0], 0, p2[1] - p1[1]))
    qp = vmth(nt, 'SUBTRACT', q, P1)
    t = mth(nt, 'DIVIDE', vmth(nt, 'DOT_PRODUCT', qp, D), D.length_squared)
    tc = mth(nt, 'MINIMUM', mth(nt, 'MAXIMUM', t, 0.0), 1.0)
    proj = vmth(nt, 'SCALE', None); pn = proj.node; pn.inputs[0].default_value = D; L(nt, tc, pn.inputs['Scale'])
    dist = vmth(nt, 'LENGTH', vmth(nt, 'SUBTRACT', qp, proj))
    mr = N(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
    mr.inputs['From Min'].default_value = w_in; mr.inputs['From Max'].default_value = w_out
    mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.0
    L(nt, dist, mr.inputs['Value'])
    # taper ends: 4t(1-t)
    tap = mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', tc, mth(nt, 'SUBTRACT', 1.0, tc)), 4.0, clamp=True)
    tap = mth(nt, 'POWER', tap, 0.6)
    # exclude far-away points (missing attribute => zeros)
    return mth(nt, 'MULTIPLY', mr.outputs['Result'], tap), tc

# ------------------------------------------------------------------ geometry facts gathered at rest
GEO = {}
def gather():
    me = O('GEO-rain-eyebrows').data; mw = O('GEO-rain-eyebrows').matrix_world
    vs = [mw @ v.co for v in me.vertices if (mw @ v.co).x > 0.005]
    xs = [v.x for v in vs]; zs = [v.z for v in vs]
    GEO['browL'] = (min(xs), max(xs), sum(zs) / len(zs))
    # inner/outer z of brow
    log('browL', GEO['browL'], 'nverts', len(vs))
    # back of left hand (rest T-pose: fingers +X, back +Z)
    bh = R.data.bones['DEF-Hand.L']
    hp = R.matrix_world @ bh.head_local; ht = R.matrix_world @ bh.tail_local
    me = O('GEO-rain-body').data; mw = O('GEO-rain-body').matrix_world
    c = hp.lerp(ht, 0.45)
    near = [mw @ v.co for v in me.vertices if ((mw @ v.co) - c).length < 0.045]
    top = max(v.z for v in near)
    GEO['hand'] = (hp, ht, top)
    log('handL head', hp, 'tail', ht, 'top z', top, 'n', len(near))

# ------------------------------------------------------------------ materials
def mat_skin():
    m = bpy.data.materials['MAT-rain.body']; nt = m.node_tree
    tex = nt.nodes['Image Texture.002']; bsdf = nt.nodes['Principled BSDF']
    bw = N(nt, 'ShaderNodeRGBToBW'); L(nt, tex.outputs['Color'], bw.inputs[0])
    fac = mth(nt, 'POWER', mth(nt, 'DIVIDE', bw.outputs[0], 0.151), 0.42)
    pale = (0.80, 0.50, 0.40, 1)
    base = mixrgb(nt, 1.0, pale, (1, 1, 1, 1), 'MULTIPLY')
    L(nt, fac, base.node.inputs[7])
    # hue memory: keep a bit of the texture's redness (lips/cheeks)
    hs = N(nt, 'ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.8; hs.inputs['Value'].default_value = 3.0
    L(nt, tex.outputs['Color'], hs.inputs['Color'])
    base = mixrgb(nt, 0.12, base, hs.outputs[0])
    # lips: slightly pink via rest coords (head attribute), soft blob around mouth
    # scar (viewer-right brow = character left = +X): light pinkish line
    x0, x1, bz = GEO['brow_scar']
    sm, _ = seg_mask(nt, 'rp_head', (x0, bz + 0.020), (x1, bz - 0.016), 0.0009, 0.0024)
    base = mixrgb(nt, mth(nt, 'MULTIPLY', sm, 0.75), base, (0.93, 0.60, 0.58, 1))
    # tattoo (back of left hand) — decal projected along Z in rest space
    hp, ht, top = GEO['hand']
    at = N(nt, 'ShaderNodeAttribute', attribute_name='rp_body')
    sep = N(nt, 'ShaderNodeSeparateXYZ'); L(nt, at.outputs['Vector'], sep.inputs[0])
    size = float(E('TATSIZE', '0.040'))
    cx = hp.x + (ht.x - hp.x) * 0.38; cy = hp.y + (ht.y - hp.y) * 0.38 + 0.004
    # u along fingers (x), v across (y); image up = toward thumb side (-y)
    u = mth(nt, 'ADD', mth(nt, 'DIVIDE', mth(nt, 'SUBTRACT', sep.outputs['X'], cx), size), 0.5)
    v = mth(nt, 'ADD', mth(nt, 'DIVIDE', mth(nt, 'SUBTRACT', cy, sep.outputs['Y']), size), 0.5)
    cmb = N(nt, 'ShaderNodeCombineXYZ'); L(nt, v, cmb.inputs['X']); L(nt, u, cmb.inputs['Y'])
    ti = N(nt, 'ShaderNodeTexImage', extension='CLIP', interpolation='Cubic')
    ti.image = bpy.data.images.load(os.path.join(HERE, 'tattoo_cs.png')); ti.image.colorspace_settings.name = 'Non-Color'
    L(nt, cmb.outputs[0], ti.inputs['Vector'])
    upper = mth(nt, 'GREATER_THAN', sep.outputs['Z'], top - 0.012)
    tm = mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', ti.outputs['Alpha'], upper), float(E('TATOP', '0.8')))
    base = mixrgb(nt, tm, base, (0.06, 0.07, 0.10, 1))
    L(nt, base, bsdf.inputs['Base Color'])
    try:
        bsdf.inputs['Subsurface Weight'].default_value = 0.35
        bsdf.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2)
    except Exception as e: log('sss', e)
    # roughness slightly higher (soft illustrated skin)
    rr = nt.nodes['Image Texture.003']
    for l in list(nt.links):
        if l.to_node == bsdf and l.to_socket.name == 'Roughness': nt.links.remove(l)
    rmap = mth(nt, 'ADD', mth(nt, 'MULTIPLY', rr.outputs['Color'], 0.5), 0.3)
    L(nt, rmap, bsdf.inputs['Roughness'])

def mat_brows():
    m = bpy.data.materials['MAT-rain.eyebrows']; nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    for l in list(nt.links):
        if l.to_node == bsdf and l.to_socket.name == 'Base Color': nt.links.remove(l)
    bsdf.inputs['Base Color'].default_value = (0.012, 0.010, 0.010, 1)
    x0, x1, bz = GEO['brow_scar']
    sm, _ = seg_mask(nt, 'rp_brow', (x0, bz + 0.030), (x1, bz - 0.026), 0.0014, 0.0026)
    L(nt, mth(nt, 'SUBTRACT', 1.0, sm), bsdf.inputs['Alpha'])
    m.blend_method = 'HASHED' if hasattr(m, 'blend_method') else None

def mat_eyes():
    m = bpy.data.materials['MAT-rain.eyes']; nt = m.node_tree
    mix = nt.nodes['Mix']; rr = nt.nodes['Reroute.003']
    hs = N(nt, 'ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.10; hs.inputs['Value'].default_value = 0.95
    L(nt, mix.outputs['Result'], hs.inputs['Color']); L(nt, hs.outputs['Color'], rr.inputs[0])

def mat_top():
    m = bpy.data.materials['MAT-rain.top']; nt = m.node_tree
    cr = nt.nodes['ColorRamp'].color_ramp
    for i, el in enumerate(cr.elements): el.color = (0.010 + 0.006 * i, 0.010 + 0.006 * i, 0.012 + 0.006 * i, 1)
    try:
        b = nt.nodes['Principled BSDF']; b.inputs['Sheen Weight'].default_value = 0.2; b.inputs['Sheen Tint'].default_value = (0.6, 0.6, 0.65, 1)
    except Exception as e: log('top', e)

def mat_hair():
    m = bpy.data.materials.new('MAT-girl.hair'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = N(nt, 'ShaderNodeOutputMaterial'); b = N(nt, 'ShaderNodeBsdfPrincipled')
    L(nt, b.outputs[0], out.inputs[0])
    hv = N(nt, 'ShaderNodeAttribute', attribute_name='hv', attribute_type='GEOMETRY')
    st = N(nt, 'ShaderNodeAttribute', attribute_name='streak', attribute_type='GEOMETRY')
    uv = N(nt, 'ShaderNodeUVMap', uv_map='UVMap')
    sep = N(nt, 'ShaderNodeSeparateXYZ'); L(nt, uv.outputs[0], sep.inputs[0])
    # fine strand lines across the ribbon width
    wv = N(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='X')
    wv.inputs['Scale'].default_value = 9.0; wv.inputs['Distortion'].default_value = 3.0; wv.inputs['Detail'].default_value = 2.0
    us = N(nt, 'ShaderNodeAttribute', attribute_name='us', attribute_type='GEOMETRY')
    sc = N(nt, 'ShaderNodeCombineXYZ'); L(nt, mth(nt, 'MULTIPLY', sep.outputs['X'], us.outputs['Fac']), sc.inputs['X'])
    L(nt, mth(nt, 'MULTIPLY', sep.outputs['Y'], 0.05), sc.inputs['Y'])
    L(nt, mth(nt, 'ADD', mth(nt, 'MULTIPLY', hv.outputs['Fac'], 13.0), 0.0), sc.inputs['Z'])
    L(nt, sc.outputs[0], wv.inputs['Vector'])
    bump = N(nt, 'ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.4; bump.inputs['Distance'].default_value = 0.0004
    L(nt, wv.outputs['Fac'], bump.inputs['Height']); L(nt, bump.outputs[0], b.inputs['Normal'])
    dark = mixrgb(nt, hv.outputs['Fac'], (0.005, 0.005, 0.0055, 1), (0.026, 0.024, 0.025, 1))
    white = (0.62, 0.62, 0.64, 1)
    col = mixrgb(nt, st.outputs['Fac'], dark, white)
    L(nt, col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.46
    tg = N(nt, 'ShaderNodeTangent', direction_type='UV_MAP', uv_map='UVMap')
    try:
        b.inputs['Anisotropic'].default_value = 0.6
        L(nt, tg.outputs[0], b.inputs['Tangent'])
        b.inputs['Specular IOR Level'].default_value = 0.3
    except Exception as e: log('hair', e)
    return m

# ------------------------------------------------------------------ BVH helpers
def bvh_of(names):
    dg = bpy.context.evaluated_depsgraph_get()
    verts = []; polys = []
    for n in names:
        o = O(n).evaluated_get(dg); me = o.to_mesh(); mw = o.matrix_world
        off = len(verts)
        verts += [mw @ v.co for v in me.vertices]
        polys += [[i + off for i in p.vertices] for p in me.polygons]
        o.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)

def last_hit(bvh, origin, d, maxd=1.0):
    """distance of the outermost surface along ray"""
    best = None; o = origin.copy(); travelled = 0.0
    for _ in range(12):
        loc, nrm, idx, dist = bvh.ray_cast(o, d, maxd - travelled)
        if loc is None: break
        travelled += dist + 1e-4; best = travelled; o = loc + d * 1e-4
    return best

# ------------------------------------------------------------------ hair
def build_hair(mat):
    upd()
    skull = bvh_of(['GEO-rain-hair_main', 'GEO-rain-head'])
    body = bvh_of(['GEO-rain-head', 'GEO-rain-body', 'GEO-rain-top', 'GEO-rain-hair_main'])
    AY = -0.02; ZC = 1.475
    verts = []; faces = []; uvs = []; hvs = []; strk = []; wts = []; uss = []

    def path(side, y, off, a0, zend, a_start=None):
        pts = []; nA = 16
        for k in range(nA + 1):
            al = a0 + (math_rad(84) - a0) * (k / nA) ** 1.1
            d = Vector((side * math.sin(al), 0, math.cos(al)))
            sw = max(0.0, min(1.0, al / math_rad(84))) ** 1.5
            ya = y + (max(y, -0.100) - y) * sw
            c = Vector((0, ya, ZC))
            r = last_hit(skull, c, d, 0.4)
            if r is None: continue
            pts.append(c + d * (r + off))
        if len(pts) < 4: return None
        cs = [Vector((0, q.y, ZC)) for q in pts]
        rs = [(q - c).length for q, c in zip(pts, cs)]; ds = [(q - c).normalized() for q, c in zip(pts, cs)]
        rd = [max(rs[max(0, k - 1):k + 2]) for k in range(len(rs))]
        for _ in range(3): rd = [sum(rd[max(0, k - 2):k + 3]) / len(rd[max(0, k - 2):k + 3]) for k in range(len(rd))]
        rd = [max(x, r0 - 0.001) for x, r0 in zip(rd, rs)]
        pts = [c + dd * x for c, dd, x in zip(cs, ds, rd)]
        p = pts[-1].copy()
        dxy = Vector((p.x, p.y - AY, 0)); rad = dxy.length; dxy.normalize()
        z = p.z
        while z > zend:
            z -= 0.012
            h = last_hit(body, Vector((0, AY, z)), dxy, 0.6)
            if h is not None: rad = max(rad, h + off + 0.004)
            rad += 0.0007
            pts.append(Vector((0, AY, z)) + dxy * rad)
        return pts

    def resample(pts, M):
        L = [0.0]
        for a, b in zip(pts, pts[1:]): L.append(L[-1] + (b - a).length)
        out = []; k = 0
        for i in range(M):
            s = L[-1] * i / (M - 1)
            while k < len(L) - 2 and L[k + 1] < s: k += 1
            t = (s - L[k]) / max(1e-9, L[k + 1] - L[k])
            out.append(pts[k].lerp(pts[k + 1], t))
        return out

    def push_vert(p, uv, hv, st, us):
        verts.append(p); uvs.append(uv); hvs.append(hv); strk.append(st); uss.append(us); wts.append(p.z)

    # ---- continuous sheets (smooth top, no stacked edges)
    NSH = int(E('SHEET_ROWS', '56')); M = 46
    y_front, y_back = -0.145, 0.118
    for side in (-1, 1):
        for layer, off in ((0, 0.004), (1, 0.0095)):
            rows = []
            for j in range(NSH + 1):
                u = j / NSH
                y = y_front + (y_back - y_front) * u
                zend = 1.228 + 0.03 * (1 - abs(u - 0.45)) + random.uniform(-0.028, 0.012) + (0.012 if layer == 1 else 0.0)
                pts = path(side, y, off, -0.022 + 0.01 * layer, zend)
                if pts is None: continue
                rows.append((u, resample(pts, M)))
            base = len(verts)
            for r, (u, pts) in enumerate(rows):
                rh = random.random()
                st = 1.0 if (side == -1 and layer == 1 and 0.058 <= u <= 0.088) else 0.0
                for i, p in enumerate(pts): push_vert(p, (u, i / (M - 1)), rh, st, 28.0)
            for r in range(len(rows) - 1):
                for i in range(M - 1):
                    a = base + r * M + i
                    faces.append((a, a + 1, a + M + 1, a + M))
    # ---- loose clumps over the hanging part (break the silhouette, pointy tips)
    def ribbon(pts, width, hv, streak):
        n = len(pts); base = len(verts)
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            nr = (p - Vector((0, AY, min(p.z, ZC)))); nr = nr.normalized() if nr.length > 1e-6 else Vector((0, 0, 1))
            side = t.cross(nr).normalized()
            v = i / (n - 1)
            w = width * min(1.0, v / 0.25) * (1.0 if v < 0.6 else max(0.05, 1 - (v - 0.6) / 0.4) ** 0.8)
            bulge = nr * (0.0018 * width / 0.02)
            for k, s in enumerate((-0.5, 0.0, 0.5)):
                push_vert(p + side * (s * w) + (bulge if s == 0 else Vector()), (k / 2, v), hv, streak, 1.0)
        for i in range(n - 1):
            for k in range(2):
                a = base + i * 3 + k
                faces.append((a, a + 1, a + 4, a + 3))
    NCL = int(E('CLUMPS', '26'))
    for side in (-1, 1):
        for j in range(NCL):
            u = (j + random.uniform(0.1, 0.9)) / NCL
            y = y_front + (y_back - y_front) * u
            zend = 1.212 + 0.03 * (1 - abs(u - 0.45)) + random.uniform(-0.03, 0.015)
            pts = path(side, y, 0.0135 + random.uniform(0, 0.003), 0.0, zend)
            if pts is None: continue
            # keep only from the side of the head downward (top stays the clean sheet)
            k0 = next((i for i, q in enumerate(pts) if q.z < 1.50), None)
            if k0 is None or len(pts) - k0 < 5: continue
            pts = pts[k0:]
            ribbon(pts, 0.012 + 0.008 * random.random(), random.random(), 0.0)
    me = bpy.data.meshes.new('GEO-girl-hair')
    me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    uvl = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        for li in poly.loop_indices:
            uvl.data[li].uv = uvs[me.loops[li].vertex_index]
    a = me.attributes.new('hv', 'FLOAT', 'POINT'); a.data.foreach_set('value', hvs)
    a = me.attributes.new('streak', 'FLOAT', 'POINT'); a.data.foreach_set('value', strk)
    a = me.attributes.new('us', 'FLOAT', 'POINT'); a.data.foreach_set('value', uss)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new('GEO-girl-hair', me)
    O('GEO-rain-hair_main').users_collection[0].objects.link(ob)
    # skin to head / neck / chest
    gH = ob.vertex_groups.new(name='DEF-Head'); gN = ob.vertex_groups.new(name='DEF-Neck'); gC = ob.vertex_groups.new(name='DEF-Spine3')
    for i, z in enumerate(wts):
        if z >= 1.41: gH.add([i], 1.0, 'REPLACE'); continue
        t = max(0.0, min(1.0, (1.41 - z) / 0.12))
        gH.add([i], 1 - t, 'REPLACE'); gC.add([i], t * 0.7, 'REPLACE'); gN.add([i], t * 0.3, 'REPLACE')
    ob.parent = R
    md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = R
    ss = ob.modifiers.new('Subsurf', 'SUBSURF'); ss.levels = 1; ss.render_levels = 2
    sol = ob.modifiers.new('Solid', 'SOLIDIFY'); sol.thickness = 0.0012; sol.offset = 0
    log('hair verts', len(verts), 'faces', len(faces))
    # hair_main: same material
    hm = O('GEO-rain-hair_main'); hm.data.materials[0] = mat
    return ob

def shape_face():
    sx = float(E('JAW', '0.92'))
    PB('LTC-Head_Bot').scale = (sx, 1, 1)
    es = float(E('EYESC', '1.0'))
    for s in 'LR': PB('MSTR-Eye.' + s).scale = (es, es, es)
    for k in O('GEO-rain-eyes').data.shape_keys.key_blocks:
        if k.name.startswith('Dilate_In'): k.value = float(E('DILATE', '1.0'))
    upd()

def curl_fingers():
    PB('Properties_IKFK')['ik_fingers_left'] = 0.0; PB('Properties_IKFK')['ik_fingers_right'] = 0.0
    c = float(E('CURL', '0.22'))
    for s in 'LR':
        for f, k in (('Index', 0.6), ('Middle', 0.8), ('Ring', 1.0), ('Pinky', 1.2)):
            for j in (1, 2, 3):
                pb = PB('FK-%s%d.%s' % (f, j, s)); pb.rotation_mode = 'XYZ'
                pb.rotation_euler = (c * k * (0.6 if j == 1 else 1.0), 0, 0)
        PB('FK-Thumb2.' + s).rotation_mode = 'XYZ'; PB('FK-Thumb2.' + s).rotation_euler = (c * 0.5, 0, 0)
    upd()

def math_rad(d): return d * math.pi / 180

# ------------------------------------------------------------------ pose helpers
def set_world(pbn, loc=None, rot=None):
    """rot: 3x3 world rotation delta applied to the REST orientation"""
    pb = PB(pbn); restm = R.matrix_world @ pb.bone.matrix_local
    r3 = restm.to_3x3()
    if rot is not None: r3 = rot @ r3
    t = loc if loc is not None else restm.translation
    M = Matrix.Translation(t) @ r3.to_4x4()
    pb.matrix = R.matrix_world.inverted() @ M
    upd()

def frame_rot(f_rest, b_rest, f_new, b_new):
    """rotation mapping rest (fingers f, back b) to new (fingers, back)"""
    def fr(f, b):
        f = Vector(f).normalized(); b = Vector(b); b = (b - f * b.dot(f)).normalized()
        return Matrix((f, b.cross(f), b)).transposed()
    return fr(f_new, b_new) @ fr(f_rest, b_rest).inverted()

HAND_DOWN_L = (Vector((0.175, 0.01, 0.865)), frame_rot((1, 0, 0), (0, 0, 1), (0.05, 0.05, -1), (1, 0.1, 0)))
HAND_DOWN_R = (Vector((-0.175, 0.01, 0.865)), frame_rot((-1, 0, 0), (0, 0, 1), (-0.05, 0.05, -1), (-1, 0.1, 0)))
HAND_UP_L = (Vector((0.145, -0.235, 1.185)), frame_rot((1, 0, 0), (0, 0, 1), (-0.22, -0.10, 1), (0.22, -1, 0.0)))
POLE_DOWN_L = Vector((0.26, 0.45, 1.0)); POLE_DOWN_R = Vector((-0.26, 0.45, 1.0))
POLE_UP_L = Vector((0.50, 0.15, 0.70))

def key(pbn, what):
    pb = PB(pbn)
    for w in what: pb.keyframe_insert(w)

HSC = tuple(float(x) for x in E('HANDSC', '0.82,0.9,0.82').split(','))
def pose_hand(side, loc, rot, pole, f=None):
    set_world('IK-Hand_Parent.' + side, loc, rot)
    PB('IK-Hand_Parent.' + side).scale = HSC
    set_world('IK-Pole-Forearm.' + side, pole, None)
    if f is not None:
        key('IK-Hand_Parent.' + side, ['location', 'rotation_quaternion' if PB('IK-Hand_Parent.' + side).rotation_mode == 'QUATERNION' else 'rotation_euler'])
        key('IK-Pole-Forearm.' + side, ['location'])

def rk(pb):
    return 'rotation_quaternion' if pb.rotation_mode == 'QUATERNION' else 'rotation_euler'

# face controls (calibrated values in env overridable)
LID = float(E('LID', '0.55'))
LIDLOW = float(E('LIDLOW', '-0.3'))       # tired upper-lid rotation (rad around local X)
LIDBLINK = float(E('LIDBLINK', '1.1'))
def face(f, lid=0.0, brow=0.0, smile=0.0, lidL=None):
    for s in 'LR':
        pb = PB('ACT-Eyelid_Upper.' + s); pb.rotation_euler = (min(lid, 0.69), 0, 0)
        pb.location = (0, -max(0.0, lid - 0.69) / 0.41 * float(E('BLINKY', '0.042')), 0)
        pb.keyframe_insert('rotation_euler', frame=f); pb.keyframe_insert('location', frame=f)
        pb = PB('ACT-Eyelid_Lower.' + s); pb.rotation_euler = (LIDLOW * (1 - min(1, lid / max(LID, 1e-3)) * 0) if lid <= LID else LIDLOW * 0.3, 0, 0)
        pb.keyframe_insert('rotation_euler', frame=f)
        pb = PB('MSTR-Eyebrow.' + s); pb.location = (0, brow + (0.0008 if s == 'L' else 0), 0)
        pb.keyframe_insert('location', frame=f)
        pb = PB('ACT-Lips_Corner.' + s); pb.location = (0, smile, smile * 0.4)
        pb.keyframe_insert('location', frame=f)

def head(f, yaw, pitch=0.0, roll=0.0):
    for n, w in (('FK-Neck', 0.4), ('FK-Head', 0.6)):
        pb = PB(n); pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (pitch * w, yaw * w, roll * w)
        pb.keyframe_insert('rotation_euler', frame=f)

def animate():
    SC.frame_start = 1; SC.frame_end = int(E('NF', '96')); SC.render.fps = 24
    # arms
    for f in (1, 30):
        SC.frame_set(f); pose_hand('L', *HAND_DOWN_L, POLE_DOWN_L, f); pose_hand('R', *HAND_DOWN_R, POLE_DOWN_R, f)
    SC.frame_set(96); pose_hand('R', *HAND_DOWN_R, POLE_DOWN_R, 96)
    mid = (HAND_DOWN_L[0].lerp(HAND_UP_L[0], 0.55) + Vector((0.07, -0.06, 0.0)))
    SC.frame_set(46)
    pose_hand('L', mid, HAND_DOWN_L[1].to_quaternion().slerp(HAND_UP_L[1].to_quaternion(), 0.55).to_matrix(), POLE_DOWN_L.lerp(POLE_UP_L, 0.6), 46)
    SC.frame_set(60); pose_hand('L', *HAND_UP_L, POLE_UP_L, 60)
    up2 = HAND_UP_L[0] + Vector((-0.004, -0.006, 0.010))
    SC.frame_set(96); pose_hand('L', up2, Matrix.Rotation(math_rad(-7), 3, 'Y') @ HAND_UP_L[1], POLE_UP_L, 96)
    # head turn toward camera
    Y0 = math_rad(float(E('YAW0', '-32')))
    head(1, Y0, math_rad(4), math_rad(-3)); head(8, Y0 * 0.96, math_rad(4), math_rad(-3))
    head(34, math_rad(1.5), math_rad(-1.5), math_rad(1)); head(40, 0.0, math_rad(-1), 0)
    head(70, math_rad(-1.5), math_rad(-2), math_rad(3)); head(96, math_rad(-1), math_rad(-1), math_rad(2))
    # face: tired -> blink -> brows lift -> slight smile
    face(1, LID); face(40, LID)
    face(43, LIDBLINK); face(45, LIDBLINK); face(49, LID * 0.6)
    face(54, LID * 0.25, 0.006, 0.0); face(64, LID * 0.25, 0.006, 0.0045)
    face(80, LID * 0.45, 0.0028, 0.0075); face(96, LID * 0.5, 0.0024, 0.0078)
    # breathing + sway
    ch = PB('MSTR-Chest_Parent'); pv = PB('MSTR-Pelvis_Parent')
    for f in range(1, 97, 6):
        ph = (f - 1) / 24 * 2 * math.pi / 2.6
        ch.location = (0, 0, 0); ch.rotation_mode = 'XYZ'
        ch.rotation_euler = (math_rad(1.0) * math.sin(ph), 0, math_rad(0.8) * math.sin(ph * 0.5))
        ch.scale = (1, 1 + 0.012 * math.sin(ph), 1)
        ch.keyframe_insert('rotation_euler', frame=f); ch.keyframe_insert('scale', frame=f)
        pv.location = (0.004 * math.sin(ph * 0.5 + 0.7), 0, 0); pv.keyframe_insert('location', frame=f)
    for a in [R.animation_data.action]:
        for fc in a.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'
                kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
            fc.update()

# ------------------------------------------------------------------ lights / world / camera
def lights():
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA'): bpy.data.objects.remove(o)
    def area(name, loc, tgt, power, color, size, shape='DISK'):
        ld = bpy.data.lights.new(name, 'AREA'); ld.energy = power; ld.color = color; ld.size = size; ld.shape = shape
        o = bpy.data.objects.new(name, ld); SC.collection.objects.link(o); o.location = loc
        d = Vector(tgt) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return o
    H = (0, -0.03, 1.45)
    area('key', (-0.85, -1.25, 2.05), H, float(E('KEY', '42')), (1.0, 0.95, 0.90), 1.3)
    area('fill', (1.1, -1.0, 1.35), H, float(E('FILL', '6')), (0.85, 0.9, 1.0), 1.5)
    area('rimL', (0.75, 0.75, 1.75), (0, -0.05, 1.40), float(E('RIM', '24')), (1.0, 0.06, 0.035), 0.6)
    area('rimR', (-0.75, 0.75, 1.65), (0, -0.05, 1.35), float(E('RIM', '24')) * 0.8, (1.0, 0.06, 0.035), 0.6)
    area('top', (0.0, 0.25, 2.4), H, 7, (1, 1, 1), 1.0)
    # backdrop glow
    pl = bpy.data.lights.new('glow', 'POINT'); pl.energy = float(E('GLOW', '0')); pl.color = (1.0, 0.12, 0.06); pl.shadow_soft_size = 0.3
    o = bpy.data.objects.new('glow', pl); SC.collection.objects.link(o); o.location = (0, 0.55, 1.30)
    # backdrop
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 1.15, 1.4), rotation=(math.pi / 2, 0, 0))
    bd = bpy.context.active_object; bd.name = 'backdrop'
    m = bpy.data.materials.new('backdrop'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.007, 0.0075, 0.009, 1); b.inputs['Roughness'].default_value = 0.9
    bd.data.materials.append(m)
    w = SC.world or bpy.data.worlds.new('W'); SC.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.004, 0.0045, 0.0055, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 1.0

CAMS = {
    'front': dict(lens=85, tgt=(0, -0.04, 1.475), dist=1.32, h=0.0),
    'mid': dict(lens=85, tgt=(0, -0.04, 1.37), dist=1.72, h=0.03),
}
def camera(name, frame=None):
    if name == 'hand':
        upd(); m = R.matrix_world @ PB('DEF-Hand.L').matrix; t = m.translation + m.col[1].to_3d() * 0.04
        CAMS['hand'] = dict(lens=85, tgt=tuple(t), dist=0.6, h=0.0)
    c = CAMS[name]
    cd = bpy.data.cameras.new('cam'); cd.lens = c['lens']; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24 * 16 / 9 * 0.75
    o = bpy.data.objects.new('cam_' + name, cd); SC.collection.objects.link(o)
    tgt = Vector(c['tgt']); o.location = tgt + Vector((0.0, -c['dist'], c['h']))
    o.rotation_euler = (tgt - o.location).to_track_quat('-Z', 'Y').to_euler()
    cd.dof.use_dof = True; cd.dof.focus_distance = c['dist'] - (0.0 if name == 'hand' else 0.12); cd.dof.aperture_fstop = 2.8
    return o

def anim_camera():
    o = camera('mid'); o.name = 'cam_anim'
    tgt = Vector(CAMS['mid']['tgt'])
    for f, d, dz in ((1, 1.86, 0.01), (96, 1.66, 0.0)):
        o.location = tgt + Vector((0.02 if f == 1 else 0.0, -d, CAMS['mid']['h'] + dz)); o.keyframe_insert('location', frame=f)
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'
    return o

def render_settings():
    SC.render.engine = 'CYCLES'
    cy = SC.cycles
    cy.samples = int(E('SAMP', '48')); cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
    cy.use_denoising = E('DENOISE', '1') == '1'
    if cy.use_denoising:
        cy.denoiser = 'OPENIMAGEDENOISE'
        try: cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        except Exception: pass
    cy.max_bounces = 6; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 6; cy.transparent_max_bounces = 8
    cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.blur_glossy = 1.0
    SC.render.resolution_x = int(E('RX', '720')); SC.render.resolution_y = int(E('RY', '1280')); SC.render.resolution_percentage = 100
    SC.render.film_transparent = False
    SC.view_settings.view_transform = 'AgX'
    try: SC.view_settings.look = E('LOOK', 'AgX - Medium High Contrast')
    except Exception as e: log('look', e)
    SC.view_settings.exposure = float(E('EXPO', '0.0'))
    SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_depth = '8'
    try: SC.render.use_persistent_data = True
    except Exception: pass

# ------------------------------------------------------------------ main
def build():
    t0 = time.time()
    setup_props()
    # rest-space attributes BEFORE posing
    apply_mirror('GEO-rain-eyebrows')
    store_rest('GEO-rain-eyebrows', 'rp_brow'); store_rest('GEO-rain-head', 'rp_head'); store_rest('GEO-rain-body', 'rp_body')
    gather()
    bx0, bx1, bz = GEO['browL']
    sx = bx0 + (bx1 - bx0) * float(E('SCARPOS', '0.58'))
    GEO['brow_scar'] = (sx + 0.004, sx - 0.006, bz)
    mat_skin(); mat_brows(); mat_eyes(); mat_top(); hm = mat_hair()
    # arms down for hair collision
    SC.frame_set(1)
    pose_hand('L', *HAND_DOWN_L, POLE_DOWN_L); pose_hand('R', *HAND_DOWN_R, POLE_DOWN_R)
    shape_face(); curl_fingers()
    build_hair(hm)
    animate()
    lights(); render_settings()
    log('build s', round(time.time() - t0, 1))

def items():
    spec = E('ITEMS', 'still_front,still_mid'); out = []
    for p in spec.split(','):
        p = p.strip()
        if not p: continue
        if p[0].isdigit() and '-' in p:
            a, b = p.split('-'); out += [str(x) for x in range(int(a), int(b) + 1)]
        else: out.append(p)
    return out

def main():
    build()
    od = E('OUTDIR', '/tmp/rain/out'); os.makedirs(od, exist_ok=True)
    if E('SAVE'): bpy.ops.wm.save_as_mainfile(filepath=E('SAVE'), copy=True)
    cams = {}
    for it in items():
        t = time.time()
        if it.startswith('still_'):
            nm = it[6:]; fr = int(E('STILLF', '96'))
            SC.frame_set(fr)
            SC.camera = cams.setdefault(nm, camera(nm))
            SC.render.filepath = os.path.join(od, it + '.png')
        elif it.isdigit():
            SC.camera = cams.setdefault('anim', anim_camera())
            SC.frame_set(int(it)); SC.render.filepath = os.path.join(od, 'f_%04d.png' % int(it))
        else: continue
        bpy.ops.render.render(write_still=True)
        print('FRAME', it, 'sec', round(time.time() - t, 2), flush=True)
    print('DONE', flush=True)

if __name__ == '__main__' or True:
    main()
