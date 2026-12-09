# zfull.py — the full 3:00 film (frame ids 10000 + film frame). exec'd inside pov_render.py (shares its globals).
# Script order exactly as script_verbatim.md; timings in film seconds (T). Dialogue placement: audio/timeline.py (mouth.json).
import json as _json
MOUTH = _json.load(open(os.path.join(HERE, 'mouth.json')))
from zshots import FSHOTS as _FS
FSHOTS_UNUSED = [  # name, first film frame, last+1
    ('F01b', 72, 120), ('F01c', 120, 240), ('F01d', 240, 384), ('F01e', 384, 480),
    ('F02a', 480, 720), ('F02b', 720, 864), ('F02c', 864, 1032), ('F02d', 1032, 1200),
    ('F03a', 1200, 1392), ('F03b', 1392, 1632), ('F03c', 1632, 1872), ('F03d', 1872, 2040),
    ('F04a', 2040, 2232), ('F04b', 2232, 2520), ('F04c', 2520, 2712), ('F04d', 2712, 2880),
    ('F05a', 2880, 3168), ('F05b', 3168, 3360), ('F05c', 3360, 3600), ('F05d', 3600, 3691), ('F05e', 3691, 3778),
    ('F06a', 3778, 4080), ('F06b', 4080, 4248)]
FSHOTS = _FS
def fshot_of(ff):
    for n, a, b in FSHOTS:
        if a <= ff < b: return n
    return None
ss = M.ss
def TK(keys):
    """keys: list of (T, dict) -> dict of PCHIP tracks; returns callable T -> dict"""
    tr = M.tracks_from(keys)
    return lambda T: {k: float(v(T)) for k, v in tr.items()}
_hn = [M.Noise(701 + k) for k in range(8)]
def hh(T, amp):
    """human-eye handheld offsets (yaw, pitch, roll deg; pos m): slow drift + small wobble"""
    dy = amp * (0.9 * M.fbm(_hn[0], T, 0.22) + 0.25 * M.fbm(_hn[1], T, 1.1))
    dp = amp * (0.7 * M.fbm(_hn[2], T, 0.2) + 0.2 * M.fbm(_hn[3], T, 1.3) + 0.22 * math.sin(2 * math.pi * 0.27 * T))
    dr = amp * (0.45 * M.fbm(_hn[4], T, 0.15) + 0.1 * M.fbm(_hn[5], T, 0.9))
    dz = 0.005 * amp * math.sin(2 * math.pi * 0.27 * T)
    return dy, dp, dr, Vector((0.004 * amp * M.fbm(_hn[6], T, 0.3), 0.004 * amp * M.fbm(_hn[7], T, 0.3), dz))
def runbob(T, k, f=2.5):
    """running / walking head bob (k 0..1)"""
    ph = 2 * math.pi * f * T
    return (1.4 * k * math.sin(ph / 2), 0.9 * k * math.sin(ph), 0.8 * k * math.sin(ph / 2 + 0.6), Vector((0, 0, 0.032 * k * (abs(math.sin(ph / 2)) - 0.6))))
def look_at(pos, tgt):
    d = Vector(tgt) - Vector(pos); yaw = math.degrees(math.atan2(-d.x, d.y)); pitch = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
    return yaw, pitch
def blend_yaw(y0, y1, w):
    d = (y1 - y0 + 180) % 360 - 180; return y0 + d * w
def cam_set(T, pos, yaw, pitch, amp=1.0, run=0.0, lens=24.0, roll=0.0, runf=2.5):
    dy, dp, dr, dpos = hh(T, amp)
    if run:
        a, b, c, d = runbob(T, run, runf); dy += a; dp += b; dr += c; dpos = dpos + d
    p = Vector(pos) + dpos
    R = Matrix.Rotation(math.radians(yaw + dy), 4, 'Z') @ Matrix.Rotation(math.radians(90 + pitch + dp), 4, 'X') @ Matrix.Rotation(math.radians(roll + dr), 4, 'Z')
    CAM.matrix_world = Matrix.Translation(p) @ R; CAM_D.lens = lens
    return CAM.matrix_world.copy()
def arms_pov(T, tref, pos, yaw, pitch, arms=('R', 'L'), drop=0.0, yaw_off=0.0, amp=1.0, run=0.0, lens=24.0):
    dy, dp, dr, dpos = hh(T, amp)
    if run:
        a, b, c, d = runbob(T, run); dy += a; dp += b; dpos = dpos + d
    W = W_for(tref, tuple(Vector(pos) + dpos), yaw + dy, pitch + dp)
    palms, Cm = pose_pov(tref, W, arms=arms, drop=drop, yaw_off=yaw_off); CAM_D.lens = lens
    return Cm
def no_arms(tref=28.2):
    W = W_for(tref, (0, 0, -50), 0, 0); pose_pov(tref, W, arms=())

# ------------------------------------------------------------------ lights over the film
FLUO_Y = [2.2, -0.2, -2.6, -5.0, -7.4, -9.8, -12.2]
T_DIE = 79.75
DIE_ORDER = sorted(range(7), key=lambda i: abs(FLUO_Y[i] + 5.2))
FLICK_EV = [(66.0, 5, 3, 0.15), (66.21, 5, 2, 0.3), (113.45, 7, 3, 0.1), (125.0, 9, 2, 0.45), (147.42, 8, 3, 0.0), (147.6, 8, 2, 0.0)]
def fluo_levels(T):
    r = np.random.RandomState(int(T * 24) + 77)
    lv = []
    for i in range(11):
        v = 0.975 + 0.025 * r.rand()          # soft hum, no visible flicker
        if i == 6: v *= 0.6
        if i < 7 and T >= T_DIE:
            td = T_DIE + 0.12 * DIE_ORDER.index(i)
            if T >= td + 0.09: v = 0.0
            elif T >= td: v = 1.7               # surge, then dead
        if i >= 7 and 145.5 <= T < 147.42: v = 0.0
        if i >= 7 and T >= 147.42: v *= 0.85
        for (te, idx, nfr, lvl) in FLICK_EV:
            if idx == i and te <= T < te + nfr / 24.0: v = lvl * v if lvl else 0.0
        lv.append(v)
    return lv
def red_level(T):
    if T < T_DIE + 1.15: return 0.0
    if 145.5 <= T < 147.3: return 0.0
    return 0.85
def film_lights(T, bedroom=False):
    set_fluo(fluo_levels(T)); set_red(red_level(T))
    for (e, L_, E) in FLUO: L_.data.color = FLUO_COL
    set_bedroom_lights(bedroom); set_street(bedroom); hide_bedroom_props(not bedroom)
    for o in CITY: o.hide_render = True
    for o in bpy.data.objects:
        if o.name.startswith('rain'): o.hide_render = True
    g = bpy.data.objects.get('glass')
    if g: g.hide_render = True                  # window glass gone (broken / open): no rain on the window
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.004, 0.006, 0.009, 1) if not bedroom else (0.02, 0.025, 0.04, 1)
def lamp_level(T):
    if T < 26.4: return 0.85
    if 26.45 <= T < 26.56: return 0.35
    return 0.0

# ------------------------------------------------------------------ zombies: decayed look, blood, torn/stained clothes, cloudy eyes
ZSKIN = {'zA': (0.60, 0.66, 0.58), 'zB': (0.70, 0.70, 0.66), 'zC': (0.58, 0.62, 0.55)}
def _vcol(o, name, vals):
    a = o.data.color_attributes.get(name) or o.data.color_attributes.new(name, 'FLOAT_COLOR', 'POINT')
    arr = np.zeros((len(o.data.vertices), 4), np.float32); arr[:, 0] = vals; arr[:, 3] = 1
    a.data.foreach_set('color', arr.reshape(-1))
def _vnoise(V, seed, sc_):
    r = np.random.RandomState(seed); acc = np.zeros(len(V))
    for k in range(6):
        d = r.normal(size=3); d /= np.linalg.norm(d); acc += np.sin(V @ d * sc_ * (1 + k * 0.7) + r.uniform(0, 6.28)) / (1 + k * 0.5)
    return acc / 2.5
def _attr(nt, name):
    a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = name; return a.outputs['Fac']
def zlook(n, objs):
    rig = [o for o in objs if o.type == 'ARMATURE'][0]
    eyes = bpy.data.objects.get(n + '_Eyes')
    ec = Vector((0, -0.08, 1.6))
    if eyes:
        V = np.array([v.co[:] for v in eyes.data.vertices]); ec = Vector(V.mean(0))
    mouthp = np.array((ec.x, ec.y - 0.012, ec.z - 0.072))
    for o in objs:
        if o.type != 'MESH': continue
        V = np.array([v.co[:] for v in o.data.vertices])
        if o.name == n + '_Body':
            d = V - mouthp; dz = np.where(d[:, 2] > 0, d[:, 2] / 0.022, d[:, 2] / 0.09)
            m = np.exp(-((d[:, 0] / 0.03) ** 2 + dz ** 2)) * (V[:, 1] < ec.y + 0.04)
            m = np.clip(m * (0.75 + 0.5 * _vnoise(V, 3, 60)), 0, 1)
            m = np.maximum(m, np.clip(_vnoise(V, 9, 14) - 0.55, 0, 1) * 1.5 * (V[:, 2] < 1.0))   # smears on hands/arms
            _vcol(o, 'blood', m)
            for sl in o.material_slots:
                mt = sl.material
                if not mt or not mt.node_tree: continue
                nt = mt.node_tree; bs = next((x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'), None)
                if not bs or not bs.inputs['Base Color'].is_linked: continue
                src = bs.inputs['Base Color'].links[0].from_socket
                mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
                nt.links.new(src, mul.inputs[6]); mul.inputs[7].default_value = (*ZSKIN[n], 1)
                hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.45; hs.inputs['Value'].default_value = 0.9
                nt.links.new(mul.outputs[2], hs.inputs['Color'])
                nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 38.0; nz.inputs['Detail'].default_value = 8
                rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = 0.45; rp.color_ramp.elements[1].position = 0.75
                rp.color_ramp.elements[0].color = (1, 1, 1, 1); rp.color_ramp.elements[1].color = (0.55, 0.5, 0.52, 1)   # mottled bruise patches
                nt.links.new(nz.outputs['Fac'], rp.inputs[0])
                m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs[0].default_value = 1.0
                nt.links.new(hs.outputs[0], m2.inputs[6]); nt.links.new(rp.outputs[0], m2.inputs[7])
                bl = nt.nodes.new('ShaderNodeMix'); bl.data_type = 'RGBA'; nt.links.new(_attr(nt, 'blood'), bl.inputs[0])
                nt.links.new(m2.outputs[2], bl.inputs[6]); bl.inputs[7].default_value = (0.16, 0.012, 0.008, 1)
                nt.links.new(bl.outputs[2], bs.inputs['Base Color'])
                if 'Subsurface Weight' in bs.inputs: bs.inputs['Subsurface Weight'].default_value = min(bs.inputs['Subsurface Weight'].default_value, 0.05)
                rr = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(_attr(nt, 'blood'), rr.inputs[0]); rr.inputs[3].default_value = 0.6; rr.inputs[4].default_value = 0.18
                if not bs.inputs['Roughness'].is_linked: nt.links.new(rr.outputs[0], bs.inputs['Roughness'])
        elif o.name == n + '_Eyes':
            for sl in o.material_slots:
                nt = sl.material.node_tree; bs = next((x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'), None)
                if not bs: continue
                mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[0].default_value = 0.78; mx.inputs[7].default_value = (0.72, 0.76, 0.74, 1)
                if bs.inputs['Base Color'].is_linked: nt.links.new(bs.inputs['Base Color'].links[0].from_socket, mx.inputs[6])
                else: mx.inputs[6].default_value = bs.inputs['Base Color'].default_value
                nt.links.new(mx.outputs[2], bs.inputs['Base Color'])
        elif not o.name.endswith(('_Hair', '_Eyebrows', '_Eyelashes', '_Teeth', '_Tongue')):
            dirt = np.clip(_vnoise(V, 21 + len(o.name), 9) * 0.9 + 0.1, 0, 1)
            tear = (np.clip(_vnoise(V, 5 + len(o.name), 26) - 0.62, 0, 1) * 6).clip(0, 1)
            chest = np.exp(-(((V[:, 2] - (ec.z - 0.3)) / 0.16) ** 2 + ((V[:, 0]) / 0.12) ** 2)) * (V[:, 1] < 0.05)
            blood = np.clip(chest * (0.6 + 0.6 * _vnoise(V, 7, 30)) + np.clip(_vnoise(V, 13, 11) - 0.6, 0, 1) * 1.2, 0, 1)
            _vcol(o, 'dirt', dirt); _vcol(o, 'tear', tear); _vcol(o, 'cblood', blood)
            for sl in o.material_slots:
                mt = sl.material
                if not mt or not mt.node_tree: continue
                nt = mt.node_tree; bs = next((x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'), None)
                if not bs: continue
                if bs.inputs['Base Color'].is_linked: src = bs.inputs['Base Color'].links[0].from_socket
                else:
                    cc = nt.nodes.new('ShaderNodeRGB'); cc.outputs[0].default_value = bs.inputs['Base Color'].default_value; src = cc.outputs[0]
                a1 = nt.nodes.new('ShaderNodeMix'); a1.data_type = 'RGBA'; a1.blend_type = 'MULTIPLY'
                f1 = nt.nodes.new('ShaderNodeMath'); f1.operation = 'MULTIPLY'; nt.links.new(_attr(nt, 'dirt'), f1.inputs[0]); f1.inputs[1].default_value = 0.75
                nt.links.new(f1.outputs[0], a1.inputs[0]); nt.links.new(src, a1.inputs[6]); a1.inputs[7].default_value = (0.30, 0.25, 0.18, 1)
                a2 = nt.nodes.new('ShaderNodeMix'); a2.data_type = 'RGBA'; nt.links.new(_attr(nt, 'cblood'), a2.inputs[0])
                nt.links.new(a1.outputs[2], a2.inputs[6]); a2.inputs[7].default_value = (0.11, 0.01, 0.006, 1)
                a3 = nt.nodes.new('ShaderNodeMix'); a3.data_type = 'RGBA'; nt.links.new(_attr(nt, 'tear'), a3.inputs[0])
                nt.links.new(a2.outputs[2], a3.inputs[6]); a3.inputs[7].default_value = (0.012, 0.010, 0.009, 1)
                nt.links.new(a3.outputs[2], bs.inputs['Base Color'])
    print('SCENE ZLOOK', n, flush=True)

# ------------------------------------------------------------------ girl fixes (white tee instead of collar, slimmer jacket, forehead plaster, loose strand)
def girl_fix(objs):
    import bmesh
    rig = [o for o in objs if o.type == 'ARMATURE'][0]
    eyes = bpy.data.objects.get('girl_Eyes'); V = np.array([v.co[:] for v in eyes.data.vertices]); ec = V.mean(0)
    print('SCENE GIRL eyes rest', np.round(ec, 3), flush=True)
    for o in objs:
        if o.type != 'MESH': continue
        V = np.array([v.co[:] for v in o.data.vertices])
        print('SCENE GIRLMESH', o.name, len(V), np.round(V.min(0), 3), np.round(V.max(0), 3), [s.material.name for s in o.material_slots if s.material], flush=True)
        if 'casualsuit05' in o.name:
            bm = bmesh.new(); bm.from_mesh(o.data)
            neck_z = ec[2] - 0.20
            # collar: the shirt points around the neck above the jacket opening -> removed (body skin/neck shows like a crew-neck tee)
            nfl = 0   # collar flaps folded flat into a low crew-neck band (no holes: the body under clothes is deleted by MakeHuman)
            for v in bm.verts:
                if v.co.z > neck_z - 0.03 and abs(v.co.x) < 0.1 and v.co.y < ec[1] + 0.1:
                    v.co.y = max(v.co.y, ec[1] + 0.045 + 0.25 * abs(v.co.x)); v.co.z = neck_z - 0.03 + (v.co.z - (neck_z - 0.03)) * 0.45; nfl += 1
            print('SCENE GIRL collar verts folded', nfl, flush=True)
            for v in bm.verts:   # slimmer shoulders: pull the outer shoulder/upper sleeve in
                if v.co.z > neck_z - 0.28 and abs(v.co.x) > 0.11:
                    k = ss(neck_z - 0.28, neck_z - 0.12, v.co.z) * 0.07
                    v.co.x -= math.copysign(k * (abs(v.co.x) - 0.11) / 0.12 * 0.12, v.co.x)
            bm.to_mesh(o.data); bm.free(); o.data.update()
        if o.name == 'girl_Hair':   # flat card ribbons beside the face removed
            bm = bmesh.new(); bm.from_mesh(o.data)
            kill = [v for v in bm.verts if v.co.y < ec[1] + 0.03 and v.co.z < ec[2] + 0.02 and abs(v.co.x) > 0.045]
            print('SCENE GIRL ribbons removed', len(kill), flush=True)
            bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free(); o.data.update()
    # loose strands: a few thin hair curves from her right temple falling past the cheek (bone-parented to the head)
    r = np.random.RandomState(5); NC = 60; npts = 16; P = []
    root0 = np.array([ec[0] - 0.055, ec[1] - 0.02, ec[2] + 0.085])
    for c in range(NC):
        rt = root0 + r.normal(0, 0.006, 3); pts = []
        for i in range(npts):
            u = i / (npts - 1)
            pts.append(rt + np.array([-0.018 * u - 0.01 * u * u + 0.004 * math.sin(u * 6 + c), -0.012 * math.sin(u * 3.1), -0.16 * u]) + r.normal(0, 0.0008, 3) * u)
        P.append(pts)
    P = np.array(P, np.float32)
    hc = bpy.data.hair_curves.new('girl_loose'); hc.add_curves([npts] * NC)
    Wm = np.array(rig.matrix_world); Pw = P.reshape(-1, 3) @ Wm[:3, :3].T + Wm[:3, 3]
    hc.position_data.foreach_set('vector', Pw.reshape(-1).astype(np.float32))
    ra = hc.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', np.tile(0.00005 * (1 - 0.6 * np.linspace(0, 1, npts)), NC).astype(np.float32))
    ob = bpy.data.objects.new('girl_loose', hc); bpy.context.scene.collection.objects.link(ob)
    sm = bpy.data.materials.get('girl_strands')
    if sm: hc.materials.append(sm)
    mw = ob.matrix_world.copy(); ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = 'head'; bpy.context.view_layer.update(); ob.matrix_world = mw
    GFIX['ec'] = ec
    # white tee: a soft curved cotton panel just in front of the chest skin inside the jacket opening (bone-parented to the chest)
    body = bpy.data.objects['girl_Body']; dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); mi = ev.matrix_world.inverted()
    zc = float(ec[2]) - 0.27
    ok, loc, nrm, _ = ev.ray_cast(mi @ (rig.matrix_world @ Vector((0, -0.6, zc))), (mi.to_3x3() @ (rig.matrix_world.to_3x3() @ Vector((0, 1, 0)))).normalized())
    if ok:
        Pc = ev.matrix_world @ loc
        me = bpy.data.meshes.new('tee'); V = []; F = []; nu, nv = 10, 8; Wd, Ht = 0.20, 0.30
        for j in range(nv + 1):
            for i in range(nu + 1):
                u = i / nu - 0.5; v = j / nv - 0.5
                V.append((u * Wd, 0.045 * (u * 2) ** 2 - 0.006, v * Ht))
        for j in range(nv):
            for i in range(nu): a = j * (nu + 1) + i; F.append((a, a + 1, a + nu + 2, a + nu + 1))
        me.from_pydata(V, [], F); me.update()
        o = bpy.data.objects.new('girl_tee', me); bpy.context.scene.collection.objects.link(o)
        m = bpy.data.materials.new('tee'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (0.82, 0.82, 0.8, 1); b.inputs['Roughness'].default_value = 0.85
        if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value = 0.3
        o.data.materials.append(m)
        o.matrix_world = Matrix.Translation(Pc + (rig.matrix_world.to_3x3() @ Vector((0, -0.004, 0.0)))) @ rig.matrix_world.to_3x3().to_4x4()
        mw = o.matrix_world.copy(); bone = 'spine01' if 'spine01' in rig.pose.bones else 'spine02'
        o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = bone; bpy.context.view_layer.update(); o.matrix_world = mw
        print('SCENE GIRL tee at', tuple(round(x, 3) for x in Pc), flush=True)
GFIX = {}
def plaster_fh(rig, body):
    """plaster on the forehead (above her right brow), not at the hairline"""
    bpy.context.view_layer.update()
    hb = rig.pose.bones['head']; D = rig.matrix_world @ hb.matrix @ hb.bone.matrix_local.inverted()
    ec = GFIX.get('ec', np.array((0, -0.09, 1.55)))
    zf = float(ec[2]) + 0.045
    org = D @ Vector((-0.022, -0.3, zf)); tgt = D @ Vector((-0.022, 0.0, zf)); fwd = (org - tgt).normalized()
    right_char = (D.to_3x3() @ Vector((-1, 0, 0))).normalized()
    dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); mi = ev.matrix_world.inverted()
    ok, loc, nrm, _ = ev.ray_cast(mi @ org, (mi.to_3x3() @ -fwd).normalized())
    if not ok: print('SCENE PLASTER no hit', flush=True); return None
    Pp = ev.matrix_world @ loc; Nn = (ev.matrix_world.to_3x3() @ nrm).normalized()
    o = ZF.plaster(rig, body)            # builds mesh/material at the old spot, then moved here
    if o is None: return None
    o.parent = None; zax = Nn; xax = (right_char - zax * right_char.dot(zax)).normalized(); yax = zax.cross(xax)
    R = Matrix((xax, yax, zax)).transposed().to_4x4() @ Matrix.Rotation(math.radians(-14), 4, 'Z')
    o.matrix_world = Matrix.Translation(Pp + Nn * 0.0012) @ R; mw = o.matrix_world.copy()
    o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = 'head'; bpy.context.view_layer.update(); o.matrix_world = mw
    print('SCENE PLASTER forehead', tuple(round(v, 3) for v in Pp), flush=True); return o

# ------------------------------------------------------------------ cold front fill near the camera (only on the zombies) so faces read
ZF_STATE = {}
def zfill(T, names):
    if 'L' not in ZF_STATE:
        col = bpy.data.collections.new('zfill_rx')
        for n in ('zA', 'zB', 'zC'):
            if n in CH:
                for o in CH[n][1]:
                    if o.type == 'MESH':
                        try: col.objects.link(o)
                        except RuntimeError: pass
        L_ = light('zfill', 'AREA', (0.62, 0.78, 1.0), 0.0, loc=(0, 0, 0)); L_.data.size = 0.9
        L_.light_linking.receiver_collection = col; ZF_STATE['L'] = L_
    L_ = ZF_STATE['L']; Cm = CAM.matrix_world
    L_.location = Cm @ Vector((0.25, 0.25, 0.1)); L_.rotation_euler = Cm.to_euler()
    ds = [(head_pos(CH[n][0]) - Cm.translation).length for n in names if n in CH]
    d = min(ds) if ds else 3.0
    L_.data.energy = 9.0 * max(d, 1.0) ** 2 * (0.5 + 0.5 * min(1.0, d / 4.0))
    return L_

# ------------------------------------------------------------------ zombie motion helpers
ZCLIP = {'zA': 'zA_walk', 'zB': 'zB_walk', 'zC': 'zC_walk'}
def zwalk(n, start, dirv, T, T0, speed=1.0, extra=None):
    c = ZM.load(ZCLIP[n]); rig = CH[n][0]
    ZM.place(rig, c, start, dirv)
    ZM.pose_loop(rig, c, ZCLIP[n], max(0.0, (T - T0)) * speed, extra=(extra or []) + ZFING[n])
SLIDE = {'zA_Rig': 0.25}
def zfall(n, T, Tf, back_dir, dur=0.62):
    """procedural fall backwards from the blast (pivot at the feet), body ends on the floor"""
    rig = CH[n][0]; u = max(0.0, T - Tf)
    k = min(1.0, (u / dur) ** 2)                     # gravity ease-in
    bounce = 0.0 if u < dur else 5.0 * math.exp(-(u - dur) * 9) * math.sin((u - dur) * 30)
    ang = math.radians(-84 * k + bounce)
    bd = Vector((back_dir[0], back_dir[1], 0)).normalized(); axis = Vector((0, 0, 1)).cross(bd).normalized()
    M0 = rig.matrix_world.copy(); piv = Vector((M0.translation.x, M0.translation.y, 0.05))
    slide = bd * (SLIDE.get(rig.name, 0.55) * min(1.0, u / (dur + 0.25)))
    rig.matrix_world = Matrix.Translation(piv + slide) @ Matrix.Rotation(-ang, 4, axis) @ Matrix.Translation(-piv) @ M0
    for b, ax, d in [('upperarm01.L', Y, 40 * k), ('upperarm01.R', Y, -45 * k), ('head', X, 25 * k), ('spine03', X, -12 * k)]: P.rot(rig, b, ax, d)
def glow_e(**kw):
    e = dict(glow=0.0, vein=0.0, grow=0.0, spark_n=0, arcs=0, flash=0.0, shock=-1.0, bolts=False, bolt_amt=0.0, burst_g=0.0, glow_room=1.0, lamp=0.0, phone=0.0)
    e.update(kw); return e
def fxd2(tref, **kw):
    e = dict(M.fx(tref)); e.update(lamp=0.0, phone=0.0, flash=0.0, shock=-1.0, bolts=False, mblur=0.0, lids=0.0, fade=1.0, shake=0.0, outside_lightning=0.0)
    e.update(kw); return e
def blast_e(T, TB_, peak=1.0):
    """pov2 burst block re-timed to TB_"""
    tr = M.TB + (T - TB_); e = fxd2(tr)
    e['glow'] *= peak; return e, tr

# ------------------------------------------------------------------ the shots
STATE = {}
def girl_talk_pose(rig, tl, extra=()):
    c = ZM.load('girl_talk'); L = (ZM.nframes(c) - 1) / c['fps']
    ph = (tl / L) % 2.0; u = ph if ph < 1 else 2 - ph; u = 0.5 - 0.5 * math.cos(math.pi * u)
    ZM.pose(rig, c, u * L, extra=list(GFING) + list(extra))
def girl_mouth(ff, scared=0.65, base=0.05):
    m = MOUTH[ff] if 0 <= ff < len(MOUTH) else 0.0
    sk('girl', 'X_mouth-open', base + 0.32 * m); sk('girl', 'X_mouth-parling', 0.2 + 0.35 * m)
    sk('girl', 'X_eyebrows-left-inner-up', scared); sk('girl', 'X_eyebrows-right-inner-up', scared)
    T = ff / 24.0; bl = 0.0
    for tb in (1.3, 3.9, 6.1, 8.8, 11.2, 13.9, 16.4, 19.0):
        bl = max(bl, 1.0 - abs((T % 21.0) - tb) / 0.07)
    sk('girl', 'X_eye-left-closure', max(0.0, bl)); sk('girl', 'X_eye-right-closure', max(0.0, bl))
def girl_setup_once():
    if 'girl' in STATE: return
    need('girl'); girl_fix(CH['girl'][1]); STATE['girl'] = 1
def girl_light(eye):
    if 'gkey' not in LT:
        LT['gkey'] = light('gkey', 'AREA', FLUO_COL, 9.0, loc=(7.3, -9.7, 2.1)); LT['gkey'].data.size = 0.6
        LT['gred'] = light('gred', 'AREA', (1.0, 0.08, 0.04), 2.0, loc=(6.55, -9.75, 1.85)); LT['gred'].data.size = 0.3
    aim(LT['gkey'], eye + Vector((0, 0, 0.05)) - LT['gkey'].location); aim(LT['gred'], eye - LT['gred'].location)

def fsetup(shot, f):
    ff = f - 10000; T = ff / 24.0
    # ---------------- S01: bedroom wake-up --------------------------------------------------------------
    if shot in ('F01b', 'F01c', 'F01d', 'F01e', 'F02a', 'F02b', 'F02c', 'F02d', 'F03a'):
        film_lights(T, bedroom=True); set_door(0)
        LT['moon'].data.energy = 2.2; LT['window'].data.energy = 34.0; LT['city'].data.energy = 7.0
        bedfill(T)
        if 'street' not in STATE:
            build_street_fx(); STATE['street'] = 1
        street_fx(T)
        lamp = lamp_level(T)
    if shot == 'F01b':   # in bed; snap to the door on BOOM, BOOM BOOM
        no_arms()
        c = TK([(3.0, dict(x=0.27, y=-1.0, z=0.72, yaw=-82, pitch=10)), (3.12, dict(yaw=-80, pitch=9)), (3.36, dict(yaw=-36, pitch=6)),
                (3.55, dict(yaw=-33, pitch=5)), (5.0, dict(x=0.27, y=-0.98, z=0.73, yaw=-31, pitch=6))])(T)
        cam_set(T, (c['x'], c['y'], c['z']), c['yaw'], c['pitch'], amp=0.8, roll=-14 * (1 - ss(3.1, 3.5, T)) - 6, lens=24)
        focus(2.6, 2.4)
        return fxd2(5.0, glow=0.0, vein=0.0, spark_n=0, arcs=0, lamp=lamp), (), 5.0, 0
    if shot == 'F01c':   # rises from the bed, unsteady, eyes on the door
        no_arms()
        c = TK([(5.0, dict(x=0.27, y=-0.98, z=0.73, yaw=-31, pitch=6, roll=-6)), (6.3, dict(x=0.26, y=-0.62, z=1.08, yaw=-30, pitch=-2, roll=-3)),
                (7.4, dict(x=0.55, y=-0.42, z=1.18, yaw=-38, pitch=-8, roll=2)), (8.6, dict(x=0.98, y=-0.25, z=1.6, yaw=-36, pitch=-1, roll=-2)),
                (10.0, dict(x=1.0, y=-0.18, z=1.61, yaw=-34, pitch=0, roll=0))])(T)
        wob = 2.2 * (1 - ss(8.5, 10.0, T))
        cam_set(T, (c['x'], c['y'], c['z']), c['yaw'] + wob * math.sin(T * 2.1), c['pitch'], amp=1.4, roll=c['roll'] + wob * math.sin(T * 1.7 + 1), lens=24)
        focus(2.3, 3.0)
        return fxd2(5.0, glow=0.0, vein=0.0, spark_n=0, arcs=0, lamp=lamp), (), 5.0, 0
    if shot == 'F01d':   # turns to the window: crashed cars, smoke, distant infected. LOUDSPEAKER
        no_arms()
        if 'zst' not in STATE:
            need('zA', 'zB', 'zC'); STATE['zst'] = 1
        for n, st, d, off in (('zA', (-6.0, 17.5), (0.3, -1), 0.0), ('zB', (3.2, 19.5), (-0.6, -0.8), 1.3), ('zC', (10.5, 15.0), (-1, -0.15), 0.6)):
            c_ = ZM.load(ZCLIP[n]); rig = CH[n][0]; ZM.place(rig, c_, st, d, floor_z=ZS)
            ZM.pose_loop(rig, c_, ZCLIP[n], T + off, extra=ZFING[n])
        c = TK([(10.0, dict(x=1.0, y=-0.18, z=1.61, yaw=-34, pitch=0)), (10.6, dict(x=0.95, y=-0.05, yaw=-10, pitch=-2)),
                (12.8, dict(x=0.25, y=1.3, z=1.62, yaw=0, pitch=-10)), (13.8, dict(x=0.08, y=1.66, yaw=3, pitch=-22)), (16.0, dict(x=0.05, y=1.7, z=1.62, yaw=-3, pitch=-24))])(T)
        walk = ss(10.3, 10.8, T) * (1 - ss(12.9, 13.6, T))
        cam_set(T, (c['x'], c['y'], c['z']), c['yaw'], c['pitch'], amp=1.0, run=0.35 * walk, runf=1.8, lens=26)
        focus(16.0 if T > 13 else 3.0, 8.0)
        return fxd2(5.0, glow=0.0, vein=0.0, spark_n=0, arcs=0, lamp=lamp), (), 5.0, 0
    if shot == 'F01e':   # looks down at the hands: faint veins, one small spark between the fingers
        tref = 3.25 + (T - 16.0) * 0.62
        c = TK([(16.0, dict(yaw=-3, pitch=-22)), (16.8, dict(yaw=-6, pitch=-30)), (20.0, dict(yaw=-8, pitch=-31))])(T)
        arms_pov(T, tref, (0.05, 1.62, 1.6), c['yaw'], c['pitch'], amp=0.8, lens=24)
        sp = 1.0 if 18.6 <= T < 19.3 else 0.0
        e = fxd2(tref, glow=0.03 + 0.05 * sp, vein=0.22 + 0.15 * sp, grow=0.25, spark_n=int(3 * sp), arcs=int(sp), lamp=lamp * 2.2)
        focus(0.42, 2.8)
        return e, ('R', 'L'), tref, 0
    # ---------------- S02 -------------------------------------------------------------------------------
    if shot == 'F02a':   # right hand to the face, trembling, glow travels wrist->fingers, fingertip spark, lamp dies, pulls back
        tref = 4.3 + (T - 20.0)
        c = TK([(20.0, dict(yaw=92, pitch=-8)), (26.0, dict(yaw=88, pitch=-6)), (26.8, dict(yaw=86, pitch=-12)), (30.0, dict(yaw=84, pitch=-16))])(T)
        arms_pov(T, tref, (0.32, 0.92, 1.6), c['yaw'], c['pitch'], arms=('R',), amp=0.8, lens=24)
        g = ss(20.5, 25.5, T)
        e = fxd2(tref, vein=0.25 + 0.55 * g, grow=0.15 + 0.85 * g, glow=0.05 + 0.25 * g, spark_n=int(2 + 6 * g), arcs=1 if 25.6 <= T < 26.6 else 0, lamp=lamp * 2.2)
        focus(0.38 if T < 26 else 1.3, 2.8)
        return e, ('R',), tref, 0
    if shot == 'F02b':   # SCRATCH; snap to the door; handle slowly goes down
        no_arms()
        c = TK([(30.0, dict(yaw=84, pitch=-14)), (31.0, dict(yaw=84, pitch=-12)), (31.22, dict(yaw=-62, pitch=-4)), (31.4, dict(yaw=-72, pitch=-9)),
                (36.0, dict(yaw=-74, pitch=-12))])(T)
        lean = ss(32.0, 35.5, T) * 0.12
        cam_set(T, (0.32 + lean * 0.9, 0.92 + lean * 0.4, 1.6), c['yaw'], c['pitch'], amp=0.9, lens=24 + 4 * ss(32, 35.5, T))
        set_door(0, -42 * ss(33.0, 35.6, T))
        focus(1.25, 2.6)
        return fxd2(5.0, glow=0.0, vein=0.25, spark_n=0, arcs=0, lamp=0.0), (), 5.0, 0
    if shot == 'F02c':   # door bursts open; zombie enters; recoil, hands up; BLUE BLAST; zombie drops
        if 'zAc' not in STATE:
            need('zA'); STATE['zAc'] = 1
        TBc = 40.0
        set_door(-104 * ss(36.15, 36.45, T) + 6 * math.exp(-max(0, T - 36.45) * 6) * math.sin(max(0, T - 36.45) * 25) * (T > 36.45), -42 * (1 - ss(36.1, 36.3, T)))
        rig = CH['zA'][0]
        zwalk('zA', (2.15, 1.42), (-1.0, -0.28), min(T, TBc), 36.25, speed=0.95, extra=[('head', X, -6)])
        if T >= TBc: zfall('zA', T, TBc, (1.0, 0.28))
        rec = ss(38.0, 38.5, T) * 0.4
        pos = (0.32 - rec * 0.9, 0.92 - rec * 0.38, 1.6)
        tref = 20.6 + (T - 37.25) if T >= 37.25 else 20.6
        c = TK([(36.0, dict(yaw=-74, pitch=-12)), (36.2, dict(yaw=-64, pitch=-4)), (38.0, dict(yaw=-63, pitch=-3)), (40.0, dict(yaw=-63, pitch=-4)), (43.0, dict(yaw=-62, pitch=-14))])(T)
        drop = 45 * (1 - ss(37.25, 38.1, T))
        arms = ('R', 'L') if T >= 37.25 else ()
        e, tr = blast_e(T, TBc)
        if T < 37.25: e = fxd2(20.0, glow=0.1, vein=0.3, spark_n=2, arcs=0); tref = 20.0
        else: tref = tr if T >= TBc else tref
        Cm = arms_pov(T, tref, pos, c['yaw'], c['pitch'], arms=arms, drop=drop, amp=1.2, lens=24)
        if not arms: cam_set(T, pos, c['yaw'], c['pitch'], amp=1.2, lens=24)
        zfill(T, ['zA'])
        focus(max(0.5, (head_pos(rig) - CAM.matrix_world.translation).length) if T < TBc + 0.6 else 1.4, 3.2)
        e['lamp'] = 0.0
        return e, arms, tref, 0
    if shot in ('F02d', 'F03a'):   # electric buzz, silence; walks to the body, hands in front, veins lit
        if 'zAc' not in STATE:
            need('zA'); STATE['zAc'] = 1
        set_door(-104)
        zwalk('zA', (2.15, 1.42), (-1.0, -0.28), 40.0, 36.25, speed=0.95, extra=[('head', X, -6)]); zfall('zA', 44.0, 40.0, (1.0, 0.28))
        if shot == 'F02d':
            tref = 25.8 + (T - 43.0) * 0.6
            pos = (0.07, 0.81, 1.6); c = TK([(43.0, dict(yaw=-62, pitch=-14)), (45.0, dict(yaw=-66, pitch=-30)), (50.0, dict(yaw=-68, pitch=-34))])(T)
            drop = 22 * ss(43.5, 46, T)
        else:
            u = (T - 50.0) / 8.0; tref = 30.0 - 3.4 * (0.5 - 0.5 * math.cos(math.pi * min(1, u)))
            c = TK([(50.0, dict(x=0.07, y=0.81, yaw=-68, pitch=-34)), (54.5, dict(x=0.85, y=1.05, yaw=-78, pitch=-44)), (56.6, dict(x=0.85, y=1.08, yaw=-80, pitch=-30)),
                    (57.2, dict(x=0.86, y=1.09, yaw=-92, pitch=-6)), (58.0, dict(x=0.88, y=1.1, yaw=-95, pitch=-3))])(T)
            pos = (c['x'], c['y'], 1.6); drop = 22 + 16 * ss(56.4, 57.6, T)
        walk = ss(50.3, 50.9, T) * (1 - ss(53.9, 54.6, T)) if shot == 'F03a' else 0.0
        arms_pov(T, tref, pos, c['yaw'], c['pitch'], drop=drop, amp=0.9, run=0.3 * walk, lens=24)
        zfill(T, ['zA'])
        e = fxd2(tref, glow=0.4 - 0.15 * ss(43, 50, T), vein=1.0, grow=1.0, spark_n=6, arcs=1 if (int(T * 3) % 4 == 0) else 0, lamp=0.0)
        focus(0.45 if T < 47 or (51 < T < 56) else 1.2, 3.0)
        return e, ('R', 'L'), tref, 0
    # ---------------- S03 corridor --------------------------------------------------------------------
    if shot in ('F03b', 'F03c', 'F03d'):
        film_lights(T, bedroom=False); set_door(-104)
        if 'z3' not in STATE:
            need('zA', 'zB', 'zC'); STATE['z3'] = 1
        # zombies come through the far end of the main corridor
        zwalk('zA', (2.75, -12.4), (-0.02, 1), min(T, 79.95), 58.0, speed=0.6, extra=[('head', X, -4)])
        hs = 55 * ss(65.85, 66.05, T)   # zC snaps its head toward the camera
        zwalk('zC', (1.9, -13.7), (0.02, 1), min(T, 80.15), 58.6, speed=0.45, extra=[('head', Z, -hs * 0.4), ('head', X, -hs * 0.15)])
        tB = 58.3; zb_t = (min(T, 79.6) - tB) * 0.6 if T < 76.6 else (76.6 - tB) * 0.6 + (min(T, 79.6) - 76.6) * 3.5
        c_ = ZM.load('zB_walk'); rig = CH['zB'][0]; ZM.place(rig, c_, (2.3, -12.9), (0.0, 1)); ZM.pose_loop(rig, c_, 'zB_walk', max(0, zb_t), extra=ZFING['zB'] + [('upperarm01.L', X, 40 * ss(76.3, 76.9, T)), ('upperarm01.R', X, 45 * ss(76.3, 76.9, T))])
        if T >= 79.6: zfall('zB', T, 79.6, (0, -1))
        if T >= 79.95: zfall('zA', T, 79.95, (0, -1), dur=0.7)
        if T >= 80.15: zfall('zC', T, 80.15, (0, -1), dur=0.75)
    if shot == 'F03b':   # at the doorway: three at the far end, slow push; LOUDSPEAKER; one snaps its head
        no_arms()
        push = ss(58.5, 67.5, T) * 0.7
        c = TK([(58.0, dict(yaw=-92, pitch=-4)), (58.35, dict(yaw=178, pitch=-3)), (60.0, dict(yaw=180, pitch=-2)), (66.0, dict(yaw=181, pitch=-2)), (68.0, dict(yaw=180, pitch=-3))])(T)
        cam_set(T, (2.05 + 0.15 * ss(58, 58.4, T), 1.25 - push, 1.62), c['yaw'], c['pitch'], amp=0.9, lens=28 + 8 * ss(59, 67, T))
        zfill(T, ['zA', 'zB', 'zC'])
        focus((head_pos(CH['zA'][0]) - CAM.matrix_world.translation).length, 3.5)
        return fxd2(5.0, glow=0.0, vein=0.5, spark_n=0, arcs=0), (), 5.0, 0
    if shot == 'F03c':   # runs along the wall; one zombie sprints at him
        no_arms()
        c = TK([(68.0, dict(y=0.55, x=2.2, yaw=180, pitch=-3)), (69.0, dict(y=0.0, x=1.9)), (72.2, dict(y=-3.2, x=1.95, yaw=178, pitch=-4)),
                (73.0, dict(y=-3.55, x=2.0, yaw=181, pitch=-2)), (75.2, dict(y=-3.62, x=2.05, yaw=182, pitch=-1)), (78.0, dict(y=-3.65, x=2.05, yaw=180, pitch=-1))])(T)
        run = ss(68.2, 68.7, T) * (1 - ss(72.2, 73.0, T))
        back = ss(75.5, 77.8, T) * 0.25
        cam_set(T, (c['x'], c['y'] + back, 1.62), c['yaw'], c['pitch'], amp=1.6 + 1.2 * ss(76.4, 77.2, T), run=run, runf=2.7, lens=26)
        zfill(T, ['zA', 'zB', 'zC'])
        focus(max(1.0, (head_pos(CH['zB'][0]) - CAM.matrix_world.translation).length), 4.0)
        return fxd2(5.0, glow=0.0, vein=0.6, spark_n=0, arcs=0), (), 5.0, 0
    if shot == 'F03d':   # hand up, blue intensifies, wave down the corridor; ceiling lights die one by one; red alarm
        TB3 = 79.6
        tref = 21.9 + (T - 78.0) * (1.45 / 1.6) if T < TB3 else M.TB + (T - TB3)
        e, tr = blast_e(T, TB3)
        if T < TB3: e = fxd2(tref, glow=0.6 + 0.6 * ss(78, 79.5, T), vein=1.2, spark_n=24, arcs=3)
        drop = 40 * (1 - ss(78.0, 78.5, T)) + 18 * ss(82.0, 84.5, T)
        c = TK([(78.0, dict(yaw=180, pitch=-1)), (79.6, dict(yaw=180, pitch=2)), (80.6, dict(yaw=180, pitch=6)), (85.0, dict(yaw=181, pitch=-3))])(T)
        arms_pov(T, tref, (2.05, -3.4 - 0.25 * ss(79.6, 79.9, T), 1.62), c['yaw'], c['pitch'], drop=drop, amp=1.1, lens=26)
        zfill(T, ['zA', 'zB', 'zC'])
        focus(2.2, 4.0)
        return e, ('R', 'L'), tref, 0
    # ---------------- S04 side corridor + security room --------------------------------------------------
    if shot.startswith(('F04', 'F05', 'F06')):
        film_lights(T, bedroom=False); set_door(-104)
        girl_setup_once()
        LT['sec_mon'].data.energy = 8.0 if not (145.5 <= T < 147.3) else 0.0
        LT['sec_lamp'].data.energy = 3.5 if not (145.5 <= T < 147.3) else 0.0; LT['sec_lamp'].location = (8.3, -11.2, 1.75)
        MAT['monitor'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 0.35 if not (145.5 <= T < 147.3) else 0.0
    grig = CH['girl'][0] if 'girl' in CH else None
    if shot == 'F04a':   # enters the side corridor; turns to the security room; she rushes to the glass: "Hey! Hey! Over here!"
        no_arms()
        c = TK([(85.0, dict(x=2.55, y=-8.9, yaw=-75, pitch=-3)), (85.8, dict(x=2.8, y=-8.98, yaw=-92, pitch=-2)), (87.9, dict(x=5.2, y=-9.15, yaw=-92, pitch=-2)),
                (88.45, dict(x=5.6, y=-9.2, yaw=-140, pitch=-3)), (88.7, dict(x=5.8, y=-9.22, yaw=-150, pitch=-3)), (91.5, dict(x=7.05, y=-9.4, yaw=-170, pitch=-2)),
                (93.0, dict(x=7.3, y=-9.42, yaw=-178, pitch=-2))])(T)
        walk = ss(85.2, 85.7, T) * (1 - ss(88.0, 88.6, T)) + 0.6 * ss(89.2, 89.6, T) * (1 - ss(91.2, 91.8, T))
        cr = ZM.load('girl_run'); tl = max(0.0, T - 87.7)
        ZM.place(grig, cr, (8.12, -13.15), (-0.1, 1)); ZM.pose(grig, cr, tl, extra=list(GFING) + [('upperarm01.L', X, 55 * ss(89.4, 89.9, T)), ('lowerarm01.L', X, -60 * ss(89.4, 89.9, T))])
        bpy.context.view_layer.update()
        if 'p' not in PLAST: PLAST['p'] = plaster_fh(grig, bpy.data.objects['girl_Body'])
        girl_mouth(ff); eye = eye_center('girl'); girl_light(eye)
        ya, pa = look_at((c['x'], c['y'], 1.62), eye); w = ss(88.3, 89.0, T)
        cam_set(T, (c['x'], c['y'], 1.62), blend_yaw(c['yaw'], ya, w), c['pitch'] * (1 - w) + (pa - 1.5) * w, amp=1.0, run=0.55 * walk, runf=2.0, lens=28)
        focus((eye - CAM.matrix_world.translation).length if T > 88.4 else 4.0, 2.8)
        return fxd2(5.0, glow=0.0, vein=0.5, spark_n=0, arcs=0), (), 5.0, 0
    if shot in ('F04b', 'F04c', 'F04d'):
        gx = 7.75 if shot == 'F04b' else 8.25
        look_back = 0.0
        if shot == 'F04b': look_back = ss(97.7, 98.2, T) * (1 - ss(99.3, 99.8, T))
        if shot == 'F04d': look_back = ss(114.6, 115.1, T) * 0.8
        look_down = ss(107.9, 108.4, T) * (1 - ss(111.6, 112.2, T)) if shot == 'F04c' else 0.0
        ZM.place(grig, ZM.load('girl_talk'), (gx, -10.45), (0, 1), align='face')
        girl_talk_pose(grig, T - 93.0, extra=[('neck01', X, -4), ('head', X, -10 + 22 * look_down), ('head', Z, 70 * look_back), ('neck01', Z, 25 * look_back)])
        level_head(grig, keep=0.3)
        bpy.context.view_layer.update()
        if 'p' not in PLAST: PLAST['p'] = plaster_fh(grig, bpy.data.objects['girl_Body'])
        girl_mouth(ff, scared=0.75); eye = eye_center('girl'); girl_light(eye)
        if shot == 'F04b':   # moves toward her
            no_arms()
            c = TK([(93.0, dict(x=7.3, y=-9.42, yaw=-182, pitch=-2)), (95.0, dict(x=7.6, y=-9.6, yaw=-181, pitch=-3)), (105.0, dict(x=7.68, y=-9.62, yaw=-180, pitch=-3))])(T)
            cam_set(T, (c['x'], c['y'], eye.z + 0.02), c['yaw'], c['pitch'], amp=0.7, lens=35)
            focus((eye - CAM.matrix_world.translation).length, 2.4)
            return fxd2(5.0, glow=0.0, vein=0.5, spark_n=0, arcs=0), (), 5.0, 0
        if shot == 'F04c':   # hand on the door bar; lock red; she looks at his hands: "Wait... what happened to your hands?"
            set_led(1.0, 0.0)
            tref = 10.4 + min(1.2, (T - 105.0) * 0.6)
            c = TK([(105.0, dict(x=7.9, y=-9.5, yaw=-160, pitch=-8)), (106.0, dict(x=8.95, y=-9.45, yaw=-169, pitch=-33)), (107.3, dict(x=9.0, y=-9.45, yaw=-170, pitch=-35)),
                    (107.85, dict(yaw=-226, pitch=-9)), (113.0, dict(x=9.0, y=-9.45, yaw=-228, pitch=-9))])(T)
            ya, pa = look_at((c['x'], c['y'], 1.6), eye); w = ss(107.3, 107.85, T)
            c['yaw'] = blend_yaw(c['yaw'], ya, w); c['pitch'] = c['pitch'] * (1 - w) + (pa - 6) * w
            arms = ('R',) if T < 107.6 else ('R', 'L')
            drop = -6 + 36 * ss(107.6, 108.2, T)
            Cm = arms_pov(T, tref if T < 107.6 else 28.2 + 0.3 * math.sin(T * 0.6), (c['x'], c['y'], 1.6), c['yaw'], c['pitch'], arms=arms, drop=drop, amp=0.8, lens=26)
            focus(0.6 if T < 107.6 else (eye - CAM.matrix_world.translation).length, 2.8)
            return fxd2(28.2, glow=0.25, vein=1.0, grow=1.0, spark_n=5, arcs=0), arms, (tref if T < 107.6 else 28.2), 0
        # F04d: bang at the far end; snap look back; she turns: "Oh no... they're here!"
        no_arms()
        c = TK([(113.0, dict(yaw=-228, pitch=-9)), (113.55, dict(yaw=-230, pitch=-8)), (113.8, dict(yaw=-272, pitch=-2)), (114.0, dict(yaw=-270, pitch=-1)),
                (115.4, dict(yaw=-271, pitch=-1)), (115.7, dict(yaw=-226, pitch=-7)), (120.0, dict(yaw=-225, pitch=-7))])(T)
        ya, pa = look_at((9.0, -9.45, 1.6), eye); w = 1 - ss(113.5, 113.75, T) * (1 - ss(115.4, 115.7, T))
        cam_set(T, (9.0, -9.45, 1.6), blend_yaw(c['yaw'], ya, w), c['pitch'] * (1 - w) + (pa - 2) * w, amp=1.1, lens=26)
        focus((eye - CAM.matrix_world.translation).length if (T < 113.7 or T > 115.6) else 8.0, 2.8)
        return fxd2(5.0, glow=0.0, vein=0.5, spark_n=0, arcs=0), (), 5.0, 0
    # ---------------- S05 lock panel --------------------------------------------------------------------
    if shot in ('F05a', 'F05b', 'F05c', 'F05d', 'F05e'):
        open_k = ss(147.8, 148.9, T)
        SDOOR.location = (-0.85 * open_k, 0, 0)
        if T < 125.5: set_led(1.0, 0.0)
        elif T < 147.0: set_led(1.0 if (int(T * 6) % 2 == 0) or (145.5 <= T) else 0.15, 0.0)
        if 145.5 <= T < 147.0: set_led(0.0, 0.0)
        if T >= 147.0: set_led(0.0, 1.0)
        if shot != 'F05e':   # girl inside the room by the door, then out
            if T < 148.4:
                ZM.place(grig, ZM.load('girl_talk'), (8.95, -10.5), (0.3, 1), align='face')
                girl_talk_pose(grig, T - 93.0, extra=[('head', X, -8)])
            else:
                cr = ZM.load('girl_run'); ZM.place(grig, cr, (9.42, -12.0), (0.0, 1)); ZM.pose(grig, cr, (T - 148.4) * 1.0, extra=list(GFING))
                turn_to(grig, -80 * ss(150.3, 151.0, T))
            level_head(grig, keep=0.3) if T < 148.4 else None
            bpy.context.view_layer.update()
            if 'p' not in PLAST: PLAST['p'] = plaster_fh(grig, bpy.data.objects['girl_Body'])
            girl_mouth(ff, scared=0.75); eye = eye_center('girl'); girl_light(eye)
        if shot in ('F05b',):
            if 'z5' not in STATE:
                need('zA', 'zB', 'zC'); STATE['z5'] = 1
            for n, st, off in (('zA', (2.9, -9.35), 0.0), ('zB', (3.4, -8.75), 0.9), ('zC', (2.4, -9.6), 0.4)):
                zwalk(n, st, (1, 0.0), T, 130.0 - off, speed=0.55)
    if shot == 'F05a':   # turns to the panel; right hand to it; veins brighter; small spark; panel blinks
        c = TK([(120.0, dict(x=9.0, y=-9.45, yaw=-225, pitch=-7)), (120.8, dict(x=9.6, y=-9.45, yaw=-178, pitch=-10)), (121.6, dict(x=10.0, y=-9.45, yaw=-172, pitch=-12)), (132.0, dict(x=10.02, y=-9.43, yaw=-172, pitch=-12))])(T)
        if T < 121.4: tref = 26.0; arms = ()
        else:
            u = min(1.0, (T - 121.4) / 1.5); tref = 23.05 + 0.55 * (u * u * (3 - 2 * u)) + max(0.0, T - 122.9) * 0.12; arms = ('R',)
        drop = 30 * (1 - ss(121.4, 122.4, T))
        Cm = arms_pov(T, tref, (c['x'], c['y'], 1.55), c['yaw'], c['pitch'], arms=arms or ('R',), drop=drop, amp=0.7, lens=26)
        if not arms: no_arms(); cam_set(T, (c['x'], c['y'], 1.55), c['yaw'], c['pitch'], amp=0.7, lens=26)
        g = ss(122.5, 125.0, T)
        sp = 1.0 if 124.9 <= T < 125.4 else 0.0
        e = fxd2(23.6, glow=0.35 + 0.7 * g, vein=0.8 + 0.6 * g, grow=1.0, spark_n=int(6 + 14 * g), arcs=int(1 + 2 * sp), arc_to=tuple(PANEL + Vector((0, 0.04, 0))), arc_to_n=1 + int(sp))
        focus((PANEL - CAM.matrix_world.translation).length, 3.2)
        return e, ('R',) if arms else (), tref, 0
    if shot == 'F05b':   # glance back: several approaching; "Come on! Please!"
        c = TK([(132.0, dict(yaw=-172, pitch=-12)), (132.25, dict(yaw=-185, pitch=-8)), (132.55, dict(yaw=-262, pitch=-2)), (132.75, dict(yaw=-268, pitch=-1)),
                (138.4, dict(yaw=-270, pitch=-1)), (138.75, dict(yaw=-185, pitch=-9)), (140.0, dict(yaw=-172, pitch=-12))])(T)
        arms_pov(T, 23.6 + 0.4 * math.sin(T * 0.5), (10.02, -9.43, 1.55), c['yaw'], c['pitch'], arms=('R',), drop=40 * ss(132.2, 132.6, T) * (1 - ss(138.6, 139.3, T)), amp=1.0, lens=26)
        zfill(T, ['zA', 'zB', 'zC'])
        focus(6.0 if 132.6 < T < 138.6 else 0.6, 3.5)
        return fxd2(23.6, glow=1.0, vein=1.3, grow=1.0, spark_n=16, arcs=1, arc_to=tuple(PANEL + Vector((0, 0.04, 0))), arc_to_n=1), ('R',), 23.6, 0
    if shot == 'F05c':   # both hands on the panel; peak; wave; building lights out; silence; CLICK; green; door opens
        TB5 = 145.3
        tref = 23.36 + 0.24 * ss(140.0, 141.2, T) + (0.0 if T < TB5 else min(1.5, (T - TB5) * 0.6))
        c = TK([(140.0, dict(x=10.02, y=-9.43, yaw=-172, pitch=-12)), (145.3, dict(x=10.0, y=-9.5, yaw=-172, pitch=-11)), (147.2, dict(yaw=-172, pitch=-12)),
                (148.2, dict(x=10.2, y=-9.38, yaw=-215, pitch=-8)), (150.0, dict(x=10.35, y=-9.25, yaw=-255, pitch=-5))])(T)
        arms = ('R', 'L') if T < 148.0 else ()
        drop = 3 * ss(140, 141, T) + 40 * ss(147.6, 148.0, T)
        arms_pov(T, tref, (c['x'], c['y'], 1.55), c['yaw'], c['pitch'], arms=arms or ('R',), drop=drop, amp=0.8 + 1.4 * math.exp(-max(0, T - TB5) * 3) * (T >= TB5), lens=26)
        if not arms: no_arms(); cam_set(T, (c['x'], c['y'], 1.55), c['yaw'], c['pitch'], amp=0.8, lens=26)
        g = ss(140.5, 145.2, T)
        if T < TB5: e = fxd2(23.6, glow=0.8 + 1.2 * g, vein=1.2 + 0.8 * g, grow=1.0, spark_n=int(16 + 30 * g), arcs=int(2 + 2 * g), arc_to=tuple(PANEL + Vector((0, 0.04, 0))), arc_to_n=2 + int(2 * g))
        else:
            e, _ = blast_e(T, TB5, peak=0.8); e.update(bolts=False); e['shock'] = (T - TB5) * 1.3
            e['glow'] = max(0.25, e['glow'] * math.exp(-(T - TB5) * 0.8)); e['spark_n'] = int(e['spark_n'] * 0.5)
        focus((PANEL - CAM.matrix_world.translation).length if T < 148 else 1.2, 3.2)
        return e, arms, tref, 0
    if shot == 'F05d':   # she comes out: "Thank you! Thank you!"
        no_arms()
        c = TK([(150.0, dict(yaw=-255, pitch=-5)), (151.0, dict(yaw=-260, pitch=-6)), (153.8, dict(yaw=-262, pitch=-6))])(T)
        cam_set(T, (10.35, -9.25, 1.58), c['yaw'], c['pitch'], amp=0.9, lens=28)
        focus((eye - CAM.matrix_world.translation).length, 2.6)
        return fxd2(5.0, glow=0.0, vein=0.6, spark_n=0, arcs=0), (), 5.0, 0
    if shot == 'F05e':   # she grabs his hand and runs to the stairwell; camera follows; roars behind
        cr = ZM.load('girl_run'); tl = (T - 153.8) * 0.95
        ZM.place(grig, cr, (10.55, -9.05), (1, 0.02)); ZM.pose(grig, cr, tl, extra=list(GFING))
        bpy.context.view_layer.update()
        if 'p' not in PLAST: PLAST['p'] = plaster_fh(grig, bpy.data.objects['girl_Body'])
        girl_mouth(ff, scared=0.8); eye = eye_center('girl')
        for nm in ('st_d1', 'st_d2', 'st_d3', 'st_d4', 'st_glass', 'st_bar'):
            o = bpy.data.objects.get(nm)
            if o: o.hide_render = True
        gx = grig.matrix_world @ grig.pose.bones['root'].head
        cx = min(12.3, max(9.9, gx.x - 1.05))
        run = ss(153.9, 154.3, T) * (1 - ss(155.8, 156.6, T))
        no_arms(); cam_set(T, (cx, -9.12, 1.6), -90 + 3 * math.sin(T * 0.7), -6, amp=1.3, run=run * 0.9, lens=26)
        focus(1.3, 2.8)
        return fxd2(23.6, glow=0.0, vein=1.0, grow=1.0, spark_n=0, arcs=0), (), 23.6, 0
    # ---------------- S06 stairwell -----------------------------------------------------------------------
    if shot in ('F06a', 'F06b'):
        LT['stair'].data.energy = 5.5; LT['stair'].location = (14.0, -8.7, 3.0); LT['stair_dn'].data.energy = 2.5
        step = ss(165.1, 165.8, T) * 0.32
        ZM.place(grig, ZM.load('girl_talk'), (12.82, -9.95 - step), (1, 0.15), align='face')
        look_h = ss(163.4, 163.9, T) * (1 - ss(165.2, 165.7, T))
        look_eye = ss(166.4, 166.9, T)
        girl_talk_pose(grig, T - 157.0, extra=[('head', X, -6 + 24 * look_h - 8 * look_eye), ('spine03', X, -6 * ss(165.1, 165.8, T))])
        level_head(grig, keep=0.3)
        bpy.context.view_layer.update()
        if 'p' not in PLAST: PLAST['p'] = plaster_fh(grig, bpy.data.objects['girl_Body'])
        girl_mouth(ff, scared=0.85, base=0.08); eye = eye_center('girl')
        if 'sgk' not in LT:
            LT['sgk'] = light('sgk', 'AREA', (0.75, 0.82, 0.95), 6.0, loc=(13.6, -9.3, 2.4)); LT['sgk'].data.size = 0.5
        aim(LT['sgk'], eye - LT['sgk'].location)
    if shot == 'F06a':   # she shuts the door, panting: "Okay... I think we're safe."; looks at his hands; steps back: "Wait..." "Your eyes..."
        fl = 0.6 + 0.4 * (1 if (int(T * 7.3) % 5) else 0) * (0.7 + 0.3 * math.sin(T * 13))
        c = TK([(157.4, dict(x=13.7, y=-9.25, yaw=118, pitch=-4)), (159.0, dict(x=13.75, y=-9.3, yaw=122, pitch=-5)), (163.4, dict(yaw=123, pitch=-6)),
                (165.0, dict(yaw=121, pitch=-10)), (166.5, dict(yaw=126, pitch=-3)), (170.0, dict(x=13.75, y=-9.3, yaw=127, pitch=-2))])(T)
        drop = 34 - 20 * ss(163.2, 164.0, T) * (1 - ss(165.2, 166.0, T))
        ya, pa = look_at((c['x'], c['y'], 1.62), eye)
        arms_pov(T, 28.2 + 0.4 * math.sin(T * 0.4), (c['x'], c['y'], 1.62), blend_yaw(ya, c['yaw'], 0.25), pa - 6 + (c['pitch'] + 4) * 0.6, drop=drop, amp=0.9, lens=28)
        focus((eye - CAM.matrix_world.translation).length, 2.4)
        return fxd2(28.2, glow=0.18 * fl, vein=0.75 * fl, grow=1.0, spark_n=3, arcs=1 if int(T * 3) % 5 == 0 else 0), ('R', 'L'), 28.2, 0
    if shot == 'F06b':   # slowly turns to the dark glass: his reflection, cyan light pouring from the eyes
        c = TK([(170.0, dict(x=13.75, y=-9.3, yaw=127, pitch=-2)), (173.4, dict(x=13.1, y=-9.12, yaw=90, pitch=-2)), (177.0, dict(x=13.02, y=-9.1, yaw=90, pitch=-2))])(T)
        arms_pov(T, 28.2, (c['x'], c['y'], 1.63), c['yaw'], c['pitch'], drop=30 + 10 * ss(173, 175, T), amp=0.6, lens=28 + 7 * ss(172.5, 176.5, T))
        boy_reflection(T)
        focus(2 * max(0.4, abs(c['x'] - 12.6)) + 0.03, 2.8)
        return fxd2(28.2, glow=0.3, vein=1.0, grow=1.0, spark_n=6, arcs=1), ('R', 'L'), 28.2, 0
    raise ValueError(shot)

# ------------------------------------------------------------------ boy reflection (S06b), set up once, follows the camera every frame
def boy_reflection(T):
    if 'boy' not in STATE:
        need('boy'); rig, objs = CH['boy']
        armgrp = ('upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist')
        for o in objs:
            if o.type != 'MESH': continue
            names = [g.name for g in o.vertex_groups if g.name.startswith(armgrp) or g.name.startswith(('finger', 'metacarpal'))]
            if names:
                vg = o.vertex_groups.new(name='z_arms'); idx = {o.vertex_groups[n].index for n in names}
                for v in o.data.vertices:
                    if any(gr.group in idx and gr.weight > 0.3 for gr in v.groups): vg.add([v.index], 1.0, 'REPLACE')
                mk = o.modifiers.new('zmask', 'MASK'); mk.vertex_group = 'z_arms'; mk.invert_vertex_group = True
                bpy.context.view_layer.objects.active = o
                for _ in range(10):
                    if o.modifiers.find('zmask') == 0: break
                    try: bpy.ops.object.modifier_move_up(modifier='zmask')
                    except Exception: break
            glossy_only(o)
        P.reset(rig); P.apply(rig, P.idle(0.2) + [('head', X, 4)])
        eyes = bpy.data.objects['boy_Eyes']
        for s in eyes.material_slots:
            for n_ in s.material.node_tree.nodes:
                if n_.type == 'BSDF_PRINCIPLED': n_.inputs['Emission Color'].default_value = (0.35, 0.9, 1.0, 1); STATE.setdefault('eyebsdf', []).append(n_)
        STATE['boy'] = 1
    rig, objs = CH['boy']; Cm = CAM.matrix_world
    fwd = (Cm.to_3x3() @ Vector((0, 0, -1))); yaw_c = math.atan2(fwd.x, -fwd.y)
    rig.matrix_world = Matrix.Rotation(yaw_c, 4, 'Z'); bpy.context.view_layer.update()
    rig.location = Vector((0, 0, 0)); bpy.context.view_layer.update(); dz = P.foot_drop(rig); rig.location.z = -dz; bpy.context.view_layer.update()
    eyes = bpy.data.objects['boy_Eyes']
    dg = bpy.context.evaluated_depsgraph_get(); ev = eyes.evaluated_get(dg); me = ev.to_mesh()
    V = np.array([eyes.matrix_world @ v.co for v in me.vertices]); ev.to_mesh_clear()
    right = Cm.to_3x3() @ Vector((1, 0, 0)); proj = V @ np.array(right)
    Lc = Vector(V[proj < np.median(proj)].mean(0)); Rc = Vector(V[proj >= np.median(proj)].mean(0)); mid = (Lc + Rc) / 2
    off = Cm.translation + fwd * 0.04 - mid; rig.location = rig.location + off; bpy.context.view_layer.update(); Lc += off; Rc += off
    k = ss(172.6, 174.2, T); flare = 1.0 + 0.6 * ss(174.2, 174.6, T) * (1 - 0.4 * ss(175.5, 176.8, T))
    for n_ in STATE.get('eyebsdf', []): n_.inputs['Emission Strength'].default_value = (4.0 + 70.0 * k) * flare
    for o in [o for o in bpy.data.objects if o.name.startswith(('eye_smoke', 'eye_threads', 'eyeglow', 'eyeL'))]:
        if o.type == 'LIGHT': continue
        dat = o.data; bpy.data.objects.remove(o)
        try:
            if isinstance(dat, bpy.types.Curve): bpy.data.curves.remove(dat)
        except Exception: pass
    if k > 0.02:
        outd = tuple(fwd * -1)   # out of the face (toward the glass is +fwd; the reflection shows the face, wisps leave the face toward camera side)
        side = tuple(right)
        objs_ = eye_wisps(Lc, Rc, tuple(-Vector(outd)), side, seed=3 + int(T * 24) // 2)
        for o in objs_:
            o.scale = (1, 1, 1)
        for kk, c in enumerate((Lc, Rc)):
            gc = card('eyeglow%d' % kk, MAT['orb']); glossy_only(gc); billboard(gc, c + fwd * 0.012, 0.03 + 0.03 * k * flare, Cm)
        if 'eyeL0' not in LT:
            for kk in range(2):
                L_ = light('eyeL%d' % kk, 'POINT', (0.35, 0.85, 1.0), 0.0, 0.004); L_.data.use_shadow = False
                L_.light_linking.receiver_collection = bpy.data.collections['boy']; LT['eyeL%d' % kk] = L_
        for kk, c in enumerate((Lc, Rc)):
            LT['eyeL%d' % kk].location = c + fwd * 0.03; LT['eyeL%d' % kk].data.energy = 0.12 * k * flare

# ------------------------------------------------------------------ street below the window: better cars, visible fire + smoke
def build_street_fx():
    for nm in ('car3_paint',):
        m = bpy.data.materials.get(nm)
    for o in bpy.data.objects:
        if o.name.startswith('car3_') and o.type == 'MESH' and o.active_material and 'paint' in o.active_material.name:
            o.active_material = surf('car3b', base=lin('#2d3540'), toon=0.35, rough=0.3, spec=0.6)
    MAT['headl'] = flat_emit('headl', (1.0, 0.92, 0.75), 1.4); MAT['taill'] = flat_emit('taill', (1.0, 0.05, 0.03), 1.6)
    for cn, lights in (('car1', ('h',)), ('car2', ('t',)), ('car4', ('h', 't'))):
        piv = bpy.data.objects.get(cn)
        if not piv: continue
        for kind in lights:
            for s in (-0.55, 0.55):
                x0 = 2.18 if kind == 'h' else -2.22
                o = box('%s_%s%d' % (cn, kind, s > 0), x0, x0 + 0.03, s - 0.11, s + 0.11, 0.64, 0.71, MAT['headl' if kind == 'h' else 'taill'])
                o.parent = piv; camera_only(o); STREET.append(o)
        if 'h' in lights:
            L_ = light(cn + '_beam', 'SPOT', (1.0, 0.9, 0.72), 300.0, 0.05); L_.parent = piv; L_.location = (2.3, 0, 0.7)
            L_.rotation_euler = (0, math.radians(-90 - 8), 0); L_.data.spot_size = math.radians(55); STREET_LIGHTS.append(L_)
    # flame: emissive noise cards at the burning car (car1), always facing the window
    m = bpy.data.materials.new('flame'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = node(nt, 'ShaderNodeTexCoord'); x, y, z = sep(nt, tc.outputs['Generated'])
    T_ = val(nt, 'FT', 0.0)
    nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 4.0; nz.inputs['Detail'].default_value = 8
    link(nt, comb(nt, mth(nt, 'MULTIPLY', x, 2.0), mth(nt, 'SUBTRACT', mth(nt, 'MULTIPLY', z, 1.5), mth(nt, 'MULTIPLY', T_, 1.6)), mth(nt, 'MULTIPLY', T_, 0.3)), nz.inputs['Vector'])
    dx = mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', x, 0.5))
    shape = mth(nt, 'SUBTRACT', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', dx, mth(nt, 'ADD', 2.2, mth(nt, 'MULTIPLY', z, 2.5)))), z)
    a = mth(nt, 'MULTIPLY', mth(nt, 'ADD', shape, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', nz.outputs['Fac'], 0.5), 1.6)), 2.5, clamp=True)
    ramp = node(nt, 'ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.9, 0.18, 0.02, 1); ramp.color_ramp.elements[1].color = (1.0, 0.75, 0.3, 1)
    link(nt, a, ramp.inputs[0])
    em = node(nt, 'ShaderNodeEmission'); link(nt, ramp.outputs[0], em.inputs['Color']); link(nt, mth(nt, 'MULTIPLY', a, 10.0), em.inputs['Strength'])
    tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader'); o_ = node(nt, 'ShaderNodeOutputMaterial')
    link(nt, a, mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, em.outputs[0], mx.inputs[2]); link(nt, mx.outputs[0], o_.inputs['Surface'])
    MAT['flame'] = m; STATE['flames'] = []
    for k in range(3):
        fo = plane('flame%d' % k, -0.7, 0.7, 0, 1.6, m); camera_only(fo); STREET.append(fo)
        fo.location = (-4.3 + 0.55 * (k - 1), 10.2 - 0.05 * k, ZS + 1.05); fo.rotation_euler = (0, 0, math.radians(8 * (k - 1)))
        STATE['flames'].append(fo)
    LT['fire'].location = (-3.8, 9.6, ZS + 2.4)
    LT['fire'].data.energy = 450.0
    for s_ in SMOKE: s_.scale = (2.0, 2.0, 2.4)
    for L_ in LAMPS: L_.data.energy *= 6.0
def street_fx(T):
    MAT['flame'].node_tree.nodes['FT'].outputs[0].default_value = T if 'FT' in MAT['flame'].node_tree.nodes else 0
    r = 0.8 + 0.2 * math.sin(T * 9.1) * math.sin(T * 5.3 + 1)
    LT['fire'].data.energy = 450.0 * r
    for k, s_ in enumerate(SMOKE):
        s_.location.z = ZS + 0.9 + k * 1.1 + 0.25 * ((T * 0.3 + k * 0.37) % 1.0)

# ------------------------------------------------------------------ helpers added after test t1
def bedfill(T):
    """dim cold moonlight fill so the bedroom reads (door, bed, desk); motivated by the open window"""
    if 'bedfill' not in LT:
        L_ = light('bedfill', 'AREA', (0.55, 0.66, 0.9), 0.0, loc=(0.2, 1.85, 2.3)); L_.data.size = 2.2; aim(L_, (0.2, -1.0, -0.55)); LT['bedfill'] = L_
        try: L_.visible_camera = False
        except Exception: pass
    LT['bedfill'].data.energy = 60.0
def turn_to(rig, deg):
    """turn a character in place (about its root position) by deg about Z"""
    bpy.context.view_layer.update()
    pc = rig.matrix_world @ rig.pose.bones['root'].head; piv = Vector((pc.x, pc.y, 0))
    rig.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg), 4, 'Z') @ Matrix.Translation(-piv) @ rig.matrix_world
def _hide_lights():
    for k in ('gkey', 'gred', 'sgk', 'bedfill'):
        if k in LT:
            try: LT[k].visible_camera = False; LT[k].visible_glossy = k in ('gkey',) and False
            except Exception: pass
    L_ = ZF_STATE.get('L')
    if L_ is not None:
        try: L_.visible_camera = False; L_.visible_glossy = False
        except Exception: pass
def _red_link():
    if STATE.get('redlink'): return
    rx = bpy.data.collections.get('rx_room')
    if rx is None: return
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.split('_')[0] in ('girl', 'zA', 'zB', 'zC') and o.name not in rx.objects:
            try: rx.objects.link(o)
            except RuntimeError: pass
    for g, L_ in RED: L_.light_linking.receiver_collection = rx
    STATE['redlink'] = 1
_fsetup_core = fsetup
def fsetup(shot, f):
    e, arms, tref, seed = _fsetup_core(shot, f)
    T = (f - 10000) / 24.0
    e.setdefault('skin_col', (0.86, 0.83, 0.82)); e.setdefault('skin_col2', (0.82, 0.80, 0.82))
    k = 0.85
    if 145.5 <= T < 147.3: k = 0.55; e['skin_col'] = (0.7, 0.82, 1.0); e['skin_col2'] = (0.7, 0.8, 1.0)
    if shot in ('F06a', 'F06b'): k = 0.55
    e.setdefault('skin_k', k)
    if shot in ('F05a', 'F05b'): e['glow_room'] = 0.35
    if shot == 'F05c': e['glow_room'] = 0.2
    _hide_lights(); _red_link()
    return e, arms, tref, seed
